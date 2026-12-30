# 照真有的中国亭子搭的一座：外头四根花岗石方柱，里头四根木柱，两层檐，四面攒到一个尖（长沙爱晚亭就是这个构造）。ting.py 出到.glb
# 坐标照残石古亭：台面 y=0.45。右边那一面下檐塌了，石柱子还站着。
import sys, math, random, os, json
import numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from geo import part, box, tube, rot
from mathutils import noise as mn, Vector
OUT = sys.argv[1]
Q = json.loads(os.environ.get("Q", "{}"))
rng = random.Random(Q.get("seed", 41))
PLAT = 0.45
def nz(x, y, z, s=1.0, o=0.0): return mn.noise(Vector((x * s + o, y * s + 3.1 * o, z * s - o)))
def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)          # a > b 也行

def timber(p, pts, w, h, N, c=0.022, wav=0.006, cap=True):
    """方木顺着一条线走。N 是垂直于弯的那个面的方向；w 沿 N 的厚，h 在弯的那个面里的宽，都能一节一节变。四角削掉一点，边不直。"""
    pts = [np.asarray(q, float) for q in pts]; n = len(pts); N = np.asarray(N, float); N /= np.linalg.norm(N)
    if not isinstance(w, (list, tuple, np.ndarray)): w = [w] * n
    if not isinstance(h, (list, tuple, np.ndarray)): h = [h] * n
    o = rng.uniform(0, 40); V = []; run_ = [0.0]; v0 = rng.uniform(0, 5)
    for i, q in enumerate(pts):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; t /= np.linalg.norm(t)
        A = N - t * np.dot(N, t); A /= np.linalg.norm(A); B = np.cross(t, A)
        if i: run_.append(run_[-1] + float(np.linalg.norm(q - pts[i - 1])))
        hw, hh = w[i] / 2, h[i] / 2
        sec = [(hw, hh - c), (hw - c, hh), (-hw + c, hh), (-hw, hh - c), (-hw, -hh + c), (-hw + c, -hh), (hw - c, -hh), (hw, -hh + c)]
        for k, (a, b) in enumerate(sec):
            e = wav * nz(run_[-1] * 1.7, k * 3.7, o, 1.0) * 2.0
            V.append(q + A * (a + math.copysign(e, a)) + B * (b + math.copysign(e, b)))
    F, UV, per = [], [], [0.0]
    sec0 = [V[k] for k in range(8)]
    for k in range(8): per.append(per[-1] + float(np.linalg.norm(sec0[(k + 1) % 8] - sec0[k])))
    for i in range(n - 1):
        for k in range(8):
            k2 = (k + 1) % 8
            F.append((i * 8 + k, i * 8 + k2, (i + 1) * 8 + k2, (i + 1) * 8 + k)); UV.append([(per[k] + o, run_[i] + v0), (per[k + 1] + o, run_[i] + v0), (per[k + 1] + o, run_[i + 1] + v0), (per[k] + o, run_[i + 1] + v0)])
    if cap:
        F += [tuple(range(8)), tuple(range((n - 1) * 8, n * 8))]
        for base in (0, (n - 1) * 8): UV.append([(float(np.dot(V[base + k], (1, 0.3, 0.7))) , float(np.dot(V[base + k], (0.2, 1, 0.4)))) for k in range(8)])
    V = np.array(V)
    # 一节一节验朝向
    for i, f in enumerate(F):
        q = V[list(f)]; nn = np.cross(q[1] - q[0], q[2] - q[0])
        if np.linalg.norm(nn) < 1e-12: nn = np.cross(q[2] - q[0], q[3] - q[0])
        seg = min(n - 2, i // 8) if i < (n - 1) * 8 else (0 if i == (n - 1) * 8 else n - 2)
        cen = (pts[seg] + pts[seg + 1]) / 2
        if np.dot(nn, q.mean(axis=0) - cen) < 0: F[i] = tuple(reversed(f)); UV[i] = list(reversed(UV[i]))
    p.emit(V, F, UV, False)


def snag(p, at, d, r, n=5):
    """断茬：几根长短不一的木刺"""
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    for _ in range(n):
        o = np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)]) * r * 0.6
        a = np.asarray(at, float) + o - d * 0.06; L = rng.uniform(0.10, 0.34)
        tube(p, [a, a + d * L + o * 0.3], [r * rng.uniform(0.25, 0.5), 0.004], n=4, rng=rng)


def rock(p, c, size, R=None, r=0.05, amp=0.012, n=5, seed=None, tone=None):
    """一块凿出来的石头：圆角方块，面上有起伏，边上磕掉几处"""
    h = np.array(size, float) / 2; R = np.eye(3) if R is None else np.asarray(R); c = np.asarray(c, float); r = min(r, h.min() * 0.6)
    o = rng.uniform(0, 90) if seed is None else seed; idx, V = {}, []
    def pt(q):
        key = tuple(np.round(q, 5))
        if key in idx: return idx[key]
        a = q * h; core = np.clip(a, -(h - r), h - r); d = a - core; L = np.linalg.norm(d)
        nn = d / L if L > 1e-9 else np.zeros(3); w = core + nn * r
        big = amp * (nz(w[0] + o, w[1], w[2], 2.3, 1.0) * 1.6 + nz(w[0] + o, w[1], w[2], 6.0, 4.0) * 0.7)
        chip = max(0.0, nz(w[0] - o, w[1], w[2], 3.3, 9.0) - 0.28) * 0.16 * (1.0 if np.count_nonzero(np.abs(q) > 0.95) >= 2 else 0.12)
        w = w + nn * (big - chip); idx[key] = len(V); V.append(R @ w + c); return idx[key]
    F = []; g = np.linspace(-1, 1, n + 1); g = np.sign(g) * np.abs(g) ** 0.72
    for ax in range(3):
        o2 = [k for k in range(3) if k != ax]
        for s in (-1.0, 1.0):
            for i in range(n):
                for j in range(n):
                    f = []
                    for (a, b) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        q = np.zeros(3); q[ax] = s; q[o2[0]] = g[a]; q[o2[1]] = g[b]; f.append(pt(q))
                    F.append(tuple(f))
    p.emit(V, F, [[(0, 0)] * 4 for _ in F], True, centre=c, col=(tone or rng.uniform(0.6, 1.0), 0, 0))


C, c_ = Q.get("C", 2.75), Q.get("c", 1.55)             # 外圈石柱、里圈木柱，离正中多远
ZC = -1.45 - C                                         # 正中在哪

class Roof:
    """一层四面坡的檐。底子是个方尖顶：离正中 d 米处多高；四个角往外伸、往上翘。"""
    def __init__(s, W, top, E, m0, m1, k, er, ex, g0, g1, tier):
        s.W, s.top, s.E, s.er, s.ex, s.g0, s.g1, s.tier = W, top, E, er, ex, g0, g1, tier
        s.T = np.linspace(0, 1, 300); m = m0 + (m1 - m0) * s.T ** k; s.Y = np.concatenate([[0], np.cumsum((m[1:] + m[:-1]) / 2 * np.diff(s.T) * (W - top))])
    def F(s, d): return s.E + float(np.interp((s.W - d) / (s.W - s.top), s.T, s.Y))
    def bend(s, x, d):
        c = min(1.0, abs(x) / max(d, 1e-6)); g = max(0.0, (c - s.g0) / (1 - s.g0)) ** s.g1; r = min(1.15, max(0.0, (d - s.top) / (s.W - s.top))) ** 1.35
        return g * r
    def sag(s, X, Z):
        if s.tier == 1: return -0.10 * sm(-0.6, 2.6, X) * sm(ZC, ZC + 3.0, Z) + 0.022 * nz(X, 0, Z, 0.9, 2.0)
        return -0.03 * sm(0, 2.4, X) + 0.018 * nz(X, 0, Z, 0.9, 7.0)
    def P(s, side, x, d, up=0.0):
        b = s.bend(x, d); o = s.ex * b; X, DD = x + math.copysign(o, x), d + o; y = s.F(d) + s.er * b
        q = {"front": (X, DD), "back": (X, -DD), "right": (DD, X), "left": (-DD, X)}[side]
        y += s.sag(q[0], ZC + q[1]); p = np.array([q[0], y, ZC + q[1]])
        if up: p = p + s.N(side, x, d) * up
        return p
    def N(s, side, x, d):
        e = 0.03; xa = x - e if abs(x + e) > d - 0.02 and x > 0 else x; a = s.P(side, xa, d); b = s.P(side, xa + (e if abs(xa + e) < d else -e), d); c = s.P(side, xa, max(abs(xa) + 1e-4, d - e) if d - e > abs(xa) else d + e)
        n = np.cross(b - a, c - a); n = n / (np.linalg.norm(n) + 1e-9); return n if n[1] > 0 else -n

LO = Roof(Q.get("W1", 3.9), 1.72, Q.get("E1", 3.30), 0.34, 0.92, 1.2, Q.get("er1", 0.78), Q.get("ex1", 0.34), 0.40, 2.1, 1)
UP = Roof(Q.get("W2", 2.62), 0.0, Q.get("E2", 5.30), 0.40, 1.62, 1.35, Q.get("er2", 0.70), Q.get("ex2", 0.30), 0.40, 2.1, 2)

def alive(R, X, Z, pad=0.0):
    z = Z - ZC; w = 0.36 * nz(0, 0, Z, 1.15, 5.0) + 0.17 * nz(0, 0, Z, 3.3, 9.0) + 0.05 * nz(X, 0, Z, 3.3, 9.0)         # 断口只跟着进深变，不会剩下几片飘在外头
    if R.tier == 1:
        if z > 0 and z > X - 0.2: return X < Q.get("B1", 2.05) + w + pad                                 # 前坡：剩到木柱外头一点
        if z < 0 and -z > X - 0.2: return X < Q.get("B2", 1.25) + w + pad                                 # 后坡
        return X < 2.0 + 0.8 * w + pad - 0.45 * sm(0.2, -0.6, z)                           # 右坡：只剩贴着脊的一条和后头一块
    if X > Q.get("H2", 2.08) + 0.30 * nz(X, 0, Z, 2.1, 13.0) and z > -0.7 + 0.5 * nz(X, 0, Z, 1.6, 21.0): return False                     # 上檐右前角掉了一片瓦
    return True
def edge(R, X, Z):
    for r in (0.2, 0.42, 0.7):
        for a in range(8):
            if not alive(R, X + r * math.cos(a * 0.785), Z + r * math.sin(a * 0.785)): return r
    return 9.0

SIDES = ("front", "back", "left", "right")

def tiles(R):
    cov = part("tiles"); pan = part("roof"); eav = part("eave"); step = 0.205; L = 0.30
    n = int(2 * R.W / step); xs = [-R.W + 0.02 + (i + 0.5) * (2 * R.W - 0.04) / n for i in range(n)]
    for side in SIDES:
        for i, x0 in enumerate(xs):
            dmin = max(abs(x0) + 0.05, R.top); d = R.W + 0.05; k = 0; j = rng.uniform(-0.03, 0.03)
            while d > dmin + 0.03:
                d2 = max(dmin, d - L * (1 + rng.uniform(-0.05, 0.05)) / math.sqrt(1 + 0.4)); dm = (d + d2) / 2; m = R.P(side, x0, dm); al = alive(R, m[0], m[2]); ed = edge(R, m[0], m[2]) if al and m[0] > 0.6 else 9.0
                if al and not (ed < 0.45 and rng.random() < 0.35) and rng.random() > 0.012:
                    slip = rng.random() < (0.35 if ed < 0.75 else 0.03); sx = rng.uniform(-0.04, 0.04) if slip else rng.uniform(-0.006, 0.006); sd = rng.uniform(0.02, 0.10) if slip else 0.0
                    A, B = R.P(side, x0, min(d + sd, R.W + 0.10)), R.P(side, x0, max(dmin, d2 - 0.03)); nn = R.N(side, x0, dm); t = B - A; t /= np.linalg.norm(t); s_ = np.cross(t, nn); s_ /= np.linalg.norm(s_)
                    A = A + s_ * sx + nn * (0.030 + 0.012); B = B + s_ * sx * 0.4 + nn * 0.026; r = 0.060; V = []
                    for q in (A, B):
                        for a in np.linspace(0, math.pi, 6): V.append(q + s_ * math.cos(a) * r + nn * math.sin(a) * r * 1.05)
                    F = [(a, a + 1, a + 7, a + 6) for a in range(5)] + [tuple(range(6))]
                    cov.emit(V, F, [[(0, 0)] * len(f) for f in F], [True] * 5 + [False], centre=(A + B) / 2 - nn * 0.05, col=(0, 0, rng.random()))
                    if k == 0:                                                       # 檐口的圆瓦头和尖瓦舌
                        o = A - t * 0.004 + nn * 0.004; ring = [o + s_ * math.cos(a) * 0.064 + nn * math.sin(a) * 0.064 for a in np.linspace(0, math.tau, 11)[:-1]]
                        eav.emit(ring + [q + t * 0.03 for q in ring], [tuple(range(10))] + [(a, (a + 1) % 10, 10 + (a + 1) % 10, 10 + a) for a in range(10)], [[(0, 0)] * 10] + [[(0, 0)] * 4] * 10, False, centre=o + t * 0.02, col=(0, 0, rng.random()))
                d = d2; k += 1
            # 两垄中间的仰瓦：一片压一片，当中凹下去
            if i + 1 < n:
                x1 = xs[i + 1]; d = R.W + 0.05; k = 0; top = max(abs(x0), abs(x1), R.top)
                if min(abs(x0), abs(x1)) > R.W - 0.1: continue
                while d > top + 0.02:
                    d2 = max(top, d - 0.20); m = R.P(side, (x0 + x1) / 2, (d + d2) / 2)
                    if alive(R, m[0], m[2], 0.05):
                        xm = (x0 + x1) / 2; f = lambda x, dd, u: R.P(side, max(-dd, min(dd, x)), dd, u)
                        V = [f(x0, d, 0.030), f(xm, d, 0.012), f(x1, d, 0.030), f(x0, d2, 0.012), f(xm, d2, -0.004), f(x1, d2, 0.012)]
                        pan.emit(V, [(0, 1, 4, 3), (1, 2, 5, 4)], [[(0, 0)] * 4] * 2, False, centre=m - np.array([0, 1.0, 0]), col=(0, 0, 0))
                        if k == 0:
                            a, b_, c = V[0], V[1], V[2]; dn = np.array([0, -0.085, 0]); tip = b_ + dn
                            eav.emit([a, b_, c, tip, a + dn * 0.35, c + dn * 0.35], [(0, 1, 3, 4), (1, 2, 5, 3), (4, 3, 1, 0), (3, 5, 2, 1)], [[(0, 0)] * 4] * 4, False, col=(0, 0, rng.random()))
                    d = d2; k += 1

def deck(R):
    top, und = part("shell"), part("roof_under")
    for side in SIDES:
        nd = max(5, int((R.W - R.top) / 0.24)); nu = int(2 * R.W / 0.26)
        for i in range(nd):
            da, db = R.W - (R.W - R.top) * i / nd, R.W - (R.W - R.top) * (i + 1) / nd
            for j in range(nu):
                ua, ub = -1 + 2 * j / nu, -1 + 2 * (j + 1) / nu; q = [(ua * da, da), (ub * da, da), (ub * db, db), (ua * db, db)]; m = R.P(side, (ua + ub) / 2 * (da + db) / 2, (da + db) / 2)
                if not alive(R, m[0], m[2], 0.04): continue
                for (p, off, up) in ((top, -0.012, True), (und, -0.040, False)):
                    V = [R.P(side, x, d) + np.array([0, off, 0]) for x, d in q]; nrm = np.cross(V[1] - V[0], V[2] - V[0]); 
                    if np.linalg.norm(nrm) < 1e-9: nrm = np.cross(V[2] - V[0], V[3] - V[0])
                    ks = (0, 1, 2, 3) if (nrm[1] > 0) == up else (3, 2, 1, 0)
                    if db < 1e-6: ks = tuple(k for k in ks if k != 3)
                    p.emit([V[k] for k in ks], [tuple(range(len(ks)))], [[(q[k][1], q[k][0]) for k in ks]], True)

def sweep(p, pts, prof, ups, col=None, caps=True):
    """一个截面顺着线扫：prof 是 (横, 竖) 的一圈点，逐点可缩放 pts=[(点, 缩放)]"""
    n = len(prof); V = []; c = []
    for i, (q, k) in enumerate(pts):
        a = pts[max(i - 1, 0)][0]; b = pts[min(i + 1, len(pts) - 1)][0]; t = b - a; t /= np.linalg.norm(t); up = np.asarray(ups[i] if isinstance(ups, list) else ups, float); s_ = np.cross(t, up); s_ /= np.linalg.norm(s_); u_ = np.cross(s_, t)
        V += [q + s_ * x * k + u_ * y * k for x, y in prof]; c.append(q)
    F = [(i * n + a, i * n + (a + 1) % n, (i + 1) * n + (a + 1) % n, (i + 1) * n + a) for i in range(len(pts) - 1) for a in range(n)]
    if caps: F += [tuple(range(n)), tuple(range((len(pts) - 1) * n, len(pts) * n))]
    V = np.array(V)
    for i, f in enumerate(F):
        q = V[list(f)]; nn = np.cross(q[1] - q[0], q[2] - q[0]); seg = min(len(c) - 2, i // n) if i < (len(c) - 1) * n else (0 if i == (len(c) - 1) * n else len(c) - 2)
        cen = (c[seg] + c[seg + 1]) / 2 + np.asarray(ups[seg] if isinstance(ups, list) else ups, float) * np.mean([y for _, y in prof]) * pts[seg][1]
        if np.dot(nn, q.mean(axis=0) - cen) < 0: F[i] = tuple(reversed(f))
    p.emit(V, F, [[(0, 0)] * len(f) for f in F], False, col=col or (0, 0, rng.random()))

RIDGE = [(-0.10, -0.03), (0.10, -0.03), (0.10, 0.045), (0.062, 0.055), (0.062, 0.15), (0.085, 0.165), (0.07, 0.215), (0.0, 0.24), (-0.07, 0.215), (-0.085, 0.165), (-0.062, 0.15), (-0.062, 0.055), (-0.10, 0.045)]

def tip(q0, t0, sx, sz, L, th1, k0=0.95, k1=0.10, n=11, pw=1.15):
    """戗角的尖：从 q0 顺着 t0 出去，一路弯到 th1 度，截面从 k0 收到 k1"""
    h = np.array([sx, 0, sz], float); h /= np.linalg.norm(h); th0 = math.atan2(t0[1], math.hypot(t0[0], t0[2])); th1 = math.radians(th1); q = np.array(q0, float); out = []
    for i in range(1, n + 1):
        s = i / n; th = th0 + (th1 - th0) * s ** pw; q = q + (h * math.cos(th) + np.array([0, math.sin(th), 0])) * (L / n); out.append((q.copy(), k0 + (k1 - k0) * s ** 0.85))
    return out

TIPL = {(1, -1, 1): 1.02, (1, -1, -1): 0.95, (1, 1, -1): 0.6, (2, -1, 1): 0.92, (2, 1, 1): 0.30, (2, -1, -1): 0.86, (2, 1, -1): 0.30}   # 每个角的尖有多长；上檐右前那个断了

def ridges(R):
    rd = part("ridge")
    for sx, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
        side = "front" if sz > 0 else "back"; ds = np.linspace(R.top + 0.02, R.W + 0.02, 22); pts = []
        for d in ds:
            q = R.P(side, sx * d, d); 
            if sx > 0 and not alive(R, q[0] - 0.25, q[2]): break
            pts.append((q + np.array([0, 0.015, 0]), 1.0))
        if len(pts) < 3: continue
        whole = len(pts) == len(ds)
        if whole:
            for i in range(len(pts)): pts[i] = (pts[i][0], 1.0 - 0.10 * sm(0.55, 1.0, i / (len(pts) - 1)))
            q0, q1 = pts[-3][0], pts[-1][0]; t = (q1 - q0) / np.linalg.norm(q1 - q0); Lt = TIPL.get((R.tier, sx, sz), 0.9); full = Lt > 0.5; ts = tip(q1, t, sx, sz, 0.98, Q.get("th", 70), 0.90, 0.11)
            pts += ts if full else ts[:4]
            if not full: snag(rd, ts[3][0] + np.array([0, 0.08, 0]), ts[3][0] - ts[2][0], 0.05, 4)
        sweep(rd, pts, RIDGE, (0, 1, 0))
        if not whole: rock(rd, pts[-1][0] + np.array([0.05 * sx, 0.06, 0.05 * sz]), (0.20, 0.17, 0.22), R=rot(ry=45, rz=-20 * sx), r=0.03, amp=0.02, n=3)
    if R.tier == 1:                                                                  # 上层墙脚的一圈脊
        t = R.top - 0.02; y = R.F(R.top)
        for a, b in (((-t, t), (t, t)), ((-t, -t), (t, -t)), ((-t, -t), (-t, t)), ((t, -t), (t, t))):
            A, B = np.array([a[0], y - 0.05, ZC + a[1]]), np.array([b[0], y - 0.05, ZC + b[1]])
            if a[0] > 0 and b[0] > 0: B = A + (B - A) * 0.42; 
            pr = [(-0.11, 0), (0.11, 0), (0.11, 0.07), (0.075, 0.08), (0.075, 0.20), (0.0, 0.235), (-0.075, 0.20), (-0.075, 0.08), (-0.11, 0.07)]
            sweep(rd, [(A + (B - A) * k + np.array([0, 0.01 * nz(k * 3, 0, a[0], 2.0), 0]), 1.0) for k in np.linspace(0, 1, 6)], pr, (0, 1, 0))

def finial():
    p = part("ridge"); y = UP.F(0.0) + UP.sag(0, ZC) - 0.10; R = rot(rz=Q.get("tilt", -3.0), rx=2)
    rows = [(0.34, 0.0), (0.34, 0.10), (0.27, 0.13), (0.24, 0.24), (0.30, 0.28), (0.30, 0.33), (0.20, 0.37), (0.15, 0.43), (0.21, 0.50), (0.255, 0.60), (0.235, 0.71), (0.16, 0.80), (0.085, 0.86), (0.075, 0.90), (0.105, 0.95), (0.09, 1.02), (0.035, 1.12), (0.012, 1.24)]
    n = 14; k = Q.get("fin", 0.86); V = []; o = np.array([0, y, ZC])
    for r, h in rows:
        for a in range(n):
            t = math.tau * a / n; rr = r * (0.95 if h > 0.25 else 1 / max(abs(math.cos(t)), abs(math.sin(t))) * 0.86); V.append(o + R @ (np.array([math.cos(t) * rr, h, math.sin(t) * rr]) * k))
    F = [(i * n + a, i * n + (a + 1) % n, (i + 1) * n + (a + 1) % n, (i + 1) * n + a) for i in range(len(rows) - 1) for a in range(n)] + [tuple(range((len(rows) - 1) * n, len(rows) * n))]
    p.emit(V, F, [[(0, 0)] * len(f) for f in F], True, centre=o + np.array([0, 0.5 * k, 0]), col=(0, 0, 0.5))

def rafters(R, inn):
    r = part("rafters"); h = 0.045
    for side in SIDES:
        n = int(2 * R.W / 0.235)
        for i in range(n + 1):
            e = -R.W + 0.06 + (2 * R.W - 0.12) * i / n; ae = abs(e)
            if ae <= inn: a = (e, inn - 0.05)
            else: k = min(1.0, (ae - inn) / (R.W - inn)) ** 1.5 * 0.80; dd = inn + (R.W - inn) * k; a = (math.copysign(dd, e), dd)
            pts = [R.P(side, a[0] + (e - a[0]) * t, a[1] + (R.W - 0.07 - a[1]) * t) - np.array([0, 0.045 + h, 0]) for t in np.linspace(0, 1, 5)]
            m = pts[2]; al = alive(R, m[0], m[2], 0.12) and alive(R, pts[-1][0], pts[-1][2], 0.12)
            if al: tube(r, pts, [h] * 5, n=6, rng=rng); continue
            u = rng.random()
            if R.tier == 2:
                if u < 0.86: tube(r, pts, [h] * 5, n=6, rng=rng)
                continue
            keep = (side == "front" and e > 0) or (side == "right" and e > Q.get("rk", -0.35))
            if keep and u < Q.get("bone", 0.84): tube(r, pts, [h] * 5, n=6, rng=rng); continue
            if ((side == "back" and e > 0) or (side == "right" and e < 0)) and ae > inn: continue                                  # 后右那根角梁掉了，搭在它上头的椽子也就没了
            if keep or (side == "right" and u < 0.55) or (side == "back" and 0 < e and u < 0.7):
                k = rng.uniform(0.30, 0.75); q = [R.P(side, a[0] + (e - a[0]) * t * k, a[1] + (R.W - 0.07 - a[1]) * t * k) - np.array([0, 0.045 + h + 0.05 * t * t * rng.random(), 0]) for t in np.linspace(0, 1, 5)]; tube(r, q, [h] * 5, n=6, rng=rng); snag(r, q[-1], q[-1] - q[-2], 0.03, 3)
        # 檐口的连檐木：顺着翘起来的檐边走
        run = []
        for t in np.linspace(-1, 1, 49):
            q = R.P(side, t * (R.W + 0.0), R.W + 0.0) - np.array([0, 0.075, 0])
            if alive(R, q[0], q[2], 0.18) or (R.tier == 1 and ((side == 'front' and t > 0) or (side == 'right' and t > Q.get('eb', 0.12)))) or R.tier == 2: run.append((q, 1.0))
            else:
                if len(run) > 2: sweep(r, run, [(-0.025, -0.045), (0.025, -0.045), (0.025, 0.045), (-0.025, 0.045)], (0, 1, 0))
                run = []
        if len(run) > 2: sweep(r, run, [(-0.025, -0.045), (0.025, -0.045), (0.025, 0.045), (-0.025, 0.045)], (0, 1, 0))

def ease(pts, lo, hi, k=6):
    q = [np.array(v, float) for v in pts]
    for _ in range(k):
        p_ = [v.copy() for v in q]
        for i in range(max(lo, 1), min(hi, len(q) - 1)): q[i] = p_[i] * 0.5 + (p_[i - 1] + p_[i + 1]) * 0.25
    return q

def corner_beams(R, inn):
    b = part("beams")
    for sx, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
        side = "front" if sz > 0 else "back"
        if R.tier == 1 and sx > 0 and sz < 0: continue                                # 右后那根掉了，在地上
        ds = np.linspace(inn - 0.12, R.W + 0.02, 9); pts = [R.P(side, sx * d, d) - np.array([0, 0.045 + 0.13, 0]) for d in ds]; bone = R.tier == 1 and sx > 0
        q1 = R.P(side, sx * (R.W + 0.02), R.W + 0.02) + np.array([0, 0.015, 0]); q0 = R.P(side, sx * (R.W - 0.12), R.W - 0.12) + np.array([0, 0.015, 0]); t = (q1 - q0) / np.linalg.norm(q1 - q0); Lt = TIPL.get((R.tier, sx, sz), 0.9)
        ts = tip(q1, t, sx, sz, 0.98 if not bone else 1.02, Q.get("th", 70), 1.0, 0.0, 11); m = 11 if bone else (9 if Lt > 0.5 else 1); hz = np.array([sx, 0, sz]) / math.sqrt(2); P2, W2, H2 = [], [], []
        for i in range(m):
            sn = (i + 1) / 11; tg = ts[min(i + 1, 10)][0] - ts[max(i - 1, 0)][0]; tg /= np.linalg.norm(tg); dn = hz * tg[1] - np.array([0, float(np.dot(tg, hz)), 0]); hh = 0.25 * (1 - sn) ** 0.75 + 0.03; off = 0.165 * (1 - sn) ** 1.1
            P2.append(ts[i][0] + dn * off); W2.append(0.15 - 0.105 * sn); H2.append(hh)
        if not bone and Lt < 0.5: dr = P2[0] - pts[-1]; dr /= np.linalg.norm(dr); P2 += [P2[0] + dr * 0.09 - np.array([0, 0.045, 0]), P2[0] + dr * 0.17 - np.array([0, 0.075, 0])]; W2 += [0.11, 0.05]; H2 += [0.15, 0.05]
        timber(b, ease(pts + P2, 6, 15), [0.15] * 9 + W2, ([0.24] * 9 + H2) if not bone else [0.24] * 8 + [0.238] + [v * 0.94 for v in H2], (sz, 0, -sx), c=0.012)
        if not bone and Lt < 0.5: snag(b, P2[-1], P2[-1] - pts[-1], 0.07, 5)

def column_round(p, x, z, y0, y1, r):
    ys = np.linspace(y0, y1, 7); tube(p, [np.array([x + 0.006 * nz(x, y, z, 1.0), y, z]) for y in ys], [r * (1.03 - 0.10 * ((y - y0) / (y1 - y0)) ** 2) for y in ys], n=14, rng=rng)

def stone_post(x, z, y1, lean=(0, 0), broken=False):
    st = part("block"); rock(st, (x, PLAT + 0.05, z), (0.62, 0.12, 0.62), r=0.03, tone=0.85); rock(st, (x, PLAT + 0.17, z), (0.50, 0.16, 0.50), r=0.07, amp=0.01, tone=0.8)
    y0 = PLAT + 0.24; n = 9; w = 0.30; V = []; ks = np.linspace(0, 1, n); c = 0.045
    for i, k in enumerate(ks):
        y = y0 + (y1 - y0) * k; h = w / 2 * (1.03 - 0.07 * k); o = np.array([x + lean[0] * (y - y0), 0, z + lean[1] * (y - y0)])
        for (a, b_) in ((h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c), (-h + c, -h), (h - c, -h), (h, -h + c)):
            e = 0.006 * nz(a * 9 + x, y, b_ * 9 + z, 2.2, 3.0) - (0.05 * max(0, nz(x + a, y, z + b_, 2.6, 6.0) - 0.32)); yy = y + (0.13 * nz(a * 7, 1.7, b_ * 7, 1.0, x) - 0.35 * (a / h) * 0.2 if broken and i == n - 1 else 0)
            V.append(o + np.array([a * (1 + e * 4), yy, b_ * (1 + e * 4)]))
    F = [(i * 8 + a, i * 8 + (a + 1) % 8, (i + 1) * 8 + (a + 1) % 8, (i + 1) * 8 + a) for i in range(n - 1) for a in range(8)] + [tuple(range((n - 1) * 8, n * 8))]
    st.emit(V, F, [[(0, 0)] * len(f) for f in F], False, centre=(x + lean[0], (y0 + y1) / 2, z), col=(0.9, 0, 0))

def frame():
    col, b, st = part("columns"), part("beams"), part("block"); zf, zb = ZC + C, ZC - C; EY = LO.F(C) - 0.30           # 檐檩的高
    top = EY - 0.10
    stone_post(-C, zf, top, (0.004, 0)); stone_post(C, zf, top, (0.012, 0.006)); stone_post(-C, zb, top); stone_post(C, zb, top, (0.004, -0.004))
    # 石柱中间的枋：上下两道，中间几根短柱；右边那一面的都掉了
    L1, L2 = Q.get("L1", 2.88), top - 0.10
    def pair(A, B, k0=0.0, k1=1.0):
        A, B = np.array(A, float), np.array(B, float); N = (0, 0, 1) if abs(B[0] - A[0]) > 0.5 else (1, 0, 0)
        for y, h, w in ((L1, 0.27, 0.13), (L2, 0.20, 0.13)):
            timber(b, [A + (B - A) * t + np.array([0, y - 0.018 * math.sin(math.pi * t), 0]) for t in np.linspace(k0, k1, 8)], w, h, N, c=0.02, wav=0.005)
        for t in np.linspace(0.14, 0.86, 5):
            if k0 < t < k1: q = A + (B - A) * t; timber(b, [q + np.array([0, L1 + 0.12, 0]), q + np.array([0, L2 - 0.08, 0])], 0.07, 0.09, N, c=0.012)
    pair((-C, 0, zf), (C, 0, zf)); pair((-C, 0, zb), (-C, 0, zf)); pair((-C, 0, zb), (C, 0, zb), 0.0, 0.70); snag(b, (-C + 2 * C * 0.70, L1, zb), (1, -0.1, 0), 0.09, 6); pair((C, 0, zf), (C, 0, zb), 0.0, 0.46); snag(b, (C, L1, zf - 2 * C * 0.46), (0, -0.1, -1), 0.09, 6)
    # 檐檩（圆的），压在柱头上
    for A, B in (((-C - 0.35, zf), (C + 0.40, zf)), ((-C, zb - 0.35), (-C, zf + 0.35)), ((-C - 0.35, zb), (0.9, zb)), ((C, zf + 0.35), (C, zf - 2.75))):
        A3, B3 = np.array([A[0], EY, A[1]]), np.array([B[0], EY, B[1]]); tube(b, [A3 + (B3 - A3) * t for t in np.linspace(0, 1, 6)], 0.105, n=10, rng=rng)
    # 雀替：柱子和枋夹角里的一片弯木，把方口子收圆
    def que(x, z, dx, dz, L=0.70, H=0.36):
        n = 9; V = []; y = L1 - 0.135; e = np.array([dx, 0, dz], float); s_ = np.array([-dz, 0, dx], float) * 0.035
        up = [e * (0.15 + L * k) for k in np.linspace(0, 1, n)]; lo = [e * (0.15 + L * k) + np.array([0, -H * (1 - k) ** 1.7 - 0.045 * (1 - 0.6 * k) + 0.018 * math.sin(k * 9.4), 0]) for k in np.linspace(0, 1, n)]
        o = np.array([x, y, z])
        for sd in (1, -1): V += [o + q + s_ * sd for q in up] + [o + q + s_ * sd for q in lo]
        m = 2 * n; F = []
        for i in range(n - 1): F += [(i, i + 1, n + i + 1, n + i), (m + i, m + i + 1, m + n + i + 1, m + n + i), (n + i, n + i + 1, m + n + i + 1, m + n + i)]
        F += [(0, n, m + n, m), (n - 1, 2 * n - 1, m + 2 * n - 1, m + n - 1)]
        cen = o + e * (0.15 + L * 0.35) + np.array([0, -0.10, 0]); p = part("beams"); p.emit(V, F, [[(float(np.dot(V[k], e)), float(V[k][1])) for k in f] for f in F], False, centre=cen)
    for x, z, dx, dz in ((-C, zf, 1, 0), (C, zf, -1, 0), (-C, zb, 1, 0), (-C, zf, 0, -1), (-C, zb, 0, 1)): que(x, z, dx, dz)
    # 里圈四根木柱，一直顶到上檐
    TY = UP.F(c_) - 0.28
    for x in (-c_, c_):
        for z in (ZC - c_, ZC + c_):
            rock(st, (x, PLAT + 0.09, z), (0.50, 0.20, 0.50), r=0.09, amp=0.012, tone=0.8); column_round(col, x, z, PLAT + 0.17, TY - 0.10, 0.155)
    a = c_ + 0.28
    for y, h, w in ((TY - 0.24, 0.24, 0.13), (LO.F(1.72) - 0.22, 0.24, 0.13)):
        for s in (-1, 1): timber(b, [np.array([t, y, ZC + s * c_]) for t in np.linspace(-a, a, 7)], w, h, (0, 0, 1), c=0.02); timber(b, [np.array([s * c_, y + 0.02, ZC + t]) for t in np.linspace(-a, a, 7)], w, h, (1, 0, 0), c=0.02)
    for s in (-1, 1):
        tube(b, [np.array([t, TY, ZC + s * c_]) for t in np.linspace(-a, a, 5)], 0.10, n=10, rng=rng); tube(b, [np.array([s * c_, TY, ZC + t]) for t in np.linspace(-a, a, 5)], 0.10, n=10, rng=rng)
    # 从角上石柱斜着穿到里柱的梁
    for sx, sz in ((-1, 1), (1, 1), (-1, -1)): timber(b, [np.array([sx * (c_ + (C - c_) * t), 3.05, ZC + sz * (c_ + (C - c_) * t)]) for t in np.linspace(-0.15, 1.05, 6)], 0.13, 0.24, (sz, 0, -sx), c=0.02)
    # 上檐两层枋子当中的一格格
    ya, yb = LO.F(1.72) + 0.0, TY - 0.36
    for s, t, dx in ((1, -0.98, 0.0), (1, -0.30, 0.0), (1, 0.86, 0.10), (-1, -0.62, 0.0), (-1, 0.40, 0.0)): timber(b, [np.array([t, ya, ZC + s * c_]), np.array([t + dx, yb, ZC + s * c_])], 0.055, 0.06, (0, 0, 1), c=0.008)

BX, BF, BB = 3.42, ZC + 3.36, ZC - 3.42
def base():
    pl, pv, sp = part("platform"), part("paving"), part("steps")
    def course(a, b, y0, y1, th, out, lo, hi, n, skip=()):
        """沿一条边码一皮石头。a→b 是边线，out 是朝外的方向"""
        a, b, out = np.array(a, float), np.array(b, float), np.array(out, float); L = np.linalg.norm(b - a); t = (b - a) / L; x = 0.0; k = 0
        while x < L - 0.05:
            l = min(rng.uniform(lo, hi), L - x); l = L - x if L - x - l < lo * 0.6 else l; m = a + t * (x + l / 2) - out * (th / 2 - rng.uniform(-0.008, 0.012)); ry = math.degrees(math.atan2(-t[2], t[0]))
            if k not in skip: rock(pl, (m[0], (y0 + y1) / 2 + rng.uniform(-0.006, 0.006), m[2]), (l - 0.008, y1 - y0 - 0.006, th), R=rot(rng.uniform(-0.6, 0.6), ry + rng.uniform(-0.4, 0.4), rng.uniform(-0.5, 0.5)), r=0.018, amp=0.007, n=n, tone=1e-6)
            x += l; k += 1
    for a, b, out, n in (((-BX, 0, BF), (BX, 0, BF), (0, 0, 1), 5), ((-BX, 0, BB), (-BX, 0, BF), (-1, 0, 0), 4), ((BX, 0, BB), (BX, 0, BF), (1, 0, 0), 4), ((-BX, 0, BB), (BX, 0, BB), (0, 0, -1), 3)):
        o = np.array(out, float) * 0.07; course(np.array(a) + o, np.array(b) + o, -0.09, 0.055, 0.34, out, 0.8, 1.5, n); course(a, b, 0.05, 0.31, 0.30, out, 0.7, 1.35, n); o = np.array(out, float) * 0.03; course(np.array(a) + o, np.array(b) + o, 0.30, PLAT, 0.46, out, 1.0, 1.75, n)
    m = 26; G = {}
    for i in range(m + 1):
        for k in range(m + 1): x = -BX + 0.36 + (2 * BX - 0.72) * i / m; z = BB + 0.36 + (BF - BB - 0.72) * k / m; G[i, k] = np.array([x, PLAT - 0.012 + 0.007 * nz(x, 0, z, 1.4, 3.0), z])
    for i in range(m):
        for k in range(m): ks = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)); pv.emit([G[q] for q in ks], [(0, 1, 2, 3)], [[(G[q][0], G[q][2]) for q in ks]], True, col=(0, 0, 0))
    for y0, y1, z1 in ((-0.05, 0.150, BF + 0.62), (0.13, 0.300, BF + 0.31)):
        x = -1.22
        while x < 1.2: l = min(rng.uniform(0.8, 1.35), 1.22 - x); l = 1.22 - x if 1.22 - x - l < 0.5 else l; rock(sp, (x + l / 2, (y0 + y1) / 2 + rng.uniform(-0.008, 0.004), (BF - 0.02 + z1) / 2), (l - 0.008, y1 - y0, z1 - BF + 0.02), R=rot(rng.uniform(-0.8, 0.8), rng.uniform(-0.6, 0.6), rng.uniform(-0.8, 0.8)), r=0.022, amp=0.012, n=5, tone=1e-6); x += l
    for s in (-1, 1): rock(sp, (s * 1.37, 0.20, BF + 0.33), (0.27, 0.15, 0.86), R=rot(rx=math.degrees(math.atan2(0.45, 0.74))), r=0.022, amp=0.010, n=5, tone=1e-6); rock(sp, (s * 1.37, 0.05, BF + 0.30), (0.25, 0.26, 0.56), r=0.02, amp=0.008, n=4, tone=1e-6)

def ceiling():
    y = LO.F(1.72) - 0.10; box(part("iron"), (0, y + 0.03, ZC), (2 * c_ + 0.10, 0.03, 2 * c_ + 0.10)); u = part("roof_under"); n = 8
    for i in range(n):
        for k in range(n):
            x0, x1, z0, z1 = (-c_ + 2 * c_ * i / n, -c_ + 2 * c_ * (i + 1) / n, ZC - c_ + 2 * c_ * k / n, ZC - c_ + 2 * c_ * (k + 1) / n); u.emit([np.array(q) for q in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))], [(0, 1, 2, 3)], [[(z0, x0), (z0, x1), (z1, x1), (z1, x0)]], True)
    for t in np.linspace(-c_, c_, 7)[1:-1]: timber(part("beams"), [np.array([t, y - 0.05, ZC - c_]), np.array([t, y - 0.05, ZC + c_])], 0.06, 0.09, (1, 0, 0), c=0.01); timber(part("beams"), [np.array([-c_, y - 0.05, ZC + t]), np.array([c_, y - 0.05, ZC + t])], 0.06, 0.09, (0, 0, 1), c=0.01)

def bench():
    st = part("block"); zb = ZC - C + 0.05
    for x0, x1, dn in ((-C + 0.45, -0.95, 0), (0.75, C - 0.55, 1)):
        for x in ((x0 + 0.22, x1 - 0.22) if not dn else (x0 + 0.22,)): rock(st, (x, PLAT + 0.17, zb), (0.17, 0.36, 0.34), r=0.03, tone=0.8)
        rock(st, ((x0 + x1) / 2, PLAT + (0.40 if not dn else 0.235), zb), (x1 - x0, 0.10, 0.42), R=rot(rz=0 if not dn else -11.5), r=0.025, amp=0.008, tone=0.95)

def ground(x, z): return PLAT if abs(x) < BX and BB < z < BF else 0.0
def fall():
    st, b, deb, tl, raf = part("block"), part("beams"), part("ground"), part("tiles"), part("rafters")
    hx, hz = Q.get("hx", 4.05), Q.get("hz", -2.75)
    def heap(x, z): return max(ground(x, z), Q.get("hh", 0.74) * max(0.0, 1 - math.hypot((x - hx) / 2.0, (z - hz) / 1.75) ** 1.7) * (0.80 + 0.45 * nz(x, 0, z, 1.7, 20.0)) + 0.04 * nz(x, 0, z, 5.0, 23.0))
    n = 30; G = {}
    for i in range(n + 1):
        for k in range(n + 1): x = 2.75 + 4.0 * i / n; z = -4.55 + 4.25 * k / n; G[i, k] = np.array([x, heap(x, z), z])
    for i in range(n):
        for k in range(n):
            ks = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)); q = [G[u] for u in ks]
            if max(v[1] - ground(v[0], v[2]) for v in q) < 0.012: continue
            deb.emit([v - np.array([0, 0.015 if v[1] - ground(v[0], v[2]) < 0.012 else 0, 0]) for v in q], [(0, 1, 2, 3)], [[(v[0], v[2]) for v in q]], True)
    # 右边那面的枋：前头还架在石柱上，后头落了地
    A, B = np.array([C + 0.04, LO.F(C) - 0.45, ZC + C - 0.12]), np.array([Q.get("fx", 4.95), 0.34, ZC + 0.35])
    if not Q.get('lean', 1): timber(b, [A + (B - A) * t + np.array([0, -0.05 * math.sin(3.1 * t), 0]) for t in np.linspace(-0.05, 1, 8)], 0.15, 0.24, (0.4, 0.2, 1), c=0.025, wav=0.008); snag(b, B, B - A, 0.09, 6)
    # 掉下来的那只翘角：角梁、扇面一样排开的椽子、一截连檐，照上头那只原样挪下来，歪着趴下
    R = LO; Pc = R.P("back", R.W, R.W); H = np.array([1, 0, -1]) / math.sqrt(2); U = np.array([0, 1.0, 0]); S = np.cross(U, H); ph, pt, rl = (math.radians(Q.get(k, v)) for k, v in (("ph", -12), ("pt", -38), ("rl", -42)))
    H2 = np.array([math.cos(ph) * math.cos(pt), math.sin(pt), math.sin(ph) * math.cos(pt)]); S2 = np.cross(U, H2); S2 /= np.linalg.norm(S2); U2 = np.cross(H2, S2); S3 = S2 * math.cos(rl) + U2 * math.sin(rl); U3 = np.cross(H2, S3); Po = np.array([Q.get("wx", 5.28), Q.get("wy", 0.56), Q.get("wz", -2.2)])
    M = np.outer(H2, H) + np.outer(U3, U) + np.outer(S3, S); T = lambda p: Po + M @ (np.asarray(p, float) - Pc)
    ds = np.linspace(R.W - Q.get("wl", 2.45), R.W + 0.02, 8); pts = [R.P("back", d, d) - np.array([0, 0.175, 0]) for d in ds]; q1 = R.P("back", R.W + 0.02, R.W + 0.02); q0 = R.P("back", R.W - 0.12, R.W - 0.12); t = (q1 - q0) / np.linalg.norm(q1 - q0); ts = tip(q1, t, 1, -1, 1.02, 70, 1, 0, 11)
    P2 = [ts[i][0] - np.array([0, 0.10 * (1 - (i + 1) / 11), 0]) for i in range(11)]
    timber(b, [T(q) for q in ease(pts + P2, 5, 14)], [0.15] * 8 + [0.15 - 0.105 * (i + 1) / 11 for i in range(11)], [0.24] * 8 + [0.25 * (1 - (i + 1) / 11) ** 0.75 + 0.03 for i in range(11)], S3 * 0.97 + U3 * 0.24, c=0.012); snag(b, T(pts[0]), T(pts[0]) - T(pts[1]), 0.08, 6)
    for side, sg in (("back", 1), ("right", -1)):
        for i in range(9):
            ae = R.W - 0.10 - 0.225 * i; k = ((ae - 1.6) / (R.W - 1.6)) ** 1.5 * 0.80; dd = 1.6 + (R.W - 1.6) * k
            if rng.random() < 0.16: continue
            cut = 1.0 if rng.random() < 0.62 else rng.uniform(0.4, 0.8); st0 = 0.0 if dd > R.W - Q.get("wl", 2.45) else (R.W - Q.get("wl", 2.45) - dd) / (R.W - dd) * 0.8; q = [T(R.P(side, sg * (dd + (ae - dd) * u), dd + (R.W - 0.07 - dd) * u) - np.array([0, 0.09, 0])) for u in np.linspace(st0, st0 + (1 - st0) * cut, 5)]
            q = [q[0] + (q[-1] - q[0]) * u + np.array([0, 0, 0]) for u in np.linspace(0, 1, 13)] if False else q; f = [v[1] > ground(v[0], v[2]) - 0.04 for v in q]
            if not f[0] and not f[-1]: continue
            if not all(f): k_ = f.index(False) if f[0] else 0; q = q[:max(k_, 2)] if f[0] else q[f.index(True):]; 
            if len(q) < 2: continue
            tube(raf, q, [0.045] * len(q), n=6, rng=rng)
            if cut < 1: snag(raf, q[-1], q[-1] - q[-2], 0.03, 3)
        run = [(T(R.P(side, sg * u * R.W, R.W) - np.array([0, 0.075, 0])), 1.0) for u in np.linspace(0.62 if side == "back" else 0.74, 1, 12)]; sweep(raf, run, [(-0.025, -0.045), (0.025, -0.045), (0.025, 0.045), (-0.025, 0.045)], tuple(U3))
    for (x0, z0, x1, z1, ov) in ((4.2, -2.6, 3.0, -1.35, 0.3), (4.4, -3.0, 5.7, -3.9, 0.5), (4.7, -2.7, 6.0, -2.75, 0.6), (3.7, -3.2, 3.1, -4.4, 0.4)):
        q = np.array([x0, heap(x0, z0) + 0.09, z0]); e = np.array([x1, heap(x1, z1) + 0.05, z1]); d = (q - e) / np.linalg.norm(q - e); q = q + d * ov; tube(raf, [e, (e + q) / 2 - np.array([0, 0.012, 0]), q], 0.047, n=6, rng=rng); snag(raf, q, d, 0.03, 3)
    # 瓦：整的、半的，一片搭一片往外滑
    for i in range(int(Q.get("nt", 230))):
        an = rng.uniform(0, math.tau); rr = rng.uniform(0, 1) ** 0.6; x, z = hx + 0.35 + math.cos(an) * rr * 2.1, hz + 0.45 + math.sin(an) * rr * 1.75
        if z > -0.45: z = -0.45 - rng.uniform(0, 0.5)
        if x < 2.95: x += 1.2
        y = heap(x, z) + 0.035 + rng.uniform(0, 0.05); L = rng.uniform(0.12, 0.28); r = 0.062; Rm = rot(rx=rng.gauss(12, 16), ry=rng.uniform(0, 360), rz=rng.gauss(0, 16)); up = rng.random() < 0.6; V = []
        for zz in (-L / 2, L / 2):
            for a in np.linspace(0, math.pi, 5): V.append(np.array([x, y, z]) + Rm @ np.array([math.cos(a) * r * (1 if up else 1.5), (math.sin(a) * r - r * 0.5) * (1 if up else -0.6), zz]))
        F = [(a, a + 1, a + 6, a + 5) for a in range(4)]
        for f in list(F): F.append(tuple(reversed(f)))
        tl.emit(V, F, [[(0, 0)] * 4 for _ in F], True, col=(0, 0, rng.random()))
    # 台基右前角压松了的两块
    for (x, y, z, sx, sy, sz, ry, rz) in ((3.95, 0.12, -0.62, 1.0, 0.24, 0.30, 16, 5), (5.05, 0.07, -0.55, 0.42, 0.22, 0.34, -28, 9)): rock(st, (x, y, z), (sx, sy, sz), R=rot(rng.uniform(-9, 9), ry, rz), r=0.04, amp=0.02)

WEED = []
def grass():
    """瓦缝里、台基脚下长的草：只记在哪、多大，摆的是房间里现成的草，跟着风动"""
    for R, side, x, d, m, sz in ((LO, "front", -2.25, 2.25, 4, 0.85), (LO, "front", -3.05, 3.05, 2, 0.55), (LO, "front", -1.72, 1.74, 3, 0.8), (LO, "front", 0.9, 1.76, 2, 0.55), (UP, "front", -1.35, 1.35, 3, 0.8), (UP, "front", -2.15, 2.15, 1, 0.5), (UP, "front", 0.62, 0.62, 2, 0.6), (UP, "front", 1.55, 1.55, 3, 0.75), (UP, "front", -0.20, 0.24, 2, 0.5), (LO, "front", -1.1, 3.72, 1, 0.45), (UP, "front", 0.4, 2.45, 1, 0.45), (LO, "back", -2.6, 2.6, 2, 0.7)):
        q = R.P(side, x, d, 0.02 if abs(abs(x) - d) > 0.05 else 0.20)
        for _ in range(m): WEED.append([round(float(v), 3) for v in (q[0] + rng.gauss(0, 0.13), q[1] - 0.03, q[2] + rng.gauss(0, 0.05))] + [round(sz * rng.uniform(0.6, 1.2), 2)])
    land = lambda z: 0.02 + 0.03 * min(-1.0 - z, 5.0)
    for _ in range(46): x = -BX - 0.12 - abs(rng.gauss(0, 0.85)); z = rng.uniform(-7.2, -1.1); WEED.append([round(x, 3), round(land(z) - 0.03, 3), round(z, 3), round(rng.uniform(0.6, 1.25), 2)])
    for _ in range(26):
        x = rng.uniform(-BX - 0.2, 6.6)
        if abs(x) > 1.62: WEED.append([round(x, 3), 0.0, round(BF + rng.uniform(0.08, 0.20), 3), round(rng.uniform(0.4, 0.85), 2)])
    for _ in range(22): x = rng.uniform(5.2, 7.2); z = rng.uniform(-6.5, -1.2); WEED.append([round(x, 3), round(land(z) - 0.03, 3), round(z, 3), round(rng.uniform(0.6, 1.2), 2)])

def soil():
    """旧台基拿掉以后地上缺的那一块，照荒地原来的高低补上"""
    g = part("ground"); G = {}; nx, nz_ = 40, 22
    for i in range(nx + 1):
        for k in range(nz_ + 1): x = -5.8 + 11.6 * i / nx; z = -7.4 + 6.0 * k / nz_; G[i, k] = np.array([x, 0.02 + 0.03 * min(max(-1.0 - z, 0), 5.0) + 0.035 * nz(x, 0, z, 0.9, 3.0) - 0.01, z])
    for i in range(nx):
        for k in range(nz_): ks = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)); g.emit([G[q] for q in ks], [(0, 1, 2, 3)], [[(G[q][0], G[q][2]) for q in ks]], True, col=(0, 0, 0))

for R, inn in ((LO, 1.60), (UP, 0.25)): tiles(R); deck(R); ridges(R); rafters(R, inn); corner_beams(R, inn if R is LO else 0.4)
finial(); frame(); ceiling(); base(); soil(); bench(); fall(); grass(); json.dump(WEED, open(OUT.replace('.glb', '.weeds.json'), 'w'))
tube(part("cord"), [np.array([0.0, 3.2, -3.2]), np.array([0.0, 4.68, -3.2])], 0.012, n=5)
bpy.ops.wm.read_factory_settings(use_empty=True)
geo.finish(bpy)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_materials="PLACEHOLDER", export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True)
print("好了", OUT)
