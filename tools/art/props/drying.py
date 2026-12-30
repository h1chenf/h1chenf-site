#!/usr/bin/env python3
"""晒坪上搭着的三块旧布：摆绳子、摆布、起风，一步一步算（sway.cpp），记下来。
drying.py sim            算两根绳子上的三块布，存 /tmp/taper-props/dry/*.npz
drying.py black 出.png   涂黑：停着的一格和鼓起来的一格"""
import ctypes as C, os, subprocess, sys, threading, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = '/tmp/taper-props/dry'; os.makedirs(OUT, exist_ok=True)
Y = np.array([0, 1, 0.0])
FPS, LOOP, PRE, SETTLE = 15, 14.0, 2.0, 5.0                # 一秒记几格、一圈多少秒、接头用的那两秒、先让它自己垂好
DT = 1 / 1200
# 三根木桩：绳子拴在哪儿。原点是左边歪着那根的脚，往里（z 小）是远处
TIE = {'A': np.array([0.640, 3.320, 0.015]), 'M': np.array([4.585, 3.600, -1.150]), 'M2': np.array([4.665, 3.560, -1.130]), 'B': np.array([8.990, 2.130, -0.250])}
POST = [([0.0, 0, 0.0], 0.075, [0.70, 3.62, 0.02], 0.050), ([4.42, 0, -1.15], 0.060, [4.66, 3.95, -1.15], 0.036), ([9.06, 0, -0.25], 0.085, [8.98, 2.30, -0.25], 0.070)]
WIND = np.array([-0.80, 0.0, 0.60]); WIND /= np.linalg.norm(WIND)          # 跟雨一个方向：从右往左，往人这边来一点


def lib():
    so = '/tmp/taper-props/sway.so'; src = os.path.join(HERE, 'sway.cpp')
    if not os.path.exists(so) or os.path.getmtime(so) < max(os.path.getmtime(src), os.path.getmtime(os.path.join(HERE, 'core.hpp'))):
        subprocess.run(['g++', '-O3', '-march=native', '-fno-math-errno', '-fno-trapping-math', '-fassociative-math', '-fno-signed-zeros', '-freciprocal-math', '-fopenmp', '-shared', '-fPIC', '-std=c++17', '-o', so, src], check=True)
    return C.CDLL(so)


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Line:
    """一根绳子和它上头的东西"""
    def __init__(s, a, b, slack, seg=0.055, seed=1):
        s.a, s.b = TIE[a], TIE[b]; s.L = np.linalg.norm(s.b - s.a) * slack; n = int(round(s.L / seg)) + 1; s.seg = s.L / (n - 1); s.n = n; s.rng = np.random.default_rng(seed)
        t = np.linspace(0, 1, n); sag = np.linalg.norm(s.b - s.a) * np.sqrt(0.375 * (slack - 1)); p = s.a + (s.b - s.a) * t[:, None]; p[:, 1] -= sag * 4 * t * (1 - t)
        s.x = [p]; s.w = [np.r_[0, np.full(n - 2, 1 / (0.24 * s.seg)), 0]]; s.sheets = []; s.sp = []; s.ti = []; s.tf = []; s.di = []; s.dl = []; s.count = n; s.meta = [dict(kind='rope', o=0, n=n)]; s.ropes = [(0, n, s.seg)]
        d = s.b - s.a; h = np.array([d[0], 0, d[2]]); s.u = h / np.linalg.norm(h); s.h = np.cross(s.u, Y)            # 顺着绳子的平方向；横着的（往人这边是正）
        if s.h[2] < 0: s.h = -s.h

    def at(s, S):                                           # 绳子上走了 S 米的地方
        p = s.x[0]; k = np.clip(S / s.seg, 0, s.n - 1.001); i = k.astype(int); f = (k - i)[:, None]; return p[i] * (1 - f) + p[i + 1] * f, i, f[:, 0]

    def cloth(s, name, wide, tall, front, skew, S0, S1, grid=0.022, mass=0.52, wet=0.42, bend=4.5e-4, shear=0.020, cn=1.25, bunch=None, pegs=(), held=None, flop=0.0):
        """一块布搭在绳上。wide、tall 多宽多长；front 左边那条边从下沿往上多少搭着绳子；skew 搭歪了多少度（正的 = 越往右前头越短）；S0..S1 搭着的那一道占绳子哪一截，比布短的就挤出褶来。
        bunch(t) 哪儿挤得紧；pegs 夹子夹在哪儿 [(t, 半宽)]；held 只有哪几截挂得住（None = 整道都挂着）；flop 左边没挂住的那一截，后头那片在多宽里翻到前头来。t = 顺着搭的那道从左边量起"""
        nx, ny = int(round(wide / grid)) + 1, int(round(tall / grid)) + 1; o = s.count; u, v = np.arange(nx) * grid, np.arange(ny) * grid; c, q = np.cos(np.radians(skew)), np.sin(np.radians(skew))
        U, V = np.meshgrid(u, v); T, D = U * c - (V - front) * q, (V - front) * c + U * q                            # 布上每一点：顺着那道走了多远、离那道多远（负的在前头）
        t0, t1 = 0.0, min(wide / c, front / q if q > 1e-6 else 9e9); h = grid / 2; tt = np.arange(T.min() - h, T.max() + 2 * h, h); mid = (tt > t0) & (tt < t1)
        g = 1.0 / (1.0 + (np.array([bunch(a) for a in tt]) if bunch else 0 * tt)); g = g / g[mid].mean() * min((S1 - S0) / (t1 - t0), 0.998); g = np.minimum(g, 0.999); S = np.cumsum(g) * h; S += S0 - np.interp(t0, tt, S)
        zz, sign, run, flip, Z = 0.0, 1.0, 0.0, 0.05, np.zeros(len(tt)); st = np.sqrt(np.maximum(1 - g ** 2, 0)) * h                                                        # 挤出来的褶：来回折，长短不一
        for i in range(1, len(tt)):
            zz += sign * st[i]; run += h; Z[i] = zz
            if run > flip or abs(zz) > 0.030: sign = -np.sign(zz) if abs(zz) > 0.030 else -sign; run = 0; flip = s.rng.uniform(0.05, 0.14)
        k = np.hanning(9); k /= k.sum(); Z = np.convolve(np.pad(Z, 4, 'edge'), k, 'valid'); Z -= np.convolve(np.pad(Z, 40, 'edge'), np.ones(81) / 81, 'valid')
        p, _, _ = s.at(np.interp(T.ravel(), tt, S)); down = np.abs(D.ravel()); zo = np.where(D.ravel() < 0, 0.012, -0.013) * np.minimum(down / 0.02, 1); x = p + Y * (0.013 - down)[:, None] + s.h * (zo + np.interp(T.ravel(), tt, Z) * (0.8 + 0.6 * np.minimum(down, 1)))[:, None]
        if flop:                                             # 夹子掉了的那一角：从后头翻过绳子，倒在前头，再由它自己往下坠
            k = np.clip((held[0][0] - T.ravel()) / flop, 0, 1); k = k * k * (3 - 2 * k); f = (D.ravel() > 0) & (k > 0); a = np.pi * (1 - k); y = p + Y * (0.013 + down * (np.sin(a) - np.abs(np.cos(a))))[:, None] + s.h * (0.07 * np.cos(a) + 0.25 * down * np.sin(a))[:, None]; x[f] = y[f]
        sig = mass + wet * smooth(0.75, 0.10, V) + 0.04 * np.sin(U * 5.1 + V * 2.0); m = sig * grid ** 2; m[:, [0, -1]] *= 0.75; m[[0, -1]] *= 0.75      # 底下吃着水，沉
        idx = lambda i, j: o + j * nx + i; tied = []
        for i in range(nx):                                    # 那一道跟每一竖列交在哪儿，就在哪儿搭住
            r = (front - u[i] * q / c) / grid; tr = u[i] / c
            if r < 0 or r > ny - 1 or (held is not None and not any(a <= tr <= b for a, b in held)): continue
            j = min(int(r), ny - 2); _, ri, rf = s.at(np.array([np.interp(tr, tt, S)])); s.ti.append([idx(i, j), idx(i, j + 1), ri[0], ri[0] + 1]); s.tf.append([r - j, rf[0], 0.013, 0.022]); tied.append((tr, i, j))
        for a, w in pegs:                                    # 夹子：底下两层捏在一起
            for tr, i, j in tied:
                if abs(tr - a) <= w:
                    for e in (1, 2):
                        if j - e >= 0 and j + e < ny: s.di.append([idx(i, j - e), idx(i, j + e)]); s.dl.append(0.012 + 0.003 * e)
        s.sheets.append([o, nx, ny]); s.sp.append([grid, shear, grid ** 2 / (4 * bend), cn]); s.x.append(x); s.w.append(1 / m.reshape(-1)); s.count += nx * ny
        s.meta.append(dict(kind='cloth', name=name, o=o, nx=nx, ny=ny, grid=grid, front=front, skew=skew, pegs=[float(np.interp(a, tt, S)) for a, _ in pegs], along=[(u[i], float(np.interp(tr, tt, S))) for tr, i, _ in tied])); return s

    def guy(s, at, name, u, v, long, seg=0.036, mass=0.06):
        """布边上一根短绳，另一头拴在桩上 at。松了耷拉着，紧了拽住布"""
        m = next(k for k in s.meta if k.get('name') == name); n = max(3, int(round(long / seg)) + 1); i, j = int(round(u / m['grid'])), int(round(v / m['grid'])); e = m['o'] + j * m['nx'] + i; end = np.concatenate(s.x)[e]; at = np.asarray(at, float)
        s.x.append(at + (end - at) * np.linspace(0, 1, n)[:, None]); s.w.append(np.r_[0, np.full(n - 1, 1 / (mass * long / (n - 1)))]); s.meta.append(dict(kind='rope', o=s.count, n=n, thin=0.0062)); s.ropes.append((s.count, n, long / (n - 1))); last = s.count + n - 1; s.count += n
        for q, L in ((e, 0.004), (e + 1, 0.018), (e + m['nx'], 0.018), (e - m['nx'], 0.018)): s.di.append([last, q]); s.dl.append(L)
        return s

    def run(s, gust, thick=0.0135, drag=0.12, x0=9.0):
        X = np.concatenate(s.x).astype(np.float32); W = np.concatenate(s.w).astype(np.float32); every = int(round(1 / DT / FPS)); steps = int(round((SETTLE + PRE + LOOP) / DT)); rec = steps // every
        F = np.zeros((rec, len(X), 3), np.float32); ro = np.array([r[:2] for r in s.ropes], np.int32); cap = np.array([[*a, ra, *b, rb] for a, ra, b, rb in POST], np.float32); gdt = 0.05; gu = np.array([gust(k * gdt - SETTLE - PRE) for k in range(int((SETTLE + PRE + LOOP + 4) / gdt))], np.float32)
        f = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(C.c_void_p); i = lambda a: np.ascontiguousarray(a, np.int32).ctypes.data_as(C.c_void_p); keep = [np.array(s.sheets, np.int32), np.array(s.sp, np.float32), np.array([r[2] for r in s.ropes], np.float32), np.array(s.ti, np.int32), np.array(s.tf, np.float32), np.array(s.di or [[0, 0]], np.int32), np.array(s.dl or [1], np.float32), np.array([*WIND, -5.0, x0, 0.34], np.float32)]
        t = time.time(); n = lib().sway(len(X), f(X), f(W), len(s.sheets), i(keep[0]), f(keep[1]), len(s.ropes), i(ro), f(keep[2]), len(s.ti), i(keep[3]), f(keep[4]), len(s.di), i(keep[5]), f(keep[6]), len(cap), f(cap), f(gu), len(gu), C.c_float(gdt), f(keep[7]), C.c_float(thick), C.c_float(DT), C.c_float(drag), steps, every, F.ctypes.data_as(C.c_void_p))
        s.F = F[:n]; print(' %5.1f 秒　%d 个点　%d 格' % (time.time() - t, len(X), n), flush=True); return s

    def cloths(s): return [m for m in s.meta if m['kind'] == 'cloth']

    def loop(s):                                            # 一圈：最后两秒慢慢换成起风前的那两秒，头尾就接上了
        n = int(LOOP * FPS); k0 = int((SETTLE + PRE) * FPS); b = int(PRE * FPS); X = s.F[k0:k0 + n].copy(); w = smooth(0, 1, (np.arange(b) + 1) / b)[:, None, None]; X[n - b:] = X[n - b:] * (1 - w) + s.F[k0 - b:k0] * w; return X


def gust(t):                                                  # t 从一圈的开头数：先停着，来一阵大的，喘一口，再来一小阵，慢慢停下
    a = 0.75 + 0.25 * np.sin(t * 1.9) + 0.15 * np.sin(t * 4.3 + 1)
    return a + 3.9 * smooth(1.0, 3.0, t) * smooth(5.6, 4.0, t) * (1 + 0.14 * np.sin(t * 4.4)) + 2.2 * smooth(5.8, 6.8, t) * smooth(9.4, 7.2, t)


def lines():
    # 最大那块：左上角的夹子掉了，角从绳上滑下来折在前头；布边上早先系着一截短绳，还拽在左边桩子的旧绳圈上，所以上沿缺一道斜的，绳、桩、布当中空出一块三角的天
    big = Line('A', 'M', 1.030, seed=3).cloth('a', 4.30, 2.36, 2.02, 1.0, 0.02, 3.70, bunch=lambda t: 0.02 + 0.55 * np.exp(-((t - 1.04) / 0.22) ** 2) + 0.30 * np.exp(-((t - 2.06) / 0.18) ** 2) + 0.40 * np.exp(-((t - 3.10) / 0.20) ** 2), pegs=[(0.95, 0.03), (3.08, 0.03), (4.18, 0.03)], held=[(0.92, 9)], flop=0.60).guy((0.544, 2.60, 0.046), 'a', 0.0, 1.40, 0.16)
    two = Line('M2', 'B', 1.022, seed=8)
    two.cloth('b', 2.26, 1.72, 1.40, 9.0, 0.40, 2.32, bunch=lambda t: 0.03 + 0.40 * np.exp(-((t - 1.62) / 0.24) ** 2) + 0.25 * np.exp(-((t - 0.60) / 0.16) ** 2), pegs=[(0.16, 0.03), (2.04, 0.03)])
    two.cloth('c', 1.72, 1.62, 0.92, -6.5, 2.98, 4.44, bunch=lambda t: 0.04 + 0.45 * np.exp(-((t - 0.50) / 0.20) ** 2), pegs=[(0.10, 0.03), (1.62, 0.03)])
    return {'big': big, 'two': two}


# ---- 布上缺了哪儿：扯掉的角、磨穿的洞、毛了的边。0 没有布，1 有布。贴图的镂空也用它 ----
def noise(x, y, seed, oct=4, gain=0.55):                      # 二维的碎噪声，大约 -1..1
    r = np.random.default_rng(seed); G, off, tot = [], [], sum(gain ** o for o in range(oct))
    for o in range(oct): G.append(r.uniform(-1, 1, (64, 64))); off += [r.uniform(0, 64), r.uniform(0, 64)]
    x, y = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32)); x, y, G, off = [np.ascontiguousarray(k, np.float32) for k in (x, y, np.array(G), np.array(off))]; out = np.empty(x.shape, np.float32); f = lambda a: a.ctypes.data_as(C.c_void_p)
    lib().noise2(C.c_long(x.size), f(x), f(y), oct, f(G), f(off), C.c_float(gain), C.c_float(1.6 / tot), f(out)); return out


SIZE = {'a': (4.30, 2.36), 'b': (2.26, 1.72), 'c': (1.72, 1.62)}


def whole(name, u, v):                                      # 离布边多远（米，正的在布里）
    W, H = SIZE[name]; n1, n2 = noise(u * 6, v * 6, 11), noise(u * 28, v * 28, 12, 3); rag = 0.012 * n1 + 0.008 * n2
    hem = v - 0.012 - np.abs(0.020 * noise(u * 5, 0 * v, 13) + 0.016 * noise(u * 30, 0 * v, 14)) - 0.0035 * noise(u * 150, 0 * v, 21, 2); side = np.minimum(u, W - u) - 0.004 - 0.4 * np.abs(rag)
    for at, wide, deep, strips in {'a': [(1.36, 0.34, 0.135, ((1.22, 0.0085, 0.015), (1.52, 0.0050, 0.060))), (3.05, 0.19, 0.070, ((3.10, 0.0055, 0.008),))], 'b': [(1.50, 0.22, 0.095, ((1.43, 0.0070, 0.010),))], 'c': [(0.63, 0.18, 0.075, ((0.69, 0.0060, 0.008),))]}[name]:
        q = np.clip(np.abs(u - at) / wide, 0, 1); h = v - 0.012 - deep * (1 - q ** 3) * (0.80 + 0.45 * noise(u * 9, 0 * v, 22, 3)) - 0.010 * noise(u * 55, 0 * v, 23, 3); tail = np.full(np.shape(h), -9.0, np.float32)          # 下沿撕掉一截；当中留着一两条没断干净的布条
        for x, half, low in strips: bend = x + 0.010 * noise(v * 11, 0 * v + x, 24, 2) + 0.10 * (deep - v) * np.sign(at - x); tail = np.maximum(tail, np.minimum(half * (0.75 + 0.35 * noise(v * 40, 0 * v + x, 25, 2)) - np.abs(u - bend), v - low))
        hem = np.where(q < 1, np.minimum(hem, np.maximum(h, tail)), hem)
    d = np.minimum(np.minimum(hem, side), H - v); torn = 0.55 * rag + 0.0040 * noise(u * 62, v * 62, 20, 2)
    hole = lambda x, y, a, b, t=0.0: (np.hypot((np.cos(t) * (u - x) + np.sin(t) * (v - y)) / a, (np.cos(t) * (v - y) - np.sin(t) * (u - x)) / b) - 1) * min(a, b) + torn
    if name == 'a':                                          # 右下角顺着纹扯掉一块；左边磨穿一个洞，底下挨着一个小的
        cut = ((W - u) - 0.42 + 0.62 * v + 0.030 * noise(u * 9, v * 9, 15) + 0.012 * noise(u * 40, v * 40, 16)) * 0.85; d = np.minimum(d, np.where(v < 0.52, cut, 9)); d = np.minimum(d, hole(0.86, 0.62, 0.090, 0.042, 0.5)); d = np.minimum(d, hole(2.52, 1.02, 0.020, 0.030, -0.5))
    if name == 'b': cut = (u - 0.16 + 0.55 * v + 0.022 * noise(u * 10, v * 10, 17)) * 0.85; d = np.minimum(d, np.where(v < 0.30, cut, 9)); d = np.minimum(d, hole(1.30, 0.46, 0.030, 0.052, 0.2))
    if name == 'c':                                          # 右下角扯掉一块；左边让树枝勾破的一个三角口子：顺着横线、竖线各裂一道，角上的布往下耷拉
        cut = ((W - u) - 0.30 + 0.9 * v + 0.026 * noise(u * 9, v * 9, 18) + 0.010 * noise(u * 40, v * 40, 19)) * 0.75; d = np.minimum(d, np.where(v < 0.34, cut, 9)); x, y = u - 0.47 - 0.05 * (v - 0.52), 0.52 - v + 0.04 * (u - 0.47); j = 0.0016 * noise(u * 120, v * 120, 26, 2)
        a, b = np.clip(x / 0.105, -1, 2), np.clip(y / 0.135, -1, 2); g1 = np.where((a >= 0) & (a <= 1), 0.030 * np.clip(1 - a, 0, 1) ** 1.4 + j, -0.001); g2 = np.where((b >= 0) & (b <= 1), 0.019 * np.clip(1 - b, 0, 1) ** 1.4 + j, -0.001); r1 = np.maximum(-y, y - g1) + np.where((a < 0) | (a > 1), 0.004, 0); r2 = np.maximum(-x, x - g2) + np.where((b < 0) | (b > 1), 0.004, 0); d = np.minimum(d, np.minimum(r1, r2))
    return d


# ---- 涂黑看外形 ----
OFF = np.array([0, 0, -2.3])                                # 整组摆在人身后多远
FOOT = {'dry_post_lean': [0, 0, 0], 'dry_post_fork': [4.42, 0, -1.15], 'dry_post_snap': [9.06, 0, -0.25]}


def posts(view, at, foot, tilt, w, h):
    os.environ['TAPER_FORM'] = '1'; import lib as kit; out = np.zeros((h, w), np.float32)
    for n, p in FOOT.items():
        f = kit.Shape(n, build=not os.path.exists(f'/tmp/taper-props/{n}.so')).L.black; f.argtypes = [C.c_int] * 2 + [C.c_float] * 6 + [np.ctypeslib.ndpointer(np.float32)]; b = np.zeros((h, w), np.float32); q = np.array(p) + OFF; f(w, h, at[0] - q[0], at[1] + view * (0.5 - foot) - q[1], at[2] - q[2], view, 0.0, tilt, b); out = np.maximum(out, b)
    return out



def camera(view, at, foot=0.30, tilt=0.0, fov=20.0):       # 跟游戏里一样：平着看，人脚在画面从下往上三成
    half = np.tan(np.radians(fov / 2)); d = view * 0.5 / half; c = np.array([at[0], at[1] + view * (0.5 - foot), at[2]]); e = c + np.array([0, np.sin(tilt), np.cos(tilt)]) * d
    r, u, f = np.array([1, 0, 0.0]), np.array([0, np.cos(tilt), -np.sin(tilt)]), np.array([0, -np.sin(tilt), -np.cos(tilt)])
    def P(p, h, w):
        q = np.asarray(p, float) - e; z = q @ f; return np.stack([w / 2 + (q @ r) / z / half * h / 2, h / 2 - (q @ u) / z / half * h / 2], -1)
    return P


def calm_(g, times=2):                                     # 格子一级的碎抖抹掉，几厘米以上的褶子留着
    k = np.array([1, 4, 6, 4, 1.0]) / 16
    for _ in range(times):
        for ax in (0, 1):
            p = [(0, 0)] * 3; p[ax] = (2, 2); q = np.pad(g, p, mode='reflect', reflect_type='odd'); q = np.moveaxis(q, ax, 0); q = sum(k[i] * q[i:len(q) - 4 + i] for i in range(5)); g = np.moveaxis(q, 0, ax)
    return g


def quads(X, m): o, nx, ny = m['o'], m['nx'], m['ny']; return X[o:o + nx * ny].reshape(ny, nx, 3)


def fill(d, P, X, line, h, w, col, off, rope=0.0125):
    for m in line.meta:
        if m['kind'] == 'rope':
            q = P(X[m['o']:m['o'] + m['n']] + off, h, w); q2 = P(X[m['o']:m['o'] + m['n']] + off + [0, m.get('thin', rope) * 2, 0], h, w); k = max(2, int(round(np.abs(q2 - q)[:, 1].mean()))); d.line([tuple(a) for a in q], fill=col, width=k, joint='curve')
        else:
            g = calm_(quads(X, m).astype(float)); f = np.zeros((m['ny'] * 2 - 1, m['nx'] * 2 - 1, 3)); f[::2, ::2] = g; f[1::2, ::2] = (g[1:] + g[:-1]) / 2; f[:, 1::2] = (f[:, 2::2] + f[:, :-2:2]) / 2; s = m['grid'] / 2; U, V = np.meshgrid((np.arange(f.shape[1] - 1) + 0.5) * s, (np.arange(f.shape[0] - 1) + 0.5) * s); on = whole(m['name'], U, V) > 0; g = P(f + off, h, w)
            for j, i in zip(*np.nonzero(on)): d.polygon([tuple(g[j, i]), tuple(g[j, i + 1]), tuple(g[j + 1, i + 1]), tuple(g[j + 1, i])], fill=col, outline=col)


def lit(X, lines_, off, P, h, w, D):                       # 粗粗打个光看褶子：后头是天，布薄的地方透一点
    Z = np.full(h * w, 9e9, np.float32); O = np.zeros((h * w, 6), np.float32); L = lib(); f = lambda a: a.ctypes.data_as(C.c_void_p)
    for k, l in lines_.items():
        for m in l.cloths():
            q = calm_(quads(X[k], m).astype(float)); ny, nx = q.shape[:2]; du = np.gradient(q, axis=1); dv = np.gradient(q, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
            s = P(q + off, h, w); z = -(q + off)[..., 2]; sp = np.ascontiguousarray(np.concatenate([s, z[..., None]], -1).reshape(-1, 3), np.float32); u, v = np.meshgrid(np.arange(nx) * m['grid'], np.arange(ny) * m['grid']); A = np.ascontiguousarray(np.concatenate([n, u[..., None], v[..., None], np.full((ny, nx, 1), 1 + 'abc'.index(m['name']))], -1).reshape(-1, 6), np.float32)
            i = np.arange(ny * nx).reshape(ny, nx); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); on = whole(m['name'], (u[:-1, :-1] + m['grid'] / 2).ravel(), (v[:-1, :-1] + m['grid'] / 2).ravel()) > 0; T = np.ascontiguousarray(np.concatenate([np.stack([a, b, d], 1)[on], np.stack([a, d, c], 1)[on]]), np.int32); L.paint(len(T), f(T), f(sp), f(A), 6, w, h, f(Z), f(O))
    O = O.reshape(h, w, 6); n = O[..., :3]; n = n * np.sign(n[..., 2:3] + 1e-9); on = O[..., 5] > 0; lig = 0.30 + 0.45 * np.clip(n @ np.array([0.45, 0.75, 0.48]), 0, 1) + 0.25 * np.clip(n @ np.array([-0.7, 0.2, 0.3]), 0, 1); return on, lig, O


def man(d, P, x, h, w, col, z=0.0, y0=0.0):
    s = lambda pts: [tuple(P(np.array([x + a, y0 + b, z]), h, w)) for a, b in pts]; th = np.linspace(0, 2 * np.pi, 24); d.polygon(s([(0.095 * np.cos(t), 1.625 + 0.125 * np.sin(t)) for t in th]), fill=col); d.polygon(s([(-0.21, 1.45), (0.21, 1.45), (0.17, 0.85), (0.13, 0), (0.02, 0), (0, 0.75), (-0.02, 0), (-0.13, 0), (-0.17, 0.85)]), fill=col)


if __name__ == '__main__':
    if sys.argv[1] == 'sim':
        L = lines(); T = [threading.Thread(target=l.run, args=(gust,)) for l in L.values()]; [t.start() for t in T]; [t.join() for t in T]
        for k, l in L.items(): np.savez(f'{OUT}/{k}.npz', X=l.loop(), raw=l.F[int(SETTLE * FPS) - 1])
        for k, l in L.items():
            X = l.loop()
            for m in l.cloths():
                q = X[:, m['o']:m['o'] + m['nx'] * m['ny']]; low = q[..., 1].min(1); e = np.linalg.norm(np.diff(q[0].reshape(m['ny'], m['nx'], 3), axis=0), axis=-1); print(k, m['name'], m['nx'], 'x', m['ny'], '下沿最低 %.2f 停着 %.2f　往前最多 %.2f　竖里拉长 %.3f' % (low.min(), low[0], q[..., 2].max(), e.mean() / m['grid']))
    elif sys.argv[1] == 'lit':
        from PIL import Image
        L = lines(); D = {k: np.load(f'{OUT}/{k}.npz')['X'] for k in L}; h, w = 900, 1900; ims = []
        for t in map(int, sys.argv[3].split(',')):
            on, g, _ = lit({k: D[k][t] for k in D}, L, np.array([0, 0, -2.3]), camera(4.9, [4.6, 0.55, 0], 0.16), h, w, D); im = np.where(on, 40 + 150 * g, 176).clip(0, 255); ims.append(Image.fromarray(im.astype(np.uint8)))
        o = Image.new('L', (w, h * len(ims))); [o.paste(i, (0, k * h)) for k, i in enumerate(ims)]; o.save(sys.argv[2])
    else:
        from PIL import Image, ImageDraw
        L = lines(); D = {k: np.load(f'{OUT}/{k}.npz')['X'] for k in L}; view, wh = (float(sys.argv[4]) if len(sys.argv) > 4 else 5.4), (tuple(map(int, sys.argv[5].split('x'))) if len(sys.argv) > 5 else (1900, 960)); w, h = wh; at, foot = [4.55, 0, 0], 0.14 if view < 8 else 0.30; ims = []; mask = posts(view, at, foot, 0.055, w, h)
        for f in map(int, sys.argv[3].split(',')):
            im = Image.new('RGB', (w, h), (176, 178, 180)); d = ImageDraw.Draw(im); P = camera(view, at, foot, 0.055); d.line([(0, h * (1 - foot)), (w, h * (1 - foot))], fill=(140, 142, 144), width=1)
            for k, l in L.items(): fill(d, P, D[k][f], l, h, w, (9, 9, 10), OFF)
            im = Image.fromarray(np.uint8(np.asarray(im) * (1 - mask[..., None]) + np.array([9, 9, 10]) * mask[..., None])); man(ImageDraw.Draw(im), P, 2.75, h, w, (74, 75, 77)); ims.append(im)
        o = Image.new('RGB', (w, h * len(ims) + 10 * (len(ims) - 1)), (230, 230, 230)); [o.paste(i, (0, k * (h + 10))) for k, i in enumerate(ims)]; o.save(sys.argv[2])
