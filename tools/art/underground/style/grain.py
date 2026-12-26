"""新画法的几张细纹：湿黑石、蜡、布、雾。全是算出来的，四边接得上。和旧的那几张（../tex.py）不同的是：没有发白的棱，第四个通道存的是干不干、薄不薄。
用法：grain.py 输出目录 [只要哪几张，用逗号隔开]"""
import os, sys, time, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
from tex import N, wave, cells, planes, edge, slope, blur, bulge, pick
from kit import ss


def pack(h, size, tone, dry, strong=1.0): x, y = slope(h, size); s = np.clip(np.stack([-x, -y], -1) * strong * .5, -1, 1); return np.dstack([s * .5 + .5, np.clip(tone, 0, 1), np.clip(dry, 0, 1)])
def facets(seed, n, stretch=(1, 1), jag=1.0):
    """一块连着一块的斜面，当中没有台阶：随便撒点、连成三角、每个角一个高低。四边接得上。平均 0，起伏 1。"""
    from scipy.interpolate import LinearNDInterpolator
    g = np.random.default_rng(seed); nx, ny = max(2, round(n / stretch[0])), max(2, round(n / stretch[1])); q = (np.stack(np.meshgrid(np.arange(nx), np.arange(ny)), -1).reshape(-1, 2) + .5 + g.uniform(-.48, .48, (nx * ny, 2)) * jag) / [nx, ny]; z = g.normal(0, 1, len(q)); off = np.stack(np.meshgrid((-1, 0, 1), (-1, 0, 1)), -1).reshape(-1, 2); Q = (q[None] + off[:, None]).reshape(-1, 2); Z = np.tile(z, 9); keep = (Q > -.5).all(1) & (Q < 1.5).all(1); x, y = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N); h = LinearNDInterpolator(Q[keep], Z[keep])(np.stack([x, y], -1)); return (h - h.mean()) / h.std()
def chisel():
    """湿黑石，一铺 3 米：一面面斜着劈开又被水磨过的面，大的当中套小的，面和面之间是折过去的，没有裂纹、没有台阶。亮不亮全看哪个面朝着光。"""
    some = ss(-.7, .9, wave(411, 2.4, 2, 24)); h = .150 * facets(401, 5, (1, 1.2)) + .040 * facets(403, 12, (1, 1.2)) * (.4 + .6 * some) + .0100 * facets(405, 30) * some + .012 * wave(407, 2.8, 2, 40)
    h = blur(h, 2.2); pit = wave(408, 1.7, 30, 300); h = h + .0007 * pit; tone = .52 + .09 * wave(441, 2.6, 2, 30) + .05 * np.clip(bulge(h, 40), -2, 2); dry = .22 + .14 * wave(451, 2.6, 2, 30) + .03 * pit; return pack(h, 3.0, tone, dry, 1.0)
def slab():
    """人凿过、踩过的石板，一铺 3 米：面是平的，只有很缓的起伏和一片片錾子印，再加几个小坑。湿了是一整块光，不碎。"""
    a = wave(421, 2.6, 2, 14); b = wave(422, 2.0, 12, 80); c = wave(423, 1.2, 60, 420); cut = wave(424, 1.3, 30, 200, (9, 1)); some = ss(.1, 1.3, wave(425, 2.4, 2, 16)); pit = ss(1.6, 2.6, wave(426, 1.6, 40, 200))
    h = .0085 * a + .0016 * b + .00022 * c + .0011 * cut * some - .0016 * pit; return pack(h, 3.0, .52 + .075 * a + .035 * b + .020 * c + .030 * cut * some - .16 * pit, .30 + .16 * wave(427, 2.8, 2, 14) + .04 * b + .10 * pit, 1.0)
def pearl():
    """蜡壳的皮，横着是顺着拱的方向，一铺长 1.6 米、宽 .75 米：细细的丝，一缕亮一缕暗；几乎是平的，花纹在料子里头，不在面上。B 是丝，A 是薄厚（透出来的光被它打花）。"""
    a = wave(501, 1.9, 3, 60, (4.5, 1)); b = wave(502, 1.5, 12, 200, (7, 1)); c = wave(503, 1.1, 60, 500, (9, 1)); q = wave(504, 2.6, 1, 9, (1.3, 1)); bend = 26 * wave(505, 3.0, 1, 5); u, v = np.meshgrid(np.arange(N, dtype=float), np.arange(N, dtype=float)); f = lambda x: pick(x, u, v + bend); a, b, c = f(a), f(b), f(c); some = ss(-1.0, 1.0, wave(506, 2.4, 1, 10))          # 有的地方丝密，有的地方几乎是光的
    return pack((.0020 * a + .0010 * b + .0003 * c) * (.3 + .7 * some) + .0018 * q, 1.1, .5 + (.085 * a + .080 * b + .060 * c) * (.35 + .65 * some) + .045 * q, .5 + .12 * q + (.07 * a + .04 * b) * some)
def cloth():
    """布，一铺 .8 米，竖着垂：粗褶、细褶，再加一点织纹。"""
    a = wave(601, 2.4, 2, 14, (1, 5)); b = wave(602, 2.0, 8, 50, (1, 6)); c = wave(603, 1.4, 40, 300, (1, 3)); u, v = np.meshgrid(np.arange(N) / N, np.arange(N) / N); w = np.sin(2 * np.pi * 220 * u) * np.sin(2 * np.pi * 220 * v); return pack(.0060 * a + .0024 * b + .0006 * c + .00012 * w, .8, .5 + .09 * a + .05 * b + .04 * c, .5 + .12 * wave(604, 2, 2, 30))

def wood():
    """木头的底子，一铺 1.1 米。四面一样，不分横竖；着色器顺着木头长的方向把它拉长，就成了木纹。A 是干不干：水顺着木纹往下走。"""
    a = wave(701, 1.6, 3, 40); b = wave(702, 1.3, 20, 160); c = wave(703, 1.0, 80, 480); h = .0052 * np.abs(a) ** .7 * np.sign(a) + .0020 * b + .0006 * c; return pack(h, 1.1, .5 + .085 * a + .075 * b + .035 * c, .40 + .13 * wave(704, 2.0, 2, 40) + .05 * b, 1.0)
def daub():
    """竹编夹泥墙，一铺 1.8 米：抹子拖过的宽印子、细裂；泥掉了的几小块里露出横竖交着的竹篾。"""
    u, v = np.meshgrid(np.arange(N) / N, np.arange(N) / N); a = wave(711, 2.6, 2, 18, (2.2, 1)); b = wave(712, 1.8, 10, 90, (1.6, 1)); c = wave(713, 1.0, 80, 480); q = wave(714, 2.4, 2, 26); n = 34; x, y = u * n, v * n; over = (np.floor(x) + np.floor(y)) % 2; f = lambda t: np.sqrt(np.clip(1 - ((t - np.floor(t) - .5) / .46) ** 2, 0, 1)); weave = np.where(over > 0, f(x), f(y)); gone = ss(1.55, 1.75, q + .25 * b); k, *_ = cells(715, 7, 1.8); crack = edge(k, .010) * ss(.2, 1.0, wave(716, 2, 2, 24)) * (1 - gone)
    h = (.0060 * a + .0022 * b + .0004 * c - .0028 * crack) * (1 - gone) + (.0050 * weave - .012) * gone; h = blur(h, .8); return pack(h, 1.8, (.52 + .055 * a + .040 * b + .020 * c - .16 * crack) * (1 - gone) + (.16 + .34 * weave) * gone, np.clip(.72 + .10 * a, 0, 1), 1.0)
def wicker():
    """竹编箱笼，一铺 .4 米：两根压两根的宽篾。"""
    u, v = np.meshgrid(np.arange(N) / N, np.arange(N) / N); n = 24; x, y = u * n, v * n; i, j = np.floor(x), np.floor(y); over = ((i + j) % 4) < 2; f = lambda t: np.clip(1 - ((t - np.floor(t) - .5) / .5) ** 2, 0, 1) ** .5; g = np.random.default_rng(721); tx, ty = g.normal(0, .09, n), g.normal(0, .09, n); w = np.where(over, f(x), f(y)); t = np.where(over, tx[i.astype(int)], ty[j.astype(int)]); return pack(blur(.0016 * w, 1.2), .4, .30 + .30 * w + t + .03 * wave(722, 1.6, 3, 60), .5 + .1 * wave(723, 2, 2, 30), 1.0)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); t = time.time()
    for n, f in dict(湿石=chisel, 石板=slab, 珠=pearl, 布=cloth, 木=wood, 泥=daub, 编=wicker).items():
        if len(sys.argv) > 2 and n not in sys.argv[2].split(','): continue
        a = (f() * 255 + .5).astype(np.uint8); Image.fromarray(a).save(f'{out}/纹_{n}.png'); print(n, a.shape, round(time.time() - t, 1), 's', a.reshape(-1, 4).mean(0).round(), a.reshape(-1, 4).std(0).round())
