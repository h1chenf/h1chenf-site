"""空壳和礁石。两岸的大空壳照图上的样子和位置：一个蜡做的空脑袋，两个圆眼窝，下半张脸塌开一个口子，口子当中还挂着一条没掉的蜡板，里头是空的。
没有鼻子和牙，是“永缀”留下的风化空壳。礁石是从针上掉下来、漂到岸边搁浅的碎蜡和雪花石膏。
用法：shells.py      存 WORK/壳.npz"""
import numpy as np
import plan as p, kit as k
from kit import M, ss, fbm
# 图上中心、离镜头多远、头顶那个球的半径（像素）、脸往湖心那边多转多少、歪多少
SHELL = dict(大空壳_左=dict(c=(125, 519), d=24.4, r=47, seed=1, turn=.42, tilt=.18), 大空壳_右=dict(c=(1248, 526), d=24.2, r=41.5, seed=2, turn=-.42, tilt=-.20), 小空壳=dict(c=(1167, 555), d=25.6, r=13.5, seed=3, turn=-.30, tilt=-.06))


def smin(a, b, r): h = np.maximum(r - np.abs(a - b), 0) / r; return np.minimum(a, b) - h * h * r / 4
def smax(a, b, r): return -smin(-a, -b, r)
def shell(size, seed, n=150, keep=16000):
    """一只空壳，脸朝 -y。按头顶那个球半径是 1 来捏，再放大 size 倍；头顶在 1.40，底在 -1.55。"""
    from skimage.measure import marching_cubes
    L = 1.66; g = np.linspace(-L, L, n); P = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1); x, y, z = P[..., 0], P[..., 1], P[..., 2]; S = -1 if seed == 2 else 1; at = lambda f, s, o=3: fbm(P * f + seed * 5.3, s, o); ell = lambda c, r: (np.linalg.norm((P - c) / r, axis=-1) - 1) * min(r)
    body = smin(smin(ell((0, .04, .40), (1.0, 1.04, 1.04)), ell((0, -.17, -.52), (.72, .75, 1.05)), .34), ell((0, .22, -.75), (.86, .84, 1.12)), .30); body = body + .050 * at(1.1, 40) - .016 * ss(.05, .13, at([2.2, 2.2, 1.4], 71, 3)) + .010 * at(5, 60) + .014 * at([7, 7, 1.2], 73)          # 头顶、脸、后脑勺三块揉成一个；外皮剥掉过一片片，还有往下淌的细棱
    crack = np.abs(at(1.35, 77, 4)); body = body + .035 * (1 - ss(0, .022, crack)); t = .13 + .04 * at(2.2, 70, 2); eyes = [((q * .40, -.88, .27), np.array([.272, .40, .290])) for q in (-1, 1)]; F = np.maximum(body, -(body + t))
    for c, r in eyes: F = smin(F, np.maximum(body - .022, ell(c, r + [.085, .12, .085])), .05)          # 眼窝背后做实，边上鼓出一圈
    for c, r in eyes: F = smax(F, -(ell(c, r) + .010 * at(6, 81)), .045)
    wob = .045 * at(4.2, 83) + .018 * at(11, 84, 2); mid = -.05 * S * np.clip(-z, 0, 2); hw = np.interp(z, [-1.7, -.85, -.35, -.02, .04], [.56, .44, .27, .05, -.05]); mouth = smax(smax((np.abs(x - mid) - hw) * .88 + wob, y + .22, .05), z - .02, .05); F = smax(F, -mouth, .045)          # 塌开的口子：尖在两眼当中底下，越往下越宽
    v = np.clip(-z, 0, 1.6); px = -S * (.015 + .13 * v) + .02 * np.sin(v * 7 + seed); wide = np.interp(v, [0, .12, .40, .42, .9, 1.6], [.045, .085, .115, .19, .23, .25]) + .6 * wob; py = -.80 + .07 * v + .16 * (x - px) * S; plank = np.maximum(np.maximum(np.abs(x - px) - wide, np.abs(y - py) - .055 - .3 * wob), np.maximum(z - .02, -z - 1.6)); F = smin(F, plank, .05)          # 口子当中挂着的那条：上窄下宽，歪着
    F = np.maximum(F, -(z + 1.52)); V, T, _, _ = marching_cubes(F.astype(np.float32), 0, spacing=(g[1] - g[0],) * 3); V = V - L; T = T[:, ::-1] if (V[T[:, 0]] * np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < 0 else T; lab = k.lumps(V, T); T = T[lab == np.bincount(lab).argmax()]; N = k.normals(V, T); a, b, i = k.slim(V, T, keep)
    from scipy.interpolate import RegularGridInterpolator as G
    deep = np.max([ss(.06, -.10, G((g, g, g), ell(c, r), bounds_error=False, fill_value=1.0)(a)) * ss(-.92, -.72, a[:, 1]) for c, r in eyes], 0); inner = ss(-.05, -.12, G((g, g, g), body, bounds_error=False, fill_value=1.0)(a)) * (1 - deep); return a * size, b, 1 - .64 * deep - .62 * inner * (deep < .5), N[i]


def chunk(seed, n=34, keep=190, sharp=False):
    """一块碎蜡：十来个平面切出来的，棱角化圆了，像含过的冰糖。大小一米上下，坐在地上。sharp：尖的，是针上断下来的梢头。"""
    from skimage.measure import marching_cubes
    q = k.rng(900 + seed); g = np.linspace(-1.2, 1.2, n); P = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1); m = q.integers(9, 13); D = k.unit(q.normal(size=(m, 3))); d = q.uniform(.55, .90, m); st = np.array([.50, .50, 1.05]) if sharp else np.array([.95, .85, .80]); f = (P / st) @ D.T - d; kk = .035 if sharp else .055; F = kk * np.log(np.exp(np.clip(f / kk, -50, 50)).sum(-1)) + .07 * fbm(P * 1.9, seed, 3) + .05 * np.abs(fbm(P * 3.4, seed + 40, 3))
    if sharp: F = np.maximum(F, (np.abs(P[..., 0]) + np.abs(P[..., 1])) * .8 + (P[..., 2] - .95) * .62)
    F = np.pad(F, 1, constant_values=9.0); V, T, _, _ = marching_cubes(F.astype(np.float32), 0, spacing=(g[1] - g[0],) * 3); V = V - 1.2 - (g[1] - g[0]); vol = (V[T[:, 0]] * np.cross(V[T[:, 1]], V[T[:, 2]])).sum(); T = T if vol > 0 else T[:, ::-1]; a, b, i = k.slim(V, T, keep); return a, b
# 礁石铺在哪：（中心 X, Y, 半宽, 半深, 块数, 最高）
REEF = [(-20.2, 13.3, 6.6, 4.6, 300, 1.25), (19.9, 12.7, 6.6, 5.4, 340, 1.35), (-17.9, 25.9, 1.1, 1.0, 16, .70)]
KEEP = [(-16.7, 13.3, 1.7), (17.5, 13.1, 1.6), (15.85, 14.5, .75)]          # 三只空壳跟前，块头小一点，别挡脸
def mound(x, y):
    """礁石底下那一整片：中间高，边上薄。水面用它找水线（water.py）。"""
    z = -.6 + 0 * x
    for cx, cy, a, b, n, top in REEF: P = np.stack([x, y, 0 * x], -1); r = np.hypot((x - cx) / a, (y - cy) / b) + .16 * fbm(P / 1.3, 5, 3); z = np.maximum(z, -.12 + (top * .42 + .12) * (1 - ss(.10, 1.0, r)) + .12 * top * fbm(P / .55, 9, 3) * (r < 1.1) - .5 * ss(.95, 1.25, r))
    return z


def reef():
    q = k.rng(33); K = [chunk(i, sharp=i % 5 > 1) for i in range(15)]; small = [chunk(i, n=22, keep=56, sharp=i % 5 > 1) for i in range(8)]; m, shore = M(), M(); put = lambda g, c, x, y, s, up, z, t=.3: g.add(c[0], c[1], q.uniform(.86, 1.05), k.move((x, y, z), s=np.array([s * q.uniform(.85, 1.2), s, s * up]), rz=q.uniform(0, 6.28), rx=q.uniform(-t, t), ry=q.uniform(-t, t)))
    for j, (cx, cy, a, b, n, top) in enumerate(REEF):
        gx, gy = np.meshgrid(np.linspace(cx - a * 1.25, cx + a * 1.25, 64 if j < 2 else 14), np.linspace(cy - b * 1.25, cy + b * 1.25, 50 if j < 2 else 14)); z = mound(gx, gy); g = k.grid(np.stack([gx, gy, z], -1)); Q = g.Q[0]; zz = z.ravel(); g.Q = [Q[zz[Q].max(1) > -.35]]; m.put(g)
        for i in range(n):
            u, v = q.uniform(-1, 1, 2)
            while u * u + v * v > 1: u, v = q.uniform(-1, 1, 2)
            e = 1 - np.hypot(u, v); x, y = cx + a * u, cy + b * v; s = (.20 + .56 * e ** .7) * q.uniform(.55, 1.35) * top / 1.3; s = min(s, .27) if any(abs(x - X0) < R0 and Y0 - 3.4 < y < Y0 + .3 for X0, Y0, R0 in KEEP) else s; z = float(mound(np.array([x]), np.array([y]))[0]) + s * .30; big = s > .28; put(m, (K if big else small)[q.integers(15 if big else 8)], x, y, s, q.uniform(.75, 1.25), z)
    for cx, cy, a, b, n, top in REEF[:2]:          # 前沿再撒一层小的，别露出底下那片光板
        for i in range(260): x = cx + a * 1.02 * q.uniform(-1, 1); y = q.uniform(cy - b * 1.02, cy); s = q.uniform(.10, .30); (x - cx) ** 2 / a ** 2 + (y - cy) ** 2 / b ** 2 < 1.10 and put(m, small[q.integers(8)], x, y, s, .7, float(mound(np.array([x]), np.array([y]))[0]) + s * .2)
    import city
    S = city.SHORE[2:-2]; seg = np.linalg.norm(np.diff(S, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
    for i in range(420):          # 旧城水边一线碎块
        t = q.uniform(0, cum[-1]); j = max(min(np.searchsorted(cum, t) - 1, len(seg) - 1), 0); c = S[j] + (S[j + 1] - S[j]) * (t - cum[j]) / seg[j] + q.normal(0, 1.0, 2); s = q.uniform(.35, 1.0) ** 1.5 * 1.5; put(shore, small[q.integers(8)], c[0], c[1], s, q.uniform(.6, 1.0), .1)
    return m, shore


if __name__ == '__main__':
    P = {}
    for n, s in SHELL.items(): d, big = s['d'], n != '小空壳'; c = p.at(*s['c'], d - p.D); V, T, K, N = shell(s['r'] * d / p.F, s['seed'], *((150, 16000) if big else (72, 3000))); R = k.move((0, 0, 0), rz=np.arctan2(-c[0], c[1] + p.D) + s['turn'], ry=s['tilt']); P[n] = (R(V) + c, T, K, R(N))
    P['碎蜡礁'], P['岸边碎块'] = reef(); k.save(f'{p.WORK}/壳.npz', P)
