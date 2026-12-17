"""《烛城》濡墨鹤 · 招式关键姿势图：把 poses.py 出的侧视图拼成一张，带主角比例、地面、檐口线和读招示意

用法：python3 pose_sheet.py 姿势目录/ 输出.png 主角精灵目录/
  姿势目录 = poses.py 的输出（每个姿势一张透明 png + poses.json）
  主角精灵目录 = 油画屏用的 360px 主角帧（hero.json + 各动作 png，只取 alpha 当剪影）
示意只是读招用的记号（预警金芒、墨点、拖痕、刀光……），不是游戏里的特效。
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/opentype/unifont/unifont.otf"
BG, FLOOR, GROUND = (196, 200, 204), (176, 180, 185), (126, 131, 138)
INK, HERO, TEXT, NOTE = (24, 26, 30), (100, 108, 122), (26, 28, 32), (66, 70, 78)
GOLD = (255, 219, 112)              # docs/08 vfx_parry_gold：攻击预警 / 招架金芒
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
        self.z1 = top
        self.w = round((self.x1 - self.x0) * self.ppm)
        self.h = round((self.z1 - self.z0) * self.ppm)
        self.kp = self.p["keypoints"]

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
    for f in pn.p.get("fx", []):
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
    eave = pn.p.get("eave")
    if eave:
        ey = pn.Y(meta["eave_z"])
        pts = [(0, 0), (W, 0), (W, ey)]
        x = W
        while x > 0:                                  # 檐口下沿不齐：瓦头、断椽
            x -= rng.uniform(14, 40)
            pts.append((max(x, 0), ey + rng.choice((0, 0, 3, 6, -2)) + (rng.uniform(4, 14) if rng.random() < 0.25 else 0)))
        pts.append((0, ey))
        dr.polygon(pts, fill=EAVE + (255,))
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
        g = np.asarray(Image.open(os.path.join(d, ghost + ".png")).convert("RGBA").crop((0, off, W, off + H))).copy()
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
        img.alpha_composite(spr, (round(pn.X(hx) - org[0]), round(pn.Y(lift) - org[1])))
    cr = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
    # 渲染图画的是整个 VIEW，上沿按 top 裁；地面以下（插进地里的喙尖、垂进地的墨丝）不画
    cr = cr.crop((0, off, cr.width, off + H))
    a = np.asarray(cr).copy()
    a[int(round(gy)) + 1:, :, 3] = 0
    if eave:
        ey = int(round(pn.Y(meta["eave_z"])))
        a[:ey, :, :3] = GHOST
    img.alpha_composite(Image.fromarray(a))
    img.alpha_composite(over.resize((W, H), Image.LANCZOS))
    if eave:
        ImageDraw.Draw(img).text((10, 8), "檐影里：游戏中看不见", font=font(24), fill=(170, 176, 188, 255))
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


def main():
    d, out, hdir = sys.argv[1], sys.argv[2], sys.argv[3]
    meta = json.load(open(os.path.join(d, "poses.json")))
    hj = json.load(open(os.path.join(hdir, "hero.json")))
    rng = __import__("random").Random(7)
    ppm = meta["px_per_m"]
    x0, x1, z0, z1 = meta["view"]
    pw = round((x1 - x0) * ppm)
    HEAD_W, GAP, TITLE_H, CAP_H, ROW_GAP = 300, 14, 44, 64, 26
    ncol = max(len(r[2]) for r in ROWS)
    W = HEAD_W + ncol * (pw + GAP) + GAP
    row_h = []
    for _, _, names in ROWS:
        tall = any(meta["poses"][n].get("eave") for n in names)
        row_h.append(round(((z1 if tall else LOW_TOP) - z0) * ppm))
    TOP = 150
    H = TOP + sum(TITLE_H + h + CAP_H + ROW_GAP for h in row_h) + 20
    sheet = Image.new("RGB", (W, H), (232, 233, 235))
    dr = ImageDraw.Draw(sheet)
    dr.text((GAP + 6, 22), "濡墨鹤 · 四招关键姿势（Gemini 招式表 → 第二版剪影：改了连踢，起跳拆成四拍）", font=font(48), fill=TEXT)
    dr.text((GAP + 6, 88), "灰色小人＝主角（1.75 米）　金色星芒＝能架的预警（08 规范的招架金）　地面刻度 1 米　"
            "示意记号只为读招，不是游戏特效　淡影＝上一拍的姿势", font=font(24), fill=NOTE)
    y = TOP
    for (title, lines, names), h in zip(ROWS, row_h):
        dr.text((GAP + 6, y + TITLE_H + 6), title, font=font(48), fill=TEXT)
        for i, ln in enumerate(lines):
            dr.text((GAP + 6, y + TITLE_H + 76 + i * 34), ln, font=font(24), fill=NOTE)
        for k, n in enumerate(names):
            x = HEAD_W + GAP + k * (pw + GAP)
            top = z1 if meta["poses"][n].get("eave") else LOW_TOP
            img = panel(meta, n, d, hdir, hj, top, rng)
            sheet.paste(img.convert("RGB"), (x, y + TITLE_H))
            dr.rectangle([x - 1, y + TITLE_H - 1, x + pw, y + TITLE_H + h], outline=(160, 164, 170))
            dr.text((x + 2, y + 6), meta["poses"][n]["title"], font=font(32), fill=TEXT)
            for i, ln in enumerate(wrap_text(meta["poses"][n]["note"], font(24), pw - 8)[:2]):
                dr.text((x + 2, y + TITLE_H + h + 6 + i * 28), ln, font=font(24), fill=NOTE)
        y += TITLE_H + h + CAP_H + ROW_GAP
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
