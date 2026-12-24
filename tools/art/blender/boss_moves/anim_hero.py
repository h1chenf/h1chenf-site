"""主角在会动的样片里的动作：用 body3 把姿势册里的姿势按时间串起来。hero_clip(...) → 每一格的身子、刀、几个点。"""
import sys, numpy as np, where
sys.path.insert(0, where.ANIM); sys.path.insert(0, where.HERE)
import pose_hero as PH
from pose_hero import Rig3, Body, Move, Feet, HANG
_r = {}
def rig():
    if not _r: r = Rig3(); _r['r'] = r; _r['b'] = Body(r)
    return _r['r'], _r['b']
def hero_clip(name, n, foot, keys, ticks, hits=()):
    """n 一共几格（每秒 60）；foot = {'R': (起点 x, y, yaw, [(kind, 到, ...)]), 'L': …}；keys = [(第几格, 姿势名, x, y, 要改的…)]。往前 = +x。"""
    r, b = rig(); m = Move(b, name, n); m.peel = True; fr, bl = [], []
    for sd in 'RL':
        x, y, w, seg = foot[sd]; f = Feet(x, y, w)
        for q in seg: getattr(f, q[0])(*q[1:-1], **q[-1]) if isinstance(q[-1], dict) else getattr(f, q[0])(*q[1:])
        m.feet[sd] = f
    for t, nm, x, y, o in keys:
        R, L, blade, free, freeR, k = PH.P[nm]; d = dict(lean=0, roll=0, flip=0, torso=(0, 0, 0), look=(0, 0, 1), lw=0, rw=1, neck=0); d.update(k); d.update(o); pz = d['pel']; d['pel'] = (x + pz[0], y + pz[1], o.get('z', pz[2])); d.pop('z', None)
        for sd, q in (('R', R), ('L', L)):
            if isinstance(q, dict): d.setdefault('leg' + sd, q['leg'])
        d['lw'] = 1 if d['lw'] else 0; m.key(t, **d); fr.append((t, *(free or HANG))); bl.append((t, float(bool(blade)), blade or .48))
    m.hand_free('L', fr)
    if any(q[1] for q in bl): m.hand_blade('L', [(t, w) for t, w, _ in bl], s=max(q[2] for q in bl))
    F = m.build(); o = []
    for t in ticks:
        st = F[min(int(t), len(F) - 1)]; V, S = r.skin(st, st['c']['fist']); H = st['head']; i = r.i; o.append((V.astype('f4'), S.astype('f4'), np.array([st['G'] - st['d'] * .195, st['wrist']['R'], st['wrist']['L'], st['G'] + st['d'] * r.blade_tip, H[i['head']], H[i['hips']], st['G']], 'f4')))
    return o
def strip(o, out, cols=8, step=1, **k):
    from flat import view, sheet; r, _ = rig(); c = {8: .45, 6: .5, 9: .12, 5: .3, 4: .24}; col = np.repeat(np.array([c.get(q, .2) for q in r.I])[:, None], 3, 1); ims = []
    for i in range(0, len(o), step): V, S, p = o[i]; ims.append(view([(V, r.T, col), (S, r.ST, np.array([[.85, .87, .9]]).repeat(len(r.ST), 0))], 230, 200, 74, p[5][0] - 1.5, -.2, note=str(i)))
    return sheet(ims, cols, out)
