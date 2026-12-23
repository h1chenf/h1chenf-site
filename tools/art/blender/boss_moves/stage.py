"""分镜的台子：把摆好的网格放进 Cycles，打光，出一格图。单位米；x 右、y 往里、z 上；镜头在 -y。"""
import bpy, math, os, time
import numpy as np
from mathutils import Vector, Matrix

def reset(w=1280, h=720, spp=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 12
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4.0
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('TH', 4))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
    sc.render.use_persistent_data = True
    return sc

def link(ob):
    bpy.context.scene.collection.objects.link(ob); return ob

def mesh(name, V, F, mat=None, uv=None, smooth=True, mi=None, mats=None, vn=None):
    """V (n,3)，F (m,3)；uv 可以是 (m,3,2) 按面角，或 (n,2) 按点；vn 是每个点的法线，贴图接缝两边的点是断开的，不给就看得出缝。"""
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, F.shape[1], dtype=np.int32))
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    if uv is not None:
        uv = np.asarray(uv, np.float32); u = uv if uv.ndim == 3 else uv[F]
        me.uv_layers.new(name='UV').data.foreach_set('uv', u.reshape(-1))
    me.polygons.foreach_set('use_smooth', np.full(len(F), bool(smooth)))
    me.update(calc_edges=True)
    if vn is not None: me.normals_split_custom_set_from_vertices(np.asarray(vn, np.float32).tolist())
    for m in (mats or ([mat] if mat else [])): me.materials.append(m)
    return link(bpy.data.objects.new(name, me))

def mat(name, col=(.5,.5,.5), rough=.6, metal=0., spec=.4, emit=None, es=1., alpha=1., tex=None, nor=None, emi=None, orm=None, ao=0., sat=1., val=1., nstr=1.):
    """tex 底色、nor 法线、emi 自发光、orm 遮挡粗糙金属（红绿蓝），都是图的路径。ao：遮挡往底色里压多重，0 是不压。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; L = T.links.new
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Alpha'].default_value = alpha
    if emit is not None: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if tex:
        n = T.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(tex, check_existing=True); h = T.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val; L(n.outputs[0], h.inputs['Color']); L(h.outputs[0], b.inputs['Base Color'])
    if nor:
        n = T.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(nor, check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; q = T.nodes.new('ShaderNodeNormalMap'); q.inputs['Strength'].default_value = nstr; L(n.outputs[0], q.inputs['Color']); L(q.outputs[0], b.inputs['Normal'])
    if orm:
        n = T.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(orm, check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; q = T.nodes.new('ShaderNodeSeparateColor'); L(n.outputs[0], q.inputs[0]); L(q.outputs[1], b.inputs['Roughness']); L(q.outputs[2], b.inputs['Metallic'])
        if tex and ao: k = T.nodes.new('ShaderNodeMath'); k.operation = 'POWER'; L(q.outputs[0], k.inputs[0]); k.inputs[1].default_value = ao; v = T.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; L(h.outputs[0], v.inputs[0]); L(k.outputs[0], v.inputs['Scale']); L(v.outputs[0], b.inputs['Base Color'])
    if emi: n = T.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(emi, check_existing=True); L(n.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es
    return m

def look_at(ob, to):
    ob.rotation_euler = (Vector(to) - ob.location).to_track_quat('-Z', 'Y').to_euler()

def camera(at, to, lens=70, shift=(0, 0), ortho=None):
    ca = bpy.data.cameras.new('cam'); ca.lens = lens; ca.sensor_width = 36; ca.shift_x, ca.shift_y = shift; ca.clip_end = 400
    if ortho: ca.type = 'ORTHO'; ca.ortho_scale = ortho
    o = link(bpy.data.objects.new('cam', ca)); o.location = at; look_at(o, to); bpy.context.scene.camera = o; return o

def area(at, to, e, size=2., col=(1, 1, 1), sy=None, spread=None):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = size; l.color = col
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    if spread: l.spread = math.radians(spread)
    o = link(bpy.data.objects.new('a', l)); o.location = at; look_at(o, to); return o

def spot(at, to, e, ang=40, blend=.5, r=.1, col=(1, 1, 1)):
    l = bpy.data.lights.new('s', 'SPOT'); l.energy = e; l.spot_size = math.radians(ang); l.spot_blend = blend; l.shadow_soft_size = r; l.color = col
    o = link(bpy.data.objects.new('s', l)); o.location = at; look_at(o, to); return o

def point(at, e, r=.05, col=(1, 1, 1)):
    l = bpy.data.lights.new('p', 'POINT'); l.energy = e; l.shadow_soft_size = r; l.color = col
    o = link(bpy.data.objects.new('p', l)); o.location = at; return o

def world(col=(.05, .06, .08), s=1.):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = s

def grad(name, stops, axis='Z', lo=0., hi=1., es=1.):
    """按世界高度（或左右）渐变的自发光材质：当远处的雾。stops = [(0..1, (r,g,b))]。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); L = T.links.new
    g = T.nodes.new('ShaderNodeNewGeometry'); s = T.nodes.new('ShaderNodeSeparateXYZ'); r = T.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = hi; c = T.nodes.new('ShaderNodeValToRGB'); e = T.nodes.new('ShaderNodeEmission'); o = T.nodes.new('ShaderNodeOutputMaterial'); e.inputs[1].default_value = es
    L(g.outputs['Position'], s.inputs[0]); L(s.outputs[axis], r.inputs['Value']); L(r.outputs[0], c.inputs[0]); L(c.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[0])
    el = c.color_ramp.elements
    while len(el) > 1: el.remove(el[-1])
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    for p, k in stops[1:]: q = el.new(p); q.color = (*k, 1)
    return m

def quad(name, a, b, c, d, m):
    return mesh(name, [a, b, c, d], [[0, 1, 2, 3]], m, uv=np.array([[[0, 0], [1, 0], [1, 1], [0, 1]]], float), smooth=False)

def render(path):
    t = time.time(); sc = bpy.context.scene; sc.render.filepath = path; bpy.ops.render.render(write_still=True); return round(time.time() - t, 1)
