"""打包：灰海裂壳.blend（材质、灯、天、雾、镜头都在，贴图包在里头）和 灰海裂壳.glb（模型、贴图、顶点色，没有灯、天和雾）。
用法：package.py 出 目录 [blend|glb]                                       不写就两个都出
      package.py 渲 某.blend 镜头 输出.png [宽=1344] [采样=48] [人=0] [裁=左,上,右,下]     从打好的包里出图，发给用户的图都这么出；人=0 是没有人
      package.py 查 某.glb 输出.png                                       读回空场景，数一遍，打上同一套灯出一张"""
import math, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', 'tailor_stage'))
import bpy
import kit as k, plan as p
W, NAME = p.WORK, '灰海裂壳'
GROUPS = {'大壳': ('大壳', '缝线', '断线头', '壳里的线', '珠针'), '小凳和线轴（不要就删）': ('小凳和线轴',), '灰海': ('灰海', '灰地'), '壳脚和近处': ('焦', '碎碴', '壳片', '灰壳板', '小针', '余烬'), '远处': ('灰山', '巨针', '针线', '孤门', '蜃楼'), '火、烟、灰、雾': ('火舌', '烟', '飘灰', '雾片')}
CAMS = {'主': '正', '壳脚下仰看': '2,17,1.7,14,40,12.5,20', '从壳里往外看': '12.0,42.5,2.3,1.6,0,3.4,22', '斜上方': '-17,-15,14,10.5,32,3.2,22', '近看_洞口': '8.2,24.6,1.7,11.5,36,2.6,26', '近看_缝线': '13,22.5,7,15.4,31.5,7.2,35', '近看_断口': '31,24,20,22.5,37,20,35', '近看_壳脚': '15,23.5,1.5,20,31,1.6,30', '近看_小凳': '11.5,36.5,2.2,7.6,31,1.6,28'}


def put(c, objs): [(([q.objects.unlink(o) for q in list(o.users_collection) if not q.name.startswith('只照')]), c.objects.link(o)) for o in objs]
def blend(path):
    import view, figures
    s = view.scene(); new = lambda n: (c := bpy.data.collections.new(n), s.collection.children.link(c))[0]; M = [o for o in s.collection.objects if o.type == 'MESH']
    for n, pre in GROUPS.items(): put(new(n), [o for o in M if o.name.startswith(pre)])
    put(new('灯'), [o for o in s.collection.objects if o.type == 'LIGHT']); c = new('镜头')
    for n, q in CAMS.items(): o = view.camera(q); o.name = o.data.name = '镜头_' + n; put(c, [o])
    c = new('比大小（不是资产）')
    for n, x, face, ma in (('主角_比大小', -2.3, 1, '主角'), ('对手_占位', 2.6, -1, '白瓷人')): put(c, [view.v.obj(n, figures.hero(x, face=face), bpy.data.materials[ma])])
    c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True; left = [o.name for o in s.collection.objects]; assert not left, left
    s.camera = bpy.data.objects['镜头_主']; view.setup(1344, 48); s.unit_settings.system = 'METRIC'; s.render.filepath = '//'
    for a in (a for sc in bpy.data.screens for a in sc.areas if a.type == 'VIEW_3D'): q = a.spaces[0]; q.region_3d.view_perspective = 'CAMERA'; q.clip_end = 5000          # 打开就是主镜头
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def shot(f, cam, png, w=1344, spp=48, man=0, crop=None):
    bpy.ops.wm.open_mainfile(filepath=f); import view; s = bpy.context.scene; s.camera = bpy.data.objects['镜头_' + cam]; c = bpy.data.collections['比大小（不是资产）']; c.hide_render = not man; bpy.data.objects['对手_占位'].hide_render = man < 2; view.render(png, w, spp, crop)


# ---------- glb ----------
def maps():
    """起伏变成法线图；粗糙度挪到绿格子里。都存成 JPG，省显存也省地方。返回放在哪儿。"""
    import ash, husk, land, skin
    from PIL import Image
    from scipy.ndimage import zoom
    Image.MAX_IMAGE_PIXELS = None; jpg = lambda a, f: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{W}/glb_{f}.jpg', quality=92, subsampling=0); up = lambda f: np.asarray(Image.open(f'{W}/{f}.png')).astype(np.float32)[::-1]
    def nor(h, ds, dt, f): x, y = -np.gradient(h, axis=1) / ds, -np.gradient(h, axis=0) / dt; n = np.stack([x, y, np.ones_like(x)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); jpg(n[::-1] * .5 + .5, f)
    h = up('壳_起伏') / 65535 * (skin.HI - skin.LO) + skin.LO; H, w = h.shape; z = husk.Z0 + (np.arange(H) + .5) / H * (husk.TOP + .3 - husk.Z0); cx, _, a, b = (np.interp(z, husk.ZS, husk.PROF[:, i]) for i in range(4)); dz = z[1] - z[0]; nor(h, np.maximum(2 * np.pi * np.sqrt((a * a + b * b) / 2) / w, .002)[:, None], dz * np.sqrt(1 + np.gradient(a, z) ** 2)[:, None], '壳_法线'); Image.open(f'{W}/壳_颜色.png').save(f'{W}/glb_壳_颜色.jpg', quality=92, subsampling=0)
    for n, deep in (('近', .6), ('远', .3)):
        x0, x1, y0, y1, u = ash.BOX[n]; h = (up(f'灰海{n}_起伏') / 65535 - .5) * .12 * deep; H, w = h.shape; X, Y = np.meshgrid(np.linspace(x0, x1, w // 4), np.linspace(y0, y1, H // 4)); wet = p.ss(.15, .55, land.wet(X, Y)); wet = zoom(wet, (H / wet.shape[0], w / wet.shape[1]), order=1); nor(h * (1 - wet), u, u, f'灰海{n}_法线'); r = np.maximum(up(f'灰海{n}_粗糙') / 255, wet); jpg(np.stack([np.ones_like(r), r, 0 * r], -1)[::-1], f'灰海{n}_粗糙')
        if n == '近': Image.open(f'{W}/灰海近_颜色.png').save(f'{W}/glb_灰海近_颜色.jpg', quality=92, subsampling=0)
def bake(objs, kind, spp):
    """把材质算出来的底色（DIFFUSE）或者缝里有多暗（AO）烘到每个点上，返回 {件名: 每点的颜色}。
    先并成一件一次烘完，再按点拆回去；一件件烘的话，每件都要把整个场景重搭一遍。"""
    s = bpy.context.scene; s.cycles.samples = spp; bpy.ops.object.select_all(action='DESELECT'); D = []
    for i, o in enumerate(objs):
        q = o.copy(); q.data = o.data.copy(); s.collection.objects.link(q); q.select_set(True); D.append(q); n = len(q.data.vertices)
        for a, v in (('件', np.full(n, i, np.int32)), ('点', np.arange(n, dtype=np.int32))): q.data.attributes.new(a, 'INT', 'POINT').data.foreach_set('value', v)
    q = D[0]; bpy.context.view_layer.objects.active = q; bpy.ops.object.join(); me = q.data; c = me.color_attributes.new('烘', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = c; alone(q, lambda: bpy.ops.object.bake(type=kind, **(dict(pass_filter={'COLOR'}) if kind == 'DIFFUSE' else {}), target='VERTEX_COLORS'))
    n = len(me.vertices); C, a, b = np.empty(4 * n, np.float32), np.empty(n, np.int32), np.empty(n, np.int32); me.color_attributes['烘'].data.foreach_get('color', C); me.attributes['件'].data.foreach_get('value', a); me.attributes['点'].data.foreach_get('value', b); out = {}
    for i, o in enumerate(objs): m = a == i; v = np.empty((len(o.data.vertices), 3), np.float32); assert m.sum() == len(v), o.name; v[b[m]] = C.reshape(-1, 4)[m, :3]; out[o.name] = v
    bpy.data.objects.remove(q); bpy.data.meshes.remove(me); return out
def alone(o, f):
    """只留这一件，别的都先藏起来，做完再放回来。"""
    H = [q for q in bpy.data.objects if q != o and q.type == 'MESH' and not q.hide_render]
    for q in H: q.hide_render = True
    f()
    for q in H: q.hide_render = False
def flatuv(o, box): me = o.data; vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(3 * len(me.vertices), np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); x0, x1, y0, y1, _ = box; me.uv_layers.new(name='uv').data.foreach_set('uv', ((co[vi, :2] - [x0, y0]) / [x1 - x0, y1 - y0]).astype(np.float32).ravel())
def simple(n, tex=None, rough=.8, metal=0.0, emit=None, power=0.0, alpha=False, ext='REPEAT'):
    """给 glb 用的材质：只有贴图、粗糙、发光，别的软件都认。"""
    from nodes import Nodes
    q = Nodes(bpy.data.materials.new(n)); q.set(Base_Color=(1, 1, 1, 1), Roughness=rough, Metallic=metal); im = lambda f, cs: q.image(f'{W}/{f}', cs, None, ext)
    if alpha: q.set(Base_Color=(0, 0, 0, 1)); im(tex, 'sRGB'); q.set(Alpha=q.N[-1].outputs['Alpha']); q.ma.surface_render_method = 'BLENDED'
    elif tex:
        q.set(Base_Color=im(f'glb_{tex}_颜色.jpg', 'sRGB')); q.set(Normal=q.new('ShaderNodeNormalMap', Color=im(f'glb_{tex}_法线.jpg', 'Non-Color')))
        if tex != '壳': q.set(Roughness=q.new('ShaderNodeSeparateColor', 1, Color=im(f'glb_{tex}_粗糙.jpg', 'Non-Color')))
    if emit: q.set(Emission_Color=(*emit, 1), Emission_Strength=power)
    return q.ma


def glb(path):
    import ash, paint, view
    t = time.time(); say = lambda *a: print(*a, round(time.time() - t, 1), 's', flush=True); maps(); say('法线图'); s = view.scene(); g = bpy.data.node_groups['雾']; o_ = next(n for n in g.nodes if n.type == 'GROUP_OUTPUT'); i_ = next(n for n in g.nodes if n.type == 'GROUP_INPUT'); g.links.new(i_.outputs[0], o_.inputs[0])          # 烘的时候不要雾
    O = bpy.data.objects; O['飘灰'].data.materials[0] = paint.flat('落灰', 8.7, paint.WARM, .9, lo=1, hi=1).ma          # 场景里它自己发亮（太小，算光会花），进游戏还是照普通东西受光
    bpy.data.objects.remove(O['大壳']); bpy.data.objects.remove(O['雾片']); ma = bpy.data.materials['瓷']; view.husk_obj(ma, '大壳_外皮', lambda d, h: d < .10); view.husk_obj(ma, '大壳_里子和断口', lambda d, h: (d >= .10) & (h < .5)); view.husk_obj(ma, '大壳_阴燃的断口', lambda d, h: (d >= .10) & (h >= .5))
    M = [o for o in O if o.type == 'MESH']; card = [o for o in M if o.name.startswith(('火舌', '烟'))]; fire = [O['余烬'], O['大壳_阴燃的断口']]; tex = {'大壳_外皮': '壳', '灰海近': '灰海近', '灰海远': '灰海远', '灰地_边': '灰海远'}; solid = [o for o in M if o not in card and o not in fire]; own = [o for o in solid if o.name not in tex]
    im = bpy.data.images.new('灰海远', *bpy.data.images['灰海远_颜色.png'].size); far = O['灰海远']; flatuv(far, ash.BOX['远']); nt = far.data.materials[0].node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; nt.nodes.active = n; bpy.ops.object.select_all(action='DESELECT'); far.select_set(True); bpy.context.view_layer.objects.active = far; s.cycles.samples = 4; alone(far, lambda: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='IMAGE_TEXTURES', margin=4)); im.filepath_raw = f'{W}/glb_灰海远_颜色.jpg'; im.file_format = 'JPEG'; s.render.image_settings.quality = 92; im.save(); say('灰海连着灰丘的颜色')          # 灰丘的颜色一起烘进去
    base = bake(own, 'DIFFUSE', 4); say('底色'); s.world.light_settings.distance = 3.0; dark = bake(solid, 'AO', 24); say('缝里压暗')
    for o in solid:
        d = .42 + .58 * dark[o.name][:, :1] ** .8; c = base[o.name] if o in own else 1.0
        if o.name == '灰地_边': v = np.empty(3 * len(o.data.vertices), np.float32); o.data.vertices.foreach_get('co', v); c = 1 - .80 * p.ss(-7.7, -11.2, v.reshape(-1, 3)[:, 1:2])
        a = np.concatenate([np.broadcast_to(d * c, (len(d), 3)), np.ones((len(d), 1))], 1).astype(np.float32); [o.data.color_attributes.remove(q) for q in list(o.data.color_attributes)]; q = o.data.color_attributes.new('颜色', 'BYTE_COLOR', 'POINT'); q.data.foreach_set('color', a.ravel()); o.data.color_attributes.active_color = q; o.data.color_attributes.render_color_index = 0
    B = {'壳': simple('瓷', '壳', .42), '灰海近': simple('灰海近', '灰海近'), '灰海远': simple('灰海远', '灰海远'), '边': simple('灰海边', '灰海远', ext='MIRROR'), '里': simple('瓷里', rough=.85)}; flatuv(O['灰海近'], ash.BOX['近']); flatuv(O['灰地_边'], ash.BOX['远'])
    for o in solid:
        n = o.data.materials[0].name; o.data.materials[0] = B['边'] if o.name == '灰地_边' else B[tex[o.name]] if o.name in tex else B['里'] if o.name.startswith('大壳') else B.setdefault(n, simple(n + '_', rough=paint.MATS[n][2], metal=paint.MATS[n][3])) if n in paint.MATS else B.setdefault(n, simple(n + '_', rough=.5))
    f = {'余烬': simple('余烬_', emit=(1.0, .70, .40), power=1.7), '火舌': simple('火舌_', '火舌.png', emit=(1.0, .84, .60), power=2.6, alpha=True), '烟': simple('烟_', '烟.png', emit=(.72, .70, .67), power=.55, alpha=True), '断': simple('阴燃', emit=(1.0, .74, .44), power=1.2)}
    for o in card + fire: o.data.materials[0] = f['断' if o.name.startswith('大壳') else o.name.split('_')[0]]; [o.data.color_attributes.remove(q) for q in list(o.data.color_attributes)]
    for m in list(bpy.data.meshes): m.name = next((o.name for o in O if o.data == m), m.name); [m.attributes.remove(m.attributes[a]) for a in ('皮下', '烧', '多高', 'tone') if a in m.attributes]
    for q in B.values():
        if q.name.endswith('_'): q.name = q.name[:-1] + '（顶点色）'
    bpy.ops.object.select_all(action='SELECT'); [O.remove(o) for o in list(O) if o.type != 'MESH']; bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False, export_animations=False, export_skins=False, export_morph=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_cameras=False, export_lights=False, export_image_format='AUTO'); say('存好')
def check(path, png):
    import view, air
    s = view.v.reset(); air.groups(); bpy.ops.import_scene.gltf(filepath=path); O = [o for o in bpy.data.objects if o.type == 'MESH']; n = sum(sum(len(q.vertices) - 2 for q in o.data.polygons) for o in O); print('读回', len(O), '件', n, '个三角', len({m.name for o in O for m in o.data.materials}), '种材质', len([i for i in bpy.data.images if i.size[0]]), '张贴图', '有顶点色的', sum(1 for o in O if o.data.color_attributes), '件'); print('贴图', {i.name: tuple(i.size) for i in bpy.data.images if i.size[0]}); view.lights(); air.glow(); view.camera('正'); view.render(png, 1344, 12)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if '=' not in x]; o = dict(x.split('=') for x in sys.argv[1:] if '=' in x)
    if a[0] == '查': check(*a[1:3])
    elif a[0] == '渲': shot(*a[1:4], int(o.get('宽', 1344)), int(o.get('采样', 48)), int(o.get('人', 0)), [float(x) for x in o['裁'].split(',')] if '裁' in o else None)
    else:
        d = a[1]; os.makedirs(d, exist_ok=True)
        for n, f in (('blend', blend), ('glb', glb)):
            if len(a) < 3 or a[2] == n: t = time.time(); f(f'{d}/{NAME}.{n}'); print(f'{NAME}.{n}', round(os.path.getsize(f'{d}/{NAME}.{n}') / 1e6, 1), 'MB', round(time.time() - t, 1), 's', flush=True)
