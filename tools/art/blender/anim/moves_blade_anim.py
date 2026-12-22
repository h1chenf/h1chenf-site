"""主角刀谱的九招做成游戏里的逐帧动作（12-17 第七版关键姿势验收后“开始制作”；12-18 补过程图、重排节奏）。

关键姿势在 moves_blade.py（每招 4–5 拍），这里只定“游戏里怎么放”：
  - 每一帧停几个 tick（1 tick = 1/60 秒）；
  - 12-18 用户试玩后说“动作交代的不够清楚”，要做到“不靠刀光也能看得懂”。所以每招在关键姿势之间补了过程图：
      预备   从待战姿势走向蓄势的半路（只在从站着 / 走着起手时放，连段接过来的从蓄势放起）；
      半路   蓄势 → 爆发之间 1–2 张：身子先转、手臂领着、刀落在后面（刀的方向还指着它来的地方），
             刀走过的路靠这几张交代：大弧（断水、折竹、掠影、踏云）补两张，短弧和刺补一张；
             回马、踏云第二刀是横着绕身子扫的，半路那张刀朝镜头（画面里变短），不从头顶或脚下绕；
      断岳   落地那一下先放一张“抡”（刀从肩后经过身前上方抡下来），再放刀插进地里的落地帧（锁版的关键姿势没动）。
    过程图照样守硬约束（手腕不过额、刀不竖、不怼脸、不穿腰），anim_sheet.py 逐帧查；
  - 姿势停得比 12-17 久：蓄势 5–8 tick、爆发（判定）5–6、过冲 6–8；整招比 12-17 长约四到六成，
    收招（过冲之后）可以被走、跳、影穿打断，见 player.gd；
  - 位移不画在图里：每一帧的身子都烘在格子原点上，往前（往后）挪多少写在 adv（米）里，游戏按它推节点；
    补的过程图位移在两拍之间，所以一大步自然分到几帧里走；
  - 空中的帧按“最低的脚尖贴着节点”烘（和原来的起跳 / 下落帧同一个约定），上下位移归游戏的物理管；
  - 刀光（加 --fx 才烘）：爆发帧一道（形态见 moves_blade 每招的 fx），过冲帧留一道暗一档的余光。

每个动作：
  frames   逐帧姿势          labels  每帧的名字（player.gd 按名字找帧，不按序号）
  kinds    pre / hit / over / mid / rest / fall / land（mid = 补的过程图）
  ticks    每帧停几个 tick（最后一帧是“至少停这么久”，空中的收尾帧由游戏按物理接管）
  ground   每帧脚是否踩地    fx      {帧号: (刀光规格, 取自哪一帧的姿势, 亮度档 0 = 原样 / 1 = 暗一档)}
  events   hit = 判定开始的那一帧；slash = 带刀光的帧；flash = 引线绷亮的帧
"""
from __future__ import annotations

from planar_pose import full_pose

import moves_blade as MB
from moves_hero import READY

TICK_HZ = 60
BEATS = {m["key"]: m for m in MB.MOVES}
_SWITCH = ("support", "lift", "carry", "back")


def blend(a: dict, b: dict, t: float) -> dict:
    """两张关键姿势之间补一张。角度走最短的那边；支撑腿这类开关过半再换；stab（刀扎进地里）不带过来。"""
    fa, fb = full_pose(a), full_pose(b)
    out = {}
    for k in set(fa) | set(fb):
        if k == "stab":
            continue
        va, vb = fa.get(k), fb.get(k)
        if k in _SWITCH or isinstance(va, (str, bool)) or isinstance(vb, (str, bool)):
            v = va if t < 0.5 else vb
            if v is not None:
                out[k] = v
        elif isinstance(va, tuple) or isinstance(vb, tuple):
            va = va or (0.0, 0.0)
            vb = vb or (0.0, 0.0)
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
        else:
            va = 0.0 if va is None else va
            vb = 0.0 if vb is None else vb
            d = (vb - va + 180.0) % 360.0 - 180.0
            out[k] = va + d * t
    return out


def _beat(key: str, name: str):
    if name == "待战":                  # 站着 / 走着的待战姿势（游戏里 idle 那一张），给“预备”起头用
        return READY, "rest", True
    m = BEATS[key]
    for i, b in enumerate(m["beats"]):
        if b[0] == name:
            g = m["ground"][i] if isinstance(m["ground"], (list, tuple)) else m["ground"]
            return b[1], b[2], g
    raise KeyError(f"{key} 没有「{name}」这一拍")


def _anim(key: str, rows: list, extra: dict | None = None) -> dict:
    """rows: [(这一帧的名字, 姿势来源, tick 数)]。
    姿势来源：拍名；或 (拍名A, 拍名B, t) = 两拍之间补一张，后面可以再跟 {改几个关节}（角度走最短那边不对的时候手写）；
    或 (拍名, {改几个关节}) = 同一拍的小变化。"""
    m = BEATS[key]
    frames, labels, kinds, ticks, ground, fx = [], [], [], [], [], {}
    hit_at = {}
    for i, (label, src, n) in enumerate(rows):
        if isinstance(src, str):
            pose, kind, g = _beat(key, src)
            pose = dict(pose)
            if src in m["fx"]:
                fx[i] = (m["fx"][src], i, 0)
                hit_at[src] = i
        elif len(src) >= 3:
            pa, _, ga = _beat(key, src[0])
            pb, _, gb = _beat(key, src[1])
            pose, kind, g = blend(pa, pb, src[2]), "mid", (ga if src[2] < 0.5 else gb)
            if len(src) == 4:
                pose.update(src[3])
        else:
            pa, kind, g = _beat(key, src[0])
            pose = dict(pa)
            pose.update(src[1])
        frames.append(pose); labels.append(label); kinds.append(kind); ticks.append(n); ground.append(bool(g))
    # 余光：爆发的下一帧留同一道刀光，暗一档
    for src, i in hit_at.items():
        if i + 1 < len(rows) and kinds[i + 1] in ("over", "mid", "rest") and (i + 1) not in fx:
            fx[i + 1] = (m["fx"][src], i, 1)
    hits = [i for i, k in enumerate(kinds) if k in ("hit", "land")]
    a = dict(key=key, name=m["name"], frames=frames, labels=labels, kinds=kinds, ticks=ticks, ground=ground, fx=fx,
             loop=False, events={"hit": hits, "flash": hits, "slash": sorted(fx)})
    if extra:
        a.update(extra)
    return a


# 12-18 的节奏（12-17 的 tick 数抄自设计稿的 60fps 帧数表，蓄势 3–6、爆发 3–4，几张图的精灵放着太快看不清）。
# 写法：(帧名, 姿势来源, tick 数)；姿势来源见 _anim。补的过程图里手写的关节是“刀落在手后面”那几处，
# 以及按最短角度补会从背后 / 脚下 / 头顶绕错路的地方。
ANIMS = {
    # 中步拖刀平斩：刀从身后低处贴着胯走到身前。起：胯和胸先转过来，手还在胯后，刀平拖在身后；过：手臂甩到身前下方，刀斜着跟上来
    "duanshui": _anim("duanshui", [
        ("预备", ("待战", "蓄势", 0.5), 3),
        ("蓄势", "蓄势", 5),
        ("挥·起", ("蓄势", "爆发", 0.3, {"twist": -20, "hip_twist": 6, "uarm_n": -112, "farm_n": -98,
                                          "sword": -168, "sword_z": 6, "sword_roll": 20}), 2),
        ("挥·过", ("蓄势", "爆发", 0.7, {"sword": -50}), 2),
        ("爆发", "爆发", 5), ("过冲", "过冲", 7),
        ("回收", ("过冲", "收刀", 0.55), 5), ("收刀", "收刀", 6)]),
    # 回身斜撩：手臂领着往上走，刀尖还垂在后面
    # 回收：刀从肩后经身前劈回低位（按最短角度补会从背后垂下去绕回来，像拖了条尾巴，所以手写手臂和刀）
    "nilin": _anim("nilin", [
        ("蓄势", "蓄势", 5),
        ("撩", ("蓄势", "爆发", 0.5, {"sword": -28}), 3),
        ("爆发", "爆发", 5), ("过冲", "过冲", 7),
        ("回收", ("过冲", "收刀", 0.55, {"uarm_n": -62, "farm_n": -22, "hand_n": -8, "sword": 8,
                                         "uarm_n_z": 4, "farm_n_z": 4, "hand_n_z": 4, "sword_z": 6}), 5),
        ("收刀", "收刀", 6)]),
    # 踏步断劈（锁版：蓄势、爆发、过冲没动，只在中间补两张）。起：左腿在后屈膝蹬着、右腿往前迈出去还没落地，刀从肩后抡过来到身前上方（斜 40°，不竖、不举高）；
    # 落：脚踏下去，刀平着劈到身前
    "zhezhu": _anim("zhezhu", [
        ("蓄势", "蓄势", 8),
        ("劈·起", ("蓄势", "爆发", 0.5, {"support": "f", "lift": True, "spine": 62, "chest": 54, "uarm_n": -82, "farm_n": 8,
                                          "sword": 40, "thigh_f": -98, "shin_f": -146, "thigh_n": -30, "shin_n": -98}), 3),
        ("劈·落", ("蓄势", "爆发", 0.8), 2),
        ("爆发", "爆发", 6), ("过冲", "过冲", 8),
        ("回收", ("过冲", "收刀", 0.55), 6), ("收刀", "收刀", 7)]),
    # 升挑：蹬起来的半路，手臂往上领，刀尖还垂着。过冲 + 接空中之后交还给普通的滞空 / 下落
    "jinghong": _anim("jinghong", [
        ("预备", ("待战", "蓄势", 0.5), 3),
        ("蓄势", "蓄势", 5),
        ("挑", ("蓄势", "爆发", 0.4, {"sword": -30}), 3),
        ("爆发", "爆发", 5), ("过冲", "过冲", 6), ("接空中", "接空中", 6)]),
    # 低身寸劲刺：出：前脚已经扑出去、人压低，手还拽在胯边，刀尖平指前面（刺之前最后一下蓄）
    "chuanlin": _anim("chuanlin", [
        ("预备", ("待战", "蓄势", 0.5), 3),
        ("蓄势", "蓄势", 6),
        ("刺·出", ("蓄势", "爆发", 0.4), 3),
        ("爆发", "爆发", 5), ("过冲", "过冲", 7),
        ("回收", ("过冲", "收刀", 0.55), 5), ("收刀", "收刀", 6)]),
    # 居合斜掠斩（跑着起手，没有预备）：起：刀从肩后抡到身前上方；过：刀平着掠到身前，手臂往下压
    "lueying": _anim("lueying", [
        ("跑中", "跑中", 6),
        ("掠·起", ("跑中", "爆发", 0.5, {"sword": 40, "farm_n": 8}), 2),
        ("掠·过", ("跑中", "爆发", 0.8), 2),
        ("爆发", "爆发", 6), ("过冲", "过冲", 7),
        ("回收", ("过冲", "滑步收势", 0.55), 4), ("滑步收势", "滑步收势", 6)]),
    # 反手快削：回身：眼睛和胯先转过去（头已经回看身后、重心已经压到右腿上，下盘和爆发一样低），胸口转到一半，
    # 手臂和刀绕着身子横过来，刀朝镜头（画面里变短）；不从头顶抡，也不站直。
    # 最后一帧起主角转过身来面对敌人（游戏里翻朝向，图还是朝右画的）
    "huima": _anim("huima", [
        ("刹住", "刹住", 5),
        ("回身", ("刹住", "爆发", 0.5, {"spine": 84, "chest": 88, "neck": 90, "head": 92, "head_yaw": -50, "twist": -10,
                                         "hip_twist": -55, "support": "n", "back": True,
                                         "thigh_n": -160, "shin_n": -70, "foot_n": 180, "thigh_f": -40, "shin_f": -46, "foot_f": 0,
                                         "uarm_n": 172, "uarm_n_z": 55, "farm_n": 174, "farm_n_z": 62,
                                         "sword": 176, "sword_z": 66, "sword_roll": 70}), 3),
        ("爆发", "爆发", 5), ("过冲", "过冲", 6), ("收刀", "收刀", 8)],
        {"turn_at": 4}),
    # 空中两刀。第一刀从肩后经身前上方斜劈下来（最短角度会往背后绕，所以手写）；第二刀是横抹，半路那张刀朝镜头。
    # 第一刀之后“一·收”里再按 = 第二刀；不按就落下。
    "tayun": _anim("tayun", [
        ("一·蓄", "一·蓄", 5),
        ("一·挥", ("一·蓄", "一·爆发", 0.5, {"sword": 40, "farm_n": 6}), 2),
        ("一·爆发", "一·爆发", 4),
        ("一·收", ("一·爆发", "落下", 0.45), 10),
        ("二·拧", "二·拧", 4),
        ("二·挥", ("二·拧", "二·爆发", 0.5, {"uarm_n": -60, "uarm_n_z": 30, "farm_n": 0, "farm_n_z": 40,
                                            "sword": 155, "sword_z": 55}), 2),
        ("二·爆发", "二·爆发", 4),
        ("二·收", ("二·爆发", "落下", 0.45), 5),
        ("落下", "落下", 4)]),
    # 俯冲抡劈（锁版：悬停、贯落、落地、抽身没动）。贯落那两帧来回放直到落地；落地先放一张“抡”
    # （刀从肩后经过身前上方抡下来，最短角度会往背后绕，所以手写），再放刀插进地里那一帧（判定在这一帧）
    "duanyue": _anim("duanyue", [
        ("悬停", "悬停", 6),
        ("贯落", "贯落", 5),
        ("贯落·二", ("贯落", {"flare": 44, "drag": 12}), 5),
        ("抡", ("贯落", "落地", 0.55, {"uarm_n": -80, "farm_n": 14, "sword": 40}), 3),
        ("落地", "落地", 6), ("抽身", "抽身", 6)]),
}

# 12-18 补的过程图（anim_sheet.py 在图上标“新补”；其余是 12-17 的帧，回收、一·收、二·收是 12-17 就补过的过渡）
ADDED_12_18 = {
    "duanshui": ["预备", "挥·起", "挥·过"], "nilin": ["撩"], "zhezhu": ["劈·起", "劈·落"],
    "jinghong": ["预备", "挑"], "chuanlin": ["预备", "刺·出"], "lueying": ["掠·起", "掠·过"],
    "huima": ["回身"], "tayun": ["一·挥", "二·挥"], "duanyue": ["抡"],
}
