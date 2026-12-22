"""材质、天光、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 这张表。
两套光：'白' 照用户那张图，几乎全白；'暗' 整体压下一档，把最亮的留给火、刀光和出招提示。"""
import math, numpy as np, bpy
import plan as p, kit as k, stage_view as v
COOL, NEUT, WAX, PETAL = (.945, .99, 1.085), (1, 1, 1), (1.045, 1.0, .93), (1.045, 1.0, .925)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(
    白石=(8.5, COOL, .62, 0, 0), 白铁=(8.6, COOL, .42, 0, 0), 细铁=(8.2, COOL, .45, 0, 0), 地砖=(8.8, (.945, .99, 1.09), .13, 0, 0), 暗缝=(5.6, COOL, .9, 0, 0), 台阶=(9.6, COOL, .5, 0, 0), 雕花=(8.1, COOL, .6, 0, 0), 凹底=(6.6, COOL, .8, 0, 0),
    蜡=(9.45, WAX, .34, 0, .05), 枯木=(7.5, (.975, .985, 1.045), .7, 0, 0), 花瓣=(9.75, PETAL, .5, 0, .10), 花蕊=(8.8, (1.13, 1.0, .74), .6, 0, .12), 银=(6.8, (.97, 1, 1.04), .24, .8, 0), 芯=(3.0, NEUT, .9, 0, 0),
    玻璃=(9.4, (.93, .985, 1.10), .5, 0, 0), 灯玻璃=(9.4, NEUT, .4, 0, .5), 火=(9.8, (1.25, .98, .62), .5, 0, 3.0), 雪地=(9.0, COOL, .9, 0, 0), 外树=(8.5, (.93, .985, 1.09), .9, 0, 0),
    主角=(.5, NEUT, .8, 0, 0))
SOFT = {'蜡', '枯木', '花瓣', '花蕊', '外树', '主角'}                      # 整件抹平，不留硬边
SHADE = (.80, .925, 1.16)                                                # 缝里偏冷：深浅系数越低，越往这个颜色偏
# 每套光：背景天色（明度、偏色）、天光多亮、太阳多亮、雾（颜色明度、偏色、从几米起、再走多远淡掉一半）、曝光、缝里的深浅留几成（1 全留，越小越平）
# 太阳 sun、窗外冷光 rim：(方向, 多亮, 影子多软（度）, 颜色)
LIGHT = {'白': dict(sky=(9.7, (.90, .985, 1.17)), amb=1.75, sun=((.46, -.34, -.82), 3.4, 20, (1.0, .985, .95)), rim=None, fog=(9.45, (.91, .988, 1.145), 5.0, 32.0), ev=0.0, ease=.5), '暗': dict(sky=(8.0, (.90, .982, 1.125)), amb=.68, sun=((.50, .62, -.60), 3.0, 9, (1.0, .97, .915)), rim=((.35, -.75, -.55), 1.2, 25, (.86, .94, 1.0)), fog=(7.35, (.90, .982, 1.125), 26.0, 28.0), ev=0.0, ease=.85)}


def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92
def tint(V, h=NEUT): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


def materials():
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in ('火', '主角'), 0); b = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if n == '玻璃': pane(ma, b)
        elif n not in ('火', '主角', '灯玻璃'): cold(ma, b)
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


def pane(ma, b):
    """磨砂琉璃：不折射，薄薄一层半透明；每块的磨砂厚薄存在顶点色里。自己发一层跟天色差不多的亮，不去算打在上头的光，所以隔着几层玻璃也没有噪点。"""
    nt = ma.node_tree; N, K = nt.nodes, nt.links; o = next(x for x in N if x.type == 'OUTPUT_MATERIAL'); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0, k.TONE_K, .04, .50
    t = N.new('ShaderNodeBsdfTransparent'); e = N.new('ShaderNodeEmission'); e.name = '琉璃的亮'; m = N.new('ShaderNodeMixShader'); K.new(a.outputs['Color'], r.inputs[0]); K.new(r.outputs[0], m.inputs[0]); q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value, q.inputs[2].default_value, q.inputs[3].default_value, q.inputs[4].default_value = .25 * k.TONE_K, k.TONE_K, 1.16, .74; K.new(a.outputs['Color'], q.inputs[0]); K.new(q.outputs[0], e.inputs[1]); K.new(t.outputs[0], m.inputs[1]); K.new(e.outputs[0], m.inputs[2]); K.new(m.outputs[0], o.inputs[0])


def lights(kind='白'):
    """天光从四面八方透过玻璃进来；冬日从左前上方斜着照，把花和蜡的起伏打出来；窗外再来一道冷光勾边。镜头直接看到的天色和照亮屋里的天光分开给。"""
    from mathutils import Vector
    q = LIGHT[kind]; v.sky(1.0, tint(*q['sky'])); w = bpy.context.scene.world.node_tree; N, K = w.nodes, w.links; bg = N['Background']; lp = N.new('ShaderNodeLightPath'); m = N.new('ShaderNodeMapRange'); m.inputs[3].default_value, m.inputs[4].default_value = q['amb'], 1.0; K.new(lp.outputs['Is Camera Ray'], m.inputs[0]); K.new(m.outputs[0], bg.inputs[1])
    bpy.data.materials['玻璃'].node_tree.nodes['琉璃的亮'].inputs[0].default_value = (*tint(q['sky'][0] - .30, q['sky'][1]), 1)
    for n, x in (('冬日', q['sun']), ('窗外', q['rim'])):
        if x: l = bpy.data.lights.new(n, 'SUN'); l.energy, l.angle, l.color = x[1], math.radians(x[2]), x[3]; o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(x[0]).to_track_quat('-Z', 'Y').to_euler()


def fog(kind='白', far=220.0, back=0.0):
    """雾做在合成里：离镜头越远，越往雾的颜色里混。天本来就是雾的颜色，所以不用管透明。隔着半透明的玻璃量远近会有噪点，先降一遍噪。比大小用的主角不吃雾：游戏里他是单独一层。"""
    s = bpy.context.scene; w = s.world; vl = s.view_layers[0]; vl.use_pass_mist = True; w.mist_settings.start = 0; w.mist_settings.depth = far; w.mist_settings.falloff = 'LINEAR'; s.render.image_settings.color_mode = 'RGB'; V, h, st, half = LIGHT[kind]['fog']
    t = bpy.data.node_groups.new('雾', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N, K = t.nodes, t.links; r = N.new('CompositorNodeRLayers'); o = N.new('NodeGroupOutput')
    def m(op, a, b): x = N.new('ShaderNodeMath'); x.operation = op; [K.new(q, x.inputs[i]) if hasattr(q, 'node') else setattr(x.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return x.outputs[0]
    dn = N.new('CompositorNodeDenoise'); K.new(r.outputs['Mist'], dn.inputs['Image']); d = m('MULTIPLY', dn.outputs[0], far); f = m('SUBTRACT', 1.0, m('POWER', .5, m('DIVIDE', m('MAXIMUM', m('SUBTRACT', d, st + back), 0.0), half))); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'
    if '主角_比大小' in bpy.data.meshes: vl.use_pass_cryptomatte_object = True; y = N.new('CompositorNodeCryptomatteV2'); y.matte_id = ','.join(o.name for o in bpy.data.objects if o.name.startswith('主角_比大小')); f = m('MULTIPLY', f, m('SUBTRACT', 1.0, y.outputs['Matte']))
    K.new(f, x.inputs[0]); K.new(r.outputs['Image'], x.inputs[6]); x.inputs[7].default_value = (*tint(V, h), 1); K.new(shoulder(N, K, m, x.outputs[2]), o.inputs[0]); s.compositing_node_group = t; s.render.compositor_device = 'CPU'


KNEE = .74                                     # 从多亮开始收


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
            if ease != 1 and x != '玻璃': m.C = [np.asarray(c) ** ease for c in m.C]
        c = bpy.data.collections.get(q.group) or bpy.data.collections.new(q.group)
        if c.name not in root.children: root.children.link(c)
        me = k.to_mesh(n, [(m, i, 180 if x in SOFT else 40) for i, (m, x) in enumerate(q.meshes)]); [me.materials.append(ma[x]) for _, x in q.meshes]; out[n] = []
        for i, T in enumerate(q.at or [None]):
            o = bpy.data.objects.new(n if len(q.at or [0]) == 1 else f'{n}_{i + 1}', me); c.objects.link(o); out[n].append(o)
            if T is not None: o.matrix_world = mathutils.Matrix(T.tolist())
            if q.group == '玻璃': o.visible_shadow = o.visible_diffuse = o.visible_glossy = False                             # 玻璃只给镜头看，不挡光
    return out
