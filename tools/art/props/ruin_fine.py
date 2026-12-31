#!/usr/bin/env python3
"""一件里头有一根木头最要紧、混着减面老分不到几个面，用这个烘：ruin_fine.py zc_ruin_shaft [make.py 的那些参数照给；只看网格不烘加 --mesh 文件.npz]。
木头跟石头、土分开建网格、分开减面，再插回一起；整件的面数一个不多。贴图还是照整件的形烘。
形状那边要有：<件>_stones.cpp（只有石头和土），<件>.cpp 里的 grid_wood。
清单里写 wood：faces 木头分多少个三角，step 格子多密，box 木头在哪（x、y、z 各从哪到哪）。"""
import runpy, sys
from lib import *


def wood(s, w):
    import fast_simplification as fs
    from scipy.ndimage import gaussian_filter
    from skimage.measure import marching_cubes
    lo, hi = np.array(w['box'], np.float32).T
    h = w['step']; n = np.ceil((hi - lo) / h).astype(int) + 1
    g = np.zeros(int(np.prod(n)), np.float32)
    s.L.grid_wood.argtypes = s.L.grid.argtypes
    s.L.grid_wood(*[float(x) for x in lo], h, int(n[0]), int(n[1]), int(n[2]), g)
    v, f, _, _ = marching_cubes(gaussian_filter(g.reshape(n[2], n[1], n[0]), w.get('smooth', 1.5), mode='nearest'), 0.0)      # 半厘米以下的木纹交给贴图，面留给槽口的弯
    v, f = (v[:, ::-1] * h + lo).astype(np.float32), f[:, ::-1].astype(np.int32)
    if signed(v, f) < 0:
        f = f[:, ::-1].copy()
    v, f = biggest(v, f, 0.02)
    a, b = fs.simplify(v, f, target_count=w['faces'], agg=4)
    return tidy(np.asarray(a, np.float32), np.asarray(b, np.int32))


def mesh(s, faces, step=0.008, **k):
    w = WOOD[s.name]
    v2, f2 = wood(s, w)
    v, f = plain(Shape(s.name + '_stones', False), faces - len(f2), step, **k)
    print('    木头 %d 个三角，石头和土 %d 个' % (len(f2), len(f)), flush=True)
    return np.concatenate([v, v2]).astype(np.float32), np.concatenate([f, f2 + len(v)]).astype(np.int32)


plain, Shape.mesh = Shape.mesh, mesh
if __name__ == '__main__':
    P = runpy.run_path(os.path.join(HERE, 'sets', 'ruins.py'))['SETS'][sys.argv[1]]['pieces']
    WOOD = {p['src']: p['wood'] for p in P}
    subprocess.run([os.path.join(HERE, 'build.sh')] + [p['src'] + '_stones' for p in P] + ([p['src'] for p in P] if '--mesh' in sys.argv else []), check=True)
    if '--mesh' in sys.argv:
        p = P[0]
        v, f = Shape(p['src'], False).mesh(p['faces'], step=p['step'], window=p.get('window'), thick=p.get('wet', False), least=p.get('least', 0.02))
        np.savez(sys.argv[sys.argv.index('--mesh') + 1], v=v, f=f)
        print('一共 %d 个三角' % len(f))
    else:
        sys.argv = ['make.py'] + sys.argv[1:]
        runpy.run_path(os.path.join(HERE, 'make.py'), run_name='__main__')
