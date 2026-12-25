"""按“力从地起”重排过的招（12-24）。现在一招：走针，放进游戏给用户试手感。

    python skills_force.py              两版各打一遍：每一下打在第几格、刀尖多快、穿帮清单
    perform("zouzhen")                  重排的这一版（acts_lib 里登记成 score:skills_force）
    perform("zouzhen_old")              12-22 那版原样，只为了在游戏里来回比

“力从地起” = 后脚蹬地、胯、胸、胳膊、刀尖一节带一节，一节比一节快，下面的先停。先后是照真人出拳量的（CMU 动捕 13_17、14_01）。
用户 12-24 定下来的三件：
  - 普通一刀，从胯开始使劲到刀尖最快占 11 格左右（真人 14 格半；这里写成 k = 1.3 的那几下）。
  - 连招里只有重的走整条链；轻的补刀靠胸带着胳膊打，不从胯起。
  - 轻的补刀就按这里的密度：20 格上下一下。
走针里哪一下算重是排的时候分的（第一下、扑出去那一下算重，第二第三下算轻），用户没单独定。
最后“横着豁开”那一下是把扎进去的刀往回带，这套先后是照往前打立的，对它不合用，照原样没动。

怎么排的见 retime.py（每一组各走各的钟）和 toes.py（脚趾）。量这些先后的检查脚本还没进仓库，
在项目文件 art-tools/motion-review_12-24/脚本/ 里（发力顺序/gate.py，说明在 走针重排/说明.md）。
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skills5                                                # noqa: E402
from body3 import X                                           # noqa: E402
from retime import S, Source, angle, plan, retime             # noqa: E402

HEEL = 36.0                                               # 站得高的那两下：后脚跟抬到多少度（真人后手拳中间值 28 度）
DEEP = 62.0                                               # 蹲得低的那两下（第一下、扑出去）：脚跟本来就提着三四十度，腿蹬直时脚掌接着立到这么多度

# ---- 走针 ----
T = (28, 47, 66, 106, 130)                                # 五下里刀尖最快排在第几格
K = (1.3, 0.8, 0.8, 1.3, 0.95)                            # 每一下的链长是 14 格的几倍（按量真人的那把尺子，1.3 这一档量出来是 11 格）
HIT = (26, 47, 66, 106, 122)                              # 出伤害的格：前四下 = 出完骨头以后量到的刀尖最快那一格；第五下 = 横着带出来、刀刚离开人的那一格。改了 T、K 要重量
#                                                           游戏里第五下的伤害晚两格，写在 124（acts_lib.py）：那时刀已经带起来了，过得了烘图时“出伤害那一刻刀在动”的检查
# 轻的补刀：胯跟着胸一起动，不抢在前头；胸到头得早（留出和打出去一样长的工夫收回来）；胳膊比胸晚三格最快（真人刺拳是三格半）
LIGHT = dict(go=(-12.0, -4.0, 3.0), turn=(-10.5, -3.0, 1.5), chest=(-10.5, -3.0, 1.25), hand=(-5.5, 1.25, 5.0), blade=(-5.5, 1.25, 5.0))


def pulse(t0, tp, t1, off=None):
    """0 → 1（t0 起、tp 最快、t1 到），off = (起, 最快, 到) 再回到 0。"""
    up = S(t0, tp, t1)
    dn = S(*off) if off else (lambda t: 0.0)
    return lambda t: up(t) * (1.0 - dn(t))


def chest_turn(src, t, lo=-0.6, hi=2.0):
    """招谱里胸是滞后的：招谱第 t 格摆好的姿势，胸要晚一格左右才真转到头。回它真转到头的那一格（胸转得最慢的那一刻）。
    胸照摆姿势的那一格排的话，打完以后它会先停、再多拧一下、再甩回来，看着是一抖。"""
    ts = np.arange(t + lo, t + hi + 1e-6, 0.05)
    return float(ts[int(np.argmin([angle(src.chest(u - 0.05), src.chest(u + 0.05)) for u in ts]))])


def rekey(s, t, **kw):
    """把招谱第 t 格那张姿势里的几项换掉。原来那一格的要先删：同一格两个点，线会断开，量出来的数全是乱的。"""
    names = {"tor": "torso"}
    for q in kw:
        if q != "hand":
            q = names.get(q, q)
            s.m.keys[q] = [e for e in s.m.keys.get(q, []) if abs(e[0] - t) > 1e-6]
    s.k(t, **kw)


def zouzhen_light(s):
    """招谱改两张姿势：第二、第三下之前收回来的时候，胯几乎不往回拧，胸只回一小半，手只收到肋边。别的照 skills5.zouzhen 原样。"""
    skills5.zouzhen(s)
    rekey(s, 13.5, yaw=0, lean=18, roll=1, tor=(3, 2, -6), hand=(0.16, -0.26, 0.34))
    rekey(s, 20.5, yaw=0, lean=12, roll=1, tor=(2, 2, -6), hand=(0.16, -0.26, 0.46))


def zouzhen(name="zouzhen", toes=True):
    """「走针」重排：第一下和扑出去那一下走整条链，第二、第三下是轻的补刀。姿势走的路照招谱，脚是重新排的。"""
    src = Source(zouzhen_light, 88)
    T1, T2, T3, T4, T5 = T
    k1, k2, k3, k4, k5 = K
    n = T5 + 41
    strikes = [dict(w=6.5, x=10.0, T=T1, k=k1, kind="扎", go=(-14.0, -5.0, 5.0), turn=(-14.0, -7.5, 1.5), hand=(-4.0, -0.5, 4.0), blade=(-4.0, -0.5, 4.0)),   # 这一下蹲得最低、步子最大：胯早一点转完；胳膊的时刻是手写的（自动挑的收得太急）
               dict(w=13.5, x=17.0, T=T2, k=k2, kind="扎", **LIGHT), dict(w=20.5, x=24.0, T=T3, k=k3, kind="扎", **LIGHT),
               dict(w=35.0, x=43.5, T=T4, k=k4, kind="扎", go=(-14.0, -4.0, 6.5)),      # 扑出去：人是飞着扎到的，胯往前走得晚、停得也晚；胳膊的时刻由 retime.fit_hand 照真人拳头的快慢挑
               dict(w=46.5, x=55.0, T=T5, k=k5, kind="砍")]
    for q in strikes[:3]:                                     # 前三下的胸按它真转到头的那一格排
        q["wx"] = dict(chest=(chest_turn(src, q["w"]), chest_turn(src, q["x"])))
    shared = [(0.0, 0.0), (62.0, T5 + 14.0), (74.0, T5 + 27.0), (86.0, n - 1.0)]
    early = [(3.0, 4.6)]                                      # 从站着到蓄势的前半截全身一起走，不然刀会从身子里穿过去
    # ease：前三下每一下打完到下一下之间，收回来也排成两头慢、中间快。不排的话往回拧会比打出去还猛（真人往回收只有打出去的五到八成）
    ck = plan(src, n, strikes, shared, extra=dict(chest=early, hand=early, blade=early), ease=(0, 1, 2))
    s = retime(src, name, n, ck, toes=toes)
    rec = lambda tau: ck.when("go", tau)

    # ---- 脚：每一下都是前脚先落地踩实，后脚蹬（脚跟抬、在脚掌上拧），胯才转得过去 ----
    R, L = s.foot("R"), s.foot("L")
    R.plant(1).step(8.5, -0.34, -0.15, -44, lift=0.05)                                   # 右脚往后撤一步，坐下去
    R.plant(T1 - 12 * k1).plant(T1 - 5 * k1, yaw=-24).plant(T2 - 7.5 * k2 - 10)          # 一：右脚在后面蹬
    R.step(T2 - 7.5 * k2, 0.98, -0.12, -6, lift=0.09, land=12.0)                         # 二：右脚上步，落地当前脚
    R.plant(T3 - 12 * k3).plant(T3 - 5 * k3, yaw=4).plant(T3 + 5)                        # 三：右脚又成了后脚，蹬
    R.slide(T3 + 13, 0.74, -0.14, -40).plant(T4 - 5)                                     # 抽回来，坐到右腿上
    R.slide(T4 + 11, 1.12, -0.16, -44, heel=34).plant(rec(64)).step(rec(80), 2.434, -0.108, 0, lift=0.05)   # 四：蹬完拖在后面
    L.plant(T1 - 14.5 * k1).step(T1 - 7.5 * k1, 0.70, 0.10, 0, lift=0.07, land=12.0)     # 一：左脚踏上去
    L.plant(T3 - 7.5 * k3 - 8).step(T3 - 7.5 * k3, 1.42, 0.10, 0, lift=0.09, land=12.0)  # 二：左脚在后面蹬；三：左脚再上
    L.plant(T3 + 5).air(T4 + 3.5, 2.16, 0.08, -4).slide(T4 + 11, 2.26, 0.08, -4)         # 提膝憋住；四：扑出去，手先到、脚后落
    L.plant(rec(74)).slide(rec(86), 2.24, 0.097, 0)
    for t, v in ((T3 + 14, (58, 8, 84, 10)), (T4 - 18, (82, 8, 104, 0)), (T4 - 8, (66, 4, 46, -20)), (T4 - 2, (60, 4, 10, -26))):
        s.m.key(t, legL=v)
    d = s.force
    hR = [(DEEP, pulse(T1 - 12.5 * k1, T1 - 9 * k1, T1 - 3 * k1, (T2 - 7.5 * k2 - 8, T2 - 7.5 * k2 - 5, T2 - 7.5 * k2 - 2))),
          (HEEL, pulse(T3 - 12.5 * k3, T3 - 10 * k3, T3 - 6 * k3, (T3 + 3, T3 + 6, T3 + 10))),
          (DEEP, pulse(T4 - 12.5 * k4, T4 - 9 * k4, T4 - 3 * k4, (T5 - 22, T5 - 19, T5 - 15)))]     # 五是往回豁，后脚拖在后面使不上劲，不加
    hL = [(HEEL, pulse(T2 - 12.5 * k2, T2 - 10 * k2, T2 - 6 * k2, (T3 - 7.5 * k3 - 6, T3 - 7.5 * k3 - 3, T3 - 7.5 * k3)))]
    d.h["R"] = lambda t: max(a * f(t) for a, f in hR)
    d.h["L"] = lambda t: max(a * f(t) for a, f in hL)
    pro = [pulse(q["T"] - 8 * q["k"], q["T"] - 2.5 * q["k"], q["T"] + q["k"], (q["T"] + 2 * q["k"] + 1, q["T"] + 2 * q["k"] + 5, q["T"] + 2 * q["k"] + 9)) for q in strikes[:4]]
    ret = [pulse(q["T"] - 14 * q["k"] - 5, q["T"] - 14 * q["k"] - 1, q["T"] - 10 * q["k"], (q["T"] - 9 * q["k"], q["T"] - 6 * q["k"], q["T"] - 3 * q["k"])) for q in strikes[:4]]
    d.sh["R"] = lambda t: X * (0.045 * max(f(t) for f in pro) - 0.030 * max(f(t) for f in ret))
    d.sh["L"] = lambda t: X * (-0.015 * max(f(t) for f in pro) + 0.010 * max(f(t) for f in ret))
    for t0, t1, *rest in src.m.br:
        s.m.breath(rec(t0), rec(t1), *rest)

    # 第一下扎到半路，小臂正好和刀身并成一条线，引擎摆手的算法在这儿没着落，手腕会绕着刀柄一格翻一百多度。
    # 把右肘往外拧 25 度，小臂就从旁边过去（一格最多转 20 度）。要趁蓄势时慢慢拧上、打完慢慢松：贴着出手那几格拧，上臂自己转得快，等于胳膊抢在胸前头。
    base, f = s.m.c["elbR"], pulse(T1 - 22.0, T1 - 15.0, T1 - 8.0, (T1 + 4.0, T1 + 10.0, T1 + 16.0))
    s.m.c["elbR"] = lambda t: base(t) + 25.0 * f(float(t))
    s.strikes = strikes
    s.build()
    for q, t in zip(sorted(src.s.hits, key=lambda q: q["t"]), HIT):
        s.hit(t, q["part"], group=q["group"], **{a: b for a, b in q.items() if a not in ("t", "group", "part")})
    s.T, s.tiers = list(HIT), ["重", "轻", "轻", "重", "重"]
    return s


def zouzhen_old(name="zouzhen_old"):
    """12-22 那版走针原样：招谱 + 主角的快慢表 + force.py 那层发力，全身同一格到位。不写顿帧（游戏在真砍到时自己顿）。"""
    f, n, _ = skills5.MOVES["zouzhen"]
    s = skills5.stage("hero", name, n, skills5.TIMING[("zouzhen", "hero")])
    s.power, s.quiet = 1.0, True
    f(s)
    s.build()
    return s


MOVES = dict(zouzhen=zouzhen, zouzhen_old=zouzhen_old)


def perform(move, **k):
    return MOVES[move](move, **k)


def look(s):
    m = s.m
    c = m.check()
    tip = np.array([st["G"] + st["d"] * s.r.blade_tip for st in m.frames])
    v = np.concatenate([[0.0], np.linalg.norm(np.diff(tip, axis=0), axis=1) * 60])
    hits = [int(round(m.real(q["t"]))) for q in sorted(s.hits, key=lambda q: q["t"])]
    print("%s：共 %d 格；出伤害在第 %s 格，那一格刀尖 %s 米每秒" % (m.name, len(m.frames), "、".join(map(str, hits)), "、".join("%.1f" % v[t] for t in hits)))
    print("    踩住的脚一格最多挪 %s 厘米；腿够不着 %s；刀尖入地 %s；刀穿身子 %s；关节一跳 %s" % (
        c["踩住的脚一tick最多挪_cm"], c["腿够不着的tick_cm"], c["刀尖入地的tick_cm"], c["刀穿过身子的tick_cm"], c["关节一跳的tick_cm"]))


if __name__ == "__main__":
    for k in sys.argv[1:] or MOVES:
        look(perform(k))
