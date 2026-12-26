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
TOWER = (6.0, 330.0)          # 针塔：在豁口正当中，比所有山都高
BRIDGE = (16.6, 33.0, 22.2, 7.4)          # 风雨廊桥：左头、右头、多靠里、桥面多高。横在石阶尽头上
DOOR_LAMP = (5.55, 1.72, 2.06)          # 门边檐下那盏点着的油灯
def lane_z(y): return LANE_RISE / LANE_RUN * 1.02 * np.clip(np.asarray(y, float) - LANE[0, 1], 0, None)

# ---------- 镜头 ----------
def view(s):
    """人走到第 s 米，镜头在哪、焦距多少。平时画面高十米半；走到豁口前头慢慢拉远看景，过了再推回来。"""
    from kit import ss
    p = way(np.clip(np.asarray(s, float) + .9, 0, LONG)); q = way(s); e = np.stack([p[..., 0], p[..., 1] - 10.0, 1.42 + .75 * np.maximum(q[..., 2], 0)], -1); x = q[..., 0]; k = ss(9.5, 14.0, x) * (1 - ss(20.5, 25.5, x)); return e, F + (FAR_F - F) * k


# ---------- 光刀：两束冷光，边是利的 ----------
# 一束从街对面几栋屋的空当里低低地斜过来，打在左边两栋的墙上和石阶右手的坎上，一截亮、一截黑；一束从雨云的口子里落下来，砸在石阶脚下。
# to：往光那边看的方向；mask：东西上一点顺着光挪到某个面上，落在光里几成。
def _wall(P, D): s = (FRONT - P[..., 1]) / -D[1]; return P[..., 0] - s * D[0], P[..., 2] - s * D[2]          # 顺着光挪到墙面上
def _floor(P, D): return P[..., 0] - D[0] / D[2] * P[..., 2], P[..., 1] - D[1] / D[2] * P[..., 2]
def mask_front(P, D):
    x, z = _wall(P, D); g = x + .42 * z; hit = (g > -9.7) & (g < -4.7) | (g > 7.0) & (g < 12.6) & ~((g > 11.0) & (g < 11.42)); more = (g > 18.9) & (g < 23.2) & (z < 2.6) & (P[..., 0] > 16.5); return np.where(P[..., 0] < 13.2, hit, .62 * more) * ((z > -1.15) & (z < 6.6) & (P[..., 1] < 9.0)).astype(np.float32)
BEAM = (14.85, 1.02, -3.4, 6.9)          # 那一根光柱落在地上：正中、半宽、从多靠前到多靠里
SLIT = (16.62, .10, -2.2, 4.6)          # 旁边再漏下来细细一道
def mask_back(P, D):
    x, y = _floor(P, D); box = lambda q: (np.abs(x - q[0]) < q[1]) & (y > q[2]) & (y < q[3]); q = np.array([(a - D[0] / D[2] * z, b - D[1] / D[2] * z) for (a, b), z in zip(LANE, lane_z(LANE[:, 1]))]); m = np.interp(y, q[:, 1], q[:, 0]); up = (np.abs(x - m - .1) < np.interp(y, [6.9, 14], [.62, .42])) & (y > 7.15) & (y < 13.5); return np.maximum((box(BEAM) | box(SLIT)).astype(np.float32), .5 * up)
def unit_(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
D1, D2 = unit_((-.40, -.82, .36)), unit_((.40, .42, 1.0))
BLADES = [dict(to=D1, mask=lambda P: mask_front(P, D1), box=((-13.5, -8.0, -.2), (26.5, 10.0, 8.2)), col=(.70, .92, 1.20), power=3.1),
          dict(to=D2, mask=lambda P: mask_back(P, D2), box=((13.4, -4.2, -.2), (25.6, 21.0, 16.5)), col=(.72, .95, 1.15), power=17.0)]
SHEETS = (24, 140, 172, 2.10, 17.0)          # 光柱切成几片、每片图多宽多高（格）、管正中左右各几米、管到多高
