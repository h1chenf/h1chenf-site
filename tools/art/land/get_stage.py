"""收裁缝戏台：重打光那一版戏台现有的件（塔、后厅、黑幕、八音盒、裁衣台，真布那一版的两幅白幕、十四条裙子，都是停着的样子），一点不改。
件是 fight/tailor/stage.py 收好的（先照 fight/README.md「裁缝戏台」一节跑到 stage.py），这里只补一张台面、记下那盏小油灯，换成这边的格式。
用法：FIGHT_WORK=<stage.py 存东西的地方> get_stage.py          存 LAND_WORK/台/件.pkl：{名: (点, 三角, 深浅)}，名是“料_东西”；灯.json"""
import json, os, pickle, numpy as np
SRC = os.path.expanduser(os.environ.get('FIGHT_WORK', '~/work/fight')) + '/台/件.pkl'; WORK = os.path.expanduser(os.environ.get('LAND_WORK', '~/work/land')); OUT = f'{WORK}/台'
EDGE = -2.645          # 台口的前沿，离打架那条线多远（fight/tailor/layers.py 的数）
WICK = (-6.28, -4.12, .20)          # 小油灯的火苗（tailor_stage/room.py 的数）


def floor():
    """台面：一张平的，从台口一直铺到后厅尽头。"""
    x, y = np.meshgrid(np.linspace(-13, 13, 27), np.r_[EDGE, np.linspace(-2.4, 46.6, 50)]); V = np.stack([x, y, 0 * x], -1).reshape(-1, 3); r, c = x.shape; i = np.arange(r * c).reshape(r, c); a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); return V, np.r_[np.c_[a, b, d], np.c_[b, e, d]], np.ones(len(V))


if __name__ == '__main__':
    P = {n: (np.asarray(q[0], np.float32), np.asarray(q[1], np.int64), np.asarray(q[2], np.float32).reshape(len(q[0]), -1)[:, :1]) for n, q in pickle.load(open(SRC, 'rb')).items()}; V, F, C = floor(); P['地_面'] = (V.astype(np.float32), F.astype(np.int64), C.astype(np.float32)[:, None])
    os.makedirs(OUT, exist_ok=True); pickle.dump(P, open(f'{OUT}/件.pkl', 'wb')); json.dump([dict(at=list(WICK), watts=40, kind='油灯', row='台')], open(f'{OUT}/灯.json', 'w'), ensure_ascii=False); print(len(P), '件', sum(len(q[1]) for q in P.values()), '个三角')
