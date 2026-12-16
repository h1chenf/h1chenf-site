"""《烛城》开场 · 远景（天、针塔、喀斯特峰林峰丛、梯田坡、云带、谷雾）—— 2D 直接画。

  python paint_far.py <输出目录>          # 出 art/far2_*.png
  python paint_far.py <输出目录> --preview 目录   # 另外合成几张 640×360 预览

12-15 晚用户定：远山、雾、天空可以用 2D 画（比纯 3D 渲染的层次好）。这里的每一层都是一张透明底长图，
Godot 里按各自的视差系数横移（backdrop.gd 的 FAR 表要和这里的 LAYERS 对上）。

明度全部按 docs/08 §2.1 A 表落位（V = HSV 明度 × 10）：
  天 / 雨雾托底 3.5–6.0（S ≤ 15%）· 远山 1.8–3.5（S ≤ 12%）· 白塔 7.0–8.2 · 塔顶火是全图唯一的极亮点。
画法（08 §1.1 古典绘画感）：先定大块 —— 上暗下亮的天、塔后那一片薄云透出来的亮、一层比一层深的山、
谷里坐着的雾；山体内部几乎平涂，只在脊线朝天的一侧和近处两层加一点中形。抖动只用在云和雾的过渡上。
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import px2d as P  # noqa: E402

H = 360
VIEW_W = 640
TRAVEL = 3017.0            # 镜头全程横移（level.gd 的 CAM_MAX - CAM_MIN）
T_REVEAL = 2813.0          # 走到崖边路“见塔”那一屏时镜头已经横移了多少
TOWER_X = 470.0            # 针塔在起点那一屏的横向位置（屏幕像素）；见塔时约在 449

# [名字, 视差系数]（从远到近）。宽度 = 640 + 全程横移 × 系数。
LAYERS = [("tower", 0.0075), ("cloud", 0.010), ("kfar", 0.020), ("kmid", 0.036), ("knear", 0.062),
          ("tfar", 0.100), ("tnear", 0.165)]
FAC = dict(LAYERS)


def width(name):
    return VIEW_W + int(np.ceil(TRAVEL * FAC[name])) + 8


def sx(name, screen_x, travel=T_REVEAL):
    """见塔那一屏（或指定横移量）里的屏幕 x → 该层图里的 x。"""
    return screen_x + travel * FAC[name]


# ------------------------------------------------------------------ 天

def paint_sky():
    W = VIEW_W
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = P.smooth(yy / 235.0)
    v = 4.02 + (5.55 - 4.02) * g ** 1.1
    # 云：横向拉长的大块，越往上越重；每一团的底比顶暗（光从云上面漫下来）
    big = P.noise(H + 16, W, 150, 3, 5, stretch=3.0)
    mid = P.noise(H + 16, W, 46, 9, 4, stretch=2.6)
    d = 0.68 * big + 0.32 * mid
    top = 1.0 - P.smooth((yy - 30) / 190.0)
    v += (d[:H] - 0.5) * 1.9 * (0.30 + 0.70 * top)
    v -= np.clip(d[:H] - d[10:H + 10], -0.2, 0.2) * 3.2 * (0.35 + 0.65 * top)
    # 塔后那一片：云层最薄的地方，一片横向的亮（Bierstadt 式的视线落点），把塔从天里托出来
    bx, by = TOWER_X - 22, 78.0
    brk = np.exp(-(((xx - bx) / 215.0) ** 2 + ((yy - by) / 74.0) ** 2))
    wob = P.noise(H, W, 70, 21, 4, stretch=3.2)
    brk = np.clip(brk * (0.62 + 0.76 * wob), 0, 1)
    v += 1.05 * brk
    # 远处的雨幕：从最重的那几团云底下斜着挂下来的几道淡纹（越往下越散），让天和山之间有东西
    sl = P.noise(H, W + 200, 26, 33, 3, stretch=0.16)
    shift = (yy * 0.22).astype(np.int32)
    cur = np.take_along_axis(sl, (xx.astype(np.int32) + shift) % (W + 200), axis=1)
    reg = P.noise(H, W, 170, 35, 2, stretch=2.0)
    veil = np.clip((cur - 0.5) * 2.0, -1, 1) * P.smooth((reg - 0.45) / 0.25) * P.smooth((yy - 60) / 60.0) * (1 - P.smooth((yy - 190) / 60.0))
    v += 0.20 * veil * (1 - brk)
    # 画面两侧和顶上压一点（暗角围合），最低不低于 3.5
    edge = np.clip(np.abs(xx - 300) / 380.0, 0, 1) ** 2.2
    v -= 0.45 * edge * (1 - g)
    v = np.clip(v, 3.68, 5.95)
    v = P.band(v, 0.21, 0.95)
    v = np.clip(v, 3.5, 6.0)
    t = np.clip((v - 3.5) / 2.5, 0, 1)
    cool = P.hsv_field(v, 226 - 8 * t, 0.145 - 0.06 * t)
    warm = P.hsv_field(v, 40, 0.03)
    k = (np.clip(brk * 0.9, 0, 1) * t)[..., None]
    return np.clip(cool * (1 - k) + warm * k, 0, 1)


# ------------------------------------------------------------------ 山的轮廓

def peak(xs, c, w, h, lean=0.0, p=2.3, q=1.45, seed=0, rough=0.0):
    """一座喀斯特石峰的轮廓：两肩陡，头有圆有尖。lean 让它往一边歪（一侧是陡崖，一侧是缓肩）。"""
    t = (xs - c) / w
    t = t * (1.0 + lean * np.sign(t))
    a = np.clip(1.0 - np.abs(t) ** p, 0, 1)
    prof = h * a ** (1.0 / q)
    if rough:
        prof = prof * (1.0 + rough * P.noise1(len(xs), max(3.0, w * 0.32), seed, 3)) * (a > 0)
    return prof


def ridge(W, seed, base, groups, roll=(160, 9), rough=(0, 0), crag=0.0):
    """groups: [(中心 x, 个数, 散开, 高度范围, 宽度范围)]。返回每一列的山顶 y（越小越高）。
    每组里的峰高矮胖瘦都不一样：有圆头的、有尖的、有一侧削成崖的，还有贴着大峰的小石柱。"""
    rng = np.random.default_rng(seed)
    xs = np.arange(W, dtype=np.float32)
    hgt = np.zeros(W, np.float32)
    k = 0
    for (cx, n, spread, (h0, h1), (w0, w1)) in groups:
        for i in range(n):
            k += 1
            c = cx + rng.normal(0, spread)
            h = rng.uniform(h0, h1) * (1.0 - 0.25 * min(1.0, abs(c - cx) / max(spread * 2, 1)))
            w = rng.uniform(w0, w1)
            kind = rng.random()
            if kind < 0.30:      # 尖一点的锥峰
                pk = peak(xs, c, w * 1.1, h * 1.05, lean=rng.uniform(-0.25, 0.25), p=rng.uniform(1.25, 1.7), q=rng.uniform(0.95, 1.2),
                          seed=seed * 100 + k, rough=crag)
            elif kind < 0.55:    # 一侧陡崖
                pk = peak(xs, c, w, h, lean=rng.choice([-1, 1]) * rng.uniform(0.45, 0.8), p=rng.uniform(2.2, 3.2), q=rng.uniform(1.3, 1.9),
                          seed=seed * 100 + k, rough=crag)
            else:                # 圆头
                pk = peak(xs, c, w, h, lean=rng.uniform(-0.3, 0.3), p=rng.uniform(2.0, 2.9), q=rng.uniform(1.3, 1.7),
                          seed=seed * 100 + k, rough=crag)
            hgt = np.maximum(hgt, pk)
            # 肩上的小头（峰丛：一个座子几个头）和贴身的小石柱
            for _ in range(rng.integers(1, 4)):
                c2 = c + rng.uniform(-0.95, 0.95) * w
                hgt = np.maximum(hgt, peak(xs, c2, w * rng.uniform(0.22, 0.5), h * rng.uniform(0.35, 0.82),
                                           lean=rng.uniform(-0.5, 0.5), p=rng.uniform(1.5, 2.8), q=rng.uniform(1.0, 1.6),
                                           seed=seed * 100 + k + 50, rough=crag))
    hgt += (P.noise1(W, roll[0], seed + 1, 3) * 0.5 + 0.5) * roll[1]
    if rough[1]:
        hgt += P.noise1(W, rough[0], seed + 2, 3) * rough[1]
    return base - hgt


def mountain(W, ytop, body, fog, fog_y, seed, rim=0.0, streak=0.0, wisp=10.0, step=0.2, trees=None, glow_x=None):
    """一层山。body / fog = (V, 色相, 饱和度)；fog_y = (雾开始的 y, 全是雾的 y)。
    山脚泡在雾里（雾的上沿用横向噪声扰成一缕一缕的），山体内部平涂。"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mask = yy >= np.floor(ytop)[None, :]
    wz = P.noise(H, W, 34, seed + 5, 4, stretch=5.0) - 0.5
    f = P.smooth((yy - fog_y[0] + wz * wisp * 2) / (fog_y[1] - fog_y[0]))
    # 峰越高，脚下的雾显得越低：每一列按自己的峰高再让一点
    v = np.full((H, W), body[0], np.float32)
    if streak:
        st = P.noise(H, W, 30, seed + 7, 3, stretch=0.22)
        v += np.where(st > 0.62, streak, np.where(st < 0.3, -streak * 0.6, 0.0))
    if rim:
        dy = yy - ytop[None, :]
        slope = np.gradient(ytop)[None, :]          # >0 = 往右下走（朝右的坡）
        facing = np.clip(0.9 - slope * 0.5, 0, 1)   # 朝左上的坡受天光多
        v += rim * facing * (dy < 2.0)
    if trees is not None:
        v += trees
    # 塔脚下那一片雾最亮（天上那片薄云漏下来的光落在谷雾上），越往两边越暗
    if glow_x is not None:
        fogv = fog[0] + 0.55 * np.exp(-((xx - glow_x) / 170.0) ** 2)
    else:
        fogv = fog[0]
    v = v + (fogv - v) * f
    v = P.band(v, step, 0.9)
    hue = body[1] + (fog[1] - body[1]) * f
    sat = body[2] + (fog[2] - body[2]) * f
    img = P.hsv_field(np.clip(v, 0, 10), hue, sat)
    return np.dstack([img, mask.astype(np.float32)]), f


# ------------------------------------------------------------------ 针塔 + 最远的孤峰 + 缝山的线

def paint_tower():
    """最远一层：针塔、它后面极淡的孤峰、把群山缝在一起的线。同一个视差系数，线才能准准地落在峰顶上。"""
    name = "tower"
    W = width(name)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    out = np.zeros((H, W, 4), np.float32)

    # 极远的孤峰（峰林：一根一根竖着的线），塔左右各一组，塔正后方空出来
    tx = TOWER_X
    groups = [(tx - 330, 3, 60, (38, 70), (15, 24)), (tx - 180, 3, 34, (30, 58), (12, 20)),
              (tx - 84, 2, 20, (22, 34), (10, 15)), (tx + 78, 2, 22, (26, 44), (11, 17)),
              (tx + 170, 3, 30, (40, 72), (14, 22)), (tx - 470, 2, 50, (45, 70), (16, 26)),
              (tx + 250, 2, 30, (30, 52), (13, 20))]
    yt = ridge(W, 41, 182.0, groups, roll=(220, 6), crag=0.05)
    far, _ = mountain(W, yt, (3.5, 226, 0.105), (5.40, 220, 0.075), (150.0, 188.0), 41, wisp=7.0, glow_x=tx - 10)

    # ---- 针塔：一根扎进大地的白蜡石巨针，略往右倾；针眼里一点不晃的火
    tip = np.array([tx + 9.0, 27.0])
    foot = np.array([tx - 9.0, 232.0])
    ax = foot - tip
    L = float(np.hypot(*ax))
    ax /= L
    nx = np.array([ax[1], -ax[0]])                     # 垂直于针身，指向右
    px, py = xx - tip[0], yy - tip[1]
    s = (px * ax[0] + py * ax[1]) / L                  # 0 = 针尖，1 = 针脚
    r = px * nx[0] + py * nx[1]

    def half_w(s):
        # 针尖 → 针眼鼓出来 → 收成细颈 → 往下慢慢变粗
        eye = 4.7 * np.exp(-((s - 0.115) / 0.060) ** 2)
        shaft = 1.55 + 4.6 * np.clip((s - 0.2) / 0.8, 0, 1) ** 0.85
        tipw = np.clip(s / 0.05, 0, 1) ** 0.7
        return np.maximum(eye, shaft * np.clip((s - 0.02) / 0.2, 0.42, 1)) * tipw

    hw = half_w(np.clip(s, 0, 1.2))
    body = (s >= 0) & (s <= 1.2) & (np.abs(r) <= hw)
    hole = (((s - 0.118) / 0.050) ** 2 + (r / 2.35) ** 2) < 1.0
    # 明度：朝天光（左）一侧亮，右侧一级暗；越往下越被雨雾冲淡
    tv = np.where(r < -hw * 0.15, 8.1, np.where(r < hw * 0.5, 7.7, 7.2))
    tv = tv - 0.9 * P.smooth((s - 0.42) / 0.5)
    # 塔腰一列风廊小洞、三段断环（08 §4.1：塔的细节在这个距离只留成组的暗点和细线）
    holes = (np.abs(r - hw * 0.1) < 0.7) & (np.abs(((s - 0.33) * L) % 9.0 - 2.0) < 1.0) & (s > 0.33) & (s < 0.6)
    tv = np.where(holes, tv - 1.7, tv)
    tower = body & ~hole
    fade = P.smooth((s - 0.60) / 0.30)                 # 针脚溶进雾里：抖动着消失，不画硬底
    keep = tower & ((P.bayer(H, W) + 0.5) > fade * 1.02)
    tcol = P.hsv_field(np.clip(tv, 6.4, 8.2), 222, 0.035)

    rings = np.zeros((H, W), bool)
    for (rs, half, cut0, cut1) in ((0.40, 9.0, -0.15, 0.55), (0.53, 13.0, -1.0, 0.2), (0.67, 12.0, 0.1, 1.0)):
        c = tip + ax * L * rs
        ex, ey = (xx - c[0]) * nx[0] + (yy - c[1]) * nx[1], (xx - c[0]) * ax[0] + (yy - c[1]) * ax[1]
        ell = (ex / half) ** 2 + (ey / 2.1) ** 2
        arc = (np.abs(ell - 1.0) < 0.42 / np.sqrt(half / 6.0)) & (ey > -0.2)      # 只画朝我们的下半圈
        rings |= arc & (ex / half > cut0) & (ex / half < cut1)

    # ---- 线：从针眼下面牵出来，绷紧的是亮的。每根线落在一座孤峰的峰顶，再往下一座，像走针
    def top_at(x0, x1):
        seg = yt[int(x0):int(x1)]
        i = int(np.argmin(seg))
        return np.array([int(x0) + i, float(seg[i])])

    knot = tip + ax * L * 0.205
    thread = np.zeros((H, W), np.float32)

    def stitch(a, b, v0, v1, on=5, off=2, beyond=0.0):
        """一根绷紧的线：直的，一针一针（走针的虚线），离塔越远越淡；beyond = 穿过落针点以后再往前走多少。"""
        d = np.array(b, np.float32) - a
        n = int(max(abs(d[0]), abs(d[1])) * (1 + beyond)) + 1
        for i in range(n + 1):
            t = i / max(abs(d[0]), abs(d[1]))
            x, y = int(round(a[0] + d[0] * t)), int(round(a[1] + d[1] * t))
            if 0 <= x < W and 0 <= y < H and (i % (on + off)) < on:
                thread[y, x] = max(thread[y, x], v0 + (v1 - v0) * min(1.0, t / (1 + beyond)))

    land_l1 = top_at(tx - 215, tx - 150)
    land_l2 = top_at(tx - 400, tx - 300)
    land_r = top_at(tx + 140, tx + 205)
    stitch(knot, land_l1, 6.5, 5.6, on=4, off=3, beyond=0.0)
    stitch(knot, land_l2 + np.array([0, 2.0]), 6.2, 5.2, on=3, off=4, beyond=0.0)
    stitch(knot, land_r, 6.4, 5.5, on=4, off=3, beyond=0.0)
    # 合成顺序：线（在孤峰后面）→ 孤峰 → 每个落针点补一小段压在峰顶上的线头 → 塔
    tcol_thr = P.hsv_field(np.clip(thread, 0, 10), 220, 0.04)
    out[..., :3] = np.where((thread > 0)[..., None], tcol_thr, out[..., :3])
    out[..., 3] = np.maximum(out[..., 3], (thread > 0) * 1.0)
    a = far[..., 3:4]
    out[..., :3] = out[..., :3] * (1 - a) + far[..., :3] * a
    out[..., 3] = np.maximum(out[..., 3], far[..., 3])
    for b in (land_l1, land_r):
        x, y = int(b[0]), int(b[1])
        for dx, dy in ((0, 0), (0, 1), (0, 2)):       # 线从峰顶扎进去的那一针
            if 0 <= y + dy < H and 0 <= x + dx < W:
                out[y + dy, x + dx, :3] = P.rgb(5.9, 220, 0.04)
    out[..., :3] = np.where(keep[..., None], tcol, out[..., :3])
    out[..., 3] = np.maximum(out[..., 3], keep * 1.0)
    rk = rings & ((P.bayer(H, W) + 0.5) > fade)
    out[..., :3] = np.where(rk[..., None], P.rgb(7.0, 222, 0.04), out[..., :3])
    out[..., 3] = np.maximum(out[..., 3], rk * 1.0)
    # 火：针眼底那一点（塔顶圆台），一盏灯大小，不晃、没有光晕动画；周围只给一圈极淡的静止暖晕
    fc = tip + ax * L * 0.142
    fx, fy = int(round(fc[0])), int(round(fc[1]))
    for dx, dy, col in ((0, 0, (1.0, 0.96, 0.86)), (0, -1, (1.0, 0.93, 0.74)),
                        (-1, 0, (0.93, 0.82, 0.62)), (1, 0, (0.93, 0.82, 0.62)), (0, -2, (0.90, 0.80, 0.62))):
        out[fy + dy, fx + dx, :3] = col
        out[fy + dy, fx + dx, 3] = 1.0
    meta = dict(flame=(fx, fy), tip=tuple(tip), foot=tuple(foot))
    return out, meta


# ------------------------------------------------------------------ 峰林 / 峰丛

def paint_kfar():
    name = "kfar"
    W = width(name)
    c = sx(name, TOWER_X - 21)
    groups = [(c - 420, 4, 60, (50, 78), (18, 30)), (c - 250, 4, 44, (38, 64), (16, 26)),
              (c - 118, 2, 22, (22, 36), (13, 20)), (c + 96, 3, 30, (28, 48), (14, 22)),
              (c + 215, 4, 40, (46, 76), (17, 28)), (c + 330, 2, 30, (30, 50), (15, 22)),
              (c - 600, 3, 60, (40, 66), (18, 28)), (c + 470, 3, 50, (40, 70), (18, 28))]
    yt = ridge(W, 52, 205.0, groups, roll=(200, 8), rough=(18, 1.2), crag=0.07)
    img, _ = mountain(W, yt, (3.12, 224, 0.11), (5.30, 219, 0.075), (172.0, 212.0), 52, wisp=9.0, glow_x=sx(name, TOWER_X - 30))
    return img


def paint_kmid():
    name = "kmid"
    W = width(name)
    c = sx(name, 320)
    groups = [(c - 360, 4, 46, (46, 80), (24, 38)), (c - 190, 3, 40, (36, 58), (22, 34)),
              (c - 20, 2, 30, (20, 34), (20, 30)), (c + 215, 4, 44, (34, 60), (22, 34)),
              (c + 355, 3, 34, (52, 86), (24, 40)), (c - 560, 3, 50, (40, 70), (24, 38)),
              (c + 520, 3, 50, (40, 70), (24, 38)), (c + 700, 3, 50, (40, 76), (24, 38))]
    yt = ridge(W, 63, 228.0, groups, roll=(180, 10), rough=(14, 1.6), crag=0.09)
    img, _ = mountain(W, yt, (2.62, 221, 0.115), (5.10, 218, 0.08), (196.0, 236.0), 63, rim=0.22, wisp=10.0,
                      glow_x=sx(name, TOWER_X - 30))
    return img


def paint_knear():
    name = "knear"
    W = width(name)
    c = sx(name, 320)
    groups = [(c - 390, 3, 40, (58, 96), (30, 48)), (c - 262, 2, 28, (36, 56), (26, 40)),
              (c + 110, 2, 30, (30, 50), (28, 40)), (c + 300, 3, 36, (56, 92), (30, 46)),
              (c + 420, 2, 30, (40, 60), (28, 40)), (c - 620, 3, 50, (50, 86), (30, 46)),
              (c + 640, 3, 60, (50, 90), (30, 46)), (c + 860, 3, 60, (50, 90), (30, 46)),
              (c - 840, 2, 50, (50, 80), (30, 46))]
    # 近一层：脊线上有林子（成团的小起伏），石壁上有几道竖向的淡纹（中形，只占一小部分）
    yt = ridge(W, 74, 252.0, groups, roll=(160, 12), rough=(9, 2.2), crag=0.11)
    yt = np.round(yt + np.round(P.noise1(W, 5, 75, 2) * 1.4))
    img, _ = mountain(W, yt, (2.08, 214, 0.12), (4.95, 216, 0.085), (222.0, 262.0), 74, rim=0.32, streak=0.2,
                      wisp=12.0)
    return img


# ------------------------------------------------------------------ 梯田坡

def houses(img, rng, cx, cy, n, spread, body_v, hue, lit=0.25, scale=1.0):
    """一簇寨子：小小的青瓦坡顶（横线），偶尔一扇亮着的窗（零星昏黄门灯，08 §4.1 寄居巷）。"""
    Hh, Ww = img.shape[:2]
    for _ in range(n):
        x = int(cx + rng.normal(0, spread))
        y = int(cy + rng.normal(0, spread * 0.22))
        w = int(rng.integers(7, 12) * scale)
        hroof = 2 if scale < 1 else int(rng.integers(2, 4))
        hwall = int(rng.integers(2, 4) * scale) + 1
        if x < 2 or x + w + 2 >= Ww or y - hroof < 0 or y + hwall + 3 >= Hh:
            continue
        roof = P.rgb(body_v - 0.55, hue + 14, 0.12)
        wall = P.rgb(body_v + 0.30, hue + 30, 0.07)
        for i in range(hroof):                       # 坡顶：上窄下宽，檐出挑 1px
            img[y - hroof + i, x + (hroof - 1 - i) - 1:x + w - (hroof - 1 - i) + 1, :3] = roof
            img[y - hroof + i, x + (hroof - 1 - i) - 1:x + w - (hroof - 1 - i) + 1, 3] = 1
        img[y - hroof, x + hroof - 1:x + w - hroof + 1, :3] = P.rgb(body_v + 0.15, hue, 0.08)   # 脊上一线湿光
        img[y:y + hwall, x:x + w, :3] = wall
        img[y:y + hwall, x:x + w, 3] = 1
        img[y + hwall:y + hwall + 2, x + 1:x + w - 1:3, :3] = roof                            # 吊脚
        img[y + hwall:y + hwall + 2, x + 1:x + w - 1:3, 3] = 1
        if rng.random() < lit:
            wx = x + int(rng.integers(1, w - 2))
            img[y + hwall // 2, wx, :3] = (0.93, 0.70, 0.36)


def terrace(name, seed, base, amp, body, water, fog, fog_y, K, hamlets, rim=0.3, lit=0.25, hscale=1.0):
    """梯田坡：等高线一圈一圈，灌了水的田映着天（亮一级的横线成组出现），田埂和林子是暗的。"""
    W = width(name)
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xs = np.arange(W, dtype=np.float32)
    top = base - (P.noise1(W, 420, seed, 2) * 0.5 + 0.5) * amp - (P.noise1(W, 130, seed + 1, 3) * 0.5 + 0.5) * amp * 0.35
    top = np.round(top + P.noise1(W, 7, seed + 2, 2) * 1.2)
    mask = yy >= top[None, :]
    # “高程”：从坡顶往下 0→1，用低频噪声把等高线扰弯（凸出来的田坎、凹进去的冲沟）
    depth = (yy - top[None, :]) / 150.0
    e = depth + 0.12 * (P.noise(H, W, 120, seed + 3, 3, stretch=2.2) - 0.5) + 0.02 * np.sin(xs[None, :] / 37.0)
    kidx = np.floor(e * K)
    edge = kidx != np.roll(kidx, 1, axis=0)                       # 一层田的水面：侧着看只是一条细线
    patch = P.noise(H, W, 90, seed + 4, 3, stretch=2.6)           # 哪一片灌了水、映着天（成片地亮，不是每条都亮）
    lit_line = body[0] + 0.12 + (water - body[0]) * P.smooth((patch - 0.38) / 0.34)
    gn = P.noise(H, W, 13, seed + 5, 3, stretch=1.7)
    crest = np.exp(-((yy - top[None, :]) / 9.0) ** 2)             # 林子多长在坡顶和田坎之间
    grove = gn + 0.22 * crest > 0.74
    v = np.full((H, W), body[0], np.float32)
    v = np.where(edge, lit_line, v)
    v = np.where(grove, body[0] - 0.34, v)
    dy = yy - top[None, :]
    v = np.where(dy < 1.5, body[0] + rim, v)                      # 坡顶一线朝天
    wz = P.noise(H, W, 40, seed + 6, 4, stretch=5.0) - 0.5
    f = P.smooth((yy - fog_y[0] + wz * 22) / (fog_y[1] - fog_y[0]))
    v = v + (fog[0] - v) * f
    v = P.band(v, 0.2, 0.9)
    img = P.hsv_field(np.clip(v, 0, 10), body[1] + (fog[1] - body[1]) * f, body[2] + (fog[2] - body[2]) * f)
    out = np.dstack([img, mask.astype(np.float32)])
    for (hx, n, spread) in hamlets:
        x = int(hx)
        if 0 <= x < W:
            houses(out, rng, x, top[x] + rng.integers(10, 26), n, spread, body[0], body[1], lit=lit, scale=hscale)
    # 寨子画完再罩一次雾，别让远处的屋子比坡还清楚
    fogc = P.hsv_field(fog[0], fog[1], fog[2])
    k = (f * 0.85)[..., None]
    out[..., :3] = np.where(mask[..., None] | (out[..., 3:4] > 0), out[..., :3] * (1 - k) + fogc * k, out[..., :3])
    return out


def paint_tfar():
    name = "tfar"
    c = sx(name, 320)
    return terrace(name, 85, 262.0, 44.0, (2.12, 196, 0.10), 3.35, (4.75, 214, 0.08), (250.0, 300.0), 30,
                   [(c - 250, 6, 16), (c + 40, 4, 12), (c + 260, 7, 18), (c - 520, 5, 15), (c + 560, 6, 16)],
                   rim=0.3, lit=0.3, hscale=0.8)


def paint_tnear():
    name = "tnear"
    c = sx(name, 320)
    return terrace(name, 96, 300.0, 50.0, (1.82, 180, 0.11), 3.0, (4.45, 212, 0.08), (292.0, 350.0), 21,
                   [(c - 330, 5, 20), (c + 180, 6, 22), (c - 700, 5, 20), (c + 640, 5, 20), (c + 980, 5, 20)],
                   rim=0.35, lit=0.35, hscale=1.0)


# ------------------------------------------------------------------ 会飘的云带 / 谷雾（横向可无缝平铺）

def tile_x(a, lap):
    """把一张图做成横向无缝：右边多出来的 lap 列和最左边 lap 列交叉淡化。"""
    w = a.shape[1] - lap
    t = (np.arange(lap, dtype=np.float32) / lap)[None, :]
    if a.ndim == 3:
        t = t[..., None]
    out = a[:, :w].copy()
    out[:, :lap] = a[:, :lap] * t + a[:, w:w + lap] * (1 - t)
    return out


def mist_strip(Wt, Ht, seed, v, hue, sat, y_mid, thick, dens, scale=70, stretch=4.5, floor=0.0):
    """一条横着的雾 / 云带（可平铺）。alpha 用抖动出台阶，边缘是一缕一缕的，不是一条均匀的灰带。"""
    lap = 96
    n = P.noise(Ht, Wt + lap, scale, seed, 5, stretch=stretch)
    n2 = P.noise(Ht, Wt + lap, scale * 0.38, seed + 1, 3, stretch=stretch * 0.8)
    d = tile_x(0.7 * n + 0.3 * n2, lap)
    yy = np.arange(Ht, dtype=np.float32)[:, None]
    prof = np.exp(-((yy - y_mid) / thick) ** 2)
    a = np.clip((d - 0.42) * 3.2, 0, 1) * prof * dens
    if floor:
        a = np.maximum(a, floor * P.smooth((yy - y_mid) / (thick * 1.2)))
    a = np.clip(P.band(a, 1 / 7.0, 0.95), 0, 1)
    img = np.broadcast_to(P.rgb(v, hue, sat), (Ht, Wt, 3))
    return np.dstack([img, a])


def paint_cloud():
    """横穿塔腰的那一层云（04：云从塔腰横穿）。"""
    return mist_strip(512, 120, 5, 5.55, 222, 0.06, 62.0, 17.0, 0.92, scale=64, stretch=5.0)


def paint_mists():
    return {
        "mist_a": mist_strip(512, 120, 31, 5.30, 220, 0.07, 66.0, 26.0, 0.80, scale=70, stretch=4.2),   # 峰丛脚下
        "mist_b": mist_strip(512, 140, 47, 4.95, 216, 0.08, 86.0, 34.0, 0.72, scale=84, stretch=3.8),   # 梯田谷里
        # 活动层身后、贴着地的一层雾（08 §1.2：中景灰雾托底）：上沿一缕一缕，往下越来越实
        "mist_low": mist_strip(512, 120, 59, 4.85, 220, 0.08, 46.0, 20.0, 0.55, scale=60, stretch=4.0, floor=0.80),
    }


# ------------------------------------------------------------------ 输出 / 预览

def build():
    sky = paint_sky()
    tower, meta = paint_tower()
    layers = {"tower": tower, "kfar": paint_kfar(), "kmid": paint_kmid(), "knear": paint_knear(),
              "tfar": paint_tfar(), "tnear": paint_tnear()}
    extra = {"cloud": paint_cloud()}
    extra.update(paint_mists())
    return sky, layers, extra, meta


def preview(sky, layers, extra, travel, t=0.0, cam_top=0.0):
    """按 backdrop.gd 的摆法合成一屏（不含近景），自检用。"""
    img = sky.copy()

    def put(name, fac, yoff=0):
        nonlocal img
        L = layers[name]
        x0 = int(round(travel * fac))
        img = P.over(img, np.roll(L[:, x0:x0 + VIEW_W], yoff, axis=0) if yoff else L[:, x0:x0 + VIEW_W])

    def strip(name, fac, y, speed):
        nonlocal img
        S = extra[name]
        x0 = int(round(travel * fac + t * speed)) % S.shape[1]
        row = np.concatenate([S, S, S], axis=1)[:, x0:x0 + VIEW_W]
        full = np.zeros((H, VIEW_W, 4), np.float32)
        y1 = min(H, y + S.shape[0])
        full[y:y1] = row[:y1 - y]
        img = P.over(img, full)

    put("tower", FAC["tower"])
    strip("cloud", FAC["cloud"], 66, 3.0)
    put("kfar", FAC["kfar"])
    put("kmid", FAC["kmid"])
    strip("mist_a", 0.045, 150, 5.0)
    put("knear", FAC["knear"])
    put("tfar", FAC["tfar"])
    strip("mist_b", 0.13, 196, 8.0)
    put("tnear", FAC["tnear"])
    return img


def main():
    dst = sys.argv[1]
    os.makedirs(dst, exist_ok=True)
    sky, layers, extra, meta = build()
    P.to_png(sky).save(os.path.join(dst, "far2_sky.png"))
    for k, v in layers.items():
        P.to_png(v[..., :3], v[..., 3]).save(os.path.join(dst, f"far2_{k}.png"))
        print(k, v.shape[1], "x", v.shape[0], "视差", FAC[k])
    for k, v in extra.items():
        P.to_png(v[..., :3], v[..., 3]).save(os.path.join(dst, f"far2_{k}.png"))
    print("flame", meta["flame"])
    if "--preview" in sys.argv:
        pd = sys.argv[sys.argv.index("--preview") + 1]
        os.makedirs(pd, exist_ok=True)
        for tr in (0, 1500, int(T_REVEAL), int(TRAVEL)):
            P.to_png(preview(sky, layers, extra, tr)).save(os.path.join(pd, f"far_{tr:04d}.png"))


if __name__ == "__main__":
    main()
