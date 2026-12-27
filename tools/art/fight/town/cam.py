"""开局小镇的镜头：就是新工程平时跟着人的那个镜头（taper/camera/follow_cam.gd），人站在 X = 20 的廊桥上，放到 3840×2160。
坐标：X 往右，Y 往画里头，Z 朝上，米；人在 Y = 0 这条线上走。游戏里的 (x, y, z) 就是这里的 (x, -z, y)。名字、用法和上一层的 cam.py 一样。"""
import math, os, numpy as np
WORK = os.path.expanduser(os.environ.get('FIGHT_WORK', '~/work/town')); TICK = '镇'; W, H = 3840, 2160
HERO, FLOOR, VIEW, FOV, FOOT, TILT = 20.0, 1.35, 10.5, 20.0, .30, .055          # 人在哪、脚下多高；一屏竖着装下几米；脚站在从下往上几成
F = H / 2 / math.tan(math.radians(FOV) / 2); FAR = VIEW / 2 / math.tan(math.radians(FOV) / 2); c_, s_ = math.cos(TILT), math.sin(TILT); EYE = np.array([HERO, -c_ * FAR, FLOOR + VIEW * (.5 - FOOT) + s_ * FAR])


def view(P):
    """世界里的点 → 画面上的 (横, 竖, 离镜头多深)，按 3840×2160 数。"""
    q = np.asarray(P, float) - EYE; d = q[..., 1] * c_ - q[..., 2] * s_; u = q[..., 1] * s_ + q[..., 2] * c_; return np.stack([W / 2 + F * q[..., 0] / d, H / 2 - F * u / d, d], -1)
def rays(x, y):
    """画面上的点（可以是小数）→ 从镜头射出去的方向，长度 1。"""
    a, b = (np.asarray(x, np.float32) - W / 2) / F, (H / 2 - np.asarray(y, np.float32)) / F; D = np.stack([a, c_ + b * s_, -s_ + b * c_], -1).astype(np.float32); return D / np.linalg.norm(D, axis=-1, keepdims=True)
