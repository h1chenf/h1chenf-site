"""主角新招（12-21，参考《影之刃零》的标准：一招的收势就是下一招的蓄势、身法带着刀走、转身和步法本身就是动作）。
都用连续运动层（flow.py）做，先只出短片，没进游戏。

    blender-py flow_moves.py --move huifeng --out 输出目录 [--sheet --range a-b --every 2 --cols 8]

  huifeng  回风（连段派生）：断水 → 逆鳞 之后不接折竹，顺着逆鳞撩过右肩的势头整个人往右旋一圈，
           左脚拧在原地、右脚被带着绕到前面踏下去，反手横斩。
  liebei   裂碑（蓄力技）：沉下去拖刀蓄住，大步踏进去一记横斩，人被刀带着转过去。
  yishan   一闪（处决技）：压低蓄势，一步掠过去，人过了刀才到，回身收刀。

新关键姿势写在这个文件里（角度约定同 moves_blade.py：画面里的绝对角，人自己朝前）。
硬约束照旧：手腕不过额头、副手不水平不摊开、刀不竖贴身前、过冲不拖成“尾巴”。
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import flow_jjj as J                              # noqa: E402
import moves_blade as MB                          # noqa: E402
from flow import Flow, Foot, pchip                # noqa: E402
from hero_render import HeroRenderer              # noqa: E402
from moves_blade import LOW, OFF_GUARD, OFF_LOW, P     # noqa: E402
from moves_hero import READY                      # noqa: E402

SWORD_DELAY = 3.0
# 压得很低的蓄势：副手贴着肚子收住（OFF_GUARD 在上身前倾三四十度时会耷到身前，像伸手）
OFF_TUCK = dict(uarm_f=-98, farm_f=-140, uarm_f_z=-8)

# ================================================================ 回风（断水 → 逆鳞 → 旋身反手横斩）
# 旋：转到一半。人收紧、站在左腿上，右膝提着；握刀的手裹到左胸前，刀平着甩在身后（缠身）
HF_SPIN = P(spine=62, chest=54, neck=66, head=82, twist=20, hip_twist=0, support="f", lift=True,
            uarm_n=-22, uarm_n_z=-48, farm_n=10, farm_n_z=-78, sword=178, sword_z=-30,
            thigh_f=-36, shin_f=-126, thigh_n=-150, shin_n=-160, foot_n=-60,
            root=(0.0, 0.0), **OFF_GUARD)
# 斩：右脚落成弓步，握刀肩顶在最前，反手把刀从左边抽到正前方，臂和刀一条线、略往上
HF_HIT = P(spine=58, chest=50, neck=62, head=80, twist=38, hip_twist=12,
           uarm_n=-26, uarm_n_z=-26, farm_n=42, sword=12, sword_roll=-70,
           thigh_n=-20, shin_n=-98, thigh_f=-140, shin_f=-150, foot_f=-40,
           root=(0.40, 0.0), drag=30, **OFF_LOW)
# 过冲：刀顺着往右（朝镜头）甩开，胸口跟着转开；刀停在身前右侧朝外，不拖到身后
HF_OVER = P(spine=56, chest=50, neck=62, head=80, twist=-18, hip_twist=6,
            uarm_n=-50, uarm_n_z=0, farm_n=-20, farm_n_z=35, sword=-20, sword_z=64, sword_roll=-70,
            thigh_n=-18, shin_n=-99, thigh_f=-141, shin_f=-151, foot_f=-44,
            root=(0.43, 0.0), drag=-14, **OFF_LOW)
HF_REST = LOW(thigh_n=-34, shin_n=-106, thigh_f=-122, shin_f=-144, foot_f=-26, root=(0.40, 0.0), drag=4)


def build_huifeng(R):
    hits = (12, 30, 57)
    n_ticks = 100
    t_hit = hits[2] - SWORD_DELAY * 1.3

    def branch(c):
        F, M0, feet_f, feet_n, acc, root = c["F"], c["M"], c["feet_f"], c["feet_n"], c["acc"], c["root"]
        L2, R1, rn, rf = c["L2"], c["R1"], c["rn"], c["rf"]
        m = {k: F.measure(p) for k, p in (("spin", HF_SPIN), ("hit", HF_HIT), ("over", HF_OVER), ("rest", HF_REST))}
        end = float(n_ticks)
        F.n_ticks = n_ticks
        # 落点：左脚拧在 L2 不动；右脚绕到前面
        x_spin = L2 - 0.06                              # 转的时候胯压在左脚前掌上面
        x_hit = L2 - m["hit"]["toe_f"]
        R3 = x_hit + m["hit"]["toe_n"]
        x_over = x_hit + 0.03
        x_rest = R3 - m["rest"]["toe_n"]
        L3 = x_rest + m["rest"]["toe_f"]
        x_ready = R3 - rn
        F.plan = dict(R=[c["R0"], R1, R3], L=[L2, L3], root=dict(spin=x_spin, hit=x_hit, rest=x_rest))
        # 姿势
        F.key(42.0, HF_SPIN, {"*": "io", "arm": "io"})
        F.key(t_hit, HF_HIT, {"*": "in", "arm": ("in", 2.6)})
        F.key(t_hit + 9.0, HF_OVER, {"*": "io", "arm": ("out", 2.2)})
        F.key(74.0, HF_REST, "io")
        F.key(92.0, READY, "io")
        F.sword_via(c["t_nhit"] + 8.0, 42.0, (150.0, -8.0), "io")
        F.sword_via(42.0, t_hit, (24.0, -76.0), ("in", 2.6))     # 刀从身后经左侧（背离镜头）抽到正前
        F.sword_via(t_hit, t_hit + 9.0, (-4.0, 38.0), ("out", 2.2))
        F.sword_via(t_hit + 9.0, 74.0, (-40.0, 40.0), "io")
        F.scale_knots = [(0, 1.0), (40, 1.0), (47, 1.3), (62, 1.3), (76, 1.0)]
        # 双手：逆鳞砍完、人开始转的时候左手握上刀柄，一直握到收刀
        F.grip_len, F.fist, F.grip_pull = 0.12, 0.55, True
        F.grip_knots = [(0, 0.0), (33.0, 0.0), (40.0, 1.0), (68.0, 1.0), (76.0, 0.0)]
        # 旋身：逆鳞一砍中就开始往右转（右脚跟本来就提着，顺势离地），右脚落地时正好转满
        F.yaw([(0.0, 0.0), (31.0, 0.0), (35.5, -42.0), (47.0, -300.0), (51.0, -360.0), (end, -360.0)],
              about=[(0.0, "f")])
        seg = feet_n.segs.pop()                          # 逆鳞那段里右脚本来踩到 35，这里 32 就走
        feet_n.t = seg["t0"]
        feet_n.plant(32.0).step(51.0, R3, lift=0.07, dip=14.0, bias=1.5, hang=0.2)
        F.feet["n"] = feet_n.plant(end)
        F.feet["f"] = feet_f.plant(62.0).step(71.0, L3, lift=0.04, dip=14.0).plant(78.0).step(89.0, x_ready + rf, lift=0.05, dip=16.0).plant(end)
        h3 = float(hits[2])
        acc["curl"] += [(42.0, 4), (49.0, 7), (h3, 0), (61.0, -8), (68.0, 0), (76.0, 4), (86.0, 0)]
        acc["lean"] += [(37.0, 0), (43.0, 5), (50.0, 0), (h3, 0), (70.0, 5), (80.0, 0)]
        acc["nod"] += [(40.0, 0), (49.0, -4), (h3, 0), (60.5, -7), (67.0, 0)]
        acc["roll"] += [(40.0, 0), (49.0, 8), (h3, 0), (61.0, -9), (68.0, 0)]
        acc["dz"] += [(37.0, 0), (h3, 0), (60.5, -0.02), (66.0, 0)]
        acc["yaw"] = [(0, 0), (32.0, 0), (38.0, -40), (45.0, -70), (49.5, -30), (52.0, 0)]   # 头先转过去找目标
        for k, ks in acc.items():
            F.accent(k, ks)
        F.root_x = pchip(root + [(42.0, x_spin), (t_hit, x_hit), (t_hit + 9.0, x_over), (74.0, x_rest),
                                 (92.0, x_ready), (end, x_ready)])
        return F

    F = J.build(R, "n", branch=branch)
    return F, dict(n_ticks=n_ticks, hits=hits, t_rest=92, x0=-1.5, x1=4.1)


# ================================================================ 裂碑（蓄力技：沉身拖刀蓄住 → 大步踏进去横斩）
# 蓄：右脚撤到身后，重心坐在左腿上，上身压低拧开，刀拖在身后右下方
LB_PRE = P(spine=66, chest=60, neck=70, head=84, twist=-40, hip_twist=-16, support="f",
           uarm_n=-112, farm_n=-102, sword=-148, sword_z=10,
           thigh_f=-52, shin_f=-106, thigh_n=-120, shin_n=-142, foot_n=-30,
           root=(0.0, 0.0), drag=-6, **OFF_TUCK)
# 蓄满：再沉一大截、再拧一截，握刀的肘往后上方拉开，刀从拖在地上抬到右肩后面斜指身后（弓拉满）
LB_FULL = P(spine=54, chest=45, neck=60, head=80, twist=-54, hip_twist=-26, support="f",
            uarm_n=-104, farm_n=98, sword=152, sword_z=12,
            thigh_f=-24, shin_f=-114, thigh_n=-126, shin_n=-146, foot_n=-38,
            root=(-0.04, 0.0), drag=-10, **OFF_TUCK)
# 斩：右脚一大步踏成极限弓步，握刀肩顶到最前，臂和刀一条线贴着腰的高度横扫到正前
LB_HIT = P(spine=52, chest=44, neck=58, head=78, twist=36, hip_twist=20,
           uarm_n=-38, uarm_n_z=-30, farm_n=28, sword=-6, sword_roll=70,
           thigh_n=-10, shin_n=-97, thigh_f=-150, shin_f=-154, foot_f=-48,
           root=(0.6, 0.0), drag=44, **OFF_LOW)
# 过冲：刀扫过中线往左前甩透（背离镜头，看着变短），整个上身被带着卷过去
LB_OVER = P(spine=46, chest=37, neck=54, head=76, twist=50, hip_twist=28,
            uarm_n=-48, uarm_n_z=-30, farm_n=-22, farm_n_z=-86, sword=-22, sword_z=-66, sword_roll=70,
            thigh_n=-7, shin_n=-99, thigh_f=-151, shin_f=-156, foot_f=-52,
            root=(0.64, 0.0), drag=-16, **OFF_LOW)
LB_REST = LOW(spine=64, chest=58, neck=70, sword=-30, thigh_n=-30, shin_n=-106,
              thigh_f=-124, shin_f=-144, foot_f=-28, root=(0.6, 0.0), drag=6)


def build_liebei(R):
    hit = 46
    n_ticks = 92
    F = Flow(R)
    F.n_ticks = n_ticks
    end = float(n_ticks)
    m = {k: F.measure(p) for k, p in (("ready", READY), ("pre", LB_PRE), ("full", LB_FULL), ("hit", LB_HIT),
                                      ("over", LB_OVER), ("rest", LB_REST))}
    rn, rf = m["ready"]["toe_n"], m["ready"]["toe_f"]
    R0, L0 = rn, rf
    x_pre = L0 - m["pre"]["toe_f"]                       # 左脚不动，右脚撤到身后
    R1 = x_pre + m["pre"]["toe_n"]
    x_full = L0 - m["full"]["toe_f"]
    x_hit = L0 - m["hit"]["toe_f"]                       # 左脚不动，右脚从身后一大步踏到前面
    R2 = x_hit + m["hit"]["toe_n"]
    x_over = x_hit + 0.04
    x_rest = R2 - m["rest"]["toe_n"]
    L1 = x_rest + m["rest"]["toe_f"]
    x_ready = R2 - rn
    F.plan = dict(R=[R0, R1, R2], L=[L0, L1], root=dict(pre=x_pre, hit=x_hit, rest=x_rest))
    t_hit = hit - SWORD_DELAY * 1.3
    F.key(0.0, READY)
    F.key(11.0, LB_PRE, {"*": "out", "arm": "io"})
    F.key(32.0, LB_FULL, "io")                           # 蓄着的 0.35 秒：一直在往下沉、往后拧，不是停住
    F.key(t_hit, LB_HIT, {"*": "in", "arm": ("in", 2.4)})
    F.key(t_hit + 8.0, LB_OVER, {"*": "io", "arm": ("out", 2.2)})
    F.key(65.0, LB_REST, "io")
    F.key(83.0, READY, "io")
    F.sword_via(0.0, 11.0, (-100.0, 70.0), "io")                 # 刀从身前绕体侧带到身后
    F.sword_via(32.0, t_hit, (-30.0, 80.0), ("in", 2.4))         # 贴着腰的高度从身后横扫到正前
    F.scale_knots = [(0, 1.0), (30, 1.0), (36, 1.35), (52, 1.35), (66, 1.0)]
    F.grip_len, F.fist, F.grip_pull = 0.12, 0.55, True
    F.grip_knots = [(0, 0.0), (3.0, 0.0), (11.0, 1.0), (60.0, 1.0), (68.0, 0.0)]      # 双手：一沉下去左手就握上刀柄
    F.feet["n"] = Foot(R0).plant(2.0).step(10.0, R1, lift=0.04, dip=10.0).plant(33.0) \
        .step(41.5, R2, lift=0.11, dip=24.0, bias=1.12).plant(end)
    F.feet["f"] = Foot(L0).plant(52.0).step(61.0, L1, lift=0.04, dip=14.0).plant(70.0) \
        .step(81.0, x_ready + rf, lift=0.05, dip=16.0).plant(end)
    h = float(hit)
    F.accent("curl", [(0, 0), (12.0, 3), (31.0, 9), (37.0, 6), (h, 0), (50.0, -11), (57.0, 0), (62.0, 5), (74.0, 0)])
    F.accent("lean", [(0, 0), (33.0, 0), (36.5, 7), (41.0, 0), (h, 0), (56.0, 0), (63.0, 6), (74.0, 0)])
    F.accent("nod", [(0, 0), (14.0, -2), (31.0, -5), (h, 0), (49.5, -9), (56.0, 0), (63.0, 4), (74.0, 0)])
    F.accent("roll", [(0, 0), (14.0, 5), (31.0, 10), (h, 0), (50.0, -9), (58.0, 0)])
    F.accent("dz", [(0, 0), (34.0, 0), (36.5, 0.02), (41.0, 0), (h, 0), (49.5, -0.03), (56.0, 0)])
    F.root_x = pchip([(0.0, 0.0), (11.0, x_pre), (32.0, x_full), (t_hit, x_hit), (t_hit + 8.0, x_over),
                      (65.0, x_rest), (83.0, x_ready), (end, x_ready)])
    return F, dict(n_ticks=n_ticks, hits=(hit,), t_rest=83, x0=-2.0, x1=3.2)


# ================================================================ 一闪（处决技：压低蓄势 → 一步掠过去 → 残心）
# 蓄：起跑一样的低伏，右脚在前，刀拖在身后右下方贴着地
YS_PRE = P(spine=46, chest=38, neck=52, head=76, twist=-42, hip_twist=-20,
           uarm_n=-116, farm_n=-106, sword=-162, sword_z=10,
           uarm_f=-78, farm_f=-20, uarm_f_z=-10,
           thigh_n=-22, shin_n=-108, thigh_f=-120, shin_f=-152, foot_f=-44,
           root=(0.0, 0.0), drag=-10)
# 掠：人放平成一支箭贴着地过去，前膝顶着、后腿甩直；两手把刀柄收在右胯边，刀斜拖在身后（不放到腿底下）
YS_DASH = P(spine=24, chest=17, neck=36, head=68, twist=-10, hip_twist=0, lift=True,
            uarm_n=-170, farm_n=-150, sword=-166, sword_z=8, sword_roll=50,
            uarm_f=-150, farm_f=-140, uarm_f_z=-14,
            thigh_n=-18, shin_n=-112, thigh_f=-164, shin_f=-170, foot_f=-80,
            root=(0.0, 0.0), drag=50)
# 残心：刹在低弓步上（后膝几乎贴地），握刀肩在前，臂和刀一条线斜指前上方，人已经在敌人身后
YS_END = P(spine=66, chest=60, neck=70, head=84, twist=34, hip_twist=14,
           uarm_n=-14, uarm_n_z=-30, farm_n=52, sword=26, sword_roll=40,
           thigh_n=-14, shin_n=-100, thigh_f=-126, shin_f=-170, foot_f=-84,
           root=(0.0, 0.0), drag=36, **OFF_LOW)
# 残心沉住：刀慢慢落到平指，身子再坐下去一点
YS_HOLD = P(spine=68, chest=63, neck=72, head=85, twist=30, hip_twist=10,
            uarm_n=-40, uarm_n_z=-30, farm_n=26, sword=-2, sword_roll=20,
            thigh_n=-16, shin_n=-101, thigh_f=-124, shin_f=-170, foot_f=-84,
            root=(0.0, 0.0), drag=0, **OFF_LOW)
YS_REST = LOW(thigh_n=-34, shin_n=-106, thigh_f=-120, shin_f=-146, foot_f=-30, root=(0.0, 0.0), drag=4)


def build_yishan(R):
    hit = 33
    n_ticks = 112
    DASH = 3.6                                           # 掠过去多远（米）
    F = Flow(R)
    F.n_ticks = n_ticks
    end = float(n_ticks)
    m = {k: F.measure(p) for k, p in (("ready", READY), ("pre", YS_PRE), ("end", YS_END), ("hold", YS_HOLD), ("rest", YS_REST))}
    rn, rf = m["ready"]["toe_n"], m["ready"]["toe_f"]
    R0, L0 = rn, rf
    x_pre = R0 - m["pre"]["toe_n"]                       # 右脚不动，左脚往后撤开
    L1 = x_pre + m["pre"]["toe_f"]
    x_land = x_pre + DASH                                # 落地那一下胯在哪
    SLIDE = 0.42                                         # 落地以后两只脚贴着地再滑这么远
    x_end = x_land + SLIDE
    R2, L2 = x_end + m["end"]["toe_n"], x_end + m["end"]["toe_f"]
    x_rest = R2 - m["rest"]["toe_n"]
    L3 = x_rest + m["rest"]["toe_f"]
    x_ready = R2 - rn
    F.plan = dict(R=[R0, R2], L=[L0, L1, L2, L3], root=dict(pre=x_pre, land=x_land, end=x_end))
    F.key(0.0, READY)
    F.key(9.0, YS_PRE, {"*": "out", "arm": "io"})
    F.key(19.0, dict(YS_PRE, spine=43, chest=35, twist=-46), "io")
    F.key(22.5, YS_DASH, {"*": "in", "arm": "io"})
    F.key(26.0, dict(YS_DASH, twist=4), "io")
    F.key(29.5, YS_END, {"*": "out", "arm": ("in", 1.6)})
    F.key(54.0, YS_HOLD, "io")
    F.key(84.0, YS_REST, "io")
    F.key(102.0, READY, "io")
    F.sword_via(0.0, 9.0, (-100.0, 70.0), "io")
    F.sword_via(26.0, 29.5, (-30.0, 72.0), ("in", 1.6))
    F.grip_len, F.fist, F.grip_pull = 0.12, 0.55, True
    F.grip_knots = [(0, 0.0), (3.0, 0.0), (9.0, 1.0), (76.0, 1.0), (84.0, 0.0)]       # 双手：蓄势起左手就握在刀柄上
    # 脚：右脚先离地往前带、落地后贴着地滑一段刹住；左脚最后蹬，拖在后面跟过来
    F.feet["n"] = Foot(R0).plant(20.5).step(28.0, R2 - SLIDE, lift=0.06, dip=8.0, bias=0.85) \
        .step(35.0, R2, lift=0.0, dip=0.0, bias=0.6).plant(end)
    F.feet["f"] = Foot(L0).plant(2.0).step(8.5, L1, lift=0.03, dip=8.0).plant(20.8) \
        .step(29.5, L2 - SLIDE, lift=0.10, dip=20.0, bias=0.9).step(35.5, L2, lift=0.0, dip=0.0, bias=0.6) \
        .plant(72.0).step(82.0, L3, lift=0.04, dip=14.0).plant(90.0).step(100.0, x_ready + rf, lift=0.05, dip=16.0).plant(end)
    h = float(hit)
    F.accent("curl", [(0, 0), (10.0, 3), (19.0, 7), (23.0, 0), (h, 0), (37.5, -7), (46.0, 0), (60.0, 3), (80.0, 0)])
    F.accent("nod", [(0, 0), (12.0, -3), (19.0, -5), (h, 0), (37.0, -6), (44.0, 0)])
    F.accent("roll", [(0, 0), (19.0, 8), (h, 0), (37.5, -7), (46.0, 0)])
    F.accent("dz", [(0, 0), (h, 0), (37.0, -0.025), (44.0, 0)])
    F.accent("yaw", [(0, 0), (42.0, 0), (54.0, -55), (72.0, -55), (84.0, 0)])       # 残心时侧过脸往回看一眼
    F.breathe(42.0, period=70.0, chest=2.6, dz=0.008)
    F.root_x = pchip([(0.0, 0.0), (9.0, x_pre), (19.5, x_pre - 0.04), (28.5, x_land), (35.5, x_end),
                      (70.0, x_end), (84.0, x_rest), (102.0, x_ready), (end, x_ready)])
    return F, dict(n_ticks=n_ticks, hits=(hit,), t_rest=102, x0=-1.6, x1=5.6)


MOVES = {"huifeng": build_huifeng, "liebei": build_liebei, "yishan": build_yishan}


def run(args):
    os.makedirs(args.out, exist_ok=True)
    R = HeroRenderer()
    F, meta = MOVES[args.move](R)
    N = meta["n_ticks"]
    frames = F.build(N)
    rep, pr = J.check(F, frames, HITS=meta["hits"], T_REST=meta["t_rest"])
    json.dump(rep, open(os.path.join(args.out, "自检.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ser = [{k: (tuple(v) if k.startswith("_dir_") else v) for k, v in p.items()} for p in frames]
    pickle.dump(dict(frames=ser, probe=pr, plan=getattr(F, "plan", {}), hits=meta["hits"], meta=meta),
                open(os.path.join(args.out, "frames.pkl"), "wb"))
    from mathutils import Vector
    b, Pz = R.spec.bones, R.poser
    gap = {}
    for i, p in enumerate(frames):
        if F.grip(float(i)) < 0.999:
            continue
        mats = Pz.solve(p)
        sw = mats[b["sword"]]
        tgt = sw.translation - sw.to_3x3().col[1].normalized() * F.grip_len
        fb = Pz.arm.data.bones[b["farm_f"]]
        wrist = mats[fb.name] @ Vector((0.0, fb.length, 0.0))
        g = (wrist - tgt).length
        if g > 0.03:
            gap[i] = round(g * 100, 1)
    rep["左手够不着刀柄的tick_cm"] = gap
    json.dump(rep, open(os.path.join(args.out, "自检.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    brief = {k: rep[k] for k in ("脚", "够不着的帧", "总共往前_m", "完全静止的tick", "被地面顶起来的刀", "手腕高过额头的tick",
                                 "刀竖过62度的tick", "判定那一tick硬约束没过的", "左手够不着刀柄的tick_cm")}
    print(json.dumps(brief, ensure_ascii=False))
    if args.sheet:
        from PIL import Image, ImageDraw
        ppm = args.ppm
        x0, x1 = meta["x0"], meta["x1"]
        if args.xr:
            x0, x1 = (float(v) for v in args.xr.split(","))
        W, H = int((x1 - x0) * ppm), int(2.35 * ppm)
        oy = H - int(0.12 * ppm)
        idx = list(range(0, N, args.every))
        if args.range:
            a, b = (int(v) for v in args.range.split("-"))
            idx = [i for i in idx if a <= i <= b]
        cols = args.cols
        rows = (len(idx) + cols - 1) // cols
        sheet = Image.new("RGB", (W * cols, H * rows), (150, 154, 160))
        dr = ImageDraw.Draw(sheet)
        for k, i in enumerate(idx):
            rgba, ids, info = R.render(frames[i], ppm, (W, H), (int(-x0 * ppm), oy))
            im = Image.new("RGBA", (W, H), (28, 30, 34, 0)) if args.ink else Image.fromarray(rgba)
            if args.ink:
                im.putalpha(Image.fromarray(rgba[..., 3]))
            ox, oyy = (k % cols) * W, (k // cols) * H
            sheet.paste(im, (ox, oyy), im)
            dr.line([(ox, oyy + oy), (ox + W, oyy + oy)], fill=(110, 113, 120))
            dr.line([(ox, oyy), (ox, oyy + H)], fill=(132, 135, 142))
            for s, col in (("n", (200, 90, 40)), ("f", (40, 110, 200))):
                ft = F.feet[s].at(float(i))
                if ft["planted"]:
                    px = ox + int((ft["x"] - x0) * ppm)
                    dr.line([(px, oyy + oy + 2), (px, oyy + oy + 7)], fill=col, width=2)
            dr.text((ox + 4, oyy + 3), f"{i}" + ("  判定" if i in meta["hits"] else ""), fill=(20, 20, 20))
        sheet.save(os.path.join(args.out, args.sheet_name))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--move", required=True, choices=sorted(MOVES))
    ap.add_argument("--out", required=True)
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--sheet-name", default="逐tick总览.png")
    ap.add_argument("--ink", action="store_true", help="总览画成黑剪影（和游戏里一样）")
    ap.add_argument("--ppm", type=float, default=90.0)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--range", default="")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--xr", default="", help="总览每格横向画哪一段（米），例如 0.2,3.4")
    run(ap.parse_args([a for a in sys.argv[1:] if a != "--"]))
