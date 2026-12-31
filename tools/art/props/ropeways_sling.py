"""吊桥第二批：藤网桥、十六米长桥、断桥。尺寸规矩跟 ropeways.py 一样，用它的命令行出：ropeways.py zc_sling8"""
from ropeways import *


def wavy(s, step, r, much=1.0):
    """顺着 s 慢慢变的乱数：隔 step 米换一个，中间圆滑过去"""
    from scipy.interpolate import CubicSpline
    n = int(s[-1] / step) + 5
    return much * CubicSpline((np.arange(n) - 1) * step, np.clip(r.normal(0, 1, n), -1.8, 1.8))(s)


def length(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def twine(p, n, R, pitch=1.1, seed=1, loose=.3, start=0.0):
    """n 根绕着 p 这条线拧在一起：时紧时松，不是机器绞的。返回 n 条线"""
    r = np.random.default_rng(seed)
    p = np.asarray(p, float)
    s, T = length(p), unit(np.gradient(p, axis=0))
    N, v = np.zeros_like(p), unit(np.cross(T[0], [.13, .31, .94] if abs(T[0][2]) < .9 else [.9, .3, .1]))
    for i in range(len(p)):
        v = unit(v - T[i] * (v @ T[i]))
        N[i] = v
    B = np.cross(T, N)
    turn = start + 2 * pi * s / pitch + wavy(s, pitch * .8, r, .55)
    out = []
    for i in range(n):
        a = turn + 2 * pi * i / n + wavy(s, pitch * .7, r, .30)
        rad = R * (1.02 if n == 2 else 1.18 if n == 3 else 1.45) * (1 + loose * np.abs(wavy(s, pitch * .9, r)))
        out.append(p + (np.cos(a) * rad)[:, None] * N + (np.sin(a) * rad)[:, None] * B)
    return out


def stitch(top, bot, xs, Rt, Rb, q, seed=1, start_up=True, side=1):
    """一根细藤在上下两根中间来回穿：上头从前面翻过去，下头从后面兜上来，一趟一个样。top、bot 是 x → 那根的正中；xs 一个个折的地方"""
    r = np.random.default_rng(seed)
    p, up = [], start_up
    for i, x in enumerate(xs):
        c, a = (top(x), Rt + q) if up else (bot(x), Rb + q)
        f, e = np.array([0, 0, side * a]), np.array([.022, 0, 0])
        if up:
            p += [c - e * 1.4 + f * .9 + [0, -a * .5, 0], c - e * .4 + [0, a, 0], c + e * .4 - f + [0, 0, 0]]
            if r.random() < .55:                                           # 多绕一圈
                p += [c + e * .9 + [0, -a, 0], c + e * 1.4 + f, c + e * 2 + [0, a, 0], c + e * 2.5 - f]
        else:
            p += [c - e * 1.2 - f * .9 + [0, a * .5, 0], c + [0, -a, 0], c + e + f * .95]
            if r.random() < .35:
                p += [c + e * 1.5 + [0, a, 0], c + e * 2 - f, c + e * 2.6 + [0, -a, 0], c + e * 3.2 + f]
        if i + 1 < len(xs):                                                # 半道上有点弯；三根里有一根是松的，往下兜着
            d, slack = (bot if up else top)(xs[i + 1]), r.random() < .34
            for f_ in (.33, .68):
                p.append(p[-1] * 0 + (np.asarray(p[-1 if f_ < .5 else -2]) * (1 - f_) + d * f_) + [r.normal(0, .018), -(.085 if slack else .008) * r.uniform(.6, 1.3), side * r.normal(0, .02)])
        up = not up
    return smooth(np.array(p), .02)


def legs(p, lo, hi, a=.12, b=.88):
    """一条来回穿的细藤，拆成一根根斜着的腿；每根腿给一个函数：高低走到几成 → 那一点在哪"""
    f = np.array([(q[1] - lo(q[0])[1]) / max(hi(q[0])[1] - lo(q[0])[1], .05) for q in p])
    out, i = [], 0
    while i < len(p) - 1:
        if not a < f[i] < b:
            i += 1
            continue
        j = i
        while j < len(p) - 1 and a < f[j + 1] < b:
            j += 1
        if j - i > 3 and abs(f[j] - f[i]) > .5:
            g, q = (f[i:j + 1], p[i:j + 1]) if f[j] > f[i] else (f[i:j + 1][::-1], p[i:j + 1][::-1])
            g = np.maximum.accumulate(g)
            out.append(lambda t, g=g, q=q: np.array([np.interp(t, g, q[:, c]) for c in range(3)]))
        i = j + 1
    return out


def sling8(k):
    """藤网桥，跨 8 坠 0.35。没有板：五根老藤拧成一道窄窄的走道，底下横着别了几根树枝；两边的扶手藤拿细藤来回穿着，兜成一个槽，破了两处。
    左头拴在一截天生带杈的老树干和一个树桩上，右头绕在一块歪着的大石头上。原点在正中、两头路面那么高"""
    r = np.random.default_rng(808)
    k.cord('粗', .040, kind=VINE, P=3.6, old=.45, tone=.95); k.cord('中', .030, kind=VINE, P=3.0, old=.6); k.cord('细', .0175, kind=VINE, P=2.2, old=.4, tone=.9); k.cord('须', .0110, kind=VINE, P=1.6, old=.2, tone=.8)
    S, drop = 4.0, .35
    top = lambda x: -drop * (1 - np.minimum(np.abs(x) / S, 1) ** 2)
    # ---- 两头：左后是带杈的树干，左前是树桩；右后是歪着的大石头，右前是斜桩加石头；一边一根压边的圆木
    lb = k.wood((-4.84, -.60, -1.30), (-5.12, 1.28, -1.29), (0, 0, 1), .33, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.80, flare=.25, e1=SAWN, soak0=1, soak0l=.7, bowa=.05, wava=.02, seed=211, tone=.95)
    lb.split(80, .5, 1.7, .014, .08, 1).split(130, .9, 1.9, .010, .06, 2).knot(1.02, 70, .030).knot(1.45, 118, .020)
    b1 = k.wood((-5.05, 1.04, -1.29), (-5.66, 2.17, -1.42), (0, 0, 1), .215, None, 'a', 460, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.62, e0=SAWN, e1=SNAPPED, x1=.20, bowa=-.09, wava=.03, seed=212, tone=1.0)
    b1.split(70, .3, 1.0, .010, .05, 3).knot(.62, 95, .018)
    b2 = k.wood((-5.10, 1.08, -1.28), (-4.70, 1.93, -1.13), (0, 0, 1), .185, None, 'a', 360, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.70, e0=SAWN, e1=AXED, x1=.06, bowa=.07, seed=213, tone=.95)
    b2.split(100, .4, 1.1, .009, .05, 4)
    k.wood(b1.at(.66, -.05, .02), b1.at(.66, -.05, .02) + [.12, .22, .06], (0, 0, 1), .075, None, 'a', 130, (1, 1, 1), kind=ROUND, wane=.15, sa=.6, e1=SNAPPED, x1=.05, seed=214)
    lf = k.wood((-4.86, -.80, 1.26), (-5.02, .70, 1.33), (0, 0, 1), .36, None, 'a', 520, (1, 1, 1), kind=ROUND, wane=.13, facet=.0025, sa=.92, e1=ROTTEN, x1=.10, rot=.45, soak0=1, soak0l=.7, soak1=.9, soak1l=.2, seed=215, tone=.85)
    lf.split(85, .6, 1.8, .024, .12, 5).split(130, .3, 1.2, .012, .07, 6).split(40, .8, 1.7, .011, .06, 7).knot(.92, 62, .028)
    rb = k.rock((5.12, .02, -1.38), (1.34, 1.24, 1.12), (0, 8, 72), 'c', 520, edge=.060, seed=236, tone=.92, wane=.40, soak=0, moss=.8)   # 矮墩墩的一块崩石，埋着小半截；别瘦高、别立得像碑
    rf = k.wood((4.72, -.75, 1.25), (5.22, .84, 1.34), (0, 0, 1), .185, .180, 'c', 420, (1, 1, 1), kind=HEWN, edge=.018, wane=.06, facet=.0045, e1=ROTTEN, x1=.05, soak0=1, soak0l=.65, seed=216, tone=1.0)
    rf.split(75, .5, 1.7, .012, .06, 8).split(120, .9, 1.7, .009, .05, 9).knot(.98, 85, .020)
    pack(k, [((-5.38, -.32, 1.36), (.62, .56, .58)), ((-4.52, -.36, 1.42), (.44, .36, .46))], 'a', 21, 150)
    pack(k, [((-5.36, -.04, -1.16), (.44, .30, .36))], 'a', 22, 110)
    pack(k, [((5.38, -.30, 1.34), (.74, .52, .62)), ((4.60, -.42, 1.44), (.40, .34, .40)), ((4.98, -.52, 1.60), (.32, .26, .28))], 'c', 23, 150)
    logs = []
    for sx, w0, sd, pc in ((-1, .235, 217, 'a'), (1, .205, 218, 'c')):
        x = sx * 4.17
        g = k.wood((x + .02 * sx, -.085, -1.16), (x - .02 * sx, -.075, 1.24), (0, 1, 0), w0, None, pc, 300, (.7, 1, 1), kind=ROUND, wane=.10, facet=.002, sa=.93, e0=AXED, x0=.04, e1=AXED if sx < 0 else ROTTEN, x1=.05, lb1=.12, soak=.35, seed=sd, tone=.9)
        g.split(200 if sx < 0 else 330, 1.6, 2.6, .012, .08, 3).shine(90, 1.2, .5, .8, .10)
        logs.append(g)

    # ---- 走道：两对拧着的，当中一根粗的；到两头绕过压边的圆木
    xs = np.linspace(-4.17, 4.17, 140)
    ends = np.clip(np.abs(xs) / S, 0, 1)

    def strand(z0, spread, dy=0.0, much=.02, sd=1):
        rr = np.random.default_rng(sd)
        s = xs - xs[0]
        y = np.where(np.abs(xs) < 3.9, top(xs), np.interp(np.abs(xs), [3.9, 4.17], [top(3.9), .075])) - .042 + dy
        return np.stack([xs, y + wavy(s, .8, rr, much * .5) * (1 - ends ** 6), z0 * (1 + spread * ends ** 3) + wavy(s, .9, rr, much) * (1 - ends ** 6)], 1)

    def tie_down(p, cord, scale, sd, more=(1.2, 1.3)):
        """两头各在压边圆木上绕一圈多，剩一截头"""
        out = p
        for side, g, turns in ((0, logs[0], more[0]), (1, logs[1], more[1])):
            e = out[-1] if side else out[0]
            t = float(np.clip((e[2] - g.Oz) / g.Tz, .1, g.L - .1))
            Rc = k.cords[cord]['R'] * scale
            q = g.loop(t, Rc, turns=-turns if side else turns, start=pi / 2, pitch=Rc * 2.1 * (1 if sd % 2 else -1), n=28)      # 从圆木上头翻过去，往背着沟的那边绕下去
            d = dangle(q[-1], q[-1] - q[-2], r.uniform(.12, .5), n=6, stiff=.3, seed=sd * 3 + side, wob=.08)
            out = join(out[:-3], smooth(np.array([out[-4], q[0]]), .05)[1:], q, d) if side else join(d[::-1], q[::-1], smooth(np.array([q[0], out[3]]), .05)[1:], out[4:])
        return out
    pairs = [twine(strand(-.155, 1.3, sd=1), 2, .038, 1.9, 5, .35), twine(strand(.165, 1.2, sd=2), 2, .040, 1.65, 6, .35, 1.0)]
    lines = [(pairs[0][0], .92), (pairs[0][1], .85), (strand(.0, .2, .012, .04, 3), 1.05), (pairs[1][0], 1.0), (pairs[1][1], .90)]
    for i, (p, sc) in enumerate(lines):
        k.rope(tie_down(p, '粗', sc, i + 1), '粗', 'b', sides=6, tol=.005, far=.45, scale=sc, taper=(.45, .45), turn=26)
    mat = lambda z, dy=0.0: (lambda x: np.array([x, np.interp(x, xs, lines[0][0][:, 1] if z < 0 else lines[3][0][:, 1]) * .5 + (top(x) - .042) * .5 + dy, z * (1 + 1.25 * min(abs(x) / S, 1) ** 3)]))

    # ---- 横着别在底下的树枝，长短不齐，头上露出来
    for i, (x, l, w0) in enumerate([(-3.42, 1.25, .062), (-2.55, .92, .050), (-1.72, 1.10, .058), (-.62, .84, .046), (.34, 1.16, .060), (1.28, .90, .050), (2.36, 1.04, .055), (3.25, 1.30, .064)]):
        yaw, y = r.normal(0, .07), top(x) - .042 - .040 * 1.9 - w0 * .3
        o = r.uniform(-.06, .10)
        g = k.wood((x - yaw * l, y + r.normal(0, .012), -l / 2 + o), (x + yaw * l, y + r.normal(0, .012), l / 2 + o), (0, 1, 0), w0, None, 'b', 110, (.6, 1, 1), kind=ROUND, wane=.14, facet=.0015, sa=.8, e0=AXED, x0=.02, e1=[AXED, SNAPPED, AXED, AXED][i % 4], x1=.03, bowb=r.normal(0, .02), seed=240 + i, tone=r.uniform(.85, 1.15))
        if r.random() < .5: g.knot(l * .75, 60, .012)
        for z in (-.16, .17):                                              # 拿细藤扎在走道上
            if r.random() < .8:
                t = (z - g.Oz) / g.Tz
                c = g.at(t)
                a = r.uniform(0, 6) + np.linspace(0, 1.6 * 2 * pi, 18)
                h = .058
                ring = np.stack([c[0] + np.linspace(-.03, .03, 18), c[1] + .045 + (h + .035) * np.sin(a), c[2] + (.050 + .012) * np.cos(a)], 1)
                k.rope(join(smooth(ring, .02), dangle(ring[-1], ring[-1] - ring[-2], r.uniform(.05, .2), n=4, seed=300 + i, wob=.1)), '须', 'b', sides=4, tol=.006, scale=1.1)

    # ---- 扶手藤：后头两根拧着，从高高的树杈上下来，落到右边石头上；前头一根低的，松松垮垮
    def hand(X0, yl, zl, X1, yr, zr, ym, zm, sd, much=.012):
        x = np.linspace(X0, X1, 120)
        u, rr, s = x / max(abs(X0), abs(X1)), np.random.default_rng(sd), x - x[0]
        y = ym + (yr - yl) / 2 * u + ((yr + yl) / 2 - ym) * u ** 2
        z = np.sign(zm) * (abs(zm) + (np.where(x < 0, abs(zl), abs(zr)) - abs(zm)) * np.abs(u) ** 2.4)
        f = 1 - np.abs(u) ** 8
        return np.stack([x, y + wavy(s, .7, rr, much) * f, z + wavy(s, .8, rr, much) * f], 1)
    grab = [rb.loop(.66 + .11 * i, .030, turns=1.55 + .4 * i, start=pi * (.78 if i else .72), pitch=.07 * (1 if i else -1), n=34) for i in (0, 1)]
    e = grab[0][0]
    back = hand(-4.98, 1.36, -1.20, e[0] - .06, e[1] + .02, e[2], top(0) + .97, -.60, 11)
    front = hand(-4.86, .42, 1.22, 4.96, .56, 1.24, top(0) + .47, .56, 12, .018)
    hb = lambda x: np.array([x, np.interp(x, back[:, 0], back[:, 1]), np.interp(x, back[:, 0], back[:, 2])])
    hf = lambda x: np.array([x, np.interp(x, front[:, 0], front[:, 1]), np.interp(x, front[:, 0], front[:, 2])])
    two = twine(back, 2, .031, 1.45, 9, .35)
    for i, p in enumerate(two):
        t0 = (1.22 + .07 * i - lb.Oy) / lb.Ty
        l = lb.loop(t0, .030, turns=2.2 + .5 * i, start=pi * .35 + i, pitch=-.062, n=30, tip=.022 - .040 * i)
        c = grab[i]
        p = join(dangle(l[-1], l[-1] - l[-2], .55 + .4 * i, n=9, stiff=.25, seed=20 + i, wob=.08)[::-1], l[::-1], smooth(np.array([l[0], (l[0] + p[6]) / 2 + [0, .01, 0], p[6]]), .05)[1:], p[7:-7], smooth(np.array([p[-7], (p[-7] + c[0]) / 2 + [0, -.01, 0], c[0]]), .05), c, dangle(c[-1], c[-1] - c[-2], .35 + .3 * i, n=8, stiff=.25, seed=24 + i, wob=.08))
        k.rope(p, '中', 'b', sides=6, tol=.0028, scale=1.0 - .1 * i, taper=(.4, .4), turn=26)
    l = lf.loop((.40 - lf.Oy) / lf.Ty, .038, turns=2.4, start=pi * .5, pitch=-.074, n=30, tip=.030)
    c = rf.loop((.55 - rf.Oy) / rf.Ty, .038, turns=2.6, start=pi * .5, pitch=.070, n=30, tip=-.026)
    p = join(dangle(l[-1], l[-1] - l[-2], .5, n=8, stiff=.25, seed=31, wob=.08)[::-1], l[::-1], smooth(np.array([l[0], front[5]]), .05)[1:], front[6:-6], smooth(np.array([front[-6], c[0]]), .05), c, dangle(c[-1], c[-1] - c[-2], .62, n=9, stiff=.25, seed=32, wob=.08))
    k.rope(p, '粗', 'b', sides=6, tol=.004, scale=.92, taper=(.45, .40), turn=26)
    # ---- 细藤来回穿成网：后头一片，正中偏右破了；前头一片低的，左边破了
    lo_b, lo_f = mat(-.20, -.005), mat(.205, -.005)
    q = k.cords['细']['R']

    def zig(x0, x1, step, sd):
        rr, out, x = np.random.default_rng(sd), [x0], x0
        while x < x1 - step * .6:
            x += step * rr.choice([.42, .75, 1.0, 1.25, 1.75], p=[.2, .22, .22, .2, .16]) * rr.uniform(.9, 1.1)
            out.append(min(x, x1))
        return out
    net = []
    for (x0, x1, st, sd, up) in ((-3.95, .82, .43, 41, True), (1.95, 3.98, .42, 42, False)):
        p = stitch(hb, lo_b, zig(x0, x1, st, sd), .058, .075, q, sd, up, 1)
        net.append(legs(p, lo_b, hb))
        e = dangle(p[-1], p[-1] - p[-2], .42 if x1 < 2 else .12, n=8, stiff=.2, seed=sd, wob=.1)
        b = dangle(p[0], p[0] - p[1], .15 if x0 < 0 else .5, n=7, stiff=.2, seed=sd + 5, wob=.1)
        k.rope(join(b[::-1], p, e), '细', 'b', sides=5, tol=.0065, far=.35, taper=(.6, .6))
    for (x0, x1, st, sd, up) in ((-3.75, -2.70, .46, 43, True), (-1.35, 3.70, .52, 44, False)):
        p = stitch(hf, lo_f, zig(x0, x1, st, sd), .038, .078, q, sd, up, 1)
        e = dangle(p[-1], p[-1] - p[-2], .30, n=7, stiff=.2, seed=sd, wob=.1)
        b = dangle(p[0], p[0] - p[1], .36, n=7, stiff=.2, seed=sd + 5, wob=.1)
        k.rope(join(b[::-1], p, e), '细', 'b', sides=5, tol=.0065, far=.35, scale=.95, taper=(.6, .6))
    # 网中间扎的几道：一小截藤把挨着的两根腿拢到一块儿，网才不散
    n = 0
    for L_ in net:
        for i in range(len(L_) - 1):
            f_ = r.uniform(.34, .62)
            a, b = L_[i](f_), L_[i + 1](f_ + r.uniform(-.06, .06))
            if np.linalg.norm(a - b) > .52 or r.random() < .42:
                continue
            u = unit(b - a)
            p = join(coil(a, [.2 * u[0], 1, 0], q * 1.9, 1.4, .034, n=8), sag(a + u * q * 2, b - u * q * 2, .022, n=8), coil(b, [-.2 * u[0], 1, 0], q * 1.9, 1.4, .034, n=8))
            k.rope(join(smooth(p, .022), dangle(p[-1], [.3, -1, .2], r.uniform(.05, .20), n=5, seed=80 + n, wob=.1)), '须', 'b', sides=4, tol=.006, scale=1.25)
            n += 1
    # 破口上耷拉着的，桥肚子底下垂着的须
    for x, l_, sd in ((1.12, .55, 1), (1.62, .30, 2)):
        p = coil(hb(x), [1, 0, 0], .058 + q, 1.4, .04, start=pi, n=9)
        k.rope(join(p, dangle(p[-1], [.2, -1, 0], l_, n=9, stiff=.3, seed=sd, wob=.09)), '细', 'b', sides=5, tol=.0065, taper=(1, .55))
    for i, (x, z, l_) in enumerate([(-2.95, .20, .55), (-2.2, .1, .32), (-1.12, .22, .95), (-.25, -.1, .42), (.72, .2, .30), (1.62, .21, .78), (2.02, 0, .35), (2.85, .2, .50)]):
        c = np.array([x, top(x) - .10, z])
        k.rope(dangle(c + [0, .05, 0], [r.uniform(-.8, .8), -.6, r.uniform(0, .5)], l_, n=9, stiff=.22, seed=60 + i, wob=.13), '须', 'b', sides=4, tol=.006, taper=(1.3, .55), scale=r.uniform(.95, 1.35))
    span_rig(k, 'b', 4.17, lambda x: top(x) - .042, [('railb', -1, hb, -4.98, 4.98, 7), ('railf', 1, hf, -4.86, 4.96, 7)], 8)


# ---------------- 补了又补的长桥 ----------------

def spliced(k, a, da, b, db, ca, cb, piece, seed=1, sides=6):
    """两根绳接在一块儿：a 那根的头绕在 b 上，b 那根的头绕在 a 上，各剩一截短须（渔人结）。a、b 是接头两边各自吃劲的地方，da、db 朝接头那边"""
    r = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    u, l = unit(b - a), np.linalg.norm(b - a)
    Ra, Rb = k.cords[ca]['R'], k.cords[cb]['R']
    s = unit(np.cross(u, [0, 0, 1.0]))
    out = []
    for p0, d, sg, R0, R1, cd, side in ((a, u, 1, Ra, Rb, ca, s), (b, -u, -1, Rb, Ra, cb, -s)):
        lay = R0 * .95                                                    # 两根并着走，各偏一点
        e = p0 + d * l * .80
        q = coil(p0 + d * l * .86, d, R0 + R1 + .002, 2.4, R0 * 2.05, start=.25, n=12, up=side)
        run = smooth(np.array([p0, p0 + d * l * .22 + side * lay * .6, p0 + d * l * .55 + side * lay, q[0]]), .03)
        t = dangle(q[-1], unit(q[-1] - q[-2] + side * .02), r.uniform(.10, .17), n=6, stiff=.2, seed=seed + sg, wob=.05)
        out.append(join(run, q, t))
    return out


def sling16(k):
    """跨 16 坠 0.9，补了又补的长桥。左头两根粗杆子交着架成个叉，人从叉底下走过去，后头那根扶手绳从叉尖上斜着扫下来；右头一根大木头横埋在路上，绳子都绕在它身上，前头两个树桩挡着它。
    板子是哪儿有就拿哪儿的：左边老桥板，接着平放一扇门，再几块老板，一排细圆棍，当中空着两米只顺着搭了一块长板，然后是拆船下来的弯板，右边又是老桥板。
    前头的扶手绳断了：左半截的断头垂到桥底下两米，右半截掉在板上。原点在桥正中、两头路面那么高"""
    r = np.random.default_rng(1611)
    RC, RH, RV = .050, .032, .0215
    k.cord('底', RC, old=.65); k.cord('扶', RH, old=.75); k.cord('吊', RV, old=.8); k.cord('扎', .0125)
    S, drop = 8.0, .90
    top = lambda x: -drop * (1 - (x / S) ** 2)
    zc = lambda x: .56 + .58 * np.abs(x / S) ** 4
    foot = lambda out: (lambda x: np.array([x, top(x) - .055 - RC, out * zc(x)]))
    # ---- 两头
    lf = k.wood((-8.62, -.72, 1.50), (-9.32, 2.98, -.32), (1, 0, 0), .250, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.74, e0=SAWN, e1=AXED, x1=.07, soak0=1, soak0l=.7, bowa=.05, wava=.02, seed=311, tone=.95)
    lf.split(100, .8, 2.6, .013, .08, 1).split(60, 2.0, 3.6, .010, .06, 2).split(150, .3, 1.4, .010, .06, 3).knot(1.42, 80, .027).knot(2.35, 120, .019).groove(.80, .13, .009)
    lb = k.wood((-9.64, -.72, -1.50), (-9.34, 2.72, .36), (1, 0, 0), .215, None, 'a', 460, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.72, e0=SAWN, e1=SNAPPED, x1=.14, soak0=1, soak0l=.6, bowa=-.035, wava=.025, seed=312, tone=1.02)
    lb.split(80, .5, 2.2, .012, .07, 4).split(30, 1.8, 3.4, .009, .05, 5).knot(1.05, 100, .022).knot(2.0, 60, .018).groove(.80, .13, .009)
    pack(k, [((-9.02, -.36, 1.44), (.72, .50, .50)), ((-8.24, -.42, 1.40), (.48, .40, .46)), ((-8.62, -.52, 1.72), (.34, .24, .28))], 'a', 31, 150)
    pack(k, [((-9.30, -.06, -1.36), (.46, .32, .38)), ((-9.98, -.05, -1.24), (.40, .28, .34))], 'a', 32, 110)
    big = k.wood((8.93, -.235, -1.62), (9.01, -.215, 1.68), (0, 1, 0), .430, None, 'c', 1000, (.8, 1, 1), kind=ROUND, wane=.10, facet=.0025, sa=.93, e0=SAWN, e1=ROTTEN, x1=.07, lb1=.10, rot=.30, soak=.45, seed=313, tone=.88)
    big.split(100, 1.6, 3.7, .022, .13, 1).split(200, 2.2, 3.5, .016, .10, 2).split(330, 2.5, 3.6, .012, .08, 3).knot(2.62, 150, .034).groove(.52, .13, .012).groove(2.80, .16, .014)
    pf = k.wood((8.42, -.85, 1.31), (8.50, .43, 1.37), (0, 0, 1), .275, None, 'c', 520, (1, 1, 1), kind=ROUND, wane=.13, facet=.0025, sa=.93, e1=SNAPPED, x1=.16, rot=.2, soak0=1, soak0l=.7, seed=314, tone=.90)
    pf.split(80, .3, 1.5, .020, .10, 4).split(130, .6, 1.5, .011, .07, 5).knot(.88, 60, .026)
    pb = k.wood((8.44, -.70, -1.31), (8.74, 1.36, -1.36), (0, 0, 1), .235, None, 'c', 400, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.86, e1=ROTTEN, x1=.07, soak0=1, soak0l=.6, bowa=.03, seed=315, tone=1.0)
    pb.split(95, .9, 2.3, .015, .08, 6).split(55, .4, 1.5, .009, .05, 7).knot(1.32, 110, .022).groove(1.76, .11, .009)
    pack(k, [((8.72, -.40, 1.62), (.56, .42, .40)), ((8.14, -.46, 1.38), (.40, .32, .42)), ((9.42, -.30, 1.46), (.66, .56, .52))], 'c', 33, 150)
    pack(k, [((8.70, -.06, -1.52), (.38, .26, .32)), ((9.40, -.08, -1.30), (.52, .32, .42))], 'c', 34, 110)

    # ---- 板
    front, back, planks = [], [], []

    def board(x0, wd, ev, i, kind='b', z=None, **more):
        c = x0 + wd / 2
        h = r.uniform(.042, .074)
        roll, yaw = r.normal(0, .038), r.normal(0, .034)
        if ev == 'tilt': roll = -.17
        sl = 2 * drop * c / S ** 2 + roll
        up = np.array([-np.sin(sl), np.cos(sl), 0])
        lz = zc(c) + r.uniform(.12, .27)
        z0, z1 = (-lz + r.normal(0, .035), lz + r.normal(0, .06)) if z is None else z
        end, ex = (SAWN, 0) if r.random() < .55 else (AXED, .02)
        if ev == 'snap': end, ex, z1 = SNAPPED, .17, z1 - .05
        y = foot(1)(c)[1] + RC
        kw = dict(e0=int(r.choice([SAWN, AXED, ROTTEN])), x0=.02, e1=end, x1=ex, la1=r.normal(0, .07), lb1=r.normal(0, .10), twist=r.normal(0, .035), bowb=r.normal(-.008, .010), bowa=r.normal(0, .010),
                  tone=r.uniform(.70, 1.12), soak1=r.uniform(.4, .9), soak1l=r.uniform(.06, .22), soak0=.8, soak0l=.2, rot=r.choice([0, 0, .15, .35]), seed=600 + i, pitha=r.uniform(-.06, .06), pithb=r.uniform(-.12, .03), warm=r.uniform(0, .5))
        if kind == 'h':
            R = wd / 2
            kw.update(more)
            p = k.wood((c - yaw * lz, y + .042 - .3 * .8 * R, z0), (c + yaw * lz, y + .042 - .3 * .8 * R, z1), up, wd, .8 * wd, 'b', 210, (.36, 1, 1), kind=HALF, wane=.07, edge=.012, facet=.0015, **kw)
        elif kind == 'r':
            kw.update(dict(sa=r.uniform(.72, .95), x0=.02, x1=.03, e0=AXED, e1=int(r.choice([AXED, AXED, SNAPPED])), bowb=r.normal(0, .012), bowa=r.normal(0, .012)), **more)
            p = k.wood((c - yaw * .3, y + wd / 2 - .004, z0), (c + yaw * .3, y + wd / 2 - .004, z1), up, wd, None, 'b', 64, (.30, 1, 1), kind=ROUND, wane=.13, facet=.0012, **kw)
        else:
            f = 116 if end != SNAPPED and ev != 'bite' else 220
            kw.update(dict(cup=r.normal(.003, .007), wane=r.uniform(.008, .022), edge=r.uniform(.008, .016)), **more)
            p = k.wood((c - yaw * lz, y + h / 2, z0), (c + yaw * lz, y + h / 2, z1), up, wd, h, 'b', f, (.36, 1, 1), **kw)
        if kind != 'r': fit(r, p)
        elif r.random() < .5: p.knot(r.uniform(.6, .95) * p.L, 90 + r.uniform(-60, 60), r.uniform(.010, .015))
        if ev == 'split': p.split(97, .35 * p.L, p.L + .5, .016, .075, 7)
        if ev == 'bite': p.bite(160, p.L * .92, .17, .07, .06, 5)
        way = dict(split='cross', tilt='left').get(ev, 'over' if kind == 'r' else None)
        e = wd / 2 * .96
        front.append((c - e, c + e, p, way)); back.append((c - e, c + e, p, ('over' if r.random() < .5 else 'under') if kind == 'r' else None))
        planks.append(p)
        return p

    def lay(x0, x1, row, i0):
        """一段：row = [(多宽, 出什么事, 什么板)…]，缝匀着分，正好铺满"""
        g = (x1 - x0 - sum(w for w, *_ in row)) / max(len(row) - 1, 1)
        x = x0
        for j, (w, ev, kd) in enumerate(row):
            if ev != 'gone':
                board(x, w, ev, i0 + j, kd)
            x += w + g
    lay(-7.70, -5.36, [(.27, '', 'b'), (.21, '', 'b'), (.31, 'split', 'b'), (.19, '', 'h'), (.25, '', 'b'), (.30, 'snap', 'b'), (.20, '', 'b'), (.25, '', 'b')], 0)
    # 一扇门：三块板，两道横档朝上，合页拆走了，剩两道锈印和一排钉子眼；门闩的眼还在
    for j, (x, w) in enumerate(((-5.31, .37), (-4.935, .33), (-4.60, .385))):
        p = board(x, w - .008, '', 20 + j, z=(-.98 + r.normal(0, .006), 1.02 + r.normal(0, .006)), e0=SAWN, e1=SAWN, tone=.80 + .05 * j, warm=.45, bowa=0, bowb=0, twist=0, wane=.006, edge=.006, cup=.004, rot=.2)
        for z in (-.60, .56):                                              # 锈印
            t = z - p.Oz
            for c in (-.11, .02, .12):
                p.nail(90, t + r.normal(0, .008), c, .010, -.003)
            p.stain(90, t - .035, t + .035, 0, w * .75, .55)
        if j == 2: p.hole(1.02, .06, .028).shine(90, 1.02, .10, .9, .12)
    ref = [planks[-3], planks[-1]]
    for j, (z, sd) in enumerate(((-.36, 1), (.33, 2))):                   # 横档
        a, b = (q.at(z - q.Oz, 0, q.hb)[1] + .021 for q in ref)
        x0, x1 = -5.25 + .02 * j, -4.27 + .03 * j
        q = k.wood((x0, a, z), (x1, b, z + .015 * (1 - 2 * j)), (0, 1, 0), .115, .042, 'b', 170, (.42, 1, 1), e0=SAWN, e1=SAWN if j else SNAPPED, x1=0 if j else .05, wane=.008, edge=.010, tone=.86, warm=.4, seed=640 + j)
        for c in (.12, .30, .50, .70, .88):
            q.nail(90, c * q.L, r.normal(0, .02), .011, .004)
        q.stain(90, .1, .3, .02, .015, .8).split(84, .5, 1.2, .006, .03, 3).shine(90, .5, .4, .8, .07)
    lay(-4.15, -2.42, [(.25, '', 'b'), (.29, 'bite', 'b'), (.21, '', 'b'), (.27, '', 'b'), (.18, '', 'h'), (.24, '', 'b')], 30)
    lay(-2.37, -.98, [(w, '', 'r') for w in (.085, .070, .095, .062, .080, .075, .100, .066, .088, .072, .092, .078, .064, .086, .074)], 40)
    # 拆船下来的弯板：一块压着一块的边，两头翘，满是铆钉眼，刷过黑油
    x = 1.36
    for j, w in enumerate((.36, .40, .34, .38)):
        p = board(x, w, '', 60 + j, z=(-.93 + r.normal(0, .04), .98 + (.0, .16, -.10, .07)[j]), e0=SAWN, e1=[AXED, SAWN, ROTTEN, SAWN][j], x1=.03, bowb=-.075, bowa=.02 * (-1) ** j, tone=.56 + .05 * j, warm=.1, wane=.012, cup=-.006, la1=(-.30, .12, .24, -.18)[j], rot=.15)
        for t in np.arange(.10, p.L - .05, .17):
            for c in (-w / 2 + .035, w / 2 - .035):
                p.nail(90, t + r.normal(0, .006), c, .009, .003)
        x += w + .012
    lay(2.96, 7.70, [(.25, '', 'b'), (.31, '', 'b'), (.22, 'gone', 'b'), (.28, '', 'b'), (.19, '', 'h'), (.29, '', 'b'), (.24, 'tilt', 'b'), (.27, '', 'b'), (.21, '', 'b'), (.33, 'split', 'b'), (.25, 'gone', 'b'), (.20, '', 'b'), (.29, 'snap', 'b'), (.23, '', 'b'), (.27, '', 'h'), (.21, '', 'b'), (.30, '', 'b')], 70)
    # 当中空着的两米：顺着搭一块长板，一头拿绳勒在圆棍上，一头压在船板上
    y = lambda q, x_: q.at(.92 - q.Oz * 0, 0, 0)[1]
    ya, yb = top(-1.05) + .115, top(1.62) + .085
    lone = plank_x(k, -1.20, 1.74, -.05, .365, .058, 650, 'b', y=(ya, yb), faces=520, dip=-.018, e0=AXED, x0=.03, e1=SNAPPED, x1=.10, twist=.05, tone=.98, warm=.35, wane=.02)
    lone.shine(90, lone.L * .5, 1.2, .95, .14).split(97, .9, 2.4, .012, .06, 5).bite(20, 1.25, .15, .05, .06, 4)
    for t, sd in ((.16, 1), (.30, 2)):                                     # 勒在圆棍上的两道
        c = lone.at(t)
        w_ = np.linspace(0, 2.3, 44) * 2 * pi
        ring = np.stack([c[0] + np.linspace(-.03, .03, 44), c[1] - .045 + .092 * np.sign(np.cos(w_)) * np.abs(np.cos(w_)) ** .6, c[2] + .208 * np.sign(np.sin(w_)) * np.abs(np.sin(w_)) ** .8], 1)
        k.rope(join(smooth(ring[::2], .02), dangle(ring[-1], ring[-1] - ring[-2], .2, n=6, seed=sd + 40, wob=.06)), '扎', 'b', sides=4, tol=.005)

    # ---- 底绳
    xs = np.linspace(-8.0, 8.0, 141)
    for out, leg in ((1, lf), (-1, lb)):
        mid = np.array([foot(out)(v) for v in xs])
        l = leg.loop((-.05 - leg.Oy) / leg.Ty, RC, turns=2.7, start=(0 if out > 0 else 0) + pi * (1.0 if out > 0 else 0.0), pitch=-RC * 2.02, n=34)
        l = l if np.linalg.norm(l[0] - mid[0]) < np.linalg.norm(l[-1] - mid[0]) else l[::-1]
        t0 = out * 1.14 - big.Oz
        q = big.loop(t0 / big.Tz, RC, turns=-2.6, start=pi / 2, pitch=RC * 2.05 * out, n=34)
        lead = smooth(np.array([l[0], (l[0] + mid[1]) / 2 + [0, -.015, 0], mid[1], mid[4]]), .03)
        tailr = smooth(np.array([mid[-5], mid[-1], q[0] + [-.30, -.035, 0], q[0]]), .03)
        k.rope(join(l[::-1], lead[1:], mid[5:-5], tailr, q), '底', 'b', sides=6, tol=.0095, far=.7)
        for e, d, s in ((l[-1], l[-1] - l[-2], 1), (q[-1], q[-1] - q[-2], 2)):
            t = dangle(e, d, (.40, .55)[out > 0], n=8, stiff=.35, seed=s + 5 * (out > 0), wob=.04, floor=-.55)
            pc = 'a' if s == 1 else 'c'
            k.rope(t, '底', pc, sides=6, tol=.004)
            k.fray(t[-1], t[-1] - t[-2], '吊', pc, n=4, long=.24, scale=.95, seed=s * 7 + out, floor=-.58)
    lace(k, front, foot(1), RC, 1, 'b', sides=4, tol=.009, seed=13)
    lace(k, back, foot(-1), RC, -1, 'b', sides=3, tol=.019, seed=14, mix=(.22, .18, .18, .0, .42))
    # 空着的那一截底绳磨伤了，拿细绳密密缠了一段
    c = np.array([foot(1)(v) for v in np.linspace(-.10, .42, 30)])
    w_ = np.linspace(0, 15.5, 15 * 9)
    m = np.stack([np.interp(np.linspace(0, 1, len(w_)), np.linspace(0, 1, 30), c[:, i]) for i in range(3)], 1)
    p = m + (RC + .010) * np.stack([0 * w_, np.cos(w_ * 2 * pi), np.sin(w_ * 2 * pi)], 1)
    k.rope(join(p, dangle(p[-1], p[-1] - p[-2], .30, n=8, seed=77, wob=.07)), '扎', 'b', sides=3, tol=.009)

    # ---- 叉口上勒的
    da, db = np.array([lf.Tx, lf.Ty, lf.Tz]), np.array([lb.Tx, lb.Ty, lb.Tz])
    ta, tb = (0 - lf.Oz) / lf.Tz, (0 - lb.Oz) / lb.Tz
    best = min(((np.linalg.norm(lf.at(u) - lb.at(v)), u, v) for u in np.linspace(ta - .5, ta + .5, 41) for v in np.linspace(tb - .5, tb + .5, 41)))
    ca, cb = lf.at(best[1]), lb.at(best[2])
    x_ = crosslash(ca, da, lf.ha * .80, cb, db, lb.ha * .80, RH, (3.3, 3.3))
    t = dangle(x_[-1], unit(x_[-1] - (ca + cb) / 2) + [.2, -.8, .2], .85, n=12, stiff=.15, seed=7, wob=.05)
    k.rope(join(x_, t), '扶', 'a', sides=5, tol=.0075)
    k.fray(t[-1], t[-1] - t[-2], '扎', 'a', n=4, long=.2, scale=.95, seed=8)

    # ---- 后头的扶手绳：从叉尖上扫下来，在右半边接过一回，收在右头高的那根桩上
    KEY = [(-6.35, .97, -.70), (-4.75, .47, -.64), (-3.1, .22, -.62), (-1.5, .10, -.62), (.3, .065, -.62), (2.0, .14, -.62), (3.75, .30, -.63), (5.3, .51, -.67), (6.9, .79, -.86)]
    keys = [np.array([x, y + r.normal(0, .008), z]) for x, y, z in KEY]
    s0 = girdle([(ca, lf.ha * .78), (cb, lb.ha * .78)], [0, 1, 0], RH, 2.6, start=(.3, 0, -1), n=22) + [0, .26, 0]
    s0 = s0[::-1] if s0[0][0] < s0[-1][0] else s0
    q = pb.loop((1.02 - pb.Oy) / pb.Ty, RH, turns=3.7, start=pi, pitch=RH * 2.02, n=34)
    q = q if q[0][0] < q[17][0] else pb.loop((1.02 - pb.Oy) / pb.Ty, RH, turns=-3.7, start=pi, pitch=RH * 2.02, n=34)
    j0, j1, q0_ = np.array([2.62, .185, -.622]), np.array([3.12, .232, -.625]), q[0]     # 接头；q0_ 是绕上右头那根桩的地方
    A = join(s0[::-1], sag(s0[0], keys[0], .10, 18), *[sag(a, b, .016 * np.linalg.norm(b - a) * r.uniform(.6, 1.5), 14) for a, b in zip(keys[:5], keys[1:6])], sag(keys[5], j0, .008, 6))
    B = join(sag(j1, keys[6], .008, 6), *[sag(a, b, .016 * np.linalg.norm(b - a) * r.uniform(.6, 1.5), 14) for a, b in zip(keys[6:8], keys[7:9])], sag(keys[8], q[0], .02, 12), q)
    na, nb = spliced(k, j0, None, j1, None, '扶', '扶', 'b', 5)
    k.rope(join(A, na), '扶', 'b', sides=5, tol=.0070, far=.6)
    k.rope(join(nb[::-1], B), '扶', 'b', sides=5, tol=.0070, far=.6, scale=1.06)
    for t, sd in ((na, 8), (nb, 9)): k.fray(t[-1], t[-1] - t[-2], '扎', 'b', n=4, long=.11, spread=.35, scale=1.05, seed=sd)                      # 接头两边剩的短须散着
    for e, d, pc, l, sd in ((s0[-1], s0[-1] - s0[-2], 'a', .5, 3), (q[-1], q[-1] - q[-2], 'c', .6, 4)):
        t = dangle(e, d, l, n=9, stiff=.2, seed=sd, wob=.05)
        k.rope(t, '扶', pc, sides=5, tol=.0045)
        k.fray(t[-1], t[-1] - t[-2], '扎', pc, n=3, long=.18, scale=.95, seed=sd + 5)

    def hangers(line, out, xs_, broken, sides):
        for j, kx in enumerate(xs_):
            a, b = line(kx), foot(out)(kx + r.uniform(-.06, .06))
            up = hitch(a, line(kx + .05) - line(kx - .05), RH, RV, tail=r.uniform(.05, .11), lean=r.uniform(-1, 1))
            if j in broken:
                t = dangle(up[0], [.1, -1, 0], broken[j], n=9, seed=130 + j, wob=.05)
                k.rope(join(t[::-1], up), '吊', 'b', sides=sides, tol=.0044, bend=6)
                k.fray(t[-1], t[-1] - t[-2], '扎', 'b', n=3, long=.15, scale=.78, seed=140 + j)
                continue
            dn = hitch(b, foot(out)(b[0] + .05) - foot(out)(b[0] - .05), RC, RV, down=False, tail=.05, lean=r.uniform(-1, 1))
            mid2 = (up[0] + dn[0]) / 2 + np.array([r.normal(0, .014), 0, .008])
            t = dangle(dn[-1], [r.uniform(-.4, .4), -1, .3], r.uniform(.04, .28), n=5, seed=150 + j, wob=.06)
            k.rope(join(up[::-1], smooth(np.array([up[0], mid2, dn[0]]), .04), dn, t), '吊', 'b', sides=sides, tol=.0060 if out > 0 else .0078, bend=6)
    hb = lambda x: np.array([np.interp(x, [q_[0] for q_ in keys], [q_[i] for q_ in keys]) for i in range(3)])
    hangers(hb, -1, [q_[0] for q_ in keys], {3: .50, 7: .34}, 4)

    # ---- 前头的扶手绳断了：左半截从叉腿上下来，断头从圆棍边上翻下去，垂在桥底下；右半截还拴在右头的断桩上，搭在板面上
    l = lf.loop((.95 - lf.Oy) / lf.Ty, RH, turns=3.6, start=0, pitch=-RH * 2.02, n=34)
    l = l if l[0][0] > lf.at((.95 - lf.Oy) / lf.Ty)[0] else lf.loop((.95 - lf.Oy) / lf.Ty, RH, turns=3.6, start=pi, pitch=-RH * 2.02, n=34)
    K2 = [np.array(v) for v in ((-7.0, .43, .76), (-5.15, .00, .70), (-3.25, -.30, .68))]
    end = smooth(np.array([K2[2], [-2.75, -.50, .72], [-2.42, -.755, .80], [-2.22, -.90, .925], [-2.12, -1.20, .965], [-2.10, -1.9, .96], [-2.13, -2.95, .955]]), .04)
    k.rope(join(l[::-1], sag(l[0], K2[0], .05, 14), sag(K2[0], K2[1], .055, 14), sag(K2[1], K2[2], .05, 14), end), '扶', 'b', sides=6, tol=.0070, far=.6)
    k.fray(end[-1], end[-1] - end[-2], '吊', 'b', n=4, long=.30, scale=.62, seed=21)
    t = dangle(l[-1], l[-1] - l[-2], .5, n=9, stiff=.2, seed=22, wob=.05)
    k.rope(t, '扶', 'a', sides=5, tol=.0045)
    k.fray(t[-1], t[-1] - t[-2], '扎', 'a', n=3, long=.16, scale=.95, seed=23)
    hf = lambda x: np.array([np.interp(x, [q_[0] for q_ in K2], [q_[i] for q_ in K2]) for i in range(3)])
    hangers(hf, 1, [q_[0] for q_ in K2], {1: .42}, 5)
    q = pf.loop((.16 - pf.Oy) / pf.Ty, RH, turns=2.7, start=0, pitch=RH * 2.02, n=34)
    q = q if q[0][0] < pf.at((.16 - pf.Oy) / pf.Ty)[0] else pf.loop((.16 - pf.Oy) / pf.Ty, RH, turns=2.7, start=pi, pitch=RH * 2.02, n=34)
    d_ = lambda x, up_=.045: top(x) + up_
    lie = smooth(np.array([q[0], [7.95, .035, 1.10], [7.50, d_(7.5, .055), .92], [7.0, d_(7.0), .74], [6.5, d_(6.5), .70], [6.1, d_(6.1), .82], [5.92, d_(5.92, .02), 1.0], [5.88, top(5.9) - .25, 1.09], [5.86, top(5.9) - 1.0, 1.085], [5.88, top(5.9) - 1.45, 1.08]]), .04)
    k.rope(join(q[::-1], lie), '扶', 'b', sides=6, tol=.0070, far=.6)
    k.fray(lie[-1], lie[-1] - lie[-2], '扎', 'b', n=4, long=.24, scale=1.1, seed=25)
    rb_ = np.array([ca * .5 + cb * .5 + [0, .26, 0]] + keys + [q0_])
    lb_ = lambda x: np.array([x, np.interp(x, rb_[:, 0], rb_[:, 1]), np.interp(x, rb_[:, 0], rb_[:, 2])])
    K3 = np.array([[-8.9, .95, 1.1]] + [list(v) for v in K2] + [[-2.75, -.50, .72], [-2.42, -.755, .80]])
    lf_ = lambda x: np.array([x, np.interp(x, K3[:, 0], K3[:, 1]), np.interp(x, K3[:, 0], K3[:, 2])])
    span_rig(k, 'b', S, lambda x: top(np.clip(x, -S, S)) - .055 - RC, [('railb', -1, lb_, float(rb_[0][0]), float(rb_[-1][0]), 9), ('railf', 1, lf_, -8.9, -2.42, 6)], 15)


# ---------------- 断桥 ----------------

def slingcut(k):
    """断了的吊桥，豁口 12 米。_a、_b 左头的桩和左半截桥：顺着崖面垂下去五米多：上头几块板还横着，像一架梯子；前头那根底绳半道上断了，再往下板子都只挂在后头那根绳上，一块块斜着耷拉。
    _c、_d 右头的桩和右半截桥，短：板子全滑到底下挤成一摞，兜在两根绳的弯里，断头拖得更低。原点在豁口正中、两头路面那么高，崖沿在 x = -6 和 6"""
    r = np.random.default_rng(1313)
    RC, RH, RV = .046, .030, .0215
    k.cord('底', RC, old=.75); k.cord('扶', RH, old=.8); k.cord('吊', RV, old=.85); k.cord('扎', .0125)
    sat_ = lambda x: min(max(x, 0.0), 1.0)
    # ---- 左头：前桩让绳子拽歪了，往沟里栽；后桩粗，直
    lf = k.wood((-7.16, -.85, 1.30), (-6.56, .92, 1.33), (0, 0, 1), .255, None, 'a', 460, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.86, e1=SNAPPED, x1=.15, soak0=1, soak0l=.75, seed=331, tone=.95, bowa=.03)
    lf.split(80, .7, 2.0, .018, .10, 1).split(130, .3, 1.3, .010, .06, 2).knot(1.10, 70, .026).groove(.98, .14, .010)
    lb = k.wood((-7.06, -.70, -1.28), (-7.20, 1.22, -1.30), (0, 0, 1), .290, .285, 'a', 420, (1, 1, 1), kind=HEWN, edge=.024, wane=.05, facet=.0045, e1=ROTTEN, x1=.06, rot=.3, soak0=1, soak0l=.6, seed=332, tone=.90)
    lb.split(95, .9, 2.2, .016, .09, 3).split(60, .4, 1.3, .009, .06, 4).knot(1.25, 100, .024).groove(.80, .14, .010).groove(1.52, .10, .009)
    pack(k, [((-7.62, -.34, 1.40), (.74, .58, .56)), ((-6.72, -.44, 1.44), (.42, .36, .44)), ((-7.22, -.50, 1.66), (.38, .26, .30))], 'a', 41, 150)
    pack(k, [((-7.52, -.06, -1.20), (.44, .30, .38)), ((-6.66, -.07, -1.30), (.38, .24, .32))], 'a', 48, 110)
    # 压在崖沿上的一根圆木：绳子翻过它往下走，磨出两道沟
    lip = k.wood((-6.12, -.075, -1.02), (-6.06, -.070, 1.30), (0, 1, 0), .215, None, 'a', 420, (.7, 1, 1), kind=ROUND, wane=.10, facet=.002, sa=.92, e0=AXED, x0=.03, e1=AXED, x1=.05, lb1=.12, soak=.35, seed=333, tone=.9)
    lip.split(200, 1.3, 2.5, .012, .08, 5).knot(1.7, 150, .022).groove(.42, .075, .014).groove(1.62, .075, .014)
    # ---- 左半截的两根底绳：翻过圆木，贴着崖往下，后头那根长，前头那根断在两米一
    def over(post, y, z, pts, tail, sd, piece='a', scale=1.0, cord='底', turns=2.7, lead=None):
        """从桩上绕几圈，翻过崖沿，顺着 pts 往下"""
        R = k.cords[cord]['R'] * scale
        t = (y - post.Oy) / post.Ty
        side = 1 if pts[0][0] > post.at(t)[0] else -1
        a = post.loop(t, R, turns=turns, start=0 if side > 0 else pi, pitch=-R * 2.03, n=34)
        d = unit(np.array(lead if lead is not None else pts[0], float) - a[0])
        if (a[1] - a[0]) @ d > 0:
            a = post.loop(t, R, turns=-turns, start=0 if side > 0 else pi, pitch=-R * 2.03, n=34)
        e = dangle(a[-1], a[-1] - a[-2], tail, n=8, stiff=.3, seed=sd, wob=.05, floor=-.56)
        k.rope(e, cord, piece, sides=5, tol=.006, scale=scale)
        k.fray(e[-1], e[-1] - e[-2], '吊' if cord == '底' else '扎', piece, n=3, long=.2, scale=.95, seed=sd + 3, floor=-.58)
        return join(a[::-1], smooth(np.array([a[0]] + [np.asarray(p, float) for p in pts]), .03)[1:])
    B = [(-6.42, .085, -.62), (-6.09, .092, -.605), (-5.905, .02, -.60), (-5.84, -.30, -.59), (-5.80, -1.2, -.55), (-5.74, -2.4, -.47), (-5.70, -3.6, -.42), (-5.68, -4.7, -.40), (-5.67, -5.55, -.41), (-5.69, -5.95, -.42)]
    TW = ([0, .5, 1.2, 1.9, 2.6, 3.4, 4.4, 5.6], [.05, .16, .42, .78, 1.02, 1.12, 1.24, 1.38])      # 往下多少米 → 整个桥身拧过来多少（弧度）：前头那一端朝外甩
    twist_ = lambda y: float(np.interp(-y, *TW))
    back_ = lambda y: np.array([np.interp(-y, [-q[1] for q in B[2:]], [q[i] for q in B[2:]]) for i in range(3)])
    front_ = lambda y, l=1.16: back_(y) + l * np.array([np.sin(twist_(y)), 0, np.cos(twist_(y))]) + [0, -.16 * sat_(-y / 2), 0]
    F = [(-6.40, .080, .80), (-6.08, .092, .600), (-5.900, .02, .575)] + [tuple(front_(y)) for y in (-.35, -.8, -1.25, -1.7, -2.05)]
    F += [tuple(np.array(F[-1]) + [.02, -.30, .02])]
    pb, pf_ = over(lb, .10, -1.28, B, .55, 1), over(lf, .13, 1.30, F, .35, 2)
    k.rope(pb, '底', 'b', sides=6, tol=.004, far=.55, turn=15); k.rope(pf_, '底', 'b', sides=6, tol=.004, far=.55, turn=15)
    k.fray(pf_[-1], pf_[-1] - pf_[-2], '吊', 'b', n=5, long=.42, spread=.30, scale=1.0, seed=5)
    k.fray(pb[-1], pb[-1] - pb[-2], '吊', 'b', n=4, long=.34, scale=.95, seed=6)
    lb_ = lambda y: np.array([np.interp(-y, [-q[1] for q in B[2:]], [q[i] for q in B[2:]]) for i in range(3)])
    lf_ = lambda y: np.array([np.interp(-y, [-q[1] for q in F[2:]], [q[i] for q in F[2:]]) for i in range(3)])
    out = lambda y, l: unit(np.cross(unit(l(y - .05) - l(y + .05)), [0, 0, 1.0])) * -1     # 从绳子往外（背着崖）的那边
    def tie(c, p, t, sd, turns=2, tail=.2, side=1):
        """板子扎在底绳上：细绳绕着绳子和板"""
        pc, n = p.at(t), np.array([p.Bx, p.By, p.Bz])
        ax = np.array([p.Tx, p.Ty, p.Tz])
        g = girdle([(c, RC), (pc, p.hb, [p.Ax, p.Ay, p.Az], p.ha)], ax, .0125, turns, .030, start=n, n=18)
        e = dangle(g[-1], g[-1] - g[-2], tail, n=6, stiff=.12, seed=sd, wob=.08)
        k.rope(join(g, e), '扎', p.piece, sides=4, tol=.007, bone=p.bone)
    kws = lambda i: dict(twist=r.normal(0, .05), bowb=r.normal(-.004, .010), bowa=r.normal(0, .010), tone=r.uniform(.72, 1.12), soak1=r.uniform(.4, .9), soak1l=r.uniform(.1, .3), soak0=.8, soak0l=.2, rot=r.choice([0, .15, .35]), seed=700 + i, pitha=r.uniform(-.06, .06), pithb=r.uniform(-.12, .03), warm=r.uniform(0, .5), wane=r.uniform(.008, .022), edge=r.uniform(.008, .016), cup=r.normal(.003, .006))
    # 上头还横着的几块：板面朝外（朝右），越往下越歪、越往外张
    y = -.34
    for i, (w, roll, ev) in enumerate([(.27, .04, ''), (.22, -.07, ''), (.30, .06, 'snap'), (.24, .02, 'gone'), (.21, -.12, ''), (.28, .10, '')]):
        yb = y - w * .5
        a, b = lb_(yb + roll * .6), lf_(max(front_(yb)[1] - roll * .6, F[-2][1] + .02))
        d = unit(b - a)
        n = unit(np.cross(d, [0, 1.0, 0]) * -1)
        n = n if n[0] > 0 else -n
        if ev != 'gone':
            h = r.uniform(.044, .066)
            a0, b0 = a - d * r.uniform(.22, .32) + n * (RC + h / 2), b + d * r.uniform(.20, .34) + n * (RC + h / 2)
            if ev == 'snap': b0 = b + d * .06 + n * (RC + h / 2)
            p = k.wood(a0, b0, n, w, h, 'b', 170 if not ev else 300, (.42, 1, 1), e0=SAWN, e1=SNAPPED if ev else int(r.choice([SAWN, AXED])), x1=.18 if ev else .02, **kws(i))
            fit(r, p)
            p.bone = a
            tie(a, p, (a - p.at(0)) @ d, 20 + i, 2.2, r.uniform(.1, .3))
            if not ev: tie(b, p, (b - p.at(0)) @ d, 40 + i, 1.7, r.uniform(.1, .4))
        y -= w + r.uniform(.05, .10)
    # 底下的：只剩后头那根绳拴着，前头那一端朝外张着往下耷拉，像鱼刺
    for i, (y, w, droop, dy, l, ev, cam) in enumerate([(-2.32, .25, .30, .05, 1.36, '', 0), (-2.80, .30, .95, -.22, 1.50, 'bite', 1), (-3.22, .21, 1.42, .10, 1.16, '', 1), (-3.92, .28, .50, -.10, 1.42, 'snap', 0), (-4.78, .24, 1.16, .26, 1.34, '', 0), (-5.34, .20, .72, -.18, 1.04, 'snap', 1)]):
        yaw = twist_(y) + dy
        c = lb_(y)
        d = unit(np.array([np.sin(yaw) * np.cos(droop), -np.sin(droop), np.cos(yaw) * np.cos(droop)]))
        n = unit(np.array([.35, .50, .80] if cam else [.55, .75, -.25]) + r.normal(0, .12, 3))        # 板面朝上、朝外：天光从右后上方来，正好打亮；有几块翻过来，拿脸对着镜头
        n = unit(n - d * (n @ d))
        h = r.uniform(.044, .066)
        s0 = r.uniform(.16, .26)
        p = k.wood(c - d * s0 + n * (RC + h / 2), c + d * (l - s0) + n * (RC + h / 2), n, w, h, 'b', 190 if ev != 'snap' else 310, (.42, 1, 1), e0=int(r.choice([SAWN, AXED])), x0=.02, e1=SNAPPED if ev == 'snap' else SAWN, x1=.20 if ev == 'snap' else 0, **kws(10 + i))
        fit(r, p)
        p.bone = c
        if ev == 'bite': p.bite(170, l * .8, .15, .06, .06, 5)
        tie(c, p, s0, 60 + i, 2.6, r.uniform(.15, .45))
        if i in (0, 2, 4):                                                 # 原先扎在前头那根绳上的一截，还挂在板头上
            q = p.loop(l - .24, .0125, turns=1.6, start=r.uniform(0, 6), pitch=.030, n=14)
            t = dangle(q[-1], q[-1] - q[-2], r.uniform(.25, .55), n=7, stiff=.12, seed=80 + i, wob=.08)
            k.rope(join(q, t), '扎', 'b', sides=4, tol=.007, bone=c)
    def empty(P, y, start, turns, long, sd, piece):
        """竖着垂的底绳上空着的一个扎：板子没了，细绳还箍在绳子上，绳头软软贴着往下垂。P = 底绳走的那串点"""
        i = np.flatnonzero((np.abs(P[:, 0]) < 6.0) & (P[:, 1] < y))[0]
        g = coil(P[i], P[min(i + 2, len(P) - 1)] - P[i - 2], RC + .0125, turns, .027, start=start, n=12)
        k.rope(join(g, dangle(g[-1], unit(g[-1] - g[-2]) * .7 + [0, -1.0, 0], long, n=8, stiff=.05, seed=sd, wob=.06)), '扎', piece, sides=4, tol=.005)
    # 后头那根绳上空着的几个扎：板子掉光了，只剩绳圈
    for i, y in enumerate((-4.34, -4.46, -5.64)):
        empty(pb, y, r.uniform(0, 1), 2.4, .3, 90 + i, 'b')
    # 左边的扶手绳：一头还在后桩上，翻过崖沿搭在板子外头，断头比桥身短
    H = [(-6.45, .60, -.92), (-6.02, .115, -.86), (-5.86, -.05, -.84), (-5.78, -.55, -.82), (-5.74, -1.5, -.80), (-5.73, -2.6, -.79), (-5.75, -3.1, -.80)]
    ph = over(lb, .86, -1.3, H, .4, 7, cord='扶', turns=3.6)
    k.rope(ph, '扶', 'b', sides=5, tol=.0065, far=.5)
    k.fray(ph[-1], ph[-1] - ph[-2], '扎', 'b', n=4, long=.24, scale=1.0, seed=8)
    hang_rig(k, 'b', 'hang', [back_(y) for y in (-.05, -.75, -1.45, -2.15, -2.90, -3.65, -4.40, -5.15, -5.95)])

    # ---- 右头：前桩是一截带弯的树干，后桩短粗
    rf = k.wood((7.20, -.85, 1.28), (6.94, 1.06, 1.35), (0, 0, 1), .230, None, 'c', 460, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.80, e1=AXED, x1=.07, soak0=1, soak0l=.7, seed=341, tone=1.0, bowa=.07, wava=.02)
    rf.split(75, .9, 2.1, .014, .08, 6).split(120, .3, 1.4, .009, .06, 7).knot(1.02, 95, .024).groove(.92, .13, .010)
    rb = k.wood((6.98, -.70, -1.28), (7.22, .74, -1.31), (0, 0, 1), .310, None, 'c', 380, (1, 1, 1), kind=ROUND, wane=.12, facet=.0025, sa=.94, e1=ROTTEN, x1=.09, rot=.4, soak0=1, soak0l=.7, seed=342, tone=.85)
    rb.split(85, .5, 1.7, .022, .12, 8).split(125, .4, 1.3, .011, .07, 9).groove(.80, .14, .012)
    pack(k, [((7.66, -.32, 1.36), (.70, .54, .60)), ((6.76, -.46, 1.42), (.46, .34, .46)), ((7.18, -.54, 1.64), (.32, .24, .28))], 'c', 43, 150)
    pack(k, [((7.48, -.05, -1.24), (.50, .32, .40)), ((6.70, -.05, -1.20), (.36, .26, .30))], 'c', 44, 110)
    # 两根底绳从崖沿上翻下去，在底下兜了个弯又挑起来：当初甩回来，后头那根绕住了前头那根
    M, yaw0, dip0 = np.array([5.36, -2.02, .02]), .92, -.50                # 那一摞的正中，朝哪边张着，左头往下栽多少
    U = unit(np.array([-np.sin(yaw0) * np.cos(dip0), np.sin(dip0), -np.cos(yaw0) * np.cos(dip0)]))      # 顺着板子，朝左下那头
    e0, e1 = M + U * .44, M - U * .46                                     # 左下头和右上头，绳子从这两处底下兜过去
    Bb = [(6.46, .045, -.66), (6.06, .030, -.62), (5.90, -.05, -.60), (5.78, -.40, -.58), (5.42, -1.30, -.52)] + [tuple(e0 + v) for v in ([.10, .52, -.16], [-.02, .12, -.27], [-.10, -.22, -.14], [-.06, -.30, .08], [.03, -.14, .25], [.03, -.40, .33], [.07, -.80, .34], [.19, -1.12, .37])]
    Fb = [(6.42, .040, .84), (6.05, .030, .62), (5.89, -.05, .59), (5.82, -.40, .58), (5.80, -.95, .56)] + [tuple(e1 + v) for v in ([.05, .34, .30], [.07, .02, .27], [.04, -.26, .10], [-.04, -.30, -.12], [-.06, -.10, -.27], [-.05, -.36, -.34], [-.13, -1.15, -.33], [-.13, -1.95, -.30], [.00, -2.70, -.29])]
    qb, qf = over(rb, .06, -1.28, Bb, .4, 11, 'c'), over(rf, .06, 1.30, Fb, .5, 12, 'c')
    k.rope(qb, '底', 'd', sides=6, tol=.004, far=.5, turn=15); k.rope(qf, '底', 'd', sides=6, tol=.004, far=.5, turn=15)
    k.fray(qb[-1], qb[-1] - qb[-2], '吊', 'd', n=4, long=.36, scale=.95, seed=13)
    k.fray(qf[-1], qf[-1] - qf[-2], '吊', 'd', n=4, long=.58, spread=.26, scale=1.0, seed=14)
    # 滑下去的板子：挤成一摞，横七竖八，兜在绳弯里，左头往下栽
    up_ = unit(np.array([0, 1.0, 0]) - U * U[1])
    sd_ = np.cross(U, up_)
    for i, (u, v, s_, dyaw, ddip, w, l, ro, ev) in enumerate([(.00, -.115, .02, .04, .02, .27, 1.52, .10, ''), (.06, -.055, -.05, -.10, -.06, .24, 1.44, -.18, 'snap'), (-.05, .01, .04, .12, .05, .30, 1.36, .22, ''), (.10, .075, -.03, -.16, .10, .22, 1.62, -.10, ''), (-.08, .135, .03, .20, -.12, .25, 1.40, .30, 'bite'), (.04, .20, -.06, -.30, .16, .21, 1.20, -.35, 'snap'), (-.22, .30, .05, .10, .62, .26, 1.30, .50, '')]):
        yaw, dip = yaw0 + dyaw, dip0 + ddip
        d = unit(np.array([-np.sin(yaw) * np.cos(dip), np.sin(dip), -np.cos(yaw) * np.cos(dip)]))
        n = unit(up_ * np.cos(ro) + sd_ * np.sin(ro))
        n = unit(n - d * (n @ d))
        c = M + U * u + up_ * v + sd_ * s_
        h = r.uniform(.044, .062)
        p = k.wood(c + d * l / 2, c - d * l / 2, n, w, h, 'd', 190 if ev != 'snap' else 310, (.42, 1, 1), e0=SNAPPED if ev == 'snap' else int(r.choice([SAWN, AXED])), x0=.17 if ev == 'snap' else .02, e1=SAWN, **kws(30 + i))
        fit(r, p)
        p.bone = M
        if ev == 'bite': p.bite(15, l * .2, .14, .06, .06, 5)
        for e, sd in ((.22, 1), (l - .20, 2)):
            if r.random() < .55:
                q = p.loop(e, .0125, turns=1.7, start=r.uniform(0, 6), pitch=.030, n=14)
                t = dangle(q[-1], q[-1] - q[-2], r.uniform(.2, .6), n=7, stiff=.12, seed=100 + i * 2 + sd, wob=.09)
                k.rope(join(q, t), '扎', 'd', sides=4, tol=.007, bone=M)
    # 上头空着的绳上还缠着几个扎
    for i, (P, y) in enumerate(((qf, -.42), (qb, -.62), (qf, -.74))):
        empty(P, y, r.uniform(0, 1), 2.2, r.uniform(.12, .5), 120 + i, 'd')
    # 右边的扶手绳：从前桩上拖下来，松松一圈堆在路边，头搭出去一点
    q = rf.loop((.80 - rf.Oy) / rf.Ty, RH, turns=3.4, start=pi, pitch=RH * 2.02, n=34)
    g = q[0]
    lie = smooth(np.array([g, g + [-.10, -.12, .03], [6.62, .30, 1.20], [6.50, .040, 1.02], [6.34, .032, .84], [6.20, .032, .62], [6.10, .034, .36], [6.03, .036, .22], [5.94, -.04, .16], [5.88, -.30, .15], [5.87, -.85, .16]]), .03)
    k.rope(loose(join(q[::-1], lie), .72), '扶', 'c', sides=5, tol=.0065, far=.5)
    k.fray(lie[-1], lie[-1] - lie[-2], '扎', 'c', n=4, long=.22, scale=1.0, seed=15)
    t = dangle(q[-1], q[-1] - q[-2], .45, n=8, stiff=.2, seed=16, wob=.05)
    k.rope(t, '扶', 'c', sides=5, tol=.0055)
    k.fray(t[-1], t[-1] - t[-2], '扎', 'c', n=3, long=.16, scale=.95, seed=17)
    way = np.array([[-.05, .0], [-.70, .0], [-1.35, .0], [-2.05, .0], [-2.75, .0], [-3.45, .0], [-4.55, .0]])
    hang_rig(k, 'd', 'drop', [[np.interp(-y, [0, 2, 4.6], [5.86, 5.50, 5.42]), y, 0] for y, _ in way], [(-1.45, -2.60)])


SETS.update(zc_sling8=sling8, zc_sling16=sling16, zc_slingcut=slingcut)
