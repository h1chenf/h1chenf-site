"""裁缝戏台：把现有的模型收拢成一份，给打光线、画画用。模型一点没改，全是重打光那一版戏台（tools/art/underground/tailor_stage/）搭好的件：
塔、后厅、黑幕、八音盒、裁衣台，加上真布那一版的两幅白幕、五条大裙子、九条小裙子，都是停着的样子。
要先在那边跑过：tower drape hall props dress box，再 curtain.py 右 摆、左 摆，gown.py A B C D E F G 停。TAILOR 指到那个文件夹，TAILOR_WORK 指到它存东西的地方。
用法：stage.py          存 FIGHT_WORK/台/件.pkl：{名: (点, 面, 深浅, 布上的位置, 布多薄)}，名是“料_东西”"""
import os, pickle, sys, numpy as np
sys.path.insert(0, os.path.expanduser(os.environ.get('TAILOR', '~/taper/tools/art/underground/tailor_stage')))
WORK = os.path.expanduser(os.environ.get('FIGHT_WORK', '~/work/fight')); OUT = f'{WORK}/台'
KIND = [('塔_木', '木_塔'), ('塔_过道', '木_过道'), ('塔_暗', '暗_塔'), ('门_', '铁_'), ('肩_', '布_肩'), ('黑幕', '黑_幕'), ('后幕', '黑_后'), ('侧幕', '黑_侧'), ('兜_', '黑_兜'), ('旧布', '黑_旧'), ('厅_尽头_窗', '窗_大'), ('厅_窗侧', '窗_侧'), ('厅_尽头_外', '外_'), ('厅', '石_'), ('窗门', '铅_'), ('件_台木', '木_台'), ('件_桌木', '木_桌'),
        ('件_盒银', '银_剪子'), ('件_铜', '铜_灯'), ('件_灯罩', '玻_灯'), ('件_线轴', '线_轴'), ('件_裁片', '白_裁片'), ('件_线头', '线_头'), ('件_盒', '盒_'), ('轮', '盒_轮')]


def call(n):
    """戏台那边的名字 → 这边的：前半截是料。"""
    a, b = next(q for q in KIND if n.startswith(q[0])); return b + n[len(a):] if b.endswith('_') else b + '_' + n[len(a):].strip('_') if n[len(a):].strip('_') else b
def white(side):
    """一幅白幕收着的样子。"""
    import real, cloth
    Z = np.load(f'{cloth.HOME}/幕{side}.npz'); P = real.finer(Z['P'][:1])[0]; n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]; F = np.concatenate([np.stack(q, -1).reshape(-1, 3) for q in ((a, c, b), (b, c, d))])
    u, v = np.meshgrid(np.arange(m) * float(Z['步']) / 2, np.linspace(0, 1, n) * float(np.max(Z['长']))); V = P.reshape(-1, 3).astype(float); f = -1 if side == '左' else 1; return V * [f, 1, 1], F[:, ::f], np.ones(n * m), np.stack([u, v], -1).reshape(-1, 2), np.zeros(n * m)
def gowns():
    """五条大的、九条小的。返回 {名: 一件}：白_裙A 是布，体_裙A 是人台和它身上的零碎。"""
    import real, cloth, gown, pattern, scene
    R = scene.rigs(); o = {}
    for name in 'ABCDEFG':
        Z = np.load(f'{cloth.HOME}/裙{name}.npz'); d = gown.Doll(name); P, F, away, layer = Z['P'][:1] - d.O, Z['面'], Z['离'].astype(float), Z['层']; P = real.tuck(P, F, away, layer, [str(q) for q in Z['名']])[0]; dye = [str(q) for q in Z['色']]; tone = np.array([np.mean(real.DYE[q][0]) for q in dye])[layer]; thin = Z['薄'] if '薄' in Z.files else 0 * away
        F = F[(away[F] > 0).all(1)]; use = np.unique(F); at = np.full(len(away), -1); at[use] = np.arange(len(use)); cl = (P[use], at[F], tone[use], Z['布上'][use] + np.c_[layer[use] * 20., 0 * use], thin[use]); T = [(V, f, np.full(len(V), np.mean(real.DYE[c][0]) * np.mean(much))) for V, f, c, much in pattern.trim(d)]; k = np.r_[0, np.cumsum([len(q[0]) for q in T])]; tr = (np.vstack([q[0] for q in T]), np.vstack([q[1] + k_ for q, k_ in zip(T, k)]), np.concatenate([q[2] for q in T]))
        for who, M, C in ([(name, np.ones(3), d.O)] if name not in 'FG' else [(n, np.array(real.small(n)['size'], float), R[n][0] + (d.O - d.axis) * real.small(n)['size']) for n, (f, _) in pattern.FAR.items() if f == name]):
            w = who if who.startswith('裙') else '裙' + who; s = 1 if M[0] > 0 else -1; put = lambda V: V * M + C; o['白_' + w] = (put(cl[0]), cl[1][:, ::s], *cl[2:]); o['体_' + w] = (put(tr[0]), tr[1][:, ::s], tr[2], np.zeros((len(tr[0]), 2)), np.zeros(len(tr[0])))
    return o


def parts():
    import plan
    P = {}
    for q in pickle.load(open(f'{plan.WORK}/光.pkl', 'rb'))['P']:
        n = q['名']
        if n.startswith(('白幕', '裙')): continue
        V = np.asarray(q['V'], float); uv = np.zeros((len(V), 2))
        if '格' in q: r, c = q['格']; X = V.reshape(r, c, 3); uv = np.stack([np.broadcast_to(np.r_[0, np.cumsum(np.linalg.norm(np.diff(X[r // 2], axis=0), axis=1))], (r, c)), np.vstack([np.zeros((1, c)), np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2), 0)])], -1).reshape(-1, 2)
        P[call(n)] = (V, np.asarray(q['F'], np.int64), np.asarray(q['C'], float).reshape(len(V), -1)[:, 0], uv, np.zeros(len(V)))
    P['白_幕左'], P['白_幕右'] = white('左'), white('右'); P.update(gowns()); return P


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); P = parts(); pickle.dump(P, open(f'{OUT}/件.pkl', 'wb')); print(len(P), '件', sum(len(q[1]) for q in P.values()), '面')
    for n, q in P.items(): print(f'{n:<12}', len(q[1]), q[0].min(0).round(1), q[0].max(0).round(1), 'tone %.2f' % q[2].mean())
