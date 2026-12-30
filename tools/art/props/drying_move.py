#!/usr/bin/env python3
"""晒坪上的布：把 drying.py 算出来的一圈风，做成游戏里能放的模型。
drying_move.py            出 kit/models/zc_dry.glb、zc_dry_move.res、zc_dry_turn.res

布不带骨头。每个点一圈里每一格在哪儿、朝哪边，都写在两张图里（move、turn），着色器照着时间取。
一个点占一列：第二套贴图坐标 x = 列数 / 2048，y = 第几行 / 一格占几行。一秒 15 格，两格当中匀着走。
zc_dry.glb 里的样子是停着的那一格。网格：zc_dry_a、_b、_c 三块布，zc_dry_bits 绳子和夹子，zc_dry_drop 下沿的水珠。"""
import json, os, subprocess, glob, sys
import numpy as np
import drying as D
import lib as kit
from drying_look import KIT, HANG, slant
WIDE = 2048; COL = 0.034; NEAR = [0, 0.015, 0.042, 0.090, 0.150]          # 竖褶多，横着三厘米半一个点；竖着六厘米半，挨着绳子的几行密一些，才裹得住绳子


class Book:                                                  # 所有点一圈的走法，一个点一列
    def __init__(s, frames): s.P, s.N, s.T, s.count, s.frames = [], [], [], 0, frames
    def add(s, P, N, T): s.P.append(P.astype(np.float32)); s.N.append(N.astype(np.float32)); s.T.append(T.astype(np.float32)); o = s.count; s.count += P.shape[1]; return o


unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def hush(X, on=None, fps=15, calm=4.0, quick=1.1):
    """算出来的每一格都带着碎抖：没风的时候一格也要抖一厘米上下，一秒十五格放出来，布像在打哆嗦。顺着时间抹掉：真静着的时候抹得宽，只剩慢慢的起伏；来风的时候只抹一两格，掀得照样脆"""
    from scipy import ndimage as nd
    X = X.astype(np.float32); a, b = (nd.gaussian_filter1d(X, s, axis=0, mode='wrap') for s in (calm, quick)); v = np.linalg.norm(np.roll(a, -1, 0) - a, axis=-1); v = (v if on is None else v[:, on]).mean(1) * fps; k = D.smooth(0.06, 0.16, nd.gaussian_filter1d(v, 3.0, mode='wrap'))[:, None, None]; return a * (1 - k) + b * k


def pick(G, u, v, g):                                        # 在布的格子上 (u, v) 米处取数，G 是（格, 竖, 横, 几个）
    x, y = np.clip(u / g, 0, G.shape[2] - 1.001), np.clip(v / g, 0, G.shape[1] - 1.001); i, j = x.astype(int), y.astype(int); p, q = (x - i)[None, :, None], (y - j)[None, :, None]
    return (G[:, j, i] * (1 - p) + G[:, j, i + 1] * p) * (1 - q) + (G[:, j + 1, i] * (1 - p) + G[:, j + 1, i + 1] * p) * q


def grid(X, m):                                              # 一块布每一格的样子，抹掉格子一级的碎抖
    G = np.stack([D.calm_(D.quads(x, m).astype(np.float64)) for x in X]); du, dv = np.gradient(G, axis=2), np.gradient(G, axis=1); return G, unit(np.cross(du, dv)), unit(du)


def snug(X, line, m, u, v, P, n, t, thick=0.0165):
    """搭在绳上的那一道：绕着绳子裹过去，前后各顺着垂下来，十来厘米以外才交给算出来的样子。算的时候布不认绳子的粗细，不这么补一道绳子会从布里戳出来"""
    au, aS = np.array(m['along']).T; k = np.clip(np.interp(u, au, aS) / line.seg, 0, line.n - 1.001); i = k.astype(int); f = (k - i)[None, :, None]; R = X[:, m.get('rope', 0):][:, :line.n]; C = R[:, i] * (1 - f) + R[:, i + 1] * f; w = (R[:, np.maximum(i - 1, 0)] + 0, R[:, np.minimum(i + 2, line.n - 1)]); a = unit(w[1] - w[0]); a = a * np.sign((a * line.u).sum(-1, keepdims=True))
    h = unit(np.cross(a, [0, 1, 0.0])); h = h * np.sign(h[..., 2:3]); up = np.cross(h, a); up = up * np.sign(up[..., 1:2]); s = -(v - slant(m['name'], u))[None, :, None]; q = np.clip(s / thick, -np.pi / 2, np.pi / 2); low = np.maximum(np.abs(s) - thick * np.pi / 2, 0)          # s 正的在前头
    W = C + up * (thick * np.cos(q)) + h * (thick * np.sin(q)) - np.array([0, 1, 0.0]) * low; N = up * np.cos(q) + h * np.sin(q); b = D.smooth(0.125, 0.028, np.abs(s)) * (D.smooth(au[0] - 0.015, au[0] + 0.055, u)[None, :, None] if au[0] > 0.05 else 1); P = P * (1 - b) + W * b; n = unit(n * (1 - b) + N * b + 1e-9); t = unit(t * (1 - b) + a * b + 1e-9); return P, n, unit(t - n * (t * n).sum(-1, keepdims=True))


def cloth(book, X, line, m):
    name = m['name']; W, H = D.SIZE[name]; G, N, T = grid(X, m); nu = int(round(W / COL)) + 1; us = np.linspace(0, W, nu); f = slant(name, us); rows = lambda L: np.concatenate([np.broadcast_to(np.array(NEAR)[:, None], (len(NEAR), nu)), NEAR[-1] + (L - NEAR[-1])[None] * np.linspace(0, 1, max(3, int(round((L.mean() - NEAR[-1]) / 0.066))) + 1)[1:, None]])
    V = np.concatenate([(f[None] - rows(f))[::-1], (f[None] + rows(H - f))[1:]]); U = np.broadcast_to(us, V.shape); u, v = U.ravel(), V.ravel(); g = m['grid']
    n = unit(pick(N, u, v, g)); t = pick(T, u, v, g); t = unit(t - n * (t * n).sum(-1, keepdims=True)); P, n, t = snug(X, line, m, u, v, pick(G, u, v, g), n, t); o = book.add(P, n, t); nr = V.shape[0]; i = np.arange(nr * nu).reshape(nr, nu); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    far = np.minimum(np.abs(P[0][a] - P[0][c]).sum(-1), 9) <= np.abs(P[0][b] - P[0][d]).sum(-1); F = np.concatenate([np.where(far[:, None], np.stack([a, b, c], 1), np.stack([a, b, d], 1)), np.where(far[:, None], np.stack([a, c, d], 1), np.stack([b, c, d], 1))])
    keep = np.ones(len(F), bool); fine = D.whole(name, *np.meshgrid(np.arange(0, W, 0.008), np.arange(0, H, 0.008))) > -0.012                          # 整个落在撕掉的地方的三角不要
    for k, tri in enumerate(F):
        x0, x1, y0, y1 = u[tri].min(), u[tri].max(), v[tri].min(), v[tri].max(); keep[k] = fine[int(y0 / 0.008):int(y1 / 0.008) + 2, int(x0 / 0.008):int(x1 / 0.008) + 2].any()
    return dict(name='zc_dry_' + name, col=o, f=F[keep], uv=np.stack([u / W, 1 - v / H], -1), n=len(u)), (G, N, T)


def tube(book, X, o, n, r, tile, sides=6, step=1):         # 绳子：顺着走一圈圈围起来
    q = X[:, o:o + n:step].astype(np.float64)
    if (n - 1) % step: q = np.concatenate([q, X[:, o + n - 1:o + n]], 1)
    q[:, 1:-1] = 0.25 * q[:, :-2] + 0.5 * q[:, 1:-1] + 0.25 * q[:, 2:]; k = q.shape[1]; t = unit(np.gradient(q, axis=1)); up = np.array([0, 1, 0.0]); s = unit(np.cross(t, up)); b = np.cross(s, t); a = np.linspace(0, 2 * np.pi, sides + 1); nor = s[:, :, None] * np.cos(a)[None, None, :, None] + b[:, :, None] * np.sin(a)[None, None, :, None]
    P = q[:, :, None] + nor * r; T = np.broadcast_to(np.cross(nor, t[:, :, None]), P.shape); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[0], axis=0), axis=-1))]; F = len(q); o = book.add(P.reshape(F, -1, 3), nor.reshape(F, -1, 3), unit(T).reshape(F, -1, 3)); i = np.arange(k * (sides + 1)).reshape(k, sides + 1)
    a_, b_, c_, d_ = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); uv = np.stack(np.broadcast_arrays((a / (2 * np.pi) * 0.5)[None], (L / tile)[:, None]), -1).reshape(-1, 2); return dict(col=o, f=np.concatenate([np.stack([a_, c_, b_], 1), np.stack([a_, d_, c_], 1)]), uv=uv, n=len(uv))


def tied(book, X, m, G):                                    # 拽着布边的那根短绳：头上绕过布边打个结
    g = 0.022; at = pick(G, np.array([0.016]), np.array([1.40]), g)[:, 0]; inn = pick(G, np.array([0.050]), np.array([1.395]), g)[:, 0]; o, n = m['o'], m['n']; q = X[:, o:o + n].copy(); s = np.linspace(0, 1, n)[None, :, None]; q += (at - q[:, -1])[:, None] * s; Y = np.zeros((len(X), n + 14, 3)); Y[:, :n] = q; into = unit(inn - at); up = unit(np.cross(into, unit(q[:, -1] - q[:, -3])) + 1e-6); side = np.cross(into, up)
    for i in range(14): a = 1.0 + i * 0.95; r = 0.0115 if i < 12 else 0.017 + 0.012 * (i - 12); Y[:, n + i] = at + into * (0.004 + 0.0011 * i) + (up * np.cos(a) + side * np.sin(a)) * r - np.array([0, 0.022 * (i - 11) if i > 11 else 0, 0])
    return [tube(book, Y, 0, n + 14, m['thin'], 0.046, 6)]


def slat(pts, wide, thick, seed):                            # 一片劈开的木条：顺着 pts 走，八边的扁截面，两头收窄。返回点、朝向、面、贴图坐标
    r = np.random.default_rng(seed); pts = np.asarray(pts, float); t = unit(np.gradient(pts, axis=0)); x = np.array([1, 0, 0.0]); z = unit(np.cross(x[None], t)); a = np.radians([20, 70, 110, 160, 200, 250, 290, 340, 380]); V, N, UV = [], [], []
    for i, p in enumerate(pts):
        e = i / (len(pts) - 1); w = wide * (0.62 if i == 0 else 0.86 if i == len(pts) - 1 else 1) * (1 + 0.06 * r.normal()); h = thick * (0.55 if i in (0, len(pts) - 1) else 1)
        for k, q in enumerate(a): c, s = np.cos(q), np.sin(q); V.append(p + x * (0.5 * w * c / 0.94) + z[i] * (0.5 * h * s / 0.94)); N.append(unit(x * c * 0.7 + z[i] * s)); UV.append((0.5 + 0.5 * k / 8, 0.15 + 0.6 * e))
    n = len(a); F = []; idx = np.arange(len(pts) * n).reshape(len(pts), n)
    for i in range(len(pts) - 1):
        for k in range(n - 1): F += [[idx[i, k], idx[i, k + 1], idx[i + 1, k + 1]], [idx[i, k], idx[i + 1, k + 1], idx[i + 1, k]]]
    for end, way in ((0, 1), (len(pts) - 1, -1)):             # 两头封口
        c = len(V); V.append(pts[end]); N.append(-t[end] * way); UV.append((0.75, 0.1))
        for k in range(n - 1): F.append([c, idx[end, k + 1], idx[end, k]] if way > 0 else [c, idx[end, k], idx[end, k + 1]])
    return np.array(V), np.array(N), np.array(F), np.array(UV)


def peg_shape(seed, short=False):
    """夹子：两片劈开的木条，头上拿细绳扎着，骑在绳子和布上。原点在绳心，y 朝头，z 是前后"""
    r = np.random.default_rng(seed); top, low = 0.050 + r.uniform(-0.006, 0.010), -0.088 + r.uniform(-0.012, 0.012); parts = []
    for side in (1, -1):
        L = low * (0.35 if short and side > 0 else 1) + r.uniform(-0.006, 0.006); parts.append(slat([(r.normal(0, 0.001), L, side * 0.0325), (0, 0.45 * L, side * 0.0300), (0, 0.004, side * 0.0262), (0, 0.024, side * 0.0150), (r.normal(0, 0.001), top + r.uniform(-0.005, 0.005), side * 0.0080)], 0.0195 + r.uniform(-0.002, 0.003), 0.0072, seed * 7 + side))
    a = np.linspace(0, 2 * np.pi, 9); V, N, UV, F = [], [], [], []                                                                                        # 扎的那几圈细绳
    for i, (y, k) in enumerate(((0.021, 0.80), (0.0245, 1.0), (0.033, 1.02), (0.037, 0.80))):
        for q in a: V.append((0.0125 * k * np.cos(q), y, 0.0185 * k * np.sin(q))); N.append((np.cos(q), (-0.6, -0.1, 0.1, 0.6)[i], np.sin(q))); UV.append((0.5 * q / 6.2832, y * 12))
    for i in range(3):
        for k in range(8): p = i * 9 + k; F += [[p, p + 9, p + 10], [p, p + 10, p + 1]]
    parts.append((np.array(V), unit(np.array(N)), np.array(F), np.array(UV))); out, o = [[], [], [], []], 0
    for V, N, F, UV in parts: out[0].append(V); out[1].append(N); out[2].append(F + o); out[3].append(UV); o += len(V)
    return [np.concatenate(q) for q in out]


def pegs(book, X, line, S, seed, spin=0.0, short=False, G=None):
    """骑在绳子 S 米处的一只夹子；跟着绳走，也跟着底下的布摆"""
    V, N, F, UV = peg_shape(seed, short); r = np.random.default_rng(seed + 50); k = S / line.seg; i = min(int(k), line.n - 2); f = k - i; p = X[:, i] * (1 - f) + X[:, i + 1] * f; along = unit(X[:, min(i + 2, line.n - 1)] - X[:, max(i - 1, 0)]); up = np.broadcast_to(np.array([0, 1, 0.0]), p.shape)
    if G is not None: up = unit(np.stack([p[q] - G[q].reshape(-1, 3)[np.argsort(((G[q].reshape(-1, 3) - p[q] - [0, -0.07, 0]) ** 2).sum(-1))[:14]].mean(0) for q in range(len(p))]) * [1, 1, 1] + np.array([0, 0.03, 0])); w = np.hanning(7); w /= w.sum(); up = unit(sum(w[q] * np.roll(up, q - 3, 0) for q in range(7)))
    lean = r.normal(0, 0.10); a = unit(along - up * (along * up).sum(-1, keepdims=True)); z = np.cross(a, up); up, a = up * np.cos(lean) + a * np.sin(lean), a * np.cos(lean) - up * np.sin(lean)
    if spin: up, z = up * np.cos(spin) + z * np.sin(spin), z * np.cos(spin) - up * np.sin(spin)
    M = np.stack([a, up, z], 1); P = p[:, None] + np.einsum('vk,fkj->fvj', V, M); n = np.einsum('vk,fkj->fvj', N, M); t = unit(np.cross(np.broadcast_to(up[:, None], n.shape), n) + 1e-6); return dict(col=book.add(P, n, t), f=F, uv=UV, n=len(V))


def onb(n):                                                 # 从朝向搭一套左右上下，着色器里那一份要跟这个一模一样
    s = np.where(n[..., 2] >= 0, 1.0, -1.0); p = -1.0 / (s + n[..., 2]); q = n[..., 0] * n[..., 1] * p; return np.stack([1 + s * n[..., 0] ** 2 * p, s * q, -s * n[..., 0]], -1), np.stack([q, s + n[..., 1] ** 2 * p, -n[..., 1]], -1)


def drops(book, L, X, grids):
    """下沿挂着的水珠：每一颗记着挂在布上哪一点、一圈里什么时候掉。大风那一阵甩得多"""
    r = np.random.default_rng(77); at, off, uv, F = [], [], [], []; q = 0
    many = {'a': [(0.22, 1.2), (0.74, 4.95), (1.18, 3.55), (1.63, 9.7), (1.40, 5.10), (2.15, 5.02), (2.42, 4.7), (2.85, 3.80), (3.18, 11.9), (3.02, 5.14), (3.46, 4.86), (3.71, 3.30)], 'b': [(0.35, 3.9), (0.62, 5.08), (0.88, 10.8), (1.44, 4.90), (1.92, 7.4)], 'c': [(0.28, 5.06), (0.70, 12.6), (1.12, 4.2), (0.92, 4.93)]}
    ring = [(np.sin(b) * np.cos(a), np.cos(b), np.sin(b) * np.sin(a)) for b in (0.0, 0.75, 1.5, 2.3, np.pi) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]; T = []
    for i in range(4):
        for k in range(6): a, b, c, d = i * 6 + k, i * 6 + (k + 1) % 6, i * 6 + 6 + (k + 1) % 6, i * 6 + 6 + k; T += ([] if i == 0 else [[a, b, c]]) + ([] if i == 3 else [[a, c, d]])
    for name, lot in many.items():
        W, H = D.SIZE[name]; G, N, _ = grids[name]
        for u, t in lot:
            x, v = np.meshgrid(np.arange(u - 0.035, u + 0.0351, 0.001), np.arange(0, 0.40, 0.001)); on = D.whole(name, x, v) > 0.0008; low = np.where(on.any(0), np.argmax(on, 0), 9999); u, v = x[0, int(low.argmin())], low.min() * 0.001 + 0.001;          # 水往最低的那根线头上聚
            size = r.uniform(0.85, 1.25); P = pick(G, np.array([u]), np.array([v]), 0.022); c = book.add(P, np.broadcast_to(np.array([0, 0, 1.0]), P.shape), np.broadcast_to(np.array([1.0, 0, 0]), P.shape))
            for x in ring: at.append(c); off.append(np.array(x) * size); uv.append((t / D.LOOP, size))
            F += [[a + q for a in f] for f in T]; q += len(ring)
    return dict(name='zc_dry_drop', col=np.array(at), off=np.array(off), f=np.array(F), uv=np.array(uv), n=len(at))


def make():
    L = D.lines(); X = {k: hush(np.load(f'{D.OUT}/{k}.npz')['X']).astype(np.float64) for k in L}; frames = len(X['big']); book = Book(frames); out, small, grids = [], [], {}
    for k, l in L.items():
        for m in l.cloths(): c, grids[m['name']] = cloth(book, X[k], l, m); out.append(c)
        for m in l.meta:
            if m['kind'] == 'rope' and 'thin' in m: small += tied(book, X[k], m, grids['a'][0])
            elif m['kind'] == 'rope': small.append(tube(book, X[k], m['o'], m['n'], m.get('thin', 0.0125), 0.085 if 'thin' not in m else 0.046, 6 if 'thin' not in m else 5))
        for m in l.cloths(): small += [pegs(book, X[k], l, S, 3 + 5 * len(small), G=grids[m['name']][0][:, ::2, ::2], short=(m['name'] == 'b' and q == 1)) for q, S in enumerate(m['pegs'])]
        if k == 'big': small.append(pegs(book, X[k], l, 0.27, 91, spin=0.5))                                                                                # 掉了布的那只，还骑在绳上
    bits = dict(name='zc_dry_bits', cols=np.concatenate([q['col'] + np.arange(q['n']) for q in small]), uv=np.concatenate([q['uv'] for q in small])); o = np.cumsum([0] + [q['n'] for q in small]); bits['f'] = np.concatenate([q['f'] + k for q, k in zip(small, o)]); out.append(bits); out.append(drops(book, L, X, grids))
    P, N, T = [np.concatenate(q, 1) for q in (book.P, book.N, book.T)]; rows = -(-P.shape[1] // WIDE); code = np.round((N * 0.5 + 0.5) * 255).clip(0, 255); nq = unit(code / 255 * 2 - 1); b1, b2 = onb(nq); a = np.arctan2((T * b2).sum(-1), (T * b1).sum(-1)); turn = np.dstack([code.reshape(frames, -1, 3), np.round(np.mod(a / (2 * np.pi), 1) * 256)[..., None] % 256]) if False else np.concatenate([code, (np.round(np.mod(a / (2 * np.pi), 1) * 255))[..., None]], -1)
    M = np.zeros((frames * rows, WIDE, 4), np.float16); R = np.zeros((frames * rows, WIDE, 4), np.uint8); M[..., 3] = 1
    for r in range(rows): w = slice(r * WIDE, min((r + 1) * WIDE, P.shape[1])); n = w.stop - w.start; M[r::rows, :n, :3] = P[:, w]; R[r::rows, :n] = turn[:, w].astype(np.uint8)
    pieces, info = [], dict(rows=rows, frames=frames, fps=D.FPS, wide=WIDE, box={})
    for q in out:
        col = q.get('cols'); col = (q['col'] + np.arange(q['n']) if np.isscalar(q['col']) else q['col']) if col is None else col; p, n, t = P[0][col], N[0][col], T[0][col]; mine = P[:, np.unique(col)]; lo, hi = mine.min((0, 1)) - 0.03, mine.max((0, 1)) + 0.03
        if 'off' in q: p = q['off']; n = unit(q['off']); lo[1] = -0.1; t = unit(np.cross([0, 1, 0.02], n) + 1e-6)
        info['box'][q['name']] = [float(x) for x in (*lo, *(hi - lo))]; uv2 = np.stack([(col % WIDE) / WIDE, (col // WIDE) / rows], -1); pieces.append((q['name'], dict(v=p, n=n, t=np.concatenate([t, np.ones((len(t), 1))], 1), uv=q['uv'], uv2=uv2, f=q['f']))); print('    %s　%d 个三角　%d 个点' % (q['name'], len(q['f']), len(col)))
    write(os.path.join(KIT, 'models', 'zc_dry.glb'), pieces); tmp = '/tmp/taper-props/dry'; M.tofile(tmp + '/move.bin'); R.tofile(tmp + '/turn.bin'); json.dump(dict(info, high=frames * rows, out=os.path.join(KIT, 'models')), open(tmp + '/pack.json', 'w'))
    here = os.path.dirname(os.path.abspath(__file__)); godot = os.environ.get('GODOT') or sorted(glob.glob(os.path.expanduser('~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64')))[-1]; subprocess.run([godot, '--headless', '--path', here + '/stage', '--script', 'res://dry_pack.gd', '--', tmp], check=True, stdout=subprocess.DEVNULL)
    print('一共 %d 个点，%d 格，走法图 %d×%d；%s' % (P.shape[1], frames, WIDE, frames * rows, '　'.join('%s %.1f MB' % (os.path.basename(f), os.path.getsize(f) / 1e6) for f in sorted(glob.glob(KIT + '/models/zc_dry*')))))


def write(path, pieces):                                     # 跟 lib.write_glb 一样，多一套贴图坐标，一个网格一种材质
    import struct
    blob, views, acc, meshes, nodes, mats = b'', [], [], [], [], []

    def put(a, target, kind, comp, ends=False):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob += a.tobytes(); d = {'bufferView': len(views) - 1, 'componentType': comp, 'count': int(a.size if kind == 'SCALAR' else a.shape[0]), 'type': kind}
        if ends: d['min'], d['max'] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        acc.append(d); return len(acc) - 1
    f4 = lambda a: np.ascontiguousarray(a, np.float32)
    for name, m in pieces:
        at = {'POSITION': put(f4(m['v']), 34962, 'VEC3', 5126, True), 'NORMAL': put(f4(m['n']), 34962, 'VEC3', 5126), 'TANGENT': put(f4(m['t']), 34962, 'VEC4', 5126), 'TEXCOORD_0': put(f4(m['uv']), 34962, 'VEC2', 5126), 'TEXCOORD_1': put(f4(m['uv2']), 34962, 'VEC2', 5126)}
        ix = put(np.ascontiguousarray(m['f'].reshape(-1), np.uint32), 34963, 'SCALAR', 5125); mats.append({'name': m.get('mat', 'zc_dry_bits' if name == 'zc_dry_drop' else name), 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [0.12, 0.12, 0.12, 1], 'metallicFactor': 0, 'roughnessFactor': 0.8}}); meshes.append({'name': name, 'primitives': [{'attributes': at, 'indices': ix, 'material': len(mats) - 1}]}); nodes.append({'name': name, 'mesh': len(meshes) - 1})
    doc = {'asset': {'version': '2.0', 'generator': 'taper props'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes, 'materials': mats, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob) + (-len(blob) % 4)}]}
    js = json.dumps(doc, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); blob += b'\0' * (-len(blob) % 4); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as h: h.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


if __name__ == '__main__': make()
