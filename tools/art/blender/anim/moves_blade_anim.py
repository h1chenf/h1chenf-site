"""主角刀谱的九招做成游戏里的逐帧动作（12-17，第七版关键姿势验收后“开始制作”）。

关键姿势在 moves_blade.py（每招 4–5 拍），这里只定“游戏里怎么放”：
  - 每一拍停几个 tick（1 tick = 1/60 秒，按设计稿的 60fps 帧数表）；
  - 蓄势 → 爆发之间不补匀速过渡帧（极致姿势 + 陡峭曲线）；只在过冲 → 收刀之间补一张过渡，收招才不跳；
  - 位移不画在图里：每一帧的身子都烘在格子原点上，往前（往后）挪多少写在 adv（米）里，
    游戏按它推主角节点，前几个 tick 走掉大半（陡峭曲线）；
  - 空中的帧按“最低的脚尖贴着节点”烘（和原来的起跳 / 下落帧同一个约定），上下位移归游戏的物理管；
  - 刀光：爆发帧一道（形态见 moves_blade 每招的 fx），过冲帧留一道暗一档的余光（留在原地，不跟着人走）。

每个动作：
  frames   逐帧姿势          labels  每帧的名字        kinds  pre / hit / over / mid / rest / fall / land
  ticks    每帧停几个 tick（最后一帧是“至少停这么久”，空中的收尾帧由游戏按物理接管）
  ground   每帧脚是否踩地    fx      {帧号: (刀光规格, 取自哪一帧的姿势, 亮度档 0 = 原样 / 1 = 暗一档)}
  events   hit = 判定开始的那一帧；slash = 带刀光的帧；flash = 引线绷亮的帧
"""
from __future__ import annotations

from planar_pose import full_pose

import moves_blade as MB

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


# 每招的 tick 数抄自设计稿（moves_blade.MOVES 的 timing），没写的收招长度是我定的。
ANIMS = {
    # 前摇 4f｜判定 3f｜取消窗 14f
    "duanshui": _anim("duanshui", [("蓄势", "蓄势", 4), ("爆发", "爆发", 3), ("过冲", "过冲", 5),
                                    ("回收", ("过冲", "收刀", 0.55), 4), ("收刀", "收刀", 5)]),
    # 前摇 3f｜判定 3f｜取消窗 14f
    # 回收：刀从肩后经身前劈回低位（按最短角度补会从背后垂下去绕回来，像拖了条尾巴，所以手写手臂和刀）
    "nilin": _anim("nilin", [("蓄势", "蓄势", 3), ("爆发", "爆发", 3), ("过冲", "过冲", 5),
                              ("回收", ("过冲", "收刀", 0.55, {"uarm_n": -62, "farm_n": -22, "hand_n": -8, "sword": 8,
                                                               "uarm_n_z": 4, "farm_n_z": 4, "hand_n_z": 4, "sword_z": 6}), 4),
                              ("收刀", "收刀", 5)]),
    # 前摇 6f｜判定 4f｜后摇 18f
    "zhezhu": _anim("zhezhu", [("蓄势", "蓄势", 6), ("爆发", "爆发", 4), ("过冲", "过冲", 7),
                                ("回收", ("过冲", "收刀", 0.55), 5), ("收刀", "收刀", 6)]),
    # 前摇 5f｜判定 4f｜空中衔接窗 10f（过冲 5 + 接空中 5，之后交还给普通的滞空 / 下落）
    "jinghong": _anim("jinghong", [("蓄势", "蓄势", 5), ("爆发", "爆发", 4), ("过冲", "过冲", 5), ("接空中", "接空中", 5)]),
    # 前摇 5f｜判定 4f 带前冲｜后摇 15f
    "chuanlin": _anim("chuanlin", [("蓄势", "蓄势", 5), ("爆发", "爆发", 4), ("过冲", "过冲", 5),
                                    ("回收", ("过冲", "收刀", 0.55), 4), ("收刀", "收刀", 6)]),
    # 前摇 4f｜判定 5f 带滑行；收招 14f（我定的）
    "lueying": _anim("lueying", [("跑中", "跑中", 4), ("爆发", "爆发", 5), ("过冲", "过冲", 5),
                                  ("回收", ("过冲", "滑步收势", 0.55), 3), ("滑步收势", "滑步收势", 6)]),
    # 前摇 3f｜判定 3f；收招 12f（我定的）。最后一帧起主角转过身来面对敌人（游戏里翻朝向，图还是朝右画的）
    "huima": _anim("huima", [("刹住", "刹住", 3), ("爆发", "爆发", 3), ("过冲", "过冲", 4), ("收刀", "收刀", 8)],
                   {"turn_at": 3}),
    # 每刀 前摇 4f｜判定 3f。第一刀之后 10f 内再按 = 第二刀；不按就落下。
    "tayun": _anim("tayun", [("一·蓄", "一·蓄", 4), ("一·爆发", "一·爆发", 3), ("一·收", ("一·爆发", "落下", 0.45), 10),
                              ("二·拧", "二·拧", 4), ("二·爆发", "二·爆发", 3), ("二·收", ("二·爆发", "落下", 0.45), 5),
                              ("落下", "落下", 4)]),
    # 悬停 5f｜贯落（两帧来回，直到落地）｜落地那一帧判定｜落地 12f（6 + 6），第 6f 起可影穿
    "duanyue": _anim("duanyue", [("悬停", "悬停", 5), ("贯落", "贯落", 5), ("贯落·二", ("贯落", {"flare": 44, "drag": 12}), 5),
                                  ("落地", "落地", 6), ("抽身", "抽身", 6)]),
}
