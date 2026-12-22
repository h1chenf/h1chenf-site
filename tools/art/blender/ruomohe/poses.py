"""《烛城》城外精英「濡墨鹤」· 招式关键姿势（12-17 Gemini 招式表：点墨 / 拖笔 / 鹤步折返 / 悬针 + 修脚失衡）

每个姿势只写几样“大关节”，其余交给解算：
  body   髋骨头落在哪 (x, z) + 髋→肩连线朝哪（torso）
  neck   颈 4 节各朝哪 + 拉长多少（颈骨可沿骨长拉长，头和喙不跟着变形）
  beak   喙（头后 → 喙尖连线）朝哪
  ankF / ankB  两只脚踝踩在哪，腿用两骨 IK 解出膝（bend 可以让膝反折，跪折、倒挂时用）
  墨丝、长绦按重力自己垂（倒挂、前倾时不会翘起来），wind 让它们往一边甩
角度一律是侧视画面上的方向：度，逆时针，0 = 朝右（鹤背后），90 = 朝上，180 = 朝左（鹤面朝的方向，主角在这边）。
坐标是米：x 以鹤静止时两脚中点为 0，z 以地面为 0。

用法：
  blender-py poses.py 输出目录/ [姿势名 ...]       # 每个姿势一张侧视透明图（PX_PER_M 像素/米，画框 VIEW）+ poses.json
  python3 pose_sheet.py 输出目录/ 姿势图.png 主角精灵目录/
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crane  # noqa: E402

PX_PER_M = 110
VIEW = (-4.8, 1.4, -0.25, 5.10)    # 画框 x0, x1, z0, z1（米）
EAVE_Z = 3.70                       # 残亭檐口在打斗平面上的高度（决斗镜头 eave_row 172.57 换算）
BEAM_Z = 4.60                       # 悬针倒挂抓的挑梁：在檐口后面，画面上被檐挡住
NECK = ("neck1", "neck2", "neck3", "neck4")
ANK_F, ANK_B = (-0.262, 0.08), (0.274, 0.08)       # 静止时两只脚踝


def ascr(dx, dz):
    """向量在画面上的角度（逆时针，0 = 朝右）。"""
    return math.degrees(math.atan2(dz, dx))


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


class Poser:
    """骨的转角都在侧视平面里（绕纵深 Y 轴）。Blender 绕 Y 正转 = 画面上顺时针，所以画面角差要取负。"""

    def __init__(self, arm):
        self.obj = arm
        self.pb = arm.pose.bones
        self.rest = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones}
        self.theta = {}
        # 腿在侧视里可以“缩短”（膝转出画面时的透视），胫、脚不跟着大腿缩
        for sfx in (".F", ".B"):
            for n in ("shin", "foot"):
                arm.data.bones[n + sfx].inherit_scale = "NONE"

    def rest_a(self, name):
        h, t = self.rest[name]
        return ascr(t.x - h.x, t.z - h.z)

    def length(self, name):
        h, t = self.rest[name]
        return (t - h).length

    def reset(self):
        self.theta = {}
        for p in self.pb:
            p.rotation_mode = "QUATERNION"
            p.rotation_quaternion = (1, 0, 0, 0)
            p.location = (0, 0, 0)
            p.scale = (1, 1, 1)

    def D(self, name):
        """这根骨在画面上比静止姿势多转了多少度（逆时针为正），含所有父骨。"""
        p = self.pb[name]
        return self.theta.get(name, 0.0) + (self.D(p.parent.name) if p.parent else 0.0)

    def rot(self, name, th):
        """相对父骨再转 th 度（画面逆时针为正）。"""
        p = self.pb[name]
        rest = p.bone.matrix_local.to_3x3()
        p.rotation_quaternion = (rest.inverted() @ Matrix.Rotation(math.radians(-th), 3, "Y") @ rest).to_quaternion()
        self.theta[name] = th

    def aim(self, name, a):
        """让骨在画面上朝 a 度。"""
        p = self.pb[name]
        self.rot(name, wrap(a - self.rest_a(name) - (self.D(p.parent.name) if p.parent else 0.0)))

    def pos(self, name, end="head"):
        bpy.context.view_layer.update()
        v = getattr(self.pb[name], end)
        return Vector((v.x, v.z))

    # ---- 大关节
    def body(self, hips, torso):
        """整只鹤绕原点转到 torso 方向，再平移到髋骨头落在 hips。"""
        h0, _ = self.rest["hips"]
        _, c0 = self.rest["chest"]
        th = wrap(torso - ascr(c0.x - h0.x, c0.z - h0.z))
        self.rot("root", th)
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        hx, hz = h0.x * c - h0.z * s, h0.x * s + h0.z * c           # 逆时针转 th
        p = self.pb["root"]
        p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector((hips[0] - hx, 0, hips[1] - hz))

    def neck(self, dirs, stretch):
        st = stretch if isinstance(stretch, (list, tuple)) else [stretch] * 4
        for i, n in enumerate(NECK):
            if dirs:
                self.aim(n, dirs[i])
            self.pb[n].scale = (1, st[i], 1)

    def beak(self, a):
        """喙线 = 头骨头 → 喙尖；头、喙 1、喙 2 是一根整体，只转头骨。"""
        h, _ = self.rest["head"]
        _, t = self.rest["beak2"]
        rest = ascr(t.x - h.x, t.z - h.z)
        self.rot("head", wrap(a - rest - self.D("neck4")))

    def leg(self, sfx, ankle, foot=0.0, bend=None):
        """两骨 IK：髋（已摆好）→ 膝 → 踝落在 ankle。bend=+1 膝在髋踝连线的顺时针一侧（和原画站姿同侧），-1 反折。
        bend 在 -1..1 之间 = 膝绕“髋—踝”轴转出画面：侧视里膝离连线的距离按 bend 缩，大腿、胫按投影变短，脚踝不动
        （动作里膝从前折换到后折就这样过去，脚不会扎进地里）。foot：脚掌比静止时多转的角度（逆时针为正）。"""
        H = self.pos("thigh" + sfx)
        L1, L2 = self.length("thigh" + sfx), self.length("shin" + sfx)
        dx, dz = ankle[0] - H.x, ankle[1] - H.y          # pos() 给的是 (x, z)
        d = min(max(math.hypot(dx, dz), abs(L1 - L2) + 1e-3), L1 + L2 - 1e-4)
        al = math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))
        b = 1.0 if bend is None else max(-1.0, min(1.0, float(bend)))
        la = math.atan2(dz, dx)
        ul = Vector((math.cos(la), math.sin(la)))
        nl = Vector((-math.sin(la), math.cos(la)))
        A = H + ul * d
        K = H + ul * (L1 * math.cos(al)) - nl * (b * L1 * math.sin(al))
        self.aim("thigh" + sfx, ascr(K.x - H.x, K.y - H.y))
        self.aim("shin" + sfx, ascr(A.x - K.x, A.y - K.y))
        if abs(b) < 0.9999:
            self.pb["thigh" + sfx].scale = (1, (K - H).length / L1, 1)
            self.pb["shin" + sfx].scale = (1, (A - K).length / L2, 1)
        self.rot("foot" + sfx, 0.0)
        self.aim("foot" + sfx, self.rest_a("foot" + sfx) + foot)

    def drips(self, wind=0.0, g=1.0):
        """每缕墨丝按重力回到静止时的朝向（静止时它们本来就是垂着的），wind 往一边甩（逆时针为正 = 甩向鹤背后）。"""
        for p in self.pb:
            if p.name.startswith("drip"):
                self.rot(p.name, wrap(-g * self.D(p.parent.name) + wind))

    def rags(self, g=0.5, wind=0.0):
        """驼肩下的长墨绦（墨笼的肋）：每一节都比上一节多垂 g（身子前倾时肋还贴着身子、越往下越垂；倒挂时给 1，全垂下来）。"""
        for chain in (("rag.B1", "rag.B2", "rag.B3"), ("rag.F1", "rag.F2")):
            for i, n in enumerate(chain):
                self.rot(n, wrap(-g * self.D(self.pb[n].parent.name) + wind * (i + 1) / len(chain)))

    def ground(self, dx=0.0, show=True):
        p = self.pb["ground"]
        p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, 0))
        p.scale = (1, 1, 1) if show else (0.001, 0.001, 0.001)

    def keypoints(self):
        r = lambda v: [round(v.x, 3), round(v.y, 3)]    # noqa: E731
        return {"tip": r(self.pos("beak2", "tail")), "beak_root": r(self.pos("beak1")), "head": r(self.pos("head")),
                "neck_base": r(self.pos("neck1")), "shoulder": r(self.pos("chest", "tail")), "hips": r(self.pos("hips")),
                "kneeF": r(self.pos("shin.F")), "ankF": r(self.pos("shin.F", "tail")), "toeF": r(self.pos("foot.F", "tail")),
                "kneeB": r(self.pos("shin.B")), "ankB": r(self.pos("shin.B", "tail")), "toeB": r(self.pos("foot.B", "tail"))}


def apply(P, spec):
    P.reset()
    P.obj.rotation_euler = (0.0, 0.0, math.radians(spec.get("yaw", 0.0)))     # 真 3D 转身（绕竖轴），回身扫腿用
    P.body(spec.get("hips", (-0.12, 1.85)), spec.get("torso", 92.97))
    for n in ("spine", "chest"):
        if n in spec:
            P.rot(n, spec[n])
    P.neck(spec.get("neck"), spec.get("stretch", 1.0))
    if "beak" in spec:
        P.beak(spec["beak"])
    fa, ba = spec.get("ankF", ANK_F), spec.get("ankB", ANK_B)
    P.leg(".F", fa, spec.get("footF", 0.0), spec.get("bendF"))
    P.leg(".B", ba, spec.get("footB", 0.0), spec.get("bendB"))
    P.rags(spec.get("rag", 0.5), spec.get("wind", 0.0) * 0.6)
    P.drips(spec.get("wind", 0.0))
    on_ground = fa[1] < 0.2 and ba[1] < 0.2
    P.ground((fa[0] + ba[0] - ANK_F[0] - ANK_B[0]) / 2, spec.get("splash", on_ground))


# ---------------------------------------------------------------- 姿势表
# hero: 主角站位（x, 动作名, 帧号[, 离地高度]）——只是给比例和读招用；fx: 拼图时画的示意（预警金芒、墨点、拖痕……）
POSES = {
    # ---- 点墨：颈缩成 Z（喙线、颈、身子三笔），喙尖一点金芒 → 水平瞬刺；被架住喙斜插进地，卡 1 秒，头落在刀的高度
    "dianmo_1": dict(title="点墨 · 起手", note="身子压低放平，头往后缩，喙、颈、身子折成一个 Z；喙尖一点金芒",
                     hips=(0.15, 0.92), torso=168, neck=[40, 40, 40, 40], stretch=2.0, beak=180, bendB=-1,
                     hero=(-3.0, "idle", 0), fx=["glint"]),
    "dianmo_2": dict(title="点墨 · 出手", note="Z 一下拉直：前脚跨步，颈拉长到 2.3 倍，喙水平刺出约 3 米",
                     hips=(-0.35, 1.42), torso=178, neck=[181, 180, 180, 180], stretch=2.3, beak=181,
                     ankF=(-0.72, 0.08), ankB=(0.55, 0.08), bendB=-1, wind=30, hero=(-3.72, "parry", 0), fx=["thrust", "parry"]),
    "dianmo_3": dict(title="点墨 · 被架卡地", note="被架开，喙顺势斜插进地，卡 1 秒；头正在刀的高度",
                     hips=(-0.40, 1.22), torso=190, neck=[192, 196, 200, 204], stretch=1.9, beak=236,
                     ankF=(-0.72, 0.08), ankB=(0.55, 0.08), bendB=-1, wind=-8, hero=(-3.05, "attack1", 2), fx=["stuck"]),

    # ---- 拖笔：喙蘸水 → 身子压低贴地滑，喙拖地留一道墨水痕（只能跳）→ 起身甩水
    "tuobi_1": dict(title="拖笔 · 蘸水", note="低头把喙尖浸进水洼",
                    hips=(-0.20, 1.50), torso=165, neck=[235, 250, 260, 265], stretch=1.6, beak=255, bendB=-1,
                    hero=(-3.4, "idle", 0), fx=["puddle"]),
    "tuobi_2": dict(title="拖笔 · 横扫", note="贴地滑过来，喙拖着地画一道墨水痕；不能架，要跳",
                    hips=(-0.45, 0.86), torso=185, neck=[225, 215, 205, 195], stretch=1.8, beak=197,
                    ankF=(-1.10, 0.08), ankB=(0.95, 0.08), bendB=-1, wind=35,
                    hero=(-3.45, "jump_top", 0, 0.95), fx=["trail"]),
    "tuobi_3": dict(title="拖笔 · 收招", note="滑停起身，扬喙甩水：破绽",
                    hips=(-1.05, 1.70), torso=108, neck=[110, 102, 96, 92], stretch=1.0, beak=160,
                    ankF=(-1.40, 0.08), ankB=(-0.80, 0.08), bendB=-1, wind=-15, hero=(-3.6, "idle", 0), fx=["flick"]),

    # ---- 鹤步折返：腿上连挨超过两刀 → 单腿连踢两下 → 倒滑拉开 → 45° 斜啄「落墨」炸一圈墨点
    # 连踢：支撑腿直立；踢的那条腿膝在前、往前斜下蹬出去（两膝分开，不能往里并成内八）
    "hebu_1": dict(title="鹤步折返 · 连踢", note="单腿站，往前连踢两下",
                   hips=(0.08, 1.80), torso=72, neck=[104, 100, 96, 92], stretch=1.0, beak=176,
                   ankF=(-1.60, 1.05), footF=-2, ankB=(0.20, 0.08),
                   hero=(-1.95, "idle", 0), fx=["kick"]),
    "hebu_2": dict(title="鹤步折返 · 倒滑", note="两脚贴地往后滑开，低头盯人",
                   hips=(0.60, 1.42), torso=115, neck=[140, 150, 162, 172], stretch=1.2, beak=196,
                   ankF=(0.30, 0.08), ankB=(0.90, 0.08), bendB=-1, wind=-25, hero=(-2.4, "idle", 0), fx=["slide_back"]),
    "hebu_3": dict(title="鹤步折返 · 落墨", note="从远处斜 45° 往下啄，喙尖落地炸一圈墨点",
                   hips=(-0.30, 1.30), torso=160, neck=[225, 225, 225, 225], stretch=2.5, beak=225,
                   ankF=(-0.60, 0.08), ankB=(0.55, 0.08), bendB=-1, wind=25, hero=(-3.6, "idle", 0), fx=["burst"]),

    # ---- 悬针（半血二阶段）：跳上残檐倒挂，身子隐进檐影只垂喙（像那根黑雨线）；檐下先落一滴墨预告落点，0.4 秒后垂直急啄，
    #      三下；第三下喙扎进石里拔不出来，倒挂着挣扎 = 大输出窗口
    # 上檐四拍（起跳最怕僵：先沉后起、头领身随、空中走弧线翻身、勾住了还要荡一下才停）
    #   蓄力：髋沉下去、两腿像鸟一样往后折（膝都朝后，不往里并），颈盘起来，喙尖先指着檐口
    #   蹬地：一下全伸直，从脚尖到喙尖一条线；脚尖最后离地，喙领头先进檐影，墨丝长绦被拽在后面
    #   翻身：空中整只鹤像一支笔转过去：头往前下栽，两腿拖在后面往上甩
    #   勾檐：脚勾住挑梁，身子惯性往前荡过头，颈和喙像鞭梢甩出去；之后收腿把身子提进檐影＝倒挂
    "xuanzhen_0": dict(title="悬针 · 站定", note="只给蓄力那一格当残影：看它沉下去多少",
                       hips=(0.35, 1.85), ankF=(0.208, 0.08), ankB=(0.744, 0.08), hero=None, fx=[], eave=True),
    "xuanzhen_1a": dict(title="悬针 · 蓄力", note="先往下沉：两腿往后折，颈盘起来，喙尖先指着檐口",
                        hips=(0.35, 1.38), torso=135, neck=[172, 125, 90, 76], stretch=1.5, beak=78,
                        ankF=(0.34, 0.08), ankB=(0.70, 0.08), bendF=-1, bendB=-1,
                        hero=(-3.0, "idle", 0), fx=["coil"], eave=True, ghost="xuanzhen_0"),
    "xuanzhen_1b": dict(title="悬针 · 蹬地", note="一下全伸直，脚尖最后离地；喙领头先进檐影，墨丝被拽在后面",
                        hips=(0.18, 1.96), torso=118, neck=[108, 100, 95, 92], stretch=1.5, beak=94,
                        ankF=(0.38, 0.15), ankB=(0.70, 0.20), footF=55, footB=48, splash=False, rag=0.9,
                        hero=(-3.0, "idle", 0), fx=["launch"], eave=True, ghost="xuanzhen_1a"),
    "xuanzhen_1c": dict(title="悬针 · 翻身", note="空中像一支笔转过去：头往前下栽，两腿拖在后面往上甩",
                        hips=(-0.25, 3.35), torso=225, neck=[240, 252, 262, 268], stretch=1.4, beak=262,
                        ankF=(0.30, 4.00), ankB=(1.01, 4.61), footF=-120, footB=-160, splash=False, rag=0.4,
                        wind=-30, hero=(-3.0, "idle", 0), fx=["flip"], eave=True, ghost="xuanzhen_1b"),
    "xuanzhen_1d": dict(title="悬针 · 勾檐", note="脚勾住挑梁，身子荡过头，颈和喙甩出去；再收腿提进檐影",
                        hips=(-0.10, 4.05), torso=205, neck=[215, 235, 255, 268], stretch=1.6, beak=275,
                        ankF=(-0.30, 4.52), ankB=(0.20, 4.40), footF=160, footB=140, splash=False, rag=1.0,
                        wind=-35, hero=(-3.0, "idle", 0), fx=["hook"], eave=True, ghost="xuanzhen_1c"),
    "xuanzhen_2": dict(title="悬针 · 倒挂", note="身子藏进檐影，只垂下颈和喙，像那根黑雨线；先滴一滴墨",
                       hips=(-0.05, 4.18), torso=180, neck=[262, 266, 270, 270], stretch=1.6, beak=270,
                       ankF=(-0.30, 4.52), ankB=(0.10, 4.52), footF=160, footB=160, splash=False, rag=1.0,
                       hero=(-3.0, "idle", 0), fx=["drop"], eave=True),
    # 急啄两腿并拢成一根针；挣扎时一腿勾梁、一腿往后下乱蹬，膝朝下——两种都不许两膝并、两脚分（倒过来的内八）
    "xuanzhen_3": dict(title="悬针 · 急啄", note="墨点落地 0.4 秒后，腿一松颈一拉，整只鹤成一根竖针扎下",
                       hips=(-0.70, 2.86), torso=270, neck=[270, 270, 270, 270], stretch=2.6, beak=270,
                       ankF=(-0.66, 4.52), ankB=(-0.56, 4.52), footF=160, footB=160, splash=False, rag=1.0,
                       hero=(-2.45, "dash", 2), fx=["strike"], eave=True),
    "xuanzhen_4": dict(title="悬针 · 卡住挣扎", note="第三下扎进石里拔不出，倒吊着挣：大输出窗口",
                       hips=(-0.45, 2.78), torso=255, neck=[250, 258, 268, 278], stretch=2.6, beak=272,
                       ankF=(-0.30, 4.52), ankB=(0.62, 3.25), footF=160, footB=60, splash=False, rag=1.0,
                       wind=12, hero=(-2.0, "attack1", 2), fx=["struggle"], eave=True),

    # ---- 修脚：腿上攒满（暗的）失衡 → 两腿像折断的伞骨一样跪折，头垂到面前 = 一次重击；血到红线时 = 斩颈处决
    "shiheng_0": dict(title="失衡 · 快满了", note="不加条：腿开始发抖，就是快满了",
                      hero=(-2.6, "idle", 0), fx=["tremble"]),
    "shiheng_1": dict(title="失衡 · 跪折", note="两腿像断伞骨折下去，头垂到面前：给一次重击",
                      hips=(0.05, 0.55), torso=150, neck=[195, 210, 225, 238], stretch=1.25, beak=214,
                      ankF=(-0.85, 0.08), ankB=(1.25, 0.08), bendB=-1,
                      hero=(-2.5, "idle", 0), fx=[]),
    "shiheng_2": dict(title="失衡 · 斩颈处决", note="血到红线时跪折＝处决：顿帧，一刀泼墨，不发彩光",
                      hips=(0.05, 0.55), torso=150, neck=[195, 210, 225, 238], stretch=1.25, beak=214,
                      ankF=(-0.85, 0.08), ankB=(1.25, 0.08), bendB=-1,
                      hero=(-2.15, "attack1", 1), fx=["execute"]),
}


def render(sc, out, names, table=None):
    POSES = table or globals()["POSES"]
    x0, x1, z0, z1 = VIEW
    w, h = x1 - x0, z1 - z0
    crane._ortho(sc, ((x0 + x1) / 2, 0, (z0 + z1) / 2), max(w, h), (round(w * PX_PER_M), round(h * PX_PER_M)))
    ob, arm, _ = crane.build(with_puddle=False)
    P = Poser(arm)
    meta = {"px_per_m": PX_PER_M, "view": VIEW, "eave_z": EAVE_Z, "beam_z": BEAM_Z, "poses": {}}
    for name in names:
        spec = POSES[name]
        apply(P, spec)
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        xs = [v.co.x for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        box = [round(min(xs), 2), round(min(zs), 2), round(max(xs), 2), round(max(zs), 2)]
        ob.evaluated_get(dg).to_mesh_clear()
        kp = P.keypoints()
        meta["poses"][name] = {k: v for k, v in spec.items()
                               if k in ("title", "note", "hero", "fx", "eave", "ghost", "mirror", "hide", "fade", "top", "pan")}
        meta["poses"][name].update(keypoints=kp, bbox=box)
        print(name, "tip", kp["tip"], "head", kp["head"], "knees", kp["kneeF"], kp["kneeB"], "bbox", box, flush=True)
        crane._render(sc, os.path.join(out, name + ".png"))
    json.dump(meta, open(os.path.join(out, "poses.json"), "w"), ensure_ascii=False, indent=1)


def main():
    """blender-py poses.py 输出目录 [--table poses2] [姿势名 ...]   --table：姿势表换成另一个模块里的 POSES（鹤舞版在 poses2.py）"""
    args = sys.argv[1:]
    POSES = globals()["POSES"]
    if "--table" in args:
        i = args.index("--table")
        POSES = __import__(args[i + 1]).POSES
        del args[i:i + 2]
    sys.argv = sys.argv[:1] + args
    out = os.path.abspath(sys.argv[1])
    names = sys.argv[2:] or list(POSES)
    os.makedirs(out, exist_ok=True)
    sc = crane._scene()
    crane._rim(sc)
    if os.path.exists(os.path.join(out, "poses.json")) and sys.argv[2:]:
        old = json.load(open(os.path.join(out, "poses.json")))["poses"]
    else:
        old = {}
    render(sc, out, names, POSES)
    if old:                       # 只重出了几个姿势：把其它姿势的记录并回去
        meta = json.load(open(os.path.join(out, "poses.json")))
        for k, v in old.items():
            meta["poses"].setdefault(k, v)
        meta["poses"] = {k: meta["poses"][k] for k in POSES if k in meta["poses"]}
        json.dump(meta, open(os.path.join(out, "poses.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
