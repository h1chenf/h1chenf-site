"""接得上接不上：同一类件的两头，一件一件量断面，跟大伙儿的中位数差多少（厘米），差过三厘米的点名。
../.venv/bin/python ways_ends.py zc_verge_ 1.6 9.6 0.4      # 哪一类、从 z 多少量到多少、隔多远一个点
本来就两样断面的（石板转泥那两截、上坡下坡的）也会点出来，不算毛病。"""
import glob, os, sys
import numpy as np
from lib import OUT
from ways_walk import read_glb, height

kind, z0, z1, dz = sys.argv[1], *map(float, sys.argv[2:5])
zs = np.arange(z0, z1 + 1e-6, dz); ends = {}
for path in sorted(glob.glob(os.path.join(OUT, 'kit', 'models', kind + '*.glb'))):
    V, F, at = [], [], 0
    for m in read_glb(path):
        V.append(m['v']); F.append(m['f'].reshape(-1, 3) + at); at += len(m['v'])
    V, F = np.concatenate(V).astype(float), np.concatenate(F).astype(int); lo, hi = V[:, 0].min(), V[:, 0].max()
    for side, x, way in (('左', lo, 1), ('右', hi, -1)):
        G = F[np.abs(V[F][:, :, 0].mean(1) - x) < 0.6]                                  # 只看靠头上的三角面
        ends[os.path.basename(path)[3:-4], side] = np.array([np.median([height(V, G, np.array([x + way * e]), z)[0] for e in (0.012, 0.020, 0.030)]) for z in zs])
A = np.array(list(ends.values())); A[~np.isfinite(A)] = np.nan
mid = np.array([np.nanmedian(c) if np.isfinite(c).any() else np.nan for c in A.T])
print('z    ', ' '.join('%5.1f' % z for z in zs)); print('中位 ', ' '.join('%5.0f' % (100 * m) for m in mid))
for (name, side), h in ends.items():
    d = 100 * (h - mid); worst = np.max(np.abs(np.where(np.isfinite(d), d, 0)))
    if worst > 3: print('%-16s%s 最多差 %.0f：' % (name, side, worst), ' '.join('%5.0f' % x if np.isfinite(x) and abs(x) > 2 else '    .' for x in d))
