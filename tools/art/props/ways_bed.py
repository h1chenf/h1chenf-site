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


def clods(x, z, seed, size):                                                # 一坨一坨的泥块：离最近那个点越近越高
    r = np.random.RandomState(seed)
    jx, jz, jh = r.rand(97, 89), r.rand(97, 89), r.rand(97, 89)
    a, b = np.floor(x / size).astype(int), np.floor(z / size).astype(int)
    out = np.zeros(x.shape)
    for i in (-1, 0, 1):
        for k in (-1, 0, 1):
            u, v = a + i, b + k
            q = np.hypot((u + jx[u % 97, v % 89]) - x / size, (v + jz[u % 97, v % 89]) - z / size)
            out = np.maximum(out, jh[u % 97, v % 89] * np.clip(1 - (q / 0.62) ** 2, 0, 1))
    return out


def ground(line, gaps, water, front=1.55, x0=-16.0, x1=16.0, low=(), bare=False, hill=None, hollow=(), inner=None, sea=None):
    """这块地每一处多高：回来的是横的一排 x、竖的一排 z、高低一张表。摆草、摆石头也照它落脚"""
    X = np.arange(x0, x1 + 1e-6, 0.07)
    Z = np.concatenate([np.arange(-34, -22, 1.0), np.arange(-22, -2.4, 0.12), np.arange(-2.4, 4.2, 0.07)]) if hill else np.concatenate([np.arange(-34, -8, 1.0), np.arange(-8, -2.4, 0.30), np.arange(-2.4, 4.2, 0.07)])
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
    y = base - 0.05 + 0.02 * np.minimum(back, 5) - 0.022 * np.maximum(back - 5, 0) ** 1.6 + (0.045 + 0.045 * smooth(1, 6, back)) * noise(x, z * 1.3, 3)
    fz = walk[None] - 0.61 + 0.045 * noise(x * 1.7, z * 1.7, 5) - 0.04 * smooth(1.0, 1.5, z)
    tilt = smooth(0.12, 0.40, np.abs(np.gradient(np.convolve(np.pad(walk, 6, 'edge'), np.ones(13) / 13, 'valid'), X)))
    fz = fz + (0.085 * noise(x * 1.9 + 3, z * 1.6, 29) + 0.05 * noise(x * 4.3, z * 3.7, 31) - 0.05) * tilt[None]              # 坡上的土坎别是一条直线
    lip = front + 0.16 * noise(x * 0.9, 0 * z, 7)
    fz = fz - 1.05 * np.maximum(z - lip, 0) ** 1.25 - 0.10 * smooth(-0.1, 0.4, z - lip)
    y = np.where(z < 0, y, fz)
    y = y + (0.050 * clods(x, z, 11, 0.47) + 0.022 * clods(x, z, 13, 0.19)) * np.clip((-z - 1.0) / 1.0, 0, 1) + (0.055 * clods(x, z, 17, 0.36) + 0.026 * clods(x, z, 19, 0.17)) * smooth(0.9, 1.4, z)
    y = np.where((z > -0.98) & (z < 0.95), np.minimum(y, walk[None] - 0.62), y)      # 路自己占着的地方，地让开
    if inner:                                                              # 路里头那半边（zc_inner_）铺到哪儿：那一截地也让开，最里头半米地又盖上来
        s = smooth(inner - 0.45, inner + 0.15, z)
        y = np.where(z < -0.9, y * (1 - s) + np.minimum(y, walk[None] - 0.30) * s, y)
    if sea:                                                                # 路后头不是地，是水：从这儿往里，地沉到水底下去（房间自己的水面铺过来）
        s = smooth(sea + 0.10, sea - 0.50, z)
        y = np.where(z < -0.9, y * (1 - s) - 1.60 * s, y)
    for a, b, h in low:                                                    # 路后头这一段塌下去了，不挡后头的亮：从哪到哪，还剩多高
        t = smooth(a - 0.25, a, x) * (1 - smooth(b, b + 0.55, x + 0.25 * noise(z * 0.9, x, 9))) * smooth(1.2, 0.8, z)
        y = y * (1 - t) + np.minimum(y, h + 0.030 * noise(x * 1.7, z * 1.7, 5) + 0.030 * clods(x, z, 17, 0.36) - 0.030 * np.maximum(back - 1.0, 0)) * t
    if hill:                                                               # 路后头起一座坡，当中留一条槽给往里走的石阶：x 正中，half 槽半边多宽；side 左右两边比石阶高多少，wide 左右各铺多开才落下去（写大就一直铺到画外）
        cx, half, side, wide = hill['x'], hill.get('half', 1.80), hill.get('side', [0.5, 0.0]), hill.get('wide', [6.0, 40.0])
        far0, run, slope, more, rise = hill.get('from', -4.6), hill.get('run', 16.0), hill.get('slope', 0.375), hill.get('more', 0.10), hill.get('rise', [0.0, 0.0])      # more：石阶到顶以后，山还往上走多陡；rise：往左、往右一米高多少
        right, a = x > cx, np.abs(x - cx)
        off = np.maximum(a + 0.9 * noise(z * 0.35, x * 0, 21) * smooth(half + 0.3, half + 3.0, a), 0)
        up = slope * np.clip(far0 - z, 0, run) + more * np.clip(far0 - run - z, 0, 40)
        rough = 0.62 * noise(x * 0.42, z * 0.4, 23) + 0.10 * clods(x, z, 25, 1.7) + 0.05 * clods(x, z, 27, 0.6)
        body = up + np.where(right, side[1], side[0]) * smooth(half - 0.4, half + 1.6, off) + np.where(right, rise[1], rise[0]) * np.maximum(off - half, 0) + rough * smooth(half, half + 1.6, off)
        drop = np.maximum(off - half, 0) / np.where(right, wide[1], wide[0])
        body = body * np.clip(1 - smooth(0.0, 1.0, drop * (1 + 0.22 * noise(x * 0 + 3.0, z * 0.6, 29))), 0, 1)
        lump = 0.34 * noise(x * 0.95, z * 0.9, 41) + 0.26 * clods(x, z, 43, 1.15) + 0.10 * clods(x, z, 45, 0.45)      # 落下去的那一面也是一坨一坨的，山边别是一条光溜溜的弧
        body = body + lump * smooth(0.02, 0.22, drop) * (1 - smooth(0.80, 1.05, drop)) * smooth(0.0, 0.8, body)
        t = smooth(-2.5, -3.6, z)
        y = y + np.where(z < 0, 0.022 * np.maximum(back - 5, 0) ** 1.6, 0) * (1 - smooth(20, 28, back))       # 平常后头是往下溜的，有坡就不溜
        edge = half + 0.20 * noise(z * 0.7, x * 0 + np.where(right, 3.0, 9.0), 33)                             # 槽的两边别切成一条直坎：慢慢斜下去，钻到石阶两边的土底下，交出来的线是弯的
        w = np.where(z < -2.45, smooth(edge - 0.60, edge + 0.30, a), np.where(a < half, 0.0, 1.0))
        y = np.where(z < -2.45, up - 0.50, y) * (1 - w) + (y + body * t) * w
        y = y + np.where(z < -2.45, 4 * w * (1 - w), 0) * (0.16 * clods(x, z, 47, 0.62) + 0.07 * clods(x, z, 49, 0.28) - 0.09)      # 槽沿上也是塌下来的土块，不是一道圆滚滚的边
    if bare:                                                               # 路前头不垫：那儿摆的是 zc_verge
        solid = z > 0.30                                                        # 路底下垫实，别从缝里透亮；底下掏空的、外头塌了的那几件（low、hollow 写的那一段）不垫
        for a, b, *_ in list(low) + list(hollow):
            solid = solid & ((x < a - 0.25) | (x > b + 0.25))
        edge_ = np.where(solid, 0.86, 0.90)
        for a, b, *_ in hollow:                                                 # 外头那半边塌了的：看样台的地也退到里头去，不然塌开的地方露出一条亮坡
            edge_ = np.where((x > a - 0.25) & (x < b + 0.25), 0.05, edge_)
        y = np.where(z > edge_, walk[None] - 3.4, np.where(solid, np.maximum(y, walk[None] - 0.53), y))          # 最浅的那几截路底边在 -0.55 上下，垫得比它高，才不漏出一条亮线
    return X, Z, np.maximum(y, water - 1.2) if not bare else y


def bed(line, gaps, water, front=1.55, x0=-16.0, x1=16.0, low=(), bare=False, hill=None, hollow=(), inner=None, sea=None):
    X, Z, y = ground(line, gaps, water, front, x0, x1, low, bare, hill, hollow, inner, sea)
    x, z = np.meshgrid(X, Z)
    gx, gz = np.gradient(y, X, axis=1), np.gradient(y, Z, axis=0)
    n = np.stack([-gx, np.ones_like(y), -gz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    a = (np.arange(len(Z) - 1)[:, None] * len(X) + np.arange(len(X) - 1)[None]).ravel()
    f = np.concatenate([np.stack([a, a + len(X), a + 1], 1), np.stack([a + 1, a + len(X), a + len(X) + 1], 1)])
    # 贴图按面朝哪边分三向贴，陡坎上才不会拉成一条一条
    P, M = np.stack([x, y, z], -1).reshape(-1, 3), n.reshape(-1, 3)
    m = np.abs(M[f].mean(1)) * [1.0, 1.25, 1.0]
    k = m.argmax(1)
    V, N, T, U, F, at = [], [], [], [], [], 0
    for axis, (i, j, tan) in {0: (2, 1, (0, 0, 1)), 1: (0, 2, (1, 0, 0)), 2: (0, 1, (1, 0, 0))}.items():
        g = f[k == axis]
        if not len(g):
            continue
        w, back = np.unique(g, return_inverse=True)
        q, h = P[w], M[w]
        t = np.array(tan, float) - h * (h @ np.array(tan, float))[:, None]
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        V.append(q); N.append(h); T.append(np.concatenate([t, np.ones((len(q), 1))], 1)); U.append(np.stack([q[:, i], q[:, j]], 1) / 2.0 + axis * 0.37); F.append(back.reshape(-1, 3) + at)
        at += len(q)
    c = lambda q: np.concatenate(q).astype(np.float32)
    return dict(v=c(V), n=c(N), t=c(T), uv=c(U), f=np.concatenate(F).astype(np.int32))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    water = float(sys.argv[sys.argv.index('--water') + 1]) if '--water' in sys.argv else -0.9
    if '--water' in sys.argv:
        a.remove(sys.argv[sys.argv.index('--water') + 1])
    pair = lambda s: [float(q) for q in s.split(',')]
    m = bed([pair(s) for s in a[1].split()], [pair(s) for s in a[2:]], water)
    write_glb(a[0], 'brown_mud_03', [('bed', m)])
    print(a[0], len(m['f']), '个三角')
