"""打包成 .blend。
用法：package.py 存 路径.blend      整场，材质、灯、雾、镜头都在，打开就能看
      package.py 烘 路径.blend      给 arena_lite_twin 烘光用的：地面只留底色和花纹，不带反光（倒影在游戏里由另一个镜头现画）；镜像的、重复的件各自落成一份
      package.py 人 路径.glb        比大小的主角，给 Godot 试看用"""
import pickle, sys
import bpy, numpy as np
import plan as p, scene, stage_view as v, tone
NAME = '白蜡双拱大殿'


def coll(name): c = bpy.data.collections.get(name) or bpy.data.collections.new(name); c.name in bpy.context.scene.collection.children or bpy.context.scene.collection.children.link(c); return c
def into(c, o): s = bpy.context.scene.collection; o.name in s.objects and s.objects.unlink(o); c.objects.link(o)


def sort(P):
    """每组一个集合，灯、镜头各一个。"""
    N = sorted(P, key=len, reverse=True)
    for o in list(bpy.context.scene.collection.objects): into(coll('灯' if o.type == 'LIGHT' else '镜头' if o.type == 'CAMERA' else P[next(n for n in N if o.name.startswith(n + '_'))].group), o)


def marks():
    """人能走到哪、镜头能挪到哪，存成四个空物体：进引擎照它们的位置放边界、限镜头。"""
    for n, at in (('走到头_左', (-p.WALK, 0, 0)), ('走到头_右', (p.WALK, 0, 0)), ('镜头最左', p.CAM - [p.PAN, 0, 0]), ('镜头最右', p.CAM + [p.PAN, 0, 0])): o = bpy.data.objects.new(n, None); o.empty_display_type = 'ARROWS'; o.location = at; coll('走的范围（不是资产）').objects.link(o)


def cameras():
    c = {}
    for n, q in (('正', 0), ('左', -1), ('右', 1)): o = c[n] = scene.camera(q * p.PAN); o.name = o.data.name = '镜头_' + n
    bpy.context.scene.camera = c['正']; return c['正']


def matte(ma):
    """去掉反光，只剩底色。"""
    b = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    for n in ('Coat Weight', 'Specular IOR Level'): [ma.node_tree.links.remove(l) for l in b.inputs[n].links]; b.inputs[n].default_value = 0


def settle():
    """每件把位置、朝向落进自己的网格里，镜像的把面翻回来；共用一份网格的拆开。"""
    from mathutils import Matrix
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        M = o.matrix_world.copy()
        if o.data.users > 1: o.data = o.data.copy()
        if M != Matrix.Identity(4):
            o.data.transform(M); o.matrix_world = Matrix.Identity(4)
            if M.determinant() < 0: o.data.flip_normals()


def floor(ma, h=.5):
    """地面拆成两件：镜头从最左滑到最右看得见的那一片（地_地），和压在蜡底下、背后的（藏着的地_地）。烘图只给看得见的那片留地方。"""
    import check
    from scipy.ndimage import binary_dilation
    x, y = np.arange(-46, 46.01, h), np.arange(-5, 48.01, h); X, Y = np.meshgrid(x, y); C = np.stack([X, Y, 0 * X + .004], -1).reshape(-1, 3); S = check.scene()[1]; see = np.zeros(len(C), bool)
    for dx in np.linspace(-p.PAN, p.PAN, 7):
        E = p.CAM + [dx, 0, 0]; D = C - E; d = np.linalg.norm(D, axis=1); u = p.px(C - [dx, 0, 0]); on = (np.abs(u[:, 0] - p.W / 2) < p.W / 2 + 60) & (u[:, 1] < p.H + 90) & (D[:, 1] > 0); ix = np.flatnonzero(on & ~see); t = S.run(np.broadcast_to(E, (len(ix), 3)).astype(np.float32).copy(), (D[ix] / d[ix, None]).astype(np.float32), query='DISTANCE'); see[ix[t > d[ix] - .02 - .002 * d[ix]]] = True
    see = binary_dilation(see.reshape(X.shape), np.ones((3, 3))); cell = see[1:, 1:] | see[:-1, 1:] | see[1:, :-1] | see[:-1, :-1]; far = np.r_[-62, x[1:-1], 62], np.r_[-16, y[1:-1], 50]; i = np.arange(X.size).reshape(X.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1); old = bpy.data.objects['地_地']
    cell[[0, -1]] &= True; X2, Y2 = np.meshgrid(*far); print('看得见的地', round(cell.sum() * h * h), '平方米')
    for name, m, V in (('地_地', cell, np.stack([X, Y, 0 * X], -1)), ('藏着的地_地', ~cell, np.stack([X2, Y2, 0 * X2], -1))):
        me = bpy.data.meshes.new(name); u, f = np.unique(q[m], return_inverse=True); me.from_pydata(V.reshape(-1, 3)[u].tolist(), [], f.reshape(-1, 4).tolist()); me.materials.append(ma['地'])
        if name == '地_地': old.data = me
        else: o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); [c.objects.link(o) for l in bpy.data.objects if l.type == 'LIGHT' for c in [l.light_linking.receiver_collection] if c and old.name in c.objects]


def save(path): s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = p.W, p.H; s.cycles.samples = 64; s.unit_settings.system = 'METRIC'; bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def whole(path):
    ma = scene.build(); cameras()
    for n, a in scene.VIEWS.items(): o = v.cam(*a); o.name = o.data.name = '镜头_' + n
    c = coll('比大小（不是资产）'); into(c, scene.person(ma)); c.hide_render = True; bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = True; sort(pickle.load(open(tone.OUT, 'rb'))); marks(); save(path)


def bare(path): ma = scene.build(fog=False); matte(ma['地']); settle(); floor(ma); cameras(); save(path)


def man(path):
    import figures, kit as k
    bpy.ops.wm.read_factory_settings(use_empty=True); me = k.to_mesh('主角_比大小', figures.hero(0), 60); bpy.context.scene.collection.objects.link(bpy.data.objects.new('主角_比大小', me)); bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_materials='NONE')


if __name__ == '__main__': {'存': whole, '烘': bare, '人': man}[sys.argv[1]](sys.argv[2]); print('存好', sys.argv[2])
