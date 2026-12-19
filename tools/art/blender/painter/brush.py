"""逐笔上色的“画家”内核（numba）。

一遍一遍画：先用大笔把整层铺满，再换小笔，只在“画得还不够像”的地方补。和滤镜的区别在三处：
  1. 每一笔是一个离散的决定：从哪里起笔、顺着哪条线走、走到哪里停、蘸什么颜色；
  2. 笔顺着构件走（TH：梁顺长度、瓦和墙顺着雨水往下流的方向、地面横着），遇到别的构件且颜色差得多就停；
     颜色差得不多就不停，直接盖过去，暗处的窗棂、板缝因此并成一整块（MERGE）；
  3. 哪里准用多细的笔由 D 决定（D = 这里值不值得细画）。D 低的地方大笔画完就不再碰。
"""
import math

import numpy as np
from numba import njit


@njit(cache=True)
def _smooth(e0, e1, x):
    t = (x - e0) / (e1 - e0)
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    return t * t * (3.0 - 2.0 * t)


@njit(cache=True)
def paint_pass(P, CA, SID, T, A, DO, PID, TH, D, CLS, seeds, R, first, prm, cls_tab, seed):
    """画一遍。
    P (H,W,3) 已经画上去的颜色（乘过覆盖度）；CA (H,W) 覆盖度；SID (H,W) 最上面那一笔的随机号（最后压一点笔痕用）
    T 目标颜色（显示空间 0..1）；A 这一层的遮罩；DO 遮罩外离边多远（像素）；PID 构件随机色；TH 笔向（图像坐标，弧度）
    D 细画程度 0..1；CLS 材质类别；seeds (N,2) 起笔点 (x,y)；R 笔半径（像素）
    prm = [tau_fine, tau_coarse, merge_fine, merge_coarse, r_fine, r_coarse, wet, edge_out]
    cls_tab[类] = [笔长/半径, 明度抖动, 冷暖抖动, 飞白, 笔边软硬, 两头收细]
    """
    np.random.seed(seed)
    H, W = A.shape
    scr = np.zeros((H, W), np.float32)
    NP = 40
    path = np.zeros((2 * NP + 1, 2), np.float32)
    bris = np.zeros(24, np.float32)
    tau_f, tau_c, mg_f, mg_c, r_fine, r_coarse, wet, edge_out = prm[0], prm[1], prm[2], prm[3], prm[4], prm[5], prm[6], prm[7]
    done = 0
    for si in range(seeds.shape[0]):
        sx = seeds[si, 0]
        sy = seeds[si, 1]
        if A[sy, sx] < 0.5:
            continue
        d = D[sy, sx]
        r_allow = r_fine * (r_coarse / r_fine) ** (1.0 - d)
        cov = CA[sy, sx]
        if cov > 0.6 and R < r_allow * 0.75:
            continue
        tr = T[sy, sx, 0]
        tg = T[sy, sx, 1]
        tb = T[sy, sx, 2]
        if (not first) and cov > 0.6:
            inv = 1.0 / cov
            err = (abs(P[sy, sx, 0] * inv - tr) + abs(P[sy, sx, 1] * inv - tg) + abs(P[sy, sx, 2] * inv - tb)) / 3.0
            if err < tau_f + (tau_c - tau_f) * (1.0 - d):
                continue
        cls = CLS[sy, sx]
        lf = cls_tab[cls, 0]
        jv = cls_tab[cls, 1]
        jh = cls_tab[cls, 2]
        gap = cls_tab[cls, 3]
        soft = cls_tab[cls, 4]
        taper = cls_tab[cls, 5]
        merge = mg_f + (mg_c - mg_f) * (1.0 - d)
        # 蘸色：目标色加一点抖动（亮处抖得多、暗处少），再带一点底下已有的颜色（湿画法）
        g = 1.0 + jv * np.random.randn() * (0.35 + 0.65 * d)
        hs = jh * np.random.randn() * (0.4 + 0.6 * d)
        cr = max(0.0, tr * g * (1.0 + hs))
        cg = max(0.0, tg * g)
        cb = max(0.0, tb * g * (1.0 - hs))
        if cov > 0.6 and wet > 0.0:
            inv = 1.0 / cov
            cr = cr * (1.0 - wet) + P[sy, sx, 0] * inv * wet
            cg = cg * (1.0 - wet) + P[sy, sx, 1] * inv * wet
            cb = cb * (1.0 - wet) + P[sy, sx, 2] * inv * wet
        p0 = PID[sy, sx, 0]
        p1 = PID[sy, sx, 1]
        p2 = PID[sy, sx, 2]
        # 走笔：从起笔点往两头顺着笔向走
        lmax = R * lf * (0.55 + 0.9 * np.random.random())
        step = max(1.0, R * 0.5)
        nmax = min(NP, int(lmax / step / 2.0) + 1)
        lo = NP
        hi = NP
        path[NP, 0] = sx
        path[NP, 1] = sy
        for sgn in (1.0, -1.0):
            px = float(sx)
            py = float(sy)
            th = TH[sy, sx]
            dx = math.cos(th) * sgn
            dy = math.sin(th) * sgn
            for k in range(nmax):
                nx = px + dx * step
                ny = py + dy * step
                ix = int(nx + 0.5)
                iy = int(ny + 0.5)
                if ix < 0 or iy < 0 or ix >= W or iy >= H:
                    break
                if A[iy, ix] < 0.5 and DO[iy, ix] > R * edge_out:
                    break
                dr = (abs(T[iy, ix, 0] - tr) + abs(T[iy, ix, 1] - tg) + abs(T[iy, ix, 2] - tb)) / 3.0
                dp = (PID[iy, ix, 0] - p0) ** 2 + (PID[iy, ix, 1] - p1) ** 2 + (PID[iy, ix, 2] - p2) ** 2
                if dp > 0.003 and dr > merge:
                    break
                c2 = CA[iy, ix]
                if c2 > 0.9:
                    inv = 1.0 / c2
                    cur = (abs(P[iy, ix, 0] * inv - T[iy, ix, 0]) + abs(P[iy, ix, 1] * inv - T[iy, ix, 1])
                           + abs(P[iy, ix, 2] * inv - T[iy, ix, 2])) / 3.0
                    if dr > cur + 0.02:
                        break
                px = nx
                py = ny
                if sgn > 0:
                    hi += 1
                    path[hi, 0] = px
                    path[hi, 1] = py
                else:
                    lo -= 1
                    path[lo, 0] = px
                    path[lo, 1] = py
                t2 = TH[iy, ix]
                ddx = math.cos(t2)
                ddy = math.sin(t2)
                if ddx * dx + ddy * dy < 0.0:
                    ddx = -ddx
                    ddy = -ddy
                dx = 0.6 * ddx + 0.4 * dx
                dy = 0.6 * ddy + 0.4 * dy
                nrm = math.sqrt(dx * dx + dy * dy)
                if nrm < 1e-6:
                    break
                dx /= nrm
                dy /= nrm
        n = hi - lo + 1
        # 笔毛：横着笔身的一条明暗（几根毛没蘸上颜料 → 顺着笔走的飞白）
        for b in range(24):
            v = 1.0 - gap * np.random.random() ** 2
            if np.random.random() < gap * 0.3:
                v *= 0.4
            bris[b] = v
        dry = np.random.random() * gap * 2.0
        x_lo = W
        x_hi = 0
        y_lo = H
        y_hi = 0
        sub = 2 if n > 1 else 1
        for i in range(lo, hi + 1):
            for s in range(sub):
                if i == hi and s > 0:
                    break
                f = s / sub
                if i < hi:
                    cx = path[i, 0] * (1 - f) + path[i + 1, 0] * f
                    cy = path[i, 1] * (1 - f) + path[i + 1, 1] * f
                    ux = path[i + 1, 0] - path[i, 0]
                    uy = path[i + 1, 1] - path[i, 1]
                elif n > 1:
                    cx = path[i, 0]
                    cy = path[i, 1]
                    ux = path[i, 0] - path[i - 1, 0]
                    uy = path[i, 1] - path[i - 1, 1]
                else:
                    cx = path[i, 0]
                    cy = path[i, 1]
                    ux = math.cos(TH[sy, sx])
                    uy = math.sin(TH[sy, sx])
                un = math.sqrt(ux * ux + uy * uy)
                if un < 1e-6:
                    ux = 1.0
                    uy = 0.0
                else:
                    ux /= un
                    uy /= un
                t = (i - lo + f) / max(1, n - 1) if n > 1 else 0.5
                e = 2.0 * abs(t - 0.5)
                rad = R * (1.0 - taper * e * e)
                if rad < 0.8:
                    rad = 0.8
                opac = 1.0 - 0.5 * dry * t
                bx0 = max(0, int(cx - rad - 1))
                bx1 = min(W - 1, int(cx + rad + 1))
                by0 = max(0, int(cy - rad - 1))
                by1 = min(H - 1, int(cy + rad + 1))
                if bx0 < x_lo:
                    x_lo = bx0
                if bx1 > x_hi:
                    x_hi = bx1
                if by0 < y_lo:
                    y_lo = by0
                if by1 > y_hi:
                    y_hi = by1
                for y in range(by0, by1 + 1):
                    for x in range(bx0, bx1 + 1):
                        qx = x - cx
                        qy = y - cy
                        rr = math.sqrt(qx * qx + qy * qy) / rad
                        if rr >= 1.0:
                            continue
                        u = (-uy * qx + ux * qy) / R
                        bi = int((u * 0.5 + 0.5) * 23.999)
                        if bi < 0:
                            bi = 0
                        elif bi > 23:
                            bi = 23
                        a = opac * (1.0 - _smooth(1.0 - soft, 1.0, rr)) * bris[bi] ** (1.0 + 1.5 * t * dry)
                        if a > scr[y, x]:
                            scr[y, x] = a
        ov = np.random.random() * 0.22
        sid = np.random.random()
        e_out = min(R * edge_out, 7.0) * (0.3 + 0.7 * np.random.random())
        for y in range(y_lo, y_hi + 1):
            for x in range(x_lo, x_hi + 1):
                a = scr[y, x]
                if a <= 0.0:
                    continue
                scr[y, x] = 0.0
                if A[y, x] < 0.5:
                    if DO[y, x] > e_out:
                        continue
                else:
                    dp = (PID[y, x, 0] - p0) ** 2 + (PID[y, x, 1] - p1) ** 2 + (PID[y, x, 2] - p2) ** 2
                    if dp > 0.003:
                        dr = (abs(T[y, x, 0] - tr) + abs(T[y, x, 1] - tg) + abs(T[y, x, 2] - tb)) / 3.0
                        if dr > merge:
                            a *= ov
                if a < 0.004:
                    continue
                P[y, x, 0] = P[y, x, 0] * (1.0 - a) + cr * a
                P[y, x, 1] = P[y, x, 1] * (1.0 - a) + cg * a
                P[y, x, 2] = P[y, x, 2] * (1.0 - a) + cb * a
                CA[y, x] = CA[y, x] * (1.0 - a) + a
                if a > 0.45:
                    SID[y, x] = sid
        done += 1
    return done


def seeds_for(H, W, R, k, rng):
    """抖动网格上的起笔点，打乱顺序。"""
    step = max(1.0, R * k)
    ys = np.arange(step / 2, H, step)
    xs = np.arange(step / 2, W, step)
    gx, gy = np.meshgrid(xs, ys)
    gx = gx + rng.uniform(-0.5, 0.5, gx.shape) * step
    gy = gy + rng.uniform(-0.5, 0.5, gy.shape) * step
    pts = np.stack([np.clip(gx.ravel(), 0, W - 1), np.clip(gy.ravel(), 0, H - 1)], -1).astype(np.int32)
    rng.shuffle(pts)
    return pts


def paint_layer(T, A, DO, PID, TH, D, CLS, cls_tab, radii, prm, seed=1, log=None):
    """把一层从大笔到小笔画完。返回 (颜色 H,W,3 未乘透明度, 覆盖度 H,W, 笔号图)。"""
    H, W = A.shape
    P = np.zeros((H, W, 3), np.float32)
    CA = np.zeros((H, W), np.float32)
    SID = np.zeros((H, W), np.float32)
    rng = np.random.default_rng(seed)
    T = np.ascontiguousarray(T, np.float32)
    for i, R in enumerate(radii):
        pts = seeds_for(H, W, R, 0.8 if i else 0.7, rng)
        n = paint_pass(P, CA, SID, T, A, DO, PID, TH, D, CLS, pts, float(R), i == 0, prm, cls_tab, seed * 100 + i)
        if log:
            log(f"    笔半径 {R:5.1f}px：{n} 笔")
    # 还露着底的地方（细缝）用最小的笔补上
    pts = seeds_for(H, W, 1.2, 1.0, rng)
    prm2 = prm.copy()
    prm2[4] = 1.0
    prm2[5] = 1.0
    hole = (A > 0.5) & (CA < 0.6)
    if hole.any():
        n = paint_pass(P, CA, SID, T, np.where(hole, A, 0).astype(np.float32), DO, PID, TH, D, CLS, pts, 1.6, True, prm2, cls_tab, seed * 100 + 99)
        if log:
            log(f"    补缝：{n} 笔")
    col = P / np.maximum(CA[..., None], 1e-4)
    return col, CA, SID
