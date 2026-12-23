"""打包：裁缝的戏台.blend（材质、灯、雾、八个镜头都在）和 裁缝的戏台.glb（只有模型、底色、大理石那张图、顶点色里的深浅，没有灯、雾和别的花纹）。
用法：package.py 输出目录 [blend|glb]      默认两个都出，约一分钟
      package.py 查 某.glb 输出.png        把 glb 读回空场景，数一遍，换上同一套灯从主镜头出一张"""
import os, sys, bpy
import build, figures, look, preview, stage_view as v
NAME = '裁缝的戏台'
CHILD = {'音筒': '八音盒', '弦轮': '八音盒', '油灯': '裁衣台_台子', '剪子': '裁衣台_台子', **{f'裁衣台_{n}': '裁衣台_台子' for n in ('铜件', '线轴木头', '黑线', '白线', '针插', '针', '软尺', '没裁完的裙片', '线头')}}      # 谁跟着谁动


def coll(name): c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c
def into(c, o): [q.objects.unlink(o) for q in list(o.users_collection)]; c.objects.link(o)


def scene():
    """整台摆好：每组一个集合，镜头、灯各一个集合，比大小的人收在一个关着的集合里。"""
    s = v.reset(); ma = look.materials(); out = build.place(build.parts(), ma)
    for a, b in CHILD.items(): o, p = out[a], out[b]; bpy.context.view_layer.update(); m = o.matrix_world.copy(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); o.matrix_world = m
    had = set(bpy.data.objects); look.lights(); c = coll('灯'); [into(c, o) for o in set(bpy.data.objects) - had]; look.fog(glow=True); c = coll('镜头')
    for n, f in preview.CAMERA.items(): o = f(); o.name = o.data.name = '镜头_' + n; into(c, o)
    if figures.ready(): had = set(bpy.data.objects); figures.place(); c = coll('比大小（不是资产）'); [into(c, o) for o in set(bpy.data.objects) - had]; c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True
    s.camera = bpy.data.objects['镜头_正']; s.render.resolution_x, s.render.resolution_y = 1344, 768; s.cycles.samples = 64; s.unit_settings.system = 'METRIC'; return out


def blend(path): bpy.ops.file.pack_all(); [bpy.data.orphans_purge(do_recursive=True) for _ in (0,)]; bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def glb(path):
    """花纹出不去，换成只有底色乘顶点色的材质，名字不变。大理石的石纹是一张图，带得出去；雾片是给镜头看的，不带。"""
    for m in bpy.data.materials: m.name = m.name + '_花纹'
    plain = look.materials(plain=True)
    for me in bpy.data.meshes:
        for i, m in enumerate(me.materials):
            n = m.name.replace('_花纹', '') if m else ''
            if n in plain: me.materials[i] = plain[n]
        a = me.color_attributes.get('tone')
        if a: me.color_attributes.active_color = a; me.color_attributes.render_color_index = me.color_attributes.active_color_index
    bpy.ops.object.select_all(action='DESELECT'); keep = {o for c in bpy.context.scene.collection.children if c.name not in ('灯', '镜头', '雾') and not c.name.startswith('比大小') for o in c.objects}
    for o in keep: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_texcoords=True, export_tangents=False, export_animations=False, export_skins=False, export_morph=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_cameras=False, export_lights=False)


def check(path, png):
    v.reset(); bpy.ops.import_scene.gltf(filepath=path); O = [o for o in bpy.data.objects if o.type == 'MESH']; n = sum(len(o.data.vertices) for o in {o.data.name: o for o in O}.values()); print('读回', len(O), '件', n, '点', len({m.name for m in bpy.data.materials}), '种材质', '有深浅的', sum(1 for o in O if o.data.color_attributes), '件')
    for q in ('侧门扇_左里', '大窗门扇_右', '裙子_A', '弦轮', '油灯', '剪子'): o = bpy.data.objects.get(q); print(q, tuple(round(x, 2) for x in o.matrix_world.translation) if o else '没有', '跟着', o.parent.name if o and o.parent else '自己')
    look.lights(); look.fog(glow=True); v.shot(png, v.main_cam(), 1008, 576, 8)


if __name__ == '__main__':
    if sys.argv[1] == '查': check(*sys.argv[2:4]); sys.exit()
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); what = sys.argv[2] if len(sys.argv) > 2 else ''; scene()
    for n, f in (('blend', blend), ('glb', glb)):
        if what in ('', n): f(f'{d}/{NAME}.{n}'); print(f'{NAME}.{n}', round(os.path.getsize(f'{d}/{NAME}.{n}') / 1e6, 1), 'MB', flush=True)
