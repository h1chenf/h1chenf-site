"""把各处的件搭进 Blender，出图。
用法：scene.py 镜头[+][,镜头...] 输出.png [宽] [采样] [只=名字开头,...] [裁=左,上,右,下] [无雾] [存=场景.blend]
镜头：图 = 和概念图同一个；后头带 + 的放一个主角比大小；侧12 = 转到侧面、对着长廊 12 米处；其余见 VIEWS。裁：只渲画面里的一块，按 1344×768 数像素。"""
import importlib
import math
import os
import pickle
import sys
import time

import numpy as np
import bpy

import plan as p
import kit as k
import depth
import front
import paint
import weather
from forms import Part
from kit import M
VIEWS = {'柱左': ((10.8, -1.2, 2.6), (17.0, 3.4, 4.2), 30), '柱右': ((1.6, .8, 1.9), (6.0, -3.2, 2.5), 30), '高': ((-9.0, -15.0, 13.0), (17, 0, 3.0), 26), '柱': ((10.5, -1.5, 1.7), (17.2, 3.6, 5.0), 24), '顶': ((13.0, 1.6, 1.6), (24, -1.2, 9.5), 20), '外': ((3.0, 15.0, 4.5), (22, 2, 5.0), 24)}
MODULES = ('nave', 'sewing', 'hair', 'weather', 'pour')
SMOOTH = {'蜡': 180, '银枝': 60, '线轴线': 60, '黑线轴': 60, '黑线': 180, '灰线': 180, '白线': 180, '花格': 95, '顶花': 95, '火': 180, '坠子': 20}
LONG = (-1.0, 63.0, 4.9)                                          # 镜头「长」：X 从哪到哪，正中多高
NEAR_SIDE = ('_右', '黑线_垂', '黑线_横3')                        # 侧面看过来挡在镜头前的那一排，还有比人更靠前的小东西
TIED = ('黑线_横1', '黑线_横2', '黑线_横4')                        # 横拉在两排柱子之间的线：转到侧面，靠镜头那头没处系了，往镜头这边越来越细，收掉
IN_FRONT = p.LANE - .35


def gather(tone=True):
    """各模块的件，深浅乘好（depth.py）。"""
    P = {}
    for n in MODULES:
        try:
            P |= importlib.import_module(n).parts()
        except ModuleNotFoundError as e:
            if e.name != n:
                raise
    P['地面'] = ground()
    gone = lambda n, q, T: hidden(label(n, '', q, T, 0), T)
    P = front.settle(P, gone)
    return depth.apply(P, gone) if tone else P


def mesh(name, m, mat):
    V, Q, T, K = m.arrays()
    me = bpy.data.meshes.new(name)
    nq, nt = len(Q), len(T)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(nq * 4 + nt * 3)
    me.polygons.add(nq + nt)
    me.loops.foreach_set('vertex_index', np.r_[Q.ravel(), T.ravel()].astype(np.int32))
    me.polygons.foreach_set('loop_start', np.r_[np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3].astype(np.int32))
    me.update(calc_edges=True)
    for a, t in [('tone', K)] + ([('tone侧', m.side)] if hasattr(m, 'side') else []):
        t = np.asarray(t, float)[:, None]
        s = np.clip((1 - t) / .6, 0, 1)
        h = paint.WAX_SHADE if mat == '蜡' else paint.SHADE
        C = t * (1 + (h / (h @ [.2126, .7152, .0722]) - 1) * s * .7) * k.TONE_K
        me.color_attributes.new(a, 'BYTE_COLOR', 'POINT').data.foreach_set('color', np.c_[np.clip(C, 0, 1), np.ones(len(V))].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(nq + nt, bool))
    e = SMOOTH.get(mat, 38)
    if e < 180:
        me.set_sharp_from_angle(angle=math.radians(e))
    if me.validate(clean_customdata=False):
        print('有坏面，已清掉：', name)
    return me


def label(name, x, q, T, i):
    """摆出来的第 i 件叫什么。"""
    side = '' if not q.at or name.startswith('沿蜡') else '_左' if T[1, 3] > 1 else '_右' if T[1, 3] < -1 else ''
    return f'{name}{side}_{x}' + (f'_{i + 1}' if len(q.at or [0]) > 1 else '')


def hidden(name, T):
    """侧面看的时候要不要藏起来：靠镜头那一排，还有比人更靠前的小东西。"""
    return any(x in name for x in NEAR_SIDE) or any(x in name for x in ('线轴_远', '针_远')) and T[1, 3] < IN_FRONT


def thin_out(m):
    """横拉的线，侧面看的那一份：过了廊中线往镜头这边慢慢收细。kit.tube 一圈四个点。"""
    V, Q, _, C = m.arrays()
    R = V.reshape(-1, 4, 3)
    c = R.mean(1, keepdims=True)
    s = 1 - k.ss(.6, 2.4, -c[..., 1:2])
    g, f = M(), (s[:, 0, 0] > 0)
    g.V, g.Q, g.C, g.n = [(c + (R - c) * s).reshape(-1, 3)], [Q[f[Q // 4].any(1)]], [C], len(V)
    return g


def place(P, mats, only=None):
    from mathutils import Matrix
    n = 0
    for name, q in P.items():
        if only and not any(name.startswith(x) for x in only):
            continue
        for m, x, when in [(m, x, '图' if name in TIED else '') for m, x in q.meshes] + [(thin_out(m), x, '侧') for m, x in q.meshes if name in TIED]:
            if not m.n:
                continue
            me = mesh(f'{name}_{x}{when}', m, x)
            me.materials.append(mats[x])
            n += len(me.polygons) * len(q.at or [0])
            if x == '钢':                                                                          # 针顺着哪根轴，画亮线要用（paint.py）
                me.attributes.new('轴', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.tile(np.float32((q.at or [np.eye(4)])[0])[:3, 2], len(me.vertices)))
            for i, T in enumerate(q.at or [np.eye(4)]):
                T = np.asarray(T)
                o = bpy.data.objects.new(label(name, x, q, T, i) + when, me)
                o['只在'] = when                                                                   # 图：侧面看时换掉；侧：只有侧面看时才有
                bpy.data.collections['物件'].objects.link(o)
                o.matrix_world = Matrix(T.tolist())
                if x == '火':
                    o.visible_shadow = o.visible_diffuse = False
    return n


def ground():
    X, Y = np.meshgrid(np.linspace(p.START, p.END, 226), np.r_[np.linspace(p.HALF + .12, -p.HALF - .12, 25), -p.FLOOR_OUT + .06], indexing='ij')    # 横着的倒着排，面才朝上
    return Part('地', [(k.grid(np.stack([X, Y, 0 * X], -1)), '地')])


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine, s.cycles.device = 'CYCLES', 'CPU'
    c = s.cycles
    c.use_denoising, c.use_adaptive_sampling, c.adaptive_threshold = True, True, .03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 5, 3, 3, 1
    s.render.use_persistent_data = True
    s.view_settings.view_transform = 'Standard'
    s.view_layers[0].name = '物'
    s.view_layers.new('天')
    s.collection.children.link(bpy.data.collections.new('物件'))                                  # 模型都放这里头，画天的那一层才关得掉它们
    return s


def build(only=None, fog=True):
    t = time.time()
    s = reset()
    mats = paint.materials()
    P = gather()
    n = place(P, mats, only)
    paint.lights(np.vstack([q.fires for q in P.values() if hasattr(q, 'fires')]) if not only else ())
    c = bpy.data.collections.new('天')
    s.collection.children.link(c)
    o = bpy.data.objects.new('天', k.to_mesh('天', weather.dome(), 180))
    o.data.materials.append(paint.sky_material())
    c.objects.link(o)
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = False
    s.view_layers['物'].layer_collection.children['天'].exclude = True
    y = s.view_layers['天']
    for q in y.layer_collection.children:
        q.exclude = q.name != '天'
    y.samples = 1
    paint.fog(fog)
    print('搭好', n, '面', round(time.time() - t, 1), 's', flush=True)
    return mats


def person(ma, x, y=0.0):
    import figures
    me = k.to_mesh('比大小_主角', figures.hero(0), 60) if figures.os.path.exists(f'{figures.RIG}/hero_poses.npz') else None
    me.materials.append(ma['主角'])
    o = bpy.data.objects.new('比大小_主角', me)
    bpy.data.collections['物件'].objects.link(o)
    o.location = (x, y, 0)
    return o


def camera(n):
    if n == '图':
        return p.PIC.make('图')
    if n.startswith('侧'):
        return p.side(float(n[1:])).make(n)
    if n == '长':                                                                                 # 平着看一整条，量长短用
        c = bpy.data.cameras.new(n)
        o = bpy.data.objects.new(n, c)
        bpy.context.scene.collection.objects.link(o)
        c.type, c.ortho_scale, c.clip_end = 'ORTHO', LONG[1] - LONG[0], 600                          # 站近一点，免得隔着雾
        o.location, o.rotation_euler = ((LONG[0] + LONG[1]) / 2, -18, LONG[2]), (math.pi / 2, 0, 0)
        return o
    from mathutils import Vector
    at, to, lens = VIEWS[n]
    c = bpy.data.cameras.new(n)
    o = bpy.data.objects.new(n, c)
    bpy.context.scene.collection.objects.link(o)
    c.lens, c.clip_end = lens, 600
    o.location, o.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


def crop(b):
    r = bpy.context.scene.render
    r.use_border = r.use_crop_to_border = b is not None
    if b:
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0] / p.W, b[2] / p.W, 1 - b[3] / p.H, 1 - b[1] / p.H


def shot(path, cam, w=672, spp=12, side=False, h=None):
    s = bpy.context.scene
    for o in s.objects:
        if o.type == 'MESH' and (o.get('只在') or hidden(o.name, np.array(o.matrix_world))):
            o.hide_render = side != (o.get('只在') == '侧')
    paint.floor_tone(side)
    s.camera = cam
    s.render.resolution_x, s.render.resolution_y = w, h or round(w * p.H / p.W)
    s.cycles.samples = spp
    s.render.filepath = path
    s.render.image_settings.file_format = 'PNG'
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(path, round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]
    X = sys.argv[3:]
    num = [int(x) for x in X if x.isdigit()]
    w = num[0] if num else 672
    spp = num[1] if len(num) > 1 else 12
    get = lambda s: next((x[len(s):].split(',') for x in X if x.startswith(s)), None)
    ma = build(get('只='), '无雾' not in X)
    b = get('裁=')
    crop([float(q) for q in b] if b else None)
    who = person(ma, 0) if any(n.endswith('+') for n in views) else None
    for n in views:
        v = n.rstrip('+')
        if who:
            who.hide_render = v == n
            who.location = (float(v[1:]) - 2.0, p.LANE, 0) if v.startswith('侧') else (12.5, .35, 0)
        shot(out if len(views) == 1 else out.replace('.png', f'_{v}{"人" if v != n else ""}.png'), camera(v), *((2304, spp, True, 420) if v == '长' else (w, spp, v.startswith('侧'))))
    f = get('存=')
    if f:                                                                                          # 打开就是图上的角度；侧面的镜头、藏起来的那一排都留在里头
        for o in bpy.context.scene.objects:
            o.hide_render = o.get('只在') == '侧'
        paint.floor_tone(False)
        crop(None)
        bpy.context.scene.camera = next(o for o in bpy.context.scene.objects if o.type == 'CAMERA' and o.name.startswith('图'))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f[0]), compress=True)
