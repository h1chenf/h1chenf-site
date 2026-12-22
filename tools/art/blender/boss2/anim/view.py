"""把一帧姿势画出来看：自己的光栅器，不用显卡，一张约一秒。

flat=True 是给人看姿势用的临时画法：压成墨、暗、中、骨、亮五块平色，不是最后的画风（画风由另一条线定）。
坐标跟引擎一样：x 往右、z 往上、镜头在 -y；单位米。"""
from __future__ import annotations
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sdfkit import Shot, normals

PACK = os.environ.get("BOSS2_PACK", "/home/user/work/b2/pack")
TONES = np.array([[15, 16, 20], [44, 45, 51], [92, 91, 92], [158, 154, 147], [214, 209, 198]], float)
_tex = {}


def smoothstep(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def tex(name):
    if name not in _tex:
        im = Image.open(f"{PACK}/{name}_底色.jpg").convert("L")
        s = min(2048, im.size[0])
        a = np.asarray(im.resize((s, s), Image.BOX), np.uint8)
        c = np.asarray(Image.open(f"{PACK}/{name}_底色.jpg").convert("RGB").resize((s, s), Image.BOX), np.uint8)
        o = np.asarray(Image.open(f"{PACK}/{name}_遮挡粗糙金属.jpg").convert("RGB").resize((s, s), Image.BOX), np.uint8)[..., 0]
        _tex[name] = (a, o, c)
    return _tex[name]


def tube(P, r=0.014, k=7):
    """一根绳：折线 → 细管。"""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    a = np.cross(T, [0.0, 1.0, 0.0])
    a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
    b = np.cross(T, a)
    q = np.arange(k) / k * 2 * np.pi
    V = (P[:, None] + r * (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None])).reshape(-1, 3)
    F = []
    for i in range(len(P) - 1):
        for j in range(k):
            A, B, C, D = i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j
            F += [(A, B, C), (A, C, D)]
    return V, np.array(F)


def ropeline(P, slack=0.0, n=20):
    """一串点连成一根绳；slack > 0 的段往下垂。"""
    out = []
    for A, B in zip(P[:-1], P[1:]):
        u = np.linspace(0, 1, n)[:, None]
        q = np.asarray(A) * (1 - u) + np.asarray(B) * u
        q[:, 2] -= (4 * u * (1 - u))[:, 0] * slack * np.linalg.norm(np.asarray(A) - B)
        out.append(q if not out else q[1:])
    return np.vstack(out)


PROP = {"檐钩": 1.6 / 993.0, "蜡刺": 1.7 / 807.0, "飞羽": 1.0 / 934.6}


def prop(name, pos=(0, 0, 0), R=None, scale=1.0, base=None):
    """摆一件道具：pos 是它的根（檐钩 = 挂点，蜡刺 = 贴地的中心，飞羽 = 尖）。回 (V, F, UV, 贴图名)。"""
    z = np.load(f"{PACK}/{name}.npz")
    V = z["V"].astype(float)
    o = {"檐钩": (0, 0, V[:, 2].max()), "蜡刺": (0, 0, 148.0), "飞羽": (0, 0, V[:, 2].max())}[name] if base is None else base
    V = (V - o) * PROP[name] * scale
    if R is not None:
        V = V @ np.asarray(R).T
    return V + np.asarray(pos, float), z["F"], z["UV"], name


def figure(r, st, yaw=0.0, pitch=0.0, w=600, h=600, cx=0.0, cz=1.75, ppm=150.0, flat=True, bg=(150, 153, 156), key=(-0.42, -0.42, 0.80),
           ss=2, extra=(), layer=False, ground=True, rope=0.014):
    """st 是 Move.build() 的一帧。extra 是再加的网格 [(V, F, 亮度 0..1)]。layer=True 回 RGBA。"""
    V, F, U, M = [r.skin(st)], [r.F], [r.UV], [r.mat.astype(int)]
    n = len(V[0])

    def add(v, f, uv, m):
        nonlocal n
        V.append(v), F.append(f + n), U.append(uv), M.append(np.full(len(f), m))
        n += len(v)

    if st["lance"]["show"]:
        add(r.lance(st), r.LF, r.LUV, 3)
    for P, slack in st.get("rope", []):
        v, f = tube(ropeline(P, slack), r=rope)
        add(v, f, np.full((len(v), 2), 0.05), 4)
    names = ["身体", "骨", "蜡布", "长枪", None, None]
    for q in extra:
        if len(q) == 4:  # 道具：带贴图
            names.append(q[3])
            add(np.asarray(q[0], float), q[1], q[2], len(names) - 1)
        else:
            add(np.asarray(q[0], float), np.asarray(q[1]), np.full((len(q[0]), 2), float(q[2])), 5)
    V, F, U, M = np.vstack(V).astype(np.float32), np.vstack(F), np.vstack(U), np.concatenate(M)
    Q = np.c_[F, F[:, 2]].astype(np.int32)
    s = Shot(V, Q, yaw=yaw, pitch=pitch, W=w, H=h, cx=cx, cz=cz, scale=ppm, ss=ss)
    N = s.attr(normals(V, Q))
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    N = N @ s.R.T  # 视图坐标：右、上、往里
    N *= np.where(N[:, 2:] > 0, -1, 1)
    k = np.array([key[0], key[2], key[1]], float)
    k /= np.linalg.norm(k)
    d = np.clip(N @ k, 0, 1)
    uv = s.attr(U)
    m = M[s.T[s.hit] // 2]
    alb, ao, tint = np.zeros(len(m)), np.ones(len(m)), np.full((len(m), 3), 0.05)
    for j, nm in enumerate(names):
        q = m == j
        if nm and q.any():
            a, o, c3 = tex(nm)
            S = a.shape[0]
            x = np.clip((uv[q, 0] * S).astype(int), 0, S - 1)
            y = np.clip(((1 - uv[q, 1]) * S).astype(int), 0, S - 1)
            alb[q], ao[q], tint[q] = a[y, x] / 255.0, o[y, x] / 255.0, c3[y, x] / 255.0
    q = (m == 4) | (m == 5)
    alb[q] = uv[q, 0]
    lit = alb ** 0.8 * (0.30 + 0.85 * d) * (0.45 + 0.55 * ao)
    if flat == "fog":  # 贴到有雾的场景里用：雾从背后和头顶兜过来，边上泛一圈灰，再压成几层色阶
        up = 0.5 + 0.5 * N[:, 1]
        edge = np.clip(1 - np.abs(N[:, 2]), 0, 1) ** 2.2
        L = np.maximum(alb, 0.03) ** 0.92 * ((0.16 + 0.42 * up ** 1.4) * (0.35 + 0.65 * ao) + 0.62 * d ** 1.3 * (0.5 + 0.5 * ao)) + edge * (0.025 + 0.16 * alb) * (0.35 + 0.65 * up)
        g = np.clip(L, 0, 1) ** (1 / 1.5) * 9.0
        g = (np.floor(g) + smoothstep((g - np.floor(g) - 0.30) / 0.40)) / 9.0  # 九层，层与层之间留一点软边
        hue = tint / np.maximum(tint.max(1, keepdims=True), 1e-3)
        hue = 1 - (1 - hue) * 0.75
        cold = np.array([0.93, 0.97, 1.05])
        k_ = np.clip(g * 1.6, 0, 1)[:, None]
        col = 255 * np.clip((0.045 + 0.90 * g)[:, None] * (hue * k_ + cold * (1 - k_)), 0, 1)
    elif flat:
        t = np.digitize(lit, (0.085, 0.20, 0.36, 0.58))
        col = TONES[t]
    else:
        col = 255 * np.clip(lit * 1.15, 0, 1)[:, None] ** 0.9 * np.array([1.0, 0.985, 0.95])
    if layer:
        rgb, a = s.image(col, bg=(0, 0, 0)).astype(float), s.image(np.full((len(m), 3), 255.0), bg=(0, 0, 0))[..., 0]
        rgb = np.where(a[..., None] > 0, rgb * 255 / np.maximum(a[..., None], 1), 0).clip(0, 255)
        return np.dstack([rgb, a]).astype(np.uint8)
    im = s.image(col, bg=bg)
    if ground and yaw is not None and abs(pitch) < 1:
        y = int(round(h / 2 + cz * ppm))
        if 0 <= y < h:
            im[y : y + 2][:, :] = np.minimum(im[y : y + 2], 70)
            im[y + 2 :] = (im[y + 2 :] * 0.82).astype(np.uint8)
    return im
