"""白玻璃温室的平面、尺寸和镜头。别的文件都从这里取数。
单位米，X 向右，Y 往里，Z 向上；人在 Y=0 这条线上走，镜头在 -Y。镜头是照用户那张 1344×768 的图反推的，人走的线上每米 72 像素，和裁缝的戏台一个比例。
用法：plan.py 概念图 输出.png      把柱子、圆环、穹顶骨、台地边画在图上，核对尺寸"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', 'tailor_stage')
if TOOLS not in sys.path: sys.path.insert(0, TOOLS)                                     # 攒网格的工具在裁缝的戏台那边（kit、sdfkit、wax、gate）
if sys.path[0] != HERE: sys.path.insert(0, HERE)
os.environ.setdefault('STAGE_WORK', '/home/user/work/glass')
A = lambda *a: np.array(a, float)
F, D, HC, HY = 1152.0, 16.0, 1.055, 598.0      # 焦距（像素）、镜头离人走的线多远、镜头高、地平线在图上第几行
FIGHT = 7.4                                    # 打斗范围：X 正负这么多、离地 7 米以内，前后都不能挡

# ---------- 圆厅 ----------
C = A(-.85, 27.5)                              # 圆心
N, R = 16, 18.5                                # 十六边，柱心到圆心
STEP = 2 * math.pi / N
APO = R * math.cos(STEP / 2)                   # 圆心到每一面正中
BAYW = 2 * R * math.sin(STEP / 2)              # 一面多宽（7.2）
ZT = 3.4                                       # 台地高
ZR = 16.75                                     # 柱头上那道大圆线脚的高度，穹顶从这里起
ZP = 18.15                                     # 线脚上面那圈花板的顶
RISE = 9.6                                     # 穹顶再往上拱多高
AISLE = 4.5                                    # 柱廊后面那条过道多深，再外面是玻璃墙
RG = (APO + AISLE) / math.cos(STEP / 2)        # 玻璃墙的角到圆心
OPEN = 5                                       # 正后方往两边各几面是有墙的，再往前敞开
PIER = [(k + .5) * STEP for k in range(-OPEN - 1, OPEN + 1)]              # 有柱子的角度（从正后方往右量），共 12 根
BAY = [k * STEP for k in range(-OPEN, OPEN + 1)]                          # 有墙的面，共 11 面
SIDE = {-1: [A(-15.1, 10.6), A(-12.25, 4.0)], 1: [A(14.2, 10.6), A(11.6, 4.0)]}      # 圆厅往镜头这边再接两根：一根侧柱，一根最前面的大柱
SPRING = {-1: (-11.08, 9.35), 1: (10.42, 9.35)}                           # 最前面那道大拱从哪里起（X, Z）

SUN = A(.46, .52, -.72)                         # 太阳往哪照：左前上方斜下来，穿过穹顶左前那处大豁口，落在当中的树上

# ---------- 台地 ----------
RT = 14.9                                      # 台地在后头的边（圆弧半径）
EL, ER, YB = -12.65, 12.9, 12.0                # 两边的直边在哪条 X 上，直到 Y=YB，再斜着接上圆弧
STAIR = (8.0, 12.0)                            # 左边的阶梯从台地边上哪一段开口（Y）


def at(a, r, z=0.0):
    """圆厅里的点：a 从正后方（+Y）往右量的角度，r 离圆心多远。"""
    a, r, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(r, float), np.asarray(z, float)); return np.stack([C[0] + r * np.sin(a), C[1] + r * np.cos(a), z], -1)


def terrace(step=.25, y0=2.4):
    """台地朝厅里的边，从左前到右前的一条折线 (n,2)。"""
    def touch(p, q):                                                      # 从 p 往圆弧引切线，切点的角度
        v = p - C; d = math.hypot(*v); return math.atan2(v[0], v[1]) + q * math.acos(RT / d)
    l, r = A(EL, YB), A(ER, YB); a0, a1 = touch(l, 1), touch(r, -1); arc = at(np.linspace(a0, a1, 160), RT)[:, :2]; P = np.vstack([[EL, y0], l, arc, r, [ER, y0]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, s[-1], int(s[-1] / step) + 1); Q = np.stack([np.interp(q, s, P[:, i]) for i in (0, 1)], 1)
    for _ in range(6): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4                     # 接头处抹圆
    return Q


def walls():
    """每一面墙：(左端, 右端)，站在厅里往外看时的左和右。先左侧两面，再圆厅 11 面，再右侧两面。"""
    P = [SIDE[-1][1], SIDE[-1][0], *[at(a, R)[:2] for a in PIER], SIDE[1][0], SIDE[1][1]]; return list(zip(P[:-1], P[1:]))


def frame(p, q, w=None):
    """一面墙的局部坐标 → 世界的 4×4：u 从左到右（原点在正中），y 朝外，z 向上。给了 w 就把 u 按实际宽度伸缩。"""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); u = (q - p) / L; o = np.eye(4); o[:2, 0] = u * (L / w if w else 1); o[:2, 1] = [-u[1], u[0]]; o[:2, 3] = (p + q) / 2; return o


def dome(r):
    """穹顶的高度：r 离中轴多远。起头那一截不是直上直下的。"""
    q = np.clip(np.asarray(r, float) / R, 0, 1); return ZR + RISE * (1 - q ** 2.25) ** .62


def px(p): p = np.asarray(p, float); d = p[..., 1] + D; return np.stack([672 + p[..., 0] / d * F, HY - (p[..., 2] - HC) / d * F], -1)
def depth(y): return HC * F / (np.asarray(y, float) - HY) - D              # 图上地面第几行 → Y
def world(x, y, Y): d = Y + D; return A((x - 672) / F * d, Y, HC + (HY - y) / F * d)      # 图上一点，在进深 Y 处是哪里


# ---------- 一件东西怎么摆 ----------
class Part:
    """一件：meshes 是 [(网格, 材质)]；at 是摆放的 4×4 矩阵列表（同一份网格摆好几处），不给就是原地。"""
    def __init__(s, group, meshes, at=None): s.group, s.meshes, s.at = group, meshes, at


def here(x=0, y=0, z=0, rz=0.0, s=1.0):
    o = np.eye(4); c, q = math.cos(rz), math.sin(rz); o[:3, :3] = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1]]) * np.asarray(s, float); o[:3, 3] = x, y, z; return o


if __name__ == '__main__':
    from PIL import Image, ImageDraw
    im = Image.open(sys.argv[1]).convert('RGB'); s = 2; im = im.resize((im.width * s, im.height * s)); d = ImageDraw.Draw(im)
    def line(P, c, w=2): Q = px(np.asarray(P, float)); d.line([tuple(q * s) for q in Q], fill=c, width=w)
    for a in PIER: line([at(a, R, ZT), at(a, R, ZR)], (220, 0, 0)); r = np.linspace(R, .6, 40); line(np.stack([at(a, q, dome(q)) for q in r]), (220, 0, 0))
    for p, q in walls(): [line([[*p, z], [*q, z]], c) for z, c in ((ZR, (0, 90, 220)), (ZP, (0, 160, 220)))]
    for q in (-1, 1): [line([[*p, 0], [*p, ZR]], (200, 0, 160)) for p in SIDE[q]]
    P = terrace(); [line(np.c_[P, np.full(len(P), z)], (0, 150, 0)) for z in (0, ZT, ZT + .95)]
    for r in (13, 9, 5, 2): line(np.stack([at(x, r, dome(r)) for x in np.linspace(-math.pi, math.pi, 90)]), (150, 150, 0), 1)
    im.save(sys.argv[2])
