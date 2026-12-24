"""第三步：去掉镜头永远看不到的面，展开，排进几张大图。

- 看不看得到：镜头可能去到的地方（配置里的 reach）都试一遍，看得到的再往外留一圈。会动的件（moving）和配置里 whole 点名的整件留着。
  两种办法都用，看到一次就算：每个面上取七个点往镜头连线；从镜头平着扫一屏，看打到谁（大面只从缝里露一条时，前一种会漏）。
- 贴图密度：离主镜头越远越稀，配置里的 texels 再乘一个倍数，1 = 主镜头里一个像素配一个贴图像素。会动的件背朝镜头的面只给一半不到。
- 平板（配置里的 flat）是照外框铺的，最后把原来没有砖的角裁掉。

用法：blender-py atlas.py 场地名          约两分钟
"""
from multiprocessing import Pool

import numpy as np

import lite

FULL = 4096                                     # 配置里的 texels 是按这么大的图说的
STEP = 1.25                                     # 一件里远近差这么多倍以上的面分开排
BACK = .45                                      # 会动的件，背面的密度打几折
SQUEEZE = (1.0, .95, .90, .85, .80, .75, .70, .65, .60, .50, .40, .30)     # 装不下就一档一档缩
SWEEP = ((-.7, .7), (-.5, .5))                  # 扫一屏的时候往两边、往上下各看多宽（正切），比主镜头宽一点。配置里有 frame 就用 frame
_scene = _eyes = _all = _px = _frame = None


def visible(P):
    v = np.zeros(len(P), bool)
    for eye in _eyes:
        i = np.flatnonzero(~v)
        if len(i):
            v[i[lite.seen_from(_scene, eye, P[i], .012, .0006)[0]]] = True
    return v


def sweep(eye):
    """从 eye 平着看一屏，打到了哪些面：(只有不动的件时, 所有件都在时)。"""
    x, z = (np.arange(*w, 2 / _px, np.float32) for w in _frame)
    d = np.stack([np.tile(x, len(z)), np.ones(len(x) * len(z), np.float32), np.repeat(z, len(x))], 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o = np.repeat(np.float32(eye)[None], len(d), 0)
    return [np.unique(s.run(o, d)) for s in (_scene, _all)]


def cull(a, low):
    """返回只剩看得见的面的 {名字: (点, 面)}。"""
    global _scene, _eyes, _all, _px, _frame
    _frame = a.conf.get('frame', SWEEP)
    still = [n for n in low if not n.startswith(a.loose)]
    _scene, _all, _eyes, _px = lite.rays([low[n] for n in still]), lite.rays(list(low.values())), a.reach(), a.eye()[1]
    out, jobs = dict(low), []
    for n, (V, T) in low.items():
        if n.startswith(a.moving + tuple(a.conf['whole'])):
            continue
        P = np.concatenate(lite.corners(V[T].astype(float), .93))
        jobs += [(n, P[i:i + 60000]) for i in range(0, len(P), 60000)]
    with Pool() as p:
        seen = p.map(visible, [j[1] for j in jobs], chunksize=4)
        swept = p.map(sweep, _eyes, chunksize=1)
    see = {}
    for (n, _), r in zip(jobs, seen):
        see.setdefault(n, []).append(r)
    see = {n: np.concatenate(r).reshape(7, -1).any(0) for n, r in see.items()}
    for names, hits in zip((still, list(low)), zip(*swept)):
        start = np.r_[0, np.cumsum([len(low[n][1]) for n in names])]
        m = np.zeros(start[-1] + 1, bool)                                   # 多出来的最后一格接住没打到的（-1）
        for h in hits:
            m[h] = True
        for n, x, y in zip(names, start[:-1], start[1:]):
            if n in see:
                see[n] |= m[x:y]
    for n, m in see.items():
        V, T = low[n]
        spot = lite.spots(V)[1].ravel()
        near = np.zeros(spot.max() + 1, bool)
        near[spot[T[m]]] = True
        out[n] = (V, T[m | near[spot[T]].any(1)])
    return {n: m for n, m in out.items() if len(m[1])}


def chunks(a, parts):
    """[(名字, 面, 贴图密度, 一共多少贴图像素)]。密度是每米几格；配置里有 view 的场地按镜头里看到的样子排，见 lite.flat。"""
    eye, px = a.eye()
    px *= a.conf['size'] / FULL                                              # 图小了密度跟着降，方便拿小图试跑
    out = []
    for n, (V, T) in parts.items():
        if 'view' in a.conf:
            k = ('镜头', a.by_name('texels', n) * a.conf['size'] / FULL)
            size = np.linalg.norm(lite.face_normals(a.flat(V, k), T), axis=1) / 2
            o = np.argsort((V[T][:, :, 1]).mean(1))                          # 太大的一件按远近切开，好匀到几张图里
            for m in np.array_split(o, max(1, int(np.ceil(size.sum() / 1.5e6)))):
                out.append((n, T[m], k, size[m].sum()))
            continue
        N = lite.face_normals(V, T)
        c = V[T].mean(1)
        d, ring = c - eye, np.floor(np.log(np.maximum(lite.far(c, a.walk()), 8)) / np.log(STEP)).astype(int)
        back = (N * d).sum(1) > 0 if n.startswith(a.moving) else np.zeros(len(T), bool)
        for b in (False, True):
            for r in np.unique(ring[back == b]):
                m = (back == b) & (ring == r)
                k = px / STEP ** (r + .5) * (BACK if b else 1) * a.by_name('texels', n)
                out.append((n, T[m], k, np.linalg.norm(N[m], axis=1).sum() / 2 * k * k))
    return sorted(out, key=lambda c: -c[3])


def pack(job):
    import xatlas
    meshes, size, k = job
    at = xatlas.Atlas()
    for V, T in meshes:
        at.add_mesh((V * k).astype(np.float32), T.astype(np.uint32))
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
    parts = cull(a, low)
    print('去掉看不到的', sum(len(t) for _, t in low.values()), '→', sum(len(t) for _, t in parts.values()), flush=True)
    N, size = a.conf['atlases'], a.conf['size']
    bins, load = [[] for _ in range(N)], [0.] * N
    for c in chunks(a, parts):
        i = int(np.argmin(load))
        bins[i].append(c)
        load[i] += c[3]
    print('要', round(sum(load) / 1e6, 1), '百万个贴图像素，', N, '张', size, '装满能放', round(N * size * size / 1e6, 1), flush=True)
    sheets = []
    with Pool() as p:
        for i, b in enumerate(bins):
            meshes = [(a.flat(parts[n][0], k), T) for n, T, k, _ in b]
            for k, r in zip(SQUEEZE, p.imap(pack, [(meshes, size, k) for k in SQUEEZE], chunksize=1)):
                if r:
                    break
            else:
                raise SystemExit(f'第 {i} 张装不下：配置里 atlases 加一张，或者把 texels 调小')
            print('第', i, '张，密度', k, flush=True)
            sheets.append(([(b[j][0], parts[b[j][0]][0][m], t, uv) for j, (m, t, uv) in enumerate(r)], [('镜头', c[2][1] * k) if isinstance(c[2], tuple) else c[2] * k for c in b]))
    hi = a.load('hi.pkl')
    sheets = [([(n, *(trim(hi[n], v, t, uv) if n in a.conf['flat'] else (v, t, uv))) for n, v, t, uv in blocks], texels) for blocks, texels in sheets]
    a.save('sheets.pkl', sheets)                                            # 每张图：([(名字, 点, 面, 贴图坐标)], [每块的贴图密度])


if __name__ == '__main__':
    main()
