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


def sling8(k):
    """藤网桥，跨 8 坠 0.35。没有板：五根老藤拧成一道窄窄的走道，底下横着别了几根树枝；两边的扶手藤拿细藤来回穿着，兜成一个槽，破了两处。
    左头拴在一截天生带杈的老树干和一个树桩上，右头绕在一块立着的大石头上。原点在正中、两头路面那么高"""
    r = np.random.default_rng(808)
    k.cord('粗', .040, kind=VINE, P=3.6, old=.45, tone=.95); k.cord('中', .030, kind=VINE, P=3.0, old=.6); k.cord('细', .0175, kind=VINE, P=2.2, old=.4, tone=.9); k.cord('须', .0110, kind=VINE, P=1.6, old=.2, tone=.8)
    S, drop = 4.0, .35
    top = lambda x: -drop * (1 - np.minimum(np.abs(x) / S, 1) ** 2)
    # ---- 两头：左后是带杈的树干，左前是树桩；右后是立着的石头，右前是斜桩加石头；一边一根压边的圆木
    lb = k.wood((-4.84, -.60, -1.30), (-5.12, 1.28, -1.29), (0, 0, 1), .33, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.80, flare=.25, e1=SAWN, soak0=1, soak0l=.7, bowa=.05, wava=.02, seed=211, tone=.95)
    lb.split(80, .5, 1.7, .014, .08, 1).split(130, .9, 1.9, .010, .06, 2).knot(1.02, 70, .030).knot(1.45, 118, .020)
    b1 = k.wood((-5.05, 1.04, -1.29), (-5.66, 2.17, -1.42), (0, 0, 1), .215, None, 'a', 460, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.62, e0=SAWN, e1=SNAPPED, x1=.20, bowa=-.09, wava=.03, seed=212, tone=1.0)
    b1.split(70, .3, 1.0, .010, .05, 3).knot(.62, 95, .018)
    b2 = k.wood((-5.10, 1.08, -1.28), (-4.70, 1.93, -1.13), (0, 0, 1), .185, None, 'a', 360, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.70, e0=SAWN, e1=AXED, x1=.06, bowa=.07, seed=213, tone=.95)
    b2.split(100, .4, 1.1, .009, .05, 4)
    k.wood(b1.at(.66, -.05, .02), b1.at(.66, -.05, .02) + [.12, .22, .06], (0, 0, 1), .075, None, 'a', 130, (1, 1, 1), kind=ROUND, wane=.15, sa=.6, e1=SNAPPED, x1=.05, seed=214)
    lf = k.wood((-4.86, -.80, 1.26), (-5.02, .70, 1.33), (0, 0, 1), .36, None, 'a', 520, (1, 1, 1), kind=ROUND, wane=.13, facet=.0025, sa=.92, e1=ROTTEN, x1=.10, rot=.45, soak0=1, soak0l=.7, soak1=.9, soak1l=.2, seed=215, tone=.85)
    lf.split(85, .6, 1.8, .024, .12, 5).split(130, .3, 1.2, .012, .07, 6).split(40, .8, 1.7, .011, .06, 7).knot(.92, 62, .028)
    rb = k.rock((4.98, .22, -1.36), (1.42, .80, .92), (0, 4, 84), 'c', 420, edge=.075, seed=231, tone=.92, wane=.35, soak=0, moss=.8)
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
            q = g.loop(t, Rc, turns=turns, start=pi / 2, pitch=Rc * 2.1 * (1 if sd % 2 else -1), n=14) if side else None
            if not side:
                q = g.loop(t, Rc, turns=turns, start=pi / 2, pitch=Rc * 2.1 * (1 if sd % 2 else -1), n=14)
                m = g.at(t)
                q = np.stack([2 * m[0] - q[:, 0], q[:, 1], q[:, 2]], 1)      # 往另一边绕下去
            d = dangle(q[-1], q[-1] - q[-2], r.uniform(.12, .5), n=6, stiff=.3, seed=sd * 3 + side, wob=.08)
            out = join(out[:-3], smooth(np.array([out[-4], q[0]]), .05)[1:], q, d) if side else join(d[::-1], q[::-1], smooth(np.array([q[0], out[3]]), .05)[1:], out[4:])
        return out
    pairs = [twine(strand(-.155, 1.3, sd=1), 2, .038, 1.9, 5, .35), twine(strand(.165, 1.2, sd=2), 2, .040, 1.65, 6, .35, 1.0)]
    lines = [(pairs[0][0], .92), (pairs[0][1], .85), (strand(.0, .2, .012, .04, 3), 1.05), (pairs[1][0], 1.0), (pairs[1][1], .90)]
    for i, (p, sc) in enumerate(lines):
        k.rope(tie_down(p, '粗', sc, i + 1), '粗', 'b', sides=6, tol=.005, scale=sc, taper=(.75, .75))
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
    back = hand(-4.98, 1.36, -1.20, 4.80, .74, -1.16, top(0) + .97, -.60, 11)
    front = hand(-4.86, .42, 1.22, 4.96, .56, 1.24, top(0) + .47, .56, 12, .018)
    hb = lambda x: np.array([x, np.interp(x, back[:, 0], back[:, 1]), np.interp(x, back[:, 0], back[:, 2])])
    hf = lambda x: np.array([x, np.interp(x, front[:, 0], front[:, 1]), np.interp(x, front[:, 0], front[:, 2])])
    two = twine(back, 2, .031, 1.45, 9, .35)
    for i, p in enumerate(two):
        t0 = (1.22 + .07 * i - lb.Oy) / lb.Ty
        l = lb.loop(t0, .030, turns=2.2 + .5 * i, start=pi * .35 + i, pitch=-.066, n=18)
        c = rb.loop(.60 + .10 * i, .030, turns=1.55 + .4 * i, start=pi * (.62 if i else .55), pitch=.07 * (1 if i else -1), n=22)
        p = join(dangle(l[-1], l[-1] - l[-2], .55 + .4 * i, n=9, stiff=.25, seed=20 + i, wob=.08)[::-1], l[::-1], smooth(np.array([l[0], (l[0] + p[6]) / 2 + [0, .01, 0], p[6]]), .05)[1:], p[7:-7], smooth(np.array([p[-7], (p[-7] + c[0]) / 2 + [0, -.01, 0], c[0]]), .05), c, dangle(c[-1], c[-1] - c[-2], .35 + .3 * i, n=8, stiff=.25, seed=24 + i, wob=.08))
        k.rope(p, '中', 'b', sides=6, tol=.0055, scale=1.0 - .1 * i, taper=(.7, .7))
    l = lf.loop((.40 - lf.Oy) / lf.Ty, .038, turns=2.4, start=pi * .5, pitch=-.080, n=18)
    c = rf.loop((.55 - rf.Oy) / rf.Ty, .038, turns=2.6, start=pi * .5, pitch=.080, n=16)
    p = join(dangle(l[-1], l[-1] - l[-2], .5, n=8, stiff=.25, seed=31, wob=.08)[::-1], l[::-1], smooth(np.array([l[0], front[5]]), .05)[1:], front[6:-6], smooth(np.array([front[-6], c[0]]), .05), c, dangle(c[-1], c[-1] - c[-2], .62, n=9, stiff=.25, seed=32, wob=.08))
    k.rope(p, '粗', 'b', sides=6, tol=.0055, scale=.92, taper=(.7, .7))
    # ---- 细藤来回穿成网：后头一片，正中偏右破了；前头一片低的，左边破了
    lo_b, lo_f = mat(-.20, -.005), mat(.205, -.005)
    q = k.cords['细']['R']

    def zig(x0, x1, step, sd):
        rr, out, x = np.random.default_rng(sd), [x0], x0
        while x < x1 - step * .6:
            x += step * rr.choice([.42, .75, 1.0, 1.25, 1.75], p=[.2, .22, .22, .2, .16]) * rr.uniform(.9, 1.1)
            out.append(min(x, x1))
        return out
    for (x0, x1, st, sd, up) in ((-3.95, .82, .43, 41, True), (1.95, 3.98, .42, 42, False)):
        p = stitch(hb, lo_b, zig(x0, x1, st, sd), .058, .075, q, sd, up, 1)
        e = dangle(p[-1], p[-1] - p[-2], .42 if x1 < 2 else .12, n=8, stiff=.2, seed=sd, wob=.1)
        b = dangle(p[0], p[0] - p[1], .15 if x0 < 0 else .5, n=7, stiff=.2, seed=sd + 5, wob=.1)
        k.rope(join(b[::-1], p, e), '细', 'b', sides=5, tol=.0065, far=.35, taper=(.6, .6))
    for (x0, x1, st, sd, up) in ((-3.75, -2.70, .46, 43, True), (-1.35, 3.70, .52, 44, False)):
        p = stitch(hf, lo_f, zig(x0, x1, st, sd), .038, .078, q, sd, up, 1)
        e = dangle(p[-1], p[-1] - p[-2], .30, n=7, stiff=.2, seed=sd, wob=.1)
        b = dangle(p[0], p[0] - p[1], .36, n=7, stiff=.2, seed=sd + 5, wob=.1)
        k.rope(join(b[::-1], p, e), '细', 'b', sides=5, tol=.0065, far=.35, scale=.95, taper=(.6, .6))
    # 网中间搭的几道：把挨着的两根勾在一块儿，网才不散
    for i, (x, h0, dx, dh) in enumerate([(-3.05, .52, .42, .10), (-1.72, .40, .50, -.08), (-.55, .55, .36, .12), (2.55, .46, .44, -.10), (3.12, .60, .34, .06)]):
        a, b = [lo_b(v) + (hb(v) - lo_b(v)) * f_ for v, f_ in ((x, h0), (x + dx, h0 + dh))]
        p = join(coil(a, [.3, 1, 0], q * 2, 1.3, .035, n=8), sag(a + [.03, 0, .02], b + [-.03, 0, .02], .035, n=8), coil(b, [-.3, 1, 0], q * 2, 1.3, .035, n=8))
        k.rope(join(smooth(p, .025), dangle(p[-1], [.3, -1, .2], r.uniform(.06, .22), n=5, seed=80 + i, wob=.1)), '须', 'b', sides=4, tol=.006, scale=1.25)
    # 破口上耷拉着的，桥肚子底下垂着的须
    for x, l_, sd in ((1.12, .55, 1), (1.62, .30, 2)):
        p = coil(hb(x), [1, 0, 0], .058 + q, 1.4, .04, start=pi, n=9)
        k.rope(join(p, dangle(p[-1], [.2, -1, 0], l_, n=9, stiff=.3, seed=sd, wob=.09)), '细', 'b', sides=5, tol=.0065, taper=(1, .55))
    for i, (x, z, l_) in enumerate([(-2.95, .20, .55), (-2.2, .1, .32), (-1.12, .22, .95), (-.25, -.1, .42), (.72, .2, .30), (1.62, .21, .78), (2.02, 0, .35), (2.85, .2, .50)]):
        c = np.array([x, top(x) - .10, z])
        k.rope(dangle(c + [0, .05, 0], [r.uniform(-.8, .8), -.6, r.uniform(0, .5)], l_, n=9, stiff=.22, seed=60 + i, wob=.13), '须', 'b', sides=4, tol=.006, taper=(1.3, .55), scale=r.uniform(.95, 1.35))


SETS.update(zc_sling8=sling8)
