"""把各件摆进 Blender 出图。
用法：view.py 名字 [宽=1344] [采样=24] [镜=正|x,y,z,看x,看y,看z,焦距] [裁=左,上,右,下] [人=-3.1] [对手=2.6] [火=1]     存 WORK/t/名字.png"""
import os, sys, time, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', 'tailor_stage'))
import bpy
import kit as k, stage_view as v, plan as p
import air, paint
from mathutils import Vector
W = p.WORK
NOSHADOW = ('雾片', '烟', '火舌')
LIGHT = dict(top=.07, low=.22, band=.55, side=(1.40, .12))          # 天照下来的光：头顶、往下、贴地平线那一圈，左右各乘多少


# ---------- 摆 ----------
def husk_obj(ma, name='大壳', part=None):
    """part(每个三角的“皮下”, “烧”) → 要哪些三角；不写就是整只。"""
    import husk as hk
    Z = np.load(f'{W}/壳_省.npz'); V, T, A, N = (Z[q] for q in 'VTAN'); hot = heat(V, A)
    if part: T = T[part(A[T, 1].mean(1), hot[T].mean(1))]; u = np.unique(T); m = np.zeros(len(V), int); m[u] = np.arange(len(u)); V, A, N, T, hot = V[u], A[u], N[u], m[T], hot[u]
    me = k.to_mesh(name, k.M().add(V, T), 180); T = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', T); T = T.reshape(-1, 3); u = A[:, 4] / (2 * np.pi) + .5; w = (V[:, 2] - hk.Z0) / (hk.TOP + .3 - hk.Z0); U = u[T]; U = np.where(U.max(1, keepdims=True) - U > .5, U + 1, U); me.uv_layers.new(name='uv').data.foreach_set('uv', np.stack([U, w[T]], -1).astype(np.float32).ravel())
    for nm, x in (('皮下', A[:, 1]), ('烧', hot)): me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', x.astype(np.float32))
    me.normals_split_custom_set_from_vertices(N); return v.obj(name, me, ma)
def heat(V, A):
    """哪些断口还在阴燃：右上角那圈断边最旺，大裂口里只有零星几点。"""
    from scipy.spatial import cKDTree
    u = p.px(V); edge = np.exp(-(A[:, 3] / .16) ** 2) * (A[:, 1] > -.05) * np.exp(-np.maximum(A[:, 1] - .10, 0) / .30); rim = np.array(p.TOP_F + p.TOP_B, float); d = cKDTree(k.resample(rim, 4, False)).query(u)[0]; right = np.exp(-(d / 16) ** 2) * p.ss(1105, 1150, u[:, 0]) * (V[:, 1] < p.HUSK + 8); return edge * right
def lamp(kind, name, e, col, loc=(0, 0, 0), aim=None, **a):
    l = bpy.data.lights.new(name, kind); l.energy, l.color = e, col; [setattr(l, n, x) for n, x in a.items()]; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if aim is not None: o.rotation_euler = Vector(aim).to_track_quat('Z', 'Y').to_euler()
    return o
def lights(fire=1.0):
    air.world(LIGHT); lamp('SUN', '日', 3.9, (1.0, .985, .955), aim=p.SUN, angle=math.radians(10)); g = lamp('SUN', '天光_只照地', 1.75, (1, 1, 1), aim=(-.35, -.25, .9), angle=math.radians(70)); g.visible_glossy = False; lit(g, ('灰地', '灰海'))
    for i, (x, y, e) in enumerate(((168, 741, 1.6), (446, 743, 1.2), (1111, 757, 1.4), (727, 749, .5), (1247, 766, .8))): lamp('POINT', f'余烬_{i}', e * fire, (1.0, .74, .46), p.ground(x, y) + [0, -.10, .16], shadow_soft_size=.05).visible_glossy = False
    for n, at, e, r, c in (('洞里余烬', (10.6, p.HUSK - 6.6, 2.4), 420, .9, (1.0, .72, .42)), ('洞里余烬_只照地', (10.6, p.HUSK - 6.6, 2.0), 85, .9, (1.0, .72, .42)), ('壳里余温', (13.5, p.HUSK - 1, 13), 1100, 2.0, (1.0, .84, .64)), ('壳里地上的余温', (13.2, p.HUSK + 1.5, 1.4), 520, 1.2, (1.0, .74, .48))): lamp('POINT', n, e * fire, c, at, shadow_soft_size=r).visible_glossy = False
    O = bpy.data.objects; lit(O['洞里余烬'], ('大壳', '缝线', '断线头', '壳里的线', '珠针', '小凳', '小针', '灰壳板', '壳片', '焦', '碎碴')); lit(O['洞里余烬_只照地'], ('灰海', '灰地'))          # 灰地太白，火边上一照就糊成一片，地另用一盏暗的
def cards(M):
    """火舌和烟：对着镜头的贴图片，一片一件，原点在底边正中，要晃、要熄都行。"""
    Z = np.load(f'{W}/片.npz')
    for n, wide, tiles in (('火舌', .5, 4), ('烟', .25, 5)):
        for j, (x, y, z, h, i, a, f, fat, low) in enumerate(Z[n]):
            m = 2 if (n, i) == ('烟', 3) else 1; w = h * wide * m * fat / 2; me = bpy.data.meshes.new(f'{n}_{j + 1}'); me.from_pydata([(-w, 0, 0), (w, 0, 0), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)]); u = np.array([i, i + m]) / tiles; u = u[::-1] if f else u; me.uv_layers.new(name='uv').data.foreach_set('uv', np.array([u[0], 0, u[1], 0, u[1], 1, u[0], 1], np.float32)); [me.attributes.new(b, 'FLOAT', 'POINT').data.foreach_set('value', np.array(q, np.float32)) for b, q in (('tone', [a] * 4), ('多高', [-low, -low, 1 - low, 1 - low]))]; o = v.obj(me.name, me, M[n]); o.location = (x, y, z); o.visible_shadow = o.visible_diffuse = False
def lit(o, names): c = bpy.data.collections.new('只照这些_' + o.name); [c.objects.link(x) for x in bpy.data.objects if x.type == 'MESH' and x.name.startswith(names)]; o.light_linking.receiver_collection = c
def scene(man=None, foe=None, fire=1.0):
    import land
    s = v.reset(); M = paint.materials(); husk_obj(M['瓷'])
    for f in ('针线.npz', '四周_省.npz'):
        Z = np.load(f'{W}/{f}')
        for n, m in land.load(f'{W}/{f}').items():
            o = v.obj(n, m, M[paint.stuff(n)], 180 if n.startswith('灰') or n in NOSHADOW else 16 if n in ('焦屑', '碎碴', '灰壳板') else 26 if n == '焦块' else 38); o.visible_shadow = o.visible_diffuse = n not in NOSHADOW; o.visible_glossy = n != '雾片'
            if f'{n}@' in Z: from mathutils import Matrix; a = Z[f'{n}@']; o.matrix_world = Matrix.LocRotScale(Vector(a[0]), Matrix(a[1:].T.tolist()), None)
            if f'{n}|N' in Z: o.data.normals_split_custom_set_from_vertices(Z[f'{n}|N'])
    if man is not None: import figures; v.obj('主角_比大小', figures.hero(man), M['主角'])
    if foe is not None: import figures; v.obj('对手_占位', figures.hero(foe, face=-1), M['白瓷人'])          # 隐藏 BOSS 是白瓷的，先拿主角的模型刷白了站个位置
    cards(M); lights(fire); air.glow(); return s
def camera(q):
    if q == '正': c = bpy.data.cameras.new('主镜头'); o = bpy.data.objects.new('主镜头', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / 1344 * 36; c.shift_y = (p.HY - 384) / 1344; o.location = p.EYE; o.rotation_euler = (math.pi / 2, 0, 0)
    else: a = [float(x) for x in q.split(',')]; o = v.cam(a[:3], a[3:6], a[6] if len(a) > 6 else 35); c = o.data
    c.clip_end = 5000; bpy.context.scene.camera = o; return o
def setup(w=1344, spp=24, h=None):
    s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y = w, h or round(w * 768 / 1344); s.cycles.samples = spp; c = s.cycles; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.sample_clamp_indirect = 4; c.transparent_max_bounces = c.min_transparent_bounces = 12; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'
def render(f, w=1344, spp=24, crop=None, h=None):
    setup(w, spp, h); r = bpy.context.scene.render; r.filepath = f
    if crop: x0, y0, x1, y1 = crop; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 1344, x1 / 1344, 1 - y1 / 768, 1 - y0 / 768
    t = time.time(); bpy.ops.render.render(write_still=True); print('渲', f, round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); t = time.time(); os.makedirs(f'{W}/t', exist_ok=True); scene(float(o['人']) if '人' in o else None, foe=float(o['对手']) if '对手' in o else None, fire=float(o.get('火', 1)))
    camera(o.get('镜', '正')); print('摆好', round(time.time() - t, 1), 's', flush=True); render(f'{W}/t/{sys.argv[1]}.png', int(o.get('宽', 1344)), int(o.get('采样', 24)), [float(x) for x in o['裁'].split(',')] if '裁' in o else None)
