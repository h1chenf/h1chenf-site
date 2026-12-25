"""濡墨鹤：把模型和 21 段动作打成新工程（taper/）直接吃的一份，每 1/60 秒一格。

    blender-py engine_pack.py [输出目录，默认 taper/foes/crane/data/]
    blender-py engine_pack.py --check [输出目录]     # 不重打，拿旧版 crane_anim.json 和 Blender 里的网格对一遍

动作还是 clips.py 那一张表，补帧、弹簧还是 anim.py 那一套，这里只是把一秒 12 张换成一秒 60 格，存骨头不存图。
出三个文件：
  crane.glb      模型。骨头全是平级的（没有父子），所以颈拉长、膝转出画面时不会把后面的骨头一起带歪。
  poses.bin.gz   每格一行 float32：
                   [转身角]                         弧度，只有“转身”那一段不是 0
                   [12 个关键点 x y]                名字顺序见 crane.json 的 kp
                   [头 颈 腿 身 四个挨打的框]       各 x0 y0 x1 y1
                   [每根骨头 x y 角 长]             x y = 骨头头端在哪；角 = 比站着时多转多少弧度（画面逆时针为正）；长 = 沿骨头拉长几倍
  crane.json     每段从第几行起、几格、循环不循环、放完挪几米、第几格起什么效果、出手的框一格一个
坐标：米，x 往右、y 往上，原点是鹤脚下，鹤朝左。往里往外（z）骨头从来不动，所以没存，用模型里站着时的。
"""
import gzip
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import anim  # noqa: E402
import clips  # noqa: E402
import pack_game  # noqa: E402
import poses  # noqa: E402

FPS = 60
OUT = os.path.join(HERE, "../../../../taper/foes/crane/data")
OLD = os.path.join(HERE, "../../../../game/oil/art/crane/crane_anim.json")
PARTS = ("head", "neck", "leg", "body")        # 谁先被砍到，顺序是旧版定的
STEP_POS, STEP_ANG, STEP_LEN = 4096, 8192, 4096    # 存到这么细（0.24 毫米、0.007 度）：再细只会让文件变大


class Springs(anim.Springs):
    """墨丝、长绦的弹簧。原来一秒算 24 次，加速度是隔 1/24 秒量的；现在一秒 60 次，还照那么长的间隔量，
    不然关键姿势的接缝处加速度大得离谱，墨丝会炸开。"""
    GAP = 3

    def __init__(self, P):
        super().__init__(P)
        self.long = {}

    def shift(self, dx):
        super().shift(dx)
        for n, h in self.long.items():
            self.long[n] = [(x + dx, z) for x, z in h]

    def _accel_tilt(self, name, dt):
        h = self.long.setdefault(name, [])
        h.append(self.hist[name][-1])
        del h[:-(2 * self.GAP + 1)]
        if len(h) <= 2 * self.GAP:
            return 0.0
        g = self.GAP * dt
        ax = (h[-1][0] - 2 * h[self.GAP][0] + h[0][0]) / g / g
        az = (h[-1][1] - 2 * h[self.GAP][1] + h[0][1]) / g / g
        d = anim.wrap(math.degrees(math.atan2(-anim.G - az, -ax)) + 90.0)
        return max(-70.0, min(70.0, d))


def tremble(clip, shake, prm, t, loop):
    """腿发软的抖。原来一张图换一个随机数，一秒 12 下；60 格的话两个数之间补圆，不然是一跳一跳的。"""
    for t0, t1, amp in shake:
        if not t0 <= t <= t1:
            continue
        q = t * 12
        n = round(clip["_len"] * 12)
        i, u = int(q + 1e-6), q - int(q + 1e-6)
        u = u * u * (3 - 2 * u)
        a, b = (i % n, (i + 1) % n) if loop else (i, i + 1)

        def r(salt):
            return (anim._rnd(a, salt) * (1 - u) + anim._rnd(b, salt) * u) * 2 - 1
        prm["hips"] = (prm["hips"][0] + amp * 0.5 * r(1), prm["hips"][1] + amp * r(2))
        prm["neck"] = [v + amp / 0.02 * 1.5 * r(3 + k) for k, v in enumerate(prm["neck"])]
        prm["beak"] += amp / 0.02 * 2.0 * r(9)


def frames(P, R, name):
    """一段动作，一格一格摆好骨架往外交：(第几格, 这一格的参数)。循环的先空跑一圈让弹簧稳下来。"""
    clip = dict(clips.CLIPS[name])
    shake = clip.pop("shake", ())
    clip["fps"] = 12
    anim.prepare(clip, R)
    spr = Springs(P)
    loop, move = clip.get("loop", False), clip.get("move", 0.0)
    n = round(clip["_len"] * FPS) if loop else int(math.floor(clip["_len"] * FPS + 1e-6)) + 1
    pre = n if loop else 0
    for s in range(pre + n):
        t = (s % n) / FPS
        if s and s % n == 0 and move:
            spr.shift(-move)
        prm = anim.sample(clip, t)
        tremble(clip, shake, prm, t, loop)
        anim.pose_frame(P, R, prm)
        spr.step(prm, 1.0 / FPS, settle=(s == 0))
        if s >= pre:
            bpy.context.view_layer.update()
            yield s - pre, prm


def screen(v):
    return math.atan2(v.z, v.x)


def row(P, names, rest, prm):
    kp = anim.keypoints_world(P)
    hurt = pack_game.hurt_boxes(kp)
    out = [math.radians(prm.get("yaw", 0.0))]
    for k in pack_game.KP_KEEP:
        out += kp[k]
    for k in PARTS:
        out += hurt[k]
    for n in names:
        m = P.pb[n].matrix
        y = m.col[1].to_3d()
        out += [round(m.translation.x * STEP_POS) / STEP_POS, round(m.translation.z * STEP_POS) / STEP_POS,
                round(math.radians(anim.wrap(math.degrees(screen(y) - rest[n]))) * STEP_ANG) / STEP_ANG,
                round(y.length * STEP_LEN) / STEP_LEN]
    return out, kp


def hits(clip, kps):
    """出手的框：判定那一段里每一格一个。喙、脚到哪儿框到哪儿，所以“碰到的那一格就出伤害”。"""
    out = []
    for h in clip.get("hits", []):
        a, b = math.ceil(h["t0"] * FPS - 1e-6), min(int(h["t1"] * FPS + 1e-6), len(kps) - 1)
        part = "needle" if h["id"] == "xuanzhen" else h["part"]
        out.append({"id": h["id"], "t": a, "n": b - a + 1, "dmg": h["dmg"], "heavy": h["heavy"],
                    "rects": [pack_game.attack_box(part, kps[i]) for i in range(a, b + 1)]})
    return out


def flat_model(ob, arm, path):
    """骨头拆成平级的再导出：每根骨头站着时在哪、朝哪都不变，只是谁也不带着谁。材质合成一种（剪影用不着分）。"""
    names = [b.name for b in arm.data.bones]
    ad = bpy.data.armatures.new("crane_rig")
    flat = bpy.data.objects.new("crane_rig", ad)
    bpy.context.scene.collection.objects.link(flat)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = flat
    bpy.ops.object.mode_set(mode="EDIT")
    for n in names:
        b = arm.data.bones[n]
        eb = ad.edit_bones.new(n.replace(".", "_"))
        eb.head, eb.tail = b.head_local, b.tail_local
        eb.matrix = b.matrix_local
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data.copy()
    me.materials.clear()
    me.materials.append(bpy.data.materials.new("ink"))
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    skin = bpy.data.objects.new("crane", me)
    bpy.context.scene.collection.objects.link(skin)
    for g in skin.vertex_groups:               # 权重的组名跟着网格一起拷过来了，只要改成新的骨头名；漏改的那几根会一动不动
        g.name = g.name.replace(".", "_")
    assert {g.name for g in skin.vertex_groups} <= {n.replace(".", "_") for n in names}
    skin.parent = flat
    skin.modifiers.new("rig", "ARMATURE").object = flat
    flat.select_set(True)
    skin.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_yup=True, export_animations=False, export_texcoords=False,
                              export_materials="PLACEHOLDER", export_all_influences=False, export_def_bones=False)
    bpy.data.objects.remove(skin)
    bpy.data.objects.remove(flat)
    return [n.replace(".", "_") for n in names]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = os.path.abspath(args[0] if args else OUT)
    os.makedirs(out, exist_ok=True)
    _, ob, P, R = anim.setup(110)
    if "--check" in sys.argv:
        check(out, ob, P, R)
        return
    bones = flat_model(ob, P.obj, os.path.join(out, "crane.glb"))
    ob.hide_viewport = True                    # 摆骨头时别顺带算网格，快十倍
    names = [b.name for b in P.obj.data.bones]
    rest = {b.name: screen(b.matrix_local.col[1].to_3d()) for b in P.obj.data.bones}
    rows, table = [], {}
    for name, src in clips.CLIPS.items():
        start, kps = len(rows), []
        for _, prm in frames(P, R, name):
            r, kp = row(P, names, rest, prm)
            rows.append(r)
            kps.append(kp)
        table[name] = {"start": start, "n": len(kps), "loop": bool(src.get("loop", False)), "move": src.get("move", 0.0),
                       "events": [[round(t * FPS), e] for t, e in src.get("events", ())], "hits": hits(src, kps)}
        print("%-13s %3d 格" % (name, len(kps)), flush=True)
    d = np.asarray(rows, "<f4")
    with open(os.path.join(out, "poses.bin.gz"), "wb") as f:
        f.write(gzip.compress(d.tobytes(), 9, mtime=0))
    json.dump({"fps": FPS, "eave": poses.EAVE_Z, "beam": clips.BEAM_Z, "tip": list(clips.EAVE_TIP), "row": d.shape[1],
               "kp": list(pack_game.KP_KEEP), "parts": list(PARTS), "bones": bones, "whole": ["ground"], "clips": table},
              open(os.path.join(out, "crane.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("共 %d 格，一格 %d 个数" % d.shape, {f: os.path.getsize(os.path.join(out, f)) for f in sorted(os.listdir(out))})


def check(out, ob, P, R):
    """两头对：关键点和挨打的框对旧版那张表（同一时刻差多少），平级骨头摆出来的网格对 Blender 自己摆的。"""
    J = json.load(open(os.path.join(out, "crane.json")))
    D = np.frombuffer(gzip.open(os.path.join(out, "poses.bin.gz")).read(), "<f4").reshape(-1, J["row"])
    old = json.load(open(OLD))["clips"]
    nk = len(J["kp"])
    for name, c in J["clips"].items():
        worst = [0.0, ""]
        for i, fr in enumerate(old[name]["frames"]):
            t = i * 5
            if t >= c["n"]:
                continue
            k = D[c["start"] + t][1:1 + 2 * nk].reshape(-1, 2)
            for j, p in enumerate(J["kp"]):
                e = math.dist(k[j], fr["kp"][p])
                if e > worst[0]:
                    worst = [e, "%s 第 %d 格" % (p, t)]
        print("%-13s 和旧版关键点最多差 %.1f 毫米 %s" % (name, worst[0] * 1000, worst[1]))
    names = [b.name for b in P.obj.data.bones]
    at0 = 1 + 2 * nk + 16
    rest = {b.name: np.array(b.matrix_local) for b in P.obj.data.bones}
    V = np.array([v.co for v in ob.data.vertices])
    W = np.zeros((len(V), len(names)))
    gi = {g.index: names.index(g.name) for g in ob.vertex_groups}
    for v in ob.data.vertices:
        for g in v.groups:
            W[v.index, gi[g.group]] = g.weight
    Vh = np.c_[V, np.ones(len(V))]
    for name in ("idle", "dianmo", "tuobi", "xuanzhen_up", "strike", "struggle", "death"):
        c = J["clips"][name]
        for t, _ in frames(P, R, name):
            if t % 20 != 7:
                continue
            b = D[c["start"] + t][at0:].reshape(-1, 4)
            S = np.zeros((len(V), 3))
            for j, n in enumerate(names):
                x, y, a, s = b[j]
                Rm = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
                M = np.eye(4)
                k = np.diag([s, s, s]) if J["bones"][j] in J["whole"] else np.diag([1.0, s, 1.0])
                M[:3, :3] = Rm @ rest[n][:3, :3] @ k
                M[:3, 3] = (x, rest[n][1, 3], y)
                S += W[:, j:j + 1] * (Vh @ (M @ np.linalg.inv(rest[n])).T)[:, :3]
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh()
            T = np.array([v.co for v in me.vertices])
            ev.to_mesh_clear()
            e = np.linalg.norm(S - T, axis=1)
            print("%-13s 第 %3d 格 网格最多差 %5.1f 毫米，平均 %.2f 毫米" % (name, t, e.max() * 1000, e.mean() * 1000))


if __name__ == "__main__":
    main()
