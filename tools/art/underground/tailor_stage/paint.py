"""裁缝戏台自己的两张细纹：台面的大理石、发黑的老木头。都是算出来的，四边接得上。
用法：paint.py          存 STAGE/纹_大理石.png、纹_黑木.png"""
import sys, numpy as np
import plan as p, tex
from kit import ss
from PIL import Image
wave = tex.wave


def streak(seed, n, wide, long, bend, rough):
    """一道道横着走的纹：先铺一张竖着数的坡，拿噪声把它推弯，离整数近的地方就是一道。wide：多宽（几成），long：横着拉长几倍。"""
    N = tex.N; y = np.arange(N)[:, None] / N; h = y * n + bend * wave(seed, 2.6, 1, 10, (long, 1)) + rough * wave(seed + 1, 1.7, 6, 200, (long, 1)); d = np.abs(h - np.round(h)); w = wide * np.clip(.55 + .55 * wave(seed + 2, 2.2, 1, 30, (long, 1)), .04, 1.6); return np.clip(1 - d / w, 0, 1), np.round(h)
def marble():
    """浅灰的底，深纹横着走：几道宽的、许多细的，时断时续；斜着串几根细筋。一铺横 13 米、深 22 米：镜头贴着地看，纹要够厚，压扁了才看得见。R 宽纹、G 细筋、B 深浅、A 磨得多亮。"""
    some = lambda s, a, b, long=3.0: ss(a, b, wave(s, 2.4, 1, 14, (long, 1))); a, _ = streak(401, 11, .40, 3.2, .85, .055); b, _ = streak(411, 25, .30, 3.6, .80, .09); c, _ = streak(421, 57, .24, 3.2, .80, .14); R = np.maximum.reduce([ss(0, .45, a) * (.45 + .55 * some(431, -1.3, .1)), .85 * ss(0, .5, b) * some(432, -.7, .5), .50 * ss(0, .6, c) * some(433, -.6, .7)]) * (.80 + .20 * wave(434, 1.4, 12, 300, (3, 1)))
    f = lambda s, w, st: np.clip(1 - np.abs(wave(s, 2.2, 2, 90, st)) / w, 0, 1) ** 1.5; G = np.clip(.75 * f(441, .030, (2.2, 1)) * some(442, .0, 1.2, 1.5) + .6 * f(443, .022, (1.2, 1.6)) * some(444, .4, 1.5, 1.0) + .35 * f(445, .05, (3.5, 1)) * some(446, -.2, 1.0), 0, 1); B = np.clip(.52 + .13 * wave(451, 2.4, 1, 30, (3.2, 1)) + .05 * wave(452, 1.5, 12, 400, (2.5, 1)) - .10 * ss(0, .3, tex.blur(R, 14)), 0, 1); Q = np.clip(.62 + .16 * wave(461, 2.2, 1, 40, (2.0, 1)) + .05 * wave(462, 1.2, 40, 480) - .20 * R, 0, 1); return np.dstack([np.clip(R, 0, 1), G, B, Q])
def wood():
    """老木头，漆发黑了：竖着的细木纹，几处磨亮，几道旧划痕。一铺 2.4 米。"""
    a = wave(471, 2.0, 3, 60, (1, 9)); b = wave(472, 1.6, 16, 220, (1, 12)); c = wave(473, 1.3, 60, 480, (1, 7)); h = .0024 * a + .0012 * b + .0004 * c + .0030 * wave(474, 2.8, 1, 12); k_ = np.clip(1 - np.abs(wave(475, 2.0, 2, 70, (1, 7))) / .025, 0, 1) * ss(.5, 1.5, wave(476, 2.4, 1, 16)); h -= .0016 * k_; tone = .52 + .09 * a + .05 * b + .03 * c + .09 * wave(477, 2.6, 1, 10); line = np.clip(.30 * np.clip(tex.bulge(h, 9) - .9, 0, 2) + .30 * ss(.9, 2.2, wave(478, 2.0, 2, 90, (1, 2.5))), 0, 1); return tex.pack(h, 2.4, tone, line, 1.3)


if __name__ == '__main__':
    for n, f in (('大理石', marble), ('黑木', wood)): Image.fromarray((np.clip(f(), 0, 1) * 255 + .5).astype(np.uint8)).save(f'{p.STAGE}/纹_{n}.png'); print(n)
