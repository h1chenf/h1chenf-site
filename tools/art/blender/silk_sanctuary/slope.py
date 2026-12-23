"""布山和布台的地形：山脚线、多高、哪一根经线拎着尖。碎布照着它摆，线、雕像、线轴也从这里问地面多高。"""
import math, numpy as np
import plan as p, kit as k
from plan import A
from kit import ss, noise1
# 山脚线（从左往右绕着山走，山在它的里侧）；(离山脚多远, 占最高的几成)；每处最高多少
LEFT = A((-18, 2.3), (-11.2, 2.5), (-9.7, 3.1), (-8.7, 3.7), (-7.6, 3.9), (-6.5, 4.4), (-5.9, 5.6), (-5.95, 7.3), (-6.6, 9.6), (-7.6, 12.4), (-9.4, 15.5), (-12.5, 18.0), (-18, 19))
RIGHT = A((6.6, 31.0), (4.2, 27.5), (2.35, 23.4), (1.55, 19.6), (2.1, 16.6), (3.5, 13.3), (5.0, 10.4), (6.5, 7.5), (7.7, 5.2), (8.6, 4.0), (9.7, 3.1), (11.2, 2.5), (18, 2.3))
RISE = A((-1, -.35), (0, 0), (.4, .08), (.9, .19), (1.5, .34), (2.2, .52), (3.0, .72), (3.9, .89), (5.0, 1.0), (30, 1.0))
SEAT = A(*[(p.S[0] + 5.05 * math.cos(a), p.S[1] + 5.05 * math.sin(a) * .98) for a in np.linspace(math.pi, 3 * math.pi, 49)])      # 雕像脚下布台的边
DAIS = A((-1, 0), (0, .02), (.12, .50), (.28, .80), (.95, .94), (1.10, 1.28), (1.24, 1.52), (1.75, 1.66), (2.3, 1.90), (3.2, 2.15), (9, 2.4))     # 布台：离边多远, 比踏步顶高多少；两层
TOP = dict(左=lambda x, y: 7.4 - .30 * np.maximum(y - 9, 0), 右=lambda x, y: np.interp(y, [4, 7, 11, 15, 20, 25, 31], [5.6, 7.0, 6.3, 5.0, 4.2, 3.6, 3.2]))
FOOT = dict(左=LEFT, 右=RIGHT, 座=SEAT)


def inside(P, C, step=.1):
    """每个点离山脚线多远，山里头是正的。"""
    C = k.curve(np.c_[C, 0 * C[:, 0]], 260)[:, :2] if len(C) < 40 else C; a, b = C[:-1], C[1:]; d = b - a; P = np.asarray(P, float).reshape(-1, 2); best = np.full(len(P), 1e9); sg = np.ones(len(P))
    for i in range(len(a)):
        t = np.clip(((P - a[i]) @ d[i]) / (d[i] @ d[i]), 0, 1); q = P - a[i] - t[:, None] * d[i]; r = np.hypot(*q.T); m = r < best; best[m] = r[m]; sg[m] = np.sign(d[i][0] * q[m, 1] - d[i][1] * q[m, 0])
    return best * sg


def height(x, y, side):
    """布山的面：山坡一阶一阶的，阶上堆着、阶下垂着。"""
    x, y = np.asarray(x, float), np.asarray(y, float); sh = x.shape; x, y = x.ravel(), y.ravel()
    if side == '座': t = inside(np.c_[x, y], SEAT); a = np.arctan2(x - p.S[0], y - p.S[1]); t = t + .16 * noise1(a * 3.1, 41) + .07 * noise1(a * 9.7, 42); return (p.STEP_H + np.interp(t, *DAIS.T) + .10 * ss(.2, .6, t) * noise1(x * 1.9, 43) * noise1(y * 2.3, 44)).reshape(sh)
    s = 1 if side == '左' else -1; t = inside(np.c_[x, y], FOOT[side]); s0 = 11 if side == '左' else 23
    t = t + .32 * noise1(x * .8 + y * .5, s0) + .22 * noise1(y * 1.3 - x * .4, s0 + 1); h = np.interp(t, *RISE.T) * TOP[side](x, y); w = noise1(x * .45 - y * .35, s0 + 2) + .4 * noise1(x * 1.1 + y * .8, s0 + 7); q = h / 1.9 + .45 * w; step = (np.floor(q) + ss(.36, .86, q - np.floor(q)) - .45 * w) * 1.9; h = np.where(h > .5, h + (step - h) * (.50 + .28 * noise1(x * .7 - y * .5, s0 + 9)) * ss(.5, 1.5, h), h)
    h = h + ss(.2, 1.5, h) * (.22 * noise1(x * 1.7 + 3, s0 + 3) * noise1(y * 1.9, s0 + 4) + .14 * noise1(x * 2.9 + y * 2.1, s0 + 5)); fl = np.where(y > p.STEP_Y + .4, p.STEP_H, 0); return np.maximum(h, fl * 0 - .4).reshape(sh)


def surface(side, step=.22):
    C = FOOT[side]; lo, hi = C.min(0) - .4, C.max(0) + .4; hi = np.maximum(hi, 0) if False else hi
    if side == '左': lo[0] = -14.4
    if side == '右': hi[0] = 12.4
    if side != '座': lo[1] = max(lo[1], 3.4)
    else: lo[0], hi[0] = C.min(0)[0] - .1, C.max(0)[0] + .1
    x, y = np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step); X, Y = np.meshgrid(x, y, indexing='ij'); Z = height(X, Y, side); return X, Y, Z


def wallmask(x, y):
    """后殿的墙外头、大拱的腿里头不摆。"""
    C = p.columns(); from matplotlib.path import Path; ok = Path(np.vstack([[C[0][0], -5], C, [C[-1][0], -5]])).contains_points(np.c_[x, y], radius=-.1); leg = (np.abs(x) > 9.05) & (y < 6.55); return ok & ~leg


# 从殿顶垂下来的经线上挂着的碎布：(x, y, 顶多高, 底下最宽几倍)。顶高是从图上一根根量的
SPIRES = dict(左=[(-9.55, 6.7, 8.9, 1.05), (-9.95, 7.6, 9.7, 1.0), (-9.05, 7.5, 8.1, .95), (-8.55, 7.1, 6.9, .85), (-10.6, 9.4, 10.2, 1.1), (-9.3, 9.2, 8.6, .95), (-8.3, 8.6, 6.8, .85), (-7.6, 9.2, 5.7, .8), (-8.6, 10.8, 7.4, .9), (-7.2, 10.6, 4.9, .75), (-10.4, 12.0, 8.8, 1.0), (-8.0, 12.4, 5.9, .8), (-9.5, 14.2, 6.6, .9), (-9.1, 5.9, 6.2, .8), (-8.4, 5.9, 5.0, .7), (-7.9, 6.6, 5.6, .75), (-7.4, 7.4, 4.6, .7), (-7.0, 8.6, 4.2, .65), (-6.9, 6.3, 3.4, .6)],
    右=[(9.75, 6.9, 8.7, 1.1), (9.1, 7.7, 8.9, 1.0), (10.3, 8.4, 9.4, 1.1), (8.5, 8.8, 7.8, .95), (9.5, 10.0, 8.8, 1.0), (7.7, 10.2, 6.7, .9), (8.6, 11.6, 8.1, 1.0), (7.0, 12.0, 6.5, .9), (9.7, 13.2, 8.6, 1.05), (7.9, 13.8, 7.6, 1.0), (6.2, 13.9, 5.9, .85), (8.9, 15.6, 7.7, 1.0), (7.0, 15.8, 7.0, .95), (5.3, 15.9, 5.5, .85), (8.0, 17.8, 7.0, 1.0), (6.1, 17.9, 6.6, .95), (4.4, 18.1, 5.0, .85), (7.3, 20.2, 6.6, 1.0), (5.3, 20.3, 6.0, .95), (3.6, 20.6, 4.7, .85), (6.4, 22.7, 6.0, 1.0), (4.6, 23.0, 5.5, .95), (7.2, 24.6, 5.8, 1.0), (5.6, 25.8, 5.2, .95)])
