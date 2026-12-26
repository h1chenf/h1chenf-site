"""把这一格拆成一层层的数，存在 FIGHT_WORK/层/，画的时候从那里取。改了 room.py 就重跑。
用法：layers.py 房 [天]      房：亭子那间，每个像素是哪一块、朝哪边……；天：天光，一分钟上下
      layers.py 身            人和鹤，两倍密，只算他们待的那一块；火星的光照到房间和身上多少，也在这里。FIGHT_TICK 换一格就再跑一遍"""
import os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import room, cast, cam
WORK = cam.WORK; OUT = f'{WORK}/层'; SOFT = ('崖', '土', '人', '鹤', '脊')
CLASH = np.float32([-1.56, -.04, 1.42])          # 火星从哪儿迸出来：架住的那一点，在刀上
BOX = (1360, 940, 2460, 1560)          # 人和鹤待的那一块


def main(what):
    os.makedirs(OUT, exist_ok=True); t = time.time(); say = lambda *a: print(round(time.time() - t, 1), *a, flush=True); P = room.parts()
    if '房' in what: cast.load(P, SOFT); A = cast.shape(); np.savez(f'{OUT}/房.npz', **A); say('房', A['有'].mean().round(3))
    if '天' in what: cast.load(P, SOFT); A = cast.shape(step=2.0); np.save(f'{OUT}/天.npy', cast.glow(A, '天', 40, 60.0)); np.save(f'{OUT}/天_块.npy', A['块']); say('天')
    if '身' in what:
        cast.load(P, SOFT); A = cast.shape(step=2.0); np.save(f'{OUT}/火_房.npy', cast.glow(A, '火', 10, CLASH, .10)); np.save(f'{OUT}/火_块.npy', A['块']); say('火照在房里')
        B, R = room.bodies(); n0 = 0; names = cast.load(B, SOFT); cast.G['tone'][:] = 1; A = cast.shape(BOX, .5); say('身', A['有'].sum())
        # 没摆姿势时在哪：拿同一批光线再碰一次，换成原位来插
        rest = np.concatenate([R[n] for n in names]).astype(np.float32); keep = cast.G['V'], cast.G['N'], cast.G['uv'], cast.G['long']; X = np.zeros((len(rest), 2), np.float32); X[:] = rest[:, [0, 2]]; cast.scene(); cast.G['uv'] = X; q = cast.shape(BOX, .5); A['原'] = np.concatenate([q['量'], np.zeros_like(q['量'][..., :1])], -1); cast.G['uv'] = np.c_[rest[:, 1], rest[:, 1]].astype(np.float32); A['原'][..., 2] = cast.shape(BOX, .5)['量'][..., 0]; cast.G['uv'] = keep[2]
        A['火'] = cast.glow(A, '火', 8, CLASH, .08); np.savez(f'{OUT}/身_{cam.TICK}.npz', **A); say('火照在身上')


if __name__ == '__main__': main(sys.argv[1:])
