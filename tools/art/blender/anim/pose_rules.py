"""用户 12-17 定的主角姿势硬约束，逐拍量出来对一遍（原话见 moves_blade.py 文件头）。

    from pose_rules import check, clones
    m, fails = check(R, pose, kind, on_ground, free, shot=(ids, info, ground_row))
    pairs = clones(hits)

m 是量出来的数（前倾、拧转、沉胯、手腕离额头多远、副手、刀和地面的夹角……），fails 是没过的条目。
kind：pre 蓄势 / hit 爆发 / over 过冲 / rest 收刀或衔接 / land 下劈落地 / fall 空中下坠（刀还藏着）。
free：这一招有意不守的条目（用户在逐招规格里点名的），目前只有 "shoulder"。
姿势里写 back=True = 这一拍敌人在身后（回马回身出刀），前倾改按“朝出刀的方向压”来量。
shot：这一拍渲出来的图（hero_render.render 的 ids、info）和地面在第几行，查“刀被身子挡住”要用。

第二版之后（用户 13:33Z 的第三版手术单）加的红线：
  穿腰   刀身不许被身子挡住一截、再从另一边冒出来（看着像一刀捅穿腰眼）。
  拗腕   手臂伸直的爆发、过冲帧，刀要顺着手臂的线走，不许手腕往上硬拗着拎刀。
  怼脸   刀身不许横在脸前面。
  撞脸   clones()：判定爆发帧两两比，剪影和下盘都不许太像。
"""
from __future__ import annotations

import math

import numpy as np
from mathutils import Vector

LEAN_MIN = 20.0             # 地面蓄势、爆发：脊柱至少前倾这么多度
TWIST_RANGE = (30.0, 50.0)  # 水平拧转
DROP_MIN = 0.12             # 骨盆至少比站直低这么多米
BLADE_MAX = 62.0            # 刀和地面的夹角不许超过这么多（再大就是竖着拄）
LAND_RANGE = (30.0, 45.0)   # 下劈落地帧刀和地面的夹角
OFF_ELEV = -30.0            # 爆发、过冲时副手（肩到腕）至少朝下这么多度
OFF_DROP = 0.15             # 并且手腕至少比肩低这么多米
HIDDEN_MAX = 0.15           # 刀身被身子挡住的长度不许超过这么多米
OVER_MAX = 0.35             # 蓄势时刀身横压在身子上的长度上限（carry=True 的贴腰藏刀除外）
COCK_MAX = 15.0             # 手臂伸直时，刀和“肩到腕”那条线在画面里最多差这么多度
ELBOW_STRAIGHT = 40.0       # 上臂、前臂夹角小于这么多度算伸直
FACE_R = 0.10               # 刀身离头心（画面里）至少这么多米
CLONE_ALL = 0.55            # 两个爆发帧整个剪影的重合度（交/并）不许超过这个
CLONE_LEGS = 0.65           # 下盘（胯以下、不算刀）的重合度不许超过这个


def _ang(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, a.normalized().dot(b.normalized())))))


def check(R, pose: dict, kind: str, on_ground: bool, free=(), shot=None):
    P = R.poser
    b = R.spec.bones
    mats = P.solve(pose)
    up, fwd, right = P.up, P.fwd, P.right

    def head(j):
        return mats[b[j]].translation

    def tail(j):
        return mats[b[j]] @ Vector((0.0, R.rig.data.bones[b[j]].length, 0.0))

    def flat(v):                       # 画面里的二维向量
        return Vector((v.dot(fwd), v.dot(up)))

    m = {}
    m["lean"] = 90.0 - (pose["spine"] + pose["chest"]) / 2.0 - pose.get("tilt", 0.0)
    if pose.get("back"):            # 这一拍敌人在身后（回马）：前倾按“朝出刀的方向压”算
        m["lean"] = -m["lean"]
    m["twist"] = pose.get("twist", 0.0)
    forehead = head("head") + (tail("head") - head("head")) * 0.62
    m["wrist_below_forehead"] = (forehead - head("hand_n")).dot(up)
    if on_ground:
        m["pelvis_drop"] = (P.rest[b["root"]].translation - head("root")).dot(up) + pose.get("floor", 0.0)
    m["pelvis_h"] = head("root").dot(up) - P.ground_z - pose.get("floor", 0.0)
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

    # 下盘：哪只脚在前、步幅、后脚离没离地
    an, af = head("foot_n"), head("foot_f")
    m["stride"] = abs((an - af).dot(fwd))
    m["lead"] = 1.0 if (an - af).dot(fwd) >= 0 else -1.0      # 1 = 右脚（近侧）在前
    m["front_foot_ahead"] = (max(an.dot(fwd), af.dot(fwd)) - head("root").dot(fwd))

    # 拗腕：手臂伸直时，“肩到腕”和刀在画面里差多少度
    sh, el, wr = head("uarm_n"), head("farm_n"), head("hand_n")
    m["elbow"] = _ang(el - sh, wr - el)
    arm2, blade2 = flat(wr - sh), flat(d)
    m["cock"] = _ang(arm2.to_3d(), blade2.to_3d()) if arm2.length > 0.12 and blade2.length > 0.35 else 0.0

    # 怼脸：刀身（离手 10cm 以外）在画面里离头心多远
    hc = flat((head("head") + tail("head")) * 0.5)
    g0 = flat(mats[b["sword"]].translation)
    a2, b2 = g0 + blade2 * 0.10, g0 + blade2 * R.blade_len
    ab = b2 - a2
    t = max(0.0, min(1.0, (hc - a2).dot(ab) / max(ab.length_squared, 1e-9)))
    m["blade_face"] = (a2 + ab * t - hc).length

    # 穿腰：沿刀身取点，看画出来的是刀还是身子
    if shot is not None:
        ids, info, ground_row = shot
        blade_ids = (R.mid["blade"], R.mid["blade_edge"])
        (hx, hy), (tx, ty) = info["hilt"], info["tip"]
        hidden = 0.0
        step = 0.02
        n = int((R.blade_len - 0.14) / step)
        for k in range(n):
            f = (0.14 + k * step) / R.blade_len
            x, y = int(round(hx + (tx - hx) * f)), int(round(hy + (ty - hy) * f))
            if y >= ground_row or not (2 <= x < ids.shape[1] - 2 and 2 <= y < ids.shape[0] - 2):
                continue
            win = ids[y - 2:y + 3, x - 2:x + 3]
            if not np.isin(win, blade_ids).any() and (win > 0).sum() >= 13:
                hidden += step
        m["blade_hidden"] = hidden
        # 刀身压在身子上（不管挡没挡住）的长度：两边都是身子才算
        nx, ny = -(ty - hy), (tx - hx)
        nl = math.hypot(nx, ny) or 1.0
        nx, ny = nx / nl * 8.0, ny / nl * 8.0
        over = 0.0
        for k in range(n):
            f = (0.14 + k * step) / R.blade_len
            x, y = hx + (tx - hx) * f, hy + (ty - hy) * f
            if y >= ground_row:
                continue
            side = []
            for sg in (1, -1):
                xi, yi = int(round(x + sg * nx)), int(round(y + sg * ny))
                ok = 0 <= xi < ids.shape[1] and 0 <= yi < ids.shape[0]
                side.append(ok and ids[yi, xi] > 0 and ids[yi, xi] not in blade_ids)
            if all(side):
                over += step
        m["blade_over"] = over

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
        if kind in ("hit", "over", "land") and m["elbow"] < ELBOW_STRAIGHT and m["cock"] > COCK_MAX:
            fails.append(f"手臂伸直却把刀拗起 {m['cock']:.0f}°")
    if m["blade_ground"] > BLADE_MAX:
        fails.append(f"刀太竖（和地面 {m['blade_ground']:.0f}°）")
    if kind == "land" and not (LAND_RANGE[0] <= m["blade_ground"] <= LAND_RANGE[1]):
        fails.append(f"落地刀角 {m['blade_ground']:.0f}° 不在 30–45°")
    if m["blade_face"] < FACE_R:
        fails.append("刀身横在脸前")
    if m.get("blade_hidden", 0.0) > HIDDEN_MAX:
        fails.append(f"刀身有 {m['blade_hidden'] * 100:.0f}cm 被身子挡住（穿腰）")
    if kind == "pre" and m.get("blade_over", 0.0) > OVER_MAX and not pose.get("carry"):
        fails.append(f"蓄势时刀身有 {m['blade_over'] * 100:.0f}cm 横压在身子上")
    return m, fails


def clones(hits: list[dict]):
    """判定爆发帧两两比。hits 每项：name、mask（整个剪影，bool，原点对齐）、legs（胯以下、不算刀）、
    ground（是不是地面招）。返回 (每招最像谁的表, 太像的对子)。"""
    def iou(a, b):
        u = (a | b).sum()
        return float((a & b).sum()) / u if u else 0.0
    best = {h["name"]: ("", 0.0, 0.0) for h in hits}
    bad = []
    for i, a in enumerate(hits):
        for c in hits[i + 1:]:
            w = iou(a["mask"], c["mask"])
            lg = iou(a["legs"], c["legs"]) if a["ground"] and c["ground"] else 0.0
            for x, y in ((a, c), (c, a)):
                if w > best[x["name"]][1]:
                    best[x["name"]] = (y["name"], w, lg)
            if a["move"] == c["move"]:           # 同一招里的两刀是同一跳，不算撞脸
                continue
            if w > CLONE_ALL:
                bad.append(f"{a['name']} 和 {c['name']} 剪影太像（重合 {w * 100:.0f}%）")
            if lg > CLONE_LEGS:
                bad.append(f"{a['name']} 和 {c['name']} 下盘太像（重合 {lg * 100:.0f}%）")
    return best, bad
