"""房子：一圈高柱拱窗、窗后的过道和玻璃墙、花板、穹顶、最前面那道大拱、地面。台地和阶梯在 terrace.py。
这间温室是一只放大了的灯罩：骨是白铁和白石，皮是磨砂琉璃；每面窗正中那根细柱是一支蜡烛，两道窗花往上一合，正好围出它的烛焰。
一面墙的局部坐标 (u, y, z)：u 从左到右，原点在正中；y 朝外（厅里看到的一面朝 -y）；z 向上。"""
import math, numpy as np
import plan as p, kit as k, carve
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, sweep, tube, lathe, box, rect, circle, flame, plate, rim, resample
from matplotlib.path import Path
HW, ZS = 2.85, 10.9                            # 拱洞半宽、起拱高
RA = 2 * HW                                    # 拱的半径：两个圆心各在对面的拱脚上
ZA = ZS + math.sqrt(2 * RA * HW - HW * HW)     # 拱尖 15.8
ZT, ZR, ZP = p.ZT, p.ZR, p.ZP


# ---------- 拱和窗花 ----------
def arc(u0, r, q, z0, z1, n=24, zb=None):
    """从 (u0, zb) 起往 q 那边弯的一道圆弧（起头是竖直的），取 z0 到 z1 之间那一段。返回 (n,2)。"""
    zb = z0 if zb is None else zb; t = np.linspace(math.asin(min(1, (z0 - zb) / r)), math.asin(min(1, (z1 - zb) / r)), n); return np.c_[u0 + q * (r - r * np.cos(t)), zb + r * np.sin(t)]
def lancet(c, a, z0, zs, r=RA, n=20):
    """一个尖拱洞的轮廓，从右脚起逆时针到左脚：c 中线，a 半宽。"""
    h = math.sqrt(2 * r * a - a * a); R = arc(c + a, r, -1, zs, zs + h, n); L = arc(c - a, r, 1, zs, zs + h, n); return np.vstack([[[c + a, z0]], R, L[:-1][::-1], [[c - a, z0]]])
def rolls(L):
    """拱边一层层往里收的圆线脚：L 是 [(离洞口多远, 离墙心多厚, 圆棱半径)]，从里到外；前后对称。返回给 sweep 用的截面。"""
    f = np.vstack([[(n + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in np.linspace(212, 58, 7)] for n, y, r in L]); return np.vstack([f, f[::-1] * [1, -1]])[::-1]
def follow(P, sec, y=0.0): P = np.asarray(P, float); return sweep(np.c_[P[:, 0], np.full(len(P), y), P[:, 1]], sec, up=(0, -1, 0))
def bar(P, r, y=0.0, n=6): return follow(P, circle(r, n), y)


def lace(region, su, sz, hole, m=.10, avoid=()):
    """一片区域里错开排的小洞，像灯罩上的镂花：region 是外轮廓，avoid 是不能碰的轮廓，hole(c) 给出一个洞。洞离边至少 m。"""
    R = Path(np.asarray(region)); V = [Path(np.asarray(a)) for a in avoid]; lo, hi = np.min(region, 0), np.max(region, 0); out = []
    for j in range(int((hi[1] - lo[1]) / sz) + 2):
        for i in range(-60, 61):
            c = A((i + .5 * (j % 2)) * su, lo[1] + (j + .3) * sz)
            if not lo[0] < c[0] < hi[0]: continue
            h = hole(c); g = c + (h - h.mean(0)) * 1.0; d = h - h.mean(0); g = h + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * m
            if R.contains_points(g).all() and not any(v.contains_points(g).any() or (np.abs(v.vertices[:, None] - g[None]).max(-1) < .02).any() for v in V): out.append(h)
    return out


def arcade():
    """一面高窗：拱边三层圆线脚一路落到地，正中一支蜡烛一样的细柱，窗花，拱肩上的镂花板，檐下一道窄花边。"""
    st, ir = M(), M(); out = lancet(0, HW, ZT, ZS, n=30)
    st.put(follow(out, rolls([(.07, 0, .075), (.21, .17, .085), (.38, .34, .10), (.56, .46, .09)])))
    # 起拱处的小柱头、窗脚的座
    for q in (-1, 1):
        for n, y, r in ((.21, .17, .085), (.38, .34, .10)): st.put(carve.cup(r, .46), k.move((q * (HW + n), -y, ZS - .30))); st.put(carve.foot(r, .58, 12), k.move((q * (HW + n), -y, ZT))); st.put(carve.collar(r, .24), k.move((q * (HW + n), -y, 7.0)))
    # 窗棂：正中一支蜡烛（座、身、口沿的托盘），上头分成两股弯进拱里；两边再各分一次，细一号
    ir.put(tube([(0, 0, ZT), (0, 0, ZS)], .115, 10)); ir.put(lathe([(.26, 0), (.26, .30), (.18, .38), (.20, .50), (.125, .62)], 8, math.pi / 8), k.move((0, 0, ZT))); ir.put(lathe([(.12, -.42), (.20, -.30), (.17, -.22), (.27, -.05), (.27, .02), (.13, .10)], 10), k.move((0, 0, ZS)))
    h1, h2 = math.sqrt(RA * HW - HW ** 2 / 4), math.sqrt(RA * HW / 2 - HW ** 2 / 16)
    for q in (-1, 1):
        ir.put(bar(arc(0, RA, q, ZS, ZS + h1), .10, 0, 8)); u = q * HW / 2; ir.put(tube([(u, .02, ZT), (u, .02, ZS)], .060, 8))
        for s in (-1, 1): ir.put(bar(arc(u, RA, s, ZS, ZS + h2), .055, .02))
        ir.put(bar(arc(0, RA, q, ZS, ZS + h2), .05, .02)); ir.put(bar(arc(q * HW, RA, -q, ZS, ZS + h2), .05, .02))
        for z in (5.9, 8.4): ir.put(tube([(0, .02, z), (q * HW, .02, z)], .035, 6))
    # 窗花板：大拱里、两个尖拱之上那一片；正中留一朵烛焰，正好坐在中间那支蜡烛上
    e = lambda q: np.vstack([arc(0, RA, q, ZS + 1.1, ZS + h1, 16, ZS), arc(q * HW, RA, -q, ZS + h1, ZA, 12, ZS)[1:]]); kite = np.vstack([e(1), e(-1)[::-1][1:]]); fire = flame(1.34, 2.55, 20, (0, 12.55))
    ir.put(plate(kite, [fire] + [flame(.17, .34, 8, (q * x, z)) for q in (-1, 1) for x, z in ((.93, 14.12), (.56, 14.72))], .10)); ir.put(rim(resample(fire, .12), .048, -.06, 6)); ir.put(rim(resample(flame(.66, 1.45, 14, (0, 12.80)), .1), .030, 0, 6)); ir.put(tube([(0, 0, ZS + .1), (0, 0, 12.85)], .035, 6))
    for q in (-1, 1):                                                                                                       # 两个尖拱里的小三角，各开一朵小焰
        c = q * HW / 2; e = lambda s: np.vstack([arc(c, RA, s, ZS + .9, ZS + h2, 10, ZS), arc(c + s * HW / 2, RA, -s, ZS + h2, ZS + h1 - .01, 10, ZS)[1:]]); E = np.vstack([e(1), e(-1)[::-1][1:]]); f = flame(.66, 1.30, 14, (c, ZS + 1.95)); ir.put(plate(E, [f], .07), k.move((0, .02, 0))); ir.put(rim(resample(f, .1), .028, -.02, 6)); ir.put(tube([(c, .02, ZS), (c, .02, ZS + 1.0)], .058, 8))
    # 拱肩：灯罩的镂花板
    W = p.BAYW / 2 - .30; zt = ZR - .22; ring = lancet(0, HW + .60, ZS + .4, ZS, RA + .60, 26); region = np.vstack([[[W, zt], [-W, zt]], [q for q in ring[::-1] if abs(q[0]) <= W and q[1] < zt - .02]])
    region = np.vstack([[[-W, zt]], [[-W, ZS + .5]], [q for q in ring[::-1] if abs(q[0]) < W and q[1] > ZS + .5 and q[1] < zt - .03], [[W, ZS + .5]], [[W, zt]]])
    holes = lace(region, .46, .30, lambda c: flame(.27, .50, 9, c - [0, .25]), .045); st.put(plate(region, holes, .16), k.move((0, -.14, 0)))
    # 檐下的窄花边：一条横杠隔开
    st.put(tube([(-W, -.24, 16.02), (W, -.24, 16.02)], .06, 8)); return st, ir


def pier():
    """圆厅的一根柱：八角座、芯子、朝厅里的一束圆棱（中间那根最粗，一路上去接穹顶的骨），半腰一道箍，顶上柱头。原点在柱心，-y 朝厅里。"""
    m = M(); m.put(lathe([(.62, 0), (.62, ZR - ZT)], 8, math.pi / 8), k.move((0, .10, ZT)))
    m.put(lathe([(1.02, 0), (1.02, .42), (.95, .50), (.90, .52), (.90, .95), (.97, 1.02), (.97, 1.10), (.84, 1.22), (.86, 1.32), (.70, 1.46)], 8, math.pi / 8), k.move((0, 0, ZT)))
    for a, d, r in ((0, .66, .20), (32, .63, .105), (-32, .63, .105), (58, .66, .13), (-58, .66, .13), (84, .70, .09), (-84, .70, .09), (17, .67, .06), (-17, .67, .06)):
        x, y = d * math.sin(math.radians(a)), -d * math.cos(math.radians(a)); m.put(tube([(x, y, ZT + 1.3), (x, y, ZR - 1.5)], r, 10))
        for z in (ZS - .15, 7.0): m.put(lathe([(r, -.13), (r * 1.6, -.08), (r * 1.35, -.02), (r * 1.7, .06), (r * 1.7, .10), (r, .15)], 10), k.move((x, y, z)))
    m.put(carve.capital(.87, 1.42, 14, top=.90), k.move((0, 0, ZR - 1.62))); m.put(lathe([(1.0, 0), (1.10, .05), (1.10, .30), (1.02, .36), (1.12, .46), (1.12, .70), (.8, .72)], 8, math.pi / 8), k.move((0, 0, ZR - .20))); return m


def band(n=6):
    """柱头上那道大圆线脚和上面的花板：一格一格的圆，圆里一朵四瓣焰。"""
    m, f = M(), M(); W = p.BAYW / 2 + .02
    m.put(sweep(A([-W, -.42, ZR + .02], [W, -.42, ZR + .02]), circle(.24, 14))); m.put(sweep(A([-W, -.30, ZR - .30], [W, -.30, ZR - .30]), rect(.30, .16, .04, 2))); m.put(sweep(A([-W, -.34, ZR + .36], [W, -.34, ZR + .36]), rect(.30, .14, .05, 2)))
    m.put(sweep(A([-W, -.26, ZP], [W, -.26, ZP]), rect(.44, .20, .06, 2))); m.put(sweep(A([-W, -.40, ZP - .14], [W, -.40, ZP - .14]), circle(.055, 8)))
    z0, z1 = ZR + .43, ZP - .10; w = 2 * (W - .30) / n; zc = (z0 + z1) / 2; H = []; r = min(w, z1 - z0) / 2 - .075
    for i in range(n):
        u = -W + .30 + (i + .5) * w; f.put(rim(np.c_[u + r * np.cos(np.arange(20) * math.pi / 10), zc + r * np.sin(np.arange(20) * math.pi / 10)], .045, -.31, 6))
        for j in range(4): a = math.pi / 2 * j; c, s = math.cos(a), math.sin(a); g = flame(r * .74, r * .88, 9, (0, r * .10)); H.append(np.c_[u + g[:, 0] * c - g[:, 1] * s, zc + g[:, 0] * s + g[:, 1] * c])
        for q in (-1, 1):
            for s in (-1, 1): H.append(np.c_[u + q * (w / 2 - .10) + .055 * np.cos(np.arange(7) * math.tau / 7), zc + s * (r - .0) + .055 * np.sin(np.arange(7) * math.tau / 7)])
        m.put(box((u - w / 2 - .035, -.36, z0 - .04), (u - w / 2 + .035, -.20, z1 + .04), .012))
    f.put(plate(A([-W, z0 - .05], [W, z0 - .05], [W, z1 + .05], [-W, z1 + .05]), H, .09), k.move((0, -.25, 0))); return m, f


# ---------- 过道和外面的玻璃墙 ----------
ZG = 16.9                                      # 玻璃墙顶


def outer(W=None):
    """过道外侧的一面玻璃墙和过道顶：细铁骨，尖拱头，局部坐标和柱廊的一面同一套（宽按外圈放大）。返回 (铁骨, 玻璃)。"""
    W = W or p.RG * math.sin(p.STEP / 2); y = p.AISLE; fe, gl = M(), M(); n = 6; w = 2 * W / n; zs = 13.2
    for i in range(n + 1): u = -W + i * w; fe.put(tube([(u, y, ZT), (u, y, zs if 0 < i < n else ZG)], .10 if i in (0, n) else .055, 6))
    for i in range(n):
        u = -W + (i + .5) * w; a = w / 2; h = math.sqrt(2 * w * a - a * a)
        for q in (-1, 1): fe.put(bar(arc(u + q * a, w, -q, zs, zs + h, 10), .05, y))
        fe.put(tube([(u, y, zs + h), (u, y, ZG)], .045, 6)); fe.put(tube([(u, y, ZT), (u, y, 12.5)], .026, 5))                 # 中间的细棂到最上头那道横棂为止，不悬空
    for z in (ZT + .1, 5.6, 7.9, 10.2, 12.5, 15.3, ZG): fe.put(tube([(-W, y, z), (W, y, z)], .13 if z in (ZT + .1, ZG) else .036, 6))
    for z0, z1 in ((ZT, 5.6), (5.6, 7.9), (7.9, 10.2), (10.2, 12.5), (12.5, 15.3), (15.3, ZG)):
        for i in range(n): u = -W + i * w; gl.add(A([u, y, z0], [u + w, y, z0], [u + w, y, z1], [u, y, z1]), [[0, 1, 2, 3]], .55 + .45 * ((i * 7 + int(z0 * 13)) % 5) / 4)
    st = M(); st.put(k.box((-W, y - .12, -.6), (W, y + .28, ZT + .06), .04, 1)); st.put(k.box((-W, y - .02, ZT - .22), (W, y + .40, ZT + .02), .05, 1)); st.put(k.box((-W, y - .02, -.6), (W, y + .46, .55), .05, 1))
    for i in range(n + 1):                                                                                                   # 墙脚外侧：每根铁骨底下一道扶壁，头上斜着收进墙里
        u = float(np.clip(-W + i * w, -W + .14, W - .14)); st.put(sweep(A([u - .13, y + .25, 0], [u + .13, y + .25, 0]), [(.25 - a, z) for a, z in ((.10, -.6), (.10, 2.98), (.27, 2.98), (.41, 2.52), (.41, -.6))]))
    for i in range(n):                                                                                                       # 扶壁之间刻一圈框、一朵长焰
        c = A([-W + (i + .5) * w, 0]); [st.put(rim(resample(L, .10) + c, r, y + .285, 6)) for L, r in ((A([-.36, .74], [.36, .74], [.36, 3.02], [-.36, 3.02]), .022), (flame(.29, 1.80, 18, (0, .92)), .026), (flame(.12, .80, 12, (0, 1.12)), .016))]
    # 过道顶：从柱廊顶斜着搭到玻璃墙头，也是玻璃的
    B = p.BAYW / 2
    for i in range(n + 1): t = 2 * i / n - 1; fe.put(tube([(t * B, .25, ZR + .1), (t * W, y, ZG)], .05, 6))
    for s in (0, .5): fe.put(tube([(-B - (W - B) * s, .25 + (y - .25) * s, ZR + .1 + (ZG - ZR - .1) * s), (B + (W - B) * s, .25 + (y - .25) * s, ZR + .1 + (ZG - ZR - .1) * s)], .045, 6))
    gl.add(A([-B, .25, ZR + .1], [B, .25, ZR + .1], [W, y, ZG], [-W, y, ZG]), [[0, 1, 2, 3]], .8); return fe, gl, st


def corner(a, b, c):
    """两面玻璃墙在外角上岔开的那道缝：补一条窄玻璃、墙脚和一片三角的顶。a、b 是缝两边的地上点，c 是里头的柱心；世界坐标。"""
    fe, gl, st = M(), M(), M(); a, b, c = (np.asarray(q, float) for q in (a, b, c)); Z = (ZT, 5.6, 7.9, 10.2, 12.5, 15.3, ZG); d = unit(b - a) * .12; g = lambda z: A([*(a - d), z], [*(b + d), z])
    for z in Z[1:]: fe.put(tube(g(z), .036 if z < ZG else .13, 6))
    for z0, z1 in zip(Z[:-1], Z[1:]): gl.add(A([*a, z0], [*b, z0], [*b, z1], [*a, z1]), [[0, 1, 2, 3]], .7)
    for z, w, h in ((1.4, .40, 4.1), (3.3, .52, .24), (-.02, .62, 1.14)): st.put(sweep(g(z), rect(w, h, .04, 1), up=(0, 0, 1)))
    gl.add(A([*a, ZG], [*b, ZG], [*c, ZR + .1]), np.array([[0, 1, 2]]), .8); fe.put(tube(A([*(a + b) / 2, ZG], [*c, ZR + .1]), .05, 6)); return fe, gl, st


def gable():
    """过道最前头封口的一面玻璃：局部 +x 沿着过道往外走，从大柱一直到玻璃墙角。"""
    fe, gl = M(), M(); W = p.AISLE; n = 4; w = W / n
    for i in range(1, n + 1): fe.put(tube([(i * w, 0, ZT), (i * w, 0, ZG)], .055 if i < n else .11, 6))
    for z in (ZT + .1, 5.6, 7.9, 10.2, 12.5, 15.3, ZG): fe.put(tube([(0, 0, z), (W, 0, z)], .12 if z in (ZT + .1, ZG) else .036, 6))
    for i in range(n):                                                                                                       # 和外圈的玻璃墙一样，每一格上头收成尖拱
        u = (i + .5) * w; a = w / 2; h = math.sqrt(2 * w * a - a * a); [fe.put(bar(arc(u + q * a, w, -q, 13.2, 13.2 + h, 10), .05)) for q in (-1, 1)]; fe.put(tube([(u, 0, 13.2 + h), (u, 0, ZG)], .045, 6)); fe.put(tube([(u, 0, ZT), (u, 0, 12.5)], .026, 5))
    for z0, z1 in ((ZT, 5.6), (5.6, 7.9), (7.9, 10.2), (10.2, 12.5), (12.5, 15.3), (15.3, ZG)):
        for i in range(n): gl.add(A([i * w, 0, z0], [(i + 1) * w, 0, z0], [(i + 1) * w, 0, z1], [i * w, 0, z1]), [[0, 1, 2, 3]], .55 + .1 * (i + int(z0)) % 4)
    return fe, gl


def rib():
    """过道里横着的一道拱：从柱子背后搭到玻璃墙的骨上。原点在柱心，+y 朝外。"""
    m = M(); L = p.RG - p.R; a = L / 2; P = lancet(a, a - .1, ZT, 11.6, L, 16); m.put(sweep(np.c_[0 * P[:, 0], P[:, 0], P[:, 1]], rect(.22, .26, .05, 1), up=(1, 0, 0))); m.put(tube([(0, .2, ZR - .1), (0, L, ZG)], .11, 8)); m.put(tube([(0, a, 11.6 + math.sqrt(2 * L * (a - .1) - (a - .1) ** 2)), (0, a, ZR)], .06, 6)); m.put(lathe([(.42, 0), (.42, .5), (.28, .7), (.2, .8), (.2, ZG - ZT)], 8, math.pi / 8), k.move((0, L, ZT))); return m


# ---------- 穹顶 ----------
RO, RIBH = 1.7, .78                            # 顶上圆口的半径；骨的两根弦隔多高


def profile(n=200):
    """穹顶的母线，从起脚到圆口，等弧长：(n,2) 的 (半径, 高)，和朝外的法线。"""
    r = np.r_[p.R * (1 - np.linspace(0, 1, 500) ** 2.4 * .30), np.linspace(p.R * .70, RO, 500)[1:]]; P = np.c_[r, p.dome(r)]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, s[-1], n); P = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]; T = unit(np.gradient(P, axis=0)); return P, np.c_[T[:, 1], -T[:, 0]], s[-1]


def dome_rib():
    """一根穹顶骨：里外两根弦，中间一根根短柱撑着，横棂正好搁在柱上（跟腰上那圈花格梁一个做法）。局部坐标：原点在圆心的地面，骨朝 +y。"""
    m = M(); P, Nn, L = profile(90); B = np.r_[0, 0]; to = lambda q: np.c_[0 * q[:, 0], q[:, 0], q[:, 1]]; I, O = P, P + Nn * RIBH
    m.put(sweep(to(I), rect(.34, .20, .06, 2), up=(0, 0, 1))); m.put(sweep(to(I - Nn * .13), circle(.085, 8), up=(0, 0, 1))); m.put(sweep(to(O), rect(.26, .16, .04, 1), up=(0, 0, 1)))
    s = np.linspace(0, 1, 90); n = ROWS * 2; f = lambda t, X: A(np.interp(t, s, X[:, 0]), np.interp(t, s, X[:, 1]))
    for i in range(1, n): c, e = f(i / n, P), unit(f(i / n, Nn)); m.put(tube(to(np.stack([c + e * .08, c + e * (RIBH - .06)])), .046 if i % 2 == 0 else .032, 6, up=(1, 0, 0)))
    return m


ROWS = 13                                      # 玻璃分几圈
# 穹顶上碎掉的几处：(角度，从正后方往右量；第几圈；多大（米）)。左前方最大的那处正对着太阳，漏下来的光正好落在当中那棵树上
HOLES = [(-31, 5.2, 3.1), (43, 3.6, 2.7), (9, 9.3, 2.0), (-145, 4.0, 5.2), (-174, 6.6, 2.2), (-108, 5.4, 2.3), (118, 6.4, 1.8), (-72, 8.6, 1.6)]
COLS = lambda Q: [9 if Q[j * 4, 0] > 8.6 else 3 for j in range(ROWS)]


def skin():
    """玻璃所在的那层壳：给角度和第几圈（可以是小数），返回世界坐标里相对圆心的点。"""
    P, Nn, L = profile(ROWS * 4 + 1); Q = P + Nn * RIBH * .55; S = np.arange(len(Q)) / 4; return Q, L, lambda a, s: np.stack(np.broadcast_arrays(np.interp(s, S, Q[:, 0]) * np.sin(a), np.interp(s, S, Q[:, 0]) * np.cos(a), np.interp(s, S, Q[:, 1])), -1)


def dome_bay():
    """两根骨之间的铁棂：竖着的细棂，一圈圈横棂。局部坐标同上，片子朝 +y。"""
    fe = M(); Q, L, pt = skin(); h = p.STEP / 2; cols = COLS(Q); J = [j for j in range(ROWS) if cols[j] == 9]; i1 = J[-1] + 1
    for i in range(1, 9): a = -h + 2 * h * i / 9; top = ROWS if i % 3 == 0 else i1; fe.put(sweep(pt(a, np.linspace(0, top, top * 4 + 1)), rect(.050, .10), up=(0, 0, 1)))
    for j in range(ROWS + 1): fe.put(tube(pt(np.linspace(-h, h, 9), j), .055 if j % 3 == 0 else .036, 6))
    return fe


def shatter(g, big):
    """一块碎玻璃，返回单位方格里的 (点, 三角)。big 碎得多厉害（0 到 1）：轻的当中一个不规则的洞；重的只剩几片尖的插在铁棂上，尖头朝着当中。"""
    if big < .42:
        n = int(g.integers(6, 10)); a = np.sort((np.arange(n) + g.uniform(-.38, .38, n)) * math.tau / n); c = .5 + g.uniform(-.2, .2, 2); r = g.uniform(.12, .26) * g.uniform(.45, 1.5, n); H = np.clip(c + r[:, None] * np.c_[np.cos(a), np.sin(a)], .03, .97); O = resample(A([0, 0], [1, 0], [1, 1], [0, 1]), .25); return k.tri2d(O, [H[np.r_[True, np.linalg.norm(np.diff(H, axis=0), axis=1) > .02]]])
    side = lambda u: (lambda q, t: A([t, 0], [1, t], [1 - t, 1], [0, 1 - t])[q])(int(u % 4), u % 1); n = int(g.integers(5, 9)); e = np.sort((np.arange(n) + g.uniform(-.36, .36, n)) * 4 / n); c = .5 + g.uniform(-.16, .16, 2); V, T = [], []
    for u0, u1 in zip(e, np.r_[e[1:], e[0] + 4]):
        if g.random() < .30 * big: continue
        u1 = u0 + (u1 - u0) * g.uniform(.72, 1.0); L = [side(u0), *[side(q) for q in range(math.ceil(u0 + 1e-6), math.ceil(u1 - 1e-6))], side(u1)]; m = side(g.uniform(u0 + .2 * (u1 - u0), u1 - .2 * (u1 - u0))); tip = m + (c - m) * float(np.clip(g.normal(.95 - .45 * big, .20), .18, .96)); b = len(V); V += [tip, *L]; T += [[b, b + 1 + q, b + 2 + q] for q in range(len(L) - 1)]
    return (np.array(V), np.array(T)) if T else (A([0, 0], [.2, 0], [0, .3]), np.array([[0, 1, 2]]))


def dome_glass(seed=5):
    """穹顶的磨砂琉璃，整圈一块网格：大多数完整，七处碎了，碎的地方当中是空的，往外一圈是插着的残片。每块的磨砂厚薄不一样，边上厚、当中薄。返回 (玻璃, 断掉的细棂)。"""
    g = rng(seed); gl, fe = M(), M(); Q, L, pt = skin(); h = p.STEP / 2; cols = COLS(Q)
    for b in range(p.N):
        for j in range(ROWS):
            for i in range(cols[j]):
                a0 = b * p.STEP - h + 2 * h * i / cols[j]; a1 = a0 + 2 * h / cols[j]; ac, sc = (a0 + a1) / 2, j + .5; r = np.interp(sc * 4, np.arange(len(Q)), Q[:, 0]); f = max(math.exp(-((((ac - math.radians(q[0]) + math.pi) % math.tau - math.pi) * r) ** 2 + ((sc - q[1]) * L / ROWS) ** 2) / q[2] ** 2) for q in HOLES); x = g.random(); c = float(np.clip(g.normal(.56, .17), .22, .95))
                if f > .46 + .26 * (x - .5) or x < .010: continue
                if f > .13 + .16 * (x - .5) or x < .030: V, T = shatter(g, float(np.clip(f * 1.5, .1, 1))); gl.add(pt(a0 + (a1 - a0) * V[:, 0], j + V[:, 1]), T, .92); continue
                u, v = np.linspace(0, 1, 5 if cols[j] == 3 else 4), np.linspace(0, 1, 4); U, W = np.meshgrid(u, v); e = np.minimum(np.minimum(U, 1 - U), np.minimum(W, 1 - W)); gl.put(k.grid(pt(a0 + (a1 - a0) * U, j + W), np.where(e < .01, min(1, c + .22), c).ravel()))
    for a, s, w in HOLES[:3] + HOLES[6:]:                                                                                    # 豁口边上断了、往下耷拉的细棂
        for _ in range(4): b = math.radians(a) + g.normal(0, .55) * w / np.interp(s * 4, np.arange(len(Q)), Q[:, 0]); t = s + g.normal(0, .5) * w * ROWS / L; o = pt(b, float(np.clip(round(t), 1, ROWS - 1))); d = unit(o * [1, 1, 0]); n = 9; q = np.linspace(0, 1, n)[:, None]; ln = g.uniform(.5, 1.3); fe.put(tube(o - d * .10 * q + A(0, 0, -1) * ln * q ** 1.2 - d * g.uniform(.05, .5) * q ** 2.2, np.linspace(.026, .018, n), 5))
    return gl, fe


def ring_beam():
    """穹顶腰上的一圈花格梁，和顶上的圆口、吊下来的垂饰。局部坐标同上（整圈，不用摆多份）。"""
    m = M(); P, Nn, L = profile(200); i = int(200 * .225); r, z = P[i] + Nn[i] * -.02; e = np.linspace(0, math.tau, 16 * 6 + 1)[:-1]; at = lambda a, r, z: np.c_[r * np.sin(a), r * np.cos(a), np.broadcast_to(z, np.shape(a))]
    for dz in (0, .46): m.put(tube(at(e, r - dz * .35, z + dz), .055, 6, up=(0, 0, 1), closed=True))
    for i in range(16 * 7): a = np.full(2, math.tau * (i + .5) / (16 * 7)); m.put(tube(at(a, A(r, r - .16), A(z, z + .46)), .030, 5))                  # 两圈之间一根根短柱
    z1 = P[-1, 1]; m.put(lathe([(RO - .10, -.35), (RO + .30, -.35), (RO + .42, 0), (RO + .30, .95), (RO, 1.05), (RO - .10, -.35)], 32, close=True), k.move((0, 0, z1)))
    for i in range(16): a = math.tau * (i + .5) / 16; m.put(tube([(RO * math.sin(a), RO * math.cos(a), z1 + 1.0), (RO * .80 * math.sin(a), RO * .80 * math.cos(a), z1 + 2.6), (0, 0, z1 + 4.4)], .06, 6)); m.put(tube([(RO * math.sin(a), RO * math.cos(a), z1 - .1), (.5 * math.sin(a), .5 * math.cos(a), z1 - .75), (.16 * math.sin(a), .16 * math.cos(a), z1 - 1.9)], .040, 6))
    m.put(lathe([(0, -3.3), (.10, -3.05), (.07, -2.9), (.26, -2.6), (.34, -2.3), (.20, -2.0), (.28, -1.8), (.12, -1.5), (.10, 4.2), (.22, 4.4), (.30, 4.7), (.12, 5.0), (.05, 5.9), (0, 6.4)], 14), k.move((0, 0, z1))); return m


# ---------- 最前面的大拱 ----------
def front_pier():
    """最前面的大柱：芯子外一圈粗细相间的圆棱，几道箍错着高。原点在柱心。"""
    m = M(); m.put(lathe([(.80, 0), (.80, 18.2)], 20)); n = 14
    m.put(lathe([(1.32, 0), (1.32, .40), (1.24, .50), (1.20, .52), (1.20, 1.10), (1.28, 1.18), (1.28, 1.28), (1.12, 1.42), (1.14, 1.55), (.98, 1.72)], 8, math.pi / 8))
    y = -1.20 * math.cos(math.pi / 8); face = M().put(rim(A([-.375, .578], [.375, .578], [.375, 1.045], [-.375, 1.045]), .015, y, 6))                    # 墩子八个面，每面一框三朵浮雕的焰，跟旁边喷泉的水池是同一套
    for x, s, ln in ((0, 1.0, 0), (-.232, .70, -.12), (.232, .70, .12)): f = lambda c: flame(.255 * s * c, .375 * s * c, 24, (x, .622 + .375 * s * (1 - c) * .36), ln); face.put(rim(resample(f(1), .025), .0105, y, 6)); face.put(rim(resample(f(.78), .025), .005, y, 5)); face.put(carve.pillow(f(.56), .026 * s, y))
    for i in range(8): m.put(face, k.move((0, 0, 0), 1, i * math.pi / 4))
    for i in range(n):
        a = math.tau * i / n; r = .150 if i % 2 else .095; d = .86 if i % 2 else .88; x, y = d * math.cos(a), d * math.sin(a); m.put(tube([(x, y, 1.6), (x, y, 18.2)], r, 10))
        for z in ((4.6, 9.2, 14.0) if i % 2 else (6.2, 11.6)): m.put(lathe([(r, -.16), (r * 1.5, -.10), (r * 1.25, -.03), (r * 1.6, .07), (r * 1.6, .12), (r, .18)], 10), k.move((x, y, z)))
    m.put(carve.capital(1.02, 1.55, 16, top=.88), k.move((0, 0, 14.9)))
    for z in (1.72, 7.6, 12.6): m.put(carve.collar(1.0, .34, 40), k.move((0, 0, z)))
    return m


def truss_arch(P, d, w, r_web=.05, step=.75, sec=None, up=(0, -1, 0)):
    """一道花格拱：P 是里弦（三维折线），往外 d 米是外弦，中间卷花撑着。"""
    m = M(); P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); up = A(*up); Nn = unit(np.cross(T, up)); O = P + Nn * d; m.put(sweep(P, rect(.22, w, .05, 2), up=up)); m.put(sweep(P - Nn * .15, circle(.10, 8), up=up)); m.put(sweep(O, rect(.18, w * .85, .04, 1), up=up)); [m.put(sweep(P + up * s * w * .48 + Nn * .02, circle(.075, 8), up=up)) for s in (-1, 1)]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(s[-1] / step); at = lambda x, h: A(*[np.interp(x, s, P[:, i]) for i in range(3)]) + unit(A(*[np.interp(x, s, Nn[:, i]) for i in range(3)])) * h
    for i in range(n):
        a, b = s[-1] * (i + .05) / n, s[-1] * (i + .95) / n; t = np.linspace(0, 1, 13); q = 1 if i % 2 else -1; W = np.stack([at(a + (b - a) * (.5 + q * .5 * math.cos(math.pi * x)), d * (.10 + .80 * x)) for x in t]); m.put(tube(W, r_web, 6, up=up)); e = np.linspace(0, math.tau, 13)[:-1]; m.put(tube(np.stack([at((a + b) / 2 + d * .19 * math.cos(x), d * (.5 + .19 * math.sin(x))) for x in e]), r_web * .8, 6, up=up, closed=True))
    return m


def front():
    """最前面的大拱：两边从柱身上的托座起，四心拱，拱肩是镂花板；上头一道圆线脚和花板跟圆厅的接平。"""
    st, ir = M(), M(); (xl, z), (xr, _) = p.SPRING[-1], p.SPRING[1]; c, a = (xl + xr) / 2, (xr - xl) / 2; Y = 4.0; apex = 15.75
    r1 = 3.1; t = np.radians(np.linspace(0, 62, 26)); X1 = a - r1 + r1 * np.cos(t); Z1 = z + r1 * np.sin(t); d = A(-math.sin(t[-1]), math.cos(t[-1])); e = A(X1[-1], Z1[-1]); q = np.linspace(0, 1, 40)[1:, None]; m = A(0, apex); b = e + d * np.linalg.norm(m - e) * .52; H = np.vstack([np.c_[X1, Z1], (1 - q) ** 2 * e + 2 * (1 - q) * q * b + q * q * m]); P = np.vstack([H, H[:-1][::-1] * [-1, 1]]) + [c, 0]
    ir.put(truss_arch(np.c_[P[:, 0], np.full(len(P), Y), P[:, 1]], .72, .62, .055, .95)); [ir.put(carve.beads(np.c_[P[:, 0], np.full(len(P), Y + q * .36), P[:, 1]], .042, .17)) for q in (-1, 1)]
    out = P + np.c_[unit(np.gradient(P, axis=0))[:, 1], -unit(np.gradient(P, axis=0))[:, 0]] * .84; zt = ZR - .22; x0, x1 = p.SIDE[-1][1][0] + .7, p.SIDE[1][1][0] - .7
    for q in (-1, 1):
        w = [o for o in out if (o[0] - c) * q > .9 and o[1] < zt - .05 and x0 < o[0] < x1]; w = sorted(w, key=lambda o: -o[1]) if q > 0 else sorted(w, key=lambda o: o[1]); e = x1 if q > 0 else x0; w = np.array(w); E = np.vstack([[[e, zt]], [[w[0, 0], zt]], w, [[e, w[-1, 1]]]]) if q > 0 else np.vstack([[[w[-1, 0], zt]], [[e, zt]], [[e, w[0, 1]]], w])
        E = E[np.r_[True, np.linalg.norm(np.diff(E, axis=0), axis=1) > 1e-3]]; H = lace(E, .62, .42, lambda c: flame(.37, .70, 9, c - [0, .35]), .06); st.put(plate(E, H, .20), k.move((0, Y, 0)))
    for q in (-1, 1):                                                                                                       # 拱脚的托座：贴着大柱一根细柱，柱头，几道箍
        x, z0 = p.SPRING[q]; x -= q * .12 * -1; st.put(tube([(x + q * .10, Y, 1.5), (x + q * .10, Y, z0 - .7)], .17, 12)); st.put(tube([(x + q * .34, Y - .22, 1.5), (x + q * .34, Y - .22, z0 + 6)], .11, 10)); st.put(tube([(x + q * .34, Y + .22, 1.5), (x + q * .34, Y + .22, z0 + 6)], .11, 10))
        for zz, s in ((z0 - .75, 1.3), (z0 - 2.9, 1.1), (3.2, 1.1)): st.put(lathe([(.17, -.14), (.17 * 1.5 * s, -.08), (.17 * 1.2 * s, 0), (.17 * 1.55 * s, .08), (.17, .16)], 12), k.move((x + q * .10, Y, zz)))
        st.put(lathe([(.17, -1.02), (.27, -.96), (.27, -.90), (.23, -.86)], 14), k.move((x + q * .10, Y, z0))); st.put(carve.capital(.24, 1.02, 9, top=1.42), k.move((x + q * .10, Y, z0 - .88))); st.put(lathe([(.50, 0), (.56, .04), (.56, .16), (.46, .22)], 16), k.move((x + q * .10, Y, z0 + .12)))
    return st, ir


def porch():
    """大拱和穹顶之间那一截的顶：几根花格梁从墙头搭到穹顶的圆环上，中间是玻璃。圆环在前面没有柱子，靠这几根梁接到两侧的墙头和大拱上。"""
    g = rng(17); m, gl = M(), M(); ring = [p.at((i + .5) * p.STEP, p.R)[:2] for i in range(5, 11)]; L = [p.SIDE[1][0], p.SIDE[1][1], A(5.2, 4.0), A(-5.8, 4.0), p.SIDE[-1][1], p.SIDE[-1][0]]; z = ZR + .15
    for a, b in zip(ring, L): m.put(truss_arch(A([*a, z], [*(a + b) / 2, z + .02], [*b, z]), .55, .30, .04, .8, up=unit(np.cross(A(*(b - a), 0), (0, 0, 1)))))
    for (a, b), (c, d) in zip(zip(ring[:-1], ring[1:]), zip(L[:-1], L[1:])):
        for i in range(1, 6): t = i / 6; m.put(tube([[*(a + (b - a) * t), z + .4], [*(c + (d - c) * t), z + .4]], .045, 6))
        for t in (.34, .67): m.put(tube([[*(a + (c - a) * t), z + .42], [*(b + (d - b) * t), z + .42]], .04, 6))
        for i in range(6):                                                                                                   # 顶上的琉璃，也碎了几块
            for t0, t1 in ((0, .34), (.34, .67), (.67, 1)):
                q = lambda V, i=i, t0=t0, t1=t1: (lambda s, t: np.c_[(a + (b - a) * s) * (1 - t) + (c + (d - c) * s) * t, np.full(len(s), z + .4)])((i + V[:, :1]) / 6, t0 + (t1 - t0) * V[:, 1:]); x = g.random(); f = float(np.clip(g.normal(.56, .17), .22, .95))
                if x < .10: continue
                if x < .22: V, T = shatter(g, float(g.uniform(.4, 1))); gl.add(q(V), T, .92)
                else: gl.add(q(A([0, 0], [1, 0], [1, 1], [0, 1])), [[0, 1, 2, 3]], f)
    return m, gl


def ring_front():
    """圆环在前面敞开的五面：没有墙，一道浅拱从柱头搭到柱头，托着穹顶；拱肩是镂花板，里外都看得见。局部坐标同一面墙。返回 (石, 铁)。"""
    st, ir = M(), M(); W = p.BAYW / 2 + .02; u = np.linspace(-W, W, 25); z = ZR - 1.15 + 1.30 * (1 - (u / W) ** 2) ** .8; P = np.c_[u, z][::-1]; zt = ZP - .16
    for q in (-1, 1): st.put(follow(P, rolls([(.04, .06, .06), (.17, .15, .075)]), q * .02))
    st.put(sweep(A([-W, 0, ZP - .02], [W, 0, ZP - .02]), rect(.40, .20, .06, 2))); [st.put(sweep(A([-W, q * .20, ZP - .16], [W, q * .20, ZP - .16]), circle(.055, 8))) for q in (-1, 1)]
    E = np.vstack([P + [0, .10], [[-W, zt], [W, zt]]]); E = E[np.r_[True, np.linalg.norm(np.diff(E, axis=0), axis=1) > 1e-3]]; H = lace(E, .40, .27, lambda c: flame(.27, .47, 9, c - [0, .23]), .035); ir.put(plate(E, H, .12)); return st, ir


def boss():
    """敞开的那几面，两道浅拱在半空里碰头的地方：一截短柱把梁头和拱脚都包住，底下倒挂一朵花。原点在地面。"""
    z = ZR - 1.28; m = M(); m.put(lathe([(.20, z - .02), (.29, z), (.31, z + .05), (.29, z + .10), (.235, z + .15), (.235, ZP - .42), (.29, ZP - .37), (.31, ZP - .32), (.29, ZP - .27), (.26, ZP - .22), (.26, ZP + .12), (0, ZP + .12)], 20)); m.put(carve.pendant(.21, 1.05, 8), k.move((0, 0, z))); return m


# ---------- 地面 ----------
SLAB = 1.5


def floor(seed=3):
    """抛光的大方砖，一块一块带倒角，微微不平；只铺看得见的地方，伸进台地底下一点。"""
    g = rng(seed); a, bed = M(), M(); E = np.vstack([p.terrace(), [[p.ER + .5, -12], [p.EL - .5, -12]]]); inside = Path(E); X0 = -.15 - 10 * SLAB
    for j in range(int((44.5 + 12) / SLAB) + 1):
        for i in range(20):
            x0, y0 = X0 + i * SLAB, -12 + j * SLAB; c = A(x0 + SLAB / 2, y0 + SLAB / 2); q = c + np.array([[u, v] for u in (-1, 0, 1) for v in (-1, 0, 1)]) * SLAB / 2
            if not inside.contains_points(q).any(): continue
            e = .0045; near = c[1] < 12; m = box((x0 + e, y0 + e, -.08), (x0 + SLAB - e, y0 + SLAB - e, 0), .007 if near else 0, 2); V = m.arrays()[0].copy(); r = g.normal(0, .0007, 2); top = V[:, 2] > -.03; V[top, 2] += (V[top, :2] - c) @ r + g.uniform(-.0010, .0004); m.V = [V]; a.put(m, c=1 + float(np.clip(g.normal(0, .035), -.08, .06)))
    bed.put(box((-16.5, 1.2, -.20), (16.5, 43.2, -.014))); bed.put(box((p.EL - .55, -12.05, -.20), (p.ER + .55, 1.2, -.014)))          # 缝做浅：深了，顺着镜头的那一道会黑成一条线
    kerb = sweep(A([p.EL - .62, 1.1, -.02], [p.EL - .62, -12.12, -.02], [p.ER + .62, -12.12, -.02], [p.ER + .62, 1.1, -.02]), [(-.16, -.5), (.16, -.5), (.16, 0), (.135, .024), (-.135, .024), (-.16, 0)], up=(0, 0, 1)); return a, bed, kerb


def inlay():
    """地砖里嵌的银线：绕着正中的花坛两道圆，圆与圆之间十六朵大焰，朝着花坛烧；隔一朵套一朵小的。贴着砖面，只高出两毫米。"""
    m = M(); sec = lambda w: [(-w, -.004), (w, -.004), (w * .8, .0025), (-w * .8, .0025)]; ring = lambda r, w: m.put(sweep(np.c_[r * np.cos(np.arange(160) * math.tau / 160), r * np.sin(np.arange(160) * math.tau / 160), np.full(160, .002)], sec(w), up=(0, 0, 1), closed=True))
    for r, w in ((7.55, .035), (7.75, .016), (12.05, .016), (12.25, .035)): ring(r, w)
    for i in range(32):
        a = math.tau * i / 32; big = i % 2 == 0; f = resample(flame(2.05 if big else .92, 3.95 if big else 1.9, 30, (0, 0)), .16); T = k.move((0, 0, 0), 1, a + math.pi / 2)
        for s, w in (((1, .022), (.72, .012)) if big else ((1, .016),)): q = f * s + [0, (1 - s) * 1.2]; m.put(sweep(T(np.c_[q[:, 0], (11.95 - q[:, 1]) * -1, np.full(len(q), .002)]), sec(w), up=(0, 0, 1), closed=True))
    return m


def debris(seed=7):
    """穹顶掉下来的碎琉璃：躺在地砖上，平的、尖的，越靠近豁口底下越密。"""
    g = rng(seed); gl = M(); E = Path(p.terrace())
    for x, y, r, n in ((-8.2, 19.6, 2.4, 15), (-3.2, 16.8, 2.2, 9), (3.6, 17.6, 2.0, 8), (9.2, 21.5, 1.8, 8), (-6.6, 10.2, 1.8, 6), (2.0, 11.8, 1.6, 5)):
        for _ in range(n):
            q = A(x, y) + g.normal(0, r * .5, 2); s = float(np.clip(.24 * math.exp(g.normal(0, .45)), .12, .60)); m = int(g.integers(3, 6)); a = np.sort(g.uniform(0, math.tau, m) * .5 + np.arange(m) * math.tau / m * .5 + np.arange(m) * .9)[:m]; a = np.arange(m) * math.tau / m + g.uniform(-.5, .5, m); L = np.c_[np.cos(a), np.sin(a)] * (s * g.uniform(.45, 1.1, m))[:, None]
            if np.hypot(*(q - [-1, 27.5])) < 7 or not E.contains_point(q): continue
            tl = g.normal(0, .05, 2); t = .012; V = np.vstack([np.c_[L, np.full(m, t)], np.c_[L, np.zeros(m)]]); V[:, 2] += V[:, :2] @ tl; V[:, 2] += .004 - V[:, 2].min(); i = np.arange(m); j = (i + 1) % m; gl.add(V + [*q, 0], np.stack([i + m, j + m, j, i], 1), .95); gl.T.append(np.array([[0, u, u + 1] for u in range(1, m - 1)]) + gl.n - 2 * m)
    return gl


# ---------- 汇总 ----------
def parts():
    P = {}; W = p.walls(); F = [p.frame(a, b, p.BAYW) for a, b in W]; ringF = F[2:13]; openF = [p.frame(p.at((i - .5) * p.STEP, p.R)[:2], p.at((i + .5) * p.STEP, p.R)[:2]) for i in range(6, 11)]
    st, ir = arcade(); m, f = band(); fe, gl, bs = outer()
    P['高窗_石'] = Part('墙', [(st, '白石')], F); P['高窗_窗花'] = Part('墙', [(ir, '白铁')], F); P['檐_线脚'] = Part('墙', [(m, '白石')], list(F)); P['檐_花板'] = Part('墙', [(f, '白铁')], list(F))
    P['玻璃墙_骨'] = Part('墙外', [(fe, '细铁'), (bs, '白石')], ringF); P['玻璃墙_玻璃'] = Part('玻璃', [(gl, '玻璃')], ringF)
    fe, gl, bs = outer(p.BAYW / 2 + .06); P['玻璃墙侧_骨'] = Part('墙外', [(fe, '细铁'), (bs, '白石')], F[:2] + F[13:]); P['玻璃墙侧_玻璃'] = Part('玻璃', [(gl, '玻璃')], F[:2] + F[13:])
    fe, gl = gable(); e = [F[0] @ here(-p.BAYW / 2, 0, 0, math.pi / 2, (1, 1, 1)), F[-1] @ here(p.BAYW / 2, 0, 0, math.pi / 2, (1, 1, 1))]; P['山墙_骨'] = Part('墙外', [(fe, '细铁')], e); P['山墙_玻璃'] = Part('玻璃', [(gl, '玻璃')], e)
    end = lambda i, s: (F[i] @ A(s * (p.RG * math.sin(p.STEP / 2) if 2 <= i <= 12 else p.BAYW / 2 + .06), p.AISLE, 0, 1))[:2]; cf, cg, cs = M(), M(), M()
    for i in (0, 1, 12, 13):
        a, b = end(i, 1), end(i + 1, -1)
        if (b - a) @ F[i][:2, 0] > .05: [m.put(q) for m, q in zip((cf, cg, cs), corner(a, b, W[i][1]))]
    P['玻璃墙角_骨'] = Part('墙外', [(cf, '细铁'), (cs, '白石')]); P['玻璃墙角_玻璃'] = Part('玻璃', [(cg, '玻璃')])
    base = here(p.C[0], p.C[1]); piers = [here(*p.at(a, p.R)[:2], 0, -a) for a in p.PIER]; side = []
    for q in (-1, 1):
        o, a, b = p.at(p.PIER[0 if q < 0 else -1], p.R)[:2], *p.SIDE[q]; t = unit(b - o); n = A(-t[1], t[0]) * q; side.append(here(*a, 0, math.atan2(-n[0], n[1])))      # 侧柱：正面朝厅里
    P['柱'] = Part('墙', [(pier(), '白石')], piers + side); P['过道拱'] = Part('墙外', [(rib(), '细铁')], piers + side)
    P['穹顶_骨'] = Part('穹顶', [(dome_rib(), '白铁')], [here(*p.C, 0, -(i + .5) * p.STEP) for i in range(p.N)])
    P['穹顶_棂'] = Part('穹顶', [(dome_bay(), '细铁')], [here(*p.C, 0, -i * p.STEP) for i in range(p.N)]); gl, fe = dome_glass(); P['穹顶_玻璃'] = Part('玻璃', [(gl, '玻璃')], [base]); P['穹顶_断棂'] = Part('穹顶', [(fe, '细铁')], [base])
    P['穹顶_圆口'] = Part('穹顶', [(ring_beam(), '白铁')], [base]); P['前柱'] = Part('前拱', [(front_pier(), '白石')], [here(*p.SIDE[q][1], 0) for q in (-1, 1)])
    st, ir = front(); P['前拱_石'] = Part('前拱', [(st, '白石')]); P['前拱_花格'] = Part('前拱', [(ir, '白铁')])
    x0, x1 = p.SIDE[-1][1][0], p.SIDE[1][1][0]; X = np.linspace(x1, x0, 4); L = [p.frame(A(a, 4.0), A(b, 4.0), p.BAYW) for a, b in [*zip(X[:-1], X[1:]), *zip(X[1:], X[:-1])]]; L = [L[i] for i in (0, 3, 2, 1, 4, 5)]      # 前墙和敞开的五面，里外两面都看得见
    m, f = band(); P['檐前_线脚'] = Part('墙', [(m, '白石')], L); P['檐前_花板'] = Part('墙', [(f, '白铁')], L);
    m, gl = porch(); P['前厅顶_骨'] = Part('前拱', [(m, '白铁')]); P['前厅顶_玻璃'] = Part('玻璃', [(gl, '玻璃')]); st, ir = ring_front(); P['圆环过梁_石'] = Part('前拱', [(st, '白石')], openF); P['圆环过梁_花板'] = Part('前拱', [(ir, '白铁')], openF); P['圆环_吊花'] = Part('前拱', [(boss(), '白石')], [here(*p.at((i + .5) * p.STEP, p.R)[:2], 0, -(i + .5) * p.STEP) for i in range(6, 10)])
    a, bed, kerb = floor(); P['地砖'] = Part('地面', [(a, '地砖')]); P['地面_底'] = Part('地面', [(bed, '暗缝')]); P['地面_边'] = Part('地面', [(kerb, '白石')]); P['地面_嵌线'] = Part('地面', [(inlay(), '嵌银')], [here(-1, 27.5)]); P['碎琉璃'] = Part('地面', [(debris(), '碎玻璃')]); return P
