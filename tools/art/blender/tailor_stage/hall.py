"""后厅：很深的一条大殿。截面就是一朵烛焰，一道道灯骨往里退，尽头一扇通高的大窗。
每个开间都一样，只做一份，沿 Y 摆过去；左边是右边的镜像。"""
import math, numpy as np
import kit as k
from kit import M, A, ss, noise1, rng, unit, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, curve, offset, resample
Y0, BAY, NB = 9.0, 6.2, 6                      # 第一道骨在哪、开间多深、几间
YE = Y0 + BAY * NB                             # 尽头的墙（46.2）
RIBS = [Y0 + BAY * i for i in range(NB)]       # 灯骨的位置（最后一道贴在尽头墙上，另算）
_P = curve(A((11.2, 0), (11.9, 5), (12.3, 10), (12.0, 15), (10.9, 20), (9.0, 24.5), (6.5, 28.6), (3.9, 32.0), (1.8, 34.8), (0, 38.6)), step=.2)
_S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_P, axis=0), axis=1))]; SMAX = float(_S[-1]); _T = unit(np.gradient(_P, axis=0)); _N = np.stack([-_T[:, 1], _T[:, 0]], 1)
at_z = lambda z: np.interp(z, _P[:, 1], _S)    # 高度 → 沿墙的长度
half = lambda z: np.interp(z, _P[:, 1], _P[:, 0])
def on(y, s, inset=0.0):
    """右墙上的点：y 进深，s 沿墙从地面往上量的长度，inset 往里（朝殿心）收多少。"""
    y, s = np.broadcast_arrays(np.asarray(y, float), np.asarray(s, float)); f = lambda Q: np.interp(s, _S, Q); return np.stack([f(_P[:, 0]) + inset * f(_N[:, 0]), y, f(_P[:, 1]) + inset * f(_N[:, 1])], -1)
nrm = lambda s: np.stack([np.interp(s, _S, _N[:, 0]), 0 * np.asarray(s, float), np.interp(s, _S, _N[:, 1])], -1)
def _test(V): return len(V) == 4 and abs(np.linalg.det(V[1:] - V[0])) > .99     # M.put 用来测翻面的四个点
def bay(V):
    """开间里的平面图 (u, 厚度, s) → 右墙。u 从里往外量，0..BAY；厚度 + 是往墙外。"""
    V = np.asarray(V, float)
    if _test(V): return V
    P = on(BAY - V[:, 0], V[:, 2]); return P - nrm(V[:, 2]) * V[:, 1:2]
def archx(w, zs, zt): R = flame_arch(w, 0, zs, zt, 40)[2:41]; o = np.argsort(R[:, 0]); return R[o, 0], R[o, 1]
def archw(z, w, zs, zt): R = flame_arch(w, 0, zs, zt, 40)[2:41]; return np.where(np.asarray(z) < zs, w / 2, np.interp(z, R[:, 1], R[:, 0]))
def panes(u0, u1, z0, zt, w, zs, nu, dz, seed, c=0.0):
    """一格格的窗纸，深浅不一。平面在 (x,z)，朝 -y。"""
    g = rng(seed); m = M(); U = np.linspace(u0, u1, nu + 1); Z = np.r_[np.arange(z0, zt, dz), zt]
    for a in range(nu):
        for b in range(len(Z) - 1):
            zz = np.linspace(Z[b], Z[b + 1], 4 if Z[b + 1] > zs else 2); lim = archw(zz, w, zs, zt); l, r = np.clip(U[a], -lim, lim), np.clip(U[a + 1], -lim, lim)
            if np.max(r - l) < .01: continue
            m.put(k.grid(np.stack([np.c_[l + c, 0 * zz, zz], np.c_[r + c, 0 * zz, zz]], 1)), c=1 + g.normal(0, .06) - (.18 if g.random() < .08 else 0))
    return m
def bars(w, z0, zs, zt, n, dz, r=.03, c=0.0, y=0.0):
    """一扇长格里的细棂：n 根竖的，隔 dz 一根横的。"""
    m = M(); xs, zz = archx(w, zs, zt)
    for q in (np.arange(1, n + 1) / (n + 1) - .5) * w: top = float(np.interp(abs(q), xs, zz)); m.put(tube([(c + q, y, z0), (c + q, y, top)], r, 6))
    for z in np.arange(z0 + dz, zt - .3 * (zt - zs), dz): h = float(archw(z, w, zs, zt)); m.put(box((c - h, y - r, z - r * 1.3), (c + h, y + r, z + r * 1.3)))
    return m
def holes(u0, u1, s0, s1, size=(.30, .74), step=(.78, 1.12), seed=0, n=8, keep=None):
    """错开排的一片烛焰孔。"""
    g = rng(seed); out = []; s = s0; r = 0
    while s + size[1] < s1:
        for u in np.arange(u0 + size[0] * .7 + (step[0] / 2 if r % 2 else 0), u1 - size[0] * .7 + 1e-6, step[0]):
            q = .92 + .14 * g.random() if keep is None else keep(u, s) * (.94 + .12 * g.random())
            if q > .4: out.append(flame(size[0] * q, size[1] * q, n, (u, s)))
        s += step[1]; r += 1
    return out
CORN, H2, H3, H4 = 4.6, 17.6, 22.6, 27.6       # 墙裙上的大线脚、往上三道环箍（高度）
LAN = dict(w=1.9, z0=5.8, zs=13.4, zt=16.6)    # 开间里的长窗
def rib():
    """一道灯骨（右半边，y=0 处）：一根粗骨，前头抱一根圆的，两边各两根细的；脚下八角座，过环箍的地方包一节。"""
    w, tr = M(), M(); s = np.r_[0, 1, np.linspace(2.5, SMAX - .15, 46)]; N = nrm(s); up = N; w.put(sweep(on(0, s, .34), rect(.78, .86, .12), up=up)); w.put(tube(on(0, s, .84), .23, 12, up=up))
    for q in (-1, 1): w.put(tube(on(q * .40, s, .56), .125, 9, up=up)); tr.put(tube(on(q * .53, s, .26), .075, 7, up=up))
    ring = lambda r, h: [(r * .84, -h / 2), (r * 1.06, -h * .38), (r * 1.06, -h * .22), (r * .9, -h * .1), (r * .9, h * .1), (r * 1.12, h * .24), (r * 1.12, h * .4), (r * .84, h / 2)]
    for z, r, h in ((CORN + .1, .80, .8), (H2, .68, .5), (H3, .64, .46), (H4, .60, .42)):
        q = float(at_z(z)); p = on(0, q, .45); n = nrm(q); t = np.cross(n, A(0, 1, 0)); t = t * np.sign(t[2]); tr.put(lathe(ring(r, h), 12, math.pi / 12), k.frame(p, np.cross(A(0, 1, 0), t), A(0, 1, 0), t))
    w.put(lathe([(1.18, 0), (1.18, .50), (1.08, .58), (1.02, .62), (1.02, .92), (1.08, 1.0), (1.08, 1.10), (.92, 1.24), (.86, 1.36), (.80, 1.42)], 8, math.pi / 8), k.move(on(0, 0, .45))); return w, tr
def ridge():
    """脊上的灯花：每道骨收头处挂下来一个坠子。"""
    return M().put(lathe([(0, -2.6), (.10, -2.4), (.22, -2.0), (.12, -1.7), (.20, -1.5), (.50, -1.1), (.62, -.7), (.42, -.4), (.55, -.2), (.55, .1), (.3, .3)], 12), k.move((0, 0, 37.6)))
def spine():
    """屋脊：一根通长的脊骨，两边的灯罩纸都收在它上头。"""
    m = M(); m.put(box((-.46, Y0 - .4, 37.72), (.46, YE + .1, 38.55), .07)); [m.put(tube([(x, Y0 - .4, z), (x, YE + .1, z)], r, 10)) for x, z, r in ((0, 37.70, .19), (-.40, 37.70, .09), (.40, 37.70, .09))]; return m
def bay_parts():
    """一个开间（右边，y 从 0 到 BAY）：墙裙、灯罩纸、长窗、环箍。"""
    w, tr, pa, br, pn, gl, dk = (M() for _ in range(7)); e = .46; sc = float(at_z(CORN)); a = lambda z: float(at_z(z)); L = LAN; lan = flame_arch(L['w'], a(L['z0']), a(L['zs']), a(L['zt']), 14, BAY / 2)
    ns = [resample(flame_arch(1.28, .75, 2.35, 3.75, 10, BAY / 2 + q), .2) for q in (-1.72, 0, 1.72)]; w.put(plate(resample(A([e, 0], [BAY - e, 0], [BAY - e, sc], [e, sc]), .8), ns, .24, .8, 22), bay)                 # 墙裙三个焰龛
    for h in ns: tr.put(M().put(rim(h, .075, -.13, 7)), bay); V, T = k.tri2d(h); dk.add(bay(np.c_[V[:, 0], np.full(len(V), .55), V[:, 1]]), T); n = len(h); w.put(M().add(bay(np.vstack([np.c_[h[:, 0], np.full(n, .1), h[:, 1]], np.c_[h[:, 0], np.full(n, .55), h[:, 1]]])), np.stack([np.arange(n), np.arange(n) + n, (np.arange(n) + 1) % n + n, (np.arange(n) + 1) % n], 1)))
    for q in (-2.58, -.86, .86, 2.58): x = BAY / 2 + q; w.put(M().put(tube([(x, -.20, .62), (x, -.20, 2.35)], .085, 8)), bay); tr.put(M().put(lathe([(.09, 0), (.16, .10), (.17, .18), (.10, .22)], 8), k.move((x, -.20, 2.35))), bay); w.put(M().put(box((x - .17, -.34, .0), (x + .17, -.06, .62), .03)), bay)
    y = np.linspace(0, BAY, 3)
    for z, sz, r in ((CORN, (.62, .46), .10), (H2, (.42, .36), .08), (H3, (.38, .32), .07), (H4, (.34, .30), .07)): q = a(z); n = nrm(q); w.put(sweep(on(y, q, .26), rect(*sz, .06), up=n)); tr.put(tube(on(y, q - sz[0] * .62, .22), r, 8, up=n)); tr.put(tube(on(y, q, .26 + sz[1] / 2 + .02), r * .8, 8, up=n))
    tr.put(tube(on(y, .42, .16), .10, 8, up=(-1, 0, 0)))
    H = [resample(lan, .5)] + holes(e, 1.75, a(6.4), a(16.2), seed=1) + holes(BAY - 1.75, BAY - e, a(6.4), a(16.2), seed=2) + holes(e, BAY - e, a(H2) + .7, a(H3) - .3, seed=3) + holes(e, BAY - e, a(H3) + .7, a(H4) - .3, seed=4); pa.put(plate(resample(A([e, sc], [BAY - e, sc], [BAY - e, SMAX - .3], [e, SMAX - .3]), .9), H, .10, 1.2, 20), bay)
    for d, r, yy, m in ((.0, .13, -.06, w), (.34, .085, -.09, tr), (.62, .11, -.06, w)): Q = offset(lan, d); m.put(M().put(rim(resample(Q, .45), r, yy, 8)), bay)
    br.put(M().put(bars(L['w'], a(L['z0']), a(L['zs']), a(L['zt']), 3, 1.25, .035, BAY / 2, .12)), bay); pn.put(M().put(panes(-L['w'] / 2, L['w'] / 2, a(L['z0']), a(L['zt']), L['w'], a(L['zs']), 4, 1.25, 5, BAY / 2), k.move((0, .24, 0))), bay)
    S = np.linspace(sc - .1, SMAX, 18); gl.put(k.grid(np.stack([on(q, S, -.55) for q in (BAY, 0)], 1)))                                                      # 整面墙背后一层光：斜着看，窗边和焰孔里也不会漏出黑
    return w, tr, pa, br, pn, gl, dk
# ---------- 尽头的墙 ----------
GW = dict(w=5.7, z0=.42, zs=21.6, zt=30.6)     # 大窗：落地，高是宽的五倍多，底下当中一对门扇
SW = dict(w=1.75, z0=5.7, zs=20.2, zt=23.8, x=7.95)     # 两边的长窗：高是宽的十倍
DTOP = 5.55                                    # 大窗底下那对门有多高
def doors():
    """大窗底下当中的两扇门，能开：{名字: ([(网格, 材质)], 合页在地上的点, 门扇从合页往外的方向)}。"""
    P = {}; y1 = YE + 1.55
    for q, n in ((-1, '左'), (1, '右')):
        w, tr, br, pn = M(), M(), M(), M(); a, b = sorted((q * .025, q * 1.33)); m = (a + b) / 2; R = A([a + .06, .50], [b - .06, .50], [b - .06, DTOP - .06], [a + .06, DTOP - .06]); w.put(rim(R, .10, y1 - .14, sec=rect(.15, .16, .03)))                              # 厚框、中档、下半截的焰板、拉手
        w.put(box((a, y1 - .22, 2.05), (b, y1 - .06, 2.25), .03)); w.put(box((a, y1 - .16, .50), (b, y1 - .08, 2.1), .02)); tr.put(rim(resample(flame(.70, 1.25, 14, (m, .66)), .12), .035, y1 - .18, 6)); tr.put(rim(resample(flame_arch(.95, 2.5, 4.2, 5.2, 12, m), .2), .04, y1 - .16, 6))
        x = q * .15; tr.put(tube([(x, y1 - .22, 2.45), (x, y1 - .33, 2.55), (x, y1 - .33, 3.15), (x, y1 - .22, 3.25)], .035, 7, up=(1, 0, 0)))
        for z in (.95, 2.9, 4.9): tr.put(tube([(q * 1.33, y1 - .24, z - .14), (q * 1.33, y1 - .24, z + .14)], .045, 8))                                                                                             # 合页
        for u in (.25, .5, .75): br.put(tube([(a + (b - a) * u, y1 - .10, 2.2), (a + (b - a) * u, y1 - .10, DTOP - .1)], .028, 6))
        for z in (3.05, 3.9, 4.75): br.put(box((a + .1, y1 - .125, z - .03), (b - .1, y1 - .075, z + .03)))
        pn.put(k.grid(np.stack([A([a + .1, y1 - .02, 2.2], [b - .1, y1 - .02, 2.2]), A([a + .1, y1 - .02, DTOP - .1], [b - .1, y1 - .02, DTOP - .1])])[:, ::-1][::-1])); P['大窗门扇_' + n] = ([(w, '厅骨'), (tr, '厅线脚'), (br, '窗棂'), (pn, '窗纸')], A(q * 1.33, y1 - .24, 0), A(-q, 0, 0))
    return P
def end_wall():
    """尽头：一扇通高大窗，两边各一扇长窗；底下一圈墙裙和两个门洞。"""
    w, tr, st, br, pn, gl, dk, pa = (M() for _ in range(8)); z = np.r_[np.linspace(0, 37.5, 60)]; O = np.vstack([np.c_[half(z), z], [[0, 38.6]], np.c_[-half(z), z][::-1]]); G = GW; S = SW; big = [flame_arch(G['w'] + 2 * d, G['z0'] - .25 * d, G['zs'], G['zt'] + 1.5 * d, 26) for d in (0, .42, .84, 1.30)]
    side = [flame_arch(S['w'] + 2 * d, S['z0'], S['zs'], S['zt'] + 1.2 * d, 14, q * S['x']) for q in (-1, 1) for d in (0, .36)]; door = [flame_arch(2.5, 0, 2.6, 4.0, 12, q * S['x']) for q in (-1, 1)]; hf = lambda u, zz: 1.0 if abs(u) > archw(zz, G['w'] + 3.6, G['zs'], G['zt'] + 2.4) + .3 and abs(u) < half(zz + .8) - 1.3 else 0
    H = [h for q in (-1, 1) for h in holes(q * 7.4 - 4.2, q * 7.4 + 4.2, 24.6, 32.0, seed=11, keep=hf)]; front = plate(resample(O, .8), [resample(big[3], .7), resample(side[1], .5), resample(side[3], .5)] + [resample(d, .4) for d in door] + H, .30, 1.6, 20); pa.put(front, k.move((0, YE, 0)))
    for j, (h, th) in enumerate(((big[2], .4), (big[1], .4), (big[0], .4))): fr = plate(resample(offset(big[3 - j], .15), .8), [resample(h, .6)], th, None); st.put(fr, k.move((0, YE + .30 + .42 * j, 0)))                # 一层层往里收的窗框
    for j, (h, r) in enumerate(((big[3], .20), (big[2], .16), (big[1], .16), (big[0], .15))): Q = resample(h, .45); w.put(rim(Q, r, YE - .16 + .42 * j, 10)); tr.put(rim(resample(offset(h, .27), .5), .07, YE - .17 + .42 * j, 7))
    for j in (1, 3): w.put(rim(resample(side[j], .4), .13, YE - .16, 9)); tr.put(rim(resample(offset(side[j], .24), .4), .06, YE - .16, 7)); st.put(plate(resample(offset(side[j], .1), .5), [resample(side[j - 1], .4)], .4), k.move((0, YE + .3, 0))); w.put(rim(resample(side[j - 1], .4), .10, YE + .10, 8))
    for q, d in zip((-1, 1), door): tr.put(rim(resample(d, .3), .10, YE - .16, 8)); w.put(rim(resample(offset(d, .3), .4), .13, YE - .14, 8)); V, T = k.tri2d(resample(d, .5)); dk.add(np.c_[V[:, 0], np.full(len(V), YE + 1.4), V[:, 1]], T); n = len(d); w.put(M().add(np.vstack([np.c_[d[:, 0], np.full(n, YE), d[:, 1]], np.c_[d[:, 0], np.full(n, YE + 1.4), d[:, 1]]]), np.stack([np.arange(n), np.arange(n) + n, (np.arange(n) + 1) % n + n, (np.arange(n) + 1) % n], 1)))
    # 大窗的花格：底下四扇长格，竖棂当蜡烛，每根顶上托一朵焰，越往上越收成一整朵
    lights = [(q * .73, 1.19, 13.6, 16.8) for q in (-1, 1)] + [(q * 2.10, 1.16, 12.2, 15.2) for q in (-1, 1)]; y1 = YE + 1.55; Lh = [resample(flame_arch(b, G['z0'] + .3, zs, zt, 14, c), .3) for c, b, zs, zt in lights]
    FL = [(2.02, 8.2, 0, 18.9, 0)] + [(b, hh, q * x, z0, q * e) for q in (-1, 1) for b, hh, x, z0, e in ((1.02, 5.3, 1.42, 16.9, .02), (.66, 3.5, 2.36, 15.75, 0), (.42, 1.75, .60, 17.25, -.02), (.56, 3.2, 2.12, 20.95, -.06), (.56, 3.2, 1.25, 23.2, -.09), (.34, 1.5, 1.95, 24.55, -.14), (.36, 1.35, .50, 27.0, -.10))] + [(.46, 1.5, 0, 27.95, 0)]; fl = [flame(b, hh, 16, (x, z0), e) for b, hh, x, z0, e in FL]
    st.put(plate(resample(offset(big[0], .06), .5), [resample(q, .2) for q in Lh + fl], .30), k.move((0, y1, 0)))
    for q in Lh: w.put(rim(resample(q, .4), .065, y1 - .16, 7))
    for q in fl: tr.put(rim(resample(q, .22), .07, y1 - .16, 7))
    for b, hh, x, z0, e in FL[:2] + FL[8:9]: br.put(rim(resample(flame(b * .52, hh * .62, 14, (x, z0 + hh * .09), e), .25), .045, y1 + .02, 6)); br.put(tube([(x, y1 + .02, z0 + .02), (x, y1 + .02, z0 + hh * .09)], .045, 6))        # 焰里套焰
    cup = lambda x, z, r: tr.put(lathe([(r * .9, -.42), (r * 1.25, -.34), (r * 1.05, -.24), (r * 1.6, -.06), (r * 1.7, .03), (r * 1.1, .07)], 12), k.move((x, y1 - .21, z)))
    for x, r, zc, z2 in ((0, .14, 13.6, 18.9), (-1.42, .10, 12.4, 16.9), (1.42, .10, 12.4, 16.9)): w.put(tube([(x, y1 - .21, G['z0']), (x, y1 - .21, z2 - .1)], r, 10)); cup(x, zc, r); cup(x, z2, r)
    for c, b, zs, zt in lights: br.put(bars(b, DTOP + .16 if abs(c) < 1 else G['z0'] + .3, zs, zt, 3, 1.9, .035, c, y1 + .05))
    for a, b, z0, n, s in ((-G['w'] / 2, -1.36, G['z0'], 3, 3), (1.36, G['w'] / 2, G['z0'], 3, 4), (-1.36, 1.36, DTOP + .08, 4, 5)): pn.put(panes(a, b, z0, G['zt'], G['w'], G['zs'], n, .95, s), k.move((0, y1 + .26, 0)))
    for x0, x1, z0, z1, yy in ((-3.7, 3.7, .2, 31.6, YE + 2.7), (-9.2, -6.7, 5.0, 24.6, YE + 1.35), (6.7, 9.2, 5.0, 24.6, YE + 1.35)): gl.put(k.grid(A([[x0, yy, z0], [x1, yy, z0]], [[x0, yy, z1], [x1, yy, z1]])))      # 窗外的光
    # 两边长窗：两扇格，顶上一朵焰
    for q in (-1, 1):
        x = q * S['x']; L2 = [flame_arch(.72, S['z0'] + .25, 18.6, 20.5, 10, x + e * .42) for e in (-1, 1)]; f = [flame(.58, 2.0, 12, (x, 20.4))]; st.put(plate(resample(offset(flame_arch(S['w'], S['z0'], S['zs'], S['zt'], 14, x), .05), .4), [resample(h, .25) for h in L2 + f], .20), k.move((0, YE + .62, 0)))
        for h in L2 + f: tr.put(rim(resample(h, .3), .05, YE + .50, 6))
        for e in (-1, 1): br.put(bars(.72, S['z0'] + .25, 18.6, 20.5, 1, 1.5, .03, x + e * .42, YE + .66))
        pn.put(panes(-S['w'] / 2, S['w'] / 2, S['z0'], S['zt'], S['w'], S['zs'], 4, .75, 7 + q, x), k.move((0, YE + .84, 0))); w.put(box((x - 1.55, YE - .55, S['z0'] - .45), (x + 1.55, YE + .3, S['z0'] - .05), .08))
    for j, (e, z1) in enumerate(((1.5, .14), (.95, .28), (.4, .42))): w.put(box((-4.0 + .25 * j, YE - e, 0), (4.0 - .25 * j, YE + 1.9, z1), .03))                                                    # 三级台阶
    w.put(box((-1.36, y1 - .26, DTOP), (1.36, y1 + .02, DTOP + .16), .03)); tr.put(tube([(-1.36, y1 - .28, DTOP + .08), (1.36, y1 - .28, DTOP + .08)], .035, 7))                                    # 门楣：底下是能开的两扇门，见 doors()
    for q in (-1, 1):                                                                                   # 大窗两边通高的束柱、墙裙线脚
        x = q * 5.25; X = [(x, YE - .12, 0), (x, YE - .12, 25.6)]; w.put(tube(X, .34, 12)); [w.put(tube([(x + d * .34, YE - .10, 0), (x + d * .34, YE - .10, 25.6)], .15, 8)) for d in (-1, 1)]
        for zz, r, h in ((CORN + .1, .62, .7), (17.6, .56, .45), (25.4, .62, .6)): tr.put(lathe([(r * .8, -h / 2), (r, -h * .36), (r, -h * .2), (r * .85, 0), (r * 1.08, h * .2), (r * 1.08, h * .4), (r * .8, h / 2)], 12), k.move((x, YE - .10, zz)))
        w.put(lathe([(.78, 0), (.78, .6), (.70, .7), (.70, 1.0), (.58, 1.2), (.5, 1.3)], 8, math.pi / 8), k.move((x, YE - .12, 0)))
        P = A([q * 5.7, YE - .20, CORN], [q * 11.7, YE - .20, CORN]); w.put(sweep(P, rect(.62, .42, .06), up=(0, -1, 0))); tr.put(tube(P + [0, -.25, 0], .09, 8)); tr.put(tube(P + [0, 0, -.42], .10, 8))
        zz = np.linspace(23.8, 32.4, 8); gl.put(k.grid(np.stack([np.c_[q * (archw(zz, G['w'] + 3.0, G['zs'], G['zt'] + 2.0) + .1), 0 * zz + YE + .5, zz], np.c_[q * (half(zz) - .2), 0 * zz + YE + .5, zz]][::q], 1)))   # 墙上焰孔后头的光
    return w, tr, st, br, pn, gl, dk, pa
def wings():
    """台口后面到第一道骨之间的侧墙，给幕布背后一个底。"""
    w = M(); z = np.linspace(0, 24, 9)
    for a, b in (((8.9, 3.6), (12.6, 5.4)), ((12.6, 5.4), (12.6, 9.0))): w.put(k.grid(np.stack([np.c_[0 * z + a[0], 0 * z + a[1], z], np.c_[0 * z + b[0], 0 * z + b[1], z]], 1)))
    return w
def parts():
    """{名字: (网格, 材质, 平移列表或 None)}。右边一份，左边镜像，开间重复。"""
    P = {}; T = [(0, y, 0) for y in RIBS]; TB = [(0, y, 0) for y in RIBS]; a, b = rib(); names = ('墙裙', '线脚', '灯罩纸', '窗棂', '窗纸', '孔后光', '暗龛'); mats = ('墙骨', '旧银', '灯罩纸', '窗棂', '窗纸', '光', '暗处'); B = bay_parts(); TE = T + [(0, YE - .1, 0)]
    for sd, f in (('右', lambda m: m), ('左', k.mirrored)):
        P['后厅_灯骨_' + sd] = (f(a), '墙骨', TE); P['后厅_灯骨线脚_' + sd] = (f(b), '旧银', TE); P['后厅_台后墙_' + sd] = (f(wings()), '灯罩纸', None)
        for n, m, x in zip(names, B, mats): P[f'后厅_{n}_{sd}'] = (f(m), x, TB)
    P['后厅_脊坠'] = (ridge(), '旧银', TE); P['后厅_脊骨'] = (spine(), '墙骨', None)
    for n, m, x in zip(('墙骨', '线脚', '窗花格', '窗棂', '窗纸', '孔后光', '门洞', '墙面'), end_wall(), ('墙骨', '旧银', '墙骨', '窗棂', '窗纸', '光', '暗处', '灯罩纸')): P['尽头_' + n] = (m, x, None)
    return P
if __name__ == '__main__':
    for n, (m, x, t) in parts().items(): V, Q, T, _ = m.arrays(); print(n, x, len(V), '点', len(Q) + len(T), '面', '×', len(t) if t else 1, V.min(0).round(1), V.max(0).round(1))
