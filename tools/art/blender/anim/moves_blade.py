"""主角刀谱的关键姿势 · 第三版（12-17，按用户 13:33Z 的手术单在第二版上返工）。

每一招只写几拍“极致姿势”：蓄势 → 爆发（判定那一拍）→ 过冲 → 收刀。中间不补匀速过渡帧。
角度约定见 planar_pose.py 和 moves_hero.py 文件头。

用户定的全局硬约束（pose_rules.py 逐拍自动检查）：
  1. 地面攻击的蓄势和爆发：骨盆下沉，脊柱前倾 20–35°（弓步、滑刺可以更低）+ 水平拧转 30–50°，
     出刀侧的肩顶在最前面，不把胸腹亮给敌人。重心以「穿林」爆发帧为标尺。
  2. 持刀手腕任何时候不高过额头。高势一律含胸压势、刀锋斜前 45°。
  3. 副手不许水平伸直当机翼、不许摊开。蓄势收在胸肋前，爆发低垂在后腰斜下方。
  4. 刀不许垂直贴在身体正前方。下劈落地帧刀和地面成 30–45° 斜角向外探。
第三版加的：
  5. 下盘不许全员一个弓步：轻 1 中步、轻 2 上步换成左脚在前并拧胯、轻 3 极限大弓步；
     掠影是跑动中的大步（后脚拖在身后）、回马是重心坐在后腿上前腿蹬直的刹步。
  6. 刀不许被身子挡住再从另一边冒出来（穿腰）。藏刀只能藏在肩后斜上方（10–11 点钟）或体侧外沿，
     握刀手和刀身走向要看得清。
  7. 手臂伸直时刀顺着手臂的线走，不拗腕；过冲顺着斩击方向甩透并带肩，不半途僵住、不反甩回脸上。
每拍的第三项是它算哪一类：pre 蓄势 / hit 爆发 / over 过冲 / rest 收刀或衔接 / land 下劈落地 /
fall 空中下坠（刀还藏着）。
姿势里的 support="f" = 这一拍左腿（远侧）是支撑腿；lift=True = 另一只脚有意离地；
carry=True = 刀有意贴在近侧腰边和身子重叠（用户点名的藏刀法）。

这里是“0 死裸影就有”的 9 招；裂碑、完美弹反、绝影斩、一闪随缝壳解锁，之后再加。
"""
from __future__ import annotations

from moves_hero import READY


def P(**kw):
    """在待战姿势上改几个关节。和 moves_hero.P 的差别：手掌不写死，默认顺着前臂走。
    （READY 里手掌是固定的 -56°，前臂抬起来以后手掌还耷拉着，看着就是“拗着腕拎刀环”。）"""
    d = dict(READY)
    d.pop("hand_n", None)
    d.update(kw)
    return d


# 副手两种固定摆法：蓄势收在腰肋前；爆发、过冲低垂在后腰斜下方
OFF_GUARD = dict(uarm_f=-100, farm_f=-45, uarm_f_z=-8)
OFF_LOW = dict(uarm_f=-120, farm_f=-104, uarm_f_z=-15)


def LOW(**kw):
    """收刀：低重心收势，膝还弯着、身子还压着，刀垂在身前。不弹回立正。"""
    d = P(spine=70, chest=64, neck=74, head=84, twist=24,
          uarm_n=-88, farm_n=-58, sword=-38,
          uarm_f=-82, farm_f=-34, uarm_f_z=-8,
          thigh_n=-38, shin_n=-110, thigh_f=-112, shin_f=-144, foot_f=-24)
    d.update(kw)
    return d


# ---------------------------------------------------------------- 1 断水（轻 1 · 瞬平斩）
# 中步快斩：步幅只有折竹的一半，试探性的一刀。
DUANSHUI = [
    # 两脚贴地前后微蹲；右臂往后带、右手贴在右胯后沿，刀拖在身后斜下（拖刀），左手低收在腰肋前
    ("蓄势", P(spine=70, chest=64, neck=74, head=84, twist=-42, hip_twist=-14,
               uarm_n=-134, farm_n=-116, sword=-152, sword_z=8,
               thigh_n=-46, shin_n=-114, thigh_f=-104, shin_f=-136, foot_f=-16,
               root=(-0.04, 0.0), drag=-6, **OFF_GUARD), "pre"),
    # 拧腰平斜掠出：右肩顶前，手臂和刀一条线；步子不大
    ("爆发", P(spine=66, chest=60, neck=70, head=83, twist=42, hip_twist=16,
               uarm_n=-12, farm_n=-9, sword=-7, sword_roll=70,
               thigh_n=-48, shin_n=-112, thigh_f=-110, shin_f=-132, foot_f=-22,
               root=(0.20, 0.0), drag=24, **OFF_LOW), "hit"),
    # 顺着刀走：刀扫过中线往左前甩出去（背离镜头，所以看着变短），右肩跟着卷过去
    ("过冲", P(spine=63, chest=56, neck=68, head=82, twist=50, hip_twist=24,
               uarm_n=-22, farm_n=-18, sword=-16, uarm_n_z=-32, farm_n_z=-50, sword_z=-58, sword_roll=70,
               thigh_n=-46, shin_n=-112, thigh_f=-111, shin_f=-134, foot_f=-24,
               root=(0.23, 0.0), drag=-10, **OFF_LOW), "over"),
    ("收刀", LOW(thigh_n=-52, shin_n=-110, thigh_f=-104, shin_f=-134, foot_f=-16,
                 root=(0.23, 0.0), drag=4), "rest"),
]

# ---------------------------------------------------------------- 2 逆鳞（轻 2 · 回身斜撩）
# 上步换前脚：左脚（远侧）迈到前面，胯往左拧、肩往右送，身子是拧着的。
NILIN_PRE = P(spine=62, chest=54, neck=66, head=82, twist=46, hip_twist=-18, support="f",
              uarm_n=-74, farm_n=-58, sword=-46, uarm_n_z=-10, farm_n_z=-14, sword_z=-8,
              uarm_f=-88, farm_f=-22, uarm_f_z=-8,
              thigh_f=-36, shin_f=-112, thigh_n=-70, shin_n=-158, foot_n=-50,
              root=(0.0, 0.0), drag=-10)
NILIN = [
    # 承接断水的低位：左脚上步落在右脚前，右膝跟到左腿后面（拧步），沉胯含胸，刀尖垂在身前
    ("蓄势", NILIN_PRE, "pre"),
    # 手臂和刀连成一条斜线由低往上撩，腕到额前硬刹；两脚一前一后收得很窄，右脚跟提起，胯拧着
    ("爆发", P(spine=66, chest=61, neck=70, head=84, twist=38, hip_twist=-26, support="f",
               uarm_n=22, farm_n=27, sword=33,
               thigh_f=-30, shin_f=-112, thigh_n=-66, shin_n=-162, foot_n=-50,
               root=(0.30, 0.0), drag=16, flare=6, **OFF_LOW), "hit"),
    # 顺着撩的弧线带过右肩：收腕，手落到右肩侧后，刀甩到肩后斜上方，胸口顺势转开
    ("过冲", P(spine=69, chest=64, neck=72, head=84, twist=-28, hip_twist=-16, support="f",
               uarm_n=-140, farm_n=126, sword=150, uarm_n_z=8, sword_z=14,
               thigh_f=-32, shin_f=-110, thigh_n=-68, shin_n=-160, foot_n=-50,
               root=(0.33, 0.0), drag=-8, flare=10, **OFF_LOW), "over"),
    ("收刀", LOW(support="f", thigh_f=-42, shin_f=-110, thigh_n=-74, shin_n=-154, foot_n=-48,
                 foot_f=0, root=(0.33, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 3 折竹（轻 3 · 踏步断劈）
ZHEZHU = [
    # 屈膝侧身，两肘收紧护胸，双手握在右肩前，刀抬到右肩后上方斜压（刀尖指 10–11 点钟）；
    # 右脚收在身下准备踏出去
    ("蓄势", P(spine=70, chest=64, neck=73, head=84, twist=-46, hip_twist=-18, support="f",
               uarm_n=-102, farm_n=96, sword=136, sword_z=10, grip2=0.15,
               thigh_f=-48, shin_f=-116, thigh_n=-80, shin_n=-140, foot_n=-44,
               root=(-0.04, 0.0), drag=-8), "pre"),
    # 右脚重踏成极限大弓步、后腿蹬直，腰背折下去，刀近乎贴地斩断（第二版原样保留）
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
JINGHONG = [
    # 深蹲压低、上身前倾，右手贴右胯，刀尖低垂在身前（挑是从低处把刀尖挑上去）
    ("蓄势", P(spine=58, chest=50, neck=64, head=82, twist=-40, hip_twist=-12,
               uarm_n=-128, farm_n=-62, sword=-28, sword_z=6,
               thigh_n=-22, shin_n=-124, thigh_f=-42, shin_f=-140, foot_f=-50,
               root=(0.0, 0.0), **OFF_GUARD), "pre"),
    # 箭矢形：整个人前倾 35° 斜着往上冲，前膝高提、后腿往后拉直；
    # 屈肘贴身把刀往斜上挑，前臂和刀一条线，手腕到额前即止
    ("爆发", P(spine=57, chest=53, neck=62, head=80, twist=36, hip_twist=10,
               uarm_n=-28, farm_n=50, sword=58,
               thigh_n=-4, shin_n=-104, foot_n=-34, thigh_f=-128, shin_f=-142, foot_f=-72,
               root=(0.38, 0.50), drag=24, **OFF_LOW), "hit"),
    # 顺势拧腰收刀：刀带过右肩，前膝还提着，后腿开始收
    ("过冲", P(spine=64, chest=60, neck=68, head=82, twist=-36,
               uarm_n=-146, farm_n=96, sword=124, sword_z=12,
               thigh_n=-18, shin_n=-114, foot_n=-32, thigh_f=-112, shin_f=-146, foot_f=-60,
               root=(0.56, 0.82), drag=-6, flare=10, **OFF_LOW), "over"),
    # 紧凑微蜷的空中待战：刀收在右肩后，左手贴胸，前膝微提、后腿微屈
    ("接空中", P(spine=72, chest=65, neck=74, head=84, twist=-32,
                uarm_n=-124, farm_n=58, sword=148, sword_z=12,
                uarm_f=-106, farm_f=46, uarm_f_z=-8,
                thigh_n=-40, shin_n=-118, foot_n=-28, thigh_f=-84, shin_f=-132, foot_f=-36,
                root=(0.66, 0.92), flare=8), "rest"),
]
JINGHONG_GROUND = [True, False, False, False]

# ---------------------------------------------------------------- 5 穿林（下 + 攻击 · 低身寸劲刺）
CHUANLIN = [
    # 极低蹲伏、重心坐后：右肘猛往后顶，刀柄和半截刀身拉到右腰后侧，刀尖只露出半截指着前面
    ("蓄势", P(spine=52, chest=44, neck=58, head=80, twist=-50, hip_twist=-22, carry=True,
               uarm_n=-172, farm_n=-78, sword=-3, uarm_n_z=6,
               uarm_f=-70, farm_f=-14, uarm_f_z=-12,
               thigh_n=-22, shin_n=-118, thigh_f=-72, shin_f=-152, foot_f=-46,
               root=(-0.16, 0.0), drag=-12), "pre"),
    # 第二版的低伏利箭弓步平刺原样保留（全套地面动作的标尺）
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

# ---------------------------------------------------------------- 7 掠影（跑动攻击 · 居合斜掠斩）
# 反手：刀从左胯前的低位往右上斜着掠出去，过了中线再顺惯性甩到身体右后下方。
LUEYING = [
    # 跑着前倾压低，右肩领前，右手横过身前按在左胯前，刀尖斜垂在身前低位
    ("跑中", P(spine=56, chest=48, neck=62, head=80, twist=44, hip_twist=10, lift=True,
               uarm_n=-72, farm_n=-44, sword=-38, uarm_n_z=-22, farm_n_z=-34, sword_z=-12,
               uarm_f=-92, farm_f=-20, uarm_f_z=-6,
               thigh_n=-40, shin_n=-112, thigh_f=-116, shin_f=-176, foot_f=-80,
               root=(0.0, 0.0), drag=26), "pre"),
    # 刀已经斜着掠过身前中线：手臂和刀一条线往前上方甩出去（朝镜头这边，略短）；
    # 左脚大步在前、右脚拖在身后
    ("爆发", P(spine=50, chest=43, neck=56, head=78, twist=36, hip_twist=-12, support="f",
               uarm_n=10, farm_n=14, sword=20, uarm_n_z=14, farm_n_z=20, sword_z=30, sword_roll=70,
               thigh_f=-28, shin_f=-100, thigh_n=-150, shin_n=-162, foot_n=-76,
               root=(0.70, 0.0), drag=44, **OFF_LOW), "hit"),
    # 顺惯性甩透：刀甩到身体右后下方，胸口整个转开，脚底滑着收
    ("过冲", P(spine=58, chest=52, neck=64, head=82, twist=-46, hip_twist=-22, support="f",
               uarm_n=-146, farm_n=-152, sword=-156, uarm_n_z=20, farm_n_z=22, sword_z=24,
               thigh_f=-24, shin_f=-102, thigh_n=-146, shin_n=-164, foot_n=-70,
               root=(0.98, 0.0), drag=-10, **OFF_LOW), "over"),
    ("滑步收势", LOW(support="f", spine=66, chest=60, twist=-16, uarm_n=-82, farm_n=-52, sword=-36,
                    thigh_f=-40, shin_f=-106, thigh_n=-122, shin_n=-148, foot_n=-40, foot_f=0,
                    root=(1.14, 0.0)), "rest"),
]

# ---------------------------------------------------------------- 8 回马（滑步反击 · 反手快削）
# 刹步：重心坐在弯着的后腿（左）上，前腿（右）蹬直当刹车。和穿林的弓步正好反过来。
HUIMA = [
    # 滑步刹住：胯横过来朝着镜头、两膝外撑（前腿蹬直当刹车，后腿屈膝坐住），
    # 后背转向敌人，右手横到左胸前，刀斜前 45° 提在身前
    ("刹住", P(spine=64, chest=57, neck=68, head=82, twist=40, hip_twist=-30, support="f",
               uarm_n=-50, farm_n=14, sword=46, uarm_n_z=-25, farm_n_z=-30, sword_z=-6,
               uarm_f=-92, farm_f=-24, uarm_f_z=-6,
               thigh_f=-158, shin_f=-96, foot_f=0, thigh_n=-36, shin_n=-62,
               root=(0.0, 0.0), drag=-24, flare=8), "pre"),
    # 上身大幅反拧，单臂甩直往身前斜下方反手横抽：手臂和刀拉成一条长线，探出身子外沿
    ("爆发", P(spine=60, chest=54, neck=66, head=82, twist=-42, hip_twist=-30, support="f",
               uarm_n=-18, farm_n=-17, sword=-15, uarm_n_z=10, farm_n_z=12, sword_z=14, sword_roll=70,
               uarm_f=-118, farm_f=-100, uarm_f_z=-10,
               thigh_f=-162, shin_f=-98, foot_f=0, thigh_n=-34, shin_n=-58,
               root=(0.10, 0.0), drag=18), "hit"),
    # 甩到另一侧：刀抽过去指向身后斜下（朝镜头这边），探出后背外沿，胸口整个转开
    ("过冲", P(spine=64, chest=60, neck=70, head=84, twist=-50, hip_twist=-34, support="f",
               uarm_n=-140, farm_n=-148, sword=-153, uarm_n_z=26, farm_n_z=28, sword_z=30, sword_roll=70,
               uarm_f=-112, farm_f=-96, uarm_f_z=-10,
               thigh_f=-160, shin_f=-98, foot_f=0, thigh_n=-36, shin_n=-60,
               root=(0.12, 0.0), drag=-10), "over"),
    ("收刀", LOW(root=(0.12, 0.0), thigh_n=-44, shin_n=-104, thigh_f=-104, shin_f=-140), "rest"),
]

# ---------------------------------------------------------------- 9 踏云二连（空中攻击 ×2）
# 全程前膝微提、后腿微屈，不站直、不摊手。
TAYUN = [
    # 刀收在右肩后斜上方，左手贴胸收紧
    ("一·蓄", P(spine=68, chest=60, neck=72, head=84, twist=-42,
                uarm_n=-124, farm_n=58, sword=142, sword_z=12,
                uarm_f=-106, farm_f=46, uarm_f_z=-8,
                thigh_n=-26, shin_n=-122, foot_n=-28, thigh_f=-66, shin_f=-142, foot_f=-36,
                root=(0.0, 0.9), flare=6), "pre"),
    ("一·爆发", P(spine=64, chest=56, neck=68, head=80, twist=46, hip_twist=16,
                  uarm_n=-40, farm_n=-44, sword=-48,
                  thigh_n=-28, shin_n=-118, foot_n=-30, thigh_f=-72, shin_f=-146, foot_f=-50,
                  root=(0.06, 0.95), flare=18, drag=22, **OFF_LOW), "hit"),
    # 借第一刀的势拧过去：后背转向镜头，右手收到左肩前，刀斜垂在身前（不藏到身后）
    ("二·拧", P(spine=62, chest=54, neck=68, head=82, twist=50, hip_twist=22,
                uarm_n=-40, farm_n=40, sword=-58, uarm_n_z=-24, farm_n_z=-34, sword_z=-10,
                uarm_f=-90, farm_f=30, uarm_f_z=-6,
                thigh_n=-34, shin_n=-124, foot_n=-30, thigh_f=-92, shin_f=-146, foot_f=-44,
                root=(0.10, 0.98), flare=14), "pre"),
    # 躯干前倾压低，头埋在出刀肩后，手臂甩直横抹出去
    ("二·爆发", P(spine=52, chest=46, neck=56, head=72, twist=42, hip_twist=14,
                  uarm_n=-4, farm_n=-2, sword=0, uarm_n_z=10, farm_n_z=12, sword_z=16, sword_roll=70,
                  thigh_n=-44, shin_n=-112, foot_n=-28, thigh_f=-120, shin_f=-152, foot_f=-60,
                  root=(0.16, 0.96), flare=18, drag=14, **OFF_LOW), "hit"),
    ("落下", P(spine=78, chest=73, neck=80, head=84, twist=12,
               uarm_n=-86, farm_n=-60, sword=-48,
               uarm_f=-84, farm_f=-48,
               thigh_n=-52, shin_n=-106, foot_n=-22, thigh_f=-88, shin_f=-126, foot_f=-30,
               root=(0.20, 0.80), flare=28), "rest"),
]
TAYUN_GROUND = [False] * 5

# ---------------------------------------------------------------- 10 断岳（空中 下 + 攻击）
DUANYUE = [
    # 像猛禽俯冲前收翼：前倾收身，前膝高提、后腿往后拉，双手握在右肩前，刀斜藏在肩后上方
    ("悬停", P(spine=62, chest=55, neck=64, head=76, twist=-42, hip_twist=-14,
               uarm_n=-100, farm_n=92, sword=134, sword_z=10, grip2=0.15,
               thigh_n=-12, shin_n=-112, foot_n=-36, thigh_f=-116, shin_f=-152, foot_f=-60,
               root=(0.0, 1.25), flare=6), "pre"),
    # 贯落：身体斜前俯冲，刀全程还藏在肩后，被下坠的风压得更贴着背
    ("贯落", P(spine=40, chest=32, neck=42, head=62, twist=-36, tilt=-4,
               uarm_n=-128, farm_n=124, sword=158, sword_z=8, grip2=0.15,
               thigh_n=-58, shin_n=-132, foot_n=-60, thigh_f=-128, shin_f=-164, foot_f=-76,
               root=(0.20, 0.62), flare=34, drag=20), "fall"),
    # 落地这一帧才把刀由后向前抡过头顶劈下来：单膝稳跪，刀 40° 斜插进身前地面，副手向后低位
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
    _m("lueying", "7 掠影", "跑动中攻击", "居合斜掠斩", LUEYING, "前摇 4f｜判定 5f 带滑行｜顿帧 4f"),
    _m("huima", "8 回马", "影穿收尾 0.15 秒内攻击", "反手快削", HUIMA, "前摇 3f｜判定 3f｜顿帧 3f",
       free=("shoulder",)),          # 规格点名“上身大幅反向拧腰”：爆发时是胸口拧开，不是握刀肩顶前
    _m("tayun", "9 踏云二连", "空中攻击 ×2", "斜下斩 + 水平横抹", TAYUN,
       "每刀 前摇 4f｜判定 3f｜顿帧 3f｜命中滞空 0.12 秒", ground=TAYUN_GROUND),
    _m("duanyue", "10 断岳", "空中 下 + 攻击", "俯冲抡劈", DUANYUE,
       "悬停 5f｜落地那一帧抡劈判定｜落地 12f，第 6f 起可影穿", ground=DUANYUE_GROUND),
]
