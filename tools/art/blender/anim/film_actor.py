"""单人短片里的人和陪衬：算好的每一格都能拿，半格也能拿（慢放用）；还有黑线、水点这类不长在人身上的东西。solo_film.py 用。

每样都回 (顶点, 面, 每面颜色)，一起交给画图的。
"""
from __future__ import annotations

import math

import numpy as np

from body3 import slerp_m
from score_film import face_light
from score_view import HERO_GREY


def shade(V, F, g):
    """灰模的颜色：每个面一个灰度，按光连续地过渡。游戏里他是近黑的，看动作时胳膊和身子会糊成一片，这里调亮。"""
    return np.repeat(np.clip(g * (0.42 + 0.98 * np.clip(face_light(V, F) * 0.5 + 0.5, 0, 1)), 0, 246).astype(np.uint8)[:, None], 3, 1)


class Actor:
    def __init__(self, s):
        """s = 编好的一招（score.py 的台子）。"""
        self.s, self.r, self.fr, self.nb = s, s.r, s.m.frames, len(s.r.V)
        self.n = len(self.fr)
        self.V = [s.verts(k).astype(np.float32) for k in range(self.n)]
        self.F, C = s.mesh()
        self.g = (42 + HERO_GREY * 0.82)[C]
        self.steel = (self.F >= self.nb).all(1)                 # 哪些面是刀

    def at(self, u):
        """第 u 格的顶点：身子和布直接补，刀是硬的，按转过的角度补。"""
        k = int(min(self.n - 1, max(0, math.floor(u + 1e-6))))
        w = min(max(u - k, 0.0), 1.0)
        if w < 1e-6 or k + 1 >= self.n:
            return self.V[k].copy()
        V = self.V[k] * (1 - w) + self.V[k + 1] * w
        a, b = self.fr[k], self.fr[k + 1]
        q = (self.V[k][self.nb:] - a["sword_o"]) @ a["sword_R"]
        V[self.nb:] = q @ slerp_m(a["sword_R"], b["sword_R"], w).T + a["sword_o"] * (1 - w) + b["sword_o"] * w
        return V.astype(np.float32)

    def draw(self, V):
        return V, self.F, shade(V, self.F, self.g)


def ribbon(P, r, grey=20):
    """一条线：正对镜头的一条窄带子。P 一串点，r 半径（可以每点不一样）。"""
    P = np.asarray(P, float)
    d = np.gradient(P[:, [0, 2]], axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    o = np.stack([-d[:, 1], np.zeros(len(P)), d[:, 0]], 1) * np.broadcast_to(np.asarray(r, float), (len(P),))[:, None]
    n, i = len(P), np.arange(len(P) - 1)
    F = np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)])
    return np.concatenate([P + o, P - o]).astype(np.float32), F, np.full((len(F), 3), grey, np.uint8)


def spray(me, spans, seed=5):
    """滑过积水溅起来的水点，只为了看得出他在滑，不是成品特效。
    spans = [(从第几格, 到第几格, 哪根骨头, 一格几点, (往前几米每秒, 往上几米每秒))]；水点还会带上那根骨头当时三四成的速度。"""
    rng, B = np.random.default_rng(seed), []
    for t0, t1, bone, per, (vx, vz) in spans:
        P = np.array([st["head"][me.r.i[bone]] for st in me.fr[t0:t1 + 2]])
        for k, (a, b) in enumerate(zip(P[:-1], P[1:])):
            n = rng.poisson(per)
            p = a + (b - a) * rng.random((n, 1))
            p[:, 2] = 0.015
            v = (b - a) * 60 * rng.uniform(0.2, 0.55, (n, 1)) + rng.normal(0, 1, (n, 3)) * (0.45, 0.6, 0)
            v[:, 0] += vx * rng.uniform(0.3, 1, n)
            v[:, 2] = vz * rng.uniform(0.35, 1, n)
            B.append(np.column_stack([t0 + k + rng.random(n), p, v, rng.uniform(0.003, 0.008, n), rng.uniform(150, 205, n)]))
    B = np.concatenate(B)

    def draw(u):
        t = (u - B[:, 0])[:, None] / 60
        p, v = B[:, 1:4] + B[:, 4:7] * t - (0, 0, 4.9) * t * t, B[:, 4:7] - (0, 0, 9.8) * t
        on = (t[:, 0] > 0) & (p[:, 2] > 0)
        if not on.any():
            return []
        p, v, r, g = p[on], v[on][:, [0, 2]], B[on, 7:8], B[on, 8]
        sp = np.linalg.norm(v, axis=1, keepdims=True)
        d = v / np.maximum(sp, 1e-6)
        along = np.stack([d[:, 0], 0 * g, d[:, 1]], 1) * np.clip(sp * 0.010, 0.008, 0.05)      # 飞得越快拉得越长
        side = np.stack([-d[:, 1], 0 * g, d[:, 0]], 1) * r
        V = np.stack([p - along, p - side, p + along * 0.3, p + side], 1).reshape(-1, 3)
        i = np.arange(len(p))[:, None] * 4
        F = np.concatenate([i + (0, 1, 2), i + (0, 2, 3)])
        return [(V.astype(np.float32), F, np.repeat(np.tile(g, 2)[:, None], 3, 1).astype(np.uint8))]
    return draw
