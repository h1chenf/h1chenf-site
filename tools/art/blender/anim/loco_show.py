"""走、跑、影穿新旧对比短片：同一串按键，上半屏是游戏里原来的图和原来的规则，下半屏是 loco_lib.py 的新动作。

  python loco_show.py --out 目录 --art /mnt/project-files/art-tools --old 工程/oil/art [--take 0,2] [--still 100,200] [--slow 3]

  * 新的一排：每格用 bake3.oil_cell 烘成和游戏里一样的剪影图；旧的一排：直接读游戏里的图集。
    两排用同一份墨剪影着色（干笔边和边光照抄 game/oil/shaders/hero_figure.gdshader），所以画风、光、大小完全一样，只差动作。
  * 背景是残亭的画层。没有刀光、没有拖影。
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import bake3 as BK
import loco_lib as LL

W, H = 1920, 1080
CANVAS_PPM, FEET, K = 164.5714, 1469.6, 1.25                  # 画层每米多少像素、脚踩的那一行、放大几倍（正好 1:1 用油画房间的图）
PPM = CANVAS_PPM * K
STRIP, GROUND = 536, 452                                     # 一排多高、脚踩在这一排的第几行
FPS = 60.0

# 一段一个题目：(题目, 开头站在画层左边起几米, 按键表, 演完再慢放哪几处)。
# 按键表一行 = (几个 tick, 方向, 跑, 影穿, 字幕)，影穿是这一行的第一个 tick 按下；慢放一处 = (第几行, 从这一行开头起几个 tick)
TAKES = [
    ("走路", 7.4, [
        (20, 0, 0, 0, "站着"),
        (92, 1, 0, 0, "按住 →"),
        (44, 0, 0, 0, "松手"),
        (62, -1, 0, 0, "按住 ←"),
        (42, 0, 0, 0, "松手"),
    ], [(2, 26), (3, 30)]),
    ("跑步", 6.4, [
        (14, 0, 0, 0, "站着"),
        (74, 1, 1, 0, "按住 → 和跑"),
        (46, 0, 0, 0, "松手"),
        (52, -1, 1, 0, "按住 ← 和跑"),
        (58, 1, 1, 0, "跑着按 →"),
        (46, 0, 0, 0, "松手"),
    ], [(1, 26), (2, 24), (4, 32)]),
    ("闪避（影穿）", 8.9, [
        (14, 0, 0, 0, "站着"),
        (8, 1, 0, 1, "→ 和影穿"),
        (38, 0, 0, 0, "→ 和影穿"),
        (8, -1, 0, 1, "← 和影穿（往身后闪）"),
        (40, 0, 0, 0, "← 和影穿（往身后闪）"),
        (36, 1, 0, 0, "按住 →"),
        (36, 1, 0, 1, "走着影穿，接着走"),
        (34, -1, 1, 0, "按住 ← 和跑"),
        (36, -1, 1, 1, "跑着影穿，接着跑"),
        (44, 0, 0, 0, "松手"),
    ], [(1, 30), (3, 34), (8, 28)]),
    ("连着乱按", 9.4, [
        (12, 0, 0, 0, "站着"),
        (36, 1, 1, 0, "→ 跑"),
        (17, 0, 0, 0, ""),
        (26, -1, 1, 0, "← 跑"),
        (31, 1, 1, 0, "→ 跑"),
        (23, -1, 1, 0, "← 跑"),
        (29, -1, 0, 0, "←"),
        (21, -1, 0, 1, "← 影穿"),
        (24, -1, 0, 0, "←"),
        (26, 1, 0, 1, "→ 影穿"),
        (20, -1, 0, 0, "←"),
        (32, 1, 0, 0, "→"),
        (24, -1, 1, 1, "← 跑 影穿"),
        (44, 0, 0, 0, ""),
    ], []),
]


def timeline(keys):
    """按键表摊成一格一格：[(方向, 跑, 影穿, 字幕)]，和每一行从第几格开始。"""
    out, at = [], []
    for n, d, run, dg, cap in keys:
        at.append(len(out))
        out += [(d, bool(run), bool(dg and k == 0), cap) for k in range(n)]
    return out, at


# ================================================================ 旧的：照抄 player.gd 里 12-22 以前的走、跑、影穿
class Old:
    WALK, RUN, DODGE, T_DODGE, CD = 68.0, 150.0, 300.0, 0.22, 0.35

    def __init__(self, meta, x=0.0):
        self.a, self.x, self.v, self.face = meta["anims"], x, 0.0, 1
        self.anim, self.i, self.acc = "idle", 0, 0.0
        self.dt, self.out, self.cd = -1.0, 0.0, 0.0

    def tick(self, d, run, dodge):
        D = 1 / FPS
        self.cd, self.out = max(self.cd - D, 0), max(self.out - D, 0)
        if dodge and self.dt < 0 and self.cd <= 0:
            self.face = d or self.face
            self.dt, self.out = 0.0, 0.0
        a = 0 if self.out > 0 else d
        if self.dt >= 0:
            self.dt += D
            v = self.DODGE * 0.15
            if self.dt > 0.04:
                k = min(1.0, (self.dt - 0.04) / (self.T_DODGE - 0.04))
                v = self.DODGE * (1.62 + (0.5 - 1.62) * k)
            self.v = self.face * v
            if self.dt >= self.T_DODGE:
                self.dt, self.cd, self.out, self.v = -1.0, self.CD, 0.2, self.face * self.DODGE * 0.3
        elif self.out > 0:
            s = 900.0 * D
            self.v = self.v - math.copysign(min(s, abs(self.v)), self.v)
        else:
            self.v = a * (self.RUN if run else self.WALK)
        self.x += self.v * D
        if a and self.dt < 0:
            self.face = a
        if self.dt >= 0:
            self._set("dash", 0 if self.dt < 0.04 else 1 if self.dt < 0.13 else 2)
        elif self.out > 0:
            self._set("dash", 3 if self.out > 0.11 else 4 if self.out > 0.05 else 5)
        else:
            nm, sc = ("idle", 1.0) if a == 0 else ("run", 1.25) if run else ("walk", 1.0)
            if nm != self.anim:
                self.anim, self.i, self.acc = nm, 0, 0.0
            else:
                self.acc += D
                st = 1 / (12.0 * sc)
                while self.acc >= st:
                    self.acc -= st
                    self.i = (self.i + 1) % self.a[nm]["frames"]
        return self.anim, self.i, self.face, self.x

    def _set(self, nm, i):
        self.anim, self.i, self.acc = nm, i, 0.0


# ================================================================ 墨剪影（照抄着色器）
class Ink:
    INK, MIST = np.array([0.030, 0.031, 0.036]), np.array([0.50, 0.51, 0.53])

    def __init__(self, noise):
        self.n = np.asarray(Image.open(noise).convert("L")).astype(np.float32) / 255

    def noise(self, u, v):
        n = self.n
        h, w = n.shape
        x, y = (u * w - 0.5), (v * h - 0.5)
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = (x - x0).astype(np.float32), (y - y0).astype(np.float32)
        g = lambda a, b: n[b % h, a % w]
        return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy

    def __call__(self, nx, ny, d, cov, thr, bld, org, boil, face):
        """nx ny 法线，d 离轮廓多少像素，cov 覆盖率，thr / bld 引线 / 刀。返回 RGBA uint8。"""
        h, w = cov.shape
        X, Y = np.meshgrid(np.arange(w) + 0.5 - org[0], np.arange(h) + 0.5 - org[1])
        u, v = X * 0.011 + boil * 0.37, Y * 0.005 + boil * 0.61
        n, n2 = self.noise(u, v), self.noise(u * 3.1 + 0.5, v * 3.1 + 0.5)
        keep = np.maximum(thr, bld)
        a = cov * np.clip((d + 1 - 4.8 * (n * 0.75 + n2 * 0.25) * (1 - keep)) / 1.6, 0, 1)
        q = np.clip((n2 - 0.78) / 0.17, 0, 1)
        a *= 1 - 0.45 * q * q * (3 - 2 * q) * (d <= 3) * (1 - keep)
        L = np.array([0.35 * face, 0.6])
        L /= np.linalg.norm(L)
        m = np.maximum(np.hypot(nx, ny), 1e-4)
        fc = np.clip(0.45 + 0.55 * (nx / m * L[0] + ny / m * L[1]), 0, 1)
        r = np.clip(d / 6.0, 0, 1)
        rim = (1 - r * r * (3 - 2 * r)) * 0.22 * fc
        c = self.INK + (0.035 * ((fc - 0.6) + (n - 0.5) * 0.8) * (1 - keep))[..., None]
        c = np.maximum(c, 0) * (1 - rim[..., None]) + self.MIST * rim[..., None] + (0.05 * bld)[..., None] * np.array([0.9, 0.95, 1.05])
        out = np.empty((h, w, 4), np.uint8)
        out[..., :3] = np.clip(c * 255 + 0.5, 0, 255)
        out[..., 3] = np.clip(a * 255 + 0.5, 0, 255)
        return out


def finish(im, org, face):
    """转好朝向，再在脚下接一小段倒影。返回 (图, 脚在图里哪儿)。"""
    ox, oy = org
    if face < 0:
        im, ox = im[:, ::-1], im.shape[1] - ox
    if im.shape[0] < oy:                                      # 整个人离了地：下面补到地面那一行
        im = np.concatenate([im, np.zeros((oy - im.shape[0],) + im.shape[1:], np.uint8)])
    h, n = im.shape[0], min(80, oy)
    ref = im[oy - n:oy][::-1].copy()
    a = ref[..., 3].astype(np.float32) * 0.42 * ((1 - np.arange(n) / 80.0) ** 2)[:, None]
    ref[..., :3] = (8, 8, 9)
    ref[..., 3] = a.astype(np.uint8)
    out = np.zeros((max(h, oy + n), im.shape[1], 4), np.uint8)
    out[oy:oy + n] = ref
    bot = im[oy:].copy()
    out[:oy] = im[:oy]
    if len(bot):                                              # 脚尖略低于地面线的一两行：盖在倒影上
        m = bot[..., 3:] > out[oy:h, :, 3:]
        out[oy:h] = np.where(m, bot, out[oy:h])
    return out, (ox, oy)


# ================================================================ 场景
def scene(art):
    d = os.path.join(art, "oil-layers", "画层")
    L = json.load(open(os.path.join(d, "layers.json"), encoding="utf-8"))
    im = Image.open(os.path.join(d, "far_远景.png")).convert("RGBA")
    x0, y0, x1, y1 = L["tower"]["box"]
    tw = Image.open(os.path.join(d, "tower_针塔_带透明.png")).convert("RGBA")
    im.alpha_composite(tw if tw.size == (x1 - x0, y1 - y0) else tw.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    im.alpha_composite(Image.open(os.path.join(d, "near_近景_带透明.png")).convert("RGBA"))
    im = im.convert("RGB")
    top = FEET - GROUND / K
    im = im.crop((0, int(round(top)), im.size[0], int(round(top + STRIP / K)) + 1))
    im = im.resize((int(im.size[0] * K), int(im.size[1] * K)), Image.LANCZOS)
    return np.asarray(im)[:STRIP].copy()


def follow(xs, w, faces):
    """镜头：跟着人走，稍微看前面一点，慢慢跟上。"""
    out, c, v = [], None, 0.0
    for x, f in zip(xs, faces):
        t = x + 70 * f
        if c is None:
            c = t
        v += (0.010 * (t - c) - 0.19 * v)
        c += v
        out.append(int(round(min(max(c - W / 2, 0), w - W))))
    return out


def font(sz):
    p = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
    return ImageFont.truetype(p, sz) if os.path.exists(p) else ImageFont.load_default()


# ================================================================ 出每一格
G = {}


def new_cell(key):
    nm, k, face, boil = key
    c = G["clips"][nm]
    j = G["idx"][nm][k]
    (A, keep), org = BK.oil_cell(c, j, c.normals(j))
    A = A.astype(np.float32)
    kp = keep.astype(np.float32) / 255
    im = G["ink"](A[..., 0] / 127.5 - 1, A[..., 1] / 127.5 - 1, A[..., 2] / 255 * 24, A[..., 3] / 255,
                  np.clip(kp * 2, 0, 1) * (kp < 0.75), np.clip(kp * 2 - 1, 0, 1), org, boil, face)
    return finish(im, org, face)


def old_cell(key):
    nm, i, face = key
    m = G["meta"]["anims"][nm]
    w, h, c = m["frame_w"], m["frame_h"], m["cols"]
    x, y = i % c * w, i // c * h
    if nm not in G.setdefault("sheet", {}):
        G["sheet"][nm] = [np.asarray(Image.open(os.path.join(G["old"], "hero", nm + s + ".png")).convert("RGBA")) for s in ("", "_mask")]
    A, M = (q[y:y + h, x:x + w].astype(np.float32) / 255 for q in G["sheet"][nm])
    org = m["origin"]
    im = G["ink"](A[..., 0] * 2 - 1, A[..., 1] * 2 - 1, M[..., 2] * G["meta"]["edge_px"], A[..., 3], M[..., 0], M[..., 1], (-x, -y), i // 3, face)
    return finish(im, org, face)


def paste(dst, im, x, y):
    h, w = im.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    s = im[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:].astype(np.uint16)
    d = dst[y0:y1, x0:x1]
    d[:] = ((s[..., :3] * a + d * (255 - a) + 127) // 255).astype(np.uint8)


def caption(text, tag="", title=""):
    im = Image.new("L", (W, 44), 0)
    d = ImageDraw.Draw(im)
    f = font(28)
    d.text((30, 5), title, font=f, fill=235)
    d.text(((W - d.textlength(text, font=f)) / 2, 5), text, font=f, fill=235)
    if tag:
        d.text((W - 30 - d.textlength(tag, font=f), 5), tag, font=f, fill=200)
    return np.asarray(im)


def compose(t, tag=""):
    f = np.zeros((H, W, 3), np.uint8)
    f[:] = (13, 13, 15)
    for row, (pos, cam, cells) in enumerate((G["o"], G["n"])):
        y0 = 0 if row == 0 else H - STRIP
        st = f[y0:y0 + STRIP]
        st[:] = G["bg"][:, cam[t]:cam[t] + W]
        key, x = pos[t]
        im, (ox, oy) = cells[key]
        paste(st, im, int(round(x)) - cam[t] - ox, GROUND - oy)
        lb = G["lab"][row]
        a = lb[..., None].astype(np.uint16)
        r = st[16:16 + lb.shape[0], 28:28 + lb.shape[1]]
        r[:] = ((np.array([236, 232, 222]) * a + r * (255 - a)) // 255).astype(np.uint8)
    # 中间一条字幕：左边是题目，正中是现在按着什么，右边是慢放几倍
    k = (G["keys"][t][3], tag)
    if k not in G["cap"]:
        G["cap"][k] = caption(k[0], tag, G["title"])
    y = H // 2 - 22
    b = f[y:y + 44]
    b[:] = (b * 0.30 + np.array([13, 13, 15]) * 0.70).astype(np.uint8)
    a = G["cap"][k][..., None].astype(np.uint16)
    b[:] = ((np.array([236, 226, 200]) * a + b * (255 - a)) // 255).astype(np.uint8)
    return f


def encode(job):
    path, ticks, rep, tag = job
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                           "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "veryfast", path], stdin=subprocess.PIPE)
    for t in ticks:
        b = compose(t, tag).tobytes()
        for _ in range(rep):
            ff.stdin.write(b)
    ff.stdin.close()
    ff.wait()
    return path


def take(a, j, lib, meta):
    """渲第 j 段：先按原速演一遍，再把几处慢放一遍。返回这一段的几个小片子。"""
    title, x0, tab, slow = TAKES[j]
    keys, at = timeline(tab)
    P, O = LL.Player(lib, 0.0), Old(meta, 0.0)
    npos, opos = [], []
    for t, (d, run, dg, _) in enumerate(keys):
        st, nm, k, jump = P.tick(d, run, dg)
        npos.append(((nm, k, P.face, t // 12), (x0 + P.x * LL.PX) * PPM))
        an, i, f, x = O.tick(d, run, dg)
        opos.append(((an, i, f), (x0 + x * LL.PX) * PPM))
    need = {}
    for (nm, k, _, _), _ in npos:
        need.setdefault(nm, set()).add(k)
    rig = lib.m.r
    clips, idx = {}, {}
    T, I = np.concatenate([rig.T, rig.ST + len(rig.V)]), np.concatenate([rig.I, rig.SI])
    for nm, ks in need.items():
        ks = sorted(ks)
        idx[nm] = {k: j for j, k in enumerate(ks)}
        V, root = [], []
        c = lib.clips[nm]
        for k in ks:
            st = c.sts[k]
            V.append(np.concatenate(rig.skin(st, st["c"]["fist"])).astype(np.float32))
            root.append(0.0 if c.loop else float(c.root[k]) * LL.PX)          # 循环的每一格本来就是以根为原点画的
        clips[nm] = BK.Clip(nm, V, T, I, len(rig.V), root, {}, rig.mid)
    G.update(clips=clips, idx=idx, keys=keys, cap={}, title=title, sheet={})
    ctx = mp.get_context("fork")
    nk, ok = sorted({p[0] for p in npos}), sorted({p[0] for p in opos})
    with ctx.Pool(4) as pool:
        nc = dict(zip(nk, pool.map(new_cell, nk, chunksize=8)))
        oc = dict(zip(ok, pool.map(old_cell, ok, chunksize=2)))
    w = G["bg"].shape[1]
    G["o"] = (opos, follow([p[1] for p in opos], w, [p[0][2] for p in opos]), oc)
    G["n"] = (npos, follow([p[1] for p in npos], w, [p[0][2] for p in npos]), nc)
    span = [(min(p[1] for p in q) / PPM, max(p[1] for p in q) / PPM) for q in (opos, npos)]
    print("%s：%d tick（%.1f 秒）；走动范围 旧 %.1f–%.1f 米，新 %.1f–%.1f 米；新动作用到 %d 格" % (title, len(keys), len(keys) / 60, *span[0], *span[1], len(nk)))
    json.dump(dict(marks=[(t, r[4]) for t, r in zip(at, tab)], keys=[k[:3] for k in keys], cam=dict(old=G["o"][1], new=G["n"][1]),
                   new=[[*p[0][:3], round(p[1] / PPM, 4)] for p in npos], old=[[*p[0], round(p[1] / PPM, 4)] for p in opos], jumps=[[str(q) for q in r] for r in P.log]),
              open(os.path.join(a.out, "_走位%d.json" % j), "w"), ensure_ascii=False)
    if a.still:
        for t in a.still.split(","):
            Image.fromarray(compose(int(t))).save(os.path.join(a.out, "still_%d_%04d.png" % (j, int(t))))
        return []
    n, jobs = len(keys), []
    cut = [round(n * i / 4) for i in range(5)]
    for i in range(4):
        jobs.append((os.path.join(a.out, "_t%d_%02d.mp4" % (j, i)), range(cut[i], cut[i + 1]), 1, ""))
    for i, (r, l) in enumerate(slow if a.slow > 1 else ()):
        jobs.append((os.path.join(a.out, "_t%d_s%d.mp4" % (j, i)), range(max(0, at[r] - 4), min(n, at[r] + l)), a.slow, "慢放 1/%d" % a.slow))
    with ctx.Pool(4) as pool:
        return pool.map(encode, jobs, chunksize=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--art", required=True)
    ap.add_argument("--old", required=True, help="游戏工程的 oil/art（里面有 hero/ 和 brush_noise.png）")
    ap.add_argument("--take", default="", help="只渲哪几段，如 0,2；不写就全渲。拼片子时用各段最近一次渲的")
    ap.add_argument("--still", default="", help="只出这几个 tick 的静图")
    ap.add_argument("--slow", type=int, default=3, help="慢放几倍")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    meta = json.load(open(os.path.join(a.old, "hero", "hero.json")))
    lib = LL.Lib.cached()
    G.update(ink=Ink(os.path.join(a.old, "brush_noise.png")), meta=meta, old=a.old, bg=scene(a.art), lab=[])
    for s in ("现在的", "新的"):
        im = Image.new("L", (150, 46), 0)
        ImageDraw.Draw(im).text((0, 0), s, font=font(34), fill=240)
        G["lab"].append(np.asarray(im))
    for j in [int(q) for q in a.take.split(",")] if a.take else range(len(TAKES)):
        ps = take(a, j, lib, meta)
        if ps:
            join(ps, os.path.join(a.out, "_段%d.mp4" % j), True)
    ps = [os.path.join(a.out, "_段%d.mp4" % j) for j in range(len(TAKES))]
    if not a.still and all(os.path.exists(p) for p in ps):
        out = os.path.join(a.out, "走跑影穿_新旧对比.mp4")
        join(ps, out, False)
        print(out, os.path.getsize(out) // 1024, "KB")


def join(ps, out, rm):
    lst = out[:-4] + "_list.txt"
    with open(lst, "w") as f:
        f.write("".join("file '%s'\n" % os.path.basename(p) for p in ps))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out], check=True)
    for p in (ps if rm else []) + [lst]:
        os.remove(p)


if __name__ == "__main__":
    main()
