"""正面看过去，参考图的每个像素落在哪一件、朝哪、离轮廓多远。描花纹和取颜色都先问这张表。
  python front.py      存 tex/front.npz（放大 3 倍）"""
import numpy as np, os
import parts
from parts import WK
from kit import normals, px
from raster import ZBuf
from scipy import ndimage as ndi
K = 3; W, H = 832, 1248; FN = f'{WK}/tex/front.npz'
def make():
    M = parts.get(); names = list(M); z = ZBuf(H*K, W*K); nz = np.zeros((H*K, W*K, 3), np.float32); z2 = []
    for n in names: V, N, F, _, _ = normals(M[n][0]); q = px(V); z.add(np.stack([q[:, 0]*K-.5, q[:, 1]*K-.5, -q[:, 2]], 1), F, n); z2.append(N)
    ID = np.full((H*K, W*K), -1, np.int16)
    for k, n in enumerate(names):
        (y, x), f, w = z.pixels(k); ID[y, x] = k; nz[y, x] = (z2[k][f]*w[..., None]).sum(1)
    nz /= np.maximum(np.linalg.norm(nz, axis=2, keepdims=True), 1e-9); e = np.zeros(ID.shape, bool); a = ID[:, 1:] != ID[:, :-1]; b = ID[1:] != ID[:-1]; e[:, 1:] |= a; e[:, :-1] |= a; e[1:] |= b; e[:-1] |= b; d = ndi.distance_transform_edt(~e).astype(np.float32)/K
    np.savez(FN, ID=ID, N=nz.astype(np.float16), Z=np.where(np.isfinite(z.Z), z.Z, 999).astype(np.float32), E=d, names=np.array(names)); return names
def load():
    if not os.path.exists(FN): make()
    z = np.load(FN); return z['ID'], z['N'].astype(np.float32), z['Z'], z['E'], list(z['names'])
if __name__ == '__main__': import time; t = time.time(); print(len(make()), f'{time.time()-t:.1f}s')
