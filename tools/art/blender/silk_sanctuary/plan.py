"""千线雕像大殿的平面、尺寸和镜头。别的文件都从这里取数。
单位米，X 向右，Y 往里，Z 向上；人在 Y=0 这条线上走，镜头在 -Y。镜头是照用户那张 1344×768 的图反推的，人走的线上每米 72 像素，和裁缝的戏台一个比例。
用法：plan.py 概念图 输出.png      把墙、拱、雕像、布山的位置画在图上，核对尺寸"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', 'tailor_stage')
if TOOLS not in sys.path: sys.path.insert(0, TOOLS)                                     # 攒网格的工具在裁缝的戏台那边（kit、sdfkit、wax）
if sys.path[0] != HERE: sys.path.insert(0, HERE)
os.environ.setdefault('STAGE_WORK', '/home/user/work/silk')
A = lambda *a: np.array(a, float)
F, D, HC, HY = 1152.0, 16.0, 1.14, 615.0       # 焦距（像素）、镜头离人走的线多远、镜头高、地平线在图上第几行
METRE = 3.0                                    # 一个单位当几米用。整间殿三屏宽、三屏高：全景镜头里就是他那张图，打的时候镜头凑到三分之一远，还是每米 72 像素
def eye(x=0., y=0., z=0., far=1 / METRE): return A(x, y - D * far, z + HC * far)      # 人脚下在 (x, y, z) 时，跟着他的打斗镜头在哪；far=1 是全景镜头
STOPS = ((-7.5, .3), (-4.5, .3), (-1.5, .3), (1.5, .3), (4.2, 1.0), (5.7, 1.9), (6.6, 2.9), (4.5, 3.6), (1.2, 3.7), (-2, 3.9), (-5, 4.1))      # 一路走过去，镜头停在哪些地方：(X, 脚下多高)
EYES = [(*eye(far=1), 1 / 420, .62, .56)] + [(*eye(x, 0, z), 1 / 220, .60, .36) for x, z in STOPS] + [(*eye(-4.6, 18.5, 12.7), 1 / 220, .60, .36)]      # 全部看得见这间殿的地方，drape.seen 用：哪儿都看不见的布不留

# ---------- 雕像 ----------
S = A(-5.42, 23.0)                             # 雕像站在哪
TALL = 16.9                                    # 连底下的布堆多高
SEAT = A(-5.60, 23.0)                          # 脚下的布台比她往左偏一点，照图
TIER = ((4.80, .41, 1.30), (3.95, 1.30, 2.10)) # 脚下两层布台：半径、底、顶
STEP_Y, STEP_H = 15.3, .41                     # 三级黑石踏步的前沿、总高

# ---------- 殿 ----------
AXIS = -5.0                                    # 后殿的中轴，和雕像对齐
WALL = A((12.0, 4.6), (11.55, 9.5), (10.95, 14.4), (10.1, 19.3), (8.75, 24.1), (6.5, 28.6), (3.3, 32.2), (-.75, 34.6), (-5.0, 35.4))      # 右半边每根壁柱站在哪，从前往后；左半边照中轴翻过去
SILL, HEAD, TIP = 14.8, 19.4, 22.2             # 高窗：窗台、起拱、尖
ZCAP = 17.6                                    # 壁柱柱头的高度，拱肋从这里散开
RIDGE = 33.0                                   # 拱顶最高处
WINDOWS = (1, 2, 3, 4, 5)                         # 右墙第几个开间开窗
BOSS = A(AXIS, 21.0)                           # 所有肋收到这一点

SUN = A(-.80, .20, -.52)                       # 天光往哪照：从右墙高窗斜着落到雕像身上

# ---------- 前面的大拱 ----------
ARCH_Y = 4.3                                   # 大拱站在哪
def jamb(z, side=1):
    """大拱里侧的边：从地面起就往里收，越高收得越快，到 24 米合成一个尖。"""
    z = np.asarray(z, float); u = np.clip(z / 24.5, 0, 1); return side * (9.52 if side > 0 else 9.90) * (1 - u ** 4.3) ** .92      # 左边那条腿薄一点，照图
FLOOR_FRONT = -2.42                            # 台面前沿
LINT_Y = 3.25                                  # 线头积到这条线为止，前面是干净的黑石


def mirror(P): P = np.array(P, float); P[..., 0] = 2 * AXIS - P[..., 0]; return P
def columns():
    """一圈壁柱：左前 → 正后 → 右前。"""
    return np.vstack([mirror(WALL[:-1]), WALL[::-1]])
def bays():
    """每个开间：(左端, 右端, 名字)，站在殿里往外看时的左和右。右墙从前往后 1..8，左墙 -1..-8。"""
    C = columns(); n = len(WALL) - 1; return [(C[i], C[i + 1], (-(i) - 1 if i < n else 2 * n - i) if i != n - 1 or True else 0) for i in range(len(C) - 1)]


def frame(p, q, w=None):
    """一面墙的局部坐标 → 世界的 4×4：u 从左到右（原点在正中），y 朝外，z 向上。给了 w 就把 u 按实际宽度伸缩。"""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); u = (q - p) / L; o = np.eye(4); o[:2, 0] = u * (L / w if w else 1); o[:2, 1] = [-u[1], u[0]]; o[:2, 3] = (p + q) / 2; return o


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
    def line(P, c, w=2): P = np.asarray(P, float); P = P[P[:, 1] > -D + .5]; Q = px(P); d.line([tuple(q * s) for q in Q], fill=c, width=w)
    for c in columns(): line([[*c, 0], [*c, ZCAP]], (255, 60, 60)); t = np.linspace(0, 1, 30); e = BOSS if c[1] > BOSS[1] else A(AXIS, c[1]); line(np.c_[c + (e - c) * t[:, None], ZCAP + (RIDGE - ZCAP) * (1 - (1 - t) ** 2.1) ** .62], (255, 60, 60), 1)
    for a, b, n in bays():
        for z in (0, SILL): line([[*a, z], [*b, z]], (80, 140, 255), 1)
        if n in WINDOWS: T = frame(a, b); W = np.array([[-1.3, 0, SILL, 1], [-1.3, 0, HEAD, 1], [0, 0, TIP, 1], [1.3, 0, HEAD, 1], [1.3, 0, SILL, 1]]) @ T.T; line(W[:, :3], (255, 220, 0), 3)
    z = np.linspace(0, 24.4, 40)
    for q in (-1, 1): line(np.c_[jamb(z, q), 0 * z + ARCH_Y, z], (0, 255, 120), 3)
    a = np.linspace(0, 6.3, 60)
    for r, z0, z1 in TIER: [line(np.c_[SEAT[0] + r * np.cos(a), SEAT[1] + r * np.sin(a), 0 * a + z], (255, 0, 255), 1) for z in (z0, z1)]
    line([[S[0], S[1], 0], [S[0], S[1], TALL]], (255, 0, 255), 3); line([[-14, STEP_Y, STEP_H], [6, STEP_Y, STEP_H]], (0, 255, 255)); line([[-14, STEP_Y, 0], [6, STEP_Y, 0]], (0, 255, 255)); line([[-12, LINT_Y, 0], [12, LINT_Y, 0]], (0, 255, 255)); line([[-12, 0, 0], [12, 0, 0]], (255, 255, 0)); line([[-12, FLOOR_FRONT, 0], [12, FLOOR_FRONT, 0]], (255, 160, 0))
    im.save(sys.argv[2])
