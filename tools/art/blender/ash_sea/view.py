"""把各件摆进 Blender 出图。雾和调色先在 grade.py 里试（改一次几秒），定了再写回 Blender 的合成。
用法：view.py 名字 [宽=1344] [采样=24] [镜=正|x,y,z,看x,看y,看z,焦距] [裁=左,上,右,下] [人=-3.1] [对手=2.6] [火=1] [雾片=1]     存 WORK/r/名字.exr"""
import os, sys, time, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'tailor_stage')]
import bpy
import kit as k, stage_view as v, plan as p
from mathutils import Vector
W = p.WORK
def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92
def tint(V, h=(1, 1, 1)): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))
WARM, COOL = (1.02, 1.0, .965), (.985, 1.0, 1.03)


# ---------- 材质 ----------
class Nodes:
    """少打几个字的节点小工具。"""
    def __init__(s, ma): s.ma = ma; ma.use_nodes = True; s.N, s.K = ma.node_tree.nodes, ma.node_tree.links; s.b = next((x for x in s.N if x.type == 'BSDF_PRINCIPLED'), None)
    def put(s, sock, q): s.K.new(q, sock) if hasattr(q, 'node') else setattr(sock, 'default_value', q)
    def new(s, kind, out=0, props=None, **inp):
        n = s.N.new(kind); [setattr(n, a, b) for a, b in (props or {}).items()]; [s.put(n.inputs[int(a[1:]) if a[0] == 'i' and a[1:].isdigit() else a.replace('_', ' ')], q) for a, q in inp.items()]; return n.outputs[out]
    def math(s, op, a, b=0.0, c=0.0): return s.new('ShaderNodeMath', props=dict(operation=op), i0=a, i1=b, i2=c)
    def ramp(s, x, a, b, lo=0.0, hi=1.0): return s.new('ShaderNodeMapRange', props=dict(interpolation_type='SMOOTHSTEP'), i0=x, i1=a, i2=b, i3=lo, i4=hi)
    def mix(s, f, a, b, mode='MIX'): n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; s.put(n.inputs[0], f); [s.put(n.inputs[i], q if hasattr(q, 'node') else (*q, 1)) for i, q in ((6, a), (7, b))]; return n.outputs[2]
    def noise(s, co, scale, detail=4, rough=.55, stretch=(1, 1, 1), dist=0.0): m = s.new('ShaderNodeMapping', i0=co, i3=stretch); return s.new('ShaderNodeTexNoise', Vector=m, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    def pos(s): return s.new('ShaderNodeNewGeometry')
    def attr(s, name, out='Fac'): n = s.N.new('ShaderNodeAttribute'); n.attribute_name = name; return n.outputs[out]
    def set(s, **q): [s.put(s.b.inputs[a.replace('_', ' ')], x) for a, x in q.items()]; return s
def flat(n, V, h=(1, 1, 1), rough=.8, metal=0.0, lo=.85, hi=1.12, scale=1.2, tone=True, dust=0.0, bump=0.0):
    """底色乘一层大小两重的花，再乘顶点色 tone。dust：没有风，灰直直往下落，朝天的面上积多厚一层白灰。"""
    q = Nodes(bpy.data.materials.new(n)); co = q.pos(); a = q.noise(co, scale); b = q.noise(co, scale * 5.3); f = q.math('ADD', q.math('MULTIPLY', a, .65), q.math('MULTIPLY', b, .35)); f = q.ramp(f, .30, .70, lo, hi); f = q.math('MULTIPLY', f, q.math('DIVIDE', q.attr('tone'), k.TONE_K)) if tone else f; c = q.new('ShaderNodeCombineColor', i0=f, i1=f, i2=f); col = q.mix(1.0, tint(V, h), c, 'MULTIPLY')
    if dust: s = q.N.new('ShaderNodeSeparateXYZ'); q.K.new(q.pos().node.outputs['Normal'], s.inputs[0]); w = q.math('MULTIPLY', q.ramp(q.math('ADD', s.outputs[2], q.math('MULTIPLY', q.math('SUBTRACT', q.noise(co, scale * 2.6, 5, .65), .5), .9)), .52, .86), dust); col = q.mix(w, col, tint(8.4, WARM)); rough = q.ramp(w, 0, 1, rough, .92)
    if bump: q.set(Normal=q.new('ShaderNodeBump', Strength=.9, Distance=bump, Height=q.noise(co, scale * 2.2, 7, .68)))
    q.set(Base_Color=col, Roughness=rough, Metallic=metal); return q


def shell_mat():
    """外皮用贴图；断口和里面是焦灰，靠外皮的地方有一圈白釉；烧着的边发一点光。"""
    q = Nodes(bpy.data.materials.new('瓷')); uv = q.new('ShaderNodeUVMap', props=dict(uv_map='uv')); im = lambda f, cs: q.N.new('ShaderNodeTexImage')
    def tex(f, cs): n = q.N.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{W}/{f}'); n.image.colorspace_settings.name = cs; q.K.new(uv, n.inputs[0]); return n.outputs[0]
    col, hgt = tex('壳_颜色.png', 'sRGB'), tex('壳_起伏.png', 'Non-Color'); deep, heat = q.attr('皮下'), q.attr('烧'); co = q.pos(); g = q.ramp(q.noise(co, 1.7, 5, .6), .3, .7, .70, 1.35); gg = q.new('ShaderNodeCombineColor', i0=g, i1=g, i2=g); inner = q.mix(1.0, tint(3.9, (1.0, 1.0, .985)), gg, 'MULTIPLY'); m = q.ramp(deep, .05, .15); q.set(Base_Color=q.mix(m, col, inner), Roughness=q.ramp(m, 0, 1, .40, .85))
    bump = q.new('ShaderNodeBump', Strength=q.ramp(m, 0, 1, 1.0, 0.0), Distance=.40, Height=hgt); n2 = q.new('ShaderNodeBump', Strength=.55, Distance=.10, Height=q.noise(co, 3.0, 6, .62), Normal=bump); mx = q.N.new('ShaderNodeMix'); mx.data_type = 'VECTOR'; q.put(mx.inputs[0], m); q.K.new(bump, mx.inputs[4]); q.K.new(n2, mx.inputs[5]); q.K.new(mx.outputs[1], q.b.inputs['Normal'])
    line = q.math('ABSOLUTE', q.math('SUBTRACT', q.noise(co, .9, 6, .68, dist=.4), .5)); f = q.math('MULTIPLY', q.ramp(heat, .25, .60), q.ramp(line, .030, .004)); q.set(Emission_Color=q.mix(f, (1.0, .60, .28), (1.0, .86, .64)), Emission_Strength=q.math('MULTIPLY', f, 2.4)); return q.ma          # 阴燃：断口上爬着的细亮线，像烧着边的纸


def ground_mat():
    """灰海：底下是一层烧结的灰壳，微微反光；上头薄薄一层白灰，一摊一摊。越靠镜头越焦。灰丘全是松灰，不反光。"""
    q = Nodes(bpy.data.materials.new('灰地')); co = q.pos(); xyz = q.new('ShaderNodeSeparateXYZ', i0=co); Y = q.N[-1].outputs[1]; land = q.ramp(q.attr('tone'), .15, .55)
    a = q.noise(co, .34, 6, .60, dist=.5); b = q.noise(co, 1.9, 5, .62); streak = q.noise(co, .95, 6, .66, (.42, 1.25, 1), .6); calm = q.ramp(q.noise(co, .11, 3, .5), .40, .62, .07, -.035); powder = q.ramp(q.math('SUBTRACT', q.math('ADD', q.math('ADD', q.math('MULTIPLY', a, .34), q.math('MULTIPLY', streak, .48)), q.math('MULTIPLY', b, .18)), calm), .455, .575); fleck = q.ramp(q.noise(co, 6.5, 4, .7), .60, .70); wide = q.ramp(q.noise(co, .09, 3), .35, .65, .82, 1.14)
    near = q.ramp(Y, -5.4, -10.4); crust = q.mix(near, tint(6.7, COOL), tint(2.3)); crust = q.mix(q.math('MULTIPLY', fleck, .75), crust, tint(2.4)); pc = q.mix(q.ramp(b, .35, .65), tint(8.6, WARM), tint(9.4, WARM)); p2 = q.math('MULTIPLY', powder, q.ramp(near, .1, 1.0, 1.0, .42)); sea = q.mix(p2, crust, pc)
    s = q.ramp(q.noise(co, .55, 6, .62), .3, .7, .84, 1.08); ss_ = q.new('ShaderNodeCombineColor', i0=s, i1=s, i2=s); ash = q.mix(1.0, tint(8.1, WARM), ss_, 'MULTIPLY'); w = q.new('ShaderNodeCombineColor', i0=wide, i1=wide, i2=wide); q.set(Base_Color=q.mix(land, q.mix(1.0, sea, w, 'MULTIPLY'), ash))
    r = q.math('MAXIMUM', q.ramp(p2, 0, .8, .24, .85), q.math('MAXIMUM', land, q.math('MULTIPLY', near, .55))); q.set(Roughness=r, Specular_IOR_Level=q.ramp(land, 0, 1, .5, .1)); h = q.math('ADD', q.math('MULTIPLY', powder, .35), q.math('MULTIPLY', q.noise(co, 5.0, 6, .65), .5)); q.set(Normal=q.new('ShaderNodeBump', Strength=.35, Distance=.05, Height=h)); return q.ma


def sea_mat(n):
    """灰海：贴图见 ash.py。上了岸（顶点色）就换成松灰，不反光。"""
    import ash
    q = Nodes(bpy.data.materials.new('灰海' + n)); x0, x1, y0, y1, _ = ash.BOX[n]; co = q.pos(); m = q.new('ShaderNodeMapping', props=dict(vector_type='TEXTURE'), i0=co, i1=(x0, y0, 0), i3=(x1 - x0, y1 - y0, 1))
    def tex(f, cs): t = q.N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{W}/灰海{n}_{f}.png'); t.image.colorspace_settings.name = cs; t.extension = 'EXTEND'; q.K.new(m, t.inputs[0]); return t.outputs[0]
    land = q.ramp(q.attr('tone'), .15, .55); s = q.ramp(q.noise(co, .55, 6, .62), .3, .7, .84, 1.08); g = q.new('ShaderNodeCombineColor', i0=s, i1=s, i2=s); nz = q.N.new('ShaderNodeSeparateXYZ'); q.K.new(q.pos().node.outputs['Normal'], nz.inputs[0]); hard = q.ramp(q.math('ADD', nz.outputs[2], q.math('MULTIPLY', q.math('SUBTRACT', q.noise(co, 1.6, 6, .66), .5), .34)), .93, .80); ash_ = q.mix(1.0, q.mix(q.math('MULTIPLY', hard, .85), tint(8.3, WARM), tint(4.7)), g, 'MULTIPLY'); q.set(Base_Color=q.mix(land, tex('颜色', 'sRGB'), ash_), Roughness=q.math('MAXIMUM', tex('粗糙', 'Non-Color'), land), Specular_IOR_Level=q.ramp(land, 0, 1, .5, .1))
    h = q.math('MULTIPLY', tex('起伏', 'Non-Color'), q.math('SUBTRACT', 1.0, land)); q.set(Normal=q.new('ShaderNodeBump', Strength=1.0, Distance=.12 * (.6 if n == '近' else .3), Height=h)); return q.ma
def materials():
    M = {'瓷': shell_mat(), '灰地': ground_mat(), '灰海近': sea_mat('近'), '灰海远': sea_mat('远')}
    for n, a in dict(焦线=(1.5, WARM, .85, 0, .7, 1.4, 3.0), 乌银=(4.6, COOL, .36, .75, .55, 1.25, 2.4), 壳片=(8.0, WARM, .5, 0, .90, 1.05, .9), 断口=(3.6, (1, 1, .985), .85, 0, .70, 1.3, 1.9, .5), 灰山=(7.2, WARM, .95, 0, .80, 1.1, .10), 焦块=(1.7, (1.0, 1.0, 1.0), .50, 0, .55, 1.6, 4.0, .34), 巨针=(3.2, COOL, .55, .35, .6, 1.4, .9, .5), 碎碴=(4.0, WARM, .85, 0, .75, 1.2, 1.6, .85), 孤门=(3.6, WARM, .9, 0, .75, 1.2, .8, .75), 蜃楼=(3.2, COOL, 1, 0, .95, 1.05, .05)).items(): M[n] = flat(n, *a[:4], lo=a[4], hi=a[5], scale=a[6], dust=(*a, 0)[7], bump=dict(焦块=.05, 碎碴=.12, 断口=.10, 孤门=.08, 巨针=.05).get(n, 0)).ma
    q = flat('壳片', 7.9, WARM, .5, lo=.80, hi=1.06, scale=.9); co = q.pos(); wob = q.new('ShaderNodeVectorMath', props=dict(operation='ADD'), i0=co, i1=q.new('ShaderNodeVectorMath', props=dict(operation='SCALE'), i0=q.N.new('ShaderNodeTexNoise').outputs[1], Scale=.5))          # 掉下来的壳片：跟大壳一样有细裂纹，脏一点
    vor = q.N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; q.K.new(wob, vor.inputs['Vector']); vor.inputs['Scale'].default_value = 1.5; ln = q.math('MULTIPLY', q.ramp(vor.outputs[0], .035, .012), q.ramp(q.noise(co, .7, 4, .6), .42, .58)); old = q.b.inputs['Base Color'].links[0].from_socket; dirt = q.ramp(q.noise(co, 1.1, 6, .7), .50, .72, 0, .55); q.set(Base_Color=q.mix(q.math('MULTIPLY', ln, .8), q.mix(dirt, old, tint(5.6, WARM)), tint(2.6))); M['壳片'] = q.ma
    def glow(n, col, e, alpha=False):          # 自己发亮的：余烬、火舌、飘灰、烟。alpha：顶点色是浓淡
        q = Nodes(bpy.data.materials.new(n)); q.N.clear(); c = q.math('DIVIDE', q.attr('tone'), k.TONE_K); m = q.new('ShaderNodeEmission', Color=(*col, 1), Strength=e if alpha else q.math('MULTIPLY', c, e)); o = q.N.new('ShaderNodeOutputMaterial')
        if alpha: x = q.N.new('ShaderNodeMixShader'); q.put(x.inputs[0], c); q.K.new(q.new('ShaderNodeBsdfTransparent'), x.inputs[1]); q.K.new(m, x.inputs[2]); m = x.outputs[0]
        q.K.new(m, o.inputs[0]); M[n] = q.ma
    glow('余烬', (1.0, .70, .40), 1.7); glow('火舌', (1.0, .84, .60), 3.2, True); glow('烟', (1.0, .985, .96), .74, True); glow('雾片', (1.0, .995, .985), .66, True); M['飘灰'] = flat('飘灰', 9.0, WARM, .9, lo=1, hi=1).ma
    h = bpy.data.materials.new('主角'); q = Nodes(h); q.set(Base_Color=(*tint(.5), 1), Roughness=.8); M['主角'] = h; return M
WHICH = {'灰海近': '灰海近', '灰海远': '灰海远', '灰地_边': '灰地', '灰山': '灰山', '灰山_远': '灰山', '焦块': '焦块', '焦屑': '焦块', '壳片': '壳片', '壳片断口': '断口', '孤门': '孤门', '蜃楼': '蜃楼', '焦线': '焦线', '乌银': '乌银', '余烬': '余烬', '火舌': '火舌', '飘灰': '飘灰', '烟': '烟', '碎碴': '碎碴', '雾片': '雾片'}
NOSHADOW = ('雾片', '烟', '火舌')
def stuff(n): return WHICH.get(n) or ('巨针' if n.startswith('巨针') else '焦线')


# ---------- 摆 ----------
def husk_obj(ma, f='壳.npz'):
    Z = np.load(f'{W}/{f}'); V, Q, A = Z['V'], Z['Q'], Z['A']; me = bpy.data.meshes.new('大壳'); n = len(Q); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(4 * n); me.polygons.add(n); me.loops.foreach_set('vertex_index', Q.astype(np.int32).ravel()); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * 4); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    u = A[:, 4] / (2 * np.pi) + .5; top = float(np.load(f'{W}/壳顶.npy')) if os.path.exists(f'{W}/壳顶.npy') else TOP; w = (V[:, 2] - p_Z0) / (top + .3 - p_Z0); U = u[Q]; U = np.where(U.max(1, keepdims=True) - U > .5, U + 1, U); l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', np.stack([U, w[Q]], -1).astype(np.float32).ravel())
    for nm, x in (('皮下', A[:, 1]), ('烧', heat(V, A))): a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', x.astype(np.float32))
    me.materials.append(ma); o = bpy.data.objects.new('大壳', me); bpy.context.scene.collection.objects.link(o); return o
def heat(V, A):
    """哪些断口还在阴燃：右上角那圈断边最旺，大裂口里只有零星几点。"""
    from scipy.spatial import cKDTree
    u = p.px(V); edge = np.exp(-(A[:, 3] / .16) ** 2) * (A[:, 1] > -.05) * np.exp(-np.maximum(A[:, 1] - .10, 0) / .30); rim = np.array(p.TOP_F + p.TOP_B, float); d = cKDTree(k.resample(rim, 4, False)).query(u)[0]; right = np.exp(-(d / 16) ** 2) * p.ss(1105, 1150, u[:, 0]) * (V[:, 1] < p.HUSK + 8); return edge * right
def world(sky):
    """天：地平线亮、头顶暗，左边比右边亮。只管照亮和倒影，镜头直接看到的天在调色里画。"""
    w = bpy.context.scene.world; w.use_nodes = True; q = Nodes.__new__(Nodes); q.N, q.K = w.node_tree.nodes, w.node_tree.links; q.N.clear(); d = q.new('ShaderNodeTexCoord'); s = q.N.new('ShaderNodeSeparateXYZ'); q.K.new(d, s.inputs[0]); g = q.N.new('ShaderNodeNewGeometry'); q.K.new(g.outputs['Incoming'], s.inputs[0]); x, z = (q.math('MULTIPLY', s.outputs[i], -1.0) for i in (0, 2)); up = q.math('POWER', q.math('SUBTRACT', 1.0, q.math('MAXIMUM', z, 0.0)), 2.2); side = q.ramp(x, -1.0, 1.0, *sky['side']); band = q.math('EXPONENT', q.math('DIVIDE', q.math('MAXIMUM', z, 0.0), -.13)); L = q.math('MULTIPLY', q.math('ADD', q.math('ADD', sky['top'], q.math('MULTIPLY', up, sky['low'])), q.math('MULTIPLY', band, sky['band'])), side); e = q.new('ShaderNodeBackground', Color=(*sky['col'], 1), Strength=L); q.new('ShaderNodeOutputWorld', 0) if 0 else None; o = q.N.new('ShaderNodeOutputWorld'); q.K.new(e, o.inputs[0])
def sun(d, e, ang, col=(1, 1, 1), name='日'): l = bpy.data.lights.new(name, 'SUN'); l.energy = e; l.angle = math.radians(ang); l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); return o
def point(at, e, r, col, name): l = bpy.data.lights.new(name, 'POINT'); l.energy = e; l.shadow_soft_size = r; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = at; return o
SKY = dict(top=.07, low=.22, band=.55, side=(1.40, .18), col=(1.0, 1.0, 1.0))
SUNE, SUNA = 3.5, 10
def scene(man=None, husk='壳.npz', foe=None, fire=1.0):
    import land
    global TOP, p_Z0
    import husk as hk; TOP, p_Z0 = hk.TOP, hk.Z0; s = v.reset(); M = materials(); husk_obj(M['瓷'], husk)
    for f in ('针线.npz', '四周.npz'):
        for n, m in land.load(f'{W}/{f}').items(): o = v.obj(n, m, M[stuff(n)], 180 if n.startswith('灰') or n in NOSHADOW else 16 if n in ('焦屑', '碎碴') else 26 if n == '焦块' else 38); o.visible_shadow = n not in NOSHADOW; o.visible_diffuse = o.visible_shadow; o.visible_glossy = n != '雾片'
    if man is not None: import figures; v.obj('主角_比大小', figures.hero(man), M['主角'])
    if foe is not None: import figures; v.obj('对手_占位', figures.hero(foe, face=-1), flat('白瓷人', 8.2, WARM, .4, lo=1, hi=1).ma)          # 隐藏 BOSS 是白瓷的，先拿主角的模型刷白了站个位置
    world(SKY); sun(p.SUN, SUNE, SUNA, (1.0, .985, .955)); [setattr(point((*p.ground(x, y)[:2] + [0, -.10], .16), e, .05, (1.0, .74, .46), f'余烬_{i}'), 'visible_glossy', False) for i, (x, y, e) in enumerate(((168, 741, 1.6), (446, 743, 1.2), (1111, 757, 1.4), (727, 749, .5), (1247, 766, .8)))]; a = point((10.6, p.HUSK - 6.6, 1.2), 420, .5, (1.0, .72, .42), '洞里余烬'); b = point((13.5, p.HUSK - 1, 13), 1100, 2.0, (1.0, .84, .64), '壳里余温'); c = point((13.2, p.HUSK + 1.5, 1.4), 520, 1.2, (1.0, .74, .48), '壳里地上的余温'); a.visible_glossy = b.visible_glossy = c.visible_glossy = False; g = sun((-.35, -.25, .9), 1.75, 70, name='天光_只照地'); g.visible_glossy = False; lit(g, ('灰地', '灰海'))
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and '余' in o.name: o.data.energy *= fire
    return s
def lit(o, names): c = bpy.data.collections.new('只照这些_' + o.name); [c.objects.link(x) for x in bpy.data.objects if x.type == 'MESH' and x.name.startswith(names)]; o.light_linking.receiver_collection = c
def camera(q):
    if q == '正': c = bpy.data.cameras.new('主镜头'); o = bpy.data.objects.new('主镜头', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / 1344 * 36; c.shift_y = (p.HY - 384) / 1344; o.location = p.EYE; o.rotation_euler = (math.pi / 2, 0, 0)
    else: a = [float(x) for x in q.split(',')]; o = v.cam(a[:3], a[3:6], a[6] if len(a) > 6 else 35); c = o.data
    c.clip_end = 5000; bpy.context.scene.camera = o; return o
def render(f, w=1344, spp=24, crop=None, h=None):
    s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y = w, h or round(w * 768 / 1344); s.cycles.samples = spp; c = s.cycles; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.sample_clamp_indirect = 4; c.transparent_max_bounces = c.min_transparent_bounces = 12; r.film_transparent = True; r.use_persistent_data = True; L = s.view_layers[0]; L.use_pass_position = True; L.use_pass_emit = True; i = r.image_settings; i.media_type = 'MULTI_LAYER_IMAGE'; i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'ZIP'; r.filepath = f
    if crop: x0, y0, x1, y1 = crop; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 1344, x1 / 1344, 1 - y1 / 768, 1 - y0 / 768
    t = time.time(); bpy.ops.render.render(write_still=True); print('渲', f, round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); t = time.time(); os.makedirs(f'{W}/r', exist_ok=True); man = float(o.get('人', -3.1)) if '人' in o or '人' in sys.argv else None; scene(man, foe=float(o['对手']) if '对手' in o else None, fire=float(o.get('火', 1)))
    if o.get('雾片') == '0': bpy.data.objects['雾片'].hide_render = True          # 从壳里往外看时不要
    camera(o.get('镜', '正')); print('摆好', round(time.time() - t, 1), 's', flush=True); render(f'{W}/r/{sys.argv[1]}.exr', int(o.get('宽', 1344)), int(o.get('采样', 24)), [float(x) for x in o['裁'].split(',')] if '裁' in o else None)
