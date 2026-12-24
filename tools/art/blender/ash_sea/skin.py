"""大壳的两张贴图：颜色和起伏。细裂纹、掉釉、积灰、烟熏、针眼都画在这儿，模型里只有宽的缝。
用法：skin.py [宽]      默认 4096，存 WORK/壳_颜色.png、壳_起伏.png（16 位，0 到 65535 对应 −.25 到 .15 米）"""
import os, sys, time, numpy as np
import husk, plan as p
from plan import ss
LO, HI = -.25, .15
def lin(V): s = np.asarray(V, float) / 10; return np.where(s > .04045, ((s + .055) / 1.055) ** 2.4, s / 12.92)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def noise(P, f, s, oct=4):
    """三维的平滑噪声，−1 到 1。P 任意形状 (...,3)，f 每米几个起伏（可以三个方向不同）。"""
    q = (P * np.asarray(f, float)).astype(np.float32); out = np.zeros(P.shape[:-1], np.float32); a = .5; r = np.random.default_rng(s); G = r.uniform(-1, 1, (32, 32, 32)).astype(np.float32)
    for o in range(oct):
        i = np.floor(q).astype(np.int32); u = q - i; u = u * u * (3 - 2 * u); i &= 31; j = (i + 1) & 31; X, Y, Z = i[..., 0], i[..., 1], i[..., 2]; X1, Y1, Z1 = j[..., 0], j[..., 1], j[..., 2]; a0, b0, c0 = u[..., 0], u[..., 1], u[..., 2]
        out += a * (((G[X, Y, Z] * (1 - a0) + G[X1, Y, Z] * a0) * (1 - b0) + (G[X, Y1, Z] * (1 - a0) + G[X1, Y1, Z] * a0) * b0) * (1 - c0) + ((G[X, Y, Z1] * (1 - a0) + G[X1, Y, Z1] * a0) * (1 - b0) + (G[X, Y1, Z1] * (1 - a0) + G[X1, Y1, Z1] * a0) * b0) * c0); a *= .5; q = q * 2.03 + 5.1
    return out * 1.5


def web(P, e, size, seed, warp, tight=2.0, vary=None):
    """大片里头更细的一层裂纹。片大约 size 米，越靠大缝越碎。返回 (离线多远, 片号, 离三岔口多远)，都按 P 的格子。"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); q = P[2::4, 2::4]; d = e[2::4, 2::4]; ring = np.linalg.norm(np.roll(q, -1, 1) - q, axis=-1); w = (ring * (1 + tight * np.exp(-d / .8)) * (1 if vary is None else vary[2::4, 2::4])).ravel(); C = q.reshape(-1, 3)[r.choice(w.size, int(3400 / size ** 2), p=w / w.sum())]; keep = np.ones(len(C), bool)
    for i, j in sorted(cKDTree(C).query_pairs(size * .34)): keep[j] &= not keep[i]
    C = C[keep] + r.normal(0, .04 * size, (keep.sum(), 3)); X = (P + warp).reshape(-1, 3); D, I = cKDTree(C).query(X, k=3, workers=-1); a = C[I[:, 0]]; E = np.minimum(*((D[:, m] ** 2 - D[:, 0] ** 2) / (2 * np.linalg.norm(C[I[:, m]] - a, axis=1)) for m in (1, 2))); return E.reshape(e.shape).astype(np.float32), I[:, 0].reshape(e.shape), (D[:, 2] - D[:, 0]).reshape(e.shape).astype(np.float32)
def bursts(S, holes, cracks, W, H):
    """针扎进去的地方，壳往外崩出几道短裂纹。画成一张图：0 到 1，越近针眼越粗。"""
    from PIL import Image, ImageDraw
    r = np.random.default_rng(71); im = Image.new('L', (W * 2, H * 2), 0); d = ImageDraw.Draw(im); L = [(P, None, r.uniform(.22, .62)) for P in holes if r.random() < .8] + [(c[:3], c[3:6], c[6]) for c in cracks]; o = S.eval(np.array([a[0] for a in L])); span = husk.TOP + .3 - husk.Z0
    for (P, big, ln), ph in zip(L, o[:, 4]):
        z = P[2]; a = np.interp(z, husk.ZS, husk.PROF[:, 2]); X, Y = (ph / (2 * np.pi) + .5) * W * 2, (z - husk.Z0) / span * H * 2; ux, uy = W * 2 / (2 * np.pi * a), H * 2 / span; n = r.integers(3, 6) if big is None else r.integers(5, 8); t0 = r.uniform(0, 6.3)
        for i in range(n):
            t = t0 + (i + r.uniform(-.3, .3)) / n * 2 * np.pi; l = ln * r.uniform(.45, 1.15); m = int(4 + l * 6); q = np.array([X, Y]); w = 3.4 if big is None else 5.0
            for j in range(m): t += r.normal(0, .34); e = q + [np.cos(t) * l / m * ux, np.sin(t) * l / m * uy]; d.line([*q, *e], fill=int(255 * (1 - .55 * j / m)), width=max(1, round(w * (1 - .8 * j / m)))); q = e
    return np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255
def paint(S, holes, cracks, W=4096):
    from scipy.spatial import cKDTree
    from scipy.ndimage import zoom
    full = globals()['noise']; noise = lambda P, f, s, oct=4: zoom(full(P[1::4, 1::4], f, s, oct), 4, order=1, grid_mode=True, mode='nearest')
    P, n, o = husk.bake(S, W, W // 2); h, dark, big, small, cut, chip, e = np.moveaxis(o, -1, 0); r = np.random.default_rng(3); z = P[..., 2]; u = p.px(P); front = P[..., 1] < p.HUSK + 1
    a = 1 + .055 * r.normal(0, 1, 5000)[big.astype(int)].clip(-1.6, 1.6) + .020 * r.normal(0, 1, 40000)[small.astype(int)].clip(-1.6, 1.6)                       # 一片一个深浅
    a *= 1 + .07 * noise(P, .35, 1, 3) + .06 * noise(P, 1.3, 2, 4) + .055 * noise(P, 3.4, 50, 3) + .05 * noise(P, 8.0, 51, 2); a *= 1 - .16 * np.clip(noise(P, 3.6, 9, 3) - .25, 0, 1) * np.exp(-e / .5)          # 旧瓷上一块块的脏，靠着缝的地方更脏
    d = cKDTree(holes).query(P.reshape(-1, 3), distance_upper_bound=1.4, workers=-1)[0].reshape(z.shape); d = np.where(np.isfinite(d), d, 9); ang = noise(P, 5, 8, 2); a *= 1 - .20 * np.exp(-(d / .42) ** 2) * (1 + ang); hole = 1 - ss(.085, .15, d + .03 * ang)                                                    # 针眼，周围一圈勒痕
    streak = np.clip(.55 + 1.1 * noise(P, (1.5, 1.5, .10), 4, 3), 0, 1)                                                                             # 烟从洞口、裂口往上熏，一缕一缕的
    x, y = u[..., 0], u[..., 1]; L = np.array(p.CRACK_L, float); gap = np.interp(y, L[:, 1], L[:, 0]); soot = np.exp(-np.clip(np.abs(x - gap) - 8, 0, None) / 26) * .30 * ss(60, 200, y) + .55 * np.exp(-((x - 895) / 60) ** 2) * ss(330, 500, y) * ss(600, 470, y); T = np.array(p.TOP_F, float); soot += .50 * np.exp(-np.clip(y - np.interp(x, T[:, 0], T[:, 1]), 0, None) / 34) * ss(1085, 1130, x)
    a *= 1 - np.where(front, soot, .12) * streak
    dust = ss(9, -.5, z + 1.6 * noise(P, .5, 6, 3)) * .5; run = np.clip(noise(P, (.9, .9, .07), 7, 4), 0, 1) * ss(30, 5, z); a *= 1 - .16 * run; col = np.stack([a, a, a], -1) * np.array([1.012, 1.0, .985]); col *= lin(8.38); g = lin(7.75); col = col * (1 - dust[..., None]) + g * dust[..., None]          # 底下半截落着灰；一道道往下淌的水痕是灰，不是水
    # 细裂纹：有了它才看得出这只壳有多大。片小、线细，有的地方断掉；三岔口上崩掉一小角；大缝的边也一口一口地崩
    sw = np.array(p.SEAM, float); sl = np.concatenate([np.linspace(sw[i], sw[i + 1], 12) for i in range(len(sw) - 1)]); off = ss(6, 26, zoom(cKDTree(sl).query(u[1::4, 1::4].reshape(-1, 2))[0].reshape(z[1::4, 1::4].shape), 4, order=1, grid_mode=True, mode='nearest')); off = np.where(front, off, 1)          # 缝线那一道旁边别画花了
    wp = np.stack([noise(P, .9, 20 + i, 3) for i in range(3)], -1) * .34 + np.stack([noise(P, 3.6, 30 + i, 3) for i in range(3)], -1) * .10; E, I, J = web(P, e, 1.05, 5, wp, 1.6, np.exp(2.6 * noise(P, .30, 39, 2))); th = .010 + .026 * ss(-.05, .55, noise(P, .7, 40, 4)); on = ss(-.12, .22, noise(P, .50, 41, 4) + .42 * np.exp(-e / .6)) * off; f1 = (1 - ss(.45, 1.15, E / th)) * on; q_ = r.random(I.max() + 1)[I]; pit = (1 - ss(.02, .10, J + .07 * noise(P, 6, 42, 2))) * on * (q_ < .42)
    E2, I2, _ = web(P, e, .40, 6, wp * .5, 2.5); f2 = (1 - ss(.3, 1.3, E2 / .009)) * ss(.12, .40, noise(P, .8, 43, 4) + .38 * np.exp(-e / .35)) * .40 * off
    bite = 1 - ss(.0, .035, e - .20 * np.clip(noise(P, 1.7, 44, 3) - .16, 0, 1) - .08 * np.clip(noise(P, 6.5, 45, 2) - .08, 0, 1)); speck = ss(.44, .60, noise(P, 7.5, 46, 2)) * ss(-.15, .3, noise(P, .7, 47, 2)); crk = bursts(S, holes, cracks, W, W // 2)
    a2 = 1 + .06 * r.normal(0, 1, I.max() + 1).clip(-1.6, 1.6)[I] * on + .05 * noise(P, 2.6, 48, 4) + .06 * noise(P, .8, 49, 3); col *= (a2 * (1 - .45 * speck))[..., None]; fine = np.clip(np.maximum(np.maximum(f1 * (.30 + .50 * ss(.012, .034, th)), f2), pit * .85), 0, 1)
    col = col * (1 - .66 * bite[..., None]) + lin(4.6) * .66 * bite[..., None]; fine = np.maximum(fine, .88 * crk); col = col * (1 - fine[..., None]) + lin(3.0) * fine[..., None]; h = h - .014 * f1 - .006 * f2 - .030 * pit - .034 * bite * (e > .01) - .012 * crk
    col *= (1 - .24 * chip)[..., None] * np.array([1, .99, .97]) ** chip[..., None]; c = np.clip(dark ** 1.25 * .92 + hole, 0, 1)[..., None]; col = col * (1 - c) + lin(2.1) * c; hgt = h - .14 * hole
    return srgb(col), np.clip((hgt - LO) / (HI - LO), 0, 1)


if __name__ == '__main__':
    from PIL import Image
    t = time.time(); W = int(sys.argv[1]) if len(sys.argv) > 1 else 4096; S = husk.Shell(); Z = np.load(f'{p.WORK}/针线.npz'); c, h = paint(S, Z['针眼'], Z['裂'], W); Image.fromarray((c[::-1] * 255 + .5).astype(np.uint8)).save(f'{p.WORK}/壳_颜色.png'); Image.fromarray((h[::-1] * 65535 + .5).astype(np.uint16)).save(f'{p.WORK}/壳_起伏.png'); print('贴图', c.shape, round(time.time() - t, 1), 's')
