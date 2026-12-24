"""针尖黑湖：镜头停在用户那张图上，只有一屏（用户 12-23 定的）。所以不搭模型，把他的图按远近拆成一层层立起来，水和倒影现算。
坐标和别的几间一样：X 右，Y 往图里头，Z 上，米。图是 2016×1152。"""
import os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('LAKE_WORK', os.path.expanduser('~/work/underground/针尖黑湖')); os.makedirs(WORK, exist_ok=True)
REF = os.environ.get('LAKE_REF', os.path.expanduser('~/work/needle/ref.png'))
W, H = 2016, 1152
F = 1200.0          # 焦距，图上的像素
HORIZON = 757.5          # 天边在第几行
TALL = 1.9          # 镜头离水多高
CAM = np.array([0.0, -11.11, TALL])
MARGIN = 72          # 左右各往外接几个像素：镜头往两边挪的时候露得出来
AXIS = (.05, 19.6)          # 白针立在哪
FAR_N = AXIS[1] - CAM[1]          # 白针离镜头多远
WALK = 9.3          # 人在 Y=0 这条线上走，左右各走到几米
SLIDE = 1.5          # 人走到头的时候镜头跟过去几米
SHORE = np.array([(-MARGIN, 803), (0, 800), (120, 796), (320, 792), (460, 785), (525, 781), (600, 778.5), (750, 776.5), (900, 775), (1008, 774.5), (1100, 775.5), (1280, 777.5), (1400, 780), (1500, 783), (1600, 785), (1700, 787.5), (1800, 790), (1900, 793), (W, 797), (W + MARGIN, 800)], float)          # 对岸的水边在图上第几行


def shore(u):
    """对岸离镜头多远（顺着镜头朝向算）：水是平的，水边在第几行就有多远。"""
    return F * TALL / (np.interp(u, SHORE[:, 0], SHORE[:, 1]) - HORIZON)


def at(u, v, d):
    """图上一点、离镜头 d 米 → 世界里在哪。"""
    u, v, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(d, float)); return np.stack([CAM[0] + (u - W / 2) * d / F, CAM[1] + d, CAM[2] + (HORIZON - v) * d / F], -1)


def eye(x):
    """人走到 x 的时候镜头在哪、朝哪看：跟过去一点，头也往白针那边偏一点。偏多了，画面两个上角会露出图外头。"""
    s = SLIDE * np.clip(x / WALK, -1, 1); a = .4 * (np.arctan2(AXIS[0] - s, FAR_N) - np.arctan2(AXIS[0], FAR_N)); return np.array([s, CAM[1], CAM[2]]), np.array([np.sin(a), np.cos(a), 0.0])
