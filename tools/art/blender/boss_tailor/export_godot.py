"""把若干格姿势写成 Godot 能直接读的二进制。cells: [{name, move, t, ppm, w, h, cx, cz(高), heroes:[(姿势,x,翻不翻)], glint}]"""

import json, math, os
from collections import defaultdict
import numpy as np
from paths import DATA


def G(a):
    a = np.asarray(a, float)
    return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)


def vnorm(V, F):
    n = np.zeros_like(V)
    T = V[F]
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    for k in range(3):
        for a in range(3):
            n[:, a] += np.bincount(F[:, k], fn[:, a], len(V))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def crease(V, F, uv, deg):
    """按折角分开法线：刃的棱线要利。"""
    T = V[F]
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    u = fn / np.maximum(ar[:, None], 1e-15)
    c = math.cos(math.radians(deg))
    key = np.unique(np.round(V, 6), axis=0, return_inverse=True)[1].ravel()
    at = defaultdict(list)
    for f in range(len(F)):
        for k in range(3):
            at[key[F[f, k]]].append(f)
    N = np.zeros((len(F), 3, 3))
    for f in range(len(F)):
        for k in range(3):
            L = np.array(at[key[F[f, k]]])
            m = L[(u[L] @ u[f]) > c]
            s = fn[m].sum(0)
            N[f, k] = s / max(np.linalg.norm(s), 1e-15)
    return N


def w(p, a, t=np.float32):
    np.ascontiguousarray(a).astype(t).tofile(p)


def base(rig, out):
    os.makedirs(out, exist_ok=True)
    F = rig.F
    c = np.concatenate([F.reshape(-1, 1).astype(np.int64), np.round(rig.FUV.reshape(-1, 2) * 8192).astype(np.int64)], 1)
    u, ix, inv = np.unique(c, axis=0, return_index=True, return_inverse=True)
    vid = u[:, 0]
    uv = rig.FUV.reshape(-1, 2)[ix].copy()
    idx = inv.reshape(-1, 3)[:, [0, 2, 1]]
    uv[:, 1] = 1.0 - uv[:, 1]  # Tripo 的 V 是从下往上，Godot 是从上往下
    w(out + "/b_idx.bin", idx, np.int32)
    w(out + "/b_uv.bin", uv)
    ao = np.load(DATA / "ao.npy")
    w(out + "/b_ao.bin", np.clip(ao, 0, 1)[vid])
    np.save(out + "/vid.npy", vid)
    p = DATA / "shear_nor.npy"
    if not os.path.exists(p):
        np.save(p, crease(rig.SV, rig.SF, rig.SUV, 32))
    N = np.load(p)
    w(out + "/s_pos.bin", rig.SV[rig.SF].reshape(-1, 3))
    w(out + "/s_nor.bin", N.reshape(-1, 3))
    w(out + "/s_uv.bin", rig.SUV.reshape(-1, 2))
    w(out + "/s_idx.bin", np.arange(len(rig.SF) * 3).reshape(-1, 3)[:, [0, 2, 1]], np.int32)
    h = np.load(DATA / "hero_poses.npz")
    w(out + "/h_idx.bin", h["F"][:, [0, 2, 1]], np.int32)
    return vid, h


def bl(o, M, gl=0.0, sz=1.0):
    b = G(M.T) * sz
    q = G(o)
    return dict(t=[float(x) for x in np.concatenate([b[0], b[1], b[2], q])], glint=gl)


def cellfiles(mv, cell, vid, hero, out):
    rig = mv.r
    k = min(mv.real(cell["t"]), len(mv.frames) - 1)
    st = mv.frames[k]
    V = rig.skin(st["h"], st["R"])
    N = vnorm(V, rig.F)
    nm = cell["name"]
    w(f"{out}/{nm}_p.bin", G(V)[vid])
    w(f"{out}/{nm}_n.bin", G(N)[vid])
    gl = cell.get("glint", 0.0)
    B = [
        bl(st["blade"][sd]["o"], st["blade"][sd]["M"], gl, st["blade"][sd]["s"])
        for sd in "RL"
        if st["blade"][sd]["show"]
    ]
    pr = mv.props(cell["t"]) if mv.props else {}
    B += [bl(q[0], q[1], gl, q[2] if len(q) > 2 else 1.0) for q in pr.get("blades", [])]
    hs = []
    for q, (pose, x, flip) in enumerate(cell.get("heroes", [])):
        H = hero[pose].copy()
        H[:, 0] = x + (-H[:, 0] if flip else H[:, 0])
        FF = hero["F"]
        n = vnorm(H, FF) * (-1 if flip else 1)
        w(f"{out}/{nm}_h{q}_p.bin", G(H))
        w(f"{out}/{nm}_h{q}_n.bin", G(n))
        hs.append(f"{nm}_h{q}")
    hp = st["h"][rig.i["hips"]]
    cx = cell.get("cx")
    cx = float(hp[0] + cell.get("dx", 0)) if cx is None else cx
    return dict(
        boss=nm,
        blades=B,
        heroes=hs,
        w=cell["w"],
        h=cell["h"],
        ppm=cell["ppm"],
        cx=cx,
        cy=cell["cz"],
        out=f"{out}/{nm}.png",
        threads=[[[float(a) for a in p] for p in L] for L in pr.get("threads", [])],
        chalk=[[[float(a) for a in p] for p in L] for L in pr.get("chalk", [])],
        yaw=cell.get("yaw", 0.0),
        cz=-float(hp[1]),
    )


LIGHTS = [
    dict(**{"from": [-3.0, 6.0, -5.5]}, e=1.45, c=[0.90, 0.94, 1.0], sh=True),
    dict(**{"from": [5.0, 2.6, 5.0]}, e=0.62, c=[0.88, 0.91, 1.0], sh=True),
]


def meta(cells, out, **kw):
    J = dict(
        cells=cells,
        tex=str(DATA / "tex0.jpeg"),
        nrm=str(DATA / "tex2.png"),
        stex=str(DATA / "half_shear_tex.png"),
        lights=LIGHTS,
    )
    J.update(kw)
    json.dump(J, open(out + "/cells.json", "w"))
