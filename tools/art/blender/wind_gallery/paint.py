"""材质、太阳和天光、远处的雾。
深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS；照用户 12-23 给的那张图一块块量出来对的，他前两间都选了“照图那么亮”。
光的打法：太阳在灯罩后头，左上方，穿过镂孔落到石台上，一地都是花影；人看到的那一面墙是背阴的，靠天和脚底下那片白云映亮。
分得开靠颜色：远处的肋一根比一根蓝白，石头偏冷紫，蜡是唯一一点暖。石头自己不发光。"""
import math, numpy as np, bpy
import plan as p, kit as k, look, stage_view as v
from look import tint, lin
STONE, NEUT, WAX, WARM = (.992, .990, 1.034), (1, 1, 1), (1.030, .998, .962), (1.040, 1.000, .945)
SHADE, ROSE = np.array([.94, .955, 1.10]), np.array([1.10, .985, .90])          # 缝里往这个颜色偏：石头的影子是蓝紫的，蜡的影子是暖灰
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(石=(7.0, STONE, .30, .15, 0), 银=(7.0, (.994, .991, 1.022), .24, .45, 0), 细银=(6.8, (.985, .991, 1.040), .36, .20, 0), 栏=(7.45, (.990, .988, 1.040), .34, .25, 0), 石阶=(7.7, (.997, .990, 1.022), .24, 0, 0), 地=(9.1, (.999, .990, 1.010), .12, 0, 0),
            线=(9.6, (.985, .992, 1.04), .30, 0, .22), 蜡=(9.3, (1.056, .998, .918), .36, 0, .08), 烛=(9.2, WARM, .42, 0, .10), 芯=(2.0, NEUT, .9, 0, 0), 火=(9.6, (1.30, .96, .55), .5, 0, 1.6), 主角=(.5, NEUT, .8, 0, 0))
AIR = dict(雾片=(9.35, (.968, .985, 1.045)), 罩里=(6.5, (.930, .965, 1.110)))          # 贴着塔翻的雾；灯罩里头那团蓝灰的雾气
FOG = dict(color=(9.0, (.965, .985, 1.050)), start=30.0, half=88.0)            # 远处化进去的颜色、从几米开始、再走多远淡掉一半
KEEP = {'火'}
SUN, SUN_K, SUN_COL = (.62, -.42, -.95), 4.6, (1.0, .960, .905)
SKY_K, SKY_SAT, SKY_TINT = 1.5, .28, (1.0, .985, .960)                          # 天光有多亮、留几成蓝、往哪边偏一点
END_K = 9500                                                                   # 石台尽头那片云映在地上的光
CLOUD, CLOUD_K, CLOUD_COL = (-.75, .55, -.30), 1.1, (1.0, .985, .965)            # 云海反上来的一大片软光，从人右边来：肋和蜡朝云海的一面亮，朝里的一面暗


def rgb(t, warm=None, shade=SHADE):
    """深浅系数 → 顶点颜色（线性，没乘底色）。越深越往 shade 那个颜色偏；warm：挨着火的地方加多少暖。"""
    t = np.asarray(t, float)[:, None] ** (.34 if shade is ROSE else .62); s = np.clip((1 - t) / .55, 0, 1); s = s * s * (3 - 2 * s); h = shade / (shade @ [.2126, .7152, .0722]); c = t * (1 + (h - 1) * s * .75)
    if warm is not None: c = c * (1 + np.asarray(warm)[:, None] * [.10, .035, -.06])
    return c


def _n(N, K, t, a=(), **kw):
    x = N.new(t); [setattr(x, i, j) for i, j in kw.items()]
    for i, q in enumerate(a):
        if q is None: continue
        if hasattr(q, 'node'): K.new(q, x.inputs[i])
        else: x.inputs[i].default_value = q
    return x
def _ramp(N, K, f, a, b, lo, hi): return _n(N, K, 'ShaderNodeMapRange', (f, a, b, lo, hi), interpolation_type='SMOOTHSTEP').outputs[0]
def _noise(N, K, co, s, detail=5, rough=.6, dist=0.0): q = _n(N, K, 'ShaderNodeMapping', (co,)); q.inputs['Scale'].default_value = s; x = N.new('ShaderNodeTexNoise'); K.new(q.outputs[0], x.inputs['Vector']); x.inputs['Scale'].default_value = 1; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]
def _m(N, K, op, *a): return _n(N, K, 'ShaderNodeMath', a, operation=op).outputs[0]


def times(N, K, b, f, col=(1, 1, 1)):
    """底色乘上 f（一个数），f 小的地方往 col 偏。"""
    src = b.inputs['Base Color'].links[0].from_socket; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; g = N.new('ShaderNodeMix'); g.data_type = 'RGBA'; K.new(f, g.inputs[0]); g.inputs[6].default_value = (*col, 1); g.inputs[7].default_value = (1, 1, 1, 1); K.new(src, x.inputs[6]); K.new(g.outputs[2], x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])


def bump(N, K, b, h, much, dist): q = _n(N, K, 'ShaderNodeBump', ()); q.inputs['Strength'].default_value = much; q.inputs['Distance'].default_value = dist; K.new(h, q.inputs['Height']); K.new(q.outputs[0], b.inputs['Normal']); return q


def marble(ma, b, slab=(3.4, 2.1), joint=.012, tread=False):
    """白石板：一块块错开缝铺，每块的纹自己斜着走，深浅差一点；踩得多的地方亮，纹里灰里带紫。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; M_ = lambda op, *a: _m(N, K, op, *a); s = _n(N, K, 'ShaderNodeSeparateXYZ', (co,)); X, Y, Z = s.outputs; edge = None; cell = None
    if not tread:
        row = M_('DIVIDE', X, slab[1]); r = M_('FLOOR', row); u = M_('ADD', M_('DIVIDE', Y, slab[0]), M_('MULTIPLY', r, .37)); c_ = M_('FLOOR', u); cell = _n(N, K, 'ShaderNodeCombineXYZ', (r, c_, 0.0)).outputs[0]
        far = lambda q, w: M_('MULTIPLY', M_('SUBTRACT', .5, M_('ABSOLUTE', M_('SUBTRACT', M_('FRACT', q), .5))), w); edge = M_('MINIMUM', far(row, slab[1]), far(u, slab[0]))
        h = N.new('ShaderNodeTexWhiteNoise'); h.noise_dimensions = '3D'; K.new(cell, h.inputs['Vector']); off = _n(N, K, 'ShaderNodeVectorMath', (h.outputs['Color'], (7, 7, 7)), operation='MULTIPLY').outputs[0]; co2 = _n(N, K, 'ShaderNodeVectorMath', (co, off), operation='ADD').outputs[0]; times(N, K, b, h.outputs['Value'], (.930, .925, .945))
    else: co2 = co
    w = _noise(N, K, co2, (.55, .34, .9), 7, .62, 1.6); d = M_('ABSOLUTE', M_('SUBTRACT', w, .5)); times(N, K, b, _ramp(N, K, d, .0, .035, 0.0, 1.0), (.80, .795, .845)); w2 = _noise(N, K, co2, (1.4, .8, 2.0), 6, .6, 2.4); d2 = M_('ABSOLUTE', M_('SUBTRACT', w2, .5)); times(N, K, b, _ramp(N, K, d2, .0, .020, 0.0, 1.0), (.915, .91, .94)); times(N, K, b, _ramp(N, K, _noise(N, K, co2, (.42, .30, .6), 5, .6, .8), .32, .68, 0.0, 1.0), (.885, .885, .925))
    K.new(_ramp(N, K, _noise(N, K, co, (.5, .35, 1), 5, .62, .6), .30, .70, .07, .26), b.inputs['Roughness'])
    if edge is not None: times(N, K, b, _ramp(N, K, edge, joint * .5, joint, 0.0, 1.0), (.46, .46, .52)); bump(N, K, b, _ramp(N, K, edge, .0, joint * 2, 0.0, 1.0), .5, .004)


def wear(ma, b, s, lo, col, rough=.10, bmp=.03):
    """石头和银：大块的深浅、细的砂，凹凸一点点。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; a = _noise(N, K, co, s, 5, .62, .6); times(N, K, b, _ramp(N, K, a, .32, .66, lo, 1.0), col); r0 = b.inputs['Roughness'].default_value; f = _noise(N, K, co, (7, 7, 3), 4, .6); K.new(_ramp(N, K, f, .3, .7, r0 + rough, r0 - rough), b.inputs['Roughness']); bump(N, K, b, f, bmp * 5, .004)


def drip(ma, b, k_, s=(8.5, 8.5, 1.1)):
    """蜡面上细细的一道道，竖着走：只动法线，让油光碎成一丝丝。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord').outputs['Object']; q = bump(N, K, b, _noise(N, K, co, s, 4, .55, .35), .36 * k_, .035); K.new(q.outputs[0], b.inputs['Coat Normal'])


def haze(ma, on=1.0):
    """远处一点点化进蓝白里：离镜头越远越淡。只对镜头看见的算，倒影和光不受影响。"""
    t = bpy.data.node_groups.get('远雾')
    if t is None:
        t = bpy.data.node_groups.new('远雾', 'ShaderNodeTree'); t.interface.new_socket('面', in_out='INPUT', socket_type='NodeSocketShader'); t.interface.new_socket('面', in_out='OUTPUT', socket_type='NodeSocketShader'); N, K = t.nodes, t.links; i, o = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); d = N.new('ShaderNodeCameraData').outputs['View Distance']; cam = N.new('ShaderNodeLightPath').outputs['Is Camera Ray']
        near = N.new('ShaderNodeValue'); near.name = near.label = '从几米开始'; near.outputs[0].default_value = FOG['start']; much = N.new('ShaderNodeValue'); much.name = much.label = '雾有多浓'; much.outputs[0].default_value = on; f = _m(N, K, 'SUBTRACT', 1.0, _m(N, K, 'POWER', .5, _m(N, K, 'DIVIDE', _m(N, K, 'MAXIMUM', _m(N, K, 'SUBTRACT', d, near.outputs[0]), 0.0), FOG['half']))); f = _m(N, K, 'MULTIPLY', _m(N, K, 'MULTIPLY', f, cam), much.outputs[0]); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*tint(*FOG['color']), 1); K.new(_n(N, K, 'ShaderNodeMixShader', (f, i.outputs[0], e.outputs[0])).outputs[0], o.inputs[0])
    N, K = ma.node_tree.nodes, ma.node_tree.links; out = next(x for x in N if x.type == 'OUTPUT_MATERIAL'); q = N.new('ShaderNodeGroup'); q.node_tree = t; src = out.inputs[0].links[0].from_socket; K.new(src, q.inputs[0]); K.new(q.outputs[0], out.inputs[0])


def push(start):
    t = bpy.data.node_groups.get('远雾')
    if t: t.nodes['从几米开始'].outputs[0].default_value = start


def materials(plain=False, fog=True):
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in KEEP and n != '主角', 0); N, K = ma.node_tree.nodes, ma.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
        if n in KEEP: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if plain: continue
        if n in ('蜡', '烛'): K.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color']); b.inputs['Coat Weight'].default_value = .25; b.inputs['Coat Roughness'].default_value = .27; b.inputs['Subsurface Weight'].default_value = .35; b.inputs['Subsurface Radius'].default_value = (1, .74, .54); b.inputs['Subsurface Scale'].default_value = .14; drip(ma, b, 1.0 if n == '蜡' else .4)
        if n == '石': wear(ma, b, (.55, .55, .14), .0, (.86, .87, .915))
        if n in ('银', '细银'): wear(ma, b, (.9, .9, .5), .0, (.88, .895, .94), .10, .02)
        if n == '栏': wear(ma, b, (2.2, 2.2, 2.2), .0, (.74, .76, .82), .12, .04)
        if n == '地': marble(ma, b)
        if n == '石阶': marble(ma, b, tread=True)
        if n == '火': w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .42; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; K.new(w.outputs['Facing'], x.inputs[0]); x.inputs[6].default_value = (1.0, .93, .74, 1); x.inputs[7].default_value = (1.0, .55, .16, 1); K.new(x.outputs[2], b.inputs['Emission Color'])
        if fog: haze(ma)
    for n, (V, h) in AIR.items(): ma = out[n] = bpy.data.materials.new(n); ma.use_nodes = True; look.air_(ma, tint(V, h))
    return out


# ---------- 太阳和天 ----------
def sun(n, d, power, col, soft):
    from mathutils import Vector
    l = bpy.data.lights.new(n, 'SUN'); l.energy = power; l.color = col; l.angle = math.radians(soft); o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.location = (-20, 10, 45); o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); return o


def lights():
    """一个太阳，加一张 360 度的天：照亮东西用小的那张，镜头看见的是大的那张。"""
    import sky
    s = bpy.context.scene; w = s.world; w.use_nodes = True; N, K = w.node_tree.nodes, w.node_tree.links; N.clear(); co = N.new('ShaderNodeTexCoord'); B = []
    for f, g in ((sky.SMALL, SKY_K), (sky.FILE, 1.0)): t = N.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(f, check_existing=True); t.image.colorspace_settings.name = 'Linear Rec.709'; K.new(co.outputs['Generated'], t.inputs[0]); b = N.new('ShaderNodeBackground'); b.inputs[1].default_value = g; K.new(t.outputs[0], b.inputs[0]); B.append(b)
    h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = SKY_SAT; K.new(B[0].inputs[0].links[0].from_socket, h.inputs['Color']); m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[0].default_value = 1; m.inputs[7].default_value = (*SKY_TINT, 1); K.new(h.outputs[0], m.inputs[6]); K.new(m.outputs[2], B[0].inputs[0])
    x = _n(N, K, 'ShaderNodeMixShader', (N.new('ShaderNodeLightPath').outputs['Is Camera Ray'], B[0].outputs[0], B[1].outputs[0])); K.new(x.outputs[0], N.new('ShaderNodeOutputWorld').inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512
    a = through(sun('太阳', SUN, SUN_K, SUN_COL, .55), ('细格',)); look.lit(a, ('细格',), True);            # 最里头那层细格子不挡太阳、也不吃太阳：它是衬在后头的一片影
    b = sun('云光', CLOUD, CLOUD_K, CLOUD_COL, 28); b.visible_glossy = False
    e = bpy.data.lights.new('尽头的云光', 'AREA'); e.shape = 'RECTANGLE'; e.size, e.size_y = 16, 9; e.energy = END_K; e.color = (1.0, .99, .975); o = bpy.data.objects.new('尽头的云光', e); s.collection.objects.link(o); o.location = (-1.5, 35, 11); from mathutils import Vector; o.rotation_euler = (Vector((-6, 17, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; look.lit(o, ('地面', '台阶'), False); return a      # 石台走到尽头，墙和小露台当中那道口子外头全是云，地面越远越白


def through(light, names):
    """这盏灯穿过名字这样开头的东西，不被它们挡住。"""
    c = bpy.data.collections.new('穿过_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(tuple(names))]; light.light_linking.blocker_collection = c; return light
