"""黑衣面具男：把各件拼到一起。base() 大形，detail() 把图上的大褶推进形里，shade() 给每个点定颜色。"""
import numpy as np
from sdfkit import *
from pm import *
import black_body as bb, black_cloth as bc
from paint import *
GRP = dict(head='头', mask='罩', hand='手', pants='裤', boot='靴', coat='衣', shirt='衣', lapel='领', collar='立', sleeve='袖', cuff='口', tail='摆', flap='条', tog='扣')
def ringed(P):
    q = quads(*P.shape[:2], True); V = P.reshape(-1, 3); n = P.shape[1]; k = min(4, len(P)-1)*n; c = P.mean(1); C = np.repeat((c[:-1]+c[1:])/2, n, 0); a = face_out(V, q[:k], C[:k]); return V, q if (a[0] == q[0]).all() else q[:, [0, 3, 2, 1]].copy()
def coatfield():
    f = Field(); R = np.array(bc.COAT); C = curve(np.c_[(R[:, 1]+R[:, 2])/2, (R[:, 3]+R[:, 4])/2, bb.fz(R[:, 0]), (R[:, 2]-R[:, 1])/2, (R[:, 4]-R[:, 3])/2], step=2.); f.chain(C[:, :3], C[:, 3], C[:, 4], side=(1, 0, 0), e=2.45, vert=True); return f
def base():
    out = []; ad = lambda n, V, Q, k, **kw: out.append(dict(name=n, V=np.asarray(V, np.float32), Q=np.asarray(Q, np.int32), kind=k, grp=GRP[k], **kw))
    def two(P, th, n, k, sgn):      # 薄片：两面；sgn 说外面朝哪
        V, Q, ij, ins = sheet(P, th); m = P.shape[0]*P.shape[1]; N = normals(V[:m], quads(*P.shape[:2], False))
        if (N*sgn(V[:m])).sum() < 0: V, Q, ij, ins = sheet(P[:, ::-1], th)
        ad(n, V, Q, k, ij=ij, ins=ins, nv=P.shape[0], nu=P.shape[1]); return out[-1]
    f = bb.head(); V, Q = f.mesh(.75); V = smooth(V, Q, 2, .5); ad('头', V, Q, 'head'); k = bb.mask_cut(V); V2, Q2 = clip(V, Q, k); V2, Q2, ins = shell(V2, Q2, 1.9, .3); ad('半面具', V2, Q2, 'mask', ins=ins)
    V, Q = bb.glove().mesh(.75); ad('手套左', V, Q, 'hand'); ad('手套右', *flip(V, Q), 'hand'); V, Q = bb.pants().mesh(1.6); V = smooth(V, Q, 14, .5); ad('裤', V, Q, 'pants'); V, Q = bb.boot().mesh(.9); V = bb.bootflat(smooth(V, Q, 5, .5)); ad('靴左', V, Q, 'boot'); ad('靴右', *flip(V, Q), 'boot')
    cf = coatfield(); V, Q = ringed(bc.coat()); ad('外套', V, Q, 'coat')
    for s in 'LR': two(bc.lapel(cf, s), 1.5, '翻领'+s, 'lapel', lambda V: np.array([0, -1., .1]))
    two(bc.collar(), 1.7, '立领', 'collar', lambda V: (V-np.array([0, 14, 0]))*[1, 1, 0])
    for n, P, k in (('袖', bc.sleeve(), 'sleeve'), ('袖口', bc.cuff(), 'cuff')): V, Q = ringed(P); ad(n+'左', V, Q, k); ad(n+'右', *flip(V, Q), k)
    T, R, U = bc.tails(body=cf); p = two(T, 1.8, '摆右', 'tail', lambda V: (V-np.array([-40., 10, 0]))*[1, 1, 0]); out.append(dict(p, name='摆左')); out[-1]['V'], out[-1]['Q'] = (a.astype(b) for a, b in zip(flip(p['V'], p['Q']), (np.float32, np.int32)))
    for i, G_ in enumerate(bc.flaps(T)): p = two(G_, 1.1, f'布条右{i}', 'flap', lambda V: (V-np.array([-20., 10, 0]))*[1, 1, 0]); out.append(dict(p, name=f'布条左{i}')); out[-1]['V'], out[-1]['Q'] = (a.astype(b) for a, b in zip(flip(p['V'], p['Q']), (np.float32, np.int32)))
    Vs, Qs, o = [], [], 0      # 盘扣：小小的扁椭圆
    for x, r in bc.TOG:
        X = x-bb.FX; d = cf.trace(np.array([[X, -200., bb.fz(r)]]), np.array([[0, 1., 0]]), 300)[0]; c = np.array([X, -200+d-1.0, bb.fz(r)]); th = np.linspace(0, np.pi, 5); ph = np.arange(8)*np.pi/4; g = np.stack([np.stack([np.cos(t)*np.ones(8)*5.2, np.sin(t)*np.cos(ph)*2.0, np.sin(t)*np.sin(ph)*2.6], 1) for t in th]); V = c+g.reshape(-1, 3); Q = face_out(V, quads(5, 8, True), c[None]); Vs.append(V); Qs.append(Q+o); o += len(V)
    ad('盘扣', np.vstack(Vs), np.vstack(Qs), 'tog'); return out, cf
_V = {}; _W = {}
def views():
    if not _V:
        for v in ('front', 'side', 'back'): _V[v] = View('m', v, white=False)
        for v in ('front', 'side'): _W[v] = View('m', v, white=True, thr=.33)
    return _V
class Both:
    """面具用一套图（白的），其余用另一套（黑的）。"""
    def __init__(s, parts): V = views(); s.k = Paint('m', parts, V, need={'头': lambda X: (gray('m', X.v) < .5) & (np.arange(1024)[None] < (518 if X.v == 'front' else 2000))}, rim=5); s.w = Paint('m', parts, _W, need={'罩': lambda X: cv2.dilate((gray('m', X.v) > .55).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0}, rim=3)
def painter(parts): return Both(parts)
MIR = ('hand', 'boot', 'sleeve', 'cuff', 'flap', 'tail')
PUSH = dict(sleeve=3.4, pants=2.6, coat=1.6, tail=2.6, collar=.8, cuff=.8)
def detail(parts, pt):
    out = []
    for p in parts:
        k = p['kind']; p = dict(p)
        if k in PUSH:
            V = p['V'].copy(); m = k in MIR and V[:, 0].mean() < 0; W = V.copy(); N = normals(V, p['Q']); Nm = N.copy()
            if m: W[:, 0] *= -1; Nm[:, 0] *= -1
            if 'ins' in p: Nm = np.where(p['ins'][:, None] > 0, -Nm, Nm)
            r = pt.k.look(W, Nm.astype(np.float32), p['grp'], pw=4., reach=9.); h = r['B']*r['w']*PUSH[k]
            if 'ins' in p: n = p['nv']*p['nu']; h = np.r_[h[:n], h[:n]]; N = np.vstack([N[:n], N[:n]])
            V = V+N*h[:, None]
            if k == 'tail': n = p['nv']*p['nu']; No = normals(V[:n], quads(p['nv'], p['nu'], False)); No = No*np.sign((No*N[:n]).sum(1).mean()); V[n:] = V[:n]-No*1.8
            p['V'] = V.astype(np.float32)
        out.append(p)
    return out
CLOTH = np.array([.150, .150, .162]); LINING = np.array([.105, .100, .108]); LEATHER = np.array([.112, .112, .122]); SKIN = np.array([.120, .120, .130]); THREAD = np.array([.66, .645, .61]); IVORY = np.array([.80, .775, .735])
BASE = dict(head=SKIN, hand=LEATHER, boot=LEATHER, tog=LEATHER); ROUGH = dict(head=.30, hand=.36, boot=.26, tog=.25, mask=.40)
AMP = dict(head=.10, mask=.25, hand=.42, pants=.45, boot=.34, coat=.40, lapel=.32, collar=.32, sleeve=.45, cuff=.32, tail=.35, flap=.2, tog=0)
def shade(P, N, kind, pt, lin=None):
    g = GRP[kind]; P = np.array(P, np.float32); N = np.array(N, np.float32); sx = None
    if kind in MIR: sx = P[:, 0] < 0; P[sx, 0] *= -1; N[sx, 0] *= -1
    if kind == 'head':      # 头：他右半边（没面具的那边）是真看得见的，另一边照它镜
        sx = (P[:, 0] > 0) & ((N[:, 1] < -.35) | (P[:, 1] < -2)); P[sx, 0] *= -1; N[sx, 0] *= -1
    if kind == 'mask': r = pt.w.look(P, N, g, pw=5.); k = np.clip(r['sd']*1.6+.5, 0, 1); c = IVORY*np.exp(np.clip(r['flat'], -.8, .4)*.7*r['w'])[:, None]; c = np.clip(c, 0, .87)*(1-k[:, None])+np.array([.05, .05, .055])*k[:, None]; M = bump(N, r['gn'], AMP[kind]*r['w'][:, None]*(1-.8*k)[:, None])
    else:
        r = pt.k.look(P, N, g, pw=6., only=('front', 'back', 'side') if kind == 'head' else None); k = np.clip(r['sd'], 0, 1)*r['w'] if kind in ('coat', 'lapel', 'collar', 'sleeve', 'cuff', 'tail') else np.zeros(len(P), np.float32); b = BASE.get(kind, CLOTH); t = np.exp(np.clip(r['flat'], -.7, .7)*.62*r['w']*(1-k)); c = b*t[:, None]; c = c*(1-k[:, None])+THREAD*k[:, None]; M = bump(N, r['gn'], AMP[kind]*r['w'][:, None])
    if kind == 'tail': q = np.clip((P[:, 2]-bb.fz(886))/8, 0, 1); c = c*q[:, None]+(1-q[:, None])*np.minimum(c, b*1.25); k = k*q
    if lin is not None and kind in ('tail', 'lapel', 'collar', 'flap', 'mask'): L_ = lin[:, None] > 0; c = np.where(L_, LINING if kind != 'mask' else IVORY*.8, c); M = np.where(L_, N, M); k = np.where(lin > 0, 0, k)
    if sx is not None: M = M.copy(); M[sx, 0] *= -1
    ro = np.full(len(P), ROUGH.get(kind, .72)); return c.astype(np.float32), M, k.astype(np.float32), ro.astype(np.float32)
