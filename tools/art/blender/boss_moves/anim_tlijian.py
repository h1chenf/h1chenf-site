"""会动的样片：裁缝「立剪」。python anim_tlijian.py her|hero|pose [步长 起 止]|clip 起 止 [步长]"""
import os, sys, time, numpy as np, where
os.environ.setdefault('TAILOR_DATA', where.DATA + 'tailor')
sys.path[:0] = [where.HERE, where.TAILOR]
B = where.OUT; E = dict; FPS, DUR = 24, 3.6; NF = int(DUR * FPS); TK = 220
T_JOIN, T_PLANT, T_PULL, T_REL, T_LAND = 18, 34, 88, 110, 148      # 每秒 60 格
OX, XL, S2, RING = -1.2, 2.32, 1.45, -.385      # 剪子插在哪；她落在剪子前面多远
sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0.), 1.))
def herm(t, a, b, p, q, v=0., w=0.): h = b - a; u = min(max((t - a) / h, 0.), 1.); return p * (2 * u ** 3 - 3 * u * u + 1) + v * h * (u ** 3 - 2 * u * u + u) + q * (3 * u * u - 2 * u ** 3) + w * h * (u ** 3 - u * u)
W_ = 810 / 71.; T2 = 180 / W_
def theta(t):
    """整个人绕着剪子转了多少度。180 = 在剪子左边，360 = 右边（主角头顶）。"""
    if t < 33: return 180.
    if t < 45: return 180 + W_ * (t - 33) ** 2 / 24
    if t < T_REL: return 180 + W_ * 6 + W_ * (t - 45)
    s = min(t - T_REL, T2); return 990 + W_ * s - W_ * s * s / (2 * T2)
def pw(t):
    """胯在哪（剪子插的地方是原点）。"""
    a = np.radians(theta(t))
    if t < 33: return np.array([herm(t, 0, 33, -2.05, -.62, .052, .030), 0, 1.632 + .03 * sm(8, 24, t) - .10 * sm(24, 33, t)])
    if t <= T_REL:
        r = .62 + .62 * sm(32, 49, t) - .89 * sm(T_PULL - 4, T_REL, t); z = 1.562 + .36 * sm(33, 48, t); d = -.17 * np.cos(a) * sm(40, 52, t) * (1 - sm(T_PULL, T_REL, t)); z = herm(t, T_PULL, T_REL, z, 2.25, .0, .0249) if t > T_PULL else z; return np.array([r * np.cos(a), r * np.sin(a), z + d])
    if t <= T_LAND: s = t - T_REL; return np.array([herm(t, T_REL, T_LAND, 0., XL, .0697, .036), herm(t, T_REL, T_LAND, -.35, 0.), 2.25 + .0249 * s - .002763 * s * s / 2])
    return np.array([XL + .03 * sm(148, 151, t) - 1.02 * (1 - np.exp(-max(t - 151, 0) / 13.)), 0, herm(t, 148, 153, 1.20, 1.22, -.02, .0) if t < 153 else 1.22 + .39 * sm(153, 172, t) + .022 * sm(180, 206, t)])
def ow(t):
    """剪子的轴心在哪。"""
    if t < T_PLANT: p = pw(t); u = sm(T_JOIN + 8, T_PLANT, t) ** 1.4; hi = p + [.32, 0, .60 + .16 * sm(T_JOIN - 4, T_JOIN + 7, t)]; return hi * (1 - u) + np.array([0, 0, 1.12]) * u
    return np.array([0, 0, 1.12 if t < T_PULL + 2 else herm(t, T_PULL + 2, T_REL, 1.12, 2.22, 0, .03)])
def rzv(a, v): a = np.radians(a); c, s = np.cos(a), np.sin(a); return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])
def move(b, fix=None):
    from engine import Move; from moves_dance import arm, wheel; from moves_flow1 import K; from taper_math import Feet
    m = Move(b, 'lijian', TK, hits=(T_LAND,)); m.silk = 1.; R_ = lambda *a: arm('R', *a); L_ = lambda *a: arm('L', *a); m.turn = (theta, np.zeros(3))
    def P(t, **k): p = rzv(-theta(t), pw(t)); return K(m, t, p=(p[0], p[2], p[1]), **k)
    for t in [0, 6, 12, 18, 24, 29] + list(range(33, 128, 2)) + [130, 134, 138, 142, 145, 148, 150, 152, 154, 157, 160, 164, 168, 174, 180, 188, 198, 208, 219]: P(t)
    k = lambda t, **q: K(m, t, **q)
    up = 180.
    k(0, yaw=-34 - up, lean=5, roll=0, flip=0, tor=(-10, 0, 0), look=(-up, 3, 1), tiltH=5, ptR=1., ptL=1., kneeR=0, kneeL=0, joint=0., open=3, size=1., R=(R_(-52, 112, .97), wheel(-16), 336), L=(L_(-50, 118, .97), wheel(14), -32))      # 这时候整个人是掉过头来算的，刃的角度左右反着写
    k(11, yaw=-32 - up, lean=2, tor=(-14, 0, 0), look=(-up, 3, 1), joint=0., size=1., R=(R_(34, 84, 1.), wheel(-10), 304), L=(L_(34, 84, 1.), wheel(10), -60))
    k(T_JOIN, yaw=-28 - up, lean=-2, tor=(-18, 0, 0), look=(-up, 4, 1), joint=1., size=S2, jyR=RING, jyL=RING, open=3, R=((.3, 0, .6), wheel(6), 270), L=(L_(70, 30, 1.), wheel(-6), -90))
    k(26, yaw=-24 - up, lean=-4, tor=(-20, 0, 0), look=(-up, 10, 1), open=3)
    k(T_PLANT, yaw=-12 - up, lean=10, roll=0, flip=0, tor=(14, 0, 0), look=(-up, 26, 1), tiltH=0, open=5)
    k(41, yaw=-128, lean=0, flip=-34, tor=(-2, 0, 0), look=(-60, 0, 1), open=13)
    k(49, yaw=-62, lean=0, flip=-74, tor=(-10, 0, 0), look=(0, 0, 1), open=17)
    k(T_PULL - 4, yaw=-58, lean=0, flip=-74, tor=(-10, 0, 0), look=(0, 0, 1), open=17)
    k(T_REL - 9, yaw=-50, lean=0, flip=-26, tor=(-12, 0, 0), look=(0, 0, 1), open=10)
    k(T_REL, yaw=-40, lean=-2, flip=0, tor=(-8, 0, 0), look=(0, 0, 1), joint=1., open=12, size=S2, jyR=RING, jyL=RING, R=((0, 0, 0), wheel(6), 270), L=(L_(20, 20, .9), wheel(-6), -90))
    k(114, joint=.9, open=96, size=1.3); k(118, joint=0., open=150, size=1., yaw=-38, lean=0, tor=(-15, 0, 2), R=(R_(54, 70, 1.), wheel(14), 160), L=(L_(56, 60, 1.), wheel(-10), 44))
    k(123, yaw=-38, lean=4, tor=(-20, 0, 4), look=(0, -4, 1), tiltH=0, size=1., R=(R_(63, 74, 1.), wheel(14), 138), L=(L_(67, 60, 1.), wheel(-10), 66))
    k(130, yaw=-40, lean=8, tor=(-21, 0, 7), look=(0, 6, 1), R=(R_(66, 72, 1.), wheel(14), 132), L=(L_(48, 74, 1.), wheel(-10), 36))
    k(139, yaw=-42, lean=14, tor=(-14, 0, 9), look=(0, 12, 1), R=(R_(66, 58, 1.), wheel(12), 126), L=(L_(-34, 62, .97), wheel(-8), -72))
    k(T_LAND, yaw=-20, lean=24, roll=0, tor=(8, 0, -6), look=(0, 4, 1), tiltH=0, ptR=1., ptL=0., kneeL=14, R=(R_(20, -18, .98), wheel(8), -27), L=(L_(-24, -8, .98), wheel(-8), 27))
    k(151, yaw=-17, lean=25, tor=(10, 0, -8), look=(0, 3, 1), R=(R_(16, -20, .98), wheel(8), -30), L=(L_(-20, -10, .98), wheel(-8), 30))
    k(156, yaw=-44, lean=4, tor=(-10, -6, -4), look=(0, 0, 1), tiltH=8, R=(R_(48, 40, 1.), wheel(12), 72), L=(L_(26, 40, .98), wheel(-10), 44))
    k(163, yaw=-66, lean=-10, roll=-9, tor=(-16, -12, -10), look=(0, 0, 1), tiltH=12, ptR=1., ptL=1., kneeL=8, R=(R_(26, 92, .98), wheel(16), 150), L=(L_(54, 68, .98), wheel(-12), 66))
    k(178, yaw=-64, lean=-6, roll=-6, tor=(-13, -2, 0), look=(0, 3, 1), tiltH=10, R=(R_(-18, 94, .98), wheel(16), 206), L=(L_(10, 76, .98), wheel(-10), 14))
    k(202, yaw=-58, lean=-2, roll=-4, tor=(-8, 8, 8), look=(0, 4, 1), tiltH=8, ptR=1., ptL=0., kneeR=-4, R=(R_(-58, 86, .98), wheel(14), 238), elbR=30, L=(L_(-60, 74, .97), wheel(-8), -66)); k(219, look=(0, 4, 1)); k(160, elbR=0)
    for t in [T_JOIN, 22, 26, 29] + list(range(32, T_REL + 2, 2)):
        o = rzv(-theta(t), ow(t) - pw(t)) + (0 if fix is None else fix(t)); m.hands_at(t, 'R', *o)
    m.key(116, gripR=arm('R', 48, 60, 1.))
    x0 = XL + .10; bk = lambda t: x0 - 1.0 * (1 - np.exp(-max(t - 151, 0) / 13.)); R, L = m.feet['R'], m.feet['L'] = Feet(-2.05 - .07, -.05, -20), Feet(-2.05 + .12, .04, -8)
    fw = lambda dx, dy, w: (lambda t: (pw(t)[0] + dx, dy, w)); R.ride(33, fw(-.07, -.05, -20)).air(150, x0 - .92, -.10, -34); L.ride(31, fw(.12, .04, -8)).air(147, x0 + .38, .04, -6)
    R.plant(152).step(165, bk(170) - .30, -.06, -44, lift=.10, toe=20).plant(186).step(200, bk(220) - .24, -.02, -44, lift=.04, toe=10).plant(TK); L.plant(152).ride(182, lambda t: (bk(t) + .38 - .33 * sm(152, 180, t), .04 - .05 * sm(152, 180, t), -6 - 16 * sm(152, 180, t))).plant(TK)
    for t, a, c in ((34, (4, 6, 30, 40), (10, 6, 40, 40)), (40, (24, 10, 78, 50), (58, 8, 96, 50)), (47, (2, 4, 24, 62), (34, 4, 44, 62)), (53, (-10, 2, 4, 62), (20, 2, 16, 62)), (T_PULL - 2, (-10, 2, 4, 62), (20, 2, 16, 62)), (T_REL - 6, (-6, 4, 20, 62), (52, 4, 92, 60)), (118, (-34, 8, 56, 60), (60, 6, 64, 60)), (126, (-46, 10, 72, 60), (66, 6, 46, 60)), (138, (-44, 8, 40, 60), (56, 6, 22, 40)), (147, (-40, 8, 20, 40), (50, 6, 40, 10))): m.key(t, legR=a, legL=c)
    return m
def her():
    from engine import Rig, Body; import moves_dance; r = Rig(); b = Body(r); t0 = time.time(); fix = None
    for q in range(3):      # 剪子插着的时候轴心不许晃：量一遍差多少，补回去
        m = move(b, fix); m.build(cloth=q == 2); T = np.arange(T_JOIN, T_REL + 1); O = np.array([(m.frames[t]['blade']['R']['o'], m.frames[t]['blade']['R']['M'][:, 1]) for t in T])
        G = np.array([m.control(float(t))['hand']['R']['O'] for t in T]); e = np.array([rzv(-theta(t), ow(t) - g) for t, g in zip(T, G)]); print(q, '轴心差', np.abs(e).max(0).round(3), round(time.time() - t0, 1), 's', flush=True); f0 = fix; fix = (lambda t, e=e, f0=f0: e[int(min(max(t - T_JOIN, 0), len(e) - 1))] + (0 if f0 is None else f0(t)))
    V, BL, PT = [], [], []; i = r.i
    for f in range(NF):
        st = m.frames[min(int(round(f * 60 / FPS)), len(m.frames) - 1)]; H = st['h']; V.append((r.skin(H, st['R']) + [OX, 0, 0]).astype('f4')); BL.append([np.r_[st['blade'][s]['o'] + [OX, 0, 0], st['blade'][s]['M'].ravel(), st['blade'][s]['s']] for s in 'RL']); PT.append(np.array([H[i[n]] for n in ('head', 'hips', 'hand_R', 'hand_L', 'foot_R', 'foot_L')]) + [OX, 0, 0])
    al = m.frames; tp = np.array([[al[t]['blade'][s]['o'] + al[t]['blade'][s]['M'][:, 1] * 1.045 * al[t]['blade'][s]['s'] + [OX, 0, 0] for s in 'RL'] for t in range(len(al))]); ft = np.array([[al[t]['h'][i['foot_' + s]] + [OX, 0, 0] for s in 'RL'] for t in range(len(al))])
    np.savez(B + 'pose/tlijian_her.npz', V=np.array(V), B=np.array(BL), P=np.array(PT), tip=tp, foot=ft); print(len(V), round(time.time() - t0, 1), 's')
def hero():
    from anim_hero import hero_clip, strip
    foot = {'R': (-.46, -.15, -38, [('plant', 101), ('air', 125, -2.14), ('plant', T_LAND), ('slide', 170, -2.56), ('plant', 240)]), 'L': (.20, .10, 0, [('plant', 105), ('air', 122, -1.42), ('plant', T_LAND), ('slide', 170, -1.86), ('plant', 240)])}
    K = [(0, '架', 0, 0, {}), (24, '架', 0, 0, E(look=(0, 12, 1))), (36, '架', -.02, 0, E(z=.70, look=(0, 18, 1))), (45, '低头', -.02, 0, {}), (54, '低头', -.04, 0, {}), (64, '低头', -.04, 0, E(z=.66, look=(0, 10, 1))), (76, '低头', -.04, 0, {}), (86, '低头', -.06, 0, {}), (98, '架', -.02, 0, E(z=.58, lean=22, look=(0, 30, 1))), (104, '后跳', -.35, 0, E(z=.95)), (113, '后跳', -.98, 0, E(z=1.22, look=(0, 26, 1))), (124, '架', -1.58, 0, E(z=.60, look=(0, 26, 1))), (136, '架', -1.62, 0, E(z=.70, look=(0, 22, 1))), (T_LAND, '架', -1.62, 0, E(z=.62)), (153, '架', -1.74, 0, E(z=.56, lean=14)), (168, '架', -2.03, 0, E(z=.62)), (200, '架', -2.05, 0, {}), (219, '架', -2.05, 0, {})]
    o = hero_clip('立剪', TK, foot, K, [i * 60 / FPS for i in range(NF)]); mv = lambda V: V * np.array([-1, 1, 1], 'f4') + np.array([1.35, 0, 0], 'f4')
    np.savez(B + 'pose/tlijian_hero.npz', V=np.array([mv(q[0]) for q in o]), S=np.array([mv(q[1]) for q in o]), p=np.array([mv(q[2]) for q in o])); print(len(o))
def blades(h, i, r): return [(h['B'][i][k][:3] + r.SV * h['B'][i][k][12] @ h['B'][i][k][3:12].reshape(3, 3).T).astype('f4') for k in (0, 1)]
if __name__ == '__main__' and sys.argv[1] == 'her': her()
if __name__ == '__main__' and sys.argv[1] == 'hero': hero()
if __name__ == '__main__' and sys.argv[1] == 'pose':
    from flat import view, sheet; from engine import Rig; r = Rig(); h = np.load(B + 'pose/tlijian_her.npz'); g = np.load(B + 'pose/tlijian_hero.npz') if os.path.exists(B + 'pose/tlijian_hero.npz') else None; hr = dict(np.load(B + 'pose/hero.npz')); ims = []; a = [int(q) for q in sys.argv[2:]] + [3, 0, NF][len(sys.argv) - 2:]
    for i in range(a[1], a[2], a[0]):
        q = [(h['V'][i], r.F, np.clip(r.FC * .9 + .2, 0, 1))] + [(v, r.SF, np.array([[.95, .95, .9]])) for v in blades(h, i, r)]
        if g is not None: q += [(g['V'][i], hr['T'], np.array([[.2, .2, .2]])), (g['S'][i], hr['ST'], np.array([[.9, .9, .9]]))]
        ims.append(view(q, 400, 230, 44, -4.3, -.25, note=f'{i / FPS:.2f}'))
    print(sheet(ims, 5, B + 'pose/tlijian.jpg'))
def shaken(o, sh, W, H):
    from PIL import Image
    if abs(sh) < .4: return o
    k = 1.02; o = o.resize((int(W * k), int(H * k)), Image.BICUBIC); dx, dy = (o.width - W) / 2, (o.height - H) / 2 + sh; dy = min(max(dy, 0), o.height - H); return o.crop((int(dx), int(dy), int(dx) + W, int(dy) + H))
def clip(i0, i1, step=1):
    import t_boards as TB, tstage as T; from rend import HERO, lin, TD, S; from comp import Comp, ring, dust, crack, WHITE, BLACK, GOLD, WARM; from engine import Rig
    TB.W, TB.H, TB.SP, TB.Q = W, H, SP, Q = 896, 560, 8, .8; h, g = np.load(B + 'pose/tlijian_her.npz'), np.load(B + 'pose/tlijian_hero.npz'); d, tt = TB.rend.npz('hero'), TB.rend.npz('top_tailor'); r = Rig(); HV, HB, GV, GS, GP, TIP, FT = h['V'], h['B'], g['V'], g['S'], g['p'], h['tip'], h['foot']; ids = sorted(HERO); os.makedirs(B + 'film', exist_ok=True)
    for i in range(i0, i1, step):
        t0 = time.time(); t = i * 60 / FPS; s = TB.shot(.45, 9.4, .88); n = f'tlijian_{i:03d}'
        a = s.mat('t_cloth', tex=TD + 'tex0.jpeg', nor=TD + 'tex2.png', sat=.5, rough=.55, val=1.15); b = s.mat('t_shear', tex=TD + 'half_shear_tex.png', rough=.22, metal=.75, sat=.3, val=1.25); s.add('t', HV[i], tt['F'], a, tt['FUV'])
        for k in (0, 1): q = HB[i][k]; V = (q[:3] + r.SV * q[12] @ q[3:12].reshape(3, 3).T).astype('f4'); u = V[tt['SF']][..., 2].max(1) > 0.; s.add('t' + 'RL'[k], V, tt['SF'][u], b, tt['SUV'][u])
        ms = [s.mat(f'h{k}', col=lin(HERO[k]), rough=.3 if k in (11, 12) else .8, metal=.7 if k in (11, 12) else 0., spec=.5 if k in (11, 12) else .25) for k in ids]
        for V, F, I in ((GV[i], d['T'], d['I']), (GS[i], d['ST'], d['SI'])): s.add('h', V, F, None, None, True, mi=np.searchsorted(ids, I), mats=ms, smooth=len(F) > 1000)
        s.floor(); s.house(); s.out(n); c = Comp(TB.back(s)); o = s.px([OX, 0, 0]); dt = t - T_PLANT; J = int(min(round(t), len(TIP) - 1))
        if dt >= 0: f = min(1, dt / 3.) * (1 - sm(T_LAND - 10, T_LAND + 30, t)); crack(c, o, 84 * Q * min(1, .55 + dt / 14), 8, 3, sq=.22, a=.9 * f, w=2.6 * Q)
        def trail(X, n0, spread, w, a, near):
            """刃尖、靴跟划过去的那道弧；转到人后面的一段先画，转到人前面的后画。"""
            P = X[max(0, J - n0):J + 1]
            if len(P) < 4 or np.linalg.norm(np.diff(P, axis=0), axis=1)[-3:].mean() < .055: return
            u = np.linspace(0, len(P) - 1, 6 * len(P)); P = np.stack([np.interp(u, np.arange(len(P)), P[:, j]) for j in range(3)], 1); K = np.ones(9) / 9; P = np.stack([np.convolve(np.pad(P[:, j], 4, mode='edge'), K, 'valid') for j in range(3)], 1); m = (P[:, 1] <= 0) == near; e = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0]))
            for q0, q1 in zip(e[::2], e[1::2]):
                if q1 - q0 > 5: c.streak(s.px(P[q0:q1]), 5, spread * Q, w * Q, a=a, fade=(q0 / len(P), q1 / len(P)))
        whirl = 40 < t < T_REL - 2
        for near in (False, True):
            if whirl: [trail(FT[:, k], 11, 16, 3.3, .95, near) for k in (0, 1)]
            if t > T_REL + 1 and t < T_LAND + 24: [trail(TIP[:, k], 7, 26, 3.4, 1., near) for k in (0, 1)]
            if not near: c.raw(n)
        ej = t - T_JOIN
        if 0 <= ej < 8: p = s.px(ow(t) + [OX, -.1, 0]); c.spark(p, 40 * Q, 12, WHITE, seed=2)
        if 0 <= dt < 26:
            e = 1 - np.exp(-dt / 6.); f = np.exp(-dt / 8.); [c.line(ring(s.px, (OX, 0), .25 + (1.0 + .5 * k) * e, .25 + (1.0 + .5 * k) * e, 0, 360, .02, 100), (3 - .7 * k) * Q, WHITE, .85 * f, (1, 1), taper=False) for k in range(2)]; dust(c, o, (60 + 70 * e) * Q, 20 * Q, .42 * f, seed=6)
            if dt < 7: c.spark(o, 62 * Q, 20, WARM, seed=5, dirn=90, wide=150)
        dp = t - (T_PULL + 6)
        if 0 <= dp < 16: f = np.exp(-dp / 7.); c.spark(o, 50 * Q, 14, WHITE, seed=8, dirn=90, wide=80) if dp < 6 else None; dust(c, o, 70 * Q, 24 * Q, .34 * f, seed=9)
        dr = t - (T_REL + 1)
        if 0 <= dr < 9: p = s.px(ow(T_REL) + [OX + .07 * dr, -.1, .03 * dr]); c.spark(p, (56 + 5 * dr) * Q, 20, WHITE, seed=4); c.star(p, 26 * Q * (1 - dr / 9.) + 1, WHITE)
        dl = t - T_LAND; X = GP[i]; x = s.px(np.array([X[0][0] * .5 + X[3][0] * .5 - .06, -.45, X[0][2] * .5 + X[3][2] * .5]))
        if -.6 <= dl < 34: f = np.exp(-max(dl, 0) / 9.); q = s.px([XL + OX + .45, 0, 0]); dust(c, q, (70 + 60 * (1 - f)) * Q, 22 * Q, .40 * f, seed=3)
        if -.6 <= dl < 20: c.spark(x, (66 + 3.4 * max(dl, 0)) * Q, 26, dirn=0, wide=240, seed=4) if dl < 13 else None; c.star(x, 52 * Q * max(.05, 1 - max(dl, 0) / 18.))
        sh = 6 * np.exp(-dt / 5.) * np.sin(dt * 1.7) * Q if 0 <= dt < 24 else 7 * np.exp(-dl / 5.) * np.sin(max(dl, .5) * 1.6) * Q if 0 <= dl < 24 else 0.
        c.lay(TB.back(s, 'front')).vig(.42); shaken(c.im.convert('RGB'), sh, W, H).save(f'{B}film/{n}.jpg', quality=93); print(i, round(time.time() - t0, 1), flush=True)
if __name__ == '__main__' and sys.argv[1] == 'clip': clip(int(sys.argv[2]), min(NF, int(sys.argv[3])), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
