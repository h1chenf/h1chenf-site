"""成品自检：把导出的 .glb 读回来查。  python check.py 模型.glb            带骨架的：python check.py 白骑士_骨架.glb 骨架.npz
查：从外面先碰到背面的（面朝反了、有洞看穿）、飘着没挨着任何东西的碎块、退化的面、名字和 部件和关节.json 对不对得上、披风底下的东西有没有戳出来。"""
import sys, os, json, struct, io, numpy as np
from paint import embree
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}; M = 4.4/1127
def read(fn):
    """名字 → (位置 Z 向上、法线、uv、三角)，已经摆到位；还有贴图大小。"""
    b = open(fn, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[28+n:]; V = J['bufferViews']; out = {}
    def acc(i): a = J['accessors'][i]; v = V[a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); c = NC[a['type']]; return np.frombuffer(B, CT[a['componentType']], a['count']*c, o).reshape(-1, c)
    def go(i, T):
        nd = J['nodes'][i]; T = T+np.array(nd.get('translation', [0, 0, 0.]))
        if 'mesh' in nd:
            v, nn, u, f, o = [], [], [], [], 0
            for p in J['meshes'][nd['mesh']]['primitives']: A = p['attributes']; x = acc(A['POSITION']).astype(np.float64)+T; v.append(x); nn.append(acc(A['NORMAL'])); u.append(acc(A['TEXCOORD_0'])); f.append(acc(p['indices']).reshape(-1, 3).astype(np.int64)+o); o += len(x)
            z = lambda a: np.vstack(a)[:, [0, 2, 1]]*[1, -1, 1]; out[nd['name']] = (z(v), z(nn), np.vstack(u), np.vstack(f))
        for c in nd.get('children', []): go(c, T)
    for r in J['scenes'][J.get('scene', 0)]['nodes']: go(r, np.zeros(3))
    from PIL import Image
    return out, {i.get('name', str(k)): Image.open(io.BytesIO(B[V[i['bufferView']].get('byteOffset', 0):][:V[i['bufferView']]['byteLength']])).size for k, i in enumerate(J.get('images', []))}
def rigged(fn, npz):
    """带骨架的读回来，和算动作用的 骨架.npz 对：骨头在哪、谁连谁、每个点归谁；再摆一个姿势，两边蒙皮出来要一样。"""
    import pose
    from scipy.spatial import cKDTree
    r = pose.Rig(npz); b = open(fn, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[28+n:]; V = J['bufferViews']; nd = J['nodes']; bad = []
    def acc(i): a = J['accessors'][i]; v = V[a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); c = {**NC, 'MAT4': 16}[a['type']]; st = v.get('byteStride', 0); d = CT[a['componentType']]; w = np.dtype(d).itemsize*c; return np.frombuffer(B, d, a['count']*c, o).reshape(-1, c) if st in (0, w) else np.lib.stride_tricks.as_strided(np.frombuffer(B, np.uint8, offset=o), (a['count'], w), (st, 1)).copy().view(d)
    up = {c: i for i, x in enumerate(nd) for c in x.get('children', [])}; Wm = {}
    def loc(x):
        if 'matrix' in x: return np.array(x['matrix'], float).reshape(4, 4).T
        a, b_, c, d = x.get('rotation', [0, 0, 0, 1.]); R = np.array([[1-2*(b_*b_+c*c), 2*(a*b_-c*d), 2*(a*c+b_*d)], [2*(a*b_+c*d), 1-2*(a*a+c*c), 2*(b_*c-a*d)], [2*(a*c-b_*d), 2*(b_*c+a*d), 1-2*(a*a+b_*b_)]]); T = np.eye(4); T[:3, :3] = R*np.array(x.get('scale', [1, 1, 1.])); T[:3, 3] = x.get('translation', [0, 0, 0]); return T
    def world(i):
        if i not in Wm: Wm[i] = (world(up[i]) if i in up else np.eye(4))@loc(nd[i])
        return Wm[i]
    P = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.]]); sk = J['skins'][0]; jn = [nd[j]['name'] for j in sk['joints']]; ib = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); W0 = np.array([world(j) for j in sk['joints']]); e = np.abs(W0@ib-np.eye(4)).max(); I = np.array([r.i.get(x, -1) for x in jn]); hd = np.abs(W0[:, :3, 3]-r.H[I]@P.T).max(); pa = sum(nd[up[j]]['name'] != r.names[r.par[r.i[x]]] for j, x in zip(sk['joints'], jn) if r.par[r.i[x]] >= 0)
    print(f'骨头 {len(jn)}（该有 {len(r.names)}），静止矩阵差 {e:.1e}，骨头位置差 {hd*1000:.3f} 毫米，父子关系不对的 {pa}')
    if len(jn) != len(r.names) or (I < 0).any() or e > 1e-3 or hd > 1e-3 or pa: bad.append('骨头')
    A = {**pose.rest(r), **pose.poses(r)['突刺']}; h, R, _ = pose.solve(r, A); S = np.einsum('ab,nbc,dc->nad', P, R, P); t = (h-np.einsum('nij,nj->ni', R, r.H))@P.T; Q = r.skin(h, R)@P.T; X = r.P@P.T; worst = {}; cnt = 0; ws = 0.
    for x in nd:
        if 'mesh' not in x: continue
        k = r.parts.index(x['name']); a, b_ = r.off[k], r.off[k+1]; T = cKDTree(X[a:b_])
        for p in J['meshes'][x['mesh']]['primitives']:
            q = p['attributes']; v = acc(q['POSITION']).astype(float); jj = I[acc(q['JOINTS_0']).astype(int)]; w = acc(q['WEIGHTS_0']).astype(float); w = w/np.iinfo(CT[J['accessors'][q['WEIGHTS_0']]['componentType']]).max if J['accessors'][q['WEIGHTS_0']]['componentType'] != 5126 else w; ws = max(ws, np.abs(w.sum(1)-1).max()); y = (w[..., None]*(np.einsum('nkij,nj->nki', S[jj], v)+t[jj])).sum(1); d, j = T.query(v); cnt += len(v); worst[x['name']] = max(worst.get(x['name'], 0), np.linalg.norm(y-Q[a:b_][j], axis=1).max(), d.max())
    m = sorted(worst.items(), key=lambda z: -z[1])[:4]; print(f'{len(worst)} 件 {cnt} 点，权重和差 {ws:.1e}；摆成突刺以后和 npz 那边蒙出来最多差', {n: f'{v*1000:.2f} 毫米' for n, v in m})
    if m[0][1] > .004 or ws > 1e-2 or len(worst) != len(r.parts): bad.append('蒙皮')
    print('骨架对得上' if not bad else '有问题：'+'、'.join(bad))
def main():
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    fn = sys.argv[1]; W, im = read(fn); nm = list(W); o = np.r_[0, np.cumsum([len(W[n][0]) for n in nm])]; V = np.vstack([W[n][0] for n in nm]); N = np.vstack([W[n][1] for n in nm]); F = np.vstack([W[n][3]+k for n, k in zip(nm, o)]); own = np.repeat(np.arange(len(nm)), [len(W[n][3]) for n in nm]); bad = []
    print(len(nm), '件', len(F), '三角面，贴图', im, '高 %.3f 米，最低 %.4f' % (np.ptp(V[:, 2]), V[:, 2].min())); a = V[F]; g = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); ar = np.linalg.norm(g, axis=1); g = g/np.maximum(ar, 1e-12)[:, None]; print('  坏数', int((~np.isfinite(V)).sum()), ' 面积几乎为零的面', int((ar < 1e-10).sum()))
    r = np.random.default_rng(1); K = 400000; op = np.array([not n.startswith('玻璃') for n in nm])[own]; Fo, go, oo = F[op], g[op], own[op]; s = embree(V, Fo); d = r.normal(size=(K, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); k = r.choice(len(Fo), K, p=ar[op]/ar[op].sum()); q = (V[Fo[k]]*r.dirichlet([1, 1, 1], K)[..., None]).sum(1); h = s.run((q-d*12).astype(np.float32), d.astype(np.float32), query='INTERSECT'); ok = h >= 0; b = (go[h[ok]]*d[ok]).sum(1) > 0; w = np.bincount(oo[h[ok]][b], minlength=len(nm)); t = np.bincount(oo[h[ok]], minlength=len(nm)); print(f'  从外面先碰到背面 {b.mean():.2%}', {nm[i]: f'{w[i]}/{t[i]}' for i in np.argsort(-w)[:6] if w[i] > 40})
    if b.mean() > .006: bad.append('背面露得多')
    _, i = np.unique(np.round(V/2e-6).astype(np.int64), axis=0, return_inverse=True); f = i.reshape(-1)[F]; e = np.vstack([f[:, :2], f[:, 1:]]); n, lb = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(i.max()+1,)*2), directed=False); lv = lb[i.reshape(-1)]; T = cKDTree(V); m = np.bincount(lv, minlength=n); far = []
    fl = lb[f[:, 0]]; PV = np.zeros((i.max()+1, 3)); PV[i.reshape(-1)] = V
    for c in np.flatnonzero((m > 0) & (m < 4000)):
        j = np.flatnonzero(lv == c); x = V[j]
        if len(j) > 200: x = x[::len(j)//200+1]
        near = 9.
        for kk in (24, 400):
            dd, jj = T.query(x, k=min(kk, len(V))); q = np.where(lv[jj] != c, dd, 9.); near = min(near, q.min())
            if near < 9: break
        if near > .012:
            al = embree(V, F[fl != c]); u = r.normal(size=(300, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); p = V[j][r.integers(0, len(j), 300)]; hh = al.run(p.astype(np.float32), u.astype(np.float32), query='INTERSECT'); hd = al.run(p.astype(np.float32), u.astype(np.float32), query='DISTANCE'); z = hh >= 0; dn = hd[z].min() if z.any() else 9.
            ed = e[(lb[e[:, 0]] == c)]; ed = ed[r.permutation(len(ed))[:400]]; pa, pb = PV[ed[:, 0]], PV[ed[:, 1]]; L_ = np.linalg.norm(pb-pa, axis=1); ok_ = L_ > 1e-5; pa, pb, L_ = pa[ok_], pb[ok_], L_[ok_]
            for p0, p1 in ((pa, pb), (pb, pa)):      # 边有没有扎进别的东西：扎进去就不算飘着
                dv = ((p1-p0)/L_[:, None]).astype(np.float32); hh = al.run(p0.astype(np.float32), dv, query='INTERSECT'); hd = al.run(p0.astype(np.float32), dv, query='DISTANCE')
                if ((hh >= 0) & (hd < L_)).any(): dn = 0
            if dn > .012: own_ = own[np.flatnonzero(fl == c)[0]]; far.append((nm[own_], len(j), round(float(min(near, dn))*1000), np.round([x[:, 0].mean()/M+405, 1135-x[:, 2].mean()/M]).astype(int).tolist()))
    print('  离别的东西超过 12 毫米的碎块', len(far), far[:12])
    if 1:      # 身上的东西有没有从披风背后戳出来
        c = W['披风']; sc = embree(c[0], c[3]); o_ = {}
        for x in nm:
            if x.split('_')[0] in ('披风', '褶布', '头巾', '盾框', '花窗格', '窗芯', '花心', '玻璃', '骑枪'): continue
            v = W[x][0]; v = v[v[:, 1] > 0]
            if len(v): p = np.stack([np.clip(v[:, 0], -.23, .23)*.6, np.full(len(v), -.04), v[:, 2]], 1); u = p-v; l = np.linalg.norm(u, axis=1); u /= l[:, None]; z = sc.run((v+u*2e-4).astype(np.float32), u.astype(np.float32), query='DISTANCE'); z = (z < l) & (z > .003); z.any() and o_.__setitem__(x, int(z.sum()))
        print('  戳到披风外面的点', o_)
    j = os.path.join(os.path.dirname(fn), '部件和关节.json')
    if os.path.exists(j): J = json.load(open(j)); p = set(J.get('部件', J)); print('  json 里有模型里没有', sorted(p-set(nm))[:5], ' 模型里有 json 里没有', sorted(set(nm)-p)[:5])
    print('要看的：'+'，'.join(bad) if bad else '没有大问题')
if __name__ == '__main__': rigged(*sys.argv[1:3]) if len(sys.argv) > 2 else main()
