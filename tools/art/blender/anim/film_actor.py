"""单人短片里的人和陪衬：算好的每一格都能拿，半格也能拿（慢放用）；还有黑线、水花这类不长在人身上的东西。solo_film.py 用。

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
