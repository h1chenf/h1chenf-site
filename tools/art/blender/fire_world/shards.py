"""路边、裂地上那些竖着的碎石：一块几十个面，直接按游戏里的面数做。光算进顶点色，不用灯。"""
import numpy as np

import kit as k
import skylight as s

WARM = np.array([1.0, .47, .13])


def split(V, F):
    """每个三角自己一份点，棱才硬。返回 点、三角、每个三角的朝向。"""
    P = V[F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return P.reshape(-1, 3), np.arange(len(F) * 3).reshape(-1, 3), k.unit(n)


def shard(seed, w, h, taper=.7, cuts=8):
    """一块尖头石：底宽 w，高 h，脚在 z=0 下面埋一截。"""
    V, F, *_ = k.rock(seed, (1, 1, 1), cuts, .1, 0, 0).tris()
    t = np.clip((V[:, 2] + 1) / 2, 0, 1)
    q = k.rng(seed)
    lean = q.uniform(-.35, .35, 2)
    s1 = (1 - taper * t ** 1.2)[:, None]
    return np.c_[(V[:, :2] * s1 + lean * t[:, None]) * [w / 2, w / 2 * q.uniform(.55, 1)], V[:, 2] * h / 2 + h * .36], F


def light(V, N, tone, glow=(2.6, 2.0, 1.35), at=90, low=(.55, .50, .50), high=(.20, .20, .24), back=(.42, .42, .48), foot=0.0, tall=.6):
    """按朝向算天光；离地越近越暗。"""
    c = s.on(N, glow, at, low, high, back)
    return tone * c * (.30 + .70 * k.ss(foot - .1, foot + tall, V[:, 2:3]))


def fire(V, N, P, power, reach=.5, wrap=.35):
    """P：火线上的点 [n, 3]，power：每点多亮。返回每个顶点收到的火光。"""
    out = np.zeros(len(V))
    for i in range(0, len(V), 2000):
        d = P[None] - V[i:i + 2000, None]
        q = np.linalg.norm(d, axis=-1)
        f = np.clip(((d / q[..., None]) * N[i:i + 2000, None]).sum(-1) + wrap, 0, None) / (1 + wrap)
        out[i:i + 2000] = (f * power / (q ** 2 + reach ** 2) * np.exp(-q / 1.2)).sum(1)
    return out[:, None] * WARM


def flat_uv(V, N, size=1.6):
    """每个面朝哪边就从哪边贴石纹。"""
    n = np.repeat(np.abs(N), 3, 0) if len(N) * 3 == len(V) else np.abs(N)
    a = n.argmax(1)
    U = np.where(a[:, None] == 0, V[:, [1, 2]], np.where(a[:, None] == 1, V[:, [0, 2]], V[:, [0, 1]]))
    return U / size


def grain(path_png, n=512, seed=3):
    """石纹：一层层的劈理，加细砂。平均 .5。"""
    import relief as r
    x = np.arange(n) / n
    X, Y = np.meshgrid(x, x)
    a, b = 2 * np.pi * X, 2 * np.pi * Y
    P = lambda f, g: np.stack([np.cos(a) * f, np.sin(a) * f, 0 * a], -1) + np.stack([np.cos(b) * 0, np.sin(b) * g, np.cos(b) * g], -1)
    lay = k.fbm(P(.5, 2.4), seed, 5) * .9
    grit = k.fbm(P(5, 9), seed + 1, 3) * .5
    ridge = 1 - np.abs(k.fbm(P(.9, 3.2), seed + 2, 4)) * 2.4
    v = .5 + .22 * lay + .16 * grit + .16 * (np.clip(ridge, 0, 1) ** 4 - .25)
    r.png(path_png, np.clip(v - v.mean() + .5, 0, 1)[..., None].repeat(3, -1), True)
