"""出图前后的自检（docs/08 第 7.4 节里能量的那几条）。
check.py                    查形状：打斗范围里有没有东西、有没有挡住人，数三角面；有没有悬空的碎块、里外朝反的面（约一分钟）
check.py 图.png [另一张...]    查画面：各处多亮、大于 8.8 的占多少、花不花、人走到哪一段背后太暗。概念图也一起量，两边比"""
import pickle, sys, numpy as np
import plan as p
BOX = (p.WALK, .9, 8.0)                                                                                   # 打斗范围：X 左右各多宽、Y 前后各多宽、多高（米）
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
    S = tone.rays(P); X, Z = np.meshgrid(np.linspace(-p.WALK - .3, p.WALK + .3, 107), np.linspace(.1, 2.6, 12)); T = np.stack([X, 0 * X, Z], -1).reshape(-1, 3); back = total = 0
    for dx in (-p.PAN, 0, p.PAN):                                                                              # 镜头停在最左、正中、最右，各往人站的地方打一遍射线，只算画面里看得见的
        C = p.CAM + [dx, 0, 0]; q = T[np.abs(p.px(T - [dx, 0, 0])[:, 0] - p.W / 2) < p.W / 2]; D = q - C; d = np.linalg.norm(D, axis=1); t = S.run(np.broadcast_to(C, q.shape).astype(np.float32).copy(), (D / d[:, None]).astype(np.float32).copy(), query='DISTANCE'); back += int((t < d - .05).sum()); total += len(q)
    print('打斗范围里的件数', hit, ' 挡住人的点', back, '/', total, ' 三角面', round(tri / 1e4), '万')


def winding(t):
    """一堆三角（顶点已经减去要查的那个点）把这个点裹了几圈：在里头是 1，在外头是 0。"""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]; la, lb, lc = (np.linalg.norm(q, axis=1) for q in (a, b, c)); dot = lambda p, q: np.einsum('ij,ij->i', p, q); return np.arctan2(dot(a, np.cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb).sum() / (2 * np.pi)


def islands(F, n):
    """三角按连在一起的分块。返回每个点属于第几块。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(n, n)), directed=False)


def floating(reach=.06, k=26):
    """每一小块的点往四面八方打 6 厘米的短线，碰不到别的面就算悬空；整块埋在别的件肚子里的不算。镜像的两份只查一份，火苗不查。"""
    import collections, tone
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    P = pickle.load(open(tone.OUT, 'rb')); S = rs.EmbreeScene(); lab, items, mesh, base, g = [], [], [], 0, np.random.default_rng(0); some = lambda W, s: W[s] if len(s) <= 90 else W[np.r_[g.choice(s, 84, replace=False), s[W[s].argmin(0)], s[W[s].argmax(0)]]]              # 抽 84 个点，再加上六个方向最靠外的
    for n, q in P.items():
        for m, x in q.meshes:
            if x in tone.AIR | {'火', '雾底', '孔光', '孔壁', '窗光', '廊窗光'} or not m.n: continue
            V, F = tone.tris(m); inv = np.unique(np.round(V / 2e-3).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); G = inv[F]; c, l = islands(G, inv.max() + 1); o = np.argsort(l[inv], kind='stable'); st = np.searchsorted(l[inv][o], np.arange(c + 1))
            for i, T in enumerate(q.at or [None]):
                W = tone.world(V, T).astype(np.float32); TriangleMesh(S, W, F); mesh.append((W, F)); lab.append(l[G[:, 0]] + base)
                if i == 0: items += [(n, x, base + j, some(W, s)) for j in range(c) for s in [o[st[j]:st[j + 1]]] if 4 <= len(s) <= 60000]
                base += c
    off = np.r_[0, np.cumsum([len(a) for a in lab])]; lab = np.concatenate(lab); Q = np.vstack([w for *_, w in items]); C = np.concatenate([np.full(len(w), j) for _, _, j, w in items]); hit = np.zeros(base, bool); a = np.arccos(1 - 2 * (np.arange(k) + .5) / k); b = np.pi * (1 + 5 ** .5) * np.arange(k)
    for d in np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1).astype(np.float32):
        O, left, live = Q.copy(), np.ones(len(Q), np.float32), ~hit[C]
        for _ in range(4):                                                                                                   # 先撞到自己的，从那里接着往外打
            ix = np.flatnonzero(live)
            if not len(ix): break
            r = S.run(O[ix], np.tile(d * reach, (len(ix), 1)).astype(np.float32), output=1); ok = (r['geomID'] >= 0) & (r['tfar'] < left[ix]); w = ix[ok]; t = r['tfar'][ok]; other = lab[off[r['geomID'][ok]] + r['primID'][ok]] != C[w]; hit[C[w[other]]] = True; w, t = w[~other], t[~other]; O[w] += d * reach * (t[:, None] + .01); left[w] -= t + .01; live[:] = False; live[w] = True; live &= (left > 0) & ~hit[C]
    def buried(w): c = w.mean(0); return any(winding(W[F] - c) > .5 for W, F in mesh if len(F) and np.all(W.min(0) < c) and np.all(W.max(0) > c))
    bad = [(n, x, w) for n, x, j, w in items if not hit[j] and not buried(w)]; print('悬空的碎块：', len(bad) or '没有', '/', len(items), flush=True)
    for (n, x), c in collections.Counter((n, x) for n, x, _ in bad).most_common(): print('  ', n, x, c, '块', *['在 ' + ' '.join(f'{v:.1f}' for v in w.mean(0)) + ' 大小 ' + '×'.join(f'{v:.2f}' for v in np.ptp(w, axis=0)) for a_, b_, w in bad if (a_, b_) == (n, x)][:4])


def flipped(k=6):
    """有没有里外朝反的面。每一小块抽几个面，面前头那一点该在外头，后头那一点该在里头。朝反了，缝里的深浅会从肚子里往外算，整块发灰；放进游戏里会看穿过去。"""
    import tone
    g = np.random.default_rng(1); bad = []
    for n, q in pickle.load(open(tone.OUT, 'rb')).items():
        for m, x in q.meshes:
            if x in tone.BLOCK | {'孔壁', '冰地'} or not m.n: continue
            V, F = tone.tris(m); V = np.unique(np.round(V / 5e-4).astype(np.int64), axis=0, return_inverse=True); F = V[1].ravel()[F]; V = V[0] * 5e-4; W = V[F]; l = islands(F, len(V))[1][F[:, 0]]; o = np.argsort(l, kind='stable'); seen = {}
            for ix in np.split(o, np.flatnonzero(np.diff(l[o])) + 1):
                X = W[ix]; size = np.ptp(X.reshape(-1, 3), axis=0); s = (len(ix), *np.round(np.sort(size), 1))                       # 一样大的几块只查一块
                if s not in seen:
                    u = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); a = np.linalg.norm(u, axis=1); ok = np.flatnonzero(a > 1e-10)
                    if len(ok) < 4: seen[s] = False; continue
                    i = g.choice(ok, k, p=a[ok] / a[ok].sum()); C = X[i].mean(1); H = u[i] / a[i][:, None] * 2e-4; around = lambda T: np.median([winding(T - c - h) + winding(T - c + h) for c, h in zip(C, H)]); seen[s] = around(X) < -.25 and (len(ix) == len(F) or around(W) < -.25)      # 蜡里头的气泡本来就朝里，拿整件再算一遍，不算错
                if seen[s]: bad.append((n, x, len(ix), X.reshape(-1, 3).mean(0), size))
    print('里外朝反的块：', len(bad) or '没有', flush=True)
    for n in dict.fromkeys(b[0] for b in bad): L = sorted((b for b in bad if b[0] == n), key=lambda b: -b[2]); print('  ', n, len(L), '块', *[f'{x} {f} 个面 在 ' + ' '.join(f'{v:.1f}' for v in c) + ' 大小 ' + '×'.join(f'{v:.2f}' for v in d) for _, x, f, c, d in L[:4]])


def lightness(path):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB').resize((p.W, p.H), Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10


def noise(a): h, w = (s // CELL * CELL for s in a.shape); return a[:h, :w].reshape(h // CELL, CELL, w // CELL, CELL).std((1, 3))


def picture(path):
    a = lightness(path); e = noise(a); Y, X = np.mgrid[0:p.H, 0:p.W]; K = (np.hypot(X - 672, Y - 198) < 57) | ((Y > 198) & (Y < 512) & (abs(X - 672) < np.interp(Y, [243, 400, 511], [20, 43, 61]))); hot = a > 8.8; print(path, '\n  明度中位', round(float(np.median(a)), 1), ' 大于 8.8 的占', round(float(hot.mean() * 100), 1), '%，其中钥匙孔', round(float((hot & K).mean() * 100), 1), '%  比 0.5 还黑的占', round(float((a < .5).mean() * 100), 1), '%  安静的格子占', round(float((e < .35).mean() * 100)), '%')
    for n, (x0, y0, x1, y1) in AREAS.items(): c = a[y0:y1, x0:x1]; print('  ', n, '暗/中/亮', *np.percentile(c, [10, 50, 90]).round(1), ' 花', round(float(np.median(noise(c))) if min(c.shape) >= CELL else 0, 2))
    row = [round(float(np.median(a[596:722, int(u) - 20:int(u) + 20])), 1) for u in p.px(np.c_[np.linspace(-8.5, 8.5, 18), np.zeros(18), np.zeros(18)])[:, 0]]; print('   人从左走到右，背后多亮：', *row, ' 最暗', min(row))


if __name__ == '__main__':
    if len(sys.argv) > 1: [picture(q) for q in sys.argv[1:]]
    else:
        import multiprocessing as mp
        L = [mp.get_context('fork').Process(target=f) for f in (shape, floating, flipped)]; [w.start() for w in L]; [w.join() for w in L]
