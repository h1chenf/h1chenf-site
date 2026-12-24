"""崖壁、岸、断柱。黑玄武岩：一根根竖着的石柱挨在一起，横着断开，断口上有台阶。
墙是照几个高度上的平面轮廓放样出来的一张皮（WALLS，轮廓按图上量的位置定），石柱、断口、缝都是这张皮的高低。
只有朝湖的一面，从背后看过去是空的，所以走起来镜头可以待在崖里头往外看。
用法：rock.py      存 WORK/崖.npz"""
import sys, time, numpy as np
import plan as p
import kit as k
from kit import M, fbm, ss, unit
from plan import A

# ---------- 墙：[(高, 平面上的点...)]，顺时针绕湖一圈，湖总在右手边。每个高度的点数一样，一一对应 ----------
WALLS = {
    '左下': dict(no=0, wide=1.9, cell=.19, tris=50000, seg=(1.3, 4.6), rough=.80, fine=2.6, cap=True, curves=[
        (-2.0, [(-80, -76), (-62, -60), (-48.5, -49.5), (-40.5, -43.5), (-33.5, -38.5), (-27.4, -34), (-25.0, -28.5), (-28, -20.5), (-32, -12), (-36, -3), (-39.5, 7), (-43, 17), (-47, 27), (-55, 35)]),
        (13.0, [(-74, -61), (-58.5, -47), (-50, -36.5), (-44, -32.5), (-38, -31.2), (-31.8, -29.3), (-29.2, -25.2), (-31.6, -19.0), (-34.4, -13.5), (-37.6, -5.5), (-41.4, 3.5), (-45, 13.5), (-48.6, 23.5), (-55, 32)]),
        (21.7, [(-71.5, -53), (-60.5, -40), (-53.6, -29), (-50.4, -21.6), (-46.8, -21.1), (-41.5, -23.7), (-37.0, -20.4), (-35.6, -17.4), (-36.6, -13.0), (-38.9, -6.4), (-42.2, 2.4), (-45.7, 12.5), (-47.7, 22), (-54, 30)])]),
    '左上': dict(no=1, wide=1.9, cell=.19, tris=50000, seg=(1.6, 5.6), rough=.85, fine=2.2, arch=True, curves=[
        (20.5, [(-72, -52), (-61, -39), (-54.5, -28.5), (-50.6, -21.0), (-48.2, -18.05), (-44.8, -15.75), (-43.9, -11.0), (-45.2, -4.0), (-47.6, 4.5), (-49.6, 13.5), (-50.9, 21.5), (-52.6, 26.5), (-59, 29.5), (-67, 31)]),
        (48.0, [(-70, -50), (-58, -38), (-51.5, -28.5), (-48.6, -22.0), (-46.9, -18.0), (-44.8, -14.6), (-45.2, -9.5), (-47.0, -2.5), (-49.4, 5.5), (-51.2, 14.0), (-52.0, 22.0), (-53.6, 27), (-60, 30), (-68, 31)])]),
    '左凹': dict(no=2, wide=2.2, cell=.45, tris=7000, seg=(5, 18), rough=1.0, curves=[
        (-2.0, [(-55, 33), (-59.5, 36), (-60, 42), (-55, 46.5), (-48, 45)]),
        (48.0, [(-60, 31), (-64, 36), (-64.5, 44), (-60, 49), (-53, 48)])]),
    '左后': dict(no=3, wide=2.0, cell=.42, tris=26000, seg=(5, 20), rough=1.1, curves=[
        (-2.0, [(-53, 46), (-46, 39.5), (-39.5, 38), (-33.5, 43), (-30.0, 52), (-29.5, 62), (-33, 74), (-40, 86), (-54, 94)]),
        (14.0, [(-56, 49), (-50, 42.5), (-44, 41), (-38, 45.5), (-35.0, 54), (-34.5, 64), (-38, 76), (-46, 88), (-58, 97)]),
        (48.0, [(-60, 52), (-54.5, 45.5), (-49, 44), (-43.5, 48.5), (-40.5, 57), (-40.5, 67), (-44, 79), (-52, 91), (-64, 100)])]),
    '远': dict(no=4, wide=2.9, cell=.75, tris=22000, seg=(8, 30), rough=1.7, curves=[
        (-2.0, [(-58, 98), (-50, 110), (-41, 111), (-35, 106.5), (-28, 107), (-25, 116), (-19, 121), (-12, 117), (-7, 113.5), (0, 115), (3, 128), (8, 146), (20, 158), (38, 163), (54, 160), (62, 146), (66, 128)]),
        (48.0, [(-62, 104), (-54, 116), (-44, 116), (-37, 111), (-30, 112), (-27, 122), (-21, 127), (-13, 122), (-8, 118.5), (-1, 120), (3, 134), (8, 152), (20, 165), (40, 170), (58, 166), (68, 150), (72, 130)])]),
    '右后': dict(no=5, wide=2.4, cell=.6, tris=13000, seg=(6, 24), rough=1.3, curves=[
        (-2.0, [(68, 128), (60, 117), (54.5, 106), (53.5, 95), (56, 85), (63, 78), (74, 74), (84, 70)]),
        (48.0, [(76, 130), (68, 119), (62, 107), (61, 96), (63, 87), (69, 80), (79, 75), (88, 71)])]),
    '右': dict(no=6, wide=2.1, cell=.42, tris=34000, seg=(5, 18), rough=1.15, curves=[
        (-2.0, [(84, 71), (70, 66), (57, 56), (48.5, 45), (43.5, 33), (40.5, 20), (40, 8), (42.5, -4), (48, -15), (57, -25), (70, -34)]),
        (12.0, [(86, 74), (73, 69), (61, 59), (53, 48), (47.5, 35.5), (44.5, 22), (44, 9), (46, -3), (51, -13.5), (60, -23), (72, -32)]),
        (48.0, [(92, 82), (80, 77), (70, 68), (63, 57), (57, 43), (53.5, 28), (52.5, 13), (53.5, 0), (57, -11), (65, -20), (76, -29)])]),
    '右缺': dict(no=8, wide=2.2, cell=.55, tris=9000, seg=(5, 18), rough=1.1, curves=[
        (-2.0, [(66, -30), (66, -40), (58, -47), (46, -50.5), (34, -52), (22, -52.6)]),
        (48.0, [(74, -25), (74, -40), (64, -50), (50, -54), (36, -55.4), (22, -55.6)])]),
    '右前': dict(no=7, wide=1.7, cell=.17, tris=40000, seg=(1.6, 5), rough=.55, fine=1.5, curves=[
        (-2.0, [(30, -52.5), (16, -52), (4.55, -50.8), (-5.05, -49.4), (-7.85, -51.2), (-6.45, -55.0), (-1.45, -60), (6.55, -67)]),
        (18.0, [(30, -54), (16, -53.2), (5.55, -51.8), (-2.05, -50.4), (-4.65, -51.6), (-3.45, -55.4), (1.55, -61), (8.55, -68)]),
        (48.0, [(30, -55), (17, -54.6), (8.55, -53.0), (1.15, -51.2), (-1.25, -52.2), (-0.45, -56), (3.55, -62), (10.55, -69)])]),
}


class Wall:
    """几条轮廓上下放样成一面墙。t：从第几个控制点数起（可以是小数）；z：高。"""
    def __init__(s, curves):
        from scipy.interpolate import PchipInterpolator, CubicSpline
        s.Z = np.array([z for z, _ in curves], float); s.n = len(curves[0][1]); s.t = np.linspace(0, s.n - 1, 24 * (s.n - 1) + 1); P = np.stack([CubicSpline(np.arange(s.n), np.array(c, float))(s.t) for _, c in curves]); s.up = PchipInterpolator(s.Z, P, axis=0)
        R = s.up(s.Z.mean()); s.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]; s.long = s.s[-1]
    def at(s, t, z):
        """网格 (高 × 沿墙) 上每一点的 (XY, 朝湖的方向)。"""
        R = s.up(np.clip(z, s.Z[0], s.Z[-1])); X = np.stack([[np.interp(t, s.t, r[:, i]) for i in (0, 1)] for r in R]).transpose(0, 2, 1); T = unit(np.gradient(X, axis=1)); return X, np.stack([T[..., 1], -T[..., 0]], -1)


def relief(g, S, Z, wide, seg, rough, seed, step=(), fine=1.0):
    """石柱墙往外鼓多少（米）。S、Z：沿墙几米、多高。先把坐标揉弯，再按石柱一根根、一段段地给高低，最后开缝、磕边。
    step：[(沿墙从哪到哪, 多高, 底下往外多出多少)]，整排石柱在那个高度断掉，露出台阶。"""
    P = lambda a, b: np.stack([S / a, Z / b, 0 * S], -1); U = S + wide * (.75 * fbm(P(7, 16), seed, 2) + .20 * fbm(P(2.2, 5), seed + 1, 3)); long = S.max() + 6
    b = [-6.0]
    while b[-1] < long: b.append(b[-1] + wide * np.clip(np.exp(g.normal(0, .46)), .38, 2.3))
    b = np.array(b); n = len(b); j = np.clip(np.searchsorted(b, U) - 1, 0, n - 2); w = np.diff(b)[j]; x = np.clip((U - b[j]) / w, 0, 1)          # 第几根、在这根的左右哪儿
    # 几根并成一簇，整簇往前或往后，簇和簇之间是深沟
    c = np.cumsum(g.random(n) < .30); G = c.max() + 1; H = 1.8 * rough * fbm(P(15, 60), seed + 2, 2) + (g.normal(0, .75 * rough, G)[c] + g.normal(0, .30 * rough, n))[j]
    # 一段段：每根自己的断口，断口是斜的；上头的多半往里退一点，所以断口朝上，接得到光
    m = int(np.ceil((Z.max() - Z.min()) / seg[0])) + 2; cut = Z.min() - seg[1] * g.random((n, 1)) + np.cumsum(seg[0] + g.exponential((seg[1] - seg[0]) * .7, (n, m)), 1); tilt = g.normal(0, .26, (n, m)); zz = Z[..., None] + tilt[j] * ((x - .5) * w)[..., None]; q = zz - cut[j]; i = (q >= 0).sum(-1); near = np.abs(q).min(-1)          # 离最近的断口多远
    d = np.where(g.random((n, m + 1)) < .72, -1, .7) * g.gamma(1.6, .22 * rough, (n, m + 1)); d[:, 0] = 0; d = np.cumsum(d, 1); d -= np.take_along_axis(d, np.minimum((cut < Z.mean()).sum(1), m)[:, None], 1); lean = g.normal(0, .022, (n, m + 1)); H += np.clip(d, -2.6 * rough, 2.6 * rough)[j, i] + lean[j, i] * (Z - Z.mean())
    # 每一段的横截面：三面、两面、一面
    kind = np.where(g.random((n, m + 1)) < .7, g.random((n, 1)), g.random((n, m + 1))); a1 = np.where(kind < .5, .24, np.where(kind < .82, .5, .08)) + g.normal(0, .07, kind.shape); a2 = np.where(kind < .5, .74, np.where(kind < .82, .56, .92)) + g.normal(0, .07, kind.shape); h1 = np.where(kind < .5, .26, np.where(kind < .82, .42, .12)) + g.normal(0, .07, kind.shape); h2 = np.where(kind < .5, .30, np.where(kind < .82, .38, .16)) + g.normal(0, .07, kind.shape)
    A1, A2, H1, H2 = (v[j, i] for v in (a1, a2, h1, h2)); A1 = np.clip(A1, .04, .6); A2 = np.clip(A2, A1 + .06, .96); H += w * np.where(x < A1, H1 * x / A1, np.where(x < A2, H1 + (H2 - H1) * (x - A1) / (A2 - A1), H2 * (1 - x) / (1 - A2)))
    # 石柱之间的缝、断口上的缝，宽窄深浅都不一样
    e = np.minimum(x, 1 - x) * w; f = fbm(P(1.6, 4.5), seed + 3, 3); gap = np.r_[(.14 + .75 * g.random(n) ** 3), 0][np.where(x < .5, j, j + 1)]; H -= gap * wide * np.exp(-(e / (np.clip(.09 + .16 * f, .05, .4) * wide)) ** 2); r = np.clip(.10 + .34 * fbm(P(1.4, 1.4), seed + 4, 3), .02, .5); H -= .8 * r * np.clip(1 - near / (r + .05), 0, 1) ** 1.4          # 断口的边磕圆
    H -= .55 * np.clip(1 - np.hypot(near, e) / .9, 0, 1) * np.clip(fbm(P(1.2, 1.5), seed + 5, 3) * 3, 0, 1)          # 角上磕掉的
    H += fine * (facet(S, Z, 1.5, 3.4, seed + 6) * .15 + facet(S, Z, .6, 1.2, seed + 7) * .045 + .07 * fbm(P(.8, 1.4), seed + 8, 4))
    for s0, s1, z0, out in step: H += out * (ss(s0 - 1, s0 + 1, S) - ss(s1 - 1, s1 + 1, S)) * (Z + 1.5 * g.normal(0, .55, n)[j] < z0)
    return H


def facet(S, Z, a, b, seed):
    """劈出来的小平面：平面上撒点，每一点管一小块，各有各的斜度。约 -1..1。"""
    X, Y = S / a, Z / b; I, J = np.floor(X).astype(np.int64), np.floor(Y).astype(np.int64); h = lambda p_, q_, s: (np.sin(p_ * 127.1 + q_ * 311.7 + s * 74.7 + seed * 19.19) * 43758.5453) % 1; best = np.full(X.shape, 9.0); out = np.zeros(X.shape)
    for u in (-1, 0, 1):
        for v in (-1, 0, 1): p_, q_ = I + u, J + v; dx, dy = X - p_ - h(p_, q_, 1), Y - q_ - h(p_, q_, 2); d = dx * dx + dy * dy; m = d < best; best = np.where(m, d, best); out = np.where(m, (h(p_, q_, 3) - .5) * 1.0 + (h(p_, q_, 4) - .5) * 1.5 * dx + (h(p_, q_, 5) - .5) * 1.5 * dy, out)
    return out


def crust(S, Z, a, seed, lean=.55):
    """斜着劈开的石面往外鼓多少（米）。a：最大一块有多大。"""
    P = lambda b, c: np.stack([S / b, Z / c, 0 * S], -1); U = S + lean * Z + .6 * a * fbm(P(2 * a, 2.6 * a), seed + 5, 2); W = Z - .30 * S; return .62 * a * fbm(P(2.4 * a, 3.4 * a), seed, 3) + .26 * a * facet(U, W, a, 2.1 * a, seed + 1) + .13 * a * facet(U, W, .43 * a, .9 * a, seed + 2) + .055 * a * facet(U, W, .18 * a, .36 * a, seed + 3) - .16 * a * np.exp(-(fbm(P(1.6 * a, 3.2 * a), seed + 7, 2) / .045) ** 2)


def beside_arch(X, Z):
    """离门框多远（米），框里头是负的。"""
    q = X - p.ARCH_MID; x, y, h = np.abs(q @ p.ARCH_T), q @ p.ARCH_N, Z - p.FLOOR; a, c = p.ARCH['half'] + .60, p.ARCH['crown'] + .62; d = np.where(h < p.ARCH['spring'], x - a, np.hypot(x, (h - p.ARCH['spring']) * a / (c - p.ARCH['spring'])) - a); return np.where(np.abs(y) < 7, d, 9.0)


def slab(g, n, w, seed):
    """一面墙：先在细格子上算高低，再并掉平的地方的点，棱留着。"""
    wall = Wall(w['curves']); z0, z1 = wall.Z[0], wall.Z[-1]; a = w['cell']; s = np.linspace(0, wall.long, int(wall.long / a) + 1); z = np.linspace(z0, z1, int((z1 - z0) / a / 1.15) + 1); S, Z = np.meshgrid(s, z); X, N = wall.at(np.interp(s, wall.s, wall.t), z); H = relief(g, S, Z, w['wide'], w['seg'], w['rough'], seed, w.get('step', ()), w.get('fine', 1.0))
    if w.get('arch'): d = beside_arch(X, Z); H = H * ss(-.1, 2.2, d) - .12 * (1 - ss(0, .8, d))
    if w.get('cap'): H = H * (1 - .72 * ss(z1 - 3.2, z1 - .4, Z)) - .10 * ss(z1 - .5, z1, Z)          # 到顶上收平，不出尖牙
    P = np.concatenate([X + N * H[..., None], Z[..., None]], -1)
    if w.get('cap'): t = P[-1]; P = np.concatenate([P] + [(t - np.concatenate([N[-1] * q, np.full((len(t), 1), h)], -1) + np.c_[0 * t[:, :2], .10 * fbm(t / 1.1 + q, seed + 60, 3)])[None] for q, h in ((.35, -.06), (1.1, -.02), (2.3, .16), (4.2, .42), (8.0, .5), (13.0, .9), (20.0, 1.6))])          # 顶上往里接一圈石头台面，从上头看不漏
    m = k.grid(P); V, F, _ = m.tris(); c = V[F].mean(1)
    if w.get('arch'): F = F[~(beside_arch(c[:, :2], c[:, 2]) < -.22)]          # 门洞那块空着
    V, F, _ = k.slim(V, F, w['tris'], agg=4); return V, F, np.ones(len(V)), None


def build(only=None):
    out, t = {}, time.time()
    for n, w in WALLS.items():
        if only and n not in only: continue
        i = w['no']
        out[f'崖_{n}'] = slab(k.rng(100 + i), n, w, 40 + 10 * i); print(n, len(out[f'崖_{n}'][1]), '面', round(time.time() - t, 1), 's', flush=True)
    return out


if __name__ == '__main__':
    k.save(f'{p.WORK}/崖.npz', build())
