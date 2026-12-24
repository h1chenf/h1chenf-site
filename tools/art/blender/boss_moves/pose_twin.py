"""双影在分镜里的姿势册 → pose/twin.npz。姿势照裁缝的尺寸写，build() 里换成这个人自己的（twin_rig.py）。
名字以 女 / 男 开头；合… 是两个人拼成一个，两人各算一遍，存成 合…女、合…男。
名字_h/_R 每根骨头的位置和朝向、名字_g 握剑的手 [手心, 剑朝哪, 剑面朝哪]×n、名字_p 点（右握、左握、头、胯、右腕、左腕、右脚、左脚）。"""
import os, sys, time, numpy as np, where, twin_rig as T
import moves_dance as D
from taper_math import wheel
arm = lambda *a: ('arm', *a)      # 等知道是谁了再算
P = {}
def add(nm, R, L, /, **k): P[nm] = (nm, R, L, k)
air = lambda leg, at=None: dict(leg=leg, **({'at': at} if at else {}))
OPEN, SOFT, GRAB = dict(open=1.), dict(open=.6), dict(open=.3)
rest = lambda s, a=-30, w=120, f=.98: (s, arm(s, a, w, f), (-.5, -.6 if s == 'R' else .6, -.5), (0, 0, -1), SOFT)
# ---- 一 穿梭：只有一把剑在两人手里来回
add('男脱手', (-.96, -.12, -34), (.46, .05, -8), go=3., yaw=-20, lean=27, roll=0, p=(-.04, 1.27), tor=(-8, 0, -14), look=(0, 0, 1), ptR=1., kneeL=14,
    free=[('R', arm('R', 5, 0, 1.06), (.95, .05, .1), (0, -.3, -1), OPEN), rest('L', 14, 150)])
add('男踉跄', air((-66, 8, 40, 50), (-.7, -.1, -20)), (.34, .06, -4), go=2.6, yaw=-26, lean=56, roll=6, p=(.12, 1.30), tor=(6, 0, 10), look=(0, -8, 1), kneeL=18,
    free=[('R', arm('R', 34, 4, 1.06), (1, 0, .2), (0, 0, -1), OPEN), rest('L', -10, 96)])
add('女接剑', (-.40, -.06, -44), (.12, .03, -12), yaw=-44, lean=-10, roll=2, p=(.0, 1.60), tor=(-18, 0, -6), look=(0, 4, 1), tiltH=7, ptR=1., ptL=.4,
    free=[('R', arm('R', 14, -4, 1.04), (.92, .1, .3), (.2, .3, -.9), OPEN), rest('L', -6, 128)])
add('女接斩', (0., 0., -60), air((-40, 14, 96, 58)), spin=1.8, yaw=-26, lean=16, roll=-4, p=(.02, 1.59), tor=(-10, -4, -26), look=(0, -6, 1), tiltH=4, ptR=1., outL=20,
    R=(arm('R', -6, 4, 1.07), wheel(6), -8), free=[rest('L', 26, 138)])
# ---- 二 抛接
add('男托举', (-.42, -.10, -34), (.30, .10, -10), yaw=-34, lean=-10, roll=0, p=(.0, 1.52), tor=(-26, 0, 0), look=(0, 62, 1), ptR=1., kneeL=12,
    free=[('R', arm('R', 70, 4, 1.03), (.4, 0, .9), (.7, 0, .6), OPEN), ('L', arm('L', 74, 14, 1.02), (.2, .1, .95), (.7, 0, .6), OPEN)])
add('女抛起', air((-46, 6, 22, 62)), air((38, 4, 78, 62)), flip=-104, yaw=-44, spin=.8, lean=-12, roll=0, p=(0., 4.1), tor=(-26, 0, 0), look=(0, 0, 0), tiltH=0, atR=(-1.05, -.5, .12), R=((0, 0, 0), wheel(6), 160),
    free=[('L', None, (-.4, .5, -.8), (0, .3, -1), OPEN)], at=('L', -.72, .55, -.55))
add('女倒扎', air((4, 3, 6, 62)), air((-10, 3, 26, 62)), flip=176, yaw=-30, lean=0, roll=0, p=(0., 3.45), tor=(-10, 0, 0), look=(0, 0, 0), spin=2.2, atR=(.10, -.06, -1.30), at=('L', .06, .08, -1.14), R=((0, 0, 0), wheel(4), -90), free=[('L', None, (.1, -.3, -1), (0, -1, 0), GRAB)], up=1.)
add('男滑接', (-.92, -.12, -24), (.44, .10, -4), go=3.4, yaw=-24, lean=-16, roll=0, p=(-.16, .74), tor=(-6, 0, 0), look=(0, 22, 1), kneeL=18, ptR=1.,
    free=[('R', arm('R', 28, 14, .92), (.7, .4, .5), (.2, .2, 1), SOFT), ('L', arm('L', 30, 6, .94), (.7, -.4, .5), (.2, -.2, 1), SOFT)])
add('女扫地', air((-6, 6, 4, 62)), air((-22, 4, 22, 62)), flip=84, yaw=-24, lean=0, roll=0, p=(0., 1.34), tor=(-22, 0, 0), look=(0, 0, 0), turn=(7., -.9), atR=(1.42, -.20, -.80), at=('L', .62, .62, .05), R=((0, 0, 0), wheel(80), -14), free=[('L', None, (.3, .8, .2), (0, 0, -1), OPEN)])
# ---- 三 贴地回旋：他是圆规的针，她是铅笔那条腿
add('男轴', (-.44, -.10, -36), (.24, .12, -8), yaw=-30, lean=-14, roll=0, p=(-.30, .80), tor=(-10, 0, 0), look=(0, -6, 1), ptR=1., kneeL=20,
    free=[('R', arm('R', -14, 2, 1.06), (.95, .1, -.2), (0, .3, 1), GRAB)], L=(arm('L', 40, 140, .98), wheel(-10), 150))
add('女贴地', air((6, 4, 4, 60)), air((-4, 4, 12, 60)), flip=-70, yaw=-30, lean=-4, roll=0, p=(0., .74), tor=(-16, 0, 0), look=(0, 0, 0), turn=(5., 1.9), atR=(-1.36, -.16, .14), at=('L', .66, .08, .34), R=((0, 0, 0), wheel(70), 218), free=[('L', None, (.95, 0, .1), (0, .2, -1), GRAB)])
add('女贴地近', air((10, 4, 6, 60)), air((-2, 4, 26, 60)), flip=-46, yaw=-34, lean=-6, roll=0, p=(0., 1.02), tor=(-18, 0, 0), look=(0, 0, 0), turn=(6., 1.45), atR=(-1.12, -.26, .22), at=('L', .62, .08, .10), R=((0, 0, 0), wheel(60), 239), free=[('L', None, (.95, 0, -.2), (0, .2, -1), GRAB)])
add('男并刺', (-1.04, -.12, -34), (.52, .05, -6), go=3., yaw=-16, lean=30, roll=0, p=(-.06, 1.10), tor=(-6, 0, -8), look=(0, 2, 1), ptR=1., kneeL=14, R=(arm('R', 0, 2, 1.07), wheel(6), 1), free=[rest('L', 20, 150)])
add('女并刺', air((-72, 8, 6, 62)), (.0, .02, -10), go=2., yaw=-14, lean=24, roll=0, p=(.02, 1.60), tor=(-22, 0, -4), look=(0, -4, 1), tiltH=3, R=(arm('R', 10, 2, 1.07), wheel(6), 1), free=[rest('L', 26, 132)])
# ---- 四 换光
add('男滑影', (-.34, -.06, -30), (.16, .05, -8), go=4., yaw=-46, lean=10, roll=0, p=(.0, 1.52), tor=(-8, 0, -6), look=(-72, 2, 1.), tiltH=4, ptR=1., R=(arm('R', -46, 112, .98), wheel(12), 204), free=[('L', arm('L', 10, 20, .98), (.8, .2, .2), (0, .3, -1), OPEN)])
add('女滑光', (-.10, -.05, -30), (.14, .04, -8), go=4., yaw=-44, lean=-4, roll=0, p=(.02, 1.62), tor=(-14, 0, 0), look=(-30, 6, .9), tiltH=8, ptR=1., ptL=1., R=(arm('R', -40, 104, .98), wheel(12), 198), free=[('L', arm('L', 4, 26, .98), (.8, .2, .1), (0, .3, -1), OPEN)])
add('男夹', (-1.0, -.12, -34), (.46, .05, -6), go=5., yaw=-18, lean=28, roll=0, p=(-.02, 1.20), tor=(-6, 0, -10), look=(0, 0, 1), ptR=1., kneeL=14, R=(arm('R', 10, 4, 1.05), wheel(8), -6), free=[rest('L', 24, 146)])
add('女夹', air((-50, 10, 30, 60), (-.6, -.05, -10)), air((46, 6, 40, 60), (.5, .05, -8)), go=5., hop=.4, yaw=-24, lean=20, roll=0, p=(0., 1.98), tor=(-14, 0, -10), look=(0, -10, 1), R=(arm('R', -10, 4, 1.06), wheel(6), -20), free=[rest('L', 40, 130)])
# ---- 五 拼合
add('男缠', (-.20, -.08, -40), (.16, .06, -10), spin=1.2, yaw=-34, lean=6, roll=0, p=(.02, 1.60), tor=(4, 0, 0), look=(0, -8, 1), tiltH=6, ptR=1.,
    free=[('R', arm('R', -6, -26, .80), (.4, .8, 0), (-.6, .4, 0), SOFT), ('L', arm('L', 8, -22, .80), (.4, -.8, .2), (-.6, -.4, 0), SOFT)])
add('女缠', (-.12, -.06, -40), (.12, .05, -10), spin=1.2, yaw=-34, lean=-2, roll=0, p=(.02, 1.60), tor=(-10, 0, 0), look=(0, 10, 1), tiltH=-8, ptR=1., ptL=1.,
    free=[('R', arm('R', 20, -22, .78), (.4, .8, .3), (-.6, .4, 0), SOFT), ('L', arm('L', 30, -18, .80), (.4, -.8, .4), (-.6, -.4, 0), SOFT)])
add('合静', (-.10, -.12, -96), (.10, .10, -84), yaw=-90, lean=0, roll=0, p=(0., 1.62), tor=(-4, 0, 0), look=(0, 0, 1), atR=(-.03, -.44, .50), at=('L', .03, -.43, .34), R=((0, 0, 0), wheel(0), 90), free=[('L', None, (-.6, -.6, .3), (.5, .6, 0), GRAB)])
add('合斩', (-1.12, -.16, -54), (.56, .06, -14), go=6., yaw=-50, lean=18, roll=0, p=(-.10, 1.16), tor=(4, 0, -10), look=(0, 0, 1), ptR=1., kneeL=18, atR=(.95, -.30, .52), at=('L', .80, -.16, .58), R=((0, 0, 0), wheel(6), -4), free=[('L', None, (.4, -.8, -.2), (.4, .3, -.8), GRAB)])
add('男崩', air((34, 8, 30, 50), (.3, -.1, -20)), (-.20, .04, -30), go=-3., yaw=-40, lean=-26, roll=-6, p=(-.04, 1.46), tor=(-20, 0, 10), look=(0, 14, 1), R=(arm('R', 40, 40, 1.), wheel(10), 60), free=[('L', arm('L', 20, 60, 1.), (.6, .5, .5), (0, 0, -1), OPEN)])
add('女崩', (-.34, -.04, -40), air((46, 6, 46, 58)), go=-3., yaw=-56, lean=-24, roll=-8, p=(-.02, 1.52), tor=(-30, 0, 10), look=(0, 24, 1), tiltH=8, ptR=.6, R=(arm('R', 26, 70, 1.), wheel(10), 40), free=[('L', arm('L', 50, 50, 1.), (.4, .5, .8), (0, 0, -1), OPEN)])

def real(x, f):
    """把 ('arm', …) 换成这个人的手该在哪。"""
    if isinstance(x, tuple): return f(*x[1:]) if x[:1] == ('arm',) else tuple(real(q, f) for q in x)
    if isinstance(x, list): return [real(q, f) for q in x]
    return {k: real(v, f) for k, v in x.items()} if isinstance(x, dict) else x
def build(a):
    nm, who = a
    from engine import Body
    r = T.use(who); b = Body(r); n, R, L, k = real(P[nm], T.arm(who)); k = dict(k); free, at, atR, turn, up = (k.pop(q, None) for q in ('free', 'at', 'atR', 'turn', 'up')); free = free or []; st, e = T.stride(who), T.REACH[who]
    foot = lambda f, sd: dict(f, at=foot(f['at'], sd)) if isinstance(f, dict) and 'at' in f else f if isinstance(f, dict) else (f[0] * st, f[1], f[2] + T.toe(who, sd))
    R, L = foot(R, 'R'), foot(L, 'L'); k['p'] = (k['p'][0] * st, T.high(who, k['p'][1]), *k['p'][2:])
    for sd in 'RL': k.setdefault(sd, ((0, 0, 0), wheel(0), 0))
    m = D.book(b, nm, [(n, R, L, k)]); t0 = 50; m.silk = 1. if who == '女' else .6
    for t in [q[0] for q in m.keys['pel']]:
        if at: m.hands_at(t, at[0], *(v * e for v in at[1:]))
        if atR: m.hands_at(t, 'R', *(v * e for v in atR))
    for sd, pos, fing, palm, shape in free:
        if pos is None: pos = m.keys['grip' + sd][0][1]
        m.hand_free(sd, [(0, pos, fing, palm)]); m.shape[sd] = [(0, shape)]; m.key(0, **{'w' + sd: 0.}); m.show[sd] = [(0, 0)]
    if turn: m.turn = ((lambda t: turn[0] * (t - t0)), np.array([turn[1], 0., 0.]))
    if up: m.limp = .3
    m.build(); f = m.frames[t0]; i = r.i; H = f['h']; key = nm + who if nm[0] == '合' else nm; g = [np.stack([f['blade'][s]['G'], f['blade'][s]['M'][:, 1], f['blade'][s]['M'][:, 2]]) for s in 'RL' if s not in [q[0] for q in free]]
    far = {s: round(float(v) * 100) for s, v in f['over_leg'].items() if v > .01 and f['c']['st_' + s]['kind'] != 'air'}, {s: round(float(v) * 100) for s, v in f['pull'].items() if v > .04}
    return key, {'_h': H.astype('f4'), '_R': f['R'].astype('f4'), '_g': np.array(g, 'f4').reshape(-1, 3, 3), '_p': np.array([f['blade']['R']['G'], f['blade']['L']['G']] + [H[i[q]] for q in ('head', 'hips', 'hand_R', 'hand_L', 'foot_R', 'foot_L')], 'f4')}, far

if __name__ == '__main__':
    from flat import view, sheet; from multiprocessing import get_context
    t = time.time(); f = where.OUT + 'pose/twin.npz'; jobs = [(n, w) for n in sys.argv[1:] or P for w in ('女男' if n[0] == '合' else n[0])]; out = dict(np.load(f)) if sys.argv[1:] and os.path.exists(f) else {}; names = []
    with get_context('spawn').Pool(int(os.environ.get('JOBS', 4))) as pool:
        for n, o, far in pool.imap(build, jobs):
            names.append(n); out.update({n + k: v for k, v in o.items()})
            if any(far): print(n, '腿、手够不着（厘米）', *far)
    np.savez(f, **out); ims = []
    for n, (_, who) in zip(names, jobs):
        z = T.data(who); V = T.skin(who, out[n + '_h'], out[n + '_R'])[0]; q = [(V, z['F'], np.clip(z['FC'] * (.8 if who == '男' else .9) + .12, 0, 1))]; k = np.load(f'{T.D}剑{who}.npz')
        for G, d, w in out[n + '_g']: q.append((G + k['V'] @ np.stack([np.cross(d, w), d, w]), k['F'], np.array([[.95, .85, .5]]).repeat(len(k['F']), 0)))
        lo, hi = V[:, 2].min(), V[:, 2].max(); ims.append(view(q, 400, 340, 78, -2.5, -.3 if hi < 3.6 else hi - 4.1, note=f'{n} {lo:.2f}'))
    print(sheet(ims, 6, where.OUT + 'pose/twin.jpg'), round(time.time() - t, 1), 's')
