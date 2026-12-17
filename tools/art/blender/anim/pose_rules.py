"""用户 12-17 定的主角姿势硬约束，逐拍量出来对一遍（原话见 moves_blade.py 文件头）。

    from pose_rules import check
    m, fails = check(R, pose, kind, on_ground, free)

m 是量出来的数（前倾、拧转、沉胯、手腕离额头多远、副手、刀和地面的夹角），fails 是没过的条目。
kind：pre 蓄势 / hit 爆发 / over 过冲 / rest 收刀或衔接 / land 下劈落地。
free：这一招有意不守的条目（用户在逐招规格里点名的），目前只有 "shoulder"。
"""
from __future__ import annotations

import math

from mathutils import Vector

LEAN_MIN = 20.0             # 地面蓄势、爆发：脊柱至少前倾这么多度
TWIST_RANGE = (30.0, 50.0)  # 水平拧转
DROP_MIN = 0.12             # 骨盆至少比站直低这么多米
BLADE_MAX = 62.0            # 刀和地面的夹角不许超过这么多（再大就是竖着拄）
LAND_RANGE = (30.0, 45.0)   # 下劈落地帧刀和地面的夹角
OFF_ELEV = -30.0            # 爆发、过冲时副手（肩到腕）至少朝下这么多度
OFF_DROP = 0.15             # 并且手腕至少比肩低这么多米


def check(R, pose: dict, kind: str, on_ground: bool, free=()):
    P = R.poser
    b = R.spec.bones
    mats = P.solve(pose)
    up, fwd, right = P.up, P.fwd, P.right

    def head(j):
        return mats[b[j]].translation

    def tail(j):
        return mats[b[j]] @ Vector((0.0, R.rig.data.bones[b[j]].length, 0.0))

    m = {}
    m["lean"] = 90.0 - (pose["spine"] + pose["chest"]) / 2.0 - pose.get("tilt", 0.0)
    m["twist"] = pose.get("twist", 0.0)
    forehead = head("head") + (tail("head") - head("head")) * 0.62
    m["wrist_below_forehead"] = (forehead - head("hand_n")).dot(up)
    if on_ground:
        m["pelvis_drop"] = (P.rest[b["root"]].translation - head("root")).dot(up) + pose.get("floor", 0.0)
    S, W = head("uarm_f"), head("hand_f")
    v = W - S
    reach = R.rig.data.bones[b["uarm_f"]].length + R.rig.data.bones[b["farm_f"]].length
    m["off_elev"] = math.degrees(math.atan2(v.dot(up), math.hypot(v.dot(fwd), v.dot(right))))
    m["off_drop"] = -v.dot(up)
    m["off_straight"] = v.length / reach
    m["off_front"] = (W - head("chest")).dot(fwd)
    d = mats[b["sword"]].to_3x3().col[1].normalized()
    sx, sy = d.dot(fwd), d.dot(up)
    m["blade_ground"] = math.degrees(math.atan2(abs(sy), abs(sx))) if math.hypot(sx, sy) > 0.35 else 0.0
    m["blade_dir"] = math.degrees(math.atan2(sy, sx))

    fails = []
    if on_ground and kind in ("pre", "hit", "land"):
        if m["lean"] < LEAN_MIN:
            fails.append(f"前倾只有 {m['lean']:.0f}°")
        if not (TWIST_RANGE[0] <= abs(m["twist"]) <= TWIST_RANGE[1]):
            fails.append(f"拧转 {m['twist']:.0f}° 不在 30–50°")
        if m["pelvis_drop"] < DROP_MIN:
            fails.append(f"骨盆只沉了 {m['pelvis_drop'] * 100:.0f}cm")
        if kind in ("hit", "land") and m["twist"] <= 0 and "shoulder" not in free:
            fails.append("爆发时握刀肩没有顶在前面")
    if m["wrist_below_forehead"] < 0:
        fails.append(f"手腕高过额头 {-m['wrist_below_forehead'] * 100:.0f}cm")
    if pose.get("grip2", 0.0) <= 0:
        if m["off_straight"] > 0.92 and abs(m["off_elev"]) < 25:
            fails.append("副手水平伸直")
        if kind == "pre" and not (m["off_front"] > 0 and -0.05 < m["off_drop"] < 0.55):
            fails.append("蓄势时副手没收在胸肋前")
        if kind in ("hit", "over", "land") and not (m["off_elev"] <= OFF_ELEV and m["off_drop"] >= OFF_DROP):
            fails.append(f"副手没低垂（{m['off_elev']:.0f}°）")
    if m["blade_ground"] > BLADE_MAX:
        fails.append(f"刀太竖（和地面 {m['blade_ground']:.0f}°）")
    if kind == "land" and not (LAND_RANGE[0] <= m["blade_ground"] <= LAND_RANGE[1]):
        fails.append(f"落地刀角 {m['blade_ground']:.0f}° 不在 30–45°")
    return m, fails
