"""彩玻璃：整条街是一扇窗。一块玻璃一个颜色，中间是铅条，光从背后透过来，脸、褶子、瓦、木纹是拿黑颜料画在玻璃上的。没有影子。
用法：glass.py [切]      切玻璃和铅条那一步半分钟，会存着；街改了或者切法改了加“切”重来"""
from common import *
S = Street(); N = S.names; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); G = np.random.default_rng(7)
near = lambda *q: S.named(*q); CUT = f'{OUT}/彩玻璃_切.npz'

# ---------- 一、二：切玻璃，抹圆，铅条 ----------
@njit(parallel=True)
def petals(h, w, sx, sy, an, g):          # 叶子：每片是一个歪着的长圆，谁近归谁
    o = np.zeros((h, w), np.int64)
    for y in prange(h):
        for x in range(w):
            cx, cy = x // g + 1, y // g + 1; m = 1e9
            for a in range(max(cy - 2, 0), min(cy + 3, sx.shape[0])):
                for b in range(max(cx - 2, 0), min(cx + 3, sx.shape[1])):
                    dx, dy = x - sx[a, b], y - sy[a, b]; c, s = np.cos(an[a, b]), np.sin(an[a, b]); u, v = dx * c + dy * s, (-dx * s + dy * c) * 1.7; d = u * u + v * v
                    if d < m: m = d; o[y, x] = a * 4096 + b
    return o


def cut():
    P = np.zeros((H, W), np.int64); base = [0]
    def put(m, *parts):          # 给 m 里的像素编号：parts 是几个整数图，凑在一起就是一块
        k = np.zeros(int(m.sum()), np.int64)
        for q in parts: q = np.asarray(q)[m] if np.ndim(q) == 2 else q; k = k * 4096 + (np.asarray(q, np.int64) & 4095)
        _, k = np.unique(k, return_inverse=True); P[m] = k + base[0] + 1; base[0] += int(k.max(initial=-1)) + 2; return base[0]
    sky = ~S.hit; wob = noise(420, 3, 2, stretch=2.6); band = yy / 74 + 1.15 * wob + .25 * noise(160, 5, 2, stretch=3); b = np.floor(band).astype(int); cut = np.floor(xx / 560 + per(b + 50, 4) * 7 + .10 * noise(200, 8)).astype(int); put(sky & ~S.pool, b + 50, cut + 50)
    flat = S.of('灰泥', '塔'); t = np.stack([-S.n[..., 1], S.n[..., 0]], -1); along = (S.p[..., 0] * t[..., 0] + S.p[..., 1] * t[..., 1]); side = np.round(np.degrees(np.arctan2(S.n[..., 1], S.n[..., 0])) / 30).astype(int) % 12
    for i in np.unique(S.kind[flat]):          # 墙：一行一行切，竖缝错开。切多大看它在画面上有多大，斜着看的墙切得长些
        if S.mat[i] == '塔': put(flat & (S.kind == i), np.digitize(S.p[..., 2], (30.2, 54.3, 66.5, 68.6)), (np.floor(S.p[..., 2] / 6.4) * (S.p[..., 2] < 66)).astype(int)); continue
        for q in np.unique(side[flat & (S.kind == i)]):
            m = flat & (S.kind == i) & (side == q); e = m[:, 1:] & m[:, :-1]
            if m.sum() < 900: put(m, 0); continue
            d = max(np.median(S.far[m]), 1); wide = 1 / max(np.median(np.abs(np.diff(along, axis=1))[e]), 1e-6); r = max(.50, 84 / (2 * cam.F / d)); w1 = noise(300, 11 + int(i), 2); row = np.floor(S.p[..., 2] / r + .16 * w1 + per(np.array([i]), 9)[0]).astype(int); col = np.floor(along / max(r * 1.6, 118 / wide) + per(row + 900 + int(i) * 31, 6) * 3 + .12 * noise(260, 40 + int(i), 2)).astype(int); put(m, row + 40, col + 900)
    road = S.of('路', '土'); y = S.p[..., 1]; far = road & (S.far > 9.6); put(road & ~far & S.of('路'), S.kind, S.id % 4096, S.id // 4096); r = np.floor(np.log(np.maximum(y, .1)) * 11 + .2 * noise(260, 71, 2, stretch=2)).astype(int); put(far, r + 60, np.floor(S.p[..., 0] / (y * .085) + per(r + 60, 12) * 2 + .2 * noise(200, 72)).astype(int) + 900)
    tile = S.of('瓦'); a = S.id - 1 - (1 << 20); rf = a // 20000; big = tile & (a >= 0); eave = near('瓦_右一') & big & (S.far < 13); put(eave, S.id % 4096, S.id // 4096); big &= ~eave; near_ = big & (S.far < 13)          # 右边那片只看得见檐口，一片瓦一块； 近处的瓦切成一排压一排的鱼鳞，远处的一条一条
    u, w_ = np.zeros((2, H, W), np.float32)
    for q in np.unique(rf[near_]): m = near_ & (rf == q); a, b = flat_uv(S.uv, m); u[m], w_[m] = a[m] / .46, b[m] / .44
    r = np.floor(w_); f = w_ - r; q = u + .5 * (r % 2); r = r - (f < .46 * np.sqrt(np.clip(1 - (2 * (q % 1) - 1) ** 2, 0, 1))); q = u + .5 * (r % 2); put(near_, rf, r.astype(int) + 9, np.floor(q).astype(int) + 9)
    put(big & ~near_, rf, np.floor(S.uv[..., 1] / np.maximum(.55, 60 / (2 * cam.F / np.maximum(S.far, 1)) / .5)).astype(int), np.floor(S.uv[..., 0] / 1.7 + .5 * np.floor(S.uv[..., 1] / .9)).astype(int) + 9); put(tile & ~big & ~eave, S.kind)
    leaf = S.of('叶'); lm = blur(leaf.astype(np.float32), 7) > .30; lm &= ~S.of('树皮') | leaf
    g = 46; jx, jy = np.meshgrid(np.arange(-1, W // g + 2), np.arange(-1, H // g + 2)); sx, sy = (jx + G.uniform(.1, .9, jx.shape)) * g, (jy + G.uniform(.1, .9, jx.shape)) * g; an = G.uniform(0, np.pi, jx.shape)
    pet = petals(H, W, sx, sy, an, g)
    rest = S.hit & ~(flat | road | tile | leaf); put(rest, S.kind, S.id % 4096, S.id // 4096)
    bark = S.of('树皮'); put(bark, np.floor(S.p[..., 2] / .55 + .3 * noise(120, 81)).astype(int) + 9, S.id % 4096)
    brl = near('木_桶'); put(brl, np.floor(np.arctan2(S.p[..., 1] - 4.42, S.p[..., 0] + 2.02) * 3.6).astype(int) + 20, np.digitize(S.p[..., 2], (.10, .27, .55, .72)))
    cl = near('车盖'); c_, s_ = np.cos(np.radians(-52)), np.sin(np.radians(-52)); cy = -(S.p[..., 0] - 1.72) * s_ + (S.p[..., 1] - 4.62) * c_; put(cl, (S.n[..., 2] > .62).astype(int), np.floor(cy * 3.0 + .30 * noise(200, 91)).astype(int) + 30)
    sg = S.of('牌', '字'); put(sg, 0)
    coat = near('外套'); put(coat, np.floor(S.p[..., 2] / .44).astype(int) + 9, (along > np.median(along[coat])).astype(int))
    put(lm & (leaf | sky | S.of('叶')), pet % 4096, pet // 4096); put(S.pool, S.pool_id % 4096, np.floor(yy / 42 + .5 * noise(300, 95, 2, stretch=3)).astype(int) + 9, np.floor(xx / 420 + per(np.floor(yy / 42).astype(int), 96) * 3).astype(int) + 9)
    say('切了', len(np.unique(P)), '块')


    # ---------- 二、碎的并掉，边抹圆，铅条 ----------
    def fill(L, hole):          # 洞里的像素归最近的那一块
        d, l = cv2.distanceTransformWithLabels(hole.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); v = np.zeros(l.max() + 1, L.dtype); v[l[~hole]] = L[~hole]; return np.where(hole, v[l], L)
    def pieces(P):
        from skimage.measure import label
        c = label(P + 1, connectivity=1); n = c.max() + 1; D = away(border(c)); r = np.zeros(n, np.float32); np.maximum.at(r, c.ravel(), D.ravel()); return c, np.bincount(c.ravel(), minlength=n), r
    c, area, r = pieces(P); slim = (r < 5.0)[c]; bars = slim & (S.of('铁', '木') | near('牌臂', '牌链')) & ~S.pool & (S.far < 12); bars &= ~lm; P = fill(P, slim | (area < 420)[c]); P = smooth(P, 5.0); c, area, r = pieces(P); P = fill(P, ((area < 420) | (r < 5))[c]); I, _ = relabel(P); n = I.max() + 1; say('抹圆了，剩', n)
    mean = lambda a: np.bincount(I.ravel(), a.ravel(), n) / np.maximum(np.bincount(I.ravel(), minlength=n), 1)
    kk = np.where(S.hit, S.kind.astype(np.int64), 255); cnt = np.bincount(I.ravel().astype(np.int64) * 256 + kk.ravel(), minlength=n * 256).reshape(n, 256); K = cnt.argmax(1); air = K == 255; K = np.where(air, 0, K); mid = np.stack([mean(xx), mean(yy)], 1); wet = mean(S.pool.astype(np.float32)) > .5; leafy = (mean(lm.astype(np.float32)) > .5) & ~wet
    group = np.where(wet, 900, np.where(leafy, 901, np.where(air, 902, K))); d1 = away(border(I)); d2 = away(border(group[I])); k = I[:-1, :-1]; a, b, d = I[:-1, 1:], I[1:, :-1], I[1:, 1:]; j = ((k != a).astype(int) + (b != k) * (b != a) + (d != k) * (d != a) * (d != b)) >= 2; J = np.zeros((H, W), bool); J[:-1, :-1] = j; d3 = away(J)
    w = 3.0 + .7 * noise(70, 21, 2); edge = lambda d, w: ss(w + 1.1, w - 1.1, d); lead = np.maximum.reduce([edge(d1, w), edge(d2, w + 1.9), edge(d3, w * 1.9 + .6), blur(bars.astype(np.float32), 1.6) * 1.5]).clip(0, 1); lead = ss(.22, .78, blur(lead, 1.6)); say('铅条好了')
    np.savez(CUT, I=I, K=K, air=air, wet=wet, leafy=leafy, lead=lead, d1=d1, mid=mid, lm=lm)


if '切' in sys.argv or not os.path.exists(CUT): os.makedirs(OUT, exist_ok=True); cut()
D = np.load(CUT); I, K, air, wet, leafy, lead, d1, mid, lm = (D[k] for k in 'I K air wet leafy lead d1 mid lm'.split()); n = len(K); sky = ~S.hit; mean = lambda a: np.bincount(I.ravel(), a.ravel(), n) / np.maximum(np.bincount(I.ravel(), minlength=n), 1)


# ---------- 三、每块玻璃什么颜色 ----------
def shade(*w): return sum(k * S.light[a][..., :3].mean(-1) if a != '灯' else k * S.light[a][..., :3].mean(-1) for a, k in zip('天日灯', w))
form = shade(1.0, .55, 0.0); lamp = S.light['灯'][..., 0]; v = mean(np.minimum(form, 1.2)); fire = mean(np.minimum(lamp, 3)); up = np.argsort(np.argsort(v)) / n
C = {'灰泥_左一': '14123e 1e1b5a 2a2878 3a3a96 5a5cb8', '灰泥_左二': '6e3412 a3591c c88030 dfa648 f0cc7a', '灰泥_左三': '1c4a5c 2c6f80 4c94a0 7cb8b8 aed8cc', '灰泥_左四': '3a5e94 5a82b8 86a8d4 aec8e4 d4e4ee', '灰泥_右一': '0c3440 14505a 1e6c72 338c88 5cb0a2', '灰泥_右二': '4a1830 74243c 9c3a48 c0605a dc927c', '灰泥_右三': '46407c 6660a4 8c86c4 b4aedc d8d2ee', '灰泥_远': '7c86b8 9aa4cc b8bede d4d4e8 ece4ea', '塔': 'a294c4 bcb0d6 d6cae4 ece0ea fbf2ec', '瓦_左二': '16205e 243486 3a50ac 5a74c8 8aa0de', '瓦_右一': '2a1040 431a5c 60307c 7f4c9a a478ba', '瓦_右二': '7a1a14 a4301c c4502a dc7a44 eca870', '瓦': '7c2a1e a4442c c46a46 d89468 e8bc94',
 '石': '2c3450 44506e 64708e 8a94ac b4bcca', '路': '2a3260 464e82 6a72a4 929ac2 bcc2dc', '土': '2c2c50 3c3c66 50507c 666690 8080a4', '木': '4a200c 73361a 9c5424 bf7a38 d9a35e', '铁': '14284a 1e3f70 2c5c98 4a80b8 7aa8d0', '布': '5c0610 860c18 b01822 cc3434 e06a5c', '麻': 'a87c50 c8a070 dcbe92 ecd8b6 f6ecd6', '衣': '0a3a30 10584a 1c7862 3a9a7e 6abc9e', '巾': 'c07c10 dc9c18 f0bc30 f8d45c fce694', '裤': '2a1c4a 3c2a66 543e84 7058a0 9078bc', '靴': '3a1a10 54281a 703a26 8c5236 a87050', '皮': 'b8846c d0a088 e2bca4 eed2be f6e4d6', '发': '30180c 4a2814 64381c 7e4c28 986438', '树皮': '3a2430 583a4c 785468 947288 b094a4', '屋里': '1c0a24 2c1236 40204a 5a3462 7a507e', '玻璃': '2060a0 3f86c0 6cb0d8 a0d0e6 d4ecf2', '陶': '7a2c10 a2461c c46a34 d89058 e8b888', '牌': 'e8e0c8 f0ead6 f4f0e2 f8f6ec fcfaf4', '水': 'e8dcc0 f2e8cc f8f0dc fcf6e8 fffcf2', '字': '101010 101010 101010 101010 101010', '亮': 'ffe890 fff0b0 fff6d0 fffae4 ffffff'}
ramps = {k: np.stack([rgb(h) for h in q.split()]) for k, q in C.items()}
def pick(name, u): r = next(ramps[q] for q in (name, name[:4], name.split('_')[0], '石') if q in ramps); u = np.clip(u, 0, .999) * 4; i = int(u); return r[i] + (r[i + 1] - r[i]) * (u - i)
rnd = per(np.arange(n), 31, 6); base = np.zeros((n, 3), np.float32); two = np.zeros((n, 3), np.float32); vk = {}
for i in np.unique(K): q = (K == i) & ~air; lo, hi = np.percentile(v[q], [8, 95]) if q.sum() > 5 else (v[q].min(initial=0), v[q].max(initial=1) + .15); vk[i] = (lo, max(hi, lo + .12))
for i in range(n):
    if air[i] and not leafy[i]: continue
    lo, hi = vk.get(K[i], (0, 1)); u = .12 + .62 * np.clip((v[i] - lo) / (hi - lo), 0, 1) + (rnd[i, 0] - .5) * .42; base[i] = pick(N[K[i]], u); two[i] = pick(N[K[i]], u + .22 * (1 if rnd[i, 1] > .4 else -1))
# 天：地平线那头是奶油黄，往上是粉、紫、蓝
sk = [(0, '2440a8'), (130, '3f62c8'), (270, '7f94dc'), (390, 'b0a8e0'), (500, 'e2b8cc'), (600, 'f8cfa6'), (720, 'fde6ac'), (1300, 'fff2cc')]; ys = np.array([a for a, _ in sk], float); cs = np.stack([rgb(b) for _, b in sk])
def heaven(y): return np.stack([np.interp(y, ys, cs[:, c]) for c in range(3)], -1)
q = air & ~leafy; base[q] = heaven(mid[q, 1] + (rnd[q, 0] - .5) * 130); two[q] = heaven(mid[q, 1] + (rnd[q, 1] - .5) * 300 + 40)
lf = np.stack([rgb(h) for h in '1f5a30 2f7a38 4f9a40 7cb448 a8c850 d0d668 ecdf8c f6edc4 c89a3c'.split()]); q = np.flatnonzero(leafy); u = np.clip(.15 + .55 * (mid[q, 1] < 420) * (1 - mid[q, 1] / 700) + (rnd[q, 0] - .5) * .7 + .25 * air[q], 0, .999); base[q] = lf[(u * 9).astype(int)]; two[q] = lf[(np.clip(u + .15, 0, .999) * 9).astype(int)]
glow = np.array([np.isin(N[K[i]], ('玻璃_窗左二', '屋里_左二窗')) for i in range(n)]) & ~air; base[glow] = rgb('ffd860') * 1.1; two[glow] = rgb('ffb030')
warm = np.clip(fire / (fire + .55), 0, .75)[:, None] * ~air[:, None] * (~glow)[:, None]; base = base * (1 - warm) + (base * rgb('ffd890') * 2.4 + rgb('e8a030') * .22) * warm; two = two * (1 - warm) + (two * rgb('ffc060') * 2.6 + rgb('f0b040') * .25) * warm


# ---------- 四、玻璃里的丝和泡，画上去的黑颜料，从背后来的光 ----------
def tile_noise(size, cell, stretch, seed, oct=4):          # 四边接得上的一张丝纹
    f = np.fft.rfft2(np.random.default_rng(seed).standard_normal((size, size))); ky, kx = np.fft.fftfreq(size)[:, None], np.fft.rfftfreq(size)[None]; k = np.sqrt((kx * stretch) ** 2 + ky ** 2); a = np.fft.irfft2(f * (1 / (1 + (k * cell) ** 2) ** 1.05), s=(size, size)); return ((a - a.mean()) / a.std()).astype(np.float32)
T1, T2 = tile_noise(2048, 210, 3.2, 1), tile_noise(2048, 60, 9, 2); ang = np.where(air | wet, (rnd[:, 2] - .5) * .25, np.where(leafy, rnd[:, 2] * 3.14, np.where(np.isin(S.mat[K], ('木', '树皮', '路')), 0, (rnd[:, 2] - .5) * 2.2)))
wood = np.isin(S.mat[K], ('木', '树皮', '衣', '裤', '巾')) & ~air & ~leafy; dx, dy = np.gradient(blur(S.uv[..., 0], 2))[::-1]; g2 = lambda a: np.bincount(I.ravel(), np.clip(a, -.05, .05).ravel(), n); ang = np.where(wood, np.arctan2(g2(dy), g2(dx)), ang)          # 木头、衣服的丝顺着它自己的长
c, s = np.cos(ang)[I].astype(np.float32), np.sin(ang)[I].astype(np.float32); ox, oy = (rnd[:, 3] * 2048)[I].astype(np.float32), (rnd[:, 4] * 2048)[I].astype(np.float32); wx, wy = 34 * noise(230, 33, 2), 34 * noise(230, 34, 2); mx, my = ((xx + wx) * c + (yy + wy) * s + ox) % 2048, (-(xx + wx) * s + (yy + wy) * c + oy) % 2048; st = lambda T: cv2.remap(T, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); t1, t2 = st(T1), st(T2)
milk = np.where(air | wet | leafy, .95, .55)[I].astype(np.float32); m = np.clip(.5 + .42 * t1 * milk, 0, 1)[..., None]; body = base[I] * (1 - m) + two[I] * m; body = np.maximum(body, 1e-4) ** (1 + .055 * t2 + .15 * t1)[..., None].clip(.6, 1.6); say('玻璃好了')
tw = blur(S.of('叶').astype(np.float32), 2.5) > .01; inner = ~S.pool & ~sky & ~leafy[I] & ~tw; soft = blur(S.n, 1.4); cr = np.linalg.norm(np.diff(soft, axis=1, prepend=0), axis=-1) + np.linalg.norm(np.diff(soft, axis=0, prepend=0), axis=-1); e = border(np.where(S.of('瓦', '布', '叶'), 0, S.id)) & inner & (S.far < 14); near_ = S.of('瓦') & (S.far < 13)
trace = np.maximum(blur(e.astype(np.float32), 1.2) * 1.3, ss(.07, .20, cr) * .7 * inner * ~S.of('布', '瓦', '皮', '发', '塔')).clip(0, 1); ink = blur(S.of('字').astype(np.float32), 1.0)
arc = lambda k, r: ss(r, .3 * r, np.abs(d1 - k)); trace = np.where(near_, np.maximum(arc(12, 2.2) * .55, arc(19, 1.6) * .4), trace)          # 鱼鳞里头再描一圈
key = blur(np.clip(S.n @ np.float32([-.45, -.60, .66]), 0, 1), 1.5); ref = mean(key)[I]; hollow = blur(S.light['天'][..., 0], 3); hollow = np.clip(1 - hollow / (blur(hollow, 60) + .02), 0, 1); matt = np.clip((ref - key) * 1.5 + hollow * .8, 0, 1) * inner; brush = .5 + .5 * np.tanh(1.5 * tile_noise(4096, 14, 5, 5)[:H, :W]); matt = np.clip(matt * 1.2 - .18 * brush, 0, .88)
cloth = near('车盖', '外套', '袖', '裤', '围巾'); fold = blur(key, 2.5) - blur(key, 11); matt = np.where(cloth, np.clip(matt * .7 + ss(-.015, -.09, fold) * .8, 0, .9), matt); trace = np.maximum(trace, cloth * ss(-.05, -.12, fold) * .95)
f = head(); E = []          # 脸：眉、眼、鼻、嘴一笔一笔描
for q in (-1, 1): E += [(bend(f([(q * .014, -.0965, 1.6415), (q * .030, -.0945, 1.6480), (q * .049, -.078, 1.6420)])), (1.4, 1.4) + (1.0,) * 27), (bend(f([(q * .017, -.0940, 1.6235), (q * .031, -.0955, 1.6290), (q * .046, -.0820, 1.6225)])), 1.25), (bend(f([(q * .019, -.0940, 1.6200), (q * .031, -.0945, 1.6170), (q * .043, -.0840, 1.6200)])), .7), (f([(q * .031, -.0945, 1.6255), (q * .031, -.0945, 1.6205)]), 1.7)]
E += [(bend(f([(.013, -.0965, 1.6400), (.009, -.1050, 1.6180), (.013, -.1120, 1.5975), (.002, -.1130, 1.5930), (-.010, -.1080, 1.5960)])), .85), (bend(f([(-.023, -.0980, 1.5680), (0, -.1035, 1.5670), (.023, -.0980, 1.5685)])), 1.1), (bend(f([(-.012, -.1000, 1.5570), (0, -.1010, 1.5555), (.012, -.1000, 1.5570)])), .6)]
trace = np.maximum(trace, draw(E)); matt = np.where(near('皮_头'), np.clip((ref - key) * 1.1, 0, .5), matt)
grain = np.where(S.of('木', '树皮'), ss(.60, .97, np.sin(S.uv[..., 1] * 210 + 2.2 * noise(90, 61, 3)) * .5 + .5 + .12 * t2) * .32 * ss(26, 8, S.far), 0) * inner
paint = 1 - (1 - trace * .84) * (1 - matt * .80) * (1 - grain) * (1 - ink * .97); say('颜料好了')
gl = lambda x, y, r: np.exp(-(((xx - x) / r) ** 2 + ((yy - y) / (r * .8)) ** 2)); back = .52 + .85 * gl(2250, 760, 900) + .50 * gl(1540, 900, 420) + .30 * gl(2300, 150, 1100); back = np.where(S.pool, 1.25, np.where(air[I], np.maximum(back, 1.15), back)); dirt = .40 + .60 * ss(1, 15, d1); hot = near('亮', '玻璃_灯')
lit = body * (back * dirt * (1 - paint))[..., None]; lit = np.where(blur(hot.astype(np.float32), 5)[..., None] > .25, np.float32([2.6, 2.1, 1.2]), lit); out = lit * 1.9 * (1 - lead)[..., None]; out += .07 * blur(out, 5) + .035 * blur(out, 40) + .05 * blur(np.clip(out - 1.0, 0, None), 130) + np.float32([.0032, .0030, .0034]); save(1 - np.exp(-out), '彩玻璃')
