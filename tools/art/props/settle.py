#!/usr/bin/env python3
"""让一堆散的真的落一遍、滚一遍：settle.py rock_spill [--frames 300] [--sink 0.02] [--floor 0] [--wall 0] [--ground 1.2]
.cpp 里 toss() 把每块放在半空（loose.hpp 的 PILE），这里拿 Blender 的刚体算它们怎么停，写进 settled/<名字>.inc。
改了石头的大小、多少、从哪儿掉，就重跑一遍。kind = 2 的那块不动（斜靠着墙的大石头，自己先摆好），别的往它身上滚。sink = 停稳以后各往下陷自己多高的几成（陷在泥里，不是摆在地上；七厘米以下的陷两倍，不然像撒的弹珠）。"""
import argparse, time
import numpy as np
from lib import *

a = argparse.ArgumentParser()
a.add_argument('name'); a.add_argument('--frames', type=int, default=320); a.add_argument('--sink', type=float, default=0.16); a.add_argument('--grip', type=float, default=0.85); a.add_argument('--damp', type=float, default=0.35)
a.add_argument('--pull', type=float, default=5.0); a.add_argument('--far', type=float, default=9.0); a.add_argument('--fine', type=int, default=10)
a.add_argument('--wall', type=float, default=None, help='背后有一堵墙，墙面在 z 多少：贴墙根的碎石溜用')
a.add_argument('--ground', type=float, default=0, help='地不是平的：.cpp 里写 bump(x, z) 给高低，这里填方圆多少米')
o = a.parse_args()
t0 = time.time()
inc = os.path.join(HERE, 'settled', o.name + '.inc')
os.makedirs(os.path.dirname(inc), exist_ok=True)
if not os.path.exists(inc):
    open(inc, 'w').write('static const int SETTLED_N = 0; static const float SETTLED[1][12] = {};\n')
subprocess.run([os.path.join(HERE, 'build.sh'), o.name], check=True)
L = C.CDLL(os.path.join(OUT, o.name + '.so'))
L.pile_out.argtypes = [F, F, C.c_int, C.c_int]
DIRS, MOST = 160, 2000
pose, pts = np.zeros(MOST * 16, np.float32), np.zeros(MOST * DIRS * 3, np.float32)
n = L.pile_out(pose, pts, DIRS, MOST)
pose, pts = pose.reshape(-1, 16)[:n], pts.reshape(-1, DIRS, 3)[:n]
print('%d 块' % n)

import bpy
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.gravity = (0, -o.pull, 0)                                  # 我们的上是 y，直接照用
bpy.ops.rigidbody.world_add()
W = S.rigidbody_world
W.substeps_per_frame, W.solver_iterations = o.fine, 40
W.point_cache.frame_start, W.point_cache.frame_end = 1, o.frames
S.frame_start, S.frame_end = 1, o.frames


def body(name, p, m, mass=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, q)) for q in p], [], [])
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    ob.matrix_world = m
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.rigidbody.object_add(type='ACTIVE' if mass else 'PASSIVE')
    ob.select_set(False)
    r = ob.rigid_body
    r.collision_shape, r.friction, r.restitution, r.use_margin, r.collision_margin = 'CONVEX_HULL', o.grip, 0.0, True, 0.001
    if mass:
        r.mass, r.linear_damping, r.angular_damping = mass, o.damp, min(0.95, o.damp + 0.30)
    return ob


g = 8.0
if o.ground:                                                 # 有高低的地：一张网，不是一块板
    L.bump.argtypes, L.bump.restype = [C.c_float, C.c_float], C.c_float
    m = 160
    k = np.linspace(-o.ground, o.ground, m)
    p = [(float(x), float(L.bump(float(x), float(z))), float(z)) for z in k for x in k]
    q = [(j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1) for j in range(m - 1) for i in range(m - 1)]
    me = bpy.data.meshes.new('ground'); me.from_pydata(p, [], q)
    ob = bpy.data.objects.new('ground', me); S.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.rigidbody.object_add(type='PASSIVE'); ob.select_set(False)
    r = ob.rigid_body
    r.collision_shape, r.mesh_source, r.friction, r.restitution, r.use_margin, r.collision_margin = 'MESH', 'BASE', o.grip, 0.0, True, 0.001
    body('below', [(x, y, z) for x in (-g, g) for y in (-0.6, -0.1) for z in (-g, g)], Matrix.Identity(4))
else:
    body('ground', [(x, y, z) for x in (-g, g) for y in (-0.5, 0.0) for z in (-g, g)], Matrix.Identity(4))
if o.wall is not None:
    body('wall', [(x, y, z) for x in (-g, g) for y in (-0.5, 4.0) for z in (o.wall - 0.5, o.wall)], Matrix.Identity(4))
moving = []
for i, q in enumerate(pose):
    ob = body('s%d' % i, pts[i], Matrix(((q[3], q[6], q[9], q[0]), (q[4], q[7], q[10], q[1]), (q[5], q[8], q[11], q[2]), (0, 0, 0, 1))), max(float(q[15]), 0.02) if q[15] > 0 else 0.0)
    if q[15] > 0 and np.abs(q[12:15]).max() > 0:                          # 头几格按给的速度推着走，再松手
        ob.rigid_body.kinematic = True
        ob.rigid_body.keyframe_insert('kinematic', frame=1)
        for f in (1, 5):
            ob.location = [float(q[k] + q[12 + k] * (f - 1) / 24.0) for k in range(3)]
            ob.keyframe_insert('location', frame=f)
        ob.rigid_body.kinematic = False
        ob.rigid_body.keyframe_insert('kinematic', frame=5)
    moving.append(ob)
for f in range(1, o.frames + 1):
    S.frame_set(f)
    if f == o.frames - 12:
        before = [ob.matrix_world.copy() for ob in moving]
rows, still, lost = [], 0, 0
for i, ob in enumerate(moving):
    m = ob.matrix_world
    if max(abs(m[0][3]), abs(m[2][3])) > o.far or m[1][3] < -0.3:
        rows.append('{0, -90, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1}'); lost += 1
        continue
    still += (m.translation - before[i].translation).length < 0.002
    w = pts[i] @ np.array(m.to_3x3(), np.float32).T
    e = [m[0][3], m[1][3] - (0.0 if pose[i][15] <= 0 else o.sink * (2.0 if np.ptp(w[:, 1]) < 0.07 else 1.0)) * float(np.ptp(w[:, 1])), m[2][3]] + [m[r][c] for c in range(3) for r in range(3)]
    rows.append('{' + ', '.join('%.4ff' % x for x in e) + '}')
with open(inc, 'w', encoding='utf8') as h:
    h.write('// settle.py %s 算出来的：每块停在哪儿（正中，再是自己的右、上、前）。别手改，重跑\nstatic const int SETTLED_N = %d;\nstatic const float SETTLED[][12] = {\n\t%s\n};\n' % (o.name, n, ',\n\t'.join(rows)))
P = np.array([ob.matrix_world.translation for ob in moving])
print('停稳了 %d 块，弹没影的 %d 块；x %.2f 到 %.2f，y 到 %.2f，z %.2f 到 %.2f；%.1f 秒' % (still, lost, P[:, 0].min(), P[:, 0].max(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max(), time.time() - t0))
