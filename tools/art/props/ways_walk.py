#!/usr/bin/env python3
"""人走的那条线：从做好的模型上量，搭房间的人照它放碰撞，画面和脚底下就对得上。
ways_walk.py 模型夹子 出去.json zc_slab_end zc_step_rock …
每件一条折线，左右、高低（米），原点跟模型一样。量的是 z = 0 左右各二十厘米里最高的面（窄的取脚底下那一条），往上戳着的小茬子不算；断开的地方（空档）线也断开。"""
import json
import struct
import sys
import numpy as np

STEP = 0.02
NARROW = {'zc_log_fork': 0.05, 'zc_log_jam': 0.10, 'zc_beam_bare': 0.10}                                             # 独木桥只有一拃宽，量当中那一条
SUNK = {'zc_hop_ford': -0.16, 'zc_slab_vee': -0.75, 'zc_hop_crag': -0.50, 'zc_pier_stub': -0.30, 'zc_log_jam': -0.30, 'zc_beam_bare': -0.30, 'zc_step_rock': -0.20, 'zc_step_mend': -1.40, 'zc_step_root': -2.40, 'zc_step_giant': -2.40, 'zc_step_upright': -1.40, 'zc_step_scree': -2.40, 'zc_step_ledge_up': -2.20, 'zc_step_ledge_low': -3.70, 'zc_step_shingle': -2.40, 'zc_step_twice': -2.40, 'zc_step_half': -2.40, 'zc_step_band': -2.40, 'zc_step_lean': -2.40, 'zc_step_saw': -1.40, 'zc_step_basin': -1.40, 'zc_step_hinge': -1.40, 'zc_dirt_fall': -1.40, 'zc_step_wall': -2.40, 'zc_step_mule': -2.40}      # 低过这个就不是走的地方：踏脚石两块当中是水；往下去的几截放得低些


def read_glb(path):                                                         # 只读自己写的那种（lib.write_glb）：点和三角
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    q, bin_ = json.loads(b[20:20 + n]), b[28 + n:]

    def get(i):
        a = q['accessors'][i]
        o = q['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
        t, w = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']], {'SCALAR': 1, 'VEC3': 3}[a['type']]
        return np.frombuffer(bin_, t, a['count'] * w, o).reshape(-1, w)
    return [dict(v=get(p['attributes']['POSITION']), f=get(p['indices'])) for m in q['meshes'] for p in m['primitives']]


def height(V, F, xs, z):                                                     # 从天上往下看，z 这一条线上每个 x 碰到的头一个面
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    lo, hi = np.minimum(np.minimum(a[:, 2], b[:, 2]), c[:, 2]), np.maximum(np.maximum(a[:, 2], b[:, 2]), c[:, 2])
    k = (lo <= z) & (hi >= z)
    a, b, c = a[k], b[k], c[k]
    up = np.cross(b - a, c - a)
    k = up[:, 1] / (np.linalg.norm(up, axis=1) + 1e-12) > 0.35                 # 朝上的才站得住
    a, b, c = a[k], b[k], c[k]
    out = np.full(len(xs), -np.inf)
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
    for i, x in enumerate(xs):
        u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d
        v = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
        w = 1 - u - v
        k = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
        if k.any():
            out[i] = (u[k] * a[k, 1] + v[k] * b[k, 1] + w[k] * c[k, 1]).max()
    return out


def thin(P, eps):                                                            # 折线去掉多余的点
    if len(P) < 3:
        return P
    a, b = P[0], P[-1]
    n = np.array([-(b - a)[1], (b - a)[0]]) / (np.linalg.norm(b - a) + 1e-9)
    d = np.abs((P - a) @ n)
    i = int(d.argmax())
    return np.array([a, b]) if d[i] < eps else np.vstack([thin(P[:i + 1], eps)[:-1], thin(P[i:], eps)])


def bridge(run, n=3):                                                        # 两块石板当中十来厘米的缝，一只脚就盖过去了，不算坑（先胀后缩，台阶不动）
    h = np.pad(run[:, 1], 2 * n, 'edge')
    up = np.array([h[max(i - n, 0):i + n + 1].max() for i in range(len(h))])
    run[:, 1] = np.array([up[max(i - n, 0):i + n + 1].min() for i in range(len(h))])[2 * n:-2 * n]
    return run


def line(path, name, mid=0.0):
    V, F = [], []
    for m in read_glb(path):
        F.append(np.asarray(m['f']).reshape(-1, 3) + sum(len(v) for v in V))
        V.append(np.asarray(m['v'], float))
    V, F = np.vstack(V), np.vstack(F)
    xs = np.arange(np.ceil(V[:, 0].min() / STEP) * STEP, V[:, 0].max(), STEP)
    wide = NARROW.get(name, 0.20)
    H = np.stack([height(V, F, xs, z) for z in np.linspace(mid - wide, mid + wide, 9)])
    y = np.sort(H, 0)[-3]                                                   # 九条里第三高的：一粒石子、一根茬子顶起来的不算
    y = np.where(y < SUNK.get(name, -0.60), -np.inf, y)
    med = np.array([np.median(y[max(i - 2, 0):i + 3]) for i in range(len(y))])
    out, run = [], []
    for x, h in list(zip(xs, med)) + [(0, -np.inf)]:
        if np.isfinite(h):
            run.append([x, h])
        elif run:
            if len(run) > 7:
                run = bridge(np.array(run))
                out.append([[round(float(a), 2), round(float(b), 3)] for a, b in thin(np.array(run), 0.012)])
            run = []
    return out


if __name__ == '__main__':
    at = [float(a[5:]) for a in sys.argv[3:] if a.startswith('--at=')]        # 房间里的人不一定走在路正中：--at=-0.85 量往里 85 厘米那条
    q = {n: line('%s/%s.glb' % (sys.argv[1], n), n, *at) for n in sys.argv[3:] if not n.startswith('--')}
    with open(sys.argv[2], 'w') as f:
        f.write('{\n' + ',\n'.join('  "%s": %s' % (k, json.dumps(v)) for k, v in q.items()) + '\n}\n')
    for k, v in q.items():
        print(k, '%d 段 %s 个点' % (len(v), [len(s) for s in v]))
