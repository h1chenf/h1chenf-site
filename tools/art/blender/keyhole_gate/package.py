"""打包：钥匙孔巨门.blend（材质、灯、雾、镜头都在）和 钥匙孔巨门.glb（只有模型、底色、顶点色里的深浅，没有灯、石纹、光和雾）。
用法：package.py 输出目录 [blend|glb]      默认两个都出，约三分钟
      package.py 查 某.glb 输出.png        把 glb 读回空场景，数一遍，换上同一套灯从主镜头出一张"""
import faulthandler, os, pickle, sys; faulthandler.enable()
import bpy, numpy as np
import plan as p, kit as k, look, paint, scene, stage_view as v, tone
NAME = '钥匙孔巨门'


def coll(name): c = bpy.data.collections.get(name) or bpy.data.collections.new(name); c.name in bpy.context.scene.collection.children or bpy.context.scene.collection.children.link(c); return c
def into(c, o): s = bpy.context.scene.collection; o.name in s.objects and s.objects.unlink(o); c.objects.link(o)


def sort(P):
    """每组一个集合，灯、镜头各一个。"""
    N = sorted(P, key=len, reverse=True)
    for o in list(bpy.context.scene.collection.objects): into(coll('灯' if o.type == 'LIGHT' else '镜头' if o.type == 'CAMERA' else P[next(n for n in N if o.name.startswith(n + '_'))].group), o)


def marks():
    """人能走到哪、镜头能挪到哪，存成四个空物体：进引擎照它们的位置放边界、限镜头。"""
    for n, at in (('走到头_左', (-p.WALK, 0, 0)), ('走到头_右', (p.WALK, 0, 0)), ('镜头最左', p.CAM - [p.PAN, 0, 0]), ('镜头最右', p.CAM + [p.PAN, 0, 0])): o = bpy.data.objects.new(n, None); o.empty_display_type = 'ARROWS'; o.location = at; coll('走的范围（不是资产）').objects.link(o)


def follow(who, sec=4.65, fps=30):
    """跟着人走的镜头：时间轴从头拖到尾，人从左头跑到右头，镜头按比例从最左挪到最右。"""
    c = scene.camera(); c.name = c.data.name = '镜头_跟人走'; s = bpy.context.scene; s.render.fps = fps; s.frame_start, s.frame_end = 1, int(sec * fps) + 1
    for o, x in ((c, p.PAN), (who, p.WALK)):
        for f, q in ((s.frame_start, -1), (s.frame_end, 1)): o.location.x = q * x; o.keyframe_insert('location', index=0, frame=f)
        act = o.animation_data.action; [setattr(k_, 'interpolation', 'LINEAR') for f in (act.fcurves if hasattr(act, 'fcurves') else act.layers[0].strips[0].channelbags[0].fcurves) for k_ in f.keyframe_points]
    s.frame_set((s.frame_start + s.frame_end) // 2)


def blend(path):
    ma = scene.build(); s = bpy.context.scene; cam = scene.camera(); cam.name = cam.data.name = '镜头_正'
    for n, a in scene.VIEWS.items(): o = v.cam(*a); o.name = o.data.name = '镜头_' + n
    for n, q in (('左头', -1), ('右头', 1)): o = scene.camera(q * p.PAN); o.name = o.data.name = '镜头_' + n
    o = scene.person(ma); o.name = o.data.name = '主角_比大小'; bpy.context.scene.collection.objects.unlink(o); follow(o); sort(pickle.load(open(tone.OUT, 'rb'))); marks(); c = coll('比大小（不是资产）'); into(c, o); c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True
    s.camera = cam; s.render.resolution_x, s.render.resolution_y = p.W, p.H; s.cycles.samples = 64; s.unit_settings.system = 'METRIC'; bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def loops(me): c = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', c); return c


def thin(me):
    """面太多的件抽掉一些：四万面以内不动，多出来的只留三分之一。远近都看不出差别，文件小一半。"""
    n = int(np.sum(loops(me) - 2)); r = (4e4 + (n - 4e4) / 3) / max(n, 1)
    if n <= 4e4: return n, n
    s = bpy.context.scene; o = bpy.data.objects.new('减面', me); s.collection.objects.link(o); m = o.modifiers.new('减面', 'DECIMATE'); m.ratio = r; g = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(o.evaluated_get(g), preserve_all_data_layers=True, depsgraph=g); bpy.data.objects.remove(o); name = me.name; new.validate(clean_customdata=False)      # 减面会留下几个缩成一条线的面，清掉
    for q in [q for q in s.objects if q.data == me]: q.data = new
    bpy.data.meshes.remove(me); new.name = name; return n, int(np.sum(loops(new) - 2))


def glb(path):
    """石纹和霜花出不去，用只有底色乘顶点色的材质，名字不变。一片片的光和雾不带，进引擎再打。"""
    v.reset(); P = {n: q for n, q in pickle.load(open(tone.OUT, 'rb')).items() if q.group != '光'}; scene.place(P, paint.materials(plain=True)); marks(); n = np.array([thin(me) for me in list(bpy.data.meshes)]).sum(0); print('三角面（重复的件只算一份）', *n, flush=True)
    for me in bpy.data.meshes:
        a = me.color_attributes.get('tone')
        if a: me.color_attributes.active_color = a; me.color_attributes.render_color_index = me.color_attributes.active_color_index
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False, export_apply=False, export_texcoords=False, export_tangents=False, export_animations=False, export_skins=False, export_morph=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_cameras=False, export_lights=False)


def check(path, png):
    v.reset(); bpy.ops.import_scene.gltf(filepath=path); O = [o for o in bpy.data.objects if o.type == 'MESH']; W = np.vstack([np.array([o.matrix_world @ q for q in map(k_vec, o.bound_box)]) for o in O]); print('读回', len(O), '件', sum(len(d.vertices) for d in {o.data.name: o.data for o in O}.values()), '点', len({m.name for m in bpy.data.materials}), '种材质，有深浅的', sum(1 for o in O if o.data.color_attributes), '件，从', W.min(0).round(1), '到', W.max(0).round(1), flush=True)
    paint.lights(fires=np.vstack([q.fires for q in pickle.load(open(tone.OUT, 'rb')).values() if len(getattr(q, 'fires', ()))])); v.shot(png, scene.camera(), 1008, 576, 8)


def k_vec(q):
    from mathutils import Vector
    return Vector(q)


if __name__ == '__main__':
    if sys.argv[1] == '查': check(*sys.argv[2:4]); sys.exit()
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); what = sys.argv[2] if len(sys.argv) > 2 else ''
    for n, f in (('blend', blend), ('glb', glb)):
        if what in ('', n): f(f'{d}/{NAME}.{n}'); print(f'{NAME}.{n}', round(os.path.getsize(f'{d}/{NAME}.{n}') / 1e6, 1), 'MB', flush=True)
