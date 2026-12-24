"""裁缝戏台：一屏的场地，照用户那张图（1344×768）拆成一层层立起来。
坐标和别的几间一样：X 右，Y 往图里头，Z 上，米；台面是 Z=0。人站在 Y=0 这条线上。"""
import os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('TAILOR_WORK', os.path.expanduser('~/work/tailor')); os.makedirs(WORK, exist_ok=True)
REF = os.environ.get('TAILOR_REF', f'{WORK}/ref2.png')          # 放大两倍的图
W, H, SCALE, MARGIN = 1344, 768, 2, 56
F = 1152.0          # 焦距，图上的像素
HORIZON = 569.0          # 平着看出去在第几行
TALL = 1.055          # 镜头离台面多高
CAM = np.array([0.0, -16.0, TALL])
EDGE = 660.0          # 台沿在第几行
WALK = 7.4          # 人左右各走到几米
SLIDE = 2.0          # 人走到头，镜头平着挪几米
HOLD = 19.0          # 镜头平着挪的时候，离它这么远的东西在画面上不动
depth = lambda row: F * TALL / (row - HORIZON)          # 台面上第几行 → 离镜头几米
FOOT = np.array([(-60, 648), (0, 645.8), (20, 645), (42, 643.5), (43, 640.5), (72, 638.8), (100, 637.4), (117, 636.4), (154, 635.4), (155, 632.4), (195, 632.2), (240, 630), (270, 628.4), (330, 624.8)], float)          # 左边：台口、幕布脚在第几行
FOOT_R = np.array([(1026, 624.8), (1060, 628), (1085, 629), (1112, 629.6), (1140, 631.5), (1190, 632.6), (1191, 635.4), (1230, 636.5), (1246, 635.5), (1300, 641), (1302, 643), (1322, 645.5), (1344, 646.6), (1404, 648.5)], float)
WALL = np.array([(-60, 619), (300, 617.5), (332, 616), (400, 612.5), (450, 611), (485, 609.6), (560, 609), (672, 608.6), (784, 609), (860, 609.6), (900, 611), (940, 612.4), (1010, 615), (1045, 617), (1404, 619)], float)          # 后厅的墙脚


def at(u, v, d):
    """图上一点、离镜头 d 米 → 世界里在哪。"""
    u, v, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(d, float)); return np.stack([CAM[0] + (u - W / 2) * d / F, CAM[1] + d, CAM[2] + (HORIZON - v) * d / F], -1)


def eye(x):
    """人走到 x 的时候镜头在哪，画面往旁边挪多少（÷ 画面宽）。只平着挪、不转头，台沿才一直是平的。"""
    s = SLIDE * np.clip(x / WALK, -1, 1); return np.array([s, CAM[1], CAM[2]]), -s * F / HOLD / W
