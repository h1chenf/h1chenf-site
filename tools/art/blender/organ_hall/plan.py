"""蜡封的管风琴大殿：尺寸表和镜头。
照用户 12-22 发来的那张 1344×768 的图反推：柱子的竖线收在图上方第 -1224 行，地砖收在第 604 行，
所以镜头焦距 595 像素、往上仰 20.3 度、离地 1.45 米；人走的线（Y=0）上每米 72 像素，和裁缝的戏台一样大。
单位米。X 向右，Y 往殿里，Z 向上。"""
import math, os, sys, numpy as np
os.environ.setdefault('STAGE_WORK', '/home/user/work/organ')
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage'))     # kit、sdfkit、wax 这些工具直接用裁缝戏台那边的
import kit as k
from kit import A, curve

HALL = ('穹顶', '窗墙', '柱', '肋', '圆孔', '屋脊')                            # 名字这样开头的件是殿的墙、柱、顶；其余是琴、蜡、烛、灯
W, H, F, PITCH, CAM = 1344, 768, 595.0, math.radians(20.3), A(0, -9.34, 1.45)
FWD, UP3 = A(0, math.cos(PITCH), math.sin(PITCH)), A(0, -math.sin(PITCH), math.cos(PITCH))


def px(p):
    """世界里的点 → 图上的像素。"""
    d = np.asarray(p, float) - CAM; z = d @ FWD; return np.stack([W / 2 + F * d[..., 0] / z, H / 2 - F * (d @ UP3) / z], -1)


def ray(u, v):
    d = FWD + A(1, 0, 0) * (u - W / 2) / F + UP3 * (H / 2 - v) / F; return d


def at_y(u, v, y):
    """图上的像素落在进深 y 那个面上是哪里：(x, z)。"""
    d = ray(u, v); t = (y - CAM[1]) / d[1]; return CAM[0] + d[0] * t, CAM[2] + d[2] * t


# ---------- 大殿 ----------
R = 19.4                                                # 柱心线离中轴多远
YC = 19.66                                              # 后殿半圆的圆心
SB = 7.4                                                # 直的那一段，柱子隔多远
STRAIGHT = [YC - SB * i for i in range(4)]              # 直段柱子的 Y（最近的一根在镜头两侧，看不见）
APSE = [90, 60, 30, 0, -30, -60, -90]                   # 后殿柱子的角度（0 是正后方，正的在左边）
ZCAP = 25.0                                             # 柱头多高，肋从这里起
ZRING, RRING = 42.2, 2.6                                # 顶上圆孔
ZWALL = 35.6                                            # 墙上那道拱的尖
WALL = .95                                              # 墙面比柱心线往外退多少
STEP, TREAD = .144, .40                                 # 一级台阶
PLAT = STEP * 5                                         # 后半截地面抬高（5 级）
DAIS = STEP * 8                                         # 管风琴和祭台的台子（8 级）
Y1, Y2 = 9.8, 12.2                                      # 当中台阶、两侧台阶从哪里起
# 肋的走向：高度 → 离中轴多远。底下几乎直着上去，到肩头往里收，近圆孔又翘起来，是半只灯罩
_P = curve(A((R, ZCAP), (R - .22, 28.2), (R - 1.15, 31.4), (R - 3.1, 34.4), (R - 6.2, 37.0), (R - 10.0, 38.9), (R - 13.9, 40.3), (RRING, ZRING)), step=.2)
rib_r = lambda z: np.interp(z, _P[:, 1], _P[:, 0])
_Q = curve(A((R + WALL, ZWALL), (R - 2.2, 37.3), (R - 7.4, 39.0), (R - 12.4, 40.3), (RRING, ZRING)), step=.2)
ridge_r = lambda z: np.interp(z, _Q[:, 1], _Q[:, 0])


class Bay:
    """两根柱子之间的一间。局部坐标 (u 沿墙, v 往墙外, z)。"""
    def __init__(s, p0, p1, d0, d1, dm, kind): s.p0, s.p1 = A(*p0), A(*p1); s.d0, s.d1, s.dm = d0, d1, dm; s.kind = kind; e = (s.p1 - s.p0); s.L = float(np.linalg.norm(e)); e = e / s.L; s.ex = A(*e, 0); s.ey = np.cross(A(0, 0, 1), s.ex); s.o = A(*((s.p0 + s.p1) / 2), 0)
    def mat(s): return np.stack([s.ex, s.ey, A(0, 0, 1)], 1), s.o          # 列是三个轴
    def local(s, P): return (np.asarray(P, float) - s.o) @ s.mat()[0]


def bays():
    """从左前沿着墙走一圈到右前。"""
    pol = lambda a, r=R: (-r * math.sin(math.radians(a)), YC + r * math.cos(math.radians(a))); inn = lambda a: A(math.sin(math.radians(a)), -math.cos(math.radians(a))); out = []
    for i in range(3, 0, -1): out.append(Bay((-R, STRAIGHT[i]), (-R, STRAIGHT[i - 1]), A(1, 0), A(1, 0), A(1, 0), '直'))
    for a, b in zip(APSE[:-1], APSE[1:]): out.append(Bay(pol(a), pol(b), inn(a), inn(b), inn((a + b) / 2), '弯'))
    for i in range(0, 3): out.append(Bay((R, STRAIGHT[i]), (R, STRAIGHT[i + 1]), A(-1, 0), A(-1, 0), A(-1, 0), '直'))
    for b in out:
        if b.ey @ A(*(-b.dm), 0) < 0: raise SystemExit('墙朝反了')
    return out


def columns():
    """(柱心, 朝殿心的方向)。"""
    a = [(A(-R, y), A(1, 0)) for y in STRAIGHT[::-1]]; b = [(A(-R * math.sin(math.radians(t)), YC + R * math.cos(math.radians(t))), A(math.sin(math.radians(t)), -math.cos(math.radians(t)))) for t in APSE[1:-1]]; return a + b + [(A(R, y), A(-1, 0)) for y in STRAIGHT]


if __name__ == '__main__':
    print('台前每米', round(float(px(A(.5, 0, 0))[0] - px(A(-.5, 0, 0))[0]), 1), '像素，脚在第', round(float(px(A(0, 0, 0))[1])), '行，主角头顶第', round(float(px(A(0, 0, 1.75))[1])), '行')
    for n, u, v, y in (('当中三根大管 脚', 677, 335, 17.2), ('当中三根大管 顶', 677, 85, 17.2), ('当中塔尖', 677, 8, 17.2), ('旁塔 脚', 555, 355, 18.0), ('旁塔 顶', 560, 181, 18.0), ('旁塔 尖', 566, 118, 18.0), ('里头小塔 尖', 613, 90, 20.7), ('外塔 尖', 518, 150, 19.4), ('更外 尖', 487, 205, 20.4), ('最外 尖', 461, 255, 20.0), ('蜡檐 外角', 429, 420, 19.0), ('脚下 外角', 419, 538, 18.5), ('华盖 顶', 677, 390, 16.6), ('门 顶', 597, 510, 18.6), ('窗 脚', 335, 552, 24.5), ('窗 顶', 402, 138, 24.5), ('柱头 2', 262, 105, 12.3), ('柱头 4', 355, 165, 19.6), ('柱头 5', 460, 250, 29.3)): x, z = at_y(u, v, y); print(f'{n:<10} X {x:6.1f}  高 {z:5.1f}')
    for b in bays(): print(b.kind, b.p0.round(1), b.p1.round(1), '宽', round(b.L, 2), '外', b.ey.round(2))
    for p, d in columns(): print('柱', p.round(1), '柱脚', px(A(*(p + d), PLAT)).round(), '柱头', px(A(*(p + d), ZCAP)).round())
