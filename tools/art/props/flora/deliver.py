"""交货：把做好的放进资产库，放完读回来核一遍。deliver.py 件名 件名 …（不写 = 单子上全部）
单子就是下面这张 LIST：一件一行，名字、是什么、摆在哪儿、贴图套名（空 = 跟名字一样）、几片叶子爱动（sway）。"""
import os, shutil, sys, time
import numpy as np
from PIL import Image
from kit import OUT
from peek import load, shot

LIB = os.environ.get('LIB', '/mnt/project-files/art-tools/烛城资产库_12-30')
LIST = [
    ('zc_reed_a', '压弯的芦苇，风把湿透的穗子全甩到左边，两根从半腰折进水里', '水边、浅水里', '', 1.0),
    ('zc_sward_a', '一蓬茅草，像往左梳过的头发，梢上挑出五六根细穗', '坡脚、路后头', '', 0.6),
    ('zc_typha_a', '水烛，四根棒子高矮不齐，一根炸了絮，一根连叶子折下来', '浅水里', '', 0.8),
    ('zc_lotus_a', '残荷，破叶子塌成收了一半的伞，莲蓬低着头（用不用等房子挑定）', '水里', '', 0.35),
    ('zc_moss_stone_a', '长在立石 zc_stone_a 上的青苔，跟石头摆在同一处', '立石上', 'zc_moss', 0),
    ('zc_moss_stone_b', '长在卧石 zc_stone_b 上的青苔，跟石头摆在同一处', '卧石上', 'zc_moss', 0),
    ('zc_fern_a', '石缝蕨，一道斜缝三处长出来，长短差一倍，三根嫩头还卷着', '崖缝、墙缝、桥肚子，墙在 z = 0', '', 0.6),
    ('zc_fern_stone_a', '同一套蕨照着立石 zc_stone_a 的缝长的，跟石头摆在同一处', '立石上', 'zc_fern_a', 0.6),
]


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
    for name, what, where, tex, sway in LIST:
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
    for name, what, where, tex, sway in LIST:
        if name not in want:
            continue
        v, f, c, mat, over = measure(os.path.join(LIB, '模型', name + '.glb'))
        w, g, d, mat2, _ = measure(os.path.join(LIB, '模型', name + '_far.glb'))
        same = all(open(os.path.join(LIB, '模型', n + '.glb'), 'rb').read() == open(os.path.join(src, 'models', n + '.glb'), 'rb').read() for n in (name, name + '_far'))
        size = [Image.open(os.path.join(LIB, '贴图', '%s_%s' % (tex or name, e))).size for e in ('alb.jpg', 'nor.png', 'arm.jpg')]
        ok = same and mat == mat2 == (tex or name) and len(set(size)) == 1 and max(size[0]) <= 1024 and c[:, 3].min() < 0.95 and len(g) < 0.5 * len(f)
        bad += not ok
        z = np.ptp(v, axis=0)
        print('| %s | %s | %s | %.1f × %.1f × %.1f | %d / %d | %.1f | %g |' % (name, what, where, z[0], v[:, 1].max() if v[:, 1].min() > -0.5 else z[1], z[2], len(f), len(g), over, sway) + ('' if ok else '　← 不对：%s' % ((same, mat, mat2, size, float(c[:, 3].min()), len(f), len(g)),)))
    print('%d 件，%d 件不对' % (len(want), bad))
