"""动作用的小工具：向量和旋转、时间线、一只脚的落点、刀在哪个斜面里转。

从主角的三维动作引擎 body3.py（分支 claude/project-thread-4fwzq1 的 tools/art/blender/anim/）原样抄来，
只留和角色无关的部分，这样 BOSS 这边不依赖那条还没合并的分支。

坐标：x 朝前（画面右），y 朝左（背离镜头），z 朝上，单位米；镜头在 -y 那一侧。角度用度，时间用 tick（1/60 秒）。
"""

from __future__ import annotations

import functools
import math

import numpy as np

TICK = 1.0 / 60.0
X, Y, Z = np.eye(3)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v * 0.0


def rot(axis, deg):
    a = unit(np.asarray(axis, float))
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * (K @ K)


def rx(d):
    return rot(X, d)


def ry(d):
    return rot(Y, d)


def rz(d):
    return rot(Z, d)


def between(a, b):
    """最小旋转：把方向 a 转到方向 b。"""
    a, b = unit(a), unit(b)
    c = float(np.clip(a @ b, -1, 1))
    ax = np.cross(a, b)
    if np.linalg.norm(ax) < 1e-8:
        if c > 0:
            return np.eye(3)
        ax = np.cross(a, X if abs(a[0]) < 0.9 else Y)
    return rot(ax, math.degrees(math.acos(c)))


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def slerp_m(A, B, w):
    R = A.T @ B
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    ang = math.acos(c)
    if ang < 1e-6:
        return A
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.linalg.norm(ax) < 1e-8:  # 正好 180 度
        ax = np.sqrt(np.maximum(np.diag(R) + 1, 0))
    return A @ rot(ax, math.degrees(ang) * w)


class Curve:
    """过一串点的平滑线（每个分量单独做单调三次：不来回晃；到了最远的地方自然慢下来，路过的点不停）。

    knots = [(tick, 值 或 (值, 值, ...)[, 速度])]。速度（每 tick 多少）可以不写；写 0 = 到这里停一下，
    写数字 = 按这个速度穿过去。"""

    def __init__(self, knots):
        ks = sorted(knots, key=lambda k: k[0])
        self.t = np.array([float(k[0]) for k in ks])
        self.v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in ks])
        n = len(ks)
        self.m = np.zeros_like(self.v)
        if n >= 2:
            h = np.maximum(np.diff(self.t), 1e-6)[:, None]
            d = np.diff(self.v, axis=0) / h
            for i in range(1, n - 1):
                w1, w2 = 2 * h[i, 0] + h[i - 1, 0], h[i, 0] + 2 * h[i - 1, 0]
                s = d[i - 1] * d[i] > 0
                with np.errstate(divide="ignore", invalid="ignore"):
                    self.m[i] = np.where(
                        s, (w1 + w2) / (w1 / np.where(s, d[i - 1], 1) + w2 / np.where(s, d[i], 1)), 0.0
                    )
        for i, k in enumerate(ks):
            if len(k) > 2 and k[2] is not None:
                self.m[i] = np.atleast_1d(np.asarray(k[2], float))
        self.scalar = np.ndim(ks[0][1]) == 0

    def __call__(self, t):
        T, V, M = self.t, self.v, self.m
        if t <= T[0]:
            out = V[0]
        elif t >= T[-1]:
            out = V[-1]
        else:
            i = int(np.searchsorted(T, t, side="right") - 1)
            h = T[i + 1] - T[i]
            u = (t - T[i]) / h
            out = (
                (2 * u**3 - 3 * u**2 + 1) * V[i]
                + (u**3 - 2 * u**2 + u) * h * M[i]
                + (-2 * u**3 + 3 * u**2) * V[i + 1]
                + (u**3 - u**2) * h * M[i + 1]
            )
        return float(out[0]) if self.scalar else out


def soften(f, t, sigma):
    """把一条线在时间上揉一下（加速度不再有折角）。sigma 单位 tick。"""
    if sigma <= 0:
        return f(t)
    off = np.array([-1.5, -0.75, 0, 0.75, 1.5]) * sigma
    w = np.exp(-0.5 * (off / sigma) ** 2)
    w /= w.sum()
    return sum(a * np.asarray(f(t + o)) for a, o in zip(w, off))


LEAD = 2.5  # 贴地滑比写的时刻早动几格


@functools.lru_cache(maxsize=None)
def _glide(T, p):
    q = np.linspace(0.0, 1.0, 241)
    v = (1 - q) ** (p - 1) * np.array([smooth(a * T / min(5.0, T * 0.4)) for a in q])
    e = np.concatenate([[0.0], np.cumsum(v[1:] + v[:-1])])
    return q, e / e[-1]


def glide(t, T, p):
    """贴地滑到第 t 格走了几成：头几格带起来，然后先快后慢。"""
    q, e = _glide(float(T), float(p))
    return float(np.interp(t / max(T, 1e-6), q, e))


class Feet:
    """一只脚的时间线。每一段都是接着上一段来的：
      plant(到)                     踩住不动（可以写 yaw=，在脚掌上拧到新的朝向；heel= 脚跟提多高，度）
      slide(到, x, y)               贴着地滑过去（先快后慢）
      step(到, x, y, lift, ...)     迈过去。via=(x, y) 半路绕到哪（扫腿、绕步）；toe 半路脚尖耷多少度
      pivot(到, off)                踩在脚掌上跟着身子一起拧（转身时的轴脚），到头时脚尖比胯多朝左 off 度
      orbit(到, x, y, turn, ...)    绕着 center 扫过去（扫堂腿、绕步）：角度跟着身子转的进度走，lift 离地多高
      air(到)                       腾空：这段里腿由 legs 曲线按“相对胯的角度”摆
    位置都是脚掌（前脚掌中心）在地上的 x、y；yaw 是脚尖朝哪。"""

    def __init__(self, x, y, yaw=0.0):
        self.t, self.x, self.y, self.w = 0.0, x, y, yaw
        self.segs = []

    def _add(self, kind, t1, x, y, yaw, **k):
        yaw = self.w if yaw is None else yaw
        self.segs.append(dict(kind=kind, t0=self.t, t1=float(t1), a=(self.x, self.y, self.w), b=(x, y, yaw), **k))
        if len(self.segs) > 1:
            self.segs[-2]["next"] = self.segs[-1]
        self.t, self.x, self.y, self.w = float(t1), x, y, yaw
        return self

    def plant(self, t1, yaw=None, heel=None):
        return self._add("plant", t1, self.x, self.y, yaw, heel=heel)

    def slide(self, t1, x, y=None, yaw=None, heel=None, p=2.4, along=None):
        """along = 跟着谁滑（函数，给那一格的前后位置）：踩着线被带着走，就跟着胯滑；不写就先快后慢。
        头几格慢慢带起来，所以比写的时刻早动两三格：脚不会一格就窜出去，膝盖也就不会猛地一弹。"""
        if along is None and self.segs and self.segs[-1]["kind"] == "plant" and self.segs[-1].get("yawf") is None:
            sg = self.segs[-1]
            self.t = sg["t1"] = sg["t1"] - min(LEAD, (sg["t1"] - sg["t0"]) * 0.4)
        return self._add("slide", t1, x, self.y if y is None else y, yaw, heel=heel, p=p, along=along)

    def ride(self, t1, f):
        """脚尖贴着地被带着走，自己不迈步：f(第几格) = (前后, 左右, 脚尖朝哪)。八音盒上的人偶、踩着丝线滑行都用它。"""
        x, y, yaw = f(t1)
        return self._add("slide", t1, x, y, yaw, ride=f)

    def step(self, t1, x, y=None, yaw=None, lift=0.07, via=None, toe=18.0, land=0.0, bias=1.0, off=28.0):
        return self._add(
            "step", t1, x, self.y if y is None else y, yaw, lift=lift, via=via, toe=toe, land=land, bias=bias, off=off
        )

    def pivot(self, t1, off=0.0, yawf=None, heel=None):
        """yawf = 身子的 yaw 曲线（函数）。"""
        w0, w1 = yawf(self.t), yawf(t1)
        return self._add("plant", t1, self.x, self.y, w1 + off, heel=heel, yawf=yawf, o0=self.w - w0, o1=off)

    def orbit(self, t1, x, y, center, turn, yawf=None, yaw=None, lift=0.02, r_mid=None, heel=None, toe=0.0, lag=0.0):
        """turn：一共绕过多少度（往左为正）；r_mid：半路离 center 多远（不写就两头平均）。"""
        return self._add(
            "orbit",
            t1,
            x,
            y,
            yaw,
            center=center,
            turn=turn,
            yawf=yawf,
            lift=lift,
            r_mid=r_mid,
            heel=heel,
            toe=toe,
            lag=lag,
        )

    def air(self, t1, x, y=None, yaw=None, blend=(5.0, 6.0)):
        return self._add("air", t1, x, self.y if y is None else y, yaw, blend=blend)

    def at(self, t):
        for sg in self.segs:
            if t < sg["t1"] or sg is self.segs[-1]:
                break
        u = min(1.0, max(0.0, (t - sg["t0"]) / max(1e-6, sg["t1"] - sg["t0"])))
        a, b = np.array(sg["a"], float), np.array(sg["b"], float)
        k = sg["kind"]
        o = dict(kind=k, u=u, sg=sg, lift=0.0, pitch=0.0, air=0.0, grounded=True)
        if k == "plant":
            o["pos"] = (a[0], a[1])
            if sg.get("yawf") is not None:
                o["yaw"] = sg["yawf"](min(max(t, sg["t0"]), sg["t1"])) + sg["o0"] + (sg["o1"] - sg["o0"]) * smooth(u)
            else:
                o["yaw"] = a[2] + (b[2] - a[2]) * smooth(u)
        elif k == "orbit":
            c = np.array(sg["center"], float)
            va, vb = a[:2] - c, b[:2] - c
            ra, rb = np.linalg.norm(va), np.linalg.norm(vb)
            f = u
            if sg["yawf"] is not None:
                q = [
                    sg["yawf"](min(max(z, sg["t0"]), sg["t1"]))
                    for z in (sg["t0"], t - sg["lag"] * math.sin(math.pi * u), sg["t1"])
                ]
                f = float(np.clip((q[1] - q[0]) / (q[2] - q[0]), 0, 1)) if abs(q[2] - q[0]) > 1e-6 else u
            pa = math.degrees(math.atan2(va[1], va[0]))
            pb = math.degrees(math.atan2(vb[1], vb[0]))
            tot = sg["turn"] + ((pb - pa - sg["turn"] + 180) % 360 - 180)
            ang = math.radians(pa + tot * f)
            rm = sg["r_mid"] if sg["r_mid"] is not None else (ra + rb) / 2
            rad = (1 - f) * (1 - 2 * f) * ra + 4 * f * (1 - f) * rm + f * (2 * f - 1) * rb
            o["pos"] = (c[0] + rad * math.cos(ang), c[1] + rad * math.sin(ang))
            o["yaw"] = a[2] + (b[2] - a[2]) * f
            o["lift"] = sg["lift"] * min(1.0, 4 * u * (1 - u) * 1.6)
            o["pitch"] = -sg["toe"] * math.sin(math.pi * u)
            o["grounded"] = False
        elif k == "slide" and sg.get("ride") is not None:
            q = sg["ride"](min(max(t, sg["t0"]), sg["t1"]))
            o["pos"], o["yaw"] = (q[0], q[1]), q[2]
        elif k == "slide":
            e = glide(t - sg["t0"], sg["t1"] - sg["t0"], sg["p"])
            if sg.get("along") is not None:
                q = [float(sg["along"](z)) for z in (sg["t0"], min(max(t, sg["t0"]), sg["t1"]), sg["t1"])]
                e = min(1.0, max(0.0, (q[1] - q[0]) / (q[2] - q[0])))
            o["pos"] = tuple((a + (b - a) * e)[:2])
            o["yaw"] = a[2] + (b[2] - a[2]) * smooth(min(1, u * 1.4))
        elif k == "step":
            e = smooth(u ** sg["bias"])
            p = a + (b - a) * e
            if sg["via"] is not None:  # 半路绕一下：二次曲线正好经过 via
                m = np.array(sg["via"], float)
                cpt = 2 * m - (a[:2] + b[:2]) / 2
                q = (1 - e) ** 2 * a[:2] + 2 * e * (1 - e) * cpt + e * e * b[:2]
                p[:2] = q
            o["pos"] = (p[0], p[1])
            o["yaw"] = p[2]
            o["lift"] = sg["lift"] * math.sin(math.pi * u**0.9) ** 0.9
            off = -sg["off"] * (1 - smooth(u / 0.35)) if u < 0.35 else 0.0
            o["pitch"] = off - sg["toe"] * math.sin(math.pi * u) ** 1.3 + sg["land"] * smooth((u - 0.6) / 0.4)
            o["grounded"] = False
        else:
            b0, b1 = sg["blend"]
            T = sg["t1"] - sg["t0"]
            w = min(smooth((t - sg["t0"]) / b0), smooth((sg["t1"] - t) / b1))
            first = (t - sg["t0"]) < T / 2
            o["pos"] = (a[0], a[1]) if first else (b[0], b[1])
            o["yaw"] = a[2] if first else b[2]
            o["air"] = w
            o["pitch"] = -45.0 * (1 - smooth((t - sg["t0"]) / b0)) if first else -30.0 * smooth((sg["t1"] - t) / b1)
            o["grounded"] = False
        if k in ("plant", "slide") and "next" in sg:  # 要迈步、要起跳了：脚跟先慢慢提起来，再离地
            nx = sg["next"]
            up = {"step": nx.get("off", 0.0), "air": 45.0}.get(nx["kind"], 0.0)
            w = min(7.0, (sg["t1"] - sg["t0"]) * 0.6)
            o["pitch"] = -up * smooth((t - (sg["t1"] - w)) / max(w, 1e-6))
        return o


def plane(front=0.0, left=0.0):
    """刀在哪个斜面里转（往左转的方向为正，0 度 = 指向正前）：front = 前面比后面高多少度，left = 左边（背离镜头）比右边高多少度。"""
    a, b = math.tan(math.radians(front)), math.tan(math.radians(left))
    return unit(np.array([-a, -b, 1.0]))


def wheel(toward=0.0, fwd=0.0):
    """竖着的刀轮（画面里逆时针为正，0 度 = 指向正前，90 = 正上）：toward = 上半圈往镜头这边歪多少度，fwd = 前半圈往镜头这边歪多少度。"""
    a, b = math.tan(math.radians(toward)), math.tan(math.radians(fwd))
    return unit(np.array([-b, -1.0, -a]))


def cwheel(toward=0.0, fwd=0.0):
    """反着转的刀轮：画面里顺时针为正，0 度 = 指向正前，90 = 正下（往下劈用这个）。"""
    return -wheel(toward, fwd)


def segdist(p1, q1, p2, q2):
    """两条线段之间最近的距离。"""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    c, b = d1 @ r, d1 @ d2
    den = a * e - b * b
    s = np.clip((b * f - c * e) / den, 0, 1) if den > 1e-9 else 0.0
    t = (b * s + f) / e
    if t < 0:
        t, s = 0.0, np.clip(-c / a, 0, 1)
    elif t > 1:
        t, s = 1.0, np.clip((b - c) / a, 0, 1)
    return float(np.linalg.norm(p1 + d1 * s - p2 - d2 * t))
