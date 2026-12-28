"""裁缝在分镜里的姿势册 → pose/tailor.npz：名字_V 身子（59141 点）、名字_R / 名字_L 剪刃（没有就不存）、名字_p 点（右握、左握、右刃尖、左刃尖、头、胯、右腕、左腕）。"""
import os, sys, time, math, numpy as np, where
os.environ.setdefault('TAILOR_DATA', where.DATA + 'tailor')
sys.path.insert(0, where.TAILOR); sys.path.insert(0, where.HERE)
import moves_dance as D
from moves_dance import arm, wheel
S2, RING = 1.45, -.385
P = {}
def add(nm, R, L, /, **k): P[nm] = (nm, R, L, k)
air = lambda leg, at=None: dict(leg=leg, **({'at': at} if at else {}))
def old(nm, new, **k): n, R, L, d = D.POSE[nm]; add(new, R, L, **dict(d, **k))
JT = dict(joint=1, size=S2, jyR=RING, jyL=RING, open=3)
old('站', '站'); old('滑', '滑'); old('空抱', '空抱', go=1.6); old('转', '转', spin=1.7); old('行礼', '行礼'); old('被架开', '被架开'); old('大跳', '大跳'); old('平刺', '平刺')
# 一 空抱圆舞：末了甩出去 / 背身接住
add('甩手', (-.24, -.05, -30), air((52, 4, 8, 60)), yaw=-20, lean=-24, roll=0, p=(-.20, 1.60), tor=(-18, 0, -8), look=(0, 2, 1), tiltH=4,
    free=('R', arm('R', -34, -20, 1.0), (.9, .3, -.62), (0, -.3, -1), dict(open=1.)), L=(arm('L', 34, 148, .98), wheel(-10), 182))
add('背接', (.46, .10, 152), (-.04, .0, 176), yaw=165, lean=-4, roll=0, p=(.02, 1.62), tor=(-14, 0, -20), look=(62, 6, .9), tiltH=6, ptR=1.,
    R=(arm('R', 6, 146, .98), wheel(6), 5), L=(arm('L', -30, 34, .97), wheel(-10), 214))
add('斜转', (0.0, 0.0, -70), air((62, 4, 124, 56)), spin=1.7, yaw=-88, lean=0, roll=-9, p=(0., 1.62), tor=(-8, -8, 0), look=(20, -8, .9), tiltH=6, ptR=1., outL=66,
    R=(arm('R', 20, 84, 1.), wheel(6), 158), L=(arm('L', -14, 76, 1.), wheel(-6), -26))
# 二 裙里藏锋
add('引裙', (-.10, -.06, -60), (.10, .04, -30), yaw=-68, lean=-4, roll=0, p=(.02, 1.632), tor=(-14, 0, 0), look=(0, 30, 1), tiltH=0, ptR=1., ptL=1., spin=.5,
    R=(arm('R', 50, 84, 1.), wheel(10), 126), L=(arm('L', 50, 84, 1.), wheel(-10), 54))
add('破布', (-1.02, -.10, -30), (.44, .02, -6), go=4., yaw=-14, lean=28, roll=0, p=(-.04, 1.24), tor=(-8, 0, -8), look=(0, 0, 1), tiltH=0, ptR=1., kneeL=14,
    R=(arm('R', -14, -14, 1.02), wheel(4), -3), L=(arm('L', 6, 10, 1.05), wheel(-4), 3))
# 三 立剪
add('旗', air((-10, 2, 4, 62)), air((20, 2, 16, 62)), flip=-74, yaw=-58, lean=0, roll=0, p=(1.24, 1.98), tor=(-10, 0, 0), look=(0, 0, 1), turn=5.5,
    at=('R', -1.24, 0., -.86), R=((0, 0, 0), wheel(6), -90), L=((0, 0, 0), wheel(6), -90), **dict(JT, open=17))
add('拆剪', air((-46, 10, 74, 60), (-.5, -.1, -10)), air((64, 6, 50, 60), (.6, .1, -10)), go=2.5, hop=.6, yaw=-38, lean=4, roll=0, p=(0, 2.36), tor=(-18, 0, 4), look=(0, -18, 1), tiltH=0,
    R=(arm('R', 62, 74, 1.), wheel(14), 142), L=(arm('L', 66, 60, 1.), wheel(-10), 62))
add('交剪', (-.92, -.10, -34), (.38, .04, -6), go=2.4, yaw=-20, lean=24, roll=0, p=(-.10, 1.20), tor=(8, 0, -6), look=(0, 4, 1), tiltH=0, ptR=1., kneeL=14,
    R=(arm('R', 20, -18, .98), wheel(8), -27), L=(arm('L', -24, -8, .98), wheel(-8), 27))
# 四 影子先动：幕上那个影子的样子（人不露面）
add('张剪', (-.84, -.10, -30), (.42, .05, -6), go=2., yaw=-26, lean=20, roll=0, p=(-.04, 1.24), tor=(8, 0, -8), look=(0, 0, 1), tiltH=0, ptR=1.,
    at=('R', .92, 0., .42), R=((0, 0, 0), wheel(3), -2), L=((0, 0, 0), wheel(3), -2), **dict(JT, open=52, size=1.7))
# 五 请舞
add('搂', (-.62, -.12, -24), (.02, .10, -8), go=1.8, yaw=-34, lean=12, roll=0, p=(-.10, 1.36), tor=(14, 0, -4), look=(0, -64, 1), tiltH=6, ptR=1., kneeL=14,
    free=('L', None, (.55, -.80, -.2), (-.8, -.5, 0), dict(open=1.)), at=('L', .72, .15, -.10), R=(arm('R', 40, 104, .98), wheel(14), 146))
add('下腰', (-.80, -.10, -30), (.30, .10, -6), yaw=-22, lean=40, roll=0, p=(.04, 1.10), tor=(22, 0, -4), look=(0, -40, 1), tiltH=0, ptR=1., kneeL=16,
    free=('L', None, (.8, -.3, .3), (-.3, -.4, .9), dict(open=1.)), at=('L', .80, .10, -.24), atR=(.52, -.30, .92), R=((0, 0, 0), wheel(4), -8))

def build(nm):
    from engine import Rig, Body
    r = Rig(); b = Body(r); n, R, L, k = P[nm]; k = dict(k)
    free, at, atR, turn = (k.pop(q, None) for q in ('free', 'at', 'atR', 'turn'))
    m = D.book(b, nm, [(n, R, L, k)]); T = 50
    for t in [q[0] for q in m.keys['pel']]:
        if at: m.hands_at(t, at[0], *at[1:])
        if atR: m.hands_at(t, 'R', *atR)
    if free:
        sd, pos, fing, palm, shape = free
        if pos is None: pos = m.keys['grip' + sd][0][1]
        m.hand_free(sd, [(0, pos, fing, palm)]); m.shape[sd] = [(0, shape)]; m.key(0, **{'w' + sd: 0.}); m.show[sd] = [(0, 0)]
    if turn: m.turn = ((lambda t: turn * (t - T)), np.zeros(3))
    m.build(); st = m.frames[T]; o = {nm + '_V': r.skin(st['h'], st['R']).astype('f4')}; i = r.i; H = st['h']; pts = []
    for s in 'RL':
        q = st['blade'][s]
        if q['show']: o[f'{nm}_{s}'] = (q['o'] + r.SV * q['s'] @ q['M'].T).astype('f4')
    for s in 'RL': pts.append(st['blade'][s]['G'])
    for s in 'RL': q = st['blade'][s]; pts.append(q['o'] + q['M'][:, 1] * 1.045 * q['s'])
    pts += [H[i['head']], H[i['hips']], H[i['hand_R']], H[i['hand_L']]]; o[nm + '_p'] = np.array(pts, 'f4'); return nm, o

if __name__ == '__main__':
    from flat import view, sheet; from multiprocessing import get_context; from engine import Rig
    t = time.time(); names = sys.argv[1:] or list(P); out = {}; f = where.OUT + 'pose/tailor.npz'
    if os.path.exists(f) and sys.argv[1:]: out = dict(np.load(f))
    with get_context('spawn').Pool(4) as pool:
        for nm, o in pool.imap_unordered(build, names): out = {k: v for k, v in out.items() if not k.startswith(nm + '_')}; out.update(o)
    np.savez(f, **out); r = Rig(); ims = []
    np.savez(where.OUT + 'pose/top_tailor.npz', F=r.F, FUV=r.FUV, SV=r.SV, SF=r.SF, SUV=r.SUV)      # 网格怎么连、贴图坐标：rend.tailor 要读
    for n in names:
        q = [(out[n + '_V'], r.F, np.clip(r.FC * .9 + .2, 0, 1))] + [(out[f'{n}_{s}'], r.SF, np.array([[.9, .9, .86]])  .repeat(len(r.SF), 0)) for s in 'RL' if f'{n}_{s}' in out]
        ims.append(view(q, 440, 330, 88, -2.5, -.2, note=n))
    print(sheet(ims, 5, where.OUT + 'pose/tailor.jpg'), round(time.time() - t, 1), 's')
