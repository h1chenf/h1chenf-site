"""拿光线一根根去碰模型，把画面拆成一层层的数：每个像素是哪一块、哪样东西、朝哪边、在哪儿、顺着哪个方向，再算天光和火星的光照到多少。
不用渲染器，一张 4K 十来秒。parts：名字 → (点, 三角, 属性)，和街那边一样。"""
import os, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cam
G = {}


def load(parts, soft=()):
    """并成一堆三角，顺手算好每个点的朝向（soft 里的料是圆滑的，别的是一面一面的）、每一块的长轴。"""
    from light import pieces
    from build import lengthwise          # 街那边的
    V, T, A = [], [], []; n = base = 0; names = list(parts)
    for i, m in enumerate(names):
        v, f, c = parts[m][:3]; v = np.asarray(v, np.float32); f = np.asarray(f, np.int64); k, p = pieces(v, f); t, u = lengthwise(np.asarray(v, float), p, k); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); N = np.zeros_like(v); [np.add.at(N, f[:, q], fn) for q in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); V.append(v); T.append(f + n); A.append((np.full(len(f), i, np.int16), (p[f[:, 0]] + base).astype(np.int32), np.full(len(f), m.split('_')[0] in soft), N.astype(np.float32), c[:, 0].astype(np.float32), t, u)); n += len(v); base += k
    cat = lambda j: np.concatenate([a[j] for a in A]); G.update(V=np.concatenate(V), T=np.concatenate(T), kind=cat(0), piece=cat(1), soft=cat(2), N=cat(3), tone=cat(4), long=cat(5), uv=cat(6), names=names); fn = np.cross(G['V'][G['T'][:, 1]] - G['V'][G['T'][:, 0]], G['V'][G['T'][:, 2]] - G['V'][G['T'][:, 0]]); G['fn'] = (fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)).astype(np.float32); G.pop('scene', None); return names
def scene():
    if 'scene' not in G:
        from embreex import rtcore_scene, mesh_construction
        s = rtcore_scene.EmbreeScene(); mesh_construction.TriangleMesh(s, G['V'].astype(np.float32), G['T'].astype(np.int32)); G['scene'] = s
    return G['scene']


def _rows(a):
    y0, y1, x0, x1, step = a; X, Y = np.meshgrid(np.arange(x0, x1, step, dtype=np.float32) + step / 2, np.arange(y0, y1, step, dtype=np.float32) + step / 2); D = cam.rays(X, Y).reshape(-1, 3); O = np.broadcast_to(cam.EYE.astype(np.float32), D.shape).copy(); r = scene().run(O, D, output=True); t = r['primID']; hit = t >= 0; q = np.maximum(t, 0); f = G['T'][q]; u, v = r['u'][:, None], r['v'][:, None]; b = lambda A: (A[f[:, 0]] * (1 - u - v) + A[f[:, 1]] * u + A[f[:, 2]] * v) if A.ndim > 1 else (A[f[:, 0]] * (1 - u - v)[:, 0] + A[f[:, 1]] * u[:, 0] + A[f[:, 2]] * v[:, 0]); n = np.where(G['soft'][q][:, None], b(G['N']), G['fn'][q]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); n = np.where(((n * D).sum(1) > 0)[:, None], -n, n); s = X.shape
    return hit.reshape(s), np.where(hit, G['kind'][q], 255).astype(np.uint8).reshape(s), np.where(hit, G['piece'][q] + 1, 0).astype(np.int32).reshape(s), n.astype(np.float32).reshape(*s, 3), (O + D * r['tfar'][:, None]).astype(np.float32).reshape(*s, 3) * hit.reshape(*s, 1), b(G['tone']).astype(np.float32).reshape(s), G['long'][f[:, 0]].astype(np.float32).reshape(*s, 3), b(G['uv']).astype(np.float32).reshape(*s, 2)


def shape(box=(0, 0, cam.W, cam.H), step=1.0):
    """box：只看画面上这一块；step：隔几个像素看一下，.5 就是两倍密。"""
    x0, y0, x1, y1 = box; k = np.linspace(y0, y1, 17); k = np.round(k / step / 2) * step * 2; jobs = [(a, b, x0, x1, step) for a, b in zip(k, k[1:]) if b > a]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(_rows, jobs))
    return dict(zip(('有', '样', '块', '朝', '在', '深浅', '顺', '量'), (np.concatenate(q) for q in zip(*R))), 名=list(G['names']))


def _sky(a):
    """这一片每个点抬头能看见多少天：上头和画里头那边亮，脚底下、镜头这边暗。"""
    P, N, seed, n, tall = a; g = np.random.default_rng(seed); out = np.zeros(len(P), np.float32); t = np.where(np.abs(N[:, 2:3]) < .9, np.float32([[0, 0, 1]]), np.float32([[1, 0, 0]])); X = np.cross(t, N); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(N, X); o = P + N * .004
    for i in range(n): u, v = (i + g.random(len(P))) / n, g.random(len(P)); r = np.sqrt(u)[:, None]; w = (2 * np.pi * v)[:, None]; D = (X * r * np.cos(w) + Y * r * np.sin(w) + N * np.sqrt(1 - u)[:, None]).astype(np.float32); far = scene().run(o.astype(np.float32), D, np.full(len(P), tall, np.float32)) < 0; out += far * np.clip(.18 + .55 * D[:, 2] + .55 * D[:, 1], 0, None)
    return out / n
def _spark(a):
    """火星那一团的光：从一小团里各处照过来，边是软的。"""
    P, N, seed, n, at, r = a; g = np.random.default_rng(seed); out = np.zeros(len(P), np.float32)
    for i in range(n): q = at + g.normal(0, r, (len(P), 3)); D = q - P; d = np.linalg.norm(D, axis=1); D = (D / d[:, None]).astype(np.float32); c = np.clip((D * N).sum(1), 0, 1); k = c > 0; o = (P + N * .006).astype(np.float32); hit = np.full(len(P), -1); hit[k] = scene().run(o[k], D[k], (d[k] - .02).astype(np.float32)); out += np.where(hit < 0, c, 0)
    return out / n
def glow(L, how, n, *more):
    """L：shape() 的结果；how：'天' 或 '火'。返回每个像素照到多少。"""
    m = L['有']; P, N = L['在'][m], L['朝'][m]; k = np.array_split(np.arange(len(P)), 24); f = _sky if how == '天' else _spark; out = np.zeros(m.shape, np.float32)
    with ProcessPoolExecutor(4) as ex: out[m] = np.concatenate(list(ex.map(f, [(P[i], N[i], j, n, *more) for j, i in enumerate(k)])))
    return out
