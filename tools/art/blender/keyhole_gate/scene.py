"""把各处的件搭进 Blender，出图。
用法：scene.py 视角[,视角...] 输出.png [宽] [采样] [人] [只=名字开头,...] [裁=左,上,右,下]      裁：只渲画面里的一块，按 1344×768 数像素
视角：正 = 和概念图同一个镜头，左头、右头 = 镜头跟着人挪到两头，其余见 VIEWS；带「人」就把主角站到那一头"""
import math, os, pickle, sys, time, numpy as np
import plan as p, kit as k
import bpy, look, paint, tone, stage_view as v
VIEWS = {'斜': ((9.0, -14.5, 9.5), (-3.2, 18, 6.3), 21), '左': ((5.2, -7.2, 1.7), (-13.0, 12.5, 7.7), 21), '高': ((0, -13.5, 20.5), (0, 18, 8.2), 20), '仰': ((-3.4, 9.0, 3.4), (1.2, 23.4, 15.8), 19), '孔': ((0, 11.4, 18.55), (0, 20.93, 21.57), 19.9), '廊': ((-18.6, -4.5, 2.4), (3.0, 21, 10.5), 20)}


def camera(dx=0.0):
    """和概念图同一个镜头。dx：跟着人往右挪了多少，最多 plan.PAN。"""
    c = bpy.data.cameras.new('正'); o = bpy.data.objects.new('正', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / p.W * 36; c.clip_end = 300; o.location = p.CAM + [dx, 0, 0]; o.rotation_euler = (math.pi / 2 + p.PITCH, 0, 0); return o


def mesh(name, m, mat, smooth=38, dim=1.0):
    """一块网格 → Blender 网格，深浅存成顶点颜色 tone（带颜色：影子偏蓝紫，挨着火偏暖）。"""
    V, Q, T, K = m.arrays(); me = bpy.data.meshes.new(name); nq, nt = len(Q), len(T); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(nq * 4 + nt * 3); me.polygons.add(nq + nt); me.loops.foreach_set('vertex_index', np.r_[Q.ravel(), T.ravel()].astype(np.int32)); me.polygons.foreach_set('loop_start', np.r_[np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3].astype(np.int32)); me.update(calc_edges=True)
    if mat in tone.AIR or mat == '孔壁': C = np.repeat(K[:, None], 3, 1) * k.TONE_K
    else: C = paint.rgb(K, getattr(m, 'warm', None), paint.ROSE if mat in ('蜡', '烛') else paint.SHADE) * k.TONE_K * dim
    a = me.color_attributes.new('tone', 'FLOAT_COLOR' if mat in tone.AIR else 'BYTE_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.clip(C, 0, 1), np.ones(len(V))].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(nq + nt, bool))
    if mat not in {'蜡', '烛', '火', '孔光'} | tone.AIR: me.set_sharp_from_angle(angle=math.radians(smooth))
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
            if F is not None and x in ('蜡', '烛'): d = F.query(tone.world(m.arrays()[0], q.at[0] if q.at else None), 3)[0]; m.warm = np.clip(np.maximum(getattr(m, 'warm', 0), 1 - np.prod(1 - .85 * np.exp(-(d / .40) ** 2), 1)), 0, 1)             # 离火苗近的蜡透亮、发暖
            me = mesh(f'{name}_{x}', m, x, dim=getattr(q, 'dim', 1.0)); me.materials.append(mats[x]); n += len(me.polygons) * len(q.at or [0])
            for i, T in enumerate(q.at or [np.eye(4)]):
                o = bpy.data.objects.new(f'{name}_{x}' + (f'_{i + 1}' if len(q.at or [0]) > 1 else ''), me); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix(np.asarray(T).tolist())
                if x in tone.AIR: o.visible_shadow = o.visible_diffuse = False; o.visible_glossy = x in ('光片', '烛晕')
                if x in paint.KEEP: o.visible_diffuse = o.visible_shadow = False
                if name == '孔壁': o.visible_glossy = False
    return n


def build(only=None, fog=True):
    t = time.time(); s = v.reset(); c = s.cycles; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 1; c.transparent_max_bounces = c.min_transparent_bounces = 24; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; s.render.use_persistent_data = True
    ma = paint.materials(); P = pickle.load(open(tone.OUT, 'rb')); n = place(P, ma, only); paint.lights(fires=np.vstack([q.fires for q in P.values() if len(getattr(q, 'fires', ()))]))
    if fog: paint.fog()
    s.view_settings.gamma = {'压暗': .53}.get(os.environ.get('GATE_TONE'), 1.0)                                      # 平时照概念图那么白；「压暗」退回大形时那一档
    print('搭好', n, '面', round(time.time() - t, 1), 's', flush=True); return ma


def person(ma, x=-2.6):
    import figures
    me = k.to_mesh('比大小_主角', figures.hero(0), 60); me.materials.append(ma['主角']); o = bpy.data.objects.new('比大小_主角', me); bpy.context.scene.collection.objects.link(o); o.location = (x, 0, 0); return o


def crop(b):
    r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = b is not None
    if b: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0] / p.W, b[2] / p.W, 1 - b[3] / p.H, 1 - b[1] / p.H


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; X = sys.argv[3:]; num = [int(x) for x in X if x.isdigit()]; w = num[0] if num else 672; spp = num[1] if len(num) > 1 else 12; get = lambda s: next((x[len(s):].split(',') for x in X if x.startswith(s)), None); ma = build(get('只='), '无雾' not in X)
    b = get('裁='); crop([float(q) for q in b] if b else None); side = {'正': 0, '左头': -1, '右头': 1}; who = person(ma) if '人' in X else None
    for n in views:
        if who: who.location.x = side.get(n, 0) * p.WALK or -2.6
        v.shot(out if len(views) == 1 else out.replace('.png', f'_{n}.png'), camera(side[n] * p.PAN) if n in side else v.cam(*VIEWS[n]), w, round(w * p.H / p.W), spp)
