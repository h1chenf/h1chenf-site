"""云上风廊：尺寸表和镜头。
照用户 12-23 发来的那张 1344×768 的图反推：栏杆和石台的线收在第 535 行，圆台那条轴往上收在第 -2920 行，
所以镜头焦距 706 像素、往上仰 12 度、离地 1.65 米；人走的线（Y=0）上每米 72 像素，和前几间场地一样大。
塔墙是一张往外翻的大灯罩：每根肋的脚按图上落地的位置定，往外飘多少按图上那条斜线一点点解出来，所以主镜头里和图对得上，换个角度看也还是一张完整的曲面。
单位米。X 向右（云海那边），Y 往廊子深处，Z 向上，石台的地面是 0。
用法：plan.py                 把主要尺寸印出来
      plan.py 描 输出.jpg      把尺寸表画成线，叠在概念图上，看对不对得上（概念图放在 WORK/ref.png）"""
import math, os, sys, numpy as np
os.environ.setdefault('STAGE_WORK', '/home/user/work/wind')
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('tailor_stage', 'organ_hall', 'keyhole_gate'): sys.path.append(os.path.join(HERE, '..', d))      # kit、shade 用裁缝戏台的，carve 用管风琴大殿的，flow（倒蜡）用钥匙孔巨门的
import kit as k
from kit import A, unit, curve, ss
from scipy.interpolate import CubicSpline, PchipInterpolator, RectBivariateSpline

# ---------- 镜头 ----------
W, H = 1344, 768
HORIZON, VERTICAL, FEET, PPM = 535, -2920, 656.5, 72        # 平视线、竖线的灭点、主角脚底各在第几行，人那条线上每米多少像素
F = math.sqrt((HORIZON - H / 2) * (H / 2 - VERTICAL))
PITCH = math.atan((HORIZON - H / 2) / F)
_z, _u = F / PPM, (FEET - H / 2) / PPM
CAM = A(0, -(_z * math.cos(PITCH) + _u * math.sin(PITCH)), _u * math.cos(PITCH) - _z * math.sin(PITCH))
FWD, UP3, UP = A(0, math.cos(PITCH), math.sin(PITCH)), A(0, -math.sin(PITCH), math.cos(PITCH)), A(0, 0, 1)


def px(p):
    """世界里的点 → 图上的像素。"""
    d = np.asarray(p, float) - CAM; z = d @ FWD; return np.stack([W / 2 + F * d[..., 0] / z, H / 2 - F * (d @ UP3) / z], -1)


def depth(p): return (np.asarray(p, float) - CAM) @ FWD
def ray(u, v): return FWD + A(1, 0, 0) * (u - W / 2) / F + UP3 * (H / 2 - v) / F


def on(u, v, x=None, y=None, z=None):
    """图上的像素落在 x= 或 y= 或 z= 那个面上是哪一点。"""
    d = ray(u, v); t = (x - CAM[0]) / d[0] if x is not None else (y - CAM[1]) / d[1] if y is not None else (z - CAM[2]) / d[2]; return CAM + d * t


# ---------- 塔墙：一张往外翻的灯罩 ----------
# 每根肋：脚在哪 (X, Y)、墙头多高、图上量到的中线 [(列, 行)...]。前两根和后三根主镜头里看不见，是横着走的时候、从圆台回头看的时候用的
RIB = [((-14.9, -12.0), 35, None), ((-15.3, -5.0), 35, None), ((-16.4, 2.2), 35.5, None),
       ((-18.1, 9.0), 36, [(8, 384), (52, 290), (95, 192), (155, 0)]), ((-17.8, 15.6), 37, [(205, 384), (230, 290), (258, 192), (310, 0)]), ((-14.7, 23.2), 39, [(388, 384), (402, 290), (417, 192), (450, 0)]),
       ((-10.3, 30.6), 41, [(508, 357), (515, 270), (524, 178), (545, 0)]), ((-5.4, 37.0), 43, [(607, 357), (612, 290), (620, 223), (640, 60)]), ((-.1, 42.5), 45.5, [(689, 314), (697, 230), (703, 150), (716, 60)]),
       ((4.8, 47.0), 48.5, [(755, 314), (763, 245), (771, 178), (800, 60)]), ((8.6, 51.2), 52, [(799, 321), (814, 214), (840, 107), (875, 0)]), ((10.9, 56.2), 56, [(829, 321), (857, 214), (914, 96), (954, 0)]),
       ((10.6, 62.2), 52, None), ((7.6, 67.6), 46, None)]
FOOT = np.array([r[0] for r in RIB], float); NR = len(RIB); TOPZ = np.array([r[1] for r in RIB], float)
_ft = CubicSpline(np.arange(NR), FOOT); _top = PchipInterpolator(np.arange(NR), TOPZ)
KNOT = np.array([0, 6, 12, 18, 24, 32, 40, 48, 58], float)
# 往外飘多少（米），一行一根肋，列是 KNOT 那几个高度。由 solve() 从图上解出来再抹匀
FLARE = np.array([[0, .35, .95, 1.75, 2.65, 4.0, 5.4, 6.8, 8.6], [0, .35, .95, 1.75, 2.65, 4.0, 5.4, 6.8, 8.6], [0, .45, 1.10, 1.85, 2.75, 4.0, 5.4, 6.8, 8.6],
                  [0, .30, 1.15, 1.95, 2.80, 4.0, 5.4, 6.8, 8.6], [0, .45, 1.35, 2.25, 3.05, 4.1, 5.3, 6.6, 8.4], [0, .50, 1.05, 1.75, 2.45, 3.45, 4.6, 5.9, 7.8],
                  [0, .30, .65, 1.05, 1.50, 2.25, 3.2, 4.6, 6.8], [0, .45, 1.05, 1.70, 2.45, 3.70, 5.0, 6.6, 8.8], [0, .55, 1.20, 1.98, 2.85, 3.95, 5.6, 7.7, 10.6],
                  [0, .75, 1.65, 2.65, 3.70, 5.30, 8.26, 11.0, 14.6], [0, .75, 1.65, 2.75, 3.95, 5.60, 8.3, 11.5, 15.6], [0, .95, 2.05, 3.35, 4.90, 7.30, 11.2, 15.3, 19.6],
                  [0, .75, 1.60, 2.60, 3.80, 5.60, 7.8, 10.2, 13.0], [0, .50, 1.10, 1.80, 2.60, 3.80, 5.2, 6.8, 8.8]])
_fl = RectBivariateSpline(np.arange(NR), KNOT, FLARE, kx=3, ky=3)
PROUD = .30                                    # 肋的中线比墙面靠外多少


def foot(s): return _ft(np.clip(s, 0, NR - 1))
def out(s):
    """这一处墙面朝外的方向（水平）。"""
    d = _ft(np.clip(s, 0, NR - 1), 1); n = np.stack([d[..., 1], -d[..., 0]], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def top(s): return _top(np.clip(s, 0, NR - 1))


def wall(s, z, o=0.0):
    """灯罩面上的点：沿墙第 s 根肋（可以是小数）、高 z、再往外 o 米。"""
    s, z, o = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float), np.asarray(o, float)); sh = s.shape; s, z, o = s.ravel(), z.ravel(), o.ravel()
    a = _fl.ev(np.clip(s, 0, NR - 1), np.clip(z, 0, KNOT[-1])) + np.maximum(z - KNOT[-1], 0) * .45; a = np.where(z < 0, z * .02, a); b = .35 * np.sin(np.pi * (s % 1)) ** 2 * ss(3, 14, z)      # 两根肋之间轻轻鼓进去一点，像灯罩的布
    f, n = foot(s), out(s); P = np.c_[f + n * (a - b + o)[:, None], z]; return P.reshape(*sh, 3)


def facing(s, z):
    """灯罩面在这一处的朝向（朝外的法线）和往上的方向。"""
    e = .05; T = unit(wall(s, np.asarray(z) + e) - wall(s, np.asarray(z) - e)); S = unit(wall(np.asarray(s) + .02, z) - wall(np.asarray(s) - .02, z)); return unit(np.cross(S, T)), T


# ---------- 石台 ----------
RAIL = curve(np.array([(1.9, -15.5), (1.3, -10.5), (.85, -4.8), (.70, .8), (.40, 6.4), (-.5, 12.5), (-1.5, 19.2), (-2.65, 25.8), (-3.3, 28.4)]), 160)      # 临空那一边栏杆的中线
STEP_X = -10.8                                 # 左边台阶最下面一级的沿
STEP_H, STEP_D, STEP_N = .34, .62, 4           # 一级多高、多深、几级（图上三级露着，第四级埋在蜡里）
DADO = STEP_H * STEP_N                         # 墙脚的石座多高
SILL = 3.5                                     # 格栅从这里起，底下是矮墙
RAIL_H = .95                                  # 栏杆多高

# ---------- 往上走的路 ----------
FLIGHT1 = np.array([(-5.6, 30.2, 0), (-4.3, 30.9, .20), (-2.8, 30.6, .50), (-1.6, 29.0, .90), (-.75, 26.2, 1.33), (.15, 23.2, 1.85), (1.15, 19.8, 2.52), (2.10, 16.8, 3.14), (2.50, 14.8, 3.6)])      # 第一段：从石台尽头往右绕过栏杆的头，悬在外头往回走
WIDE1 = (2.2, 1.8)
LAND_Z = 3.6; LAND = np.array([(1.40, 15.05), (1.65, 13.2), (2.9, 12.1), (4.9, 12.1), (5.95, 13.3), (5.75, 15.05)])                          # 转角的小台：左半边接第一段，右半边接第二段
FLIGHT2 = np.array([(4.70, 14.8, 3.6), (5.25, 18.5, 5.55), (6.40, 22.8, 7.75), (7.15, 25.1, 9.0)]); WIDE2 = (1.75, 1.40)                                # 第二段：掉头往上
DECK_Z = 9.0; DECK = np.array([(6.3, 25.0), (8.0, 24.6), (10.6, 24.1), (13.6, 27.6), (16.0, 31.2), (15.2, 32.8), (10.6, 33.6), (7.0, 29.6)])                # 小露台
RING = A(25.97, 35.6, 14.6); RING_R = 6.94; RING_IN = 2.5                                                                       # 吊着的圆台：中心、外径、当中的洞
HUB = A(23.4, 35.6, 38.5); HUB_R = 1.55                                                                                        # 吊它的那顶冠
TAIL = A(23.5, 35.6, -8.9); TAIL_R = 1.45                                                                                       # 底下收线的那顶冠
BRIDGE = np.array([(12.95, 32.85, 9.0), (14.6, 34.2, 10.55), (16.9, 35.1, 12.8), (18.98, 35.4, 14.6)]); WIDE3 = 1.7                         # 小露台到圆台的窄桥
PIER = A(7.8, 25.4); PIER_R = 3.35; PIER_TOP = .4                                                                               # 小露台底下那个墩子
PIER2 = A(11.4, 26.6); PIER2_R = 2.3; PIER2_TOP = -4.4                                                                           # 再低一层的小墩，上头有个小圆栏


# 人从头走到尾：一段一段的中线（最后一段停在圆台的断口边上）
ROUTE = [('石台', [(-3.6, -11.0, 0), (-3.9, 0, 0), (-4.9, 7, 0), (-6.6, 13, 0), (-7.6, 19, 0), (-7.4, 24, 0), (-6.7, 27.5, 0), (-6.35, 29.3, 0), (-5.6, 30.2, 0)]), ('长阶', FLIGHT1), ('转角', [FLIGHT1[-1], (2.9, 13.5, 3.6), (4.2, 13.5, 3.6), FLIGHT2[0]]), ('陡阶', FLIGHT2), ('小露台', [FLIGHT2[-1], (9.4, 28.8, 9.0), BRIDGE[0]]), ('窄桥', BRIDGE), ('圆台', [BRIDGE[-1], (20.7, 35.9, 14.6), (21.9, 37.95, 14.6), (23.27, 39.45, 14.6), (25.15, 40.23, 14.6)])]


def route(step=.25):
    """(点, 走到第几段)，每隔 step 米一个。"""
    P, I = [], []
    for i, (_, L) in enumerate(ROUTE): C = k.resample(k.curve(np.asarray(L, float), 120), step, False); P.append(C); I += [i] * len(C)
    return np.vstack(P), np.array(I)


def rail_x(y): o = np.argsort(RAIL[:, 1]); return np.interp(y, RAIL[o, 1], RAIL[o, 0])


def solve():
    """从图上那几条斜线，解每根肋在各个高度往外飘多少。印出来，抹匀以后填进 FLARE。"""
    for i, (f, _, L) in enumerate(RIB):
        if L is None: continue
        n = out(i); o = []
        for u, v in L: d = ray(u, v); t, a = np.linalg.solve(np.array([[d[0], -n[0]], [d[1], -n[1]]]), A(*f) - CAM[:2]); z = CAM[2] + t * d[2]; o.append(f'高 {z:4.1f} 飘 {a - PROUD:5.2f}（表里 {float(_fl.ev(i, min(z, KNOT[-1]))):5.2f}）')
        print(i, ' '.join(o))


if __name__ == '__main__':
    print(f'焦距 {F:.0f} 像素，仰 {math.degrees(PITCH):.1f} 度，镜头 {CAM.round(2)}；主角脚 第 {px(A(0, 0, 0))[1]:.0f} 行，头顶 第 {px(A(0, 0, 1.75))[1]:.0f} 行')
    print('肋距', np.linalg.norm(np.diff(FOOT, axis=0), axis=1).round(1)); solve()
    if sys.argv[1:2] == ['描']:
        from PIL import Image, ImageDraw
        a = np.asarray(Image.open(f'{k.WORK}/ref.png').convert('RGB')).astype(np.float32) / 255; im = Image.fromarray((255 * a ** 2.4).astype(np.uint8)).resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(im)
        def line(P, c, w=2):
            P = np.asarray(P, float); U = px(P) * 2; Z = depth(P); [d.line([*U[i], *U[i + 1]], fill=c, width=w) for i in range(len(P) - 1) if Z[i] > .5 and Z[i + 1] > .5]
        red, blue, green, gold, pink = (220, 40, 40), (40, 80, 230), (0, 140, 60), (200, 120, 0), (200, 0, 160); up = lambda P, z: np.c_[np.asarray(P)[:, :2], np.full(len(P), z)]; close = lambda P: np.vstack([P, P[:1]])
        for i in range(NR): z = np.linspace(DADO, top(i), 40); line(wall(i, z, PROUD), blue, 3); [line(wall(i + e, z, PROUD), blue, 1) for e in (-.14, .14)]
        for z in (DADO, SILL, 17): line(wall(np.linspace(0, NR - 1, 200), z), blue, 1)
        line(wall(np.linspace(0, NR - 1, 200), top(np.linspace(0, NR - 1, 200))), blue, 1); line(up(RAIL, 0), red, 3); line(up(RAIL, RAIL_H), red, 3)
        for i in range(STEP_N): line([(STEP_X - i * STEP_D, y, (i + 1) * STEP_H) for y in np.linspace(-9, 8, 9)], red, 1); line([(STEP_X - i * STEP_D, y, i * STEP_H) for y in np.linspace(-9, 8, 9)], red, 1)
        def way(P, w, c):
            P = np.asarray(P, float); C = curve(P, 60); T = unit(np.gradient(C[:, :2], axis=0)); N = np.c_[T[:, 1], -T[:, 0]]; w = np.interp(np.linspace(0, 1, 60), [0, 1], w if np.ndim(w) else [w, w])[:, None] / 2; [line(np.c_[C[:, :2] + N * w * e, C[:, 2] + h], c, 2 if h == 0 else 1) for e in (-1, 1) for h in (0, 1.1)]
        way(FLIGHT1, WIDE1, green); way(FLIGHT2, WIDE2, green); way(BRIDGE, WIDE3, green); line(close(up(LAND, LAND_Z)), green, 2); line(close(up(DECK, DECK_Z)), gold, 3); line(close(up(DECK, DECK_Z + 1.2)), gold, 1)
        t = np.linspace(0, 2 * math.pi, 60); ci = lambda o, r, z: np.c_[o[0] + r * np.cos(t), o[1] + r * np.sin(t), np.full(60, z)]
        for r, z in ((RING_R, RING[2]), (RING_R, RING[2] + 1.2), (RING_R, RING[2] - .9), (RING_IN, RING[2])): line(ci(RING, r, z), pink, 2)
        line(ci(HUB, HUB_R, HUB[2]), pink, 2); line(ci(TAIL, TAIL_R, TAIL[2]), pink, 2)
        for a_ in t[::8]: q = A(math.cos(a_), math.sin(a_), 0); line([HUB + q * HUB_R, RING + q * RING_R, TAIL + q * TAIL_R], pink, 1)
        for o, r, z0, z1 in ((PIER, PIER_R, -4, PIER_TOP), (PIER2, PIER2_R, -8, PIER2_TOP)): line(ci(o, r, z1), gold, 1); line(ci(o, r, z0), gold, 1)
        line([(-14, 0, 0), (rail_x(0), 0, 0)], gold, 1); line([(-2, 0, 0), (-2, 0, 1.75)], gold, 5); im.save(sys.argv[2], quality=92)
