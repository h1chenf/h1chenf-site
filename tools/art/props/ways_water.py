"""件里自带的水（塘、水洼、沟）在多高、哪儿、多大：ways_water.py [--least 0.2] [--out 水面.json] 套名…
水面是死的，没有雨圈；往房间里摆的人照这张表，在每一片上头抬两毫米铺一层房间自己的雨圈。
怎么认出来的：又平（一片里高低差不到三毫米）、又滑（糙不到 0.24）、又湿的三角，挨着的连成一片。回来的是 [多高, 左, 右, 后, 前, 几平米]，米，件自己的坐标。"""
import argparse, json, os, sys
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from core import read


def pools(name, kit, least):
    _, got = read('%s/models/%s.glb' % (kit, name)); out = []
    arm = np.asarray(Image.open('%s/tex/%s_arm.jpg' % (kit, name)).convert('RGB')).astype(float) / 255; H, W = arm.shape[:2]
    for _, m in got:
        V, F = m['v'].astype(float), m['f']; T, U = V[F], m['uv'][F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; n /= 2 * ar[:, None] + 1e-12
        c = U.mean(1); px, py = np.clip((c[:, 0] * W).astype(int), 0, W - 1), np.clip((c[:, 1] * H).astype(int), 0, H - 1)
        k = np.flatnonzero((n[:, 1] > 0.9985) & (np.ptp(T[:, :, 1], axis=1) < 0.004) & (arm[py, px, 1] < 0.24) & (arm[py, px, 2] > 0.80))
        if not len(k):
            continue
        _, at = np.unique(np.round(T[k].reshape(-1, 3), 4), axis=0, return_inverse=True); at = at.ravel(); who = np.repeat(np.arange(len(k)), 3)
        num, lab = connected_components(coo_matrix((np.ones(len(at)), (who, len(k) + at)), shape=(len(k) + at.max() + 1,) * 2), directed=False); lab = lab[:len(k)]
        for i in np.unique(lab):
            q = k[lab == i]; a = ar[q].sum()
            if a >= least:
                P = T[q].reshape(-1, 3); out.append([round(float(np.average(T[q][:, :, 1].mean(1), weights=ar[q])), 3)] + [round(float(x), 2) for x in (P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max(), a)])
    return sorted(out, key=lambda t: -t[5])


if __name__ == '__main__':
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('names', nargs='+'); A.add_argument('--kit', default='/tmp/taper-props/kit'); A.add_argument('--least', type=float, default=0.2); A.add_argument('--out'); o = A.parse_args(); table = {}
    for name in o.names:
        t = pools(name, o.kit, o.least)
        if t:
            table[name] = t
            print(name.ljust(20), '%d 片；' % len(t), '；'.join('高 %.2f 左右 %.1f..%.1f 前后 %.1f..%.1f %.1f 平米' % tuple(q) for q in t[:3]))
    if o.out:
        json.dump(table, open(o.out, 'w'), ensure_ascii=False, indent=0); print('写进', o.out, len(table), '件')
