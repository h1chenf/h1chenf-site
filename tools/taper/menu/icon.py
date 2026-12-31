"""游戏的图标：一根扎进地里的石头针，针眼朝上，里头一点火，脚化在雾里。塔的样子还没挑定，挑定了针身跟着塔走。样子是主美定的。
写三个文件：taper/icon.png（256，别的系统的窗口用）；taper/icon.ico（从 16 到 256，打成包以后双击的那个文件用）；taper/window.ico（到 64 为止，Windows 上窗口、任务栏用：引擎只挑 16 的和最大的那张，给它 256 的，缩下来就糊了）。
小的那几张不是缩出来的：越小针越粗、眼越开、火越大，边正好落在格子上，不然任务栏上糊成一团。跑法见 menu.sh。"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

OUT = Path(__file__).resolve().parents[3] / "taper"
SIZES = (256, 128, 64, 48, 40, 32, 24, 20, 16)
SMALL = {48: (11, 3), 40: (10, 3), 32: (8, 2), 24: (7, 2), 20: (7, 2), 16: (5, 1)}          # 多大的图：针占几个点、针眼两边的石头各几个点
THREAD = True                                                              # 塔上那根缝山的线，从针眼里穿过去；只有 128 以上才画
ROUND = .16                                                                # 四个角多圆
FIRE, HOT = np.array([1., .60, .23]), np.array([1., .95, .80])


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def grain(n, across, down, seed, layers=4):
    """一团一团的深浅：横着、竖着几团，一层比一层细。"""
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1.0
    for i in range(layers):
        h, w = max(4, int(down * 2 ** i) + 3), max(4, int(across * 2 ** i) + 3)
        g = zoom(r.random((h, w)), (n / (h - 2.0) * 1.02, n / (w - 2.0) * 1.02), order=3)[:n, :n]
        out += amp * (g - .5); amp *= .5
    return out


def draw(n):
    """画一张 n 见方的，单位是图标的边长，左上角是 (0, 0)。"""
    fine = n > 48
    k = max(4, -(-1024 // n)) if fine else 24                                # 画大几倍再缩
    m = n * k
    y, x = (np.mgrid[0:m, 0:m] + .5) / m
    if fine:
        half, eye, lean, top = (.078, .030, 3.0, .085) if n >= 128 else (.105, .046, 3.0, .075)
        mid, tall = .5, .152 if n >= 128 else .172
    else:
        wide, wall = SMALL[n]
        half, eye, lean, top = wide / n / 2, (wide - wall * 2) / n / 2, 0.0, round(.055 * n) / n
        mid, tall = (n // 2 - (wide % 2) * .5) / n, round(.21 * n) / n
    a = np.deg2rad(lean)
    u = (x - mid) * np.cos(a) + (y - .55) * np.sin(a)                          # 离针心横着多远
    v = (y - .55) * np.cos(a) - (x - mid) * np.sin(a) + .55                    # 沿着针从上往下
    hole = top + (half - eye) * (1.15 if fine else 1.0) + tall                                   # 针眼当中在哪儿

    sky = .045 + .32 * ease(.36, 1.06, y) ** 1.5 + .05 * np.exp(-((x - .5) / .42) ** 2) * ease(.2, .9, y)
    if fine: sky += grain(m, 2, 6, 3) * .10 * ease(.28, .9, y)                # 雾一层一层的

    cap = half * 1.9 if fine else half * 1.25                                 # 头上是圆的
    w = half * (1 - (.34 if fine else .12) * ease(hole, 1.15, v))
    w = w * np.where(v < top + cap, np.sqrt(np.clip(1 - ((top + cap - v) / cap) ** 2, 0, 1)), 1)
    edge = 1.0 / m
    stone = ease(-edge, edge, w - np.abs(u)) * (v > top)
    q = np.clip(u / np.maximum(w, 1e-5), -1, 1)
    lit = np.clip(.52 + .60 * q - .25 * q * q, .16, 1) * .72 if n >= 128 else np.clip(.62 + .46 * q - .14 * q * q, .24, 1) * .78 if fine else np.clip(.82 + .22 * q, .40, 1) * .80      # 右边亮左边暗，像一根石头柱子
    if fine: lit = lit * (1 + grain(m, 18, 18, 5) * .14 + grain(m, 80, 5, 6) * .30)                                  # 竖着的石纹
    foot = ease(.70, 1.05, y) * .66                                            # 脚化在雾里
    see = sky * (1 - stone) + (lit * (1 - foot) + sky * foot) * stone

    d = np.hypot(u, np.maximum(np.abs(v - hole) - (tall - eye), 0)) - eye       # 离针眼的边多远，里头是负的
    open_ = ease(edge, -edge, d)
    if fine: see = see * (1 - .45 * np.exp(-np.maximum(d, 0) / .006) * (d > 0) * stone * (u < 0))                    # 针眼左边那条棱背着光
    see = see * (1 - open_) + .028 * open_
    c = np.repeat(see[..., None], 3, 2)

    if n >= 128 and THREAD:
        t = x - mid; on = hole + tall * .50 + .50 * t + .75 * t * t             # 绷过去，自己往下坠一点
        off = np.abs(y - on) / np.sqrt(1 + (.50 + 1.5 * t) ** 2)
        ln = ease(.0030 + .10 / n, .0010, off) * ease(eye * .95, eye * 1.25, t) * (1 - .80 * ease(.22, .50, t)) * .62
        c = c * (1 - ln[..., None]) + ln[..., None] * np.array([.62, .615, .60])

    fh, fw = tall * 2 * (.66 if fine else .58), eye * (.70 if fine else .84)      # 火占针眼底下三分之二，不晃
    base = hole + tall * (.88 if fine else .74)
    s = (base - v) / fh
    prof = np.where(s < .26, np.sqrt(np.clip(1 - ((.26 - s) / .30) ** 2, 0, 1)), np.cos(np.clip((s - .26) / .74, 0, 1) * np.pi / 2) ** .85)
    r = np.abs(u) / np.maximum(fw * prof, 1e-5)
    body = gaussian_filter(np.clip(1.35 - r ** 2, 0, 1) * ((s > -.04) & (s < 1)), m * (.0022 if fine else .006))
    core = gaussian_filter(np.clip(1.35 - (r * 1.75) ** 2 - np.abs(s - .30) * 1.5, 0, 1), m * (.0035 if fine else .008))
    far = np.hypot(u, (v - base + fh * .36) * .85)
    glow = .50 * np.exp(-(far / (.040 if fine else .055)) ** 1.15) + .15 * np.exp(-(far / .15) ** 1.2)
    c += (glow * (1 - (.60 if fine else .80) * stone * (1 - open_)))[..., None] * FIRE      # 火把周围的雾照出来一点
    if fine: c += (np.exp(-np.maximum(d, 0) / .011) * (d > 0) * stone * .46 * np.exp(-(far / .11) ** 2))[..., None] * FIRE         # 针眼里头那一圈给火照着
    for on, tint in ((np.clip(body * 1.25, 0, 1), FIRE * [1, 1.08, 1.12]), (core, HOT)): c = c * (1 - on[..., None]) + on[..., None] * tint
    if fine: c += np.random.default_rng(9).normal(0, .008, (m, m, 1))

    ax, ay = np.maximum(np.abs(x - .5) - (.5 - ROUND), 0), np.maximum(np.abs(y - .5) - (.5 - ROUND), 0)
    al = ease(edge, -edge, np.hypot(ax, ay) - ROUND)
    small = lambda z: z.reshape(n, k, n, k, -1).mean((1, 3))
    alpha = small(al[..., None])
    rgb = small(np.clip(c, 0, 1) * al[..., None]) / np.maximum(alpha, 1e-3)
    return Image.fromarray((np.concatenate([rgb, alpha], 2) * 255 + .5).clip(0, 255).astype(np.uint8), "RGBA")


def pack(name, sizes):
    all_ = [draw(n) for n in sizes]
    all_[0].save(OUT / name, sizes=[(n, n) for n in sizes], append_images=all_[1:], bitmap_format="bmp")
    print(name, "、".join(str(n) for n in sizes), (OUT / name).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    draw(256).save(OUT / "icon.png", optimize=True)
    pack("icon.ico", SIZES)
    pack("window.ico", [n for n in SIZES if n <= 64])
