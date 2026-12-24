"""带贴图效果的快看：不用展 UV，逐像素问 shade()。"""
import numpy as np
from sdfkit import *
from preview import S_, strip
from PIL import Image
def merge(parts):
    Vs, Qs, I, o = [], [], [], 0
    for i, p in enumerate(parts): Vs.append(p['V']); Qs.append(p['Q']+o); I.append(np.full(len(p['Q']), i)); o += len(p['V'])
    return np.vstack(Vs), np.vstack(Qs), np.concatenate(I)
def look(parts, shade, yaw=0, W=640, H=960, cx=0, cz=460, scale=1., ss=2, key=(-.45, -.75, .6), aod=40, bg=(203, 201, 199), pitch=0, plain=False, cache={}):
    k = id(parts)
    if cache.get('k') != k:
        V, Q, I = merge(parts); N = np.vstack([p['N'] if 'N' in p else normals(p['V'], p['Q']) for p in parts]); cache.update(k=k, V=V, Q=Q, I=I, N=N, A=ao(V, Q, N, aod, 1000))
    V, Q, I, N, A = (cache[x] for x in 'VQINA'); off = np.cumsum([0]+[len(p['V']) for p in parts]); s = Shot(V, Q, yaw=yaw, pitch=pitch, W=W, H=H, cz=cz, cx=cx, scale=scale, ss=ss); P = s.attr(V.astype(np.float32)); n = unit(s.attr(N)).astype(np.float32); vd = s.R[2]; back = (n@vd) > 0; a = s.attr(A); pid = I[s.T[s.hit]//2]; col = np.zeros((len(P), 3), np.float32); M = n.copy(); ro = np.full(len(P), .5, np.float32)
    for i, p in enumerate(parts):
        j = np.flatnonzero(pid == i)
        if len(j): col[j], M[j], _, ro[j] = (shade(P[j], n[j], p['kind'], **({'lin': (p['ins'][s.i[j]-off[i]].min(1) > 0).astype(np.float32)} if 'ins' in p else {})) if not plain else (np.full((len(j), 3), .75), n[j], 0, .5))
    kv = unit(np.array(key, float)); kd = s.R[0]*kv[0]+s.R[2]*kv[1]+s.R[1]*kv[2]; kv2 = unit(np.array([.8, -.35, .25])); kd2 = s.R[0]*kv2[0]+s.R[2]*kv2[1]+s.R[1]*kv2[2]; up = M[:, 2]*.5+.5; d = np.clip(M@kd, 0, 1); d2 = np.clip(M@kd2, 0, 1); lum = .78*d*(.3+.7*a)+.20*d2*a+(.20+.34*up)*a; hv = unit(kd-vd); pw = 2/np.maximum(ro, .05)**4; pw = np.clip(pw, 4, 400); sp = np.clip(M@hv, 0, 1)**pw*(.05+.10*(1-ro))*np.sqrt(pw)/3*(.3+.7*a); fr = np.clip(1+(M@vd), 0, 1)**4*.10*a; lin = col**2.2*lum[:, None]*1.12+(sp+fr)[:, None]; return s.image(255*np.clip(lin, 0, 1)**(1/2.2), bg=bg)
def save(ims, name): Image.fromarray(strip(ims, bg=255)).save(S_+name)
