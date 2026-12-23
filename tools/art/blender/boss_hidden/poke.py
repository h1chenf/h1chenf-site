"""绕着他转一圈，找底下那片从上面那片里戳出来的小块：一小撮像素，四周几乎全是同一片别的壳。用法：python poke.py（用的是 parts 里的网格，壳改完就能跑）。
手套指缝里看见的后摆、靴跟两道开口里看见的黑脚，也会报出来，那些是对的。"""
import numpy as np
from scipy import ndimage as ndi
import look, raster, scene
K = 5.; BOX = (-175, -5, 175, 735)
def ids(M, yaw):
    """这个方向上每个像素是哪一片、多深。"""
    r, u, d = look.cam(yaw); Z = raster.ZBuf(int((BOX[3]-BOX[1])*K), int((BOX[2]-BOX[0])*K))
    for m in M: V = m['V'].astype(float); Z.add(np.stack([(V@r-BOX[0])*K-.5, (BOX[3]-V@u)*K-.5, V@d], 1), m['F'])
    I = np.full(Z.T.shape, -1, np.int16)
    for i, (a, F, _) in enumerate(Z.parts): I[(Z.T >= a) & (Z.T < a+len(F))] = i
    return I, Z.Z, (r, u, d)
def spots(step=30, small=.06, ring=.88, least=12):
    N = scene.names(); M = [scene.load(n)['mesh'] for n in N]; R = {}
    for yaw in range(0, 360, step):
        I, Z, (r, u, d) = ids(M, yaw)
        for i, n in enumerate(N):
            L, k = ndi.label(I == i)
            if k < 2: continue
            A = np.bincount(L.ravel())[1:]; at = ndi.find_objects(L)
            for j in np.nonzero((A > least) & (A < small*A.sum()))[0]:
                s = tuple(slice(max(q.start-2, 0), q.stop+2) for q in at[j]); c = L[s] == j+1; v, m = np.unique(I[s][ndi.binary_dilation(c) & ~c], return_counts=True); t = v[m.argmax()]
                if t < 0 or m.max() < ring*m.sum(): continue
                y, x = (q.mean()+e.start+.5 for q, e in zip(np.nonzero(c), s)); R.setdefault((n, N[t]), []).append((yaw, A[j]/K**2, (r*(x/K+BOX[0])+u*(BOX[3]-y/K)+d*Z[s][c].mean()).round().astype(int).tolist()))
    return R
if __name__ == '__main__':
    R = spots()
    for (a, b), v in sorted(R.items(), key=lambda q: -max(x[1] for x in q[1])): w = max(v, key=lambda x: x[1]); print(f'{a} 从 {b} 里露出来：最大一块 {w[1]:.1f} 平方单位，朝向 {w[0]} 度，在 {w[2]}，一共 {len(v)} 次')
    if not R: print('没有')
