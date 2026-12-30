# -*- coding: utf-8 -*-
"""修锁铺屋里那一间：一只剖开的木匣子，里头一盏油灯，灯芯坐着修锁，猫蜷在灯边。
坐标是这间房自己的：x = 0 在屋子正中，y = 0 是楼板，z = 0 是他走的那条线，从 z = 1.6 那儿剖开。宽 8.8 米，和外头那栋一样；窗台、窗顶的高低跟 chapter1.py 的 lit_window 对得上。

颜色写的是灯照着的时候大概看到的数，灯在游戏里现算（rooms/shop/lamp.gdshader），名字带 flat 的几组不算灯，写多少是多少。docs/08 定的：土墙 4 到 5.5，墙上两道影子 0.6 到 1.2，颜色只有灯的琥珀，窗外一丝冷雨蓝。
墙上只有她和猫两道影子。他自己就是影子，照不出影子来，别给他补。"""
import math, sys
import numpy as np
from shapely import constrained_delaunay_triangles
from shapely import affinity as af
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
import chapter1 as K
from chapter1 import C, box, pole, put, quad, slab

W, H, BACK, FRONT = 4.4, 2.9, -4.0, 1.6           # 半边多宽、顶多高、后墙在哪、从哪儿剖开
SILL, TOP = .70, 2.42                             # 窗台、窗顶离楼板多高
STREET = -.5                                      # 外头的街比楼板低这么多
# 灯火、她坐的凳子、猫、墙上两道影子各在哪。都跟墙不相干，演过场要挪就改这儿；影子是 (左右, 高低, 放大几倍)
LAMP = np.array([-.30, 1.03, -2.30])
SEAT, CAT = np.array([-1.62, 0, -2.45]), np.array([.34, .752, -2.32])
HER_SHADE, CAT_SHADE = (-2.62, .22, 1.55), (1.35, .66, 3.1)
PLASTER, BOARD, WOOD, DEEP = C(.560, .500, .418), C(.375, .322, .265), C(.285, .240, .192), C(.150, .124, .100)
FLOOR, EDGE, CUT, BRASS = C(.360, .312, .256), C(.52, .48, .42), C(.030, .032, .038), C(.62, .47, .26)
SHADE = C(.098, .083, .069)                       # 墙上的影子
AMBER = C(.90, .66, .36)
rng = np.random.default_rng(8)
FINE = {}                                         # 一个点一个颜色的几组：组名 → [(面 [k,3,3], 颜色 [k,3,3])]


def fine(name, tri, col): FINE.setdefault(name, []).append((np.asarray(tri, float).reshape(-1, 3, 3), np.asarray(col, float).reshape(-1, 3, 3)))
def blend(name, a, b, c, d, ca, cb, cc, cd): fine(name, [a, b, c, a, c, d], [ca, cb, cc, ca, cc, cd])
def parts(g): return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and not p.is_empty]
def cells(g):
    """面切成三角，只用轮廓上的点。"""
    return np.concatenate([[list(q.exterior.coords)[:3] for q in constrained_delaunay_triangles(p).geoms] for p in parts(g)])


def feather(name, g, wide, at, strong=1.0):
    """一片边上化开的影子。颜色里存的不是颜色，是有多浓。at(x, y) → 三维里的点。"""
    curve = [(-.5, 1.0), (-.25, .84), (0, .5), (.25, .16), (.5, 0.0)]; was = None
    for off, a in curve:
        now = g.buffer(off * wide, quad_segs=3).segmentize(.10)
        if was is None: t = cells(now); fine(name, [[at(*v) for v in q] for q in t], np.full(t.shape[:2] + (3,), a * strong))
        else:
            old, b = was; edge = unary_union([p.boundary for p in parts(old)]); t = cells(now.difference(old)); v = [[strong * (b if edge.distance(Point(p)) < 1e-6 else a) for p in q] for q in t]
            fine(name, [[at(*p) for p in q] for q in t], np.repeat(np.array(v)[:, :, None], 3, 2))
        was = now, a


# ───────── 她和猫 ─────────
ring = lambda x, y, r: Point(x, y).buffer(r, quad_segs=5)
def limb(*p):
    """一截一截粗细不一样的胳膊腿：(x, y, 半径)，挨着的两个圆包在一起。"""
    c = [ring(*q) for q in p]; return unary_union([a.union(b).convex_hull for a, b in zip(c, c[1:])])
soft = lambda g, r: g.buffer(r).buffer(-2 * r).buffer(r)
def curve(*p, k=5):
    """顺着几个点圆过去的一圈。"""
    p = np.array(p, float); n = len(p); t = np.arange(k)[:, None] / k; o = []
    for i in range(n): a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return Polygon(np.concatenate(o)).buffer(0)

def her():
    """灯芯坐着，脸朝右，低头对着手里的锁。样子照 npc-design 那张人物表：探针发簪，长辫垂到小腿、底下坠一把铜锁，腰上一圈钥匙，小臂缠白布，指头发黑。原点在凳子正下方的地上。"""
    bow = lambda g: af.translate(af.rotate(g, -23, origin=(0, 0)), .318, 1.158)                                                                    # 头低着
    head = bow(curve((.0, .108), (.050, .098), (.079, .066), (.085, .034), (.079, .014), (.094, -.004), (.102, -.020), (.088, -.031), (.090, -.043), (.084, -.052), (.087, -.062), (.078, -.072), (.080, -.088), (.066, -.102), (.036, -.098), (.004, -.074), (-.030, -.085), (-.080, -.050), (-.095, .010), (-.075, .075)))
    hair = bow(curve((.0, .121), (.050, .110), (.075, .080), (.064, .056), (.036, .030), (.026, -.010), (.010, -.044), (-.030, -.072), (-.080, -.076), (-.108, -.035), (-.110, .025), (-.086, .082), (-.045, .112)))
    neck = limb((.215, 1.030, .050), (.295, 1.090, .040)); torso = soft(unary_union([limb((-.01, .50, .150), (.03, .66, .128), (.095, .83, .126), (.165, .965, .098)), limb((.165, .965, .098), (.215, 1.02, .058))]), .02)
    skirt = soft(unary_union([limb((-.01, .50, .150), (.24, .525, .115), (.43, .505, .098)), Polygon([(-.03, .50), (.525, .50), (.555, .16), (.33, .13), (.08, .17)])]), .02)
    legs = unary_union([limb((.42, .30, .060), (.40, .10, .044)), limb((.40, .045, .042), (.53, .032, .030)), limb((.27, .30, .056), (.235, .10, .040)), limb((.235, .042, .040), (.355, .030, .028))])
    key = lambda a, x: af.translate(af.rotate(unary_union([rect(-.007, -.115, .007, .0), rect(0, -.115, .032, -.100), rect(0, -.086, .024, -.074)]), a, origin=(0, 0)), x, .385)
    return dict(legs=legs, far=limb((.21, .95, .05), (.36, .77, .044), (.52, .825, .034), (.625, .845, .028)), braid=limb((.215, 1.110, .044), (.055, 1.045, .046), (-.095, .900, .040), (-.170, .700, .037), (-.185, .500, .033), (-.180, .330, .027)),
                lock=unary_union([rect(-.228, .185, -.132, .268), ring(-.18, .275, .034).difference(ring(-.18, .275, .020))]), torso=torso, skirt=skirt, neck=neck, head=head, hair=hair, pin=LineString([(.325, 1.205), (.105, 1.350)]).buffer(.0085),
                keys=unary_union([ring(-.03, .455, .078).difference(ring(-.03, .455, .062)), key(-16, -.055), key(4, -.030), key(22, -.004)]), ties=unary_union([limb((-.150, .752, .040), (-.158, .735, .040)), limb((-.183, .385, .030), (-.183, .372, .030))]),
                upper=limb((.150, .955, .068), (.235, .775, .056), (.285, .735, .050)), wrap=limb((.285, .738, .047), (.44, .785, .040), (.545, .815, .033)), hand=limb((.555, .818, .031), (.615, .825, .024), (.655, .808, .013)))

def cat():
    """猫「螺丝」蜷着打盹，两只耳朵支着，尾巴绕到跟前。原点在肚子正下方。"""
    return dict(body=curve((-.155, .0), (-.186, .036), (-.178, .085), (-.150, .125), (-.100, .138), (-.050, .158), (.0, .190), (.060, .203), (.122, .182), (.172, .132), (.199, .070), (.190, .012), (.150, .0)),
                tail=limb((.188, .056, .024), (.130, .022, .022), (-.02, .018, .018), (-.13, .018, .013)),
                head=unary_union([af.scale(ring(-.138, .167, 1.0), .066, .058), Polygon([(-.201, .176), (-.203, .214), (-.197, .252), (-.168, .238), (-.146, .220)]), Polygon([(-.130, .220), (-.108, .236), (-.079, .249), (-.074, .212), (-.075, .174)])]))


def figure(shapes, cols, x, y, z, s=1.0, rim=.014):
    """照正面的轮廓一层层叠起来，朝着灯的那边描一道亮边。"""
    for i, (k, g) in enumerate(shapes.items()):
        g = af.translate(af.scale(g, s, s, origin=(0, 0)), x, y); zz = z + .004 * i; slab(g, zz, zz, cols[k], side=False)
        c = np.array(g.centroid.coords[0]); d = LAMP[:2] - c; n = np.linalg.norm(d); d = d / max(n, 1e-6) * rim * (1.5 if k in ("head", "hand", "wrap") else 1.0); lit = g.difference(af.translate(g, -d[0], -d[1])).buffer(-.0015)
        lum = float(cols[k] @ [.2126, .7152, .0722]); [slab(p, zz + .002, zz + .002, np.minimum(AMBER * (.42 + .9 * lum ** .5) * (1.0 if n < 1.0 else 1.0 / n), 1), side=False) for p in parts(lit) if p.area > 2e-5]


def people():
    dark = C(.060, .057, .060); K.GROUP[0] = "her"
    figure(her(), dict(legs=dark, far=C(.120, .108, .098), braid=dark, lock=BRASS * .55, torso=C(.098, .100, .118), skirt=C(.168, .148, .124), neck=C(.205, .168, .134), head=C(.265, .214, .166), hair=dark * .95, pin=BRASS * .85, keys=BRASS * .62, ties=C(.36, .33, .285), upper=C(.112, .114, .132), wrap=C(.46, .42, .36), hand=dark * .8), *SEAT)
    K.GROUP[0] = "cat"; figure(cat(), dict(body=dark * 1.05, tail=dark * 1.5, head=dark * 1.15), *CAT)
    # 她只到腰，往下化进墙里。先把嘴唇那样的小缺口填平、小尖磨圆，不然边一化开就成了一排牙
    whole = lambda d, x, y, s: af.translate(af.scale(unary_union([g for k, g in d.items() if k not in ("legs", "skirt", "keys", "lock")]).buffer(.026).buffer(-.026).simplify(.0015), s, s, origin=(0, 0)), x, y)
    on = lambda x, y: (x, y, BACK + .012)
    feather("shade_her", whole(her(), *HER_SHADE), .050, on); feather("shade_cat", whole(cat(), *CAT_SHADE), .055, on)


# ───────── 屋子 ─────────
def wall(side):
    """两头的侧墙往里收一点，正对着看也看得见墙面。side：-1 左、1 右。→ z 处墙面在 x 多少。"""
    return lambda z: side * (W - .40 * np.clip((.6 - z) / (.6 - BACK), 0, 1))

def shell():
    K.GROUP[0] = "room"; R, L = wall(1), wall(-1); n, m = 26, 9; xs, ys = np.linspace(L(BACK), R(BACK), n + 1), np.linspace(0, H, m + 1)
    for i in range(n):                                                                                                                      # 土墙：一整片，深浅只差一点点
        for j in range(m): quad((xs[i], ys[j], BACK), (xs[i + 1], ys[j], BACK), (xs[i + 1], ys[j + 1], BACK), (xs[i], ys[j + 1], BACK), PLASTER)
    box(L(BACK), R(BACK), 0, .11, BACK, BACK + .07, BOARD); box(L(BACK), R(BACK), H - .26, H, BACK, BACK + .16, DEEP * 1.5)                                                                                # 脚线、顶上的枋
    for x in (-2.98, 2.62): box(x - .085, x + .085, 0, H - .26, BACK, BACK + .10, WOOD * 1.12)
    # 楼板：一条条顺着街铺，前头切开
    z = FRONT
    while z > BACK + .01:
        to = max(z - rng.uniform(.30, .42), BACK); c = FLOOR * rng.uniform(.93, 1.06); xs = np.linspace(-W, W, 19)
        for a, b in zip(xs, xs[1:]): quad((a, 0, z), (b, 0, z), (b, 0, to + .012), (a, 0, to + .012), c)
        z = to
    quad((-W - .1, -.012, FRONT), (W + .1, -.012, FRONT), (W + .1, -.012, BACK - .3), (-W - .1, -.012, BACK - .3), FLOOR * .5)
    quad((-W - .3, -.02, BACK - .02), (W - .1, -.02, BACK - .02), (W - .1, H + .1, BACK - .02), (-W - .3, H + .1, BACK - .02), CUT); quad((-W, H - .001, FRONT), (W, H - .001, FRONT), (W, H - .001, BACK), (-W, H - .001, BACK), DEEP)               # 接缝里别漏出光；顶上的楼板
    # 左墙：一排门板，里头横着一根闩，门闩着
    f = np.linspace(.6, -3.45, 10); at = lambda z, y, d=0.0: (L(z) + d, y, z)
    for a, b in zip(f, f[1:]): quad(at(b + .012, 0), at(a - .012, 0), at(a - .012, 2.34), at(b + .012, 2.34), BOARD * rng.uniform(.90, 1.08))
    quad(at(f[-1], 0, -.03), at(f[0], 0, -.03), at(f[0], 2.34, -.03), at(f[-1], 2.34, -.03), DEEP); beam = lambda z0, z1, y0, y1, d, c: [quad(at(z0, y0, d), at(z1, y0, d), at(z1, y1, d), at(z0, y1, d), c), quad(at(z0, y1, 0), at(z1, y1, 0), at(z1, y1, d), at(z0, y1, d), c * 1.3), quad(at(z1, y0, 0), at(z1, y0, d), at(z1, y1, d), at(z1, y1, 0), c * .8)]
    beam(-3.62, 1.02, 1.08, 1.24, .13, WOOD * 1.25)
    for z in (.45, -1.30, -3.05): beam(z - .08, z + .08, .98, 1.36, .19, DEEP * 1.5)
    beam(-3.62, FRONT, 2.34, 2.52, .05, WOOD * .9); quad(at(BACK, 2.52), at(FRONT, 2.52), at(FRONT, H), at(BACK, H), PLASTER * .82); quad(at(BACK, 0), at(f[-1], 0), at(f[-1], 2.34), at(BACK, 2.34), PLASTER * .84); quad(at(f[0], 0), at(FRONT, 0), at(FRONT, 2.34), at(f[0], 2.34), BOARD * .8)
    # 右墙：木板墙，他走的那条线上开着一扇窄窗
    at = lambda z, y, d=0.0: (R(z) + d, y, z); f = np.linspace(-.62, BACK, 9)
    for a, b in zip(f, f[1:]): quad(at(a - .01, 0), at(b + .01, 0), at(b + .01, H), at(a - .01, H), BOARD * rng.uniform(.92, 1.08))
    quad(at(-.62, 0, .02), at(BACK, 0, .02), at(BACK, H, .02), at(-.62, H, .02), DEEP); quad(at(FRONT, 0), at(-.62, 0), at(-.62, SILL), at(FRONT, SILL), BOARD * .92); quad(at(FRONT, TOP), at(-.62, TOP), at(-.62, H), at(FRONT, H), BOARD * .85)
    for y, k in ((SILL, 1.0), (TOP, .8)): box(R(0) - .07, W + .16, y - .07, y, -.72, FRONT, WOOD * k)                                                                                                          # 窗台、窗楣
    box(R(-.66) - .05, W + .12, 0, H, -.76, -.60, WOOD * 1.05)
    # 顶上：一根根檩子头
    for x in np.linspace(-3.85, 3.85, 8): box(x - .075, x + .075, H - .20, H, BACK + .16, FRONT - .15, DEEP * 1.15)


def things():
    K.GROUP[0] = "room"; b0, b1, zf, zb, t = -1.28, 1.22, -1.98, -2.92, .75
    box(b0, b1, t - .07, t, zb, zf, WOOD * 1.25)                                                                                              # 工作台
    for x in (b0 + .09, b1 - .09):
        for z in (zf - .06, zb + .14): box(x - .045, x + .045, 0, t - .07, z - .08, z, WOOD * 1.05)
    box(b0 + .13, b1 - .13, .17, .21, zb + .1, zf - .1, WOOD * 1.0); box(.18, 1.08, t - .22, t - .07, zf - .3, zf - .03, WOOD * 1.12); slab(rect(.55, t - .16, .71, t - .135), zf - .02, zf - .03, BRASS * .7, side=False)
    x, z = SEAT[0], SEAT[2]; box(x - .19, x + .17, .37, .42, z - .17, z + .17, WOOD * 1.3)                                                       # 她坐的凳子
    for a in (-.15, .13): pole((x + a, 0, z + .13), (x + a * .9, .37, z + .09), .022, WOOD * 1.1)
    for x, w, h in ((-.72, .52, .24), (.02, .60, .30), (.72, .46, .20)): box(x - w / 2, x + w / 2, .21, .21 + h, -2.7, -2.25, BOARD * rng.uniform(.8, .95))                                                  # 台子底下的箱子
    K.GROUP[0] = "flat"; z = -2.18; up = lambda *a: rect(a[0], t + a[1], a[2], t + a[3])
    slab(unary_union([up(-.99, .0, -.83, .10), LineString([(-.965, t + .10), (-.965, t + .155), (-.90, t + .175), (-.868, t + .15)]).buffer(.010)]).difference(up(-.955, .025, -.875, .078)), z, z - .05, BRASS * .80)       # 拆了一半的铜锁：锁梁拔出来，里头空着
    slab(up(-.80, 0, -.735, .012), z, z, BRASS * .7, side=False); slab(LineString([(-.72 + .008 * i, t + .010 + .018 * (i % 2)) for i in range(9)]).buffer(.004), z, z, BRASS * .8, side=False)          # 锁舌、小铜簧
    slab(LineString([(-.60, t + .012), (-.44, t + .020)]).buffer(.007), z, z, C(.30, .29, .27), side=False); slab(LineString([(-.655, t + .011), (-.60, t + .012)]).buffer(.014), z, z, WOOD * 1.3, side=False)                         # 锉刀
    x, y = LAMP[0], t; q = z - .08                                                                                                           # 油灯：盏、柱、座
    slab(unary_union([Polygon([(x - .085, y), (x + .085, y), (x + .06, y + .025), (x - .06, y + .025)]), rect(x - .013, y, x + .013, y + .17), ring(x, y + .085, .024), Polygon([(x - .030, y + .165), (x + .030, y + .165), (x + .082, y + .225), (x - .100, y + .225)]), LineString([(x + .072, y + .21), (x + .115, y + .17), (x + .085, y + .12), (x + .02, y + .13)]).buffer(.007)]), q, q - .03, BRASS * .62)
    slab(rect(x - .100, y + .219, x + .082, y + .227), q + .002, q, C(.98, .78, .46), side=False)
    fl = lambda k: Polygon([(x - .012 * k, y + .222), (x - .023 * k, y + .252), (x - .015 * k, y + .29), (x + .002, y + .29 + .052 * k), (x + .018 * k, y + .285), (x + .023 * k, y + .250), (x + .012 * k, y + .222)]); slab(fl(1.25), q + .004, q, C(1.0, .80, .42), side=False); slab(fl(.75), q + .006, q, C(1.0, .95, .80), side=False)
    # 钥匙挂板，挂在右边那一格墙上，比他头高
    K.GROUP[0] = "room"; a, b, y0 = 2.86, 3.72, 1.86; z = BACK + .05; box(a, b, y0, y0 + .56, BACK, z, WOOD * 1.25); K.GROUP[0] = "flat"
    for r, yy in enumerate((y0 + .50, y0 + .27)):
        for i in range(6):
            x = a + .10 + i * .132; g = unary_union([ring(x, yy - .02, .020).difference(ring(x, yy - .02, .010)), rect(x - .0055, yy - .15 - .02 * (i % 3), x + .0055, yy - .035), rect(x, yy - .15 - .02 * (i % 3), x + .026, yy - .137 - .02 * (i % 3))])
            if (r, i) != (1, 3): slab(g, z + .01, z + .01, BRASS * rng.uniform(.62, .95), side=False)
    # 台子、凳子、墙根落地的暗处
    flat = lambda x, y: (x, .003, y); feather("shade_floor", rect(b0 - .02, zb - .15, b1 + .06, zf + .02), .34, flat, .62); feather("shade_floor", ellipse(SEAT[0] + .10, SEAT[2] + .10, .36, .20), .20, flat, .6); feather("shade_floor", rect(-W, BACK - .3, W, BACK + .16), .34, flat, .5)
    feather("light_floor", Polygon([(4.05, -.50), (4.05, .62), (2.45, 1.02), (2.45, -.86)]), .42, flat, .27)                                       # 窗口照进来的一块冷光
    top = lambda x, y: (x, t + .003, y); feather("shade_floor", ellipse(CAT[0] + .02, CAT[2] + .02, .24, .09), .10, top, .75); feather("shade_floor", ellipse(LAMP[0], LAMP[2] + .06, .11, .06), .06, top, .6)

ellipse = lambda x, y, a, b: Polygon([(x + a * math.cos(t), y + b * math.sin(t)) for t in np.arange(16) * math.pi / 8])


def outside():
    """窗外：冷的雾、街、窗下垫脚的箱子、撑开的窗板。再往右就黑下去。"""
    K.GROUP[0] = "flat"; mist = lambda x, y: C(.345, .392, .440) * (1.0 - .72 * np.clip((x - 5.4) / 4.2, 0, 1)) * (1.05 - .42 * np.clip((y - 1.6) / 4.6, 0, 1)); xs, ys = np.linspace(3.6, 11.0, 13), np.linspace(-1.2, 9.0, 9); z = -7.0
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]): blend("flat", (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mist(x0, y0), mist(x1, y0), mist(x1, y1), mist(x0, y1))
    wet = lambda x: C(.215, .240, .268) * (1.0 - .70 * np.clip((x - 5.0) / 2.6, 0, 1)); xs = np.linspace(W + .1, 9.0, 9)
    for x0, x1 in zip(xs, xs[1:]): blend("flat", (x0, STREET, FRONT), (x1, STREET, FRONT), (x1, STREET, -7), (x0, STREET, -7), wet(x0), wet(x1), wet(x1), wet(x0)); blend("flat", (x0, STREET - .03, FRONT), (x1, STREET - .03, FRONT), (x1, STREET, FRONT), (x0, STREET, FRONT), wet(x0) * 2.0, wet(x1) * 2.0, wet(x1) * 2.0, wet(x0) * 2.0)
    d = C(.062, .068, .080); box(4.64, 5.16, STREET, STREET + .60, -.55, .45, d * 1.25); a, b = np.array([W + .10, TOP + .02]), np.array([W + .82, TOP - .46]); e = np.array([.03, .045])
    for p, q, c in ((a, b, d), (a + e, b + e, d * 1.4)): quad((*p, .68), (*q, .68), (*q, -.70), (*p, -.70), c)                                  # 撑开的窗板：看见的是它侧着的那条边
    quad((*a, .68), (*b, .68), (*(b + e), .68), (*(a + e), .68), d); pole((W + .10, SILL + .05, .62), (*(b - [.06, -.02]), .62), .013, d * 1.6)


def section():
    """剖开的那一刀：墙、楼板、楼上，全是黑的，把亮的那一格框起来。"""
    K.GROUP[0] = "flat"; z = FRONT; far = 14.0
    slab(rect(-far, -far, W + .10, STREET - .03), z, z, CUT, side=False); slab(rect(-far, STREET - .03, -W, far), z, z, CUT, side=False); slab(rect(-W, H, W + .10, far), z, z, CUT, side=False); slab(rect(W, H, W + .60, far), z, z, CUT, side=False)
    slab(rect(W + .10, -far, far, STREET - .03), z, z, CUT, side=False); slab(rect(W, -.13, W + .10, SILL - .07), z, z, CUT * 1.2, side=False); slab(rect(W, TOP, W + .10, H), z, z, CUT * 1.2, side=False)
    slab(Polygon([(W + .60, H + 2.25), (W + 1.62, H + 1.86), (W + 1.66, H + 2.02), (W + .60, H + 2.9)]), z, z, CUT, side=False)                                # 檐
    for x in np.linspace(-W + .16, W - .02, 6): slab(rect(x - .10, STREET + .12, x + .10, -.13), z, z, CUT, side=False); slab(rect(x - .19, STREET - .03, x + .19, STREET + .13), z, z, CUT, side=False)             # 吊脚柱和垫的石头
    for x0, x1 in zip(np.linspace(-W - .1, W + .1, 13), np.linspace(-W - .1, W + .1, 13)[1:]): dim = lambda x: C(.165, .188, .214) * (.18 + .82 * np.clip((x + W) / (2 * W), 0, 1) ** 1.8); blend("flat", (x0, STREET - .08, z - .05), (x1, STREET - .08, z - .05), (x1, -.13, z - .05), (x0, -.13, z - .05), dim(x0) * 1.25, dim(x1) * 1.25, dim(x1) * .6, dim(x0) * .6)     # 楼板底下透过来的一线冷光
    quad((-W, -.028, z + .001), (W + .10, -.028, z + .001), (W + .10, 0, z + .001), (-W, 0, z + .001), EDGE); slab(rect(-W, -.13, W + .10, -.028), z, z, C(.120, .104, .086), side=False)


def build():
    """→ {组名: [(面 [k,3,3], 颜色 [k,3,3])]}"""
    K.OUT.clear(); FINE.clear(); shell(); things(); people(); outside(); section(); K.GROUP[0] = ""
    out = {g: [(np.concatenate([t for t, _ in v]), np.repeat(np.concatenate([c for _, c in v])[:, None], 3, 1))] for g, v in K.OUT.items()}
    for g, v in FINE.items(): out.setdefault(g, []).extend(v)
    return out


if __name__ == "__main__":
    import pack
    pack.store(sys.argv[1], build(), [LAMP])
