"""第三批：塌进水里的木头路沿、踢下来的梯子、浮桥、石头砸穿的一段栈道、枯井里往下爬的。先把 ropeways.py 的头看一眼，用法都在那儿"""
from ropeways import *

vec = lambda w: np.array([w.Tx, w.Ty, w.Tz])


# ---------------- 塌进水里的木头路沿 ----------------

def fence_slump(k):
    """路沿当年钉过一排矮桩、横着挡两道板，兜着路底下的碎石；土吃了水往外拱，当中塌下去一口。2.5 米宽，原点在正中，y = 0 是路面，z = 0 是人走的那条线，水在 -0.38。
    左头还站着：粗桩往左歪，后头两道板还在；当中那块长板一头搁在路沿上，一头扎进水里；它右边的桩让土推得往右倒，跟板叉开一个口，碎石从口子里淌下来；右头剩一根烂桩。
    左桩脖子上缠着一截旧绳，断头漂在水上。水底下只做到水面往下二十厘米"""
    r = np.random.default_rng(611)
    k.cord('粗', .0180, old=.8, dirt=.7); k.cord('扎', .0125, old=.8, dirt=.7)
    N, W, LOW = 'a', -.38, -.575
    post = lambda a, b, w, sd, f=460, **kw: k.wood(a, b, (0, 0, 1), w, None, N, f, (1, 1, 1), **dict(dict(kind=ROUND, wane=.11, facet=.0030, sa=.94, soak=.35, soak0=1, soak0l=.62, moss=.5, seed=sd), **kw))
    s1 = post((-.92, LOW, 2.00), (-1.07, .275, 1.90), .150, 1101, e1=AXED, x1=.07, la1=.30, tone=.86, rot=.15)
    s1.split(78, .30, .95, .020, .09, 1).split(118, .10, .60, .011, .06, 2).knot(.52, 58, .022)
    s2 = post((-.62, LOW, 2.00), (-.45, -.205, 2.02), .125, 1102, 260, e1=ROTTEN, x1=.05, tone=.78, rot=.4)
    s3 = post((.31, LOW, 2.12), (1.00, .235, 2.20), .135, 1103, e1=SNAPPED, x1=.15, tone=.84, rot=.3)
    s3.split(95, .35, 1.02, .018, .08, 3).split(60, .15, .70, .010, .05, 4).knot(.66, 118, .020)
    s4 = post((1.13, LOW, 1.96), (1.21, -.045, 1.99), .135, 1104, 340, e1=ROTTEN, x1=.08, tone=.72, rot=.5, soak1=.9, soak1l=.2)
    s4.split(88, .18, .55, .018, .08, 5)
    # 还挡着的两道板：左边一上一下
    b1 = k.wood((-1.24, -.112, 1.79), (-.50, -.140, 1.83), (0, .10, 1), .200, .050, N, 300, (.6, 1, 1), edge=.012, wane=.018, bowb=.012, e0=ROTTEN, x0=.06, la0=.30, e1=SNAPPED, x1=.10, soak=.5, seed=1111, tone=.80, rot=.25, cup=.008)
    b1.nail(90, .22, .05).nail(90, .24, -.05).split(90, .35, .72, .010, .04, 6)
    b2 = k.wood((-1.13, -.318, 1.87), (-.10, -.400, 1.91), (0, .12, 1), .215, .048, N, 300, (.6, 1, 1), edge=.012, wane=.022, bowb=.016, e0=SNAPPED, x0=.12, e1=SNAPPED, x1=.16, soak=.9, seed=1112, tone=.70, rot=.4)
    b3 = k.wood((.90, -.175, 1.82), (1.25, -.125, 1.80), (0, .10, 1), .190, .046, N, 220, (.6, 1, 1), edge=.012, wane=.016, e0=SNAPPED, x0=.12, soak=.5, seed=1113, tone=.78, rot=.35)
    # 当中掉下来的长板：一头还搁在路沿上，斜着扎进水里，正面朝右上，接得着天光
    b4 = k.wood((-.84, .050, 1.70), (.50, -.535, 2.40), (.36, 1, .26), .255, .054, N, 460, (.6, 1, 1), edge=.012, wane=.022, bowb=-.022, twist=.18, e0=AXED, x0=.02, e1=ROTTEN, x1=.05, soak=.1, soak1=1, soak1l=.30, seed=1114, tone=.30, rot=.25, moss=.6)
    b4.split(85, .10, .80, .012, .05, 7).split(98, .70, 1.40, .010, .05, 8).knot(.45, 70, .022).nail(90, .12, .06).nail(90, .14, -.05).bite(172, .95, .14, .05, .05, 3)
    # 从口子里淌下来的碎石：路底下垫的，顶上还跟路一般高，越往下越散，一直淌进水里
    S = [((.10, -.070, 1.70), (.44, .17, .36), (14, 14, -7)), ((.50, -.085, 1.72), (.38, .15, .34), (-24, 16, 9)), ((.30, -.185, 1.88), (.40, .16, .32), (8, 20, -5)), ((.74, -.190, 1.86), (.32, .15, .28), (-34, 18, 12)),
         ((.04, -.290, 1.98), (.32, .15, .28), (32, 18, -11)), ((.52, -.300, 2.04), (.36, .16, .30), (-12, 20, 6)), ((.86, -.350, 2.04), (.24, .13, .22), (24, 14, 10)), ((.24, -.400, 2.22), (.28, .14, .24), (-28, 14, -6)), ((.66, -.420, 2.26), (.22, .12, .20), (16, 10, 8))]
    for i, (at, sz, tn) in enumerate(S):
        k.rock(at, sz, tn, N, 150, seed=1121 + i, soak=.85, moss=.6, tone=.24, edge=.018)
    # 左桩脖子上还缠着一截旧绳，断头垂下来泡在水里，顺着水漂开
    a = s1.loop(.63, .0180, turns=3.4, start=pi / 2 - .15 * 2 * pi, pitch=.038, n=30)[::-1]
    e = a[-1]
    drop = smooth(np.array([e, e + [.055, -.05, .06], e + [.085, -.20, .09], [e[0] + .10, W + .10, e[2] + .13], [e[0] + .14, W + .002, e[2] + .20], [e[0] + .27, W - .006, e[2] + .33], [e[0] + .46, W - .006, e[2] + .35], [e[0] + .60, W - .006, e[2] + .47], [e[0] + .76, W - .008, e[2] + .66]]), .02)
    q = k.rope(np.concatenate([a, drop[1:]]), '粗', N, sides=7, swing=[(a[-1], drop[int(len(drop) * .36)], .22)])
    k.fray(drop[-1], drop[-1] - drop[-2], '扎', N, n=3, long=.16, scale=.8, seed=5, floor=W - .016)


SETS.update(zc_fence_slump=fence_slump)


# ---------------- 踢下来的梯子 ----------------

def frame(at, T, A):
    """一件硬东西自己的架子：T = 顺着长朝哪，A = 横着朝哪。返回 P(长, 横, 厚) 和三根轴，厚朝人踩的那面"""
    T = unit(np.asarray(T, float)); A = np.asarray(A, float); A = unit(A - T * (A @ T)); B = np.cross(A, T)
    o = np.asarray(at, float)
    return (lambda t, s=0.0, n=0.0: o + T * t + A * s + B * n), T, A, B


deg = lambda a: (float(np.cos(np.radians(a))), float(np.sin(np.radians(a))))
# 收着：脚朝右翘 10 度，自己拧着 48 度，从侧面看得见横档。放下：崖面朝右、朝镜头各半，脚往外站出 1.5 米，横档放平
UP_ = dict(T=(deg(10)[0], deg(10)[1], 0), A=(deg(48)[1] * deg(10)[1], -deg(48)[1] * deg(10)[0], deg(48)[0]), slip=0.0)
DOWN_ = dict(T=(.96, -4.30, 1.15), A=(-deg(50)[1], .03, deg(50)[0]), slip=1.30)


def ladder_drop(k, pose=UP_, rope=True):
    """踢下来的梯子，一条捷径。原点在上头那层的崖沿：崖在左边，y = 0 是上头的路面，下头的路面在 -4。
    _a 崖沿上一根带杈的桩，让梯子压得往外歪；左边两米外一根斜着打的橛子；_b 梯子，当中搁在杈上，脚伸在半空里翘着；_c 收着的时候那根绷直的绳，把梯子头拽在橛子上；_d 放下以后松了的绳。
    把橛子踢掉，梯子一头栽下去，脚落在下头的路上，头还靠在杈上。
    梯子是一根树干从当中劈开、撑着做的：头上一米没劈，铁箍箍着，往下越张越开，横档穿在眼里；断了一档，换过一档是拿绳捆上去的歪树枝"""
    r = np.random.default_rng(621)
    k.cord('粗', .0200, old=.6, dirt=.5); k.cord('扎', .0130, old=.7); k.cord('铁', .0085, kind=IRON)
    Lx, HEAD = 5.50, 1.90                                                    # 全长；收着的时候杈在离头多远
    N = 'a'
    CR = np.array([.02, .62, -.42])                                          # 杈心
    post = k.wood((-.27, -.45, -.46), (-.005, .50, -.425), (0, 0, 1), .175, None, N, 620, (1, 1, 1), kind=ROUND, wane=.12, facet=.0028, sa=1.02, e1=AXED, x1=.03, soak0=1, soak0l=.72, flare=.5, seed=1201, tone=.92)
    post.split(80, .25, .92, .014, .07, 1).knot(.70, 60, .024).knot(.44, 118, .019)
    p1 = k.wood((-.050, .34, -.44), (-.185, 1.04, -.71), (0, 0, 1), .108, None, N, 380, (1, 1, 1), kind=ROUND, wane=.10, sa=.74, e1=SNAPPED, x1=.09, bowa=.035, seed=1202, tone=.95)
    p2 = k.wood((-.025, .34, -.42), (.185, .93, -.155), (0, 0, 1), .120, None, N, 380, (1, 1, 1), kind=ROUND, wane=.10, sa=.80, e1=AXED, x1=.06, la1=.3, bowa=-.030, seed=1203, tone=1.0)
    p1.split(85, .2, .6, .009, .05, 2); p2.knot(.34, 70, .018).groove(.22, .12, .014)
    pack(k, [((-.44, .03, -.28), (.42, .28, .34)), ((-.21, .00, -.16), (.30, .18, .26)), ((-.20, .02, -.72), (.36, .24, .28)), ((-.56, .0, -.60), (.28, .18, .26))], N, 1211, 170)
    PEG = np.array([-2.18, .0, -.34])
    peg = k.wood(PEG + [.14, -.40, 0], PEG + [-.13, .36, .02], (0, 0, 1), .098, None, N, 340, (1, 1, 1), kind=ROUND, wane=.08, sa=1.05, e1=AXED, x1=.04, seed=1204, tone=1.02, soak0=1, soak0l=.42)
    peg.split(85, .45, .9, .012, .06, 3).knot(.62, 62, .016)
    pack(k, [((-2.38, .01, -.18), (.30, .19, .26)), ((-2.02, -.01, -.50), (.26, .16, .22))], N, 1215, 150)

    # 梯子：自己的架子，t 从头到脚，s 横着，n 朝上（人踩的那面）
    P, T, A, B = frame(CR, pose['T'], pose['A'])
    off = HEAD - pose['slip']
    Q = lambda t, s=0.0, n=0.0: P(t - off, s, n + .075)
    N = 'b'
    top = k.wood(Q(0), Q(1.30, 0, 0), B, .150, .146, N, 520, (1, 1, 1), kind=ROUND, wane=.09, facet=.0030, e0=ROTTEN, x0=.05, e1=SNAPPED, x1=.10, seed=1221, tone=.96, rot=.1, soak0=.8, soak0l=.12)
    top.split(5, .78, 1.45, .030, .16, 1).split(185, .84, 1.45, .026, .16, 2).knot(.46, 70, .022).groove(.26, .07, .010).shine(90, .62, .22, .6)
    half = lambda t: max(0.0, .036 + (t - .92) * .064)                          # 劈口往下，两条帮子各离正中多远
    rails = []
    for j, sg in enumerate((-1, 1)):
        w = k.wood(Q(.86, sg * .020), Q(Lx + (.04 if sg > 0 else 0), sg * half(Lx)), -A * sg, .128, .120, N, 700, (.6, 1, 1), kind=HALF, edge=.010, wane=.08, facet=.0030, sa=1.16, sb=1.10, bowb=-.045, wava=.012, e0=AXED, x0=.02, e1=AXED if sg < 0 else ROTTEN, x1=.05,
                   soak1=1, soak1l=.55, seed=1222 + j, tone=(1.0, .90)[j], rot=(0, .15)[j])
        w.split(86, .5, 1.9, .009, .04, 4 + j).split(100, 2.4, 4.0, .009, .04, 6 + j).knot((1.6, 2.9)[j], 260, .020).knot((3.6, 1.2)[j], 230, .017)
        rails.append(w)
    # 横档：十一档，长短粗细各不一样
    tt = np.cumsum([0, .355, .37, .34, .385, .35, .36, .375, .345, .37, .36]) + 1.42
    for i, t in enumerate(tt):
        h = half(t) + .045
        if i == 7: continue                                                    # 这一档换过，后头另捆
        e0, e1 = r.uniform(.035, .075, 2)
        d = r.uniform(.040, .052)
        lean = r.uniform(-.012, .012)
        if i == 4:                                                             # 断了的：两头各剩一截
            k.wood(Q(t, -h - e0, .0), Q(t + .01, -h + .17, .006), B, d, None, N, 90, (1, 1, 1), kind=ROUND, wane=.07, e0=AXED, x0=.01, e1=SNAPPED, x1=.07, seed=1230 + i, tone=.92)
            k.wood(Q(t + .02, h - .10, -.012), Q(t + .01, h + e1, .0), B, d, None, N, 80, (1, 1, 1), kind=ROUND, wane=.07, e1=AXED, x1=.01, e0=SNAPPED, x0=.06, seed=1240 + i, tone=.92)
            continue
        w = k.wood(Q(t - lean, -h - e0), Q(t + lean, h + e1), B, d, None, N, 110, (1, 1, 1), kind=ROUND, wane=.06, bowb=r.uniform(-.010, .004), e0=AXED, x0=.012, e1=AXED, x1=.012, seed=1230 + i, tone=r.uniform(.92, 1.10))
        w.shine(90, w.L / 2, .10, .9, .05)
    t = tt[7]
    h = half(t) + .05
    new = k.wood(Q(t - .05, -h - .13, .085), Q(t + .06, h + .20, .080), B, .058, None, N, 170, (1, 1, 1), kind=ROUND, wane=.12, bowa=.035, bowb=.012, e0=AXED, x0=.03, e1=SNAPPED, x1=.06, seed=1251, tone=1.12)
    for j, w in enumerate(rails):
        c = new.at(new.L * (.23, .72)[j])
        s = float((c - np.array([w.Ox, w.Oy, w.Oz])) @ np.array([w.Tx, w.Ty, w.Tz]))
        q = crosslash(w.at(s), vec(w), .062, c, vec(new), .029, .0130, (2.2, 1.6), .027, n=16)
        k.rope(q, '扎', N, sides=5, tol=.0050)
    # 没劈的那头：劈口上勒四道绳，再上头一道铁箍
    k.rope(top.loop(.98, .0130, turns=4.4, start=.6, pitch=.027, n=26), '扎', N, sides=5, tol=.0045)
    k.rope(top.loop(.80, .0085, turns=2.05, start=2.0, pitch=.017, n=26), '铁', N, sides=5)
    if not rope:
        return top, peg, Q
    if pose is UP_:                                                            # 绷直的绳：梯子头上一个双套结，斜着往下，套在橛子上
        N = 'c'
        a = top.loop(.26, .0200, turns=2.6, start=pi, pitch=.042, n=26)
        b = peg.loop(.60, .0200, turns=1.7, start=pi / 2, pitch=.041, n=26)
        k.rope(np.concatenate([a, sag(a[-1], b[0], .012, 12)[1:-1], b]), '粗', N, sides=7)
        tail = dangle(b[-1], b[-1] - b[-2], .55, n=12, stiff=.20, seed=31, wob=.05, floor=.022)
        k.rope(tail, '粗', N, sides=7, cap=(False, True)); k.fray(tail[-1], tail[-1] - tail[-2], '扎', N, n=4, long=.18, seed=32, floor=.014)
    else:                                                                      # 松了：还拴在梯子头上，搭在杈上垂下来，绳套拖在地上
        N = 'd'
        a = top.loop(.26, .0200, turns=2.6, start=pi, pitch=.042, n=26)
        e = a[-1]
        p = smooth(np.array([e, e + [-.10, -.10, .10], e + [-.20, -.45, .16], [e[0] - .30, .16, e[2] + .20], [e[0] - .46, .024, e[2] + .24], [e[0] - .80, .021, e[2] + .16], [e[0] - 1.02, .021, e[2] + .30], [e[0] - .90, .021, e[2] + .46], [e[0] - .70, .034, e[2] + .34], [e[0] - .92, .046, e[2] + .18]]), .02)
        k.rope(np.concatenate([a, p[1:]]), '粗', N, sides=7, swing=[(a[-1], p[int(len(p) * .32)], .25)])


SETS.update(zc_ladder_drop=ladder_drop)


# ---------------- 浮桥 ----------------

def cask(k, at, ax, up, L, Re, Rm, n, piece, sd, low=None, heads=(True, False), tone=.85, faces=170, gone=(), hoops=(-.40, -.17, .19, .41)):
    """箍桶：正中在哪，轴朝哪，长 L，两头半径 Re，肚子半径 Rm，n 条桶板。low = 比这儿低的桶板不做（埋在水里的）；heads = 轴的那头、这头要不要桶底；gone = 第几条桶板掉了"""
    r = np.random.default_rng(sd)
    ax = unit(np.asarray(ax, float)); X = unit(np.asarray(up, float) - ax * (np.asarray(up, float) @ ax)); Z = np.cross(ax, X); at = np.asarray(at, float)
    W = np.clip(r.normal(1, .17, n), .70, 1.35); W = W / W.sum() * 2 * pi
    rad = lambda u: Re + (Rm - Re) * (1 - (2 * u) ** 2)                       # u = -.5 … .5
    P = lambda a, u, d=0.0: at + ax * (u * L) + (X * np.cos(a) + Z * np.sin(a)) * (rad(u) + d)
    a, W0 = 0.0, W[0] / 2                                                    # 头一条正好在顶上
    for i in range(n):
        m, a = a + W[i] / 2 - W0, a + W[i]
        if i in gone or (low is not None and max(P(m, 0)[1], P(m, -.5)[1], P(m, .5)[1]) < low):
            continue
        d = X * np.cos(m) + Z * np.sin(m)
        e = r.uniform(-.012, .012, 2)
        p = k.wood(P(m, -.5) - ax * e[0], P(m, .5) + ax * e[1], d, W[i] * (Re + Rm) / 2 + .004, r.uniform(.026, .034), piece, faces, (.8, 1, 1), kind=BOARD, wane=.005, edge=.007, facet=.0014, bowb=Rm - Re, cup=-W[i] ** 2 * Rm / 8,
                   e0=SAWN, e1=SAWN, tone=tone * r.uniform(.82, 1.14), soak=.45, rot=r.choice([0, .15, .3]), seed=sd * 40 + i, pithb=-.09, pitha=r.uniform(-.05, .05), moss=.6)
        if r.random() < .4: p.split(90 + r.uniform(-40, 40), p.L * r.uniform(.4, .7), p.L + .2, .006, .03, i + 1)
    for e, on in zip((.5, -.5), heads):                                      # 桶底：几块板，两头照着圆边斜着锯
        if not on: continue
        s, h = (1 if e > 0 else -1), Re - .006
        c = at + ax * (e * L - s * .045)
        H = lambda z: np.sqrt(max(h * h - z * z, 1e-4))
        for j, (z, w) in enumerate(((-.76, .44), (-.29, .48), (.19, .46), (.71, .54))):
            z, w = z * h, w * h
            o, q = min(z + w / 2, h * .985), max(z - w / 2, -h * .985)
            m_, f = (H(o) + H(q)) / 2, (H(q) - H(o)) / w
            b = k.wood(c + X * z - Z * m_, c + X * z + Z * m_, ax * s, w + .003, .026, piece, 120, (.6, 1, 1), kind=BOARD, wane=.003, edge=.005, tone=tone * r.uniform(.8, 1.05), soak=.5, seed=sd * 40 + 30 + j + 5 * (s > 0))
            g = f * float(np.sign(np.array([b.Ax, b.Ay, b.Az]) @ X))
            b.q.update(la0=float(g), la1=float(g))
    for y in hoops:
        g = np.linspace(-pi, pi, 41)
        q = np.array([P(t, y + .012 * np.cos(t - sd), .024) for t in g])
        q = q if low is None else q[q[:, 1] > low - .05]                      # 水里的那半圈不做
        k.rope(q, '箍', piece, sides=4, tol=.0024, cap=(False, False))
    return P


def sling_float(k):
    """浮桥，跨 8 米。原点在桥正中，两头的路面 y = 0，水在 -0.6。四个浮的东西各是各的：左边两只箍桶横躺着，浮得最高；当中四根圆木捆成一排，吃透了水，压得最低，板子离水只有两巴掌；
    往右一只桶脸朝镜头，漏了水，沉下去一半；最右是一整截枯树，后头一根枝子折了还翘着。圆木和桶当中原来还有一只，早漂走了，只剩两条长板跨着，板边上耷拉一个空绳圈。一根牵绳从左岸的桩坠进水里，再起来拴到右岸的树桩上"""
    r = np.random.default_rng(631)
    k.cord('粗', .0225, old=.7, dirt=.6); k.cord('扎', .0150, old=.75, dirt=.6); k.cord('箍', .0130, kind=IRON, P=1.2, high=44, old=.7)
    W, N = -.60, 'b'
    plank = lambda a, b, w, h, sd, f=300, up=(0, 1, 0), **kw: k.wood(a, b, up, w, h, N, f, (.6, 1, 1), **dict(dict(edge=r.uniform(.009, .014), wane=r.uniform(.012, .022), bowb=-.010, cup=r.normal(.002, .004), tone=r.uniform(.78, 1.05), rot=float(r.choice([0, .15, .3])), soak=.15, seed=sd), **kw))
    pole = lambda a, b, w, sd, f=220, **kw: k.wood(a, b, (0, 1, 0), w, None, N, f, (.6, 1, 1), **dict(dict(kind=ROUND, wane=.10, facet=.0024, e0=AXED, x0=.02, e1=AXED, x1=.02, tone=r.uniform(.8, 1.0), soak=.4, seed=sd), **kw))
    tie = lambda pts, turns=2.4, start=(0, 1, 0), n=20, cord='扎', axis=(1, 0, 0): k.rope(girdle(pts, axis, k.cords[cord]['R'], turns, 2.08 * k.cords[cord]['R'], start=start, n=n), cord, N, sides=5, tol=.0060)
    # 左边两只桶：前头那只大，后头那只歪一点；上头两根横杆
    cask(k, (-2.66, -.515, .60), (1, .04, .42), (0, 1, 0), 1.16, .262, .368, 15, N, 11, low=W - .16, heads=(True, True))
    cask(k, (-2.56, -.520, -.52), (1, -.05, -.20), (0, 1, 0), 1.05, .265, .350, 14, N, 12, low=W - .16, heads=(True, True), tone=.75, faces=110)
    c1 = pole((-3.05, -.112, .98), (-2.99, -.107, -.98), .105, 1301); c2 = pole((-2.27, -.150, 1.14), (-2.34, -.142, -.92), .098, 1302)
    tie([(c1.at(.58), .0525), ([-3.03, -.525, .46], .345, (0, 0, 1), .372)]); tie([(c2.at(.24), .049), ([-2.28, -.505, .74], .350, (0, 0, 1), .378)], 3.4, start=(0, 0, 1)); tie([(c1.at(1.50), .0525), ([-3.0, -.51, -.46], .335)], 2.2)
    # 当中四根圆木：粗细不一样，头子朝镜头，出来的长短也不一样；一前一后两根横杆压着捆
    logs = [k.wood((x, W + y, z0), (x + dx, W + y + .01, z1), (0, 1, 0), d, None, N, 420, (.5, 1, 1), kind=ROUND, wane=.10, facet=.0030, e0=e0, x0=.04, e1=SAWN, tone=t, soak=.55, rot=rt, seed=1311 + i, pitha=pa, pithb=pb)
            for i, (x, dx, y, z0, z1, d, e0, t, rt, pa, pb) in enumerate(((-1.19, .03, -.030, 1.12, -.98, .335, SAWN, .92, 0, .02, .03), (-.84, -.02, -.055, .93, -1.05, .29, AXED, .82, .2, -.03, .02), (-.47, .02, -.022, 1.26, -.90, .40, SAWN, 1.0, .1, .04, -.02), (-.09, .0, -.045, 1.00, -1.0, .30, ROTTEN, .78, .5, .0, .03)))]
    for w in logs: w.split(80, .0, .5, .012, .07, 2)
    c3 = pole((-1.50, -.415, .84), (.24, -.400, .80), .088, 1303); c4 = pole((-1.44, -.412, -.80), (.22, -.405, -.84), .094, 1304)
    for c, js in ((c3, (0, 2, 3)), (c4, (0, 2))):
        for j in js:
            w = logs[j]; a_ = c.at((w.Ox - c.Ox) / c.Tx); b_ = w.at((w.Oz - a_[2]) / -w.Tz)
            k.rope(crosslash(a_, vec(c), c.ha, b_, vec(w), w.ha, .0150, (1.7, 1.2), .031, n=16), '扎', N, sides=5, tol=.0060)
    # 往右那只桶：脸朝镜头，歪着沉下去一半；两肩上各搁一根杆子，左边那根探出来
    cask(k, (1.42, -.655, .12), (.10, .13, 1), (0, 1, 0), 1.22, .300, .375, 15, N, 13, low=W - .16, heads=(True, True), tone=.70, gone=(1,))
    c5 = pole((1.08, -.335, .98), (1.12, -.345, -.66), .086, 1305); c6 = pole((1.76, -.275, .40), (1.72, -.285, -.72), .090, 1306)
    tie([(c5.at(.78), .043), ([1.42, -.63, .20], .385)], 2.4, start=(-1, 1, 0), n=22, axis=(0, 0, 1))
    # 最右一截粗树干，顺着躺，后头还连着一根折了的枝子，从板后头斜着伸上来
    t1 = k.wood((2.00, -.545, .12), (3.76, -.500, -.06), (0, 1, 0), .56, .54, N, 900, (.6, 1, 1), kind=ROUND, wane=.13, facet=.0040, e0=AXED, x0=.06, lb0=-.32, e1=ROTTEN, x1=.08, bowb=.03, tone=.86, soak=.5, seed=1321, sa=.90)
    t1.split(70, .3, 1.3, .022, .12, 1).split(110, .9, 1.8, .014, .08, 2).knot(.62, 55, .05).knot(1.25, 100, .035)
    br = k.wood((3.02, -.42, -.22), (2.62, .74, -.86), (0, 0, 1), .170, None, N, 420, (1, 1, 1), kind=ROUND, wane=.13, facet=.0030, sa=.62, flare=.45, e1=SNAPPED, x1=.14, bowa=.11, bowb=-.03, wava=.05, seed=1322, tone=.90, soak0=1, soak0l=.35)
    br.split(75, .5, 1.3, .010, .05, 2).knot(.78, 80, .026)
    for t, d, w_ in ((.74, (.36, .30, .04), .070), (1.04, (-.17, .15, .02), .052)):
        k.wood(br.at(t), br.at(t) + d, (0, 0, 1), w_, None, N, 130, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.65, flare=.4, bowa=.03, e1=SNAPPED, x1=.05, seed=1323 + int(t * 10), tone=.92)
    k.wood((2.30, -.50, .22), (2.14, -.40, .60), (0, 1, 0), .135, None, N, 170, (1, 1, 1), kind=ROUND, wane=.12, facet=.003, sa=.82, flare=.4, e1=AXED, x1=.04, seed=1324, tone=.86, soak=.5)
    c7 = pole((2.43, -.212, .98), (2.47, -.206, -.86), .092, 1307); c8 = pole((3.27, -.190, .86), (3.22, -.186, -.90), .096, 1308)
    for c, z in ((c7, .17), (c8, .02)):
        q = c.at((c.Oz - z) / -c.Tz); g = t1.at((q[0] - t1.Ox) / t1.Tx); tie([(q, .047), (g, .285)], 2.6)
    # 踩的板：一截一截搭着往下走再往上走，左右错开
    B = [((-4.25, .038, -.46), (-2.15, -.072, -.44), .30, .050), ((-4.32, .040, .02), (-2.30, -.066, .04), .32, .054), ((-4.18, .036, .50), (-2.08, -.075, .47), .28, .048),            # 左岸到两只桶
         ((-2.46, .000, -.30), (-.90, -.432, -.31), .30, .050), ((-2.52, .010, .28), (-.96, -.425, .31), .34, .056),                                                                 # 桶到圆木
         ((-1.40, -.428, .00), (.34, -.402, .02), .25, .050), ((-1.02, -.425, .60), (.16, -.402, .62), .25, .046), ((-1.36, -.425, -.60), (.40, -.400, -.61), .27, .050),            # 圆木上
         ((-.58, -.398, .31), (2.64, -.118, .28), .35, .060), ((-.40, -.385, -.36), (2.56, -.125, -.34), .29, .052),                                                                # 漂走了一只桶的那一截：只剩两条长板跨过去
         ((1.60, -.160, -.03), (3.46, -.108, -.04), .29, .050), ((2.14, -.150, .64), (3.58, -.106, .62), .28, .046), ((1.98, -.150, -.66), (3.40, -.108, -.65), .26, .048),          # 树干上
         ((3.02, -.150, .30), (4.16, .055, .28), .34, .054), ((3.10, -.135, -.36), (4.10, .046, -.34), .28, .050)]                                                                  # 到右岸
    for i, (a, b, w, h) in enumerate(B):
        p = plank(a, b, w, h, 1330 + i, 340 if a[2] > .1 else 260, e0=[SAWN, AXED, ROTTEN][i % 3], x0=.03, e1=[AXED, SAWN, SAWN, ROTTEN][i % 4], x1=.03, **(dict(bowb=-.035) if i in (8, 9) else {}))
        fit(r, p)
    # 一块断板，头搁在圆木上，尾巴栽进水里
    plank((-.20, -.430, .93), (.66, -.730, 1.15), .23, .042, 1350, 240, up=(.3, 1, .2), e0=SNAPPED, x0=.12, e1=ROTTEN, x1=.05, soak=.5, rot=.5, tone=.62)
    # 漂走的那只桶留下的空绳圈，从长板上耷拉到水里
    q = np.array([.62, -.290, .49])
    k.rope(smooth(np.array([q + [-.19, .055, -.10], q + [-.18, .045, -.01], q + [-.17, -.10, .03], q + [-.13, -.30, .06], q + [.02, -.385, .08], q + [.16, -.27, .06], q + [.20, -.06, .03], q + [.19, .070, -.01], q + [.20, .080, -.10]]), .03), '扎', N, sides=5, tol=.004)
    # 两岸：左边一根歪桩，拿石头压着；右边一截树桩；一根牵绳
    N = 'a'
    p1 = k.wood((-4.62, -.50, -.80), (-4.88, 1.10, -.86), (0, 0, 1), .200, None, N, 620, (1, 1, 1), kind=ROUND, wane=.11, facet=.0030, sa=.90, e1=ROTTEN, x1=.07, soak0=1, soak0l=.8, seed=1361, tone=.95)
    p1.split(82, .7, 1.6, .016, .08, 1).split(120, .5, 1.1, .010, .05, 2).knot(1.0, 60, .024).groove(1.34, .10, .010)
    pack(k, [((-4.40, .02, -.62), (.44, .28, .34)), ((-4.92, .02, -.58), (.36, .24, .30)), ((-4.66, .0, -1.04), (.40, .22, .30))], N, 1371, 170)
    p2 = k.wood((4.86, -.30, -.80), (4.80, .56, -.84), (0, 0, 1), .330, None, N, 760, (1, 1, 1), kind=ROUND, wane=.12, facet=.0040, sa=.94, flare=.9, e1=AXED, x1=.05, la1=.18, soak0=1, soak0l=.40, seed=1362, tone=.88)
    p2.split(80, .4, 1.0, .020, .10, 3).split(130, .3, .8, .012, .06, 4).knot(.55, 60, .04)
    N = 'c'
    a = p1.loop(1.32, .0225, turns=2.8, start=.2, pitch=.047, n=30)
    b = p2.loop(.62, .0225, turns=2.4, start=pi * .9, pitch=.047, n=30)
    k.rope(np.concatenate([a, sag(a[-1], b[0], 1.44, 60, .06)[1:-1], b]), '粗', N, sides=8)
    e = dangle(b[-1], b[-1] - b[-2] + [0, -.2, .3], .50, n=12, stiff=.16, seed=41, wob=.05, floor=.02)
    k.rope(e, '粗', N, sides=7, cap=(False, True)); k.fray(e[-1], e[-1] - e[-2], '扎', N, n=4, long=.16, scale=.85, seed=42, floor=.012)


SETS.update(zc_sling_float=sling_float)


# ---------------- 石头砸穿的一段栈道 ----------------

def gallery_crush(k):
    """石头砸穿的一段栈道，4 米。原点在这一段正中、走的面上。一整块石头（另一套：crush_rock.cpp，zc_crush_rock）从头顶上掉下来，砸穿了当中两米，肩膀卡在两根梁上，尖头戳在底下。
    两边的长木都折了，断头往窟窿里栽；板掀起来两块，插在石头后头，往两边倒；栏杆绳压在石头底下。人还得过：左边搭了一块钉着木条的厚板上石头，右边一块长板下来，底下再拿一根粗木头斜着顶住石头"""
    r = np.random.default_rng(641)
    k.cord('捆', .0235, old=.7); k.cord('扎', .0145)
    N, FR = 'a', (.42, 1, 1)
    # 梁：当中两根扛着石头，左边那根压得往下沉，右边那根头断了；外头两根细
    b1 = k.wood((-1.03, -.335, -1.95), (-.97, -.520, 1.02), (0, 1, 0), .275, None, N, 700, FR, kind=ROUND, wane=.08, facet=.002, e1=SAWN, lb1=.10, la1=.08, bowb=-.03, pitha=-.012, pithb=.016, soak1=.75, soak1l=.10, soak0=.9, soak0l=.7, tone=.95, seed=1401)
    b1.split(110, 1.4, 3.0, .020, .12, 1).split(75, 2.2, 3.3, .010, .08, 2).split(300, 1.9, 3.1, .012, .08, 3).knot(2.45, 60, .026)
    b2 = k.wood((.98, -.335, -1.95), (.95, -.385, .68), (0, 1, 0), .240, .230, N, 700, FR, kind=HEWN, edge=.022, wane=.05, facet=.0045, e1=SNAPPED, x1=.20, soak1=1, soak1l=.25, soak0=.9, soak0l=.7, rot=.2, tone=.88, seed=1402)
    b2.split(262, 1.5, 2.8, .018, .12, 4).split(20, 1.6, 2.7, .010, .08, 5)
    b0 = k.wood((-1.82, -.330, -1.90), (-1.74, -.338, .86), (0, 1, 0), .195, None, N, 380, FR, kind=ROUND, wane=.10, facet=.002, e1=AXED, x1=.05, la1=-.2, soak1=.8, soak1l=.15, soak0=.9, soak0l=.7, seed=1403, tone=.90)
    b3 = k.wood((1.70, -.338, -1.90), (1.80, -.350, 1.00), (0, 1, 0), .215, None, N, 400, FR, kind=ROUND, wane=.09, facet=.002, e1=ROTTEN, x1=.05, soak1=1, soak1l=.2, soak0=.9, soak0l=.7, rot=.3, seed=1404, tone=.84)
    b0.split(250, 1.8, 2.8, .011, .07, 1); b3.split(80, 1.9, 2.9, .012, .08, 2).knot(2.5, 200, .022)
    # 左边的撑：吃着大半的分量，压得往外弓，当中劈开了，拿绳子勒住
    s1 = k.wood((-1.42, -1.66, -1.90), (-1.00, -.640, .44), (0, 0, 1), .195, None, N, 640, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, e1=AXED, x1=.03, sa=.86, soak0=1, soak0l=.8, bowa=-.10, bowb=.04, wava=.02, seed=1405, tone=1.0)
    s1.split(80, .9, 2.0, .024, .11, 7).split(260, 1.0, 1.9, .016, .08, 8).knot(1.95, 60, .026).groove(2.40, .06, .008)
    # 后来斜着顶石头的那根：砍方的，头上垫一块木楔
    s2 = k.wood((.86, -2.08, -1.90), (.32, -1.05, -.14), (0, 0, 1), .215, .205, N, 620, (1, 1, 1), kind=HEWN, edge=.018, wane=.05, facet=.004, e1=AXED, x1=.03, soak0=1, soak0l=.8, seed=1406, tone=1.06, warm=.4)
    s2.split(85, .5, 1.9, .014, .08, 3).knot(1.2, 100, .024)
    k.wood(s2.at(s2.L - .02, -.16, .02), s2.at(s2.L + .02, .17, .02), (vec(s2) * 1.0), .24, .075, N, 130, (.8, 1, 1), kind=HEWN, edge=.008, wane=.03, facet=.003, e0=SAWN, e1=SAWN, seed=1407, tone=1.12)
    socket(k, -1.46, -1.63, .125, .145, (.50, .48, .46), N, 1411, roll=6)
    socket(k, .90, -2.04, .130, .140, (.54, .46, .46), N, 1412, roll=-5)
    socket(k, 1.28, -1.24, .095, .105, (.40, .36, .40), N, 1413, roll=8, tone=.55)
    # 长木：前后四截，断头都往窟窿里栽
    l1 = k.wood((-2.14, -.138, .54), (-.80, -.330, .66), (0, 1, 0), .170, None, N, 420, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=SAWN, e1=SNAPPED, x1=.26, seed=1421, tone=1.02)
    l2 = k.wood((.84, -.265, .70), (2.14, -.140, .66), (0, 1, 0), .150, .155, N, 420, (1, 1, 1), kind=HEWN, edge=.016, wane=.07, facet=.004, e0=SNAPPED, x0=.24, e1=SAWN, seed=1422, tone=.92)
    l1.split(265, .4, 1.4, .014, .07, 9).split(80, .8, 1.4, .012, .07, 10); l2.split(275, .0, .9, .013, .06, 11)
    k.wood((-2.02, -.140, -.76), (-1.04, -.165, -.72), (0, 1, 0), .155, None, N, 150, (.6, .8, .8), kind=ROUND, wane=.08, facet=.002, e0=SAWN, e1=SNAPPED, x1=.12, seed=1423, tone=.9)
    k.wood((1.02, -.160, -.74), (2.06, -.138, -.72), (0, 1, 0), .150, None, N, 150, (.6, .8, .8), kind=ROUND, wane=.08, facet=.002, e0=SNAPPED, x0=.12, e1=AXED, x1=.03, seed=1424, tone=.9)
    # 板：窟窿两边各剩四块，挨着窟窿的跟着往里歪
    for j, (x0, wd, y, roll, z1, end, ex) in enumerate(((-1.985, .27, 0, .0, .86, SAWN, 0), (-1.690, .22, -.002, .02, .98, AXED, .02), (-1.440, .30, -.016, -.05, .82, SAWN, 0), (-1.115, .19, -.050, -.13, .70, SNAPPED, .16),
                                                     (.985, .21, -.040, .10, .56, SNAPPED, .20), (1.225, .28, -.014, .05, .88, AXED, .03), (1.535, .19, -.003, .01, 1.02, SAWN, 0), (1.755, .23, 0, .0, .84, SAWN, 0))):
        c, h, z0 = x0 + wd / 2, r.uniform(.046, .062), -1.22 + r.uniform(0, .05)
        yaw = r.normal(0, .022)
        p = k.wood((c - yaw, y - .055 + h / 2, z0), (c + yaw, y - .055 + h / 2, z1), (-np.sin(roll), np.cos(roll), 0), wd, h, N, 220 if end != SNAPPED else 330, (.36, 1, 1), e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .08), lb1=r.normal(0, .10), twist=r.normal(0, .03), bowa=r.normal(0, .010),
                   cup=r.normal(.003, .005), wane=r.uniform(.008, .020), edge=r.uniform(.008, .016), tone=r.uniform(.74, 1.08), warm=r.uniform(0, .5), soak1=r.uniform(.5, .95), soak1l=r.uniform(.08, .28), soak0=.9, soak0l=.5, rot=r.choice([0, .1, .3]), seed=1430 + j, pitha=r.uniform(-.07, .07), pithb=r.uniform(-.13, .03))
        for _ in range(r.integers(1, 4)):
            p.split(90 + r.uniform(-70, 70), p.L - r.uniform(.15, .7), p.L + r.uniform(.1, .3), r.uniform(.005, .013), r.uniform(.03, .06), int(r.integers(1, 99)))
        p.shine(90, p.L * .52, .45, r.uniform(.6, .9), wd * r.uniform(.4, .7))
        if j not in (3, 4): p.nail(90, .60 - z0, 0, .012, .004).stain(90, .60 - z0, .60 - z0 + .18, 0, .016, .8)
        if j == 2: p.bite(20, 1.35, .22, .07, .10, 5)
        if j == 5: p.bite(160, 1.10, .20, .06, .09, 6)
    # 掀起来插在石头后头的两块：一高一矮，往两边倒
    u1 = k.wood((-1.02, -.60, -1.06), (-1.48, 1.26, -1.13), (.12, .10, 1), .25, .050, N, 460, (.8, 1, 1), kind=BOARD, wane=.016, edge=.012, cup=.006, e0=ROTTEN, x0=.05, e1=SNAPPED, x1=.26, twist=.10, seed=1441, tone=.92, soak=.1)
    u1.split(84, .6, u1.L + .3, .013, .06, 7).split(105, .9, u1.L + .2, .009, .05, 3).knot(.85, 78, .020).nail(90, .45, .06, .012, .010).stain(90, .45, .15, .06, .02, .9)
    u2 = k.wood((.98, -.42, -1.05), (1.52, .84, -1.16), (-.15, .08, 1), .21, .046, N, 320, (.8, 1, 1), kind=BOARD, wane=.016, edge=.012, cup=.005, e0=SAWN, e1=SNAPPED, x1=.18, twist=-.08, seed=1442, tone=.84, soak=.1)
    u2.split(95, .3, u2.L + .2, .010, .05, 2).knot(.5, 100, .017)
    # 走人的两块：左边厚板钉着防滑的木条，右边一块长板
    w1 = k.wood((-1.90, .038, .10), (-.50, .382, .04), (-.245, 1, 0), .37, .062, N, 460, (.8, 1, 1), kind=BOARD, wane=.018, edge=.013, cup=.004, e0=AXED, x0=.03, e1=SAWN, seed=1451, tone=1.12, warm=.4, bowb=-.012)
    fit(r, w1)
    for t in (.24, .51, .80, 1.10):
        q = w1.at(t, 0, .045)
        k.wood(q + [0, 0, .185 + r.uniform(-.02, .03)], q - [0, 0, .185 + r.uniform(-.02, .03)], (-.245, 1, 0), .046, .034, N, 70, (1, 1, 1), kind=HEWN, edge=.006, wane=.05, facet=.002, e0=AXED, x0=.01, e1=AXED, x1=.01, seed=1452 + int(t * 10), tone=1.1)
    w2 = k.wood((.56, .592, -.16), (1.97, .034, -.10), (.395, 1, 0), .30, .052, N, 420, (.8, 1, 1), kind=BOARD, wane=.016, edge=.012, cup=.005, e0=SAWN, e1=ROTTEN, x1=.04, seed=1461, tone=.90, bowb=-.03, twist=.05)
    fit(r, w2); w2.split(88, .3, 1.0, .010, .05, 6)
    # 栏杆：右边一根歪桩，绳子压在石头肩膀底下，断头垂着；左边的桩齐着板断了
    p1 = k.wood((1.58, -.42, .82), (1.74, .84, .90), (0, 0, 1), .150, None, N, 480, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, e0=AXED, x0=.03, e1=AXED, x1=.05, la1=.3, sa=.88, seed=1471, tone=.92, bowa=-.03, soak0=.8, soak0l=.3)
    p1.split(100, .6, 1.3, .012, .06, 2).knot(.72, 60, .020).groove(1.02, .07, .009)
    p2 = k.wood((-1.62, -.38, .80), (-1.68, .22, .82), (0, 0, 1), .135, None, N, 300, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=AXED, x0=.02, e1=SNAPPED, x1=.15, seed=1472, tone=.98, soak0=.8, soak0l=.3)
    p2.split(70, .1, .6, .011, .05, 1)
    q = knot(p1, .99, .0235, 2.8, .048, start=pi * .1, n=18)
    e = q[-1]
    path = smooth(np.array([e, e + [-.05, -.10, .04], [1.44, .30, .86], [1.22, .075, .80], [1.05, -.015, .70], [.93, -.075, .64], [.885, -.20, .665], [.875, -.46, .67], [.90, -.74, .665]]), .02)
    k.rope(join(q, path), '捆', N, sides=6)
    k.fray(path[-1], path[-1] - path[-2], '扎', N, n=3, long=.17, scale=.8, seed=9)
    for p, l, s0, t0 in ((p1, l2, 1.2, .29), (p2, l1, .3, .24)):
        k.rope(p.loop(t0, .0145, turns=2.4, start=s0, pitch=.029, n=12), '扎', N, sides=5)
        k.rope(l.loop(float((p.at(t0)[0] - l.Ox) / l.Tx), .0145, turns=2.2, start=pi * .9, pitch=.030, n=12), '扎', N, sides=5)
    # 左边的撑：劈开的地方勒了两道；跟梁交着的地方捆着
    k.rope(s1.loop(1.22, .0235, turns=3.2, start=.4, pitch=.049, n=24), '捆', N, sides=6)
    k.rope(s1.loop(1.66, .0145, turns=4.2, start=1.4, pitch=.030, n=20), '扎', N, sides=5)
    q = girdle([(b1.at((.24 - b1.Oz) / b1.Tz), .1375), (s1.at((.24 - s1.Oz) / s1.Tz), .092)], vec(b1), .0235, 3.3, .050, start=(1, .3, 0), n=30)
    t = dangle(q[-1], [-.2, -1, .3], .42, n=8, seed=23, wob=.05)
    k.rope(join(q, t), '捆', N, sides=6)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.14, scale=.8, seed=33)


SETS.update(zc_gallery_crush=gallery_crush)
