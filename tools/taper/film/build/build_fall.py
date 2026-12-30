# 塌石试验间（taper/rooms/fall/）自己的模型：路、路后头的地、塌下来的一堆大石板、右后的崖、远处一片淡崖。
# 坐标：村里 x 减 186、y 加 0.87；路面 y 0；人走在 z 0；镜头在 +z。石板是占位，正式的由崖壁那条串做。
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, noise as mn
import geo
from geo import part, box, rot, quad

OUT = sys.argv[1]
X0, X1 = -26.0, 22.0
FRONT, BACK, WATER = 1.75, -2.4, -0.31


def nz(x, y, s=1.0, o=0.0):
    return mn.noise(Vector((x * s + o, y * s - o, o * 0.7)))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lip(x):
    gone = 0.9 * smooth((x + 5.9) / 0.5) * smooth((-4.4 - x) / 0.6)
    return max(0.0, gone + 0.14 + 0.24 * nz(x, 0, 0.6, 20.0) + 0.12 * nz(x, 0, 2.1, 21.0))


def sheet(p, us, vs, at, uv=lambda q: (q[0], q[2])):
    G = [[np.array(at(u, v)) for v in vs] for u in us]
    for i in range(len(us) - 1):
        for k in range(len(vs) - 1):
            P = [G[i][k + 1], G[i + 1][k + 1], G[i + 1][k], G[i][k]]
            p.emit(P, [(0, 1, 2, 3)], [[uv(q) for q in P]], True)
            p.col[-1] = [(1.0, 1.0, 1.0)] * 4


def slab(name, x, y, L, T, deg, z, D, seed, rough=1.0, shape=None):
    """shape 给了就照那个外形切（一圈点，x 顺着板子、y 是厚，都按米），不削角。一块塌下来的大石板：先削成几个面的棱角块，再切细、推出石面。L 长、T 厚、D 前后、deg 往右抬几度。"""
    r = random.Random(seed)
    bm = bmesh.new()
    if shape:
        ring = [[bm.verts.new((u + r.uniform(-0.05, 0.05), v + r.uniform(-0.04, 0.04), f * D / 2 * (1 - r.uniform(0.0, 0.25)))) for u, v in shape] for f in (1, -1)]
        bm.faces.new(ring[0])
        bm.faces.new(ring[1][::-1])
        for i in range(len(shape)):
            k = (i + 1) % len(shape)
            bm.faces.new((ring[0][k], ring[0][i], ring[1][i], ring[1][k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    else:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for _ in range(3):                    # 每个角削掉一点，削得不一样多
                        c = [r.uniform(0.0, 0.34), r.uniform(0.0, 0.40), r.uniform(0.0, 0.34)]
                        c[r.randrange(3)] = 0.0
                        bm.verts.new((sx * L / 2 * (1 - c[0]), sy * T / 2 * (1 - c[1]), sz * D / 2 * (1 - c[2])))
        bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    a = math.radians(deg)
    M = Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(r.uniform(-0.22, 0.22), 4, "Y") @ Matrix.Rotation(r.uniform(-0.12, 0.12), 4, "X")
    bm.normal_update()
    turn = M.to_3x3()
    rim = bm.edges.layers.int.new("rim")              # 朝右上、镜头看得见的棱，等会儿贴一条湿亮
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.42:
            n = [turn @ f.normal for f in e.link_faces]
            if max(q.z for q in n) > 0.35 and max(q.x * 0.55 + q.y * 0.83 for q in n) > 0.55:
                e[rim] = 1
    for _ in range(7):
        long = [e for e in bm.edges if e.calc_length() > 0.34]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    o = Vector((seed * 7.3, seed * 3.1, seed * 1.7))
    move = {}
    for v in bm.verts:
        p = v.co
        lay = p.y * 2.6 + 0.8 * mn.noise(p * 0.5 + o)                     # 一层一层的石理，顺着板子的长边
        step = lay - math.floor(lay)
        side = 1.0 - abs(v.normal.y)
        d = 0.16 * mn.fractal(p * 0.8 + o, 0.9, 2.1, 4) + side * (0.13 * smooth(step / 0.25) - 0.13) - 0.20 * max(0.0, mn.noise(p * 1.1 + o * 2) - 0.25)
        move[v] = v.normal * d * rough
    for v, d in move.items():
        v.co += d
    bm.normal_update()
    wet(bm, rim, M, o)
    bm.verts.index_update()
    V = [np.array(M @ v.co) for v in bm.verts]
    for q in V:                                       # 水底下只留一点，不然倒影里一大块黑
        q[1] = max(q[1], WATER - 0.2) if q[2] > FRONT - 0.4 else max(q[1], -0.6)
    F = [tuple(w.index for w in f.verts) for f in bm.faces]
    p = part(name)
    p.emit(V, F, [[(V[i][0], V[i][1]) for i in f] for f in F], True)
    for k in range(len(F)):
        p.col[-1 - k] = [(1.0, 1.0, 1.0)] * 3
    bm.free()


def wet(bm, rim, M, o):
    """棱上的湿亮：一粒一粒碎的小亮片，两三指宽，有的地方密有的地方没有。连成带子就成了描边。"""
    p, turn, r = part("wet"), M.to_3x3(), random.Random(int(o.x * 10))
    for e in bm.edges:
        if not e[rim] or not e.link_faces:
            continue
        f = max(e.link_faces, key=lambda g: (turn @ g.normal).z)
        n = turn @ f.normal
        A, B = (M @ v.co for v in e.verts)
        if n.z < 0.1 or min(A.y, B.y) < 0.1 or (B - A).length < 0.02:
            continue
        t = (B - A).normalized()
        d = t.cross(n).normalized()
        if d.dot(M @ f.calc_center_median() - A) < 0:
            d = -d
        for _ in range(int((B - A).length / 0.008)):
            q = A.lerp(B, r.random())
            thick = smooth((mn.noise(q * 0.9 + o) + 0.05) / 0.35)      # 哪一段有水
            if r.random() > thick:
                continue
            q = q + d * (0.07 * thick * r.random() ** 2) + n * 0.014
            l, w = r.uniform(0.02, 0.10), r.uniform(0.008, 0.026)
            u = (t + d * r.uniform(-0.25, 0.25)).normalized()
            v = n.cross(u)
            P = [np.array(q + u * a * l + v * c * w) for a, c in ((-0.5, -0.2), (0.1, -0.5), (0.5, 0.1), (-0.1, 0.5))]
            p.emit(P, [(0, 1, 2, 3)], [[(k[0], k[1]) for k in P]], False)
            p.col[-1] = [(1.0, 1.0, 1.0)] * 4


def ground():
    sheet(part("road"), np.linspace(X0, 5.0, 120), np.linspace(BACK, FRONT, 13),
          lambda x, z: (x, 0.014 * nz(x, z, 0.8, 40.0) + 0.010 * nz(x, z, 2.7, 41.0) - 0.012 - 0.07 * smooth((z + 0.2) / 0.5), z - lip(x) * smooth((z - 0.4) / (FRONT - 0.4))))

    def back(x, u):
        y = -0.05 + (0.05 + 0.30 * max(0.0, nz(x, 0, 0.33, 50.0))) * smooth(u / 0.35) + 0.07 * nz(x, u * 6, 1.7, 51.0) * smooth(u / 0.2) - 1.2 * smooth((u - 0.6) / 0.4)
        return (x, y, BACK + 0.25 - 4.0 * u + 0.25 * nz(x, 0, 0.7, 52.0))
    sheet(part("ground"), np.linspace(X0, X1, 160), np.linspace(0, 1, 16), back)

    def front(x, v):                                  # 路沿下头那一截，到水面底下为止
        y = -0.06 - (0.06 - WATER + 0.2) * v
        return (x, y, FRONT - lip(x) + 0.42 * v + 0.20 * nz(x, v * 2, 0.9, 60.0) * smooth(v * 3) + 0.10 * nz(x, v * 3, 2.6, 61.0) * smooth(v * 3))
    sheet(part("mud"), np.linspace(X0, X1, 190), np.linspace(0, 1, 8), front)


SLABS = [  # 主美小样里那几块，x、y 是当中，每块歪的方向不一样；顶上两块当中漏一条天。当间那块大的左脸直上直下，从路面到一米八，爬不上去
    (8.3, 4.3, 5.0, 1.9, 24, -2.4, 2.8), (5.7, 1.5, 5.8, 1.9, -17, -1.7, 2.4),
    (10.4, 1.9, 4.8, 3.4, 38, -1.0, 3.0), (3.4, 0.25, 2.6, 1.0, -8, 0.6, 1.4), (7.0, 0.25, 3.8, 1.3, 10, 0.5, 2.2),
    (11.6, 0.6, 5.0, 2.4, -6, 0.2, 3.2), (4.9, 0.0, 2.2, 0.7, 24, 1.2, 1.3), (9.0, -0.1, 3.0, 0.8, -10, 1.6, 1.4),
]


def cliff(name, ridge, xs, z, low, lean, seed, rough):
    def at(x, v):
        top = ridge(x)
        y = low + (top - low) * v
        f = rough * (1.5 * mn.fractal(Vector((x * 0.22 + y * 0.05, y * 0.05, seed)), 0.9, 2.1, 5) + 0.6 * mn.fractal(Vector((x * 0.06, y * 0.4 + x * 0.1, seed + 4)), 0.9, 2.0, 4))
        return (x, y, z - lean * v + f)
    sheet(part(name), xs, np.linspace(1, 0, 50), at, uv=lambda q: (q[0], q[1]))


def interp(line):
    a = np.array(line)
    return lambda x: float(np.interp(x, a[:, 0], a[:, 1])) + 0.3 * mn.fractal(Vector((x * 0.5, 2.0, a[0][1])), 0.9, 2.1, 4)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
ground()
for i, (x, y, L, T, a, z, D) in enumerate(SLABS, 1):
    slab("slab_back" if z < -2.2 else "slab", x, y, L, T, a, z, D, 50 + i)
# 当中斜立的那块：顶头断成斜茬，右边缺一口，左边中间一级台阶，越往上越窄。别做成两边平行的长方，像碑
slab("slab_back", 3.2, 2.7, 5.4, 1.35, 55, -3.0, 2.0, 50, 0.55, [(-2.9, -0.95), (0.35, -0.78), (0.75, -0.30), (1.35, -0.18), (1.55, -0.46), (1.95, -0.42), (2.30, -0.02), (2.55, 0.05), (3.15, 0.58), (1.30, 0.66), (1.12, 1.02), (-2.9, 1.25)])
slab("slab_plug", 8.0, 2.75, 4.8, 1.5, 17, -3.3, 0.9, 77)        # 最右那块底下的缝堵黑，亮的只留当中一条
slab("slab", 2.45, 0.92, 2.9, 2.1, 5, -1.5, 2.2, 63, 1.35)
slab("slab", 5.2, 0.7, 2.8, 1.7, -7, -1.9, 1.6, 71)          # 堵上底下那个方洞
cliff("cliff_near", interp([(6.4, -0.5), (6.7, 2.0), (6.9, 4.6), (7.6, 5.6), (8.6, 7.2), (10.2, 7.9), (13.6, 10.0), (20, 12.0)]), np.linspace(6.4, 20, 70), -5.6, -0.6, 1.0, 9.0, 0.35)
# 远处那片，画面里的高低照小样；z -28 离得远，坐标要放大到两倍上下
cliff("cliff_far", interp([(-60, 2.0), (-36, 3.0), (-26, 4.2), (-18, 8.6), (-12, 10.0), (-4, 15.5), (4, 19.5), (30, 24.0)]), np.linspace(-60, 40, 170), -28.0, -8.0, 5.0, 5.0, 1.0)
geo.finish(bpy)
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT + "/fall.glb", export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT",
                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
