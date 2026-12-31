# 崖边路试验间（taper/rooms/edge/）自己的模型：路、路后头的地、下崖的十七级台阶、路底下那一整块黑崖（中间掏空一口）、两片远崖。
# 坐标：村里 x 减 106、y 减 2.33；路面 y 0；人走在 z 0；镜头在 +z。大块的崖和台阶是占位，正式的由崖壁、石阶那两条串做。
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, noise as mn
import geo
from geo import part, box, rot, quad

OUT = sys.argv[1]
rng = random.Random(11)
X0, X1 = -40.0, 34.0
TOP, FOOT, DROP, STEPS = 4.6, 9.4, 3.2, 17          # 台阶从哪儿下、到哪儿、下多少、几级（跟第一章一样）
FRONT, BACK, WATER = 1.95, -2.9, -3.58


def nz(x, y, s=1.0, o=0.0):
    return mn.noise(Vector((x * s + o, y * s - o, o * 0.7)))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lip(x):
    """路前沿往里缺多少：零星啃掉一点，不是一条直线。"""
    gone = 1.15 * smooth((x + 8.6) / 0.5) * smooth((-6.9 - x) / 0.6)          # 这儿整块掉了
    return max(0.0, gone + 0.16 + 0.22 * nz(x, 0, 0.6, 20.0) + 0.12 * nz(x, 0, 2.1, 21.0))


def face(p, a, b, c, d, uv=lambda q: (q[0], q[2])):
    P = [a, b, c, d]
    p.emit(P, [(0, 1, 2, 3)], [[uv(q) for q in P]], True)
    p.col[-1] = [(1.0, 1.0, 1.0)] * 4


def sheet(p, us, vs, at, uv=lambda q: (q[0], q[2]), keep=None):
    G = [[np.array(at(u, v)) for v in vs] for u in us]
    for i in range(len(us) - 1):
        for k in range(len(vs) - 1):
            if keep is None or keep(0.5 * (us[i] + us[i + 1]), 0.5 * (vs[k] + vs[k + 1])):
                face(p, G[i][k + 1], G[i + 1][k + 1], G[i + 1][k], G[i][k], uv)


def ground():
    sheet(part("road"), np.linspace(X0, TOP, 150), np.linspace(BACK + 0.4, FRONT, 13),
          lambda x, z: (x, 0.014 * nz(x, z, 0.8, 40.0) + 0.010 * nz(x, z, 2.7, 41.0) - 0.012 - 0.07 * smooth((z + 0.2) / 0.5), z - lip(x) * smooth((z - 0.6) / (FRONT - 0.6))))

    # 台阶底下的路，一直通到右边（崖脚那间接着走）
    sheet(part("road_low"), np.linspace(FOOT - 0.15, X1, 100), np.linspace(BACK + 0.4, 1.75, 11),
          lambda x, z: (x, -DROP + 0.014 * nz(x, z, 0.8, 42.0) + 0.010 * nz(x, z, 2.7, 43.0) - 0.012, z - lip(x + 50) * smooth((z - 0.6) / 1.2)))
    sheet(part("ground"), np.linspace(16.2, X1, 80), np.linspace(0, 0.75, 10),        # 从枯树抱着的那块石头后头才起：左头露在水上，涂黑了像一条大鱼的尾巴
         
          lambda x, u: (x, -DROP - 0.04 + (0.34 * max(0.0, nz(x, 0, 0.35, 55.0)) - 0.04) * smooth(u / 0.3) + 0.06 * nz(x, u * 6, 1.7, 51.0) - 0.9 * smooth((u - 0.5) / 0.5) - 0.22 * smooth((13.4 - x) / 1.0), BACK + 0.55 - 2.6 * u + 0.25 * nz(x, 0, 0.7, 52.0)))

    # 路后头：一道矮土坎，坎后头就断了，不留第二条横线
    def back(x, u):
        z = BACK + 0.55 - 4.2 * u
        y = -0.04 + (0.05 + 0.13 * (1 - smooth((x + 8.6) / 1.4) * smooth((-1.6 - x) / 1.0))) * smooth(u / 0.35) + 0.10 * nz(x, u * 3, 0.45, 50.0) * smooth(u / 0.3) + 0.07 * nz(x, u * 6, 1.7, 51.0) * smooth(u / 0.2)
        y -= 1.5 * smooth((u - 0.62) / 0.38)
        y -= 1.0 * smooth((x - 3.2) / 2.2) * smooth(u / 0.4)            # 到台阶口这道坎就没了，右边敞开
        return (x, y, z + 0.25 * nz(x, 0, 0.7, 52.0))
    sheet(part("ground"), np.linspace(X0, TOP - 0.1, 170), np.linspace(0, 1, 16), back)


def steps():
    p = part("steps")
    w, h = (FOOT - TOP) / STEPS, DROP / STEPS
    r = random.Random(3)
    for i in range(STEPS):
        x, y = TOP + w * i, -h * i                 # 这一级的尖角在右上：右边缘 x + w，高 y - h 那条直线上
        ty = y - h
        # 踩人的那一截（z -0.6 往前）平平整整；后头和外侧歪、缺
        z = FRONT - 0.15 - r.uniform(0.0, 0.30)
        box(p, (x + w / 2 - 0.02, ty - 0.22, (z - 0.6) / 2), (w + 0.05, 0.44, z + 0.6), bev=0.022, rng=r, jit=0.008, col=(1, 1, 1))
        z = -0.6
        while z > BACK + r.uniform(0.0, 0.5):
            d = r.uniform(0.6, 1.4)
            if r.random() > 0.12:
                box(p, (x + w / 2 - 0.02, ty - 0.24 - r.uniform(0.0, 0.05), z - d / 2), (w + 0.05, 0.46, d - 0.03), R=rot(rz=r.uniform(-4, 4), rx=r.uniform(-3, 3)), bev=0.035, rng=r, jit=0.02, col=(1, 1, 1))
            z -= d


def crest(x):
    """黑崖的上沿：路底下是平的，跟着台阶斜下去，到底以后是一条矮矮的路沿，前头就是水。"""
    if x < TOP:
        return -0.05
    if x < FOOT:
        return -0.05 - DROP * (x - TOP) / (FOOT - TOP) - 0.16
    return -DROP - 0.05 - 0.10 * smooth(0.5 + 1.5 * nz(x, 0, 0.8, 30.0))


HOLE = [(-10.6, -9.0), (-10.4, -3.4), (-10.0, -2.2), (-9.2, -1.55), (-8.1, -1.25), (-6.4, -1.35), (-5.2, -1.75), (-3.8, -1.8), (-2.6, -2.35), (-1.2, -2.5), (0.0, -3.0), (1.1, -3.55), (1.7, -9.0)]


HANG = [(-8.75, -7.75, 0.42, 0.10), (-5.9, -4.6, 0.55, -0.14), (-3.1, -2.35, 0.34, 0.08)]          # 耷拉下来的石板：从哪到哪、垂多少、底边歪多少。上沿一条顺溜的弧看着像桥洞


def roof(x):
    hang = sum((d + t * (x - (a + b) / 2)) * smooth((x - a) / 0.09) * smooth((b - x) / 0.09) for a, b, d, t in HANG)
    for (a, ya), (b, yb) in zip(HOLE, HOLE[1:]):
        if a <= x <= b:
            return ya + (yb - ya) * (x - a) / (b - a) + 0.10 * nz(x, 0, 2.4, 33.0) + 0.05 * nz(x, 0, 6.0, 34.0) - hang
    return -99.0


def under():
    p = part("under")

    # 前脸：斜着往右下的石层（跟台阶一个斜度），一层一层错开，上缘能挂一点光。
    # 网格的横排顺着石层走，不然斜的棱在横平竖直的格子上会锯成一溜小台阶
    r = random.Random(21)
    rows, c = [], -17.0
    while c < 14.0:
        h, deep = r.uniform(0.45, 1.5), r.uniform(0.10, 0.42)
        rows += [(c, 0.0), (c + 0.05, 0.6 * deep), (c + 0.14, deep), (c + h * 0.55, deep * 0.75), (c + h - 0.06, deep * 0.25)]
        c += h
    xs = np.linspace(-16.0, 24.0, 320)
    G = []
    for x in xs:
        col, top, low = [], crest(x), max(WATER - 0.22, roof(x))
        bend = 0.55 * nz(x, 0, 0.16, 60.0) + 0.10 * nz(x, 0, 0.9, 66.0)
        for k, (c, d) in enumerate(rows):
            raw = c - 0.66 * x + bend
            y = min(top, max(low, raw))
            v = smooth((top - y) / 0.35)
            fade = 0.35 + 0.65 * smooth(0.5 + 1.5 * nz(x * 0.35, k // 5, 1.0, 61.0))          # 一条棱走着走着就断了，不是一道拉到头
            z = FRONT - 0.02 + (d * fade - 0.10 + 0.30 * nz(x, y, 0.5, 62.0) + 0.12 * nz(x, y, 2.0, 63.0)) * v - lip(x) * (1 - v)
            col.append(((x, y, z), raw >= top, raw <= low))
        G.append(col)
    for i in range(len(xs) - 1):
        for k in range(len(rows) - 1):
            q = [G[i][k], G[i + 1][k], G[i + 1][k + 1], G[i][k + 1]]
            if all(t[1] for t in q) or all(t[2] for t in q):
                continue
            face(p, *[np.array(t[0]) for t in q], uv=lambda t: (t[0], t[1]))
    # 水淘进去的凹口：顶往里收，里头一面石壁把后头堵死，看不穿；石壁脚下是水
    sheet(p, np.linspace(-10.6, 1.7, 110), np.linspace(0, 1, 8),
          lambda x, v: (x, max(WATER - 0.22, roof(x)) + 0.10 * nz(x, v * 4, 1.2, 64.0) * min(1.0, v * 4) + 0.25 * v, FRONT + 0.1 - 9.0 * v))

    def wall(x, y):
        k = abs((x + 4.6) / 7.6)
        d = 0.75 * x + 1.1 * y                                       # 斜着的褶，软的，不出硬棱：格子上的硬棱会锯成齿
        return (x, y, -7.6 + 6.5 * k ** 2.6 + 0.7 * nz(x, y, 0.45, 69.0) + 0.35 * nz(d, y, 0.9, 70.0) + 0.14 * nz(x, y, 1.9, 71.0))
    sheet(part("inner"), np.linspace(-12.6, 3.4, 170), np.linspace(-0.2, WATER - 0.25, 44), wall, uv=lambda q: (q[0], q[1]))
    # 台阶后侧、底下垫实（都只到水面底下一点：再深，水里会倒着映出来一大块黑），后头看不穿
    for k in range(60):
        x = TOP - 0.4 + (FOOT - TOP + 0.4) * k / 60
        t, b = crest(x) - 0.4, max(WATER - 0.2, crest(x) - 2.1)
        box(p, (x, (t + b) / 2, -0.6), (0.22, t - b, 4.2), bev=0.05, rng=rng, jit=0.05, col=(1, 1, 1))


def far_cliff(name, ridge, xs, z, low, lean, seed):
    p = part(name)

    def at(x, v):
        top = ridge(x)
        y = low + (top - low) * v
        f = 1.5 * mn.fractal(Vector((x * 0.22 + y * 0.05, y * 0.05, seed)), 0.9, 2.1, 5) + 0.6 * mn.fractal(Vector((x * 0.06, y * 0.4 + x * 0.1, seed + 4)), 0.9, 2.0, 4)
        return (x, y, z - lean * v + f)
    sheet(p, xs, np.linspace(1, 0, 60), at, uv=lambda q: (q[0], q[1]))


def interp(line):
    a = np.array(line)
    return lambda x: float(np.interp(x, a[:, 0], a[:, 1]))


def far_right():
    """右边对岸那片高崖：左边沿探着头，越往下越往里收。按“高 -> 左沿 x”写，横着铺。"""
    p = part("cliff_right")
    edge = interp([(-6.0, 9.6), (-3.6, 9.5), (-1.2, 9.8), (0.6, 9.8), (1.6, 10.3), (2.0, 10.0), (3.4, 10.1), (3.9, 10.9), (4.8, 11.1), (6.2, 11.2), (7.6, 11.9), (8.6, 12.5), (10.4, 12.4), (11.4, 13.0), (12.4, 14.6), (14.0, 15.4), (20.0, 17.0)])
    ys = np.linspace(20.0, -6.0, 130)

    def at(u, y):
        e = edge(y) + 1.1 + 0.16 * nz(y, 0, 1.1, 80.0) + 0.08 * nz(y, 0, 3.1, 81.0)
        x = e + 26.0 * u ** 1.4
        f = 1.2 * mn.fractal(Vector((x * 0.3, y * 0.07, 7.0)), 0.9, 2.1, 5) * min(1.0, u * 12)
        return (x, y, -15.0 + 2.2 * smooth(u * 5) + f)
    sheet(p, np.linspace(0, 1, 70), ys, at, uv=lambda q: (q[0], q[1]))


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
ground()
steps()
under()
line = interp([(-60, 26.0), (-34, 17.5), (-20.0, 10.9), (-17.6, 10.6), (-15.0, 8.6), (-10.0, 6.4), (-7.6, 5.9), (-5.6, 4.2), (-5.0, 3.2), (-2.8, 1.8), (0.0, 1.0), (1.6, -0.2), (3.8, -0.9), (5.2, -2.0), (8.0, -4.0), (14, -7)])
far_cliff("cliff_left", lambda x: line(x) + 0.35 * mn.fractal(Vector((x * 0.5, 2.0, 0.0)), 0.9, 2.1, 4), np.linspace(-60, 12, 170), -34.0, -9.0, 6.0, 5.0)
far_right()
geo.finish(bpy)
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT + "/edge.glb", export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT",
                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
