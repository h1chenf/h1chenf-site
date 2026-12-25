"""濡墨鹤当场动的版本：几段动作每格的点和朝向存成图，着色器照着摆，不用骨架。
动作还是 ruomohe/clips.py 那几段，一秒 24 格，格和格当中由着色器接。
用法：blender-py crane.py 输出目录 → 鹤.json、鹤.bin（静止的点、料子、面，后头跟着每格的点和朝向，半精度）"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ruomohe"))
import bpy                                                                                   # noqa: E402
import anim, clips                                                                           # noqa: E402

OUT = os.path.abspath(sys.argv[1])
WANT = ["idle", "walk", "turn", "dianmo"]
WIDE = 2048

sc, ob, P, R = anim.setup(110)
bpy.context.view_layer.update()
frames, info = [], {}


def grab():
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    n = len(me.vertices)
    v, m = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", v)
    me.vertices.foreach_get("normal", m)
    M = np.array(ob.matrix_world)
    ev.to_mesh_clear()
    v, m = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], m.reshape(-1, 3) @ M[:3, :3].T
    gd = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], -1)
    return gd(v), gd(m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6))


for name in WANT:
    clip = dict(clips.CLIPS[name], fps=anim.SIM_FPS)
    anim.prepare(clip, R)
    spr, dt = anim.Springs(P), 1.0 / anim.SIM_FPS
    loop, move = clip.get("loop", False), clip.get("move", 0.0)
    cyc = int(round(clip["_len"] * anim.SIM_FPS))
    pre, count = (cyc, cyc) if loop else (0, cyc + 1)
    first = len(frames)
    for s in range(pre + count):
        if loop and s and s % cyc == 0 and move:
            spr.shift(-move)
        t = (s % cyc) * dt if loop else s * dt
        prm = anim.sample(clip, t)
        anim.pose_frame(P, R, prm)
        spr.step(prm, dt, settle=(s == 0))
        if s >= pre:
            bpy.context.view_layer.update()
            frames.append(grab())
    info[name] = dict(first=first, count=count, loop=loop, move=move)
    print(name, info[name], flush=True)

me = ob.data
me.calc_loop_triangles()
tri = np.empty(len(me.loop_triangles) * 3, np.int32)
me.loop_triangles.foreach_get("vertices", tri)
mat = np.empty(len(me.loop_triangles), np.int32)
me.loop_triangles.foreach_get("material_index", mat)
kind = np.zeros(len(me.vertices), np.float32)
kind[tri] = np.repeat(mat, 3)                                                                # 一个点只记一种料子，交界处含糊一点看不出
n = len(me.vertices)
rows = math.ceil(n / WIDE)
tex = np.zeros((len(frames) * rows * 2, WIDE, 4), np.float16)                                # 每格先放点，再放朝向
for i, (v, m) in enumerate(frames):
    for k, a in enumerate((v, m)):
        b = np.zeros((rows * WIDE, 4), np.float32)
        b[:n, :3] = a
        tex[(i * 2 + k) * rows:(i * 2 + k + 1) * rows] = b.reshape(rows, WIDE, 4)
os.makedirs(OUT, exist_ok=True)
with open(f"{OUT}/鹤.bin", "wb") as f:
    f.write(frames[0][0].astype("<f4").tobytes())
    f.write(kind.astype("<f4").tobytes())
    f.write(tri.reshape(-1, 3)[:, ::-1].astype("<i4").tobytes())                             # Godot 认顺时针是正面
    f.write(tex.astype("<f2").tobytes())
json.dump(dict(points=n, index=len(tri), wide=WIDE, rows=rows, tall=tex.shape[0], fps=anim.SIM_FPS, clips=info), open(f"{OUT}/鹤.json", "w"), ensure_ascii=False)
print("点", n, "面", len(mat), "格", len(frames), "贴图", tex.shape, tex.nbytes / 1e6, "MB")
