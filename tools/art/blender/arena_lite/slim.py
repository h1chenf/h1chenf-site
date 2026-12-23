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
    name, V, T, pixels, eye, px = job
    V, T = lite.weld(V, T)
    k, piece = lite.pieces(V, T)
    near = np.full(k, np.inf)
    np.minimum.at(near, piece, np.linalg.norm(V - eye, axis=1))
    ring = np.floor(np.log(near) / np.log(STEP)).astype(int)[piece][T[:, 0]]
    Vs, Ts, o = [], [], 0
    for r in np.unique(ring):
        v, t = simplify(*lite.used(V, T[ring == r]), pixels * max(STEP ** r, 6.) / px)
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


def main():
    a = lite.arena()
    hi = a.load('hi.pkl')
    eye, px = a.eye()
    flat = a.conf['flat']
    jobs = [(n, d['V'], d['T'], a.by_name('error', n), eye, px) for n, d in hi.items() if a.conf['air'] not in d['mats'] and n not in flat]
    with Pool() as p:
        low = dict(p.imap_unordered(one, sorted(jobs, key=lambda j: -len(j[2]))))
    low.update({n: board(hi[n]['V'], eye) for n in flat})
    f = orient.flips(a, low)
    low = {n: orient.turned(*low[n], f[n]) for n in sorted(low)}
    a.save('low.pkl', low)
    print('三角面', sum(len(j[2]) for j in jobs) + sum(len(hi[n]['T']) for n in flat), '→', sum(len(t) for _, t in low.values()), ' 翻正', int(sum(x.sum() for x in f.values())))
    for n in sorted(low, key=lambda n: -len(low[n][1]))[:12]:
        print('  ', n, len(hi[n]['T']), '→', len(low[n][1]))


if __name__ == '__main__':
    main()
