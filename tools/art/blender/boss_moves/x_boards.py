"""隐藏 BOSS（满壳的自己）五招的分镜。python x_boards.py [lo] X1a …"""
import sys, numpy as np
from hid_rend import *; from comp import *
LO = 'lo' in sys.argv; W, H, SP = (560, 350, 10) if LO else (1120, 700, 40); Q = W / 1120; INK = (10, 10, 12)
HOLE = ('左护肩前', '左护肩后', '左上臂甲', '左上臂叠片', '左前臂甲上片', '左前臂甲下片', '披风右', '后摆左', '左侧摆', '缝线_左护肩缝', '缝线_左侧缝')
def shot(cx, wm, gy=.83): return Shore(cx, wm, W, H, gy, SP)
def go(s, n, x0=1.6, a=.45, dim=1., flipx=False): s.floor(y0=-3.2, y1=9.); s.lit(); s.out(n); c = Comp(s.plate(x0, dim, flipx)); flipw(c, n, s.gy, a); return c
def fin(c, n, v=.34): c.vig(v).save(n)
def thr(c, s, P, w=2.6, a=1., sag=0.):
    P = np.asarray(P, float)
    if len(P) == 2: u = np.linspace(0, 1, 40)[:, None]; P = P[0] * (1 - u) + P[1] * u; P[:, 2] -= sag * 4 * (u * (1 - u))[:, 0]
    X = s.px(P); c.line(X, w * Q, INK, a, (1, 1), taper=False); c.line(X - [0, .9 * Q], .8 * Q, (170, 176, 184), .5 * a, (1, 1), taper=False); return c
def X1a():
    s = shot(-.2, 7.6); s.hid('看海', (.55, .1, 0)); p = s.last.copy(); s.hero('砍', (-1.35, -.1, 0), mirror=False); h = s.last.copy(); c = go(s, 'X1a'); rip(c, s, .55, .5); rip(c, s, -1.2, .6); c.raw('X1a'); x = s.px([.02, -.3, h[3][2] + .02]); c.spark(x, 62 * Q, 24, dirn=170, wide=200); [c.line(ring(s.px, (.55, -.35), .73 + .10 * k, .73 + .10 * k, 0, 0) if False else s.px(np.stack([.36 + (.78 + .10 * k) * np.cos(np.radians(np.linspace(150, 215, 30))), np.full(30, -.35), 1.16 + (.78 + .10 * k) * np.sin(np.radians(np.linspace(150, 215, 30)))], 1)), 2. * Q, WHITE, .7 / (k + 1), (1, 1)) for k in range(3)]; fin(c, 'X1a')
def X1b():
    s = shot(0, 7.6); s.hid('起手', (1.55, 0, 0), True); s.hero('起手', (-1.55, 0, 0), mirror=False); c = go(s, 'X1b', a=.62); rip(c, s, 1.55, .6); rip(c, s, -1.55, .6); c.raw('X1b'); fin(c, 'X1b')
def X1c():
    s = shot(0, 6.4); s.hid('撩', (1.02, 0, 0), True); p = s.last.copy(); s.hero('撩', (-.98, -.12, 0), mirror=False); h = s.last.copy(); c = go(s, 'X1c', a=.6); rip(c, s, 1.0, .6); rip(c, s, -.95, .6)
    for q, sg in ((p, 1), (h, -1)): t = np.radians(np.linspace(-62, 40, 40)); c.streak(s.px(np.stack([q[6][0] - sg * 1.35 * np.cos(t), np.full(40, -.3), q[6][2] + 1.35 * np.sin(t)], 1)), 5, 22 * Q, 2.2 * Q, WHITE if sg > 0 else (120, 126, 136), .7)
    c.raw('X1c'); d0, d1 = h[3] - h[0], p[3] - p[0]; A = np.array([[d0[0], -d1[0]], [d0[2], -d1[2]]]); k = np.linalg.solve(A, (p[0] - h[0])[[0, 2]])[0]; x = s.px(h[0] + d0 * k - [0, .3, 0]); c.spark(x, 84 * Q, 32); c.star(x, 48 * Q); fin(c, 'X1c')
def X2a():
    s = shot(0, 11.4); s.hid('斜砍', (-4.1, 0, 0)); s.hero('空落', (3.35, 0, 1.30)); c = go(s, 'X2a', .15); rip(c, s, -4., .7); rip(c, s, 3.3, .5, a=.35); m = lambda x, z: s.px([x, -.2, z]); moon(c, m(1.55, .55), 120 * Q, -2, 100, .24, .42, seed=5, big=.55); moon(c, m(-1.75, 1.95), 178 * Q, 8, 104, .24, .86, seed=3); c.raw('X2a'); splash(c, s.px([2.7, -.2, 0]), 80 * Q, 60, seed=5, side=1.6); fin(c, 'X2a')
def X2b():
    s = shot(0, 11.4); s.hid('穿', (-3.35, 0, 0)); p = s.last.copy(); s.hero('架', (3.55, 0, 0)); s.floor(y0=-1.6, y1=1.9); s.lit(); s.out('X2b'); f = lambda x: 3.2 * np.clip((1.7 - x) / 3.0, 0, 1) ** .7
    c = Comp(s.plate(.4)); swell(c, s, 2.2, f, seed=3); moon(c, s.px([-.35, 0, 1.9]), 216 * Q, 0, seed=9); flipw(c, 'X2b', s.gy, .35); [c.streak(s.px(np.stack([np.linspace(-5.8, p[6][0] - .2, 40), np.full(40, .1), np.full(40, z)], 1)), 4, 26 * Q, 2.2 * Q, a=.6) for z in (.55, 1.0)]; c.raw('X2b'); splash(c, s.px([-3.9, -.1, 0]), 80 * Q, 70, side=1.8, seed=6); swell(c, s, -2.1, lambda x: .62 * np.clip((1.2 - x) / 2.4, 0, 1), seed=8, drops=50, a=.95); splash(c, s.px([1.6, -.1, 0]), 110 * Q, 80, side=1.3, seed=16); fin(c, 'X2b')
def X2c():
    s = shot(0, 9.6); s.hid('刺', (-.55, 0, 0)); p = s.last.copy(); s.hero('架紧', (1.85, 0, 0)); s.floor(y0=-1.2, y1=1.); s.lit(); s.out('X2c')
    c = Comp(s.plate(.6)); swell(c, s, 1.6, lambda x: 3.5 * np.clip((-.1 - x) / 3.4, 0, 1) ** .75, lean=.62, seed=23, curls=5, drops=150, tw=.75); flipw(c, 'X2c', s.gy, .35); c.raw('X2c'); swell(c, s, -1.7, lambda x: 1.9 * np.clip((-1.7 - x) / 2.6, 0, 1) ** .85, lean=.70, seed=8, curls=4, drops=120, a=.96, tw=.8); splash(c, s.px([-2.0, -.8, .1]), 190 * Q, 170, side=1.3, seed=11); x = s.px(p[3] - [.1, .2, 0]); c.spark(x, 66 * Q, 24); c.star(x, 46 * Q); fin(c, 'X2c')
SHARD = [('左护肩前', (.45, .55), (70, 20, 30)), ('后摆左', (1.95, -.45), (14, 82, 0)), ('披风右', (3.25, .65), (-10, 80, 12)), ('左侧摆', (3.85, -.35), (24, 96, -20)), ('左前摆', (2.75, 1.35), (8, 88, 30)), ('背甲右', (1.15, 1.25), (80, 10, 0)), ('左内襟', (4.35, .35), (12, 84, 8))]
FLY = [('披风右', (3.55, .2, 2.35), (4, 62, 86)), ('后摆左', (2.05, -.3, .72), (10, 98, 80)), ('左侧摆', (4.45, -.2, 1.15), (16, 84, 95)), ('左前摆', (2.55, .5, 1.72), (-8, 74, 84)), ('左护肩前', (-.85, .3, 1.78), (60, 20, 40)), ('背甲右', (1.45, .4, 2.28), (30, 40, 70)), ('兜帽后垂', (4.35, .6, 2.95), (20, 30, 60)), ('左胸甲', (3.35, -.4, .45), (40, 50, 30)), ('左腰甲', (-1.75, -.2, 1.05), (70, 10, 20)), ('腹甲', (1.05, .2, 1.62), (30, 70, 40)), ('右胸甲', (5.0, .3, 1.9), (10, 60, 80)), ('左小腿缠壳', (2.95, .1, 1.18), (50, 30, 10))]
def X3a():
    s = shot(.2, 9.6); s.hid('拽线', (-2.9, 0, 0), off=HOLE); p = s.last.copy(); [s.piece(n, (x, y, .0), r, 1.2) for n, (x, y), r in SHARD]; s.hero('架', (1.25, 0, 0)); c = go(s, 'X3a'); [rip(c, s, x, .55, 3, .75, y) for _, (x, y), _ in SHARD]; rip(c, s, -2.9, .6); c.raw('X3a')
    for n, (x, y), r in SHARD: thr(c, s, [p[2], [x - .1, y, .10]], 2.6); splash(c, s.px([x, y, 0]), 44 * Q, 26, seed=int(x * 7), a=.7, side=1.5)
    fin(c, 'X3a')
def X3b():
    s = shot(.5, 9.8); s.hid('拽线', (-3.0, 0, 0), off=HOLE); p = s.last.copy(); g = p[2]; Z = [np.array(q, float) for _, q, _ in FLY]; [s.piece(n, q, r, 1.35) for (n, _, r), q in zip(FLY, Z)]
    s.hero('背架', (.35, -.1, 0)); h = s.last.copy(); c = go(s, 'X3b'); rip(c, s, .35, .5)
    for i, q in enumerate(Z): d = (g - q) / np.linalg.norm(g - q); c.streak(s.px(q - d * np.linspace(1.9, .2, 24)[:, None]), 4, 30 * Q, 2.4 * Q, a=.75, seed=i)
    [thr(c, s, [g, q], 2.4) for q in Z[:7]]; c.raw('X3b'); x = s.px([.82, -.35, 1.18]); c.spark(x, 72 * Q, 26); c.star(x, 48 * Q); fin(c, 'X3b')
def X3c():
    s = shot(-.2, 8.2); s.hid('踉跄', (-2.3, 0, 0), off=HOLE); p = s.last.copy(); s.piece('后摆左', (1.95, .1, .22), (14, 58, 0), 1.1); s.hero('撩', (.75, 0, 0)); h = s.last.copy(); c = go(s, 'X3c'); rip(c, s, 1.95, .6, 4, .8); g = p[2]; e = h[3] + [.05, 0, -.05]; thr(c, s, [g, e + [-.16, 0, .02]], 2.6, sag=.10); u = np.linspace(0, 1, 40)[:, None]; P = e + (np.array([1.62, .1, .52]) - e) * u; P[:, 2] += .30 * np.sin(u[:, 0] * 8) * (1 - u[:, 0]); P[:, 0] += .10 * np.cos(u[:, 0] * 9) * (1 - u[:, 0]); thr(c, s, P, 2.6); c.raw('X3c'); splash(c, s.px([2.0, 0, 0]), 104 * Q, 90, seed=8); c.spark(s.px(e), 58 * Q, 22, WHITE); t = np.radians(np.linspace(-50, 60, 40)); c.streak(s.px(np.stack([h[6][0] - 1.35 * np.cos(t), np.full(40, -.2), h[6][2] + 1.35 * np.sin(t)], 1)), 4, 20 * Q, 2.2 * Q, a=.7); fin(c, 'X3c')
def X4a():
    s = shot(.3, 11.2); s.hid('举环', (-1.7, 0, 0), ring=False); s.ringat((.3, 3.02), 3.0, th=2.2, y=.3); s.hero('抬头', (2.0, 0, 0)); c = go(s, 'X4a', .2); rip(c, s, -1.7, .6); rip(c, s, .3, .8, 4, .6, .3); c.raw('X4a'); a = np.linspace(0, 2 * np.pi, 7)[:-1]
    for k in a: u = np.array([np.cos(k), np.sin(k)]); c.line(s.px([[.3 + 2.0 * u[0], .3, 3.02 + 2.0 * u[1]], [.3 + 2.75 * u[0], .3, 3.02 + 2.75 * u[1]]]), 2.2 * Q, WHITE, .55, (0, 1))
    splash(c, s.px([.3, .3, 0]), 90 * Q, 60, side=1.8, seed=9); fin(c, 'X4a')
def X4b():
    for k in (0, 1, 2): g = shot(-.3, 8.4); g.hero('穿', (.15 + .62 * (k + 1), 0, 0)); g.lit(); g.out(f'X4b_{k}') if not LO or True else 0
    s = shot(-.3, 8.4); s.hid('举环', (-1.9, .1, 0), ring=False); s.ringat((-1.8, 1.35), 1.62, th=1.7, y=.05); s.hero('穿', (.0, -.15, 0)); c = go(s, 'X4b', .8); rip(c, s, -1.9, .6); [c.ghost(f'X4b_{k}', .42 - .12 * k, (16, 17, 20), .75, 2.) for k in (2, 1, 0)]; c.raw('X4b')
    for k in range(10): q = np.radians(36 * k + 10); u = np.array([np.cos(q), np.sin(q)]); c.line(s.px([[-1.8 + 2.5 * u[0], .05, 1.35 + 2.5 * u[1]], [-1.8 + 1.8 * u[0], .05, 1.35 + 1.8 * u[1]]]), 2. * Q, WHITE, .5, (0, 1)) if 1.35 + 1.9 * u[1] > .05 else 0
    fin(c, 'X4b')
def X4c():
    s = shot(-.3, 7.0); s.hid('受缚', (.15, 0, 0), ring=False); [s.ringat((.10 + dx, z), R, tl, yw, 1.7, y=0.) for dx, z, R, tl, yw in ((0, 1.18, .37, 78, 0), (.02, 1.02, .40, 68, 12), (-.02, .84, .43, 84, -10), (.0, 1.36, .33, 72, 6))]; p = s.last.copy(); s.hero('斜砍', (-1.35, -.1, 0), mirror=False); h = s.last.copy(); c = go(s, 'X4c'); rip(c, s, .15, .5); rip(c, s, -1.3, .6); c.raw('X4c'); t = np.radians(np.linspace(80, -34, 40)); c.streak(s.px(np.stack([h[6][0] + 1.35 * np.cos(t), np.full(40, -.35), h[6][2] + 1.35 * np.sin(t)], 1)), 5, 22 * Q, 2.4 * Q, a=.85); c.spark(s.px([-.16, -.4, 1.02]), 44 * Q, 20, WHITE, dirn=0, wide=150); fin(c, 'X4c')
def X5a():
    g = shot(0, 9.0); g.hid('穿', (1.35, .5, 0), only='影', ring=False); g.lit(); g.out('X5a_0'); s = shot(0, 9.0); s.hid('架', (-2.5, 0, 0), only='壳', ring=False); [s.ringat((-3.3 + dx, z), .73, tl, yw, 1.3, cut=ct, y=-.2) for dx, z, tl, yw, ct in ((-.35, .30, 80, 0, (0, 150)), (.7, .22, 84, 40, (170, 330)))]; s.hero('架', (.55, 0, 0)); s.hid('起手', (2.65, 0, 0), True, only='影', ring=False); c = go(s, 'X5a'); rip(c, s, -2.5, .5); rip(c, s, .55, .5); rip(c, s, 2.7, .7, 4, .7)
    for z, a in ((.70, .55), (1.05, .8), (1.42, .6)): c.streak(s.px(np.stack([np.linspace(-2.2, 2.35, 50), np.full(50, .4), z + .16 * np.sin(np.linspace(0, 3.1, 50))], 1)), 5, 26 * Q, 3. * Q, INK, a)
    c.ghost('X5a_0', .55, (14, 15, 18), .85, 2., smear=-70 * Q); c.raw('X5a'); fin(c, 'X5a')
def X5b():
    G = ((-3.0, 0, .40), (-1.25, 0, .55), (1.25, 1, .62))
    for k, (x, m, _) in enumerate(G): g = shot(0, 9.6); g.hid('穿', (x, .3, 0), bool(m), only='影', ring=False); g.lit(); g.out(f'X5b_{k}')
    s = shot(0, 9.6); s.hid('穿', (3.0, -.1, 0), only='影', ring=False); s.hero('架', (.05, 0, 0)); h = s.last.copy(); c = go(s, 'X5b')
    for z, x0, x1, a in ((1.02, -4.6, 2.6, .9), (.70, 4.6, -3.8, .8), (1.30, -4.0, 2.2, .7)): c.streak(s.px(np.stack([np.linspace(x0, x1, 40), np.full(40, .1), z + .10 * np.sin(np.linspace(0, 3, 40))], 1)), 5, 30 * Q, 3.2 * Q, INK, a)
    [c.ghost(f'X5b_{k}', a, (12, 13, 16), .85, 1.6, smear=(46 if m else -46) * Q) for k, (x, m, a) in enumerate(G)]; [c.ghost(f'X5b_{k}', a * .7, (12, 13, 16), .85, .8) for k, (x, m, a) in enumerate(G)]
    c.raw('X5b'); x = s.px([h[3][0] * .5 + h[6][0] * .5, -.3, 1.15]); c.spark(x, 66 * Q, 24); c.star(x, 46 * Q); splash(c, s.px([2.5, -.1, 0]), 70 * Q, 50, side=1.7); fin(c, 'X5b')
FALL = ('左护肩前', '左护肩后', '左上臂甲', '左前臂甲上片', '披风右', '后摆左', '左侧摆', '左前摆', '右胸甲', '背甲右')
def X5c():
    s = shot(-.2, 8.0); g = np.random.default_rng(5); s.hid('单膝', (-2.95, .35, -.10), only='壳', ring=False, off=FALL, tilt=26, piv=(0, 0, .4)); [s.piece(q, (-2.75 + dx, dy, 0), r, 1., rest=True) for q, dx, dy, r in (('披风右', .55, -.35, (6, 86, 10)), ('后摆左', -.75, -.25, (12, 80, 40)), ('左侧摆', .95, .30, (-8, 92, -30)), ('左前摆', -.35, -.60, (10, 84, -16)), ('左护肩前', .75, -.55, (70, 10, 30)), ('右胸甲', .25, -.75, (84, 20, 60)), ('背甲右', -1.15, .1, (80, 30, 0)), ('左前臂甲上片', 1.25, -.25, (90, 40, 10)))]; s.ringat((-2.6, .16), .73, 82, 20, 1.3, cut=(20, 190), y=-.3)
    s.hid('砍', (2.05, 0, 0), True, only='影', ring=False); p = s.last.copy(); s.hero('砍', (-.55, 0, 0), mirror=False); h = s.last.copy(); c = go(s, 'X5c'); rip(c, s, 1.9, .6); rip(c, s, -.5, .6); rip(c, s, -2.75, 1., 3, .5, .3); c.raw('X5c'); x = s.px([(p[3][0] + h[3][0]) / 2, -.2, (p[3][2] + h[3][2]) / 2]); c.spark(x, 78 * Q, 30); c.star(x, 48 * Q); fin(c, 'X5c')
if __name__ == '__main__':
    import time
    for n in [a for a in sys.argv[1:] if a != 'lo'] or [k for k in sorted(globals()) if k[0] == 'X' and len(k) == 3]: t = time.time(); globals()[n](); print(n, round(time.time() - t, 1), flush=True)
