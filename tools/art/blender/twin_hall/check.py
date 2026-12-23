"""出图前后的自检（docs/08 第 7.4 节里能量的那几条）。
check.py                    查形状：打斗范围里有没有东西、有没有挡住人，数三角面；画面里有没有看见面的背面；悬空的碎块、里外朝反的面（约一分钟）
check.py 清                 把悬空的蜡滴和冰棱删掉（tone.py 全 跑完会自己来一遍）
check.py 图.png [另一张...]    查画面：各处多亮，和概念图并排印出来；大于 8.8 的占多少"""
import collections, pickle, sys, numpy as np
import plan as p
BOX = (p.WALK, .9, 8.0)                                     # 打斗范围：X 左右各多宽、Y 前后各多宽、多高（米）
SHEET = {'地', '帘', '暗帘', '墙石', '墙暗', '洞暗', '外石', '石', '石阶'}      # 只有一层的面，不能按“里头、外头”查，靠 behind() 看
AREAS = {'天窗': (600, 20, 740, 140), '云亮': (480, 60, 560, 220), '云中': (560, 200, 660, 300), '云侧': (380, 60, 440, 240), '云下沿': (560, 290, 660, 340), '左上暗云': (60, 20, 130, 120), '冰棱侧': (385, 280, 455, 360), '尽头墙上': (520, 350, 640, 470), '盲拱': (480, 490, 640, 580), '塔': (210, 100, 340, 200), '檐蜡': (170, 195, 350, 280), '门拱外': (150, 270, 330, 400),
         '门洞里': (170, 360, 280, 490), '台阶上': (225, 502, 300, 545), '台阶下': (310, 555, 380, 588), '外大蜡': (5, 470, 95, 580), '矮池蜡': (90, 545, 235, 585), '里蜡塔': (335, 380, 370, 490), '里蜡台': (380, 515, 460, 585), '大烛': (425, 450, 450, 540), '左缘暗': (0, 250, 60, 400), '地远': (300, 600, 1040, 640), '地中': (200, 650, 1140, 700), '地近': (300, 710, 1040, 766), '矮台': (480, 588, 860, 596), '线束': (666, 200, 678, 560)}      # 主镜头 1344×768 上的像素


def scene():
    """整场放进射线库。返回 (射线库, [每块是哪一件])。"""
    import tone
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    P = pickle.load(open(tone.OUT, 'rb')); S = rs.EmbreeScene(); N = []
    for n, q in P.items():
        for m, x in q.meshes:
            if x in tone.AIR or not m.n: continue
            V, F = tone.tris(m)
            for T in q.at or [None]: TriangleMesh(S, tone.world(V, T).astype(np.float32), F if T is None or np.linalg.det(T[:3, :3]) > 0 else F[:, ::-1]); N.append((n, x))
    return P, S, N


def shape():
    import tone
    P, S, N = scene(); hit = 0; tri = collections.Counter()
    for n, q in P.items():
        for m, x in q.meshes:
            V0, Q, T, _ = m.arrays(); at = q.at or [None]; tri[n] += (len(Q) * 2 + len(T)) * len(at)
            if x in tone.AIR or x in ('地', '天') or not m.n: continue
            for a in at:
                V = tone.world(V0, a); b = (abs(V[:, 0]) < BOX[0]) & (abs(V[:, 1]) < BOX[1]) & (V[:, 2] > .03) & (V[:, 2] < BOX[2])
                if b.any(): hit += 1; print('打斗范围里有东西：', n, x, V[b].min(0).round(2), '到', V[b].max(0).round(2))
    print('打斗范围里的件数', hit, ' 三角面', round(sum(tri.values()) / 1e4), '万：', ' '.join(f'{n} {c / 1e4:.1f}' for n, c in tri.most_common(16)))
    X, Z = np.meshgrid(np.linspace(-p.WALK, p.WALK, 107), np.linspace(.1, 2.6, 12)); T = np.stack([X, 0 * X, Z], -1).reshape(-1, 3); stop = total = 0; U, V = np.meshgrid(np.arange(4, p.W, 6), np.arange(4, p.H, 6)); R = np.stack([p.ray(u, v) for u, v in zip(U.ravel(), V.ravel())]); R /= np.linalg.norm(R, axis=1)[:, None]; bad = collections.defaultdict(list)
    for dx in (-p.PAN, 0, p.PAN):                                                                              # 镜头停在最左、正中、最右：往人站的地方打一遍，再把整张画面打一遍
        C = p.CAM + [dx, 0, 0]; q = T[np.abs(p.px(T - [dx, 0, 0])[:, 0] - p.W / 2) < p.W / 2]; D = q - C; d = np.linalg.norm(D, axis=1); O = lambda n: np.broadcast_to(C, (n, 3)).astype(np.float32).copy(); t = S.run(O(len(q)), (D / d[:, None]).astype(np.float32).copy(), query='DISTANCE'); stop += int((t < d - .05).sum()); total += len(q)
        r = S.run(O(len(R)), R.astype(np.float32).copy(), output=1); g = r['geomID']; back = (g >= 0) & ((r['Ng'] * R).sum(1) * SIGN > 0)
        for i in np.flatnonzero(g < 0): bad['什么都没有']  .append((dx, U.ravel()[i], V.ravel()[i]))
        for i in np.flatnonzero(back): bad['背面 ' + ' '.join(N[g[i]])].append((dx, U.ravel()[i], V.ravel()[i]))
    print('挡住人的点', stop, '/', total); [print('画面里看见', n, len(L), '处，如 镜头挪', *(f'{L[i][0]:.0f} 米时的 ({L[i][1]}, {L[i][2]})' for i in sorted({0, len(L) // 2, len(L) - 1}))) for n, L in sorted(bad.items(), key=lambda a: -len(a[1])) if len(L) > 2]
SIGN = 1                                                    # 射线库给的法线朝哪边


def winding(t):
    """一堆三角（顶点已经减去要查的那个点）把这个点裹了几圈：在里头是 1，在外头是 0。"""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]; la, lb, lc = (np.linalg.norm(q, axis=1) for q in (a, b, c)); dot = lambda p, q: np.einsum('ij,ij->i', p, q); return np.arctan2(dot(a, np.cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb).sum() / (2 * np.pi)


def islands(F, n):
    """三角按连在一起的分块。返回每个点属于第几块。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(n, n)), directed=False)


def floating(reach=.06, k=26, cut=False):
    """每一小块的点往四面八方打 6 厘米的短线，碰不到别的面就算悬空；整块埋在别的件肚子里的不算。镜像的两份只查一份，火苗不查。cut：把悬空的蜡和冰棱删掉，存回 scene.pkl。"""
    import collections, tone
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    P = pickle.load(open(tone.OUT, 'rb')); S = rs.EmbreeScene(); lab, items, mesh, base, g = [], [], [], 0, np.random.default_rng(0); some = lambda W, s: W[s] if len(s) <= 90 else W[np.r_[g.choice(s, 84, replace=False), s[W[s].argmin(0)], s[W[s].argmax(0)]]]              # 抽 84 个点，再加上六个方向最靠外的
    for n, q in P.items():
        for m, x in q.meshes:
            if x in tone.AIR | {'火', '天', '银亮', '银细'} or not m.n: continue
            V, F = tone.tris(m); inv = np.unique(np.round(V / 2e-3).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); G = inv[F]; c, l = islands(G, inv.max() + 1); o = np.argsort(l[inv], kind='stable'); st = np.searchsorted(l[inv][o], np.arange(c + 1))
            for i, T in enumerate(q.at or [None]):
                W = tone.world(V, T).astype(np.float32); TriangleMesh(S, W, F); mesh.append((W, F)); lab.append(l[G[:, 0]] + base)
                if i == 0 and x not in ('云', '暗云'): items += [(n, x, base + j, some(W, s)) for j in range(c) for s in [o[st[j]:st[j + 1]]] if 4 <= len(s) <= 60000]
                base += c
    off = np.r_[0, np.cumsum([len(a) for a in lab])]; lab = np.concatenate(lab); Q = np.vstack([w for *_, w in items]); C = np.concatenate([np.full(len(w), j) for _, _, j, w in items]); hit = np.zeros(base, bool); a = np.arccos(1 - 2 * (np.arange(k) + .5) / k); b = np.pi * (1 + 5 ** .5) * np.arange(k)
    for d in np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1).astype(np.float32):
        O, left, live = Q.copy(), np.ones(len(Q), np.float32), ~hit[C]
        for _ in range(4):                                                                                                   # 先撞到自己的，从那里接着往外打
            ix = np.flatnonzero(live)
            if not len(ix): break
            r = S.run(O[ix], np.tile(d * reach, (len(ix), 1)).astype(np.float32), output=1); ok = (r['geomID'] >= 0) & (r['tfar'] < left[ix]); w = ix[ok]; t = r['tfar'][ok]; other = lab[off[r['geomID'][ok]] + r['primID'][ok]] != C[w]; hit[C[w[other]]] = True; w, t = w[~other], t[~other]; O[w] += d * reach * (t[:, None] + .01); left[w] -= t + .01; live[:] = False; live[w] = True; live &= (left > 0) & ~hit[C]
    def buried(w): c = w.mean(0); return any(winding(W[F] - c) > .5 for W, F in mesh if len(F) and np.all(W.min(0) < c) and np.all(W.max(0) > c))
    gone = {j for n, x, j, w in items if not hit[j] and not buried(w)}; bad = [(n, x, w) for n, x, j, w in items if j in gone]
    if cut:
        at = 0; kill = {j for n, x, j, w in items if j in gone and x in ('蜡', '蜡近', '冰棱', '暗棱')}; print('删掉悬空的', len(kill), '块', flush=True)
        for n, q in P.items():
            for m, x in q.meshes:
                if x in tone.AIR | {'火', '天', '银亮', '银细'} or not m.n: continue
                V, Q_, T_, K = m.arrays(); l = lab[off[at]:off[at + 1]]; at += len(q.at or [None]); dead = np.isin(l, list(kill))
                if not dead.any(): continue
                T_, Q_ = T_[~dead[:len(T_)]], Q_[~dead[len(T_):len(T_) + len(Q_)]]; use = np.zeros(len(V), bool); use[T_.ravel()] = use[Q_.ravel()] = True; new = np.cumsum(use) - 1; warm = getattr(m, 'warm', None); m.V, m.Q, m.T, m.C, m.n = [V[use]], [new[Q_]], [new[T_]], [K[use]], int(use.sum())
                if warm is not None and np.ndim(warm): m.warm = np.asarray(warm)[use]
        pickle.dump(P, open(tone.OUT, 'wb'), 4); return
    print('悬空的碎块：', len(bad) or '没有', '/', len(items), flush=True)
    for (n, x), c in collections.Counter((n, x) for n, x, _ in bad).most_common(): print('  ', n, x, c, '块', *['在 ' + ' '.join(f'{v:.1f}' for v in w.mean(0)) + ' 大小 ' + '×'.join(f'{v:.2f}' for v in np.ptp(w, axis=0)) for a_, b_, w in bad if (a_, b_) == (n, x)][:4])


def flipped(k=6):
    """有没有里外朝反的面。每一小块抽几个面，面前头那一点该在外头，后头那一点该在里头。朝反了，缝里的深浅会从肚子里往外算，整块发灰；放进游戏里会看穿过去。"""
    import tone
    g = np.random.default_rng(1); bad = []
    for n, q in pickle.load(open(tone.OUT, 'rb')).items():
        for m, x in q.meshes:
            if x in tone.BLOCK | SHEET | {'云', '暗云'} or not m.n: continue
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


if __name__ == '__main__':
    if sys.argv[1:] == ['清']: floating(cut=True)
    elif len(sys.argv) > 1:
        import os, kit as k
        L = [lightness(q) for q in [f'{k.WORK}/ref.png', *sys.argv[1:]]]; f = lambda a, b: ' '.join(f'{v:4.1f}' for v in np.percentile(a[b[1]:b[3], b[0]:b[2]], (10, 50, 90))); print('暗、中、亮（明度 0–10）：概念图 |', ' | '.join(os.path.basename(q) for q in sys.argv[1:]))
        for n, b in AREAS.items(): print(f'{n:\u3000<6}', ' | '.join(f(a, b) for a in L))
        print('全图中位', ' | '.join(f'{np.median(a):.2f}，>8.8 {100 * (a > 8.8).mean():.0f}%，<3 {100 * (a < 3).mean():.1f}%' for a in L))
    else:
        import multiprocessing as mp
        J = [mp.get_context('fork').Process(target=f) for f in (shape, floating, flipped)]; [j.start() for j in J]; [j.join() for j in J]
