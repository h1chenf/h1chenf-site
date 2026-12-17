"""主角刀谱的关键姿势 · 第五版（Gemini 精修版，基于第四版对照九格参考图与实机衔接精调）。

每一招只写几拍“极致姿势”：蓄势 → 爆发（判定那一拍）→ 过冲 → 收刀。中间不补匀速过渡帧。
角度约定见 planar_pose.py 和 moves_hero.py 文件头。

全局硬约束（pose_rules.py 逐拍自动检查）：
  1. 地面攻击的蓄势和爆发：骨盆下沉，脊柱前倾 20–35°（弓步、滑刺可以更低）+ 水平拧转 30–50°，
     出刀侧的肩顶在最前面，不把胸腹亮给敌人。重心以「穿林」爆发帧为标尺。
  2. 持刀手腕任何时候不高过额头。高势一律含胸压势、刀锋斜前 45°。
  3. 副手不许水平伸直当机翼、不许摊开。蓄势收在胸肋前，爆发低垂在后腰斜下方。
  4. 刀不许垂直贴在身体正前方。下劈落地帧刀和地面成 30–45° 斜角向外探。
  5. 下盘不许全员一个弓步：轻 1 中步、轻 2 上步换左脚拧胯、轻 3 极限大弓步；
     掠影是疾奔低身斜掠（后脚蹬起）、回马是重心坐后腿前腿蹬直的刹步。
  6. 刀不许穿腰（被身子挡住再从另一边冒出来）。藏刀只在肩后斜上方（10–11 点钟）或体侧外沿。
  7. 手臂伸直时刀顺着手臂的线走，不拗腕；过冲顺着斩击方向甩透并带肩，不半途僵住、不反甩回脸上。

本版精修要点：
  - 锁住第四版已经很稳的「3 折竹」与「10 断岳」主体，仅微调副手剪影分离度。
  - 修复全局副手贴背/垂裆问题：爆发与过冲副手按躯干俯仰拉出清晰后低位平衡轮廓；「回马」副手改腰肋曲肘护身。
  - 「2 逆鳞」过冲不再反折甩回脑后（橡皮筋反弹），改为顺势继续上拧并背离镜头收势，自然接「3 折竹」。
  - 「4 惊鸿」爆发改长臂斜冲箭矢线（修掉缩肘），过冲顺势背离镜头收势，接空中刀不再戳在脖后。
  - 「5 穿林」蓄势拉开低伏步幅（告别 3cm 并脚），肘部更往后拽透，强化“拉弓→弹射”张力。
  - 「7 掠影」跑中蓄势改为贴腰后低拖刀（与 run() 无缝衔接、不再瞬移扛肩），爆发加疾奔离地感与更强平掠区分度，彻底拉开与「3 折竹」的轮廓差。
  - 「8 回马」压低躯干重心（倾 33°）+ 改掉垂裆副手，反手抽斩更有古龙冷冽感。
  - 「9 踏云二连」二·拧改为低侧收刀顺承第一刀（告别胸前倒拎蜡烛），二·爆发压低躯干、拉大错腿与副手张力。
"""
from __future__ import annotations

from moves_hero import READY


def P(**kw):
    """在待战姿势上改几个关节。手掌不写死，默认顺着前臂走（避免拗腕拎刀环）。"""
    d = dict(READY)
    d.pop("hand_n", None)
    d.update(kw)
    return d


# 副手摆法：蓄势紧收腰肋前；爆发/过冲改为后屈肘扣腕（上臂向后拉开、前臂折回后腰），
# 既过 pose_rules 的低垂红线，又能在剪影里拉出清晰锐利的武侠屈肘平衡轮廓，不再贴死在后背上。
OFF_GUARD = dict(uarm_f=-100, farm_f=-42, uarm_f_z=-10)
OFF_LOW = dict(uarm_f=-162, farm_f=-100, uarm_f_z=-20)
OFF_SWEEP = dict(uarm_f=-166, farm_f=-118, uarm_f_z=-24)


def LOW(**kw):
    """收刀：低重心收势，膝还弯着、身子还压着，刀垂在身前。不弹回立正。"""
    d = P(spine=68, chest=62, neck=73, head=84, twist=24,
          uarm_n=-88, farm_n=-58, sword=-38,
          uarm_f=-86, farm_f=-36, uarm_f_z=-10,
          thigh_n=-40, shin_n=-110, thigh_f=-110, shin_f=-142, foot_f=-22)
    d.update(kw)
    return d


# ---------------------------------------------------------------- 1 断水（轻 1 · 瞬平斩）
# 中步快斩：步幅明显小于折竹与穿林，干脆利落的起手试探。
DUANSHUI = [
    # 双脚前后微蹲贴地；右臂贴右胯后沿低拖蓄势，左手低收腰肋前
    ("蓄势", P(spine=68, chest=62, neck=72, head=84, twist=-42, hip_twist=-14,
               uarm_n=-136, farm_n=-118, sword=-154, sword_z=8,
               thigh_n=-48, shin_n=-114, thigh_f=-104, shin_f=-136, foot_f=-16,
               root=(-0.04, 0.0), drag=-6, **OFF_GUARD), "pre"),
    # 拧腰平斜掠出：右肩顶前护胸，手臂和刀拉成一条凌厉平线，中步不拖沓
    ("爆发", P(spine=62, chest=56, neck=68, head=82, twist=44, hip_twist=18,
               uarm_n=-7, farm_n=-5, sword=-4, sword_roll=72,
               thigh_n=-48, shin_n=-112, thigh_f=-110, shin_f=-134, foot_f=-22,
               root=(0.22, 0.0), drag=26, **OFF_LOW), "hit"),
    # 顺斩击惯性扫过中线向左前下方甩透（背离镜头），右肩顺势卷过去
    ("过冲", P(spine=60, chest=54, neck=66, head=81, twist=50, hip_twist=24,
               uarm_n=-24, farm_n=-20, sword=-18, uarm_n_z=-34, farm_n_z=-52, sword_z=-60, sword_roll=72,
               thigh_n=-46, shin_n=-112, thigh_f=-112, shin_f=-136, foot_f=-24,
               root=(0.25, 0.0), drag=-10, **OFF_LOW), "over"),
    ("收刀", LOW(thigh_n=-52, shin_n=-110, thigh_f=-104, shin_f=-134, foot_f=-16,
                 root=(0.25, 0.0), drag=4), "rest"),
]

# ---------------------------------------------------------------- 2 逆鳞（轻 2 · 回身斜撩）
# 上步换前脚：左脚（远侧）迈前踏实，右脚在后蹬起脚跟；过冲顺势前拧收弧，不橡皮筋反甩回脑后。
NILIN_PRE = P(spine=60, chest=52, neck=64, head=82, twist=46, hip_twist=-18, support="f",
              uarm_n=-76, farm_n=-64, sword=-52, uarm_n_z=-10, farm_n_z=-14, sword_z=-8,
              uarm_f=-92, farm_f=-26, uarm_f_z=-10,
              thigh_f=-44, shin_f=-106, thigh_n=-114, shin_n=-148, foot_n=-38,
              root=(0.0, 0.0), drag=-10)
NILIN = [
    ("蓄势", NILIN_PRE, "pre"),
    # 臂刀顺直一条斜线，压低重心由膝高撩到额前斜上；左脚在前踏实、右脚跟蹬起
    ("爆发", P(spine=56, chest=50, neck=64, head=83, twist=42, hip_twist=-22, support="f",
               uarm_n=25, farm_n=27, sword=29,
               thigh_f=-38, shin_f=-102, thigh_n=-136, shin_n=-154, foot_n=-52,
               root=(0.34, 0.0), drag=24, flare=6, **OFF_LOW), "hit"),
    # 顺势继续上拧甩透（背离镜头收弧）：右肩再送一点，刀随势掠至斜前上方 44° 并向远侧收弧，不反折砸脑后
    ("过冲", P(spine=60, chest=54, neck=66, head=83, twist=50, hip_twist=-14, support="f",
               uarm_n=32, farm_n=38, sword=44, uarm_n_z=-26, farm_n_z=-42, sword_z=-50,
               thigh_f=-40, shin_f=-104, thigh_n=-128, shin_n=-150, foot_n=-44,
               root=(0.38, 0.0), drag=-8, flare=8, **OFF_LOW), "over"),
    ("收刀", LOW(support="f", thigh_f=-48, shin_f=-106, thigh_n=-112, shin_n=-142, foot_n=-30,
                 foot_f=0, root=(0.38, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 3 折竹（轻 3 · 踏步断劈）
# 第四版已锁版过关：保留全部核心姿态，仅保持收刀过渡连贯。
ZHEZHU = [
    ("蓄势", P(spine=70, chest=64, neck=73, head=84, twist=-46, hip_twist=-18, support="f",
               uarm_n=-102, farm_n=96, sword=136, sword_z=10, grip2=0.15,
               thigh_f=-48, shin_f=-116, thigh_n=-80, shin_n=-140, foot_n=-44,
               root=(-0.04, 0.0), drag=-8), "pre"),
    ("爆发", P(spine=50, chest=40, neck=58, head=78, twist=32, hip_twist=12,
               uarm_n=-62, farm_n=-50, sword=-38, grip2=0.15,
               thigh_n=-12, shin_n=-97, thigh_f=-147, shin_f=-151, foot_f=-42,
               root=(0.52, 0.0), drag=40), "hit"),
    ("过冲", P(spine=46, chest=36, neck=55, head=76, twist=36, hip_twist=14,
               uarm_n=-70, farm_n=-48, sword=-10, grip2=0.15,
               thigh_n=-9, shin_n=-99, thigh_f=-148, shin_f=-153, foot_f=-46,
               root=(0.55, 0.0), drag=-18), "over"),
    ("收刀", LOW(spine=64, chest=58, neck=70, sword=-30, thigh_n=-30, shin_n=-106,
                 thigh_f=-124, shin_f=-144, foot_f=-28, root=(0.50, 0.0), drag=6), "rest"),
]

# ---------------------------------------------------------------- 4 惊鸿（上 + 攻击 · 升挑斩）
# 斜上冲掠箭矢形：展臂挑斩不再缩肘；过冲顺势背离镜头甩透；接空中收刀干脆不戳脖后。
JINGHONG = [
    ("蓄势", P(spine=56, chest=48, neck=62, head=80, twist=-40, hip_twist=-14,
               uarm_n=-130, farm_n=-66, sword=-30, sword_z=6,
               thigh_n=-22, shin_n=-126, thigh_f=-56, shin_f=-144, foot_f=-48,
               root=(0.0, 0.0), **OFF_GUARD), "pre"),
    # 猛禽斜冲：全身前倾 ~38°、前膝高提、后腿后拉；臂刀拉展成斜上 38° 箭矢线（手腕稳压额下）
    ("爆发", P(spine=54, chest=48, neck=60, head=78, twist=38, hip_twist=12,
               uarm_n=18, farm_n=30, sword=38,
               thigh_n=-4, shin_n=-112, foot_n=-40, thigh_f=-132, shin_f=-148, foot_f=-76,
               root=(0.38, 0.50), drag=26, **OFF_SWEEP), "hit"),
    # 顺挑斩弧线向远侧甩透，双腿保持空中紧凑错落，绝不反向折回脑后（臂刀顺直不拗腕）
    ("过冲", P(spine=58, chest=52, neck=64, head=80, twist=48, hip_twist=16,
               uarm_n=28, farm_n=35, sword=39, uarm_n_z=-26, farm_n_z=-38, sword_z=-44,
               thigh_n=-14, shin_n=-118, foot_n=-36, thigh_f=-118, shin_f=-152, foot_f=-66,
               root=(0.56, 0.82), drag=-6, flare=10, **OFF_LOW), "over"),
    # 空中紧凑收势：刀自然垂斜在身前下方，随时可接踏云二连或断岳，不再戳出脖后
    ("接空中", P(spine=68, chest=62, neck=72, head=83, twist=20,
                uarm_n=-76, farm_n=-46, sword=-32,
                uarm_f=-96, farm_f=-40, uarm_f_z=-10,
                thigh_n=-32, shin_n=-120, foot_n=-30, thigh_f=-88, shin_f=-136, foot_f=-40,
                root=(0.66, 0.92), flare=8), "rest"),
]
JINGHONG_GROUND = [True, False, False, False]

# ---------------------------------------------------------------- 5 穿林（下 + 攻击 · 低身寸劲刺）
# 蓄势拉开低伏错步、右肘再往后拽透，强化“压缩蓄弓 → 前窜 1.1m 寸劲贯刺”的爆发张力。
CHUANLIN = [
    ("蓄势", P(spine=58, chest=50, neck=62, head=80, twist=-50, hip_twist=-24, carry=True,
               uarm_n=-170, farm_n=-106, sword=-12, uarm_n_z=14, farm_n_z=14, sword_z=14,
               uarm_f=-82, farm_f=-26, uarm_f_z=-12,
               thigh_n=-28, shin_n=-104, thigh_f=-116, shin_f=-148, foot_f=-36,
               root=(-0.26, 0.0), drag=-14), "pre"),
    # 极低伏利箭平刺（标杆保留，副手屈肘向后拉出蓄势平衡轮廓）
    ("爆发", P(spine=30, chest=22, neck=34, head=58, twist=50, hip_twist=30,
               uarm_n=2, farm_n=2, hand_n=1, sword=1,
               uarm_f=-166, farm_f=-112, uarm_f_z=-22,
               thigh_n=-8, shin_n=-96, thigh_f=-166, shin_f=-169, foot_f=-78,
               root=(0.92, 0.0), drag=48), "hit"),
    ("过冲", P(spine=26, chest=18, neck=30, head=56, twist=50, hip_twist=32,
               uarm_n=4, farm_n=3, hand_n=2, sword=2,
               uarm_f=-164, farm_f=-110, uarm_f_z=-22,
               thigh_n=-4, shin_n=-100, thigh_f=-168, shin_f=-172, foot_f=-82,
               root=(1.06, 0.0), drag=-10), "over"),
    ("收刀", LOW(spine=62, chest=56, neck=70, sword=-20, uarm_n=-76, farm_n=-40,
                 thigh_n=-28, shin_n=-106, thigh_f=-128, shin_f=-146, foot_f=-32,
                 root=(1.0, 0.0), drag=6), "rest"),
]

# ---------------------------------------------------------------- 7 掠影（跑动攻击 · 居合斜掠斩）
# 跑中无缝承接 run() 的身后低拖刀；爆发做成高前倾、后脚蹬离的疾奔低平大弧掠斩，彻底区别于折竹的扎地重劈。
LUEYING = [
    # 疾奔前倾，刀顺着 run() 拖在身后低位贴胯蓄力（告别突兀扛肩），左臂护前
    ("跑中", P(spine=54, chest=46, neck=60, head=80, twist=-42, hip_twist=-12, lift=True,
               uarm_n=-142, farm_n=-126, sword=-164, uarm_n_z=10, sword_z=12,
               uarm_f=-74, farm_f=-16, uarm_f_z=-8,
               thigh_n=-34, shin_n=-108, thigh_f=-118, shin_f=-176, foot_f=-80,
               root=(0.0, 0.0), drag=28), "pre"),
    # 疾奔低掠（参考图第 6 格）：后脚蹬离贴地滑掠，上身前倾更猛，刀以 -16° 低平大弧掠出，副手屈肘后摆拉出奔袭平衡感
    ("爆发", P(spine=42, chest=34, neck=48, head=70, twist=46, hip_twist=18, lift=True,
               uarm_n=-24, farm_n=-20, sword=-16, uarm_n_z=8, farm_n_z=10, sword_z=12, sword_roll=55,
               uarm_f=-166, farm_f=-120, uarm_f_z=-24,
               thigh_n=-26, shin_n=-104, thigh_f=-134, shin_f=-176, foot_f=-84,
               root=(0.72, 0.0), drag=50), "hit"),
    # 顺惯性扫过中线向左前下方甩透（背离镜头），后脚落回滑步刹住
    ("过冲", P(spine=46, chest=38, neck=52, head=72, twist=50, hip_twist=26,
               uarm_n=-32, farm_n=-30, sword=-28, uarm_n_z=-36, farm_n_z=-54, sword_z=-62, sword_roll=55,
               uarm_f=-162, farm_f=-116, uarm_f_z=-22,
               thigh_n=-20, shin_n=-102, thigh_f=-144, shin_f=-162, foot_f=-70,
               root=(0.98, 0.0), drag=-10), "over"),
    ("滑步收势", LOW(spine=64, chest=58, uarm_n=-82, farm_n=-52, sword=-36,
                    thigh_n=-34, shin_n=-106, thigh_f=-122, shin_f=-146, foot_f=-32,
                    root=(1.14, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 8 回马（滑步反击 · 反手抽斩）
# 重心压得更低狠（倾 33°），左臂改为腰肋曲肘紧收护身（彻底干掉垂直挂裆的木偶手）。
HUIMA = [
    ("刹住", P(spine=60, chest=52, neck=65, head=80, twist=40, hip_twist=-30, support="f",
               uarm_n=-46, farm_n=4, sword=24, uarm_n_z=-25, farm_n_z=-30, sword_z=-6,
               uarm_f=-92, farm_f=-26, uarm_f_z=-8,
               thigh_f=-156, shin_f=-98, foot_f=0, thigh_n=-32, shin_n=-58,
               root=(0.0, 0.0), drag=-24, flare=8), "pre"),
    # 低身急刹反手大弧抽斩：躯干俯压拧开，刀臂拉平向后沿甩透；左臂曲肘收于腰前偏下护肋（不再僵直垂裆）
    ("爆发", P(spine=60, chest=54, neck=66, head=80, twist=-50, hip_twist=-34, support="f", head_yaw=-50,
               uarm_n=174, farm_n=176, sword=178, uarm_n_z=12, farm_n_z=14, sword_z=16, sword_roll=70,
               uarm_f=-112, farm_f=-32, uarm_f_z=-14,
               thigh_f=-158, shin_f=-100, foot_f=0, thigh_n=-28, shin_n=-54,
               root=(0.10, 0.0), drag=20, flare=10), "hit"),
    ("过冲", P(spine=64, chest=58, neck=70, head=82, twist=-50, hip_twist=-36, support="f", head_yaw=-30,
               uarm_n=-168, farm_n=156, sword=162, uarm_n_z=14, farm_n_z=16, sword_z=18, sword_roll=70,
               uarm_f=-114, farm_f=-36, uarm_f_z=-14,
               thigh_f=-156, shin_f=-100, foot_f=0, thigh_n=-30, shin_n=-56,
               root=(0.12, 0.0), drag=-10, flare=8), "over"),
    ("收刀", LOW(root=(0.12, 0.0), thigh_n=-44, shin_n=-104, thigh_f=-104, shin_f=-140), "rest"),
]

# ---------------------------------------------------------------- 9 踏云二连（空中攻击 ×2）
# 二·拧改为贴右侧低位回带蓄力（顺接一·爆发的斜下位，告别胸前倒拎蜡烛）；二·爆发压低躯干、错腿更狠。
TAYUN = [
    ("一·蓄", P(spine=66, chest=58, neck=70, head=82, twist=-42,
                uarm_n=-124, farm_n=58, sword=142, sword_z=12,
                uarm_f=-104, farm_f=42, uarm_f_z=-10,
                thigh_n=-24, shin_n=-124, foot_n=-30, thigh_f=-68, shin_f=-144, foot_f=-38,
                root=(0.0, 0.9), flare=6), "pre"),
    ("一·爆发", P(spine=60, chest=52, neck=65, head=78, twist=46, hip_twist=16,
                  uarm_n=-40, farm_n=-44, sword=-48,
                  thigh_n=-24, shin_n=-122, foot_n=-32, thigh_f=-76, shin_f=-148, foot_f=-52,
                  root=(0.06, 0.95), flare=18, drag=24, **OFF_SWEEP), "hit"),
    # 顺承第一刀斜下位，拧身将刀带回右腰侧后低位蓄劲，绝不折腕拎在胸前
    ("二·拧", P(spine=58, chest=50, neck=64, head=78, twist=-46, hip_twist=-12,
                uarm_n=-136, farm_n=-114, sword=-156, uarm_n_z=14, farm_n_z=16, sword_z=20,
                uarm_f=-96, farm_f=-34, uarm_f_z=-10,
                thigh_n=-28, shin_n=-124, foot_n=-32, thigh_f=-98, shin_f=-158, foot_f=-56,
                root=(0.10, 0.98), flare=14), "pre"),
    # 空中低俯横抹（参考图第 8 格）：前倾压低、前膝高提、后腿拉展、副手后摆拉满剪影张力
    ("二·爆发", P(spine=48, chest=42, neck=54, head=70, twist=44, hip_twist=16,
                  uarm_n=-4, farm_n=-2, sword=0, uarm_n_z=10, farm_n_z=12, sword_z=16, sword_roll=70,
                  thigh_n=-18, shin_n=-124, foot_n=-34, thigh_f=-122, shin_f=-168, foot_f=-74,
                  root=(0.16, 0.96), flare=20, drag=26, **OFF_SWEEP), "hit"),
    ("落下", P(spine=74, chest=68, neck=78, head=83, twist=14,
               uarm_n=-86, farm_n=-60, sword=-48,
               uarm_f=-92, farm_f=-54, uarm_f_z=-10,
               thigh_n=-48, shin_n=-108, foot_n=-24, thigh_f=-88, shin_f=-128, foot_f=-32,
               root=(0.20, 0.80), flare=28), "rest"),
]
TAYUN_GROUND = [False] * 5

# ---------------------------------------------------------------- 10 断岳（空中 下 + 攻击 · 俯冲抡劈）
# 第四版已锁版过关：保留全部悬停/贯落/落地核心姿态，仅微调落地副手略往后张开拉出平衡轮廓。
DUANYUE = [
    ("悬停", P(spine=62, chest=55, neck=64, head=76, twist=-42, hip_twist=-14,
               uarm_n=-100, farm_n=92, sword=134, sword_z=10, grip2=0.15,
               thigh_n=-12, shin_n=-112, foot_n=-36, thigh_f=-116, shin_f=-152, foot_f=-60,
               root=(0.0, 1.25), flare=6), "pre"),
    ("贯落", P(spine=40, chest=32, neck=42, head=62, twist=-36, tilt=-4,
               uarm_n=-128, farm_n=124, sword=158, sword_z=8, grip2=0.15,
               thigh_n=-58, shin_n=-132, foot_n=-60, thigh_f=-128, shin_f=-164, foot_f=-76,
               root=(0.20, 0.62), flare=34, drag=20), "fall"),
    ("落地", P(spine=52, chest=44, neck=56, head=76, twist=38, hip_twist=14,
               uarm_n=-40, farm_n=-34, sword=-40, stab=0.12,
               uarm_f=-162, farm_f=-118, uarm_f_z=-24,
               thigh_n=-8, shin_n=-96, thigh_f=-112, shin_f=-174, foot_f=-86,
               root=(0.45, 0.0), flare=10, drag=-16), "land"),
    ("抽身", LOW(spine=64, chest=58, neck=70, sword=-34, uarm_n=-70, farm_n=-46,
                 thigh_n=-24, shin_n=-104, thigh_f=-116, shin_f=-154, foot_f=-44,
                 root=(0.45, 0.0), flare=6), "rest"),
]
DUANYUE_GROUND = [False, False, True, True]


def _m(key, name, how, old, beats, timing, ground=True, free=(), fx=None):
    """free = 这一招有意不守的规则（用户在逐招规格里点名要这么做的），检查时跳过并在图上注明。"""
    hit = [i for i, b in enumerate(beats) if b[2] in ("hit", "land")]
    return dict(key=key, name=name, how=how, old=old, beats=beats, hit=hit, timing=timing,
                ground=ground, free=tuple(free), fx=fx or {})


# timing 抄自设计稿（60fps）。
MOVES = [
    _m("duanshui", "1 断水", "攻击", "轻 1 · 瞬平斩", DUANSHUI, "前摇 4f｜判定 3f｜取消窗 14f｜顿帧 3f",
       fx={"爆发": dict(mode="round", sweep=200)}),
    _m("nilin", "2 逆鳞", "断水后再按攻击", "轻 2 · 回身斜撩", NILIN, "前摇 3f｜判定 3f｜取消窗 14f｜顿帧 3f",
       fx={"爆发": dict(mode="plane", sweep=-95)}),
    _m("zhezhu", "3 折竹", "逆鳞后再按攻击", "轻 3 · 踏步断劈", ZHEZHU, "前摇 6f｜判定 4f｜后摇 18f 可取消｜顿帧 5f",
       fx={"爆发": dict(mode="plane", sweep=105, width=0.16, ink=True)}),
    _m("jinghong", "4 惊鸿", "上 + 攻击", "升挑斩", JINGHONG, "前摇 5f｜判定 4f｜空中衔接窗 10f｜顿帧 4f",
       ground=JINGHONG_GROUND, fx={"爆发": dict(mode="plane", sweep=-95)}),
    _m("chuanlin", "5 穿林", "下 + 攻击", "低身寸劲刺", CHUANLIN, "前摇 5f｜判定 4f 带前冲｜后摇 15f 可取消｜顿帧 5f",
       fx={"爆发": dict(mode="thrust")}),
    _m("lueying", "7 掠影", "跑动中攻击", "居合斜掠斩", LUEYING, "前摇 4f｜判定 5f 带滑行｜顿帧 4f",
       fx={"爆发": dict(mode="round", sweep=205, rise=28, width=0.14, ink=True)}),
    _m("huima", "8 回马", "影穿收尾 0.15 秒内攻击", "反手快削", HUIMA, "前摇 3f｜判定 3f｜顿帧 3f",
       free=("shoulder",), fx={"爆发": dict(mode="round", sweep=-245, width=0.14, ink=True)}),
    _m("tayun", "9 踏云二连", "空中攻击 ×2", "斜下斩 + 水平横抹", TAYUN,
       "每刀 前摇 4f｜判定 3f｜顿帧 3f｜命中滞空 0.12 秒", ground=TAYUN_GROUND,
       fx={"一·爆发": dict(mode="plane", sweep=105), "二·爆发": dict(mode="round", sweep=200)}),
    _m("duanyue", "10 断岳", "空中 下 + 攻击", "俯冲抡劈", DUANYUE,
       "悬停 5f｜落地那一帧抡劈判定｜落地 12f，第 6f 起可影穿", ground=DUANYUE_GROUND,
       fx={"落地": dict(mode="plane", sweep=110, width=0.16, ink=True, splash=True)}),
]
