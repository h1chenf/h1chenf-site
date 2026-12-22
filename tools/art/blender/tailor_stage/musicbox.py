"""头顶那只八音盒：八面的长盒子，开着一面看得见音筒和梳齿；前头一只弦轮，全场的线都绕在它上面。
局部坐标：Z 是盒子的长轴（弦轮在 +Z 那头），再整个斜着吊起来。"""
import math, numpy as np
import kit as k
from kit import M, A, unit, rng, noise1, ss, sweep, tube, lathe, rect, circle, flame, plate, rim, curve, resample, offset
R, LZ, N = .62, 2.05, 8                       # 边心距、盒长、几面
T8 = math.tan(math.pi / 8)
AX = unit(A(.655, -.70, .10)); POS = A(-.72, 4.75, 8.93)          # 长轴方向（朝镜头右前、略抬头）、尾端中心
UPV = unit(np.array([0, 0, 1.0]) - AX[2] * AX); SIDE = np.cross(UPV, AX)
W = k.frame(POS, SIDE, UPV, AX)                # 局部 (x 横, y 上, z 长轴) → 世界
OPEN = 6                                       # 哪一面开着（正对镜头左下方的那面）
WHEEL_Z = LZ + .56                            # 轮子离开盒口一截，从辐条中间看得见后头
def face(i):
    """第 i 面的局部架子：u 横、v 沿长轴、往外为 -y（配合 plate 的朝向）。"""
    a = 2 * math.pi * (i + .5) / N; n = A(math.cos(a), math.sin(a), 0); t = A(-math.sin(a), math.cos(a), 0); return k.frame(n * R, t, -n, A(0, 0, 1))
def body():
    w, tr, relief = M(), M(), M(); hw = R * T8
    for i in range(N):
        xf = face(i); O = A([-hw, .02], [hw, .02], [hw, LZ - .02], [-hw, LZ - .02]); b = .055; ins = A([-hw + b, .13], [hw - b, .13], [hw - b, LZ - .13], [-hw + b, LZ - .13]); m = .06
        ch = np.vstack([[[ins[0, 0] + m, ins[0, 1]], [ins[1, 0] - m, ins[1, 1]], [ins[1, 0], ins[1, 1] + m], [ins[2, 0], ins[2, 1] - m], [ins[2, 0] - m, ins[2, 1]], [ins[3, 0] + m, ins[3, 1]], [ins[3, 0], ins[3, 1] - m], [ins[0, 0], ins[0, 1] + m]]])
        w.put(M().put(plate(O, [ch], .05), k.move((0, -.012, 0))), xf); tr.put(M().put(rim(ch, .012, -.036, 6)), xf); tr.put(M().put(rim(offset(ch, .028), .006, -.036, 5)), xf)
        if i != OPEN:
            w.put(M().put(plate(ch, (), .02), k.move((0, .012, 0))), xf); y = -.006                     # 芯板上：中间一朵焰，两头各一卷线
            relief.put(M().put(rim(flame(.17, .44, 16, (0, LZ / 2 - .22)), .011, y, 6)), xf); relief.put(M().put(plate(flame(.10, .27, 12, (0, LZ / 2 - .16)), (), .02), k.move((0, y, 0))), xf)
            for s in (-1, 1):
                q = np.linspace(0, 1, 46); ang = q * math.pi * 3.1; rr = .105 * (1 - q) ** .8 + .012; c0 = LZ / 2 + s * .55
                for m2 in (-1, 1): P = np.stack([m2 * (rr * np.sin(ang)) * .92, 0 * q + y, c0 + s * (.02 - rr * np.cos(ang)) + s * .10 * q], 1); relief.put(M().put(tube(P, .0085 * (1.15 - .6 * q), 6, up=(0, 1, 0))), xf)
                relief.put(M().put(tube(curve([(0, y, LZ / 2 + s * .26), (.03 * s, y, LZ / 2 + s * .34), (0, y, LZ / 2 + s * .44)], 12), .007, 6, up=(0, 1, 0))), xf)
        else:
            for u in (-.5, .5): tr.put(M().put(tube([(u * hw, .015, .13), (u * hw, .015, LZ - .13)], .007, 6)), xf)
    Rc = R / math.cos(math.pi / N)
    for i in range(N):                                                                                 # 棱上的圆条，两头包节
        a = 2 * math.pi * i / N; p = A(math.cos(a), math.sin(a), 0) * (Rc + .008); w.put(tube([p + [0, 0, 0], p + [0, 0, LZ]], .036, 10))
        for z in (.30, LZ / 2, LZ - .30): tr.put(lathe([(.037, -.05), (.052, -.03), (.046, -.01), (.058, .0), (.046, .01), (.052, .03), (.037, .05)], 10), k.move(p + [0, 0, z]))
    ph = 0.0
    for z0, s in ((.0, 1), (LZ, -1)):                                                                   # 两头的箍
        P = [(Rc * .90, -.10), (Rc * 1.10, -.09), (Rc * 1.18, -.05), (Rc * 1.18, .02), (Rc * 1.12, .05), (Rc * 1.12, .10), (Rc * 1.03, .13), (Rc * .92, .13)]; g = lathe(np.array(P)[::1], N, ph); w.put(g, lambda V, z0=z0, s=s: np.asarray(V) * [1, 1, s] + [0, 0, z0])
        for r, zz, rr in ((Rc * 1.185, -.015, .017), (Rc * 1.13, .075, .012)): a = np.arange(N) * 2 * math.pi / N; tr.put(sweep(np.c_[r * np.cos(a), r * np.sin(a), np.full(N, z0 + s * zz)], circle(rr, 8), up=(0, 0, 1), closed=True))
        for i in range(N): a = 2 * math.pi * i / N; tr.put(lathe([(0, -.075), (.03, -.06), (.045, -.02), (.045, .02), (.03, .06), (0, .075)], 10), k.move(A(math.cos(a), math.sin(a), 0) * Rc * 1.19 + [0, 0, z0 - s * .015]))
    w.put(lathe([(0, -.56), (.03, -.50), (.055, -.44), (.03, -.40), (.10, -.36), (.16, -.30), (.42, -.20), (.60, -.12), (.66, -.09)], N, ph)); tr.put(lathe([(.105, -.375), (.125, -.36), (.105, -.345)], 12))
    w.put(M().put(plate(resample(np.stack([Rc * np.cos(np.arange(N) * 2 * np.pi / N), Rc * np.sin(np.arange(N) * 2 * np.pi / N)], 1), .1), [circle(.45, 32)], .04), lambda V: np.asarray(V)[:, [0, 2, 1]] * [1, 1, 1] + [0, 0, LZ - .02]))
    return w, tr, relief
def drum():
    """音筒（带针）和一排梳齿。"""
    d, c = M(), M(); g = rng(5); d.put(lathe([(.10, .10), (.36, .10), (.375, .12), (.36, .14), (.36, LZ - .08), (.375, LZ - .06), (.36, LZ - .04), (.12, LZ - .04)], 40))
    pin = lathe([(.0075, 0), (.0065, .022), (.0, .026)], 5); rows = np.linspace(.2, LZ - .2, 44)
    for z in rows:
        for a in g.uniform(0, 2 * math.pi, 9): n = A(math.cos(a), math.sin(a), 0); d.put(pin, k.frame(n * .358 + [0, 0, z], A(-n[1], n[0], 0), A(0, 0, 1), n))
    for i in range(18): a = 2 * math.pi * i / 18; n = A(math.cos(a), math.sin(a), 0); t = A(-n[1], n[0], 0); P = np.stack([n * r + t * .05 * math.sin((r - .1) / .26 * math.pi) + [0, 0, LZ - .025] for r in np.linspace(.11, .35, 7)]); c.put(sweep(P, rect(.012, .03, .003, 1), up=(0, 0, 1)))
    a0 = 2 * math.pi * (OPEN + .5) / N - .62; n = A(math.cos(a0), math.sin(a0), 0); t = A(-n[1], n[0], 0)
    for j, z in enumerate(rows): L = .19 + .05 * j / len(rows); P = np.stack([n * (.385 + .005) + t * .0 + [0, 0, z], n * (.40 + L * .5) - t * .02 + [0, 0, z], n * (.40 + L) - t * .03 + [0, 0, z]]); c.put(sweep(P, rect(.030, .007, .002, 1), up=n if abs(n[2]) > .9 else t))
    c.put(k.sweep(np.stack([n * .615 - t * .03 + [0, 0, .14], n * .615 - t * .03 + [0, 0, LZ - .14]]), rect(.05, .06, .01), up=n)); return d, c
def wheel():
    """弦轮：两圈边夹一道槽，八根辐条到外头各开成一朵烛焰，轮心一只摇把。原点在轴上，绕 Z 转。"""
    w, tr, th = M(), M(), M(); prof = [(.868, -.062), (.935, -.075), (.965, -.062), (.968, -.044), (.912, -.030), (.892, 0), (.912, .030), (.968, .044), (.965, .062), (.935, .075), (.868, .062), (.856, 0), (.868, -.062)]; w.put(lathe(prof, 72, close=True))
    for r, z in ((.95, -.070), (.95, .070), (.868, .064)): a = np.arange(72) * 2 * np.pi / 72; tr.put(sweep(np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z], circle(.012, 6), up=(0, 0, 1), closed=True))
    for i in range(8):
        a = 2 * math.pi * i / 8; rot = lambda V, a=a: np.asarray(V) @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])
        P = curve([(.12, 0, 0), (.24, .030, 0), (.35, .022, 0), (.44, 0, 0)], 12); w.put(M().put(sweep(P, rect(.070, .060, .022), up=(0, 0, 1), scale=np.linspace(1.15, .85, 12))), rot)
        L = flame(.215, .46, 16, (0, 0)); Q = np.c_[.425 + L[:, 1], L[:, 0], 0 * L[:, 0]]; sc = 1.05 - .5 * ss(.05, .6, L[:, 1] / .46); w.put(M().put(sweep(Q, rect(.046, .052, .015), up=(0, 0, 1), scale=sc, closed=True)), rot)      # 一朵焰
        for q in (-1, 1): C = curve([(.455, q * .06, .0), (.52, q * .125, .012), (.60, q * .135, .016), (.655, q * .165, .014), (.69, q * .215, .010)], 14); tr.put(M().put(tube(C, np.linspace(.020, .006, 14), 7, up=(0, 0, 1))), rot); tr.put(M().put(lathe([(0, -.018), (.017, 0), (0, .018)], 8), k.move((.692, q * .220, .010))), rot)
        tr.put(M().put(lathe([(.040, -.034), (.058, -.014), (.058, .014), (.040, .034)], 10), lambda V: np.asarray(V)[:, [2, 0, 1]] + [.425, 0, 0]), rot)
        tr.put(M().put(lathe([(.034, 0), (.042, .02), (.020, .05), (.032, .08), (.012, .13), (0, .22)], 8), lambda V: np.asarray(V)[:, [2, 0, 1]] + [.955, 0, 0]), rot)                       # 轮外一圈小尖
    w.put(lathe([(.06, -.56), (.06, -.16), (.09, -.14), (.17, -.10), (.19, -.06), (.19, .05), (.15, .09), (.10, .10), (.10, .14), (.125, .16), (.11, .20), (.05, .225), (.0, .23)], 28)); tr.put(lathe([(.192, -.03), (.21, 0), (.192, .03)], 28)); tr.put(lathe([(.062, -.40), (.095, -.38), (.095, -.34), (.062, -.32)], 20))
    C = curve([(0, 0, .20), (.10, .02, .235), (.24, .05, .24), (.36, .04, .24)], 14); tr.put(tube(C, np.linspace(.034, .024, 14), 9, up=(0, 0, 1))); tr.put(lathe([(.018, 0), (.02, .03), (.036, .06), (.040, .12), (.030, .19), (.036, .215), (.0, .235)], 12), k.move((.36, .04, .23)))
    for j, z in enumerate((-.022, -.011, 0, .011, .022)): a = np.arange(80) * 2 * np.pi / 80; r = .900 + .008 * (abs(j - 2) < 2); th.put(sweep(np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z], circle(.0075, 5), up=(0, 0, 1), closed=True))
    return w, tr, th
def pendant(L=.42, s=1.0):
    """盒角下吊的坠子，正着往下挂。"""
    return M().put(lathe(np.array([(.0, -1.0), (.012, -.90), (.05, -.70), (.085, -.60), (.06, -.52), (.03, -.48), (.055, -.44), (.03, -.40), (.05, -.28), (.03, -.20), (.045, -.16), (.018, -.10), (.018, 0)]) * [s, L], 10))
def hang():
    """吊具：轮顶一根带帽的铁杆，盒尾两根斜索，都往上出画。"""
    w, tr, rope = M(), M(), M(); Rc = R / math.cos(math.pi / N) * 1.15; top = lambda z, a=90: W(A([Rc * math.cos(math.radians(a)), Rc * math.sin(math.radians(a)), z]))[0]
    p = W(A([0, 1.0, WHEEL_Z]))[0]; w.put(lathe([(.03, -.12), (.05, -.05), (.10, .0), (.06, .06), (.05, .16), (.13, .22), (.20, .27), (.19, .31), (.10, .35), (.06, .42), (.10, .47), (.05, .53), (.035, .60)], 16), k.move(p)); rope.put(tube([p + [0, 0, .55], p + [.0, .0, 10]], .028, 8))
    yo = [W(A([x, y, WHEEL_Z - .20]))[0] for x, y in ((0, .08), (.0, .55), (0, 1.0))]; w.put(tube(curve([yo[0], yo[1], (yo[1] + p) / 2 + [0, .06, .05], p], 16), .035, 8, up=(1, 0, 0)))
    for q, tg in ((top(LZ, 60), p + [0, 0, .1]), (top(LZ, 120), p + [0, 0, .1])): w.put(tube(curve([q, (q + tg) / 2 + [0, 0, .12], tg], 14), .024, 8, up=(0, 1, 0)))
    for a, d in ((68, A(.9, .3, 9)), (112, A(-.05, .2, 9))):
        q = top(.0, a); w.put(lathe([(.02, -.05), (.075, .0), (.05, .05), (.03, .08), (.055, .11), (.02, .16)], 10), k.move(q)); rope.put(tube([q + [0, 0, .12], q + d * [1, 1, 1]], .020, 8))
    return w, tr, rope
def parts():
    P = {}; w, tr, rl = body(); P['八音盒_盒身'] = (M().put(w, W), '黑漆'); P['八音盒_线脚'] = (M().put(tr, W), '旧银'); P['八音盒_浮雕'] = (M().put(rl, W), '旧银'); d, c = drum(); P['八音盒_音筒'] = (M().put(d, W), '旧铜'); P['八音盒_梳齿'] = (M().put(c, W), '旧银')
    w, tr, rope = hang(); Rc = R / math.cos(math.pi / N) * 1.19
    for z, ids in ((0, (4, 5, 6, 7)), (LZ, (4, 5, 6, 7))):
        for i in ids: a = 2 * math.pi * i / N + 0; q = W(A([Rc * math.cos(a), Rc * math.sin(a), z]))[0]; tr.put(pendant(.40 + .12 * ((i * 7) % 3), 1.05), k.move(q))
    for i in (0, 1, 2, 3):                                                                               # 上头几个角各立一根小尖
        for z in (0, LZ): a = 2 * math.pi * i / N; q = W(A([Rc * math.cos(a), Rc * math.sin(a), z]))[0]; tr.put(lathe([(.02, -.04), (.055, .0), (.04, .04), (.025, .07), (.05, .10), (.02, .15), (.03, .19), (.0, .34)], 8), k.move(q))
    P['八音盒_吊具'] = (w, '黑漆'); P['八音盒_坠子'] = (tr, '旧银'); P['八音盒_吊索'] = (rope, '黑索'); return P
def wheel_parts(): w, tr, th = wheel(); return {'弦轮_轮': (w, '旧银深'), '弦轮_辐饰': (tr, '旧银'), '弦轮_绕线': (th, '线')}
def wax_parts(seed=7):
    """蜡从箍上往下淌，全是正着往下；大头是前面右下角那一挂：一整片，底下剩几根粗的。"""
    g = rng(seed); Rc = R / math.cos(math.pi / N) * 1.17; ch = []; L = lambda a, z: W(A([Rc * math.cos(a), Rc * math.sin(a), z]))[0]
    for z, amt in ((LZ, 1.0), (.0, .7)):
        a = np.linspace(math.pi * 1.04, math.pi * 1.96, 40); q = .5 + .5 * noise1(a * 2.6, seed + int(z)); ch.append((np.stack([L(x, z) for x in a]) + [0, 0, -.02], (1.6 + 2.6 * q) * amt ** .5, None, None))
        for i in range(1, 39, 3):
            if q[i] * amt > .38: ch.append(k.drip(L(a[i], z), .14 + .55 * (q[i] - .3) * g.uniform(.6, 1.3), g.uniform(3.0, 4.6), int(a[i] * 1000)))
    e = L(math.pi * 1.60, LZ + .02); u = np.linspace(0, 1, 11)
    ch.append((e + np.c_[-.02 * u, 0 * u, -1.0 * u], 17 * (1 - .72 * u ** .8), 5.5 - 3.2 * u, SIDE)); ch.append((e + [.17, -.03, .0] + np.c_[.0 * u, 0 * u, -.62 * u], 9 * (1 - .7 * u), 4.5 - 2.4 * u, SIDE))
    for x, ln, r in ((-.10, 1.05, 4.2), (-.02, 1.62, 5.0), (.06, 2.55, 5.4), (.15, 1.20, 4.4), (.23, .72, 3.6)): ch.append(k.drip(e + A(x, g.uniform(-.03, .03), -.05), ln, r, 300 + int(x * 100), sway=.004))
    a = np.linspace(math.pi * 1.12, math.pi * 1.88, 40); wr = np.stack([W(A([.955 * math.cos(x), .955 * math.sin(x), WHEEL_Z]))[0] for x in a]); q = ss(.1, .9, .5 + .5 * noise1(a * 3.1, 4)); ch.append((wr, 1.2 + 2.6 * q, None, None))
    for i in range(2, 39, 4):
        if q[i] > .35: ch.append(k.drip(wr[i], .16 + .5 * q[i] * g.uniform(.5, 1.2), g.uniform(2.6, 3.8), 700 + i))
    return {'八音盒_蜡': (k.wax(ch, h=1.2, k=2.8), '蜡')}
