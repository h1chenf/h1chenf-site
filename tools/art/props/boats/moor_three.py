"""三根桩靠成一堆：水里的系船桩，脚撇开、头靠拢，上头拿粗麻绳捆了六七道，再箍一道铁。三根粗细高矮都不一样，矮的那根早断了。
绳子上还挂着一截断缆，头垂进水里。y = 0 是水面，脚伸到水下 2.3 米。_a 桩和铁箍，_b 绳子。"""
from rig import *

SIZE = 1024


def make():
    k = Kit('zc_moor_three', 149)
    k.moss = 0.7
    rng = k.rng
    k.water(0.0, scum=0.7, slime=1.0, wob=0.014, tide=0.20)
    q = dict(crack=2.0, soak=1.1, relief=0.0036, wander=0.012, tol=0.0045, deep=0.25)
    C = np.array([0.02, 0.98, 0.0])                                    # 捆绳子的地方
    # 三根斜着错开、靠在一起：在绳子那儿两两挨着，往上往下都散开
    def leg(th, top, lean=0.185, rho=0.142):
        c = C + rho * np.array([np.cos(th), 0, np.sin(th)]); v = np.array([-np.sin(th) * lean + 0.012, 1.0, np.cos(th) * lean])
        return c + v * (-2.30 - C[1]), c + v * (top - C[1])
    d2r = np.pi / 180
    a = post(k, *leg(325 * d2r, 1.80), [0.142, 0.128, 0.120, 0.112], bend=0.012, ends=(hid(), rot(0.045, 0.045, bev=0.018, hollow=0.030)), cols=15, **q)
    b = post(k, *leg(85 * d2r, 1.47), [0.128, 0.122, 0.112, 0.108], bend=0.012, ends=(hid(), axe(0.45, bev=0.010, slu=0.35)), cols=14, tone=0.9, **q)
    c = post(k, *leg(205 * d2r, 1.26), [0.150, 0.140, 0.130, 0.122], bend=0.012, ends=(hid(), snap(0.24, 0.030, bev=0.006)), cols=15, tone=1.1, **q)
    k.feat(a, KNOT, upto(a, 0.52), 0.9, 1, 0, 0.034, 0.024); k.feat(b, KNOT, upto(b, 0.34), 1.9, 1, 0, 0.030, 0.018); k.feat(a, SPLIT, a['L'], 1.3, 1, 0.65, 0.009, 0.035); k.feat(c, SPLIT, c['L'], 1.4, 1, 0.75, 0.010, 0.035); k.feat(b, SPLIT, upto(b, 0.42), 1.2, 0, 0.35, 0.007, 0.022)
    knob(k, a, (1.52, 1, 0.032)); knob(k, b, (1.31, -1, 0.026)); knob(k, c, (0.44, -1, 0.042), (0.20, 1, 0.030))
    for p, y in ((a, 0.66), (b, 0.60)): k.feat(p, GROOVE, upto(p, y), 0.3, 0, 0, 0.028, 0.009)
    P3 = [a, b, c]
    # 铁箍：在绳子上头，锈穿了一处
    h = lash(k, P3, C + [0, 0.165, 0], [0.03, 1, 0.02], 1.02, 0.004, 0.006, start=1.1, n=40, sink=0.0, wob=0.0)
    f = unit((h - h.mean(0)) * [1, 0, 1])
    k.iron(h, f, 0.021, 0.0075, tol=0.0022, round=0.002)
    for g in (0.8, 1.5, 2.2):
        for p in (a, b): k.feat(p, RUST, upto(p, C[1] + 0.15), g, 1, 0.22, 0.022, 0.9)
    # 绳子：两层，一层七道；断缆从里头垂下来
    R = 0.0135
    w = lash(k, P3, C, [0.02, 1, 0.03], 6.6, 0.0285, R, start=2.0, n=22)
    e = w[-1]; t = unit(w[-1] - w[-2])
    w0 = w[0] - unit(w[1] - w[0]) * 0.06 - unit((w[0] - C) * [1, 0, 1]) * 0.04
    k.rope(np.concatenate([[w0], w, [e + t * 0.05 - unit((e - C) * [1, 0, 1]) * 0.05]]), R, piece='_b', cols=7, tol=0.005)
    w2 = lash(k, P3, C - [0, 0.02, 0], [-0.10, 1, 0.06], 2.3, 0.034, R, start=0.7, n=22, sink=-1.75)
    s = w2[-1]; t = unit(w2[-1] - w2[-2])
    fall = [s + t * 0.05 + [0, -0.02, 0.015], s + t * 0.09 + [0, -0.12, 0.05], s + t * 0.08 + [0, -0.36, 0.07], s + t * 0.05 + [0, -0.70, 0.07], s + t * 0.07 + [0.01, -1.02, 0.06], s + t * 0.16 + [0.05, -1.25, 0.05]]
    k.rope(np.concatenate([[w2[0] - unit((w2[0] - C) * [1, 0, 1]) * 0.03], w2, fall]), R, piece='_b', cols=7, tol=0.005)
    return k
