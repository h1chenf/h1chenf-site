"""裁缝站着当模特：她“一支舞”那版的站姿，喘着气循环四秒，每格每根骨头在哪、朝哪存下来。不改她的骨架和动作。
她的脚本在分支 claude/project-thread-mm1if1 的 tools/art/blender/boss_tailor/，数据在 project-files art-tools/boss-tailor/绑骨_第1版/。
用法：TAILOR_DATA=绑骨数据 blender-py tailor.py 她的脚本目录 烘好的数据_整场演出 输出目录
输出：裁缝.json、裁缝.bin（骨头和剪刃），网格和三张贴图照抄烘好的"""
import json, os, shutil, sys
import numpy as np

SRC, BAKED, OUT = map(os.path.abspath, sys.argv[1:4])
sys.path.insert(0, SRC)
from bake_game import C, quat, steady                                                       # noqa: E402
from engine import Body, Move, Rig                                                          # noqa: E402
from moves_dance import POSE, at                                                            # noqa: E402
from moves_flow1 import feet                                                                # noqa: E402

LOOP, SKIP, MIX = 240, 2, 40                                                                # 一圈几格（一秒 60 格），隔几格存一次，末尾几格揉进开头

rig = Rig()
m = Move(Body(rig), "zhan", 3 * LOOP + 1)
_, right, left, more = POSE["站"]
at(m, 0, "站")
at(m, 3 * LOOP, "站")
m.key(0, ptR=more["ptR"], kneeR=more["kneeR"])
m.breath(0, 3 * LOOP + 1, 1.0, 0.004, LOOP / 2)
R, L = feet(m, right, left)
R.plant(3 * LOOP + 1)
L.plant(3 * LOOP + 1)
m.silk = 1.0
m.build()
F = m.frames
pos = np.array([s["h"] for s in F]) @ C.T
rot = steady(quat(C @ np.array([s["R"] for s in F]) @ C.T))
bl = np.array([[C @ s["blade"][k]["o"] for k in "RL"] for s in F])
bq = steady(quat(np.array([[C @ s["blade"][k]["M"] for k in "RL"] for s in F])))
size = [float(F[0]["blade"][k]["s"]) for k in "RL"]


def ring(a, spin):
    o = a[LOOP:2 * LOOP].copy()
    for j in range(MIX):
        w = (j + 1) / MIX
        w = w * w * (3 - 2 * w)
        b = a[LOOP - MIX + j]
        if spin:
            b = np.where((b * o[-MIX + j]).sum(-1, keepdims=True) < 0, -b, b)
        o[-MIX + j] = o[-MIX + j] * (1 - w) + b * w
    return (o / np.linalg.norm(o, axis=-1, keepdims=True) if spin else o)[::SKIP]


pos, rot, bl, bq = ring(pos, False), ring(rot, True), ring(bl, False), ring(bq, True)
foot = pos[0, [rig.i["foot_R"], rig.i["foot_L"]]].mean(0)                                    # 两脚当中当原点
shift = np.array([foot[0], 0, foot[2]])
rows = np.concatenate([np.concatenate([pos - shift, rot], -1), np.concatenate([bl - shift, bq], -1)], 1)
print("格", len(rows), "骨头", pos.shape[1], "头尾接得上，最大差", np.abs(rows[0] - rows[-1])[:, :3].max(), "米；最高", pos[..., 1].max())
os.makedirs(OUT, exist_ok=True)
rows.astype("<f4").tofile(f"{OUT}/裁缝.bin")
T = json.load(open(f"{BAKED}/tailor_mesh.json"))
json.dump(dict(frames=len(rows), bones=pos.shape[1], fps=60 / SKIP, size=size, rest=[[round(float(v), 6) for v in C @ p] for p in rig.H], mesh=T), open(f"{OUT}/裁缝.json", "w"), ensure_ascii=False)
for a, b in (("tailor_mesh.bin.gz", "裁缝_网格.bin"), ("tailor_skin.png", "裁缝_皮.png"), ("tailor_bump.png", "裁缝_凹凸.png"), ("tailor_shear.png", "裁缝_剪刃.png")):
    shutil.copy(f"{BAKED}/{a}", f"{OUT}/{b}")
