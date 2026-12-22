"""两侧的门：一层层往里收的焰形门拱、铁花双扇门、腰檐、上头一层带栏杆的双联焰窗，尖塔都是没点的蜡烛。
只做右边一份，左边镜像。局部坐标 (u, y, z)：u 沿墙从里往外，y 朝墙里，z 向上。"""
import math, numpy as np
import kit as k
from kit import M, A, ss, rng, unit, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, curve, offset, resample
from hall import archx, archw
B0, F0 = A(8.38, 3.05, 0), A(9.35, -2.62, 0); ES = unit(F0 - B0); NN = A(ES[1], -ES[0], 0); LEN = float(np.linalg.norm(F0 - B0)); XF = k.frame(B0, ES, -NN, A(0, 0, 1))
C, GWD, ZS, ZT = 2.28, 2.30, 2.45, 3.85        # 门洞中线、宽、起拱、焰尖
SPR = 1.62                                     # 两边柱子离中线多远
def arch(d, kz=1.25): return flame_arch(GWD + 2 * d, 0, ZS, ZT + kz * d, 22, C)
def open_path(Q, step=.1):
    """去掉底边，只留两条腿和拱，从右脚绕到左脚。"""
    P = resample(np.vstack([Q[1:2], Q[2:], Q[:1]]), step, False); return P
def follow(Q, y, sec, m, step=.1): P = open_path(Q, step); m.put(sweep(np.c_[P[:, 0], np.full(len(P), y), P[:, 1]], sec, up=(0, -1, 0)))
def volute(start, c, R, a0, turns, sg=1, n=40, end=.16):
    """一条卷花：从 start 甩出去，再绕着 c 卷进去。返回 (n,2)。"""
    t = np.linspace(0, 1, 30); a = math.radians(a0) + sg * 2 * math.pi * turns * t; r = R * (1 - (1 - end) * t ** .85); S = np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]; tg = A(-math.sin(a[0]), math.cos(a[0])) * sg; mid = S[0] - tg * np.linalg.norm(S[0] - start) * .45; return curve(np.vstack([[start], [mid], S]), n)
def wire(P, r, y, m, n=6): m.put(tube(np.c_[P[:, 0], np.full(len(P), y), P[:, 1]], r, n, up=(0, -1, 0)))
def leafcap(r, h, n=8, z=0.0, turn=0.0):
    """柱头：一圈往外翻的焰叶，上头压一块八角板。"""
    m = M(); m.put(lathe([(r, 0), (r * 1.14, .02 * h), (r * 1.14, .10 * h), (r * 1.0, .13 * h), (r * 1.08, .45 * h), (r * 1.45, .84 * h), (r * 1.5, .86 * h)], 16)); m.put(lathe([(r * 1.62, .84 * h), (r * 1.78, .88 * h), (r * 1.78, 1.0 * h), (r * 1.5, 1.0 * h)], 8, math.pi / 8))
    for ring, (z0, hh, q) in enumerate(((.10, .52, 0), (.30, .56, .5))):
        for i in range(n):
            f = flame(1.0, 1.0, 9, (0, 0)); V, T = k.tri2d(resample(f, .12)); a = 2 * math.pi * (i + q) / n + turn; v = V[:, 1]; rr = r * (1.10 + .16 * ring) + r * (.10 + .55 * v ** 2.4) + r * .16 * (1 - np.abs(V[:, 0]) * 2.2).clip(0) * np.sin(np.pi * v); th = a + V[:, 0] * 2 * math.pi / n * .98; zz = h * (z0 + hh * v - .16 * ss(.72, 1, v)); m.add(np.c_[rr * np.cos(th), rr * np.sin(th), zz], T)
    return M().put(m, k.move((0, 0, z)))
def colonnette(z0, z1, r, cap=.34, base=.30, rings=(), n=12):
    """带座带头的小柱，原点在柱心。"""
    m = M(); m.put(lathe([(r * 1.9, 0), (r * 1.9, base * .45), (r * 1.7, base * .52), (r * 1.72, base * .66), (r * 1.3, base * .78), (r * 1.35, base * .92), (r * 1.02, base)], 8, math.pi / 8), k.move((0, 0, z0))); m.put(tube([(0, 0, z0 + base), (0, 0, z1 - cap)], r, n)); m.put(leafcap(r, cap, 6, z1 - cap))
    for z in rings: m.put(lathe([(r, -.07), (r * 1.35, -.045), (r * 1.2, -.02), (r * 1.55, 0), (r * 1.2, .02), (r * 1.35, .045), (r, .07)], n), k.move((0, 0, z)))
    return m
def candle_spire(h, r=.13, seed=0, wick=True):
    """尖塔：一根没点的蜡烛，肩上淌着蜡，底下一圈焰叶托着。原点在底。"""
    g = rng(seed); m = M(); m.put(leafcap(r * 1.05, .30, 6)); m.put(lathe([(r * 1.5, .30), (r * 1.15, .36), (r, .40), (r * .95, h * .86), (r * 1.02, h * .93), (r * .86, h * .985), (r * .4, h)], 14))
    for i in range(7): a = 2 * math.pi * (i + g.uniform(-.25, .25)) / 7; L = h * g.uniform(.12, .42); u = np.linspace(0, 1, 8); rr = r * (1.0 - .02 * u); m.put(tube(np.stack([rr * math.cos(a), rr * math.sin(a), h * .95 - L * u], 1), r * np.r_[.26, .24, .20, .17, .15, .15, .20, .10], 6, up=(math.cos(a), math.sin(a), 0)))
    if wick: m.put(tube(curve(A((0, 0, h - .01), (.004, 0, h + .06), (.018, .004, h + .12)), 6), np.linspace(.013, .008, 6), 5))
    return m
def finial(h=.5, r=.12):
    """焰尖顶花：座、珠、一朵四瓣的焰。"""
    m = M().put(lathe([(r * .7, 0), (r * 1.1, h * .05), (r * .6, h * .12), (r * .5, h * .2), (r * .95, h * .28), (r * .55, h * .35)], 10))
    for i in range(4): a = math.pi / 4 * (2 * i + 1); f = flame(r * 1.6, h * .72, 12); m.put(M().put(plate(f, (), .03), lambda V, a=a: np.stack([(np.asarray(V)[:, 0]) * math.cos(a) - np.asarray(V)[:, 1] * math.sin(a), np.asarray(V)[:, 0] * math.sin(a) + np.asarray(V)[:, 1] * math.cos(a), np.asarray(V)[:, 2] + h * .30], 1)))
    return m
def crockets(P, every=.30, lo=.25):
    """拱背上隔多远放一颗焰芽：给出位置、走向、朝外的方向。P 是 (u,z) 折线。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = unit(np.gradient(P, axis=0))
    for q in np.arange(every * lo, s[-1], every): p = A(np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])); t = unit(A(np.interp(q, s, T[:, 0]), np.interp(q, s, T[:, 1]))); n = A(t[1], -t[0]); yield p, t, n
def ironwork(q):
    """铁花门的一扇（q=-1 靠里，+1 靠观众）：外框、横档、竖棂、上头的卷花、下半截的焰格、长拉手、合页；锁长在 +1 那扇上。"""
    fr, sc, hd = M(), M(), M(); y = .46; P = open_path(flame_arch(GWD - .07, .03, ZS, ZT - .05, 22, C)); P = P[(P[:, 0] - C) * q > -1e-6]; fr.put(sweep(np.c_[P[:, 0], np.full(len(P), y), P[:, 1]], rect(.07, .09, .015, 1), up=(0, -1, 0))); xs, zs = archx(GWD - .07, ZS, ZT - .05); top = lambda u: np.interp(np.abs(u), xs, zs)
    fr.put(box((C + q * .012, y - .045, .03), (C + q * .085, y + .045, float(top(.05)) - .02), .012))
    H = (.06, .98, 1.10, 2.36, 2.50)
    for z in H: h = float(archw(z, GWD - .07, ZS, ZT - .05)); fr.put(box((C + q * .012, y - .035, z - .03), (C + q * h, y + .035, z + .03), .01))
    us = np.linspace(.085, GWD / 2 - .05, 8)
    for i, u in enumerate(us[1:-1]):
        x = C + q * u; fr.put(tube([(x, y, 1.10), (x, y, 2.36)], .0165, 8)); fr.put(lathe([(.0165, -.05), (.036, -.03), (.028, -.012), (.044, 0), (.028, .012), (.036, .03), (.0165, .05)], 8), k.move((x, y, 1.72 + (.14 if i % 2 else -.14))))
    for a, b in zip(us[:-1:1], us[1::1]): m = (a + b) / 2; f = curve(A((a, 2.08), (a + .01, 2.18), (m, 2.33), (b - .01, 2.18), (b, 2.08)), 12); f[:, 0] = C + q * f[:, 0]; wire(f, .012, y, sc)
    # 上头：从门缝往外卷的三道卷花，中间一朵焰
    for st, c, R, a0, tn in (((.10, 2.56), (.80, 2.80), .235, 250, 1.35), ((.10, 2.72), (.46, 3.06), .175, 240, 1.3), ((.10, 3.02), (.225, 3.32), .10, 230, 1.15), ((.62, 2.56), (.985, 2.63), .085, 210, 1.0)):
        P = volute(A(*st), A(*c), R, a0, tn, 1); P[:, 0] = C + q * P[:, 0]; wire(P, .019, y, sc); e = P[-1]; sc.put(lathe([(0, -.03), (.034, -.012), (.034, .012), (0, .03)], 8), lambda V, e=e: np.asarray(V)[:, [0, 2, 1]] + [e[0], y, e[1]])
    # 下半截：一朵大焰套小焰，四角卷花
    cx = GWD / 4 + .02; F1 = flame(.66, .80, 16, (C + q * cx, .10)); F2 = flame(.34, .46, 12, (C + q * cx, .16)); sc.put(rim(resample(F1, .05), .020, y, 6)); sc.put(rim(resample(F2, .05), .014, y, 6)); sc.put(M().put(plate(flame(.13, .22, 10, (C + q * cx, .24)), (), .03), k.move((0, y, 0))))
    for sx in (-1, 1):
        for (sx0, z0), (cx1, cz), R, a0, tn, sg in (((.50, .12), (.335, .24), .095, 270, 1.15, -1), ((.50, .92), (.33, .77), .11, 90, 1.15, 1), ((.20, .92), (.12, .70), .06, 90, 1.0, 1)):
            P = volute(A(sx0, z0), A(cx1, cz), R, a0, tn, sg); P[:, 0] = C + q * cx + sx * P[:, 0]; wire(P, .0145, y, sc)
    hd.put(box((C + q * .10 - .035, y - .075, 1.22), (C + q * .10 + .035, y - .045, 1.80), .012)); hd.put(tube(curve(A((C + q * .10, y - .075, 1.27), (C + q * .10, y - .135, 1.33), (C + q * .10, y - .145, 1.51), (C + q * .10, y - .135, 1.69), (C + q * .10, y - .075, 1.75)), 14), .016, 8, up=(1, 0, 0)))
    for z in (.52, 1.72, 2.43): x = C + q * (GWD / 2 - .02); hd.put(box((x - .06, y - .07, z - .05), (x + .06, y + .05, z + .05), .015)); hd.put(tube([(x, y - .07, z - .09), (x, y - .07, z + .09)], .026, 8)); P = curve(A((x - q * .04, z), (x - q * .22, z + .015), (x - q * .36, z)), 8); wire(P, .017, y - .05, hd)
    if q > 0: lk = flame(.24, .40, 14, (C, .93)); hd.put(M().put(plate(resample(lk, .04), [flame(.05, .13, 8, (C, 1.06))], .05), k.move((0, y - .085, 0)))); hd.put(rim(resample(lk, .05), .014, y - .11, 6))
    return fr, sc, hd
def leaves():
    """四扇能开的门：{名字: ([(网格, 材质)], 合页在地上的点, 门扇从合页往外的方向)}，都已经摆在台上。"""
    P = {}; flip = A(-1, 1, 1)
    for q, n in ((-1, '里'), (1, '外')):
        h = XF(A([C + q * (GWD / 2 - .02), .39, 0]))[0]; e = -q * ES; L = [(M().put(m, XF), x) for m, x in zip(ironwork(q), ('窗棂', '窗棂', '旧银'))]; P['侧门扇_右' + n] = (L, h, e); P['侧门扇_左' + n] = ([(k.mirrored(m), x) for m, x in L], h * flip, e * flip)
    return P
def portal():
    """门洞：四层往里收的门拱，每层一对小柱；背后是黑的过道。"""
    w, tr, dk = M(), M(), M(); O = [(.74, -.34), (.50, -.16), (.27, .04), (.05, .24)]; L, R = C - 1.42, C + 1.42; top = 4.08; Gb = open_path(arch(.93), .10); Gb = Gb[(Gb[:, 1] > top) & (np.abs(Gb[:, 0] - C) < 1.4)]
    for j, (d, y) in enumerate(O):
        out = resample(np.vstack([A([R, 0], [R, top]), Gb, A([L, top], [L, 0])]), .3, False) if j == 0 else open_path(arch(O[j - 1][0] + .10), .15); w.put(jamb(out, arch(d), .20), k.move((0, y + .10, 0)))
        follow(arch(d), y - .005, circle(.052, 10), w); follow(arch(d + .085), y - .015, circle(.022, 6), tr)
        for q in (-1, 1):
            if j < 3: x = C + q * (GWD / 2 + d - .115); w.put(M().put(colonnette(0, ZS + .02, .062, .30, .34, (1.25,)), k.move((x, y + .105, 0))))
    follow(arch(.40), -.05, rect(.05, .05, .01, 1), tr); P = open_path(arch(.93), .10); P = P[(np.abs(P[:, 0] - C) < 1.27) & (P[:, 1] > ZS)]; S3 = lambda y: np.c_[P[:, 0], np.full(len(P), y), P[:, 1]]                       # 门拱上头的尖山花，压在花板前面
    w.put(sweep(S3(-.37), rect(.13, .16, .03, 1), up=(0, -1, 0))); tr.put(tube(S3(-.455), .024, 6, up=(0, -1, 0)))
    for p, t, n in crockets(P, .215, .9):
        if abs(p[0] - C) > .13: w.put(M().put(flame_bud(.21), k.frame(A(p[0] + n[0] * .05, -.40, p[1] + n[1] * .05), A(t[0], 0, t[1]), A(0, 1, 0), A(n[0], 0, n[1]))))
    w.put(finial(.58, .105), k.move((C, -.37, 4.98)))
    for q in (-1, 1): x, z = C + q * 1.27, float(P[0, 1]); w.put(box((x - .12, -.50, z - .17), (x + .12, -.20, z + .05), .025)); w.put(M().put(lathe([(0, -.30), (.035, -.24), (.075, -.15), (.055, -.07), (.10, -.02), (.10, 0)], 10), k.move((x, -.37, z - .17))))         # 山花两只脚：一块托石，底下挂一滴
    a = open_path(arch(.02), .2); n = len(a); w.put(M().add(np.vstack([np.c_[a[:, 0], np.full(n, .3), a[:, 1]], np.c_[a[:, 0], np.full(n, .85), a[:, 1]]]), np.stack([np.arange(n - 1), np.arange(n - 1) + n, np.arange(n - 1) + n + 1, np.arange(n - 1) + 1], 1)))
    dk.add(np.vstack([np.c_[a[:, 0], np.full(n, .85), a[:, 1]], np.c_[a[:, 0], np.full(n, 3.4), a[:, 1]]]), np.stack([np.arange(n - 1), np.arange(n - 1) + n, np.arange(n - 1) + n + 1, np.arange(n - 1) + 1], 1)); V, T = k.tri2d(resample(arch(.02), .3)); dk.add(np.c_[V[:, 0], np.full(len(V), 3.4), V[:, 1]], T); dk.put(box((C - 1.2, .5, -.06), (C + 1.2, 3.4, -.002)))
    for y in (1.55, 2.45): follow(arch(-.03), y, rect(.13, .16, .03, 1), w)                                                                  # 过道里两道骨，尽头一扇关着的门
    e = arch(-.42, .9); w.put(M().put(rim(resample(e, .12), .06, 3.33, 8))); w.put(box((C - .02, 3.30, .02), (C + .02, 3.38, ZT - .55), .01)); [w.put(box((C - .72, 3.31, z), (C + .72, 3.37, z + .10), .01)) for z in (.62, 1.75)]; return w, tr, dk
def jamb(outer, inner, th):
    """开到地面的门洞板。outer：外轮廓从右脚绕到左脚；inner：里头那道拱。"""
    return plate(np.vstack([np.maximum(outer, [-9, 0]), np.maximum(open_path(inner, .12), [-9, 0])[::-1]]), (), th)
def flame_bud(h): return M().put(lathe([(h * .16, -.01), (h * .22, h * .12), (h * .18, h * .3), (h * .34, h * .52), (h * .26, h * .78), (h * .06, h * 1.05), (0, h * 1.12)], 8))
def big_columns():
    """门两边的大柱：八角座、绕着一道线的柱身、焰叶柱头。"""
    w, tr = M(), M()
    for q in (-1, 1):
        x, y = C + q * SPR, -.40; w.put(lathe([(.36, 0), (.36, .42), (.33, .46), (.31, .47), (.31, .56), (.33, .60), (.29, .68), (.24, .74), (.25, .80), (.20, .86)], 8, math.pi / 8), k.move((x, y, 0))); w.put(tube([(x, y, .84), (x, y, 3.62)], .165, 16)); w.put(leafcap(.17, .52, 8, 3.60), k.move((x, y, 0)))
        for z in (1.55, 2.95): tr.put(lathe([(.165, -.10), (.215, -.07), (.19, -.04), (.235, 0), (.19, .04), (.215, .07), (.165, .10)], 16), k.move((x, y, z)))
        t = np.linspace(0, 1, 90); a = t * 2 * math.pi * 3.5 + (0 if q > 0 else math.pi)
        for s in (0, math.pi): tr.put(tube(np.stack([x + .172 * np.cos(q * a + s), y + .172 * np.sin(q * a + s), 1.68 + 1.14 * t], 1), .013, 5, up=(0, 0, 1)))                        # 柱身上绕着的线
        for e, f in ((-.24, .12), (.24, .12)): w.put(M().put(colonnette(0, 4.10, .055, .26, .80, (2.25,)), k.move((x + e, y + f + .08, 0))))
        w.put(box((x - .36, y - .02, 0), (x + .36, .06, 4.12), .03))
    return w, tr
def bands():
    """腰檐、花板、上层的底檐。柱子那儿往外凸一截。"""
    w, tr, rl = M(), M(), M(); st = lambda y0, y1: A([-.05, y0, 0], [C - SPR - .42, y0, 0], [C - SPR - .42, y1, 0], [C - SPR + .42, y1, 0], [C - SPR + .42, y0, 0], [C + SPR - .42, y0, 0], [C + SPR - .42, y1, 0], [C + SPR + .42, y1, 0], [C + SPR + .42, y0, 0], [LEN + .05, y0, 0])
    prof = lambda s: A((.0, -.16), (.05, -.16), (.05, -.10), (.09, -.07), (.13, -.01), (.20, .03), (.20, .10), (.22, .10), (.22, .15), (.0, .15)) * s
    w.put(sweep(st(-.06, -.56) + [0, 0, 5.20], prof(1.15), up=(0, 0, 1))); P = st(-.06, -.56) + [0, 0, 4.27]
    for Q in (np.vstack([P[:5], [[C - .56, -.06, 4.27]]]), np.vstack([[[C + .56, -.06, 4.27]], P[5:]])): w.put(sweep(Q, prof(1.0), up=(0, 0, 1)))                                       # 下面那道到山花为止，不从门拱里穿出来
    w.put(plate(A([-.05, 4.40], [LEN + .05, 4.40], [LEN + .05, 5.05], [-.05, 5.05]), (), .3), k.move((0, .13, 0)))
    for q in (-1, 1): x = C + q * SPR; w.put(box((x - .40, -.52, 4.40), (x + .40, .05, 5.05), .02)); tr.put(rim(A([x - .30, 4.47], [x + .30, 4.47], [x + .30, 4.98], [x - .30, 4.98]), .018, -.525, 6)); rl.put(M().put(plate(flame(.20, .36, 12, (x, 4.55)), (), .06), k.move((0, -.53, 0)))); rl.put(rim(resample(flame(.32, .48, 14, (x, 4.49)), .04), .014, -.53, 6))
    # 花板：一根线缠着一排焰，从山花尖往两边走
    for q in (-1, 1):
        x = C + q * np.linspace(.12, SPR - .44, 60); z = 4.72 + .13 * np.sin((np.linspace(0, 1, 60)) * math.pi * 3.0) * q; wire(np.c_[x, z], .017, -.05, rl)
        for i in range(3): e = C + q * (.44 + .29 * i); s = 1 if i % 2 else -1; V = volute(A(e - q * .10, 4.72), A(e + q * .02, 4.72 + s * .11), .085, 200 if q > 0 else -20, .95, -s * q); wire(V, .012, -.055, rl); rl.put(M().put(plate(flame(.10, .19, 10, (e + q * .13, 4.60 if s > 0 else 4.66)), (), .05), k.move((0, -.05, 0))))
    return w, tr, rl
def gallery():
    """上层：一座大焰山花套着两扇焰窗，前头一排栏杆，两边蜡烛尖塔。里头是黑的包厢。"""
    w, tr, dk, wx = M(), M(), M(), M(); z0 = 5.36; Big = flame_arch(2.36, z0, 6.95, 8.95, 22, C); two = [flame_arch(.90, z0 + .02, 6.85, 7.75, 14, C + q * .56) for q in (-1, 1)]; eye = [flame(.44, .86, 13, (C, 7.55))] + [flame(.20, .42, 9, (C + q * .43, 7.80), -.12 * q) for q in (-1, 1)]
    w.put(plate(resample(A([-.05, z0], [LEN + .05, z0], [LEN + .05, 16.5], [-.05, 16.5]), .5), [resample(offset(Big, .02), .15)] + [resample(flame_arch(.62, 9.9, 12.4, 13.8, 10, C + q * 1.05), .25) for q in (-2, -1, 0, 1, 2) if 0 < C + q * 1.05 < LEN - .3], .26, .6, 22), k.move((0, .13, 0)))
    st = plate(resample(offset(Big, .04), .2), [resample(h, .1) for h in two + eye], .16); w.put(st, k.move((0, .12, 0)))
    for h in two: follow(h, .02, circle(.045, 8), w); follow(offset(h, .09), .03, circle(.02, 6), tr)
    for h in eye: tr.put(rim(resample(h, .06), .022, .03, 6))
    for q in (-1, 0, 1): x = C + q * 1.06 if q else C; w.put(M().put(colonnette(z0, 6.92, .055, .24, .24), k.move((x, -.03, 0))))
    for q in (-1, 1): m = C + q * .56; tr.put(tube([(m, .14, z0), (m, .14, 7.3)], .02, 6)); [tr.put(tube([(m - .43, .14, z), (m + .43, .14, z)], .014, 6)) for z in (6.35, 6.85)]
    follow(Big, -.04, circle(.075, 10), w, .12); hood = flame_arch(2.80, 6.6, 6.98, 9.42, 24, C); follow(hood, -.10, rect(.13, .20, .03, 1), w, .12); follow(offset(hood, .10), -.13, circle(.03, 6), tr, .12)
    for p, t, n in crockets(open_path(offset(hood, .12), .08)[6:-6], .27): w.put(M().put(flame_bud(.17), k.frame(A(p[0], -.12, p[1]), A(t[0], 0, t[1]), A(0, 1, 0), A(n[0], 0, n[1]))))
    w.put(finial(.62, .13), k.move((C, -.12, 9.45)))
    for q in (-1, 1): w.put(box((C + q * 1.42 - .09, -.22, 6.42), (C + q * 1.42 + .09, .04, 6.66), .03))
    P = A([C - 1.34, -.20, 0], [C + 1.34, -.20, 0]); w.put(sweep(P + [0, 0, 6.02], rect(.17, .09, .02, 1), up=(0, 0, 1))); w.put(sweep(P + [0, 0, 5.46], rect(.15, .07, .02, 1), up=(0, 0, 1)))                    # 栏杆
    for u in np.linspace(C - 1.22, C + 1.22, 13): tr.put(lathe([(.045, 5.48), (.05, 5.52), (.022, 5.57), (.045, 5.66), (.052, 5.72), (.024, 5.84), (.022, 5.92), (.045, 5.96), (.045, 5.99)], 8), k.move((u, -.20, 0)))
    for q in (-1, 1):                                                                                   # 大柱顶上的方墩、小山花、蜡烛尖塔
        x, y = C + q * SPR, -.34; w.put(box((x - .24, y - .22, z0), (x + .24, .06, z0 + .30), .02)); w.put(box((x - .19, y - .17, z0 + .30), (x + .19, .06, 7.05), .02)); f = flame_arch(.22, z0 + .48, 6.35, 6.78, 9, x); tr.put(rim(resample(f, .08), .018, y - .175, 6)); dk.put(M().put(plate(f, (), .01), k.move((0, y - .172, 0))))
        for s in ((0, -1), (1, 0), (-1, 0)): G = flame_arch(.40, 7.0, 7.06, 7.62, 10, 0); g = M().put(plate(resample(G, .1), [flame(.11, .24, 8, (0, 7.12))], .05)); a = {(0, -1): 0, (1, 0): math.pi / 2, (-1, 0): -math.pi / 2}[s]; w.put(M().put(g, k.move((x + s[0] * .20, y - .20 * (s[1] == -1), 0), rz=a)))
        w.put(lathe([(.23, 7.05), (.23, 7.12), (.16, 7.22), (.14, 7.40), (.17, 7.46)], 8, math.pi / 8), k.move((x, y, 0))); wx.put(candle_spire(1.42, .115, 3 + q), k.move((x, y, 7.44)))
        for e in (-1, 1): X = x + e * .33; w.put(box((X - .07, -.16, z0), (X + .07, .06, 6.55), .015)); w.put(lathe([(.10, 0), (.10, .05), (.06, .10)], 8), k.move((X, -.06, 6.55))); wx.put(candle_spire(.80, .055, 11 + q + 3 * e), k.move((X, -.06, 6.62)))
    bk = 1.5; a = open_path(Big, .2); n = len(a); dk.add(np.vstack([np.c_[a[:, 0], np.full(n, .2), a[:, 1]], np.c_[a[:, 0], np.full(n, bk), a[:, 1]]]), np.stack([np.arange(n - 1), np.arange(n - 1) + n, np.arange(n - 1) + n + 1, np.arange(n - 1) + 1], 1)); V, T = k.tri2d(resample(Big, .3)); dk.add(np.c_[V[:, 0], np.full(len(V), bk), V[:, 1]], T)
    # 再往上：一排盲龛、两道环线、通高的细柱
    for q in (-2, -1, 0, 1, 2):
        x = C + q * 1.05
        if 0 < x < LEN - .3: h = flame_arch(.62, 9.9, 12.4, 13.8, 10, x); tr.put(rim(resample(h, .2), .04, .0, 7)); V, T = k.tri2d(resample(h, .4)); dk.add(np.c_[V[:, 0], np.full(len(V), .5), V[:, 1]], T)
    for z in (9.62, 14.3): w.put(sweep(A([-.05, -.06, z], [LEN + .05, -.06, z]), rect(.24, .20, .04), up=(0, 0, 1))); tr.put(tube([(-.05, -.17, z + .02), (LEN + .05, -.17, z + .02)], .035, 7))
    for u in (.10, C - SPR, C + SPR, LEN - .12): w.put(tube([(u, -.06, 9.6 if abs(abs(u - C) - SPR) < .01 else 0), (u, -.06, 16.5)], .10, 10)); tr.put(tube([(u - .13, -.03, 9.6 if abs(abs(u - C) - SPR) < .01 else 0), (u - .13, -.03, 16.5)], .04, 7))
    return w, tr, dk, wx
def shell():
    """门两旁剩下的墙、靠观众那头的墙垛和往外折的一截。"""
    w, tr, wx = M(), M(), M(); w.put(plate(A([-.05, 0], [C - 1.42, 0], [C - 1.42, 4.4], [-.05, 4.4]), (), .26), k.move((0, .13, 0))); w.put(plate(A([C + 1.42, 0], [LEN + .05, 0], [LEN + .05, 4.4], [C + 1.42, 4.4]), (), .26), k.move((0, .13, 0)))
    x = LEN - .02; w.put(box((x - .22, -.26, 0), (x + .30, .4, 16.5), .05)); w.put(box((x - .30, -.34, 0), (x + .38, .4, .62), .04)); w.put(k.box((x + .20, .2, 0), (x + .32, 2.4, 16.5)))
    for z in (4.27, 5.2, 9.62, 14.3): w.put(box((x - .32, -.36, z - .15), (x + .40, .42, z + .15), .05))
    for u, z1 in ((C + 2.35, 4.1),): f = flame_arch(.62, .85, 2.7, 3.55, 10, u + .15); tr.put(rim(resample(f, .15), .03, -.01, 7)); fl = flame(.30, .66, 14, (u + .15, 1.55)); w.put(M().put(plate(fl, (), .12), k.move((0, -.05, 0)))); tr.put(rim(resample(offset(fl, .07), .06), .018, -.03, 6)); w.put(M().put(lathe([(0, -.22), (.03, -.18), (.09, -.08), (.15, -.02), (.15, .04)], 12), k.move((u + .15, -.08, 1.46))))        # 盲龛里一朵焰，托在小座上
    u = C + 2.50; h = flame_arch(.62, 5.95, 7.85, 8.85, 10, u); tr.put(rim(resample(h, .15), .035, -.01, 7)); w.put(rim(resample(offset(h, .12), .2), .05, .0, 8)); w.put(box((u - .46, -.16, 5.70), (u + .46, .05, 5.84), .03)); wx.put(candle_spire(1.15, .085, 31), k.move((u, -.10, 5.80)))        # 上层靠外那一格：盲龛里立一支粗蜡烛
    return w, tr, wx
def parts():
    P = {}; g = lambda m: M().put(m, XF); a, b, c = portal(); P['侧门_门拱'] = (g(a), '墙骨'); P['侧门_门拱线脚'] = (g(b), '旧银'); P['侧门_过道'] = (g(c), '门后')
    a, b = big_columns(); P['侧门_大柱'] = (g(a), '墙骨'); P['侧门_柱上绕线'] = (g(b), '旧银'); a, b, c = bands(); P['侧墙_腰檐'] = (g(a), '墙骨'); P['侧墙_腰檐线脚'] = (g(b), '旧银'); P['侧墙_花板'] = (g(c), '旧银')
    a, b, c, d = gallery(); P['侧墙_上层'] = (g(a), '墙骨'); P['侧墙_上层线脚'] = (g(b), '旧银'); P['侧墙_包厢暗处'] = (g(c), '暗处'); a, b, e = shell(); P['侧墙_蜡烛尖塔'] = (g(M().put(d).put(e)), '蜡'); P['侧墙_墙身'] = (g(a), '墙骨'); P['侧墙_墙身线脚'] = (g(b), '旧银'); return P
if __name__ == '__main__':
    for n, (m, x) in parts().items(): V, Q, T, _ = m.arrays(); print(n, x, len(V), '点', len(Q) + len(T), '面', V.min(0).round(2), V.max(0).round(2))
