"""减到游戏面数。身子和裤子重排成顺着肢体走的四边形；头发、手、鞋靴、头、面具按轮廓减面；筒子和布本来就是按游戏面数搭的，照搬。
左右成对的只减左边，右边镜过去，两边共用一块贴图。
low(parts, who) → [dict(name, V, F 三角, N, kind, ins, mir 照着谁镜的, src=(密的点, 密的法线) 或 None)]"""
import numpy as np
from sdfkit import *
def tri(Q): T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); return T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])].astype(np.int32)
def tnormals(V, F): return normals(np.asarray(V, np.float32), np.c_[F, F[:, 2]].astype(np.int32))
def area(v, f): return .5*np.linalg.norm(np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]), axis=1)
def clean(V, F): F = F[area(V, F) > 1e-7]; k, i = np.unique(F, return_inverse=True); return V[k], i.reshape(-1, 3).astype(np.int32)
def to_mesh(v, f, name='m'):
    import bpy
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index', np.asarray(f, np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, len(f)*3, 3, dtype=np.int32)); me.update(calc_edges=True); return me
def read(me):
    a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', a); me.calc_loop_triangles(); b = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('vertices', b); return a.reshape(-1, 3), b.reshape(-1, 3)
def coarse(V, F, n):
    import fast_simplification as fs
    return clean(*fs.simplify(np.asarray(V, np.float32), F, target_count=n, agg=4)) if len(F) > n*1.2 else (np.asarray(V, np.float32), F)
def collapse(V, F, n, sym=False):
    """按轮廓减面，准准压到 n 个三角。"""
    import bpy
    V, F = coarse(V, F, n*9); me = to_mesh(V, F); ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = n/len(F); m.use_collapse_triangulate = True; m.use_symmetry = sym; ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); r = read(ev.to_mesh()); ev.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return clean(*r)
def flow(V, F, n, warp=None, unwarp=None, sym=True):
    """重排成 n 个四边形。warp 先把细的地方撑粗，排完再缩回去，脚踝这种细处才分得到足够的边；最后贴回原来的面上。"""
    import bpy
    from scipy.spatial import cKDTree
    D, N = np.asarray(V, float), tnormals(V, F); v, f = coarse(V, F, n*14); v = warp(v.astype(float)) if warp else v; me = to_mesh(v, f); me.use_mirror_x = sym; ob = bpy.data.objects.new('q', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    r = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=sym, use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=True, mode='FACES', target_faces=n, seed=3); assert 'FINISHED' in r, r
    v, f = read(ob.data); bpy.data.objects.remove(ob); v = unwarp(v.astype(float)) if unwarp else v.astype(float)
    d, i = cKDTree(D).query(v, k=4); w = 1/(d+1e-3)**2; w /= w.sum(1, keepdims=True); c = np.einsum('ij,ijk->ik', w, D[i]); m = unit(np.einsum('ij,ijk->ik', w, N[i])); v = v-m*((v-c)*m).sum(1, keepdims=True); return clean(v.astype(np.float32), f)
def leg_warp(rows, X, Y, k, gz):
    """顺着小腿的轴把截面撑粗 k 倍（按行插值）。"""
    z = lambda q: np.interp(-q[:, 2], np.array(rows, float)-gz, np.arange(len(rows)))
    def ax(q): t = z(q); g = lambda a: np.interp(t, np.arange(len(rows)), a); s = np.sign(q[:, 0]); return np.stack([g(X)*s, g(Y)], 1), g(k)[:, None]
    def go(q): c, s = ax(q); q = q.copy(); q[:, :2] = c+(q[:, :2]-c)*s; return q
    def back(q): c, s = ax(q); q = q.copy(); q[:, :2] = c+(q[:, :2]-c)/s; return q
    return go, back
def rim(V, F, th, dp):
    """开口的边往里折一道，看着有厚度。"""
    N = tnormals(V, F); E = {}
    for t in F.tolist():
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E[(a, b)] = 1
    R = [(a, b) for a, b in E if (b, a) not in E]; ix = sorted({a for e in R for a in e}); m = {a: i for i, a in enumerate(ix)}; o = len(V); k = len(ix); A = V[ix]-N[ix]*th; B = A-np.array([0, 0, dp], np.float32); f = []
    for a, b in R: i, j = m[a], m[b]; f += [[b, a, o+i], [b, o+i, o+j], [o+j, o+i, o+k+i], [o+j, o+k+i, o+k+j]]
    return np.vstack([V, A, B]).astype(np.float32), np.vstack([F, np.array(f, np.int32)]).astype(np.int32)
PLAN = dict(w={'身': ('flow', 6400), '发': ('collapse', 3600), '手左': ('collapse', 2300), '鞋左': ('collapse', 1700)}, m={'头': ('collapse', 5000), '半面具': ('collapse', 3000), '手套左': ('collapse', 2400), '裤': ('flow', 3900), '靴左': ('collapse', 3200)})
WARP = dict(身=dict(rows=[560, 640, 700, 790, 835, 852, 864, 960], X=[36, 33, 30, 24, 22, 21.3, 20.8, 19], Y=[2, -12, -6, 0, -2, -3, -4, -12], k=[1, 1.05, 1.0, 1.35, 1.6, 1.3, 1., 1.], gz=950), 裤=dict(rows=[560, 640, 760, 870], X=[60, 70, 76, 83], Y=[0, 1, 5, 8], k=[1, 1.05, 1.15, 1.3], gz=947))
def low(parts, who):
    out = []; done = {}
    for p in parts:
        n = p['name']; V, Q = p['V'], p['Q']; mate = n.replace('右', '左') if '右' in n else None; q = dict(name=n, kind=p['kind'], grp=p['grp'], mir=None, src=None)
        if n.startswith(('裙', '摆', '布条')): mate = n.replace('左', '右') if '左' in n else None      # 这几样是先做右边
        if mate in done and n != mate:
            o = done[mate]; s = np.array([-1., 1, 1], np.float32); q.update(V=o['V']*s, F=o['F'][:, [0, 2, 1]].copy(), N=o['N']*s, ins=o['ins'], own=o['own'], mir=mate)
        else:
            k, m = PLAN[who].get(n, (None, 0)); F = tri(Q); ins = p.get('ins'); own = p.get('own')
            if k:
                q['src'] = (V.astype(np.float32), normals(V, Q).astype(np.float32), ins); v, f = collapse(V, F, m, sym=n in ('发',) and False) if k == 'collapse' else flow(V, F, m, *(leg_warp(**WARP[n]) if n in WARP else (None, None)))
                if n == '身': import white_arm as wa; h = (wa.topline(v) < -4.5) & (v[:, 2] < 950-846); v, f = clean(v, f[~h[f].all(1)])      # 鞋里头看不见的脚不要
                if n == '鞋左': v, f = rim(v, f, 1.1, 3.)
                if ins is not None: from scipy.spatial import cKDTree; ins = ins[cKDTree(V).query(v)[1]]
                q.update(V=v, F=f, N=tnormals(v, f), ins=ins, own=None)
            else: q.update(V=V.astype(np.float32), F=F, N=normals(V, Q).astype(np.float32), ins=ins, own=own)
            done[n] = q
        out.append(q)
    return out
