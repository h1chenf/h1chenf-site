# -*- coding: utf-8 -*-
"""修锁铺外头那一屏（taper/rooms/street/）：房子照第一章 chapter1.py 的摆法、street_kit.py 的搭法；路、水边、后头的坡在这里。
出两个文件：street.glb 模型，street.json 檐口和窗在哪（滴水照着檐口排）。要 bpy、numpy、shapely，三四秒。
跑法：python build_street.py <出到哪个文件夹>"""
import sys, os, math, importlib.util, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bpy
import geo
from geo import tube, rot, lathe
import street_kit as K
from street_kit import V, nz, R, face, sweep, line, smooth

OUT = sys.argv[1]
t0 = time.time()
sp = importlib.util.spec_from_file_location("chapter1", os.path.join(HERE, "..", "..", "world", "chapter1.py"))
ch = importlib.util.module_from_spec(sp); sp.loader.exec_module(ch)
K.install(ch)
WATER = -0.45
X0, X1 = -20.0, 44.0


def near():
    """近处这一排：照 chapter1.py 原样叫。"""
    real = ch.house
    def some(x, *a, **k):
        if -16.0 < x < 36.0:
            return real(x, *a, **k)
    ch.house = some
    ch.lock_shop()
    ch.lodgers()
    ch.house(-13.2, -10.5, 6.6, 5, 1.0, "b s s", "s r s")          # gate_out() 里挨着的两座
    ch.house(-5.6, -5.4, 5.6, 4.6, .8, "b d s", front=True, door=-5.6)
    ch.jar(-9.4, 0, -4.9); ch.jar(-1.9, 0, -4.4, .9)
    ch.house = real


def land(x, z):
    """房子后头的地：贴着街是平的，过了房子往上走，一层一层坡地。"""
    b = max(0.0, -z - 6.5)
    y = -0.03 + 0.10 * b + 0.004 * b ** 1.5 + 0.115 * min(b, 12.0) * smooth((x - 27.0) / 8.0) * (1 - smooth((b - 13.0) / 9.0))      # 右边石阶那头高一截，石阶才有东西托着；过了晒坪再落下去
    y += 0.05 * nz(x, z, 0.8, 5.0) + (0.22 * nz(x, z, 0.16, 9.0)) * smooth(b / 4.0)
    return y


def ground():
    road, gnd, bank = geo.part("road"), geo.part("ground"), geo.part("bank")
    def ry(x, z):
        return 0.012 * nz(x, z, 0.8, 40.0) + 0.008 * nz(x, z, 2.7, 41.0) - 0.012
    def grid(p, xs, zs, f):
        P = [[V(x, f(x, z), z) for z in zs] for x in xs]
        for i in range(len(xs) - 1):
            for k in range(len(zs) - 1):
                q = [P[i][k + 1], P[i + 1][k + 1], P[i + 1][k], P[i][k]]
                p.emit(q, [(0, 1, 2, 3)], [[(v[0], v[2]) for v in q]], True)
    grid(road, np.linspace(X0, X1, 150), np.linspace(-2.95, 1.62, 11), ry)
    grid(gnd, np.linspace(X0 - 8, X1 + 8, 130), np.concatenate([np.linspace(-46, -8, 26), np.linspace(-7, -2.8, 10)]), lambda x, z: land(x, z) - 0.02)
    # 水边：两层大条石，缺了几块，缝里长草；底下是水
    for lay, (y, h, z, lo, hi) in enumerate(((0.02, 0.27, 1.60, 0.75, 1.5), (-0.25, 0.34, 1.72, 0.9, 1.7), (-0.57, 0.40, 1.80, 0.9, 1.7))):
        x = X0 - (0.6 if lay % 2 else 0.0)
        while x < X1:
            L = R.uniform(lo, hi)
            if not (lay == 0 and R.random() < 0.05):
                geo.box(bank, V(x + L / 2, y - h / 2 + R.uniform(-0.022, 0.008), z - 0.05 + R.uniform(-0.03, 0.04)), V(L - 0.014, h - 0.008, 0.52),
                        R=rot(rz=R.uniform(-0.8, 0.8), rx=R.uniform(-1.0, 2.0), ry=R.uniform(-1.2, 1.2)), bev=0.028, rng=R, jit=0.014)
            x += L
    # 墙脚的明沟和散水：房子和路中间一溜碎石板
    x = X0
    while x < X1:
        L = R.uniform(0.35, 0.8)
        geo.box(geo.part("stone"), V(x + L / 2, -0.045 + R.uniform(-0.02, 0.012), -2.86 + R.uniform(-0.05, 0.05)), V(L - 0.02, 0.14, 0.34), R=rot(rz=R.uniform(-2, 2), ry=R.uniform(-3, 3)), bev=0.022, rng=R, jit=0.012)
        x += L


def posts():
    """水里几根拴船的木桩，歪着，两根中间搭着一条烂绳子。只在水里，不挡路。"""
    p = geo.part("posts")
    tops = []
    for x, z, h, lx, lz, r in ((-3.4, 3.1, 0.02, -0.10, 0.05, 0.085), (4.0, 3.9, 0.12, 0.10, 0.0, 0.10), (5.6, 4.4, 0.02, -0.06, 0.06, 0.09), (15.2, 3.5, 0.05, 0.12, -0.03, 0.095), (16.0, 4.2, 0.10, -0.05, 0.03, 0.085), (24.5, 3.9, 0.06, -0.12, 0.0, 0.09)):
        a, b = V(x - lx * 0.8, -1.2, z - lz), V(x + lx, h, z + lz)
        pts = line(a, b, 0.35)
        pts = [q + V(nz(i * .5, x, 1, 3), 0, nz(i * .5, x, 1, 8)) * 0.02 for i, q in enumerate(pts)]
        tube(p, pts, [r * (1.08 - 0.12 * i / len(pts)) for i in range(len(pts))], n=11, rng=R)
        tops.append(b)
    a, b = tops[1] + V(0, -0.14, 0), tops[2] + V(0, -0.10, 0)
    tube(geo.part("rope"), [a + (b - a) * t + V(0, -0.34 * math.sin(math.pi * t) ** 0.9, 0) for t in np.linspace(0, 1, 14)], 0.017, n=5, rng=R)
    for q in (a, b):
        for k in range(3):
            tube(geo.part("rope"), [q + V(0.105 * math.cos(u), 0.035 * k, 0.105 * math.sin(u)) for u in np.linspace(0, 6.28, 11)], 0.016, n=5, rng=R)


def back():
    """后一排、再后一排：顺着坡往上叠，只要黑影子。"""
    K.PFX[0], K.PLAIN[0] = "b_", True
    for x, z, w, d, low, up, front in ((-7.6, -17.0, 7.0, 4.6, "b d s", "", False), (-17.5, -18, 7, 4.6, "b d s", "s s s", False), (-0.6, -34.0, 7.4, 4.8, "s d b", "", False)):
        K.house(x, z, w, d, .8, low, up, y=land(x, z) - 0.1)
    K.PFX[0], K.PLAIN[0] = "", False


def terrace():
    """上半村的晒坪：尺寸、位置照 chapter1.py 的 upper()、props.py 的 V5。台面高 6 米，立在柱子上，晒着三排布。隔着雾，只要影子。"""
    K.PFX[0], K.PLAIN[0] = "b_", True
    y, a, b, zf, zb = 6.0, 15.5, 43.5, -20.5, -29.5
    p = geo.part("b_timber")
    geo.box(p, V((a + b) / 2, y - 0.10, (zf + zb) / 2), V(b - a, 0.10, zf - zb), bev=0.01)
    for z in (zf - 0.12, zb + 0.4):
        sweep(p, line((a - 0.2, y - 0.30, z), (b + 0.2, y - 0.30, z), 1.6), 0.18, 0.30, wob=0.03)
    x = a + 0.3
    while x < b:                                              # 挑出来的梁头
        geo.box(p, V(x, y - 0.22, zf + 0.05), V(0.13, 0.16, 0.75), bev=0.01)
        x += R.uniform(0.95, 1.25)
    xs = np.linspace(16.5, 42.5, 7)
    for z in (-21.0, -29.0):
        for i, x in enumerate(xs):
            g = land(x, z)
            tube(p, [V(x + R.uniform(-.12, .12), g - 0.6, z), V(x, (g + y) / 2, z + R.uniform(-.05, .05)), V(x, y - 0.4, z)], [0.17, 0.155, 0.14], n=8, rng=R)
            if z > -25 and i in (0, 2, 3, 5):                 # 斜撑，隔一档一根
                sweep(p, line((x, g + 0.5, z + 0.12), (xs[i + 1], y - 0.7, z + 0.12), 1.5), 0.09, 0.11, wob=0.02)
    # 晒布：三排，一排五根竿子，布搭在横竿上，长短不齐
    c, k = geo.part("b_cloth"), 0
    for z in (-26.6, -27.8, -28.9):
        for x in np.arange(18.5, 41, 4.4):
            tube(p, [V(x + R.uniform(-.06, .06), y - 0.1, z), V(x, y + 3.45, z)], [0.065, 0.05], n=6, rng=R)
        tube(p, [V(18.1 + 2.2 * i, y + 3.27 + (0.05 if i % 2 == 0 else -0.04), z) for i in range(11)], 0.035, n=6, rng=R)
        for q in range(8):
            x0, w, low = 18.9 + q * 2.72 + R.uniform(-.1, .1), R.uniform(1.5, 2.2), y + R.uniform(.5, 1.2)
            if R.random() > .8:
                continue
            k += 1
            nx, ny, top, slope = 16, 8, y + 3.29, R.uniform(-.1, .1)
            P = [V(x0 + w * i / nx, top + (low + slope * i / nx - top) * j / ny, z + 0.04) for j in range(ny + 1) for i in range(nx + 1)]
            F, U = [], []
            for j in range(ny):
                for i in range(nx):
                    F.append((j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1))
                    U.append([(k + u / nx * .98, v / ny) for u, v in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))])
            c.emit(P, F, U, True)
    # 左头那户人家和它的院墙
    K.house(11.6, -24.7, 8.0, 5.6, .1, "b b d s", "s r s", y=5.9, jut=.35)
    geo.box(p, V(11.6, 5.80, -27.4), V(8.6, 0.24, 6.4), bev=0.02)
    for x in (7.8, 10.3, 12.8, 15.3):
        g = land(x, -24.6)
        tube(p, [V(x, g - 0.6, -24.6), V(x, 5.7, -24.6)], [0.17, 0.14], n=8, rng=R)
    geo.box(p, V(15.85, 7.6, -25.3), V(0.3, 3.4, 3.7), bev=0.02)
    geo.box(p, V(15.85, 9.38, -25.3), V(0.55, 0.14, 3.95), bev=0.02)
    K.PFX[0], K.PLAIN[0] = "", False


def stair():
    """上晒坪的石阶：位置、宽窄、几级照 chapter1.py 的 stairs()。"""
    x, y0, y1, z0, zt, w, n = 36.9, 0.0, 6.0, -4.6, -20.6, 1.15, 34
    run, rise = (z0 - zt) / n, (y1 - y0) / n
    p, q = geo.part("lane"), geo.part("flank")
    for i in range(n):
        a, t, xx = z0 - run * i, y0 + rise * (i + 1), x - w
        geo.box(geo.part("dark"), V(x, t - 0.24, a - run / 2 - 0.10), V(2 * w + 0.2, 0.42, run + 0.16), bev=0.004)      # 石头缝后头垫实，不然逆光从缝里漏成白道
        while xx < x + w - 0.1:
            ww = min(R.uniform(0.6, 1.1), x + w - xx)
            geo.box(p, V(xx + ww / 2, t - 0.20 + R.uniform(-.008, .008), a - run / 2 - 0.05), V(ww - 0.014, 0.40, run + 0.12), R=rot(rz=R.uniform(-.8, .8), rx=R.uniform(-.5, 1.2)), bev=0.026, rng=R, jit=0.012)
            xx += ww
    for s in (-1, 1):                                         # 两边的垂带，底下石头垒的墙一直垒到坡上
        m = x + s * (w + 0.14)
        k = 13
        for i in range(k):
            u0, u1 = i / k, (i + 1) / k
            A, B = V(m, y0 + 0.16 + (y1 - y0 - 0.04) * u0, z0 + 0.1 + (zt - z0 - 0.1) * u0), V(m, y0 + 0.16 + (y1 - y0 - 0.04) * u1, z0 + 0.1 + (zt - z0 - 0.1) * u1)
            sweep(p, [A, B - (B - A) * 0.01], 0.30, 0.20, bev=0.025, wob=0.01)
        e = m + s * 0.10
        for i in range(24):
            u0, u1 = i / 24, (i + 1) / 24
            za, zb = z0 + (zt - z0) * u0, z0 + (zt - z0) * u1
            f = [V(e, land(e, za) - 0.5, za), V(e, land(e, zb) - 0.5, zb), V(e, y0 + 0.1 + (y1 - y0) * u1, zb), V(e, y0 + 0.1 + (y1 - y0) * u0, za)]
            face(q, f if s < 0 else f[::-1], back=True)
        geo.box(p, V(m, 0.42, z0 + 0.28), V(0.30, 1.0, 0.30), bev=0.03, rng=R, jit=0.01)
        lathe(p, (m, 0.92, z0 + 0.28), [(0.10, 0.0), (0.165, 0.05), (0.185, 0.14), (0.15, 0.25), (0.06, 0.31), (0.0, 0.32)], n=14)
    face(q, [V(x - w, y1 - 0.1, zt), V(x + w, y1 - 0.1, zt), V(x + w, land(x, zt) - 0.5, zt), V(x - w, land(x, zt) - 0.5, zt)], back=True)
    tm = geo.part("timber")
    for s in (-1, 1):
        m = x + s * (w + 0.14)
        for z in (zt - 0.05, -23.4):
            sweep(tm, [V(m, y1 - 0.2, z), V(m, y1 + 0.94, z)], 0.13, 0.13, up=(0, 0, 1))
        sweep(tm, line((m, y1 + 0.82, -23.4), (m, y1 + 0.82, zt)), 0.06, 0.06)


near()
ground()
posts()
back()
terrace()
stair()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
obs = geo.finish(bpy)
bpy.ops.export_scene.gltf(filepath=OUT + "/street.glb", export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT",
                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
json.dump({"roofs": [[float(v) for v in q] for q in K.ROOFS], "window": [[float(v) for v in q] for q in K.WINDOW]}, open(OUT + "/street.json", "w"))
print("屋檐", K.ROOFS, "\n窗", K.WINDOW, "\n一共 %d 个三角面，%.1f 秒" % (sum(sum(len(f) - 2 for f in p.f) for p in geo.PARTS.values()), time.time() - t0))
