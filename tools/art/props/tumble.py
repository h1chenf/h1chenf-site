#!/usr/bin/env python3
"""让塌下来的石头真的落一遍、滚一遍：tumble.py ruin_wall [--frames 260] [--ground -0.01]
把 .cpp 里 fall()、falling() 放在半空的石头丢下去（Blender 的刚体），没塌的当障碍物，停稳的位置写进 settled/<名字>.inc。
改了石头的大小、多少、从哪儿掉，就重跑一遍；只挪没塌的石头也要重跑。"""
import argparse, time
import numpy as np
from ruin_shape import draft
from lib import *

a = argparse.ArgumentParser()
a.add_argument('name'); a.add_argument('--frames', type=int, default=420); a.add_argument('--ground', type=float, default=-0.01); a.add_argument('--sink', type=float, default=0.018); a.add_argument('--grip', type=float, default=0.9); a.add_argument('--pull', type=float, default=2.5); a.add_argument('--far', type=float, default=3.2); a.add_argument('--fine', type=int, default=5)
o = a.parse_args()
t0 = time.time()
L = draft(o.name, ['UNSETTLED', 'CELL=0.05f', 'WASH=0'], out=o.name + '_loose')
L.stones_out.argtypes = [F, F, C.c_int, C.c_int]
L.bounds.argtypes = [F]
BOX = np.zeros(6, np.float32); L.bounds(BOX)
DIRS, MOST = 150, 4000
pose, pts = np.zeros(MOST * 17, np.float32), np.zeros(MOST * DIRS * 3, np.float32)
n = L.stones_out(pose, pts, DIRS, MOST)
pose, pts = pose.reshape(-1, 17)[:n], pts.reshape(-1, DIRS, 3)[:n]
loose = np.flatnonzero(pose[:, 12] > 0)
print('石头 %d 块，要掉的 %d 块' % (n, len(loose)))
if not len(loose):
    raise SystemExit('没有要掉的')

# 一开始就有大半截埋在别的石头里的小碎石：放进去只会把旁边的崩飞，不要了
from scipy.spatial import Delaunay
frame = lambda i: np.stack([pose[i, 3:6], pose[i, 6:9], pose[i, 9:12]])
world = [pts[i] @ frame(i) + pose[i, :3] for i in range(n)]
size = np.array([np.linalg.norm(w.max(0) - w.min(0)) for w in world])
drop = set()
tri = {}
for i in loose:
    if size[i] > 0.34:
        continue
    probe = np.concatenate([world[i].mean(0)[None], world[i][::6]])
    for j in range(n):
        if j == i or j in drop or pose[j, 13] == 4 or size[j] < size[i] or np.linalg.norm(world[j].mean(0) - probe[0]) > (size[i] + size[j]) / 2:
            continue
        if j not in tri:
            tri[j] = Delaunay(world[j])
        if (tri[j].find_simplex(probe) >= 0).mean() > 0.18:
            drop.add(i)
            break
print('埋在别人身上、不要的碎石 %d 块' % len(drop))

import bpy
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.gravity = (0, -o.pull, 0)                                  # 我们的上是 y，直接照用，不换坐标。坠得慢一点，落地不会弹得满地都是
bpy.ops.rigidbody.world_add()
W = S.rigidbody_world
W.substeps_per_frame, W.solver_iterations = o.fine, 40         # 分得越细，一开始叠着的石头弹得越狠
W.point_cache.frame_start, W.point_cache.frame_end = 1, o.frames
S.frame_start, S.frame_end = 1, o.frames


def body(name, p, m, active, mass=1.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, q)) for q in p], [], [])
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    ob.matrix_world = m
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.rigidbody.object_add(type='ACTIVE' if active else 'PASSIVE')
    ob.select_set(False)
    r = ob.rigid_body
    r.collision_shape, r.friction, r.restitution = 'CONVEX_HULL', o.grip, 0.0
    r.use_margin, r.collision_margin = True, 0.002
    if active:
        r.mass, r.linear_damping, r.angular_damping = mass, 0.45, 0.65
    return ob


def at(q):
    return Matrix(((q[3], q[6], q[9], q[0]), (q[4], q[7], q[10], q[1]), (q[5], q[8], q[11], q[2]), (0, 0, 0, 1)))


g = 6.0
mid = float(BOX[0] + BOX[3]) / 2                                # 盒子不在正当中的（崖脚那两面墙），地面跟着盒子走
body('ground', [(mid + x, y, z) for x in (-g, g) for y in (o.ground - 0.5, o.ground) for z in (-g, g)], Matrix.Identity(4), False)
moving = {}
for i in range(n):
    q = pose[i]
    if q[13] == 4:                                              # 填的泥不算
        continue
    if i in drop:
        continue
    if q[12] > 0:
        big = pts[i].max(0) - pts[i].min(0)
        ob = moving[int(q[12])] = body('s%d' % i, pts[i] * 0.985, at(q), True, float(np.prod(big)) * 1700)
        if np.abs(q[14:17]).max() > 0:                          # 头几格按给的速度推着走，再松手
            ob.rigid_body.kinematic = True
            ob.rigid_body.keyframe_insert('kinematic', frame=1)
            for f in (1, 6):
                ob.location = [float(q[k] + q[14 + k] * (f - 1) / 24.0) for k in range(3)]
                ob.keyframe_insert('location', frame=f)
            ob.rigid_body.kinematic = False
            ob.rigid_body.keyframe_insert('kinematic', frame=6)
    else:
        body('w%d' % i, pts[i], at(q), False)
for f in range(1, o.frames + 1):
    S.frame_set(f)
    if f == o.frames - 12:
        before = {k: ob.matrix_world.copy() for k, ob in moving.items()}
rows, stir = {}, []
gone, out = 0, []
for k in sorted(moving):
    m = moving[k].matrix_world.copy()
    if m[1][3] < o.ground - 0.3 or max(abs(m[0][3] - mid), abs(m[2][3])) > o.far:      # 一开始就卡在别的石头里、弹飞了的：不要了
        m.translation = (0, -90, 0)
        gone += 1
    else:                                                       # 滚到盒子外头去的：会被盒子切一刀，也不要
        i = int(np.flatnonzero(pose[:, 12] == k)[0])
        w = pts[i] @ np.array(m.to_3x3(), np.float32).T + np.array(m.translation, np.float32)
        if (w.min(0)[[0, 2]] < BOX[[0, 2]] + 0.02).any() or (w.max(0) > BOX[3:] - 0.02).any():
            m.translation = (0, -90, 0)
            out.append(k)
    stir.append((m.translation - before[k].translation).length)
    e = [m[0][3], m[1][3] - o.sink, m[2][3]] + [m[r][c] for c in range(3) for r in range(3)]
    rows[k] = '\t{' + ', '.join('%.4ff' % x for x in e) + '},'
os.makedirs(os.path.join(HERE, 'settled'), exist_ok=True)
with open(os.path.join(HERE, 'settled', o.name + '.inc'), 'w', encoding='utf8') as h:
    h.write('// tumble.py %s 算出来的：掉下来的石头停在哪儿（正中，再是自己的右、上、前）。别手改，重跑\n{ static const float T[][12] = {\n%s\n}; settled(T, sizeof T / sizeof T[0]); }\n' % (o.name, '\n'.join(rows.get(k, '\t{0, -90.0f, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1},') for k in range(1, len(loose) + 1))))
for k, d in zip(sorted(moving), stir):
    c = moving[k].matrix_world.translation
    if 0.004 < d < 50:
        print('  第 %d 块没停稳：动了 %.3f 米，在 %.2f, %.2f, %.2f' % (k, d, *c))
xz = np.array([q for q in (moving[k].matrix_world.translation for k in sorted(moving)) if q.y > o.ground - 0.3]).reshape(-1, 3)
print('落在 x %.2f 到 %.2f，z %.2f 到 %.2f' % (xz[:, 0].min(), xz[:, 0].max(), xz[:, 2].min(), xz[:, 2].max()))
print('滚完了，%.1f 秒；弹飞不要的 %d 块，滚出盒子不要的 %d 块 %s' % (time.time() - t0, gone, len(out), out))
