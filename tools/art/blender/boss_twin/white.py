"""白衣碎壳女：把各件拼到一起。base() 是大形；detail() 照三视图把褶子、发丝压进形里；shade() 给每个点定颜色。"""
import numpy as np, sys
from sdfkit import *
from pm import *
import white_body as wb, white_head as wh, white_arm as wa, white_cloth as wc
from paint import *
from whitecfg import FACE
GRP = dict(body='身', skirt='裙', sleeve='袖', arm='甲', core='芯', hand='手', shoe='鞋', hair='发', curl='发', shard='片')
def ringed(P, closed=True):
    q = quads(*P.shape[:2], closed); V = P.reshape(-1, 3); n = P.shape[1]; k = min(4, len(P)-1)*n; c = P.mean(1); C = np.repeat((c[:-1]+c[1:])/2, n, 0); a = face_out(V, q[:k], C[:k]); return V, q if (a[0] == q[0]).all() else q[:, ::-1].copy()
def base(only=None):
    """[dict(name, V, Q, grp, kind)]。左右对称的先做左边再镜。"""
    out = []; ad = lambda n, V, Q, k, **kw: out.append(dict(name=n, V=np.asarray(V, np.float32), Q=np.asarray(Q, np.int32), kind=k, grp=GRP[k], **kw)); f = wb.body(); wh.head(f)
    V, Q = f.mesh(1.25); z = V[:, 2]; w = np.interp(-z, -wb.fz(np.array([160, 185, 800, 826, 850, 880])), [.12, 1, 1, .8, .7, .3]); V = smooth(V, Q, 34, .5, w); ad('身', V, Q, 'body')
    P, R, U = wc.skirt(body=f); V, Q, ij, ins = sheet(P, 1.3); ad('裙右', V, Q, 'skirt', ij=ij, ins=ins, nv=P.shape[0], nu=P.shape[1]); ad('裙左', *flip(V, Q), 'skirt', ij=ij, ins=ins, nv=P.shape[0], nu=P.shape[1])
    P, a = wc.sleeve(); V, Q = ringed(P); ad('袖左', V, Q, 'sleeve'); ad('袖右', *flip(V, Q), 'sleeve'); seg = wc.bracers()
    for n, P in seg: V, Q = ringed(P); k = 'core' if n == '芯' else 'arm'; ad(n+'左', V, Q, k); ad(n+'右', *flip(V, Q), k)
    V, Q, own = wc.thorns(seg); ad('刺左', V, Q, 'arm', own=own); ad('刺右', *flip(V, Q), 'arm', own=own)
    V, Q = wc.shards(); ad('胯片左', V, Q, 'shard'); ad('胯片右', *flip(V, Q), 'shard')
    h = Field(); wa.hand(h, lambda P: np.array(P, float)); V, Q = h.mesh(.55); ad('手左', V, Q, 'hand'); ad('手右', *flip(V, Q), 'hand')
    p = wa.pump(1); V, Q = p.mesh(.7); V = wa.flat(smooth(V, Q, 6, .5)); V, Q = clip(V, Q, wa.topline(V)); ad('鞋左', V, Q, 'shoe'); ad('鞋右', *flip(V, Q), 'shoe')
    V, Q = wh.hair().mesh(.9); V = smooth(V, Q, 8, .5); ad('发', V, Q, 'hair'); ad('散发', *wh.curls(), 'curl'); return out, f
_V = {}
def views():
    if not _V:
        for v in ('front', 'side', 'back'): _V[v] = View('w', v, face=FACE if v == 'front' else None)
    return _V
HAIR = lambda X: (cv2.resize(X.L if hasattr(X, 'L') else gray('w', X.v), (1024, 1024), interpolation=cv2.INTER_AREA) > .36)
PUSH = dict(sleeve=5.2, skirt=6.5, hair=2.2, arm=1.5)      # 大褶把网格真的推起来多少
def detail(parts, pt):
    """照三视图把大褶推进形里；左右共用一套，先算左边再镜。返回新的一份。"""
    out = []
    for p in parts:
        k = p['kind']; p = dict(p)
        if k in PUSH:
            V = p['V'].copy(); m = k != 'hair' and V[:, 0].mean() < 0; W = V.copy()
            if m: W[:, 0] *= -1
            N = normals(V, p['Q']); Nm = N.copy(); Nm[:, 0] *= -1 if m else 1; ins = p.get('ins'); Nm = np.where(ins[:, None] > 0, -Nm, Nm) if ins is not None else Nm; r = pt.look(W, Nm.astype(np.float32), p['grp'], pw=4., reach=9.); h = r['B']*r['w']*PUSH[k]
            if k == 'skirt': n = p['nv']*p['nu']; h = h[:n]; q = V[:n, 2]; h = h*np.interp(-q, -wb.fz(np.array([400, 520, 900, 940])), [.12, 1, 1, .3]); h = np.r_[h, h]; N = np.vstack([N[:n], N[:n]])
            V = V+N*h[:, None]
            if k == 'skirt': n = p['nv']*p['nu']; V[:n, 2] = np.maximum(V[:n, 2], 2.0); q = quads(p['nv'], p['nu'], False); No = normals(V[:n], q); No = No*np.sign((No*N[:n]).sum(1).mean()); V[n:] = V[:n]-No*1.8; V[n:, 2] = np.maximum(V[n:, 2], .3)
            p['V'] = V.astype(np.float32)
        out.append(p)
    return out
def painter(parts): return Paint('w', parts, views(), need={'发': lambda X: gray('w', X.v) > .38})
IVORY = np.array([.78, .755, .715])      # 线性以前的 sRGB 0..1，瓷
AMP = dict(body=.42, hair=.34, curl=.2, skirt=.55, sleeve=.6, arm=.6, hand=.35, shoe=.2, core=0, shard=0)
TONE = dict(hair=1.4, curl=.8)
LINING = np.array([.62, .59, .545])
def shade(P, N, kind, pt, lin=None):
    """返回 底色 sRGB 0..1、法线、黑不黑 0..1、粗糙度。"""
    g = GRP[kind]; mir = kind in ('sleeve', 'arm', 'hand', 'shoe', 'skirt'); P = np.array(P, np.float32); N = np.array(N, np.float32); sx = None
    if mir: sx = P[:, 0] < 0; P[sx, 0] *= -1; N[sx, 0] *= -1      # 左右共用一套
    r = pt.look(P, N, g, pw=dict(hair=9., skirt=6., sleeve=6., body=4.).get(kind, 5.), only=('front', 'side') if kind == 'shoe' else None); k = np.clip(r['sd']*1.6+.5, 0, 1) if kind not in ('hair', 'curl', 'skirt', 'sleeve') else np.zeros(len(P)); a = AMP[kind]; M = bump(N, r['gn'], a*r['w'][:, None]*(1-.85*k)[:, None]); t = np.exp(np.clip(r['flat'], -1.1, .5)*TONE.get(kind, .85)*r['w']); c = IVORY[None]*t[:, None]*(1.02 if kind in ('hair', 'curl') else 1.); c = np.clip(c, 0, .87)
    if kind == 'core': k = np.ones(len(P))
    if kind == 'skirt' and lin is not None: c = np.where(lin[:, None] > 0, LINING, c); M = np.where(lin[:, None] > 0, N, M)
    B = np.array([.055, .056, .062]); c = c*(1-k[:, None])+B*k[:, None]
    if mir: M[sx, 0] *= -1
    return c.astype(np.float32), M, k.astype(np.float32), np.where(k > .5, .30, .42).astype(np.float32)
