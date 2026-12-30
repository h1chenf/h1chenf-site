# 六座塔的剪影稿：用算式直接画形，不建模型。米，y 朝上，z 朝看的人，塔脚在原点。
import math
import numpy as np
from numba import njit, prange

J = dict(fastmath=True, cache=True)

# ---------- 小工具 ----------
@njit(**J)
def hsh(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n / 4294967295.0

@njit(**J)
def vn(x, y, z):
    i = math.floor(x); j = math.floor(y); k = math.floor(z)
    fx = x - i; fy = y - j; fz = z - k
    i = int(i); j = int(j); k = int(k)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz)
    a = hsh(i, j, k) * (1 - fx) + hsh(i + 1, j, k) * fx
    b = hsh(i, j + 1, k) * (1 - fx) + hsh(i + 1, j + 1, k) * fx
    c = hsh(i, j, k + 1) * (1 - fx) + hsh(i + 1, j, k + 1) * fx
    d = hsh(i, j + 1, k + 1) * (1 - fx) + hsh(i + 1, j + 1, k + 1) * fx
    return (a * (1 - fy) + b * fy) * (1 - fz) + (c * (1 - fy) + d * fy) * fz

@njit(**J)
def fbm(x, y, z, o):
    s = 0.0; a = 0.5; t = 0.0
    for _ in range(o):
        s += a * vn(x, y, z); t += a
        x = x * 2.03 + 17.1; y = y * 2.03 + 5.3; z = z * 2.03 + 9.7; a *= 0.5
    return s / t

@njit(**J)
def ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)

@njit(**J)
def cl(x, a, b):
    return a if x < a else (b if x > b else x)

@njit(**J)
def mix(a, b, t):
    return a + (b - a) * t

@njit(**J)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25

@njit(**J)
def smax(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25

@njit(**J)
def cap(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    ux = bx - ax; uy = by - ay; uz = bz - az
    vx = x - ax; vy = y - ay; vz = z - az
    t = (vx * ux + vy * uy + vz * uz) / (ux * ux + uy * uy + uz * uz)
    t = cl(t, 0.0, 1.0)
    dx = vx - ux * t; dy = vy - uy * t; dz = vz - uz * t
    return math.sqrt(dx * dx + dy * dy + dz * dz) - (ra + (rb - ra) * t)

@njit(**J)
def ell(x, y, z, a, b, c):
    k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2)
    k1 = math.sqrt((x / (a * a)) ** 2 + (y / (b * b)) ** 2 + (z / (c * c)) ** 2)
    return k0 * (k0 - 1.0) / max(k1, 1e-6)

@njit(**J)
def box(x, y, z, a, b, c, r):
    qx = abs(x) - a + r; qy = abs(y) - b + r; qz = abs(z) - c + r
    o = math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2)
    return o + min(max(qx, max(qy, qz)), 0.0) - r

@njit(**J)
def flute(u, z, v, k, amp):
    # 蜡一样的白石：一道道竖着淌下来的浅沟
    a = math.atan2(z, u)
    return amp * (fbm(math.cos(a) * k, v * 0.006 + 3.0, math.sin(a) * k, 3) - 0.5) * 2.0

# 针头：扁，中间一道长眼。u 横，v 沿针往上，z 厚；眼从 e0 到 e1
@njit(**J)
def head(u, v, z, w, t, e0, e1, sw, top, rnd):
    ww = w
    if v > top - rnd:
        q = cl((v - (top - rnd)) / rnd, 0.0, 1.0)
        ww = w * math.sqrt(max(1.0 - q * q, 0.0004))
    tt = t * (0.35 + 0.65 * ww / w)
    d = (math.sqrt((u / ww) ** 2 + (z / tt) ** 2) - 1.0) * min(ww, tt)
    d = max(d, v - top)
    m = cl(v, e0 + sw, e1 - sw)
    s = math.sqrt(u * u + (v - m) ** 2) - sw
    # 眼底下还有一道浅槽，真针都有
    g = math.sqrt(u * u + (v - cl(v, e0 - 95.0, e0)) ** 2) - sw * 0.62
    gz = t * 0.62 - abs(z)
    d = smax(d, -max(g, gz), 3.0)
    return smax(d, -s, 2.0)

# ---------- 1 断了又缝上的针 ----------
A1 = math.radians(2.2); A2 = math.radians(12.5)
C1 = math.cos(A1); S1 = math.sin(A1); C2 = math.cos(A2); S2 = math.sin(A2)
O2X = 33.0; O2Y = 378.0; L1 = 326.0; L2 = 218.0

@njit(**J)
def t1(x, y, z):
    u = x * C1 - y * S1; v = x * S1 + y * C1
    r = 21.5 - 1.8 * cl(v / L1, 0.0, 1.0)
    d = math.sqrt(u * u + z * z) - r
    if d < 12.0:
        d += flute(u, z, v, 2.2, 1.0)
    # 断口：一大块斜茬，边上还有碎茬
    n1 = vn(u * 0.085 + 3.2, z * 0.085, 1.5) - 0.5
    n2 = abs(vn(u * 0.21, z * 0.21, 7.5) - 0.5)
    jag = 26.0 * n1 + 20.0 * n2
    lo = smax(d, (v - L1 + 0.75 * u + jag) * 0.62, 0.8)
    px = x - O2X; py = y - O2Y
    a = px * C2 - py * S2; b = px * S2 + py * C2
    k = ss(66.0, 128.0, b)
    r2 = 19.7 - 2.0 * cl(b / 90.0, 0.0, 1.0)
    sh = math.sqrt(a * a + z * z) - r2
    hd = head(a, b, z, mix(r2, 25.5, k), mix(r2, 10.5, k), 110.0, 206.0, 10.6, L2, 27.0)
    q = ss(60.0, 70.0, b)
    up = mix(sh, hd, q)
    if up < 12.0:
        up += flute(a, z, b + 90.0, 2.2, 1.0)
    n3 = vn(a * 0.085 + 3.2, z * 0.085, 4.5) - 0.5
    n4 = abs(vn(a * 0.21, z * 0.21, 2.5) - 0.5)
    up = smax(up, (-b + 2.0 - 0.75 * a - 24.0 * n3 + 20.0 * n4) * 0.62, 0.8)
    return min(lo, up)

# ---------- 2 悬着的针 ----------
Y2 = 20.0
@njit(**J)
def t2(x, y, z):
    v = y - Y2
    t = cl(v / 360.0, 0.0, 1.0)
    r = 19.8 * math.sin(t * math.pi * 0.5) ** 0.95 + 0.12
    k = ss(368.0, 436.0, v)
    d = math.sqrt(x * x + z * z) - r
    if v > 330.0:
        hd = head(x, v, z, mix(r, 25.5, k), mix(r, 10.5, k), 424.0, 530.0, 10.8, 553.0, 27.0)
        d = mix(d, hd, ss(335.0, 362.0, v))
    if v < 0.0:
        d = math.sqrt(x * x + z * z + v * v)
    if d < 12.0:
        d += flute(x, z, v, 2.2, 1.1) * cl(r / 20.0, 0.0, 1.0)
    return d * 0.8

# ---------- 3 弯下来的针：直的一截，三段越弯越紧的弧 ----------
@njit(**J)
def bend(x, y):
    # 答：离轴线横着多远 u，沿针走了多长 v
    bd = 1e9; bu = 0.0; bv = 0.0
    px = 0.0; py = -20.0; h = math.radians(-13.0); s0 = 0.0
    ln = 90.0
    ux = math.sin(h); uy = math.cos(h)
    w = (x - px) * ux + (y - py) * uy
    w = cl(w, 0.0, ln)
    dx = x - px - ux * w; dy = y - py - uy * w
    d = math.sqrt(dx * dx + dy * dy)
    u = dx * uy - dy * ux
    bd = d; bu = u; bv = w
    px += ux * ln; py += uy * ln; s0 = ln
    for i in range(3):
        R = (700.0, 262.0, 100.0)[i]; tn = (26.0, 40.0, 84.0)[i] * math.pi / 180.0
        cx = px + math.cos(h) * R; cy = py - math.sin(h) * R      # 往右拐，圆心在右手
        qx = x - cx; qy = y - cy
        a = math.atan2(qy, -qx) - h                                # 从起点顺着走了多少弧
        if a < -math.pi: a += 2 * math.pi
        if a > math.pi: a -= 2 * math.pi
        a = cl(a, 0.0, tn)
        ex = cx - R * math.cos(h + a); ey = cy + R * math.sin(h + a)
        dx = x - ex; dy = y - ey
        d = math.sqrt(dx * dx + dy * dy)
        if d < bd:
            bd = d; bv = s0 + R * a
            bu = math.sqrt(qx * qx + qy * qy) - R
            if a <= 0.0 or a >= tn:
                bu = dx * math.cos(h + a) - dy * math.sin(h + a)
        px = cx - R * math.cos(h + tn); py = cy + R * math.sin(h + tn)
        h += tn; s0 += R * tn
    return bu, bv, bd, s0

@njit(**J)
def t3(x, y, z):
    u, v, bd, tot = bend(x, y)
    if bd > 60.0:
        return math.sqrt((bd - 26.0) ** 2 + z * z) - 4.0 if False else math.sqrt(bd * bd + z * z) - 27.0
    t = cl(v / 420.0, 0.0, 1.0)
    r = 7.5 + 10.0 * math.sin(t * math.pi * 0.5)
    k = ss(tot - 185.0, tot - 118.0, v)
    lat = u if (0.0 < v < tot) else bd
    d = math.sqrt(lat * lat + z * z) - r
    if v > tot - 195.0:
        e = v
        if v >= tot - 0.01:                     # 过了针尾：顺着最后那个方向接着量
            e = tot + math.sqrt(max(bd * bd - u * u, 0.0))
            if e > tot + 6.0:
                return math.sqrt(bd * bd + z * z) * 0.6
        d = head(u, e, z, mix(r, 24.0, k), mix(r, 10.0, k), tot - 118.0, tot - 24.0, 10.2, tot, 26.0)
    if d < 12.0:
        d += flute(u, z, v, 2.2, 1.0)
    return d * 0.9

# ---------- 4 没散的烟 ----------
@njit(**J)
def smoke_c(y):
    a = ss(90.0, 540.0, y)
    cx = 5.0 * math.sin(y * 0.013) + 30.0 * a * a * math.sin(y * 0.0175 + 0.9)
    cz = 15.0 * a * math.cos(y * 0.017 + 0.4)
    return cx, cz

@njit(**J)
def seg2(x, z, ax, az, bx, bz, ra, rb, rm):
    ux = bx - ax; uz = bz - az
    q = ux * ux + uz * uz + 1e-6
    t = cl(((x - ax) * ux + (z - az) * uz) / q, 0.0, 1.0)
    dx = x - ax - ux * t; dz = z - az - uz * t
    e = 2.0 * t - 1.0
    r = rm + (mix(ra, rb, t) - rm) * e * e * e * e
    return math.sqrt(dx * dx + dz * dz) - r

@njit(**J)
def t4(x, y, z):
    yy = cl(y, 40.0, 575.0)
    cx, cz = smoke_c(yy)
    g = ss(210.0, 500.0, yy)
    core = 1.9 + 6.6 * ss(44.0, 260.0, yy) - 5.4 * ss(300.0, 430.0, yy)
    px = x - cx; pz = z - cz
    d = math.sqrt(px * px + pz * pz) - core
    A = 1.0 + 44.0 * g ** 1.25
    w = yy * 0.0125 + 1.6 * math.sin(yy * 0.0105)
    best = d
    for i in range(3):
        f = i * 2.0944 + 0.5
        top = (560.0, 505.0, 535.0)[i]
        k = 1.0 - ss(top - 95.0, top, yy)
        if k <= 0.02:
            continue
        ax = A * k * math.cos(w + f); az = 0.62 * A * k * math.sin(w + f)
        # 每一片从轴心甩出去，边上卷一道厚的
        mx = ax * 0.55 + 7.0 * g * math.cos(w + f + 1.5); mz = az * 0.55 + 6.0 * g * math.sin(w + f + 1.5)
        s1 = seg2(px, pz, 0.0, 0.0, mx, mz, core, 1.6, 1.4)
        s2 = seg2(px, pz, mx, mz, ax, az, 1.6, 3.4 * k + 0.7, 1.3)
        best = smin(best, smin(s1, s2, 3.0), 4.0)
    out = 0.0
    if y > 575.0: out = y - 575.0
    if y < 40.0: out = 40.0 - y
    d = best * 0.52
    if out > 0.0:
        d = math.sqrt(max(d, 0.0) ** 2 + out * out)
    return d

# ---------- 5 留着的门 ----------
DOOR = math.radians(46.0)
@njit(**J)
def leaf(x, y, z, w, H, t):
    # 一扇门：四边一圈框，中间四块凹进去的板。x 从 0（门轴）到 w
    d = box(x - w / 2, y - H / 2, z, w / 2, H / 2, t, 0.6)
    if d < 6.0:
        for i in range(4):
            c = H * (i + 0.5) / 4.0
            d = smax(d, -box(x - w / 2, y - c, abs(z) - t, w / 2 - 5.4, H / 8.0 - 7.5, 1.9, 0.5), 0.8)
        d += 0.7 * (fbm(x * 0.12, y * 0.010, z * 0.12, 3) - 0.5)
    return d

@njit(**J)
def ring(x, y, z, R, r):
    q = math.sqrt(x * x + (y + R) ** 2) - R
    return math.sqrt(q * q + z * z) - r

@njit(**J)
def t5(x, y, z):
    H = 556.0; w = 34.6
    a = leaf(x + 35.4, y - 1.7, z, w, H, 3.6)
    px = 35.4 - x
    qx = px * math.cos(DOOR) - z * math.sin(DOOR); qz = px * math.sin(DOOR) + z * math.cos(DOOR)
    b = leaf(qx, y - 1.7, qz, w, H, 3.6)
    post = min(box(x + 39.2, y - 290.0, z, 5.0, 292.0, 7.0, 0.8), box(x - 38.4, y - 290.0, z, 5.8, 292.0, 7.0, 0.8))
    lin = box(x, y - 572.0, z, 44.2, 10.0, 7.6, 0.8)
    sill = box(x, y + 1.0, z, 44.2, 2.2, 9.0, 0.3)
    d = min(min(a, b), min(post, min(lin, sill)))
    d = min(d, ring(x + 18.1, y - 286.0, z - 5.2, 9.0, 1.5))
    d = min(d, ring(qx - 17.3, y - 286.0, abs(qz) - 5.2, 9.0, 1.5))
    return d * 0.85

# ---------- 6 等人的人 ----------
@njit(**J)
def t6(x, y, z):
    # 袍子：一根细长的身子，背微微弓着。正侧面看，脸朝右
    v = cl(y, 0.0, 492.0)
    cx = -3.0 - 10.0 * math.sin(v / 492.0 * math.pi * 0.92) + 9.0 * ss(400.0, 492.0, v)
    w = mix(25.0, 16.5, ss(0.0, 230.0, v)) + 2.6 * ss(330.0, 440.0, v) - 7.5 * ss(452.0, 492.0, v)
    t = mix(23.0, 16.0, ss(0.0, 230.0, v)) + 9.0 * ss(380.0, 452.0, v) - 12.0 * ss(452.0, 492.0, v)
    px = x - cx; a = math.atan2(z, px)
    fold = (math.sin(a * 9.0 + 1.3 * math.sin(v * 0.011)) * 0.55 + math.sin(a * 17.0 + v * 0.006) * 0.25) * (0.6 + 2.2 * (1.0 - ss(40.0, 430.0, v)) + 1.7 * (1.0 - ss(0.0, 170.0, v)))
    body = (math.sqrt((px / w) ** 2 + (z / t) ** 2) - 1.0) * min(w, t) + fold
    if y > 492.0: body = math.sqrt(max(body, 0.0) ** 2 + (y - 492.0) ** 2)
    hem = 6.4 + 0.9 * math.sin(a * 5.0 + 0.7) + 0.5 * math.sin(a * 13.0)
    if y < hem + 1.0: body = smax(body, (hem - y) * 0.6, 1.2)
    # 头巾从头顶披到肩上，头往前低，脸冲着手里那点火
    sk = ell((x - 13.0) * 0.906 - (y - 533.0) * 0.423 * -1.0, (x - 13.0) * -0.423 + (y - 533.0) * 0.906, z, 17.0, 21.5, 14.5)
    back = cap(x, y, z, 5.0, 540.0, 0.0, -9.0, 486.0, 0.0, 15.0, 15.5)
    brow = cap(x, y, z, 8.0, 549.0, 0.0, 29.0, 537.0, 0.0, 9.5, 4.6)
    veil = cap(x, y, z, 27.0, 537.0, 0.0, 17.0, 492.0, 0.0, 4.6, 6.5)
    hd = smin(smin(sk, back, 14.0), brow, 8.0)
    neck = cap(x, y, z, 1.0, 478.0, 0.0, 9.0, 520.0, 0.0, 14.0, 13.0)
    # 脸是空的：头巾里头掏一个洞，从侧前方看得进去
    ux = (x - 29.0) * 0.94 + (y - 522.0) * 0.34; uy = -(x - 29.0) * 0.34 + (y - 522.0) * 0.94
    hole = ell(ux, uy, z, 14.5, 14.0, 9.5)
    hd = smax(hd, -hole, 2.0)
    d = smin(body, neck, 14.0)
    d = smin(d, hd, 7.0)
    f1 = (math.sin((x * 0.5 - y * 0.24) * 0.75) * 0.35) * ss(470.0, 500.0, y) * (1.0 - ss(535.0, 556.0, y))
    d += f1
    for sg in (-1.0, 1.0):
        zz = z * sg
        up = cap(x, y, zz, 0.0, 456.0, 15.0, 13.0, 421.0, 17.0, 10.0, 8.6)
        fo = cap(x, y, zz, 13.0, 421.0, 17.0, 46.0, 484.0, 7.0, 8.6, 4.6)
        arm = smin(up, fo, 8.0)
        q = cl((y - 236.0) / (478.0 - 236.0), 0.0, 1.0)
        x0 = mix(27.0, 13.0, q ** 0.6); x1 = mix(28.6, 45.0, q ** 1.7)
        cxx = 0.5 * (x0 + x1); hw = 0.5 * (x1 - x0) + 1.0
        wav = 1.8 * math.sin(x * 0.50 + y * 0.018) * (1.0 - q * 0.5)
        zc = mix(18.0, 8.0, q) + wav
        sl = box(x - cxx, 0.0, zz - zc, hw, 1.0, 1.8, 0.9)
        dy = max(236.0 - y, y - (421.0 + (cl(x, 13.0, 46.0) - 13.0) * 1.90))
        sl = max(sl, dy) if dy < 0.0 else math.sqrt(max(sl, 0.0) ** 2 + dy * dy)
        d = smin(d, smin(arm, sl, 4.0), 4.0)
        # 两只手一前一后拢着，指头朝上弯，火在当中
        for f in range(4):
            ff = f * 1.0
            bx = 51.0 + 2.3 * ff; by = 491.0 + 1.4 * ff
            h1 = cap(x, y, zz, 45.5, 484.0, 7.0, bx, by, 8.4, 3.6, 2.2)
            h2 = cap(x, y, zz, bx, by, 8.4, bx + 5.2, by + 7.5 - ff * 0.9, 6.8, 2.1, 1.7)
            h3 = cap(x, y, zz, bx + 5.2, by + 7.5 - ff * 0.9, 6.8, bx + 6.2, by + 15.5 - ff * 1.8, 3.4, 1.7, 1.0)
            d = smin(d, min(h1, min(h2, h3)), 1.4)
        th = cap(x, y, zz, 46.0, 485.0, 6.0, 49.0, 499.0, 4.2, 2.6, 1.3)
        d = smin(d, th, 1.6)
    ft = cap(x, y, z, 2.0, 7.0, 8.0, 27.0, 5.0, 9.0, 7.5, 5.0)
    for f in range(5):
        fz = 3.4 + f * 3.0
        ft = smin(ft, cap(x, y, z, 27.0, 4.4, fz, 38.0 - f * f * 0.55 - (1.5 if f == 0 else 0.0), 2.9, fz + 0.4, 2.6, (2.9, 2.2, 2.1, 1.9, 1.7)[f]), 2.0)
    d = smin(d, ft, 4.0)
    return d * mix(0.40, 0.72, ss(60.0, 190.0, y))

@njit(**J)
def sd(n, x, y, z):
    if n == 1: return t1(x, y, z)
    if n == 2: return t2(x, y, z)
    if n == 3: return t3(x, y, z)
    if n == 4: return t4(x, y, z)
    if n == 5: return t5(x, y, z)
    return t6(x, y, z)

# ---------- 拍 ----------
# 镜头不仰不转：眼睛在 (ex, ey, ez)，塔脚那个平面上看得见 [x0,x1]×[y0,y1]
@njit(parallel=True, fastmath=True, cache=True)
def shoot(n, W, H, ex, ey, ez, x0, x1, y0, y1, zn, zf, reach, floor):
    dep = np.full((H, W), 1e9, np.float32)
    nor = np.zeros((H, W, 3), np.float32)
    ao = np.ones((H, W), np.float32)
    pos = np.zeros((H, W, 3), np.float32)
    px = (y1 - y0) / H
    for j in prange(H):
        Y = y1 - (j + 0.5) / H * (y1 - y0)
        for i in range(W):
            X = x0 + (i + 0.5) / W * (x1 - x0)
            dx = X - ex; dy = Y - ey; dz = -ez
            l = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= l; dy /= l; dz /= l
            t = (zn - ez) / dz
            tm = (zf - ez) / dz
            hit = False
            eps0 = px * 0.35 / l
            for _ in range(260):
                x = ex + dx * t; y = ey + dy * t; z = ez + dz * t
                d = sd(n, x, y, z)
                if d < eps0 * t:
                    hit = True; break
                t += d * 0.92
                if t > tm: break
            if not hit: continue
            if y < floor: continue
            e = max(px * 0.8, 0.05)
            a = sd(n, x + e, y - e, z - e); b = sd(n, x - e, y - e, z + e)
            c = sd(n, x - e, y + e, z - e); f = sd(n, x + e, y + e, z + e)
            nx = a - b - c + f; ny = -a - b + c + f; nz = -a + b - c + f
            q = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
            nx /= q; ny /= q; nz /= q
            dep[j, i] = t; nor[j, i, 0] = nx; nor[j, i, 1] = ny; nor[j, i, 2] = nz
            pos[j, i, 0] = x; pos[j, i, 1] = y; pos[j, i, 2] = z
            o = 0.0; w = 1.0
            for k in range(1, 6):
                r = reach * k / 5.0
                g = sd(n, x + nx * r, y + ny * r, z + nz * r)
                o += w * max(r - g, 0.0) / r; w *= 0.8
            ao[j, i] = max(0.0, 1.0 - o * 0.42)
    return dep, nor, ao, pos

# 线：一串珠子似的球连起来，跟塔比前后
@njit(fastmath=True, cache=True)
def beads(P, R, dep, nor, ao, pos, mat, m, W, H, ex, ey, ez, x0, x1, y0, y1):
    n = P.shape[0]
    sx = W / (x1 - x0); sy = H / (y1 - y0)
    for q in range(n):
        X = P[q, 0]; Y = P[q, 1]; Z = P[q, 2]; r = R[q]
        k = ez / (ez - Z)                        # 投到 z=0 那个平面
        u = ex + (X - ex) * k; v = ey + (Y - ey) * k; rr = r * k
        cx = (u - x0) * sx; cy = (y1 - v) * sy; rp = max(rr * sx, 0.72)
        t0 = math.sqrt((X - ex) ** 2 + (Y - ey) ** 2 + (Z - ez) ** 2)
        for j in range(max(0, int(cy - rp - 1)), min(H, int(cy + rp + 2))):
            for i in range(max(0, int(cx - rp - 1)), min(W, int(cx + rp + 2))):
                a = (i + 0.5 - cx) / rp; b = (j + 0.5 - cy) / rp
                s = a * a + b * b
                if s > 1.0: continue
                h = math.sqrt(1.0 - s)
                t = t0 - h * r
                if t < dep[j, i]:
                    dep[j, i] = t; mat[j, i] = m; ao[j, i] = 1.0
                    nor[j, i, 0] = a; nor[j, i, 1] = -b; nor[j, i, 2] = h
                    pos[j, i, 0] = X + a * r; pos[j, i, 1] = Y - b * r; pos[j, i, 2] = Z + h * r

def curve(pts, r, step=0.6, sag=0.0, r1=None):
    """过这几个点的顺滑线。sag：两点之间往下垂多少米。"""
    p = np.asarray(pts, float)
    if len(p) == 2:
        n = int(np.linalg.norm(p[1] - p[0]) / step) + 2
        t = np.linspace(0, 1, n)[:, None]
        q = p[0] * (1 - t) + p[1] * t
        q[:, 1] -= sag * 4 * t[:, 0] * (1 - t[:, 0])
    else:
        e = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        o = []
        for i in range(1, len(e) - 2):
            a, b, c, d = e[i - 1], e[i], e[i + 1], e[i + 2]
            n = int(np.linalg.norm(c - b) / step) + 2
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            o.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
        q = np.vstack(o + [p[-1:]])
    r1 = r if r1 is None else r1
    return q, np.linspace(r, r1, len(q))
