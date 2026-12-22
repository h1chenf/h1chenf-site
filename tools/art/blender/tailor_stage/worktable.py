"""近景左前角：裁缝自己的裁衣台，立在台口前的乐池里，只露出台面和台上的东西。
台上一盏小油灯、几只线轴、没裁完的裙片（剪到一半，剪子扎在台面上）、针插、软尺，剪断的线头搭在台边。
在画面里是压暗的前景，不挡打斗。她身高 2.62 米，台子也跟着高：1.6 米。
用法：worktable.py（先让布垂下来，存 npz，约十秒）。单位米。"""
import math, numpy as np
import kit as k
from kit import M, A, ss, noise1, rng, unit, box, lathe, tube, curve, plate, rim, flame, resample, circle
X0, X1, Y0, Y1, ZT, ZF = -7.20, -4.42, -4.64, -3.72, -.20, -1.80      # 台面四边、台面高、乐池地面
ALONG_X = lambda V: np.asarray(V, float)[:, [2, 1, 0]] * [1, 1, -1]     # 把立着的件放倒，轴朝 X


# ---------- 台子 ----------
def bench():
    """厚台面三块拼板，两头横档；台面前沿嵌一把铜尺；围板上刻一排焰；车出来的腿，底下一圈横撑。"""
    w, tr = M(), M(); g = rng(4); e = .10; ys = np.linspace(Y0, Y1, 4)
    for a, b in zip(ys[:-1], ys[1:]): d = g.uniform(-.0015, .0015); w.put(box((X0 + e + .002, a + .0015, ZT - .075 + d), (X1 - e - .002, b - .0015, ZT + d), .008, 2), c=1 + g.uniform(-.10, .08))
    for a, b in ((X0, X0 + e), (X1 - e, X1)): w.put(box((a, Y0 - .012, ZT - .082), (b, Y1 + .012, ZT + .002), .012, 2), c=.9); [tr.put(lathe([(.010, -.002), (.010, .003), (.006, .005)], 8), k.move(((a + b) / 2, y, ZT + .002))) for y in np.linspace(Y0 + .1, Y1 - .1, 4)]
    tr.put(box((X0 + e + .03, Y0 - .004, ZT - .034), (X1 - e - .03, Y0 + .02, ZT - .006), .003))                                                     # 铜尺和刻度
    n = int((X1 - X0 - 2 * e - .08) / .05)
    for i in range(n + 1): x = X0 + e + .04 + i * .05; h = .022 if i % 10 == 0 else .016 if i % 5 == 0 else .010; w.put(box((x - .0012, Y0 - .0056, ZT - .008 - h), (x + .0012, Y0 - .003, ZT - .008)), c=.35)
    for y, s in ((Y0 + .07, 1), (Y1 - .07, -1)): w.put(box((X0 + .18, y - .014, ZT - .26), (X1 - .18, y + .014, ZT - .075), .006))
    for x in (X0 + .17, X1 - .17): w.put(box((x - .014, Y0 + .08, ZT - .26), (x + .014, Y1 - .08, ZT - .075), .006))
    xs = np.linspace(X0 + .46, X1 - .46, 9)
    for i, x in enumerate(xs):
        if abs(i - 4) <= 1: continue
        f = flame(.085, .13, 12, (x, ZT - .235)); tr.put(rim(resample(f, .015), .0045, Y0 + .053, 6)); w.put(M().put(plate(flame(.045, .075, 10, (x, ZT - .215)), (), .012), k.move((0, Y0 + .052, 0))))
    m = (X0 + X1) / 2; w.put(box((m - .40, Y0 + .036, ZT - .238), (m + .40, Y0 + .06, ZT - .092), .010)); w.put(rim(A([m - .37, ZT - .220], [m + .37, ZT - .220], [m + .37, ZT - .110], [m - .37, ZT - .110]), .005, Y0 + .034, 6))                 # 抽屉
    for q in (-.2, .2): tr.put(M().put(lathe([(.006, 0), (.006, .012), (.017, .020), (.019, .030), (.012, .040), (0, .043)], 12), k.frame((m + q, Y0 + .036, ZT - .165), (1, 0, 0), (0, 0, 1), (0, -1, 0))))
    leg = [(.052, 0), (.060, .02), (.060, .05), (.040, .075), (.034, .10), (.052, .13), (.056, .16), (.038, .20), (.030, .25), (.036, .42), (.046, .62), (.050, .74), (.040, .82), (.034, .85), (.056, .89), (.056, .92), (.040, .95), (.046, .98)]
    zl = ZT - .26; H = zl - ZF
    for x in (X0 + .16, X1 - .16):
        for y in (Y0 + .10, Y1 - .10):
            w.put(box((x - .055, y - .055, ZT - .28), (x + .055, y + .055, ZT - .078), .008)); w.put(box((x - .055, y - .055, ZF + .20), (x + .055, y + .055, ZF + .34), .008)); w.put(lathe([(.02, 0), (.05, .02), (.055, .06), (.040, .10), (.034, .14), (.046, .18), (.046, .20)], 16), k.move((x, y, ZF)))
            w.put(lathe([(r, z * (H - .34)) for r, z in leg], 18), k.move((x, y, ZF + .34)))
        w.put(box((x - .024, Y0 + .10, ZF + .235), (x + .024, Y1 - .10, ZF + .305), .010))
    w.put(box((X0 + .16, (Y0 + Y1) / 2 - .03, ZF + .24), (X1 - .16, (Y0 + Y1) / 2 + .03, ZF + .30), .010)); return w, tr


# ---------- 台上的东西 ----------
def spool(h, r, seed=0, full=.86):
    """一只线轴：两头木盘，中间一圈圈绕着线。原点在底。"""
    g = rng(seed); d, t = M(), M(); d.put(lathe([(.007, 0), (r * 1.0, 0), (r * 1.06, .004), (r * 1.06, h * .075), (r * .95, h * .10), (r * .46, h * .15), (r * .46, h * .85), (r * .95, h * .90), (r * 1.06, h * .925), (r * 1.06, h - .004), (r * 1.0, h), (.007, h)], 22)); n = 15; z = np.linspace(h * .13, h * .87, n * 2 + 1); q = np.linspace(-1, 1, n * 2 + 1)
    R = r * full * (1 - .10 * q ** 4 + .04 * noise1(q * 2, seed)) - .0016 * (np.arange(n * 2 + 1) % 2); t.put(lathe([(r * .4, z[0]), *zip(R, z), (r * .4, z[-1])], 22)); return d, t


def lamp():
    """小油灯：矮座、扁油壶、灯头、玻璃罩、一点火。原点在底。返回 (铜, 玻璃, 灯芯, 火)。"""
    b, gl, wk, fi = M(), M(), M(), M(); b.put(lathe([(.012, 0), (.082, 0), (.086, .006), (.080, .014), (.050, .024), (.030, .036), (.024, .052), (.030, .060), (.062, .074), (.080, .098), (.078, .122), (.056, .142), (.034, .150), (.034, .160), (.044, .164), (.044, .176), (.030, .182), (.030, .192), (.040, .196), (.040, .204), (.020, .206)], 28))
    for i in range(8): a = 2 * math.pi * i / 8; b.put(tube([(.040 * math.cos(a), .040 * math.sin(a), .200), (.043 * math.cos(a), .043 * math.sin(a), .222)], .0025, 5))
    b.put(tube([(.030, 0, .170), (.066, 0, .170)], .0030, 6)); b.put(M().put(lathe([(.003, -.004), (.012, -.003), (.012, .003), (.003, .004)], 12), k.frame((.068, 0, .170), (0, 1, 0), (0, 0, 1), (1, 0, 0))))                       # 拧灯芯的小轮
    a = np.linspace(-1.25, 1.25, 16); b.put(tube(np.c_[-.070 - .038 * np.cos(a), 0 * a, .098 + .034 * np.sin(a)], .0050, 8, up=(0, 1, 0)))                                                                  # 提手
    gl.put(lathe([(.034, .202), (.044, .225), (.050, .250), (.044, .280), (.031, .315), (.026, .350), (.026, .392), (.028, .398), (.0255, .398), (.0235, .390), (.0235, .350), (.0285, .315), (.0415, .280), (.0475, .250), (.0415, .225), (.032, .204)], 28, close=True))
    wk.put(box((-.008, -.0018, .204), (.008, .0018, .222), .001)); z = np.linspace(0, 1, 12); z = np.linspace(0, 1, 18); fi.put(lathe([(0, .214)] + [(.0165 * math.sin(math.pi * q ** .55) ** 1.25 + .0003, .214 + .098 * q) for q in z[1:-1]] + [(0, .312)], 16), lambda V: np.asarray(V) * [1, .7, 1] + np.c_[.006 * np.clip((np.asarray(V)[:, 2] - .24) / .072, 0, 1) ** 2, np.zeros((len(V), 2))]); return b, gl, wk, fi


def shears():
    """裁布剪子，张开一点。平面在 (x, z)，刀尖朝下在原点附近。"""
    m = M()
    for s in (-1, 1):
        B = A((0, 0), (.010, .030), (.0185, .100), (.0195, .165), (.0130, .186), (-.004, .182), (-.006, .150), (-.0025, .06)) * [s, 1]; h = M(); h.put(plate(resample(B, .02), (), .0045), k.move((0, .0026 * s, 0)))
        big = s > 0; cx, cz, rx, rz = (.040, .268, .030, .050) if big else (-.036, .258, .024, .036); a = np.linspace(0, 2 * np.pi, 29)[:-1]; ring = np.c_[s * abs(cx) + rx * np.cos(a), 0 * a + .0026 * s, cz + rz * np.sin(a)]; h.put(tube(ring, .0072, 8, closed=True)); h.put(tube(curve(A((s * .004, .0026 * s, .176), (s * .010, .0026 * s, .200), (s * (abs(cx) - rx * .75), .0026 * s, cz - rz * .72)), 9), np.linspace(.0105, .0075, 9), 8))
        t = s * -.11; c, n = math.cos(t), math.sin(t); m.put(h, lambda V, c=c, n=n: (np.asarray(V) - [0, 0, .172]) @ A([c, 0, n], [0, 1, 0], [-n, 0, c]) + [0, 0, .172])
    m.put(M().put(lathe([(0, -.008), (.0095, -.007), (.0095, .007), (0, .008)], 12), k.frame((0, 0, .172), (1, 0, 0), (0, 0, 1), (0, -1, 0)))); return m


def cushion(seed=2):
    """南瓜样的针插，扎着几根针。原点在底。"""
    g = rng(seed); n, nr = 32, 12; a = np.arange(n + 1) * 2 * np.pi / n; rows = []
    for t in np.linspace(-1.45, 1.45, nr): r = .062 * math.cos(t) ** .75 * (1 - .10 * np.abs(np.cos(a * 4)) ** 8); rows.append(np.stack([r * np.cos(a), r * np.sin(a), .038 + .036 * math.sin(t) - .012 * math.exp(-((1.45 - t) / .35) ** 2) + 0 * a], -1))
    c = M().put(k.grid(np.array(rows))); p = M()
    for i in range(9): t, b = g.uniform(.15, .95), g.uniform(0, 2 * math.pi); d = unit(A(math.sin(t) * math.cos(b), math.sin(t) * math.sin(b), math.cos(t)) + g.normal(0, .12, 3)); o = A(0, 0, .036) + d * [.055, .055, .030]; p.put(tube([o - d * .01, o + d * .034], .0011, 5)); p.put(lathe([(0, -.0035), (.0030, -.002), (.0036, 0), (.0030, .002), (0, .0035)], 8), k.move(o + d * .036))
    return c, p


def ribbon(P, w, N, th=.0009):
    """一条软尺：沿 P 走，宽 w，面朝 N。"""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); N = np.broadcast_to(np.asarray(N, float), P.shape); S = unit(np.cross(N, T)); Nn = unit(np.cross(T, S)); a = np.stack([P - S * w / 2, P + S * w / 2], 1); m = M().put(k.grid(a + Nn[:, None] * th)); m.put(k.grid((a - Nn[:, None] * th)[:, ::-1])); return m


def cloth(seed=5):
    """没裁完的裙片：一头还摊在台上，一头从前沿垂下来；右边已经沿着画线剪开一道口子。"""
    g = rng(seed); h = .018; xa, xb = -5.62, -4.66; W = xb - xa; back, hang = .80, .88; t = np.linspace(0, 1, 60); hem = -(hang * (.72 + .25 * np.sin(t * 7 + .6) + .16 * noise1(t * 6, 3)) + .02 * noise1(t * 40, 1))
    left = [(-.02 + .03 * math.sin(v * 5), v) for v in np.linspace(back, -hang * .75, 26)[1:-1]]; cut = [(W * (.985 - .02 * math.sin(v * 7)), v) for v in np.linspace(-hang * .8, -.18, 16)] + [(W * .80, -.02), (W * .70, .16), (W * .665, .30), (W * .672, .305), (W * .72, .17), (W * .83, .0), (W * 1.02, -.10), (W * 1.04, .10), (W * 1.0, .30), (W * 1.02, .55)]          # 剪开的口子拐进布里
    O = np.vstack([[(0, back)], left, np.c_[t * W, hem], cut, [(W, back)], np.c_[np.linspace(W, 0, 24)[1:-1], back + .012 * noise1(np.linspace(0, 8, 22), 7)]]); UV, T = k.cut(O, (), h, .6); s = k.Cloth(); u, v = UV[:, 0], UV[:, 1]; yb = Y0 - .030                    # v=0 是台面前沿
    crease = .035 * np.abs(np.sin(u * 13 + 1.8 * noise1(v * 3, 2) + 1.2)) ** 1.5 * (.4 + .6 * ss(.7, .0, v)) + .030 * np.exp(-((u - .30 - .25 * v) / .05) ** 2) + .035 * np.exp(-((v - .52 + .3 * u) / .06) ** 2); on = v > 0; X = np.stack([xa + u * .93 + .012 * noise1(v * 6, 4), np.where(on, yb + v * .97, yb - .006), np.where(on, ZT + .030 + crease, ZT + .030 + v)], -1); X[:, 1] -= np.where(on, 0, crease * 1.2)
    s.add(UV, T, X, bend=.6, dens=.24); X1_ = s.run(frames=85, sub=14, thick=h * .7, self_every=3, damp=1.6, floor=ZF, boxes=[(X0, Y0 - .012, ZT - .082, X1, Y1 + .012, ZT)], floor_mu=.55)[0]; return X1_, T


def fibres(seed=6):
    """剪断的线头：台面上散着几根，更多的搭在前沿往下垂。"""
    g = rng(seed); m = M()
    for i in range(26):
        x = g.uniform(X0 + .25, X1 - .15); L = g.uniform(.10, .62) if i % 3 else g.uniform(.5, 1.15); t = np.linspace(0, 1, 20); a = np.linspace(0, .16, 7); y = np.r_[Y0 + .16 - a, np.full(20, Y0 - .017) + .010 * noise1(t * 2, i)]; z = np.r_[np.full(7, ZT + .004), ZT - .004 - L * t]; q = np.r_[a, .16 + L * t]; m.put(tube(np.c_[x + .035 * noise1(q * 5, i) + .02 * noise1(q * 14, i + 40), y, z], .0016, 4))
    for i in range(22): c = A(g.uniform(X0 + .4, X1 - .2), g.uniform(Y0 + .12, Y1 - .2), ZT + .004); t = np.linspace(0, 1, 14); a0 = g.uniform(0, 6.3); L = g.uniform(.05, .20); a = a0 + 2.6 * noise1(t * 1.6, i) + t * g.uniform(-3, 3); m.put(tube(np.c_[c[0] + np.cumsum(np.cos(a)) * L / 14, c[1] + np.cumsum(np.sin(a)) * L / 14, c[2] + .004 * np.abs(noise1(t * 3, i))], .0015, 4))
    return m


def parts():
    """{名字: (网格, 材质)}。油灯和火单独一件，能亮能灭。"""
    P = {}; w, tr = bench(); P['裁衣台_台子'] = (w, '裁衣木'); P['裁衣台_铜件'] = (tr, '旧铜'); wd, th, lt = M(), M(), M(); up = lambda x, y, rz=0.0: k.move((x, y, ZT), rz=rz)
    for i, (x, y, h, r, dark) in enumerate(((-6.92, -4.30, .235, .070, 1), (-6.72, -4.12, .165, .080, 0), (-6.98, -4.02, .125, .052, 0), (-6.55, -4.38, .110, .050, 1))): a, b = spool(h, r, i); wd.put(a, up(x, y)); (th if dark else lt).put(b, up(x, y))
    a, b = spool(.15, .058, 9, .72); lie = lambda V: ALONG_X(V) @ A([math.cos(.5), math.sin(.5), 0], [-math.sin(.5), math.cos(.5), 0], [0, 0, 1]) + [-5.92, -4.36, ZT + .0615]; wd.put(a, lie); lt.put(b, lie)                                                      # 倒着的一只，线散出去搭下台沿
    q = np.linspace(0, 1, 40); C = curve(A((-5.86, -4.36, ZT + .098), (-5.80, -4.44, ZT + .045), (-5.76, -4.52, ZT + .006), (-5.79, -4.60, ZT + .005), (-5.80, Y0 - .018, ZT - .02), (-5.81, Y0 - .02, ZT - .45), (-5.79, Y0 - .02, ZT - .95), (-5.80, Y0 - .03, ZT - 1.3)), 40); lt.put(tube(C, .0028, 5))
    P['裁衣台_线轴木头'] = (wd, '木'); P['裁衣台_黑线'] = (th, '黑布'); P['裁衣台_白线'] = (lt, '白布')
    b, gl, wk, fi = lamp(); s = lambda m: M().put(m, k.move((-6.28, -4.06, ZT), 1.45, rz=.6)); P['油灯_铜'] = (s(b), '旧铜'); P['油灯_玻璃'] = (s(gl), '玻璃'); P['油灯_芯'] = (s(wk), '芯'); P['油灯_火'] = (s(fi), '火')
    c, n = math.cos(.20), math.sin(.20); R = A([c, 0, n], [0, 1, 0], [-n, 0, c]); P['剪子'] = (M().put(shears(), lambda V: (np.asarray(V) * 1.45) @ R + [-4.99, -4.33, ZT - .030]), '旧银')                                                                    # 扎在台面上，正好在剪口尽头
    a, p = cushion(); P['裁衣台_针插'] = (M().put(a, up(-6.00, -4.02)), '黑布'); P['裁衣台_针'] = (M().put(p, up(-6.00, -4.02)), '旧银')
    T = curve(A((-6.62, -3.90, ZT + .004), (-6.45, -4.18, ZT + .004), (-6.30, -4.34, ZT + .010), (-6.42, -4.50, ZT + .004), (-6.40, -4.63, ZT + .004), (-6.395, Y0 - .020, ZT - .016), (-6.39, Y0 - .022, ZT - .30), (-6.36, Y0 - .03, ZT - .62), (-6.37, Y0 - .06, ZT - .74), (-6.40, Y0 - .03, ZT - .80)), 70); Nn = np.where((T[:, 2] > ZT)[:, None], A(0, 0, 1), A(0, -1, 0)); P['裁衣台_软尺'] = (ribbon(T, .030, Nn), '白布')
    z = np.load(f'{k.WORK}/worktable.npz'); P['裁衣台_没裁完的裙片'] = (M().add(z['X'].astype(float), z['T']), '灰布'); P['裁衣台_线头'] = (fibres(), '白布'); P['乐池_地'] = (box((-14, -9, ZF - .05), (14, -2.40, ZF)), '裁衣木'); return P


if __name__ == '__main__':
    import time
    t = time.time(); X, T = cloth(); np.savez_compressed(f'{k.WORK}/worktable.npz', X=X.astype(np.float32), T=T.astype(np.int32)); print('裙片', len(X), '点', round(time.time() - t, 1), 's')
    for n, (m, x) in parts().items(): V, Q, T_, _ = m.arrays(); print(n, x, len(V), '点', V.min(0).round(2), V.max(0).round(2))
