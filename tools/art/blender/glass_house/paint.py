"""材质、天光、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 这张表。
两套光：'白' 照用户那张图，几乎全白；'暗' 整体压下一档，把最亮的留给火、刀光和出招提示。"""
import math, numpy as np, bpy
import plan as p, kit as k, stage_view as v
COOL, NEUT, WAX, PETAL = (.945, .99, 1.085), (1, 1, 1), (1.03, 1.0, .955), (1.04, 1.0, .935)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(
    白石=(8.5, COOL, .62, 0, 0), 白铁=(8.6, COOL, .42, 0, 0), 细铁=(8.2, COOL, .45, 0, 0), 地砖=(8.8, (.945, .99, 1.09), .13, 0, 0), 暗缝=(7.0, COOL, .9, 0, 0), 台阶=(9.6, COOL, .5, 0, 0), 雕花=(8.1, COOL, .6, 0, 0), 凹底=(6.6, COOL, .8, 0, 0), 龛底=(7.9, COOL, .8, 0, 0),
    蜡=(9.15, WAX, .34, 0, .03), 枯木=(7.2, (.975, .985, 1.045), .7, 0, 0), 花瓣=(9.75, PETAL, .5, 0, .10), 花蕊=(8.8, (1.13, 1.0, .74), .6, 0, .12), 银=(7.4, (.90, .98, 1.12), .24, .8, 0), 嵌银=(6.4, (.97, 1, 1.04), .5, 0, 0), 芯=(3.0, NEUT, .9, 0, 0),
    玻璃=(9.4, (.93, .985, 1.10), .5, 0, 0), 碎玻璃=(7.6, (.92, .985, 1.10), .10, 0, 0), 光柱=(9.0, (.97, .995, 1.05), .5, 0, 0), 灯玻璃=(9.4, NEUT, .4, 0, .5), 火=(9.8, (1.25, .98, .62), .5, 0, 3.0), 雪地=(9.0, COOL, .9, 0, 0), 外树=(8.5, (.93, .985, 1.09), .9, 0, 0),
    主角=(.5, NEUT, .8, 0, 0))
SOFT = {'蜡', '枯木', '花瓣', '花蕊', '外树', '主角'}                      # 整件抹平，不留硬边
SHADE = (.80, .925, 1.16)                                                # 缝里偏冷：深浅系数越低，越往这个颜色偏
# 每套光：背景天色（明度、偏色）、天光多亮、太阳多亮、雾（颜色明度、偏色、从几米起、再走多远淡掉一半）、曝光、缝里的深浅留几成（1 全留，越小越平）
# 太阳 sun、窗外冷光 rim：(方向, 多亮, 影子多软（度）, 颜色)
LIGHT = {'白': dict(sky=(9.7, (.90, .985, 1.17)), amb=1.75, sun=((.46, -.34, -.82), 3.4, 20, (1.0, .985, .95)), rim=None, pane=(9.4, (.90, .985, 1.17)), fog=(9.45, (.91, .988, 1.145), 5.0, 32.0), ev=0.0, ease=.5), '暗': dict(pane=(8.5, (.945, .99, 1.07)), sky=(7.35, (.875, .98, 1.17)), amb=.68, sun=(tuple(p.SUN), 3.3, 8, (1.0, .97, .915)), rim=((.35, -.75, -.55), 1.2, 25, (.86, .94, 1.0)), tree=(18000, (1.0, .97, .915)), fount=(5200, (1.0, .925, .80)), fog=(7.35, (.90, .982, 1.125), 34.0, 30.0), ev=0.0, ease=.85)}


def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92
def tint(V, h=NEUT): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


def materials(plain=False):
    """plain：石纹、霜花、火焰的渐变都不要，只留底色乘顶点色（导出 glb 用，那种格式带不走节点）。"""
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in ('火', '主角', '光柱'), 0); b = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if plain:
            if n in ('玻璃', '碎玻璃'): b.inputs['Alpha'].default_value = .38 if n == '玻璃' else .55
            if n == '火': b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (1.0, .70, .34, 1)
            continue
        if n == '玻璃': pane(ma, b)
        elif n == '火': flame(ma)
        elif n == '光柱': beam(ma, tint(V, h))
        elif n not in ('主角', '灯玻璃'): cold(ma, b)
        if n == '碎玻璃': clear(ma, b, .55)
        if n == '地砖': marble(ma, b)
        if n in ('白石', '雕花', '台阶', '枯木'): grain(ma, b, *((60, .12) if n == '枯木' else (34, .07)))
        if n == '花瓣': glow(ma, b, .22)
        if n in ('蜡', '花瓣'): b.inputs['Subsurface Weight'].default_value = .22; b.inputs['Subsurface Radius'].default_value = (1, .92, .80); b.inputs['Subsurface Scale'].default_value = .05
    return out


def glow(ma, b, f):
    """花瓣薄，背后来的光透得过来。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; o = next(x for x in N if x.type == 'OUTPUT_MATERIAL'); t = N.new('ShaderNodeBsdfTranslucent'); m = N.new('ShaderNodeMixShader'); m.inputs[0].default_value = f; K.new(b.inputs['Base Color'].links[0].from_socket, t.inputs[0]); K.new(b.outputs[0], m.inputs[1]); K.new(t.outputs[0], m.inputs[2]); K.new(m.outputs[0], o.inputs[0])


def cold(ma, b):
    """缝里偏冷：在底色上再乘一层，深浅系数越低越蓝。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; src = b.inputs['Base Color'].links[0].from_socket; a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .25 * k.TONE_K, k.TONE_K, 0, 1; K.new(a.outputs['Color'], r.inputs[0])
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.inputs[6].default_value, m.inputs[7].default_value = (*SHADE, 1), (1, 1, 1, 1); K.new(r.outputs[0], m.inputs[0]); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; K.new(src, x.inputs[6]); K.new(m.outputs[2], x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])


def tone_of(N, K, lo=0.0, hi=1.0, a=0.0, b=1.0):
    """顶点色里存的系数，从 lo..hi 换算到 a..b。"""
    c = N.new('ShaderNodeVertexColor'); c.layer_name = 'tone'; r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = lo * k.TONE_K, hi * k.TONE_K, a, b; K.new(c.outputs['Color'], r.inputs[0]); return r.outputs[0]


def math_(N, K, op, a, b=0.0):
    x = N.new('ShaderNodeMath'); x.operation = op; [K.new(q, x.inputs[i]) if hasattr(q, 'node') else setattr(x.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return x.outputs[0]


def noise(N, K, scale, detail=3.0, vec=None, dist=0.0):
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = dist; c = vec or N.new('ShaderNodeTexCoord').outputs['Object']; K.new(c, n.inputs['Vector']); return n.outputs[0]


def out_of(N): return next(x for x in N if x.type == 'OUTPUT_MATERIAL').inputs[0]


def pane(ma, b):
    """磨砂琉璃：不折射，薄薄一层半透明。磨砂越厚越白，边上比当中厚，面上还有一团团霜；厚薄存在顶点色里。自己发一层固定的亮，不去算打在上头的光，所以隔着几层也没有噪点。
    挡一部分太阳：碎掉的地方漏下来的光就比别处亮。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; f = math_(N, K, 'ADD', tone_of(N, K, 0, 1, .20, .92), math_(N, K, 'MULTIPLY', math_(N, K, 'SUBTRACT', noise(N, K, .9, 4, dist=.6), .5), .75)); t = N.new('ShaderNodeBsdfTransparent'); e = N.new('ShaderNodeEmission'); e.name = '琉璃的亮'; m = N.new('ShaderNodeMixShader'); K.new(math_(N, K, 'MINIMUM', math_(N, K, 'MAXIMUM', f, .06), .96), m.inputs[0]); K.new(tone_of(N, K, .25, 1, .93, 1.05), e.inputs[1]); K.new(t.outputs[0], m.inputs[1]); K.new(e.outputs[0], m.inputs[2])
    lp = N.new('ShaderNodeLightPath'); s = N.new('ShaderNodeBsdfTransparent'); s.inputs[0].default_value = (.36, .40, .46, 1); q = N.new('ShaderNodeMixShader'); K.new(lp.outputs['Is Shadow Ray'], q.inputs[0]); K.new(m.outputs[0], q.inputs[1]); K.new(s.outputs[0], q.inputs[2]); K.new(q.outputs[0], out_of(N))


def clear(ma, b, f):
    """地上的碎琉璃：一半透。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; t = N.new('ShaderNodeBsdfTransparent'); m = N.new('ShaderNodeMixShader'); m.inputs[0].default_value = f; K.new(t.outputs[0], m.inputs[1]); K.new(b.outputs[0], m.inputs[2]); K.new(m.outputs[0], out_of(N))


def flame(ma):
    """烛焰：根上发蓝，当中白亮，往尖上越来越暖。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0; r.color_ramp.elements[0].color = (.16, .24, .80, 1); r.color_ramp.elements[1].position = 1; r.color_ramp.elements[1].color = (1.25, .52, .13, 1)
    for x, c in ((.12, (.75, .52, .42)), (.30, (1.50, 1.24, .82)), (.62, (1.45, 1.02, .50))): r.color_ramp.elements.new(x).color = (*c, 1)
    K.new(tone_of(N, K), r.inputs[0]); e = N.new('ShaderNodeEmission'); e.name = '火的亮'; K.new(r.outputs[0], e.inputs[0]); K.new(e.outputs[0], out_of(N))


def beam(ma, col):
    """光柱：只往画面上加一点亮，正对着看的地方厚、边上薄。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; K.new(g.outputs['Normal'], d.inputs[0]); K.new(g.outputs['Incoming'], d.inputs[1]); v0 = N.new('ShaderNodeValue'); v0.name = '光柱多亮'; v0.outputs[0].default_value = .095
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); K.new(math_(N, K, 'MULTIPLY', math_(N, K, 'MULTIPLY', tone_of(N, K), v0.outputs[0]), math_(N, K, 'POWER', math_(N, K, 'ABSOLUTE', d.outputs['Value']), 1.4)), e.inputs[1]); a = N.new('ShaderNodeAddShader'); K.new(N.new('ShaderNodeBsdfTransparent').outputs[0], a.inputs[0]); K.new(e.outputs[0], a.inputs[1]); K.new(a.outputs[0], out_of(N))


def marble(ma, b):
    """地砖的石纹：每块砖自己一片花，淡淡的云和几道细筋；云深的地方磨得没那么亮。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; c = N.new('ShaderNodeTexCoord').outputs['Object']; h = N.new('ShaderNodeVectorMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = (1 / 1.5, 1 / 1.5, 0); h.inputs[2].default_value = (.10, 0, 0); K.new(c, h.inputs[0]); f = N.new('ShaderNodeVectorMath'); f.operation = 'FLOOR'; K.new(h.outputs[0], f.inputs[0]); w = N.new('ShaderNodeTexWhiteNoise'); K.new(f.outputs[0], w.inputs[0]); o = N.new('ShaderNodeVectorMath'); o.operation = 'MULTIPLY_ADD'; o.inputs[1].default_value = (30, 30, 30); K.new(w.outputs['Color'], o.inputs[0]); K.new(c, o.inputs[2]); q = o.outputs[0]
    cl = noise(N, K, .8, 5, q, .8); ve = noise(N, K, 1.1, 6, q, 1.8); ve = math_(N, K, 'POWER', math_(N, K, 'SUBTRACT', 1.0, math_(N, K, 'ABSOLUTE', math_(N, K, 'MULTIPLY', math_(N, K, 'SUBTRACT', ve, .5), 2.0))), 26.0); dk = math_(N, K, 'ADD', math_(N, K, 'MULTIPLY', ve, .13), math_(N, K, 'MULTIPLY', math_(N, K, 'MAXIMUM', math_(N, K, 'SUBTRACT', cl, .45), 0.0), .30))
    s = b.inputs['Base Color'].links[0].from_socket; m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[7].default_value = (.42, .50, .68, 1); K.new(dk, m.inputs[0]); K.new(s, m.inputs[6]); K.new(m.outputs[2], b.inputs['Base Color']); K.new(math_(N, K, 'ADD', .085, math_(N, K, 'MULTIPLY', cl, .15)), b.inputs['Roughness'])


def grain(ma, b, scale, strength):
    """石头和木头面上的细颗粒，走近才看得出。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = .02; K.new(noise(N, K, scale, 3), u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])


def candles(P):
    """每一伙点着的蜡烛旁边放一盏小暖灯，把蜡烤出一点暖色。"""
    from scipy.cluster.hierarchy import fcluster, linkage
    for n, q in P.items():
        for m, x in q.meshes:
            if x != '火': continue
            V, _, _, C = m.arrays(); W = np.stack([V[np.abs(C - .5) < .06].mean(0) @ T[:3, :3].T + T[:3, 3] for T in (q.at or [np.eye(4)])]); g = fcluster(linkage(W, 'single'), .9, 'distance') if len(W) > 1 else [1]
            for i in set(g): w = W[np.asarray(g) == i]; c = w.mean(0); l = bpy.data.lights.new('烛光', 'POINT'); l.energy = 26 if '灯' in n else 2.6 * len(w) ** .7 * (1.6 if c[1] > 15 else 1); l.color = (1.0, .74, .42); l.shadow_soft_size = .30 if '灯' in n else .12; o = bpy.data.objects.new('烛光', l); bpy.context.scene.collection.objects.link(o); o.location = c + np.array([0, 0, .05])


def lights(kind='白'):
    """天光从四面八方透过玻璃进来；冬日从左前上方斜着照，把花和蜡的起伏打出来；窗外再来一道冷光勾边。镜头直接看到的天色和照亮屋里的天光分开给。"""
    from mathutils import Vector
    q = LIGHT[kind]; v.sky(1.0, tint(*q['sky'])); w = bpy.context.scene.world.node_tree; N, K = w.nodes, w.links; bg = N['Background']; lp = N.new('ShaderNodeLightPath'); m = N.new('ShaderNodeMapRange'); m.inputs[3].default_value, m.inputs[4].default_value = q['amb'], 1.0; K.new(lp.outputs['Is Camera Ray'], m.inputs[0]); K.new(m.outputs[0], bg.inputs[1])
    e = bpy.data.materials['玻璃'].node_tree.nodes.get('琉璃的亮')                 # 从 glb 读回来的没有这个节点
    if e: e.inputs[0].default_value = (*tint(*q['pane']), 1)
    for n, x in (('冬日', q['sun']), ('窗外', q['rim'])):
        if x: l = bpy.data.lights.new(n, 'SUN'); l.energy, l.angle, l.color = x[1], math.radians(x[2]), x[3]; o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(x[0]).to_track_quat('-Z', 'Y').to_euler()
    if q.get('tree'):                                                                                                       # 太阳从最大那处豁口漏进来，正落在当中那棵树上：只照这一小片，把树从墙前面拎出来
        l = bpy.data.lights.new('落在树上的光', 'SPOT'); l.energy, l.color = q['tree']; l.spot_size, l.spot_blend, l.shadow_soft_size = math.radians(27), .9, .5; o = bpy.data.objects.new(l.name, l); bpy.context.scene.collection.objects.link(o); a, b = Vector((-10.0, 14.4, 20.6)), Vector((-1.6, 26.0, 9.4)); o.location = a; o.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    if q.get('fount'):                                                                                                      # 左前那座喷泉在门厅的暗角里，也漏一束下来，不然和身后的阶梯糊在一起
        l = bpy.data.lights.new('落在喷泉上的光', 'SPOT'); l.energy, l.color = q['fount']; l.spot_size, l.spot_blend, l.shadow_soft_size = math.radians(25), .85, .28; o = bpy.data.objects.new(l.name, l); bpy.context.scene.collection.objects.link(o); a, b = Vector((-13.2, -4.3, 11.2)), Vector((-9.6, 3.3, 1.35)); o.location = a; o.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()


def fog(kind='白', far=220.0, back=0.0):
    """雾做在合成里：离镜头越远，越往雾的颜色里混。天本来就是雾的颜色，所以不用管透明。隔着半透明的玻璃量远近会有噪点，先降一遍噪。比大小用的主角不吃雾：游戏里他是单独一层。"""
    s = bpy.context.scene; w = s.world; vl = s.view_layers[0]; vl.use_pass_mist = True; w.mist_settings.start = 0; w.mist_settings.depth = far; w.mist_settings.falloff = 'LINEAR'; s.render.image_settings.color_mode = 'RGB'; V, h, st, half = LIGHT[kind]['fog']
    t = bpy.data.node_groups.new('雾', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N, K = t.nodes, t.links; r = N.new('CompositorNodeRLayers'); o = N.new('NodeGroupOutput')
    def m(op, a, b): x = N.new('ShaderNodeMath'); x.operation = op; [K.new(q, x.inputs[i]) if hasattr(q, 'node') else setattr(x.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return x.outputs[0]
    dn = N.new('CompositorNodeDenoise'); K.new(r.outputs['Mist'], dn.inputs['Image']); d = m('MULTIPLY', dn.outputs[0], far); f = m('SUBTRACT', 1.0, m('POWER', .5, m('DIVIDE', m('MAXIMUM', m('SUBTRACT', d, st + back), 0.0), half))); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'
    if '主角_比大小' in bpy.data.meshes: vl.use_pass_cryptomatte_object = True; y = N.new('CompositorNodeCryptomatteV2'); y.matte_id = ','.join(o.name for o in bpy.data.objects if o.name.startswith('主角_比大小')); f = m('MULTIPLY', f, m('SUBTRACT', 1.0, y.outputs['Matte']))
    K.new(f, x.inputs[0]); K.new(r.outputs['Image'], x.inputs[6]); x.inputs[7].default_value = (*tint(V, h), 1); K.new(shoulder(N, K, m, x.outputs[2]), o.inputs[0]); s.compositing_node_group = t; s.render.compositor_device = 'CPU'


KNEE = .60                                     # 从多亮开始收


def shoulder(N, K, m, src):
    """高光慢慢收住，不一刀切白：花瓣和蜡最亮的地方还看得见起伏。"""
    a, b = N.new('CompositorNodeSeparateColor'), N.new('CompositorNodeCombineColor'); K.new(src, a.inputs[0])
    for i in range(3): c = a.outputs[i]; K.new(m('ADD', m('MINIMUM', c, KNEE), m('MULTIPLY', 1 - KNEE, m('SUBTRACT', 1.0, m('POWER', math.e, m('MULTIPLY', m('MAXIMUM', m('SUBTRACT', c, KNEE), 0.0), -1 / (1 - KNEE)))))), b.inputs[i])
    return b.outputs[0]


def place(P, ma, hide=(), ease=1.0):
    """放进场景，返回 {名字: [物体]}。ease：缝里的深浅留几成。"""
    import mathutils
    out = {}; root = bpy.context.scene.collection
    for n, q in P.items():
        if n in hide: continue
        for m, x in q.meshes:
            if ease != 1 and x not in ('玻璃', '火', '光柱'): m.C = [np.asarray(c) ** ease for c in m.C]
        c = bpy.data.collections.get(q.group) or bpy.data.collections.new(q.group)
        if c.name not in root.children: root.children.link(c)
        me = k.to_mesh(n, [(m, i, 180 if x in SOFT else 40) for i, (m, x) in enumerate(q.meshes)]); [me.materials.append(ma[x]) for _, x in q.meshes]; out[n] = []
        for i, T in enumerate(q.at or [None]):
            o = bpy.data.objects.new(n if len(q.at or [0]) == 1 else f'{n}_{i + 1}', me); c.objects.link(o); out[n].append(o)
            if T is not None: o.matrix_world = mathutils.Matrix(T.tolist())
            if q.group in ('玻璃', '光柱'): o.visible_shadow = n in ('穹顶_玻璃', '前厅顶_玻璃'); o.visible_diffuse = o.visible_glossy = False                             # 玻璃只给镜头看；头顶那一层还挡掉一半太阳
    return out
