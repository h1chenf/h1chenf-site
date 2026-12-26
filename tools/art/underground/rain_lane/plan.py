"""村里一段雨巷：镜头、路、每样东西摆在哪。不照任何一张图，只用 ../style/ 那一套料子和光搭，看它立不立得住。
坐标：街面 Z=0，X 顺着街往右，Y 往图里头，单位米。人走在 Y=0 这条线上，镜头在十米外正侧面看，不转。
一路三段：①左边两栋挨着的楼，墙当背景；②两栋之间的豁口，石阶一级级往山上走，过一座风雨廊桥，远处是针塔；③上八级台阶，从一栋大吊脚楼底下穿过去，腿和腿之间是山沟里的雾。"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, os.path.join(HERE, '..'))
WORK = os.environ.get('LANE_WORK', os.path.expanduser('~/work/underground/雨巷')); os.makedirs(WORK, exist_ok=True)
A = lambda *a: np.array(a, float)
W, H, F, HORIZON = 1344, 768, 720.0, 470.0          # 和静海一个镜头：十米外，画面高十米半
FAR_F = 720.0 * 10.5 / 14          # 看景的时候拉远，画面高十四米

# ---------- 路 ----------
UP, STEP0, STEP1, STEPS = 1.36, 23.2, 26.4, 8          # 上街高多少；台阶从哪到哪，几级
def ground(x): return UP * np.clip((np.asarray(x, float) - STEP0) / (STEP1 - STEP0), 0, 1)
X0, X1 = -1.0, 38.0
def _way(): from kit import even; x = np.linspace(X0, X1, 400); return even(np.c_[x, 0 * x, ground(x)], .05)
_P, _S = _way(); LONG = _S[-1]
def way(s): return np.stack([np.interp(s, _S, _P[:, i]) for i in range(3)], -1)

# ---------- 东西摆在哪 ----------
H1, H2, H3 = (-12.6, -1.3), (.6, 13.0), (41.6, 53.0)          # 左边两栋、右头一栋：从哪到哪
FRONT = 3.0          # 左边两栋的墙脚线
LANE = np.array([(16.3, 3.4), (16.9, 7.0), (18.3, 11.5), (20.0, 16.0), (21.4, 20.5)])          # 豁口里那条石阶的中线
LANE_RISE, LANE_RUN = .185, .43
BIG = (21.9, 40.6, -.7, 8.8)          # 大吊脚楼：左右、前沿（挑到路上头）、后沿
BIG_UNDER = 3.15          # 楼板底离上街多高
TOWER = (88.0, 330.0)          # 针塔
def lane_z(y): return LANE_RISE / LANE_RUN * 1.02 * np.clip(np.asarray(y, float) - LANE[0, 1], 0, None)

# ---------- 镜头 ----------
def view(s):
    """人走到第 s 米，镜头在哪、焦距多少。平时画面高十米半；走到豁口前头慢慢拉远看景，过了再推回来。"""
    from kit import ss
    p = way(np.clip(np.asarray(s, float) + .9, 0, LONG)); q = way(s); e = np.stack([p[..., 0], p[..., 1] - 10.0, 1.42 + .75 * np.maximum(q[..., 2], 0)], -1); x = q[..., 0]; k = ss(9.5, 14.0, x) * (1 - ss(20.5, 25.5, x)); return e, F + (FAR_F - F) * k


# ---------- 光刀：两束冷光，边是利的 ----------
# 一束从街对面的屋顶上头斜着照过来，打在左边两栋的墙根；一束从豁口后上方落下来，顺着石阶一路铺下来。
# to：往光那边看的方向；mask：东西上一点顺着光挪到某个面上，落在不在这块光里（1 在里头）。
def _roofs(x):
    """街对面那排屋脊的影子，落在墙根上有多高。"""
    out = np.full(np.shape(x), .10)
    for a, b, top in ((-13, -5.6, .55), (-3.2, 3.6, 3.4), (3.6, 6.4, .62), (8.6, 14.5, .34)): u = (np.asarray(x) - (a + b) / 2) / ((b - a) / 2); out = np.maximum(out, np.where(np.abs(u) < 1, top * (.72 + .28 * np.abs(u) ** 3), 0))
    return out
def _wall(P, D): s = (FRONT - P[..., 1]) / -D[1]; return P[..., 0] - s * D[0], P[..., 2] - s * D[2]          # 顺着光挪到墙面上
def _floor(P, D): return P[..., 0] - D[0] / D[2] * P[..., 2], P[..., 1] - D[1] / D[2] * P[..., 2]
def mask_front(P, D):
    x, z = _wall(P, D); g = x + .55 * z; hit = ((x > -9.4) & (g < -4.6)) | ((g > 6.9) & (g < 12.3)) | (x > 13.2) & (g < 13.9); return hit & (z > _roofs(x)) & (z < 6.0) & (P[..., 1] < 9.0) & (P[..., 0] < 14.0)
def mask_back(P, D):
    x, y = _floor(P, D); q = np.array([(a - D[0] / D[2] * z, b - D[1] / D[2] * z) for (a, b), z in zip(LANE, lane_z(LANE[:, 1]))]); m = np.interp(y, np.r_[-6, q[:, 1]], np.r_[q[0, 0] - .5, q[:, 0]]); w = np.interp(y, [-3.2, 1.0, 8.0, 14.0], [1.05, .95, .80, .55]); return (np.abs(x - m) < w) & (y > -3.3) & (y < 14.0)
def unit_(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
D1, D2 = unit_((-.42, -.72, .55)), unit_((.40, .42, 1.0))
BLADES = [dict(to=D1, mask=lambda P: mask_front(P, D1), box=((-13.5, -8.0, -.2), (14.5, 10.0, 11.0)), col=(.80, .93, 1.10), power=2.2),
          dict(to=D2, mask=lambda P: mask_back(P, D2), box=((12.0, -4.5, -.2), (25.0, 22.0, 13.0)), col=(.84, .95, 1.08), power=5.2)]
