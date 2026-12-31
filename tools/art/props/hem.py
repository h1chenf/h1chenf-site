"""水边收一圈：hem.py 名字… [--from 夹子] [--out 夹子]（夹子里头是 models/ 和 tex/）

贴图里水是滑的、平的，岸是糙的、歪的。两样挨着，显卡在当中自己掺出一线“不糙不滑、不歪不平”的，
逆光里正好冲着天，水洼就像拿白笔描了一圈。这里把水边那几个像素分两步过渡：
  岸上那一圈：糙到顶、不湿，朝镜头歪过来；
  水里那一圈：照旧滑，朝向跟着岸那圈歪，再往里才放平。
糙和滑交界的地方朝向是一样的，朝向变的地方糙度是一样的，掺出来的就都是暗的。
只动贴图，不动模型。套里写了 calm=True 的，make.py 烘完自己就收了，别再收第二遍。"""
import sys, os, json, struct, argparse, ctypes, numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import cpu

LEAN = np.array([-0.22, 0.88, 0.42]); LEAN /= np.linalg.norm(LEAN)       # 朝镜头、背着光歪过来：不照天，也不接直射光


def read_glb(path):
    """一个 glb 里所有的块接成一份：点、朝向、切线、贴图上的位置、三角"""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; q = json.loads(b[20:20 + n]); B = b[28 + n:]

    def get(i):
        a = q['accessors'][i]; v = q['bufferViews'][a['bufferView']]
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        return np.frombuffer(B, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k).copy()
    out, base = [[], [], [], [], []], 0
    for m in q['meshes']:
        for p in m['primitives']:
            at = p['attributes']; v = get(at['POSITION'])
            for k, x in enumerate([v, get(at['NORMAL']), get(at['TANGENT']), get(at['TEXCOORD_0']), get(p['indices']).reshape(-1, 3).astype(np.int64) + base]):
                out[k].append(x)
            base += len(v)
    return [np.concatenate(x) for x in out]


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


def raster(uv, f, W, H, grow=1.5):
    """每个像素落在哪个三角上、在三角里的哪儿。拿随便哪件编好的 .so 里那一份就行，一件都没编过就现编一件"""
    import glob, subprocess
    out = os.environ.get('TAPER_PROPS', '/tmp/taper-props'); so = sorted(glob.glob(out + '/*.so'), key=os.path.getmtime)
    if not so:
        subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.sh'), 'stone_c'], check=True); so = [out + '/stone_c.so']
    fn = ctypes.CDLL(so[0]).raster; P, I = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS'), np.ctypeslib.ndpointer(np.int32, flags='C_CONTIGUOUS')
    fn.argtypes = [ctypes.c_int, P, ctypes.c_int, ctypes.c_int, ctypes.c_float, I, P]
    tri, ba = np.zeros(W * H, np.int32), np.zeros(W * H * 2, np.float32)
    fn(len(f), np.ascontiguousarray(uv[f].reshape(-1).astype(np.float32)), W, H, grow, tri, ba)
    return tri, ba.reshape(-1, 2)


def hem(name, src, dst, land_w=3.0, water_w=2.2):
    V, N, T, U, F = read_glb('%s/models/%s.glb' % (src, name))
    rd = lambda k: np.asarray(Image.open('%s/tex/%s_%s' % (src, name, k)).convert('RGB')).astype(np.float32) / 255
    arm, nor = rd('arm.jpg'), rd('nor.png'); H, W = arm.shape[:2]
    water = (arm[:, :, 1] < 0.24) & (arm[:, :, 2] > 0.86)
    if water.mean() < 1e-4:
        print(name, '没有水，不用收'); return
    tri, ba = raster(U, F, W, H)
    on = tri >= 0
    chart = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(V), len(V))), directed=False)[1]
    piece = np.where(on, chart[F[np.maximum(tri, 0), 0]], -1).reshape(H, W)
    # 离水、离岸各几个像素；只认同一片里头的
    dl, il = nd.distance_transform_edt(~water, return_indices=True); dw, iw = nd.distance_transform_edt(water, return_indices=True)
    land = ~water & (dl < land_w + 1) & (piece[il[0], il[1]] == piece) & (piece >= 0)
    inn = water & (dw < water_w + 1) & (piece[iw[0], iw[1]] == piece) & (piece >= 0)
    at = np.flatnonzero((land | inn).ravel()); f = F[tri[at]]; b = ba[at]; b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
    n = unit(np.einsum('ij,ijk->ik', b, N[f])); t = np.einsum('ij,ijk->ik', b, T[f][:, :, :3]); t = unit(t - n * (t * n).sum(1, keepdims=True)); s = np.cross(n, t) * np.sign(T[f[:, 0], 3:4])
    m = nor.reshape(-1, 3)[at] * 2 - 1; w = unit(t * m[:, :1] + s * m[:, 1:2] + n * m[:, 2:3])
    step = lambda a, b_, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b_ - a), 0, 1))
    isl = land.ravel()[at]; d = np.where(isl, dl.ravel()[at], dw.ravel()[at])
    k = np.where(isl, step(land_w, land_w * 0.45, d), step(water_w, water_w * 0.40, d))
    flat = np.where(isl, step(0.25, 0.60, w[:, 1]), 1.0)                        # 立着的坎不歪，只收糙和湿
    w2 = unit(w * (1 - k * flat)[:, None] + LEAN * (k * flat)[:, None])
    m2 = np.stack([(w2 * t).sum(1), (w2 * s).sum(1), (w2 * n).sum(1)], 1); m2[:, 2] = np.maximum(m2[:, 2], 0.05); m2 = unit(m2)
    nor.reshape(-1, 3)[at] = np.where((k * flat)[:, None] > 0, m2 * 0.5 + 0.5, nor.reshape(-1, 3)[at])
    q = arm.reshape(-1, 3); q[at, 1] = np.where(isl, q[at, 1] + (0.97 - q[at, 1]) * k, q[at, 1]); q[at, 2] = np.where(isl, q[at, 2] * (1 - 0.92 * k), q[at, 2])
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    os.makedirs(dst + '/tex', exist_ok=True)
    for k_, a in (('arm.jpg', arm), ('nor.png', nor)):
        p = '%s/tex/%s_%s' % (dst, name, k_)
        if os.path.islink(p):
            os.remove(p)
        Image.fromarray(u8(a)).save(p, **(dict(quality=95, subsampling=0) if k_[-1] == 'g' and k_[-3] == 'j' else dict(compress_level=6)))
    print('%s 水占 %.1f%%，岸上收了 %d 个像素，水里 %d 个' % (name, 100 * water.mean(), isl.sum(), (~isl).sum()), flush=True)


if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('names', nargs='+'); A.add_argument('--from', dest='src', default='/tmp/taper-props/kit'); A.add_argument('--out', default='')
    A.add_argument('--land', type=float, default=3.0); A.add_argument('--water', type=float, default=2.2); o = A.parse_args()
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for name in o.names:
        hem(name, o.src, o.out or o.src, o.land, o.water)
