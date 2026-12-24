"""材质、灯、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 这张表。
光只有一个来处：右墙高处五扇窗。它斜着照亮雕像、线和两边布山的顶，别处靠碎布弹起来的一点冷光，黑石留着看得见的灰。"""
import math, numpy as np, bpy
import plan as p, kit as k, stage_view as v
COOL, NEUT, SILK, PALE, BLUE = (.955, .985, 1.075), (1, 1, 1), (1.015, 1.0, .975), (.99, .998, 1.01), (.91, .98, 1.11)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(
    黑石=(1.8, COOL, .58, 0, 0), 肋石=(2.8, COOL, .5, 0, 0), 黑石近=(2.4, (.96, .985, 1.06), .52, 0, 0), 拱面=(1.1, COOL, .8, 0, 0), 黑石地=(2.7, COOL, .16, 0, 0), 台沿石=(2.0, COOL, .5, 0, 0), 踏步石=(3.4, COOL, .36, 0, 0), 铁=(1.3, COOL, .42, .5, 0), 窗=(9.7, (.90, .985, 1.17), .5, 0, 1.0),
    像=(8.0, (.985, .997, 1.03), .50, 0, 0), 像裙=(8.0, (.985, .997, 1.03), .56, 0, 0), 白绸=(8.0, SILK, .72, 0, 0), 灰绸=(7.4, PALE, .74, 0, 0), 蓝灰绸=(6.6, BLUE, .74, 0, 0), 白线=(8.2, SILK, .7, 0, 0), 轴木=(4.3, (1.10, 1.0, .88), .6, 0, 0), 积线=(8.6, (.98, .998, 1.03), .85, 0, 0), 蜡=(7.6, (.99, .998, 1.02), .38, 0, 0),
    银线=(6.8, (.97, 1, 1.03), .40, .2, .03), 经线=(5.0, (.95, .99, 1.07), .5, 0, .0), 断线=(4.6, (.95, .99, 1.07), .7, 0, 0), 光柱=(9.0, (.90, .985, 1.17), .5, 0, 0), 雾片=(5.2, (.90, .975, 1.11), 1, 0, 0), 主角=(.5, NEUT, .8, 0, 0))
SOFT = {'白绸', '灰绸', '蓝灰绸', '白线', '积线', '蜡', '像裙', '主角', '银线', '经线', '断线'}                      # 整件抹平，不留硬边
SHADE = (.94, .98, 1.04)                                                 # 缝里偏冷
FOG = dict(color=(1.45, (.92, .98, 1.09)), start=22.0, half=34.0)         # 雾的明度和偏色、从离镜头几米起、再走多远淡掉一半


def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92
def tint(V, h=NEUT): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


def materials(plain=False):
    """plain：石纹这些节点都不要，只留底色乘顶点色（导出 glb 用）。"""
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in ('窗', '主角', '光柱', '雾片'), 0); b = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if plain: continue
        if n == '窗': glow(ma, tint(V, h))
        elif n == '光柱': beam(ma, tint(V, h))
        elif n == '雾片': haze(ma, tint(V, h))
        elif n != '主角': cold(ma, b)
        if n in ('黑石', '肋石', '黑石近', '拱面', '台沿石', '踏步石', '黑石地'): stone(ma, b, n)
        if n in ('像', '像裙'): cracks(ma, b)
        if n in ('白绸', '灰绸', '蓝灰绸'): sheer(ma, b, .22)
        if n == '积线': fluff(ma, b)
    return out


def out_of(N): return next(x for x in N if x.type == 'OUTPUT_MATERIAL').inputs[0]
def math_(N, K, op, a, b=0.0):
    x = N.new('ShaderNodeMath'); x.operation = op; [K.new(q, x.inputs[i]) if hasattr(q, 'node') else setattr(x.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return x.outputs[0]
def noise(N, K, scale, detail=3.0, vec=None, dist=0.0):
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = dist; K.new(vec or N.new('ShaderNodeTexCoord').outputs['Object'], n.inputs['Vector']); return n.outputs[0]
def times(N, K, b, fac):
    """底色再乘一层。"""
    s = b.inputs['Base Color'].links[0].from_socket; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; K.new(s, x.inputs[6]); K.new(fac, x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])
def span(N, K, x, a, b, c, d): r = N.new('ShaderNodeMapRange'); [setattr(r.inputs[i + 1], 'default_value', q) for i, q in enumerate((a, b, c, d))]; K.new(x, r.inputs[0]); return r.outputs[0]


def cold(ma, b):
    """缝里偏冷：在底色上再乘一层，深浅系数越低越蓝。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; f = span(N, K, a.outputs['Color'], .25 * k.TONE_K, k.TONE_K, 0, 1); m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.inputs[6].default_value, m.inputs[7].default_value = (*SHADE, 1), (1, 1, 1, 1); K.new(f, m.inputs[0]); times(N, K, b, m.outputs[2])


def stone(ma, b, n):
    """黑石的云纹和细筋；地面磨得亮，云深的地方没那么亮。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; big = n == '黑石地'; cl = noise(N, K, .55 if not big else .9, 5, dist=.7); ve = noise(N, K, .8 if not big else 1.3, 6, dist=1.6); ve = math_(N, K, 'POWER', math_(N, K, 'SUBTRACT', 1.0, math_(N, K, 'ABSOLUTE', math_(N, K, 'MULTIPLY', math_(N, K, 'SUBTRACT', ve, .5), 2.0))), 30.0)
    times(N, K, b, math_(N, K, 'ADD', span(N, K, cl, .3, .7, .70, 1.25), math_(N, K, 'MULTIPLY', ve, .22 if not big else .30))); r = b.inputs['Roughness'].default_value; K.new(math_(N, K, 'ADD', r - .06, math_(N, K, 'MULTIPLY', cl, .14)), b.inputs['Roughness'])
    near = n == '黑石近'
    if near or n == '黑石':                                                                                               # 竖着往下淌的水渍
        c = N.new('ShaderNodeTexCoord').outputs['Object']; s = N.new('ShaderNodeVectorMath'); s.operation = 'MULTIPLY'; K.new(c, s.inputs[0]); s.inputs[1].default_value = (2.6, 2.6, .16); times(N, K, b, span(N, K, noise(N, K, 1.0, 5, s.outputs[0]), .32, .68, .72, 1.14))
    if not big: u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .55 if near else .30; u.inputs['Distance'].default_value = .035 if near else .02; K.new(noise(N, K, 4.5 if near else 7, 8 if near else 5, dist=.4 if near else 0.0), u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])


def cracks(ma, b):
    """雕像上的裂纹：一片一片的，缝细，深浅不匀。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; c = N.new('ShaderNodeTexCoord').outputs['Object']; w = N.new('ShaderNodeVectorMath'); w.operation = 'MULTIPLY_ADD'; q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = .9; q.inputs['Detail'].default_value = 4; K.new(c, q.inputs['Vector']); K.new(q.outputs[1], w.inputs[0]); w.inputs[1].default_value = (1.1, 1.1, 1.1); K.new(c, w.inputs[2]); y = N.new('ShaderNodeTexVoronoi'); y.feature = 'DISTANCE_TO_EDGE'; y.inputs['Scale'].default_value = .62; K.new(w.outputs[0], y.inputs['Vector'])
    f = span(N, K, y.outputs['Distance'], .0, .022, .42, 1.0); g = span(N, K, noise(N, K, .5, 3), .42, .62, 0, 1); times(N, K, b, math_(N, K, 'SUBTRACT', 1.0, math_(N, K, 'MULTIPLY', math_(N, K, 'SUBTRACT', 1.0, f), g))); times(N, K, b, span(N, K, noise(N, K, 1.6, 5, dist=.5), .3, .7, .88, 1.06))


def sheer(ma, b, f):
    """薄料子：背后的光透得过来。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; t = N.new('ShaderNodeBsdfTranslucent'); m = N.new('ShaderNodeMixShader'); m.inputs[0].default_value = f; K.new(b.inputs['Base Color'].links[0].from_socket, t.inputs[0]); K.new(b.outputs[0], m.inputs[1]); K.new(t.outputs[0], m.inputs[2]); K.new(m.outputs[0], out_of(N))


def fluff(ma, b):
    """地上的线头：一团团、一缕缕，稀的地方露出底下的黑石，边上是一根根散开的；越往里积得越厚。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; c = N.new('ShaderNodeTexCoord').outputs['Object']; x = N.new('ShaderNodeSeparateXYZ'); K.new(c, x.inputs[0]); s = N.new('ShaderNodeVectorMath'); s.operation = 'MULTIPLY'; K.new(c, s.inputs[0]); s.inputs[1].default_value = (.62, 1.25, 1); a = noise(N, K, 1.0, 10, s.outputs[0], 1.4); f = noise(N, K, 13.0, 6, None, 2.2); deep = span(N, K, x.outputs[1], p.LINT_Y, p.LINT_Y + 6, .02, .15)
    w = math_(N, K, 'ADD', math_(N, K, 'ADD', a, math_(N, K, 'MULTIPLY', math_(N, K, 'SUBTRACT', f, .5), .42)), deep); m = N.new('ShaderNodeMixShader'); K.new(span(N, K, w, .43, .66, 0, 1), m.inputs[0]); K.new(N.new('ShaderNodeBsdfTransparent').outputs[0], m.inputs[1]); K.new(b.outputs[0], m.inputs[2]); K.new(m.outputs[0], out_of(N))


def glow(ma, col):
    """窗外的天：镜头直接看到是亮的，照进来的光另外给。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); f = noise(N, K, .5, 3); K.new(span(N, K, f, .3, .7, 1.25, 1.7), e.inputs[1]); K.new(e.outputs[0], out_of(N))


def beam(ma, col):
    """光柱：只往画面上加一点亮，正对着看的地方厚、边上薄。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; K.new(g.outputs['Normal'], d.inputs[0]); K.new(g.outputs['Incoming'], d.inputs[1]); v0 = N.new('ShaderNodeValue'); v0.name = '光柱多亮'; v0.outputs[0].default_value = .027; t = N.new('ShaderNodeVertexColor'); t.layer_name = 'tone'
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); K.new(math_(N, K, 'MULTIPLY', math_(N, K, 'MULTIPLY', math_(N, K, 'DIVIDE', t.outputs['Color'], k.TONE_K), v0.outputs[0]), math_(N, K, 'POWER', math_(N, K, 'ABSOLUTE', d.outputs['Value']), 1.6)), e.inputs[1]); a = N.new('ShaderNodeAddShader'); K.new(N.new('ShaderNodeBsdfTransparent').outputs[0], a.inputs[0]); K.new(e.outputs[0], a.inputs[1]); K.new(a.outputs[0], out_of(N))


def haze(ma, col):
    """雾片：顶点色有多浓就混多少雾的颜色，自己不受光。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; t = N.new('ShaderNodeVertexColor'); t.layer_name = 'tone'; e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); m = N.new('ShaderNodeMixShader'); K.new(math_(N, K, 'DIVIDE', t.outputs['Color'], k.TONE_K), m.inputs[0]); K.new(N.new('ShaderNodeBsdfTransparent').outputs[0], m.inputs[1]); K.new(e.outputs[0], m.inputs[2]); K.new(m.outputs[0], out_of(N))


def lit(o, names, rest=False):
    """这盏灯只照名字这样开头的东西；rest=True 反过来，照剩下的。"""
    c = bpy.data.collections.new('只照这些_' + o.name); [c.objects.link(q) for q in bpy.data.objects if q.type == 'MESH' and q.name.startswith(tuple(names)) != rest]; o.light_linking.receiver_collection = c; return o


def lights(mul=.24):
    """主光从右墙五扇窗斜着进来。其余都是陪衬：头顶一层冷光把布山顶和线托亮，正面一层很弱的补光让黑石看得见纹路。"""
    sky, white = (.86, .935, 1.0), (.965, .988, 1.0)
    def L(n, loc, at, size, power, col=white, spread=170, sy=None, glossy=True):
        o = v.area(loc, at, size, power * mul, col, n); o.data.spread = math.radians(spread); o.visible_camera = False; o.visible_glossy = glossy
        if sy: o.data.shape = 'RECTANGLE'; o.data.size_y = sy
        return o
    v.sky(.030, (.82, .91, 1))
    for (a, b, n) in p.bays():                                                                                           # 每扇窗一片光，朝雕像斜下来
        if n not in p.WINDOWS: continue
        T = p.frame(a, b); o = (T @ A(0, -.7, 18.6, 1))[:3]; L(f'高窗光_{n}', o, o + (A(p.S[0], p.S[1], 9.5) - o) * .5 + A(-2, 0, -1.5), 2.4, 2300, sky, 150, 6.6)
    L('像主光', (6.8, 6.5, 23.0), (p.S[0], p.S[1], 10.4), 3.2, 2150, white, 56); L('像勾边', (-12.0, 32.5, 20.0), (p.S[0], p.S[1], 10.5), 2.6, 2600, sky, 60)
    L('拱肋光', (p.S[0], 20.0, 11.0), (p.S[0], 26.0, 30.0), 5, 500, sky, 150, glossy=False); L('布台光', (-1.0, 12.0, 8.0), (p.S[0], p.S[1] - 4.8, 1.6), 3.4, 1900, white, 50)
    lit(L('殿顶光', (-3.0, 15.0, 30.0), (-2.0, 12.0, 0), 11, 2500, sky, 120), ('后殿', '拱顶', '高窗'), True); lit(L('殿顶光_墙', (-3.0, 15.0, 30.0), (-2.0, 12.0, 0), 11, 1450, sky, 120), ('后殿', '拱顶', '高窗')); lit(L('窗墙光', (-2.0, 8.0, 14.0), (9.5, 17.0, 17.0), 3, 900, sky, 80), ('后殿_窗间墙', '后殿_线脚', '高窗'))
    L('左山光', (-1.0, 2.5, 13.5), (-8.0, 6.0, 2.2), 1.8, 2750, white, 70); L('右山光', (1.5, 6.0, 15.5), (7.6, 10.0, 2.8), 2.0, 1750, sky, 80); L('右山近光', (-1.2, -2.4, 8.4), (6.0, .1, 1.4), 1.5, 900, white, 60); lit(L('道后光', (2.6, .9, 7.6), (5.6, 1.7, 2.1), 1.3, 340, white, 64), ('山布_右', '山布_底_右', '山布_前', '山布_底_前')); L('线桥光', (-1.0, -3.0, 13.0), (-1.0, 0, 3.8), 3.0, 700, white, 100); L('台前光', (-2.0, -5.5, 9.0), (-2.0, .3, 0), 3.2, 620, white, 100); L('远山光', (-1.0, 14.0, 15.0), (6.0, 20.0, 3.0), 2.2, 850, sky, 80)
    L('地光', (-1.5, 10.0, 13.0), (-1.0, 9.5, 0), 5.0, 2600, white, 80); L('正面补光', (0, -14, 9.0), (0, 6, 5.0), 16, 380, (.86, .93, 1.0), 150, 8.0, glossy=False)
    for q in (-1, 1): lit(L('大拱侧光_' + '左右'[q > 0], (q * 5.6, -4.5, 9.5), (q * 10.3, 4.5, 5.0), 2.2, 620, white, 100), ('前拱', '栅门', '小铁灯', '散布', '布山_挂')); lit(L('大拱脚光_' + '左右'[q > 0], (q * 6.4, -3.0, 2.6), (q * 10.4, 4.4, 2.0), 1.6, 130, white, 110), ('前拱', '栅门'))
    c = bpy.context.scene.cycles; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = c.transmission_bounces = 2; c.transparent_max_bounces = c.min_transparent_bounces = 24


from plan import A


def fog(back=0.0, far=140.0):
    """雾做在合成里：离镜头越远，越往雾的颜色里混。比大小用的主角不吃雾：游戏里他是单独一层。亮的地方往外晕一点点。"""
    s = bpy.context.scene; w = s.world; vl = s.view_layers[0]; vl.use_pass_mist = True; w.mist_settings.start = 0; w.mist_settings.depth = far; w.mist_settings.falloff = 'LINEAR'; s.render.image_settings.color_mode = 'RGB'
    t = bpy.data.node_groups.new('雾', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N, K = t.nodes, t.links; r = N.new('CompositorNodeRLayers'); o = N.new('NodeGroupOutput'); m = lambda op, a, b=0.0: math_(N, K, op, a, b)
    dn = N.new('CompositorNodeDenoise'); K.new(r.outputs['Mist'], dn.inputs['Image']); d = m('MULTIPLY', dn.outputs[0], far); f = m('SUBTRACT', 1.0, m('POWER', .5, m('DIVIDE', m('MAXIMUM', m('SUBTRACT', d, FOG['start'] + back), 0.0), FOG['half']))); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'
    if '主角_比大小' in bpy.data.meshes: vl.use_pass_cryptomatte_object = True; y = N.new('CompositorNodeCryptomatteV2'); y.matte_id = ','.join(o.name for o in bpy.data.objects if o.name.startswith('主角_比大小')); f = m('MULTIPLY', f, m('SUBTRACT', 1.0, y.outputs['Matte']))
    K.new(f, x.inputs[0]); K.new(r.outputs['Image'], x.inputs[6]); x.inputs[7].default_value = (*tint(*FOG['color']), 1); g = N.new('CompositorNodeGlare')
    for n, q in (('Type', 'Bloom'), ('Threshold', .55), ('Smoothness', .6), ('Strength', .12), ('Size', .5)): g.inputs[n].default_value = q
    K.new(x.outputs[2], g.inputs['Image']); K.new(shoulder(N, K, m, g.outputs['Image']), o.inputs[0]); s.compositing_node_group = t; s.render.compositor_device = 'CPU'


KNEE = .62                                     # 从多亮开始收


def shoulder(N, K, m, src):
    """高光慢慢收住，不一刀切白。"""
    a, b = N.new('CompositorNodeSeparateColor'), N.new('CompositorNodeCombineColor'); K.new(src, a.inputs[0])
    for i in range(3): c = a.outputs[i]; K.new(m('ADD', m('MINIMUM', c, KNEE), m('MULTIPLY', 1 - KNEE, m('SUBTRACT', 1.0, m('POWER', math.e, m('MULTIPLY', m('MAXIMUM', m('SUBTRACT', c, KNEE), 0.0), -1 / (1 - KNEE)))))), b.inputs[i])
    return b.outputs[0]


def place(P, ma, hide=()):
    """放进场景，返回 {名字: [物体]}。"""
    import mathutils
    out = {}; root = bpy.context.scene.collection
    for n, q in P.items():
        if n in hide: continue
        c = bpy.data.collections.get(q.group) or bpy.data.collections.new(q.group)
        if c.name not in root.children: root.children.link(c)
        me = k.to_mesh(n, [(m, i, 180 if x in SOFT else 40) for i, (m, x) in enumerate(q.meshes)]); [me.materials.append(ma[x]) for _, x in q.meshes]; out[n] = []
        for i, T in enumerate(q.at or [None]):
            o = bpy.data.objects.new(n if len(q.at or [0]) == 1 else f'{n}_{i + 1}', me); c.objects.link(o); out[n].append(o)
            if T is not None: o.matrix_world = mathutils.Matrix(np.asarray(T).tolist())
            if q.group == '光柱': o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            if q.group == '窗光': o.visible_shadow = o.visible_diffuse = False
            if q.group == '线': o.visible_diffuse = False
    return out
