"""出图前后的两样自检（docs/08 第 7.4 节里能量的那几条）。
check.py                    查形状：打斗范围里有没有东西、有没有挡住人，数三角面
check.py 图.png [另一张...]    查画面：各处多亮、大于 8.8 的占多少、花不花、人走到哪一段背后太暗。概念图也一起量，两边比"""
import pickle, sys, numpy as np
import plan as p
BOX = (9.0, .9, 8.0)                                                                                   # 打斗范围：X 左右各多宽、Y 前后各多宽、多高（米）
AREAS = {'近侧廊': (20, 240, 60, 330), '二侧廊': (195, 330, 215, 420), '近柱亮面': (150, 200, 180, 300), '近柱暗面': (75, 260, 100, 380), '拱底': (95, 80, 130, 160), '高窗': (300, 60, 315, 140), '转角': (360, 120, 400, 300), '蜡烛塔': (420, 300, 500, 480), '门板': (550, 260, 600, 380), '银饰': (560, 440, 610, 490), '圆孔': (645, 170, 700, 230),
         '长缝': (640, 380, 700, 480), '台阶': (560, 560, 640, 660), '台阶正中': (655, 560, 690, 660), '小烛': (230, 590, 255, 650), '墙脚大烛': (70, 560, 110, 650), '地': (100, 700, 560, 760), '地正中': (620, 700, 720, 760)}    # 主镜头 1344×768 上的像素
CELL = 16                                                                                              # 一格多少像素；格里明度起伏小于 0.35 算安静


def shape():
    import tone
    P = pickle.load(open(tone.OUT, 'rb')); hit = tri = 0
    for n, q in P.items():
        for m, x in q.meshes:
            V0, Q, T, _ = m.arrays(); at = q.at or [None]; tri += (len(Q) * 2 + len(T)) * len(at)
            if x in tone.BLOCK or x == '冰地' or not m.n: continue
            for a in at:
                V = tone.world(V0, a); b = (abs(V[:, 0]) < BOX[0]) & (abs(V[:, 1]) < BOX[1]) & (V[:, 2] > .03) & (V[:, 2] < BOX[2])
                if b.any(): hit += 1; print('打斗范围里有东西：', n, x, V[b].min(0).round(2), '到', V[b].max(0).round(2))
    S = tone.rays(P); X, Z = np.meshgrid(np.linspace(-9.2, 9.2, 93), np.linspace(.1, 2.6, 12)); T = np.stack([X, 0 * X, Z], -1).reshape(-1, 3); D = T - p.CAM; d = np.linalg.norm(D, axis=1); t = S.run(np.broadcast_to(p.CAM, T.shape).astype(np.float32).copy(), (D / d[:, None]).astype(np.float32).copy(), query='DISTANCE')      # 从镜头往人站的地方打射线
    print('打斗范围里的件数', hit, ' 挡住人的点', int((t < d - .05).sum()), '/', len(T), ' 三角面', round(tri / 1e4), '万')


def lightness(path):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB').resize((p.W, p.H), Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10


def noise(a): h, w = (s // CELL * CELL for s in a.shape); return a[:h, :w].reshape(h // CELL, CELL, w // CELL, CELL).std((1, 3))


def picture(path):
    a = lightness(path); e = noise(a); Y, X = np.mgrid[0:p.H, 0:p.W]; K = (np.hypot(X - 672, Y - 198) < 57) | ((Y > 198) & (Y < 512) & (abs(X - 672) < np.interp(Y, [243, 400, 511], [20, 43, 61]))); hot = a > 8.8; print(path, '\n  明度中位', round(float(np.median(a)), 1), ' 大于 8.8 的占', round(float(hot.mean() * 100), 1), '%，其中钥匙孔', round(float((hot & K).mean() * 100), 1), '%  比 0.5 还黑的占', round(float((a < .5).mean() * 100), 1), '%  安静的格子占', round(float((e < .35).mean() * 100)), '%')
    for n, (x0, y0, x1, y1) in AREAS.items(): c = a[y0:y1, x0:x1]; print('  ', n, '暗/中/亮', *np.percentile(c, [10, 50, 90]).round(1), ' 花', round(float(np.median(noise(c))) if min(c.shape) >= CELL else 0, 2))
    row = [round(float(np.median(a[596:722, int(u) - 20:int(u) + 20])), 1) for u in p.px(np.c_[np.linspace(-8.5, 8.5, 18), np.zeros(18), np.zeros(18)])[:, 0]]; print('   人从左走到右，背后多亮：', *row, ' 最暗', min(row))


if __name__ == '__main__': [picture(q) for q in sys.argv[1:]] if len(sys.argv) > 1 else shape()
