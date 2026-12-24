"""把各处的件搭进 Blender，出图。
用法：scene.py 视角[,视角...] 输出.png [宽] [采样] [人] [只=名字开头,...] [裁=左,上,右,下]      裁：只渲画面里的一块，按 1344×768 数像素
视角：正 = 和概念图同一个镜头；左、右 = 镜头跟着人横着挪，后面跟挪几米（左9 右9）；其余见 VIEWS；带「人」就把主角站上去比大小"""
import math, os, pickle, re, sys, time, numpy as np
import plan as p, kit as k
import bpy, look, paint, tone, stage_view as v
VIEWS = {'门': ((8.0, 2.0, 5.5), (31.0, 27.5, 12.5), 24), '高': ((0, -18, 34), (0, 26, 10), 22), '仰': ((6, 6, 1.6), (-8, 40, 36), 18), '斜': ((-17, -7, 7.0), (12, 30, 10.5), 20), '阶': ((6.5, 9.0, 1.7), (25, 26, 8.0), 24)}


def camera(dx=0.0):
    """和概念图同一个镜头。dx：跟着人往右挪了多少。"""
    c = bpy.data.cameras.new('正'); o = bpy.data.objects.new('正', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / p.W * 36; c.clip_end = 400; o.location = p.CAM + [dx, 0, 0]; o.rotation_euler = (math.pi / 2 + p.PITCH, 0, 0); return o


def mesh(name, m, mat, smooth=38, dim=1.0):
    """一块网格 → Blender 网格，深浅存成顶点颜色 tone（带颜色：影子偏蓝，挨着火偏暖）。"""
    V, Q, T, K = m.arrays(); me = bpy.data.meshes.new(name); nq, nt = len(Q), len(T); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(nq * 4 + nt * 3); me.polygons.add(nq + nt); me.loops.foreach_set('vertex_index', np.r_[Q.ravel(), T.ravel()].astype(np.int32)); me.polygons.foreach_set('loop_start', np.r_[np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3].astype(np.int32)); me.update(calc_edges=True)
    C = np.repeat(K[:, None], 3, 1) * k.TONE_K if mat in tone.AIR else paint.rgb(K, getattr(m, 'warm', None), paint.shade_of(mat)) * k.TONE_K * dim
    a = me.color_attributes.new('tone', 'FLOAT_COLOR' if mat in tone.AIR else 'BYTE_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.clip(C, 0, 1), np.ones(len(V))].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(nq + nt, bool))
    if mat not in {'蜡', '蜡近', '烛', '火', '云', '暗云', '帘', '暗帘', '冰棱', '暗棱', '天'} | tone.AIR: me.set_sharp_from_angle(angle=math.radians(smooth))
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
            if F is not None and x in paint.WAXY: d = F.query(tone.world(m.arrays()[0], q.at[0] if q.at else None), 3)[0]; m.warm = np.clip(np.maximum(getattr(m, 'warm', 0), 1 - np.prod(1 - .8 * np.exp(-(d / .55) ** 2), 1)), 0, 1)             # 离火苗近的蜡透亮、发暖
            me = mesh(f'{name}_{x}', m, x, dim=getattr(q, 'dim', 1.0)); me.materials.append(mats[x]); n += sum(len(f.vertices) - 2 for f in me.polygons) * len(q.at or [0])
            for i, T in enumerate(q.at or [np.eye(4)]):
                o = bpy.data.objects.new(f'{name}_{x}' + (f'_{i + 1}' if len(q.at or ()) > 1 else ''), me); o.matrix_world = Matrix(T.tolist()); bpy.context.scene.collection.objects.link(o)
                if x in tone.AIR or x in ('火', '天', '银亮', '银细'): o.visible_shadow = False
                if x in tone.AIR or x in ('火', '天', '银亮', '银细', '云', '暗云'): o.visible_diffuse = False
                if x in tone.AIR - {'光柱', '光团'}: o.visible_glossy = False
    return n


def build(only=None, fog=True):
    t = time.time(); s = v.reset(); c = s.cycles; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 1; c.transparent_max_bounces = c.min_transparent_bounces = 24; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; s.render.use_persistent_data = True
    ma = paint.materials(); P = pickle.load(open(tone.OUT, 'rb')); n = place(P, ma, only); F = [q.fires for q in P.values() if len(getattr(q, 'fires', ()))]; paint.lights(fires=np.vstack(F) if F else ())
    if fog: paint.fog()
    print('搭好', round(n / 1e4), '万三角', round(time.time() - t, 1), 's', flush=True); return ma


def person(ma, x=-2.6):
    import figures
    me = k.to_mesh('比大小_主角', figures.hero(0), 60); me.materials.append(ma['主角']); o = bpy.data.objects.new('比大小_主角', me); bpy.context.scene.collection.objects.link(o); o.location = (x, 0, 0); return o


def crop(b):
    r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = b is not None
    if b: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0] / p.W, b[2] / p.W, 1 - b[3] / p.H, 1 - b[1] / p.H


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; X = sys.argv[3:]; num = [int(x) for x in X if x.isdigit()]; w = num[0] if num else 672; spp = num[1] if len(num) > 1 else 12; get = lambda s: next((x[len(s):].split(',') for x in X if x.startswith(s)), None); ma = build(get('只='), '无雾' not in X)
    b = get('裁='); crop([float(q) for q in b] if b else None); who = person(ma) if '人' in X else None
    for n in views:
        g = re.fullmatch(r'(左|右)([\d.]+)', n); dx = float(g[2]) * (-1 if g[1] == '左' else 1) if g else 0.0
        if who: who.location.x = dx - 2.6
        v.shot(out if len(views) == 1 else out.replace('.png', f'_{n}.png'), camera(dx) if g or n == '正' else v.cam(*VIEWS[n]), w, round(w * p.H / p.W), spp)
