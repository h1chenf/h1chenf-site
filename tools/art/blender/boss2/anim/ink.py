"""平涂画法：给人看姿势用，临时的，不是最后的画风（画风由另一条线定）。

身子压成大块黑、骨和蜡压成大块灰白，每种料子最多四档，档和档之间是硬边；大小形体用揉平过的法线分，细纹只留贴图里最亮的几道。
里面前后错开的地方画一道墨线，朝光的外缘留一道细亮边。跟 view.figure 用同样的坐标：x 往右、z 往上、镜头在 -y，单位米。"""
from __future__ import annotations
import numpy as np
from PIL import Image
from scipy import ndimage as nd, sparse
import view
from engine import *  # noqa: F401,F403  （scene 里的脚本要用 Rig、Body、Move）
from sdfkit import Shot, normals

ARMOR, BONE, CLOTH, LANCE, ROPE, WAX, PROP0 = 0, 1, 2, 3, 4, 9, 10
PAL = {
    ARMOR: [(15, 16, 19), (28, 30, 34), (55, 57, 62), (112, 111, 109)],
    BONE: [(58, 57, 58), (118, 115, 110), (176, 171, 162), (220, 215, 204)],
    LANCE: [(24, 25, 28), (84, 82, 80), (172, 167, 158), (221, 216, 205)],
    CLOTH: [(16, 17, 20), (27, 29, 33), (43, 46, 51), (62, 65, 71)],
    WAX: [(104, 101, 97), (150, 146, 139), (194, 188, 178), (220, 214, 203)],
}
RIM_DARK, RIM_PALE, INK = np.array((150, 155, 162)), np.array((221, 217, 207)), np.array((10, 11, 14))
KEY = np.array([-0.46, 0.78, -0.42]) / np.linalg.norm([0.46, 0.78, 0.42])  # 光从左上前方来（视图坐标：右、上、往里）
_smooth, _tex = {}, {}


def _smoother(F, n, key):
    """相邻点取平均的矩阵，揉法线用；同一件网格只算一次。"""
    if key not in _smooth:
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        e = np.vstack([e, e[:, ::-1]])
        M = sparse.coo_matrix((np.ones(len(e), np.float32), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
        M.data[:] = 1
        _smooth[key] = sparse.diags((1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)).astype(np.float32)) @ M
    return _smooth[key]


def _texture(name, S):
    if (name, S) not in _tex:
        _tex[(name, S)] = np.asarray(Image.open(f"{view.PACK}/{name}_底色.jpg").convert("L").resize((S, S), Image.BOX), np.float32) / 255
    return _tex[(name, S)]


def ink(r, st, w, h, cx, cz, ppm, ss=3, extra=(), rope=0.014, it=14):
    """画一帧，回 RGBA。extra 是 view.prop() 摆好的道具。"""
    V, F, U, M, G, n = [], [], [], [], [], 0

    def add(v, f, uv, m, key=None):
        nonlocal n
        V.append(v), F.append(f + n), U.append(uv), M.append(np.asarray(m) if np.ndim(m) else np.full(len(f), m)), G.append((key, n, n + len(v), f))
        n += len(v)

    add(r.skin(st), r.F, r.UV, r.mat.astype(int), "身子")
    names = {ARMOR: "身体", BONE: "骨", CLOTH: "蜡布", LANCE: "长枪"}
    if st["lance"]["show"]:
        add(r.lance(st), r.LF, r.LUV, LANCE, "长枪")
    for P, slack in st.get("rope", []):
        v, f = view.tube(view.ropeline(P, slack), r=rope)
        add(v, f, np.zeros((len(v), 2)), ROPE)
    for q in extra:
        k = max(PROP0, max(names) + 1)
        names[k] = q[3]
        add(np.asarray(q[0], float), q[1], q[2], k, q[3])
    V, F, U, M = np.vstack(V).astype(np.float32), np.vstack(F), np.vstack(U), np.concatenate(M)
    Q = np.c_[F, F[:, 2]].astype(np.int32)
    s = Shot(V, Q, yaw=0, pitch=0, W=w, H=h, cx=cx, cz=cz, scale=ppm, ss=ss)
    N0 = normals(V, Q).astype(np.float32)
    N = N0.copy()
    for key, a, b, f in G:
        if key is not None:
            A, x = _smoother(f, b - a, key), N0[a:b]
            for _ in range(it):
                x = A @ x
            N[a:b] = x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-9)

    def seen(N):
        q = s.attr(N)
        q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9
        q = q @ s.R.T
        return q * np.where(q[:, 2:] > 0, -1, 1)

    uv, m = s.attr(U), M[s.T[s.hit] // 2]
    big, fine = np.zeros(len(m), np.float32), np.zeros(len(m), np.float32)
    for j, nm in names.items():
        q = m == j
        for S, dst in ((512, big), (2048, fine)) if q.any() else ():
            x = np.clip((uv[q, 0] * S).astype(int), 0, S - 1)
            y = np.clip(((1 - uv[q, 1]) * S).astype(int), 0, S - 1)
            dst[q] = _texture(nm, S)[y, x]
    lit = np.clip(0.5 + 0.5 * (seen(N) @ KEY * 0.72 + seen(N0) @ KEY * 0.28), 0, 1)
    mat = np.where((m == CLOTH) & (big > 0.30), WAX, m)  # 蜡布这张贴图里，浅的是面纱，深的是披风
    mat = np.where(m >= PROP0, BONE, mat)
    col = np.zeros((len(m), 3), np.float32)
    for j, pal in PAL.items():
        q = mat == j
        if not q.any():
            continue
        t, a = lit[q], big[q] * 0.55 + fine[q] * 0.45
        if j == ARMOR:
            lv = np.digitize(t * 0.60 + np.clip((big[q] * 0.4 + fine[q] * 0.6 - 0.12) / 0.40, 0, 1) * 0.62 * np.clip(0.30 + t, 0, 1), (0.40, 0.64, 0.90))
        elif j == CLOTH:
            lv = np.digitize(t, (0.42, 0.70, 0.90))
        elif j == LANCE:
            lv = np.digitize(a * (0.42 + 0.72 * t), (0.17, 0.37, 0.60))
        else:
            lv = np.digitize(a * (0.34 + 0.82 * t), (0.26, 0.44, 0.62) if j == BONE else (0.28, 0.46, 0.60))
        col[q] = np.array(pal, np.float32)[lv]
    col[m == ROPE] = (16, 18, 22)
    im, A, mm = np.zeros((s.h, s.w, 4), np.float32), s.hit.copy(), np.full((s.h, s.w), -1)
    im[s.hit], mm[s.hit] = np.c_[col, np.full(len(col), 255.0)], mat
    Z = np.where(A, s.Z, 1e9) / s.k
    e = A & (Z - nd.minimum_filter(Z, size=3 if ss < 3 else 5) > 0.055)
    im[e, :3] = im[e, :3] * 0.18 + INK * 0.82
    k = max(1, round(ss * 1.1))
    e = A & ~np.roll(np.roll(A, k, 0), k, 1) & (mm != ROPE)
    dark = np.isin(mm, (ARMOR, CLOTH))
    im[e & dark, :3], im[e & ~dark, :3] = RIM_DARK, RIM_PALE
    im = im.reshape(h, ss, w, ss, 4)
    a = im[..., 3:].mean((1, 3))
    rgb = (im[..., :3] * im[..., 3:] / 255).mean((1, 3)) * 255 / np.maximum(a, 1)
    return np.dstack([rgb, a]).clip(0, 255).astype(np.uint8)
