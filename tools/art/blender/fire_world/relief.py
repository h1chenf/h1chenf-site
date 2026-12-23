"""高度图：碎块、天光、法线、出贴图；还有把模型写成 .glb。地、石堤、白岸全是高度图：低面数的网格和清楚的贴图从同一个式子来，对得严。"""
import ctypes as ct, json, os, struct, subprocess, numpy as np
from PIL import Image
import plan as p
_so = None
def _lib():
    global _so
    if _so is None:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'relief.c'); so = os.path.expanduser('~/.cache/taper_relief.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _so = ct.CDLL(so)
    return _so
P = lambda a: a.ctypes.data_as(ct.c_void_p); f4 = lambda a: np.ascontiguousarray(a, np.float32)
def cells(X, Y, seed=0, jit=.9, per=0):
    """碎块：返回 (到缝多远, 这块的随机数, 离块心的偏移 x, y)，都以格为单位。"""
    X, Y = np.broadcast_arrays(X, Y); s = X.shape; X, Y = f4(X), f4(Y); o = [np.empty(s, np.float32) for _ in range(4)]; _lib().cells(P(X), P(Y), ct.c_long(X.size), ct.c_long(seed), ct.c_float(jit), int(per), *map(P, o)); return o
def light(h, dx, sky, far=8.0, ns=18, wrap=0):
    """高度图每个点收到多少天光。sky[方位, 仰角, 3]。返回 (光 [H,W,3], 看得见多少天 [H,W])。"""
    h = f4(h); sky = f4(sky); H, W = h.shape; o = np.empty((H, W, 3), np.float32); a = np.empty((H, W), np.float32); _lib().light(P(h), W, H, ct.c_float(dx), int(wrap), sky.shape[0], sky.shape[1], int(ns), ct.c_float(far), P(sky), P(o), P(a)); return o, a
def view(h, cam, d0, dy, r0, dr, R):
    """镜头横着走的地方：一列一列照镜头看过去的样子取。h[远近, X]，第 0 行最近、离镜头 d0 米。
    返回 J[画面行（从下往上）, X] = 看到的是 h 的第几行。贴图和网格都按它排，竖着的断面才有清楚的贴图。"""
    h = f4(h); L, W = h.shape; J = np.empty((R, W), np.float32); _lib().view(P(h), ct.c_long(W), ct.c_long(L), *map(ct.c_float, (cam.hc, d0, dy, cam.f, cam.yh, r0, dr)), ct.c_long(R), P(J)); return J
def pick(a, J):
    """a[远近, X, …] 按 J 取值（两行之间匀着混）。"""
    L = a.shape[0]; j = np.clip(J, 0, L - 1.001); i = j.astype(int); t = (j - i)[(...,) + (None,) * (a.ndim - 2)]; x = np.arange(a.shape[1])[None]; return a[i, x] * (1 - t) + a[i + 1, x] * t
def raster(P, F, W, H):
    """P[n, 3] = (画面 x, 画面 y, 多远)。返回 (深度图, 每个点是哪个三角，-1 = 没有)。"""
    v = f4(P); f = np.ascontiguousarray(F, np.int32); Z = np.full((H, W), 1e9, np.float32); I = np.full((H, W), -1, np.int32); q = lambda a: a.ctypes.data_as(ct.c_void_p); _lib().raster(q(v), q(f), ct.c_long(len(f)), int(W), int(H), q(Z), q(I)); return Z, I
def normal(h, dx, wrap=False):
    g = (lambda a, x: (np.roll(a, -1, x) - np.roll(a, 1, x)) / (2 * dx)) if wrap else (lambda a, x: np.gradient(a, dx, axis=x)); n = np.stack([-g(h, 1), -g(h, 0), np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
lin = lambda c: np.where(np.asarray(c) > .04045, ((np.asarray(c, float) + .055) / 1.055) ** 2.4, np.asarray(c, float) / 12.92)
srgb = lambda c: np.where(np.asarray(c) > .0031308, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055, 12.92 * np.asarray(c))
def png(n, a, raw=False):
    """存一张图。a 是线性的 0..1（raw：原样存）；第一行在上，对应 V=0。"""
    a = np.clip(a if raw else np.concatenate([srgb(a[..., :3]), a[..., 3:]], -1), 0, 1); d = f'{p.W}/出/'; os.makedirs(d, exist_ok=True); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(d + n, compress_level=3)


def glb(path, parts):
    """parts: [{name, mat, V, F, N, uv, uv2, col}]。写成 .glb；坐标从 X 右 Y 里 Z 上换成引擎的。"""
    B = bytearray(); views, accs, meshes, nodes, mats = [], [], [], [], []
    def put(a, target, typ, comp, mm=False): a = np.ascontiguousarray(a); B.extend(b'\0' * (-len(B) % 4)); views.append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=target)); B.extend(a.tobytes()); q = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=typ); q.update(min=a.min(0).tolist(), max=a.max(0).tolist()) if mm else None; accs.append(q); return len(accs) - 1
    T = lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1).astype(np.float32)
    for m in parts:
        V, F = np.asarray(m['V']), np.asarray(m['F']); N = m.get('N'); N = _nrm(V, F) if N is None else N; at = dict(POSITION=put(T(V), 34962, 'VEC3', 5126, True), NORMAL=put(T(N), 34962, 'VEC3', 5126))
        if m.get('uv') is not None: at['TEXCOORD_0'] = put(np.asarray(m['uv'], np.float32), 34962, 'VEC2', 5126)
        if m.get('uv2') is not None: at['TEXCOORD_1'] = put(np.asarray(m['uv2'], np.float32), 34962, 'VEC2', 5126)
        if m.get('col') is not None: at['COLOR_0'] = put(np.asarray(m['col'], np.float32), 34962, 'VEC4', 5126)
        if m['mat'] not in mats: mats.append(m['mat'])
        meshes.append(dict(name=m['name'], primitives=[dict(attributes=at, indices=put(F.astype(np.uint32).ravel(), 34963, 'SCALAR', 5125), material=mats.index(m['mat']))])); nodes.append(dict(name=m['name'], mesh=len(meshes) - 1, **({'translation': [float(m['at'][0]), float(m['at'][2]), -float(m['at'][1])]} if 'at' in m else {})))
    j = json.dumps(dict(asset=dict(version='2.0', generator='taper'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=[dict(name=n) for n in mats], accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(B) + (-len(B) % 4))]), ensure_ascii=False).encode(); j += b' ' * (-len(j) % 4); B.extend(b'\0' * (-len(B) % 4)); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + bytes(B)); print(path.split('/')[-1], {m['name']: len(m['F']) for m in parts}, '共', sum(len(m['F']) for m in parts), '面', flush=True)
def _nrm(V, F): import kit; return kit.normals(V, F)
def lay(Z, x, y):
    """规整的格子 → (点, 三角)。Z[j, i] 在 (x[i], y[j])。"""
    X, Y = np.meshgrid(x, y); H, W = Z.shape; i = np.arange(W - 1)[None]; j = np.arange(H - 1)[:, None]; a = (j * W + i).ravel(); return np.stack([X, Y, Z], -1).reshape(-1, 3), np.vstack([np.stack([a, a + 1, a + W + 1], 1), np.stack([a, a + W + 1, a + W], 1)])
