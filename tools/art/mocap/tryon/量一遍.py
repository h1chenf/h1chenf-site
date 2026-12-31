"""把“演一遍.gd”记下来的每一格套上模型，量毛病。

    python 量一遍.py 模型.glb 记账文件夹 出文件夹 [--比 现在这副.json] [--存 现在这副.json] [--不量 鞋底最低,踩住的脚滑]

量什么（每样都说最糟的是哪一段、第几格；括号里是现在这副身子的数）：
  背着的时候  柄和环离头发、脖子的影子多远；刀陷进身子多深；刀和后背之间透出多宽一条光；刀从身前穿出来没有
  拿着的时候  刀陷进身子多深；手心离刀柄多远；举着、架着不怎么动的那几格，刀离头、脸的影子多远（挨上了，侧面看像从脸上长出来的）
  一直都量    刀尖扎进地里多深；小臂和手陷进衣服多深；腿从衣服里戳出来多少；鞋底陷地、悬空；踩住的脚滑不滑；手和刀尖一格最多挪多少
  站、走、跑  头往前探几度、背弓起来几厘米
看不见的不算毛病：他在游戏里是黑影子，陷在身子里头、不露出影子的那些只提一句。"""
import json, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode = True
import numba as nb
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

PX = 0.005                                                        # 影子一个小格几米
X0, Y0, NX, NY = -1.7, -0.35, 680, 560                            # 影子从胯后头几米、地底下几米画起，多宽多高（格）
GROUPS = ["头", "身子", "下摆", "右上臂", "右小臂", "左上臂", "左小臂", "右腿", "左腿", "柄", "刀身"]
OF = dict(head="头", neck="头", chest="身子", spine="身子", hips="身子", root="身子", shoulder_R="身子", shoulder_L="身子", uarm_R="右上臂", farm_R="右小臂", hand_R="右小臂", uarm_L="左上臂", farm_L="左小臂", hand_L="左小臂",
          **{b + "_" + s: ("右腿" if s == "R" else "左腿") for b in ("thigh", "shin", "foot", "toe") for s in "RL"})
G = {n: i for i, n in enumerate(GROUPS)}; BIT = {n: 1 << i for i, n in enumerate(GROUPS)}
CALM = ("站", "走", "跑")                                         # 一直看着的那几段，要求严


# ---------------- 模型 ----------------

def load(path):
    """模型里所有的点、面、跟哪几根骨头走、拳头怎么捏。"""
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n].decode("utf-8")); B = b[28 + n:]
    def acc(i):
        a = g["accessors"][i]; T = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5120: np.int8, 5122: np.int16}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]; z = np.dtype(T).itemsize * k
        def raw(view, off, count, T, k):
            v = g["bufferViews"][view]; o = v.get("byteOffset", 0) + off; z = np.dtype(T).itemsize * k; st = v.get("byteStride") or z
            return np.frombuffer(B, T, k * count, o).reshape(count, k) if st == z else np.stack([np.frombuffer(B, T, k, o + st * r) for r in range(count)])
        q = raw(a["bufferView"], a.get("byteOffset", 0), a["count"], T, k).copy() if "bufferView" in a else np.zeros((a["count"], k), T)
        if "sparse" in a: s = a["sparse"]; at = raw(s["indices"]["bufferView"], s["indices"].get("byteOffset", 0), s["count"], {5123: np.uint16, 5121: np.uint8, 5125: np.uint32}[s["indices"]["componentType"]], 1)[:, 0]; q[at] = raw(s["values"]["bufferView"], s["values"].get("byteOffset", 0), s["count"], T, k)
        return q / np.iinfo(T).max if a.get("normalized") else q
    skin = g["skins"][0]; joints = [g["nodes"][j]["name"] for j in skin["joints"]]; bind = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    V, W, I, F, M, Fi, Sl, name = [], [], [], [], [], [], [], []; off = 0
    for q in g["nodes"]:
        if "mesh" not in q or "skin" not in q: continue
        m = g["meshes"][q["mesh"]]
        for p in m["primitives"]:
            t = p["attributes"]; v = acc(t["POSITION"]).astype(float); w = [acc(t["WEIGHTS_0"]).astype(float)]; j = [acc(t["JOINTS_0"]).astype(int)]
            w += [acc(t["WEIGHTS_1"]).astype(float) if "WEIGHTS_1" in t else np.zeros((len(v), 4))]; j += [acc(t["JOINTS_1"]).astype(int) if "JOINTS_1" in t else np.zeros((len(v), 4), int)]
            tg = [acc(x["POSITION"]).astype(float) if "POSITION" in x else np.zeros((len(v), 3)) for x in p.get("targets", [])]; sl = tg.pop(0) if m["name"] == "m_holder" and tg else np.zeros((len(v), 3)); tg = (tg + [np.zeros((len(v), 3))] * 2)[:2]; Sl.append(sl)          # 背上托刀的薄皮（新身子第六版起），它的形状是刀拿走以后塌下去的样子，不是握拳
            V.append(v); W.append(np.concatenate(w, 1)); I.append(np.concatenate(j, 1)); Fi.append(np.stack(tg, 1)); F.append(acc(p["indices"]).reshape(-1, 3).astype(int) + off if "indices" in p else np.arange(len(v)).reshape(-1, 3) + off); name += [m["name"]] * len(F[-1]); off += len(v)
    V, W, I, F, Fi, Sl = (np.concatenate(q) for q in (V, W, I, F, Fi, Sl)); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    return dict(V=V, W=W, I=I, F=F, fist=Fi, slack=Sl, joints=joints, bind=bind, name=np.array(name))


def parts(m):
    """每个面归哪一块：看它的点最听哪根骨头的。刀分成柄（带环）和刀身。"""
    lab = np.array(m["joints"])[m["I"][np.arange(len(m["V"])), m["W"].argmax(1)]]; s = m["joints"].index("sword"); loc = m["V"] @ m["bind"][s][:3, :3].T + m["bind"][s][:3, 3]
    v = np.array([G["柄"] if b == "sword" and y < 0.083 else G["刀身"] if b == "sword" else G["下摆"] if b.startswith("skirt") else G[OF.get(b, "身子")] for b, y in zip(lab, loc[:, 1])]); f = v[m["F"]]
    out = np.where(f[:, 1] == f[:, 2], f[:, 1], f[:, 0]); out[(out == G["头"]) & (f != G["头"]).any(1)] = G["身子"]; sw = np.isin(f, (G["柄"], G["刀身"])); out[sw.any(1)] = np.where((loc[m["F"]][sw.any(1)][:, :, 1].mean(1) < 0.083), G["柄"], G["刀身"])
    p = pieces(m); sk = v == G["下摆"]; coat = [c for c in np.unique(p[sk]) if (sk & (p == c)).sum() > 20]; out[np.isin(p[m["F"][:, 0]], coat) & np.isin(out, (G["右腿"], G["左腿"]))] = G["下摆"]; return out, lab, loc        # 衣服的前片有的是跟着大腿走的：跟下摆连成一片的都算下摆，不算腿


def pieces(m):
    """每个点在哪一片上。挨在一起的点算同一个（接缝两边各有一个点）。"""
    u, k = np.unique(np.round(m["V"] * 1e4).astype(int), axis=0, return_inverse=True); k = k.ravel(); f = k[m["F"]]; return connected_components(coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(u), len(u))), directed=False)[1][k]


def sprinkle(V, F, gap):
    """面上匀匀地撒点：给回哪个面、三个角各占几成。"""
    a, b, c = (V[F[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; out, who = [], []
    for i, s in enumerate(area):
        k = max(1, int(np.ceil(np.sqrt(2 * s) / gap))); q = [(u + 1 / 3, v + 1 / 3) for u in range(k) for v in range(k - u)] + [(u + 2 / 3, v + 2 / 3) for u in range(k - 1) for v in range(k - 1 - u)]
        for u, v in q: out.append((1 - (u + v) / k, u / k, v / k)); who.append(i)
    return np.array(who), np.array(out)


@nb.njit(cache=True, fastmath=True)
def _skin(V, W, I, M):
    out = np.zeros((len(V), 3))
    for i in range(len(V)):
        for k in range(W.shape[1]):
            w = W[i, k]
            if w > 0:
                m = M[I[i, k]]
                for a in range(3): out[i, a] += w * (m[a, 0] * V[i, 0] + m[a, 1] * V[i, 1] + m[a, 2] * V[i, 2] + m[a, 3])
    return out


@nb.njit(cache=True, fastmath=True)
def _wind(Q, V, F):
    """每个点被这些面围了几圈：在里头是 1 上下，在外头是 0 上下。面有缺口、下摆底下敞着也认得出。"""
    out = np.zeros(len(Q))
    for i in range(len(Q)):
        s = 0.0
        for k in range(len(F)):
            ax, ay, az = V[F[k, 0], 0] - Q[i, 0], V[F[k, 0], 1] - Q[i, 1], V[F[k, 0], 2] - Q[i, 2]; bx, by, bz = V[F[k, 1], 0] - Q[i, 0], V[F[k, 1], 1] - Q[i, 1], V[F[k, 1], 2] - Q[i, 2]; cx, cy, cz = V[F[k, 2], 0] - Q[i, 0], V[F[k, 2], 1] - Q[i, 1], V[F[k, 2], 2] - Q[i, 2]
            la = np.sqrt(ax * ax + ay * ay + az * az); lb = np.sqrt(bx * bx + by * by + bz * bz); lc = np.sqrt(cx * cx + cy * cy + cz * cz)
            s += 2 * np.arctan2(ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx), la * lb * lc + (ax * bx + ay * by + az * bz) * lc + (bx * cx + by * cy + bz * cz) * la + (cx * ax + cy * ay + cz * az) * lb)
        out[i] = s / (4 * np.pi)
    return out


def tree(P): return cKDTree(P, leafsize=24, balanced_tree=False, compact_nodes=False)


def _near(Q, T, N, V, F):
    """每个点离一堆面上的点最近多远，要最小的那个；在面里头是负的。"""
    d, j = T.query(Q); x = Q - T.data[j]; s = (x * N[j]).sum(1); k = np.flatnonzero(s < 0); k = k[np.argsort(-d[k])][:40]
    if len(k): k = k[_wind(Q[k], V, F) > 0.5]                       # 看着在里头的，挑最深的几个再核一遍
    return -d[k].max() if len(k) else d.min()


@nb.njit(cache=True, fastmath=True)
def _paint(P, F, bit, img):
    """侧面看的影子：每个小格记着哪几块盖着它。"""
    ny, nx = img.shape
    for k in range(len(F)):
        ax, ay = P[F[k, 0], 0], P[F[k, 0], 1]; bx, by = P[F[k, 1], 0], P[F[k, 1], 1]; cx, cy = P[F[k, 2], 0], P[F[k, 2], 1]
        y0 = max(0, int(np.floor(min(ay, by, cy)))); y1 = min(ny - 1, int(np.floor(max(ay, by, cy))))
        for y in range(y0, y1 + 1):
            lo, hi = 1e9, -1e9; a, b = float(y), float(y + 1)                 # 这一行里三角形最左最右到哪儿：细的也不漏
            for (px, py, qx, qy) in ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay)):
                if a <= py <= b: lo = min(lo, px); hi = max(hi, px)
                for h in (a, b):
                    if (py < h) != (qy < h): x = px + (qx - px) * (h - py) / (qy - py); lo = min(lo, x); hi = max(hi, x)
            if hi >= lo:
                for x in range(max(0, int(np.floor(lo))), min(nx - 1, int(np.floor(hi))) + 1): img[y, x] |= bit[k]


@nb.njit(cache=True, fastmath=True)
def _gap(img, A, B):
    """两块影子最近隔几格，叠着是 0。"""
    a = np.zeros((img.size, 2), np.int32); b = np.zeros((img.size, 2), np.int32); na = 0; nc = 0
    for y in range(img.shape[0]):
        for x in range(img.shape[1]):
            v = img[y, x]
            if v & A and v & B: return 0.0
            if v & A: a[na, 0] = x; a[na, 1] = y; na += 1
            elif v & B: b[nc, 0] = x; b[nc, 1] = y; nc += 1
    best = 1e9
    for i in range(na):
        for j in range(nc):
            d = float((a[i, 0] - b[j, 0]) ** 2 + (a[i, 1] - b[j, 1]) ** 2)
            if d < best: best = d
    return np.sqrt(best) if best < 1e9 else 999.0


# ---------------- 一格 ----------------

def mats(L):
    """[31, 7] → 每根骨头的 3×4。"""
    x, y, z, w = L[:, 3], L[:, 4], L[:, 5], L[:, 6]; R = np.empty((len(L), 3, 4)); R[:, 0, 0] = 1 - 2 * (y * y + z * z); R[:, 0, 1] = 2 * (x * y - z * w); R[:, 0, 2] = 2 * (x * z + y * w); R[:, 1, 0] = 2 * (x * y + z * w); R[:, 1, 1] = 1 - 2 * (x * x + z * z); R[:, 1, 2] = 2 * (y * z - x * w)
    R[:, 2, 0] = 2 * (x * z - y * w); R[:, 2, 1] = 2 * (y * z + x * w); R[:, 2, 2] = 1 - 2 * (x * x + y * y); R[:, :, 3] = L[:, :3]; return R


class Body:
    def __init__(s, path):
        s.m = m = load(path); s.part, s.lab, s.loc = parts(m); s.at = {b: i for i, b in enumerate(m["joints"])}; s.bit = np.array([BIT[GROUPS[k]] for k in s.part], np.int32)
        F = m["F"]; body = np.flatnonzero(~np.isin(s.part, (G["柄"], G["刀身"]))); who, bc = sprinkle(m["V"], F[body], 0.025); s.sf, s.sb = body[who], bc; s.sg = s.part[s.sf]                                                                     # 身上撒的点
        s.tr = np.flatnonzero(np.isin(s.sg, (G["身子"], G["下摆"]))); s.arm = np.flatnonzero(np.isin(s.sg, (G["右小臂"], G["左小臂"]))); s.rarm = np.flatnonzero(s.sg == G["右小臂"]); s.larm = np.flatnonzero(s.sg == G["左小臂"])
        s.hard = np.flatnonzero(np.isin(s.sg, (G["头"], G["身子"], G["下摆"], G["左上臂"], G["左小臂"], G["右腿"], G["左腿"]))); s.soft = np.flatnonzero(np.isin(s.sg, (G["头"], G["身子"], G["下摆"])))
        s.fsoft = F[np.isin(s.part, (G["头"], G["身子"], G["下摆"]))]; s.fhard = F[~np.isin(s.part, (G["柄"], G["刀身"], G["右上臂"], G["右小臂"]))]; s.leg = np.flatnonzero(np.isin(s.sg, (G["右腿"], G["左腿"]))); s.cloth = np.flatnonzero(s.sg == G["下摆"]); s.each = np.linalg.norm(np.cross(m["V"][F[body][:, 1]] - m["V"][F[body][:, 0]], m["V"][F[body][:, 2]] - m["V"][F[body][:, 0]]), axis=1)[who] / 2 / np.bincount(who)[who] * 1e4
        sw = np.flatnonzero(np.isin(s.part, (G["柄"], G["刀身"]))); who, bc = sprinkle(m["V"], F[sw], 0.03); s.wf, s.wb = sw[who], bc; s.hiltf = s.part[s.wf] == G["柄"]
        s.sole = {d: np.flatnonzero(np.isin(s.lab, ("foot_" + d, "toe_" + d))) for d in "RL"}; s.fing = np.flatnonzero(s.lab == "hand_R"); s.swv = np.flatnonzero(s.lab == "sword"); s.rest = np.linalg.inv(m["bind"])

    def pose(s, L, fist, held=0.0):
        """L：按 joints 排好的 [31, 7]。held = 刀拿在手里（背上托刀的薄皮塌下去；真游戏里用六格塌，这里不算那六格）。"""
        m = s.m; M = mats(L); T = np.empty_like(M); T[:, :, :3] = M[:, :, :3] @ m["bind"][:, :3, :3]; T[:, :, 3] = np.einsum("nij,nj->ni", M[:, :, :3], m["bind"][:, :3, 3]) + M[:, :, 3]
        return _skin(m["V"] + m["fist"][:, 0] * fist[0] + m["fist"][:, 1] * fist[1] + m["slack"] * held, m["W"], m["I"], T), M

    def pts(s, v, f, b):
        t = v[s.m["F"][f]]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); return (t * b[:, :, None]).sum(1), n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

    def shade(s, v, cx):
        img = np.zeros((NY, NX), np.int32); _paint((v[:, :2] - np.array([cx + X0, Y0])) / PX, s.m["F"], s.bit, img); return img


def light(img):
    """背着的刀和后背之间透出的光：从护手往下，每一行刀的前沿到身子后沿隔几格。给回 [从上到下几成, 隔几米]。"""
    sword, body = BIT["刀身"], sum(BIT.values()) - BIT["刀身"] - BIT["柄"]; rows = np.flatnonzero((img & sword).any(1)); out = []
    for y in rows:
        a = np.flatnonzero(img[y] & sword); b = np.flatnonzero(img[y] & body)
        if len(a) and len(b): r = b[b > a[0]]; out.append(((rows[-1] - y) / max(len(rows) - 1, 1), max(0, (r[0] - a[-1] - 1)) * PX if len(r) and not (img[y, a] & body).any() else 0.0))
    return np.array(out).reshape(-1, 2)


KEYS = ["柄离头", "刀陷身子", "透光", "刀尖扎地", "手离柄", "胳膊陷进衣服", "腿戳出来", "鞋底最低", "头探", "背弓", "刀从身前冒", "拿刀离头"]
HOLD, HELD = 0.02, 6                                              # 刀尖比着头一格挪不到两厘米、连着六格，算停在那儿


def one(B, L, more, calm):
    """量一格。长度都是米。"""
    fist, up, held, ground = more[:2], more[2], more[4] > 0.5, more[5] > 0.5; v, M = B.pose(L, fist, more[4]); at = B.at; hip = M[at["hips"], 0, 3]; w = v + np.array([0, up, 0]); img = B.shade(w, hip); r = dict.fromkeys(KEYS, np.nan)
    Q, _ = B.pts(w, B.wf, B.wb); P, N = B.pts(w, B.sf, B.sb); soft = tree(P[B.soft])
    if held:
        r["刀陷身子"] = _near(Q, tree(P[B.hard]), N[B.hard], w, B.fhard); h = M[at["sword"]]; f = v[B.fing].mean(0) - h[:, 3]; ax = h[:, 1]; r["手离柄"] = float(np.linalg.norm(f - ax * (f @ ax))); r["拿刀离头"] = _gap(img, BIT["柄"] | BIT["刀身"], BIT["头"]) * PX
    else:
        r["柄离头"] = _gap(img, BIT["柄"], BIT["头"]) * PX; r["刀陷身子"] = _near(Q, soft, N[B.soft], w, B.fsoft); g = light(img)
        if len(g): r["透光"] = g[(g[:, 0] > 0.35), 1].max() if (g[:, 0] > 0.35).any() else 0.0
        body = sum(BIT.values()) - BIT["刀身"] - BIT["柄"]; ys = np.flatnonzero((img & BIT["刀身"]).any(1)); r["刀从身前冒"] = max([0] + [np.flatnonzero(img[y] & BIT["刀身"]).max() - np.flatnonzero(img[y] & body).max() for y in ys if (img[y] & body).any()]) * PX
    if ground: r["刀尖扎地"] = w[B.swv, 1].min(); r["鞋底最低"] = min(w[B.sole[d], 1].min() for d in "RL")
    r["胳膊陷进衣服"] = _near(P[B.arm][::2], soft, N[B.soft], w, B.fsoft)
    if len(B.cloth):                                              # 腿从衣服里戳出来：正对着下摆那一面、却到了面外头，又没有别的影子挡着（从开衩里迈出来的，最近的是衩边，不算）
        T, n = tree(P[B.cloth]), N[B.cloth]; q = P[B.leg]; d, j = T.query(q, distance_upper_bound=0.07); ok = np.isfinite(d); j = np.where(ok, j, 0); x = q - T.data[j]; s = (x * n[j]).sum(1); t = np.sqrt(np.maximum(d * d - s * s, 0)); poke = ok & (s > 0.008) & (t < 0.5 * s + 0.004)
        px = np.clip(((q[:, :2] - np.array([hip + X0, Y0])) / PX).astype(int), 0, [NX - 1, NY - 1]); cover = sum(BIT[k] for k in GROUPS if k not in ("右腿", "左腿", "刀身", "柄")); r["腿戳出来"] = float(B.each[B.leg][poke & ((img[px[:, 1], px[:, 0]] & cover) == 0)].sum())
    if calm:
        hd = v[B.lab == "head"].mean(0); nk = M[at["neck"], :, 3]; r["头探"] = float(np.degrees(np.arctan2(hd[0] - nk[0], hd[1] - nk[1]))); body = BIT["身子"] | BIT["头"] | BIT["下摆"]; y0, y1 = int((M[at["hips"], 1, 3] + up - Y0) / PX), int((nk[1] + up + 0.03 - Y0) / PX)
        back = np.array([np.flatnonzero(img[y] & body)[0] if (img[y] & body).any() else np.nan for y in range(y0, y1)]); u = np.linspace(0, 1, len(back)); r["背弓"] = float(np.nanmax((back[0] * (1 - u) + back[-1] * u - back)) * PX)      # 后腰到后颈拉一条直线，背鼓出去多少
    return r


def chunk(a):
    path, D, names, segs, frames = a; B = Body(path); order = [names.index(b) for b in B.m["joints"]]; out = []
    for i, calm in frames: L = D[i, :len(names) * 7].reshape(-1, 7)[order].astype(float); r = one(B, L, D[i, len(names) * 7:], calm); out.append([r[k] for k in KEYS])
    return out


def moves(B, D, names, seg):
    """一段里手、刀尖一格挪多少；踩住的脚滑多少。在房间里算，不在他自己身上算。"""
    order = [names.index(b) for b in B.m["joints"]]; a, n = seg["from"], seg["n"]; q = D[a:a + n]; more = q[:, len(names) * 7:]; L = q[:, :len(names) * 7].reshape(n, -1, 7)[:, order].astype(float); fx = more[:, 3:4]; pos = lambda p: np.stack([more[:, 6] + fx[:, 0] * p[:, 0], more[:, 7] + more[:, 2] + p[:, 1], p[:, 2]], 1); out = {}
    M = np.stack([mats(l) for l in L]); s = B.at["sword"]; tip = pos(M[:, s, :, 3] + M[:, s, :, 1] * 1.068); hand = pos(M[:, B.at["hand_R"], :, 3]); head = pos(M[:, B.at["head"], :, 3]); same = np.r_[False, more[1:, 3] == more[:-1, 3]]
    for k, p in (("刀尖一格挪", tip), ("右手一格挪", hand)): d = np.r_[0, np.linalg.norm(np.diff(p, axis=0)[:, :2], axis=1)]; out[k] = np.where(same, d, 0.0)
    d = np.r_[9.0, np.linalg.norm(np.diff(tip - head, axis=0)[:, :2], axis=1)]; ok = np.where(same, d, 9.0) < HOLD; edge = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])); out["停刀"] = np.zeros(n)
    for lo, hi in zip(edge[::2], edge[1::2]): out["停刀"][lo:hi] = hi - lo >= HELD
    slip = np.zeros(n); prev = {}
    for i in range(n):
        v, _ = B.pose(L[i], more[i, :2], more[i, 4]); got = []
        for d in "RL":
            w = v[B.sole[d]]; y = w[:, 1] + more[i, 2]; x = more[i, 6] + more[i, 3] * w[:, 0]; k = int(y.argmin())
            if d in prev and more[i, 5] > 0.5 and same[i]:
                py, px, pk = prev[d]
                if y[pk] < 0.012 and py[pk] < 0.012: got.append(min(abs(x[pk] - px[pk]), abs(x[k] - px[k])))
            prev[d] = (y, x, k)
        slip[i] = min(got) if got else 0.0                        # 两只里头有一只钉得住就不算滑：另一只多半是贴着地迈过去的
    out["踩住的脚滑"] = slip; return out


def _moves(a): path, D, names, seg = a; return moves(Body(path), D, names, seg)


# ---------------- 一张表 ----------------

#        量的，      糟的是大是小，单位，   站走跑最多，  别的最多，   说法
RULES = [("柄离头", -1, 100, "厘米", 6.0, 1.0, "背着的刀，柄和环离头发、脖子的影子"),
         ("透光", 1, 100, "厘米", 2.5, 6.0, "背着的刀，中段和下段跟后背之间透出一条光"),
         ("刀从身前冒", 1, 100, "厘米", 0.5, 0.5, "背着的刀从身前冒出来"),
         ("刀陷身子", -1, 100, "厘米", -1.0, -2.5, "刀离身子（负的是陷进去）"),
         ("手离柄", 1, 100, "厘米", 3.5, 3.5, "右手拳心离刀柄正中"),
         ("拿刀离头", -1, 100, "厘米", 3.0, 1.0, "拿着的刀停住的时候，离头、脸的影子"),
         ("刀尖扎地", -1, 100, "厘米", 0.5, -1.0, "刀尖离地"),
         ("胳膊陷进衣服", -1, 100, "厘米", -1.0, -3.0, "小臂、手离衣服（负的是陷进去）"),
         ("腿戳出来", 1, 1, "平方厘米", 15.0, 60.0, "腿从下摆里戳出来，露在影子外头"),
         ("鞋底最低", -1, 100, "厘米", -1.0, -1.5, "鞋底最低"),
         ("踩住的脚滑", 1, 100, "厘米", 0.6, 1.2, "踩住的脚一格滑"),
         ("刀尖一格挪", 1, 100, "厘米", 30.0, 200.0, "刀尖一格最多挪"),
         ("右手一格挪", 1, 100, "厘米", 12.0, 60.0, "右手一格最多挪"),
         ("头探", 1, 1, "度", 24.0, 24.0, "头往前探"),
         ("背弓", 1, 100, "厘米", 3.0, 3.0, "背弓起来")]
SLACK = {"厘米": 0.8, "度": 2.0, "平方厘米": 40.0}                # 比现在这副差出这么多才算毛病


def run(path, rec, step=1):
    J = json.load(open(os.path.join(rec, "记账.json"), encoding="utf-8")); D = np.fromfile(os.path.join(rec, "记账.bin"), np.float32).reshape(-1, J["each"]); fr = [(i, s["name"] in CALM) for s in J["segs"] for i in range(s["from"], s["from"] + s["n"]) if (i - s["from"]) % step == 0]; Body(path)
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        cut = [fr[k:k + 200] for k in range(0, len(fr), 200)]; R = np.full((len(D), len(KEYS)), np.nan)
        for c, r in zip(cut, ex.map(chunk, [(path, D, J["bones"], J["segs"], c) for c in cut])): R[[i for i, _ in c]] = r
        mv = list(ex.map(_moves, [(path, D, J["bones"], s) for s in J["segs"]]))
    out = {k: R[:, i] for i, k in enumerate(KEYS)}
    for k in mv[0]: out[k] = np.concatenate([q[k] for q in mv])
    out["拿刀离头"] = np.where(out.pop("停刀") > 0, out["拿刀离头"], np.nan)          # 挥过去的那几格贴着头不算，停住的才算
    return J, D, out


def sums(J, R):
    """每样毛病在每一段里最糟的数和第几格。"""
    out = {}
    for k, sg, mul, *_ in RULES:
        for s in J["segs"]:
            q = R[k][s["from"]:s["from"] + s["n"]] * mul
            if np.isfinite(q).any(): t = int(np.nanargmax(q * sg)); out.setdefault(k, {})[s["name"]] = [round(float(q[t]), 2), t]
    return out


def table(J, S, old, skip=()):
    """一样一行。过不过：先看站走跑（要求严），再看别的；比现在这副还好的不算毛病。"""
    say, bad = [], []
    for k, sg, mul, unit, calm, rest, words in RULES:
        if k not in S or k in skip: continue
        worst = max(S[k].items(), key=lambda q: q[1][0] * sg); hits = []
        for nm, (v, t) in S[k].items():
            lim = calm if nm in CALM else rest; o = (old or {}).get(k, {}).get(nm, [None])[0]
            if (v - lim) * sg > 0 and (o is None or (v - o) * sg > SLACK[unit]): hits.append((nm, t, v, o))
        hits.sort(key=lambda q: -q[2] * sg); o = (old or {}).get(k, {}).get(worst[0], [None])[0]; was = "" if o is None else "（现在这副 %.1f）" % o; c = [S[k][n][0] for n in CALM if n in S[k]]
        say.append("| %s | %s | %s | %.1f%s，%s 第 %d 格 | %s |" % ("过" if not hits else "**不过**", words, "%.1f" % (max(c) if sg > 0 else min(c)) if c else "", worst[1][0], was, worst[0], worst[1][1], "；".join("%s 第 %d 格 %.1f%s" % (n, t, v, "" if q is None else "（原 %.1f）" % q) for n, t, v, q in hits[:4]) + ("；还有 %d 段" % (len(hits) - 4) if len(hits) > 4 else "")))
        bad += [(k, words, unit) + h for h in hits[:3]]
    return ["| | 量什么（%s） | 站走跑最糟 | 最糟的 | 不过的 |" % "厘米、度", "|---|---|---|---|---|"] + say, bad


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda q: a[a.index(q) + 1] if q in a else None; glb, rec, out = a[:3]; os.makedirs(out, exist_ok=True); J, D, R = run(glb, rec); S = sums(J, R); old = json.load(open(opt("--比"), encoding="utf-8")) if opt("--比") else None
    if opt("--存"): json.dump(S, open(opt("--存"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    np.savez_compressed(os.path.join(out, "每一格.npz"), **{k: v.astype(np.float32) for k, v in R.items()}); t, bad = table(J, S, old, (opt("--不量") or "").split(",")); open(os.path.join(out, "表.md"), "w", encoding="utf-8").write("\n".join(t) + "\n"); print("\n".join(t)); json.dump(bad, open(os.path.join(out, "毛病.json"), "w", encoding="utf-8"), ensure_ascii=False)
