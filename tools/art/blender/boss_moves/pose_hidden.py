"""隐藏 BOSS（满壳的自己）在分镜里的姿势册 → pose/hidden.npz：名字_V 身子、名字_S 剑、名字_W 线环、名字_H / 名字_R 每根骨头在哪、朝哪（火要用）、名字_c 每块壳的中心、名字_p（剑根、右腕、左腕、剑尖、头、胯、胸）。
姿势直接用主角那本册子（他就是你），另加几个他自己的；尺寸按他的腿长、臂长放大。"""
import os, sys, time, numpy as np, where
os.environ.setdefault('TAPER_ANIM', where.ANIM); os.environ.setdefault('HB_RIG', where.DATA + 'hidden/绑骨.npz'); os.environ.setdefault('HB_PACK', where.DATA + 'hidden')
sys.path[:0] = [where.HIDDEN, where.ANIM, where.HERE]
import stage as HS; HS.join()
from score import wheel
import pose_hero as PH
A = PH.A; X = {}
def add(nm, R, L, /, blade=None, free=None, freeR=None, **k): X[nm] = (R, L, blade, free, freeR, k)
OPENH = ((.30, .34, .05), (.8, .3, .4), (0, 0, -1))
add('看海', (.10, -.12, 60), (-.08, .10, 84), yaw=72, lean=-1, pel=(0, 0, .895), torso=(-2, 0, 0), look=(84, 2, 1), grip=(.06, -.22, -.46), th=-62, n=wheel(), lw=0, free=((.06, .24, -.44), (.1, 0, -1), (0, -1, 0)))
add('拽线', (-.50, -.14, -40), (.30, .12, -4), yaw=-46, lean=-14, pel=(-.16, 0, .72), torso=(-8, 0, -16), look=(0, -8, 1), grip=(-.10, -.36, -.30), th=214, n=wheel(12), lw=0, free=((.22, .10, -.06), (.8, -.3, .3), (0, -.6, -.8)))
add('举环', (-.20, -.14, -40), (.20, .14, 10), yaw=-20, lean=-8, pel=(0, 0, .86), torso=(-12, 0, 0), look=(0, 30, 1), grip=(.10, -.42, .40), th=62, n=wheel(8), lw=0, free=((.12, .46, .44), (.1, .4, .9), (.9, 0, 0)))
add('受缚', (-.16, -.12, -34), (.12, .12, -4), yaw=-30, lean=12, pel=(-.02, 0, .80), torso=(16, 0, 6), look=(0, -20, 1), grip=(.10, -.20, -.34), th=-96, n=wheel(8), lw=0, free=((.12, .18, -.34), (.3, -.2, -.9), (0, -1, 0)))
add('踉跄', (-.54, -.14, -36), A(30, 8, 40, 40), yaw=-36, lean=-22, pel=(-.14, 0, .80), torso=(-10, 8, 10), look=(0, 4, 1), grip=(.10, -.44, .06), th=150, n=wheel(14), lw=0, free=((.10, .48, .12), (.2, .8, .4), (0, 0, -1)))
add('起身', (-.44, -.14, -40), (.24, .12, -4), yaw=-30, lean=36, pel=(-.08, 0, .56), torso=(20, 0, -6), look=(0, 0, 1), grip=(.30, -.30, .04), th=70, n=wheel(8), lw=0, free=((.40, .28, -.14), (.7, .1, -.6), (0, -.6, -.8)))
def pose(s, nm):
    R, L, blade, free, freeR, k = X[nm] if nm in X else PH.P[nm]; kl, ka = s.kleg, s.karm; B = s.B; m = s.m = s.make(nm, 9); d = dict(lean=0, roll=0, flip=0, torso=(0, 0, 0), look=(0, 0, 1), lw=0, rw=1, neck=0); d.update(k)
    d['pel'] = tuple(s.ppel(d['pel'])); d['grip'] = tuple(np.array(d['grip']) * ka)
    for sd, q in (('R', R), ('L', L)):
        if isinstance(q, dict): m.feet[sd] = B.Feet(0, s.fy(-.1 if sd == 'R' else .1), 0).air(400, 0); m.feet[sd].t = 400; m.feet[sd].segs[0]['t0'] = -400.; d['leg' + sd] = q['leg']
        else: m.feet[sd] = B.Feet(q[0] * kl, s.fy(q[1]), q[2]).plant(400)
    m.key(0, **d)
    if free: m.hand_free('L', [(0, tuple(np.array(free[0]) * ka), *free[1:])])
    if blade: m.hand_blade('L', [(0, 1.)], s=blade * 1.05)
    if any(isinstance(q, dict) for q in (R, L)):
        ac = m._air_curves
        def cur():
            for sd in 'RL':
                for sg in m.feet[sd].segs:
                    if sg['kind'] == 'air': m.airc[(sd, sg['t0'])] = B.Curve([(0, d['leg' + sd])])
        m._air_curves = cur
    return m.build()[-1]
NAMES = ['看海', '起手', '砍', '斜砍', '撩', '刺', '穿', '架', '拽线', '举环', '受缚', '踉跄', '起身', '站', '单膝']
if __name__ == '__main__':
    from flat import view, sheet
    t = time.time(); f = where.OUT + 'pose/hidden.npz'; names = sys.argv[1:] or NAMES; out = dict(np.load(f)) if os.path.exists(f) and sys.argv[1:] else {}; s = HS.HiddenStage('x', 9); r = s.r; i = r.i; ims = []
    P = list(r.pieces)
    for n in names:
        try: st = pose(s, n)
        except Exception as e: import traceback; traceback.print_exc(); print(n, repr(e)); continue
        V, S = r.skin(st); W = r.ring(st); H = st['head']; out[n + '_V'], out[n + '_S'], out[n + '_W'] = V.astype('f4'), S.astype('f4'), W.astype('f4'); out[n + '_H'], out[n + '_R'] = H.astype('f4'), st['Rw'].astype('f4'); c = r.centers(st)
        out[n + '_c'] = np.array([c[q] if isinstance(c, dict) and q in c else [np.nan] * 3 for q in P], 'f4') if isinstance(c, dict) else np.asarray(c, 'f4')
        out[n + '_p'] = np.array([st['G'], st['wrist']['R'], st['wrist']['L'], st['G'] + st['d'] * r.blade_tip, H[i['head']], H[i['hips']], H[i['chest']], W.mean(0)], 'f4')
        dark = np.array([.16 if q in ('黑影身子', '战裤') else .74 for q in P]); col = np.repeat(dark[r.I][:, None], 3, 1); ims.append(view([(V, r.T, col), (S, r.ST, np.array([[.9, .8, .5]]).repeat(len(r.ST), 0)), (W, r.RT, np.array([[.3, .3, .34]]).repeat(len(r.RT), 0))], 380, 320, 105, -1.7, -.2, note=n))
    out.update(T=r.T, I=r.I, UV=r.UV, ST=r.ST, SUV=r.SUV, RT=r.RT, RUV=r.RUV, pieces=np.array(P)); np.savez(f, **out); print(P); print(sheet(ims, 5, where.OUT + 'pose/hidden.jpg'), round(time.time() - t, 1), 's')
