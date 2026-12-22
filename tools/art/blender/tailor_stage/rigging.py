"""把十四件裙子挂起来：每件摆在哪、吊它的线怎么走。
线都归八音盒的弦轮管：从脖子往上到顶上的小滑轮，再斜着收到弦轮。拨一下弦轮，裙子就动。
裙子要能单独动：parts() 里每件的网格还是局部坐标（脖子断口在原点），位置、大小、朝向在 PLACE 里。"""
import math, numpy as np
import kit as k, dress as d, musicbox as mb
from kit import M, A, tube, lathe, curve, noise1, rng, unit
# 名字: 脖子断口 x, y, z；缩放；朝向（度，0 是脸朝台下）。前五件照概念图的位置，后面的往里挪，图上还在原处
PLACE = dict(
    A=(-3.20, 1.70, 6.20, 1.05, 35), B=(-1.53, 4.70, 5.57, 1, 180), C=(1.71, 4.70, 5.37, 1, 0), D=(4.58, 4.70, 5.39, 1, -127), E=(-6.04, 4.80, 4.04, 1, 38),
    F=(-4.08, 16.47, 6.05, 1, 10), G=(4.38, 16.47, 7.28, 1, -10), H=(-1.06, 22.42, 4.12, .95, 5), I=(1.55, 28.87, 4.28, .92, -8), J=(5.32, 18.81, 4.15, 1, -20),
    K=(-6.75, 16.75, 3.36, 1, 20), L=(-9.35, 22.58, 2.62, .92, 25), M=(10.54, 34.06, 2.05, .85, -10), N=(12.38, 34.06, 1.95, .85, -30))


def turn(yaw):
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return np.array([[c, n, 0], [-n, c, 0], [0, 0, 1.0]])


def xf(name):
    """局部坐标 → 台上。"""
    x, y, z, s, yaw = PLACE[name]; R = turn(yaw); return lambda P: (np.asarray(P, float) * s) @ R + A(x, y, z)


def ceiling(y):
    """滑轮挂多高：要高过镜头看得见的地方。"""
    return max(13.2, 1.055 + .50 * (y + 16) + 2.2)


def pulley(p, r=.085):
    """一只小滑轮：两片圆夹板夹着一道槽，上头一只钩。"""
    m = M(); m.put(lathe([(r * .55, -.030), (r, -.026), (r * .74, 0), (r, .026), (r * .55, .030)], 16), k.frame(p, (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    for q in (-1, 1): m.put(tube(A((q * .042, 0, -r * 1.25), (q * .046, 0, 0), (q * .040, 0, r * 1.3), (0, 0, r * 1.75)) + p, .011, 6))
    m.put(tube(A((0, 0, r * 1.7), (0, 0, r * 2.3), (0, r * .5, r * 2.9), (0, 0, r * 3.4), (0, -r * .45, r * 3.0)) + p, .010, 6)); return m


def wheel_rim(a):
    """弦轮外沿上的一点（世界坐标）。"""
    return mb.W(A([.95 * math.cos(a), .95 * math.sin(a), mb.WHEEL_Z]))[0]


def threads(seed=3):
    """{名字: 网格}：吊线（每件一根主线、几根细线）、收到弦轮上的线、拖到地上的线、滑轮。"""
    main, fine, floor, iron = {}, {}, M(), M(); g = rng(seed); R = np.stack([wheel_rim(a) for a in np.linspace(0, 2 * np.pi, 73)[:-1]])
    for n, (x, y, z, s, yaw) in PLACE.items():
        m, f, X = M(), M(), xf(n); zt = ceiling(y); top = A(x, y + .02, zt); wick = X([[.001, .01, .30]])[0]; r = .0065 * (1 + max(0, y - 6) * .035)
        m.put(tube([wick, top], r, 6)); iron.put(pulley(top + [0, 0, .06], .085 * (1 + max(0, y - 6) * .02)))
        z0 = np.load(f'{k.WORK}/dress_{n}.npz'); at = X(z0['线头']) if len(z0['线头']) else np.zeros((0, 3))
        for p in at: q = p + A(0, 0, 0); f.put(tube([q, top + A(np.sign(p[0] - x) * .16, 0, .0)], r * .55, 5))                                           # 手腕上的细线，像提线木偶
        for i in range(2): a = g.uniform(0, 2 * np.pi); f.put(tube([X([[.17 * math.cos(a) , .02, -.20]])[0] * [1, 1, 1], top + A(.10 * math.cos(a), .05, 0)], r * .5, 5))
        for p in (X(z0['牵线'][1:3]) if len(z0['牵线']) else ()): f.put(tube([p, A(-9.4, 3.4, 13.4)], r * .40, 5)); iron.put(pulley(A(-9.4, 3.4, 13.46)))              # 拉开黑拖裙的线：往左上走
        j = int(np.argmin(np.linalg.norm(R - top, axis=1) + g.uniform(0, .25, len(R)))); m.put(tube([top + [0, 0, .02], R[j]], r * .8, 6)) if y < 20 else None
        main[n], fine[n] = m, f
        if y < 6:                                                                                                                                       # 拖到地上的断线，梢头在地上打个卷
            for i in range(4): a = g.uniform(0, 2 * np.pi); p = X([[.22 * math.cos(a), .16 * math.sin(a), -2.0 - .5 * g.random()]])[0]; t = np.linspace(0, 1, 26); h = p[2] - .008; sw = .05 * noise1(t * 2.5, i + ord(n)) * t; C = np.c_[p[0] + sw, p[1] + sw * .6, p[2] - h * np.clip(t / .82, 0, 1)]; u = np.clip((t - .82) / .18, 0, 1); C[:, 0] += .16 * u * math.cos(a) + .05 * np.sin(u * 6); C[:, 1] += .12 * u * math.sin(a) + .05 * (1 - np.cos(u * 6)); floor.put(tube(C, .0042, 5))
    return main, fine, floor, iron


def dresses():
    """{裙子_名字_材质: (局部网格, 材质, 名字)}"""
    return {f'裙子_{n}_{m[2:]}{"" if m[0] == "布" else "件"}': (q, m, n) for n in PLACE for m, q in d.load(n).items()}


if __name__ == '__main__':
    main, fine, floor, iron = threads(); print('主线', sum(m.n for m in main.values()), '细线', sum(m.n for m in fine.values()), '地上', floor.n, '滑轮', iron.n)
