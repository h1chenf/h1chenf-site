"""出图前后的自检（docs/08 第 7.4 节里能量的那几条）。
check.py                     查形状：有没有悬空的碎块、里外朝反的面、挡住人的东西，数三角面
check.py 路                   顺着路走一遍：脚下有没有地、身子会不会撞上东西
check.py 人 帧的目录 [每帧几米]    人一路上和身后差几格明暗（docs/08 要两格以上），亮过 8.8 的占多少。帧是试看工程 --film 录的
check.py 图.png [另一张...]     查画面：照概念图分块比红绿蓝、比明暗，亮过 8.8 的占多少"""
import sys, numpy as np
import plan as p, kit as k
# 主镜头 1344×768 上的像素：左、上、右、下
AREAS = {'墙_近': (100, 60, 330, 330), '墙_中': (400, 60, 640, 330), '墙_远': (660, 60, 860, 300), '蜡_左堆': (0, 440, 150, 560), '蜡_二堆': (170, 485, 360, 600), '蜡塔': (225, 190, 300, 440), '尖堆': (470, 430, 640, 560), '台阶': (10, 575, 200, 635), '地_近': (200, 640, 640, 760), '地_远': (380, 575, 600, 620), '栏_近': (820, 670, 960, 760), '栏_中': (700, 575, 790, 660),
         '楼梯': (640, 480, 800, 560), '露台底': (820, 400, 920, 500), '墩蜡': (780, 540, 890, 650), '圆台底': (980, 325, 1150, 360), '下线': (1010, 420, 1100, 650), '上线': (970, 100, 1110, 290), '天_右上': (1180, 0, 1344, 120), '天_右中': (1190, 300, 1344, 500), '云海': (1150, 600, 1344, 760), '雾': (905, 520, 985, 640)}


def load(f, w=1344):
    from PIL import Image
    im = Image.open(f).convert('RGB'); return np.asarray(im if im.width == w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS), float)
def lum(X): return (X @ [.2126, .7152, .0722]) / 25.5


def table(files):
    I = [load(f'{k.WORK}/ref.png')] + [load(f) for f in files]; print('            ' + ''.join(f'{n:^38}' for n in ['概念图', *files])); num = lambda X: '%3d %3d %3d' % tuple(np.median(X.reshape(-1, 3), 0)) + '  %3d/%3d/%3d' % tuple(25.5 * np.percentile(lum(X), (8, 50, 92)))
    for n, (a, b, c, d) in AREAS.items(): print(f'{n:<8}\t' + '    '.join(num(X[b:d, a:c]) for X in I))
    print('全图\t\t' + '    '.join('/'.join('%3d' % (25.5 * q) for q in np.percentile(lum(X), (5, 25, 50, 75, 95))) + '  >8.8 占 %4.1f%%' % (100 * (lum(X) > 8.8).mean()) for X in I))


def shape():
    """悬空的碎块、里外朝反的面（用钥匙孔巨门的查法），再数一数各件多少三角面。三样一起跑，约一分钟。"""
    import importlib.util, multiprocessing as mp, os, pickle, scene, tone
    q = importlib.util.spec_from_file_location('gate_check', os.path.join(p.HERE, '..', 'keyhole_gate', 'check.py')); g = importlib.util.module_from_spec(q); q.loader.exec_module(g)
    def count():
        T = {}
        for n, a in pickle.load(open(tone.OUT, 'rb')).items(): T[n.split('_')[0]] = T.get(n.split('_')[0], 0) + sum((2 * len(m.arrays()[1]) + len(m.arrays()[2])) * len(a.at or [0]) for m, _ in a.meshes)
        print('三角面', round(sum(T.values()) / 1e4, 1), '万：', ' '.join(f'{n} {v / 1e4:.1f}' for n, v in sorted(T.items(), key=lambda a: -a[1])), flush=True)
    L = [mp.get_context('fork').Process(target=f) for f in (count, g.floating, g.flipped)]; [w.start() for w in L]; [w.join() for w in L]


def world():
    """(能打射线的整个场景, 每一块是哪件的什么料子)。"""
    import pickle, scene, tone
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    P = pickle.load(open(tone.OUT, 'rb')); S = rs.EmbreeScene(); N = []
    for n, q in P.items():
        for m, x in q.meshes:
            if x in tone.AIR or not m.n: continue
            V, F = tone.tris(m); [(TriangleMesh(S, tone.world(V, T).astype(np.float32), F), N.append((n, x))) for T in (q.at or [None])]
    return S, N


def path(r=.36, tall=1.85):
    """顺着路走一遍：脚下有没有地，身子会不会撞上东西（主角肩宽算 0.72 米、高 1.85 米）。"""
    S, N = world()
    C, I = p.route(.2); f = lambda o, d: S.run(np.asarray(o, np.float32).copy(), np.asarray(d, np.float32).copy(), output=1); r0 = f(C + [0, 0, 1.0], np.tile([0, 0, -2.0], (len(C), 1))); drop = r0['tfar'] * 2 - 1.0; bad = (r0['geomID'] < 0) | (abs(drop) > .30); print('脚下没地或者高低差过三十厘米：', *([f'{p.ROUTE[i][0]} {c.round(1)} 差 {d:.2f}' for c, i, d in zip(C[bad], I[bad], drop[bad])][:8] or ['没有']))
    a = np.arange(16) * np.pi / 8; D = np.c_[np.cos(a), np.sin(a), 0 * a] * r; H = {}
    for h in np.arange(.35, tall, .25):
        O = np.repeat(C + [0, 0, h], 16, 0); O[:, 2] -= np.repeat(np.clip(drop, -.3, .3), 16); q = f(O, np.tile(D, (len(C), 1)))
        for j in np.flatnonzero((q['geomID'] >= 0) & (q['tfar'] < 1)): H.setdefault((p.ROUTE[I[j // 16]][0], *N[q['geomID'][j]]), []).append(' '.join(f'{v:.1f}' for v in C[j // 16]) + f' 高 {h:.1f}')
    print('会撞上的：', '没有' if not H else ''); [print('  ', *k_, len(v), '处，从', v[0], '到', v[-1]) for k_, v in sorted(H.items(), key=lambda a: -len(a[1]))[:20]]


def hero(d, step=.2933, ring=14):
    """人是全黑的，场地是白的：找出画面里那一团黑，量它外头一圈有多亮、乱不乱。"""
    import glob
    from scipy.ndimage import binary_dilation, binary_erosion, find_objects, label
    F = sorted(glob.glob(d + '/*.jpg')); R = []
    for i, f in enumerate(F):
        X = lum(load(f)); L, n = label(X < 1.7); hot = 100 * (X > 8.8).mean()
        if not n: R.append((i * step, 0, np.nan, np.nan, np.nan, hot)); continue
        c = np.bincount(L.ravel())[1:]; j = int(c.argmax()); s = find_objects(L)[j]; s = tuple(slice(max(q.start - ring - 2, 0), q.stop + ring + 2) for q in s); m = L[s] == j + 1; o = binary_dilation(m, iterations=ring) & ~binary_dilation(m, iterations=3); v = X[s]
        R.append((i * step, c[j], np.median(v[m]), np.median(v[o]), np.percentile(v[o], 10), hot))
    R = np.array(R); seen = R[:, 1] > 150; g = R[seen]; print(len(F), '帧，找到人的', int(seen.sum()), '帧；没找到的在', ' '.join(f'{a:.0f}' for a in R[~seen, 0]), '米')
    gap = g[:, 3] - g[:, 2]; print('人', np.median(g[:, 2]).round(1), '身后', np.median(g[:, 3]).round(1), '；差几格：中位', np.median(gap).round(1), '最少', gap.min().round(1), '在', g[gap.argmin(), 0].round(0), '米；身后最暗那一成比人亮', (g[:, 4] - g[:, 2]).min().round(1), '格起；亮过 8.8 的占', R[:, 5].min().round(1), '到', R[:, 5].max().round(1), '%，中位', np.median(R[:, 5]).round(1), '%')


if __name__ == '__main__': path() if sys.argv[1:] == ['路'] else hero(sys.argv[2], *map(float, sys.argv[3:])) if sys.argv[1:2] == ['人'] else table(sys.argv[1:]) if sys.argv[1:] else shape()
