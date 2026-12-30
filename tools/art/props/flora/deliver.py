"""交货：把做好的放进资产库，放完读回来核一遍，顺手印出清单里的表。deliver.py 件名 件名 …（不写 = pieces.py 里的全部）"""
import os, shutil, sys, time
import numpy as np
from PIL import Image
from kit import OUT
from peek import load, shot
from pieces import LIST

LIB = os.environ.get('LIB', '/mnt/project-files/art-tools/烛城资产库_12-30')

def measure(path):
    M = load(path)
    assert len(M) == 1, path
    m = M[0]
    lo, hi = m['v'].min(0), m['v'].max(0)
    _, over = shot(M, None, max(hi[1] - lo[1], (hi[0] - lo[0]) * 0.9) * 1.1, 700, 700, foot=0.05 - min(lo[1], 0) / 3.2, cx=(lo[0] + hi[0]) / 2, black=True)
    return m['v'], m['f'], m['col'], m['mat'], over


if __name__ == '__main__':
    want = sys.argv[1:] or [x[0] for x in LIST]
    src = os.path.join(OUT, 'kit')
    sets = set()
    for name, what, where, tex, sway, how in LIST:
        if name not in want:
            continue
        for n in (name, name + '_far'):
            shutil.copyfile(os.path.join(src, 'models', n + '.glb'), os.path.join(LIB, '模型', n + '.glb'))
        for ext in ('alb.jpg', 'nor.png', 'arm.jpg'):
            if (tex or name) not in sets:                             # 几件共用一套的只拷一回
                shutil.copyfile(os.path.join(src, 'tex', '%s_%s' % (tex or name, ext)), os.path.join(LIB, '贴图', '%s_%s' % (tex or name, ext)))
        sets.add(tex or name)
    time.sleep(10)
    bad = 0
    for name, what, where, tex, sway, how in LIST:
        if name not in want:
            continue
        v, f, c, mat, over = measure(os.path.join(LIB, '模型', name + '.glb'))
        w, g, d, mat2, _ = measure(os.path.join(LIB, '模型', name + '_far.glb'))
        same = all(open(os.path.join(LIB, '模型', n + '.glb'), 'rb').read() == open(os.path.join(src, 'models', n + '.glb'), 'rb').read() for n in (name, name + '_far'))
        size = [Image.open(os.path.join(LIB, '贴图', '%s_%s' % (tex or name, e))).size for e in ('alb.jpg', 'nor.png', 'arm.jpg')]
        ok = same and mat == mat2 == (tex or name) and len(set(size)) == 1 and max(size[0]) <= 1024 and c[:, 3].min() < 0.95 and len(g) < 0.5 * len(f)
        bad += not ok
        z = np.ptp(v, axis=0)
        tall = '%.1f' % v[:, 1].max() if v[:, 1].max() > 0.3 else '%.2f' % v[:, 1].max()
        hang = '（往下垂 %.1f）' % -v[:, 1].min() if name == 'zc_sward_b' else ''
        print('| %s | %s%s | %s | %.1f × %s%s × %.1f | %d / %d | %.1f | %g |' % (name, what, '。' + how if how else '', where, z[0], tall, hang, z[2], len(f), len(g), over, sway) + ('' if ok else '　← 不对：%s' % ((same, mat, mat2, size, float(c[:, 3].min()), len(f), len(g)),)))
    print('%d 件，%d 件不对' % (len(want), bad))
