#!/usr/bin/env python3
"""大断墙专用的烘法：ruin_wallbake.py zc_ruin_gable [make.py 的那些参数照给]。
墙的背面镜头永远看不见，但要留着挡光。照 make.py 做，只多两步，省下来的三角和贴图都给前脸：
减面时把背面的凹凸压浅了再算（出来的模型尺寸不变）；展开时背面那一片单算，只给三成细。"""
import runpy, sys
import fast_simplification as fs
import lib
from lib import *

NEAR, FAR, FLAT, COARSE = -0.20, -0.60, 0.22, 0.30             # z 在 NEAR 前头的照旧，过了 FAR 深浅只按 FLAT 倍算；背面的贴图细度是前头的 COARSE 倍
Z = np.linspace(-3.0, 3.0, 6001)
G = FLAT + (1 - FLAT) * (lambda t: t * t * (3 - 2 * t))(np.clip((Z - FAR) / (NEAR - FAR), 0, 1))
W = np.concatenate([[0.0], np.cumsum(0.5 * (G[1:] + G[:-1]) * np.diff(Z))])
W -= np.interp(0.0, Z, W)
thin, spread_out = fs.simplify, lib.unwrap


def simplify(v, f, **k):
    q = v.copy(); q[:, 2] = np.interp(v[:, 2], Z, W)
    v2, f2 = thin(q, f, **k)
    v2 = np.array(v2, np.float64); v2[:, 2] = np.interp(v2[:, 2], W, Z)
    return v2.astype(np.float32), f2


def behind(v, f):
    """哪些三角是背面的：朝后，又在墙的后半截。跟邻居商量几轮，免得边上零零碎碎"""
    n = smooth_normals(v, f)
    b = (n[f].mean(1)[:, 2] < -0.30) & (v[f].mean(1)[:, 2] < -0.30)
    for _ in range(5):
        s, c = np.zeros(len(v)), np.zeros(len(v))
        for k in range(3):
            np.add.at(s, f[:, k], b); np.add.at(c, f[:, k], 1)
        b = (s / np.maximum(c, 1))[f].mean(1) > 0.5
    return b


def unwrap(meshes, size, padding=6, cost=5.0, density=None):
    out = []
    (v, f), = meshes
    b = behind(v, f)
    ids, part = [], []
    for sel in (~b, b):
        u, inv = np.unique(f[sel], return_inverse=True)
        ids.append(u); part.append((v[u], inv.reshape(-1, 3).astype(np.int32)))
    print('    背面 %d 个三角，前头和两边 %d 个' % (b.sum(), (~b).sum()), flush=True)
    V, F_, U, R, nv = [], [], [], [], 0
    for (a, g, uv, src), u in zip(spread_out(part, size, padding, cost, [1.0, COARSE]), ids):
        V.append(a); F_.append(g + nv); U.append(uv); R.append(u[src]); nv += len(a)
    return [(np.concatenate(V), np.concatenate(F_).astype(np.int32), np.concatenate(U).astype(np.float32), np.concatenate(R))]


fs.simplify, lib.unwrap = simplify, unwrap
sys.argv[0] = 'make.py'
runpy.run_path(os.path.join(HERE, 'make.py'), run_name='__main__')
