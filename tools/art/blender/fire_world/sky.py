"""天：直接用用户图里的天。抠掉石柱、山、火星，补平，放大一倍。镜头横着走、往前走，天都不动（远得没有视差）。
顺手出一张很糊的「雾色」：远处的东西淡进它里头。火星一簇簇抠下来存成一张小图，进游戏再让它们飘。
用法：sky.py [路 裂 岸]          存 WORK/天_*.png、雾_*.png、火星.png、火星.npz、天边火_裂.png"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ni, sparse
from scipy.sparse import linalg as splinalg
import plan as p, kit as k
from fill import fill
def mask(polys, grow=3):
    m = Image.new('L', (1344, 768), 0); d = ImageDraw.Draw(m); [d.polygon([tuple(q) for q in P], fill=255) for P in polys]; return ni.binary_dilation(np.asarray(m) > 0, iterations=grow)
def out(n, a, yh, haze_blur=46):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize((2688, 1536), Image.LANCZOS); b = np.asarray(im, float) / 255; Y, X = np.mgrid[0:1536, 0:2688] / 2.0; g = k.fbm(np.stack([X / 9, Y / 5, 0 * X], -1), 5, 4); l = b.mean(-1, keepdims=True); b = b * (1 + .05 * g[..., None]) + np.random.default_rng(0).normal(0, .0035, b.shape); Image.fromarray((np.clip(b, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{p.W}/天_{n}.png')
    q = a.copy(); h = int(yh); q[h - 3:] = q[h - 12:h - 3].mean(0)[None]; s = np.stack([ni.gaussian_filter(q[..., i], (haze_blur * .35, haze_blur), mode='nearest') for i in range(3)], -1); Image.fromarray((np.clip(s, 0, 1) * 255 + .5).astype(np.uint8)).resize((336, 192), Image.BILINEAR).save(f'{p.W}/雾_{n}.png'); print(n, '好了', flush=True)
def ref(n): return np.asarray(Image.open(f'{p.W}/ref_{n}.png').convert('RGB'), float) / 255
def road():
    a = ref('路'); m = mask([[(222, 20), (244, 20), (254, 60), (254, 420), (290, 480), (160, 480), (200, 420), (206, 100)], [(1100, 138), (1118, 138), (1128, 200), (1130, 400), (1172, 456), (1070, 456), (1092, 400)], [(542, 298), (554, 298), (560, 378), (536, 378)], [(586, 334), (595, 334), (599, 374), (582, 374)], [(626, 342), (633, 342), (636, 372), (623, 372)], [(705, 340), (712, 340), (715, 372), (701, 372)], [(738, 310), (747, 310), (752, 376), (732, 376)], [(848, 278), (862, 278), (872, 378), (838, 378)]]); m[369:] = False; a[:369] = fill(a[:369], m[:369], span=40, levels=5); a[369:] = ni.gaussian_filter1d(a[363:369].mean(0), 5, axis=0)[None]; out('路', a, 370)
def burnt():
    """火星连像素从用户图上一簇簇抠下来，排进一张小图，进引擎各自往上飘；剩下的淡烟留在天上，柱子底下的火另存一条。"""
    a = ref('裂')
    rows = np.arange(768)
    a[436:] = a[430:435].mean(0)[None]
    bg = np.stack([ni.gaussian_filter(ni.zoom(ni.median_filter(a[::2, ::2, i], 31), 2, order=1), 6) for i in range(3)], -1)
    sky = bg + .8 * np.stack([ni.gaussian_filter(np.maximum(a - bg, 0)[..., i], (7, 9)) for i in range(3)], -1)
    low = np.stack([ni.gaussian_filter(ni.minimum_filter(ref('裂')[..., i], (9, 21)), 5) for i in range(3)], -1)
    sky += (np.minimum(sky, low + .012) - sky) * (k.ss(290, 330, rows) * (rows < 437))[:, None, None]
    d = np.maximum(a - sky, 0)          # 比空天亮的就是火星和火
    hot = ni.gaussian_filter(d.max(-1), .5) > .04
    lab, n = ni.label(hot, np.ones((3, 3)))
    box = ni.find_objects(lab)
    big = np.bincount(lab.ravel(), minlength=n + 1)
    stay = {i for i, s in enumerate(box, 1) if s[0].stop > 345 or big[i] > 260}          # 贴着天边的、连成一大片的是火，留在那一条里
    fire = np.isin(lab, list(stay))
    lab[fire] = 0
    far, near = ni.distance_transform_edt(lab == 0, return_indices=True)
    own = lab[near[0], near[1]]
    reach = 3.5 + .7 * np.sqrt(big[own])          # 大颗的带着一圈光晕，一起抠走，不然它飘开以后原地留一团黄
    soft = np.clip((reach + 1.5 - far) / 2.5, 0, 1)
    sky = np.minimum(bg, sky)
    d = np.maximum(a - sky, 0)
    w = (soft == 0).astype(float)          # 火星底下的淡烟，从四周补过来
    wisp = np.stack([ni.gaussian_filter(d[..., i] * w, 5) / (ni.gaussian_filter(w, 5) + 1e-3) for i in range(3)], -1)
    wisp = d + (np.minimum(wisp, d) - d) * soft[..., None]
    pack(d - wisp, own, soft > 0, [i for i in range(1, n + 1) if i not in stay])
    down = k.ss(300, 352, rows)[:, None, None]          # 往下交给天边那一条，火苗尖整簇都归它
    down = np.maximum(down, np.clip(ni.gaussian_filter(fire * 1., 1.5) * 6, 0, 1)[..., None] * (rows > 301)[:, None, None])
    sky[:437] += (wisp * (1 - down))[:437]
    sky[437:] = sky[430:436].mean(0)
    out('裂', sky, 437)
    # 天边那一排火，加上它映在地上的一道金光：图减去空天、空地，单独存一条（图上第 300 到 620 行），进引擎加在最上头，让它动
    import burnt as bn
    a = bn.ref()
    q = np.concatenate([np.zeros((437, 1344, 3)), bn.horizon(bn.glint(a))[437:]])
    f = np.maximum(a - q, 0)
    f[:437] = (wisp * down)[:437]
    save(f[300:620], '天边火_裂', (2688, 640))


def save(a, n, size):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize(size, Image.LANCZOS).save(f'{p.W}/{n}.png')


def pack(d, own, on, ids, wide=512):
    """每簇火星裁一小块，从高到矮一排排码进一张图。火星.npz：在用户图上的方框、在这张图上的方框（都是比例）。"""
    B = ni.find_objects(np.where(on, own, 0))
    B = sorted(((i, B[i - 1]) for i in ids if B[i - 1]), key=lambda q: q[1][0].start - q[1][0].stop)
    x = y = tall = 0
    at = []
    for i, (r, c) in B:
        h, w = r.stop - r.start + 2, c.stop - c.start + 2
        if x + w > wide:
            x, y, tall = 0, y + tall, 0
        at.append((i, r, c, x + 1, y + 1))
        x, tall = x + w, max(tall, h)
    A = np.zeros((-(-(y + tall) // 64) * 64, wide, 3))
    S = []
    for i, r, c, u, v in at:
        h, w = r.stop - r.start, c.stop - c.start
        A[v:v + h, u:u + w] = d[r, c] * (own[r, c] == i)[..., None]
        S.append((c.start / 1344, r.start / 768, c.stop / 1344, r.stop / 768, u / wide, v / len(A), (u + w) / wide, (v + h) / len(A)))
    save(A, '火星', (wide * 2, len(A) * 2))
    np.savez(f'{p.W}/火星.npz', S=np.array(S, np.float32))
    print('火星', len(S), '簇，小图', A.shape[:2])


def behind(a, m, turn, foot):
    """山后头的天：底色像绷一张膜，从山的轮廓外头顺着接进来，底下接到天边的颜色 foot；云的细纹从右边第 turn 列照镜子借过来。"""
    H, W = m.shape
    G = lambda v, r: np.stack([ni.gaussian_filter(v[..., i], r) for i in range(3)], -1)
    ok = (~m).astype(float)
    low = G(a * ok[..., None], 5) / (ni.gaussian_filter(ok, 5) + 1e-6)[..., None]
    low[-1] = np.where(m[-1][:, None], foot, low[-1])
    todo = m.copy()
    todo[-1] = False
    at = np.full((H, W), -1)
    at[todo] = np.arange(todo.sum())
    y, x = np.nonzero(todo)
    n = len(y)
    count, b, cells = np.zeros(n), np.zeros((n, 3)), []
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):          # 每一格等于四邻的平均
        v, u = y + dy, x + dx
        i = np.nonzero((v >= 0) & (u >= 0) & (u < W))[0]
        j = at[v[i], u[i]]
        count[i] += 1
        cells.append((i[j >= 0], j[j >= 0]))
        i = i[j < 0]
        b[i] += low[v[i], u[i]]
    i, j = (np.concatenate(q) for q in zip(*cells))
    solve = splinalg.factorized((sparse.diags(count) - sparse.coo_matrix((np.ones(len(i)), (i, j)), (n, n))).tocsc())
    film = low.copy()
    film[todo] = np.stack([solve(b[:, c]) for c in range(3)], -1)
    X = np.arange(W)
    fine = (a - G(a, 14)).mean(-1, keepdims=True)          # 只借明暗，右边云上的火色不带过来
    new = film + fine[:, np.clip(2 * turn - X, 0, W - 1)] * (1 - k.ss(turn - 50, turn, X))[None, :, None]
    w = ni.gaussian_filter(ni.binary_dilation(m, iterations=3).astype(float), 2)[..., None]
    return a + (new - a) * w


def shore():
    import shore as so
    a = ref('岸').astype(np.float32)
    m = np.zeros((768, 1344), bool)
    for P, g in ((so.BIG, 4), (so.SMALL, 4), (so.NEAR, 3), (so.FOLD, 3), (so.BACK, 3)):
        m |= ni.binary_dilation(so.poly(P, .3, 1) > .05, iterations=g)
    a[60:396, 1000:] = fill(a[60:396, 1000:], m[60:396, 1000:], levels=5)
    a[200:396, :1000] = behind(a[200:396, :1000], m[200:396, :1000], 480, a[384:392, 490:600].mean((0, 1)))
    a[396:] = ni.gaussian_filter1d(a[391:395].mean(0), 6, axis=0)[None]
    out('岸', a, 398)


if __name__ == '__main__': [dict(路=road, 裂=burnt, 岸=shore)[n]() for n in (sys.argv[1:] or ('路', '裂', '岸'))]
