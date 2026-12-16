"""《烛城》开场可玩段 · 把 3D 场景渲染成横向卷轴用的分层长图

  python strips.py alley out_dir/     # 寄居巷：第一屏 = scene.py 的开局雨巷构图，往右接两栋楼
  python strips.py village out_dir/   # 据点坡地村落（village.py）
  python strips.py road  out_dir/     # 出村的崖边路：矮石栏、崖下屋顶，越走越空
  python strips.py far   out_dir/     # 远景：针塔 / 峰林 / 峰丛 / 梯田坡，各一层

每个“层”单独渲染一张透明底多层 EXR（Combined + Depth），再由 strips_px.py 加雾、分色成 PNG。
  活动层（front / fg）用正交相机：横向卷轴里每栋楼都是正立面，不会一边露侧墙。
  后排（back）和远景用 scene.py 原来的长焦透视相机：远处自然缩小。
构件、材质、灯光全部沿用 kit.py / scene.py，这里只管摆放和分层。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit    # noqa: E402
import scene as S  # noqa: E402
import village  # noqa: E402  （会往 kit.MATS 里加村子用的材质，要在 make_materials 之前）

PPM = S.PX_PER_M
CAM_DIST, CAM_PITCH, CAM_Z = S.CAM_DIST, S.CAM_PITCH, S.CAM_Z

# 每一段的取景。x0/x1 = 活动层世界坐标范围（米）；pad_top / pad_bottom = 在原 360 行构图的
# 上方 / 下方多渲染的行数（镜头在段与段之间上下挪 40 行，要留出余量）。主角脚底在第 pad_top + 303 行。
SECTIONS = {
    "alley": dict(x0=-10.5, x1=26.0, pad_top=60, pad_bottom=0),
    "road": dict(x0=-1.0, x1=38.0, pad_top=0, pad_bottom=60),
    "village": dict(x0=-2.0, x1=38.6, pad_top=100, pad_bottom=0),
}
FAR_W = 1680   # 远景层宽度（设计像素 -520 … 1160）


def path_and_wall(B, rng, x0, x1, wall_rows=6):
    """湿青石板路（往镜头这边铺到 village.YF）+ 路前沿的石砌挡土墙。"""
    village.slabs(B, rng, x0, x1, 0.0)
    yw = village.YF - 0.25
    x = x0
    while x < x1:
        w = rng.uniform(0.7, 1.4)
        for row in range(wall_rows):
            hh = rng.uniform(0.32, 0.42)
            B.box("stone_dark", (w - 0.04, 0.5, hh - 0.04), (x + w / 2 + (0.3 if row % 2 else 0), yw, -0.3 - row * 0.4),
                  tint=(1 + kit.jit(rng, 0.3)) * max(0.45, 1.0 - 0.1 * row))
        if rng.random() < 0.3:
            kit.moss_clump(B, x + w / 2, yw - 0.2, -0.35, rng, n=3, size=0.08)
        x += w
    B.box("stone_dark", (x1 - x0, 1.6 - village.YF, wall_rows * 0.4 + 6), ((x0 + x1) / 2, (village.YF + 1.6) / 2, -0.3 - (wall_rows * 0.4 + 6) / 2))


def _low_wall_blocks(B, rng, x0, x1, gap=0.18):
    """旧版矮石栏（一排方块）。不再画出来，只留着按原样消耗随机数，免得后面的楼跟着全变。"""
    x = x0
    while x < x1:
        if rng.random() < gap:
            x += rng.uniform(0.6, 1.4)
            continue
        w = rng.uniform(0.5, 1.0)
        h = rng.uniform(0.35, 0.6)
        B.box("stone", (w - 0.05, 0.35, h), (x + w / 2, 1.35, h / 2), rot=(0, 0, kit.jit(rng, 0.05)), tint=kit.tint_of(rng, 0.3))
        if rng.random() < 0.5:
            kit.moss_clump(B, x + w / 2, 1.3, h, rng, n=3, size=0.07)
        x += w


def low_wall(B, rng, x0, x1, gap=0.18):
    """路后沿的矮石栏，后面是河谷。干垒的毛石两层、顶上压一条长石，隔两三米一根望柱（方柱、收顶）；
    年久失修：有几段塌了，只剩一层残石，滚下来的石头在路边长了苔（08 §4.4：常年落雨 + 没人修）。"""
    _low_wall_blocks(kit.Builder("null"), rng, x0, x1, gap)
    r = random.Random(int(x0 * 100) + 4177)
    Y = 1.35
    x = x0
    while x < x1:
        if r.random() < gap:                       # 塌掉的一段
            w = r.uniform(1.0, 2.0)
            xx = x
            while xx < x + w:
                ww = r.uniform(0.3, 0.55)
                if r.random() < 0.6:
                    hh = r.uniform(0.12, 0.22)
                    B.box("stone", (ww - 0.03, 0.32, hh), (xx + ww / 2, Y, hh / 2), rot=(0, 0, kit.jit(r, 0.12)), tint=kit.tint_of(r, 0.3))
                xx += ww
            for _ in range(r.randint(1, 3)):       # 滚到路上的
                B.blob("stone", (x + r.uniform(0.1, w), Y - r.uniform(0.35, 0.8), 0.08), r.uniform(0.10, 0.17), r,
                       squash=(1.25, 1.0, 0.7), tint=kit.tint_of(r, 0.3), rough=0.25)
            if r.random() < 0.7:
                kit.moss_clump(B, x + w / 2, Y - 0.3, 0.05, r, n=4, size=0.08)
            x += w
            continue
        seg = min(r.uniform(1.9, 3.3), x1 - x)
        # 望柱
        ph = r.uniform(0.80, 0.92)
        lean = kit.jit(r, 0.035)
        B.box("stone", (0.24, 0.26, ph), (x + 0.12, Y, ph / 2), rot=(0, lean, 0), tint=kit.tint_of(r, 0.2))
        B.box("stone", (0.30, 0.32, 0.06), (x + 0.12 + lean * ph, Y, ph + 0.03), rot=(0, lean, 0), tint=1.15)
        B.box("stone", (0.17, 0.19, 0.11), (x + 0.12 + lean * ph, Y, ph + 0.11), rot=(0, lean, 0), tint=1.05)
        # 两层毛石
        xx = x + 0.25
        top = []
        while xx < x + seg - 0.05:
            ww = min(r.uniform(0.30, 0.62), x + seg - xx)
            h1 = r.uniform(0.20, 0.28)
            B.box("stone", (ww - 0.03, 0.34, h1), (xx + ww / 2, Y, h1 / 2), rot=(0, 0, kit.jit(r, 0.05)), tint=kit.tint_of(r, 0.32))
            h2 = 0.0
            if r.random() < 0.9:
                h2 = r.uniform(0.15, 0.22)
                B.box("stone", (ww * r.uniform(0.72, 1.0), 0.30, h2), (xx + ww / 2 + kit.jit(r, 0.05), Y, h1 + h2 / 2),
                      rot=(kit.jit(r, 0.03), kit.jit(r, 0.04), kit.jit(r, 0.06)), tint=kit.tint_of(r, 0.32))
            top.append(h1 + h2)
            if r.random() < 0.22:
                kit.moss_clump(B, xx + ww / 2, Y - 0.2, 0.03, r, n=3, size=0.06)
            xx += ww
        # 压顶长石（有的缺了）
        xx = x + 0.25
        zt = (sum(top) / max(len(top), 1)) if top else 0.4
        while xx < x + seg - 0.2:
            ww = min(r.uniform(0.7, 1.25), x + seg - xx)
            if r.random() < 0.82:
                B.box("stone", (ww - 0.03, 0.42, 0.085), (xx + ww / 2, Y, zt + 0.05 + kit.jit(r, 0.015)),
                      rot=(0, kit.jit(r, 0.02), kit.jit(r, 0.03)), tint=1.12 + kit.jit(r, 0.12))
                if r.random() < 0.35:
                    kit.moss_clump(B, xx + ww * r.uniform(0.2, 0.8), Y - 0.1, zt + 0.1, r, n=3, size=0.055)
            xx += ww
        x += seg


def terraces(B, rng, levels):
    """后排台地：石砌挡土墙 + 顶面。levels: [(xa, xb, ya, yb, 顶高)]"""
    for (xa, xb, ya, yb, zt) in levels:
        B.box("stone_dark", (xb - xa, yb - ya, zt + 12), ((xa + xb) / 2, (ya + yb) / 2, zt - (zt + 12) / 2), tint=1.0)
        xx = xa
        while xx < xb:
            ww = rng.uniform(0.6, 1.2)
            zz = -0.2
            while zz < zt - 0.1:
                hh = rng.uniform(0.3, 0.5)
                B.box("stone", (ww - 0.05, 0.2, hh - 0.05), (xx + ww / 2, ya - 0.08, zz + hh / 2), tint=kit.tint_of(rng, 0.3))
                zz += hh
            if rng.random() < 0.5:
                kit.moss_clump(B, xx + ww / 2, ya - 0.15, zt, rng, n=4, size=0.1)
            xx += ww


def lantern_post(B, rng, x, y=1.7, h=2.9):
    """路边没点的送行白灯笼杆。"""
    B.beam("wood_old", (x, y, -0.2), (x + kit.jit(rng, 0.08), y, h), 0.11)
    B.beam("wood_old", (x, y, h - 0.25), (x + 0.75, y, h - 0.1), 0.07)
    kit.lantern(B, x + 0.7, y, h - 0.15, rng)
    kit.stone_pad(B, x, y, rng)


def build_alley(rng):
    F, BK, FG = kit.Builder("front"), kit.Builder("back"), kit.Builder("fg")
    lights = []
    path_and_wall(F, rng, -12.0, 28.0, wall_rows=7)
    low_wall(F, rng, 0.8, 10.2)
    # 灯芯家：门板上闩的吊脚楼，一层亮着一扇格窗（主角从这扇窗翻出来）
    kit.house(F, -9.6, 5.6, 1.2, rng, stilt=1.3, floors=(2.1, 2.5), decay=0.55, lit=(True, False),
              light_out=lights, lantern_lit=False)
    kit.awning(F, -4.1, -2.2, 1.6, 2.9, 1.6, 0.5, rng)
    kit.chest(F, -3.5, 0.9, 0, rng, w=0.8)
    kit.chest(F, -3.4, 0.95, 0.48, rng, w=0.6, h=0.38, rot=0.15)
    kit.chest(F, -2.6, 1.0, 0, rng, w=0.6, h=0.4, rot=-0.1)
    # 往右：巷子收窄，两栋贴路的楼，一新一老
    kit.house(F, 11.0, 5.2, 1.2, rng, stilt=1.5, floors=(2.2, 2.3), decay=0.3, lit=(False, False), light_out=lights)
    kit.house(F, 17.4, 5.6, 1.3, rng, stilt=1.2, floors=(2.0, 2.6), decay=0.8, lit=(False, True), light_out=lights)
    kit.chest(F, 16.4, 0.95, 0, rng, w=0.7, h=0.42, rot=0.1)
    lantern_post(F, rng, 23.9, y=1.5)

    # 后排：台地上的楼（左边第一屏照旧，右边跟着两栋近楼往上叠）
    terraces(BK, rng, ((-14, -4.3, 5.6, 9.0, 2.0), (-14, -3.2, 9.0, 15.0, 3.4), (-16, -5.5, 15.0, 40.0, 7.5),
                       (10.4, 30, 5.8, 9.0, 2.0), (10.0, 30, 9.0, 15.0, 3.4), (9.6, 30, 15.0, 40.0, 7.5)))
    for (x, w, y, st, fl, dc, lit, g, bal) in (
            (-11.5, 5.0, 7.5, 2.6, (2.2, 2.4), 0.7, (False, False), 2.0, True),
            (-7.6, 4.4, 9.5, 3.2, (2.3, 2.3), 0.4, (False, True), 3.4, False),
            (-13, 6.0, 16, 2.0, (2.2, 2.6), 0.8, (False, False), 7.5, True),
            (12.4, 4.8, 7.6, 2.8, (2.2, 2.4), 0.6, (False, False), 2.0, True),
            (18.6, 4.4, 9.6, 3.0, (2.3, 2.3), 0.5, (True, False), 3.4, False),
            (24.0, 5.0, 7.4, 2.4, (2.1, 2.4), 0.7, (False, False), 2.0, True),
            (14.5, 6.0, 16, 2.0, (2.2, 2.6), 0.7, (False, False), 7.5, True),
            (22.5, 5.4, 17, 2.2, (2.2, 2.4), 0.5, (False, False), 7.5, False)):
        kit.house(BK, x, w, y, rng, stilt=st, floors=fl, decay=dc, lit=lit, ground=g, props=False, door=False,
                  balcony=bal, light_out=lights)
    # 崖下顺着河谷跌下去的几栋（只露屋顶和上层）+ 崖面
    BK.poly("stone", [Vector((0.5, 1.6, 0)), Vector((10.4, 1.6, 0)), Vector((10.4, 40, -30)), Vector((0.5, 40, -30))],
            [(0, 1, 2, 3)], tint=0.6)
    for (x, w, y, st, fl, dc, g, bal) in ((7.6, 5.0, 5.0, 7.0, (2.2, 2.4), 0.6, -10.5, False), (2.2, 4.6, 13.0, 5.0, (2.2, 2.3), 0.7, -11.5, False),
                                          (-2.4, 4.2, 22.0, 6.0, (2.1, 2.4), 0.5, -14.6, True), (3.4, 4.4, 32.0, 6.0, (2.2, 2.2), 0.8, -15.2, False)):
        kit.house(BK, x, w, y, rng, stilt=st, floors=fl, decay=dc, lit=(False, False), ground=g, props=False, door=False,
                  balcony=bal, light_out=lights)
    # 前景压边：歪灯杆、箱笼（原来画面上沿还有一片前景檐口，底下没有房子托着，像飘在半空，已删）
    FG.beam("wood_old", (9.6, -6.0, -1.5), (9.2, -6.0, 3.4), 0.16)
    FG.beam("wood_old", (9.25, -6.0, 3.1), (7.9, -6.0, 3.35), 0.09)
    kit.lantern(FG, 8.0, -6.0, 3.3, rng)
    kit.chest(FG, 9.3, -6.3, -0.6, rng, w=1.0, d=0.6, h=0.6)
    kit.chest(FG, -9.0, -6.5, -0.6, rng, w=1.2, d=0.7, h=0.7)
    kit.chest(FG, -8.8, -6.4, 0.1, rng, w=0.9, d=0.6, h=0.55, rot=0.2)
    return {"front": [F], "back": [BK], "fg": [FG]}, lights


def rock(B, c, size, rng, mat="stone", tint=1.0, n=11):
    """一块毛石：随机点的凸包（有棱有面，不是方块也不是球）。size = 三个方向的半径。"""
    import bmesh
    bm = bmesh.new()
    for _ in range(n):
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        v = v.normalized() * rng.uniform(0.75, 1.0)
        bm.verts.new((c[0] + v.x * size[0], c[1] + v.y * size[1], c[2] + v.z * size[2]))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bm.verts.ensure_lookup_table()
    used = [v for v in bm.verts if v.link_faces]
    idx = {v: i for i, v in enumerate(used)}
    B.poly(mat, [v.co.copy() for v in used], [tuple(idx[v] for v in f.verts) for f in bm.faces], tint=tint)
    bm.free()


def rockfall(B, rng, x0):
    """路尽头的塌方：上面的山体垮下来一个斜坡，大石在下、碎石在上，压断了石栏、引路灯和一棵树。
    右边一直堆到画面顶，明确走不过去。"""
    def top(x):                       # 坡面轮廓：先缓后陡
        u = max(0.0, x - x0)
        return 0.25 * u + 0.30 * u ** 1.75
    # 泥土坡体：一块跟着坡面轮廓的深色底，石头之间露出来的是土
    xs = [x0 + 0.5 + 0.4 * i for i in range(20)]
    prof = [Vector((x, 0.7, max(0.0, top(x) - 0.25))) for x in xs]
    B.poly("stone_dark", [Vector((xs[0], 0.7, -0.2))] + prof + [Vector((xs[-1], 0.7, -0.2))], [tuple(range(len(prof) + 2))], tint=0.9)
    # 石头：从坡脚一层一层码上去，实打实堆满（不留悬空的），坡脚是半人高的大石，越往上越碎
    x = x0 + 0.2
    while x < x0 + 7.6:
        u = (x - x0) / 7.6
        h = top(x)
        z = 0.0
        while z < h + 0.1:
            r = rng.uniform(0.3, 0.6) * (1.25 - 0.5 * z / (h + 0.5)) * (1.1 - 0.3 * u)
            if rng.random() < 0.12 and z < h * 0.5:
                r *= 1.7
            for y in (-2.0, -1.0, 0.0):
                rock(B, (x + kit.jit(rng, 0.25), y + kit.jit(rng, 0.4), z + r * 0.5 + kit.jit(rng, 0.06)),
                     (r * rng.uniform(1.0, 1.5), r * rng.uniform(0.8, 1.2), r * rng.uniform(0.6, 0.9)), rng,
                     tint=(1 + kit.jit(rng, 0.3)) * (1.5 if y < -1.5 else 1.15))
            z += r * 1.05
        x += rng.uniform(0.45, 0.7)
    for k in range(16):               # 滚到路面上的碎石
        r = rng.uniform(0.06, 0.2)
        rock(B, (x0 - rng.uniform(0.0, 2.6) ** 1.0, rng.uniform(-2.2, 0.9), r * 0.5), (r * 1.3, r, r * 0.7), rng, tint=kit.tint_of(rng, 0.3), n=8)
    # 被带下来的树：树干斜插在坡上，根盘朝外翻着
    B.cyl("wood_old", (x0 + 0.7, -2.5, 0.45), (x0 + 4.4, -2.3, 2.6), 0.24, seg=7, r2=0.13)
    for k in range(7):
        a = math.tau * k / 7
        B.cyl("wood_old", (x0 + 0.7, -2.5, 0.45), (x0 + 0.3 + 0.2 * math.cos(a), -2.5 + 0.7 * math.cos(a), 0.45 + 0.7 * math.sin(a)), 0.08, seg=5, r2=0.03)
    # 砸倒的引路灯：灯杆横在石头上，灯灭了
    B.beam("wood_old", (x0 - 1.3, -1.0, 0.12), (x0 + 1.5, -1.5, 1.05), 0.09)
    kit.lantern(B, x0 - 1.45, -1.0, 0.42, rng, lit=False, r=0.15, h=0.32)
    # 苔
    for k in range(9):
        x = x0 + rng.uniform(0.6, 6.0)
        kit.moss_clump(B, x, -2.2, top(x) * rng.uniform(0.5, 0.95), rng, n=5, size=0.12)


def build_road(rng):
    F, BK = kit.Builder("front"), kit.Builder("back")
    lights = []
    path_and_wall(F, rng, -3.0, 40.0, wall_rows=10)
    low_wall(F, rng, 1.6, 29.6, gap=0.24)
    for x in (4.2, 13.0, 24.5):
        lantern_post(F, rng, x)
    rockfall(F, rng, 31.0)
    # 崖面 + 崖下的屋顶：越往前越少，把画面让给河谷和塔
    BK.poly("stone", [Vector((-3, 1.6, 0)), Vector((42, 1.6, 0)), Vector((42, 40, -30)), Vector((-3, 40, -30))], [(0, 1, 2, 3)], tint=0.6)
    for (x, w, y, st, fl, dc, g, bal) in ((0.6, 5.0, 5.0, 7.0, (2.2, 2.4), 0.6, -10.5, False), (7.4, 4.6, 13.0, 5.0, (2.2, 2.3), 0.7, -11.5, False),
                                          (2.0, 4.2, 22.0, 6.0, (2.1, 2.4), 0.5, -14.6, True), (12.0, 4.4, 30.0, 6.0, (2.2, 2.2), 0.8, -15.2, False),
                                          (16.5, 4.8, 7.0, 6.5, (2.2, 2.3), 0.5, -11.2, False), (21.0, 4.2, 19.0, 5.5, (2.1, 2.3), 0.7, -14.0, False)):
        kit.house(BK, x, w, y, rng, stilt=st, floors=fl, decay=dc, lit=(False, False), ground=g, props=False, door=False,
                  balcony=bal, light_out=lights)
    return {"front": [F], "back": [BK]}, lights


def build_far(rng):
    """远景：scene.build_alley 里那套“按屏幕像素设计”的视差卡片，加宽到够整段路滚动。
    设计像素 0–640 是起点那一屏（和开局雨巷 v4 构图一致），往右是后面露出来的部分。"""
    G = {k: [kit.Builder(k), kit.Builder(k + "_v")] for k in ("t400", "t620", "knear", "kmid", "kfar", "tower")}

    def mk(n, px_rng, w_rng, h_rng, p_rng):
        return [(rng.uniform(*px_rng), rng.uniform(*w_rng), rng.uniform(*h_rng), rng.uniform(*p_rng), rng.uniform(-0.3, 0.3)) for _ in range(n)]

    S.terrace_hill(G["knear"][0], G["knear"][1], 880,
                   [(-60, 240), (60, 228), (180, 236), (300, 224), (400, 233), (520, 222), (700, 228), (800, 220), (900, 232)], rng,
                   clusters=((330, 2, 8, 14, 1), (480, 2, 6, 12, 1), (760, 2, 6, 12, 1)), s_rng=(0.03, 0.042))
    S.terrace_hill(G["t620"][0], G["t620"][1], 620,
                   [(-60, 262), (90, 276), (250, 286), (330, 268), (420, 246), (520, 226), (700, 214), (820, 232), (930, 262), (1000, 250)], rng,
                   clusters=((450, 4, 12, 14, 1.5), (500, 7, 7, 12, 1.5), (385, 3, 5, 9, 1), (760, 4, 8, 12, 1.5)), s_rng=(0.04, 0.055))
    S.terrace_hill(G["t400"][0], G["t400"][1], 400,
                   [(-60, 214), (120, 204), (240, 218), (320, 246), (400, 278), (470, 300), (600, 304), (720, 282), (860, 256),
                    (980, 266), (1080, 294), (1180, 300)], rng,
                   clusters=((268, 6, 10, 11, 2), (322, 6, 6, 9, 1.5), (840, 5, 9, 11, 2), (120, 5, 6, 10, 1.5)), s_rng=(0.045, 0.065))
    S.karst_ridge(G["knear"][0], 1000, 216, mk(9, (0, 900), (40, 80), (6, 14), (1.6, 2.2)), rng, base_rows=8, x_px=(-60, 900))
    S.karst_ridge(G["kmid"][0], 1500, 208, mk(14, (0, 800), (12, 24), (14, 30), (2.4, 3.4)) + mk(4, (0, 800), (6, 9), (22, 34), (1.2, 1.5)),
                  rng, base_rows=14, x_px=(-60, 800))
    S.karst_ridge(G["kmid"][0], 2400, 198, mk(12, (0, 780), (10, 18), (20, 42), (2.8, 3.8)) + mk(4, (0, 780), (5, 8), (28, 48), (1.2, 1.5)),
                  rng, base_rows=12, x_px=(-60, 780))
    S.karst_ridge(G["kfar"][0], 3600, 188, mk(10, (0, 740), (8, 14), (22, 52), (3.0, 4.0)), rng, base_rows=9, x_px=(-60, 740))
    S.karst_ridge(G["kfar"][0], 5400, 180, mk(9, (0, 720), (7, 11), (20, 58), (3.2, 4.2)), rng, base_rows=6, x_px=(-60, 720))

    def sp(D, px, row):
        return ((px - 320) / 320 * 9.4 * D / CAM_DIST, D - CAM_DIST,
                CAM_Z - D * math.tan(CAM_PITCH) + (180 - row) / 180 * 5.3 * D / CAM_DIST)
    xt, yt, zb = sp(8000, 462, 218)
    _, _, ztop = sp(8000, 462, 52)
    S.needle_tower(G["tower"][0], xt, yt, zb, ztop - zb, rng)
    return G, []


def add_camera(sc, ortho, W, H, xc, shift_rows):
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 20000
    cam.location = (xc, -CAM_DIST, CAM_Z)
    cam.rotation_euler = (math.radians(90) - CAM_PITCH, 0, 0)
    if ortho:
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = W / PPM
    else:
        cam_d.lens = 36 * CAM_DIST / 18.8 * 640 / W     # 活动层始终约 34 px/m
    cam_d.shift_y = shift_rows / W                      # 正值 = 画面内容往下挪（上方多露出来）
    return cam_d


def render_groups(sc, groups, out_dir, name, W, H, xc, shift_rows, ortho_groups=()):
    objs = {}
    for g, builders in groups.items():
        objs[g] = []
        for b in builders:
            objs[g] += b.flush(MATS)
    sc.render.film_transparent = True
    only = os.environ.get("ONLY")          # 调试用：只渲染某一层
    for g in groups:
        if only and g != only:
            continue
        for gg, lst in objs.items():
            for o in lst:
                o.hide_render = gg != g
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.name.startswith("bk_"):
                o.hide_render = g != "back"
        for o in list(bpy.data.objects):
            if o.type == "CAMERA":
                bpy.data.objects.remove(o)
        add_camera(sc, g in ortho_groups, W, H, xc, shift_rows)
        out = os.path.join(out_dir, f"{name}_{g}.exr")
        S.setup_render(sc, out, W, H, int(os.environ.get("SAMPLES", "48")))
        sc.cycles.filter_width = 0.01
        bpy.ops.render.render(write_still=True)
        print("[strips]", out)


def main():
    global MATS
    mode, out_dir = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(out_dir, exist_ok=True)
    sc = S.reset()
    MATS = kit.make_materials()
    rng = random.Random(7)
    if mode == "far":
        groups, lights = build_far(rng)
        groups = {k: v for k, v in groups.items()}
    elif mode == "alley":
        groups, lights = build_alley(rng)
    elif mode == "village":
        groups, lights = village.build(rng)
    else:
        groups, lights = build_road(rng)
    skip = os.environ.get("SKIP_LIGHTS", "").split(",")   # 调试用：关掉某类灯
    for L in lights:
        pre = ""
        if (L[1][0] if L[0] == "back" else L[0]) in skip or (L[0] == "back" and "back" in skip) or (not isinstance(L[0], str) and "lamp" in skip):
            continue
        if L[0] == "back":            # 后排屋里的灯：只在渲染后排那一层时亮，别隔着（被隐藏的）墙照到街上
            pre, L = "bk_", L[1]
        if L[0] == "spill":
            S.point(pre + "spill", L[1:], 22, (1.0, 0.55, 0.22), 0.4)
        elif L[0] == "dim":           # 路灯：只在脚边留一小圈暖光
            S.point(pre + "dim", L[1:], 4.5, (1.0, 0.6, 0.3), 0.3)
        elif L[0] == "shop":          # 敞开铺面里的灯：比屋里的补光弱，别把土墙照成一片橙
            S.point(pre + "shop", L[1:], 90, (1.0, 0.66, 0.38), 0.3)
        else:
            S.point(pre + "lamp", L, 120, (1.0, 0.6, 0.3), 0.15)
    if mode != "far":
        # 天光偏冷蓝紫、灯光偏暖：灰是“有颜色的灰”，不是中性灰
        sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.225, 0.26, 0.335, 1)
        # 逆光：从画面后方右上斜着压过来的一道低天光，湿石板、瓦垄、檐口朝天的一面反光发亮（路是一条读得出来的亮带）
        w = [float(v) for v in os.environ.get("WET", "-78,-18,2.0").split(",")]
        if w[2] > 0:
            S.sun("wet", (math.radians(w[0]), 0, math.radians(w[1])), w[2], (0.80, 0.86, 1.0), angle=0.5)
    if mode == "village":
        # 村子用高一点的天光（从左前上方斜下来）：屋面和路面受光发亮，檐下和廊里落进阴影，立面才有起伏；
        # 低角度的平光会把所有面照成一个灰
        k = [float(v) for v in os.environ.get("KEY", "45,-30,1.7").split(",")]
        S.sun("key", (math.radians(k[0]), 0, math.radians(k[1])), k[2], (0.80, 0.86, 1.0), angle=0.35)
        # 再补一道从镜头这边斜进来的低角度天光：钻到檐下，把立面、铺面和村民托亮一档（规范：中景立面 V2.5–4.8）
        f = [float(v) for v in os.environ.get("FILL", "72,-35,1.4").split(",")]
        if f[2] > 0:
            S.sun("fill", (math.radians(f[0]), 0, math.radians(f[1])), f[2], (0.84, 0.88, 1.0), angle=0.5)
        sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = float(os.environ.get("AMB", "1.15"))
    else:
        S.sun("rim", (math.radians(-60), 0, math.radians(200)), 1.7, (0.75, 0.8, 0.9), angle=0.2)
    if mode == "far":
        render_groups(sc, groups, out_dir, "far", FAR_W, 360, 0.0, 0)
    else:
        s = SECTIONS[mode]
        W = int(round((s["x1"] - s["x0"]) * PPM / 2)) * 2
        H = 360 + s["pad_top"] + s["pad_bottom"]
        # 原构图的第 180 行要落在新图的 pad_top + 180 行
        shift = s["pad_top"] + 180 - H / 2
        render_groups(sc, groups, out_dir, mode, W, H, (s["x0"] + s["x1"]) / 2, shift, ortho_groups=("front", "fg", "over"))


if __name__ == "__main__":
    main()
