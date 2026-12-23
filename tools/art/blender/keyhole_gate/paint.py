"""材质、灯、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 和 AIR 这两张表，要改光只改 lights()。
光的打法：真正亮的只有钥匙孔一处。光从孔里往外泼，顺台阶淌下来，铺到人脚下；两边的蜡和柱子被它从里往外照亮一面。
其余都压着：侧廊最暗，发蓝；高窗给一层冷的顶光；蜡烛一小团一小团的暖。"""
import math, numpy as np, bpy
import plan as p, kit as k, look, stage_view as v
from look import tint, lin
STONE, NEUT, WAX, WARM, SKY = (.940, .955, 1.215), (1, 1, 1), (1.095, .968, .925), (1.080, .975, .940), (.890, .950, 1.220)
SHADE, ROSE = np.array([.76, .85, 1.55]), np.array([1.16, .94, .93])      # 缝里往这个颜色偏：石头的影子是蓝紫的，蜡的影子是带一点粉的暖灰
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(石=(7.9, STONE, .60, 0, 0), 石阶=(8.5, (.925, .940, 1.290), .40, 0, 0), 廊石=(6.3, (.900, .945, 1.250), .75, 0, 0), 石暗=(6.0, (.90, .945, 1.24), .8, 0, 0), 膏=(7.05, (.950, .958, 1.165), .36, 0, 0), 冰地=(6.3, (.900, .935, 1.250), .13, 0, 0),
            银=(6.6, (.955, .962, 1.150), .26, .60, 0), 银底=(3.5, (.93, .95, 1.24), .55, .20, 0), 窗棂=(6.2, STONE, .6, 0, 0), 窗光=(9.0, SKY, .9, 0, 1), 廊窗光=(7.8, (.86, .94, 1.28), .9, 0, 1), 孔壁=(8.7, (.950, .98, 1.07), .5, 0, 1), 孔光=(9.7, (.985, .990, 1.02), .9, 0, 1), 蜡=(7.9, WAX, .34, 0, 0), 烛=(7.6, WARM, .42, 0, 0), 芯=(1.2, NEUT, .9, 0, 0), 雾底=(7.0, (.915, .950, 1.190), .9, 0, 1), 火=(9.7, (1.18, .98, .72), .5, 0, 1), 主角=(.5, NEUT, .8, 0, 0))
AIR = dict(光片=(9.2, (1.0, .992, 1.0)), 雾片=(7.5, (.925, .950, 1.170)), 侧雾=(5.8, (.845, .945, 1.560)), 烛晕=(9.0, (1.14, .985, .800)), 窗晕=(9.0, (.93, .985, 1.09)))      # 雾和光的颜色
FOG = dict(color=(7.0, (.915, .950, 1.190)), start=26.0, half=52.0)
GLOW = {'from': .62, 'much': .12, 'wide': .40}                # 晕光只给最亮的几处一点点
KEEP = {'孔光', '孔壁', '雾底', '窗光', '廊窗光', '火'}                       # 自己发光、不吃别的光


def rgb(t, warm=None, shade=SHADE):
    """深浅系数 → 顶点颜色（线性，没乘底色）。越深越往 shade 那个颜色偏；warm：挨着火的地方加多少暖。"""
    t = np.asarray(t, float)[:, None]; s = np.clip((1 - t) / .75, 0, 1); s = s * s * (3 - 2 * s); h = shade / (shade @ [.2126, .7152, .0722]); c = t * (1 + (h - 1) * s * .75)
    if warm is not None: c = c * (1 + np.asarray(warm)[:, None] * [.16, .07, -.05])
    return c


def materials(plain=False):
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in KEEP and n != '主角', 0); N, K = ma.node_tree.nodes, ma.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
        if n in KEEP: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if plain: continue
        if n in ('蜡', '烛'): b.inputs['Subsurface Weight'].default_value = .30; b.inputs['Subsurface Radius'].default_value = (1, .78, .62); b.inputs['Subsurface Scale'].default_value = .16 if n == '蜡' else .10
        if n in ('石', '石阶', '廊石'): look.grain(ma, [((.7, .7, .18), .94, 1.05), ((5, 5, 1.6), .97, 1.03)], .05, 0)
        if n == '膏': vein(ma, b)
        if n == '冰地': ice(ma, b)
        if n == '孔光': cloud(ma, b)
        if n == '孔壁': a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(_n(N, K, 'ShaderNodeMath', (a.outputs['Color'], 1 / k.TONE_K), operation='MULTIPLY').outputs[0], x.inputs[0]); x.inputs[6].default_value = (*tint(8.0, (.930, .975, 1.120)), 1); x.inputs[7].default_value = (*tint(9.6, NEUT), 1); K.new(x.outputs[2], b.inputs['Emission Color'])
    for n, (V, h) in AIR.items(): ma = out[n] = bpy.data.materials.new(n); ma.use_nodes = True; look.air_(ma, tint(V, h))
    return out


def _n(N, K, t, a=(), **kw):
    """建一个节点；a：依次接到输入口上的东西（接口或数）。"""
    x = N.new(t); [setattr(x, i, j) for i, j in kw.items()]
    for i, q in enumerate(a):
        if q is None: continue
        if hasattr(q, 'node'): K.new(q, x.inputs[i])
        else: x.inputs[i].default_value = q
    return x


def _ramp(N, K, f, a, b, lo, hi): return _n(N, K, 'ShaderNodeMapRange', (f, a, b, lo, hi), interpolation_type='SMOOTHSTEP').outputs[0]
def _noise(N, K, co, s, detail=5, rough=.6, dist=0.0): q = _n(N, K, 'ShaderNodeMapping', (co,)); q.inputs['Scale'].default_value = s; x = N.new('ShaderNodeTexNoise'); K.new(q.outputs[0], x.inputs['Vector']); x.inputs['Scale'].default_value = 1; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]


def times(N, K, b, f, col=(1, 1, 1)):
    """底色乘上 f（一个数），深的地方往 col 偏。"""
    src = b.inputs['Base Color'].links[0].from_socket; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; g = N.new('ShaderNodeMix'); g.data_type = 'RGBA'; K.new(f, g.inputs[0]); g.inputs[6].default_value = (*col, 1); g.inputs[7].default_value = (1, 1, 1, 1); K.new(src, x.inputs[6]); K.new(g.outputs[2], x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])


def vein(ma, b):
    """雪花石膏：一团团淡淡的云，里头走几道细的亮纹。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; a = _ramp(N, K, _noise(N, K, co, (.16, 1, .10), 6, .62, 1.2), .34, .66, .15, 1.0); times(N, K, b, a, (.78, .80, .87)); w = _noise(N, K, co, (.30, 1, .22), 7, .66, 2.2); d = _n(N, K, 'ShaderNodeMath', (_n(N, K, 'ShaderNodeMath', (w, .5), operation='SUBTRACT').outputs[0],), operation='ABSOLUTE').outputs[0]; times(N, K, b, _ramp(N, K, d, .0, .022, 0.0, 1.0), (1.10, 1.10, 1.10))


def ice(ma, b):
    """冰镜一样的地：细纹从台阶脚下往人这边一丝丝撒开，隔一段一层，浅浅的；亮处磨得更光。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; s = _n(N, K, 'ShaderNodeSeparateXYZ', (co,)); y = _n(N, K, 'ShaderNodeMath', (15.5, s.outputs[1]), operation='SUBTRACT').outputs[0]; ang = _n(N, K, 'ShaderNodeMath', (s.outputs[0], y), operation='ARCTAN2').outputs[0]; pol = _n(N, K, 'ShaderNodeCombineXYZ', (ang, _n(N, K, 'ShaderNodeMath', (y, y), operation='SQRT').outputs[0], 0.0)).outputs[0]
    a = _noise(N, K, pol, (26, .55, 1), 6, .66, .5); c = _noise(N, K, pol, (7, .9, 1), 5, .6, 1.0); times(N, K, b, _ramp(N, K, a, .36, .62, 0.0, 1.0), (.86, .88, .93)); times(N, K, b, _ramp(N, K, c, .32, .62, 0.0, 1.0), (.88, .90, .95)); K.new(_ramp(N, K, a, .35, .65, .20, .09), b.inputs['Roughness'])


def cloud(ma, b):
    """孔里的光不是一片死白：一团团云一样往下流。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; f = _ramp(N, K, _noise(N, K, co, (.34, 1, .20), 7, .60, 1.7), .36, .64, 0.0, 1.0); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(f, x.inputs[0]); x.inputs[6].default_value = (*tint(9.25, (.955, .980, 1.060)), 1); x.inputs[7].default_value = (*tint(9.9, (.998, .998, 1.0)), 1); K.new(x.outputs[2], b.inputs['Emission Color'])


# ---------- 灯 ----------
COLD, WHITE, FLAME = (.865, .905, 1.0), (.972, .970, 1.0), (1.0, .76, .53)


def area(n, loc, at, sx, sy, power, col=WHITE, spread=160, glossy=True):
    o = v.area(loc, at, sx, power, col, n); o.data.shape = 'RECTANGLE'; o.data.size_y = sy; o.data.spread = math.radians(spread); o.visible_camera = False; o.visible_glossy = glossy; return o


def sun(n, d, power, col, soft):
    from mathutils import Vector
    l = bpy.data.lights.new(n, 'SUN'); l.energy = power; l.color = col; l.angle = math.radians(soft); o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); return o


def through(light, names):
    """这盏灯穿过名字这样开头的东西，不被它们挡住。"""
    c = bpy.data.collections.new('穿过_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(tuple(names))]; light.light_linking.blocker_collection = c; return light


def lights(e=1.0, fires=()):
    v.sky(.80 * e, (.93, .95, 1.0)); y = p.YD - .5; door = ('门板', '孔', '门上的墙', '门洞', '尽头的墙', '银锁边', '卷草', '灯芯圈', '骨', '雾底', '光瀑', '门脚', '薄雾', '侧廊的雾')
    area('孔光_圆', (0, y, p.KZ), (0, -2, 1), 5.0, 5.0, 1300 * e, WHITE, 150); area('孔光_缝', (0, y, 12.6), (0, -3, 1.5), 3.4, 12.5, 1400 * e, WHITE, 165)
    for q, n in ((-1, '左'), (1, '右')):
        wax = ('蜡_塔', '蜡_台阶', '蜡_挂着', '烛_', '蜡_挂锁', '拱廊'); l = through(sun('泼光_' + n, (q * .78, -1.0, -.42), 1.6 * e, WHITE, 14), door); look.lit(l, ('银锁边', '卷草', '灯芯圈', '门板', *wax), True); l = through(sun('泼光_蜡_' + n, (q * .78, -1.0, -.42), .68 * e, WHITE, 14), door); look.lit(l, wax)                              # 从门那边斜着泼过来的光：柱子朝里的一面被照亮；蜡和拱廊那面大平墙少给一半，不和钥匙孔抢
        w = 1.0 if q < 0 else .72; area('高窗光_' + n, (q * (p.XC - .8), 8, 28), (-q * 5, 9, 2), 24, 13, 1850 * w * e, COLD, 150, False)
        for i, yy in enumerate((4.2, 10.2, 14.6, 21)): area(f'廊窗光_{n}{i + 1}', (q * (p.XA - .7), yy, 10.5), (q * p.XW, yy - 1.5, 5), 2.2, 8, 108 * e, COLD, 150, False)
    area('正面补光', (-6, -18, 17), (0, 16, 9), 22, 14, 640 * e, WHITE, 150, False)
    if len(fires):
        from scipy.cluster.vq import kmeans2
        F = np.asarray(fires, float); C, L = kmeans2(F[:, :3] * [1, .7, 1], 16, minit='++', seed=4)
        for i in range(len(C)):
            q = F[L == i]
            if len(q): o = q[:, :3].mean(0) + [0, -.55, .60]; l = bpy.data.lights.new(f'烛光_{i + 1}', 'POINT'); l.energy = 4.6 * e * len(q) ** .8; l.color = FLAME; l.shadow_soft_size = .45; b = bpy.data.objects.new(l.name, l); b.location = o; bpy.context.scene.collection.objects.link(b); b.visible_camera = b.visible_glossy = False


def fog():
    look.FOG.update(FOG); look.GLOW.update(GLOW); look.fog(True, True)
