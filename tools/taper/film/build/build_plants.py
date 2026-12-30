# 残亭试验房的草木：芦苇、草丛、稻茬。每样两三个样子，由引擎成片地摆。出 plants.glb。
# 一丛的根在原点，y 往上，风从右往左吹（雨也往左斜）。镜头不转，所以叶子都朝着镜头那一面铺开，薄片一张，不做厚度。
# 顶点色：红 = 离根多高（0 根，1 梢），引擎拿它算风里怎么摆；绿 = 每一根一个随机数。
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import geo
from geo import part

OUT = sys.argv[1]                      # 出到哪个文件夹


def strip(p, pts, widths, H, g, twist=0.0):
    """顺着一串点的薄片。宽度方向在画面里垂直于走向，再往里外歪一点，免得全是同一个朝向。"""
    pts = [np.asarray(q, dtype=np.float64) for q in pts]
    L, R = [], []
    for i, q in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        d = d / (np.linalg.norm(d) + 1e-9)
        s = np.array([d[1], -d[0], 0.0])
        n = np.linalg.norm(s)
        s = s / n if n > 1e-6 else np.array([1.0, 0, 0])
        s = s * math.cos(twist) + np.array([0, 0, 1.0]) * math.sin(twist)
        L.append(q - s * widths[i] / 2)
        R.append(q + s * widths[i] / 2)
    for i in range(len(pts) - 1):
        cols = []
        if widths[i + 1] < 1e-4:
            V = [L[i], R[i], pts[i + 1]]
            f = [(0, 1, 2)]
        else:
            V = [L[i], R[i], R[i + 1], L[i + 1]]
            f = [(0, 1, 2, 3)]
        for q in V:
            cols.append((min(1.0, max(0.0, q[1] / H)), g, 0.0))
        p.emit(V, f, [[(0, 0)] * len(V)], True)
        p.col[-1] = cols


def reed(p, r, x, z, H, HM, wild=1.0):
    """一根芦苇。风从右往左一直在刮：杆子往左弯，叶子不管从哪边长出来，最后都顺着风甩到左边、梢子耷下去。"""
    g = r.random()
    lean = r.uniform(-0.17, 0.02)
    bend = r.uniform(-0.34, -0.12) * wild
    n = 6
    stalk = []
    for i in range(n + 1):
        t = i / n
        stalk.append(np.array([x + (lean * t + bend * t ** 2.6) * H * 0.8, H * t * (1.0 - 0.07 * t * t), z]))
    strip(p, stalk, [0.015 - 0.009 * i / n for i in range(n + 1)], HM, g)
    k = r.randint(5, 9)
    for i in range(k):
        t = 0.10 + 0.74 * (i + r.uniform(0.0, 1.0)) / k
        j = min(n - 1, int(t * n))
        a = stalk[j] + (stalk[j + 1] - stalk[j]) * (t * n - j)
        L = r.uniform(0.26, 0.62) * (0.70 + 0.45 * math.sin(math.pi * min(1.0, t * 1.15)))
        up = r.random() < 0.30                                   # 有三成从右边长出来，再翻过去
        ang = math.radians(r.uniform(8, 34)) if up else -math.radians(r.uniform(22, 62))
        end = -math.radians(r.uniform(88, 142))                  # 梢子最后朝哪儿：往左、往下
        pts, pos = [a], a.copy()
        m = 5
        for q in range(1, m + 1):
            f = (q / m) ** (0.62 if not up else 1.15)
            th = ang + (end - ang) * f
            pos = pos + np.array([math.sin(th), math.cos(th), r.uniform(-0.05, 0.05)]) * L / m
            pts.append(pos.copy())
        w = r.uniform(0.015, 0.028)
        strip(p, pts, [w * 0.5, w, w, w * 0.75, w * 0.42, 0.0], HM, g, twist=r.uniform(-0.8, 0.8))
    if r.random() < 0.80:                                        # 穗：一根弯下来的轴，毛都让风吹到一边，像一面小旗
        a = stalk[-1]
        L = r.uniform(0.20, 0.36)
        axis, pos = [a], a.copy()
        a0 = math.radians(-r.uniform(16, 38))
        for q in range(1, 6):
            ang = a0 - math.radians(r.uniform(38, 82)) * (q / 5) ** 1.4
            pos = pos + np.array([math.sin(ang), math.cos(ang), 0.0]) * L / 5
            axis.append(pos.copy())
        strip(p, axis, [0.010, 0.020, 0.026, 0.022, 0.012, 0.0], HM, g)
        for q in range(17):
            t = (q + r.random()) / 17
            j = min(4, int(t * 5))
            b = axis[j] + (axis[j + 1] - axis[j]) * (t * 5 - j)
            d = axis[j + 1] - axis[j]
            d = d / np.linalg.norm(d)
            low = np.array([-0.55, -0.80, r.uniform(-0.25, 0.25)])               # 往左下垂
            ln = r.uniform(0.05, 0.13) * (1.0 - 0.40 * t)
            tip = b + (d * r.uniform(0.4, 1.0) + low * r.uniform(0.35, 1.0)) * ln
            strip(p, [b, tip], [0.017, 0.0], HM, g)


def build_reeds():
    for v, (cnt, seed, wide) in enumerate(((12, 3, 0.34), (7, 17, 0.26), (16, 29, 0.46), (4, 41, 0.30), (10, 53, 0.55))):
        p = part("reed_%d" % (v + 1))
        r = random.Random(seed)
        for i in range(cnt):
            reed(p, r, r.gauss(0, wide), r.uniform(-0.3, 0.3), r.uniform(1.0, 2.30) if r.random() < 0.8 else r.uniform(0.6, 1.1), 2.30, r.uniform(0.7, 1.35))


def build_grass():
    """茅草：半人高的一丛，长叶子齐刷刷往左倒，顶上几根细穗。长在荒地坡沿上，把那条平直的地平线打散。"""
    for v, (cnt, h, sp, seed) in enumerate(((34, 0.95, 0.20, 61), (26, 0.70, 0.26, 67), (44, 1.15, 0.34, 71))):
        p = part("grass_%d" % (v + 1))
        r = random.Random(seed)
        for i in range(cnt):
            L = h * r.uniform(0.55, 1.15)
            a = np.array([r.gauss(0, sp), -0.04, r.uniform(-sp, sp)])
            ang = math.radians(r.uniform(-34, 14))
            end = -math.radians(r.uniform(72, 135))
            pts, pos = [a], a.copy()
            for q in range(1, 6):
                th = ang + (end - ang) * (q / 5) ** 1.9
                pos = pos + np.array([math.sin(th), math.cos(th), r.uniform(-0.08, 0.08)]) * L / 5
                pts.append(pos.copy())
            w = r.uniform(0.008, 0.016)
            strip(p, pts, [w, w, w * 0.85, w * 0.6, w * 0.35, 0.0], h, r.random(), twist=r.uniform(-0.5, 0.5))
        for i in range(cnt // 7):                                # 细穗
            L = h * r.uniform(1.0, 1.35)
            a = np.array([r.gauss(0, sp * 0.8), -0.04, r.uniform(-sp, sp)])
            pts, pos = [a], a.copy()
            ang = math.radians(r.uniform(-14, 6))
            for q in range(1, 6):
                th = ang - math.radians(48) * (q / 5) ** 2.4
                pos = pos + np.array([math.sin(th), math.cos(th), 0.0]) * L / 5
                pts.append(pos.copy())
            strip(p, pts, [0.006, 0.006, 0.006, 0.013, 0.017, 0.0], h, r.random())


def build_tufts():
    # 草丛：贴着石缝长的，叶子往四面散，梢子耷下来
    for v, (cnt, h, sp, seed) in enumerate(((22, 0.34, 0.10, 5), (15, 0.22, 0.07, 8), (30, 0.46, 0.16, 12))):
        p = part("tuft_%d" % (v + 1))
        r = random.Random(seed)
        for i in range(cnt):
            L = h * r.uniform(0.55, 1.15)
            a = np.array([r.gauss(0, sp), -0.02, r.uniform(-sp, sp)])
            side = -1.0 if r.random() < 0.62 else 1.0
            a0 = math.radians(r.uniform(2, 34))
            drop = math.radians(r.uniform(25, 105))
            pts, pos = [a], a.copy()
            for q in range(1, 4):
                ang = a0 + drop * (q / 3) ** 1.6
                pos = pos + np.array([side * math.sin(ang), math.cos(ang), r.uniform(-0.12, 0.12)]) * L / 3
                pts.append(pos.copy())
            w = r.uniform(0.010, 0.018)
            strip(p, pts, [w, w * 0.9, w * 0.55, 0.0], h, r.random(), twist=r.uniform(-0.5, 0.5))


def build_stubble():
    # 稻茬：割过的一把，齐茬口，歪歪倒倒
    for v, (cnt, seed) in enumerate(((9, 2), (6, 6), (12, 9))):
        p = part("stubble_%d" % (v + 1))
        r = random.Random(seed)
        for i in range(cnt):
            H = r.uniform(0.12, 0.25)
            a = np.array([r.gauss(0, 0.035), -0.06, r.uniform(-0.03, 0.03)])
            tip = a + np.array([r.uniform(-0.55, 0.40) * H, H, r.uniform(-0.2, 0.2) * H])
            w = r.uniform(0.008, 0.013)
            strip(p, [a, (a + tip) / 2 + np.array([r.uniform(-0.01, 0.01), 0, 0]), tip], [w, w, w * 0.8], 0.25, r.random())
            if r.random() < 0.4:                     # 折下来的那一截
                e = tip + np.array([r.choice([-1, 1]) * H * r.uniform(0.3, 0.7), -H * r.uniform(0.1, 0.6), 0.0])
                strip(p, [tip, e], [w * 0.8, w * 0.3], 0.25, r.random())


build_reeds()
build_grass()
build_tufts()
build_stubble()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
geo.finish(bpy)
bpy.ops.export_scene.gltf(filepath=OUT + "/plants.glb", export_format="GLB", export_apply=True, export_yup=True,
                          export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
print("出到", OUT + "/plants.glb")
