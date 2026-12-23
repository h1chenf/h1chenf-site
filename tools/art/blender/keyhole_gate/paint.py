"""材质、灯、雾。深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS 这张表，要改光只改 lights()。
光的打法：真正亮的只有钥匙孔一处。光从孔里往外泼，顺台阶淌下来，铺到人脚下；两边的蜡和柱子只被它勾一道边。
其余都压着：侧廊最暗，发蓝；高窗给一层冷的顶光；蜡烛一小团一小团的暖。"""
import math, numpy as np, bpy
import plan as p, kit as k, look, stage_view as v
from look import tint, lin
COOL, NEUT, WAX, WARM, SKY = (.955, .975, 1.085), (1, 1, 1), (1.030, 1.0, .960), (1.065, 1.0, .905), (.900, .975, 1.130)
SHADE = np.array([.80, .90, 1.30])                          # 缝里往这个颜色偏：影子是蓝紫的，不是灰的
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(石=(7.5, COOL, .60, 0, 0), 石阶=(7.6, COOL, .42, 0, 0), 廊石=(5.9, (.925, .970, 1.140), .75, 0, 0), 石暗=(5.2, (.92, .97, 1.15), .8, 0, 0), 膏=(7.7, (.965, .975, 1.070), .34, 0, 0), 冰地=(6.7, (.930, .970, 1.120), .15, 0, 0), 嵌银=(7.8, NEUT, .32, .5, 0),
            银=(5.6, (.955, .975, 1.070), .34, .75, 0), 窗棂=(4.6, COOL, .6, 0, 0), 窗光=(8.5, SKY, .9, 0, 1), 廊窗光=(7.3, (.86, .97, 1.19), .9, 0, 1), 孔壁=(8.6, (.965, .98, 1.05), .5, 0, .35), 孔光=(9.75, (.985, .990, 1.02), .9, 0, 1), 蜡=(8.0, WAX, .36, 0, 0), 烛=(7.9, WARM, .42, 0, 0), 芯=(1.2, NEUT, .9, 0, 0), 火=(9.7, (1.18, .98, .72), .5, 0, 1), 主角=(.5, NEUT, .8, 0, 0))
FOG = dict(color=(6.9, (.905, .968, 1.130)), start=24.0, half=40.0)
KEEP = {'孔光', '窗光', '廊窗光', '火'}                       # 自己发光、不吃别的光


def rgb(t, warm=None):
    """深浅系数 → 顶点颜色（线性，没乘底色）。越深越往蓝紫偏；warm：挨着火的地方加多少暖。"""
    t = np.asarray(t, float)[:, None]; s = np.clip((1 - t) / .75, 0, 1); s = s * s * (3 - 2 * s); h = SHADE / (SHADE @ [.2126, .7152, .0722]); c = t * (1 + (h - 1) * s * .75)
    if warm is not None: c = c * (1 + np.asarray(warm)[:, None] * [.34, .16, -.10])
    return c


def materials(plain=False):
    out = {}
    for n, (V, h, r, m, e) in MATS.items():
        ma = out[n] = v.mat(n, tint(V, h), r, m, n not in KEEP and n != '主角', 0); N, K = ma.node_tree.nodes, ma.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
        if n in KEEP: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        elif e: b.inputs['Emission Color'].default_value = (*tint(V, h), 1); b.inputs['Emission Strength'].default_value = e
        if plain: continue
        if n in ('蜡', '烛'): b.inputs['Subsurface Weight'].default_value = .30; b.inputs['Subsurface Radius'].default_value = (1, .78, .62); b.inputs['Subsurface Scale'].default_value = .16 if n == '蜡' else .10
        if n in ('石', '石阶', '廊石'): look.grain(ma, [((.7, .7, .18), .93, 1.05), ((5, 5, 1.6), .965, 1.03)], .05, 0)
    return out


# ---------- 灯 ----------
COLD, WHITE, SILK, FLAME = (.80, .885, 1.0), (.95, .97, 1.0), (1.0, .985, .975), (1.0, .66, .34)


def area(n, loc, at, sx, sy, power, col=WHITE, spread=160, glossy=True):
    o = v.area(loc, at, sx, power, col, n); o.data.shape = 'RECTANGLE'; o.data.size_y = sy; o.data.spread = math.radians(spread); o.visible_camera = False; o.visible_glossy = glossy; return o


def lights(e=1.0):
    v.sky(.22 * e, (.86, .93, 1.0))
    y = p.YD - .5
    area('孔光_圆', (0, y, p.KZ), (0, -2, 1), 5.0, 5.0, 2600 * e, WHITE, 150)
    area('孔光_缝', (0, y, 12.6), (0, -3, 1.5), 3.4, 12.5, 3400 * e, WHITE, 165)
    for q, n in ((-1, '左'), (1, '右')):
        w = 1.0 if q < 0 else .62; area('高窗光_' + n, (q * (p.XC - .8), 8, 28), (-q * 5, 9, 2), 24, 13, 2600 * w * e, COLD, 150, False)
        for i, yy in enumerate((4.2, 10.2, 14.6, 21)): area(f'廊窗光_{n}{i + 1}', (q * (p.XA - .7), yy, 10.5), (q * p.XW, yy - 1.5, 5), 2.2, 8, 60 * e, COLD, 150, False)
    area('正面补光', (-6, -18, 17), (0, 16, 9), 22, 14, 1500 * e, WHITE, 150, False)


def fog():
    look.FOG.update(FOG); look.fog(True, False)
