"""查错。改完网格、出大图之前跑一遍。
用法：check.py [挡 或 悬空]       查两样，也可以只查一样：沿着走的路有没有东西挡住人、台阶跳不跳得上去；有没有悬空的碎块
      check.py 图 某.png          量主镜头的成图：明暗、过亮的占多少、饱和度、主角背后每米一段多亮
      check.py 像素 x,y ...       主镜头里这个像素是哪一件（按 1344×768 数），一路往里报四层"""
import collections, math, sys, numpy as np
import plan as p, kit as k, tone, stage
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
EYE = np.array([0, -p.D, p.HC], float)


def rays(skip=lambda n, q, x: False, reel=False):
    """整间摆进射线场景；reel：桥中间那截已经被拽到她脸前。返回 (场景, 每个编号对应的 (件, 材质, 第几份))。"""
    S, name = rs.EmbreeScene(), []
    for n, q in tone.load().items():
        for m, x in q.meshes:
            if not m.V or skip(n, q, x): continue
            V, F = tone.tris(m)
            for i, T in enumerate(q.at or [None]): TriangleMesh(S, (tone.world(V, T) + (q.move if reel and getattr(q, 'move', None) is not None else 0)).astype(np.float32), F); name.append((n, x, i))
    return S, name


def first(S, O, D): r = S.run(np.asarray(O, np.float32), np.asarray(D, np.float32), output=1); return r['geomID'], r['tfar']


def ground(x):
    """走的那条线上，x 处脚下多高：(地面和布山的道, 桥面；没有桥的地方是 -1)。"""
    x = np.asarray(x, float); W = np.load(f'{k.WORK}/walk.npy'); on = (x < stage.CUTS['右'][0]) & (x > stage.CUTS['左'][1]); return np.interp(x, *W.T, left=0, right=0), np.where(on, stage.level(x), -1.)


def blocked():
    """照着打斗走一遍：在地上、布山上、桥上、她脸前各处停下来，从打斗镜头往这一屏里人和 BOSS 会站的地方打线（脚下往上两个单位，左右各一屏半宽），先碰到走道前头的东西就是挡着人。再从全景镜头看一遍地面。"""
    late = lambda n, q, x: q.group == '脸前' or n in ('光柱', '雾片'); S, name = rays(late); bad, all_ = collections.Counter(), 0
    def look(S, name, eye, P, front, where):
        nonlocal all_; g, t = first(S, np.broadcast_to(eye, P.shape).copy(), P - eye); i = (g >= 0) & (t < 1) & (eye[1] + (P[:, 1] - eye[1]) * t < front); all_ += len(P)
        for n, c in collections.Counter(name[j][0] for j in g[i]).items(): bad[where, n] += c
    for x, up in [(x, 0) for x in np.arange(-9, 7.3, .75)] + [(x, 1) for x in np.arange(-6, 7.1, .75)]:
        z = float(ground(x)[up]); X = np.arange(max(x - 2.95, -9.3), min(x + 2.95, 7.3), .1); G = ground(X); lo = np.where(up & (G[1] > 0), G[1], G[0]); X, h = np.meshgrid(X, np.arange(.10, 2.05, .1), indexing='ij'); Z = lo[:, None] + h; q = (Z < z + 2.1) & (Z > z - 1.2); look(S, name, p.eye(x, 0, z), np.stack([X[q], 0 * X[q], Z[q]], 1), -.5, '桥上' if up else '地上' if x < 2 else '布山')
    X, Z = np.meshgrid(np.arange(-9, 2, .1), np.arange(.05, .7, .1)); look(S, name, EYE, np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1), -.5, '全景')
    S, name = rays(lambda n, q, x: n in ('光柱', '雾片', '线_绷着', '线桥_中_吊线'), True); f = stage.FACE; X, Z = np.meshgrid(np.arange(f[0] - 3.3, f[0] + 3.3, .1), f[2] + np.arange(.1, 2.1, .1))
    for x in (-1.5, 0, 1.5): q = np.abs(X - f[0] - x) < 2.95; look(S, name, p.eye(f[0] + x, f[1], f[2]), np.stack([X[q], 0 * X[q] + f[1], Z[q]], 1), f[1] - .5, '脸前')
    print(f'挡人：{sum(bad.values())} / {all_} 点', *[f'{w}：{n} {c} 点' for (w, n), c in bad.most_common(12)], sep='\n   ')


def climb():
    """人走得上去吗：主角跳起来脚离地 .57，相邻两处落脚的地方差得比这多就过不去。"""
    x = np.arange(1.9, 7.2, .05); z = ground(x)[0]; up = np.array([z[min(i + 4, len(z) - 1)] - z[i] for i in range(len(z))]); i = up.argmax(); j = ground(np.array([6.95]))
    print(f'爬山：一步最多抬高 {up[i]:.2f}（在 X {x[i]:.1f}，能跳 .57）；山顶 {j[0][0]:.2f}，桥头 {j[1][0]:.2f}；桥面最陡 {np.abs(np.diff(stage.level(np.arange(-6.2, 7, .1))) / .1).max():.2f}')


def winding(t):
    """一堆三角（顶点已经减去要查的那个点）把这个点裹了几圈：在里头是 1，在外头是 0。"""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]; la, lb, lc = (np.linalg.norm(q, axis=1) for q in (a, b, c)); dot = lambda p, q: np.einsum('ij,ij->i', p, q); return np.arctan2(dot(a, np.cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb).sum() / math.tau


def floating(reach=.05, k=26):
    """每一小块的点往四面八方打 5 厘米的短线，碰不到别的面就算悬空；整块埋在别的件肚子里的不算。同一件摆很多份的只查前三份。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    S = rs.EmbreeScene(); lab, items, mesh, base, g = [], [], [], 0, np.random.default_rng(0); some = lambda W, s: W[s] if len(s) <= 90 else W[np.r_[g.choice(s, 84, replace=False), s[W[s].argmin(0)], s[W[s].argmax(0)]]]      # 抽 84 个点，再加上六个方向最靠外的
    for n, q in tone.load().items():
        if n in ('光柱', '雾片'): continue
        for m, _ in q.meshes:
            if not m.V: continue
            V, F = tone.tris(m); inv = np.unique(np.round(V / 2e-3).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); G = inv[F]; c, l = connected_components(coo_matrix((np.ones(2 * len(G)), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), shape=(inv.max() + 1,) * 2), directed=False); o = np.argsort(l[inv], kind='stable'); st = np.searchsorted(l[inv][o], np.arange(c + 1))
            for i, T in enumerate(q.at or [None]):
                W = tone.world(V, T).astype(np.float32); TriangleMesh(S, W, F); mesh.append((W, F)); lab.append(l[G[:, 0]] + base)
                if i < 3: items += [(n, base + j, some(W, s)) for j in range(c) for s in [o[st[j]:st[j + 1]]] if 4 <= len(s) <= 60000]
                base += c
    off = np.r_[0, np.cumsum([len(a) for a in lab])]; lab = np.concatenate(lab); P = np.vstack([w for _, _, w in items]); C = np.concatenate([np.full(len(w), j) for _, j, w in items]); hit = np.zeros(base, bool)
    a = np.arccos(1 - 2 * (np.arange(k) + .5) / k); b = np.pi * (1 + 5 ** .5) * np.arange(k)
    U = np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1).astype(np.float32)
    for d in U:
        O, left, live = P.copy(), np.ones(len(P), np.float32), ~hit[C]
        for _ in range(4):                                                                                                   # 先撞到自己的，从那里接着往外打
            ix = np.flatnonzero(live)
            if not len(ix): break
            r = S.run(O[ix], np.tile(d * reach, (len(ix), 1)).astype(np.float32), output=1); ok = (r['geomID'] >= 0) & (r['tfar'] < left[ix]); w = ix[ok]; t = r['tfar'][ok]; other = lab[off[r['geomID'][ok]] + r['primID'][ok]] != C[w]; hit[C[w[other]]] = True; w, t = w[~other], t[~other]; O[w] += d * reach * (t[:, None] + .01); left[w] -= t + .01; live[:] = False; live[w] = True; live &= (left > 0) & ~hit[C]
    def buried(w):                                                                                                           # 数当中那个点被别的网格裹了几圈（立体角加起来是不是一整圈）
        c = w.mean(0); return any(winding(W[F] - c) > .5 for W, F in mesh if len(F) and np.all(W.min(0) < c) and np.all(W.max(0) > c))
    bad = [(n, w) for n, j, w in items if not hit[j] and not buried(w)]; print('悬空：', '没有' if not bad else '')
    for n, c in collections.Counter(n for n, _ in bad).most_common(): print('  ', n, c, '块', *['在 ' + ' '.join(f'{x:.1f}' for x in w.mean(0)) + ' 大小 ' + '×'.join(f'{x:.2f}' for x in np.ptp(w, axis=0)) for q, w in bad if q == n][:3])


def picture(path):
    from PIL import Image
    im = Image.open(path).convert('RGB').resize((1344, 768), Image.LANCZOS); x = np.asarray(im).astype(np.float32); u = x / 255; Y = np.where(u <= .04045, u / 12.92, ((u + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); v = 10 * np.where(Y <= .0031308, Y * 12.92, 1.055 * Y ** (1 / 2.4) - .055); s = (x.max(-1) - x.min(-1)) / np.maximum(x.max(-1), 1)
    print(f'明度中位 {np.median(v):.2f}，亮过 8.8 的占 {100 * (v > 8.8).mean():.2f}%，饱和度 95% 的地方在 {100 * np.percentile(s, 95):.0f}% 以内')
    print('主角背后（X 米：中位 / 最暗的 5%）', *[f'{X}：{np.median(b):.1f}/{np.percentile(b, 5):.1f}' for X in range(-7, 8) for b in [v[674 - 126:674, int(672 + (X - .5) * 72):][:, :72]]], sep='  ')


def pixel(x, y):
    S, name = SCENE; o, d, out = EYE.copy(), p.world(x, y, 60.) - EYE, []
    for _ in range(4):
        g, t = first(S, o[None], d[None])
        if g[0] < 0 or t[0] > 4: break
        o = o + d * t[0]; out.append(f'{name[g[0]][0]}（{name[g[0]][1]}，第 {name[g[0]][2] + 1} 份）{np.round(o, 1).tolist()}'); o = o + d / np.linalg.norm(d) * .02
    print(f'{x:.0f},{y:.0f}', *(out or ['什么都没有']), sep='\n    ')


if __name__ == '__main__':
    if sys.argv[1:2] == ['图']: picture(sys.argv[2])
    elif sys.argv[1:2] == ['像素']: SCENE = rays(lambda n, q, x: n in ('光柱', '雾片')); [pixel(*map(float, a.split(','))) for a in sys.argv[2:]]
    elif sys.argv[1:2] == ['挡']: climb(); blocked()
    elif sys.argv[1:2] == ['悬空']: floating()
    else: climb(); blocked(); floating()
