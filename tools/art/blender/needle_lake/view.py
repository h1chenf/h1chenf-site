"""把各件摆进 Blender，打灯，出图。
用法：view.py 存 路径.blend [无雾]          无雾：烘光用的，雾在游戏里现算，水底下看不见的面也去掉
      view.py 主角 路径.glb            比大小用的黑影子，给试看工程
      view.py 水雾                    俯拍一张水面雾的浓淡给游戏，存 WORK/水_雾.png
      view.py 名字 [宽=1344] [采样=32] [镜=正|x,y,z,看x,看y,看z,焦距] [裁=左,上,右,下] [人=X[,多高]]     存 WORK/t/名字.png
镜：正 = 用户那张图的镜头，也是游戏里的镜头。人=X：比大小的主角站在水面上哪儿。"""
import math, os, sys, time, numpy as np
import bpy
from mathutils import Vector
import plan as p, kit as k, air, paint
W = p.WORK
SOFT = {'白针', '大空壳_左', '大空壳_右', '小空壳', '岸'}          # 圆的；其余有棱有角


def mesh(n, V, F, C, N=None, smooth=True):
    me = bpy.data.meshes.new(n); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(3 * len(F)); me.polygons.add(len(F)); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 3); me.update(calc_edges=True); me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', C.astype(np.float32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    if N is not None: me.normals_split_custom_set_from_vertices(N)
    elif not smooth: me.set_sharp_from_angle(angle=math.radians(38))
    return me
def obj(n, me, ma): me.materials.append(ma); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
def lamp(kind, n, e, col, loc=(0, 0, 0), at=None, only=None, but=None, **a):
    l = bpy.data.lights.new(n, kind); l.energy, l.color = e, col; [setattr(l, q, x) for q, x in a.items()]; o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.visible_glossy = bool(only and only[0] in ('白针', '大空壳')); o.visible_camera = False
    if at is not None: o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only or but: c = bpy.data.collections.new('只照这些_' + n); [c.objects.link(x) for x in bpy.data.objects if x.type == 'MESH' and (x.name.startswith(only) if only else not x.name.startswith(but))]; o.light_linking.receiver_collection = c
    return o


CITY = ('旧城', '岸边碎块'); ROCK = ('穹顶', '石钟乳'); FAR = ('岩幕', '石柱', '岸'); NEAR = ('大空壳', '小空壳', '碎蜡礁')
def lights():
    """光都从针上来：针自己亮，照着湖心、两岸和空壳；针根四周的岩檐吃到一圈冷光；其余沉在黑里，但看得出形。"""
    w = bpy.context.scene.world; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.62, .80, 1.15, 1); b.inputs[1].default_value = .010
    cold, pale = (.62, .82, 1.0), (.94, .96, 1.0); mid = (0, p.NY, 11)
    # 白针：主光从左上前头斜着往下扫，一片片的肩头亮、底下黑；右边一盏弱的，背后两盏勾边，正前上方一小盏给湿亮的高光
    lamp('AREA', '针_主光', 4100, pale, (-13, 0, 31), (0, p.NY, 10), only=('白针',), size=2.5); lamp('AREA', '针_左前', 380, pale, (-13, 2, 6), (0, p.NY, 8), only=('白针',), size=3); lamp('AREA', '针_右', 760, (.92, .94, 1.0), (16, 9, 12), mid, only=('白针',), size=2.5); lamp('AREA', '针_湿光', 640, pale, (3, -8, 13), mid, only=('白针',), size=.6); lamp('AREA', '针_左后勾边', 5400, cold, (-16, 36, 15), (0, p.NY, 13), only=('白针',), size=5); lamp('AREA', '针_右后勾边', 5800, cold, (16, 37, 15), (0, p.NY, 13), only=('白针',), size=5)
    lamp('POINT', '针光_城', 33000, (.88, .95, 1.0), (0, 34, 13), only=CITY, shadow_soft_size=2.0); lamp('AREA', '城_正面微光', 3600, (.80, .92, 1.0), (0, -9, 20), (0, 101, 6), only=CITY, size=30); [lamp('POINT', '岸边微光_' + s, e, (1.0, .97, .92), (q * 24, 40, 5), only=CITY, shadow_soft_size=1.5) for q, s, e in ((-1, '左', 900), (1, '右', 1500))]; lamp('POINT', '针光_远处', 60000, cold, (0, 25, 12), only=FAR, shadow_soft_size=4)
    # 岩顶：只有针根两旁亮一小片，往外很快就黑；石钟乳另打一盏，暗着也看得出石头面
    rock = (.72, .87, 1.0); [lamp('POINT', '针根冷光_' + s, e, rock, (q * 8.0, 32.5, 25.2), only=ROCK[:1], shadow_soft_size=.9) for q, s, e in ((-1, '左', 1900), (1, '右', 2700))]; lamp('POINT', '洞顶微光', 1500, rock, (0, 26, 14), only=ROCK[:1], shadow_soft_size=3); lamp('POINT', '石钟乳微光', 12000, rock, (0, 22, 14), only=ROCK[1:], shadow_soft_size=3)
    for q, s in ((-1, '左'), (1, '右')): lamp('AREA', '空壳_主光_' + s, 1750, (.97, .98, 1.0), (q * 9, 4, 13), (q * 17, 13.1, 1.2), only=NEAR, size=2.5); lamp('POINT', '空壳_针光_' + s, 1300, pale, (q * 2, 18, 4), only=NEAR, shadow_soft_size=1)
def sheet(n, c, w, h, f, ma, nx=49, nz=49):
    """一张对着镜头的薄片：正中在 c，半宽 w、半高 h，f(u, v) 是浓淡。"""
    u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, nz)); X = np.stack([c[0] + u * w, 0 * u + c[1], c[2] + v * h], -1); g = k.grid(X); V, F, _ = g.tris(); o = obj(n, mesh(n, V, F, np.clip(f(u, v), 0, 1).ravel()), ma); o.visible_shadow = o.visible_diffuse = False; return o
def cards(M):
    """光晕：针尖一团、针身两侧一条、针根岩檐底下一片；薄雾：贴着水的几层。都对着镜头，边上化开。"""
    # 针尖的光晕和水面自己亮的那块用同一个式子（paint.glow），接缝看不出来；针身那条到水面之前就淡光了
    sheet('光晕_针尖', (.1, paint.GLOW, 2.2), 12, 2.5, lambda u, v: paint.glow(u * 12, 2.2 + v * 2.5), M['光晕'], 97, 41); sheet('光晕_针身', (0, p.NY + .7, 6.4), 5.5, 7.4, lambda u, v: .07 * np.exp(-(u / (.20 + .20 * (v + 1) / 2)) ** 2) * ss1(v) * k.ss(-.86, -.45, v), M['光晕'])
    sheet('光晕_针根', (0, 45, 31), 46, 16, lambda u, v: .060 * np.exp(-(u / .36) ** 2 - (v / .42) ** 2) * ss1(v) * ss1(u), M['冷晕'])
    for i, (y, w, h, a) in enumerate(((24, 44, 2.0, .24), (37, 60, 3.0, .26), (55, 84, 4.5, .28), (81, 110, 7, .30), (109, 120, 11, .34))): sheet(f'薄雾_{i + 1}', (0, y, h * .5 - .02), w, h * .52, lambda u, v, a=a, i=i, h=h: a * np.exp(-((v + 1) / 2) / .30) * k.ss(.02, .34, (v + 1) * h * .52) * k.ss(0, .3, 1 - v) * k.ss(0, .15, 1 - np.abs(u)) * (.75 + .5 * k.fbm(np.stack([u * 5 + 3 * i, v * 1.3, 0 * u + i], -1), 31 + i, 3)), M['薄雾'], 121, 25)
def ss1(v): return k.ss(0, .35, 1 - np.abs(v))


def scene(man=None, fog=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.view_settings.view_transform = 'Standard'; s.world = bpy.data.worlds.new('天'); M = paint.materials(fog)
    tone = dict(np.load(f'{W}/深浅.npz')) if os.path.exists(f'{W}/深浅.npz') else {}
    for f in ('针', '洞', '城', '壳'):
        for n, (V, F, C, N) in k.load(f'{W}/{f}.npz').items(): t = tone.get(n); fit = t is not None and len(t) == len(V); C = C * t if fit else C; fit or print(n, '没有深浅，先跑 tone.py', flush=True); F = F if fog else F[(V[F][..., 2] > -.03).any(1)]; obj(n, mesh(n, V, F, C, N, n in SOFT), M[paint.WHICH[n]])
    a = 260.0; V = np.array([(-a, -10, 0), (a, -10, 0), (a, 240, 0), (-a, 240, 0)], float); obj('湖面', mesh('湖面', V, np.array([(0, 1, 2), (0, 2, 3)]), np.ones(4)), M['湖面'])
    if man is not None: obj('主角_比大小', hero(man[0], z=man[1] if len(man) > 1 else 0), M['主角'])
    lights(); cards(M); return s
def hero(x, y=0.0, z=0.0, pose='ready', face=1):
    """比大小用的主角：站架的纯黑剪影，现成的模型和姿势（project-files 里），不进资产。"""
    Z = np.load(os.environ.get('HERO_POSES', '/mnt/project-files/art-tools/boss-tailor/绑骨_第1版/hero_poses.npz')); V = Z[pose].astype(float); V = np.c_[V[:, 0] * face + x, V[:, 1] + y, V[:, 2] - V[:, 2].min() + z]; F = Z['F'] if face > 0 else Z['F'][:, ::-1]; return mesh('主角_比大小', V, F.reshape(-1, F.shape[-1])[:, :3], np.ones(len(V)))
def camera(q, name='镜头'):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.clip_end = 1000
    if q == '正': c.lens = p.F / 1344 * 36; c.shift_y = (p.HY - 384) / 1344; o.location = (0, -p.D, p.HC); o.rotation_euler = (math.pi / 2, 0, 0)
    else: a = [float(x) for x in q.split(',')]; o.location = a[:3]; o.rotation_euler = (Vector(a[3:6]) - Vector(a[:3])).to_track_quat('-Z', 'Y').to_euler(); c.lens = (a[6] if len(a) > 6 else 800) / 1344 * 36
    bpy.context.scene.camera = o; air.eye(o.location); return o
def save(path, fog=True):
    """存一份 .blend：镜头摆好，湖面、光晕、雾单独放一个集合。fog=False 是烘光用的那份。"""
    scene(None, fog); keep = bpy.data.collections.new('不烘'); bpy.context.scene.collection.children.link(keep); top = bpy.context.scene.collection
    for o in list(top.objects):
        if o.name.startswith(('湖面', '光晕', '薄雾', '主角')): keep.objects.link(o); top.objects.unlink(o)
    camera('正', '镜头_正'); r = bpy.context.scene.render; r.resolution_x, r.resolution_y = 1344, 768; bpy.context.scene.cycles.samples = 32; bpy.ops.wm.save_as_mainfile(filepath=path, compress=True); print('存', path)
def haze_map(n=2048):
    """正上方往下看水面那层雾，范围和 水_线.png 一样。"""
    import water
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 4; s.view_settings.view_transform = 'Raw'; h = water.SIZE / 2; c = (water.X0 + h, water.Y0 + h); obj('水雾', mesh('水雾', np.array([(c[0] + a * h, c[1] + b * h, 0) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float), np.array([(0, 1, 2), (0, 2, 3)]), np.ones(4)), paint.haze_map())
    k_ = bpy.data.cameras.new('俯'); o = bpy.data.objects.new('俯', k_); s.collection.objects.link(o); k_.type, k_.ortho_scale = 'ORTHO', water.SIZE; o.location = (*c, 20); s.camera = o; r = s.render; r.resolution_x = r.resolution_y = n; r.image_settings.file_format, r.image_settings.color_depth = 'PNG', '16'; r.filepath = f'{W}/水_雾.png'; bpy.ops.render.render(write_still=True); print('存', r.filepath)
def render(f, w=1344, spp=32, crop=None):
    s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y = w, round(w * 768 / 1344); c = s.cycles; c.samples = spp; c.use_denoising = True; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.sample_clamp_indirect = 3; c.transparent_max_bounces = c.min_transparent_bounces = 16; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; r.filepath = f; r.use_border = r.use_crop_to_border = bool(crop)
    if crop: x0, y0, x1, y1 = crop; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 1344, x1 / 1344, 1 - y1 / 768, 1 - y0 / 768
    t = time.time(); bpy.ops.render.render(write_still=True); print('渲', f, round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == '水雾': haze_map(); sys.exit()
    if sys.argv[1] == '主角': bpy.ops.wm.read_factory_settings(use_empty=True); obj('主角_比大小', hero(0), bpy.data.materials.new('主角')); bpy.ops.export_scene.gltf(filepath=sys.argv[2], export_format='GLB'); sys.exit()
    if sys.argv[1] == '存': save(sys.argv[2], '无雾' not in sys.argv); sys.exit()
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); os.makedirs(f'{W}/t', exist_ok=True); t = time.time(); scene([float(x) for x in o['人'].split(',')] if '人' in o else None); camera(o.get('镜', '正')); print('摆好', round(time.time() - t, 1), 's', flush=True); render(f'{W}/t/{sys.argv[1]}.png', int(o.get('宽', 1344)), int(o.get('采样', 32)), [float(x) for x in o['裁'].split(',')] if '裁' in o else None)
