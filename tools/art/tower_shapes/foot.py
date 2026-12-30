# 走到塔脚跟前：镜头不仰不转，跟游戏里一样。人高 1.75 米。
import math, sys, time
import numpy as np, cv2
from numba import njit, prange
from sdf import *
import sdf
from plate import smooth, field, sky, ridge, grass
JJ = dict(fastmath=True, cache=True)

@njit(**JJ)
def rid(x, z, k, o):
    s = 0.0; a = 0.5; t = 0.0; x /= k; z /= k
    for _ in range(o):
        s += a * (1 - abs(2 * vn(x, 0.37, z) - 1)); t += a
        x = x * 2.07 + 13.1; z = z * 2.07 + 7.9; a *= 0.5
    return s / t

@njit(**JJ)
def ground(n, x, z):
    """各座塔脚下的地有多高"""
    if n == 1:                                   # 针扎进来，石板往四面掀起来
        ax = -1.0; q = math.sqrt((x - ax) ** 2 + z * z) - 21.0; a = math.atan2(z, x - ax)
        lift = math.exp(-max(q, 0.0) / 10.0)
        k = vn(math.cos(a) * 2.6 + 9.0, 0.4, math.sin(a) * 2.6 + 9.0)
        return 1.6 * (rid(x, z, 16.0, 4) - 0.62) + lift * (1.0 + 9.0 * k * k) * (0.55 + 0.7 * rid(x, z, 8.0, 3)) - 0.4
    if n == 2:
        q = math.sqrt((x + 13.5) ** 2 * 0.62 + (z - 9.0) ** 2) - 7.6 + 2.6 * (vn(x * 0.22, 0.5, z * 0.22) - 0.5)      # 人站的一小块石头
        return -0.40 + 1.0 * (1 - ss(-2.4, 1.2, q)) + 0.7 * (rid(x, z, 5.0, 4) - 0.6) * (1 - ss(-3.0, 4.0, q)) - 3.0 * ss(1.0, 9.0, q)
    if n == 3:                                   # 地像一块布，让针带起来一块，四面全是褶
        bx = -3.0; dx = x - bx; q = math.sqrt(dx * dx + z * z); a = math.atan2(z, dx)
        up = 18.0 * math.exp(-max(q - 7.0, 0.0) / 13.0) + 3.0 * math.exp(-q / 40.0)
        w = a + 0.10 * math.sin(q * 0.09) + 0.5 * vn(a * 1.5, 0.2, 0.4)
        f = (1 - abs(2 * vn(math.cos(w) * 3.4 + 7, 0.5, math.sin(w) * 3.4 + 7) - 1)) - 0.62
        f2 = math.sin(w * 26.0 + 2.0 * vn(a * 3.0, 0.7, 0.1))
        e = math.exp(-((q - 16.0) / 24.0) ** 2)
        g = 0.10 + 0.90 * ss(-0.10, 0.55, math.sin(a))
        return up + f * (9.5 * e * g + 0.8) + f2 * 0.85 * e * ss(0.0, 0.6, math.sin(a)) * ss(6.0, 14.0, q) + 0.35 * (rid(x, z, 12.0, 4) - 0.6) - 0.8
    if n == 4:                                   # 灭了的蜡烛顶上：一汪凝住的蜡，中间洼，芯子跟前鼓一圈
        q = math.sqrt((x + 17.0) ** 2 + z * z)
        return 3.6 * math.exp(-((q - 7.0) / 7.0) ** 2) + 1.0 * (vn(x / 26.0, 0.5, z / 17.0) - 0.5) + 0.35 * (vn(x / 7.0, 0.5, z / 5.0) - 0.5) - 0.6 + (15.0 + 13.0 * vn(math.atan2(z, x) * 5.0, 0.3, 0.9) + 5.0 * vn(math.atan2(z, x) * 17.0, 0.3, 0.9)) * math.exp(-((q - 215.0) / 30.0) ** 2)
    if n == 5:
        s = 0.0
        for i in range(4):                       # 门槛前几级石阶
            s += 0.42 * (1.0 if z < 15.0 + i * 2.6 else 0.0)
        s -= 0.0
        c = abs(((x + 300.0 + 3.0 * math.floor(z / 5.0)) % 7.0) - 3.5); e = abs(((z + 300.0) % 5.0) - 2.5)
        return s - 0.10 * (1 - ss(0.0, 0.12, min(3.5 - c, 2.5 - e))) + 0.10 * (rid(x, z, 5.0, 4) - 0.6) - 1.1
    return 0.9 * (rid(x, z, 22.0, 4) - 0.62) - 0.15

@njit(**JJ)
def tower(n, x, y, z):
    if n == 2: return sd(2, x, y + 17.6, z)          # 针尖离水面两米多
    if n == 4:
        return 1e6
    return sd(n, x, y, z)

@njit(**JJ)
def extra(n, x, y, z, G, R):
    d = 1e6
    for i in range(G.shape[0] - 1):
        if R[i] <= 0 or R[i + 1] <= 0: continue
        e = cap(x, y, z, G[i, 0], G[i, 1], G[i, 2], G[i + 1, 0], G[i + 1, 1], G[i + 1, 2], R[i], R[i + 1])
        if e < d: d = e
    return d

@njit(**JJ)
def scene(n, x, y, z, G, R, bb):
    g = y - ground(n, x, z)
    g *= 0.62 if n != 3 else 0.26
    t = tower(n, x, y, z)
    if n == 1 and t < 6.0 and z > 0:                 # 一道裂缝从上头一直裂到地里
        cx = -4.0 + 3.4 * math.sin(y * 0.11) + 4.0 * (vn(0.3, y * 0.25, 0.7) - 0.5) + y * 0.04
        w = 0.30 + 0.020 * y + 0.8 * vn(0.9, y * 0.4, 0.2)
        u = x * C1 - y * S1
        c = max(abs(x - cx) - w, 16.0 - math.sqrt(u * u + z * z))
        t = smax(t, -c * 0.7, 0.4)
    e = 1e6
    if bb[0] - 4 < x < bb[1] + 4 and y < bb[3] + 6: e = extra(n, x, y, z, G, R)
    m = 0
    d = g
    if t < d: d = t; m = 1
    if e < d: d = e; m = 2
    return d, m

@njit(**JJ)
def march(n, ox, oy, oz, dx, dy, dz, tm, k, G, R, bb):
    t = 0.0
    for _ in range(520):
        x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
        d, m = scene(n, x, y, z, G, R, bb)
        if d < k * (t + 20.0): return t, m
        t += d * 0.9
        if t > tm: break
    return -1.0, 0

@njit(**JJ)
def norm(n, x, y, z, e, G, R, bb):
    a = scene(n, x + e, y - e, z - e, G, R, bb)[0]; b = scene(n, x - e, y - e, z + e, G, R, bb)[0]
    c = scene(n, x - e, y + e, z - e, G, R, bb)[0]; f = scene(n, x + e, y + e, z + e, G, R, bb)[0]
    nx = a - b - c + f; ny = -a - b + c + f; nz = -a + b - c + f
    q = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    return nx / q, ny / q, nz / q

@njit(**JJ)
def light(n, x, y, z, nx, ny, nz, m, G, R, bb, lx, ly, lz, key, dx, dy, dz):
    # 石头的粗细
    k = 0.55 if m == 0 else 0.35
    a1 = fbm(x * k, y * k, z * k, 5); a2 = fbm(x * 2.3 + 3, y * 0.6, z * 2.3, 4)
    e = 0.12
    bx = fbm((x + e) * 0.9, y * 0.9, z * 0.9, 4) - fbm((x - e) * 0.9, y * 0.9, z * 0.9, 4)
    by = fbm(x * 0.9, (y + e) * 0.9, z * 0.9, 4) - fbm(x * 0.9, (y - e) * 0.9, z * 0.9, 4)
    bz = fbm(x * 0.9, y * 0.9, (z + e) * 0.9, 4) - fbm(x * 0.9, y * 0.9, (z - e) * 0.9, 4)
    s = 2.0 if m == 1 else 1.4
    if n == 4 and m == 0: s = 0.3
    if m == 2: s = 1.2
    nx -= bx * s; ny -= by * s; nz -= bz * s
    q = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= q; ny /= q; nz /= q
    alb = 0.52 * (0.62 + 0.76 * a1) if m == 1 else 0.34 * (0.5 + 0.9 * a1)
    if n == 4 and m == 0: alb = 0.62 * (0.85 + 0.3 * a1)
    if n == 5 and m == 0: alb = 0.50 * (0.45 + 0.9 * a1)
    if n == 3 and m == 0: alb *= 1.45
    if m == 1: alb *= (0.74 + 0.5 * a2) * (0.50 + 0.85 * ss(0.30, 0.62, fbm(x * 0.42 + 5, y * 0.022, z * 0.42, 4)))
    if m == 2: alb = 0.035
    # 影子
    sh = 1.0; t = 0.6
    if nx * lx + ny * ly + nz * lz > 0:
        for _ in range(46):
            h = scene(n, x + lx * t + nx * .1, y + ly * t + ny * .1, z + lz * t + nz * .1, G, R, bb)[0]
            sh = min(sh, 9.0 * h / t)
            if sh < 0.01 or t > 260: break
            t += cl(h, 0.4, 14.0)
        sh = cl(sh, 0.0, 1.0)
    ao = 0.0; w = 1.0
    for i in range(1, 6):
        r = 0.7 * i * i * 0.55
        ao += w * max(r - scene(n, x + nx * r, y + ny * r, z + nz * r, G, R, bb)[0], 0.0) / r; w *= 0.75
    ao = max(0.0, 1.0 - ao * 0.55)
    dif = max(nx * lx + ny * ly + nz * lz, 0.0) * sh
    # 迎光湿亮
    hx = lx - dx; hy = ly - dy; hz_ = lz - dz; q = math.sqrt(hx * hx + hy * hy + hz_ * hz_)
    sp = max((nx * hx + ny * hy + nz * hz_) / q, 0.0) ** 42.0 * sh
    amb = (0.16 + 0.20 * max(ny, 0.0) + 0.09 * max(-nz, 0.0)) * ao
    if n == 6: amb = amb * 1.5 + 0.11 * max(nx * 0.8 + nz * 0.3 + 0.2, 0.0) * (0.35 + 0.65 * ao)
    return alb * (amb + key * dif) + sp * key * (0.10 if m == 1 else 0.20)

@njit(parallel=True, fastmath=True, cache=True)
def render(n, W, H, ex, ey, ez, x0, x1, y0, y1, bg, fc, G, R, bb, L, key, wet, wy, fogk):
    out = np.zeros((H, W), np.float32); dep = np.full((H, W), 1e9, np.float32); mm = np.full((H, W), -1, np.int8)
    k = (y1 - y0) / H / ez * 0.30
    hb, wb = bg.shape
    for j in prange(H):
        Y = y1 - (j + .5) / H * (y1 - y0)
        for i in range(W):
            X = x0 + (i + .5) / W * (x1 - x0)
            dx = X - ex; dy = Y - ey; dz = -ez; l = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= l; dy /= l; dz /= l
            t, m = march(n, ex, ey, ez, dx, dy, dz, 900.0, k, G, R, bb)
            b = bg[min(int(j * hb / H), hb - 1), min(int(i * wb / W), wb - 1)]; fb = fc[min(int(j * hb / H), hb - 1), min(int(i * wb / W), wb - 1)]
            # 水面
            tw = 1e9
            if wet > 0 and dy < -1e-5: tw = (wy - ey) / dy
            if tw < 1e8 and (t < 0 or tw < t):
                x = ex + dx * tw; z = ez + dz * tw
                rp = 0.018 + 0.010 * cl(tw / 200.0, 0.0, 1.0)
                nx = (vn(x * 0.9, 1.3, z * 0.35) - .5) * rp * 2 + (vn(x * 2.7, 5.3, z * 0.9) - .5) * rp; nz = (vn(x * 0.5 + 9, 2.3, z * 1.1) - .5) * rp * 3
                if n == 2:                          # 针尖刚滴下来一滴，水上一圈圈
                    q = math.sqrt(x * x + z * z); s = math.sin(q * 1.5) * math.exp(-q / 16.0) * 0.12
                    nx += s * x / (q + .1); nz += s * z / (q + .1)
                ny = 1.0; q = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= q; ny /= q; nz /= q
                c = -(dx * nx + dy * ny + dz * nz)
                rx = dx + 2 * c * nx; ry = dy + 2 * c * ny; rz = dz + 2 * c * nz
                if ry < 0.01: ry = 0.01
                t2, m2 = march(n, x, wy + 0.05, z, rx, ry, rz, 700.0, k * 2, G, R, bb)
                # 倒影里的天：按反过来的方向去天上取
                sx = x + rx * 0; yy = ey + (ry / max(-rz, 0.05)) * ez if rz < 0 else y1
                J2 = (y1 - yy) / (y1 - y0) * hb; I2 = ((ex + rx / max(-rz, 0.05) * ez) - x0) / (x1 - x0) * wb
                v = bg[int(cl(J2, 0, hb - 1)), int(cl(I2, 0, wb - 1))]
                if t2 > 0:
                    a = x + rx * t2; bb_ = wy + 0.05 + ry * t2; c2 = z + rz * t2
                    n1, n2, n3 = norm(n, a, bb_, c2, 0.15, G, R, bb)
                    u = light(n, a, bb_, c2, n1, n2, n3, m2, G, R, bb, L[0], L[1], L[2], key, rx, ry, rz)
                    f = 1 - math.exp(-(t2 + tw - ez) * fogk) if t2 + tw > ez else 0.0
                    v = u * (1 - f) + v * f
                fr = 0.05 + 0.95 * (1 - c) ** 4.0
                v = v * cl(fr * 1.05, 0.16, 0.92) * wet
                f = 1 - math.exp(-max(tw - ez, 0.0) * fogk * 1.0)
                out[j, i] = v * (1 - f) + fb * f; dep[j, i] = tw; mm[j, i] = 3
                continue
            if t < 0:
                out[j, i] = b; continue
            x = ex + dx * t; y = ey + dy * t; z = ez + dz * t
            nx, ny, nz = norm(n, x, y, z, max(0.05, k * t * 1.5), G, R, bb)
            v = light(n, x, y, z, nx, ny, nz, m, G, R, bb, L[0], L[1], L[2], key, dx, dy, dz)
            f = 1 - math.exp(-max(t - ez * .93, 0.0) * fogk)
            f = f + (1 - f) * 0.55 * math.exp(-max(y, 0.0) / 5.0) * fbm(x * 0.03, y * 0.10, z * 0.03 + 3, 3) * ss(-20.0, -90.0, z)
            out[j, i] = v * (1 - f) + fb * f; dep[j, i] = t; mm[j, i] = m
    return out, dep, mm
