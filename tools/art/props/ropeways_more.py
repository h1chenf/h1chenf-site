"""栈道、梯子第二批：往右下去的两段、歇脚的台子、翻过石棱的一段、从上头吊着的一段、接石板路的尾巴，废梯井里的断梯子和落脚台。
尺寸规矩跟 ropeways.py 一样，用它的命令行出：ropeways.py zc_gallery_dn1"""
from ropeways import *

vec = lambda w: np.array([w.Tx, w.Ty, w.Tz])


def tail(k, q, out, long, sd, cord, piece, sides=4, tol=.006, fray=0, stiff=.12, scale=.7):
    """接着一串绕好的绳子耷拉一截头下来，一块儿交出去"""
    t = dangle(q[-1], unit(unit(np.asarray(out, float)) + [0, -.8, 0]), long, n=7, stiff=stiff, seed=sd, wob=.07)
    k.rope(join(q, t), cord, piece, sides=sides, tol=tol)
    if fray: k.fray(t[-1], t[-1] - t[-2], cord, piece, n=fray, long=.10, scale=scale, seed=sd)
    return t[-1]


# ---------------- 往右下去的 ----------------

def gallery_dn1(k):
    """栈道，4 米里降 1 米：二十来根圆木拿两根绳子一上一下编成一张帘子，搭在三根梁上，梁跟梁当中往下坠一点；侧着看是一溜木头断面，当中漏着光。
    掉了一根，只剩两个空绳扣；有一根前头脱了绳，耷拉着；右头编多了的一截翻过梁去，挂着三根。当中那根梁是带杈的树，右边那根底下拿一根天生弯的长木头顶着，从左下撑上来。
    左头路面在 (-2, 0)，右头在 (2, -1)；原点在左右正中、左头路面那么高"""
    r = np.random.default_rng(611)
    k.cord('编', .0190, old=.7); k.cord('捆', .0215, old=.75); k.cord('扎', .0130)
    N, FR = 'a', (.42, 1, 1)
    BX, SAG = (-1.60, -.02, 1.56), .055
    knots = [-2.02, *BX, 2.02]

    def top(x):                                                          # 走的面：两根梁当中坠下去一点
        i = int(np.clip(np.searchsorted(knots, x) - 1, 0, 3))
        u = (x - knots[i]) / (knots[i + 1] - knots[i])
        return -(x + 2) / 4 - SAG * ((knots[i + 1] - knots[i]) / 1.6) ** 2 * 4 * u * (1 - u)
    # 圆木：粗细长短都不一样，隔着一根绳子的缝
    D = np.clip(r.normal(.132, .030, 23), .088, .190)
    D[[3, 7, 11, 13, 17, 20]] = .188, .096, .094, .176, .200, .090
    gone, slip = 8, 14
    xs, x, gap = [], -1.988, (4 * np.sqrt(1 + 1 / 16) - 2 * .012 - D.sum()) / 22
    c14 = 1 / np.sqrt(1 + 1 / 16)
    for d in D:
        xs.append(x + d / 2 * c14); x += (d + gap) * c14
    print('    帘子缝 %.3f' % gap)
    Zf, Zb = .60, -.80
    C = np.array([[x, top(x) - d / 2 - .004] for x, d in zip(xs, D)])
    logs = []
    for i, (x, d) in enumerate(zip(xs, D)):
        if i == gone:
            logs.append(None); continue
        z0, z1 = -1.19 + r.uniform(0, .06), .80 + r.normal(0, .06)
        z1 += {1: -.10, 3: .24, 6: -.14, 9: .12, 11: .20, 13: -.06, 17: .28, 19: -.13, 21: .14}.get(i, 0)
        kd = ROUND if i not in (5, 12, 18) else HEWN
        end, ex = [(SAWN, 0), (AXED, .045), (AXED, .06), (ROTTEN, .05), (SAWN, 0), (SNAPPED, .12)][int(r.choice(6, p=(.34, .24, .12, .13, .10, .07)))]
        if i == 6: end, ex = SNAPPED, .16
        yaw, dy = r.normal(0, .010), r.normal(0, .004)
        a, b = np.array([x - yaw, C[i, 1] + dy, z0]), np.array([x + yaw, C[i, 1] - dy, z1])
        if i == slip:                                                     # 前头脱了绳：后头还编着，前头掉下去
            a, b = np.array([x, C[i, 1] + .02, -1.12]), np.array([x + .03, C[i, 1] - .47, .70])
        p = k.wood(a, b, (r.normal(0, .05), 1, 0), d, d * .96 if kd == HEWN else None, N, 178 if end != SNAPPED else 280, (.36, 1, 1), kind=kd, wane=r.uniform(.05, .10), edge=.012, facet=.0018 if kd == ROUND else .0035, sa=r.uniform(.86, 1.0), bowa=r.normal(0, .006), bowb=r.normal(0, .006),
                   e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .09), lb1=r.normal(0, .10), pitha=r.uniform(-.012, .012), pithb=r.uniform(-.012, .012), ringw=r.uniform(.013, .020), tone=r.uniform(.74, 1.10), warm=r.uniform(0, .5), rot=r.choice([0, .1, .3]),
                   soak1=r.uniform(.5, .95), soak1l=r.uniform(.08, .24), soak0=.9, soak0l=.5, seed=620 + i)
        for _ in range(int(r.integers(1, 3))):                             # 端头的放射裂，顺着身子裂进去一截
            p.split(r.uniform(0, 360), p.L - r.uniform(.15, .8), p.L + r.uniform(.1, .3), r.uniform(.006, .013), d * r.uniform(.3, .5), int(r.integers(1, 99)))
        p.shine(90, p.L * .56, .42, r.uniform(.7, 1.0), d * .28)
        p.groove(Zf - a[2], .030, .006).groove(Zb - a[2], .030, .006)
        if r.random() < .5: p.knot(p.L - r.uniform(.12, .9), r.uniform(20, 160), r.uniform(.012, .020))
        logs.append(p)
    # 编的绳：前头一对、后头一对，一上一下，过一根木头换一回
    tx, tn = np.array([c14, -c14 / 4]), np.array([c14 / 4, c14])
    R = k.cords['编']['R']

    def strand(z, s, off, i0, i1, angs, low=None):                        # low = 从底下兜过去的时候走哪几个点（不写就跟上头一样多）
        out = []
        for i in range(i0, i1):
            if i == gone or (i == slip and z > 0):                         # 空的那一格：绳子松着走过去
                m, d = (C[i - 1] + C[i + 1]) / 2, .030 if (i + s) % 2 == 0 else -.105
                out += [[*(m + tx * u + tn * d * w), z + off] for u, w in ((-.042, .74), (0, 1), (.042, .74))]
                continue
            g = 1 if (i + s) % 2 == 0 else -1
            for a in angs if g > 0 or low is None else low:
                w = np.radians(a)
                q = C[i] + (D[i] / 2 + R * .92) * (tx * np.cos(w) + tn * np.sin(w) * g)
                out.append([*q, z + off + r.normal(0, .003)])
        return np.array(out)
    front = [strand(Zf, s, (R * 1.05) * (1 if s else -1), 0, 23, (152, 115, 65, 28)) for s in (0, 1)]
    back = [strand(Zb, 0, 0, 0, 23, (155, 122, 90, 58, 25), (90,))]     # 后头那排只编一根：露在木头上头的那半圈照样要圆，兜底的那半圈看不见
    # 梁：左边砍方的粗的，当中一根带杈的树，右边圆的
    y = lambda x, d: top(x) - .136 - d / 2
    b1 = k.wood((BX[0] + .03, y(BX[0], .25) + .01, -1.95), (BX[0] - .03, y(BX[0], .25), 1.06), (0, 1, 0), .245, .255, N, 460, FR, kind=HEWN, edge=.022, wane=.06, facet=.0045, e1=AXED, x1=.06, la1=.12, soak1=.85, soak1l=.15, soak0=.9, soak0l=.7, seed=651, tone=.92)
    b1.split(205, 2.0, 3.3, .015, .10, 1).split(340, 2.3, 3.2, .010, .07, 2).knot(2.45, 180, .024).groove(2.74, .16, .008)
    b2 = k.wood((BX[1] - .02, y(BX[1], .24) - .02, -1.95), (BX[1] - .05, y(BX[1], .24) - .03, -.30), (0, 1, 0), .270, None, N, 260, (.5, .8, .8), kind=ROUND, wane=.09, facet=.002, sa=.92, e1=SAWN, soak0=.9, soak0l=.7, seed=652, tone=.88)
    f1 = k.wood((BX[1] + .02, y(BX[1], .24) - .04, -.52), (BX[1] - .31, y(BX[1] - .27, .185) - .01, .94), (0, 1, 0), .200, None, N, 350, FR, kind=ROUND, wane=.10, facet=.002, sa=.82, e0=ROTTEN, x0=.02, e1=AXED, x1=.05, bowa=.035, soak1=.7, soak1l=.15, seed=653, tone=.95)
    f2 = k.wood((BX[1] - .08, y(BX[1], .24) - .05, -.50), (BX[1] + .25, y(BX[1] + .25, .17) - .01, .72), (0, 1, 0), .180, None, N, 350, FR, kind=ROUND, wane=.10, facet=.002, sa=.84, e0=ROTTEN, x0=.02, e1=SNAPPED, x1=.10, bowa=-.045, soak1=.7, soak1l=.15, seed=654, tone=.90)
    f1.split(190, .5, 1.6, .012, .07, 3).knot(.9, 170, .022); f2.split(230, .3, 1.3, .010, .06, 4)
    b3 = k.wood((BX[2] - .02, y(BX[2], .24), -1.95), (BX[2] + .03, y(BX[2], .24) - .015, 1.00), (0, 1, 0), .238, None, N, 460, FR, kind=ROUND, wane=.09, facet=.002, e1=ROTTEN, x1=.06, rot=.3, soak1=.9, soak1l=.22, soak0=.9, soak0l=.7, seed=655, tone=.94)
    b3.split(220, 2.0, 3.2, .016, .10, 5).split(320, 2.2, 3.1, .010, .07, 6).knot(2.3, 200, .024)
    for b, sd in ((b1, 661), (b2, 662), (b3, 663)):
        c = b.at(.62)
        socket(k, c[0], c[1], .130, .135, (.58, .54, .46), N, sd, 250, roll=r.uniform(-7, 7), tone=.60)
    # 从左下撑上来的那根弯木头
    foot, head = np.array([-.46, -2.36, -1.62]), np.array([1.50, top(1.5) - .136 - .238 - .070, .60])
    s = k.wood(foot, head, (0, 0, 1), .185, None, N, 580, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.74, e0=AXED, x0=.05, e1=AXED, x1=.05, bowa=.120, bowb=.05, wava=.035, wavb=.02, twist=.3, soak0=1, soak0l=.8, seed=656, tone=1.0)
    s.split(80, .5, 2.2, .013, .07, 7).split(130, 1.4, 2.8, .009, .05, 8).knot(1.05, 100, .026).knot(1.9, 60, .020).knot(2.45, 250, .017)
    c = s.at(1.62, -s.ha * .5, 0)
    k.wood(c, c + [-.05, -.20, .09], (0, 0, 1), .070, None, N, 130, (1, 1, 1), kind=ROUND, wane=.15, facet=.002, e1=SNAPPED, x1=.04, sa=.7, seed=657, tone=.95)
    socket(k, -.54, -2.44, .125, .130, (.52, .50, .44), N, 664, 340, roll=6, tone=.62)
    m, o = s.at(s.L - .10), b3.at((.56 + 1.95) / b3.Tz)
    q = girdle([(o, .119), (m, .070)], [b3.Tx, b3.Ty, b3.Tz], .0215, 3.3, start=(1, .4, 0), n=22)
    e = tail(k, q, [.2, -1, .3], .42, 31, '捆', N, sides=5, tol=.007, fray=0)
    # 左头：两对绳子都缠死在头一根梁上，前头那一坨露在梁鼻子上
    for i, p in enumerate(front):
        q = b1.loop(2.66 + .075 * i, R, turns=2.6 + .8 * i, start=pi * (.62 + .1 * i), pitch=.041, n=24)
        lead = np.array([p[0] + [-.012, -.05, .004], p[0]]) if i else np.array([p[0] + [-.02, .0, .0], p[0]])
        a = np.array([b1.at(2.66, -.02, b1.hb + R)])
        path = join(q[::-1], smooth(np.array([q[0], [-1.90, top(-1.9) - .15, Zf + .03 - .05 * i], lead[0], p[0]]), .02), smooth(p, .016))
        front[i] = path
        z = dangle(q[-1], q[-1] - q[-2], .34 - .16 * i, n=7, stiff=.2, seed=40 + i, wob=.06)
        k.rope(z, '编', N, sides=5, tol=.005, cap=(False, True))
        k.fray(z[-1], z[-1] - z[-2], '扎', N, n=3, long=.12, scale=.8, seed=42 + i)
    # 右头：编多了的一截翻过梁去，两根绳子兜着三根木头垂在底下
    hang = []
    for j, (dy, d, x0, za, zb, sd) in enumerate(((.33, .150, 1.900, -1.05, .84, 671), (.52, .118, 1.925, -1.02, .70, 672), (.76, .162, 1.880, -.96, .93, 673))):
        yy = -1.0 - dy
        p = k.wood((x0 - .02, yy + .03 * j, za), (x0 + .02, yy - .05 * j, zb), (0, 1, 0), d, None, N, 165, (.36, 1, 1), kind=ROUND, wane=.09, facet=.0018, sa=.93, e0=SAWN, e1=[AXED, SAWN, ROTTEN][j], x1=[.05, 0, .05][j], la1=r.normal(0, .1), pitha=r.uniform(-.01, .01), tone=r.uniform(.8, 1.0),
                   soak=.35, soak1=.8, soak1l=.2, seed=sd)
        p.split(r.uniform(0, 360), p.L - .6, p.L + .2, .010, d * .4, sd % 7).split(r.uniform(180, 360), p.L - .5, p.L + .2, .008, d * .4, sd % 5)
        hang.append((p, d))
    for z, group, sides, bend in ((Zf, front, 4, None), (Zb, back, 4, 4)):
        for i, p in enumerate(group):
            s_ = 1 if i else -1
            pts = [p[-1], p[-1] + [.035, -.05, 0]]
            for j, (h, d) in enumerate(hang):
                c = h.at((z - h.Oz) / h.Tz)
                e = 1 if (i + j) % 2 else -1
                pts += [c + [e * (d / 2 + R) * .92, d * .30, s_ * R * 1.05], c + [e * (d / 2 + R) * .92, -d * .30, s_ * R * 1.05]]
            t = dangle(pts[-1], [-.2 * s_, -1, .1], .30 + .28 * (i ^ (z < 0)), n=8, stiff=.2, seed=50 + i + (z < 0) * 3, wob=.06)
            full = join(np.asarray(p) if z > 0 else smooth(p, .02), smooth(np.array(pts), .018), t)
            k.rope(full, '编', N, sides=sides, bend=bend, tol=.0054 if z > 0 else .0075, far=.3)
            if z > 0: k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.13, scale=.85, seed=60 + i)


SETS.update(zc_gallery_dn1=gallery_dn1)


def gallery_dn2(k):
    """栈道，4 米里降 2 米：一整根大树干从左上斜到右下，像条脊梁，朝上的一面砍出一级一级的座，每一级横着搁一块厚板当踏板，拿木钉钉死、拿绳子勒住。
    第五级没了，只剩砍出来的座和半截木钉；第七级前半边断了；第三级的钉子松了，斜过去一点。树干根那头朝上，几条根扒在头一根梁上；半腰底下一根带杈的木头当拐杖顶着。
    左头路面在 (-2, 0)，右头在 (2, -2)；原点在左右正中、左头路面那么高"""
    r = np.random.default_rng(612)
    k.cord('捆', .0215, old=.75); k.cord('扎', .0145, old=.7)
    N, FR = 'a', (.42, 1, 1)
    line = lambda x: -.2 - .45 * (x + 1.7778)                               # 踏板面连成的那条斜线
    Rs = .205
    off = .062 - .030 + Rs / np.cos(np.arctan(.45)) + .004
    a, b = np.array([2.02, line(2.02) - off, -.02]), np.array([-2.06, line(-2.06) - off, .02])
    s = k.wood(a, b, (0, 1, 0), 2 * Rs, None, N, 3000, (.6, 1, 1), kind=ROUND, wane=.075, facet=.0025, sa=1.10, e0=ROTTEN, x0=.09, e1=ROTTEN, x1=.05, bowb=-.070, bowa=.06, wava=.022, wavb=.018, twist=.15, soak0=.6, soak0l=.3, soak1=.5, soak1l=.3, tone=.96, seed=701, pitha=.03, pithb=-.02)
    th = np.arctan2(s.Ty, -s.Tx)
    cot = 1 / np.tan(th)
    deep = .088
    # 每一级：多宽、多厚、前头伸到哪、后头伸到哪、什么料、出什么事
    ROW = [(.36, .070, .74, -.98, 'b', ''), (.31, .082, .60, -1.04, 'h', ''), (.34, .064, .82, -.92, 'b', 'loose'), (.38, .078, .70, -1.00, 'b', ''), (.33, .07, .7, -1, 'b', 'gone'), (.35, .090, .88, -.95, 'h', ''), (.32, .068, .10, -1.02, 'b', 'half'),
           (.37, .074, .66, -.90, 'b', 'bite'), (.33, .084, .78, -1.00, 'b', '')]
    pegs = []
    for i, (w, h, z1, z0, kd, ev) in enumerate(ROW):
        ys = -.2 * (i + 1) - h + r.normal(0, .004)                          # 座在多高
        t = float(np.interp(ys, *(lambda T_: (s.at(T_, 0, Rs - deep)[:, 1], T_))(np.linspace(.05, s.L - .05, 200))))
        s.chop(90, t, deep, deep * np.tan(th) + .010, cot * (1 + r.normal(0, .02)))
        c = s.at(t, 0, Rs - deep)
        x = c[0] + .098 + r.normal(0, .008)
        if ev == 'gone':
            s.shine(90, t - .10, .10, .5, .10)
            p = k.wood((x + .01, ys - .05, .012), (x + .035, ys + .062, .010), (0, 0, 1), .044, None, N, 90, (1, 1, 1), kind=ROUND, wane=.08, facet=.002, e1=SNAPPED, x1=.03, seed=729, tone=1.05)
            continue
        yaw = r.normal(0, .012) + (.135 if ev == 'loose' else 0)
        roll, tip = r.normal(0, .020), r.normal(0, .010) + (-.035 if ev == 'loose' else 0)
        end, ex = [(SAWN, 0), (AXED, .035), (AXED, .05), (SAWN, 0), (SAWN, 0), (ROTTEN, .04), (SNAPPED, .20), (AXED, .04), (SAWN, 0)][i]
        cy = ys + h / 2 if kd == 'b' else ys + .010 + h - .30 * w * .38
        kw = dict(e0=[SAWN, AXED][i % 2], x0=.03 * (i % 2), e1=end, x1=ex, la1=r.normal(0, .10), lb1=r.normal(0, .08), bowb=r.normal(-.004, .005), bowa=r.normal(0, .010), twist=r.normal(0, .03), tone=r.uniform(.78, 1.12), warm=r.uniform(0, .5), soak1=r.uniform(.5, .9), soak1l=r.uniform(.08, .22),
                  rot=[0, .2, .1, 0, 0, .3, .4, .1, 0][i], seed=710 + i, pitha=r.uniform(-.06, .06), pithb=r.uniform(-.10, .02))
        A_, B_ = np.array([x - yaw * .9, cy + tip, z0]), np.array([x + yaw * .7, cy - tip, z1])
        up = (-np.sin(roll), np.cos(roll), 0)
        if kd == 'h':
            p = k.wood(A_, B_, up, w, w * .76, N, 330, (.40, 1, 1), kind=HALF, wane=.07, edge=.014, facet=.0018, **kw)
            p.house(270, -z0 + .02, .24, w * .38 - (cy - ys))
        else:
            p = k.wood(A_, B_, up, w, h, N, 260 if end != SNAPPED else 420, (.40, 1, 1), kind=BOARD, wane=r.uniform(.014, .024), edge=r.uniform(.010, .017), cup=r.normal(.003, .004), **kw)
        for _ in range(int(r.integers(1, 4))):
            p.split(90 + r.uniform(-65, 65), p.L - r.uniform(.15, .7), p.L + r.uniform(.1, .3), r.uniform(.006, .013), r.uniform(.03, .06), int(r.integers(1, 99)))
        if r.random() < .7: p.knot(r.uniform(.4, .9) * p.L, 90 + r.uniform(-50, 50), r.uniform(.014, .024))
        p.shine(90, -z0 + .02, .36, .95, w * .5)
        if ev == 'bite': p.bite(18, p.L - .30, .15, .05, .06, 4)
        if ev == 'half': p.split(84, .3, p.L + .4, .016, .07, 6)
        # 当中一根木钉，露个头
        j = -.05 if i % 2 else .045
        top_ = p.reach([x + .01, cy + .3, j], [0, -1, 0], .5)[0]
        k.wood(top_ - [0, .10, 0], top_ + [.004, .016 + .012 * (i % 3), .002], (0, 0, 1), .046, .042, N, 90, (1, 1, 1), kind=HEWN if i % 3 else ROUND, edge=.007, wane=.05, facet=.002, e1=[AXED, ROTTEN, SAWN][i % 3], x1=.012, seed=730 + i, tone=1.12)
        pegs.append((i, p, x, cy, w, h))
    # 勒踏板的绳：一根绳压过板面、从树干底下绕过来，斜着打叉。不是每一级都有
    for i, zz, turns, sd in ((0, .19, 2.2, 3), (3, -.20, 1.3, 5), (5, .20, 2.3, 7), (8, .18, 1.4, 9)):
        _, p, x, cy, w, h = next(q for q in pegs if q[0] == i)
        c = s.at(float(np.interp(x, s.at(np.linspace(0, s.L, 80))[::-1, 0], np.linspace(0, s.L, 80)[::-1])))
        hw = w / 2
        up_ = p.reach([x, cy + .3, zz], [0, -1, 0], .5)[0][1]
        q = .0145
        ring = []
        for m in range(int(np.ceil(turns))):
            dx = .032 * m - .02
            sg = 1 if m % 2 else -1
            ring += [[x - hw * .55 + dx, up_ + q, zz - .02 * sg], [x + hw * .55 + dx, up_ + q, zz + .02 * sg], [x + hw + q * 1.2, cy - h * .2, zz + .02 * sg], [x + hw * .75 + dx, c[1] - .10, Rs * .92 * np.sign(zz) + zz * .2], [x + .10 + dx, c[1] - Rs * 1.06, .06 * np.sign(zz)],
                     [x + .02 + dx, c[1] - Rs * 1.02, -.10 * np.sign(zz)], [x - hw * .8 + dx, c[1] + .02, zz * .9], [x - hw - q * 1.2, cy - h * .1, zz - .02 * sg]]
        ring = smooth(np.array(ring), .018)
        t_ = dangle(ring[-1], [-.2, -1, .3 * np.sign(zz)], r.uniform(.14, .34), n=7, stiff=.12, seed=sd, wob=.07)
        k.rope(join(ring, t_), '扎', N, sides=5, tol=.004)
        k.fray(t_[-1], t_[-1] - t_[-2], '扎', N, n=2, long=.09, scale=.7, seed=sd)
    # 两头的梁
    bot = lambda x: s.at(float(np.interp(x, s.at(np.linspace(0, s.L, 80))[::-1, 0], np.linspace(0, s.L, 80)[::-1])))[1] - Rs / np.cos(th)
    b1 = k.wood((-1.58, bot(-1.58) - .125, -1.95), (-1.64, bot(-1.62) - .135, .86), (0, 1, 0), .262, None, N, 640, FR, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.06, soak1=.8, soak1l=.15, soak0=.9, soak0l=.7, seed=741, tone=.90)
    b2 = k.wood((1.36, bot(1.36) - .125, -1.95), (1.33, bot(1.34) - .130, .70), (0, 1, 0), .245, .250, N, 640, FR, kind=HEWN, edge=.022, wane=.06, facet=.0045, e1=SNAPPED, x1=.14, soak1=.8, soak1l=.2, soak0=.9, soak0l=.7, seed=742, tone=.94)
    b1.split(200, 1.9, 3.0, .014, .10, 1).split(330, 2.0, 2.9, .010, .07, 2).knot(2.3, 170, .024)
    b2.split(250, 1.8, 2.9, .015, .10, 3).split(10, 2.0, 2.8, .009, .07, 4)
    for b, sd in ((b1, 751), (b2, 752)):
        c = b.at(.62)
        socket(k, c[0], c[1], .135, .138, (.60, .56, .46), N, sd, 340, roll=r.uniform(-7, 7), tone=.60)
    # 树根：扒在头一根梁上
    n = s.at(s.L - .10)
    for (dx, dy, dz), (ex_, ey, ez), w0, bw, sd in (((.02, -.04, .13), (.36, -.74, .40), .150, .10, 761), ((-.05, -.02, .10), (-.26, -.66, .22), .125, -.07, 762), ((.0, -.05, -.10), (.30, -.72, -.36), .140, .09, 763), ((-.06, .02, .02), (-.34, -.30, .05), .10, .04, 764)):
        g = k.wood(n + [dx, dy, dz], n + [ex_, ey, ez], (0, 0, 1), w0, None, N, 260, (1, 1, 1), kind=ROUND, sa=.42, wane=.17, facet=.002, wava=.03, wavb=.03, e0=ROTTEN, x0=.02, e1=[ROTTEN, SNAPPED][sd % 2], x1=.04, bowa=bw, seed=sd, tone=.90)
    # 拐杖：一根带杈的木头从底下顶着
    m = s.at(float(np.interp(.16, s.at(np.linspace(0, s.L, 80))[::-1, 0], np.linspace(0, s.L, 80)[::-1])))
    o = m - [0, Rs + .20, 0]
    c = k.wood((.40, m[1] - 2.05, -1.30), o + [.0, .03, 0], (0, 0, 1), .150, None, N, 520, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.86, e0=AXED, x0=.05, e1=SAWN, bowa=-.045, bowb=.05, wava=.03, wavb=.02, soak0=.9, soak0l=.6, seed=771, tone=1.02)
    c.split(80, .4, 1.7, .011, .06, 5).split(200, .9, 2.0, .009, .05, 6).knot(.8, 100, .020).knot(1.45, 40, .016)
    for z, h, sd in ((.255, .40, 772), (-.24, .30, 773)):
        k.wood(o + [0, -.10, z * .10], o + [.02, h, z * 1.10], (1, 0, 0), .098, None, N, 200, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.78, e0=ROTTEN, x0=.01, e1=[AXED, SNAPPED][sd % 2], x1=.05, bowa=.02 * np.sign(z), seed=sd, tone=1.0)
    socket(k, .42, m[1] - 2.02, .105, .110, (.46, .44, .60), N, 753, 340, roll=5, tone=.62)
    # 树干跟右头那根梁捆在一起
    t_ = float(np.interp(1.36, s.at(np.linspace(0, s.L, 80))[::-1, 0], np.linspace(0, s.L, 80)[::-1]))
    q = crosslash(s.at(t_), vec(s), Rs * 1.0, b2.at((s.at(t_)[2] - b2.Oz) / b2.Tz), vec(b2), .125, .0215, (1.6, 2.6))
    tail(k, q, [.3, -.8, .3], .5, 81, '捆', N, sides=6, tol=.004)


SETS.update(zc_gallery_dn2=gallery_dn2)


# ---------------- 歇脚的台子 ----------------

def gallery_rest(k):
    """歇脚的台子，4 米，比平常的栈道往外宽出去一截。底下两根撑从崖上同一个石眼里往两边张开，像个 V。靠里一条半圆木的长凳，坐得发亮，一头架在石头上。
    右后头一根歪树干从台子边上长出去似的，往左歪着、一道弯到底，灯就吊在枝头上；放灯的绳子贴着树干绕两圈下来，拴在腰上的木橛子上。
    灯挂在 HOOK 那一点（灯和家什的 zc_lamp_cage，原点就是挂着它的那一点），灯芯离板面 2.2 米。原点在这一段正中、走的面上"""
    r = np.random.default_rng(613)
    k.cord('捆', .0235, old=.7); k.cord('灯', .0130, old=.8); k.cord('扎', .0145)
    N, FR = 'a', (.42, 1, 1)
    HOOK = np.array([.42, 3.68, -.40])
    # 两根大梁和前头一根横木
    b1 = k.wood((-1.34, -.345, -1.95), (-1.40, -.335, 1.30), (0, 1, 0), .265, .270, N, 640, FR, kind=HEWN, edge=.022, wane=.06, facet=.0045, e1=SAWN, lb1=.10, soak1=.85, soak1l=.14, soak0=.9, soak0l=.7, seed=801, tone=.93)
    b2 = k.wood((1.26, -.350, -1.95), (1.33, -.355, 1.18), (0, 1, 0), .280, None, N, 640, FR, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.07, soak1=.8, soak1l=.14, soak0=.9, soak0l=.7, seed=802, tone=.90)
    b1.split(200, 2.2, 3.5, .015, .10, 1).split(350, 2.5, 3.4, .010, .07, 2).split(75, 2.4, 3.5, .009, .07, 3).knot(2.5, 185, .024)
    b2.split(215, 2.1, 3.4, .016, .11, 4).split(320, 2.4, 3.3, .010, .07, 5).knot(2.2, 170, .026).knot(2.7, 240, .018)
    for b, sd in ((b1, 811), (b2, 812)):
        c = b.at(.62)
        socket(k, c[0], c[1], .142, .146, (.62, .58, .46), N, sd, 340, roll=r.uniform(-7, 7), tone=.60)
    f = k.wood((-2.02, -.142, .92), (1.98, -.130, .88), (0, 1, 0), .180, None, N, 620, (.7, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=AXED, x0=.05, e1=SAWN, sa=.86, bowb=-.012, bowa=.02, seed=803, tone=1.0)
    f.split(265, .4, 2.0, .012, .07, 6).split(285, 1.8, 3.3, .010, .06, 7).knot(1.3, 280, .022).knot(2.9, 265, .018)
    k.wood((-1.98, -.138, -.76), (2.00, -.134, -.72), (0, 1, 0), .160, None, N, 220, (.6, .8, .8), kind=ROUND, wane=.09, facet=.002, e0=SAWN, e1=AXED, x1=.03, seed=804, tone=.9)
    # 一个石眼里张开两根撑
    F = np.array([-.34, -2.50, -1.42])
    s1 = k.wood(F + [-.05, .02, 0], (-1.40, -.500, .84), (0, 0, 1), .200, None, N, 660, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.82, e0=AXED, x0=.05, e1=AXED, x1=.04, bowa=.05, bowb=.04, wava=.03, wavb=.02, soak0=1, soak0l=.8, seed=805, tone=.98)
    s2 = k.wood(F + [.07, .05, .03], (1.32, -.505, .78), (0, 0, 1), .175, None, N, 660, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.86, e0=AXED, x0=.05, e1=AXED, x1=.04, bowa=.07, bowb=.03, wava=.035, wavb=.02, soak0=1, soak0l=.8, seed=806, tone=1.02)
    s1.split(80, .6, 2.2, .013, .07, 8).split(150, 1.5, 2.9, .009, .05, 9).knot(1.1, 60, .026).knot(2.0, 120, .020)
    s2.split(100, .4, 1.8, .012, .06, 1).split(40, 1.6, 2.9, .009, .05, 2).knot(1.5, 80, .024).knot(2.3, 30, .017)
    c = s2.at(1.52, s2.ha * .5, 0)
    k.wood(c, c + [.13, -.06, .12], (0, 0, 1), .070, None, N, 120, (1, 1, 1), kind=ROUND, wane=.15, facet=.002, e1=SNAPPED, x1=.04, sa=.75, seed=807, tone=.95)
    q_ = k.rock((F[0] + .01, F[1] - .06, WALL - .13), (.78, .56, .50), (0, 0, 4), N, 420, edge=.045, seed=813, wane=.55, relief=.0045, soak=.25, moss=.35, facet=.020, tone=.64)
    q_.mortise(.39, .02, .22, .125, True, .16)
    for s, b, z, sd in ((s1, b1, .80, 3), (s2, b2, .74, 5)):                # 撑头跟梁捆在一起
        o, m = b.at((z - b.Oz) / b.Tz), s.at(s.L - .06)
        q = girdle([(o, .140), (m, .088)], [b.Tx, b.Ty, b.Tz], .0235, 2.6, start=(1 if sd == 3 else -1, .4, 0), n=22)
        t = tail(k, q, [.2, -1, .2], .30 + .06 * sd, 20 + sd, '捆', N, sides=5, tol=.005)
        k.fray(t, [0, -1, 0], '扎', N, n=3, long=.12, scale=.8, seed=22 + sd)
    # 板：当中的往外伸，两头的跟平常一样长
    DECK = [(.29, 0, ''), (.24, .022, ''), (.33, .020, 'out'), (.21, .028, 'out'), (.30, .020, 'low'), (.26, .024, 'out'), (.35, .020, 'out'), (.22, .030, 'split'), (.31, .022, 'out'), (.27, .026, 'snap'), (.24, .020, 'out'), (.33, .028, ''), (.25, .02, '')]
    fix = (3.97 - sum(w + g for w, g, _ in DECK)) / (len(DECK) - 1)
    x = -1.985
    for i, (wd, gap, ev) in enumerate(DECK):
        x += gap + (fix if i else 0)
        c, x = x + wd / 2, x + wd
        h = r.uniform(.048, .070) if ev != 'low' else .040
        z1 = (.90 if ev == '' else 1.28) + r.normal(0, .05)
        z0 = -1.21 + r.uniform(0, .05)
        end, ex = [(SAWN, 0), (AXED, .03), (ROTTEN, .04)][int(r.choice(3, p=(.45, .40, .15)))]
        if ev == 'snap': end, ex, z1 = SNAPPED, .20, .86
        yaw, roll = r.normal(0, .020), r.normal(0, .016)
        p = k.wood((c - yaw, -.055 + h / 2, z0), (c + yaw, -.055 + h / 2, z1), (-np.sin(roll), np.cos(roll), 0), wd, h, N, 185 if end != SNAPPED else 340, (.36, 1, 1), cup=r.normal(.003, .005), wane=r.uniform(.010, .022), edge=r.uniform(.009, .016), e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .08),
                   lb1=r.normal(0, .10), twist=r.normal(0, .03), bowb=r.normal(-.004, .006), bowa=r.normal(0, .010), tone=r.uniform(.74, 1.10), warm=r.uniform(0, .5), soak1=r.uniform(.5, .9), soak1l=r.uniform(.08, .25), soak0=.9, soak0l=.5, rot=r.choice([0, .1, .3]), seed=820 + i, pitha=r.uniform(-.07, .07), pithb=r.uniform(-.13, .03))
        for _ in range(int(r.integers(1, 4))):
            p.split(90 + r.uniform(-70, 70), p.L - r.uniform(.15, .7), p.L + r.uniform(.1, .3), r.uniform(.005, .012), r.uniform(.03, .06), int(r.integers(1, 99)))
        if r.random() < .6: p.knot(r.uniform(.5, .92) * p.L, 90 + r.uniform(-50, 50), r.uniform(.012, .022))
        p.shine(90, 1.2, .45, r.uniform(.7, 1.0), wd * r.uniform(.4, .7))
        if i in (2, 3, 4, 5): p.shine(90, .62, .22, .8, wd * .5)             # 凳子跟前，脚蹭的
        for a in (-.27, .27):
            t = .90 - z0 + r.normal(0, .012)
            if t < p.L - .05: p.nail(90, t, a * wd, .012, .004).stain(90, t, t + r.uniform(.10, .24), a * wd, .016, .8)
        if ev == 'split': p.split(84, 1.1, p.L + .6, .020, .08, 7)
    # 长凳：一爿劈开的树干，左头架在一截木墩上，右头架在石头上
    e = k.wood((-1.70, .325, -.95), (.24, .335, -.92), (0, 1, .03), .36, .30, N, 1050, (.8, 1, 1), kind=HALF, wane=.09, edge=.020, facet=.0025, e0=AXED, x0=.06, e1=SNAPPED, x1=.10, sa=.92, bowb=-.012, warm=.45, tone=1.10, seed=841, pithb=-.03, soak=.05)
    e.shine(90, .62, .24, 1.0, .12).shine(90, 1.32, .20, .9, .11).split(86, .3, 1.5, .010, .06, 3).split(100, 1.1, 2.2, .012, .07, 4).split(290, .2, 1.6, .011, .06, 5).knot(1.0, 290, .026).knot(1.65, 60, .018)
    k.wood((-1.36, -.01, -.95), (-1.38, .235, -.94), (1, 0, 0), .240, None, N, 260, (1, 1, 1), kind=ROUND, wane=.08, facet=.002, e0=SAWN, e1=SAWN, seed=842, tone=.86, soak=.2).split(80, -.1, .4, .012, .06, 2).split(130, .0, .4, .008, .05, 3)
    k.rock((-.14, .105, -.94), (.44, .24, .34), (12, 0, 3), N, 300, edge=.03, seed=843, wane=.6, facet=.014, soak=.1, moss=.35, tone=.86)
    # 挂灯的树干：脚下靠着右边那根梁，往左歪着上去；半腰上原来的梢早断了，剩一截茬，旁边那根枝子接着往左弯出去，连成一道弯
    M0, M1 = np.array([1.50, -.52, -.90]), np.array([1.19, 1.98, -.80])
    m = k.wood(M0, M1, (0, 0, 1), .205, None, N, 800, (.8, 1, 1), kind=ROUND, wane=.11, facet=.002, sa=.80, e0=SAWN, e1=ROTTEN, x1=.20, bowa=-.040, bowb=.03, wava=.022, wavb=.03, twist=.25, soak0=.7, soak0l=.6, seed=851, tone=.98)
    m.split(75, .8, 2.2, .013, .07, 1).split(110, 1.5, 2.7, .010, .06, 2).split(160, .3, 1.5, .010, .06, 3).knot(1.35, 70, .026).knot(2.05, 120, .020)
    n = m.at(m.L - .10)
    arm = k.wood(n + [.066, -.34, 0], HOOK + [-.17, .145, .05], (0, 0, 1), .170, None, N, 760, (.9, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.36, e0=ROTTEN, x0=.14, e1=SNAPPED, x1=.05, bowa=-.200, bowb=.02, wava=.028, wavb=.03, twist=.3, seed=852, tone=1.0)
    arm.split(85, .3, 1.5, .009, .05, 4).split(250, .5, 1.6, .008, .04, 6).knot(.62, 100, .022).knot(1.25, 60, .016).knot(1.7, 110, .012)
    top = k.wood(n + [.02, -.16, -.01], n + [.23, .30, -.06], (0, 0, 1), .128, None, N, 300, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, sa=.80, e0=ROTTEN, x0=.02, e1=SNAPPED, x1=.13, bowa=.02, seed=853, tone=.96)
    top.split(70, .2, .7, .010, .05, 5)
    for w, t, d, l, sd in ((arm, 1.02, (.10, .20, .04), .036, 854), (m, 1.55, (.19, .13, .06), .048, 855), (arm, 1.62, (-.09, .13, -.03), .026, 856)):      # 小枝早掰断了，留着茬
        c = w.at(t, 0, 0)
        k.wood(c, c + d, (0, 0, 1), l * 1.25, None, N, 100, (1, 1, 1), kind=ROUND, wane=.14, facet=.0012, sa=.72, e1=SNAPPED, x1=.035, seed=sd, tone=.95)
    # 树干绑在台子上：贴着后头那根长木、右边那根梁各一道
    for y0, o, sd in ((-.13, np.array([1.52, -.135, -.725]), 1), (-.36, b2.at((-.84 - b2.Oz) / b2.Tz), 2)):
        c = m.at((y0 - m.Oy) / m.Ty)
        if sd == 1:
            q = girdle([(c, .104), (o + [0, 0, 0], .082)], [0, 1, 0.02], .0235, 2.4, start=(1, 0, .3), n=22)
        else:
            q = crosslash(c, vec(m), .104, o, vec(b2), .140, .0235, (1.4, 1.8))
        tail(k, q, [.3, -.6, .5], .22 + .12 * sd, 60 + sd, '捆', N, sides=4, tol=.0085)
    # 放灯的绳子：枝头上绕两圈，贴着枝子、树干绕两圈下来，拴在树干腰上的木橛子上，多的绕成一把挂着
    R = k.cords['灯']['R']
    th = float(np.interp(HOOK[0] + .040, arm.at(np.linspace(0, arm.L, 100))[::-1, 0], np.linspace(0, arm.L, 100)[::-1]))
    pg = m.at((1.22 - m.Oy) / m.Ty, 0, 0)
    peg = k.wood(pg + [-.02, .01, .02], pg + [-.10, .05, .235], (0, 1, 0), .050, None, N, 130, (1, 1, 1), kind=ROUND, wane=.10, facet=.0015, e1=AXED, x1=.02, seed=857, tone=1.1)
    wr = arm.loop(th, R, turns=2.5, start=0, pitch=-.029, n=20)
    pq = peg.loop(.165, R, turns=-3.2, start=pi * .5, pitch=.026, n=16)
    drop = smooth(np.array([wr[0], wr[0] + [0, -.05, 0], [HOOK[0], HOOK[1] - .10, HOOK[2]], HOOK + [.004, -.20, 0]]), .02)

    def hug(w, t0, t1, a0, turns, n=40):
        """贴着木头面走：t0 到 t1，绕 turns 圈"""
        t, g = np.linspace(t0, t1, n), a0 + np.linspace(0, turns, n) * 2 * pi
        c, o = w.at(t), w.at(t, np.cos(g) * .30, np.sin(g) * .30)
        return w.reach(o, c - o, .30) + unit(o - c) * R * .9
    h1 = hug(arm, th - 2.5 * .029 - .05, .42, pi, .85)
    h2 = hug(m, m.L - .30, (1.22 - m.Oy) / m.Ty + .10, pi + 2 * pi * .95, .80)
    run = smooth(np.concatenate([wr[-1:], h1[1::3], h2[1::3], [pq[0]]]), .022)[1:-1]
    # 绳把：在橛子上来回绕的几个大圈
    c = peg.at(.185)
    loops = []
    for i in range(3):
        a = np.linspace(0, 2 * pi, 15)[:-1] + .2 * i
        rx, ry = .085 + r.uniform(-.012, .02), .235 + r.uniform(-.04, .05)
        loops.append(np.stack([c[0] + rx * np.sin(a) + r.uniform(-.012, .012), c[1] + R + .024 - ry + ry * np.cos(a), c[2] - .035 + .022 * i + .012 * np.sin(a * 2 + i)], 1))
    hank = smooth(np.concatenate(loops), .02)
    end = dangle(hank[-1], [.3, -1, .4], .55, n=9, stiff=.15, seed=71, wob=.06)
    k.rope(join(drop[::-1], wr[1:], run, pq, hank, end), '灯', N, sides=4, tol=.0060)
    k.fray(end[-1], end[-1] - end[-2], '灯', N, n=2, long=.10, scale=.7, seed=72)
    print('    挂灯的点', HOOK, '绳圈底', wr[:, 1].min().round(3), '枝子在', arm.at(th).round(3))


SETS.update(zc_gallery_rest=gallery_rest)


# ---------------- 翻过石棱的一段 ----------------

def gallery_rib(k):
    """栈道过石棱的一段，4 米：石棱的头正好到路面这么高，顶上凿平了一块，踩出一溜浅槽，人就从石头上翻过去。左边三根圆木并着搭过来，头架在石头凿出来的台口里；
    右边一整块厚木板，左头压着石头，右头过了梁还伸出去四十公分，搭在下一段的板上，断头斜着劈掉一片，免得绊脚；旁边一条窄的补上。石头缝里楔着一根歪桩，绳子绕了几道，两头都断了。
    石棱往下的身子归崖壁那一路：把一根石棱（比如 zc_cliff_j）的顶放在 y = -1.0 上下，接在这块石头底下。原点在这一段正中、走的面上"""
    r = np.random.default_rng(614)
    k.cord('捆', .0225, old=.75); k.cord('扎', .0140)
    N, FR = 'a', (.42, 1, 1)
    # 石头：石棱断了头剩下的几片，竖着裂开、挨在一块儿站着，高低差一点；左右两边凿出台口，好搁木头
    A = k.rock((-.40, -.72, -.10), (.86, 1.42, 1.62), (4, 0, 1.5), N, 1100, edge=.055, seed=871, rot=1, wane=.60, facet=.022, soak=.25, moss=.30, tone=.86)
    A.house(90, .0, .40, .235).bite(90, .72, .55, .030, .26, 3)
    B = k.rock((.30, -.80, -.16), (.66, 1.62, 1.84), (-5, 0, -2), N, 1100, edge=.055, seed=872, rot=1, wane=.66, facet=.024, soak=.30, moss=.35, tone=.80)
    B.house(90, .66, .27, .125).bite(90, .20, .50, .026, .24, 5)
    k.rock((.76, -.98, .02), (.46, 1.40, 1.36), (8, 2, -5), N, 700, edge=.055, seed=873, wane=.75, facet=.024, soak=.45, moss=.35, tone=.72)
    k.rock((-.92, -1.08, .06), (.42, 1.36, 1.26), (-7, 0, 4), N, 560, edge=.055, seed=877, wane=.75, facet=.024, soak=.5, moss=.35, tone=.68)
    k.rock((.46, -.30, -1.14), (1.62, .92, .62), (-10, 6, 15), N, 620, edge=.06, seed=874, wane=1.05, facet=.028, soak=.2, moss=.45, tone=.92)
    k.rock((-.74, -.20, -1.06), (.74, .56, .50), (22, 4, -24), N, 260, edge=.045, seed=875, wane=1.05, facet=.022, soak=.3, moss=.4, tone=.80)
    # 左边：三根圆木并着，头搁在石头台口上
    b1 = k.wood((-1.55, -.330, -1.95), (-1.62, -.345, .98), (0, 1, 0), .265, None, N, 640, FR, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.06, la1=.10, soak1=.85, soak1l=.14, soak0=.9, soak0l=.7, seed=881, tone=.92)
    b1.split(210, 2.0, 3.1, .015, .10, 1).split(335, 2.2, 3.0, .010, .07, 2).knot(2.3, 180, .025)
    socket(k, -1.545, -.330, .140, .145, (.60, .56, .46), N, 891, 340, roll=5, tone=.60)
    LOG = [(-.86, .20, -2.02, -.70, 0), (-.52, .235, -1.99, -.58, 1), (-.265, .205, -2.03, -.80, 2), (-.03, .250, -1.98, -.50, 3), (.225, .215, -2.02, -.66, 4), (.47, .24, -1.99, -.42, 5), (.70, .19, -2.03, -.74, 6)]
    for z, d, x0, x1, i in LOG:
        p = k.wood((x0, -d / 2 + r.normal(0, .006), z), (x1 + r.uniform(-.05, .08), -d / 2 + r.normal(0, .008) - .004, z + r.normal(0, .02)), (0, 1, 0), d, None, N, [200, 200, 220, 260, 300, 420, 560][i], (.8, 1, 1), kind=ROUND, wane=r.uniform(.07, .12), facet=.002, sa=r.uniform(.84, .98), e0=SAWN, e1=[AXED, ROTTEN, AXED, SNAPPED, AXED, ROTTEN, AXED][i],
                   x1=[.05, .05, .06, .12, .05, .06, .06][i], tone=r.uniform(.78, 1.08), warm=r.uniform(0, .5), soak1=r.uniform(.4, .8), soak1l=r.uniform(.1, .25), rot=r.choice([0, .15, .3]), seed=900 + i)
        p.groove(.62, .60, .022, 90).shine(90, .70, .55, .9 if 1 < i < 5 else .3, d * .4)
        p.split(r.uniform(20, 160), p.L - r.uniform(.4, 1.0), p.L + .2, .009, .06, int(r.integers(1, 99))).split(r.uniform(200, 340), p.L - r.uniform(.5, 1.1), p.L + .2, .012, .07, int(r.integers(1, 99)))
        if i > 3: p.knot(r.uniform(.4, 1.0), r.uniform(230, 320), .022)
        last = p
    # 一道横着勒过去的绳：把几根圆木一上一下编在一起，绕在前头那根上
    # 右边：一整块厚板，旁边一条窄的
    b2 = k.wood((1.50, -.212, -1.95), (1.57, -.196, .92), (0, 1, 0), .225, .230, N, 620, FR, kind=HEWN, edge=.020, wane=.06, facet=.0045, e1=ROTTEN, x1=.06, rot=.25, soak1=.9, soak1l=.2, soak0=.9, soak0l=.7, seed=882, tone=.88)
    b2.split(250, 1.8, 3.0, .014, .09, 3).split(20, 2.0, 2.9, .009, .06, 4).bite(225, 2.5, .13, .05, .09, 3)
    socket(k, 1.50, -.214, .125, .130, (.56, .54, .46), N, 892, 340, roll=-4, tone=.62)
    big = k.wood((.42, -.022, .06), (2.44, .058, .12), (.05, 1, 0), .82, .150, N, 1350, (.7, 1, 1), kind=BOARD, wane=.045, edge=.024, facet=.004, cup=-.010, e0=AXED, x0=.07, e1=AXED, x1=.03, la0=.10, la1=.05, sa=1.04, sb=.68, bowb=-.026, warm=.5, tone=1.10, rot=.1, soak0=.3, soak0l=.2, soak1=.5, soak1l=.15, seed=893, pithb=-.10)
    big.slice(90, big.L - .33, 3.2, -.20)
    big.shine(90, .80, .62, 1.0, .24).split(86, .3, 1.7, .012, .09, 1).split(97, -.2, .7, .014, .10, 2).split(-84, .4, 1.6, .012, .09, 3).split(78, 1.2, 2.3, .010, .07, 4).knot(.95, 74, .034).knot(1.38, 108, .022).bite(-14, .70, .20, .05, .08, 5)
    nar = k.wood((.66, -.030, -.60), (1.99, -.048, -.66), (0, 1, 0), .34, .090, N, 330, (.6, .9, .9), kind=BOARD, wane=.024, edge=.016, e0=SAWN, e1=AXED, x1=.03, tone=.90, seed=894, soak1=.6, soak1l=.2)
    nar.shine(90, .7, .4, .5, .10).split(80, .5, 1.6, .010, .05, 6)
    # 厚板的钉：两根木钉楔进梁里
    for z, sd in ((-.20, 1), (.33, 2)):
        c = big.reach([1.54, .3, z], [0, -1, 0], .6)[0]
        k.wood(c - [0, .14, 0], c + [.006, .020 + .012 * sd, .004], (0, 0, 1), .052, .048, N, 90, (1, 1, 1), kind=HEWN if sd == 1 else ROUND, edge=.008, wane=.05, facet=.002, e1=AXED, x1=.012, seed=895 + sd, tone=1.12)
    # 石头缝里楔着的桩
    q = k.wood((-.20, -.30, -.78), (-.44, 1.10, -.86), (0, 0, 1), .135, None, N, 460, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.80, e0=SAWN, e1=SNAPPED, x1=.10, bowa=.03, wava=.015, soak0=.8, soak0l=.3, seed=898, tone=1.02)
    q.split(80, .5, 1.5, .011, .06, 1).split(120, .2, .9, .008, .05, 2).knot(.85, 70, .020).groove(1.12, .09, .010)
    g = q.loop(1.10, .0225, turns=3.4, start=2.4, pitch=.047, n=34)
    e0 = dangle(g[0], g[0] - g[1], .30, n=7, stiff=.22, seed=5, wob=.05)
    e1 = dangle(g[-1], g[-1] - g[-2], .74, n=12, stiff=.22, seed=6, wob=.06)
    k.rope(join(e0[::-1], g, e1), '捆', N, sides=6, tol=.0045)
    k.fray(e1[-1], e1[-1] - e1[-2], '扎', N, n=4, long=.18, scale=.95, seed=7)
    k.fray(e0[-1], e0[-1] - e0[-2], '扎', N, n=3, long=.12, scale=.85, seed=8)


SETS.update(zc_gallery_rib=gallery_rib)


# ---------------- 从上头吊着的一段 ----------------

def gallery_hang(k):
    """吊着的一段栈道，4 米：底下没有梁也没有撑，前后两根长木托着板，四根绳子从头顶上两根短梁直直垂下来吊住。左前那根是两股绞在一起的，当中别着一根绞棍；右前那根接过一回，打着结；
    短梁上还剩一截断了的，断下来的那半截搭在板边上往下垂。右头比左头低三公分，踩上去会晃。
    两根短梁插在头顶的崖里，离板面 4.2 米：上头得有往外探的崖，或者是上一层栈道。原点在这一段正中、走的面上。骨架一串，从梁底下到板，板子当成一整块不拧，风平常大的时候挪不到三厘米"""
    r = np.random.default_rng(615)
    k.cord('吊', .0245, old=.7); k.cord('扎', .0140)
    N, FR = 'a', (.42, 1, 1)
    TOP = 4.20
    dip = lambda x: -.0075 * (x + 2)
    ba = k.wood((-1.34, TOP + .02, -1.95), (-1.24, TOP + .06, .86), (0, 1, 0), .235, None, N, 520, FR, kind=ROUND, wane=.10, facet=.002, sa=.92, e1=AXED, x1=.06, la1=.1, soak1=.7, soak1l=.14, soak0=.9, soak0l=.7, seed=921, tone=.92)
    bb = k.wood((1.44, TOP + .10, -1.95), (1.36, TOP + .04, .82), (0, 1, 0), .215, .220, N, 520, FR, kind=HEWN, edge=.020, wane=.06, facet=.0045, e1=ROTTEN, x1=.06, rot=.25, soak1=.8, soak1l=.18, soak0=.9, soak0l=.7, seed=922, tone=.90)
    ba.split(200, 1.9, 3.0, .013, .09, 1).split(330, 2.1, 2.9, .009, .06, 2).knot(2.2, 260, .022)
    bb.split(255, 1.8, 2.9, .013, .09, 3).split(190, 2.0, 2.8, .009, .06, 4)
    for b, sd in ((ba, 923), (bb, 924)):
        c = b.at(.62)
        socket(k, c[0], c[1], .125, .130, (.56, .52, .46), N, sd, 320, roll=r.uniform(-7, 7), tone=.60)
    lf = k.wood((-1.985, dip(-2) - .143, .57), (1.985, dip(2) - .143, .55), (0, 1, 0), .175, None, N, 640, (.7, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=SAWN, e1=AXED, x1=.05, sa=.88, bowb=-.018, bowa=.02, seed=925, tone=1.02)
    lf.split(262, .5, 2.2, .013, .07, 5).split(285, 1.9, 3.6, .010, .06, 6).knot(1.4, 275, .024).knot(2.9, 262, .018)
    lb = k.wood((-1.985, dip(-2) - .138, -.76), (1.985, dip(2) - .138, -.74), (0, 1, 0), .160, None, N, 220, (.6, .8, .8), kind=ROUND, wane=.09, facet=.002, e0=AXED, x0=.04, e1=SAWN, bowb=-.018, seed=926, tone=.9)
    # 板：吊绳从板缝里穿上来，那两道缝留宽一点
    XL, XR = -1.30, 1.40
    DECK = [(.30, 0, ''), (.27, .024, 'long'), (.25, .075, ''), (.34, .022, 'bite'), (.22, .030, ''), (.31, .020, 'long'), (.26, .026, 'slip'), (.29, .024, ''), (.23, .034, 'snap'), (.33, .020, ''), (.24, .026, 'long'), (.28, .075, ''), (.24, .022, 'short')]
    fix = (3.97 - sum(w + g for w, g, _ in DECK)) / (len(DECK) - 3)
    x = -1.985
    for i, (wd, gap, ev) in enumerate(DECK):
        x += gap + (fix if i not in (0, 2, 11) else 0)
        c, x = x + wd / 2, x + wd
        if i == 1: XL = x + .0375
        if i == 10: XR = x + .0375
        h = r.uniform(.046, .068)
        z1 = .84 + r.normal(0, .04) + dict(long=.15, short=-.10, slip=.34).get(ev, 0)
        z0 = -1.10 + r.uniform(0, .07) + (.30 if ev == 'slip' else 0)
        end, ex = [(SAWN, 0), (AXED, .03), (ROTTEN, .04)][int(r.choice(3, p=(.45, .40, .15)))]
        if ev == 'snap': end, ex, z1 = SNAPPED, .20, .58
        yaw, roll = r.normal(0, .016) + (.05 if ev == 'slip' else 0), r.normal(0, .016) - .0075
        y = dip(c) - .055 + h / 2
        p = k.wood((c - yaw, y, z0), (c + yaw, y - (.03 if ev == 'slip' else 0), z1), (-np.sin(roll), np.cos(roll), 0), wd, h, N, 200 if end != SNAPPED else 380, (.36, 1, 1), cup=r.normal(.003, .005), wane=r.uniform(.010, .022), edge=r.uniform(.009, .016), e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .08),
                   lb1=r.normal(0, .10), twist=r.normal(0, .03), bowb=r.normal(-.004, .006), bowa=r.normal(0, .010), tone=r.uniform(.74, 1.10), warm=r.uniform(0, .5), soak1=r.uniform(.5, .9), soak1l=r.uniform(.08, .25), soak0=.9, soak0l=.5, rot=r.choice([0, .1, .3]), seed=930 + i, pitha=r.uniform(-.07, .07), pithb=r.uniform(-.13, .03))
        for _ in range(int(r.integers(1, 4))):
            p.split(90 + r.uniform(-70, 70), p.L - r.uniform(.15, .7), p.L + r.uniform(.1, .3), r.uniform(.005, .012), r.uniform(.03, .06), int(r.integers(1, 99)))
        if r.random() < .6: p.knot(r.uniform(.5, .92) * p.L, 90 + r.uniform(-50, 50), r.uniform(.012, .022))
        p.shine(90, p.L * .52, .45, r.uniform(.7, 1.0), wd * r.uniform(.4, .7))
        if ev not in ('slip', 'snap'):
            for a in (-.27, .27):
                t = .56 - z0 + r.normal(0, .012)
                p.nail(90, t, a * wd, .012, .004).stain(90, t, t + r.uniform(.10, .22), a * wd, .016, .8)
        if ev == 'bite': p.bite(160, p.L - .12, .16, .06, .06, 5)
    R = k.cords['吊']['R']
    on = lambda w, x_: (x_ - w.Ox) / w.Tx
    onz = lambda w, z_: (z_ - w.Oz) / w.Tz
    down = lambda w, t: w.at(t)

    def upper(b, z, turns, st, sd, long):
        """梁上绕几圈，多出来的一截耷拉着；返回（往下走的那一头开始的）一串点"""
        q = b.loop(onz(b, z), R, turns=turns, start=st, pitch=.052, n=26)
        e = dangle(q[-1], q[-1] - q[-2], long, n=8, stiff=.2, seed=sd, wob=.05)
        k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.13, scale=.85, seed=sd)
        return join(q, e)

    def lower(l, x_, turns, st, sd, long, sides=6):
        q = l.loop(on(l, x_), R, turns=turns, start=st, pitch=.051, n=26)
        e = dangle(q[-1], q[-1] - q[-2], long, n=8, stiff=.2, seed=sd, wob=.05)
        if long > .2: k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.12, scale=.85, seed=sd)
        return join(q, e)

    def straight(a, b, r_, much=.010):
        """吃着劲的绳子：直的，带一点弯"""
        n = 26
        u = np.linspace(0, 1, n)[:, None]
        w = r_.normal(0, 1, (6, 3)) * much
        w[0] = w[-1] = 0
        return a + (b - a) * u + np.stack([np.interp(u[:, 0], np.linspace(0, 1, 6), w[:, i]) for i in range(3)], 1)
    # 左前：两股绞在一起，当中别一根绞棍（斜着别，平着的话远看是个十字）
    ua, la = upper(ba, .56, 2.5, pi * .0, 41, .55), lower(lf, XL, 2.6, pi * .0, 42, .34)
    ub, lb2 = upper(ba, .56 - .16, 1.4, pi * 1.0, 43, .16), lower(lf, XL + .012, 1.3, pi * 1.0, 44, .10)
    T0, T1 = (ua[0] + ub[0]) / 2, (la[0] + lb2[0]) / 2
    n = 160
    u = np.linspace(0, 1, n)
    ax = T0 + (T1 - T0) * u[:, None]
    ang = 2 * pi * 4.5 * np.clip((u - .16) / .68, 0, 1)
    wide0, wide1 = np.linalg.norm(ua[0] - ub[0]) / 2, np.linalg.norm(la[0] - lb2[0]) / 2
    half = np.maximum(np.interp(u, [0, .16, .84, 1], [wide0, R * 1.02, R * 1.02, wide1]), R * 1.02)
    d0, d1 = unit((ua[0] - ub[0]) * [1, 0, 1]), unit((la[0] - lb2[0]) * [1, 0, 1])
    base = np.arctan2(d0[2], d0[0])
    turn_end = np.arctan2(d1[2], d1[0])
    full = 2 * pi * round((ang[-1] + base - turn_end) / (2 * pi)) + turn_end - base
    ang = ang / ang[-1] * full
    bulge = 1 + .85 * np.exp(-((u - .52) / .018) ** 2)
    for s_, up_, lo_ in ((1, ua, la), (-1, ub, lb2)):
        mid = ax + s_ * (half * bulge)[:, None] * np.stack([np.cos(base + ang), 0 * u, np.sin(base + ang)], 1)
        k.rope(join(up_[::-1], mid[1:-1], lo_), '吊', N, sides=6, tol=.0030)
    c = ax[int(.52 * (n - 1))]
    k.wood(c + [-.185, .135, .015], c + [.285, -.195, -.014], (0, 1, 0), .046, None, N, 170, (1, 1, 1), kind=ROUND, wane=.12, facet=.0015, sa=.86, e0=AXED, x0=.02, e1=AXED, x1=.03, bowb=.012, seed=951, tone=1.12, warm=.3)
    # 绞棍拿细绳拴在绞绳上，不让它转回来
    tie = coil(c + [.200, -.134, -.010], [.82, -.575, 0], .023 + .0140, 2.4, .029, start=.4, n=10)
    down_ = ax[int(.62 * (n - 1))] + [0, 0, 0]
    tw = coil(down_, [0, 1, 0], R * 2.05 + .0140, 2.3, -.030, start=.1, n=12)
    k.rope(join(tie, smooth(np.array([tie[-1], (tie[-1] + tw[0]) / 2 + [.02, -.02, .01], tw[0]]), .02), tw, dangle(tw[-1], tw[-1] - tw[-2], .20, n=6, stiff=.12, seed=45, wob=.07)), '扎', N, sides=4, tol=.005)
    # 右前：接过一回，两截绳子互相套着打的结
    ua, la = upper(bb, .55, 3.3, pi * .0, 46, .24), lower(lf, XR, 3.4, pi * .0, 47, .52)
    a, b = ua[0], la[0]
    m = a + (b - a) * .40
    w = np.linspace(0, 1, 13)
    # 上半截往下来，绕下半截三圈；下半截往上去，绕上半截三圈，两坨顶在一起
    e = unit(b - a)
    p_up = np.concatenate([straight(a, m - e * .10 + [R * .9, 0, 0], r)[:-1], coil(m + e * .075 + [-R * .4, 0, 0], e, R * 1.95, 2.7, .050, start=.2, n=12)])
    p_dn = np.concatenate([straight(b, m + e * .10 + [-R * .9, 0, 0], r)[:-1], coil(m - e * .075 + [R * .4, 0, 0], -e, R * 1.95, 2.7, .050, start=.7, n=12)])
    p_up, p_dn = smooth(p_up[::1], .02), smooth(p_dn[::1], .02)
    for p, h, sd in ((p_up, ua, 48), (p_dn, la, 49)):
        t = dangle(p[-1], unit(p[-1] - p[-2]) + [.5 if sd == 48 else -.5, -.2, .2], .16 if sd == 48 else .11, n=5, stiff=.2, seed=sd, wob=.05)
        k.rope(join(h[::-1], p[1:], t), '吊', N, sides=6, tol=.0045)
        k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.09, scale=.8, seed=sd)
    # 后头两根
    for b_, x_, sd, z_ in ((ba, XL + .03, 51, -.75), (bb, XR - .04, 53, -.74)):
        ua, la = upper(b_, z_, 2.4, pi, sd, .3), lower(lb, x_, 2.4, pi, sd + 1, .15)
        k.rope(join(ua[::-1], straight(ua[0], la[0], r)[1:-1], la), '吊', N, sides=5, tol=.006)
    # 断了的那根：上头剩一截，下头那半截还拴在前头的长木上，搭过板边往下垂
    q = bb.loop(onz(bb, .16), R, turns=2.3, start=pi * .3, pitch=.052, n=26)
    e = dangle(q[-1], q[-1] - q[-2], 1.35, n=16, stiff=.2, seed=55, wob=.05)
    k.rope(join(q, e), '吊', N, sides=6, tol=.0045)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=4, long=.22, scale=1.0, seed=56)
    q = lf.loop(on(lf, .28), R, turns=2.4, start=pi * 1.4, pitch=.051, n=26)
    e = dangle(q[-1], q[-1] - q[-2] + [.0, 0, .3], 1.05, n=13, stiff=.2, seed=57, wob=.06)
    k.rope(join(q, e), '吊', N, sides=6, tol=.0045)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=4, long=.20, scale=1.0, seed=58)
    hang_rig(k, N, 'hang', [[0, y, 0] for y in (TOP - .10, 3.3, 2.4, 1.5, .7, -.15)], flat=[(-1.8, .30), (TOP - .32, 6)], much=.07)      # 人踩着走的板：平常的风（1）里挪不到三厘米（sway/check.sh feet=-0.3,0.05 量），挂着的绳头另由着色器晃


# ---------------- 接石板路的尾巴 ----------------

def gallery_tail(k):
    """栈道的尾巴，2 米：左头接任何一段栈道，右头接石板路。三块长板顺着走，往右张开着搭上来，头压在一块大石板上，当中踩得往下弯；底下空着，看得见一根斜顶着的短撑。
    石板后头挨着一块矮矮的山石。原点在正中、走的面上"""
    r = np.random.default_rng(616)
    k.cord('扶', .0225, old=.85); k.cord('扎', .0140)
    N, FR = 'a', (.42, 1, 1)
    # 右头的石头：一大块当路面，底下两块垫着
    top = k.rock((.66, -.205, .02), (.82, .40, 1.86), (3, 0, 1), N, 900, edge=.05, seed=961, rot=1, wane=.60, facet=.020, soak=.3, moss=.3, tone=.82)
    top.house(90, .0, .27, .135).bite(90, .60, .36, .022, .26, 3)
    k.rock((.52, -.56, .42), (.74, .42, .78), (-14, 0, -5), N, 520, edge=.05, seed=962, wane=.7, facet=.020, soak=.45, moss=.35, tone=.74)
    k.rock((.70, -.54, -.50), (.66, .40, .80), (10, 0, 4), N, 260, edge=.05, seed=963, wane=.7, facet=.020, soak=.5, moss=.3, tone=.70)
    k.rock((.30, -.80, .10), (.40, .28, .44), (30, 0, -10), N, 240, edge=.04, seed=964, wane=.8, facet=.016, soak=.6, tone=.66)
    k.rock((.64, -.10, -1.14), (1.34, .56, .54), (9, 5, 6), N, 520, edge=.05, seed=965, wane=1.10, facet=.028, soak=.15, moss=.5, tone=.94)
    k.rock((-.02, -.06, -1.08), (.42, .24, .36), (-20, 0, 9), N, 200, edge=.04, seed=966, wane=1.0, facet=.018, soak=.3, moss=.4, tone=.82)
    # 左头的梁，底下一根短撑顶着石头
    b = k.wood((-.62, -.255, -1.95), (-.70, -.270, 1.02), (0, 1, 0), .245, None, N, 640, FR, kind=ROUND, wane=.10, facet=.002, sa=.92, e1=SAWN, lb1=.1, la1=-.08, soak1=.85, soak1l=.14, soak0=.9, soak0l=.7, seed=971, tone=.92)
    b.split(206, 1.9, 3.4, .015, .15, 1).split(256, 2.72, 3.2, .005, .035, 3).knot(2.45, 190, .025)
    socket(k, -.625, -.255, .135, .140, (.58, .54, .46), N, 972, 340, roll=5, tone=.60)
    s = k.wood((.30, -.78, .56), (-.62, -.375, .70), (0, 0, 1), .135, None, N, 380, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.92, e0=AXED, x0=.05, e1=AXED, x1=.05, bowa=.03, soak0=.8, soak0l=.3, seed=973, tone=1.0)
    s.split(80, .1, .8, .011, .05, 4).knot(.5, 110, .020)
    # 三块长板：一块宽的、一块短的、一块断过又压上一片的
    for i, (z0, z1, w, h, x0, x1, e, ex, y1) in enumerate([(-.70, -.80, .40, .060, -.985, .52, AXED, .04, -.012), (-.20, -.17, .47, .078, -.99, .60, ROTTEN, .05, .006), (.36, .50, .42, .066, -.985, .50, SNAPPED, .12, -.006)]):
        p = k.wood((x0, -h / 2 - .003, z0), (x1, y1 - h / 2, z1), (0, 1, 0), w, h, N, [240, 460, 620][i], (.5, 1, 1), kind=BOARD, wane=r.uniform(.016, .026), edge=r.uniform(.012, .018), cup=r.normal(-.004, .003), e0=SAWN, e1=e, x1=ex, la0=[0, .02, -.03][i], bowb=-.030 - .006 * i, bowa=r.normal(0, .012), twist=[.02, -.03, .04][i],
                   tone=[.86, 1.08, .96][i], warm=.3 * i, rot=[.2, .1, .3][i], soak0=.5, soak0l=.12, soak1=.7, soak1l=.2, seed=980 + i, pitha=[.05, -.03, .06][i], pithb=-.08)
        for _ in range(3):
            p.split(90 + r.uniform(-60, 60), p.L - r.uniform(.3, .9), p.L + .2, r.uniform(.007, .013), .06, int(r.integers(1, 99)))
        p.split(90 + r.uniform(-50, 50), -.2, r.uniform(.3, .8), .008, .05, int(r.integers(1, 99))).knot(r.uniform(.4, 1.1), 90 + r.uniform(-40, 40), .022)
        p.shine(90, .85, .6, [.4, 1.0, .7][i], w * .35)
        for a in (-.28, .27):
            t = (-.66 - x0) + r.normal(0, .012)
            p.nail(90, t, a * w, .013, .005).stain(90, t, t + r.uniform(.12, .26), a * w, .018, .8)
        if i == 2: p.bite(-18, .95, .15, .06, .06, 4)


SETS.update(zc_gallery_hang=gallery_hang, zc_gallery_tail=gallery_tail)


# ---------------- 废梯井 ----------------

def shaft_ladder(k):
    """废梯井里断了的梯子，正对镜头，底下接着平台、上头接着平台，一共 5.6 米。砍方的梯帮，横档是穿过梯帮的，不用绳子。从当中断开一米多：
    底下半截（_a）往左歪着，左边帮子高，右边帮子矮；上头半截（_b）只剩右边一个铁钩还挂着，歪着往下坠。后来的人在上半截拴了一根打着疙瘩的绳子，垂下来，人就拽着它过那个空档。
    两块原点是同一个：两脚当中的地面上。脚在 z = 0，头在 z = -0.35"""
    r = np.random.default_rng(621)
    k.cord('疙瘩', .0190, old=.8); k.cord('扎', .0130); k.cord('钩', .0135, kind=IRON, P=1.2, high=48, old=.6)
    lean = -.35 / 5.6

    def half(piece, P, up, y0L, y1L, y0R, y1R, tilt, off, sd, ends, rungs):
        """半架梯子：P = 绕着转的那一点，tilt = 歪几度"""
        c, s_ = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))

        def at(x, y, z=0.0):
            v = np.array([x - P[0], y - P[1]])
            return np.array([P[0] + c * v[0] - s_ * v[1] + off, P[1] + s_ * v[0] + c * v[1], lean * y + z])
        S = []
        for j, (x, ya, yb, (e0, x0, e1, x1), w, h) in enumerate(((-.31, y0L, y1L, ends[0], .118, .086), (.31, y0R, y1R, ends[1], .110, .090))):
            m = k.wood(at(x, ya), at(x * .97, yb), (0, 0, 1), w, h, piece, 640, (.8, 1, 1), kind=BOARD, edge=.012, wane=.020, facet=.004, e0=e0, x0=x0, e1=e1, x1=x1, bowa=r.normal(0, .02), bowb=r.normal(0, .012), twist=r.normal(0, .03), tone=[1.0, .90][j], warm=.2, soak0=.9 if up else .4, soak0l=.35,
                       soak1=.5, soak1l=.2, rot=.15, pitha=r.uniform(-.03, .03), pithb=r.uniform(-.08, -.03), seed=sd + j)
            L = m.L
            m.split(80, .1 * L, .6 * L, .010, .05, 3 + j).split(100, .5 * L, L + .2, .012, .06, 5 + j).split(-20 + 200 * j, .2 * L, .8 * L, .008, .04, 7 + j).knot(.33 * L, 85, .020).knot(.74 * L, 105, .016)
            S.append(m)
        for i, (y, dl, dr, d, ev) in enumerate(rungs):
            xa, xb = -.31 - .055 - dl, .31 + .055 + dr
            if ev == 'left': xb = -.02
            if ev == 'right': xa = .06
            p = k.wood(at(xa, y + r.normal(0, .008)), at(xb, y + r.normal(0, .008) + (-.05 if ev == 'left' else 0)), (0, 0, 1), d, d * .86, piece, 190 if not ev else 260, (1, 1, 1), kind=HEWN if i % 3 else ROUND, edge=.010, wane=.06, facet=.003, e0=SNAPPED if ev == 'right' else AXED, x0=.10 if ev == 'right' else .015,
                       e1=SNAPPED if ev == 'left' else AXED, x1=.12 if ev == 'left' else .015, bowb=r.normal(0, .004), bowa=-.008, tone=r.uniform(.9, 1.12), warm=.3, seed=sd + 10 + i)
            p.shine(-90 % 360, p.L * .5, .16, .9, .03).shine(0, p.L * .5, .16, .8, .03)      # 脚踩的、手抓的
            if not ev: p.groove(p.L * .5, .13, .006, 180)
            for m in S:                                                    # 穿过梯帮的眼，边上敲个木楔
                if (ev == 'left' and m is S[1]) or (ev == 'right' and m is S[0]): continue
                t = (y - (y0L if m is S[0] else y0R)) / c if not tilt else float(np.dot(at(m is S[1] and .31 or -.31, y) - np.array([m.Ox, m.Oy, m.Oz]), vec(m)))
                m.nail(90, t, 0, .010, .004).stain(90, t, t - .16, 0, .02, .7)
        return S, at
    A, aa = half('a', (0, 0), True, -.16, 2.52, -.12, 1.84, 3.2, 0, 1001, ((AXED, .05, SNAPPED, .26), (ROTTEN, .06, SNAPPED, .20)),
                 [(.36, .05, .06, .062, ''), (.75, .08, .04, .056, ''), (1.12, .04, .07, .066, ''), (1.50, .06, .05, .058, ''), (1.88, .05, .05, .062, 'left'), (2.22, .04, .05, .056, 'left')])
    B, bb = half('b', (.31, 5.35), False, 3.50, 5.72, 3.18, 5.66, -7.5, .0, 1031, ((SNAPPED, .22, SAWN, 0), (SNAPPED, .28, AXED, .04)),
                 [(3.42, .05, .06, .060, 'right'), (3.80, .07, .04, .062, ''), (4.18, .04, .08, .058, ''), (4.57, .06, .05, .066, ''), (4.96, .05, .06, .056, ''), (5.34, .07, .05, .062, '')])
    # 右上头的铁钩：钉在后头，弯过来搂着梯帮
    c = bb(.31, 5.44)
    k.rope(np.array([c + [-.02, .06, -.55], c + [-.01, .055, -.06], c + [.085, .05, -.055], c + [.090, .045, .070], c + [.0, .04, .078], c + [-.045, .06, .076]]), '钩', 'b', sides=6, tol=.004)
    c = bb(-.31, 5.55)
    k.rope(np.array([[c[0] - .16, 5.63, -.90], [c[0] - .15, 5.63, -.38], [c[0] - .05, 5.62, -.31], [c[0] + .02, 5.56, -.30]]), '钩', 'b', sides=6, tol=.004)      # 左边那个钩子空了
    # 打疙瘩的绳子：拴在上半截第二档上，绕着垂下来
    R = k.cords['疙瘩']['R']
    a, b = bb(-.10, 4.18), bb(.05, 4.18)
    w = coil((a + b) / 2, b - a, .031 + R, 2.4, .042, start=0, n=14)
    e = dangle(w[0], w[0] - w[1], .34, n=6, stiff=.15, seed=3, wob=.06)
    path, y = [], w[-1][1]
    p0 = w[-1] + [0, -.06, .03]
    ys = np.arange(0, 3.02, .02)
    z_ = np.interp(ys, [0, .5, 3], [0, .06, .13])
    line = np.stack([p0[0] + .030 * np.sin(ys * 1.7 + .6) - .012, p0[1] - ys, p0[2] + z_ + .018 * np.sin(ys * 2.3)], 1)
    knots = [.42, .80, 1.13, 1.52, 1.88, 2.22, 2.60]
    pts, last = [w], 0
    for i, s_ in enumerate(knots):                                          # 一个疙瘩：绳子自己绕自己两圈半，勒成一坨
        q = line[int(s_ / .02)]
        pts.append(line[(ys > last + .05) & (ys < s_ - .035)])
        pts.append(coil(q + [0, .004, 0], [.10 * (-1) ** i, -1, .05], R * 1.62, 2.35, R * 1.42, start=i * 1.3, n=9))
        last = s_
    pts.append(line[ys > last + .05])
    full = smooth(np.concatenate([np.asarray(x) for x in pts]), .012)
    k.rope(join(e[::-1], loose(full, 2.8)), '疙瘩', 'b', sides=6, tol=.0045)
    k.fray(full[-1], full[-1] - full[-3], '扎', 'b', n=4, long=.20, scale=.95, seed=5)
    k.fray(e[-1], e[-1] - e[-2], '扎', 'b', n=2, long=.09, scale=.75, seed=6)


def shaft_deck(k):
    """废梯井里的落脚台，井宽 4 米：两根大木头横着从左井壁插到右井壁，板只铺了左边一大半，右边空着一米半，梯子和提水的绳子从那儿过。
    板头齐空口那儿烂得长短不齐，有一块折下去挂着；前头那根木头上叫绳子勒出三道深槽。左边底下一根短撑顶在井壁上，空口边上靠里立着半截桩，过口子的人扶的。
    原点在井的正中、走的面上；两根大木头两头各多出 35 公分，插进井壁里"""
    r = np.random.default_rng(622)
    k.cord('提', .0245, old=.8); k.cord('扎', .0140)
    N = 'a'
    f = k.wood((-2.35, -.205, .56), (2.35, -.225, .52), (0, 1, 0), .270, None, N, 1000, (.7, 1, 1), kind=ROUND, wane=.09, facet=.0025, sa=.90, bowb=-.035, bowa=.02, e0=SAWN, e1=SAWN, soak0=.9, soak0l=.6, soak1=.9, soak1l=.6, seed=1101, tone=.96)
    f.split(265, .6, 3.0, .016, .11, 1).split(290, 2.4, 4.4, .012, .08, 2).split(80, 2.9, 4.3, .010, .07, 3).knot(1.5, 275, .030).knot(3.0, 262, .022)
    for t, w, d in ((3.10, .035, .050), (3.34, .038, .062), (3.60, .030, .036)): f.groove(t, w, d, 75, .06)      # 提水的绳子勒的
    b = k.wood((-2.35, -.190, -.66), (2.35, -.200, -.70), (0, 1, 0), .245, .250, N, 520, (.7, 1, 1), kind=HEWN, edge=.022, wane=.06, facet=.0045, bowb=-.03, soak0=.9, soak0l=.6, soak1=.9, soak1l=.6, seed=1102, tone=.88)
    b.split(275, .8, 3.2, .014, .09, 4).groove(3.25, .035, .045, 75, .05).groove(3.55, .035, .052, 75, .05)
    s = k.wood((-2.25, -1.36, .50), (-.92, -.36, .53), (0, 0, 1), .175, None, N, 560, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.86, e0=SAWN, e1=AXED, x1=.05, bowa=-.055, wava=.03, wavb=.02, soak0=.9, soak0l=.6, seed=1103, tone=1.0)
    s.split(80, .4, 1.5, .012, .06, 5).split(130, .2, .9, .008, .05, 6).knot(.85, 90, .024)
    o = f.at(1.44)
    q = girdle([(o, .130), (s.at(s.L - .07), .078)], [f.Tx, f.Ty, f.Tz], .0245, 2.6, start=(0, 1, .2), n=22)
    t = tail(k, q, [.3, -1, .2], .38, 7, '提', N, sides=6, tol=.004)
    k.fray(t, [0, -1, 0], '扎', N, n=3, long=.12, scale=.85, seed=8)
    # 板：左边铺满，靠空口的几块烂了
    DECK = [(.25, 0, ''), (.19, .020, 'short'), (.30, .018, 'long'), (.16, .030, ''), (.25, .022, 'bite'), (.28, .018, ''), (.19, .030, 'gone'), (.25, .018, 'long'), (.21, .024, 'rot'), (.18, .028, 'drop')]
    fix = (.52 + 1.985 - sum(w + g for w, g, _ in DECK)) / (len(DECK) - 1)      # 缝匀着添一点；是负的就说明板太宽，叠到一起了
    assert fix > 0, fix
    x = -1.985
    for i, (wd, gap, ev) in enumerate(DECK):
        x += gap + (fix if i else 0)
        c, x = x + wd / 2, x + wd
        if ev == 'gone': continue
        h = r.uniform(.048, .070)
        z1, z0 = .88 + r.normal(0, .05) + dict(long=.15, short=-.13).get(ev, 0), -1.05 + r.normal(0, .05)
        end, ex = [(SAWN, 0), (AXED, .03), (ROTTEN, .05)][int(r.choice(3, p=(.4, .35, .25)))]
        y = -.060 + h / 2
        kw = dict(e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .08), lb1=r.normal(0, .10), twist=r.normal(0, .035), bowb=r.normal(-.006, .006), bowa=r.normal(0, .010), tone=r.uniform(.72, 1.06), warm=r.uniform(0, .4), soak1=r.uniform(.5, .9), soak1l=r.uniform(.1, .3), soak0=.8, soak0l=.3, rot=r.choice([.1, .3, .45]),
                  seed=1110 + i, pitha=r.uniform(-.07, .07), pithb=r.uniform(-.13, .03))
        if ev == 'drop':                                                   # 在后头那根木头跟前折断了：后半截还钉着，前半截叫木筋吊着，直直地耷拉在空口边上。板面别朝着天：井里的光从头顶落，斜着接住了就是一条最白的
            k.wood((c, -.030, -1.02), (c + .008, -.036, -.49), (0, 1, 0), wd, h, N, 150, (.4, 1, 1), cup=.004, wane=.018, edge=.012, **dict(kw, e1=SNAPPED, x1=.10, seed=1129))
            kw.update(e0=SNAPPED, x0=.09, e1=SNAPPED, x1=.17, tone=.24, soak1=.9, soak1l=.7)
            p = k.wood((c + .012, -.052, -.545), (c + .085, -1.02, -.235), (.10, .30, .95), wd * .97, h, N, 420, (.7, 1, 1), cup=.006, wane=.018, edge=.012, **kw)
            p.split(84, .3, p.L + .4, .014, .06, 7).split(108, -.2, .5, .008, .05, 3).knot(.62, 80, .022).nail(90, .16, .02, .012, .010)
            continue
        yaw, roll = r.normal(0, .022), r.normal(0, .018)
        if ev == 'rot': kw.update(e1=ROTTEN, x1=.10); z1 = .74
        p = k.wood((c - yaw, y, z0), (c + yaw, y - .004, z1), (-np.sin(roll), np.cos(roll), 0), wd, h, N, 220, (.40, 1, 1), cup=r.normal(.003, .006), wane=r.uniform(.012, .024), edge=r.uniform(.009, .016), **kw)
        fit(r, p)
        if ev == 'bite': p.bite(20, p.L - .16, .20, .08, .07, 5)
        if ev == 'rot': p.bite(8, .95, .24, .09, .08, 3).split(84, .5, p.L + .3, .018, .08, 7)
        for a in (-.27, .27):
            t = .54 - z0 + r.normal(0, .012)
            p.nail(90, t, a * wd, .012, .004).stain(90, t, t + r.uniform(.10, .22), a * wd, .016, .8)
    # 空口边上、靠里立着半截桩：过口子的人扶着它，手摸亮了，右边叫提水的桶蹭细了一截；上头早断了
    g = k.wood((.80, -.40, -.50), (.92, .98, -.56), (0, 0, 1), .150, .140, N, 520, (.9, 1, 1), kind=HEWN, edge=.016, wane=.07, facet=.004, sa=.92, e0=SAWN, e1=SNAPPED, x1=.20, bowa=-.015, wava=.012, seed=1104, tone=1.0, rot=.1, soak0=.6, soak0l=.3)
    g.split(80, .3, 1.2, .012, .07, 1).split(110, .8, 1.6, .011, .06, 2).knot(.62, 80, .022)
    g.bite(180, .95, .30, .026, .10, 4).shine(180, .95, .30, .9, .07).shine(90, 1.15, .20, .9, .05)
    q = girdle([(b.at((.81 - b.Ox) / b.Tx), .128), (g.at((-.19 - g.Oy) / g.Ty), .082)], [g.Tx, g.Ty, g.Tz], .0245, 2.4, start=(1, 0, .3), n=22)
    tail(k, q, [.4, -.6, .5], .34, 12, '提', N, sides=6, tol=.0045)
    # 前梁上还缠着提水的旧绳，断头垂在空口里
    q = f.loop(3.34, .0245, turns=1.7, start=pi * .3, pitch=.052, n=28)
    e = dangle(q[-1], q[-1] - q[-2], 1.35, n=16, stiff=.2, seed=9, wob=.05)
    k.rope(join(q, e), '提', N, sides=6, tol=.004)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=4, long=.22, scale=1.0, seed=10)


def shaft_tub(k):
    """废梯井里卡在半空的提水桶，能当落脚的地方：一人合抱不过来的大木桶，铁条箍了三道，铁提梁左边那只耳朵断了，整只桶往左歪，左下头卡在一根从井壁戳出来的断木头上。
    桶口上横着搭了三块板，人踩着过。桶板干得裂了缝，前头掉了两块，看得见里头。绳子从提梁顶上直直往上，6 米。
    原点在井的正中、板面当中；断木头往左插进井壁（x = -2.35）"""
    r = np.random.default_rng(623)
    k.cord('提', .0260, old=.75); k.cord('箍', .0135, kind=IRON, P=1.2, high=48, old=.7); k.cord('梁', .0190, kind=IRON, P=1.2, high=64, old=.6); k.cord('扎', .0140)
    N = 'a'
    C, tilt = np.array([.0, -.075, -.26]), np.radians(-6.0)                  # 桶口正中；左边低
    ax = unit([np.sin(tilt), np.cos(tilt), .03])
    X = unit(np.cross(ax, [0, 0, 1.])); Z = np.cross(X, ax)
    ax, X, Z = unit(ax), unit(X), unit(Z)
    Rt, Rb, H, n = .69, .58, 1.16, 19
    at = lambda a, y, rr: C + ax * y + (X * np.cos(a) + Z * np.sin(a)) * rr
    rad = lambda y: Rb + (Rt - Rb) * (y + H) / H
    a = 0.0
    W = np.clip(r.normal(1, .16, n), .72, 1.35); W = W / W.sum() * 2 * pi
    for i in range(n):
        m, a = a + W[i] / 2, a + W[i]
        front = np.sin(m) > .55                                            # 朝镜头的
        y0, y1, e1, x1 = -H - r.uniform(0, .02), r.uniform(-.035, .0), [SAWN, AXED, ROTTEN][int(r.integers(3))], .03
        gone = i in (4, 6)
        if gone:
            if i == 4: y0, y1, e1, x1 = -H - .01, -.62, SNAPPED, .16
            else: continue
        w = W[i] * Rb - .010
        o, u = at(m, y0, rad(y0)), at(m, y1, rad(y1))
        p = k.wood(o, u, X * np.cos(m) + Z * np.sin(m), w, r.uniform(.032, .042), N, 260 if front else 130, (.8, 1, 1), kind=BOARD, wane=.006, edge=.007, facet=.0015, cup=-W[i] * w / 8 * 1.0, sa=Rt / Rb, e0=SAWN, e1=e1, x1=x1 if e1 != SAWN else 0, tone=r.uniform(.72, 1.0), soak=.25, soak0=.9, soak0l=.35,
                   rot=r.choice([0, .15, .3]), seed=1200 + i, pithb=-.09, pitha=r.uniform(-.05, .05))
        p.split(90 + r.uniform(-40, 40), p.L * r.uniform(.3, .6), p.L + .2, .006, .03, i + 1)
        if r.random() < .5: p.knot(r.uniform(.2, .8) * p.L, 90 + r.uniform(-30, 30), .016)
    # 桶底：四块板
    for j, z in enumerate((-.42, -.145, .135, .41)):
        half = np.sqrt(max((Rb - .03) ** 2 - z * z, .01))
        k.wood(C + ax * (-H + .07) + Z * z - X * half, C + ax * (-H + .07) + Z * z + X * half, ax, .268, .035, N, 90, (.5, .5, .5), kind=BOARD, wane=.004, edge=.006, tone=.6, soak=.6, seed=1230 + j)
    # 三道铁箍：最底下那道滑下来了，歪着
    for y, dz, sd in ((-.17, .0, 1), (-.60, .010, 2), (-1.02, .055, 3)):
        g = np.linspace(0, 2 * pi, 49) + .4 * sd
        k.rope(np.array([at(t, y + dz * np.cos(t - 1.0), rad(y + dz * np.cos(t - 1.0)) + .026) for t in g]), '箍', N, sides=4, tol=.002, cap=(False, False))
    # 提梁：右边还套在耳朵上，左边耳朵断了，梁脚滑出来戳在桶外头
    ear = at(.0, -.10, rad(-.1) + .045)
    k.rope(smooth(np.array([ear + X * -.03 - ax * .10, ear + X * .035 - ax * .07, ear + X * .05 + ax * .0, ear + X * .02 + ax * .055, ear - X * .03 + ax * .06]), .012), '箍', N, sides=6, tol=.0008)
    top = C + np.array([.10, .98, .0])
    arc = np.array([ear + X * .065 - ax * .02, ear + X * .02 + ax * .02, ear + X * -.01 + ax * .14, ear + X * -.10 + ax * .52, top + [.20, -.13, 0], top + [.05, -.012, 0], top + [0, 0, 0], top + [-.05, -.012, 0], top + [-.24, -.13, .01], C - X * .62 + ax * .52 + Z * .03, C - X * .755 + ax * .10 + Z * .06, C - X * .775 - ax * .16 + Z * .07,
                    C - X * .72 - ax * .22 + Z * .075])
    k.rope(smooth(arc, .03), '梁', N, sides=8, tol=.0008)
    # 绳子拴在提梁顶上
    R = k.cords['提']['R']
    w = coil(top + [.0, 0, 0], [1, 0, 0], .019 + R, 2.5, .056, start=0, n=16)
    up = np.array([w[-1] + [-.01, .06, 0], [top[0] + .01, top[1] + .30, top[2]], [top[0], 6.0, top[2]]])
    st = np.stack([np.interp(np.linspace(0, 1, 40), [0, .06, 1], up[:, i]) for i in range(3)], 1)
    st[2:-1] += r.normal(0, .004, (37, 3)) * [1, 0, 1]
    e = dangle(w[0], w[0] - w[1] + [.1, 0, .1], .46, n=8, stiff=.18, seed=5, wob=.05)
    k.rope(join(e[::-1], w, smooth(st, .06)), '提', N, sides=6, tol=.004)
    k.fray(e[-1], e[-1] - e[-2], '扎', N, n=3, long=.14, scale=.9, seed=6)
    q = coil(st[3], [0, 1, 0], R * 1.0 + .0140 + .001, 4.6, .030, start=.4, n=10)                # 绳头折回来，拿细绳扎死
    k.rope(join(q, dangle(q[-1], q[-1] - q[-2], .16, n=5, stiff=.12, seed=7, wob=.07)), '扎', N, sides=4, tol=.005)
    # 桶口上搭的板
    for i, (z, x0, x1, w_, h, dy, end, ex) in enumerate([(-.50, -.80, .84, .27, .050, .0, SAWN, 0), (-.19, -.92, .78, .31, .062, .004, AXED, .03), (.135, -.78, .96, .29, .055, -.002, SNAPPED, .14)]):
        a_, b_ = C + X * x0 + ax * (h / 2 + .008 + dy) + Z * (z - C[2] + .0), C + X * x1 + ax * (h / 2 + .008 + dy) + Z * (z - C[2] + r.normal(0, .02))
        p = k.wood(a_, b_, ax, w_, h, N, [240, 320, 460][i], (.6, 1, 1), kind=BOARD, wane=r.uniform(.014, .022), edge=r.uniform(.010, .016), cup=r.normal(.003, .003), e0=[SAWN, ROTTEN, AXED][i], x0=.03, e1=end, x1=ex, bowb=-.010, tone=[.86, 1.06, .96][i], warm=.3, soak0=.4, soak0l=.12, soak1=.5, soak1l=.15, seed=1240 + i, pithb=-.08)
        fit(r, p)
    # 井壁上戳出来的断木头，桶的左下头卡在上面
    lo = at(pi, -H, Rb)
    s = k.wood((-2.35, lo[1] - .22, -.24), (lo[0] + .20, lo[1] - .105, -.22), (0, 1, 0), .225, .230, N, 620, (.8, 1, 1), kind=HEWN, edge=.020, wane=.06, facet=.0045, e0=SAWN, e1=SNAPPED, x1=.22, soak0=.9, soak0l=.7, soak=.2, seed=1250, tone=.92)
    s.split(270, .5, 1.7, .014, .09, 3).split(80, .9, 2.0, .012, .08, 4).split(300, .3, 1.2, .009, .06, 5).knot(.9, 280, .024)
    print('    桶左下角', lo.round(2))


SETS.update(zc_shaft_ladder=shaft_ladder, zc_shaft_deck=shaft_deck, zc_shaft_tub=shaft_tub)


# ---------------- 会塌的一段（设定还没定，先只有形） ----------------

def gallery_frail(k):
    """会塌的脆栈道，4 米。设定还没定，先只起形：轻的人走过去没事，重的人踩上去才塌。
    远看就认得出它脆：两头还是粗梁，当中三米只有两根胳膊细的杆子托着，往下坠了十来公分，杆子裂过、拿几根棍子绑着夹住；上头铺的是劈出来的薄片，有宽有窄、翘的断的，底下透光，挂着烂绳头和树皮。
    _a 两头，一直在。_b 当中好的。_c 当中塌了以后剩下的：左边半截杆子连着几片薄板挂下去，右边只剩一小截，一根细绳还连着两头，当中吊着一片。
    _d、_e、_f、_g 塌的时候往下掉的几块，摆在没塌以前的地方，换上 _c 的那一下从这儿往下掉。原点都是同一个：左右正中、走的面上"""
    r = np.random.default_rng(631)
    k.cord('捆', .0205, old=.8); k.cord('细', .0110, old=.9); k.cord('扎', .0120, old=.85)
    FR = (.42, 1, 1)
    X0, X1, ZF, ZB = -1.60, 1.58, .50, -.64                                 # 杆子搁在哪两根梁上，前后两根杆子在哪
    dip = lambda x: -.135 * np.clip(1 - (np.asarray(x, float) - .02) ** 2 / 1.62 ** 2, 0, 1) ** .8
    # ---- 两头 ----
    b1 = k.wood((X0 - .03, -.212, -1.95), (X0 - .08, -.224, .84), (0, 1, 0), .232, None, 'a', 640, FR, kind=ROUND, wane=.11, facet=.002, sa=.9, e1=ROTTEN, x1=.10, rot=.4, soak1=.9, soak1l=.2, soak0=.9, soak0l=.7, seed=1301, tone=.88)
    b2 = k.wood((X1 + .02, -.206, -1.95), (X1 + .09, -.215, .70), (0, 1, 0), .215, .225, 'a', 640, FR, kind=HEWN, edge=.022, wane=.07, facet=.0045, e1=SNAPPED, x1=.16, rot=.3, soak1=.9, soak1l=.2, soak0=.9, soak0l=.7, seed=1302, tone=.92)
    b1.split(205, 1.9, 3.1, .016, .10, 1).split(330, 2.1, 3.0, .010, .07, 2).knot(2.3, 180, .024); b2.split(250, 1.7, 2.9, .016, .10, 3).split(20, 2.0, 2.8, .009, .06, 4)
    for b, sd in ((b1, 1311), (b2, 1312)):
        c = b.at(.62)
        socket(k, c[0], c[1], .125, .130, (.56, .54, .46), 'a', sd, 300, roll=r.uniform(-7, 7), tone=.60)
    # 两头梁上各剩几块厚一点的老板
    for x, w, z0, z1, e, ex, pc in ((-1.86, .24, -1.12, .82, AXED, .03, 0), (-1.60, .22, -1.05, .74, ROTTEN, .06, 0), (1.64, .25, -1.10, .66, SNAPPED, .14, 0), (1.885, .20, -1.06, .84, SAWN, 0, 0)):
        h = r.uniform(.036, .048)
        p = k.wood((x - r.normal(0, .02), -h / 2 - .004, z0), (x + r.normal(0, .02), -h / 2 - .008, z1), (r.normal(0, .02), 1, 0), w, h, 'a', 200 if e != SNAPPED else 340, (.4, 1, 1), kind=BOARD, wane=.02, edge=.013, cup=r.normal(.002, .004), e0=SAWN, e1=e, x1=ex, rot=.35, tone=r.uniform(.74, .96), soak1=.9, soak1l=.25, seed=int(1320 + x * 10))
        fit(r, p)

    # ---- 杆子 ----
    def pole(xa, xb, z, d, pc, sd, y=None, **kw):
        y = y or (lambda x: float(dip(x)) - .020 - d / 2)
        q = dict(e0=SAWN, e1=SAWN, wane=.13, facet=.002, wava=.012, wavb=.014, rot=.35, tone=.98, seed=sd); q.update(kw)
        return k.wood((xa, y(xa), z), (xb, y(xb), z + .02), (0, 1, 0), d, None, pc, 420, (.7, 1, 1), kind=ROUND, **q)
    DF, DB = .078, .070
    f = pole(-1.99, 1.97, ZF, DF, 'b', 1331, bowb=-.135, sa=.86); g = pole(-1.97, 1.99, ZB, DB, 'b', 1332, bowb=-.135, sa=1.1)
    f.split(90, 1.5, 2.6, .010, .03, 1).split(250, 1.7, 2.5, .012, .035, 2).knot(1.1, 260, .016).knot(3.0, 280, .014)
    g.split(250, 1.2, 2.4, .010, .03, 3).knot(2.6, 270, .014)
    # 裂过的那一处：两根短棍夹着，绑了三道
    tie = k.cords['扎']['R']
    for w, tc, z, ds, sd in ((f, 2.18, ZF, ((-.052, .046), (.050, .040)), 1341), (g, 1.62, ZB, ((.048, .042),), 1345)):
        c0, c1 = w.at(tc - .40), w.at(tc + .44)
        for i, (dz, d) in enumerate(ds):
            k.wood(c0 + [-.06 * i, -.030 - .012 * i, dz], c1 + [.05 * i, -.026, dz * 1.05], (0, 1, 0), d, None, 'b', 150, (.8, 1, 1), kind=ROUND, wane=.14, facet=.002, sa=.8, e0=[AXED, SNAPPED][i], x0=.04, e1=[SNAPPED, AXED][i], x1=.05, seed=sd + i, tone=1.08)
        for j, t in enumerate((tc - .30, tc + .02, tc + .33)):
            c = w.at(t)
            q = girdle([(c, w.ha), *[(c + [0, -.028, dz], d / 2) for dz, d in ds]], [1, 0, .02], tie, 2.4 + .5 * (j == 1), start=(0, 1, .3), n=16)
            tail(k, q, [.2, -.5, .5 * np.sign(z)], .10 + .16 * (j == 1), sd + 20 + j, '扎', 'b', sides=4, tol=.006)

    # ---- 薄片：好的时候 ----
    def slat(x, w, z0, z1, pc, sd, h=None, y=0.0, yaw=0.0, roll=0.0, tip=0.0, e1=AXED, x1=.03, faces=110, up=None, a=None, b=None, **kw):
        h = h or r.uniform(.015, .023)
        a = np.array([x - yaw, float(dip(x)) + y - .020 + h / 2, z0]) if a is None else np.asarray(a, float)
        b = np.array([x + yaw, float(dip(x)) + y - .020 + h / 2 + tip, z1]) if b is None else np.asarray(b, float)
        up = (-np.sin(roll + float(dip(x + .05) - dip(x - .05)) / .1), 1, 0) if up is None else up
        p = k.wood(a, b, up, w, h, pc, faces if e1 != SNAPPED else int(faces * 1.7), (.45, 1, 1), kind=BOARD, **dict(dict(wane=.012, edge=.006, facet=.0025, cup=r.normal(.004, .006), bowb=r.normal(0, .012), twist=r.normal(0, .08), rot=r.choice([.2, .4, .5]), e0=AXED, x0=.03, e1=e1, x1=x1, la1=r.normal(0, .2), tone=r.uniform(.72, 1.12), soak1=r.uniform(.4, .9), soak1l=.15, seed=sd), **kw))
        if r.random() < .6: p.split(90 + r.uniform(-50, 50), p.L - r.uniform(.2, .8), p.L + .2, .007, .03, sd % 90 + 1)
        if r.random() < .3: p.bite(r.choice([12, 168]), r.uniform(.4, .9) * p.L, r.uniform(.05, .12), .03, .03, sd % 90 + 2)
        return p
    x, i, row = X0 + .135, 0, []
    while x < X1 - .20:
        w = float(r.choice([.075, .095, .115, .135, .160], p=(.18, .24, .26, .20, .12)))
        x += w / 2
        ev = {3: 'gone', 6: 'snap', 9: 'curl', 11: 'gone', 12: 'gone', 14: 'skew', 17: 'half', 20: 'snap'}.get(i, '')
        if ev != 'gone': row.append((x, w, ev, i))
        x += w / 2 + r.uniform(.012, .045); i += 1
    for x, w, ev, i in row:
        z0, z1 = -1.00 + r.normal(0, .07), .78 + r.normal(0, .09)
        kw = dict(yaw=r.normal(0, .025), roll=r.normal(0, .03))
        if ev == 'snap': kw.update(e1=SNAPPED, x1=.14); z1 = .60
        if ev == 'half': kw.update(e1=SNAPPED, x1=.16); z1 = -.10
        if ev == 'curl': kw.update(tip=.10, bowb=-.05)
        if ev == 'skew': kw.update(yaw=.10, tip=.02); z1 += .10
        slat(x, w, z0, z1, 'b', 1350 + i, **kw)
    # 一根细绳沿着前头那根杆子一上一下把薄片编住，断了两处；底下挂着绳头、树皮条
    R = k.cords['细']['R']
    for z, keep in ((ZF, ((0, 7), (8, 14), (15, 99))), (ZB, ((0, 99),))):
        for a_, b_ in keep:
            pts = []
            for x, w, ev, i in row:
                if not a_ <= i <= b_ or (ev == 'half' and z > 0): continue
                y = float(dip(x)) - .020 + .024 + R
                pts += [[x - w / 2 - .014, y - .07, z - .05], [x - w * .3, y, z - .012], [x + w * .3, y, z + .012], [x + w / 2 + .012, y - .07, z + .05]]
            if len(pts) < 8: continue
            q = smooth(np.array(pts), .02)
            t = dangle(q[-1], [.2, -1, .2], r.uniform(.16, .5), n=8, stiff=.1, seed=int(70 + a_ + 9 * (z < 0)), wob=.08)
            k.rope(join(q, t), '细', 'b', sides=4 if z > 0 else 3, tol=.007 if z > 0 else .012)
    for x, l, sd in ((-1.02, .34, 81), (.58, .52, 83), (1.16, .20, 84)):
        c = np.array([x, float(dip(x)) - .10, ZF + .02])
        k.wood(c, c + [r.normal(0, .05), -l, .03], (0, 0, 1), .035, .007, 'b', 60, (.8, 1, 1), kind=BOARD, wane=.004, edge=.002, twist=.6, bowb=.03, e0=ROTTEN, e1=ROTTEN, x1=.03, seed=sd, tone=.7)

    # ---- 塌了以后 ----
    def hung(P, Q, z0, z1, d0, sd, **kw):                                    # 一截挂下去的杆子
        return k.wood((*P, z0), (*Q, z1), (0, 0, 1), d0, None, 'c', 300, (.8, 1, 1), kind=ROUND, **dict(dict(wane=.13, facet=.002, e0=SNAPPED, x0=.09, e1=SNAPPED, x1=.13, wava=.014, bowa=.02, rot=.35, tone=.98, seed=sd), **kw))
    y0 = lambda x: float(dip(x)) - .02 - .039
    # 梁上还搁着的杆子头
    pole(-1.99, -1.47, ZF, DF, 'c', 1401, e1=SNAPPED, x1=.12); pole(-1.97, -1.42, ZB, DB, 'c', 1402, e1=SNAPPED, x1=.10); pole(1.42, 1.97, ZF, DF, 'c', 1403, e0=SNAPPED, x0=.14); pole(1.49, 1.99, ZB, DB, 'c', 1404, e0=SNAPPED, x0=.06)
    a = hung((-1.50, y0(-1.5) - .03), (-.83, -1.66), ZF + .01, .62, DF, 1411); b = hung((-1.45, y0(-1.45) - .03), (-1.02, -1.34), ZB, -.52, DB, 1412)
    c = hung((1.47, y0(1.47) - .03), (1.24, -1.08), ZF, .40, DF, 1413, sa=.9)
    # 还连着的薄片：上头几片两边都拴着，下头的只剩一边，耷拉着
    def on(s, *ps, sd=0, w=.12, over=(.18, .20), one=0, droop=0, e1=AXED, x1=.03):
        P, Q = ps
        d = unit(Q - P)
        if one: Q = P + unit(d + [.10 * one, -droop, 0]) * .95
        d = unit(Q - P)
        slat(0, w, 0, 0, 'c', 1420 + s, a=P - d * over[0], b=Q + d * over[1], up=(r.uniform(.2, .7) * (-1) ** s, .2, 1.0) if one else np.cross(d, unit(vec(a))), e1=e1, x1=x1)
    for s, (ta, tb, w, ev) in enumerate(((.14, .12, .13, ''), (.33, .27, .10, ''), (.60, .52, .15, 'snap'), (.80, .72, .09, ''), (1.12, 0, .12, 'one'), (1.42, 0, .10, 'one2'))):
        P = b.at(min(tb or .9, b.L)) + [.045, .01, 0]; Q = a.at(ta) + [.045, .01, 0]
        if ev == 'one': on(s, Q, Q + [.1, -.8, .1], w=w, over=(.16, .0), one=1, droop=1.6)
        elif ev == 'one2': on(s, Q, Q + [.0, -.8, -.3], w=w, over=(.10, -.25), one=-1, droop=2.2, e1=SNAPPED, x1=.12)
        else: on(s, P, Q, w=w, e1=SNAPPED if ev == 'snap' else AXED, x1=.12 if ev == 'snap' else .03)
    for s, (t, w, dr, sg) in enumerate(((.16, .13, .5, -1), (.42, .10, 1.2, -1), (.72, .15, 2.4, 1), (.98, .09, 3.0, -1))):
        Q = c.at(t) + [-.045, .0, 0]
        on(10 + s, Q, Q + [0, -.6, -.6], w=w, over=(.20, -.10), one=sg, droop=dr)
    # 一根细绳还连着两头，当中吊着一片
    L_, R_ = np.array([-1.47, y0(-1.5) + .05, ZF + .06]), np.array([1.45, y0(1.45) + .05, ZF + .05])
    m = np.array([.18, -1.02, ZF + .02])
    q = join(sag(L_, m, .22, 26), sag(m, R_, .20, 24))
    k.rope(np.asarray(q), '细', 'c', sides=4, tol=.006)
    slat(0, .13, 0, 0, 'c', 1440, a=m + [-.10, .13, -.06], b=m + [.17, -.66, .12], up=(.45, .15, 1), h=.020, e1=SNAPPED, x1=.10)
    # ---- 往下掉的几块 ----
    p = pole(-.95, .10, ZF, DF, 'd', 1451, e0=SNAPPED, x0=.12, e1=SNAPPED, x1=.14)
    for j, (x, w) in enumerate(((-.78, .11), (-.52, .14), (-.30, .09), (-.08, .12))): slat(x, w, [-.2, -1.0, .1, -.9][j], .80, 'd', 1455 + j, yaw=r.normal(0, .06), e1=SNAPPED if j == 1 else AXED, x1=.12 if j == 1 else .03)
    p = pole(-.30, 1.02, ZB, DB, 'e', 1461, e0=SNAPPED, x0=.10, e1=SNAPPED, x1=.12)
    for j, (x, w) in enumerate(((.42, .13), (.66, .10))): slat(x, w, -1.0, [.1, .74][j], 'e', 1465 + j, yaw=r.normal(0, .06), e1=SNAPPED if j == 0 else AXED, x1=.14 if j == 0 else .03)
    slat(.90, .15, -.98, .76, 'f', 1471, yaw=.05); slat(1.14, .10, -1.0, .70, 'g', 1472, yaw=-.04, e1=SNAPPED, x1=.12)


SETS.update(zc_gallery_frail=gallery_frail)
