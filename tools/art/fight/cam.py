"""这一格的镜头，照游戏里存出来的那份数来（dump.gd 存的 json），这里不另摆。
坐标跟着街那边：X 往右，Y 往画里头，Z 朝上，米。游戏里的 (x, y, z) 就是这里的 (x, -z, y)。"""
import json, math, os, numpy as np
WORK = os.path.expanduser(os.environ.get('FIGHT_WORK', '~/work/fight')); TICK = os.environ.get('FIGHT_TICK', '084')
SHOT = json.load(open(f'{WORK}/out/{TICK}.json')); C = SHOT['cam']
turn = lambda P: np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)          # 游戏里的点 → 这里的点
EYE = turn(np.array(C['eye'], float)); TILT = -C['tilt']; W, H = 3840, 2160; F = H / 2 / math.tan(math.radians(C['fov']) / 2)
c_, s_ = math.cos(TILT), math.sin(TILT)


def view(P):
    """世界里的点 → 画面上的 (横, 竖, 离镜头多深)，按 3840×2160 数。"""
    q = np.asarray(P, float) - EYE; d = q[..., 1] * c_ - q[..., 2] * s_; u = q[..., 1] * s_ + q[..., 2] * c_; return np.stack([W / 2 + F * q[..., 0] / d, H / 2 - F * u / d, d], -1)
def rays(x, y):
    """画面上的点（可以是小数）→ 从镜头射出去的方向，长度 1。"""
    a, b = (np.asarray(x, np.float32) - W / 2) / F, (H / 2 - np.asarray(y, np.float32)) / F; D = np.stack([a, c_ + b * s_, -s_ + b * c_], -1).astype(np.float32); return D / np.linalg.norm(D, axis=-1, keepdims=True)
def on(y0, x=None, y=None):
    """画面上每个点落在“离打斗那个面 y0 米远”的竖面上是哪儿：(横, 高)。画山、雾用。"""
    x = np.arange(W, dtype=np.float32) + .5 if x is None else x; y = np.arange(H, dtype=np.float32) + .5 if y is None else y; X, Y = np.meshgrid(x, y); D = rays(X, Y); k = (y0 - EYE[1]) / D[..., 1]; return (EYE[0] + D[..., 0] * k).astype(np.float32), (EYE[2] + D[..., 2] * k).astype(np.float32)
