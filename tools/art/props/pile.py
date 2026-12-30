#!/usr/bin/env python3
"""让一堆东西真的掉下来、压住、停稳，再把每一件停在哪儿写成 .hpp，给 .cpp 里的形状函数用。碎石、断木条这种乱堆的，手摆总有悬空的，拿这个。

  from pile import drop, sheet, write
  poses = drop([(半长, 半高, 半宽), …], [((x, y, z), (左右转, 前后仰, 左右歪)), …], still=[…])      y 朝上，米、度
  sheet([poses, …], sizes, '图.png')       几种掉法的影子排成一张，挑一个
  write('timber_heap_pose.hpp', poses)     struct pose { v3 at, x, y, z; }，换算到自己的坐标：dot(p - at, x)…
用 Blender 自带的刚体（bpy），不开窗口。"""
import math, os
import numpy as np


def turn(yaw, pitch, roll):                      # 度；先左右歪、再前后仰、再左右转。返回 3x3，一列一条自己的轴
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return ry @ rx @ rz


def drop(sizes, starts, still=(), frames=260, sink=0.0, grip=0.9, seed=0, shake=0.0, walls=None, apart=0.0, flow=None, ebb=0):
    """sizes 半长半高半宽；starts 从哪儿、什么姿势放手；still 第几件是不动的（埋在土里的）；sink 陷进泥里多深；
    shake 起手的姿势随手乱几度、几厘米；walls 前后挡板离正中多远；apart 隔几帧放一件（0 一起放）；
    flow 水往哪边冲（x, y, z，米每秒方，往左是 -7 上下）：头 ebb 帧连重力一起推着走，过了 ebb 帧水退了，只剩重力。大水冲来卡住的一堆用"""
    import bpy
    from mathutils import Matrix, Vector
    R = np.random.default_rng(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.collection = bpy.data.collections.new('pile')
    sc.rigidbody_world.substeps_per_frame, sc.rigidbody_world.solver_iterations = 40, 60
    sc.rigidbody_world.point_cache.frame_end = frames
    sc.frame_start, sc.frame_end = 1, frames
    Y = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # 这边 y 朝上，Blender 里 z 朝上

    def solid(h, at, rot, moving, name):
        v = [(sx * h[0], -sz * h[2], sy * h[1]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        m = bpy.data.meshes.new(name)
        m.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = bpy.data.objects.new(name, m)
        sc.collection.objects.link(o)
        w = np.eye(4); w[:3, :3] = Y @ rot @ Y.T; w[:3, 3] = Y @ np.array(at)
        o.matrix_world = Matrix(w.tolist())
        bpy.context.view_layer.objects.active = o
        bpy.ops.rigidbody.object_add(type='ACTIVE' if moving else 'PASSIVE')
        b = o.rigid_body
        b.collision_shape, b.friction, b.restitution = 'BOX', grip, 0.0
        b.use_margin, b.collision_margin = True, 0.0
        b.linear_damping, b.angular_damping = 0.12, 0.30
        if moving:
            b.mass = max(0.2, 8 * h[0] * h[1] * h[2] * 700)
        return o

    if flow:
        for f, k in ((1, 1.0), (ebb, 1.0), (ebb + 20, 0.0)):
            sc.gravity = (k * flow[0], -k * flow[2], -9.81 + k * flow[1]); sc.keyframe_insert('gravity', frame=f)
    solid((8, 0.5, 8), (0, -0.5 - sink, 0), np.eye(3), False, 'floor')
    if walls:
        for s in (-1, 1): solid((8, 2, 0.2), (0, 2, s * (walls + 0.2)), np.eye(3), False, 'wall')
    objs = []
    for i, (h, (at, tilt)) in enumerate(zip(sizes, starts)):
        moving = i not in still
        at = np.array(at, float); tilt = np.array(tilt, float)
        if moving and shake:
            at = at + R.normal(0, shake * 0.04, 3) * (1, 0.3, 0.7); tilt = tilt + R.normal(0, shake * 12, 3)
        o = solid(h, at, turn(*tilt), moving, 'p%d' % i)
        if moving and apart:                                      # 一件一件放：没轮到的先定在半空
            b = o.rigid_body
            b.kinematic = True; b.keyframe_insert('kinematic', frame=1)
            b.kinematic = False; b.keyframe_insert('kinematic', frame=int(2 + i * apart))
        objs.append(o)
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        w = np.array(o.evaluated_get(dg).matrix_world)
        r = Y.T @ w[:3, :3] @ Y; r = r / np.linalg.norm(r, axis=0)
        out.append((Y.T @ w[:3, 3], r))
    return out


def outline(poses, sizes):                       # 正面看过去，每件一个多边形（凸包）
    from scipy.spatial import ConvexHull
    r = []
    for (c, m), h in zip(poses, sizes):
        v = np.array([c + m @ (np.array((sx, sy, sz)) * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
        r.append((v[ConvexHull(v[:, :2]).vertices][:, :2], c[2]))
    return r


def sheet(list_, sizes, path, wide=2.4, tall=1.1, px=260, cols=4, names=None):
    from PIL import Image, ImageDraw
    w, h = int(wide * px), int(tall * px)
    rows = (len(list_) + cols - 1) // cols
    im = Image.new('L', (w * cols, h * rows), 200); d = ImageDraw.Draw(im)
    for n, poses in enumerate(list_):
        ox, oy = (n % cols) * w + w // 2, (n // cols) * h + h - int(0.14 * px)
        d.line([(ox - w // 2 + 4, oy), (ox + w // 2 - 4, oy)], fill=140)
        for poly, z in sorted(outline(poses, sizes), key=lambda t: t[1]):
            d.polygon([(ox + x * px, oy - y * px) for x, y in poly], fill=int(np.clip(60 + 70 * z, 15, 120)), outline=0)
        d.text((ox - w // 2 + 6, oy - h + int(0.16 * px)), str(names[n] if names else n), fill=0)
    im.save(path)


def write(path, poses, note=''):
    f = lambda v: '{%s}' % ', '.join('%.4ff' % x for x in v)
    with open(path, 'w') as o:
        o.write('// pile.py 掉出来的，别手改%s\nstatic const pose POSE[] = {\n' % (('：' + note) if note else ''))
        for c, m in poses:
            o.write('\t{%s, %s, %s, %s},\n' % (f(c), f(m[:, 0]), f(m[:, 1]), f(m[:, 2])))
        o.write('};\n')
