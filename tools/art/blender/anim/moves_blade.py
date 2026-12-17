"""主角刀谱的关键姿势（12-17，按用户给的 14 招设计）。

每一招只写几拍“极致姿势”：蓄势 → 爆发（判定那一拍，手臂和刀伸到头）→ 过冲 → 收刀。
中间不补匀速的过渡帧：游戏里蓄势只停 3–6 帧（60fps），一拍甩到爆发，靠顿帧把爆发那一拍钉住。
角度约定见 planar_pose.py 和 moves_hero.py 文件头；twist / hip_twist / *_z / grip2 是 12-17 新加的。

验收红线（设计第 5 节第 4 条）：爆发那一拍截静帧，刀、手臂、躯干三者的轮廓要分得开。

这里先放“0 死裸影就有”的第一批 9 招；裂碑、卸锋（完美弹反）、绝影斩、一闪等用户定了成长线再加。
"""
from __future__ import annotations

from moves_hero import P, READY

# 垂刀冷立 = moves_hero.READY

# ---------------------------------------------------------------- 1 断水
# 由右微上向左下平削。握刀手在镜头这一侧，所以刀是从“身后靠镜头”扫到“身前远侧低处”。
DUANSHUI = [
    ("蓄势", P(spine=93, chest=98, neck=92, head=88, twist=-58, hip_twist=-22,
               uarm_n=178, uarm_n_z=58, farm_n=112, farm_n_z=15, hand_n=140, sword=163, sword_z=18,
               uarm_f=-58, farm_f=-14,
               thigh_n=-62, shin_n=-114, foot_n=-18, thigh_f=-92, shin_f=-130,
               root=(-0.06, 0.0), drag=-10)),
    ("爆发", P(spine=74, chest=68, neck=78, head=84, twist=48, hip_twist=22,
               uarm_n=-14, farm_n=-12, hand_n=-12, sword=-13, sword_roll=70,
               uarm_f=-164, farm_f=-172, uarm_f_z=-25, farm_f_z=-20,
               thigh_n=-56, shin_n=-94, thigh_f=-124, shin_f=-130, foot_f=-22,
               root=(0.24, 0.0), drag=34)),
    ("过冲", P(spine=68, chest=60, neck=75, head=83, twist=72, hip_twist=30,
               uarm_n=-38, farm_n=-30, hand_n=-34, sword=-40, uarm_n_z=-25, farm_n_z=-35, sword_z=-42,
               uarm_f=-176, farm_f=-190, uarm_f_z=-20,
               thigh_n=-46, shin_n=-100, thigh_f=-130, shin_f=-138, foot_f=-28,
               root=(0.30, 0.0), drag=-12)),
    ("收刀", P(root=(0.30, 0.0), drag=4)),
]

# ---------------------------------------------------------------- 2 逆鳞
# 借第一刀落在远侧低位的惯性，沉腕翻手，从左下向右上反手斜撩，身子舒展后仰。
NILIN = [
    ("蓄势", P(spine=70, chest=62, neck=76, head=84, twist=70, hip_twist=28,
               uarm_n=-64, farm_n=-58, hand_n=-90, sword=-128, uarm_n_z=-30, farm_n_z=-45, sword_z=-30,
               uarm_f=-150, farm_f=-120,
               thigh_n=-48, shin_n=-106, thigh_f=-124, shin_f=-136, foot_f=-20,
               root=(0.02, 0.0), drag=-14)),
    ("爆发", P(spine=92, chest=98, neck=95, head=94, twist=-25, hip_twist=-8,
               uarm_n=24, farm_n=32, hand_n=36, sword=40,
               uarm_f=-140, farm_f=-122, uarm_f_z=-20,
               thigh_n=-60, shin_n=-88, thigh_f=-118, shin_f=-122, foot_f=-14,
               root=(0.22, 0.0), drag=20, flare=8)),
    ("过冲", P(spine=101, chest=112, neck=102, head=102, twist=-55, hip_twist=-18,
               uarm_n=72, farm_n=92, hand_n=100, sword=110, uarm_n_z=15, sword_z=20,
               uarm_f=-118, farm_f=-100, uarm_f_z=-20,
               thigh_n=-68, shin_n=-84, foot_n=-10, thigh_f=-112, shin_f=-114, foot_f=-30,
               root=(0.26, 0.0), drag=-8, flare=16)),
    ("收刀", P(root=(0.25, 0.0))),
]

# ---------------------------------------------------------------- 3 折竹
# 前脚重踏，双手合握，腰背像折竹一样压下去，刀贴着水面半寸刹住。
ZHEZHU = [
    ("蓄势", P(spine=99, chest=108, neck=96, head=90, twist=-20,
               uarm_n=104, farm_n=150, hand_n=136, sword=122, grip2=0.15,
               thigh_n=-46, shin_n=-118, foot_n=-20, thigh_f=-96, shin_f=-104,
               root=(0.0, 0.0), flare=8, drag=-10)),
    ("爆发", P(spine=52, chest=42, neck=60, head=74, twist=14,
               uarm_n=-40, farm_n=-32, hand_n=-28, sword=-24, grip2=0.15,
               thigh_n=-30, shin_n=-100, thigh_f=-140, shin_f=-148, foot_f=-34,
               root=(0.40, 0.0), drag=40)),
    ("过冲", P(spine=47, chest=36, neck=56, head=72, twist=18,
               uarm_n=-58, farm_n=-40, hand_n=-22, sword=-7, grip2=0.15,
               thigh_n=-26, shin_n=-104, thigh_f=-142, shin_f=-152, foot_f=-38,
               root=(0.43, 0.0), drag=-18)),
    ("收刀", P(spine=78, chest=78, neck=84, head=86,
               uarm_n=-88, farm_n=-56, hand_n=-50, sword=-36,
               uarm_f=-110, farm_f=-80,
               thigh_n=-58, shin_n=-100, thigh_f=-118, shin_f=-122, root=(0.34, 0.0), drag=6)),
]

# ---------------------------------------------------------------- 4 惊鸿
# 微屈膝，像拔刀一样从远侧胯边向斜上 65° 挑出去，把人带离地面半个身位。
JINGHONG = [
    ("蓄势", P(spine=74, chest=68, neck=80, head=88, twist=62, hip_twist=20,
               uarm_n=-84, farm_n=-100, hand_n=-150, sword=-158, uarm_n_z=-25, farm_n_z=-50, sword_z=-12,
               uarm_f=-70, farm_f=-110, farm_f_z=20,
               thigh_n=-44, shin_n=-122, thigh_f=-74, shin_f=-140, foot_f=-24,
               root=(0.0, 0.0), flare=-4)),
    ("爆发", P(spine=74, chest=70, neck=76, head=78, twist=-28,
               uarm_n=62, farm_n=65, hand_n=65, sword=66,
               uarm_f=-140, farm_f=-130, uarm_f_z=-25,
               thigh_n=-58, shin_n=-124, foot_n=-40, thigh_f=-112, shin_f=-116, foot_f=-70,
               root=(0.34, 0.50), drag=24, flare=-6)),
    ("过冲", P(spine=92, chest=98, neck=94, head=92, twist=-50,
               uarm_n=88, farm_n=106, hand_n=116, sword=126, sword_z=20,
               uarm_f=-112, farm_f=-88, uarm_f_z=-20,
               thigh_n=-66, shin_n=-124, foot_n=-40, thigh_f=-88, shin_f=-112, foot_f=-44,
               root=(0.46, 0.82), drag=-6, flare=14)),
    ("接空中", P(spine=88, chest=92, neck=92, head=90, twist=-20,
                uarm_n=128, farm_n=168, hand_n=180, sword=196,
                uarm_f=-60, farm_f=-10,
                thigh_n=-58, shin_n=-124, foot_n=-28, thigh_f=-40, shin_f=-112, foot_f=-20,
                root=(0.54, 0.90), flare=10)),
]
JINGHONG_GROUND = [True, False, False, False]

# ---------------------------------------------------------------- 5 穿林
# 重心压到极低，弓步贴地大跨滑进，刀平着从腰边笔直刺出去，整个人缩成一支箭。
CHUANLIN = [
    ("蓄势", P(spine=54, chest=48, neck=64, head=82, twist=-58, hip_twist=-24,
               uarm_n=-122, farm_n=-8, hand_n=-2, sword=1, uarm_n_z=15,
               uarm_f=-34, farm_f=-4, uarm_f_z=-15,
               thigh_n=-26, shin_n=-120, thigh_f=-84, shin_f=-156, foot_f=-44,
               root=(-0.10, 0.0), drag=-12)),
    ("爆发", P(spine=30, chest=22, neck=34, head=58, twist=55, hip_twist=30,
               uarm_n=2, farm_n=2, hand_n=1, sword=1,
               uarm_f=-176, farm_f=-178, uarm_f_z=-15,
               thigh_n=-8, shin_n=-96, thigh_f=-166, shin_f=-169, foot_f=-78,
               root=(0.92, 0.0), drag=48)),
    ("过冲", P(spine=26, chest=18, neck=30, head=56, twist=62, hip_twist=32,
               uarm_n=4, farm_n=3, hand_n=2, sword=2,
               uarm_f=-180, farm_f=-184, uarm_f_z=-15,
               thigh_n=-4, shin_n=-100, thigh_f=-168, shin_f=-172, foot_f=-82,
               root=(1.06, 0.0), drag=-10)),
    ("收刀", P(spine=70, chest=66, neck=76, head=84,
               uarm_n=-70, farm_n=-26, hand_n=-16, sword=-10,
               uarm_f=-124, farm_f=-96,
               thigh_n=-44, shin_n=-104, thigh_f=-126, shin_f=-140, foot_f=-30,
               root=(1.0, 0.0), drag=6)),
]

# ---------------------------------------------------------------- 7 掠影
# 跑着不减速：肩背伏低，拖在身后的刀顺势往前平递，前脚犁着水滑出去。
LUEYING = [
    ("跑中", P(spine=66, chest=62, neck=74, head=82, twist=-30,
               uarm_n=-142, farm_n=-128, hand_n=-150, sword=186, uarm_n_z=10,
               uarm_f=-50, farm_f=20,
               thigh_n=-44, shin_n=-120, foot_n=-20, thigh_f=-128, shin_f=-140, foot_f=-50,
               root=(0.0, 0.03), drag=26)),
    ("爆发", P(spine=44, chest=38, neck=52, head=68, twist=50, hip_twist=20,
               uarm_n=-4, farm_n=-3, hand_n=-2, sword=-2,
               uarm_f=-168, farm_f=-156, uarm_f_z=-20,
               thigh_n=-18, shin_n=-66, foot_n=14, thigh_f=-132, shin_f=-164, foot_f=-84,
               root=(0.70, 0.0), drag=44)),
    ("过冲", P(spine=40, chest=34, neck=50, head=68, twist=56, hip_twist=22,
               uarm_n=-8, farm_n=-5, hand_n=-3, sword=-2,
               uarm_f=-172, farm_f=-162, uarm_f_z=-20,
               thigh_n=-14, shin_n=-72, foot_n=8, thigh_f=-128, shin_f=-168, foot_f=-86,
               root=(0.96, 0.0), drag=-8)),
    ("点地接逆鳞", P(spine=68, chest=60, neck=74, head=84, twist=66, hip_twist=26,
                    uarm_n=-62, farm_n=-56, hand_n=-88, sword=-124, uarm_n_z=-30, farm_n_z=-45, sword_z=-30,
                    uarm_f=-150, farm_f=-122,
                    thigh_n=-46, shin_n=-104, thigh_f=-122, shin_f=-140, foot_f=-26,
                    root=(1.12, 0.0), drag=-14)),
]

# ---------------------------------------------------------------- 8 回马
# 滑步将停未停时急刹拧腰，贴地反手甩一记短促的快削。幅度小，起手最快。
HUIMA = [
    ("刹住", P(spine=58, chest=52, neck=66, head=80, twist=64, hip_twist=30,
               uarm_n=-96, farm_n=-112, hand_n=-160, sword=-172, uarm_n_z=-30, farm_n_z=-50, sword_z=-18,
               uarm_f=-60, farm_f=-30,
               thigh_n=-28, shin_n=-102, thigh_f=-136, shin_f=-164, foot_f=-80,
               root=(0.0, 0.0), drag=-24, flare=8)),
    ("爆发", P(spine=52, chest=46, neck=62, head=80, twist=-52, hip_twist=-18,
               uarm_n=-78, farm_n=-52, hand_n=-36, sword=-22, uarm_n_z=25, farm_n_z=30, sword_z=24, sword_roll=80,
               uarm_f=-150, farm_f=-124, uarm_f_z=-25,
               thigh_n=-28, shin_n=-100, thigh_f=-136, shin_f=-160, foot_f=-70,
               root=(0.10, 0.0), drag=18)),
    ("过冲", P(spine=54, chest=50, neck=64, head=80, twist=-68, hip_twist=-24,
               uarm_n=-84, farm_n=-46, hand_n=-22, sword=-6, uarm_n_z=40, farm_n_z=45, sword_z=52, sword_roll=80,
               uarm_f=-146, farm_f=-120, uarm_f_z=-25,
               thigh_n=-30, shin_n=-100, thigh_f=-134, shin_f=-156, foot_f=-64,
               root=(0.12, 0.0), drag=-10)),
    ("收刀", P(spine=78, chest=78, neck=84, head=86,
               uarm_n=-96, farm_n=-60, hand_n=-52, sword=-40,
               thigh_n=-60, shin_n=-100, thigh_f=-114, shin_f=-124, root=(0.12, 0.0))),
]

# ---------------------------------------------------------------- 9 踏云二连
# 第一刀：先蜷再舒展斜斩。第二刀：借势在半空反拧腰身，横着抹回来。
TAYUN = [
    ("一·蜷", P(spine=86, chest=90, neck=90, head=88, twist=-45,
                uarm_n=116, farm_n=166, hand_n=182, sword=206, uarm_n_z=15, sword_z=20,
                uarm_f=-46, farm_f=30,
                thigh_n=-18, shin_n=-132, foot_n=-30, thigh_f=-40, shin_f=-142, foot_f=-30,
                root=(0.0, 0.9), flare=6)),
    ("一·爆发", P(spine=70, chest=62, neck=74, head=80, twist=52, hip_twist=20,
                  uarm_n=-26, farm_n=-32, hand_n=-38, sword=-44,
                  uarm_f=-160, farm_f=-140, uarm_f_z=-20,
                  thigh_n=-126, shin_n=-136, foot_n=-60, thigh_f=-30, shin_f=-108, foot_f=-16,
                  root=(0.06, 0.95), flare=22, drag=24)),
    ("二·拧", P(spine=78, chest=72, neck=80, head=84, twist=78, hip_twist=30,
                uarm_n=-78, farm_n=-84, hand_n=-130, sword=-160, uarm_n_z=-30, farm_n_z=-50, sword_z=-20,
                uarm_f=-100, farm_f=-60,
                thigh_n=-80, shin_n=-132, foot_n=-40, thigh_f=-62, shin_f=-124, foot_f=-30,
                root=(0.10, 0.98), flare=18)),
    ("二·爆发", P(spine=98, chest=105, neck=94, head=86, twist=-60, hip_twist=-24, tilt=10,
                  uarm_n=-10, farm_n=0, hand_n=2, sword=4, uarm_n_z=22, farm_n_z=22, sword_z=20, sword_roll=80,
                  uarm_f=-136, farm_f=-152, uarm_f_z=-25,
                  thigh_n=-40, shin_n=-80, foot_n=-10, thigh_f=-120, shin_f=-162, foot_f=-60,
                  root=(0.16, 0.96), flare=20, drag=14)),
    ("落下", P(spine=89, chest=92, neck=90, head=84, twist=-30,
               uarm_n=-152, farm_n=-138, hand_n=-150, sword=146, uarm_n_z=20, sword_z=20,
               uarm_f=-30, farm_f=28,
               thigh_n=-74, shin_n=-100, foot_n=-22, thigh_f=-58, shin_f=-98, foot_f=-18,
               root=(0.20, 0.80), flare=30)),
]
TAYUN_GROUND = [False] * 5

# ---------------------------------------------------------------- 10 断岳
# 半空收刀举过头顶，人绷成一柄倒悬的剑，悬住，然后垂直贯落，单膝跪稳。
DUANYUE = [
    ("悬停", P(spine=96, chest=103, neck=90, head=72, tilt=3,
               uarm_n=48, farm_n=82, sword=-90, grip2=0.15,
               thigh_n=-100, shin_n=-128, foot_n=-64, thigh_f=-94, shin_f=-134, foot_f=-60,
               root=(0.0, 1.25), flare=-6)),
    ("贯落", P(spine=84, chest=80, neck=80, head=72, tilt=-2,
               uarm_n=-30, farm_n=24, sword=-89, grip2=0.15,
               thigh_n=-78, shin_n=-150, foot_n=-70, thigh_f=-98, shin_f=-158, foot_f=-76,
               root=(0.0, 0.60), flare=40, drag=-10)),
    ("落地", P(spine=76, chest=70, neck=70, head=64,
               uarm_n=-6, farm_n=36, sword=-84, grip2=0.15,
               thigh_n=-2, shin_n=-93, thigh_f=-93, shin_f=-177, foot_f=-88,
               root=(0.0, 0.0), flare=10, drag=-16)),
    ("抽身", P(spine=76, chest=72, neck=80, head=84,
               uarm_n=-70, farm_n=-30, hand_n=-36, sword=-48,
               uarm_f=-90, farm_f=-60,
               thigh_n=-40, shin_n=-104, thigh_f=-112, shin_f=-150, foot_f=-50,
               root=(0.0, 0.0), flare=6)),
]
DUANYUE_GROUND = [False, False, True, True]


def _m(key, name, how, old, beats, hit, timing, ground=True, note="", tall=False):
    return dict(key=key, name=name, how=how, old=old, beats=beats, hit=hit, timing=timing,
                ground=ground, note=note, tall=tall)


# hit = 第几拍是判定爆发帧（可以多个）；timing 抄自设计稿（60fps）。
MOVES = [
    _m("duanshui", "1 断水", "攻击", "现在的「劈」", DUANSHUI, [1], "前摇 4f｜判定 3f｜取消窗 14f｜顿帧 3f"),
    _m("nilin", "2 逆鳞", "断水后再按攻击", "现在的「撩」", NILIN, [1], "前摇 3f｜判定 3f｜取消窗 14f｜顿帧 3f"),
    _m("zhezhu", "3 折竹", "逆鳞后再按攻击", "现在的「力劈」", ZHEZHU, [1], "前摇 6f｜判定 4f｜后摇 18f 可取消｜顿帧 5f"),
    _m("jinghong", "4 惊鸿", "上 + 攻击", "新招", JINGHONG, [1], "前摇 5f｜判定 4f｜空中衔接窗 10f｜顿帧 4f",
       ground=JINGHONG_GROUND, tall=True),
    _m("chuanlin", "5 穿林", "下 + 攻击", "现在的「扎」压低重做", CHUANLIN, [1], "前摇 5f｜判定 4f 带前冲｜后摇 15f 可取消｜顿帧 5f"),
    _m("lueying", "7 掠影", "跑动中攻击", "新动作", LUEYING, [1], "前摇 4f｜判定 5f 带滑行｜顿帧 4f"),
    _m("huima", "8 回马", "影穿收尾 0.15 秒内攻击", "新动作", HUIMA, [1], "前摇 3f｜判定 3f｜顿帧 3f"),
    _m("tayun", "9 踏云二连", "空中攻击 ×2", "第一刀是现在的空中斩，第二刀新做", TAYUN, [1, 3],
       "每刀 前摇 4f｜判定 3f｜顿帧 3f｜命中滞空 0.12 秒", ground=TAYUN_GROUND, tall=True),
    _m("duanyue", "10 断岳", "空中 下 + 攻击", "现在的「坠刺」重做", DUANYUE, [1, 2],
       "悬停 5f｜下落全程判定｜落地 12f，第 6f 起可影穿", ground=DUANYUE_GROUND, tall=True),
]
