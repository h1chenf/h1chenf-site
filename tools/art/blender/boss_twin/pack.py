"""成品打包：pack.py 输出目录   约 40 秒。先跑过 build.py、bake.py、rig.py、props.py。
出一个 .blend（两个人带骨架、两把剑、一束蜡线，灯和镜头摆好）和几个 .glb，贴图都收在文件里；骨架另存 .npz 给动作引擎用。
脸朝 -Y，脚踩 z=0，单位米。"""
import sys, os, shutil, pickle, numpy as np, bpy
from mathutils import Vector
from bake import W as PK
NAME = dict(w='白衣碎壳女', m='黑衣面具男')
GROUP = dict(w=[('身子', ('身', '手', '鞋', '芯', '肘')), ('拖尾', ('裙',)), ('头发', ('发', '散发')), ('泡泡袖', ('袖',)), ('碎瓷臂甲', ('甲', '刺')), ('胯边碎片', ('胯片',))], m=[('身子', ('头', '手套', '裤', '靴')), ('半张白面具', ('半面具', '面具线脚')), ('外套', ('外套', '里领', '翻领', '立领', '袖', '盘扣')), ('长后摆', ('摆', '布条'))])
toM = lambda V: np.stack([V[..., 1], -V[..., 0], V[..., 2]], -1)
def material(name, spec, shared=None):
    m = bpy.data.materials.new('材质_'+name); m.use_nodes = True; T = m.node_tree; bs = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'); L = T.links.new; im = {}
    for k, y in (('底色', 300), ('遮挡粗糙金属', 0), ('法线', -300)): i = bpy.data.images.load(PK+f'{shared or name}_{k}.jpg', check_existing=False); i.name = f'{name}_{k}'; i.colorspace_settings.name = 'sRGB' if k == '底色' else 'Non-Color'; i.pack(); n = T.nodes.new('ShaderNodeTexImage'); n.image = i; n.location = (-700, y); im[k] = n
    L(im['底色'].outputs[0], bs.inputs['Base Color']); sp = T.nodes.new('ShaderNodeSeparateColor'); sp.location = (-400, 0); L(im['遮挡粗糙金属'].outputs[0], sp.inputs[0]); L(sp.outputs[1], bs.inputs['Roughness']); L(sp.outputs[2], bs.inputs['Metallic']); nm = T.nodes.new('ShaderNodeNormalMap'); nm.location = (-400, -300); L(im['法线'].outputs[0], nm.inputs['Color']); L(nm.outputs[0], bs.inputs['Normal'])
    g = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')      # glTF 导出器认这个组里的 Occlusion
    if not g.interface.items_tree: g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    q = T.nodes.new('ShaderNodeGroup'); q.node_tree = g; q.location = (0, -400); L(sp.outputs[0], q.inputs['Occlusion']); bs.inputs['Specular IOR Level'].default_value = spec; m.use_backface_culling = True; return m
def mesh(name, V, F, UV, N, mat, col, parent=None):
    k, r = np.unique(F, return_inverse=True); r = r.reshape(-1, 3); me = bpy.data.meshes.new(name); me.from_pydata(V[k].tolist(), [], r.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(r), bool))
    if UV is not None: me.uv_layers.new(name='UV').data.foreach_set('uv', UV[k][r.ravel()].astype(np.float32).ravel())
    me.normals_split_custom_set_from_vertices(N[k].astype(np.float32)); me.materials.append(mat); me.validate(); ob = bpy.data.objects.new(name, me); col.objects.link(ob); ob.parent = parent; return ob, k
def person(who, sc):
    z = np.load(PK+who+'_骨.npz', allow_pickle=True); bn = [str(n) for n in z['bn']]; H, T, par, wi, ww = toM(z['H']), toM(z['TT']), z['par'], z['wi'].astype(int), z['ww']; used = np.zeros(len(bn), bool); used[np.unique(wi[ww > 0])] = True; used[:int(z['nbody'])] = True      # 占位的布骨头（没有点跟着的）不带
    for k in range(len(bn)-1, 0, -1): used[par[k]] |= used[k]
    col = bpy.data.collections.new(NAME[who]); sc.collection.children.link(col); ar = bpy.data.armatures.new('骨架_'+NAME[who]); ob = bpy.data.objects.new(NAME[who], ar); col.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); E = {}; hf = {s: toM(z['hf'+s].T) for s in 'LR'}
    for k, n in enumerate(bn):
        if not used[k]: continue
        b = ar.edit_bones.new(n); b.head = H[k]; b.tail = T[k] if np.linalg.norm(T[k]-H[k]) > 1e-3 else H[k]+[0, 0, .03]; b.use_deform = n != 'root'
        if par[k] >= 0: b.parent = E[int(par[k])]; b.use_connect = False
        s = n[-1] if n[-2:] in ('_L', '_R') else None; b.align_roll(Vector(hf[s][0]) if s and (n[:3] in ('idx', 'mid', 'rng', 'pky', 'thb') or n[:4] == 'hand') else Vector((0, -1, 0)) if k < int(z['nbody']) else Vector((H[k][0], H[k][1]*.6, 0.01))); E[k] = b
    bpy.ops.object.mode_set(mode='OBJECT'); ar.display_type = 'STICK'; ob.show_in_front = True; mat = material(who if False else NAME[who], .5 if who == 'w' else .28, who); V, N, L, F, UV = toM(z['P']), toM(z['N']), z['L'], z['F'], z['UV']; tot = 0; done = np.zeros(len(F), bool)
    for g, pre in GROUP[who]:
        m = np.array([str(n).startswith(pre) for n in L])[F[:, 0]] & ~done; done |= m; o, k = mesh(f'{NAME[who]}_{g}', V, F[m], UV, N, mat, col, ob); tot += int(m.sum()); vg = {}
        for c in range(4):
            for b in np.unique(wi[k, c]):
                q = np.flatnonzero((wi[k, c] == b) & (ww[k, c] > 1e-4))
                if not len(q): continue
                G = vg.setdefault(int(b), o.vertex_groups.new(name=bn[b]) if int(b) not in vg else None)
                for w_ in np.unique(np.round(ww[k[q], c], 3)): G.add(q[np.round(ww[k[q], c], 3) == w_].tolist(), float(w_), 'REPLACE')
        a = o.modifiers.new('骨架', 'ARMATURE'); a.object = ob
    assert done.all(), set(L[F[~done][:, 0]]); return ob, tot, int(used.sum())
def main(out):
    out = out.rstrip('/')+'/'; os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; info = {}; P = {}
    for who in 'wm': P[who], n, b = person(who, sc); info[NAME[who]] = (n, b)
    kit = bpy.data.collections.new('道具'); sc.collection.children.link(kit); d = pickle.load(open(PK+'剑_成.pkl', 'rb')); S = {k: mesh(f'针剑_{n}', d['V'], d['F'], d['UV'], d['N'], material(f'针剑_{n}', .5, f'剑_{k}'), kit)[0] for k, n in (('白', '瓷白'), ('黑', '暗银'))}; info['针剑'] = len(d['F'])
    t = pickle.load(open(PK+'线_成.pkl', 'rb')); mw = bpy.data.materials.new('材质_蜡线'); mw.use_nodes = True; bs = next(n for n in mw.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Base Color'].default_value = (.56, .53, .48, 1); bs.inputs['Roughness'].default_value = .5; ar = bpy.data.armatures.new('骨架_蜡线'); th = bpy.data.objects.new('蜡线', ar); kit.objects.link(th); bpy.context.view_layer.objects.active = th; bpy.ops.object.mode_set(mode='EDIT'); pb = None; nb = t['nb']
    for k in range(nb): b = ar.edit_bones.new(f'线_{k:02d}'); b.head = (k/(nb-1), 0, 0); b.tail = ((k+1)/(nb-1), 0, 0); b.parent = pb; b.use_connect = pb is not None; pb = b
    bpy.ops.object.mode_set(mode='OBJECT'); o, k = mesh('蜡线_九股', t['V'], t['F'], t['UV'], t['N'], mw, kit, th); info['蜡线'] = len(t['F'])
    for b in range(nb): g = o.vertex_groups.new(name=f'线_{b:02d}'); [g.add([int(q)], float(t['ww'][k[q], c]), 'REPLACE') for c in (0, 1) for q in np.flatnonzero((t['wi'][k, c] == b) & (t['ww'][k, c] > 1e-4))]
    o.modifiers.new('骨架', 'ARMATURE').object = th
    def glb(fn, obs):
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=out+fn, export_format='GLB', use_selection=True, export_image_format='AUTO', export_tangents=True, export_yup=True, export_skins=True, export_animations=False, export_rest_position_armature=True)
    for who in 'wm': glb(f'{NAME[who]}.glb', [P[who], *P[who].children])
    glb('针剑_瓷白.glb', [S['白']]); glb('针剑_暗银.glb', [S['黑']]); glb('蜡线.glb', [th, o])
    P['w'].location = (.95, 0, 0); P['m'].location = (-.95, 0, 0)      # 摆开了存，打开就能看
    for k, x in (('白', 2.05), ('黑', -2.2)): S[k].location = (x, 0, 1.44)
    th.location = (-.5, -.9, .02); wd = bpy.data.worlds.new('天'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (.55, .55, .57, 1); bg.inputs[1].default_value = .6; lc = bpy.data.collections.new('灯和镜头'); sc.collection.children.link(lc); look = lambda ob, to: setattr(ob, 'rotation_euler', (Vector(to)-ob.location).to_track_quat('-Z', 'Y').to_euler())
    for n, p, e, sz in (('主光', (-3.2, -4.2, 5.), 520, 2.4), ('辅光', (4.6, -3.4, 2.6), 120, 3), ('后光', (2.4, 4.2, 4.4), 320, 1.8)): l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = sz; q = bpy.data.objects.new(n, l); q.location = p; look(q, (0, 0, 1.4)); lc.objects.link(q)
    ca = bpy.data.cameras.new('镜头'); ca.lens = 60; co = bpy.data.objects.new('镜头', ca); co.location = (0, -10.4, 1.7); look(co, (0, 0, 1.32)); lc.objects.link(co); sc.camera = co; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.view_settings.view_transform = 'Standard'; bpy.ops.wm.save_as_mainfile(filepath=out+'双影_两个人.blend', compress=True)
    for who in 'wm': shutil.copyfile(PK+who+'_骨.npz', out+f'骨架_{NAME[who]}.npz')
    print(info, {f: round(os.path.getsize(out+f)/1e6, 1) for f in sorted(os.listdir(out)) if os.path.isfile(out+f)}, 'MB')
if __name__ == '__main__': main(sys.argv[1])
