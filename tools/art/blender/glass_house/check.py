"""查错。改完网格、出大图之前跑一遍。
用法：check.py                    查四样：打斗范围里有没有东西挡、有没有悬空的碎块、屋外的树有没有戳进屋里、有没有里外朝反的面（约一分半钟）
      check.py 图 某.png          量主镜头的成图：明暗、过亮的占多少、饱和度、主角背后每米一段多亮
      check.py 像素 x,y ...       主镜头里这个像素是哪一件（按 1344×768 数），一路往里报四层"""
import collections, math, sys, numpy as np
import plan as p, tone
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
EYE = np.array([0, -p.D, p.HC], float)


def rays(skip=lambda n, q, x: False):
    """整间摆进射线场景。返回 (场景, 每个编号对应的 (件, 材质, 第几份))。"""
    S, name = rs.EmbreeScene(), []
    for n, q in tone.load().items():
        for m, x in q.meshes:
            if not m.V or skip(n, q, x): continue
            V, F = tone.tris(m)
            for i, T in enumerate(q.at or [None]): TriangleMesh(S, tone.world(V, T).astype(np.float32), F); name.append((n, x, i))
    return S, name


def first(S, O, D): r = S.run(np.asarray(O, np.float32), np.asarray(D, np.float32), output=1); return r['geomID'], r['tfar']


def blocked():
    """从镜头往打斗范围里每 10 厘米一点打一条线，中途碰到东西就是挡着人。"""
    S, name = rays(lambda n, q, x: q.group == '地面' or n == '光柱'); X, Z = np.meshgrid(np.arange(-p.FIGHT, p.FIGHT + .05, .1), np.arange(.03, 7, .1)); P = np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1); g, t = first(S, np.broadcast_to(EYE, P.shape).copy(), P - EYE); bad = (g >= 0) & (t < 1)
    print(f'挡人：{bad.sum()} / {len(P)} 点', *[f'{n} X {P[bad][:, 0].min():.1f} 到 {P[bad][:, 0].max():.1f}、最高 {P[bad][:, 2].max():.2f} 米' for n in [sorted({name[i][0] for i in g[bad]})] if n])


def winding(t):
    """一堆三角（顶点已经减去要查的那个点）把这个点裹了几圈：在里头是 1，在外头是 0。"""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]; la, lb, lc = (np.linalg.norm(q, axis=1) for q in (a, b, c)); dot = lambda p, q: np.einsum('ij,ij->i', p, q); return np.arctan2(dot(a, np.cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb).sum() / math.tau


def floating(reach=.05, k=26):
    """每一小块的点往四面八方打 5 厘米的短线，碰不到别的面就算悬空；整块埋在别的件肚子里的不算。同一件摆很多份的只查前三份。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    S = rs.EmbreeScene(); lab, items, mesh, base, g = [], [], [], 0, np.random.default_rng(0); some = lambda W, s: W[s] if len(s) <= 90 else W[np.r_[g.choice(s, 84, replace=False), s[W[s].argmin(0)], s[W[s].argmax(0)]]]      # 抽 84 个点，再加上六个方向最靠外的
    for n, q in tone.load().items():
        if q.group == '墙外' or n == '光柱': continue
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


def poking():
    """屋外的树有没有枝子伸进玻璃墙或穹顶里头。"""
    bad = []
    for n, q in tone.load().items():
        if not n.startswith(('外树', '塔树')): continue
        for i, T in enumerate(q.at): V = tone.world(q.meshes[0][0].arrays()[0], T); r = np.hypot(*(V[:, :2] - p.C[:2]).T); bad += [f'{n} 第 {i + 1} 棵'] if np.any((r < p.RG) & (V[:, 2] < np.where(r < p.R, p.dome(r), p.ZR))) else []
    print('戳进屋里的树：', *(bad or ['没有']))


def flipped(k=8):
    """有没有里外朝反的面。每一小块抽几个面，面前头那一点该在外头，后头那一点该在里头。朝反了，缝里的深浅会从肚子里往外算，整块发灰；放进游戏里会看穿过去。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = np.random.default_rng(1); bad = []
    for n, q in tone.load().items():
        for m, x in q.meshes:
            if x in tone.BLOCK or not m.V: continue
            V, F = tone.tris(m); W = V[F].astype(float); l = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V),) * 2), directed=False)[1][F[:, 0]]; o = np.argsort(l, kind='stable'); seen = {}
            for ix in np.split(o, np.flatnonzero(np.diff(l[o])) + 1):
                X = W[ix]; size = np.ptp(X.reshape(-1, 3), axis=0); s = (len(ix), *np.round(np.sort(size), 2))                       # 一样大的几块只查一块
                if s not in seen:
                    u = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); a = np.linalg.norm(u, axis=1); ok = np.flatnonzero(a > 1e-10)
                    if len(ok) < 4: continue
                    i = g.choice(ok, k, p=a[ok] / a[ok].sum()); C = X[i].mean(1); H = u[i] / a[i][:, None] * 2e-4; around = lambda T: np.median([winding(T - c - h) + winding(T - c + h) for c, h in zip(C, H)]); seen[s] = around(X) < -.25 and around(W) < -.25      # 蜡里头的气泡本来就朝里，拿整件再算一遍，不算错
                if seen[s]: bad.append((n, x, len(ix), X.reshape(-1, 3).mean(0), size))
    print('里外朝反的面：', '没有' if not bad else '')
    for n in dict.fromkeys(b[0] for b in bad): L = sorted((b for b in bad if b[0] == n), key=lambda b: -b[2]); print('  ', n, len(L), '块', *[f'{x} {f} 个面 在 ' + ' '.join(f'{v:.1f}' for v in c) + ' 大小 ' + '×'.join(f'{v:.2f}' for v in d) for _, x, f, c, d in L[:3]])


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
    elif sys.argv[1:2] == ['像素']: SCENE = rays(lambda n, q, x: q.group in ('玻璃', '光柱')); [pixel(*map(float, a.split(','))) for a in sys.argv[2:]]
    else:
        import multiprocessing as mp
        w = mp.get_context('fork').Process(target=flipped); w.start(); blocked(); floating(); poking(); w.join()                      # 两边一起查，省一半时间
