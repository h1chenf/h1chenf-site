"""装进 Blender 出成品：一个 .blend（整个人，每块壳一个物体）、整身 .glb、每块壳单独一个 .glb、三块碎壳。
  python export.py 整身 输出目录       python export.py 单片 输出目录 [名字…]       python export.py 附件 输出目录 [剑 线环]
每个物体的原点在自己的重心上；整身里各在原位，单片的 .glb 放在原点，原来在哪写在 拼装位置.json。"""
import sys, os, json, time, numpy as np
from atlas import PK
import scene
M = 1.9/721.                    # 三视图像素 → 米，全高 1.9 米（没定死，改这一个数）
ORDER = ['头', '领披', '长衣', '左臂', '右臂', '腿', '身子', '缝线', '碎壳']
def groups(): return {n: scene.load(n)['group'] for n in scene.names()}
def reset():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.view_settings.view_transform = 'Standard'; return bpy, sc
def material(name, fn, cull=True, glow=1.):
    """底色、法线、遮挡粗糙金属三张接好；有自发光那张就接上，亮度 glow；裂纹遮罩放在旁边没接。"""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = cull; T = m.node_tree; bs = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'); L = T.links.new; im = {}
    for k, y in (('底色.jpg', 300), ('遮挡粗糙金属.jpg', 0), ('法线.jpg', -300), ('自发光.jpg', -620), ('裂纹遮罩.png', -940)):
        if not os.path.exists(f'{fn}_{k}'): continue
        nm = f'{os.path.basename(fn)}_{k}'; i = bpy.data.images.get(nm)
        if i is None: i = bpy.data.images.load(f'{fn}_{k}'); i.name = nm; i.colorspace_settings.name = 'sRGB' if k[:2] in ('底色', '自发') else 'Non-Color'; i.pack()
        n = T.nodes.new('ShaderNodeTexImage'); n.image = i; n.location = (-700, y); n.label = k[:-4]; im[k[:2]] = n
    sp = T.nodes.new('ShaderNodeSeparateColor'); sp.location = (-400, 0); nm = T.nodes.new('ShaderNodeNormalMap'); nm.location = (-400, -300); L(im['底色'].outputs[0], bs.inputs['Base Color']); L(im['遮挡'].outputs[0], sp.inputs[0]); L(sp.outputs[1], bs.inputs['Roughness']); L(sp.outputs[2], bs.inputs['Metallic']);      # 三个通道都接上，导出器才会原样用这张 jpg，不重新压成大 png
    L(im['法线'].outputs[0], nm.inputs['Color']); '自发' in im and (L(im['自发'].outputs[0], bs.inputs['Emission Color']), setattr(bs.inputs['Emission Strength'], 'default_value', glow)); L(nm.outputs[0], bs.inputs['Normal'])
    gn = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')      # glTF 导出器认这个组里的 Occlusion
    if not gn.interface.items_tree: gn.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    q = T.nodes.new('ShaderNodeGroup'); q.node_tree = gn; q.location = (0, -400); L(sp.outputs[0], q.inputs['Occlusion']); bs.inputs['Specular IOR Level'].default_value = .35; return m
def put(name, V, N, F, UV, mat, col, parent=None, pivot=None, at=True):
    import bpy
    k, r = np.unique(F, return_inverse=True); r = r.reshape(-1, 3); v, n = V[k]*M, N[k]; a = v[r]; ar = np.linalg.norm(np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]), axis=1); ok = ar > 1e-12; r, a, ar = r[ok], a[ok], ar[ok]; c = (a.mean(1)*ar[:, None]).sum(0)/ar.sum() if pivot is None else pivot; v = v-c
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(len(r)*3); me.loops.foreach_set('vertex_index', r.astype(np.int32).ravel()); me.polygons.add(len(r)); me.polygons.foreach_set('loop_start', np.arange(0, len(r)*3, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(r), bool)); me.update(calc_edges=True); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', UV[k][r.ravel()].astype(np.float32).ravel()); bad = me.validate(); me.normals_split_custom_set_from_vertices(n.astype(np.float32)); me.materials.append(mat)
    if bad: print('  修过坏面', name)
    ob = bpy.data.objects.new(name, me); ob.location = c if at else (0, 0, 0); ob.parent = parent; col.objects.link(ob); return ob, c
def glb(fn, obs):
    import bpy
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_image_format='AUTO', export_tangents=False, export_yup=True)
def load(fn): z = np.load(fn+'.npz'); return z['V'], z['N'], z['F'], z['UV'], z['piece'], z['kind']
def whole(out):
    bpy, sc = reset(); os.makedirs(out, exist_ok=True); V, N, F, UV, pc, _ = load(PK+'整身'); G = groups(); top = bpy.data.collections.new('隐藏BOSS'); sc.collection.children.link(top); root = bpy.data.objects.new('隐藏BOSS', None); root.empty_display_size = .2; top.objects.link(root); ms = {k: material('材质_'+k, PK+'整身', glow=GLOW['整身']) for k in ('素瓷壳', '黑影身子', '战裤')}; cols = {}; pos = {}
    for n in sorted(set(pc), key=lambda n: (ORDER.index(G.get(n, '缝线')), n)):
        g = G.get(n, '缝线')
        if g not in cols: cols[g] = bpy.data.collections.new(g); top.children.link(cols[g])
        ob, c = put(n, V, N, F[pc == n], UV, ms.get(n, ms['素瓷壳']), cols[g], root); d = np.array(ob.dimensions); pos[n] = dict(部位=g, 位置_米=[round(float(x), 4) for x in c], 大小_米=[round(float(x), 3) for x in d], 三角面=len(ob.data.polygons))
    json.dump(dict(说明='Blender 坐标：Z 向上，人脸朝 -Y，脚底在 0。glTF 里是 (X, Z, -Y)。', 全高_米=1.9, 部件=pos), open(out+'/拼装位置.json', 'w'), ensure_ascii=False, indent=1); glb(out+'/隐藏BOSS_整身.glb', [root, *root.children]); w = bpy.data.worlds.new('天'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .75, .74, 1); bpy.ops.wm.save_as_mainfile(filepath=out+'/隐藏BOSS_整身.blend', compress=True); print('物体', len(pos), '三角面', sum(p['三角面'] for p in pos.values()), {f: round(os.path.getsize(out+'/'+f)/1e6, 1) for f in sorted(os.listdir(out)) if '.' in f})
def singles(out, names):
    G = groups(); d = out+'/单片'; os.makedirs(d, exist_ok=True)
    for n in names:
        bpy, sc = reset(); V, N, F, UV, pc, _ = load(PK+'单片/'+n); ob, c = put(n, V, N, F, UV, material('材质_'+n, PK+'单片/'+n), sc.collection, at=False); g = G[n]; os.makedirs(f'{d}/{g}', exist_ok=True); glb(f'{d}/{g}/{n}.glb', [ob]); print(n, len(ob.data.polygons), f"{os.path.getsize(f'{d}/{g}/{n}.glb')/1e6:.1f}MB", flush=True)
GLOW = {'剑': 2.6, '线环': .5, '整身': 3.}
def extra(out, names):
    """剑、线环这类不长在身上的：各一个 .glb，原点就是握的地方（或者环心）。"""
    d = out+'/附件'; os.makedirs(d, exist_ok=True)
    for n in names: bpy, sc = reset(); V, N, F, UV, _, _ = load(PK+n); ob, _ = put(n, V, N, F, UV, material('材质_'+n, PK+n, glow=GLOW.get(n, 1.)), sc.collection, pivot=np.zeros(3)); glb(f'{d}/{n}.glb', [ob]); print(n, len(ob.data.polygons), f"{os.path.getsize(f'{d}/{n}.glb')/1e6:.1f}MB", flush=True)
if __name__ == '__main__':
    t = time.time()
    if sys.argv[1] == '整身': whole(sys.argv[2].rstrip('/'))
    elif sys.argv[1] == '附件': extra(sys.argv[2].rstrip('/'), sys.argv[3:] or ['剑', '线环'])
    else: singles(sys.argv[2].rstrip('/'), sys.argv[3:] or scene.names())
    print(f'{time.time()-t:.0f}s')
