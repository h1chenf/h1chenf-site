"""打包：白玻璃温室.blend（材质、灯、雾、镜头都在）和 白玻璃温室.glb（只有模型、底色、顶点色里的深浅，没有灯、石纹和光柱）。
用法：package.py 输出目录 [blend|glb]      默认两个都出，约两分钟
      package.py 查 某.glb 输出.png        把 glb 读回空场景，数一遍，换上同一套灯从主镜头出一张"""
import faulthandler, math, os, sys; faulthandler.enable()
import bpy, numpy as np
import plan as p, kit as k, paint, stage_view as v, tone, view
NAME, KIND = '白玻璃温室', '暗'


def coll(name): c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c
def into(c, o): [q.objects.unlink(o) for q in list(o.users_collection)]; c.objects.link(o)


def follow(a, b):
    """a 跟着 b 动，摆放不变。"""
    m = a.matrix_world.copy(); a.parent = b; a.matrix_parent_inverse = b.matrix_world.inverted(); a.matrix_world = m


def scene(plain=False):
    """整间摆好：每组一个集合，灯、镜头各一个集合，比大小的人收在一个关着的集合里。"""
    s = v.reset(); s.cycles.max_bounces = 5; s.cycles.diffuse_bounces = 3; s.cycles.glossy_bounces = 2; s.cycles.transparent_max_bounces = 24; s.cycles.use_adaptive_sampling = True; ma = paint.materials(plain); P = tone.load()
    if plain: P = {n: q for n, q in P.items() if q.group != '光柱'}
    out = paint.place(P, ma, ease=paint.LIGHT[KIND]['ease']); bpy.context.view_layer.update()
    for n in ('吊灯_琉璃', '吊灯_火'): [follow(a, b) for a, b in zip(out[n], out['吊灯_铁'])]                       # 琉璃和火跟着灯晃
    if plain: return s, ma
    had = set(bpy.data.objects); paint.lights(KIND); paint.candles(P); c = coll('灯'); [into(c, o) for o in set(bpy.data.objects) - had]; c = coll('镜头')
    for n, f in view.CAMERA.items(): o = f(); o.name = o.data.name = '镜头_' + n; into(c, o)
    import figures; me = k.to_mesh('主角_比大小', figures.hero(0), 60); me.materials.append(ma['主角']); o = bpy.data.objects.new('主角_比大小', me); o.location = (-2.2, 0, 0); c = coll('比大小（不是资产）'); c.objects.link(o); c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True
    paint.fog(KIND); s.camera = bpy.data.objects['镜头_正']; s.render.resolution_x, s.render.resolution_y = 1344, 768; s.cycles.samples = 64; s.unit_settings.system = 'METRIC'; return s, ma


def blend(path): scene(); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def thin(me):
    """面太多的件抽掉一些：四万面以内不动，多出来的只留三分之一。远近都看不出差别，文件小一半。"""
    n = int(np.sum(loops(me) - 2)); r = (4e4 + (n - 4e4) / 3) / n
    if n <= 4e4: return n, n
    s = bpy.context.scene; o = bpy.data.objects.new('减面', me); s.collection.objects.link(o); m = o.modifiers.new('减面', 'DECIMATE'); m.ratio = r; g = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(o.evaluated_get(g), preserve_all_data_layers=True, depsgraph=g); bpy.data.objects.remove(o); name = me.name; new.validate(clean_customdata=False)      # 减面会留下几个缩成一条线的面，清掉
    for q in [q for q in s.objects if q.data == me]: q.data = new
    bpy.data.meshes.remove(me); new.name = name; return n, int(np.sum(loops(new) - 2))


def loops(me): c = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', c); return c


def glb(path):
    """石纹和霜花出不去，用只有底色乘顶点色的材质，名字不变。"""
    scene(plain=True); n = np.array([thin(me) for me in list(bpy.data.meshes)]).sum(0); print('三角面（重复的件只算一份）', *n, flush=True)
    for me in bpy.data.meshes:
        a = me.color_attributes.get('tone')
        if not a: continue
        me.color_attributes.active_color = a; me.color_attributes.render_color_index = me.color_attributes.active_color_index
        if me.materials[0].name == '玻璃': c = np.empty(4 * len(a.data), np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4); c[:, 3] = np.clip(.45 + .55 * c[:, 0] / k.TONE_K, 0, 1); c[:, :3] = k.TONE_K; a.data.foreach_set('color', c.ravel())      # 琉璃的厚薄改存在透明度里
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False, export_apply=False, export_texcoords=False, export_tangents=False, export_animations=False, export_skins=False, export_morph=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_cameras=False, export_lights=False)


def check(path, png):
    s = v.reset(); bpy.ops.import_scene.gltf(filepath=path); O = [o for o in bpy.data.objects if o.type == 'MESH']; n = sum(len(d.vertices) for d in {o.data.name: o.data for o in O}.values()); print('读回', len(O), '件', n, '点', len({m.name for m in bpy.data.materials}), '种材质', '有深浅的', sum(1 for o in O if o.data.color_attributes), '件')
    for q in ('吊灯_铁_1', '吊灯_火_1', '百合_右_01', '银线_1', '烛焰_1'): o = bpy.data.objects.get(q); print(q, tuple(round(x, 2) for x in o.matrix_world.translation) if o else '没有', '跟着', o.parent.name if o and o.parent else '自己')
    paint.lights(KIND); v.shot(png, view.main_cam(), 1008, 576, 8)


if __name__ == '__main__':
    if sys.argv[1] == '查': check(*sys.argv[2:4]); sys.exit()
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); what = sys.argv[2] if len(sys.argv) > 2 else ''
    for n, f in (('blend', blend), ('glb', glb)):
        if what in ('', n): f(f'{d}/{NAME}.{n}'); print(f'{NAME}.{n}', round(os.path.getsize(f'{d}/{NAME}.{n}') / 1e6, 1), 'MB', flush=True)
