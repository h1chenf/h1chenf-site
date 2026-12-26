"""裁缝戏台的镜头：就是用户那张概念图的镜头（正侧面、平着看、不转头），放到 3840×2160。人的大小和平时打架一样，一米七五占屏幕高的六分之一。
坐标：X 往右，Y 往台里，Z 朝上，米；人在 Y=0 这条线上打，台面是 Z=0。名字、用法和上一层的 cam.py 一样，cast.py 两边都能用。"""
import os, numpy as np
WORK = os.path.expanduser(os.environ.get('FIGHT_WORK', '~/work/fight')); TICK = '台'; W, H = 3840, 2160; K = H / 768; F = 1152 * K; EYE = np.array([0., -16., 1.055]); LEVEL = 569 * K          # 平着看出去在第几行


def view(P):
    """世界里的点 → 画面上的 (横, 竖, 离镜头多深)。"""
    q = np.asarray(P, float) - EYE; d = q[..., 1]; return np.stack([W / 2 + F * q[..., 0] / d, LEVEL - F * q[..., 2] / d, d], -1)
def rays(x, y):
    """画面上的点（可以是小数）→ 从镜头射出去的方向，长度 1。"""
    a, b = (np.asarray(x, np.float32) - W / 2) / F, (LEVEL - np.asarray(y, np.float32)) / F; D = np.stack([a, np.ones_like(a), b], -1).astype(np.float32); return D / np.linalg.norm(D, axis=-1, keepdims=True)
def pic(x, y):
    """他那张图（1344×768）上的一点 → 画面上哪儿。"""
    return W / 2 + (np.asarray(x, float) - 672) * K, np.asarray(y, float) * K
