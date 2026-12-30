"""贴崖栈道第二批：铁链吊着的、断了的、斜坡、圆木踏步、接石板路的头。尺寸规矩跟 ropeways.py 一样，用它的命令行出：ropeways.py zc_gallery_chain"""
from ropeways import *

vec_ = lambda w: np.array([w.Tx, w.Ty, w.Tz])


# ---------------- 橛子上铺长板、靠里拉一根铁链的 ----------------

def eye(p, d, R=.036, n=12):
    """铁钎头上弯出来的圈：从 p 朝上接着绕一圈。返回圈上的点"""
    d = unit(np.asarray(d, float))
    a = np.linspace(-pi / 2, 1.42 * pi, n)
    c = np.asarray(p, float) + np.array([0, R, 0])
    return c + R * (np.cos(a)[:, None] * d + np.sin(a)[:, None] * np.array([0, 1., 0]))


def gallery_chain(k):
    """栈道，4 米，窄的：不用大梁，崖上隔一截打进去一根短橛子，粗细长短都不一样，有两处换成了一对铁棍，有一个眼空着。顺着走铺三溜长板，外头那溜断了一块。
    靠里插着四根歪铁钎，头上弯个圈，穿一根铁链给人扶；右头那一挂断了，搭过板边垂下去。原点在这一段正中、走的面上"""
    r = np.random.default_rng(405)
    k.cord('扎', .0088); k.cord('铁', .0063, kind=IRON, P=.6, high=30, old=.5); k.cord('钎', .0150, kind=IRON, P=1.2, high=60, old=.6); k.cord('棍', .0225, kind=IRON, P=1.2, high=80, old=.6)
    N, FR = 'a', (.42, 1, 1)
    top = -.064                                                            # 橛子的背在哪：板搁在上头
    PEG = [(-1.76, .140, .60, ROUND, AXED, .04), (-.66, .125, .78, ROUND, ROTTEN, .05), (.10, .150, .56, HEWN, SAWN, 0), (1.30, .160, .86, ROUND, AXED, .06), (1.84, .120, .52, ROUND, SNAPPED, .09)]
    pegs = []
    for i, (x, w, z1, kd, e, ex) in enumerate(PEG):
        dy = r.normal(0, .006)
        p = k.wood((x + r.normal(0, .02), top - w / 2 - .012, -1.86), (x + r.normal(0, .035), top - w / 2 + dy, z1), (0, 1, 0), w, w * 1.02 if kd == HEWN else None, N, 420, FR, kind=kd, wane=.10 if kd == ROUND else .05, edge=.016, facet=.002 if kd == ROUND else .004, sa=.93, e1=e, x1=ex, la1=r.normal(0, .12), soak1=r.uniform(.5, .9), soak1l=.12, soak0=.9, soak0l=.65, rot=[0, .3, .2, 0, .3][i], seed=510 + i, tone=[.95, .85, .9, 1.0, .9][i])
        p.split(r.uniform(190, 340), 1.5, 2.9, r.uniform(.009, .015), .07, i + 1).split(r.uniform(20, 160), 1.9, 2.9, .008, .05, i + 2)
        if i in (0, 3): p.knot(2.1, 200 + 90 * (i > 0), .019)
        socket(k, x, top - w / 2 - .012, w * .58, w * .60, (w * 2.9, w * 2.7, .42), N, 520 + i, 300, roll=r.uniform(-7, 7), tone=.60 + .02 * i)
        pegs.append(p)
    socket(k, .74, -.150, .070, .078, (.38, .36, .42), N, 526, 300, roll=6, tone=.62)      # 空着的一个眼
    for x, dx, z1 in ((-1.22, .075, .66), (.44, .060, .30)):                 # 橛子烂了，后来换的铁棍，一处两根
        for j, s_ in enumerate((-1, 1)):
            y0 = top - .0225
            k.rope(np.array([[x + s_ * dx, y0 - .012, -1.7], [x + s_ * dx + .01 * s_, y0, z1 - .05 * j - .06], [x + s_ * dx + .012 * s_, y0 + (-.055 if j else .0), z1 - .05 * j]]), '棍', N, sides=7, tol=.003)
    # 三溜长板
    H = [(-1.985, .06, -.615, .35, .055, SAWN, 0), (.09, 1.985, -.60, .33, .062, SAWN, 0), (-1.985, .74, -.235, .335, .060, SNAPPED, .20), (.52, 1.985, -.225, .33, .055, SAWN, 0), (-1.985, -.36, .165, .39, .066, SNAPPED, .24), (1.02, 1.985, .175, .37, .058, SAWN, 0)]
    for i, (x0, x1, z, w, h, e, ex) in enumerate(H):
        lap = .030 if i == 3 else 0                                        # 这一块搭在前一块的断头上，翘起来一点
        p = plank_x(k, x0, x1, z, w, h, 530 + i, N, y=(lap + r.normal(0, .003), r.normal(0, .003)), faces=[230, 230, 380, 240, 520, 380][i], e1=e, x1=ex, e0=[SAWN, AXED, SAWN, AXED, SAWN, SNAPPED][i], x0=[0, .02, 0, .03, 0, .14][i], twist=[0, .02, -.03, .02, .05, -.04][i], dip=-.010 if x1 - x0 > 1.8 else 0)
        for x in (-1.76, -.66, .10, 1.30, 1.84):
            t = x - x0
            if .07 < t < p.L - .07:
                for c in (-.27, .28):
                    p.nail(90, t + r.normal(0, .014), c * w, .012, .004).stain(90, t, t + r.choice([-1, 1]) * r.uniform(.10, .22), c * w, .015, .75)
        p.shine(90, p.L * .5, .9, .85, w * .4)
        if i == 4: p.bite(-20, .62, .16, .05, .05, 3).split(-84, .9, 1.9, .010, .05, 7)
        if i == 5: p.split(-86, -.1, .7, .010, .05, 8)
    # 四根铁钎：插在橛子背上，歪的歪，弯的弯，头上弯个圈
    eyes = []
    for i, (x, z, h, lx, bend) in enumerate([(-1.74, -.94, 1.02, -.10, .02), (-.64, -.95, .90, .07, -.03), (.12, -.93, .98, -.03, .015), (1.32, -.95, 1.06, .12, .03)]):
        a = np.array([x, top - .03, z])
        b = a + [lx, h, r.uniform(-.05, .02)]
        m = (a + b) / 2 + [bend * 1.6, 0, .01]
        o = eye(b, [1, 0, .15 * (-1) ** i])
        k.rope(join(smooth(np.array([a, m, b]), .05), o[1:]), '钎', N, sides=6, tol=.003)
        eyes.append(b + [0, .036, 0])
    # 铁链：人手抓的那种，一环八公分。一挂一挂坠着；第二挂断过一截，拿麻绳穿着；最右头断了，掉到板上，搭过板边垂下去
    e = eyes
    l1 = np.linalg.norm(np.array([-1.985, e[0][1] - .10, e[0][2] - .02]) - e[0])         # 左头剩一截，从圈里直直挂下来
    p1 = smooth(np.array([e[0] + [-.052, -l1 * .93, .012], e[0] + [-.050, -l1 * .50, .012], e[0] + [-.036, -.028, .006], e[0]]), .02)
    path = join(p1, sag(e[0], e[1], .19, 24)[1:], sag(e[1], e[2], .10, 16)[1:], sag(e[2], e[3], .24, 24)[1:])
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    got = chain(k, path, '铁', N, link=.080, wide=.046, seed=5, skip=(24, 25, 26), sides=3, n=8, tol=.0022)
    drop = smooth(np.array([e[3] + [.02, -.02, .01], e[3] + [.06, -.35, .02], [1.47, .40, -.86], [1.50, .030, -.70], [1.46, .018, -.45], [1.53, .018, -.12], [1.60, .019, .20], [1.625, .012, .375], [1.63, -.10, .405], [1.625, -.50, .41], [1.63, -1.16, .41]]), .02)
    chain(k, drop, '铁', N, link=.080, wide=.046, seed=6, face=(1, .3, .4), sides=3, n=8, tol=.0022, hang=lambda c: -.45 * (c[1] + .06))
    c0, c1 = got[23], got[27]
    w = np.linspace(0, 1, 50)
    u = unit(c1 - c0)
    v = unit(np.cross(u, [0, 0, 1]))
    L_ = np.linalg.norm(c1 - c0) / 2 + .012
    ring = (c0 + c1) / 2 + (u * L_) * np.cos(w * 2 * pi * 3.4)[:, None] + v * (.018 * np.sin(w * 2 * pi * 3.4))[:, None] + np.array([0, 0, 1.]) * (.010 * np.sin(w * 2 * pi * 3.4 + 1.1))[:, None]
    wrap = coil((c0 + c1) / 2, u, .028, 3.6, .0185, start=0, n=10, up=v)
    t = dangle(wrap[-1], [.3, -.6, .6], .30, n=8, stiff=.25, seed=9, wob=.07)
    k.rope(join(smooth(ring[::3], .02), smooth(np.array([ring[-1], wrap[0]]), .02), wrap, t), '扎', N, sides=5, tol=.004)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.10, scale=.7, seed=4)


# ---------------- 断了的 ----------------

def gallery_gap(k):
    """栈道断了的一段，4 米：板和长木都掉光了，只剩梁头。左一根好的、当中一根齐着崖断了、再过去一个空石眼、右一根好的；后来的人搭了一根长板子过去，崖上打了几根木橛子，拴一根绳给人抓着。
    原点在这一段正中、走的面上"""
    r = np.random.default_rng(406)
    k.cord('捆', .0235, old=.7); k.cord('扎', .0145)
    N, FR = 'a', (.42, 1, 1)
    b1 = k.wood((-1.52, -.300, -1.95), (-1.44, -.330, .98), (0, 1, 0), .265, None, N, 760, FR, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.05, lb1=.12, soak1=.8, soak1l=.14, soak0=.9, soak0l=.7, seed=431, tone=.92)
    b1.split(195, 2.2, 3.4, .016, .11, 1).split(70, 2.3, 3.3, .010, .07, 2).split(310, 2.0, 3.2, .010, .07, 3).knot(2.2, 160, .026)
    b2 = k.wood((-.74, -.330, -1.95), (-.68, -.385, .10), (0, 1, 0), .255, None, N, 820, (.7, 1, 1), kind=ROUND, wane=.09, facet=.002, e1=SNAPPED, x1=.42, rot=.35, soak1=.6, soak1l=.4, soak0=.9, soak0l=.7, seed=432, tone=.9)
    b2.split(180, 1.2, 2.3, .016, .10, 4).split(60, 1.3, 2.4, .012, .08, 5)
    b4 = k.wood((1.62, -.290, -1.95), (1.56, -.275, .88), (0, 1, 0), .235, .240, N, 760, FR, kind=HEWN, edge=.021, wane=.05, facet=.0045, e1=SAWN, soak1=.9, soak1l=.2, soak0=.9, soak0l=.7, rot=.2, seed=434, tone=.88)
    b4.split(255, 1.8, 3.2, .016, .11, 6).split(350, 2.1, 3.0, .010, .07, 7).bite(230, 2.6, .12, .05, .08, 2)
    socket(k, .84, -.34, .125, .135, (.60, .58, .46), N, 441, roll=5, tone=.66)
    socket(k, -1.36, -1.42, .105, .115, (.46, .44, .42), N, 442, roll=-6, tone=.60)
    socket(k, .74, -1.56, .115, .125, (.50, .46, .42), N, 443, roll=4, tone=.62)
    socket(k, 1.52, -1.36, .100, .120, (.44, .48, .42), N, 444, roll=-3, tone=.58)
    k.wood((.72, -1.72, -1.92), (.64, -1.42, -.86), (0, 0, 1), .17, None, N, 300, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, e1=SNAPPED, x1=.22, rot=.4, soak=.7, seed=435, tone=.78)
    # 左头还剩的一截前长木和三块板；右头两块
    l1 = k.wood((-2.02, -.130, .58), (-.92, -.150, .60), (0, 1, 0), .155, None, N, 460, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=SAWN, e1=SNAPPED, x1=.26, soak1=.5, soak1l=.25, seed=436, tone=1.0)
    l1.split(270, .3, 1.3, .012, .07, 8).split(110, .5, 1.3, .010, .06, 9)
    k.wood((-2.00, -.128, -.72), (-1.02, -.150, -.70), (0, 1, 0), .15, None, N, 220, (.7, .9, .9), kind=ROUND, wane=.10, facet=.002, e1=SNAPPED, x1=.18, seed=437, tone=.9)
    k.wood((1.30, -.128, .56), (2.02, -.120, .55), (0, 1, 0), .15, None, N, 320, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=SNAPPED, x0=.22, e1=SAWN, seed=438, tone=.95).split(265, -.1, .6, .012, .07, 3)
    k.wood((1.38, -.126, -.74), (2.02, -.120, -.72), (0, 1, 0), .145, None, N, 180, (.7, .9, .9), kind=ROUND, wane=.10, facet=.002, e0=SNAPPED, x0=.12, seed=439, tone=.9)
    for i, (c, w, h, z0, z1, yaw, end, ex) in enumerate([(-1.845, .27, .052, -1.20, .92, .01, SAWN, 0), (-1.545, .29, .046, -1.18, .80, -.02, AXED, .03), (-1.225, .23, .050, -1.10, .60, .06, SNAPPED, .20), (1.545, .26, .048, -1.16, .74, -.03, SNAPPED, .14), (1.855, .28, .054, -1.20, .90, .01, AXED, .03)]):
        p = k.wood((c - yaw, -.030 - h / 2, z0), (c + yaw, -.030 - h / 2 + r.normal(0, .004), z1), (r.normal(0, .02), 1, 0), w, h, N, 220 if end != SNAPPED else 380, (.36, 1, 1), e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .08), wane=r.uniform(.010, .020), edge=r.uniform(.009, .015), cup=r.normal(.004, .004), twist=r.normal(0, .03), tone=r.uniform(.78, 1.08), rot=r.choice([.1, .3]), soak1=r.uniform(.5, .95), soak1l=r.uniform(.1, .3), soak0=.9, soak0l=.5, seed=450 + i, pithb=r.uniform(-.12, .02))
        for _ in range(3):
            p.split(90 + r.uniform(-70, 70), p.L - r.uniform(.2, .7), p.L + .2, r.uniform(.006, .013), .05, int(r.integers(1, 99)))
        for a in (-.27, .26):
            p.nail(90, .57 - z0, a * w, .012, .004).stain(90, .57 - z0, .57 - z0 + r.uniform(.1, .2), a * w, .016, .8)
    # 后来搭的：一块劈开的厚板搁在两头的旧板上，当中坠下去一点，左头拿绳捆死在梁上；旁边原先还有一根圆杆子，右头滑下去了，斜担在断梁上
    g = k.wood((-1.78, .012, .10), (1.93, .010, .02), (.0, 1, .02), .37, .088, N, 1150, (.6, 1, 1), kind=BOARD, wane=.034, edge=.016, facet=.003, cup=-.006, e0=AXED, x0=.04, e1=SNAPPED, x1=.16, sa=.90, bowb=-.075, bowa=.05, wava=.018, warm=.6, tone=1.22, soak0=.2, soak0l=.1, soak1=.4, soak1l=.15, seed=460, pithb=-.04)
    g.shine(90, 1.8, 1.4, .85, .10).split(88, .4, 2.0, .010, .06, 2).split(80, 2.5, 4.1, .013, .08, 3).split(-86, 1.0, 2.8, .009, .05, 4).knot(1.35, 70, .028).knot(2.55, 105, .022).knot(3.25, 60, .016)
    g.bite(-20, 1.12, .26, .04, .06, 5)
    pole = k.wood((-1.62, .030, -.30), (1.02, -.50, -.22), (0, 1, 0), .118, None, N, 560, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=AXED, x0=.03, e1=SNAPPED, x1=.18, sa=.84, bowb=-.05, bowa=.03, warm=.3, tone=1.05, soak1=.8, soak1l=.5, seed=461)
    pole.split(200, 1.2, 2.5, .010, .05, 1).knot(.9, 60, .020).knot(1.7, 120, .016)
    for t, st, tail in ((.30, .3, .40), (.41, 1.2, .14)):
        c, d = g.at(t), b1.at(2.0)
        a = st + np.linspace(0, 2.6, 46) * 2 * pi
        hi, lo = c[1] + .044 + .013, d[1] - .133 - .013
        ring = np.stack([c[0] + np.linspace(-.045, .045, 46), (hi + lo) / 2 + (hi - lo) / 2 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .75, c[2] + .200 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .5], 1)
        e = dangle(ring[-1], ring[-1] - ring[-2], tail, n=8, seed=int(t * 90), wob=.06)
        k.rope(join(smooth(ring[::2], .02), e), '扎', N, sides=5, tol=.004)
    # 两头靠里各立一根歪桩，拴一根绳横过豁口给人抓着；当中坠得深，右边桩上绕得多，剩一截垂下来
    pl = k.wood((-1.74, -.50, -.86), (-1.90, 1.06, -.98), (0, 0, 1), .125, None, N, 420, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.84, e0=SAWN, e1=ROTTEN, x1=.05, bowa=.02, soak0=.6, soak0l=.3, seed=470, tone=1.0)
    pl.split(80, .5, 1.6, .011, .06, 1).split(130, .2, .9, .008, .05, 2).knot(.92, 70, .017).groove(1.34, .07, .008).groove(.42, .06, .008)
    pr = k.wood((1.72, -.46, -.86), (1.95, .98, -.95), (0, 0, 1), .115, .110, N, 420, (1, 1, 1), kind=HEWN, edge=.013, wane=.05, facet=.004, e0=SAWN, e1=SNAPPED, x1=.10, soak0=.6, soak0l=.3, seed=471, tone=.95)
    pr.split(100, .6, 1.5, .010, .05, 3).split(60, .1, .8, .008, .05, 4).knot(.70, 95, .015).groove(1.20, .07, .008).groove(.38, .06, .008)
    for p, bar, sd in ((pl, -.72, 1), (pr, -.73, 2)):                      # 桩脚拿细绳捆在里头那根长木上
        y0 = -.14
        t0 = (y0 - p.Oy) / p.Ty
        c = p.at(t0)
        w = r.uniform(0, 6) + np.linspace(0, 3.2, 54) * 2 * pi
        m, dz = np.array([c[0], y0, (c[2] + bar) / 2]), abs(c[2] - bar) / 2
        ring = np.stack([m[0] + (.078 + .006 * np.sin(3 * w)) * np.sin(w), m[1] + np.linspace(-.055, .055, 54) + .062 * np.cos(w), m[2] + (dz + .088) * np.cos(w)], 1)
        k.rope(join(smooth(ring[::2], .02), dangle(ring[-1], ring[-1] - ring[-2], r.uniform(.1, .3), n=6, seed=sd + 70, wob=.06)), '扎', N, sides=4, tol=.005)
    ql = pl.loop(1.34, .0235, turns=3.4, start=pi * .9, pitch=-.050, n=28)
    qr = pr.loop(1.20, .0235, turns=4.4, start=pi * .4, pitch=-.050, n=28)
    e0 = dangle(ql[-1], ql[-1] - ql[-2], .26, n=7, stiff=.22, seed=8, wob=.05)
    e1 = dangle(qr[-1], qr[-1] - qr[-2], .78, n=11, stiff=.22, seed=9, wob=.05)
    k.rope(join(e0[::-1], ql[::-1], sag(ql[0], qr[0], .34, 30, .16)[1:-1], qr, e1), '捆', N, sides=6, tol=.0035, swing=[(ql[0], qr[0], .45)])
    k.fray(e1[-1], e1[-1] - e1[-2], '扎', N, n=3, long=.16, scale=.8, seed=10)
    k.fray(e0[-1], e0[-1] - e0[-2], '扎', N, n=2, long=.10, scale=.8, seed=11)
    # 断梁底下还吊着一截老绳
    q = b2.loop(1.35, .0235, turns=1.6, start=pi * .4, pitch=.05, n=28)
    e = dangle(q[-1], q[-1] - q[-2], 1.25, n=14, stiff=.2, seed=18, wob=.06)
    k.rope(join(q, e), '捆', N, sides=6)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.2, scale=.85, seed=19)


# ---------------- 往上走的 ----------------

def gallery_up1(k):
    """栈道，4 米里升 1 米：两爿劈开的大树干并排斜搭着，平的一面朝上，上头横着钉一根根防滑的木条，长短粗细不一，掉了一根、断了一根。
    三根梁一根比一根高；最高那根底下斜撑着一根带皮的长杆，杆脚蹬在低处的石眼里。里头两根歪桩绑着一根细长的扶手杆。
    左头路面在 (-2, 0)，右头在 (2, 1)；原点在左右正中、左头路面那么高"""
    r = np.random.default_rng(407)
    k.cord('捆', .0215, old=.7); k.cord('扎', .0135)
    N, FR = 'a', (.42, 1, 1)
    Y = lambda x: (x + 2) / 4                                              # 走的面
    th = np.arctan(.25)
    up = np.array([-np.sin(th), np.cos(th), 0])
    # 三根梁：左边方的，当中圆的，右边最粗，头上烂了
    b1 = k.wood((-1.44, Y(-1.44) - .345, -1.92), (-1.38, Y(-1.38) - .350, .92), (0, 1, 0), .225, .230, N, 640, FR, kind=HEWN, edge=.020, wane=.05, facet=.0045, e1=SAWN, soak1=.8, soak1l=.16, soak0=.9, soak0l=.7, seed=541, tone=.92)
    b2 = k.wood((.02, Y(.02) - .350, -1.92), (-.03, Y(-.03) - .360, .76), (0, 1, 0), .235, None, N, 640, FR, kind=ROUND, wane=.10, facet=.002, e1=AXED, x1=.05, soak1=.7, soak1l=.14, soak0=.9, soak0l=.7, seed=542, tone=.88)
    b3 = k.wood((1.40, Y(1.40) - .365, -1.92), (1.47, Y(1.47) - .365, 1.04), (0, 1, 0), .265, None, N, 760, FR, kind=ROUND, wane=.09, facet=.002, e1=ROTTEN, x1=.07, rot=.3, soak1=.9, soak1l=.25, soak0=.9, soak0l=.7, seed=543, tone=.95)
    b1.split(200, 1.9, 3.1, .013, .09, 1).split(350, 2.0, 3.0, .009, .06, 2)
    b2.split(230, 1.7, 2.9, .015, .10, 3).split(120, 2.0, 2.9, .009, .06, 4).knot(2.2, 180, .022)
    b3.split(215, 2.1, 3.2, .018, .12, 5).split(300, 2.0, 3.1, .011, .07, 6).knot(2.0, 190, .024)
    for b, sd in ((b1, 551), (b2, 552), (b3, 553)):
        c = b.at(.62)
        socket(k, c[0], c[1], .125, .130, (.56, .52, .46), N, sd, 360, roll=r.uniform(-7, 7), tone=.60)
    # 斜撑：从右边那根梁的外头往里、往下蹬到石眼里
    s1 = k.wood((1.12, -.86, -1.36), (1.44, Y(1.44) - .50, .60), (0, 0, 1), .150, None, N, 460, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.88, e0=AXED, x0=.05, e1=AXED, x1=.05, bowa=.028, bowb=-.022, wava=.03, wavb=.02, twist=.3, seed=544, tone=1.0)
    s1.split(60, .3, 1.7, .011, .06, 7).knot(.9, 200, .020).knot(1.5, 40, .016)
    socket(k, 1.10, -.92, .115, .120, (.50, .46, .42), N, 554, 360, roll=5, tone=.62)
    c = b3.at((.62 + 1.92) / b3.Tz)
    m = s1.at((.56 + 1.36) / s1.Tz)
    ring = girdle([(c, .128), (m, .070)], [b3.Tx, b3.Ty, b3.Tz], .0215, 3.4, start=(1, .4, 0), n=22)
    t = dangle(ring[-1], ring[-1] - ring[-2], .5, n=9, stiff=.22, seed=31, wob=.05)
    k.rope(join(ring, t), '捆', N, sides=6, tol=.004)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.14, scale=.85, seed=32)
    # 两爿大树干：里头那爿长，外头那爿右头短一截，露出底下的梁
    ends = lambda x, z, d=0: (x, Y(x) - .060 - d, z)                          # 劈平的那面在心子往上 6 厘米，正好是走的线
    h1 = k.wood(ends(-1.985, -.50), ends(1.985, -.54), up, .60, .40, N, 900, (.5, 1, 1), kind=HALF, wane=.10, edge=.014, facet=.0025, e0=SAWN, e1=SAWN, sa=.90, bowb=-.02, warm=.3, tone=1.02, soak0=.5, soak0l=.2, soak1=.5, soak1l=.2, seed=545, pithb=-.05)
    h2 = k.wood(ends(-1.985, .16, .010), ends(1.80, .20, .010), up, .58, .39, N, 1500, (.5, 1, 1), kind=HALF, wane=.11, edge=.016, facet=.0025, e0=SAWN, e1=SNAPPED, x1=.20, sa=.86, bowb=-.03, bowa=.03, warm=.3, tone=.95, soak0=.5, soak0l=.2, soak1=.7, soak1l=.4, rot=.2, seed=546, pithb=-.05)
    for h, sd in ((h1, 1), (h2, 4)):
        h.shine(90, 2.0, 1.9, .85, .16).split(88, .4, 1.9, .012, .08, sd).split(75, 2.2, 4.3, .015, .10, sd + 1).split(110, 1.3, 3.0, .009, .06, sd + 2)
    h2.split(300, .5, 2.6, .014, .09, 9).split(340, 1.6, 3.9, .010, .07, 10).knot(1.1, 320, .030).knot(2.75, 300, .026).knot(3.3, 350, .020)
    # 防滑的木条
    ROW = [(-1.66, 'x'), (-1.27, ''), (-.93, 'long'), (-.52, ''), (-.14, 'gone'), (.24, 'half'), (.57, 'round'), (.98, ''), (1.36, 'long'), (1.74, 'short')]
    for i, (x, ev) in enumerate(ROW):
        c = np.array([x, Y(x), 0])
        z0, z1 = -.74 + r.normal(0, .03), .42 + r.normal(0, .04)
        if ev == 'long': z1 = .60
        yaw = r.normal(0, .035)
        w, hh = r.uniform(.055, .085), r.uniform(.034, .050)
        if ev == 'gone':
            for h, z in ((h1, -.55), (h1, -.40), (h2, .12), (h2, .33)):    # 掉了，留下钉子眼和没磨亮的一道印
                tt = (x - h.Ox) / h.Tx
                h.nail(90, tt, (z - h.at(tt)[2]) * h.Az, .010, -.002).stain(90, tt, tt - .22, (z - h.at(tt)[2]) * h.Az, .016, .8)
            continue
        if ev in ('half', 'short'): z1 = -.06 if ev == 'half' else -.20
        rd = ev == 'round'
        lift = .018 if rd else hh / 2 - .016
        q = k.wood((x - yaw, Y(x) + lift, z0), (x + yaw, Y(x) + lift, z1), up, w if not rd else .072, hh if not rd else None, N, 130 if ev != 'half' else 220, (.5, 1, 1), kind=ROUND if rd else BOARD, wane=.12 if rd else .008, edge=.010, facet=.0015, e0=AXED, x0=.02, e1=SNAPPED if ev == 'half' else AXED, x1=.09 if ev == 'half' else .02, twist=r.normal(0, .06), seed=560 + i, tone=r.uniform(.85, 1.15), warm=r.uniform(0, .6))
        for z in (-.52, .20):
            tt = (z - z0) / (z1 - z0) * q.L
            if .06 < tt < q.L - .05:
                q.nail(90, tt, r.normal(0, .008), .012, .005)
        q.shine(90, q.L * .55, .30, .9, .05)
    # 里头的扶手：两根歪桩夹着一根细长的杆子
    posts = []
    for x, h_, lx, sd in ((-1.42, .98, -.12, 547), (1.28, .92, .10, 548)):
        p = k.wood((x, Y(x) - .52, -.93), (x + lx, Y(x) + h_ + .12, -1.02), (0, 0, 1), .105, None, N, 330, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.82, e0=SAWN, e1=[SNAPPED, AXED][sd % 2], x1=.07, seed=sd, tone=1.0)
        p.split(80, .4, 1.4, .009, .05, sd % 7).knot(.8, 70, .014)
        posts.append((p, x + lx * .9, Y(x) + h_ - .06))
    (p1, xa, ya), (p2, xb, yb) = posts
    rail = k.wood((xa - .52, ya - .10, -.915), (xb + .60, yb + .13, -.925), (0, 1, 0), .072, None, N, 420, (.5, 1, 1), kind=ROUND, wane=.13, facet=.0015, sa=.70, e0=AXED, x0=.03, e1=SNAPPED, x1=.10, bowb=-.075, wavb=.025, warm=.3, tone=1.1, seed=549)
    rail.knot(1.1, 80, .012).knot(2.3, 200, .011).shine(90, 1.7, 1.2, .7, .04)
    for p, x, sd in ((p1, xa, 5), (p2, xb, 6)):                            # 十字扎住
        c = rail.at((x - rail.Ox) / rail.Tx)
        o = p.at((c[1] - p.Oy) / p.Ty)
        q = crosslash(c, [rail.Tx, rail.Ty, rail.Tz], .034, o, [p.Tx, p.Ty, p.Tz], .049, .0135, (2.3, 2.6))
        k.rope(join(q, dangle(q[-1], unit(q[-1] - (c + o) / 2) + [.1, -.8, .3], r.uniform(.15, .35), n=7, stiff=.12, seed=sd + 80, wob=.06)), '扎', N, sides=4, tol=.005)


def gallery_up2(k):
    """栈道，4 米里升 2 米：没有板，崖上一根一根戳出来的木头当台阶，圆的、劈开的、砍方的都有，一级高二十公分；有一根齐根断了，剩一把茬，要跨过去。
    里头一根绳从上头的桩拴下来，搭在两根木橛上，给人拽着。左头路面在 (-2, 0)，右头在 (2, 2)；原点在左右正中、左头路面那么高"""
    r = np.random.default_rng(408)
    k.cord('捆', .0225, old=.75); k.cord('扎', .0140)
    N, FR = 'a', (.42, 1, 1)
    STEP = [(-1.80, HALF, .34, .82, SAWN), (-1.42, ROUND, .27, .62, AXED), (-1.02, HEWN, .29, .90, SAWN), (-.61, HALF, .36, .70, ROTTEN), (-.20, ROUND, .28, -.55, SNAPPED), (.19, HEWN, .30, .78, AXED), (.60, HALF, .33, .96, SAWN), (1.01, ROUND, .26, .60, ROTTEN), (1.40, HALF, .35, .84, AXED), (1.80, HEWN, .28, .72, SNAPPED)]
    logs = []
    for i, (x, kd, w, z1, e) in enumerate(STEP):
        y = .2 * (i + 1) + r.normal(0, .010)                               # 踩的面
        h = dict([(HALF, w * .74), (ROUND, None), (HEWN, w * .80)])[kd]
        half = w / 2 if kd == ROUND else h / 2
        off = .30 * half if kd == HALF else half - .012 if kd == HEWN else half - .020
        yaw, sagd = r.normal(0, .045), r.uniform(.0, .030)
        z1 = z1 + r.normal(0, .03)
        p = k.wood((x - yaw * .5, y - off, -1.92), (x + yaw, y - off - sagd - (.10 if e == SNAPPED and i == 4 else 0), z1), (r.normal(0, .03), 1, 0), w, h, N, 520 if i != 4 else 620, (.45, 1, 1), kind=kd, wane=.10, edge=.018, facet=.0025 if kd != HEWN else .0045, sa=.93, e1=e, x1=[.05, .30, .12][0 if e != SNAPPED else 1 if i == 4 else 2],
                   la1=r.normal(0, .10), soak1=r.uniform(.4, .9), soak1l=r.uniform(.10, .3), soak0=.9, soak0l=.7, rot=r.choice([0, .15, .35]), seed=570 + i, tone=r.uniform(.82, 1.08), pithb=r.uniform(-.05, .01))
        if kd == ROUND and i != 4:
            p.groove((z1 + 1.92) * .72, .34, .030, 90)                     # 圆的那几根，踩的那一段拿斧子削平了
        p.shine(90, p.L * .70, .34, .95, w * .34)
        p.split(r.uniform(190, 340), p.L - 1.3, p.L + .2, r.uniform(.011, .017), .10, i + 1).split(r.uniform(20, 160), p.L - .9, p.L + .2, .009, .06, i + 11)
        if r.random() < .6: p.knot(p.L - r.uniform(.3, .9), r.uniform(200, 330), r.uniform(.016, .026))
        c = p.at(.64)
        socket(k, c[0], c[1], w * .55, (half if kd == ROUND else h / 2) * 1.10, (w * 1.95, (w if h is None else h) * 2.0, .44), N, 590 + i, 260, roll=r.uniform(-8, 8), tone=r.uniform(.56, .66))
        logs.append(p)
    # 绳：上头拴在一根戳得高的桩上，中间搭两根木橛，底下松着，绕在头一根木头的里头
    top = k.wood((1.86, 1.70, -.98), (2.02, 3.16, -1.05), (0, 0, 1), .150, None, N, 380, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.85, e0=SAWN, e1=ROTTEN, x1=.06, seed=601, tone=1.0)
    top.split(80, .4, 1.6, .012, .07, 3).knot(.9, 110, .018).groove(1.16, .08, .009)
    a0 = top.loop(1.16, .0225, turns=4.3, start=pi * .85, pitch=-.047, n=34)
    pins = []
    for i, (j, h_, lx, sd) in enumerate(((7, .92, .06, 602), (3, .84, -.10, 603))):
        c = logs[j].at((-.96 + 1.92))
        q = k.wood((c[0], c[1] - .05, -.98), (c[0] + lx, c[1] + h_ + .12, -1.02), (0, 0, 1), .085, None, N, 260, (1, 1, 1), kind=ROUND, wane=.12, facet=.0015, sa=.80, e0=SAWN, e1=[AXED, SNAPPED][i], x1=[.02, .06][i], seed=sd, tone=1.05)
        q.split(90, .4, 1.1, .008, .04, sd % 9)
        pins.append(q.loop(h_, .0225, turns=1.3 + .9 * i, start=pi * .1, pitch=.049, n=28)[::-1])
    foot = logs[0].loop(1.02, .0225, turns=2.4, start=pi * .9, pitch=.05, n=28)
    tail = dangle(foot[-1], foot[-1] - foot[-2], .55, n=9, stiff=.22, seed=4, wob=.05)
    e = dangle(a0[-1], a0[-1] - a0[-2], .42, n=8, stiff=.22, seed=5, wob=.05)
    path = join(e[::-1], a0[::-1], sag(a0[0], pins[0][0], .13, 20, -.2)[1:-1], pins[0], sag(pins[0][-1], pins[1][0], .20, 22, -.15)[1:-1], pins[1], sag(pins[1][-1], foot[0], .10, 18, -.3)[1:-1], foot, tail)
    k.rope(path, '捆', N, sides=6, tol=.0038)
    k.fray(tail[-1], tail[-1] - tail[-2], '扎', N, n=3, long=.15, scale=.85, seed=6)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.13, scale=.85, seed=7)
    # 断根上还缠着半截旧绳
    q = logs[4].loop(1.05, .0225, turns=1.7, start=pi * .3, pitch=.05, n=28)
    t = dangle(q[-1], q[-1] - q[-2], .8, n=11, stiff=.2, seed=9, wob=.06)
    k.rope(join(q, t), '捆', N, sides=5, tol=.004)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.16, scale=.85, seed=10)


# ---------------- 接石板路的头 ----------------

def gallery_head(k):
    """栈道的起头，2 米：左头接石板路，右头接任何一段栈道。路断在两块大石头上，两根长木的尾巴塞在石头缝里，后头那根拿一块大石头压着；右边头一根梁插在崖里。
    面上铺的是一劈两半的圆木，平面朝上，断茬朝镜头，头一块叫脚磨塌了边；前头一根歪桩，扶手的绳子只剩个头。原点在正中、走的面上"""
    r = np.random.default_rng(409)
    k.cord('扶', .0225, old=.85); k.cord('扎', .0140)
    N, FR = 'a', (.42, 1, 1)
    # 路断头的石头：两块当路面的，一块压尾巴的，几块塞缝的
    k.rock((-.80, -.315, .43), (.66, .63, .98), (4, 0, 0), N, 620, edge=.05, seed=401, rot=1, wane=.62, facet=.020, soak=.35, moss=.3, tone=.80)
    k.rock((-.86, -.275, -.55), (.56, .55, .84), (-7, 0, 2), N, 300, edge=.05, seed=402, rot=1, wane=.70, facet=.020, soak=.35, moss=.35, tone=.74)
    k.rock((-.46, .13, -1.10), (.86, .52, .56), (14, -3, 6), N, 420, edge=.06, seed=403, wane=.85, facet=.024, soak=.2, moss=.45, tone=.92)
    k.rock((-.36, -.42, .80), (.34, .36, .42), (-18, 0, -9), N, 260, edge=.04, seed=404, wane=.8, facet=.016, soak=.5, moss=.3, tone=.70)
    k.rock((-.40, -.38, -.40), (.36, .30, .44), (22, 0, 5), N, 130, edge=.04, seed=405, wane=.8, facet=.016, soak=.5, tone=.62)
    k.rock((-.93, -.56, 1.02), (.46, .34, .40), (30, 0, 12), N, 240, edge=.045, seed=406, wane=.85, facet=.018, soak=.6, moss=.3, tone=.72)
    # 梁：一根没剥净皮的圆木，头上砍过一刀
    b = k.wood((.66, -.350, -1.95), (.57, -.330, 1.08), (0, 1, 0), .255, None, N, 700, FR, kind=ROUND, wane=.12, facet=.002, sa=.90, e1=AXED, x1=.09, lb1=-.12, la1=.10, soak1=.85, soak1l=.14, soak0=.9, soak0l=.7, rot=.15, tone=.92, seed=411)
    b.split(215, 2.0, 3.5, .013, .10, 1).split(330, 2.4, 3.3, .010, .07, 2).split(95, 2.2, 3.4, .009, .06, 3).knot(2.42, 190, .027).knot(2.80, 300, .018)
    socket(k, .655, -.345, .150, .155, (.60, .56, .46), N, 412, roll=6)
    # 两根长木：尾巴塞在石头缝里
    l1 = k.wood((-.62, -.165, .74), (1.02, -.138, .70), (0, 1, 0), .165, None, N, 480, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.95, e0=AXED, x0=.05, e1=SAWN, bowb=-.006, soak0=.9, soak0l=.3, seed=413, tone=.98)
    l1.split(262, .1, 1.1, .012, .06, 4).split(290, .8, 1.8, .009, .05, 5).knot(.95, 275, .022)
    k.wood((-.98, -.150, -.80), (.985, -.136, -.74), (0, 1, 0), .160, None, N, 220, (.6, .8, .8), kind=ROUND, wane=.09, facet=.002, e0=AXED, x0=.04, e1=AXED, x1=.04, seed=414, tone=.88)
    q = girdle([(l1.at(1.26), l1.ha), (b.at(2.66), b.hb)], unit(vec_(l1) + vec_(b)), .0140, 2.6, .034, start=(0, 1, .4), n=22)      # 长木跟梁打叉捆着
    e = dangle(q[-1], q[-1] - q[-2], .34, n=8, stiff=.12, seed=6, wob=.07)
    k.rope(join(q, e), '扎', N, sides=5, tol=.005)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=2, long=.10, scale=.7, seed=7)
    # 面：一劈两半的圆木，平的朝上
    x = -.565
    DECK = [(.27, 0, 'low'), (.24, .022, ''), (.31, .018, 'long'), (.20, .030, 'snap'), (.28, .024, ''), (.23, .020, 'short')]
    fix = (1.985 - .435 - sum(w + g for w, g, _ in DECK)) / (len(DECK) - 1)
    for i, (wd, gap, ev) in enumerate(DECK):
        x += gap + (fix if i else 0)
        c, x = x + wd / 2, x + wd
        z0 = -1.20 + r.uniform(0, .06)
        z1 = .90 + r.normal(0, .03) + dict(long=.15, short=-.09, low=-.02).get(ev, 0)
        end, ex = [(AXED, .05), (SAWN, 0), (AXED, .035), (SNAPPED, .22), (SAWN, 0), (AXED, .04)][i]
        if ev == 'snap': z1 = .60
        yaw, roll = r.normal(0, .022), r.normal(0, .02)
        R = wd / 2
        y = -.055 + .042 - .24 * R - (.022 if ev == 'low' else 0)
        p = k.wood((c - yaw, y, z0), (c + yaw, y + (.008 if ev == 'low' else 0), z1), (-np.sin(roll), np.cos(roll), 0), wd, .8 * wd, N, 330 if ev != 'snap' else 430, (.36, 1, 1), kind=HALF, wane=.08, edge=.012, facet=.0018, e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .10), lb1=r.normal(-.05, .10), bowa=r.normal(0, .014), twist=r.normal(0, .03),
                   tone=[.80, 1.0, .88, .74, 1.12, .93][i], warm=r.uniform(0, .5), soak1=r.uniform(.5, .9), soak1l=r.uniform(.10, .22), soak0=.9, soak0l=.5, rot=[.4, 0, .1, .4, 0, .2][i], seed=420 + i, pitha=r.uniform(-.06, .06), pithb=r.uniform(-.02, .10))
        for z in (.72, -.77): p.house(270, z - z0, .085, .055)
        fit(r, p)
        p.shine(90, p.L * .52, .5, .9, wd * .45)
        if ev == 'low': p.bite(20, p.L * .52, .30, .035, .09, 4).split(88, .7, 1.9, .010, .05, 9)
        if ev not in ('low', 'snap'):
            p.nail(90, .71 - z0, r.uniform(-.04, .04), .013, .006).stain(90, .71 - z0, 1.0 - z0, 0, .02, .8)
    # 前头的歪桩，扶手绳的头
    q = k.wood((-.30, -.62, 1.10), (-.47, .93, 1.17), (0, 0, 1), .135, None, N, 480, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.80, e1=ROTTEN, x1=.05, bowa=.035, wava=.015, soak0=1, soak0l=.55, rot=.2, seed=430, tone=1.02)
    q.split(80, .5, 1.4, .010, .06, 1).split(120, .1, .8, .008, .05, 2).knot(.98, 65, .020).groove(1.36, .09, .011)
    g = q.loop(1.36, .0225, turns=3.3, start=2.2, pitch=.046, n=34)
    t = dangle(g[-1], g[-1] - g[-2], .62, n=11, stiff=.22, seed=9, wob=.06)
    k.rope(join(g, t), '扶', N, sides=6, tol=.0045)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=4, long=.20, scale=1.0, seed=10)


SETS.update(zc_gallery_chain=gallery_chain, zc_gallery_gap=gallery_gap, zc_gallery_up1=gallery_up1, zc_gallery_up2=gallery_up2, zc_gallery_head=gallery_head)
