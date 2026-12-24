"""手套壳、靴壳、壳底下的黑影身子、战裤：隐式曲面 → 压细节 → 减面 → 布尔掏空、切片。
存成和 pieces.py 一样的 pkl（kind='solid'），另带细网格的点和法线，给贴图用。
  python solid.py [名字…]"""
import os, sys, time, pickle
import numpy as np, manifold3d as m3
import blob, form, noise, raster, wraps, ref, burn
from blob import Blob, man, mesh, prism, foot_world, foot_local, normals
from pieces import OUT, lift as _lift, sm
REG = {}
def piece(name, group, **kw):
    def d(f): REG[name] = dict(f=f, group=group, **kw); return f
    return d
def clean(V, F):
    a = np.linalg.norm(np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]), axis=1); F = F[a > 1e-9]; k, i = np.unique(F, return_inverse=True); return V[k], i.reshape(-1, 3)
def collapse(v, f, n):
    """Blender 的减面，能准准压到 n 面，闭合的还是闭合。"""
    import bpy
    me = bpy.data.meshes.new('d'); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index', np.asarray(f, np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, len(f)*3, 3, dtype=np.int32)); me.update(calc_edges=True)
    ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = n/len(f); m.use_collapse_triangulate = True; ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); e = ev.to_mesh(); a = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', a); b = np.empty(len(e.loops), np.int32); e.loops.foreach_get('vertex_index', b); ev.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return a.reshape(-1, 3).astype(float), b.reshape(-1, 3).astype(np.int64)
def light(V, F, n):
    """减到 n 面的闭合网格 → Manifold。"""
    import fast_simplification as fs
    if len(F) > 14*n: v, f = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=int(10*n), agg=3)
    else: v, f = V, F
    for k in range(3):
        try: return man(*collapse(v, f, n+k*40))
        except Exception as e: err = e
    try: return man(*fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=n, agg=2))
    except Exception: raise err
def closest(Q, V, N, k=4):
    from scipy.spatial import cKDTree
    d, i = cKDTree(V).query(Q, k=k, workers=4); w = 1/(d+.05)**2; n = (N[i]*w[..., None]).sum(1); return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def pack(M, outer, inner, dense, ndense=None, idense=None):
    """布尔结果按来路分成 外面 0 / 内侧 1 / 断口 2，各自拆开顶点、给法线。"""
    m = M.to_mesh(); V = np.asarray(m.vert_properties)[:, :3].astype(np.float64); F = np.asarray(m.tri_verts).astype(np.int64); ri = np.asarray(m.run_index)//3; ro = np.asarray(m.run_original_id); part = np.full(len(F), 2, np.int8)
    for a, b, o in zip(ri[:-1], ri[1:], ro): part[a:b] = 0 if o in outer else 1 if o in inner else 2
    a = np.linalg.norm(np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]), axis=1); F, part = F[a > 1e-6], part[a > 1e-6]; VV, NN, FF, vp, o = [], [], [], [], 0
    for p in (0, 1, 2):
        f = F[part == p]
        if not len(f): continue
        k, i = np.unique(f, return_inverse=True); v = V[k]; i = i.reshape(-1, 3); n = normals(v, i)
        if p == 0: q = closest(v, dense, ndense); n = np.where(((q*n).sum(1) > .3)[:, None], q, n)
        VV.append(v); NN.append(n); FF.append(i+o); vp.append(np.full(len(k), p, np.int8)); o += len(k)
    return dict(V=np.vstack(VV).astype(np.float32), N=np.vstack(NN).astype(np.float32), F=np.vstack(FF).astype(np.int32), part=np.sort(part), vpart=np.concatenate(vp))
def ids(M): M = M.as_original(); return M, {M.original_id()}
def displace(V, F, h, it=1): return V+normals(V, F)*h[:, None]

# ---------- 靴 ----------
class Boot:
    """一只靴的公用件：外形（脚背压出缠带）、内腔、三道分界。"""
    def __init__(s, right):
        import cv2
        s.right = right; V, F = blob.iso(blob.boot_upper(right)); f, w, z = foot_local(V, right); s.sd = 200+right; r = np.random.default_rng(s.sd); s.tpu = 6.; u = (np.arange(1000)+.5)/s.tpu-83; v = (np.arange(330)+.5)/s.tpu+26; s.u0, s.v0 = -83., 26.; uu, vv = np.meshgrid(u.astype(np.float32), v.astype(np.float32)); s.H, s.I, s.E, s.G = wraps.strands(uu, vv, s.tpu, 92, slope=.0, dslope=.06, wid=(.5, 1.35), lift=1.1, wob=1.6, seed=s.sd, cross=.16, creases=2, ht=(.7, 1.2)); s.H = s.H*.8; s.H = s.H-np.percentile(s.H, 45); s.lo = cv2.GaussianBlur(s.H.astype(np.float32), (0, 0), 1.3*s.tpu)
        U, W = s.band(V); th = s.vamp(w); k = sm(W, th-1.2, th+.2)*(1-sm(f-s.heelf(z), -1.2, .2)); h = raster.sample(s.lo, (U-s.u0)*s.tpu-.5, (W-s.v0)*s.tpu-.5); b = noise.fbm3(V.astype(np.float32), 13., 7+right, 3, .5, 1.); s.V = displace(V, F, h*1.25*k+(1-k)*(.55+.35*b)); s.F = F; s.N = normals(s.V, F); s.band_k = k
        s.outer, s.oid = ids(light(s.V, F, 3000)); vi, fi = blob.iso(blob.boot_upper(right, grow=-2.3, h=1.2, top=70., floor=4.5)); s.inner, s.iid = ids(light(vi, fi, 700)); s.shell = s.outer-s.inner
    def band(s, P): f, w, z = foot_local(P, s.right); return 26*np.arctan2(w, z-8), np.degrees(np.arctan2(f-8, 85-z))
    def vamp(s, w): return 32.6+1.6*np.cos(np.clip(w, -26, 26)/26*np.pi/2)          # 鞋头壳后沿在哪个角度
    def heelf(s, z): return np.interp(z, [-5, 13, 26, 33, 37, 41, 43], [82.5, 83.2, 88, 92.5, 98, 104, 112])
    def zones(s):
        """鞋头、后跟两块切割体（边是碎裂的），中间剩下的就是脚背缠壳。"""
        S = np.linspace(-34, 34, 30); zz = np.linspace(-6, 72, 60); g = .16; A, B, A2, B2 = [], [], [], []
        nz = lambda a, b, k: noise.fbm(np.asarray(a, np.float32), np.asarray(b, np.float32), 6., s.sd+k, 3, .6)
        for x in S:
            th = s.vamp(x)+.8*nz(zz, zz*0+x*1.3, 1); 
            for L, e in ((A, -g), (A2, g)): f = 8+(85-zz)*np.tan(np.radians(th+e*2)); L.append(np.vstack([[[-12, -6]], np.stack([f, zz], 1), [[-12, 72]]]))
            z2 = np.linspace(-6, 41.5, 46); h = s.heelf(z2)+.9*nz(z2, z2*0+x*1.1, 2)
            for L, e in ((B, g), (B2, -g)): L.append(np.vstack([np.stack([h+e*1.6, z2-e*1.2], 1), [[118, 41.5-e*1.2+.7*nz([x], [3.], 3)[0]], [118, -6]]]))
        def solid(L): P = np.stack(L); return man(*prism(foot_world(P[..., 0], S[:, None]+0*P[..., 0], P[..., 1], s.right)))
        return solid(A), solid(B), solid(A2), solid(B2)
_boot = {}
def boot(right):
    if right not in _boot: b = Boot(right); b.z = b.zones(); _boot[right] = b
    return _boot[right]
def boot_part(right, which):
    b = boot(right); va, he, va2, he2 = b.z; M = b.shell^va if which == 0 else b.shell^he if which == 2 else b.shell-va2-he2
    if which == 2:      # 后跟竖着裂开两道，一直裂到底，只有上沿还连着；露出里头的黑
        for k, (s0, s1, zt) in enumerate(((-11.4, -4.2, 36.5), (4.4, 11.8, 35.))):
            z = np.linspace(2., zt, 36); e = lambda c, q: c+1.3*noise.fbm(z.astype(np.float32), z*0+c, 9., 5+q+7*k, 2, .5)+.45*noise.fbm(z.astype(np.float32), z*0+c, 3., 9+q+7*k, 2); nar = 2.9*np.clip((z-(zt-7))/7, 0, 1)**1.6; a_, b_ = e(s0, 0)+nar, e(s1, 1)-nar; m_, g_ = (a_+b_)/2, np.maximum(b_-a_, .9)/2; P = np.stack([np.vstack([np.stack([m_-g_, z], 1), np.stack([m_+g_, z], 1)[::-1]])]*2); M = M-man(*prism(foot_world(np.array([90., 120.])[:, None]+0*P[..., 0], P[..., 0], P[..., 1], right)))
    parts = M.decompose(); parts = [p for p in parts if p.volume() > 25] or parts; M = m3.Manifold.compose(parts) if len(parts) > 1 else parts[0]; d = pack(M, b.oid, b.iid, b.V, b.N); return dict(mesh=d, dense=(b.V, b.N), sub='boot', right=right, fn=dict(band=dict(H=b.H.astype(np.float16), I=b.I.astype(np.int16), E=b.E.astype(np.float16), G=b.G.astype(np.float16), lo=b.lo.astype(np.float16), u0=b.u0, v0=b.v0, tpu=b.tpu) if which == 1 else None))
for R, n in ((True, '右'), (False, '左')):
    piece(n+'靴头壳', '腿')(lambda R=R: boot_part(R, 0)); piece(n+'脚背缠壳', '腿')(lambda R=R: boot_part(R, 1)); piece(n+'靴跟壳', '腿')(lambda R=R: boot_part(R, 2))
def sole(right):
    M = blob.sole_mesh(right, 31+right); f, o = ids(M); d = pack(f, o, set(), *(lambda v, t: (v, normals(v, t)))(*mesh(M))); 
    # 硬边：按面的朝向把底、侧、顶分开
    V, F = mesh(M); n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); g = np.where(np.abs(n[:, 2]) > .94, np.sign(n[:, 2]), 0).astype(int); VV, NN, FF, o = [], [], [], 0
    for k in (-1, 0, 1): t = F[g == k]; q, i = np.unique(t, return_inverse=True); i = i.reshape(-1, 3); VV.append(V[q]); NN.append(normals(V[q], i)); FF.append(i+o); o += len(q)
    d = dict(V=np.vstack(VV).astype(np.float32), N=np.vstack(NN).astype(np.float32), F=np.vstack(FF).astype(np.int32), part=np.zeros(len(F), np.int8), vpart=np.zeros(o, np.int8)); return dict(mesh=d, dense=None, sub='sole', right=right, fn={})
piece('右靴底', '腿')(lambda: sole(True)); piece('左靴底', '腿')(lambda: sole(False))

# ---------- 手套壳 ----------
def glove(right):
    B, J = blob.hand(); V, F = blob.iso(B.field(.5)); V = displace(V, F, .22*noise.fbm3(V.astype(np.float32), 6., 9, 3, .5, 1.)); N = normals(V, F); I, _ = blob.hand(grow=-1.25); vi, fi = blob.iso(I.field(.7))
    if right: V = blob.mirror_hand(V); N = N*[-1, 1, 1]; F = F[:, ::-1]; vi = blob.mirror_hand(vi); fi = fi[:, ::-1]; J = [blob.mirror_hand(j) for j in J]
    o, oid = ids(light(V, F, 2600)); i, iid = ids(light(vi, fi, 800)); cx = J[0][0][0]; a = np.linspace(0, 2*np.pi, 40, endpoint=False); r = 24+0*a; zc = 738-338.5+.9*noise.fbm((10*np.cos(a)).astype(np.float32), (10*np.sin(a)).astype(np.float32), 5., 41+right, 3); C = np.array([(-148. if right else 151.), -9.]); G = np.stack([np.stack([C[0]+np.cos(a)*r, C[1]+np.sin(a)*r, z], 1) for z in (zc, zc+40)]); cut = man(*prism(G)); M = o-i-cut; ps = sorted(M.decompose(), key=lambda p: -p.volume()); M = ps[0]; d = pack(M, oid, iid, V, N); return dict(mesh=d, dense=(V, N), sub='hand', right=right, fn=dict(joints=J))
piece('右手套壳', '右臂')(lambda: glove(True)); piece('左手套壳', '左臂')(lambda: glove(False))

# ---------- 黑影身子 ----------
def Q(X, Y, y): return (X, Y, 738.-y)
# y: 右半宽 左半宽 前 后 方度。照长衣的横截面往里收一圈，裤腰以下收进裤子里
TRUNK = [(112, 26, 27, -13, 20, 2.), (122, 44, 46, -19, 27, 2.), (134, 57, 60, -28, 32, 2.05), (148, 60, 64, -36.5, 34, 2.1), (166, 59.5, 63.5, -43.5, 34, 2.15), (184, 57.5, 62, -46.5, 32.5, 2.2), (200, 54.5, 58.5, -45.5, 29.5, 2.2), (216, 50.5, 54, -42.5, 26, 2.15), (232, 45, 48, -39.5, 22, 2.1), (246, 41.5, 44, -38.5, 19.5, 2.1), (262, 43, 45.5, -39, 19.5, 2.1), (280, 47.5, 50, -39, 21.5, 2.1), (300, 50.5, 52.5, -37, 23, 2.1), (320, 50, 52, -35.5, 24, 2.1), (338, 43, 45, -31, 22, 2.05), (350, 30, 32, -24, 14, 2.), (357, 12, 13, -10, 4, 2.)]
def trunk(fld, k=9.):
    """躯干：一圈圈横截面连成的隐式体（带胸肌、肩胛、脊沟），光滑连到已有的隐式体上。"""
    O, lo, h = fld; X, Y, Z = (lo[i]+h*np.arange(O.shape[i]) for i in range(3)); y = 738-Z; K = form.key(TRUNK, y); R, L, f, b, n = K.T; X = X[:, None, None]; g = form.gauss; c, d = (f+b)/2, (b-f)/2
    fr = 2.8*g(np.abs(X)-27, 15)*g(y-176, 16)-2.2*g(X, 7)*g(y-184, 24)-1.3*g(X, 5)*g(y-250, 34); bk = 2.6*g(np.abs(X)-28, 13)*g(y-160, 18)-3.*g(X, 6.5)*g(y-205, 55); q = Y[None, :, None]; q = np.where(q < c, q+fr, q-bk)
    w = np.where(X < 0, R, L); r = (np.abs(X/w)**n+np.abs((q-c)/d)**n)**(1/n); T = np.maximum((r-1)*np.minimum(w, d)*1.15, np.maximum(TRUNK[0][0]-y, y-TRUNK[-1][0])); m = np.maximum(k-np.abs(O-T), 0)/k; return (np.minimum(O, T)-m**3*k/6).astype(np.float32), lo, h
def limb(fld, T, k=9.):
    """胳膊、腿：T = (y, 中心X, 中心Y, 半径)，一圈圈圆连成一根，粗细顺着走，没有一节一节的箍。"""
    O, lo, h = fld; X, Y, Z = (lo[i]+h*np.arange(O.shape[i]) for i in range(3)); y = 738-Z; a, b = T[0][0], T[-1][0]; x, c, r = form.key(T, y).T; e = np.maximum(np.maximum(a-y, y-b), 0); sl = np.hypot(np.gradient(x, y), np.gradient(c, y)); D = (np.sqrt((X[:, None, None]-x)**2+(Y[None, :, None]-c)**2+e*e)-r)/np.sqrt(1+sl*sl); m = np.maximum(k-np.abs(O-D), 0)/k; return (np.minimum(O, D)-m**3*k/6).astype(np.float32), lo, h
@piece('黑影身子', '身子')
def _():
    B = Blob(); s = B.seg
    s(Q(1, -8.5, 55), 20., Q(1, -8.5, 58), 20., 8, (1, .72, .68)); s(Q(1, -14, 73), 16.5, Q(1, -16.5, 88), 11., 20, (1, .86, 1)); s(Q(1, -3, 82), 13.6, Q(0, 3, 124), 16.5, 8)
    for e in (-1, 1): s(Q(e*8, 4, 127), 11.5, Q(e*54, 9, 141), 11.5, 12); s(Q(e*60, 9, 147), 14.5, Q(e*75, 16, 153), 16.5, 12); s(Q(e*42, 7, 176), 15.5, Q(e*30, 2, 226), 11., 14); s(Q(e*34, 9, 165), 12, Q(e*74, 14, 157), 12, 10)
    f = trunk(B.field(1.5, box=((-168, -66, 14), (176, 62, 730))))
    for T in (form.ARM_L, form.ARM_R):
        A = [(y, *form.key(T, y)[[0, 2]], r) for y, r in ((152, 17.2), (166, 18.), (188, 16.3), (210, 14.2), (228, 12.6), (240, 12.4), (252, 13.8), (264, 14.9), (280, 14.2), (298, 12.2), (314, 9.9), (328, 8.7), (344, 8.4))]; f = limb(f, A, 12); f = limb(f, [(y, x, c-4.5, r*.76) for y, x, c, r in A[1:4]], 8)
    LG = [(326, -25, -10, 27), (350, -31, -16, 26), (385, -35, -19.5, 24), (430, -39, -21.5, 21), (470, -42, -23.5, 18.4), (494, -44, -23.8, 17.6), (515, -45.5, -21.5, 16.2), (540, -47.5, -16.5, 15.4), (565, -53, -10., 14.6), (595, -59.8, -4.5, 14.4), (625, -65.3, -.8, 13.6), (655, -70, 3.5, 12.4), (682, -74, 7, 11.6), (702, -75, 8, 12)]
    for e in (-1, 1): f = limb(f, LG if e < 0 else [(y, -x+(2 if y < 600 else 3), c, r) for y, x, c, r in LG], 10)
    M = man(*blob.iso(f))
    for R in (False, True):
        b, J = blob.hand(grow=-1.45); v, f = blob.iso(b.field(.75))
        if R: v, f = blob.mirror_hand(v), f[:, ::-1]
        M += man(*collapse(v, f, 9000)); v, f = blob.iso(blob.boot_upper(R, grow=-2.7, h=1.2, top=50., ank=(12.2, 13.4))); M += man(*collapse(v, f, 9000))
    a = sorted(M.decompose(), key=lambda m: -m.volume()); M = a[0]
    if len(a) > 1 and a[1].volume() > 50: raise ValueError(f'身子断成 {len(a)} 截')
    V, F = mesh(M); w = np.where((np.abs(V[:, 0]) > 120) & (V[:, 2] > 330), .3, 1.); V = blob.smooth(V, F, 14, w=w); N = normals(V, F); o, oid = ids(light(V, F, 10000)); return dict(mesh=pack(o, oid, set(), V, N), dense=(V, N), sub='body', fn={})

# ---------- 战裤 ----------
def creases(V, N):
    """布褶：每条腿摊开成（绕腿一圈 × 高低），一条条画上去：裆下放射、膝弯、裤脚堆起来的横褶、大腿上斜着抻开的长褶。"""
    h = np.zeros(len(V)); y = 738-V[:, 2]
    for e in (-1, 1):
        T = np.array([(335, 26, -14), (372, 32, -17.5), (407, 36.5, -19.5), (438, 40.5, -21.5), (470, 43.5, -23.5), (500, 46, -24.4), (520, 47, -22.5), (548, 49, -17), (562, 52.5, -12.5)]); cx, cy = np.interp(y, T[:, 0], T[:, 1])*e, np.interp(y, T[:, 0], T[:, 2]); a = np.degrees(np.arctan2((V[:, 0]-cx)*e, -(V[:, 1]-cy)))      # 0 正前，90 外侧，-90 裆里
        r = np.random.default_rng(71+e); L = []; R = .42      # 一度约 .42 单位
        def arc(a0, a1, y0, y1, sag, w, am, k=9): t = np.linspace(0, 1, k); q = np.stack([(a0+(a1-a0)*t)*R, y0+(y1-y0)*t+sag*4*t*(1-t)+r.normal(0, .5, k)], 1); L.append((noise.resample(q, 1.), w, am))
        for i in range(17): c = r.uniform(-180, 180); s_ = r.uniform(45, 120); y0 = 506+i*2.7+r.normal(0, .8); arc(c-s_/2, c+s_/2, y0, y0+r.normal(0, 3), r.normal(0, 2.4), r.uniform(.8, 1.5), r.uniform(.8, 1.7))
        for i in range(7): y0 = 436+i*7.5; arc(110+r.normal(0, 12), 235+r.normal(0, 14), y0+r.normal(0, 2), y0+r.normal(0, 4), 4., r.uniform(1., 1.7), r.uniform(.9, 1.6))      # 膝弯
        for i in range(6): y0 = 446+i*8.; arc(-70+r.normal(0, 14), 40+r.normal(0, 18), y0-5, y0+r.normal(3, 3), 5., r.uniform(.9, 1.5), r.uniform(.5, 1.1))
        for i in range(8): arc(-96+r.normal(0, 6), r.uniform(-30, 70), 366+i*3.2, 338+i*13+r.normal(0, 4), r.normal(0, 3), r.uniform(1., 1.8), r.uniform(.8, 1.6))      # 裆下放射
        for i in range(7): c = r.uniform(-60, 200); y0 = r.uniform(372, 412); arc(c, c+r.uniform(25, 60), y0, y0+r.uniform(45, 80), r.normal(0, 5), r.uniform(1.2, 2.2), r.uniform(.5, 1.))
        tp, u0, v0 = 5., -190*R, 325.; H = np.zeros((int(245*tp), int(570*R*tp)), np.float32); yy, xx = np.mgrid[:H.shape[0], :H.shape[1]]
        for q, w, am in L:
            for d_ in (-360*R, 0, 360*R):
                q_ = q+[d_, 0]; lo_ = ((q_.min(0)-[u0, v0]-9)*tp).astype(int); hi_ = ((q_.max(0)-[u0, v0]+9)*tp).astype(int)+1; x0, y0 = np.maximum(lo_, 0); x1, y1 = np.minimum(hi_, [H.shape[1], H.shape[0]])
                if x1-x0 < 4 or y1-y0 < 4: continue
                D, _, T_ = noise.lines([(q_, .001)], (y1-y0, x1-x0), tp, (u0+x0/tp, v0+y0/tp), 9.); m = len(q)-1; c = (slice(y0, y1), slice(x0, x1)); X, Y = (xx[c]+.5)/tp+u0, (yy[c]+.5)/tp+v0; i = np.clip(T_.astype(int), 0, m-1); t = q_[i+1]-q_[i]; s_ = np.sign(t[..., 0]*(Y-q_[i][..., 1])-t[..., 1]*(X-q_[i][..., 0])); D = np.abs(D); tap = np.clip(np.minimum(T_, m-T_)/(.35*m), 0, 1); tap = tap*tap*(3-2*tap)
                p = np.where(s_ > 0, np.exp(-(D/(.55*w))**1.5)-.42*np.exp(-((D-1.5*w)/(.6*w))**2), np.exp(-(D/(1.9*w))**1.2)); p = am*tap*p; h_ = H[c]; H[c] = np.where(np.abs(p) > np.abs(h_), p, h_)          # 一边陡一边缓，陡的那边底下带一道沟
        m = V[:, 0]*e > 0; X = ((a[m]*R)-u0)*tp-.5; Y = (y[m]-v0)*tp-.5; h[m] = raster.sample(H, X, Y)
    return h
@piece('战裤', '身子')
def _():
    B = Blob(); s = B.seg; s(Q(-21, -9, 322), 33.5, Q(23, -9, 322), 33.5, 14); s(Q(-24, 2, 345), 25, Q(26, 2, 345), 25, 12)
    LG = {-1: [(335, -25, -14, 31), (372, -31, -17.5, 30.5), (407, -34.5, -19.5, 29), (438, -38.5, -21.5, 26), (470, -41.5, -23.5, 24.2), (500, -44.5, -24.4, 22.6), (520, -45, -22.5, 21.8), (537, -45.8, -20.2, 21.2), (548, -47.5, -17, 18.4), (562, -51, -12.5, 16.8)], 1: [(335, 27, -14, 31), (372, 33, -17.5, 30.5), (407, 38.5, -19.5, 29), (438, 42.5, -21.5, 26), (470, 45.5, -23.5, 24.2), (500, 47.5, -24.4, 22.6), (520, 49, -22.5, 21.8), (537, 50, -20.2, 21.2), (548, 51, -17, 18.4), (562, 54, -12.5, 16.8)]}
    for e in (-1, 1):
        for (y0, x0, Y0, r0), (y1, x1, Y1, r1) in zip(LG[e][:-1], LG[e][1:]): s(Q(x0, Y0, y0), r0, Q(x1, Y1, y1), r1, 6)
    V, F = blob.iso(B.field(.9)); N = normals(V, F); x, y, _ = ref.project(V, 'front'); h = np.zeros(len(V)); fc = sm(-N[:, 1], .25, .65); cov = np.zeros(len(V))
    for q in ([(318,330),(324,338),(324.5,372),(318,397),(312,430),(306,470),(301,510),(297,545),(263,545),(276,490),(291,430),(305,375)], [(326,338),(341,352),(353,400),(367,450),(385,505),(392,543),(353,547),(349,505),(343,460),(336,420),(329,392),(325.5,372)]):
        H, m, o, K = ref.relief(q, low=9., high=.9); from scipy import ndimage as ndi; e = np.clip(ndi.distance_transform_edt(m)/K/3., 0, 1).astype(np.float32); X, Y = (x-o[0]+.5)*K-.5, (y-o[1]+.5)*K-.5; ins = (X > 0) & (X < H.shape[1]-1) & (Y > 0) & (Y < H.shape[0]-1); h += 1.5*raster.sample(H*e, X, Y)*fc*ins; cov += raster.sample(e, X, Y)*fc*ins
    h = h*.8+.5*creases(V, N)*(1-.55*np.clip(cov, 0, 1))+.35*noise.fbm3(V.astype(np.float32), 20., 91, 2, .5, 1.6); V = displace(V, F, h); N = normals(V, F); o, oid = ids(light(V, F, 5200)); return dict(mesh=pack(o, oid, set(), V, N), dense=(V, N), sub='cloth', fn={})

if burn.ON:
    for n, g in (('左臂内火', '左臂'), ('右肘内火', '右臂')): piece(n, g)(lambda n=n: burn.core(n))

def make(n):
    t = time.time(); r = REG[n]; d = r['f'](); d.update(name=n, group=r['group'], kind='solid'); 
    if d['dense'] is not None: d['dense'] = tuple(a.astype(np.float32) for a in d['dense'])
    pickle.dump(d, open(OUT+n+'.pkl', 'wb'), 4); m = d['mesh']; print(f"{n}  面{len(m['F'])}（外{(m['part']==0).sum()} 内{(m['part']==1).sum()} 断口{(m['part']==2).sum()}） {time.time()-t:.1f}s", flush=True)
def safe(ns):
    for n in ns:
        try: make(n)
        except Exception as e: import traceback; print('!!', n, traceback.format_exc()[-600:], flush=True)
if __name__ == '__main__':
    a = sys.argv[1:] or list(REG); J = [[n for n in REG if n in a and '靴' in n+('靴' if '脚背' in n else '') and n[0] == s] for s in '右左']+[[n] for n in REG if n in a and not ('靴' in n or '脚背' in n)]; J = [j for j in J if j]
    if len(J) == 1: safe(J[0])
    else:
        from multiprocessing import get_context
        with get_context('spawn').Pool(4) as P: P.map(safe, J, chunksize=1)
