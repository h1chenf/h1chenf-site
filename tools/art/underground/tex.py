"""石头、砌石、蜡、水、雾的细纹，全是算出来的，四边接得上，铺多大都看不见缝。几间地底场景共用。
每张 RG 是凹凸的朝向，B 是深浅，A 是发白的棱和裂纹（水是另一层波，雾只有一层）。
用法：tex.py 输出目录 [只要哪几张，用逗号隔开]"""
import os, sys, time, numpy as np
from PIL import Image
from kit import ss
N = 1024


def wave(seed, beta=2.0, lo=2, hi=400, stretch=(1, 1)):
    """四边接得上的噪声：随便给相位，粗的强细的弱。平均 0，起伏 1。stretch：(横, 竖) 各拉长几倍。"""
    g = np.random.default_rng(seed); fx, fy = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N); f = np.hypot(fx * stretch[0], fy * stretch[1]); a = np.where((f >= lo) & (f <= hi), 1 / np.maximum(f, 1e-6) ** (beta / 2 + .5), 0); h = np.fft.ifft2(a * np.exp(2j * np.pi * g.random((N, N)))).real; return h / h.std()
def pick(h, u, v):
    """在 (u, v) 像素处取值，四边绕回来。"""
    from scipy.ndimage import map_coordinates
    return map_coordinates(h, [v, u], order=1, mode='grid-wrap')
def cells(seed, n, warp=.0, stretch=(1, 1), k=3):
    """四边接得上的碎块：返回 (离第一近、第二近的点多远, 最近的是第几个点, 离它的横竖距离)。单位：平均一块的大小是 1。"""
    from scipy.spatial import cKDTree
    g = np.random.default_rng(seed); nx, ny = max(1, round(n / stretch[0])), max(1, round(n / stretch[1])); q = (np.stack(np.meshgrid(np.arange(nx), np.arange(ny)), -1).reshape(-1, 2) + g.random((nx * ny, 2))) / [nx, ny]; x, y = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N); w = [wave(seed + 5 + i, 2.6, 2, 60) * warp / n for i in (0, 1)]; P = np.stack([(x + w[0]) % 1, (y + w[1]) % 1], -1).reshape(-1, 2); s = np.array([nx, ny], float); d, i = cKDTree(q * s, boxsize=s).query(P * s, k=k, workers=-1); o = (P - q[i[:, 0]] + .5) % 1 - .5; return d.reshape(N, N, k), i[:, 0].reshape(N, N), (o * s).reshape(N, N, 2), len(q)
def planes(seed, n, warp=.3, stretch=(1, 1), tilt=1.0):
    """一块块劈出来的小平面，各有各的斜度。"""
    d, i, o, m = cells(seed, n, warp, stretch); g = np.random.default_rng(seed + 1); t = g.normal(0, tilt, (m, 2)); h = g.normal(0, .35, m); return h[i] + (t[i] * o).sum(-1), d
def edge(d, w): return np.clip(1 - (d[..., 1] - d[..., 0]) / w, 0, 1)          # 碎块交界：正中 1，往两边 w 远淡到 0
def slope(h, size): return [(np.roll(h, -1, a) - np.roll(h, 1, a)) * N / (2 * size) for a in (1, 0)]          # 高低（米）→ 横竖斜率
def blur(h, r):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(h, r, mode='wrap')
def bulge(h, r): e = h - blur(h, r); return e / e.std()          # 鼓出来的是正的
def pack(h, size, tone, line, strong=1.0): x, y = slope(h, size); s = np.clip(np.stack([-x, -y], -1) * strong * .5, -1, 1); return np.dstack([s * .5 + .5, np.clip(tone, 0, 1), np.clip(line, 0, 1)])


def rock():
    """黑玄武岩，一铺 3.2 米。竖着的劈面、细裂纹，棱上发白。"""
    a, d = planes(3, 9, .5, (1, 1.9), .8); b, e = planes(7, 26, .5, (1, 1.6), .8); c, _ = planes(9, 70, .6, (1, 1.4), .8); h = .030 * a + .010 * b + .0032 * c + .010 * wave(1, 2.4, 3, 200, (1, 2.2)) + .0018 * wave(2, 1.4, 30, 500); k1, *_ = cells(21, 5, 1.6, (1, 1.7)); k2, *_ = cells(22, 13, 1.4); thin = wave(31, 2, 2, 30); crack = np.maximum(edge(k1, .035), .7 * edge(k2, .05) * ss(.2, 1.1, thin)); h -= .012 * crack; u = bulge(h, 5); v = bulge(h, 18); tone = .50 + .10 * wave(41, 2.2, 2, 60) + .055 * v + .05 * wave(42, 1.2, 40, 500) - .16 * crack; w1, *_ = cells(23, 7, 2.2, (1, 1.5)); w2, *_ = cells(24, 19, 2.0); line = .75 * np.clip(u - .9, 0, 2) * .5 + .8 * edge(w1, .030) ** 2 * ss(.1, 1.2, wave(32, 2, 2, 24)) + .5 * edge(w2, .05) ** 2 * ss(.5, 1.5, wave(33, 2, 2, 24)); return pack(h, 3.2, tone, line)
def cliff():
    """大块崖面，一铺 9 米：一片片劈开的斜面，满面断断续续的白筋，连成网；裂缝发黑。给石柱的大面用，隔着几十米也看得见。"""
    a, d = planes(301, 6, .25, (1, 1.5), .9); b, e = planes(303, 15, .25, (1, 1.4), .9); c, _ = planes(305, 40, .3, (1, 1.3), .9); mid = wave(311, 2.2, 2, 40); h = .085 * a + .034 * b + .011 * c + .030 * wave(307, 2.4, 3, 120, (1, 1.8)) + .0045 * wave(308, 1.5, 40, 500)
    k1, *_ = cells(321, 5, .30, (1, 1.8)); k2, *_ = cells(322, 12, .30, (1, 1.3)); crack = np.maximum(edge(k1, .030) * ss(-.6, .5, wave(323, 2, 2, 24)), .75 * edge(k2, .040) * ss(.0, 1.0, wave(324, 2, 2, 30))); h -= .040 * crack
    thin = lambda seed, n, w, warp, tall: edge(cells(seed, n, warp, (1, tall))[0], w) ** 1.3; some = ss(-.4, 1.2, mid); vein = np.maximum.reduce([thin(331, 6, .055, .26, 1.7) * ss(-.9, .5, wave(334, 2, 2, 30)), .80 * thin(332, 13, .085, .26, 1.4) * ss(-.3, .9, wave(335, 2, 2, 40)) * (.30 + .70 * some), .50 * thin(333, 29, .12, .3, 1.2) * ss(.2, 1.2, wave(336, 2, 2, 50)) * some]); u = bulge(h, 7)          # 筋是折线，粗的六七厘米：再细，隔几十米就没了
    tone = .50 + .13 * wave(341, 2.3, 2, 50) + .05 * bulge(h, 26) + .05 * wave(342, 1.2, 40, 500) - .34 * crack; return pack(h, 9.0, tone, np.clip(vein * (.75 + .25 * wave(343, 1.6, 10, 200)) + .16 * np.clip(u - 1.0, 0, 2), 0, 1), 1.0)
def masonry():
    """凿平的石头，一铺 2 米。麻点、磨圆的坑、水渍，几道细裂。"""
    g = wave(51, 1.6, 20, 500); pit = np.clip(-wave(52, 1.0, 40, 220) - 1.3, 0, 2); b, _ = planes(53, 16, .8, (1, 1), .5); k, *_ = cells(54, 4, 2.2); k2, *_ = cells(55, 11, 2.0); crack = np.maximum(edge(k, .018) * ss(.0, 1.0, wave(56, 2, 2, 20)), .8 * edge(k2, .035) * ss(.8, 1.6, wave(57, 2, 2, 20))); h = .0035 * b + .0011 * g + .0030 * wave(58, 2.6, 2, 60) - .0045 * pit - .006 * crack; u = bulge(h, 4); tone = .52 + .12 * wave(59, 2.4, 2, 40) + .05 * wave(60, 1.2, 40, 500) - .10 * pit - .25 * crack; line = .5 * np.clip(u - 1.0, 0, 2) * .5 + .35 * ss(1.0, 2.2, wave(61, 1.8, 3, 120)); return pack(h, 2.0, tone, line, 1.3)
def wax():
    """凝住的蜡，一铺 2 米，顺着竖向淌。光滑，只有浅浅的流痕和小泡。"""
    h = .006 * wave(71, 2.6, 2, 60, (1, 6)) + .0022 * wave(72, 2.2, 8, 160, (1, 4.5)) + .0005 * wave(73, 1.4, 60, 400); d, *_ = cells(74, 40, .3); h += .0016 * np.clip(1 - d[..., 0] / .22, 0, 1) ** .5 * (wave(75, 2, 3, 60) > 1.2); tone = .55 + .11 * wave(76, 2.4, 2, 50, (1, 3.3)) + .03 * wave(77, 1.2, 40, 400); line = .5 * np.clip(bulge(h, 12) - .8, 0, 2) * .5; return pack(h, 2.0, tone, line, 1.4)
def water():
    """水面：RG 一层细波，BA 一层宽波，都只有朝向。"""
    a = .012 * wave(81, 2.6, 4, 90, (.8, 1.25)); b = .020 * wave(82, 3.0, 2, 24, (.9, 1.1)); s = [np.clip(q * .5 * 2.2, -1, 1) * .5 + .5 for q in (*[-x for x in slope(a, 4.0)], *[-x for x in slope(b, 4.0)])]; return np.dstack(s)
def still():
    """静水往哪边歪：RG 细的，BA 宽的，都横着拉长。平行于岸的长波纹，倒影才碎成一道道横的牙。"""
    f = lambda i, lo, hi, x, b: np.clip(wave(i, b, lo, hi, (x, 1)) * .17, -.5, .5) + .5; return np.dstack([f(85, 9, 260, 3.4, 1.9), f(86, 9, 260, 3.4, 1.9), f(87, 2, 26, 2.2, 2.4), f(88, 2, 26, 2.2, 2.4)])
def marble():
    """白针的石头：顺着竖向的浅灰纹，几条细脉。A 是脉。"""
    v = lambda q, w, a: np.clip(1 - np.abs(q) / w, 0, 1) ** 1.6 * a; a, b, c = wave(101, 2.4, 1, 60, (1, 2.2)), wave(102, 2.2, 2, 90, (1, 2.6)), wave(103, 2.0, 3, 160, (1, 1.8)); m = ss(-.4, 1.0, wave(104, 2.6, 1, 12)); line = np.clip(v(a, .045, .8) + v(b, .035, .55) * m + v(c, .05, .30), 0, 1); tone = .52 + .06 * wave(105, 2.4, 1, 40, (1, 2.5)) + .035 * wave(106, 1.3, 20, 400) + .03 * b; return pack(.004 * a + .0012 * wave(107, 1.6, 20, 400) - .002 * line, 3.0, tone, line)
def husk():
    """空壳：象牙白，细细的生长纹，一点旧渍。一铺 1.7 米。"""
    a = wave(111, 2.4, 2, 60, (1, 1.6)); b = wave(112, 1.4, 40, 500); c, *_ = cells(113, 6, 2.4); line = .55 * edge(c, .022) ** 2 * ss(.4, 1.4, wave(114, 2, 2, 20)); h = .0030 * a + .0006 * b - .0012 * line; tone = .56 + .07 * a + .035 * b - .10 * np.clip(wave(115, 2.6, 1, 14) - .7, 0, 2); return pack(h, 1.7, tone, line)
def strand():
    """空壳面上顺着拱板走的细丝，一铺横 1.6 米（顺着拱）、竖 .75 米。"""
    a = wave(201, 2.2, 2, 50, (9, 1)); b = wave(202, 1.7, 8, 160, (12, 1)); c = wave(203, 1.3, 40, 480, (14, 1)); q = wave(204, 2.4, 1, 14, (2.5, 1)); line = np.clip(1 - np.abs(wave(205, 2.0, 3, 60, (10, 1))) / .05, 0, 1) * ss(-.2, 1.0, wave(206, 2, 1, 16)); return pack(.0040 * a + .0020 * b + .0006 * c - .0014 * line, 1.1, .52 + .10 * a + .065 * b + .035 * c + .05 * q, .35 * line)
def net():
    """水面上连成网的白沫：大小不一的碎块的边，粗细不匀，有的地方断开。一铺 5 米。"""
    a, *_ = cells(121, 5, .28); b, *_ = cells(122, 11, .30); t = wave(123, 2.6, 1, 14); e = edge(a, .060) ** 1.2 * ss(-1.5, .3, t) + .75 * edge(b, .060) ** 1.4 * ss(.2, 1.2, wave(124, 2.6, 1, 14)); return np.clip(e * (.78 + .22 * wave(125, 1.8, 6, 120)), 0, 1)
def root():
    """根上的纤维，横着是顺根的方向，一铺长 1.5 米、绕着 0.5 米。一缕缕时分时合，隔一段有个疙瘩。"""
    a = wave(141, 2.3, 2, 40, (6, 1)); b = wave(142, 2.0, 5, 90, (8, 1)); c = wave(143, 1.5, 20, 400, (7, 1)); k_ = wave(144, 2.4, 2, 14, (2.2, 1)); v = lambda q, w: np.clip(1 - np.abs(q) / w, 0, 1); h = -.0075 * v(a, .55) ** 1.3 - .0040 * v(b, .5) ** 1.3 + .0012 * c + .0050 * k_; u = bulge(h, 9); tone = .56 - .26 * v(a, .45) - .13 * v(b, .40) + .05 * k_ + .03 * c; x, y = slope(h, 1.0); s_ = np.clip(np.stack([-x / 1.5, -y / .5], -1) * .5 * .55, -1, 1); return np.dstack([s_ * .5 + .5, np.clip(tone, 0, 1), np.clip(.42 * np.clip(u - .35, 0, 2), 0, 1)])
def hoops(seed, lo, hi, long, beta=1.1):
    """一圈圈横着的皱：沿横向每铺 lo 到 hi 道，每道往竖向伸多长由 long 定（越小越长）。"""
    g = np.random.default_rng(seed); fx, fy = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N); a = np.where((np.abs(fx) >= lo) & (np.abs(fx) <= hi), 1 / np.maximum(np.abs(fx), 1) ** beta, 0) * np.exp(-(fy / long) ** 2); h = np.fft.ifft2(a * np.exp(2j * np.pi * g.random((N, N)))).real; return h / h.std()
def wrinkle():
    """粗蜡根的皮：一圈圈凝住的细皱，像车床上车出来的，密一段疏一段，弯弯的；隔一段有一道折痕。横着是顺根的方向，一铺和 root 一样长 1.5 米、绕着 0.5 米。"""
    u, v = np.meshgrid(np.arange(N, dtype=float), np.arange(N, dtype=float)); w = 24 * wave(156, 3.6, 1, 3) + 1.3 * wave(157, 2.6, 3, 16); warp = lambda h: pick(h, u + w, v); on = ss(-1.1, 1.0, wave(155, 2.6, 1, 7))
    a, b, c = warp(hoops(151, 5, 13, .8, .6)), warp(hoops(152, 16, 48, 1.3, .7)), warp(hoops(158, 60, 170, 2.4, .8)); d = wave(153, 2.8, 1, 8, (4, 1)); e = wave(154, 2.2, 5, 40, (1.6, 1)); r = warp(hoops(159, 1, 4, .7, 0)); fold = np.clip(1 - np.abs(r - 1.35) / .10, 0, 1) * ss(.0, .9, wave(160, 2.6, 1, 5)); k = lambda q: np.sign(q) * np.abs(q) ** .85          # 折痕：慢慢起伏的一道弯到了某个高低就折一下
    h = .0048 * k(a) + (.0011 * k(b) + .00018 * c) * (.25 + .75 * on) + .0045 * d + .0005 * e - .010 * blur(fold, 2); tone = .56 + .050 * k(b) * (.35 + .65 * on) + .026 * c * (.3 + .7 * on) + .030 * k(a) + .03 * d - .34 * blur(fold, 1.2); g = bulge(h, 9); x, y = slope(h, 1.0); s_ = np.clip(np.stack([-x / 1.5, -y / .5], -1) * .5 * 1.2, -1, 1); return np.dstack([s_ * .5 + .5, np.clip(tone, 0, 1), np.clip(.20 * np.clip(g - .9, 0, 2), 0, 1)])
def sinew():
    """蜡根桥上粗根的皮：一缕缕顺着长的丝，一缕十来厘米宽，丝和丝当中一道黑缝，脊上发白。横着是顺根的方向，一铺和 root 一样长 1.5 米、绕着 0.5 米；丝顺着根慢慢左右摆。"""
    u, v = np.meshgrid(np.arange(N, dtype=float), np.arange(N, dtype=float)); swing = N * (.050 * np.sin(2 * np.pi * u / N + 1.3 * np.sin(2 * np.pi * v / N)) + .018 * np.sin(6 * np.pi * u / N + 2.0)); flow = lambda h: pick(h, u, (v + swing) % N); near = lambda q, w: np.clip(1 - np.abs(q) / w, 0, 1)
    a, b, c = flow(wave(161, 1.4, 1, 5, (3.2, 1))), flow(wave(162, 1.4, 5, 18, (3.6, 1))), flow(wave(163, 1.4, 20, 64, (4, 1))); d = wave(164, 2.4, 1, 7, (1.3, 1)); some = ss(-1.0, .8, wave(165, 2.4, 1, 6)); nick = near(wave(166, 1.6, 4, 26, (1, 2.6)), .10) * ss(.4, 1.6, wave(167, 2.2, 2, 12))          # 一缕缕大的、小的、更细的；疙瘩；偶尔横着裂一道
    big, small = near(a, .40) ** 1.15, near(b, .46) ** 1.15 * (.35 + .65 * some); h = -.0170 * big - .0050 * small + .0009 * c + .0070 * d - .0045 * nick; r = bulge(h, 9); tone = .80 - .56 * big - .27 * small + .06 * c + .07 * d - .16 * nick; x, y = slope(h, 1.0); s_ = np.clip(np.stack([-x / 1.5, -y / .5], -1) * .5, -1, 1); return np.dstack([s_ * .5 + .5, np.clip(tone, 0, 1), np.clip(.55 * np.clip(r - .50, 0, 1.6) + .10 * np.clip(c - .6, 0, 1.4), 0, 1)])
def mist(): h = wave(91, 2.7, 1, 90) + .25 * wave(92, 2.0, 6, 200); return np.clip(h * .17 + .45, 0, 1)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); t = time.time()
    for n, f in dict(岩=rock, 崖=cliff, 砌石=masonry, 蜡=wax, 针=marble, 壳=husk, 壳丝=strand, 沫网=net, 根=root, 蜡皱=wrinkle, 筋=sinew, 水=water, 静水=still, 雾=mist).items():
        if len(sys.argv) > 2 and n not in sys.argv[2].split(','): continue
        a = (f() * 255 + .5).astype(np.uint8); Image.fromarray(a).save(f'{out}/纹_{n}.png'); print(n, a.shape, round(time.time() - t, 1), 's')
