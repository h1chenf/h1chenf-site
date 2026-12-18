"""《烛城》濡墨鹤 · 招式关键姿势图：把 poses.py 出的侧视图拼成一张，带主角比例、地面、檐口线和读招示意

用法：python3 pose_sheet.py 姿势目录/ 输出.png 主角精灵目录/
      python3 pose_sheet.py 姿势目录/ 输出目录/ 主角精灵目录/ --table poses2 [--sheet 名字]
        鹤舞版：行、标题、分几张都在 poses2.py 的 SHEETS 里，一张一个 png
  姿势目录 = poses.py 的输出（每个姿势一张透明 png + poses.json）
  主角精灵目录 = 油画屏用的 360px 主角帧（hero.json + 各动作 png，只取 alpha 当剪影）
示意只是读招用的记号（预警金芒、墨点、拖痕、刀光……），不是游戏里的特效。
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

FONT = "/usr/share/fonts/opentype/unifont/unifont.otf"
BG, FLOOR, GROUND = (196, 200, 204), (176, 180, 185), (126, 131, 138)
INK, HERO, TEXT, NOTE = (24, 26, 30), (100, 108, 122), (26, 28, 32), (66, 70, 78)
GOLD = (255, 219, 112)              # docs/08 vfx_parry_gold：攻击预警 / 招架金芒
CRIMSON = (224, 87, 77)            # docs/08 vfx_crimson：重击预警（红光，架不住）
COLD = (236, 240, 246)              # 喙拨开刀的那一下：冷白火星，不是金
EAVE, GHOST, BEAM = (60, 64, 74), (112, 119, 134), (84, 88, 99)
SS = 2                               # 示意层超采样

ROWS = [
    ("点墨", ["喙尖金芒＝能架", "架住：喙插地卡 1 秒"], ["dianmo_1", "dianmo_2", "dianmo_3"]),
    ("拖笔", ["贴地扫，不能架", "跳过去或跳劈"], ["tuobi_1", "tuobi_2", "tuobi_3"]),
    ("鹤步折返", ["腿上连挨两刀", "以上才出"], ["hebu_1", "hebu_2", "hebu_3"]),
    ("悬针·上檐", ["半血二阶段开场", "起跳拆成四拍：", "先沉后起、头领身随，", "空中翻身走弧线，", "勾住荡一下再收", "节奏：慢蓄、快蹬、", "顶上一顿、勾住回荡", "", "淡影＝上一拍"],
     ["xuanzhen_1a", "xuanzhen_1b", "xuanzhen_1c", "xuanzhen_1d"]),
    ("悬针·啄", ["只能闪", "滴墨→0.4 秒→啄", "连三下，第三下卡住"], ["xuanzhen_2", "xuanzhen_3", "xuanzhen_4"]),
    ("修脚失衡", ["砍腿攒暗的失衡", "攒满跪折＝重击", "血到红线＝斩颈处决"], ["shiheng_0", "shiheng_1", "shiheng_2"]),
]
LOW_TOP = 3.55                        # 不带檐的行只画到这个高度


def font(px):
    return ImageFont.truetype(FONT, px)


class Panel:
    def __init__(self, meta, name, top):
        self.m = meta
        self.p = meta["poses"][name]
        self.ppm = meta["px_per_m"]
        self.x0, self.x1, self.z0, _ = meta["view"]
        self.pan = self.p.get("pan", 0.0)                 # 这一格的取景往右挪多少米（鹤绕到主角另一边时用）
        self.x0, self.x1 = self.x0 + self.pan, self.x1 + self.pan
        self.z1 = top
        self.w = round((self.x1 - self.x0) * self.ppm)
        self.h = round((self.z1 - self.z0) * self.ppm)
        self.kp = self.p["keypoints"]
        self.mirror = self.p.get("mirror")
        self.face = -1.0                                  # 鹤面朝哪边：-1 = 朝左
        if self.mirror is not None:                       # 鹤左右翻过来：关键点跟着翻
            kind, v = self.mirror
            self.mirror = v if kind == "x" else (v + self.kp["tip"][0]) / 2
            self.kp = {k: [round(2 * self.mirror - v[0], 3), v[1]] for k, v in self.kp.items()}
            self.face = 1.0

    def X(self, x):
        return (x - self.x0) * self.ppm

    def Y(self, z):
        return (self.z1 - z) * self.ppm

    def P(self, x, z):
        return (self.X(x), self.Y(z))


# ---------------------------------------------------------------- 示意（都画在 SS 倍的透明层上）

def star(d, c, r, col, thin=1.2):
    x, y = c
    for ang, L in ((0, r), (90, r), (180, r), (270, r), (45, r * 0.42), (135, r * 0.42), (225, r * 0.42), (315, r * 0.42)):
        a = math.radians(ang)
        w = thin * (2.2 if L == r else 1.4)
        tip = (x + math.cos(a) * L, y - math.sin(a) * L)
        side = (math.cos(a + math.pi / 2) * w, -math.sin(a + math.pi / 2) * w)
        d.polygon([(x + side[0], y + side[1]), tip, (x - side[0], y - side[1])], fill=col)
    d.ellipse([x - thin * 3, y - thin * 3, x + thin * 3, y + thin * 3], fill=col)


def drop(d, c, r, ang, col):
    """一滴墨：圆头 + 尖尾，尾巴朝 ang 的反方向（ang = 飞行方向，画面角度）。"""
    x, y = c
    a = math.radians(ang)
    ux, uy = math.cos(a), -math.sin(a)
    tail = (x - ux * r * 2.6, y - uy * r * 2.6)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    d.polygon([(x + uy * r * 0.9, y - ux * r * 0.9), tail, (x - uy * r * 0.9, y + ux * r * 0.9)], fill=col)


def dashed(d, a, b, col, w, on=10, off=8):
    L = math.dist(a, b)
    n = int(L // (on + off)) + 1
    for i in range(n):
        t0, t1 = i * (on + off) / L, min((i * (on + off) + on) / L, 1)
        if t0 >= 1:
            break
        d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=w)


def arrow(d, a, b, col, w):
    d.line([a, b], fill=col, width=w)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    L = w * 5
    for s in (0.45, -0.45):
        d.line([b, (b[0] - L * math.cos(ang + s), b[1] - L * math.sin(ang + s))], fill=col, width=w)


def tremble(d, c, h, col, w):
    """发抖的记号：两道竖的小折线。"""
    x, y = c
    for dx in (-1, 1):
        pts = [(x + dx * 10 * SS + (4 * SS if i % 2 else -4 * SS) * 0.6, y - h / 2 + h * i / 5) for i in range(6)]
        d.line(pts, fill=col, width=w)


def fx_layer(pn, rng):
    """返回 (底层: 地上的东西, 顶层: 盖在鹤上的东西)，都是 SS 倍 RGBA。"""
    W, H = pn.w * SS, pn.h * SS
    under = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    du, do = ImageDraw.Draw(under), ImageDraw.Draw(over)
    S = lambda x, z: (pn.X(x) * SS, pn.Y(z) * SS)          # noqa: E731
    kp = pn.kp
    tip, head, sh, hips = kp["tip"], kp["head"], kp["shoulder"], kp["hips"]
    ink = INK + (255,)
    soft = (70, 76, 88, 150)
    cx_ = Ctx(pn, under, over, du, do, S, rng)
    for f in pn.p.get("fx", []):
        name, args = (f, ()) if isinstance(f, str) else (f[0], tuple(f[1:]))
        if name in MORE:
            MORE[name](cx_, *args)
            continue
        if f == "glint":
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(g)
            cx, cy = S(*tip)
            gd.ellipse([cx - 30 * SS, cy - 30 * SS, cx + 30 * SS, cy + 30 * SS], fill=GOLD + (120,))
            g = g.filter(ImageFilter.GaussianBlur(14 * SS))
            over.alpha_composite(g)
            star(do, (cx, cy), 30 * SS, GOLD + (255,), thin=1.3 * SS)
        elif f == "parry":
            cx, cy = S(tip[0] - 0.02, tip[1])
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(g).ellipse([cx - 26 * SS, cy - 26 * SS, cx + 26 * SS, cy + 26 * SS], fill=GOLD + (150,))
            over.alpha_composite(g.filter(ImageFilter.GaussianBlur(12 * SS)))
            star(do, (cx, cy), 22 * SS, GOLD + (255,), thin=1.1 * SS)
            for k in range(7):
                a = math.radians(rng.uniform(60, 300))
                r = rng.uniform(26, 44) * SS
                do.ellipse([cx + math.cos(a) * r - 2 * SS, cy - math.sin(a) * r - 2 * SS, cx + math.cos(a) * r + 2 * SS,
                            cy - math.sin(a) * r + 2 * SS], fill=GOLD + (230,))
        elif f == "thrust":
            for dz, x0, x1 in ((0.10, 0.25, 1.45), (-0.06, 0.45, 1.75), (0.20, 0.9, 1.6), (-0.16, 1.1, 1.9)):
                a, b = S(head[0] + x0, head[1] + dz), S(head[0] + x1, head[1] + dz)
                do.line([a, b], fill=soft, width=2 * SS)
        elif f == "stuck":
            gx, gy = S(tip[0] + 0.07, 0.0)
            for ang, L in ((160, 0.30), (195, 0.22), (20, 0.26), (-10, 0.18)):
                a = math.radians(ang)
                pts = [(gx, gy)]
                for i in range(1, 4):
                    pts.append((gx + math.cos(a) * L * ppm_ss(pn) * i / 3 + rng.uniform(-3, 3) * SS,
                                gy - math.sin(a) * L * 0.25 * ppm_ss(pn) * i / 3))
                du.line(pts, fill=(60, 64, 72, 255), width=2 * SS)
            for k in range(5):
                a = math.radians(rng.uniform(100, 170))
                r = rng.uniform(0.12, 0.35) * ppm_ss(pn)
                c = (gx + math.cos(a) * r, gy - math.sin(a) * r)
                do.polygon([(c[0] - 4 * SS, c[1]), (c[0], c[1] - 5 * SS), (c[0] + 4 * SS, c[1] + 2 * SS)], fill=(90, 94, 102, 255))
        elif f == "puddle":
            cx, cy = S(tip[0], 0.0)
            rx, ry = 0.55 * ppm_ss(pn), 0.05 * ppm_ss(pn)
            du.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(118, 124, 136, 255))
            du.arc([cx - rx * 0.8, cy - ry * 0.7, cx + rx * 0.8, cy + ry * 0.7], 200, 340, fill=(214, 218, 224, 255), width=2 * SS)
            for k in (1, 2):
                r = 0.12 * k * ppm_ss(pn)
                do.ellipse([cx - r, cy - r * 0.18, cx + r, cy + r * 0.18], outline=(220, 224, 230, 200), width=SS)
        elif f == "trail":
            x_start, x_end = -1.42, tip[0] + 0.05
            pts_top, pts_bot = [], []
            n = 40
            for i in range(n + 1):
                t = i / n
                x = x_end + (x_start - x_end) * t
                th = (0.035 + 0.02 * math.sin(t * 9)) * (1 - 0.6 * t)
                px_, py_ = S(x, 0.0)
                pts_top.append((px_, py_ - th * ppm_ss(pn) * 0.5))
                pts_bot.append((px_, py_ + th * ppm_ss(pn) * 0.9))
            du.polygon(pts_top + pts_bot[::-1], fill=(28, 31, 36, 255))
            for k in range(26):                      # 水光
                t = rng.uniform(0.05, 0.95)
                x = x_end + (x_start - x_end) * t
                px_, py_ = S(x, 0.0)
                du.line([(px_, py_), (px_ + rng.uniform(4, 12) * SS, py_)], fill=(150, 158, 170, 255), width=SS)
            cx, cy = S(x_start, 0.0)
            du.ellipse([cx - 0.4 * ppm_ss(pn), cy - 0.035 * ppm_ss(pn), cx + 0.4 * ppm_ss(pn), cy + 0.035 * ppm_ss(pn)],
                       fill=(118, 124, 136, 255))
            for dz, x0, x1 in ((0.75, 0.6, 1.7), (0.95, 0.9, 1.9), (0.55, 1.1, 2.0)):
                do.line([S(hips[0] + x0, dz), S(hips[0] + x1, dz)], fill=soft, width=2 * SS)
            for k in range(9):                       # 喙尖翻起来的水点
                a = rng.uniform(100, 160)
                r = rng.uniform(0.15, 0.45)
                c = S(tip[0] + math.cos(math.radians(a)) * r * 0.6 + 0.15, 0.05 + math.sin(math.radians(a)) * r * 0.5)
                drop(do, c, rng.uniform(2.0, 3.4) * SS, a, ink)
        elif f == "flick":
            a0 = math.radians(150)
            for k in range(8):
                t = (k + 1) / 8
                c = S(tip[0] - 0.15 - 0.9 * t, tip[1] + 0.35 * math.sin(t * 2.6) - 0.15 * t)
                drop(do, c, (3.6 - 2.4 * t) * SS, 170 - 60 * t, ink)
            cx, cy = S(head[0], head[1])
            R = 1.25 * ppm_ss(pn)
            do.arc([cx - R, cy - R, cx + R, cy + R], 160, 205, fill=soft, width=2 * SS)
        elif f == "kick":
            a, b = S(-0.22, 0.12), S(kp["ankF"][0], kp["ankF"][1])
            ctrl = S(-0.62, 1.55)
            pts = []
            for i in range(21):
                t = i / 20
                pts.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * ctrl[0] + t * t * b[0],
                            (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * ctrl[1] + t * t * b[1]))
            for i in range(0, 20, 2):
                do.line([pts[i], pts[i + 1]], fill=soft, width=2 * SS)
            arrow(do, pts[17], pts[20], soft, 2 * SS)
            fnt = font(32 * SS)
            do.text(S(kp["ankF"][0] + 0.40, kp["ankF"][1] + 0.80), "×2", font=fnt, fill=TEXT + (255,))
        elif f == "slide_back":
            for (ax, _) in (kp["ankF"], kp["ankB"]):
                gx, gy = S(ax, 0.0)
                for k in range(3):
                    L = rng.uniform(0.35, 0.6) * ppm_ss(pn)
                    du.line([(gx - L, gy + (k - 1) * 2 * SS), (gx - 6 * SS, gy + (k - 1) * 2 * SS)], fill=(110, 116, 126, 255), width=SS)
                for k in range(5):
                    c = S(ax + rng.uniform(0.05, 0.3), rng.uniform(0.05, 0.25))
                    drop(do, c, rng.uniform(1.8, 3.0) * SS, rng.uniform(20, 70), ink)
            arrow(do, S(hips[0] - 0.4, 2.75), S(hips[0] + 0.7, 2.75), soft, 3 * SS)
        elif f == "burst":
            gx, gy = S(tip[0], 0.03)
            du.ellipse([gx - 0.32 * ppm_ss(pn), gy - 0.03 * ppm_ss(pn), gx + 0.32 * ppm_ss(pn), gy + 0.03 * ppm_ss(pn)], fill=ink)
            for k in range(14):
                a = rng.uniform(8, 172)
                r = rng.uniform(0.25, 0.62)
                c = S(tip[0] + math.cos(math.radians(a)) * r, 0.03 + math.sin(math.radians(a)) * r * 0.85)
                drop(do, c, rng.uniform(2.4, 4.6) * SS, a, ink)
        elif f == "coil":                     # 往下沉
            ax = hips[0] + 0.62
            arrow(do, S(ax, hips[1] + 0.55), S(ax, hips[1] - 0.05), soft, 3 * SS)
        elif f == "launch":                   # 蹬地：脚尖蹬出一圈墨点，身子顺着一条线往上冲
            gx = (kp["toeF"][0] + kp["toeB"][0]) / 2
            cx, cy = S(gx, 0.0)
            for k in (1, 2):
                r = 0.16 * k * ppm_ss(pn)
                du.ellipse([cx - r, cy - r * 0.16, cx + r, cy + r * 0.16], outline=(60, 66, 76, 255), width=SS + (k == 1) * SS)
            for k in range(11):
                a = rng.uniform(15, 165)
                r = rng.uniform(0.12, 0.45)
                c = S(gx + math.cos(math.radians(a)) * r, 0.02 + math.sin(math.radians(a)) * r * 0.55)
                drop(do, c, rng.uniform(1.8, 3.2) * SS, a, ink)
            u = (math.cos(math.radians(104)), math.sin(math.radians(104)))
            b0 = (hips[0] - 0.62, hips[1] + 0.1)
            arrow(do, S(*b0), S(b0[0] + u[0] * 1.35, b0[1] + u[1] * 1.35), soft, 3 * SS)
        elif f == "flip":                     # 空中翻身：头往前下栽、脚往后上甩（逆时针）
            cx, cy = S(*hips)
            R = 1.15 * ppm_ss(pn)
            for a0, a1 in ((150, 228), (-35, 22)):
                pts = [(cx + R * math.cos(math.radians(a)), cy - R * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 3)]
                do.line(pts, fill=soft, width=2 * SS)
                arrow(do, pts[-3], pts[-1], soft, 2 * SS)
        elif f == "hook":                     # 勾住：身子往回摆、收进檐影；颈喙像鞭梢还在晃
            cx, cy = S(*kp["shoulder"])
            R = math.dist(kp["shoulder"], tip) * ppm_ss(pn)
            a_tip = math.degrees(math.atan2(tip[1] - kp["shoulder"][1], tip[0] - kp["shoulder"][0]))
            for k, dr_ in enumerate((0.0, 0.18)):
                rr = R * (1 - dr_)
                pts = [(cx + rr * math.cos(math.radians(a)), cy - rr * math.sin(math.radians(a)))
                       for a in range(int(a_tip) - 34, int(a_tip) - 8, 2)]
                do.line(pts, fill=soft, width=2 * SS)
            hx, hy = hips
            pts = [S(hx + 0.55 * math.cos(math.radians(a)), hy + 0.55 * math.sin(math.radians(a))) for a in range(228, 291, 3)]
            do.line(pts, fill=soft, width=2 * SS)
            arrow(do, pts[-3], pts[-1], soft, 2 * SS)
        elif f == "drop":
            x = tip[0]
            dashed(do, S(x, tip[1] - 0.12), S(x, 0.06), soft, 2 * SS)
            drop(do, S(x, 1.25), 5 * SS, 270, ink)
            cx, cy = S(x, 0.0)
            for k in (1, 2, 3):
                r = 0.13 * k * ppm_ss(pn)
                du.ellipse([cx - r, cy - r * 0.16, cx + r, cy + r * 0.16], outline=(60, 66, 76, 255), width=SS + (k == 1) * SS)
            do.text((cx + 0.4 * ppm_ss(pn), cy - 44 * SS), "落点", font=font(24 * SS), fill=NOTE + (255,))
        elif f == "strike":
            for dx in (-0.16, 0.16, -0.28):
                do.line([S(tip[0] + dx, 3.2), S(tip[0] + dx, 1.6 + abs(dx))], fill=soft, width=2 * SS)
            for k in range(9):
                a = rng.uniform(15, 165)
                r = rng.uniform(0.15, 0.38)
                c = S(tip[0] + math.cos(math.radians(a)) * r, 0.03 + math.sin(math.radians(a)) * r * 0.7)
                drop(do, c, rng.uniform(2.0, 3.6) * SS, a, ink)
        elif f == "struggle":
            tremble(do, S(hips[0] + 0.05, hips[1] - 0.05), 0.5 * ppm_ss(pn), soft, 2 * SS)
            tremble(do, S(kp["kneeB"][0] + 0.25, kp["kneeB"][1] - 0.2), 0.4 * ppm_ss(pn), soft, 2 * SS)
            gx, gy = S(tip[0], 0.0)
            for ang in (160, 200, 15, -15):
                a = math.radians(ang)
                du.line([(gx, gy), (gx + math.cos(a) * 0.25 * ppm_ss(pn), gy - math.sin(a) * 0.05 * ppm_ss(pn))],
                        fill=(60, 64, 72, 255), width=2 * SS)
        elif f == "tremble":
            for key in ("kneeF", "kneeB"):
                k_ = kp[key]
                tremble(do, S(k_[0] + (0.22 if key == "kneeB" else -0.22), k_[1] - 0.15), 0.55 * ppm_ss(pn), soft, 2 * SS)
        elif f == "execute":
            # 一刀泼墨：月牙形的墨痕斜过颈，沿刀路甩出墨点；不发光、没颜色
            nb = kp["neck_base"]
            cx, cy = S(nb[0] - 0.15, nb[1] + 0.05)
            R = 0.85 * ppm_ss(pn)
            outer, inner = [], []
            for i in range(41):
                t = i / 40
                a = math.radians(120 - 115 * t)
                th = math.sin(t * math.pi) ** 0.8 * 0.14 * ppm_ss(pn)
                ox, oy = cx - 0.45 * ppm_ss(pn) + math.cos(a) * R, cy + 0.55 * ppm_ss(pn) - math.sin(a) * R
                outer.append((ox, oy))
                inner.append((ox - math.cos(a) * th, oy + math.sin(a) * th))
            do.polygon(outer + inner[::-1], fill=(14, 15, 18, 235))
            for k in range(16):
                t = rng.uniform(0.15, 1.0)
                a = math.radians(120 - 115 * t)
                ox, oy = cx - 0.45 * ppm_ss(pn) + math.cos(a) * R, cy + 0.55 * ppm_ss(pn) - math.sin(a) * R
                rr = rng.uniform(0.04, 0.3) * ppm_ss(pn)
                drop(do, (ox + math.cos(a) * rr, oy - math.sin(a) * rr), rng.uniform(1.6, 3.8) * SS,
                     math.degrees(a) - 90 + rng.uniform(-25, 25), (14, 15, 18, 255))
    return under, over


def ppm_ss(pn):
    return pn.ppm * SS


# ---------------------------------------------------------------- 鹤舞版多出来的记号

class Ctx:
    def __init__(self, pn, under, over, du, do, S, rng):
        self.pn, self.under, self.over, self.du, self.do, self.S, self.rng = pn, under, over, du, do, S, rng
        self.kp, self.m, self.f = pn.kp, pn.ppm * SS, pn.face          # m = 一米多少像素；f = 鹤面朝的方向（-1 左）
        self.ink, self.soft, self.wet = INK + (255,), (70, 76, 88, 150), (60, 66, 76, 255)


def glow(c, pos, col, r=30, a=120):
    g = Image.new("RGBA", c.over.size, (0, 0, 0, 0))
    x, y = pos
    ImageDraw.Draw(g).ellipse([x - r * SS, y - r * SS, x + r * SS, y + r * SS], fill=col + (a,))
    c.over.alpha_composite(g.filter(ImageFilter.GaussianBlur(r * SS * 0.47)))


def rings(c, x, n=3, r0=0.12, col=None, width=None, layer=None, z=0.0):
    d = layer or c.du
    cx, cy = c.S(x, z)
    for k in range(1, n + 1):
        r = r0 * k * c.m
        d.ellipse([cx - r, cy - r * 0.16, cx + r, cy + r * 0.16], outline=col or c.wet, width=width or (SS + (k == 1) * SS))


def spray(c, x, z, n, a0, a1, r0, r1, size=(1.8, 3.4), sq=0.7):
    for _ in range(n):
        a = c.rng.uniform(a0, a1)
        r = c.rng.uniform(r0, r1)
        drop(c.do, c.S(x + math.cos(math.radians(a)) * r, z + math.sin(math.radians(a)) * r * sq), c.rng.uniform(*size) * SS, a, c.ink)


def speed(c, x, z, L, n=4, dz=0.11, back=None):
    """速度线：从 (x, z) 往鹤背后拉 n 道。"""
    b = -c.f if back is None else back
    for i in range(n):
        o = c.rng.uniform(0, 0.5)
        zz = z + (i - (n - 1) / 2) * dz
        c.do.line([c.S(x + b * o, zz), c.S(x + b * (o + L * c.rng.uniform(0.6, 1.0)), zz)], fill=c.soft, width=2 * SS)


def streak(c, xa, xb, z=0.0, thick=0.035, col=(28, 31, 36, 255), layer=None):
    """地上一道墨痕：xa 是笔尾（细），xb 是笔头（粗）。"""
    d = layer or c.du
    top, bot = [], []
    n = 40
    for i in range(n + 1):
        t = i / n
        x = xb + (xa - xb) * t
        th = (thick + thick * 0.6 * math.sin(t * 9 + xa)) * (1 - 0.65 * t)
        px_, py_ = c.S(x, z)
        top.append((px_, py_ - th * c.m * 0.5))
        bot.append((px_, py_ + th * c.m * 0.9))
    d.polygon(top + bot[::-1], fill=col)
    for _ in range(int(abs(xb - xa) * 9)):               # 水光
        x = xb + (xa - xb) * c.rng.uniform(0.05, 0.95)
        px_, py_ = c.S(x, z)
        d.line([(px_, py_), (px_ + c.rng.uniform(4, 12) * SS, py_)], fill=(150, 158, 170, 255), width=SS)


def runs(c, x0, half, n, zlo, zhi, up):
    """一道道墨：up=False 从身上往下淌（上粗下尖，尖上挂一滴），up=True 从水洼往上拔（下粗上尖）。长短粗细都不齐。"""
    lay = Image.new("RGBA", c.over.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        u = c.rng.uniform(-1, 1)
        x = x0 + u * half
        L = (zhi - zlo) * c.rng.choice((0.15, 0.2, 0.3, 0.45, 0.7, 1.0)) * c.rng.uniform(0.7, 1.0) * (1 - 0.5 * abs(u))
        za = zlo if up else c.rng.uniform(zlo + L, max(zhi, zlo + L))
        zb = za + L if up else za - L
        w = c.rng.choice((0.004, 0.006, 0.009, 0.016)) * c.m
        ax, ay = c.S(x, za)
        bx, by = c.S(x + c.rng.uniform(-0.015, 0.015), zb)
        d.polygon([(ax - w, ay), (bx, by), (ax + w, ay)], fill=(22, 24, 28, c.rng.randint(110, 235)))
        if not up and c.rng.random() < 0.35:
            drop(d, (bx, by + 5 * SS), w * 0.8 + SS, 270, (22, 24, 28, 220))
    c.over.alpha_composite(lay)


def fx_aim(c):
    """喙指着主角咽喉：从喙尖顺喙线连一道虚线到他咽喉。"""
    hero = c.pn.p.get("hero")
    if not hero:
        return
    tip = c.kp["tip"]
    tx, tz = hero[0] + 0.10, 1.45
    dashed(c.do, c.S(tip[0] - 0.06, tip[1]), c.S(tx, tz), (60, 66, 78, 170), SS + 1, on=7 * SS, off=7 * SS)
    x, y = c.S(tx, tz)
    c.do.ellipse([x - 5 * SS, y - 5 * SS, x + 5 * SS, y + 5 * SS], outline=(60, 66, 78, 220), width=SS + 1)


def fx_level(c, label=False):
    """喙尖的高度线：一步四拍里这条线不动。"""
    z = c.kp["tip"][1]
    a, b = c.S(c.pn.x0 + 0.1, z), c.S(c.kp["tip"][0] + 0.9, z)
    dashed(c.do, a, b, (60, 66, 78, 110), SS, on=3 * SS, off=9 * SS)
    if label:
        c.do.text((a[0] + 4 * SS, a[1] - 30 * SS), "喙尖高度（四拍都在这条线上）", font=font(22 * SS), fill=NOTE + (255,))


def fx_lift(c, side):
    """脚离水：脚尖挂下来两三滴水，原来踩的地方留一圈淡纹。"""
    toe = c.kp["toe" + side]
    for k, t in enumerate((0.25, 0.55, 0.85)):
        drop(c.do, c.S(toe[0] + 0.01 * k, toe[1] * (1 - t)), (3.0 - 0.6 * k) * SS, 270, c.ink)
    rings(c, toe[0], n=2, r0=0.10, col=(120, 126, 138, 255))
    a = c.kp["ank" + side]
    arrow(c.do, c.S(a[0] + 0.30, 0.12), c.S(a[0] + 0.30, a[1] + 0.05), c.soft, 2 * SS)


def fx_hold(c, side):
    a = c.kp["ank" + side]
    x, y = c.S(a[0] + 0.42, a[1] - 0.28)
    c.do.text((x, y), "悬 0.12 秒", font=font(22 * SS), fill=NOTE + (255,))
    k = c.kp["knee" + side]
    for dz in (-0.10, 0.10):                              # 上下两道小横线：悬着不动
        c.do.line([c.S(k[0] + 0.14, k[1] + dz), c.S(k[0] + 0.34, k[1] + dz)], fill=c.soft, width=2 * SS)


def fx_ripple(c, side):
    toe = c.kp["toe" + side]
    rings(c, toe[0], n=3, r0=0.11)
    spray(c, toe[0], 0.03, 3, 40, 140, 0.06, 0.14, size=(1.4, 2.2))


def fx_glide(c, L=0.7):
    h = c.kp["hips"]
    arrow(c.do, c.S(h[0] + c.f * 0.25, h[1] + 0.95), c.S(h[0] + c.f * (0.25 + L), h[1] + 0.95), c.soft, 3 * SS)


def fx_back(c, L=0.5):
    h = c.kp["hips"]
    arrow(c.do, c.S(h[0] + 0.15, h[1] + 0.25), c.S(h[0] + 0.15 + L, h[1] + 0.25), c.soft, 3 * SS)


def fx_skim(c, side):
    """脚贴着水面掠过去：脚后拉几道水线、带起几点水。"""
    toe = c.kp["toe" + side]
    for k in range(3):
        L = c.rng.uniform(0.35, 0.7)
        z = 0.02 + 0.015 * k
        c.du.line([c.S(toe[0] + 0.05, z), c.S(toe[0] + 0.05 + L, z)], fill=(110, 116, 126, 255), width=SS)
    spray(c, toe[0] + 0.25, 0.04, 5, 20, 80, 0.05, 0.3, size=(1.6, 2.6), sq=0.5)


def fx_thrust2(c):
    """平射：整只鹤身后拉长长的速度线，前脚点地处一圈水纹。"""
    h, hd = c.kp["hips"], c.kp["head"]
    speed(c, hd[0] + 0.3, hd[1] + 0.02, 1.3, n=3, dz=0.13)
    speed(c, h[0] + 1.2, h[1] + 0.05, 1.4, n=4, dz=0.16)
    rings(c, c.kp["toeF"][0], n=2, r0=0.13)
    spray(c, c.kp["toeF"][0] + 0.1, 0.03, 6, 15, 75, 0.1, 0.4, size=(1.6, 2.8), sq=0.6)


def fx_glint_red(c):
    x, y = c.S(*c.kp["tip"])
    glow(c, (x, y), CRIMSON, r=38, a=150)
    star(c.do, (x, y), 34 * SS, CRIMSON + (255,), thin=1.5 * SS)


def fx_glint_at(c, key):
    x, y = c.S(*c.kp[key])
    glow(c, (x, y), GOLD)
    star(c.do, (x, y), 26 * SS, GOLD + (255,), thin=1.2 * SS)


def fx_spin(c):
    """单腿垫起旋身：绕身子的一圈扁弧 + 喙往上扬的弧。"""
    h = c.kp["hips"]
    cx, cy = c.S(h[0], h[1] + 0.25)
    rx, ry = 0.75 * c.m, 0.16 * c.m
    pts = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in range(-20, 201, 4)]
    c.do.line(pts, fill=c.soft, width=2 * SS)
    arrow(c.do, pts[-3], pts[-1], c.soft, 2 * SS)
    hd, tip = c.kp["head"], c.kp["tip"]
    R = math.dist(hd, tip)
    a_t = math.degrees(math.atan2(tip[1] - hd[1], tip[0] - hd[0]))
    pts = [c.S(hd[0] + (R + 0.12) * math.cos(math.radians(a)), hd[1] + (R + 0.12) * math.sin(math.radians(a)))
           for a in range(int(a_t) + 55, int(a_t) + 4, -3)]
    c.do.line(pts, fill=c.soft, width=2 * SS)
    arrow(c.do, pts[-3], pts[-1], c.soft, 2 * SS)


def fx_slam(c):
    """竖劈进水洼：头顶几道下劈的速度线，喙尖落处炸开一面扇形墨幕。"""
    tip, hd = c.kp["tip"], c.kp["head"]
    for dx in (-0.22, 0.0, 0.2, 0.4):
        c.do.line([c.S(hd[0] + dx, 3.35 - abs(dx) * 0.5), c.S(hd[0] + dx, hd[1] + 0.55 + abs(dx))], fill=c.soft, width=2 * SS)
    gx, gy = c.S(tip[0], 0.02)
    fan = Image.new("RGBA", c.over.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fan)
    for k in range(46):
        a = math.radians(c.rng.uniform(12, 168))
        L = c.rng.uniform(0.45, 1.25) * (0.55 + 0.45 * math.sin(a)) * c.m
        w = c.rng.uniform(0.02, 0.07) * c.m
        ex, ey = gx + math.cos(a) * L, gy - math.sin(a) * L * 0.9
        fd.polygon([(gx - w, gy), (ex, ey), (gx + w, gy)], fill=(20, 22, 26, 215))
    c.over.alpha_composite(fan)
    spray(c, tip[0], 0.05, 26, 12, 168, 0.5, 1.45, size=(2.2, 5.0), sq=0.9)
    c.du.ellipse([gx - 0.75 * c.m, gy - 0.05 * c.m, gx + 0.75 * c.m, gy + 0.05 * c.m], fill=(28, 31, 36, 255))


def fx_pivot(c):
    """喙尖点地当圆规的针。"""
    tip = c.kp["tip"]
    rings(c, tip[0], n=2, r0=0.09)
    x, y = c.S(tip[0], 0.0)
    c.du.ellipse([x - 5 * SS, y - 3 * SS, x + 5 * SS, y + 3 * SS], fill=c.ink)


def _sweep_arc(c, a0, a1, alpha=255, head=True):
    """绕喙尖贴地扫的那道弧（地面上的圆，侧视压成扁椭圆；0° = 画面左，90° = 靠镜头这边，180° = 画面右）。"""
    tip = c.kp["tip"]
    R = abs(c.kp["toeF"][0] - tip[0])
    cx, cy = c.S(tip[0], 0.03)
    top, bot = [], []
    n = 48
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0 + (a1 - a0) * t)
        th = (0.02 + 0.06 * t) * c.m                      # 越扫越浓
        x, y = cx - math.cos(a) * R * c.m, cy + math.sin(a) * R * c.m * 0.16
        top.append((x, y - th * 0.5))
        bot.append((x, y + th * 0.5))
    lay = Image.new("RGBA", c.under.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon(top + bot[::-1], fill=(24, 26, 30, alpha))
    c.over.alpha_composite(lay)
    if head:
        a = math.radians(a1)
        ex = tip[0] - math.cos(a) * R
        spray(c, ex, 0.04, 7, 30, 150, 0.05, 0.35, size=(1.8, 3.2), sq=0.6)


def fx_sweep(c):
    _sweep_arc(c, 0, 95)
    rings(c, c.kp["tip"][0], n=2, r0=0.09)


def fx_sweep_end(c):
    # 这一格鹤已经翻过来了：弧从画面左（原来腿伸出去的地方）经镜头这边扫到右
    tip = c.kp["tip"]
    R = abs(c.kp["toeF"][0] - tip[0])
    cx, cy = c.S(tip[0], 0.03)
    top, bot = [], []
    for i in range(61):
        t = i / 60
        a = math.radians(180 * t)
        th = (0.015 + 0.07 * t) * c.m
        x, y = cx - math.cos(a) * R * c.m, cy + math.sin(a) * R * c.m * 0.16
        top.append((x, y - th * 0.5))
        bot.append((x, y + th * 0.5))
    lay = Image.new("RGBA", c.under.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon(top + bot[::-1], fill=(24, 26, 30, 235))
    c.over.alpha_composite(lay)
    spray(c, tip[0] + R, 0.04, 9, 20, 120, 0.05, 0.45, size=(1.8, 3.4), sq=0.6)
    rings(c, tip[0], n=2, r0=0.09)


def fx_trail2(c, back=2.3):
    """拖毫：笔锋贴水拖出来的墨痕，从起步处一直到喙尖。"""
    tip, h = c.kp["tip"], c.kp["hips"]
    streak(c, tip[0] + back, tip[0] + 0.05)
    speed(c, h[0] + 0.9, 0.75, 1.2, n=3, dz=0.2)
    spray(c, tip[0] + 0.15, 0.05, 9, 100, 160, 0.1, 0.4, size=(2.0, 3.4), sq=0.5)


def fx_melt(c):
    """自下而上洇进水洼：脚下的墨潭摊开，身上的墨一道道往下淌。"""
    x0 = (c.kp["ankF"][0] + c.kp["ankB"][0]) / 2
    gx, gy = c.S(x0, 0.0)
    c.du.ellipse([gx - 1.05 * c.m, gy - 0.05 * c.m, gx + 1.05 * c.m, gy + 0.07 * c.m], fill=(26, 28, 33, 255))
    c.du.ellipse([gx - 1.45 * c.m, gy - 0.015 * c.m, gx + 1.45 * c.m, gy + 0.10 * c.m], outline=(96, 102, 114, 255), width=SS)
    runs(c, x0, 0.5, 15, 0.0, 1.0, up=False)
    arrow(c.do, c.S(x0 + 1.0, 1.45), c.S(x0 + 1.0, 0.5), c.soft, 3 * SS)


def fx_band(c, xa, xb):
    """化成一条极窄的黑墨带贴水掠过去：xa 出发（留下摊开的墨潭），xb 是带头。"""
    gx, gy = c.S(xa, 0.0)
    c.du.ellipse([gx - 0.7 * c.m, gy - 0.04 * c.m, gx + 0.7 * c.m, gy + 0.05 * c.m], fill=(96, 102, 114, 255))
    d = 1 if xb > xa else -1
    L = abs(xb - xa)
    top, bot = [], []
    n = 60
    for i in range(n + 1):
        t = i / n
        x = xa + d * (0.3 + (L - 0.3) * t)
        th = (0.012 + 0.075 * t ** 2.2) * c.m             # 尾巴细成一线，带头鼓起来一点
        px_, py_ = c.S(x, 0.035)
        wob = math.sin(t * 21) * 0.006 * c.m
        top.append((px_, py_ - th + wob))
        bot.append((px_, py_ + th * 0.35 + wob))
    c.do.polygon(top + bot[::-1], fill=(18, 20, 24, 255))
    hx, hy = c.S(xb, 0.05)
    c.do.ellipse([hx - 0.16 * c.m, hy - 0.085 * c.m, hx + 0.16 * c.m, hy + 0.045 * c.m], fill=(18, 20, 24, 255))
    for k in range(7):                                    # 带过之处两侧分开的水纹
        x = xa + d * L * (0.2 + 0.11 * k)
        px_, py_ = c.S(x, 0.0)
        c.du.line([(px_, py_ + 5 * SS), (px_ - d * 0.22 * c.m, py_ + 9 * SS)], fill=(120, 126, 138, 255), width=SS)
    spray(c, xb, 0.06, 6, 20 if d < 0 else 110, 70 if d < 0 else 160, 0.1, 0.35, size=(1.4, 2.4), sq=0.5)
    arrow(c.do, c.S(xa + d * 0.5, 0.42), c.S(xa + d * 1.9, 0.42), c.soft, 3 * SS)


def fx_rise(c):
    """黑雨从水洼里垂直逆拔成鹤形：脚下墨潭 + 往上拔的细墨线。"""
    x0 = (c.kp["ankF"][0] + c.kp["ankB"][0]) / 2
    gx, gy = c.S(x0, 0.0)
    c.du.ellipse([gx - 0.85 * c.m, gy - 0.05 * c.m, gx + 0.85 * c.m, gy + 0.06 * c.m], fill=(26, 28, 33, 255))
    runs(c, x0, 0.55, 17, 0.0, 1.5, up=True)
    arrow(c.do, c.S(x0 - c.f * 1.0, 0.5), c.S(x0 - c.f * 1.0, 1.45), c.soft, 3 * SS)


def fx_spark(c):
    """喙拨开刀：一点冷白的火星（不是金芒）。"""
    hero = c.pn.p.get("hero")
    tip = c.kp["tip"]
    x, y = c.S(tip[0] + 0.05, tip[1] + 0.02)
    glow(c, (x, y), COLD, r=22, a=170)
    star(c.do, (x, y), 20 * SS, COLD + (255,), thin=1.0 * SS)
    for _ in range(6):
        a = math.radians(c.rng.uniform(150, 260))
        r0, r1 = c.rng.uniform(22, 30) * SS, c.rng.uniform(38, 58) * SS
        c.do.line([(x + math.cos(a) * r0, y - math.sin(a) * r0), (x + math.cos(a) * r1, y - math.sin(a) * r1)], fill=COLD + (255,), width=SS + 1)
    hd = c.kp["head"]                                      # 喙往斜下一拨的弧
    R = math.dist(hd, tip) + 0.1
    a_t = math.degrees(math.atan2(tip[1] - hd[1], tip[0] - hd[0]))
    pts = [c.S(hd[0] + R * math.cos(math.radians(a)), hd[1] + R * math.sin(math.radians(a))) for a in range(int(a_t) - 40, int(a_t) - 5, 3)]
    c.do.line(pts, fill=c.soft, width=2 * SS)
    arrow(c.do, pts[-3], pts[-1], c.soft, 2 * SS)


def fx_inkslash(c):
    """贴地飞过去的一道墨斩：前缘鼓、后面拖成几笔飞白的扁月牙。"""
    hero = c.pn.p.get("hero")
    tip = c.kp["tip"]
    xh = hero[0] if hero else tip[0] - 2
    xc = tip[0] + (xh - tip[0]) * 0.55
    outer, inner = [], []
    for i in range(41):
        t = i / 40
        a = math.radians(95 + 150 * t)                     # 鼓的一面朝主角
        th = math.sin(t * math.pi) ** 0.7 * 0.13
        ox, oz = xc + 0.22 + math.cos(a) * 0.36, 0.34 + math.sin(a) * 0.30
        outer.append(c.S(ox, oz))
        inner.append(c.S(ox - math.cos(a) * th, oz - math.sin(a) * th * 0.8))
    c.do.polygon(outer + inner[::-1], fill=(16, 18, 21, 245))
    lay = Image.new("RGBA", c.over.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(9):                                      # 飞白：后面拖的几笔
        z = 0.08 + 0.055 * k + c.rng.uniform(-0.01, 0.01)
        xa_ = xc + 0.12 - 0.2 * math.sin(k / 8 * math.pi)
        L = c.rng.uniform(0.35, 0.9)
        w = c.rng.uniform(0.008, 0.02) * c.m
        ax, ay = c.S(xa_, z)
        bx, by = c.S(xa_ + L, z + 0.01)
        d.polygon([(ax, ay - w), (bx, by), (ax, ay + w)], fill=(20, 22, 26, c.rng.randint(120, 220)))
    c.over.alpha_composite(lay)
    streak(c, tip[0] - 0.2, xc + 0.2, thick=0.018, col=(60, 64, 72, 255))
    hd = c.kp["head"]                                      # 喙从低处往前上一甩
    R = math.dist(hd, tip) + 0.1
    a_t = math.degrees(math.atan2(tip[1] - hd[1], tip[0] - hd[0]))
    pts = [c.S(hd[0] + R * math.cos(math.radians(a)), hd[1] + R * math.sin(math.radians(a))) for a in range(int(a_t) + 42, int(a_t) + 6, -3)]
    c.do.line(pts, fill=c.soft, width=2 * SS)
    arrow(c.do, pts[-3], pts[-1], c.soft, 2 * SS)


def fx_dip(c):
    """喙垂直插进积水：水面一圈圈浓黑的涟漪。"""
    tip = c.kp["tip"]
    gx, gy = c.S(tip[0], 0.0)
    c.du.ellipse([gx - 0.95 * c.m, gy - 0.05 * c.m, gx + 0.95 * c.m, gy + 0.08 * c.m], fill=(120, 126, 138, 255))
    c.du.ellipse([gx - 0.42 * c.m, gy - 0.035 * c.m, gx + 0.42 * c.m, gy + 0.05 * c.m], fill=(22, 24, 28, 255))
    for k, r in enumerate((0.55, 0.72, 0.88)):
        c.du.ellipse([gx - r * c.m, gy - r * 0.07 * c.m + 2 * SS, gx + r * c.m, gy + r * 0.085 * c.m + 2 * SS],
                     outline=(24, 26, 30, 255), width=(3 - k) * SS)
    h = c.kp["head"]
    arrow(c.do, c.S(h[0] - 0.45, h[1] + 0.75), c.S(h[0] - 0.45, h[1] + 0.2), c.soft, 3 * SS)


def fx_inkdrip(c):
    tip = c.kp["tip"]
    for k, t in enumerate((0.10, 0.38, 0.72)):
        drop(c.do, c.S(tip[0] + 0.02, tip[1] * (1 - t) - 0.05), (5.0 - 1.2 * k) * SS, 270, c.ink)
    gx, gy = c.S(tip[0], 0.0)
    c.du.ellipse([gx - 0.3 * c.m, gy - 0.025 * c.m, gx + 0.3 * c.m, gy + 0.035 * c.m], fill=(22, 24, 28, 255))
    x, y = c.S(tip[0], tip[1])
    c.do.ellipse([x - 7 * SS, y - 5 * SS, x + 7 * SS, y + 9 * SS], fill=c.ink)


def fx_scar(c, xa, xb):
    """地上没干的墨痕，1.2 秒后顺着笔势抽出一根根细墨刺（从笔尾到笔头先后出，越靠后的越高）。"""
    streak(c, xa, xb, thick=0.04)
    n = 9
    for i in range(n):
        t = (i + 0.5) / n
        x = xa + (xb - xa) * t
        hgt = (1.15 - 0.95 * t) * c.rng.uniform(0.85, 1.1)   # 先出的已经长高，后面的刚冒头
        lean = (xb - xa) / abs(xb - xa) * 0.10 * hgt
        w = 0.035 * c.m
        bx, by = c.S(x, 0.02)
        tx, ty = c.S(x + lean, hgt)
        c.do.polygon([(bx - w, by), (tx, ty), (bx + w, by)], fill=(16, 18, 21, 255))
        spray(c, x, 0.04, 2, 40, 140, 0.05, 0.2, size=(1.4, 2.2))
    x, y = c.S((xa + xb) / 2, 1.55)
    c.do.text((x - 70 * SS, y), "1.2 秒后", font=font(22 * SS), fill=NOTE + (255,))


MORE = {"aim": fx_aim, "level": fx_level, "lift": fx_lift, "hold": fx_hold, "ripple": fx_ripple, "glide": fx_glide, "back": fx_back,
        "skim": fx_skim, "thrust2": fx_thrust2, "glint_red": fx_glint_red, "glint_at": fx_glint_at, "spin": fx_spin, "slam": fx_slam,
        "pivot": fx_pivot, "sweep": fx_sweep, "sweep_end": fx_sweep_end, "trail2": fx_trail2, "melt": fx_melt, "band": fx_band,
        "rise": fx_rise, "spark": fx_spark, "inkslash": fx_inkslash, "dip": fx_dip, "inkdrip": fx_inkdrip, "scar": fx_scar}


# ---------------------------------------------------------------- 拼一格

def hero_sprite(hdir, hj, anim, frame, scale):
    a = hj["anims"][anim]
    im = Image.open(os.path.join(hdir, anim + ".png"))
    c, r = frame % a["cols"], frame // a["cols"]
    fr = im.crop((c * a["frame_w"], r * a["frame_h"], (c + 1) * a["frame_w"], (r + 1) * a["frame_h"]))
    al = fr.getchannel("A")
    w, h = round(fr.width * scale), round(fr.height * scale)
    al = al.resize((w, h), Image.LANCZOS)
    spr = Image.new("RGBA", (w, h), HERO + (0,))
    spr.putalpha(al)
    return spr, (a["origin"][0] * scale, a["origin"][1] * scale)


def panel(meta, name, d, hdir, hj, top, rng):
    pn = Panel(meta, name, top)
    W, H = pn.w, pn.h
    img = Image.new("RGBA", (W, H), BG + (255,))
    dr = ImageDraw.Draw(img)
    gy = pn.Y(0.0)
    dr.rectangle([0, gy, W, H], fill=FLOOR + (255,))
    eave = pn.p.get("eave") and top > meta["eave_z"]
    if eave:
        ey = pn.Y(meta["eave_z"])
        pts = [(0, 0), (W, 0), (W, ey)]
        x = W
        while x > 0:                                  # 檐口下沿不齐：瓦头、断椽
            x -= rng.uniform(14, 40)
            pts.append((max(x, 0), ey + rng.choice((0, 0, 3, 6, -2)) + (rng.uniform(4, 14) if rng.random() < 0.25 else 0)))
        pts.append((0, ey))
        dr.polygon(pts, fill=EAVE + (255,))
        if top > meta["beam_z"]:
            by = pn.Y(meta["beam_z"])
            dr.rectangle([0, by - 0.06 * pn.ppm, W, by + 0.06 * pn.ppm], fill=BEAM + (255,))
    dr.line([(0, gy), (W, gy)], fill=GROUND + (255,), width=2)
    for xm in range(math.ceil(pn.x0), math.floor(pn.x1) + 1):
        xx = pn.X(xm)
        dr.line([(xx, gy), (xx, gy + 7)], fill=GROUND + (255,), width=1)
    under, over = fx_layer(pn, rng)
    img.alpha_composite(under.resize((W, H), Image.LANCZOS))
    off = round((meta["view"][3] - top) * pn.ppm)
    ghost = pn.p.get("ghost")
    if ghost:                                         # 上一拍的姿势：淡影
        gi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gi.paste(Image.open(os.path.join(d, ghost + ".png")).convert("RGBA").crop((0, off, W, off + H)), (round(-pn.pan * pn.ppm), 0))
        g = np.asarray(gi).copy()
        al = g[:, :, 3].astype(np.float32)
        g[:, :, :3] = INK
        al *= 0.26
        if eave:
            ey = int(round(pn.Y(meta["eave_z"])))
            g[:ey, :, :3] = GHOST
            al[:ey] = g[:ey, :, 3] * 0.38
        al[int(round(gy)) + 1:] = 0
        g[:, :, 3] = al.astype(np.uint8)
        img.alpha_composite(Image.fromarray(g))
    hero = pn.p.get("hero")
    if hero:
        hx, anim, frame = hero[:3]
        lift = hero[3] if len(hero) > 3 else 0.0
        spr, org = hero_sprite(hdir, hj, anim, frame, pn.ppm / hj["px_per_m"])
        if len(hero) > 4 and hero[4]:                 # 主角面朝左
            spr = ImageOps.mirror(spr)
            org = (spr.width - org[0], org[1])
        img.alpha_composite(spr, (round(pn.X(hx) - org[0]), round(pn.Y(lift) - org[1])))
    if not pn.p.get("hide"):
        cr = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
        # 渲染图画的是整个 VIEW，上沿按 top 裁；地面以下（插进地里的喙尖、垂进地的墨丝）不画
        cr = cr.crop((0, off, cr.width, off + H))
        a = np.asarray(cr).copy()
        a[int(round(gy)) + 1:, :, 3] = 0
        if eave:
            ey = int(round(pn.Y(meta["eave_z"])))
            a[:ey, :, :3] = GHOST
        fade = pn.p.get("fade")
        if fade:                                      # 自下而上融进水洼 / 从水洼里逆拔：边界不齐，像墨往下淌
            zz = (pn.z1 - (np.arange(H) + 0.5) / pn.ppm)[:, None]
            col = np.repeat(np.array([rng.uniform(-1, 1) for _ in range(W // 3 + 2)]), 3)[:W]
            col = np.convolve(col, np.ones(5) / 5, mode="same")[None, :]
            t = np.clip((zz - fade[0]) / (fade[1] - fade[0]) + col * 0.28, 0, 1)
            a[:, :, 3] = (a[:, :, 3] * t * t * (3 - 2 * t)).astype(np.uint8)
        cr = Image.fromarray(a)
        dx = -pn.pan
        if pn.mirror is not None:
            cr = ImageOps.mirror(cr)
            dx = 2 * pn.mirror - meta["view"][0] - meta["view"][1] - pn.pan
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(cr, (round(dx * pn.ppm), 0))
        img.alpha_composite(lay)
    img.alpha_composite(over.resize((W, H), Image.LANCZOS))
    if eave:
        ImageDraw.Draw(img).text((10, 8), "檐影里：游戏中看不见" if top > 4.5 else "残檐（3.7 米）", font=font(24), fill=(170, 176, 188, 255))
    return img


def wrap_text(text, fnt, width):
    lines, cur = [], ""
    for ch in text:
        if fnt.getlength(cur + ch) > width:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def build(meta, d, hdir, hj, rows, title, legend, out, rng):
    ppm = meta["px_per_m"]
    x0, x1, z0, z1 = meta["view"]
    pw = round((x1 - x0) * ppm)
    HEAD_W, GAP, TITLE_H, CAP_H, ROW_GAP = 300, 14, 44, 64, 26
    ncol = max(len(r[2]) for r in rows)
    W = HEAD_W + ncol * (pw + GAP) + GAP
    tops = [max(meta["poses"][n].get("top") or (z1 if meta["poses"][n].get("eave") else LOW_TOP) for n in names)
            for _, _, names in rows]
    row_h = [round((t - z0) * ppm) for t in tops]
    leg = wrap_text(legend, font(24), W - 2 * GAP - 12)
    TOP = 96 + 34 * len(leg) + 20
    H = TOP + sum(TITLE_H + h + CAP_H + ROW_GAP for h in row_h) + 20
    sheet = Image.new("RGB", (W, H), (232, 233, 235))
    dr = ImageDraw.Draw(sheet)
    dr.text((GAP + 6, 22), title, font=font(48), fill=TEXT)
    for i, ln in enumerate(leg):
        dr.text((GAP + 6, 88 + i * 34), ln, font=font(24), fill=NOTE)
    y = TOP
    for (rt, lines, names), h, top in zip(rows, row_h, tops):
        dr.text((GAP + 6, y + TITLE_H + 6), rt, font=font(48), fill=TEXT)
        for i, ln in enumerate(lines):
            dr.text((GAP + 6, y + TITLE_H + 76 + i * 34), ln, font=font(24), fill=NOTE)
        for k, n in enumerate(names):
            x = HEAD_W + GAP + k * (pw + GAP)
            img = panel(meta, n, d, hdir, hj, top, rng)
            sheet.paste(img.convert("RGB"), (x, y + TITLE_H))
            dr.rectangle([x - 1, y + TITLE_H - 1, x + pw, y + TITLE_H + h], outline=(160, 164, 170))
            dr.text((x + 2, y + 6), meta["poses"][n]["title"], font=font(32), fill=TEXT)
            for i, ln in enumerate(wrap_text(meta["poses"][n]["note"], font(24), pw - 8)[:2]):
                dr.text((x + 2, y + TITLE_H + h + 6 + i * 28), ln, font=font(24), fill=NOTE)
        y += TITLE_H + h + CAP_H + ROW_GAP
    sheet.save(out)
    print(out, sheet.size)


def main():
    args = sys.argv[1:]
    table = sheet = None
    for key in ("--table", "--sheet"):
        if key in args:
            i = args.index(key)
            if key == "--table":
                table = args[i + 1]
            else:
                sheet = args[i + 1]
            del args[i:i + 2]
    d, out, hdir = args[:3]
    meta = json.load(open(os.path.join(d, "poses.json")))
    hj = json.load(open(os.path.join(hdir, "hero.json")))
    Random = __import__("random").Random
    if not table:
        build(meta, d, hdir, hj, ROWS, "濡墨鹤 · 四招关键姿势（Gemini 招式表 → 第二版剪影：改了连踢，起跳拆成四拍）",
              "灰色小人＝主角（1.75 米）　金色星芒＝能架的预警（08 规范的招架金）　地面刻度 1 米　"
              "示意记号只为读招，不是游戏特效　淡影＝上一拍的姿势", out, Random(7))
        return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    mod = __import__(table)
    os.makedirs(out, exist_ok=True)
    for key, (sub, rows) in mod.SHEETS.items():
        if sheet and sheet not in key:
            continue
        build(meta, d, hdir, hj, rows, mod.TITLE + "　" + sub, mod.LEGEND, os.path.join(out, key + ".png"), Random(7))


if __name__ == "__main__":
    main()
