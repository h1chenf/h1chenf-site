# 路上的集市亭：石台上四角石柱、当中两根橡木柱，弯撑木对着撑成尖拱，石板大尖顶，右前角塌了。cross.py 出到.glb [种子]
# 坐标照残石古亭：台面 y=0.45，x -5.3..5.3，z -6.7..-0.95。构造照真的集市亭（Castle Combe、Dunster），花纹和宗教东西一样不要。
import sys, math, random
import numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from geo import part, box, tube, rot
from mathutils import noise as mn, Vector
OUT = sys.argv[1]
rng = random.Random(23)
PLAT = 0.45
import os, json
Q = json.loads(os.environ.get("Q", "{}"))
D = Q.get('D', 2.65); ZR, LX = -0.90 - D, Q.get("LX", 5.25)               # 脊在哪、半个进深、半个面宽（量到檐口）
EAVE = Q.get('EAVE', 3.35)                                  # 檐口离地
ZF_, ZB_ = -1.50, ZR - D + 0.60                      # 前后两排柱子
XC, XM = LX - 0.75, Q.get("XM", 1.50)                          # 角上的石柱、当中的木柱
PT, PB = 3.49, 3.21                          # 檐梁的顶和底
SP, AP = 1.95, 3.20                          # 尖拱从哪儿起、尖在哪儿


def nz(x, y, z, s=1.0, o=0.0): return mn.noise(Vector((x * s + o, y * s + 3.1 * o, z * s - o)))
def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


# ---------------- 屋顶的面 ----------------
_S = np.linspace(-0.6, D + 0.2, 400)
E0, F0, F1 = Q.get('E0', 0.62), Q.get('F0', 0.35), Q.get('F1', 1.25)
_M = np.array([E0 + (Q.get("M", 1.56) - E0) * sm(F0, F1, s) for s in _S])            # 檐口平一点往外撇，往上陡
_Y = np.concatenate([[0], np.cumsum((_M[1:] + _M[:-1]) / 2 * np.diff(_S))]); _Y -= np.interp(0.0, _S, _Y)
def prof(s): return float(np.interp(s, _S, _Y))

def run(x, z): return min(D - abs(z - ZR), LX - abs(x))

def droop(x, z):
    """屋顶老了怎么往下沉：脊当中软下去，右前角没了柱子，整片往那边栽"""
    t = max(0.0, run(x, z)) / D
    y = -0.17 * math.exp(-((x - 0.9) / 1.7) ** 2) * t
    y -= 0.34 * sm(0.6, LX, x) ** 1.2 * (0.35 + 0.65 * sm(ZR - 1.5, ZR + D, z))
    y += 0.035 * math.cos((x + 0.1) * (math.pi / XM)) * (1 - t) * (1 if x < 1.6 else 0)      # 檐梁在两根柱子当中压弯了一点
    return y + 0.03 * nz(x, 0, z, 0.6, 3.0)

def P(x, z, up=0.0, s=None):
    y = EAVE + prof(run(x, z) if s is None else s) + droop(x, z)
    if up == 0.0: return np.array([x, y, z])
    return np.array([x, y, z]) + normal(x, z) * up

def normal(x, z):
    e = 0.05
    # 用坡面自己的方向，不跨戗脊
    if D - abs(z - ZR) < LX - abs(x): d = np.array([0.0, 1.0, math.copysign(slope(D - abs(z - ZR)), z - ZR)])
    else: d = np.array([math.copysign(slope(LX - abs(x)), x), 1.0, 0.0])
    return d / np.linalg.norm(d)
def slope(s): return float(np.interp(s, _S, _M))

PYRA = LX - D < 0.3
def alive(x, z):
    if PYRA:
        h = max(0.0, run(x, z)) / D
        if z > ZR - 0.25 * (x > 0): return x < Q.get('A0', 2.05) - Q.get('A1', 1.15) * h ** 0.8 + Q.get('AN', 0.75) * nz(x * 0.6, 0, z, 0.95, Q.get('AO', 11.0)) + 0.22 * nz(x, 0, z, 3.1, 4.0)
        if x < Q.get('R0', 2.0) - Q.get('A1', 1.15) * h + 0.55 * nz(x, 0, z, 1.1, 5.0): return True
        return h < 0.5 and nz(x, 0, z, 0.9, 17.0) > Q.get('PATCH', 0.16)                       # 后头还挂着一两块没掉的
    if x > 0.0 and z > ZR - 0.35:                                                    # 右前角塌了，断口斜着，参差
        g = (Q.get('BX', 3.0) * (x - Q.get('B0', 2.35)) + Q.get('BZ', 2.6) * (z - (ZR + D))) / 3.97
        if g > 0.34 * nz(x, 0, z, 1.2, 11.0): return False
    if ((x - (LX - 2.35)) / 0.95) ** 2 + ((z - (ZR - D * 0.5)) / 0.6) ** 2 < 1.0 + 0.4 * nz(x, 0, z, 2.0, 8.0): return False     # 后坡一个洞，冷光从这儿漏进来
    return True
def edge_dist(x, z):
    """离断口多远（粗算）"""
    for r in (0.25, 0.5, 0.8):
        for a in range(8):
            if not alive(x + r * math.cos(a * 0.785), min(ZR + D, z + r * math.sin(a * 0.785))): return r
    return 9.0

# 四面坡：把 (u, s) 换成 (x, z)；s 从檐口往里量
SIDES = {"front": lambda u, s: (u, ZR + D - s), "back": lambda u, s: (u, ZR - D + s), "right": lambda u, s: (LX - s, ZR + u), "left": lambda u, s: (-LX + s, ZR + u)}
HALF = {"front": LX, "back": LX, "right": D, "left": D}

def surf(side, u, s, off):
    x, z = SIDES[side](u, s)
    m = slope(s); y = EAVE + prof(s) + droop(x, z)
    n = {"front": (0, 1, m), "back": (0, 1, -m), "right": (m, 1, 0), "left": (-m, 1, 0)}[side]
    n = np.array(n, float); n /= np.linalg.norm(n)
    return np.array([x, y, z]) + n * off

def slate(p, side, poly, lo, hi, th, tone, under=False):
    """一片石板：poly 是 (u, s) 多边形；lo、hi 是下沿、上沿离屋面多高"""
    s0 = min(q[1] for q in poly); s1 = max(q[1] for q in poly)
    T = [surf(side, u, s, lo + (hi - lo) * (s - s0) / (s1 - s0 + 1e-6)) for u, s in poly]
    B = [surf(side, u, s, lo + (hi - lo) * (s - s0) / (s1 - s0 + 1e-6) - th) for u, s in poly]
    n = len(poly); V = T + B
    F = [tuple(range(n))] + ([tuple(range(2 * n - 1, n - 1, -1))] if under else [])
    for k in range(n):
        k2 = (k + 1) % n
        if poly[k][1] > s1 - 1e-4 and poly[k2][1] > s1 - 1e-4: continue          # 上沿压在别的底下，不画
        F.append((k, k2, n + k2, n + k))
    p.emit(V, F, [[(0, 0)] * len(f) for f in F], False, centre=np.mean(np.array(V), axis=0), col=(tone, 0, 0))


def build_slates():
    p = part("wtiles"); rid = part("wtiles"); lost = []
    for side in ("front", "left", "right", "back"):
        s = -0.03; k = 0
        while s < D - 0.05:
            t = max(0.0, s) / D
            e = 0.47 - 0.25 * t                                                   # 露出来多长（顺着坡）：檐口大，往脊上越来越小
            ds = e / math.sqrt(1 + slope(s) ** 2); s1 = min(D + 0.02, s + ds)
            lap = 0.16 / math.sqrt(1 + slope(s1) ** 2)
            hw0 = HALF[side] - max(0.0, s); w0 = 0.62 - 0.32 * t
            u = -hw0 - (0.05 if s < 0 else 0.0)
            while u < hw0 - 0.02:
                w = w0 * rng.uniform(0.6, 1.45); u2 = min(hw0 + (0.05 if s < 0 else 0), u + w)
                if hw0 - u2 < 0.14: u2 = hw0 + (0.05 if s < 0 else 0)
                uc, sc = (u + u2) / 2, s + ds * 0.5
                x, z = SIDES[side](uc, sc)
                ok = alive(x, z); d = edge_dist(x, z) if side in ("front", "right") and x > 0.5 else 9.0
                if ok and not (d < 0.45 and rng.random() < 0.34) and not (d > 1 and rng.random() < 0.012):
                    st = min(D + 0.03, s1 + lap); hw1 = max(0.0, HALF[side] - st)
                    g = 0.006 + rng.uniform(0, 0.008)
                    a0, b0 = u + g, u2 - g
                    a1, b1 = max(a0, -hw1 - 0.02), min(b0, hw1 + 0.02)
                    if b1 - a1 < 0.04: a1 = b1 = (max(-hw1, min(hw1, uc))); b1 += 0.02; a1 -= 0.02
                    c1, c2 = rng.uniform(0.0, 0.05) + (rng.uniform(0.04, 0.12) if rng.random() < 0.12 else 0), rng.uniform(0.0, 0.05) + (rng.uniform(0.04, 0.12) if rng.random() < 0.12 else 0)
                    j = [s + rng.uniform(-0.016, 0.016) for _ in range(3)]
                    poly = [(a1, st), (a0, s + c1 * 0.7), (a0 + c1, j[0]), ((a0 + b0) / 2 + rng.uniform(-0.05, 0.05), j[1]), (b0 - c2, j[2]), (b0, s + c2 * 0.7), (b1, st)]
                    slip = rng.random() < (0.55 if d < 0.9 else 0.035)
                    if slip:                                                       # 滑下来一截、歪了
                        an = math.radians(rng.uniform(-13, 13) * (1.7 if d < 0.6 else 1)); dn = rng.uniform(0.02, 0.10) + (rng.uniform(0, 0.16) if d < 0.6 else 0); q0 = np.array([uc, sc])
                        poly = [tuple(q0 + np.array([math.cos(an) * (a - uc) - math.sin(an) * (b - sc), math.sin(an) * (a - uc) + math.cos(an) * (b - sc)]) - np.array([0, dn])) for a, b in poly]
                    th = 0.050 - 0.022 * t
                    slate(p, side, poly, 0.085 - 0.02 * t + rng.uniform(-0.008, 0.014) + (0.03 if slip else 0), 0.035, th, rng.uniform(0.5, 1.0), under=(k == 0 or d < 0.6))
                u = u2
            s = s1; k += 1
    # 戗脊：一片压一片的小石板，两边各一片，影子上是一级一级的小台阶
    for sx in (-1, 1):
        for sz in (-1, 1):
            s = -0.04
            while s < D - (0.30 if PYRA else 0.05):
                L = 0.27 + rng.uniform(-0.05, 0.05); s1 = s + L
                x, z = sx * (LX - s - L / 2), ZR + sz * (D - s - L / 2)
                if alive(x * 0.99, ZR + (z - ZR) * 0.99) and rng.random() > 0.05:
                    for side, sg in (("front" if sz > 0 else "back", sx), ("right" if sx > 0 else "left", sz)):
                        h0, h1 = HALF[side] - s, HALF[side] - s1; w = rng.uniform(0.22, 0.32)
                        ov = rng.uniform(0.03, 0.10); poly = [(sg * (h1 + 0.02), s1 + 0.05), (sg * (h0 + ov), s), (sg * (h0 - w), s + rng.uniform(-0.01, 0.02)), (sg * (h1 - w), s1 + 0.05)]
                        slate(rid, side, poly, 0.155 + rng.uniform(-0.02, 0.03), 0.085, 0.05, rng.uniform(0.5, 1.0), under=True)
                s = s1
    if LX - D < 0.3:
        y = P(0, ZR)[1]
        rock(rid, (0, y + 0.03, ZR), (0.46, 0.18, 0.46), R=rot(rz=2, ry=8), r=0.05, tone=0.8)
        rock(rid, (0.01, y + 0.20, ZR), (0.27, 0.22, 0.27), R=rot(rz=3, ry=20), r=0.06, amp=0.02, tone=0.8); h = Q.get('TOP', 0.95)
        if h > 0: tube(part("cord"), [np.array([0.01 + 0.20 * h * t ** 2.6, y + 0.26 + h * t * (1 - 0.05 * t), ZR]) for t in np.linspace(0, 1, 8)], [0.026 - 0.015 * t for t in np.linspace(0, 1, 8)], n=6)
    # 正脊：人字压着的长石，断在右头
    x = -(LX - D) - 0.12
    while LX - D >= 0.3 and x < Q.get('RE', 1.75):
        L = rng.uniform(0.42, 0.62); x2 = x + L
        if x2 < Q.get('RE', 1.75) + 0.1:
            y = P(x + L / 2, ZR, 0)[1]
            for side in ("front", "back"):
                poly = [(x + 0.006, D + 0.045), (x + 0.006, D - 0.24 + rng.uniform(-0.015, 0.015)), (x2 - 0.006, D - 0.24 + rng.uniform(-0.015, 0.015)), (x2 - 0.006, D + 0.045)]
                slate(rid, side, poly, 0.115, 0.10, 0.055, rng.uniform(0.5, 0.95), under=True)
            box(rid, (x + L / 2, y + 0.155 + rng.uniform(-0.012, 0.014), ZR), (L - 0.012, 0.10, 0.17), R=rot(rz=rng.uniform(-1.6, 1.6)), bev=0.03, rng=rng, jit=0.008, col=(rng.uniform(0.5, 0.95), 0, 0))
        x = x2


def build_deck():
    top, und = part("roof"), part("roof_under")
    for side in SIDES:
        H = HALF[side]; ns = 16; nu = int(H * 2 / 0.22)
        for i in range(ns):
            for j in range(nu):
                sa, sb = D * i / ns, D * (i + 1) / ns
                f = lambda uu, s: max(-(H - s), min(H - s, uu))
                ua, ub = -H + 2 * H * j / nu, -H + 2 * H * (j + 1) / nu
                q = [(f(ua, sa), sa), (f(ub, sa), sa), (f(ub, sb), sb), (f(ua, sb), sb)]
                if q[1][0] - q[0][0] < 1e-5 and q[2][0] - q[3][0] < 1e-5: continue
                c = SIDES[side](sum(k[0] for k in q) / 4, (sa + sb) / 2)
                if not alive(*c) and not (PYRA and (alive(c[0] - 0.16, c[1]) or alive(c[0] - 0.08, c[1] - 0.12) or alive(c[0] - 0.08, c[1] + 0.12))): continue
                T = [surf(side, u, s, 0.0) for u, s in q]; B = [surf(side, u, s, -0.035) for u, s in q]
                n = np.cross(T[1] - T[0], T[3] - T[0])
                if np.linalg.norm(n) < 1e-9: n = np.cross(T[2] - T[1], T[3] - T[1])
                flip = n[1] < 0
                uv = [(u, s * 1.6) for u, s in q]
                fw, bk = (3, 2, 1, 0), (0, 1, 2, 3)
                a, b = (fw, bk) if flip else (bk, fw)
                top.emit([T[k] for k in a], [(0, 1, 2, 3)], [[uv[k] for k in a]], True)
                und.emit([B[k] for k in b], [(0, 1, 2, 3)], [[(uv[k][1], uv[k][0]) for k in b]], True)


# ---------------- 木头 ----------------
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

def arch(p, cx, hw, z, half="both", w=0.13):
    """一个开间：两根弯撑木对着，里口就是一粒烛火的形"""
    for s in (-1, 1):
        if half == "left" and s > 0 or half == "right" and s < 0: continue
        pts, hs = [], []
        for i in range(17):
            t = i / 16.0; th = 0.25 - 0.07 * t
            x, y = hw * (1 - t ** 1.45), SP + (AP - 0.02 - SP) * t
            dx, dy = -hw * 1.45 * max(t, 0.02) ** 0.45, (AP - SP); L = math.hypot(dx, dy); nx, ny = dy / L, -dx / L      # 朝外
            pts.append(np.array([cx + s * (x + nx * th / 2), y + ny * th / 2, z])); hs.append(th)
        k = 17 if half == "both" else 15
        pts = [q for q in pts[:k] if q[1] < PB + 0.06]
        timber(p, pts, w, hs[:len(pts)], (0, 0, 1), c=0.018)
        a = pts[0]                                                                  # 脚底下的榫：斜着吃进柱子
        for (dy, dx) in ((0.12, 0.02), (0.30, 0.02)): tube(p, [np.array([cx + s * (hw + 0.06), SP + dy, z - w / 2 - 0.012]), np.array([cx + s * (hw + 0.06), SP + dy, z + w / 2 + 0.012])], 0.016, n=6, rng=rng)

def post(p, x, z, lean=(0, 0)):
    ys = [PLAT + 0.26, 0.9, 1.5, 2.2, 2.75, 3.05, 3.3, PT]
    hh = [0.30, 0.285, 0.275, 0.27, 0.275, 0.30, 0.345, 0.37]                         # 头上越来越宽，好吃住檐梁和大梁
    timber(p, [np.array([x + lean[0] * (y - PLAT), y, z + lean[1] * (y - PLAT)]) for y in ys], [0.27] * 8, hh, (0, 0, 1), c=0.03, wav=0.009)


def build_wood():
    c, b, r = part("columns"), part("beams"), part("rafters")
    for x in (-XM, XM):
        post(c, x, ZF_, (rng.uniform(-0.008, 0.008), 0))
        if Q.get("REAR", 1): post(c, x, ZB_, (rng.uniform(-0.008, 0.008), 0))
    side = (XC - 0.27 + XM + 0.135) / 2; hs = (XC - 0.27 - XM - 0.135) / 2
    for z in (ZF_, ZB_):
        if z == ZB_ and not Q.get("REAR", 1): arch(b, -side, hs, z, half="left"); arch(b, side, hs, z, half="right"); continue
        arch(b, 0.0, XM - 0.135, z); arch(b, -side, hs, z)
        if z == ZB_: arch(b, side, hs, ZB_)
    arch(b, side, hs, ZF_, half="left")                                              # 右前那一间塌了：左半边弯木还伸在半空
    t = 14 / 16.0; snag(b, (side - hs * (1 - t ** 1.45) - 0.05, SP + (AP - SP) * t + 0.10, ZF_), (0.8, 0.45, 0), 0.07, 6)
    # 檐梁
    def plate_(x0, x1, z, drop=0.0):
        n = 9; timber(b, [np.array([x0 + (x1 - x0) * i / n, (PT + PB) / 2 + 0.018 * math.cos((x0 + (x1 - x0) * i / n) * (math.pi / XM)) + drop, z]) for i in range(n + 1)], 0.24, PT - PB, (0, 0, 1), c=0.025, wav=0.01)
    plate_(-XC - 0.45, XM + 0.35, ZF_); snag(b, (XM + 0.36, (PT + PB) / 2, ZF_), (1, -0.1, 0), 0.10, 7); plate_(-XC - 0.45, XC + 0.45, ZB_)
    timber(b, [np.array([-XC, (PT + PB) / 2, z]) for z in np.linspace(ZB_ - 0.4, ZF_ + 0.4, 6)], 0.24, PT - PB, (1, 0, 0))
    timber(b, [np.array([XC, (PT + PB) / 2 - 0.14 * sm(-5, -3, z), z]) for z in np.linspace(ZB_ - 0.4, ZR + 0.65, 5)], 0.24, PT - PB, (1, 0, 0)); snag(b, (XC, PB + 0.1, ZR + 0.68), (0, -0.2, 1), 0.09, 6)
    # 大梁：横着跨进深，当中往上拱一点；上头一根王柱，四面撑着弯木
    def tie(x, z0, z1):
        timber(b, [np.array([x, PT + 0.13 + 0.10 * (1 - ((z - ZR) / (D - 0.25)) ** 2), z]) for z in np.linspace(z0, z1, 9)], 0.26, 0.30, (1, 0, 0), c=0.03, wav=0.01)
    for x in (-XM, XM): tie(x, ZB_ - 0.35, ZF_ + 0.35)
    yc = EAVE + prof(D) - 1.05; PYR = LX - D < 0.3
    for x in ((0.0,) if PYR else (-XM, XM)):
        d = droop(x, ZR)
        timber(b, [np.array([x, y, ZR]) for y in np.linspace(PT + 0.3, yc, 5)], 0.19, 0.19, (0, 0, 1))
        for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pts = [np.array([x + dx * (0.08 + 0.80 * q ** 1.5), yc - 0.80 + 0.80 * q ** 0.75, ZR + dz * (0.08 + 0.80 * q ** 1.5)]) for q in np.linspace(0, 1, 7)]
            timber(b, pts, 0.09, 0.13, (dz, 0, dx) if dx == 0 else (0, 0, 1), c=0.014)
    if not PYR: timber(b, [np.array([x, yc + 0.08 + droop(x, ZR) * 0.6, ZR]) for x in np.linspace(-(LX - D), LX - D - 0.25, 7)], 0.16, 0.18, (0, 0, 1)); snag(b, (LX - D - 0.24, yc, ZR), (1, -0.1, 0), 0.07, 5)
    # 椽子
    def rafter(side, u, s0, s1, w=0.105, h=0.13, droopy=0.0):
        n = max(3, int((s1 - s0) / 0.3) + 2); pts = []
        for s in np.linspace(s0, s1, n):
            q = surf(side, u, s, -0.035 - h / 2); q[1] -= droopy * ((s1 - s) / (s1 - s0 + 1e-6)) ** 1.5; pts.append(q)
        timber(r, pts, w, h, (1, 0, 0) if side in ("front", "back") else (0, 0, 1), c=0.012, wav=0.004)
        return pts
    for side in ("front", "back", "left", "right"):
        if PYRA and side in ("front", "right"): continue
        H = HALF[side]; u = -H + 0.20
        while u < H - 0.1:
            top = min(D - 0.02, H - abs(u))
            if top > 0.12:
                xs = [s for s in np.linspace(0.02, top, 40) if not alive(*SIDES[side](u, s))]
                if not xs: rafter(side, u, 0.035, top)
                elif side in ("front", "right"):
                    brk = max(xs)
                    if brk < top - 0.15 and rng.random() < 0.88:
                        end = max(0.05, brk - rng.uniform(0.05, 0.75))
                        q = rafter(side, u, end, top, droopy=rng.uniform(0.0, 0.16)); snag(r, q[0], q[0] - q[1], 0.045, 3)
                elif rng.random() < 0.6: rafter(side, u, 0.035, top)
            u += 0.42 + rng.uniform(-0.03, 0.03)
    if PYRA:
        u = -LX + 0.20
        while u < 2.15:                                                              # 前坡
            top = min(D - 0.02, LX - abs(u)); xs = [s for s in np.linspace(0.02, top, 40) if not alive(u, ZR + D - s)]
            if u < XM + 0.25: rafter("front", u, 0.035, top)
            else:
                e = top - rng.uniform(0.45, 1.25); q = rafter("front", u, e, top + 0.02, droopy=0.06); snag(r, q[0], q[0] - q[1], 0.05, 3)
            u += 0.42 + rng.uniform(-0.03, 0.03)
        for i, u in enumerate(np.arange(-D + 0.35, 1.3, 0.50)):                      # 右坡：后半边椽子一根根都在，越往前越短
            u = u + rng.uniform(-0.05, 0.05); top = min(D - 0.02, D - abs(u))
            if u < 0.35: rafter("right", u, 0.035 if i not in (3,) else 1.3, top, w=0.11, h=0.14, droopy=0.05 * rng.random())
            else:
                e = top - rng.uniform(0.7, 1.6); q = rafter("right", u, e, top, w=0.11, h=0.14, droopy=0.12); snag(r, q[0], q[0] - q[1], 0.05, 3)
        for side, k0, k1 in (("back", 1.0, LX), ("right", -D, 0.5)):                 # 挂石板的细木条，断断续续
            s = 0.10
            while s < D - 0.5:
                H = HALF[side] - s; u = max(k0, -H)
                while u < min(k1, H) - 0.3:
                    L = rng.uniform(0.5, 1.7); u2 = min(u + L, H, k1)
                    if rng.random() < 0.50 and not alive(*SIDES[side]((u + u2) / 2, s)):
                        sag = rng.uniform(0, 0.10) * (rng.random() < 0.3); pts = [surf(side, u + (u2 - u) * t, s, -0.018) - np.array([0, sag * t, 0]) for t in (0, 0.5, 1.0)]
                        timber(r, pts, 0.06, 0.035, (0, 1, 0.6) if side == "back" else (0.6, 1, 0), c=0.005, wav=0.002)
                    u = u2 + rng.uniform(0.05, 0.5)
                s += 0.24
    for side in () if PYRA else ("front", "right"):
        s = 0.12
        while s < D - 0.15:
            H = HALF[side] - s; us = np.linspace(-H, H, 90); live = [alive(*SIDES[side](u, s)) for u in us]
            for i in range(1, len(us)):
                if live[i] == live[i - 1]: continue
                sg = 1 if live[i - 1] else -1; u0 = us[i] - sg * 0.35; u1 = us[i] + sg * rng.uniform(0.05, 0.85)
                if rng.random() < 0.22 or abs(u1) > H: continue
                pts = [surf(side, u0 + (u1 - u0) * t, s, -0.018) - np.array([0, 0.10 * t * t * rng.random(), 0]) for t in (0, 0.5, 1.0)]
                timber(r, pts, 0.055, 0.03, (0, 1, 0.6) if side == "front" else (0.6, 1, 0), c=0.005, wav=0.002)
            s += 0.21
    for sx in (-1, 1):                                                               # 四根角梁
        for sz in (-1, 1):
            if sx > 0 and sz > 0:
                if PYRA:
                    pts = [P(LX - s, ZR + D - s) - np.array([0, 0.20 + 0.10 * (1 - (s - 0.40 * D) / (0.60 * D)), 0]) for s in np.linspace(0.40 * D, D - 0.03, 7)]
                    timber(b, pts, 0.18, 0.20, (1.0, 1.1, -1.0), c=0.03); snag(b, pts[0], pts[0] - pts[1], 0.09, 6)
                continue
            pts = [P(sx * (LX - s), ZR + sz * (D - s)) - np.array([0, 0.20, 0]) for s in np.linspace(0.02, D - 0.03, 9)]
            timber(b, pts, 0.19, 0.21, (sz * 1.0, 1.1 if PYRA else 0, -sx * 1.0), c=0.03)


# ---------------- 石头 ----------------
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

def pier(x, z, top, w=0.56):
    st = part("block"); y = PLAT - 0.02
    rock(st, (x, y + 0.13, z), (w + 0.20, 0.26, w + 0.20), r=0.045, tone=0.8); y += 0.25
    while y < top - 0.12:
        h = min(rng.uniform(0.38, 0.62), top - y)
        if top - (y + h) < 0.22: h = top - y
        rock(st, (x + rng.uniform(-0.012, 0.012), y + h / 2, z + rng.uniform(-0.012, 0.012)), (w + rng.uniform(-0.02, 0.02), h - 0.008, w + rng.uniform(-0.02, 0.02)), R=rot(ry=rng.uniform(-1.5, 1.5)), r=0.05); y += h
    return y

def build_stone():
    st = part("block")
    for (x, z) in ((-XC, ZF_), (-XC, ZB_), (XC, ZB_)):
        y = pier(x, z, PB - 0.17)
        rock(st, (x, y + 0.075, z), (0.74, 0.17, 0.74), r=0.04, tone=0.85)                   # 柱头上垫一块大的，木头不直接坐在石柱上
        for s in ((1,) if x < 0 else (-1,)): rock(st, (x + s * 0.33, SP - 0.11, z), (0.22, 0.24, 0.26), r=0.05, tone=0.8)      # 弯撑木的脚踩在这块石头上
    y = pier(XC, ZF_, Q.get('ST', 1.30)); rock(st, (XC + 0.04, y + 0.10, ZF_ - 0.03), (0.50, 0.24, 0.46), R=rot(rx=5, rz=-13, ry=9), r=0.07, amp=0.03)      # 塌了的那根，剩半截
    for (x, z) in ((-XM, ZF_), (XM, ZF_), (-XM, ZB_), (XM, ZB_))[:4 if Q.get('REAR', 1) else 2]: rock(st, (x, PLAT + 0.13, z), (0.56, 0.30, 0.56), r=0.07, amp=0.016)
    # 后头两间砌了矮墙，坐人的；当中空着
    for (x0, x1, ok) in ((-XC + 0.34, -XM - 0.30, True), (XM + 0.30, XC - 0.34, False)):
        for row in range(2):
            x = x0
            while x < x1 - 0.05:
                L = min(rng.uniform(0.32, 0.72), x1 - x)
                if x1 - x - L < 0.18: L = x1 - x
                if ok or x + L / 2 < x0 + 1.1 - 0.5 * row: rock(st, (x + L / 2, PLAT + 0.09 + row * 0.185, ZB_ + 0.02), (L - 0.012, 0.18, 0.40), R=rot(rz=rng.uniform(-1, 1)), r=0.045, n=4, amp=0.016)
                x += L
        x = x0
        while ok and x < x1 - 0.05:
            L = min(rng.uniform(0.8, 1.3), x1 - x)
            if x1 - x - L < 0.4: L = x1 - x
            rock(st, (x + L / 2, PLAT + 0.41, ZB_ + 0.03), (L - 0.012, 0.09, 0.50), R=rot(rz=rng.uniform(-0.6, 0.6)), r=0.03, n=5, amp=0.01, tone=1.0); x += L


def build_lantern():
    b, p = part("beams"), part("wtiles"); cx = Q.get("LTX", -0.15); base = P(cx, ZR)[1] - 0.10; k = Q.get("LT", 1.0)
    R = rot(rz=Q.get("LTR", -5.0), rx=2.0); O = np.array([cx, base, ZR]); at = lambda x, y, z: O + R @ (np.array([x, y, z]) * k)
    for z in (-0.40, 0.40): timber(b, [at(-0.52, 0.10, z), at(0.52, 0.10, z)], 0.12 * k, 0.16 * k, R @ np.array([0, 0, 1.0]), c=0.012)
    for x in (-0.40, 0.40): timber(b, [at(x, 0.12, -0.5), at(x, 0.12, 0.5)], 0.12 * k, 0.16 * k, R @ np.array([1.0, 0, 0]), c=0.012)
    for x in (-0.36, 0.36):
        for z in (-0.36, 0.36):
            timber(b, [at(x, 0.05, z), at(x * 0.97, 0.5, z * 0.97), at(x * 0.95, 0.95, z * 0.95)], 0.10 * k, 0.10 * k, R @ np.array([0, 0, 1.0]), c=0.012)
    for z in (-0.35, 0.35): timber(b, [at(-0.46, 0.96, z), at(0.46, 0.96, z)], 0.09 * k, 0.11 * k, R @ np.array([0, 0, 1.0]), c=0.01)
    for x in (-0.35, 0.35): timber(b, [at(x, 0.97, -0.44), at(x, 0.97, 0.44)], 0.09 * k, 0.11 * k, R @ np.array([1.0, 0, 0]), c=0.01)
    # 小尖顶：四面，一层一层小石板
    H0, HT, W = 0.98, 0.95, 0.60
    for q in range(5):
        f0, f1 = q / 5.0, min(1.0, (q + 1.35) / 5.0); y0, y1 = H0 + HT * f0 ** 0.92, H0 + HT * f1 ** 0.92; w0, w1 = W * (1 - f0) + 0.03, W * (1 - f1) + 0.012
        for a in range(4):
            Ra = rot(ry=90.0 * a); n = max(1, 3 - q // 2); xs = [-1 + 2 * i / n for i in range(n + 1)]
            for i in range(n):
                if q < 4 and rng.random() < 0.07: continue
                e = 0.03 + rng.uniform(-0.008, 0.012); j0, j1 = rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02)
                quadp = [np.array([xs[i] * w0 + 0.004, y0 + j0, w0 + e]), np.array([xs[i + 1] * w0 - 0.004, y0 + j1, w0 + e]), np.array([xs[i + 1] * w1, y1, w1]), np.array([xs[i] * w1, y1, w1])]
                T = [Ra @ v for v in quadp]; I = [Ra @ (v - np.array([0, 0.012, 0.03])) for v in quadp]
                V = [at(*v) for v in T + I]; p.emit(V, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], [[(0, 0)] * 4 for _ in range(5)], False, centre=np.mean(np.array(V), axis=0), col=(rng.uniform(0.5, 1), 0, 0))
    tube(b, [at(0, 1.86, 0), at(0, 2.05, 0), at(0.01, 2.24, 0)], [0.05 * k, 0.035 * k, 0.012 * k], n=7, rng=rng)
    tube(part("cord"), [at(0, 0.98, 0), at(0, 0.62, 0)], 0.010, n=5)                 # 里头只剩一截挂灯的铁钩
    tube(part("cord"), [at(0, 0.62, 0), at(0.05, 0.55, 0), at(0.09, 0.60, 0)], 0.010, n=5)


# ---------------- 塌下来的 ----------------
def build_fall():
    st, sl, b, deb = part("block"), part("slab"), part("beams"), part("debris")
    # 右前那根檐梁：左头还挂在木柱上，右头砸在台沿上
    timber(b, [np.array([XM + 0.22, 3.18, ZF_ + 0.02]) + (np.array([XC + 0.05, 0.92, -1.05]) - np.array([XM + 0.22, 3.18, ZF_ + 0.02])) * t + np.array([0, -0.05 * math.sin(t * 3.1), 0]) for t in np.linspace(0, 1, 7)], 0.23, 0.27, (0.1, 0.1, 1), c=0.025, wav=0.01)
    snag(b, (XM + 0.20, 3.20, ZF_), (-0.7, 0.6, 0), 0.09, 6)
    # 角梁：断成两截，一截斜趴在石板堆上，头还翘着；尖顶这一种不再竖着靠，免得跟檐梁搭成一个叉
    if PYRA:
        h0, h1 = np.array([XC - 0.22, 1.50, -1.58]), np.array([XC + 2.95, 0.13, -0.80])
        timber(b, [h0 + (h1 - h0) * t + np.array([0, -0.05 * math.sin(t * 3.1), 0]) for t in np.linspace(0, 1, 6)], 0.16, 0.22, (0.1, 0.55, 0.85), c=0.02); snag(b, h0, h0 - h1, 0.08, 6)
        for t, L, an in ((0.36, 0.95, 58), (0.60, 0.60, 72)):                                # 上头还钉着两根椽子头，朝天戳着
            q = h0 + (h1 - h0) * t; e = q + np.array([math.cos(math.radians(an)) * L, math.sin(math.radians(an)) * L * 0.75, -0.30 * L]); timber(part("rafters"), [q, (q + e) / 2, e], 0.09, 0.11, (0, 0, 1), c=0.012, wav=0.004); snag(part("rafters"), e, e - q, 0.04, 3)
    else:
        timber(b, [np.array([XC - 0.95, 3.75, -3.0]) + (np.array([XC + 1.15, 0.10, -0.55]) - np.array([XC - 0.95, 3.75, -3.0])) * t for t in np.linspace(0, 1, 6)], 0.14, 0.20, (0.6, 0.3, -0.7), c=0.02)
    def heap(x, z): return (0.0 if z > -0.95 or x > 5.35 else PLAT) + 0.42 * max(0.0, 1 - math.hypot((x - 4.5) / 1.5, (z + 1.9) / 1.15) ** 1.6) + 0.24 * max(0.0, 1 - math.hypot((x - 5.6) / 1.3, (z + 0.72) / 0.5) ** 1.6)
    for (x0, z0, x1, z1, over) in ((4.55, -1.75, 2.75, -1.25, 0.25), (4.7, -1.9, 6.35, -1.35, 0.45), (5.0, -1.5, 6.9, -0.55, 0.1), (4.3, -2.2, 5.3, -3.6, 0.5), (4.9, -1.2, 5.75, -0.35, 0.35)):
        q = np.array([x0, heap(x0, z0) + 0.10, z0]); e = np.array([x1, heap(x1, z1) + 0.06, z1]); d = (q - e) / np.linalg.norm(q - e); q = q + d * over
        timber(part("rafters"), [e, (q + e) / 2 + np.array([0, -0.015, 0]), q], 0.10, 0.12, (0, 0, 1) if abs(d[0]) > 0.5 else (1, 0, 0), c=0.012, wav=0.004); snag(part("rafters"), q, d, 0.04, 3)
    def mound(cx, cz, rx, rz, h, seed):
        n = 15; Q = {}
        for i in range(n + 1):
            for k in range(n + 1):
                u, w = i / n * 2 - 1, k / n * 2 - 1; rr = math.hypot(u, w); x, z = cx + u * rx, cz + w * rz; y0 = 0.0 if z > -0.95 else PLAT - 0.01
                yy = h * max(0.0, 1 - rr ** 1.6) * (0.75 + 0.5 * nz(x, 0, z, 1.9, seed)) + 0.05 * nz(x, 0, z, 5.0, seed + 3); Q[(i, k)] = np.array([x, max(y0 - 0.02, y0 + yy), z])
        for i in range(n):
            for k in range(n):
                ks = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)); deb.emit([Q[q] for q in ks], [(0, 1, 2, 3)], [[(Q[q][0], Q[q][2]) for q in ks]], True)
    mound(4.5, -1.9, 1.5, 1.15, 0.42, 20.0); mound(5.6, -0.72, 1.3, 0.5, 0.24, 30.0)
    # 石板：一片压一片滑下来的，朝着外头倒，不是乱撒
    for i in range(125):
        an = rng.uniform(0, math.tau); rr = rng.uniform(0, 1) ** 0.6; x, z = 4.7 + math.cos(an) * rr * 2.2, -1.5 + math.sin(an) * rr * 1.15
        if z > -0.18: z = -0.18 - rng.uniform(0, 0.5)
        if PYRA and x > 6.05: x -= 1.3
        y0 = 0.0 if z > -0.95 or x > 5.35 else PLAT
        hh = 0.42 * max(0.0, 1 - math.hypot((x - 4.5) / 1.5, (z + 1.9) / 1.15) ** 1.6) + 0.24 * max(0.0, 1 - math.hypot((x - 5.6) / 1.3, (z + 0.72) / 0.5) ** 1.6)
        big = rng.uniform(0.18, 0.50); w, l = big * rng.uniform(0.6, 1.0), big
        rock(sl, (x, y0 + hh + 0.04 + rng.uniform(0, 0.05), z), (w, rng.uniform(0.03, 0.05), l), R=rot(rx=rng.gauss(14, 16), ry=rng.uniform(-60, 60), rz=rng.gauss(-14, 18)), r=0.012, amp=0.006, n=2, tone=rng.uniform(0.6, 1.0))
    for (x, y, z, s, ry, rz) in ((5.35, 0.14, -0.55, 0.50, 25, 12), (4.0, PLAT + 0.17, -1.0, 0.44, -18, 8), (6.45, 0.12, -0.95, 0.42, 40, -10), (5.0, PLAT + 0.2, -2.3, 0.5, 60, 20)):
        rock(st, (x, y, z), (s * 1.15, s * 0.78, s), R=rot(rng.uniform(-9, 9), ry, rz), r=0.07, amp=0.03)


build_deck(); build_slates(); build_wood(); build_stone(); build_fall()
if Q.get('LT', 1.0) > 0: build_lantern()
tube(part("cord"), [np.array([0.0, 3.3, -3.2]), np.array([0.0, 5.0, -3.2])], 0.012, n=5)
bpy.ops.wm.read_factory_settings(use_empty=True)
geo.finish(bpy)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_materials="PLACEHOLDER", export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True)
print("好了", OUT)
