"""把一段动作烘成“动作包”：一个文件夹，游戏里直接能放，和是哪个引擎做的没关系（12-22）。

    python bake3.py --out 输出目录 chansi fanyao huifeng ...      烘 acts_lib.py 里登记的招（不写名字 = 全部）
    python bake3.py --out 输出目录 --check chansi                 另外出一张逐帧图，自己看

一个动作包 = <输出目录>/<招>/：
  act.json                                        这一招的全部数据（格式见下）
  px_color.png / px_normal.png / px_mask.png      像素房间用（主角 60 像素高），三张同一套格子
  oil.png / oil_keep.png                          油画房间用（360 像素高的剪影），两张同一套格子
                                                  oil：R G = 法线 x y，B = 往里离轮廓多远（量程 24 像素），A = 覆盖率
                                                  oil_keep：0 普通，128 引线，255 刀（刀和引线不吃干笔边）

act.json（长度都是像素世界的像素，60 像素 = 1.75 米；x 朝前为正，y 往上为负；tick = 1/60 秒）：
  name / title / desc    代号、中文名、一句话
  ticks   [每帧停几个 tick]          adv  [到这一帧为止身子往前走了多少]（图里不带位移，游戏推节点）
  lift    [每帧脚离地多高]           total 一共几个 tick
  px / oil  {sheet: [宽, 高], rects: [[x, y, w, h, ox, oy], ...]}   每帧在图集里的格子、节点（脚底中心）在格子里的位置
            （每帧按人自己的大小裁，不是等大的格子：腾空、横着飞也不浪费显存）
  loop    循环动作：放完最后一帧接第一帧，adv 接着往上加 cycle（一圈走多远）
  hits    [{t, n, rect: [x0, y0, x1, y1], dmg, stop, name, who}]    第几个 tick 起、几个 tick 内有判定
  free    从第几个 tick 起是收招，能被走、跳、下一招打断
  through [[从, 到]]  这几个 tick 能从敌人身子里穿过去      turn 从第几个 tick 起身子已经朝反方向（收招、被打断时主角跟着转身）
  lead    从别的招接过来时从第几个 tick 放起                enter {别的招: [它放到第几个 tick 起能接, 这边从第几个 tick 放]}
  pts     {名字: [[x, y], ...]}  每帧的几个点（刀柄、刀尖、右肩），给拽线这类特效用
  thread  拽线（穿针）：{from: 砍中第几下以后出现, tight: [从, 到] 绷紧, cut: 第几个 tick 断}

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
from softraster import downsample, rasterize                 # noqa: E402

PPM = 60.0 / 1.75                                            # 像素世界：60 像素 = 1.75 米
S = 6                                                        # 油画那套是像素的几倍（360 像素高）
SS_PX, SS_OIL = 6, 3                                         # 各自的超采样
EDGE_PX = 4 * S                                              # 离轮廓多远的量程（同 hero.json 的 edge_px）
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

    def __init__(self, name, V, T, I, nbody, root, pts, mid, loop=False, cycle=0.0):
        self.name, self.V, self.T, self.I, self.nbody = name, V, np.asarray(T), np.asarray(I), nbody
        self.root, self.pts, self.mid, self.loop, self.cycle = np.asarray(root, float), pts, mid, loop, cycle
        self.n = len(V)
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
    return Clip(mv.name, V, np.concatenate([r.T, r.ST + len(r.V)]), np.concatenate([r.I, r.SI]), len(r.V), root,
                {k: np.array(v) for k, v in pts.items()}, r.mid, loop, cyc)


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


def pixel_cell(c: Clip, k, N, lut, sky):
    V, x0 = c.V[k], c.root[k]
    l, t, w, h = _window(V, x0, PPM, 2)
    s = SS_PX
    ids, nrm, dep = raster(V - np.array([x0, 0, 0]), c.T, c.I, N, PPM * s, w * s, h * s, -l * s, -t * s)
    if -t * s < h * s:
        ids[-t * s:] = 0                                      # 地面以下不画
    m = c.mid
    ids, nrm, dep, _ = downsample(ids, nrm, dep, s, max(m.values()), thin_ids=(m["blade"], m["blade_edge"], m["hilt"]))
    # 刀刃正对镜头时不到一个像素宽，会断成虚线：沿刀身补一条一像素宽的线（被身子挡住的地方不补）
    p, q = c.pts["blade0"][k], c.pts["tip"][k]
    p, q = (np.array([(v[0] - x0) * PPM - l, -v[2] * PPM - t]) for v in (p, q))
    line = {tuple(np.floor(p + (q - p) * u).astype(int)) for u in np.linspace(0, 1, int(np.abs(q - p).max() * 2) + 2)}
    line = [(x, y) for x, y in line if 0 <= x < w and 0 <= y < min(h, -t) and ids[y, x] in (0, m["blade"], m["blade_edge"])]
    metal = (ids == m["blade"]) | (ids == m["blade_edge"])
    if metal.sum() < 1.5 * len(line):                         # 整条都是细线：统一成刀身的深色（用刀刃的中灰，贴在灰墙前面就看不见了）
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


def oil_cell(c: Clip, k, N):
    V, x0 = c.V[k], c.root[k]
    ppm, s = PPM * S, SS_OIL
    l, t, w, h = _window(V, x0, ppm, 3)
    ids, nrm, _ = raster(V - np.array([x0, 0, 0]), c.T, c.I, N, ppm * s, w * s, h * s, -l * s, -t * s)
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
    lut, sky, oil = _ARGS
    N = _C.normals(k)
    return pixel_cell(_C, k, N, lut, sky), (oil_cell(_C, k, N) if oil else None)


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


def bake(c: Clip, out, meta=None, merge_cm=1.2, hold=2, oil=True, procs=None):
    """把一段 Clip 烘成动作包，写进 out/<名字>/。meta = acts_lib 里登记的那一条（没有也行：循环动作、走跑）。"""
    global _C, _ARGS
    meta = dict(meta or {})
    d = os.path.join(out, c.name)
    os.makedirs(d, exist_ok=True)
    hits = [dict(h) for h in meta.get("hits", [])]
    marks = set()
    for h in hits:
        marks |= set(range(h["t"], h["t"] + h.get("n", 5)))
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
    act = dict(格式=1, name=c.name, title=meta.get("title", c.name), desc=meta.get("desc", ""), loop=c.loop)
    act["ticks"] = [n for _, n in fr]
    act["total"] = int(sum(act["ticks"]))
    x0 = c.root[0]
    act["adv"] = [round(float(c.root[i + n - 1] - x0) * PPM, 2) for i, n in fr]
    if c.loop:
        act["cycle"] = round(c.cycle * PPM, 3)
    act["lift"] = [round(float(c.lift[i]) * PPM, 1) if c.lift[i] > 0.02 else 0.0 for i, _ in fr]
    act["px"] = write_sheets([r[0][0] for r in res], [r[0][1] for r in res], ("px_color", "px_normal", "px_mask"),
                             (None, (128, 128, 255, 0), None), d)
    if oil:
        act["oil"] = write_sheets([r[1][0] for r in res], [r[1][1] for r in res], ("oil", "oil_keep"), (None, None), d)
        act["oil"]["px_per_m"], act["oil"]["edge_px"] = PPM * S, EDGE_PX
    act["hits"] = [dict(t=h["t"], n=h.get("n", 5), rect=blade_rect(c, h["t"], h.get("n", 5), h.get("rect")), dmg=h["dmg"], stop=h["stop"],
                        name=h.get("name", ""), **({"who": h["who"]} if "who" in h else {})) for h in hits]
    last = max([h["t"] + h["n"] for h in act["hits"]], default=0)
    act["free"] = meta.get("free", min(last + 8, act["total"]))
    for k, dflt in (("through", []), ("turn", 0), ("lead", 0), ("enter", {}), ("thread", None)):
        v = meta.get(k, dflt)
        if v:
            act[k] = v
    act["pts"] = {n: [[round(float(c.pts[n][i][0] - c.root[i]) * PPM, 1), round(-float(c.pts[n][i][2]) * PPM, 1)] for i, _ in fr]
                  for n in ("hilt", "tip", "shoulder")}
    with open(os.path.join(d, "act.json"), "w", encoding="utf-8") as f:
        f.write(dumps(act))
    a = act.get("oil", dict(sheet=[0, 0]))["sheet"]
    vram = (act["px"]["sheet"][0] * act["px"]["sheet"][1] * 12 / 1e6, a[0] * a[1] * 5 / 1e6)
    print("%-10s %s  %d tick / %d 帧  往前 %.2f 米  最高离地 %.2f 米  像素图集 %dx%d（%.0f MB）  油画图集 %dx%d（%.0f MB）" % (
        c.name, act["title"], act["total"], len(fr), (c.root[-1] - x0), c.lift.max(), *act["px"]["sheet"], vram[0], *a, vram[1]), flush=True)
    return act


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
    im = Image.open(os.path.join(out, name, "oil.png"))
    R = act["oil"]["rects"][::every]
    up = max(r[5] for r in R) + 8
    lf, rt = max(r[4] for r in R) + 6, max(r[2] - r[4] for r in R) + 6
    cw, ch = int((lf + rt) * zoom), int((up + 14) * zoom)
    n = len(R)
    sh = Image.new("RGB", (cw * cols, ch * ((n + cols - 1) // cols)), (150, 154, 160))
    dr = ImageDraw.Draw(sh)
    t = np.cumsum([0] + act["ticks"])[:-1][::every]
    for j, (x, y, w, h, ox, oy) in enumerate(R):
        c = im.crop((x, y, x + w, y + h)).getchannel("A").resize((max(1, int(w * zoom)), max(1, int(h * zoom))), Image.BOX)
        X0, Y0 = (j % cols) * cw, (j // cols) * ch
        gy = Y0 + int(up * zoom)
        dr.line([(X0, gy), (X0 + cw, gy)], fill=(120, 123, 129))
        sh.paste((26, 28, 32), (X0 + int((lf - ox) * zoom), gy - int(oy * zoom)), c)
        hit = [h_ for h_ in act["hits"] if h_["t"] <= t[j] < h_["t"] + h_["n"]]
        dr.text((X0 + 3, Y0 + 2), "%d%s" % (t[j], " " + hit[0]["name"] if hit else ""), fill=(150, 40, 20) if hit else (30, 30, 30), font=ft)
    sh.save(path)


if __name__ == "__main__":
    import acts_lib
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true", help="每招另外出一张逐帧图（<输出目录>/_看/）")
    ap.add_argument("--no-oil", action="store_true")
    a = ap.parse_args()
    for nm in a.names or list(acts_lib.LIB):
        bake(acts_lib.clip(nm), a.out, acts_lib.LIB[nm], oil=not a.no_oil)
        if a.check and not a.no_oil:
            os.makedirs(os.path.join(a.out, "_看"), exist_ok=True)
            sheet_preview(a.out, nm, os.path.join(a.out, "_看", nm + ".png"))
