"""场地想法图（只为给人看个大概，不是成品场景）：白石长廊，后墙一排一样的高窗，正中缺了一扇，窟窿就是他盾的形状，光从那里直直打进来。
  python hall.py 骨架.npz 主角.glb 输出.png [k=1920] [采样=64] [框=18.7]      一屏的样子（游戏里一屏 18.7 x 10.5 米）
  python hall.py 骨架.npz 主角.glb 输出.png 长=3 …                            三屏连着看，平行投影
窗子直接用盾上那一扇的格子和玻璃，所以墙上每扇窗和他手里那扇一样大。尺寸都是米；x 往右，-y 朝镜头，z 往上；人站在 y=PLAY 那一线。"""
import sys, os, math, time, numpy as np
import export, shield, shot
from kit import cutmesh, unit
M = export.M; BAY, PLAY, TOP, SILL = 5.4, -6.0, 15.0, 1.55; LX = (-1.36, 0., 1.36)      # 一间多宽；人离墙多远；墙多高；窗台多高；一间里三扇窗的位置
SUN = np.array([-.26, .86, .44])      # 光从墙外高处来
def obj(bpy, col, n, V, F, mat, ang=30):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update(); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(ang)); me.materials.append(mat); o = bpy.data.objects.new(n, me); col.objects.link(o); return o
def copy(bpy, col, o, x, y=0., z=0., sx=1.): q = bpy.data.objects.new(o.name, o.data); q.location = (x, y, z); q.scale = (sx, 1, 1); col.objects.link(q); return q
def lathe(prof, n=20, c=(0, 0)):
    a = np.linspace(0, 2*np.pi, n, endpoint=False); P = np.array(prof, float); V = np.concatenate([np.stack([c[0]+r*np.cos(a), c[1]+r*np.sin(a), np.full(n, z)], 1) for r, z in P]); F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(P)-1) for j in range(n)]; return V, F
def pipe(P, r, n=8, up=(0, 1, 0)):
    """沿一条线扫一根圆棍。"""
    P = np.asarray(P, float); t = unit(np.gradient(P, axis=0)); s = unit(np.cross(t, up)); u = np.cross(s, t); a = np.linspace(0, 2*np.pi, n, endpoint=False); V = (P[:, None]+r*(np.cos(a)[None, :, None]*s[:, None]+np.sin(a)[None, :, None]*u[:, None])).reshape(-1, 3); m = len(P); return V, [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m-1) for j in range(n)]
def ring(P, r, n=8):
    """头尾相接的一圈圆棍（P 在竖直面里，首尾不重复）。"""
    P = np.asarray(P, float); t = unit(np.roll(P, -1, 0)-np.roll(P, 1, 0)); s = unit(np.cross(t, (0, 1, 0))); u = np.cross(s, t); a = np.linspace(0, 2*np.pi, n, endpoint=False); V = (P[:, None]+r*(np.cos(a)[None, :, None]*s[:, None]+np.sin(a)[None, :, None]*u[:, None])).reshape(-1, 3); m = len(P); return V, [(i*n+j, i*n+(j+1) % n, (i+1) % m*n+(j+1) % n, (i+1) % m*n+j) for i in range(m) for j in range(n)]
def merge(*ps):
    V, F, k = [], [], 0
    for v, f in ps: V.append(np.asarray(v)); F += [tuple(int(i)+k for i in g) for g in f]; k += len(v)
    return np.vstack(V), F
def ogive(w, z0, rise, n=14):
    """尖拱：半宽 w，从 z0 起，高 rise。返回左脚到右脚的 (x, z)。"""
    rho = (w*w+rise*rise)/(2*w); a = np.linspace(0, math.acos((rho-w)/rho), n); L = np.stack([-w+rho-rho*np.cos(a), z0+rho*np.sin(a)], 1); return np.vstack([L, (L*[-1, 1])[-2::-1]])
def lancet(grow):
    import shapely.geometry as sg
    I = shield.inner_path(4); P = np.vstack([I, (I*[-1, 1])[1:-1][::-1]]); q = np.array(sg.Polygon(P).buffer(grow, join_style=2, mitre_limit=2.5).exterior.coords)[:-1]; return np.stack([q[:, 0]*M, (1002+grow*1.3-q[:, 1])*M+SILL], 1)
def stone(bpy, name, a, b, rough=.62, bump=.25, sc=1.6, blocks=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; L = T.links.new; bs = T.nodes['Principled BSDF']; g = T.nodes.new('ShaderNodeNewGeometry'); n = T.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = .68; L(g.outputs['Position'], n.inputs['Vector']); r = T.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .30; r.color_ramp.elements[1].position = .72; r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1); L(n.outputs[0], r.inputs[0]); c = r.outputs[0]
    n2 = T.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 9; n2.inputs['Detail'].default_value = 5; L(g.outputs['Position'], n2.inputs['Vector']); bp = T.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .03; L(n2.outputs[0], bp.inputs['Height'])
    if blocks:      # 大块方石砌的墙：看 (x, z) 两个方向
        sp = T.nodes.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sp.inputs[0]); cb = T.nodes.new('ShaderNodeCombineXYZ'); L(sp.outputs[0], cb.inputs[0]); L(sp.outputs[2], cb.inputs[1]); k = T.nodes.new('ShaderNodeTexBrick'); k.inputs['Scale'].default_value = 1.; k.inputs['Brick Width'].default_value = 1.15; k.inputs['Row Height'].default_value = .56; k.inputs['Mortar Size'].default_value = .012; k.inputs['Mortar Smooth'].default_value = .4; k.inputs['Color1'].default_value = (.86, .86, .88, 1); k.inputs['Color2'].default_value = (1.06, 1.05, 1.04, 1); k.inputs['Mortar'].default_value = (.55, .56, .6, 1); L(cb.outputs[0], k.inputs['Vector']); mx = T.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.; L(c, mx.inputs[6]); L(k.outputs[0], mx.inputs[7]); c = mx.outputs[2]; b2 = T.nodes.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = .5; b2.inputs['Distance'].default_value = .03; b2.invert = True; L(k.outputs[1], b2.inputs['Height']); L(bp.outputs[0], b2.inputs['Normal']); bp = b2
    L(c, bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough; bs.inputs['Specular IOR Level'].default_value = .3; L(bp.outputs[0], bs.inputs['Normal']); return m
def tiles(bpy):
    """地：磨亮的深色石板，砖缝和每块的亮度略有不同。"""
    m = bpy.data.materials.new('地'); m.use_nodes = True; T = m.node_tree; L = T.links.new; bs = T.nodes['Principled BSDF']; g = T.nodes.new('ShaderNodeNewGeometry'); mp = T.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(45)); L(g.outputs['Position'], mp.inputs[0]); b = T.nodes.new('ShaderNodeTexBrick'); b.offset = 0; b.inputs['Scale'].default_value = 1.; b.inputs['Mortar Size'].default_value = .012; b.inputs['Brick Width'].default_value = 1.35; b.inputs['Row Height'].default_value = 1.35; b.inputs['Color1'].default_value = (.115, .125, .145, 1); b.inputs['Color2'].default_value = (.155, .165, .185, 1); b.inputs['Mortar'].default_value = (.03, .032, .036, 1); L(mp.outputs[0], b.inputs['Vector']); L(b.outputs[0], bs.inputs['Base Color']); n = T.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .9; n.inputs['Detail'].default_value = 7; L(g.outputs['Position'], n.inputs['Vector']); r = T.nodes.new('ShaderNodeMapRange'); L(n.outputs[0], r.inputs[0]); r.inputs[1].default_value = .35; r.inputs[2].default_value = .7; r.inputs[3].default_value = .10; r.inputs[4].default_value = .36; L(r.outputs[0], bs.inputs['Roughness']); return m
def glow(bpy, name, col, e, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; L = T.links.new; em = T.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = e; o = next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL')
    if alpha is None: L(em.outputs[0], o.inputs[0])
    else: tr = T.nodes.new('ShaderNodeBsdfTransparent'); ad = T.nodes.new('ShaderNodeAddShader'); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1]); L(ad.outputs[0], o.inputs[0])
    return m
def pane(bpy):
    """墙上的窗玻璃：自己发一点淡蓝的光；太阳穿过去只剩一成多，带颜色。"""
    m = bpy.data.materials.new('窗玻璃'); m.use_nodes = True; T = m.node_tree; L = T.links.new; o = next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL'); i = T.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(export.PK+'彩窗_底色.png'); em = T.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.; mu = T.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.; mu.inputs[7].default_value = (.62, .74, .96, 1); L(i.outputs[0], mu.inputs[6]); L(mu.outputs[2], em.inputs[0]); tr = T.nodes.new('ShaderNodeBsdfTransparent'); h2 = T.nodes.new('ShaderNodeHueSaturation'); h2.inputs['Saturation'].default_value = 1.5; h2.inputs['Value'].default_value = .34; L(i.outputs[0], h2.inputs['Color']); L(h2.outputs[0], tr.inputs[0]); lp = T.nodes.new('ShaderNodeLightPath'); mx = T.nodes.new('ShaderNodeMixShader'); L(lp.outputs['Is Shadow Ray'], mx.inputs[0]); L(em.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
def wall(bpy, col, mats, n0, n1, gap=0):
    """一间一间往两边排；gap 那一间正中的窗没了。"""
    st, wl, lead, gl = mats; P = export.pieces(); g = lambda n: (P[n]['V'], P[n]['U'], P[n]['F']) if isinstance(P[n], dict) else (P[n][0], P[n][2], P[n][3]); loc = lambda V: np.stack([V[:, 0]-(shield.X0-405), V[:, 1]+shield.D0, V[:, 2]-(1135-1002)+13*1.3], 1)*M+[0, .10, SILL]
    from shapely.geometry import Polygon
    holes = [lancet(13)+[x, 0] for x in LX]; t = np.linspace(0, 2*np.pi, 33)[:-1]; circ = lambda x, z, r: np.stack([x+r*np.cos(t), z+r*np.sin(t)], 1); big = circ(0, 7.55, .78); sm_ = [circ(s*1.36, 6.75, .30) for s in (-1, 1)]; holes += [big, *sm_]; w = BAY/2; out = np.array([(-w, 0), (w, 0), (w, TOP), (-w, TOP)], float); q, F, _ = cutmesh(out, holes, step=(1e3, 1e3), pts=np.zeros((0, 2)))
    f3 = lambda p, y: np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1); fr = (f3(q, 0.), [tuple(f) for f in F]); a = q[F[0]]; c = (a[1]-a[0])[0]*(a[2]-a[0])[1]-(a[1]-a[0])[1]*(a[2]-a[0])[0]
    if c < 0: fr = (fr[0], [f[::-1] for f in fr[1]])
    side = []
    for h in holes: n = len(h); p = np.vstack([f3(h, 0.), f3(h, .75)]); s = Polygon(h).exterior.is_ccw; side.append((p, [((i, (i+1) % n, n+(i+1) % n, n+i) if s else (i, n+i, n+(i+1) % n, (i+1) % n)) for i in range(n)]))
    W0 = obj(bpy, col, '墙', *merge(fr, *side), wl, 25); W0.hide_render = True
    # 墙上的线脚：每扇窗一圈、圆窗一圈、整间一道大尖拱、窗台、下面一排盲拱
    ps = [ring(f3(lancet(g_)+[x, 0], y), r, 6) for x in LX for g_, y, r in ((17, -.03, .05), (26, -.01, .035), (4, .10, .042))]      # 最后一圈贴着玻璃边，把缝压住
    ps += [ring(f3(circ(0, 7.55, R_), y), r, 6) for R_, y, r in ((.86, -.02, .06), (.40, .12, .035), (.16, .12, .035), (.78, .12, .04))]+[ring(f3(circ(s*1.36, 6.75, R_), y), r, 6) for s in (-1, 1) for R_, y, r in ((.35, -.02, .045), (.30, .12, .035))]
    for k in range(8): b = k*np.pi/4; ps.append(pipe([(.14*np.cos(b), .12, 7.55+.14*np.sin(b)), (.60*np.cos(b), .12, 7.55+.60*np.sin(b)), (.80*np.cos(b), .12, 7.55+.80*np.sin(b))], .03, 5)); ps.append(ring(f3(circ(.56*np.cos(b+np.pi/8), 7.55+.56*np.sin(b+np.pi/8), .20), .12), .022, 5))
    A = ogive(2.16, 5.7, 3.35, 18); A = np.vstack([[-2.16, 0], A, [2.16, 0]]); ps += [pipe(f3(A*[k, 1]+[0, d], y), r, 8) for k, d, y, r in ((1., 0, -.10, .11), (.94, -.10, .0, .06), (1.05, .10, -.02, .05))]
    ps += [pipe(np.array([(-w, -.10, z), (0, -.10, z), (w, -.10, z)]), r, 8, up=(0, 0, 1)) for z, r in ((1.36, .085), (1.20, .05), (.16, .10), (10.4, .09), (10.62, .05))]
    for i in range(4): u = -1.62+i*1.08; B_ = ogive(.46, .72, .38, 6); B_ = np.vstack([[-.46, .22], B_, [.46, .22]]); ps.append(pipe(f3(B_+[u, 0], -.03), .045, 6))
    tr = obj(bpy, col, '线脚', *merge(*ps), st, 40); tr.hide_render = True
    # 窗里的铅条和玻璃（盾上那一扇）
    k = [n for n in P if n.split('_')[0] in ('花窗格', '窗芯', '花心')]; V, F_ = merge(*[(loc(g(n)[0]), g(n)[2]) for n in k]); L0 = obj(bpy, col, '铅条', V, F_, lead, 30); L0.hide_render = True
    k = [n for n in P if n.startswith('玻璃')]; V, F_ = merge(*[(loc(g(n)[0]), g(n)[2]) for n in k]); G0 = obj(bpy, col, '玻璃', V, F_, gl, 30); U = np.vstack([g(n)[1] for n in k]); u = G0.data.uv_layers.new(name='UV'); u.data.foreach_set('uv', np.c_[U[:, 0], 1-U[:, 1]][np.array(F_).ravel()].astype(np.float32).ravel()); G0.hide_render = True
    disc = lambda x, z, r: (np.vstack([[[x, .2, z]], f3(circ(x, z, r), .2)]), [(0, i+1, (i+1) % 32+1) for i in range(32)]); R0 = obj(bpy, col, '圆窗', *merge(disc(0, 7.55, .8), *[disc(s*1.36, 6.75, .32) for s in (-1, 1)]), glow(bpy, '圆窗光', (.66, .76, .92), .42)); R0.hide_render = True
    for i in range(n0, n1+1):
        x = i*BAY; [copy(bpy, col, o, x) for o in (W0, tr, R0)]
        for j, dx in enumerate(LX):
            if i == gap and j == 1: continue
            copy(bpy, col, L0, x+dx); copy(bpy, col, G0, x+dx)
    # 缺的那扇：窟窿边上留几截断铅条，地上几块碎石
    r = np.random.default_rng(7); H = lancet(13); S = []
    for _ in range(26): i = r.integers(0, len(H)); p = H[i]; c = np.array([0, H[:, 1].mean()]); d = unit((c-p)*[1, .35]+r.normal(0, .10, 2)); l = r.uniform(.05, .20); S.append(pipe([(p[0], .11, p[1]), (*(p+d*l*.6)[:1], .11+r.normal(0, .01), (p+d*l*.6)[1]), (*(p+d*l+r.normal(0, .02, 2))[:1], .11+r.normal(0, .03), (p+d*l)[1])], r.uniform(.012, .022), 5))
    obj(bpy, col, '断茬', *merge(*S), lead, 20); C = []
    for _ in range(34): c = np.array([r.normal(0, .8), -.35-abs(r.normal(0, .55)), 0]); s = r.uniform(.04, .20)*(1.2-.35*abs(c[1])); v = r.normal(size=(9, 3)); v = unit(v)*s*[1.2, 1, .7]+c+[0, 0, s*.35]; import scipy.spatial as sp; h = sp.ConvexHull(v); C.append((v, [tuple(f) if np.dot(np.cross(v[f[1]]-v[f[0]], v[f[2]]-v[f[0]]), v[f[0]]-c-[0, 0, s*.35]) > 0 else tuple(f[::-1]) for f in h.simplices]))
    obj(bpy, col, '碎石', *merge(*[(v+[gap*BAY, 0, 0], f) for v, f in C]), st, 15)
def columns(bpy, col, st, n0, n1):
    prof = [(.74, 0), (.74, .30), (.68, .36), (.68, .52), (.72, .58), (.66, .70), (.56, .78), (.56, .86), (.60, .92), (.50, 1.02), (.40, 1.06), (.40, 8.3), (.46, 8.36), (.42, 8.44), (.46, 8.62), (.60, 8.95), (.74, 9.16), (.78, 9.22), (.78, 9.40), (.70, 9.46)]; ps = [lathe(prof, 24)]
    for k in range(8): a = (k+.5)*np.pi/4; ps.append(lathe([(.15, .86), (.17, .95), (.115, 1.05), (.115, 4.9), (.155, 4.95), (.155, 5.06), (.115, 5.11), (.115, 8.2), (.16, 8.3), (.13, 8.42), (.20, 8.9)], 10, (.43*math.cos(a), .43*math.sin(a))))
    ps = [(v+[0, -.62, 0], f) for v, f in ps]; w = BAY/2; A = ogive(w, 9.3, 4.6, 16); rib = lambda P, r: pipe(P, r, 8)
    half = A[:16]; R = [rib(np.stack([half[:, 0]+w, np.full(16, -.62), half[:, 1]], 1)*[s, 1, 1], r) for s in (-1, 1) for r in (.15,)]; T_ = ogive(7., 9.3, 6.2, 20)[:20]; R += [rib(np.stack([np.zeros(20)+d, -.62-(T_[:, 0]+7.), T_[:, 1]], 1), r) for d, r in ((0, .17), (-.24, .08), (.24, .08))]
    for s in (-1, 1): D = ogive(1., 0, 1., 20)[:20]; u = D[:, 0]+1.; R.append(rib(np.stack([s*u*w, -.62-u*7., 9.3+D[:, 1]*5.6], 1), .10))
    C0 = obj(bpy, col, '柱', *merge(*ps, *R), st, 35); C0.hide_render = True
    for i in range(n0, n1+2): copy(bpy, col, C0, (i-.5)*BAY)
def shaft(bpy, col, x, e, n=12):
    """窟窿里打进来的那一道光：窟窿的形状顺着光往下拉，自己发一点光。一层层往里收，边上软，越往下越淡。"""
    d = -unit(SUN); m = glow(bpy, '光柱', (.80, .88, 1.), 1., 0); T = m.node_tree; at = T.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'f'; mu = T.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = e/n; T.links.new(at.outputs['Fac'], mu.inputs[0]); T.links.new(mu.outputs[0], next(q for q in T.nodes if q.type == 'EMISSION').inputs[1])
    for k in range(n):
        H = lancet(13-k*7.4)+[x, 0]; q = len(H); V0 = np.stack([H[:, 0], np.full(q, .05), H[:, 1]], 1); L = (V0[:, 2]-.01)/-d[2]; s = 7; V = np.vstack([V0+d*L[:, None]*j/s for j in range(s+1)]); o = obj(bpy, col, '光柱', V, [(j*q+i, j*q+(i+1) % q, (j+1)*q+(i+1) % q, (j+1)*q+i) for j in range(s) for i in range(q)], m, 180); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False
        u = o.data.attributes.new('f', 'FLOAT', 'POINT'); u.data.foreach_set('value', np.repeat(1.25*(1-np.arange(s+1)/s)**1.2+.18, q).astype(np.float32))
def hero(bpy, col, fn, at, flip, act='idle', t=0.):
    """主角：照现行模型放一个近黑的影子当比例尺，1.75 米。"""
    from mathutils import Matrix
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=fn); new = [o for o in bpy.data.objects if o not in old]; ar = next(o for o in new if o.type == 'ARMATURE'); a = bpy.data.actions.get(act) or next((x for x in bpy.data.actions if x.name.startswith(act)), None); ar.animation_data_create()
    if a: ar.animation_data.action = a; ar.animation_data.action_slot = a.slots[0] if len(a.slots) else None
    for tk in ar.animation_data.nla_tracks: tk.mute = True
    bpy.context.scene.frame_set(int(t)); dg = bpy.context.evaluated_depsgraph_get(); V, F, k = [], [], 0
    for o in new:
        if o.type != 'MESH' or o.name.startswith('Icosphere') or o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); W = np.array(e.matrix_world); V.append(v.reshape(-1, 3)@W[:3, :3].T+W[:3, 3]); F += [tuple(i+k for i in p.vertices) for p in me.polygons]; k += len(V[-1]); e.to_mesh_clear()
    V = np.vstack(V); [bpy.data.objects.remove(o) for o in new]; print('主角 高 %.2f' % np.ptp(V[:, 2]), '范围', V.min(0).round(2), V.max(0).round(2)); V[:, 2] -= V[:, 2].min(); m = bpy.data.materials.new('影'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.012, .013, .016, 1); b.inputs['Roughness'].default_value = .55; return V, F, m
def main():
    npz, hf, out = sys.argv[1:4]; o = dict(x.split('=', 1) for x in sys.argv[4:] if '=' in x); t0 = time.time(); import bpy, pose; from mathutils import Vector
    long = float(o.get('长', 0)); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection; shot.setup(sc, int(o.get('采样', 64))); sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 72
    st = stone(bpy, '白石', (.30, .325, .37), (.44, .465, .51)); lead = stone(bpy, '铅', (.10, .11, .13), (.17, .18, .20), .5, .1); n = 5 if long else 4; wall(bpy, col, (st, stone(bpy, '砌墙', (.23, .25, .285), (.37, .39, .43), .7, .2, 1.1, True), lead, pane(bpy)), -n-1, n+1); columns(bpy, col, st, -n-1, n+1)
    fl = obj(bpy, col, '地面', [(-60, -40, 0), (60, -40, 0), (60, .1, 0), (-60, .1, 0)], [(0, 1, 2, 3)], tiles(bpy)); shaft(bpy, col, 0, float(o.get('光柱', .30)))
    r = pose.Rig(npz); A = pose.poses(r)['站架']; h, R, _ = pose.drape(r, {**pose.rest(r), **A}); ms = export.materials(); K = shot.posed(bpy, r, h, R, col, ms);
    for x in K: V = x.data; x.rotation_euler = (0, 0, math.radians(90)); x.location = (float(o.get('人', -2.9)), PLAY, 0)      # 模型朝 -y，转过来朝右
    shot.dress(bpy, K, .75); V, F, m = hero(bpy, col, hf, None, False); sg = -1 if o.get('主角朝', '左') == '左' else 1; H = obj(bpy, col, '主角', V*[sg, sg, 1]+[float(o.get('主角', 5.6)), PLAY-.2, 0], F, m, 40)
    shot.sky(bpy, sc, float(o.get('补', .17)), ((.05, .06, .08), (.10, .12, .15))); s = shot.sun(bpy, sc, SUN, float(o.get('主', 34.)), .9, (.96, .98, 1.)); shot.sun(bpy, sc, (-.45, -.75, .62), float(o.get('辅', .62)), 30, (.86, .92, 1.)); shot.sun(bpy, sc, (.7, -.3, .5), float(o.get('辅2', .16)), 30, (1., .97, .93))
    # 窟窿外头的天光：一块和窟窿一样大的面光，把柱子、地面和人的背侧照亮
    from mathutils import Vector as Ve
    l = bpy.data.lights.new('窟窿', 'AREA'); l.shape = 'RECTANGLE'; l.size = .8; l.size_y = 4.; l.energy = float(o.get('窟窿', 1100)); l.color = (.90, .95, 1.); q = bpy.data.objects.new('窟窿', l); q.location = (0, -.25, 3.7); q.rotation_euler = Ve((.12, .92, .30)).to_track_quat('Z', 'Y').to_euler(); q.visible_camera = q.visible_glossy = False; col.objects.link(q)
    # 只照人的一盏：白甲要比后墙亮两档（docs/08）
    kc = bpy.data.collections.new('受光的人'); [kc.objects.link(x) for x in K]; w = shot.sun(bpy, sc, (-.10, -.80, .62), float(o.get('人光', 3.3)), 12, (.97, .985, 1.)); w.light_linking.receiver_collection = kc
    b = obj(bpy, col, '外头', [(-70, 6, -5), (70, 6, -5), (70, 6, 30), (-70, 6, 30)], [(0, 1, 2, 3)], glow(bpy, '天光', (.80, .87, 1.), float(o.get('天', 1.05)))); b.visible_shadow = False; b.visible_diffuse = False
    W = float(o.get('框', 18.7)); px = int(o.get('k', 1920))
    if long: W = W*long; c = shot.cam(bpy, sc, (0, PLAY, 5.25-1.35), W, 10.5, px/W, 0, 6, True, 30.)      # 稍微往下看一点，地面才露得出来
    else: c = shot.cam(bpy, sc, (0, PLAY, 5.25-1.75), W, W*9/16, px/W, 0, 0, False, 17., eye=float(o.get('眼', 1.9))); c.data.dof.use_dof = True; c.data.dof.focus_distance = 17.; c.data.dof.aperture_fstop = 1.1
    # 近处两根黑柱压画框
    if not long:
        dk = stone(bpy, '近柱', (.02, .022, .027), (.035, .038, .045), .8, .2); C = lathe([(.86, -2), (.86, .35), (.70, .5), (.70, .62), (.56, .78), (.50, .84), (.50, 14)], 24); [obj(bpy, col, '近柱', C[0]+[x, PLAY-6.5, 0], C[1], dk) for x in (-5.98, 6.02)]
    f = out[:-4]+'_原.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); grade(f, out, bool(long)); print(f'{time.time()-t0:.0f}s')
def grade(f, out, long=False):
    """后期：亮处晕开一点，后墙往灰蓝里沉，四角压暗。"""
    import cv2
    from PIL import Image
    a = np.asarray(Image.open(f).convert('RGB'), np.float32)/255; h, w = a.shape[:2]; lin = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4); g = np.maximum(lin-.42, 0); q = cv2.resize(g, (w//4, h//4), interpolation=cv2.INTER_AREA); b = sum(cv2.GaussianBlur(q, (0, 0), s*w/1920)*k for s, k in ((4, .30), (14, .28), (42, .24))); lin = lin+cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR)*np.array([.92, .97, 1.06]); y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x/w-.5)*(1 if long else 1.5), (y/h-.46)*1.5); v = 1-.45*np.clip((r-.32)/.6, 0, 1)**1.5; lin = lin*v[..., None]; o = np.where(lin <= .0031308, lin*12.92, 1.055*np.maximum(lin, 1e-9)**(1/2.4)-.055); Image.fromarray((np.clip(o, 0, 1)*255+.5).astype(np.uint8)).save(out)
if __name__ == '__main__': main()
