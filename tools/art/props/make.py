#!/usr/bin/env python3
"""做成游戏里能用的：make.py zc_stone [--size 1024] [--fine 1] [--out 文件夹]
出 <out>/models/<套>.glb 和 <out>/tex/<套>_alb.jpg、_nor.png、_arm.jpg。一套几块合一张贴图。"""
import argparse, time
from concurrent.futures import ThreadPoolExecutor
from lib import *

# 套名：贴图多大；每一件：形状、三角数、贴图多细（1 是平均）、网格格子多密（米）、缝里看多远（米）
# close = 底也封上；split = 一起做的几块从哪几个 x 切开，切完各自挪到自己脚下的正中
SETS = {
    'zc_stone': dict(size=2048, pieces=[
        dict(src='stone_a', faces=4200, dense=1.0, step=0.007, far=0.45),
        dict(src='stone_b', faces=3400, dense=0.9, step=0.008, far=0.45),
        dict(src='stone_c', faces=1900, dense=1.25, step=0.005, far=0.20, close=True, split=[-0.09, 0.40]),
    ]),
    'zc_road': dict(size=2048, pieces=[
        dict(src=x, faces=5200, dense=[1.0, 1.0, 0.45], step=0.010, far=0.40, window={0: (-0.012, 4.012), 1: (-0.66, 0.09), 2: (-1.10, 1.56)}, shift=[-2.0, 0, 0], front=True, wet=True) for x in ('ground_a', 'ground_b')
    ]),
    'zc_wood': dict(size=2048, pieces=[
        dict(src='wood_a', faces=2200, dense=1.0, step=0.0055, far=0.25),
        dict(src='wood_b', faces=3600, dense=1.0, step=0.0050, far=0.25),
    ]),
    'zc_tree': dict(size=2048, pieces=[
        dict(src='tree_a', faces=5900, dense=1.0, step=0.009, far=0.45, thick=True, rain=(40000, 0.012, 260, 0.998)),
    ]),
}

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('set'); a.add_argument('--size', type=int); a.add_argument('--fine', type=int, default=1); a.add_argument('--out', default=os.path.join(OUT, 'kit')); a.add_argument('--rays', type=int, default=20)
    a.add_argument('--padding', type=int, default=6)
    o = a.parse_args()
    S = SETS[o.set]
    size = o.size or S['size']
    t0 = time.time()
    say = lambda x: print('%5.1f 秒　%s' % (time.time() - t0, x), flush=True)
    subprocess.run([os.path.join(HERE, 'build.sh')] + [p['src'] for p in S['pieces']], check=True)
    shapes = [Shape(p['src'], False) for p in S['pieces']]
    say('形状淋好了')
    raw = []
    for s, p in zip(shapes, S['pieces']):
        v, f = s.mesh(p['faces'], p['step'], close=p.get('close', False), window=p.get('window'), front=p.get('front', False), thick=p.get('thick', False) or p.get('wet', False))
        say('%s：%d 个三角，%d 个点' % (p['src'], len(f), len(v)))
        raw.append((v, f))
    twigs = [s.sweep(620.0 * size / 2048, 330.0 * size / 2048) if p.get('thick') else [] for s, p in zip(shapes, S['pieces'])]
    keep = size
    if any(twigs):                                            # 细枝一条一条码在右边和底下，粗的那截摊在左上角
        every = [x for t in twigs for x in t]
        while keep > size // 3:
            put = shelve(every, size, keep, max(2, o.padding // 2))
            if put:
                break
            keep -= size // 64
        assert put, '细枝码不下'
        say('细枝 %d 根，%d 个三角；左上角留 %d 像素给粗的' % (len(every), sum(len(x[1]) for x in every), keep))
    laid = unwrap(raw, keep, o.padding, density=[p['dense'] for p in S['pieces']])
    if any(twigs):
        c = 0
        for i, t in enumerate(twigs):
            v, f, uv, src = laid[i]
            V, F_, U, R = [v], [f], [uv * keep / size], [src]
            nv, ns = len(v), int(src.max()) + 1
            for x in t:
                V.append(x[0]); F_.append(x[1] + nv); U.append((x[2] + put[c]) / size); R.append(x[4] + ns)
                nv += len(x[0]); ns += int(x[4].max()) + 1; c += 1
            laid[i] = (np.concatenate(V), np.concatenate(F_).astype(np.int32), np.concatenate(U).astype(np.float32), np.concatenate(R))
    say('展开了')
    parts, out = [], []
    for s, p, (v, f, uv, src) in zip(shapes, S['pieces'], laid):
        n = normals(v, f, src)
        t = tangents(v, f, uv, n)
        s.rain(*p.get('rain', ()))
        parts.append(bake(s, v, f, uv, n, t, size * o.fine, rays=o.rays, ao_reach=p['far']))
        cut = [-1e9] + p.get('split', []) + [1e9]
        for x0, x1 in zip(cut[:-1], cut[1:]):
            mid = v[f].mean(1)[:, 0]
            w, g = used(dict(v=v, n=n, t=t, uv=uv), f[(mid >= x0) & (mid < x1)])
            if len(cut) > 2:
                lo, hi = w['v'].min(0), w['v'].max(0)
                w['v'] = w['v'] - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
            w['v'] = w['v'] + np.float32(p.get('shift', [0, 0, 0]))
            out.append(('%s_%s' % (o.set, 'abcdefghijkl'[len(out)]), dict(w, f=g)))
        say('%s 烘好了，%d 个像素' % (p['src'], len(parts[-1][0])))
    write_maps(o.set, os.path.join(o.out, 'tex'), size, o.fine, parts)
    write_glb(os.path.join(o.out, 'models', o.set + '.glb'), o.set, out)
    for name, m in out:
        size_m = m['v'].max(0) - m['v'].min(0)
        print('    %s　%d 个三角　宽 %.2f 高 %.2f 厚 %.2f 米' % (name, len(m['f']), *size_m))
    say('写好了')
