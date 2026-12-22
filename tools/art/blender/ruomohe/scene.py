"""《烛城》城外过渡区 ① · 濡墨鹤的场子：残亭（挑檐木架只剩骨）、苔石墙、湿石台、喀斯特雨谷

按概念图 B1_00001 搭，改一处：图里的白烛锥塔换成针塔（diaojiao/scene.py 的 needle_tower）。
镜头 = 游戏镜头（640×360，活动层 18.8 m 宽，俯 6°），概念图的取景是它中间的一块。

用法：
  blender-py scene.py 输出目录/ [pass ...]     # pass: mid fg tower crane；不写 = 全出
输出：mid.png / fg.png / tower.png（640×360 透明底、像素原生）、crane4x.png（2560×1440，给 compose.py 缩成像素）、
      layout.json（关键点的屏幕坐标）。远山、雾、雨、主角精灵在 compose.py 里合。
"""
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "diaojiao"))
import kit  # noqa: E402
import scene as alley  # noqa: E402  （只借 needle_tower 和相机常数）
import crane  # noqa: E402

CAM_DIST, CAM_PITCH, CAM_Z = alley.CAM_DIST, alley.CAM_PITCH, alley.CAM_Z
K = (640 / 18.8) / crane.PX_PER_M_CONCEPT           # 概念图像素 → 游戏像素
CRANE_X, HERO_X, PLAY_Y = (1095 - 768) / crane.PX_PER_M_CONCEPT, (405 - 768) / crane.PX_PER_M_CONCEPT, -1.0
COL_L, COL_R = (135 - 768) / crane.PX_PER_M_CONCEPT, (1442 - 768) / crane.PX_PER_M_CONCEPT      # 概念图两根柱
END_L, END_R = -5.6, 5.9                             # 两端的柱（概念图取景之外）
BACK_Y = 1.2                                         # 柱列所在的纵深
ZT = 4.22                                            # 柱顶高（概念图檐口参差的茬最低到 3.45 m 左右）
RIDGE = (-0.55, ZT + 1.60)                           # 脊檩 (y, z)
EAVE = (-2.30, ZT + 0.03)                            # 檐檩 (y, z)
TAIL = (-2.95, ZT - 0.35)                            # 椽尾 (y, z)

J = kit.jit
T = kit.tint_of


def stone_block(B, mat, size, loc, rng, jit=0.10, rot=(0, 0, 0), tint=1.0, round_top=0.0):
    """一块石头：八个角各自错动的六面体（不是规整长方块）。jit 小 = 凿过的条石，大 = 毛石。
    每个面朝向都不一样，天光下自然分出亮（顶）/ 灰（正面）/ 暗（侧、底）三个面。"""
    from mathutils import Matrix
    sx, sy, sz = (c / 2 for c in size)
    verts = []
    for (ax, ay, az) in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
        k = (1 - round_top * rng.uniform(0.5, 1.2)) if az > 0 else 1.0
        verts.append(Vector((ax * sx * k + J(rng, sx * jit * 2), ay * sy * k + J(rng, sy * jit * 2), az * sz + J(rng, sz * jit * 2))))
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X"))
    B.poly(mat, [M @ v for v in verts], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tint)


def splinter(B, mat, p, d, w, rng, tint=1.0):
    """木头的断口：不是齐头，是劈开的两三根长短不一的茬。"""
    p, d = Vector(p), Vector(d).normalized()
    for i in range(3):
        off = Vector((J(rng, w * 0.3), J(rng, w * 0.3), J(rng, w * 0.3)))
        L = w * rng.uniform(0.6, 2.4)
        B.beam(mat, p + off - d * 0.02, p + off + d * L + Vector((0, 0, J(rng, w * 0.4))), w * rng.uniform(0.25, 0.5), tint=tint * rng.uniform(0.7, 1.2))


def timber(B, mat, a, b, w, h, rng, sag=0.0, n=4, tint=None, broken=(False, False)):
    """一根梁 / 枋 / 檩：分段建，中间带下垂；每段明度略有差别（湿痕）；断头做劈茬。"""
    a, b = Vector(a), Vector(b)
    t0 = tint or T(rng, 0.2)
    pts = [a.lerp(b, i / n) - Vector((0, 0, sag * math.sin(math.pi * i / n))) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        k = rng.uniform(0.82, 1.15)
        B.beam(mat, p, q + (q - p).normalized() * 0.01, w, h, tint=tuple(c * k for c in t0))
    d = (b - a).normalized()
    if broken[0]:
        splinter(B, mat, a, -d, max(w, h), rng, tint=t0[1])
    if broken[1]:
        splinter(B, mat, b, d, max(w, h), rng, tint=t0[1])


def column(B, x, y, z1, rng, r=0.15, lean=0.0, plinth=True, broken=False):
    """圆木柱 + 柱础（方石板 + 石鼓）。柱脚一截被雨溅得发黑、长苔；柱身分三段略收分。"""
    z0 = 0.0
    if plinth:
        B.box("stone", (0.66, 0.66, 0.10), (x, y, 0.05), rot=(0, 0, J(rng, 0.06)), tint=T(rng, 0.2))
        B.cyl("stone", (x, y, 0.10), (x, y, 0.20), 0.29, seg=10, r2=0.31, tint=0.9)
        B.cyl("stone", (x, y, 0.20), (x, y, 0.31), 0.31, seg=10, r2=0.23, tint=1.1)
        z0 = 0.31
    hs = [z0, z0 + 0.45, z0 + (z1 - z0) * 0.55, z1]
    tints = [0.55, 0.9, 1.05]
    for i in range(3):
        fa, fb = (hs[i] - z0) / (z1 - z0), (hs[i + 1] - z0) / (z1 - z0)
        B.cyl("wood_old", (x + lean * fa, y, hs[i]), (x + lean * fb, y, hs[i + 1]), r * (1.0 - 0.06 * fa), seg=10,
              r2=r * (1.0 - 0.06 * fb), tint=tuple(c * tints[i] for c in T(rng, 0.1)))
    # 柱身的干裂：两三道竖向的暗槽
    for _ in range(3):
        th = rng.uniform(-2.2, -0.9)
        za = rng.uniform(z0 + 0.5, z1 - 1.2)
        B.box("dark_in", (0.012, 0.012, rng.uniform(0.5, 1.1)), (x + lean * 0.5 + math.cos(th) * r * 0.97, y + math.sin(th) * r * 0.97, za + 0.4))
    kit.moss_clump(B, x, y - 0.26, 0.10, rng, n=4, spread=0.22, size=0.06)
    if broken:
        splinter(B, "wood_old", (x + lean, y, z1), (J(rng, 0.2), 0, 1), r * 1.6, rng)
    return x + lean


def column_head(B, x, y, z, rng):
    """柱头：栌斗 + 替木（托檩的短木）。"""
    B.box("wood", (0.36, 0.36, 0.08), (x, y, z + 0.04), tint=T(rng, 0.15))
    B.box("wood", (0.28, 0.28, 0.10), (x, y, z + 0.13), tint=T(rng, 0.15))
    B.box("wood_old", (0.95, 0.15, 0.10), (x, y, z + 0.23), tint=T(rng, 0.15))


def bracket(B, x, y, z, sgn, rng):
    """雀替：柱与枋的夹角里一块两级收分的托木 + 一根斜撑。"""
    B.box("wood", (0.50, 0.11, 0.10), (x + sgn * 0.33, y, z - 0.05), tint=T(rng, 0.15))
    B.box("wood", (0.30, 0.11, 0.10), (x + sgn * 0.24, y, z - 0.15), tint=T(rng, 0.15))
    B.box("wood", (0.14, 0.11, 0.10), (x + sgn * 0.17, y, z - 0.25), tint=T(rng, 0.15))
    B.beam("wood_old", (x + sgn * 0.12, y, z - 0.95), (x + sgn * 0.92, y, z - 0.08), 0.09, tint=T(rng, 0.15))


def tenon(B, x, y, z, sgn, rng, w=0.10, h=0.20):
    """穿枋出头：枋穿过柱子露出一截榫头，上面插一根销。"""
    B.box("wood_old", (0.24, w, h), (x + sgn * 0.26, y, z), tint=T(rng, 0.15))
    B.box("wood", (0.035, w + 0.06, h + 0.12), (x + sgn * 0.24, y, z), rot=(0, sgn * 0.12, 0), tint=0.7)


def ashlar_wall(B, x0, x1, y, top, rng, th=0.55, moss=0.5):
    """条石墙（左边那种）：一层层错缝的条石，长短厚薄不一、角是崩的，顶上按 top(x) 断成台阶；
    每块前后略有出入；个别石头掉了留个黑洞；苔长在每级台阶的顶面、从石缝里挂下来。"""
    xb = x0                                                       # 石缝后面是黑的（跟着墙头高低走）
    while xb < x1 - 0.2:
        hb = min(top(xb), top(xb + 0.2), top(xb + 0.39)) - 0.2
        if hb > 0.1:
            B.box("dark_in", (0.4, th * 0.5, hb), (xb + 0.2, y + 0.12, hb / 2))
        xb += 0.4
    z, row = 0.0, 0
    while True:
        h = rng.choice((0.26, 0.32, 0.4, 0.46)) + J(rng, 0.02)
        x = x0 - rng.uniform(0.0, 0.5)
        any_ = False
        while x < x1:
            w = rng.choice((0.45, 0.7, 0.95, 1.3)) + J(rng, 0.08)
            xc = x + w / 2
            tp = top(xc)
            if z + h * 0.5 < tp:
                any_ = True
                last = z + h * 1.5 >= tp
                if not last and rng.random() < 0.035:           # 掉了一块
                    x += w
                    continue
                dy = J(rng, 0.05) - (0.04 if last else 0.0)
                stone_block(B, "stone", (w - 0.03, th, h - 0.025), (xc, y + dy, z + h / 2), rng, jit=0.045,
                            rot=(J(rng, 0.015), J(rng, 0.02), J(rng, 0.03)), tint=T(rng, 0.3), round_top=0.05 if last else 0.0)
                if last and rng.random() < moss + 0.35:         # 顶面：一层贴着石头的苔 + 几团鼓起来的 + 垂下来的一绺
                    stone_block(B, "moss", (w * rng.uniform(0.6, 1.0), th * 0.95, 0.05), (xc + J(rng, 0.05), y + dy - 0.03, z + h), rng,
                                jit=0.2, tint=T(rng, 0.3))
                    kit.moss_clump(B, xc, y + dy - th * 0.42, z + h - 0.01, rng, n=rng.randint(3, 6), spread=w * 0.35, size=0.075)
                    if rng.random() < 0.6:
                        stone_block(B, "moss", (w * rng.uniform(0.2, 0.5), 0.04, rng.uniform(0.08, 0.22)),
                                    (xc + J(rng, w * 0.25), y + dy - th / 2 - 0.02, z + h - 0.07), rng, jit=0.3, tint=T(rng, 0.3))
                elif rng.random() < moss * 0.3:                 # 石缝里挂下来的一小条
                    stone_block(B, "moss", (w * rng.uniform(0.3, 0.6), 0.04, 0.07), (xc + J(rng, 0.1), y + dy - th / 2 - 0.015, z + h - 0.03), rng,
                                jit=0.3, tint=T(rng, 0.3))
            x += w
        z += h
        row += 1
        if not any_:
            break
    # 墙根：碎石 + 苔（接住墙脚，不让它一条直线切进地面）
    x = x0
    while x < x1:
        if rng.random() < 0.65:
            r = rng.uniform(0.10, 0.26)
            stone_block(B, "stone", (r * 1.5, r, r * 0.8), (x, y - th / 2 - rng.uniform(0.05, 0.3), r * 0.3), rng, jit=0.22,
                        rot=(J(rng, 0.3), J(rng, 0.3), rng.uniform(0, 3)), tint=T(rng, 0.3))
        if rng.random() < 0.6:
            kit.moss_clump(B, x, y - th / 2 - 0.1, 0.02, rng, n=3, spread=0.2, size=0.07)
        x += rng.uniform(0.25, 0.6)


def rubble_wall(B, x0, x1, y, top, rng, moss=0.6):
    """乱石墙（右边那种）：大小不一的毛石干垒，一层压一层、互相咬着，越往上越小；塌下来的滚在墙脚。"""
    xb = x0 + 0.3
    while xb < x1:
        hb = min(top(xb), top(xb + 0.39)) - 0.3
        if hb > 0.1:
            B.box("dark_in", (0.4, 0.3, hb), (xb + 0.2, y + 0.3, hb / 2))
        xb += 0.4
    for (yy, k, sc_) in ((y + 0.12, 1.0, 1.0), (y - 0.28, 0.5, 0.8)):
        z = 0.0
        while z < 2.6:
            h = rng.uniform(0.2, 0.38) * sc_
            x = x0 - rng.uniform(0, 0.3)
            any_ = False
            while x < x1:
                w = rng.uniform(0.3, 0.8) * sc_
                xc = x + w / 2
                tp = top(xc) * k
                if z + h * 0.6 < tp:
                    any_ = True
                    hh = h * rng.uniform(0.85, 1.2)
                    last = z + h * 1.6 >= tp
                    stone_block(B, "stone", (w, rng.uniform(0.35, 0.55), hh), (xc, yy + J(rng, 0.07), z + hh / 2), rng, jit=0.12,
                                rot=(J(rng, 0.05), J(rng, 0.07), J(rng, 0.12)), tint=T(rng, 0.32), round_top=0.16)
                    if last and rng.random() < moss:
                        stone_block(B, "moss", (w * rng.uniform(0.5, 0.9), 0.4, 0.05), (xc, yy - 0.03, z + hh), rng, jit=0.25, tint=T(rng, 0.3))
                        kit.moss_clump(B, xc, yy - 0.2, z + hh - 0.02, rng, n=rng.randint(2, 5), spread=w * 0.35, size=0.075)
                    elif rng.random() < moss * 0.2:
                        kit.moss_clump(B, xc, yy - 0.26, z + hh * 0.6, rng, n=2, spread=0.1, size=0.05)
                x += w * 0.97
            z += h * 0.93
            if not any_:
                break
    x = x0 - 0.2
    while x < x1:                                          # 滚落的石头
        if rng.random() < 0.5:
            r = rng.uniform(0.10, 0.24)
            stone_block(B, "stone", (r * 1.4, r, r * 0.85), (x, y - 0.6 - rng.uniform(0.0, 0.35), r * 0.32), rng, jit=0.22,
                        rot=(J(rng, 0.3), J(rng, 0.3), rng.uniform(0, 3)), tint=T(rng, 0.3), round_top=0.2)
            if rng.random() < 0.5:
                kit.moss_clump(B, x, y - 0.7, r * 0.5, rng, n=2, spread=0.1, size=0.05)
        x += rng.uniform(0.3, 0.8)


def build_ground(B, rng):
    # 湿石台：大小不一的石板，缝里黑；几块略沉下去积水（更反光）
    y = -2.6
    while y < 1.7:
        d = rng.uniform(0.5, 0.9)
        x = -12.5
        while x < 12.5:
            w = rng.uniform(0.7, 1.5)
            sunk = rng.random() < 0.25
            B.box("path", (w - 0.03, d - 0.03, 0.25), (x + w / 2, y + d / 2, -0.125 - (0.012 if sunk else 0) + J(rng, 0.005)),
                  rot=(J(rng, 0.003), J(rng, 0.003), 0), tint=T(rng, 0.25))
            x += w
        y += d
    B.box("dark_in", (30, 5, 0.1), (0, -0.4, -0.2))
    B.box("dark_in", (30, 0.3, 3.0), (0, -2.6, -1.7))                                   # 挡土墙石缝后面
    # 前沿挡土墙（画面最底下那条暗石）
    x = -12.5
    while x < 12.5:
        w = rng.uniform(0.7, 1.4)
        for row in range(5):
            hh = rng.uniform(0.32, 0.42)
            stone_block(B, "stone_dark", (w - 0.03, 0.5, hh - 0.03), (x + w / 2 + (0.3 if row % 2 else 0), -2.85 + J(rng, 0.03), -0.28 - row * 0.4),
                        rng, jit=0.06, tint=T(rng, 0.35))
        if rng.random() < 0.55:
            kit.moss_clump(B, x + w / 2, -3.08, -0.10, rng, n=4, size=0.08)
            stone_block(B, "moss", (w * 0.5, 0.05, rng.uniform(0.1, 0.3)), (x + w / 2 + J(rng, 0.2), -3.12, -0.22), rng, jit=0.3, tint=T(rng, 0.3))
        x += w
    # 后沿：一道矮石坎（外面就是山谷），断断续续，顶上长苔
    x = -3.0
    while x < 3.2:
        if rng.random() < 0.16:
            x += rng.uniform(0.4, 0.9)
            continue
        w = rng.uniform(0.6, 1.1)
        h = rng.uniform(0.20, 0.34)
        stone_block(B, "stone", (w - 0.03, 0.4, h), (x + w / 2, 1.85, h / 2), rng, jit=0.08, rot=(0, 0, J(rng, 0.05)), tint=T(rng, 0.3), round_top=0.08)
        if rng.random() < 0.75:
            stone_block(B, "moss", (w * rng.uniform(0.4, 0.95), 0.38, 0.05), (x + w / 2, 1.82, h), rng, jit=0.25, tint=T(rng, 0.3))
            kit.moss_clump(B, x + w / 2, 1.72, h, rng, n=3, spread=0.2, size=0.06)
        x += w


def build_mid(mats, rng):
    """角色身后的一切：地、墙、柱列和柱间的枋。"""
    B = kit.Builder("mid")
    build_ground(B, rng)

    # ---- 左：条石墙，从亭里往左一级级高上去（概念图左下那几级），再往左是塌了一个口子的高墙
    def top_l(x):
        if x > -3.25: return 0.0
        if x > -3.55: return 0.62
        if x > -4.0: return 1.05
        if x > -4.45: return 1.75
        if x > -6.6: return 2.15 + 0.25 * math.sin(x * 2.1)
        if x > -7.5: return 1.1                           # 塌口
        return 2.9 + 0.3 * math.sin(x * 1.7)
    ashlar_wall(B, -12.5, -3.25, 2.05, top_l, rng)
    # 塌口里掉下来的条石
    for (x, z, r) in ((-7.2, 0.16, 0.2), (-6.9, 0.14, -0.3), (-7.5, 0.5, 0.5)):
        stone_block(B, "stone", (0.7, 0.5, 0.32), (x, 1.55, z), rng, jit=0.08, rot=(J(rng, 0.2), r * 0.4, r), tint=T(rng, 0.25))
    kit.moss_clump(B, -7.1, 1.4, 0.3, rng, n=5, spread=0.4, size=0.08)

    # ---- 右：乱石墙，从柱脚边起，往右高上去
    def top_r(x):
        if x < 3.05: return 0.0
        return min(0.35 + (x - 3.05) * 0.75, 1.25) + 0.12 * math.sin(x * 3.0) + (0.9 if x > 7.2 else 0.0)
    rubble_wall(B, 3.05, 12.5, 1.75, top_r, rng)

    # ---- 柱列（都在后排，不挡打斗）：概念图里的左右两根 + 两端各一根
    zt = ZT
    column(B, COL_L, BACK_Y, zt, rng)
    column(B, COL_R, BACK_Y, zt, rng, r=0.16)
    column(B, END_R, BACK_Y, zt, rng, lean=0.05)
    xl = column(B, END_L, BACK_Y, 2.55, rng, lean=-0.10, broken=True)       # 左端这根断了，上半截连着屋架一起塌了
    for x in (COL_L, COL_R, END_R + 0.05):
        column_head(B, x, BACK_Y, zt, rng)
    # 额枋：两根主柱之间的大枋（跨得很大，中间下垂），穿过柱子出头、带销，柱角有雀替和斜撑
    timber(B, "wood_old", (COL_L, BACK_Y, ZT - 0.35), (COL_R, BACK_Y, ZT - 0.35), 0.17, 0.34, rng, sag=0.10, n=7)
    for x, s in ((COL_L, -1), (COL_R, 1)):
        tenon(B, x, BACK_Y, ZT - 0.35, s, rng, w=0.13, h=0.24)
        bracket(B, x, BACK_Y, ZT - 0.52, -s, rng)
    # 右边：主柱—壁柱—端柱之间三道穿枋（板壁的骨架），还挂着几块没掉的壁板
    post_x = COL_R + 0.62
    B.cyl("wood_old", (post_x, BACK_Y, 0.9), (post_x + 0.02, BACK_Y, ZT - 0.05), 0.085, seg=8, tint=T(rng, 0.15))
    for z, x1 in ((1.95, END_R), (2.55, END_R), (3.15, 5.2)):
        timber(B, "wood_old", (COL_R, BACK_Y, z), (x1, BACK_Y, z + J(rng, 0.03)), 0.09, 0.15, rng, n=3, broken=(False, x1 < END_R))
        tenon(B, COL_R, BACK_Y, z, -1, rng, w=0.07, h=0.12)
    for (x, za, zb, r) in ((5.05, 1.95, 3.15, 0.0), (5.27, 2.0, 3.1, 0.02), (5.5, 1.95, 2.9, -0.03), (5.72, 2.3, 3.15, 0.0), (4.4, 2.55, 3.15, 0.04)):
        B.box("plank", (0.19, 0.035, zb - za), (x, BACK_Y - 0.08, (za + zb) / 2), rot=(0, r, 0), tint=T(rng, 0.3))
    # 左边：主柱往左的三道穿枋（概念图左上那几根横木）——上两道断了，只剩一截悬着；最下一道还搭在断柱上
    timber(B, "wood_old", (COL_L, BACK_Y, 2.20), (xl, BACK_Y, 2.24), 0.10, 0.16, rng, n=3)
    timber(B, "wood_old", (COL_L, BACK_Y, 2.80), (COL_L - 1.05, BACK_Y, 2.76), 0.10, 0.16, rng, n=2, broken=(False, True))
    timber(B, "wood_old", (COL_L, BACK_Y, 3.30), (COL_L - 0.62, BACK_Y, 3.32), 0.10, 0.16, rng, n=2, broken=(False, True))
    for z in (2.20, 2.80, 3.30):
        tenon(B, COL_L, BACK_Y, z, 1, rng, w=0.07, h=0.12)
    # 塌下来的屋架：几根椽子和一段檩斜靠在左墙上（墙头被砸缺了一块），底下压着碎瓦
    for i in range(6):
        xa = -4.5 - i * 0.22 + J(rng, 0.1)
        B.beam("wood_old", (xa, 1.3 + J(rng, 0.3), 3.5 + J(rng, 0.3)), (xa - 1.7 + J(rng, 0.3), 1.6 + J(rng, 0.2), 1.9 + J(rng, 0.25)),
               0.07, tint=T(rng, 0.3))
    timber(B, "wood_old", (-4.25, 1.0, 4.0), (-6.9, 1.5, 2.25), 0.2, 0.2, rng, n=4, broken=(True, False))
    for _ in range(14):
        B.box("tile", (0.2, 0.14, 0.03), (rng.uniform(-6.6, -4.3), rng.uniform(0.7, 1.5), 0.03 + rng.uniform(0, 0.05)),
              rot=(J(rng, 0.3), J(rng, 0.3), rng.uniform(0, 3)), tint=T(rng, 0.3))
    return B


def build_roof(mats, rng):
    """挑檐木架（在角色前面 / 上方）：后排柱上挑出来的挑梁 + 斜撑，瓜柱托檩，檩上椽子，瓦只剩几片。
    坏法：左端整片塌了（见 build_mid 里靠在墙上的那堆），檐檩失了支点往下坠，椽尾烂得长短不齐。"""
    B = kit.Builder("roof")
    ry, rz = RIDGE
    ey, ez = EAVE
    ty, tz = TAIL
    x_break = -4.45                                         # 这以左塌了
    frames = (COL_L, COL_R, END_R)
    for x in frames:
        # 挑梁：从后排柱头往前挑出去；斜撑从柱身顶到挑梁中段；梁头雕成收分的两级
        B.beam("wood_old", (x, BACK_Y + 0.9, ZT + 0.13), (x, ey - 0.25, ZT - 0.09), 0.17, 0.30, tint=T(rng, 0.15))
        B.beam("wood", (x, ey - 0.25, ZT - 0.13), (x, ey - 0.45, ZT - 0.15), 0.13, 0.18, tint=T(rng, 0.15))
        B.beam("wood_old", (x, BACK_Y - 0.14, ZT - 1.2), (x, -0.9, ZT - 0.17), 0.12, tint=T(rng, 0.15))
        B.box("wood", (0.2, 0.2, 0.08), (x, BACK_Y - 0.2, ZT - 1.23), rot=(0.5, 0, 0), tint=0.8)      # 斜撑的垫木
        # 瓜柱（立在挑梁上托檩）+ 柱脚的墩
        for (py, pz) in ((ry, rz), ((ry + ey) / 2, (rz + ez) / 2 + 0.03)):
            base = ZT + 0.13 - 0.22 * (BACK_Y + 0.9 - py) / (BACK_Y + 0.9 - ey + 0.25) + 0.15
            B.box("wood", (0.26, 0.26, 0.10), (x, py, base + 0.02), tint=T(rng, 0.15))
            B.cyl("wood_old", (x, py, base), (x, py, pz - 0.10), 0.085, seg=8, tint=T(rng, 0.15))
            B.box("wood", (0.5, 0.13, 0.08), (x, py, pz - 0.13), tint=T(rng, 0.15))              # 替木
    # 檩：脊檩、金檩、檐檩。左头断在 x_break（劈茬），右头出山
    x1 = END_R + 0.75
    for (py, pz, sag) in ((ry, rz, 0.10), ((ry + ey) / 2, (rz + ez) / 2 + 0.03, 0.16), (ey, ez, 0.24)):
        xa = x_break + J(rng, 0.25)
        seg = 0.0
        prev = xa
        for xs in (COL_L, COL_R, x1):
            if xs <= prev:
                continue
            timber(B, "wood_old", (prev, py, pz - (0.30 if prev == xa and py == ey else 0.0)), (xs, py, pz), 0.19, 0.19, rng,
                   sag=sag if (prev < COL_R and xs > COL_L) else 0.03, n=7 if xs - prev > 4 else 3,
                   broken=(prev == xa, False))
            prev = xs
    # 椽子：每 0.34 m 一根；状态 = 完整 / 没了 / 只剩上半 / 只剩下半（挂在檐檩上）
    slope = Vector((0, ty - ry, tz - rz))
    state = {}
    x = x_break + 0.2
    i = 0
    while x < x1 - 0.1:
        r = rng.random()
        # 中间那跨（概念图正上方）坏得最厉害，两头靠柱子的地方好一些
        bad = 0.12 + 0.62 * math.exp(-((x - 0.4) / 2.0) ** 2)
        if r < bad * 0.45:
            st = "gone"
        elif r < bad * 0.75:
            st = "upper"
        elif r < bad:
            st = "lower"
        else:
            st = "full"
        state[i] = (x, st)
        mid = 1 - abs((x - (COL_L + COL_R) / 2) / 6.0)
        dz = -0.20 * max(mid, 0) + J(rng, 0.02)
        a = Vector((x, ry, rz + 0.11))
        b = a + slope * rng.uniform(0.97, 1.06) + Vector((0, 0, dz))
        t = T(rng, 0.3)
        if st == "full":
            B.beam("wood", a, b, 0.07, tint=t)
        elif st == "upper":
            f = rng.uniform(0.3, 0.7)
            B.beam("wood", a, a.lerp(b, f), 0.07, tint=t)
            splinter(B, "wood", a.lerp(b, f), slope, 0.07, rng)
        elif st == "lower":
            f = rng.uniform(0.55, 0.8)
            # 上头失了搭接，以檐檩为轴往下耷拉
            pivot = Vector((x, ey, ez + 0.11 + dz))
            droop = rng.uniform(0.1, 0.5)
            d = (b - a).normalized()
            d2 = Vector((0, d.y * math.cos(droop) + d.z * math.sin(droop) * 0, d.z - droop * 0.5)).normalized()
            B.beam("wood", pivot - d * (1 - f) * slope.length * 0.5, pivot + d2 * rng.uniform(0.5, 0.95), 0.07, tint=t)
            splinter(B, "wood", pivot - d * (1 - f) * slope.length * 0.5, -d, 0.07, rng)
        x += 0.34
        i += 1
    # 挂瓦条（横在椽子上的细木条）+ 残瓦：只在连着两根以上完整椽子的地方才留得住
    keys = sorted(state)
    runs, cur = [], []
    for k in keys:
        if state[k][1] == "full":
            cur.append(state[k][0])
        else:
            if len(cur) >= 2:
                runs.append((cur[0], cur[-1]))
            cur = []
    if len(cur) >= 2:
        runs.append((cur[0], cur[-1]))
    sl = slope.normalized()
    L = slope.length
    for (xa, xb) in runs:
        mid = 1 - abs(((xa + xb) / 2 - (COL_L + COL_R) / 2) / 6.0)
        dz = -0.20 * max(mid, 0)
        for s in (0.15, 0.32, 0.5, 0.68, 0.86):
            if rng.random() < 0.25:
                continue
            p = Vector((0, ry, rz + 0.16)) + slope * s + Vector((0, 0, dz * s))
            timber(B, "wood", (xa - 0.12, p.y, p.z), (xb + 0.12, p.y, p.z), 0.045, 0.035, rng, n=2,
                   broken=(rng.random() < 0.5, rng.random() < 0.5))
        # 瓦垄：一垄一垄的筒瓦，上下两头参差
        xx = xa - 0.08
        s_lo, s_hi = rng.uniform(0.0, 0.12), rng.uniform(0.8, 1.0)
        while xx < xb + 0.1:
            a_s = max(0.0, s_lo + J(rng, 0.05))
            b_s = min(1.02, s_hi + J(rng, 0.08))
            n = max(2, int((b_s - a_s) * L / 0.26))
            for j in range(n):
                if rng.random() < 0.06:
                    continue
                s0 = a_s + (b_s - a_s) * j / n
                s1 = a_s + (b_s - a_s) * (j + 1.12) / n
                p0 = Vector((xx, ry, rz + 0.23)) + slope * s0 + Vector((0, 0, dz * s0))
                p1 = Vector((xx, ry, rz + 0.23)) + slope * s1 + Vector((0, 0, dz * s1 - 0.012))
                B.cyl("tile", p0, p1, 0.092, seg=6, r2=0.066, tint=tuple(c * (1.06 if j % 2 else 0.94) for c in T(rng, 0.25)))
            # 垄沟里的板瓦（暗一档）
            p0 = Vector((xx + 0.1, ry, rz + 0.17)) + slope * a_s
            p1 = Vector((xx + 0.1, ry, rz + 0.17)) + slope * b_s
            B.beam("tile", p0 + Vector((0, 0, dz * a_s)), p1 + Vector((0, 0, dz * b_s)), 0.11, 0.03, tint=0.55)
            if rng.random() < 0.3:
                pm = Vector((xx + 0.1, ry, rz + 0.22)) + slope * rng.uniform(a_s, b_s)
                kit.moss_clump(B, pm.x, pm.y, pm.z + dz * 0.5, rng, n=3, spread=0.12, size=0.06)
            xx += 0.2
    # 后坡：从前坡的破洞里看进去是屋顶的里面（望板 + 椽子，暗），所以前坡的骨架后面不是天、是黑的；
    # 只有正中间那一大片前后坡都没了，天光从那儿漏下来
    by, bz = BACK_Y + 0.75, ZT - 0.13
    x = x_break + 0.1
    while x < x1 - 0.05:
        w = rng.uniform(0.25, 0.5)
        bad = 0.05 + 0.85 * math.exp(-((x + w / 2 - 0.4) / 1.7) ** 2)
        if rng.random() > bad:
            f0 = 0.0 if rng.random() < 0.8 else rng.uniform(0.0, 0.3)
            f1 = 1.0 if rng.random() < 0.7 else rng.uniform(0.6, 1.0)
            a = Vector((x + w / 2, ry + 0.05, rz + 0.05))
            b = Vector((x + w / 2, by, bz))
            B.beam("wood_old", a.lerp(b, f0), a.lerp(b, f1), w - 0.015, 0.03, tint=tuple(c * 0.45 for c in T(rng, 0.3)))
            if rng.random() < 0.6:
                B.beam("wood", a.lerp(b, f0) - Vector((0, 0, 0.05)), a.lerp(b, f1) - Vector((0, 0, 0.05)), 0.07, tint=0.6)
        x += w
    # 檐口：连檐（封檐板）只剩几段，有一段一头脱了斜挂着；檐下垂着烂断的椽尾和木条（概念图顶上那排参差的茬）
    x = x_break + 0.6
    while x < x1 - 0.5:
        w = rng.uniform(0.7, 1.7)
        mid = 1 - abs((x + w / 2 - (COL_L + COL_R) / 2) / 6.0)
        z = tz - 0.20 * max(mid, 0) + 0.04
        r = rng.random()
        if r < 0.45:
            timber(B, "wood", (x, ty + 0.03, z), (x + w, ty + 0.03, z + J(rng, 0.03)), 0.04, 0.15, rng, n=2, broken=(True, True))
        elif r < 0.6 and not (-1.0 < x < 1.4):
            timber(B, "wood", (x, ty + 0.03, z), (x + w * 0.8, ty + 0.03, z - w * 0.45), 0.04, 0.15, rng, n=2, broken=(False, True))
        x += w + rng.uniform(0.0, 0.6)
    for _ in range(26):
        x = rng.uniform(x_break + 0.2, x1 - 0.3)
        mid = 1 - abs((x - (COL_L + COL_R) / 2) / 6.0)
        z = ez - 0.24 * max(mid, 0) - 0.05
        Ld = rng.uniform(0.06, 0.34) * (0.6 + 0.6 * rng.random())
        yy = rng.uniform(ty, ey)
        zz = z - (ey - yy) * 0.55
        B.beam("wood_old", (x, yy, zz + 0.05), (x + J(rng, 0.12), yy + J(rng, 0.05), zz - Ld), rng.uniform(0.03, 0.065), tint=T(rng, 0.35))
    # 檐下垂的藤和烂草绳（只在两头靠柱子的地方，中间留给那根黑雨线）
    for _ in range(9):
        x = rng.choice((rng.uniform(x_break + 0.2, COL_L + 0.7), rng.uniform(COL_R - 0.9, x1 - 0.2)))
        Lv = rng.uniform(0.3, 1.0)
        pts = [Vector((x + 0.04 * math.sin(k * 1.3 + x), ty + 0.1, tz - 0.05 - Lv * k / 5)) for k in range(6)]
        for p, q in zip(pts, pts[1:]):
            B.cyl("moss", p, q, 0.012, seg=4, tint=T(rng, 0.3))
        if rng.random() < 0.6:
            kit.moss_clump(B, pts[-1].x, pts[-1].y, pts[-1].z, rng, n=2, spread=0.04, size=0.04)
    return B


def sp(D, px, row):
    """屏幕 (px, row) + 距离 D → 世界坐标（和 diaojiao/scene.py 里同一个换算）。"""
    return ((px - 320) / 320 * 9.4 * D / CAM_DIST, D - CAM_DIST,
            CAM_Z - D * math.tan(CAM_PITCH) + (180 - row) / 180 * 5.3 * D / CAM_DIST)


TOWER_PX, TOWER_BASE_ROW, TOWER_TOP_ROW = 320 + (900 - 768) * K, 266, 190     # 概念图里塔的位置；塔根沉在峰林和雾后面


def build_tower(mats, rng):
    B = kit.Builder("tower")
    Dt = 8000
    xt, yt, zb = sp(Dt, TOWER_PX, TOWER_BASE_ROW)
    _, _, ztop = sp(Dt, TOWER_PX, TOWER_TOP_ROW)
    alley.needle_tower(B, xt, yt, zb, ztop - zb, rng)
    return B


def main():
    out = os.path.abspath(sys.argv[1])
    passes = sys.argv[2:] or ["mid", "fg", "tower", "crane"]
    os.makedirs(out, exist_ok=True)
    sc = alley.reset()
    sc.render.film_transparent = True
    mats = kit.make_materials()
    # 雨后的苔要发绿（用户 12-16：要雨后发绿的苔藓），石头压暗一点好和后面的雾山分开
    mats["moss"].node_tree.nodes["Mix"].inputs["A"].default_value = (0.026, 0.078, 0.020, 1)
    mats["stone"].node_tree.nodes["Mix"].inputs["A"].default_value = (0.052, 0.057, 0.064, 1)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85
    groups = {}
    for name, fn, seed in (("mid", build_mid, 7), ("fg", build_roof, 21), ("tower", build_tower, 3)):
        groups[name] = fn(mats, random.Random(seed)).flush(mats)
    cr, arm, puddle = crane.build()
    for o in (arm, puddle):
        o.location = (CRANE_X, PLAY_Y, 0)
    groups["crane"] = [cr]
    groups["mid"].append(puddle)

    alley.sun("rim", (math.radians(-60), 0, math.radians(200)), 1.2, (0.75, 0.8, 0.9), angle=0.2)
    # 阴天的顶光：顶面亮、正面灰、底和缝暗
    alley.sun("top", (math.radians(18), math.radians(-10), 0), 2.6, (0.8, 0.86, 0.95), angle=0.6)
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.lens = 36 * CAM_DIST / 18.8
    cam_d.clip_end = 20000
    cam.location = (0.0, -CAM_DIST, CAM_Z)
    cam.rotation_euler = (math.radians(90) - CAM_PITCH, 0, 0)

    sc.render.resolution_percentage = 100
    sc.cycles.samples = int(os.environ.get("SAMPLES", "64"))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "16"
    bpy.context.view_layer.update()

    def scr(p):
        v = world_to_camera_view(sc, cam, Vector(p))
        return [round(v.x * 640, 2), round((1 - v.y) * 360, 2)]

    json.dump({
        "px_per_m": 640 / 18.8, "concept_to_game": K,
        "hero_feet": scr((HERO_X, PLAY_Y, 0)), "crane_feet": scr((CRANE_X, PLAY_Y, 0)),
        "crane_top": scr((CRANE_X - 0.33, PLAY_Y, crane.HEIGHT_M)),
        "rain_line_top": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, PLAY_Y, ZT - 0.5)),
        "rain_line_bead": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, PLAY_Y, 3.08)),
        "rain_line_end": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, PLAY_Y, 2.66)),
        "floor_back": scr((0, 1.7, 0)), "floor_front": scr((0, -2.6, 0)), "curb_top": scr((0, 1.85, 0.3)),
        "eave_row": scr((0, TAIL[0], TAIL[1]))[1], "col_l": scr((COL_L, BACK_Y, 0.3)), "col_r": scr((COL_R, BACK_Y, 0.3)),
        "tower": [TOWER_PX, TOWER_BASE_ROW, TOWER_TOP_ROW],
        "concept_frame": [scr((-768 / crane.PX_PER_M_CONCEPT, PLAY_Y, 700 / crane.PX_PER_M_CONCEPT)),
                          scr((768 / crane.PX_PER_M_CONCEPT, PLAY_Y, -68 / crane.PX_PER_M_CONCEPT))],
    }, open(os.path.join(out, "layout.json"), "w"), indent=1)

    for name in passes:
        for g, objs in groups.items():
            for o in objs:
                o.visible_camera = (g == name)
                # 塔极远，不参与近景的光影；近景也别给塔投影
                o.hide_render = ("thread" in o.name) or ((g == "tower") != (name == "tower"))
        if name == "crane":
            sc.render.resolution_x, sc.render.resolution_y = 2560, 1440
            sc.cycles.filter_width = 1.5
            sc.cycles.samples = 24
            a, b = scr((CRANE_X - 1.6, PLAY_Y, 3.25)), scr((CRANE_X + 0.6, PLAY_Y, -0.05))
            sc.render.use_border = True
            sc.render.use_crop_to_border = False
            sc.render.border_min_x, sc.render.border_max_x = a[0] / 640, b[0] / 640
            sc.render.border_min_y, sc.render.border_max_y = 1 - b[1] / 360, 1 - a[1] / 360
        else:
            sc.render.resolution_x, sc.render.resolution_y = 640, 360
            sc.cycles.filter_width = 0.01
            sc.render.use_border = False
        sc.render.filepath = os.path.join(out, "crane4x.png" if name == "crane" else name + ".png")
        bpy.ops.render.render(write_still=True)
        print("pass", name, "done")


if __name__ == "__main__":
    main()
