"""裁缝五招的分镜。python t_boards.py [lo] T1a T1b …（lo = 小图快看）"""
import sys, numpy as np
import rend; from rend import Shot, S, B; from comp import *; import tstage as T
LO = 'lo' in sys.argv; W, H, SP = (560, 350, 10) if LO else (1120, 700, 40); Q = W / 1120
def back(s, w='back', dim=.80):
    im = T.crop(w, s.cx, s.wm, s.W, s.H, s.gy)
    if w == 'back' and dim < 1: im = Image.merge('RGBA', [*[q.point(lambda v: int(v * dim)) for q in im.split()[:3]], im.getchannel('A')])
    return im
def shot(cx, wm, gy=.86, spp=None): return Shot(cx, wm, W, H, gy, spp or SP)
def fin(c, s, n, front='front', v=.42): c.lay(back(s, front)).vig(v).save(n)
def flat(r=2.): return np.array([[1, 0, 0]]) * r
def T1a():
    s = shot(.45, 7.); s.tailor('空抱', (-1.0, 0, 0)); s.hero('架', (2.35, 0, 0)); s.floor(); s.house(); s.out('T1a')
    c = Comp(back(s)); [c.line(ring(s.px, (-.9, 0), .9 + .35 * k, 1.05 + .35 * k, 200 - 30 * k, 470 + 10 * k), 2.6 * Q, a=.7 - .15 * k, fade=(0, 1)) for k in range(3)]; c.raw('T1a'); fin(c, s, 'T1a')
def T1b():
    P = (-.55, 0, 0); cx, wm = .45, 7.
    for k, y in enumerate((38, 76)): g = shot(cx, wm, spp=8); g.tailor('斜转', P, yaw=y); g.house(); g.out(f'T1b_{k}')
    s = shot(cx, wm); s.tailor('斜转', P); p = s.last.copy(); s.hero('架紧', (1.66, 0, 0)); s.floor(); s.house(); s.out('T1b')
    a, b = p[3], p[2]; r = (a[0] - b[0]) / 2; mx = (a[0] + b[0]) / 2; k_ = (a[2] - b[2]) / (a[0] - b[0]); z0 = (a[2] + b[2]) / 2
    def rg(f0, f1, a0, a1, dz=0.): t = np.radians(np.linspace(a0, a1, 90)); q = np.linspace(f0, f1, 90) * r; x = mx + q * np.cos(t); return s.px(np.stack([x, q * np.sin(t), z0 + (x - mx) * k_ + np.linspace(dz, 0, 90)], 1))
    c = Comp(back(s)); c.streak(rg(.8, 1., 20, 178, .12), 5, 18 * Q, 2.2 * Q, a=.5); c.ghost('T1b_1', .18, blur=2 * Q); c.ghost('T1b_0', .32, blur=1.2 * Q); c.raw('T1b')
    for k in range(3): c.line(rg(.50 + .16 * k, .62 + .16 * k, 185, 365), 2. * Q, a=.30 + .1 * k, fade=(.1, .8))
    c.streak(rg(.84, 1., 200, 358, .14), 7, 24 * Q, 2.8 * Q, a=.95); q = s.px([a[0] - .12, -.1, a[2] + .05]); c.spark(q, 64 * Q); c.star(q, 32 * Q); fin(c, s, 'T1b')
def T1c():
    s = shot(.7, 7.6); s.tailor('甩手', (-1.7, 0, 0)); p = s.last.copy(); s.blade((2.2, -.12, 1.16), (1, 0, -.03)); s.hero('低头', (2.35, 0, 0)); s.floor(); s.house(); s.out('T1c')
    c = Comp(back(s)); hand = p[6] + [.09, -.02, .02]; bl = np.array([1.76, -.12, 1.17]); u = np.linspace(0, 1, 50)[:, None]; th = hand + (bl - hand) * u; th[:, 2] += -.10 * np.sin(np.pi * u[:, 0]) + .05 * np.sin(5 * np.pi * u[:, 0]) * (1 - u[:, 0])
    c.raw('T1c'); c.line(s.px(th), 2.2 * Q, BLACK, .95, (1, 1), taper=False); c.line(s.px(th + [0, 0, .012]), 1. * Q, WHITE, .55, (.3, 1), taper=False); c.streak(s.px(np.stack([np.linspace(-.6, 1.9, 40), np.full(40, -.1), 1.44 - .24 * np.linspace(0, 1, 40)], 1)), 5, 24 * Q, 2.2 * Q, a=.7)
    a = np.radians(np.linspace(-20, 172, 60)); c.line(s.px(np.stack([2.6 + 1.7 * np.cos(a), 0 * a, 1.55 + 1.15 * np.sin(a)], 1)), 2.2 * Q, WHITE, .55, (1, .15), dash=9 * Q, taper=False); fin(c, s, 'T1c')
def T1d():
    s = shot(.75, 7.); s.tailor('背接', (-.9, 0, 0)); p = s.last.copy(); s.hero('背架', (2.6, 0, 0)); s.floor(); s.house(); s.out('T1d')
    c = Comp(back(s)); a = np.radians(np.linspace(40, 176, 70)); r = np.stack([1.75 + 1.55 * np.cos(a), .4 * np.sin(a), 1.98 + .95 * np.sin(a)], 1); r[:, 2] += np.linspace(-.35, 0, 70); c.streak(s.px(r)[:62], 5, 20 * Q, 2.2 * Q, a=.7, fade=(0, 1)); c.raw('T1d')
    c.spark(s.px(p[0] + [0, -.1, 0]), 34 * Q, 12, WHITE); c.line(ring(s.px, (-.9, 0), 1.5, 1.1, 0, 190), 2.6 * Q, a=.6); fin(c, s, 'T1d')
def T2a():
    s = shot(.2, 9.2, .88); s.tailor('引裙', (-.5, 0, 0)); g = [('B', (-3.0, .7, 3.15), .62, 20), ('D', (1.15, 1.0, 3.45), .8, -30), ('E', (-1.75, 1.9, 4.1), .9, 60)]
    for n, a, f, y in g: s.gown(n, a, flare=f, yaw=y, lag=(0, 0, .12), wave=a[0], size=1.02)
    s.hero('抬头', (3.1, 0, 0)); s.floor(); s.house(); s.out('T2a'); c = Comp(back(s))
    for n, a, f, y in g: q = s.px([a, [a[0], a[1], 9]]); c.line(q, 1.8 * Q, BLACK, .9, (1, 1), taper=False)
    for n, a, f, y in g: [c.line(s.px([[a[0] + d, a[1], a[2] + .25], [a[0] + d, a[1], a[2] + 1.7]]), 2. * Q, WHITE, .35, (1, 0)) for d in (-.42, -.18, .2, .45)]
    c.raw('T2a'); fin(c, s, 'T2a')
def T2b():
    s = shot(.2, 9.2, .88); xs = (-3.1, -1.15, 1.15, 3.35); s.tailor('转', (xs[1], .05, 0), blades='', cut=lambda q: q[:, 2] < .62)
    for k, (n, x) in enumerate(zip('CBDE', xs)): s.gown(n, (x, (0.1, 0, .35, 0.1)[k], 2.62), flare=(.92, .74, .95, .85)[k], yaw=40 + 70 * k, wave=k * 1.7, seed=k, size=1.04)
    s.hero('起手', (2.2, -.7, 0)); s.floor(); s.house(); s.out('T2b'); c = Comp(back(s))
    for x in xs: c.line(ring(s.px, (x, 0), 1.3, 1.5, 190, 520), 2.2 * Q, a=.55); c.line(s.px([[x, .1, 2.9], [x, .1, 9]]), 1.8 * Q, BLACK, .9, (1, 1), taper=False)
    c.raw('T2b'); e = s.px([xs[1] + .02, -.2, .22]); t = np.linspace(0, 2 * np.pi, 60); c.line(e + np.stack([np.cos(t) * 46, np.sin(t) * 40], 1) * Q, 2.6 * Q, GOLD, .95, (1, 1), 6 * Q, taper=False); fin(c, s, 'T2b')
def shreds(s, at, n=46, seed=2, r=1.2, v=(1.3, 0, .35)):
    g = np.random.default_rng(seed); V, F = [], []
    for k in range(n):
        o = np.asarray(at, float) + g.normal(0, 1, 3) * [.42, .3, .5] * r + np.asarray(v) * g.uniform(0, 1.); a, b = g.normal(0, 1, (2, 3)); a /= np.linalg.norm(a); b -= a * (a @ b); b /= np.linalg.norm(b); l, w = g.uniform(.07, .30), g.uniform(.02, .09); c_ = np.cross(a, b) * g.uniform(-.06, .06); i = len(V)
        V += [o - a * l - b * w * .3, o - b * w + c_, o + a * l, o + b * w + c_]; F += [[i, i + 1, i + 2], [i, i + 2, i + 3]]
    s.add('shred', V, F, s.mat('shred', col=(.62, .62, .63), rough=.9, spec=.1), smooth=False)
def T2c():
    s = shot(.55, 7.); s.tailor('破布', (-.75, -.25, 0)); p = s.last.copy(); s.gown('B', (-1.35, .25, 2.55), flare=.9, yaw=70, lag=(-.5, 0, .1), wave=1, size=1.04, cut=lambda q: ~((q[:, 0] > -1.25) & (np.abs(q[:, 2] - 1.35) < .62 + .12 * np.sin(q[:, 1] * 19 + q[:, 0] * 11)) & (q[:, 1] < .55))); shreds(s, (-.35, -.25, 1.5))
    s.hero('后跳', (2.75, 0, .12)); s.floor(); s.house(); s.out('T2c'); c = Comp(back(s)); c.line(s.px([[-1.35, .3, 2.75], [-1.35, .3, 9]]), 1.8 * Q, BLACK, .9, (1, 1), taper=False); c.raw('T2c')
    for k in (2, 3): c.streak(s.px(np.stack([np.linspace(p[k][0] - 2.0, p[k][0] - .1, 30), np.full(30, -.35), np.full(30, p[k][2])], 1)), 4, 18 * Q, 2. * Q, a=.6)
    fin(c, s, 'T2c')
def T3a():
    s = shot(.45, 7.2); P = (-1.2, 0, 0); s.tailor('旗', P); p = s.last.copy(); s.hero('低头', (1.35, -.1, 0)); s.floor(); s.house(); s.out('T3a'); c = Comp(back(s)); r, z = 2.9, 1.42
    c.streak(ring(s.px, P[:2], r * .97, r, 12, 200, (z, z + .2)), 6, 26 * Q, 2.4 * Q, a=.5); c.raw('T3a'); c.streak(ring(s.px, P[:2], r * .97, r, 185, 352, (z + .3, z + .02)), 7, 30 * Q, 2.8 * Q, a=.95)
    e = s.px([P[0], 0, 0]); [c.line(np.stack([e, e + np.array([np.cos(a) * l, np.sin(a) * l * .22]) * Q]), 2.6 * Q, BLACK, .9, (1, .4)) for a, l in ((.2, 60), (1.2, 40), (2.6, 66), (3.6, 44), (5.2, 50))]; fin(c, s, 'T3a')
def T3b():
    s = shot(.6, 8.4, .94); s.tailor('拆剪', (-.35, 0, .0)); p = s.last.copy(); s.hero('抬头', (2.5, 0, 0)); s.floor(); s.house(); s.out('T3b'); c = Comp(back(s))
    m = (p[0] + p[1]) / 2 + [0, 0, .05]; u = np.linspace(0, 1, 40)[:, None]; a = np.array([-1.0, 0, 1.2]); q = np.array([-.35, 0, 2.6]); P = a * (1 - u) ** 2 + 2 * u * (1 - u) * np.array([-1.2, 0, 2.5]) + q * u * u; c.streak(s.px(P), 6, 40 * Q, 2.4 * Q, a=.6); c.raw('T3b')
    for k in (2, 3): d = p[k] - p[k - 2]; t = np.linspace(0, 1, 30)[:, None]; w = np.array([-d[2], 0, d[0]]) * (1 if k == 2 else -1); c.streak(s.px(p[k] - w * .55 * (1 - t) ** 1.0 - d * .28 * (1 - t) ** 2), 5, 20 * Q, 2.2 * Q, a=.85)
    c.spark(s.px(m + [0, 0, .42]), 50 * Q, 20); fin(c, s, 'T3b')
def T3c():
    s = shot(.5, 7.); s.tailor('交剪', (-.75, 0, 0)); p = s.last.copy(); s.hero('架', (1.42, 0, 0)); s.floor(); s.house(); s.out('T3c'); c = Comp(back(s)); c.raw('T3c')
    for k, g in ((2, 1), (3, -1)): t = np.linspace(0, 1, 40)[:, None]; e = p[k]; b = e + np.array([-1.5, 0, 1.55 * g]); m = e + np.array([.25, 0, 1.0 * g]); c.streak(s.px(b * (1 - t) ** 2 + 2 * t * (1 - t) * m + e * t * t), 6, 30 * Q, 2.6 * Q, a=.95)
    x = (p[0] + (p[2] - p[0]) * .42 + p[1] + (p[3] - p[1]) * .42) / 2; A_, B_ = s.px(p[[0, 1]]), s.px(p[[2, 3]]); d0, d1 = B_[0] - A_[0], B_[1] - A_[1]; w = A_[1] - A_[0]; q = A_[0] + d0 * (w[0] * d1[1] - w[1] * d1[0]) / (d0[0] * d1[1] - d0[1] * d1[0]); c.spark(q, 66 * Q, 24, dirn=0, wide=240); c.star(q, 34 * Q); [c.line(s.px([[1.5 + d, 0, .02], [2.4 + d, 0, .02]]), 2.6 * Q, WHITE, .7, (1, .1)) for d in (0, .3)]; fin(c, s, 'T3c')
LAMP = (-4.6, -2.6, .25)
def lampon(c, s, k=.62):
    """裁衣台上那盏油灯，摆在打光的那个位置上。"""
    a = Image.open(T.D + 'k_table.png').convert('RGBA'); a = a.resize((int(a.width * k * Q), int(a.height * k * Q)), Image.LANCZOS); p = s.px(LAMP); c.im.alpha_composite(Image.new('RGBA', c.im.size)); x, y = int(p[0] - 252 * k * Q), int(p[1] - 42 * k * Q); L = Image.new('RGBA', c.im.size); L.paste(a, (x, y)); c.lay(L); return c
def cloth(s, y=1.5, x0=-9, x1=9, z1=7.2):
    x, z = np.meshgrid(np.linspace(x0, x1, 700), np.linspace(.03, z1, 60)); d = .055 * np.sin(x * 5.1 + .5 * np.sin(x * 1.7)) + .03 * np.sin(x * 11.3 + 1.) + .02 * np.sin(z * 1.1 + x * 2); V = np.stack([x, y + d * (.65 + .35 * (1 - z / z1)), z], -1).reshape(-1, 3); i = np.arange(59)[:, None] * 700 + np.arange(699); F = np.stack([i, i + 1, i + 701, i + 700], -1).reshape(-1, 4); s.add('cloth', V, F, s.mat('drape', col=(.80, .78, .74), rough=.95, spec=.05))
def wall(n, cx, wm, gy, cast):
    s = shot(cx, wm, gy, spp=max(SP // 2, 8)); cloth(s); cast(s); S.point(LAMP, 820, .035, (1., .72, .42)); S.world((.20, .26, .36), .10); s.out(n); return s
def shade(n, cx, wm, gy, cast, act):
    wall(n + '_w', cx, wm, gy, cast); s = shot(cx, wm, gy); act(s); s.floor(); S.point(LAMP, 420, .05, (1., .70, .40)); S.area((cx + 2, 6, 5), (cx, 0, 1.4), 200, 4., (.6, .75, 1.)); S.world((.20, .25, .34), .22); s.out(n)
    c = Comp(Image.new('RGBA', (W, H), (4, 5, 7, 255))); c.lay(back(s, 'k')); return s, c
HX, TX = .95, -2.05
def T4a():
    s, c = shade('T4a', -.6, 12.4, .86, lambda s: (s.tailor('行礼', (TX, 0, 0), cam=False, thin=.35), s.hero('望', (HX, 0, 0), cam=False, thin=.35)), lambda s: (s.tailor('行礼', (TX, 0, 0)), s.hero('望', (HX, 0, 0)))); c.raw('T4a_w').raw('T4a'); c.lay(back(s, 'kfront')); lampon(c, s); c.vig(.5).save('T4a')
def T4b():
    s, c = shade('T4b', .3, 10.4, .86, lambda s: (s.tailor('张剪', (HX - 1.95, 0, 0), cam=False, thin=.35), s.hero('望', (HX, 0, 0), cam=False, thin=.35)), lambda s: (s.tailor('行礼', (TX, 0, 0)), s.hero('望', (HX, 0, 0)))); c.raw('T4b_w').raw('T4b'); fin(c, s, 'T4b', 'kfront', .5)
def T4c():
    s, c = shade('T4c', .3, 10.4, .86, lambda s: (s.tailor('被架开', (HX - 2.2, 0, 0), cam=False, thin=.35), s.hero('架高', (HX, 0, 0), cam=False, thin=.35)), lambda s: (s.tailor('被架开', (TX - .1, 0, 0)), s.hero('架高', (HX, 0, 0)))); c.raw('T4c_w').raw('T4c'); q = s.px([HX - .75, -.3, 1.42]); c.spark(q, 80 * Q, 30, dirn=150, wide=220); c.star(q, 40 * Q); fin(c, s, 'T4c', 'kfront', .5)
def T5a():
    s = shot(.45, 6.4); s.tailor('搂', (-.35, 0, 0)); s.hero('被搂', (.13, .0, 0)); h = s.last.copy(); s.floor(); s.house(); s.out('T5a'); c = Comp(back(s)); c.line(s.px([h[2] + [0, 0, .02], [3.4, 0, 6.5]]), 2. * Q, BLACK, .95, (1, 1), taper=False); [c.line(ring(s.px, (.1, 0), 1.0 + .3 * k, 1.2 + .3 * k, 150 + 20 * k, 420), 2.4 * Q, a=.65 - .15 * k) for k in range(3)]; c.raw('T5a')
    c.streak(s.px(np.stack([np.linspace(-3.3, -1.5, 30), np.full(30, 0.), np.linspace(.28, .25, 30)], 1)), 5, 46 * Q, 2.4 * Q, a=.6); fin(c, s, 'T5a')
def T5b():
    s = shot(.6, 6.6); s.tailor('下腰', (-.55, 0, 0)); p = s.last.copy(); s.hero('下腰', (.42, .05, 0)); h = s.last.copy(); s.floor(); s.house(); s.out('T5b'); c = Comp(back(s)); c.raw('T5b'); c.line(s.px([h[2] + [0, 0, .04], [h[2][0] + .5, 0, 6.5]]), 2.6 * Q, BLACK, 1., (1, 1), taper=False); c.line(s.px([h[2] + [.012, 0, .04], [h[2][0] + .512, 0, 6.5]]), 1. * Q, GOLD, .7, (1, .2), 5 * Q, taper=False); fin(c, s, 'T5b'); print(np.round(p, 2).tolist(), np.round(h, 2).tolist())
def T5c():
    s = shot(.3, 7.4); s.tailor('空抱', (-1.5, 0, 0), mirror=True); s.hero('单膝', (2.0, 0, 0)); h = s.last.copy(); s.floor(); s.house(); s.out('T5c'); c = Comp(back(s)); [c.line(ring(s.px, (-1.5, 0), .9 + .35 * k, 1.05 + .35 * k, 330 - 20 * k, 60 - 20 * k), 2.6 * Q, a=.7 - .15 * k, fade=(0, 1)) for k in range(3)]; c.raw('T5c')
    t = np.linspace(0, 1, 60); q = np.stack([2.55 + .10 * np.sin(t * 9) * t, 0 * t, 5.5 - 3.0 * t], 1); c.line(s.px(q), 2.2 * Q, BLACK, .95, (1, 1), taper=False); c.line(s.px(h[2] + np.stack([.25 * t, 0 * t, .30 * np.sin(t * 2.6) - .25 * t], 1)), 2.2 * Q, BLACK, .95, (1, 1), taper=False); [c.line(s.px([[2.59, 0, 2.52], [2.59 + d, 0, 2.38]]), 1.4 * Q, BLACK, .9, (1, .3)) for d in (-.06, 0, .05)]; fin(c, s, 'T5c')
if __name__ == '__main__':
    import time
    for n in [a for a in sys.argv[1:] if a != 'lo']: t = time.time(); globals()[n](); print(n, round(time.time() - t, 1), flush=True)
