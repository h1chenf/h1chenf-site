"""出图前后的两样自检（docs/08 第 7.4 节里能量的那几条）。
check.py                    查形状：打斗范围里有没有东西、有没有沉到地板下、有没有挡住人，数三角面
check.py 漏                 站在殿里往四面八方看，有没有没堵上的洞
check.py 图.png [另一张...]    查画面：明度、大于 8.8 的占多少、花不花。概念图也一起量，两边比"""
import sys, numpy as np
import plan as p
BOX = (9.0, .9, 8.0)                                                                                   # 打斗范围：X 左右各多宽、Y 前后各多宽、多高（米）
AREAS = {'近左柱': (20, 60, 150, 300), '近左窗': (60, 60, 200, 330), '二左柱': (200, 120, 300, 420), '左边亮雾': (300, 180, 430, 470), '右边亮雾': (915, 180, 1045, 470), '近右柱': (1200, 60, 1330, 300), '穹顶左': (440, 60, 600, 200), '穹顶右': (745, 60, 905, 200),
         '琴管': (590, 190, 760, 330), '蜡檐': (470, 350, 880, 420), '琴侧的蜡': (400, 430, 500, 590), '门洞': (560, 520, 780, 600), '人身后': (300, 590, 1060, 715), '地': (300, 660, 1060, 760)}    # 主镜头 1344×768 上的像素
CELL = 16                                                                                              # 一格多少像素；格里明度起伏小于 0.35 算安静


def shape():
    import bake, scene
    P = bake.refine(scene.everything()); clear = ('光柱', '丝', '火'); hit = 0; low = {}; tri = 0
    for n, (L, at) in P.items():
        for m, x in L:
            V0, Q, T, _ = m.arrays(); tri += (len(Q) * 2 + len(T)) * len(at)
            if x == '光柱': continue
            for a in at:
                V = bake.world(V0, a); q = (abs(V[:, 0]) < BOX[0]) & (abs(V[:, 1]) < BOX[1]) & (V[:, 2] > .03) & (V[:, 2] < BOX[2]); s = V[(abs(V[:, 0]) < 20) & (V[:, 1] > -6) & (V[:, 1] < 9) & (V[:, 2] < -.12), 2]
                if q.any(): hit += 1; print('打斗范围里有东西：', n, x, V[q].min(0).round(2), '到', V[q].max(0).round(2))
                if len(s) and x != '缝': low[f'{n} {x}'] = round(float(s.min()), 2)
    S = bake.scene({n: ([(m, x) for m, x in L if x not in clear], at) for n, (L, at) in P.items()}); X, Z = np.meshgrid(np.linspace(-9.2, 9.2, 93), np.linspace(.1, 2.6, 12)); T = np.stack([X, 0 * X, Z], -1).reshape(-1, 3); D = T - p.CAM; d = np.linalg.norm(D, axis=1)
    t = S.run(np.broadcast_to(p.CAM, T.shape).astype(np.float32).copy(), (D / d[:, None]).astype(np.float32).copy(), query='DISTANCE')                 # 从镜头往人站的地方打射线
    print('打斗范围里的件数', hit, ' 沉到地板下的', low or '没有', ' 挡住人的点', int((t < d - .05).sum()), '/', len(T), ' 三角面', round(tri / 1e4), '万')


def holes(n=60000):
    """站在殿里往四面八方看，有没有哪里没堵上、漏出外头的黑。镜头背后那一面本来就是敞开的，不算。"""
    import bake, scene
    P = bake.refine(scene.everything()); S = bake.scene({n_: ([(m, x) for m, x in L if x not in ('光柱', '丝', '火') and (n_, x) != ('圆孔', '窗光')], at) for n_, (L, at) in P.items()}); D = bake.shade.sphere(n).astype(np.float32); lo, hi, front = np.array([-22., -60., -1.]), np.array([22., 46., 43.]), p.STRAIGHT[-1] + 2.5; out = []
    for e in ((0, 0, 1.6), (0, -8, 20), (-12, 5, 3), (12, 5, 3), (0, 8, 32), (-9, 12, 24), (9, 12, 24), (0, 9, 3), (-14, 17, 4), (14, 17, 4)):
        O = np.broadcast_to(np.float32(e), D.shape).copy(); miss = D[S.run(O, D.copy(), query='DISTANCE') > 1e3].astype(float)
        if len(miss): up = np.where(miss[:, 2] > .01, (p.ZRING - e[2]) / np.maximum(miss[:, 2], .01), 1e9); miss = miss[np.hypot(e[0] + miss[:, 0] * up, e[1] + miss[:, 1] * up - p.YC) > p.RRING + .15]                # 从圆孔里看见天光是应该的
        if len(miss): t = np.min(np.where(miss > 0, (hi - e) / np.where(miss > 0, miss, 1), np.where(miss < 0, (lo - e) / np.where(miss < 0, miss, -1), 1e9)), 1); X = np.array(e) + miss * t[:, None]; X = X[X[:, 1] > front]; out += [(e, tuple(q.round(0).astype(int).tolist())) for q in X]
    seen = {}
    for e, q in out: seen.setdefault(e, []).append(q)
    print('漏的方向', len(out), '/', n * 10); [print('  站在', e, '看出去漏在', len(q), '处，比如', q[:4]) for e, q in seen.items()]


def lightness(path):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB').resize((p.W, p.H), Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10


def noise(a): h, w = (s // CELL * CELL for s in a.shape); return a[:h, :w].reshape(h // CELL, CELL, w // CELL, CELL).std((1, 3))


def picture(path):
    a = lightness(path); e = noise(a); print(path, '\n  明度中位', round(float(np.median(a)), 1), ' 大于 8.8 的占', round(float((a > 8.8).mean() * 100), 1), '%  安静的格子占', round(float((e < .35).mean() * 100)), '%')
    for n, (x0, y0, x1, y1) in AREAS.items(): c = a[y0:y1, x0:x1]; print('  ', n, '暗/中/亮', *np.percentile(c, [10, 50, 90]).round(1), ' 花', round(float(np.median(noise(c))), 2))


if __name__ == '__main__': holes() if sys.argv[1:] == ['漏'] else [picture(q) for q in sys.argv[1:]] if len(sys.argv) > 1 else shape()
