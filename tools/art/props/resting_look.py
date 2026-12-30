#!/usr/bin/env python3
"""歇着的背架上那块旧毯子：画料子、出模型。先跑 resting.py pose 和 sim，再跑这个。
resting_look.py           全做：贴图、模型、一圈风的走法，写进 /tmp/taper-props/kit/{models,tex}
resting_look.py maps      只画贴图
resting_look.py model     只出模型和走法

zc_rest_cloth.glb         网格 zc_rest_cloth（毯子）、zc_rest_drop（下摆的水珠）。停着的样子，一动靠 zc_rest_move.res、zc_rest_turn.res
zc_rest_cloth_{alb,nor,arm}.png   跟晒坪那几块布（drying_look.py）一个写法：颜色加镂空；凹凸；红 = 透光、绿 = 多糙、蓝 = 多湿
细纹用晒坪那张 zc_dry_weave.png。架子是平常的件 zc_pack_rest（pack_frame.cpp），装法看 stage/rest.gd。

毯子是织的，两幅拼成，靠边三道宽窄不一的暗条；头顶、肩上、膝盖上让雨淋得发白，下摆浸透了。拼缝从肩胛底下往后开了线，风一来朝着人的半幅整个掀起来。
肚子那儿磨穿两个小洞：毯子那一面没有人，后头的天从洞里透过来，停着的时候也看得出里头是空的。"""
import ctypes as C, json, os, sys, time
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import drying as D, drying_look as K, drying_move as M, resting as R
from drying import smooth
from drying_look import KIT, bell, shrink, srgb, u8
NAME = 'zc_rest_cloth'; D.SIZE['rest'] = (R.W, R.H); K.PIX['rest'] = (1536, 1192); K.SHIFT['rest'] = (61.3, 7.7); OUT = R.OUT
SEAM, OPEN = (R.SLIT[0] + 0.5) * R.GRID, R.SLIT[1] * R.GRID                       # 两幅拼的那道缝在哪儿（V），从哪儿起开了线（U）
CHIN = 0.012, 0.884                                                               # 喉咙底下那道绳从哪儿钻进布里（pack_frame.cpp 的 CORD）


def spread(G, ok, times=6):                                 # 剪掉的地方没有算过，照旁边的往外推一点，取数的时候才不会拽出尖来
    G = G.copy(); ok = ok.copy(); G[..., ~ok, :] = 0
    for _ in range(times):
        s = np.zeros_like(G); n = np.zeros(ok.shape); new = np.zeros_like(ok)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            a = np.roll(ok, (dy, dx), (0, 1)); b = np.roll(ok, (2 * dy, 2 * dx), (0, 1)); g = np.roll(G, (dy, dx), (-3, -2)); g2 = np.roll(G, (2 * dy, 2 * dx), (-3, -2)); e = np.zeros_like(ok)
            e[(slice(1, None) if dy > 0 else slice(None, -1) if dy < 0 else slice(None)), (slice(1, None) if dx > 0 else slice(None, -1) if dx < 0 else slice(None))] = True; a = a & e; k = np.where(b & a, 1.0, 0.0)[..., None]; s += np.where(a[..., None], g * (1 + k) - g2 * k, 0); n += a
        f = ~ok & (n > 0); G[..., f, :] = (s / np.maximum(n, 1)[..., None])[..., f, :]; ok |= f
    return G


def load():
    """一圈里每一格的样子。开了线的那道缝两边各算各的：缝那头的点照自己这边往外推，抹平、插值才不会把两片扯到一起。返回 缝下头那片、上头那片、合起来的、离剪口多远"""
    z = np.load(OUT + '/cloth.npz'); n = R.NX * R.NY; ok = z['w'][:n] >= 0; X = M.hush(z['X'][:, :n], ok).reshape(-1, R.NY, R.NX, 3).astype(np.float64); ok = ok.reshape(R.NY, R.NX); G = []; J, I = R.SLIT
    for part in (slice(J + 1, None), slice(None, J + 1)): k = ok.copy(); k[part, I:] = False; G.append(np.stack([D.calm_(x, 1) for x in spread(X, k)]))
    return G[0], G[1], np.where((np.arange(R.NY) <= J)[:, None, None], G[0], G[1]), z['q']


def wood(P):                                                 # 离木头、铁锅多远
    _, _, L = R.frame(); L.bare_(1); p = np.ascontiguousarray(P.reshape(-1, 3), np.float32); o = np.zeros((len(p), 8), np.float32); f = L.whereis; f.argtypes = [C.c_int, C.c_void_p, C.c_void_p]; f(len(p), R.ptr(p), R.ptr(o)); return o[:, 0].reshape(P.shape[:-1])


def find(G, q, x, y):                                       # 停着的样子里，画面上 (x, y) 那儿最靠近人的是布上哪一点：返回 U、V
    g = G.reshape(-1, 3); k = np.nonzero((np.hypot(g[:, 0] - x, g[:, 1] - y) < 0.028) & (q.ravel() > 0))[0]; k = k[np.argsort(-g[k, 2])[:5]]; return float((k % R.NX).mean() * R.GRID), float((k // R.NX).mean() * R.GRID)


def hairs(s, d, seed, every, long, most, wide):              # 毛边：线头顺着往外的方向耷拉
    r = np.random.default_rng(seed); gy, gx = np.gradient(nd.gaussian_filter(d, 6)); on = d > 0; e = on & ~nd.binary_erosion(on, iterations=1); e[:3] = e[-3:] = False; e[:, :3] = e[:, -3:] = False; edge = np.argwhere(e); n = int(len(edge) * s.mm / 1000 / every); out = []
    for y, x in edge[r.choice(len(edge), min(n, len(edge)), replace=False)]:
        u, v = (x + 0.5) / s.w * s.W, (1 - (y + 0.5) / s.h) * s.H; L = min((r.exponential(long) + 0.002) * (3.0 if r.random() < 0.08 else 1), most); base = np.arctan2(gy[y, x], -gx[y, x]); a = base + r.normal(0, 0.40); q = [(u - 0.004 * np.cos(a), v - 0.004 * np.sin(a))]
        for _ in range(6): a += r.normal(0, 0.28); a += (base - a) * 0.15; q.append((q[-1][0] + (L + 0.004) / 6 * np.cos(a), q[-1][1] + (L + 0.004) / 6 * np.sin(a)))
        out.append(q)
    return s.lines(out, wide)


def maps():
    K.here[0] = 'rest'; s = K.Page('rest'); U, V, r = s.U, s.V, np.random.default_rng(57); N = lambda a, b, seed, o=3, g=0.55: K.noise(U * a, V * b, seed, o, g); Gf, Gn, G, q = load(); G0 = G[0]; near_ = (np.arange(R.NY) > R.SLIT[0])[:, None, None]
    up = lambda a, k=1: nd.map_coordinates(a, [V / R.GRID, U / R.GRID], order=k, mode='nearest').astype(np.float32); px, py, pz = [up(G0[..., i]) for i in range(3)]; qq = up(q); touch = up(wood(G0)); u, v = U - R.U0, V - R.V0; rho = np.hypot(u, v); nn = np.where(near_, *[np.cross(np.gradient(g[0], axis=1), np.gradient(g[0], axis=0)) for g in (Gn, Gf)]); nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9; ny = up(np.abs(nn[..., 1])); near = smooth(0.02, 0.12, pz)
    # 边：下摆照垂好的样子剪的，又磨烂了；别处就是毯子自己的边
    side = np.minimum(np.minimum(U, s.W - U), np.minimum(V, s.H - V)) - 0.007; rag = 0.012 * N(5, 5, 11) + 0.007 * N(24, 24, 12) + 0.0035 * N(90, 90, 13, 2); notch = np.clip(N(7.5, 7.5, 14, 2) - 0.52, 0, 1) * 0.20; d = np.minimum(qq - 0.006 + rag - notch, side + 0.35 * rag - 0.4 * notch)
    holes = [(find(G0, q, *at), a, b, t) for at, a, b, t in (((0.095, 0.335), 0.027, 0.018, 0.4), ((0.158, 0.292), 0.012, 0.009, 0.0), ((0.035, 0.565), 0.007, 0.010, 0.8))]
    for (x, y), a, b, t in holes: d = np.minimum(d, (np.hypot((np.cos(t) * (U - x) + np.sin(t) * (V - y)) / a, (np.cos(t) * (V - y) - np.sin(t) * (U - x)) / b) - 1) * min(a, b) + 0.35 * rag + 0.003 * N(120, 120, 15, 2))
    thr, tone, hgt = np.ones_like(U), np.ones_like(U), np.zeros_like(U)
    # 喉咙底下那道绳是穿过毯子系在架子上的：绳子钻进去的地方戳了一道竖口子，口沿磨毛了，布从那儿往四面扯出褶子
    ex, ey = find(G0, q, *CHIN); au, av = U - ex, V - ey; far = np.hypot(au, av); slit = smooth(1.0, 0.72, np.hypot(au / 0.0085, av / 0.0200) + 0.25 * N(70, 70, 16, 2)); lip = np.exp(-((np.hypot(au / 0.0085, av / 0.0200) - 1.25) / 0.22) ** 2); pull = np.cos(7 * np.arctan2(av, au) + 0.8) * smooth(0.006, 0.020, far) * np.exp(-far / 0.034)
    tone *= (1 - 0.82 * slit) * (1 + 0.55 * lip) * (1 + 0.16 * pull); thr *= (1 - 0.9 * slit) * (1 + 0.20 * lip); hgt += 0.0011 * lip - 0.0030 * slit + 0.0026 * pull
    # 开了线的那道缝：从 OPEN 往后两边分开，豁口两头是散开的线
    fade = smooth(OPEN - 0.06, OPEN - 0.34, U); line = SEAM - R.V0 + fade * (0.008 * K.noise(U * 1.7, 0 * U, 32) + 0.0016 * K.noise(U * 11, 0 * U, 33, 2)); e = v - line; gape = 0.0175 * smooth(OPEN - 0.055, OPEN, U); d = np.where(U > OPEN - 0.055, np.minimum(d, np.abs(e) - gape + 0.30 * rag * smooth(OPEN - 0.055, OPEN, U)), d); e = np.sign(e) * np.maximum(np.abs(e) - gape, 0)
    # 线：粗毛线，粗细不匀；起了球，磨过的地方光
    wf, wp = N(3.0, 210, 21, 2), N(190, 2.6, 22, 2); slub = np.clip(N(6, 110, 23, 2) - 0.30, 0, 1) * 1.5 + np.clip(N(100, 5, 24, 2) - 0.45, 0, 1); pill = np.clip(N(130, 130, 25, 2) - 0.42, 0, 1) * 2.0; tone *= 1 + 0.10 * wf + 0.09 * wp + 0.10 * slub; thr *= 1 - 0.10 * wf - 0.08 * wp - 0.12 * slub; hgt += 0.00025 * slub + 0.00010 * (wf + wp) + 0.0006 * pill; tone *= 1 + 0.16 * pill
    # 靠边三道暗条，织进去的，歪一点；浅的那道细
    b = v + 0.010 * K.noise(U * 1.6, 0 * U, 31, 2)
    for lo, hi, k in ((0.640, 0.672, -0.42), (0.688, 0.697, 0.34), (0.713, 0.775, -0.46), (-0.60, -0.565, -0.42)): m = smooth(lo - 0.003, lo + 0.003, b + 0.0022 * wp) * smooth(hi + 0.003, hi - 0.003, b + 0.0022 * wp); tone *= 1 + k * m; thr *= 1 + 0.35 * min(k, 0) * m
    # 两幅拼的：接缝从脑门顺着头边、肩膀往后背走，针脚一道斜一道
    over = smooth(-0.003, 0.003, e); tone *= 1 + 0.12 * over; band = smooth(0.0078, 0.0052, np.abs(e)); thr *= 1 - 0.45 * band; hgt += 0.0017 * band; puck = K.noise(U * 32, 0 * U, 34, 2) * np.exp(-np.abs(e) / 0.030); hgt += 0.0015 * puck; st = []
    for t in np.arange(0.02, s.W - 0.02, 0.0092) + r.normal(0, 0.0014, len(np.arange(0.02, s.W - 0.02, 0.0092))):
        if r.random() < 0.07 or t > OPEN - 0.045 - 0.05 * r.random(): continue
        w0 = SEAM + float(smooth(OPEN - 0.06, OPEN - 0.34, np.array([t]))[0]) * 0.008 * float(K.noise(np.array([t * 1.7]), np.zeros(1), 32)[0]); st.append([(t, w0 - 0.0066 + r.normal(0, 0.0007)), (t + 0.0036, w0 + 0.0066 + r.normal(0, 0.0007))])
    k = s.lines(st, 0.0018); tone *= 1 + 0.55 * k; thr *= 1 - 0.40 * k; hgt += 0.0007 * k
    # 背上一块补丁：圈着头顶那一圈是收过腰的，横里要多给些布，看着才方
    c = find(G0, q, 0.235, 0.700); was = thr.copy(); d, thr, tone, hgt = K.patch(s, d, thr, tone, hgt, r, c=c, half=(0.150, 0.098), turn=-0.10); mend = s.mend; thr = np.where(mend > 0, thr * 0.35 + was * 0.52, thr)          # 补丁里外两层，暗一点就够，太黑了像背上开了个窗
    # 揉的、折的
    crush = 1 - np.abs(K.noise(U * 5.2 + 1.5 * N(2, 2, 36, 2), V * 5.2, 37, 3)); ridge = np.clip(crush - 0.72, 0, 1) / 0.28; hgt += 0.0022 * ridge ** 2 + 0.0052 * N(6, 6, 38, 3) + 0.0016 * N(15, 15, 39, 2)
    # 让雨淋白、磨薄的地方：头顶、肩上、膝盖，挨着木头鼓起来的那几处
    rub = smooth(0.032, 0.006, touch) * (0.5 + 0.5 * smooth(0.1, 0.6, ny)); top = smooth(0.30, 0.85, ny) * smooth(0.55, 0.85, py); pale = np.clip(0.18 + 0.42 * top + 0.40 * rub + 0.20 * N(2.2, 2.2, 73) + 0.10 * N(9, 9, 74), 0, 1); thr *= 1 + 0.25 * rub; hgt -= 0.0004 * rub * pill
    # 水：一圈圈的老印子；顺着褶子往下淌的；下摆一掌宽浸透了，再往上洇
    ring = (7.5 + 1.2 * rho) / np.maximum(rho, 1e-4); runs = np.clip(K.noise(u * ring, v * ring, 61, 3) - 0.05, 0, 1) * smooth(0.25, 0.50, rho); tone *= 1 - 0.38 * runs; thr *= 1 - 0.30 * runs
    for seed, scale, cuts in ((62, 1.5, [(0.24, 0.30), (0.36, 0.20)]), (63, 2.6, [(0.34, 0.22)])): g, inn = K.stain(s, seed, scale, cuts, 0.045); tone *= (1 - 0.7 * g) * (1 - 0.10 * inn); thr *= (1 - 0.8 * g) * (1 - 0.12 * inn)
    edge = np.minimum(np.minimum(qq, side + 0.05), 0.015 + 0.9 * np.maximum(py, 0)); soak = 0.075 + 0.030 * N(3.2, 3.2, 65) + 0.010 * N(30, 30, 66, 2); wet = smooth(0.014, -0.022, edge - soak); climb = np.exp(-np.maximum(edge - soak, 0) / 0.13); damp = np.clip(0.26 + 0.34 * climb + 0.30 * runs + 0.14 * top + 0.10 * N(2.2, 2.2, 68), 0, 1); damp = np.maximum(damp, wet); tone *= 1 - 0.48 * wet - 0.22 * climb * (1 - wet); thr *= 1 - 0.62 * wet - 0.22 * climb * (1 - wet)
    mud = np.clip(N(26, 26, 69, 3) - 0.02, 0, 1) * smooth(0.10, 0.0, np.minimum(qq, 0.02 + 0.5 * py)) * smooth(0.36, 0.20, py)                                                             # 下摆溅上来的泥点
    # 透光：后头那一片只到腰上，再往上、后背、膝盖那儿都是里外两层，透不过来；肚子往下后头是敞的
    thr *= 0.34 + 0.66 * smooth(0.74, 0.54, py + 0.03 * N(4, 4, 75)); thr *= 1 - 0.55 * smooth(0.27, 0.40, px) - 0.35 * smooth(-0.20, -0.34, px); thr *= 1 - 0.25 * smooth(0.05, 0.25, -pz)
    thin = np.exp(-np.maximum(d, 0) / 0.014); thr *= 1 + 0.25 * thin * (1 - wet); rough = 0.93 - 0.42 * damp ** 1.6 - 0.05 * rub
    hair = hairs(s, d, 72, 0.0042, 0.012, 0.050, 0.0021); whole = np.clip(0.5 + d / (3.0 * s.mm / 1000), 0, 1)
    dark, fade = np.array((0.036, 0.034, 0.031)), np.array((0.112, 0.107, 0.099)); col = (dark * (1 - pale[..., None]) + fade * pale[..., None]) * tone[..., None]; col = col * (1 - 0.35 * mend[..., None]) + 0.35 * mend[..., None] * np.array((0.118, 0.108, 0.092)) * tone[..., None]; col = col * (1 - 0.6 * mud[..., None]) + np.array((0.110, 0.102, 0.092)) * 0.6 * mud[..., None]
    gy, gx = np.gradient(hgt, s.mm / 1000); n = np.stack([-gx, gy, np.ones_like(gx)], -1); a, hair, n, col, thr, rough, damp = [shrink(x, s.k) for x in (whole, hair, n, col, thr, rough, damp)]; a = np.maximum(a, np.clip(hair * 1.9, 0, 1)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    f = os.path.join(KIT, 'tex', NAME + '_'); Image.fromarray(np.dstack([u8(srgb(col)), u8(a)])).save(f + 'alb.png', compress_level=6); Image.fromarray(u8(n * 0.5 + 0.5)).save(f + 'nor.png', compress_level=6); Image.fromarray(u8(np.stack([np.clip(thr, 0, 1.4) / 1.4, rough, damp], -1))).save(f + 'arm.png', compress_level=6); np.save(OUT + '/edge.npy', shrink(d, s.k).astype(np.float32))
    print('毯子的料子：透光平均 %.2f　颜色平均 %.3f（最亮的一成 %.3f）　洞在 %s' % (thr[a > 0.5].mean(), col[a > 0.5].mean(), np.percentile(col[a > 0.5], 90), '、'.join('(%.2f, %.2f)' % h[0] for h in holes)))


def lines_(lo, hi, mid, fine, wide, reach):                   # 一个方向上的格线：头顶那一截密，往外疏
    a = np.arange(mid, mid + reach, fine); b = np.linspace(a[-1], hi, max(2, int(round((hi - a[-1]) / wide)) + 1))[1:]; c = np.arange(mid, mid - reach, -fine)[1:]; d = np.linspace(c[-1], lo, max(2, int(round((c[-1] - lo) / wide)) + 1))[1:]; return np.sort(np.concatenate([a, b, c, d]))


def model():
    Gf, Gn, G, q = load(); frames = len(G); us, vs = lines_(0, R.W, R.U0, 0.021, 0.036, 0.26), lines_(0, R.H, R.V0, 0.021, 0.036, 0.26); lo, hi = SEAM - R.GRID / 2, SEAM + R.GRID / 2; us[np.argmin(np.abs(us - OPEN))] = OPEN; vs = np.sort(np.r_[vs[(vs < lo - 0.010) | (vs > hi + 0.010)], lo, hi]); U, V = np.meshgrid(us, vs);      # 缝的两边各有一条格线，开了线的那一截当中没有面
    nu, nv = len(us), len(vs); u, v = U.ravel(), V.ravel()
    cu, cv = u / R.GRID, v / R.GRID; at = [cv, cu]; e = 1e-2                                                       # 三次的插，头顶那一圈才圆
    up = v > SEAM; pre = [np.stack([np.stack([nd.spline_filter(g[f, ..., i], order=3) for i in range(3)], -1) for f in range(frames)]) for g in (Gf, Gn)]
    def get(y, x):
        o = np.zeros((frames, len(y), 3))
        for w_, k in ((pre[0], ~up), (pre[1], up)): o[:, k] = np.stack([np.stack([nd.map_coordinates(w_[f, ..., i], [y[k], x[k]], order=3, mode='nearest', prefilter=False) for i in range(3)], -1) for f in range(frames)])
        return o
    P = get(cv, cu); Tu = get(cv, np.minimum(cu + e, R.NX - 1)) - get(cv, np.maximum(cu - e, 0)); Tv = get(np.minimum(cv + e, R.NY - 1), cu) - get(np.maximum(cv - e, 0), cu); Nn = M.unit(np.cross(Tu, Tv)); Tu = M.unit(Tu - Nn * (Tu * Nn).sum(-1, keepdims=True))
    i = np.arange(nv * nu).reshape(nv, nu); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); far = np.abs(P[0][a] - P[0][c]).sum(-1) <= np.abs(P[0][b] - P[0][d]).sum(-1); F = np.concatenate([np.where(far[:, None], np.stack([a, b, c], 1), np.stack([a, b, d], 1)), np.where(far[:, None], np.stack([a, c, d], 1), np.stack([b, c, d], 1))])
    edge = np.load(OUT + '/edge.npy'); h, w = edge.shape; keep = np.ones(len(F), bool); fine = nd.maximum_filter(edge > -0.016, 5)                                                       # 整个落在剪掉的地方的三角不要；毛须还伸出去一点
    for k, t in enumerate(F): x0, x1, y0, y1 = u[t].min() / R.W * w, u[t].max() / R.W * w, (1 - v[t].max() / R.H) * h, (1 - v[t].min() / R.H) * h; keep[k] = fine[int(y0):int(y1) + 1, int(x0):int(x1) + 1].any()
    keep &= ~((np.abs(v[F].mean(1) - SEAM) < R.GRID / 2) & (u[F].min(1) > OPEN - 1e-6)); F = F[keep]; used = np.unique(F); new = np.full(nu * nv, -1); new[used] = np.arange(len(used)); F = new[F]; P, Nn, Tu, u, v = P[:, used], Nn[:, used], Tu[:, used], u[used], v[used]
    push = 0                                                                                                      # 哪一格里布戳进木头了：顺着木头朝外的方向顶出来
    for _ in range(3):
        mid = P[:, F].mean(2); dv_ = wood(P); dm = wood(mid); g = np.zeros_like(P); cnt = np.zeros(P.shape[:2])
        for D_, Q, idx in ((dv_, P, None), (dm, mid, F)):
            f, k = np.nonzero(D_ < 0.0045)
            if not len(f): continue
            p = Q[f, k]; s = 1e-3; gr = np.stack([wood(p + np.eye(3)[j] * s) - wood(p - np.eye(3)[j] * s) for j in range(3)], -1); gr = M.unit(gr); mv = gr * (0.0055 - D_[f, k])[:, None]; push = max(push, float((0.0055 - D_[f, k]).max()))
            for w_ in ([k] if idx is None else [idx[k, 0], idx[k, 1], idx[k, 2]]): np.add.at(g, (f, w_), mv); np.add.at(cnt, (f, w_), 1)
        P = P + g / np.maximum(cnt, 1)[..., None]
    left = (wood(P) < 0.001).mean(); print('最深戳进去 %.1f 毫米，顶出来以后还有 %.3f%% 的点贴着' % (push * 1000, left * 100))
    book = M.Book(frames); o = book.add(P, Nn, Tu); out = [dict(name=NAME, col=o, f=F, uv=np.stack([u / R.W, 1 - v / R.H], -1), n=len(u))]; out.append(drops(book, Gn, edge)); pack(book, out)


def drops(book, G, edge):                                     # 下摆的水珠：只在来风那几秒里甩掉、拍掉的（1.6 到 9 秒）；没风的时候是来回走的，平时滴的那几滴归 stage/leak.gd
    r = np.random.default_rng(79); h, w = edge.shape; g = G[0]; at, off, uv, F = [], [], [], []; n = 0; ring = [(np.sin(b) * np.cos(a), np.cos(b), np.sin(b) * np.sin(a)) for b in (0.0, 0.75, 1.5, 2.3, np.pi) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]; T = []
    for i in range(4):
        for k in range(6): a, b, c, d = i * 6 + k, i * 6 + (k + 1) % 6, i * 6 + 6 + (k + 1) % 6, i * 6 + 6 + k; T += ([] if i == 0 else [[a, b, c]]) + ([] if i == 3 else [[a, c, d]])
    y, x = np.meshgrid((1 - (np.arange(h) + 0.5) / h) * R.H, (np.arange(w) + 0.5) / w * R.W, indexing='ij'); on = (edge > 0.001) & (edge < 0.006); yy, xx = y[on], x[on]; pos = np.stack([nd.map_coordinates(g[..., i], [yy / R.GRID, xx / R.GRID], order=1) for i in range(3)], -1)
    for (a0, a1), t in (((-0.48, -0.40), 2.1), ((-0.38, -0.28), 2.7), ((-0.06, 0.04), 3.3), ((0.08, 0.20), 2.4), ((0.24, 0.36), 3.0), ((-0.47, -0.40), 6.3), ((-0.35, -0.28), 6.9), ((-0.43, -0.32), 7.7), ((-0.30, -0.22), 8.6)):
        k = np.nonzero((pos[:, 0] > a0) & (pos[:, 0] < a1) & (pos[:, 2] > 0))[0]
        if not len(k): continue
        k = k[np.argmin(pos[k, 1])]; size = r.uniform(0.85, 1.25); P = M.pick(G, np.array([xx[k]]), np.array([yy[k]]), R.GRID); c = book.add(P, np.broadcast_to(np.array([0, 0, 1.0]), P.shape), np.broadcast_to(np.array([1.0, 0, 0]), P.shape))
        for q in ring: at.append(c); off.append(np.array(q) * size); uv.append((t / R.LOOP, size))
        F += [[a + n for a in f] for f in T]; n += len(ring)
    return dict(name='zc_rest_drop', col=np.array(at), off=np.array(off), f=np.array(F), uv=np.array(uv), n=len(at))


def pack(book, out):
    import glob, subprocess
    P, N, T = [np.concatenate(q, 1) for q in (book.P, book.N, book.T)]; W = M.WIDE; frames = len(P); rows = -(-P.shape[1] // W); code = np.round((N * 0.5 + 0.5) * 255).clip(0, 255); nq = M.unit(code / 255 * 2 - 1); b1, b2 = M.onb(nq); a = np.arctan2((T * b2).sum(-1), (T * b1).sum(-1)); turn = np.concatenate([code, np.round(np.mod(a / (2 * np.pi), 1) * 255)[..., None]], -1)
    A = np.zeros((frames * rows, W, 4), np.float16); B = np.zeros((frames * rows, W, 4), np.uint8); A[..., 3] = 1
    for r in range(rows): w = slice(r * W, min((r + 1) * W, P.shape[1])); n = w.stop - w.start; A[r::rows, :n, :3] = P[:, w]; B[r::rows, :n] = turn[:, w].astype(np.uint8)
    pieces, info = [], dict(rows=rows, frames=frames, fps=R.FPS, wide=W, box={}, name='zc_rest')
    for q in out:
        col = q['col'] + np.arange(q['n']) if np.isscalar(q['col']) else q['col']; p, n, t = P[0][col], N[0][col], T[0][col]; mine = P[:, np.unique(col)]; lo, hi = mine.min((0, 1)) - 0.03, mine.max((0, 1)) + 0.03
        if 'off' in q: p = q['off']; n = M.unit(q['off']); lo[1] = -0.1; t = M.unit(np.cross([0, 1, 0.02], n) + 1e-6)
        info['box'][q['name']] = [float(x) for x in (*lo, *(hi - lo))]; pieces.append((q['name'], dict(v=p, n=n, t=np.concatenate([t, np.ones((len(t), 1))], 1), uv=q['uv'], uv2=np.stack([(col % W) / W, (col // W) / rows], -1), f=q['f'], mat=NAME)))          # 水珠有自己的着色器，材质名写毯子的，take.py 才不会去找一套没有的贴图; print('    %s　%d 个三角　%d 个点' % (q['name'], len(q['f']), len(col)))
    M.write(os.path.join(KIT, 'models', NAME + '.glb'), pieces); A.tofile(OUT + '/move.bin'); B.tofile(OUT + '/turn.bin'); json.dump(dict(info, high=frames * rows, out=os.path.join(KIT, 'models')), open(OUT + '/pack.json', 'w'))
    godot = os.environ.get('GODOT') or sorted(glob.glob(os.path.expanduser('~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64')))[-1]; subprocess.run([godot, '--headless', '--path', D.HERE + '/stage', '--script', 'res://dry_pack.gd', '--', OUT], check=True, stdout=subprocess.DEVNULL); print('一共 %d 个点，%d 格，走法图 %d×%d' % (P.shape[1], frames, W, frames * rows))


if __name__ == '__main__':
    os.makedirs(KIT + '/tex', exist_ok=True); os.makedirs(KIT + '/models', exist_ok=True); t = time.time(); what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('all', 'maps'): maps(); print('%.0f 秒　贴图画好了' % (time.time() - t), flush=True)
    if what in ('all', 'model'): model(); print('%.0f 秒　模型好了' % (time.time() - t))
