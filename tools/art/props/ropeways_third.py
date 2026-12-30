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
DOWN_ = dict(T=(1.15, -4.30, .96), A=(-deg(40)[1], .03, deg(40)[0]), slip=1.30)


def ladder_drop(k, pose=UP_, rope=True):
    """踢下来的梯子，一条捷径。原点在上头那层的崖沿：崖在左边，y = 0 是上头的路面，下头的路面在 -4。
    _a 崖沿上一根带杈的桩，左边两米外一根斜着打的橛子；_b 梯子，当中搁在杈上，脚伸在半空里翘着；_c 收着的时候那根绷直的绳，把梯子头拽在橛子上；_d 放下以后松了的绳。
    把橛子踢掉，梯子一头栽下去，脚落在下头的路上，头还靠在杈上。
    梯子是一根树干从当中劈开、撑着做的：头上一米没劈，铁箍箍着，往下越张越开，横档穿在眼里；断了一档，换过一档是拿绳捆上去的歪树枝"""
    r = np.random.default_rng(621)
    k.cord('粗', .0200, old=.6, dirt=.5); k.cord('扎', .0130, old=.7); k.cord('铁', .0085, kind=IRON)
    Lx, HEAD = 5.50, 1.90                                                    # 全长；收着的时候杈在离头多远
    N = 'a'
    CR = np.array([-.10, .62, -.42])                                         # 杈心
    post = k.wood((-.21, -.45, -.46), (-.125, .50, -.425), (0, 0, 1), .175, None, N, 620, (1, 1, 1), kind=ROUND, wane=.12, facet=.0028, sa=1.02, e1=AXED, x1=.03, soak0=1, soak0l=.72, flare=.5, seed=1201, tone=.92)
    post.split(80, .25, .92, .014, .07, 1).knot(.70, 60, .024).knot(.44, 118, .019)
    p1 = k.wood((-.140, .34, -.44), (-.300, 1.04, -.71), (0, 0, 1), .108, None, N, 380, (1, 1, 1), kind=ROUND, wane=.10, sa=.74, e1=SNAPPED, x1=.09, bowa=.035, seed=1202, tone=.95)
    p2 = k.wood((-.115, .34, -.42), (.075, .93, -.155), (0, 0, 1), .120, None, N, 380, (1, 1, 1), kind=ROUND, wane=.10, sa=.80, e1=AXED, x1=.06, la1=.3, bowa=-.030, seed=1203, tone=1.0)
    p1.split(85, .2, .6, .009, .05, 2); p2.knot(.34, 70, .018).groove(.22, .12, .014)
    pack(k, [((-.42, .03, -.28), (.42, .28, .34)), ((-.20, .00, -.16), (.30, .18, .26)), ((-.16, .02, -.72), (.36, .24, .28)), ((-.52, .0, -.60), (.28, .18, .26))], N, 1211, 170)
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
        w = k.wood(Q(.86, sg * .020), Q(Lx + (.10 if sg > 0 else 0), sg * half(Lx)), -A * sg, .128, .120, N, 700, (.6, 1, 1), kind=HALF, edge=.010, wane=.08, facet=.0030, sa=1.16, sb=1.10, bowb=-.045, wava=.012, e0=AXED, x0=.02, e1=AXED if sg < 0 else ROTTEN, x1=.05,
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
    """箍桶：正中在哪，轴朝哪，长 L，两头半径 Re，肚子半径 Rm，n 条桶板。low = 比这儿低的桶板不做（埋在水里的）；heads = 轴的那头、这头要不要桶底"""
    r = np.random.default_rng(sd)
    ax = unit(np.asarray(ax, float)); X = unit(np.asarray(up, float) - ax * (np.asarray(up, float) @ ax)); Z = np.cross(ax, X); at = np.asarray(at, float)
    W = np.clip(r.normal(1, .17, n), .70, 1.35); W = W / W.sum() * 2 * pi
    rad = lambda u: Re + (Rm - Re) * (1 - (2 * u) ** 2)                       # u = -.5 … .5
    P = lambda a, u, d=0.0: at + ax * (u * L) + (X * np.cos(a) + Z * np.sin(a)) * (rad(u) + d)
    a = 0.0
    for i in range(n):
        m, a = a + W[i] / 2, a + W[i]
        if i in gone or (low is not None and max(P(m, 0)[1], P(m, -.5)[1], P(m, .5)[1]) < low):
            continue
        d = X * np.cos(m) + Z * np.sin(m)
        e = r.uniform(-.012, .012, 2)
        p = k.wood(P(m, -.5) - ax * e[0], P(m, .5) + ax * e[1], d, W[i] * (Re + Rm) / 2 + .004, r.uniform(.026, .034), piece, faces, (.8, 1, 1), kind=BOARD, wane=.005, edge=.007, facet=.0014, bowb=Rm - Re, cup=-W[i] ** 2 * Rm / 8,
                   e0=SAWN, e1=SAWN, tone=tone * r.uniform(.82, 1.14), soak=.45, rot=r.choice([0, .15, .3]), seed=sd * 40 + i, pithb=-.09, pitha=r.uniform(-.05, .05), moss=.6)
        if r.random() < .4: p.split(90 + r.uniform(-40, 40), p.L * r.uniform(.4, .7), p.L + .2, .006, .03, i + 1)
    for e, on in zip((.5, -.5), heads):
        if not on: continue
        s = 1 if e > 0 else -1
        c, h = at + ax * (e * L - s * .045), Re - .022
        for j, (z, w) in enumerate(((-.70, .30), (-.26, .56), (.27, .48), (.74, .46))):
            half = np.sqrt(max(1 - z * z, .02)) * h
            up2 = X if j % 2 else X
            k.wood(c + X * z * h - Z * half, c + X * z * h + Z * half, ax * s, w * h, .026, piece, 110, (.6, 1, 1), kind=BOARD, wane=.004, edge=.006, tone=tone * r.uniform(.8, 1.05), soak=.5, seed=sd * 40 + 30 + j + 5 * (s > 0))
    for y in hoops:
        g = np.linspace(0, 2 * pi, 41) + sd
        k.rope(np.array([P(t, y + .012 * np.cos(t - sd), .024) for t in g]), '箍', piece, sides=4, tol=.0024, cap=(False, False))
    return P


def sling_float(k):
    """浮桥，跨 8 米。原点在桥正中，两头的路面 y = 0，水在 -0.6。四个浮的东西各是各的：左边两只箍桶横躺着，当中四根圆木捆成一排，压得最低，板子离水只有一巴掌；
    往右一只桶脸朝镜头，漏了水，沉下去一半；最右是一截粗树干。圆木和桶当中原来还有一只，早漂走了，剩个空绳圈。一根牵绳从左岸的桩坠到水面上头，再起来拴到右岸的树桩上"""
    r = np.random.default_rng(631)
    k.cord('粗', .0225, old=.7, dirt=.6); k.cord('扎', .0150, old=.75, dirt=.6); k.cord('箍', .0130, kind=IRON, P=1.2, high=44, old=.7)
    W, N = -.60, 'b'
    plank = lambda a, b, w, h, sd, f=300, up=(0, 1, 0), **kw: k.wood(a, b, up, w, h, N, f, (.6, 1, 1), **dict(dict(edge=r.uniform(.009, .014), wane=r.uniform(.012, .022), bowb=-.012, cup=r.normal(.002, .004), tone=r.uniform(.78, 1.05), rot=float(r.choice([0, .15, .3])), soak=.15, seed=sd), **kw))
    pole = lambda a, b, w, sd, f=220, **kw: k.wood(a, b, (0, 1, 0), w, None, N, f, (.6, 1, 1), **dict(dict(kind=ROUND, wane=.10, facet=.0024, e0=AXED, x0=.02, e1=AXED, x1=.02, tone=r.uniform(.8, 1.0), soak=.4, seed=sd), **kw))
    # 左边两只桶：前头那只大，后头那只歪一点
    cask(k, (-2.66, -.555, .56), (1, .03, .05), (0, 1, 0), 1.18, .285, .355, 15, N, 11, low=W - .16, heads=(True, True))
    cask(k, (-2.60, -.560, -.50), (1, -.05, -.12), (0, 1, 0), 1.05, .290, .345, 14, N, 12, low=W - .16, heads=(True, True), tone=.75, faces=110)
    c1 = pole((-3.02, -.150, 1.02), (-2.98, -.145, -.95), .105, 1301); c2 = pole((-2.28, -.155, 1.08), (-2.33, -.150, -.90), .098, 1302)
    # 当中四根圆木：粗细不一样，头子朝镜头
    logs = [k.wood((x, W + y, z0), (x + dx, W + y + .01, z1), (0, 1, 0), d, None, N, 420, (.5, 1, 1), kind=ROUND, wane=.10, facet=.0030, e0=e0, x0=.04, e1=SAWN, tone=t, soak=.55, rot=rt, seed=1311 + i, pitha=pa, pithb=pb)
            for i, (x, dx, y, z0, z1, d, e0, t, rt, pa, pb) in enumerate(((-1.18, .03, .015, 1.10, -.98, .34, SAWN, .92, 0, .02, .03), (-.82, -.02, -.02, .96, -1.05, .30, AXED, .82, .2, -.03, .02), (-.46, .02, .03, 1.18, -.90, .39, SAWN, 1.0, .1, .04, -.02), (-.08, .0, -.01, 1.02, -1.0, .31, ROTTEN, .78, .5, .0, .03)))]
    for w in logs: w.split(80, .0, .5, .012, .07, 2)
    c3 = pole((-1.46, -.375, .62), (.20, -.395, .66), .092, 1303); c4 = pole((-1.42, -.385, -.55), (.24, -.400, -.60), .100, 1304)
    # 往右那只桶：脸朝镜头，歪着沉下去一半
    cask(k, (1.42, -.655, .12), (.10, .13, 1), (0, 1, 0), 1.22, .300, .375, 15, N, 13, low=W - .16, heads=(True, False), tone=.70)
    c5 = pole((1.02, -.250, .70), (1.86, -.215, .62), .090, 1305); c6 = pole((1.00, -.290, -.36), (1.90, -.270, -.40), .092, 1306)
    # 最右一截粗树干，顺着躺
    t1 = k.wood((2.02, -.545, .10), (3.72, -.500, -.06), (0, 1, 0), .56, .54, N, 900, (.6, 1, 1), kind=ROUND, wane=.13, facet=.0040, e0=SNAPPED, x0=.18, e1=SAWN, bowb=.03, tone=.86, soak=.5, seed=1321, sa=.92)
    t1.split(70, .3, 1.3, .022, .12, 1).split(110, .9, 1.8, .014, .08, 2).knot(.62, 55, .05).knot(1.25, 100, .035)
    c7 = pole((2.42, -.225, .90), (2.46, -.220, -.80), .092, 1307); c8 = pole((3.26, -.205, .94), (3.22, -.200, -.84), .096, 1308)
    # 踩的板：每一截三溜，长短不一，这一截的头搭在下一截上
    B = [((-4.22, .030, -.46), (-2.78, -.062, -.44), .30, .050), ((-4.30, .032, .02), (-2.96, -.060, .04), .34, .056), ((-4.16, .030, .50), (-2.88, -.065, .47), .29, .048),            # 左岸下来
         ((-3.10, -.072, -.26), (-1.12, -.300, -.30), .33, .054), ((-2.86, -.068, .30), (-.98, -.310, .33), .36, .058),                                                              # 桶到圆木
         ((-1.34, -.300, -.02), (.30, -.318, .02), .35, .054), ((-.92, -.306, .62), (.62, -.330, .60), .27, .046), ((-1.10, -.300, -.62), (.34, -.330, -.60), .28, .050),            # 圆木上
         ((-.18, -.296, .28), (2.02, -.170, .24), .36, .060), ((.10, -.300, -.34), (1.80, -.190, -.30), .30, .050),                                                                 # 掉了一只桶的那一截：只剩两条长板跨过去
         ((1.60, -.160, -.06), (3.40, -.120, -.10), .34, .054), ((2.10, -.150, .44), (3.52, -.130, .47), .30, .050), ((1.94, -.150, -.52), (3.30, -.125, -.56), .28, .048),
         ((2.98, -.100, .18), (4.24, .032, .16), .36, .056), ((3.08, -.105, -.38), (4.12, .030, -.36), .30, .050)]
    for i, (a, b, w, h) in enumerate(B):
        p = plank(a, b, w, h, 1330 + i, 340 if a[2] > .1 else 260, e0=[SAWN, AXED, ROTTEN][i % 3], x0=.03, e1=[AXED, SAWN, SAWN, ROTTEN][i % 4], x1=.03, bowb=-.03 if i == 8 else -.012)
        fit(r, p)
    # 栽在水里的一块断板
    plank((.38, -.330, .86), (.92, -.640, 1.10), .24, .044, 1350, 240, up=(.5, 1, .35), e0=SNAPPED, x0=.12, e1=ROTTEN, x1=.05, soak=.8, rot=.5, tone=.62)
    # 捆：圆木跟上头的横杆，树干跟横杆
    for j, (c, w) in enumerate(((c3, logs[0]), (c3, logs[2]), (c3, logs[3]))):
        a_ = c.at((w.Ox - c.Ox) / c.Tx); b_ = w.at((w.Oz - c.Oz) / -w.Tz)
        k.rope(crosslash(a_, vec(c), .046, b_, vec(w), w.ha, .0150, (1.6, 1.2), .031, n=16), '扎', N, sides=5, tol=.0060)
    for j, c in enumerate((c7, c8)):
        s = .60 + .05 * j
        q = c.at(s); g = t1.at((q[0] - t1.Ox) / t1.Tx)
        k.rope(girdle([(q, .048), (g, .285)], [1, 0, 0], .0150, 2.6, .031, start=(0, 1, 0), n=18), '扎', N, sides=5, tol=.0060)
    for c, x, z in ((c1, -3.0, .56), (c2, -2.30, .60)):
        q = np.array([x, c.at(.45)[1], z]); g = np.array([x, -.555, .56])
        k.rope(girdle([(q, .050), (g, .345)], [1, 0, 0], .0150, 2.4, .031, start=(0, 1, 0), n=20), '扎', N, sides=5, tol=.0060)
    # 漂走的那只桶留下的空绳圈，从长板上耷拉到水里
    q = np.array([.95, -.225, .44])
    k.rope(smooth(np.array([q + [-.20, .02, -.02], q + [-.18, -.10, .06], q + [-.16, -.33, .10], q + [0, -.395, .13], q + [.17, -.33, .10], q + [.19, -.08, .05], q + [.17, .02, -.02]]), .03), '扎', N, sides=5, tol=.004)
    # 两岸：左边一根歪桩，右边一截树桩；牵绳
    N = 'a'
    p1 = k.wood((-4.62, -.50, -.78), (-4.86, 1.12, -.84), (0, 0, 1), .200, None, N, 620, (1, 1, 1), kind=ROUND, wane=.11, facet=.0030, sa=.90, e1=ROTTEN, x1=.07, soak0=1, soak0l=.8, seed=1361, tone=.95)
    p1.split(82, .7, 1.6, .016, .08, 1).split(120, .5, 1.1, .010, .05, 2).knot(1.0, 60, .024).groove(1.34, .10, .010)
    pack(k, [((-4.40, .02, -.58), (.44, .28, .34)), ((-4.90, .02, -.56), (.36, .24, .30)), ((-4.66, .0, -1.02), (.40, .22, .30))], N, 1371, 170)
    p2 = k.wood((4.86, -.30, -.76), (4.82, .60, -.80), (0, 0, 1), .330, None, N, 760, (1, 1, 1), kind=ROUND, wane=.12, facet=.0040, sa=.94, flare=.9, e1=AXED, x1=.05, la1=.18, soak0=1, soak0l=.40, seed=1362, tone=.88)
    p2.split(80, .4, 1.0, .020, .10, 3).split(130, .3, .8, .012, .06, 4).knot(.55, 60, .04)
    N = 'c'
    a = p1.loop(1.32, .0225, turns=2.8, start=.2, pitch=.047, n=30)
    b = p2.loop(.62, .0225, turns=2.4, start=pi * .9, pitch=.047, n=30)
    k.rope(np.concatenate([a, sag(a[-1], b[0], .98, 60, .06)[1:-1], b]), '粗', N, sides=8)
    e = dangle(b[-1], b[-1] - b[-2] + [0, -.2, .3], .50, n=12, stiff=.16, seed=41, wob=.05, floor=.02)
    k.rope(e, '粗', N, sides=7, cap=(False, True)); k.fray(e[-1], e[-1] - e[-2], '扎', N, n=4, long=.16, scale=.85, seed=42, floor=.012)


SETS.update(zc_sling_float=sling_float)
