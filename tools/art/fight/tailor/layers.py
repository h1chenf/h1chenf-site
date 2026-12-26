"""把裁缝戏台拆成一层层的数，存在 FIGHT_WORK/台/，画的时候从那里取。先跑 stage.py。
用法：layers.py          每个像素是哪一块、朝哪边、在布上哪儿、布的直丝在画面上朝哪边……，四周多空，大窗的光照到多少；半分钟上下"""
import os, pickle, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import cam
sys.path[1:1] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'street'), os.path.join(HERE, '..', '..', 'underground', 'style'), os.path.join(HERE, '..', '..', 'underground')]
import cast
WORK = cam.WORK; OUT = f'{WORK}/台'; SOFT = ('白', '黑', '体', '布', '盒', '铜', '玻', '线', '木', '石', '人', '她'); EDGE = -2.645          # 台口的前沿，离打架那条线多远


def floor():
    """台面：一张平的，从台口一直铺到后厅尽头。"""
    x, y = np.meshgrid(np.linspace(-13, 13, 27), np.r_[EDGE, np.linspace(-2.4, 46.6, 50)]); V = np.stack([x, y, 0 * x], -1).reshape(-1, 3); r, c = x.shape; i = np.arange(r * c).reshape(r, c); a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); return V, np.r_[np.c_[a, b, d], np.c_[b, e, d]], np.ones(len(V)), np.zeros((len(V), 2)), np.zeros(len(V))
def grain(V, F, uv):
    """布的直丝：顺着布往下走，在台上朝哪边。先一个三角一个三角算，再匀到点上。"""
    a, b = uv[F[:, 1]] - uv[F[:, 0]], uv[F[:, 2]] - uv[F[:, 0]]; p, q = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; d = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; d = np.where(np.abs(d) < 1e-12, 1e-12, d); t = (q * a[:, :1] - p * b[:, :1]) / d[:, None]; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); o = np.zeros_like(V); [np.add.at(o, F[:, i], t) for i in range(3)]; return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9)
def load(P):
    """收进 cast。布的“量”换成布上的位置（横着几米、从上往下几米），“顺”换成布的直丝；别的还是顺着长轴。"""
    names = cast.load({n: (q[0], q[1], q[2][:, None]) for n, q in P.items()}, SOFT); G = cast.G; k = np.r_[0, np.cumsum([len(P[n][0]) for n in names])]; G['uv'], G['long'] = G['uv'].copy(), G['long'].copy()
    for n, a, b in zip(names, k, k[1:]):
        if np.ptp(P[n][3]) > 0: G['uv'][a:b] = P[n][3]; G['long'][a:b] = grain(np.asarray(P[n][0], float), P[n][1], P[n][3])
    return names
def round_off(A, s=2.4):
    """衣裳下摆撕开的边在模型上是一格一格的小台阶，这里磨圆：每一条布的形状糊一下再收紧，多出来、少掉的像素照最近的抄。"""
    import cv2
    kind, hit = A['样'].astype(int), A['有']; names = [str(q) for q in A['名']]
    for i in [i for i, q in enumerate(names) if q.startswith('白_裙')]:
        m = hit & (kind == i)
        if not m.any(): continue
        y, x = np.nonzero(m); z = np.s_[max(y.min() - 12, 0):y.max() + 13, max(x.min() - 12, 0):x.max() + 13]; q = m[z]; new = cv2.GaussianBlur(q.astype(np.float32), (0, 0), s) > .46
        for src, ch in ((q, new & ~q), (~q, q & ~new)):
            _, lab = cv2.distanceTransformWithLabels((~src).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); at = np.zeros(lab.max() + 1, np.int64); at[lab[src]] = np.flatnonzero(src); f = at[lab[ch]]
            for k in ('有', '样', '块', '朝', '在', '深浅', '顺', '量'): a = A[k][z]; v = a.reshape(-1, *a.shape[2:])[f] if a.flags['C_CONTIGUOUS'] else a.copy().reshape(-1, *a.shape[2:])[f]; a[ch] = v
    return A
def _some(a):
    """一小把点：四周一米二以内有多空（0 全挡着，1 全敞着）；大窗的光照到多少（窗在尽头，软的影子也算在里头）。"""
    P, N, seed, n = a; g = np.random.default_rng(seed); S = cast.scene(); o = (P + N * .006).astype(np.float32); air, win = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32); t = np.where(np.abs(N[:, 2:3]) < .9, np.float32([[0, 0, 1]]), np.float32([[1, 0, 0]])); X = np.cross(t, N); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(N, X)
    for i in range(n):
        u, v = (i + g.random(len(P))) / n, 2 * np.pi * g.random(len(P)); r = np.sqrt(u)[:, None]; D = (X * r * np.cos(v)[:, None] + Y * r * np.sin(v)[:, None] + N * np.sqrt(1 - u)[:, None]).astype(np.float32); air += S.run(o, D, np.full(len(P), 1.2, np.float32)) < 0
        q = np.stack([g.uniform(-2.8, 2.8, len(P)), np.full(len(P), 46.0), g.uniform(2, 20, len(P))], 1) - P; d = np.linalg.norm(q, axis=1); q = (q / d[:, None]).astype(np.float32); c = np.clip((q * N).sum(1), 0, 1); k = c > 0; hit = np.full(len(P), 1); hit[k] = S.run(o[k], q[k], (d[k] - .1).astype(np.float32)); win += np.where(hit < 0, c, 0)
    return np.stack([air, win], 1) / n
def light(A, n=24):
    from concurrent.futures import ProcessPoolExecutor
    m = A['有']; P, N = A['在'][m], A['朝'][m]; k = np.array_split(np.arange(len(P)), 32); out = np.zeros((*m.shape, 2), np.float32)
    with ProcessPoolExecutor(4) as ex: out[m] = np.concatenate(list(ex.map(_some, [(P[i], N[i], j, n) for j, i in enumerate(k)])))
    return out


if __name__ == '__main__':
    t = time.time(); say = lambda *a: print(round(time.time() - t, 1), *a, flush=True); P = pickle.load(open(f'{OUT}/件.pkl', 'rb')); P['地_面'] = floor(); load(P); say('收好', len(cast.G['T']), '面'); cast.scene(); A = round_off(cast.shape()); np.savez(f'{OUT}/台.npz', **A); say('打完光线', A['有'].mean().round(3)); A = cast.shape(step=2.0); np.savez(f'{OUT}/光.npz', 光=light(A), 块=A['块']); say('四周挡掉多少，窗光照到多少')
