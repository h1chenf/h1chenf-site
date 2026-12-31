"""把编好的形状函数接进 Python：先看一眼、淋雨、建网格、展开、烘贴图、写 .glb。"""
import ctypes as C, hashlib, json, os, re, struct, subprocess, sys, threading
import numpy as np
from PIL import Image
import cpu          # 换了机器就把编好的扔掉重编

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('TAPER_PROPS', '/tmp/taper-props')
F = np.ctypeslib.ndpointer(np.float32, flags='C')
I = np.ctypeslib.ndpointer(np.int32, flags='C')
ONE = threading.Lock()         # 减面的库里头有全局的数，几个线程一起减会崩、会出坏面：一回只让一个进去
CUT = '// ==== 往下'          # .cpp 里这一行往上是大形：没改就用上次淋好的


def big_shape(file, seen):
    """管大形的那些字：这个文件里 CUT 往上的，加上它在那上头包进来的"""
    s = open(os.path.join(HERE, file), encoding='utf8').read().split(CUT)[0]
    for x in re.findall(r'^\s*#include "([^"]+)"', s, re.M):
        if x not in seen:
            seen.add(x)
            s += big_shape(x, seen)
    return s


class Shape:
    def __init__(self, name, build=True):
        if build:
            subprocess.run([os.path.join(HERE, 'build.sh'), name], check=True)
        self.name = name
        L = self.L = C.CDLL(os.path.join(OUT, name + '.so'))
        f, i = C.c_float, C.c_int
        L.bounds.argtypes = [F]
        L.rain.argtypes = [i, f, i, f, i]
        L.grid.argtypes = [f, f, f, f, i, i, i, F]
        L.settle.argtypes = [i, F, F, f, i]
        L.raster.argtypes = [i, F, i, i, f, I, F]
        L.bake.argtypes = [i, I, F, F, f, f, i, f, F]
        L.look.argtypes = [i, i, f, f, f, f, f, f, i, i, F]
        src = big_shape(name + '.cpp', set())
        os.makedirs(os.path.join(OUT, 'keep'), exist_ok=True)
        path = self.kept = os.path.join(OUT, 'keep', '%s%s-%s.bin' % (name, '@form' + os.environ['TAPER_FORM'] if os.environ.get('TAPER_FORM') else '@' + os.environ['TAPER_COARSE'] if os.environ.get('TAPER_COARSE') else '', hashlib.md5(src.encode()).hexdigest()[:10]))
        if hasattr(L, 'ready'):                              # 每回载进来都要先摆好的（散石头各停在哪儿、弯木头怎么弯）；prepare 用上次存的就不跑了
            L.ready()
        if hasattr(L, 'prepare'):
            L.keep.argtypes = L.recall.argtypes = [C.c_char_p]
            if not L.recall(path.encode()):
                L.prepare()
                for old in os.listdir(os.path.dirname(path)):
                    if old.startswith(os.path.basename(path).rsplit('-', 1)[0] + '-'):
                        os.remove(os.path.join(os.path.dirname(path), old))
                L.keep(path.encode())
            elif hasattr(L, 'woke'):
                L.woke()
        b = np.zeros(6, np.float32)
        L.bounds(b)
        self.lo, self.hi = b[:3], b[3:]

    def rain(self, drops=160000, cell=0.006, steps=700, stick=0.998, seed=1):
        self.L.keep_flow.argtypes = self.L.recall_flow.argtypes = [C.c_char_p]
        path = self.kept and self.kept[:-4] + '-%d-%g-%d-%g-%d.flow' % (drops, cell, steps, stick, seed)
        if path and self.L.recall_flow(path.encode()):
            return
        self.L.rain(drops, cell, steps, stick, seed)
        if path:
            self.L.keep_flow(path.encode())

    def look(self, w=700, h=900, at=None, view=2.1, turn=0.0, tilt=0.10, fine=True, samples=1):
        at = at if at is not None else [(self.lo[0] + self.hi[0]) / 2, (self.lo[1] + self.hi[1]) / 2, 0.0]
        out = np.zeros(w * h, np.float32)
        self.L.look(w, h, *[float(x) for x in at], view, np.radians(turn), tilt, int(fine), samples, out)
        return out.reshape(h, w)

    # ---------------- 网格：形状函数直接落到游戏里跑的面数 ----------------

    def mesh(self, *a, **k):
        """大形没改、写法没改，就用上回减好的（只调颜色的时候省一分钟）。怎么写见 mesh_new"""
        mine = open(os.path.join(HERE, 'lib.py'), encoding='utf8').read()
        mine = mine[mine.index('def mesh_new'):mine.index('# ---------------- 粗芯子')] + mine[mine.index('def biggest'):mine.index('def used')] + open(os.path.join(HERE, 'thin.cpp'), encoding='utf8').read()
        path = self.kept[:-4] + '-mesh%s.npz' % hashlib.md5((mine + repr((a, sorted(k.items()), RIM))).encode()).hexdigest()[:10]
        if os.path.exists(path):
            z = np.load(path)
            return z['v'], z['f']
        v, f = self.mesh_new(*a, **k)
        np.savez(path, v=v, f=f)
        return v, f

    def mesh_new(self, faces, step=0.008, smooth=0.6, close=False, window=None, front=False, thick=False, least=0.02, focus=None, see=(1, 1, 1), careful=False, eye=None, seal=0.0, crumb=0.10):
        """faces = 要多少个三角；step = 问形状的格子多密（米）；smooth = 小于一格的起伏先抹掉，留给贴图；least = 面数不到最大那块几成的零碎不要；
        focus = [(左, 右, 几倍)…]，这几段细看的地方多分些面（绳扣、榫头），别处匀给它；
        see = 减面时三个方向各看重几倍：只从正面看的大件，左右、高低差一点就看得出，前后差一点看不出，写 (1, 1.4, 0.6)，同样的面数轮廓细得多；
        careful = 一条边一条边地挑着并（thin.cpp），慢几秒，轮廓准一倍。'round' 是四面都看得到的件，一面不去；True 是只从正面看的大件，镜头哪儿都看不见的地方先去掉；
        eye = 镜头会从哪几个地方看它：[(x, y, z)…]，件自己的坐标、米。知道摆在哪儿的件照实写，去得干净得多；不写就照一圈方向猜；
        seal = 比这个两倍还窄的缝先抹平（米），缝里的黑留给贴图：一堆东西挨着堆的，面全耗在看不见的缝里；
        crumb = 去掉看不见的面时，多大一片（平米）往下的窟窿补回来：崖壁这样连着的皮留大些，一堆箱子缝多，写小"""
        import fast_simplification as fs
        from scipy.ndimage import gaussian_filter
        from skimage.measure import marching_cubes
        pad = 2 if close else 0
        lo, hi = self.lo.copy(), self.hi.copy()
        for k, (a, b) in (window or {}).items():              # 只取这一截：{0: (从哪, 到哪)}，0、1、2 是 x、y、z
            lo[k], hi[k] = a, b
        n = np.ceil((hi - lo) / step - 1e-3).astype(int) + 1 + 2 * pad
        o = lo - pad * step
        g = np.zeros(int(np.prod(n)), np.float32)
        ask = self.L.grid_limb if thick else self.L.grid        # thick = 网格另照一个函数建：枯树只要粗的那一截（细枝另外扫），路把水面填平
        ask.argtypes = self.L.grid.argtypes
        ask(*[float(x) for x in o], step, int(n[0]), int(n[1]), int(n[2]), g)
        g = g.reshape(n[2], n[1], n[0])
        if seal:                                               # 先胀出去再缩回来：窄缝填上了，别处不动
            from scipy.ndimage import distance_transform_edt
            g = np.minimum(g, seal + 0.75 * step - distance_transform_edt(g < seal).astype(np.float32) * step)
        if smooth:
            g = gaussian_filter(g, smooth, mode='nearest')
        v, f, _, _ = marching_cubes(g, 0.0)
        v = (v[:, ::-1] * step + o).astype(np.float32)          # 出来是 z、y、x
        f = f[:, ::-1].astype(np.int32)
        q = v[f[np.random.default_rng(1).choice(len(f), min(len(f), 4000), replace=False)]]     # 面朝外：顺着面的朝向走一格，格子里的数该变大。不能拿体积的正负来认，只有一张皮的（泥滩）会认反
        m, r = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), (q.mean(1) - o) / step
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
        at = lambda x: g[tuple(np.clip(np.round(x[:, k]).astype(int), 0, n[k] - 1) for k in (2, 1, 0))]
        if (at(r + 1.5 * m) - at(r - 1.5 * m)).sum() < 0:
            f = f[:, ::-1].copy()
        v, f = biggest(v, f, least, bool(careful))
        if careful == 'round':
            v, f = no_hollows(v, f)
        if careful and careful != 'round':
            v, f, w = in_sight(v, f, step, eye, crumb)
            return tidy(*thin(v, f, w, faces, see))
        if front:                                              # 镜头只从前头、上头看：朝后、朝下的面不要
            n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            f = open_side(v, f, (n @ np.array([0.0, 0.34, 0.94])) > -0.35)
        see = np.asarray(see, np.float32)
        v = v * see
        if focus:                                              # 减面看的是差多少米：把要紧的那几段先胀大再减，减完缩回来，面自然往那儿去
            xs = np.linspace(lo[0] - 0.1, hi[0] + 0.1, 4000); k = np.ones_like(xs)
            for a, b, m in focus:
                k = np.maximum(k, 1 + (m - 1) * np.clip((xs - a) / 0.15 + 1, 0, 1) * np.clip((b - xs) / 0.15 + 1, 0, 1))
            X = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(xs))]); kv = np.interp(v[:, 0] / see[0], xs, k)
            v = np.stack([np.interp(v[:, 0] / see[0], xs, X) * see[0], v[:, 1] * kv, v[:, 2] * kv], 1).astype(np.float32)
        if careful == 'round':
            v2, f2 = thin(v, f, np.ones(len(f), np.float32), faces)
        else:
            with ONE:
                v2, f2 = fs.simplify(v, f, target_count=faces, agg=4)
        if focus:
            x = np.interp(v2[:, 0] / see[0], X, xs); kv = np.interp(x, xs, k); v2 = np.stack([x * see[0], v2[:, 1] / kv, v2[:, 2] / kv], 1)
        v2, f2 = tidy(np.asarray(v2, np.float32) / see, np.asarray(f2, np.int32))
        if front:                                              # 背面去掉以后剩下的一星半点，悬在半空，不要
            lab, area = touching(f2, np.arange(len(f2))), np.linalg.norm(np.cross(v2[f2[:, 1]] - v2[f2[:, 0]], v2[f2[:, 2]] - v2[f2[:, 0]]), axis=1) / 2
            v2, f2 = tidy(v2, f2[np.bincount(lab, area)[lab] > 8e-4])
        return v2, f2


    # ---------------- 粗芯子：正面的大件背后是空的，拿它挡光 ----------------

    def heart(self, faces=2400, step=0.022, seal=0.035, inset=0.07, lit=None):
        """里头一颗实心的，比外皮缩进去 inset 米，朝哪边都封着。只取正面的大件背后是空的：逆光从后头漏进来把缝照亮，去面留下的小窟窿里透出天。
        有它在后头挡着，缝里就是黑的。返回点、三角；印出来的那个数该是 0，大了就是芯子快戳到外头来了。
        窄缝是先填上再缩进去的，所以缝里、凹进去的窝里看得见芯子：影子里正好是黑的；晒得着的坡上就是一块一块平平的灰补丁。
        lit 填 (z, y)（米）：比 z 靠镜头的、比 y 高的地方不填缝，减完面再把戳出来的点往里推，芯子一定压在皮底下两公分"""
        import fast_simplification as fs
        from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates
        from skimage.measure import marching_cubes
        n = np.ceil((self.hi - self.lo) / step - 1e-3).astype(int) + 1
        g = np.zeros(int(np.prod(n)), np.float32)
        ask = self.L.grid_limb if hasattr(self.L, 'grid_limb') else self.L.grid
        ask.argtypes = self.L.grid.argtypes
        ask(*[float(x) for x in self.lo], step, int(n[0]), int(n[1]), int(n[2]), g)
        g = np.pad(g.reshape(n[2], n[1], n[0]), 2, constant_values=1.0)
        full = distance_transform_edt(g < seal).astype(np.float32) * step > seal      # 窄缝先填上
        lab, _ = label(~full)                                  # 跟前头、上头的空气连着的才算空，藏在里头的空洞都算实的
        front = np.unique(np.concatenate([lab[-1].ravel(), lab[:, -1].ravel()]))
        full = ~np.isin(lab, front[front > 0])
        if lit is not None:                                    # 晒得着的那半边照真的表皮来，不填缝
            sunny = lambda p: (p[..., 2] > lit[0]) | (p[..., 1] > lit[1])
            gz, gy = np.meshgrid(self.lo[2] + step * (np.arange(g.shape[0]) - 2), self.lo[1] + step * (np.arange(g.shape[1]) - 2), indexing='ij')
            full = np.where(sunny(np.stack([gy, gy, gz], -1))[..., None], g < 0, full)
        full[:2], full[-2:], full[:, :2], full[:, -2:], full[:, :, :2], full[:, :, -2:] = (False,) * 6
        deep = distance_transform_edt(full).astype(np.float32) * step
        v, f, _, _ = marching_cubes(gaussian_filter(inset - deep, 1.2)[::2, ::2, ::2], 0.0)
        v = (v[:, ::-1] * 2 * step + self.lo - 2 * step).astype(np.float32)
        v, f = biggest(v, f[:, ::-1].astype(np.int32), 0.02)
        if ((v[f[:, 0]] * np.cross(v[f[:, 1]], v[f[:, 2]])).sum()) < 0:
            f = f[:, ::-1].copy()
        with ONE:
            v, f = fs.simplify(v, f, target_count=faces, agg=4)
        v, f = tidy(np.asarray(v, np.float32), np.asarray(f, np.int32))
        if lit is not None:                                    # 减面拉直了的地方会从凹处穿出来：哪个三角浅了，就把它的三个点往里推
            near, slope = gaussian_filter(g, 0.6), None
            slope = np.stack(np.gradient(near)[::-1], -1); slope /= np.maximum(np.linalg.norm(slope, axis=-1, keepdims=True), 1e-6)
            at = lambda a, p: map_coordinates(a, ((p - self.lo) / step + 2)[:, ::-1].T, order=1, mode='nearest')
            w = np.random.default_rng(5).dirichlet((1, 1, 1), 24).astype(np.float32); w = np.concatenate([w, np.eye(3, dtype=np.float32)])
            for turn in range(40):
                p = np.einsum('ij,fjk->fik', w, v[f]).reshape(-1, 3); out_ = np.where(sunny(p), at(near, p) + 0.020, 0.0).reshape(len(f), -1)
                bad = out_ > 0
                if not bad.any():
                    break
                back = np.stack([at(slope[..., k], p) for k in range(3)], -1).reshape(len(f), -1, 3)
                push, much = np.zeros_like(v), np.zeros(len(v), np.float32) + 1e-6
                for k in range(3):
                    m = np.where(bad, w[None, :, k], 0.0); np.add.at(push, f[:, k], -(back * (m * np.maximum(out_, 0.004))[..., None]).sum(1)); np.add.at(much, f[:, k], m.sum(1))
                v = (v + 1.3 * push / much[:, None]).astype(np.float32)
            print('    芯子晒得着的那半边推了 %d 回，还浅的 %.2f%%' % (turn, 100 * bad.mean()))
        q = np.random.default_rng(3).dirichlet((1, 1, 1), len(f) * 12).astype(np.float32)
        p = np.einsum('ij,ijk->ik', q, v[np.repeat(f, 12, 0)]).astype(np.float32)
        d = map_coordinates(deep, ((p - self.lo) / step + 2)[:, ::-1].T, order=1)
        print('    粗芯子 %d 个三角，离外皮不到一公分的 %.2f%%' % (len(f), 100 * (d < 0.01).mean()))
        return v, f


    # ---------------- 细枝：顺着走一圈一圈扫出来，面数全花在看得见的弯上 ----------------

    def sweep(self, dens=620.0, dens_thin=330.0):
        """返回 [(点, 三角, 条子上的位置（像素）, 条子多长多高, 拆开以前是哪个点)…]，一根枝一条"""
        i, f = C.c_int, C.c_float
        self.L.tubes.argtypes = [F, i]
        self.L.around.argtypes = [i, F, F]
        self.L.ask.argtypes = [i, F, F]
        n = self.L.tubes(np.zeros(12, np.float32), 0)
        T = np.zeros(n * 12, np.float32)
        self.L.tubes(T, n)
        T = T.reshape(n, 12)
        out = []
        for t in range(int(T[-1, 0]) + 1):
            q = T[T[:, 0] == t]
            kind, torn, till, end = int(q[0, 1]), q[0, 2] > 0, q[0, 3], q[-1, 8]
            if kind == 0:
                if till >= end:                                   # 整股都粗，网格已经建了
                    continue
                at = lambda x: np.array([np.interp(x, q[:, 8], q[:, k]) for k in range(12)])
                w = q[q[:, 8] > till + 0.05]
                w = np.concatenate([w[:-1:2], w[-1:]]) if len(w) > 5 else w
                q = np.concatenate([at(till - 0.014)[None], at(till - 0.003)[None], w])      # 接口：头一圈缩在里头，第二圈正好接上
            else:                                                 # 埋在母枝里头的那几点不要
                d = np.zeros(len(q), np.float32)
                self.L.ask(len(q), q[:, 4:7].astype(np.float32).copy(), d)
                deep = -d > q[:, 7] * 1.35
                k = 0
                while k + 2 < len(q) and deep[k + 1]:
                    k += 1
                q = q[k:]
            P, R, S, N = q[:, 4:7].astype(float), q[:, 7].astype(float), q[:, 8].astype(float), q[:, 9:12].astype(float)
            K = np.gradient(P, axis=0)
            K /= np.linalg.norm(K, axis=1, keepdims=True)
            N -= K * np.einsum('ij,ij->i', N, K)[:, None]
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            B = np.cross(K, N)
            m, w = len(P), R.max()
            sides = int(till) if kind == 3 else 8 if w > 0.034 else 6 if w > 0.017 else 5 if w > 0.0105 else 4      # 3 = 几棱由那一件自己说（wisp.hpp）
            a = np.arange(sides + 1) * 2 * np.pi / sides
            ask = np.stack([np.full(m * (sides + 1), t), np.repeat(S, sides + 1), np.tile(a % (2 * np.pi), m), np.repeat(R, sides + 1)], 1).astype(np.float32).copy()
            r = np.zeros(len(ask), np.float32)
            self.L.around(len(ask), ask, r)
            r = r.reshape(m, sides + 1) * np.pi / (sides * np.sin(np.pi / sides))     # 棱柱比圆瘦，补回来
            if not torn:
                r[-1] *= 0.60                                                           # 梢头收尖
            r[0] *= 0.80                                                                # 头一圈缩进去，藏在粗的那截里
            v = P[:, None] + r[:, :, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])
            tip = P[-1] + K[-1] * R[-1] * (2.2 if torn else 4.5) + (N[-1] * R[-1] * 0.5 if torn else 0)
            v = np.concatenate([v.reshape(-1, 3), np.repeat(tip[None], sides, 0)])
            src = np.concatenate([(np.arange(m)[:, None] * sides + np.arange(sides + 1)[None] % sides).ravel(), np.full(sides, m * sides)])
            thin = kind == 2 or w < 0.012
            long = (dens_thin if thin else dens) * (S[-1] - S[0] + R[-1] * 2)
            high = max(2 * np.pi * w * (dens_thin * 1.5 if thin else dens), 11.0)
            u = np.concatenate([np.repeat((S - S[0]) / (S[-1] - S[0] + R[-1] * 2), sides + 1), np.ones(sides)]) * long
            y = np.concatenate([np.tile(a / (2 * np.pi), m), (np.arange(sides) + 0.5) / sides]) * high
            j, k = np.meshgrid(np.arange(m - 1), np.arange(sides), indexing='ij')
            o = (j * (sides + 1) + k).ravel()
            tri = np.concatenate([np.stack([o, o + sides + 1, o + 1], 1), np.stack([o + 1, o + sides + 1, o + sides + 2], 1)])
            last = (m - 1) * (sides + 1) + np.arange(sides)
            tri = np.concatenate([tri, np.stack([last, m * (sides + 1) + np.arange(sides), last + 1], 1)])
            e = v[tri]
            mid = e.mean(1) - np.repeat(P[:1], len(tri), 0)
            out.append((v.astype(np.float32), tri.astype(np.int32), np.stack([u, y], 1), (long, high), src))
        fix = 0
        for z, (v, f, uv, sz, src) in enumerate(out):              # 面朝外：和离轴心的方向比一比
            nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            ring = np.round(uv[:, 0], 4)
            cen = {k: v[ring == k].mean(0) for k in np.unique(ring)}
            c = np.array([(cen[ring[a]] + cen[ring[b]] + cen[ring[d]]) / 3 for a, b, d in f])
            if np.einsum('ij,ij->', nn, v[f].mean(1) - c) < 0:
                out[z] = (v, f[:, ::-1].copy(), uv, sz, src)
                fix += 1
        return out


def shelve(strips, size, keep, pad=3):
    """把一条条枝皮码进贴图：左上角 keep×keep 留给大块的，其余一排一排码。放不下返回 None"""
    order = sorted(range(len(strips)), key=lambda i: -strips[i][3][1])
    rooms = [[keep, 0, size, keep], [0, keep, size, size]]        # 右边一竖条、底下一整条
    at = {}
    for x0, y0, x1, y1 in rooms:
        y = y0
        while y < y1:
            x, tall, any_ = x0, 0, False
            for i in order:
                w, h = strips[i][3][0] + 2 * pad, strips[i][3][1] + 2 * pad
                if i in at or x + w > x1 or (tall and h > tall) or y + h > y1:
                    continue
                at[i] = (x + pad, y + pad)
                x += w
                tall, any_ = max(tall, h), True
            if not any_:
                break
            y += int(np.ceil(tall))
    return at if len(at) == len(strips) else None


def signed(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum('ij,ij->', a.astype(np.float64), np.cross(b, c).astype(np.float64)))


def biggest(v, f, least=0.02, slivers=False):
    """扔掉零碎的小渣（面数不到最大那块百分之二的）"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v))), directed=False)
    fl = lab[f[:, 0]]
    cnt = np.bincount(fl)
    f = f[cnt[fl] >= cnt.max() * least]
    return tidy(v, f, slivers)


def no_hollows(v, f):
    """封死在里头的空腔（桶底下、绳盘当中）谁也看不见，扔掉，面数留给外头。敞着口的皮不算"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    k, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v))), directed=False)
    fl, p = lab[f[:, 0]], v.astype(np.float64)
    vol = np.bincount(fl, np.einsum('ij,ij->i', p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])), minlength=k)
    u, c = np.unique(np.sort(e, axis=1), axis=0, return_counts=True)
    torn = np.bincount(lab[u[c == 1][:, 0]], minlength=k) > 0
    drop = (vol < 0) & ~torn
    return tidy(v, f[~drop[fl]], True) if drop[fl].any() else (v, f)


def open_side(v, f, ok, rounds=6):
    """去掉背面的三角：连片的才去，零星几个朝后的留着，不然面上全是小洞"""
    ok = ok.copy()
    for _ in range(rounds):                                    # 挨着的点里多数看得见，这个三角就留下
        s, c = np.zeros(len(v)), np.zeros(len(v))
        for k in range(3):
            np.add.at(s, f[:, k], ok)
            np.add.at(c, f[:, k], 1)
        ok = (s / np.maximum(c, 1))[f].mean(1) > 0.5
    return f[ok]


RIM = float(os.environ.get('TAPER_RIM', 40))             # 减面时轮廓边上的面看重几倍：大件离近了，先露馅的是一截一截的折线


def tool(name):
    """不带形状的小工具（thin.cpp）：没编过、改过就编一回"""
    so = os.path.join(OUT, name + '.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(os.path.join(HERE, name + '.cpp')):
        subprocess.run([os.path.join(HERE, 'build.sh'), name], check=True)
    return C.CDLL(so)


def in_sight(v, f, step, eye=None, crumb=0.10, rim=RIM):
    """左右各偏 24 度、从低头到抬头七十八个方向望过去（eye 写了镜头在哪儿就照实看，近大远小），哪儿都看不见的面不要（留三圈边）；巴掌大的窟窿补回来。返回点、三角、每个三角的轻重"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    dirs = []
    for yaw in np.radians(np.arange(-24, 25, 4)):               # 十二度一档漏过：窄缝只从六度那儿看得进去，成品里就是一粒亮三角
        for pitch in np.radians([-5, -1, 3, 7, 11, 16]):      # 隔得疏了，斜着才透得过的窄口会漏掉，成品里就是一个洞
            dirs += [np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch), np.cos(yaw), 0.0, -np.sin(yaw)]      # 从东西指向镜头、朝右
    L, best = tool('thin'), np.zeros(len(f), np.float32)
    v, f = np.ascontiguousarray(v, np.float32), np.ascontiguousarray(f, np.int32)
    L.sight.argtypes = [C.c_int, F, C.c_int, I, C.c_int, F, C.c_float, C.c_float, C.c_float, C.c_float, F]
    if eye is None:
        L.sight(len(v), v, len(f), f, len(dirs) // 6, np.float32(dirs), 0.45 * step, 2.0, rim, max(0.20, 6 * step), best)      # 侧着的面看重些；真露在轮廓上的最看重
    for x, y, z in eye or ():                                  # 近大远小：先把东西照镜头的样子捏一下，捏完就是平着看
        one, far = np.zeros(len(f), np.float32), z - v[:, 2]
        w = np.stack([(v[:, 0] - x) * z / far, (v[:, 1] - y) * z / far, z * z / far], 1).astype(np.float32)
        L.sight(len(w), np.ascontiguousarray(w), len(f), f, 1, np.float32([0, 0, 1, 1, 0, 0]), 0.45 * step, 2.0, rim, max(0.20, 6 * step), one)
        best = np.maximum(best, one)
    ok = best > 0
    for _ in range(3):
        s = np.zeros(len(v), bool)
        s[f[ok]] = True
        ok = s[f].any(1)
    out = np.flatnonzero(~ok)                                  # 去掉的那些连成片，小片补回来：留个小窟窿，减面的时候会越撑越大
    e = np.concatenate([np.stack([np.arange(len(out)), f[out, k]], 1) for k in range(3)])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1] + len(out))), shape=(len(out) + len(v),) * 2), directed=False)
    lab = lab[:len(out)]
    area = np.linalg.norm(np.cross(v[f[out, 1]] - v[f[out, 0]], v[f[out, 2]] - v[f[out, 0]]), axis=1) / 2
    ok[out[np.bincount(lab, area)[lab] < crumb]] = True
    got = np.flatnonzero(ok)                                   # 反过来：从窄缝里才看得见、跟谁也不挨着的小片扔掉，减完面剩一片单个的三角悬在那儿
    e = np.concatenate([np.stack([np.arange(len(got)), f[got, k]], 1) for k in range(3)])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1] + len(got))), shape=(len(got) + len(v),) * 2), directed=False)
    lab = lab[:len(got)]
    area = np.linalg.norm(np.cross(v[f[got, 1]] - v[f[got, 0]], v[f[got, 2]] - v[f[got, 0]]), axis=1) / 2
    ok[got[np.bincount(lab, area)[lab] < 0.02]] = False
    f, w = f[ok], 0.04 + best[ok]
    u, inv = np.unique(f, return_inverse=True)
    return v[u], inv.reshape(-1, 3).astype(np.int32), w.astype(np.float32)


def thin(v, f, w, faces, see=(1, 1, 1), rim=1.0):
    """一条边一条边挑着并：见 thin.cpp"""
    L = tool('thin')
    L.thin.argtypes = [C.c_int, F, C.c_int, I, F, C.c_int, C.c_float]
    see = np.asarray(see, np.float32)
    v, f = np.ascontiguousarray(v * see, np.float32), np.ascontiguousarray(f, np.int32).copy()
    n = L.thin(len(v), v, len(f), f, np.ascontiguousarray(w, np.float32), faces, rim)
    return v / see, f[:n]


def tidy(v, f, slivers=False):
    """slivers = 细得没有面积的三角也留着：扔了会留下看不见的窟窿，再减面就撑开了"""
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    f = f[((a > 1e-9) | slivers) & (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    used, inv = np.unique(f, return_inverse=True)
    return v[used], inv.reshape(-1, 3).astype(np.int32)


def used(attrs, f):
    """只留这些三角用到的点"""
    u, inv = np.unique(f, return_inverse=True)
    return {k: a[u] for k, a in attrs.items()}, inv.reshape(-1, 3).astype(np.int32)


# ---------------- 展开 ----------------

def glimpsed(v, f, fine=0.05):
    """每个三角有几成镜头看得见（0 到 1）：先切成五厘米一小块，再从左右各偏 22 度、平视到低头 14 度的二十五个方向望过去"""
    p = v[f].astype(np.float64)
    long = np.max([np.linalg.norm(p[:, k] - p[:, k - 1], axis=1) for k in range(3)], axis=0)
    n = np.clip(np.ceil(long / fine).astype(int), 1, 32)
    P, own = [], []
    for k in np.unique(n):                                     # 一条边切成 k 段，切出 k×k 小块
        i, j = (x.ravel() for x in np.meshgrid(np.arange(k), np.arange(k)))
        up, dn = i + j < k, i + j < k - 1
        T = np.concatenate([np.stack([np.stack([i[up], j[up]], 1), np.stack([i[up] + 1, j[up]], 1), np.stack([i[up], j[up] + 1], 1)], 1),
                            np.stack([np.stack([i[dn] + 1, j[dn]], 1), np.stack([i[dn] + 1, j[dn] + 1], 1), np.stack([i[dn], j[dn] + 1], 1)], 1)]) / k
        w = np.concatenate([1 - T.sum(2, keepdims=True), T], 2)
        t = np.flatnonzero(n == k)
        P.append(np.einsum('tcx,nkc->tnkx', p[t], w).reshape(-1, 3, 3)); own.append(np.repeat(t, len(w)))
    P, own = np.concatenate(P), np.concatenate(own)
    dirs = []
    for yaw in np.radians([-22, -11, 0, 11, 22]):
        for pitch in np.radians([-2, 2, 6, 10, 14]):
            dirs += [np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch), np.cos(yaw), 0.0, -np.sin(yaw)]
    L, best = tool('thin'), np.zeros(len(P), np.float32)
    L.sight.argtypes = [C.c_int, F, C.c_int, I, C.c_int, F, C.c_float, C.c_float, C.c_float, C.c_float, F]
    L.sight(len(P) * 3, np.ascontiguousarray(P.reshape(-1, 3), np.float32), len(P), np.arange(len(P) * 3, dtype=np.int32).reshape(-1, 3), len(dirs) // 6, np.float32(dirs), 0.012, 0.0, 0.0, 0.2, best)
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) + 1e-12
    return np.bincount(own, area * (best > 0), len(f)) / np.bincount(own, area, len(f))


def touching(f, a, link=None):
    """a 里这些三角，挨着一条边的算一片；link(甲, 乙) 说两个能不能连。返回每个是第几片"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.sort(np.concatenate([f[a][:, [0, 1]], f[a][:, [1, 2]], f[a][:, [2, 0]]]), 1).astype(np.int64)
    k, t = e[:, 0] * (int(f.max()) + 1) + e[:, 1], np.tile(np.arange(len(a)), 3)
    o = np.argsort(k, kind='stable'); same = np.flatnonzero(k[o][1:] == k[o][:-1]); i, j = t[o][same], t[o][same + 1]
    if link is not None:
        ok = link(i, j); i, j = i[ok], j[ok]
    return connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(a), len(a))), directed=False)[1]


def unwrap(meshes, size, padding=6, cost=5.0, density=None, strips=None, hide=None):
    """几块一起摊到一张贴图上。meshes = [(点, 三角)…]，density = 每块要多细（1 是平均；给三个数就是左右、上下、前后各多细：镜头贴着地看，路面前后那一向不用细）。
    strips = 每块先从左到右裁成几截再摊：又宽又扁的一整片（泥滩）塞不进方图，裁开才用得满。
    hide = 镜头看不见的面只给几成细（0.3），省下来的贴图全给看得见的；None 是不分。大件、山石叠得多的才用得着。
    返回每块 (点, 三角, uv, 原来是哪个点)"""
    import xatlas
    cuts, put = [], []                                         # 每截：是第几块的、用了原来的哪些点、缩小过的点在哪
    for i, (v, f) in enumerate(meshes):
        s = np.float32(1.0 if density is None else density[i])
        q, N = (v * s).astype(np.float32), smooth_normals(v * s, f).astype(np.float32)
        k = strips[i] if strips else 1
        x = v[f].mean(1)[:, 0]
        lane = np.clip(((x - x.min()) / max(float(np.ptp(x)), 1e-6) * k).astype(int), 0, k - 1)
        dark = np.zeros(len(f), bool)
        if hide and hide[i]:
            dark = glimpsed(v, f) < 0.02
            d = np.flatnonzero(dark)
            if len(d):                                         # 零星几块看不见的不单分，省得缝多
                lab, area = touching(f, d), np.linalg.norm(np.cross(v[f[d, 1]] - v[f[d, 0]], v[f[d, 2]] - v[f[d, 0]]), axis=1) / 2
                dark[d[np.bincount(lab, area)[lab] < 0.03]] = False
            full = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
            print('    看不见的面 %.0f%%（%.0f 平米里头），只给 %.0f%% 细' % (100 * full[dark].sum() / full.sum(), full.sum(), 100 * hide[i]))
        for j in range(k):
            for h in (False, True):
                t = (lane == j) & (dark == h)
                if not t.any():
                    continue
                u, g = np.unique(f[t], return_inverse=True)
                w = q[u] * np.float32(hide[i] if h else 1.0)
                put.append((w, g.reshape(-1, 3).astype(np.uint32), N[u]))
                cuts.append((i, u, w))
    total = sum(float(np.linalg.norm(np.cross(q[g[:, 1]] - q[g[:, 0]], q[g[:, 2]] - q[g[:, 0]]), axis=1).sum()) / 2 for q, g, _ in put)

    def lay(share):
        """share = 一片最多占总面积的几成，0 = 不管"""
        at = xatlas.Atlas()
        for m in put:
            at.add_mesh(*m)
        co, po = xatlas.ChartOptions(), xatlas.PackOptions()
        co.max_cost = cost
        co.normal_deviation_weight = 1.6
        co.roundness_weight = 0.02
        co.straightness_weight = 4.0
        co.max_iterations = 4
        co.max_chart_area = total * share
        po.resolution = size
        po.padding = padding
        po.bilinear = True
        po.rotate_charts = True
        po.bruteForce = False
        at.generate(co, po)
        fine, area = [], []                                    # 每个三角摊到多细（一米几个像素）
        for j, (q, _, _) in enumerate(put):
            vm, idx, uv = at[j]
            p, t = q[vm][idx], uv[idx] * [at.width, at.height]
            area.append(np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2)
            a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
            fine.append(np.sqrt(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2 / np.maximum(area[-1], 1e-12)))
        fine, area = np.concatenate(fine), np.concatenate(area)
        o = np.argsort(fine)
        c = np.cumsum(area[o]) / area.sum()
        low, mid = (float(fine[o][min(np.searchsorted(c, x), len(o) - 1)]) for x in (0.10, 0.50))
        print('    展开：%d 片，用上 %.0f%%，图 %dx%d，%d 张；一米 %.0f 个像素，最糊的一成 %.0f' % (at.chart_count, 100 * float(np.max(at.utilization)), at.width, at.height, at.atlas_count, mid, low))
        return at, low, mid, po

    at, low, mid, po = lay(0)
    if low < 0.6 * mid or np.max(at.utilization) < 0.35 or at.atlas_count > 1:      # 有一片大得塞不下，整片给缩小了，烘出来一大块是糊的：把大片裁开再摊
        for share in (0.16, 0.08, 0.04):
            t = lay(share)
            if t[0].atlas_count == 1 and (t[1] > low or at.atlas_count > 1):
                at, low, mid, po = t
            if low > 0.6 * mid and np.max(at.utilization) > 0.45:
                break
    assert at.atlas_count == 1, '一张放不下'
    got, bent = [], 0
    for j, (i, u, w) in enumerate(cuts):
        vm, idx, uv = at[j]
        got.append((i, *flatten(w[vm], idx.astype(np.int64), uv.astype(np.float64) * [at.width, at.height], u[vm], at.texels_per_unit)))
        bent += got[-1][-1]
    if bent:                                                   # 有摊歪了、拉成一条一条的：那几块各自摊平了，再码一遍
        at = xatlas.Atlas()
        for i, src, idx, uv, _ in got:
            at.add_uv_mesh(uv.astype(np.float32), idx.astype(np.uint32))
        at.generate(xatlas.ChartOptions(), po)
        assert at.atlas_count == 1, '一张放不下'
        got = [(i, src[at[j][0]], at[j][1].astype(np.int64), at[j][2].astype(np.float64) * [at.width, at.height], 0) for j, (i, src, idx, uv, _) in enumerate(got)]
    print('    展开：%d 片，用上 %.0f%%，图 %dx%d，%d 张%s' % (at.chart_count, 100 * float(np.max(at.utilization)), at.width, at.height, at.atlas_count, '，拉歪的 %d 个三角另摊了' % bent if bent else ''))
    out = []
    for n, (v, _) in enumerate(meshes):
        g = [x for x in got if x[0] == n]
        base = np.cumsum([0] + [len(x[1]) for x in g])
        src = np.concatenate([x[1] for x in g])
        out.append((v[src], np.concatenate([x[2] + b for x, b in zip(g, base)]).astype(np.int32), (np.concatenate([x[3] for x in g]) / max(at.width, at.height)).astype(np.float32), src))
    return out


def flatten(p, f, uv, src, dense):
    """摊歪的三角（有一个方向上连该有的三成五细都不到，贴图拉成一条一条的）从那片里拿出来，照自己的朝向另摊一片。返回 (原来是哪个点, 三角, uv 像素, 拿出来几个)"""
    e1, e2 = p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]
    n = np.cross(e1, e2).astype(np.float64); area = np.linalg.norm(n, axis=1); n /= np.maximum(area, 1e-14)[:, None]
    x = e1 / np.maximum(np.linalg.norm(e1, axis=1), 1e-12)[:, None]; y = np.cross(n, x)
    A = np.stack([np.stack([(e1 * x).sum(1), (e2 * x).sum(1)], -1), np.stack([(e1 * y).sum(1), (e2 * y).sum(1)], -1)], 1)
    B = np.stack([uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]], -1)
    ok = area > 1e-7
    A[~ok] = np.eye(2)
    thin = np.linalg.svd(B @ np.linalg.inv(A), compute_uv=False)[:, 1]
    bad = np.flatnonzero(ok & (thin < 0.35 * dense) & (area > 4e-5))
    if not len(bad):
        return src, f, uv, 0
    lab = touching(src[f], bad, lambda i, j: (n[bad[i]] * n[bad[j]]).sum(1) > 0.80)
    S, G, U, at = [src], [f[np.setdiff1d(np.arange(len(f)), bad)]], [uv], len(src)
    far = uv.max(0)[0] + 50.0
    for c in range(lab.max() + 1):
        g = f[bad[lab == c]]
        m = (n[bad[lab == c]] * area[bad[lab == c]][:, None]).sum(0); m /= np.linalg.norm(m)
        a = np.cross(m, [0.0, 1.0, 0.0] if abs(m[1]) < 0.9 else [1.0, 0.0, 0.0]); a /= np.linalg.norm(a); b = np.cross(m, a)
        u, inv = np.unique(g, return_inverse=True)
        q = np.stack([p[u] @ a, p[u] @ b], 1) * dense; q -= q.min(0)
        q[:, 0] += far; far = q[:, 0].max() + 20.0
        S.append(src[u]); G.append(inv.reshape(-1, 3) + at); U.append(q); at += len(u)
    src, f, uv = np.concatenate(S), np.concatenate(G), np.concatenate(U)
    keep, inv = np.unique(f, return_inverse=True)
    return src[keep], inv.reshape(-1, 3), uv[keep], len(bad)


def smooth_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def normals(v, f, src, hard=50.0):
    """展开时拆开的地方：两边转得多（超过 hard 度）就各朝各的，是一道利棱；转得少就揉成一个朝向。src = 拆开以前是哪个点"""
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).astype(np.float64)
    unit = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    n = np.zeros((len(v), 3))
    for k in range(3):
        a, b = p[:, (k + 1) % 3] - p[:, k], p[:, (k + 2) % 3] - p[:, k]
        ang = np.arccos(np.clip(np.einsum('ij,ij->i', a, b) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12), -1, 1))
        np.add.at(n, f[:, k], unit * ang[:, None])
    flat = np.linalg.norm(n, axis=1) < 1e-6                   # 几个面正好抵消的点：随便跟着一个面
    if flat.any():
        for k in range(3):
            hit = flat[f[:, k]]
            n[f[hit, k]] = unit[hit]
        n[np.linalg.norm(n, axis=1) < 1e-6] = [0, 1, 0]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    out = n.copy()
    order = np.argsort(src, kind='stable')
    s = src[order]
    starts = np.r_[0, np.flatnonzero(np.diff(s)) + 1, len(s)]
    c = np.cos(np.radians(hard))
    for a, b in zip(starts[:-1], starts[1:]):
        if b - a > 1:
            g = order[a:b]
            m = (n[g] @ n[g].T) > c
            q = m.astype(float) @ n[g]
            out[g] = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)
    out = out.astype(np.float32)
    assert np.isfinite(out).all()
    return out


def tangents(v, f, uv, n):
    p, t = v[f].astype(np.float64), uv[f].astype(np.float64)
    e1, e2, d1, d2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    sg = np.sign(r)[:, None]
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * sg             # 贴图往右
    B = -(e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * sg            # 贴图往上（图是从上往下数的）
    tv, bv = np.zeros((len(v), 3)), np.zeros((len(v), 3))
    for k in range(3):
        np.add.at(tv, f[:, k], T)
        np.add.at(bv, f[:, k], B)
    N = n.astype(np.float64)
    tv -= N * np.einsum('ij,ij->i', N, tv)[:, None]
    l = np.linalg.norm(tv, axis=1, keepdims=True)
    side = np.cross(N, np.where(np.abs(N[:, 1:2]) < 0.9, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]]))
    tv = np.where(l > 1e-9, tv / np.maximum(l, 1e-12), side / np.linalg.norm(side, axis=1, keepdims=True))
    w = np.where(np.einsum('ij,ij->i', np.cross(N, tv), bv) < 0, -1.0, 1.0)
    assert np.isfinite(tv).all()
    return np.concatenate([tv, w[:, None]], 1).astype(np.float32)


# ---------------- 烘 ----------------

def bake(shape, v, f, uv, n, t, size, reach=0.03, eps=0.0009, rays=20, ao_reach=0.45, grow=1.5, fine=1):
    """返回 (哪些像素, 12 个数)。算法线贴图用的是引擎里同一套拼法，两边对得上"""
    tri, ba = np.zeros(size * size, np.int32), np.zeros(size * size * 2, np.float32)
    shape.L.raster(len(f), uv[f].reshape(-1).astype(np.float32).copy(), size, size, grow, tri, ba)
    at = np.flatnonzero(tri >= 0)
    lot = at // size // fine * size + at % size // fine        # 最后缩成一个像素的那 fine×fine 个排到一起
    order = np.argsort(lot, kind='stable')
    at, lot = at[order], lot[order]
    run = np.concatenate([[0], np.flatnonzero(np.diff(lot)) + 1, [len(at)]]).astype(np.int32)
    b = ba.reshape(-1, 2)[at]
    b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
    ft = f[tri[at]]
    mixin = lambda x: np.einsum('ij,ijk->ik', b, x[ft])
    unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    P, N, T = mixin(v), unit(mixin(n)), unit(mixin(t[:, :3]))
    B = unit(mixin(np.cross(n, t[:, :3]) * t[:, 3:4]))
    out = np.zeros((len(at), 12), np.float32)
    shape.L.bake(len(run) - 1, run, P.astype(np.float32).copy(), N.astype(np.float32).copy(), reach, eps, rays, ao_reach, out)
    M = np.stack([T, B, N], 2)
    q = np.linalg.solve(M, out[:, 1:4].astype(np.float64)[:, :, None])[:, :, 0]
    q[:, 2] = np.maximum(q[:, 2], 0.04)
    out[:, 1:4] = unit(q)
    return at, out


def spread(img, mask):
    """空着的地方拿最近的像素填满，缩小看的时候接缝不漏底"""
    from scipy.ndimage import distance_transform_edt
    ix = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return img[ix[0], ix[1]]


def shrink(a, k):
    if k == 1:
        return a
    h, w = a.shape[0] // k, a.shape[1] // k
    return a.reshape(h, k, w, k, -1).mean((1, 3))


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)


def linear(x):
    """srgb 反着来：贴图里的数还原成实际反光几成"""
    return np.where(x <= 0.04045, x / 12.92, np.power((np.maximum(x, 0) + 0.055) / 1.055, 2.4))


def dull(rough, long):
    """缩图的时候几个朝向并成一个，丢掉的起伏算进糙度里，不然湿的地方一粒粒乱闪。long = 平均出来的法线有多长，1 是没丢。算法跟引擎导入贴图时算小图的一样"""
    r = np.clip(long, 1e-4, 0.99999)
    return np.sqrt(rough ** 2 + np.minimum(0.75 * (1 - r * r) / (3 * r - r ** 3), 0.16))


def calm(full, k=1.0):
    """水面收拾干净：刚冒出水的泥尖儿归水，水边那一线拿里头的岸、外头的水各自填。
    掺了一半水的像素糙度不高不低，逆光里是一圈小白边。只有写了 calm 的套才做；k 是贴图比 1536 大几倍"""
    from scipy import ndimage as nd
    H, W = full.shape[:2]
    def fill(bad, good, far):
        if not bad.any() or not good.any():
            return
        ix = nd.distance_transform_edt(~good, return_distances=False, return_indices=True)
        bad = bad & (np.hypot(ix[0] - np.arange(H)[:, None], ix[1] - np.arange(W)[None]) <= far)
        full[bad] = full[ix[0], ix[1]][bad]
    def small(m, most):
        lab, n = nd.label(m)
        return (nd.sum(m, lab, np.arange(n + 1)) <= most)[lab] & m
    water = full[:, :, 8] < 0.24
    tips, drops = small(~water, 90 * k * k), small(water, 24 * k * k)
    fill(tips, nd.binary_erosion(water, iterations=2), 99); water |= tips
    fill(drops, nd.binary_erosion(~water, iterations=2), 99); water &= ~drops
    land, inn = nd.distance_transform_edt(~water), nd.distance_transform_edt(water)
    fill(~water & (land <= 2.2), ~water & (land > 2.2), 5)
    fill(water & (inn <= 1.5), water & (inn > 1.5), 4)


def write_maps(name, folder, size, fine, parts, calms=False):
    """parts = [(像素, 12 个数)…]；size 一个数是方的，(高, 宽) 是长条的；fine = 先按几倍大烘，再缩回来"""
    H, W = (size, size) if np.isscalar(size) else size
    H, W = H * fine, W * fine
    full, mask = np.zeros((H * W, 12), np.float32), np.zeros(H * W, bool)
    for at, o in parts:
        full[at] = o
        mask[at] = True
    full, mask = spread(full.reshape(H, W, 12), mask.reshape(H, W)), None
    full = shrink(full, fine)
    if calms:
        calm(full, max(H, W) / fine / 1536)
    nor = full[:, :, 1:4]
    long = np.linalg.norm(nor, axis=2, keepdims=True)
    full[:, :, 8] = dull(full[:, :, 8], long[:, :, 0])
    nor = nor / np.maximum(long, 1e-9)
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    os.makedirs(folder, exist_ok=True)
    p = lambda k: os.path.join(folder, '%s_%s' % (name, k))
    Image.fromarray(u8(srgb(full[:, :, 5:8]))).save(p('alb.jpg'), quality=95, subsampling=0)
    Image.fromarray(u8(nor * 0.5 + 0.5)).save(p('nor.png'), compress_level=6)
    Image.fromarray(u8(np.stack([full[:, :, 4], full[:, :, 8], full[:, :, 9]], 2))).save(p('arm.jpg'), quality=95, subsampling=0)
    return full


def darkest(full):
    """贴图里最黑的那一小块在哪儿：粗芯子没有自己的图，整个都指着这一点。
    光黑不够，还得是干的、糙的、平的：指到一块湿的上头，芯子露在暗处也会反出两道亮条"""
    from scipy.ndimage import maximum_filter
    bad = full[:, :, 5:8].mean(2) * (0.2 + full[:, :, 4]) + 0.15 * full[:, :, 9] + 0.08 * (1 - full[:, :, 8]) + 0.08 * (1 - full[:, :, 3])
    y, x = np.unravel_index(np.argmin(maximum_filter(bad.astype(np.float32), 9)), full.shape[:2])
    return np.float32([(x + 0.5) / full.shape[1], (y + 0.5) / full.shape[0]])


# ---------------- 写 .glb：只有网格和材质名 ----------------

def write_glb(path, mat, pieces):
    """pieces = [(名字, dict(v, f, n, t, uv, 可选 col))…]"""
    blob, views, acc, meshes, nodes = b'', [], [], [], []

    def put(a, target, kind, comp, norm=False, ends=False):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target})
        blob += a.tobytes()
        d = {'bufferView': len(views) - 1, 'componentType': comp, 'count': int(a.size if kind == 'SCALAR' else a.shape[0]), 'type': kind}
        if norm:
            d['normalized'] = True
        if ends:
            d['min'], d['max'] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        acc.append(d)
        return len(acc) - 1

    for name, m in pieces:
        at = {'POSITION': put(m['v'].astype(np.float32), 34962, 'VEC3', 5126, ends=True), 'NORMAL': put(m['n'].astype(np.float32), 34962, 'VEC3', 5126)}
        if 't' in m:
            at['TANGENT'] = put(m['t'].astype(np.float32), 34962, 'VEC4', 5126)
        if 'uv' in m:
            at['TEXCOORD_0'] = put(m['uv'].astype(np.float32), 34962, 'VEC2', 5126)
        if 'col' in m:
            at['COLOR_0'] = put((np.clip(m['col'], 0, 1) * 255 + 0.5).astype(np.uint8), 34962, 'VEC4', 5121, norm=True)
        small = len(m['v']) < 65536
        ix = put(m['f'].reshape(-1).astype(np.uint16 if small else np.uint32), 34963, 'SCALAR', 5123 if small else 5125)
        meshes.append({'name': name, 'primitives': [{'attributes': at, 'indices': ix, 'material': 0}]})
        nodes.append({'name': name, 'mesh': len(meshes) - 1})
    doc = {'asset': {'version': '2.0', 'generator': 'taper props'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
           'materials': [{'name': mat, 'pbrMetallicRoughness': {'baseColorFactor': [0.5, 0.5, 0.5, 1], 'metallicFactor': 0, 'roughnessFactor': 0.8}}],
           'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob) + (-len(blob) % 4)}]}
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    blob += b'\0' * (-len(blob) % 4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as h:
        h.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


# ---------------- 小图 ----------------

def film(x):
    """小图也按看样台那套显影：先压亮处，再过一条反差的弯。"""
    x = np.maximum(x, 0) * 1.0
    y = x * (1 + x / 4.0) / (1 + x)
    y = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(np.maximum(y, 1e-9), 1 / 2.4) - 0.055)
    s = y * y * (3 - 2 * y)
    return np.clip(y + (s - y) * 0.35, 0, 1)


def save(img, path):
    Image.fromarray((film(img) * 255 + 0.5).astype(np.uint8)).save(path)
