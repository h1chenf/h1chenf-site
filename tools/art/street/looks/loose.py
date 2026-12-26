"""六张散图怎么用到街上：壁画、珐琅龙从照片取，灯上的彩玻璃照着原图的样子摆，每样东西自己是什么颜色。几处都要用，放在一起。"""
import math, os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from common import WORK, cells, per, rgb
import build
hexes = lambda s: np.stack([rgb(h) for h in s.split()]); lum = lambda c: c @ np.float32([.30, .59, .11])
TURN = math.radians(build.turn_of(build.L2)); ALONG = np.float32([math.cos(TURN), math.sin(TURN)]); OUTW = np.float32([math.sin(TURN), -math.cos(TURN)]); O = np.float32(build.L2[0])          # 主屋那面墙：顺着墙往右、垂直往外、墙的左下角
photo = lambda n: (cv2.imread(f'{WORK}/图/{n}.jpg')[..., ::-1].astype(np.float32) / 255) ** 2.2
MURAL = (705, 965, 185.5)          # 壁画照片上，墙角那一点在哪个像素、一米多少像素；从离地 .52 米往上贴
DRAGON = (935, 933, 800, .33 * .90, .54, 2.50)          # 龙那张照片：圆心、半径多少像素；牌子的半径、离墙多远、多高
OWN = {'石': 'b0a898', '石_阶': 'c4b8a0', '路': '9a8c7c', '土': '6c5a48', '木': 'a04428', '木_板窗': '2f7a68', '木_窗': '2f7a68', '木_凳': 'b88448', '木_桶': '8c6038', '木_椽': '8c3a24', '木_檐': '7c3422', '瓦': '50525c', '玻璃': 'ffd070', '铁': '3c3430', '布': '4f7ca0', '麻': 'dcc498', '皮': 'f4c8a0', '发': '3a2418', '衣': 'b02a1c', '裤': '46587c', '靴': '4a3224', '巾': 'f6ead0', '树皮': '8c6448', '叶': '7c9a4c', '屋里': '40241a', '牌': '1c3f9c', '字': 'f4c04c', '金': 'e8a83c', '陶': 'c0603a', '塔': '8c94a8', '亮': 'fff0c0', '水': '3a4a5a', '灰泥': 'd8b890'}
STONES, LEAVES = 'a08c70 7e8890 ac9068 868c84 b49c74 94806e', '5c8a44 8aa04a b09a3c 6c9a5c'
own = lambda n: next(OWN[k] for k in (n[:4], n[:3], n.split('_')[0]) if k in OWN)


def mural():
    """壁画：照片上亮一块暗一块的先拉匀，颜色提一点。"""
    a = photo('壁画'); a = a / (.45 * cv2.GaussianBlur(lum(a), (0, 0), 60)[..., None] + .55 * float(np.median(lum(a)[420:960, 710:1560]))) * .30; g = lum(a)[..., None]; return np.maximum(g + (a - g) * 1.9, 0)
def pane(a, z, seed=3):
    """灯罩上一点（绕着轴的角、多高，按肚子的半径算）是什么颜色，离铅条多远。上头竖着一条条，当中一圈睡莲，底下一片片。"""
    a = a / (2 * np.pi); k = np.select([z > 2.10, z > 1.22], [0, 1], 2); n = np.choose(k, (22, 18, 16)); y = np.choose(k, ((z - 2.1) * 2.3 + 40, (z - 1.22) * 3.5 + 80, (z - .3) * 4.2 + 120)); i, e = cells((a % 1) * n, y.astype(np.float32), seed); r = per(i, 17, 2); C = np.stack([hexes('1f6b45 4d9a48 7a3f92 b8322a d9782a 2f7f86 9cb84a 5a2f7a'), hexes('fff0d2 ffd2c0 ff9c88 ffe08a f4f0dc 4f9a52 ffb8a8 ffe9c0'), hexes('2350b8 2aa0a8 2f8a4c e0b444 3a6ad0 1f7a86 6cb060 f0dca0')]); return C[k, (r[..., 0] * 7.99).astype(int)] * (.75 + .5 * r[..., 1])[..., None], e
