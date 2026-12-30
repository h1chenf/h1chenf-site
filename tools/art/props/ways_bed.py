#!/usr/bin/env python3
"""拍照时垫在路和桥底下的地，不是资产：看样台自己那块地是平的，石阶要坡、桥要沟，照走的那条线现捏一块。
ways_bed.py 出图.glb '-12,0 0.35,0 3.65,1 12,1' ['沟从哪到哪 0,8' …] [--water -0.9]
第一串是走的那条线（左右，高低），往后每一段是一道沟（从哪到哪）。材质名是 brown_mud_03，清单里 tex 指到 @STOCK@/tex。"""
import sys
import numpy as np
from lib import write_glb


def noise(x, z, seed):
    r = np.random.RandomState(seed)
    out = np.zeros(np.broadcast(x, z).shape)
    for f, a in ((0.28, 1.0), (0.61, 0.6), (1.3, 0.34), (2.9, 0.20), (6.1, 0.10)):
        for _ in range(4):
            t, k = r.uniform(0, 6.28), r.uniform(0.75, 1.3) * f * 6.28 / 2
            out += a * np.sin(k * (x * np.cos(t) + z * np.sin(t)) + r.uniform(0, 6.28)) / 4
    return out


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bed(line, gaps, water, front=1.55, x0=-16.0, x1=16.0):
    X = np.arange(x0, x1 + 1e-6, 0.10)
    Z = np.concatenate([np.arange(-34, -8, 1.0), np.arange(-8, -2.4, 0.35), np.arange(-2.4, 4.2, 0.10)])
    x, z = np.meshgrid(X, Z)
    px, py = np.array(line, float).T
    walk = np.interp(X, px, py)
    for a, b in gaps:                                                      # 沟：两头是陡泥坎，坎脚探出去一点
        d = np.minimum(X - a, b - X)
        walk = np.minimum(walk, np.where(d > -0.35, walk - 3.4 * smooth(-0.35, 0.75, d), 9))
    far = np.stack([np.convolve(np.pad(walk, w, 'edge'), np.ones(2 * w + 1) / (2 * w + 1), 'valid') if w else walk for w in (0, 6, 16, 34)])
    k = np.clip((-z - 1.0) / 3.0, 0, 3)
    i = np.minimum(k.astype(int), 2)
    j = np.broadcast_to(np.arange(len(X)), x.shape)
    base = far[i, j] * (1 - (k - i)) + far[i + 1, j] * (k - i)
    back = np.maximum(-1.0 - z, 0)
    y = base - 0.05 + 0.02 * np.minimum(back, 5) - 0.022 * np.maximum(back - 5, 0) ** 1.6 + (0.06 + 0.10 * smooth(1, 6, back)) * noise(x, z * 1.3, 3)
    fz = walk[None] - 0.61 + 0.045 * noise(x * 1.7, z * 1.7, 5) - 0.04 * smooth(1.0, 1.5, z)
    lip = front + 0.16 * noise(x * 0.9, 0 * z, 7)
    fz = fz - 1.05 * np.maximum(z - lip, 0) ** 1.25 - 0.10 * smooth(-0.1, 0.4, z - lip)
    y = np.where(z < 0, y, fz)
    y = np.where((z > -0.98) & (z < 0.95), np.minimum(y, walk[None] - 0.62), y)      # 路自己占着的地方，地让开
    y = np.maximum(y, water - 1.2)
    gx, gz = np.gradient(y, X, axis=1), np.gradient(y, Z, axis=0)
    n = np.stack([-gx, np.ones_like(y), -gz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    t = np.stack([np.ones_like(y), gx, np.zeros_like(y)], -1)
    t /= np.linalg.norm(t, axis=-1, keepdims=True)
    u = np.concatenate([np.zeros((len(Z), 1)), np.cumsum(np.hypot(np.diff(x, axis=1), np.diff(y, axis=1)), 1)], 1)
    v = np.concatenate([np.zeros((1, len(X))), np.cumsum(np.hypot(np.diff(z, axis=0), np.diff(y, axis=0)), 0)], 0)
    a = (np.arange(len(Z) - 1)[:, None] * len(X) + np.arange(len(X) - 1)[None]).ravel()
    f = np.concatenate([np.stack([a, a + len(X), a + 1], 1), np.stack([a + 1, a + len(X), a + len(X) + 1], 1)])
    flat = lambda q: q.reshape(-1, q.shape[-1]).astype(np.float32)
    return dict(v=flat(np.stack([x, y, z], -1)), n=flat(n), t=np.concatenate([flat(t), np.full((x.size, 1), 1.0, np.float32)], 1), uv=flat(np.stack([u, v], -1) / 2.0), f=f.astype(np.int32))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    water = float(sys.argv[sys.argv.index('--water') + 1]) if '--water' in sys.argv else -0.9
    if '--water' in sys.argv:
        a.remove(sys.argv[sys.argv.index('--water') + 1])
    pair = lambda s: [float(q) for q in s.split(',')]
    m = bed([pair(s) for s in a[1].split()], [pair(s) for s in a[2:]], water)
    write_glb(a[0], 'brown_mud_03', [('bed', m)])
    print(a[0], len(m['f']), '个三角')
