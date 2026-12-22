"""材质、灯光、雾。画风还没定，这里只做到分得清：黑木、旧银、灯罩纸、蜡、布、线。
深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 这张表。
光：尽头大窗是背光，后厅一间比一间亮；台上一片冷白的顶光；两头压暗但主角站过去看得见；唯一的暖光是裁衣台上那盏小油灯。"""
import numpy as np, bpy
import hall, stage_view as v
COOL, NEUT, WARM, WAX = (.905, .982, 1.09), (1, 1, 1), (1.04, 1.0, .93), (1.02, .985, .90)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(
    墙骨=(3.0, COOL, .46, 0, 0), 旧银=(5.2, NEUT, .36, .55, 0), 窗棂=(2.0, COOL, .42, .5, 0), 暗处=(.9, COOL, .9, 0, 0), 门后=(3.3, COOL, .9, 0, .55), 台木=(2.3, NEUT, .42, 0, 0), 台线脚=(3.6, WARM, .38, .45, 0),
    厅骨=(3.4, COOL, .55, 0, 0), 厅纸=(4.7, COOL, .85, 0, .10), 厅线脚=(5.0, COOL, .42, .35, 0), 窗纸=(7.0, (.86, .98, 1.14), .9, 0, 3.2), 光=(5.8, (.86, .98, 1.14), .9, 0, 1.0),
    地砖深=(2.6, COOL, .30, 0, 0), 地砖浅=(4.6, COOL, .32, 0, 0),
    黑幕=(1.35, (.94, .97, 1.14), .85, 0, 0), 灰幕=(2.5, (.95, .98, 1.10), .85, 0, 0), 白幕=(6.7, (1.025, .99, .985), .82, 0, 0),
    白布=(7.3, (1.02, .995, .98), .85, 0, 0), 灰布=(3.5, (.99, .99, 1.03), .85, 0, 0), 黑布=(1.6, (.98, .98, 1.05), .82, 0, 0), 人台=(6.3, (1.02, .995, .97), .62, 0, 0), 滚边=(2.2, NEUT, .6, 0, 0), 木=(3.9, WARM, .5, 0, 0), 芯=(.8, NEUT, .9, 0, 0),
    蜡=(6.9, WAX, .36, 0, 0), 线=(7.6, (.97, 1, 1.03), .35, 0, .35), 黑漆=(1.2, COOL, .24, 0, 0), 黑索=(1.3, NEUT, .8, 0, 0), 旧银深=(3.6, NEUT, .34, .7, 0), 旧铜=(4.0, (1.16, 1.0, .74), .34, .8, 0),
    裁衣木=(1.5, WARM, .5, 0, 0), 玻璃=(9.0, NEUT, .04, 0, 0), 火=(9.6, (1.45, .93, .40), .5, 0, 9.0),
    主角=(.5, NEUT, .8, 0, 0), 裁缝=(6.4, NEUT, .8, 0, 0))
HALL = {'墙骨': '厅骨', '灯罩纸': '厅纸', '旧银': '厅线脚'}      # 后厅的骨压深、灯罩纸提亮，一道道骨才看得出来
FOG = dict(color=(3.5, (.84, .97, 1.16)), start=18.0, half=34.0)      # 雾的明度和偏色、从几米开始、再走多远淡掉一半


def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92
def tint(V, h=NEUT): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


def materials(only=None):
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        if only and n not in only: continue
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in ('玻璃', '火'), 0); b = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        if e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if n == '蜡': b.inputs['Subsurface Weight'].default_value = .18; b.inputs['Subsurface Radius'].default_value = (1, .72, .45); b.inputs['Subsurface Scale'].default_value = .03
        if n in ('黑幕', '灰幕', '黑布'): b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Roughness'].default_value = .45
        if n == '玻璃': b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.12
    return out


def lights(k=1.0):
    """上暗下亮：顶上的幕和门楼沉在暗里，人站的那一带四周都比主角亮两级以上。k：台前那几盏的倍数（换机位出图时用）。"""
    blue, white = (.74, .88, 1.0), (.92, .965, 1.0)
    def L(n, loc, at, size, power, col=white, spread=170): o = v.area(loc, at, size, power, col, n); o.data.spread = np.radians(spread); return o
    v.sky(.030, (.70, .86, 1)); L('大窗背光', (0, hall.YE + .6, 15), (0, 6, 1), 9, 7000, blue)
    for q, s in ((-1, '左'), (1, '右')): L('长窗_' + s, (q * 7.95, hall.YE + .2, 14), (0, 14, 1), 4, 1700, blue)
    for i in range(hall.NB):
        y = hall.Y0 + hall.BAY * (i + .5); L(f'后厅顶_{i + 1}', (0, y, 25), (0, y, 0), 7, 210 + 190 * i, blue)
        for q, s in ((-1, '左'), (1, '右')): L(f'后厅侧_{s}{i + 1}', (q * 10.4, y, 11), (-q * 2, y - 2, 1), 2.4, 120 + 65 * i, blue)
    L('台顶', (0, 1.2, 15.5), (0, 4.4, 0), 4.5, 640 * k, white, 95)                                                                                                                  # 台心地面、裙子的肩
    for q, s in ((-1, '左'), (1, '右')):
        L('裙灯_' + s, (q * 1.5, -4.5, 11.5), (q * 3.4, 3.6, 4.2), 1.6, 150 * k, white, 50); L('后排裙灯_' + s, (q * 1.0, 8.5, 17), (q * 4.4, 17, 5.2), 2.0, 420, blue, 55); L('幕脚光_' + s, (q * 3.4, -2.6, 4.4), (q * 6.7, 3.0, 1.2), 2.2, 120 * k, white, 110)
        L('门前光_' + s, (q * 5.6, -5.4, 3.9), (q * 8.9, .2, 1.8), 1.8, 105 * k, white, 105); L('门楼微光_' + s, (q * 4.8, -5.0, 8.8), (q * 9.0, .0, 6.4), 2.0, 60 * k, blue, 90)
    L('八音盒灯', (2.6, -.6, 10.6), (-.4, 4.6, 8.3), 1.2, 60 * k, white, 60); L('台沿补光', (1.5, -13, -.2), (.5, -2.4, -.6), 5, 70 * k); a = L('油灯光', (-6.28, -4.10, .16), (-6.2, -5.2, -.1), .06, 1.6, (1, .62, .27)); a.data.use_shadow = False
    p = bpy.data.lights.new('油灯光_四周', 'POINT'); p.energy = 5; p.color = (1, .62, .27); p.shadow_soft_size = .03; p.use_shadow = False; o = bpy.data.objects.new('油灯光_四周', p); bpy.context.scene.collection.objects.link(o); o.location = (-6.28, -4.06, .20)


def fog(on=True):
    """雾做在合成里（按离镜头多远混一层冷灰），材质本身是干净的。"""
    s = bpy.context.scene; w = s.world; vl = s.view_layers[0]; vl.use_pass_mist = True; far = 90.0; w.mist_settings.start = 0; w.mist_settings.depth = far; w.mist_settings.falloff = 'LINEAR'
    t = bpy.data.node_groups.new('雾', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N, K = t.nodes, t.links; r = N.new('CompositorNodeRLayers'); o = N.new('NodeGroupOutput')
    def math_(op, a, b): x = N.new('ShaderNodeMath'); x.operation = op; [K.new(q, x.inputs[i]) if hasattr(q, 'node') else setattr(x.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return x.outputs[0]
    d = math_('MULTIPLY', r.outputs['Mist'], far); f = math_('SUBTRACT', 1.0, math_('POWER', .5, math_('DIVIDE', math_('MAXIMUM', math_('SUBTRACT', d, FOG['start']), 0.0), FOG['half'])))
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; K.new(f, m.inputs[0]); K.new(r.outputs['Image'], m.inputs[6]); m.inputs[7].default_value = (*tint(*FOG['color']), 1); K.new(m.outputs[2] if on else r.outputs['Image'], o.inputs[0]); s.compositing_node_group = t; s.render.use_compositing = True; s.render.compositor_device = 'CPU'
