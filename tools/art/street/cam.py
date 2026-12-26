"""这条街唯一的一个镜头，和三盏光放在哪儿。每种画风都用它，谁也不许另摆。"""
import math, numpy as np
EYE = (0.0, 0.0, 1.55)          # 站着的人眼高
F = 1250.0          # 焦距，按 1920 宽的画面算，像素
YAW = 3.0          # 往右偏几度
SHIFT = (0.0, 60 / 1920)          # 画面往上抬，竖线还是竖的（地平线落在正中往下 60 像素）
SUN = (math.radians(43), 0, math.radians(-122))          # 从左前方高处斜着照下来
LAMP_W = 45.0
MOON = (-.62, -.70, .72)          # 夜里那几种画法的月亮在哪边：左后上方，越过左边那栋的墙头照进来


def lamp():
    """灯在哪儿（世界里的点）。街的文件夹里有 灯.json 就照它的：主屋墙上往右几米、往外几米、多高。"""
    import build, json, os
    L = build.L2; t = math.radians(build.turn_of(L)); f = f'{build.WORK}/灯.json'; x, y, z = json.load(open(f)) if os.path.exists(f) else (2.40, -.46, 2.52 - .27); return (L[0][0] + x * math.cos(t) - y * math.sin(t), L[0][1] + x * math.sin(t) + y * math.cos(t), z)
def view(P):
    """世界里的点 → 1920×1080 画面上的 (横, 竖, 离镜头多深)。"""
    P = np.asarray(P, float) - EYE; c, s = math.cos(math.radians(YAW)), math.sin(math.radians(YAW)); x, d = P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c; return np.stack([960 + F * x / d - SHIFT[0] * 1920, 540 - F * P[..., 2] / d + SHIFT[1] * 1920, d], -1)
