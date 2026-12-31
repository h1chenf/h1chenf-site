# 崖脚前一间（taper/rooms/shore/）自己的模型：台阶脚往右的路、路后头的矮岸、路前头那截、左后远远一片崖。大块的石头、台阶、树都是别的串做的成品。
# 坐标：第一章底图 x 减 119、y 加 0.87；路面 y 0；人走在 z 0；镜头在 +z。路、岸、水跟崖边路那间（build_edge.py）是同一处。
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, noise as mn
import geo
from geo import part

OUT = sys.argv[1]
X0, X1 = -3.15, 24.0                 # 台阶的下半截到 x -3 为止，路从那儿接过来
FRONT, BACK, WATER = 1.75, -2.5, -0.38
EDGE = 13.0                          # 崖边路那间的 x = 这里的 x + 13：同一条路，缺口、起伏用同一处的数


def nz(x, y, s=1.0, o=0.0):
    return mn.noise(Vector((x * s + o, y * s - o, o * 0.7)))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lip(x):
    """路前沿往里缺多少。"""
    x += EDGE + 50
    return max(0.0, 0.16 + 0.22 * nz(x, 0, 0.6, 20.0) + 0.12 * nz(x, 0, 2.1, 21.0))


def sheet(p, us, vs, at, uv=lambda q: (q[0], q[2])):
    G = [[np.array(at(u, v)) for v in vs] for u in us]
    for i in range(len(us) - 1):
        for k in range(len(vs) - 1):
            P = [G[i][k + 1], G[i + 1][k + 1], G[i + 1][k], G[i][k]]
            p.emit(P, [(0, 1, 2, 3)], [[uv(q) for q in P]], True)
            p.col[-1] = [(1.0, 1.0, 1.0)] * 4


def ground():
    sheet(part("road"), np.linspace(X0, X1, 130), np.linspace(BACK, FRONT, 12),
          lambda x, z: (x, 0.014 * nz(x + EDGE, z, 0.8, 42.0) + 0.010 * nz(x + EDGE, z, 2.7, 43.0) - 0.012, z - lip(x) * smooth((z - 0.6) / 1.2)))

    # 路后头：从台阶脚往右让开三米才起一道矮岸，起头那段压得很低，人的小腿后头是水和雾
    def back(x, u):
        rise = smooth((x + 0.5) / 5.0)
        y = -0.04 + (0.30 * max(0.0, nz(x + EDGE, 0, 0.35, 55.0)) - 0.02) * rise * smooth(u / 0.3) + 0.06 * nz(x + EDGE, u * 6, 1.7, 51.0) - 0.9 * smooth((u - 0.5) / 0.5) - 0.55 * (1 - rise)
        y = max(y, WATER - 0.18)              # 左头伸进水里，也只到水面底下一点：再深，水里会倒着映出一大块黑
        return (x, y, BACK + 0.15 - 2.6 * u + 0.25 * nz(x + EDGE, 0, 0.7, 52.0))
    sheet(part("ground"), np.linspace(-0.5, X1, 110), np.linspace(0, 0.75, 10), back)

    # 路前头那截，到水面底下二十厘米为止：再深，水里会倒着映出一大块黑
    sheet(part("under"), np.linspace(X0, X1, 170), np.linspace(0, 1, 8),
          lambda x, v: (x, -0.05 - (0.15 - WATER) * v, FRONT - lip(x) + 0.42 * v + 0.20 * nz(x, v * 2, 0.9, 60.0) * smooth(v * 3) + 0.10 * nz(x, v * 3, 2.6, 61.0) * smooth(v * 3)))


def interp(line):
    a = np.array(line)
    return lambda x: float(np.interp(x, a[:, 0], a[:, 1]))


def far_left():
    """左后远远那片崖，从左上往右下，跟崖边路那间左边的是同一座。"""
    ridge = interp([(-52, 24.0), (-36, 18.4), (-30.5, 15.6), (-27.0, 14.9), (-24.0, 12.0), (-20.8, 11.0), (-18.4, 10.2), (-16.4, 8.3), (-13.0, 7.5), (-11.4, 6.2), (-7.6, 5.3), (-5.4, 4.1), (-1.0, 3.3), (1.2, 2.3), (5.0, 1.7), (7.5, 0.3), (12.0, -1.6), (18, -5.0)])

    def at(x, v):
        top = ridge(x) + 0.42 * mn.fractal(Vector((x * 0.55, 2.0, 0.0)), 0.8, 2.1, 5)
        y = -6.0 + (top + 6.0) * v
        f = 1.5 * mn.fractal(Vector((x * 0.22 + y * 0.05, y * 0.05, 5.0)), 0.9, 2.1, 5) + 0.6 * mn.fractal(Vector((x * 0.06, y * 0.4 + x * 0.1, 9.0)), 0.9, 2.0, 4)
        return (x, y, -34.0 - 6.0 * v + f)
    sheet(part("cliff_left"), np.linspace(-52, 18, 220), np.linspace(1, 0, 50), at, uv=lambda q: (q[0], q[1]))


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
ground()
far_left()
geo.finish(bpy)
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT + "/shore.glb", export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT",
                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
