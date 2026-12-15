"""烛塔造型探索 · 8 个剪影方向（Notan 黑白 + 游戏实际大小预览）

  python tower_silhouettes.py 输出.png

每个方向都守住不变量：白色蜡石、极远、塔顶只有一点油灯大小的静火。
变的是“烛”这个意象怎么读出来——不再是字面的一根蜡烛。
坐标：塔高 = 1.0，x 同单位，原点在塔脚中心。
"""
import math
import random
import sys

from PIL import Image, ImageDraw, ImageFont

S = 2                      # 超采样
CW, CH = 600, 1060         # 单格（最终像素）
BG = (214, 216, 218)
INK = (22, 23, 26)
RIDGE1 = (150, 154, 160)
RIDGE2 = (118, 122, 130)
FLAME = (255, 150, 40)
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"


class Cell:
    def __init__(self, seed):
        self.im = Image.new("RGB", (CW * S, CH * S), BG)
        self.d = ImageDraw.Draw(self.im)
        self.rng = random.Random(seed)
        self.H = 820 * S            # 塔高像素
        self.ox = CW * S / 2
        self.oy = 900 * S           # 塔脚 y
        self.flame = None

    def P(self, x, y):
        return (self.ox + x * self.H, self.oy - y * self.H)

    def poly(self, pts, fill=INK):
        self.d.polygon([self.P(*p) for p in pts], fill=fill)

    def line(self, pts, w, fill=INK):
        self.d.line([self.P(*p) for p in pts], fill=fill, width=max(1, int(w * self.H)), joint="curve")

    def ellipse(self, cx, cy, rx, ry, fill=INK):
        x0, y0 = self.P(cx - rx, cy + ry)
        x1, y1 = self.P(cx + rx, cy - ry)
        self.d.ellipse([x0, y0, x1, y1], fill=fill)

    def lathe(self, prof, cx=0.0, bend=None, fill=INK):
        """prof: [(y, r)] 或 [(y, rl, rr)]；bend(y) 给中心线偏移。"""
        L, R = [], []
        for p in prof:
            y, rl = p[0], p[1]
            rr = p[2] if len(p) > 2 else rl
            c = cx + (bend(y) if bend else 0)
            L.append((c - rl, y))
            R.append((c + rr, y))
        self.poly(L + R[::-1], fill)

    def drip(self, x, y, length, w=0.006, fill=INK):
        """一道蜡泪：上宽下细，末端一个小泪珠。"""
        self.poly([(x - w, y), (x + w, y), (x + w * 0.35, y - length), (x - w * 0.35, y - length)], fill)
        self.ellipse(x, y - length, w * 0.75, w * 1.3, fill)

    def fringe(self, x0, x1, y, n, lmax, w=0.005, bias=None):
        for i in range(n):
            t = (i + self.rng.uniform(0.1, 0.9)) / n
            L = lmax * self.rng.uniform(0.15, 1.0) ** 1.6
            if bias:
                L *= bias(t)
            self.drip(x0 + (x1 - x0) * t, y, L, w * self.rng.uniform(0.7, 1.3))

    def set_flame(self, x, y):
        self.flame = (x, y)

    def finish(self, seed):
        # 塔脚前的两层山脊（喀斯特峰丛）+ 雾：给尺度，也盖住塔脚
        rng = random.Random(seed + 99)
        W = CW * S
        for (base, amp, col, n) in ((0.10, 0.07, RIDGE1, 9), (0.035, 0.05, RIDGE2, 7)):
            pts = [(0, CH * S)]
            peaks = [(rng.uniform(0, W), rng.uniform(0.4, 1.0), rng.uniform(40, 110) * S) for _ in range(n)]
            for px in range(0, W + 1, 4):
                h = 0
                for (pc, ph, pw) in peaks:
                    u = abs(px - pc) / pw
                    h = max(h, ph * max(0.0, 1 - u ** 1.6))     # 馒头形 / 笋形峰
                y = self.oy - (base + amp * h) * self.H
                pts.append((px, y))
            pts.append((W, CH * S))
            self.d.polygon(pts, fill=col)
        if self.flame:
            x, y = self.P(*self.flame)
            r = 5 * S
            self.d.ellipse([x - r, y - r * 1.5, x + r, y + r * 1.5], fill=FLAME)
        return self.im.resize((CW, CH), Image.LANCZOS)


# ------------------------------------------------------------------ 8 个方向

def d1_tears(c):
    """泪檐：层层挑檐被蜡泪压垂，檐口滴成柱。"""
    n = 8
    ys = [0.10 + (0.955 - 0.10) * (i / (n - 1)) ** 0.88 for i in range(n)]
    r_at = lambda y: 0.078 - 0.050 * y
    c.lathe([(0, 0.16), (0.05, 0.10), (0.10, r_at(0.10)), (0.96, r_at(0.96)), (0.975, 0.045), (0.985, 0.045), (0.985, 0)])
    for i, y in enumerate(ys[:-1]):
        r = r_at(y)
        w = r * (2.9 - 0.9 * i / n)
        for sgn in (-1, 1):
            droop = 0.018 + 0.03 * c.rng.random() * (1 - i / n)
            if i == 2 and sgn == 1:      # 一侧塌檐
                w2, droop = w * 0.55, 0.09
            else:
                w2 = w
            # 檐：从塔身挑出，檐尖下垂（被蜡压的，不是起翘）
            c.poly([(0, y + 0.012), (sgn * r, y + 0.016), (sgn * w2 * 0.7, y + 0.006), (sgn * w2, y - droop),
                    (sgn * w2 * 0.97, y - droop - 0.008), (sgn * w2 * 0.6, y - 0.012), (sgn * r, y - 0.006), (0, y - 0.006)])
            gap = ys[i] - (ys[i - 1] if i else 0)
            c.fringe(sgn * r * 1.1, sgn * w2, y - 0.008, 5 + (n - i) // 2, gap * 0.8,
                     bias=lambda t: 0.4 + 0.9 * t)
            if c.rng.random() < 0.6 and i > 0:    # 滴水成柱：接到下一层檐
                x = sgn * w2 * c.rng.uniform(0.75, 0.92)
                c.poly([(x - 0.006, y), (x + 0.006, y), (x + 0.004, ys[i - 1]), (x - 0.004, ys[i - 1])])
    c.set_flame(0, 1.012)


def d2_wick(c):
    """芯存：蜡早已烧尽淌成一座山，只剩一根芯还立着。"""
    # 蜡山：层层蜡池台地（像钙华池 / 梯田）
    steps = [(0.0, 0.47, 0.42), (0.07, 0.43, 0.36), (0.125, 0.35, 0.30), (0.18, 0.285, 0.215),
             (0.235, 0.20, 0.16), (0.29, 0.135, 0.10), (0.34, 0.08, 0.065)]
    for i, (y, rl, rr) in enumerate(steps):
        y1 = steps[i + 1][0] if i + 1 < len(steps) else 0.375
        # 每一级是一口漫出来的蜡池：池沿外鼓、往下收
        c.lathe([(y, rl * 0.86, rr * 0.86), (y1 - 0.022, rl * 0.93, rr * 0.93), (y1 - 0.008, rl * 1.03, rr * 1.03),
                 (y1, rl * 0.98, rr * 0.98)])
        c.fringe(-rl * 1.0, -rl * 0.45, y1 - 0.012, 6, 0.05)
        c.fringe(rr * 0.45, rr * 1.0, y1 - 0.012, 6, 0.05)
    # 芯：细、微弯、焦而不倒；上面挂着几圈没淌完的残蜡
    bend = lambda y: 0.022 * math.sin((y - 0.34) * 4.6) + 0.012 * (y - 0.34)
    prof = [(0.33, 0.040)] + [(y / 100, 0.028 - 0.015 * (y / 100 - 0.36) / 0.64) for y in range(36, 100, 2)]
    c.lathe(prof, bend=bend)
    for (y, r) in ((0.52, 0.046), (0.67, 0.038), (0.81, 0.030)):
        cx = bend(y)
        c.lathe([(y - 0.016, r * 0.55), (y - 0.004, r), (y + 0.004, r), (y + 0.02, r * 0.5)], cx=cx)
        c.fringe(cx - r, cx + r, y - 0.006, 6, 0.07)
    top = bend(0.985)
    c.lathe([(0.975, 0.012), (0.985, 0.030), (0.992, 0.030), (0.992, 0)], cx=top)
    c.set_flame(top, 1.018)


def d3_bundle(c):
    """束烛：一把长短不齐的烛并成一座塔，只剩最高那根还亮。"""
    cols = [(-0.215, 0.036, 0.30, 0.02), (-0.150, 0.040, 0.55, -0.03), (-0.078, 0.046, 0.80, 0.02),
            (0.000, 0.052, 1.00, 0.0), (0.082, 0.044, 0.68, 0.035), (0.150, 0.036, 0.88, -0.02),
            (0.212, 0.038, 0.42, 0.03), (0.268, 0.028, 0.22, -0.02)]
    for (x, r, h, slant) in cols:
        rt = r * 0.62
        # 顶：烧斜的口 + 一圈蜡沿
        c.poly([(x - r, 0), (x + r, 0), (x + rt, h + slant), (x - rt, h - slant)])
        c.poly([(x - rt * 1.25, h - slant - 0.012), (x + rt * 1.25, h + slant - 0.012),
                (x + rt * 1.25, h + slant + 0.004), (x - rt * 1.25, h - slant + 0.004)])
        c.fringe(x - rt * 1.2, x + rt * 1.2, min(h - slant, h + slant) - 0.01, 4, 0.10)
    # 烛与烛之间的连廊（风廊），下面挂泪
    for (xa, xb, y) in ((-0.078, 0.0, 0.62), (0.0, 0.15, 0.56), (0.082, 0.15, 0.40), (-0.15, -0.078, 0.36), (0.0, 0.15, 0.76)):
        c.poly([(xa, y + 0.008), (xb, y + 0.014), (xb, y + 0.002), ((xa + xb) / 2, y - 0.012), (xa, y - 0.004)])
        c.fringe(xa + 0.02, xb - 0.02, y - 0.004, 3, 0.05)
    c.lathe([(0, 0.34, 0.36), (0.05, 0.27, 0.30), (0.09, 0.24, 0.285)])
    c.set_flame(0, 1.03)


def bez(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]


def d4_branch(c):
    """连枝灯：一座灯树，枝上的灯盏全灭了，只剩顶上一盏。"""
    c.lathe([(0, 0.17), (0.03, 0.10), (0.08, 0.055), (0.16, 0.040), (0.9, 0.022), (0.93, 0.03)])

    def dish(x, y, w, tilt=0.0, stub=True):
        c.poly([(x - w, y + 0.010 - tilt), (x + w, y + 0.010 + tilt), (x + w * 0.5, y - 0.012), (x - w * 0.5, y - 0.012)])
        if stub:
            c.poly([(x - w * 0.3, y), (x + w * 0.3, y), (x + w * 0.26, y + 0.03), (x - w * 0.3, y + 0.022)])
        c.fringe(x - w, x + w, y - 0.002, 5, 0.085)

    tiers = [(0.33, 0.30, 0.16), (0.50, 0.235, 0.14), (0.655, 0.165, 0.11), (0.785, 0.10, 0.075)]
    for i, (y, w, rise) in enumerate(tiers):
        for sgn in (-1, 1):
            broken = (i == 1 and sgn == 1)
            tip = (sgn * w, y + rise)
            pts = bez((0, y), (sgn * w * 0.95, y - 0.01), tip)
            if broken:
                pts = pts[:14]
            for k in range(len(pts) - 1):
                t = k / 24
                c.line([pts[k], pts[k + 1]], 0.030 * (1 - t) + 0.011 * t)
            if broken:      # 断枝：灯盏只靠一根线吊着
                e = pts[-1]
                c.line([e, (e[0] + 0.012, e[1] - 0.16)], 0.003)
                dish(e[0] + 0.012, e[1] - 0.175, 0.04, tilt=0.012, stub=False)
            else:
                dish(tip[0], tip[1] + 0.006, 0.046 - 0.004 * i, tilt=(0.008 if (i == 0 and sgn == -1) else 0))
    c.poly([(-0.065, 0.955), (0.065, 0.955), (0.035, 0.925), (-0.035, 0.925)])
    c.fringe(-0.06, 0.06, 0.93, 5, 0.06)
    c.poly([(-0.018, 0.955), (0.018, 0.955), (0.016, 0.985), (-0.018, 0.98)])
    c.set_flame(0, 1.012)


def d5_shade(c):
    """罩骨：烛身细如一线，外面罩着一座镂空的灯罩城，罩破了一面。"""
    c.lathe([(0, 0.11), (0.05, 0.05), (0.12, 0.032), (0.96, 0.022), (0.975, 0.04), (0.985, 0.04), (0.985, 0)])
    y0, y1 = 0.40, 0.90
    R = lambda y: 0.060 + 0.175 * math.sin(math.pi * (y - y0) / (y1 - y0)) ** 0.75
    # 竖骨（灯笼的经线）
    for k in range(-5, 6):
        th = k * math.pi / 11
        pts = []
        for i in range(41):
            y = y0 + (y1 - y0) * i / 40
            x = R(y) * math.sin(th)
            if k >= 3 and y < 0.63:           # 破的一面：下半截骨头散开、耷拉
                brk = (0.63 - y)
                x += brk * (0.35 + 0.12 * (k - 3))
                if brk > 0.12 + 0.03 * (5 - k):
                    continue
            pts.append((x, y))
        c.line(pts, 0.0065)
    # 环廊（纬线）：越靠中间越密，是一层层风廊
    for i, y in enumerate((0.40, 0.47, 0.535, 0.60, 0.665, 0.73, 0.795, 0.855, 0.90)):
        xr = R(y) * (0.42 if (y < 0.63 and y > 0.41) else 1.0)   # 破面那侧的环断掉
        c.poly([(-R(y), y + 0.006), (xr, y + 0.006), (xr, y - 0.006), (-R(y), y - 0.006)])
        c.fringe(-R(y), xr, y - 0.004, 7, 0.035)
    # 没破的罩面：几片残存的实墙 / 纸
    for (ka, kb, ya, yb) in ((-5, -3, 0.60, 0.73), (-2, 0, 0.73, 0.855), (-4, -2, 0.47, 0.535), (1, 3, 0.795, 0.90), (0, 1, 0.60, 0.665)):
        xa = lambda y: R(y) * math.sin(ka * math.pi / 11)
        xb = lambda y: R(y) * math.sin(kb * math.pi / 11)
        c.poly([(xa(ya), ya), (xb(ya), ya), (xb(yb), yb), (xa(yb), yb)])
    c.lathe([(0.895, 0.062), (0.93, 0.05), (0.935, 0.03)])
    c.lathe([(0.385, 0.03), (0.40, 0.064), (0.41, 0.06)])
    # 掉下去的一截环，斜挂着
    c.line([(0.20, 0.50), (0.30, 0.37), (0.27, 0.30)], 0.006)
    c.set_flame(0, 1.012)


def d6_peak(c):
    """蜡峰：它本来是群山里的一座石峰，蜡从顶上淌下来把它裹白了。"""
    rng = c.rng
    prof = []
    for i in range(0, 64):
        y = i / 100
        t = y / 0.63
        rl = 0.30 * (1 - t) ** 0.55 + 0.045
        rr = 0.26 * (1 - t) ** 0.75 + 0.045
        # 喀斯特的陡壁与肩台
        rl += 0.05 * (1 if 0.18 < y < 0.34 else 0) + 0.012 * math.sin(y * 60)
        rr += 0.06 * (1 if 0.30 < y < 0.46 else 0) + 0.010 * math.sin(y * 47 + 1)
        prof.append((y, rl, rr))
    c.lathe(prof)
    # 旁边连着一座矮峰（笋形）
    c.poly([(-0.44, 0), (-0.40, 0.16), (-0.365, 0.27), (-0.335, 0.30), (-0.30, 0.22), (-0.22, 0)])
    # 穿洞（月亮洞）：山体上一个透天的洞
    c.ellipse(0.10, 0.215, 0.050, 0.038, fill=BG)
    c.fringe(0.06, 0.14, 0.25, 4, 0.03)
    # 肩台上淌下来的蜡帘
    c.fringe(-0.40, -0.20, 0.18, 12, 0.11)
    c.fringe(0.17, 0.33, 0.30, 10, 0.12)
    c.fringe(-0.16, -0.08, 0.34, 5, 0.07)
    # 峰顶之上才是人造的塔：细、直、三圈薄檐
    c.lathe([(0.60, 0.055), (0.66, 0.032), (0.97, 0.020), (0.98, 0.036), (0.988, 0.036), (0.988, 0)])
    for y in (0.70, 0.80, 0.89):
        w = 0.058 - (y - 0.7) * 0.07
        c.poly([(-w, y - 0.006), (w, y - 0.006), (w * 0.6, y + 0.008), (-w * 0.6, y + 0.008)])
        c.fringe(-w, w, y - 0.006, 5, 0.05)
    c.set_flame(0, 1.014)


def d7_needle(c):
    """针塔：一根扎在大地上的针，火在针眼里，线把它和群山缝在一起。"""
    lean = lambda y: 0.085 * y + 0.035 * y * y
    prof = [(0, 0.050)]
    for i in range(1, 101):
        y = i / 100
        if y < 0.78:
            r = 0.046 - 0.026 * (y / 0.78)
        elif y < 0.94:
            r = 0.020 + 0.022 * math.sin(math.pi * (y - 0.78) / 0.16)     # 针眼处鼓起
        else:
            r = 0.020 * max(0.0, 1 - (y - 0.94) / 0.06) ** 0.8
        prof.append((y, max(r, 0.0015)))
    c.lathe(prof, bend=lean)
    ex, ey = lean(0.86), 0.86
    c.ellipse(ex, ey, 0.017, 0.058, fill=BG)       # 针眼
    # 线：从针身拉向四周山头，绷直；有两根断了，垂着
    for (y, tx, ty) in ((0.80, -0.62, 0.10), (0.80, 0.62, 0.16), (0.66, -0.62, 0.22), (0.58, 0.62, 0.05), (0.90, -0.62, 0.42)):
        c.line([(lean(y), y), (tx, ty)], 0.0035)
    for (y, dx) in ((0.72, 0.10), (0.50, -0.09)):
        pts = [(lean(y) + dx * t, y - 0.30 * t ** 0.6 - 0.02 * math.sin(t * 6)) for t in [i / 20 for i in range(21)]]
        c.line(pts, 0.0035)
    # 断开的灯骨环：被线穿着悬在针身周围
    for (y, rx, a0, a1) in ((0.50, 0.15, 20, 200), (0.38, 0.19, 190, 330), (0.62, 0.10, -30, 140)):
        cx = lean(y)
        pts = [(cx + rx * math.cos(math.radians(a)), y + rx * 0.22 * math.sin(math.radians(a))) for a in range(a0, a1, 4)]
        c.line(pts, 0.007)
    c.lathe([(0, 0.15), (0.03, 0.08), (0.07, 0.05)])
    c.set_flame(ex, ey - 0.02)


def d8_stand(c):
    """灯台：一座豆形灯台，顶上托着一口浅盘，蜡从盘沿漫出来垂成帘。"""
    prof = [(0, 0.20), (0.02, 0.19), (0.05, 0.12), (0.10, 0.065), (0.16, 0.042), (0.26, 0.040)]
    c.lathe(prof)
    c.lathe([(0.25, 0.040), (0.74, 0.030)])
    for (y, r) in ((0.30, 0.074), (0.47, 0.060), (0.62, 0.050)):     # 节（每一节是一圈廊）
        c.lathe([(y - 0.03, 0.036), (y - 0.008, r), (y + 0.006, r), (y + 0.03, 0.034)])
        c.poly([(-r * 1.35, y + 0.004), (r * 1.35, y + 0.004), (r * 1.2, y - 0.006), (-r * 1.2, y - 0.006)])
        c.fringe(-r * 1.3, r * 1.3, y - 0.004, 6, 0.06)
    # 托 + 盘：像一只高足豆，盘底是一道弧（不是横梁），盘口薄；右边缺了一口
    c.lathe([(0.72, 0.030), (0.77, 0.040), (0.81, 0.075), (0.84, 0.125), (0.862, 0.175, 0.165), (0.876, 0.205, 0.150),
             (0.884, 0.212, 0.150), (0.884, 0.0)])
    c.poly([(0.150, 0.884), (0.150, 0.862), (0.172, 0.872), (0.165, 0.884)])
    # 漫出盘沿的蜡帘：左边重、长，右边稀
    c.fringe(-0.210, -0.05, 0.870, 13, 0.22, w=0.0055, bias=lambda t: 1.1 - 0.75 * t)
    c.fringe(0.02, 0.150, 0.866, 6, 0.10, w=0.005)
    c.drip(-0.203, 0.874, 0.30, 0.007)
    # 盘心：一截残烛桩，火在上面
    c.poly([(-0.045, 0.882), (0.040, 0.882), (0.034, 0.922), (-0.01, 0.936), (-0.045, 0.914)])
    c.set_flame(-0.004, 0.968)


DESIGNS = [
    ("① 泪檐", "层层挑檐被蜡压垂，\n檐口滴水成柱", d1_tears),
    ("② 芯存", "蜡早烧尽、淌成一座山，\n只剩一根芯还立着", d2_wick),
    ("③ 束烛", "一把长短不齐的烛并成塔，\n只有最高那根还亮", d3_bundle),
    ("④ 连枝灯", "一座灯树，枝上灯盏全灭，\n只剩顶上一盏", d4_branch),
    ("⑤ 罩骨", "烛身细如一线，外罩一座\n镂空灯罩城，破了一面", d5_shade),
    ("⑥ 蜡峰", "本是群山里的一座石峰，\n被淌下来的蜡裹白", d6_peak),
    ("⑦ 针塔", "扎在大地上的一根针，\n火在针眼里，线缝住群山", d7_needle),
    ("⑧ 灯台", "豆形灯台托一口浅盘，\n蜡漫出盘沿垂成帘", d8_stand),
]


def ingame(cell_img):
    """缩到游戏里的实际大小（塔高约 170 px），白塔、灰雾天，最近邻放大 2 倍。"""
    w, h = 124, 212
    small = cell_img.resize((w, int(w * CH / CW)), Image.BOX).crop((0, 0, w, h))
    out = Image.new("RGB", (w, h))
    px, sp = out.load(), small.load()
    for y in range(h):
        sky = 92 + int(48 * y / h)
        for x in range(w):
            r, g, b = sp[x, y]
            fog = max(0.0, (y - h * 0.62) / (h * 0.38)) ** 1.3
            if r > 200 and g < 200 and b < 120:           # 火
                px[x, y] = (255, 244, 220)
            elif r < 105:                                   # 塔 → 白蜡石，脚下入雾
                v = int(206 * (1 - fog * 0.55) + (sky + 8) * fog * 0.55)
                px[x, y] = (v, v, v - 5)
            elif r < 185:                                   # 山
                v = int((62 if r < 135 else 84) * (1 - fog * 0.3) + sky * fog * 0.3)
                px[x, y] = (v, v + 2, v + 8)
            else:
                px[x, y] = (sky, sky + 3, sky + 9)
    return out.resize((w * 2, h * 2), Image.NEAREST)


def main():
    out = sys.argv[1]
    cols, rows = 4, 2
    pad, head, cap = 26, 110, 150
    gw = CW // 2 + 248 + 20            # 每格：Notan（缩半）+ 游戏大小预览
    gh = CH // 2 + cap
    W = pad + cols * (gw + pad)
    Hh = head + rows * (gh + pad) + 10
    sheet = Image.new("RGB", (W, Hh), (236, 236, 234))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(FONT, 40)
    f_n = ImageFont.truetype(FONT, 32)
    f_s = ImageFont.truetype(FONT, 21)
    d.text((pad, 22), "烛塔造型探索 · 8 个剪影方向", font=f_t, fill=(20, 20, 22))
    d.text((pad + 600, 38), "每格左：黑白剪影（看形）  右：游戏里的实际大小 ×2（看远处读不读得出）  橙点 = 塔顶那一点静火",
           font=f_s, fill=(90, 90, 95))
    for i, (name, desc, fn) in enumerate(DESIGNS):
        c = Cell(i * 7 + 3)
        fn(c)
        img = c.finish(i)
        x = pad + (i % cols) * (gw + pad)
        y = head + (i // cols) * (gh + pad)
        sheet.paste(img.resize((CW // 2, CH // 2), Image.LANCZOS), (x, y))
        sheet.paste(ingame(img), (x + CW // 2 + 20, y + 40))
        d.text((x + 4, y + CH // 2 + 12), name, font=f_n, fill=(20, 20, 22))
        d.multiline_text((x + 4, y + CH // 2 + 58), desc, font=f_s, fill=(70, 70, 75), spacing=6)
    sheet.save(out)


if __name__ == "__main__":
    main()
