"""蜡帘：从一圈沿上漫下来、挂在半空冻住的厚蜡。喷泉的每一层盘和蜡丘都用它。
做法：把一圈沿展开成平面，画出每一股淌到哪，按离边多远鼓起来（中间厚、边上圆、窄的自然细），再卷回去放进一块体素里，和别的蜡化到一起，最后取表面。
角度从正前方（-Y）往右数。长度米。"""
import math, numpy as np
import kit as k
from plan import A
from kit import M, ss, rng, noise1
import sdfkit as sk
UP = A(0, 0, 1)
way = lambda a: A(math.sin(a), -math.cos(a), 0)                  # 角度（弧度）→ 朝哪边


class Vol:
    """一块体素：一帘一帘、一滩一滩的蜡先在里头融成一个形体，再取表面。f 小于 0 是蜡里头。"""
    def __init__(s, lo, hi, h): s.h = h; s.lo = A(*lo); s.n = np.ceil((A(*hi) - s.lo) / h).astype(int) + 1; s.F = np.full(s.n, 9., np.float32); s.ax = [(s.lo[i] + h * np.arange(s.n[i])).astype(np.float32) for i in range(3)]; X, Y = np.meshgrid(s.ax[0], s.ax[1], indexing='ij'); s.rho = np.hypot(X, Y); s.a = np.arctan2(X, -Y) % math.tau; s.X, s.Y = X, Y      # a：从正前方往右数

    def melt(s, ix, f, r):
        """两团挨近了就化到一起，r 是化开的那一圈多宽。"""
        a = s.F[ix]; e = np.maximum(r - np.abs(a - f), 0) / r; s.F[ix] = np.minimum(a, f) - e * e * r * .25

    def ring(s, r0, r1, z0, z1):
        """离中轴 r0 到 r1、高 z0 到 z1 的那些格子：(平面上哪些列, 高度那一段)。"""
        i, j = np.nonzero((s.rho > r0) & (s.rho < r1)); c = slice(max(0, int((z0 - s.lo[2]) / s.h)), min(s.n[2], int((z1 - s.lo[2]) / s.h) + 2)); return i, j, c

    def chains(s, ch, r=.02, kk=2.0):
        """一段段粗细不一的蜡（点米、半径厘米），按 kk 厘米自己先化开。"""
        f = sk.Field(); [f.chain(np.asarray(P, float) * 100, np.maximum(q, s.h * 66), None if q2 is None else np.maximum(q2, s.h * 66), side=sd, k=kk) for P, q, q2, sd in ch]; lo, hi = f.bounds(); a = np.clip(((lo / 100 - s.lo) / s.h).astype(int) - 3, 0, s.n - 1); b = np.clip(((hi / 100 - s.lo) / s.h).astype(int) + 4, 1, s.n); ix = tuple(slice(x, y) for x, y in zip(a, b)); G = np.stack(np.meshgrid(*[s.ax[i][ix[i]] for i in range(3)], indexing='ij'), -1).reshape(-1, 3) * 100; s.melt(ix, (f.eval(G, 12.) / 100).reshape([y - x for x, y in zip(a, b)]), r)

    def mesh(s, keep=.34):
        from skimage.measure import marching_cubes
        V, F, _, _ = marching_cubes(s.F, 0.0); return k.simplify(M().add(V * s.h + s.lo, F), keep)


def fuzz(shape, sx, ss_, seed):
    """一张平滑的随机起伏图：第一维绕一圈接得上，第二维往下。sx、ss_：两个方向上多粗（格数）。平均 0，起伏 1。"""
    from scipy.ndimage import gaussian_filter
    q = gaussian_filter(rng(seed).normal(0, 1, shape).astype(np.float32), (sx, ss_), mode=('wrap', 'nearest')); return q / q.std()


def curtain(vol, R, z, gap, flows, seed, u=1.0, back=.15, lip=.034, ds=.005, drops=None, fat=1.0, flare=0.0):
    """一层盘沿上漫下来的蜡。R：每个角度盘沿离中轴多远（函数），z：盘沿顶上多高（数，或每个角度多高的函数），gap：往下多远碰到下一层。flows：[(角度, 半宽 米, 挂多长 米, 多厚)]。
    先在展开的平面上（横着是盘沿的弧长，竖着是从沿里往外、翻过沿、一路往下）画出每一股淌到哪，再按离边多远鼓起来：中间厚、边上圆，窄的自然就细。底下一层细长，上头再压一层短而厚的。
    fat：每一股多粗（喷泉 1，蜡丘 2 上下），flare：挂到底时往外撇出去多少米，drops：给了就把每股的落点记进去。返回 角度 → 沿上这里有没有蜡。"""
    from scipy.ndimage import distance_transform_edt, map_coordinates
    Z = z if callable(z) else (lambda a: 0 * np.asarray(a, float) + z); z = float(np.mean(Z(np.linspace(0, math.tau, 90)))); wob = float(np.ptp(Z(np.linspace(0, math.tau, 90))))
    g = rng(seed * 101 + 13); Rm = float(np.mean(R(np.linspace(0, math.tau, 90)))); nt = int(math.tau * Rm / ds); dx = math.tau * Rm / nt; s = np.arange(-back, gap + .08, ds); ns = len(s); T = np.zeros((nt, ns), np.float32); any_ = np.zeros((nt, ns), bool); ds_ = np.full((nt, ns), 9., np.float32)
    for layer, (d0, amp) in enumerate(((.036 * u * fat ** .5, 1.0), (.050 * u * fat ** .5, .90))):
        on = np.zeros((nt, ns), bool); rid = np.zeros((nt, ns), np.float32)
        for a, hw, L, th in flows:
            if layer == 0: m = max(2, int(round(2 * hw / (.070 * u * fat)))); x0 = np.linspace(-hw * .86, hw * .86, m) + g.normal(0, .012 * u, m); h = L * (1 - .40 * np.abs(x0 / hw) ** 1.6) * g.uniform(.38, .95, m); h[np.argmin(np.abs(x0 - g.uniform(-.4, .4) * hw))] = L; w1 = u * fat * np.clip(.0185 * np.exp(g.normal(0, .28, m)), .011, .034) * (1 + .45 * (h > .9 * L)); w0 = np.full(m, hw / m * 1.35 + .012 * u); lam = h * g.uniform(.22, .55, m)
            else: m = max(1, int(round(2 * hw / (.16 * u * fat) * g.uniform(.6, 1.0)))); x0 = (np.linspace(-hw * .60, hw * .60, m) if m > 1 else np.zeros(1)) + g.normal(0, .02 * u, m); h = L * g.uniform(.24, .72, m); w1 = u * fat * g.uniform(.026, .046, m); w0 = np.full(m, hw / m * .80); lam = h * g.uniform(.35, .7, m)
            mate = [(j + (1 if j == 0 or (j < m - 1 and g.random() < .5) else -1)) if m > 1 and layer == 0 and g.random() < .34 else j for j in range(m)]                  # 有几股半路并到旁边那股上
            for j in range(m):
                t = np.clip(s / max(h[j], 1e-3), 0, 1.2); x = a * math.pi / 180 * Rm + x0[j] + (x0[mate[j]] - x0[j]) * ss(.25, .80, t) + .022 * u * noise1(s / (.17 * u), seed * 31 + layer * 97 + int(a) % 360 * 7 + j) * ss(0, .12 * u, s); w = w1[j] * (1 + .12 * noise1(s / (.06 * u), seed * 17 + j + int(a) % 360) + .34 * np.exp(-((h[j] - s - w1[j] * 1.1) / (w1[j] * 1.2)) ** 2)) + w0[j] * np.exp(-(np.maximum(s, 0) / lam[j]) ** 1.25) * (1 - ss(.45, .92, t))
                if h[j] > gap - .02: w = w + .040 * u * np.exp(-np.maximum(gap - s, 0) / (.030 * u)); end = gap + .07
                else: end = h[j]; e = np.clip((s - (end - w)) / np.maximum(w, 1e-4), 0, 1); w = w * np.sqrt(np.maximum(1 - e * e, 0))
                if drops is not None and h[j] > .10 and (layer == 0 or g.random() < .5): b = x[np.argmin(np.abs(s - h[j]))] / Rm; q = way(b) * (float(R(b)) + .02 * u); drops.append((q[0], q[1], z - gap, w1[j], h[j] > gap - .02))
                ok = (s < end) & (s > -back * g.uniform(.55, .98)); i0 = np.round(x / dx).astype(int)
                for c in np.flatnonzero(ok):
                    q = int(w[c] / dx) + 1; ii = np.arange(i0[c] - q, i0[c] + q + 1); e = np.abs(ii * dx - x[c]); on[ii[e < w[c]] % nt, c] = True
                    if layer == 0 and s[c] > 0: q = int(3.2 * w1[j] / dx) + 1; ii = np.arange(i0[c] - q, i0[c] + q + 1); rid[ii % nt, c] = np.maximum(rid[ii % nt, c], np.exp(-((ii * dx - x[c]) / (1.15 * w1[j])) ** 2) * min(1, s[c] / (.07 * u)) * th)
        pad = int(.2 / dx); wrap = np.concatenate([on[-pad:], on, on[:pad]]); d = distance_transform_edt(wrap, sampling=(dx, ds))[pad:-pad]; out = distance_transform_edt(~wrap, sampling=(dx, ds))[pad:-pad]; q = np.minimum(d, d0); e = np.sqrt(q * (2 * d0 - q)) / d0
        flute = fuzz((nt, ns), .013 * u / dx, .16 * u / ds, seed * 7 + layer); lump = fuzz((nt, ns), .055 * u / dx, .075 * u / ds, seed * 11 + layer); T += (e * (ss(-.9 * back, .8 * lip, s) * .70 + .30 if layer == 0 else ss(.2 * lip, .16 * u, s) * .92 + .08)[None] * (d0 * amp * (1 + .10 * flute + .15 * lump * ss(0, .14 * u, s)[None]) + (rid * .020 * u if layer == 0 else 0))).astype(np.float32); any_ |= on; ds_ = np.minimum(ds_, out.astype(np.float32))
    for a, hw, L, _ in flows:                                                                                               # 面上后来又淌过几道细的，梢头坠一粒
        for _ in range(int(hw * 2 / (.052 * u))):
            x0, s0, h = a * math.pi / 180 * Rm + g.uniform(-.95, .95) * hw, g.uniform(-.01, .10) * u, L * g.uniform(.25, .95); sd = int(g.integers(1 << 30)); x = x0 + .020 * u * noise1(s / (.13 * u), sd); w = u * g.uniform(.0075, .0125); f = ss(s0, s0 + .03, s) * (s < h) * (1 + 1.1 * np.exp(-((h - s - w) / (1.5 * w)) ** 2)); i0 = np.round(x / dx).astype(int)
            for c in np.flatnonzero(f > 0): q = int(2.4 * w / dx) + 1; ii = np.arange(i0[c] - q, i0[c] + q + 1); T[ii % nt, c] += (T[ii % nt, c] > .4 * d0) * w * .62 * f[c] * np.exp(-((ii * dx - x[c]) / w) ** 2)
    G = np.where(any_, np.maximum(T, 1e-4), -ds_); lean = .016 * u * fuzz((nt, ns), .16 * u / dx, .22 * u / ds, seed * 13) * ss(0, .25 * u, s)[None] + flare * (np.clip(s, 0, None) / gap)[None] ** 1.3
    i, j, c = vol.ring(Rm * .90 - back - .06, Rm * 1.10 + .24 * u * fat ** .5 + flare * 1.2, z - gap - .09 - wob, z + .16 * u + wob); zz = vol.ax[2][c][None]; rho, a = vol.rho[i, j], vol.a[i, j]; Rs = R(a); rc, zc = (Rs - lip)[:, None], (Z(a) - lip)[:, None]; dr, dz = rho[:, None] - rc, zz - zc; q = np.arctan2(np.maximum(dr, 0), np.maximum(dz, 1e-6)); n = np.where(dz > 0, np.where(dr > 0, np.hypot(dr, dz) - lip, dz - lip), dr - lip); t = np.where(dz > 0, np.where(dr > 0, lip * q, dr), lip * math.pi / 2 - dz)
    P = np.stack([np.broadcast_to((a / math.tau * nt)[:, None], n.shape).ravel(), ((t + back) / ds).ravel()]); wr = lambda Q: map_coordinates(np.concatenate([Q[-2:], Q, Q[:3]]), [P[0] + 2, np.clip(P[1], 0, ns - 1)], order=1).reshape(n.shape); Tq, n = wr(G), n - wr(lean.astype(np.float32)); out = np.maximum(np.maximum(-back - t, t - s[-1]), 0); f = np.where(Tq > 0, np.abs(n - .33 * Tq) - .67 * Tq, np.hypot(n, Tq)) + out
    vol.melt((i[:, None], j[:, None], np.arange(c.start, c.stop)[None]), f.astype(np.float32), .018 * u); w = on_rim(any_, s, nt); return lambda a: np.interp(np.asarray(a) % math.tau, np.arange(nt + 1) * math.tau / nt, np.r_[w, w[0]])


def on_rim(any_, s, nt):
    """盘沿上哪些角度有蜡漫过去（1 有 0 没有，边上渐变）。"""
    from scipy.ndimage import gaussian_filter1d
    return np.clip(gaussian_filter1d(any_[:, np.argmin(np.abs(s))].astype(float), nt * .012, mode='wrap') * 1.4, 0, 1)


def fill(vol, z, R, wet, seed, depth=.07, dry=.17, amp=.006, crown=.030):
    """盘里积的蜡：漫着沿的地方满，没漫的地方退回去一截，露出瓣尖。"""
    Z = z if callable(z) else (lambda a: 0 * np.asarray(a, float) + z); q = Z(np.linspace(0, 6.28, 99)); i, j, c = vol.ring(-1, float(np.max(R(np.linspace(0, 6.28, 99)))) + .02, q.min() - depth - .02, q.max() + max(crown, 0) + .06); a, rho = vol.a[i, j], vol.rho[i, j]; b = wet(a); x, y = vol.X[i, j], vol.Y[i, j]; g = rng(seed); bump = sum(np.sin(x * f * math.cos(q) + y * f * math.sin(q) + o) for f, q, o in zip(g.uniform(9, 34, 7), g.uniform(0, 6.28, 7), g.uniform(0, 6.28, 7))) / 7 ** .5
    zz = vol.ax[2][c][None]; edge = R(a); z = Z(a); f0 = zz - (z + amp * bump + crown * (1 - ss(.60, .95, rho / edge)) - .010 * (1 - b))[:, None]; f1 = (rho - (edge - .045 - dry * (1 - b) * (1 + .30 * bump)))[:, None]; q = .035; e = np.maximum(q - np.abs(f0 - f1), 0) / q; f = np.maximum(np.maximum(f0, f1) + e * e * q * .25, (z - depth)[:, None] - zz); vol.melt((i[:, None], j[:, None], np.arange(c.start, c.stop)[None]), f.astype(np.float32), .02)


def puddle(vol, L, th, z=0.0, soft=.07):
    """地上一滩。L：[(x, y, 半径)] 一片片圆的，连成边上一舌一舌的一滩；th：多厚（米），边上收圆。"""
    lo = [min(q[a] - q[2] for q in L) - .06 for a in (0, 1)]; hi = [max(q[a] + q[2] for q in L) + .06 for a in (0, 1)]; ix = [slice(max(0, int((lo[a] - vol.lo[a]) / vol.h)), min(vol.n[a], int((hi[a] - vol.lo[a]) / vol.h) + 2)) for a in (0, 1)]; X, Y = vol.X[ix[0], ix[1]], vol.Y[ix[0], ix[1]]; d = np.full(X.shape, 9.)
    for x, y, r in L: q = np.hypot(X - x, Y - y) - r; e = np.maximum(soft - np.abs(d - q), 0) / soft; d = np.minimum(d, q) - e * e * soft * .25
    c = slice(0, int((z + th - vol.lo[2]) / vol.h) + 5); q = np.clip(-d / (1.8 * th), 0, 1); H = z + th * np.sqrt(q * (2 - q)) * (1 + .16 * np.sin(9 * X + 4 * Y) * np.sin(7 * Y - 5 * X)); zz = vol.ax[2][c][None, None]; vol.melt((ix[0], ix[1], c), np.where(d[..., None] < 0, (zz - H[..., None]) * .8, np.hypot(np.maximum(d, 0)[..., None], zz - z)).astype(np.float32), .03)
