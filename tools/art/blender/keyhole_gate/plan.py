"""钥匙孔巨门前厅：尺寸表和镜头。
照用户 12-23 发来的那张 1344×768 的图反推：柱子的竖线收在图上方第 -1950 行，拱廊的檐收在第 620 行，
所以镜头焦距 742 像素、往上仰 17.6 度、离地 1.35 米；人走的线（Y=0）上每米 72 像素，和前几间场地一样大。
单位米。X 向右，Y 往殿里，Z 向上。
用法：plan.py                 把主要尺寸印出来
      plan.py 描 输出.jpg      把尺寸表画成线，叠在概念图上，看对不对得上（概念图放在 WORK/ref.png）"""
import math, os, sys, numpy as np
os.environ.setdefault('STAGE_WORK', '/home/user/work/gate')
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('tailor_stage', 'organ_hall'): sys.path.append(os.path.join(HERE, '..', d))      # kit、wax、look 用裁缝戏台的，carve 用管风琴大殿的
import kit as k
from kit import A, unit, curve

# ---------- 镜头 ----------
W, H = 1344, 768
HORIZON, VERTICAL, FEET, PPM = 620, -1950, 722, 72         # 地平线、竖线的灭点、主角脚底各在第几行，人那条线上每米多少像素
F = math.sqrt((HORIZON - H / 2) * (H / 2 - VERTICAL))
PITCH = math.atan((HORIZON - H / 2) / F)
_z, _u = F / PPM, (FEET - H / 2) / PPM
CAM = A(0, -(_z * math.cos(PITCH) + _u * math.sin(PITCH)), _u * math.cos(PITCH) - _z * math.sin(PITCH))
FWD, UP3 = A(0, math.cos(PITCH), math.sin(PITCH)), A(0, -math.sin(PITCH), math.cos(PITCH))

SCREENS = 1.2                                              # 这间横着多少屏（用户 12-23 定的），竖着还是一屏
PAN = (SCREENS - 1) * W / PPM / 2                          # 镜头跟着人，左右各最多挪多少米
WALK = 10.2                                                # 人能走到左右各多远：再过去是两头那道蜡烛


def px(p):
    """世界里的点 → 图上的像素。"""
    d = np.asarray(p, float) - CAM; z = d @ FWD; return np.stack([W / 2 + F * d[..., 0] / z, H / 2 - F * (d @ UP3) / z], -1)


def depth(p): return (np.asarray(p, float) - CAM) @ FWD
def ray(u, v): return FWD + A(1, 0, 0) * (u - W / 2) / F + UP3 * (H / 2 - v) / F


def on(u, v, x=None, y=None, z=None):
    """图上的像素落在 x= 或 y= 或 z= 那个面上是哪一点。"""
    d = ray(u, v); t = (x - CAM[0]) / d[0] if x is not None else (y - CAM[1]) / d[1] if y is not None else (z - CAM[2]) / d[2]; return CAM + d * t


# ---------- 台阶 ----------
STEP = .2885                                   # 一级多高
Y1, N1, T1, W1 = 10.4, 14, .41, 9.3            # 下面一段：从哪里起、几级、一级多深、半宽
YL = Y1 + N1 * T1                              # 平台从这里开始
ZL = STEP * N1                                 # 平台多高，两边的廊台和它一样高
Y2, N2, T2, W2 = 18.1, 6, .40, 7.9             # 上面一段
YP, ZP = Y2 + N2 * T2, ZL + STEP * N2          # 门前的台子

# ---------- 巨门 ----------
YD = 23.4                                      # 门面在哪
DW, DZS, DZT = 7.35, 27.2, 35.4                # 门洞半宽、起拱多高、拱尖多高
KX, KZ, KR = 0.0, 22.6, 2.86                   # 钥匙孔圆的圆心和半径
NECK, NZ = 1.02, KZ - 2.67                     # 脖子半宽、在多高
SLIT, SZ = 2.72, ZP                            # 底下半宽，一直开到台面
RIM = 1.0                                      # 银锁边多宽
YW = YD - 1.5                                  # 门洞外头那面墙的墙面，门比它退进去 1.5 米
COL_X, COL_Y, COL_R = 8.80, 21.3, 1.02         # 门两边的大柱
COL_Z = 28.4                                   # 大柱柱头的顶面

# ---------- 两侧的拱廊 ----------
XW = 14.5                                      # 拱廊的墙面离中轴多远
TW = 1.3                                       # 墙多厚
PIERS = (-11.9, -1.1, 8.0, 12.4, 16.8)         # 柱墩的中心在哪些 Y。近处两大间，台阶旁边两小间；人那条线（Y=0）正好从大间里穿过去，进得了侧廊
END = 17.5                                     # 拱廊到这里，再往里是转角那一大束柱
CORNER = 20.4                                  # 转角到这里
PIER = .56                                     # 柱墩半宽（沿 Y）
SPRING, APEX = 12.5, 15.7                      # 起拱、拱尖多高（最里面那圈）
CORNICE = 17.4                                 # 檐多高
RAIL = 1.25                                    # 檐上那排栏杆多高
XC = 16.2                                      # 上层高窗的墙面
XA = 22.5                                      # 侧廊的外墙
TOP = 46.0                                     # 顶有多高：上头全在雾里

BAYS = list(zip(PIERS[:-1], PIERS[1:]))        # 一间间


def key(n=72, grow=0.0):
    """钥匙孔的轮廓 (x, z)，逆时针，从右下角起。grow：往外放多少米（银锁边的外沿）。"""
    r = KR + grow; nx = NECK + grow * .80; a = math.asin(min(.99, nx / r)); t = np.linspace(-math.pi / 2 + a, 1.5 * math.pi - a, n); C = np.c_[KX + r * np.cos(t), KZ + r * np.sin(t)]
    b = SLIT + grow * 1.02; return np.vstack([[[b, SZ]], C, [[-b, SZ]]])


def slit(z, grow=0.0):
    """缝在高 z 处的半宽。"""
    return np.interp(z, [SZ, NZ], [SLIT + grow * 1.02, NECK + grow * .8])


if __name__ == '__main__':
    print(f'焦距 {F:.0f} 像素，仰 {math.degrees(PITCH):.1f} 度，镜头 {CAM.round(2)}；主角脚 第 {px(A(0, 0, 0))[1]:.0f} 行，头顶 第 {px(A(0, 0, 1.75))[1]:.0f} 行')
    print(f'台阶 {N1}+{N2} 级，门前台子高 {ZP:.2f} 米，门宽 {2 * DW:.1f} 高 {DZT - ZP:.1f} 米，钥匙孔高 {KZ + KR - ZP:.1f} 米；殿宽 {2 * XW:.0f} 米，拱廊檐高 {CORNICE} 米')
    if sys.argv[1:2] == ['描']:
        from PIL import Image, ImageDraw
        a = np.asarray(Image.open(f'{k.WORK}/ref.png').convert('RGB')).astype(np.float32) / 255; im = Image.fromarray((255 * a ** 2.2).astype(np.uint8)).resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(im)
        def line(P, c, w=2, mirror=True):
            P = np.asarray(P, float)
            for q in ((1, -1) if mirror else (1,)):
                U = px(P * [q, 1, 1]) * 2; Z = depth(P); [d.line([*U[i], *U[i + 1]], fill=c, width=w) for i in range(len(P) - 1) if Z[i] > .5 and Z[i + 1] > .5]
        red, blue, green, gold = (220, 40, 40), (40, 80, 230), (0, 140, 60), (200, 120, 0)
        for i in range(N1): y, z = Y1 + i * T1, (i + 1) * STEP; line([(0, y, z), (W1, y, z), (W1, y, z - STEP)], red, 1)
        for i in range(N2): y, z = Y2 + i * T2, ZL + (i + 1) * STEP; line([(0, y, z), (W2 - .1 * i, y, z)], red, 1)
        D = k.flame_arch(2 * DW, ZP, DZS, DZT, 30); line(np.c_[D[:, 0], 0 * D[:, 0] + YD, D[:, 1]], blue, 2, False)
        for g in (0, RIM): K = key(grow=g); line(np.c_[K[:, 0], 0 * K[:, 0] + YD, K[:, 1]], gold, 2, False)
        for e in (-1, 1): line([(COL_X + e * COL_R, COL_Y, ZP), (COL_X + e * COL_R, COL_Y, COL_Z)], blue)
        for y in PIERS:
            for e in (-1, 1): line([(XW, y + e * PIER, 0), (XW, y + e * PIER, SPRING)], green)
            line([(XW + TW, y - PIER, 0), (XW + TW, y - PIER, SPRING)], green, 1)
        for y0, y1 in BAYS: c, w = (y0 + y1) / 2, y1 - y0 - 2 * PIER; O = k.flame_arch(w, 0, SPRING, APEX, 20, c); line(np.c_[0 * O[:, 0] + XW, O], green, 2); line(np.c_[0 * O[:, 0] + XW + TW, O], green, 1)
        for z in (CORNICE, CORNICE - .9, CORNICE + RAIL): line([(XW, PIERS[0], z), (XW, CORNER, z)], green)
        line([(W1, Y1, 0), (30, Y1, 0)], red, 1); line([(-30, 0, 0), (30, 0, 0)], gold, 1, False); line([(3, 0, 0), (3, 0, 1.75)], gold, 4, False); im.save(sys.argv[2], quality=92)
