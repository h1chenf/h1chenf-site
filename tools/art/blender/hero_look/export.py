"""导成 .glb 给残亭拍：export.py <出到哪.glb> <人:姿势:站在 x 哪:远近 y>…"""
import os, sys, json, struct, pickle, numpy as np
from paths import WORK
from cloth import nrm, shell
REN = {'影': '影', '发': '影发', '发底': '影发', '袍': '影衣', '裤': '影裤', '靴': '影靴'}
def glb(path, parts):
    """parts: [(名字, 料子, V, Q)]，Blender 坐标 → glTF（y 朝上）"""
    buf = bytearray(); views, accs, meshes, nodes, mats = [], [], [], [], []; mi = {}
    def acc(a, ct, ty, tgt, mm=False):
        while len(buf) % 4: buf.append(0)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=tgt)); buf.extend(a.tobytes()); d = dict(bufferView=len(views)-1, componentType=ct, count=len(a) if ty != 'SCALAR' else a.size, type=ty)
        if mm: d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(d); return len(accs)-1
    for nm, mt, V, Q in parts:
        Q = np.asarray(Q); T = np.vstack([Q[:, [0, 1, 2]], Q[Q[:, 2] != Q[:, 3]][:, [0, 2, 3]]]); u, inv = np.unique(T, return_inverse=True); N = nrm(V, Q)[u]; X = np.asarray(V)[u]; P = np.stack([X[:, 0], X[:, 2], -X[:, 1]], 1).astype(np.float32); N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1).astype(np.float32); T = inv.reshape(-1, 3).astype(np.uint32)
        if mt not in mi: mi[mt] = len(mats); mats.append(dict(name=mt, doubleSided=True))
        meshes.append(dict(name=nm, primitives=[dict(attributes=dict(POSITION=acc(P, 5126, 'VEC3', 34962, True), NORMAL=acc(N, 5126, 'VEC3', 34962)), indices=acc(T, 5125, 'SCALAR', 34963), material=mi[mt])])); nodes.append(dict(name=nm, mesh=len(meshes)-1))
    J = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(buf))])).encode()
    while len(J) % 4: J += b' '
    while len(buf) % 4: buf.append(0)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28+len(J)+len(buf))+struct.pack('<I4s', len(J), b'JSON')+J+struct.pack('<I4s', len(buf), b'BIN\0')+bytes(buf))
def who(k, nm, at=0., far=0., root=None):
    res, E = pickle.load(open(WORK/f'm_{k}_{nm.replace(":", "_")}.pkl', 'rb')); out = []; dx = 0. if nm == 'calm' else E[0][1][0]
    for n, x in res.items():
        V, Q = np.asarray(x['V'], float), np.asarray(x['F']); Q = Q if Q.shape[1] == 4 else np.c_[Q, Q[:, 2]]
        if x['mat'] in ('袍', '裤'): V, Q = shell(V, Q, .004)
        out.append((f'{k}{at:.1f}_{n}', REN.get(x['mat'], x['mat']), V+[at-dx, far, 0], Q))
    return out
if __name__ == '__main__':
    P = []
    for a in sys.argv[2:]: q = a.split('/'); P += who(q[0], q[1], float(q[2]) if len(q) > 2 else 0., float(q[3]) if len(q) > 3 else 0.)
    glb(sys.argv[1], P); print(sys.argv[1], round(os.path.getsize(sys.argv[1])/1e6, 1), 'MB')
