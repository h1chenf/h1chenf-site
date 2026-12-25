"""把一段动作烘成“动作包”：一个文件夹，游戏里直接能放，和是哪个引擎做的没关系（12-22）。

    python bake3.py --out 输出目录 chansi fanyao huifeng ...      烘 acts_lib.py 里登记的招（不写名字 = 全部）
    python bake3.py --out 输出目录 --check chansi                 另外出一张逐帧图，自己看
    python bake3.py --out 游戏的 acts 目录 --retune chansi        不重烘，只改伤害、顿帧、推力这些数
    python bake3.py --rule chansi                                 不烘，只查守不守“砍中当场出伤害”的规矩（烘的时候也会查）

一个动作包 = <输出目录>/<招>/：
  act.json                                        这一招的全部数据（格式见下）
  px_color.png / px_normal.png / px_mask.png      像素房间用（主角 60 像素高），三张同一套格子
  oil_N.png / oil_N_n.png                         油画房间用（360 像素高的剪影），一页放不下就分几页，存法见 oil_pages.py

act.json（长度都是像素世界的像素，60 像素 = 1.75 米；x 朝前为正，y 往上为负；tick = 1/60 秒）：
  name / title / desc    代号、中文名、一句话
  ticks   [每帧停几个 tick]          adv  [到这一帧为止身子往前走了多少]（图里不带位移，游戏推节点）
  lift    [每帧脚离地多高]           total 一共几个 tick
  px      {sheet: [宽, 高], rects: [[x, y, w, h, ox, oy], ...]}   每帧在图集里的格子、节点（脚底中心）在格子里的位置
            （每帧按人自己的大小裁，不是等大的格子：腾空、横着飞也不浪费显存）
  oil     {pages: [[宽, 高], ...], rects: [[第几页, x, y, w, h, ox, oy], ...], px_per_m, edge_px}
  loop    循环动作：放完最后一帧接第一帧，adv 接着往上加 cycle（一圈走多远）
  hits    [{t, n, rect: [x0, y0, x1, y1], dmg, stop, name, who}]    第几个 tick 起、几个 tick 内有判定
          rects: [[x0, y0, x1, y1] 或 null, ...]  判定框跟着飞出去的刀走：窗口里每个 tick 一个（null = 这一刻打不到）
          who = "threaded"  不看框，打这一招里前面砍中过的、线还连着的，往主角这边拽
          spare = 这一下砍不死      push = 砍中推开多少米（threaded 是拽过来多少）      fin = 收尾的重击，小怪会被打飞
          body = 拿身子撞的      line = 绷直的线带着刀抡过来，线扫到也算（这两个只给自检看：该拿什么去碰敌人）
  free    从第几个 tick 起是收招，能被走、跳、下一招打断
  through [[从, 到]]  这几个 tick 能从敌人身子里穿过去      turn 从第几个 tick 起身子已经朝反方向（收招、被打断时主角跟着转身）
  lead    从别的招接过来时从第几个 tick 放起                enter {别的招: [它放到第几个 tick 起能接, 这边从第几个 tick 放]}
  pts     {名字: [[x, y], ...]}  每帧的几个点（刀柄、刀尖、右肩），给拽线这类特效用
  thread  拽线（穿针）：{from: 砍中第几下以后出现, tight: [从, 到] 绷紧, cut: 第几个 tick 断}
  fly     （在 px / oil 里）刀脱手的招（飞梭、追刀）：[null 或 [和 rects 一样的几个数, 1 = 在身子前面], ...]  飞在外面的刀单独一格，同一套图集
  rope    刀环到手里那根线：[null 或 [x, y, x, y, ...], ...]  每帧一串点
  guard   架刀反击（回针）：{from, to: 这几个 tick 里架得住正面的轻攻击, end: 没人打就在这个 tick 收完, free: 没人打时从哪起能走开, go: 架住了跳到第几个 tick}
  safe    [[从, 到]]  这几个 tick 挨不着打
  gap     往前冲时离敌人身子留几个像素（不写 = 10；撞肩要贴近就写小）
  aim     [{from, to, by, side, keep, min, max, fast}]  from 到 to 这几个 tick 里走的路按敌人的远近收放，放到第 by 个 tick 时离它身子正好 keep 像素。
          side：front 停在它跟前，past 从它身边过去、停在它身后（配 through），back 倒回来找它（人已经过去了，它在身后）。
          min、max = 最少收到几成、最多放到几倍（不写 = 0、1）；放到 max 还够不着、前头没人，都照原样走。
          fast = 路收短了就把这一段动作也放快，最多几倍（不写 = 不放快）：跑步用，免得在敌人跟前原地空跑
          skip = [a, b], short：剩下要走的不到 short 像素，就放完 a − 1 直接接 b（跑步跳过整整一个来回，脚正好对得上）
          add = 不按倍数，按像素补：最多多走这么多，匀在这几个 tick 里（人在半空时用，等于起跳时多蹬了一点）
  toss    {from, to, speed}  这几个 tick 刀在外面自己飞（追刀）：照直飞到前头最近的敌人身上（每个 tick speed 像素），砍中了弹回来，
          到第 to 个 tick 正好落回手里；前头没人就照图里的路飞。这几格刀单独裁一格（fly），判定框跟着它走

别的线程也能用：自己写的 body3 动作直接 bake(clip_from_move(mv), 目录)，循环动作先多跑几圈让下摆稳下来，
再 clip_from_move(mv, t0=最后一圈开头, t1=结尾, loop=True)。
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import multiprocessing as mp
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hero_palette as PAL                                   # noqa: E402
import oil_pages as OP                                       # noqa: E402
from softraster import downsample, rasterize                 # noqa: E402

PPM = 60.0 / 1.75                                            # 像素世界：60 像素 = 1.75 米
S = 6                                                        # 油画那套是像素的几倍（360 像素高）
SS_PX, SS_OIL = 6, 3                                         # 各自的超采样
EDGE_PX = OP.FAR                                             # 离轮廓多远的量程
MAX_W = 4096
GAP = 2                                                      # 图集里格子之间空几个像素（油画那套是线性取样）


# ================================================================ 光栅化（C 的，编译不了就用 softraster）
def _lib():
    src = os.path.join(HERE, "fastraster.c")
    so = os.path.join(os.path.expanduser("~"), ".cache", "taper_fastraster.so")
    if not (os.path.exists(so) and os.path.getmtime(so) >= os.path.getmtime(src)):
        os.makedirs(os.path.dirname(so), exist_ok=True)
        for cc in ("gcc", "clang", "cc"):
            try:
                if subprocess.run([cc, "-O3", "-shared", "-fPIC", "-o", so, src, "-lm"], capture_output=True).returncode == 0:
                    break
            except OSError:
                pass
        else:
            return None
    try:
        return ctypes.CDLL(so)
    except OSError:
        return None


LIB = _lib()


def _p(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def raster(V, T, I, N, scale, W, H, ox, oy):
    """V (N,3) 世界坐标；镜头在 -y。返回 ids / 法线 / 深度，尺寸 H×W（已经是超采样后的像素）。"""
    if LIB is None:
        return rasterize(V, T, I, N, (1, 0, 0), (0, 0, 1), (0, -1, 0), scale, W, H, (ox, oy), ss=1)
    P = np.stack([V[:, 0] * scale + ox, oy - V[:, 2] * scale, -V[:, 1]], axis=1)[T].astype(np.float64)
    Q = np.stack([N[..., 0], N[..., 2], -N[..., 1]], axis=-1).astype(np.float32)
    ids = np.zeros((H, W), np.int16)
    nrm = np.zeros((H, W, 3), np.float32)
    dep = np.full((H, W), -1e30, np.float32)
    LIB.raster(len(T), _p(np.ascontiguousarray(P)), _p(np.ascontiguousarray(Q)), _p(np.ascontiguousarray(I.astype(np.int16))),
               W, H, _p(ids), _p(nrm), _p(dep))
    return ids, nrm, dep


# ================================================================ 一段动作的几何
class Clip:
    """每个 tick 一份顶点 + 胯在哪 + 几个点。所有来源都先变成它，后面的步骤就不管是哪个引擎做的了。"""

    def __init__(self, name, V, T, I, nbody, root, pts, mid, loop=False, cycle=0.0, rope=None, loose=None):
        self.name, self.V, self.T, self.I, self.nbody = name, V, np.asarray(T), np.asarray(I), nbody
        self.root, self.pts, self.mid, self.loop, self.cycle = np.asarray(root, float), pts, mid, loop, cycle
        self.n = len(V)
        self.rope = rope if rope is not None else [None] * self.n      # 每个 tick 一串点（刀环 → 手），没有就是 None
        self.toss = None                                               # (从, 到) 这几个 tick 刀在游戏里自己飞（act.json 的 toss）
        self.loose = loose if loose is not None else [r is not None for r in self.rope]      # 每个 tick 刀在不在手里（线放出去了、自己转着飞）
        body = (self.T < nbody).all(1)
        self.parts = dict(all=(slice(None), slice(None)), body=(slice(0, nbody), body), blade=(slice(nbody, None), ~body))
        # 法线用“位置相同的顶点并在一起”算，接缝处不会断
        _, self.weld = np.unique(np.round(V[0][:nbody], 5), axis=0, return_inverse=True)
        self.weld = self.weld.ravel()
        self.lift = np.array([max(0.0, float(v[:nbody, 2].min())) for v in V])

    def normals(self, k):
        """身子：平滑法线；刀：每面一个法线（同 hero_render._grab）。"""
        V = self.V[k].astype(np.float64)
        P = V[self.T]
        fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        body = (self.T < self.nbody).all(1)
        acc = np.zeros((self.weld.max() + 1, 3))
        for j in range(3):
            np.add.at(acc, self.weld[self.T[body, j]], fn[body])
        acc /= np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12)
        N = np.repeat((fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12))[:, None, :], 3, axis=1)
        N[body] = acc[self.weld[self.T[body]]]
        return N


def clip_from_move(mv, t0=0, t1=None, loop=False, period_m=None):
    """body3 的 Move → Clip。t0..t1（不含 t1）是要烘的那几个 tick；循环动作先多排几圈再取最后一圈。"""
    if not getattr(mv, "frames", None):
        mv.build()
    r = mv.r
    fr = mv.frames[t0:t1]
    V = []
    for st in fr:
        a, b = r.skin(st, st["c"]["fist"])
        V.append(np.concatenate([a, b]).astype(np.float32))
    i = r.i
    root = [st["head"][i["hips"]][0] for st in fr]
    pts = dict(hips=[st["head"][i["hips"]] for st in fr], hilt=[st["G"] for st in fr], tip=[st["G"] + st["d"] * r.blade_tip for st in fr],
               blade0=[st["G"] + st["d"] * r.blade_from for st in fr], shoulder=[st["head"][i["uarm_R"]] for st in fr],
               hand_L=[st["wrist"]["L"] for st in fr], foot_R=[st["head"][i["foot_R"]] for st in fr], foot_L=[st["head"][i["foot_L"]] for st in fr])
    cyc = 0.0
    if loop:
        nxt = mv.frames[t1] if t1 is not None and t1 < len(mv.frames) else None
        cyc = period_m if period_m is not None else float(nxt["head"][i["hips"]][0] - root[0]) if nxt is not None else 0.0
    rope = getattr(mv, "rope", None)
    rope = rope[t0:t1] if rope is not None else [None] * len(fr)
    toss = getattr(mv, "tossed", [])                                      # 抛起来自己转的（追刀）：没有线，刀也不在手里
    loose = [q is not None or any(w["t0"] < t0 + k < w["t1"] for w in toss) for k, q in enumerate(rope)]
    return Clip(mv.name, V, np.concatenate([r.T, r.ST + len(r.V)]), np.concatenate([r.I, r.SI]), len(r.V), root,
                {k: np.array(v) for k, v in pts.items()}, r.mid, loop, cyc, rope, loose)


def join(name, clips):
    """几段接成一段（回针：架刀 + 反击，游戏里架住了才跳到后一段）。"""
    a = clips[0]
    return Clip(name, [v for c in clips for v in c.V], a.T, a.I, a.nbody, np.concatenate([c.root for c in clips]),
                {k: np.concatenate([c.pts[k] for c in clips]) for k in a.pts}, a.mid, rope=[r for c in clips for r in c.rope],
                loose=[r for c in clips for r in c.loose])


def flying(c, k):
    """这一格刀是不是在外面（不在手里，而且离身子够远，和身子裁在一格里太浪费）：是就单独裁一格。返回 None 或者在不在身子前面。"""
    if not c.loose[k]:
        return None
    front = int(c.V[k][c.nbody:, 1].mean() < c.pts["hips"][k][1])
    if c.toss and c.toss[0] <= k < c.toss[1]:
        return front                                                      # 这几格刀在游戏里自己飞（toss）：不管离身子多近都单独裁
    box = lambda p: (c.V[k][c.parts[p][0]][:, [0, 2]].min(0), c.V[k][c.parts[p][0]][:, [0, 2]].max(0))
    (a0, a1), (b0, b1) = box("body"), box("blade")
    area = lambda lo, hi: float(np.prod(hi - lo + 0.03))
    if area(np.minimum(a0, b0), np.maximum(a1, b1)) < 1.25 * (area(a0, a1) + area(b0, b1)):
        return None
    return front


# ================================================================ 一帧
def _clean(ids):
    f = ids > 0
    p = np.pad(f, 1)
    n8 = sum(p[1 + a:p.shape[0] - 1 + a, 1 + b:p.shape[1] - 1 + b].astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
    out = ids.copy()
    out[f & (n8 == 0)] = 0
    return out


def _window(V, x0, ppm, pad):
    """这一帧占的那一块：左上角（相对节点，像素，y 往下）和宽高。"""
    a = (V[:, 0] - x0) * ppm
    b = -V[:, 2] * ppm
    l, t = math.floor(a.min()) - pad, math.floor(b.min()) - pad
    r, bt = math.ceil(a.max()) + pad, min(math.ceil(b.max()), 0) + (pad if b.max() <= 0 else 0)
    return l, t, r - l, max(bt - t, 4)


def _trim(on):
    ys, xs = np.nonzero(on)
    return (0, 0, 1, 1) if len(ys) == 0 else (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def pixel_cell(c: Clip, k, N, lut, sky, part="all"):
    V, x0 = c.V[k], c.root[k]
    vs, fs = c.parts[part]
    l, t, w, h = _window(V[vs], x0, PPM, 2)
    s = SS_PX
    ids, nrm, dep = raster(V - np.array([x0, 0, 0]), c.T[fs], c.I[fs], N[fs], PPM * s, w * s, h * s, -l * s, -t * s)
    if -t * s < h * s:
        ids[-t * s:] = 0                                      # 地面以下不画
    m = c.mid
    ids, nrm, dep, _ = downsample(ids, nrm, dep, s, max(m.values()), thin_ids=(m["blade"], m["blade_edge"], m["hilt"]))
    # 刀刃正对镜头时不到一个像素宽，会断成虚线：沿刀身补一条一像素宽的线（被身子挡住的地方不补）
    p, q = c.pts["blade0"][k], c.pts["tip"][k]
    p, q = (np.array([(v[0] - x0) * PPM - l, -v[2] * PPM - t]) for v in (p, q))
    line = {tuple(np.floor(p + (q - p) * u).astype(int)) for u in np.linspace(0, 1, int(np.abs(q - p).max() * 2) + 2)} if part != "body" else ()
    line = [(x, y) for x, y in line if 0 <= x < w and 0 <= y < min(h, -t) and ids[y, x] in (0, m["blade"], m["blade_edge"])]
    metal = (ids == m["blade"]) | (ids == m["blade_edge"])
    if line and metal.sum() < 1.5 * len(line):                         # 整条都是细线：统一成刀身的深色（用刀刃的中灰，贴在灰墙前面就看不见了）
        ids[metal], nrm[metal] = m["blade"], (0.0, 0.0, 1.0)
        for x, y in line:
            ids[y, x], nrm[y, x] = m["blade"], (0.0, 0.0, 1.0)
    ids = _clean(ids)
    q = nrm @ sky
    band = np.where(q < PAL.BANDS[0], 0, np.where(q > PAL.BANDS[1], 2, 1))
    on = ids > 0
    col = np.zeros(ids.shape + (4,), np.uint8)
    col[..., :3] = np.clip(lut[ids, band] * 255 + 0.5, 0, 255).astype(np.uint8)
    col[..., 3] = np.where(on, 255, 0)
    nm = np.zeros_like(col)
    nm[..., :3] = np.clip((nrm * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    nm[~on, :3] = (128, 128, 255)
    nm[..., 3] = col[..., 3]
    mk = np.zeros_like(col)
    for j, nme in enumerate(("thread_arm", "blade", "blade_edge")):
        mk[..., j] = np.where(ids == m[nme], 255, 0)
    mk[..., 3] = col[..., 3]
    a, b, d, e = _trim(on)
    a, b, d, e = max(a - 1, 0), max(b - 1, 0), min(d + 1, w), min(e + 1, h)       # 留一圈空：着色器描暖边要看隔壁那格
    return [x[b:e, a:d] for x in (col, nm, mk)], (-l - a, -t - b)


def oil_cell(c: Clip, k, N, part="all"):
    V, x0 = c.V[k], c.root[k]
    vs, fs = c.parts[part]
    ppm, s = PPM * S, SS_OIL
    l, t, w, h = _window(V[vs], x0, ppm, 3)
    ids, nrm, _ = raster(V - np.array([x0, 0, 0]), c.T[fs], c.I[fs], N[fs], ppm * s, w * s, h * s, -l * s, -t * s)
    if -t * s < h * s:
        ids[-t * s:] = 0
    kind = np.zeros(max(c.mid.values()) + 1, np.uint8)
    kind[c.mid["thread_arm"]] = 1
    for n in ("blade", "blade_edge", "hilt"):
        kind[c.mid[n]] = 2
    if LIB is not None:
        cov, thr, bld = (np.zeros((h, w), np.float32) for _ in range(3))
        n3 = np.zeros((h, w, 3), np.float32)
        LIB.shrink(w * s, h * s, s, _p(ids), _p(nrm), _p(kind), _p(cov), _p(n3), _p(thr), _p(bld))
        on = np.ascontiguousarray((cov > 0.5).astype(np.uint8))
        d = np.zeros((h, w), np.uint8)
        LIB.inner(w, h, _p(on), EDGE_PX, _p(d))
    else:
        blk = lambda x: x.reshape(h, s, w, s).mean((1, 3))
        o = (ids > 0).astype(np.float32)
        cov, thr, bld = blk(o), blk((kind[ids] == 1).astype(np.float32)), blk((kind[ids] == 2).astype(np.float32))
        n3 = (nrm * o[..., None]).reshape(h, s, w, s, 3).sum((1, 3))
        n3 /= np.maximum(np.linalg.norm(n3, axis=-1, keepdims=True), 1e-6)
        d, cur = np.zeros((h, w), np.uint8), np.pad(cov > 0.5, 1)
        for _ in range(EDGE_PX):
            d += cur[1:-1, 1:-1]
            q = cur[1:-1, 1:-1].copy()
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    q &= cur[1 + a:cur.shape[0] - 1 + a, 1 + b:cur.shape[1] - 1 + b]
            cur = np.pad(q, 1)
    A = np.zeros((h, w, 4), np.uint8)
    A[..., 0] = np.clip((n3[..., 0] * 0.5 + 0.5) * 255 + 0.5, 0, 255)
    A[..., 1] = np.clip((n3[..., 1] * 0.5 + 0.5) * 255 + 0.5, 0, 255)
    A[..., 2] = np.clip(d.astype(np.float32) / EDGE_PX * 255 + 0.5, 0, 255)
    A[..., 3] = np.clip(cov * 255 + 0.5, 0, 255)
    q = np.maximum(cov, 1e-3)
    keep = np.clip(np.maximum(bld / q * 255, np.minimum(thr / q, 1.0) * 128 * (bld <= 0)), 0, 255).astype(np.uint8)
    a, b, e, f = _trim(A[..., 3] > 0)
    a, b, e, f = max(a - 1, 0), max(b - 1, 0), min(e + 1, w), min(f + 1, h)
    return [A[b:f, a:e], keep[b:f, a:e]], (-l - a, -t - b)


# ================================================================ 图集
def pack(sizes):
    """一排一排地放（高的先放）。返回每格左上角、整张多大。"""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0], i))
    area = sum((w + GAP) * (h + GAP) for w, h in sizes)
    W = min(MAX_W, max(int(math.sqrt(area) * 1.02), max(w for w, _ in sizes) + GAP * 2))
    W = min(MAX_W, (W + 63) // 64 * 64)
    at, x, y, row = [None] * len(sizes), GAP, GAP, 0
    for i in order:
        w, h = sizes[i]
        if x + w + GAP > W:
            x, y, row = GAP, y + row + GAP, 0
        at[i] = (x, y)
        x += w + GAP
        row = max(row, h)
    return at, (W, y + row + GAP)


def write_sheets(cells, orgs, names, fills, out):
    """cells[帧] = [图, 图, ...]（同一帧几张图大小一样）。"""
    at, (W, H) = pack([(c[0].shape[1], c[0].shape[0]) for c in cells])
    for j, (nm, fill) in enumerate(zip(names, fills)):
        c0 = cells[0][j]
        sh = np.zeros((H, W) + c0.shape[2:], np.uint8)
        if fill is not None:
            sh[:] = fill
        for (x, y), c in zip(at, cells):
            a = c[j]
            sh[y:y + a.shape[0], x:x + a.shape[1]] = a
        Image.fromarray(sh).save(os.path.join(out, nm + ".png"), compress_level=6)
    return dict(sheet=[W, H], rects=[[x, y, c[0].shape[1], c[0].shape[0], int(o[0]), int(o[1])] for (x, y), c, o in zip(at, cells, orgs)])


# ================================================================ 整段
def frames_of(c: Clip, marks, merge_cm, hold):
    """哪几个 tick 并成一张：慢到每 tick 走不到 merge_cm 的地方，最多 hold 个 tick 一张；marks 里的 tick 单独一张。"""
    P = np.stack([c.pts[k] for k in ("hips", "hilt", "tip", "hand_L", "foot_R", "foot_L", "shoulder")], axis=1)[..., [0, 2]]
    v = np.concatenate([[1e9], np.linalg.norm(np.diff(P, axis=0), axis=2).max(1) * 100])
    out = []
    for i in range(c.n):
        if out and v[i] < merge_cm and out[-1][1] < hold and i not in marks and out[-1][0] not in marks and i != c.n - 1:
            out[-1][1] += 1
        else:
            out.append([i, 1])
    return out


_C = None


def _one(k):
    """一帧的格子：[(像素, 油画)]；刀在外面的那几帧是两份，先身子后刀。"""
    lut, sky, oil = _ARGS
    N = _C.normals(k)
    out = []
    for p in ("all",) if flying(_C, k) is None else ("body", "blade"):
        cell, org = oil_cell(_C, k, N, p) if oil else (None, None)
        out.append((pixel_cell(_C, k, N, lut, sky, p), (OP.squeeze(*cell), org) if oil else None))
    return out


def blade_rect(c: Clip, t, n, spec=None):
    """判定框（像素，相对节点）：这几个 tick 里刀身扫过的范围，往里连到身子、往下兜到脚踝（和原来九招一个习惯）。
    spec 给了就用 spec（米，[x0, z0, x1, z1]）。"""
    if spec is not None:
        x0, z0, x1, z1 = spec
        return [round(x0 * PPM), round(-z1 * PPM), round(x1 * PPM), round(-z0 * PPM)]
    t0, t1 = max(0, t - 1), min(c.n, t + n)
    x = np.concatenate([c.pts[k][t0:t1, 0] - c.root[t0:t1] for k in ("blade0", "tip")]) * PPM
    z = np.concatenate([c.pts[k][t0:t1, 2] for k in ("blade0", "tip")]) * PPM
    return [int(min(0, math.floor(x.min()) - 2)), int(-math.ceil(max(z.max(), 44)) - 2), int(max(0, math.ceil(x.max()) + 2)), -8]


def honest(c: Clip, hits):
    """用户 12-22 定的规矩：刀碰到身上的那一刻就出伤害；杜绝一刀过去、停下来摆姿势、再出伤害。不合规矩的返回一条条毛病：
      1. 出伤害的那一刻，出力的那样东西正在动：刀尖快过 8 米每秒；拿身子撞的（body）看胯，拽线的（threaded）看手里的刀柄，快过 2 米每秒。
         登记时这一下写了 least 的按 least：照真人先后排的扎，刀尖最快也就 6 米每秒上下（真人的拳头是 5 到 7），够不着 8。
      2. 头一下到最后一下之间，不许有“人和刀都停住”的一段（刀尖慢过 1.5、胯慢过 0.4 米每秒，连着 4 个 tick）。
      3. 不隔空补刀：除了线还连着的，不许不看框就出伤害。
    游戏里的顿帧不算在内（那是砍中以后的事）。"""
    if not hits:
        return []
    v = {k: np.concatenate([[0.0], np.linalg.norm(np.diff(c.pts[k], axis=0), axis=1) * 60]) for k in ("tip", "hilt", "hips")}
    bad = []
    for h in hits:
        t, who = h["t"], h.get("who")
        k, least = ("hips", 2.0) if h.get("body") else ("hilt", 2.0) if who == "threaded" else ("tip", 8.0)
        least = h.get("least", least)
        got = float(v[k][max(t - 1, 0):t + 2].max())
        if got < least:
            bad.append("%s（第 %d 个 tick）出伤害时没在动：%.1f 米每秒，至少要 %g" % (h.get("name", ""), t, got, least))
        if who not in (None, "threaded"):
            bad.append("%s（第 %d 个 tick）隔空出伤害：who = %s" % (h.get("name", ""), t, who))
    run = 0
    for t in range(hits[0]["t"], hits[-1]["t"]):
        run = run + 1 if v["tip"][t] < 1.5 and v["hips"][t] < 0.4 else 0
        if run == 4:
            bad.append("第 %d–%d 个 tick 人和刀都停住了，后面还有伤害" % (t - 3, t))
    return bad


def bake(c: Clip, out, meta=None, merge_cm=1.2, hold=2, oil=True, procs=None):
    """把一段 Clip 烘成动作包，写进 out/<名字>/。meta = acts_lib 里登记的那一条（没有也行：循环动作、走跑）。"""
    global _C, _ARGS
    meta = dict(meta or {})
    if meta.get("toss"):
        c.toss = (meta["toss"]["from"], meta["toss"]["to"])
    d = os.path.join(out, c.name)
    hits = [dict(h) for h in meta.get("hits", [])]
    bad = honest(c, hits)
    if bad:
        raise SystemExit("%s 不合“砍中当场出伤害”的规矩，不烘：\n  %s" % (c.name, "\n  ".join(bad)))
    os.makedirs(d, exist_ok=True)
    marks = set()
    for h in hits:
        marks |= set(range(h["t"], h["t"] + h.get("n", 5)))
    if meta.get("guard"):
        marks |= {meta["guard"]["go"], meta["guard"]["end"] - 1}      # 架刀反击：两段的接口不并帧
    fr = frames_of(c, marks, merge_cm, hold)
    lut = np.zeros((max(c.mid.values()) + 1, 3, 3))
    for n, i in c.mid.items():
        lut[i] = np.array(PAL.RAMPS[n])
    sky = np.array(PAL.SKY_DIR, float)
    sky /= np.linalg.norm(sky)
    _C, _ARGS = c, (lut, sky, oil)
    ks = [i for i, _ in fr]
    procs = procs or os.cpu_count()
    if procs > 1:
        with mp.get_context("fork").Pool(procs) as pool:
            res = pool.map(_one, ks, chunksize=4)
    else:
        res = [_one(k) for k in ks]
    act = dict(格式=2, name=c.name, title=meta.get("title", c.name), desc=meta.get("desc", ""), loop=c.loop)
    act["ticks"] = [n for _, n in fr]
    act["total"] = int(sum(act["ticks"]))
    x0 = c.root[0]
    act["adv"] = [round(float(c.root[i + n - 1] - x0) * PPM, 2) for i, n in fr]
    if c.loop:
        act["cycle"] = round(c.cycle * PPM, 3)
    act["lift"] = [round(float(c.lift[i]) * PPM, 1) if c.lift[i] > 0.02 else 0.0 for i, _ in fr]
    out_ = [j for j, r in enumerate(res) if len(r) > 1]               # 刀在外面的那几帧：刀那一格排在图集最后
    flat = [r[0] for r in res] + [res[j][1] for j in out_]

    def fly(m):
        if out_:
            m["fly"] = [None] * len(res)
            for j, r in zip(out_, m["rects"][len(res):]):
                m["fly"][j] = r + [flying(c, ks[j])]
            m["rects"] = m["rects"][:len(res)]
        return m
    act["px"] = fly(write_sheets([r[0][0] for r in flat], [r[0][1] for r in flat], ("px_color", "px_normal", "px_mask"), (None, (128, 128, 255, 0), None), d))
    if oil:
        table, sheets = OP.pages([r[1][0] for r in flat], [r[1][1] for r in flat], PPM * S, {len(res) + a: j for a, j in enumerate(out_)})
        act["oil"] = fly(table)
        OP.save(sheets, os.path.join(d, "oil"))
    act["hits"] = []
    for h in hits:
        q = dict(t=h["t"], n=h.get("n", 5), rect=blade_rect(c, h["t"], h.get("n", 5), h.get("rect")), dmg=h["dmg"], stop=h["stop"], name=h.get("name", ""))
        if "rects" in h:                                      # 跟着飞出去的刀走的框：每个 tick 一个，rect 写成它们合起来的范围
            q["rects"] = [None if b is None else [round(b[0] * PPM), round(-b[3] * PPM), round(b[2] * PPM), round(-b[1] * PPM)] for b in h["rects"](c, h["t"], q["n"])]
            on = np.array([b for b in q["rects"] if b is not None])
            q["rect"] = [int(on[:, 0].min()), int(on[:, 1].min()), int(on[:, 2].max()), int(on[:, 3].max())]
        q.update({k: h[k] for k in ("who", "spare", "push", "fin", "body", "line") if k in h})
        act["hits"].append(q)
    last = max([h["t"] + h["n"] for h in act["hits"]], default=0)
    act["free"] = meta.get("free", min(last + 8, act["total"]))
    for k, dflt in (("through", []), ("turn", 0), ("lead", 0), ("enter", {}), ("thread", None), ("guard", None), ("safe", []), ("gap", 0), ("aim", []), ("toss", None)):
        v = meta.get(k, dflt)
        if v:
            act[k] = v
    act["pts"] = {n: [[round(float(c.pts[n][i][0] - c.root[i]) * PPM, 1), round(-float(c.pts[n][i][2]) * PPM, 1)] for i, _ in fr]
                  for n in ("hilt", "tip", "shoulder")}
    if any(c.rope[i] is not None for i, _ in fr):
        act["rope"] = [None if c.rope[i] is None else [round(float(v), 1) for p in c.rope[i] for v in ((p[0] - c.root[i]) * PPM, min(-p[2] * PPM, -0.5))] for i, _ in fr]
    with open(os.path.join(d, "act.json"), "w", encoding="utf-8") as f:
        f.write(dumps(act))
    a = act.get("oil", dict(pages=[]))["pages"]
    print("%-10s %s  %d tick / %d 帧  往前 %.2f 米  最高离地 %.2f 米  像素图集 %dx%d（%.0f MB）  油画图集 %s（%.0f MB）" % (
        c.name, act["title"], act["total"], len(fr), (c.root[-1] - x0), c.lift.max(), *act["px"]["sheet"], act["px"]["sheet"][0] * act["px"]["sheet"][1] * 12 / 1e6,
        " ".join("%dx%d" % tuple(q) for q in a), sum(w * h for w, h in a) * 2 / 1e6), flush=True)
    return act


def retune(out, name, meta):
    """只改数、不重烘：把 acts_lib 里的伤害、顿帧、推力、free 这些写回已经烘好的 act.json。砍中的 tick、判定框、帧表都不动。"""
    path = os.path.join(out, name, "act.json")
    act = json.load(open(path, encoding="utf-8"))
    if [h["t"] for h in act["hits"]] != [h["t"] for h in meta["hits"]]:
        raise SystemExit("%s：砍中的 tick 变了，要重烘" % name)
    for q, h in zip(act["hits"], meta["hits"]):
        for k in ("dmg", "stop", "name", "who", "spare", "push", "fin", "body", "line"):
            q.pop(k, None)
            if k in h:
                q[k] = h[k]
    for k in ("title", "desc", "free", "through", "turn", "lead", "enter", "thread", "guard", "safe", "gap", "aim", "toss"):
        if k in meta:
            act[k] = meta[k]
    with open(path, "w", encoding="utf-8") as f:
        f.write(dumps(act))
    print(name, "只改了数")


def dumps(act):
    """一项一行：帧表很长，但开头那几项人要看得懂、改得动。"""
    j = lambda v: json.dumps(v, ensure_ascii=False)
    rows = []
    for k, v in act.items():
        if k == "hits" and v:
            rows.append(' "hits": [\n' + ",\n".join("  " + j(h) for h in v) + "\n ]")
        else:
            rows.append(" %s: %s" % (j(k), j(v)))
    return "{\n" + ",\n".join(rows) + "\n}\n"


def sheet_preview(out, name, path, cols=12, every=1, zoom=0.5):
    """逐帧看一眼：油画那套压成黑剪影，下面是地面线，砍中的帧描框。"""
    from PIL import ImageDraw, ImageFont
    ft = next((ImageFont.truetype(p, 13) for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "C:/Windows/Fonts/msyh.ttc") if os.path.exists(p)), None)
    act = json.load(open(os.path.join(out, name, "act.json"), encoding="utf-8"))
    im = [Image.open(os.path.join(out, name, "oil_%d.png" % q)).point(lambda v: min(v * 4, 255)) for q in range(len(act["oil"]["pages"]))]
    R = act["oil"]["rects"][::every]
    fly = act["oil"].get("fly", [None] * act["total"])[::every]
    rope = act.get("rope", [None] * act["total"])[::every]
    Q = R + [f for f in fly if f]
    up = max(r[6] for r in Q) + 8
    lf, rt = max(r[5] for r in Q) + 6, max(r[3] - r[5] for r in Q) + 6
    cw, ch = int((lf + rt) * zoom), int((up + 14) * zoom)
    n = len(R)
    sh = Image.new("RGB", (cw * cols, ch * ((n + cols - 1) // cols)), (150, 154, 160))
    dr = ImageDraw.Draw(sh)
    t = np.cumsum([0] + act["ticks"])[:-1][::every]
    for j, main in enumerate(R):
        X0, Y0 = (j % cols) * cw, (j // cols) * ch
        gy = Y0 + int(up * zoom)
        dr.line([(X0, gy), (X0 + cw, gy)], fill=(120, 123, 129))
        for q, x, y, w, h, ox, oy in ([main] if not fly[j] else [main, fly[j][:7]]):
            c = im[q].crop((x, y, x + w, y + h)).resize((max(1, int(w * zoom)), max(1, int(h * zoom))), Image.BOX)
            sh.paste((26, 28, 32), (X0 + int((lf - ox) * zoom), gy - int(oy * zoom)), c)
        if rope[j]:
            dr.line([(X0 + (lf + x * S) * zoom, gy + y * S * zoom) for x, y in zip(rope[j][::2], rope[j][1::2])], fill=(26, 28, 32))
        hit = [h_ for h_ in act["hits"] if h_["t"] <= t[j] < h_["t"] + h_["n"]]
        dr.text((X0 + 3, Y0 + 2), "%d%s" % (t[j], " " + hit[0]["name"] if hit else ""), fill=(150, 40, 20) if hit else (30, 30, 30), font=ft)
    sh.save(path)


if __name__ == "__main__":
    import acts_lib
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--check", action="store_true", help="每招另外出一张逐帧图（<输出目录>/_看/）")
    ap.add_argument("--no-oil", action="store_true")
    ap.add_argument("--retune", action="store_true", help="不重烘，只把 acts_lib 里的伤害、顿帧、推力这些写回 <输出目录>/<招名>/act.json")
    ap.add_argument("--rule", action="store_true", help="不烘，只查“砍中当场出伤害”的规矩")
    a = ap.parse_args()
    if not a.rule and not a.out:
        ap.error("要写 --out")
    wrong = 0
    for nm in a.names or list(acts_lib.LIB):
        if a.rule:
            bad = honest(acts_lib.clip(nm), acts_lib.LIB[nm]["hits"])
            wrong += bool(bad)
            print(nm, "；".join(bad) or "守规矩", flush=True)
            continue
        if a.retune:
            retune(a.out, nm, acts_lib.LIB[nm])
            continue
        bake(acts_lib.clip(nm), a.out, acts_lib.LIB[nm], oil=not a.no_oil)
        if a.check and not a.no_oil:
            os.makedirs(os.path.join(a.out, "_看"), exist_ok=True)
            sheet_preview(a.out, nm, os.path.join(a.out, "_看", nm + ".png"))
    raise SystemExit(1 if wrong else 0)
