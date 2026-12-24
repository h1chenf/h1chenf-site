"""成品自检：把导出的 .glb 读回来查。
  python check.py 输出目录
查四样：里外朝反的面和看穿的洞、每块壳是不是封口的实心件、贴图和大小、单块照 拼装位置.json 摆回去和整身差多少。
名字带「内火」的两截芯子是套在黑胳膊外面、两头敞着的管子，不查封没封口。"""
import sys, os, json, struct, glob, io, numpy as np
from ao import embree
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def read(fn):
    """名字 → (位置, 法线, uv, 三角)。坐标换回 Blender 的 Z 向上，已经摆到位。"""
    b = open(fn, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[28+n:]; V = J['bufferViews']; out = {}
    def acc(i): a = J['accessors'][i]; v = V[a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); c = NC[a['type']]; return np.frombuffer(B, CT[a['componentType']], a['count']*c, o).reshape(-1, c)
    def go(i, T):
        nd = J['nodes'][i]; T = T+np.array(nd.get('translation', [0, 0, 0.]))
        if 'mesh' in nd:
            P = [p for p in J['meshes'][nd['mesh']]['primitives']]; v, nn, u, f, o = [], [], [], [], 0
            for p in P: A = p['attributes']; x = acc(A['POSITION']).astype(np.float64)+T; v.append(x); nn.append(acc(A['NORMAL'])); u.append(acc(A['TEXCOORD_0'])); f.append(acc(p['indices']).reshape(-1, 3).astype(np.int64)+o); o += len(x)
            z = lambda a: np.vstack(a)[:, [0, 2, 1]]*[1, -1, 1]; out[nd['name']] = (z(v), z(nn), np.vstack(u), np.vstack(f))
        for c in nd.get('children', []): go(c, T)
    for r in J['scenes'][J.get('scene', 0)]['nodes']: go(r, np.zeros(3))
    from PIL import Image
    im = {i.get('name', str(k)): Image.open(io.BytesIO(B[V[i['bufferView']].get('byteOffset', 0):][:V[i['bufferView']]['byteLength']])).size for k, i in enumerate(J.get('images', []))}; return out, im, J
def outside(V, F, n=160, rays=60000, seed=1):
    """从四面八方往里看：先碰到背面的比例（朝反了，或者有洞看穿进去）。"""
    r = np.random.default_rng(seed); s = embree(V.astype(np.float32), F); C = (V.min(0)+V.max(0))/2; R = np.linalg.norm(np.ptp(V, axis=0))/2; d = r.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); k = r.integers(0, len(F), rays); w = r.dirichlet([1, 1, 1], rays); a = V[F]; ar = np.linalg.norm(np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]), axis=1); k = r.choice(len(F), rays, p=ar/ar.sum()); q = (a[k]*w[..., None]).sum(1); o = (q-d*R*3).astype(np.float32); h = s.run(o, d.astype(np.float32), query='INTERSECT'); g = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); g /= np.linalg.norm(g, axis=1, keepdims=True)+1e-12; m = h >= 0; back = (g[h[m]]*d[m]).sum(1) > .05; return back.mean(), h[m][back], o[m][back]
def closed(V, F):
    """按位置并点以后，只被一个面用到的边（开口）有几条，短过百分之五毫米的是取整误差，不算；体积是正是负。一根根线是两头敞着的管子（扎在壳里），不算。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, i = np.unique(np.round(V/2e-6).astype(np.int64), axis=0, return_inverse=True); f = i.reshape(-1)[F]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f = f[ok]; K = i.max()+1; e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); s = np.sort(e, 1); u, c = np.unique(s[:, 0]*K+s[:, 1], return_counts=True); P = np.zeros((K, 3)); P[i.reshape(-1)] = V; o = u[c == 1]; o = o[np.linalg.norm(P[o//K]-P[o % K], axis=1) > 5e-5]//K
    n, lb = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(K, K)), directed=False); op = np.bincount(lb[o], minlength=n); tube = (op == 10) & (np.bincount(lb[f[:, 0]], minlength=n) < 500); a = V[F]; return int(op[~tube].sum()), int(tube.sum()), np.einsum('ij,ij->', a[:, 0], np.cross(a[:, 1], a[:, 2]))/6
def main():
    out = sys.argv[1].rstrip('/'); bad = []; W, im, _ = read(out+'/隐藏BOSS_整身.glb'); J = json.load(open(out+'/拼装位置.json'))['部件']; V = np.vstack([w[0] for w in W.values()]); o = np.r_[0, np.cumsum([len(w[0]) for w in W.values()])]; F = np.vstack([w[3]+k for w, k in zip(W.values(), o)]); own = np.repeat(np.arange(len(W)), [len(w[3]) for w in W.values()]); print('整身：', len(W), '件', len(F), '三角面', im, '高 %.3f 米' % np.ptp(V[:, 2]), '脚底', round(V[:, 2].min(), 4))
    b, h, _ = outside(V, F, rays=300000); print(f'  从外面看先碰到背面的：{b:.3%}', {list(W)[k]: int(c) for k, c in zip(*np.unique(own[h], return_counts=True)) if c > 8})
    if b > .002: bad.append('整身有看穿的地方')
    S = sorted(glob.glob(out+'/单片/*/*.glb')); tot = 0; mx = 0; rows = []
    for fn in S:
        n = os.path.basename(fn)[:-4]; w, im, _ = read(fn); v, nn, u, f = next(iter(w.values())); b, h, _ = outside(v, f); op, line, vol = closed(v, f); a = v[f]; g = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); flip = ((g*nn[f].mean(1)).sum(1) < 0).mean(); sz = max(max(s) for s in im.values()); tot += os.path.getsize(fn); e = ''
        if n in J:
            q = W[n][0]; m = v+np.array(J[n]['位置_米']); from_ = np.sort(m, 0); d = np.abs(np.stack([m.min(0)-q.min(0), m.max(0)-q.max(0)])).max(); mx = max(mx, d); e = f'摆回去差 {d*1000:.2f} 毫米'
        rows.append((n, len(f), b, op, vol, flip, sz)); core = '内火' in n; note = [t for t, c in (('看得到背面 %.2f%%' % (b*100), b > .004 and not core), (f'开口边 {op}', op > 3 and not core), ('体积是负的', vol < 0), ('贴图太大', sz > 2048), ('法线和面反 %.2f%%' % (flip*100), flip > .025), (e, e and d > .0005)) if c]
        if note: bad.append(n+'：'+'，'.join(note))
    if rows: R = np.array([r[1:] for r in rows], float); sh = np.array(['内火' not in r[0] for r in rows]); print(f'单块：{len(rows)} 个 .glb，共 {tot/1e6:.0f} MB；三角面 {int(R[:, 0].min())} 到 {int(R[:, 0].max())}；除线头和芯子外的开口边合计 {int(R[sh, 2].sum())}；背面最多 {R[sh, 1].max():.3%}；摆回去最多差 {mx*1000:.2f} 毫米')
    print('没有问题' if not bad else '要看的：\n  '+'\n  '.join(bad))
if __name__ == '__main__': main()
