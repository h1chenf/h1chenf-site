"""云上风廊：尺寸表和镜头。布局照旧的那版（用户 12-23 选的“整张图走一遍”），造型和光重做。
镜头照用户那张 1344×768 的图反推：栏杆和石台的线收在第 535 行，圆台那条轴往上收在第 -2920 行，
所以焦距 706 像素、往上仰 12 度、离地 1.65 米；人走的线（Y=0）上每米 72 像素，和前几间一样大。
塔墙是一张往外翻的大灯罩：每根肋的脚按图上落地的位置定，往外飘多少照图上那条斜线解出来。
单位米。X 向右（云海那边），Y 往廊子深处，Z 向上，石台的地面是 0。"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import kit as k
from kit import ss, unit
from sdfkit import curve
from scipy.interpolate import CubicSpline, PchipInterpolator, RectBivariateSpline
WORK = os.environ.get('WIND_WORK', os.path.expanduser('~/work/wind')); REF = os.environ.get('WIND_REF', f'{WORK}/ref.png')
A = lambda *a: np.array(a, float)

# ---------- 镜头 ----------
W, H = 1344, 768
HORIZON, VERTICAL, FEET, PPM = 535, -2920, 656.5, 72          # 平视线、竖线的灭点、主角脚底各在第几行，人那条线上每米多少像素
F = math.sqrt((HORIZON - H / 2) * (H / 2 - VERTICAL)); PITCH = math.atan((HORIZON - H / 2) / F)
_z, _u = F / PPM, (FEET - H / 2) / PPM; CAM = A(0, -(_z * math.cos(PITCH) + _u * math.sin(PITCH)), _u * math.cos(PITCH) - _z * math.sin(PITCH))
FWD, UP3, UP = A(0, math.cos(PITCH), math.sin(PITCH)), A(0, -math.sin(PITCH), math.cos(PITCH)), A(0, 0, 1)
SUN = unit(A(-.62, .42, .95))          # 太阳在哪边：灯罩后头，左上方。穿过花窗落到石台上


def px(p): d = np.asarray(p, float) - CAM; z = d @ FWD; return np.stack([W / 2 + F * d[..., 0] / z, H / 2 - F * (d @ UP3) / z], -1)          # 世界里的点 → 图上的像素
def ray(u, v): return FWD + A(1, 0, 0) * (u - W / 2) / F + UP3 * (H / 2 - v) / F
def on(u, v, x=None, y=None, z=None): d = ray(u, v); t = (x - CAM[0]) / d[0] if x is not None else (y - CAM[1]) / d[1] if y is not None else (z - CAM[2]) / d[2]; return CAM + d * t          # 图上的像素落在 x= 或 y= 或 z= 那个面上是哪一点


# ---------- 塔墙：一张往外翻的灯罩 ----------
# 每根肋：脚在哪 (X, Y)、墙头多高
RIB = [((-14.9, -12.0), 35), ((-15.3, -5.0), 35), ((-16.4, 2.2), 35.5), ((-18.1, 9.0), 36), ((-17.8, 15.6), 37), ((-14.7, 23.2), 39), ((-10.3, 30.6), 41), ((-5.4, 37.0), 43), ((-.1, 42.5), 45.5), ((4.8, 47.0), 48.5), ((8.6, 51.2), 52), ((10.9, 56.2), 56), ((10.6, 62.2), 52), ((7.6, 67.6), 46)]
FOOT = np.array([r[0] for r in RIB], float); NR = len(RIB); TOPZ = np.array([r[1] for r in RIB], float); _ft = CubicSpline(np.arange(NR), FOOT); _top = PchipInterpolator(np.arange(NR), TOPZ)
KNOT = np.array([0, 6, 12, 18, 24, 32, 40, 48, 58], float)
# 往外飘多少（米），一行一根肋，列是 KNOT 那几个高度
FLARE = np.array([[0, .35, .95, 1.75, 2.65, 4.0, 5.4, 6.8, 8.6], [0, .35, .95, 1.75, 2.65, 4.0, 5.4, 6.8, 8.6], [0, .45, 1.10, 1.85, 2.75, 4.0, 5.4, 6.8, 8.6], [0, .30, 1.15, 1.95, 2.80, 4.0, 5.4, 6.8, 8.6], [0, .45, 1.35, 2.25, 3.05, 4.1, 5.3, 6.6, 8.4], [0, .50, 1.05, 1.75, 2.45, 3.45, 4.6, 5.9, 7.8], [0, .30, .65, 1.05, 1.50, 2.25, 3.2, 4.6, 6.8],
                  [0, .45, 1.05, 1.70, 2.45, 3.70, 5.0, 6.6, 8.8], [0, .55, 1.20, 1.98, 2.85, 3.95, 5.6, 7.7, 10.6], [0, .75, 1.65, 2.65, 3.70, 5.30, 8.26, 11.0, 14.6], [0, .75, 1.65, 2.75, 3.95, 5.60, 8.3, 11.5, 15.6], [0, .95, 2.05, 3.35, 4.90, 7.30, 11.2, 15.3, 19.6], [0, .75, 1.60, 2.60, 3.80, 5.60, 7.8, 10.2, 13.0], [0, .50, 1.10, 1.80, 2.60, 3.80, 5.2, 6.8, 8.8]])
_fl = RectBivariateSpline(np.arange(NR), KNOT, FLARE, kx=3, ky=3); PROUD = .30          # 肋的中线比墙面靠外多少


def foot(s): return _ft(np.clip(s, 0, NR - 1))
def out(s): d = _ft(np.clip(s, 0, NR - 1), 1); n = np.stack([d[..., 1], -d[..., 0]], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)          # 这一处墙面朝外的方向（水平）
def top(s): return _top(np.clip(s, 0, NR - 1))
def wide(i): return float(np.linalg.norm(FOOT[i + 1] - FOOT[i]))          # 第 i 间有多宽
def wall(s, z, o=0.0):
    """灯罩面上的点：沿墙第 s 根肋（可以是小数）、高 z、再往外 o 米。"""
    s, z, o = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float), np.asarray(o, float)); sh = s.shape; s, z, o = s.ravel(), z.ravel(), o.ravel(); a = _fl.ev(np.clip(s, 0, NR - 1), np.clip(z, 0, KNOT[-1])) + np.maximum(z - KNOT[-1], 0) * .45; a = np.where(z < 0, z * .02, a); b = .35 * np.sin(np.pi * (s % 1)) ** 2 * ss(3, 14, z); f, n = foot(s), out(s); return np.c_[f + n * (a - b + o)[:, None], z].reshape(*sh, 3)          # 两根肋之间轻轻鼓进去一点，像灯罩的布
def facing(s, z): e = .05; T = unit(wall(s, np.asarray(z) + e) - wall(s, np.asarray(z) - e)); S = unit(wall(np.asarray(s) + .02, z) - wall(np.asarray(s) - .02, z)); return unit(np.cross(S, T)), T, S          # 灯罩面在这一处朝外的法线、往上的方向、顺着墙的方向


# ---------- 石台 ----------
RAIL = curve(np.array([(1.9, -15.5), (1.3, -10.5), (.85, -4.8), (.70, .8), (.40, 6.4), (-.5, 12.5), (-1.5, 19.2), (-2.65, 25.8), (-3.3, 28.4)]), 160)          # 临空那一边栏杆的中线
STEP_X, STEP_H, STEP_D, STEP_N = -10.8, .34, .62, 4          # 左边台阶最下面一级的沿；一级多高、多深、几级（图上三级露着，第四级埋在蜡里）
DADO, SILL, RAIL_H = STEP_H * STEP_N, 3.5, .95          # 墙脚的石座多高；格栅从这里起，底下是矮墙；栏杆多高
EDGE = np.vstack([[(STEP_X, -17.5), (STEP_X, -9), (STEP_X, 0), (STEP_X, 7.2)], [(-11.15, 8.2), (-12.2, 9.4)], [tuple(foot(s) + out(s) * o) for s, o in ((3.75, 3.6), (4.2, 3.1), (4.6, 2.75), (5, 2.6), (5.5, 2.5), (6, 2.5), (6.5, 2.45), (7, 2.4), (7.5, 2.3), (7.95, 2.1))]])          # 台阶最下面一级的沿：直着过来，在第二堆蜡后头折回去，再贴着墙脚走到尽头

# ---------- 往上走的路 ----------
FLIGHT1 = np.array([(-5.6, 30.2, 0), (-4.3, 30.9, .20), (-2.8, 30.6, .50), (-1.6, 29.0, .90), (-.75, 26.2, 1.33), (.15, 23.2, 1.85), (1.15, 19.8, 2.52), (2.10, 16.8, 3.14), (2.50, 14.8, 3.6)]); WIDE1 = (2.2, 1.8)          # 第一段：从石台尽头往右绕过栏杆的头，悬在外头往回走
LAND_Z = 3.6; LAND = np.array([(1.40, 15.05), (1.65, 13.2), (2.9, 12.1), (4.9, 12.1), (5.95, 13.3), (5.75, 15.05)])          # 转角的小台
FLIGHT2 = np.array([(4.70, 14.8, 3.6), (5.25, 18.5, 5.55), (6.40, 22.8, 7.75), (7.15, 25.1, 9.0)]); WIDE2 = (1.75, 1.40)          # 第二段：掉头往上
DECK_Z = 9.0; DECK = np.array([(6.3, 25.0), (8.0, 24.6), (10.6, 24.1), (13.6, 27.6), (16.0, 31.2), (15.2, 32.8), (10.6, 33.6), (7.0, 29.6)])          # 小露台
RING, RING_R, RING_IN = A(25.97, 35.6, 14.6), 6.94, 2.5          # 吊着的圆台：中心、外径、当中的洞
HUB, HUB_R, TAIL, TAIL_R = A(23.4, 35.6, 38.5), 1.55, A(23.5, 35.6, -8.9), 1.45          # 吊它的那顶冠；底下收线的那顶冠
BRIDGE = np.array([(12.95, 32.85, 9.0), (14.6, 34.2, 10.55), (16.9, 35.1, 12.8), (18.98, 35.4, 14.6)]); WIDE3 = 1.7          # 小露台到圆台的窄桥
PIER, PIER_R, PIER_TOP = A(7.8, 25.4), 3.35, .4          # 小露台底下那个墩子
PIER2, PIER2_R, PIER2_TOP = A(11.4, 26.6), 2.3, -4.4          # 再低一层的小墩，上头有个小圆栏
ROUTE = [('石台', [(-3.6, -11.0, 0), (-3.9, 0, 0), (-4.9, 7, 0), (-6.6, 13, 0), (-7.6, 19, 0), (-7.4, 24, 0), (-6.7, 27.5, 0), (-6.35, 29.3, 0), (-5.6, 30.2, 0)]), ('长阶', FLIGHT1), ('转角', [FLIGHT1[-1], (2.9, 13.5, 3.6), (4.2, 13.5, 3.6), FLIGHT2[0]]), ('陡阶', FLIGHT2), ('小露台', [FLIGHT2[-1], (9.4, 28.8, 9.0), BRIDGE[0]]), ('窄桥', BRIDGE), ('圆台', [BRIDGE[-1], (20.7, 35.9, 14.6), (21.9, 37.95, 14.6), (23.27, 39.45, 14.6), (25.15, 40.23, 14.6)])]          # 人从头走到尾


def resample(P, step): P = np.asarray(P, float); out_ = [a + (b - a) * (np.arange(n) / n)[:, None] for a, b in zip(P[:-1], P[1:]) for n in [max(1, int(round(np.linalg.norm(b - a) / step)))]]; return np.vstack(out_ + [P[-1:]])
def route(step=.25):
    """(点, 走到第几段)，每隔 step 米一个。"""
    P, I = [], []
    for i, (_, L) in enumerate(ROUTE): C = resample(curve(np.asarray(L, float), 120), step); P.append(C); I += [i] * len(C)
    return np.vstack(P), np.array(I)
def rail_x(y): o = np.argsort(RAIL[:, 1]); return np.interp(y, RAIL[o, 1], RAIL[o, 0])


# ---------- 镜头怎么跟着人走 ----------
# 走到哪一段的几成：(镜头在人的哪边, 看出去的方向)。一米 72 像素左右；路拐弯的时候镜头绕着人转过去，人一直往屏幕右边跑
SHOTS = [('石台', 0.0, (9.8, 1.2, 2.5), (-1, .03, .13)), ('石台', .30, (9.8, .8, 2.5), (-1, .06, .13)), ('石台', .43, (8.2, -1.6, 2.6), (-1, .27, .09)), ('石台', .58, (5.9, -4.2, 2.6), (-.76, .66, .05)), ('石台', .72, (5.2, -5.6, 2.8), (-.62, .80, .03)), ('石台', .84, (3.7, -6.8, 3.0), (-.42, .90, .0)), ('石台', .97, (.6, -7.8, 3.6), (-.02, 1, -.06)),
         ('长阶', .15, (-4.6, -7.0, 4.6), (.52, .86, -.14)), ('长阶', .30, (-7.6, -4.2, 5.2), (.88, .48, -.19)), ('长阶', .46, (-9.0, -1.0, 5.6), (1, .10, -.22)), ('长阶', .74, (-9.0, -1.0, 5.6), (1, .10, -.22)), ('长阶', .96, (-7.4, -5.6, 5.7), (.80, .60, -.22)),
         ('转角', .5, (-1.4, -9.3, 5.7), (.12, 1, -.25)), ('陡阶', .08, (5.4, -7.2, 5.8), (-.64, .77, -.25)), ('陡阶', .34, (8.6, -1.8, 6.0), (-1, .18, -.25)), ('陡阶', .80, (8.6, .6, 6.2), (-1, .02, -.27)), ('小露台', .5, (8.4, -3.4, 5.4), (-1, .34, -.20)),
         ('窄桥', .10, (1.0, -7.6, 7.4), (-.165, 1, -.42)), ('窄桥', .85, (1.5, -7.6, 7.8), (-.22, 1, -.45)), ('圆台', .40, (5.4, -5.8, 4.0), (-.62, .78, -.15)), ('圆台', 1.0, (4.8, -7.2, 3.2), (-.52, .86, -.08))]
OPEN = (8.0, 17.0)          # 走到第几米离开开头那个镜头、第几米跟上


def path(step=.5):
    """(人的脚, 镜头, 看出去的方向, 第几段)，沿路每隔 step 米一个。开头停在概念图那个角度，人跑进画面以后再跟上去。"""
    C, I = route(step); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; e = np.linspace(0, q[-1], round(q[-1] / step) + 1); I = I[np.minimum(np.searchsorted(q, e), len(I) - 1)]; C = np.stack([np.interp(e, q, C[:, i]) for i in range(3)], -1); q = e; names = [n for n, _ in ROUTE]; span = {n: (q[I == i].min(), q[I == i].max()) for i, n in enumerate(names)}; at = np.array([span[n][0] + t * (span[n][1] - span[n][0]) for n, t, _, _ in SHOTS]); D = np.array([d for _, _, d, _ in SHOTS], float); L = np.array([unit(A(*l)) for _, _, _, l in SHOTS])
    f = np.linspace(-6, 6, 25); w = np.exp(-(f / 2.6) ** 2 / 2); w /= w.sum(); smooth = lambda T: sum(w_ * np.stack([np.interp(q + s, at, T[:, i]) for i in range(3)], -1) for s, w_ in zip(f, w))          # 前后六米抹匀：镜头转弯不顿
    h = np.stack([np.interp(q + s, q, C[:, 2]) for s in np.linspace(-1.2, 1.2, 9)]).mean(0); low = np.c_[C[:, :2], h]; t = ss(*OPEN, q)[:, None]; return C, CAM * (1 - t) + (low + smooth(D)) * t, unit(FWD * (1 - t) + unit(smooth(L)) * t), I


if __name__ == '__main__': print(f'焦距 {F:.0f} 像素，仰 {math.degrees(PITCH):.1f} 度，镜头 {CAM.round(2)}'); print('肋距', [round(wide(i), 1) for i in range(NR - 1)]); C, E, L, I = path(); print('全长', len(C) * .5, '米')
