"""把开局小镇那一屏拆成一层层的数，存在 FIGHT_WORK/镇/，画的时候从那里取。
用法：layers.py          每个像素是哪一块、朝哪边、在哪儿、多深浅、顺着哪个方向；天光照到多少；亮着的那一盏灯照到多少。一分钟上下"""
import os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import cam
sys.path[1:1] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'street'), os.path.join(HERE, '..', '..', 'underground', 'style'), os.path.join(HERE, '..', '..', 'underground')]
import cast
from stage import parts, worn
WORK = cam.WORK; OUT = f'{WORK}/镇'; SOFT = ('moss', 'skin', 'npc', 'hemp', 'indigo', 'white', 'straw', 'paper', 'glow')
LAMP = np.float32([22.675, -1.60, 3.57])          # 只亮这一盏：廊桥右头，人前头


def without(P, at, r=.34):
    """把 at 那盏灯笼拿走（只在算光的时候用，不然灯笼壳自己把光全挡住）。"""
    Q = {}
    for n, (V, F, c) in P.items(): k = np.linalg.norm(V[F].mean(1) - at, axis=1) > r; Q[n] = (V, F[k], c) if k.any() else None
    return {n: q for n, q in Q.items() if q is not None}


if __name__ == '__main__':
    t = time.time(); say = lambda *a: print(round(time.time() - t, 1), *a, flush=True); os.makedirs(OUT, exist_ok=True); P = worn(parts(('前', '地', '罩'))); cast.load(P, SOFT); cast.scene(); say('收好', len(cast.G['T']), '面')
    A = cast.shape(); np.savez(f'{OUT}/镇.npz', **A); say('打完光线', A['有'].mean().round(3)); L = cast.shape(step=2.0); sky = cast.glow(L, '天', 28, 6.0); say('天光'); cast.load(without(P, LAMP), SOFT); cast.scene(); lamp = cast.glow(L, '火', 24, LAMP, .05); np.savez(f'{OUT}/光.npz', 天=sky, 灯=lamp, 块=L['块']); say('灯照到多少')
