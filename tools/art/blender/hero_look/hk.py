"""主角的骨架和动作：从新工程里读，坐标换成 Blender 的（x 朝前也就是画面右边，y 离镜头远，z 朝上）。"""
import json, struct, gzip, numpy as np
from paths import HERO
R = str(HERO)+'/'
_b = open(R+'hero.glb', 'rb').read(); _n = struct.unpack('<I', _b[12:16])[0]; J = json.loads(_b[20:20+_n]); BIN = _b[20+_n+8:]
T = json.load(open(R+'moves.json')); L = json.load(open(R+'loco.json')); BONES = T['bones']; PAR = T['parents']; I = {b: i for i, b in enumerate(BONES)}
D = np.frombuffer(gzip.decompress(open(R+'poses.bin.gz', 'rb').read()), np.float32).reshape(-1, 31*7+2).astype(float)
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # 引擎 → Blender
def quat(q):
    x, y, z, w = [q[..., i] for i in range(4)]; M = np.empty(q.shape[:-1]+(3, 3)); M[..., 0, 0] = 1-2*(y*y+z*z); M[..., 0, 1] = 2*(x*y-z*w); M[..., 0, 2] = 2*(x*z+y*w); M[..., 1, 0] = 2*(x*y+z*w); M[..., 1, 1] = 1-2*(x*x+z*z); M[..., 1, 2] = 2*(y*z-x*w); M[..., 2, 0] = 2*(x*z-y*w); M[..., 2, 1] = 2*(y*z+x*w); M[..., 2, 2] = 1-2*(x*x+y*y); return M
def fk(p, q):
    """每根骨头的 位置、朝向（Blender 坐标）"""
    M = quat(q); H = np.empty((31, 3)); G = np.empty((31, 3, 3))
    for b in range(31):
        a = PAR[b]
        if a < 0: H[b], G[b] = p[b], M[b]
        else: H[b] = H[a]+G[a]@p[b]; G[b] = G[a]@M[b]
    return H@C.T, np.einsum('ij,njk->nik', C, G)
_nd = {x['name']: x for x in J['nodes']}
REST = fk(np.array([_nd[b].get('translation', [0, 0, 0]) for b in BONES], float), np.array([_nd[b].get('rotation', [0, 0, 0, 1]) for b in BONES], float))
def frame(i): d = D[i]; a = d[:217].reshape(31, 7); return fk(a[:, :3], a[:, 3:])+(d[217:],)
def skin(P, wi, ww, pose):
    """按权重把静止姿势的点 P 摆到 pose=(H,G)"""
    H, G = pose[:2]; H0, G0 = REST; A = np.einsum('nij,nkj->nik', G, G0); t = H-np.einsum('nij,nj->ni', A, H0); return sum(ww[:, k, None]*(np.einsum('nij,nj->ni', A[wi[:, k]], P)+t[wi[:, k]]) for k in range(wi.shape[1]))
if __name__ == '__main__':
    np.set_printoptions(precision=3, suppress=True)
    for b in BONES: print(b, REST[0][I[b]])
    print([(k, v['start'], v['n'], v.get('title')) for k, v in T['clips'].items()])
    print(L.keys()); print(str(L)[:1500])
