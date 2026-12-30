#!/usr/bin/env python3
"""真的绳疙瘩：先摆一个松的，两头一拽，绳子互相顶着不许穿过去，拽到拽不动为止。knots.py 重算一遍，存进 knots.json。
绳子半径当 1，从上头进、底下出，进出都在 y 轴上。单疙瘩、双疙瘩、三道的；镜像、转着放都行，别每个一样朝向。
用：from knots import lump；lump('双', R, 转多少弧度, 反不反) 返回一串点，正中在原点"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def loose(n, a=1.6, wide=4.2, rise=2.6):
    """松的：从上头顺着轴下来，到底往外拐，绕着自己往上盘 n 圈，再从圈当中往下穿出去"""
    h = rise * n
    t = np.linspace(0, 1, 60)
    down = np.stack([np.full(60, a), np.linspace(h / 2 + 34, -h / 2 - 2.5, 60), 0 * t], 1)
    g = np.linspace(0, 2 * np.pi * n, 40 * n)
    coil = np.stack([wide * np.cos(g), -h / 2 + h * g / g[-1], wide * np.sin(g)], 1)
    out = np.stack([np.full(60, -a), np.linspace(h / 2 + 2.5, -h / 2 - 34, 60), 0 * t], 1)
    p = np.concatenate([down, coil, out])
    for _ in range(30):                                                 # 拐弯的地方揉圆
        p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    return p


def even(p, s):
    q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    u = np.linspace(0, q[-1], int(round(q[-1] / s)) + 1)
    return np.stack([np.interp(u, q, p[:, i]) for i in range(3)], 1)


def pull(p, s=.5, steps=1500, firm=1.90, half=13.0, slow=.9988, times=6):
    """两头钉在轴上，绳子一点点收短，互相顶着不许近过 firm（绳子勒紧了会扁一点，所以不到 2）。收到再也短不了，就是拽死了"""
    p = even(p, s); p = p[np.abs(p[:, 1]) < half]
    p = even(np.concatenate([[[0, half, 0]], p, [[0, -half, 0]]]), s); best = None
    for k in range(steps):
        if k % 40 == 0:
            r = np.where(np.hypot(p[:, 0], p[:, 2]) > 1.2)[0]
            if len(r):                                                  # 疙瘩老往一头溜，隔一会儿挪回正当中
                a, b = max(r.min() - 6, 1), min(r.max() + 7, len(p) - 1); c = p[a:b] - [0, (p[r, 1].max() + p[r, 1].min()) / 2, 0]
                p = np.concatenate([[[0, half, 0]], c, [[0, -half, 0]]])
            p = even(p, s); n = len(p); i, j = np.triu_indices(n, 3); F = np.minimum(2.1 * np.sin(np.minimum((j - i) * s / 2.1, np.pi / 2)), firm)      # 隔得近的那几对管的是弯：弯得再死，半径也不小于绳子自己
            long = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
            if best is not None and best - long < .02: break
            best = long
        rest = np.linalg.norm(np.diff(p, axis=0), axis=1).mean() * slow
        for _ in range(times):
            for o in (0, 1):
                a, b = p[o:-1:2], p[o + 1::2]; m = min(len(a), len(b)); a, b = a[:m], b[:m]
                d = b - a; L = np.linalg.norm(d, axis=1, keepdims=True); c = d * (1 - rest / np.maximum(L, 1e-9)) / 2
                p[o:-1:2][:m] += c; p[o + 1::2][:m] -= c
            d = p[j] - p[i]; q = (d * d).sum(1); hit = q < F * F
            if hit.any():
                a, b, d, L, f = i[hit], j[hit], d[hit], np.sqrt(q[hit]), F[hit]
                m = d * ((f - L) / np.maximum(L, 1e-6) * .5)[:, None]
                w = 1 / np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
                for x in range(3):
                    p[:, x] += (np.bincount(b, m[:, x], n) - np.bincount(a, m[:, x], n)) * w * 1.6
            p[0], p[-1] = (0, half, 0), (0, -half, 0)
        p[1:-1] += .06 * ((p[:-2] + p[2:]) / 2 - p[1:-1])              # 绳子有筋，不肯拐死弯
    return p, k


def core(p, ease=11):
    """只留疙瘩那一截和两头一点直的，正中挪到原点；两头慢慢收到轴上，接得住直的绳"""
    fat = np.where(np.hypot(p[:, 0], p[:, 2]) > 1.05)[0]; lo, hi = fat.min(), fat.max()
    p = p - [0, (p[lo:hi + 1, 1].max() + p[lo:hi + 1, 1].min()) / 2, 0]
    a, b = max(lo - ease, 0), min(hi + ease + 1, len(p)); q = p[a:b].copy(); w = np.ones(len(q)); u = np.linspace(0, 1, ease + 1)[:-1]; u = u * u * (3 - 2 * u)
    w[:lo - a] = u[-(lo - a):]; w[len(q) - (b - hi - 1):] = u[::-1][:b - hi - 1]
    q[:, [0, 2]] *= w[:, None]
    return q


_made = None


def lump(kind, R, spin=0.0, flip=False):
    global _made
    _made = _made or {k: np.array(v) for k, v in json.load(open(os.path.join(HERE, 'knots.json'), encoding='utf-8')).items()}
    p = _made[kind] * [(-1 if flip else 1), 1, 1]
    c, s = np.cos(spin), np.sin(spin)
    return np.stack([c * p[:, 0] + s * p[:, 2], p[:, 1], -s * p[:, 0] + c * p[:, 2]], 1) * R


def tie(job):
    import time
    name, n = job; t = time.time(); p, k = pull(loose(n)); q = core(p); i, j = np.triu_indices(len(q), 8); fat = np.hypot(q[:, 0], q[:, 2]) > .9
    print('%s：收了 %d 下，%.1f 秒；宽 %.1f × %.1f，高 %.1f 个绳半径，%d 个点；两截挨得最近 %.2f' % (name, k, time.time() - t, np.ptp(q[:, 0]) + 2, np.ptp(q[:, 2]) + 2, np.ptp(q[fat, 1]) + 2, len(q), np.linalg.norm(q[j] - q[i], axis=1).min()), flush=True)
    return name, np.round(q, 3).tolist()


if __name__ == '__main__':
    import multiprocessing as mp
    with mp.Pool(3) as pool:                                            # 只绕一圈是个活的，一拽就散，所以圈数比名字多一
        out = dict(pool.map(tie, (('单', 2), ('双', 3), ('三', 4))))
    json.dump(out, open(os.path.join(HERE, 'knots.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
