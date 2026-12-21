"""断水 → 逆鳞 → 折竹 三连，用连续运动层（flow.py）做的标杆（12-21 试做，只出短片，没进游戏）。

    blender-py flow_jjj.py --out 输出目录 [--sheet] [--ppm 90]

关键姿势原样取自 moves_blade.py（折竹是锁版）。这里只排三样：
  每张关键姿势胯什么时候到（别的部分按 flow.DELAY 晚到，刀最后到——刀到位的 tick 就是判定）；
  两只脚什么时候踩在哪、什么时候迈；
  胯前后走的线（由“哪只脚踩着不动”推出来，不查位移表）。

节奏和 12-18 / 12-19 游戏里的三连一样：三刀砍中在第 12、30、53 个 tick（0.20 / 0.50 / 0.88 秒）。

脚下怎么走的（原来三刀之间换前脚是两只脚贴着地同时滑过去的，这里改成真迈步）：
  断水  左脚往后撤小半步坐住（两脚贴地蓄势），右脚往前一小步踏下去出刀；
  逆鳞  右脚踩住不动，左脚从身后一大步迈到前面（上步换前脚），人跟着上去，脚落地、刀撩上来；
  折竹  左脚踩住不动，右脚从身后提膝带过来、一大步踏出去成大弓步，脚先落、刀后到；
  收    右脚踩住，左脚跟上小半步，回到低位收势。
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import moves_blade as MB                       # noqa: E402
from flow import Flow, Foot, pchip, trunk_report     # noqa: E402
from hero_render import HeroRenderer           # noqa: E402
from moves_hero import READY                   # noqa: E402

HITS = (12, 30, 53)          # 刀到位（判定）的 tick，和游戏里现行三连一致
T_REST = 76                  # 从这里起算收势（停住，只剩呼吸）
N_TICKS = 150                # 后面多留 1 秒多，看停住以后的呼吸
SWORD_DELAY = 3.0


def beats(key):
    m = next(m for m in MB.MOVES if m["key"] == key)
    return {b[0]: b[1] for b in m["beats"]}


def build(R, variant: str = "jjj", branch=None):
    """variant：
      jjj  三连（短片用）：断水 → 逆鳞 → 折竹，收势以后停住呼吸；
      d    只按一下：断水砍完、过冲，收刀，左脚跟上回到待战站姿（游戏里接 idle）；
      n    按两下：逆鳞砍完、过冲，收刀，右脚上步回到待战站姿；
      z    按三下：折竹收刀以后左脚跟上回到待战站姿（游戏里接 idle）。
    d / n / z 在分岔之前的关键姿势、脚步、胯线和 jjj 一模一样，游戏里接得上。
    branch：逆鳞砍完以后不走折竹、改接别的（flow_moves.py 的回风）：branch(ctx) 自己把后面排完并返回 F，
    ctx 里是到逆鳞过冲为止排好的东西（F、M 量出来的姿势、两只脚、小动作、胯线、落点）。"""
    F = Flow(R)
    D, N, Z = beats("duanshui"), beats("nilin"), beats("zhezhu")
    M = {k: F.measure(p) for k, p in [
        ("ready", READY), ("d_pre", D["蓄势"]), ("d_hit", D["爆发"]), ("d_over", D["过冲"]), ("d_rest", D["收刀"]),
        ("n_pre", N["蓄势"]), ("n_hit", N["爆发"]), ("n_over", N["过冲"]), ("n_rest", N["收刀"]),
        ("z_pre", Z["蓄势"]), ("z_hit", Z["爆发"]), ("z_over", Z["过冲"]), ("z_rest", Z["收刀"])]}

    # ---- 脚踩在哪（世界里的前后位置，米）：每一步都是“一只脚踩住，另一只迈”推出来的 ----
    R0, L0 = M["ready"]["toe_n"], M["ready"]["toe_f"]
    x_dpre = R0 - M["d_pre"]["toe_n"]                    # 断水蓄势：右脚不动，左脚后撤
    L1 = x_dpre + M["d_pre"]["toe_f"]
    x_dhit = L1 - M["d_hit"]["toe_f"]                    # 断水出刀：左脚不动，右脚踏一小步
    R1 = x_dhit + M["d_hit"]["toe_n"]
    x_dover = x_dhit + 0.03
    x_nhit = R1 - M["n_hit"]["toe_n"]                    # 逆鳞：右脚不动，左脚上步到前面
    L2 = x_nhit + M["n_hit"]["toe_f"]
    x_nover = x_nhit + 0.03
    x_zhit = L2 - M["z_hit"]["toe_f"]                    # 折竹：左脚不动，右脚踏成大弓步
    R2 = x_zhit + M["z_hit"]["toe_n"]
    x_zover = x_zhit + 0.03
    x_rest = R2 - M["z_rest"]["toe_n"]                   # 收：右脚不动，左脚跟上
    L3 = x_rest + M["z_rest"]["toe_f"]
    rn, rf = M["ready"]["toe_n"], M["ready"]["toe_f"]
    F.plan = dict(R=[R0, R1, R2], L=[L0, L1, L2, L3],
                  root=dict(d_pre=x_dpre, d_hit=x_dhit, n_hit=x_nhit, z_hit=x_zhit, rest=x_rest))

    t_dhit, t_nhit = HITS[0] - SWORD_DELAY, HITS[1] - SWORD_DELAY
    t_zhit = HITS[2] - SWORD_DELAY * 1.3
    h1, h2, h3 = (float(h) for h in HITS)
    n_ticks = {"jjj": N_TICKS, "d": 46, "n": 64, "z": 96}[variant]
    if branch is not None:
        variant = "branch"
    F.n_ticks = n_ticks
    end = float(n_ticks)

    # ---- 断水（四种都一样）----
    F.key(0.0, READY)
    F.key(4.5, D["蓄势"], {"*": "out", "arm": "io"})
    F.key(t_dhit, D["爆发"], {"*": "in", "arm": ("in", 1.7)})
    F.key(t_dhit + 6.0, D["过冲"], {"*": "io", "arm": ("out", 2.2)})
    F.sword_via(0.0, 4.5, (-95.0, 72.0), "io")                 # 断水蓄势：刀从身前绕体侧带到身后
    F.sword_via(4.5, t_dhit, (-80.0, 74.0), ("in", 1.7))       # 断水出刀：横着从身后扫到身前
    feet_f = Foot(L0).plant(1.0).step(5.0, L1, lift=0.03, dip=8.0)
    feet_n = Foot(R0).plant(7.0).step(10.0, R1, lift=0.045, dip=6.0, bias=0.8)
    acc = {   # 躯干和头的小动作，见下面 jjj 那段的说明；断水这一段四种都一样
        "curl": [(0, 0), (6.0, 5), (h1, 0), (15.5, -8)],
        "lean": [(0, 0), (h1, 0)],
        "nod": [(0, 0), (5.0, 2), (h1, 0), (14.5, -7)],
        "roll": [(0, 0), (6.0, 7), (h1, 0), (15.5, -5)],
        "dz": [(0, 0), (h1, 0), (14.5, -0.015)],
    }
    root = [(0.0, 0.0), (4.5, x_dpre), (t_dhit, x_dhit), (t_dhit + 6.0, x_dover)]

    if variant == "d":
        # 只按一下：过冲以后身子沉一下收刀，左脚跟上半步，站回待战（和 idle 第一帧同一个站姿）
        x_rest_d = ((R1 - M["d_rest"]["toe_n"]) + (L1 - M["d_rest"]["toe_f"])) / 2
        x_ready = R1 - rn
        F.key(25.0, D["收刀"], "io")
        F.key(41.0, READY, "io")
        F.feet["f"] = feet_f.plant(28.0).step(38.0, x_ready + rf, lift=0.05, dip=16.0).plant(end)
        F.feet["n"] = feet_n.plant(end)
        F.root_x = pchip(root + [(25.0, x_rest_d), (41.0, x_ready), (end, x_ready)])
        for k, tail in {"curl": [(21.0, 3), (30.0, 0)], "lean": [(30.0, 0)], "nod": [(20.0, 2), (28.0, 0)],
                        "roll": [(21.0, 0)], "dz": [(18.0, 0)]}.items():
            F.accent(k, acc[k] + tail)
        return F

    # ---- 逆鳞 ----
    F.key(20.0, {"dz": -0.095}, "io", only=["dz"])          # 上步的半路胯略起一点（两腿交错要地方），落脚再沉回去
    F.key(22.5, N["蓄势"], "io")
    F.key(t_nhit, N["爆发"], {"*": "in", "arm": ("in", 1.8)})
    # 逆鳞过冲：手先落回肩侧，刀后翻过去——刀经过竖直的那一下手已经放低了，不是举着
    F.key(t_nhit + 8.0, N["过冲"], {"*": "io", "arm": ("out", 3.0), "sword": ("out", 1.7), "sword_z": ("out", 1.7)})
    F.sword_via(t_nhit, t_nhit + 8.0, (96.0, 38.0), ("out", 1.7))   # 逆鳞过冲：斜着翻过右肩
    feet_f.plant(16.5).step(26.5, L2, lift=0.10, dip=30.0)
    feet_n.plant(35.0)
    acc["curl"] += [(19.5, 4), (24.0, -8), (h2, 0), (33.5, 10)]
    acc["lean"] += [(19.5, 9), (23.5, 0), (h2, 0)]
    acc["nod"] += [(19.0, 3), (24.5, -5), (h2, 0), (33.5, 6)]
    acc["roll"] += [(20.0, 0), (24.5, 10), (h2, 0), (33.5, -10)]
    acc["dz"] += [(18.0, 0), (h2, 0), (33.0, 0.015)]
    root += [(16.5, x_dover + 0.006), (t_nhit, x_nhit), (t_nhit + 6.0, x_nover)]

    if branch is not None:
        return branch(dict(F=F, M=M, feet_f=feet_f, feet_n=feet_n, acc=acc, root=root, t_nhit=t_nhit,
                           R0=R0, R1=R1, L2=L2, x_nhit=x_nhit, x_nover=x_nover, rn=rn, rf=rf))

    if variant == "n":
        # 按两下：逆鳞过冲以后收刀，右脚从后面上一步，站回待战
        x_rest_n = ((R1 - M["n_rest"]["toe_n"]) + (L2 - M["n_rest"]["toe_f"])) / 2
        x_ready = L2 - rf
        F.key(44.0, N["收刀"], "io")
        F.key(60.0, READY, "io")
        # 刀从右肩后面落回身前：手从身后往下走，刀不能跟着竖着扎进身后的地里，从朝镜头那侧绕下来
        F.sword_via(t_nhit + 8.0, 44.0, (-125.0, 58.0), "io")
        F.feet["f"] = feet_f.plant(end)
        F.feet["n"] = feet_n.plant(47.0).step(58.0, x_ready + rn, lift=0.08, dip=22.0).plant(end)
        F.root_x = pchip(root + [(44.0, x_rest_n), (60.0, x_ready), (end, x_ready)])
        for k, tail in {"curl": [(40.0, -2), (48.0, 0)], "lean": [(37.5, 5), (44.0, 0)], "nod": [(39.5, 0)],
                        "roll": [(39.5, 0)], "dz": [(37.0, 0)]}.items():
            F.accent(k, acc[k] + tail)
        return F

    # ---- 折竹 ----
    F.key(41.5, Z["蓄势"], "io")
    F.key(45.0, {"dz": -0.105}, "io", only=["dz"])          # 踏出去之前提一口气，再整个人砸下去
    F.key(t_zhit, Z["爆发"], ("in", 2.6))
    F.key(t_zhit + 9.0, Z["过冲"], {"*": "io", "arm": ("out", 2.0)})
    F.key(71.0, Z["收刀"], "io")
    F.scale_knots = [(0, 1.0), (36, 1.0), (44, 1.3), (60, 1.3), (74, 1.0)]
    # 远侧手什么时候握到刀柄上（折竹是双手劈）
    F.grip_knots = [(0, 0.0), (36.0, 0.0), (43.0, 1.0), (60.0, 1.0), (67.0, 0.0)]
    feet_f.plant(60.5).step(68.0, L3, lift=0.04, dip=14.0)
    feet_n.step(49.5, R2, lift=0.12, dip=26.0, bias=1.12)
    # 原则：蓄势时往“出刀的反方向”走一点，出刀就有一段从反方向打过来的路——跟关键姿势自己的变化同向相加，
    #       不许反着排（第一次把断水蓄势排成含胸，正好把关键姿势那 5 度前压抵消掉，蓄势到砍中上身一动不动）。
    # 背：断水蓄势胸口张着、砍过去以后上身被刀带着卷一下；逆鳞蹲着卷住、撩上去以后整个胸口张开；
    #     折竹举刀时挺胸吸一口气、劈到底含胸吃住这一下，再松开
    # 整个上身：两刀之间迈步的半路直起来一点（提气），落脚出刀再压回去
    # 头：砍中以后头被带着点一下再弹回来；逆鳞蹲着时收下巴、撩上去时跟着刀抬一下头；折竹举刀时下巴收住盯着目标
    # 肩线：蓄势时握刀的肩沉在后面；撩上去提肩；举刀提肩、劈下去沉肩
    # 胯的缓冲：砍中以后往下坐一下再回来（逆鳞是往上撩，胯跟着起一下）
    acc["curl"] += [(43.5, 0), (47.0, 8), (h3, 0), (56.0, -8), (61.0, 0), (67.0, 5), (T_REST, 0)]
    acc["lean"] += [(37.5, 9), (42.5, 0), (h3, 0), (59.0, 0), (67.0, 6), (T_REST, 0)]
    acc["nod"] += [(39.5, 0), (47.0, -4), (h3, 0), (55.5, -8), (61.0, 0), (67.0, 4), (T_REST, 0)]
    acc["roll"] += [(39.5, 0), (47.0, -8), (h3, 0), (56.0, 10), (62.0, 0), (68.0, -3), (T_REST, 0)]
    acc["dz"] += [(37.0, 0), (h3, 0), (56.0, -0.022), (60.5, 0), (T_REST, 0)]
    for k, ks in acc.items():
        F.accent(k, ks)
    root += [(35.5, x_nover + 0.012), (t_zhit, x_zhit), (t_zhit + 9.0, x_zover), (62.0, x_zover + 0.004), (71.0, x_rest)]

    if variant == "z":
        # 游戏里：收刀停一下，左脚再跟上，站回待战（接 idle）
        x_ready = R2 - rn
        F.key(90.0, READY, "io")
        F.feet["f"] = feet_f.plant(80.0).step(89.0, x_ready + rf, lift=0.05, dip=16.0).plant(end)
        F.feet["n"] = feet_n.plant(end)
        F.root_x = pchip(root + [(78.0, x_rest + 0.01), (90.0, x_ready), (end, x_ready)])
        return F

    F.breathe(T_REST - 4.0, period=84.0, chest=3.2, dz=0.010)
    F.root_x = pchip(root + [(end, x_rest)])
    F.feet["f"] = feet_f.plant(end)
    F.feet["n"] = feet_n.plant(end)
    return F


def trunk_head(F, p):
    P = F.P
    hb = P.arm.data.bones[F.R.spec.bones["head"]]
    v = P.solve(p)[hb.name] @ __import__("mathutils").Vector((0.0, hb.length, 0.0))
    return v.dot(P.fwd), v.dot(P.up)


def check(F, frames, HITS=HITS, T_REST=T_REST):
    """自检：踩住的脚动没动、脚有没有陷进地里或悬空、够不着的帧、刀尖每个 tick 走多远。"""
    rep = {"ticks": len(frames), "hits": list(HITS)}
    pr = [F.probe(p) for p in frames]
    worst = {}
    for s, name in (("n", "右脚"), ("f", "左脚")):
        slide, sink, hover = 0.0, 0.0, 0.0
        for seg in F.feet[s].segs:
            if seg["kind"] != "plant":
                continue
            ts = [i for i in range(len(frames)) if seg["t0"] <= i < seg["t1"]]
            for i in ts:
                x, z = pr[i]["toe_" + s]
                slide = max(slide, abs(x - seg["x"]))
                sink = max(sink, -z)
                hover = max(hover, z)
        worst[name] = dict(踩住时前后挪动_cm=round(slide * 100, 2), 陷地_cm=round(sink * 100, 2), 悬空_cm=round(hover * 100, 2))
    rep["脚"] = worst
    rep["够不着的帧"] = {i: {k: round(v * 100, 1) for k, v in p["_slip"].items()} for i, p in enumerate(frames) if p["_slip"]}
    tip = [q["tip"] for q in pr]
    sp = [((tip[i][0] - tip[i - 1][0]) ** 2 + (tip[i][1] - tip[i - 1][1]) ** 2) ** 0.5 for i in range(1, len(tip))]
    rep["刀尖每tick走的距离_cm"] = [round(v * 100) for v in sp]
    hips = [q["hips"][0] for q in pr]
    rep["胯每tick往前_cm"] = [round((hips[i] - hips[i - 1]) * 100, 1) for i in range(1, len(hips))]
    for s, name in (("n", "右脚"), ("f", "左脚")):
        xs = [q["toe_" + s][0] for q in pr]
        rep[name + "每tick最多走_cm"] = round(max(abs(xs[i] - xs[i - 1]) for i in range(1, len(xs))) * 100)
    rep["总共往前_m"] = round(hips[-1] - hips[0], 2)
    head = [trunk_head(F, p) for p in frames]
    still = sum(1 for i in range(1, len(frames)) if sp[i - 1] < 0.004 and abs(hips[i] - hips[i - 1]) < 0.001
                and ((head[i][0] - head[i - 1][0]) ** 2 + (head[i][1] - head[i - 1][1]) ** 2) ** 0.5 < 0.0002)
    rep["完全静止的tick"] = still
    import pose_rules as PR
    wrist, vert = [], []
    for i, p in enumerate(frames):
        m, _ = PR.check(F.R, p, "mid", True)
        if m["wrist_below_forehead"] < 0:
            wrist.append((i, round(-m["wrist_below_forehead"] * 100, 1)))
        if m["blade_ground"] > PR.BLADE_MAX:
            vert.append(i)
    hits = [h for h in HITS if h < len(frames)]
    rep["判定那一tick刀和地面的夹角"] = {h: round(PR.check(F.R, frames[h], "mid", True)[0]["blade_ground"]) for h in hits}
    rep["被地面顶起来的刀"] = [i for i, p in enumerate(frames) if p.get("_lifted")]
    rep["手腕高过额头的tick"] = wrist
    rep["刀竖过62度的tick"] = vert
    # 判定那一 tick 按“爆发帧”的硬约束再量一遍（前倾、拧转、沉胯、副手、握刀肩在前……）
    def as_hit(h):                 # 双手握刀的那一刀（折竹）按双手握来量：副手、拗腕两条不适用
        q = dict(frames[h])
        if F.grip(float(h)) > 0.5:
            q["grip2"] = F.grip_len
        return PR.check(F.R, q, "hit", True)[1]
    rep["判定那一tick硬约束没过的"] = {h: as_hit(h) for h in hits}
    rep["判定那一tick小动作的值"] = {h: {k: round(v, 4) for k, v in F._accents(float(h)).items()} for h in hits}
    rep["躯干和头"] = trunk_report(F.R, frames, min(T_REST, len(frames) - 1), hits)
    rep["落点"] = {k: [round(v, 3) for v in vs] if isinstance(vs, list) else {a: round(b, 3) for a, b in vs.items()}
                 for k, vs in getattr(F, "plan", {}).items()}
    return rep, pr


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--sheet", action="store_true", help="出一张逐 tick 的小图总览（自己检查用）")
    ap.add_argument("--ppm", type=float, default=90.0)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--range", default="", help="只画这一段 tick，例如 16-32")
    ap.add_argument("--cols", type=int, default=6)
    args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
    os.makedirs(args.out, exist_ok=True)
    R = HeroRenderer()
    F = build(R)
    frames = F.build(N_TICKS)
    rep, pr = check(F, frames)
    json.dump(rep, open(os.path.join(args.out, "自检.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ser = [{k: (tuple(v) if k.startswith("_dir_") else v) for k, v in p.items()} for p in frames]   # _dir_* 是 Vector，存成元组
    pickle.dump(dict(frames=ser, probe=pr, plan=F.plan, hits=HITS), open(os.path.join(args.out, "frames.pkl"), "wb"))
    print(json.dumps(rep, ensure_ascii=False))
    if args.sheet:
        import numpy as np
        from PIL import Image, ImageDraw
        ppm = args.ppm
        x0, x1 = -1.5, 4.1
        W, H = int((x1 - x0) * ppm), int(2.35 * ppm)
        oy = H - int(0.12 * ppm)
        idx = list(range(0, N_TICKS, args.every))
        if args.range:
            a, b = (int(v) for v in args.range.split("-"))
            idx = [i for i in idx if a <= i <= b]
        cols = args.cols
        rows = (len(idx) + cols - 1) // cols
        sheet = Image.new("RGB", (W * cols, H * rows), (150, 154, 160))
        dr = ImageDraw.Draw(sheet)
        for k, i in enumerate(idx):
            rgba, ids, info = R.render(frames[i], ppm, (W, H), (int(-x0 * ppm), oy))
            im = Image.fromarray(rgba)
            ox, oyy = (k % cols) * W, (k // cols) * H
            sheet.paste(im, (ox, oyy), im)
            dr.line([(ox, oyy + oy), (ox + W, oyy + oy)], fill=(110, 113, 120))
            for s, col in (("n", (200, 90, 40)), ("f", (40, 110, 200))):
                ft = F.feet[s].at(float(i))
                if ft["planted"]:
                    px = ox + int((ft["x"] - x0) * ppm)
                    dr.line([(px, oyy + oy + 2), (px, oyy + oy + 7)], fill=col, width=2)
            for j in range(max(1, i - 6), i + 1):
                a, bb = pr[j - 1]["tip"], pr[j]["tip"]
                dr.line([(ox + (a[0] - x0) * ppm, oyy + oy - a[1] * ppm), (ox + (bb[0] - x0) * ppm, oyy + oy - bb[1] * ppm)],
                        fill=(235, 235, 225), width=1)
            dr.text((ox + 4, oyy + 3), f"{i}" + ("  判定" if i in HITS else ""), fill=(20, 20, 20))
        sheet.save(os.path.join(args.out, "逐tick总览.png"))
