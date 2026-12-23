"""会动的样片：满壳的自己「劈海」。python anim_xhai.py him|hero|pose [步长 起 止]|clip 起 止 [步长]
和你一样的三连：横着一刀（高的一弯，蹲）→ 反手贴水一刀（低的一弯，跳）→ 跳起来劈到底（竖的一弯，把海劈开，让半步）→ 他从道里冲过来 → 架住，水在他身后合上 → 两个人摆回一模一样的架势。"""
import os, sys, time, math, numpy as np, where
B = where.OUT; E = dict; FPS, DUR = 24, 3.6; NF = int(round(DUR * FPS)); TK = 210; T_HIT = 116; FRZ = 5.
H1, H2, H3 = 16, 36, 70; XB, XH = -4.62, 3.40
def tick(i):
    """第 i 张画面是第几格（每秒 60）；架住那一下顿 FRZ 格。"""
    t = i * 60 / FPS; return t if t < T_HIT + 1 else max(T_HIT + 1, t - FRZ)
def him():
    os.environ.setdefault('TAPER_ANIM', where.ANIM); os.environ.setdefault('HB_RIG', where.DATA + 'hidden/绑骨.npz'); os.environ.setdefault('HB_PACK', where.DATA + 'hidden')
    sys.path[:0] = [where.HIDDEN, where.ANIM]
    import stage as HS; HS.join(); from score import wheel, plane
    s = HS.HiddenStage('劈海', TK); k = s.k; t0 = time.time()
    # 起手：和你一模一样
    k(0, yaw=-48, lean=6, roll=0, flip=0, look=(0, 0, 1), neck=0, pel=(-.10, 0, .74), tor=(2, 4, -30), A=((-.06, -.24, .16), plane(-40, 6), -172), two=1.)
    k(6, yaw=-60, lean=11, pel=(-.17, 0, .69), tor=(4, 7, -40), A=((-.16, -.26, .20), plane(-32, 8), -188), two=.8)
    k(11, yaw=-8, lean=14, pel=(.10, 0, .69), tor=(6, 2, -40), A=((-.06, -.30, .24), plane(-16, 6), -176), two=.2)
    # 一：横着一刀，齐头高
    k(H1, yaw=30, lean=18, pel=(.32, 0, .70), tor=(8, -2, 14), A=((.50, -.04, .20), plane(-3, 4), ('v', -6, 32.)), two=0.)
    k(20, yaw=42, lean=17, pel=(.38, 0, .70), tor=(8, -4, 30), A=((.32, .26, .14), plane(3, 2), 84)); k(26, yaw=48, lean=20, pel=(.42, 0, .64), tor=(14, -4, 34), A=((.12, .32, -.02), plane(10, 2), 130))
    # 二：沉下去，反手贴着水面扫回来
    k(31, yaw=22, lean=30, pel=(.62, 0, .55), tor=(20, 0, 38), A=((.16, .32, -.32), plane(5, 0), 126))
    k(H2, yaw=-16, lean=32, pel=(.86, 0, .51), tor=(18, 0, -10), A=((.52, .02, -.42), plane(0, 0), ('v', 4, -32.)))
    k(40, yaw=-38, lean=26, pel=(.92, 0, .53), tor=(16, 2, -32), A=((.24, -.34, -.34), plane(-3, 0), -92)); k(46, yaw=-42, lean=20, pel=(.92, 0, .56), tor=(16, 4, -34), A=((.02, -.36, -.12), plane(-16, 10), -156), two=.4)
    # 三：蹬起来，两手举过头，落地劈到底
    k(50, yaw=-36, lean=12, pel=(.98, 0, .72), tor=(4, 4, -26), A=((-.02, -.28, .20), wheel(14), 170), two=1.)
    k(56, yaw=-28, lean=-8, pel=(1.18, 0, 1.12), tor=(-12, 2, -18), A=((.08, -.16, .46), wheel(8), 144), legR=(28, 8, 74, 40), legL=(-14, 8, 66, 40)); k(62, yaw=-20, lean=-10, pel=(1.42, 0, 1.12), tor=(-16, 0, -14), A=((.08, -.10, .50), wheel(4), 146), legR=(52, 8, 60, 20), legL=(-26, 8, 58, 40))
    k(66, yaw=4, lean=18, pel=(1.56, 0, .84), tor=(4, 0, -8), A=((.26, -.06, .44), wheel(4), 112)); k(H3, yaw=14, lean=38, pel=(1.64, 0, .58), tor=(24, 0, 4), A=((.56, -.02, -.10), wheel(4), ('v', -14, -30.)), two=1.)
    k(74, yaw=16, lean=43, pel=(1.68, 0, .50), tor=(26, 0, 6), A=((.46, 0, -.34), wheel(4), -30)); k(79, yaw=0, lean=38, pel=(1.68, 0, .50), tor=(24, 0, -8), A=((.38, -.14, -.34), plane(-16, 30), -48), two=.6)
    k(85, yaw=-34, lean=38, pel=(1.76, 0, .52), tor=(20, 2, -32), look=(0, 12, 1), A=((-.06, -.34, -.22), plane(-6, 24), -150), two=0.)
    # 从劈开的道里冲过来：人压得很低，刀拖在身后
    k(92, yaw=-20, lean=50, pel=(2.20, 0, .60), tor=(16, 0, -30), look=(0, 14, 1), A=((-.14, -.34, -.20), plane(-4, 20), -166)); k(100, yaw=-24, lean=52, pel=(3.04, 0, .57), tor=(16, 0, -28), A=((-.14, -.34, -.18), plane(-4, 20), -168)); k(107, yaw=-34, lean=48, pel=(3.88, 0, .58), tor=(16, 2, -36), A=((-.14, -.34, -.12), plane(-8, 16), -172))
    k(111, yaw=-6, lean=36, pel=(4.38, 0, .60), tor=(12, 0, -40), A=((-.02, -.36, -.04), plane(-12, 10), -160))
    # 四：借着冲劲抡过来
    k(T_HIT, yaw=34, lean=28, pel=(4.80, 0, .62), tor=(10, -2, 12), look=(0, 4, 1), A=((.54, -.04, .15), plane(5, 4), ('v', -8, 24.)), two=0.)
    k(119, yaw=36, lean=30, pel=(4.88, 0, .60), tor=(12, -2, 14), A=((.52, -.02, .13), plane(7, 4), -4), two=.5); k(131, yaw=34, lean=32, pel=(5.10, 0, .60), tor=(12, -2, 12), A=((.50, -.02, .15), plane(9, 4), -5), two=1.)
    # 被推开，退一大步，摆回一开始那个架势
    k(137, yaw=10, lean=4, pel=(4.86, 0, .72), tor=(-6, 2, -8), A=((.30, -.14, .30), wheel(12), 62), two=.6); k(144, yaw=-30, lean=-6, pel=(4.46, 0, .76), tor=(-4, 4, -26), A=((.06, -.24, .34), wheel(16), 122), two=.8)
    k(154, yaw=-50, lean=8, pel=(4.18, 0, .70), tor=(4, 4, -32), A=((-.06, -.25, .16), wheel(18), 144), two=1.); k(170, yaw=-48, lean=6, pel=(4.16, 0, .74), tor=(2, 4, -30), look=(0, 0, 1), A=((-.06, -.24, .16), wheel(18), 140), two=1.); k(TK - 1, yaw=-48, lean=6.5, pel=(4.16, 0, .735), tor=(3, 4, -30), A=((-.06, -.24, .155), wheel(18), 140))
    R, L = s.foot('R', -.36, -.14, -40), s.foot('L', .22, .12, -4)
    R.plant(7).step(14.5, .62, -.12, -4, lift=.07).plant(50).air(67.5, 2.02, -.12, -4).plant(90).step(99.5, 3.46, -.12, 0, lift=.13).plant(104).step(114.5, 5.44, -.12, -4, lift=.12).plant(118).slide(131, 5.68).plant(136).step(151, 3.82, -.14, -40, lift=.14).plant(TK)
    L.plant(23).step(33, 1.24, .13, 16, lift=.07).plant(51).air(68.5, 1.20, .14, 30).plant(83).step(92.5, 2.66, .12, 0, lift=.13).plant(97).step(107, 4.28, .13, 18, lift=.13).plant(118).slide(131, 4.52).plant(150).step(160, 4.40, .12, -4, lift=.05).plant(TK)
    s.fly(50, 67.5, .46, 2.3); s.breath(172, TK - 1); m = s.m; F = m.build(); print('build', round(time.time() - t0, 1), len(F), 'kleg', round(s.kleg, 3), flush=True); r = s.r; i = r.i; V, S, W, P = [], [], [], []; o = np.array([XB, 0, 0], 'f4')
    pt = lambda st: np.array([st['G'], st['wrist']['R'], st['wrist']['L'], st['G'] + st['d'] * r.blade_tip, st['head'][i['head']], st['head'][i['hips']], st['head'][i['chest']]], 'f4') + o
    for f in range(NF): st = F[min(int(round(tick(f))), len(F) - 1)]; a, b = r.skin(st); V.append(a.astype('f4') + o); S.append(b.astype('f4') + o); W.append(r.ring(st).astype('f4') + o); P.append(pt(st))
    np.savez(B + 'pose/xhai_him.npz', V=np.array(V), S=np.array(S), W=np.array(W), P=np.array(P), PT=np.array([pt(st) for st in F]), H=np.array([st['head'] for st in F], 'f4') + o, R=np.array([st['Rw'] for st in F], 'f4')); print(len(V), V[0].shape, round(time.time() - t0, 1), 's')
def hero():
    from anim_hero import hero_clip
    foot = {'R': (-.36, -.14, -40, [('plant', 30), ('step', 37, -.44, -.18, -46, E(lift=.04)), ('plant', 51), ('air', 76, -.44, -.16), ('plant', 80), ('step', 88, -.40, -.66, -50, E(lift=.08)), ('plant', 98), ('step', 108, .06, -.05, -40, E(lift=.09)), ('plant', T_HIT), ('slide', 131, -.44), ('plant', 139), ('step', 150, -.40, -.04, -40, E(lift=.05)), ('plant', TK + 40)]),
            'L': (.22, .12, -4, [('plant', 31), ('step', 38, .32, .14, -6, E(lift=.05)), ('plant', 52), ('air', 77, .22, .12), ('plant', 79), ('step', 85, .20, -.40, -20, E(lift=.08)), ('plant', 101), ('step', 113, .76, .22, -4, E(lift=.09)), ('plant', T_HIT), ('slide', 131, .28), ('plant', 146), ('step', 157, .18, .22, -4, E(lift=.05)), ('plant', TK + 40)])}
    K = [(0, '起手', 0, 0, {}), (24, '起手', 0, 0, {}), (31, '起手', 0, 0, E(z=.62, lean=24)), (37, '低头', 0, 0, {}), (45, '低头', 0, 0, {}), (51, '低头', .02, 0, E(z=.50, lean=40, torso=(18, 0, -10))),
         (57, '空落', .02, 0, E(z=1.36)), (63, '空落', .0, 0, E(z=1.80)), (69, '空落', -.02, 0, E(z=1.46, legR=(10, 10, 46, 30), legL=(44, 8, 62, 30))), (77, '架', -.02, -.02, E(z=.60, lean=26, th=70)), (82, '架', -.02, -.18, E(z=.64, th=64)),
         (88, '架', -.06, -.54, E(yaw=-72, roll=10, lean=8, z=.72, th=74)), (97, '架', -.08, -.50, E(yaw=-64, z=.70, th=66)), (107, '架', .28, -.14, E(z=.70)), (T_HIT, '架', .54, .08, E(z=.64)), (T_HIT + 5, '架紧', .42, .08, E(pel=(-.16, 0, .60))), (131, '架紧', .20, .08, {}),
         (137, '架高', .10, .08, E(z=.72, lean=14, th=30)), (150, '起手', -.04, .09, E(z=.72)), (166, '起手', -.04, .09, {}), (TK - 1, '起手', -.04, .09, E(z=.735))]
    o = hero_clip('劈海', TK, foot, K, [tick(i) for i in range(NF)]); mv = lambda V: V * np.array([-1, 1, 1], 'f4') + np.array([XH, 0, 0], 'f4'); np.savez(B + 'pose/xhai_hero.npz', V=np.array([mv(a[0]) for a in o]), S=np.array([mv(a[1]) for a in o]), P=np.array([mv(a[2]) for a in o])); print(len(o))
def reach():
    """架住那一下，两把刀在画面里交在哪。"""
    a, b = np.load(B + 'pose/xhai_him.npz')['P'], np.load(B + 'pose/xhai_hero.npz')['P']
    for i in range(NF):
        t = tick(i)
        if T_HIT - 5 < t < 136: p, q = a[i], b[i]; d0, d1 = p[3] - p[0], q[3] - q[0]; A = np.array([[d0[0], -d1[0]], [d0[2], -d1[2]]]); u = np.linalg.solve(A, (q[0] - p[0])[[0, 2]]); print(i, round(t, 1), '他的刀', u[0].round(2), '你的刀', u[1].round(2), '交点', (p[0] + d0 * u[0]).round(2), '前后差', round(float((p[0] + d0 * u[0] - q[0] - d1 * u[1])[1]), 2), '胯', p[5][0].round(2), q[5][0].round(2))
if __name__ == '__main__' and sys.argv[1] == 'him': him()
if __name__ == '__main__' and sys.argv[1] == 'hero': hero()
if __name__ == '__main__' and sys.argv[1] == 'reach': reach()
if __name__ == '__main__' and sys.argv[1] == 'pose':
    from flat import view, sheet; h, g = np.load(B + 'pose/xhai_him.npz'), np.load(B + 'pose/xhai_hero.npz'); hr, d = dict(np.load(B + 'pose/hero.npz')), dict(np.load(B + 'pose/hidden.npz')); ims = []; a = [int(q) for q in sys.argv[2:]] + [3, 0, NF][len(sys.argv) - 2:]; P = list(d['pieces']); col = np.repeat(np.array([.20 if q in ('黑影身子', '战裤') else .74 for q in P])[d['I']][:, None], 3, 1)
    for i in range(a[1], a[2], a[0]): ims.append(view([(h['V'][i], d['T'], col), (h['S'][i], d['ST'], np.array([[.95, .85, .5]])), (h['W'][i], d['RT'], np.array([[.3, .3, .36]])), (g['V'][i], hr['T'], np.array([[.2, .2, .2]])), (g['S'][i], hr['ST'], np.array([[.9, .9, .9]]))], 460, 170, 44, -5.2, -.25, note=f'{i} {tick(i):.0f}'))
    print(sheet(ims, 4, B + 'pose/xhai.jpg'))

sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0., 1.))
V3, X3 = .24, -1.0      # 竖的那弯：每格走多少米、从哪开始
def sea(c, s, y, hf, T, lean=.3, seed=1, a=1., curls=7, tw=1., foam=0., lum=(1., 1.), refl=.25, warm=.35, flow=2.2, ext=(-6.5, 7.), ox=0.):
    """会动的水墙：画法照 hid_rend.swell，花纹跟着时间 T（秒）往上翻，浪头慢慢卷；hf(x 数组) = 每处多高（米）。"""
    from scipy.ndimage import map_coordinates; from PIL import Image, ImageFilter
    W, H = c.im.size; g = np.random.default_rng(seed); O = s.px([[0, y, 0], [1, y, 0], [0, y, 1]]); u0, v0 = O[0]; k = O[1][0] - u0; kz = v0 - O[2][1]; gr, gr2 = g.random((64, 64)), g.random((64, 64)); R = g.random((curls, 5)); X0 = (np.arange(W) - u0) / k; hx = np.asarray(hf(X0), float); X0 = X0 - ox      # ox：浪往前走，花纹和浪头跟着走
    if hx.max() < .06: return c
    top = int(max(0, v0 - (hx.max() * 1.75 + .5) * kz)); X, Z = np.meshgrid(X0, (v0 - np.arange(top, int(np.ceil(v0)))) / kz); X, Z = X.astype('f4'), Z.astype('f4'); hm = max(hx.max(), .5); hx = hx.astype('f4')
    nz = lambda G, x, z, o=1: map_coordinates(G.astype('f4'), [np.asarray(z, 'f4') % 64, np.asarray(x, 'f4') % 64], order=o, mode='grid-wrap'); fb = lambda G, x, z: .55 * nz(G, x, z) + .28 * nz(G, 2.1 * x + 7, 2.1 * z + 3) + .17 * nz(G, 4.3 * x + 1, 4.3 * z + 9); ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1)); Xs, Zs = X.copy(), Z.copy()
    for q in R:
        cx = ext[0] + (ext[1] - ext[0]) * q[0]; ch = float(np.interp(cx, X0, hx, left=0, right=0))
        if ch < .3: continue
        r0 = ch * (.16 + .14 * q[1]); cz = ch * (.74 + .24 * q[2]); dx, dz = Xs - cx, Zs - cz; an = tw * (1.2 + .9 * q[3] + .40 * (T - 1.3)) * np.sign(lean) * np.exp(-(dx * dx + dz * dz) / r0 ** 2); co, si = np.cos(an), np.sin(an); Xs, Zs = cx + co * dx - si * dz, cz + si * dx + co * dz
    Xs = Xs - lean * np.clip(Zs, 0, None) ** 1.5 / hm ** .5; hh = np.interp(Xs, X0, hx).astype('f4'); hh = hh * (.62 + .55 * nz(gr, Xs * .55 - .30 * T, Xs * 0 + 5.5) + .34 * nz(gr, Xs * 1.5 + .5 * T, Xs * 0 + 11.5) + .20 * nz(gr, Xs * 4.2 + .6 * Zs - T, Xs * 0 + 23.5)); v = Zs / np.maximum(hh, 1e-3)
    tx = fb(gr2, X * 2.6, Z * 2.6 - flow * 1.1 * T); st = fb(gr, Xs * 5.5 + .5 * tx, Zs * .55 + 30 - flow * .5 * T); fi = fb(gr2, Xs * 15 + tx, Zs * 1.6 + 40 - flow * 1.4 * T); dens = ss(1.02, .84, v + .34 * (tx - .5) + .22 * (fi - .5)) * ss(.03, .12, hh)
    fo = ss(.60, .98, v + .55 * (tx - .5) + .30 * (fi - .5)); rib = ss(.52, .80, st * .7 + fi * .3 + .10 * v); bas = ss(.16, .0, Z / max(hx.max(), .3) + .10 * (tx - .5)); f = np.clip(fo * (.55 + .6 * fi) + .62 * rib * (.35 + .65 * v.clip(0, 1)) + .75 * bas + foam * (.45 + .7 * fi), 0, 1)
    deep, mid, fm = np.array([58, 62, 68.]), np.array([128, 130, 132.]), np.array([238, 236, 230.]); b = ss(.25, .75, st)[..., None]; I = deep * (1 - b) + mid * b; I = I * (1 - f[..., None]) + fm * f[..., None]; sh = (.86 + .28 * ss(.0, 1., v))[..., None]; wm = warm * np.clip((X - X0[0]) / (X0[-1] - X0[0]), 0, 1)[..., None] * ss(.2, 1., v)[..., None]; I = I * sh * (lum[0] + (lum[1] - lum[0]) * ss(.25, .75, (X - X0[0]) / (X0[-1] - X0[0])))[..., None] * (1 - wm * np.array([0., .10, .28])) + wm * np.array([26, 16, 0.])
    ft = Z - .16 * (fb(gr, X * 1.7, X * 0 + 50) - .3) * min(hx.max(), 1.5); al = np.clip(dens * (.70 + .34 * f), 0, 1) * ss(-.02, .10 * min(hx.max(), 1.5) + .02, ft + .05 * (fi - .5)) * 255 * a; im = Image.fromarray(np.clip(np.dstack([I, al]), 0, 255).astype('u1'), 'RGBA'); full = Image.new('RGBA', (W, H), (0, 0, 0, 0)); full.paste(im, (0, top))
    if refl:
        r = full.crop((0, 0, W, min(H, int(np.ceil(v0))))).transpose(Image.FLIP_TOP_BOTTOM); z = Image.new('RGBA', (W, H), (0, 0, 0, 0)); z.paste(r, (0, r.height)); w = refl * np.clip(1 - (np.arange(H) - r.height) / (H * .30), 0, 1) * np.clip((np.arange(H) - r.height) / (H * .02), 0, 1); m = Image.fromarray((np.asarray(z.getchannel('A')) * w[:, None]).astype('u1')); z.putalpha(m); c.lay(z.filter(ImageFilter.GaussianBlur(2.2 * W / 1120)))
    hz = full.getchannel('A').resize((W // 4, H // 4), Image.BOX).filter(ImageFilter.GaussianBlur(9 * W / 1120 / 4)).resize((W, H), Image.BICUBIC); m = Image.new('RGBA', (W, H), (206, 206, 202, 0)); m.putalpha(hz.point(lambda q: int(q * .30))); c.lay(m, a); c.lay(full)
    fl = np.exp(-((np.arange(H)[:, None] - v0 + 5 * W / 1120 * np.sin(np.arange(W)[None] / 37. * 1120 / W + seed + 3 * T)) / (5.5 * W / 1120)) ** 2) * np.clip(hx / .4, 0, 1)[None] * (.35 + .65 * ss(.35, .7, nz(gr2, X0 * 5, X0 * 0 + 3.3 + T)))[None]; m = Image.new('RGBA', (W, H), (236, 234, 228, 0)); m.putalpha(Image.fromarray(np.clip(fl * 170 * a, 0, 255).astype('u1'))); return c.lay(m)
def parted(PT):
    """海什么时候在 x 这儿劈开、什么时候合上；每一处多高。"""
    j = np.arange(80, 119); xb = np.maximum.accumulate(PT[j, 5, 0]) + np.arange(len(j)) * 1e-5; tp = lambda x: 70 + np.where(x > X3, (x - X3) / V3, (X3 - x) * 9.); tb = lambda x: np.interp(x, xb, j); tc = lambda x: np.where(x < xb[-1], tb(x) + 8, 122 + (x - xb[-1]) * 4.)
    H0 = lambda x: 3.0 * np.clip((x + 4.0) / 1.8, 0, 1) ** .8 * (1 - .16 * np.clip((x - 1.) / 4., 0, 1)); up = lambda u: sm(0, 13, u) * (1 + .16 * np.exp(-((u - 13) / 6.) ** 2)) * (1 - .10 * np.clip(u / 60, 0, 1))
    wall = lambda t: (lambda x: H0(x) * up(t - tp(x)) * (1 - sm(0, 13, t - tc(x)))); pulse = lambda u: np.where(u < 0, 0, np.where(u < 7, sm(0, 7, u), np.clip(1 - ((u - 7) / 21.) ** 1.6, 0, 1)))
    # 合上的水堆成一道浪，从身后追着他；架住以后塌下来，贴着两个人的脚漫过去
    jj = np.arange(len(PT)); px = lambda t: float(np.interp(t, jj, PT[:, 5, 0])); fr = lambda t: px(min(t, 124)) - 2.9 + 1.75 * float(sm(94, 118, t)) + .55 * float(sm(118, 130, t)); A = lambda t: 3.9 * float(sm(89, 119, t)) * (1 - float(sm(125, 152, t)))
    back = lambda t: (lambda x: A(t) * np.clip((fr(t) - x) / 3.1, 0, 1) ** .72); near = lambda t: (lambda x: .52 * A(t) * np.clip((fr(t) - 1.5 - x) / 2.4, 0, 1) ** .85); wash = lambda t: (lambda x: .34 * float(sm(124, 136, t)) * (1 - float(sm(150, 186, t))) * np.clip((fr(t) + .165 * max(t - 126, 0) - x) / 1.2, 0, 1) ** .6)
    return tp, tc, wall, fr, A, back, near, wash
def spray(PT, tp, tc, fr, A):
    """所有水珠：[x, y, z, vx, vy, vz, 第几格出来, 大小]，照抛物线落。"""
    g = np.random.default_rng(11); L = []
    def em(n, x, t, vx, vz, y=(-.3, .3), sx=.06, r=(.45, 2.6), z=0., st=1.5): L.append(np.stack([x + g.normal(0, sx, n), g.uniform(*y, n), np.full(n, z) + g.uniform(0, .05 + .5 * (z > 0), n), g.uniform(*vx, n), g.normal(0, .5, n), g.uniform(*vz, n) * g.uniform(.6, 1, n), t + g.uniform(0, st, n), r[0] + (r[1] - r[0]) * g.random(n) ** 2.6], 1))
    for t in range(37, 66): em(6, -3.05 + .26 * (t - 36), t, (1., 4.), (.8, 2.8))
    for t in range(70, 101): em(26, X3 + V3 * (t - 70), t, (-1.2, 2.4), (2.4, 7.6), (-.5, .5), .1)
    for x in np.arange(-2.6, 1.0, .07): em(11, x, float(tc(np.array(x))) + 4, (-.4, 2.6), (2., 6.4), (-.5, .5), .08, st=4.)
    for x in np.arange(-2.4, 4.6, .16): em(5, x, float(tp(np.array(x))) + 9, (.2, 2.), (.6, 3.2), (1.6, 2.2), .1, z=2.0, st=9.)
    for t in range(100, 134, 2): em(16, fr(t) - .9, t, (1.5, 5.), (.4, 3.6), (.4, 1.4), .55, z=.62 * A(t), st=2.)
    em(420, fr(126) - .2, 125, (-2.4, 3.2), (3., 8.6), (-.2, 1.2), .5, (.5, 3.4), st=6.); em(60, -1.1, 70, (.5, 4.5), (1.2, 4.6), sx=.15); em(26, 3.4, 77, (-2.2, 2.2), (1., 3.2), sx=.15)
    for t, x in ((93, 2.66), (100, 3.46), (107, 4.28), (115, 5.44)): em(24, XB + 1.328 * x, t, (-1.2, 3.2), (1., 3.8), sx=.08)
    em(70, 2.5, T_HIT, (-3.4, 3.4), (.8, 3.6), sx=.5); return np.concatenate(L)
def clip(i0, i1, step=1):
    sys.path.insert(0, where.HERE); import rend; from rend import HERO, lin; import hid_rend as HR; from comp import Comp, ring, dust, WHITE; from anim_tlijian import shaken; from PIL import Image, ImageDraw
    W, H, SP, Q = 896, 560, 8, .8; h, g = np.load(B + 'pose/xhai_him.npz'), np.load(B + 'pose/xhai_hero.npz'); HV, HS_, HW, PT, BH, BR = (h[k] for k in ('V', 'S', 'W', 'PT', 'H', 'R')); GV, GS, GP = g['V'], g['S'], g['P']; d, hd = rend.npz('hidden'), rend.npz('hero'); ids = sorted(HERO); os.makedirs(B + 'film', exist_ok=True); tp, tc, wall, fr, A, back, near, wash = parted(PT); DR = spray(PT, tp, tc, fr, A)
    hit = np.array([2.72, -.3, 1.05]); a, b = h['P'], GP; k = min(range(NF), key=lambda i: abs(tick(i) - T_HIT - 1)); d0, d1 = a[k][3] - a[k][0], b[k][3] - b[k][0]; u = np.linalg.solve(np.array([[d0[0], -d1[0]], [d0[2], -d1[2]]]), (b[k][0] - a[k][0])[[0, 2]]); hit = a[k][0] + d0 * u[0]; hit[1] = min(a[k][3][1], b[k][3][1]) - .3
    for i in range(i0, i1, step):
        t0 = time.time(); t, rt = tick(i), i * 60 / FPS; J = int(min(round(t), len(PT) - 1)); cx = -.55 + 1.9 * sm(74, 118, t) + .15 * sm(118, 200, t); wm = 11.6 - 2.2 * sm(72, 118, t) - .4 * sm(118, 205, t); s = HR.Shore(float(cx), float(wm), W, H, .83, SP); n = f'xhai_{i:03d}'; d['f_V'], d['f_S'], d['f_W'], d['f_p'] = HV[i], HS_[i], HW[i], h['P'][i]; k = np.maximum(np.arange(J - 150, J + 1), 0); s.hid('f', (0, 0, 0), hist=(BH[k], BR[k]), t=rt / 60)
        ms = [s.mat(f'h{k}', col=lin(HERO[k]), rough=.3 if k in (11, 12) else .8, metal=.7 if k in (11, 12) else 0., spec=.5 if k in (11, 12) else .25) for k in ids]
        for V, T, I in ((GV[i], hd['T'], hd['I']), (GS[i], hd['ST'], hd['SI'])): s.add('h', V, T, None, None, True, mi=np.searchsorted(ids, I), mats=ms, smooth=len(T) > 1000)
        s.floor(y0=-3.2, y1=9.); s.lit(); s.out(n); c = Comp(s.plate(.15)); T = rt / 60; pel = PT[J, 5]
        sea(c, s, 2.1, wall(t), T, .36, 3, curls=9, lum=(.74, 1.02)); sea(c, s, 1.2, back(t), T, .60, 23, curls=5, foam=.05, lum=(.86, .94), flow=3., tw=.75, ext=(-3.6, -.2), ox=fr(t)); sea(c, s, .45, wash(t), T, .5, 31, curls=0, foam=.35, refl=.15, ox=.8 * fr(t))
        def moon(p, R, face, wide, th, sq, a, seed, **k): HR.moon(c, s.px(p), float(R * s.ppm), face, wide, th, sq, float(a), seed, **k)
        def wave(tt, x0, v, z, R, sq, seed, big, wide=102, th=.24, face=0):      # 一弯剑气：从刃上长出来，匀速飞出去
            q = t - tt
            if q < -.5 or x0 + v * q > cx + wm / 2 + 1.: return
            e = float(sm(-1.5, 5, q)); rr = R * (.45 + .55 * e); moon([x0 + v * q - rr, 0, z], rr, face, wide, th, sq, min(1., .35 + .65 * e), seed, big=big)
        def wake(tt, x0, v, a, y=0.):      # 水面上被带开的一道
            q = t - tt
            if q <= 0: return
            x1 = min(x0 + v * q, 8.); f = a * float(np.clip(1 - (q - 14) / 34., 0, 1))
            for o, w, r in ((-.22, 1.5, 1), (.0, 2.2, 2), (.24, 1.3, 3)): X = np.linspace(max(x0, x1 - 4.2), x1, 60); X = np.stack([X, y + o * (.25 + np.linspace(1, 0, 60)) + .05 * np.sin(X * 7.3 * r) * np.sin(X * 3.1 + r), np.full(60, .01)], 1); [c.line(s.px(X[k:k + 9]), w * Q, (240, 242, 246), f * (.35 + .65 * k / 51) * (.5 + .5 * ((k * r) % 3 > 0)), (1, 1)) for k in range(0, 52, 6)]
        wake(H1, -2.75, .255, .45); wake(H2, -3.05, .26, .62)
        wave(H1, -2.75, .255, 1.56, 1.75, .27, 3, .62); wave(H2, -3.05, .26, .46, 1.5, .24, 5, .55); wave(H3, X3, V3, 1.9, 2.25, 1., 9, .62, wide=100)
        for tt, x, y, r in ((14, -3.8, -.1, .8), (33, -3.0, .1, .7), (69, -1.95, -.1, 1.2), (77, 3.6, 0, 1.), (88, 3.7, -.5, .7), (93, -1.09, .1, .8), (100, -.02, -.1, .8), (107, 1.06, .1, .8), (115, 2.6, -.1, 1.3), (116, 3.0, 0, 1.4), (151, .45, -.1, .9), (160, 1.2, .1, .6)):
            q = (t - tt) / 60
            if 0 < q < .95:
                for m in range(3): e = r * (.22 + 1.5 * q) * (.5 + .4 * m); c.line(ring(s.px, (x, y), e, e, 0, 360, 0., 60), 1.6 * Q, WHITE, .62 * (1 - q / .95) / (1 + .7 * m), (1, .6), taper=False)
        if 88 < t < 124:      # 冲过来带起的风
            gg = np.random.default_rng(5); f = float(sm(88, 97, t) * (1 - sm(114, 124, t)))
            for k in range(9): z = gg.uniform(.6, 1.6); L = gg.uniform(.9, 2.4); x1 = pel[0] - gg.uniform(.1, 1.); c.line(s.px([[x1 - L, .2, z], [x1, .2, z]]), gg.uniform(1.3, 2.6) * Q, WHITE, .42 * f, (0, 1))
        q = (t - 124) / 60
        if 0 <= q < .7: dust(c, s.px([fr(t) - .3, .6, .3 + .5 * q]), 200 * Q * (1 + 1.2 * q), 60 * Q * (1 + q), .34 * (1 - q / .7) * min(1, .3 + q * 8), col=(214, 210, 202), seed=3)      # 合上时腾起来的水汽，在人后面
        HR.flipw(c, n, s.gy, .38); c.raw(n)
        def trail(P, n0, spread, w, a, m=5):
            P = P[max(0, J - n0):J + 1]
            if len(P) < 4 or np.linalg.norm(np.diff(P, axis=0), axis=1)[-3:].mean() < .05: return
            u = np.linspace(0, len(P) - 1, 6 * len(P)); P = np.stack([np.interp(u, np.arange(len(P)), P[:, j]) for j in range(3)], 1); K = np.ones(9) / 9; P = np.stack([np.convolve(np.pad(P[:, j], 4, mode='edge'), K, 'valid') for j in range(3)], 1); c.streak(s.px(P), m, spread * Q, w * Q, a=a)
        if any(x - 5 < t < x + 7 for x in (H1, H2, H3)) or T_HIT - 6 < t < T_HIT + 1 or 134 < t < 146: trail(PT[:, 3], 7, 26, 2.8, .9)
        if t > 86 and t < T_HIT - 4: trail(PT[:, 3], 12, 10, 2., .7, 3)
        fw = wall(t); sea(c, s, -2.0, lambda x: .135 * fw(x), T, .25, 8, a=.9, curls=5, refl=0., foam=.15); sea(c, s, -1.8, near(t), T, .70, 8, a=.96, curls=4, refl=0., lum=(.9, .95), flow=3., tw=.8, ext=(-4.4, -1.4), ox=fr(t))
        w2 = wash(t); sea(c, s, -.9, lambda x: .5 * w2(x), T, .4, 37, a=.8, curls=0, foam=.4, refl=0., ox=.8 * fr(t))
        ag = (t - DR[:, 6]) / 60; k = (ag > 0) & (ag < 1.9); D, ag = DR[k], ag[k]      # 水珠
        if len(D):
            pos = lambda q: np.stack([D[:, 0] + D[:, 3] * q, D[:, 1] + D[:, 4] * q, D[:, 2] + D[:, 5] * q - 6. * q * q], 1); p1, p0 = pos(ag), pos(np.maximum(ag - .009, 0)); ok = p1[:, 2] > 0; p1, p0 = s.px(p1[ok]) * 2, s.px(p0[ok]) * 2; D, ag = D[ok], ag[ok]; L = Image.new('L', (W * 2, H * 2), 0); dr = ImageDraw.Draw(L)
            for q0, q1, w, al in zip(p0, p1, D[:, 7], np.clip(1.25 - ag / 1.9, 0, 1) * (.45 + .55 * (D[:, 7] * 7.7 % 1))): e = w * Q; dr.line([tuple(q0), tuple(q1)], fill=int(235 * al), width=max(1, round(2 * e))); dr.ellipse([*(q1 - e), *(q1 + e)], fill=int(235 * al))
            m = Image.new('RGBA', (W, H), (242, 241, 237, 0)); m.putalpha(L.resize((W, H), Image.BOX)); c.lay(m)
        for tt, x, z, rx, ry, al in ((70, -1.2, .1, 120, 40, .45), (77, 3.4, .05, 70, 22, .3), (T_HIT, 2.6, .1, 130, 34, .35)):
            q = (t - tt) / 60
            if 0 <= q < .9: dust(c, s.px([x, -.2, z + .5 * q]), rx * Q * (1 + 1.4 * q), ry * Q * (1 + 1.2 * q), al * (1 - q / .9) * min(1, .35 + q * 9), col=(214, 211, 204), seed=3)
        dt = rt - T_HIT; x = s.px(hit)
        if 0 <= dt < 18: c.spark(x, (66 + 3.6 * dt) * Q, 30, seed=4) if dt < 13 else None; c.star(x, 58 * Q * max(.05, 1 - dt / 18.))
        if 100 < t < T_HIT: f = float(sm(100, 106, t) * (1 - sm(112, T_HIT, t))); c.star(s.px(PT[J, 3] - [0, .2, 0]), 26 * Q * f + 1)      # 金芒：这一下能架
        sh = sum(A * np.exp(-q / 5.) * np.sin(max(q, .5) * 1.6) * Q for A, q in ((5, t - 70), (8, dt), (9, t - 128)) if 0 <= q < 26)
        shaken(c.vig(.36).im.convert('RGB'), sh, W, H).save(f'{B}film/{n}.jpg', quality=93); print(i, round(time.time() - t0, 1), flush=True)
if __name__ == '__main__' and sys.argv[1] == 'clip': clip(int(sys.argv[2]), min(NF, int(sys.argv[3])), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
