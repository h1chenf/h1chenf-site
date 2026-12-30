"""把一条动作换到另一副身子上。

    python 换模型.py 新模型.glb 动作.bin 出.bin [--母本 骨架_母本.json] [--修正 修正.json]

动作.bin 是 figure.gd 那种排法：一格 31 根骨头 × 7 个数（位置 xyz、朝向 xyzw，都相对父骨头）再加两只拳头；旁边同名的 .json 里有
  x        人每一格往前走到哪（米）
  contact  {"R": [[从,到],…], "L": …}   脚哪几格踩着地（脚跟碰地起、脚尖离地止，两头都算）
  held     [[从第几格, 1 在手里 / 0 在背上], …]
  stow     刀背着不动时相对 chest 在哪、朝哪；slide  要拔的时候刀顺着自己往上蹿多少米（背上那几格刀在哪，都照原来一格一格的来）
  grip_l   [[从,到],…]                  左手哪几格也握着刀
  keep     true                         人走多远照旧，不跟着腿长变（整套换进游戏用这个，手感的数都不用动）
新模型只要有那 31 根骨头（名字一样；次序、骨头自己的轴、站着还是张着胳膊都可以不同，多出来的骨头不管），脚踩在 y=0，脸朝 +x。

怎么换：
  身子、胳膊  照原来每根骨头在世界里转了多少，不照位置，所以高矮不同也是同一个姿势；胳膊、脖子先把两副身子原来的站法对齐
  腿          胯、脚按腿长比例挪，踩住的脚钉死在地上，再反算膝盖；步子跟着腿长变，所以走的快慢也跟着变，新的 x 写在出.json 里
  刀          背着的时候跟胸口走，拿着的时候跟右手走；握上和放回去那一下，手一定够到刀柄
  循环        json 里写着 loop 的，接成三圈换再取中间一圈，头尾接得上（拿来当库用时叫 whole，别直接叫 convert）
修正.json（可以没有）：{"head": -3, "neck": 2, "clip": [x, y, z], "arm": 5}  某根骨头再往前低几度、刀背着不动时在胸口的哪儿（引擎坐标，相对 chest 骨，米；往上蹿的那几格跟着一起挪）、两条胳膊再往外张几度。每副模型一张。"""
import json, os, struct, sys
import numpy as np

MAIN = {"uarm": "farm", "farm": "hand", "thigh": "shin", "shin": "foot"}            # 这几根按“指着谁”对齐
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
smooth = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))
mv = lambda R, v: np.einsum("...ij,...j->...i", R, v)


def mat(q):
    x, y, z, w = np.moveaxis(unit(np.asarray(q, float)), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def quat(R):
    R = np.asarray(R, float); K = np.empty((len(R), 4, 4)); a, b, c = R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]
    K[:, 0, 0], K[:, 1, 1], K[:, 2, 2], K[:, 3, 3] = a - b - c, b - a - c, c - a - b, a + b + c
    K[:, 0, 1] = K[:, 1, 0] = R[:, 0, 1] + R[:, 1, 0]; K[:, 0, 2] = K[:, 2, 0] = R[:, 0, 2] + R[:, 2, 0]; K[:, 1, 2] = K[:, 2, 1] = R[:, 1, 2] + R[:, 2, 1]
    K[:, 0, 3] = K[:, 3, 0] = R[:, 2, 1] - R[:, 1, 2]; K[:, 1, 3] = K[:, 3, 1] = R[:, 0, 2] - R[:, 2, 0]; K[:, 2, 3] = K[:, 3, 2] = R[:, 1, 0] - R[:, 0, 1]
    q = np.linalg.eigh(K / 3.0)[1][:, :, 3]; s = np.sign(np.einsum("ij,ij->i", q[1:], q[:-1])); q[1:] *= np.cumprod(np.where(s == 0, 1, s))[:, None]; return q * (1.0 if q[0, 3] >= 0 else -1.0)


def between(a, b):
    """最省事地把 a 转到 b（一串）。"""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = (a * b).sum(-1)[..., None, None]; z = np.zeros(v.shape[:-1])
    K = np.stack([np.stack([z, -v[..., 2], v[..., 1]], -1), np.stack([v[..., 2], z, -v[..., 0]], -1), np.stack([-v[..., 1], v[..., 0], z], -1)], -2)
    return np.eye(3) + K + K @ K / np.maximum(1 + c, 1e-6)


def slerp(A, B, w):
    """A → B 走 w 成（一串）。"""
    D = np.swapaxes(A, -1, -2) @ B; an = np.arccos(np.clip((np.trace(D, axis1=-2, axis2=-1) - 1) / 2, -1, 1)); ax = np.stack([D[..., 2, 1] - D[..., 1, 2], D[..., 0, 2] - D[..., 2, 0], D[..., 1, 0] - D[..., 0, 1]], -1); ax = unit(ax); t = an * w
    z = np.zeros(t.shape); K = np.stack([np.stack([z, -ax[..., 2], ax[..., 1]], -1), np.stack([ax[..., 2], z, -ax[..., 0]], -1), np.stack([-ax[..., 1], ax[..., 0], z], -1)], -2)
    return A @ (np.eye(3) + np.sin(t)[..., None, None] * K + (1 - np.cos(t))[..., None, None] * K @ K)


class Skel:
    """一副骨架原来站着的样子：名字、父骨头、每根相对父骨头在哪朝哪，和世界里的。"""

    def __init__(s, names, par, t, R, base=None):
        s.names, s.par, s.t, s.R = list(names), list(par), np.asarray(t, float), np.asarray(R, float); s.i = {n: k for k, n in enumerate(s.names)}
        s.base = np.eye(4) if base is None else np.asarray(base, float); s.order = []                # 父骨头排在前面
        while len(s.order) < len(s.names): s.order += [k for k in range(len(s.names)) if k not in s.order and (s.par[k] < 0 or s.par[k] in s.order)]
        s.p, s.r = [q[0] for q in s.fk(s.t[None], s.R[None])]

    def fk(s, t, R):
        P, Q = np.zeros(t.shape), np.zeros(R.shape); b = unit(s.base[:3, :3].T).T
        for k in s.order:
            m = s.par[k]
            if m < 0: P[:, k], Q[:, k] = mv(s.base[:3, :3], t[:, k]) + s.base[:3, 3], b @ R[:, k]
            else: P[:, k], Q[:, k] = P[:, m] + mv(Q[:, m], t[:, k] * s.scale), Q[:, m] @ R[:, k]
        return P, Q

    @property
    def scale(s): return float(np.linalg.norm(s.base[:3, 0]))

    @staticmethod
    def glb(path):
        b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n].decode("utf-8")); N = g["nodes"]; J = g["skins"][0]["joints"]; up = {c: k for k, q in enumerate(N) for c in q.get("children", [])}
        def loc(q):
            M = np.eye(4)
            if "matrix" in q: return np.array(q["matrix"], float).reshape(4, 4).T
            M[:3, :3] = mat(q.get("rotation", [0, 0, 0, 1])) * np.array(q.get("scale", [1, 1, 1]), float); M[:3, 3] = q.get("translation", [0, 0, 0]); return M
        par = []
        for j in J:
            k = up.get(j)
            while k is not None and k not in J: k = up.get(k)
            par.append(-1 if k is None else J.index(k))
        root = J[par.index(-1)]; base, k = np.eye(4), up.get(root)
        while k is not None: base, k = loc(N[k]) @ base, up.get(k)
        M = [loc(N[j]) for j in J]; return Skel([N[j]["name"] for j in J], par, [m[:3, 3] for m in M], [unit(m[:3, :3].T).T for m in M], base)

    @staticmethod
    def load(path):
        if path.endswith(".glb"): return Skel.glb(path)
        q = json.load(open(path, encoding="utf-8")); return Skel(q["bones"], q["par"], q["t"], mat(np.array(q["q"])))

    def dump(s, path): json.dump(dict(bones=s.names, par=[int(p) for p in s.par], t=np.round(s.t, 6).tolist(), q=np.round(np.array([quat(r[None])[0] for r in s.R]), 7).tolist()), open(path, "w", encoding="utf-8"), ensure_ascii=False)


class Foot:
    """一只脚原来站着时，脚跟、脚掌根、脚尖在脚踝的哪儿（世界朝向）。"""

    def __init__(s, k, sd):
        a, t = k.p[k.i["foot_" + sd]], k.p[k.i["toe_" + sd]]; f = unit(np.array([t[0] - a[0], 0, t[2] - a[2]])); L = np.linalg.norm((t - a)[[0, 2]]); s.f, s.L, s.high = f, L, a[1]
        s.ball = np.array([t[0], 0, t[2]]) - a; s.heel = s.ball - f * (L * 1.478); s.toe0 = t - a; s.tip = np.array([t[0], 0, t[2]]) + f * (L * 0.70) - t     # 0.17 / 0.115、0.08 / 0.115：主角脚的比例

    def low(s, Rf, Rt): return np.minimum(np.minimum(mv(Rf, s.heel)[:, 1], mv(Rf, s.ball)[:, 1]), (mv(Rf, s.toe0) + mv(Rt, s.tip))[:, 1])                    # 最低点比脚踝低多少（负的）


def two(S, E, W, R1, R2, to):
    """两节骨头够到 to：弯的那个面不变。给回转过的两节朝向、肘（膝）在哪、够不着多少。"""
    a, b = np.linalg.norm(E - S, axis=1), np.linalg.norm(W - E, axis=1); v = to - S; D = np.linalg.norm(v, axis=1); m = (a + b) * 0.9985; n = unit(v); D2 = np.clip(D, np.abs(a - b) + 0.01, m); p = E - S; p = unit(p - n * (p * n).sum(1)[:, None]); x = (a * a - b * b + D2 * D2) / (2 * D2); h = np.sqrt(np.maximum(0, a * a - x * x))
    K = S + n * x[:, None] + p * h[:, None]; M1 = between(E - S, K - S); M2 = between(mv(M1, W - E), S + n * D2[:, None] - K); return M1 @ R1, M2 @ M1 @ R2, K, np.maximum(0, D - m)


def runs(marks, n):
    on = np.zeros(n, bool)
    for a, b in marks or []: on[max(0, int(a)):int(b) + 1] = True
    return on


def ramp(marks, n, a, b):
    """这几段里是 1，前 a 格升上来，后 b 格降下去。"""
    t = np.arange(n); w = np.zeros(n)
    for p, q in marks or []: w = np.maximum(w, smooth((t - p + a) / max(a, 1)) * smooth((q + b - t) / max(b, 1)))
    return w


def widest(x, k): return np.array([x[max(0, i - k):i + k + 1].max() for i in range(len(x))])


def blur(x, k):
    if k < 1: return x
    w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum(); y = np.pad(x, [(k, k)] + [(0, 0)] * (x.ndim - 1), "edge"); return np.stack([np.convolve(c, w, "valid") for c in y.reshape(len(y), -1).T], 1).reshape(x.shape)


def convert(src, dst, D, J, fix=None):
    """D：[格, 31*7+2]；J：同名 json。给回新的 D、J 和查过的数。"""
    fix = fix or {}; n = len(D); ns = len(src.names); A = D[:, :ns * 7].reshape(n, ns, 7).astype(float); x = np.asarray(J.get("x", np.zeros(n)), float); P, Q = src.fk(A[..., :3], mat(A[..., 3:])); P = P + np.stack([x, 0 * x, 0 * x], 1)[:, None]
    si, di = src.i, dst.i; miss = [b for b in src.names if b not in di]
    if miss: raise SystemExit("新模型缺骨头：" + "、".join(miss))
    legs = lambda k: np.mean([np.linalg.norm(k.p[k.i["thigh_" + s]] - k.p[k.i["shin_" + s]]) + np.linalg.norm(k.p[k.i["shin_" + s]] - k.p[k.i["foot_" + s]]) for s in "RL"]); wide = lambda k: abs(k.p[k.i["thigh_R"]][2] - k.p[k.i["thigh_L"]][2])
    k, kw = legs(dst) / legs(src), wide(dst) / wide(src); trunk = lambda q: np.linalg.norm(q.p[q.i["neck"]] - q.p[q.i["hips"]]); kt = trunk(dst) / trunk(src)
    kx = 1.0 if J.get("keep") else k; gx = np.stack([x * (kx - k), 0 * x, 0 * x], 1)                      # keep：人一共走多远照旧（游戏里的步子、快慢都不变），差的那一点让腿去够
    turn = lambda deg: np.array([[np.cos(np.radians(deg)), np.sin(np.radians(deg)), 0], [-np.sin(np.radians(deg)), np.cos(np.radians(deg)), 0], [0, 0, 1]])                  # 往前低几度
    # 每根骨头在世界里从原来站姿转了多少，乘到新身子上
    G = np.zeros((n, len(dst.names), 3, 3)); al = {}
    for b in src.names:
        h, _, sd = b.partition("_"); ref = np.eye(3)
        if h in MAIN: c = MAIN[h] + "_" + sd; ref = between(dst.p[di[c]] - dst.p[di[b]], src.p[si[c]] - src.p[si[b]])
        elif h == "hand": ref = al["farm_" + sd]
        elif h == "neck": ref = between(dst.p[di["head"]] - dst.p[di["neck"]], src.p[si["head"]] - src.p[si["neck"]])
        al[b] = ref; G[:, di[b]] = turn(fix.get(b, 0.0)) @ Q[:, si[b]] @ src.r[si[b]].T @ ref @ dst.r[di[b]]
    if fix.get("arm"):
        for sd, sg in (("R", 1), ("L", -1)):
            c, s_ = np.cos(np.radians(fix["arm"])), np.sin(np.radians(fix["arm"])) * sg; Rc = G[:, di["chest"]] @ dst.r[di["chest"]].T; M = Rc @ np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]]) @ np.swapaxes(Rc, 1, 2)
            for b in ("uarm_", "farm_", "hand_"): G[:, di[b + sd]] = M @ G[:, di[b + sd]]
    rest = lambda b, m: dst.p[di[b]] - dst.p[di[m]]; turned = lambda b: G[:, di[b]] @ dst.r[di[b]].T; put = lambda b, m, H: H[m] + mv(turned(m), rest(b, m))
    # 脚：踩住的钉死，迈步的照原来，两头接上
    T, over = {}, {}; hc = lambda K, i_, p: (p[:, i_["thigh_R"]] + p[:, i_["thigh_L"]]) / 2; Hs = hc(src, si, P); shift = np.zeros(3)
    c = (dst.p[di["thigh_R"]] + dst.p[di["thigh_L"]]) / 2 - dst.p[di["hips"]]; joint = lambda sd: Hs * k + gx + mv(turned("hips"), rest("thigh_" + sd, "hips") - c)            # 新身子的胯骨头在哪
    ah = np.mean([Foot(dst, s).high - k * Foot(src, s).high for s in "RL"]); slip = {}
    for sd in "RL":
        fs, fd = Foot(src, sd), Foot(dst, sd); Fs = Q[:, si["foot_" + sd]] @ src.r[si["foot_" + sd]].T; Ts = Q[:, si["toe_" + sd]] @ src.r[si["toe_" + sd]].T; Fd, Td = turned("foot_" + sd), turned("toe_" + sd); an = P[:, si["foot_" + sd]]
        pitch = np.degrees(np.arcsin(np.clip(mv(Fs, fs.f)[:, 1], -1, 1))); clear = np.maximum(0, an[:, 1] + fs.low(Fs, Ts)) * k; y = clear - fd.low(Fd, Td); path = joint(sd) + (an - P[:, si["thigh_" + sd]]) * k; out = path.copy(); on = np.zeros(n, bool); segs = J.get("contact", {}).get(sd)
        if segs is None:                                          # 没标：又低又慢就算踩着
            v = np.linalg.norm(np.gradient(an + mv(Fs, fs.ball), axis=0), axis=1); q = (clear < 0.012) & (v < 0.006); e = np.flatnonzero(np.diff(np.r_[0, q, 0])); segs = [[a, b - 1] for a, b in zip(e[::2], e[1::2]) if b - a > 3]
        for a, b in segs:
            a, b = int(a), min(int(b), n - 1); q = np.arange(a, b + 1); flat = q[np.abs(pitch[q]) < 3]; flat = flat if len(flat) else q; spot = np.median((path + mv(Fd, fd.ball))[flat], 0) * np.array([1, 0, 1]); yaw = Fd[flat[len(flat) // 2]]; heel = spot + mv(yaw, fd.heel - fd.ball) * np.array([1, 0, 1]); u = smooth(pitch[q] / 2.0)[:, None]
            out[q] = (spot - mv(Fd[q], fd.ball)) * (1 - u) + (heel - mv(Fd[q], fd.heel)) * u; on[q] = True
        off = out - path; e = np.flatnonzero(np.diff(np.r_[1, on, 1].astype(int)))
        for a, b in zip(e[::2], e[1::2]):                         # 迈步那几格
            l, r_ = (off[a - 1] if a > 0 else off[min(b, n - 1)]), (off[b] if b < n else off[a - 1] if a > 0 else 0); u = smooth((np.arange(a, b) - a + 1) / (b - a + 1))[:, None]; out[a:b] = path[a:b] + l * (1 - u) + r_ * u
        out[:, 1] = y; T[sd] = (out, Fd, Td, on, pitch, fd)
    shift = np.array([0, ah, 0]); H = {}; Hc = Hs * k + gx + shift; need = np.zeros(n)
    for sd in "RL":                                              # 踩着的腿够不着就把胯压低一点
        L = np.linalg.norm(rest("shin_" + sd, "thigh_" + sd)) + np.linalg.norm(rest("foot_" + sd, "shin_" + sd)); h = Hc - mv(turned("hips"), c) + mv(turned("hips"), rest("thigh_" + sd, "hips")); d = T[sd][0] - h; flat = np.hypot(d[:, 0], d[:, 2]); m = L * 0.997; need = np.maximum(need, np.where(T[sd][3], -d[:, 1] - np.sqrt(np.maximum(0, m * m - flat ** 2)), 0))
    need = blur(widest(np.maximum(need, 0), 8), 8); Hc = Hc - np.array([0, 1, 0]) * need[:, None]
    H["root"] = np.stack([x * kx, 0 * x, 0 * x], 1) if "root" in di else None; H["hips"] = Hc - mv(turned("hips"), c); H["spine"] = put("spine", "hips", H); H["chest"] = put("chest", "spine", H); H["neck"] = put("neck", "chest", H); H["head"] = put("head", "neck", H)
    for sd in "RL":
        t, s_, f = "thigh_" + sd, "shin_" + sd, "foot_" + sd; H[t] = put(t, "hips", H); E = H[t] + mv(turned(t), rest(s_, t)); W = E + mv(turned(s_), rest(f, s_)); G[:, di[t]], G[:, di[s_]], H[s_], over[sd] = two(H[t], E, W, G[:, di[t]], G[:, di[s_]], T[sd][0]); H[f] = put(f, s_, H); H["toe_" + sd] = put("toe_" + sd, f, H)
        for b, m in (("shoulder_", "chest"), ("uarm_", "shoulder_"), ("farm_", "uarm_"), ("hand_", "farm_")): H[b + sd] = put(b + sd, m if m == "chest" else m + sd, H)
    # 刀
    sw, hr, ch = si["sword"], si["hand_R"], si["chest"]; held = np.zeros(n, int); hv = J.get("held", [[0, 1]])
    for a, v in hv: held[int(a):] = v
    inv = lambda R: np.swapaxes(R, 1, 2); rot = lambda b: Q[:, si[b]] @ src.r[si[b]].T
    relR, relP = inv(rot("hand_R")) @ Q[:, sw], mv(inv(rot("hand_R")), P[:, sw] - P[:, hr]); backR, backP = inv(rot("chest")) @ Q[:, sw], mv(inv(rot("chest")), P[:, sw] - P[:, ch])
    B0 = np.array(fix["clip"], float) if fix.get("clip") else None; at0 = src.r[ch] @ np.array(J["stow"]["at"], float) if J.get("stow") else backP[int(np.argmin(held))]; clipP = backP * kt + (0 if B0 is None else B0 - at0 * kt); Cd = turned("chest"); clip = (H["chest"] + mv(Cd, clipP), Cd @ backR); lag = {}
    ks = al["hand_R"]; Hd = lambda: G[:, di["hand_R"]] @ (ks @ dst.r[di["hand_R"]]).T                  # 新身子的手，换算成原来那只手的朝向
    turns = [int(a) for a, _ in hv[1:]]
    if turns:                                                    # 握上、放回去：手要够到背上的刀柄；前后慢慢匀进去
        pos, ori = np.zeros((n, 3)), Hd(); Wd = H["hand_R"].copy(); base = Wd.copy(); W0 = np.zeros(n)
        for g in turns:
            into = held[g] == 1; w = ramp([[g - 10, g + 16]] if into else [[g - 18, g + 10]], n, 34, 34); wantR = clip[1][g] @ relR[g].T; wantP = clip[0][g] - wantR @ relP[g]; dP = Cd[g].T @ (wantP - base[g]); dR = Cd[g].T @ wantR @ ori[g].T @ Cd[g]; Wd += mv(Cd, np.broadcast_to(dP, (n, 3))) * w[:, None]; ori = slerp(ori, Cd @ dR @ inv(Cd) @ ori, w); W0 = np.maximum(W0, w)
        R1, R2, K_, o_ = two(H["uarm_R"], H["farm_R"], H["hand_R"], G[:, di["uarm_R"]], G[:, di["farm_R"]], Wd); use = (W0 > 0)[:, None, None]; G[:, di["uarm_R"]] = np.where(use, R1, G[:, di["uarm_R"]]); G[:, di["farm_R"]] = np.where(use, R2, G[:, di["farm_R"]]); G[:, di["hand_R"]] = ori @ ks @ dst.r[di["hand_R"]]; H["farm_R"] = put("farm_R", "uarm_R", H); H["hand_R"] = put("hand_R", "farm_R", H)
        for g in turns: lag[g] = float(np.linalg.norm((H["hand_R"] + mv(Hd(), relP))[g] - clip[0][g]))
    S = Hd(); inP, inR = H["hand_R"] + mv(S, relP), S @ relR; hm = held[:, None] == 1; H["sword"] = np.where(hm, inP, clip[0]); G[:, di["sword"]] = np.where(hm[..., None], inR, clip[1])
    gl = J.get("grip_l")
    if gl:                                                       # 左手也握着：照原来握在刀柄的哪儿
        w = ramp(gl, n, 5, 5); hl = si["hand_L"]; rP = mv(inv(Q[:, sw]), P[:, hl] - P[:, sw]); rR = inv(Q[:, sw]) @ rot("hand_L"); wantP = H["sword"] + mv(G[:, di["sword"]], rP); kl = al["hand_L"] @ dst.r[di["hand_L"]]; wantR = G[:, di["sword"]] @ rR @ kl
        R1, R2, K_, o_ = two(H["uarm_L"], H["farm_L"], H["hand_L"], G[:, di["uarm_L"]], G[:, di["farm_L"]], H["hand_L"] * (1 - w[:, None]) + wantP * w[:, None]); use = (w > 0)[:, None, None]; G[:, di["uarm_L"]] = np.where(use, R1, G[:, di["uarm_L"]]); G[:, di["farm_L"]] = np.where(use, R2, G[:, di["farm_L"]]); G[:, di["hand_L"]] = slerp(G[:, di["hand_L"]], wantR, w); H["farm_L"] = put("farm_L", "uarm_L", H); H["hand_L"] = put("hand_L", "farm_L", H)
    # 写回去：每根骨头相对父骨头
    out = np.zeros((n, len(dst.names), 7)); xs = x * kx; bi = np.linalg.inv(dst.base); b0 = unit(dst.base[:3, :3].T).T; go = np.stack([xs, 0 * xs, 0 * xs], 1); W_ = np.zeros((n, len(dst.names), 3))
    for j in dst.order:
        b, m = dst.names[j], dst.par[j]; known = b in H and H[b] is not None
        if b not in si: G[:, j] = (G[:, m] if m >= 0 else np.broadcast_to(b0, (n, 3, 3))) @ dst.R[j]
        if b == "root": G[:, j] = np.broadcast_to(dst.r[j], (n, 3, 3)); W_[:, j] = dst.p[j] + go
        elif known: W_[:, j] = H[b]
        else: W_[:, j] = W_[:, m] + mv(G[:, m], dst.t[j] * dst.scale)
        if m < 0: loc = mv(bi[:3, :3], W_[:, j] - go) + bi[:3, 3]; R = b0.T @ G[:, j]
        else: loc = mv(inv(G[:, m]), W_[:, j] - W_[:, m]) / dst.scale; R = inv(G[:, m]) @ G[:, j]
        out[:, j, :3], out[:, j, 3:] = loc, quat(R)
    if J.get("_debug"): J["_debug"].update(W=W_, G=G)
    new = np.concatenate([out.reshape(n, -1), D[:, ns * 7:ns * 7 + 2]], 1).astype(np.float32); N = {q: v for q, v in J.items() if not q.startswith("_")}; N["x"] = [round(float(v), 5) for v in xs]
    for q in ("step", "speed"):
        if q in N: N[q] = round(float(N[q]) * kx, 5)
    N["bones"] = dst.names
    if "cam" in J: N["cam"] = [round(float(v) * kx, 5) for v in J["cam"]]
    if J.get("stow"): sw0 = at0; new0 = B0 if B0 is not None else sw0 * kt; bR = src.r[ch] @ mat(np.array([J["stow"]["quat"]], float))[0]      # 刀收着、没往上蹿的时候在胸口上的位置
    elif (held == 0).any(): a = int(np.argmin(held)); sw0, new0, bR = backP[a], clipP[a], backR[a]
    else: sw0 = None
    if J.get("slide"): N["slide"] = round(float(J["slide"]) * kt, 4)
    rb = dst.r[di["chest"]].T
    if sw0 is not None: N["stow"] = dict(bone="chest", at=[round(float(v), 5) for v in rb @ new0], quat=[round(float(v), 6) for v in quat((rb @ bR)[None])[0]])
    if J.get("sheath") and sw0 is not None:                     # 背上那一小截扣（试拍用）：跟着刀在背上的位置走
        s0 = src.r[ch] @ np.array(J["sheath"]["at"]); N["sheath"] = dict(J["sheath"], at=[round(float(v), 5) for v in rb @ (new0 + (s0 - sw0))], dir=[round(float(v), 5) for v in rb @ src.r[ch] @ np.array(J["sheath"]["dir"])], edge=[round(float(v), 5) for v in rb @ src.r[ch] @ np.array(J["sheath"]["edge"])])
    was = {q: float(np.linalg.norm(np.diff(P[:, si[q]], 2, axis=0), axis=1).max()) * 100 for q, _ in FAST} if n > 2 else {}
    return new, N, check(dst, W_, G, J, T, over, need, lag, k, kw, kt, xs, held, was)


def whole(src, dst, D, J, fix=None):
    """convert 外头再包一层。循环的（json 里 loop 是 true）接成三圈换，取中间一圈：接头那一步本来是一步，单换一圈会被当成两步各钉各的，换到别的身子上每圈蹦一下。
    只有一两格的（站定）补到四格再换。"""
    n = len(D); J = dict(J); x = np.asarray(J.get("x", np.zeros(n)), float)
    if n < 4:
        q = 4 - n; end = lambda v: [[a, b + q if b >= n - 1 else b] for a, b in v]; K_ = dict(J, x=np.r_[x, [x[-1]] * q], contact={k: end(v) for k, v in J["contact"].items()} if "contact" in J else {k: [[0, 3]] for k in "RL"}, grip_l=end(J.get("grip_l") or []))
        if "cam" in J: K_["cam"] = list(J["cam"]) + [J["cam"][-1]] * q
        new, N, rep = convert(src, dst, np.concatenate([D, np.repeat(D[-1:], q, 0)]), K_, fix); a, m = 0, n
    elif J.get("loop"):
        go = float(J["step"]) if J.get("step") is not None else 2 * x[-1] - x[-2]; on = lambda v: [float(q) + c * go for c in range(3) for q in v]

        def around(v):                                            # 三圈的段接起来，头尾挨着的并成一段
            out = []
            for a, b in sorted([a + c * n, b + c * n] for c in range(3) for a, b in v): out[-1:] = [[out[-1][0], max(out[-1][1], b)]] if out and a <= out[-1][1] + 1 else (out[-1:] + [[a, b]])
            return out
        K_ = dict(J, x=on(x), held=[[a + c * n, v] for c in range(3) for a, v in J.get("held", [[0, 1]])], grip_l=around(J.get("grip_l") or []))
        K_["held"] = [q for i, q in enumerate(K_["held"]) if i == 0 or q[1] != K_["held"][i - 1][1]]
        if "contact" in J: K_["contact"] = {k: around(v) for k, v in J["contact"].items()}
        if "cam" in J: K_["cam"] = on(J["cam"])
        new, N, rep = convert(src, dst, np.concatenate([D] * 3), K_, fix); a, m = n, n; rep[0] = (None, rep[0][1].split("；")[0] + "；一圈走 %.2f 米" % (N["x"][2 * n] - N["x"][n]))
    else: return convert(src, dst, D, J, fix)
    x0 = N["x"][a]
    for q in ("x", "cam"):
        if q in N: N[q] = [round(v - x0, 5) for v in N[q][a:a + m]]
    for q in ("contact", "held", "grip_l"):
        N.pop(q, None)
        if q in J: N[q] = J[q]
    return new[a:a + m], N, rep


FAST = (("hips", 0.6), ("head", 0.6), ("hand_R", 2.0), ("hand_L", 1.5), ("foot_R", 1.5), ("foot_L", 1.5), ("shin_R", 1.6), ("shin_L", 1.6), ("farm_R", 2.0))            # 慢动作里每个关节一格最多蹿多少（厘米/格²）；动作本来就快的，按原来的一倍三算


def check(dst, W, G, J, T, over, need, lag, k, kw, kt, xs, held, was):
    i, R = dst.i, []; say = lambda ok, t: R.append((bool(ok), t)); turned = lambda b: G[:, i[b]] @ dst.r[i[b]].T; R.append((None, "腿长是原来的 %.2f 倍，胯宽 %.2f，上身 %.2f；一共走 %.2f 米" % (k, kw, kt, xs[-1] - xs[0]))); low = []
    for sd in "RL":
        out, Fd, Td, on, pitch, fd = T[sd]; a, F = W[:, i["foot_" + sd]], turned("foot_" + sd); heel, ball = a + mv(F, fd.heel), a + mv(F, fd.ball); w = 0.0; e = np.flatnonzero(np.diff(np.r_[0, on, 0].astype(int)))
        for p, q in zip(e[::2], e[1::2]):
            t = np.arange(p, q)
            for m, c in ((pitch[t] > 2.0, heel), (pitch[t] <= 0.0, ball)):
                if m.sum() > 2: w = max(w, np.linalg.norm((c[t[m]] - np.median(c[t[m]], 0))[:, [0, 2]], axis=1).max())
        low.append((a[:, 1] + fd.low(F, turned("toe_" + sd))).min()); say(w < 0.008, "%s脚踩住时最多滑 %.2f 厘米" % ("右左"["RL".index(sd)], w * 100)); say(np.where(on, over[sd], 0).max() < 0.004 and over[sd].max() < 0.015, "%s腿够不着 %.2f 厘米%s" % ("右左"["RL".index(sd)], over[sd].max() * 100, "（脚在半空，看不出来）" if over[sd].max() >= 0.004 > np.where(on, over[sd], 0).max() else ""))
    say(min(low) > -0.005, "脚底最低 %.2f 厘米" % (min(low) * 100)); R.append((None, "胯多压低了 %.1f 厘米" % (need.max() * 100)))
    for g, v in lag.items(): say(v < 0.012, "第 %d 格换手，手离刀柄 %.2f 厘米" % (g, v * 100))
    s = i["sword"]
    for g in lag: say(np.linalg.norm(W[g, s] - W[g - 1, s]) < 0.012, "第 %d 格换手，刀跳 %.2f 厘米" % (g, np.linalg.norm(W[g, s] - W[g - 1, s]) * 100))
    for b, lim in FAST: a = np.linalg.norm(np.diff(W[:, i[b]], 2, axis=0), axis=1) * 100; say(a.max() < max(lim, 1.3 * was.get(b, 0)) * max(1, k), "%s 最急 %.2f 厘米/格²（第 %d 格；原来 %.2f）" % (b, a.max(), a.argmax() + 1, was.get(b, 0)))
    say(np.isfinite(W).all() and np.isfinite(G).all(), "没有坏数"); return R


if __name__ == "__main__":
    a = sys.argv[1:]; here = os.path.dirname(os.path.abspath(__file__)); opt = lambda q, d: a[a.index(q) + 1] if q in a else d
    src = Skel.load(opt("--母本", os.path.join(here, "骨架_母本.json"))); dst = Skel.load(a[0]); D = np.fromfile(a[1], np.float32).reshape(-1, len(src.names) * 7 + 2); J = json.load(open(a[1][:-4] + ".json", encoding="utf-8")); fix = json.load(open(opt("--修正", ""), encoding="utf-8")) if "--修正" in a else {}
    new, N, rep = whole(src, dst, D, J, fix); new.tofile(a[2]); json.dump(N, open(a[2][:-4] + ".json", "w", encoding="utf-8"), ensure_ascii=False)
    for ok, t in rep: print("   " if ok is None else "过 " if ok else "不过", t)
    sys.exit(1 if any(ok is False for ok, _ in rep) else 0)
