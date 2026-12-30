# 残亭试验房的小件：檐下那盏风灯（木框、纸罩、小翘角盖），送行的白纸灯笼（没点，破了的）。出 props.glb。
# 每件的原点在挂绳的绳头，往下垂；引擎让它绕着绳头晃。
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import geo
from geo import part, box, tube, lathe, rot

OUT = sys.argv[1]                      # 出到哪个文件夹


def wind_lamp():
    """风灯：灯心（火苗）在绳头底下 1.05 米。木框四柱，腰上一道细横档，底下带个小斗，顶上一片四角翘的盖。"""
    f, pp = part("lamp_frame"), part("lamp_paper")
    cy = -1.05
    r = random.Random(4)
    w, h = 0.135, 0.205                                 # 半宽、半高
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(f, (sx * w, cy, sz * w), (0.018, h * 2 + 0.03, 0.018), bev=0.003, rng=r)
    for y in (-h, h):
        for s in (-1, 1):
            box(f, (0, cy + y, s * w), (w * 2 + 0.03, 0.022, 0.02), bev=0.003, rng=r)
            box(f, (s * w, cy + y, 0), (0.02, 0.022, w * 2 + 0.03), bev=0.003, rng=r)
    for s in (-1, 1):                                   # 一道细横档，别的不加：远看要的是一块整的亮
        box(f, (0, cy + 0.10, s * (w + 0.002)), (w * 2, 0.008, 0.007), bev=0.001, rng=r)
        box(f, (s * (w + 0.002), cy + 0.10, 0), (0.007, 0.008, w * 2), bev=0.001, rng=r)
    box(f, (0, cy - h - 0.022, 0), (w * 1.7, 0.022, w * 1.7), bev=0.004, rng=r)
    # 盖：四坡，角往上翘
    n = 7
    R = 0.23
    def cap(u, v):                                      # u,v 在 -1..1
        x, z = u * R, v * R
        t = 1.0 - max(abs(u), abs(v))
        y = cy + h + 0.018 + 0.085 * t ** 0.8 + 0.040 * (abs(u) * abs(v)) ** 2.2
        return np.array([x * (1 + 0.10 * (abs(u) * abs(v)) ** 3), y, z * (1 + 0.10 * (abs(u) * abs(v)) ** 3)])
    for i in range(n):
        for k in range(n):
            q = [cap(-1 + 2 * a / n, -1 + 2 * b / n) for a, b in ((i, k + 1), (i + 1, k + 1), (i + 1, k), (i, k))]
            f.emit(q, [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]], True)
            f.emit([p - np.array([0, 0.008, 0]) for p in q], [(3, 2, 1, 0)], [[(0, 0), (1, 0), (1, 1), (0, 1)]], True)
    lathe(f, (0, cy + h + 0.10, 0), [(0.03, 0.0), (0.036, 0.018), (0.018, 0.035), (0.0, 0.05)], n=8)
    ring = [np.array([math.cos(a) * 0.035, cy + h + 0.175 + math.sin(a) * 0.035, 0]) for a in np.linspace(-math.pi / 2, 1.5 * math.pi, 9)]
    tube(f, ring, 0.004, n=5, caps=(False, False))
    tube(f, [(0, 0.10, 0), (0.004, cy * 0.4, 0), (0, cy + h + 0.21, 0)], 0.0045, n=5)
    # 纸：四面，微微鼓；朝镜头那面右下角破了一块，看得见火苗
    m = 6
    for side in range(4):
        a = side * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        for i in range(m):
            for k in range(m):
                if side == 0 and i >= 4 and k <= 1:
                    continue
                P, uv = [], []
                for (p, q) in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)):
                    u, v = -1 + 2 * p / m, -1 + 2 * q / m
                    d = w - 0.004 + 0.010 * (1 - u * u) * (1 - v * v)
                    x, z = u * (w - 0.006), d
                    P.append(np.array([x * ca + z * sa, cy + v * (h - 0.006), -x * sa + z * ca]))
                    uv.append(((u + 1) / 2, (v + 1) / 2))
                pp.emit(P, [(0, 1, 2, 3)], [uv], True)


def paper_lantern(name, seed, R, H, drop, torn, squash=0.0):
    """送行的白纸灯笼：竹篾一圈一圈，纸绷在外头，破了几块；上下两道黑木圈，底下一绺穗子。"""
    paper, wood = part(name), part(name + "_wood")
    r = random.Random(seed)
    n, m = 16, 10
    V = np.zeros((m + 1, n, 3))
    for j in range(m + 1):
        t = j / m
        a = math.pi * (0.13 + 0.74 * t)
        rr = R * math.sin(a) ** 0.8
        if j % 2:
            rr *= 0.965                                 # 两道篾子中间的纸往里瘪一点
        for i in range(n):
            th = 2 * math.pi * i / n
            k = 1.0 - squash * max(0.0, math.cos(th - 0.6)) * math.sin(math.pi * t)
            V[j, i] = (math.cos(th) * rr * k, -drop - H * t, math.sin(th) * rr * k)
    holes = set()
    for _ in range(torn):
        cj, ci = r.randint(2, m - 3), r.randint(0, n - 1)
        for _ in range(r.randint(3, 8)):
            holes.add((cj, ci % n))
            cj = min(m - 1, max(0, cj + r.choice((-1, 0, 1))))
            ci += r.choice((-1, 0, 1))
    for j in range(m):
        for i in range(n):
            if (j, i) in holes:
                continue
            i2 = (i + 1) % n
            P = [V[j + 1, i], V[j, i], V[j, i2], V[j + 1, i2]]
            paper.emit(P, [(0, 1, 2, 3)], [[(i / n, (j + 1) / m), (i / n, j / m), ((i + 1) / n, j / m), ((i + 1) / n, (j + 1) / m)]], True)
    for j in range(2, m - 1, 2):                        # 破口里露出来的篾子
        if any(h[0] in (j, j - 1) for h in holes):
            ring = [V[j, i % n] * np.array([0.985, 1, 0.985]) for i in range(n + 1)]
            tube(wood, ring, 0.0035, n=4, caps=(False, False))
    top, bot = V[0, 0][0], V[m, 0][0]
    lathe(wood, (0, -drop - 0.005, 0), [(top * 0.92, 0.0), (top * 1.06, 0.0), (top * 1.06, 0.03), (top * 0.92, 0.03)], n=12)
    lathe(wood, (0, -drop - H - 0.028, 0), [(bot * 0.92, 0.0), (bot * 1.06, 0.0), (bot * 1.06, 0.03), (bot * 0.92, 0.03)], n=12)
    tube(wood, [(0, 0.05, 0), (0, -drop, 0)], 0.0045, n=5)
    for k in range(7):                                  # 穗子
        a = r.uniform(0, 2 * math.pi)
        e = np.array([math.cos(a) * 0.022 + r.uniform(-0.02, 0.0), -drop - H - r.uniform(0.18, 0.30), math.sin(a) * 0.02])
        tube(wood, [np.array([math.cos(a) * 0.008, -drop - H - 0.02, math.sin(a) * 0.008]), e], [0.005, 0.003], n=3, caps=(False, False))


wind_lamp()
paper_lantern("paper_a", 3, 0.185, 0.40, 0.22, 1)
paper_lantern("paper_b", 8, 0.165, 0.36, 0.34, 3)
paper_lantern("paper_c", 21, 0.185, 0.38, 0.05, 2, squash=0.55)          # 掉在地上压瘪的那只
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
geo.finish(bpy)
bpy.ops.export_scene.gltf(filepath=OUT + "/props.glb", export_format="GLB", export_apply=True, export_yup=True,
                          export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
print("出到", OUT + "/props.glb")
