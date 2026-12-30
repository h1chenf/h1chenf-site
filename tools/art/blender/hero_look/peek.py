"""看一眼：上排纯黑影子（按游戏镜头的侧面），下排素模"""
import sys, pickle, numpy as np
from paths import WORK
from look import *
def merged(res, skip=()):
    Vs, Fs, m = [], [], 0
    for k, x in res.items():
        if k in skip: continue
        F = np.asarray(x['F']); F = F if F.shape[1] == 4 else np.c_[F, F[:, 2]]; Vs.append(x['V']); Fs.append(F+m); m += len(x['V'])
    return np.vstack(Vs), np.vstack(Fs)
def sil(V, Q, yaw=0, W=420, H=700, cz=.90, cx=0., scale=.70, bg=(196, 200, 206)):
    s = Shot(np.asarray(V, np.float32)*U, Q, yaw, 0, W, H, cx*U, cz*U, scale, 2); return s.image(np.full((int(s.hit.sum()), 3), 14.), bg=bg)
if __name__ == '__main__':
    nm = sys.argv[1]; kinds = sys.argv[2]; out = sys.argv[3]; yaws = [float(a) for a in (sys.argv[4] if len(sys.argv) > 4 else '0,45').split(',')]; R1, R2 = [], []; cz = float(sys.argv[5]) if len(sys.argv) > 5 else .90; sc = float(sys.argv[6]) if len(sys.argv) > 6 else .70; W = int(sys.argv[7]) if len(sys.argv) > 7 else 420
    for k in kinds:
        res, E = pickle.load(open(WORK/f'm_{k}_{nm.replace(":", "_")}.pkl', 'rb')); V, Q = merged(res); c = (V[:, 0].min()+V[:, 0].max())/2 if nm != 'calm' else 0.
        for y in yaws: R1.append(sil(V, Q, y, W=W, cz=cz, cx=c, scale=sc)); R2.append(np.asarray(clayview(V, Q, y, 0, W, 700, cz=cz, cx=c, scale=sc)))
    Image.fromarray(np.vstack([strip(R1), strip(R2)])).save(out)
