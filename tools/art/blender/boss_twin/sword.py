"""针剑：两个人一人一把，同一个模型、两套颜色（他的暗银，她的瓷白）。量的是剑的单图：横向以 x=512 对称，往下是剑尖。
坐标：U 横、W 厚、Z 朝剑尖反方向（剑尖在下）。单位是图上像素，M 是换成米的倍数。"""
import numpy as np, cv2
from sdfkit import *
from pm import *
from refs import REF
M = 1.62/955.; CX = 512.
fz = lambda y: 1000-np.asarray(y, float)
q3 = lambda P: np.array([(u, w, fz(v)) for u, v, w in P], float)
BL = [(336, 24.6), (360, 25), (400, 24.4), (450, 23.2), (500, 21.6), (560, 19.8), (620, 18.2), (680, 16.6), (740, 15), (800, 13.2), (850, 11.4), (900, 9.2), (935, 7), (962, 4.4), (980, 1.8), (988, .15)]
def blade():
    """剑身：两边开刃，当中一道棱，棱两旁各一条血槽。"""
    r = np.array([b[0] for b in BL], float); w = np.array([b[1] for b in BL]); s = np.minimum(w*.46, 10.6); out = []
    for y, W, S_ in zip(r, w, s): k = np.interp(y, [336, 900, 988], [1, .8, .06]); out.append([(W, 0), (S_, 2.5*k), (S_*.62, 2.0*k), (0, 5.2*k), (-S_*.62, 2.0*k), (-S_, 2.5*k), (-W, 0), (-S_, -2.5*k), (-S_*.62, -2.0*k), (0, -5.2*k), (S_*.62, -2.0*k), (S_, -2.5*k)])
    P = np.array(out); V = np.concatenate([P, np.broadcast_to(fz(r)[:, None, None], P.shape[:2]+(1,))], 2); Q = quads(len(r), 12, True); return V.reshape(-1, 3), face_out(V.reshape(-1, 3), Q, np.repeat(np.c_[np.zeros((len(r)-1, 2)), (fz(r)[:-1]+fz(r)[1:])/2], 12, 0))
def hilt():
    f = Field(); ch = lambda P, w, t, k=2., e=2., tag='g', step=1.4: (lambda X: f.chain(X, lerpk(np.linspace(0, 1, len(X)), list(zip(np.linspace(0, 1, len(w)), w))), lerpk(np.linspace(0, 1, len(X)), list(zip(np.linspace(0, 1, len(t)), t))), side=np.cross(tangents(X), [0, 1., 0]), k=k, e=e, tag=tag))(curve(q3(P), step=step))
    V = lambda rows, k=0, e=2.6: (lambda C: f.chain(C[:, :3], C[:, 3], C[:, 4], side=(1, 0, 0), k=k, e=e, vert=True))(curve(np.array([(0, 0, fz(v), a, b) for v, a, b in rows], float), step=1.6))
    V([(33, .4, .4), (38, 2, 2), (43, 4, 3.8), (48, 11, 9.5), (54, 14, 12), (60, 14.6, 12), (68, 13.6, 11), (78, 12, 9.8), (90, 11.4, 9.4), (110, 11.2, 9.2), (150, 11.4, 9.4), (190, 12, 9.8), (212, 13, 10.4), (230, 14.6, 11.2), (243, 16.6, 12), (249, 21, 13.6), (254, 22, 13.6), (259, 16, 11)], e=2.8)
    for v, n, r0, r1, dv, w in ((57, 6, 11, 27, 2.5, 3.4), (79, 6, 9.5, 15.6, -1.5, 2.), (90, 6, 9, 15, -1.5, 2.), (102, 6, 9, 13.6, 3, 1.8), (222, 6, 11, 15.6, -5, 2.)):      # 一圈圈的尖
        for i in range(n): a = 2*np.pi*i/n; d = np.array([np.cos(a), np.sin(a)*.72]); X = curve(np.array([[*(d*r0), fz(v-dv*.5)], [*(d*(r0+r1)/2), fz(v)], [*(d*r1), fz(v+dv)]]), step=1.); f.chain(X, np.interp(np.linspace(0, 1, len(X)), [0, .5, 1], [w*1.3, w*.8, .3]), k=1.6, tag='crown')
    V([(258, 17, 10), (268, 23, 10.5), (282, 21, 10), (300, 14, 9), (318, 13, 8.6), (334, 18, 8.6), (346, 15, 8), (362, 12, 7.4), (380, 11, 6.8), (400, 9.4, 6.4), (418, 9, 6.2), (440, 3, 5.6)], k=3, e=2.2)
    for s in (1, -1):
        m = lambda P: [(u*s, v, w) for u, v, w in P]
        ch(m([(45, 200, 0), (59, 215, 0), (69, 235, 0), (77, 258, 0), (84, 284, 0), (90, 308, 0), (92, 331, 0)]), [.3, 4.6, 7.6, 7.8, 6.2, 3.8, .3], [.3, 2.6, 4, 4.4, 3.8, 2.4, .3], k=1.5, tag='horn')
        ch(m([(18, 270, 0), (36, 272, 0), (52, 267, 0), (63, 254, 0), (68, 240, 0)]), [7, 6.4, 5.2, 4.2, 2.4], [7, 5.6, 4.6, 4, 3], k=2.4, tag='arm'); ch(m([(18, 286, 0), (40, 282, 0), (60, 281, 0), (75, 289, 0), (85, 304, 0)]), [5.4, 4.6, 4.2, 3.2, 1.6], [6, 5, 4, 3.4, 2.4], k=2., tag='arm2')
        ch(m([(14, 283, 0), (25, 296, 0), (27.5, 312, 0), (25, 327, 0), (31, 341, 0), (34.5, 352.5, 0)]), [4.4, 4.6, 4.2, 5, 4, .4], [6, 5.4, 5, 5.4, 3.6, .5], k=2., tag='bracket'); ch(m([(22, 293, 0), (34, 298, 0), (47, 300, 0)]), [4.4, 2.6, .3], [3.6, 2.4, .3], k=1.6, tag='thorn'); ch(m([(20, 334, 0), (38, 331, 0), (55, 331, 0)]), [6.4, 3.4, .3], [4.4, 2.8, .3], k=1.6, tag='thorn'); ch(m([(4, 268, 0), (14, 290, 0), (15, 316, 0), (3, 352, 0)]), [2, 2.4, 2.4, 1.6], [10.6, 9.6, 9, 8], k=1.2, tag='rib')
        ch(m([(8, 372, 0), (15, 379, 0), (19, 383, 0)]), [3, 2, .3], [5, 3.6, .4], k=1.2, tag='barb'); ch(m([(7, 413, 0), (12, 419, 0), (15, 422, 0)]), [2.6, 1.6, .3], [4.6, 3, .4], k=1.2, tag='barb')
    return f
_i = {}
def _maps():
    if not _i:
        S = 4; g = cv2.cvtColor(cv2.imread(REF+'sword.png'), cv2.COLOR_BGR2GRAY).astype(np.float32)/255.; g = (g+g[:, ::-1][:, np.r_[1:1024, 0]])/2 if False else g; L = cv2.resize(g, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); G_ = lambda a, s: cv2.GaussianBlur(a, (0, 0), s*S); l = np.log(L+.06); h = G_(l, .5)-G_(l, 7.); _i['H'] = np.tanh(h/(np.percentile(np.abs(h[1200:1800, 1800:2300]), 85)+1e-6)/1.4); _i['f'] = l-G_(l, 14.)
    return _i
def shade(P, N, white=False):
    """返回 底色、法线、金属度、粗糙度。正反两面用同一张图；侧着的面退回素色。"""
    from comb import at
    m = _maps(); x = CX-np.abs(P[:, 0]); y = 1000-P[:, 2]; e = .5; H = m['H']; gx = (at(H, x+e, y)-at(H, x-e, y)); gz = -(at(H, x, y+e)-at(H, x, y-e)); sg = np.where(P[:, 0] > 0, -1., 1.); w = np.clip(np.abs(N[:, 1])*1.6-.25, 0, 1); gn = np.stack([gx*sg, np.zeros_like(gx), gz], 1); t = gn-(gn*N).sum(1, keepdims=True)*N; Mv = unit(N-.42*w[:, None]*t); f = np.exp(np.clip(at(m['f'], x, y), -1.3, .7)*w*(.75 if white else .85)); b = np.array([.80, .775, .735]) if white else np.array([.40, .405, .42]); c = np.clip(b*f[:, None], .03, .87 if white else .74); return c.astype(np.float32), Mv, np.full(len(P), 0. if white else .85, np.float32), np.clip((.40 if white else .34)-.10*np.clip(f-1, 0, 1), .2, .6).astype(np.float32)
# ---------------------------------------------------------------- 蜡线：九股，中间松松垂着、互相绕；沿长度排好骨头，两头想挂哪儿挂哪儿
def threads(n=9, seg=32, L=1000.):
    rg = np.random.default_rng(2); Vs, Qs, T, o = [], [], [], 0; t = np.linspace(0, 1, seg+1)
    for i in range(n):
        a0 = 2*np.pi*i/n*(1 if i < 6 else 0)+rg.uniform(0, 1); R = (7.5 if i < 6 else 3.2)*np.sin(np.pi*np.clip(t, .02, .98))**.5; tw = a0+t*2*np.pi*(1.4+rg.uniform(-.3, .3)); X = np.stack([t*L, R*np.cos(tw)+2.*np.sin(t*9+i), R*np.sin(tw)+1.6*np.sin(t*7+2*i)], 1); r = rg.uniform(1.5, 2.5)*(1+.16*np.sin(t*40+i)+.12*np.sin(t*23+2*i)); tn = tangents(X); A = transport(tn, [0, 1., 0]); B = np.cross(tn, A); b = np.arange(5)*2*np.pi/5; V = (X[:, None]+(A[:, None]*np.cos(b)[None, :, None]+B[:, None]*np.sin(b)[None, :, None])*r[:, None, None]).reshape(-1, 3); Q = face_out(V, quads(seg+1, 5, True), np.repeat((X[:-1]+X[1:])/2, 5, 0)); Vs.append(V); Qs.append(Q+o); T.append(np.repeat(t, 5)); o += len(V)
    return np.vstack(Vs), np.vstack(Qs), np.concatenate(T)
