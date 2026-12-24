"""会动的样片：双影「抛接」。python anim_wtoss.py her|him|hero|pose [步长 起 止]|clip 起 止 [步长]"""
import os, sys, time, numpy as np, where, twin_rig as T
B = where.OUT; E = dict; FPS, DUR = 24, 3.2; NF = int(DUR * FPS); TK = 194
T_UP, T_DIVE, T_CATCH = 14, 68, 92; PV = np.array([-.81, 0, 0])      # 他打转的那一点
FALL = tuple(np.round(np.linspace(73, T_CATCH, 7)[1:], 1)); LEGS, REACH, TILT = 1.19, 1.385, 20.; Z_DIVE = 2.51; LEAN = 22.      # 她胯到脚踝、胯到握剑的手（胳膊举过头）、被抡起来时头比脚低几度；扎下来那一刻胯多高；他接住脚踝时剑往他那边歪几度
sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0.), 1.))
def herm(t, a, b, p, q, v=0., w=0.): h = b - a; u = min(max((t - a) / h, 0.), 1.); return p * (2 * u ** 3 - 3 * u * u + 1) + v * h * (u ** 3 - 2 * u * u + u) + q * (3 * u * u - 2 * u ** 3) + w * h * (u ** 3 - u * u)
O0 = 12.8
def theta(t):
    """抡到多少度：接住那一刻起，8 格提到最快，一圈以后慢下来，停在整两圈。"""
    t -= T_CATCH
    if t < 0: return 0.
    if t < 8: return O0 * t * t / 16
    if t < 32: return O0 * (t - 4)
    r = 720 - O0 * 28; T_ = 2 * r / O0; s = min(t - 32, T_); return O0 * 28 + O0 * s - O0 * s * s / (2 * T_)
def rzv(a, v): a = np.radians(a); c, s = np.cos(a), np.sin(a); return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])
def lerp(T, V, t): return tuple(np.interp(t, T, [v[k] for v in V]) for k in range(len(V[0])))
def him_move(b):
    from engine import Move; from moves_flow1 import K; from taper_math import Feet
    m = Move(b, '抛接_他', TK); m.silk = .6; m.turn = (theta, PV); arm = T.arm('男'); R_ = lambda *a: arm('R', *a); L_ = lambda *a: arm('L', *a); st = T.stride('男'); X = lambda x: PV[0] + (x - PV[0]) * st      # 腿比裁缝短一点，步子跟着缩
    def k(t, **q):
        if 'p' in q: q['p'] = (X(q['p'][0]), T.high('男', q['p'][1]))
        K(m, t, **q)
    k(0, p=(-2.24, 1.08), yaw=-30, lean=18, roll=0, tor=(16, 0, 0), look=(0, 26, 1), ptR=1., ptL=0., kneeL=12, kneeR=6); k(6, p=(-2.27, 1.00), lean=23, tor=(20, 0, 0), look=(0, 34, 1)); k(T_UP, p=(-2.22, 1.60), lean=-6, tor=(-24, 0, 0), look=(0, 60, 1), ptL=.5); k(20, p=(-2.27, 1.58), lean=-12, tor=(-27, 0, 0), look=(0, 66, 1), ptL=.2)
    k(33, p=(-2.22, 1.50), lean=0, tor=(-10, 0, 0), look=(0, 52, 1), ptL=0.); k(45, p=(-1.96, 1.38), lean=20, tor=(2, 0, -6), look=(0, 30, 1)); k(57, p=(-1.52, 1.20), lean=14, tor=(0, 0, -2), look=(0, 34, 1)); k(69, p=(-1.08, .90), lean=-4, tor=(-4, 0, 0), look=(0, 34, 1), kneeL=16); k(79, p=(-.86, .77), lean=-13, yaw=-25)
    k(T_CATCH, p=(-.81, .74), yaw=-20, lean=-12, tor=(-2, 0, 0), look=(0, 10, 1), kneeL=18, kneeR=8); k(98, p=(-.90, .84), yaw=-12, lean=-20, tor=(-2, 0, 0), look=(0, 4, 1)); k(106, p=(-.98, 1.02), yaw=-6, lean=-27, tor=(0, 0, 0), look=(0, 2, 1), kneeR=20, kneeL=24, ptR=.3); k(122, p=(-.98, 1.08), yaw=-6, lean=-27, tor=(0, 0, 0)); k(136, p=(-.86, 1.24), yaw=-12, lean=-8, tor=(4, 0, 0), look=(0, 14, 1), ptR=.6); k(150, p=(-.81, 1.46), yaw=-28, lean=0, tor=(-4, 0, 0), look=(0, 4, 1), kneeR=6, kneeL=8, ptR=1.); k(166, p=(-.81, 1.56), yaw=-36, lean=-2, tor=(-8, 0, -2), look=(0, 0, 1)); k(TK - 1, p=(-.81, 1.58), yaw=-38, lean=0, tor=(-8, 0, -4))
    OP, SF, GR = E(open=1.), E(open=.6), E(open=.3)
    m.hand_free('R', [(0, R_(-40, -4, .90), (.9, .3, .1), (0, 0, 1)), (6, R_(-44, -4, .90), (.9, .3, .0), (0, 0, 1)), (T_UP, R_(68, 4, 1.03), (.4, 0, .9), (.7, 0, .6)), (22, R_(74, 8, 1.03), (.3, 0, .95), (.7, 0, .6)), (36, R_(20, 40, .98), (.6, -.4, .4), (.2, .2, -.9)), (52, R_(-24, 96, .98), (-.2, -.9, -.3), (0, 0, -1)), (70, R_(10, 20, .96), (.7, .2, .5), (.1, .9, .3)), (80, R_(16, -8, .97), (.7, .3, .6), (0, 1, .2)), (T_CATCH, R_(2, -13, .97), (.7, .3, .6), (0, 1, .2)), (98, R_(-14, -14, 1.), (.8, .3, .5), (0, 1, .2)), (124, R_(-20, -14, 1.), (.8, .3, .5), (0, 1, .2)), (136, R_(-44, -10, .97), (.6, .3, -.6), (0, 1, 0)), (146, R_(-30, 6, .92), (.8, .3, -.2), (.1, .9, .1)), (158, R_(4, 0, .92), (.9, .3, .1), (.1, .9, .2)), (TK, R_(-4, 4, .92), (.9, .3, .1), (.1, .9, .2))])
    m.hand_free('L', [(0, L_(-40, -4, .90), (.9, -.3, .1), (0, 0, 1)), (6, L_(-44, -4, .90), (.9, -.3, .0), (0, 0, 1)), (T_UP, L_(72, 12, 1.02), (.2, .1, .95), (.7, 0, .6)), (22, L_(78, 16, 1.02), (.2, .1, .95), (.7, 0, .6)), (36, L_(34, 50, .98), (.6, .4, .5), (.2, -.2, -.9)), (52, L_(16, 40, .98), (.8, .3, .4), (.2, 0, -.9)), (70, L_(18, 14, .96), (.7, -.2, .5), (.1, -.9, .3)), (80, L_(18, -8, .97), (.7, -.3, .6), (0, -1, .2)), (T_CATCH, L_(2, -13, .97), (.7, -.3, .6), (0, -1, .2)), (98, L_(-14, -14, 1.), (.8, -.3, .5), (0, -1, .2)), (124, L_(-20, -14, 1.), (.8, -.3, .5), (0, -1, .2)), (136, L_(-44, -10, .97), (.6, -.3, -.6), (0, -1, 0)), (148, L_(-20, 30, .95), (.8, .1, -.2), (0, -.6, -.8)), (160, L_(-4, 70, .98), (.4, .8, -.1), (0, 0, -1)), (TK, L_(-24, 104, .98), (-.2, .9, -.4), (0, 0, -1))])
    for sd in 'RL': m.shape[sd] = [(0, SF), (T_UP, OP), (60, SF), (T_CATCH - 4, OP), (T_CATCH + 1, E(open=.15)), (132, E(open=.15)), (140, SF), (TK, SF)]; m.show[sd] = [(0, 0)]; m.key(0, **{'w' + sd: 0.})
    r, l = T.toe('男', 'R'), T.toe('男', 'L'); R, L = m.feet['R'], m.feet['L'] = Feet(X(-2.68), -.10, -34 + r), Feet(X(-1.96), .10, -10 + l); spin = lambda t, x, y, w: (*(rzv(theta(t), np.array([X(x), y, 0]) - PV) + PV)[:2], w + theta(t))
    def ride(P): T_ = [p[0] for p in P]; return lambda t: spin(t, *(float(np.interp(sm(0, 1, np.interp(t, T_, np.arange(len(T_))) % 1) + np.interp(t, T_, np.arange(len(T_))) // 1, np.arange(len(T_)), [p[c] for p in P])) for c in (1, 2, 3)))      # 脚跟着人转：先跪着，再蹲开，最后收拢站直
    R.plant(32).step(47, X(-1.66), -.12, -22 + r, lift=.08, toe=24).plant(56).slide(T_CATCH - 2, X(-1.57), -.12, -24 + r, p=1.2).ride(TK, ride([(94, -1.57, -.12, -24 + r), (108, -1.22, -.26, -34 + r), (134, -1.22, -.26, -34 + r), (158, -1.06, -.09, -40 + r)])); L.plant(42).step(59, X(-.72), .10, -4 + l, lift=.09, toe=-10).slide(T_CATCH - 2, X(-.21), .10, -4 + l, p=1.4).ride(TK, ride([(94, -.21, .10, -4 + l), (108, -.42, .24, 4 + l), (134, -.42, .24, 4 + l), (158, -.70, .05, -20 + l)])); return m
class Path:
    """她的胯走哪（世界坐标，米）、身子翻多少度、握剑的手离胯多远。hold(t) = 他两只手抓着的地方。
    抛上去 → 直扎 → 剑扎在地里当支点，两条腿朝他倒过去 → 他抓住脚踝，把剑拔出来抡一圈 → 放下来站好。"""
    def __init__(s, hold):
        s.hold = hold; h = hold(T_CATCH); a = np.radians(LEAN); s.gz = T.TIP * np.cos(a) - .27; dz = h[2] - s.gz; dx = np.sqrt((LEGS + REACH) ** 2 - dz * dz); s.x = h[0] + dx + T.TIP * np.sin(a); s.end = 180 - np.degrees(np.arcsin(dz / (LEGS + REACH)))      # 剑扎在哪；接住那一刻身子朝哪
    def fall(s, t):
        """扎进去以后，剑歪了多少、身子从手往脚的方向（90 = 倒立）。"""
        u = np.clip((t - 73) / (T_CATCH - 73.), 0, 1); return LEAN * u ** 1.7, 90 + (s.end - 90) * u ** 1.6
    def low(s, t): return s.end - 180 + (TILT + 180 - s.end) * sm(T_CATCH, T_CATCH + 10, t)      # 抡的时候头往下压
    def out(s, t): return rzv(theta(t), np.array([np.cos(np.radians(s.low(t))), 0, -np.sin(np.radians(s.low(t)))]))
    def __call__(s, t):
        if t < 50: k = (t - T_UP) / 36.; return np.array([herm(t, T_UP, 50, -1.93, s.x - .62, .10, .06), 0, 4.12 + .74 * (1 - ((t - 42) / 28.) ** 2)])      # 最高的时候整个人还在画面里
        if t < T_DIVE: u = (t - 50) / 18.; return np.array([s.x - .62 * (1 - u) ** 1.7, 0, 4.80 + (Z_DIVE - 4.80) * u ** 1.9])
        if t < 73: return np.array([s.x, 0, Z_DIVE - .10 * np.sin(np.pi * .5 * (t - T_DIVE) / 5.)])
        if t < T_CATCH: a, b = np.radians(s.fall(t)); g = np.array([s.x - T.TIP * np.sin(a), 0, T.TIP * np.cos(a) - .27]); return g + REACH * np.array([np.cos(b), 0, np.sin(b)])
        h = s.hold(t) + LEGS * s.out(t); u = sm(127, 152, t); r = rzv(-theta(t), h - PV); return rzv(theta(t), np.array([r[0] + (.83 - r[0]) * u, r[1] * (1 - u), r[2] + (T.high('女', 1.62) - r[2]) * u])) + PV
    def flips(s): return [(0, 0), (8, 2), (T_UP, -14), (20, -96), (52, -800), (59, -900), (T_DIVE, -904), (73, -904)] + [(t, 270 - s.fall(t)[1] - 1080) for t in FALL] + [(t, 90 + s.low(t) - 1080) for t in (98, 104, 122)] + [(136, -1030), (152, -1080), (TK, -1080)]
def her_move(b, pal, hold, fix=None):
    from engine import Move; from moves_flow1 import K; from taper_math import Feet, wheel
    from scipy.interpolate import PchipInterpolator as PC
    m = Move(b, '抛接_她', TK, hits=(T_DIVE,)); m.silk = 1.; m.turn = (theta, PV); arm = T.arm('女'); R_ = lambda *a: arm('R', *a); L_ = lambda *a: arm('L', *a); tt = sorted(set(list(range(0, TK, 2)) + [T_DIVE, 73])); path = Path(hold); fl = PC(*map(np.array, zip(*[(float(a), float(c)) for a, c in path.flips()])))
    for t in tt:
        p = path(t) if t >= T_UP else pal(t) + [0, 0, 1.02 + .40 * sm(4, T_UP, t)]
        if fix is not None: p = p + fix(t)
        p = rzv(-theta(t), p - PV) + PV; K(m, t, p=(p[0], p[2], p[1]), flip=float(fl(t)))
    k = lambda t, **q: K(m, t, **q); C = 1080
    a0 = PC([0, 10, 22, 44, 56, TK], [206, 214, 176, 120, 86, 86]); [k(t, thR=float(a0(t) - fl(t))) for t in range(0, 60, 2)]
    k(0, yaw=-40, lean=8, roll=0, tor=(4, 0, 0), look=(0, 14, 1), nR=wheel(8), gripR=R_(-30, 100, .98), nL=wheel(0), thL=0.); k(8, lean=4, tor=(0, 0, 0), look=(0, 34, 1)); k(T_UP, yaw=-44, lean=-10, tor=(-22, 0, 0), look=(0, 20, 1), gripR=R_(10, 80, 1.)); k(24, lean=-4, tor=(14, 0, 0), look=(0, 0, 0.), gripR=R_(30, 30, .9), nR=wheel(6)); k(42, lean=0, tor=(12, 0, 0), look=(0, 0, 0.), yaw=-44, gripR=R_(60, 14, .96))
    k(56, yaw=-150, tor=(-8, 0, 0), nR=wheel(4)); k(T_DIVE, yaw=-390, tor=(-10, 0, 0), look=(0, 0, 0.), nR=wheel(4), thR=-90 + C); k(74, yaw=-392, tor=(-14, 0, 0), thR=-90 + C)
    def grip(t):
        if t < 73: return np.array([.06, -.04, -REACH])
        off = 0. if fix is None else rzv(-theta(t), fix(t)) * (1 - sm(T_CATCH + 1, T_CATCH + 7, t))      # 为了让脚踝落进他手里，胯挪过：手上扣回来，剑还在原来那个眼里
        if t <= T_CATCH: a = np.radians(path.fall(t)[1]); return np.array([-REACH * np.cos(a), -.04, -REACH * np.sin(a)]) - off
        u = sm(T_CATCH, T_CATCH + 8, t); a = np.radians(path.end); return np.array([-REACH * np.cos(a), -.04, -REACH * np.sin(a)]) * (1 - u) + np.array([1.27, -.06, -.50]) * u - off
    tight = [*range(56, 73, 2), 73, *FALL, 95, 98, 102, 110, 122]; [m.hands_at(t, 'R', *grip(t)) for t in tight]
    [k(t, thR=-90 + path.fall(t)[0] + C) for t in FALL]; k(94, thR=-60 + C); k(96, thR=-42 + C); k(99, thR=-24 + C); k(103, thR=-18 + C); k(122, thR=-18 + C)
    lay = dict(yaw=-384, lean=0, roll=0, tor=(-12, 0, 0), look=(0, 0, 0.)); k(T_CATCH, nR=wheel(10), **lay); k(102, nR=wheel(30), **dict(lay, tor=(-16, 0, 0))); k(122, nR=wheel(30), **dict(lay, tor=(-16, 0, 0)))
    k(136, yaw=-392, tor=(-20, 0, 0), look=(0, 6, .6), nR=wheel(50), thR=40 + C, gripR=R_(40, 40, 1.)); k(152, yaw=-404, lean=-8, tor=(-18, 0, 2), look=(0, 4, 1), tiltH=6, nR=wheel(20), thR=128 + C, gripR=R_(38, 84, 1.)); k(174, yaw=-404, lean=-4, tor=(-14, 0, 0), look=(0, 3, 1), tiltH=8, nR=wheel(12), thR=196 + C, gripR=R_(-38, 104, .98)); k(TK - 1, thR=200 + C, look=(0, 3, 1))
    fr = [(0, L_(16, 84, .98), (.2, .9, .3), (0, 0, -1)), (T_UP, L_(40, 60, 1.), (.4, .6, .6), (0, 0, -1)), (24, L_(-20, -10, .66), (.6, -.6, 0), (-.4, 0, -.8)), (44, L_(20, -8, .70), (.6, -.5, .4), (-.4, 0, -.8))]
    for t in (57, 62, T_DIVE, 73, *FALL, 95, 98, 102, 110, 122):      # 左手攥在右手下头
        a = np.radians(float(np.interp(t, [73, T_CATCH, 99, 122], [-90, -90 + LEAN, -22, -18]))); m.hands_at(t, 'L', *(grip(t) - .13 * np.array([np.cos(a), 0, np.sin(a)]) + [0, .09, 0])); fr.append((t, [q for q in m.keys['gripL'] if q[0] == t][0][1], (np.cos(a) * .3 + .1, -.5, np.sin(a)), (0, -1, 0)))
    fr += [(146, L_(40, 60, 1.), (.5, .6, .6), (0, 0, -1)), (176, L_(6, 40, .98), (.8, .4, .1), (0, .3, -1)), (TK, L_(4, 34, .98), (.8, .3, .1), (0, .3, -1))]
    m.hand_free('L', fr); m.shape['L'] = [(0, E(open=1.)), (50, E(open=.6)), (57, E(open=.1)), (124, E(open=.1)), (138, E(open=1.))]; m.show['L'] = [(0, 0)]; m.key(0, wL=0.)
    x0 = .02; r, l = T.toe('女', 'R'), T.toe('女', 'L'); q = lambda t, a, w: (lambda v: (v[0], v[1], w + theta(t)))(rzv(theta(t), np.array([*a, 0]) - PV) + PV)
    m.feet['R'] = Feet(-1.9, -.1, -30).air(152, *q(152, (x0 - .10, -.05), -30 + r)).ride(TK, lambda t: q(t, (x0 - .10, -.05), -30 + r)); m.feet['L'] = Feet(-1.9, .1, -8).air(156, *q(156, (x0 + .16, .04), -8 + l)).ride(TK, lambda t: q(t, (x0 + .16, .04), -8 + l))
    for t, a, c in ((0, (52, 6, 96, 6), (64, 6, 104, 6)), (6, (56, 6, 104, 6), (68, 6, 112, 6)), (T_UP, (4, 3, 6, 50), (12, 3, 12, 50)), (22, (84, 8, 116, 60), (100, 8, 120, 60)), (46, (88, 8, 120, 60), (102, 8, 122, 60)), (58, (6, 3, 10, 62), (-4, 3, 30, 62)), (T_DIVE, (4, 3, 6, 62), (-10, 3, 26, 62)), (76, (-4, 2, 10, 62), (-14, 3, 24, 62)), (T_CATCH, (-2, 1, 3, 58), (-2, 1, 3, 58)), (98, (-2, 1, 3, 58), (-2, 1, 3, 58)), (124, (-2, 1, 3, 58), (-2, 1, 3, 58)), (138, (0, 4, 14, 60), (24, 4, 60, 60)), (152, (4, 4, 6, 50), (30, 4, 50, 56))): m.key(t, legR=a, legL=c)
    m.key(146, ptR=1., ptL=1.); m.key(TK - 1, ptR=1., ptL=1.); return m
def save(m, r, who, t0):
    """每张画面存骨头（h、R），网格等渲的时候再蒙；剑、脚、手心每个 tick 都存。"""
    i = r.i; F = m.frames; at = [F[min(int(round(f * 60 / FPS)), len(F) - 1)] for f in range(NF)]; pt = lambda L, n: np.array([[q['h'][i[k]] for k in n] for q in L]); o = E(h=np.array([q['h'] for q in at], 'f4'), R=np.array([q['R'] for q in at], 'f4'), P=pt(at, ('head', 'hips', 'hand_R', 'hand_L', 'foot_R', 'foot_L')))
    q = [f['blade']['R'] for f in F]; o['G'] = np.array([np.stack([a['G'], a['M'][:, 1], a['M'][:, 2]]) for a in q]); o['foot'] = pt(F, ('foot_R', 'foot_L')); o['palm'] = pt(F, ('hand_R', 'hand_L', 'mid1_R', 'mid1_L')); np.savez(f'{B}pose/wtoss_{who}.npz', **o); print(who, NF, round(time.time() - t0, 1), 's', flush=True)
def him(): from engine import Body; r = T.use('男'); t0 = time.time(); m = him_move(Body(r)); m.build(); save(m, r, '男', t0)
def her():
    from engine import Body; r = T.use('女'); b = Body(r); t0 = time.time(); i = r.i; pm = np.load(B + 'pose/wtoss_男.npz')['palm']; at = lambda t: pm[int(min(round(t), len(pm) - 1))]; pal = lambda t: at(t)[:2].mean(0) + [.06, 0, .05]; hold = lambda t: at(t).mean(0); fix = None; print('剑扎在', round(Path(hold).x, 2), '接住时手在', hold(T_CATCH).round(2))
    ank = lambda m, t: np.mean([m.frames[t]['h'][i[n]] for n in ('foot_R', 'foot_L')], 0); A, B_ = T_CATCH - 1, 124
    for q in range(4):      # 头十几格她踩在他手心上；接住以后脚踝一直在他手里：每算一遍量一遍差多少，挪过去
        m = her_move(b, pal, hold, fix); m.build(cloth=q == 3); e = np.array([pal(t) + [.02, 0, .09] - ank(m, t) for t in range(T_UP + 1)]); e[:, 1] = 0; g = np.array([rzv(-theta(t), hold(t) - ank(m, t)) for t in range(A, B_ + 1)]); print(q, '脚离手心', np.abs(e).max(0).round(3), '脚踝离手', np.linalg.norm(g, axis=1)[1:].max().round(3), round(time.time() - t0, 1), flush=True); f0 = fix
        fix = lambda t, e=e, g=g, f0=f0: e[int(min(t, T_UP))] * (1 - sm(T_UP, T_UP + 14, t)) + rzv(theta(t), g[int(np.clip(round(t) - A, 0, B_ - A))]) * sm(A - 5, A, t) * (1 - sm(B_, B_ + 8, t)) + (0 if f0 is None else f0(t))
    save(m, r, '女', t0)
def hero():
    from anim_hero import hero_clip
    X0 = 2.62; foot = {'R': (-.12, -.12, -30, [('plant', 46), ('air', 73, -1.97), ('plant', 111), ('air', 133, -.36), ('plant', 260)]), 'L': (.10, .12, -4, [('plant', 50), ('air', 70, -1.27), ('plant', 109), ('air', 136, .32), ('plant', 260)])}
    K = [(0, '望', 0, 0, E(look=(0, 6, 1))), (14, '望', 0, 0, E(look=(0, 26, 1))), (34, '望', 0, 0, E(look=(0, 40, 1))), (45, '架', -.06, 0, E(z=.62, lean=20, look=(0, 40, 1))), (52, '后跳', -.45, 0, E(z=1.02, look=(0, 36, 1))), (60, '后跳', -.98, 0, E(z=1.20, look=(0, 20, 1))), (72, '架', -1.45, 0, E(z=.58)), (84, '架', -1.49, 0, E(z=.66)), (104, '架', -1.49, 0, E(z=.56, lean=26)), (113, '空落', -1.16, 0, E(z=1.45)), (122, '空落', -.62, 0, E(z=1.92)), (131, '空落', -.08, 0, E(z=1.35)), (137, '架', .14, 0, E(z=.56)), (148, '架', .15, 0, E(z=.66)), (TK - 1, '架', .15, 0, {})]
    o = hero_clip('抛接', TK, foot, K, [i * 60 / FPS for i in range(NF)]); mv = lambda V: V * np.array([-1, 1, 1], 'f4') + np.array([X0, 0, 0], 'f4'); np.savez(B + 'pose/wtoss_hero.npz', V=np.array([mv(a[0]) for a in o]), S=np.array([mv(a[1]) for a in o]), p=np.array([mv(a[2]) for a in o])); print(len(o))
if __name__ == '__main__' and sys.argv[1] in ('her', 'him', 'hero'): dict(her=her, him=him, hero=hero)[sys.argv[1]]()
if __name__ == '__main__' and sys.argv[1] == 'pose':
    from flat import view, sheet; w, m, g = (np.load(f'{B}pose/wtoss_{q}.npz') for q in ('女', '男', 'hero')); hr = dict(np.load(B + 'pose/hero.npz')); sw = np.load(T.D + '剑女.npz'); ims = []; a = [int(q) for q in sys.argv[2:]] + [3, 0, NF][len(sys.argv) - 2:]; G = w['G']
    for i in range(a[1], a[2], a[0]):
        o, u, z = G[min(int(round(i * 2.5)), len(G) - 1)]; ims.append(view([*((T.skin(q, k['h'][i], k['R'][i])[0], T.data(q)['F'], np.array([c])) for q, k, c in (('男', m, (.30, .31, .34)), ('女', w, (.92, .92, .90)))), (o + sw['V'] @ np.stack([np.cross(u, z), u, z]), sw['F'], np.array([[1., .85, .4]])), (g['V'][i], hr['T'], np.array([[.12, .12, .12]])), (g['S'][i], hr['ST'], np.array([[.9, .9, .9]]))], 400, 280, 40, -4.6, -.25, note=f'{i / FPS:.2f}'))
    print(sheet(ims, 5, B + 'pose/wtoss.jpg'))

def clip(i0, i1, step=1):
    import rend; from twin_rend import Hall, flip; from rend import HERO, lin; from comp import Comp, ring, dust, crack, WHITE, WARM; from anim_tlijian import shaken
    W, H, SP, Q = 896, 560, 8, .8; w, m, g = (dict(np.load(f'{B}pose/wtoss_{q}.npz')) for q in ('女', '男', 'hero')); hd = rend.npz('hero'); ids = sorted(HERO); GV, GS, G, PM, GP = g['V'], g['S'], w['G'], m['palm'], g['p']; TIP = G[:, 0] + G[:, 1] * T.TIP; os.makedirs(B + 'film', exist_ok=True); hit = np.array([TIP[T_DIVE][0], 0, 0])
    for i in range(i0, i1, step):
        t0 = time.time(); t = i * 60 / FPS; J = int(min(round(t), len(TIP) - 1)); n = f'wtoss_{i:03d}'; s = Hall(.15, 11.0, W, H, .90, SP); s.body('男', *T.skin('男', m['h'][i], m['R'][i])); s.body('女', *T.skin('女', w['h'][i], w['R'][i])); s.sword('女', *G[J])
        ms = [s.mat(f'h{k}', col=lin(HERO[k]), rough=.3 if k in (11, 12) else .8, metal=.7 if k in (11, 12) else 0., spec=.5 if k in (11, 12) else .25) for k in ids]
        for V, F, I in ((GV[i], hd['T'], hd['I']), (GS[i], hd['ST'], hd['SI'])): s.add('h', V, F, None, None, True, mi=np.searchsorted(ids, I), mats=ms, smooth=len(F) > 1000)
        s.floor(y0=-4.4); s.lit('暗', 1.12); s.out(n); c = Comp(s.plate('暗', 0., 1.5)); flip(c, n, s.gy, .40); x = s.px(hit); dt = t - T_DIVE
        if dt >= -.5: crack(c, x, 120 * Q * min(1, .6 + max(dt, 0) / 9), 9, sq=.16, a=.95 * (1 - sm(150, 186, t)), w=2.8 * Q)
        def trail(n0, spread, lw, a, near, k=6):
            P = TIP[max(0, J - n0):J + 1]
            if len(P) < 4 or np.linalg.norm(np.diff(P, axis=0), axis=1)[-3:].mean() < .06: return
            u = np.linspace(0, len(P) - 1, 6 * len(P)); P = np.stack([np.interp(u, np.arange(len(P)), P[:, j]) for j in range(3)], 1); K = np.ones(9) / 9; P = np.stack([np.convolve(np.pad(P[:, j], 4, mode='edge'), K, 'valid') for j in range(3)], 1); q = (P[:, 1] <= 0) == near; e = np.flatnonzero(np.diff(np.r_[0, q.astype(int), 0]))
            for q0, q1 in zip(e[::2], e[1::2]):
                if q1 - q0 > 5: c.streak(s.px(P[q0:q1]), k, spread * Q, lw * Q, a=a, fade=(q0 / len(P), q1 / len(P)))
        for near in (False, True):
            if 16 < t < 60: trail(7, 20, 2.8, .8, near, 5)
            if T_CATCH - 2 < t < T_CATCH + 50: trail(9, 24, 3.4, 1., near)
            if not near: c.raw(n)
        if 11 < t < 27:      # 抛出去那一下，手心往上带起来的线
            f = sm(11, 15, t) * (1 - sm(18, 27, t)); p = PM[J][:2].mean(0); [c.line(s.px([p + [d, -.1, .1 + .05 * (t - 12)], p + [d * 1.15, -.1, .9 + .09 * (t - 12)]]), 2.6 * Q, WHITE, .8 * f, (.9, 0)) for d in (-.30, -.08, .14, .34)]
        if 55 < t < 76: f = sm(55, 60, t) * (1 - sm(68, 76, t)); z = TIP[J][2]; [c.streak(s.px(np.stack([np.full(30, TIP[J][0] + d), np.full(30, -.1), np.linspace(z + 5.4, z + 2.3 + e, 30)], 1)), 3, 22 * Q, 2.8 * Q, a=.85 * f) for d, e in ((-.32, .4), (.36, .1))]
        if -.5 <= dt < 34:
            f = np.exp(-max(dt, 0) / 9.); e = 1 - np.exp(-max(dt, 0) / 6.); dust(c, x, (80 + 90 * e) * Q, 26 * Q, .5 * f, (170, 176, 190), seed=6); [c.line(ring(s.px, (hit[0], 0), .3 + (1.1 + .5 * k) * e, .3 + (1.1 + .5 * k) * e, 0, 360, .02, 110), (3.2 - .8 * k) * Q, WHITE, .8 * f, (1, 1), taper=False) for k in range(2)]
            if dt < 9: c.spark(x, (62 + 4 * dt) * Q, 24, WARM, dirn=90, wide=150, seed=5)
        if 60 < t < 90: f = sm(60, 66, t) * (1 - sm(80, 90, t)); q = np.interp(t, [60, 86], [-2.2, -1.5]); [dust(c, s.px([q - .35 * k, -.1, .06]), (50 + 16 * k) * Q, 14 * Q, .26 * f, (170, 176, 190), seed=k) for k in range(3)]; [c.line(s.px([[q - 1.5 - d, -.2, z], [q - .3 - d, -.2, z]]), 2.2 * Q, WHITE, .5 * f, (0, .9)) for d, z in ((0, .25), (.25, .55), (.1, .9))]
        dc = t - T_CATCH; k0, k1 = T_CATCH - 1, T_CATCH + 5      # 剑从地里拔出来、贴着地拖出去的那几格
        if 0 <= dc < 10: p = s.px((PM[J][:2].mean(0) + [0, -.2, .05])); c.spark(p, 44 * Q, 14, WHITE, seed=2)
        if k0 <= J < k1 + 5: f = np.exp(-max(J - k1, 0) / 2.5); p = TIP[min(J, k1)] * [1, 1, 0]; c.spark(s.px(p), (84 - 4 * abs(J - k1)) * Q, 26, WARM, dirn=70, wide=130, seed=J); dust(c, s.px([hit[0], 0, .1]), (60 + 9 * (J - k0)) * Q, (16 + 2 * (J - k0)) * Q, .42 * f, (176, 182, 196), seed=11)
        dl = t - 135
        if 0 <= dl < 18: dust(c, s.px([GP[i][5][0], -.1, 0]), 60 * Q, 14 * Q, .3 * np.exp(-dl / 7.), (170, 176, 190), seed=9)
        sh = 8 * np.exp(-max(dt, 0) / 5.) * np.sin(max(dt, .5) * 1.6) * Q if 0 <= dt < 24 else 0.
        shaken(c.vig(.32).im.convert('RGB'), sh, W, H).save(f'{B}film/{n}.jpg', quality=93); print(i, round(time.time() - t0, 1), flush=True)
if __name__ == '__main__' and sys.argv[1] == 'clip': clip(int(sys.argv[2]), min(NF, int(sys.argv[3])), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
