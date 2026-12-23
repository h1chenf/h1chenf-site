"""天：直接用用户图里的天。抠掉石柱、山、火星，补平，放大一倍。镜头横着走、往前走，天都不动（远得没有视差）。
顺手出一张很糊的「雾色」：远处的东西淡进它里头。火星一颗颗量出来存成表，进游戏再让它们飘。
用法：sky.py [路 裂 岸]          存 WORK/天_*.png、雾_*.png、火星.npz"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ni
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
    """火星：比四周亮的小点。量出位置、大小、颜色，再从天上抹掉；柱子底下那团糊光留着。"""
    a = ref('裂'); l = a @ [.3, .59, .11]; o = ni.grey_opening(l, size=(9, 9)); o = ni.gaussian_filter(o, 3); hot = (l - o > .055); hot[440:] = False; lab, n = ni.label(hot); S = []
    for i, s in enumerate(ni.find_objects(lab), 1):
        q = lab[s] == i; w = np.where(q, l[s] - o[s], 0); yy, xx = np.mgrid[s]; t = w.sum(); c = (a[s] * w[..., None]).sum((0, 1)) / t; S.append((xx.ravel() @ w.ravel() / t, yy.ravel() @ w.ravel() / t, np.sqrt(q.sum()), w.max(), *c))
    S = np.array(S, np.float32); np.savez(f'{p.W}/火星.npz', S=S); print('火星', len(S), '大的', (S[:, 2] > 3).sum())
    m = ni.binary_dilation(l - o > .03, iterations=2); m[436:] = False; a[436:] = a[430:435].mean(0)[None]; bg = np.stack([ni.median_filter(a[::2, ::2, i], 31) for i in range(3)], -1); bg = np.stack([ni.gaussian_filter(ni.zoom(bg[..., i], 2, order=1), 6) for i in range(3)], -1); warm = np.stack([ni.gaussian_filter(np.maximum(a - bg, 0)[..., i], (7, 9)) for i in range(3)], -1); sky = bg + warm * .8; low = np.stack([ni.gaussian_filter(ni.minimum_filter(ref('裂')[..., i], (9, 21)), 5) for i in range(3)], -1); sky += (np.minimum(sky, low + .012) - sky) * (k.ss(290, 330, np.arange(768)) * (np.arange(768) < 437))[:, None, None]; sky[437:] = sky[430:436].mean(0); out('裂', sky, 437)
    # 天边那一排火，加上它映在地上的一道金光：图减去空天、空地，单独存一条（图上第 300 到 620 行），进引擎加在最上头，让它动
    import burnt as bn
    a = bn.ref(); q = np.concatenate([np.clip(sky, 0, 1)[:437], bn.horizon(bn.glint(a))[437:]]); f = np.maximum(a - q, 0)[300:620] * k.ss(300, 352, np.arange(300, 620))[:, None, None]
    Image.fromarray((np.clip(f, 0, 1) * 255 + .5).astype(np.uint8)).resize((2688, 640), Image.LANCZOS).save(f'{p.W}/天边火_裂.png')
def shore():
    import shore as so
    a = ref('岸').astype(np.float32); m = np.zeros((768, 1344), bool)
    for P, g in ((so.BIG, 4), (so.SMALL, 4), (so.NEAR, 3), (so.FOLD, 3), (so.BACK, 3)): m |= ni.binary_dilation(so.poly(P, .3, 1) > .05, iterations=g)
    m[:, :420] |= np.arange(768)[:, None] > 388
    a[60:396, 1000:] = fill(a[60:396, 1000:], m[60:396, 1000:], levels=5); a[200:396, :760] = fill(a[200:396, :760], m[200:396, :760], span=60, levels=6); a[396:] = ni.gaussian_filter1d(a[391:395].mean(0), 6, axis=0)[None]; out('岸', a, 398)
if __name__ == '__main__': [dict(路=road, 裂=burnt, 岸=shore)[n]() for n in (sys.argv[1:] or ('路', '裂', '岸'))]
