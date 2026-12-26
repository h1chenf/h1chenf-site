"""一条中性的街，照 GPT 阶段二那段话搭：两侧几栋建筑，一个普通人站在门口，旁边一盏灯、一辆木车、一棵树、一面有字的招牌，地上有积水，远处一座高塔。
不带任何画风，也不算哪个地区的房子。每种画风都拿它来画：同一个空间、同一个构图、同一个镜头。
坐标：X 往右，Y 往街里头，Z 朝上，米。镜头站在原点。每个零件是 (点, 面, 属性)，名字是“料_东西”，料决定材质。
用法：build.py [存到哪]"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); U = os.path.join(HERE, '..', 'underground'); sys.path[:0] = [HERE, os.path.join(U, 'style'), U]
import kit as k, house as h
from house import A, bar, disc, face, flags, join, loft, planks, rect, rubble, slab, solid, tone
from kit import block, fbm, ss, unit
import person
WORK = os.path.expanduser(os.environ.get('STREET_WORK', '~/work/street')); S = h.Set(); g = k.rng(11)
at = lambda x, y, z=0.0, turn=0.0, tip=0.0: k.move((x, y, z), 1.0, rz=math.radians(turn), rx=math.radians(tip))

# 街的样子：每栋朝街那一面从哪儿到哪儿（站在街上看，左手边到右手边）
L1 = (A(-2.45, .4), A(-2.45, 4.75)); L2 = (A(-2.35, 5.15), A(.16, 9.05)); L3 = (A(.18, 9.55), A(2.05, 17.4)); L4 = (A(2.25, 18.2), A(5.0, 27.5)); R1 = (A(2.55, 4.55), A(2.45, .4)); R2 = (A(4.5, 17.6), A(3.05, 9.5)); R3 = (A(7.3, 27.0), A(5.2, 18.6))
turn_of = lambda q: math.degrees(math.atan2(*(q[1] - q[0])[::-1])); long_of = lambda q: float(np.linalg.norm(q[1] - q[0]))
POOLS = [(1.05, 6.1, .60, 1.50, .042), (-.45, 4.95, .95, .50, .036), (.55, 9.0, .42, .8, .034), (2.1, 12.8, .5, 1.3, .036)]          # 积水：中心、半宽、半长、多深
ROOFS = {}          # 每片瓦顶：左前角、转向、连挑檐多长、挑檐、屋脊离前墙多远、脊到檐多远、坡长、一垄多宽、一片多长（layers.py 拿它数是第几片瓦）
def dip(x, y): return -sum(d * np.exp(-(((x - a) / w) ** 2 + ((y - b) / l) ** 2) ** 1.4) for a, b, w, l, d in POOLS)


# ---------- 墙、门、窗、顶 ----------
def wall(tag, q, z1, holes=(), seed=1, plinth=.52, deep=.26, z0=0.0, cell=.20, dark=1.0, top=()):
    """一面抹灰的墙：门窗洞留好，面上有点不平，墙脚返潮；底下一截是石头。holes：(左, 右, 下, 上)，下沿贴地的是门。top：山墙尖上多出来的几个角。"""
    L, xf = long_of(q), at(*q[0], z0, turn_of(q)); doors = sorted(o for o in holes if o[2] < .01); line = [(0, 0)] + [p for a, b, _, d in doors for p in ((a, 0), (a, d), (b, d), (b, 0))] + [(L, 0), (L, z1), *top, (0, z1)]
    V, F, _ = k.plate(line, [[(a, c), (b, c), (b, d), (a, d)] for a, b, c, d in holes if c >= .01], deep, area=cell * cell / 2).tris(); P = np.c_[V[:, 0], 0 * V[:, 0] + seed * 3.7, V[:, 2]]; front = V[:, 1] < .01; V[:, 1] += front * .013 * fbm(P * 1.3, seed, 3); damp = ss(1.1, .2, V[:, 2] + .35 * fbm(P * [1.5, 1, .8], seed + 1, 3)); c = (1 + .13 * fbm(P * 1.0, seed + 3, 3) - .30 * damp) * dark * np.where(front, 1, .92); S.put('灰泥_' + tag, (V, F, tone(V, c)), xf)
    if plinth:
        e = [0] + [x for a, b, _, _ in doors for x in (a, b)] + [L]
        for a, b in zip(e[::2], e[1::2]):
            if b - a > .15: S.put('石_脚' + tag, rubble(b - a, plinth, g, .34, .26), lambda V, a=a: xf(V + [a, -.075, 0]))
    return xf


def room(tag, xf, a, b, z0, z1, deep=2.4, glow=0.0, y=.27):
    """门窗后头的屋子：几片暗的面，挡住天光。glow：里头点着灯，后墙有多亮。"""
    X = lambda *q: np.array(q, float).reshape(2, 2, 3); e = .5; S.put('屋里_' + tag, join([face(X((a - e, deep, z0), (b + e, deep, z0), (a - e, deep, z1), (b + e, deep, z1)), (0, -1, 0), .7, glow), face(X((a - e, y, z0), (a - e, deep, z0), (a - e, y, z1), (a - e, deep, z1)), (1, 0, 0), .6, glow * .5), face(X((b + e, y, z0), (b + e, deep, z0), (b + e, y, z1), (b + e, deep, z1)), (-1, 0, 0), .6, glow * .5), face(X((a - e, y, z0), (b + e, y, z0), (a - e, deep, z0), (b + e, deep, z0)), (0, 0, 1), .8), face(X((a - e, y, z1), (b + e, y, z1), (a - e, deep, z1), (b + e, deep, z1)), (0, 0, -1), .5)]), xf)


def window(tag, xf, x, z, w, t, cols=2, rows=3, sill=True, leaves=(0, 0), level=2, y=.11):
    """一扇格子窗：窗框、当中一根竖梃、细窗棂、玻璃、窗台、过梁，两边的木板窗开着贴在墙上。leaves：左右两扇开出来多少度，0 是没有。"""
    f = .055; W = [bar((a, y, z), (a, y, z + t), f, .07, (0, 1, 0)) for a in (x + f / 2, x + w - f / 2)] + [bar((x, y, b), (x + w, y, b), .07, f) for b in (z + f / 2, z + t - f / 2)]
    if cols > 1: W.append(bar((x + w / 2, y - .005, z), (x + w / 2, y - .005, z + t), .05, .07, (0, 1, 0)))
    if level == 2: W += [bar((x + f, y, z + t * i / rows), (x + w - f, y, z + t * i / rows), .03, .022, (0, 0, 1), 0) for i in range(1, rows)] + ([bar((x + w * i / 4, y, z + f), (x + w * i / 4, y, z + t - f), .022, .03, (0, 1, 0), 0) for i in (1, 3)] if w > .8 else [])
    S.put('木_窗' + tag, join(W), xf); xs = np.linspace(x + f, x + w - f, cols * 2 + 1 if w > .8 else cols + 1); zs = np.linspace(z + f, z + t - f, rows + 1)
    for i in range(len(xs) - 1):
        for j in range(rows): S.put('玻璃_窗' + tag, face([[[xs[i], y + .01, zs[j]], [xs[i + 1], y + .01, zs[j]]], [[xs[i], y + .01, zs[j + 1]], [xs[i + 1], y + .01, zs[j + 1]]]], (0, -1, 0), 1.0), xf)
    if sill: S.put('石_台' + tag, solid(block((x - .07, -.085, z - .075), (x + w + .07, .16, z), .014)), xf)
    S.put('木_梁' + tag, solid(block((x - .14, -.028, z + t), (x + w + .14, .14, z + t + .15), .014), .85), xf)
    for s, a in zip((-1, 1), leaves):
        if not a: continue
        ws = w / 2; P = join([planks(ws, t, g, .15), *[bar((.03, -.018, b), (ws - .03, -.018, b), .024, .085) for b in (t * .18, t * .82)], face([[[0, .05, 0], [ws, .05, 0]], [[0, .05, t], [ws, .05, t]]], (0, 1, 0), .8)]); q = math.radians(a); hinge = x if s < 0 else x + w
        S.put('木_板窗' + tag, P, lambda V, s=s, q=q, hinge=hinge: xf(np.c_[hinge + s * ((V[:, 0] if s > 0 else ws - V[:, 0]) * math.cos(q)) + 0 * V[:, 0], -.05 - (V[:, 0] if s > 0 else ws - V[:, 0]) * math.sin(q) + V[:, 1] * math.cos(q), V[:, 2] + z]))


def roof(tag, q, z, deep, rise, over=.42, ends=.35, seed=1, level=2, fine=1.0, sag=.05):
    """两坡的瓦顶，屋脊顺着街。deep：屋子进深。"""
    L = long_of(q); ROOFS['瓦_' + tag] = [*map(float, q[0]), turn_of(q), L + 2 * ends, ends, deep / 2, deep / 2 + over, math.hypot(deep / 2 + over, rise), *((.20, .27) if level == 2 else (.46, .56) if level else (.9, .9))]; R = h.roof(L + 2 * ends, deep / 2 + over, deep / 2 + over, rise, seed, 0.0, .20, .27, level, sag, lip=.034, horn=False, fine=fine); xf = at(*q[0], z, turn_of(q))
    for n, p in R.items(): S.put({'瓦': '瓦_', '脊': '瓦_脊', '檐底': '木_檐', '椽': '木_椽', '博风': '木_博风'}[n] + tag, p, lambda V: xf(V + [L / 2, deep / 2, 0]))


def beam(tag, xf, a, b, z, w=.10, t=.17, y=.0): S.put('木_枋' + tag, bar((a, y, z), (b, y, z), w, t, (0, 0, 1), .014, .85), xf)
def pole(tag, xf, x, z0, z1, w=.15, y=.0): S.put('木_柱' + tag, bar((x, y, z0), (x, y, z1), w, .12, (0, 1, 0), .014, .85), xf)


# ---------- 左边 ----------
def near_left():          # 贴着镜头的一面墙，把画框左边压住
    xf = wall('左一', L1, 6.2, [(1.7, 2.7, 1.05, 2.45)], 1); window('左一', xf, 1.7, 1.05, 1.0, 1.4, leaves=(14, 9)); room('左一', xf, 1.7, 2.7, .3, 2.8); beam('左一', xf, 0, long_of(L1), 3.05); S.put('铁_水管', loft(A((4.12, -.07, 6.2), (4.12, -.07, .34), (4.12, -.13, .20), (4.12, -.24, .16)), disc(.042, 8), (0, 1, 0)), xf)
    for z in (1.4, 3.4, 5.2): S.put('铁_水管', bar((4.03, -.05, z), (4.21, -.05, z), .10, .035), xf)
    end = (L1[1], L1[1] + A(-3.0, 0)); S.put('灰泥_左一', face([[[0, 0, 0], [3, 0, 0]], [[0, 0, 6.2], [3, 0, 6.2]]], (0, 1, 0), .8), lambda V: V + [L1[1][0] - 3, L1[1][1], 0])


def house():          # 主要看的这一栋：门、人、灯、窗、招牌都在它脸上
    L = long_of(L2); D = (.98, 2.03, 0, 2.28); xf = wall('左二', L2, 3.05, [D, (2.78, 3.86, 1.00, 2.20)], 2, cell=.16); window('左二', xf, 2.78, 1.00, 1.08, 1.20, leaves=(0, 11)); room('左二窗', xf, 2.78, 3.86, .5, 2.7, 1.6, .35); room('左二门', xf, D[0], D[1], .0, 2.7, 2.6)
    a, b, _, t = D; F = [bar((x, .06, 0), (x, .06, t), .085, .15, (0, 1, 0)) for x in (a + .042, b - .042)] + [bar((a, .06, t - .045), (b, .06, t - .045), .15, .09)]; S.put('木_门框', join(F), xf); S.put('木_梁门', solid(block((a - .18, -.035, t), (b + .18, .14, t + .19), .016), .85), xf)
    w = b - a - .18; leaf = join([planks(w, t - .10, g, .19), *[bar((.03, -.022, z), (w - .03, -.022, z), .03, .11) for z in (.30, 1.05, 1.80)], face([[[0, .05, 0], [w, .05, 0]], [[0, .05, t - .1], [w, .05, t - .1]]], (0, 1, 0), .8)]); c, s = math.cos(math.radians(74)), math.sin(math.radians(74)); S.put('木_门扇', leaf, lambda V: xf(np.c_[a + .09 + V[:, 0] * c - V[:, 1] * s, .14 + V[:, 0] * s + V[:, 1] * c, V[:, 2] + .01])); S.put('铁_门环', solid(k.lathe([(.030, 0), (.034, .012), (.012, .03), (0, .032)], 10)), lambda V: xf(np.c_[a + .09 + .72 * c + V[:, 2] * s + V[:, 0] * c, .14 + .72 * s - V[:, 2] * c + V[:, 0] * s, 1.05 + V[:, 1]]))
    for y0, y1, z in ((-.78, .0, .14), (-.42, .10, .28)): S.put('石_阶', solid(block((a - .22, y0, z - .20), (b + .22, y1, z), .022), .95), xf)          # 两级台阶，人站在上头那级
    S.put('石_槛', solid(block((a + .02, -.02, .20), (b - .02, .24, .315), .02), .9), xf)
    beam('左二', xf, -.05, L + .05, 3.02, .12, .18, -.01); [pole('左二', xf, x, .5, 3.0) for x in (.06, L - .06)]; roof('左二', L2, 3.10, 5.0, 2.75, seed=4, fine=1.0)
    end = L2[1]; n = A(-math.sin(math.radians(turn_of(L2))), math.cos(math.radians(turn_of(L2)))); S.put('灰泥_左二', face([[[*end, 0], [*(end + n * 5), 0]], [[*end, 3.1], [*(end + n * 5), 3.1]]], (.5, .8, 0), .85)); S.put('灰泥_左二', face([[[*L2[0], 0], [*(L2[0] + n * 5), 0]], [[*L2[0], 3.1], [*(L2[0] + n * 5), 3.1]]], (-.5, -.8, 0), .85))
    S.put('石_烟囱', join([solid(block((-.34, -.28, 0), (.34, .28, 2.5), .02)), solid(block((-.42, -.36, 2.3), (.42, .36, 2.46), .02)), solid(block((-.42, -.36, 2.58), (.42, .36, 2.70), .02), .9)]), lambda V: xf(V + [L - .9, 3.0, 5.0]))
    lamp(xf, 2.40, 2.52); sign(xf, L - .22, 2.98)
    return xf


def lamp(xf, x, z):          # 门边的灯：铁托臂挑出来，六面玻璃，里头亮着
    o = A(x, -.46, z); S.put('铁_灯臂', join([loft(A((x, -.02, z + .02), (x, -.16, z + .10), (x, -.32, z + .115), (x, -.46, z + .06), (x, -.46, z + .0)), disc(.013, 6), (1, 0, 0)), loft(A((x, -.02, z - .20), (x, -.12, z - .14), (x, -.24, z - .01), (x, -.32, z + .11)), disc(.010, 6), (1, 0, 0)), solid(block((x - .035, -.03, z - .27), (x + .035, .02, z + .09), .008))]), xf)
    r = .092; H = .25; hexa = lambda s, z_: [(o[0] + r * s * math.cos(i * math.pi / 3), o[1] + r * s * math.sin(i * math.pi / 3), o[2] + z_) for i in range(6)]; lo, up = hexa(.78, -.36), hexa(1.12, -.36 + H)
    S.put('铁_灯', join([bar(a, b, .013, .013, (.3, .2, 1), 0) for a, b in zip(lo, up)]), xf)
    S.put('铁_灯', join([solid(k.lathe([(r * .55, -.415), (r * .86, -.40), (r * .92, -.375), (r * .80, -.355)], 6)), solid(k.lathe([(r * 1.20, -.36 + H), (r * 1.42, -.36 + H + .012), (r * 1.36, -.36 + H + .03), (r * .62, -.045), (r * .50, -.030), (r * .30, -.02), (.012, .0)], 6))]), lambda V: xf(V + o))
    for i in range(6): a, b, c, d = lo[i], lo[(i + 1) % 6], up[(i + 1) % 6], up[i]; S.put('玻璃_灯', face([[a, b], [d, c]], (math.cos((i + .5) * math.pi / 3), math.sin((i + .5) * math.pi / 3), 0)), xf)
    S.put('亮_灯芯', solid(k.lathe([(.016, 0), (.030, .03), (.030, .06), (.016, .10), (.003, .135)], 10)), lambda V: xf(V + o + [0, 0, -.335])); S.put('铁_灯芯座', solid(k.lathe([(.034, -.03), (.034, 0), (.02, .012)], 10)), lambda V: xf(V + o + [0, 0, -.335]))


def sign(xf, x, z):          # 挑出来的招牌，正对着街口
    S.put('铁_牌臂', join([bar((x, 0, z), (x, -.92, z), .022, .022), loft(A((x, -.01, z - .34), (x, -.22, z - .22), (x, -.44, z - .02)), disc(.009, 6), (1, 0, 0)), solid(block((x - .04, -.02, z - .40), (x + .04, .02, z + .08), .008)), solid(k.lathe([(0, -.03), (.022, -.012), (.022, .012), (0, .03)], 8))]), xf)
    y0, y1, t = -.86, -.22, 1.06; b = z - .13 - t; [S.put('铁_牌链', bar((x, y, z - .01), (x, y, z - .13), .012, .02, (1, 0, 0), 0), xf) for y in (y0 + .09, y1 - .09)]
    S.put('木_牌框', join([bar((x, y, b - .02), (x, y, b + t + .02), .058, .045, (0, 1, 0)) for y in (y0, y1)] + [bar((x, y0 - .05, q), (x, y1 + .05, q), .062, .05) for q in (b, b + t)]), xf); S.put('牌_牌面', solid(block((x - .016, y0 + .02, b + .02), (x + .016, y1 - .02, b + t - .02), .004)), xf)
    for i, c in enumerate('杂货'):
        V, F = glyph(c, .46); S.put('字_字', (V, F, tone(V)), lambda V, i=i: xf(np.c_[x - .016 + V[:, 1], (y0 + y1) / 2 - V[:, 0], b + t - .29 - .47 * i + V[:, 2]]))          # 牌子朝街口那面


def glyph(c, size, font='/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'):
    """一个字：从字体取轮廓，鼓出来一点点。原点在字的正中，写在 (x,z) 面里，正面朝 -y。"""
    from PIL import Image, ImageDraw, ImageFont
    from skimage.measure import find_contours, approximate_polygon
    import triangle
    f = ImageFont.truetype(font, 220); a = Image.new('L', (260, 260), 0); ImageDraw.Draw(a).text((130, 130), c, font=f, fill=255, anchor='mm'); M_ = np.pad(np.asarray(a, float), 2); L = [approximate_polygon(q, .9)[:-1] for q in find_contours(M_, 127)]; L = [q for q in L if len(q) > 3]; V, E, n = [], [], 0
    for q in L: V.append(q); m = len(q); E.append(np.c_[np.arange(m), (np.arange(m) + 1) % m] + n); n += m
    r = triangle.triangulate(dict(vertices=np.vstack(V), segments=np.vstack(E)), 'pq20a40'); P, T = r['vertices'], r['triangles']; m = P[T].mean(1).round().astype(int); T = T[M_[m[:, 0], m[:, 1]] > 127]; X = np.c_[(P[:, 1] - 132) / 220 * size, 0 * P[:, 0] - .010, -(P[:, 0] - 132) / 220 * size]; n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); T = np.where((n[:, 1] > 0)[:, None], T[:, ::-1], T); e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _, ix, q = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True); e = e[ix[q == 1]]; B = X + [0, .012, 0]; N = len(X); return np.vstack([X, B]), np.vstack([T, np.c_[e[:, 0], e[:, 0] + N, e[:, 1] + N], np.c_[e[:, 0], e[:, 1] + N, e[:, 1]]])


# ---------- 右边 ----------
def near_right():
    L = long_of(R1); xf = wall('右一', R1, 2.75, [(.55, 1.45, 1.05, 2.05), (2.3, 3.3, 0, 2.15)], 5); window('右一', xf, .55, 1.05, .9, 1.0, leaves=(10, 0)); room('右一', xf, .55, 1.45, .4, 2.5); room('右一门', xf, 2.3, 3.3, 0, 2.5); S.put('木_门右一', planks(1.0, 2.15, g, .2), lambda V: xf(V + [2.3, .14, 0])); beam('右一', xf, -.05, L, 2.72, .12, .17, -.01); roof('右一', R1, 2.82, 4.4, 2.3, over=.38, seed=7)
    e = R1[0]; S.put('灰泥_右一', solid(k.plate([(0, 0), (4.4, 0), (4.4, 2.85), (2.2, 5.0), (0, 2.85)], (), .2), .9), lambda V: np.c_[e[0] + V[:, 0], e[1] - V[:, 1] + .02, V[:, 2]])          # 朝街里头的那面山墙，镜头看不见，挡光用


def gable_house():          # 树后头那栋，山墙朝着镜头
    x0, y0 = R2[1]; w = 4.6; xf = wall('右二', (A(x0, y0), A(x0 + w, y0)), 4.35, [(.95, 1.85, 2.55, 3.65), (2.9, 3.6, .9, 1.9)], 8, top=[(w / 2, 6.75)]); window('右二', xf, .95, 2.55, .9, 1.1, leaves=(12, 16)); window('右二下', xf, 2.9, .9, .7, 1.0); room('右二', xf, .95, 3.6, .3, 4.0); beam('右二', xf, 0, w, 2.30, .10, .16, -.01); roof('右二', R2, 4.35, w, 2.40, seed=9, ends=.32); wall('右二侧', R2, 4.35, [(4.6, 5.5, 2.7, 3.7), (2.2, 3.1, 0, 2.2)], 10, cell=.4); S.put('屋里_右二侧', face([[[0, .5, 0], [8, .5, 0]], [[0, .5, 4], [8, .5, 4]]], (0, -1, 0), .5), at(*R2[0], 0, turn_of(R2)))


def far():
    for tag, q, z, rise, holes, seed in (('左三', L3, 5.3, 2.5, [(.9, 1.7, .95, 2.1), (2.6, 3.5, 0, 2.25), (4.6, 5.5, .95, 2.1), (.9, 1.7, 3.5, 4.6), (2.7, 3.5, 3.5, 4.6), (4.6, 5.4, 3.5, 4.6), (6.4, 7.2, 3.5, 4.6)], 12), ('左四', L4, 4.6, 2.6, [(1.0, 1.9, 1, 2.2), (3.4, 4.3, 0, 2.2), (6.0, 6.9, 1, 2.2), (2.2, 3.0, 3.1, 4.1), (5.0, 5.8, 3.1, 4.1)], 13), ('右三', R3, 5.0, 2.4, [(1.5, 2.4, 1, 2.2), (5.0, 5.9, 0, 2.2), (2.0, 2.9, 3.2, 4.2), (5.4, 6.3, 3.2, 4.2)], 14)):
        xf = wall(tag, q, z, holes, seed, cell=.45); [window(tag, xf, a, c, b - a, d - c, 2, 3, level=1) for a, b, c, d in holes if c > .01]; S.put('屋里_' + tag, face([[[0, .5, 0], [long_of(q), .5, 0]], [[0, .5, z], [long_of(q), .5, z]]], (0, -1, 0), .5), xf); beam(tag, xf, 0, long_of(q), 2.75, .10, .16, -.01); roof(tag, q, z, 5.0, rise, seed=seed, level=1); n = A(-math.sin(math.radians(turn_of(q))), math.cos(math.radians(turn_of(q))))
        for e, s in ((q[0], -1), (q[1], 1)): u = np.array([[0, 0], [5, 0], [5, z], [2.5, z + rise * .97], [0, z]]); V = np.array([[*(e + n * a + unit(q[1] - q[0]) * s * .012), b] for a, b in u]); F = np.array([[0, 1, 2], [0, 2, 4], [4, 2, 3]]); nn = np.cross(V[1] - V[0], V[2] - V[0]); d = np.r_[(q[1] - q[0]) * s, 0]; S.put('灰泥_' + tag, (V, F if nn @ d > 0 else F[:, ::-1], tone(V, .88)))
        S.put('石_烟囱' + tag, solid(block((-.32, -.26, 0), (.32, .26, 2.2), .02)), lambda V, xf=xf, q=q, z=z, rise=rise: xf(V + [long_of(q) * .7, 2.9, z + rise - 1.2]))
    for i, (x, y, w, z, r, t) in enumerate(((4.4, 36, 7.5, 4.4, 2.6, 6), (12.5, 39, 7, 5.2, 2.8, -8), (-1.0, 33, 6, 5.6, 2.4, 12), (8.8, 52, 9, 6.0, 3.0, 0))):          # 街尽头几栋，只剩大形
        q = (A(x, y), A(x, y) + w * A(math.cos(math.radians(t)), math.sin(math.radians(t)))); xf = at(*q[0], 0, t); S.put('灰泥_远', join([face([[[0, 0, 0], [w, 0, 0]], [[0, 0, z], [w, 0, z]]], (0, -1, 0), .95), face([[[0, 0, 0], [0, 5, 0]], [[0, 0, z], [0, 5, z]]], (-1, 0, 0), .85), face([[[w, 0, 0], [w, 5, 0]], [[w, 0, z], [w, 5, z]]], (1, 0, 0), .85)]), xf); roof(f'远{i}', q, z, 5.0, r, seed=20 + i, level=0)
        for a in np.arange(1.0, w - 1, 1.9): S.put('屋里_远窗', face([[[a, -.01, z - 1.7], [a + .7, -.01, z - 1.7]], [[a, -.01, z - .7], [a + .7, -.01, z - .7]]], (0, -1, 0), .5), xf)


def tower(x=36.4, y=168.0):          # 远处的高塔：四方的，直筒往上收一点，几道腰线，顶上一圈敞口、一个矮的四坡顶
    R = 8.2; q = math.pi / 4; F = []; S.put('塔_身', solid(k.lathe(np.array([(1.12, 0), (1.08, 4), (1.0, 5), (.90, 30), (.95, 30.4), (.95, 31.6), (.885, 32), (.82, 54), (.90, 54.6), (.90, 56), (.79, 56.4), (.78, 66), (.93, 67), (.93, 68.4), (.80, 68.8), (.02, 78), (0, 78.2)]) * [R, 1], 4, q)), at(x, y, 0, 14))
    for z, r, t, w, n in ((12, .965, 4, 1.2, 1), (22, .925, 4, 1.2, 1), (40, .863, 4, 1.2, 1), (47, .84, 4, 1.2, 1), (58, .79, 6.6, 1.5, 3)):
        for i in range(4):
            for j in range(n): e = (j - (n - 1) / 2) * 2.5; d = R * r * math.cos(q) + .05; V, f, C = solid(block((d - .5, e - w / 2, z), (d, e + w / 2, z + t), .02), .4); c, s = math.cos(i * math.pi / 2), math.sin(i * math.pi / 2); F.append((np.c_[V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c, V[:, 2]], f, C))
    S.put('屋里_塔窗', join(F), at(x, y, 0, 14))


# ---------- 地 ----------
def ground():
    sink = lambda p: (np.c_[p[0][:, :2], p[0][:, 2] + dip(p[0][:, 0], p[0][:, 1])], *p[1:])          # 每个角自己往下沉，水边才斜着切过石板
    S.put('路_近', sink(flags(-2.7, 3.6, .5, 9.6, 21, size=(.26, .40), long=(.34, .70), gap=.018, rough=.0035))); S.put('路_远', sink(flags(-.4, 7.6, 9.6, 30.0, 22, size=(.42, .62), long=(.6, 1.1), gap=.024, thick=.08, rough=.004))); S.put('土_地', face(np.stack([[[x_, y_, -.03] for x_ in (-9, 0, 9, 60)] for y_ in (-1, 2, 5, 10, 20, 45, 170)]), (0, 0, 1), .8))
    for j, (a, b, w, l, d) in enumerate(POOLS):          # 两汪水叠着的地方错开一点高，不然互相挡
        t = np.linspace(0, 2 * np.pi, 33)[:-1]; z = -.014 + j * .0006; r = 1.45 + .10 * np.sin(3 * t + a) + .07 * np.sin(5 * t + b); V = np.vstack([[a, b, z], np.c_[a + w * r * np.cos(t), b + l * r * np.sin(t), 0 * t + z]]); i = np.arange(32); S.put('水_积水', (V, np.c_[0 * i, i + 1, (i + 1) % 32 + 1], tone(V)))


# ---------- 树 ----------
def tree(x=2.95, y=7.55, seed=5, tall=5.6):
    r = k.rng(seed); L, tips = [], []
    def limb(p, d, long, w, deep):
        n = max(3, int(long / .28)); P = [np.array(p, float)]; d = unit(np.array(d, float))
        for i in range(n): d = unit(d + r.normal(0, .13, 3) + [0, 0, .05 if deep else .02]); P.append(P[-1] + d * long / n)
        P = np.array(P); s = np.linspace(1, .52 if deep < 3 else .25, n + 1); L.append(loft(P, disc(1.0, (10, 7, 5, 4)[deep]), (1, .1, .1), s * w)); q = 1.0
        if deep >= 2: tips.extend(P[int(n * .35):])
        if deep == 3: return
        for i in range((6, 5, 4)[deep]): u = r.uniform(.35, 1.0); j = u * n; a = P[int(j)] + (P[min(int(j) + 1, n)] - P[int(j)]) * (j % 1); t = r.uniform(0, 2 * np.pi); side = unit(np.cross(d, [math.cos(t), math.sin(t), .3])); limb(a, d * .55 + side * r.uniform(.7, 1.1), long * r.uniform(.42, .66), w * (1 - .48 * u) * .58, deep + 1)
    trunk = k.spline(A((x, y, -.05), (x - .05, y - .02, 1.0), (x - .02, y + .02, 2.1), (x + .06, y + .05, 3.0), (x + .05, y + .08, 3.9), (x + .02, y + .12, 4.8)), 4); u = np.linspace(0, 1, len(trunk)); L.append(loft(trunk, disc(1.0, 11), (1, .1, .1), .165 * (1 - .62 * u) + .05 * np.exp(-u * 14)))
    for z, d, long, w in ((2.45, (-.40, .40, 1.0), 1.5, .066), (2.75, (.80, .10, .75), 1.9, .075), (3.1, (.10, -.70, .95), 1.8, .066), (3.5, (-.50, .25, 1.0), 1.6, .060), (3.9, (.55, -.35, .9), 1.6, .056), (4.3, (-.35, -.35, 1), 1.5, .050), (4.75, (.15, .1, 1), 1.4, .046)): p = np.array([np.interp(z, trunk[:, 2], trunk[:, i]) for i in range(3)]); limb(p, d, long, w, 1)
    S.put('树皮_树', join(L)); B = [loft(A((x + .10 * math.cos(a), y + .10 * math.sin(a), .16), (x + .24 * math.cos(a), y + .24 * math.sin(a), .03), (x + .42 * math.cos(a), y + .42 * math.sin(a), -.05)), disc(1.0, 6), (0, 0, 1), np.array([.085, .06, .02])) for a in np.arange(5) * 1.257 + .4]; S.put('树皮_树', join(B))
    import cam
    T = np.array(tips); c = T[r.integers(len(T), size=9000)] + r.normal(0, .105, (9000, 3)); c = c[r.random(9000) < ss(1120, 1250, cam.view(c)[:, 0])]; n = len(c)          # 左边稀一点，让出远处的塔
    d = unit(r.normal(0, 1, (n, 3)) + [0, 0, -.25]); s = unit(np.cross(d, r.normal(0, 1, (n, 3)))); a = r.uniform(.042, .070, n)[:, None]; N = np.cross(d, s); V = np.stack([c - d * a, c + s * a * .55 + N * a * .16, c + d * a * 1.05, c - s * a * .55 + N * a * .16], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 4; F = np.vstack([i + [0, 1, 2], i + [0, 2, 3]]); S.put('叶_树', (V, F, tone(V, np.repeat(1 + r.normal(0, .16, n), 4))))


# ---------- 木车、桶、罐子 ----------
def cart(x=1.72, y=4.62, turn=-52):
    """两轮的手推车，车把搁在地上，装着几袋东西，盖着一块布。原点在轮子落地处正中，车把朝 -Y。"""
    r = .43; W, I = [], []
    for s in (-1, 1):
        ring = lambda a, b, d: solid(k.M().add(*_ring(a, b, d))); X = lambda V, s=s: np.c_[s * .47 + V[:, 2], V[:, 0], r + V[:, 1]]
        for part, L in ((ring(r - .075, r - .012, .058), W), (ring(r - .014, r + .002, .050), I), (solid(k.lathe([(.055, -.085), (.075, -.05), (.075, .05), (.055, .085)], 12)), W)): V, F, C = part; V = X(V); L.append((V, h.right(V, F), C))
        for i in range(10): a = i * math.pi / 5 + .2; W.append(bar((s * .47, .06 * math.cos(a), r + .06 * math.sin(a)), (s * .47, (r - .06) * math.cos(a), r + (r - .06) * math.sin(a)), .036, .030, (1, 0, 0), .006))
    W.append(bar((-.52, 0, r), (.52, 0, r), .055, .055)); t = math.radians(9); tip = lambda V: np.c_[V[:, 0], (V[:, 1]) * math.cos(t) + (V[:, 2] - r) * math.sin(t), r + (V[:, 2] - r) * math.cos(t) + V[:, 1] * math.sin(t)]          # 车身往车把那头低下去
    B = [bar((sx * .36, -1.62, r + .06), (sx * .36, .82, r + .06), .055, .075) for sx in (-1, 1)] + [bar((-.40, y_, r + .06), (.40, y_, r + .06), .05, .06) for y_ in (-.72, .0, .74)] + [bar((-.40 + (i + .5) * .10, -.78, r + .112), (-.40 + (i + .5) * .10, .80, r + .112), .092, .024, (0, 0, 1), .005, 1 + g.normal(0, .1)) for i in range(8)]
    B += [bar((sx * .40, y_, r + .08), (sx * (.40 + .06), y_, r + .47), .04, .04, (0, 1, 0)) for sx in (-1, 1) for y_ in (-.72, .02, .76)] + [bar((sx * (.41 + .06 * z), -.80, r + .10 + .37 * z), (sx * (.41 + .06 * z), .82, r + .10 + .37 * z), .022, .075, (0, 0, 1), .006) for sx in (-1, 1) for z in (.35, .92)] + [bar((-.40, .80, r + .10 + .37 * z), (.40, .80, r + .10 + .37 * z), .022, .09, (0, 0, 1), .006) for z in (.3, .85)]
    B += [bar((sx * .30, -.62, r + .02), (sx * .30, -.66, .10), .045, .045, (1, 0, 0)) for sx in (-1, 1)]
    xf = at(x, y, 0, turn); S.put('木_车轮', join(W), xf); S.put('铁_车箍', join(I), xf); S.put('木_车身', join(B), lambda V: xf(tip(V)))
    for i, (a, b, c, s) in enumerate(((-.17, -.42, .0, 1.0), (.19, -.30, .3, .95), (-.17, .20, 1.4, 1.02), (.18, .44, .8, .98), (.0, .30, 2.1, .9))): V, F, C = sack(i); S.put('麻_袋', (V, F, C), lambda V, a=a, b=b, c=c, s=s, i=i: xf(tip(V @ np.array([[math.cos(c), math.sin(c), 0], [-math.sin(c), math.cos(c), 0], [0, 0, 1]]) * s + [a, b, r + .125 + (.24 if i == 4 else 0)])))
    # 盖着的布：搭在后半车，一边垂下来
    n, m = 57, 30; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m)); S_ = np.abs(u) * .98; over = np.clip(S_ - .50, 0, None); hump = lambda x, y_: .21 * np.exp(-(((x + .17) / .22) ** 2 + ((y_ + .42) / .30) ** 2)) + .20 * np.exp(-(((x - .19) / .22) ** 2 + ((y_ + .30) / .30) ** 2)); Y = -.86 + v * .90; x_ = np.sign(u) * np.minimum(S_, .50); ply = np.sin(Y * 17 + 2.2 * np.sin(Y * 5) + np.sign(u)); z_ = r + .24 + hump(x_, Y) + .20 * ss(.30, .50, S_) + .012 * np.sin(x_ * 22 + 5 * Y) * ss(.5, .3, S_); X_ = x_ + np.sign(u) * (.03 + .05 * ss(0, .35, over) * (1 + ply) * .6) * ss(0, .05, over); Z = z_ - .96 * over - .06 * over * ply; P_ = np.stack([X_, Y + .02 * ply * ss(0, .3, over), Z], -1); S.put('布_车盖', join([face(P_, (0, 0, 1), 1.0), face(P_ - [0, 0, .008], (0, 0, -1), .9)]), lambda V: xf(tip(V)))


def _ring(a, b, d, n=36):
    t = np.arange(n) * 2 * np.pi / n; q = lambda r, z: np.c_[r * np.cos(t), r * np.sin(t), 0 * t + z]; V = np.vstack([q(a, -d / 2), q(b, -d / 2), q(b, d / 2), q(a, d / 2)]); i = np.arange(n); j = (i + 1) % n; return V, np.vstack([np.c_[i + s * n, j + s * n, j + (s + 1) % 4 * n, i + (s + 1) % 4 * n] for s in range(4)])
def sack(seed):
    r = k.rng(40 + seed); u = np.linspace(0, np.pi, 13); a = np.linspace(0, 2 * np.pi, 21); U_, B = np.meshgrid(u, a, indexing='ij'); s = np.sin(U_) ** .55; c = np.sign(np.cos(U_)) * np.abs(np.cos(U_)) ** .8; X = np.stack([.17 * s * np.cos(B), .25 * s * np.sin(B), .125 * c], -1); X += .022 * np.stack([fbm(X * 9 + seed * 7 + i, seed + i, 3) for i in range(3)], -1); X[:, -1] = X[:, 0]; X[..., 2] = np.maximum(X[..., 2], -.10) + .11; V, F, C = solid(k.grid(X)); return V, h.right(V, F), C


def things():
    a = np.linspace(0, 1, 9); prof = np.c_[.235 + .055 * np.sin(a * np.pi), a * .82]; S.put('木_桶', solid(k.lathe(prof, 20, 0, True), .95), at(-2.02, 4.42)); [S.put('铁_桶箍', solid(k.lathe([(.235 + .055 * math.sin(z / .82 * math.pi) + .004, z - .022), (.235 + .055 * math.sin(z / .82 * math.pi) + .012, z), (.235 + .055 * math.sin(z / .82 * math.pi) + .004, z + .022)], 20, 0, False)), at(-2.02, 4.42)) for z in (.10, .27, .55, .72)]
    S.put('水_桶里', face([[[-.2, -.2, 0], [.2, -.2, 0]], [[-.2, .2, 0], [.2, .2, 0]]], (0, 0, 1)), at(-2.02, 4.42, .823)); xf = at(*L2[0], 0, turn_of(L2)); pot = lambda s: solid(k.lathe(np.array([(.62, 0), (.70, .02), (.96, .42), (1.0, .66), (.84, .88), (.80, .93), (.90, 1.0), (.80, 1.0), (.74, .90)]) * [.15 * s, .30 * s], 16)); [S.put('陶_罐', pot(s), lambda V, x=x, y=y: xf(V + [x, y, 0])) for x, y, s in ((.28, -.32, 1.25), (.62, -.26, .85))]
    B = [bar((2.70, -.36, .42), (4.02, -.36, .42), .30, .045)] + [bar((x, -.36 + d, .40), (x, -.36 + d * 1.25, .0), .05, .045, (1, 0, 0)) for x in (2.86, 3.86) for d in (-.10, .10)] + [bar((2.86, -.36, .14), (3.86, -.36, .14), .035, .045)]; S.put('木_凳', join(B), xf)


def build():
    near_left(); xf = house(); near_right(); gable_house(); far(); tower(); ground(); tree(); cart(); things()
    for n, p in person.parts().items(): S.put(n, p, lambda V: xf(V @ np.array([[math.cos(-.52), math.sin(-.52), 0], [-math.sin(-.52), math.cos(-.52), 0], [0, 0, 1]]) + [1.56, -.24, .28]))          # 站在上头那级台阶上，身子朝街口偏一点
    return S.parts()


def lengthwise(V, i, c):
    """每一块东西自己的长轴（线条顺着它走），和每个点顺着长轴、横过去各几米。返回 (点的长轴, 点的两个数)。"""
    n = np.maximum(np.bincount(i, minlength=c), 1)[:, None]; m = np.stack([np.bincount(i, V[:, a], c) for a in range(3)], 1) / n; q = V - m[i]; K = np.stack([np.stack([np.bincount(i, q[:, a] * q[:, b], c) for b in range(3)], 1) for a in range(3)], 1) + np.eye(3) * 1e-9; _, E = np.linalg.eigh(K); one, two = E[:, :, 2], E[:, :, 1]; one = one * np.where(one[:, 2:] + .3 * one[:, :1] < 0, -1, 1); return one[i].astype(np.float32), np.stack([(q * one[i]).sum(1), (q * two[i]).sum(1)], 1).astype(np.float32)


def store(P, out=WORK, **more):
    """存成 街.npz；more：另外几样小数（比如灯挪到哪儿），各存一个 json。"""
    import json
    from light import pieces
    os.makedirs(out, exist_ok=True); D = {}; base = 0
    for n, (V, F, C) in P.items(): c, i = pieces(V, F); D[n + '|T'], D[n + '|U'] = lengthwise(V, i, c); D[n + '|V'] = V.astype(np.float32); D[n + '|F'] = F.astype(np.int32); D[n + '|C'] = C.astype(np.float32); D[n + '|I'] = (i + base).astype(np.int32); base += c
    for n, v in dict(瓦顶=ROOFS, **more).items(): json.dump(v, open(f'{out}/{n}.json', 'w'), ensure_ascii=False)
    np.savez(f'{out}/街.npz', **D); print(len(P), '样', sum(len(p[1]) for p in P.values()), '面', base, '块'); [print(f'{n} {len(p[1])}', end='  ') for n, p in sorted(P.items(), key=lambda q: -len(q[1][1]))[:14]]


if __name__ == '__main__': store(build(), sys.argv[1] if len(sys.argv) > 1 else WORK)
