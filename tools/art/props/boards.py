"""一块一块拼木头东西（船、码头、木桩）。形状和木纹在 boards.hpp、颜色在 boards_paint.hpp 里；这里管摆、出网格、展开、排贴图、烘、写文件。

    k = Kit('zc_boat_xx')
    k.board([[x,y,z]…], 正面朝哪, 半宽, 半厚, …)      一块板；中线几个点就行，中间自己顺过去
    k.log(…) k.half(…) k.rope(…) k.iron(…) k.sheet(…)  圆木头、对半劈的木头、绳子、铁件、一摊泥
    k.nail(哪一根, s, u) …                             钉眼、节疤、裂口、缺口，都记在那一根的坐标里
    k.water(高, …)                                     水线
    k.make(size)                                       出 .glb 和三张贴图

坐标：s 顺着长（米），u 横着（+u = 正面 × 走向），v 厚的那一向（+v 是正面）。"""
import ctypes as C, os, subprocess, sys, time
import numpy as np
from PIL import Image
import lib

HERE, OUT = lib.HERE, lib.OUT
BOARD, LOG, HALF, ROPE, IRON, SHEET, TROUGH, ROCK, MAT = range(9)
SAWN, SNAP, ROT, AXE, HID = range(5)
NAIL, PLUG, KNOT, SPLIT, BITE, GROOVE, RUST, WORN, HOLE, PATCH = range(10)
f4, i4 = 'f4', 'i4'
NODE = np.dtype([('s', f4), ('c', f4, 3), ('t', f4, 3), ('a', f4, 3), ('b', f4, 3), ('e0', f4), ('e1', f4), ('hb', f4)])
FEAT = np.dtype([('kind', i4), ('s', f4), ('u', f4), ('side', f4), ('l', f4), ('w', f4), ('d', f4), ('seed', i4)])
END = np.dtype([('kind', i4), ('slu', f4), ('slv', f4), ('deep', f4), ('big', f4), ('bev', f4), ('seed', i4), ('hollow', f4)])
PART = np.dtype([(n, i4) for n in 'kind n0 nn f0 nf seed flags mat'.split()] + [(n, f4) for n in 'L round chip cup pu pv ring relief age tone oil crack wander adze soak putty'.split()]
                + [('e', END, 2), ('lo', f4, 3), ('hi', f4, 3), ('rag', f4), ('twist', f4), ('hol0', f4), ('hol1', f4)])
WATER = np.dtype([('n', f4, 3), ('d', f4), ('now', f4), ('scum', f4), ('slime', f4), ('wob', f4), ('tide', f4), ('stain', f4)])
WORLD = np.dtype([('nw', i4), ('floor_y', f4), ('lift', f4), ('moss', f4), ('airy', f4), ('seed', i4), ('rain', f4, 3), ('pad', f4), ('w', WATER, 4)])
_F = np.ctypeslib.ndpointer(np.float32, flags='C')
_I = np.ctypeslib.ndpointer(np.int32, flags='C')
_B = np.ctypeslib.ndpointer(np.uint8, flags='C')
_L = None


def kernel():
    global _L
    if _L is None:
        so = os.path.join(OUT, 'boards.so')
        src = [os.path.join(HERE, x) for x in ('boards.cpp', 'boards.hpp', 'boards_paint.hpp', 'core.hpp')]
        if not os.path.exists(so) or os.path.getmtime(so) < max(map(os.path.getmtime, src)):
            if os.path.exists(so):
                os.remove(so)                                  # 别的进程可能正用着旧的，别往它身上写
            subprocess.run([os.path.join(HERE, 'build.sh'), 'boards'], check=True)
        L = C.CDLL(so)
        f, i, v = C.c_float, C.c_int, C.c_void_p
        L.load.argtypes = [i, v, v, v, v]
        L.land.argtypes = [i, i, i, f, f, f, v]
        L.tree.argtypes = [i, _F, _I]
        L.sections.argtypes = [i, i, _F, _F]
        L.radii.argtypes = [i, i, _F, _F, _F]
        L.rims.argtypes = [i, i, _F, _F]
        L.ends.argtypes = [i, i, i, _F, f, _F]
        L.place.argtypes = L.where.argtypes = [i, i, _F, _F]
        L.solid.argtypes = L.shape.argtypes = [i, i, _F, _F]
        L.seen.argtypes = [i, _F, _F, i, f, _F]
        L.cook.argtypes = [i, i, i, _F, _I, _F, _F, _F, _F, i, f, _F, _B]
        L.peek.argtypes = [i, i, _F, f, f, f, f, i, v, v, i, v, _F]
        for k, t in enumerate((PART, NODE, FEAT, WORLD)):
            assert L.sizes(k) == t.itemsize, (k, L.sizes(k), t.itemsize)
        _L = L
    return _L


F32 = lambda x: np.ascontiguousarray(x, np.float32)
unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def along(vals, t):
    """vals 是一个数、一串数（均匀摊在 0 到 1 上），或者一串 (在哪, 多少)；取 t 处的"""
    if np.isscalar(vals):
        return np.full(len(t), float(vals))
    vals = list(vals)
    if np.ndim(vals[0]) == 1 and len(vals[0]) == 2:
        x, y = np.array(vals, float).T
        return np.interp(t, x, y)
    vals = np.array(vals, float)
    x = np.linspace(0, 1, len(vals))
    if len(vals) > 3 and len(vals) < 40:
        from scipy.interpolate import PchipInterpolator
        return PchipInterpolator(x, vals)(t)
    return np.interp(t, x, vals)


def curve(pts, face, ds=0.022):
    """几个点顺成一条线，均匀地取点；face 是正面朝哪（一个方向，或者每个点一个）"""
    pts = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    keep = np.r_[True, np.diff(d) > 1e-6]
    pts, d = pts[keep], d[keep]
    face = np.array(face, float)
    face = np.repeat(face[None], len(pts), 0) if face.ndim == 1 else face[keep]
    m = max(int(d[-1] / 0.004), 60)
    x = np.linspace(0, d[-1], m)
    if len(pts) > 2 and len(pts) < 60:
        from scipy.interpolate import CubicSpline, PchipInterpolator
        p = CubicSpline(d, pts, bc_type='natural')(x)
        b = np.stack([np.interp(x, d, face[:, k]) for k in range(3)], 1)
    else:
        p = np.stack([np.interp(x, d, pts[:, k]) for k in range(3)], 1)
        b = np.stack([np.interp(x, d, face[:, k]) for k in range(3)], 1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    L, n = s[-1], max(int(np.ceil(s[-1] / ds)) + 1, 4)
    q = np.linspace(0, L, n)
    p = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1)
    b = np.stack([np.interp(q, s, b[:, k]) for k in range(3)], 1)
    t = unit(np.gradient(p, axis=0))
    b = unit(b - t * (b * t).sum(1, keepdims=True))
    return q, p, t, np.cross(b, t), b, L


def end(kind=SAWN, slu=0.0, slv=0.0, deep=0.0, big=0.02, bev=0.004, seed=0, hollow=0.0):
    return dict(kind=kind, slu=slu, slv=slv, deep=deep, big=big, bev=bev, seed=seed, hollow=hollow)


sawn = lambda **k: end(SAWN, **k)
snap = lambda deep=0.10, big=0.020, bev=0.0, **k: end(SNAP, deep=deep, big=big, bev=bev, **k)      # bev：断了多久，茬尖磨圆了多少
rot = lambda deep=0.05, big=0.07, bev=0.012, **k: end(ROT, deep=deep, big=big, bev=bev, **k)
axe = lambda big=0.35, **k: end(AXE, big=big, **k)
hid = lambda: end(HID)


class Kit:
    def __init__(self, name, seed=1):
        self.name, self.seed = name, seed
        self.parts, self.waters, self.sheets = [], [], {}
        self.floor, self.moss, self.rain = -9.0, 0.0, (-0.16, -1.0, 0.06)
        self.old = 1.0                                             # 多旧多脏：0 新木头，1 泡了几十年
        self.lift, self.airy = 1.0, 0.0                            # 正面死黑、木纹看不见的才动：背着光的木头本色乘几；缝里的暗松掉几成。朝着光的棱、绳子、铁、泥不跟着提
        self.thrift = 1.0                                          # 省面：每一件许偏的那点数都乘它，1.3 大约少两成面
        self.deep = None                                           # 沉在水里的：整片都比这还深的面不要（米），水底下看不见
        self.origin = (0.0, 0.0, 0.0)                              # 出文件时哪一点当原点
        self.rng = np.random.default_rng(seed * 1009 + 7)

    # ---------------- 摆 ----------------

    def add(self, kind, pts, face, e0, e1, hb, ends=(None, None), piece='_a', tol=0.0022, dens=1.0, cols=None, seed=None, keep=False, under=1.0, deep=0.35, tips=20, cap=(1.0, 1.0), fine=None, **kw):
        s, c, t, a, b, L = curve(pts, face, fine or 0.022)          # fine：几厘米大的铁扣、提手，隔多少米取一个点；不写就照大件的，拐角会被抹掉
        n = np.zeros(len(s), NODE)
        x = s / L
        q = np.array(pts, float)
        q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        give = lambda v: np.interp(x, q / q[-1], np.array(v, float)) if np.ndim(v) == 1 and len(v) == len(q) else along(v, x)
        n['s'], n['c'], n['t'], n['a'], n['b'] = s, c, t, a, b
        n['e0'], n['e1'], n['hb'] = give(e0), give(e1), give(hb)
        p = dict(kind=kind, seed=len(self.parts) + self.seed * 40 if seed is None else seed, flags=0, mat=0, L=L, round=0.004, chip=0.004, cup=0.0, pu=0.0, pv=-0.06, ring=0.010, relief=0.0016,
                 age=0.0, tone=1.0, oil=0.0, crack=1.0, wander=0.0025, adze=0.0, soak=1.0, putty=0.0, rag=0.0, twist=0.0, hol0=0.0, hol1=0.0)
        assert not set(kw) - set(p), set(kw) - set(p)
        p.update(kw)
        if 'age' not in kw and kind in (BOARD, LOG, HALF, TROUGH):
            p['age'] = self.old
        e = [dict(sawn() if q is None else q) for q in ends]
        if p['age'] > 0 and kind in (BOARD, LOG, HALF):             # 板头、桩顶都烂圆了，不平
            wear, least = p['age'], float(min(np.mean(n['hb'] if kind == BOARD else n['e1']), np.mean(n['e0'] + n['e1']) / 2))
            p['round'] *= 1 + 0.5 * wear; p['chip'] *= 1 + 0.6 * wear
            for q in e:
                r_ = np.random.default_rng(p['seed'] * 131 + len(e) + int(q['kind'] * 7) + (17 if q is e[1] else 0))
                if q['kind'] in (SAWN, AXE, ROT):
                    q['bev'] = max(q['bev'], wear * least * r_.uniform(0.22, 0.42))
                if q['kind'] == SAWN and q['deep'] == 0 and kind != BOARD:
                    q['deep'] = wear * r_.uniform(0.06, 0.15) * least
        for j, q in enumerate(e):
            q['seed'] = q['seed'] or p['seed'] * 7 + j + 1
        p.update(e=e, nodes=n, feats=[], piece=piece, tol=tol * self.thrift, dens=dens, cols=cols, keep=keep, under=under, deep=deep, tips=tips, cap=cap, fine=fine or 0.010, id=len(self.parts))
        self.parts.append(p)
        return p

    def board(self, pts, face, half, thick, **kw):
        """half = 半宽（一个数或 (−u 那边, +u 那边)），thick = 整块多厚"""
        e0, e1 = half if isinstance(half, tuple) else (half, half)
        kw.setdefault('pu', float(self.rng.uniform(-0.5, 0.5) * np.mean(e1)))
        kw.setdefault('pv', float(-self.rng.uniform(0.02, 0.09)))
        kw.setdefault('tone', float(self.rng.uniform(0.86, 1.16)))
        kw.setdefault('cup', float(self.rng.uniform(-0.002, 0.0035)))
        hb = [x * 0.5 for x in thick] if isinstance(thick, (list, np.ndarray)) and np.ndim(thick) == 1 else thick * 0.5
        return self.add(BOARD, pts, face, e0, e1, hb, **kw)

    def log(self, pts, r, face=None, **kw):
        p = np.array(pts, float)
        d = unit(p[-1] - p[0])
        face = face if face is not None else ([0, 0, 1.0] if abs(d[2]) < 0.8 else [0, 1.0, 0])
        kw.setdefault('round', 0.006); kw.setdefault('wander', 0.006); kw.setdefault('pv', 0.004); kw.setdefault('pu', 0.006)
        kw.setdefault('tone', float(self.rng.uniform(0.88, 1.14))); kw.setdefault('twist', float(self.rng.uniform(-0.5, 0.5)))
        return self.add(LOG, pts, face, r, r, r, **kw)

    def half(self, pts, face, r, flat, **kw):
        """对半劈的木头：r 半径，flat 平面离芯子多高"""
        kw.setdefault('wander', 0.004); kw.setdefault('pv', -0.01); kw.setdefault('pu', float(self.rng.uniform(-0.02, 0.02)))
        kw.setdefault('tone', float(self.rng.uniform(0.86, 1.16))); kw.setdefault('twist', float(self.rng.uniform(-0.4, 0.4)))
        return self.add(HALF, pts, face, r, r, flat, **kw)

    def trough(self, pts, face, r, rim, wall=0.05, solid=(0.3, 0.3), **kw):
        """整根木头挖空：r 半径，rim 口沿离芯子多高，wall 帮子多厚，solid 两头各留多长不挖"""
        kw.setdefault('wander', 0.010); kw.setdefault('pv', 0.0); kw.setdefault('pu', 0.0); kw.setdefault('round', 0.010); kw.setdefault('twist', 0.15)
        return self.add(TROUGH, pts, face, r, r, rim, cup=wall, hol0=solid[0], hol1=solid[1], **kw)

    def rock(self, a, b, face, half, thick, block=3.6, cut=0.24, n=9, soft=0.17, **kw):
        """一块石头：从 a 到 b 那么长，half 半宽、thick 整个多厚；block 越大越方，cut 切掉的边角多大，n 多细，soft 棱磨得多圆（0.17 水里滚过的，0.05 刚裂下来的）"""
        kw.setdefault('tone', float(self.rng.uniform(0.88, 1.12)))
        a, b = np.array(a, float), np.array(b, float)
        return self.add(ROCK, [a, (a + b) / 2, b], face, half, half, thick * 0.5, hol0=block, hol1=cut, cup=soft, cols=n, ends=(hid(), hid()), **kw)

    def rope(self, pts, r=0.012, **kw):
        p = np.array(pts, float)
        p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]
        if len(p) >= 60:                                                # 点一多 curve 只连直线，垂着的那几段就成了折的，这儿先顺一遍
            from scipy.interpolate import Akima1DInterpolator
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            p = Akima1DInterpolator(d, p, method='makima')(np.linspace(0, d[-1], max(int(d[-1] / 0.007), 60) + 1))
        kw.setdefault('tone', 1.0)
        return self.add(ROPE, p, kw.pop('face', [0.13, 0.31, 0.94]), r, r, r, pu=r, tol=kw.pop('tol', 0.0035), ends=kw.pop('ends', (sawn(bev=0.002), sawn(bev=0.002))), **kw)

    def iron(self, pts, face, half, thick, **kw):
        kw.setdefault('round', 0.0025); kw.setdefault('chip', 0.001); kw.setdefault('wander', 0.0008); kw.setdefault('tol', 0.0012)
        return self.add(IRON, pts, face, half, half, np.multiply(thick, 0.5) if np.ndim(thick) else thick * 0.5, cup=0.0, cols=0, **kw)

    def strap(self, pts, face, half=0.018, thick=0.006, **kw):
        """皮条：扁的，两边各一趟针脚"""
        kw.setdefault('round', 0.0022); kw.setdefault('chip', 0.0006); kw.setdefault('wander', 0.0006); kw.setdefault('tol', 0.0014); kw.setdefault('tone', float(self.rng.uniform(0.88, 1.14)))
        return self.add(IRON, pts, face, half, half, np.multiply(thick, 0.5) if np.ndim(thick) else thick * 0.5, cup=0.0, cols=0, mat=1, **kw)

    def sheet(self, v, f, mat=0, piece='_a', dens=0.8, H=None, **kw):
        """一张现成的面（泥、积水）：点和三角自己给，朝上。H(x, z) 是真正的高低，给了的话细坎细沟就从它算进贴图里，网格可以疏一些"""
        v = np.array(v, float)
        p = self.add(SHEET, [v.min(0), v.max(0)], [0, 1, 0.01], 0.1, 0.1, 0.1, piece=piece, dens=dens, mat=mat, **kw)
        self.sheets[p['id']] = (v, np.array(f, int))
        if H is not None:
            self.land = (p['id'], H, v.min(0), v.max(0))
        return p

    def pose(self, yaw=0.0, pitch=0.0, roll=0.0, shift=(0, 0, 0), parts=None):
        """摆好了再整个歪过去（度）：pitch 正 = 船头（+x）抬起来，roll 正 = 往镜头这边歪，yaw 正 = 船头往镜头这边转。返回换坐标的函数"""
        a, b, c = np.radians([yaw, pitch, roll])
        Rx = np.array([[1, 0, 0], [0, np.cos(c), -np.sin(c)], [0, np.sin(c), np.cos(c)]])
        Rz = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
        Ry = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        R, t = Ry @ Rz @ Rx, np.array(shift, float)
        for p in self.parts if parts is None else parts:
            n = p['nodes']
            n['c'] = n['c'] @ R.T + t
            for k in 'tab':
                n[k] = n[k] @ R.T
            if p['id'] in self.sheets:
                v, f = self.sheets[p['id']]
                self.sheets[p['id']] = (v @ R.T + t, f)
        f = lambda p: np.asarray(p, float) @ R.T + t
        f.R = R
        return f

    # ---------------- 记在木头上的东西 ----------------

    def feat(self, p, kind, s, u=0.0, side=1.0, l=0.0, w=0.0, d=0.0, seed=None):
        p['feats'].append((kind, s, u, side, l, w, d, len(p['feats']) * 13 + p['seed'] * 31 + 5 if seed is None else seed))

    def nail(self, p, s, u, side=1, r=0.0050, up=0.0012, run=0.12, rust=0.8, below=None):
        """钉帽，往下淌一道锈。below = 底下挨着的那块板，锈淌过去"""
        self.feat(p, NAIL, s, u, side, 0, r, up)
        if rust > 0:
            self.feat(p, RUST, s, u, side, run, r * 1.6, rust)
            if below is not None:
                self.drip(below, self.spot(p, s, u, side), run, r * 1.6, rust)

    def plug(self, p, s, u, side=1, l=0.015, w=0.0085, full=True, rust=0.0, run=0.10):
        """铲钉眼：凿的小斜槽，抹着桐油灰；掉光了就是一个黑窝，往下淌锈"""
        self.feat(p, PLUG, s, u, side, l, w, 1.0 if full else 0.0)
        if rust > 0:
            self.feat(p, RUST, s, u, side, run, w, rust)

    def drip(self, p, at, run, w, rust=0.7, side=1):
        q = self.inside(p, at)
        self.feat(p, RUST, q[0], q[1], side, run, w, rust)

    def spot(self, p, s, u, v=0.0):
        """局部坐标 → 世界里在哪。v 给 ±1 就是正面、背面"""
        n = p['nodes']
        at = lambda k: np.array([np.interp(s, n['s'], n[k][:, j]) for j in range(3)])
        hb = float(np.interp(s, n['s'], n['hb']))
        return at('c') + at('a') * u + at('b') * (hb * v if abs(v) == 1 else v)

    def inside(self, p, at):
        n, at = p['nodes'], np.array(at, float)
        i = int(np.argmin(((n['c'] - at) ** 2).sum(1)))
        s = float(n['s'][i] + (at - n['c'][i]) @ n['t'][i])
        i = int(np.clip(round(s / p['L'] * (len(n) - 1)), 0, len(n) - 1))
        e = at - n['c'][i]
        return s, float(e @ n['a'][i]), float(e @ n['b'][i])

    def water(self, y, now=True, scum=0.8, slime=1.0, wob=0.012, normal=(0, 1, 0), tide=0.05, stain=None):
        """一道水线。tide：水面上头常年湿着、长着滑腻的一截有多高（船自己浮着，几厘米；桩子不动水在动，二三十厘米）"""
        n = unit(np.array(normal, float))
        stain = (0.50 if now else 0.0) if stain is None else stain              # 发黑的水渍爬到水面上头多高
        self.waters.append((tuple(n), y, 1.0 if now else 0.0, scum, slime, wob, tide, stain))

    # ---------------- 交给 C++ ----------------

    def _load(self):
        L = kernel()
        P = np.zeros(len(self.parts), PART)
        nodes, feats, n0, f0 = [], [], 0, 0
        for i, p in enumerate(self.parts):
            r, n = P[i], p['nodes']
            for k in PART.names:
                if k in p and k not in ('e',):
                    r[k] = p[k]
            for j in range(2):
                for k, v in p['e'][j].items():
                    r['e'][j][k] = v
            r['n0'], r['nn'], r['f0'], r['nf'] = n0, len(n), f0, len(p['feats'])
            w = np.maximum(np.maximum(n['e0'], n['e1']), n['hb'])[:, None]
            r['lo'], r['hi'] = (n['c'] - w).min(0), (n['c'] + w).max(0)
            if p['id'] in self.sheets:
                r['lo'], r['hi'] = self.sheets[p['id']][0].min(0), self.sheets[p['id']][0].max(0)
            nodes.append(n)
            if p['feats']:
                feats.append(np.array(p['feats'], FEAT))
            n0, f0 = n0 + len(n), f0 + len(p['feats'])
        W = np.zeros(1, WORLD)
        W['nw'], W['floor_y'], W['moss'], W['seed'], W['rain'], W['lift'], W['airy'] = len(self.waters), self.floor, self.moss, self.seed, self.rain, self.lift, self.airy
        for i, q in enumerate(self.waters):
            for k, v in zip(WATER.names, q):
                W['w'][k][0, i] = v
        self._keep = (P, np.concatenate(nodes), np.concatenate(feats) if feats else np.zeros(1, FEAT), W)
        L.load(len(P), *[x.ctypes.data for x in self._keep])
        self._land(L)
        return L

    def _land(self, L, step=0.006):
        q = getattr(self, 'land', None)
        if q is None:
            L.land(-1, 0, 0, 0.0, 0.0, 1.0, None)
            return
        if not hasattr(self, '_grid'):
            i, H, lo, hi = q
            x, z = np.arange(lo[0] - 0.03, hi[0] + 0.04, step), np.arange(lo[2] - 0.03, hi[2] + 0.04, step)
            h = np.concatenate([H(*np.meshgrid(x[a:a + 64], z, indexing='ij')) for a in range(0, len(x), 64)])
            self._grid = (i, len(x), len(z), float(x[0]), float(z[0]), step, F32(h))
        g = self._grid
        L.land(*g[:6], g[6].ctypes.data)

    # ---------------- 网格：一圈一圈套起来 ----------------

    def _loops(self, L, i):
        """返回一圈一圈的点 [(局部坐标 n×3, 绕着走到哪儿 n)]，头一个和末一个是同一点；还有哪些圈到圈之间算盖子（0 头，1 尾，-1 身子）"""
        p = self.parts[i]
        kind, n = p['kind'], p['nodes']
        Ln = p['L']
        m = max(int(Ln / p['fine']), 8) + 1
        S = np.linspace(0, Ln, m)

        def ring_board(s, cols):
            s = np.atleast_1d(np.asarray(s, float))
            q = np.zeros((len(s), 8), np.float32)
            L.sections(i, len(s), F32(s), q)
            e0, e1, hb, cup, b0, b1, b2, b3 = q.astype(float).T
            z = np.linspace(0, 1, cols + 2)[1:-1]
            u = [-e0, -e0 + b2] + [(-e0 + b2) + ((e1 - b3) - (-e0 + b2)) * k for k in z] + [e1 - b3, e1, e1, e1 - b0] + [(e1 - b0) + ((-e0 + b1) - (e1 - b0)) * k for k in z] + [-e0 + b1, -e0, -e0]
            v = [-hb + b2, -hb] + [-hb for _ in z] + [-hb, -hb + b3, hb - b0, hb] + [hb for _ in z] + [hb, hb - b1, -hb + b2]
            u, v = np.stack(u, 1), np.stack(v, 1)
            w = np.where(u > 0, e1[:, None], e0[:, None])
            v = v + cup[:, None] * (1 - np.clip(u / np.maximum(w, 0.01), -1.2, 1.2) ** 2)
            return u, v, q

        def ring_log(s, sides):
            s = np.atleast_1d(np.asarray(s, float))
            g = np.linspace(0, 2 * np.pi, sides + 1) + p.get('seam', -np.pi / 2)
            r = np.zeros(len(s) * len(g), np.float32)
            L.radii(i, len(r), F32(np.repeat(s, len(g))), F32(np.tile(g, len(s))), r)
            r = r.reshape(len(s), len(g)).astype(float)
            r[:, -1] = r[:, 0]
            return r * np.cos(g), r * np.sin(g)

        def ring_half(s, sides):
            s = np.atleast_1d(np.asarray(s, float))
            hb, R = np.interp(s, n['s'], n['hb']), np.interp(s, n['s'], n['e1'])
            top = np.arcsin(np.clip(hb / R, -0.95, 0.95))
            b = p['round'] * 1.2
            us, vs = [], []
            for a, h, r0, tp in zip(s, hb, R, top):
                k = sides // 2
                g = np.concatenate([np.linspace(-np.pi / 2, tp - b / r0, k + 1), np.linspace(np.pi - tp + b / r0, 1.5 * np.pi, k + 1)])
                r = np.zeros(len(g), np.float32)
                L.radii(i, len(g), F32(np.full(len(g), a)), F32(g), r)
                u, v = r * np.cos(g), r * np.sin(g)
                v[:k + 1] = np.minimum(v[:k + 1], h - b * 0.8); v[k + 1:] = np.minimum(v[k + 1:], h - b * 0.8)
                w = np.sqrt(max(r0 * r0 - h * h, 1e-6)) - b
                z = np.linspace(w, -w, 3)
                us.append(np.r_[u[:k + 1], z, u[k + 1:]]); vs.append(np.r_[v[:k + 1], np.full(3, h), v[k + 1:]])
                us[-1][-1], vs[-1][-1] = us[-1][0], vs[-1][0]
            return np.array(us), np.array(vs)

        def ring_trough(s, sides):
            """外头半圈、口沿、里头半圈。里子先按大概的形摆，再贴到真的面上"""
            s = np.atleast_1d(np.asarray(s, float))
            hb, R = np.interp(s, n['s'], n['hb']), np.interp(s, n['s'], n['e1'])
            rim = np.zeros((len(s), 2), np.float32); L.rims(i, len(s), F32(s), rim)
            b = p['round'] * 1.1
            us, vs = [], []
            f = np.minimum(*[np.clip((x - h) / 0.30, 0, 1) for x, h in ((s, p['hol0']), (Ln - s, p['hol1']))])
            f = f * f * (3 - 2 * f)
            k, m = sides, max(sides - 2, 6)
            for a, h, r0, ff, (hl, hr) in zip(s, hb, R, f, rim.astype(float)):
                tr, tl = [np.arcsin(np.clip(x / r0, -0.95, 0.95)) for x in (hr, hl)]
                g = np.concatenate([np.linspace(-np.pi / 2, tr - b / r0, k + 1), np.linspace(np.pi - tl + b / r0, 1.5 * np.pi, k + 1)])
                r = np.zeros(len(g), np.float32)
                L.radii(i, len(g), F32(np.full(len(g), a)), F32(g), r)
                u, v = r * np.cos(g), r * np.sin(g)
                v[:k + 1] = np.minimum(v[:k + 1], hr - b * 0.8); v[k + 1:] = np.minimum(v[k + 1:], hl - b * 0.8)
                w = np.sqrt(max(r0 * r0 - h * h, 1e-6)) - b
                wr, wl = [np.sqrt(max(r0 * r0 - x * x, 1e-6)) - b for x in (hr, hl)]
                ia, ib = (w + b - p['cup']) * (0.45 + 0.55 * np.sqrt(ff)), (h + r0 - p['cup'] * 1.35) * ff ** 0.6
                q = np.linspace(0, np.pi, m + 1)
                iu, iv = ia * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** (2 / 2.6), h - ib * np.sin(q) ** (2 / 2.6)
                top = np.where(iu > 0, hr, hl)
                iv = np.minimum(iv, top - 0.004)
                if ib > 0.02:                                       # 贴到真的面上
                    x = np.stack([np.full(m - 1, a), iu[1:-1], iv[1:-1]], 1)
                    ev = lambda z: (lambda o: (L.shape(i, len(z), F32(z), o), o.astype(float))[1])(np.zeros(len(z), np.float32))
                    for _ in range(4):
                        d0 = ev(x); gu, gv = (ev(x + [0, 1e-3, 0]) - d0) / 1e-3, (ev(x + [0, 0, 1e-3]) - d0) / 1e-3
                        l2 = np.maximum(gu ** 2 + gv ** 2, 0.2); st = np.clip(d0 / l2, -0.02, 0.02)
                        x[:, 1] -= st * gu; x[:, 2] -= st * gv
                    iu[1:-1], iv[1:-1] = x[:, 1], np.minimum(x[:, 2], top[1:-1] - 0.002)
                iv[0], iv[-1] = hr - 0.002, hl - 0.002
                us.append(np.r_[u[:k + 1], wr - 0.002, np.minimum(ia + 0.012, wr - 0.006), iu, -np.minimum(ia + 0.012, wl - 0.006), -wl + 0.002, u[k + 1:]])
                vs.append(np.r_[v[:k + 1], hr, hr, iv, hl, hl, v[k + 1:]])
                us[-1][-1], vs[-1][-1] = us[-1][0], vs[-1][0]
            return np.array(us), np.array(vs)

        def off(which, u, v, R=0.0):
            u, v = np.asarray(u, float), np.asarray(v, float)
            o = np.zeros(u.size, np.float32)
            L.ends(i, which, u.size, F32(np.stack([u.ravel(), v.ravel()], 1)), float(R), o)
            return o.reshape(u.shape).astype(float)

        width = float(np.mean(n['e0'] + n['e1']))
        if kind in (BOARD, IRON):
            cols = p['cols'] if p['cols'] is not None else int(np.clip(round(width / 0.10) - 1, 0, 3))
            if kind == BOARD and p['cols'] is None and abs(p['cup']) * 1.0 > 0.002 and width > 0.08:
                cols = max(cols, 1)
            ring = lambda s: ring_board(s, cols)[:2]
        elif kind == HALF:
            sides = p['cols'] or 8
            ring = lambda s: ring_half(s, sides)
        elif kind == TROUGH:
            ring = lambda s: ring_trough(s, p['cols'] or 9)
        else:
            sides = p['cols'] or (7 if kind == ROPE else int(np.clip(round(np.pi * width / 0.045), 8, 16)))
            ring = lambda s: ring_log(s, sides)
        U, V = ring(S)
        W = np.zeros((m * U.shape[1], 3), np.float32)
        L.place(i, len(W), F32(np.stack([np.repeat(S, U.shape[1]), U.ravel(), V.ravel()], 1)), W)
        W = W.reshape(m, U.shape[1], 3).astype(float)
        arc = np.r_[0, np.cumsum(np.maximum(np.hypot(np.diff(U, axis=1), np.diff(V, axis=1)).mean(0), 0.0015))]
        # 两头各让出多少
        lim = []
        for w in range(2):
            e = p['e'][w]
            k = 0 if w == 0 else -1
            o = off(w, U[k, :-1], V[k, :-1], n['e1'][k] if kind in (LOG, HALF, TROUGH) else 0.0)
            lim.append((o, float(o.max()) + e['bev'] + (0.012 if e['kind'] == SNAP else 0.0) if e['kind'] != HID else 0.0))
        a, b = lim[0][1], Ln - lim[1][1]
        assert b > a, '%s 第 %d 根太短了（%.2f 米）' % (self.name, i, Ln)
        ins = (S > a + 0.012) & (S < b - 0.012)
        rows = np.r_[0, simplify(W[ins], p['tol'], S[ins], 0.60) + 1, ins.sum() + 1] if ins.sum() > 1 else np.array([0, 1])
        Sin = np.r_[a, S[ins], b]
        s = Sin[rows]
        # 斜着插进水里的：水面上下多留几圈点（倒影那一遍要把水下的点压到水面上，圈太稀，倒影的根就对不上）
        for w in self.waters:
            t = n['t'].mean(0)
            if w[2] > 0.5 and abs(t[1]) > 0.10 and abs(t[1]) < 0.9985:
                y = np.interp(Sin, n['s'], n['c'][:, 1]) - w[1]
                x = np.flatnonzero((y > -0.50) & (y < 0.06))
                if len(x) > 2 and y.min() < -0.05 and y.max() > 0.05:
                    want = Sin[x[0]] + np.arange(0, Sin[x[-1]] - Sin[x[0]], 0.19)
                    add = [z for z in want if np.abs(s - z).min() > 0.09]
                    s = np.sort(np.r_[s, add])
        u, v = ring(s)
        body = [(np.stack([np.full(u.shape[1], s[k]), u[k], v[k]], 1), arc) for k in range(len(s))]
        nominal = (n['e1'][0], n['e1'][-1])

        def cap(w):
            """从身子最后一圈往外、往里收"""
            e, k = p['e'][w], 0 if w == 0 else -1
            R = nominal[w] if kind in (LOG, HALF, TROUGH) else 0.0
            sgn = lambda o: o if w == 0 else Ln - o
            out, tag = [], []
            if e['kind'] == HID:
                return out, tag
            uu, vv = [x[0] for x in ring([s[k]])]
            if e['kind'] == SNAP:
                e0, e1, hb = -uu.min(), uu.max(), (vv.max() - vv.min()) / 2
                if kind in (BOARD, IRON):
                    b_ = ring_board([s[k]], cols)[2][0].astype(float)[4:]

                    def cham(u, v):
                        """断口那一圈的四个角也照身子的斜棱收进来，跟身子接得上"""
                        u, v = np.array(u, float), np.array(v, float)
                        for su, sv, bb in ((1, 1, b_[0]), (-1, 1, b_[1]), (-1, -1, b_[2]), (1, -1, b_[3])):
                            e_, h_ = (e1 if su > 0 else e0), (gv[-1] if sv > 0 else -gv[0])
                            du, dv = su * u - (e_ - bb), sv * v - (h_ - bb)
                            m_ = np.where((du > 0) & (dv > 0), np.maximum(du + dv - bb, 0) / 2, 0)
                            u, v = u - su * m_, v - sv * m_
                        return u, v
                    nv = int(np.clip(round(2 * hb / 0.014), 2, 4 if p['tips'] >= 20 else 3)) + 1
                    gv = np.linspace(vv.min(), vv.max(), nv)
                    fu = np.linspace(-e0, e1, max(int((e0 + e1) / 0.002), 12) + 1)
                    fo = np.stack([off(w, fu, np.full(len(fu), y)) for y in gv], 1)
                    tl = 0.004
                    while True:                                    # 茬尖、裂口底都落在点上
                        gu = fu[np.r_[0, simplify(np.stack([np.repeat(fu[:, None], nv, 1), fo, fo * 0], 2), tl, fu, 0.03), len(fu) - 1]]
                        if len(gu) <= p['tips']: break
                        tl *= 1.25
                    nu = len(gu)
                    pu = np.r_[-e0, gu, np.full(nv - 1, e1), gu[::-1][1:], np.full(nv - 2, -e0)]
                    pv = np.r_[gv[1], np.full(nu, gv[0]), gv[1:], np.full(nu - 1, gv[-1]), gv[::-1][1:-1]]
                    # 绕着走到哪儿：跟身子那一圈对上
                    c2, c3, c0, c1 = (arc[0] + arc[1]) / 2, (arc[2 + cols] + arc[3 + cols]) / 2, (arc[4 + cols] + arc[5 + cols]) / 2, (arc[-3] + arc[-2]) / 2
                    f = (gu + e0) / (e0 + e1); g = (gv - gv[0]) / (gv[-1] - gv[0])
                    aw = np.r_[0, c2 + (c3 - c2) * f, c3 + (c0 - c3) * g[1:], c0 + (c1 - c0) * (1 - f[::-1][1:]), c1 + (arc[-1] - c1) * (1 - g[::-1][1:-1]) / (1 - g[1]) if nv > 2 else np.zeros(0)]
                    if nv > 2:
                        aw[-1] = arc[-1]
                    dense_w = aw
                    pu, pv = cham(pu, pv)
                    o = off(w, pu, pv)
                    base_o = lim[w][1]
                    for t in ((0.0, 0.55, 1.0) if e['deep'] > 0.30 else (0.0, 1.0)):      # 板是平的，短茬中间不用再切一刀
                        out.append((np.stack([sgn(base_o + (o - base_o) * t), pu, pv], 1), dense_w)); tag.append(-1)
                    G = cham(*np.meshgrid(gu, gv, indexing='ij'))
                    go = off(w, G[0], G[1])
                    return out, tag, (np.stack([sgn(go), G[0], G[1]], 2))
                ns = int(np.clip(round(2 * np.pi * nominal[w] / 0.013), 10, 40))
                g = np.linspace(0, 2 * np.pi, ns + 1) - np.pi / 2
                r = np.zeros(ns + 1, np.float32)
                L.radii(i, ns + 1, F32(np.full(ns + 1, s[k])), F32(g), r)
                r[-1] = r[0]
                pu, pv = r * np.cos(g), r * np.sin(g)
                if kind == HALF:
                    pv = np.minimum(pv, vv.max())
                aw = np.linspace(0, arc[-1], ns + 1)
                o = off(w, pu, pv, R); o[-1] = o[0]
                for t in (0.0, 0.55, 1.0):
                    out.append((np.stack([sgn(lim[w][1] + (o - lim[w][1]) * t), pu, pv], 1), aw)); tag.append(-1)
                for q in (0.70, 0.38, 0.0):
                    a_, b_ = pu * q, pv * q + (0 if kind != HALF else (1 - q) * pv.min() * 0.35)
                    o = off(w, a_, b_, R); o[-1] = o[0]
                    out.append((np.stack([sgn(o), a_, b_], 1), aw)); tag.append(w)
                return out, tag
            o = off(w, uu, vv, R)
            out.append((np.stack([sgn(o + e['bev']), uu, vv], 1), arc)); tag.append(-1)
            cu, cv = (uu.min() + uu.max()) / 2, (vv.min() + vv.max()) / 2
            half_u, half_v = (uu.max() - uu.min()) / 2, (vv.max() - vv.min()) / 2
            iu, iv = cu + (uu - cu) * max(1 - e['bev'] / half_u, 0.5), cv + (vv - cv) * max(1 - e['bev'] / half_v, 0.5)
            rings = [(iu, iv)]
            if e['bev'] > 0.0055 and kind in (BOARD, LOG, HALF, TROUGH):
                b7 = e['bev'] * 0.293
                mu, mv = cu + (uu - cu) * max(1 - b7 / half_u, 0.5), cv + (vv - cv) * max(1 - b7 / half_v, 0.5)
                o = off(w, mu, mv, R); o[-1] = o[0]
                out.append((np.stack([sgn(o + b7), mu, mv], 1), arc)); tag.append(-1)
            if e['kind'] == ROT:
                rings += [(cu + (iu - cu) * q, cv + (iv - cv) * q) for q in ((0.80, 0.55, 0.28) if kind != BOARD else (0.72, 0.36))]
            elif kind == LOG and nominal[w] > 0.05 or e['kind'] == AXE:
                rings += [(cu + (iu - cu) * 0.5, cv + (iv - cv) * 0.5)]
            rings.append((np.full(len(uu), cu), np.full(len(uu), cv)))
            for a_, b_ in rings:
                o = off(w, a_, b_, R)
                o[-1] = o[0]
                out.append((np.stack([sgn(o), a_, b_], 1), arc)); tag.append(w)
            return out, tag
        head, tail = cap(0), cap(1)
        loops, tags = [], []                                       # tags[k] = 第 k 圈到第 k+1 圈之间是什么
        for (q, t) in reversed(list(zip(head[0], head[1]))):
            loops.append(q); tags.append(t)
        tags = [x for x in tags]
        for q in body:
            loops.append(q); tags.append(-1)
        for q, t in zip(tail[0], tail[1]):
            tags[-1] = t; loops.append(q); tags.append(t)
        tags = tags[:-1]
        grids = [(w, x[2]) for w, x in ((0, head), (1, tail)) if len(x) > 2]
        return loops, tags, grids

    def _mesh(self, L, i):
        """返回 局部点、世界点、三角（几何编号）、每个三角角上的展开坐标（米）、每个三角属于哪一片、哪一条带、哪一行"""
        p = self.parts[i]
        if p['kind'] == SHEET:
            v, f = self.sheets[i]
            nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            f = np.where((nn[:, 1] < 0)[:, None], f[:, ::-1], f)
            uv = v[:, [0, 2]]
            return v, v, f, uv[f], np.zeros(len(f), int), np.zeros(len(f), int), np.zeros(len(f), int)
        if p['kind'] == MAT:
            (v, f), (lp, uv, c) = self.sheets[i], p['cloth']
            return lp, v, f, uv, c, np.zeros(len(f), int), np.zeros(len(f), int)
        if p['kind'] == ROCK:
            return self._stone(L, i)
        loops, tags, grids = self._loops(L, i)
        pts, ids, w = [], [], []
        k = 0
        for q, a in loops:
            n = len(q) - 1
            same = np.ptp(q[:, 1:], axis=0).max() < 1e-7
            pts.append(q[:1] if same else q[:-1])
            ids.append(np.zeros(n + 1, int) + k if same else np.r_[np.arange(n), 0] + k)
            w.append(a)
            k += 1 if same else n
        tri, uv, chart, band, row = [], [], [], [], []
        for j in range(len(loops) - 1):
            A, B, wa, wb = ids[j], ids[j + 1], w[j], w[j + 1]
            qa, qb = loops[j][0], loops[j + 1][0]
            a = b = 0
            na, nb = len(A) - 1, len(B) - 1
            t = tags[j]
            while a < na or b < nb:
                go_a = b >= nb or (a < na and wa[a + 1] <= wb[b + 1] + 1e-9)
                if go_a:
                    T, C_ = (A[a], A[a + 1], B[b]), ((qa[a], wa[a]), (qa[a + 1], wa[a + 1]), (qb[b], wb[b]))
                    a += 1
                else:
                    T, C_ = (A[a], B[b + 1], B[b]), ((qa[a], wa[a]), (qb[b + 1], wb[b + 1]), (qb[b], wb[b]))
                    b += 1
                if len(set(T)) < 3:
                    continue
                tri.append(T)
                uv.append([(x[0], y) for x, y in C_] if t < 0 else [(x[1], x[2]) for x, _ in C_])
                chart.append(t)
                band.append(0.5 * (min(y for _, y in C_) + max(y for _, y in C_)))
                row.append(0.5 * (min(x[0] for x, _ in C_) + max(x[0] for x, _ in C_)))
        pts = np.concatenate(pts)
        for which, g in grids:                                     # 撕断的茬：一格一格的高低，边上和最后一圈接着
            nu, nv = g.shape[:2]
            base = len(pts)
            flat = g.reshape(-1, 3)
            # 边上的点用已有的
            idx = np.arange(nu * nv).reshape(nu, nv) + base
            have = {}
            q = loops[0][0] if which == 0 else loops[-1][0]
            iq = ids[0] if which == 0 else ids[-1]
            for z, x in zip(iq, q):
                have[(round(x[1] * 1e5), round(x[2] * 1e5))] = z
            for x in range(nu):
                for y in range(nv):
                    if x in (0, nu - 1) or y in (0, nv - 1):
                        z = have.get((round(g[x, y, 1] * 1e5), round(g[x, y, 2] * 1e5)))
                        assert z is not None, '断茬的边对不上'
                        idx[x, y] = z
            pts = np.concatenate([pts, flat])
            for x in range(nu - 1):
                for y in range(nv - 1):
                    q4 = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]
                    for T in ((0, 1, 2), (0, 2, 3)):
                        c = [q4[z] for z in (T if which == 1 else T[::-1])]
                        tri.append([idx[z] for z in c]); uv.append([(g[z][1] * 1.35, g[z][2] * 1.35) for z in c]); chart.append(which); band.append(0.0); row.append(0.0)
        world = np.zeros((len(pts), 3), np.float32)
        L.place(i, len(pts), F32(pts), world)
        return pts, world.astype(float), np.array(tri), np.array(uv, float), np.array(chart), np.array(band), np.array(row)

    def _stone(self, L, i):
        """方盒子六面各铺一张格子，每个点往里收到石头面上"""
        p = self.parts[i]
        n = p['nodes']
        h = np.array([p['L'] / 2, float(n['e1'].mean()), float(n['hb'].mean())])
        N = np.maximum(np.round(p['cols'] * (h / h.max()) ** 0.8), 3).astype(int)
        have, pts, tri, uv, chart = {}, [], [], [], []
        for ax in range(3):
            for sg in (1, -1):
                b, c = [(1, 2), (2, 0), (0, 1)][ax]
                gb, gc = [np.sin(np.linspace(-1, 1, N[q] + 1) * np.pi / 2 * 0.86) / np.sin(np.pi / 2 * 0.86) for q in (b, c)]
                idx = np.zeros((N[b] + 1, N[c] + 1), int)
                for x in range(N[b] + 1):
                    for y in range(N[c] + 1):
                        q = np.zeros(3); q[ax] = sg; q[b] = gb[x]; q[c] = gc[y]
                        key = tuple(np.round(q * 1e5).astype(int))
                        if key not in have:
                            have[key] = len(pts); pts.append(q * h)
                        idx[x, y] = have[key]
                for x in range(N[b]):
                    for y in range(N[c]):
                        q4 = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]
                        for T in ((0, 1, 2), (0, 2, 3)):
                            t = [q4[z] for z in (T if sg > 0 else T[::-1])]
                            tri.append([idx[z] for z in t]); uv.append([(gb[z[0]] * h[b] * 0.9, gc[z[1]] * h[c] * 0.9) for z in t]); chart.append(ax * 2 + (sg < 0))
        q = np.array(pts)
        core = np.clip(q, -(h - h.min() * 0.98), h - h.min() * 0.98)
        d = q - core; l = np.linalg.norm(d, axis=1, keepdims=True); d /= l
        lo, hi = np.zeros(len(q)), np.full(len(q), 1.8 * h.min())
        ev = lambda t: (lambda z, o: (L.shape(i, len(z), F32(z + [h[0], 0, 0]), o), o.astype(float))[1])(core + d * t[:, None], np.zeros(len(q), np.float32))
        for _ in range(18):
            m = (lo + hi) / 2; f = ev(m); lo, hi = np.where(f < 0, m, lo), np.where(f < 0, hi, m)
        loc = core + d * lo[:, None] + [h[0], 0, 0]
        world = np.zeros((len(loc), 3), np.float32)
        L.place(i, len(loc), F32(loc), world)
        z = np.zeros(len(tri))
        return loc, world.astype(float), np.array(tri), np.array(uv, float), np.array(chart), z, z

    # ---------------- 全部拼到一起 ----------------

    def settle(self, quiet=True):
        """绳子从木头里穿过去的地方推出来，贴着面走。两头故意藏进木头里的不动；挤在两根木头当中、推不出来的也不动，反正看不见"""
        ropes, wood = [p for p in self.parts if p['kind'] == ROPE], [p for p in self.parts if p['kind'] in (BOARD, LOG, HALF, TROUGH, ROCK)]
        if not ropes or not wood:
            return self
        L, box = self._load(), []
        for q in wood:
            n = q['nodes']; w = float(max(n['e0'].max(), n['e1'].max(), n['hb'].max())) + 0.08
            box.append((q['id'], n['c'].min(0) - w, n['c'].max(0) + w))

        def dist(X):
            best = np.full(len(X), 9.0)
            for i, lo, hi in box:
                m = np.flatnonzero(((X > lo) & (X < hi)).all(1))
                if len(m):
                    o = np.zeros(len(m), np.float32); L.solid(i, len(m), F32(X[m]), o); best[m] = np.minimum(best[m], o)
            return best
        for p in ropes:
            n, r = p['nodes'], float(np.mean(p['nodes']['e1']))
            s = np.linspace(0, p['L'], max(int(p['L'] / 0.008), 8) + 1)
            X0 = np.stack([np.interp(s, n['s'], n['c'][:, k]) for k in range(3)], 1); X = X0.copy()
            d = dist(X)
            free = np.ones(len(s), bool)                               # 两头故意藏着的
            for order in (range(len(s)), range(len(s) - 1, -1, -1)):
                for i in order:
                    if d[i] > 0 or abs(s[i] - s[order[0]]) > 0.09: break
                    free[i] = False
            bad = (d < 0.50 * r) & free
            if not bad.any():
                continue
            near = np.array([np.abs(s[i] - s[bad]).min() < 0.045 for i in range(len(s))]) & free
            idx = np.flatnonzero(near)
            for it in range(30):
                d = dist(X[idx]); h = 0.0025; low = d < 0.85 * r
                if it > 4 and not low.any(): break
                j = idx[low]
                if len(j):
                    E = np.concatenate([X[j] + h * e for e in np.concatenate([np.eye(3), -np.eye(3)])])
                    v = dist(E).reshape(6, -1); g = np.stack([v[k] - v[k + 3] for k in range(3)], 1)
                    X[j] += unit(g) * np.clip(0.85 * r - d[low], 0, 0.007)[:, None]
                if it < 26:                                             # 顺一顺，别推成锯齿
                    m = idx[(idx > 0) & (idx < len(s) - 1)]; X[m] += 0.22 * (X[m - 1] + X[m + 1] - 2 * X[m])
            stuck = np.zeros(len(s)); d = dist(X[idx])
            stuck[idx[(d < 0.15 * r) | (np.linalg.norm(X[idx] - X0[idx], axis=1) > 0.14)]] = 1
            stuck = np.clip(np.convolve(stuck, [0.34, 0.67, 1, 0.67, 0.34], 'same'), 0, 1)[:, None]
            X = X * (1 - stuck) + X0 * stuck
            tail = X[-1] - X0[-1]
            for q in ropes:                                             # 绳头散开的那几股跟着走
                if q is not p and q['L'] < 0.25 and np.linalg.norm(q['nodes']['c'][0] - X0[-1]) < 0.03:
                    q['nodes']['c'] += tail
            q_, c, t, a_, b_, Ln = curve(X, [0.13, 0.31, 0.94], 0.012)
            m = np.zeros(len(q_), NODE); m['s'], m['c'], m['t'], m['a'], m['b'] = q_, c, t, a_, b_
            for k in ('e0', 'e1', 'hb'): m[k] = np.interp(q_ / Ln * p['L'], n['s'], n[k])
            if not quiet:
                print('      绳子 %d：%d 厘米从木头里推出来，还有 %d 厘米夹在缝里' % (p['id'], round(bad.sum() * 0.8), round((stuck[bad] > 0.9).sum() * 0.8)))
            p['nodes'], p['L'] = m, Ln
        return self

    def build(self, cull=True, quiet=False):
        self.settle(quiet)
        L = self._load()
        lp, wp, f, uv, ch, bd, rw, prt, n0 = [], [], [], [], [], [], [], [], 0
        for i, p in enumerate(self.parts):
            a, b, t, c, h, d, r = self._mesh(L, i)
            lp.append(a); wp.append(b); f.append(t + n0); uv.append(c); ch.append(h); bd.append(d); rw.append(r); prt.append(np.full(len(t), i))
            n0 += len(a)
        lp, wp, f, uv, ch, bd, rw, prt = [np.concatenate(x) for x in (lp, wp, f, uv, ch, bd, rw, prt)]
        fn = np.cross(wp[f[:, 1]] - wp[f[:, 0]], wp[f[:, 2]] - wp[f[:, 0]])
        ok = np.linalg.norm(fn, axis=1) > 1e-10
        f, uv, ch, bd, rw, prt, fn = [x[ok] for x in (f, uv, ch, bd, rw, prt, fn)]
        cn = corner_normals(wp, f, fn)
        L.tree(len(f), F32(wp[f].reshape(-1, 9)), np.ascontiguousarray(prt, np.int32))
        vis = np.ones(len(f), np.float32)
        if cull:
            L.seen(len(f), F32(wp[f].reshape(-1, 9)), F32(unit(fn)), 40, 2.5, vis)
            keep = vis > 0.012
            for i, p in enumerate(self.parts):
                if p['keep']:
                    keep[prt == i] = True
            if self.deep is not None:
                keep &= wp[f][:, :, 1].max(1) > self.deep
            if not quiet:
                print('    %d 根，%d 面，藏在里头的去掉 %d 面' % (len(self.parts), len(f), (~keep).sum()))
                if os.environ.get('COUNT'):
                    n_ = np.bincount(prt[keep], minlength=len(self.parts))
                    for i in np.argsort(-n_)[:14]:
                        print('      第 %d 根（%s）%d 面，长 %.2f' % (i, 'BLHRISTKM'[self.parts[i]['kind']], n_[i], self.parts[i]['L']))
            f, uv, ch, bd, rw, prt, cn = [x[keep] for x in (f, uv, ch, bd, rw, prt, cn)]
        self.m = dict(lp=lp, wp=wp, f=f, uv=uv, ch=ch, bd=bd, rw=rw, prt=prt, cn=cn)
        L.tree(len(f), F32(wp[f].reshape(-1, 9)), np.ascontiguousarray(prt, np.int32))
        return self

    def _charts(self):
        """一根木头的身子摊成一条或几条：中间整条都看不见的带子去掉，省贴图"""
        m, out, self.fine = self.m, [], []
        top = max([w[1] for w in self.waters if w[2] > 0.5 and w[0][1] > 0.99], default=-1e9) - 0.06      # 水面底下看不见，少给点像素
        P = m['wp'][m['f']]
        n = unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
        wet, dn = P[:, :, 1].max(1) < top, n[:, 1] < -0.55
        sets = []
        for i in np.unique(m['prt']):
            mine, p = np.flatnonzero(m['prt'] == i), self.parts[i]
            for c in np.unique(m['ch'][mine]):
                g = mine[m['ch'][mine] == c]
                w = wet[g] if p['deep'] < 1 and wet[g].sum() > 6 else np.zeros(len(g), bool)
                d = dn[g] & ~w if p['under'] < 1 and c < 0 else np.zeros(len(g), bool)
                for q, k in ((~w & ~d, 1.0), (w, p['deep']), (d, p['under'])):
                    if q.any():
                        sets.append((i, c, g[q], k * p['dens'] * (p['cap'][int(c)] if c in (0, 1) else 1.0)))
        for i, c, g, k in sets:
            n0 = len(out)
            for _ in (0,):
                if c >= 0 or self.parts[i]['kind'] == SHEET:
                    out.append(g); continue
                u = m['uv'][g]
                lo, hi = u[:, :, 1].min(1), u[:, :, 1].max(1)
                for a in runs(lo, hi, 0.004):
                    h = g[a]
                    u2 = m['uv'][h]
                    for b in runs(u2[:, :, 0].min(1), u2[:, :, 0].max(1), 0.25):
                        out.append(h[b])
            self.fine += [k] * (len(out) - n0)
        return out

    def pack(self, size, pad=4, quiet=False):
        """排贴图：二分着找最大的细度"""
        charts, m = self._charts(), self.m
        dens = np.array(self.fine)

        def cut(rho):
            """太长的条子从中间断开"""
            out = []
            for c, d in zip(charts, dens):
                u = m['uv'][c]
                x0, x1 = u[:, :, 0].min(), u[:, :, 0].max()
                k = int(np.ceil((x1 - x0) * rho * d / (size - 2 * pad - 2)))
                if k <= 1:
                    out.append((c, d)); continue
                mid = u[:, :, 0].mean(1)
                q = np.clip(((mid - x0) / (x1 - x0) * k).astype(int), 0, k - 1)
                out += [(c[q == z], d) for z in range(k) if (q == z).any()]
            return out

        def rects(cs, rho):
            r = np.zeros((len(cs), 2))
            for i, (c, d) in enumerate(cs):
                u = m['uv'][c].reshape(-1, 2)
                r[i] = np.maximum((u.max(0) - u.min(0)) * rho * d, 1.0) + 2 * pad
            return np.ceil(r)
        area = sum(np.ptp(m['uv'][c].reshape(-1, 2), axis=0).prod() * d * d for c, d in zip(charts, dens))
        hi = size / np.sqrt(area)
        lo, best = hi * 0.45, None
        while hi / lo > 1.012 or best is None:
            rho = (lo * hi) ** 0.5
            cs = cut(rho)
            r = rects(cs, rho)
            at = maxrects(r, size) if r[:, 0].max() <= size and r.sum(1).max() < 2 * size else None
            if at is None:
                hi = rho
                if hi < 20:
                    raise RuntimeError('排不下')
                if best is None and hi / lo < 1.02:
                    lo *= 0.7
            else:
                lo, best = rho, (rho, cs, at)
        rho, cs, at = best
        out = np.zeros((len(m['f']), 3, 2))
        cid = np.zeros(len(m['f']), int)
        for i, ((c, d), (x, y, rot_)) in enumerate(zip(cs, at)):
            u = m['uv'][c]
            q = (u - u.reshape(-1, 2).min(0)) * rho * d + pad
            if rot_:
                q = q[:, :, ::-1]
            out[c] = (q + [x, y]) / size
            cid[c] = i
        self.rho, m['tuv'], m['cid'] = rho, out, cid
        used = sum(np.ptp(m['uv'][c].reshape(-1, 2), axis=0).prod() * (d * rho) ** 2 for c, d in cs) / size ** 2
        if not quiet:
            print('    展开 %d 片，一米 %.0f 个像素，用上 %.0f%%' % (len(cs), rho, used * 100))
        return self

    def weld(self):
        """拆开的角合起来：同一点、同一片、同一处贴图、同一个朝向的才算一个点"""
        m = self.m
        key = np.concatenate([m['f'].reshape(-1, 1), m['cid'].repeat(3)[:, None], np.round(m['tuv'].reshape(-1, 2) * 65536).astype(int), np.round(m['cn'].reshape(-1, 3) * 512).astype(int)], 1)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        f = inv.reshape(-1, 3)
        g = m['f'].reshape(-1)[first]
        v, n, uv, lp = m['wp'][g], m['cn'].reshape(-1, 3)[first], m['tuv'].reshape(-1, 2)[first], m['lp'][g]
        t = lib.tangents(v, f, uv, n)
        m.update(V=v.astype(np.float32), N=n.astype(np.float32), T=t, UV=uv.astype(np.float32), LP=lp, F=f.astype(np.int32))
        return self

    def cook(self, size, fine=2, rays=28):
        m = self.m
        L = kernel()
        F, col = m['F'], lambda a, k: F32(a[m['F']].reshape(len(m['F']), -1)[:, :k])
        out, mask = np.zeros((size * size, 12), np.float32), np.zeros(size * size, np.uint8)
        L.cook(size, fine, len(F), col(m['UV'], 6), np.ascontiguousarray(m['prt'], np.int32), col(m['LP'], 9), col(m['V'], 9), col(m['N'], 9), col(m['T'], 12), rays, 1.5 * fine, out, mask)
        self.tex, self.mask = out, mask.astype(bool)
        return self

    def save(self, folder, size):
        at = np.flatnonzero(self.mask)
        self.full = lib.write_maps(self.name, os.path.join(folder, 'tex'), size, 1, [(at, self.tex[at])])
        m, pieces = self.m, []
        for q in sorted({p['piece'] for p in self.parts}):
            mine = np.array([self.parts[i]['piece'] == q for i in m['prt']])
            if mine.any():
                a, f = lib.used(dict(v=m['V'], n=m['N'], t=m['T'], uv=m['UV']), m['F'][mine])
                a['v'] = a['v'] - np.float32(self.origin)
                pieces.append((self.name + q, dict(a, f=f)))
        lib.write_glb(os.path.join(folder, 'models', self.name + '.glb'), self.name, pieces)
        for n, d in pieces:
            print('    %s：%d 面，%d 点，%s 米' % (n, len(d['f']), len(d['v']), ' × '.join('%.2f' % x for x in np.ptp(d['v'], axis=0))))

    def make(self, size=2048, fine=2, rays=28, folder=None):
        t = time.time()
        self.build().pack(size).weld().cook(size, fine, rays).save(folder or os.path.join(OUT, 'kit'), size)
        print('%s 好了，%.0f 秒' % (self.name, time.time() - t))
        return self

    def peek(self, path, at=(0, 0.6, 0), view=3.2, turns=(0,), w=960, h=540, foot=0.3, tilt=0.055, mode=0, tex=False):
        """不进引擎先看一眼：mode 0 灰的，1 涂黑"""
        m, L, ims = self.m, kernel(), []
        nrm = F32(m['cn'].reshape(-1, 9))
        tuv = F32(m['tuv'].reshape(-1, 6)) if tex else None
        T = F32(self.tex.reshape(-1, 12)[:, 5:8] @ [0.2126, 0.7152, 0.0722]) if tex else None
        for a in turns:
            o = np.zeros(w * h, np.float32)
            L.peek(w, h, F32(at), view, foot, np.radians(a), tilt, mode, nrm.ctypes.data, tuv.ctypes.data if tex else None, int(np.sqrt(len(T))) if tex else 0, T.ctypes.data if tex else None, o)
            ims.append(lib.film(o.reshape(h, w)))
        Image.fromarray((np.concatenate(ims, 0) * 255).astype(np.uint8)).save(path)


# ---------------- 小工具 ----------------

def simplify(W, tol, s, gap):
    """一圈一圈里挑哪几圈留下：每一列都不许偏出 tol，隔 gap 米至少留一圈。返回下标（不含两头）"""
    keep, todo = set(), [(0, len(W) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        t = ((s[a + 1:b] - s[a]) / (s[b] - s[a]))[:, None, None]
        d = np.linalg.norm(W[a + 1:b] - (W[a] * (1 - t) + W[b] * t), axis=2).max(1)
        k = int(np.argmax(d))
        if d[k] > tol:
            k += a + 1
        elif s[b] - s[a] > gap:
            k = int(np.argmin(np.abs(s - (s[a] + s[b]) / 2)))
        else:
            continue
        keep.add(k); todo += [(a, k), (k, b)]
    return np.array(sorted(keep), int)


def runs(lo, hi, gap):
    """一段一段连着的归成一堆：lo、hi 是每个的两头，断开超过 gap 才算两堆"""
    o = np.argsort(lo)
    out, cur, end_ = [], [o[0]], hi[o[0]]
    for k in o[1:]:
        if lo[k] > end_ + gap:
            out.append(np.array(cur)); cur, end_ = [], -1e9
        cur.append(k); end_ = max(end_, hi[k])
    return out + [np.array(cur)]


def corner_normals(v, f, fn, hard=62.0):
    """每个三角的每个角朝哪边：大面说了算（按面积算），转过 hard 度的不掺和"""
    p, un, area = v[f], unit(fn), np.linalg.norm(fn, axis=1)
    out = np.zeros((len(f), 3, 3))
    ang = np.zeros((len(f), 3))
    for k in range(3):
        a, b = unit(p[:, (k + 1) % 3] - p[:, k]), unit(p[:, (k + 2) % 3] - p[:, k])
        ang[:, k] = np.arccos(np.clip((a * b).sum(1), -1, 1))
    flat, own = f.reshape(-1), np.repeat(np.arange(len(f)), 3)
    o = np.argsort(flat, kind='stable')
    cuts = np.r_[0, np.flatnonzero(np.diff(flat[o])) + 1, len(o)]
    c = np.cos(np.radians(hard))
    wt = (area[:, None] * ang).reshape(-1)
    res = np.zeros((len(flat), 3))
    for a, b in zip(cuts[:-1], cuts[1:]):
        g = o[a:b]
        n = un[own[g]]
        M = (n @ n.T) > c
        res[g] = (M * wt[g][None]) @ n
    l = np.linalg.norm(res, axis=1, keepdims=True)
    res = np.where(l > 1e-12, res / np.maximum(l, 1e-12), un[own])
    return res.reshape(-1, 3, 3)


def maxrects(r, size):
    """把一堆长方块排进正方形。返回 [(x, y, 转没转)]，排不下返回 None"""
    order = np.argsort(-(np.maximum(r[:, 0], r[:, 1]) * 1e4 + np.minimum(r[:, 0], r[:, 1])))
    free = np.array([[0, 0, size, size]], float)
    out = [None] * len(r)
    for i in order:
        w, h = r[i]
        best = None
        for rot_ in (0, 1):
            a, b = (h, w) if rot_ else (w, h)
            fits = (free[:, 2] >= a) & (free[:, 3] >= b)
            if not fits.any():
                continue
            dx, dy = free[:, 2] - a, free[:, 3] - b
            score = np.where(fits, np.minimum(dx, dy) * 1e4 + np.maximum(dx, dy), np.inf)
            k = int(np.argmin(score))
            if best is None or score[k] < best[0]:
                best = (score[k], free[k, 0], free[k, 1], a, b, rot_)
        if best is None:
            return None
        _, x, y, a, b, rot_ = best
        out[i] = (x, y, rot_)
        # 从空地里挖掉这一块
        fx, fy, fw, fh = free.T
        hit = (x < fx + fw) & (x + a > fx) & (y < fy + fh) & (y + b > fy)
        F, new = free[hit], [free[~hit]]
        for gx, gy, gw, gh in F:
            if x > gx: new.append([[gx, gy, x - gx, gh]])
            if x + a < gx + gw: new.append([[x + a, gy, gx + gw - x - a, gh]])
            if y > gy: new.append([[gx, gy, gw, y - gy]])
            if y + b < gy + gh: new.append([[gx, y + b, gw, gy + gh - y - b]])
        free = np.concatenate([np.array(q, float).reshape(-1, 4) for q in new])
        free = free[(free[:, 2] >= 8) & (free[:, 3] >= 8)]
        # 被别的整个盖住的不要
        if len(free) > 1:
            X0, Y0, X1, Y1 = free[:, 0], free[:, 1], free[:, 0] + free[:, 2], free[:, 1] + free[:, 3]
            inn = (X0[:, None] >= X0[None]) & (Y0[:, None] >= Y0[None]) & (X1[:, None] <= X1[None]) & (Y1[:, None] <= Y1[None])
            np.fill_diagonal(inn, False)
            same = inn & inn.T
            drop = (inn & ~same).any(1) | np.triu(same).any(0)
            free = free[~drop]
    return out
