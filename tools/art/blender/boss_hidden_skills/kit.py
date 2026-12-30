"""二十个技能的分镜共用的东西：起一格、铺底图、画火、放单独的剑、把线环扯成鞭子、石柱、布、粗绳，还有几种"换一种演法"的后期。

坐标同 boss_moves：x 右、y 往里、z 上，单位米，人都站在 y = 0 那条线上；c 是 comp.Comp，s 是 hid_rend.Shore。
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("TAPER_MOVES", os.path.join(HERE, "..", "boss_moves")))
import where  # noqa: E402
from comp import GOLD, WARM, WHITE, Comp, arc, crack, curtain, dust, ring, splash  # noqa: E402,F401
from hid_rend import S, SH, VEL, Shore, _tx, flipw, moon, rip, swell  # noqa: E402,F401
from rend import B, npz  # noqa: E402

VEL.update({"拖跑": (7., 0, 0), "扑斩": (6.5, 0, -1.), "拖人": (7.5, 0, 0), "倒扎": (0, 0, -13.), "扎地": (0, 0, -9.), "高撩": (1., 0, 4.), "反手撩": (1., 0, 5.),
            "劈到底": (2., 0, -7.), "掌": (5., 0, 0), "扫腿": (2.5, 0, -1.), "踹": (2., 0, 0), "低扫鞭": (2.5, 0, -1.), "横断": (5., 0, 0), "剑首": (4.5, 0, 0), "倒走": (-3., 0, 0), "短刺": (4., 0, 0)})
LO = "lo" in sys.argv
W, H, SP = (560, 350, 8) if LO else (1120, 700, 36)
Q = W / 1120
INK = (10, 10, 12)
ROW, PPM = 640., 104.          # 白岸那张图里，人站的那一行；每米多少像素
CAPE = ("披风左", "披风右")
FIRED = ("左臂", "右肘", "兜帽", "剑", "披风", "长衣")


# ================================================================ 起一格、收一格
def shot(cx, wm, gy=.83):
    """cx 镜头对着哪儿，wm 画面多少米宽，gy 地面在画面几成高。"""
    return Shore(cx, wm, W, H, gy, SP)


def plate(s, x0=0., ppm=PPM, dim=1., flipx=False, im=None):
    """白岸底图。x0：人站的 x = 0 对着图正中往右多少米；ppm 小于 104 就是把远处推得更远（画面要很宽时用）。"""
    im = im or Image.open(SH).convert("RGB")
    if flipx:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    ppm = min(ppm, 1343 / s.wm, 767 / s.wm * s.W / s.H)       # 画面太宽，图就缩着用
    k, u = ppm / s.ppm, 672 + (s.cx + x0) * ppm
    b = np.array([u - s.W / 2 * k, ROW - s.gy * k, u + s.W / 2 * k, ROW + (s.H - s.gy) * k])
    b[[0, 2]] += max(0, -b[0]) - max(0, b[2] - 1344)
    b[[1, 3]] += max(0, -b[1]) - max(0, b[3] - 768)
    assert b[0] > -2 and b[2] < 1346 and b[1] > -3 and b[3] < 771, b
    s.box = b                                                 # 裁的是图里哪一块，找海平线要用
    o = im.resize((s.W, s.H), Image.BICUBIC, box=tuple(np.clip(b, 0, [1344, 768] * 2)))
    return o if dim == 1 else o.point(lambda v: int(v * dim))


def go(s, name, x0=1.6, mirror=.45, back=None, floor=(-8., 9.), k=1., **kw):
    """渲人物，铺底图，先画人后面的东西 back(c)，再画倒影。回来的 c 上还没有人：自己 c.raw(name)。"""
    s.floor(y0=floor[0], y1=floor[1])
    s.lit(k)
    s.out(name)
    c = Comp(plate(s, x0, **kw))
    if back:
        back(c)
    if mirror:
        flipw(c, name, s.gy, mirror)
    return c


def solo(name, cx, wm, draw, gy=.83, k=1.):
    """只渲人不要地，存成 raw/名字.png，给残影、影子、线描用。draw(s) 里摆人。"""
    s = shot(cx, wm, gy)
    draw(s)
    s.lit(k)
    s.out(name)
    return s


def fin(c, name, v=.34):
    c.vig(v).save(name)


def mask(c, al, col, a=1.):
    """把一张灰图当成 col 颜色的一层叠上去。"""
    if a < 1:
        al = al.point(lambda v: int(v * a))
    G = Image.new("RGBA", c.im.size, (*col, 0))
    G.putalpha(al)
    return c.lay(G)


# ================================================================ 火（平面上的，苗子用 BOSS 身上那张动图）
_F = {}


def _flame():
    if not _F:
        sys.path.insert(0, where.HIDDEN)
        import flame
        _F.update(m=flame, im=cv2.imread(where.DATA + "hidden/火苗.jpg", 0).astype(np.float32) / 255)
    return _F["m"], _F["im"]


class Fire:
    """攒一层火：lick() 一簇一簇往上加，最后 on(c) 一次叠上去（只加亮，不挡后头）。"""

    def __init__(self, s, seed=1):
        self.s, self.h, self.g = s, np.zeros((s.H, s.W), np.float32), np.random.default_rng(seed)

    def lick(self, p, height, up=(0., -1.), wide=.5, gain=1., flip=None, frame=None, mix=.38, root=0.):
        """p 根在画面哪儿（像素），height 多高（像素），up 往哪边烧，wide 宽是高的几成，mix 叠在一起的地方亮多少（一大片火要小，不然糊成白的），root 根上多长一截淡掉。"""
        m, im = _flame()
        g = self.g
        f = g.integers(0, m.FRAMES * 2) if frame is None else frame
        t = im[(f // m.COLS) * m.CH:(f // m.COLS + 1) * m.CH, (f % m.COLS) * m.CW:(f % m.COLS + 1) * m.CW]
        if root:
            t = t * np.clip((m.CH * .97 - np.arange(m.CH)) / (m.CH * root), 0, 1)[:, None].astype(np.float32)
        u = np.asarray(up, float)
        u = u / max(np.linalg.norm(u), 1e-6)
        r = np.array([-u[1], u[0]]) * (g.choice([-1, 1]) if flip is None else flip)
        ky, kx = height / (m.CH * .92), height * wide / (m.CW * .72)
        o = np.asarray(p, float) - r * (m.CW / 2 * kx) + u * (m.CH * .945 * ky)
        M = np.array([[r[0] * kx, -u[0] * ky, o[0]], [r[1] * kx, -u[1] * ky, o[1]]])
        q = cv2.warpAffine(t, M, (self.s.W, self.s.H), flags=cv2.INTER_AREA if ky < .5 else cv2.INTER_LINEAR)
        self.h = np.maximum(self.h, q * gain) + np.minimum(self.h, q * gain) * mix
        return self

    def wall(self, x0, x1, hf, y=0., step=.13, wide=.55, up=(0., -1.), jit=.35, gain=1., mix=.05):
        """沿水面一溜火：hf(x) 每处多高（米）。"""
        for x in np.arange(x0, x1, step):
            h = float(hf(x)) * self.g.uniform(1 - jit, 1 + jit)
            if h < .03:
                continue
            q = self.s.px([x + self.g.normal(0, step * .4), y + self.g.normal(0, .05), 0.])
            self.lick(q + [0, 3 * Q], h * self.s.ppm, up, wide * self.g.uniform(.7, 1.3), gain * self.g.uniform(.7, 1.1), mix=mix)
        return self

    def sheet(self, x0, x1, hf, y=.4, lean=0., seed=0, root=.16):
        """一整堵火墙：一簇一簇叠着往上窜，越高越薄；只有贴着水的根上发白。"""
        g = self.g
        for lv, (z, h, st, w, gain) in enumerate(((.42, .58, .30, .44, .40), (.22, .60, .24, .44, .46), (.0, .62, .17, .46, .56), (.0, .34, .12, .5, .70))):
            for x in np.arange(x0, x1, st):
                top = float(hf(x)) * g.uniform(.72, 1.18)
                if top < .05:
                    continue
                q = self.s.px([x + g.normal(0, st * .4) + lean * top * z, y - .15 * lv, top * z * g.uniform(.7, 1.3)])
                self.lick(q + [0, 3 * Q], top * h * self.s.ppm, (lean + g.normal(0, .10), -1.), w * g.uniform(.8, 1.3), gain * g.uniform(.75, 1.15), mix=.05)
        return self.wall(x0, x1, lambda x: min(hf(x), 1.) * root, y - .7, .07, .8, (lean, -1.), .4, .95, .2)

    def along(self, P, hf, turn=0., lay=1., wide=.5, gain=1., n=None, mix=.2, root=.30):
        """沿一条画面里的线 P 冒火：火往线的左手边烧，turn 再转多少度，lay 1 是垂直、0 是全顺着线往回倒；hf(0..1) 多高（像素）。"""
        P = np.asarray(P, float)
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-6)[:, None]
        N = np.stack([T[:, 1], -T[:, 0]], 1)
        n = n or len(P)
        for u in (np.arange(n) + self.g.uniform(.2, .8, n)) / n:
            i = min(int(u * (len(P) - 1)), len(P) - 1)
            d = N[i] * lay - T[i] * (1 - lay)
            a = np.radians(turn + self.g.normal(0, 7))
            d = np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)])
            self.lick(P[i], float(hf(u)) * self.g.uniform(.7, 1.3), d, wide * self.g.uniform(.7, 1.3), gain * self.g.uniform(.8, 1.1), mix=mix, root=root)
        return self

    def blade(self, p, d, long, wide, back=(0., 0.), licks=46, gain=.72):
        """一把火剑：从 p 朝 d 伸出去 long 像素、连火带刃 wide 像素宽。中间一道细亮芯是刃，火顺着刃往尖上跑，back = 抡起来被甩向哪边（像素方向）。"""
        d = np.asarray(d, float) / np.linalg.norm(d)
        n = np.array([d[1], -d[0]])
        p, back = np.asarray(p, float), np.asarray(back, float)
        for k in range(3):
            self.lick(p + n * self.g.normal(0, wide * .06), long * self.g.uniform(.90, 1.05), d, wide / long * self.g.uniform(.9, 1.3), gain * .9, mix=.10)
        for k in range(licks):
            u = (k + self.g.random()) / licks * .96
            sg = self.g.choice([-1, 1]) if not back.any() else np.sign(n @ back) * self.g.choice([1, 1, 1, -1])
            v = d * .75 + n * sg * self.g.uniform(.2, .5) + back * self.g.uniform(.5, 1.1)
            self.lick(p + d * long * u + n * sg * wide * .06, wide * self.g.uniform(.9, 1.9) * (1.2 - .5 * u), v, .5, gain * self.g.uniform(.75, 1.05), mix=.08)
        core = np.zeros_like(self.h)
        q = p[None] + d[None] * np.linspace(0, long * .985, 60)[:, None]
        w = wide * .070 * np.clip((1 - np.linspace(0, 1, 60)) / .10, 0, 1) ** .7 * np.linspace(1.15, .75, 60)
        poly = np.concatenate([q + n * w[:, None], (q - n * w[:, None])[::-1]])
        cv2.fillPoly(core, [np.round(poly * 8).astype(np.int32)], 1., cv2.LINE_AA, 3)
        self.h = np.maximum(self.h, cv2.GaussianBlur(core, (0, 0), max(1.1 * Q, .6)))
        return self

    def rgb(self, power=1.35):
        m, _ = _flame()
        lin = m.color(np.clip(self.h, 0, 1)) * power
        return Image.fromarray((np.clip(lin, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), "RGB")

    def on(self, c, a=1., power=1.35, mirror=0., glow=.6):
        """叠上去；mirror：水里的倒影多亮。"""
        im = self.rgb(power)
        if mirror:
            gy = int(round(self.s.gy))
            r = im.crop((0, max(0, 2 * gy - self.s.H), self.s.W, gy)).transpose(Image.FLIP_TOP_BOTTOM)
            z = Image.new("RGB", im.size)
            z.paste(r, (0, gy))
            c.light(z.filter(ImageFilter.GaussianBlur(1.6 * Q)), a * mirror, .4)
        c.light(im, a, glow)
        return c


def embers(c, s, box, n=60, seed=3, a=.9, up=1.):
    """火星：box = (x0, x1, z0, z1)，米。"""
    g = np.random.default_rng(seed)
    L = Image.new("L", (c.W * 2, c.H * 2), 0)
    d = ImageDraw.Draw(L)
    for _ in range(n):
        q = s.px([g.uniform(box[0], box[1]), g.uniform(-.6, .8), box[2] + (box[3] - box[2]) * g.random() ** 1.5]) * 2
        r, v = g.uniform(.8, 2.6) * Q, g.uniform(2, 9) * Q * up
        d.line([tuple(q), (q[0] + g.normal(0, 3) * Q, q[1] + v)], fill=int(255 * a * g.uniform(.4, 1)), width=max(1, round(r * 1.6)))
    return mask(c, L.resize((c.W, c.H), Image.BOX), (255, 232, 196))


# ================================================================ 单独摆的东西
def steel(s):
    return _tx(s, "隐剑", "剑_底色.jpg", "剑_法线.jpg", rough=.35, spec=.5, val=1.2)


def swordat(s, p, th, y=0., size=1., spin=0.):
    """他那把剑单独放：握把在 (x, z)，剑尖朝 th 度（画面里逆时针，90 朝上），spin 绕剑身转多少度。回剑尖在哪。"""
    d = npz("hidden")
    V = d["剑_V"].astype(float) * size
    a, b = np.radians(spin), np.radians(th)
    V = V @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]).T
    V = V @ np.array([[np.cos(b), 0, -np.sin(b)], [0, 1, 0], [np.sin(b), 0, np.cos(b)]]).T
    s.add("剑", V + [p[0], y, p[1]], d["ST"], steel(s), d["SUV"])
    return np.array([p[0] + np.cos(b) * float(d["剑_长"]) * size, y, p[1] + np.sin(b) * float(d["剑_长"]) * size])


def smooth_path(K, n=200):
    """过一串点的圆滑线（世界坐标），按长短匀开。"""
    from scipy.interpolate import CubicSpline
    K = np.asarray(K, float)
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1) ** .5)]
    P = CubicSpline(u, K)(np.linspace(0, u[-1], 800))
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(0, l[-1], n)
    return np.stack([np.interp(q, l, P[:, k]) for k in range(3)], 1)


def whip(s, K, th=1.5, a0=0., a1=360.):
    """线环从中间扯开、沿着 K 拉直：还是那圈黑线和针结。a0..a1：用环上哪一段。"""
    d = npz("hidden")
    V = d["站_W"].astype(float)
    C = V.mean(0)
    _, _, w = np.linalg.svd(V - C, full_matrices=False)
    q = V - C
    x, z, h = q @ w[0], q @ w[1], q @ w[2]
    r, t = np.hypot(x, z), np.degrees(np.arctan2(z, x)) % 360
    P = smooth_path(K, 400)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.cross(T, [0., 1., 0])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
    u = np.clip((t - a0) / (a1 - a0), 0, 1) * (len(P) - 1)
    i = np.minimum(u.astype(int), len(P) - 2)
    f = (u - i)[:, None]
    X = P[i] * (1 - f) + P[i + 1] * f + N[i] * ((r - .73) * th)[:, None] + np.array([0, 1., 0]) * (h * th)[:, None]
    F = d["RT"]
    k = t[F]
    F = F[(k.max(1) - k.min(1) < 90) & (k.min(1) >= a0) & (k.max(1) <= a1)]
    s.add("鞭", X, F, _tx(s, "隐环", "线环_底色.jpg", "线环_法线.jpg", rough=.5), d["RUV"])
    return P


def rope(s, P, r=.10, twist=5., y=None, col=(.012, .012, .014), strands=3):
    """一根拧起来的粗黑绳（三股）。P 一串点（米），twist 每米拧几圈。"""
    P = smooth_path(P, max(60, int(len(P) * 60)))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.cross(T, [0, 1., .01])
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    N = np.cross(T, A)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    m = s.mat("粗绳", col=col, rough=.55, spec=.5)
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    for k in range(strands):
        w = 2 * np.pi * (k / strands + l * twist / max(r / .1, .5))
        C = P + (A * np.cos(w)[:, None] + N * np.sin(w)[:, None]) * r * .52
        V = C[:, None] + (A[:, None] * np.cos(a)[None, :, None] + N[:, None] * np.sin(a)[None, :, None]) * r * .56
        n, q = V.shape[:2]
        i = np.arange(n * q).reshape(n, q)
        F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
        s.add("绳", V.reshape(-1, 3), F, m)
    return P


def noise(shape, cells, seed):
    """几层叠起来的平滑乱数，-1..1。"""
    g, o = np.random.default_rng(seed), np.zeros(shape, np.float32)
    for k, c in enumerate(cells):
        o += cv2.resize(g.normal(0, 1, (max(2, c[0]), max(2, c[1]))).astype(np.float32), shape[::-1], interpolation=cv2.INTER_CUBIC) / (k + 1)
    return o / np.abs(o).max()


def pillar(s, at=(0, 0, 0), h=9., r=.46, tilt=0., cut=0., eye=None, flare=1., seed=4, yaw=20., upto=None, lift=0., tex=True):
    """海里那种白石柱：有棱有面，根上化开一圈。tilt 绕切口往右倒多少度；cut 从多高切断（只留上半截，底下那截用 upto 另画）；
    eye = (多高, 孔多高, 孔多宽) 开个针眼，就成了一根针。回一个函数：柱面上离底 z 米的地方在世界哪儿。"""
    n, m = 220, 72
    z = np.linspace(cut, upto or h, n)
    a = np.linspace(0, 2 * np.pi, m) + np.pi / 2                                  # 接缝在背后
    u = z / h
    face = 1 / np.maximum(np.cos(((a + .35) % (np.pi / 3)) - np.pi / 6), .1)      # 六棱
    N1, N2 = noise((n, m), ((3, 7), (6, 15), (14, 34)), seed), noise((n, m), ((3, 14), (5, 44)), seed + 1)
    N1[:, -1], N2[:, -1] = N1[:, 0], N2[:, 0]
    R = r * (1.06 - .16 * u)[:, None] * (.60 + .40 * face[None]) * (1 + .10 * N1 + .07 * N2)
    foot = np.exp(-z / (h * .035)) * flare
    R = R + (foot * r * 2.1)[:, None] * (1 + .5 * noise((n, m), ((2, 14), (2, 30)), seed + 2))
    top = np.clip((h - z) / (h * .035), 0, 1) ** .6
    R *= np.maximum(top, .02)[:, None]
    X, Y, Zz = R * np.cos(a), R * np.sin(a), np.repeat(z[:, None], m, 1) + .10 * r * N1
    i = np.arange(n * m).reshape(n, m)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    V = np.stack([X, Y, Zz], -1).reshape(-1, 3)
    uv = np.stack([np.repeat((a / (2 * np.pi))[None], n, 0) * 6.28 * r, np.repeat(z[:, None], m, 1)], -1).reshape(-1, 2)
    if eye:
        ez, eh, ew = eye                                      # 针眼：把孔里的面去掉，两边的棱往孔边上靠
        q = ((V[:, 2] - ez) / (eh / 2)) ** 2 + (V[:, 0] / (ew / 2)) ** 2
        F = F[~(q[F] < 1).all(1)]
    cap = len(V)
    V = np.vstack([V, [[0, 0, cut]]])
    uv = np.vstack([uv, [[0, cut]]])
    F3 = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]], np.stack([i[0, 1:], i[0, :-1], np.full(m - 1, cap)], 1)])
    t = np.radians(tilt)

    def place(P):
        P = np.asarray(P, float) - [0, 0, cut]
        return np.stack([P[..., 0] * np.cos(t) + P[..., 2] * np.sin(t), P[..., 1], -P[..., 0] * np.sin(t) + P[..., 2] * np.cos(t) + cut + lift], -1) + np.asarray(at, float)
    c, q = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    if not eye:
        V[:, :2] = V[:, :2] @ np.array([[c, q], [-q, c]])
    s.add("柱", place(V), F3, stone(s), uv)
    return place


def stone(s):
    """白蜡石的料：顺着柱身一道一道的蜡流。"""
    k = "柱石"
    if k not in s.m:
        m = s.mat(k, col=(.60, .58, .54), rough=.62, spec=.3)
        T, L = m.node_tree, m.node_tree.links.new
        g = T.nodes.new("ShaderNodeUVMap")
        p = T.nodes.new("ShaderNodeMapping")
        p.inputs["Scale"].default_value = (7., .42, 1.)
        t = T.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = 1.6, 9.
        r = T.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = .34, (.085, .08, .075, 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = .66, (.50, .48, .45, 1)
        b = T.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .8, .05
        q = T.nodes["Principled BSDF"]
        L(g.outputs["UV"], p.inputs["Vector"])
        L(p.outputs[0], t.inputs["Vector"])
        L(t.outputs["Fac"], r.inputs[0])
        L(r.outputs[0], q.inputs["Base Color"])
        L(t.outputs["Fac"], b.inputs["Height"])
        L(b.outputs[0], q.inputs["Normal"])
    return s.m[k]


def shellcloth():
    """他身上那种布：白蜡壳一长条一长条拿黑线缝起来。从他整身的贴图里裁六条拼成一张，回 (底色, 法线) 的路径。"""
    o = [B + "tex/壳布_%s.jpg" % k for k in ("底色", "法线")]
    if not all(os.path.exists(q) for q in o):
        os.makedirs(B + "tex", exist_ok=True)
        box = [(285, 45, 333, 322), (366, 22, 414, 330), (76, 14, 114, 436), (576, 42, 624, 322), (738, 24, 788, 310), (136, 34, 168, 428)]
        for q, src in zip(o, ("整身_底色.jpg", "整身_法线.jpg")):
            im = Image.open(where.DATA + "hidden/" + src).convert("RGB")
            k = im.width / 1000
            S_ = Image.new("RGB", (256 * len(box), 1280))
            for i, r in enumerate(box):
                S_.paste(im.resize((256, 1280), Image.LANCZOS, box=tuple(v * k for v in r)), (256 * i, 0))
            if "底色" in q:                                   # 两条中间：一道暗缝，黑线斜着来回缝
                d, g = ImageDraw.Draw(S_), np.random.default_rng(3)
                for i in range(1, len(box)):
                    d.line([(256 * i + g.normal(0, 2), y) for y in range(0, 1281, 40)], fill=(26, 25, 24), width=7)
                    for y in range(10, 1280, 34):
                        d.line([(256 * i - 17 + g.normal(0, 3), y + g.normal(0, 4)), (256 * i + 17 + g.normal(0, 3), y + 15 + g.normal(0, 4))], fill=(14, 13, 13), width=5)
            S_.save(q, quality=93)
    return o


def cloth(s, corner, seed=3, fold=.15, waves=3.2, size=(60, 72), hole=(), name="布", torn=.10, sag=.0, sway=.10, poke=None):
    """一大块壳布：corner 四个角（左上、右上、右下、左下，世界坐标），带褶子，上沿下坠 sag 米，下沿是破的；
    hole = [(u, v, 半径)] 剑捅出来的洞；poke = (u, v, 半径, (dx, dy, dz)) 被里头的东西顶起来一个尖。回 (u, v) → 世界坐标 的函数。"""
    n, m = size[0] * 3, size[1] * 3
    A, B_, C, D = (np.asarray(q, float) for q in corner)
    v, u = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij")
    P = A * ((1 - u) * (1 - v))[..., None] + B_ * (u * (1 - v))[..., None] + C * (u * v)[..., None] + D * ((1 - u) * v)[..., None]
    g, g2 = noise((n, m), ((3, 5), (6, 10)), seed), noise((n, m), ((2, 9), (4, 22)), seed + 3)
    ph = u * waves * 2 * np.pi + 1.6 * g + v * 1.3 * np.sin(seed)
    w = (np.sign(np.sin(ph)) * np.abs(np.sin(ph)) ** .75) * (.45 + .55 * v) + .35 * np.sin(ph * 2.3 + 1) * v
    P[..., 1] += fold * (w + .45 * g2) - .26 * np.sin(np.pi * u) * np.sin(np.pi * v)
    P[..., 0] += .55 * fold * np.cos(ph) * (.3 + .7 * v) + sway * g * v
    P[..., 2] += -sag * np.sin(np.pi * u) * (1 - .6 * v) + sway * .8 * np.sin(u * 7 + seed) * (.35 + .65 * v) + .5 * sway * np.sin(v * 5 + seed) * np.abs(2 * u - 1)
    if poke:
        pu, pv, pr, pd = poke
        k_ = np.clip(1 - np.hypot(u - pu, (v - pv) * .8) / pr, 0, 1) ** 1.7
        P += k_[..., None] * np.asarray(pd, float)
    e = noise((1, m), ((1, 9), (1, 26), (1, 60)), seed + 5)[0]
    keep = v < 1 - torn * (.9 + e[None])
    ed = noise((n, 1), ((8, 1), (30, 1)), seed + 6)[:, 0]
    keep &= (u > .03 * (1 + ed[:, None])) & (u < 1 - .03 * (1 - ed[:, None]))
    for hu, hv, r in hole:
        an = np.arctan2(v - hv, u - hu)
        keep &= np.hypot((u - hu) * 1.0, (v - hv) * .8) > r * (1 + .35 * np.sin(an * 5 + 1) + .2 * np.sin(an * 11))
    i = np.arange(n * m).reshape(n, m)
    f = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)[f]
    b, nr = shellcloth()
    s.add(name, P.reshape(-1, 3), F, s.mat("壳布", tex=b, nor=nr, rough=.52, spec=.4, val=1.05), np.stack([u, 1 - v], -1).reshape(-1, 2))

    def at(a, b):
        y, x = min(int(b * (n - 1)), n - 1), min(int(a * (m - 1)), m - 1)
        return P[y, x].copy()
    at.edge = lambda k=60: np.array([at(q, 1 - torn * (.9 + e[min(int(q * (m - 1)), m - 1)])) for q in np.linspace(.04, .96, k)])
    at.side = lambda x, k=40: np.array([at(x, q) for q in np.linspace(.02, .90, k)])
    return at


def spikes(s, c, R, n=13, size=.36, seed=5, y=0., th0=0.):
    """滚起来的线环边上别着的针：斜着扎穿那圈线，两头露出来。c = (x, z)。"""
    g = np.random.default_rng(seed)
    m = s.mat("亮针", col=(.62, .61, .58), rough=.28, metal=.9)
    a = np.linspace(0, 2 * np.pi, 7, endpoint=False)
    for k in range(n):
        t = np.radians(th0) + 2 * np.pi * (k + g.uniform(-.22, .22)) / n
        r = np.array([np.cos(t), 0, np.sin(t)])
        q = np.array([-np.sin(t), 0, np.cos(t)])
        d = r * np.cos(np.radians(38)) + q * np.sin(np.radians(38)) * g.choice([-1, 1]) + [0, g.uniform(-.2, .2), 0]
        d /= np.linalg.norm(d)
        o = np.array([c[0], y, c[1]]) + r * R - d * size * .36
        e1 = np.cross(d, [0, 1., .1])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        rr = np.array([.004, .013, .011, .0008])
        ll = np.array([0., .05, .55, 1.]) * size * g.uniform(.85, 1.2)
        V = np.concatenate([o + d * l + (e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]) * z for l, z in zip(ll, rr)])
        i = np.arange(28).reshape(4, 7)
        s.add("针", V, np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4), m)


def hair(c, segs, col=(232, 236, 238), blur=0.):
    """一层画一大把细线：segs = [(像素点串, 粗, 亮 0..1)]，两头细。"""
    q = 2
    L = Image.new("L", (c.W * q, c.H * q), 0)
    d = ImageDraw.Draw(L)
    for P, w, a in segs:
        P = np.asarray(P, float) * q
        m = len(P) - 1
        for i in range(m):
            u = (i + .5) / m
            d.line([tuple(P[i]), tuple(P[i + 1])], fill=int(255 * min(a, 1.) * (1 - .55 * u)), width=max(1, round(w * q * (1 - .75 * u))))
    L = L.resize((c.W, c.H), Image.BOX)
    return mask(c, L.filter(ImageFilter.GaussianBlur(blur)) if blur else L, col)


def jets(c, s, x, rx, h, n=46, seed=4, back=True, lean=.42, y=0., a=.9, squash=.42):
    """砸出来的水冠：一圈水柱往外翻，柱头散成珠子。back 画后半圈（在人后头），不然画前半圈（矮一截、稀一点）。"""
    g = np.random.default_rng(seed + (0 if back else 50))
    segs, drops = [], []
    for k in range(n):
        t = np.pi * (k + g.uniform(.1, .9)) / n * (1 if back else -1)
        o = np.array([x + rx * np.cos(t), y + rx * squash * np.sin(t), 0.])
        hh = h * (g.uniform(.45, 1.12) if g.random() < .8 else g.uniform(1.1, 1.45)) * (1. if back else .62) * (.72 + .28 * abs(np.cos(t)))
        v = np.array([np.cos(t) * lean * g.uniform(.7, 1.35), np.sin(t) * lean * .4, 1.])
        u = np.linspace(0, 1, 12)[:, None]
        for j in range(7):
            off = np.array([g.normal(0, .055), 0, 0])
            hj = hh * (1 if j == 0 else g.uniform(.45, .97))
            P = o + off * (1 + 1.2 * u) + v * u * hj + np.array([np.cos(t), 0, 0]) * (u ** 2.2) * hj * .22 - np.array([0, 0, 1.]) * (u ** 3) * hj * .16
            segs.append((s.px(P), g.uniform(1.4, 4.6) * Q * s.ppm / Q / 120, a * g.uniform(.35, .95)))
        e = P[-1]
        for _ in range(5):
            drops.append((s.px(e + [g.normal(np.cos(t) * .12, .10), 0, g.normal(.02, .14) * h]), g.uniform(.8, 2.8) * s.ppm / 120))
    # 水柱之间连着的一层薄水
    t = np.linspace(0, np.pi, 90) * (1 if back else -1)
    base = np.stack([x + rx * np.cos(t), y + rx * squash * np.sin(t), 0 * t], 1)
    hw = h * (.40 if back else .24) * (.75 + .5 * np.interp(np.arange(90), np.linspace(0, 90, 26), g.random(26)))
    top = base + np.stack([np.cos(t) * hw * lean, 0 * t, hw], 1)
    M = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(M).polygon([tuple(q) for q in np.vstack([s.px(base), s.px(top)[::-1]])], fill=int(96 * a))
    mask(c, M.filter(ImageFilter.GaussianBlur(3 * Q)), (206, 210, 212))
    hair(c, segs)
    L = Image.new("L", (c.W * 2, c.H * 2), 0)
    d = ImageDraw.Draw(L)
    for p, r in drops:
        d.ellipse([p[0] * 2 - r, p[1] * 2 - r * 1.3, p[0] * 2 + r, p[1] * 2 + r], fill=int(230 * a))
    return mask(c, L.resize((c.W, c.H), Image.BOX), (240, 242, 242))


def under(c, P, w=20., a=.55, blur=6.):
    """在一条亮东西底下垫一道暗，好从浅水面上跳出来。"""
    L = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(L).line([tuple(q) for q in np.asarray(P, float)], fill=int(255 * a), width=max(1, int(w * Q)), joint="curve")
    return mask(c, L.filter(ImageFilter.GaussianBlur(blur * Q)), (18, 19, 22))


# ================================================================ 画上去的线
def thr(c, s, P, w=2.6, a=1., sag=0., lit=.5):
    """黑线：两个点就拉直（sag 往下坠多少米），多个点就照着走；边上带一丝反光。"""
    P = np.asarray(P, float)
    if len(P) == 2:
        u = np.linspace(0, 1, 40)[:, None]
        P = P[0] * (1 - u) + P[1] * u
        P[:, 2] -= sag * 4 * (u * (1 - u))[:, 0]
    q = s.px(P)
    c.line(q, w * Q, INK, a, (1, 1), taper=False)
    return c.line(q - [0, .9 * Q], .8 * Q, (170, 176, 184), lit * a, (1, 1), taper=False)


def swing(s, o, r, a0, a1, y=-.3, n=50, sq=1.):
    """刃划过去的一段弧（像素）：圆心 o = (x, z)，角度照画面逆时针。"""
    t = np.radians(np.linspace(a0, a1, n))
    return s.px(np.stack([o[0] + r * np.cos(t), np.full(n, y), o[1] + r * np.sin(t) * sq], 1))


def gust(c, s, x0, x1, zs, y=.1, n=4, spread=24, w=2.2, a=.6, col=WHITE):
    """横着带起来的风。"""
    for k, z in enumerate(zs):
        c.streak(s.px(np.stack([np.linspace(x0, x1, 40), np.full(40, y), np.full(40, z)], 1)), n, spread * Q, w * Q, col, a, seed=k + 1)
    return c


def cross(p, q):
    """两把刀在画面里交在哪（各给剑根、剑尖），回世界坐标。"""
    d0, d1 = p[1] - p[0], q[1] - q[0]
    k = np.linalg.solve(np.array([[d0[0], -d1[0]], [d0[2], -d1[2]]]), (q[0] - p[0])[[0, 2]])
    return p[0] + d0 * k[0], k


def clash(c, s, x, r=54, n=20, star=32, y=-.3):
    p = s.px(np.asarray(x, float) * [1, 0, 1] + [0, y, 0])
    c.spark(p, r * Q, n)
    return c.star(p, star * Q) if star else c


def through(name, cx, wm, x, z=0., gy=.83, pose="穿", y=-.2, **k):
    """影穿：人已经过去了，身后还留着一溜影子。先渲那个影子，要在 shot 之前叫；trail 把它拖出来。"""
    return solo(name, cx, wm, lambda s: s.hero(pose, (x, y, z), **k), gy)


def trail(c, s, name, to, a=.62, n=3):
    """影穿留下的影子：从他来的那头排过来，越近越实。to = 往哪边排几米。"""
    im = Image.open(B + "raw/" + name + ".png").convert("RGBA")
    al = im.getchannel("A")
    im = Image.blend(im, Image.new("RGBA", im.size, (22, 24, 30, 255)), .72)
    for k in range(n):
        u = k / max(n - 1, 1)
        z = im.copy()
        z.putalpha(al.point(lambda v: int(v * a * (.42 + .58 * u))))
        z = cv2.blur(np.asarray(ImageChops.offset(z, int(to * s.ppm * u), 0)), (int(16 * Q) | 1, 1))
        c.lay(Image.fromarray(z, "RGBA"))
    return c


def chips(c, s, o, rx, rz, n, seed=5, col=(214, 210, 202)):
    """崩出来的碎壳。o = (x, z)。"""
    g = np.random.default_rng(seed)
    L = Image.new("L", (c.W * 2, c.H * 2), 0)
    d = ImageDraw.Draw(L)
    for _ in range(n):
        q = s.px([o[0] + g.normal(.1, rx), -.2, o[1] + g.normal(.05, rz)]) * 2
        r, a = g.uniform(1.2, 7) * Q, g.uniform(0, 6)
        d.polygon([(q[0] + r * np.cos(a + k), q[1] + r * np.sin(a + k)) for k in (0, 1.7, 3.6)], fill=int(g.uniform(110, 245)))
    return mask(c, L.resize((c.W, c.H), Image.BOX), col)


def burst(c, s, x, r=54, n=34, seed=6, y=-.3):
    """砍在他身上：碎壳往外崩，白的。金芒只给能架住的那一下。"""
    p = s.px(np.asarray(x, float) * [1, 0, 1] + [0, y, 0])
    g = np.random.default_rng(seed)
    segs = []
    for _ in range(n):
        t, r0, r1 = g.uniform(0, 2 * np.pi), r * g.uniform(.08, .35), r * g.uniform(.6, 1.6)
        v = np.array([np.cos(t), -np.sin(t)]) * Q
        segs.append((np.array([p + v * r0, p + v * (r0 + r1) / 2 + [0, 1 * Q], p + v * r1 + [0, 5 * Q]]), g.uniform(1., 3.) * Q, g.uniform(.5, 1.)))
    hair(c, segs, (247, 244, 238))
    return chips(c, s, (x[0], x[2]), r / 230, r / 230, n, seed, (238, 234, 226))


def shell(only_from, names):
    """留着 names 里的件，别的壳都不要：给“一刀一刀缝上去”用。"""
    return tuple(q for q in only_from if q not in names)
