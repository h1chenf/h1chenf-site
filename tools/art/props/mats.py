"""篾席：竹篾一经一纬编的，弯在篷架子上。破洞、毛边不是抠出来的，是一根根篾断在那儿：
席面只有经纬都还在的格子；只剩一根的，是一条翘出来、耷拉下来的篾头。
坐标：a 绕着篷弯过去（米，从这边脚下量起），l 顺着船长。面 0 朝外、1 朝里、2 往后是边，1000 往后是篾头。"""
from rig import *
from scipy import ndimage


def noise(seed, n=64):
    """平滑的一维乱数：f(x)，一个单位一个疙瘩"""
    r = np.random.default_rng(seed).uniform(-1, 1, 4096)
    def f(x):
        x = np.asarray(x, float) + 512.0
        i = np.floor(x).astype(int); t = x - i; t = t * t * (3 - 2 * t)
        return r[i % 4096] * (1 - t) + r[(i + 1) % 4096] * t
    return f


def noise2(seed):
    r = np.random.default_rng(seed).uniform(-1, 1, (256, 256))
    def f(x, y):
        x, y = np.asarray(x, float) + 60, np.asarray(y, float) + 60
        i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = lambda a, b: r[a % 256, b % 256]
        return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v
    return f


def mat(k, P, A, L, w=0.028, h=0.006, holes=(), feet=(0.02, 0.02), ends=(0.02, 0.02), stub=0.08, alive=0.14, block=(4, 6), seed=0, piece='_a', limp=1.0, gone=None, dens=1.0, under=0.55, **kw):
    """P(a, l) 是席子当中那层在哪（a、l 是数组，返回 …×3；稍微出界也要答得出来）。
    holes：[(a, l, 半径 a 向, 半径 l 向)]；feet、ends：两脚、两头各烂掉多深（一个数，或者一串 (走到几成, 多深)）；stub 断篾头平均多长；alive 洞里几成的篾还没断；gone(a, l) > 0 的地方整片没有"""
    rng = np.random.default_rng(k.seed * 977 + seed * 31 + 5)
    NA, NL = max(int(round(A / w)), 4), max(int(round(L / w)), 4)
    wa, wl = A / NA, L / NL
    ca, cl = (np.arange(NA) + 0.5) * wa, (np.arange(NL) + 0.5) * wl
    AA, LL = np.meshgrid(ca, cl, indexing='ij')
    n1, n2 = noise2(k.seed * 7 + seed + 1), noise2(k.seed * 7 + seed + 2)
    hurt = np.full((NA, NL), -9.0)
    for a0, l0, ra, rl in holes:
        d = 1 - np.sqrt(((AA - a0) / ra) ** 2 + ((LL - l0) / rl) ** 2) + 0.34 * n1(AA * 9, LL * 9) + 0.20 * n2(AA * 24, LL * 24)
        hurt = np.maximum(hurt, d)
    e = [noise(k.seed * 13 + seed * 5 + i) for i in range(4)]
    ragged = lambda f, x, d: (d if np.isscalar(d) else np.interp(x / x[-1], *np.array(d, float).T)) * np.clip(0.75 + 0.55 * f(x * 3.1) + 0.45 * f(x * 9.7 + 40), 0.0, 1.8)
    side = np.maximum(np.maximum(ragged(e[0], cl, feet[0])[None] - AA, AA - (A - ragged(e[1], cl, feet[1])[None])), np.maximum(ragged(e[2], ca, ends[0])[:, None] - LL, LL - (L - ragged(e[3], ca, ends[1])[:, None])))      # > 0：烂掉的边上
    if gone is not None:
        side = np.maximum(side, np.asarray(gone(AA, LL)))
    # 一根篾断在哪儿：各断各的
    tw, tf = rng.uniform(-0.22, 0.30, (NA, 1)), rng.uniform(-0.22, 0.30, (1, NL))
    tw[rng.random((NA, 1)) < alive], tf[rng.random((1, NL)) < alive] = 9.0, 9.0
    sw, sf = [np.minimum(rng.exponential(stub * 0.45, q) + (rng.random(q) < 0.16) * rng.uniform(0.6, 2.2, q) * stub, 0.30) for q in ((NA, 1), (1, NL))]
    warp, weft = (hurt < tw) & (side < sw), (hurt < tf) & (side < sf)            # 经：顺着 l；纬：绕着 a
    both = warp & weft & (hurt < 0.12) & (side < 0.012)
    lab, n = ndimage.label(both)
    if n > 1:
        size = ndimage.sum(both, lab, range(1, n + 1)); both = np.isin(lab, 1 + np.flatnonzero(size >= max(30, 0.02 * size.max())))
    # 一格宽的独苗不留
    both = ndimage.binary_opening(both, np.ones((2, 2)))

    # ---- 席面：整片的格子拼成大块，边上的才细 ----
    rect, done = [], ~both
    for i0 in range(0, NA, block[0]):
        for j0 in range(0, NL, block[1]):
            i1, j1 = min(i0 + block[0], NA), min(j0 + block[1], NL)
            sub = ~done[i0:i1, j0:j1]
            while sub.any():                                           # 剩下的里头挑最大的一块长方
                best = (0,)
                for a in range(sub.shape[0]):
                    run = np.ones(sub.shape[1], bool)
                    for b in range(a, sub.shape[0]):
                        run &= sub[b]
                        x = np.flatnonzero(np.diff(np.r_[0, run.astype(int), 0]))
                        for s, t in zip(x[::2], x[1::2]):
                            z = (b - a + 1) * (t - s)
                            if z > best[0]: best = (z, a, b + 1, s, t)
                _, a, b, s, t = best
                sub[a:b, s:t] = False; rect.append((i0 + a, i0 + b, j0 + s, j0 + t))
    corner = {c for a, b, s, t in rect for c in ((a, s), (a, t), (b, s), (b, t))}
    vid, pt = {}, []
    def V_(i, j):
        if (i, j) not in vid: vid[(i, j)] = len(pt); pt.append((i * wa, j * wl))
        return vid[(i, j)]
    tri = []
    for a, b, s, t in rect:
        loop = [(i, s) for i in range(a, b) if (i, s) in corner] + [(b, j) for j in range(s, t) if (b, j) in corner] + [(i, t) for i in range(b, a, -1) if (i, t) in corner] + [(a, j) for j in range(t, s, -1) if (a, j) in corner]
        ids = [V_(*c) for c in loop]
        if len(ids) == 4:
            tri += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])] if (a + s) % 2 else [(ids[0], ids[1], ids[3]), (ids[1], ids[2], ids[3])]
        else:
            c = len(pt); pt.append(((a + b) / 2 * wa, (s + t) / 2 * wl))
            tri += [(ids[q], ids[(q + 1) % len(ids)], c) for q in range(len(ids))]
    pt, tri = np.array(pt), np.array(tri)
    def at(q):
        """当中那层在哪、朝外是哪边"""
        q = np.asarray(q, float); x = P(q[..., 0], q[..., 1]); d = 1e-3
        n = unit(np.cross(P(q[..., 0], q[..., 1] + d) - P(q[..., 0], q[..., 1] - d), P(q[..., 0] + d, q[..., 1]) - P(q[..., 0] - d, q[..., 1])))
        return x, n
    X, N = at(pt)
    m = len(pt)
    lp = np.concatenate([np.c_[pt, np.full(m, h)], np.c_[pt, np.full(m, -h)]])
    wp = np.concatenate([X + N * h, X - N * h])
    T = [tri, tri[:, ::-1] + m]; UV = [pt[tri], pt[tri[:, ::-1]]]; CH = [np.zeros(len(tri), int), np.ones(len(tri), int)]
    # 三角朝哪边对一对：正面要朝外
    f = tri; g = np.einsum('ij,ij->i', np.cross(wp[f[:, 1]] - wp[f[:, 0]], wp[f[:, 2]] - wp[f[:, 0]]), N[f[:, 0]])
    if (g < 0).mean() > 0.5:
        T = [tri[:, ::-1], tri + m]; UV = [pt[tri[:, ::-1]], pt[tri]]
    # ---- 边：绕着烂口走一圈，一条连着的窄带 ----
    pad = np.pad(both, 1)
    nxt = {}
    for i in range(NA + 1):
        for j in range(NL + 1):
            if j < NL and pad[i, j + 1] != pad[i + 1, j + 1]:          # 沿着 l 走的一条格边
                (nxt.setdefault((i, j), []).append((i, j + 1)) if pad[i + 1, j + 1] else nxt.setdefault((i, j + 1), []).append((i, j)))
            if i < NA and pad[i + 1, j] != pad[i + 1, j + 1]:
                (nxt.setdefault((i + 1, j), []).append((i, j)) if pad[i + 1, j + 1] else nxt.setdefault((i, j), []).append((i + 1, j)))
    base, edge_v, edge_l = 2 * m, [], []
    ch = 2
    while nxt:
        s = next(iter(nxt)); path = [s]
        while True:
            q = nxt[path[-1]]; z = q.pop()
            if not q: del nxt[path[-1]]
            path.append(z)
            if z == s: break
        p2 = [c for c in path if c in corner]
        if len(p2) < 3: continue
        if p2[0] != p2[-1]: p2.append(p2[0])
        run = 0.0
        for c, d in zip(p2[:-1], p2[1:]):
            step = np.hypot((d[0] - c[0]) * wa, (d[1] - c[1]) * wl)
            ids = [vid[c], vid[d], vid[d] + m, vid[c] + m]
            q = np.array([(run, h), (run + step, h), (run + step, -h), (run, -h)])
            b = base + len(edge_v)
            edge_v += ids
            edge_l += [(*pt[z % m], 30.0) for z in ids]
            T.append(np.array([(b, b + 1, b + 2), (b, b + 2, b + 3)])); UV.append(np.array([q[[0, 1, 2]], q[[0, 2, 3]]])); CH.append(np.full(2, ch))
            run += step
        ch += 1
    if edge_v:
        lp = np.concatenate([lp, np.array(edge_l)]); wp = np.concatenate([wp, wp[np.array(edge_v)]])
    # 边上的三角也要朝外：拿离席面当中最远的那个方向对
    # ---- 篾头：只剩经或者只剩纬的那一段 ----
    LV, LW, base = [], [], len(lp)
    nr = 0
    def strip(kind, i, j0, j1, tie0, tie1):
        """kind 1 经（i 是第几根，j0..j1 顺着 l），2 纬"""
        nonlocal nr
        c = (i + 0.5) * (wa if kind == 1 else wl); W = (wa if kind == 1 else wl) * rng.uniform(0.60, 0.86) / 2; u = wl if kind == 1 else wa
        s0, s1 = j0 * u, j1 * u
        lift = h * rng.choice([-0.9, 0.9])
        if not (tie0 or tie1): return
        free = not (tie0 and tie1)
        length = s1 - s0
        if length < 0.5 * u or free and length < 1.2 * u and rng.random() < 0.45: return
        if tie0: s0 -= 0.9 * u
        if tie1: s1 += 0.9 * u
        ns = 2 if not free and length > 0.10 else 1 if length < 0.06 else int(np.clip(np.ceil(length / 0.085), 1, 3))
        S = np.linspace(s0, s1, ns + 1)
        if not tie0: S = S[::-1]                                         # 从连着的那头往外走
        q = np.stack([np.full(len(S), c), S], 1) if kind == 1 else np.stack([S, np.full(len(S), c)], 1)
        X, N = at(q)
        d = unit(X[1] - X[0])
        X = X + N * lift
        if free:                                                         # 松了的那头：自己先翘一翘，再往下耷拉
            z = np.maximum(np.abs(S - S[0]) - 0.9 * u, 0)
            X = X[0] + d * np.abs(S - S[0])[:, None]
            bend, sway = rng.normal(0.3, 1.2) * limp * min(1.0, 0.09 / max(length, 0.01)), rng.normal(0, 0.9)
            acr = unit(np.cross(N[0], d))
            X = X + N[0] * (bend * z ** 2)[:, None] + acr * (sway * z ** 2)[:, None] + np.array([0, -1.0, 0]) * (limp * rng.uniform(0.6, 2.4) * z ** 2)[:, None]
        else:
            X = X + N * (rng.normal(-0.004, 0.006) * np.sin(np.linspace(0, np.pi, len(S))))[:, None]
        t = unit(np.gradient(X, axis=0)); acr = unit(np.cross(N, t))
        tw_ = rng.normal(0, 0.35) * np.linspace(0, 1, len(S)) * (1 if free else 0)
        acr = unit(acr * np.cos(tw_)[:, None] + N * np.sin(tw_)[:, None])
        wide = np.full(len(S), W)
        if free: wide[-1] *= rng.uniform(0.35, 1.0)
        cut = rng.uniform(-0.8, 0.8) * W if free else 0.0                # 头是斜着断的
        a_, b_ = X - acr * wide[:, None], X + acr * wide[:, None]
        a_[-1] = a_[-1] + t[-1] * cut; b_[-1] = b_[-1] - t[-1] * cut
        v = np.concatenate([a_, b_]); n = len(S)
        across = wa if kind == 1 else wl
        l3 = np.zeros((2 * n, 3)); l3[:, 2] = 10.0 * kind
        if kind == 1: l3[:n, 0], l3[n:, 0] = c - W, c + W; l3[:, 1] = np.r_[S, S]
        else: l3[:n, 1], l3[n:, 1] = c - W, c + W; l3[:, 0] = np.r_[S, S]
        b = base + sum(map(len, LV)); LV.append(v); LW.append(l3)
        f = np.concatenate([[(x, x + 1, x + n + 1), (x, x + n + 1, x + n)] for x in range(n - 1)])
        along_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
        uv = np.concatenate([np.stack([along_, np.full(n, 0.0)], 1), np.stack([along_, np.full(n, 2 * W)], 1)])
        v2 = v.copy(); l4 = l3.copy(); l4[:, 2] *= -1; LV.append(v2); LW.append(l4)
        for z, (ff, o) in enumerate(((f, 0), (f[:, ::-1], 2 * n))):
            T.append(ff + b + o); UV.append(uv[ff]); CH.append(np.full(len(f), 1000 + nr * 2 + z))
        nr += 1
    for kind, have, line in ((1, warp & ~both, range(NA)), (2, (weft & ~both).T, range(NL))):
        full = both if kind == 1 else both.T
        for i in line:
            x = np.flatnonzero(np.diff(np.r_[0, have[i].astype(int), 0]))
            for s, t in zip(x[::2], x[1::2]):
                strip(kind, i, s, min(t, s + int(0.32 / wl)) if not (t < full.shape[1] and full[i, t]) else t, s > 0 and full[i, s - 1], t < full.shape[1] and full[i, t])
    if LV:
        lp = np.concatenate([lp] + LW); wp = np.concatenate([wp] + LV)
    f, uv, c = np.concatenate(T), np.concatenate(UV), np.concatenate(CH)
    # 边上那条窄带朝外：法线背着它挨着的席面
    rim = (c >= 2) & (c < 1000)
    if rim.any():
        q = wp[f[rim]]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); mid = q.mean(1)
        l2 = lp[f[rim]].mean(1)[:, :2]
        # 往法线那边挪半格，还在席面里就是反了
        x0, _ = at(l2); d = 0.4 * w
        da, dl = (P(l2[:, 0] + 1e-3, l2[:, 1]) - x0) / 1e-3, (P(l2[:, 0], l2[:, 1] + 1e-3) - x0) / 1e-3
        u = unit(nn); ia, il = l2[:, 0] + d * (u * da).sum(1), l2[:, 1] + d * (u * dl).sum(1)
        i, j = np.floor(ia / wa).astype(int), np.floor(il / wl).astype(int)
        ok = (i >= 0) & (i < NA) & (j >= 0) & (j < NL)
        ins = np.zeros(len(i), bool); ins[ok] = both[i[ok], j[ok]]
        r = np.flatnonzero(rim)[ins]; f[r] = f[r][:, ::-1]; uv[r] = uv[r][:, ::-1]
    p = k.add(MAT, [wp.min(0), wp.max(0) + 1e-3], [0, 1, 0.01], 0.1, 0.1, 0.1, piece=piece, dens=dens, cap=(1.0, under), pu=wa, pv=wl, round=h, hol0=A, hol1=L, **kw)
    p['cloth'] = (lp, uv, c)
    k.sheets[p['id']] = (wp, f)
    for a0, l0, ra, rl in holes:
        k.feat(p, BITE, a0, l0, 1, ra, rl, 1.0)
    p['strips'], p['solid'] = nr, both
    return p


def arch(W, H, n=2.0, m=400):
    """一根弯架子：从这边脚（z = +W）翻过顶（高 H）到那边脚。返回 f(s)：s 0 到 1 按弧长走，给 (y, z)；还有弧长"""
    g = np.linspace(0, np.pi, m); c, s = np.cos(g), np.sin(g)
    z, y = W * np.sign(c) * np.abs(c) ** (2 / n), H * np.abs(s) ** (2 / n)
    d = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(y)))]
    def f(q):
        q = np.asarray(q, float); x = np.clip(q, 0, 1) * d[-1]; over = (q - np.clip(q, 0, 1)) * d[-1]
        return np.interp(x, d, y) - np.abs(over), np.interp(x, d, z)
    return f, d[-1]
