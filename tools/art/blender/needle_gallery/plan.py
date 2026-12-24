"""巨针线轴长廊：尺寸表和镜头。单位米。

X 顺着长廊往里走，Y 横着（+Y 是图上的左边），Z 向上。人沿 Y=LANE 往 +X 跑。
镜头有两个：
  图：照用户 12-23 发来的那张 1344×768 反推。镜头平着看，地平线在第 485 行，灭点在第 690 列；栏杆高 1.12 米时，眼睛离地 1.6 米，焦距 900 像素。
  侧：转到 -Y 那边看过来，人那条线上每米 72 像素，和前几间场地一样大。靠镜头这一排柱子和栏杆这时不画。

用法：plan.py                 把主要尺寸印出来
      plan.py 描 输出.jpg      把尺寸画成线叠在概念图上（概念图放在 WORK/ref.png）"""
import math
import os
import sys

import numpy as np

os.environ.setdefault('STAGE_WORK', '/home/user/work/gallery')
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('keyhole_gate', 'organ_hall', 'tailor_stage'):
    sys.path.append(os.path.join(HERE, '..', d))
import kit as k                                 # noqa: E402  （在 tailor_stage 里）
from kit import A                               # noqa: E402,F401

W, H = 1344, 768

# ---------- 长廊 ----------
HALF = 3.30                                     # 栏杆里侧离中线多远
BAY = 10.5                                      # 一间多长
X0 = 6.5                                        # 第一对柱子在哪；图上左边这一根塌了
N = 8                                           # 几对柱子
PIERS = [X0 + BAY * i for i in range(N)]
FIRST = 1                                       # 从第几对开始有顶
START, END = -6.0, PIERS[-1] + 4.0              # 地面从哪到哪
PIER_IN, PIER_OUT = 2.86, 4.25                  # 柱子横着从哪到哪（|Y|）
PIER_LONG = 1.05                                # 柱子顺着廊的半长
SPRING = 10.30                                  # 柱头顶面，拱从这里起
CROWN = 13.5                                    # 拱尖
FIN = 1.95                                      # 柱子外侧那片花格翼伸出去多宽
FIN_LOW = 3.9                                   # 翼的破边从多高起
RAIL = 1.12                                     # 栏杆多高
RAIL_T = .34                                    # 栏杆多厚
NEWEL = BAY / 4                                 # 隔多远一根望柱
FLOOR_OUT = 4.9                                 # 楼板铺到 |Y| 多远
SLAB = .9                                       # 楼板多厚

# ---------- 针和线轴 ----------
# 针：(针尖, 针头, 头的直径, 身子最粗处的直径)
NEEDLES = {
    '大': (A(10.45, -.70, 0), A(8.15, 3.70, 4.15), .47, .135),
    '小': (A(6.67, -.70, 0), A(7.05, -1.79, 2.68), .30, .070),
}
# 线轴：(中心 X, Y, 朝向(轴和 X 轴的夹角，度), 边的直径, 长)
SPOOLS = {
    '右': (6.72, -2.06, 204, .92, 1.00),
    '左': (7.80, 2.62, 133, .77, 1.12),
}
# 远处歪着的几枚：(X, Y, 往哪边倒(弧度), 长, 离竖直多斜(弧度))
FAR_NEEDLES = [(21.6, -.35, -.35, 3.0, .42), (27.5, -.95, -.6, 2.7, .50), (30.6, -1.9, -.9, 2.9, .38), (36.5, -.6, -.2, 2.6, .55), (51.6, 1.2, 2.6, 2.8, .5), (57.5, -1.0, -.4, 2.6, .5)]
# 远处散着的线轴：(X, Y, 朝向, 直径, 长)
FAR_SPOOLS = [(16.6, 2.35, 20, .62, .85), (21.9, -2.45, 25, .70, .95), (31.0, -1.75, 70, .72, 1.0), (32.8, -2.20, 100, .66, .9), (34.6, -1.35, 40, .60, .8), (40.5, 2.2, 60, .70, .95), (52.0, 1.9, 30, .7, 1.0), (61.0, -2.0, 80, .7, .95)]
# 倒在第二屏里的一只大线轴，缠的是黑线；线顺着地一直拖到第三屏那扇正缝着的窗
BLACK_SPOOL = (32.6, 2.15, 24, 1.62, 1.95)
SEWN = 3                                        # 第几间左边那扇窗是撕开了又缝上的
BLACK_TRAIL = [(33.6, 1.75), (35.0, 1.05), (36.6, 1.35), (38.4, .75), (40.2, 1.25), (41.6, 2.2), (42.6, 2.75)]
# 地上的线：每条是一串 (X, Y)
FLOOR_THREADS = [[(6.85, -1.62), (6.60, -1.42), (6.48, -1.15), (6.62, -.90), (6.66, -.72)], [(7.45, 2.95), (7.05, 2.60), (7.35, 1.95), (7.05, 1.30), (7.30, .55)], [(10.45, -.68), (10.0, -.25), (9.75, .35), (10.15, .55), (10.35, .15), (9.9, -.2)], [(21.9, -2.0), (20.6, -1.4), (19.8, -.4), (18.6, .1)]]


class Cam:
    """平着看的镜头，灭点可以不在正中（移轴）。"""

    def __init__(self, at, yaw, f, cx, cy):
        self.at, self.f, self.cx, self.cy = np.array(at, float), f, cx, cy
        self.fwd = A(math.cos(yaw), math.sin(yaw), 0)
        self.right = A(math.sin(yaw), -math.cos(yaw), 0)
        self.yaw = yaw

    def px(self, p):
        """世界里的点 → 图上的像素。"""
        d = np.asarray(p, float) - self.at
        z = d @ self.fwd
        return np.stack([self.cx + self.f * (d @ self.right) / z, self.cy - self.f * d[..., 2] / z], -1)

    def depth(self, p):
        return (np.asarray(p, float) - self.at) @ self.fwd

    def ray(self, u, v):
        return self.fwd + self.right * (u - self.cx) / self.f + A(0, 0, 1) * (self.cy - v) / self.f

    def on(self, u, v, x=None, y=None, z=None):
        """图上的像素落在 x= 或 y= 或 z= 那个面上是哪一点。"""
        d, o = self.ray(u, v), self.at
        t = (x - o[0]) / d[0] if x is not None else (y - o[1]) / d[1] if y is not None else (z - o[2]) / d[2]
        return o + d * t

    def make(self, name):
        """放进 Blender。"""
        import bpy
        c = bpy.data.cameras.new(name)
        o = bpy.data.objects.new(name, c)
        bpy.context.scene.collection.objects.link(o)
        c.sensor_width, c.lens = 36, self.f / W * 36
        c.shift_x, c.shift_y = (W / 2 - self.cx) / W, (self.cy - H / 2) / W
        c.clip_start, c.clip_end = .1, 600
        o.location = self.at
        o.rotation_euler = (math.pi / 2, 0, self.yaw - math.pi / 2)
        return o


PIC = Cam((0, .80, 1.60), 0.0, 900, 690, 485)
SIDE_F, SIDE_D = 1152, 16.0
LANE = -1.6                                     # 人沿哪条线跑：偏镜头这边，斜插的针都在他身后，不挡人


def side(x):
    """侧面的镜头，对着长廊的 x 处。人的脚在第 690 行。"""
    return Cam((x, LANE - SIDE_D, 2.05), math.pi / 2, SIDE_F, W / 2, 690 - SIDE_F * 2.05 / SIDE_D)


if __name__ == '__main__':
    print(f'长廊宽 {2 * HALF} 米，一间 {BAY} 米，{N} 对柱子，从 {START} 到 {END} 米；侧面看一屏 {W / 72:.1f} 米，一共 {(END - START) * 72 / W:.1f} 屏')
    for n, (tip, head, *_) in NEEDLES.items():
        print(n, '针长', round(float(np.linalg.norm(head - tip)), 2), '米，图上从', PIC.px(head).round(), '到', PIC.px(tip).round())
    if sys.argv[1:2] == ['描']:
        from PIL import Image, ImageDraw
        a = np.asarray(Image.open(f'{k.WORK}/ref.png').convert('RGB')).astype(np.float32) / 255
        im = Image.fromarray((255 * a ** 1.6).astype(np.uint8)).resize((W * 2, H * 2), Image.LANCZOS)
        d = ImageDraw.Draw(im)

        def line(P, c, w=2):
            P = np.asarray(P, float)
            U, Z = PIC.px(P) * 2, PIC.depth(P)
            for i in range(len(P) - 1):
                if min(Z[i], Z[i + 1]) > .4:
                    d.line([*U[i], *U[i + 1]], fill=c, width=w)
        red, blue, green, gold = (230, 40, 40), (40, 80, 240), (0, 150, 60), (220, 130, 0)
        X = np.linspace(1, END, 60)
        for s in (1, -1):
            for z in (0, RAIL):
                line(np.c_[X, 0 * X + s * HALF, 0 * X + z], red)
            for i, x in enumerate(PIERS):
                if s > 0 and i < FIRST:
                    continue
                for e in (-1, 1):
                    for y in (PIER_IN, PIER_OUT):
                        line([(x + e * PIER_LONG, s * y, 0), (x + e * PIER_LONG, s * y, SPRING)], blue, 1)
                line([(x, s * PIER_OUT, FIN_LOW), (x, s * (PIER_OUT + FIN), FIN_LOW), (x, s * (PIER_OUT + FIN), 13)], green)
            for j in range(-3, 12):
                x = X0 + NEWEL * j
                line([(x, s * HALF, RAIL), (x, s * HALF, RAIL + .55)], gold, 3)
        t = np.linspace(-1, 1, 41)
        for x in PIERS[FIRST:]:
            line(np.c_[0 * t + x, t * PIER_IN, SPRING + (CROWN - SPRING) * (1 - np.abs(t) ** 1.6)], blue, 1)
        for tip, head, *_ in NEEDLES.values():
            line([tip, head], red, 3)
        for x, y, a_, r, l in SPOOLS.values():
            e = A(math.cos(math.radians(a_)), math.sin(math.radians(a_)), 0) * l / 2
            line([A(x, y, r / 2) - e, A(x, y, r / 2) + e], gold, 4)
        im.save(sys.argv[2], quality=90)
