"""油画样片 · 活的 3D 版的场景（返工版）：照参考图 B1 重搭的残亭一屏。

和第一版的区别（用户 12-17 的三条意见）：
  1. 框景只有一个：亭子本身。镜头在檐下，屋面从后檐往镜头这边高上去，所以看到的是屋面的底面——
     一条压在画面上沿的暗带，下沿是后檐口，椽尾从檐口探出来（按透视往灭点收）。没有垂挂的碎件。
  2. 石头不再是六面盒子：每块是棱边磨过、劈掉几个角的石块（rock），大小不一地垒成三级（stack），
     顶上长一丛丛苔和草；明暗由 shader 按朝向和烘好的天光算。
  3. 远山不再是车出来的柱子：每座山是一块高度场（massif），壁直、山身厚、顶上收成圆疙瘩，身上贴着矮一头的石柱，
     轮廓线和肩上长树（一团团树冠），崖壁上有竖向水痕。

坐标：x 右、y 往里、z 上（Blender）。B1 上的位置一律用 bx()/bz() 从概念图像素换算。
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

SIN6, COS6 = math.sin(math.radians(6)), math.cos(math.radians(6))
PXM = 164.6            # 概念图 B1：像素 / 米
PLAY_Y = -1.0
B1_GROUND = 693        # B1 里脚底线那一行


CAM_DIST = 60.0                                    # 镜头：在 (0, -CAM_DIST, CAM_Z)，俯 6°（和 diaojiao/scene.py 一致）
CAM_Z = 3.54 + CAM_DIST * math.tan(math.radians(6))


def b1(px, py, y):
    """参考图 B1 的像素 (px, py) 上、纵深为 y 的那个点 → 世界 (x, z)。按真实的透视镜头反算：
    镜头离活动层 60 米，往里 2 米的东西在画面上就缩 3.6%，不带透视的话柱子会偏二十多像素、檐口低三十多像素。"""
    F = PXM * CAM_DIST                                           # 焦距（B1 像素）
    z0 = (PLAY_Y + CAM_DIST) * COS6 + CAM_Z * SIN6               # 脚底那个点的视线纵深
    v0 = (PLAY_Y + CAM_DIST) * SIN6 - CAM_Z * COS6               # 它在视线上方多少（负的：在光轴下面）
    row_c = B1_GROUND + F * v0 / z0                              # 光轴落在 B1 的哪一行
    t = (row_c - py) / F
    zz = (y + CAM_DIST) * (t * COS6 - SIN6) / (COS6 + t * SIN6)
    depth = (y + CAM_DIST) * COS6 - zz * SIN6
    return (px - 768) / F * depth, zz + CAM_Z


def bx(px, y=PLAY_Y, py=600):
    """B1 的列（在纵深 y、大约第 py 行上的点）→ 世界 x"""
    return b1(px, py, y)[0]


def bz(py, y):
    """B1 的行（某个纵深 y 上的点）→ 世界 z"""
    return b1(768, py, y)[1]


# ---------------------------------------------------------------- 平滑网格的攒料器

class SB:
    """按材质攒顶点 / 面 / 每顶点明暗，最后每种材质合成一个平滑着色的网格对象（名字 = 组_材质）。"""

    def __init__(self, group):
        self.group = group
        self.parts = {}

    def add(self, mat, verts, faces, cols):
        b = self.parts.setdefault(mat, [[], [], []])
        off = len(b[0])
        b[0].extend(verts)
        b[1].extend(tuple(i + off for i in f) for f in faces)
        b[2].extend(cols)

    def flush(self):
        objs = []
        for mat, (verts, faces, cols) in self.parts.items():
            if not faces:
                continue
            me = bpy.data.meshes.new(f"{self.group}_{mat}")
            me.from_pydata([tuple(v) for v in verts], [], faces)
            attr = me.color_attributes.new("tint", "FLOAT_COLOR", "CORNER")
            vi = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", vi)
            c = np.asarray(cols, np.float32)[vi]
            attr.data.foreach_set("color", np.stack([c, c, c, np.ones_like(c)], 1).ravel())
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
            me.update()
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        self.parts = {}
        return objs


# ---------------------------------------------------------------- 石块

_TOPO = {}


def _cube_topo(n):
    """立方体表面网格的拓扑（每条棱 n 段）：每个顶点的格点号 (i, j, k) 和四边形面（法线朝外）。"""
    if n in _TOPO:
        return _TOPO[n]
    idx, ijk, faces = {}, [], []

    def vid(i, j, k):
        key = (i, j, k)
        if key not in idx:
            idx[key] = len(ijk)
            ijk.append(key)
        return idx[key]
    for a in range(n):
        for b in range(n):
            faces.append((vid(a, b, 0), vid(a, b + 1, 0), vid(a + 1, b + 1, 0), vid(a + 1, b, 0)))
            faces.append((vid(a, b, n), vid(a + 1, b, n), vid(a + 1, b + 1, n), vid(a, b + 1, n)))
            faces.append((vid(a, 0, b), vid(a + 1, 0, b), vid(a + 1, 0, b + 1), vid(a, 0, b + 1)))
            faces.append((vid(a, n, b), vid(a, n, b + 1), vid(a + 1, n, b + 1), vid(a + 1, n, b)))
            faces.append((vid(0, a, b), vid(0, a, b + 1), vid(0, a + 1, b + 1), vid(0, a + 1, b)))
            faces.append((vid(n, a, b), vid(n, a + 1, b), vid(n, a + 1, b + 1), vid(n, a, b + 1)))
    _TOPO[n] = (ijk, faces)
    return _TOPO[n]


def _axis(n, b):
    """一条棱上的 n+1 个坐标（-1..1）：两头各留一道宽 b 的倒角带，中间均分。这样磨圆只动棱边那一圈，大面还是平的。"""
    b = max(0.02, min(b, 0.48))
    if n < 3:
        return [-1.0 + 2.0 * i / n for i in range(n + 1)]
    return [-1.0] + [(-1.0 + b) + (2.0 - 2.0 * b) * i / (n - 2) for i in range(n - 1)] + [1.0]


def rock(S, mat, size, loc, rng, rot=(0.0, 0.0, 0.0), n=4, rnd=0.16, rough=0.03, chips=3, tint=1.0, skew=0.10, flat_bottom=True, edge=0.22):
    """一块石头。从方块出发：棱边倒圆（rnd，按最短边的比例，只磨棱那一圈，大面保持平）→ 随机劈几刀（chips：
    崩掉角和棱，劈出来的是斜的平面，所以轮廓不是长方形）→ 顶面相对底面错开、收一点（skew）→ 面上轻微起伏（rough）。
    每个顶点带一个明暗值：水渍、底下潮的更暗，磨亮的棱边和新崩的面亮一点。rnd=1 时就是一团圆的（苔、树冠用）。"""
    ijk, faces = _cube_topo(n)
    sx, sy, sz = (c / 2 for c in size)
    m = min(sx, sy, sz)
    r = min(rnd, 1.0) * m
    ax, ay, az = _axis(n, r / sx), _axis(n, r / sy), _axis(n, r / sz)
    seed = Vector((rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 90)))
    planes = []
    for _ in range(chips):
        nr = Vector((rng.choice((-1, 1)) * rng.uniform(0.3, 1.0), rng.choice((-1, 1)) * rng.uniform(0.3, 1.0),
                     rng.choice((-1, 1, 1)) * rng.uniform(0.25, 1.0))).normalized()
        planes.append((nr, (abs(nr.x) * sx + abs(nr.y) * sy + abs(nr.z) * sz) * rng.uniform(0.64, 0.90)))
    kx, ky = rng.uniform(-skew, skew), rng.uniform(-skew, skew)
    taper = rng.uniform(0.0, 0.12)
    M = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    f1 = 0.9 / max(m, 0.05)
    verts, cols = [], []
    for (i, j, k) in ijk:
        p = Vector((ax[i] * sx, ay[j] * sy, az[k] * sz))
        c = Vector((max(-sx + r, min(sx - r, p.x)), max(-sy + r, min(sy - r, p.y)), max(-sz + r, min(sz - r, p.z))))
        d = p - c
        wear = 0.0
        if d.length > 1e-6:
            p = c + d.normalized() * r
            wear = 1.0
        for nr, dist in planes:
            e = p.dot(nr) - dist
            if e > 0:
                p = p - nr * e
                wear = max(wear, 0.55)
        up = p.z / sz * 0.5 + 0.5
        kk = 1.0 - taper * up
        p = Vector((p.x * kk + kx * up * sx, p.y * kk + ky * up * sy, p.z))
        if not (flat_bottom and k == 0):
            p += noise.noise_vector(p * f1 + seed) * (rough * m * 2.0)
            p += noise.noise_vector(p * f1 * 3.1 + seed) * (rough * m * 0.7)
        verts.append(M @ p)
        stain = noise.noise(p * (f1 * 0.8) + seed * 1.7)
        cols.append(tint * (0.78 + 0.22 * up) * (1.0 + 0.25 * stain) * (1.0 + edge * wear))
    S.add(mat, verts, faces, cols)


def moss_clump(S, x, y, z, rng, r=0.2, n=None, mat="moss_y", k=1.0):
    """一丛苔：几团大小不一的苔球挤在一起、压扁，所以边是参差的、厚薄不匀（不是一张饼）。"""
    for _ in range(n or rng.randint(4, 8)):
        a = rng.uniform(0, 2 * math.pi)
        d = r * math.sqrt(rng.random())
        rr = rng.uniform(0.04, 0.10) * k
        rock(S, mat, (rr * rng.uniform(2.2, 3.6), rr * rng.uniform(2.0, 2.8), rr * rng.uniform(0.9, 1.5)),
             (x + math.cos(a) * d * 1.5, y + math.sin(a) * d * 0.8, z + rr * 0.22), rng, rot=(0, 0, rng.uniform(0, 3)),
             n=2, rnd=1.0, rough=0.22, chips=0, tint=rng.uniform(0.6, 1.2), skew=0.0, flat_bottom=False, edge=0.0)


def grass(S, x, y, z, rng, n=7, h=0.22, mat="grass"):
    """一丛草：几根细长的三角叶片，往外倒。"""
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        lean = rng.uniform(0.1, 0.55)
        hh = h * rng.uniform(0.5, 1.2)
        w = 0.012 + hh * 0.05
        base = Vector((x + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.05, 0.05), z))
        side = Vector((math.cos(a + 1.57), math.sin(a + 1.57), 0)) * w
        tip = base + Vector((math.cos(a) * lean * hh, math.sin(a) * lean * hh, hh))
        mid = base.lerp(tip, 0.55) + Vector((math.cos(a), math.sin(a), 0)) * (-0.08 * hh)
        t = rng.uniform(0.75, 1.2)
        S.add(mat, [base - side, base + side, mid + side * 0.6, mid - side * 0.6, tip], [(0, 1, 2, 3), (3, 2, 4)], [t * 0.7, t * 0.7, t, t, t * 1.15])


def stack(S, rng, x0, x1, y0, y1, top, mat="rock", w_rng=(0.30, 0.62), h_rng=(0.24, 0.40), d_row=0.5, rnd=0.16, rough=0.03, chips=3, n=4,
          tint=1.0, moss=0.5, tufts=0.3, shell=True, Bk=None, fill="dark_in"):
    """垒石：把 x0..x1 × y0..y1、高到 top(x) 的这块地方用石块垒满。乱石干垒：一层层往上，错缝，每块的宽、高、进深、
    歪斜、崩角都不一样，偶尔夹一块大的。最上面一层的顶面按概率长苔丛和草，前排的苔有的从前沿搭下来。
    shell=True 时后排只垒看得见的最上一层（省面数）。"""
    rows = max(1, int(round((y1 - y0) / d_row)))
    dy = (y1 - y0) / rows
    tops = []
    for r_ in range(rows):
        yc = y0 + dy * (r_ + 0.5)
        z, course = 0.0, 0
        while z < 9.0:
            h = rng.uniform(*h_rng)
            x = x0 - (rng.uniform(0.0, 0.25) if course else 0.0)
            placed = False
            while x < x1 - 0.05:
                w = rng.uniform(*w_rng) * (1.55 if rng.random() < 0.16 else 1.0)
                if x1 - (x + w) < w_rng[0] * 0.6:
                    w = x1 - x
                xm = x + w / 2
                tp = top(xm)
                hh = h * rng.uniform(0.8, 1.25)
                if z + hh * 0.5 < tp:
                    last = z + hh * 1.45 >= tp
                    if last:
                        hh = max(0.12, tp - z + rng.uniform(-0.03, 0.03))
                    placed = True
                    if last or r_ == 0 or not shell:
                        d = dy * rng.uniform(0.95, 1.2)
                        rock(S, mat, (w * 1.03, d, hh * 1.04), (xm + rng.uniform(-0.02, 0.02), yc + rng.uniform(-0.05, 0.05), z + hh / 2), rng,
                             rot=(rng.uniform(-0.035, 0.035), rng.uniform(-0.035, 0.035), rng.uniform(-0.09, 0.09)), n=n, rnd=rnd, rough=rough, chips=chips,
                             tint=tint * rng.uniform(0.75, 1.25))
                    if last:
                        tops.append((xm, yc, z + hh, w, dy, r_))
                x += w
            if not placed:
                break
            z += h * 0.97
            course += 1
    for (xm, yc, zt, w, d, r_) in tops:
        if rng.random() < moss:
            moss_clump(S, xm + rng.uniform(-0.3, 0.3) * w, yc - d * rng.uniform(0.1, 0.45), zt - 0.01, rng, r=0.08 + 0.2 * w)
            if r_ == 0 and rng.random() < 0.5:                        # 从前沿搭下来一绺
                moss_clump(S, xm + rng.uniform(-0.3, 0.3) * w, yc - d * 0.5 - 0.03, zt - rng.uniform(0.05, 0.14), rng, r=0.08, n=3, k=0.8)
        if rng.random() < tufts:
            grass(S, xm + rng.uniform(-0.3, 0.3) * w, yc - d * rng.uniform(0.0, 0.4), zt + 0.01, rng, n=rng.randint(4, 8), h=rng.uniform(0.12, 0.24))
    if Bk is not None and fill:
        # 石缝后面是黑的：跟着石堆的高低垫一排暗块，缝里不透光
        x = x0
        while x < x1:
            w = min(0.4, x1 - x)
            tp = top(x + w / 2)
            if tp > 0.25:
                Bk.box(fill, (w, (y1 - y0) * 0.8, tp * 0.82), (x + w / 2, (y0 + y1) / 2 + 0.04, tp * 0.41))
            x += w
    return tops


# ---------------------------------------------------------------- 木构

def post(S, x, y, z0, z1, rng, r=0.155, lean=0.0, mat="post", seg=16, rings=9):
    """圆木柱：平滑的圆柱，脚下略粗；每个顶点的明暗是竖向木纹（顺着柱身的深浅条）+ 柱脚溅湿发黑。"""
    seed = rng.uniform(0, 50)
    verts, cols, faces = [], [], []
    for i in range(rings + 1):
        t = i / rings
        z = z0 + (z1 - z0) * t
        rr = r * (1.0 - 0.07 * t) * (1.0 + 0.10 * max(0.0, 1 - t * 9))
        for j in range(seg):
            a = 2 * math.pi * j / seg
            wob = 1 + 0.035 * noise.noise(Vector((j * 0.9, t * 2.0, seed)))
            verts.append(Vector((x + lean * t + math.cos(a) * rr * wob, y + math.sin(a) * rr * wob, z)))
            grain = noise.noise(Vector((j * 1.9, t * 1.2, seed + 9)))
            cols.append((0.95 + 0.30 * grain) * (0.62 + 0.38 * min(1.0, (z - z0) / 0.7)))
    for i in range(rings):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    S.add(mat, verts, faces, cols)


def plank_row(B, rng, x0, x1, y, z, h, th=0.05, mat="wood_old", seg=(1.6, 2.8), tint=1.0):
    """一道横板 / 穿枋：分几段，每段深浅略不同，段与段之间不留缝。"""
    x = x0
    while x < x1 - 0.02:
        w = min(rng.uniform(*seg), x1 - x)
        k = tint * rng.uniform(0.8, 1.2)
        B.box(mat, (w + 0.01, th, h), (x + w / 2, y, z + rng.uniform(-0.006, 0.006)), rot=(0, rng.uniform(-0.006, 0.006), 0), tint=(k, k, k))
        x += w


# ---------------------------------------------------------------- 亭子（唯一的框）

Y_POST = 0.55              # 后排柱的纵深（参考图里左柱柱础的前沿落在第 660 行 → 纵深 0.23，柱心再往里 0.3）
Y_EAVE = 1.60              # 后檐口
Y_FRONT = -1.65            # 屋面朝镜头这边的高边
PITCH = math.radians(26)   # 屋面坡度：比镜头俯角大 20°，所以镜头看得到底面
X_VP = -1.8                # 椽子往这个 x 收（概念图的灭点在主角头顶附近偏右一点）
ROOF_X0, ROOF_X1 = -6.45, 6.85
COL_L, COL_R, COL_R2 = bx(135, Y_POST, 400), bx(1442, Y_POST, 400), bx(1530, Y_POST, 400)
END_L, END_R = -5.95, 6.35


_EA, _EB = b1(400, 56, Y_EAVE), b1(1300, 96, Y_EAVE)


def eave_z(x):
    """后檐口的高度：左高右低（参考图里檐口线从 400 列的第 56 行斜到 1300 列的第 96 行，旧屋架沉了）"""
    return _EA[1] + (_EB[1] - _EA[1]) * (x - _EA[0]) / (_EB[0] - _EA[0])


def deck_z(x, y):
    """屋面底面上一点的高度"""
    return eave_z(x) + (Y_EAVE - y) * math.tan(PITCH)


def build_pavilion(B, S, rng):
    tanp, cosp, sinp = math.tan(PITCH), math.cos(PITCH), math.sin(PITCH)
    run = Y_EAVE - Y_FRONT
    L = run / cosp

    # ---- 屋面底板：一道道顺着面阔的望板，深浅略有差别（概念图里是一条条横向的暗板）
    nb = 15
    for i in range(nb):
        y0 = Y_EAVE - run * i / nb
        y1 = Y_EAVE - run * (i + 1) / nb
        x = ROOF_X0
        while x < ROOF_X1:
            w = min(rng.uniform(1.8, 3.4), ROOF_X1 - x)
            xm = x + w / 2
            if i >= nb - 3 and rng.random() < 0.10:            # 高处掉了几块板，漏天光（只在拉远的镜头里看得到）
                x += w
                continue
            a = Vector((x, (y0 + y1) / 2, deck_z(x, (y0 + y1) / 2) + 0.025))
            b = Vector((x + w, (y0 + y1) / 2, deck_z(x + w, (y0 + y1) / 2) + 0.025))
            k = rng.uniform(0.55, 1.0)
            B.beam("deck", a, b, (run / nb) / cosp + 0.012, 0.04, tint=(k, k, k), roll=-PITCH)
            x += w
    for i in range(nb - 3):                                  # 望板上面是瓦：一整片不透光的暗面（高处掉了板的那几道除外）
        ym = Y_EAVE - run * (i + 0.5) / nb
        B.beam("deck", (ROOF_X0, ym, deck_z(ROOF_X0, ym) + 0.07), (ROOF_X1, ym, deck_z(ROOF_X1, ym) + 0.07), (run / nb) / cosp + 0.02, 0.04, tint=0.5, roll=-PITCH)
    # ---- 椽子：贴在底板下面，从高边一直到檐口外；每根按透视往灭点偏（越靠边偏得越多）
    x = ROOF_X0 + 0.25
    while x < ROOF_X1 - 0.1:
        lean = math.radians(max(-26.0, min(26.0, 4.8 * (x - X_VP))) + rng.uniform(-4, 4))
        dxs = -math.tan(lean) * math.sin(PITCH - math.radians(6))          # 沿坡每走 1 米，x 偏多少（屏幕上就是这个倾角）
        tail = rng.uniform(0.22, 0.62)
        r = rng.random()
        if r < 0.15:
            tail = rng.uniform(0.05, 0.15)                                   # 断了的短茬
        elif r < 0.27:
            tail = -0.15                                                    # 缩在檐口里，看不到
        ze = eave_z(x) - 0.085

        def P(s):
            return Vector((x + dxs * s, Y_EAVE + cosp * s, ze - sinp * s))
        k = rng.uniform(0.75, 1.25)
        B.beam("rafter", P(-L + 0.05), P(0.0), 0.08, 0.10, tint=(k, k, k))
        if tail > 0:
            wtail = rng.uniform(0.07, 0.105)
            k2 = k * rng.uniform(0.9, 1.25)
            B.beam("rafter", P(-0.02), P(tail), wtail, 0.085, tint=(k2, k2, k2))
            if rng.random() < 0.3:                                          # 椽头烂掉一角
                B.beam("rafter", P(tail - 0.01), P(tail + rng.uniform(0.04, 0.10)), wtail * 0.5, 0.045, tint=(k2 * 0.8,) * 3)
        x += rng.uniform(0.36, 0.64)
    # ---- 檐口：一道细的连檐（断成几段，有缺口）；望板的板头参差不齐地探出檐外一点——有的齐、有的长出一截、有的烂掉了——
    #      所以檐口线是碎的，不是一刀切的直线。板头顺着屋面坡度往外伸，不是往下垂的东西。
    xx = ROOF_X0
    while xx < ROOF_X1:
        w = min(rng.uniform(0.5, 1.8), ROOF_X1 - xx)
        if rng.random() < 0.8:
            k = rng.uniform(0.7, 1.1)
            dz = rng.uniform(-0.015, 0.015)
            B.beam("rafter", (xx, Y_EAVE + 0.02, eave_z(xx) - 0.02 + dz), (xx + w - 0.02, Y_EAVE + 0.02, eave_z(xx + w) - 0.02 + dz), 0.07, 0.06, tint=(k, k, k))
        xx += w
    xx = ROOF_X0
    while xx < ROOF_X1:
        w = rng.uniform(0.10, 0.36)
        out = rng.choice((0.0, 0.0, rng.uniform(0.03, 0.08), rng.uniform(0.06, 0.17)))
        if out > 0:
            lean = math.radians(max(-26.0, min(26.0, 4.8 * (xx - X_VP))))
            dxs = -math.tan(lean) * math.sin(PITCH - math.radians(6))
            a0 = Vector((xx + w / 2, Y_EAVE - 0.06 * cosp, eave_z(xx) + 0.02 + 0.06 * sinp))
            dirv = Vector((dxs, cosp, -sinp))
            k = rng.uniform(0.5, 1.0)
            B.beam("deck", a0, a0 + dirv * (0.06 + out), w - 0.012, 0.03, tint=(k, k, k))
        xx += w
    # ---- 檩：柱顶一道（檐檩），屋面中间一道，高边一道大额枋
    for yy, rr in ((Y_POST, 0.115), (-0.55, 0.10)):
        xx = ROOF_X0 + 0.1
        while xx < ROOF_X1 - 0.1:
            w = min(rng.uniform(3.0, 4.6), ROOF_X1 - 0.1 - xx)
            k = rng.uniform(0.8, 1.15)
            B.cyl("rafter", (xx, yy, deck_z(xx, yy) - 0.14 - rr), (xx + w, yy, deck_z(xx + w, yy) - 0.14 - rr), rr, seg=8, tint=(k, k, k))
            xx += w
    xx = ROOF_X0
    while xx < ROOF_X1:
        w = min(rng.uniform(2.6, 4.2), ROOF_X1 - xx)
        k = rng.uniform(0.8, 1.15)
        B.beam("rafter", (xx, Y_FRONT, deck_z(xx, Y_FRONT) - 0.10), (xx + w, Y_FRONT, deck_z(xx + w, Y_FRONT) - 0.10), 0.20, 0.30, tint=(k, k, k))
        xx += w
    # 高边上的压顶：一道连着的脊（分几段，段和段高低差一点，缺一两处）
    xx = ROOF_X0
    while xx < ROOF_X1:
        w = min(rng.uniform(1.2, 2.6), ROOF_X1 - xx)
        if rng.random() < 0.88:
            hh = rng.uniform(0.10, 0.16)
            B.beam("tile", (xx, Y_FRONT + 0.05, deck_z(xx, Y_FRONT) + 0.06 + hh / 2), (xx + w - 0.03, Y_FRONT + 0.05, deck_z(xx + w, Y_FRONT) + 0.06 + hh / 2), 0.22, hh,
                   tint=rng.uniform(0.6, 1.1))
        xx += w
    # ---- 柱：概念图里的左柱、右柱、右二柱 + 取景外两端各一根；每根柱头有一根顺坡往镜头挑出去的挑梁托着屋面
    posts = [(COL_L, 0.24), (COL_R, bz(530, Y_POST) - 0.02), (COL_R2, bz(487, Y_POST) - 0.02), (END_L, 2.0), (END_R, 1.6)]
    for (px, zf) in posts:
        post(S, px, Y_POST, zf, deck_z(px, Y_POST) - 0.22, rng, r=0.173 if px == COL_R else 0.157)
        B.beam("rafter", (px, Y_POST + 0.4, deck_z(px, Y_POST + 0.4) - 0.26), (px, Y_FRONT, deck_z(px, Y_FRONT) - 0.26), 0.16, 0.22, tint=rng.uniform(0.8, 1.1))
    # 左柱的柱础：一块扁方石（参考图 90–185 列、620–660 行）
    rock(S, "rock", (0.62, 0.62, 0.25), (COL_L, Y_POST, 0.125), rng, n=4, rnd=0.14, rough=0.02, chips=2, tint=1.05)
    # ---- 左次间：柱左边的板壁，上半还整，下半只剩几道横枋（概念图左上那几条横木），柱右边一截穿枋出头
    zt = bz(190, Y_POST)
    z = zt
    while z < deck_z(-5.0, Y_POST) - 0.2:
        h = rng.uniform(0.17, 0.24)
        plank_row(B, rng, END_L, COL_L, Y_POST, z + h / 2, h - 0.012, th=0.045)
        z += h
    for (pa, pb, xa) in ((195, 222, END_L), (240, 265, END_L), (283, 296, -5.2), (312, 323, END_L)):
        za, zb = bz(pb, Y_POST), bz(pa, Y_POST)
        plank_row(B, rng, xa, COL_L, Y_POST, (za + zb) / 2, zb - za, th=0.09)
    B.beam("wood_old", (COL_L - 0.05, Y_POST, bz(160, Y_POST)), (COL_L - 0.62, Y_POST, bz(203, Y_POST)), 0.08, 0.10, tint=0.9)         # 斜撑
    B.box("wood_old", (0.40, 0.11, 0.10), (COL_L + 0.33, Y_POST, bz(157, Y_POST)), tint=0.95)                                       # 穿枋出头
    # ---- 右次间：两根柱之间三道横枋（概念图右边那架“梯子”），往右到端柱；上半板壁还在
    for (pa, pb) in ((172, 186), (206, 221), (246, 262)):
        za, zb = bz(pb, Y_POST), bz(pa, Y_POST)
        plank_row(B, rng, COL_R, END_R, Y_POST, (za + zb) / 2, zb - za, th=0.09)
    z = bz(150, Y_POST)
    while z < deck_z(5.0, Y_POST) - 0.2:
        h = rng.uniform(0.17, 0.24)
        plank_row(B, rng, COL_R, END_R, Y_POST, z + h / 2, h - 0.012, th=0.045)
        z += h
    # ---- 左前角塌了一小片：几块望板一头还钉在檐口上，另一头耷拉下来（概念图左上角）。只有三四块，不成排。
    for (px, ln, ang, yaw) in ((240, 0.75, 0.75, -0.25), (290, 0.55, 1.0, 0.1), (335, 0.62, 0.55, -0.5), (205, 0.5, 0.9, 0.3)):
        x0 = bx(px, Y_EAVE, 80)
        a = Vector((x0, Y_EAVE - 0.1, eave_z(x0) - 0.02))
        d = Vector((math.sin(yaw) * math.cos(ang), 0.15, -math.sin(ang)))
        k = rng.uniform(0.6, 1.0)
        B.beam("deck", a, a + d * ln, rng.uniform(0.14, 0.2), 0.03, tint=(k, k, k), roll=rng.uniform(-0.4, 0.4))


# ---------------------------------------------------------------- 石台、石堆

FLOOR_FRONT, FLOOR_BACK = -1.9, 0.78        # 参考图：台沿在第 717 行、后沿在第 645 行上下（镜头看地面的俯角是 9.5°，石台其实很浅）


def build_ground(B, S, rng):
    # 湿石台：一块块石板，棱磨过、缝很细
    y = FLOOR_FRONT
    while y < FLOOR_BACK:
        d = min(rng.uniform(0.4, 0.75), FLOOR_BACK - y)
        x = -11.0 - rng.uniform(0, 0.5)
        while x < 11.0:
            w = rng.uniform(0.8, 1.7)
            rock(S, "flag", (w - 0.012, d - 0.012, 0.24), (x + w / 2, y + d / 2, -0.12 + rng.uniform(-0.006, 0.004)), rng,
                 rot=(rng.uniform(-0.004, 0.004), rng.uniform(-0.004, 0.004), 0), n=3, rnd=0.10, rough=0.006, chips=0, tint=rng.uniform(0.88, 1.12), skew=0.0, edge=0.10)
            x += w
        y += d
    B.box("dark_in", (26, FLOOR_BACK - FLOOR_FRONT - 0.2, 0.1), (0, (FLOOR_FRONT + FLOOR_BACK) / 2, -0.2))
    B.box("dark_in", (26, 0.4, 3.2), (0, FLOOR_FRONT + 0.15, -1.8))
    # 台沿：一排压边的毛石（顶面高出石板一点、前脸崩得参差），下面是往下垒的毛石挡墙
    x = -11.0
    while x < 11.0:
        w = rng.uniform(0.45, 1.3)
        rock(S, "rock_dark", (w * 1.02, 0.62, 0.40), (x + w / 2, FLOOR_FRONT - 0.10 + rng.uniform(-0.04, 0.04), -0.17 + rng.uniform(-0.02, 0.03)), rng,
             rot=(rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03), rng.uniform(-0.07, 0.07)), n=4, rnd=0.18, rough=0.04, chips=3, tint=rng.uniform(0.8, 1.25))
        x += w
    z = -0.36
    for course in range(5):
        h = rng.uniform(0.34, 0.52)
        x = -11.0 - (0.35 if course % 2 else 0.0)
        while x < 11.0:
            w = rng.uniform(0.4, 1.4)
            rock(S, "rock_dark", (w * 1.03, 0.6, h * rng.uniform(0.85, 1.2)), (x + w / 2, FLOOR_FRONT - 0.20 + rng.uniform(-0.07, 0.07), z - h / 2), rng,
                 rot=(rng.uniform(-0.05, 0.05), 0, rng.uniform(-0.08, 0.08)), n=4, rnd=0.16, rough=0.05, chips=4, tint=rng.uniform(0.65, 1.2), flat_bottom=False)
            x += w
        z -= h * 0.95
    # 后沿：石台尽头一道很矮的石边（参考图里只是一条压着苔的暗线，不是一排大石头），有缺口；苔一丛一丛，偶尔几根草
    x = bx(262, FLOOR_BACK, 648)
    while x < bx(1258, FLOOR_BACK, 648):
        w = rng.uniform(0.5, 1.3)
        if rng.random() < 0.15:
            x += w * 0.5
            continue
        h = rng.uniform(0.06, 0.15)
        rock(S, "rock", (w * 1.02, 0.34, h), (x + w / 2, FLOOR_BACK - 0.05, h / 2 - 0.015), rng, rot=(0, 0, rng.uniform(-0.05, 0.05)), n=3, rnd=0.3, rough=0.05, chips=2,
             tint=rng.uniform(0.7, 1.1))
        if rng.random() < 0.45:
            moss_clump(S, x + w * rng.uniform(0.2, 0.8), FLOOR_BACK - 0.12, h - 0.02, rng, r=rng.uniform(0.1, 0.28), k=0.8)
        if rng.random() < 0.18:
            grass(S, x + w * rng.uniform(0.2, 0.8), FLOOR_BACK - 0.15, h, rng, n=5, h=0.16)
        x += w


def build_stones(B, S, rng):
    # ---- 右边的垒石（参考图右下，用户点名的那一堆）：三级，往右往里一级级高上去
    #   前级：贴着活动线前面的一道矮石坎（顶在参考图第 600 行上下），左头塌成一个长苔的斜坡；
    #   中级：后退半步、高一头，右柱就立在它上面（第 530 行）；
    #   后级：再往右往里的一垛整石（第 487 行），取景外继续往右垒高成残墙。
    xa, xb, xc = bx(1262, -0.9, 640), bx(1385, -0.2, 560), bx(1480, 0.4, 500)
    za, zb = bz(602, -1.25), bz(530, Y_POST)

    def top_a(x):
        if x < xa: return 0.0
        if x < xa + 0.22: return 0.30
        if x < 5.0: return za + 0.04 * math.sin(x * 3.1)
        return za + 0.02 + 0.07 * (x - 5.0) + 0.06 * math.sin(x * 2.3)

    def top_b(x):
        if x < xb: return 0.0
        if x < 5.2: return zb
        return zb + 0.17 + 0.09 * (x - 5.2) + 0.08 * math.sin(x * 1.9)

    def top_c(x):
        if x < xb: return 0.0
        if x < xc: return zb
        if x < 5.2: return bz(487, Y_POST)
        if x < 6.0: return 1.32 + 0.12 * math.sin(x * 2.3)
        if x < 7.3: return 1.62 + 0.2 * math.sin(x * 1.9)
        return 2.2 + 0.3 * math.sin(x * 1.3)
    stack(S, rng, xa, 10.6, -1.30, -0.45, top_a, w_rng=(0.26, 0.56), h_rng=(0.22, 0.36), d_row=0.42, rnd=0.16, rough=0.035, chips=4, moss=0.55, tufts=0.3, Bk=B)
    stack(S, rng, xb, 10.6, -0.45, 0.12, top_b, w_rng=(0.36, 0.66), h_rng=(0.28, 0.44), d_row=0.57, rnd=0.13, rough=0.03, chips=3, moss=0.6, tufts=0.3, Bk=B)
    stack(S, rng, xb, 10.6, 0.12, 1.0, top_c, w_rng=(0.34, 0.60), h_rng=(0.30, 0.52), d_row=0.44, rnd=0.11, rough=0.025, chips=3, moss=0.45, tufts=0.2, Bk=B)
    # 前级左头：塌下来的几块石头 + 一大丛苔和草（参考图 1265–1330 那个长满苔的斜坡）
    for (px, py, s) in ((1250, -0.95, 0.24), (1236, -0.6, 0.17), (1262, -0.25, 0.2), (1224, -1.15, 0.14), (1205, -0.05, 0.12), (1240, 0.3, 0.2), (1215, 0.58, 0.13)):
        rock(S, "rock", (s * 1.5, s * 1.3, s), (bx(px, py, 680), py, s * 0.42), rng, rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)), n=3, rnd=0.3, rough=0.06,
             chips=3, tint=rng.uniform(0.8, 1.2))
    for (px, py, zz, rr) in ((1280, -1.2, 0.30, 0.26), (1300, -0.9, 0.44, 0.22), (1262, -0.75, 0.12, 0.22), (1240, -0.35, 0.02, 0.2), (1215, -0.95, 0.0, 0.16), (1228, 0.2, 0.0, 0.2),
                             (1205, 0.5, 0.0, 0.14), (1250, 0.6, 0.1, 0.18)):
        moss_clump(S, bx(px, py, 680), py, zz, rng, r=rr, n=rng.randint(5, 9))
        grass(S, bx(px, py, 680) + rng.uniform(-0.1, 0.1), py, zz + 0.03, rng, n=rng.randint(4, 7), h=rng.uniform(0.12, 0.2))

    # ---- 左边的条石墙（参考图左下）：比右边的石头大、方整。石台后沿一道（柱子后面，往左一级级高），
    #      最左边拐过来往镜头这边伸一段（画面左缘那一垛高的）；柱子右手边还立着两块（第 530、582 行）。
    xl1, xl2, xl3 = bx(25, 0.3, 450), bx(60, 0.3, 480), bx(92, 0.0, 560)

    def top_back(x):
        if x > bx(112, 0.75, 560): return 0.0
        if x > xl2: return bz(497, 0.75)
        if x > xl1: return bz(424, 0.75)
        if x > -5.6: return bz(370, 0.75) + 0.10 * math.sin(x * 2.4)
        if x > -6.9: return 2.2 + 0.2 * math.sin(x * 2.1)
        if x > -7.7: return 1.05
        return 2.8 + 0.3 * math.sin(x * 1.7)

    def top_ret(x):
        if x > xl3: return 0.0
        if x > xl2: return bz(497, -0.3)
        if x > xl1: return bz(424, -0.3)
        if x > -5.6: return bz(370, -0.3) + 0.10 * math.sin(x * 2.4)
        if x > -6.9: return 2.3 + 0.2 * math.sin(x * 2.1)
        if x > -7.7: return 1.1
        return 2.9 + 0.3 * math.sin(x * 1.7)
    stack(S, rng, -10.6, bx(112, 0.75, 560), 0.45, 1.15, top_back, w_rng=(0.34, 0.6), h_rng=(0.32, 0.58), d_row=0.6, rnd=0.09, rough=0.02, chips=2, moss=0.3, tufts=0.12, Bk=B)
    stack(S, rng, -10.6, xl3, -0.50, 0.45, top_ret, w_rng=(0.34, 0.62), h_rng=(0.32, 0.58), d_row=0.62, rnd=0.09, rough=0.02, chips=2, moss=0.3, tufts=0.12, Bk=B)
    # 柱子右手边的两块立石
    rock(S, "rock", (0.36, 0.42, bz(530, 0.7) + 0.02), (bx(188, 0.7, 580), 0.9, (bz(530, 0.7) + 0.02) / 2), rng, rot=(0, 0, 0.05), n=5, rnd=0.10, rough=0.02, chips=3, tint=1.05)
    rock(S, "rock", (0.30, 0.40, bz(582, 0.7) + 0.02), (bx(238, 0.7, 600), 0.9, (bz(582, 0.7) + 0.02) / 2), rng, rot=(0, 0, -0.07), n=4, rnd=0.12, rough=0.025, chips=3, tint=0.95)
    moss_clump(S, bx(190, 0.8, 540), 0.8, bz(530, 0.7), rng, r=0.12, n=5)
    moss_clump(S, bx(240, 0.8, 590), 0.8, bz(582, 0.7), rng, r=0.12, n=6)
    moss_clump(S, bx(262, 0.7, 645), 0.7, 0.0, rng, r=0.2, n=7)
    grass(S, bx(268, 0.65, 645), 0.65, 0.02, rng, n=6, h=0.2)
    moss_clump(S, bx(150, 0.3, 625), 0.3, 0.24, rng, r=0.16, n=4, k=0.8)


# ---------------------------------------------------------------- 远山

def _hash(p):
    return (math.sin(p.x * 12.9898 + p.y * 78.233 + p.z * 37.719) * 43758.5453) % 1.0


def massif(S, rng, sp, px, top_row, half_w_px, D, summits, base_row=292.0, nx=110, ny=28, trees=1.0, tree_k=1.0, cell=3.0, cam_dist=60.0):
    """一座山 = 一块高度场。summits：[(横向偏移, 纵深偏移, 相对高度, 相对半径, 偏斜, 陡度)]，单位是山的半宽。
    每个峰的剖面是 (1-d)^q：q 取 0.4–0.5 时山壁近乎直立、山身厚、顶上收成一个圆疙瘩（照参考图量的，不是锥子也不是碑）。
    每个主峰身上再自动贴两三根矮一头的石柱（从肩上探出头）。整座山按沃罗诺伊格子分成一根根石柱，相邻两根高度差一点，
    柱缝发黑——落在陡壁上就是竖向的沟槽和水痕。轮廓线上、肩上、山脚长树（一团团树冠），所以山的边是毛的。"""
    xc, yc, ztop = sp(D, px, top_row)
    _, _, zbase = sp(D, px, base_row)
    Hh = ztop - zbase
    R = half_w_px / 640 * 18.8 * D / cam_dist
    seed = Vector((rng.uniform(0, 80), rng.uniform(0, 80), rng.uniform(0, 80)))
    K0 = 0.07
    KN = math.sqrt(1 + K0 * K0) - K0
    peaks = list(summits)
    for (du, dv, hr, rr, sk, q) in summits:
        if rr < 0.3:
            continue
        for _ in range(rng.randint(2, 4)):
            off = rr * rng.uniform(0.35, 0.82) * rng.choice((-1, 1))
            rx = rr * (1 - sk) if off < 0 else rr * (1 + sk)
            here = hr * max(0.0, 1 - abs(off) / rx) ** q
            peaks.append((du + off, dv + rr * rng.uniform(-0.3, 0.3), min(hr * 0.92, here + hr * rng.uniform(0.05, 0.20)), rr * rng.uniform(0.13, 0.26),
                          rng.uniform(-0.2, 0.2), rng.uniform(0.38, 0.5)))
    umax = max(abs(s[0]) + s[3] * (1 + abs(s[4])) for s in peaks) + 0.2
    vmax = max(abs(s[1]) + s[3] * 0.8 for s in peaks) + 0.15
    hmax = max(s[2] for s in peaks)

    def height(u, v):
        wv = noise.noise_vector(Vector((u * 0.9, v * 0.9, 0.0)) + seed)
        uu, vv = u + 0.14 * wv.x, v + 0.14 * wv.y
        best = 0.0
        for (du, dv, hr, rr, sk, q) in peaks:
            a = uu - du
            rx = rr * (1 - sk) if a < 0 else rr * (1 + sk)
            d = math.hypot(a / rx, (vv - dv) / (rr * 0.8))
            if d < 1.0:
                dd = (math.sqrt(d * d + K0 * K0) - K0) / KN
                best = max(best, hr * (1 - dd) ** q)
        if best <= 0.0:
            return 0.0, 1.0, 0.0
        dist, pts = noise.voronoi(Vector((uu * cell, vv * cell, seed.z)))
        dist2, pts2 = noise.voronoi(Vector((uu * cell * 2.6, vv * cell * 2.6, seed.x)))
        h = best * (1.0 - 0.08 * (1 - _hash(pts[0])) - 0.04 * (1 - _hash(pts2[0])))
        h *= 1.0 - 0.05 * abs(noise.noise(Vector((uu * 8.0, vv * 8.0, seed.y))))
        edge = min(dist[1] - dist[0], (dist2[1] - dist2[0]) * 1.4)
        return max(h, 0.0) / hmax, edge, noise.noise(Vector((uu * 21.0, vv * 21.0, seed.y + 5)))

    us = [-umax + 2 * umax * i / nx for i in range(nx + 1)]
    vs = [-vmax + 2 * vmax * j / ny for j in range(ny + 1)]
    Hg = np.zeros((ny + 1, nx + 1), np.float32)
    Eg = np.ones((ny + 1, nx + 1), np.float32)
    Sg = np.zeros((ny + 1, nx + 1), np.float32)
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            Hg[j, i], Eg[j, i], Sg[j, i] = height(u, v)
    gy, gx = np.gradient(Hg * Hh, (vs[1] - vs[0]) * R * 0.8, (us[1] - us[0]) * R)
    slope = np.hypot(gx, gy)                                             # 真实比例下的坡度
    verts, cols = [], []
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            h = Hg[j, i]
            verts.append(Vector((xc + u * R, yc + v * R * 0.8, zbase + h * Hh)))
            c = 1.0 + 0.22 * Sg[j, i]                                    # 竖向水痕
            c *= 0.66 + 0.34 * min(1.0, Eg[j, i] / 0.10)                 # 石柱之间的缝发黑
            if slope[j, i] < 1.2:
                c *= 0.75                                                # 平的地方长了东西，暗
            cols.append(c)
    faces = []
    for j in range(ny):
        for i in range(nx):
            if Hg[j, i] > 0 or Hg[j, i + 1] > 0 or Hg[j + 1, i] > 0 or Hg[j + 1, i + 1] > 0:
                a = j * (nx + 1) + i
                faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    S.add("mountain", verts, faces, cols)

    def tree(i, j, k=1.0):
        h = Hg[j, i]
        p = Vector((xc + us[i] * R, yc + vs[j] * R * 0.8, zbase + h * Hh))
        tr = Hh * rng.uniform(0.011, 0.024) * tree_k * k
        for _k in range(rng.choice((1, 2, 2, 3))):
            r = tr * rng.uniform(0.6, 1.1)
            tall = rng.random() < 0.3                                    # 三成是瘦高的（杉）
            sz = (r * (1.2 if tall else 2.3), r * 2.0, r * (3.2 if tall else 1.7))
            o = Vector((rng.uniform(-1, 1) * tr * 0.8, rng.uniform(-1, 1) * tr * 0.8, sz[2] * rng.uniform(0.15, 0.38)))
            rock(S, "canopy", sz, p + o, rng, rot=(0, 0, rng.uniform(0, 3)), n=2, rnd=1.0, rough=0.2, chips=0, tint=rng.uniform(0.7, 1.1),
                 skew=0.25 if tall else 0.1, flat_bottom=False, edge=0.0)
    # 树：一是沿着天际线（每一列最高的那个点），山的轮廓就成了长着树的锯齿；二是散在山身上，缓的地方多、陡壁上少
    for i in range(2, nx - 1):
        j = int(np.argmax(Hg[:, i]))
        h = Hg[j, i]
        if h > 0.06 and rng.random() < trees * (0.55 - 0.25 * h):
            tree(i, j, 1.0 if h < 0.6 else 0.8)
    for _ in range(int(520 * trees)):
        i = rng.randrange(1, nx)
        j = rng.randrange(1, ny)
        h = Hg[j, i]
        if h < 0.05:
            continue
        sl = slope[j, i]
        if rng.random() > (1.0 - 0.45 * h) / (1.0 + (sl / 2.2) ** 2):
            continue
        tree(i, j, 1.15 if h < 0.35 else 0.9)
    return (xc, yc, zbase, Hh, R)


LAYER_D = (700.0, 1500.0, 3000.0, 5200.0, 7400.0)


def c2g(x, y):
    """B1 像素 → 游戏镜头 640x360 屏幕上的 (列, 行)。概念图的取景是游戏屏中间那块。"""
    return 159.0 + x * (320.67 / 1536.0), 159.0 + y * (159.0 / 768.0)


def build_far(S, rng, sp):
    """远山的布局。屏幕位置：参考图里有的照着摆（左峰和它右肩的细峰、左前长满树的矮崖、中峰、中峰脚下的小石峰、右边的大崖），
    取景外的按疏密补，针塔周围留空。summit = (横偏, 纵深偏, 相对高, 相对半径, 偏斜, 陡度)"""
    def M(b1x, b1y, hw_b1, layer, summits, base=645, **kw):
        px, row = c2g(b1x, b1y)
        return massif(S, rng, sp, px, row, hw_b1 * 320.67 / 1536.0, LAYER_D[layer] * rng.uniform(0.95, 1.05), summits, base_row=c2g(0, base)[1], **kw)

    # ---- 参考图取景里的
    # 左峰：山身厚、壁直、顶上一个圆疙瘩；左边一级肩；右边隔开一点是那根细的副峰
    M(278, 322, 70, 1, [(0.0, 0.0, 1.0, 1.0, 0.06, 0.43), (-0.52, 0.15, 0.66, 0.55, -0.2, 0.45), (1.10, 0.05, 0.74, 0.34, 0.0, 0.42), (0.42, -0.25, 0.50, 0.5, 0.2, 0.5)],
      nx=130, ny=30, trees=1.2)
    # 左前：长满树的矮崖（最近、最暗、顶上是树冠）
    M(222, 462, 82, 0, [(0.15, 0.0, 1.0, 0.85, 0.2, 0.5), (-0.75, 0.15, 0.80, 0.6, -0.1, 0.5), (0.85, 0.0, 0.58, 0.42, 0.2, 0.5)],
      nx=120, ny=28, trees=3.0, tree_k=2.0)
    # 中峰：尖一点的顶，左边一级肩，右边矮肩
    M(636, 360, 88, 2, [(0.0, 0.0, 1.0, 1.0, -0.06, 0.46), (-0.50, 0.15, 0.72, 0.5, -0.2, 0.45), (0.58, -0.1, 0.52, 0.5, 0.25, 0.5)],
      nx=130, ny=30, trees=1.0)
    # 中峰右脚下：一小座长着杉树的石峰
    M(738, 545, 34, 1, [(0.0, 0.0, 1.0, 0.95, 0.0, 0.5), (0.8, 0.1, 0.6, 0.5, 0.2, 0.5)], base=660, nx=60, ny=20, trees=2.0, tree_k=2.4)
    # 右边的大崖（最近）：左壁陡，崖顶在右柱左边露出来，往右连成一大片；左脚一级长树的矮肩
    M(1400, 190, 190, 0, [(-0.18, 0.0, 1.0, 0.76, 0.3, 0.43), (0.62, 0.1, 0.88, 0.62, 0.1, 0.45), (-0.76, -0.1, 0.30, 0.30, -0.2, 0.5), (1.5, 0.0, 0.72, 0.6, 0.2, 0.48)],
      nx=160, ny=34, trees=2.0, tree_k=1.1)
    # 右崖左脚外：一座淡的矮尖（参考图 1170,430）
    M(1172, 432, 34, 3, [(0.0, 0.0, 1.0, 1.0, 0.1, 0.45), (0.85, 0.0, 0.55, 0.5, 0.0, 0.5)], nx=60, ny=18, trees=0.6)
    # 很远的淡影
    M(470, 420, 44, 4, [(0.0, 0.0, 1.0, 1.0, 0.0, 0.45), (0.9, 0.0, 0.6, 0.5, 0.1, 0.5)], nx=60, ny=16, trees=0.4)
    M(1085, 470, 36, 4, [(0.0, 0.0, 1.0, 1.0, -0.1, 0.45), (-0.9, 0.0, 0.66, 0.5, 0.0, 0.5)], nx=60, ny=16, trees=0.4)
    # ---- 取景外（只有游戏镜头看得到）：两边各一组高的，一近一远；屋面上空两座极远的淡影
    M(-330, -110, 170, 1, [(0.0, 0.0, 1.0, 0.9, 0.15, 0.45), (0.95, 0.1, 0.74, 0.5, 0.1, 0.45), (-0.9, 0.0, 0.6, 0.55, -0.2, 0.5), (1.7, 0.2, 0.45, 0.4, 0.0, 0.5)],
      nx=140, ny=30, trees=1.2)
    M(-640, 230, 130, 0, [(0.0, 0.0, 1.0, 0.9, -0.2, 0.48), (0.9, 0.0, 0.7, 0.55, 0.2, 0.5)], nx=100, ny=24, trees=2.4, tree_k=1.3)
    M(-90, 330, 66, 3, [(0.0, 0.0, 1.0, 1.0, 0.1, 0.45), (-0.9, 0.1, 0.6, 0.5, 0.0, 0.5)], nx=60, ny=16, trees=0.6)
    M(1960, -200, 180, 1, [(0.0, 0.0, 1.0, 0.9, -0.12, 0.45), (-0.9, 0.1, 0.7, 0.5, -0.15, 0.45), (0.9, 0.0, 0.8, 0.55, 0.1, 0.48)],
      nx=140, ny=30, trees=1.2)
    M(2230, 150, 140, 0, [(0.0, 0.0, 1.0, 0.9, 0.2, 0.48), (-1.0, 0.0, 0.66, 0.6, -0.1, 0.5)], nx=100, ny=24, trees=2.4, tree_k=1.3)
    M(1700, 300, 66, 3, [(0.0, 0.0, 1.0, 1.0, 0.0, 0.45), (0.95, 0.0, 0.62, 0.5, 0.1, 0.5)], nx=60, ny=16, trees=0.6)
    M(180, -400, 190, 4, [(0.0, 0.0, 1.0, 0.9, 0.1, 0.45), (0.85, 0.0, 0.8, 0.5, 0.0, 0.45), (-0.9, 0.0, 0.62, 0.55, -0.1, 0.5)], nx=90, ny=18, trees=0.5)
    M(1500, -320, 170, 4, [(0.0, 0.0, 1.0, 0.9, -0.1, 0.45), (-0.85, 0.0, 0.72, 0.5, 0.0, 0.48)], nx=80, ny=18, trees=0.5)


def shade_by_normal(objs, light=(-0.55, 0.25, 0.8), amb=0.44, up_k=0.42, side_k=0.20):
    """远山、树的明暗（存进 UV.x）：朝天的面亮、陡壁暗一档，再带一点方向（亮的那边是画面中间的亮雾）。"""
    L = Vector(light).normalized()
    for ob in objs:
        me = ob.data
        if "sky" not in me.uv_layers:
            me.uv_layers.new(name="sky")
        uv = me.uv_layers["sky"].data
        M3 = ob.matrix_world.to_3x3()
        vn = [(M3 @ v.normal).normalized() for v in me.vertices]
        for lp in me.loops:
            n = vn[lp.vertex_index]
            uv[lp.index].uv = (amb + up_k * max(n.z, 0.0) + side_k * n.dot(L), 0.0)
