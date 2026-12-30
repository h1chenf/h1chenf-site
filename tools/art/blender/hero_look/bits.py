"""细管、拼网格、环首刀。"""
import paths, numpy as np
from sdfkit import unit
from pm import quads
def tube(C, r, n=6, closed=False):
    """沿中心线 C 的细管。r 可以是每点一个。"""
    C = np.asarray(C, float); m = len(C); T = np.roll(C, -1, 0)-np.roll(C, 1, 0) if closed else np.gradient(C, axis=0); T = unit(T); a = np.array([.13, .97, .21]); S = np.zeros_like(C); s = a-(a@T[0])*T[0]
    for k in range(m): s = s-(s@T[k])*T[k]; s = s/np.linalg.norm(s); S[k] = s
    B = np.cross(T, S); th = np.arange(n)*2*np.pi/n; r = np.broadcast_to(np.asarray(r, float), (m,)); V = C[:, None]+r[:, None, None]*(np.cos(th)[None, :, None]*S[:, None]+np.sin(th)[None, :, None]*B[:, None]); Q = quads(m, n, True)
    if closed: k = (m-1)*n; j = np.arange(n); Q = np.vstack([Q, np.stack([k+j, k+(j+1) % n, (j+1) % n, j], 1)])
    return V.reshape(-1, 3), Q
def cat(L):
    Vs, Qs, m = [], [], 0
    for V, Q in L: Vs.append(V); Qs.append(np.asarray(Q)+m); m += len(V)
    return np.vstack(Vs), np.vstack(Qs)
def sword(L=1.010, base=.088, wid=.050, thick=.0105):
    """沿 sword 骨头的 y 往前是刀尖；刃朝 +z（骨头自己的），背朝 -z。返回 {料子: (V,F)}，坐标是骨头自己的。"""
    n = 90; y = np.linspace(base, base+L, n); u = (y-base)/L; w = wid*(1-.16*u); th = thick*(1-.35*u); tip = np.clip((u-.955)/.045, 0, 1); back = -w*.42+tip**1.0*w*.98; edge = w*.58; prof = np.stack([np.stack([back, th/2], 1), np.stack([back+(edge-back)*.42, th/2], 1), np.stack([edge*np.ones(n), np.full(n, .0004)], 1), np.stack([back+(edge-back)*.42, -th/2], 1), np.stack([back, -th/2], 1)], 1)      # (n,5,2) z,x
    V = np.stack([prof[..., 1], np.repeat(y[:, None], 5, 1), prof[..., 0]], -1).reshape(-1, 3); Q = quads(n, 5, True); blade = (V, Q)
    C = np.stack([np.zeros(24), np.linspace(-.155, base-.006, 24), np.zeros(24)], 1); grip = tube(C, np.interp(np.linspace(0, 1, 24), [0, .1, .5, .9, 1], [.0115, .0125, .0135, .0135, .0125]), 14); m = 34*18; t = np.linspace(0, 1, m); a = t*34*2*np.pi; W = np.stack([np.cos(a)*.0148, -.150+t*(base-.012+.150), np.sin(a)*.0148], 1); wrap = tube(W, .0024, 5)
    t = np.linspace(0, 2*np.pi, 60, endpoint=False); ringc = np.stack([t*0, -.155-.033+np.cos(t)*.030, np.sin(t)*.030], 1); ring_ = tube(ringc, .0058, 10, True); col = tube(np.stack([np.zeros(6), np.linspace(base-.010, base+.012, 6), np.zeros(6)], 1), [.0165, .0178, .0178, .0178, .0172, .015], 16)
    j = np.arange(len(Q)) % 5; return {'刀身': (V, Q[~np.isin(j, (1, 2))]), '刃': (V, Q[np.isin(j, (1, 2))]), '刀把': cat([grip, wrap]), '刀环': cat([ring_, col])}
