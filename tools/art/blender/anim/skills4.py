"""第二批技能（12-22）：飞梭 / 剪烛 / 回针。引擎在 body3.py，写法同 skills3.py。

补的是现在没有的用处：飞梭 = 远程（刀拴着引线甩出去），剪烛 = 大招（一串快斩），回针 = 反击（卸开贴进去）。
"""
from __future__ import annotations

from body3 import *
from skills3 import HANG_L, ready


def ring_path(cx, cy, keys, step=1.5):
    """刀绕着 (cx, cy) 走：keys = [(tick, 方位角, 半径, 高)]（方位角 0 = 正前，90 = 背离镜头那边），采成一串路点给 throw 用。"""
    c = Curve([(k[0], tuple(k[1:])) for k in keys])
    out = []
    for t in np.arange(keys[0][0], keys[-1][0] + 1e-6, step):
        a, r, z = c(t)
        out.append((float(t), (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), z)))
    return out


def feisuo(b):
    """「飞梭」：织布的梭子，拖着线穿过去、绕一圈、再拽回来。刀甩出去钉穿，人坐住抡一圈，猛一收接回手里。"""
    m = Move(b, "feisuo", 130, hits=(20, 55, 64))
    ready(m, 0)
    m.hand_free("L", [(0, *HANG_L)])
    # 沉身后拉，刀拖到右后
    m.key(2, grip=(0.11, -0.23, -0.37))
    m.key(5, yaw=-18, lean=10, pel=(-0.03, 0, 0.78), torso=(14, 2, -14), grip=(0.12, -0.26, -0.36), th=-104, n=plane(16, 30), lw=0.7)
    m.key(10, yaw=-46, lean=24, roll=4, pel=(-0.06, 0, 0.62), torso=(26, 6, -36), grip=(-0.02, -0.29, -0.30), th=-164, n=plane(18, 38), lw=1)
    # 左脚踏出去，贴着地抡上来，刀尖指正前那一刻松手
    m.key(16, yaw=26, lean=30, roll=-4, pel=(0.56, -0.02, 0.66), torso=(10, -4, 26), th=0, n=plane(12, 40)).hands_at(16, 0.56, -0.02, 0.30)
    m.key(19.5, yaw=40, lean=42, roll=-4, pel=(0.80, 0, 0.60), torso=(4, -4, 30), th=4, n=plane(4, 20)).hands_at(19.5, 0.86, 0.02, 0.38)
    # 线到头一绷，把人往前带一下，再往后坐住
    m.key(25, yaw=34, lean=40, pel=(0.90, 0, 0.58), torso=(4, 0, 26)).hands_at(25, 0.86, 0.02, 0.38)
    m.key(31, yaw=16, lean=-24, pel=(0.42, -0.06, 0.62), torso=(8, 0, 0), th=0, n=plane()).hands_at(31, 0.44, 0.0, 0.48)
    # 两手拽着线往左抡一整圈：左脚当轴，腿绷着、人往刀的反方向仰，和刀对着拉（不坐，拔河那样）
    m.key(37, yaw=86, lean=-32, roll=-10, pel=(0.92, -0.42, 0.66), torso=(6, 0, 0)).hands_at(37, 0.04, 0.40, 0.50)
    m.key(43, yaw=168, lean=-34, roll=-8, pel=(1.52, -0.10, 0.66), torso=(6, 0, 0)).hands_at(43, -0.42, 0.10, 0.50)
    m.key(48.5, yaw=246, lean=-22, roll=-14, pel=(1.28, 0.42, 0.62), torso=(10, 0, -10)).hands_at(48.5, -0.20, -0.36, 0.46)
    # 抡到前面这一下整个人跟着扑出去
    m.key(55, yaw=372, lean=24, roll=-4, pel=(0.80, 0.08, 0.60), torso=(6, 0, 22)).hands_at(55, 0.70, -0.06, 0.40)
    m.key(60, yaw=402, lean=40, roll=0, pel=(0.96, 0, 0.58), torso=(2, 0, 26)).hands_at(60, 0.88, 0.06, 0.42)
    # 猛一收：前腿蹬直、人往后仰着拔，手从身前拽到右胯后
    m.key(65, yaw=342, lean=-14, roll=4, pel=(0.50, 0, 0.60), torso=(14, 4, -28), grip=(0.10, -0.30, -0.24))
    m.key(68, yaw=326, lean=-10, roll=5, pel=(0.30, 0, 0.58))
    m.key(72, yaw=312, lean=14, roll=6, pel=(0.10, 0, 0.55), torso=(24, 6, -36), grip=(0.02, -0.33, -0.22), th=-24, n=plane(10, 44), lw=0.4)
    # 接住，刀顺着劲从身侧荡到身后，人滑着坐稳
    m.key(80, yaw=304, lean=24, roll=6, pel=(-0.10, 0, 0.53), torso=(26, 6, -38), grip=(-0.04, -0.30, -0.22), th=-152, n=plane(16, 44), lw=0.6)
    m.key(100, yaw=306, lean=23, roll=6, pel=(-0.12, 0, 0.55), torso=(25, 6, -37), grip=(-0.03, -0.30, -0.23), th=-155, n=plane(16, 44), lw=1)
    m.key(114, yaw=342, lean=9, roll=2, pel=(-0.10, 0, 0.78), torso=(12, 2, -14), grip=(0.10, -0.27, -0.24), th=-104, n=plane(16, 36), lw=0.5)
    m.key(121, grip=(0.11, -0.23, -0.34), lw=0)
    ready(m, 128, -0.10, 360, -46, wheel())
    y = m.yawf
    m.peel = True
    m.feet["R"] = (Feet(0.164, -0.108).step(8, -0.40, -0.16, -34, lift=0.04).plant(14).slide(23, 0.12, -0.20, -14, heel=36).plant(30)
                   .orbit(43, 1.62, -0.42, (1.04, 0.08), 200, None, 170, lift=0.05, r_mid=0.62, ease=0.7).plant(45.5).step(56, 0.24, -0.16, 352, lift=0.06, via=(1.00, 0.62))
                   .plant(61).step(68, -0.36, -0.20, 326, lift=0.05).slide(82, -0.56, -0.20).plant(104).step(122, 0.057, -0.108, 360, lift=0.05))
    m.feet["L"] = (Feet(-0.03, 0.097).plant(9).step(15.5, 1.04, 0.08, 4, lift=0.10).plant(29).pivot(57, 6, y).plant(65).slide(80, 0.42, 0.14, 350).plant(100)
                   .step(116, -0.137, 0.097, 360, lift=0.04))
    turn = ring_path(1.04, 0.08, [(31, 5, 3.55, 1.08), (37, 78, 3.30, 1.16), (43, 164, 3.10, 0.94), (49, 250, 2.80, 0.90), (55, 352, 2.62, 1.02), (60, 380, 3.95, 1.10)])
    m.throw(16.5, 72, [(20, (3.45, 0.02, 1.06)), (24, (4.72, 0.06, 1.12)), (27, (4.90, 0.12, 1.10))] + turn + [(62.5, (4.85, 1.0, 1.10)), (66, (3.2, 0.45, 1.05))],
            slack=[(16, 1.02), (20, 1.05), (24, 1.01), (26, 1.0), (60, 1.0), (64, 1.0), (72, 1.1)])
    m.stop(20, 2).stop(55, 3).stop(64, 5)
    m.breath(82, 104)
    return m


def jianzhu(b):
    """「剪烛」：剪掉一截烛芯。六下快斩两下一顿，一步刺进去；抽刀抡圆了劈到底，刀不收，翻过刃贴着地撩穿。
    一刃下、一刃上，在敌人身上合拢，像剪子。每一下都是刀碰到身上那一刻出伤害，中间没有停住的格子。"""
    m = Move(b, "jianzhu", 152, hits=(12, 19, 30, 37, 51, 58, 69, 88, 100))
    ready(m, 0)
    m.hand_free("L", [(0, *HANG_L)])
    # 提刀绕到左肩上，拧腰沉住
    m.key(2, grip=(0.14, -0.20, -0.34))
    m.key(5, yaw=14, lean=12, pel=(0.0, 0, 0.78), torso=(12, 0, 16), grip=(0.30, -0.02, -0.12), th=44, n=wheel(-10), lw=0.6)
    m.key(9.5, yaw=32, lean=24, roll=-4, pel=(-0.04, 0, 0.62), torso=(20, -4, 36), grip=(0.14, 0.13, 0.08), th=132, n=plane(-26, 48), lw=1)
    # 一：右脚踏进去，左肩上反手劈到右下（顿住的那一格刀斜着往下）
    m.key(13, yaw=-6, lean=34, roll=2, pel=(0.44, 0, 0.56), torso=(16, 2, -12), grip=(0.49, 0.0, -0.02), th=-28, n=plane(-8, 46))
    m.key(16.5, yaw=-26, lean=34, roll=6, pel=(0.52, 0, 0.56), torso=(18, 6, -30), grip=(0.30, -0.24, -0.13), th=-104, n=plane(8, 20))
    m.key(14.4, n=plane(4, 26))
    # 二：同一条路撩回去，人跟着拔起来、胸打开（刀斜着往上）
    m.key(20, yaw=16, lean=8, roll=-4, pel=(0.56, 0, 0.78), torso=(0, -4, 20), grip=(0.48, 0.0, 0.02), th=26, n=plane(24, 40))
    m.key(23.5, yaw=36, lean=-4, roll=-4, pel=(0.58, 0, 0.85), torso=(-12, -6, 28), grip=(0.31, 0.13, 0.12), th=106, n=plane(0, 14))
    # 裹脑：刀从背后绕到右肩上，提膝
    m.key(25.5, yaw=20, lean=6, pel=(0.60, 0, 0.82), torso=(0, 0, 2), grip=(0.27, 0.15, 0.15), th=176, n=plane(-46, -10))
    m.key(28, yaw=-20, lean=18, roll=4, pel=(0.66, 0, 0.74), torso=(12, 8, -34), grip=(0.09, -0.21, 0.13), th=236, n=plane(-34, -42))
    # 三：右脚跺进去，右肩劈到左下
    m.key(31, yaw=20, lean=36, roll=-4, pel=(0.94, 0, 0.52), torso=(18, -4, 20), grip=(0.49, 0.05, -0.04), th=386, n=plane(-10, -44))
    m.key(34.5, yaw=34, lean=34, roll=-6, pel=(1.00, 0, 0.53), torso=(20, -6, 30), grip=(0.30, 0.20, -0.12), th=460, n=plane(8, -22))
    m.key(32.4, n=plane(4, -26))
    # 四：反手撩起来，人跟着离地
    m.key(38, yaw=-4, lean=6, roll=2, pel=(1.00, 0, 0.80), torso=(-2, 2, -14), grip=(0.48, -0.02, 0.03), th=334, n=plane(24, -42))
    m.key(41.5, yaw=-50, lean=-4, roll=4, pel=(1.00, 0, 0.94), torso=(-12, 4, -24), grip=(0.28, -0.18, 0.12), th=250, n=plane(10, -34))
    # 五：空中往右拧一圈，落到底，贴着膝盖扫一刀
    m.key(45, yaw=-190, lean=16, pel=(1.06, 0, 0.96), torso=(12, 0, -10), grip=(0.27, 0.10, 0.02), th=206, n=plane(-4, -12))
    m.key(48, yaw=-292, lean=26, pel=(1.10, 0, 0.62), torso=(20, 0, 10), grip=(0.30, 0.15, -0.14), th=112, n=plane(-8, 6))
    m.key(51, yaw=-362, lean=32, pel=(1.14, 0, 0.44), torso=(22, 0, -8), grip=(0.50, 0.02, -0.18), th=0, n=plane(-8, 6))
    m.key(54.5, yaw=-398, lean=32, roll=6, pel=(1.18, 0, 0.46), torso=(24, 6, -30), grip=(0.28, -0.26, -0.20), th=-98, n=plane(4, 6))
    # 六：起身拦腰平抹
    m.key(58, yaw=-350, lean=18, roll=-2, pel=(1.22, 0, 0.68), torso=(8, -2, 16), grip=(0.50, -0.02, -0.04), th=6, n=plane(8, -6))
    m.key(61, yaw=-330, lean=8, pel=(1.20, 0, 0.74), torso=(2, 0, 22), grip=(0.36, 0.10, -0.06), th=58, n=plane(4, -4))
    # 七：刀尖不离敌人，抽回右胯外侧，一步刺进去
    m.key(65, yaw=-398, lean=24, roll=4, pel=(1.04, 0, 0.58), torso=(18, 6, -26), grip=(0.14, -0.33, -0.12), th=2, n=plane(0, 0))
    m.key(69, yaw=-350, lean=38, pel=(1.64, 0, 0.56), torso=(4, 0, 18), th=3, n=wheel()).hands_at(69, 0.84, 0.0, 0.40)
    m.key(72, yaw=-350, lean=36, pel=(1.70, 0, 0.56), torso=(6, 0, 16), th=-4, n=wheel()).hands_at(72, 0.80, -0.02, 0.38)
    # 往后坐着把刀拔出来，刀顺势从身侧往后抡、绕到右肩后面
    m.key(77, yaw=-392, lean=18, roll=4, pel=(1.46, 0, 0.68), torso=(18, 4, -26), th=-96, n=wheel(-34)).hands_at(77, 0.20, -0.34, 0.24)
    m.key(80, yaw=-408, lean=18, roll=4, pel=(1.40, 0, 0.70), torso=(20, 6, -36), grip=(0.08, -0.32, -0.04), th=-166, n=wheel(0))
    m.key(83, yaw=-404, lean=20, roll=4, pel=(1.48, 0, 0.76), torso=(16, 8, -36), grip=(0.10, -0.22, 0.11), th=-236, n=wheel(32))
    # 八：右脚跺下去，抡圆了劈到底
    m.key(88, yaw=-360, lean=32, roll=0, pel=(1.80, 0, 0.60), torso=(16, 0, 6), th=("v", -354, -27.0), n=wheel(8)).hands_at(88, 0.70, -0.02, 0.42)
    # 刀不收：人接着往下压、往右拧，刀贴着地翻刃
    m.key(91.5, yaw=-366, lean=43, roll=2, pel=(1.88, 0, 0.46), torso=(28, 2, -4), th=-396, n=wheel(-2)).hands_at(91.5, 0.58, -0.08, 0.21)
    m.key(95.5, yaw=-386, lean=44, roll=3, pel=(1.86, 0, 0.42), torso=(30, 3, -26), th=-400, n=wheel(-8)).hands_at(95.5, 0.44, -0.18, 0.26)
    m.key(97, pel=(1.89, 0, 0.43), lean=44, th=-398)
    # 九：后腿一蹬，从地上撩穿，人跟着整个拔起来、往前带出去一大步
    m.key(100, yaw=-352, lean=28, roll=-2, pel=(2.06, 0, 0.64), torso=(8, -2, 14), th=("v", -358, 25.0), n=wheel(-14)).hands_at(100, 0.74, 0.0, 0.36)
    m.key(103.5, yaw=-332, lean=26, roll=-4, pel=(2.28, 0, 0.80), torso=(-6, -6, 26), th=-288, n=wheel(-22)).hands_at(103.5, 0.56, 0.08, 0.58)
    m.key(107, yaw=-322, lean=30, roll=-5, pel=(2.52, 0, 0.82), torso=(-8, -8, 28), grip=(0.27, 0.13, 0.17), th=-240, n=wheel(-32))
    # 前脚落地一沉，刀跟着坠下来
    m.key(112, yaw=-326, lean=32, roll=-3, pel=(2.84, 0, 0.66), torso=(6, -4, 22), grip=(0.28, 0.12, 0.12), th=-240, n=wheel(-28))
    m.key(119, yaw=-352, lean=30, roll=1, pel=(2.96, 0, 0.60), torso=(16, 0, 0), grip=(0.40, -0.04, -0.08), th=-350, n=wheel(-8))
    m.key(125, yaw=-370, lean=22, roll=2, pel=(2.98, 0, 0.66), torso=(16, 1, -10), grip=(0.25, -0.18, -0.22), th=-396, n=wheel(-6), lw=1)
    m.key(135, lw=0.2)
    ready(m, 146, 3.00, -360, -406)
    y = m.yawf
    m.peel = True
    m.feet["R"] = (Feet(0.164, -0.108).plant(8).step(12.5, 0.86, -0.10, 6, lift=0.08).plant(24.5).step(30.5, 1.36, -0.12, 8, lift=0.20, toe=8, bias=1.4).plant(39.5)
                   .air(50, 1.52, -0.12, -356).pivot(56, 4, y).plant(65).step(68.8, 2.18, -0.10, -356, lift=0.12, toe=8).plant(74)
                   .step(80, 1.78, -0.14, -376, lift=0.04).plant(82).step(87.5, 2.40, -0.10, -358, lift=0.24, toe=8, bias=1.5).plant(119).step(138, 3.164, -0.108, -360, lift=0.06))
    m.feet["L"] = (Feet(-0.03, 0.097).plant(14.5).step(19.5, 0.26, 0.14, 24, lift=0.05).plant(27).slide(34, 0.50, 0.15, 24).plant(38.5)
                   .air(47.5, 0.76, 0.14, -310).pivot(56, 10, y).step(61, 0.80, 0.15, -330, lift=0.04).plant(66.5).slide(73, 1.00, 0.14, -332)
                   .step(79, 1.12, 0.14, -330, lift=0.04).plant(83.5).slide(91, 1.38, 0.14, -332, p=1.6).plant(100.5).step(111, 3.28, 0.13, -346, lift=0.24, toe=16).plant(126).slide(143, 2.97, 0.097, -360))
    m.key(43, legR=(20, 8, 60, 30), legL=(6, 10, 50, 45))
    m.fly(39.5, 47.5, 0.18)
    m.stop(12, 2).stop(19, 2).stop(30, 2).stop(37, 2).stop(51, 2).stop(58, 2).stop(69, 3).stop(88, 4).stop(100, 7, 0.22)
    m.breath(122, 150)
    return m


def yishan(b):
    """「一闪」（12-22 重编）：压低，一步掠过去。刀从身后抡到前面，尖先碰上，人贴着它过、刀压着它拖过去，它当场就断；
    刀的劲把人带得转回来，落地已经脸朝着它，能接着打。没有背着身摆姿势那一段。"""
    m = Move(b, "yishan", 72, hits=(16,))
    ready(m, 0)
    m.hand_free("L", [(0, *HANG_L)])
    # 沉身后拉，刀拖到右后，越压越低
    m.key(2, grip=(0.11, -0.23, -0.34))
    m.key(5, yaw=-20, lean=16, pel=(-0.02, 0, 0.74), torso=(16, 2, -18), grip=(0.12, -0.27, -0.33), th=-108, n=plane(14, 28), lw=0.7)
    m.key(11.5, yaw=-50, lean=36, roll=4, pel=(-0.12, 0, 0.48), torso=(26, 6, -38), grip=(-0.02, -0.30, -0.24), th=-168, n=plane(8, 26), lw=1)
    # 右脚蹬出去，人放平，刀平着抡到正前：尖先到
    m.key(16, yaw=0, lean=56, roll=-4, pel=(0.86, 0, 0.62), torso=(6, -4, 10), th=("v", 12, 24.0), n=plane(2, 4)).hands_at(16, 0.72, 0.0, 0.20)
    # 人从它身边过去，刀压在它身上往后拖
    m.key(20, yaw=34, lean=62, roll=-6, pel=(2.10, -0.06, 0.62), torso=(4, -6, 26), grip=(0.38, 0.18, 0.0), th=92, n=plane(2, 4))
    m.key(24, yaw=70, lean=52, roll=-4, pel=(3.06, -0.06, 0.55), torso=(8, -6, 34), grip=(0.24, 0.24, -0.04), th=150, n=plane(0, 4))
    # 落地滑着刹住，刀的劲把人带得转过来
    m.key(29, yaw=136, lean=36, roll=0, pel=(3.62, 0, 0.47), torso=(18, 0, 22), grip=(0.36, 0.12, -0.10), th=178, n=plane(-2, 0))
    m.key(35, yaw=180, lean=30, roll=2, pel=(3.78, 0, 0.49), torso=(18, 0, 4), grip=(0.42, -0.02, -0.14), th=186, n=wheel(4))
    m.key(44, yaw=184, lean=18, roll=1, pel=(3.70, 0, 0.72), torso=(12, 0, -4), grip=(0.28, -0.12, -0.26), th=204, n=wheel(), lw=1)
    m.key(52, lw=0.3)
    ready(m, 62, 3.52, 180, 226)
    m.peel = True
    m.feet["R"] = (Feet(0.164, -0.108).plant(12).air(23, 3.26, -0.06, 60).slide(35, 4.22, 0.08, 176, p=2.0).plant(41).step(57, 3.356, 0.108, 180, lift=0.06))
    m.feet["L"] = (Feet(-0.03, 0.097).step(8.5, -0.56, 0.12, 6, lift=0.04).plant(13.4).air(26.5, 3.08, 0.16, 130).slide(36, 3.40, -0.03, 182, p=2.0).plant(46).slide(60, 3.55, -0.097, 180))
    m.key(15.5, legR=(82, 6, 100, 20))
    m.key(19, legR=(70, 6, 58, 0), legL=(-26, 6, 10, 45))
    m.key(23, legL=(-10, 12, 44, 40))
    m.stop(16, 5, 0.22)
    m.breath(40, 70)
    return m


# 架刀：刀柄在右胯前，左掌托着刀背，刀从身前斜着往前上指（离身子一拳，挡在脸前面）
GUARD = dict(yaw=-40, lean=22, roll=0, torso=(14, 0, -12), grip=(0.27, -0.27, -0.24), th=50, n=wheel(4), lw=0)


def huizhen_a(b):
    """「回针」前半：架刀等着。没人打就自己收。"""
    m = Move(b, "huizhen_a", 52, hits=())
    ready(m, 0)
    m.hand_free("L", [(0, *HANG_L)])
    m.hand_blade("L", [(0, 0.0), (4.5, 1.0), (33, 1.0), (41, 0.0)])
    m.key(2.5, grip=(0.18, -0.23, -0.32), th=-4)
    m.key(6, pel=(-0.10, 0, 0.66), **GUARD)
    m.key(31, **dict(GUARD, pel=(-0.12, 0, 0.645), th=53, lean=23))
    m.key(40, yaw=-14, lean=8, pel=(-0.05, 0, 0.82), torso=(5, 1, -5), grip=(0.16, -0.22, -0.34), th=2)
    ready(m, 49)
    m.peel = True
    m.feet["R"] = Feet(0.164, -0.108).step(5.5, -0.46, -0.15, -38, lift=0.04).plant(33).step(46, 0.164, -0.108, 0, lift=0.04)
    m.feet["L"] = Feet(-0.03, 0.097).slide(6, 0.20, 0.10, 0).plant(36).slide(47, -0.03, 0.097, 0)
    m.breath(8, 32, bend=1.2, period=30.0)
    return m


def huizhen_b(b):
    """「回针」后半：针往回退一步，再往前扎。对方的劲压上来，往后一沉卸掉，转身拿右肩撞进去，再从左肩上劈开。"""
    m = Move(b, "huizhen_b", 88, hits=(9, 20))
    m.key(0, pel=(-0.12, 0, 0.65), **GUARD)
    m.hand_free("L", [(0, *HANG_L)])
    m.hand_blade("L", [(0, 1.0), (4.5, 1.0), (8, 0.0)])
    # 压上来：手收进来，人往后一沉
    m.key(2.5, yaw=-48, lean=18, pel=(-0.28, 0, 0.55), torso=(26, 2, -18), grip=(0.24, -0.25, -0.15), th=66, n=wheel(4))
    # 贴着对方的劲往左转，刀立着从脸前过去、搭到左肩后，右脚插进去
    m.key(5.5, yaw=-14, lean=22, pel=(-0.12, 0, 0.54), torso=(22, 2, 2), grip=(0.36, -0.03, -0.02), th=86, n=plane(-8, 74), lw=0.2)
    m.key(8, yaw=30, lean=24, roll=8, pel=(0.50, 0, 0.53), torso=(18, 6, 24), grip=(0.28, 0.13, 0.03), th=114, n=plane(-16, 56), lw=1)
    # 一：右肩撞上去，整个人往敌人那边斜着压
    m.key(11, yaw=60, lean=16, roll=24, pel=(1.16, 0, 0.52), torso=(14, 12, 34), grip=(0.20, 0.17, 0.02), th=138, n=plane(-26, 48))
    m.key(15, yaw=68, lean=18, roll=18, pel=(1.28, 0, 0.50), torso=(18, 8, 38), grip=(0.16, 0.17, 0.05), th=144, n=plane(-26, 48))
    # 二：拧开，从左肩上劈下来
    m.key(20, yaw=-4, lean=34, roll=2, pel=(1.50, 0, 0.53), torso=(16, 2, -10), grip=(0.49, 0.0, -0.02), th=-28, n=plane(-8, 46))
    m.key(23.5, yaw=-14, lean=35, roll=3, pel=(1.60, 0, 0.50), torso=(14, 3, -14), th=-36, n=plane(-14, 24)).hands_at(23.5, 0.66, -0.08, 0.20)
    m.key(48, yaw=-13, lean=33, roll=3, pel=(1.61, 0, 0.52), torso=(13, 3, -13), th=-35, n=plane(-14, 24)).hands_at(48, 0.65, -0.08, 0.18)
    m.key(66, yaw=-4, lean=10, roll=0, pel=(1.52, 0, 0.80), torso=(6, 0, -4), grip=(0.22, -0.16, -0.30), th=-44, n=plane(-30, 50), lw=0.6)
    ready(m, 84, 1.48)
    m.peel = True
    m.feet["R"] = (Feet(-0.46, -0.15, -38).plant(3).step(10.5, 1.56, -0.10, 24, lift=0.12, toe=8, bias=1.2).plant(15.5).slide(23, 2.02, -0.11, 4)
                   .plant(56).step(76, 1.644, -0.108, 0, lift=0.05))
    m.feet["L"] = (Feet(0.20, 0.10).slide(3.5, 0.06, 0.10, 10).plant(8.5).slide(16, 0.62, 0.14, 40).plant(18).slide(25, 0.86, 0.14, 26).plant(50).step(68, 1.45, 0.097, 0, lift=0.04))
    m.stop(1, 5).stop(9, 4).stop(20, 7)
    m.breath(24, 54)
    return m


MOVES = dict(feisuo=feisuo, jianzhu=jianzhu, yishan=yishan, huizhen_a=huizhen_a, huizhen_b=huizhen_b)
