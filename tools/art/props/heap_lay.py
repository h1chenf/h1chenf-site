#!/usr/bin/env python3
"""箱子山（千箱旧道、箱垛藏屋）：哪口箱子在哪儿、压成多扁，整座山在这儿一次排好，斜纹从左到右才是连着的。
  heap_lay.py draft <文件夹>       拿平涂的盒子搭出来，放进看样台看黑影子和明暗：zc_hill（整座）、zc_hill_dn_a（挖掉那一截的）、zc_lean（雾里歪着的一摞）、zc_far（最远那层）
  heap_lay.py cut                 把一截一截的箱子写成 heap_dn_a.hpp 这些，heap_dn_a.cpp 照着做成品
x 从左往右走，人走在 z = 0，朝镜头是正的；y 是整座山的高低，山脚是 0。层往右斜八九度。
主美定的（12-30）：正面看长不过高的一倍半（超了像棺材）；他走的地方，身后的箱子不高过小腿；一屏认得出十来口就够，都在最上头那条边和路边。"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image

DIP = 0.150
SIZE = {'big': (1.30, 0.90, 1.05), 'mid': (0.92, 0.64, 0.74), 'small': (0.60, 0.44, 0.46)}        # 宽、高、深
WHOLE, BUCKLED, FLAT = 0, 1, 2                       # 整的；压塌一半、前脸折起来的；压扁的
IRONED, LEATHER, ROPED, BATTEN = 0, 1, 2, 3            # 铁条箍着、蒙皮、绳捆、钉着木档
ASH, WORN, HID = 0, 1, 2                             # 朝天那面：落灰的、踩光的、压在底下看不见的


def noise(x, s):
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    r = lambda k: (((int(k) * 1103515245 + s * 12345 + 987654321) ^ (int(k) << 7) ^ (s << 3)) * 2654435761 % 4294967296) / 2147483648.0 - 1
    return r(i) * (1 - f) + r(i + 1) * f
def mix(a, b, t): return a + (b - a) * t
def rot(yaw, pitch, roll):
    """先左右歪（绕 z），再前后倒（绕 x），再左右转（绕 y）；弧度"""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])


# ---------------- 路：一级一级的盖子 ----------------
def steps(seed=11):
    r = np.random.default_rng(seed); out = []
    def climb(x0, x1, y0, y1, ups):
        n = len(ups); e = [x0]; w = r.uniform(0.75, 1.35, n); w = w / w.sum() * (x1 - x0); y = y0; tot = sum(ups)
        for i in range(n): y += ups[i] * (y1 - y0) / tot; out.append((e[-1], e[-1] + w[i], y)); e.append(e[-1] + w[i])
    out.append((-30.0, -27.0, 0.0)); climb(-27, -20, 0.0, 1.15, [0.3, 0.45, 0.0, 0.40])
    climb(-20, -12, 1.15, 4.10, [0.5, 0.45, 0.62, 0.0, 0.55, 0.45, 0.40]); climb(-12, -4.6, 4.10, 7.5, [0.55, 0.45, 1.15, 0.0, 0.6, 0.65])
    out.append((-4.6, 5.0, 7.5)); climb(5.0, 7.6, 7.5, 6.75, [0.35, 0.4]); out.append((7.6, 9.6, 6.75)); climb(9.6, 11.4, 6.75, 7.3, [0.55]); out.append((11.4, 13.0, 7.3))
    climb(13.0, 21.0, 7.3, 4.2, [0.3, 0.4, 0.35, 0.5, 0.3, 0.45, 0.4, 0.4]); climb(21.0, 28.0, 4.2, 1.0, [0.45, 0.4, 0.5, 0.4, 0.5, 0.45, 0.5]); out.append((28.0, 31.0, 0.5))
    return out


STEPS = steps()
NOTCH = ((4, 17.95, 18.72),)                          # 第几级台、从哪到哪往里缺一口：亮线到这儿断一截，别连成一条白丝带
_g = np.arange(-34, 34.01, 0.1); _s = np.array([next((y for a, b, y in STEPS if a <= x < b), STEPS[0][2] if x < 0 else STEPS[-1][2]) for x in _g]); _k = np.exp(-0.5 * (np.arange(-30, 31) / 12.0) ** 2); _sm = np.convolve(np.pad(_s, 30, mode='edge'), _k / _k.sum(), 'valid')
def Sbar(x): return float(np.interp(x, _g, _sm))


class Rows:
    """一层一层的交界：y = A - DIP x + 起伏"""
    def __init__(s, seed, hi=11.5, lo=-7.0):
        r = np.random.default_rng(seed); s.seed = seed; A = [hi]; run = 0
        while A[-1] > lo:
            if run <= 0: t = r.uniform(0.22, 0.33); run = r.integers(2, 6)
            else: t = r.uniform(0.085, 0.165); run -= 1
            A.append(A[-1] - t)
        s.A = np.array(A); b, lv = hi - 0.4, []
        while b > lo: lv.append(b); b -= r.uniform(0.85, 1.35)
        s.bench = [s.A[np.argmin(abs(s.A - q))] for q in lv]; s.strip = r.uniform(0.10, 0.50, len(lv))
    def off(s, a, x): return 0.13 * noise(x * 0.34 + a * 0.55 + 3.7, s.seed + 5) + 0.040 * noise(x * 1.05 + a * 2.1, s.seed + 6)
    def y(s, r, x): return s.A[r] - DIP * x + s.off(s.A[r], x)
    def zf(s, x, a):
        """这一层（层位 a）前脸在哪儿：上头有几级台，就往镜头这边退出来多少。退多了那一级才晒得到太阳"""
        top = Sbar(x) + DIP * x; z = 1.62; n = 0
        for i, b in enumerate(s.bench):
            if b < a + 0.02: break
            d = top - b
            if d < 0.35 or any(i == k and p <= x < q for k, p, q in NOTCH): continue
            n = i; z = max(z, 1.62 + 1.17 * d + s.strip[i] * (0.4 + 0.9 * noise(x * 0.23 + i * 5.1, s.seed + 40 + i)) + 0.35 * noise(x * 0.16 + i * 1.7, s.seed + 70))
        return min(z, 6.4), n


# ---------------- 一口箱子 ----------------
def box(k, c, yaw, pitch, roll, w, h, d, style=0, top=ASH, seed=0, h2=None, hand=0, bow=0.0, slip=0.0, lid=0.0, tag=''):
    """c 底面正中；h、h2 左头、右头多高；hand 露着什么（1 两头的环 2 绳提手 4 前头的搭扣 8 包角）；bow 盖子当中拱多少；slip 底板比盖子往外错多少；lid 盖子掀开多少（弧度）"""
    return dict(k=k, c=np.array(c, float), yaw=yaw, pitch=pitch, roll=roll, w=w, h=h, h2=h if h2 is None else h2, d=d, style=int(style), top=top, seed=int(seed), hand=int(hand), bow=bow, slip=slip, lid=lid, tag=tag)


def lane(rng, x0, x1, z0, z1, where, skip=(), sink=(0.0, 0.05), tilt=0.03, yaw=0.09, whole=1.0):
    got = []; front = where == 'front'
    for a, b, y in STEPS:
        a, b = max(a, x0), min(b, x1); x = a
        while x < b - 0.16:
            room = b - x; opts = {'big': 1.6, 'mid': 3.0, 'small': 1.3, 'mid_': 1.1}
            pick = [c for c in opts if SIZE[c.strip('_')][2 if '_' in c else 0] < room + 0.12] or ['small']; p = np.array([opts[c] for c in pick]); c = rng.choice(pick, p=p / p.sum())
            W, H, D = SIZE[c.strip('_')]; k = rng.uniform(0.94, 1.06); H *= rng.uniform(0.95, 1.10); W, D = W * k, D * k; w, d = (D, W) if '_' in c else (W, D); w_ = room if abs(room - w) < 0.24 else w; cx = x + w_ / 2; x += w_
            keep = rng.random() < whole and w_ < 1.5 * H
            if not keep: H = rng.uniform(0.13, 0.27)
            ro = float(np.clip(rng.normal(0, tilt), -0.11, 0.11)) * (1 if keep else 0.6); zc = (z1 - d / 2 + rng.uniform(-0.12, 0.16)) if front else 0.5 * (z0 + z1) + rng.uniform(-0.06, 0.06)
            bx = box(WHOLE if keep else FLAT if H < 0.19 else BUCKLED, (cx, y - rng.uniform(*sink) - H, zc), rng.normal(0, yaw) * (1 if keep else 0.6), rng.normal(0, 0.025), ro, w_ - 0.03, H, d, rng.integers(0, 4), WORN if where == 'mid' else ASH, rng.integers(1, 9999), hand=rng.choice([1, 2, 4, 5, 6]), tag=where)
            if not any(p <= cx < q for p, q in skip): got.append(bx)
    return got


def layers(rng, R, x0, x1, roof, low, hole=0.035, seams=()):
    got = []; seams = np.array(sorted(seams))
    for r in range(len(R.A) - 1):
        x = x0 - rng.uniform(0, 0.9); top_of = np.min(np.abs(np.array(R.bench) - R.A[r])) < 1e-6
        while x < x1:
            w = rng.choice([0.62, 0.98, 1.36], p=[0.30, 0.44, 0.26]) * rng.uniform(0.92, 1.12); a, b = x + 0.008, x + w - 0.008; x += w; c = 0.5 * (a + b); u = rng.random(12)
            if not x0 <= c < x1: continue
            z, n = R.zf(c, 0.5 * (R.A[r] + R.A[r + 1])); deep = z > 2.4                         # 伸出来的台不受上头整箱子管
            if max(R.y(r, a), R.y(r, b)) < low: continue
            back = 0.0
            if u[0] < hole and not deep: back = 0.24 + 0.16 * u[1]                                  # 缺一口：不是空的，是陷进去的
            if deep and top_of and u[0] < 0.20: back = 0.55 + 0.5 * u[1]                            # 一级台上缺一口：那道亮线断一截
            cuts = [a] + ([q for q in seams if a + 0.14 < q < b - 0.14] if not deep and max(R.y(r, a) - roof(a, a + 0.02), R.y(r, b) - roof(b, b - 0.02), R.y(r, c) - roof(c, c)) > 0 else []) + [b]
            for j, (a_, b_) in enumerate(zip(cuts[:-1], cuts[1:])):
                p, q = a_ + (0.006 if j else 0), b_ - (0.006 if j + 2 < len(cuts) else 0); ya, yb, ba, bb = R.y(r, p), R.y(r, q), R.y(r + 1, p), R.y(r + 1, q)
                if not deep: ya, yb = min(ya, roof(p + 0.01, p + 0.02)), min(yb, roof(q - 0.01, q - 0.02))
                else: ya, yb = min(ya, Sbar(p) - 0.25), min(yb, Sbar(q) - 0.25)
                ta, tb = ya - ba, yb - bb
                if ta < 0.05 and tb < 0.05: continue
                if ta < 0.05 or tb < 0.05:
                    g = (0.05 - ta) / (tb - ta); xx, uu, ll = mix(p, q, g), mix(ya, yb, g), mix(ba, bb, g)
                    if ta < 0.05: p, ya, ba = xx, uu, ll
                    else: q, yb, bb = xx, uu, ll
                    if q - p < 0.10: continue
                out = 0.09 * (u[2] - 0.5) + (0.06 + 0.18 * u[3] if u[4] < 0.17 else 0) - (0.06 + 0.18 * u[5] if u[6] < 0.13 else 0) - back; turn = 0.16 * (u[7] - 0.5); T = 0.5 * (ya + yb - ba - bb); D = 1.0 + 0.3 * u[8] if not deep else 0.86 + 0.2 * u[8]
                mid = R.y(r, 0.5 * (p + q)) - 0.5 * (R.y(r, p) + R.y(r, q)); ro = math.atan2(bb - ba, q - p)
                got.append(box(FLAT if T < 0.185 else BUCKLED, (0.5 * (p + q), 0.5 * (ba + bb), z + out - D / 2), turn, 0.0, ro, (q - p) / math.cos(ro), (ya - ba) * math.cos(ro), D, int(u[9] * 4 + j) % 4, ASH if top_of and deep else HID, int(u[10] * 9999) + 1 + j, h2=(yb - bb) * math.cos(ro), hand=[4, 12, 8, 4, 12, 0][int(u[11] * 6)], bow=mid, slip=0.06 * (u[1] - 0.5), tag='wall%d' % r))
        if not top_of: continue
        x, q = x0 - rng.uniform(0, 0.9), np.random.default_rng([R.seed, r])                       # 伸出来的台：后头再排两排，高低错着
        while x < x1:
            w = q.choice([0.62, 0.98, 1.36], p=[0.36, 0.44, 0.20]) * q.uniform(0.92, 1.12); c = x + w / 2; x += w; z, n = R.zf(c, 0.5 * (R.A[r] + R.A[r + 1]))
            if not (x0 <= c < x1 and z > 2.4) or R.y(r, c) < low: continue
            zz = z - q.uniform(0.80, 0.98)
            while zz > R.zf(c, R.A[r] + 0.05)[0] - 0.55:
                T = q.uniform(0.10, 0.20); D = q.uniform(0.66, 0.90); y = min(R.y(r, c), Sbar(c) - 0.25) + q.uniform(-0.045, 0.040); ro = -DIP + q.normal(0, 0.035); got.append(box(FLAT, (c, y - T, zz - D / 2), q.normal(0, 0.06), q.normal(0, 0.03), ro, w - 0.02, T, D, q.integers(0, 4), ASH, q.integers(1, 9999), hand=0, tag='wall%d' % r)); zz -= D + 0.01
    return got


# ---------------- 当样子的四米：一口一口拿手摆 ----------------
HAND_X = (11.95, 16.09)
def by_hand():
    F, L, B, K = 'front', 'mid', 'back', 'loose'
    b = lambda tag, k, x, top, z, w, h, d, style, hand, yaw=0.0, pitch=0.0, roll=0.0, t=ASH, seed=1, **q: box(k, (x, top - h, z), yaw, pitch, roll, w, h, d, style, t, seed, hand=hand, tag=tag, **q)
    return [
        # 路边：两口整的、一口小皮箱，当中夹着压扁的
        b(F, WHOLE, 12.44, 7.29, 1.20, 0.94, 0.66, 0.76, IRONED, 5, yaw=-0.13, roll=0.030, seed=21), b(F, FLAT, 13.20, 7.02, 1.16, 0.50, 0.17, 0.80, ROPED, 0, yaw=0.05, roll=-0.02, seed=22),
        b(F, WHOLE, 13.80, 6.98, 1.24, 0.62, 0.45, 0.48, LEATHER, 2, yaw=-0.30, roll=-0.045, seed=23), b(F, WHOLE, 14.66, 6.57, 1.30, 0.80, 0.60, 0.70, ROPED, 2, yaw=0.10, roll=-0.075, seed=24),
        b(F, BUCKLED, 15.52, 6.22, 1.18, 0.86, 0.27, 0.84, BATTEN, 4, yaw=-0.05, roll=-0.02, seed=25),
        # 他走的：踩光的盖子
        b(L, BUCKLED, 12.46, 7.30, 0.02, 1.04, 0.30, 1.02, IRONED, 1, yaw=0.02, t=WORN, seed=31), b(L, BUCKLED, 13.63, 7.00, 0.00, 1.23, 0.34, 1.04, BATTEN, 1, yaw=-0.015, roll=-0.006, t=WORN, seed=32),
        b(L, BUCKLED, 14.67, 6.60, 0.02, 0.80, 0.36, 1.00, LEATHER, 1, yaw=0.03, roll=0.008, t=WORN, seed=33), b(L, BUCKLED, 15.58, 6.25, 0.00, 0.99, 0.33, 1.04, IRONED, 1, yaw=-0.02, roll=-0.008, t=WORN, seed=34),
        # 路后头：不高过小腿
        b(B, FLAT, 12.40, 7.25, -1.04, 0.98, 0.22, 1.00, ROPED, 0, yaw=0.04, roll=0.02, seed=41), b(B, WHOLE, 13.42, 7.26, -1.12, 0.56, 0.42, 0.44, IRONED, 1, yaw=0.62, roll=-0.05, seed=42), b(B, FLAT, 14.05, 6.93, -0.98, 0.50, 0.20, 0.90, BATTEN, 0, yaw=-0.06, roll=-0.03, seed=43),
        b(B, BUCKLED, 14.72, 6.55, -1.04, 0.84, 0.26, 0.98, LEATHER, 0, yaw=0.05, roll=0.03, seed=44), b(B, WHOLE, 15.60, 6.38, -1.18, 0.72, 0.50, 0.56, BATTEN, 1, yaw=-0.42, roll=-0.09, seed=45),
        # 头一级台上滚下来的两口：挡掉一截亮线
        b(K, WHOLE, 13.10, 6.42, 2.42, 0.58, 0.44, 0.46, ROPED, 2, yaw=0.55, pitch=0.10, roll=0.20, seed=51), b(K, WHOLE, 15.36, 6.02, 2.62, 0.78, 0.56, 0.60, IRONED, 5, yaw=-0.62, pitch=-0.05, roll=-0.17, seed=52),
        b(K, WHOLE, 12.55, 5.13, 3.95, 0.60, 0.44, 0.46, LEATHER, 1, yaw=0.35, pitch=0.06, roll=0.12, seed=53),
    ]


def hill(x0=-28.0, x1=28.0, low=-1.0, seed=4):
    r = lambda k: np.random.default_rng([seed, k]); R = Rows(seed); out = by_hand()
    f = lane(r(1), x0, x1, 0.52, 1.62, 'front', (HAND_X,), sink=(0.0, 0.10), tilt=0.035, whole=0.42); out += f
    out += lane(r(2), x0, x1, -0.50, 0.52, 'mid', (HAND_X,), sink=(0, 0.02), tilt=0.012, yaw=0.05, whole=0.12); out += lane(r(3), x0, x1, -1.62, -0.50, 'back', (HAND_X,), sink=(-0.06, 0.16), tilt=0.05, whole=0.40)
    rows = sorted((b['c'][0] - b['w'] / 2, b['c'][0] + b['w'] / 2, b['c'][1] - math.tan(b['roll']) * b['w'] / 2, b['c'][1] + math.tan(b['roll']) * b['w'] / 2) for b in out if b['tag'] == 'front')
    def roof(x, c):
        for a, b, l, q in rows:
            if a - 0.02 <= x <= b + 0.02: return mix(l, q, min(max((x - a) / (b - a), 0), 1)) + 0.02
        return Sbar(x) - 0.45
    out += layers(r(4), R, x0, x1, roof, low, seams=[e for q in rows for e in q[:2]])
    for x, z, k in ((-9.2, -2.0, 'small'), (-16.4, -2.0, 'small'), (-23.3, -2.0, 'mid')):                # 路后头零星几口，露头不高过小腿
        W, H, D = SIZE[k]; out.append(box(WHOLE, (x, Sbar(x) + 0.30 - H, z), 0.5, 0.0, 0.05, W, H, D, r(5).integers(0, 4), ASH, int(abs(x) * 10), hand=1, tag='back'))
    # 山顶开着盖的那口：没底，梯子头伸出来，底下是藏屋。盖子从箱口左沿翻出去，还连着
    return out


# ---------------- 草稿：平涂的盒子 ----------------
CELLS = {'wood': 0, 'wood2': 1, 'iron': 2, 'ash': 3, 'worn': 4, 'rope': 5, 'dark': 6, 'cloth': 7, 'rot': 8, 'ashd': 9}
TONE = {'wood': 0.120, 'wood2': 0.155, 'iron': 0.045, 'ash': 0.205, 'worn': 0.125, 'rope': 0.24, 'dark': 0.018, 'cloth': 0.16, 'rot': 0.085, 'ashd': 0.150}
ROUGH = {'wood': 0.85, 'wood2': 0.85, 'iron': 0.6, 'ash': 0.97, 'worn': 0.55, 'rope': 0.95, 'dark': 0.95, 'cloth': 0.95, 'rot': 0.8, 'ashd': 0.97}


class Mesh:
    def __init__(s): s.v, s.n, s.uv, s.f, s.k = [], [], [], [], 0
    def quad(s, a, b, c, d, mat):
        n = np.cross(b - a, c - a); l = np.linalg.norm(n)
        if l < 1e-9: return
        n = n / l; k = CELLS[mat]; u, w = ((k % 4) + 0.5) / 4, ((k // 4) + 0.5) / 4
        s.v += [a, b, c, d]; s.n += [n] * 4; s.uv += [(u, w)] * 4; s.f += [(s.k, s.k + 1, s.k + 2), (s.k, s.k + 2, s.k + 3)]; s.k += 4
    def hexa(s, P, mat, top=None):
        """八个角：P[i] 的 i 按位 x、y、z（0 小 1 大）"""
        P = [np.asarray(p, float) for p in P]
        for ids in ((4, 5, 7, 6), (1, 0, 2, 3), (5, 1, 3, 7), (0, 4, 6, 2), (6, 7, 3, 2), (0, 1, 5, 4)):
            q = [P[i] for i in ids]; n = np.cross(q[1] - q[0], q[2] - q[0]); n = n / (np.linalg.norm(n) + 1e-12); s.quad(*q, (top or 'ash') if n[1] > 0.70 else mat)
    def cuboid(s, c, R, h, mat, top=None):
        c, h = np.asarray(c, float), np.asarray(h, float); s.hexa([c + R @ (h * np.array([1 if i & 1 else -1, 1 if i & 2 else -1, 1 if i & 4 else -1])) for i in range(8)], mat, top)
    def tube(s, pts, r, mat, sides=5):
        pts = [np.asarray(p, float) for p in pts]; rings = []
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d = d / (np.linalg.norm(d) + 1e-9); x = np.cross(d, [0, 1, 0] if abs(d[1]) < 0.8 else [1, 0, 0]); x /= np.linalg.norm(x); y = np.cross(d, x)
            rings.append([p + r * (math.cos(2 * math.pi * k / sides) * x + math.sin(2 * math.pi * k / sides) * y) for k in range(sides)])
        for a, b in zip(rings, rings[1:]):
            for k in range(sides): s.quad(a[k], b[k], b[(k + 1) % sides], a[(k + 1) % sides], mat)
    def pack(s):
        v, n, uv, f = np.array(s.v, np.float32), np.array(s.n, np.float32), np.array(s.uv, np.float32), np.array(s.f, np.int32)
        t = np.cross(n, [0, 0, 1.0]); t[np.linalg.norm(t, axis=1) < 1e-3] = (1, 0, 0); t = t / np.linalg.norm(t, axis=1, keepdims=True)
        return dict(v=v, n=n, uv=uv, f=f, t=np.concatenate([t, np.ones((len(t), 1))], 1).astype(np.float32))


def draw(m, b, tone=None):
    r = np.random.default_rng(b['seed']); R = rot(b['yaw'], b['pitch'], b['roll']); c, w, h, d = b['c'], b['w'], b['h'], b['d']; wood = ['wood', 'wood2', 'wood', 'rot'][b['style']]; top = tone or ('worn' if b['top'] == WORN else 'ash')
    if b['k'] == WHOLE:
        L = min(0.13, 0.22 * h); m.cuboid(c + R @ np.array([0, (h - L) / 2, 0]), R, (w / 2, (h - L) / 2, d / 2), wood, top)
        if not b['lid']: m.cuboid(c + R @ np.array([0, h - L / 2, 0]), R, (w / 2 + 0.014, L / 2 - 0.004, d / 2 + 0.014), wood, top)
        if b['style'] in (IRONED, LEATHER):
            for g in (-0.30, 0.30): m.cuboid(c + R @ np.array([g * w, h / 2, 0]), R, (0.024, h / 2 + 0.007, d / 2 + 0.021), 'iron', 'iron')
        if b['hand'] & 1:
            for g in (-1, 1): m.tube([c + R @ np.array([g * (w / 2 + 0.012 + 0.055 * math.sin(math.pi * t)), 0.62 * h - 0.02 - 0.05 * math.sin(math.pi * t), (t - 0.5) * 0.20]) for t in np.linspace(0, 1, 7)], 0.011, 'iron')
        if b['hand'] & 2:                       # 提手：绳的塌下来，搭过盖沿垂在前头；皮的零星几个拱着，不过一巴掌高，往一边歪
            if b['style'] in (IRONED, LEATHER) and b['seed'] % 3 != 1: m.tube([c + R @ np.array([(t - 0.5) * 0.46 * w, h + 0.004 + 0.066 * math.sin(math.pi * t) ** 0.7, 0.02 + 0.062 * math.sin(math.pi * t)]) for t in np.linspace(0, 1, 11)], 0.013, 'iron')
            else:
                a, sag, z = 0.17 * w, 0.12 + 0.03 * (b['seed'] % 5) / 4, d / 2 + 0.032; m.tube([c + R @ np.array(q) for q in [(-a, h, z - 0.10), (-a, h + 0.014, z - 0.02)] + [(-a * math.cos(math.pi * t), h - 0.012 - sag * math.sin(math.pi * t) ** 0.8, z) for t in np.linspace(0, 1, 9)] + [(a, h + 0.014, z - 0.02), (a, h, z - 0.10)]], 0.014, 'rope')
        return
    h2 = b['h2']; t = min(0.016 if b['k'] == FLAT else 0.022, 0.2 * min(h, h2)); q = lambda x, y, z: c + R @ np.array([x, y, z])
    def slab(u0, u1, l0, l1, z, mt, tp): m.hexa([q(sx * w / 2, (l0 if sx < 0 else l1) if not sy else (u0 if sx < 0 else u1), z if sz else -d / 2) for sz in (0, 1) for sy in (0, 1) for sx in (-1, 1)], mt, tp)
    slab(h, h2, h - 2 * t, h2 - 2 * t, d / 2, wood, top); slab(2 * t, 2 * t, 0, 0, d / 2 + b['slip'], wood, 'ashd'); slab(h - 2 * t, h2 - 2 * t, 2 * t, 2 * t, d / 2 - r.uniform(0.03, 0.09), 'rot', 'ashd')
    if b['style'] in (IRONED, LEATHER) and max(h, h2) > 0.11:
        for g in (-0.3, 0.3): y1 = mix(h, h2, g + 0.5); m.cuboid(q(g * w, y1 / 2, 0), R, (0.022, y1 / 2 + 0.006, d / 2 + 0.014), 'iron', 'iron')


def core(m, x0, x1, low):
    for a, b, y in STEPS:
        a, b = max(a, x0), min(b, x1)
        if b > a: m.hexa([(q, w, z) for z in (-1.45, 1.22) for w in (low - 0.5, y - 0.12) for q in (a - 0.05, b + 0.05)], 'dark', 'dark')


def hatch(m, x=-3.2, y=7.5):
    w, h, d, z, t = 1.20, 0.86, 0.96, -1.02, 0.02
    for g in (-1, 1): m.cuboid((x + g * (w / 2 - t), y + h / 2, z), np.eye(3), (t, h / 2, d / 2), 'wood', 'ash'); m.cuboid((x, y + h / 2, z + g * (d / 2 - t)), np.eye(3), (w / 2, h / 2, t), 'wood', 'ash')
    for g in (-0.3, 0.3): m.cuboid((x + g * w, y + h / 2, z), np.eye(3), (0.024, h / 2 + 0.004, d / 2 + 0.008), 'iron', 'iron')
    m.cuboid((x, y + 0.02, z), np.eye(3), (w / 2 - 0.04, 0.01, d / 2 - 0.04), 'dark', 'dark')
    a = 0.66; L = 1.16; hx, hy = x - w / 2 - 0.01, y + h - 0.02; m.cuboid((hx - 0.5 * L * math.cos(a), hy - 0.5 * L * math.sin(a), z), rot(0, 0, a), (L / 2, 0.05, d / 2 + 0.01), 'wood2', 'ash')           # 盖子：从箱口左沿翻出去，搭在左边
    up = lambda q, g: (x + 0.12 + g + 0.30 * q, y - 0.3 + 2.15 * q, z + 0.05 - 0.18 * q)
    for g, e in ((-0.22, 1.0), (0.22, 0.90)): m.tube([up(0, g), up(e, g)], 0.034, 'wood2', 6)
    for q in (0.55, 0.70, 0.84): m.tube([up(q, -0.27), up(q + 0.01, 0.27)], 0.022, 'wood2', 5)


def leaning():
    """山顶后头雾里那一摞：错得开、最上头那口耷拉着盖子，涂黑了才不像站着的人"""
    m = Mesh(); p = np.array([0.0, 0.0, 0.0])
    for n, dx, ya, ro in (('big', 0.0, 0.10, 0.010), ('mid', -0.26, 0.42, 0.020), ('big', 0.34, -0.22, 0.045), ('mid', 0.36, 0.55, 0.060), ('small', -0.30, 0.30, 0.120)):
        W, H, D = SIZE[n]; p = p + np.array([dx, 0, 0]); draw(m, box(WHOLE, p, ya, 0.0, -ro, W, H, D, (0 if n == 'big' else 2), ASH, 3, hand=0)); p = p + np.array([math.sin(ro) * H, math.cos(ro) * H - 0.10 * ro, 0])
    m.cuboid(p + np.array([-0.30 - 0.29 * math.cos(1.05), 0.02 - 0.29 * math.sin(1.05), 0.02]), rot(0.30, 0, 1.05), (0.29, 0.028, 0.23), 'wood2', 'ash')      # 盖子从左沿翻下来，耷拉着
    return m


def far(seed=9, w=64.0):
    """最远那层：一条长坡，级又碎又乱；坡面上、边沿上零星支着几口没压扁的。朝天的面用深色：雾里不许比自己亮出半格"""
    m, rng = Mesh(), np.random.default_rng(seed); top = lambda x: 9.4 - 0.21 * (x + 14) - 0.012 * max(-14 - x, 0) ** 1.6 + 0.85 * noise(x * 0.16, 3) + 0.50 * noise(x * 0.52, 4) + 0.28 * noise(x * 1.5, 6); A = 12.0
    while A > -7:
        T = rng.uniform(0.10, 0.34); x = -w / 2 - rng.uniform(0, 2)
        while x < w / 2:
            ww = rng.choice([0.42, 0.60, 0.92, 1.30]) * rng.uniform(0.8, 1.2); c = x + ww / 2; x += ww; t = T * rng.uniform(0.6, 1.7)
            yt = A - 0.15 * c + 0.38 * noise(c * 0.2 + A, 5) + 0.13 * noise(c * 1.4 + A * 3, 8); tp = top(c) + rng.uniform(-0.22, 0.16)
            if yt - t > tp or yt < -4.0 or rng.random() < 0.16: continue
            yy = min(yt, tp); z = rng.uniform(-0.5, 0.45) + 0.6 * (top(c) - yy)
            m.cuboid((c, (yy + yt - t) / 2, z), rot(rng.normal(0, 0.13), 0, -0.15 + rng.normal(0, 0.085)), (ww / 2 + 0.03, max((yy - yt + t) / 2, 0.05), 2.4), rng.choice(['wood', 'rot', 'wood']), 'dark')
            if rng.random() < (0.16 if tp - yy < 0.3 else 0.035):                 # 支着的一口
                W, H, D = SIZE['mid' if rng.random() < 0.4 else 'small']; m.cuboid((c, yy + 0.34 * H, z + 2.4 - 0.2 * D), rot(rng.uniform(-0.7, 0.7), 0, rng.normal(-0.1, 0.16)), (W / 2, H / 2, D / 2), 'wood', 'dark')
        A -= T
    return m


def paints(out, name):
    os.makedirs(out + '/tex', exist_ok=True); os.makedirs(out + '/models', exist_ok=True); A, R = np.zeros((64, 64, 3), np.uint8), np.zeros((64, 64, 3), np.uint8)
    for k, i in CELLS.items():
        g = TONE[k]; g = 1.055 * g ** (1 / 2.4) - 0.055; s = (slice((i // 4) * 16, (i // 4) * 16 + 16), slice((i % 4) * 16, (i % 4) * 16 + 16)); A[s] = int(g * 255); R[s] = (255, int(ROUGH[k] * 255), 30)
    N = np.zeros((64, 64, 3), np.uint8); N[:] = (128, 128, 255); Image.fromarray(A).save('%s/tex/%s_alb.jpg' % (out, name), quality=98); Image.fromarray(R).save('%s/tex/%s_arm.jpg' % (out, name), quality=98); Image.fromarray(N).save('%s/tex/%s_nor.png' % (out, name))


def save(out, name, m):
    from lib import write_glb
    paints(out, 'zc_' + name); write_glb('%s/models/zc_%s.glb' % (out, name), 'zc_' + name, [('zc_%s_a' % name, m.pack())]); print(name, len(m.f), '面')


# ---------------- 切成一截一截 ----------------
CUTS = {'dn_a': (12.0, 16.0, 3.05)}                    # 从哪到哪，正中往下做到多高（顺着层斜）
def inside(b, cut):
    x0, x1, y = CUTS[cut]; c = b['c']; return x0 <= c[0] < x1 and c[1] > y - DIP * (c[0] - 0.5 * (x0 + x1))


def write(cut, boxes):
    x0, x1, y = CUTS[cut]; got = [b for b in boxes if inside(b, cut)]; o = np.array([0.5 * (x0 + x1), math.floor((y - DIP * 0.5 * (x1 - x0)) * 10) / 10, 0.0])
    with open('%s/heap_%s.hpp' % (HERE, cut), 'w') as f:
        f.write('// heap_lay.py 写的，别手改。原点在整座山的 (%.2f, %.2f, %.2f)\n#define HEAP_AT %.3ff, %.3ff, %.3ff\n' % (*o, *o))
        f.write('static const chest CHEST[] = {      // 整的 0 / 折起来的 1 / 压扁的 2，底面正中，左右转、前后倒、左右歪，宽、左头高、右头高、深，样子，朝天那面，露着什么，号，盖子拱、底板错、盖子掀，哪儿的（0 路边 1 走的 2 后头 3 墙 4 滚下来的）\n')
        for b in got: f.write('\t{%d, {%.4ff, %.4ff, %.4ff}, %.4ff, %.4ff, %.4ff, %.4ff, %.4ff, %.4ff, %.4ff, %d, %d, %d, %d, %.4ff, %.4ff, %.4ff, %d},\n' % (b['k'], *(b['c'] - o), b['yaw'], b['pitch'], b['roll'], b['w'], b['h'], b['h2'], b['d'], b['style'], b['top'], b['hand'], b['seed'], b['bow'], b['slip'], b['lid'], {'f': 0, 'm': 1, 'b': 2, 'w': 3, 'l': 4}[b['tag'][0]]))
        f.write('};\nstruct tread { float a, b, y; };\nstatic const tread TREAD[] = {%s};\n' % ', '.join('{%.3ff, %.3ff, %.3ff}' % (a - o[0], b - o[0], y_ - o[1]) for a, b, y_ in STEPS if b > x0 - 0.3 and a < x1 + 0.3))
    print('heap_%s.hpp：%d 口，原点 %s' % (cut, len(got), o))


if __name__ == '__main__':
    B = hill()
    if sys.argv[1] == 'draft':
        for name, some in (('hill', B), ('hill_dn_a', [b for b in B if not inside(b, 'dn_a')])):
            m = Mesh(); core(m, -28, 28, -1.0) if name == 'hill' else (core(m, -28, 12.0, -1.0), core(m, 16.0, 28, -1.0)); [draw(m, b) for b in some]; hatch(m); save(sys.argv[2], name, m)
        save(sys.argv[2], 'lean', leaning()); save(sys.argv[2], 'far', far())
    if sys.argv[1] == 'cut':
        for c in CUTS: write(c, B)
