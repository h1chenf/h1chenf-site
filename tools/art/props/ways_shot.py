#!/usr/bin/env python3
"""路和桥拍照用的：把一份简单的清单摊成看样台认得的清单。
ways_shot.py sheets/xx.json 出去.json
清单里写 "bed": {"line": "…", "gaps": ["…"], "water": -0.9}，就现捏一块地垫在底下；"dress": {"back": 几丛, "front": 几丛, "stones": 几块, "seed": 1} 就在地上撒草和石头（都是资产库里的，只为照片好看）。
"row": [["zc_slab_one", x, y], ["road_a", x, y], …] 一件一件摆上去，road_a、road_b 是资产库的石板路。
末尾加 near：拍 "near" 里的近景，不拍 "shots"；每张近景的 "scan" 是摆在旁边比的扫描件（只在近景里摆，合照里没有）。"""
import json
import sys
import numpy as np
from ways_bed import bed, ground
from lib import write_glb


def main(src, out, near=''):
    q = json.load(open(src))
    close = q.pop('near', [])
    if near:
        q['shots'] = [{**dict(view=3.2, dof=False, wait=6), **{k: v for k, v in s.items() if k != 'scan'}} for s in close]
        q['items'] = q.get('items', []) + [dict(glb='@STOCK@/models/%s.glb' % c['glb'], tex='@STOCK@/tex', wet=0.6, name='scan%d' % i, **{k: v for k, v in c.items() if k != 'glb'}) for i, c in enumerate(s['scan'] for s in close if 'scan' in s)]
    items, b = [], q.pop('bed', None)
    pair = lambda s: [float(v) for v in s.split(',')]
    if b:
        line, gaps, water = [pair(s) for s in b['line'].split()], [pair(s) for s in b.get('gaps', [])], b.get('water', -0.9)
        low = [pair(s) for s in b.get('low', [])]
        glb = out.replace('.json', '_bed.glb')
        x0, x1 = b.get('x', [-16.0, 16.0])
        write_glb(glb, 'brown_mud_03', [('bed', bed(line, gaps, water, x0=x0, x1=x1, low=low, bare=b.get('bare', False), hill=b.get('hill'), hollow=[pair(v) for v in b.get('hollow', [])], inner=b.get('inner'), sea=b.get('sea')))])
        items.append(dict(glb=glb, tex='@STOCK@/tex', at=[0, 0, 0], wet=b.get('wet', 0.1), lift=b.get('lift', 0.48), bump=b.get('bump', 0.6), rough=b.get('rough', 1.45), name='bed'))      # 垫的地压哑压暗，别一地白点抢了件
        d, grown = q.pop('dress', None), q.pop('grown', [])
        if d or grown:
            X, Z, Y = ground(line, gaps, water, x0=x0, x1=x1, low=low, bare=b.get('bare', False), hill=b.get('hill'), hollow=[pair(v) for v in b.get('hollow', [])], inner=b.get('inner'), sea=b.get('sea'))
            high = lambda x, z: float(Y[np.abs(Z - z).argmin(), np.abs(X - x).argmin()])
        for n, x, z, turn, size, *up in grown:                                  # 一棵一棵点着摆的草、枯树、石头，都是资产库里的：[名字, 左右, 前后, 转几度, 多大, 往上提多少]
            green = n.split('_')[1] in ('sward', 'umbel', 'dock', 'thistle', 'teasel', 'fern', 'reed', 'rush', 'typha', 'calamus')
            items.append(dict(glb='@LIB@/模型/%s.glb' % n, tex='@LIB@/贴图', at=[x, round(high(x, z) + (up[0] if up else -0.04), 3), z], turn=[turn, 0, 0], scale=size, name='%s%d' % (n, len(items)), **(dict(plant=1, sway=1) if green else dict(damp=0.6, wet=0.12, rough=1.35, lift=0.85))))        # 陪衬的石头别淋得太湿，不然晃得比正主还亮
        if d:
            r = np.random.RandomState(d.get('seed', 1))
            span = d.get('span', [-9.5, 9.5])
            def scatter(n, near, far, what, size, sink):
                put, tries = 0, 0
                while put < n and tries < n * 60:
                    tries += 1
                    x, z = r.uniform(*span), r.uniform(near, far)
                    y = high(x, z)
                    if y < water - 0.02 or abs(high(x + 0.3, z) - high(x - 0.3, z)) > 0.55:
                        continue
                    put += 1
                    p = what[r.randint(len(what))]
                    items.append(dict(glb='@LIB@/模型/%s.glb' % p[0], piece=p[1], tex='@LIB@/贴图', at=[round(x, 3), round(y - sink, 3), round(z, 3)], turn=[int(r.uniform(0, 360)) if p[0] == 'zc_grass' else int(r.uniform(-30, 30)), 0, 0], damp=1, wet=0.5, scale=round(r.uniform(*size), 2),
                                      name='%s%d' % (p[0], len(items)), **(dict(leaf=True, shadow=False) if p[0] == 'zc_grass' else {})))
            grass = [('zc_grass', '_a'), ('zc_grass', '_b')]
            scatter(d.get('back', 0), d.get('deep', -4.5), d.get('near', -1.35), grass, (0.55, 0.95), 0.04)
            scatter(d.get('front', 0), 1.55, 2.5, grass, (0.40, 0.75), 0.05)
            scatter(d.get('stones', 0), 1.5, 2.3, [('zc_stone', '_c'), ('zc_stone', '_d')], (0.22, 0.5), 0.10)
    for i, (n, x, y, *z) in enumerate(q.pop('row', [])):                       # 第四个数是前后，不写就在路上
        if n.startswith('road'):
            items.append(dict(glb='@LIB@/模型/zc_road.glb', piece=n[4:], tex='@LIB@/贴图', at=[x, y, 0], damp=1, wet=0.5, name='r%d' % i))
        else:
            items.append(dict(glb='@MODELS@/%s.glb' % n, tex='@TEX@', at=[x, y, z[0] if z else 0], damp=1, wet=0.5, name=n))
    q['items'] = items + q.get('items', [])
    json.dump(q, open(out, 'w'), ensure_ascii=False, indent=1)
    print(out, len(q['items']), '样')


if __name__ == '__main__':
    main(*sys.argv[1:4])
