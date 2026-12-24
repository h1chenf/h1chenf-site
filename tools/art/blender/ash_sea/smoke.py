"""烟和火舌的贴图：在平面里真的算一段热气往上走，撒进去一把看不见的细尘跟着流，再把细尘叠成图。没有风，烟先是直直一缕，升高了自己卷起来。
用法：smoke.py      存 WORK/烟.png（并排三缕，最右边两格宽的是一整片薄烟）、火舌.png（并排四团），浓淡存在透明度里，颜色在材质里"""
import sys, time, numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
import plan as p
from plan import ss


def flow(seed, nx, ny, steps, src, heat, puff, life, wob, spin=.18, cool=.004, up=1.1, at=((0, 1.0),)):
    """热源在底下，宽 src 格；at 是几处热源，每处（离正中几格, 多旺）。up：整片空气本来就往上走多快，不给它就会闷成一团云。返回跟着流的细尘：(位置, 年纪)。"""
    r = np.random.default_rng(seed); u, v, T = (np.zeros((ny, nx), np.float32) for _ in range(3)); Y, X = np.mgrid[0:ny, 0:nx].astype(np.float32); kx, ky = np.meshgrid(np.fft.rfftfreq(nx) * 2 * np.pi, np.fft.fftfreq(ny) * 2 * np.pi); k2 = kx ** 2 + ky ** 2; k2[0, 0] = 1; soft = 1 - .22 * (ss(ny * .93, ny, Y) + ss(ny * .035, 0, Y)); y0 = ny * .06; P = np.zeros((0, 2), np.float32); age = np.zeros(0, np.float32); ph = r.uniform(0, 6.3, 3)
    O, A = np.array(at, float).T; at = lambda f, a, b: map_coordinates(f, [a, b], order=1, mode='wrap')
    for t in range(steps):
        a, b = Y - up - at(v, Y - .5 * v - .5 * up, X - .5 * u), X - at(u, Y - .5 * v - .5 * up, X - .5 * u); u, v, T = (at(f, a, b) for f in (u, v, T)); w = nx / 2 + wob * (np.sin(t * .055 + ph[0]) + .5 * np.sin(t * .121 + ph[1]) + .7 * np.sin(t * .027 + ph[2])); T = T * (1 - cool) * soft + heat * sum(m * np.exp(-((X - w - o) ** 2 / (2 * src ** 2)) - ((Y - y0) ** 2 / (2 * (src * .7) ** 2))) for o, m in zip(O, A)); v = v * soft + T; u = u * soft
        c = np.gradient(v, axis=1) - np.gradient(u, axis=0); m = np.abs(c); gx, gy = np.gradient(m, axis=1), np.gradient(m, axis=0); n = np.hypot(gx, gy) + 1e-5; u += spin * gy / n * c; v -= spin * gx / n * c          # 把被格子抹掉的小漩涡补一点回来
        U, V = np.fft.rfft2(u), np.fft.rfft2(v); d = (kx * U + ky * V) / k2; u, v = np.fft.irfft2(U - kx * d, s=(ny, nx)).astype(np.float32), np.fft.irfft2(V - ky * d, s=(ny, nx)).astype(np.float32); v -= v.mean()
        P = np.vstack([P, np.stack([y0 + r.uniform(-1, 1, puff) + r.normal(0, .8, puff), w + r.choice(O, puff, p=A / A.sum()) + src * 1.1 * np.sign(r.uniform(-1, 1, puff)) * r.random(puff) ** .7], 1).astype(np.float32)]); age = np.r_[age, np.zeros(puff, np.float32)]; h = P + .5 * np.stack([up + at(v, *P.T), at(u, *P.T)], 1); P = P + np.stack([up + at(v, *h.T), at(u, *h.T)], 1); age += 1; ok = (age < life) & (P[:, 0] < ny * .985) & (P[:, 0] > 0); P, age = P[ok], age[ok]
    return P, age


def splat(P, w, nx, ny, S, sig): g, _, _ = np.histogram2d(P[:, 0], P[:, 1] % nx, bins=(ny * S, nx * S), range=((0, ny), (0, nx)), weights=w); return gaussian_filter(g.astype(np.float32), sig)
def wisp(seed):
    nx, ny, S = 128, 512, 4; P, age = flow(seed, nx, ny, 430, 3.0, .0021, 900, 1e9, 1.5, .02); a = splat(P, np.ones(len(P)), nx, ny, S, 1.1) + .55 * splat(P, np.ones(len(P)), nx, ny, S, 5); y, x = np.mgrid[0:ny * S, 0:nx * S] / S; a = a / np.percentile(a[a > .01], 97); a = (1 - np.exp(-1.5 * a)) * ss(ny * .30, ny * .47, y) * ss(ny * .97, ny * .50, y) ** 1.2 * ss(0, nx * .12, x) * ss(nx, nx * .88, x); return a[::-1]
def veil(seed):
    """一整段断边都在阴燃：好几缕挨着冒，越往上越搅在一起，散成薄薄一片。主要是糊的，丝只留一点点，丝太清楚了衬着黑洞像写字。占两格宽。"""
    nx, ny, S = 256, 512, 4; P, age = flow(seed, nx, ny, 430, 3.6, .0019, 1600, 1e9, 2.4, .02, at=((-78, .7), (-49, 1.0), (-17, .8), (22, 1.0), (46, .6), (80, .9))); o = np.ones(len(P)); a = .34 * splat(P, o, nx, ny, S, 2.6) + .8 * splat(P, o, nx, ny, S, 9) + 1.0 * splat(P, o, nx, ny, S, 26); y, x = np.mgrid[0:ny * S, 0:nx * S] / S; a = a / np.percentile(a[a > .01], 97); a = (1 - np.exp(-1.2 * a)) * ss(ny * .38, ny * .56, y) * ss(ny * .96, ny * .42, y) ** 1.1 * ss(0, nx * .10, x) * ss(nx, nx * .90, x); return a[::-1]
def flame(seed):
    nx, ny, S = 96, 192, 4; P, age = flow(seed, nx, ny, 130, 11.0, .016, 2600, 52, 2.2, .05, .02, .9); w = np.clip(1 - age / 52, 0, 1) ** 1.2 * ss(0, 9, age); a = splat(P, w, nx, ny, S, 3.0); y = np.mgrid[0:ny * S, 0:nx * S][0] / S; a = a / np.percentile(a[a > .01], 90); return ((1 - np.exp(-1.9 * a)) ** 1.1 * ss(ny * .045, ny * .10, y) * ss(ny * .98, ny * .55, y))[::-1]


if __name__ == '__main__':
    from multiprocessing import Pool
    from PIL import Image
    t = time.time(); half = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3)); full = lambda a: np.dstack([np.full((*a.shape, 3), 255, np.uint8), (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)]); sv = lambda L, f: Image.fromarray(full(np.hstack([half(a) for a in L])), 'RGBA').save(f'{p.WORK}/{f}.png')
    with Pool(4) as q: a = q.map_async(wisp, (3, 8, 21), 1); w = q.apply_async(veil, (5,)); b = q.map_async(flame, (1, 2, 5, 9), 1); sv([*a.get(), w.get()], '烟'); sv(b.get(), '火舌')
    print('烟、火舌', round(time.time() - t, 1), 's')
