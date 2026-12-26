"""蜡根桥：镜头、路、每样东西摆在哪。“图”是用户 12-23 发来的那张 1344×768：隔着裂谷从侧面看一座长出来的根桥。
坐标：X 右，Y 往图里头，Z 上，单位米；桥在 Y=24 这条线上，桥面最低的地方 Z≈-0.4。
镜头：焦距 800 像素，地平线取图上第 100 行，所以是从桥面上头一点往下看；桥那儿一米 33 个像素，桥面跨 34 米。
路：从左边崖上的拱门（通蜡根石阶）出来，踩几级石阶下到桥头，沿桥面跑到右边崖上，钻过一帘根，进右头的拱门（通塔底蜡窖）。"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, os.path.join(HERE, '..'))
WORK = os.environ.get('BRIDGE_WORK', '/home/user/work/bridge'); os.makedirs(WORK, exist_ok=True)
REF = f'{WORK}/ref.png'
A = lambda *a: np.array(a, float)
W, H, F, HORIZON, DEEP = 1344, 768, 800.0, 100.0, 24.0
CAM = A(0, 0, 5.7)
def at(u, v, y=DEEP): """图上一点，给了离镜头多远 y → 世界。"""; return A((u - W / 2) / F * y, y, CAM[2] - (v - HORIZON) / F * y)
def px(P): P = np.asarray(P, float) - CAM; return np.stack([W / 2 + F * P[..., 0] / P[..., 1], HORIZON - F * P[..., 2] / P[..., 1]], -1)

# ---------- 脚踩的线：图上量的桥面上沿，两头接到崖上 ----------
TOP = [(130, 116), (165, 133), (200, 156), (230, 179), (262, 202), (290, 222), (322, 242), (360, 260), (400, 276), (440, 290), (480, 299), (520, 303), (560, 303), (600, 302), (650, 296), (700, 287), (760, 276), (815, 262), (870, 245), (920, 227), (970, 206), (1020, 183), (1060, 163), (1100, 145), (1140, 131), (1190, 119)]
LINE = np.array([(-34, 24.6, 7.55), (-29, 24.4, 7.5), (-25, 24.1, 7.45), (-21.5, 24, 7.3), (-19.6, 24, 6.95), (-18.2, 24, 6.15), (-17.2, 24, 5.5)] + [tuple(at(u, v)) for u, v in TOP] + [(17.4, 24, 5.45), (20, 24.0, 5.6), (24, 24.2, 5.7), (28, 24.4, 5.7), (34, 24.6, 5.7)])
def _way():
    from kit import spline
    from scipy.interpolate import PchipInterpolator
    x = np.linspace(LINE[0, 0], LINE[-1, 0], 1400); return np.c_[x, PchipInterpolator(LINE[:, 0], LINE[:, 1])(x), PchipInterpolator(LINE[:, 0], LINE[:, 2])(x)]
_P = _way(); _S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_P, axis=0), axis=1))]; LONG = _S[-1]
def mid(s): return np.stack([np.interp(s, _S, _P[:, i]) for i in range(3)], -1)
def walk(x): """x 处脚踩多高。"""; return np.interp(x, _P[:, 0], _P[:, 2])
def lane(x): return np.interp(x, _P[:, 0], _P[:, 1])
def s_at(x): return float(np.interp(x, _P[:, 0], _S))
LEFT, RIGHT = -16.9, 15.6          # 桥面从哪到哪；外头是石头

# 左头那几级石阶：[(从 x, 到 x, 多高)]
def _steps():
    out = []; x = -21.2; z = walk(x)
    while x < LEFT - .1:
        e = x + .1
        while e < LEFT and z - walk(e) < .19: e += .02
        out.append((x, e, z)); x, z = e, walk(e)
    return out
STEPS = _steps()
def tread(x):
    x = np.asarray(x, float); z = walk(x)
    for a, b, h in STEPS: z = np.where((x >= a) & (x < b), h, z)
    return z

# ---------- 镜头跟着人：第几米, 镜头 (x, y, z), 往哪个方向看（度，90 是往图里头）, 往下看几度, 剖开几成 ----------
def _eyes():
    rows = []
    for x, dx, back, up, yaw, tilt in [(-26.6, 5.6, 11.6, 2.6, 76, 9), (-23, 5.0, 11.4, 2.6, 77, 9), (-19.5, 4.0, 11.2, 2.7, 80, 9), (-15, 2.6, 11.1, 2.9, 84, 10), (-10, 1.6, 11.1, 2.8, 87, 9), (-4, .8, 11.1, 2.5, 90, 8), (2, .3, 11.1, 2.3, 91, 7), (8, -.6, 11.1, 2.2, 94, 7), (13, -1.7, 11.2, 2.3, 98, 7.5), (18, -2.8, 11.3, 2.4, 102, 8), (23, -3.6, 11.4, 2.5, 104, 8.5), (26.6, -4.2, 11.5, 2.5, 105, 8.5)]:
        q = np.linspace(-2.2, 2.2, 9); z = float(np.mean(walk(x + q))); rows.append((s_at(x), x + dx * .62, lane(x) - back, z + up, yaw, tilt, float(x < -14)))          # 左边崖沿上立着几块石头，走到那儿剖开
    return np.array(rows, float)
EYES = _eyes(); FROM, TO = EYES[0, 0], EYES[-1, 0]


if __name__ == '__main__': print('路长', round(LONG, 1), '从', round(FROM, 1), '到', round(TO, 1), '石阶', len(STEPS)); print(np.round(EYES, 2)); print('桥面最低', round(float(walk(np.linspace(-15, 15, 99)).min()), 2), '最陡', round(float(np.degrees(np.arctan(np.abs(np.gradient(_P[:, 2], _P[:, 0])).max()))), 1))
