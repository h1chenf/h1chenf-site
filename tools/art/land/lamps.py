"""每盏灯各自照到哪儿。layers.py 把所有的灯加成了一层，这里一盏一盏分开存，画的时候才能挑哪几盏点着、哪几盏灭掉。
算法和 layers.py 里灯那一段一样，只是不加在一起。先跑过 layers.py。
用法：lamps.py 村 20          出到 LAND_WORK/村/20/灯各.npz：号（灯.json 里第几盏）、光（几盏 × 1080 × 1920）；十来秒"""
import json, os, pickle, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import cam, layers          # noqa: E402  layers 会把 fight/cast.py 的路摆好
import cast          # noqa: E402


def _each(a):
    """一小把点：每盏灯各照到多少（挡住的不算，灯当成一小团，影子的边是软的）。"""
    P, N, seed, lamps = a; g = np.random.default_rng(seed); S = cast.scene(); o = (P + N * .012).astype(np.float32); out = np.zeros((len(P), len(lamps)), np.float32)
    for j, (at, watts) in enumerate(lamps):
        q0 = np.asarray(at, np.float32) - P; near = np.linalg.norm(q0, axis=1) < 3.2 * watts ** .5
        if not near.any(): continue
        for i in range(4):
            q = q0[near] + g.normal(0, .12, (int(near.sum()), 3)).astype(np.float32); d = np.linalg.norm(q, axis=1); D = (q / d[:, None]).astype(np.float32); c = np.clip((D * N[near]).sum(1), 0, 1) * .85 + .15; hit = S.run(o[near], D, (d - .05).astype(np.float32)); out[near, j] += np.where(hit < 0, c * watts / (d * d + .25), 0) / 4
    return out


if __name__ == '__main__':
    t = time.time(); say = lambda *a: print(round(time.time() - t, 1), *a, flush=True); where, shot = sys.argv[1:3]; K = layers.VILLAGE if where == '村' else layers.STAGE; OUT = f'{layers.WORK}/{where}/{shot}'; cam.again(f'{OUT}/镜头.json'); q = cam.SHOT
    P = pickle.load(open(f'{layers.WORK}/{where}/件.pkl', 'rb')); P = {n: (v[0], v[1], np.asarray(v[2], np.float32).reshape(len(v[0]), -1)[:, :1]) for n, v in P.items()}
    P['墨_人'] = layers.hero(q['x'], q['floor'], K['line']) if 'x' in q else layers.hero(float(shot), 0.0, K['line']); cast.load(P, layers.SOFT); cast.scene(); B = cast.shape(step=2.0); m = B['有']; pts, nor = B['在'][m], B['朝'][m]
    all_ = json.load(open(f'{layers.WORK}/{where}/灯.json')); xy = [cam.view(v['at']) / [2, 2, 1] for v in all_]; pick = [i for i, (x, y, d) in enumerate(xy) if -700 < x < m.shape[1] + 700 and -500 < y < m.shape[0] + 500]          # 离这一屏太远的不算
    lamps = [(all_[i]['at'], all_[i]['watts']) for i in pick]; k = np.array_split(np.arange(len(pts)), 48); out = np.zeros((*m.shape, len(lamps)), np.float32)
    with ProcessPoolExecutor(4) as ex: out[m] = np.concatenate(list(ex.map(_each, [(pts[i], nor[i], j, lamps) for j, i in enumerate(k)])))
    np.savez(f'{OUT}/灯各.npz', 号=np.array(pick), 光=np.moveaxis(out, -1, 0).astype(np.float16), 在=np.array([all_[i]['at'] for i in pick], np.float32)); say('存了', len(pick), '盏', [round(float(out[..., j].max()), 1) for j in range(len(pick))])
