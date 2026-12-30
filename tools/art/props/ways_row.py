"""路和桥的影子排成两行：ways_row.py 出.json [行1的套名,…] [行2的套名,…]。row.py 只露脚下四十厘米，桥和石阶要看到底下，所以另写。"""
import json, os, struct, sys
kit = os.environ.get('MODELS', os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit', 'models'))
rows = [r.split(',') for r in sys.argv[2:]] or [['zc_step_slab', 'zc_step_rock', 'zc_slab_end', 'zc_slab_one'], ['zc_log_fork', 'zc_hop_ford']]


def size(name):
    b = open(os.path.join(kit, name + '.glb'), 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    p = [g['accessors'][x['attributes']['POSITION']] for m in g['meshes'] for x in m['primitives']]
    return [min(q['min'][i] for q in p) for i in range(3)], [max(q['max'][i] for q in p) for i in range(3)]


items, shots = [], []
for r, names in enumerate(rows):                              # 一行一行隔开四十米，各拍各的
    x = X = 40.0 * r; x += 1.0; top = 2.0; low = -0.75
    for n in names:                                           # 名字@抬多高：往右下去的石阶抬起来，才看得见整个影子
        n, up = (n.split('@') + ['0'])[:2]; up = float(up)
        lo, hi = size(n)
        items.append(dict(glb='@MODELS@/%s.glb' % n, tex='@TEX@', at=[round(x - lo[0], 3), up, 0], damp=1, wet=0.45))
        x += hi[0] - lo[0] + 0.55; top = max(top, hi[1] + up); low = min(low, max(lo[1] + up, -1.15))
    wide = x - X + 0.9                                        # 照平时镜头那么远拍（一屏 10.5 米高、18.7 米宽），一行排不下就退远点；凑近了拍，两头会让透视拉歪。拍完上下裁掉
    shots.append(dict(name='black%d' % (r + 1), black=True, view=round(max(10.5, wide * 9 / 16), 3), at=[round(X + wide / 2 - 0.65, 3), 0, 0], hero=[X, 0.0], dof=False, wait=3))
json.dump({'land': {'tex': '@STOCK@/tex', 'path': False, 'bank': False, 'back': False}, 'items': items, 'shots': shots}, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1)
print(len(items), '件', [s['view'] for s in shots])
