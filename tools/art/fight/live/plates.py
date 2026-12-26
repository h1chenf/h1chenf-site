"""给游戏里用的几张底图，都是 3840×2160，照 paint.py 画好的那间屋子来：
  静.png   没打的时候，黑白灰
  色.png   整间屋子都被火照亮的时候，每样东西自己的颜色，一笔一笔画的
  序.png   红：这一笔要多亮的火才露出来（0 最先露，1 不露）；绿：湿地上一道道反光，同样的意思；蓝：纸的毛面
  丝.png   一笔里头顺着走的丝，笔触的着色器用
游戏里拿火的远近和“序”比，够亮的那一笔就从 静 换成 色，所以颜色是一笔一笔出来、一笔一笔退回去的，画本身不动，不会闪。
用法：plates.py（先跑 ../layers.py 房 天、../paint.py）。出到 FIGHT_WORK/底图/"""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
import numpy as np, cv2, cam, layers
from paint import A, H, W, blur, flow, hit, ids, lay, n, noise, of, p, paper, per, rgb, say, smooth, ss, tint, xx, yy
from chalk import _G
from common import _lic
OUT = f'{cam.WORK}/底图'; os.makedirs(OUT, exist_ok=True); g = np.random.default_rng(31)
pal = lambda *q: np.stack([rgb(c) for c in q])
quiet = tint(np.load(f'{layers.OUT}/静.npy').astype(np.float32)); v = quiet[..., 1]; form = np.clip(v / np.maximum(blur(v, 14), .012), .35, 1.7)          # 缝、棱、旧的刮痕，照黑白那张来
C = quiet.copy(); T = np.ones((H, W, 3), np.float32); D = flow(); say('底')


def both(col, t, on=paper, mask=None, **q):
    """同一批笔触画两遍：颜色那张画颜色，次序那张画它第几个露出来。"""
    lay(C, on, mask, col=np.asarray(col, np.float32), **q); lay(T, on, mask, col=np.repeat(np.asarray(t, np.float32)[:, None], 3, 1), **q)
def fill(mask, cols, k, long, wide, first, spread, press=(.5, .95), jit=4, bright=1.0, on=paper, soft=.18, streak=.30, cell=2.4):
    """照着每样东西自己的走向，拿一把笔把它涂满。first：最早那几笔要多亮的火；spread：最后那几笔再晚多少。"""
    I = np.flatnonzero(mask[::2, ::2]); I = I[g.integers(0, len(I), k)]; y, x = (I // (W // 2)) * 2., (I % (W // 2)) * 2.; d = D[y.astype(int), x.astype(int)]; a = np.arctan2(d[:, 1], d[:, 0]) + np.radians(g.normal(0, jit, k)); l = g.uniform(*long, k); c, s = np.cos(a) * l / 2, np.sin(a) * l / 2; i = np.clip((g.beta(1.2, 1.6, k) * len(cols)).astype(int), 0, len(cols) - 1)
    both(cols[i] * (bright * g.uniform(.75, 1.2, k))[:, None], first + spread * g.beta(1.1, 1.4, k), on, mask.astype(np.float32), x0=x - c, y0=y - s, x1=x + c, y1=y + s, wide=g.uniform(*wide, k), press=g.uniform(*press, k), soft=soft, streak=streak, cell=cell, head=.12, tail=.3)


def slabs():
    """石板一块一个颜色，顺着横的丝一道道露。"""
    global C, T
    top = of('石_板') & (n[..., 2] > .5); own = pal('d79c4c', 'e0bd84', 'b8623a', 'a67a48', 'cf8f45', '6f8f9e', 'dcb478', 'c0683e', '8d8f55', 'b0804a')[(per(np.where(top, ids, 0), 19) * 9.999).astype(int)]; streak = _lic(noise(2.4, 33), np.broadcast_to(np.float32([1, 0]), (H, W, 2)), 46) * .8
    m = top[..., None]; C = np.where(m, own * rgb('ffeccc') ** .5 * (1 + .12 * streak)[..., None], C); t = (.46 - .30 * streak) / 1.7 + .10 * (per(np.where(top, ids, 0), 23) - .5); T = np.where(m, np.clip(t, .02, .98)[..., None], T); return top
def dabs(top):
    """湿石板上映着的火光：一道道横的，离得越正越先亮。"""
    k = 5200; y = 1338 + 214 * g.random(k) ** .9; x = g.uniform(-40, W + 40, k); l = g.uniform(24, 110, k) * np.interp(y, (1340, 1552), (.6, 1.1)); r = np.ones((H, W, 3), np.float32); lay(r, paper, top.astype(np.float32), x0=x - l / 2, y0=y, x1=x + l / 2, y1=y, col=np.repeat(g.uniform(.04, .96, k).astype(np.float32)[:, None], 3, 1), wide=np.interp(y, (1340, 1552), (1.6, 5.0)) * g.uniform(.6, 1.4, k), press=g.uniform(.45, .85, k), soft=.2, alpha=.96, head=.35, tail=.35, streak=.25, cell=2.2); return r[..., 0]


if __name__ == '__main__':
    top = slabs(); say('石板'); G = dabs(top); say('反光')
    fill(of('朱_柱'), pal('7c2a1c', 'b8432a', 'a8382a', 'c9563a', 'e08a4a'), 900, (40, 150), (2.5, 8), .08, .55, jit=1.5); fill(of('石_础'), pal('8d8066', 'b39a72', '6f7a78'), 160, (20, 60), (2, 6), .10, .5)
    fill(of('青_枋'), pal('1f4f56', '2f6f70', '3f8a80', '6aa38c'), 900, (40, 170), (2.5, 7), .16, .55, jit=2); fill(of('朱_挂落'), pal('a8382a', 'c9563a', 'd8843f'), 700, (14, 60), (1.6, 3.6), .16, .55, jit=2); say('柱、枋')
    fill(of('瓦_前坡'), pal('12343a', '1d4f52', '2c6a62', '4c8a72', '8fa86a'), 5200, (26, 90), (3, 9), .30, .62, press=(.25, .7)); fill(of('脊'), pal('1d4f52', '2c6a62', '7a8a5a'), 700, (30, 110), (3, 8), .34, .6, press=(.2, .6)); fill(of('木'), pal('5a2f1c', '7c4527', 'a9653a'), 1500, (24, 90), (2, 5), .24, .6, press=(.3, .75)); say('顶')
    fill(of('石_断墙', '石_碎', '石_沿'), pal('8a6f4c', 'b08a58', '6f7a5a', '9a5f42', 'c4a06a'), 2600, (30, 130), (4, 12), .14, .6, jit=8, press=(.35, .8)); fill(of('崖_左', '崖_右'), pal('3a2a4a', '5a3a4a', '7c4a3e', 'a05f3e'), 2200, (60, 240), (4, 14), .30, .62, press=(.12, .45), jit=9); fill(of('纸'), pal('f0b458', 'ffd68a'), 60, (20, 60), (4, 10), .05, .2, press=(.8, 1)); say('墙、崖')
    T = np.where((of('石_沿') & (p[..., 1] > 5))[..., None], 1, T)          # 台子后头那道边离打架的地方十米，火星照不到
    C = np.where((hit & ~of('石_板'))[..., None], C * form[..., None], C); C = np.where(top[..., None], C * form[..., None], C)
    srgb = lambda a: (np.clip(a, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8); cv2.imwrite(f'{OUT}/静.png', srgb(quiet)[..., ::-1]); cv2.imwrite(f'{OUT}/色.png', srgb(C)[..., ::-1]); q = np.stack([T[..., 0], G, paper], -1); cv2.imwrite(f'{OUT}/序.png', (np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]); cv2.imwrite(f'{OUT}/丝.png', (np.clip(_G / 6 + .5, 0, 1) * 255 + .5).astype(np.uint8)); say('存了')
