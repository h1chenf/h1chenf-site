"""白衣碎壳女：把各件拼到一起。base() 是大形；detail() 照三视图把褶子、发丝压进形里；shade() 给每个点定颜色。"""
import numpy as np, sys
from sdfkit import *
from pm import *
import white_body as wb, white_head as wh, white_arm as wa, white_cloth as wc
from paint import *
from whitecfg import FACE
GRP = dict(body='身', skirt='裙', sleeve='袖', arm='甲', core='芯', hand='手', shoe='鞋', hair='发', curl='发', shard='片')
def ringed(P, closed=True, cap=False):
    q = quads(*P.shape[:2], closed); V = P.reshape(-1, 3); n = P.shape[1]; k = min(4, len(P)-1)*n; c = P.mean(1); C = np.repeat((c[:-1]+c[1:])/2, n, 0); a = face_out(V, q[:k], C[:k]); q = q if (a[0] == q[0]).all() else q[:, ::-1].copy(); return roof(V, q, n) if cap else (V, q)
def base(only=None):
    """[dict(name, V, Q, grp, kind)]。左右对称的先做左边再镜。"""
    out = []; ad = lambda n, V, Q, k, **kw: out.append(dict(name=n, V=np.asarray(V, np.float32), Q=np.asarray(Q, np.int32), kind=k, grp=GRP[k], **kw)); f = wb.body(); wh.head(f)
    V, Q = f.mesh(1.25); z = V[:, 2]; w = np.interp(-z, -wb.fz(np.array([160, 185, 800, 826, 850, 880])), [.12, 1, 1, .8, .7, .3]); V = smooth(V, Q, 34, .5, w); ad('身', V, Q, 'body')
    P, R, U = wc.skirt(body=f); V, Q, ij, ins = sheet(P, 1.3); ad('裙右', V, Q, 'skirt', ij=ij, ins=ins, nv=P.shape[0], nu=P.shape[1]); ad('裙左', *flip(V, Q), 'skirt', ij=ij, ins=ins, nv=P.shape[0], nu=P.shape[1])
    P, a = wc.sleeve(); V, Q = ringed(P, cap=True); ad('袖左', V, Q, 'sleeve'); ad('袖右', *flip(V, Q), 'sleeve'); seg = wc.bracers()
    for n, P in seg: V, Q = ringed(P); k = 'core' if n == '芯' else 'arm'; ad(n+'左', V, Q, k); ad(n+'右', *flip(V, Q), k)
    V, Q = wc.elbow(); ad('肘左', V, Q, 'core'); ad('肘右', *flip(V, Q), 'core')
    V, Q, own = wc.thorns(seg); ad('刺左', V, Q, 'arm', own=own); ad('刺右', *flip(V, Q), 'arm', own=own)
    V, Q = wc.shards(); ad('胯片左', V, Q, 'shard'); ad('胯片右', *flip(V, Q), 'shard')
    h = Field(); wa.hand(h, lambda P: np.array(P, float)); V, Q = h.mesh(.55); ad('手左', V, Q, 'hand'); ad('手右', *flip(V, Q), 'hand')
    p = wa.pump(1); V, Q = p.mesh(.7); V = wa.flat(smooth(V, Q, 6, .5)); V, Q = clip(V, Q, wa.topline(V)); ad('鞋左', V, Q, 'shoe'); ad('鞋右', *flip(V, Q), 'shoe')
    V, Q = wh.hair().mesh(.9); V = smooth(V, Q, 8, .5); ad('发', V, Q, 'hair'); ad('散发', *wh.curls(), 'curl'); return out, f
_V = {}
def views():
    if not _V:
        for v in ('front', 'side', 'back', 'cloth'): _V[v] = View('w', v, face=FACE if v == 'front' else None)
    return _V
HAIR = lambda X: (cv2.resize(X.L if hasattr(X, 'L') else gray('w', X.v), (1024, 1024), interpolation=cv2.INTER_AREA) > .36)
PUSH = dict(sleeve=5.2, skirt=6.5, hair=1.3, arm=1.5)      # 大褶把网格真的推起来多少
def detail(parts, pt):
    """照三视图把大褶推进形里；左右共用一套，先算左边再镜。返回新的一份。"""
    out = []
    for p in parts:
        k = p['kind']; p = dict(p)
        if k in PUSH:
            V = p['V'].copy(); m = k != 'hair' and V[:, 0].mean() < 0; W = V.copy()
            if m: W[:, 0] *= -1
            N = normals(V, p['Q']); Nm = N.copy(); Nm[:, 0] *= -1 if m else 1; ins = p.get('ins'); Nm = np.where(ins[:, None] > 0, -Nm, Nm) if ins is not None else Nm; r = pt.look(W, Nm.astype(np.float32), p['grp'], pw=4., reach=9., wide=True); h = r['B']*r['w']*PUSH[k]
            if k == 'skirt': n = p['nv']*p['nu']; h = h[:n]; q = V[:n, 2]; h = h*np.interp(-q, -wb.fz(np.array([400, 520, 900, 940])), [.12, 1, 1, .3]); h = np.r_[h, h]; N = np.vstack([N[:n], N[:n]])
            V = V+N*h[:, None]
            if k == 'skirt': n = p['nv']*p['nu']; V[:n, 2] = np.maximum(V[:n, 2], 2.0); q = quads(p['nv'], p['nu'], False); No = normals(V[:n], q); No = No*np.sign((No*N[:n]).sum(1).mean()); V[n:] = V[:n]-No*1.8; V[n:, 2] = np.maximum(V[n:, 2], .3)
            p['V'] = V.astype(np.float32)
        out.append(p)
    return out
def slit(X):      # 背视图上两片拖尾当中那道黑是影子，不是裂口
    m = np.ones((1024, 1024), bool); m[452:606] = X.v != 'back'
    if X.v == 'side': m[536:606, 392:426] = cv2.resize(X.L, (1024, 1024), interpolation=cv2.INTER_AREA)[536:606, 392:426] < .2      # 膝盖后头那一小片灰是拖尾里子的影子
    return m
def painter(parts):
    V = dict(views()); C = V.pop('cloth'); pt = Paint('w', parts, V, need={'发': lambda X: gray('w', X.v) > .38, '身': slit}, alt={('裙', 'side'): (C, ('甲', '芯', '手', '袖'))}); B = next(p['V'] for p in parts if p['name'] == '身'); r = wb.GZ-B[:, 2]; e = np.arange(450, 876, 6.); pt.leg = np.array([(q+3, *np.median(np.abs(B[m][:, :1]), 0), (B[m][:, 1].min()+B[m][:, 1].max())/2) for q in e for m in [(r >= q) & (r < q+6)] if m.sum() > 20]); return pt
def around(P, N, pt, r, row):
    """腿上三张图都看不见的那半圈（被拖尾挡着）：把正面的裂纹绕着腿折过去接上，越往后往下错开一点，不和正面一模一样。
    接头按“离黑多远”来过渡，裂口自己收尖，不会被齐刷刷切断。"""
    j = np.flatnonzero((row > 452) & (row < 872) & (r['w'] < .995))
    if not len(j): return r
    p, n, q = P[j], N[j], row[j]; s = np.where(p[:, 0] < 0, -1., 1.); cx = np.interp(q, pt.leg[:, 0], pt.leg[:, 1]); cy = np.interp(q, pt.leg[:, 0], pt.leg[:, 2]); dx = p[:, 0]*s-cx; dy = p[:, 1]-cy; R = np.hypot(dx, dy); f = np.degrees(np.arctan2(dx, -dy)); t = np.abs(f); E = 62.; a = np.where(t < E, t, np.where(t < 2*E, 2*E-t, t-2*E)); up = np.where((t > E) & (t < 2*E), -1., 1.)*1.; far = np.clip((t-E)/60, 0, 1); far = far*far*(3-2*far); acc = None
    for sg, w in ((np.sign(f), 1-.5*np.clip((t-158)/22, 0, 1)), (-np.sign(f), .5*np.clip((t-158)/22, 0, 1))):      # 正后方那条线上，左右两边折过来的各占一半
        h = np.radians(a*sg); A = np.stack([s*(cx+R*np.sin(h)), cy-R*np.cos(h), p[:, 2]-24*far], 1); B = unit(np.stack([s*np.sin(h), -np.cos(h), n[:, 2]*.3], 1)); z = pt.look(A.astype(np.float32), B.astype(np.float32), '身', pw=2., reach=4., only=('front',), full=.05); c, d = np.cos(np.radians(f)), np.sin(np.radians(f)); k = z['gn'][:, 0]*s*up*np.where(sg == np.sign(f), 1, -1); z['gn'] = np.stack([k*s*c, k*d, z['gn'][:, 2]], 1); w = (w*z['w'])[:, None]; Z = np.c_[z['sd'], z['flat'], z['gn']]*w; acc = (Z, w) if acc is None else (acc[0]+Z, acc[1]+w)
    leg = np.clip((q-452)/24, 0, 1)*np.clip((872-q)/14, 0, 1); w2 = np.clip(acc[1][:, 0], 0, 1)*leg; Z = acc[0]/np.maximum(acc[1], 1e-4); w1 = np.clip((r['w'][j]-.15)/.75, 0, 1); w1 = w1*w1*(3-2*w1); T = w1+(1-w1)*w2; o = {k: np.array(v) for k, v in r.items()}; m = lambda x, y: (x*w1+y*(1-w1)*w2)/np.maximum(T, 1e-4)
    o['sd'][j] = m(np.clip(r['sd'][j], -4, 4), np.clip(Z[:, 0], -4, 4))-1.6*(1-T); o['flat'][j] = m(r['flat'][j], Z[:, 1]*.8)
    for i in range(3): o['gn'][j, i] = m(r['gn'][j, i], Z[:, 2+i])
    o['w'][j] = np.maximum(T, r['w'][j]*(leg < .01)); return o
IVORY = np.array([.800, .782, .764])      # sRGB 0..1，瓷；三个通道的比例量自参考图的亮处
AMP = dict(body=.30, hair=.22, curl=.2, skirt=.50, sleeve=.42, arm=.32, hand=.28, shoe=.2, core=0, shard=.2)
TONE = dict(hair=1.5, curl=.8, sleeve=1.15, arm=1.1, skirt=1.15, body=1.05)
WIDE = ('skirt', 'sleeve', 'hair')
LINING = np.array([.700, .660, .612]); SOLE = np.array([.430, .396, .360])
def lining(P, N):
    """拖尾的里子：图上只露一条，不照图贴。竖着几道软褶，越往下越开、越亮。返回 底色、法线。"""
    r = wb.GZ-P[:, 2]; x, y = P[:, 0]+30, P[:, 1]+40; s = np.arctan2(y, x); R = np.maximum(np.hypot(x, y), 20); h = np.clip((r-430)/470, 0, 1); g = .25+.75*h; e1, e2 = s*23+1.1*np.sin(r/95.), s*39+.9*np.sin(r/70.+2)+1.3; F = (.6*np.sin(e1)+.4*np.sin(e2))*g; d = (.6*23*np.cos(e1)+.4*39*np.cos(e2))*g/R; T = np.stack([-np.sin(s), np.cos(s), 0*s], 1); return LINING*(np.exp(.34*F)*np.interp(r, [400, 560, 900], [.66, .84, 1.]))[:, None], bump(N, (T*d[:, None]).astype(np.float32), 3.6)
def veil(P, N):
    """脸：图上被刘海盖住、模型上露出来的那一圈也是黑的，不许把头发的白贴上去。"""
    r = wb.GZ-P[:, 2]; w = np.interp(r, [76, 84, 96, 112, 126], [10, 20, 23, 22.6, 22]); return np.clip((w-np.abs(P[:, 0]))/1.5+.5, 0, 1)*(r > 72)*(r < 126)*(N[:, 1] < -.1)*(P[:, 1] < 4)
def shade(P, N, kind, pt, lin=None):
    """返回 底色 sRGB 0..1、法线、黑不黑 0..1、粗糙度。"""
    g = GRP[kind]; mir = kind in ('sleeve', 'arm', 'hand', 'shoe', 'skirt'); P = np.array(P, np.float32); N = np.array(N, np.float32); sx = None; bias = None; full = .10
    if mir: sx = P[:, 0] < 0; P[sx, 0] *= -1; N[sx, 0] *= -1      # 左右共用一套
    inn = np.zeros(len(P), bool); row = wb.GZ-P[:, 2]
    if kind == 'body': lw = np.interp(row, [448, 490], [0., .97])*(P[:, 0]*N[:, 0] < 0); inn = lw > .5; bias = dict(side=1-lw, right=1-lw); full = np.where(inn, np.where(row > 452, .02, .006), .10)      # 腿内侧没有图，只能拿正背面的往里接，不能把外侧的贴过来
    if kind == 'skirt' and lin is not None: L_ = lin > 0; bias = dict(side=np.where(L_, .0, 1.), right=np.where(L_, .0, 1.), back=np.where(L_, 0., 1.)); full = np.where(L_, .02, .10)      # 里子只有正面看得见
    reach = np.where(row > 452, 2.6, 5.) if kind == 'body' else 5.; soft = np.where(row > 452, 7., 0.) if kind == 'body' else np.full(len(P), 6.) if kind == 'skirt' else None
    r = pt.look(P, N, g, reach=reach, soft=soft, pw=dict(hair=9., skirt=6., sleeve=6., body=4.).get(kind, 5.), only=None, bias=bias, wide=kind in WIDE, full=full); r = around(P, N, pt, r, row) if kind == 'body' else r; k = np.clip(r['sd']*1.6+.5, 0, 1)*r['w'] if kind not in ('hair', 'curl', 'skirt', 'sleeve') else np.zeros(len(P)); a = AMP[kind]
    if kind == 'body': k = k*(1-np.clip((17*np.sqrt(np.clip(1-((row-430)/40.)**2, 0, 1))-np.abs(P[:, 0]))/1.2+.5, 0, 1)*(row > 430))      # 裆下是整块的瓷，圆着兜过去
    if kind == 'shoe': so = np.clip((-N[:, 2]-.30)/.22, 0, 1)*(P[:, 1] < 19); k = k*(1-so)*(1-np.clip((P[:, 1]-3)/5, 0, 1)*np.clip((row-874)/8, 0, 1))*(1-np.clip((P[:, 1]+24)/8, 0, 1)*np.clip((row-893)/6, 0, 1))      # 鞋底和细跟上没有裂口
    if kind == 'skirt': k = np.clip(r['sd']*1.6+.5, 0, 1)*r['w']*np.clip((P[:, 2]-wb.fz(478))/14, 0, 1)*(1 if lin is None else (lin < .5))      # 胯边那几道裂口一直裂到拖尾的上沿
    if kind == 'body': k = np.maximum(k, veil(P, N))
    k = np.clip((k-.5)*2.6+.5, 0, 1)      # 半信半疑的地方要么黑要么白，不留灰
    M = bump(N, r['gn'], a*r['w'][:, None]*(1-.85*k)[:, None]); t = np.minimum(np.exp(np.clip(r['flat'], -1.1, np.where(inn, .06, .5))*TONE.get(kind, .85)*r['w']), 1.085); c = IVORY[None]*t[:, None]
    if kind == 'hair': c = c*.80      # 缕和缕之间露出来的底，暗一点
    if kind == 'curl': F, D = wh.strands(P); t = np.minimum(np.exp(np.clip(r['flat'], -.7, .4)*.55*r['w']+.12*F-.02), 1.085); c = IVORY[None]*t[:, None]; M = bump(N, D, .62)
    if kind == 'core': k = np.ones(len(P))
    if kind == 'skirt' and lin is not None: L_ = lin[:, None] > 0; cl, Ml = lining(P, N); c = np.where(L_, cl, c); M = np.where(L_, Ml, M)
    if kind == 'shoe': c = c*(1-so[:, None])+SOLE*so[:, None]
    B = np.array([.055, .056, .062]); c = c*(1-k[:, None])+B*k[:, None]
    if mir: M[sx, 0] *= -1
    return c.astype(np.float32), M, k.astype(np.float32), np.where(k > .5, .30, dict(skirt=.36, sleeve=.38).get(kind, .42)).astype(np.float32)
