"""遮挡：从每片画布上的点往外打一把短线，打着东西的地方就暗。算两份：拼在一起时的、单独一片时的。
  python ao.py      结果存 ao/<名字>.pkl"""
import os, sys
os.environ.setdefault('NUMBA_NUM_THREADS', '1')
import numpy as np, pickle, time
from scipy import ndimage as ndi
import raster, scene
from shell import unit
OUT = os.environ.get('HB_AO', '/home/user/work/hb/ao/'); TEX = os.environ.get('HB_TEX', '/home/user/work/hb/tex/'); os.makedirs(OUT, exist_ok=True)
RAYS, FAR, TPU = 44, 62., 1.25
def embree(V, F):
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    s = rs.EmbreeScene(); TriangleMesh(s, V[F].astype(np.float32)); return s
def dirs(N, r):
    """绕法线的余弦分布。"""
    n = len(N); u, v = r.random(n), r.random(n); a = 2*np.pi*u; q = np.sqrt(v); t = unit(np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))); b = np.cross(N, t); return unit(t*(q*np.cos(a))[:, None]+b*(q*np.sin(a))[:, None]+N*np.sqrt(1-v)[:, None]).astype(np.float32)
def trace(s, P, N, far, rays, seed=0):
    r = np.random.default_rng(seed); o = np.zeros(len(P), np.float32); P = (P+N*.12).astype(np.float32)
    for k in range(rays): d = s.run(P, dirs(N, r), query='DISTANCE'); h = np.clip(1-d/far, 0, 1); o += np.where(d < far, h**.8, 0)
    return 1-o/rays
def low(p):
    """画布缩小后的每个像素：位置、朝向。"""
    f = max(1, int(round(p['tpu']/TPU))) if p['kind'] != 'rim' else 5; h, w = p['ok'].shape; m = p['mesh']; hh, ww = (h+f-1)//f+1, (w+f-1)//f+1; I, t = raster.uv((m['uv']+.5)/f-.5, m['F'], np.hstack([m['V'], m['N']]), hh, ww, .35); return f, I, t >= 0
def job(n):
    d = pickle.load(open(TEX+n+'.pkl', 'rb')); M = scene.load(n)['mesh']; own = embree(M['V'], M['F']); out = []; t0 = time.time()
    for p in d['planes']:
        f, I, hit = low(p); P, N = I[hit][:, :3], unit(I[hit][:, 3:]).astype(np.float32); r = []
        for s, far, k in ((_all, FAR, RAYS), (own, FAR*.6, RAYS*3//4)):
            a = trace(s, P, N, far, k, len(P)); A = np.ones(hit.shape, np.float32); A[hit] = a; _, (iy, ix) = ndi.distance_transform_edt(~hit, return_indices=True); A = A[iy, ix]; w = 1.1 if p['kind'] != 'rim' else .6; r.append((np.clip(ndi.gaussian_filter(A, w), 0, 1)*255).astype(np.uint8))
        out.append((f, *r))
    pickle.dump(out, open(OUT+n+'.pkl', 'wb'), 4); return n, time.time()-t0
def init():
    global _all
    V, F, o = [], [], 0
    for n in scene.names(): m = scene.load(n)['mesh']; V.append(m['V']); F.append(m['F']+o); o += len(m['V'])
    _all = embree(np.vstack(V), np.vstack(F))
if __name__ == '__main__':
    from multiprocessing import Pool
    a = sys.argv[1:] or scene.names(); t = time.time()
    with Pool(4, init) as P:
        for n, s in P.imap_unordered(job, sorted(a, key=lambda n: -os.path.getsize(TEX+n+'.pkl'))): print(n, f'{s:.1f}s', end='  ', flush=True)
    print('\n共', f'{time.time()-t:.0f}s')
