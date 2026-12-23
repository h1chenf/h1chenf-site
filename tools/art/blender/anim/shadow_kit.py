"""影子的本事：他是影子，不是人。身子能拆开、拉长、弯过去，能再站起来一个，手比个样子就是一头狼。招谱在 skills_shadow.py。

引擎（body3.py）照样把他当人算骨头和布，这里在算好的样子上再动手脚：
    Actor      算好的一个人。at(u) 拿第 u 格（可以是半格）全身的顶点；part("头") 拿哪几个面
    swing      把一截身子（头、上半身）绕着一个点转、挪走、放大
    bend       把站着的一长条（人加举过头的刀）弯过去、拉长：每一截朝哪、拉多长分开给
    ribbon     一条线、一股绳
    lamp       一盏圆灯
    blobs      手影：一截一截的圆头棍拼出来的平剪影
每样都回 (顶点, 面, 每面颜色)，给 solo_film.py 一起画。
"""
from __future__ import annotations

import math

import numpy as np

from body3 import ry, slerp_m
from score_film import face_light
from score_view import HERO_GREY

INK = 20                                                # 影子的黑
ARMS = tuple(f"{a}_{s}" for a in ("shoulder", "uarm", "farm", "hand") for s in "RL")
PART = {"头": ("head",), "上身": ("spine", "chest", "neck", "head", "sword") + ARMS,
        "下身": ("hips", "root") + tuple(f"{a}_{s}" for a in ("thigh", "shin", "foot") for s in "RL") + tuple(f"skirt_{a}{b}" for a in "FBRL" for b in "12"),
        "刀": ("sword",), "右臂": ("uarm_R", "farm_R", "hand_R", "sword"), "左臂": ("uarm_L", "farm_L", "hand_L")}


def shade(V, F, g):
    """灰模的颜色：每个面一个灰度，按光连续地过渡。"""
    return np.repeat(np.clip(g * (0.42 + 0.98 * np.clip(face_light(V, F) * 0.5 + 0.5, 0, 1)), 0, 246).astype(np.uint8)[:, None], 3, 1)


def flat(F, *rgb):
    c = rgb if len(rgb) == 3 else rgb * 3
    return np.tile(np.array(c, np.uint8), (len(F), 1))


class Actor:
    def __init__(self, s, ink=False):
        """s = 编好的一个人（score.py 的台子）；ink=True：他的影子，全黑，手里没有刀。"""
        r = s.r
        self.s, self.r, self.fr, self.nb, self.ink = s, r, s.m.frames, len(r.V), ink
        self.n = len(self.fr)
        self.V = [s.verts(k).astype(np.float32) for k in range(self.n)]
        F, C = s.mesh()
        dom = np.concatenate([r.W.argmax(1), np.full(len(r.SV), r.i["sword"])])
        self.dom = dom
        self.F, self.g = F, (INK * 0.6 + HERO_GREY * 0.10 if ink else 42 + HERO_GREY * 0.82)[C]
        self.sets = {}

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

    def joint(self, name, u, tail=0.0):
        """某根骨头的头（tail=1 是尾）这一刻在哪。"""
        i, r = self.r.i[name], self.r
        k = int(min(self.n - 2, max(0, math.floor(u))))
        w = min(max(u - k, 0.0), 1.0)
        P = [f["head"][i] + f["Rw"][i] @ (r.rt[i] - r.rh[i]) * tail for f in self.fr[k:k + 2]]
        return P[0] * (1 - w) + P[1] * w

    def part(self, *names):
        """这几截身子的面（三个角都在里头才算），和属于它们的顶点。"""
        if names not in self.sets:
            ids = {self.r.i[b] for n in names for b in PART[n]}
            on = np.isin(self.dom, list(ids))
            if self.ink:
                on &= self.dom != self.r.i["sword"]
            self.sets[names] = np.where(on[self.F].all(1))[0], on
        return self.sets[names]

    def draw(self, V, *names, off=None):
        """画这几截身子；不写 = 全身。off="头"：头已经拿下来了，连着头和脖子的那一圈面不画（不然会拉成一条长脖子）。"""
        f = self.part(*names)[0] if names else (self.part("上身", "下身")[0] if self.ink else np.arange(len(self.F)))
        if off:
            q = self.part(off)[1][self.F[f]]
            f = f[q.all(1) | ~q.any(1)]
        F = self.F[f]
        return V.astype(np.float32), F, shade(V, F, self.g[f])


def swing(V, on, pivot, R, to=None, size=1.0):
    """on 里的顶点绕 pivot 转 R、放大 size 倍，pivot 挪到 to。"""
    V = V.copy()
    V[on] = (V[on] - pivot) @ np.asarray(R).T * size + (pivot if to is None else to)
    return V.astype(np.float32)


def bend(V, foot, phi, stretch, wide=1.0, top=3.4, n=80, thin=0.45, lift=0.16):
    """站着的一长条弯过去：离脚 h 米（没拉长以前）的那一截朝 phi(h) 度（90 直立，0 倒向前，180 倒向后），拉成 stretch(h) 倍长、wide 倍宽。"""
    h = np.linspace(0.0, top, n + 1)
    m = (h[1:] + h[:-1]) / 2
    a = np.radians([phi(q) for q in m])
    s = np.array([stretch(q) for q in m]) * (h[1] - h[0])
    cx, cz = (np.concatenate([[0.0], np.cumsum(f(a) * s)]) for f in (np.cos, np.sin))
    ang = np.interp(h, m, a)
    q, x = np.clip(V[:, 2], 0, top), (V[:, 0] - foot) * wide
    t = np.interp(q, h, ang)
    lie = np.abs(np.cos(t)) ** 2                        # 躺平的那一截压扁一点、垫高一点，别陷进地里
    x = x * (1 - thin * lie)
    out = V.copy()
    out[:, 0] = foot + np.interp(q, h, cx) + x * np.sin(t)
    out[:, 2] = np.interp(q, h, cz) - x * np.cos(t) + lift * wide * lie * np.minimum(1.0, q * 4) + np.minimum(V[:, 2], 0)
    return out.astype(np.float32)


def ribbon(P, r, grey=INK, y=None):
    """一条线：正对镜头的一条窄带子。P 一串点，r 半径（可以每点不一样）。"""
    P = np.asarray(P, float)
    d = np.gradient(P[:, [0, 2]], axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    o = np.stack([-d[:, 1], np.zeros(len(P)), d[:, 0]], 1) * np.broadcast_to(np.asarray(r, float), (len(P),))[:, None]
    V = np.concatenate([P + o, P - o])
    if y is not None:
        V[:, 1] = y
    n = len(P)
    i = np.arange(n - 1)
    F = np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)])
    return V.astype(np.float32), F, flat(F, grey)


def lamp(c, r, turn=0.0, lit=1.0):
    """一盏圆灯：竹篾的骨架滚着转，里头的火一直亮着。lit 0–1 多亮。"""
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 25), np.linspace(0, np.pi, 13))
    S = np.stack([np.sin(b) * np.cos(a), np.cos(b), np.sin(b) * np.sin(a)], -1).reshape(-1, 3)     # 轴横着（y），滚起来看得见骨架转
    i, j = np.meshgrid(np.arange(24), np.arange(12))
    k = (j * 25 + i).ravel()
    F = np.concatenate([np.stack([k, k + 1, k + 25], 1), np.stack([k + 1, k + 26, k + 25], 1)])
    rib = (np.tile(i.ravel(), 2) % 6 == 0)
    c0, c1 = np.array([255, 240, 205.0]), np.array([120, 96, 66.0])
    dark = np.array([58, 55, 52.0])
    C = np.where(rib[:, None], c1, c0) * lit + dark * (1 - lit)
    return (S * r @ ry(turn).T + np.asarray(c, float)).astype(np.float32), F, C.astype(np.uint8)


def blobs(sticks, at=(0, 0), size=1.0, turn=0.0, y=0.5, flipx=1.0):
    """手影：sticks = [((x, z), (x, z), 半径, 半径, 灰度)]，一截一截圆头的棍；先按 turn 转、按 size 放大，再搬到 at（世界里的 x、z）。后写的在前头。"""
    a = np.radians(np.linspace(0, 360, 20, endpoint=False))
    out = []
    ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for q, (p0, p1, r0, r1, g) in enumerate(sticks):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        d = p1 - p0
        w = math.atan2(d[1], d[0]) if np.linalg.norm(d) > 1e-6 else 0.0
        e = np.stack([np.cos(a + w), np.sin(a + w)], 1)
        k = np.cos(a) >= 0
        P = np.where(k[:, None], p1 + e * r1, p0 + e * r0)
        P = np.concatenate([[(p0 + p1) / 2], P]) * size
        P[:, 0] *= flipx
        P = np.stack([P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca], 1)
        V = np.stack([P[:, 0] + at[0], np.full(len(P), y - q * 0.002), P[:, 1] + at[1]], 1)
        n = len(a)
        F = np.stack([np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n], 1)
        out.append((V.astype(np.float32), F, flat(F, g)))
    return out
