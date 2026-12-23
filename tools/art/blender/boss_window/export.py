"""装进 Blender 出成品：一个 .blend（每件一个物体）和一个 .glb，另写一份 部件和关节.json。
  python export.py 输出目录 [文件名]      贴图还没画就用平色
坐标：米，Z 向上，脸朝 -Y，脚底在 0，X 正的那边是他的左手。每件的原点在自己的重心，盾和窗上的每一格、骑枪的原点在握把上。"""
import sys, os, json, time, pickle, numpy as np
from parts import WK
import parts, shield, arms
from kit import normals, p3, unit
M = 4.4/1127.                   # 参考图一像素多少米：连盔尖 4.4 米（没定死，改这一个数）
S = 4096; PK = f'{WK}/pack/'; TIN = ('底色.jpg', '遮挡粗糙金属.jpg', '法线.jpg')
GROUP = (('盾', ('盾', '花窗', '窗芯', '花心', '玻璃')), ('骑枪', ('骑枪',)), ('布', ('头巾', '褶布', '前襟', '胯布', '披风', '胸花')), ('头', ('头盔', '里头', '护颈')), ('右臂', '_R 肩甲 小臂 肘 护手 黑衬_臂 黑衬_护手 指 拇指 手'), ('左臂', '_L 肩甲 小臂 肘 护手 黑衬_臂 黑衬_护手 指 拇指 手'), ('右腿', '_R'), ('左腿', '_L'), ('身子', ''))
def group(n):
    for g, k in GROUP:
        if isinstance(k, tuple):
            if n.startswith(k): return g
        elif k[:2] in ('_R', '_L') and n.endswith(k[:2]) and n[:2] != '胯甲' and (len(k) == 2 or n.startswith(tuple(k.split()[1:]))): return g
    return '身子'
def joints():
    """骨头两头和关节的位置（米）。绑骨也照这一份。"""
    q = lambda x, y, d: p3(np.array([x, y, d], float))*M; o = {'胯中心': q(405, 566, 0), '腰': q(405, 505, 0), '胸': q(405, 400, 0), '颈根': q(405, 262, 4), '头': q(405, 226, 8), '盔尖': q(405, 8, 0)}
    for s, t in ((-1, 'R'), (1, 'L')): S_, E_, G_ = (arms.S_R, arms.E_R, arms.G_R) if t == 'R' else (arms.S_L, arms.E_L, arms.G_L); o.update({f'肩_{t}': q(*S_), f'肘_{t}': q(*E_), f'握把_{t}': q(*G_), f'胯_{t}': q(405+47*s, 566, 0), f'膝_{t}': q(405+81.5*s, 826, 7), f'踝_{t}': q(405+93*s, 1062, -4)})
    return o
def islands(F, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]
def weldrow(V, N, UV, F, *more):
    k = np.c_[np.round(V, 3), np.round(N, 2), np.round(UV, 5)]; _, i, r = np.unique(k, axis=0, return_index=True, return_inverse=True); return (V[i], N[i], UV[i], r.ravel()[F], *(m[i] for m in more))
def sheet(names=None):
    """贴图用的整件：名字 → 点、法线、贴图坐标、三角、片上位置 uv、离边 e、每面属于哪一面（side）、每面是不是自己占着贴图（借别人的不用画）、料子。"""
    D = pickle.load(open(f'{WK}/tex/skin.pkl', 'rb')); A = {}
    for c in D['C']:
        if names and c['name'] not in names: continue
        a = A.setdefault(c['name'], [[], [], [], [], [], [], [], [], c['mat'], 0]); n = len(c['V'])
        for V, N, u, F, q, e, own in [(c['V'], c['N'], c['at'], c['F'], c['uv'], c['e'], 1)]+[(x[0], x[1], u, np.arange(len(x[0])).reshape(-1, 3), np.zeros((len(x[0]), 2)), np.full(len(x[0]), 99.), 0) for x, u in zip(c['x'], c['xat'])]:
            for k, z in enumerate((V, N, u/S, F+a[9], q, e, np.full(len(F), c['side'], np.int8), np.full(len(F), own, bool))): a[k].append(z)
            a[9] += len(V)
    o = {}
    for n, a in A.items(): V, N, U, F, q, e = weldrow(*(np.vstack(x) for x in a[:5]), np.concatenate(a[5])); o[n] = dict(V=V, N=N, U=U, F=F, uv=q, e=e, side=np.concatenate(a[6]), own=np.concatenate(a[7]), mat=a[8])
    return o
def pieces():
    """名字 → (点, 法线, 贴图坐标 0..1 从上往下, 三角, 料子)。窗芯和花心按格分开，并成一件 窗芯_格名。"""
    o = {n: (p['V'], p['N'], p['U'], p['F'], p['mat']) for n, p in sheet().items()}; g = {}
    for n in ('窗芯', '花心'):
        V, N, U, F, mt = o.pop(n); w = np.unique(np.round(V, 2), axis=0, return_inverse=True)[1].ravel(); lb = islands(w[F], w.max()+1)[w[F[:, 0]]]
        for k in np.unique(lb): f = F[lb == k]; p = V[f].reshape(-1, 3).mean(0); g.setdefault(shield.cell_of(p[0]+405-shield.X0, 1135-p[2]), []).append((V, N, U, f, mt))
    for k, L in g.items():
        v, nn, u, f, b = [], [], [], [], 0
        for V, N, U, F, _ in L: i, r = np.unique(F, return_inverse=True); v.append(V[i]); nn.append(N[i]); u.append(U[i]); f.append(r.reshape(-1, 3)+b); b += len(i)
        o['窗芯_'+k] = (*weldrow(np.vstack(v), np.vstack(nn), np.vstack(u), np.vstack(f)), 'silver')
    import glasstex
    for n, (m, mt) in parts.get(['大盾']).items():
        if mt == 'glass': V, N, F, _, _ = normals(m); o[n] = (V, N, glasstex.guv(n[3:], V[:, 0]+405-shield.X0, 1135-V[:, 2]), F, 'glass')
    return o
FLAT = dict(plate=((.60, .60, .62), .3, .42), dark=((.012, .012, .014), 0, .7), cloth=((.62, .61, .62), 0, .85), silver=((.42, .43, .46), .7, .4), gold=((.80, .62, .36), .3, .35), glass=((.62, .74, .90), 0, .15))
def material(name, files, flat=None):
    """files: 底色、遮挡粗糙金属、法线（可再加 自发光）三张接好；没有就平色。"""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; T = m.node_tree; bs = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'); L = T.links.new; bs.inputs['Specular IOR Level'].default_value = .4
    if not files: c, me, r = flat; bs.inputs['Base Color'].default_value = (*c, 1); bs.inputs['Metallic'].default_value = me; bs.inputs['Roughness'].default_value = r; return m, bs
    im = {}
    for y, k in enumerate(files): i = bpy.data.images.load(k); i.name = os.path.basename(k); i.colorspace_settings.name = 'sRGB' if ('底色' in k or '自发光' in k) else 'Non-Color'; i.pack(); n = T.nodes.new('ShaderNodeTexImage'); n.image = i; n.location = (-700, 300-300*y); im[k.rsplit('_', 1)[1].split('.')[0]] = n
    sp = T.nodes.new('ShaderNodeSeparateColor'); nm = T.nodes.new('ShaderNodeNormalMap'); nm.location = (-400, -300); L(im['底色'].outputs[0], bs.inputs['Base Color']); L(im['遮挡粗糙金属'].outputs[0], sp.inputs[0]); L(sp.outputs[1], bs.inputs['Roughness']); L(sp.outputs[2], bs.inputs['Metallic']); L(im['法线'].outputs[0], nm.inputs['Color']); L(nm.outputs[0], bs.inputs['Normal'])
    gn = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')      # glTF 导出器认这个组里的 Occlusion
    if not gn.interface.items_tree: gn.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    q = T.nodes.new('ShaderNodeGroup'); q.node_tree = gn; q.location = (0, -400); L(sp.outputs[0], q.inputs['Occlusion'])
    if '自发光' in im: L(im['自发光'].outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.
    return m, bs
def materials():
    f = [PK+'白骑士_'+k for k in TIN]; g = [PK+'彩窗_'+k for k in ('底色.png', '遮挡粗糙金属.jpg', '法线.jpg', '自发光.jpg')]; o = {}
    if all(map(os.path.exists, f)): m = material('白骑士', f)[0]; o = {k: m for k in FLAT if k != 'glass'}
    else: o = {k: material(dict(plate='甲', dark='黑衬', cloth='布', silver='银', gold='花心')[k], None, v)[0] for k, v in FLAT.items() if k != 'glass'}
    gl, bs = material('彩窗玻璃', g if all(map(os.path.exists, g)) else None, FLAT['glass']); im = next((n for n in gl.node_tree.nodes if n.type == 'TEX_IMAGE' and '底色' in n.image.name), None); gl.surface_render_method = 'BLENDED'; gl.use_backface_culling = True
    if im: gl.node_tree.links.new(im.outputs[1], bs.inputs['Alpha'])
    else: bs.inputs['Alpha'].default_value = .8
    o['glass'] = gl; return o
def put(name, V, N, U, F, mat, col, org=None, parent=None):
    import bpy
    v = V*M; a = v[F]; ar = np.linalg.norm(np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]), axis=1); ok = ar > 1e-11; F, a, ar = F[ok], a[ok], ar[ok]; c = (a.mean(1)*ar[:, None]).sum(0)/ar.sum() if org is None else org; v = v-c; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F)*3, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', np.c_[U[:, 0], 1-U[:, 1]][F.ravel()].astype(np.float32).ravel())
    if me.validate(): print('  修过坏面', name)
    me.normals_split_custom_set_from_vertices(unit(N).astype(np.float32)); me.materials.append(mat); ob = bpy.data.objects.new(name, me); ob.location = c; ob.parent = parent; col.objects.link(ob); return ob
def scene(out, name='白骑士'):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.view_settings.view_transform = 'Standard'; os.makedirs(out, exist_ok=True); P = pieces(); J = joints(); ms = materials(); top = bpy.data.collections.new(name); sc.collection.children.link(top); root = bpy.data.objects.new(name, None); root.empty_display_size = .3; top.objects.link(root); cols = {}; info = {}
    for n in sorted(P, key=lambda n: (group(n), n)):
        g = group(n); V, N, U, F, mt = P[n]
        if g not in cols: cols[g] = bpy.data.collections.new(g); top.children.link(cols[g])
        ob = put(n, V, N, U, F, ms[mt], cols[g], J['握把_L'] if g == '盾' else (J['握把_R'] if g == '骑枪' else None), root); info[n] = dict(部位=g, 料子=mt, 原点_米=[round(float(x), 4) for x in ob.location], 大小_米=[round(float(x), 3) for x in ob.dimensions], 三角面=len(ob.data.polygons))
    json.dump(dict(说明='Blender 坐标：米，Z 向上，脸朝 -Y，脚底在 0，X 正的那边是他的左手。glTF 里是 (X, Z, -Y)。_R 是他的右手右脚（图的左边），_L 是左。窗上 27 格：玻璃_格名 和 窗芯_格名 成对，碎哪格就藏哪一对；一格里每小片玻璃互不相连，按连着的面拆开就是碎片。', 全高_米=4.4, 关节_米={k: [round(float(x), 4) for x in v] for k, v in J.items()}, 部件=info), open(f'{out}/部件和关节.json', 'w'), ensure_ascii=False, indent=1)
    bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = root; bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB', use_selection=True, export_image_format='AUTO', export_yup=True); w = bpy.data.worlds.new('天'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .52, .56, 1); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend', compress=True); print('物体', len(info), '三角面', sum(p['三角面'] for p in info.values()), {f: round(os.path.getsize(f'{out}/{f}')/1e6, 1) for f in sorted(os.listdir(out))})
if __name__ == '__main__': t = time.time(); scene(sys.argv[1].rstrip('/'), *sys.argv[2:3]); print(f'{time.time()-t:.0f}s')
