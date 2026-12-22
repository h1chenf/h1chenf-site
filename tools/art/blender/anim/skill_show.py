"""把 skills3.py / skills4.py 里的一招放进残亭那一屏出短片（不进游戏，只给人看动作）：

    python skill_show.py --move chansi --out 目录 --art /mnt/project-files/art-tools --foes 解开的怪物图集目录

画面 = 残亭画层（远景 + 针塔 + 近景）+ 敌人（缄伞，用游戏里现成的图集）+ 主角（按正式色板三档上色）。
先用推近的镜头正常速度放两遍，再 1/4 慢放一遍，最后用游戏镜头的大小（主角约 180 像素高）再放两遍。
没有刀光、没有残影；砍中时溅一点墨点。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import hero_palette as PAL
from body3 import Body, Rig3, smooth, Z
import skills3
import skills4

MOVES = {**skills3.MOVES, **skills4.MOVES}

ap = argparse.ArgumentParser()
ap.add_argument("--move", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--art", required=True)
ap.add_argument("--foes", required=True)
ap.add_argument("--name", default="")
ap.add_argument("--sheet", type=int, default=0, help="每几个成片 tick 一格，只出逐格图")
ap.add_argument("--still", default="", help="只出这几个成片 tick 的静图（逗号分开），不出片")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

TITLE = dict(chansi="缠丝", fanyao="翻鹞", chuanzhen="穿针", feisuo="飞梭", jianzhu="剪烛", yishan="一闪", huizhen="回针")[args.move]
W, H = 1920, 1080
CANVAS_PPM, FEET = 164.5714, 1469.6                        # 画层每米多少像素、脚踩的那一行
GAP = 1563.0                                                # 亭子两根柱子中间
RIGHT, UP, TOWARD = np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, -1.0, 0])

# ------------------------------------------------------------------ 场景
def scene():
    d = os.path.join(args.art, "oil-layers", "画层")
    L = json.load(open(os.path.join(d, "layers.json")))
    im = Image.open(os.path.join(d, "far_远景.png")).convert("RGBA")
    tw = Image.open(os.path.join(d, "tower_针塔_带透明.png")).convert("RGBA")
    if tw.size == im.size:
        im.alpha_composite(tw)
    else:
        x0, y0, x1, y1 = L["tower"]["box"]
        im.alpha_composite(tw.resize((x1 - x0, y1 - y0), Image.LANCZOS) if tw.size != (x1 - x0, y1 - y0) else tw, (x0, y0))
    im.alpha_composite(Image.open(os.path.join(d, "near_近景_带透明.png")).convert("RGBA"))
    return im.convert("RGB")


class Cam:
    """画面里的一块取景：k = 画层缩放，cx = 画层里哪一列对着画面中间，feet = 脚那一行落在画面哪里。"""
    def __init__(self, base, k, cx, feet):
        self.ppm = CANVAS_PPM * k
        w, h = W / k, H / k
        x0, y0 = cx - w / 2, FEET - feet / k
        x0 = min(max(0.0, x0), base.size[0] - w)
        y0 = min(max(0.0, y0), base.size[1] - h)
        self.bg = base.crop((int(round(x0)), int(round(y0)), int(round(x0 + w)), int(round(y0 + h)))).resize((W, H), Image.LANCZOS)
        self.x0, self.y0, self.k = x0, y0, k
        self.feet = (FEET - y0) * k

    def px(self, x, z=0.0):
        return ((OX + x * CANVAS_PPM - self.x0) * self.k, self.feet - z * self.ppm)


# ------------------------------------------------------------------ 主角
rig = Rig3()
KB = -1                                                     # 回针：第几个成片 tick 架住


class Joined:
    """回针分前后两半（架刀 / 反击）：前面站着等一会儿，架刀，刀来的那一刻接后半。"""
    def __init__(self, wait, held):
        a, b = MOVES["huizhen_a"](Body(rig)), MOVES["huizhen_b"](Body(rig))
        a.build()
        b.build()
        self.frames = [a.frames[0]] * wait + a.frames[:held] + b.frames
        self.at = wait + held
        self.hits = [self.at + b.real(h) for h in b.hits]
        self.W = np.arange(len(self.frames), dtype=float)
        self.rope = None
        self.rep = dict(前半=a.check(), 后半=b.check())

    def real(self, h):
        return h

    def check(self):
        return self.rep


if args.move == "huizhen":
    mv = Joined(24, 12)
    KB = mv.at
else:
    mv = MOVES[args.move](Body(rig))
    mv.build()
rep = mv.check()
F = mv.frames
N = len(F)
HIT = [mv.real(h) for h in mv.hits]
xs = np.concatenate([[st["head"][rig.i["hips"]][0], (st["G"] + st["d"] * rig.blade_tip)[0]] for st in F])
FOE = dict(chansi=1.95, fanyao=2.95, chuanzhen=2.05, feisuo=3.45, jianzhu=1.72, yishan=2.05, huizhen=2.45)[args.move]
lo, hi = min(xs.min(), 0), max(xs.max(), FOE + (3.2 if args.move in ("chansi", "jianzhu") else 1.6))
OX = GAP - ((lo + hi) / 2 + dict(chansi=0.45, fanyao=0.35).get(args.move, 0.0)) * CANVAS_PPM

T = np.concatenate([rig.T, rig.ST + len(rig.V)])
I = np.concatenate([rig.I, rig.SI])
inv = {v: k for k, v in rig.mid.items()}
LUT = np.zeros((max(inv) + 1, 3, 3))
for k, n in inv.items():
    LUT[k] = np.array(PAL.RAMPS[n]) * 255
SKY = np.array(PAL.SKY_DIR, float)
SKY = (RIGHT * SKY[0] + UP * SKY[1] + TOWARD * SKY[2]) / np.linalg.norm(SKY)


def hero(im, dr, cam, st, ss):
    V, S = rig.skin(st, st["c"]["fist"])
    P = np.concatenate([V, S])
    x0, y0 = cam.px(0.0)
    X_ = (P[:, 0] * cam.ppm + x0) * ss
    Y_ = (y0 - P[:, 2] * cam.ppm) * ss
    z = -P[:, 1][T].mean(1)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n *= np.where(n @ TOWARD < 0, -1.0, 1.0)[:, None]
    q = n @ SKY
    band = np.where(q < PAL.BANDS[0], 0, np.where(q > PAL.BANDS[1], 2, 1))
    col = LUT[I, band].astype(int)
    Q = np.stack([X_[T], Y_[T]], axis=2)
    for k in np.argsort(z):
        f = (int(col[k, 0]), int(col[k, 1]), int(col[k, 2]), 255)
        p = Q[k]
        dr.polygon([tuple(p[0]), tuple(p[1]), tuple(p[2])], fill=f, outline=f)


# ------------------------------------------------------------------ 敌人（缄伞，只会挨打）
fd = os.path.join(args.foes, "jiansan")
FJ = json.load(open(os.path.join(fd, "jiansan_anim.json")))
FP = FJ["px_per_m"]
SHEET = {k: Image.open(os.path.join(fd, k + ".png")).convert("RGBA") for k in ("idle", "hit", "death", "jingcheng")}


def dark(im):
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= 0.46
    a[..., 3] = np.clip(a[..., 3] * 1.7, 0, 255)             # 图集的边是虚的（游戏里由着色器收边），这里直接收紧
    return Image.fromarray(a.astype(np.uint8), "RGBA")


SHEET = {k: dark(v) for k, v in SHEET.items()}


def ease(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 2.6


def foe_at(k):
    """第 k 个成片 tick：脚底 x、z、歪多少度、哪段动画第几帧。"""
    x, z, r = FOE, 0.0, 0.0
    clip, t0 = "idle", 0
    if KB >= 0:
        clip = "jingcheng"                                  # 缄伞的“惊撑”：伞尖顶过来，第 35 个 tick 前后打到人
        if k >= KB + 5:
            clip, t0 = "hit", KB + 5                        # 被架住：伞一抖，往后弹开
    for j, h in enumerate(HIT):
        if k >= h:
            clip, t0 = ("death" if j == len(HIT) - 1 else "hit"), h
    q = lambda j, d: ease((k - HIT[j] - 2) / d)
    if args.move == "chansi":
        for j, dx in enumerate((0.60, 1.10, 0.95, 0.95)):
            x += dx * q(j, 16)
    elif args.move == "fanyao":
        a, b, c = HIT
        if k >= a + 2:
            u = min(1.0, (k - a - 2) / (b - a - 2.0))
            x += 0.92 * u
            z = 1.30 * (1 - (1 - u) ** 2)
            r = 20 * u
        if k >= b + 3:
            u = min(1.0, (k - b - 3) / (c - b - 3.0))       # 第二下是往下砍的，敌人被砍得往下坠
            x += 0.72 * u
            z = 1.30 - 1.02 * u ** 1.5
            r = 20 + 14 * u
        if k >= c:
            u = min(1.0, (k - c) / 7.0)
            x += 0.95 * ease((k - c - 2) / 16.0)
            z = 0.28 * (1 - u ** 1.6)
            r = 34 * (1 - u)
    elif args.move == "feisuo":
        x += 0.50 * q(0, 14) + 0.10 * q(1, 14)
        if k >= HIT[2]:
            x -= 0.75 * ease((k - HIT[2] - 6) / 14)         # 往回一拔，敌人被带着往前扑
    elif args.move == "jianzhu":
        for j, dx in enumerate((0.14, 0.10, 0.24, 0.10, 0.12, 0.16, 0.30, 0.18)):
            x += dx * q(j, 7)
        a, b = HIT[-2:]
        if a <= k < b:                                      # 劈下来那一刀把它压得往前一栽
            r = 12.0 * ease((k - a) / 7.0)
            z = -0.05 * ease((k - a) / 7.0)
        if k >= b:                                          # 撩穿的那一格就断开、离地，往后飞出去再摔下来
            u = min(1.0, (k - b) / 34.0)
            x += 2.0 * (1 - (1 - u) ** 1.5)
            z = 2.6 * u * (1 - u) ** 1.15
            r = 12.0 - 46.0 * math.sin(math.pi * min(1.0, u * 1.02)) ** 0.8 - 12.0 * min(1.0, 3 * u)
    elif args.move == "yishan":
        if k >= HIT[0]:                                     # 刀压着它拖过去：当场断开，被带着往前一扯，转着摔下来
            u = min(1.0, (k - HIT[0]) / 26.0)
            x += 0.32 * (1 - (1 - u) ** 2.2)
            z = 1.5 * u * (1 - u) ** 1.2
            r = 24.0 * math.sin(math.pi * u) ** 0.8
    elif args.move == "huizhen":
        x -= 0.55 * smooth((k - 4.0) / (KB - 14.0))         # 先挪近，最后 10 个 tick 猛地顶过来，伞尖正好顶在刀身上
        x -= 0.94 * min(1.0, max(0.0, (k - KB + 10) / 10.0)) ** 2
        x += 0.56 * ease((k - KB - 5) / 9.0)
        x += 1.28 * q(0, 13) + 1.05 * q(1, 14)
        if k > KB + 5:
            r = -9.0 * math.sin(math.pi * min(1.0, (k - KB - 5) / 12.0))
        if k > HIT[0]:
            r = min(r, -13.0 * math.sin(math.pi * min(1.0, (k - HIT[0]) / 15.0)))
    else:
        x += 0.16 * q(0, 12) - 0.16 * q(1, 12)
        if k >= HIT[2]:
            x -= 0.42 * ease((k - HIT[2] - 6) / 10)
    c = FJ["clips"][clip]
    f = int((k - t0) / 60.0 * c["fps"])
    if clip != "idle":
        f = max(1, f)                                       # 第 0 帧还是站着的样子，挨打当下就该变形
    if clip == "jingcheng":
        f = min(f, 7)                                       # 顶在刀上，僵住
    if clip == "death" and args.move in ("jianzhu", "yishan"):
        f = max(f, 2)                                       # 碰到就断，不慢半拍
    if clip == "hit":
        if f >= c["n"]:
            clip, c, f = "idle", FJ["clips"]["idle"], int((k - t0) / 60.0 * 12)
    f = f % c["n"] if c["loop"] else min(f, c["n"] - 1)
    if any(0 <= k - h < 7 for h in HIT):                    # 顿帧里跟着抖一下
        h = [h for h in HIT if 0 <= k - h < 7][0]
        x += 0.018 * (1 if (k - h) % 2 else -1) * (1 - (k - h) / 7)
    return x, z, r, clip, f


def foe(im, cam, k):
    x, z, r, clip, f = foe_at(k)
    c = FJ["clips"][clip]
    fr = c["frames"][f]
    sx, sy, sw, sh = fr["r"]
    ox, oy = fr["o"]
    s = cam.ppm / FP
    sp = SHEET[clip].crop((sx, sy, sx + sw, sy + sh)).resize((max(1, int(sw * s)), max(1, int(sh * s))), Image.LANCZOS)
    px, py = cam.px(x, z)
    if abs(r) > 0.3:                                        # 绕身子中间歪
        piv = (ox * s, oy * s - 0.8 * cam.ppm)
        m = int(max(sp.size) * 1.2)
        big = Image.new("RGBA", (m * 2, m * 2))
        big.alpha_composite(sp, (int(m - piv[0]), int(m - piv[1])))
        big = big.rotate(r, resample=Image.BICUBIC)
        im.alpha_composite(big, (int(px - m), int(py - 0.8 * cam.ppm - m))) if px - m >= 0 and py - 0.8 * cam.ppm - m >= 0 else None
    else:
        im.alpha_composite(sp, (int(px - ox * s), int(py - oy * s)))
    return x, z


def core(k):
    x, z, r, clip, f = foe_at(k)
    return np.array([x, 0.0, z + 0.86])


def contact(cam):
    """砍中的那一格，刀（撞人那一下是整个人）真的压在敌人身上多少厘米。规矩：出伤害那一刻必须碰着，不许隔着空气、不许事后补。"""
    out = {}
    for j, h in enumerate(HIT):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        foe(im, cam, h)
        a = np.asarray(im)[..., 3] > 110
        st = F[h]
        if args.move == "huizhen" and j == 0:               # 肩膀撞上去
            P = np.concatenate(rig.skin(st, st["c"]["fist"]))[:, [0, 2]]
        else:
            P = np.stack([(st["G"] + st["d"] * u)[[0, 2]] for u in np.arange(0.12, rig.blade_tip, 0.01)])
        q = np.array([cam.px(x, z) for x, z in P]).round().astype(int)
        ok = (q[:, 0] >= 0) & (q[:, 0] < W) & (q[:, 1] >= 0) & (q[:, 1] < H)
        on = a[q[ok, 1], q[ok, 0]]
        out[f"第{j + 1}下 tick {h}"] = round(float(np.ptp(P[ok][on][:, 0])) * 100 if len(P) > 200 and on.any() else float(on.sum()), 1)
    return out


# ------------------------------------------------------------------ 墨点、线
rng = np.random.default_rng(7)
DROPS = []
for j, h in enumerate(HIT):
    c = core(h)
    st0, st1 = F[max(0, h - 1)], F[h]
    v = (st1["G"] + st1["d"] * 0.9) - (st0["G"] + st0["d"] * 0.9)
    v = v / max(1e-6, np.linalg.norm(v))
    big = j == len(HIT) - 1
    for _ in range(34 if big else 16):
        sp = rng.uniform(2.0, 9.0 if big else 7.0)
        a = rng.normal(0, 0.42)
        d = np.array([v[0] * math.cos(a) - v[2] * math.sin(a), 0, v[0] * math.sin(a) + v[2] * math.cos(a)])
        DROPS.append((h + 1, c + np.array([rng.normal(0, 0.07), 0, rng.normal(0, 0.12)]), d * sp + Z * rng.uniform(0.0, 1.8), rng.uniform(0.003, 0.012 if big else 0.009)))


def drops(dr, cam, k, ss):
    for h, p, v, rad in DROPS:
        t = (k - h) / 60.0
        if not 0 <= t < 0.40:
            continue
        q = p + v * t * (1 - 1.1 * t) - Z * 4.9 * t * t
        if q[2] < 0.01:
            continue
        w = v * (1 - 2.2 * t) - Z * 9.8 * t
        x, y = cam.px(q[0], q[2])
        l = np.array([w[0], -w[2]]) * 0.016 * cam.ppm
        r = max(0.5, rad * cam.ppm * (1 - t / 0.5))
        dr.line([((x - l[0]) * ss, (y - l[1]) * ss), (x * ss, y * ss)], fill=(16, 17, 19, 255), width=max(1, int(r * 2 * ss)))


def thread(dr, cam, k, ss):
    """穿针：线从敌人身上过来，搭过右肩，缠在刀柄上。松的时候往下垂，拽紧那一下绷直。"""
    if args.move != "chuanzhen" or k < HIT[1] + 1:
        return
    st = F[k]
    a = core(k)
    i = rig.i
    sh = st["head"][i["uarm_R"]] + np.array([0, 0, 0.09])
    g = st["G"]
    end = HIT[2]
    if k > end + 26:
        return
    if k <= end:
        t = mv.W[k]
        tight = smooth((t - 71.5) / 3.0)
        dist = np.linalg.norm(sh - a)
        sag = (0.10 + 0.13 * smooth((t - 50) / 12)) * dist * (1 - tight) * 0.9
    else:
        sag = 0.0
    fade = 1.0 if k <= end + 12 else 1.0 - (k - end - 12) / 14.0
    drop = 0.0 if k <= end + 12 else ((k - end - 12) / 14.0) ** 2 * 0.9
    use_sh = mv.W[k] > 50
    pts = []
    b = sh if use_sh else g
    for u in np.linspace(0, 1, 28):
        p = a + (b - a) * u - Z * (4 * u * (1 - u) * (sag + drop * 0.6))
        p = p + np.array([0, 0, 0.012 * math.sin(k * 2.4) * math.sin(math.pi * u * 3) if end <= k < end + 9 else 0.0])
        pts.append(cam.px(p[0], max(0.02, p[2])))
    if use_sh:
        pts.append(cam.px(g[0], g[2]))
    w = 1.7 if cam.k > 0.9 else 1.2
    dr.line([(x * ss, y * ss) for x, y in pts], fill=(16, 16, 18, int(255 * fade)), width=max(1, int(round(w * ss))), joint="curve")
    # 身上缠的几圈
    n = 0 if k < HIT[1] + 3 else 3
    for q in range(n):
        s = 1.0 if k < end else max(0.55, 1 - (k - end) / 16)
        x, y = cam.px(a[0], a[2] - 0.12 + q * 0.13)
        rx_, ry_ = 0.17 * s * cam.ppm, 0.035 * cam.ppm
        if k < end + 14:
            dr.arc([(x - rx_) * ss, (y - ry_) * ss, (x + rx_) * ss, (y + ry_) * ss], 0, 180, fill=(16, 16, 18, 255), width=max(1, int(round(w * ss))))


def rope(dr, cam, k, ss):
    """飞梭：刀环上拴着的那根线，一路连到手里。"""
    if mv.rope is None or mv.rope[k] is None:
        return
    pts = [cam.px(p[0], max(0.02, p[2])) for p in mv.rope[k]]
    w = 1.9 if cam.k > 0.9 else 1.35
    dr.line([(x * ss, y * ss) for x, y in pts], fill=(16, 16, 18, 255), width=max(1, int(round(w * ss))), joint="curve")


GOLD = (255, 219, 112)                                      # docs/08 vfx_parry_gold：只有架住这一下用


def spark(im, dr, cam, k, ss):
    """架住的金芒：四角星亮一下就收，溅几点金屑。"""
    if KB < 0 or not 0 <= k - KB < 14:
        return
    st = F[KB]
    p = st["G"] + st["d"] * 0.57                            # 伞尖顶住刀身的地方
    x, y = cam.px(p[0], p[2])
    t = (k - KB) / 14.0
    u = min(1.0, (k - KB) / 9.0)                            # 星先收，金屑多飞一会儿
    r = (0.21 * (1 - u) ** 1.3) * cam.ppm
    q = r * 0.09
    a = int(255 * min(1.0, 1.4 * (1 - t)))
    if u < 1:
        dr.polygon([((x + dx) * ss, (y + dy) * ss) for dx, dy in ((r, 0), (q, q), (0, r), (-q, q), (-r, 0), (-q, -q), (0, -r), (q, -q))], fill=GOLD + (a,))
    g = np.random.default_rng(3)
    for _ in range(12):
        an, v = g.uniform(-2.6, 0.9), g.uniform(1.6, 4.6)
        s0 = (k - KB) / 60.0
        dx, dy = math.cos(an) * v * s0, math.sin(an) * v * s0 + 4.9 * s0 * s0
        e = 0.012 * v * (1 - t)
        a0 = (x + dx * cam.ppm, y + dy * cam.ppm)
        dr.line([(a0[0] * ss, a0[1] * ss), ((a0[0] - math.cos(an) * e * cam.ppm) * ss, (a0[1] - math.sin(an) * e * cam.ppm) * ss)], fill=GOLD + (a,), width=max(1, int(0.010 * cam.ppm * ss)))


# ------------------------------------------------------------------ 一帧
def font(sz):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


FT = font(30), font(20)


def frame(cam, k):
    """只画人和敌人那一块（两倍超采样再缩回来），贴到背景上。"""
    ss = 2
    im = cam.bg.convert("RGBA")
    foe(im, cam, k)
    st = F[k]
    pts = np.concatenate([st["head"][:, [0, 2]], [(st["G"] + st["d"] * rig.blade_tip)[[0, 2]], (st["G"] - st["d"] * 0.25)[[0, 2]]], [core(k)[[0, 2]]]])
    if mv.rope is not None and mv.rope[k] is not None:
        pts = np.concatenate([pts, mv.rope[k][:, [0, 2]]])
    q = np.array([cam.px(a, b) for a, b in pts])
    pad = 0.75 * cam.ppm
    x0, y0 = np.floor(np.maximum(q.min(0) - pad, 0)).astype(int)
    x1, y1 = np.ceil(np.minimum(q.max(0) + pad, [W, H])).astype(int)
    lay = Image.new("RGBA", ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)

    class Off:                                              # 平移到小图里
        ppm, k = cam.ppm, cam.k

        @staticmethod
        def px(x, z=0.0):
            a, b = cam.px(x, z)
            return a - x0, b - y0
    if mv.W[k] > 50:
        thread(dr, Off, k, ss)
    back = mv.rope is not None and mv.rope[k] is not None and mv.rope[k][:, 1].mean() > st["head"][rig.i["chest"]][1]
    if back:                                                # 线在身子后面绕
        rope(dr, Off, k, ss)
    hero(lay, dr, Off, st, ss)
    if not back:
        rope(dr, Off, k, ss)
    spark(lay, dr, Off, k, ss)
    if mv.W[k] <= 50:
        thread(dr, Off, k, ss)
    drops(dr, Off, k, ss)
    lay = lay.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    # 湿石面上淡淡的倒影
    fy = int(round(cam.feet)) - y0
    h = min(int(0.42 * cam.ppm), lay.size[1] - fy, fy)
    if h > 4:
        a = np.asarray(lay.crop((0, fy - h, lay.size[0], fy)))[::-1, :, 3].astype(np.float32)
        a *= np.linspace(0.26, 0.0, h)[:, None]
        rf = np.zeros(a.shape + (4,), np.uint8)
        rf[..., :3] = 12
        rf[..., 3] = a.astype(np.uint8)
        im.alpha_composite(Image.fromarray(rf, "RGBA"), (int(x0), int(y0 + fy)))
    im.alpha_composite(lay, (int(x0), int(y0)))
    return im.convert("RGB")


def label(im, sub):
    im = im.copy()
    d = ImageDraw.Draw(im)
    d.text((40, 32), TITLE, font=FT[0], fill=(236, 232, 222))
    d.text((40, 74), sub, font=FT[1], fill=(206, 203, 196))
    return im


def shake(im, k):
    h = HIT[-1]
    if not 0 <= k - h < 9:
        return im
    a = 4.0 * (1 - (k - h) / 9.0)
    dx, dy = int(round(a * (1 if (k - h) % 2 else -1) * 0.6)), int(round(a * (-1 if (k - h) % 4 < 2 else 1)))
    return Image.fromarray(np.roll(np.asarray(im), (dy, dx), (0, 1)))


if __name__ == "__main__":
    base = scene()
    near = Cam(base, 1.0, GAP, 905)
    game = Cam(base, 1920 / 3094.0, 3094 / 2, 912)
    name = args.name or TITLE
    rep["砍中那一格压在敌人身上_cm"] = contact(near)
    print(rep["砍中那一格压在敌人身上_cm"])
    json.dump(rep, open(os.path.join(args.out, name + "_自检.json"), "w"), ensure_ascii=False, indent=1)
    if args.still:
        for t in args.still.split(","):
            label(frame(near, int(t)), f"tick {t}").save(os.path.join(args.out, f"{name}_{int(t):03d}.png"))
        raise SystemExit
    if args.sheet:
        ks = sorted(set(range(0, N, args.sheet)) | set(HIT))
        cols, cw, ch = 6, 480, 222
        sh = Image.new("RGB", (cols * cw, (len(ks) + cols - 1) // cols * ch))
        for j, k in enumerate(ks):
            c = frame(near, k).crop((200, 260, 1720, 963)).resize((cw, ch), Image.LANCZOS)
            d = ImageDraw.Draw(c)
            d.text((8, 5), f"{k}" + (f"  第 {HIT.index(k) + 1} 下" if k in HIT else ""), font=FT[1], fill=(236, 232, 222))
            if k in HIT:
                d.rectangle([0, 0, cw - 1, ch - 1], outline=(190, 92, 52), width=3)
            sh.paste(c, ((j % cols) * cw, (j // cols) * ch))
        sh.save(os.path.join(args.out, name + "_逐格.png"))
        raise SystemExit
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast", "-movflags", "+faststart",
                           os.path.join(args.out, name + ".mp4")], stdin=subprocess.PIPE)

    def put(im, sub, times=1):
        b = label(im, sub).tobytes()
        for _ in range(times):
            ff.stdin.write(b)

    def twice(fr, sub):                                     # 正常速度连放两遍，前后各停一小会儿
        for _ in range(2):
            put(fr[0], sub, 18)
            for k, im in enumerate(fr):
                put(shake(im, k), sub)
            put(fr[-1], sub, 20)

    fr = [frame(near, k) for k in range(N)]                 # 一次只留一套画面在内存里（1080p 一套约 1 GB）
    twice(fr, "正常速度")
    for im in fr[:max(HIT) + 34]:                           # 慢放只放到收势摆稳，后面起身不用慢看
        put(im, "慢放 1/4", 4)
    del fr
    twice([frame(game, k) for k in range(N)], "游戏镜头里的大小")
    ff.stdin.close()
    ff.wait()
    print(name, "成片", N, "tick，砍中在", HIT)
