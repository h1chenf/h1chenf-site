"""把一块曲面摊平成贴图画布：先按行展开，再用 ARAP 把走样压到最小。画布上的长度等于曲面上的长度。"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
def grid_faces(ni, nj):
    a = np.arange(ni*nj).reshape(ni, nj); q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); return np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def develop(P, c=None):
    """P (ni,nj,3)：i 沿长向（往下），j 沿横向。中列立直，每行往两边按弧长摊开。返回 (ni,nj,2) = (横, 纵)。"""
    ni, nj = P.shape[:2]; c = nj//2 if c is None else c; dj = np.linalg.norm(np.diff(P, axis=1), axis=2); s = np.concatenate([np.zeros((ni, 1)), np.cumsum(dj, 1)], 1); s = s-s[:, c:c+1]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, c], axis=0), axis=1))]; return np.stack([s, np.repeat(d[:, None], nj, 1)], -1)
def arap(V, F, U, it=12):
    """V (n,3) F (m,3) 初值 U (n,2)。"""
    V = np.asarray(V, float); F = np.asarray(F); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e = b-a; l = np.linalg.norm(e, axis=1); ok = l > 1e-9; ar = np.linalg.norm(np.cross(b-a, c-a), axis=1); ok &= ar > 1e-7; F = F[ok]; a, b, c, e, l = a[ok], b[ok], c[ok], e[ok], l[ok]
    x = e/l[:, None]; n = np.cross(x, c-a); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); y = np.cross(n, x); L = np.zeros((len(F), 3, 2)); L[:, 1, 0] = l; L[:, 2, 0] = ((c-a)*x).sum(1); L[:, 2, 1] = ((c-a)*y).sum(1)
    n_ = len(V); W = []; 
    for k in range(3):
        i, j, o = k, (k+1) % 3, (k+2) % 3; p, q = L[:, i]-L[:, o], L[:, j]-L[:, o]; W.append(np.clip((p*q).sum(1)/np.maximum(np.abs(p[:, 0]*q[:, 1]-p[:, 1]*q[:, 0]), 1e-9), .02, 50))
    I, J, D = [], [], []
    for k in range(3):
        i, j = F[:, k], F[:, (k+1) % 3]; w = W[k]; I += [i, j, i, j]; J += [j, i, i, j]; D += [-w, -w, w, w]
    A = sp.csc_matrix((np.concatenate(D), (np.concatenate(I), np.concatenate(J))), (n_, n_))+sp.eye(n_)*1e-7; lu = sla.splu(A.tocsc()); U = np.array(U, float)
    s0 = np.sign(((U[F[:, 1]]-U[F[:, 0]])[:, 0]*(U[F[:, 2]]-U[F[:, 0]])[:, 1]-(U[F[:, 1]]-U[F[:, 0]])[:, 1]*(U[F[:, 2]]-U[F[:, 0]])[:, 0]).sum())
    if s0 < 0: L = L*[1, -1]           # 初值是镜像的就按镜像摊
    for _ in range(it):
        M = np.zeros((len(F), 2, 2))
        for k in range(3): du = U[F[:, (k+1) % 3]]-U[F[:, k]]; dl = L[:, (k+1) % 3]-L[:, k]; M += W[k][:, None, None]*du[:, :, None]*dl[:, None, :]
        th = np.arctan2(M[:, 1, 0]-M[:, 0, 1], M[:, 0, 0]+M[:, 1, 1]); co, si = np.cos(th), np.sin(th); B = np.zeros((n_, 2))
        for k in range(3):
            i, j = F[:, k], F[:, (k+1) % 3]; dl = L[:, (k+1) % 3]-L[:, k]; r = W[k][:, None]*np.stack([co*dl[:, 0]-si*dl[:, 1], si*dl[:, 0]+co*dl[:, 1]], 1)
            for q in range(2): B[:, q] += np.bincount(j, r[:, q], n_)-np.bincount(i, r[:, q], n_)
        U = lu.solve(B)
    return U
def flatten(P, it=12, c=None):
    ni, nj = P.shape[:2]; U = develop(P, c); return arap(P.reshape(-1, 3), grid_faces(ni, nj), U.reshape(-1, 2), it).reshape(ni, nj, 2)
def stretch(P, U):
    """检查：每个小三角的两向拉伸，返回 1%/50%/99%。"""
    F = grid_faces(*P.shape[:2]); V = P.reshape(-1, 3); u = U.reshape(-1, 2); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; x = b-a; l = np.linalg.norm(x, axis=1); g = l > 1e-6; x = x/np.maximum(l, 1e-9)[:, None]; cx = ((c-a)*x).sum(1); cy = np.sqrt(np.maximum(((c-a)**2).sum(1)-cx**2, 1e-12)); g &= cy > 1e-3
    du1 = (u[F[:, 1]]-u[F[:, 0]])/np.maximum(l, 1e-9)[:, None]; du2 = (u[F[:, 2]]-u[F[:, 0]]-du1*cx[:, None])/np.maximum(cy, 1e-3)[:, None]; J = np.stack([du1, du2], -1)[g]; s = np.linalg.svd(J, compute_uv=False); return np.percentile(s, (1, 50, 99)).round(3)
