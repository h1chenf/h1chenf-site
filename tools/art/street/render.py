"""灰模打光：同一个镜头，一层一层的光各存一份（天光、太阳、门口的灯），每种画风拿去自己合。
用法：render.py 出图.png [宽=960] [采=24] [光=天,日,灯] [框=左,上,右,下]      框：按 1920×1080 数，只照这一块；宽还是整幅的宽
镜头写在 cam.py，别处都从那里取。"""
import math, os, sys, time, numpy as np
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cam
WORK = os.path.expanduser(os.environ.get('STREET_WORK', '~/work/street'))
GREY = dict(灰泥=.62, 石=.42, 路=.34, 土=.18, 木=.30, 瓦=.30, 玻璃=.06, 铁=.10, 布=.60, 麻=.55, 皮=.60, 发=.10, 衣=.24, 裤=.18, 靴=.10, 巾=.62, 叶=.30, 树皮=.24, 塔=.50, 水=.02, 屋里=.05, 牌=.60, 字=.04, 陶=.36, 亮=.8, 彩=.5)


def material(kind, flat):
    m = bpy.data.materials.new(kind); m.use_nodes = True; T = m.node_tree; N = T.nodes; b = N['Principled BSDF']; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'tone'; s = N.new('ShaderNodeSeparateColor'); T.links.new(a.outputs['Color'], s.inputs[0]); g = GREY.get(kind, .4) if not flat else .5; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = g; T.links.new(s.outputs[0], q.inputs[0])
    if flat and kind != '水': b.inputs['Base Color'].default_value = (g, g, g, 1)
    else: T.links.new(q.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = {'水': .02, '玻璃': .08, '铁': .45, '路': .55, '靴': .4}.get(kind, .85); b.inputs['Specular IOR Level'].default_value = .5 if kind in ('水', '玻璃', '铁', '路', '靴') else .2
    if kind == '亮': b.inputs['Emission Color'].default_value = (1, .74, .42, 1); b.inputs['Emission Strength'].default_value = 60
    if kind == '叶':          # 叶子薄，背着光也透一点
        t = N.new('ShaderNodeBsdfTranslucent'); t.inputs['Color'].default_value = (g, g, g, 1); x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = .35; T.links.new(b.outputs[0], x.inputs[1]); T.links.new(t.outputs[0], x.inputs[2]); T.links.new(x.outputs[0], N['Material Output'].inputs['Surface'])
    if kind in ('玻璃_灯', '彩'): g = N.new('ShaderNodeBsdfTransparent'); T.links.new(g.outputs[0], N['Material Output'].inputs['Surface'])
    return m


def scene(flat=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; Z = np.load(f'{WORK}/街.npz'); mats = {}
    for n in [q[:-2] for q in Z.files if q.endswith('|V')]:
        V, F, C = Z[n + '|V'], Z[n + '|F'], Z[n + '|C']; kind = '玻璃_灯' if n == '玻璃_灯' else n.split('_')[0]; me = bpy.data.meshes.new(n); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3)); me.update(calc_edges=True); q = me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
        if kind in ('衣', '巾', '皮', '发', '裤', '靴', '布', '麻', '树皮', '陶', '塔', '灰泥'): me.shade_smooth() if kind not in ('塔', '灰泥') else None
        o = bpy.data.objects.new(n, me); s.collection.objects.link(o); mats.setdefault(kind, material(kind, flat)) if kind not in mats else None; me.materials.append(mats[kind])
    c = bpy.data.cameras.new('镜'); o = bpy.data.objects.new('镜', c); s.collection.objects.link(o); s.camera = o; c.sensor_width = 36; c.lens = cam.F / 1920 * 36; c.clip_end = 1000; c.shift_x, c.shift_y = cam.SHIFT; o.location = cam.EYE; o.rotation_euler = (math.pi / 2, 0, -math.radians(cam.YAW)); return s


def lights(s, on):
    w = bpy.data.worlds.new('天'); s.world = w; w.use_nodes = True; T = w.node_tree; b = T.nodes['Background']; b.inputs[1].default_value = .0
    if '天' in on: x = T.nodes.new('ShaderNodeTexCoord'); y = T.nodes.new('ShaderNodeSeparateXYZ'); r = T.nodes.new('ShaderNodeValToRGB'); T.links.new(x.outputs['Generated'], y.inputs[0]); T.links.new(y.outputs[2], r.inputs[0]); r.color_ramp.elements[0].color = (.62, .62, .62, 1); r.color_ramp.elements[1].color = (.95, .95, .95, 1); T.links.new(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = .75
    if '日' in on: l = bpy.data.lights.new('日', 'SUN'); l.energy = 3.4; l.angle = math.radians(1.2); o = bpy.data.objects.new('日', l); o.rotation_euler = cam.SUN; s.collection.objects.link(o)
    if '月' in on: from mathutils import Vector; l = bpy.data.lights.new('月', 'SUN'); l.energy = 3.0; l.angle = math.radians(.8); o = bpy.data.objects.new('月', l); o.rotation_euler = Vector(cam.MOON).to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o)
    if '灯' in on or '火' in on: l = bpy.data.lights.new('灯', 'POINT'); l.energy = cam.LAMP_W; l.shadow_soft_size = .035; o = bpy.data.objects.new('灯', l); o.location = cam.lamp(); s.collection.objects.link(o)
    if '火' in on:          # 只当那儿有一团火：灯架子、灯壳不挡它，光能一直铺到街面上
        for o in s.collection.objects:
            if o.name.split('_')[-1].startswith('灯'): o.visible_shadow = False
    for m in bpy.data.materials:
        if m.name == '亮' and '灯' not in on: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0


def go(s, w, spp, path=None, box=None, clear=False):          # clear：没东西的地方留空，多存一层“盖住多少”
    r = s.render; b = box or (0, 0, 1920, 1080); r.use_border = r.use_crop_to_border = bool(box); r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0] / 1920, b[2] / 1920, 1 - b[3] / 1080, 1 - b[1] / 1080; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = w, round(w * 9 / 16); r.resolution_percentage = 100; y = s.cycles; y.device = 'CPU'; y.samples = spp; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.use_denoising = True; y.denoiser = 'OPENIMAGEDENOISE'; y.max_bounces = 5; y.diffuse_bounces = 3; y.glossy_bounces = 3; y.sample_clamp_indirect = 4; r.threads_mode = 'AUTO'; r.film_transparent = clear; r.image_settings.color_mode = 'RGBA' if clear else 'RGB'; s.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'OPEN_EXR' if path.endswith('.exr') else 'PNG'; r.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print(path, round(time.time() - t, 1), '秒', flush=True)


if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); s = scene(); lights(s, o.get('光', '天,日,灯').split(',')); go(s, int(o.get('宽', 960)), int(o.get('采', 24)), sys.argv[1], [float(x) for x in o['框'].split(',')] if '框' in o else None)
