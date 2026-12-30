"""试工具用的假身子：拿主角现在的模型，按几个比例改高矮胖瘦；还能换成张着胳膊站、把骨头自己的轴拧乱。不是新主角的样子。
    python 造个身子.py 高瘦|矮壮 出.glb [--repo 仓库] [--toes 放 toes.py 的文件夹]"""
import sys, os, importlib
sys.dont_write_bytecode = True
import numpy as np
REPO = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","..",".."))
sys.path[:0] = ([sys.argv[sys.argv.index("--toes") + 1]] if "--toes" in sys.argv else []) + [os.path.join(REPO, "tools/art/blender/anim"), os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","engine")]
import toes
from body3 import rot, X, Y, Z
KIND = {"高瘦": dict(leg=1.13, arm=1.12, trunk=1.05, shoulder=0.98, hip=0.96, thick=0.90, head=0.96, foot=1.05, out=0, roll=0),
        "矮壮": dict(leg=0.84, arm=0.90, trunk=0.95, shoulder=1.16, hip=1.14, thick=1.28, head=1.08, foot=0.96, out=40, roll=1)}


def body(r, q):
    n, i, par = len(r.names), r.i, r.par; H, new = r.rh, np.zeros_like(r.rh); S = np.ones((n, 3)); t = q["thick"]
    for k, b in enumerate(r.names):                               # 每根骨头那块肉按多少放大（x 前后，y 左右，z 高矮）
        h = b.split("_")[0]
        S[k] = {"hips": (t, q["hip"], q["trunk"]), "spine": (t, t, q["trunk"]), "chest": (t, q["shoulder"], q["trunk"]), "neck": (q["head"],) * 3, "head": (q["head"],) * 3, "shoulder": (t, q["shoulder"], t), "uarm": (t, t, q["arm"]), "farm": (t, t, q["arm"]), "hand": (1, 1, 1),
                "sword": (1, 1, 1), "thigh": (t, t, q["leg"]), "shin": (t, t, q["leg"]), "foot": (q["foot"],) * 3, "toe": (q["foot"],) * 3, "skirt": (t, max(t, q["hip"]), q["leg"])}.get(h, (1, 1, 1))
    for k, b in enumerate(r.names):
        p = par[k]; new[k] = H[k] if p < 0 else new[p] + (H[k] - H[p]) * S[p] * (np.array([1, q["hip"] / t, 1]) if b.startswith("thigh") else 1)
    up = new[i["foot_R"]][2] - H[i["foot_R"]][2] * q["foot"]; k_ = [k for k in range(n) if r.names[k] != "root"]; new[k_, 2] -= up
    W = r.W; V = sum(W[:, k][:, None] * (new[k] + (r.V - H[k]) * S[k]) for k in range(n)); SV = r.SV + new[i["sword"]] - H[i["sword"]]; dV = r.dVfist.copy(); T = r.rt - H; rt = new + T * S; rr = r.rr.copy(); head = new.copy()
    if q["out"]:                                                  # 张着胳膊站
        P2, M = new.copy(), np.tile(np.eye(3), (n, 1, 1))
        for k in range(n):
            b, p = r.names[k], par[k]
            if p >= 0: P2[k], M[k] = P2[p] + M[p] @ (new[k] - new[p]), M[p]
            if b in ("uarm_R", "uarm_L"): M[k] = rot(X, -q["out"] if b[-1] == "R" else q["out"]) @ M[k]
        V2 = sum(W[:, k][:, None] * (P2[k] + (V - new[k]) @ M[k].T) for k in range(n)); dV = sum(W[:, k][:, None] * (dV @ M[k].T) for k in range(n)); s = i["sword"]; SV = P2[s] + (SV - new[s]) @ M[s].T; rr = np.einsum("nij,njk->nik", M, rr); rt = P2 + np.einsum("nij,nj->ni", M, rt - new); V, head = V2, P2
    if q["roll"]:                                                 # 骨头自己的轴随便拧
        g = np.random.default_rng(7)
        for k in range(n):
            if r.names[k] not in ("sword",): a = g.uniform(-150, 150); rr[k] = rr[k] @ rot(np.array([0, 1.0, 0]), a)
    r.rh, r.rr, r.rt, r.V, r.SV, r.dVfist = head, rr, rt, V, SV, dV; return r


if __name__ == "__main__":
    q = KIND[sys.argv[1]]; R0 = toes.ToeRig; toes.ToeRig = lambda: body(R0(), q); BJ = importlib.import_module("主角骨架"); g = BJ.Rig(REPO); g.glb(sys.argv[2]); r = g.r; print(sys.argv[1], "头顶 %.2f 米，脚底 %.3f" % (r.V[:, 2].max(), r.V[:, 2].min()), "胯 %.2f 肩 %.2f" % (r.rh[r.i["hips"]][2], r.rh[r.i["uarm_R"]][2]))
