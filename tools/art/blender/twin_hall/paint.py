"""材质、灯、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 和 AIR 这两张表，要改光只改 lights()。
照用户那张图的明度一块块对的：中位 7.2，天窗和矮台最亮（9.5 上下），两边门后和左右边缘沉到 3.5。
光的打法：亮的只有正上方的天窗。光从天窗直落到矮台上，再从殿心往两边漫：两座门朝里的一面亮，朝外的一面和门洞里暗下去；
尽头那圈墙逆着光，沉在蓝灰里，中间的线才亮得出来。
分得开靠三样：墙和云偏蓝灰，石头中性，蜡偏暖一点点。"""
import math, numpy as np, bpy
import plan as p, kit as k, look, stage_view as v
from look import tint, lin
STONE, NEUT, WAX, WARM, COOL = (1.016, 1.0, .976), (1, 1, 1), (1.030, .999, .960), (1.036, .999, .945), (.965, .988, 1.060)
SHADE, ROSE, SLATE = np.array([.97, .985, 1.06]), np.array([1.045, .988, .95]), np.array([.90, .965, 1.13])      # 缝里往哪个颜色偏：石头微蓝，蜡是暖灰，云和墙是蓝灰
CLOUD = SLATE * 1.0
SOFT = .90                                                    # 缝里压暗收到几次方：越小影子越浅
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(石=(7.9, STONE, .60, 0, 0), 石阶=(6.4, (1.010, 1.0, .988), .42, 0, 0), 柱=(8.4, (.998, .994, 1.015), .46, 0, 0), 洞暗=(5.0, (.995, .990, 1.02), .8, 0, 0), 外石=(4.0, (.985, .990, 1.03), .7, 0, 0), 墙石=(7.5, COOL, .75, 0, 0), 墙暗=(4.2, COOL, .8, 0, 0), 帘=(8.4, COOL, .55, 0, 0), 暗帘=(3.9, COOL, .6, 0, 0), 地=(8.2, (.975, .988, 1.045), .12, 0, 0), 矮台=(8.1, (.995, .998, 1.01), .16, 0, 0),
            云=(10, (.978, .992, 1.035), .95, 0, 0), 暗云=(10, (.965, .983, 1.065), .95, 0, 0), 冰棱=(8.0, (.975, .990, 1.035), .55, 0, .16), 暗棱=(5.6, (.970, .988, 1.045), .55, 0, 0), 银=(6.3, (.985, .990, 1.03), .26, .30, .10), 银亮=(9.4, NEUT, .3, 0, 1.0), 银细=(7.0, (.98, .990, 1.035), .4, 0, .16), 天=(9.8, (.985, .995, 1.02), .9, 0, 1.72),
            蜡=(8.6, WAX, .40, 0, .08), 蜡近=(8.6, WAX, .40, 0, .08), 烛=(8.6, WARM, .42, 0, .12), 芯=(2.4, NEUT, .9, 0, 0), 火=(9.85, (1.12, .99, .80), .5, 0, 2.6), 主角=(.5, NEUT, .8, 0, 0))
AIR = dict(光柱=(9.8, (.992, .998, 1.01)), 雾片=(8.3, (.968, .985, 1.050)), 冷雾=(7.4, (.950, .980, 1.075)), 烛晕=(9.6, (1.05, .990, .900)), 光团=(9.8, (.995, .998, 1.0)))      # 雾和光的颜色，后面跟的数是亮几倍
FOG = dict(color=(7.0, (.950, .982, 1.075)), start=24.0, half=95.0)
GLOW = {'from': .92, 'much': .16, 'wide': .42}
KEEP = {'火', '天', '银亮'}                                    # 自己发光、不吃别的光
PAINTED = {'云', '暗云'}                                       # 多亮已经写在点上了（sky.light），灯照不照都一样
WAXY = {'蜡', '蜡近', '烛'}                                      # 蜡近：离镜头几米的，面上的细道道要浅，不然像毛


def rgb(t, warm=None, shade=SHADE):
    """深浅系数 → 顶点颜色（线性，没乘底色）。越深越往 shade 那个颜色偏；warm：挨着火的地方加多少暖。"""
    t = np.asarray(t, float)[:, None] ** (1 if shade is CLOUD else SOFT * (1.15 if shade is ROSE else 1)); s = np.clip((1 - t) / .55, 0, 1); s = s * s * (3 - 2 * s); h = shade / (shade @ [.2126, .7152, .0722]); c = t * (1 + (h - 1) * s * .75)
    if warm is not None: c = c * (1 + np.asarray(warm)[:, None] * [.075, .030, -.035])
    return c
def shade_of(x): return CLOUD if x in PAINTED else ROSE if x in WAXY else SLATE if x in ('帘', '暗帘', '墙石', '墙暗', '冰棱', '暗棱') else SHADE


def _n(N, K, t, a=(), **kw):
    """建一个节点；a：依次接到输入口上的东西（接口或数）。"""
    x = N.new(t); [setattr(x, i, j) for i, j in kw.items()]
    for i, q in enumerate(a):
        if q is None: continue
        if hasattr(q, 'node'): K.new(q, x.inputs[i])
        else: x.inputs[i].default_value = q
    return x
def _ramp(N, K, f, a, b, lo, hi): return _n(N, K, 'ShaderNodeMapRange', (f, a, b, lo, hi), interpolation_type='SMOOTHSTEP').outputs[0]
def _noise(N, K, co, s, detail=5, rough=.6, dist=0.0, w=None): q = _n(N, K, 'ShaderNodeMapping', (co,)); q.inputs['Scale'].default_value = s; x = N.new('ShaderNodeTexNoise'); K.new(q.outputs[0], x.inputs['Vector']); x.inputs['Scale'].default_value = 1; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]


def times(N, K, b, f, col=(1, 1, 1)):
    """底色乘上 f（一个数），深的地方往 col 偏。"""
    src = b.inputs['Base Color'].links[0].from_socket; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; g = N.new('ShaderNodeMix'); g.data_type = 'RGBA'; K.new(f, g.inputs[0]); g.inputs[6].default_value = (*col, 1); g.inputs[7].default_value = (1, 1, 1, 1); K.new(src, x.inputs[6]); K.new(g.outputs[2], x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])


def drip(ma, b, k_, s=(5.0, 5.0, .7), fine=0.0):
    """蜡面上细细的一道道，竖着走：模型上刻不出这么细的，只动法线。fine：再加一层更细的。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; n = _noise(N, K, co, s, 4, .55, .35); n = _n(N, K, 'ShaderNodeMath', (n, _n(N, K, 'ShaderNodeMath', (_noise(N, K, co, tuple(c * 2.6 for c in s), 3, .5, .3), fine), operation='MULTIPLY').outputs[0]), operation='ADD').outputs[0] if fine else n; q = _n(N, K, 'ShaderNodeBump', ()); q.inputs['Strength'].default_value = min(1, .36 * k_); q.inputs['Distance'].default_value = .05 * max(1, .36 * k_); K.new(n, q.inputs['Height']); K.new(q.outputs[0], b.inputs['Normal'])
    if 'Coat Normal' in b.inputs: K.new(q.outputs[0], b.inputs['Coat Normal'])


def marble(ma, b):
    """斜铺的大方砖：深一块浅一块，只差一档多；每块砖里的纹路走向不一样，深色的砖里是一团团卷着的云纹，浅色的里头走几道灰线。砖缝极细。面磨得像冰，倒影竖着拖长。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; M_ = lambda op, *a: _n(N, K, 'ShaderNodeMath', a, operation=op).outputs[0]; s = _n(N, K, 'ShaderNodeSeparateXYZ', (co,)); x, y = s.outputs[0], M_('SUBTRACT', s.outputs[1], p.TY); q = 1 / p.TILE
    a, c = M_('ADD', M_('MULTIPLY', M_('ADD', x, y), q), .5), M_('ADD', M_('MULTIPLY', M_('SUBTRACT', x, y), q), .5); ia, ic = M_('FLOOR', a), M_('FLOOR', c); fa, fc = M_('SUBTRACT', a, ia), M_('SUBTRACT', c, ic); odd = M_('FLOORED_MODULO', M_('ADD', ia, ic), 2.0)                                                                                   # 0 深 1 浅
    idv = _n(N, K, 'ShaderNodeCombineXYZ', (ia, ic, 0.0)).outputs[0]; wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; K.new(idv, wn.inputs['Vector']); rnd = wn.outputs['Value']; rc = wn.outputs['Color']
    off = _n(N, K, 'ShaderNodeVectorMath', (rc, (37.0, 41.0, 19.0)), operation='MULTIPLY').outputs[0]; rot = _n(N, K, 'ShaderNodeVectorRotate', (co, None, None, M_('MULTIPLY', rnd, 6.28))); rot.rotation_type = 'Z_AXIS'; K.new(co, rot.inputs['Vector']); K.new(M_('MULTIPLY', rnd, 6.28), rot.inputs['Angle']); tco = _n(N, K, 'ShaderNodeVectorMath', (rot.outputs[0], off), operation='ADD').outputs[0]
    far = _ramp(N, K, s.outputs[1], 3.0, 22.0, 0.0, .72); lit = M_('ADD', odd, M_('MULTIPLY', M_('SUBTRACT', 1.0, odd), far))                                                                                                                    # 越远深浅差得越少
    base = _n(N, K, 'ShaderNodeMix', (), data_type='RGBA'); K.new(lit, base.inputs[0]); base.inputs[6].default_value = (*tint(8.10, (.978, .990, 1.036)), 1); base.inputs[7].default_value = (*tint(9.20, (.988, .995, 1.018)), 1); K.new(base.outputs[2], b.inputs['Base Color'])
    f = _ramp(N, K, _noise(N, K, tco, (.9, 2.2, 1), 7, .62, 1.6), .32, .68, 0.0, 1.0); times(N, K, b, f, (.80, .825, .875)); g = _ramp(N, K, _noise(N, K, tco, (2.6, 6.0, 1), 6, .60, 2.4), .36, .64, 0.0, 1.0); times(N, K, b, g, (.90, .915, .945)); wv = M_('ABSOLUTE', M_('SUBTRACT', _noise(N, K, tco, (.55, 1.25, 1), 6, .60, 2.6), .5)); times(N, K, b, _ramp(N, K, wv, 0.0, .020, 0.0, 1.0), (.86, .88, .925)); w2 = M_('ABSOLUTE', M_('SUBTRACT', _noise(N, K, tco, (1.5, .8, 1), 5, .62, 2.0), .5)); times(N, K, b, _ramp(N, K, w2, 0.0, .014, 0.0, 1.0), (1.12, 1.115, 1.10)); times(N, K, b, M_('ADD', .93, M_('MULTIPLY', rnd, .10)))
    e = M_('MINIMUM', M_('MINIMUM', fa, M_('SUBTRACT', 1.0, fa)), M_('MINIMUM', fc, M_('SUBTRACT', 1.0, fc))); times(N, K, b, _ramp(N, K, e, .004, .012, 0.0, 1.0), (1.10, 1.10, 1.09))                                                             # 缝：细细一道亮线
    K.new(M_('ADD', .07, M_('MULTIPLY', _ramp(N, K, _noise(N, K, co, (.35, .5, 1), 5, .6, .8), .40, .70, 0.0, 1.0), .16)), b.inputs['Roughness']); u = _n(N, K, 'ShaderNodeBump', ()); u.inputs['Strength'].default_value = .30; u.inputs['Distance'].default_value = .006; K.new(_noise(N, K, co, (.5, 6.5, 1), 3, .55, .4), u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])


def materials(plain=False):
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in KEEP and n not in ('主角', '银细', '地', '矮台'), 0); N, K = ma.node_tree.nodes, ma.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
        for x in N:
            if x.type == 'MIX': x.inputs[7].default_value = (*(c / k.TONE_K for c in tint(V, h)), 1)                                       # v.mat 把乘数封在 1，白的东西会被压到 8 以下，这里放开
        if n in KEEP: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if n in PAINTED: K.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color']); K.remove(b.inputs['Base Color'].links[0]); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Strength'].default_value = 1.15 if n == '云' else 1; b.inputs['Specular IOR Level'].default_value = 0
        if plain: continue
        if n in WAXY or n in ('冰棱', '暗棱', '柱', '帘', '暗帘'): drip(ma, b, {'蜡': 2.4, '蜡近': .8, '烛': .4, '冰棱': .8, '暗棱': .8, '柱': 1.5, '帘': 1.4, '暗帘': 1.4}[n], (5, 5, .55) if n in WAXY else (3.2, 3.2, .30), .35 if n == '蜡' else 0)
        if n in WAXY: K.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color']); b.inputs['Coat Weight'].default_value = .20; b.inputs['Coat Roughness'].default_value = .30; b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (1, .85, .72); b.inputs['Subsurface Scale'].default_value = .10 if n == '烛' else .16
        if n in ('石', '墙石', '外石'): look.grain(ma, [((.6, .6, .16), .92, 1.05), ((4, 4, 1.3), .95, 1.04)], .05, 0)
        if n == '冰棱': K.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color'])
        if n == '地': y = N.new('ShaderNodeTexCoord').outputs['Object']; marble(ma, b); K.new(_ramp(N, K, _n(N, K, 'ShaderNodeSeparateXYZ', (y,)).outputs[1], 5.0, 24.0, .55, .16), b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .05; b.inputs['Coat IOR'].default_value = 1.6
        if n == '火': w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .42; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(w.outputs['Facing'], x.inputs[0]); x.inputs[6].default_value = (*tint(9.95, (1.015, 1.0, .955)), 1); x.inputs[7].default_value = (*tint(9.0, (1.22, .965, .62)), 1); K.new(x.outputs[2], b.inputs['Emission Color'])      # 火心发白，边上淡金
    for n, (V, h, *e) in AIR.items():
        ma = out[n] = bpy.data.materials.new(n); ma.use_nodes = True; look.air_(ma, tint(V, h))
        if e: next(q for q in ma.node_tree.nodes if q.type == 'EMISSION').inputs[1].default_value = e[0]
    return out


# ---------- 灯 ----------
COLD, WHITE, FLAME = (.880, .925, 1.0), (.985, .990, 1.0), (1.0, .84, .68)
def area(n, loc, at, sx, sy, power, col=WHITE, spread=160, glossy=True, disk=False):
    o = v.area(loc, at, sx, power, col, n); o.data.shape = 'ELLIPSE' if disk else 'RECTANGLE'; o.data.size_y = sy; o.data.spread = math.radians(spread); o.visible_camera = False; o.visible_glossy = glossy; return o
def through(light, names):
    """这盏灯穿过名字这样开头的东西，不被它们挡住。"""
    c = bpy.data.collections.new('穿过_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(tuple(names))]; light.light_linking.blocker_collection = c; return light


def only(light, names):
    """这盏灯只照名字这样开头的东西。"""
    c = bpy.data.collections.new('只照_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(tuple(names))]; light.light_linking.receiver_collection = c; return light
def but(light, names): return only(light, [n for n in {o.name for o in bpy.data.objects if o.type == 'MESH'} if not n.startswith(tuple(names))])      # 这盏灯不照这些


def lights(e=1.0, fires=()):
    v.sky(.54 * e, (.890, .930, 1.0)); s = bpy.context.scene; c = s.cycles; c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces = c.ao_bounces_render = 2; s.world.light_settings.distance = 7.0; s.world.light_settings.ao_factor = 1.0
    PILES = ('蜡_里', '蜡_外', '矮墙'); top = lambda n, w: area(n, (0, p.YD, 66), (0, p.YD - 2, 0), 18, 18, w * e, WHITE, 76, False, True); but(top('天窗光', 18500), PILES); only(top('天窗光_蜡', 8000), PILES)                                                                              # 从天窗直落下来
    for q, n in ((-1, '左'), (1, '右')): area('殿心光_' + n, (q * 2, 20, 36), (q * 27, 23, 9), 14, 18, 2700 * e, WHITE, 150, False)                                             # 殿心的光雾往两边照：朝里的一面亮
    for q, n in ((-1, '左'), (1, '右')): area('里蜡光_' + n, (q * 3, 20, 15), (q * 24, 33, 7.5), 7, 9, 1300 * e, WHITE, 110, False); area('塔光_' + n, (q * 5, 19, 40), (q * 31, 27, 40), 9, 12, 2300 * e, WHITE, 110, False)      # 靠殿心的那堆蜡和高处的蜡柱最亮
    for q, n in ((-1, '左'), (1, '右')): only(area('门光_' + n, (q * 6, 12, 25), (q * 30, 26.5, 17), 6, 6, 950 * e, WHITE, 100, False), ('门拱', '门墙', '门檐', '门外柱', '矮墙', '蜡_檐'))                                                # 拱门那几圈圆棱：一面亮、一面黑，才看得出一层层
    for q, n in ((-1, '左'), (1, '右')): only(area('外蜡光_' + n, (q * 6, 20, 18), (q * 32, 15.5, 4.5), 5, 5, 480 * e, WHITE, 90, False), ('蜡_外', '烛_', '小件'))                                                # 外侧那堆：朝殿心的一面亮
    if len(fires):
        from scipy.cluster.vq import kmeans2
        F = np.asarray(fires, float); n = min(24, len(F)); l = kmeans2(F[:, :3], n, minit='++', seed=4)[1]
        for i in range(n):
            q = F[l == i]
            if len(q): o = q[:, :3].mean(0) + [0, -.8, .8]; g = bpy.data.lights.new(f'烛光_{i + 1}', 'POINT'); g.energy = 3.2 * e * len(q) ** .8; g.color = FLAME; g.shadow_soft_size = .8; b = bpy.data.objects.new(g.name, g); b.location = o; bpy.context.scene.collection.objects.link(b); b.visible_camera = b.visible_glossy = False


def fog(): look.FOG.update(FOG); look.GLOW.update(GLOW); look.fog(True, True)
