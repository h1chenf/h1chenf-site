# -*- coding: utf-8 -*-
"""修锁铺屋里那一间：一只剖开的木匣子，里头一盏油灯，灯芯坐着缝东西，猫蹲在灯边。
坐标是这间房自己的：x = 0 在屋子正中，y = 0 是楼板，z = 0 是他走的那条线，从 z = 1.6 那儿剖开。宽 8.8 米，和外头那栋一样；窗台、窗顶的高低跟 chapter1.py 的 lit_window 对得上。

颜色写的是灯照着的时候大概看到的数，灯在游戏里现算（rooms/shop/lamp.gdshader），名字带 flat 的几组不算灯，写多少是多少。docs/08 定的：土墙 4 到 5.5，墙上两道影子 0.6 到 1.2，颜色只有灯的琥珀，窗外一丝冷雨蓝。
墙上只有她和猫两道影子。他自己就是影子，照不出影子来，别给他补。"""
import math, sys
import numpy as np
from shapely import constrained_delaunay_triangles
from shapely import affinity as af
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import polygonize, unary_union
import chapter1 as K
from chapter1 import C, box, pole, put, quad, slab

W, H, BACK, FRONT = 4.4, 2.9, -4.0, 1.6           # 半边多宽、顶多高、后墙在哪、从哪儿剖开
SILL, TOP = .70, 2.42                             # 窗台、窗顶离楼板多高
STREET = -.5                                      # 外头的街比楼板低这么多
# 灯火、她坐的凳子、猫、墙上两道影子各在哪。都跟墙不相干，演过场要挪就改这儿；影子是 (左右, 高低, 放大几倍)
LAMP = np.array([-.30, 1.03, -2.30])
SEAT, CAT = np.array([-1.86, 0, -2.45]), np.array([.34, .752, -2.32])
HER_SHADE, CAT_SHADE = (-2.78, .22, 1.55), (1.29, .73, 3.1)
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


MELT = [(-.5, 1.0), (-.25, .84), (0, .5), (.25, .16), (.5, 0.0)]      # 影子的边怎么化开：离轮廓几成宽、有多浓，从里往外


def feather(name, g, wide, at, strong=1.0):
    """一片边上化开的影子。颜色里存的不是颜色，是有多浓。at(x, y) → 三维里的点。"""
    was = None
    for off, a in MELT:
        now = g.buffer(off * wide, quad_segs=3).segmentize(.10)
        if was is None: t = cells(now); fine(name, [[at(*v) for v in q] for q in t], np.full(t.shape[:2] + (3,), a * strong))
        else:
            old, b = was; edge = unary_union([p.boundary for p in parts(old)]); t = cells(now.difference(old)); v = [[strong * (b if edge.distance(Point(p)) < 1e-6 else a) for p in q] for q in t]
            fine(name, [[at(*p) for p in q] for q in t], np.repeat(np.array(v)[:, :, None], 3, 2))
        was = now, a


def cast(name, layers, less, at):
    """几片叠在一起的影子，合成一层：叠着的地方取浓的那片，整个变淡的时候才不会一圈深一圈浅。layers 是 [(轮廓, 边上化开多宽)]。
    有多浓存在红里；less 是以后要从里头抽掉的一条，抽掉以后各处还剩几成存在绿里，抽不抽由 rooms/shop/shade.gdshader 管。"""
    rings = lambda g, w: [g.buffer(o * w, quad_segs=3).segmentize(.10) for o, _ in MELT]
    level = lambda g, w: lambda p: float(np.interp(g.boundary.distance(p) * (-1 if g.contains(p) else 1), [o * w for o, _ in MELT], [a for _, a in MELT]))
    dark, gone = [level(*l) for l in layers], level(less, .018); lines = [r.boundary for l in layers + [(less, .018)] for r in rings(*l) if not r.is_empty]
    for f in polygonize(unary_union(lines)):
        if max(d(f.representative_point()) for d in dark) <= 0: continue
        t = cells(f); v = [[(max(d(q) for d in dark), 1 - gone(q), 0) for q in map(Point, k)] for k in t]; fine(name, [[at(*p) for p in k] for k in t], v)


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
    """灯芯坐着，脸朝右，低头缝东西：脑后一个低低的髻，簪子从髻里横穿过去，两头都露；手腕往下折，两根指头捏一根针。腰后一圈钥匙，小臂缠白布，指头发黑。
    轮廓是主美定的那一套，选档那一页的影子也从这儿取（tools/taper/menu/windows.py），要改两边一起变。原点在凳子正下方的地上，单位米。"""
    bow = lambda g: af.translate(af.rotate(g, -23, origin=(0, 0)), .318, 1.158)                                                                    # 头低着
    head = bow(curve((.0, .108), (.050, .098), (.079, .066), (.085, .034), (.079, .014), (.094, -.004), (.102, -.020), (.088, -.031), (.090, -.043), (.084, -.052), (.087, -.062), (.078, -.072), (.080, -.088), (.066, -.102), (.036, -.098), (.004, -.074), (-.030, -.085), (-.080, -.050), (-.095, .010), (-.075, .075)))
    hair = bow(curve((.0, .121), (.050, .110), (.075, .080), (.064, .056), (.036, .030), (.026, -.010), (.010, -.044), (-.030, -.072), (-.080, -.076), (-.108, -.035), (-.110, .025), (-.086, .082), (-.045, .112)))
    knot = bow(af.rotate(af.scale(Point(-.118, -.078).buffer(1, quad_segs=8), .052, .043), 32))
    torso = curve((.268, 1.092), (.232, 1.056), (.190, 1.026), (.136, .990), (.084, .925), (.042, .835), (.006, .720), (-.016, .590), (-.026, .440), (.230, .440), (.236, .590), (.246, .700), (.258, .800), (.266, .900), (.284, .985), (.312, 1.030), (.345, 1.052))
    skirt = soft(unary_union([limb((.075, .505, .105), (.24, .525, .115), (.43, .505, .098)), Polygon([(-.03, .50), (.525, .50), (.555, .16), (.33, .13), (.08, .17), (-.03, .42)])]), .02)
    legs = unary_union([limb((.42, .30, .060), (.40, .10, .044)), limb((.40, .045, .042), (.53, .032, .030)), limb((.27, .30, .056), (.235, .10, .040)), limb((.235, .042, .040), (.355, .030, .028))])
    key = lambda a, x: af.translate(af.rotate(unary_union([rect(-.007, -.115, .007, .0), rect(0, -.115, .032, -.100), rect(0, -.086, .024, -.074)]), a, origin=(0, 0)), x, .545)
    line = lambda a: np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); c, u, n, v = np.array(knot.centroid.coords[0]), line(108), np.array([.599, .780]), line(-116)
    return dict(legs=legs, torso=torso, skirt=skirt, neck=torso.intersection(limb((.262, 1.040, .040), (.330, 1.100, .040))), head=head, knot=knot, hair=hair, pin=limb((*(c - u * .090), .0066), (*(c + u * .070), .0078), (*(c + u * .098), .0100)),
                keys=unary_union([ring(.035, .610, .066).difference(ring(.035, .610, .053)), key(-16, .012), key(4, .036), key(22, .061)]), upper=limb((.190, .930, .058), (.280, .752, .052), (.342, .768, .047)),
                needle=LineString([n - v * .022, n + v * .080]).buffer(.0056), wrap=limb((.300, .752, .040), (.342, .768, .036), (.405, .812, .031), (.468, .852, .024)),
                hand=unary_union([limb((.462, .850, .0240), (.502, .864, .0290), (.540, .858, .0260)),                                                # 手背，再是五根指头
                                  limb((.538, .858, .0170), (.584, .842, .0140), (.605, .810, .0120), (.601, .784, .0100)), limb((.496, .846, .0180), (.540, .814, .0145), (.578, .790, .0122), (.596, .780, .0100)),
                                  limb((.542, .866, .0165), (.602, .858, .0135), (.632, .832, .0118), (.637, .812, .0098)), limb((.540, .872, .0160), (.604, .876, .0130), (.644, .858, .0112), (.656, .840, .0092)),
                                  limb((.534, .876, .0140), (.590, .890, .0115), (.630, .888, .0098), (.650, .876, .0080))]))

def her_shade():
    """她落在墙上的影子，到离地 0.44 米。分三样：身子、手、簪子和针。越细的边越要清楚，化开得越少。"""
    d = her(); big = unary_union([d[k] for k in ("torso", "head", "hair", "knot", "upper")]).buffer(.016).buffer(-.016)                          # 嘴唇那样的小缺口填平，不然边一化开像一排牙
    return big, unary_union([d["wrap"], d["hand"]]), unary_union([d["pin"], d["needle"]])

def her_strand():
    """他头一次碎，她从自己影子上抽掉的那一条：从肩膀顶上直直地切到底，肩膀那道边也切断，露出后头的墙，别处照样黑（docs/02「两只钟」）。
    样子是主美定的：弯的、两头尖的、肩膀没切断的，都会看成一根白辫子或者一条带子。上头停在髻和簪子底下，别碰着它们。选档那一页也用它，跟 her() 一个原点。"""
    return rect(.151, .36, .185, 1.050)

def cat():
    """猫「螺丝」朝着灯蹲着：背弓着，肚子一直到台子上，尾巴搭在身后，尖儿翘着。原点在肚子正下方，往下多做五厘米，藏在台子里。轮廓也是跟选档那一页共用的。"""
    return dict(body=curve((-.158, -.05), (-.166, .010), (-.150, .040), (-.140, .085), (-.128, .130), (-.075, .170), (-.030, .198), (.030, .222), (.088, .212), (.134, .172), (.160, .110), (.170, .045), (.166, -.05)),
                tail=limb((.120, .024, .026), (.178, .018, .0200), (.212, .022, .0180), (.234, .046, .0155), (.229, .078, .0120)),
                head=unary_union([af.scale(Point(-.122, .163).buffer(1, quad_segs=8), .060, .050), Polygon([(-.180, .170), (-.180, .205), (-.170, .250), (-.143, .224), (-.128, .206)]), Polygon([(-.118, .208), (-.098, .225), (-.070, .250), (-.064, .206), (-.066, .168)])]))

def cat_shade(): return unary_union(list(cat().values())).buffer(.006).buffer(-.006)


def figure(shapes, cols, x, y, z, s=1.0, rim=.014):
    """照正面的轮廓一层层叠起来，朝着灯的那边描一道亮边。针太细，描了就跟墙一样亮，看不见了，不描。"""
    for i, (k, g) in enumerate(shapes.items()):
        g = af.translate(af.scale(g, s, s, origin=(0, 0)), x, y); zz = z + .004 * i; slab(g, zz, zz, cols[k], side=False)
        if k == "needle": continue
        c = np.array(g.centroid.coords[0]); d = LAMP[:2] - c; n = np.linalg.norm(d); d = d / max(n, 1e-6) * rim * (1.5 if k in ("head", "hand", "wrap") else 1.0); lit = g.difference(af.translate(g, -d[0], -d[1])).buffer(-.0015)
        lum = float(cols[k] @ [.2126, .7152, .0722]); [slab(p, zz + .002, zz + .002, np.minimum(AMBER * (.42 + .9 * lum ** .5) * (1.0 if n < 1.0 else 1.0 / n), 1), side=False) for p in parts(lit) if p.area > 2e-5]


def people():
    dark = C(.060, .057, .060); K.GROUP[0] = "her"
    figure(her(), dict(legs=dark, torso=C(.098, .100, .118), skirt=C(.168, .148, .124), neck=C(.205, .168, .134), head=C(.265, .214, .166), knot=dark * .95, hair=dark * .95, pin=BRASS * .85, keys=BRASS * .62, upper=C(.112, .114, .132), needle=dark, wrap=C(.46, .42, .36), hand=dark * .8), *SEAT)
    K.GROUP[0] = "cat"; figure(cat(), dict(body=dark * 1.05, tail=dark * 1.5, head=dark * 1.15), *CAT)
    at = lambda g, x, y, s: af.translate(af.scale(g.simplify(.0015 if g.area > .05 else .0006), s, s, origin=(0, 0)), x, y); on = lambda x, y: (x, y, BACK + .012)
    cast("shade_her", [(at(g, *HER_SHADE), wide) for g, wide in zip(her_shade(), (.050, .024, .014))], at(her_strand(), *HER_SHADE), on)              # 身子往下化进墙里，在 rooms/shop/shop_room.gd 的 fade；抽没抽掉那一条也在那儿管
    feather("shade_cat", at(cat_shade(), *CAT_SHADE), .055, on)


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
    K.GROUP[0] = "room"; b0, b1, zf, zb, t = -1.28, 1.76, -1.98, -2.92, .75
    box(b0, b1, t - .07, t, zb, zf, WOOD * 1.25)                                                                                              # 工作台。右头放到猫的影子外头，影子才落得到台子上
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
    # 她写给自己的纸条：压在锁底下，半截搭在台沿外头，朝着镜头。头一次碎了以后才摆出来（shop_room.gd 的 wear）。比后头的墙亮一截，边才清楚
    K.GROUP[0] = "note"; a, b = (-.974, -.846), (-.962, -.838); y1, z1 = t - .188, zf + .012; ink = C(.215, .172, .130); pale = lambda k: C(.835, .722, .552) * k
    quad((a[0], t + .004, z), (a[1], t + .004, z), (a[1], t + .004, zf + .006), (a[0], t + .004, zf + .006), pale(1.0)); blend("note", (b[0], y1, z1), (b[1], y1 + .010, z1), (a[1], t + .004, zf + .006), (a[0], t + .004, zf + .006), pale(.94), pale(.94), pale(1.0), pale(1.0))
    for i, (x, n) in enumerate(((-.874, 6), (-.904, 5))):                                                                                    # 竖着两行小字，远看是两道墨
        for k in range(n): y = t - .028 - .0225 * k; slab(rect(x - .0072 + .0018 * (k % 2) + .008 * (t - y), y - .0165 + .0035 * ((k + i) % 3 == 0), x + .0066 + .008 * (t - y), y), z1 + .002, z1 + .002, ink, side=False)
    K.GROUP[0] = "flat"; x, y = LAMP[0], t; q = z - .08                                                                                      # 油灯：盏、柱、座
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
    """剖开的那一刀：墙、楼板、楼上，全是黑的，把亮的那一格框起来。一块块互相压着一点边，不然缝里会漏一两个亮点。"""
    K.GROUP[0] = "flat"; z = FRONT; far = 14.0
    slab(rect(-far, -far, W + .10, STREET - .03), z, z, CUT, side=False); slab(rect(-far, STREET - .08, -W, far), z, z, CUT, side=False); slab(rect(-W - .05, H, W + .10, far), z, z, CUT, side=False); slab(rect(W, H, W + .60, far), z, z, CUT, side=False)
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
