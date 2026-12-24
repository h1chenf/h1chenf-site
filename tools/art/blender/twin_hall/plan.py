"""白蜡双拱大殿：尺寸表和镜头。
照用户 12-23 发来的那张 1344×768 的图反推：竖线收在图上方第 -1050 行，地平线在第 566 行，
所以镜头焦距 511 像素、往上仰 19.6 度、离地 1.43 米；人走的线（Y=0）上每米 72 像素，和前几间场地一样大。
两座门一左一右，都斜着朝殿心（门的朝向和正前方差 55 度），台阶顺着门的朝向淌下来。右边做一份，左边镜像。
单位米。X 向右，Y 往殿里，Z 向上。门和台阶在门自己的坐标里做：u 顺着墙（正的是靠外、靠镜头那头），v 往墙里，z 向上。
用法：plan.py                 把主要尺寸印出来
      plan.py 描 输出.jpg      把尺寸表画成线，叠在概念图上，看对不对得上（概念图放在 WORK/ref.png）"""
import math, os, sys, numpy as np
os.environ.setdefault('STAGE_WORK', '/home/user/work/twin')
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('tailor_stage', 'organ_hall', 'keyhole_gate'): sys.path.append(os.path.join(HERE, '..', d))      # kit、look 用裁缝戏台的，carve 用管风琴大殿的，forms、flow 用钥匙孔巨门的
import kit as k
from kit import A, unit

# ---------- 镜头 ----------
W, H = 1344, 768
HORIZON, VERTICAL, FEET, PPM = 566, -1050, 675, 72         # 地平线、竖线的灭点、主角脚底各在第几行，人那条线上每米多少像素
F = math.sqrt((HORIZON - H / 2) * (H / 2 - VERTICAL))
PITCH = math.atan((HORIZON - H / 2) / F)
_z, _u = F / PPM, (FEET - H / 2) / PPM
CAM = A(0, -(_z * math.cos(PITCH) + _u * math.sin(PITCH)), _u * math.cos(PITCH) - _z * math.sin(PITCH))
FWD, UP3 = A(0, math.cos(PITCH), math.sin(PITCH)), A(0, -math.sin(PITCH), math.cos(PITCH))
SCREEN = W / PPM                                           # 一屏在人那条线上有多宽
PAN = 9.0                                                  # 横着两屏：镜头跟着人，从正中往左右各能滑多远
WALK = SCREEN / 2 + PAN - 2.1                              # 人左右各能走到哪，再往外是蜡坝（ends.py）


def px(p):
    """世界里的点 → 图上的像素。"""
    d = np.asarray(p, float) - CAM; z = d @ FWD; return np.stack([W / 2 + F * d[..., 0] / z, H / 2 - F * (d @ UP3) / z], -1)


def depth(p): return (np.asarray(p, float) - CAM) @ FWD
def ray(u, v): return FWD + A(1, 0, 0) * (u - W / 2) / F + UP3 * (H / 2 - v) / F


def on(u, v, x=None, y=None, z=None):
    """图上的像素落在 x= 或 y= 或 z= 那个面上是哪一点。"""
    d = ray(u, v); t = (x - CAM[0]) / d[0] if x is not None else (y - CAM[1]) / d[1] if y is not None else (z - CAM[2]) / d[2]; return CAM + d * t


# ---------- 门在哪、朝哪 ----------
TURN = math.radians(55)                                    # 门的朝向和正前方差多少
OX, OY = 31.4, 27.7                                        # 右边那座门，门面正中的脚
EU, EV = A(math.cos(TURN), -math.sin(TURN), 0), A(math.sin(TURN), math.cos(TURN), 0)      # u（往外、往镜头）和 v（往墙里）在世界里的方向
GATE = np.eye(4); GATE[:3, 0], GATE[:3, 1], GATE[:3, 3] = EU, EV, (OX, OY, 0)
GATE_L = np.diag([-1., 1, 1, 1]) @ GATE                    # 左边那座


def world(q, left=False): V = np.asarray(q, float) @ GATE[:3, :3].T + GATE[:3, 3]; return V * [-1, 1, 1] if left else V
def local(P): return (np.asarray(P, float) - GATE[:3, 3]) @ GATE[:3, :3]


def hit(u, v, at=None, x=None):
    """概念图左半边的像素 (u, v)，落在门坐标里 v=at（或 u=x）那个竖面上，是哪一点：返回门坐标 (u, v, z)。"""
    C, d = local(CAM), ray(W - u, v) @ GATE[:3, :3]; t = (at - C[1]) / d[1] if x is None else (x - C[0]) / d[0]; return C + d * t


# ---------- 台阶（门坐标） ----------
ZL = 6.20                                                  # 门前的台子多高
N1, N2 = 14, 10                                            # 上面一段、下面一段几级
STEP = ZL / (N1 + N2)
T = .42                                                    # 一级多深
VT = -5.4                                                  # 台阶顶边在哪：台子有五米多深
VM0 = VT - N1 * T                                          # 上面一段到这里
VM1 = VM0 - 1.7                                            # 半路那个平台到这里
VF = VM1 - N2 * T                                          # 台阶脚
ZM = STEP * N2                                             # 平台多高
SA, SB = (-3.9, 2.1), (-5.3, 3.4)                          # 上面一段、下面一段从哪到哪（u）。外头那半边脚下被蜡埋了

# ---------- 台阶两旁的石座：蜡和蜡烛都立在这上头 (u0, u1, v0, v1, 高) ----------
INNER = [(-11.8, SA[0], -8.6, -3.0, 4.75), (-13.2, SB[0], -12.6, -8.0, 2.25)]
OUTER = [(7.8, 12.4, -7.8, -3.0, 4.6), (1.3, 7.4, -15.0, -8.8, 2.35)]

# ---------- 门 ----------
W0, ZS, ZT = 5.55, 14.4, 24.4                              # 最外一圈拱：半宽、起拱多高、拱尖多高
W1, ZT1 = 3.75, 20.6                                       # 最里一圈：半宽、拱尖
DEEP = 4.4                                                 # 门洞多深
LEDGE, LEDGE_U, LO = 26.4, (-5.9, 8.2), 1.35               # 门顶那道檐：多高、从哪到哪、挑出来多少
TOWER = 58.0                                               # 檐上那丛蜡柱顶到哪：上半截进云里
PIER = (7.1, -1.45, 16.5)                                  # 外侧那根顶着一把蜡烛的柱：位置、柱头多高

# ---------- 尽头 ----------
YC, RW = 19.0, 27.0                                        # 尽头是半圆的：圆心、半径
NARCH = 13                                                 # 墙上一圈几个盲拱
AW, AS, AT = 3.95, 6.9, 10.3                               # 一间多宽、起拱、拱尖
DAIS, YD = 12.3, 28.0                                      # 当中那块矮台：半径、圆心
RIMZ = 24.0                                                # 云边挂到多低

# ---------- 云 ----------
EYE = 8.5                                                  # 天窗半径
TOP = 60.0                                                 # 云口最上头

# ---------- 地 ----------
TILE = 1.04                                                # 一块斜方砖对角多长
TY = -1.73                                                 # 正中那块深砖的中心


def arcs(n=NARCH):
    """尽头墙上每个盲拱中心的角度：0 是正对镜头，正的往右。"""
    a = 2 * math.asin(AW / 2 / RW); return (np.arange(n) - (n - 1) / 2) * a


if __name__ == '__main__':
    print(f'焦距 {F:.0f} 像素，仰 {math.degrees(PITCH):.1f} 度，镜头 {CAM.round(2)}；主角脚 第 {px(A(0, 0, 0))[1]:.0f} 行，头顶 第 {px(A(0, 0, 1.75))[1]:.0f} 行，一屏 {SCREEN:.1f} 米')
    foot = world(A(sum(SB) / 2, VF, 0)); print(f'台阶脚 {foot.round(1)}，台阶 {N1}+{N2} 级，门前台子高 {ZL} 米；门宽 {2 * W0:.1f} 高 {ZT - ZL:.1f} 米；两座门相距 {2 * OX:.0f} 米，尽头墙 Y={YC + RW:.0f}')
    if sys.argv[1:2] == ['描']:
        from PIL import Image, ImageDraw
        a = np.asarray(Image.open(f'{k.WORK}/ref.png').convert('RGB')).astype(np.float32) / 255; im = Image.fromarray((255 * a ** 1.9).astype(np.uint8)).resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(im)
        def line(P, c, w=2, both=True, gate=False):
            P = np.asarray(P, float); P = world(P) if gate else P
            for q in ((1, -1) if both else (1,)):
                U = px(P * [q, 1, 1]) * 2; Z = depth(P * [q, 1, 1]); [d.line([*U[i], *U[i + 1]], fill=c, width=w) for i in range(len(P) - 1) if Z[i] > .5 and Z[i + 1] > .5]
        red, blue, green, gold, pur = (220, 40, 40), (40, 80, 230), (0, 140, 60), (210, 130, 0), (150, 40, 190)
        import forms as f
        for i in range(N1): z, v = ZL - i * STEP, VT - i * T; line([(SA[0], v, z), (SA[1], v, z)], red, 1, gate=True)
        for i in range(N2 + 1): z, v = ZM - i * STEP, VM1 - i * T; line([(SB[0], v, z), (SB[1], v, z)], red, 1, gate=True)
        for q in (0, 1): line([(SA[q], VT, ZL), (SA[q], VM0, ZM), (SB[q], VM0, ZM), (SB[q], VM1, ZM), (SB[q], VF, 0)], red, 3, gate=True)
        for w, zs, zt, v in ((W0, ZS, ZT, 0), (W1, ZS, ZT1, DEEP)): P = f.arch(2 * w, zs, zt, 0, 26, ZL); line(np.c_[P[:, 0], 0 * P[:, 0] + v, P[:, 1]], blue, 2, gate=True)
        for q in (-1, 1): P = f.arch(1.9, 12.4, 16.4, q * 1.85, 20, ZL + .6); line(np.c_[P[:, 0], 0 * P[:, 0] + DEEP, P[:, 1]], blue, 1, gate=True)
        a, b = LEDGE_U; line([(a, 0, LEDGE), (a, -LO, LEDGE), (b, -LO, LEDGE), (b, 0, LEDGE)], pur, 3, gate=True); [line([(q, 0, ZL), (q, 0, LEDGE)], pur, 1, gate=True) for q in (a, b)]; line([(PIER[0], PIER[1], ZL), PIER], pur, 2, gate=True)
        for x0, x1, y0, y1, z in INNER + OUTER: line([(x0, y0, 0), (x0, y0, z), (x1, y0, z), (x1, y0, 0)], pur, 1, gate=True)
        for a_ in arcs():
            P = f.arch(AW * .84, AS, AT, 0, 14, 0); s, c = math.sin(a_), math.cos(a_); line(np.c_[RW * s + P[:, 0] * c, YC + RW * c - P[:, 0] * s, P[:, 1]], green, 1, False)
        t = np.linspace(-1.5, 1.5, 60); line(np.c_[RW * np.sin(t), YC + RW * np.cos(t), 0 * t], green, 2, False); line(np.c_[RW * np.sin(t), YC + RW * np.cos(t), 0 * t + RIMZ], green, 2, False); t = np.linspace(0, 2 * math.pi, 80); line(np.c_[DAIS * np.sin(t), YD + DAIS * np.cos(t), 0 * t + .15], gold, 2, False)
        for z in (30, 40, 50, 60): line(np.c_[EYE * np.sin(t), YD + EYE * np.cos(t), 0 * t + z], gold, 1, False)
        line([(0, YD, 0), (0, YD, 80)], gold, 2, False); [line([(x, y, 0), (x, y, 90)], pur, 1) for x, y in ((16.4, 30), (9.7, 32), (3.1, 32))]
        for i in range(-3, 12):
            for j in range(-9, 10):
                if (i + j) % 2 == 0: c = A(j * TILE / 2, TY + i * TILE / 2, 0); h = TILE / 2; (abs(i) + abs(j)) % 2 == 0 and i % 2 == 0 and line([c + [h, 0, 0], c + [0, h, 0], c - [h, 0, 0], c - [0, h, 0], c + [h, 0, 0]], gold, 1, False)
        line([(-30, 0, 0), (30, 0, 0)], gold, 1, False); line([(3, 0, 0), (3, 0, 1.75)], gold, 5, False); im.save(sys.argv[2], quality=92)
