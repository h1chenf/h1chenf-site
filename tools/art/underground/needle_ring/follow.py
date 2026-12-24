"""镜头怎么跟着人走。人总往画面右边跑，镜头在环的外头、朝着湖和白针看，崖壁从背后看是空的，挡不住。
每隔半米给一个位置：脚踩哪、镜头在哪、朝哪看、湖上的雾多浓。"""
import numpy as np
import plan as p
from plan import A, unit
STEP = .5
FROM, TO, HOLD = 12.5, 113.0, 106.0          # 人从哪走到哪；过了 HOLD 镜头停住，人自己跑到右边那块大石头后头
# 走到第几米：镜头往哪个方向看（度，0 是 +X，90 是往图里头）、往下看几度、离人几米、画面中心比人的脚高多少
KEYS = np.array([(0, 78, 25, 10.2, 1.3), (8, 70, 25, 10.2, 1.3), (16, 30, 26, 10.4, 1.3), (26, 12, 27, 10.4, 1.3), (40, 12, 27, 10.4, 1.3), (50, 28, 26, 10.8, 1.4), (54.5, 45, 25, 11.5, 1.5), (56, 51, 24.6, 11.7, 1.55), (58, 58, 24, 12.0, 1.6), (64, 62, 24, 12.0, 1.6), (72, 50, 27, 10.4, 1.3), (84, 53, 27.5, 10.0, 1.3), (98, 62, 27.5, 10.0, 1.3), (112, 74, 27, 10.0, 1.3), (132, 82, 27, 10.0, 1.3)], float)

OPEN = ([0, 8, 58.5, 60.5], [0, 1, 1, 0])          # 走到第几米，挡在人前头的崖和平台上的拱门剖开几成：镜头从拱门里头穿出去了，再放回来


def shot(s):
    """人走到第 s 米时的镜头：(位置, 朝哪看)。"""
    from scipy.interpolate import PchipInterpolator
    s = np.minimum(s, HOLD - 2 + 2 * (1 - np.exp(-np.maximum(np.asarray(s, float) - HOLD + 2, 0) / 2)) * (np.asarray(s) > HOLD - 2)) if np.ndim(s) else s
    a, b, d, h = PchipInterpolator(KEYS[:, 0], KEYS[:, 1:])(s).T; a, b = np.radians(a), np.radians(b); v = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1); g = smooth(s); return g + np.multiply.outer(h, A(0, 0, 1)) - v * np.asarray(d)[..., None], v
def smooth(s):
    """镜头跟的不是一级级的台阶，是抹平了的坡；人在前头一点。"""
    s = np.asarray(s, float); return p.at(np.clip(s + .5, 0, p.LONG))
def table():
    import pack
    s = np.arange(FROM, TO + .01, STEP); foot = p.at(s); foot[:, 2] = p.ground(s); e, v = shot(s); return dict(step=STEP, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(e).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, **{n: np.interp(s, *OPEN).round(3).tolist() for n in ('cut', 'cut_gate')})
