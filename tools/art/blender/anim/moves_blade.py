"""主角刀谱的关键姿势 · 第二版（12-17，按用户对第一版的整体返工意见重写）。

每一招只写几拍“极致姿势”：蓄势 → 爆发（判定那一拍）→ 过冲 → 收刀。中间不补匀速过渡帧。
角度约定见 planar_pose.py 和 moves_hero.py 文件头。

用户定的全局硬约束（pose_rules.py 逐拍自动检查）：
  1. 地面攻击的蓄势和爆发：骨盆下沉，脊柱前倾 20–35°（弓步、滑刺可以更低）+ 水平拧转 30–50°，
     出刀侧的肩顶在最前面，不把胸腹亮给敌人。重心以「穿林」爆发帧为标尺。
  2. 持刀手腕任何时候不高过额头。高势一律含胸压势、刀锋斜前 45°。
  3. 副手不许水平伸直当机翼、不许摊开。蓄势收在胸肋前，爆发低垂在后腰斜下方。
  4. 刀不许垂直贴在身体正前方。下劈落地帧刀和地面成 30–45° 斜角向外探。
每拍的第三项是它算哪一类：pre 蓄势 / hit 爆发 / over 过冲 / rest 收刀或衔接 / land 下劈落地。

这里是“0 死裸影就有”的 9 招；裂碑、完美弹反、绝影斩、一闪随缝壳解锁，之后再加。
"""
from __future__ import annotations

from moves_hero import P


def LOW(**kw):
    """收刀：低重心收势，膝还弯着、身子还压着，刀垂在身前。不弹回立正。"""
    d = P(spine=70, chest=64, neck=74, head=84, twist=24,
          uarm_n=-88, farm_n=-58, sword=-38,
          uarm_f=-82, farm_f=-34, uarm_f_z=-8,
          thigh_n=-38, shin_n=-110, thigh_f=-112, shin_f=-144, foot_f=-24)
    d.update(kw)
    return d


# ---------------------------------------------------------------- 1 断水（轻 1 · 瞬平斩）
DUANSHUI = [
    # 半侧身压低，刀贴右肋收紧、刀身斜搭在右肩后，左手虚护胸前
    ("蓄势", P(spine=68, chest=62, neck=72, head=84, twist=-42, hip_twist=-16,
               uarm_n=-128, farm_n=-16, sword=146, uarm_n_z=10, sword_z=12,
               uarm_f=-62, farm_f=36, uarm_f_z=-10,
               thigh_n=-36, shin_n=-122, thigh_f=-72, shin_f=-156, foot_f=-34,
               root=(-0.08, 0.0), drag=-10), "pre"),
    # 前倾向左拧腰，右肩顶前，单手平斜斩出；左手收在后腰斜下方
    ("爆发", P(spine=64, chest=58, neck=68, head=82, twist=45, hip_twist=20,
               uarm_n=-18, farm_n=-12, sword=-10, sword_roll=70,
               uarm_f=-120, farm_f=-102, uarm_f_z=-15,
               thigh_n=-20, shin_n=-98, thigh_f=-140, shin_f=-148, foot_f=-34,
               root=(0.30, 0.0), drag=34), "hit"),
    ("过冲", P(spine=60, chest=53, neck=66, head=82, twist=50, hip_twist=28,
               uarm_n=-36, farm_n=-28, sword=-36, uarm_n_z=-25, farm_n_z=-35, sword_z=-42,
               uarm_f=-126, farm_f=-106, uarm_f_z=-15,
               thigh_n=-17, shin_n=-100, thigh_f=-141, shin_f=-150, foot_f=-36,
               root=(0.34, 0.0), drag=-12), "over"),
    ("收刀", LOW(root=(0.34, 0.0), drag=4), "rest"),
]

# ---------------------------------------------------------------- 2 逆鳞（轻 2 · 回身斜撩）
NILIN_PRE = P(spine=60, chest=52, neck=66, head=82, twist=50, hip_twist=22,
              uarm_n=-76, farm_n=-62, sword=-42, uarm_n_z=20, farm_n_z=25, sword_z=20,
              uarm_f=-72, farm_f=12, uarm_f_z=-10,
              thigh_n=-24, shin_n=-102, thigh_f=-134, shin_f=-148, foot_f=-30,
              root=(0.0, 0.0), drag=-14)
NILIN = [
    # 承接断水的低位：沉胯含胸，刀尖垂在身前膝盖外侧（靠镜头这边），不插在两腿之间
    ("蓄势", NILIN_PRE, "pre"),
    # 比轻 1 更低的前弓步；手腕由低位反手撩到额前斜上方硬刹住，刀斜前 45° 横护中路
    ("爆发", P(spine=64, chest=59, neck=70, head=84, twist=34, hip_twist=14,
               uarm_n=14, farm_n=40, sword=46,
               uarm_f=-116, farm_f=-98, uarm_f_z=-15,
               thigh_n=-13, shin_n=-97, thigh_f=-145, shin_f=-152, foot_f=-40,
               root=(0.28, 0.0), drag=18, flare=6), "hit"),
    ("过冲", P(spine=66, chest=62, neck=72, head=85, twist=30, hip_twist=10,
               uarm_n=18, farm_n=44, sword=57, sword_z=10,
               uarm_f=-118, farm_f=-100, uarm_f_z=-15,
               thigh_n=-11, shin_n=-99, thigh_f=-146, shin_f=-154, foot_f=-42,
               root=(0.31, 0.0), drag=-8, flare=10), "over"),
    ("收刀", LOW(root=(0.31, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 3 折竹（轻 3 · 踏步断劈）
ZHEZHU = [
    # 沉肩藏刀：屈膝拧身侧对敌人，肘收紧护肋，双手握在右肩前，刀贴着右肩后侧斜压
    ("蓄势", P(spine=68, chest=62, neck=72, head=84, twist=-48, hip_twist=-20,
               uarm_n=-112, farm_n=60, sword=202, sword_z=10, grip2=0.15,
               thigh_n=-36, shin_n=-122, thigh_f=-72, shin_f=-156, foot_f=-34,
               root=(-0.06, 0.0), drag=-10), "pre"),
    # 前脚重踏、后腿蹬直，腰背折下去，刀近乎贴地斩断
    ("爆发", P(spine=50, chest=40, neck=58, head=78, twist=32, hip_twist=12,
               uarm_n=-62, farm_n=-50, sword=-38, grip2=0.15,
               thigh_n=-12, shin_n=-97, thigh_f=-147, shin_f=-151, foot_f=-42,
               root=(0.42, 0.0), drag=40), "hit"),
    ("过冲", P(spine=46, chest=36, neck=55, head=76, twist=36, hip_twist=14,
               uarm_n=-70, farm_n=-48, sword=-10, grip2=0.15,
               thigh_n=-9, shin_n=-99, thigh_f=-148, shin_f=-153, foot_f=-46,
               root=(0.45, 0.0), drag=-18), "over"),
    ("收刀", LOW(spine=64, chest=58, neck=70, sword=-30, thigh_n=-30, shin_n=-106,
                 thigh_f=-124, shin_f=-144, foot_f=-28, root=(0.40, 0.0), drag=6), "rest"),
]

# ---------------------------------------------------------------- 4 惊鸿（上 + 攻击 · 升挑斩）
JINGHONG = [
    # 屈膝压低、上身前倾侧蓄，刀藏在远侧胯边低位
    ("蓄势", P(spine=58, chest=50, neck=64, head=82, twist=50, hip_twist=22,
               uarm_n=-86, farm_n=-100, sword=-152, uarm_n_z=-25, farm_n_z=-50, sword_z=-12,
               uarm_f=-66, farm_f=8, uarm_f_z=-5,
               thigh_n=-26, shin_n=-126, thigh_f=-82, shin_f=-144, foot_f=-24,
               root=(0.0, 0.0)), "pre"),
    # 整个人前倾 35° 斜着往上冲，前膝高提、后腿微蜷；刀贴身斜挑，手腕到额前斜上即止
    ("爆发", P(spine=57, chest=52, neck=62, head=80, twist=36, hip_twist=10,
               uarm_n=6, farm_n=34, sword=50,
               uarm_f=-118, farm_f=-98, uarm_f_z=-15,
               thigh_n=-20, shin_n=-116, foot_n=-30, thigh_f=-104, shin_f=-142, foot_f=-54,
               root=(0.38, 0.50), drag=24), "hit"),
    ("过冲", P(spine=62, chest=57, neck=67, head=82, twist=24,
               uarm_n=10, farm_n=38, sword=60, sword_z=8,
               uarm_f=-116, farm_f=-94, uarm_f_z=-15,
               thigh_n=-28, shin_n=-120, foot_n=-30, thigh_f=-98, shin_f=-140, foot_f=-50,
               root=(0.56, 0.82), drag=-6, flare=10), "over"),
    # 紧凑微蜷的空中待战：刀收回右肩，左手护胸，前膝微提、后腿微屈
    ("接空中", P(spine=72, chest=65, neck=74, head=84, twist=-32,
                uarm_n=-118, farm_n=40, sword=142, sword_z=12,
                uarm_f=-64, farm_f=32, uarm_f_z=-10,
                thigh_n=-40, shin_n=-118, foot_n=-28, thigh_f=-84, shin_f=-132, foot_f=-36,
                root=(0.66, 0.92), flare=8), "rest"),
]
JINGHONG_GROUND = [True, False, False, False]

# ---------------------------------------------------------------- 5 穿林（下 + 攻击 · 低身寸劲刺）
CHUANLIN = [
    # 极低蹲伏，刀藏在右腰后侧，左肩领前、左手虚护
    ("蓄势", P(spine=48, chest=40, neck=56, head=80, twist=-50, hip_twist=-22,
               uarm_n=-150, farm_n=-66, sword=-4, uarm_n_z=10,
               uarm_f=-54, farm_f=-8, uarm_f_z=-12,
               thigh_n=-16, shin_n=-126, thigh_f=-76, shin_f=-162, foot_f=-40,
               root=(-0.10, 0.0), drag=-12), "pre"),
    # 第一版的低伏利箭弓步平刺原样保留（全套地面动作的标尺），只把副手收到身后低位
    ("爆发", P(spine=30, chest=22, neck=34, head=58, twist=50, hip_twist=30,
               uarm_n=2, farm_n=2, hand_n=1, sword=1,
               uarm_f=-160, farm_f=-136, uarm_f_z=-15,
               thigh_n=-8, shin_n=-96, thigh_f=-166, shin_f=-169, foot_f=-78,
               root=(0.92, 0.0), drag=48), "hit"),
    ("过冲", P(spine=26, chest=18, neck=30, head=56, twist=50, hip_twist=32,
               uarm_n=4, farm_n=3, hand_n=2, sword=2,
               uarm_f=-158, farm_f=-134, uarm_f_z=-15,
               thigh_n=-4, shin_n=-100, thigh_f=-168, shin_f=-172, foot_f=-82,
               root=(1.06, 0.0), drag=-10), "over"),
    ("收刀", LOW(spine=62, chest=56, neck=70, sword=-20, uarm_n=-76, farm_n=-40,
                 thigh_n=-28, shin_n=-106, thigh_f=-128, shin_f=-146, foot_f=-32,
                 root=(1.0, 0.0), drag=6), "rest"),
]

# ---------------------------------------------------------------- 7 掠影（跑动攻击 · 居合掠斩）
LUEYING = [
    # 跑着前倾压低，刀按在远侧胯边、刀尖朝后
    ("跑中", P(spine=58, chest=51, neck=64, head=80, twist=40, hip_twist=10,
               uarm_n=-104, farm_n=-96, sword=-168, uarm_n_z=-15, farm_n_z=-30, sword_z=-10,
               uarm_f=-72, farm_f=2,
               thigh_n=-34, shin_n=-122, foot_n=-10, thigh_f=-130, shin_f=-150, foot_f=-56,
               root=(0.0, 0.0), drag=26), "pre"),
    # 刀从身侧贴着低位向前横斜甩出去：手臂朝前下，刀锋斜着往上扫，不是平刺
    ("爆发", P(spine=54, chest=47, neck=60, head=80, twist=46, hip_twist=18,
               uarm_n=-36, farm_n=-24, sword=16, uarm_n_z=12, farm_n_z=14, sword_z=22, sword_roll=80,
               uarm_f=-122, farm_f=-104, uarm_f_z=-15,
               thigh_n=-18, shin_n=-96, thigh_f=-142, shin_f=-154, foot_f=-60,
               root=(0.70, 0.0), drag=44), "hit"),
    # 刀顺惯性甩到体侧后方，拉出大弧
    ("过冲", P(spine=56, chest=50, neck=62, head=80, twist=50, hip_twist=28,
               uarm_n=-22, farm_n=28, sword=156, uarm_n_z=-30, farm_n_z=-40, sword_z=-25,
               uarm_f=-124, farm_f=-108,
               thigh_n=-15, shin_n=-99, thigh_f=-140, shin_f=-158, foot_f=-66,
               root=(0.98, 0.0), drag=-10), "over"),
    ("点地接逆鳞", dict(NILIN_PRE, root=(1.14, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 8 回马（滑步反击 · 贴地快削）
HUIMA = [
    ("刹住", P(spine=56, chest=50, neck=64, head=80, twist=50, hip_twist=30,
               uarm_n=-96, farm_n=-112, sword=-170, uarm_n_z=-30, farm_n_z=-50, sword_z=-18,
               uarm_f=-68, farm_f=-8,
               thigh_n=-20, shin_n=-102, thigh_f=-138, shin_f=-160, foot_f=-70,
               root=(0.0, 0.0), drag=-24, flare=8), "pre"),
    # 低身位上身大幅反拧，单臂甩直向身前横削，刀整个探出身子轮廓
    ("爆发", P(spine=62, chest=57, neck=68, head=84, twist=-40, hip_twist=-14,
               uarm_n=-14, farm_n=-8, sword=5, uarm_n_z=10, farm_n_z=12, sword_z=14, sword_roll=80,
               uarm_f=-126, farm_f=-110, uarm_f_z=-10,
               thigh_n=-16, shin_n=-98, thigh_f=-142, shin_f=-154, foot_f=-56,
               root=(0.12, 0.0), drag=18), "hit"),
    ("过冲", P(spine=64, chest=60, neck=70, head=84, twist=-50, hip_twist=-20,
               uarm_n=-28, farm_n=-6, sword=36, uarm_n_z=38, farm_n_z=42, sword_z=46, sword_roll=80,
               uarm_f=-124, farm_f=-108, uarm_f_z=-10,
               thigh_n=-18, shin_n=-99, thigh_f=-140, shin_f=-152, foot_f=-52,
               root=(0.14, 0.0), drag=-10), "over"),
    ("收刀", LOW(root=(0.14, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 9 踏云二连（空中攻击 ×2）
# 全程前膝微提、后腿微屈，不站直、不摊手。
TAYUN = [
    ("一·蓄", P(spine=70, chest=62, neck=72, head=84, twist=-42,
                uarm_n=-118, farm_n=44, sword=146, sword_z=12,
                uarm_f=-62, farm_f=34, uarm_f_z=-10,
                thigh_n=-30, shin_n=-124, foot_n=-28, thigh_f=-78, shin_f=-140, foot_f=-36,
                root=(0.0, 0.9), flare=6), "pre"),
    ("一·爆发", P(spine=62, chest=54, neck=66, head=80, twist=46, hip_twist=16,
                  uarm_n=-34, farm_n=-40, sword=-52,
                  uarm_f=-120, farm_f=-100, uarm_f_z=-15,
                  thigh_n=-36, shin_n=-112, foot_n=-30, thigh_f=-104, shin_f=-142, foot_f=-50,
                  root=(0.06, 0.95), flare=18, drag=22), "hit"),
    ("二·拧", P(spine=66, chest=58, neck=70, head=82, twist=50, hip_twist=26,
                uarm_n=-84, farm_n=-96, sword=-165, uarm_n_z=-30, farm_n_z=-50, sword_z=-15,
                uarm_f=-70, farm_f=2,
                thigh_n=-34, shin_n=-124, foot_n=-30, thigh_f=-92, shin_f=-146, foot_f=-44,
                root=(0.10, 0.98), flare=14), "pre"),
    ("二·爆发", P(spine=72, chest=67, neck=76, head=84, twist=-45, hip_twist=-18,
                  uarm_n=-6, farm_n=-2, sword=3, uarm_n_z=8, farm_n_z=8, sword_z=10, sword_roll=80,
                  uarm_f=-122, farm_f=-104, uarm_f_z=-10,
                  thigh_n=-42, shin_n=-108, foot_n=-26, thigh_f=-100, shin_f=-140, foot_f=-48,
                  root=(0.16, 0.96), flare=18, drag=14), "hit"),
    ("落下", P(spine=78, chest=73, neck=80, head=84, twist=12,
               uarm_n=-86, farm_n=-60, sword=-48,
               uarm_f=-84, farm_f=-48,
               thigh_n=-52, shin_n=-106, foot_n=-22, thigh_f=-88, shin_f=-126, foot_f=-30,
               root=(0.20, 0.80), flare=28), "rest"),
]
TAYUN_GROUND = [False] * 5

# ---------------------------------------------------------------- 10 断岳（空中 下 + 攻击）
DUANYUE = [
    # 半空团身微侧、收腿，双手握在右肩前，刀斜藏在肩后上方
    ("悬停", P(spine=74, chest=66, neck=72, head=78, twist=-45, hip_twist=-15,
               uarm_n=-110, farm_n=58, sword=132, sword_z=10, grip2=0.15,
               thigh_n=-24, shin_n=-130, foot_n=-34, thigh_f=-58, shin_f=-150, foot_f=-44,
               root=(0.0, 1.25), flare=6), "pre"),
    # 身体斜前俯冲，刀从体后抡过大弧，斜着领在身前下方
    ("贯落", P(spine=48, chest=40, neck=50, head=68, twist=32, tilt=-6,
               uarm_n=-52, farm_n=-44, sword=-46, grip2=0.15,
               thigh_n=-60, shin_n=-140, foot_n=-60, thigh_f=-112, shin_f=-160, foot_f=-70,
               root=(0.20, 0.62), flare=34, drag=20), "hit"),
    # 单膝稳跪、上身压低前倾，刀 40° 斜插进身前地面，副手向后低位平衡
    ("落地", P(spine=52, chest=44, neck=56, head=76, twist=38, hip_twist=14,
               uarm_n=-40, farm_n=-34, sword=-40, stab=0.12,
               uarm_f=-130, farm_f=-112, uarm_f_z=-15,
               thigh_n=-8, shin_n=-96, thigh_f=-112, shin_f=-174, foot_f=-86,
               root=(0.45, 0.0), flare=10, drag=-16), "land"),
    ("抽身", LOW(spine=64, chest=58, neck=70, sword=-34, uarm_n=-70, farm_n=-46,
                 thigh_n=-24, shin_n=-104, thigh_f=-116, shin_f=-154, foot_f=-44,
                 root=(0.45, 0.0), flare=6), "rest"),
]
DUANYUE_GROUND = [False, False, True, True]


def _m(key, name, how, old, beats, timing, ground=True, free=()):
    """free = 这一招有意不守的规则（用户在逐招规格里点名要这么做的），检查时跳过并在图上注明。"""
    hit = [i for i, b in enumerate(beats) if b[2] in ("hit", "land")]
    return dict(key=key, name=name, how=how, old=old, beats=beats, hit=hit, timing=timing,
                ground=ground, free=tuple(free))


# timing 抄自设计稿（60fps）。
MOVES = [
    _m("duanshui", "1 断水", "攻击", "轻 1 · 瞬平斩", DUANSHUI, "前摇 4f｜判定 3f｜取消窗 14f｜顿帧 3f"),
    _m("nilin", "2 逆鳞", "断水后再按攻击", "轻 2 · 回身斜撩", NILIN, "前摇 3f｜判定 3f｜取消窗 14f｜顿帧 3f"),
    _m("zhezhu", "3 折竹", "逆鳞后再按攻击", "轻 3 · 踏步断劈", ZHEZHU, "前摇 6f｜判定 4f｜后摇 18f 可取消｜顿帧 5f"),
    _m("jinghong", "4 惊鸿", "上 + 攻击", "升挑斩", JINGHONG, "前摇 5f｜判定 4f｜空中衔接窗 10f｜顿帧 4f",
       ground=JINGHONG_GROUND),
    _m("chuanlin", "5 穿林", "下 + 攻击", "低身寸劲刺", CHUANLIN, "前摇 5f｜判定 4f 带前冲｜后摇 15f 可取消｜顿帧 5f"),
    _m("lueying", "7 掠影", "跑动中攻击", "居合掠斩", LUEYING, "前摇 4f｜判定 5f 带滑行｜顿帧 4f"),
    _m("huima", "8 回马", "影穿收尾 0.15 秒内攻击", "贴地快削", HUIMA, "前摇 3f｜判定 3f｜顿帧 3f",
       free=("shoulder",)),          # 规格点名“上身大幅反拧”：爆发时是胸口拧开，不是握刀肩顶前
    _m("tayun", "9 踏云二连", "空中攻击 ×2", "斜下斩 + 水平横抹", TAYUN,
       "每刀 前摇 4f｜判定 3f｜顿帧 3f｜命中滞空 0.12 秒", ground=TAYUN_GROUND),
    _m("duanyue", "10 断岳", "空中 下 + 攻击", "俯冲抡劈", DUANYUE,
       "悬停 5f｜下落全程判定｜落地 12f，第 6f 起可影穿", ground=DUANYUE_GROUND),
]
