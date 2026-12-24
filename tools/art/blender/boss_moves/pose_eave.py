"""垂蜡檐羽在分镜里的姿势册 → pose/eave.npz：名字_V 身子、名字_W 枪、名字_p 点（右拳、左拳、枪尖、枪尾环、头、胯、右踝、左踝）。"""
import os, sys, time, math, numpy as np, where
sys.path.insert(0, where.EAVE); sys.path.insert(0, where.HERE)
P = {}; T, N = 40, 44
def add(nm, R, L, /, **k): P[nm] = (R, L, k)
def lance_at(tip, th): d = np.array([math.cos(math.radians(th)), 0, math.sin(math.radians(th))]); return tuple(np.array(tip, float) - d * (2.985 - .06))
from taper_math import wheel
CL, OP = {'claw': .8, 'open': .2}, {'open': 1.}
# 一 换砣
add('拽起', (14, 4, 30, 50), (-14, 8, 66, 48), v=(0, 6), pel=(0, 0, 4.2), yaw=-36, lean=-4, torso=(-10, 6, -6), look=(0, -26, 1), wing=(.5, .2), lance=0,
    grab=dict(R=((.08, -.16, 1.64), (0, 0, 1))), free=dict(L=((.12, .66, -.28), (.2, .9, -.4), (0, 0, -1), CL)))
add('踩落', (8, 2, 6, 6), (92, 6, 116, 20), v=(1.5, -11), pel=(0, 0, 2.02), yaw=-34, flip=-12, torso=(20, 0, -10), look=(0, -32, 1), wing=(.9, .6), lance=0,
    grab=dict(R=((.12, -.18, 1.58), (0, 0, 1))), free=dict(L=((.30, .62, .10), (.4, .8, .3), (0, 0, -1), CL)))
add('骑枪', (104, 8, 134, 20), (108, 8, 138, 20), v=(0, -13), pel=(-.20, 0, 2.86), yaw=-30, lean=10, torso=(32, 0, -4), look=(0, -34, 1), wing=(1., .9), lw=1, lpos=lance_at((.30, -.02, -.42), -90), th=-90, sR=.16, sL=-.24)
# 二 倒挂回马枪
add('倒挂', (2, 2, 4, 62), (34, 26, 118, 44), v=(0, 0), pel=(0, 0, 4.7), flip=180, yaw=-142, torso=(-6, 0, 8), look=(0, -20, 1), wing=(.3, .1), grip=(.10, -.50, .42), th=204, n=wheel(6), sR=.10, wL=0,
    free=dict(L=((.22, .40, .66), (.1, .3, 1), (-1, 0, 0), dict(limp=1.))))
add('倒掠', (4, 2, 4, 62), (48, 18, 124, 40), v=(8, 0), pel=(0, 0, 4.0), flip=172, yaw=-146, torso=(-14, 0, 10), look=(0, -34, 1), wing=(.5, .3), grip=(-.10, -.50, .36), th=176, n=wheel(6), sR=.10, wL=0,
    free=dict(L=((.52, .30, .48), (.7, .1, .7), (-.6, 0, .6), CL)))
add('倒刺', (0, 2, 6, 62), (30, 20, 112, 40), v=(6, 2), pel=(0, 0, 4.0), flip=152, yaw=-52, torso=(10, -6, 26), look=(180, -30, 1), wing=(.8, .5), grip=(.62, -.06, .30), th=213, n=wheel(6), sR=-.10, sL=.30)
# 三 以檐为弓
add('张弓', (-.80, -.28, -52), (.86, .20, 0), pel=(-.16, 0, 1.58), yaw=-62, lean=-14, torso=(-10, 4, -20), look=(0, 4, 1), wing=(.35, .2), grip=(.42, -.20, -.02), th=3, n=wheel(4), sR=-.36, sL=.34)
add('放箭', (-.80, -.28, -52), (.86, .20, 0), pel=(-.30, 0, 1.50), yaw=-56, lean=-22, torso=(-16, 6, -26), look=(0, 2, 1), wing=(.8, .5), lance=0,
    free=dict(R=((-.46, -.62, .16), (-.7, -.6, .3), (0, 0, -1), OP), L=((.52, .52, .10), (.7, .6, .1), (.3, -.5, -.8), OP)))
add('人箭', (-6, 2, 4, 64), (6, 3, 12, 64), v=(13, 0), pel=(0, 0, 1.62), flip=84, yaw=-42, torso=(-12, 0, -4), look=(0, 0, .8), wing=(.1, 1.), lance=0,
    free=dict(R=((.16, -.16, .92), (.1, 0, 1), (-1, 0, 0), CL), L=((-.24, .44, -.60), (-.2, .1, -1), (0, -1, 0), OP)))
# 四 雨帘
add('掀檐', (70, 4, 8, 20), (38, 6, 84, 40), v=(2, 3), pel=(0, 0, 4.9), flip=-52, yaw=-36, torso=(8, 0, -6), look=(0, 34, 1), wing=(.5, .3), grip=(.05, -.50, -.62), th=-104, n=wheel(6), sR=.05, wL=0, grab=dict(L=((-.62, .16, 1.36), (.1, 0, 1))))
add('帘后', (-.72, -.26, -42), (.56, .20, 4), pel=(-.14, 0, 1.60), yaw=-54, lean=8, torso=(8, 0, -26), look=(0, 0, 1), wing=(.3, .1), grip=(.24, -.26, .02), th=-4, n=wheel(4), sR=-.34, sL=.34)
add('破帘', (-1.22, -.22, -36), (.78, .20, 4), v=(4, 0), pel=(.04, 0, 1.22), yaw=6, lean=30, torso=(10, 0, 30), look=(0, 0, 1), wing=(.6, .7), grip=(.74, .02, .0), th=-3, n=wheel(4), sR=-.20, wL=0,
    free=dict(L=((-.42, .50, .0), (-.8, .5, .1), (0, 0, -1), CL)))
# 五 拿你当砣
add('踏空', (-10, 4, 34, 30), (36, 4, 26, 44), v=(-1, -3), pel=(0, 0, 5.2), flip=-14, yaw=-36, torso=(4, 0, -10), look=(0, -34, 1), wing=(.6, .5), grip=(.10, -.52, -.48), th=-38, n=wheel(6), sR=.10, wL=0, grab=dict(L=((.34, .10, 1.42), (.1, 0, 1))))
add('空刺', (-22, 6, 72, 50), (30, 8, 88, 50), v=(1.5, -9), pel=(0, 0, 4.2), flip=22, yaw=-22, torso=(16, 0, 14), look=(0, -20, 1), wing=(1., .8), grip=(.60, -.08, .04), th=-24, n=wheel(6), sR=-.20, sL=.30)
add('摔', (52, 14, 64, 40), (16, 12, 22, 30), pel=(0, 0, .56), flip=-82, yaw=-24, torso=(-10, 0, 0), look=(0, 40, .8), wing=(.1, .2), lance=0,
    free=dict(R=((.30, -.72, .20), (.4, -.8, .2), (1, 0, 0), dict(limp=1.)), L=((.36, .62, .40), (.4, .7, .6), (1, 0, 0), dict(limp=1.))))

def build(nm):
    global T, N
    T, N = (110, 114) if nm == '倒挂' else (40, 44)
    from engine import Rig, Body, Move, Feet
    r = Rig(); b = Body(r); R, L, k = P[nm]; k = dict(k); v = k.pop('v', (0, 0)); lance = k.pop('lance', 1); grab, free = k.pop('grab', {}), k.pop('free', {}); m = Move(b, nm, N)
    d = dict(lean=0, roll=0, flip=0, torso=(0, 0, 0), look=(0, 0, 1), neck=0, tiltH=0, lw=0, wR=1, wL=1, blades=1.); d.update(k); p = d['pel']; at = lambda t: (p[0] + v[0] * (t - T) / 60, p[1], p[2] + v[1] * (t - T) / 60)
    for sd, q in (('R', R), ('L', L)):
        if len(q) == 4: f = m.feet[sd] = Feet(0, -.24 if sd == 'R' else .2, 0).air(N, 0); f.segs[0]['ends'] = 'both'; d['leg' + sd] = q
        elif v[0]: m.feet[sd] = Feet(q[0] - v[0] * T / 60, *q[1:]).slide(N, q[0] + v[0] * (N - T) / 60, p=1.)
        else: m.feet[sd] = Feet(*q).plant(N)
    for t in (0, T, N):
        q = dict(d, pel=at(t))
        if d['lw']: q['lpos'] = tuple(np.array(d['lpos']) + np.array(at(t)) - p)
        m.key(t, **q)
    for sd, (o, dr) in grab.items(): m.grab(sd, 0, N, (lambda t, o=o, dr=dr: (np.array(at(t)) + o, np.array(dr, float))), (0, 0)); m.shape[sd] = [(0, {'grip': 1.})]; m.key(0, **{'w' + sd: 0.})
    for sd, (a, f, q, sh) in free.items(): m.hand_free(sd, [(0, a, f, q)]); m.shape[sd] = [(0, sh)]; [m.key(t, **{'w' + sd: 0.}) for t in (0, T, N)]
    if nm.startswith('倒'): m.limp = lambda t: .04
    m.build(); st = m.frames[T]; i, H = r.i, st['h']; o = {nm + '_V': r.skin(st).astype('f4')}; W = r.lance(st)
    if lance: o[nm + '_W'] = W.astype('f4')
    Ln = st['lance']; f = lambda s: Ln['o'] + Ln['M'][:, 1] * s; o[nm + '_p'] = np.array([st['fist']['R'], st['fist']['L'], f(2.985), f(-.445), H[i['head']], H[i['hips']], H[i['foot_R']], H[i['foot_L']]], 'f4'); return nm, o

if __name__ == '__main__':
    from flat import view, sheet; from multiprocessing import get_context; from engine import Rig
    t = time.time(); names = sys.argv[1:] or list(P); out = {}; f = where.OUT + 'pose/eave.npz'
    if os.path.exists(f) and sys.argv[1:]: out = dict(np.load(f))
    with get_context('spawn').Pool(3) as pool:
        for nm, o in pool.imap_unordered(build, names): out = {k: v for k, v in out.items() if not k.startswith(nm + '_')}; out.update(o)
    r = Rig(); out.update(top_F=r.F, top_UV=r.UV.astype('f4'), top_mat=r.mat, top_LF=r.LF, top_LUV=r.LUV.astype('f4'), top_LV=r.LV.astype('f4')); np.savez(f, **out); ims = []
    C = np.array([[.16, .16, .17], [.86, .84, .76], [.30, .30, .32]])[r.mat]; print(r.P.shape, r.F.shape, r.UV.shape, np.shape(r.mat), r.LF.shape, r.LUV.shape)
    for n in names:
        V = out[n + '_V']; c = float(V[:, 2].min()); q = [(V - [0, 0, max(0, c - .3)], r.F, C if len(C) == len(r.F) else C[r.F[:, 0]])]
        if n + '_W' in out: q.append((out[n + '_W'] - [0, 0, max(0, c - .3)], r.LF, np.array([[.92, .90, .82]]).repeat(len(r.LF), 0)))
        ims.append(view(q, 440, 330, 62, -3.6, -.4, note=n))
    print(sheet(ims, 5, where.OUT + 'pose/eave.jpg'), round(time.time() - t, 1), 's')
