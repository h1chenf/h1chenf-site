"""垂蜡檐羽五招的分镜。python e_boards.py [lo] E1a …"""
import sys, numpy as np
from rend import Shot, S, B; from comp import *; import bell
LO = 'lo' in sys.argv; W, H, SP = (560, 350, 10) if LO else (1120, 700, 40); Q = W / 1120; DIM = .86
PL, PR = np.array([-4.70, 0, 7.35]), np.array([4.78, 0, 6.42])
def back(s, dim=DIM): return bell.crop(s.cx, s.wm, s.W, s.H, s.gy, dim)
def shot(cx, wm, gy=.88, spp=None): return Shot(cx, wm, W, H, gy, spp or SP)
def lit(s, k=1.): 
    c = s.cx; S.area((c - 5, -8, 9), (c, 0, 2.2), 1900 * k, 3.4, (.90, .95, 1.)); S.area((c + 4, 7, 7), (c, 0, 2.4), 1700 * k, 4., (.74, .86, 1.)); S.area((c - 6, 5.5, 4), (c, 0, 2.2), 700 * k, 2.5, (.80, .90, 1.)); S.area((c + 7, -6, 3), (c, 0, 2.), 260 * k, 3., (1., .90, .78)); S.world((.30, .35, .40), .42 * k)
def rope(c, s, P, sag=0., a=1., w=3.2):
    P = np.asarray(P, float); u = np.linspace(0, 1, 40)[:, None]
    for p, q in zip(P[:-1], P[1:]): L = p * (1 - u) + q * u; L[:, 2] -= sag * 4 * u[:, 0] * (1 - u[:, 0]); X = s.px(L); c.line(X, w * Q, (10, 10, 12), a, (1, 1), taper=False); c.line(X - np.array([.8, 0]) * Q, .9 * Q, (150, 160, 170), .45 * a, (1, 1), taper=False)
def over(c, s, a=1.):
    """翻过两个滑轮的那一截：中间被大钟的机器挡住。"""
    l, r = PL + [.62, 0, .30], PR + [-.62, 0, .12]; u = lambda x: l + (r - l) * (x - l[0]) / (r[0] - l[0]); rope(c, s, [l, u(.30)], .05, a); rope(c, s, [u(3.35), r], .02, a)
def fin(c, n, v=.45): c.vig(v).save(n)
def E1a():
    s = shot(0, 13.4, .90); s.eave('拽起', (PL[0] - .08, 0, .25)); p = s.last.copy(); rg = s.spear((PR[0], -.38), -90); s.prop('蜡刺', (PR[0], .1, 0), size=1.); s.hero('后跳', (2.9, 0, .05), mirror=False); s.floor(); lit(s); s.out('E1a')
    c = Comp(back(s)); over(c, s); rope(c, s, [p[0], PL]); rope(c, s, [rg, PR]); c.raw('E1a'); q = s.px([PR[0], 0, 0]); crack(c, q, 120 * Q); splash(c, q, 110 * Q, 90, side=1.3); [c.line(s.px([[PR[0] + d, -.1, 3.2 + e], [PR[0] + d, -.1, 5.9]]), 2.4 * Q, WHITE, .5, (.9, 0)) for d, e in ((-.22, .2), (.2, 0), (-.1, 1.), (.12, .8))]
    [c.line(s.px([[PL[0] + d, -.1, 2.0], [PL[0] + d, -.1, 3.6]]), 2.4 * Q, WHITE, .5, (0, .9)) for d in (-.5, -.2, .15)]; fin(c, 'E1a')
def E1b():
    s = shot(0, 13.4, .90); s.eave('踩落', (PL[0] - .12, 0, 0)); p = s.last.copy(); rg = s.spear((PR[0], 2.35), -90); s.hero('后闪', (-2.0, 0, 0)); s.floor(); lit(s); s.out('E1b')
    c = Comp(back(s)); over(c, s); rope(c, s, [p[0], PL]); rope(c, s, [rg, PR]); c.raw('E1b'); q = s.px([p[6][0] + .1, 0, 0]); crack(c, q, 130 * Q, seed=8); splash(c, q, 100 * Q, 80, seed=9, side=1.4); [c.line(s.px([[PL[0] + d, -.1, 3.6 + e], [PL[0] + d, -.1, 6.6]]), 2.6 * Q, WHITE, .55, (.9, 0)) for d, e in ((-.45, 0), (-.2, .5), (.35, .2))]
    [c.line(s.px([[PR[0] + d, -.1, .6 + e], [PR[0] + d, -.1, 2.5 + e]]), 2.4 * Q, WHITE, .5, (0, .9)) for d, e in ((-.2, 0), (.18, .3), (0, -.4))]; fin(c, 'E1b')
def E1c():
    s = shot(.6, 9.4, .87); s.eave('骑枪', (-.9, 0, 0)); p = s.last.copy(); [s.prop('蜡刺', (x, y, 0), size=k, yaw=a) for x, y, k, a in ((-.55, .5, 1.25, 0), (-1.7, .3, .7, 80), (.75, .3, .8, 200))]; s.hero('侧滚', (3.1, -.1, .06), mirror=False); s.floor(); lit(s); s.out('E1c')
    c = Comp(back(s)); rope(c, s, [p[3], [-2.1, 0, 5.4], PL], -.25); c.raw('E1c'); q = s.px([p[2][0], 0, 0]); crack(c, q, 330 * Q, 13, w=4.2 * Q, sq=.13); splash(c, q, 210 * Q, 170, side=1.7); [c.line(s.px([[p[3][0] + d, -.1, 4.6 + e], [p[3][0] + d, -.1, 7.4]]), 3. * Q, WHITE, .6, (.9, 0)) for d, e in ((-1.0, .2), (-.6, .5), (.1, .3), (.5, 0))]; fin(c, 'E1c')
def E2a():
    s = shot(-.7, 13.4, .90); s.eave('倒挂', (PL[0] + .05, 0, -.10)); p = s.last.copy(); s.hero('抬头', (1.0, 0, 0)); s.floor(); lit(s); s.out('E2a')
    c = Comp(back(s)); over(c, s); rope(c, s, [p[6] + [0, 0, .05], PL]); c.raw('E2a'); t = np.radians(np.linspace(-78, 58, 60)); c.line(s.px(np.stack([-.4 + 4.9 * np.sin(t), 0 * t, 7.6 - 4.9 * np.cos(t)], 1)), 2.6 * Q, WHITE, .75, (.15, 1), dash=11 * Q, taper=False); fin(c, 'E2a')
def E2b():
    for k in (0, 1): g = shot(.3, 9.4, .88, 8); g.eave('倒掠', (-1.5 - 1.2 * k, 0, -.10 + .22 * k)); lit(g); g.out(f'E2b_{k}')
    s = shot(.3, 9.4, .88); s.eave('倒掠', (0., 0, -.22)); p = s.last.copy(); s.hero('低头', (.35, 0, 0)); s.floor(); lit(s); s.out('E2b')
    c = Comp(back(s)); c.ghost('E2b_1', .14, smear=-60 * Q); c.ghost('E2b_0', .24, smear=-50 * Q); rope(c, s, [p[6], p[6] + [-.2, 0, 4.]]); c.raw('E2b'); [c.streak(s.px(np.stack([np.linspace(-4.2, p[2][0] + 1.0, 40), np.full(40, -.1), z + .16 * np.linspace(-1, 1, 40) ** 2 * 1.5 - .1], 1)), 5, 30 * Q, 2.4 * Q, a=.6) for z in (2.95,)]; fin(c, 'E2b')
def E2c():
    s = shot(.6, 9.4, .88); s.eave('倒刺', (2.25, 0, -.25)); p = s.last.copy(); s.hero('背架', (-.55, 0, 0)); h = s.last.copy(); s.floor(); lit(s); s.out('E2c')
    c = Comp(back(s)); u = p[6] - p[4]; rope(c, s, [p[6], p[6] + u / np.linalg.norm(u) * 5]); c.raw('E2c'); d = (p[2] - p[3]) / 3.43; n = np.array([-d[2], 0, d[0]]); t = np.linspace(0, 1, 30)[:, None]; c.streak(s.px(p[2] - d * 1.9 * (1 - t) + n * .10 * (1 - t) - [0, .2, 0]), 6, 34 * Q, 2.6 * Q, a=.8); q = s.px(p[2] - [0, .2, 0]); c.spark(q, 66 * Q, 26); c.star(q, 34 * Q); fin(c, 'E2c')
def E3a():
    s = shot(-.7, 13.4, .90); s.eave('张弓', (-5.6, 0, 0)); p = s.last.copy(); s.hero('架', (3.9, 0, 0)); s.floor(); lit(s); s.out('E3a')
    c = Comp(back(s)); f = p[0] + [0, -.05, 0]; rope(c, s, [PL, f, [-4.72, -.1, .06]], w=3.8); c.raw('E3a'); rope(c, s, [f + [0, -.2, .0], f + (np.array([-4.72, -.1, .06]) - f) * .22], w=3.8); c.line(s.px([p[2] + [.15, 0, 0], [3.5, 0, 1.35]]), 2.4 * Q, GOLD, .8, (1, .25), dash=11 * Q, taper=False)
    [c.line(s.px([PL + [.25 + .1 * k, 0, -.3], [-4.45 + .1 * k, 0, 3.6], [-4.6 + .1 * k, 0, .3]]), 1.4 * Q, WHITE, .16, (1, 1), taper=False) for k in range(1)]; fin(c, 'E3a')
def E3b():
    s = shot(-.7, 13.4, .90); s.eave('放箭', (-5.6, 0, 0)); p = s.last.copy(); rg = s.spear((3.35, 1.02), -3.); s.hero('低头', (3.0, .3, 0)); s.floor(); lit(s); s.out('E3b')
    c = Comp(back(s)); z = np.linspace(0, 1, 60)
    for k, a in zip((-.42, -.26, -.1, .12, .3, .46), (.35, .5, .8, .8, .5, .35)): c.line(s.px(np.stack([PL[0] + k * np.sin(np.pi * z), 0 * z, .05 + 7.3 * z], 1)), 2.6 * Q, (12, 12, 14), a, (1, 1), taper=False)
    c.raw('E3b'); c.streak(s.px(np.stack([np.linspace(-4.6, .6, 50), np.full(50, -.1), np.linspace(1.75, 1.2, 50)], 1)), 9, 46 * Q, 3. * Q, a=.95); [splash(c, s.px([x, -.2, 0]), 34 * Q, 14, seed=int(x * 7) + 40, a=.7, side=.6) for x in (-2.6, -1.1, .4, 1.8)]; fin(c, 'E3b')
def E3c():
    s = shot(.9, 9.8, .88); s.eave('人箭', (-.6, 0, -.10)); p = s.last.copy(); [s.prop('飞羽', a, tilt=t, size=1.5) for a, t in (((.55, -.5, 2.55), 88), ((-.5, .4, 3.05), 86), ((.9, .5, .75), 92), ((-.7, -.4, .52), 94))]; s.hero('架紧', (4.1, 0, 0)); s.floor(); lit(s); s.out('E3c')
    c = Comp(back(s)); [c.streak(s.px(np.stack([np.linspace(-4.8, x, 40), np.full(40, -.1), np.full(40, z)], 1)), n, w * Q, 2.6 * Q, a=a, seed=k) for k, (x, z, n, w, a) in enumerate(((-2.2, 1.5, 9, 120, .7), (-.2, 2.55, 3, 14, .7), (-1.2, 3.05, 3, 14, .6), (.2, .75, 3, 14, .7), (-1.4, .52, 3, 14, .6)))]; c.raw('E3c'); q = s.px(p[0]); c.line(s.px([p[0] + [.2, 0, 0], [3.7, 0, 1.3]]), 2.2 * Q, WHITE, .5, (1, .1), dash=9 * Q, taper=False); fin(c, 'E3c')
def E4a():
    s = shot(-.7, 13.4, .92); s.eave('掀檐', (PL[0] + .62, 0, .25)); p = s.last.copy(); s.hero('抬头', (2.4, 0, 0)); s.floor(); lit(s); s.out('E4a')
    c = Comp(back(s)); x = np.arange(W) / W * s.wm + s.cx - s.wm / 2; f = s.gy - (6.9 - np.clip(7.4 - np.abs(x + .6) * 1.35, 0, 9)) * s.ppm; f = np.where(np.abs(x + .6) < 5.2, np.minimum(f, s.gy - .5 * s.ppm), -99.); K = curtain(W, H, s.gy, front=f, q=Q, a=.8); a = np.asarray(K).copy(); a[:, x < -4.0, 3] = 0; c.lay(Image.fromarray(a, 'RGBA')); rope(c, s, [p[1], PL]); c.raw('E4a'); e = s.px(p[6] + [.15, 0, .1]); c.spark(e, 60 * Q, 18, WHITE); splash(c, s.px([-.6, 0, 0]), 90 * Q, 60, side=2.4, up=.5); fin(c, 'E4a')
def E4b():
    g = shot(.4, 9.4, .86, 12); g.eave('帘后', (-1.6, .8, 0)); p = g.last.copy(); S.world((.02, .025, .03), 1.); g.out('E4b_0'); s = shot(.4, 9.4, .86); s.hero('架', (2.6, -1.1, 0)); s.floor(); lit(s); s.out('E4b')
    c = Comp(back(s, .74)); c.ghost('E4b_0', 1., (16, 19, 24), .85, 2.2 * Q); rope(c, g, [p[3], [-3.4, .8, 9]]); c.lay(curtain(W, H, s.gy - 6 * Q, q=Q, a=.80)); [c.line(g.px([p[3] + [d, 0, 0], [-3.4 + d, .8, 9]]), 1.8 * Q, WHITE, .5, (1, 1), taper=False) for d in (-.05, .06)]; [splash(c, s.px([x, -.3, 0]), 40 * Q, 18, seed=int(x * 9) + 70, side=1.2, a=.7) for x in np.linspace(-4., 4.8, 9)]; c.raw('E4b'); fin(c, 'E4b')
def E4c():
    s = shot(.4, 9.4, .86); s.eave('破帘', (-1.75, 0, 0)); p = s.last.copy(); s.hero('后闪', (3.35, -.2, 0)); s.floor(); lit(s); s.out('E4c'); g = shot(.4, 9.4, .86, 12); g.eave('破帘', (-1.75, 0, 0)); S.world((.02, .025, .03), 1.); g.out('E4c_0')
    c = Comp(back(s, .74)); c.ghost('E4c_0', 1., (16, 19, 24), .85, 2.2 * Q); x0 = s.px([.95, 0, 1.2]); c.lay(curtain(W, H, s.gy - 6 * Q, gap=[(x0[0], 78 * Q, s.gy - 3.1 * s.ppm)], q=Q, a=.80)); im = Image.open(B + 'raw/E4c.png').convert('RGBA'); a = np.asarray(im).copy(); xs = np.arange(W); k = np.clip((xs - (x0[0] - 70 * Q)) / (34 * Q), 0, 1); a[..., 3] = (a[..., 3] * k[None]).astype(np.uint8); c.lay(Image.fromarray(a, 'RGBA')); splash(c, x0 + [30 * Q, 0], 90 * Q, 60, up=.8, side=1.2)
    c.streak(s.px(np.stack([np.linspace(.9, p[2][0] - .1, 40), np.full(40, -.2), np.linspace(p[3][2], p[2][2], 40)], 1)), 6, 40 * Q, 2.6 * Q, a=.8); [splash(c, s.px([x, -.3, 0]), 40 * Q, 18, seed=int(x * 9) + 70, side=1.2, a=.7) for x in np.linspace(-4., 4.8, 9)]; fin(c, 'E4c')
def E5a():
    s = shot(0, 13.4, .90); s.eave('踏空', (PL[0] - .34, 0, -.1)); p = s.last.copy(); s.hero('被吊', (PR[0], 0, 1.55)); h = s.last.copy(); s.floor(); lit(s); s.out('E5a')
    c = Comp(back(s)); over(c, s); rope(c, s, [p[1], PL]); rope(c, s, [h[2] + [0, 0, .05], PR]); c.raw('E5a'); [c.line(s.px([[PR[0] + d, -.1, .15], [PR[0] + d, -.1, 1.7 + e]]), 2.4 * Q, WHITE, .6, (0, 1)) for d, e in ((-.3, 0), (-.08, -.2), (.2, .1))]; [c.line(s.px([[PL[0] + d, -.1, 7.0], [PL[0] + d, -.1, 6.0]]), 2.4 * Q, WHITE, .5, (0, 1)) for d in (-.9, -.6)]; splash(c, s.px([PR[0], 0, 0]), 50 * Q, 30); fin(c, 'E5a')
def E5b():
    s = shot(.2, 8.6, .97); s.eave('空刺', (-1.75, 0, -1.55)); p = s.last.copy(); s.hero('空架', (1.72, 0, .92)); h = s.last.copy(); lit(s); s.out('E5b')
    c = Comp(back(s)); rope(c, s, [p[5] + [-.2, .1, .1], [-3.2, 0, 9]]); rope(c, s, [h[5] + [0, .1, .2], [3.3, 0, 9]]); c.raw('E5b'); q = s.px(p[2] - [0, .2, 0]); c.spark(q, 80 * Q, 34); c.star(q, 40 * Q); [c.line(s.px([[x, -.1, a], [x, -.1, b]]), 2.6 * Q, WHITE, .5, (0, .9)) for x, a, b in ((-2.6, 5.4, 3.9), (-1.9, 5.5, 4.4), (-1.2, 5.3, 4.3), (1.7, .2, 1.3), (2.1, .1, 1.5), (2.5, .3, 1.4))]; fin(c, 'E5b')
def E5c():
    s = shot(.2, 9.4, .87); s.eave('摔', (-.9, 0, 0)); p = s.last.copy(); s.spear((1.7, .10), -8, .5); s.hero('空落', (1.55, 0, 1.55)); h = s.last.copy(); s.floor(); lit(s); s.out('E5c')
    c = Comp(back(s)); t_ = np.linspace(0, 1, 30)[:, None]; rope(c, s, p[5] * (1 - t_) ** 2 + 2 * t_ * (1 - t_) * np.array([-.4, 0, 3.6]) + t_ * t_ * PL); rope(c, s, [h[5] + [0, .1, .2], [2.5, 0, 9]]); q = s.px([-1.1, 0, 0]); crack(c, q, 260 * Q, 11, w=3.6 * Q, sq=.12); dust(c, q, 330 * Q, 60 * Q, .6); c.raw('E5c'); splash(c, q, 170 * Q, 130, side=1.3, up=1.); t = np.linspace(0, 1, 40)[:, None]; c.streak(s.px(np.array([3.4, -.1, 4.2]) * (1 - t) ** 2 + 2 * t * (1 - t) * np.array([2.7, -.1, 4.0]) + t * t * np.array([1.9, -.1, 2.9])), 5, 26 * Q, 2.4 * Q, a=.6); fin(c, 'E5c')
if __name__ == '__main__':
    import time
    for n in [a for a in sys.argv[1:] if a != 'lo']: t = time.time(); globals()[n](); print(n, round(time.time() - t, 1), flush=True)
