"""第三步：去掉镜头永远看不到的面，展开，排进几张大图。

- 看不看得到：镜头可能去到的地方（配置里的 reach）都试一遍，看得到的再往外留一圈。会动的件（moving）和配置里 whole 点名的整件留着。
  两种办法都用，看到一次就算：每个面上取七个点往镜头连线；从镜头平着扫一屏，看打到谁（大面只从缝里露一条时，前一种会漏）。
- 贴图密度：离镜头越远越稀，配置里的 texels 再乘一个倍数，1 = 主镜头里一个像素配一个贴图像素。会动的件背朝镜头的面只给一半不到。
- 平板（配置里的 flat）是照外框铺的，最后把原来没有砖的角裁掉。

用法：blender-py atlas.py 场地名          约两分钟
"""
from multiprocessing import Pool

import numpy as np

import lite

FULL = 4096                                     # 配置里的 texels 是按这么大的图说的
STEP = 1.25                                     # 一件里远近差这么多倍以上的面分开排
ROUTE_STEP = 1.5                                # 镜头跟着人走的场地，分得粗一点
BACK = .45                                      # 会动的件，背面的密度打几折
SQUEEZE = (1.30, 1.22, 1.15, 1.08, 1.0, .93, .86, .80, .72, .64, .55, .45)  # 先按装六成估一个密度，再从密到稀一档一档试；密度不超过 1
SWEEP = (.7, .5)                                # 扫一屏的时候往两边、往上下各看多宽（正切），比主镜头宽一点；配置里写了 sweep 就用配置的
_scene = _eyes = _all = _px = _wide = None


def visible(P):
    """每个点有没有哪个镜头看得见：(随便往哪边看，最近的一处离多远；镜头真的朝着它的，最近的一处离多远)。看不见是无穷远。从近的镜头往远的试，看见了就不再试。"""
    eyes, looks = _eyes
    D = np.linalg.norm(P[:, None] - eyes[None], axis=2)
    order, seen, near = np.argsort(D, axis=1), np.full(len(P), np.inf), np.full(len(P), np.inf)
    for k in range(len(eyes)):
        i = np.flatnonzero(np.isinf(near))
        if not len(i):
            break
        e = order[i, k]
        r = D[i, e]
        d = (P[i] - eyes[e]) / np.maximum(r, 1e-6)[:, None]
        f, right, up = (q[e] for q in looks)
        ahead = (d * f).sum(1)
        inside = (ahead > 0) & (np.abs((d * right).sum(1)) < _wide[0] * ahead) & (np.abs((d * up).sum(1)) < _wide[1] * ahead)
        m = inside | np.isinf(seen[i])
        if not m.any():
            continue
        i, e, r, d, inside = i[m], e[m], r[m], d[m], inside[m]
        ok = _scene.run(eyes[e].astype(np.float32), d.astype(np.float32), query='DISTANCE') > r - (.012 + .0006 * r)
        seen[i[ok]] = np.minimum(seen[i[ok]], r[ok])
        near[i[ok & inside]] = r[ok & inside]
    return seen, near


def frames(looks):
    """往前、往右、往上三个方向，一个镜头一行。"""
    f = looks / np.linalg.norm(looks, axis=1, keepdims=True)
    right = np.cross(f, [0, 0, 1])
    right /= np.linalg.norm(right, axis=1, keepdims=True)
    return f, right, np.cross(right, f)


def sweep(k):
    """站在第 k 处往前看一屏，打到了哪些面、多远：(只有不动的件时, 所有件都在时)。"""
    eye, (f, right, up) = _eyes[0][k], (q[k] for q in _eyes[1])
    x, z = (np.arange(-w, w, 2 / _px, np.float32) for w in _wide)
    d = (f + np.tile(x, len(z))[:, None] * right + np.repeat(z, len(x))[:, None] * up).astype(np.float32)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o, out = np.repeat(np.float32(eye)[None], len(d), 0), []
    for s in (_scene, _all):
        h = s.run(o, d, output=1)
        g = h['primID'] >= 0
        order = np.argsort(-h['tfar'][g])                                   # 近的排后头，同一个面留最近的那一次
        who, t = h['primID'][g][order], h['tfar'][g][order]
        near = dict(zip(who.tolist(), t.tolist()))
        out.append((np.fromiter(near.keys(), np.int64, len(near)), np.fromiter(near.values(), float, len(near))))
    return out


def cull(a, low):
    """返回 (只剩看得见的面的 {名字: (点, 面)}, {名字: 每个面离看得见它的镜头最近多远})。"""
    global _scene, _eyes, _all, _px, _wide
    still = [n for n in low if not n.startswith(a.loose)]
    eyes, looks = a.stands(True)
    _scene, _all, _eyes, _px, _wide = lite.rays([low[n] for n in still]), lite.rays(list(low.values())), (eyes, frames(looks)), a.eye()[1], a.conf.get('sweep', SWEEP)
    out, jobs = dict(low), []
    for n, (V, T) in low.items():
        if n.startswith(a.moving + tuple(a.conf['whole'])):
            continue
        P = np.concatenate(lite.corners(V[T].astype(float), .93))
        jobs += [(n, P[i:i + 60000]) for i in range(0, len(P), 60000)]
    with Pool() as p:
        got = p.map(visible, [j[1] for j in jobs], chunksize=2)
        swept = p.map(sweep, range(len(eyes)), chunksize=1)
    see, near = {}, {}
    for (n, _), (r, q) in zip(jobs, got):
        see.setdefault(n, []).append(r)
        near.setdefault(n, []).append(q)
    see, near = ({n: np.concatenate(r).reshape(7, -1).min(0) for n, r in x.items()} for x in (see, near))
    for names, hits in zip((still, list(low)), zip(*swept)):
        start = np.r_[0, np.cumsum([len(low[n][1]) for n in names])]
        m = np.full(start[-1], np.inf)
        for who, t in hits:
            m[who] = np.minimum(m[who], t)
        for n, x, y in zip(names, start[:-1], start[1:]):
            if n in see:
                see[n], near[n] = np.minimum(see[n], m[x:y]), np.minimum(near[n], m[x:y])
    close = {}
    for n, r in see.items():
        V, T = low[n]
        spot = lite.spots(V)[1].ravel()
        by = np.zeros(spot.max() + 1, bool)
        by[spot[T[np.isfinite(r)]]] = True
        keep = np.isfinite(r) | by[spot[T]].any(1)
        close[n] = calm(V, T, spot, near[n])[keep]
        out[n] = (V, T[keep])
    return {n: m for n, m in out.items() if len(m[1])}, close


def calm(V, T, spot, near):
    """密度别一个面一个样：两米半以内的小块整块按最近的算，大块往旁边匀三圈，免得贴图碎成一地。镜头从来不朝着看的面，按两倍半的距离给。"""
    k, piece = lite.pieces(V, T)
    lo, hi = np.full((k, 3), np.inf), np.full((k, 3), -np.inf)
    np.minimum.at(lo, piece, V)
    np.maximum.at(hi, piece, V)
    of, small = piece[T[:, 0]], (hi - lo).max(1) < 2.5
    least = np.full(k, np.inf)
    np.minimum.at(least, of, near)
    out = np.where(small[of], least[of], near)
    for _ in range(3):
        at = np.full(spot.max() + 1, np.inf)
        for c in range(3):
            np.minimum.at(at, spot[T[:, c]], out)
        out = np.where(small[of], out, np.minimum(out, at[spot[T]].min(1)))
    return out


def halves(P, T, most):
    """一圈面摊开比一张图还宽，就从当中切开；不切的话，整张图都得跟着它变稀。P 已经乘过密度。"""
    c = P[T].mean(1)
    lo, hi = c.min(0), c.max(0)
    k = np.argmax(hi - lo)
    if hi[k] - lo[k] < most:
        return [T]
    m = c[:, k] < (lo[k] + hi[k]) / 2
    return halves(P, T[m], most) + halves(P, T[~m], most)


def chunks(a, parts, close):
    """[(名字, 面, 每米多少贴图像素（X、Y、Z 三个方向）, 一共多少贴图像素)]"""
    eye, px = a.eye()
    px *= a.conf['size'] / FULL                                              # 图小了密度跟着降，方便拿小图试跑
    route = 'path' in a.conf['reach']
    step = ROUTE_STEP if route else STEP
    out = []
    for n, (V, T) in parts.items():
        N, c = lite.face_normals(V, T), V[T].mean(1)
        far = a.far(c)
        if route and n in close:                                            # 镜头跟着人走：按真看得见它的那一处算
            far = np.where(np.isfinite(close[n]), close[n], far * 2.5)
        ring = np.floor(np.log(np.maximum(far, a.conf.get('closest', 8))) / np.log(step)).astype(int)
        back = (N * (c - eye)).sum(1) > 0 if n.startswith(a.moving) else np.zeros(len(T), bool)
        stretch = np.array(next((v for h, v in a.conf.get('stretch', {}).items() if n.startswith(h)), (1, 1, 1)), float)       # 贴着地看的面：横着密、竖着稀
        for b in (False, True):
            for r in np.unique(ring[back == b]):
                m = (back == b) & (ring == r)
                k = px / step ** (r + .5) * (BACK if b else 1) * a.by_name('texels', n) * stretch
                out += [(n, t, k, np.linalg.norm(lite.face_normals(V * k, t), axis=1).sum() / 2) for t in halves(V * k, T[m], .85 * a.conf['size'])]
    return sorted(out, key=lambda c: -c[3])


def pack(job):
    import xatlas
    meshes, size, k = job
    at = xatlas.Atlas()
    for V, T, s in meshes:
        at.add_mesh((V * s * k).astype(np.float32), T.astype(np.uint32))
    c, p = xatlas.ChartOptions(), xatlas.PackOptions()
    c.max_iterations, c.max_cost, c.normal_deviation_weight = 2, 6.0, 1.0
    p.texels_per_unit, p.resolution, p.padding, p.bilinear = 1, size, 2, True
    at.generate(c, p)
    if at.atlas_count > 1:
        return None
    return [(m, t.astype(np.int64), uv / (size if uv.max() > 1.5 else 1)) for m, t, uv in (at[i] for i in range(len(meshes)))]


def trim(d, V, T, uv, n=8):
    """平板（slim.py 的 board）是照外框铺的，原来没有砖的角要裁掉。只盖着一半的面先切成小块，再看底下有没有砖。d：原来的件。"""
    tiles = lite.rays([(d['V'], d['T'])])

    def has(P):
        r = np.zeros(len(P), bool)
        for x, y in ((0, 0), (.03, .03), (-.03, .03), (0, -.05)):           # 往旁边挪几厘米再试，免得正好落在砖缝里
            o = (P + (x, y, 1)).astype(np.float32)
            r |= tiles.run(o, np.repeat(np.float32([[0, 0, -1]]), len(o), 0), query='DISTANCE') < 2
        return r

    m = np.stack([has(P) for P in lite.corners(V[T].astype(float), .98)])
    w = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n
    at = {tuple(q): k for k, q in enumerate(np.round(w[:, :2] * n).astype(int))}
    small = np.array([(at[i, j], at[i + 1, j], at[i, j + 1]) for i in range(n) for j in range(n - i)] + [(at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]) for i in range(n) for j in range(n - 1 - i)])
    Vs, Us, Ts = [V], [uv], [T[m.all(0)]]
    for t in T[m.any(0) & ~m.all(0)]:
        v = w @ V[t]
        Ts.append(small[has(v[small].mean(1))] + sum(len(x) for x in Vs))
        Vs.append(v)
        Us.append(w @ uv[t])
    V, uv, T = np.concatenate(Vs), np.concatenate(Us), np.concatenate(Ts)
    use, i = np.unique(T, return_inverse=True)
    return V[use].astype(np.float32), i.reshape(-1, 3), uv[use]


def main():
    a = lite.arena()
    low = a.load('low.pkl')
    parts, close = cull(a, low)
    print('去掉看不到的', sum(len(t) for _, t in low.values()), '→', sum(len(t) for _, t in parts.values()), flush=True)
    N, size = a.conf['atlases'], a.conf['size']
    thin = tuple(a.conf.get('by_vertex', ()))
    if thin:                                                                # 又细又密的石条不排进贴图，见 verts.py
        a.save('条.pkl', {n: m for n, m in parts.items() if n.startswith(thin)})
        parts = {n: m for n, m in parts.items() if not n.startswith(thin)}
    bins, load = [[] for _ in range(N)], [0.] * N
    for c in chunks(a, parts, close):
        i = int(np.argmin(load))
        bins[i].append(c)
        load[i] += c[3]
    print('要', round(sum(load) / 1e6, 1), '百万个贴图像素，', N, '张', size, '装满能放', round(N * size * size / 1e6, 1), flush=True)
    sheets, guess = [], (.6 * N * size * size / sum(load)) ** .5
    tries = sorted({min(1.0, round(guess * q, 3)) for q in SQUEEZE}, reverse=True)
    with Pool() as p:
        for i, b in enumerate(bins):
            meshes = [(parts[n][0], T, k) for n, T, k, _ in b]
            for k, r in zip(tries, p.imap(pack, [(meshes, size, k) for k in tries], chunksize=1)):
                if r:
                    break
            else:
                raise SystemExit(f'第 {i} 张装不下：配置里 atlases 加一张，或者把 texels 调小')
            print('第', i, '张，密度', k, flush=True)
            sheets.append(([(b[j][0], parts[b[j][0]][0][m], t, uv) for j, (m, t, uv) in enumerate(r)], [c[2] * k for c in b]))
    hi = a.load('hi.pkl')
    sheets = [([(n, *(trim(hi[n], v, t, uv) if n in a.conf['flat'] else (v, t, uv))) for n, v, t, uv in blocks], texels) for blocks, texels in sheets]
    a.save('sheets.pkl', sheets)                                            # 每张图：([(名字, 点, 面, 贴图坐标)], [每块每米多少贴图像素，三个方向])


if __name__ == '__main__':
    main()
