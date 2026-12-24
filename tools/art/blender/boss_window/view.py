"""快看：不开 Blender，自己把网格画出来（正交，带一点环境遮挡），一张一两秒。
  python view.py 输出.png [部件前缀…] [yaw=度] [pitch=度] [box=x0,y0,x1,y1] [k=倍数] [over=1 和原图叠] """
import sys, os, numpy as np, numba as nb
from kit import px, unit, CX, GY
@nb.njit(cache=True, fastmath=True)
def _z(S, F, N, C, Z, O, K, base):
    h, w = Z.shape
    for t in range(len(F)):
        a, b, c = F[t]; ax, ay, az, bx, by, bz, cx, cy, cz = S[a, 0], S[a, 1], S[a, 2], S[b, 0], S[b, 1], S[b, 2], S[c, 0], S[c, 1], S[c, 2]
        D = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(D) < 1e-9: continue
        x0 = max(int(np.ceil(min(ax, bx, cx))), 0); x1 = min(int(np.floor(max(ax, bx, cx))), w-1); y0 = max(int(np.ceil(min(ay, by, cy))), 0); y1 = min(int(np.floor(max(ay, by, cy))), h-1); iD = 1/D
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))*iD; q = ((bx-ax)*(y-ay)-(x-ax)*(by-ay))*iD
                if v < -1e-6 or q < -1e-6 or v+q > 1+1e-6: continue
                z = az+v*(bz-az)+q*(cz-az)
                if z < Z[y, x]:
                    Z[y, x] = z; u = 1-v-q; K[y, x] = base+t+1
                    s = -1. if D > 0 else 1.
                    for i in range(3): O[y, x, i] = (u*N[a, i]+v*N[b, i]+q*N[c, i])*s
                    C[y, x] = t if D < 0 else -t-1
@nb.njit(cache=True, fastmath=True, parallel=True)
def _ao(Z, R, k, A):
    h, w = Z.shape; D = np.array([[1., 0], [.7, .7], [0, 1.], [-.7, .7], [-1., 0], [-.7, -.7], [0, -1.], [.7, -.7]])
    for y in nb.prange(h):
        for x in range(w):
            z = Z[y, x]
            if z > 1e8: A[y, x] = 1; continue
            o = 0.
            for d in range(8):
                m = 0.
                for s in (.12, .3, .6, 1.):
                    r = R*k*s; i = int(y+D[d, 1]*r); j = int(x+D[d, 0]*r)
                    if 0 <= i < h and 0 <= j < w and Z[i, j] < 1e8: q = (z-Z[i, j])/(r/k); m = max(m, min(q, 2.2)*(1-.35*s)/(1+max(z-Z[i, j]-R*1.6, 0.)/R*2))
                o += m
            A[y, x] = max(0., 1-o/8*.62)
COL = dict(plate=(.80, .80, .815), dark=(.075, .075, .085), cloth=(.88, .875, .87), silver=(.62, .63, .66), glass=(.78, .86, .98), gold=(.98, .88, .70))
def shade(parts, yaw=0., pitch=0., box=(0, 0, 832, 1248), k=2, ss=2, bg=(.52, .54, .58), key=(.45, -.62, .75), ctr=(0, 0, 0)):
    """parts: [(V,N,F,mat)]。画布是参考图的像素范围 box。"""
    K = k*ss; x0, y0, x1, y1 = box; w, h = int((x1-x0)*K), int((y1-y0)*K); Z = np.full((h, w), 1e9); O = np.zeros((h, w, 3)); ID = np.zeros((h, w), np.int64); C = np.zeros((h, w), np.int64); a, b = np.radians(yaw), np.radians(pitch); Ry = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]); R = Rx@Ry; ctr = np.asarray(ctr, float); base = 0; mats = []
    for V, N, F, mt in parts:
        P = (V-ctr)@R.T+ctr; q = px(P); S = np.stack([(q[:, 0]-x0)*K-.5, (q[:, 1]-y0)*K-.5, -q[:, 2]], 1); _z(S, np.ascontiguousarray(F, np.int64), np.ascontiguousarray(N@R.T), C, Z, O, ID, base); mats.append((base, base+len(F), mt)); base += len(F)
    hit = Z < 1e8; n = unit(O); alb = np.zeros((h, w, 3)); 
    for lo, hi, mt in mats: alb[(ID > lo) & (ID <= hi)] = COL.get(mt, (.8, .3, .8))
    A = np.ones((h, w)); _ao(Z, 26., K, A); L = unit(np.array(key, float)); d = np.clip(n@L, 0, 1); f = np.clip(-n[..., 1], 0, 1); up = n[..., 2]*.5+.5; H = unit(L+np.array([0, -1., 0])); sp = np.clip(n@H, 0, 1)**28; s = (.10+.17*up+.10*f)*A+.80*d*(.35+.65*A); im = alb*s[..., None]+(.30*sp*A)[..., None]*(alb.mean(-1, keepdims=True)**.7); bgc = np.array(bg)*np.ones((h, w, 1)); im = np.where(hit[..., None], im, bgc); im = np.clip(im, 0, 1)**(1/1.9); im = im.reshape(h//ss, ss, w//ss, ss, 3).mean((1, 3)); return (im*255+.5).astype(np.uint8), hit.reshape(h//ss, ss, w//ss, ss).mean((1, 3)), Z[::ss, ::ss], (ID[::ss, ::ss], mats)
