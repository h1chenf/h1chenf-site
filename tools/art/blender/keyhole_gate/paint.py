"""材质、灯、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 和 AIR 这两张表，要改光只改 lights()。
用户 12-23 选了“照图那么白”：明度照概念图一块块对的，全图中位 8.5。主角是 0.5 的纯黑，哪里都看得清；白的刀光和提示在这间里看不见，要用深色。
光的打法：真正亮的只有钥匙孔一处。光从孔里往外泼，顺台阶淌下来，铺到人脚下，再从殿心把两边的柱子和蜡照亮一面；朝里的亮、背过去的发蓝。
四面都是白墙，光来回弹：弹来的光用一层四面八方的淡蓝光代替（天，只看 3 米以内有没有挡住），缝里自然暗下去。别让石头自己发光，一发光柱子就平了。
分得开靠三样：侧廊沉在蓝灰里，石头偏冷紫，蜡偏暖。"""
import math, numpy as np, bpy
import plan as p, kit as k, look, stage_view as v
from look import tint, lin
STONE, NEUT, WAX, WARM = (.985, .988, 1.080), (1, 1, 1), (1.050, .996, .985), (1.050, .998, .970)
SHADE, ROSE = np.array([.85, .91, 1.30]), np.array([1.08, .97, .97])      # 缝里往这个颜色偏：石头的影子是蓝紫的，蜡的影子是带一点粉的暖灰
SOFT = .25                                                    # 缝里压暗收到几次方：全白的场景，影子也是浅的
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(石=(9.25, STONE, .55, 0, 0), 石阶=(9.5, (.982, .985, 1.080), .36, 0, 0), 廊石=(7.3, (.935, .970, 1.120), .75, 0, 0), 石暗=(8.5, (.95, .965, 1.12), .8, 0, 0), 膏=(9.0, (.975, .978, 1.090), .30, 0, 0), 冰地=(7.05, (.960, .970, 1.105), .10, 0, 0),
            银=(7.9, (.982, .978, 1.075), .20, .72, 0), 银底=(7.4, (.955, .965, 1.120), .55, .10, 0), 窗棂=(7.7, (.955, .970, 1.140), .6, 0, 0), 窗光=(9.7, (.955, .987, 1.080), .9, 0, 1.9), 廊窗光=(9.7, (.950, .985, 1.080), .9, 0, 2.6), 孔壁=(9.4, (.975, .99, 1.035), .5, 0, 1), 孔光=(9.85, (.992, .995, 1.01), .9, 0, 1), 蜡=(7.4, WAX, .36, 0, .22), 烛=(6.9, WARM, .42, 0, .30), 芯=(2.4, NEUT, .9, 0, 0), 雾底=(8.4, (.955, .973, 1.090), .9, 0, 1), 火=(9.85, (1.12, .99, .80), .5, 0, 1), 主角=(.5, NEUT, .8, 0, 0))
AIR = dict(光片=(9.7, (1.0, .996, 1.0)), 雾片=(8.7, (.962, .975, 1.080)), 侧雾=(6.1, (.880, .965, 1.200)), 烛晕=(9.5, (1.085, .985, .850)), 窗晕=(9.6, (.965, .993, 1.045)), 廊窗晕=(9.7, (.955, .990, 1.065), 1.7))      # 雾和光的颜色，后面跟的数是亮几倍
FOG = dict(color=(8.35, (.925, .962, 1.165)), start=17.0, half=42.0)
GLOW = {'from': .90, 'much': .17, 'wide': .40}                # 晕光只给最亮的几处一点点
KEEP = {'孔光', '孔壁', '雾底', '窗光', '廊窗光', '火'}                       # 自己发光、不吃别的光


def rgb(t, warm=None, shade=SHADE):
    """深浅系数 → 顶点颜色（线性，没乘底色）。越深越往 shade 那个颜色偏；warm：挨着火的地方加多少暖。蜡比石头再浅一点，它自己透光。"""
    t = np.asarray(t, float)[:, None] ** (SOFT * (.6 if shade is ROSE else 1)); s = np.clip((1 - t) / .55, 0, 1); s = s * s * (3 - 2 * s); h = shade / (shade @ [.2126, .7152, .0722]); c = t * (1 + (h - 1) * s * .75)
    if warm is not None: c = c * (1 + np.asarray(warm)[:, None] * [.075, .030, -.035])
    return c


def materials(plain=False):
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        if plain and n in ('蜡', '烛'): V, e = 8.7, 0                                                                                       # 导出的那份没有透出来的光，底色补亮
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in KEEP and n != '主角', 0); N, K = ma.node_tree.nodes, ma.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
        if n in KEEP: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if plain: continue
        if n in ('蜡', '烛'): K.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color']); b.inputs['Coat Weight'].default_value = .28; b.inputs['Coat Roughness'].default_value = .27; b.inputs['Subsurface Weight'].default_value = .30; b.inputs['Subsurface Radius'].default_value = (1, .78, .62); b.inputs['Subsurface Scale'].default_value = .16 if n == '蜡' else .10
        if n in ('石', '廊石'): look.grain(ma, [((.7, .7, .18), .94, 1.05), ((5, 5, 1.6), .97, 1.03)], .05, 0)
        if n in ('蜡', '烛'): drip(ma, b, 1.0 if n == '蜡' else .4)
        if n == '膏': vein(ma, b)
        if n == '银': drip(ma, b, .55, (5.5, 5.5, 5.5))
        if n == '石阶': frost(ma, b)
        if n == '冰地': ice(ma, b)
        if n == '孔光': cloud(ma, b)
        if n == '孔壁': a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(_n(N, K, 'ShaderNodeMath', (a.outputs['Color'], 1 / k.TONE_K), operation='MULTIPLY').outputs[0], x.inputs[0]); x.inputs[6].default_value = (*tint(8.9, (.965, .988, 1.060)), 1); x.inputs[7].default_value = (*tint(9.8, NEUT), 1); K.new(x.outputs[2], b.inputs['Emission Color'])
        if n == '火': w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .42; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(w.outputs['Facing'], x.inputs[0]); x.inputs[6].default_value = (*tint(9.95, (1.015, 1.0, .955)), 1); x.inputs[7].default_value = (*tint(8.9, (1.30, .955, .52)), 1); K.new(x.outputs[2], b.inputs['Emission Color'])      # 火心发白，边上金黄
        if n == '火': q = N.new('ShaderNodeLightPath').outputs['Is Glossy Ray']; K.new(_n(N, K, 'ShaderNodeMath', (q, 6.0, 1.0), operation='MULTIPLY_ADD').outputs[0], b.inputs['Emission Strength']); y = N.new('ShaderNodeMix'); y.data_type = 'RGBA'; K.new(q, y.inputs[0]); K.new(x.outputs[2], y.inputs[6]); y.inputs[7].default_value = (1.0, .66, .34, 1); K.new(y.outputs[2], b.inputs['Emission Color'])                       # 火比图上画得出来的亮得多：地上的倒影照它真正的亮度算，才拖得出一道暖光
    for n, (V, h, *e) in AIR.items():
        ma = out[n] = bpy.data.materials.new(n); ma.use_nodes = True; look.air_(ma, tint(V, h))
        if e: next(q for q in ma.node_tree.nodes if q.type == 'EMISSION').inputs[1].default_value = e[0]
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
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; a = _ramp(N, K, _noise(N, K, co, (.16, 1, .10), 6, .62, 1.2), .34, .66, .15, 1.0); times(N, K, b, a, (.900, .912, .950)); w = _noise(N, K, co, (.30, 1, .22), 7, .66, 2.2); d = _n(N, K, 'ShaderNodeMath', (_n(N, K, 'ShaderNodeMath', (w, .5), operation='SUBTRACT').outputs[0],), operation='ABSOLUTE').outputs[0]; times(N, K, b, _ramp(N, K, d, .0, .022, 0.0, 1.0), (1.045, 1.045, 1.045))


def drip(ma, b, k_, s=(7.5, 7.5, .95)):
    """蜡面上细细的一道道，竖着走：模型上刻不出这么细的，只动法线，让油光碎成一丝丝。银枝也用，三个方向一样密，像捶打出来的。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; q = _n(N, K, 'ShaderNodeBump', ()); q.inputs['Strength'].default_value = .36 * k_; q.inputs['Distance'].default_value = .035; K.new(_noise(N, K, co, s, 4, .55, .35), q.inputs['Height']); K.new(q.outputs[0], b.inputs['Normal']); K.new(q.outputs[0], b.inputs['Coat Normal'])


def frost(ma, b):
    """台阶：淡蓝的石头里一团团霜，夹着几道斜斜的白纹。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; a = _ramp(N, K, _noise(N, K, co, (.55, .55, 2.2), 7, .66, 1.4), .36, .66, 0.0, 1.0); times(N, K, b, a, (.800, .838, .925)); w = _noise(N, K, co, (.75, .75, 1.9), 6, .62, 2.8); d = _n(N, K, 'ShaderNodeMath', (_n(N, K, 'ShaderNodeMath', (w, .5), operation='SUBTRACT').outputs[0],), operation='ABSOLUTE').outputs[0]; times(N, K, b, _ramp(N, K, d, .0, .030, 0.0, 1.0), (1.10, 1.09, 1.06))


def ice(ma, b):
    """冰镜一样的地：面上一团团结着霜，霜底下是冻裂的白纹，几道长长的弧是风刮出来的；细纹从台阶脚下往人这边一丝丝撒开。
    结霜的地方不反光，光的地方像镜子，面上有横着的细波，倒影被它竖着拉长，烛火拖成一道道暖光。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; M_ = lambda op, *a: _n(N, K, 'ShaderNodeMath', a, operation=op).outputs[0]; s = _n(N, K, 'ShaderNodeSeparateXYZ', (co,)); y = M_('SUBTRACT', 15.5, s.outputs[1]); ang = M_('ARCTAN2', s.outputs[0], y); pol = _n(N, K, 'ShaderNodeCombineXYZ', (ang, M_('SQRT', M_('ADD', M_('MULTIPLY', y, y), M_('MULTIPLY', s.outputs[0], s.outputs[0]))), 0.0)).outputs[0]
    a = _noise(N, K, pol, (34, .55, 1), 6, .66, .5); c = _noise(N, K, pol, (7, .9, 1), 5, .6, 1.0); d = _noise(N, K, co, (.22, 2.6, 1), 6, .68, .8); times(N, K, b, _ramp(N, K, a, .36, .62, 0.0, 1.0), (.90, .92, .955)); times(N, K, b, _ramp(N, K, c, .32, .62, 0.0, 1.0), (.92, .935, .965)); times(N, K, b, _ramp(N, K, d, .34, .60, 0.0, 1.0), (.92, .935, .965))
    f = _ramp(N, K, _noise(N, K, co, (.36, .50, 1), 8, .70, 1.5), .50, .67, 0.0, 1.0); times(N, K, b, M_('SUBTRACT', 1.0, f), (1.30, 1.29, 1.23))                                                                                          # 霜
    w = _n(N, K, 'ShaderNodeVectorMath', (co, _n(N, K, 'ShaderNodeVectorMath', (N.new('ShaderNodeTexNoise').outputs[1], (.9, .9, 0)), operation='MULTIPLY').outputs[0]), operation='ADD').outputs[0]; w.node.inputs[1].links[0].from_node.inputs[0].links[0].from_node.inputs['Scale'].default_value = .55; K.new(co, w.node.inputs[1].links[0].from_node.inputs[0].links[0].from_node.inputs['Vector'])
    gone = _ramp(N, K, _noise(N, K, co, (.30, .42, 1), 4, .6, .6), .47, .58, .0, .10)
    for sc, wide, k_ in ((.34, .016, 1.34), (1.05, .020, 1.16)): v_ = N.new('ShaderNodeTexVoronoi'); v_.feature = 'DISTANCE_TO_EDGE'; v_.voronoi_dimensions = '2D'; v_.inputs['Scale'].default_value = sc; K.new(w, v_.inputs['Vector']); times(N, K, b, _ramp(N, K, M_('ADD', v_.outputs['Distance'], gone), .0, wide, 0.0, 1.0), (k_, k_ * .995, k_ * .96))               # 冻裂的白纹，断断续续
    for cx, cy, R in ((-21.0, -6.0, 24.6), (21.6, -5.0, 25.4), (-30.0, 6.0, 33.8), (31.0, 4.0, 34.2)): r = _n(N, K, 'ShaderNodeVectorMath', (co, (cx, cy, 0)), operation='DISTANCE').outputs['Value']; times(N, K, b, _ramp(N, K, M_('ADD', M_('ABSOLUTE', M_('SUBTRACT', r, R)), M_('MULTIPLY', gone, .5)), .0, .055, 0.0, 1.0), (1.22, 1.215, 1.18))                        # 长弧
    K.new(M_('ADD', _ramp(N, K, d, .35, .65, .13, .05), M_('MULTIPLY', f, .34)), b.inputs['Roughness'])
    q = _n(N, K, 'ShaderNodeBump', ()); q.inputs['Strength'].default_value = .35; q.inputs['Distance'].default_value = .006; K.new(_noise(N, K, co, (.55, 7.5, 1), 3, .55, .4), q.inputs['Height']); K.new(q.outputs[0], b.inputs['Normal'])


def cloud(ma, b):
    """孔里的光不是一片死白：一团团云一样往下流。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; f = _ramp(N, K, _noise(N, K, co, (.34, 1, .20), 7, .60, 1.7), .36, .64, 0.0, 1.0); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(f, x.inputs[0]); x.inputs[6].default_value = (*tint(9.74, (.978, .990, 1.030)), 1); x.inputs[7].default_value = (*tint(9.95, (.999, .999, 1.0)), 1); w = _noise(N, K, co, (.24, 1, .085), 5, .58, 1.1); d = _n(N, K, 'ShaderNodeMath', (_n(N, K, 'ShaderNodeMath', (w, .5), operation='SUBTRACT').outputs[0],), operation='ABSOLUTE').outputs[0]; z = N.new('ShaderNodeMix'); z.data_type = 'RGBA'; K.new(_ramp(N, K, d, .0, .045, .9, 0.0), z.inputs[0]); K.new(x.outputs[2], z.inputs[6]); z.inputs[7].default_value = (1.06, 1.06, 1.06, 1); K.new(z.outputs[2], b.inputs['Emission Color'])       # 云里再走几道亮丝


# ---------- 灯 ----------
COLD, WHITE, FLAME = (.865, .905, 1.0), (.972, .970, 1.0), (1.0, .82, .66)


def area(n, loc, at, sx, sy, power, col=WHITE, spread=160, glossy=True):
    o = v.area(loc, at, sx, power, col, n); o.data.shape = 'RECTANGLE'; o.data.size_y = sy; o.data.spread = math.radians(spread); o.visible_camera = False; o.visible_glossy = glossy; return o


def sun(n, d, power, col, soft):
    from mathutils import Vector
    l = bpy.data.lights.new(n, 'SUN'); l.energy = power; l.color = col; l.angle = math.radians(soft); o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); return o


def through(light, names):
    """这盏灯穿过名字这样开头的东西，不被它们挡住。"""
    c = bpy.data.collections.new('穿过_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(tuple(names))]; light.light_linking.blocker_collection = c; return light


def lights(e=1.12, fires=()):
    v.sky(1.16 * e, (.895, .926, 1.0)); s = bpy.context.scene; c = s.cycles; c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces = c.ao_bounces_render = 2; s.world.light_settings.distance = 3.0; s.world.light_settings.ao_factor = 1.0
    y = p.YD - .5; door = ('门板', '孔', '门上的墙', '门洞', '尽头的墙', '银锁边', '银枝', '灯芯圈', '骨', '雾底', '光瀑', '门脚', '薄雾', '侧廊的雾')
    area('孔光_圆', (0, y, p.KZ), (0, -2, 1), 5.0, 5.0, 1100 * e, WHITE, 150, False); area('孔光_缝', (0, y, 12.6), (0, -3, 1.5), 3.4, 12.5, 1200 * e, WHITE, 165, False)
    for q, n in ((-1, '左'), (1, '右')):
        mid = lambda name, k_: area(name + n, (0, 3.0, 9.0), (q * 15, 7.5, 8.0), 9, 13, 900 * k_ * e, WHITE, 170, False); wax = ('蜡', '烛_', '地'); dim = ('侧廊',)
        look.lit(mid('殿心光_', 1.0), wax + dim, True); look.lit(mid('殿心光_蜡_', .50), wax[:2]); look.lit(mid('殿心光_地_', .30), wax[2:])                        # 满殿的光雾：从正中往两边照，柱子和蜡朝里的一面亮；蜡和地少给一半，不和钥匙孔抢
        for name, k_, on in (('泼光_', 2.0, None), ('泼光_蜡_', .8, wax[:2])): l = through(sun(name + n, (q * .78, -1.0, -.42), k_ * e, WHITE, 12), door); look.lit(l, on or ('银锁边', '银枝', '灯芯圈', '门板', *wax[:2], *dim), on is None)       # 从门那边斜着泼过来的光：棱上一道亮线
        for name, k_, on in (('油光_', 1.5, wax[:2]), ('银光_', 1.7, ('银锁边', '银枝', '灯芯圈'))): g = look.lit(sun(name + n, (-q * .55, .80, -.62), k_ * e, WHITE, 8), on); g.visible_diffuse = g.visible_transmission = False                    # 只给蜡和银的一点油亮，不管明暗
        w = 1.0 if q < 0 else .72; area('高窗光_' + n, (q * (p.XC - .8), 8, 32.5), (-q * 5, 9, 6.5), 24, 13, 3170 * w * e, COLD, 150, False)             # 灯片再低一点，它自己的上沿就会在转角的柱子上切出一道硬边
        for i, yy in enumerate((3.4, 10.2, 14.6, 21)): area(f'廊窗光_{n}{i + 1}', (q * (p.XA - .7), yy, 10.5), (q * p.XW, yy - 1.5, 5), 2.2, 8, 30 * e, COLD, 150, False)
    if len(fires):
        from scipy.cluster.vq import kmeans2
        F = np.asarray(fires, float); G = [q[l == i] for q, n in ((F[F[:, 1] > 4.25], 28), (F[F[:, 1] <= 4.25], 6)) if len(q) for l in [kmeans2(q[:, :3] * [1, .7, 1], n, minit='++', seed=4)[1]] for i in range(n)]      # 两头那道蜡烛单独分堆，墙脚的还照原来的分
        for i, q in enumerate(G):
            if len(q): o = q[:, :3].mean(0) + [0, -.55, .60]; l = bpy.data.lights.new(f'烛光_{i + 1}', 'POINT'); l.energy = 4.2 * e * len(q) ** .8; l.color = FLAME; l.shadow_soft_size = .6; b = bpy.data.objects.new(l.name, l); b.location = o; bpy.context.scene.collection.objects.link(b); b.visible_camera = b.visible_glossy = False


def fog():
    look.FOG.update(FOG); look.GLOW.update(GLOW); look.fog(True, True)
