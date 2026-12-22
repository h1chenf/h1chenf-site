"""把走、跑、停、转身、影穿整套（loco_lib.py）烘成游戏用的图和表（12-22）。

    python bake_loco.py --out 输出目录            烘图 + 写表（约一分钟，四个进程）
    python bake_loco.py --out 输出目录 --table    图不动，只重算“怎么接”的表（加了新招以后跑这个，输出目录填 game/loco）

输出：
  loco.json             全部数据（格式见下）
  trace.json            乱按 100 秒的记录：每个 tick 按了什么、该放哪一格、身子在哪。游戏里的 loco_test.gd 拿它逐格对规则
  px_color / px_normal / px_mask.png      像素房间用（主角 60 像素高），三张同一套格子
  oil_N.png / oil_N_n.png                 油画房间用（360 像素高），分几页。图多，压成两字节一像素（动作包是五字节），画法见 loco_figure.gdshader：
                                          oil_N    灰度：0–64 = 边上那一像素盖住了多少，64–255 = 往里离轮廓多远（量程 DEEP 像素）
                                          oil_N_n  一半大小：R G = 法线 x y，B = 0 普通 / 128 引线 / 255 刀

loco.json（长度是像素世界的像素，60 像素 = 1.75 米，x 朝前为正；tick = 1/60 秒）：
  “格”= 某一段的某个 tick，全部排成一列编号；“图”= 真烘出来的一张。差不到 MERGE_CM 的格共用一张图。
  img    [每格用哪张图]                adv  [每格身子比上一格往前走了多少]
  clips  [[名字, 从第几格起, 几格, 循环?, 归哪类, 闪避落地是第几格（没有 = -1）]]      归哪类：idle / walk / run / dash（给别的脚本认）
  after  [每段播完接哪一格 × 5 种想法]   想法 = 站 / 走 / 跑 / 往回走 / 往回跑；数 = 格 * 2 + 朝向翻不翻
  go     {想法: [每格]}                现在画着这一格、想换去做别的：-1 = 本来就在做；否则 = 格 * 32 + 再等几个 tick * 2 + 朝向翻不翻
                                       七种想法：idle walk run backwalk backrun dodge backdodge（back = 往身后）
  enter  {别的动作: {想法: [它的每一帧]}}  从招式、落地、受击出来时从哪一格接起（按剪影最像挑的）
  px     {sheet: [宽, 高], rects: [[x, y, w, h, ox, oy], ...]}
  oil    {pages: [[宽, 高], ...], rects: [[第几页, x, y, w, h, ox, oy], ...], px_per_m, edge_px}
  foot   [每张图踩着的那只脚在身子前面多远，没踩着 = null]   像素房间用它把踩住的脚钉在同一列像素上
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake3 as B                                               # noqa: E402
import hero_palette as PAL                                      # noqa: E402
import loco_lib as LL                                           # noqa: E402

MERGE_CM = 0.45                                                 # 整个人没有一处差过这么多就算同一张图
PAGE = 8192                                                     # 油画图一页最大多宽多高
DEEP = 12                                                       # 油画图里“离轮廓多远”记到几像素（干笔边和边光只用得到 6）
WANTS = ("idle", "walk", "run", "backwalk", "backrun")
PPM = B.PPM

_G = {}


def kind_of(c):
    if c.goal == "dodge":
        return "dash"
    if c.goal in ("run", "stop") or c.name.startswith("跑"):
        return "run"
    return "walk" if c.goal in ("walk", "back") else "idle"


# ================================================================ 哪些格要一张自己的图
def shown(L):
    """真会画出来的格：过渡的第 0 格就是上一段正画着的那一格，不用再画。"""
    return [c.base + k for c in L.clips.values() for k in range(0 if c.loop else 1, c.n)]


def _skin(i):
    L, pick = _G["L"], _G["pick"]
    nm, k = L.ids[i]
    c = L.clips[nm]
    st = c.sts[k]
    a, b = L.m.r.skin(st, st["c"]["fist"])
    V = np.concatenate([a, b]).astype(np.float32)
    V[:, 0] -= 0.0 if c.loop else c.root[k] * LL.PX
    return V if pick is None else V[pick][:, [0, 2]]


def merge(L, pool_n=4):
    """差不多一样的格并到一张图上（站住以后、各种停法的尾巴、慢动作）。"""
    r = L.m.r
    rng = np.random.default_rng(1)
    n0, n1 = len(r.V), len(r.SV)
    _G["pick"] = np.concatenate([np.sort(rng.choice(n0, 900, replace=False)), n0 + np.arange(n1)])
    ids = shown(L)
    with mp.get_context("fork").Pool(pool_n) as pool:
        P = np.array(pool.map(_skin, ids, chunksize=32))
    n = len(ids)
    X = P.reshape(n, -1)
    keep, rep = [], np.zeros(n, int)
    C = X[:, ::37]                                              # 先拿几十个点粗筛
    lim = MERGE_CM / 100
    for a in range(n):
        if keep:
            K = np.array(keep)
            q = K[np.abs(C[K] - C[a]).max(1) < lim]
            if len(q):
                d = np.sqrt(((X[q] - X[a]).reshape(len(q), -1, 2) ** 2).sum(2)).max(1)
                j = int(d.argmin())
                if d[j] < lim:
                    rep[a] = q[j]
                    continue
        keep.append(a)
        rep[a] = a
    img = {k: j for j, k in enumerate(keep)}
    out = np.full(len(L.ids), -1)
    for a, i in enumerate(ids):
        out[i] = img[rep[a]]
    for c in L.clips.values():
        if not c.loop:                                          # 第 0 格不画；给它填下一格的图，免得查表查出 -1
            out[c.base] = out[c.base + 1]
    return out, [ids[k] for k in keep]


# ================================================================ 出图
def anchor(st, x0):
    """踩着的脚（两只都踩着就用前面那只）离身子多远（像素）。"""
    on = [float(q["ball"][0]) for q in st["c"]["st"].values() if q["on"]]
    return (max(on) - x0) * PPM if on else None


def _cells(i):
    L, c, lut, sky = _G["L"], _G["c"], _G["lut"], _G["sky"]
    nm, k = L.ids[i]
    cl = L.clips[nm]
    st = cl.sts[k]
    x0 = 0.0 if cl.loop else cl.root[k] * LL.PX
    _G["pick"] = None
    V = _skin(i)
    c.V = [V]
    r = L.m.r
    c.pts = dict(blade0=[st["G"] + st["d"] * r.blade_from - np.array([x0, 0, 0])], tip=[st["G"] + st["d"] * r.blade_tip - np.array([x0, 0, 0])])
    N = c.normals(0)
    f = anchor(st, x0)
    s = 0.0 if f is None else math.floor(f + 0.5) - f           # 像素那套：整个人挪不到半格，让踩着的脚正好落在整格上
    if f is not None and math.floor(round(f, 2) + 0.5) != math.floor(f + 0.5):
        f += 0.01 if round(f, 2) < f else -0.01                 # 表里只留两位小数：别让它进到另一格去
    c.root = np.array([-s / PPM])
    px = B.pixel_cell(c, 0, N, lut, sky)
    c.root = np.array([0.0])
    oil = squeeze(*B.oil_cell(c, 0, N)) if _G["oil"] else None
    return px, oil, f


def squeeze(cell, org):
    """五字节一像素压成两字节：轮廓合成一路，法线和“这是刀 / 引线”只留一半大小（往外多铺一圈，边上取样不会掉）。"""
    A, keep = cell
    h, w = A.shape[:2]
    h2, w2 = (h + 1) // 2, (w + 1) // 2
    pad = lambda a: np.pad(a, [(0, h2 * 2 - h), (0, w2 * 2 - w)] + [(0, 0)] * (a.ndim - 2))
    cov, d = A[..., 3].astype(np.float32) / 255, A[..., 2].astype(np.float32) / 255 * B.EDGE_PX
    s = np.maximum(np.round(d) - 1, 0) + cov
    v = np.where(s <= 1, s * 0.25, 0.25 + 0.75 * np.minimum((s - 1) / (DEEP - 1), 1))
    blk = lambda a: pad(a).reshape((h2, 2, w2, 2) + a.shape[2:])
    c4 = blk(cov)
    n = (blk((A[..., :2].astype(np.float32) - 127.5) * cov[..., None])).sum((1, 3)) / np.maximum(c4.sum((1, 3)), 1e-3)[..., None]
    k = blk(keep).max((1, 3))
    on = c4.sum((1, 3)) > 0
    for _ in range(2):
        q = np.pad(on, 1)
        cnt, sn, sk = np.zeros((h2, w2), np.float32), np.zeros((h2, w2, 2), np.float32), np.zeros((h2, w2), np.uint8)
        pn, pk = np.pad(n, ((1, 1), (1, 1), (0, 0))), np.pad(k, 1)
        for a in (0, 1, 2):
            for b in (0, 1, 2):
                m = q[a:a + h2, b:b + w2]
                cnt += m
                sn += pn[a:a + h2, b:b + w2] * m[..., None]
                sk = np.maximum(sk, pk[a:a + h2, b:b + w2] * m)
        new = ~on & (cnt > 0)
        n[new], k[new] = sn[new] / cnt[new][:, None], sk[new]
        on = on | new
    H = np.full((h2, w2, 4), 255, np.uint8)
    H[..., :2] = np.clip(n + 128, 0, 255)
    H[..., 2] = k
    return [np.clip(v * 255 + 0.5, 0, 255).astype(np.uint8), H], org


def pages(cells, orgs, out):
    """油画那套：一页放不下就分几页。"""
    todo = sorted(range(len(cells)), key=lambda i: (-cells[i][0].shape[0], -cells[i][0].shape[1], i))
    even = lambda v: (v + 1) // 2 * 2                           # 格子对齐到偶数：一半大小的那张才不会串格
    G, at, size = B.GAP, [None] * len(cells), []
    p, x, y, row, mx = 0, G, G, 0, 0
    for i in todo:
        h, w = map(even, cells[i][0].shape[:2])
        if x + w + G > PAGE:
            x, y, row = G, y + row + G, 0
        if y + h + G > PAGE:
            size.append((mx, y + row + G))
            p, x, y, row, mx = p + 1, G, G, 0, 0
        at[i] = (p, x, y)
        x += w + G
        row, mx = max(row, h), max(mx, x)
    size.append((mx, y + row + G))
    size = [((w + 3) // 4 * 4, (h + 3) // 4 * 4) for w, h in size]
    for q, (W, H) in enumerate(size):
        for j, nm in enumerate(("oil_%d" % q, "oil_%d_n" % q)):
            f = 2 if j else 1
            sh = np.zeros((H // f, W // f) + cells[0][j].shape[2:], np.uint8)
            if j:
                sh[..., :2] = 128
                sh[..., 3] = 255
            for i, (p, x, y) in enumerate(at):
                if p == q:
                    a = cells[i][j]
                    sh[y // f:y // f + a.shape[0], x // f:x // f + a.shape[1]] = a
            _G.setdefault("save", []).append((sh, os.path.join(out, nm + ".png")))
    return dict(pages=[list(s) for s in size], rects=[[p, x, y, c[0].shape[1], c[0].shape[0], int(o[0]), int(o[1])] for (p, x, y), c, o in zip(at, cells, orgs)])


def _save(j):
    a, p = _G["save"][j]
    Image.fromarray(a).save(p, compress_level=6)
    return p


# ================================================================ 怎么接
def tables(L):
    R = LL.Rules(L)
    ids = {n: k for k, n in enumerate(L.ids)}
    go = {g: [] for g in WANTS + ("dodge", "backdodge")}
    for i, (nm, k) in enumerate(L.ids):
        for g in go:
            if "dodge" not in g and R.ok(nm, k, g):
                go[g].append(-1)
            else:
                w, j, _, fl = R.best(nm, k, g)
                go[g].append(j * 32 + w * 2 + int(fl))
    after = []
    for c in L.clips.values():
        row = []
        for g in WANTS:
            if c.loop:
                row.append(c.base * 2)
                continue
            n, k, fl = R.after(c.name, g)
            t = L.clips[n]
            row.append((t.base + (k + 1) % t.n) * 2 + int(fl))
        after.append(row)
    clips = [[c.name, c.base, c.n, int(c.loop), kind_of(c), LL.LAND.get(c.name, -1)] for c in L.clips.values()]
    adv = np.concatenate([c.adv for c in L.clips.values()])
    return dict(clips=clips, adv=[round(float(a), 4) for a in adv], after=after, go=go), R


# ---------------------------------------------------------------- 从别的动作接进来：比剪影
WIN = (96, 200, 100, 120)                                       # 比剪影的窗口：脚底左边、宽、脚底上面、高（像素）


def _box(a):
    """糊一点：差一格像素不算差。"""
    b = np.pad(a.astype(np.float32), 1)
    return (b[:-2, 1:-1] + b[2:, 1:-1] + b[1:-1, :-2] + b[1:-1, 2:] + 2 * b[1:-1, 1:-1]) / 6


def _put(alpha, ox, oy):
    l, w, t, h = WIN
    out = np.zeros((h, w), bool)
    x0, y0 = l - ox, t - oy
    ys, xs = np.nonzero(alpha)
    ys, xs = ys + y0, xs + x0
    m = (ys >= 0) & (ys < h) & (xs >= 0) & (xs < w)
    out[ys[m], xs[m]] = True
    return _box(out).ravel()


def others(game):
    """游戏里别的动作的剪影：大图集里的 + 动作包里的。{名字: [每帧]}"""
    out = {}
    d = json.load(open(os.path.join(game, "hero", "hero_sprites.json"), encoding="utf-8"))
    A = np.asarray(Image.open(os.path.join(game, "hero", "hero_color.png")).convert("RGBA"))[..., 3] > 0
    for nm, a in d["anims"].items():
        if nm in ("idle", "walk", "run", "dash", "attack1", "attack2", "attack3", "thrust", "air_slash", "plunge"):
            continue                                            # 被这一套换掉的、早就不用的
        w, h, cols = a["frame_w"], a["frame_h"], a.get("cols") or 10 ** 6
        fr = []
        for i in range(a["frames"]):
            x, y = (i % cols) * w, a["row_y"] + (i // cols) * h
            fr.append(_put(A[y:y + h, x:x + w], *a["origin"]))
        out[nm] = fr
    for nm in sorted(os.listdir(os.path.join(game, "acts"))):
        p = os.path.join(game, "acts", nm)
        if not os.path.exists(os.path.join(p, "act.json")):
            continue
        a = json.load(open(os.path.join(p, "act.json"), encoding="utf-8"))
        A = np.asarray(Image.open(os.path.join(p, "px_color.png")).convert("RGBA"))[..., 3] > 0
        out["act:" + nm] = [_put(A[y:y + h, x:x + w], ox, oy + round(lf)) for (x, y, w, h, ox, oy), lf in zip(a["px"]["rects"], [0.0] * len(a["ticks"]))]
    return out


def enter_table(L, R, act, px_png, game, log=False):
    """招式收到一半、落地、受击完：接哪一格最像。人那时候基本站着（落地例外：带着走跑的速度），所以挑的时候也看快慢。"""
    A = np.asarray(Image.open(px_png).convert("RGBA"))[..., 3] > 0
    M = np.array([_put(A[y:y + h, x:x + w], ox, oy) for x, y, w, h, ox, oy in act["px"]["rects"]])
    img, adv = np.array(act["img"]), np.array(act["adv"])
    first = lambda names, ks: np.array([L.clips[n].base + k for n in names for k in ks if k < L.clips[n].n - 1])
    walk0 = [n for n in L.clips if n == "起步走" or "改走" in n or n.endswith("晚走") or n.startswith("转后走")]
    run0 = [n for n in L.clips if n == "起步跑" or "又跑" in n or n.endswith("晚跑") or n.startswith("转后跑")]
    idle = [n for n in L.clips if n.startswith(("走停", "起步跑停"))] + ["刹R", "刹L", "转后站", "跑转接站R", "跑转接站L"]
    sets = dict(
        idle=np.concatenate([R.sets["idle"], first(idle, range(0, 30))]),
        walk=first(walk0, range(0, 12)), run=first(run0, range(0, 10)),
        backwalk=first(["站转"] + [n for n in L.clips if n.startswith("走转")], range(0, 4)),
        dodge=R.sets["dodge"], backdodge=R.sets["backdodge"],
        walking=np.arange(L.clips["walk"].base, L.clips["walk"].base + L.clips["walk"].n), running=np.arange(L.clips["run"].base, L.clips["run"].base + L.clips["run"].n))
    sets["backrun"] = sets["backwalk"]
    want_v = dict(idle=0.0, walk=0.0, run=0.0, backwalk=0.0, backrun=0.0, dodge=None, backdodge=None, walking=None, running=None)
    out, worst = {}, []
    area = (M * M).sum(1)
    for nm, fr in others(game).items():
        F = np.array(fr)
        inter = F @ M.T
        D = 1 - 2 * inter / ((F * F).sum(1)[:, None] + area[None])    # 0 = 一模一样，1 = 完全不挨着
        row = {}
        for g, js in sets.items():
            js = np.unique(js)
            d = D[:, img[js]] + (0.0 if want_v[g] is None else 0.07 * np.abs(adv[js] - want_v[g])[None])
            k = d.argmin(1)
            row[g] = [int(js[q]) for q in k]
            worst.append((nm, g, [round(float(D[i, img[js[q]]]), 2) for i, q in enumerate(k)]))
        out[nm] = row
    if log:
        for nm, g, d in worst:
            if g in ("idle", "walk", "run", "dodge"):
                print("  %-14s %-6s" % (nm, g), " ".join("%.2f" % v for v in d))
    return out


def trace(L, n=6000, seed=11):
    """乱按：[[几个 tick, 方向, 跑不跑, 开头按了影穿往哪边（0 = 没按）], ...]，每个 tick 放哪一格 * 2 + 朝左，每 60 个 tick 身子在哪。"""
    rng = np.random.default_rng(seed)
    P = LL.Player(L)
    keys, at, xs = [], [], []
    while len(at) < n:
        d, run = int(rng.choice([0, 0, 1, 1, -1, -1])), bool(rng.random() < 0.6)
        hold = int(rng.choice([2, 5, 9, 14, 22, 40, 90]))
        dg = rng.random() < 0.4
        for q in range(hold):
            P.tick(d, run, dg and q == 0)
            if q == 0:
                keys.append([hold, d, int(run), P.look if P.cd == LL.DODGE_CD else 0])
            at.append((L.clips[P.name].base + P.k) * 2 + int(P.face < 0))
            if len(at) % 60 == 0:
                xs.append(round(P.x, 2))
    return dict(keys=keys, at=at, x=xs)


# ================================================================
def rows(d):
    """一项一行，长表也只占一行。"""
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    out = []
    for k, v in d.items():
        if k in ("go", "enter"):
            out.append(" %s: {\n%s\n }" % (j(k), ",\n".join("  %s: %s" % (j(a), j(b)) for a, b in v.items())))
        else:
            out.append(" %s: %s" % (j(k), j(v)))
    return "{\n" + ",\n".join(out) + "\n}\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--game", default=os.path.join(HERE, *[".."] * 4, "game"), help="游戏工程（拿别的动作的剪影来对），默认是仓库里的 game/")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--no-oil", action="store_true")
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    say = lambda s: print("%5.1f 秒  %s" % (time.time() - t0, s), flush=True)
    os.makedirs(a.out, exist_ok=True)
    L = LL.Lib.cached()
    _G["L"] = L
    say("动作 %d 段 %d 格" % (len(L.clips), len(L.ids)))
    tb, R = tables(L)
    say("怎么接的表算好了")
    path = os.path.join(a.out, "loco.json")
    if a.table:
        old = json.load(open(path, encoding="utf-8"))
        act = {**old, **tb}
    else:
        img, reps = merge(L)
        say("并成 %d 张图" % len(reps))
        r = L.m.r
        c = B.Clip("loco", [_skin_one(L, reps[0])], np.concatenate([r.T, r.ST + len(r.V)]), np.concatenate([r.I, r.SI]), len(r.V), [0.0], {}, r.mid)
        lut = np.zeros((max(c.mid.values()) + 1, 3, 3))
        for n, i in c.mid.items():
            lut[i] = np.array(PAL.RAMPS[n])
        sky = np.array(PAL.SKY_DIR, float)
        _G.update(c=c, lut=lut, sky=sky / np.linalg.norm(sky), oil=not a.no_oil)
        with mp.get_context("fork").Pool(4) as pool:
            res = pool.map(_cells, reps, chunksize=8)
        say("画完")
        act = dict(格式=1, title="走、跑、停、转身、影穿", tick="1/60 秒", img=[int(v) for v in img], **tb)
        act["foot"] = [None if q[2] is None else round(q[2], 2) for q in res]
        act["px"] = B.write_sheets([q[0][0] for q in res], [q[0][1] for q in res], ("px_color", "px_normal", "px_mask"), (None, (128, 128, 255, 0), None), a.out)
        if not a.no_oil:
            act["oil"] = pages([q[1][0] for q in res], [q[1][1] for q in res], a.out)
            act["oil"]["px_per_m"], act["oil"]["edge_px"] = PPM * B.S, DEEP
            with mp.get_context("fork").Pool(4) as pool:
                pool.map(_save, range(len(_G["save"])), chunksize=1)
        say("存好图")
    act["enter"] = enter_table(L, R, act, os.path.join(a.out, "px_color.png"), a.game, a.log)
    with open(path, "w", encoding="utf-8") as f:
        f.write(rows(act))
    with open(os.path.join(a.out, "trace.json"), "w", encoding="utf-8") as f:
        f.write(rows(trace(L)))
    p = act["px"]["sheet"]
    o = act.get("oil", dict(pages=[]))["pages"]
    say("像素图集 %dx%d（显存 %.0f MB）  油画 %s（显存 %.0f MB）  表 %.0f KB" % (*p, p[0] * p[1] * 12 / 1e6, " ".join("%dx%d" % tuple(q) for q in o),
                                                                       sum(q[0] * q[1] for q in o) * 2 / 1e6, os.path.getsize(path) / 1e3))


def _skin_one(L, i):
    _G["pick"] = None
    return _skin(i)


if __name__ == "__main__":
    main()
