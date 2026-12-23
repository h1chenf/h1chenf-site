"""材质、灯光、雾。画风还没定，这里只做到分得清：黑木、旧银、灯罩纸、蜡、布、线。
深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 这张表。
光：尽头大窗是背光，后厅一间比一间亮；台上一片冷白的顶光；两头压暗但主角站过去看得见；唯一的暖光是裁衣台上那盏小油灯。"""
import numpy as np, bpy
import hall, kit, rigging, stage_view as v, stone
COOL, NEUT, WARM, WAX = (.945, .972, 1.125), (1, 1, 1), (1.04, 1.0, .93), (1.018, .992, .965)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(
    墙骨=(2.3, COOL, .34, 0, 0), 旧银=(5.2, NEUT, .36, .55, 0), 窗棂=(2.0, COOL, .42, .5, 0), 暗处=(.9, COOL, .9, 0, 0), 门后=(4.6, COOL, .9, 0, 0), 台木=(2.3, NEUT, .42, 0, 0), 台线脚=(3.6, WARM, .38, .45, 0),
    厅骨=(3.0, COOL, .55, 0, 0), 厅纸=(3.7, COOL, .85, 0, .04), 厅线脚=(3.9, COOL, .42, .35, 0), 窗纸=(6.6, (.84, .98, 1.16), .9, 0, .55), 光=(5.2, (.84, .98, 1.16), .9, 0, .30),
    大理石=(10, NEUT, .13, 0, 0), 石缝=(2.4, COOL, .8, 0, 0),                 # 大理石的颜色在 stone.py 那张图里
    黑幕=(1.25, (.94, .97, 1.14), .85, 0, 0), 灰幕=(2.5, (.95, .98, 1.10), .85, 0, 0), 白幕=(7.5, (1.045, .984, .972), .82, 0, 0),
    花边=(3.8, (1.03, .995, .96), .85, 0, 0), 拉绳=(3.6, WARM, .8, 0, 0),
    白布=(7.8, (1.04, .986, .975), .85, 0, 0), 灰布=(3.5, (.99, .99, 1.03), .85, 0, 0), 黑布=(1.6, (.98, .98, 1.05), .82, 0, 0), 人台=(6.6, (1.045, .988, .965), .6, 0, 0), 滚边=(2.2, NEUT, .6, 0, 0), 木=(3.9, WARM, .5, 0, 0), 芯=(.8, NEUT, .9, 0, 0),
    蜡=(6.5, WAX, .45, 0, 0), 线=(6.4, (.97, 1, 1.03), .35, 0, .10), 黑漆=(1.2, COOL, .24, 0, 0), 黑索=(1.3, NEUT, .8, 0, 0), 旧银深=(3.6, NEUT, .34, .7, 0), 旧铜=(4.0, (1.16, 1.0, .74), .34, .8, 0),
    裁衣木=(1.5, WARM, .5, 0, 0), 玻璃=(9.0, NEUT, .04, 0, 0), 火=(9.3, (1.60, .87, .30), .5, 0, 1.05),
    主角=(.5, NEUT, .8, 0, 0), 裁缝=(6.4, NEUT, .8, 0, 0), 雾片=(4.6, (.85, .96, 1.19), 1, 0, 0))
HALL = {'墙骨': '厅骨', '灯罩纸': '厅纸', '旧银': '厅线脚'}      # 后厅的骨压深、灯罩纸提亮，一道道骨才看得出来
FOG = dict(color=(2.2, (.85, .96, 1.19)), start=18.0, half=30.0)      # 雾的明度和偏色、从几米开始、再走多远淡掉一半
GLOW = {'from': .45, 'much': .15, 'wide': .45}                          # 晕光：多亮才开始晕（线性 0–1）、多强、多大


# 花纹：[(三个方向的密度, 最暗乘几, 最亮乘几)...], 粗糙上下浮动多少, 凹凸多深。木头顺着纹理走，银子发乌一块一块的，纸有纤维，地砖踩花了
WOOD = ([((20, 20, 1.5), .74, 1.20), ((1.2, 1.2, .45), .84, 1.12)], .12, .10); METAL = ([((9, 9, 9), .62, 1.18), ((40, 40, 40), .90, 1.08)], .14, .03); CLOTH = ([((1.1, 1.1, .5), .90, 1.07)], 0, 0)
GRAIN = {**{n: WOOD for n in ('墙骨', '台木', '裁衣木', '木')}, **{n: METAL for n in ('旧银', '旧银深', '旧铜', '厅线脚', '台线脚', '窗棂')}, **{n: CLOTH for n in ('花边', '黑幕', '灰幕', '白幕', '白布', '灰布', '黑布')},
    '厅骨': ([((8, 8, .7), .80, 1.16), ((.6, .6, .25), .86, 1.10)], .08, 0), '厅纸': ([((5, 5, .6), .86, 1.10), ((.5, .5, .2), .82, 1.12)], 0, 0), '黑漆': ([((14, 14, 14), .75, 1.3)], .10, 0),
    '窗纸': ([((.30, .30, .10), .74, 1.26), ((1.3, 1.3, .30), .82, 1.14), ((9, 9, .9), .93, 1.06)], 0, 0), '蜡': ([((5, 5, 1.6), .92, 1.04)], .08, 0), '人台': ([((46, 46, 46), .93, 1.04)], 0, .02)}


def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92
def tint(V, h=NEUT): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


def materials(only=None, plain=False):
    """plain：不加花纹，只留底色和顶点色（导出 glb 用）。"""
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        if only and n not in only: continue
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in ('玻璃', '火'), 0); b = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if n == '蜡': b.inputs['Subsurface Weight'].default_value = .18; b.inputs['Subsurface Radius'].default_value = (1, .88, .76); b.inputs['Subsurface Scale'].default_value = .03
        if n in ('黑幕', '灰幕', '黑布') and not plain: b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Roughness'].default_value = .45
        if n in GRAIN and not plain: grain(ma, *GRAIN[n])
        if n == '窗纸' and not plain: ma.node_tree.links.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color'])        # 纸有厚有薄，透过来的光一块亮一块暗
        if n == '大理石': stone.dress(ma, b, plain)
        if n == '雾片': air_(ma, tint(V, h))
        if n in ('白幕', '灰幕', '黑幕') and not plain: crease(ma, b)
        if n in ('白幕', '白布') and not plain: sheer(ma, b, .30)
        if n in ('火', '玻璃'): b.inputs['Base Color'].default_value = (.012, .010, .008, 1); lamp(ma, b, n, plain)
    return out


def air_(ma, col):
    """雾片：顶点色有多浓就混多少雾的颜色，自己不受光。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; N.clear(); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; f = N.new('ShaderNodeMath'); f.operation = 'DIVIDE'; f.inputs[1].default_value = kit.TONE_K; K.new(a.outputs['Color'], f.inputs[0])
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); x = N.new('ShaderNodeMixShader'); K.new(f.outputs[0], x.inputs[0]); K.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); K.new(e.outputs[0], x.inputs[2]); K.new(x.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])


def crease(ma, b, deep=.020):
    """大褶之间的细褶：顺着裁片的竖向走（每点在裁片里的位置存在属性 裁片 里），大褶怎么转它就怎么转。只改明暗和法线，不动模型。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; at = N.new('ShaderNodeAttribute'); at.attribute_name = '裁片'; tot = None
    for s, a in (((5.5, .32, 1), .60), ((14, .75, 1), .28), ((38, 1.6, 1), .12)):
        m = N.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = s; K.new(at.outputs['Vector'], m.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 1; K.new(m.outputs[0], n.inputs['Vector']); q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; K.new(n.outputs[0], q.inputs[0]); q.inputs[1].default_value = a
        if tot: K.new(tot, q.inputs[2])
        else: q.inputs[2].default_value = 0
        tot = q.outputs[0]
    u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 1; u.inputs['Distance'].default_value = deep; K.new(tot, u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])
    r = N.new('ShaderNodeMapRange'); [setattr(r.inputs[i], 'default_value', q) for i, q in ((1, .36), (2, .62), (3, .64), (4, 1.13))]; K.new(tot, r.inputs[0]); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; K.new(b.inputs['Base Color'].links[0].from_socket, x.inputs[6]); K.new(r.outputs[0], x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])


def sheer(ma, b, k_):
    """薄料子：背后的光透过来 k_ 这么多，褶子厚的地方暗、单层的地方亮。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; t = N.new('ShaderNodeBsdfTranslucent'); K.new(b.inputs['Base Color'].links[0].from_socket, t.inputs[0]); [K.new(q.from_socket, t.inputs['Normal']) for q in b.inputs['Normal'].links]; x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = k_; o = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); K.new(b.outputs[0], x.inputs[1]); K.new(t.outputs[0], x.inputs[2]); K.new(x.outputs[0], o.inputs[0])


def lamp(ma, b, n, plain):
    """油灯的火和玻璃罩。底色都是黑的：离灯太近，有底色就会被照成一团白。"""
    if n == '玻璃': b.inputs['Alpha'].default_value = .16; b.inputs['Emission Color'].default_value = (1, .60, .26, 1); b.inputs['Emission Strength'].default_value = .30
    else: b.inputs['Specular IOR Level'].default_value = 0
    if plain: return
    N, K = ma.node_tree.nodes, ma.node_tree.links; w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .30
    if n == '玻璃': r = N.new('ShaderNodeMapRange'); r.inputs[3].default_value, r.inputs[4].default_value = .03, .60; K.new(w.outputs['Facing'], r.inputs[0]); K.new(r.outputs[0], b.inputs['Alpha'])          # 薄薄一层：正对着几乎看不见，边上才显
    else: x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value, x.inputs[7].default_value = (1, .80, .36, 1), (1, .34, .05, 1); K.new(w.outputs['Facing'], x.inputs[0]); K.new(x.outputs[2], b.inputs['Emission Color'])      # 芯子亮黄，边上发橙


def grain(ma, layers, rough, bump):
    """在底色上乘几层噪声，顺手让粗糙度和凹凸跟着变。坐标跟着物体走，物体动了花纹不会滑。"""
    nt = ma.node_tree; N, K = nt.nodes, nt.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord').outputs['Object']; src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None; first = None
    for s, lo, hi in layers:
        m = N.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = s; K.new(co, m.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 4; n.inputs['Roughness'].default_value = .62; K.new(m.outputs[0], n.inputs['Vector']); first = first or n.outputs[0]
        r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .32, .68, lo, hi; K.new(n.outputs[0], r.inputs[0]); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
        K.new(src, x.inputs[6]); K.new(r.outputs[0], x.inputs[7]); src = x.outputs[2]
    K.new(src, b.inputs['Base Color'])
    if rough: r = N.new('ShaderNodeMapRange'); v0 = b.inputs['Roughness'].default_value; r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .32, .68, v0 + rough, v0 - rough; K.new(first, r.inputs[0]); K.new(r.outputs[0], b.inputs['Roughness'])
    if bump: u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump * 5; u.inputs['Distance'].default_value = .004; K.new(first, u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])


def lit(light, names, rest=False):
    """这盏灯只照名字这样开头的东西；rest=True 反过来，照剩下的。"""
    c = bpy.data.collections.new('只照这些_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(tuple(names)) != rest]; light.light_linking.receiver_collection = c; return light


def lights(k=1.0):
    """舞台的打法：光都在台心。后上方一排背光勾边、把地面打出反光，头顶一束落在台心；两幅白幕各有一盏只照它的；
    两侧的门、黑幕、台沿只吃到一点余光，暗，但看得见花纹。k：台前那几盏的倍数（换机位出图时用）。"""
    blue, white, silk = (.74, .85, 1.0), (.985, .968, 1.0), (1.0, .966, .960); sides = ((-1, '左'), (1, '右'))
    def L(n, loc, at, size, power, col=white, spread=170, sy=None, glossy=True):
        o = v.area(loc, at, size, power, col, n); o.data.spread = np.radians(spread); o.visible_camera = False; o.visible_glossy = glossy
        if sy: o.data.shape = 'RECTANGLE'; o.data.size_y = sy
        return o
    v.sky(.014, (.70, .86, 1)); L('大窗背光', (0, hall.YE + .6, 15), (0, 6, 1), 9, 4200, blue, glossy=False)
    for q, s in sides: L('长窗_' + s, (q * 7.95, hall.YE + .2, 14), (0, 14, 1), 4, 900, blue, glossy=False)
    L('裙灯_最左', (-2.4, -2.5, 6.5), (-6.04, 4.8, 2.9), 1.0, 42 * k, silk, 34)
    for i in range(hall.NB):                                                                                       # 后厅：近的几间暗，越往里越亮
        y = hall.Y0 + hall.BAY * (i + .5); L(f'后厅顶_{i + 1}', (0, y, 25), (0, y, 0), 7, 90 + 150 * i, blue)
        for q, s in sides: L(f'后厅侧_{s}{i + 1}', (q * 10.4, y, 11), (-q * 2, y - 2, 1), 2.4, 25 + 45 * i, blue)
    L('背光', (0, 12.0, 10.5), (0, 1.0, 1.0), 8, 2000 * k, blue, 100, 2.5, glossy=False)                             # 裙子、幕、人的边都靠它勾
    L('台顶', (0, 2.8, 16), (0, 3.8, 0), 2.6, 980 * k, silk, 54)
    for q, s in sides:
        lit(L('白幕光_' + s, (-q * 2.6, -1.2, 3.4), (q * 7.2, 4.4, 2.6), 3.2, (400 if q < 0 else 300) * k, silk, 84), ('白幕_' + s,)); lit(L('白幕底光_' + s, (q * 2.4, -6.5, 4.5), (q * 6.6, 4.4, 5.0), 3.0, 120 * k, silk, 80), ('白幕_' + s,))
        L('裙灯_' + s, (q * 3.6 + 1.2, -4.2, 7.8), (q * 2.6, 4.4, 4.0), 1.2, (66 if q < 0 else 116) * k, silk, 50); L('后排灯_' + s, (q * 1.0, 8.5, 17), (q * 4.4, 17, 5.2), 2.0, 180, blue, 55)
        wood = ('侧门_', '侧门扇', '台口', '过道', '裁衣台', '黑幕', '楣幕', '幕_'); lit(L('门侧光_' + s, (q * 2.2, -2.6, 5.4), (q * 9.2, 1.0, 3.2), 1.0, 105 * k, white, 95), (*wood, '侧门蜡')); lit(L('门勾边_' + s, (q * 2.8, 3.0, 9.0), (q * 9.2, 1.0, 3.2), .7, 120 * k, white, 95), wood)
        lit(L('门脚光_' + s, (q * 6.6, -2.6, 2.6), (q * 8.4, 1.6, .9), 1.0, 17 * k, white, 60), ('侧门', '台口柱'))
        L('过道灯_' + s, (q * 10.75, 1.16, 3.15), (q * 11.3, 1.25, .6), .5, 22, white)                                                       # 铁花门背后过道里的灯，把铁花衬出来
    for n, p in dict(F=32, G=25, J=118, K=46, H=82, I=88, L=58, M=60, N=80).items():                              # 后厅里一件件小小的亮裙子：越远越小，厅才显得深
        x, y, z = rigging.PLACE[n][:3]; lit(L('远裙灯_' + n, (x * .5, y - 7, z + 6.5), (x, y, z - 1.1), .8, p * k, silk, 34), ('裙子_' + n,))
    L('八音盒灯', (2.6, -.6, 10.6), (-.4, 4.6, 8.3), 1.2, 26 * k, white, 60); L('台沿补光', (0, -13, -.2), (0, -2.4, -.7), 17, 95 * k, sy=2.0)
    a = L('油灯光', (-6.28, -4.10, .16), (-6.2, -5.2, -.1), .06, 1.6, (1, .62, .27)); a.data.use_shadow = False
    p = bpy.data.lights.new('油灯光_四周', 'POINT'); p.energy = 5; p.color = (1, .62, .27); p.shadow_soft_size = .03; p.use_shadow = False; o = bpy.data.objects.new('油灯光_四周', p); bpy.context.scene.collection.objects.link(o); o.location = (-6.28, -4.06, .20)
    c = bpy.context.scene.cycles; c.max_bounces = 5; c.diffuse_bounces = c.glossy_bounces = c.transmission_bounces = 2; c.transparent_max_bounces = c.min_transparent_bounces = 24        # 雾片一层隔一层，透明的次数要给够，不然暗处冒网点


def fog(on=True):
    """雾做在合成里（按离镜头多远混一层冷灰），材质本身是干净的。背景透明：没有东西的地方不上雾，存成 RGB 就是黑的。"""
    s = bpy.context.scene; w = s.world; vl = s.view_layers[0]; vl.use_pass_mist = True; far = 90.0; w.mist_settings.start = 0; w.mist_settings.depth = far; w.mist_settings.falloff = 'LINEAR'; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGB'
    t = bpy.data.node_groups.new('雾', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N, K = t.nodes, t.links; r = N.new('CompositorNodeRLayers'); o = N.new('NodeGroupOutput'); al = r.outputs['Alpha']
    def math_(op, a, b): x = N.new('ShaderNodeMath'); x.operation = op; [K.new(q, x.inputs[i]) if hasattr(q, 'node') else setattr(x.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return x.outputs[0]
    def mix(f, a, b):
        m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; K.new(f, m.inputs[0])
        for i, q in ((6, a), (7, b)): K.new(q, m.inputs[i]) if hasattr(q, 'node') else setattr(m.inputs[i], 'default_value', q)
        return m.outputs[2]
    d = math_('MULTIPLY', math_('DIVIDE', math_('SUBTRACT', r.outputs['Mist'], math_('SUBTRACT', 1.0, al)), math_('MAXIMUM', al, .05)), far)               # 边上半透明的点，只算有东西的那一半有多远
    f = math_('SUBTRACT', 1.0, math_('POWER', .5, math_('DIVIDE', math_('MAXIMUM', math_('SUBTRACT', d, FOG['start']), 0.0), FOG['half']))); res = mix(f, r.outputs['Image'], mix(al, (0, 0, 0, 1), (*tint(*FOG['color']), 1))) if on else r.outputs['Image']
    if GLOW['much']:                                                                                                # 亮的地方往外晕一点点，白幕和台面才像真被灯照着
        g = N.new('CompositorNodeGlare')
        for n, q in (('Type', 'Bloom'), ('Threshold', GLOW['from']), ('Smoothness', .6), ('Strength', GLOW['much']), ('Size', GLOW['wide'])): g.inputs[n].default_value = q
        K.new(res, g.inputs['Image']); res = g.outputs['Image']
    K.new(res, o.inputs[0]); s.compositing_node_group = t; s.render.compositor_device = 'CPU'
