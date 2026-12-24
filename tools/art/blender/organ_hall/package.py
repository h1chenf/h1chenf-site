"""打包：管风琴大殿.blend（材质、灯、雾、镜头都在，要 Blender 5.3 以上）和 管风琴大殿.glb（只有模型、底色、顶点色里的深浅，没有灯、石纹和光柱）。
用法：package.py 输出目录 [blend|glb]      不写后一项两个都出
      package.py 查 某.glb 输出.png        把 glb 读回空场景，数一遍，换上同一套灯从主镜头出一张"""
import math, os, sys, numpy as np, bpy
from mathutils import Matrix
import plan as p, kit as k, scene as sc, bake, look, figures, stage_view as v
NAME = '管风琴大殿'
GROUP = {'大殿': ('穹顶', '窗墙', '柱', '肋', '圆孔', '屋脊', '地面'), '管风琴': ('琴_',), '祭台': ('祭台', '灯座'), '蜡': ('琴上的蜡', '柱上的蜡', '地上的蜡滴'), '蜡烛': ('台上的蜡烛', '墙角的蜡烛', '落地烛台', '塔尖'), '吊灯和引线': ('吊灯', '引线'), '光柱': ('光柱',)}
KEEP = {'琴上的蜡': .45, '柱上的蜡': .5, '墙角的蜡烛': .45, '台上的蜡烛': .5, '落地烛台': .5, '塔尖': .5, '吊灯': .6}                  # 化开的蜡减面，看不出来；只减蜡和烛
VIEWS = {'过道': ((-13.2, -1.5, 2.3), (5.5, 22, 12.5), 20), '俯看': ((9.5, -7.5, 25), (-1.2, 17, 6.5), 24), '祭台': ((-4.6, 8.6, 2.9), (.9, 18.6, 8.4), 20), '穹顶': ((0, 9.0, 3.0), (0, 21.5, 30), 16)}


def coll(name): c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c
def into(c, o): [q.objects.unlink(o) for q in list(o.users_collection)]; c.objects.link(o)
def group(n): return next(g for g, L in sorted(((g, x) for g, X in GROUP.items() for x in X), key=lambda q: -len(q[1])) if n.startswith(L))


def place(P, mats):
    """每件一个物体（重复的共用一份网格），材质按块分。返回 {名字: [物体...]}。"""
    C = {g: coll(g) for g in GROUP}; out = {}
    for n, (L, at) in P.items():
        keep = next((q for a, q in KEEP.items() if n.startswith(a)), 1); names = list(dict.fromkeys(x for _, x in L)); W = [((k.simplify(m, keep) if keep < 1 and x in ('蜡', '烛') else m), names.index(x), 180 if x in ('蜡', '烛', '火') else 35) for m, x in L]; me = k.to_mesh(n, W); [me.materials.append(mats[x]) for x in names]; out[n] = []
        for i, (B, o) in enumerate(at):
            q = bpy.data.objects.new(n + (f'_{i + 1}' if len(at) > 1 else ''), me); C[group(n)].objects.link(q); T = np.eye(4); T[:3, :3] = B; T[:3, 3] = o; q.matrix_world = Matrix(T.tolist()); out[n].append(q)
            if n == '光柱': q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
    return out


def scene():
    s = v.reset(); ma = sc.materials(); out = place(bake.apply(bake.refine(sc.everything())), ma); bpy.context.view_layer.update()
    for i in range(3):                                                                                 # 灯跟着链子晃
        for j in range(2): o, h = out['吊灯'][2 * i + j], out[f'吊灯链_{i + 1}'][j]; m = o.matrix_world.copy(); o.parent = h; o.matrix_parent_inverse = h.matrix_world.inverted(); o.matrix_world = m
    had = set(bpy.data.objects); sc.lights(); c = coll('灯'); [into(c, o) for o in set(bpy.data.objects) - had]; look.FOG.update(sc.FOG); look.fog(); c = coll('镜头'); o = sc.camera('镜头_正'); into(c, o); s.camera = o
    for n, (a, b, l) in VIEWS.items(): o = v.cam(a, b, l, '镜头_' + n); into(c, o)
    s.camera = bpy.data.objects['镜头_正']; c = coll('碰撞（不渲染）'); me = bpy.data.meshes.new('碰撞_地面'); me.from_pydata([(-13.4, -1.2, 0), (13.4, -1.2, 0), (13.4, 1.2, 0), (-13.4, 1.2, 0)], [], [(0, 1, 2, 3)]); q = bpy.data.objects.new('碰撞_地面', me); c.objects.link(q); q.hide_render = True; c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True
    v.obj('比大小_主角', figures.hero(-2.6), ma['主角']); c = coll('比大小（不是资产）'); into(c, bpy.data.objects['比大小_主角']); c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True
    s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = s.cycles.min_transparent_bounces = 12; s.render.resolution_x, s.render.resolution_y = p.W, p.H; s.cycles.samples = 64; s.unit_settings.system = 'METRIC'; return out


def blend(path): bpy.ops.file.pack_all(); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def glb(path):
    """石纹出不去，换成只有底色乘顶点色的材质，名字不变。"""
    for m in bpy.data.materials: m.name = m.name + '_花纹'
    plain = look.materials(plain=True)
    for me in bpy.data.meshes:
        for i, m in enumerate(me.materials):
            n = m.name.replace('_花纹', '') if m else ''
            if n in plain: me.materials[i] = plain[n]
        a = me.color_attributes.get('tone')
        if a: me.color_attributes.active_color = a; me.color_attributes.render_color_index = me.color_attributes.active_color_index
    bpy.ops.object.select_all(action='DESELECT'); keep = [o for g in GROUP if g != '光柱' for o in bpy.data.collections[g].objects]; [o.select_set(True) for o in keep]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_texcoords=False, export_tangents=False, export_animations=False, export_skins=False, export_morph=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_cameras=False, export_lights=False)


def check(path, png):
    v.reset(); bpy.ops.import_scene.gltf(filepath=path); O = [o for o in bpy.data.objects if o.type == 'MESH']; me = {o.data.name: o.data for o in O}; tri = sum(sum(len(q.vertices) - 2 for q in o.data.polygons) if len(o.data.polygons) < 5000 else len(o.data.polygons) for o in O); print('读回', len(O), '件', len(me), '份网格', sum(len(q.vertices) for q in me.values()), '点', round(tri / 1e4), '万三角', len({m.name for m in bpy.data.materials}), '种材质', '有深浅的', sum(1 for o in O if o.data.color_attributes), '件')
    for q in ('琴_门扇_右开_1', '祭台_针', '吊灯_1', '吊灯链_1_1', '引线_中'): o = bpy.data.objects.get(q); print(q, tuple(round(x, 2) for x in o.matrix_world.translation) if o else '没有', '跟着', o.parent.name if o and o.parent else '自己')
    sc.lights(); look.FOG.update(sc.FOG); look.fog(); v.shot(png, sc.camera(), 1008, 576, 8)


if __name__ == '__main__':
    if sys.argv[1] == '查': check(*sys.argv[2:4]); sys.exit()
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); what = sys.argv[2] if len(sys.argv) > 2 else ''; scene()
    for n, f in (('blend', blend), ('glb', glb)):
        if what in ('', n): f(f'{d}/{NAME}.{n}'); print(f'{NAME}.{n}', round(os.path.getsize(f'{d}/{NAME}.{n}') / 1e6, 1), 'MB', flush=True)
