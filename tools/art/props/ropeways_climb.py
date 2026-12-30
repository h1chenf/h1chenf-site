"""梯子和栏杆第二批：绑档的木梯、绳梯、铁棍梯，穿横杆的木栏杆、整排倒了的栏杆。用 ropeways.py 的命令行出：ropeways.py zc_ladder_pole"""
from ropeways import *

vec = lambda w: np.array([w.Tx, w.Ty, w.Tz])


def tail_of(k, q, out, long, sd, cord, piece, sides=4, tol=.006, fray=0, stiff=.12):
    """接着一串绕好的绳子耷拉一截头下来，一块儿交出去"""
    t = dangle(q[-1], unit(unit(np.asarray(out, float)) + [0, -.8, 0]), long, n=7, stiff=stiff, seed=sd, wob=.07)
    k.rope(join(q, t), cord, piece, sides=sides, tol=tol)
    if fray: k.fray(t[-1], t[-1] - t[-2], cord, piece, n=fray, long=.10, scale=.6, seed=sd)
    return t[-1]


# ---------------- 梯子 ----------------

def ladder_pole(k):
    """绑档的木梯，正对镜头靠在后头的崖面上，爬 4 米，往左往右跨上台子。两根带弯的细树干当梯帮，一高一矮；横档是哪儿捡来就用哪儿的，长短粗细都不一样，拿绳打叉绑在前头：
    第三档没了，只剩绳扣；第六档从当中断了，两截各自耷拉着；第八档是拿绳子来回绕了几道顶上的；第十档换过一块劈柴。原点在两脚当中的地面上；脚在 z = 0.15，头靠到 z = -0.8"""
    r = np.random.default_rng(501)
    k.cord('扎', .0125, old=.7); k.cord('捆', .0185, old=.75)
    k.both = False
    L = k.wood((-.335, -.14, .17), (-.185, 4.86, -.86), (0, 0, 1), .122, None, 'a', 620, (.8, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.66, flare=.12, e0=AXED, x0=.05, e1=AXED, x1=.05, bowa=-.075, bowb=.03, wava=.030, wavb=.02, soak0=1, soak0l=.35, seed=701, tone=.95)
    R = k.wood((.345, -.12, .13), (.245, 4.42, -.79), (0, 0, 1), .108, None, 'a', 560, (.8, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.68, e0=AXED, x0=.05, e1=SNAPPED, x1=.11, bowa=-.060, bowb=.02, wava=.034, wavb=.02, soak0=1, soak0l=.30, seed=702, tone=1.02)
    for w, sd in ((L, 1), (R, 5)):
        w.split(80, .2, 1.7, .010, .05, sd).split(120, 1.4, 3.1, .008, .045, sd + 1).split(60, 2.9, 4.6, .009, .045, sd + 2)
        for t, a in ((.75, 70), (1.62, 130), (2.55, 95), (3.45, 60), (4.1, 110)):
            w.knot(t + r.uniform(-.15, .15), a + r.uniform(-25, 25), r.uniform(.013, .020))
    stub = L.at(3.98, -L.ha * .4, 0)                                       # 梯帮上没砍干净的枝茬
    k.wood(stub, stub + [-.17, .16, .02], (0, 0, 1), .046, None, 'a', 100, (1, 1, 1), kind=ROUND, wane=.14, facet=.0012, sa=.7, e1=SNAPPED, x1=.03, seed=703, tone=.95)
    stub = R.at(1.12, -R.ha * .4 * -1, 0)
    k.wood(stub, stub + [.10, .12, .03], (0, 0, 1), .038, None, 'a', 90, (1, 1, 1), kind=ROUND, wane=.14, facet=.0012, sa=.75, e1=AXED, x1=.02, seed=704, tone=1.0)
    on = lambda w, y: w.at((y - w.Oy) / w.Ty)
    rad = lambda w, y: w.ha * (1 + (w.sa - 1) * (y - w.Oy) / w.Ty / w.L)
    # 一档一档：多高、左右各伸出去多少、多粗、歪多少、出什么事
    ROW = [(.36, .13, .20, .056, .015, ''), (.74, .21, .12, .050, -.030, ''), (1.13, .10, .10, .050, .01, 'gone'), (1.49, .10, .24, .060, .035, ''), (1.88, .24, .14, .047, -.020, ''), (2.25, .15, .16, .054, .010, 'snap'),
           (2.65, .12, .19, .057, -.035, ''), (3.00, .1, .1, .05, .02, 'rope'), (3.37, .20, .10, .046, .030, ''), (3.74, .14, .17, .070, -.010, 'slab'), (4.10, .09, .22, .052, .025, '')]
    q = k.cords['扎']['R']
    for i, (y, xl, xr, d, tilt, ev) in enumerate(ROW):
        yl, yr = y - tilt, y + tilt
        a, b = on(L, yl), on(R, yr)
        ra, rb = rad(L, yl), rad(R, yr)
        u = unit(b - a)
        fw = unit(np.cross(u, vec(L)))
        fw = fw if fw[2] > 0 else -fw
        if ev == 'gone':                                                   # 只剩绳扣，还套在梯帮上
            for w, yy, sd in ((L, yl, 1), (R, yr, 2)):
                g = w.loop((yy - w.Oy) / w.Ty, q, turns=2.6, start=r.uniform(0, 6), pitch=.030, n=16)
                tail_of(k, g, fw + [0, 0, .2], r.uniform(.12, .38), 30 + sd, '扎', 'a', fray=2)
            continue
        if ev == 'rope':                                                   # 拿绳子来回绕了几道，绷得紧，踩得往下坠
            ql = L.loop((yl + .05 - L.Oy) / L.Ty, .0185, turns=2.3, start=pi * .5, pitch=-.040, n=28)
            qr = R.loop((yr + .05 - R.Oy) / R.Ty, .0185, turns=1.6, start=pi * .5, pitch=-.040, n=28)
            pts = [ql]
            for j, (dy, dz) in enumerate(((.045, .0), (.004, .035), (-.036, -.01))):
                s_ = sag(a + fw * (ra + .019) * (1 if j % 2 == 0 else -1) + [0, dy, dz], b + fw * (rb + .019) * (1 if j % 2 == 0 else -1) + [0, dy + .012, dz], .030 + .012 * j, 14)
                pts.append(s_ if j % 2 == 0 else s_[::-1])
                e, f = (b, rb) if j % 2 == 0 else (a, ra)
                pts.append(e + (1 if j % 2 == 0 else -1) * u * (f + .019) + [0, dy - .010, dz * .5])
            pts.append(qr[::-1] if False else np.array([a + fw * (ra + .02) + [0, -.07, 0]]))
            path = smooth(np.concatenate([np.atleast_2d(p) for p in pts[1:]]), .025)
            k.rope(join(ql, path), '捆', 'a', sides=5, tol=.0045)
            k.rope(qr, '捆', 'a', sides=5, tol=.0045)
            tail_of(k, path, fw - [0, .3, 0], .34, 41, '捆', 'a', sides=5, tol=.0045)
            continue
        kw = dict(wane=.13, facet=.0012, sa=r.uniform(.78, .97), e0=AXED, x0=.02, e1=int(r.choice([AXED, SAWN, SNAPPED])), x1=.025, bowa=r.normal(0, .012), bowb=r.normal(0, .010), wava=.008, seed=710 + i, tone=r.uniform(.85, 1.15), warm=r.uniform(0, .6), rot=r.choice([0, 0, .2]))
        o0, o1 = a + fw * (ra + d * .48), b + fw * (rb + d * .48)
        P0, P1 = o0 - u * xl, o1 + u * xr
        bars = []
        if ev == 'snap':                                                   # 断成两截：左边那截还绑得牢，右边那截松了，头朝下耷拉
            m = (o0 + o1) / 2
            w1 = k.wood(P0 + [0, .02, 0], m + [-.05, -.045, .03], fw, d, None, 'a', 190, (.7, 1, 1), kind=ROUND, **dict(kw, e1=SNAPPED, x1=.13))
            v = unit(np.array([-.42, -.90, .16]))
            w2 = k.wood(o1 - v * .13 + fw * .004, o1 + v * .36 + fw * .02, fw, d * .95, None, 'a', 190, (.7, 1, 1), kind=ROUND, **dict(kw, seed=730, e1=SNAPPED, x1=.12))
            bars = [(w1, None), (None, w2)]
        elif ev == 'slab':
            w1 = k.wood(P0, P1, fw, .085, .040, 'a', 170, (.7, 1, 1), kind=BOARD, wane=.016, edge=.010, e0=AXED, x0=.02, e1=SPLIT and SAWN, seed=731, tone=1.25, warm=.6, soak1=.2, twist=.10)
            w1.split(85, .1, .8, .006, .03, 2).knot(.36, 100, .014)
            for s_ in (o0, o1):
                w1.nail(90, float((s_ - np.array([w1.Ox, w1.Oy, w1.Oz])) @ vec(w1)), r.uniform(-.012, .012), .011, .005)
            bars = [(w1, w1)]
        else:
            w1 = k.wood(P0, P1, fw, d, None, 'a', 130, (.7, 1, 1), kind=ROUND, **kw)
            if r.random() < .6: w1.knot(r.uniform(.2, .8) * w1.L, 90 + r.uniform(-60, 60), .012)
            w1.shine(90 if fw[1] > .5 else 0, w1.L / 2, .16, .9, .04).shine(180, w1.L / 2, .16, .9, .04)
            bars = [(w1, w1)]
        for wl, wr in bars:
            for w, base, br, o, sd in ((wl, L, ra, o0, 0), (wr, R, rb, o1, 1)):
                if w is None or (ev == 'slab' and sd == 0): continue
                p0 = on(base, o[1] - fw[1] * (br + d * .48))
                g = crosslash(o, vec(w), d * .46, p0, vec(base), br, q, (1.6, 1.7) if i % 3 else (2.3, 1.4), .025, n=18)
                tail_of(k, g, fw + [r.uniform(-.5, .5), 0, 0], r.uniform(.05, .26), 50 + i * 2 + sd, '扎', 'a', tol=.0065)
    # 掉下来的那根档，还横在梯脚边上
    f = k.wood((-.72, .028, .44), (.16, .034, .60), (0, 1, 0), .052, None, 'a', 130, (.7, 1, 1), kind=ROUND, wane=.13, facet=.0012, sa=.88, e0=SNAPPED, x0=.06, e1=AXED, x1=.02, soak=.5, seed=740, tone=.9)
    f.knot(.5, 80, .012)
    pack(k, [((-.40, .03, .33), (.36, .24, .26)), ((.44, .02, .27), (.30, .20, .24)), ((.18, -.01, .33), (.22, .14, .18))], 'a', 51, 140)


# 绳梯上扎档的绳尾，一个一个样：（朝外、朝边上、朝上各几成）、多长、多软、散成几股。长的软软耷拉着，短的翘着，有几个塞进圈里看不见
TAILS = [((.5, .3, -.9), .19, .035, 2), ((.9, -.5, .3), .045, .12, 0), ((0, 0, 0), 0, 0, 0), ((.3, .9, .2), .12, .055, 0), ((.8, .2, -.6), .08, .05, 0),
         ((.4, -.7, -.5), .24, .030, 3), ((.9, .4, .8), .07, .08, 0), ((0, 0, 0), 0, 0, 0), ((.7, .6, -.2), .055, .10, 0), ((.6, -.2, -.8), .15, .040, 2),
         ((1, .1, .1), .035, .12, 0), ((.3, .6, .9), .13, .045, 0), ((.8, -.6, -.3), .10, .045, 2)]


def ladder_rope(k):
    """绳梯，从崖沿上垂下去 6 米，正对镜头。_a 是上头：一根横木拿两根木楔别在崖沿后头，绳子绕在上头；_b 是垂下去的那一截（会晃的，带骨架）：越往下越拧，到底下拧过去大半圈；
    掉了两档，有一档换成了绳疙瘩，最底下一档只剩一头。原点在崖沿上、走的面上，崖面在 z = 0 往里"""
    r = np.random.default_rng(502)
    k.cord('边', .0235, old=.75, yarn=.0048); k.cord('扎', .0120, old=.6)
    # 上头
    bar = k.wood((-.86, .085, -.84), (.80, .095, -.90), (0, 1, 0), .165, None, 'a', 460, (.8, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.90, e0=AXED, x0=.05, e1=ROTTEN, x1=.04, soak=.3, seed=801, tone=.95)
    bar.split(70, .3, 1.5, .012, .06, 1).knot(1.15, 60, .020).groove(.60, .06, .010).groove(1.09, .06, .010)
    for x, h, lx, sd in ((-.52, .44, -.07, 802), (.55, .36, .10, 803)):
        s = k.wood((x, -.42, -.72), (x + lx, h, -.665), (0, 0, 1), .105, .095 if sd == 803 else None, 'a', 260, (1, 1, 1), kind=HEWN if sd == 803 else ROUND, edge=.012, wane=.09, facet=.003, e1=[ROTTEN, AXED][sd % 2], x1=.03, soak0=1, soak0l=.5, seed=sd, tone=[1.0, .9][sd % 2])
        s.split(80, .3, .85, .010, .05, sd % 7).knot(.62, 100, .014)
    lip = k.wood((-.50, -.012, -.075), (.46, -.006, -.060), (0, 1, 0), .110, None, 'a', 220, (.8, 1, 1), kind=HALF, wane=.10, facet=.002, e0=AXED, x0=.03, e1=SNAPPED, x1=.05, soak=.4, seed=804, tone=.85)      # 垫在崖沿上的一截劈木，绳子磨不着石头
    lip.groove(.27, .05, .010).groove(.72, .05, .010)
    pack(k, [((-.92, .02, -.62), (.40, .26, .30)), ((.92, .01, -.70), (.34, .24, .30))], 'a', 52, 130)
    # 垂下去的中线：贴着崖面往下，慢慢拧
    H = 6.0
    ys = np.linspace(0, H, 121)
    turn = 2.75 * np.clip((ys - 1.2) / (H - 1.2), 0, 1) ** 1.55
    half = .235
    mid = np.stack([.035 * np.sin(ys * 1.3) * ys / H + .05 * (ys / H) ** 2, -.045 - ys, .075 + .05 * (ys / H) + .16 * np.clip(turn / 2.75, 0, 1)], 1)
    ax = np.stack([np.cos(turn), 0 * ys, np.sin(turn)], 1)
    side = {s: mid + s * half * ax for s in (-1, 1)}
    at = lambda s, y: np.array([np.interp(y, ys, side[s][:, i]) for i in range(3)])
    RP = k.cords['边']['R']
    for s, t0, end, sd in ((-1, .60, 6.0, 1), (1, 1.09, 5.42, 2)):
        g = bar.loop(t0, RP, turns=2.4, start=0, pitch=RP * 2.05 * s, n=34)
        g = g if g[2][1] < g[0][1] else bar.loop(t0, RP, turns=-2.4, start=pi, pitch=RP * 2.05 * s, n=34)
        # 从横木上头朝镜头过来，翻过崖沿
        top = bar.loop(t0, RP, turns=2.4, start=pi / 2, pitch=RP * 2.05 * s, n=34)
        if (top[3] - top[0])[2] > 0: top = bar.loop(t0, RP, turns=-2.4, start=pi / 2, pitch=RP * 2.05 * s, n=34)
        x = s * half
        m = ys <= end
        line = side[s][m]
        lead = smooth(np.array([top[0], [x * .98, .115, -.52], [x, .078, -.12], [x, .045, .035], line[2]]), .03)
        k.rope(join(top[::-1], lead, line[3:]), '边', 'b', sides=6, tol=.0055, far=.42)
        t = dangle(top[-1], top[-1] - top[-2], .40, n=8, stiff=.2, seed=sd, wob=.05, floor=.03)
        k.rope(t, '边', 'a', sides=5, tol=.005)
        k.fray(t[-1], t[-1] - t[-2], '扎', 'a', n=3, long=.14, scale=.9, seed=sd + 3, floor=.012)
        e = line[-1]
        k.fray(e, e - line[-3], '扎', 'b', n=4, long=.30, spread=.24, scale=1.0, seed=sd + 5)
    # 横档：细木棍，两头各拿细绳绕着边绳扎住
    y, i, q = .40, 0, k.cords['扎']['R']
    while y < 5.8:
        ev = {4: 'gone', 8: 'knots', 11: 'gone', 14: 'half'}.get(i, '')
        a, b = at(-1, y + r.normal(0, .008)), at(1, y + r.normal(0, .012))
        u = unit(b - a)
        n = unit(np.cross(u, [0, 1.0, 0]))
        d = r.uniform(.038, .052)
        if ev == 'knots':                                                  # 两边各打一个大疙瘩
            for c, sd in ((a, 1), (b, 2)):
                g = coil(c, [0, 1, 0], RP + q * 1.02, 3.6, q * 1.9, start=r.uniform(0, 1), n=11)
                g2 = coil(c, [0, 1, 0], RP + q * 2.9, 2.3, q * 2.0, start=.2, n=11)
                tail_of(k, join(g, g2), n * .5 + u * (sd - 1), [.17, .07][sd - 1], 60 + sd, '扎', 'b', fray=[2, 0][sd - 1], stiff=[.04, .10][sd - 1])
        elif ev == 'gone':
            for c, sd in ((a, 1), (b, 2)):
                if sd == 2 and i == 11: continue
                g = coil(c, [0, 1, 0], RP + q, 2.3, .028, start=r.uniform(0, 1), n=10)
                r.uniform()
                tail_of(k, g, [n - u * .5, u * .8 + [0, .9, 0], n + u][(sd + i) % 3], [.27, .06, .16][(sd + i) % 3], 70 + i + sd, '扎', 'b', fray=[3, 0, 2][(sd + i) % 3], stiff=[.035, .10, .05][(sd + i) % 3])
        else:
            if ev == 'half':                                               # 右头那根边绳断了，这一档只剩左头拴着，斜着垂
                b = a + unit(u + np.array([0, -1.9, 0])) * half * 2
                u = unit(b - a)
                n = unit(np.cross(u, [0, 1.0, 0]))
            o = n * (RP + d * .46)
            w = k.wood(a + o - u * r.uniform(.06, .13), b + o + u * r.uniform(.05, .15), n, d, None, 'b', 96, (.7, 1, 1), kind=ROUND, wane=.13, facet=.0011, sa=r.uniform(.8, .98), e0=AXED, x0=.015, e1=[AXED, SAWN, SNAPPED][i % 3], x1=.02, bowb=r.normal(0, .006), seed=820 + i, tone=r.uniform(.85, 1.15), warm=r.uniform(0, .5))
            w.shine(90, w.L / 2, .12, .9, .035)
            if r.random() < .5: w.knot(w.L * r.uniform(.3, .7), 90, .010)
            for c, sd in ((a, 0), (b, 1)):
                if ev == 'half' and sd: continue
                g = crosslash(c + o, u, d * .46, c, [0, 1.0, 0], RP, q, (1.5, 1.3), .024, n=16)
                r.uniform(size=2)
                to, long, limp, fr = TAILS[(i * 2 + sd) % len(TAILS)]
                if long: tail_of(k, g, n * to[0] + u * to[1] * (1 if sd else -1) + [0, .8 + to[2], 0], long, 90 + i * 2 + sd, '扎', 'b', tol=.0075, stiff=limp, fray=fr)
                else: k.rope(g, '扎', 'b', sides=4, tol=.0075)
        y += .375 + r.normal(0, .018)
        i += 1
    at_ = lambda y: np.array([np.interp(y, ys, mid[:, j]) for j in range(3)])
    hang_rig(k, 'b', 'hang', [at_(y) for y in (0, .75, 1.4, 2.0, 2.6, 3.2, 3.8, 4.4, 5.0, 5.55, 6.0)])


def ladder_iron(k):
    """崖上钉的铁梯，爬 4 米，正对镜头：一根根弯成门字的粗铁棍钉进石头里，锈得厉害。有一根叫石头砸弯了，有一根只剩一条腿还插着、整个转下来，有一根掉了，留两个锈眼，拿一截木棍架在两根铁钎上顶着。
    右边从顶上一只大铁环垂下来一根铁链给人拽。原点在梯子脚下，崖面在 z = 0，铁棍伸出来 17 厘米、往里插 25 厘米"""
    r = np.random.default_rng(503)
    k.cord('棍', .0190, kind=IRON, P=1.2, high=70, old=.5, tone=1.9); k.cord('环', .0065, kind=IRON, P=.6, high=32, old=.6); k.cord('扎', .0120, old=.7)
    N = 'a'

    def hole(x, y, sd, size=.21, deep=True):
        """石头上凿的一个眼：一圈鼓出来的石头"""
        q = k.rock((x, y, -.115), (size * r.uniform(.9, 1.2), size * r.uniform(.85, 1.1), .27), (0, 0, r.uniform(-20, 20)), N, 150, edge=.03, seed=sd, wane=.6, relief=.0035, soak=.3, moss=.4, facet=.014, tone=.60)
        return q.mortise(q.L / 2, 0, .024, .026, True, .12) if deep else q

    def staple(y, w=.42, out=.17, tilt=0.0, x=0.0, bend=None, roll=0.0, dip=0.0, seed=1):
        """门字的铁棍：两条腿插在石头里。bend = 当中叫石头砸下去、砸歪多少"""
        a, b = np.array([x - w / 2, y - tilt, 0]), np.array([x + w / 2, y + tilt, 0])
        f = np.array([0, -dip, out])
        c = .030
        u = unit(b - a)
        p = [a + [0, .008, -.25], a + [0, 0, .0], a + f * (1 - c / out), a + f + u * c]
        if bend: p += [a + f + u * (w * .34) + np.array(bend) * .55, a + f + u * (w * .52) + np.array(bend), a + f + u * (w * .70) + np.array(bend) * .5]
        else: p += [a + f + u * w * .5 + [0, r.normal(0, .004), r.normal(0, .004)]]
        p += [b + f - u * c, b + f * (1 - c / out), b + [0, 0, 0], b + [0, .006, -.25]]
        p = smooth(np.array(p), .014, .5)
        if roll:                                                           # 一条腿脱出来了：绕着还插着的那条腿转下去
            o, cs, sn = a, np.cos(roll), np.sin(roll)
            m = np.arange(len(p)) > 3
            d = p - o
            p = np.where(m[:, None], o + np.stack([cs * d[:, 0] - sn * d[:, 1], sn * d[:, 0] + cs * d[:, 1], d[:, 2]], 1), p)
        k.rope(p, '棍', N, sides=6, tol=.0032, far=.5)
        return a, b
    ROW = [(.34, {}), (.70, dict(tilt=.010)), (1.05, dict(tilt=-.014, x=.012)), (1.43, dict(bend=(.02, -.085, -.045))), (1.79, None), (2.13, dict(tilt=.018, x=-.014)), (2.50, dict(w=.40)), (2.86, dict(roll=-1.02)), (3.20, dict(tilt=-.008, x=.016)), (3.57, dict(dip=.035)), (3.92, dict(tilt=.012))]
    for i, (y, o) in enumerate(ROW):
        if o is None:                                                      # 掉了：两个空眼；上头又打了两根铁钎，架一截木棍
            hole(-.215, y - .03, 901, .24); hole(.215, y - .015, 902, .22)
            for x, dy in ((-.262, .055), (.255, .070)):
                k.rope(np.array([[x, y + dy + .01, -.22], [x, y + dy, .10], [x + .004, y + dy + .008, .150], [x + .006, y + dy + .045, .165]]), '棍', N, sides=6, tol=.003, scale=.78)
            w = k.wood((-.37, y + .085, .108), (.40, y + .102, .112), (0, 1, 0), .052, None, N, 170, (.8, 1, 1), kind=ROUND, wane=.13, facet=.0012, sa=.86, e0=AXED, x0=.02, e1=SNAPPED, x1=.05, seed=903, tone=1.05, warm=.4)
            w.shine(90, .39, .15, .9, .04).knot(.55, 70, .011).split(70, .1, .5, .006, .025, 2)
            for t, sd in ((.108, 1), (.655, 2)):
                q = w.loop(t, .0120, turns=2.3, start=r.uniform(0, 6), pitch=.026, n=14)
                tail_of(k, q, [0, 0, 1], r.uniform(.08, .30), 910 + sd, '扎', N, fray=2)
            continue
        a, b = staple(y, seed=i, **o)
        if i in (0, 3, 6, 9): hole((a if i % 2 else b)[0], (a if i % 2 else b)[1], 920 + i, .19, False)
        if 'roll' in o:
            hole(b[0], b[1], 930, .22)
    # 顶上的大环：一根粗铁钎打进石头，头上弯个眼，套着环；链子从环上垂下来，底下几环堆在地上
    c = np.array([.50, 3.68, 0.0])                                         # 打在崖沿底下三十来厘米，别高过台面
    hole(c[0], c[1], 940, .26, False)
    a = np.linspace(-pi / 2, 1.45 * pi, 14)
    ey = c + [0, 0, .115] + .036 * (np.cos(a)[:, None] * np.array([0, 0, 1.0]) + np.sin(a)[:, None] * np.array([0, 1.0, 0]))
    k.rope(join(smooth(np.array([c + [0, .01, -.25], c + [0, 0, .02], ey[0]]), .03), ey[1:]), '棍', N, sides=6, tol=.003)
    a = np.linspace(0, 2 * pi, 22)
    o = c + [0.0, -.062, .152]
    k.rope(o + .062 * (np.cos(a)[:, None] * np.array([.93, 0, .37]) + np.sin(a)[:, None] * np.array([0, 1.0, 0])), '棍', N, sides=6, tol=.0028, scale=.8, cap=(False, False))
    p = smooth(np.array([o + [0, -.062, 0], [.508, 3.0, .075], [.520, 2.0, .070], [.515, 1.0, .075], [.53, .16, .09], [.56, .018, .16], [.66, .015, .25], [.80, .015, .24]]), .02)
    chain(k, p, '环', N, link=.082, wide=.048, seed=7, sides=3, n=8, tol=.0022, hang=lambda c: .30 * np.sin(np.clip((o[1] - c[1]) / 3.6, 0, 1) * pi))


# ---------------- 栏杆 ----------------

def fence_rail(k):
    """穿横杆的木栏杆，4 米。三根砍方的桩，身上凿了通眼，劈开的长杆削尖了头从眼里穿过去：左边一格两根都在，上头那根压弯了；右边一格上头那根烂断了，
    左边半截从眼里耷拉下来，右边半截还插着一小段，当中那截栽在地上；底下那根早没了，眼空着。原点在正中地面上"""
    r = np.random.default_rng(504)
    k.cord('扎', .0140, old=.7)
    N = 'a'
    P = [((-1.80, -.42, .03), (-1.91, 1.20, -.03), .205, .190, ROTTEN, .06, 951, 1.0), ((.02, -.42, .0), (.11, 1.07, .05), .185, .195, SNAPPED, .12, 952, .90), ((1.74, -.42, -.02), (2.00, 1.33, .03), .220, .185, AXED, .07, 953, 1.05)]
    posts = []
    for i, (a, b, w, h, e, ex, sd, tone) in enumerate(P):
        p = k.wood(a, b, (0, 0, 1), w, h, N, 620, (1, 1, 1), kind=HEWN, edge=.018, wane=[.05, .09, .06][i], facet=.0050, sa=[.88, .96, .92][i], e1=e, x1=ex, rot=[.3, .1, 0][i], soak0=1, soak0l=.78, seed=sd, tone=tone)
        p.split([83, 97, 78][i], [.95, .5, .62][i], [1.62, .95, 1.30][i], [.012, .016, .010][i], .06, sd % 9).split([112, 66, 104][i], [.35, 1.05, 1.2][i], [.80, 1.5, 1.72][i], .009, .05, sd % 7).knot([.72, 1.18, .95][i], [70, 115, 92][i], .022)
        t = lambda y, p=p: (y - p.Oy) / p.Ty
        p.mortise(t(.86), -.012, .080, .042, True).mortise(t(.40), -.008, .076, .041, True)
        for y in (.86, .40): p.stain(90, t(y) - .09, t(y) - .32, r.uniform(-.03, .03), .022, .7)
        posts.append(p)
    pack(k, [((-1.60, .02, .19), (.38, .24, .28)), ((-2.03, -.03, .17), (.26, .16, .22))], N, 61, 140)
    pack(k, [((-.17, -.02, .17), (.24, .16, .20)), ((.24, .02, .19), (.36, .24, .28))], N, 62, 140)
    pack(k, [((2.00, .03, .19), (.40, .28, .30))], N, 63, 160)
    rail = lambda a, b, w, h, sd, f=330, up=(0, 1, 0), **kw: k.wood(a, b, up, w, h, N, f, (.5, 1, 1), **dict(dict(kind=HEWN, edge=.014, wane=.09, facet=.0040, e0=AXED, x0=.05, e1=AXED, x1=.05, seed=sd, sa=.9, sb=.9), **kw))
    a = rail((-2.06, .885, -.01), (.21, .845, .01), .078, .118, 961, bowb=-.02, bowa=-.075, twist=.25, tone=1.0, wava=.014)      # 上头那根：压弯了
    a.split(80, .3, 1.3, .012, .05, 1).split(100, 1.1, 2.0, .010, .05, 2).split(20, .5, 1.7, .009, .04, 3).knot(.95, 85, .020).knot(1.7, 30, .017).shine(0, 1.15, .7, .7, .06)
    b = rail((-2.24, .375, .00), (.30, .43, -.01), .074, .126, 962, bowa=-.02, twist=-.2, tone=.88, rot=.15)
    b.split(85, .1, 1.1, .011, .05, 4).split(95, 1.5, 2.4, .012, .05, 5).knot(.8, 100, .021).bite(100, 1.75, .16, .05, .05, 3)
    d = rail((-.04, .890, .020), (.66, .600, .10), .076, .112, 964, 300, e1=SNAPPED, x1=.24, tone=.82, rot=.45, sa=1, sb=1)      # 从眼里耷拉下来的那截
    d.split(85, .35, .75, .012, .05, 7)
    c = rail((1.50, .820, .03), (1.985, .872, -.01), .074, .112, 963, 240, e0=SNAPPED, x0=.22, tone=.80, rot=.45)               # 右头还插着的一小段
    c.split(80, .1, .4, .010, .05, 6)
    e = rail((.72, .050, .30), (1.60, .115, .52), .082, .112, 965, 300, e0=SNAPPED, x0=.22, e1=SNAPPED, x1=.16, tone=.75, rot=.6, soak=.45, sa=1, sb=1)      # 栽在地上那截
    e.split(88, .3, .75, .014, .05, 8)
    q = posts[1].loop((.985 - posts[1].Oy) / posts[1].Ty, .0140, turns=3.3, start=.4, pitch=.029, n=34)      # 当中那根桩顶上裂了，拿绳勒住
    tail_of(k, q, [.3, 0, 1], .46, 71, '扎', N, sides=5, tol=.0045, fray=3)


def fence_down(k):
    """整排倒了的木栏杆，朝镜头这边扑下来，占 4.5 米宽，最高 0.75 米。左边一根桩还有半个脚在土里，斜着歪在那儿；当中一根连根带泥拔出来，躺平了；右边一根齐地断了，上半截栽在旁边。
    长杆横七竖八，有一根一头还卡在歪桩的眼里翘着。原点在正中地面上"""
    r = np.random.default_rng(505)
    k.cord('扎', .0140, old=.8)
    N = 'a'
    post = lambda a, b, w, h, sd, f=560, up=(0, 1, 0), **kw: k.wood(a, b, up, w, h, N, f, (1, 1, 1), **dict(dict(kind=HEWN, edge=.020, wane=.07, facet=.0050, sa=.93, soak0=1, soak0l=.55, seed=sd), **kw))
    clods = lambda P, sd: [k.rock(at, sz, (r.uniform(-60, 60), r.uniform(-20, 20), r.uniform(-20, 20)), N, 120, seed=sd + j, wane=.9, soak=1.0, moss=.2, tone=.42, edge=.05) for j, (at, sz) in enumerate(P)]
    p1 = post((-1.62, -.32, -.20), (-2.12, .70, .34), .200, .190, 971, up=(0, .45, 1), e1=ROTTEN, x1=.07, tone=.95, rot=.15)
    p1.split(80, .5, .92, .015, .07, 1).split(116, .75, 1.2, .010, .06, 2).knot(.60, 95, .022).mortise(.70, 0, .076, .042, True).mortise(1.10, 0, .080, .043, True)
    clods([((-1.40, .01, .08), (.44, .22, .36)), ((-1.86, .00, -.18), (.34, .18, .30)), ((-1.62, .02, .20), (.26, .15, .22))], 981)
    p2 = post((-.52, .15, -.46), (.40, .085, .80), .195, .165, 972, e1=SNAPPED, x1=.13, tone=.88, rot=.3, soak=.25)
    p2.split(85, .6, 1.5, .018, .08, 3).split(60, .2, 1.1, .010, .06, 4).knot(1.05, 80, .022).mortise(.72, 0, .080, .046).mortise(1.20, .01, .082, .046)
    clods([((-.60, .17, -.54), (.38, .34, .36)), ((-.38, .08, -.48), (.30, .24, .28)), ((-.78, .05, -.40), (.28, .18, .26))], 984)      # 拔出来的根上裹着的泥
    st = post((1.58, -.35, -.30), (1.63, .17, -.27), .205, .170, 973, 340, up=(0, 0, 1), e1=SNAPPED, x1=.17, tone=.85, rot=.4)
    st.split(80, .2, .6, .014, .07, 5)
    p3 = post((1.42, .10, .10), (2.26, .125, .96), .200, .165, 974, 520, e0=SNAPPED, x0=.18, e1=AXED, x1=.05, tone=1.0, soak0l=.2, soak=.2)
    p3.split(85, .2, .9, .014, .07, 6).knot(.6, 100, .020).mortise(.42, 0, .080, .046).mortise(.86, 0, .080, .046)
    rail = lambda a, b, w, h, sd, f=330, up=(0, 1, 0), **kw: k.wood(a, b, up, w, h, N, f, (.5, 1, 1), **dict(dict(kind=HEWN, edge=.014, wane=.09, facet=.0040, e0=AXED, x0=.05, e1=AXED, x1=.05, seed=sd, sa=.9, sb=.9), **kw))
    t = 1.10                                                               # 一头卡在歪桩的眼里翘着，另一头扑在地上
    m = p1.at(t)
    a = rail(m + np.array([-.10, .025, -.012]), (.62, .050, .62), .080, .118, 991, bowa=.05, bowb=.02, twist=.3, tone=1.02)
    a.split(80, .3, 1.5, .012, .05, 1).split(100, 1.3, 2.3, .010, .05, 2).knot(1.2, 85, .021).knot(1.9, 40, .016)
    b = rail((-.92, .050, 1.02), (1.80, .245, .30), .120, .080, 992, twist=-.3, tone=.88, rot=.2, bowb=-.02)                        # 压在断桩上
    b.split(85, .2, 1.3, .012, .05, 3).split(98, 1.6, 2.7, .011, .05, 4).knot(.9, 100, .020).bite(20, 1.9, .15, .05, .05, 3)
    c = rail((.60, .060, .10), (1.36, .40, -.34), .108, .082, 993, 280, e0=ROTTEN, x0=.05, e1=SNAPPED, x1=.20, tone=.78, rot=.5)
    c.split(88, .2, .7, .012, .05, 5)
    d = rail((-1.66, .045, .80), (-.42, .055, 1.18), .112, .078, 994, 280, e1=SNAPPED, x1=.18, tone=.80, rot=.4, soak=.4)
    d.split(85, .4, 1.2, .012, .05, 6)
    q = a.loop(.42, .0140, turns=2.6, start=1.0, pitch=.032, n=18)                                                                # 原先勒在桩上的绳，断头拖在地上
    e = dangle(q[-1], [.5, -.3, .7], 1.15, n=18, stiff=.22, seed=81, wob=.08, floor=.016)
    k.rope(join(q, e), '扎', N, sides=5, tol=.0050)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.16, scale=.8, seed=82, floor=.010)


def fence_edge(k):
    """第一章崖边路那一屏的矮栏杆，两段，当中空着五米多。圆木桩、细长的小树杆子，最高 0.95 米。
    左段（_a，原点在当中那根桩脚下）三根桩、两道杆：上头那道是一根通长的，出了右桩就折了，皮还连着，断下来那截斜搭到地上；底下那道右半截是后来补的，没有眼，拿绳捆在桩前头。
    右段（_b，原点也在当中那根桩）只剩一道杆：左头断成一小截，断下来的那根靠在桩上；右头那根桩从眼上折了，只剩半截往外歪，杆就搁在剩下的半个眼里。
    摆在 x 96.0 和 106.2，两段当中正好空出 98.4 到 103.8"""
    r = np.random.default_rng(506)
    k.cord('扎', .0140, old=.75)
    k.origins = dict(a=(-5.1, 0, 0), b=(5.1, 0, 0))
    ax, bx = np.array([-5.1, 0, 0]), np.array([5.1, 0, 0])
    post = lambda o, a, b, w, piece, sd, **kw: k.wood(o + a, o + b, (0, 0, 1), w, None, piece, 600, (1, 1, 1), **dict(dict(kind=ROUND, wane=.10, facet=.0028, sa=.90, soak0=1, soak0l=.72, seed=sd), **kw))
    pole = lambda o, a, b, w, piece, sd, f=330, **kw: k.wood(o + a, o + b, (0, 1, 0), w, None, piece, f, (.5, 1, 1), **dict(dict(kind=ROUND, wane=.07, facet=.0022, e0=AXED, x0=.03, e1=AXED, x1=.03, seed=sd, sa=.86, wava=.012, wavb=.010), **kw))
    t = lambda p, y: (y - p.Oy) / p.Ty

    # 左段
    N = 'a'
    p1 = post(ax, (-2.83, -.42, .02), (-2.79, .90, -.02), .185, N, 1001, e1=ROTTEN, x1=.06, soak1=.8, soak1l=.12, tone=.95)
    p1.split(92, .45, 1.30, .018, .08, 1).split(128, .35, .95, .010, .05, 2).knot(.62, 58, .022)
    p2 = post(ax, (.03, -.42, .0), (-.05, .95, .03), .170, N, 1002, e1=AXED, x1=.05, la1=-.35, bowa=.018, tone=1.03, rot=.1)
    p2.split(75, .60, 1.36, .012, .06, 3).split(112, .25, .80, .009, .05, 4).knot(1.18, 118, .019).knot(.70, 40, .016)
    p3 = post(ax, (2.17, -.42, -.01), (2.26, .88, .04), .195, N, 1003, e1=ROTTEN, x1=.05, sa=.86, tone=.88, rot=.3, soak1=.8, soak1l=.16)
    p3.split(100, .30, 1.29, .021, .09, 5).split(62, .7, 1.25, .010, .06, 6).knot(.95, 128, .021)
    for p, ys in ((p1, (.725, .405)), (p2, (.745, .405)), (p3, (.755, .425))):
        for y in ys:
            p.mortise(t(p, y), 0, .062, .045, True).stain(90, t(p, y) - .07, t(p, y) - .30, r.uniform(-.03, .03), .020, .7)
    top = pole(ax, (-3.44, .715, -.005), (2.47, .765, .02), .092, N, 1011, 560, e1=SNAPPED, x1=.17, sa=.70, bowb=-.055, bowa=.02, wavb=.026, wava=.020, tone=1.02)      # 一根通长的小树杆子
    top.split(82, .2, 1.9, .009, .04, 1).split(98, 2.2, 4.1, .010, .04, 2).split(150, 3.4, 5.2, .008, .035, 3).knot(1.35, 70, .020).knot(2.55, 118, .017).knot(4.05, 60, .018).knot(4.95, 140, .015).shine(1, 3.4, .55, .6, .05)
    low = pole(ax, (-3.38, .392, .0), (.21, .415, -.01), .086, N, 1012, 400, sa=.80, bowb=.045, wavb=.020, tone=.86, rot=.2)
    low.split(88, .3, 1.5, .010, .04, 4).split(110, 1.9, 3.1, .009, .04, 5).knot(1.1, 95, .018).knot(2.35, 60, .017).bite(95, 2.0, .11, .03, .04, 3)
    new = pole(ax, (-.42, .470, .136), (2.52, .418, .018), .080, N, 1013, 380, sa=.82, bowb=-.055, wavb=.018, tone=1.12, rot=.0, soak=.1)                       # 后来补的
    new.split(100, .6, 1.9, .007, .03, 6).knot(.95, 80, .017).knot(1.75, 130, .015).knot(2.2, 45, .014)
    off = pole(ax, (2.40, .748, .035), (3.74, .034, .20), .066, N, 1014, 300, e0=SNAPPED, x0=.20, e1=ROTTEN, x1=.03, sa=.80, bowb=-.050, wavb=.016, tone=.92, rot=.15, soak1=1, soak1l=.25)      # 折下来那截
    off.split(85, .1, .8, .010, .04, 7).knot(.72, 75, .015)
    for j, (c, d, w) in enumerate((((2.34, .791, .012), (2.67, .640, .058), .021), ((2.37, .782, .042), (2.61, .666, .086), .016))):                # 没断透的皮，还连着
        k.wood(ax + c, ax + d, (0, 1, 0), w, .011, N, 70, (1, 1, 1), kind=BOARD, edge=.003, wane=.004, facet=.001, e0=SNAPPED, x0=.03, e1=SNAPPED, x1=.03, bowb=.014, seed=1021 + j, tone=1.15)
    q = crosslash(p2.at(t(p2, .463)), vec(p2), .078, new.at(.40), vec(new), .036, .0140, (2.4, 1.7), .029, n=18)
    tail_of(k, q, [.5, 0, 1], .40, 72, '扎', N, sides=5, tol=.0045, fray=3)
    pack(k, [(ax + (-2.62, .01, .15), (.34, .20, .26)), (ax + (-3.02, -.02, .13), (.22, .15, .18))], N, 71, 140)
    pack(k, [(ax + (-.17, .00, .14), (.26, .17, .22))], N, 72, 150)
    pack(k, [(ax + (2.36, .02, .14), (.36, .24, .28)), (ax + (2.02, -.02, .13), (.24, .15, .20)), (ax + (2.14, -.03, .24), (.18, .12, .15))], N, 73, 140)

    # 右段
    N = 'b'
    p4 = post(bx, (-2.255, -.42, .0), (-2.39, .82, .03), .190, N, 1004, e1=AXED, x1=.06, la1=.30, bowa=-.015, tone=.92, rot=.2)
    p4.split(85, .35, 1.20, .016, .08, 1).split(118, .55, 1.24, .010, .05, 2).knot(.78, 62, .021)
    p5 = post(bx, (-.03, -.42, .01), (.05, .90, -.02), .178, N, 1005, e1=ROTTEN, x1=.07, soak1=.8, soak1l=.14, tone=1.0)
    p5.split(96, .25, 1.10, .017, .08, 3).split(70, .75, 1.32, .011, .06, 4).knot(.58, 112, .020).knot(1.02, 48, .016)
    p6 = post(bx, (2.60, -.40, -.01), (2.845, .53, .03), .200, N, 1006, e1=SNAPPED, x1=.15, sa=.94, tone=.84, rot=.45, soak1=.6, soak1l=.2)
    p6.split(88, .35, .95, .022, .09, 5).split(60, .2, .7, .010, .06, 6).knot(.55, 120, .020)
    p4.mortise(t(p4, .655), 0, .062, .045, True).mortise(t(p4, .365), 0, .060, .044, True)
    p5.mortise(t(p5, .690), 0, .090, .046, True).mortise(t(p5, .375), 0, .060, .044, True)
    p6.mortise(t(p6, .470), 0, .085, .052, True)
    for p, y in ((p4, .655), (p4, .365), (p5, .690), (p5, .375)):
        p.stain(90, t(p, y) - .07, t(p, y) - .30, r.uniform(-.03, .03), .020, .7)
    one = pole(bx, (-2.80, .648, .01), (.24, .728, .0), .084, N, 1015, 380, e0=SNAPPED, x0=.18, sa=.84, bowb=-.045, wavb=.018, tone=.98)
    one.split(80, .3, 1.6, .010, .04, 1).split(104, 1.4, 2.7, .009, .04, 2).knot(1.05, 72, .018).knot(2.2, 125, .016).shine(1, 1.7, .5, .5, .05)
    two = pole(bx, (-.22, .660, .01), (2.98, .425, .02), .082, N, 1016, 400, sa=.84, bowb=-.075, bowa=.015, wavb=.020, tone=1.05)
    two.split(94, .4, 1.9, .010, .04, 3).split(76, 1.9, 3.0, .009, .04, 4).knot(.85, 118, .017).knot(1.9, 66, .018).knot(2.55, 100, .014)
    bit = pole(bx, (-.16, .378, .0), (.40, .345, .01), .078, N, 1017, 200, e1=SNAPPED, x1=.17, tone=.82, rot=.4)                               # 底下那道只剩眼里插着的一小截
    bit.split(90, .15, .5, .009, .04, 5)
    prop = pole(bx, (-3.16, .032, .21), (-2.40, .588, .125), .080, N, 1018, 300, e0=ROTTEN, x0=.03, e1=SNAPPED, x1=.20, sa=.95, tone=.86, rot=.25, soak0=1, soak0l=.3)      # 断下来的靠在桩上
    prop.split(84, .15, .8, .011, .04, 6).knot(.45, 110, .017)
    q = hitch(two.at(1.22), vec(two), .038, .0140, tail=.075)[::-1]                                                                            # 杆上还系着半截绳，不知道从前拴的什么
    tail_of(k, q, [.05, -1, .15], .50, 73, '扎', N, sides=5, tol=.0045, fray=4)
    pack(k, [(bx + (-2.08, .01, .15), (.32, .21, .26)), (bx + (-2.44, -.03, .12), (.22, .13, .18))], N, 74, 140)
    pack(k, [(bx + (.16, .01, .14), (.30, .19, .24)), (bx + (-.20, -.03, .12), (.20, .13, .17))], N, 75, 140)
    pack(k, [(bx + (2.46, .03, .10), (.34, .24, .28)), (bx + (2.86, -.02, .15), (.24, .15, .20)), (bx + (2.60, -.02, .22), (.20, .14, .17))], N, 76, 140)


SETS.update(zc_ladder_pole=ladder_pole, zc_ladder_rope=ladder_rope, zc_ladder_iron=ladder_iron, zc_fence_rail=fence_rail, zc_fence_down=fence_down, zc_fence_edge=fence_edge)
