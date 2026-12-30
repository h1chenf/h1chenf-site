#!/usr/bin/env python3
"""编出来的筐专用的烘法：ruin_seen.py zc_ruin_cage [make.py 的那些参数照给；只看网格不烘加 --mesh 文件.npz]。
荆条又细又圆，跟石头混在一起减面，近看就塌成三棱的刺。这里换个做法：石头照旧减面；荆条顺着当中那条线一根一根扫成圆条子；
再从镜头和光会来的那些方向看一遍，哪个方向都露不出来的三角不要，省下的面全给看得见的弯。贴图还是照整件的形烘。
形状那边要有：<件>_stones.cpp（只有石头和土），<件>.cpp 里的 lines_out（每根条子当中那条线）。"""
import runpy, subprocess, sys
import ctypes as C
import lib
from lib import *

FINE, COARSE = dict(sides=6, bend=0.0038, dens=335.0), dict(sides=4, bend=0.0100, dens=130.0)      # 镜头看得见的、只有光照得到的：几棱、弯处差多少米就加一圈、一米几个像素（2048 的图）
NORMALS = []
fp, ip = np.ctypeslib.ndpointer(np.float32, flags='C'), np.ctypeslib.ndpointer(np.int32, flags='C')


def eyes():
    way = lambda az, el: [np.sin(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el)), np.cos(np.radians(az)) * np.cos(np.radians(el))]
    cam = [way(a, e) for a in (-55, -40, -26, -13, 0, 13, 26, 40, 55) for e in (-4, 8, 20)]
    sun = [way(147 + a, 33 + e) for a in (-34, -17, 0, 17, 34) for e in (-11, 0, 11)]               # 光从右后上方来：(0.45, 0.55, -0.70)
    main = [way(a, e) for a in (-34, -17, 0, 17, 34) for e in (2, 14)]
    return np.float32(cam), np.float32(sun), np.float32(main)


def seen(v, f, dirs, px=0.003):
    so = os.path.join(OUT, 'ruin_seen.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(os.path.join(HERE, 'ruin_seen.cpp')):
        subprocess.run(['g++', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-std=c++17', '-o', so, os.path.join(HERE, 'ruin_seen.cpp')], check=True)
    L = C.CDLL(so)
    L.seen.argtypes = [C.c_int, fp, C.c_int, ip, C.c_int, fp, C.c_float, ip]
    out = np.zeros(len(f), np.int32)
    L.seen(len(v), np.ascontiguousarray(v, np.float32), len(f), np.ascontiguousarray(f, np.int32), len(dirs), np.ascontiguousarray(dirs, np.float32), px, out)
    return out


def lines(L):
    L.lines_out.argtypes = [fp, C.c_int]
    buf = np.zeros(2000000, np.float32)
    n, at, out = L.lines_out(buf, len(buf)), 0, []
    while at < n:
        m, ring = int(buf[at]), buf[at + 1] > 0
        q = buf[at + 2:at + 2 + 7 * m].reshape(m, 7).astype(np.float64)
        at += 2 + 7 * m
        out.append((q[:, :3], q[:, 3], q[:, 4:], ring))
    return out


def near(L, p):
    L.what_near.argtypes = [C.c_int, fp, fp]
    o = np.zeros((len(p), 3), np.float32)
    L.what_near(len(p), np.ascontiguousarray(p, np.float32), o)
    return o[:, 0]


unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def pick(P, bend, longest):
    """弯得多的地方多留几个点，直的地方少留"""
    keep, todo = {0, len(P) - 1}, [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        u, L = P[b] - P[a], np.linalg.norm(P[b] - P[a])
        q = P[a + 1:b] - P[a]
        off = np.linalg.norm(q - np.outer(np.clip(q @ u / max(L * L, 1e-12), 0, 1), u), axis=1)
        k = a + 1 + int(off.argmax()) if off.max() > bend else (a + b) // 2 if np.linalg.norm(np.diff(P[a:b + 1], axis=0), axis=1).sum() > longest else None
        if k is not None:
            keep.add(k); todo += [(a, k), (k, b)]
    return sorted(keep)


class tube:
    """一根条子：一圈一圈的点。角度从朝筐外头那边数起"""
    def __init__(s, L, P, W, O, ring, how):
        s.how, n = how, how['sides']
        s.ends = (ring in (False, 'head'), ring in (False, 'tail'))        # 哪一头是真断口
        T = unit(np.gradient(np.concatenate([P[-2:-1], P, P[1:2]]), axis=0)[1:-1] if ring is True else np.gradient(P, axis=0))
        if True:                                                           # 真断的那头顺着往外找到断在哪儿
            far = lambda p, t, w: next((x for x in np.arange(0.0, 0.040, 0.002) if near(L, (p + t * x)[None])[0] > -0.0015), 0.0)
            P = P.copy()
            if s.ends[0]: P[0] -= T[0] * (far(P[0], -T[0], W[0]) - 0.25 * W[0])
            if s.ends[1]: P[-1] += T[-1] * (far(P[-1], T[-1], W[-1]) - 0.25 * W[-1])
        k = pick(P, how['bend'], 0.42)
        P, W, O, T = P[k], W[k], O[k], T[k]
        N = unit(O - T * np.einsum('ij,ij->i', O, T)[:, None]); B = np.cross(T, N)
        a = np.arange(n) * 2 * np.pi / n
        D = np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]      # 圈、棱、xyz
        r = np.linspace(0.62, 1.34, 19)
        d = near(L, (P[:, None, None] + D[:, :, None] * (W[:, None, None] * r[None, None])[..., None]).reshape(-1, 3)).reshape(len(P), n, len(r))
        hit = d > 0
        first = np.where(hit.any(2), r[hit.argmax(2)], 1.0)                                      # 贴着石头、贴着别的条子的那一面找不着，照圆的算
        first = first.clip(0.72, 1.24) * (np.pi / (n * np.sin(np.pi / n)))
        s.V, s.D, s.T, s.W, s.P, s.k = P[:, None] + D * (W[:, None] * first)[..., None], D, T, W, P, np.array(k)
        for side, at, way in ((0, 0, -1.0), (1, -1, 1.0)):                                          # 断口是斜的，不是一刀切平的管子
            if s.ends[side]:
                turn = float(np.abs(P[at] * [37.1, 91.7, 53.3]).sum() % (2 * np.pi))
                s.V[at] = P[at] + (s.V[at] - P[at]) * 0.84 + T[at] * way * W[at] * (0.10 + 0.80 * np.cos(a - turn))[:, None]

    def tris(s):
        m, n = s.V.shape[:2]
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij')
        i, j, q = i.ravel(), j.ravel(), (j.ravel() + 1) % n
        a, b, c, d = i * n + j, (i + 1) * n + j, i * n + q, (i + 1) * n + q
        f = np.stack([np.stack([a, c, b], 1), np.stack([c, d, b], 1)], 1).reshape(-1, 3)         # 一格两个三角，挨着放
        v = s.V.reshape(-1, 3)
        v = np.concatenate([v, [s.P[0] - s.T[0] * s.W[0] * 0.22, s.P[-1] + s.T[-1] * s.W[-1] * 0.22]])      # 两头的断口
        e = np.arange(n)
        f = np.concatenate([f, np.stack([(e + 1) % n, e, np.full(n, m * n)], 1), np.stack([(m - 1) * n + e, (m - 1) * n + (e + 1) % n, np.full(n, m * n + 1)], 1)])
        return v.astype(np.float32), f.astype(np.int32)


def out_side(t):
    """棱的顺序对不对：面要朝外"""
    v, f = t.tris(); m, n = t.V.shape[:2]
    g = f[:2 * (m - 1) * n]
    c = np.cross(v[g[:, 1]] - v[g[:, 0]], v[g[:, 2]] - v[g[:, 0]])
    return np.einsum('ij,ij->', c, np.repeat(t.D[:-1].reshape(-1, 3), 2, 0)) > 0


def strips(t, ok, scale, piece=0.55):
    """看得见的那些格子拆成一段一段的条：(点, 三角, 条子上的位置（像素）, 条子多长多高, 拆开以前是哪个点)，另给每个点的朝向"""
    m, n = t.V.shape[:2]
    grid, ends = ok[:(m - 1) * n].reshape(m - 1, n), ok[(m - 1) * n:]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(t.P, axis=0), axis=1))])
    dens, out, a = t.how['dens'] * scale, [], 0
    while a < m - 1:
        b = a + 1
        while b < m - 1 and along[b + 1] - along[a] < piece:
            b += 1
        g = grid[a:b]
        cap0, cap1 = a == 0 and ends[0], b == m - 1 and ends[1]
        if not g.any() and not cap0 and not cap1:
            a = b; continue
        col = g.any(0) | cap0 | cap1
        if col.all():
            j0, wide = 0, n
        else:                                                                                        # 看得见的那几棱最少占多宽
            best = min(((max(((j - s) % n for j in np.flatnonzero(col))) + 1, s) for s in np.flatnonzero(col)))
            wide, j0 = best
        c = (j0 + np.arange(wide + 1)) % n
        ring = np.linalg.norm(np.diff(t.V[a:b + 1][:, np.concatenate([c, c[:1]])], axis=1), axis=2)[:, :wide].mean(0)
        up = np.concatenate([[0], np.cumsum(ring)]) * dens
        V_ = t.V[a:b + 1][:, c].reshape(-1, 3); N_ = t.D[a:b + 1][:, c].reshape(-1, 3)
        x0 = t.W[a] * dens if cap0 else 0.0
        X = x0 + (along[a:b + 1] - along[a]) * dens
        U = np.stack([np.repeat(X, wide + 1), np.tile(up, b - a + 1)], 1)
        S = (np.arange(a, b + 1)[:, None] * n + c[None]).ravel()
        i, j = np.nonzero(g[:, c[:wide]])
        o = i * (wide + 1) + j
        F_ = np.stack([np.stack([o, o + 1, o + wide + 1], 1), np.stack([o + 1, o + wide + 2, o + wide + 1], 1)], 1).reshape(-1, 3)
        long = X[-1]
        for cap, at, way, x, side in ((cap0, a, -1.0, 0.0, 0), (cap1, b, 1.0, X[-1] + t.W[b] * dens, 1)):
            if not cap:
                continue
            k = len(V_); face = t.T[at] * way
            rim = t.V[at][c]; tip = t.P[at] + face * t.W[at] * 0.22
            V_ = np.concatenate([V_, rim, np.repeat(tip[None], wide, 0)])
            N_ = np.concatenate([N_, unit(0.45 * t.D[at][c] + face), np.repeat(face[None], wide, 0)])
            edge = X[0] if side == 0 else X[-1]
            U = np.concatenate([U, np.stack([np.full(wide + 1, edge), up], 1), np.stack([np.full(wide, x), 0.5 * (up[1:] + up[:-1])], 1)])
            S = np.concatenate([S, m * n + 2 + side * n + c, np.full(wide, m * n + side)])
            e = np.arange(wide)
            F_ = np.concatenate([F_, np.stack([k + e + 1, k + e, k + wide + 1 + e], 1) if side == 0 else np.stack([k + e, k + e + 1, k + wide + 1 + e], 1)])
            long = max(long, x)
        q, back = np.unique(F_, return_inverse=True)
        out.append(((V_[q].astype(np.float32), back.reshape(-1, 3).astype(np.int32), U[q], (float(long), float(max(up[-1], 3.0))), S[q]), N_[q]))
        a = b
    return out


def build(s, faces, step, window, least):
    t0 = time.time()
    say = lambda x: print('    %4.0f 秒　%s' % (time.time() - t0, x), flush=True)
    L = s.L
    rough = Shape(s.name + '_stones').mesh_raw(step, window, least)
    say('石头和土：%d 个三角' % len(rough[1]))
    cam, sun, main = eyes()
    got = []
    for P, W, O, ring in lines(L):                                                                   # 埋在土里的那截不要
        ok = P[:, 1] > window[1][0] + 0.03 if window and 1 in window else np.ones(len(P), bool)
        if ok.sum() > 2:
            got.append((P[ok], W[ok], O[ok], ring) if not ring else (P, W, O, ring))
    err = np.concatenate([near(L, P) + W for P, W, O, r in got])
    say('%d 根条子，当中那条线跟形状差 %.1f 毫米（中位）' % (len(got), 1000 * np.median(np.abs(err))))
    T = [tube(L, *g, FINE) for g in got]
    flip = [not out_side(t) for t in T]
    assert not any(flip), '有 %d 根面朝里' % sum(flip)
    def crowd(T):
        V_, F_, at, nv = [rough[0]], [rough[1]], [], len(rough[0]); nf = len(rough[1])
        for t in T:
            v, f = t.tris(); V_.append(v); F_.append(f + nv); at.append((nf, nf + len(f))); nv += len(v); nf += len(f)
        return np.concatenate(V_), np.concatenate(F_).astype(np.int32), at
    v, f, at = crowd(T)
    a = seen(v, f, main)
    # 从前头左右三十来度看不见的那一段（筐的后半圈）换粗的，两段搭着一格，看不出接头
    cut = []
    for t, (P, W, O, ring), (x, y) in zip(T, got, at):
        m, n = t.V.shape[:2]
        hot = np.zeros(len(P), bool)
        full = np.linalg.norm(np.diff(t.P, axis=0), axis=1) * (t.W[1:] + t.W[:-1]) / 0.003 ** 2 * len(main)      # 一点不挡的话该占多少像素
        for i in np.flatnonzero(a[x:x + 2 * (m - 1) * n].reshape(m - 1, -1).sum(1) >= 0.22 * full):
            hot[t.k[i]:t.k[i + 1] + 1] = True
        for _ in range(4):                                                                           # 往两头多让一点
            hot |= (np.roll(hot, 1) | np.roll(hot, -1)) if ring else np.concatenate([[False], hot[:-1]]) | np.concatenate([hot[1:], [False]])
        if hot.all() or not hot.any():
            cut.append(t if hot.all() else tube(L, P, W, O, ring, COARSE)); continue
        if ring:                                                                                     # 圈从一处变粗细的地方断开
            z = int(np.flatnonzero(hot[:-1] != hot[1:])[0]) + 1; o = np.r_[np.arange(z, len(P)), np.arange(z)]
            P, W, O, hot = P[o], W[o], O[o], hot[o]
        e = np.r_[0, np.flatnonzero(hot[:-1] != hot[1:]) + 1, len(P)]
        for q, (c, d) in enumerate(zip(e[:-1], e[1:])):
            o = np.arange(c, d + 1) if ring and d == len(P) else np.arange(c, min(d + 1, len(P)))
            o = o % len(P)
            if len(o) > 2:
                cut.append(tube(L, P[o], W[o], O[o], 'mid' if ring or 0 < q < len(e) - 2 else 'head' if q == 0 else 'tail', FINE if hot[c] else COARSE))
    T = cut
    v, f, at = crowd(T)
    a, b = seen(v, f, cam), seen(v, f, sun)
    say('看过一遍：%d 根细扫，%d 根粗扫' % (sum(t.how is FINE for t in T), sum(t.how is COARSE for t in T)))
    s.strips = []
    for t, (x, y) in zip(T, at):
        m, n = t.V.shape[:2]; k = 2 * (m - 1) * n
        px, lit = a[x:y], b[x:y]
        full = np.repeat(np.linalg.norm(np.diff(t.P, axis=0), axis=1) * (t.W[1:] + t.W[:-1]) * np.sin(np.pi / n) / 0.003 ** 2, n)      # 这一格正对着看该占多少像素
        ok = (px[:k].reshape(-1, 2).sum(1) >= 0.9 * full) | (lit[:k].reshape(-1, 2).sum(1) >= 2.5 * full)      # 所有方向加起来连一格都不到的，不要
        g = ok.reshape(m - 1, n); up = np.zeros_like(g)                                              # 夹在两个看得见的当中的也留下，免得一格一格的洞
        up[1:-1] = g[:-2] & g[2:]; g |= up | (np.roll(g, 1, 1) & np.roll(g, -1, 1))
        ends = [t.ends[0] and px[k:k + n].sum() >= 3, t.ends[1] and px[k + n:].sum() >= 3]
        s.strips.append((t, np.concatenate([g.ravel(), ends])))
    many = sum(2 * int(o[:-2].sum()) + t.V.shape[1] * int(o[-2:].sum()) for t, o in s.strips)
    # 石头：看不见的去掉；隔着荆条看的、只有光照得到的，凹凸压浅了再减面，省下的面给露在外头的
    vs, fs_ = rough
    c, w = seen(vs, fs_, main)[:len(fs_)], a[:len(fs_)] + b[:len(fs_)]
    keep = np.ones(len(fs_), bool)                                                                   # 先整块减面再去掉看不见的：先开了口子，口子边上的三角减不动
    import fast_simplification as fs
    from scipy.sparse import coo_matrix, diags
    from scipy.spatial import cKDTree
    v2, f2 = tidy(vs, fs_[keep])
    d = seen(v, f, main)[:len(fs_)]
    num, den = np.zeros(len(vs)), np.zeros(len(vs))
    for q in range(3):
        np.add.at(num, fs_[keep][:, q], d[keep]); np.add.at(den, fs_[keep][:, q], c[keep])
    back = np.unique(fs_[keep])
    num, den = num[back], den[back]
    e = np.concatenate([f2[:, [0, 1]], f2[:, [1, 2]], f2[:, [2, 0]]])
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(v2), len(v2))).tocsr()
    A.data[:] = 1; A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(12):
        num, den = A @ num, A @ den
    open_ = np.clip((num / np.maximum(den, 1e-9) - 0.35) / 0.45, 0, 1) * (den > 0.4)                  # 1 露着，0 隔着荆条或者从前头看不见
    soft = v2.astype(np.float64)
    for _ in range(40):
        soft = A @ soft
    flat = 0.16 + 0.84 * open_ + 0.16 * (den > 0.4) * (1 - open_)
    warp = (soft + flat[:, None] * (v2 - soft)).astype(np.float32)
    v3_, f3 = fs.simplify(warp, f2, target_count=max(faces - many, 3000), agg=4.6)
    v3_, f3 = tidy(np.asarray(v3_, np.float32), np.asarray(f3, np.int32))
    near_ = cKDTree(warp).query(v3_)[1]
    n_all = len(f2)
    v2, f2 = (v3_ + (v2[near_] - warp[near_])).astype(np.float32), f3
    p = seen(np.concatenate([v2, v[len(vs):]]), np.concatenate([f2, f[len(fs_):] - len(vs) + len(v2)]).astype(np.int32), np.concatenate([cam, sun]))[:len(f2)] > 0
    f2 = f2[p]; v2, f2 = tidy(v2, f2)
    say('条子 %d 个三角，石头和土 %d 个（%d 里头看得见的 %d，露着的占 %.0f%%）' % (many, len(f2), len(fs_), n_all, 100 * open_.mean()))
    for h in (FINE, COARSE):
        q = [(t, o) for t, o in s.strips if t.how is h]
        say('    %s：%d 段，%d 圈，%d 格里留 %d' % ('细扫' if h is FINE else '粗扫', len(q), sum(t.V.shape[0] for t, o in q), sum(len(o) for t, o in q), sum(o.sum() for t, o in q)))
    return v2, f2


def mesh_raw(s, step, window, least):
    from scipy.ndimage import gaussian_filter
    from skimage.measure import marching_cubes
    lo, hi = s.lo.copy(), s.hi.copy()
    for k, (a, b) in (window or {}).items():
        lo[k], hi[k] = a, b
    n = np.ceil((hi - lo) / step - 1e-3).astype(int) + 1
    g = np.zeros(int(np.prod(n)), np.float32)
    s.L.grid(*[float(x) for x in lo], step, int(n[0]), int(n[1]), int(n[2]), g)
    v, f, _, _ = marching_cubes(gaussian_filter(g.reshape(n[2], n[1], n[0]), 0.6, mode='nearest'), 0.0)
    v, f = (v[:, ::-1] * step + lo).astype(np.float32), f[:, ::-1].astype(np.int32)
    if signed(v, f) < 0:
        f = f[:, ::-1].copy()
    return biggest(v, f, least)


def mesh(s, faces, step=0.008, smooth=0.6, close=False, window=None, front=False, thick=False, least=0.02):
    return build(s, faces, step, window, least)


def sweep(s, dens=620.0, dens_thin=330.0):
    out = []
    for t, ok in s.strips:
        for strip, n in strips(t, ok, dens / 620.0):
            out.append(strip); NORMALS.append(n)
    return out


def normals(v, f, src, hard=50.0):
    n = old_normals(v, f, src, hard)
    mine = np.concatenate(NORMALS)
    n[-len(mine):] = mine                                                  # 条子的朝向照圆的算，拆开的地方、去掉背面的边上都接得顺
    return n


def bake(*a, **k):
    return old_bake(*a, **dict(k, reach=0.016))                            # 从面外头一厘米半往里找：再远，石头上会找着旁边的荆条


import time
Shape.mesh_raw, Shape.mesh, Shape.sweep = mesh_raw, mesh, sweep
old_normals, old_bake, lib.normals, lib.bake = lib.normals, lib.bake, normals, bake
if __name__ == '__main__':
    if '--mesh' in sys.argv:
        i = sys.argv.index('--mesh')
        p = runpy.run_path(os.path.join(HERE, 'sets', 'ruins.py'))['SETS'][sys.argv[1]]['pieces'][0]
        s = Shape(p['src'])
        v, f = s.mesh(p['faces'], p['step'], window=p.get('window'), least=p.get('least', 0.02))
        V_, F_, nv = [v], [f], len(v)
        for x in s.sweep(620.0 * 1.0):
            V_.append(x[0]); F_.append(x[1] + nv); nv += len(x[0])
        n = np.concatenate([smooth_normals(v, f)] + NORMALS)
        np.savez(sys.argv[i + 1], v=np.concatenate(V_), f=np.concatenate(F_), n=n)
        print('一共 %d 个三角' % sum(len(x) for x in F_))
        raise SystemExit
    sys.argv[0] = 'make.py'
    runpy.run_path(os.path.join(HERE, 'make.py'), run_name='__main__')
