"""双影五招的分镜。python w_boards.py [lo] W1a …"""
import sys, numpy as np
from scipy.interpolate import CubicSpline
from twin_rend import *; from comp import *
LO = 'lo' in sys.argv; W, H, SP = (560, 350, 10) if LO else (1120, 700, 40); Q = W / 1120
def shoot(n, cx, wm, gy=.86, **parts):
    """parts：光 = 往里摆人的函数，光写 亮 或 暗，后头可以带别的字分层；带“纹”的只渲纹路，不打光。每层单独渲一张，回 {名字: Shot}。"""
    o = {}
    for m, f in parts.items():
        ink = m[-1] == '纹'; s = Hall(cx, wm, W, H, gy, 6 if ink else SP); f(s)
        if not ink: s.floor(y0=-4.4); s.lit(m[0])
        s.out(f'{n}_{m}'); o[m] = s
    return s, o
def vanish(c, n, light, dark):
    """换光：她在亮处化掉，只剩黑裂纹；他在暗处化掉，只剩半张白脸和身上的白线。light、dark 是人还剩多少。"""
    her, _ = fade(n + '_亮', light, 1.4); him, line = fade(n + '_暗', dark, 1.2); c.lay(her); c.lay(him); c.light(line.point(lambda v: int(v * .62)), 1., .9)
def base(n, s, mode, lays, edge=0., soft=1.5, a=.40, dim=1.):
    c = Comp(s.plate(mode, edge, soft, dim=dim)); [flip(c, f'{n}_{m}', s.gy, a) for m in lays]; return c
def fin(c, n, v=.30): c.vig(v).save(n)
def mid(P, k): return P[0] + (P[1] - P[0]) * k
def W1a():
    p = {}
    def L(s): s.twin('男脱手', (-3.95, 0, 0), blade=False); p['m'] = s.last.copy(); s.hero('后闪', (.25, .25, 0)); p['h'] = s.last.copy()
    def D(s): s.twin('女接剑', (4.05, 0, 0), True, blade=False); p['w'] = s.last.copy()
    s, o = shoot('W1a', .05, 11.4, 亮=L, 暗=D); a, b = p['m'][4], p['w'][4]; t = Hall(.05, 11.4, W, H, .86, SP); g = a + (b - a) * .36; g[2] -= .02; d = (b - a) / np.linalg.norm(b - a); tip = t.sword('男', g, d, [0, -1, 0]); t.lit('亮'); t.out('W1a_剑')
    c = base('W1a', s, '亮暗', ('亮', '暗')); flip(c, 'W1a_剑', s.gy, .3); wax(c, s, [a, g - d * .2]); c.raw('W1a_亮'); c.raw('W1a_暗'); wax(c, s, [tip, b], a=.9); c.ghost('W1a_剑', .5, smear=-70 * Q); c.raw('W1a_剑'); fin(c, 'W1a')
def W1b():
    p = {}
    def L(s): s.twin('男滑影', (-3.6, .3, 0), blade=False); p['m'] = s.last.copy(); s.hero('架', (-.62, 0, 0), mirror=False); p['h'] = s.last.copy()
    def D(s): s.twin('女接斩', (2.55, 0, 0), True, swho='男'); p['w'] = s.last.copy(); p['t'] = s.tips[0]
    s, o = shoot('W1b', -.2, 9.6, .87, 亮=L, 暗=D); c = base('W1b', s, '亮暗', ('亮', '暗')); wax(c, s, [p['m'][5], p['w'][0] + [-.2, 0, .05]], a=.9); c.raw('W1b_亮'); c.raw('W1b_暗'); q = p['t']; e = p['w'][3]
    t = np.radians(np.linspace(150, 262, 40)); r = np.hypot(*(q - e)[:2]); c.streak(s.px(np.stack([e[0] + r * np.sin(t + np.pi), e[1] - .2 + r * .35 * np.cos(t), np.linspace(q[2] + .35, q[2], 40)], 1)), 5, 24 * Q, 2.4 * Q, (90, 96, 110), .8); x = s.px(q); c.spark(x, 80 * Q); c.star(x, 46 * Q); fin(c, 'W1b')
def W1c():
    p = {}
    def L(s): s.twin('男踉跄', (-3.1, 0, 0), blade=False); p['m'] = s.last.copy(); s.hero('架高', (.62, 0, 0)); p['h'] = s.last.copy(); u = np.array([.72, 0, .69]); g = np.array([-.62, -.1, 1.72]); p['g'] = g; p['u'] = u; p['t'] = s.sword('男', g, u, [0, -1, 0])
    def D(s): s.twin('女接剑', (4.35, 0, 0), True, blade=False); p['w'] = s.last.copy()
    s, o = shoot('W1c', .35, 11.6, .86, 亮=L, 暗=D); c = base('W1c', s, '亮暗', ('亮', '暗')); wax(c, s, [p['m'][4], p['g'] - p['u'] * .2]); wax(c, s, np.array([p['w'][4] + (p['g'] - p['w'][4]) * k - [0, 0, .5 * 4 * k * (1 - k)] for k in np.linspace(0, 1, 30)]), a=.7); c.raw('W1c_亮'); c.raw('W1c_暗')
    x = s.px(p['g'] + p['u'] * .62); c.spark(x, 95 * Q, 34); c.star(x, 54 * Q); [c.line(s.px([p['m'][3] + [-1.6 - d, -.2, .2 + e], p['m'][3] + [-.5 - d, -.2, .2 + e]]), 2.4 * Q, (90, 96, 110), .6, (0, .9)) for d, e in ((0, 0), (.2, .4), (.1, -.4))]; fin(c, 'W1c')
def W2a():
    p = {}
    def L(s): s.twin('男托举', (-2.0, 0, 0), blade=False); p['m'] = s.last.copy(); s.twin('女抛起', (-1.2, 0, -.15), swho='女'); p['w'] = s.last.copy()
    def D(s): s.hero('望', (3.0, 0, 0)); p['h'] = s.last.copy()
    s, o = shoot('W2a', .3, 11.8, .90, 暗=L, 亮=D); c = base('W2a', s, '暗亮', ('暗', '亮'), 1.5); c.raw('W2a_暗'); c.raw('W2a_亮'); w = p['w'][3]; u = np.linspace(0, 1, 50)[:, None]; P = w + (np.array([2.95, 0, 2.25]) - w) * u; P[:, 2] += 1.5 * 4 * (u * (1 - u))[:, 0]; c.line(s.px(P[6:]), 2.6 * Q, GOLD, .9, (.3, 1), dash=11 * Q, taper=False)
    [c.line(s.px([p['m'][4] + [d, -.1, .15], p['m'][4] + [d + .1, -.1, 1.0]]), 2.4 * Q, WHITE, .7, (.9, 0)) for d in (-.25, .05, .4)]; fin(c, 'W2a')
def W2b():
    p = {}
    def L(s): s.twin('男滑影', (-3.0, .2, 0), blade=False); p['m'] = s.last.copy()
    def D(s): s.twin('女倒扎', (1.2, 0, -.86), swho='女'); p['w'] = s.last.copy(); p['t'] = s.tips[0]; s.hero('侧滚', (3.2, 0, .04), mirror=False)
    s, o = shoot('W2b', .3, 10.6, .88, 亮=L, 暗=D); c = base('W2b', s, '亮暗', ('亮', '暗'), -.7); x = s.px([p['t'][0], 0, 0]); crack(c, x, 120 * Q, sq=.16); c.raw('W2b_亮'); c.raw('W2b_暗'); [c.streak(s.px(np.stack([np.full(30, p['t'][0] + d), np.full(30, -.1), np.linspace(6.2, 3.3 + e, 30)], 1)), 3, 22 * Q, 2.6 * Q, a=.7) for d, e in ((-.3, .4), (.35, .2))]
    dust(c, x, 130 * Q, 26 * Q, .45, (170, 176, 190)); c.spark(x, 70 * Q, 20, dirn=90, wide=150); fin(c, 'W2b')
def W2c():
    """这一格直接用会动的那段里的一张（先跑 anim_wtoss.py him、her）：他抓着她两只脚踝，把她整个人抡平。"""
    p = {}; f = 50; m, w = (dict(np.load(f'{B}pose/wtoss_{q}.npz')) for q in '男女'); t = int(f * 2.5); G = w['G']; tip = G[:, 0] + G[:, 1] * T.TIP
    def D(s): s.body('男', *T.skin('男', m['h'][f], m['R'][f])); s.body('女', *T.skin('女', w['h'][f], w['R'][f])); s.sword('女', *G[t]); s.hero('空落', (2.75, 0, 1.0)); p['h'] = s.last.copy()
    s, o = shoot('W2c', -.35, 9.8, .84, 暗=D); c = base('W2c', s, '暗', ('暗',)); X = tip[t - 24:t + 1]; u = np.linspace(0, len(X) - 1, 140); X = CubicSpline(np.arange(len(X)), X)(u); k = X[:, 1] > -.2; cut = int(np.flatnonzero(~k)[0]) if (~k).any() else len(X)
    c.streak(s.px(X[:cut]), 7, 22 * Q, 2.6 * Q, a=.8, fade=(0, .5)); c.raw('W2c_暗'); c.streak(s.px(X[cut:]), 7, 26 * Q, 3. * Q, a=.95, fade=(.4, 1)); fin(c, 'W2c')
def spiral(n, x0, rs, hero, dirn=1, pose='女贴地', gap=1.9, light='暗'):
    p = {}
    def L(s): s.twin('男轴', (x0, 0, 0), dirn < 0); p['m'] = s.last.copy(); s.twin(pose, (x0 + dirn * gap, 0, 0), dirn > 0, swho='女'); p['w'] = s.last.copy(); p['t'] = s.tips[0]; s.hero(hero[0], hero[1], mirror=hero[2])
    s, o = shoot(n, 0, 13.0 if n[-1] == 'a' else 11., .80, **{light: L}); c = base(n, s, light, (light,), a=.5); R = abs(p['t'][0] - x0)
    for k, q in enumerate(rs): X = ring(s.px, (x0, 0), R * q, R * q, 0, 360, .005, 200); c.line(X, 2.2 * Q, (236, 240, 246), .38 if k else .95, (1, 1), taper=False, glow=0 if k else 5 * Q)
    a0 = 0 if dirn > 0 else 180; back = ring(s.px, (x0, 0), R, R, a0 + 150, a0 + 4, .06, 80); c.streak(back, 5, 16 * Q, 2.6 * Q, WHITE, .7); c.raw(f'{n}_{light}'); wax(c, s, [p['m'][4], p['w'][5]], 3.); c.spark(s.px(p['t']), 52 * Q, 20, dirn=90, wide=200); return s, c, p
def W3a(): s, c, p = spiral('W3a', -1.15, (1.,), ('跑', (-3.6, 1.2, 0), False)); fin(c, 'W3a')
def W3b(): s, c, p = spiral('W3b', .35, (1., 1.38), ('跑', (2.1, -.5, 0), True), -1, '女贴地近', 1.45); fin(c, 'W3b')
def W3c():
    p = {}
    def L(s): s.twin('女并刺', (-2.05, .35, .05), swho='女'); p['tw'] = s.tips[0]; p['w'] = s.last.copy(); s.twin('男并刺', (-2.25, 0, 0)); p['t'] = s.tips[0]; p['m'] = s.last.copy(); s.hero('架紧', (.95, 0, 0)); p['h'] = s.last.copy()
    s, o = shoot('W3c', -.6, 9.2, .86, 亮=L); c = base('W3c', s, '亮', ('亮',)); wax(c, s, [p['m'][5], p['w'][5]], 3.); c.raw('W3c_亮'); [c.streak(s.px(np.stack([np.linspace(t[0] - 2.6, t[0] - .05, 30), np.full(30, -.15), np.full(30, t[2])], 1)), 4, 26 * Q, 2.4 * Q, (100, 108, 126), .8) for t in (p['t'], p['tw'])]; x = s.px(p['t']); c.spark(x, 80 * Q); c.star(x, 50 * Q); fin(c, 'W3c')
def W4a():
    p = {}
    def L(s, **k): s.twin('女滑光', (-3.3, 0, 0), True, **k); p['w'] = s.last.copy()
    def D(s, **k): s.twin('男滑影', (1.95, 0, 0), **k); p['m'] = s.last.copy()
    s, o = shoot('W4a', 0, 11.2, 亮=L, 暗=D, 亮人=lambda s: s.hero('架', (.1, -.1, 0), mirror=False), 亮纹=lambda s: L(s, ink=True, blade=False), 暗纹=lambda s: D(s, ink=True, blade=False)); c = Comp(s.plate('亮暗', soft=1.2)); flip(c, 'W4a_亮人', s.gy); wax(c, s, [p['w'][4], [0, .3, 1.42], p['m'][0]]); vanish(c, 'W4a', .20, .22); c.raw('W4a_亮人'); fin(c, 'W4a')
def W4b():
    p = {}
    def L(s, **k): s.twin('女滑光', (-4.3, 0, 0), **k); p['w'] = s.last.copy()
    def D(s, **k): s.twin('男夹', (4.6, 0, 0), True, **k); p['m'] = s.last.copy()
    def Z(s): s.hero('望', (0, -.1, 0), mirror=False)
    s, o = shoot('W4b', 0, 12.6, 亮=L, 暗=D, 亮人=Z, 亮纹=lambda s: L(s, ink=True, blade=False), 暗纹=lambda s: D(s, ink=True, blade=False)); c = Comp(s.plate('亮暗', soft=1.2)); flip(c, 'W4b_亮人', s.gy); vanish(c, 'W4b', .04, .05); a, b, m = p['w'][5], p['m'][4], np.array([-.4, .3, 1.30]); u = np.linspace(0, 1, 40)[:, None]; P = a + (m - a) * u; P[:, 2] -= .42 * 4 * (u * (1 - u))[:, 0]; wax(c, s, P, 2.4); wax(c, s, [m, b], 3.4, glow=7)
    for k in range(5): d = np.linspace(-.05, .05, 2); q = m + (b - m) * (.25 + .15 * k); c.line(s.px([q + [-.5, 0, .10], q + [.4, 0, .10]]), 1.3 * Q, WHITE, .5, (0, 1)); c.line(s.px([q + [-.4, 0, -.10], q + [.5, 0, -.10]]), 1.3 * Q, WHITE, .4, (0, 1))
    c.raw('W4b_亮人'); fin(c, 'W4b')
def W4c():
    p = {}
    def L(s): s.twin('女夹', (-2.75, .2, .05), swho='女'); p['w'] = s.last.copy(); p['tw'] = s.tips[0]; s.hero('架', (.0, 0, 0), mirror=False); p['h'] = s.last.copy()
    def D(s): s.twin('男夹', (3.15, 0, 0), True); p['m'] = s.last.copy(); p['t'] = s.tips[0]
    s, o = shoot('W4c', .1, 10.6, .87, 亮=L, 暗=D); c = base('W4c', s, '亮暗', ('亮', '暗'), soft=1.2); wax(c, s, [p['w'][5], p['m'][5]], a=.9); c.raw('W4c_亮'); c.raw('W4c_暗'); [c.streak(s.px(np.stack([np.linspace(t[0] - k * 2.7, t[0] - k * .1, 30), np.full(30, -.15), t[2] + np.linspace(e, 0, 30)], 1)), 5, 30 * Q, 2.4 * Q, col, .8) for t, k, e, col in ((p['tw'], 1, .8, (100, 108, 126)), (p['t'], -1, .25, WHITE))]; x = s.px(p['t']); c.spark(x, 70 * Q); c.star(x, 48 * Q); fin(c, 'W4c')
def W5a():
    p = {}
    def L(s): s.twin('男缠', (-.36, .06, 0)); p['m'] = s.last.copy(); s.twin('女缠', (.36, -.04, 0), True); p['w'] = s.last.copy()
    def Z(s): s.hero('站', (3.35, 0, 0)); 
    s, o = shoot('W5a', .7, 9.4, .87, 亮=L, 暗人=Z); c = base('W5a', s, '亮暗', ('亮', '暗人'), 1.6, 2.6); T = [coil(a0, a1, r, z0, z1, tn, ph) for a0, a1, r, z0, z1, tn, ph in ((.10, -.08, .66, .75, 2.05, 1.8, 0), (-.06, .10, .56, 1.95, .95, 1.4, 2.2), (0, 0, .78, 1.2, 1.75, 1.1, 4.2))]
    def half(front):
        for X in T:
            f = X[:, 1] < 0 if front else X[:, 1] >= 0; k = np.flatnonzero(np.diff(f.astype(int))) + 1
            for a in np.split(np.arange(len(X)), k):
                if f[a[0]] and len(a) > 2: wax(c, s, X[a], 2.6)
    half(False); c.raw('W5a_亮'); half(True); c.raw('W5a_暗人'); [c.streak(ring(s.px, (0, 0), r, r, a, a + 130, z, 60), 4, 18 * Q, 2.2 * Q, (110, 118, 134), .7) for r, a, z in ((1.25, 170, .35), (1.05, -30, 1.2), (1.35, 200, .1))]; fin(c, 'W5a')
TALL = 2.594 / 2.497      # 拼成一个人的时候，她放大到和他一样高
LEFT = lambda n, th: (lambda P, h: (P - h[1]) @ np.array([-np.sin(np.radians(th)), np.cos(np.radians(th)), 0]) > 0)
def W5b():
    p = {}
    def D(s): s.twin('合静', (0, 0, 0), who='女', cut=lambda P, h: P[:, 0] <= .004, swho='女', k=TALL); p['t'] = s.tips[0]; s.hero('站', (-2.55, -.1, 0), mirror=False)
    def L(s): s.twin('合静', (0, 0, 0), who='男', cut=lambda P, h: P[:, 0] > 0., blade=False)
    s, o = shoot('W5b', 0, 7.6, .89, 暗=D, 亮=L); c = base('W5b', s, '暗亮', ('暗', '亮'), 0, .10); c.raw('W5b_亮'); c.raw('W5b_暗'); x = s.px(p['t']); c.line([x + [0, 20 * Q], [x[0], -5]], 2.2 * Q, WHITE, .9, (1, .7), taper=False, glow=9 * Q); fin(c, 'W5b', .4)
def W5c():
    p = {}
    def D(s): s.twin('合斩', (-2.35, 0, 0), who='女', cut=lambda P, h: ~LEFT('', -50)(P, h), swho='男', k=TALL); p['t'] = s.tips[0]; s.twin('合斩', (-2.35, 0, 0), who='男', cut=LEFT('', -50), blade=False); s.hero('架紧', (1.15, 0, 0)); p['h'] = s.last.copy()
    s, o = shoot('W5c', -.3, 9.6, .87, 暗=D); c = base('W5c', s, '暗', ('暗',), dim=.62); x = s.px(p['t'] - [.25, .2, 0]); a = np.radians(-4); d = np.array([np.cos(a), -np.sin(a)]); c.line([x - d * 900 * Q, x + d * 900 * Q], 7 * Q, WHITE, 1., (.0, 1.), taper=False, glow=16 * Q); c.raw('W5c_暗'); c.line([x - d * 330 * Q, x + d * 900 * Q], 4.5 * Q, (255, 255, 255), 1., (.15, 1.), taper=False, glow=12 * Q); c.spark(x, 95 * Q, 36); c.star(x, 56 * Q); fin(c, 'W5c')
def W5d():
    p = {}
    def D(s): s.twin('女崩', (-2.9, 0, 0)); p['w'] = s.last.copy(); s.hero('斜砍', (-1.35, -.45, 0))
    def L(s): s.twin('男崩', (3.0, 0, 0), True); p['m'] = s.last.copy(); [thorn(s, (x, y, -.02), h, k, ph, sd) for x, y, h, k, ph, sd in ((.0, .5, 3.9, False, 0, 1), (.0, .5, 3.6, True, np.pi, 2), (-1.0, .9, 2.2, True, 1., 3), (-1.0, .9, 1.9, False, 4., 4), (1.05, .8, 2.4, False, 2., 5), (1.05, .8, 2.0, True, 5., 6))]
    s, o = shoot('W5d', 0, 11.2, .87, 亮=L, 暗=D); c = base('W5d', s, '暗亮', ('亮', '暗'), 0, 1.); q = s.px([0, 0, 0]); c.raw('W5d_亮'); c.raw('W5d_暗'); u = np.linspace(0, 1, 30)[:, None]
    for a, sd in ((p['w'][5], -1), (p['m'][5], 1)): P = a + (np.array([sd * .5, 0, 1.2]) - a) * u; P[:, 2] += .35 * np.sin(u[:, 0] * 9) * u[:, 0]; wax(c, s, P, 2.4)
    dust(c, q, 330 * Q, 34 * Q, .5, (200, 206, 218)); fin(c, 'W5d')
if __name__ == '__main__':
    import time
    for n in [a for a in sys.argv[1:] if a != 'lo'] or [k for k in sorted(globals()) if k[0] == 'W' and len(k) == 3]: t = time.time(); globals()[n](); print(n, round(time.time() - t, 1), flush=True)
