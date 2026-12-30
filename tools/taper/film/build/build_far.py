# 残亭试验房远处的东西：左后的石崖、三层峰林、塔的下半截、亭子后头的谷底。出 far.glb。
# 坐标同 build_set.py。镜头不转，只对着镜头的那半边有面。
# 跑法：python build_far.py <出到哪个文件夹> <塔的点和面，tower_out.gd 出的那个文件>
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import noise as mn, Vector
import geo
from geo import part, quad

OUT = sys.argv[1]                      # 出到哪个文件夹


def fr(x, y, z, H=1.0, lac=2.0, octv=4):
    return mn.fractal(Vector((x, y, z)), H, lac, octv)


def peak(p, cx, cz, top, R, seed, base=-30.0, squash=0.8, lean=0.0, nt=30, nh=22, rough=1.0, crown=1.0, span=110.0, skirt=0.0):
    """一座石峰：陡壁、圆顶。top 是峰顶离路面多高，R 是山脚半径。只做朝镜头的那半边。"""
    H = top - base
    so = seed * 13.37
    V = np.zeros((nt + 1, nh + 1, 3))
    veg = np.zeros((nt + 1, nh + 1))
    for j in range(nh + 1):
        u = (j / nh) ** 0.85
        h = u * H
        r0 = R * max(0.0, 1.0 - u ** 2.5) ** 0.60 + R * skirt * (1.0 - u) ** 2.6        # skirt：山脚堆出去的坡
        for i in range(nt + 1):
            th = math.radians(-span + 2 * span * i / nt)
            dx, dz = math.sin(th), math.cos(th)
            big = fr(dx * 1.1 + so, u * 1.6, dz * 1.1 - so, 1.0, 2.0, 3)                  # 整个山形歪不歪
            flute = fr(th * 2.6 + so * 2, u * 0.45, so, 0.9, 2.1, 4)                      # 竖着的石棱
            step = fr(so * 3, u * 5.5, th * 0.35, 1.0, 2.0, 3)                            # 横着的岩层
            r = r0 * (1.0 + rough * (0.24 * big + 0.11 * flute + 0.05 * step))
            x = cx + lean * h + r * dx
            z = cz + r * dz * squash
            y = base + h
            fuzz = fr(x * 0.9 / R * 14, y * 0.9 / R * 14, z * 0.9 / R * 14 + so, 1.0, 2.0, 3)
            edge = u ** 3
            y += crown * R * 0.045 * fuzz * (0.35 + edge) + R * 0.10 * big * u ** 2
            V[i, j] = (x, y, z)
            flat = max(0.0, 1.0 - abs(step) * 3.0) * 0.5                                 # 岩层台上长树
            veg[i, j] = min(1.0, max(0.0, edge * 1.6 + flat * (0.4 + 0.6 * u) + 0.25 * fuzz))
    bnd = seed * 0.37 % 1.0
    for i in range(nt):
        for j in range(nh):
            ids = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            P = [V[a, b] for a, b in ids]
            uv = [(2 * math.pi * R * a / nt * 0.02, H * b / nh * 0.02) for a, b in ids]
            cols = [(float(veg[a, b]), 0.0, bnd) for a, b in ids]
            p.emit(P, [(0, 1, 2, 3)], [uv], True)
            p.col[-1] = cols


def card(name, z, peaks, seed, base=-0.6, fuzz=0.05):
    """一层峰林：迎着镜头的一条剪影。远处的山在雾里只剩轮廓，把面数全花在轮廓上。
    按画面里的位置来摆：镜头走来走去，这么远的东西在画面里几乎不动，所以构图可以直接定死。
    peaks: (离画面正中几米, 比地平线高几米, 半宽几米, 左陡右陡 -1..1, 尖不尖 0 圆顶 1 尖)，米是打斗那个面上的米（画面高 10.5、宽 18.7）。"""
    p = part(name)
    far = (29.8 - z) / 29.8                                                     # 那个面上的一米，到了那么远是几米
    step = 0.030
    xs = np.arange(-15.0, 15.0 + step, step)
    ys = []
    for x in xs:
        top = base
        w = x + 0.22 * fr(x * 0.55, seed, 0.0, 1.0, 2.0, 3)
        for (cx, h, half, skew, sharp) in peaks:
            u = (w - cx) / half
            u = u / (1.0 + skew * 0.40 * (1 if u > 0 else -1))
            if abs(u) >= 1.0:
                continue
            k = (max(0.0, 1.0 - abs(u) ** 2.4) ** 0.70) * (1.0 - sharp) + (max(0.0, 1.0 - abs(u) ** 1.15) ** 1.15) * sharp
            hh = base + (h - base) * k
            hh += (h - base) * 0.16 * fr(x / half * 1.5, seed * 2.0, cx, 1.0, 2.0, 3) * k ** 0.5          # 山形
            hh += (h - base) * 0.085 * fr(x / half * 5.0, seed * 3.0, cx, 0.8, 2.1, 5) * k ** 0.3         # 石棱
            top = max(top, hh)
        if top > base + 0.05:
            top += fuzz * (0.3 + 1.2 * abs(fr(x / fuzz * 0.30, seed * 5.0, 0.0, 0.6, 2.3, 4)))            # 山头上的树
        ys.append(top)
    for i in range(len(xs) - 1):
        if ys[i] <= base + 0.02 and ys[i + 1] <= base + 0.02:
            continue
        q = lambda x, y: np.array([x * far, 3.74 + (y) * far, z])
        P = [q(xs[i], base), q(xs[i + 1], base), q(xs[i + 1], ys[i + 1]), q(xs[i], ys[i])]
        p.emit(P, [(0, 1, 2, 3)], [[(c[0] * 0.02, c[1] * 0.02) for c in P]], True)


def build_karst():
    # 高的都靠左，往中间矮下去；右边留给塔。亭顶后头的天要空着
    card("karst_1", -300, [(-11.6, 3.1, 2.1, 0.3, 0.25), (-9.0, 1.75, 1.35, -0.4, 0.5)], 3.1)
    card("karst_2", -520, [(-13.2, 2.4, 1.8, 0.0, 0.2), (-7.35, 2.15, 1.05, 0.35, 0.55), (-5.95, 1.05, 0.85, -0.3, 0.3)], 7.7, fuzz=0.042)
    card("karst_3", -880, [(-10.2, 2.35, 1.2, -0.3, 0.6), (-4.55, 1.25, 0.95, 0.4, 0.45), (-3.1, 0.62, 0.9, 0.0, 0.2), (3.4, 0.58, 1.2, 0.2, 0.3)], 12.3, fuzz=0.034)
    card("karst_4", -1500, [(-8.3, 1.45, 1.6, 0.2, 0.3), (-1.7, 0.78, 1.3, -0.3, 0.5), (0.4, 0.45, 1.4, 0.1, 0.2), (4.9, 0.72, 1.0, -0.2, 0.55), (11.6, 1.2, 1.5, 0.0, 0.3)], 19.9, fuzz=0.028)


def build_cliff():
    c = part("cliff")
    # 左后的湿石崖：下崖的那面，顶在画面外头。站在亭子跟前看不见它，往左走到头才压过来
    peak(c, -64.0, -52.0, 37.0, 27.0, 41, base=-9.0, squash=0.62, lean=0.05, nt=56, nh=40, rough=1.25, crown=0.5, span=118.0, skirt=0.30)
    peak(c, -98.0, -58.0, 46.0, 34.0, 43, base=-9.0, squash=0.7, nt=40, nh=28, rough=1.2, crown=0.5, skirt=0.3)


def build_tower():
    """烛塔：就是第一章那一座（点和面是 tower_out.gd 从 taper/world/chapter1.scn 里拿出来的），塔脚挪到这间房的右后头。
    画面里只看得见底下九十来米，两百米往上的不要。"""
    t = part("tower")
    raw = open(sys.argv[2], "rb").read()
    n, m = np.frombuffer(raw, np.uint32, 2)
    v = np.frombuffer(raw, np.float32, n * 3, 8).reshape(-1, 3).astype(np.float64)
    f = np.frombuffer(raw, np.int32, m, 8 + n * 12).reshape(-1, 3)
    f = f[(v[f][:, :, 1].min(axis=1) < 210.0)]
    key, inv = np.unique(np.round(v, 3), axis=0, return_inverse=True)            # 重合的点并起来，面才平滑
    inv = inv.reshape(-1)
    f = inv[f]
    used, f2 = np.unique(f, return_inverse=True)
    f2 = f2.reshape(-1, 3)
    P = key[used] + np.array([163.0, -12.0, -700.0])
    a, b_, c = P[f2[:, 0]], P[f2[:, 1]], P[f2[:, 2]]
    nrm = np.cross(b_ - a, c - a)
    mid = (a + b_ + c) / 3.0
    ax = np.stack([163.0 + 0.1014 * (mid[:, 1] + 12.0), mid[:, 1], np.full(len(mid), -700.0)], axis=1)
    out = (nrm * (mid - ax)).sum(axis=1)
    if (out > 0).mean() < 0.5:                                                  # 引擎里顺时针是正面，这里要逆时针
        f2 = f2[:, ::-1]
    faces = [tuple(int(q) for q in t_) for t_ in f2 if len(set(t_.tolist())) == 3]
    t.emit(P, faces, [[(0, 0)] * 3 for _ in faces], True)


def build_valley():
    v = part("valley")
    xs = np.linspace(-1400, 1400, 29)
    zs = [-17.0, -40.0, -90.0, -180.0, -320.0, -520.0, -800.0, -1200.0, -1700.0, -2300.0]
    def vy(x, z):
        return -14.0 + 5.0 * fr(x * 0.004, 0.0, z * 0.004, 1.0, 2.0, 3) - (2.0 if z > -30 else 0.0)
    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            P = [np.array([xs[a], vy(xs[a], zs[b]), zs[b]]) for a, b in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
            v.emit(P, [(0, 1, 2, 3)], [[(q[0] * 0.02, q[2] * 0.02) for q in P]], True)


def main():
    build_cliff()
    build_karst()
    build_tower()
    build_valley()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    obs = geo.finish(bpy)
    print("共", sum(len(o.data.polygons) for o in obs), "个面（四边的算一个）")
    bpy.ops.export_scene.gltf(filepath=OUT + "/far.glb", export_format="GLB", export_apply=True, export_yup=True,
                              export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
    print("出到", OUT + "/far.glb")


main()
