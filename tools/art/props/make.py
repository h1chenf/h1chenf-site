#!/usr/bin/env python3
"""做成游戏里能用的：make.py zc_stone [--size 1024] [--fine 1 快看] [--rays 6] [--out 文件夹]
出 <out>/models/<套>.glb 和 <out>/tex/<套>_alb.jpg、_nor.png、_arm.jpg。一套几块合一张贴图。"""
import argparse, glob, runpy, time
from concurrent.futures import ThreadPoolExecutor
from lib import *
from tame import tame

# 每条串自己的清单在 sets/ 里，一条串一个文件；怎么写见 sets/nature.py
def read_sets():
    got, who = {}, {}
    for p in sorted(glob.glob(os.path.join(HERE, 'sets', '*.py'))):
        for k, v in runpy.run_path(p)['SETS'].items():
            assert k not in got, '套名 %s 在 %s 和 %s 里都有，改一个' % (k, who[k], os.path.basename(p))
            got[k], who[k] = v, os.path.basename(p)
    return got


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('set'); a.add_argument('--size', type=int); a.add_argument('--fine', type=int, default=2); a.add_argument('--out', default=os.path.join(OUT, 'kit')); a.add_argument('--rays', type=int)
    a.add_argument('--padding', type=int, default=6)
    o = a.parse_args()
    SETS = read_sets()
    if o.set not in SETS:
        raise SystemExit('没有这一套：%s。有的是：%s' % (o.set, '、'.join(SETS)))
    S = SETS[o.set]
    rays = o.rays or S.get('rays', 20)
    size = o.size or S['size']
    t0 = time.time()
    say = lambda x: print('%5.1f 秒　%s' % (time.time() - t0, x), flush=True)
    subprocess.run([os.path.join(HERE, 'build.sh')] + [p['src'] for p in S['pieces']], check=True)
    shapes = [Shape(p['src'], False) for p in S['pieces']]
    say('形状淋好了')
    raw = []
    for s, p in zip(shapes, S['pieces']):
        v, f = s.mesh(p['faces'], p['step'], close=p.get('close', False), window=p.get('window'), front=p.get('front', False), thick=p.get('thick', False) or p.get('wet', False), least=p.get('least', 0.02), focus=p.get('focus'), see=p.get('see', (1, 1, 1)), careful=p.get('careful', False), eye=p.get('eye'), seal=p.get('seal', 0.0), crumb=p.get('crumb', 0.10))
        say('%s：%d 个三角，%d 个点' % (p['src'], len(f), len(v)))
        raw.append((v, f))
    twigs = [s.sweep(620.0 * size / 2048 * p.get('twig', 1), 330.0 * size / 2048 * p.get('twig', 1)) if p.get('thick') else [] for s, p in zip(shapes, S['pieces'])]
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
    laid = unwrap(raw, keep, o.padding, density=[p['dense'] for p in S['pieces']], strips=[p.get('strips', 1) for p in S['pieces']], hide=[p.get('hide') for p in S['pieces']])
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
        parts.append(bake(s, v, f, uv, n, t, size * o.fine, rays=rays, ao_reach=p['far'], fine=o.fine, reach=p.get('reach', 0.03)))
        cut = [-1e9] + p.get('split', []) + [1e9]
        for x0, x1 in zip(cut[:-1], cut[1:]):
            mid = v[f].mean(1)[:, 0]
            w, g = used(dict(v=v, n=n, t=t, uv=uv), f[(mid >= x0) & (mid < x1)])
            if len(cut) > 2:
                lo, hi = w['v'].min(0), w['v'].max(0)
                w['v'] = w['v'] - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
            w['v'] = w['v'] + np.float32(p.get('shift', [0, 0, 0]))
            if p.get('core') and len(cut) == 2:                  # 背面去掉了的件，里头放个挡光的芯子（core.py）
                from core import core, with_core
                c = core(s, p)
                if c:
                    m = with_core(dict(w, f=g), c, p.get('shift', [0, 0, 0])); g = m.pop('f'); w = m
            if p.get('veil') and len(cut) == 2:                  # 石板缝通到底的路，底下竖几排挡光的薄片（core.py 的 veil）
                from core import veil, with_core
                c = veil(dict(w, f=g), 13 if p['veil'] is True else p['veil'])
                if len(c[1]):
                    m = with_core(dict(w, f=g), c, [0, 0, 0], (0, 0, -1)); g = m.pop('f'); w = m
            if p.get('straw') and len(cut) == 2:                 # 稻茬这类几毫米粗的，烘完了再一根一根长出来（straw.py）
                from straw import add
                m = add(s, dict(w, f=g), parts, size, o.fine, p.get('shift', [0, 0, 0])); g = m.pop('f'); w = m
            out.append(('%s_%s' % (o.set, 'abcdefghijklmnopqrstuvwxyz'[len(out)]), dict(w, f=g)))
        say('%s 烘好了，%d 个像素' % (p['src'], len(parts[-1][0])))
    full = write_maps(o.set, os.path.join(o.out, 'tex'), size, o.fine, parts, S.get('calm', False))
    for s, p in zip(shapes, S['pieces']):
        if p.get('heart'):                                    # 只有正面的大件：里头垫一颗实心的挡光
            v, f = s.heart(**(p['heart'] if isinstance(p['heart'], dict) else {}))
            for k, (lo, hi) in p.get('window', {}).items():   # 跟外皮裁一样大、挪一样远，不然芯子戳到旁边那一截里去
                v[:, k] = np.clip(v[:, k], lo, hi)
            v = v + np.float32(p.get('shift', [0, 0, 0]))
            out.append((o.set + '_shell', dict(v=v, f=f, n=smooth_normals(v, f).astype(np.float32), t=np.tile(np.float32([1, 0, 0, 1]), (len(v), 1)), uv=np.tile(darkest(full), (len(v), 1)))))
    write_glb(os.path.join(o.out, 'models', o.set + '.glb'), o.set, out)
    if S.get('calm'):
        from hem import hem
        hem(o.set, o.out, o.out)
    if S.get('quiet'):                                                       # 朝天的亮面压到几格以下（quiet.py）
        from quiet import quiet, keep
        keep(o.set, o.out)
        quiet(o.set, o.out, o.out, S['quiet'])
    for q in S.get('press', ()):                                              # 看过照片又补压的几处，重烘照着再压一道（路和桥的 sets/ways.py 末尾有例子）
        from quiet import quiet
        quiet(o.set, o.out, o.out, **q)
    for name, m in out:
        size_m = m['v'].max(0) - m['v'].min(0)
        print('    %s　%d 个三角　宽 %.2f 高 %.2f 厚 %.2f 米' % (name, len(m['f']), *size_m))
    if S.get('after'):                                        # 放进总图比过以后改的明暗，照着再改一遍
        print('    照 after 改了', tame(o.set, S['after'], o.out, o.out))
    say('写好了')
