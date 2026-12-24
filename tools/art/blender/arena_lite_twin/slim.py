"""第二步：减面。每一件按离主镜头多远定误差：在 1920 宽的画面里，轮廓最多挪动 error 个像素（配置里的 error）。

配置里 flat 点名的件（一块块拼的地砖）整件换成一张平板，缝和花纹都进贴图：缝只有一厘米多宽，留成模型的话，远处会断成一截一截，镜头一动就闪。

用法：blender-py slim.py 场地名          约半分钟
"""
import numpy as np
from multiprocessing import Pool

import lite
import orient

STEP = 1.3                                      # 一件里远近差这么多倍以上的块分开减
CELL = .07                                      # 平板的格子边长是离镜头距离的多少


def simplify(V, T, error):
    """误差 error 米以内能减多少减多少。"""
    import meshoptimizer
    if len(T) < 40:
        return V, T
    dst, got = np.zeros(T.size, np.uint32), np.zeros(1, np.float32)
    size = float((V.max(0) - V.min(0)).max())
    n = meshoptimizer.simplify(dst, T.ravel().astype(np.uint32), np.ascontiguousarray(V, np.float32), target_index_count=12, target_error=error / size, options=0, result_error=got)
    return lite.used(V, dst[:n].reshape(-1, 3).astype(np.int64))


def one(job):
    name, V, T, pixels, a, px = job
    V, T = lite.weld(V, T)
    k, piece = lite.pieces(V, T)
    near = np.full(k, np.inf)
    np.minimum.at(near, piece, a.far(V))
    ring = np.floor(np.log(near) / np.log(STEP)).astype(int)[piece][T[:, 0]]
    Vs, Ts, o = [], [], 0
    for r in np.unique(ring):
        v, t = simplify(*lite.used(V, T[ring == r]), pixels * max(STEP ** r, a.conf.get('closest', 6.)) / px)
        Vs.append(v)
        Ts.append(t + o)
        o += len(v)
    return name, (np.concatenate(Vs), np.concatenate(Ts))


def board(V, eye):
    """这一件的顶面铺成一张平板，前沿往下折一道。格子越远越大。"""
    (x0, y0, z0), (x1, y1, z1) = V.min(0), V.max(0)
    z = np.median(V[V[:, 2] > z1 - .01, 2])
    ys = [y0]
    while ys[-1] < y1:
        ys.append(ys[-1] + CELL * (ys[-1] - eye[1]))
    ys[-1] = y1
    xs = np.linspace(x0, x1, int((x1 - x0) / (CELL * (y0 - eye[1]))) + 2)
    rows = [(y0, z0)] + [(y, z) for y in ys]
    P = np.array([(x, y, h) for y, h in rows for x in xs], np.float32)
    q = np.arange(len(P)).reshape(len(rows), len(xs))
    a, b, c, d = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
    return P, np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


def split(V, T, longest):
    """大块的平面切碎：边长超过 longest 米的从当中切开，直到没有。贴图密度是一个面一个面定的，一张几十平米的面没法近处密、远处稀。"""
    V, T = lite.weld(V, T)
    while True:
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        e, i = np.unique(E, axis=0, return_inverse=True)
        long_ = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) > longest
        if not long_.any():
            return V, T.astype(np.int32)
        mid = np.where(long_, len(V) + np.cumsum(long_) - 1, -1)
        V = np.concatenate([V, (V[e[long_, 0]] + V[e[long_, 1]]) / 2])
        m = mid[i.ravel()].reshape(3, -1).T                                 # 每个面三条边的中点，-1 是不切
        n, out = (m >= 0).sum(1), [T[(m < 0).all(1)]]
        for k in range(3):                                                  # 转到“第一条边切、最后一条边不切”的样子再切
            a, b, c = (np.roll(T, -k, 1)[:, q] for q in range(3))
            p, q, r = (np.roll(m, -k, 1)[:, j] for j in range(3))
            one = (n == 1) & (p >= 0)
            two = (n == 2) & (p >= 0) & (q >= 0)
            out += [np.stack(x, 1) for x in ((a[one], p[one], c[one]), (p[one], b[one], c[one]), (p[two], b[two], q[two]), (a[two], p[two], q[two]), (a[two], q[two], c[two]))]
        a, b, c = T[n == 3].T
        p, q, r = m[n == 3].T
        out += [np.stack(x, 1) for x in ((a, p, r), (p, b, q), (r, q, c), (p, q, r))]
        T = np.concatenate(out)


def main():
    a = lite.arena()
    hi = a.load('hi.pkl')
    eye, px = a.eye()
    flat = a.conf['flat']
    jobs = [(n, d['V'], d['T'], a.by_name('error', n), a, px) for n, d in hi.items() if not a.apart(d['mats']) and n not in flat]
    with Pool() as p:
        low = dict(p.imap_unordered(one, sorted(jobs, key=lambda j: -len(j[2]))))
    low.update({n: board(hi[n]['V'], eye) for n in flat})
    for head, longest in a.conf.get('split', {}).items():
        low.update({n: split(*low[n], longest) for n in low if n.startswith(head)})
    f = orient.flips(a, low)
    low = {n: orient.turned(*low[n], f[n]) for n in sorted(low) if not n.startswith(tuple(a.conf.get('unseen', ('无',))))}      # unseen：只在烘光时照个亮，游戏里看不见的件
    if a.conf.get('closed') or a.conf.get('one_side'):
        low = orient.sides(a, low)
    a.save('low.pkl', low)
    print('三角面', sum(len(j[2]) for j in jobs) + sum(len(hi[n]['T']) for n in flat), '→', sum(len(t) for _, t in low.values()), ' 翻正', int(sum(x.sum() for x in f.values())))
    for n in sorted(low, key=lambda n: -len(low[n][1]))[:12]:
        print('  ', n, len(hi[n]['T']), '→', len(low[n][1]))


if __name__ == '__main__':
    main()
