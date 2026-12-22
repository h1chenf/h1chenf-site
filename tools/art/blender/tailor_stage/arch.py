"""房子：地面、台沿、一整只大灯罩似的后厅、大窗、台口柱、两侧的门和灯罩包厢。
规矩：灯罩是骨，蜡是肉，光从骨缝里漏；所有开口都是一朵烛焰的样子。"""
import math, numpy as np
import kit as k
from kit import M, A, ss, noise1, rng, unit, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, curve, lerpk, offset, resample
YF = -2.34                                     # 台口边
CX, CY, AP, NF = 0.0, 4.0, 9.6, 12             # 后厅：十二面的大灯罩，圆心和边心距
TAN = math.tan(math.pi / NF); COS = math.cos(math.pi / NF)
RZ = [(0, 1.0), (4, 1.012), (7.5, 1.0), (9.5, .955), (11.5, .86), (13.5, .70), (15, .50), (16.2, .27), (16.9, .13)]
apo = lambda z: AP * lerpk(np.atleast_1d(np.asarray(z, float)), RZ)
def dirv(a): a = np.asarray(a, float); return np.stack([np.sin(a), np.cos(a), 0 * a], -1)
def on_facet(i, u, z, inset=0.0, c=(CX, CY), ap=apo, n=NF):
    """第 i 面上横向 u 米、高 z 的点；inset 往里收多少。"""
    a = 2 * math.pi * i / n; N = dirv(a); T = A(math.cos(a), -math.sin(a), 0); r = ap(z) - inset; return A(*c, 0) + N * r[:, None] + T * np.asarray(u, float)[:, None] + np.c_[0 * r, 0 * r, z]
def corner(i, z, inset=0.0, c=(CX, CY), ap=apo, n=NF):
    a = 2 * math.pi * (i + .5) / n; r = ap(z) / math.cos(math.pi / n) - inset; return A(*c, 0) + dirv(a) * r[:, None] + np.c_[0 * r, 0 * r, z]
def facet_plate(i, z0, z1, holes=(), th=.05, area=.12, c=(CX, CY), ap=apo, n=NF, gap=.06, inset=0.0, nz=26, ulim=(-99, 99)):
    """一面灯罩纸：平面里开好洞，再贴到鼓起来的面上。"""
    z = np.linspace(z0, z1, nz); hw = ap(z) * math.tan(math.pi / n) - gap; O = np.vstack([np.c_[hw, z], np.c_[-hw[::-1], z[::-1]]]); O[:, 0] = np.clip(O[:, 0], *ulim); g = plate(O, holes, th, area, 22 if area else 0)
    return M().put(g, lambda V: _bend(V, i, c, ap, n, inset))
def _bend(V, i, c, ap, n, inset):
    V = np.asarray(V, float)
    if len(V) == 4 and abs(np.linalg.det(V[1:] - V[0])) > .99: return V          # put() 用来测翻面的那四个点
    return on_facet(i, V[:, 0], np.clip(V[:, 2], 0, 60), inset, c, ap, n) + dirv(2 * math.pi * i / n) * V[:, 1:2]
def holes_field(hw, z0, z1, size=(.17, .42), step=(.42, .62), keep=lambda u, z: 1.0, seed=0, n=9):
    """错开排的一片烛焰孔。keep 返回 0..1，越小孔越小，小过 .35 就不开。"""
    g = rng(seed); out = []; r = 0; z = z0
    while z < z1:
        w = float(hw(z)); m = int(w / step[0]) + 1
        for a in range(-m, m + 1):
            u = (a + (.5 if r % 2 else 0)) * step[0]; q = keep(u, z) * (.92 + .16 * g.random())
            if abs(u) < w - size[0] * .9 and q > .35: out.append(flame(size[0] * q, size[1] * q, n, (u, z)))
        z += step[1]; r += 1
    return out

# ---------- 地面、台沿 ----------
def floor(seed=2):
    g = rng(seed); a, b, bed = M(), M(), M(); t = .95; nx = 11
    for i in range(-nx, nx):
        for j in range(17):
            x0, y0 = i * t, YF + .16 + j * t; e = .004; m = box((x0 + e, y0 + e, -.07), (x0 + t - e, y0 + t - e, 0), .011, 2); V = m.arrays()[0]; cx = A(x0 + t / 2, y0 + t / 2); r = g.normal(0, .0011, 2)
            V = V.copy(); top = V[:, 2] > -.03; V[top, 2] += (V[top, :2] - cx) @ r + g.uniform(-.0012, .0006); m.V = [V]; d = (i + j) % 2; far = abs(cx[0]) > 10.3 or cx[1] > 13.9
            if not far: (a if d else b).put(m, c=1 + g.normal(0, .055))
    bed.put(box((-10.6, YF + .1, -.16), (10.6, 14.2, -.045))); lip = M().put(box((-10.6, YF - .02, -.07), (10.6, YF + .155, .001), .012, 2)); return a, b, bed, lip
def stage_front():
    w, tr, fl = M(), M(), M(); X = A([-10.6, 0, 0], [10.6, 0, 0])
    def run(sec, m): S = np.array(sec, float); m.put(sweep(X, np.c_[-S[:, 0] * 1.0, S[:, 1]][::-1], up=(0, 0, 1)))        # sec: (y,z)
    arc = lambda c, r, a0, a1, n=7: [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
    run(arc((YF - .03, -.045), .055, 90, 270) + [(YF + .1, -.10), (YF + .1, .0)], tr)                                       # 圆唇
    run([(YF + .1, -.09)] + arc((YF - .09, -.235), .115, 80, 10, 6)[::1] + [(YF + .015, -.26), (YF + .1, -.26)], w)
    run([(YF + .02, -.25), (YF + .02, -.47), (YF + .12, -.47), (YF + .12, -.25)], w)
    run(arc((YF - .01, -.50), .038, 90, 270) + [(YF + .1, -.538), (YF + .1, -.462)], tr); run([(YF - .035, -.535), (YF - .035, -.60), (YF + .1, -.60), (YF + .1, -.535)], w)
    run([(YF + .10, -.55), (YF + .10, -1.75), (YF + .2, -1.75), (YF + .2, -.55)], w)                                       # 里层板
    run([(YF - .05, -1.44)] + [(YF - .11, -1.50), (YF - .11, -1.8), (YF + .12, -1.8), (YF + .12, -1.44)], w); run(arc((YF - .05, -1.42), .03, 90, 270) + [(YF + .1, -1.45), (YF + .1, -1.39)], tr)
    posts = [-8.9, -5.05, 5.05, 8.9]; st = 1.01
    for a, b in ((-10.4, -9.1), (-8.7, -5.25), (-4.85, 4.85), (5.25, 8.7), (9.1, 10.4)):
        n = max(1, round((b - a) / st)); d = (b - a) / n
        for i in range(n + 1): x = a + i * d; w.put(box((x - .055, YF + .015, -1.42), (x + .055, YF + .14, -.585), .014, 1))
        for i in range(n):
            x0, x1 = a + i * d + .055, a + (i + 1) * d - .055; R = A([x0 + .05, -1.36], [x1 - .05, -1.36], [x1 - .05, -.65], [x0 + .05, -.65]); tr.put(rim(R, .016, YF + .075, 6)); xm = (x0 + x1) / 2; f = flame(.20, .46, 14, (xm, -1.24)); O = A([x0 + .12, -1.29], [x1 - .12, -1.29], [x1 - .12, -.72], [x0 + .12, -.72]); fl.put(M().put(plate(O, [f], .05), k.move((0, YF + .10, 0)))); tr.put(rim(resample(f, .03), .011, YF + .072, 6))
    for x in posts:
        w.put(box((x - .19, YF - .06, -1.40), (x + .19, YF + .14, -.60), .02, 2)); w.put(box((x - .155, YF - .085, -1.30), (x + .155, YF, -.70), .03, 1)); w.put(box((x - .22, YF - .09, -.475), (x + .22, YF + .12, -.13), .02, 2)); w.put(box((x - .24, YF - .16, -1.8), (x + .24, YF + .1, -1.42), .02, 2))
        for s in (-1, 1): tr.put(tube([(x - .10 * s, YF - .10, -.385), (x, YF - .118, -.30), (x + .10 * s, YF - .10, -.215)], .017, 8))   # 台沿柱头上一针十字绣
        tr.put(rim(A([x - .165, -.43], [x + .165, -.43], [x + .165, -.175], [x - .165, -.175]), .012, YF - .092, 6))
    return w, tr, fl

# ---------- 后厅 ----------
ULIM = 1.1                                     # 最外两面只做到 Y=2.9，再往外是侧墙
clip3 = lambda i: (-99, ULIM) if i == 3 else (-ULIM, 99) if i == -3 else (-99, 99)
def ribs(ids=range(-3, 3), z1=16.8):
    w, tr = M(), M(); z = np.r_[0, .5, 1.2, np.linspace(2.4, z1, 44)]
    for i in ids:
        a = 2 * math.pi * (i + .5) / NF; O = dirv(a); T = A(math.cos(a), -math.sin(a), 0); P = corner(i, z, .10); w.put(sweep(P, rect(.26, .34, .05), up=O)); w.put(tube(corner(i, z, .30), .085, 12, up=O))
        for s in (-1, 1): tr.put(tube(corner(i, z, .24) + T * s * .13, .034, 8, up=O))
        for zc, r, h in ((.0, .30, .55), (3.0, .23, .22), (6.95, .20, .16), (9.75, .19, .16), (12.0, .18, .15), (13.7, .17, .14)):
            p = corner(i, A(zc + h / 2), .20)[0]; prof = [(r * .9, -h / 2), (r * 1.12, -h * .36), (r * 1.12, -h * .22), (r * .86, -h * .08), (r * .86, h * .08), (r * 1.05, h * .2), (r * 1.05, h * .36), (r * .8, h / 2)] if zc else [(r * 1.25, -h / 2), (r * 1.25, -h * .1), (r * 1.1, 0), (r * 1.1, h * .12), (r * .8, h / 2)]
            (tr if zc else w).put(lathe(prof, 12 if zc else 8, -a), k.move(p))
    return w, tr
def hoops():
    w, tr = M(), M()
    for zc, sz, full in ((3.05, (.30, .24), 0), (6.95, (.17, .16), 0), (9.75, (.16, .15), 0), (12.0, (.16, .15), 1), (13.7, (.15, .14), 1), (15.2, (.14, .13), 1)):
        for sgn in ((1,) if full else (1, -1)):
            ids = [-3, -2, -1, 0, 1, 2] if full else ([0, 1, 2] if sgn > 0 else [-1, -2, -3])
            def path(z, ins): E = lambda q: on_facet(3 * q, A(ULIM * q), A(z), ins); return np.vstack(([E(-1)] if full else []) + [corner(i, A(z), ins) for i in ids] + [E(1 if full else sgn)])
            w.put(sweep(path(zc, .08 + sz[0] / 2), rect(*sz, .03), up=(0, 0, 1))); tr.put(sweep(path(zc - .05, .08 + sz[0] + .01), circle(.03, 8), up=(0, 0, 1)))
            if zc < 4: tr.put(sweep(path(zc - .22, .16), circle(.045, 8), up=(0, 0, 1)))
    ring = lathe([(1.15, -.2), (1.4, -.12), (1.4, .1), (1.1, .2), (1.0, .05), (1.0, -.1), (1.15, -.2)], 36, close=True); w.put(ring, k.move((CX, CY, 16.75))); return w, tr
def skins():
    """灯罩纸和后面的光。"""
    pa, glow = M(), M(); hw = lambda z: float(apo(z)[0]) * TAN - .3
    lan = flame_arch(.92, 3.75, 7.9, 9.55, 14); keepu = lambda u, z: float(ss(3.9, 5.2, z) * (1 - ss(10.2, 11.3, z)))
    for i in (-3, -2, -1, 1, 2, 3):
        z0, z1 = 3.2, 16.6
        if abs(i) == 1: H = [lan] + [h for h in holes_field(hw, 4.6, 11.4, keep=lambda u, z: keepu(u, z) * (0 if abs(u) < .86 and z < 10.1 else 1) * (.75 + .25 * noise1(z * .9 + u, 3)), seed=4)]
        elif abs(i) == 2: H = holes_field(hw, 4.3, 11.6, keep=lambda u, z: keepu(u, z) * (.8 + .3 * noise1(z * .7 - u * .5, 8)), seed=5 + i)
        else: H = holes_field(hw, 4.6, 11, keep=lambda u, z: keepu(u, z) * .9 * (abs(u) < ULIM - .2 or u * i < 0), seed=9)
        H += [] if abs(i) == 3 else holes_field(hw, 12.35, 13.4, (.13, .3), (.4, .5), seed=6); pa.put(facet_plate(i, z0, z1, H, .045, .10, ulim=clip3(i))); z = np.linspace(3.2, 15.5, 14); u = np.linspace(-1, 1, 5)
        G = np.stack([on_facet(i, np.clip(uu * (apo(z) * TAN - .1), *clip3(i)), z, -.30) for uu in u], 1); glow.put(k.grid(G[:, ::-1], 1.0))
    H0 = holes_field(hw, 12.35, 13.4, (.13, .3), (.4, .5), seed=6); pa.put(facet_plate(0, 11.35, 16.6, H0, .045, .10)); z = np.linspace(11.35, 15.5, 6); glow.put(k.grid(np.stack([on_facet(0, uu * (apo(z) * TAN - .1), z, -.30) for uu in np.linspace(1, -1, 5)], 1)))
    return pa, glow
def lancets():
    """两边细长的焰窗：窗框、窗棂、窗纸。"""
    w, bars, pn = M(), M(), M(); lan = flame_arch(.92, 3.75, 7.9, 9.55, 16)
    for i in (-1, 1):
        N = dirv(2 * math.pi * i / NF)
        def on(L, ins): L = np.asarray(L); return on_facet(i, L[:, 0], L[:, 1], ins)
        w.put(sweep(on(resample(lan, .15), .03), circle(.065, 8), up=-N, closed=True)); w.put(sweep(on(resample(offset(lan, .16), .2), .05), circle(.045, 8), up=-N, closed=True)); L2 = resample(lan, .15); a, b = on(L2, .02), on(L2, -.20); n = len(L2); w.put(M().add(np.vstack([a, b]), np.stack([np.arange(n), (np.arange(n) + 1) % n, (np.arange(n) + 1) % n + n, np.arange(n) + n], 1)))
        top = lambda u: np.interp(abs(u), *_archx(.92, 7.9, 9.55))
        for u in (-.23, 0, .23): z = np.linspace(3.75, top(u), 10); bars.put(tube(on(np.c_[0 * z + u, z], -.12), .017 if u else .026, 6, up=N))
        for z in np.arange(4.55, 8.9, .8): hw = .46 if z < 7.9 else _archw(z, .92, 7.9, 9.55); bars.put(tube(on(A([-hw, z], [hw, z]), -.12), .014, 6))
        pn.put(_panes(lambda u, z: on_facet(i, u, z, -.17), -.46, .46, 3.75, 9.55, .92, 7.9, 4, .8, 11 + i))
        w.put(sweep(on(A([-.68, 3.62], [.68, 3.62]), .10), rect(.16, .30, .03), up=(0, 0, 1)))
    return w, bars, pn
def _archx(w, zs, zt): R = flame_arch(w, 0, zs, zt, 40)[2:41]; o = np.argsort(R[:, 0]); return R[o, 0], R[o, 1]
def _archw(z, w, zs, zt): R = flame_arch(w, 0, zs, zt, 40)[2:41]; return float(np.interp(z, R[:, 1], R[:, 0]))
def _panes(f, u0, u1, z0, z1, w, zs, nu, dz, seed):
    """一格格的窗纸，深浅不一，有几格是后来补的。"""
    g = rng(seed); m = M(); U = np.linspace(u0, u1, nu + 1); Z = np.r_[np.arange(z0, z1, dz), z1]
    for a in range(nu):
        for b in range(len(Z) - 1):
            zz = np.linspace(Z[b], Z[b + 1], 3); lim = np.array([_archw(q, w, zs, z1) if q > zs else w / 2 for q in zz]); l, r = np.clip(np.full(3, U[a]), -lim, lim), np.clip(np.full(3, U[a + 1]), -lim, lim)
            if (r - l).max() < .01: continue
            t = 1 + g.normal(0, .05) - (.16 if g.random() < .09 else 0); X = np.stack([f(r, zz), f(l, zz)], 1); m.put(k.grid(X, t))
    return m
def wainscot():
    """墙裙：焰形壁龛，里头是黑的。"""
    w, dark = M(), M()
    for i in (-3, -2, -1, 1, 2, 3):
        N = dirv(2 * math.pi * i / NF); hw = AP * TAN - .1; ns = (0,) if abs(i) == 1 else (-1.25, 0, 1.25) if abs(i) == 2 else (); hs = [resample(flame_arch(.95 if abs(i) == 1 else .8, .32, 1.35, 2.35, 12, c), .12) for c in ns]
        w.put(facet_plate(i, 0, 2.95, hs, .10, .5, inset=.02, ulim=clip3(i)))
        for h in hs:
            on = lambda L, ins: on_facet(i, np.asarray(L)[:, 0], np.asarray(L)[:, 1], ins); w.put(sweep(on(h, .09), circle(.045, 8), up=-N, closed=True)); a, b = on(h, .0), on(h, -.42); n = len(h); w.put(M().add(np.vstack([a, b]), np.stack([np.arange(n), (np.arange(n) + 1) % n, (np.arange(n) + 1) % n + n, np.arange(n) + n], 1))); V, T = k.tri2d(h); dark.add(on(V, -.42), T)
        for z, s in ((.28, .05), (2.62, .035)): w.put(sweep(on_facet(i, np.clip(A(-hw, hw), *clip3(i)), A(z, z), .09), circle(s, 8), up=(0, 0, 1)))
    return w, dark
def great_window():
    """后墙大窗：三朵大焰、四扇长格、一根根细棂。"""
    st, tr, bars, pn = M(), M(), M(), M(); W, z0, zs, zt = 2.9, .62, 7.55, 10.95; O = flame_arch(W, z0, zs, zt, 26); y0 = 13.42
    wall = A([-2.5, 0], [2.5, 0], [2.5, 12.2], [-2.5, 12.2]); st.put(plate(wall, [resample(O, .15)], .42, .25, 22), k.move((0, y0 + .21, 0)))
    for d, r, y in ((-.02, .10, y0 - .01), (.17, .055, y0 - .03), (.40, .075, y0 - .02)): L = resample(offset(flame_arch(W, z0 - .05, zs, zt, 26), d), .14); L = L[L[:, 1] > z0 - .2]; st.put(rim(L, r, y, 10))
    Lh = lambda c, w, a, b: resample(flame_arch(w, z0 + .14, a, b, 12, c), .1); H = []
    for s in (-1, 1): H += [Lh(s * .385, .56, 6.55, 7.75), Lh(s * 1.045, .52, 6.15, 7.2)]
    H += [flame(.74, 2.15, 16, (0, 8.15)), flame(.40, 1.35, 14, (.60, 7.78), -.10), flame(.40, 1.35, 14, (-.60, 7.78), .10), flame(.24, .74, 11, (1.06, 7.36), -.10), flame(.24, .74, 11, (-1.06, 7.36), .10), flame(.17, .50, 10, (.27, 7.93), .05), flame(.17, .50, 10, (-.27, 7.93), -.05)]
    y1 = y0 + .30; tr.put(plate(resample(offset(O, .03), .15), [resample(h, .06) for h in H], .13), k.move((0, y1, 0)))
    for h in H: tr.put(rim(resample(h, .07), .030, y1 - .07, 8))
    tr.put(tube([(0, y1 - .09, z0), (0, y1 - .09, 8.1)], .055, 10)); [tr.put(tube([(s * .72, y1 - .08, z0), (s * .72, y1 - .08, 7.5)], .036, 8)) for s in (-1, 1)]
    for c, w, a, b in ((.385, .56, 6.55, 7.75), (-.385, .56, 6.55, 7.75), (1.045, .52, 6.15, 7.2), (-1.045, .52, 6.15, 7.2)):
        for q in (-.25, 0, .25): u = q * w; top = float(np.interp(abs(u), *_archx(w, a, b))); bars.put(tube([(c + u, y1 + .02, z0 + .1), (c + u, y1 + .02, top)], .0125, 6))
        for z in np.arange(z0 + 1.0, b - .3, 1.0): h = w / 2 if z < a else _archw(z, w, a, b); bars.put(box((c - h, y1 + .0, z - .02), (c + h, y1 + .035, z + .02)))
    pn.put(_panes(lambda u, z: np.c_[u, np.full(len(u), y1 + .10), z], -1.45, 1.45, z0, zt, W, zs, 8, .5, 3)); st.put(box((-1.95, y0 - .34, .34), (1.95, y0 + .4, .60), .04, 2)); st.put(box((-1.8, y0 - .22, 0), (1.8, y0 + .4, .36), .03, 1)); return st, tr, bars, pn

# ---------- 台口柱和台口的骨 ----------
def prosc(s=1):
    w, tr = M(), M(); c = A(8.52, 2.72, 0); z = np.linspace(.6, 12.6, 14); w.put(tube(np.c_[0 * z + c[0], 0 * z + c[1], z], .27, 16))
    for a in np.arange(8) * math.pi / 4 + .39: p = c + A(.31 * math.cos(a), .31 * math.sin(a), 0); (tr if int(round(a / .785)) % 2 else w).put(tube(np.c_[0 * z + p[0], 0 * z + p[1], z], .062 if int(round(a / .785)) % 2 else .085, 8))
    w.put(lathe([(.66, 0), (.66, .26), (.62, .32), (.56, .34), (.56, .46), (.60, .52), (.60, .60), (.50, .70), (.44, .80), (.42, .84)], 8, math.pi / 8), k.move(c))
    for zc, r, h in ((3.95, .47, .5), (4.72, .44, .16), (7.9, .46, .42), (1.5, .43, .12)): w.put(lathe([(r * .86, -h / 2), (r * 1.08, -h * .40), (r * 1.08, -h * .28), (r * .92, -h * .18), (r * .92, h * .18), (r * 1.12, h * .30), (r * 1.12, h * .42), (r * .86, h / 2)], 16), k.move(c + [0, 0, zc]))
    # 台口的骨：柱头分出几根往台心弯
    fans = [([(8.35, 2.72, 7.9), (8.0, 2.75, 9.3), (6.9, 2.85, 10.8), (5.2, 2.95, 11.9), (3.2, 3.0, 12.6)], .13), ([(8.4, 2.72, 8.1), (8.2, 2.8, 9.8), (7.5, 2.9, 11.2), (6.6, 3.0, 12.6)], .09), ([(8.3, 2.6, 7.8), (7.7, 2.62, 8.6), (6.5, 2.7, 9.6), (5.0, 2.8, 10.6), (3.4, 2.85, 11.7), (2.2, 2.9, 12.6)], .075)]
    for P, r in fans: Q = curve(P, 40); w.put(tube(Q, r * np.linspace(1.1, .85, 40), 10, up=(0, 1, 0))); tr.put(tube(Q + [0, -r * 1.02, 0], r * .34, 6, up=(0, 1, 0)))
    a, b = curve(fans[0][0], 40), curve(fans[2][0], 40)
    for i in (10, 16, 22, 28, 34): w.put(tube([a[i], (a[i] + b[i]) / 2 + [0, -.03, .02], b[i]], .035, 6, up=(0, 1, 0))); tr.put(lathe([(.0, -.09), (.07, -.05), (.08, 0), (.07, .05), (0, .09)], 10), k.move(b[i] + [0, -.05, 0]))
    return w, tr

# ---------- 两侧：门和灯罩包厢（右边一份，左边镜像） ----------
B0, F0 = A(8.66, 2.45, 0), A(9.10, -2.62, 0)
def side_frame(): es = unit(F0 - B0); n = A(es[1], -es[0], 0); return k.frame(B0, es, -n, A(0, 0, 1)), es, n, np.linalg.norm(F0 - B0)
GATE = dict(w=2.25, zs=2.35, zt=4.05)
def side():
    w, tr, bars, lock, dark = M(), M(), M(), M(), M(); xf, _, n, L = side_frame(); c = 2.46; g = GATE; ar = flame_arch(g['w'], 0, g['zs'], g['zt'], 24, c); top = 4.42
    O = np.vstack([[[0, 0], ar[0]], ar[2:][::-1], [ar[1], [L, 0], [L, top], [0, top]]])
    w.put(plate(resample(O, .22), (), .34, .3, 22), lambda V: xf(np.asarray(V) + [0, .17, 0]))
    for d, r, y in ((0, .085, -.02), (.17, .05, -.03), (.30, .07, -.02)):
        Q = offset(ar, d); Q = resample(np.vstack([Q[1:2], Q[2:], Q[:1]]), .12, False); Q[:, 1] = np.maximum(Q[:, 1], 0); (tr if r == .05 else w).put(sweep(xf(np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]]), circle(r, 9), up=n))
    xs, zs = _archx(g['w'], g['zs'], g['zt'])
    for u in np.linspace(-.5, .5, 9)[1:-1] * g['w']:
        zt = float(np.interp(abs(u), xs, zs)) - .02; bars.put(tube(xf(A([c + u, .16, 0], [c + u, .16, zt / 2], [c + u, .16, zt])), .026, 8, up=n)); bars.put(lathe([(.026, -.10), (.05, -.05), (.05, .0), (.026, .05)], 8), k.move(xf(A([c + u, .16, 1.9]))[0]))
    for z in (.22, 1.15, 1.9, 2.75): h = g['w'] / 2 if z < g['zs'] else _archw(z, g['w'], g['zs'], g['zt']); bars.put(sweep(xf(A([c - h, .16, z], [c + h, .16, z])), rect(.035, .075, .008, 1), up=(0, 0, 1)))
    a = np.arange(28) * 2 * np.pi / 28; disk = np.stack([.21 * np.cos(a) + c, .21 * np.sin(a) + 1.52], 1); lock.put(plate(disk, [flame(.10, .24, 12, (c, 1.41))], .05), lambda V: xf(np.asarray(V) + [0, .11, 0])); lock.put(M().put(rim(disk, .022, .085, 8), xf)); lock.put(M().put(rim(flame(.12, .27, 12, (c, 1.395)), .010, .08, 6), xf))
    V, T = k.tri2d(resample(ar, .2)); dark.add(xf(np.c_[V[:, 0], np.full(len(V), 1.5), V[:, 1]]), T[:, ::-1]); q = np.vstack([ar[1:2], ar[2:], ar[:1]]); m = len(q); dark.add(xf(np.vstack([np.c_[q[:, 0], np.full(m, .34), q[:, 1]], np.c_[q[:, 0], np.full(m, 1.5), q[:, 1]]])), np.stack([np.arange(m - 1), np.arange(m - 1) + m, np.arange(m - 1) + m + 1, np.arange(m - 1) + 1], 1))
    # 门楣和上头的墙
    P = xf(A([-.05, -.09, 4.56], [L + .05, -.09, 4.56])); w.put(sweep(P, rect(.40, .30, .04), up=(0, 0, 1))); tr.put(sweep(P + n * .22 + [0, 0, .03], circle(.05, 8), up=(0, 0, 1))); tr.put(sweep(P + n * .16 + [0, 0, -.2], circle(.03, 8), up=(0, 0, 1))); w.put(plate(A([0, 4.6], [L, 4.6], [L, 12], [0, 12]), (), .2), lambda V: xf(np.asarray(V) + [0, .12, 0]))
    for u in (.0, 1.05, 3.85, L): w.put(tube(xf(A([u, -.02, 4.7], [u, -.02, 12])), .07, 8, up=n))
    for u in (.02, L - .02): w.put(tube(xf(A([u, -.06, 0], [u, -.06, 4.5])), .13, 12, up=n)); w.put(lathe([(.24, 0), (.24, .3), (.2, .36), (.2, .5), (.14, .62)], 8), k.move(xf(A([u, -.06, 0]))[0]))
    return w, tr, bars, lock, dark
LC, LN = (9.02, .10), 8
LRZ = [(4.72, .55), (5.0, .80), (5.45, .99), (6.2, 1.06), (6.9, 1.02), (7.5, .92), (7.95, .80)]
lap = lambda z: 1.36 * lerpk(np.atleast_1d(np.asarray(z, float)), LRZ)
def lantern():
    """门上头的包厢，做成一只挂在墙上的大灯罩。"""
    w, tr, pa, glow, ev = M(), M(), M(), M(), M(); z = np.linspace(4.72, 7.95, 22); tn = math.tan(math.pi / LN); kw = dict(c=LC, ap=lap, n=LN)
    for i in range(LN):
        O = dirv(2 * math.pi * (i + .5) / LN); w.put(sweep(corner(i, z, -.02, **kw), rect(.09, .13, .025), up=O)); tr.put(tube(corner(i, z, -.10, **kw), .024, 6, up=O))
    for zc, a, b in ((4.95, .15, .10), (5.55, .10, .08), (7.35, .10, .08), (7.95, .16, .10)): P = np.vstack([corner(i, A(zc), -.05, **kw) for i in range(LN)]); w.put(sweep(P, rect(a, b, .02), up=(0, 0, 1), closed=True))
    hw = lambda z: float(lap(z)[0]) * tn - .06
    for i in range(LN):
        H = holes_field(hw, 5.72, 7.1, (.125, .30), (.27, .40), keep=lambda u, z: .95, seed=20 + i, n=8); pa.put(facet_plate(i, 4.9, 7.9, H, .02, .03, gap=.04, nz=14, **kw)); q = np.linspace(5.0, 7.8, 8); glow.put(k.grid(np.stack([on_facet(i, uu * (lap(q) * tn - .12), q, .16, **kw) for uu in (1, 0, -1)], 1)))
    # 褶边罩檐：一圈往外撇的瓣，檐口一道道短褶
    nseg = 64; a = np.arange(nseg) * 2 * np.pi / nseg; prof = [(8.62, .42, 0), (8.45, .62, .01), (8.25, .92, .02), (8.05, 1.32, .035), (7.93, 1.66, .05), (7.80, 1.74, .06), (7.70, 1.72, .065)]; E = np.array([[[LC[0] + (r + e * math.cos(8 * b * 2)) * math.sin(b), LC[1] + (r + e * math.cos(8 * b * 2)) * math.cos(b), zz - (.055 * abs(math.sin(8 * b)) if zz < 7.75 else 0)] for b in np.r_[a, a[:1]]] for zz, r, e in prof]); ev.put(k.grid(E))
    for i in range(16): b = math.pi * i / 8; P = np.array([[LC[0] + (r + e + .015) * math.sin(b), LC[1] + (r + e + .015) * math.cos(b), zz] for zz, r, e in prof]); w.put(tube(P, .022, 6))
    w.put(lathe([(.46, 8.55), (.5, 8.66), (.40, 8.76), (.22, 8.86), (.16, 9.1), (.24, 9.2), (.12, 9.34), (.05, 9.7), (.0, 9.9)], 16), k.move((*LC, 0))); w.put(lathe([(.0, 3.92), (.05, 3.98), (.10, 4.1), (.06, 4.2), (.16, 4.3), (.42, 4.5), (.80, 4.74), (.84, 4.82)], 16), k.move((LC[0] - .30, LC[1], 0))); return w, tr, pa, glow, ev
