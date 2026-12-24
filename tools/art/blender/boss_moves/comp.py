"""把渲好的人物叠到场地上，再画轨迹、线、火星、光。坐标一律先用 Shot.px 换成像素。"""
import os, numpy as np, math, where
from PIL import Image, ImageDraw, ImageFilter, ImageChops
B = where.OUT
GOLD, WHITE, WARM, BLACK, RED = (255, 206, 120), (236, 240, 246), (255, 190, 110), (12, 12, 14), (214, 70, 58)
class Comp:
    def __init__(c, bg): c.im = bg.convert('RGBA'); c.W, c.H = c.im.size; c.rng = np.random.default_rng(7)
    def lay(c, im, a=1.):
        if a < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
        c.im.alpha_composite(im); return c
    def raw(c, n, a=1., dx=0): 
        im = Image.open(B + 'raw/' + n + '.png').convert('RGBA'); c.lay(ImageChops.offset(im, int(dx), 0) if dx else im, a); f = c.fire(n); return c.light(ImageChops.offset(f, int(dx), 0) if dx else f, a) if f else c
    def fire(c, n):
        """这一格要是另外渲了火（名字_火.png，黑底），拿过来。"""
        f = B + 'raw/' + n + '_火.png'; return Image.open(f).convert('RGB') if os.path.exists(f) else None
    def light(c, im, a=1., glow=.55):
        """只加亮、不挡后面东西的一层：黑底图往上加，再带一圈晕。"""
        k = lambda q, v: q.point(lambda x: int(x * v)); g = im.resize((c.W // 4, c.H // 4), Image.BOX).filter(ImageFilter.GaussianBlur(4.5 * c.W / 1120)).resize(c.im.size, Image.BICUBIC); al = c.im.getchannel('A'); c.im = ImageChops.screen(ImageChops.screen(c.im.convert('RGB'), k(im, a)), k(g, glow * a)); c.im.putalpha(al); return c
    def ghost(c, n, a=.3, tint=(190, 205, 225), mix=.55, blur=1.5, smear=0):
        """残影：压成一个颜色、淡、可以横着拖。"""
        im = Image.open(B + 'raw/' + n + '.png').convert('RGBA'); al = im.getchannel('A'); im = Image.blend(im, Image.new('RGBA', im.size, (*tint, 255)), mix); im.putalpha(al)
        if smear: w = Image.new('RGBA', im.size); n_ = max(6, int(abs(smear) / 3)); f_ = 1 - .70 ** (6 / n_); [w.alpha_composite(c._f(ImageChops.offset(im, int(smear * k / n_), 0), f_)) for k in range(n_)]; im = w
        return c.lay(im.filter(ImageFilter.GaussianBlur(blur)), a)
    def _f(c, im, a): im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a))); return im
    def tone(c, k=1., tint=(255, 255, 255), a=0.): 
        if k != 1: c.im = Image.merge('RGBA', [*[q.point(lambda v: min(255, int(v * k))) for q in c.im.split()[:3]], c.im.getchannel('A')])
        if a: c.lay(Image.new('RGBA', c.im.size, (*tint, int(255 * a))))
        return c
    def line(c, P, w=3., col=WHITE, a=1., fade=(0., 1.), glow=0., taper=True, dash=None):
        """一条线：P = 像素点，fade = 头尾各多亮（从起点到终点），taper = 两头细。"""
        P = np.asarray(P, float); q = 2
        if dash: s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, s[-1], max(2, int(s[-1] / dash * 6))); P = np.stack([np.interp(u, s, P[:, k]) for k in (0, 1)], 1)
        L = Image.new('L', (c.W * q, c.H * q), 0); d = ImageDraw.Draw(L); n = len(P) - 1; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; tot = max(s[-1], 1e-6)
        for i in range(n):
            u = (s[i] + s[i + 1]) / 2 / tot
            if dash and (s[i] % (dash * 2)) > dash: continue
            v = (fade[0] + (fade[1] - fade[0]) * u) * 255 * a; ww = w * q * ((.35 + .65 * math.sin(math.pi * min(max(u, .02), .98)) ** .6) if taper else 1.); x0, y0, x1, y1 = *(P[i] * q), *(P[i + 1] * q)
            d.line([(x0, y0), (x1, y1)], fill=int(v), width=max(1, round(ww)))
            if ww > 3: r = ww / 2 - .5; d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=int(v))
        L = L.resize((c.W, c.H), Image.BOX)
        if glow: g = L.filter(ImageFilter.GaussianBlur(float(glow))).point(lambda v: min(255, int(v * 1.6))); G = Image.new('RGBA', c.im.size, (*col, 0)); G.putalpha(g); c.im.alpha_composite(G)
        G = Image.new('RGBA', c.im.size, (*col, 0)); G.putalpha(L); c.im.alpha_composite(G); return c
    def streak(c, P, n=5, spread=26., w=2.2, col=WHITE, a=.8, fade=(0., 1.), seed=1):
        """一束细丝：顺着 P 走，几根疏密不一，刃划过去的样子，不是一整片白光。"""
        P = np.asarray(P, float); r = np.random.default_rng(seed); T = np.gradient(P, axis=0); N = np.stack([-T[:, 1], T[:, 0]], 1); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
        for k in range(n):
            o = (k / max(n - 1, 1) - .5) * spread + r.normal(0, spread * .08); i0 = int(len(P) * r.uniform(0, .45) * (k > 0)); u = np.linspace(0, 1, len(P))[:, None]
            c.line((P + N * o * (1 - .75 * u))[i0:], w * r.uniform(.4, 1.1), col, a * r.uniform(.45, 1.), fade)
        return c
    def spark(c, p, r=70, n=26, col=WARM, seed=3, dirn=None, wide=360):
        r = float(r); p = np.asarray(p, float); g = np.random.default_rng(seed); gl = Image.new('L', c.im.size, 0); d = ImageDraw.Draw(gl); d.ellipse([p[0] - r * .28, p[1] - r * .28, p[0] + r * .28, p[1] + r * .28], fill=230); gl = gl.filter(ImageFilter.GaussianBlur(r * .22)); G = Image.new('RGBA', c.im.size, (*col, 0)); G.putalpha(gl); c.im.alpha_composite(G)
        for k in range(n):
            a = np.radians((dirn if dirn is not None else 0) + g.uniform(-wide / 2, wide / 2)); l0, l1 = r * g.uniform(.12, .4), r * g.uniform(.45, 1.35); v = np.array([math.cos(a), -math.sin(a)]); q = np.linspace(l0, l1, 8)[:, None]; P = p + v * q + np.array([0, 1.]) * (q / r) ** 2 * r * .16
            c.line(P, g.uniform(1.2, 3.), (255, 236, 200) if g.random() < .5 else col, .95, (1., .1))
        return c
    def star(c, p, r=26, col=GOLD):
        """金芒：能架。"""
        r = float(r); p = np.asarray(p, float); L = Image.new('L', (c.W * 2, c.H * 2), 0); d = ImageDraw.Draw(L)
        for a, l in ((90, 1.), (0, .72)):
            for s in (0, 180): t = np.radians(a + s); v = np.array([math.cos(t), -math.sin(t)]); n = np.array([v[1], -v[0]]); q = p * 2; d.polygon([tuple(q + v * r * 2 * l), tuple(q + n * r * .11 * 2), tuple(q - n * r * .11 * 2)], fill=255)
        L = L.resize((c.W, c.H), Image.BOX); g = L.filter(ImageFilter.GaussianBlur(r * .3)).point(lambda v: min(255, int(v * 2.4)))
        for m, k in ((g, col), (L, (255, 240, 205))): G = Image.new('RGBA', c.im.size, (*k, 0)); G.putalpha(m); c.im.alpha_composite(G)
        return c
    def vig(c, k=.42, cx=.5, cy=.5):
        y, x = np.mgrid[0:c.H // 4, 0:c.W // 4]; r = np.hypot((x / (c.W / 4) - cx) * 1.25, (y / (c.H / 4) - cy) * 1.1); a = np.clip((r - .34) / .55, 0, 1) ** 1.6 * k * 255; G = Image.new('RGBA', c.im.size, (6, 7, 10, 0)); G.putalpha(Image.fromarray(a.astype(np.uint8)).resize(c.im.size, Image.BICUBIC)); c.im.alpha_composite(G); return c
    def save(c, n, q=90): c.im.convert('RGB').save(B + 'out/' + n + '.jpg', quality=q); return n
def arc(p0, p1, bulge, n=40):
    """两点之间的弧，bulge = 往左手边鼓多少像素。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); u = np.linspace(0, 1, n)[:, None]; d = p1 - p0; m = np.array([d[1], -d[0]]); m = m / max(np.linalg.norm(m), 1e-6); return p0 + d * u + m * bulge * 4 * u * (1 - u)
def ring(px, c, r0, r1, a0, a1, z=.02, n=90, yk=1.):
    """地上（或空中）绕一圈的线：世界坐标圆心 c=(x,y)，半径从 r0 到 r1，角度从 a0 到 a1。"""
    t = np.radians(np.linspace(a0, a1, n)); r = np.linspace(r0, r1, n); zz = np.linspace(*z, n) if np.ndim(z) else np.full(n, z); return px(np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t) * yk, zz], 1))
def crack(c, p, r=120, n=9, seed=5, col=(14, 15, 18), sq=.20, a=.95, w=3.):
    """地上炸开的裂纹：贴着地面压扁。"""
    g = np.random.default_rng(seed); p = np.asarray(p, float)
    def go(q, ang, l, ww, dep):
        P = [q]; k = 7
        for i in range(k): ang += g.normal(0, .30); q = q + np.array([np.cos(ang), np.sin(ang) * sq]) * l / k; P.append(q)
        c.line(P, ww, col, a, (1, .5), taper=False)
        if dep: [go(P[g.integers(2, 6)], ang + s * g.uniform(.4, .9), l * .45, ww * .6, dep - 1) for s in (-1, 1) if g.random() < .7]
    for k in range(n): go(p, 2 * np.pi * (k + g.uniform(-.3, .3)) / n, r * g.uniform(.6, 1.15), w * g.uniform(.6, 1.1), 1)
    return c
def splash(c, p, r=90, n=60, seed=4, col=(214, 226, 236), up=1., a=.9, side=1.):
    """溅起来的水花。"""
    g = np.random.default_rng(seed); p = np.asarray(p, float); L = Image.new('L', (c.W * 2, c.H * 2), 0); d = ImageDraw.Draw(L)
    for k in range(n):
        a0 = g.uniform(-1, 1); v = np.array([a0 * side, -(1 - .55 * abs(a0)) * up]) * r * g.uniform(.35, 1.25); t = g.uniform(.35, 1.); q = p + v * t + np.array([0, .45 * r * t * t]); q0 = q - v * .10 * g.uniform(.4, 1.4); s = g.uniform(1.2, 4.2) * c.W / 1120
        d.line([tuple(q0 * 2), tuple(q * 2)], fill=int(255 * a * g.uniform(.4, 1)), width=max(1, int(s)))
    for k in range(3): e = r * (.55 + .28 * k); d.ellipse([(p[0] - e) * 2, (p[1] - e * .13) * 2, (p[0] + e) * 2, (p[1] + e * .13) * 2], outline=int(150 * a / (k + 1)), width=max(1, int(3 * c.W / 1120)))
    L = L.resize((c.W, c.H), Image.BOX); G = Image.new('RGBA', c.im.size, (*col, 0)); G.putalpha(L); c.im.alpha_composite(G); return c
def dust(c, p, rx=120, ry=40, a=.5, col=(190, 198, 206), seed=2, n=26):
    rx, ry, a = float(rx), float(ry), float(a)
    g = np.random.default_rng(seed); L = Image.new('L', (c.W // 2, c.H // 2), 0); p = np.asarray(p, float) / 2
    for k in range(n): q = p + g.normal(0, 1, 2) * [rx / 4, ry / 5] - [0, ry * .2]; s = g.uniform(.25, .7) * ry; M = Image.new('L', L.size, 0); ImageDraw.Draw(M).ellipse([q[0] - s, q[1] - s * .7, q[0] + s, q[1] + s * .7], fill=int(90 * a)); L = ImageChops.add(L, M)
    L = L.filter(ImageFilter.GaussianBlur(ry * .16)).resize(c.im.size, Image.BICUBIC); G = Image.new('RGBA', c.im.size, (*col, 0)); G.putalpha(L); c.im.alpha_composite(G); return c
def curtain(W, H, gy, gap=None, seed=3, front=None, a=.86, top=0., q=1.):
    """一整面水帘（RGBA）。gap = [(中心, 半宽, 从第几行开始断)]；front = 每一列落到第几行（还没落到底的时候）。"""
    g = np.random.default_rng(seed); x = np.arange(W)
    def noise(s): k = int(W / s) + 3; return np.interp(x / s, np.arange(k), g.random(k))
    A = np.zeros((H, W)); y = np.arange(H)[:, None]
    base = .50 * noise(26 * q) + .30 * noise(9 * q) + .20 * noise(3 * q)
    for k in range(4):
        n = noise((14, 6, 3, 2)[k] * q); ph = g.random(W) * 900; wob = .5 + .5 * np.sin((y * (.012, .02, .035, .05)[k] / q + ph[None] * .02 + n[None] * 9)); A += (.30, .26, .24, .20)[k] * n[None] ** 2 * (.45 + .55 * wob)
    A = (A * 1.15 + base[None] * .42); A = np.clip(A, 0, 1)
    al = np.clip(.34 + A * .8, 0, 1) * a; lum = 92 + 128 * np.clip(A * 1.25 - .1, 0, 1) ** 1.3
    if front is not None: al = al * np.clip((np.asarray(front)[None] - y) / (26 * q) + (g.random((1, W)) - .5) * 2.2, 0, 1)
    for cx, hw, y0 in gap or []:
        e = hw * (.62 + .22 * np.interp(np.arange(H), np.linspace(0, H, 14), g.random(14)) + .16 * np.interp(np.arange(H), np.linspace(0, H, 60), g.random(60)))[:, None]; cut = np.clip((np.abs(x[None] - cx - 6 * q * np.sin(y / (40 * q))) - e) / (10 * q), 0, 1); ty = np.clip((y - y0 + g.random((1, W)) * 60 * q) / (110 * q), 0, 1); al = al * (1 - ty * (1 - cut)); ed = np.exp(-((np.abs(x[None] - cx) - e) / (7 * q)) ** 2) * ty; lum = lum + 55 * ed; al = np.clip(al + ed * .28, 0, 1)
    al[y[:, 0] > gy] *= 0; I = np.stack([lum * .90, lum * .97, lum * 1.03, al * 255], -1); return Image.fromarray(np.clip(I, 0, 255).astype(np.uint8), 'RGBA')
