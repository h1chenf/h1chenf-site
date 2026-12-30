"""贴崖栈道第二批：铁链吊着的、断了的、斜坡、圆木踏步、接石板路的头。尺寸规矩跟 ropeways.py 一样，用它的命令行出：ropeways.py zc_gallery_chain"""
from ropeways import *


def chain(k, p, cord, piece, link=.165, wide=.092, seed=1, face=(1, 0, .6), n=11, tol=.0045, sides=5, skip=()):
    """照 p 这条线挂一根铁链：一环横一环竖，环和环互相套着，每环歪一点。skip = 第几环不要（断口）。返回每一环的正中"""
    r = np.random.default_rng(seed)
    R = k.cords[cord]['R']
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    step = link - 2 * R
    out = []
    for i in range(int(s[-1] / step)):
        t = (i + .5) * step
        c = np.array([np.interp(t, s, p[:, j]) for j in range(3)])
        d = unit(np.array([np.interp(min(t + .05, s[-1]), s, p[:, j]) - np.interp(max(t - .05, 0), s, p[:, j]) for j in range(3)]))
        u = np.asarray(face, float)
        u = unit(u - d * (u @ d))
        v = np.cross(d, u)
        a = (pi / 2 if i % 2 else 0) + r.normal(0, .14)
        w = u * np.cos(a) + v * np.sin(a)
        d2 = unit(d + w * r.normal(0, .05))
        out.append(c)
        if i in skip:
            continue
        l, b = link / 2 * r.uniform(.96, 1.03) - R, wide / 2 - R
        th = np.linspace(0, 2 * pi, n * 2 + 1)
        x, y = b * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .75, (l - b) * np.clip(np.sin(th) * 2.2, -1, 1) + b * np.sin(th)
        k.rope(c + w * x[:, None] + d2 * y[:, None], cord, piece, sides=sides, tol=tol, cap=(False, False))
    return np.array(out)


def spike(k, a, b, w, piece, cord='铁', head=None):
    """一根打进木头、石头里的铁钉子：从 a（钉头）到 b（尖）；head = 钉头朝哪边弯个钩"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = [b, a]
    if head is not None:
        h = np.asarray(head, float)
        d = unit(a - b)
        p += [a + d * .02 + h * .012, a + d * .015 + h * .042, a - d * .02 + h * .050]
    k.rope(smooth(np.array(p), .01) if len(p) > 2 else np.array(p), cord, piece, sides=5, tol=.003, scale=w, taper=(.35, .9))


def plank_x(k, xa, xb, z, w, h, seed, piece='a', y=0.0, faces=330, dip=0.0, roll=0.0, **kw):
    """顺着走的长板：从 xa 到 xb，正中在 z，面在 y（两头可以不一样高：y = (左, 右)）"""
    r = np.random.default_rng(seed)
    y0, y1 = (y, y) if np.isscalar(y) else y
    q = dict(kind=BOARD, e0=AXED, x0=.02, e1=SAWN, wane=r.uniform(.012, .022), edge=r.uniform(.010, .016), cup=r.normal(.004, .004), bowb=dip, bowa=r.normal(0, .012), twist=r.normal(0, .03), tone=r.uniform(.78, 1.08), warm=r.uniform(0, .5), rot=r.choice([0, .15, .3]),
             pitha=r.uniform(-.08, .08), pithb=r.uniform(-.15, .0), soak0=r.uniform(.4, .9), soak0l=.16, soak1=r.uniform(.4, .9), soak1l=.16, seed=seed)
    q.update(kw)
    p = k.wood((xa, y0 - h / 2, z), (xb, y1 - h / 2, z + r.normal(0, .02)), (0, np.cos(roll), np.sin(roll)), w, h, piece, faces, (.42, 1, 1), **q)
    for _ in range(r.integers(1, 4)):
        p.split(90 + r.uniform(-60, 60), p.L - r.uniform(.2, .9), p.L + r.uniform(.1, .3), r.uniform(.005, .012), r.uniform(.03, .06), int(r.integers(1, 99)))
    p.split(90 + r.uniform(-60, 60), -.2, r.uniform(.2, .8), r.uniform(.005, .011), .05, int(r.integers(1, 99)))
    for _ in range(r.integers(1, 4)):
        p.knot(r.uniform(.1, .9) * p.L, 90 + r.uniform(-60, 60), r.uniform(.013, .024))
    return p


# ---------------- 铁链吊着的 ----------------

def gallery_chain(k):
    """栈道，4 米，外沿是吊着的：崖上高处伸出两根短梁，各挂一根铁链下来，兜住底下横木的外头；里头搭在崖上的矮桩上。板是顺着走的长板，一头翘了。
    右边那根链子断过一环，拿麻绳补的。原点在这一段正中、走的面上"""
    r = np.random.default_rng(404)
    k.cord('捆', .0215, old=.7); k.cord('扎', .0140); k.cord('铁', .0118, kind=IRON, P=.9, high=44, old=.5)
    N, FR = 'a', (.42, 1, 1)
    # 高处的两根短梁：左边圆的翘头，右边砍方的，头上开了个浅口卡链子
    u1 = k.wood((-1.34, 2.66, -1.95), (-1.28, 2.80, .98), (0, 1, 0), .235, None, N, 760, FR, kind=ROUND, wane=.09, facet=.002, sa=.88, e1=AXED, x1=.05, lb1=-.12, bowb=.03, soak1=.6, soak1l=.12, soak0=.9, soak0l=.7, seed=401, tone=.95)
    u1.split(200, 2.2, 3.3, .015, .10, 1).split(330, 1.9, 3.2, .010, .07, 2).split(60, 2.4, 3.3, .009, .06, 3).knot(2.2, 170, .024).groove(2.80, .035, .016)
    u2 = k.wood((1.20, 2.60, -1.95), (1.30, 2.63, 1.02), (0, 1, 0), .215, .225, N, 760, FR, kind=HEWN, edge=.020, wane=.05, facet=.0045, e1=ROTTEN, x1=.05, soak1=.9, soak1l=.2, soak0=.9, soak0l=.7, rot=.25, seed=402, tone=.9)
    u2.split(255, 1.9, 3.3, .015, .10, 4).split(10, 2.2, 3.2, .010, .07, 5).groove(2.82, .04, .014).knot(2.35, 95, .020)
    socket(k, -1.33, 2.67, .135, .135, (.56, .52, .46), N, 411, roll=6)
    socket(k, 1.22, 2.60, .125, .130, (.50, .54, .46), N, 412, roll=-5)
    # 底下的横木：链子兜着外头，里头搭在崖上的矮桩上
    t1 = k.wood((-1.30, -.168, -1.32), (-1.26, -.180, 1.06), (0, 1, 0), .205, None, N, 620, FR, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.04, la1=.1, soak1=.7, soak1l=.12, seed=403, tone=.95)
    t1.split(210, 1.6, 2.6, .013, .09, 1).split(320, 1.5, 2.5, .009, .06, 2).groove(2.24, .035, .012).knot(1.9, 140, .020)
    t2 = k.wood((1.22, -.158, -1.32), (1.30, -.172, 1.08), (0, 1, 0), .190, .195, N, 620, FR, kind=HEWN, edge=.018, wane=.05, facet=.004, e1=SAWN, soak1=.9, soak1l=.2, rot=.2, seed=404, tone=.88)
    t2.split(265, 1.4, 2.6, .014, .09, 3).split(180, 1.7, 2.6, .009, .06, 4).groove(2.24, .035, .010)
    for x, sd in ((-1.36, 1), (1.32, 2)):                                   # 崖上的矮桩，托着横木的里头
        k.wood((x, -.42, -1.95), (x + .02, -.36, -.72), (0, 1, 0), .20, None, N, 300, FR, kind=ROUND, wane=.10, facet=.002, e1=[SNAPPED, AXED][sd - 1], x1=.08, soak=.45, seed=404 + sd, tone=.8)
    m = k.wood((-.06, -.150, -1.16), (.02, -.165, .92), (0, 1, 0), .145, None, N, 420, FR, kind=ROUND, wane=.12, facet=.002, sa=.86, e1=AXED, x1=.03, soak1=.6, soak1l=.1, seed=407, tone=1.0)
    m.split(230, 1.6, 2.5, .010, .06, 5)
    # 顺着走的长板：五溜，接头错开。最外头那溜当中断了一截，右头翘起来
    H = [(-1.985, .62, -.98, .40, .055), (.66, 1.985, -.97, .37, .050), (-1.985, 1.985, -.555, .39, .062), (-1.985, -.30, -.125, .41, .055), (-.27, 1.985, -.14, .38, .060), (-1.985, 1.52, .295, .40, .058)]
    for i, (x0, x1, z, w, h) in enumerate(H):
        p = plank_x(k, x0, x1, z, w, h, 420 + i, N, y=r.normal(-.002, .004), faces=300, dip=-.012 if x1 - x0 > 2.5 else 0, e1=[SAWN, SAWN, SAWN, AXED, SAWN, SNAPPED][i], x1=[0, 0, 0, .03, 0, .16][i])
        for x in (-1.28, -.02, 1.26):
            t = x - x0
            if .06 < t < p.L - .06:
                for c in (-.28, .27):
                    p.nail(90, t + r.normal(0, .012), c * w, .012, .004).stain(90, t, t + r.choice([-1, 1]) * r.uniform(.10, .22), c * w, .015, .75)
        p.shine(90, p.L * .5, .9, .8, w * .4)
    f1 = plank_x(k, -1.985, .52, .715, .36, .064, 430, N, y=(0, -.004), faces=460, dip=-.015, e0=SAWN, e1=SNAPPED, x1=.24, tone=1.0)
    f1.bite(-20, .95, .22, .05, .06, 3).nail(90, .70, -.08, .012).nail(90, .73, .09, .012).nail(90, 1.95, .02, .012).stain(90, .70, .95, -.08)
    f2 = plank_x(k, .60, 2.02, .72, .33, .058, 431, N, y=(.105, -.012), faces=420, roll=.03, e0=AXED, x0=.05, e1=SAWN, tone=1.12)
    f2.split(100, -.2, .85, .013, .08, 7).nail(90, .72, .07, .012).hole(.14, -.06, .013).stain(90, .14, .34, -.06)
    # 铁链：从高处的梁头下来，兜住横木的外头
    for (u, tu), (t, tt), sd, mend in (((u1, 2.80), (t1, 2.24), 5, None), ((u2, 2.82), (t2, 2.24), 6, 9)):
        hi = u.loop(tu, .013, turns=1.15, start=pi * 1.05, pitch=.03, n=16)
        lo = t.loop(tt, .013, turns=1.15, start=pi * .05, pitch=.03, n=16)
        a, b = u.at(tu, 0, -u.hb - .02) + [0, 0, .01], t.at(tt, 0, t.hb + .02) + [0, 0, .01]
        mid = (a + b) / 2 + [r.normal(0, .02), 0, .015]
        line = smooth(np.array([a + [0, .02, 0], mid, b + [0, -.02, 0]]), .02)
        got = chain(k, line, '铁', N, seed=sd, skip=() if mend is None else (mend, mend + 1))
        chain(k, hi, '铁', N, link=.13, wide=.075, seed=sd + 10, face=(1, 0, 0), sides=4, n=8)
        chain(k, lo, '铁', N, link=.13, wide=.075, seed=sd + 20, face=(1, 0, 0), sides=4, n=8)
        if mend is not None:                                               # 断的那两环拿麻绳来回穿了几道补上
            c0, c1 = got[mend - 1], got[mend + 2]
            w = np.linspace(0, 1, 60)
            ring = np.stack([(c0[0] + c1[0]) / 2 + .030 * np.sin(w * 2 * pi * 3.4) + np.linspace(-.012, .012, 60), (c0[1] + c1[1]) / 2 + (abs(c0[1] - c1[1]) / 2 + .012) * np.cos(w * 2 * pi * 3.4), (c0[2] + c1[2]) / 2 + .016 * np.sin(w * 2 * pi * 3.4 + 1.1)], 1)
            wrap = coil((c0 + c1) / 2, [0, 1, 0], .046, 2.6, .029, start=0, n=10, up=(1, 0, 0))
            e = dangle(wrap[-1], [.5, -.5, .6], .30, n=8, stiff=.25, seed=9, wob=.07)
            k.rope(join(smooth(ring[::3], .02), smooth(np.array([ring[-1], wrap[0]]), .02), wrap, e), '扎', N, sides=5, tol=.004)
            k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.10, scale=.7, seed=4)
    # 右头翘起来的板底下别了一道绳，左边链子脚上挂着一截旧绳
    q = knot(t1, 2.02, .0215, 2.4, .045, start=pi * .9, n=16)
    e = dangle(q[-1], q[-1] - q[-2], .85, n=12, stiff=.22, seed=14, wob=.05)
    k.rope(join(q, e), '捆', N, sides=6)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.17, scale=.82, seed=15)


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
    # 崖上打的木橛子和绳：五根橛子，一根松了往下耷拉，绳子从左到右一道一道坠着
    pegs = []
    for i, (x, y, dy, w, z1) in enumerate([(-1.88, 1.06, .10, .078, -.98), (-.92, 1.00, .08, .070, -1.02), (.16, .94, -.10, .074, -.96), (1.02, 1.05, .09, .066, -1.04), (1.90, 1.02, .07, .080, -.99)]):
        p = k.wood((x, y - dy * .3, -1.92), (x + r.normal(0, .015), y + dy, z1), (0, 1, 0), w, None, N, 190, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, sa=.9, e1=AXED, x1=.02, soak0=.8, soak0l=.6, seed=470 + i, tone=1.0)
        pegs.append(p)
    pts = []
    for i, p in enumerate(pegs):
        t = p.L - .10
        q = p.loop(t, .0235, turns=1.3 if i in (1, 3) else 2.2 if i in (0, 4) else .6, start=pi * .5 if i else pi * .1, pitch=-.05, n=14)
        pts.append(q)
    path = pts[0]
    for i in range(1, 5):
        a, b = path[-1], pts[i][0]
        path = join(path, sag(a, b, [.0, .17, .10, .20, .09][i], n=16, off=[0, .1, -.1, .1, 0][i])[1:-1], pts[i])
    e = dangle(path[-1], path[-1] - path[-2], .62, n=10, stiff=.22, seed=8, wob=.05)
    k.rope(join(path, e), '捆', N, sides=6, tol=.0035)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.16, scale=.8, seed=9)
    # 断梁底下还吊着一截老绳
    q = b2.loop(1.35, .0235, turns=1.6, start=pi * .4, pitch=.05, n=16)
    e = dangle(q[-1], q[-1] - q[-2], 1.25, n=14, stiff=.2, seed=18, wob=.06)
    k.rope(join(q, e), '捆', N, sides=6)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.2, scale=.85, seed=19)


SETS.update(zc_gallery_chain=gallery_chain, zc_gallery_gap=gallery_gap)
