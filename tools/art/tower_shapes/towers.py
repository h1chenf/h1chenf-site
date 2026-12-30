# 六座塔各自的线、火、名字；统一拍成 (盖住几成, 亮暗用的朝向, 遮蔽, 是不是线, 厚薄)
import math, os
import numpy as np, cv2
from sdf import *
import smoke

NAME = {1: "断了又缝上的针", 2: "悬在半空的针", 3: "弯下来的针", 4: "没散的烟", 5: "留着的门", 6: "等人的人"}
MID = {1: 14.0, 2: 0.0, 3: 70.0, 4: 6.0, 5: 0.0, 6: 14.0}          # 大形横着的正中

def lo1(u, v, out=0.8, r=20.3):
    return [u * C1 + v * S1, -u * S1 + v * C1, math.sqrt(max(r * r - u * u, 0)) + out]
def up1(a, b, out=0.8, r=18.4):
    return [O2X + a * C2 + b * S2, O2Y - a * S2 + b * C2, math.sqrt(max(r * r - a * a, 0)) + out]
def axis3(v, u=0.0, z=0.0):
    px, py, h, s = 0.0, -20.0, math.radians(-13.0), 90.0
    if v <= s: return [px + math.sin(h) * v + math.cos(h) * u * -1 * -1, py + math.cos(h) * v, z], h
    px += math.sin(h) * s; py += math.cos(h) * s
    for R, tn in ((700.0, 26.0), (262.0, 40.0), (100.0, 84.0)):
        tn = math.radians(tn); cx, cy = px + math.cos(h) * R, py - math.sin(h) * R
        a = min((v - s) / R, tn)
        q = h + a
        if v <= s + R * tn + 1e-6: return [cx - (R + u) * math.cos(q), cy + (R + u) * math.sin(q), z], q
        px, py = cx - R * math.cos(h + tn), cy + R * math.sin(h + tn); h += tn; s += R * tn
    return [px, py, z], h
TOT3 = 90 + sum(R * math.radians(t) for R, t in ((700.0, 26.0), (262.0, 40.0), (100.0, 84.0)))

def threads(n, near=False):
    o = []
    rg = np.random.default_rng(5)
    if n == 1:
        U = [(-14.5, 47.0), (-5.0, 40.0), (5.0, 33.0), (14.0, 27.0)]
        L = [(-15.5, 296.0), (-5.5, 287.0), (5.0, 279.0), (15.0, 271.0)]
        for i, j in ((0, 1), (1, 0), (1, 2), (2, 1), (2, 3), (3, 2), (0, 0), (3, 3)):
            a, b = lo1(*L[i]), up1(*U[j])
            o.append(curve([a, b], 1.45, 0.4))
        # 拽住上半截的长线，绷直了拴到左边远处
        o.append(curve([up1(-15.0, 74.0), [-330.0, 40.0, -120.0]], 1.0, 0.5, sag=5.0))
        o.append(curve([up1(-16.5, 60.0), [-262.0, 0.0, 30.0]], 1.0, 0.5, sag=4.0))
        o.append(curve([up1(-13.0, 104.0, 0.0, 14), [-420.0, 60.0, -200.0]], 1.0, 0.5, sag=7.0))
        # 线头垂着
        p = up1(*U[3]); o.append(curve([p, [p[0] + 3, p[1] - 40, p[2] + 3], [p[0] + 1, p[1] - 92, p[2] + 5], [p[0] + 9, p[1] - 150, p[2] + 4]], 1.1, 0.4, r1=0.7))
        p = lo1(*L[0]); o.append(curve([p, [p[0] - 5, p[1] - 30, p[2] + 4], [p[0] - 3, p[1] - 74, p[2] + 5], [p[0] - 8, p[1] - 112, p[2] + 6]], 1.1, 0.4, r1=0.7))
    if n == 2:
        t = Y2 + 519.0
        o.append(curve([[-2.0, t, 0.0], [-1.2, 980.0, 0.0]], 1.35, 0.5))
        o.append(curve([[2.4, t, 0.0], [1.2, 980.0, 0.0]], 1.35, 0.5))
        o.append(curve([[1.5, t, 0.0], [7.0, t - 16, 12.5], [17.0, t - 88, 13.0], [27.0, t - 210, 12.0], [23.0, t - 330, 10.0], [30.0, t - 440, 12.0], [37.0, 34.0, 16.0], [50.0, 3.0, 20.0], [78.0, 0.8, 24.0], [96.0, 0.8, 40.0]], 1.2, 0.4))
    if n == 3:
        p, h = axis3(TOT3 - 38.0)
        o.append(curve([[p[0] - 1.5, p[1], 0.0], [p[0] + 1.0, 0.0, 6.0]], 1.2, 0.5))
        o.append(curve([[p[0] + 2.0, p[1], 0.0], [p[0] + 9.0, p[1] - 130, 4.0], [p[0] + 5.0, p[1] - 270, 6.0], [p[0] + 14.0, 60.0, 8.0], [p[0] + 26.0, 0.5, 14.0], [p[0] + 60.0, 0.5, 20.0]], 1.2, 0.4))
    if n == 5:
        o.append(curve([[-14.0, 562.0, 8.0], [-14.0, 505.0, 8.0]], 0.7, 0.4))
    return o

def fire(n):
    if n == 1:
        p = up1(0.0, 128.0, 0, 0); return p[0], p[1], 0.0
    if n == 2: return 0.0, Y2 + 440.0, 0.0
    if n == 3:
        p, h = axis3(TOT3 - 45.0, -4.0); return p[0], p[1], 0.0
    if n == 4: return None
    if n == 5: return -14.0, 500.0, 6.0
    return 57.0, 505.0, 0.0

_S = {}
def wick3(seg=0):
    """烛芯：三股拧成一根，烧焦了，弯着，头上散开、长短不齐。答每一股的 (点, 粗细)"""
    A, _ = curve([[-15.0, -14.0, 0.0], [-15.5, 0.0, 0.0], [-12.0, 14.0, 0.0], [-5.0, 28.0, 0.0], [0.5, 40.0, 0.0], [2.0, 50.0, 0.0]], 1.0, 0.2)
    s = np.linspace(0, 1, len(A)); o = []
    tg = np.gradient(A, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nn = np.stack([tg[:, 1], -tg[:, 0], tg[:, 2]], 1); bb = np.array([0, 0, 1.0])
    for i, (end, sp) in enumerate(((.93, -1.0), (.86, .6), (.80, 1.5))):
        m = s <= end; q = s[m] / end; f = i * 2.094 + s[m] * 15.5; r = 2.5 - .5 * s[m] + 4.2 * np.clip((q - .84) / .16, 0, 1) ** 2
        n1 = np.array([vn(a * 26.0, 3.1 + i, .7) - .5 for a in s[m]])
        P = A[m] + nn[m] * (np.cos(f) * r)[:, None] + bb * (np.sin(f) * r)[:, None] + nn[m] * (sp * 3.0 * np.clip((q - .80) / .2, 0, 1) ** 2)[:, None]
        R = (2.45 - .55 * s[m]) * (1 + .34 * n1) * (1 - .62 * np.clip((q - .90) / .10, 0, 1) ** 1.5)
        if seg: j = np.linspace(0, len(P) - 1, seg + 1).astype(int); P, R = P[j], R[j]
        o.append((P, R))
    return o
def wick():
    q = wick3(); return np.vstack([p for p, _ in q]), np.concatenate([r for _, r in q])
def wisp():
    if "P" not in _S:
        f = "wisp.npy"
        if not os.path.exists(f):
            P = smoke.blow(420, 1100, 520.0, 16 * 3.7, 80.0, 0.42, 60.0, 430.0, 6.5, 0.0065, 0.014)
            P[..., 1] += 46.0
            np.save(f, P)
        _S["P"] = np.load(f)
    return _S["P"]

def wisp_far():
    P = wisp().copy(); q = np.clip((P[..., 1] - 42.0) / 85.0, 0, 1); q = (.32 + .68 * q ** .85)[..., None]
    c = np.array([1.5, 0.0]); P[..., [0, 2]] = (P[..., [0, 2]] - c) * q + c
    return P

def take(n, W, H, ex, ey, ez, x0, x1, y0, y1, reach=14.0, floor=-8.0, near=False, zn=130.0, zf=-130.0):
    dep, nor, ao, pos = shoot(n if n != 4 else 0, 2, 2, ex, ey, ez, x0, x1, y0, y1, 1.0, -1.0, 1.0, floor) if n == 4 else shoot(n, W, H, ex, ey, ez, x0, x1, y0, y1, zn, zf, reach, floor)
    mat = np.zeros((H, W), np.int8)
    thick = None
    if n == 4:
        dep = np.full((H, W), 1e9, np.float32); nor = np.zeros((H, W, 3), np.float32); ao = np.ones((H, W), np.float32); pos = np.zeros((H, W, 3), np.float32)
        P = wisp_far()
        d, nn, th, lay = smoke.sheet(P, W, H, ex, ey, ez, x0, x1, y0, y1, 1.0)
        m = d < 1e8
        dep[m] = d[m]; nor[m] = nn[m]; thick = th
        ys = np.linspace(y1, y0, H, endpoint=False)[:, None] + np.zeros((1, W)); pos[..., 1] = ys
        # 烛芯：烧黑的一截，弯着
        P2, R2 = wick()
        beads(P2, R2, dep, nor, ao, pos, mat, 2, W, H, ex, ey, ez, x0, x1, y0, y1)
        thick[mat == 2] = 9.0
    for P, R in threads(n, near):
        beads(P, R, dep, nor, ao, pos, mat, 1, W, H, ex, ey, ez, x0, x1, y0, y1)
    return dep, nor, ao, pos, mat, thick
