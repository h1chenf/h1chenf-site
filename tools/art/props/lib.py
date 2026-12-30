"""把编好的形状函数接进 Python：先看一眼、淋雨、建网格、展开、烘贴图、写 .glb。"""
import ctypes as C, hashlib, json, os, struct, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('TAPER_PROPS', '/tmp/taper-props')
F = np.ctypeslib.ndpointer(np.float32, flags='C')
I = np.ctypeslib.ndpointer(np.int32, flags='C')
CUT = '// ==== 往下'          # .cpp 里这一行往上是大形：没改就用上次淋好的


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
        L.bake.argtypes = [i, F, F, f, f, i, f, F]
        L.look.argtypes = [i, i, f, f, f, f, f, f, i, i, F]
        self.kept = None
        if hasattr(L, 'prepare'):
            src = open(os.path.join(HERE, name + '.cpp'), encoding='utf8').read().split(CUT)[0]
            src += ''.join(open(os.path.join(HERE, x), encoding='utf8').read() for x in ('core.hpp', 'erode.hpp'))
            os.makedirs(os.path.join(OUT, 'keep'), exist_ok=True)
            path = os.path.join(OUT, 'keep', '%s-%s.bin' % (name, hashlib.md5(src.encode()).hexdigest()[:10]))
            L.keep.argtypes = L.recall.argtypes = [C.c_char_p]
            self.kept = path
            if not L.recall(path.encode()):
                L.prepare()
                for old in os.listdir(os.path.dirname(path)):
                    if old.startswith(name + '-'):
                        os.remove(os.path.join(os.path.dirname(path), old))
                L.keep(path.encode())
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

    def mesh(self, faces, step=0.008, smooth=0.6, close=False, window=None):
        """faces = 要多少个三角；step = 问形状的格子多密（米）；smooth = 小于一格的起伏先抹掉，留给贴图"""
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
        self.L.grid(*[float(x) for x in o], step, int(n[0]), int(n[1]), int(n[2]), g)
        g = g.reshape(n[2], n[1], n[0])
        if smooth:
            g = gaussian_filter(g, smooth, mode='nearest')
        v, f, _, _ = marching_cubes(g, 0.0)
        v = (v[:, ::-1] * step + o).astype(np.float32)          # 出来是 z、y、x
        f = f[:, ::-1].astype(np.int32)
        a = signed(v, f)
        if a < 0:
            f = f[:, ::-1].copy()
        v, f = biggest(v, f)
        v2, f2 = fs.simplify(v, f, target_count=faces, agg=4)
        v2, f2 = tidy(np.asarray(v2, np.float32), np.asarray(f2, np.int32))
        return v2, f2


def signed(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum('ij,ij->', a.astype(np.float64), np.cross(b, c).astype(np.float64)))


def biggest(v, f, least=0.02):
    """扔掉零碎的小渣（面数不到最大那块百分之二的）"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v))), directed=False)
    fl = lab[f[:, 0]]
    cnt = np.bincount(fl)
    return tidy(v, f[cnt[fl] >= cnt.max() * least])


def tidy(v, f):
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    f = f[(a > 1e-9) & (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    used, inv = np.unique(f, return_inverse=True)
    return v[used], inv.reshape(-1, 3).astype(np.int32)


def used(attrs, f):
    """只留这些三角用到的点"""
    u, inv = np.unique(f, return_inverse=True)
    return {k: a[u] for k, a in attrs.items()}, inv.reshape(-1, 3).astype(np.int32)


# ---------------- 展开 ----------------

def unwrap(meshes, size, padding=6, cost=5.0, density=None):
    """几块一起摊到一张贴图上。meshes = [(点, 三角)…]，density = 每块要多细（1 是平均；给三个数就是左右、上下、前后各多细：镜头贴着地看，路面前后那一向不用细）。
    返回每块 (点, 三角, uv, 原来是哪个点)"""
    import xatlas
    at = xatlas.Atlas()
    for i, (v, f) in enumerate(meshes):
        s = np.float32(1.0 if density is None else density[i])
        at.add_mesh((v * s).astype(np.float32), f.astype(np.uint32), smooth_normals(v * s, f).astype(np.float32))
    co, po = xatlas.ChartOptions(), xatlas.PackOptions()
    co.max_cost = cost
    co.normal_deviation_weight = 1.6
    co.roundness_weight = 0.02
    co.straightness_weight = 4.0
    co.max_iterations = 4
    po.resolution = size
    po.padding = padding
    po.bilinear = True
    po.rotate_charts = True
    po.bruteForce = False
    lo, hi, best = 0.0, 0.0, None
    at.generate(co, po)
    print('    展开：%d 片，用上 %.0f%%，图 %dx%d，%d 张' % (at.chart_count, 100 * float(np.max(at.utilization)), at.width, at.height, at.atlas_count))
    assert at.atlas_count == 1, '一张放不下'
    out = []
    for i, (v, f) in enumerate(meshes):
        vm, idx, uv = at[i]
        out.append((v[vm], idx.astype(np.int32), uv.astype(np.float32) * [at.width / max(at.width, at.height), at.height / max(at.width, at.height)], vm))
    return out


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

def bake(shape, v, f, uv, n, t, size, reach=0.03, eps=0.0009, rays=20, ao_reach=0.45, grow=1.5):
    """返回 (哪些像素, 12 个数)。算法线贴图用的是引擎里同一套拼法，两边对得上"""
    tri, ba = np.zeros(size * size, np.int32), np.zeros(size * size * 2, np.float32)
    shape.L.raster(len(f), uv[f].reshape(-1).astype(np.float32).copy(), size, size, grow, tri, ba)
    at = np.flatnonzero(tri >= 0)
    b = ba.reshape(-1, 2)[at]
    b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
    ft = f[tri[at]]
    mixin = lambda x: np.einsum('ij,ijk->ik', b, x[ft])
    unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    P, N, T = mixin(v), unit(mixin(n)), unit(mixin(t[:, :3]))
    B = unit(mixin(np.cross(n, t[:, :3]) * t[:, 3:4]))
    out = np.zeros((len(at), 12), np.float32)
    shape.L.bake(len(at), P.astype(np.float32).copy(), N.astype(np.float32).copy(), reach, eps, rays, ao_reach, out)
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


def write_maps(name, folder, size, fine, parts):
    """parts = [(像素, 12 个数)…]；fine = 先按几倍大烘，再缩回来"""
    S = size * fine
    full, mask = np.zeros((S * S, 12), np.float32), np.zeros(S * S, bool)
    for at, o in parts:
        full[at] = o
        mask[at] = True
    full, mask = spread(full.reshape(S, S, 12), mask.reshape(S, S)), None
    full = shrink(full, fine)
    nor = full[:, :, 1:4]
    nor = nor / np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-9)
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    os.makedirs(folder, exist_ok=True)
    p = lambda k: os.path.join(folder, '%s_%s' % (name, k))
    Image.fromarray(u8(srgb(full[:, :, 5:8]))).save(p('alb.jpg'), quality=95, subsampling=0)
    Image.fromarray(u8(nor * 0.5 + 0.5)).save(p('nor.png'), compress_level=6)
    Image.fromarray(u8(np.stack([full[:, :, 4], full[:, :, 8], full[:, :, 9]], 2))).save(p('arm.jpg'), quality=95, subsampling=0)
    return full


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
