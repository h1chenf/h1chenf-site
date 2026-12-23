"""会动的样片：彩窗白骑士「倒窗」。python anim_kdao.py hero|pose|clip 起 止"""
import sys, numpy as np, where
FPS, DUR = 24, 3.9; NF = int(DUR * FPS)
E = dict
def hero():
    """他朝左（引擎里朝 +x，出图时镜像）。引擎 x = 1.75 - 画面 x。"""
    from anim_hero import hero_clip
    t = lambda s: int(round(s * 60)); X1 = .95      # 白格离他起手的地方
    foot = {'R': (-.46, -.15, -38, [('plant', t(1.16)), ('step', t(1.38), .55, -.13, -34, E(lift=.10)), ('plant', t(2.22)), ('air', t(2.70), -.72), ('plant', t(3.16)), ('slide', t(3.44), -1.22), ('plant', t(4.4))]),
            'L': (.20, .10, 0, [('plant', t(1.28)), ('step', t(1.52), 1.00, .10, -4, E(lift=.12)), ('plant', t(2.18)), ('air', t(2.76), .0), ('plant', t(3.16)), ('slide', t(3.44), -.48), ('plant', t(4.4))])}
    K = [(0, '架', 0, 0, {}), (t(.5), '架', -.02, 0, E(lean=20)), (t(.92), '架', -.04, 0, E(lean=26, z=.62)), (t(1.14), '抬头', .02, 0, E(z=.80, look=(0, 34, 1))), (t(1.42), '抬头', .55, 0, E(z=.80, lean=8, look=(0, 50, 1))), (t(1.62), '抬头', .82, 0, E(z=.885)), (t(1.76), '抬头', .83, 0, E(z=.86, look=(0, 10, 1))), (t(2.02), '望', .83, 0, E(look=(0, 2, 1))), (t(2.18), '架', .80, 0, E(z=.60, lean=24, blade=None) if False else E(z=.60, lean=24)), (t(2.40), '后跳', .15, 0, E(z=1.55)), (t(2.60), '后跳', -.18, 0, E(z=1.42)), (t(2.78), '架紧', -.46, 0, E(z=.60)), (t(3.04), '架紧', -.46, 0, E(z=.62)), (t(3.18), '架紧', -.62, 0, E(z=.55, lean=16)), (t(3.42), '架紧', -.94, 0, E(z=.58)), (t(3.9), '架', -1.0, 0, E())]
    return hero_clip('倒窗', t(DUR), foot, K, [i * 60 / FPS for i in range(NF)])
from scipy.interpolate import PchipInterpolator
class Track:
    """[(秒, {参数: 值})] → 任意一刻的姿势。身子先动、胸跟上、枪最后到：每样参数差一点点。"""
    LAG = E(pel=-.03, yaw=-.02, pit=-.02, rol=-.02, cy=.0, cp=.0, cr=0., hy=.03, hp=.03, RH=.02, LH=.0, lance=.02, ls=.02)
    def __init__(k, keys):
        k.f = {}; names = {n for _, d in keys for n in d}
        for n in names:
            T = [t for t, d in keys if n in d]; V = np.array([np.atleast_1d(np.asarray(d[n], float)) for t, d in keys if n in d]); k.f[n] = (T, V, PchipInterpolator(T, V, axis=0) if len(T) > 1 else None)
    def __call__(k, t):
        o = {}
        for n, (T, V, f) in k.f.items(): u = min(max(t - k.LAG.get(n, 0.), T[0]), T[-1]); v = V[0] if f is None else f(u); o[n] = v if len(v) > 1 else float(v[0])
        return o
def foot(segs, t):
    """[(起, 到, 从 (x,y,z,yaw,pitch), 到哪, 抬多高, 半路脚尖耷多少)]"""
    for t0, t1, a, b, lift, toe in segs:
        if t < t0: return tuple(a)
        if t <= t1: u = (t - t0) / (t1 - t0); s = u * u * (3 - 2 * u); v = np.array(a, float) * (1 - s) + np.array(b, float) * s; v[2] += lift * np.sin(np.pi * u) ** .9; v[4] += toe * np.sin(np.pi * u) * (1 - u); return tuple(v)
    return tuple(segs[-1][3])
sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0), 1)); lp = lambda a, b, u: np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u
AT = np.array([-2.9, .2, 0]); FT, FD = np.array([-1.45, .95, .05]), np.array([.82, -.57, 0]); FD = FD / np.linalg.norm(FD)
T_REL, T_HIT, T_KICK, T_TOP, T_CATCH, T_JAB = 1.02, 1.72, 2.26, 2.50, 2.78, 3.17; GO = 2.44
def win(t):
    """窗尖在哪、往前倒了几度。"""
    from knight_rend import Win
    G0 = AT + [.80, .10, 2.56]; tip0 = Win(G0, FD).at([.83, -.3123, -.02]); G1 = AT + [.86, .14, 2.62]; tip1 = Win(G1, FD).at([.83, -.3123, -.02])
    if t < .30: tip, a = tip0, 0.
    elif t < .92: u = sm(.30, .92, t); tip = lp(tip0, FT, u) + [0, 0, .30 * np.sin(np.pi * u) * (1 - u * .4)]; a = -9 * np.sin(np.pi * min(1, u * 1.1))
    elif t < T_REL: tip, a = FT, 0.
    elif t < T_HIT: u = (t - T_REL) / (T_HIT - T_REL); tip, a = FT, 89.3 * (.12 * u + .88 * u ** 2.7)
    elif t < T_KICK: d = t - T_HIT; b = 4.2 * np.exp(-d * 9) * abs(np.sin(d * 19)); tip, a = FT + [0, 0, .06 + .05 * np.exp(-d * 9) * abs(np.sin(d * 19))], 89.3 - b
    elif t < T_CATCH:
        u = (t - T_KICK) / (T_CATCH - T_KICK); a = 89.3 * (1 - (1 - (1 - u) ** 2.0)) - 7 * np.sin(np.pi * u) * u; z = np.sin(np.pi * min(u * 1.02, 1)) * 1.05; tip = lp(FT, tip1, sm(0, 1, u) ** .9) + [0, 0, z * (1 - .15 * u)]
    else: d = t - T_CATCH; tip = tip1 + [GO * sm(2.95, T_JAB - .02, t), 0, -.08 * np.exp(-d * 7) * np.sin(d * 16)]; a = -5 * np.exp(-d * 6) * np.cos(d * 13)
    r = np.radians(a); n = FD * np.cos(r) - [0, 0, np.sin(r)]; u = FD * np.sin(r) + [0, 0, np.cos(r)]; return Win.tip(tip, n, u), a
def knight(t):
    from k_boards import 松
    LF = [(1.90, 2.22, (.62, .24, .285, 0, 0), (.80, .20, .30, 0, -14), .10, 10), (2.22, 2.44, (.80, .20, .30, 0, -14), (1.04, .16, 1.10, 0, -40), .0, 0), (2.50, 2.84, (1.04, .16, 1.10, 0, -40), (.86, .24, .285, 0, 0), .0, 0), (2.99, 3.15, (.86, .24, .285, 0, 0), (1.16 + GO, .24, .285, 0, 0), .12, -10)]
    RF = [(.34, .66, (-.80, -.28, .30, -30, 6), (-.62, -.28, .32, -30, 10), .06, 14), (2.88, 2.97, (-.62, -.28, .32, -30, 10), (-.62, -.28, .46, -30, 34), .0, 0), (2.97, 3.19, (-.62, -.28, .46, -30, 34), (-.72 + GO, -.30, .42, -30, 28), .03, 0)]
    K = Track([
        (0., E(ls=0., pr=(-.9, .1, 0), pel=(-.05, 0, 2.02), yaw=-24, pit=5, rol=0, cy=-36, cp=5, cr=0, hy=-10, hp=6, RH=(-.44, -.95, 2.50), lance=(-.06, -.04, 1))),
        (.36, E(pel=(-.10, 0, 1.96), pit=4, cy=-40, cp=2, hp=4)),
        (.62, E(pel=(.05, 0, 2.07), pit=0, cy=-34, cp=-9, hp=-2)),
        (.92, E(pel=(.17, 0, 1.94), pit=12, cy=-22, cp=16, hp=16, RH=(-.40, -.95, 2.48))),
        (1.04, E(pel=(.18, 0, 1.96), yaw=-20, pit=12, cy=-8, cp=14, hy=-14, hp=10, lance=(-.08, -.04, 1))),
        (1.22, E(pel=(.12, 0, 2.00), yaw=-18, pit=8, cy=4, cp=8, hp=8)),
        (1.72, E(pel=(-.02, 0, 2.05), yaw=-22, pit=2, cy=-18, cp=2, hy=-8, hp=18, RH=(-.42, -.95, 2.50))),
        (1.80, E(pel=(-.04, 0, 1.99), cp=6, hp=22)),
        (2.06, E(pel=(-.16, 0, 2.02), yaw=-18, pit=-2, cy=-22, cp=2, hp=16, RH=(-.50, -.92, 2.52), lance=(-.16, -.04, .98))),
        (2.26, E(pel=(-.20, 0, 1.98), pit=-6, cy=-14, cp=-4, hp=14)),
        (2.46, E(pel=(-.20, 0, 2.08), yaw=-16, pit=-13, cy=-4, cp=-12, hy=0, hp=4, RH=(-.70, -.88, 2.52), lance=(-.40, -.06, .90))),
        (2.80, E(pel=(-.02, 0, 1.94), yaw=-22, pit=6, cy=-34, cp=6, hy=-8, hp=8, RH=(-.98, -.62, 2.32), lance=(.30, .06, .86))),
        (2.98, E(pel=(-.16, 0, 1.86), yaw=-28, pit=8, cy=-52, cp=8, RH=(-1.04, -.46, 2.06), lance=(.96, .12, .04), ls=0.)),
        (3.17, E(pel=(.38 + GO, 0, 1.72), yaw=-8, pit=17, cy=9, cp=21, hy=0, hp=6, RH=(.62 + GO, -.60, 2.00), lance=(.918, -.10, -.38), ls=.36)),
        (3.34, E(pel=(.44 + GO, 0, 1.70), cy=11, cp=22, RH=(.68 + GO, -.60, 1.98), lance=(.92, -.09, -.38), ls=.44)),
        (3.80, E(pel=(.22 + GO, 0, 1.86), yaw=-18, pit=11, cy=-16, cp=13, RH=(.20 + GO, -.66, 2.10), lance=(.96, .02, -.20), ls=.10))])
    P = K(t); w, a = win(t); G = w.G - AT; free = PchipInterpolator([1.02, 1.30, 1.95, 2.46, 2.62], [(1.10, .20, 3.02), (1.02, .28, 2.92), (.46, .70, 2.34), (.26, .86, 2.66), (.60, .55, 2.72)], axis=0)(min(max(t, 1.02), 2.62)); hold = 1 - sm(T_REL, T_REL + .24, t) if t < 1.6 else sm(T_CATCH - .16, T_CATCH, t); P['LH'] = lp(free, G, hold); P['sn'], P['su'] = w.n, w.R[:, 2]; P['free'] = sm(T_REL, T_REL + .30, t) if t < 1.6 else 1 - sm(T_CATCH - .24, T_CATCH + .02, t); P['LF'], P['RF'] = foot(LF, t), foot(RF, t)
    v = np.mean([(K(t - q + .03)['pel'] - K(t - q - .03)['pel']) / .06 for q in (0, .04, .08, .12, .16)], 0); P['drag'] = np.array([-.32 - np.clip(v[0] * .16, -.75, .95), .08, .06 + np.clip(-v[2] * .12 + abs(v[0]) * .05, 0, .45)]); return P, w, a
def clip(i0, i1, step=1):
    import k_boards as KB; from knight_rend import cast, shaft, glow, flip, lit; from comp import Comp, ring, dust, WHITE; from PIL import Image, ImageChops; import time
    KB.W, KB.H, KB.SP, KB.Q = W, H, SP, Q = 896, 560, 8, .8; h = np.load(where.OUT + 'pose/kdao_hero.npz'); d = KB.npz('hero'); g = np.random.default_rng(7); C = None
    for i in range(i0, i1, step):
        t = i / FPS; t0 = time.time(); P, w, a = knight(t); s = KB.shot(0, 11.2); s.window(w, off=('中2',), es=2.2 + 3.5 * (a > 80)); s.knight(P, tuple(AT), shield=False); s.win = w; hp = h['p'][i].copy(); hp[:, 0] = 1.75 - hp[:, 0]; hp[:, 1] -= .35
        ids = sorted(KB.HERO) if hasattr(KB, 'HERO') else None; from rend import HERO, lin; ids = sorted(HERO); ms = [s.mat(f'h{k}', col=lin(HERO[k]), rough=.3 if k in (11, 12) else .8, metal=.7 if k in (11, 12) else 0., spec=.5 if k in (11, 12) else .25) for k in ids]
        for V, T, I in ((h['V'][i], d['T'], d['I']), (h['S'][i], d['ST'], d['SI'])): V = V * [-1, 1, 1] + [1.75, -.35, 0]; s.add('h', V, T, None, None, True, mi=np.searchsorted(ids, I), mats=ms, smooth=len(T) > 1000)
        n = f'kdao_{i:03d}'; L = w.G + np.array([-2.3, 1.3, 4.0]) if a < 80 else None; Lx = w.at([.83, -.3123, 2.4]) + [-2.3, 1.3, 4.0]; L = Lx if a < 84 else None; s.floor(y0=-3.6, y1=2.4); lit(s); hx = np.array([hp[5][0], hp[5][1], 0]); KB.dirl(hx + [-.9, -1.3, 3.4], hx + [0, 0, .9], 110); s.out(n); im = s.plate('暗', dim=.80)
        if L is not None: im, _ = cast(im, s, w, L, ('中2',), (), g=1.9 * min(1, (84 - a) / 8))
        c = Comp(im); flip(c, n, s.gy, .34)
        if L is not None: shaft(c, s, w, L, off=('中2',), a=.045)
        m = win(1.72)[0].pane('中3'); dt = t - T_HIT
        if 0 <= dt < .75:      # 拍在地上：一圈一圈推出去
            e = 1 - np.exp(-dt * 6); glow(c, s.px([m[0], m[1], 0]), 260 * Q, (196, 214, 250), .75 * np.exp(-dt * 5), .24)
            for k in range(3): r = 1.6 + (2.4 + 1.1 * k) * e; c.line(ring(s.px, (m[0], m[1]), r, r, 0, 360, .02, 140), (3.4 - .8 * k) * Q, WHITE, max(0, .95 * np.exp(-dt * (4.2 + k))), (1, 1), taper=False)
            gg = np.random.default_rng(5)
            for k in range(44): q = gg.uniform(0, 6.28); r = gg.uniform(1.6, 2.1) + 1.9 * e * gg.uniform(.6, 1.2); z = gg.uniform(.6, 2.2) * dt - 4.2 * dt * dt; p = np.array([m[0] + r * np.cos(q), m[1] + r * .8 * np.sin(q), max(z, .02)]); z > -.05 and c.line(s.px([p, p - [.20 * np.cos(q), .14 * np.sin(q), gg.uniform(.1, .3) * np.exp(-dt * 4)]]), gg.uniform(1.4, 3) * Q, WHITE, .75 * np.exp(-dt * 3.2), (1, 0))
            [dust(c, s.px([m[0] + (2.2 + 1.8 * e) * np.cos(q), m[1] + (1.6 + 1.4 * e) * np.sin(q), .10]), 90 * Q, 26 * Q, .16 * np.exp(-dt * 2.6), seed=int(q * 9)) for q in np.linspace(.2, 6., 11)]
        c.raw(n)
        if T_KICK + .02 < t < T_CATCH + .10:      # 窗尖上挑：一串弧
            for k in range(5):
                T = np.array([win(max(T_KICK, t - j * .009))[0].at([.83, -.3123, 4.2 - .34 * k]) for j in range(14)])
                if np.ptp(T, 0).max() > .15: c.line(s.px(T), (3.2 - .3 * k) * Q, WHITE, .75 / (1 + .4 * k), (1, 0))
        if T_JAB - .09 < t < T_JAB + .16:
            p, u = s.tipw, (s.tipw - s.butt) / 4.4; f = 1 - max(0, t - T_JAB) / .16; [c.line(s.px([p - u * (.4 + .3 * k) + [0, 0, .05 * (k - 1.5)], p - u * (2.2 + .4 * k) + [0, 0, .05 * (k - 1.5)]]), (3 - .4 * k) * Q, WHITE, .7 * f, (1, 0)) for k in range(4)]
        dj = t - T_JAB
        if -.01 <= dj < .34: x = s.px(np.array([hp[0][0] * .55 + hp[3][0] * .45 - .06, -.65, hp[0][2] * .55 + hp[3][2] * .45])); c.spark(x, (70 + 60 * dj / .34) * Q, 26, seed=4) if dj < .22 else None; c.star(x, 62 * Q * max(.1, 1 - dj / .30))
        sh = 9 * np.exp(-max(0, dt) * 9) * np.sin(dt * 95) * Q if 0 <= dt < .5 else 5 * np.exp(-dj * 14) * np.sin(dj * 90) * Q if 0 <= dj < .3 else 0; o = c.vig(.40).im.convert('RGB')
        if abs(sh) > .4: k = 1.02; o = o.resize((int(W * k), int(H * k)), Image.BICUBIC); dx, dy = (o.width - W) / 2, (o.height - H) / 2 + sh; dy = min(max(dy, 0), o.height - H); o = o.crop((int(dx), int(dy), int(dx) + W, int(dy) + H))
        o.save(where.OUT + f'film/{n}.jpg', quality=93); print(i, round(time.time() - t0, 1), flush=True)
if __name__ == '__main__' and sys.argv[1] == 'hero':
    from anim_hero import strip; o = hero(); np.savez(where.OUT + 'pose/kdao_hero.npz', V=np.array([q[0] for q in o]), S=np.array([q[1] for q in o]), p=np.array([q[2] for q in o])); print(len(o), strip(o, where.OUT + 'pose/kdao_hero.jpg', 9, 3))
if __name__ == '__main__' and sys.argv[1] == 'pose':      # 灰模连环图
    from flat import view, sheet; from knight_fit import skin, N, M, PART; h = np.load(where.OUT + 'pose/kdao_hero.npz'); hr = dict(np.load(where.OUT + 'pose/hero.npz')); ims = []
    for i in range(int(sys.argv[3]) if len(sys.argv) > 3 else 0, int(sys.argv[4]) if len(sys.argv) > 4 else NF, int(sys.argv[2]) if len(sys.argv) > 2 else 3):
        t = i / FPS; P, w, a = knight(t); O, K = skin(P, f'{t:.2f} '); q = [(V + (AT if PART[N.index(n)] != '盾' else 0) if PART[N.index(n)] != '盾' else w.at(M[f'V{N.index(n)}']), M[f'F{N.index(n)}'], np.array([[.75, .75, .74]]) if PART[N.index(n)] != '盾' else np.array([[.5, .62, .85]])) for n, V in O.items()]
        V = h['V'][i].copy(); V[:, 0] = 1.75 - V[:, 0]; V[:, 1] -= .35; S = h['S'][i].copy(); S[:, 0] = 1.75 - S[:, 0]; S[:, 1] -= .35; q += [(V, hr['T'], np.array([[.2, .2, .2]])), (S, hr['ST'], np.array([[.9, .9, .9]]))]; ims.append(view(q, 400, 250, 41, -5.1, -.25, note=f'{t:.2f}'))
    print(sheet(ims, 5, where.OUT + 'pose/kdao.jpg'))
if __name__ == '__main__' and sys.argv[1] == 'clip': import os; os.makedirs(where.OUT + 'film', exist_ok=True); clip(int(sys.argv[2]), min(NF, int(sys.argv[3])), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
