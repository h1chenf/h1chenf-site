"""入火世界四处的尺寸和镜头，全从用户那四张图上量。
米为单位：X 向右，Y 往里，Z 向上。人走在 Y=0 这条线上，脚下 Z=0。镜头在 (0, −D, hc)，平视，地平线靠把画面上下挪来对。
f：画面宽 1344 时的焦距（像素）；yh：地平线在图上第几行；hc：镜头离地几米；sea：水面多高。f/D = 72 就是平时的大小：一屏 18.7 米，主角 126 像素高。"""
import os, numpy as np
from types import SimpleNamespace as NS
W = os.environ.get('FIRE_WORK', '/home/user/work/fire')
CAM = dict(
    桌=NS(f=1500., yh=256.5, hc=1.368, D=5.8, sea=0.0),           # 图二：灰里的球桌，走近了镜头推到这儿
    桌远=NS(f=1500., yh=500., hc=1.368, D=1500 / 72, sea=0.0),     # 刚进门，平时那么大
    路=NS(f=900., yh=370., hc=4.58, D=12.5, sea=-.80),            # 图三：海上长路，镜头顺着路往前走
    裂=NS(f=900., yh=437., hc=3.57, D=12.5, sea=0.0),             # 图四：烧着的裂地
    岸=NS(f=1100., yh=398., hc=4.20, D=1100 / 72, sea=-.12),      # 图五：白岸，隐藏 BOSS
)
def at(s, x, y, z=0.0):
    """图上第 (x, y) 个像素，落在高 z 的平面上是哪儿。"""
    c = CAM[s]; d = c.f * (c.hc - z) / (np.asarray(y, float) - c.yh); return np.stack([(np.asarray(x, float) - 672) / c.f * d, d - c.D, 0 * d + z], -1)
def deep(s, x, y, d):
    """图上第 (x, y) 个像素，离镜头 d 米远时是哪儿。"""
    c = CAM[s]; return np.stack([(np.asarray(x, float) - 672) / c.f * d, 0 * np.asarray(x, float) + d - c.D, c.hc - (np.asarray(y, float) - c.yh) / c.f * d], -1)
def px(s, P): c = CAM[s]; P = np.asarray(P, float); d = P[..., 1] + c.D; return np.stack([672 + c.f * P[..., 0] / d, c.yh - c.f * (P[..., 2] - c.hc) / d], -1)
