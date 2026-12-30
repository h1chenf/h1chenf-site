"""人怎么动：从静止姿势揉到某一招的开头，再照真招放。返回每格 (H,G)，还有人往前走了多少。"""
import numpy as np, hk
NAMES = hk.BONES
REST_Q = np.array([hk._nd[b].get('rotation', [0, 0, 0, 1]) for b in NAMES], float); REST_P = np.array([hk._nd[b].get('translation', [0, 0, 0]) for b in NAMES], float)
def loc(f): a = hk.D[f][:217].reshape(31, 7); return a[:, :3].copy(), a[:, 3:].copy()
def slerp(a, b, t):
    d = (a*b).sum(1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); th = np.arccos(d); s = np.sin(th); k = s < 1e-4; wa = np.where(k, 1-t, np.sin((1-t)*th)/np.where(k, 1, s)); wb = np.where(k, t, np.sin(t*th)/np.where(k, 1, s)); q = a*wa+b*wb; return q/np.linalg.norm(q, axis=1, keepdims=True)
def mix(A, B, t): return A[0]*(1-t)+B[0]*t, slerp(A[1], B[1], t)
def qax(ax, deg): a = np.radians(deg)/2; ax = np.asarray(ax, float)/np.linalg.norm(ax); return np.r_[ax*np.sin(a), np.cos(a)]
def qmul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b; return np.array([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2])
def m2q(M):
    t = np.trace(M)
    if t > 0: s = np.sqrt(t+1)*2; return np.array([(M[2, 1]-M[1, 2])/s, (M[0, 2]-M[2, 0])/s, (M[1, 0]-M[0, 1])/s, s/4])
    i = int(np.argmax(np.diag(M))); j, k = (i+1) % 3, (i+2) % 3; s = np.sqrt(1+M[i, i]-M[j, j]-M[k, k])*2; q = np.empty(4); q[i] = s/4; q[j] = (M[j, i]+M[i, j])/s; q[k] = (M[k, i]+M[i, k])/s; q[3] = (M[k, j]-M[j, k])/s; return q
def turn(L, bone, ax, deg):
    """在画面坐标里（x 朝前、y 离镜头远、z 朝上）把某根骨头连同它下面的一起转 deg 度。"""
    p, q = L[0].copy(), L[1].copy(); b = hk.I[bone]; H, G = hk.fk(p, q); a = np.asarray(ax, float); a = a/np.linalg.norm(a); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); R = np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K; Gn = R@G[b]; par = hk.PAR[b]; M = hk.C.T@Gn; Mp = hk.C.T@G[par] if par >= 0 else np.eye(3); q[b] = m2q(Mp.T@M); return p, q
def ease(t): t = np.clip(t, 0, 1); return t*t*(3-2*t)
def frames(first, clip, lead=36, settle=0):
    """lead 格从静止揉到 first，停 settle 格，再放 clip（局部姿势的列表）"""
    R = (REST_P, REST_Q); return [mix(R, first, ease((i+1)/lead)) for i in range(lead)]+[first]*settle+list(clip)
def world(Ls): return [hk.fk(*L) for L in Ls]
c = hk.T['clips']; LK = c['loco']['start']
def loco(name): r = next(x for x in hk.L['clips'] if x[0] == name); return [loc(LK+r[1]+k) for k in range(r[2])], np.array(hk.L['adv'][r[1]:r[1]+r[2]])
def move(name, a=0, b=None): k = c[name]; b = k['n'] if b is None else b; return [loc(k['start']+i) for i in range(a, b)], np.array(k['adv'][a:b])
