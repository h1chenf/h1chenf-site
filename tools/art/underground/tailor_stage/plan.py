"""裁缝戏台：尺寸、镜头、每样东西离镜头多远。都从用户那张图（1344×768）上量，后厅的深和高是他点过头的那一版。
坐标：X 右，Y 往台里，Z 上，米；台面是 Z=0，人站在 Y=0 这条线上。"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
A = lambda *a: np.array(a, float); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', 'wind_gallery'))
WORK = os.environ.get('TAILOR_WORK', os.path.expanduser('~/work/tailor')); os.makedirs(WORK, exist_ok=True)
STAGE = os.environ.get('STAGE', os.path.join(HERE, '..', '..', 'godot', 'underground', 'stage'))
W, H = 1344, 768
F, HORIZON, TALL = 1152.0, 569.0, 1.055          # 焦距（图上的像素）、平着看出去在第几行、镜头离台面多高
CAM = A(0, -16, TALL); EDGE = 660.0          # 台沿在第几行
WALK, SLIDE, HOLD = 7.4, 2.4, 19.0          # 人左右各走几米；走到头镜头平着挪几米；离镜头这么远的东西挪的时候在画面上不动
depth = lambda row: F * TALL / (np.asarray(row, float) - HORIZON)          # 台面上第几行 → 离镜头几米
def at(u, v, d): u, v, d = np.broadcast_arrays(*(np.asarray(q, float) for q in (u, v, d))); return np.stack([(u - W / 2) * d / F, d + CAM[1], TALL + (HORIZON - v) * d / F], -1)          # 图上一点、离镜头 d 米 → 台上哪儿
def seen(P): P = np.asarray(P, float); d = P[..., 1] - CAM[1]; return np.stack([W / 2 + P[..., 0] * F / d, HORIZON - (P[..., 2] - TALL) * F / d, d], -1)          # 反过来：台上一点在图上哪儿、多远
FOOT = A((-60, 648), (0, 645.8), (20, 645), (42, 643.5), (43, 640.5), (72, 638.8), (100, 637.4), (117, 636.4), (154, 635.4), (155, 632.4), (195, 632.2), (240, 630), (270, 628.4), (330, 624.8))          # 左边：台口、幕布脚在第几行
FOOT_R = A((1026, 624.8), (1060, 628), (1085, 629), (1112, 629.6), (1140, 631.5), (1190, 632.6), (1191, 635.4), (1230, 636.5), (1246, 635.5), (1300, 641), (1302, 643), (1322, 645.5), (1344, 646.6), (1404, 648.5))
foot = lambda P, u: depth(np.interp(u, P[:, 0], P[:, 1]))


def eye(x):
    """人走到 x 的时候镜头在哪，画面往旁边挪多少（÷ 画面宽）。只平着挪、不转头，台沿才一直是平的。"""
    s = SLIDE * np.clip(x / WALK, -1, 1); return A(s, CAM[1], CAM[2]), -s * F / HOLD / W


def rod(C, r, m=5):
    """一根枝、一根铁条：C 中线，r 粗（一头一头可以不一样）。面不封口。walk.rod 把粗细记在深浅那一格，那是给线用的；这儿深浅都是 1。"""
    import walk; g = walk.rod(C, r, m); g.C = [np.ones_like(c) for c in g.C]; return g
