"""把各处的件搭进 Blender，出图。
用法：scene.py 视角[,视角...] 输出.png [宽] [采样] [人] [只=名字开头,...] [裁=左,上,右,下]      裁：只渲画面里的一块，按 1344×768 数像素
      scene.py 存 输出.blend [无雾]      存成 .blend，五个镜头都在里头。无雾：烘贴图用的，雾由游戏里算
视角：正 = 和概念图同一个镜头，其余见 VIEWS"""
import math, os, pickle, sys, time, numpy as np
import plan as p, kit as k
import bpy, look, paint, stage_view as v
import tone                                                                     # 钥匙孔巨门的 tone.py：缝里压暗、棱上提亮
MODULES = ('screen', 'walk', 'thread', 'melt', 'mist')
tone.MODULES = MODULES; tone.CUT = {'石台': .9, '灯罩': 0}; tone.AIR = set(paint.AIR); tone.SKIP = tone.AIR | {'火', '芯', '主角', '线', '天'}; tone.BLOCK = tone.AIR | {'火', '线', '天'}
tone.AMT = {'石': (.62, .42, .26), '石阶': (.42, .16, .26), '银': (.62, .36, .34), '细银': (.62, .40, .16), '栏': (.60, .26, .55), '地': (.42, .30, 0), '蜡': (.66, .46, .14), '烛': (.46, .30, .10)}; tone.NEAR, tone.FAR = .26, 2.2
# 名字: (镜头在哪, 看哪, 焦距)
VIEWS = {'横': ((26, 2.0, 3.6), (0, 4.5, 4.4), 32), '横2': ((36, 21, 11), (4, 21, 8.6), 30), '远': ((62, -28, 26), (4, 26, 15), 30), '俯': ((14, -20, 34), (-2, 18, 2), 24), '台': ((21.5, 26.5, 16.6), (28.6, 40.5, 17.4), 20), '高': ((-2, 2, 12.5), (18, 34, 15), 24), '露': ((7.4, 19.6, 10.8), (22, 36, 17.5), 24), '回': ((-1.5, 26, 1.7), (-9, 2, 6), 22)}
# 走起来是什么样：人站在哪、朝哪边走（度，0 是朝 +X）、镜头在人的哪边、看出去的方向。一米 72 像素，和前几间一样大，一屏 18.7 × 10.5 米
WALK = {'走一': ((-3.6, 1.0, 0), 90, (9.8, 1.2, 2.5), (-1, .03, .13)), '走二': ((.80, 21.0, 2.30), -73, (-9.0, -1.0, 5.6), (1, .10, -.22)), '走三': ((6.40, 22.8, 7.80), 72, (9.0, 1.2, 5.4), (-1, -.05, -.20)), '走四': ((24.6, 40.6, 14.62), 180, (5.2, 8.2, 2.5), (-.72, -1, -.06))}
FLAT = {'立面': ((95, 17.5, 12.0), (0, 17.5, 12.0), 66.0)}                      # 平着看整面的：镜头在哪、看哪、横着装下多少米
FAR = {'远': 62.0, '横2': 36.0, '俯': 40.0, '立面': 92.0}                                      # 退远了看全景的时候，雾也往后推这么多米


def camera():
    c = bpy.data.cameras.new('正'); o = bpy.data.objects.new('正', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / p.W * 36; c.clip_end = 9000; o.location = p.CAM; o.rotation_euler = (math.pi / 2 + p.PITCH, 0, 0); return o
def walk_cam(n):
    o, _, d, look_ = WALK[n]; c = np.array(o, float) + d; return cam(tuple(c), tuple(c + np.array(look_, float) * 10), p.F / p.W * 36)
def flat_cam(n): a, b, w = FLAT[n]; o = cam(a, b, 35); o.data.type = 'ORTHO'; o.data.ortho_scale = w; return o
def cam(loc, at, lens): o = v.cam(loc, at, lens); o.data.clip_end = 9000; return o


def mesh(name, m, mat, smooth=38, dim=1.0):
    """一块网格 → Blender 网格，深浅存成顶点颜色 tone（带颜色：影子偏蓝紫，挨着火偏暖）。"""
    V, Q, T, K = m.arrays(); me = bpy.data.meshes.new(name); nq, nt = len(Q), len(T); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(nq * 4 + nt * 3); me.polygons.add(nq + nt); me.loops.foreach_set('vertex_index', np.r_[Q.ravel(), T.ravel()].astype(np.int32)); me.polygons.foreach_set('loop_start', np.r_[np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3].astype(np.int32)); me.update(calc_edges=True)
    C = np.repeat(K[:, None], 3, 1) * k.TONE_K if mat in tone.AIR else paint.rgb(K, getattr(m, 'warm', None), paint.ROSE if mat in ('蜡', '烛') else paint.SHADE) * k.TONE_K * dim
    a = me.color_attributes.new('tone', 'FLOAT_COLOR' if mat in tone.AIR else 'BYTE_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.clip(C, 0, 1), np.ones(len(V))].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(nq + nt, bool))
    if mat not in {'蜡', '烛', '火'} | tone.AIR: me.set_sharp_from_angle(angle=math.radians(62 if mat in ('银', '细银') or name.startswith('肋') else smooth))
    if me.validate(clean_customdata=False): print('有坏面，已清掉：', name)
    return me


def place(P, mats, only=None):
    from mathutils import Matrix
    from scipy.spatial import cKDTree
    n = 0; F = [q.fires for q in P.values() if len(getattr(q, 'fires', ()))]; F = cKDTree(np.vstack(F)[:, :3]) if F else None
    for name, q in P.items():
        if only and not any(name.startswith(x) for x in only): continue
        for m, x in q.meshes:
            if not m.n: continue
            if F is not None and x in ('蜡', '烛'): d = F.query(tone.world(m.arrays()[0], q.at[0] if q.at else None), 3)[0]; m.warm = np.clip(1 - np.prod(1 - .85 * np.exp(-(d / .40) ** 2), 1), 0, 1)             # 离火苗近的蜡透亮、发暖
            me = mesh(f'{name}_{x}', m, x, dim=getattr(q, 'dim', 1.0)); me.materials.append(mats[x]); n += len(me.polygons) * len(q.at or [0])
            for i, T in enumerate(q.at or [np.eye(4)]):
                o = bpy.data.objects.new(f'{name}_{x}' + (f'_{i + 1}' if len(q.at or [0]) > 1 else ''), me); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix(np.asarray(T).tolist())
                if x in tone.AIR: o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
                if x in paint.KEEP: o.visible_diffuse = o.visible_shadow = False
    return n


def build(only=None, fog=True):
    t = time.time(); s = v.reset(); c = s.cycles; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 1; c.transparent_max_bounces = c.min_transparent_bounces = 16; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.sample_clamp_indirect = 4; s.render.use_persistent_data = True
    ma = paint.materials(fog=fog); P = pickle.load(open(tone.OUT, 'rb')); n = place(P, ma, only); paint.lights(); print('搭好', n, '面', round(time.time() - t, 1), 's', flush=True); return ma


def person(ma, at=(0, 0, 0), turn=0.0, n=0):
    import figures
    me = k.to_mesh('比大小_主角', figures.hero(n), 60); me.materials.append(ma['主角']); o = bpy.data.objects.new('比大小_主角', me); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (0, 0, turn); return o


def crop(b):
    r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = b is not None
    if b: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0] / p.W, b[2] / p.W, 1 - b[3] / p.H, 1 - b[1] / p.H


def save(path, fog):
    """存成 .blend：天的图装在文件里，带雾的那份打开就是主镜头看到的样子。"""
    build(fog=fog); s = bpy.context.scene; s.camera = camera(); s.camera.data.name = s.camera.name = '镜头_正'
    for n in WALK: o = walk_cam(n); o.name = o.data.name = '镜头_' + n
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising = 1920, 1097, 64, True; fog and bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=fog); print('存好', path, round(os.path.getsize(path) / 1e6), 'MB')


if __name__ == '__main__' and sys.argv[1] == '存': save(sys.argv[2], '无雾' not in sys.argv)
elif __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; X = sys.argv[3:]; num = [int(x) for x in X if x.isdigit()]; w = num[0] if num else 672; spp = num[1] if len(num) > 1 else 12; get = lambda s: next((x[len(s):].split(',') for x in X if x.startswith(s)), None); ma = build(get('只='), '无雾' not in X)
    who = person(ma) if '人' in X else None
    b = get('裁='); crop([float(q) for q in b] if b else None)
    for n in views:
        paint.push(FAR.get(n, paint.FOG['start']))
        if who: o, a = WALK[n][:2] if n in WALK else ((0, 0, 0), 0); who.location, who.rotation_euler = o, (0, 0, math.radians(a))
        v.shot(out if len(views) == 1 else out.replace('.png', f'_{n}.png'), camera() if n == '正' else walk_cam(n) if n in WALK else flat_cam(n) if n in FLAT else cam(*VIEWS[n]), w, round(w * p.H / p.W), spp)
