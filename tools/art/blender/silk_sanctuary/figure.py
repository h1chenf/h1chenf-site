"""雕像的身子：借裁缝自己的模型（头、头发、上身、两条胳膊），换一个垂手站着的姿势。她给自己立的像，长得当然是她。
模型坐标：米，x 朝前，y 她的左边，z 向上，脚底 0、头顶 2.62。返回时转成朝镜头：x 向右，y 往里。"""
import os, numpy as np
import plan
from kit import unit
RIG = os.environ.get('TAILOR_FILES', '/mnt/project-files/art-tools/boss-tailor') + '/绑骨_第1版/tailor_rig.npz'
def rot(ax, d): a = np.radians(d); c, s = np.cos(a), np.sin(a); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; R = np.eye(3); R[i, i] = R[j, j] = c; R[i, j] = -s; R[j, i] = s; return R
def chain(*q):
    R = np.eye(3)
    for ax, d in q: R = R @ rot(ax, d)
    return R


def pose(head_yaw=15, head_down=11):
    """每根骨头相对父骨头转多少。左右胳膊放下来贴着身子，手指松着；身子往她左边（画面右）转一点，头再转一点、低一点。"""
    J = {'hips': chain(('z', 9)), 'spine': chain(('z', 3), ('x', 1.5)), 'chest': chain(('z', 3), ('x', -1.0)), 'neck': chain(('z', head_yaw * .38), ('y', head_down * .35)), 'head': chain(('z', head_yaw * .62), ('y', head_down * .65), ('x', 2.5))}
    for s, q in (('L', 1), ('R', -1)):
        J['shoulder_' + s] = chain(('x', -3 * q)); J['uarm_' + s] = chain(('x', (-20 if q > 0 else -19) * q), ('y', -3)); J['farm_' + s] = chain(('x', -13 * q), ('y', -9 if q > 0 else -12)); J['hand_' + s] = chain(('x', -1 * q), ('z', 26 * q), ('y', 4))
        for f, (a, b, c, sp) in dict(idx=(6, 14, 10, -3), mid=(10, 20, 14, 0), rng=(13, 25, 18, 2), pky=(15, 27, 20, 6)).items():
            for i, d in enumerate((a, b, c)): J[f'{f}{i + 1}_{s}'] = ('curl', d, sp if i == 0 else 0, q)
        J['thb1_' + s] = ('curl', 5, 0, q); J['thb2_' + s] = ('curl', 9, 0, q)
    return J


def body(keep=('head', 'hair', 'torso', 'arm_L', 'arm_R', 'under'), **kw):
    """返回 {部位: (点, 面)} 和 {骨头: (位置, 朝向矩阵)}，都已转成朝镜头。"""
    z = np.load(RIG, allow_pickle=True); P, F, L, H, TT, bn, par, wi, ww = (z[k] for k in ('P', 'F', 'L', 'H', 'TT', 'bn', 'par', 'wi', 'ww')); P = P.astype(float); H = H.astype(float); n = [str(b) for b in bn]; J = pose(**kw); R = np.zeros((len(n), 3, 3)); h = np.zeros((len(n), 3))
    for i, b in enumerate(n):
        q = J.get(b); l = np.eye(3)
        if isinstance(q, tuple):                                                                                       # 手指绕着手背横过来的那根轴弯
            _, d, sp, side = q; w = n.index('hand_' + b[-1]); a = unit(TT[i] - H[i]); across = unit(H[n.index('idx1_' + b[-1])] - H[n.index('pky1_' + b[-1])]); palm = unit(np.cross(a, across)) * side; ax = unit(np.cross(palm, a)); t = np.radians(d); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); l = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
        elif q is not None: l = q
        if par[i] < 0: R[i], h[i] = l, H[i]
        else: R[i] = R[par[i]] @ l; h[i] = h[par[i]] + R[par[i]] @ (H[i] - H[par[i]])
    V = sum(ww[:, j:j + 1] * (h[wi[:, j]] + np.einsum('nij,nj->ni', R[wi[:, j]], P - H[wi[:, j]])) for j in range(ww.shape[1])); W = np.stack([V[:, 1], -V[:, 0], V[:, 2]], 1); out = {}; lab = np.array([str(x) for x in L]); fl = lab[F[:, 0]]
    for k in keep: f = F[fl == k]; u, inv = np.unique(f, return_inverse=True); out[k] = (W[u], inv.reshape(-1, 3))
    B = {b: (np.array([h[i][1], -h[i][0], h[i][2]]), R[i]) for i, b in enumerate(n)}; return out, B


if __name__ == '__main__':
    import sys, sdfkit as sk; from PIL import Image
    D, B = body(); V, Q, o = [], [], 0
    for k, (v, f) in D.items(): V.append(v); Q.append(np.c_[f, f[:, 2]] + o); o += len(v); print(k, len(v), v.min(0).round(2), v.max(0).round(2))
    V = np.vstack(V) * 100; Q = np.vstack(Q); N = sk.normals(V, Q); A = sk.ao(V, Q, N); ims = []
    for yaw, cz, sc in ((0, 195, 6.0), (-30, 195, 6.0), (0, 243, 18.0), (-24, 243, 18.0)): S = sk.Shot(V, Q, yaw, 0, 620, 900, 0 if sc < 10 else 2, cz, sc); ims.append(S.image(sk.clay(S, N, A, key=(.55, -.6, .7)), (40, 42, 48)))
    Image.fromarray(sk.strip(ims)).save(sys.argv[1]); print({k: B[k][0].round(3).tolist() for k in ('hips', 'hand_L', 'hand_R', 'head', 'mid3_L')})
