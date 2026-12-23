"""会动的样片：垂蜡檐羽「倒挂回马枪」。python anim_edao.py it|hero|pose [步长 起 止]|clip 起 止 [步长]"""
import os, sys, time, math, numpy as np, where
B = where.OUT; E = dict; FPS, DUR = 24, 2.65; NF = int(DUR * FPS); TK = 164; HX = .30
T_PASS, T_STAB = 49, 73      # 掠过头顶、枪到背后（每秒 60 格）
A0 = np.array([-.45, 0, 10.02])
CL, OP, LP = {'claw': .8, 'open': .2}, {'open': 1.}, {'limp': 1.}
TH = [(0, -49), (11, -54), (22, -50), (36, -28), (T_PASS, 1), (60, 19), (T_STAB, 27.5), (84, 33.5), (98, 36.5), (114, 34), (134, 25), (150, 15), (TK, 6)]
LN = [(0, 5.05), (22, 5.15), (T_PASS, 5.42), (63, 5.22), (T_STAB, 5.44), (84, 5.36), (110, 5.36), (TK, 5.42)]
def move(b, off):
    from engine import Move, Feet; from taper_math import wheel
    m = Move(b, '倒挂回马枪', TK, hits=[T_STAB]); m.limp = lambda t: .05
    for sd, y in (('R', -.24), ('L', .2)): f = m.feet[sd] = Feet(0, y, 0).air(TK, 0); f.segs[0]['ends'] = 'both'
    m.hang(0, TK, A0, LN, TH, off, blend=(0, 0), lance=False); k = m.key; n6 = wheel(6)
    k(0, flip=148, yaw=-142, torso=(-6, 0, 8), look=(0, -20, 1), wing=(.3, .1), grip=(.10, -.50, .42), th=204, n=n6, sR=.10, sL=.10, wL=0., wR=1., legR=(2, 2, 4, 62), legL=(34, 26, 118, 44))
    k(12, flip=143, yaw=-150, torso=(2, 6, 14), look=(0, -26, 1), wing=(.2, .0), grip=(.02, -.52, .46), th=210, legL=(44, 26, 126, 44))
    k(24, flip=150, yaw=-150, torso=(-4, 2, 12), wing=(.35, .4)); k(38, flip=170, yaw=-148, torso=(-14, 0, 10), look=(0, -34, 1), wing=(.6, .5), grip=(-.08, -.50, .38), th=184, legL=(48, 18, 124, 40))
    k(T_PASS, flip=181, yaw=-144, torso=(-16, 0, 8), look=(8, -34, 1), wing=(.5, .35), grip=(-.10, -.50, .36), th=177, legL=(50, 18, 126, 40), wL=0.)
    k(58, flip=187, yaw=-122, torso=(-8, -4, -14), look=(70, -36, 1), wing=(.3, .2), grip=(.04, -.46, .30), th=189, wL=.3); k(65, flip=186, yaw=-88, torso=(2, -8, -20), look=(160, -32, 1), wing=(.45, .2), grip=(.20, -.30, .16), th=206, sR=.10, sL=.42, wL=1., legL=(36, 22, 120, 40))
    k(T_STAB, flip=178, yaw=-50, torso=(12, -6, 28), look=(180, -30, 1), wing=(.9, .6), grip=(.66, -.04, .30), th=214, sR=-.12, sL=.30, wL=1., legL=(28, 20, 108, 40))
    k(77, flip=175, yaw=-46, torso=(13, -6, 30), grip=(.68, -.04, .30), th=214.5)
    k(84, flip=164, yaw=-60, torso=(-6, 8, 2), look=(180, -10, 1), wing=(.7, .2), grip=(.34, -.36, .50), th=176, sR=.04, sL=.24, wL=.4)      # 被架开：枪往上弹，带着胳膊抡过去
    k(94, flip=166, yaw=-92, torso=(-14, 10, -14), look=(160, 0, 1), wing=(.4, .1), grip=(.10, -.52, .56), th=112, wL=0., legL=(44, 28, 116, 44)); k(106, flip=172, yaw=-122, torso=(-12, 4, -4), look=(120, 6, .8), th=56, grip=(.02, -.54, .62))
    k(122, flip=184, yaw=-146, torso=(-6, -4, 8), look=(60, 0, .7), wing=(.3, .1), grip=(.04, -.50, .68), th=16, legL=(32, 28, 114, 44)); k(142, flip=187, yaw=-150, torso=(-6, 3, 10), look=(30, 0, .6), th=-9, grip=(.06, -.48, .70)); k(TK, flip=182, yaw=-142, torso=(-6, -2, 6), look=(10, 0, .6), th=-14)
    m.hand_free('L', [(0, (.22, .40, .66), (.1, .3, 1), (-1, 0, 0)), (24, (.40, .44, .50), (.5, .4, .8), (-.8, 0, .3)), (T_PASS, (.52, .30, .48), (.7, .1, .7), (-.6, 0, .6)), (84, (.40, .50, .40), (.6, .6, .4), (-.6, 0, .6)), (100, (.18, .46, .70), (.1, .3, 1), (-1, 0, 0)), (TK, (.20, .40, .74), (.1, .2, 1), (-1, 0, 0))])
    m.shape['L'] = [(0, LP), (24, CL), (56, CL), (63, {'grip': 1.}), (79, {'grip': 1.}), (86, OP), (104, LP)]; m.shape['R'] = [(0, {'grip': 1.})]; return m
def it():
    sys.path.insert(0, where.EAVE); from engine import Rig, Body, ry
    r = Rig(); b = Body(r); i = r.i; t0 = time.time(); off = [(t, (0., 0., -1.85)) for t in range(0, TK + 1, 6)]; ring = lambda m, t: m._hang(float(t))[2]
    for q in range(4):      # 缠着绳的脚踝要一直在绳头上
        m = move(b, off); m.build(cloth=q == 3); e = {t: ry(m._hang(float(t))[1]) @ (ring(m, t) + [0, 0, .05] - m.frames[min(t, len(m.frames) - 1)]['h'][i['foot_R']]) for t, _ in off}; print(q, '脚踝差', max(np.abs(v).max() for v in e.values()).round(3), round(time.time() - t0, 1), flush=True)
        if q < 3: off = [(t, tuple(np.array(v) + e[t])) for t, v in off]
    V, WV, P = [], [], []; F = m.frames; tp = np.array([st['lance']['o'] + st['lance']['M'][:, 1] * 2.985 for st in F]); bt = np.array([st['lance']['o'] - st['lance']['M'][:, 1] * .445 for st in F])
    for f in range(NF): st = F[min(int(round(f * 60 / FPS)), len(F) - 1)]; H = st['h']; V.append(r.skin(st).astype('f4')); WV.append(r.lance(st).astype('f4')); P.append([H[i[n]] for n in ('head', 'hips', 'foot_R', 'foot_L')])
    np.savez(B + 'pose/edao_it.npz', V=np.array(V), W=np.array(WV), P=np.array(P), tip=tp, butt=bt, head=np.array([st['h'][i['head']] for st in F])); print(len(V), round(time.time() - t0, 1), 's')
def hero():
    from anim_hero import hero_clip; q = T_STAB
    foot = {'R': (-.46, -.15, -38, [('plant', 40), ('step', 47, -.42, -.18, -46, E(lift=.05)), ('plant', 60), ('step', 68, -.34, -.14, -20, E(lift=.06)), ('plant', q), ('slide', q + 20, .16), ('plant', 240)]), 'L': (.20, .10, 0, [('plant', 62), ('step', 69, .26, .12, -10, E(lift=.05)), ('plant', q), ('slide', q + 20, .82), ('plant', 240)])}
    K = [(0, '望', 0, 0, E(look=(0, 30, 1))), (14, '望', 0, 0, E(look=(0, 34, 1))), (28, '架', 0, 0, E(z=.72, look=(0, 30, 1))), (38, '架', -.02, 0, E(z=.62, look=(0, 34, 1))), (45, '低头', 0, 0, {}), (55, '低头', 0, 0, {}), (63, '背架', .02, 0, E(z=.66)), (69, '背架', .02, 0, {}), (q, '背架', .04, 0, {}), (q + 5, '背架', .20, 0, E(z=.62)), (q + 20, '背架', .50, 0, E(z=.70)), (q + 44, '背架', .52, 0, {}), (TK - 1, '背架', .52, 0, {})]
    o = hero_clip('倒挂', TK, foot, K, [i * 60 / FPS for i in range(NF)]); mv = lambda V: V * np.array([-1, 1, 1], 'f4') + np.array([HX, 0, 0], 'f4'); np.savez(B + 'pose/edao_hero.npz', V=np.array([mv(a[0]) for a in o]), S=np.array([mv(a[1]) for a in o]), p=np.array([mv(a[2]) for a in o])); print(len(o))
if __name__ == '__main__' and sys.argv[1] == 'it': it()
if __name__ == '__main__' and sys.argv[1] == 'hero': sys.path.insert(0, where.HERE); hero()
if __name__ == '__main__' and sys.argv[1] == 'pose':
    sys.path.insert(0, where.HERE); from flat import view, sheet; h, g = np.load(B + 'pose/edao_it.npz'), np.load(B + 'pose/edao_hero.npz'); hr, d = dict(np.load(B + 'pose/hero.npz')), np.load(B + 'pose/eave.npz'); ims = []; a = [int(q) for q in sys.argv[2:]] + [3, 0, NF][len(sys.argv) - 2:]; F = d['top_F']; F = F[:, :3] if F.shape[1] == 3 else np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]]; LF = d['top_LF']; LF = LF[:, :3] if LF.shape[1] == 3 else np.r_[LF[:, [0, 1, 2]], LF[:, [0, 2, 3]]]
    for i in range(a[1], a[2], a[0]): ims.append(view([(h['V'][i], F, np.array([[.62, .64, .66]])), (h['W'][i], LF, np.array([[.95, .92, .8]])), (g['V'][i], hr['T'], np.array([[.2, .2, .2]])), (g['S'][i], hr['ST'], np.array([[.9, .9, .9]]))], 400, 290, 40, -5.2, -.25, note=f'{i / FPS:.2f}'))
    print(sheet(ims, 5, B + 'pose/edao.jpg'))
sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0.), 1.))
def clip(i0, i1, step=1):
    sys.path.insert(0, where.HERE); import e_boards as EB, rend; from rend import HERO, lin, _bmat; from comp import Comp, ring, dust, WHITE, GOLD, WARM; from anim_tlijian import shaken
    EB.W, EB.H, EB.SP, EB.Q = W, H, SP, Q = 896, 560, 8, .8; h, g, d, hd = np.load(B + 'pose/edao_it.npz'), np.load(B + 'pose/edao_hero.npz'), np.load(B + 'pose/eave.npz'), rend.npz('hero'); EV, EW, EP, TIP = h['V'], h['W'], h['P'], h['tip']; GV, GS, GP = g['V'], g['S'], g['p']; F, UV, MT, LF, LUV = d['top_F'], d['top_UV'], d['top_mat'], d['top_LF'], d['top_LUV']; ids = sorted(HERO); os.makedirs(B + 'film', exist_ok=True)
    for i in range(i0, i1, step):
        t0 = time.time(); t = i * 60 / FPS; J = int(min(round(t), len(TIP) - 1)); cx = -1.55 + 2.65 * sm(20, 96, t) - .55 * sm(112, 164, t); s = EB.shot(cx, 10.4, .90); n = f'edao_{i:03d}'
        s.add('e', EV[i], F, None, UV, mi=MT, mats=[_bmat(s, q) for q in ('身体', '骨', '蜡布')]); s.add('eW', EW[i], LF, _bmat(s, '长枪'), LUV); ms = [s.mat(f'h{k}', col=lin(HERO[k]), rough=.3 if k in (11, 12) else .8, metal=.7 if k in (11, 12) else 0., spec=.5 if k in (11, 12) else .25) for k in ids]
        for V, T, I in ((GV[i], hd['T'], hd['I']), (GS[i], hd['ST'], hd['SI'])): s.add('h', V, T, None, None, True, mi=np.searchsorted(ids, I), mats=ms, smooth=len(T) > 1000)
        s.floor(); EB.lit(s); s.out(n); c = Comp(EB.back(s)); EB.rope(c, s, [EP[i][2] + [0, 0, .05], A0])
        def trail(n0, spread, w, a):
            P = TIP[max(0, J - n0):J + 1]
            if len(P) < 4 or np.linalg.norm(np.diff(P, axis=0), axis=1)[-3:].mean() < .06: return
            u = np.linspace(0, len(P) - 1, 6 * len(P)); P = np.stack([np.interp(u, np.arange(len(P)), P[:, j]) for j in range(3)], 1); K = np.ones(9) / 9; P = np.stack([np.convolve(np.pad(P[:, j], 4, mode='edge'), K, 'valid') for j in range(3)], 1); c.streak(s.px(P), 6, spread * Q, w * Q, a=a)
        c.raw(n)
        if 30 < t < 60: trail(9, 26, 3.0, .85 * sm(30, 40, t))
        if T_STAB - 7 < t < T_STAB + 3: trail(7, 34, 3.4, 1.)
        if T_STAB + 4 < t < 116: trail(8, 24, 3.0, .85)
        if 30 < t < 62:      # 掠过头顶带起来的风
            gg = np.random.default_rng(3); p = EP[i][0]
            for k in range(7): z = p[2] + gg.uniform(-.5, 1.4); x1 = p[0] - gg.uniform(.6, 2.2); L = gg.uniform(.8, 2.0); c.line(s.px([[x1 - L, -.3, z + .05 * k / 7], [x1, -.3, z]]), gg.uniform(1.4, 2.4) * Q, WHITE, .5 * sm(30, 42, t) * (1 - sm(54, 62, t)), (0, 1))
        q = s.px(TIP[J] - [0, .2, 0]); gl = t - 59
        if 0 <= gl < 9: c.star(q, 34 * Q * np.sin(np.pi * (gl + .6) / 9.6) + 1, WHITE)      # 过了头，枪尖一亮
        dt = t - T_STAB; x = s.px(TIP[T_STAB] - [0, .3, 0])
        if -.6 <= dt < 18: c.spark(x, (68 + 3.6 * max(dt, 0)) * Q, 28, seed=4) if dt < 13 else None; c.star(x, 56 * Q * max(.05, 1 - max(dt, 0) / 17.))
        if 0 <= dt < 30: X = GP[i]; f = np.exp(-dt / 9.); dust(c, s.px([X[5][0] + .35, 0, 0]), 70 * Q, 18 * Q, .34 * f, seed=3)
        sh = 8 * np.exp(-max(dt, 0) / 5.) * np.sin(max(dt, .5) * 1.6) * Q if 0 <= dt < 24 else 0.
        shaken(c.vig(.45).im.convert('RGB'), sh, W, H).save(f'{B}film/{n}.jpg', quality=93); print(i, round(time.time() - t0, 1), flush=True)
if __name__ == '__main__' and sys.argv[1] == 'clip': clip(int(sys.argv[2]), min(NF, int(sys.argv[3])), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
