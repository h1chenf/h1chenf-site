# 崖脚试验间（taper/rooms/foot/）自己的模型：路、路后头的地、水边的泥坡、两截乱石垒的断墙（占位，正式的由废墟残件那条串垒）、左后的崖。
# 坐标：村里 x 减 142；路面 y 0；人走在 z 0；镜头在 +z。
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, noise as mn
import geo
from geo import part, box, rot, quad

OUT = sys.argv[1]
rng = random.Random(7)
ROAD_ZB, ROAD_ZF, WATER_Y = -1.0, 2.7, -0.34
X0, X1 = -36.0, 36.0


def nz(x, z, s=1.0, o=0.0):
    return mn.noise(Vector((x * s + o, z * s - o, o * 0.7)))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def fallen(x):
    """路前沿往里塌了多少：中间塌掉一大口，别处零星啃掉一点，前沿就不是一条直线。"""
    a = 1.25 * smooth((x + 3.9) / 1.1) * smooth((0.9 - x) / 1.7)
    b = 0.75 * smooth((x - 9.3) / 0.8) * smooth((12.4 - x) / 1.5)
    return max(0.0, a + b + 0.26 * nz(x, 0.0, 0.7, 70.0) + 0.12 * nz(x, 0.0, 2.3, 71.0))


def sheet(p, xs, zs, y, zmap=lambda x, z: z):
    G = [[np.array([x, y(x, z), zmap(x, z)]) for z in zs] for x in xs]
    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            P = [G[i][k + 1], G[i + 1][k + 1], G[i + 1][k], G[i][k]]
            p.emit(P, [(0, 1, 2, 3)], [[(q[0], q[2]) for q in P]], True)
            p.col[-1] = [(1.0, 1.0, 1.0)] * 4


def ground():
    sheet(part("road"), np.linspace(X0, X1, 241), np.linspace(ROAD_ZB - 0.9, ROAD_ZF, 13),
          lambda x, z: 0.014 * nz(x, z, 0.8, 40.0) + 0.010 * nz(x, z, 2.7, 41.0) - 0.012, zmap=lambda x, z: z - fallen(x) * smooth((z + 0.4) / (ROAD_ZF + 0.4)))

    def gy(x, z):
        lip = ROAD_ZB - 0.35 + 0.34 * nz(x, 0.0, 0.55, 52.0) + 0.17 * nz(x, 0.0, 1.9, 53.0)
        back = lip - z
        if back < 0.0:
            return -0.055 - 0.05 * min(1.0, -back / 0.3)
        y = -0.055 + 0.10 * smooth(back / 0.55) + 0.12 * nz(x, z, 0.33, 50.0) * min(1.0, back / 2.0) + 0.05 * nz(x, z, 1.4, 51.0) * min(1.0, back)
        y += smooth((back - 1.2) / 3.5) * (0.30 * nz(x, z * 0.6, 0.21, 54.0) + 0.05)
        y -= 0.03 * max(0.0, back - 4.0) ** 1.8                         # 墙后头就是坎，往下溜进雾里
        return y
    sheet(part("ground"), np.linspace(X0, X1, 181), np.concatenate([np.linspace(-15, -3, 18), np.linspace(-2.6, ROAD_ZB + 0.35, 12)]), gy)

    def my(x, z):
        s = (z - (ROAD_ZF - 0.18) - 0.40 * nz(x, 0.0, 0.42, 60.0) - 0.14 * nz(x, 0.0, 1.6, 61.0)) / 1.25
        s = min(1.0, max(0.0, s))
        return -0.035 - 0.585 * smooth(s) + 0.045 * nz(x, z, 1.9, 62.0) * min(1.0, s * 5.0)
    sheet(part("mud"), np.linspace(X0, X1, 181), np.linspace(ROAD_ZF - 0.35, ROAD_ZF + 1.9, 12), my, zmap=lambda x, z: z - fallen(x) * (1.0 - 0.75 * smooth((z - ROAD_ZF) / 1.6)))
    x = X0
    while x < X1:                                 # 路沿的石头，缺一块少一块
        L = rng.uniform(0.4, 1.5)
        f = fallen(x + L / 2)
        if rng.random() < 0.35 or f > 0.45:
            if f > 0.45 and rng.random() < 0.8:        # 塌下去的那几块滚进水里，半截露着
                q = rng.uniform(0.35, 0.8)
                box(part("bank"), (x + L / 2, WATER_Y + rng.uniform(-0.12, 0.10), ROAD_ZF + rng.uniform(-0.5, 0.9)), (min(L, 1.0), q * 0.6, q),
                    R=rot(rz=rng.uniform(-28, 28), rx=rng.uniform(-25, 25), ry=rng.uniform(-60, 60)), bev=0.06, rng=rng, jit=0.05, col=(1, 1, 1))
            x += L
            continue
        h, w = rng.uniform(0.15, 0.24), rng.uniform(0.32, 0.6)
        box(part("bank"), (x + L / 2, 0.01 - h / 2 + rng.uniform(-0.06, 0.01), ROAD_ZF - 0.05 - f + rng.uniform(-0.16, 0.10)), (L - 0.025, h, w),
            R=rot(rz=rng.uniform(-3, 3), rx=rng.uniform(-2, 8), ry=rng.uniform(-8, 8)), bev=0.045, rng=rng, jit=0.025, col=(1, 1, 1))
        x += L
    quad(part("bed"), (-70, WATER_Y - 0.25, 22), (70, WATER_Y - 0.25, 22), (70, WATER_Y - 0.25, ROAD_ZF), (-70, WATER_Y - 0.25, ROAD_ZF), col=(1, 1, 1))


def inside(poly, x, y):
    c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def wall(name, line, holes, z=-3.6, seed=1, flat=None):
    """照一条轮廓一块块垒乱石头。中心落在轮廓里的才留，边自然是参差的。"""
    r = random.Random(seed)
    p = part(name)
    poly = [(line[0][0], -0.3)] + line + [(line[-1][0], -0.3)]
    top = max(q[1] for q in line)
    xa, xb = min(q[0] for q in line) - 0.3, max(q[0] for q in line) + 0.3
    y = -0.25
    while y < top:
        h = r.uniform(0.24, 0.52)
        x = xa + r.uniform(-0.5, 0.0)
        while x < xb:
            w = r.uniform(0.35, 1.15)
            cx, cy = x + w / 2, y + h / 2
            sag = 0.07 * mn.noise(Vector((cx * 0.35, cy * 0.5, seed * 3.1)))
            if inside(poly, cx, cy) and not any(inside(q, cx, cy) for q in holes):
                thick = 1.6 - 0.7 * max(0.0, cy) / 8.5
                calm = flat is not None and flat[0] < cx < flat[1] and cy < flat[2]
                out = 0.02 if calm else r.uniform(-0.06, 0.13)
                hh = h * r.uniform(0.86, 1.12)
                box(p, (cx, cy + sag, z + 0.25 - thick / 2 + out), (w - 0.03, hh - 0.02, thick * r.uniform(0.9, 1.1)),
                    R=rot(rz=r.uniform(-5, 5), ry=r.uniform(-2, 2) if calm else r.uniform(-7, 7), rx=r.uniform(-3, 3)), bev=r.uniform(0.04, 0.10), rng=r, jit=0.035, col=(1, 1, 1))
            x += w
        y += h * 0.97


def cliff():
    """左后的崖：从左上往右下斜。竖着的沟、横着的层，都是大形。"""
    p = part("cliff")
    nx, ny = 150, 70

    def ridge(x):
        t = (x + 58.0) / 74.0                      # 0 = 左头，1 = 坡脚
        return 40.0 * (1.0 - smooth(t * 0.94)) ** 1.05 - 8.5 + 1.6 * mn.fractal(Vector((x * 0.13, 3.0, 0.0)), 0.9, 2.1, 4)
    xs = np.linspace(-62, 22, nx + 1)
    G = []
    for x in xs:
        col = []
        H = ridge(x) + 14.0
        for j in range(ny + 1):
            u = j / ny
            y = -14.0 + H * u
            slope = 10.0 * u ** 1.3
            fl = 1.9 * mn.fractal(Vector((x * 0.16 + y * 0.05, y * 0.03, 9.0)), 0.9, 2.1, 5) + 0.8 * mn.fractal(Vector((x * 0.05, y * 0.33 + x * 0.06, 4.0)), 0.9, 2.0, 4)
            col.append(np.array([x, y, -34.0 - slope + fl]))
        G.append(col)
    for i in range(nx):
        for j in range(ny):
            P = [G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]]
            p.emit(P, [(0, 1, 2, 3)], [[(q[0], q[1]) for q in P]], True)
            p.col[-1] = [(1.0, 1.0, 1.0)] * 4


LOW = [(-8.1, 1.1), (-7.4, 2.0), (-6.6, 2.9), (-5.5, 3.1), (-4.5, 3.2), (-4.35, 0)]
LOW_HOLE = [[(-7.25, 1.2), (-7.25, 2.1), (-6.45, 2.2), (-6.3, 1.2)]]
# 高的一截是一面塌剩大半边的房子山墙（主美的线）：左边一级一级塌，右上一条直的屋顶坡，右边直上直下的墙角。不开洞，开了远看像穿洞的石山
HIGH = [(-3.5, 0), (-3.4, 1.5), (-2.7, 1.6), (-2.6, 3.0), (-2.0, 3.2), (-1.9, 4.9), (-1.35, 5.1), (-1.25, 6.7), (-0.8, 6.9), (-0.6, 7.8), (2.6, 5.6), (2.65, 0)]


def beam():
    """倒下来的一根屋梁，从地上斜靠着高墙的左边。"""
    a, b = np.array([-4.25, -0.25, -3.0]), np.array([-1.15, 4.75, -3.75])
    d = b - a
    box(part("beam"), tuple((a + b) / 2), (0.24, float(np.linalg.norm(d)), 0.26), R=rot(rz=-math.degrees(math.atan2(d[0], d[1])), rx=math.degrees(math.atan2(d[2], d[1]))), bev=0.03, rng=rng, jit=0.02, col=(1, 1, 1))


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
ground()
wall("wall_low", LOW, LOW_HOLE, seed=3, flat=(-6.1, -4.5, 2.7))
wall("wall_high", HIGH, [], seed=5)
beam()
cliff()
geo.finish(bpy)
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT + "/foot.glb", export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT",
                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
