"""主角在分镜里的姿势册。跑一遍存成 pose/hero.npz：名字_V 身子、名字_S 刀、名字_p 几个点（刀环、右腕、左腕、刀尖、头、胯）。"""
import sys, os, time, numpy as np, where
sys.path.insert(0, where.ANIM); sys.path.insert(0, where.HERE)
from body3 import Rig3, Body, Move, Feet, plane, wheel
HANG = ((.15, .19, -.41), (.42, 0, -.9), (0, -1, .1))
A = lambda *leg: dict(leg=leg)
# 名字: (右脚, 左脚, 身子..., 附加)
P = {}
def add(nm, R, L, /, blade=None, free=None, freeR=None, **k): P[nm] = (R, L, blade, free, freeR, k)
G = dict(yaw=-40, lean=22, torso=(14, 0, -12), grip=(.27, -.27, -.24), th=50, n=wheel(4), lw=0)
add('站', (.17, -.11, 0), (-.03, .10, 0), yaw=-14, lean=2, pel=(0, 0, .895), grip=(.12, -.19, -.44), th=-46, n=wheel(), lw=0, free=HANG)
add('望', (-.12, -.12, -30), (.10, .12, -4), yaw=-34, lean=-3, pel=(0, 0, .89), torso=(-4, 0, 0), look=(0, 16, 1), grip=(.10, -.20, -.44), th=-58, n=wheel(8), lw=0, free=HANG)
add('抬头', (-.18, -.12, -34), (.14, .12, -4), yaw=-36, lean=-5, pel=(-.02, 0, .88), torso=(-10, 0, 0), look=(0, 44, 1), grip=(.12, -.24, -.40), th=-30, n=wheel(10), lw=0, free=HANG)
add('架', (-.46, -.15, -38), (.20, .10, 0), pel=(-.10, 0, .66), blade=.48, **G)
add('架紧', (-.62, -.16, -40), (.12, .10, -4), pel=(-.24, 0, .60), blade=.48, **dict(G, lean=30, torso=(20, 0, -10), th=64, grip=(.24, -.24, -.12)))
add('架高', (-.42, -.16, -40), (.22, .12, -4), yaw=-34, lean=4, pel=(-.10, 0, .60), torso=(0, 0, -8), look=(0, 30, 1), grip=(.24, -.24, .16), th=14, n=wheel(10), lw=0, blade=.52)
add('架顶', (-.30, -.16, -40), (.30, .12, -4), yaw=-34, lean=0, pel=(-.02, 0, .50), torso=(-6, 0, -8), look=(0, 50, 1), grip=(.14, -.24, .26), th=6, n=wheel(10), lw=0, blade=.56)
add('低头', (-.42, -.18, -46), (.36, .14, -6), yaw=-30, lean=62, pel=(-.10, 0, .44), torso=(26, 0, -10), look=(0, 6, .8), grip=(.16, -.30, -.18), th=196, n=wheel(20), lw=0, free=((.40, .22, -.22), (.7, 0, -.7), (0, -1, 0)))
add('后闪', (-.52, -.12, -24), A(46, 6, 40, 40), yaw=-26, lean=-30, pel=(-.18, 0, .74), torso=(-12, 0, -6), look=(0, -6, 1), grip=(.12, -.34, -.24), th=214, n=wheel(16), lw=0, free=((.24, .40, -.12), (.6, .6, .2), (0, 0, -1)))
add('后跳', A(-10, 10, 70, 40), A(52, 6, 60, 40), yaw=-24, lean=-24, pel=(0, 0, 1.12), torso=(-6, 0, -6), look=(0, -8, 1), grip=(.10, -.34, -.22), th=220, n=wheel(16), lw=0, free=((.30, .38, .0), (.7, .5, .3), (0, 0, -1)))
add('侧滚', A(70, 14, 110, 30), A(96, 10, 90, 30), yaw=-20, lean=0, flip=52, pel=(0, 0, .52), torso=(34, 0, 0), look=(0, 0, .3), grip=(.16, -.30, -.10), th=190, n=wheel(20), lw=0, free=((.34, .24, -.20), (.7, 0, -.7), (0, -1, 0)))
add('背架', (-.34, -.14, -20), (.26, .12, -10), yaw=-18, lean=16, pel=(-.02, 0, .70), torso=(10, 0, -22), look=(-150, 8, 1), grip=(-.06, -.24, .30), th=214, n=wheel(18), lw=0, free=((.36, .26, -.16), (.8, .1, -.3), (0, -1, 0)))
add('砍', (.42, -.12, -6), (-.42, .14, 30), yaw=26, lean=22, pel=(.08, 0, .70), torso=(12, 0, 18), grip=(.50, .02, -.06), th=4, n=wheel(10), lw=1)
add('斜砍', (.44, -.12, -6), (-.44, .14, 34), yaw=32, lean=26, pel=(.10, 0, .66), torso=(14, 0, 22), grip=(.44, .10, -.24), th=-36, n=wheel(24), lw=1)
add('撩', (.40, -.12, -6), (-.42, .14, 34), yaw=30, lean=6, pel=(.08, 0, .72), torso=(-6, 0, 20), grip=(.46, .06, .24), th=52, n=wheel(-14), lw=1)
add('刺', (.50, -.10, 0), (-.56, .14, 40), yaw=40, lean=24, pel=(.10, 0, .62), torso=(6, 0, 26), grip=(.52, .06, -.02), th=0, n=wheel(4), lw=0, free=((-.20, .40, -.10), (-.8, .5, 0), (0, 0, -1)))
add('起手', (-.36, -.14, -40), (.22, .12, -4), yaw=-48, lean=6, pel=(-.10, 0, .74), torso=(2, 4, -30), grip=(-.06, -.24, .16), th=140, n=wheel(18), lw=1)
add('被搂', (-.06, -.10, -10), (.12, .10, 0), yaw=-8, lean=-12, pel=(0, 0, .885), torso=(-14, 0, 0), look=(0, 0, 1), grip=(.06, -.36, -.36), th=-100, n=wheel(10), lw=0, free=((.30, .24, .06), (.4, .1, .9), (.9, 0, 0)))
add('下腰', (.02, -.10, -10), A(34, 8, 30, 40), yaw=-16, lean=-52, pel=(0, 0, .74), torso=(-34, 0, 0), look=(0, -34, 1), grip=(.0, -.44, .10), th=250, n=wheel(20), lw=0, free=((.50, .16, .16), (1, 0, .2), (0, 0, 1)))
add('单膝', (-.40, -.14, -20), (.26, .12, -6), yaw=-26, lean=20, pel=(-.10, 0, .44), torso=(18, 0, 0), look=(0, 6, 1), grip=(.34, -.26, -.36), th=-78, n=wheel(6), lw=0, free=((.36, .26, -.30), (.5, 0, -.8), (0, -1, 0)), kneeR=-8)
add('被吊', A(6, 6, 26, 50), A(24, 6, 46, 50), yaw=-30, lean=10, pel=(0, 0, 1.0), torso=(-14, 0, 6), look=(0, 34, 1), grip=(.18, -.30, -.40), th=-70, n=wheel(8), lw=0, free=((.06, .10, .52), (0, 0, 1), (.9, 0, 0)))
add('空架', A(-16, 8, 74, 50), A(40, 8, 84, 50), yaw=-34, lean=10, pel=(0, 0, 1.0), torso=(4, 0, -10), look=(0, 14, 1), grip=(.24, -.26, .02), th=74, n=wheel(4), lw=0, blade=.48)
add('空落', A(-8, 10, 60, 40), A(56, 8, 90, 40), yaw=-24, lean=20, pel=(0, 0, 1.0), torso=(12, 0, 0), look=(0, -30, 1), grip=(.24, -.28, .34), th=120, n=wheel(12), lw=1)
add('穿', (-.62, -.10, 0), (.52, .10, 0), yaw=-14, lean=48, pel=(.02, 0, .52), torso=(16, 0, 0), look=(0, 14, 1), grip=(-.10, -.32, -.24), th=196, n=wheel(16), lw=0, free=((.10, .30, -.34), (-.4, .2, -.8), (0, -1, 0)))
add('跑', (.42, -.10, 0), A(-40, 4, 70, 40), yaw=10, lean=24, pel=(.08, 0, .82), torso=(8, 0, 10), look=(0, 0, 1), grip=(-.10, -.32, -.30), th=204, n=wheel(14), lw=0, free=((.36, .22, -.14), (.8, -.2, .3), (0, -.4, -1)))
add('倒退', (-.62, -.14, -36), (.10, .12, -4), yaw=-34, lean=-10, pel=(-.22, 0, .72), torso=(-4, 6, -8), look=(0, 0, 1), grip=(.20, -.30, .10), th=112, n=wheel(10), lw=0, free=((.36, .36, .06), (.6, .6, .3), (0, 0, -1)))
add('仰倒', A(58, 14, 50, 30), A(40, 14, 70, 30), yaw=-20, lean=0, flip=-62, pel=(0, 0, .46), torso=(-6, 0, 0), look=(0, 24, 1), grip=(.10, -.40, .20), th=150, n=wheel(16), lw=0, free=((.06, .44, .22), (.1, .8, .5), (0, 0, -1)))

def pose(b, name):
    R, L, blade, free, freeR, k = P[name]
    m = Move(b, name, 9); m.peel = True
    d = dict(lean=0, roll=0, flip=0, torso=(0, 0, 0), look=(0, 0, 1), lw=0, rw=1, neck=0); d.update(k)
    for sd, q in (('R', R), ('L', L)):
        if isinstance(q, dict):
            m.feet[sd] = Feet(0, -.1 if sd == 'R' else .1, 0).air(400, 0); m.feet[sd].t = 400; m.feet[sd].segs[0]['t0'] = -400.
            d['leg' + sd] = q['leg']
        else: m.feet[sd] = Feet(*q).plant(400)
    m.key(0, **d)
    if free: m.hand_free('L', [(0, *free)])
    if blade: m.hand_free('L', [(0, *HANG)]); m.hand_blade('L', [(0, 1.)], s=blade)
    if any(isinstance(q, dict) for q in (R, L)):       # 悬着的腿：直接按写的角度摆，不要起落时的过渡
        from body3 import Curve
        ac = m._air_curves
        def cur():
            for sd in 'RL':
                for sg in m.feet[sd].segs:
                    if sg['kind'] == 'air': m.airc[(sd, sg['t0'])] = Curve([(0, d['leg' + sd])])
        m._air_curves = cur
    fr = m.build(); return m, fr[-1]

if __name__ == '__main__':
    from flat import view, sheet
    t = time.time(); r = Rig3(); b = Body(r); names = sys.argv[1:] or list(P); out = {}
    if os.path.exists(where.OUT + 'pose/hero.npz') and sys.argv[1:]: out = dict(np.load(where.OUT + 'pose/hero.npz'))
    ims = []
    for n in names:
        try: m, st = pose(b, n)
        except Exception as e: print(n, repr(e)); continue
        V, S = r.skin(st, st['c']['fist']); H = st['head']; i = r.i
        out[n + '_V'], out[n + '_S'] = V.astype('f4'), S.astype('f4')
        out[n + '_p'] = np.array([st['G'] - st['d'] * .195, st['wrist']['R'], st['wrist']['L'], st['G'] + st['d'] * r.blade_tip, H[i['head']], H[i['hips']], st['G']], 'f4')
        c = {8: .45, 6: .5, 9: .12, 5: .3, 4: .24}; col = np.array([c.get(k, .2) for k in r.I]); col = np.repeat(col[:, None], 3, 1)
        ims.append(view([(V, r.T, col), (S, r.ST, np.array([[.85, .87, .9]]).repeat(len(r.ST), 0))], 300, 250, 100, -1.5, -.2, note=n))
    out['T'], out['I'], out['ST'], out['SI'] = r.T, r.I, r.ST, r.SI
    np.savez(where.OUT + 'pose/hero.npz', **out)
    print(sheet(ims, 7, where.OUT + 'pose/hero.jpg'), round(time.time() - t, 1), 's')
