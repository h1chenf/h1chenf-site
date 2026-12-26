"""把几个脚本搭好的件凑成一台：每件是什么材质、跟着什么一起动、布的颜色在哪一层图上。
parts() → [dict(名, 材, V, F, C, N, 布=(图上的位置, 哪一层图), 前=头几个面是图上看得见的, 架=跟着哪根轴动, 合=拉上以后在哪, 实 边 露 偏 换 布2=裙子上每个点的，见 dress.py)]；rigs() → {架: (轴心, 朝哪)}。"""
import os, sys, numpy as np
import plan as p, kit as k, light as l, drape, tower, hall, box
from kit import ss, unit
A = p.A; BOX = f'{p.WORK}/stage'
WHAT = [('塔_暗', '暗'), ('塔_过道影', '暗'), ('塔_过道', '过道'), ('塔', '黑木'), ('肩', '黑木'), ('门', '铁'), ('厅_尽头_窗', '窗'), ('厅_窗侧', '窗'), ('厅_尽头_铅', '铅'), ('厅_尽头_暗', '暗'), ('厅_尽头_框外', '铅'), ('厅_尽头_外', '外'), ('厅_尽头_柱台', '远木'), ('厅', '石'), ('窗门', '铅'), ('件_盒芯', '盒木'), ('件_盒银', '盒银'), ('件_台木', '台木'), ('件_桌木', '桌木'), ('件_铜', '铜'), ('件_灯罩', '灯罩'), ('件_线轴', '线团'), ('件_裁片', '裁片'), ('件_线头', '线头')]
LIMIT = {'石': 2.4, '黑木': 1.2, '台木': 1.5, '过道': .3, '暗': 1.0, '窗': 1.5, '外': 1.5, '桌木': .16, '盒木': .5, '铁': .4}          # 边最长几米，再长光没有地方落
rag = ('旧布', '侧幕')          # 没有图可照的布


def rigs():
    """能动的：{名: (轴心, 绕哪边转)}。门绕合页，裙子绕脖子顶上那根竖线，弦轮绕自己的轴。"""
    o = {}
    for s in '左右':
        m = 1 if s == '左' else -1
        for j, (h, t) in enumerate(tower.HINGE): o[f'门_{s}{"外里"[j]}'] = (tower.stand(A(h, tower.SET, 0)) * [m, 1, 1], A(0, 0, -t * m))
        o[f'窗门_{s}'] = (hall.leaves()[f'窗门_{s}'][1], A(0, 0, 1 if s == '左' else -1))
    Z = np.load(f'{BOX}/裙.npz'); o.update({q[:-2]: (Z[q], A(0, 0, 1)) for q in Z.files if q.endswith('|轴')}); o['轮'] = (box.WC, box.WA); return o


def facing(V, F):
    """一片片的平面：都翻成朝着台中央、朝着看的人。"""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1); return np.where(((n * (A(0, 2, 5) - c)).sum(1) < 0)[:, None], F[:, ::-1], F)
def parts():
    o = []; R = rigs()
    def solid(n, V, F, C):
        m = '门卡' if n.endswith('_卡') else next(m for w, m in WHAT if n.startswith(w)); V, F, C = l.refine(V, F, C, lambda q, a=LIMIT.get(m, 9.): np.full(len(q), a)); F = facing(V, F) if m in ('窗', '暗', '外') and '影' not in n else F; V, F, C, N = l.corners(V, F, C, 40 if m != '石' else 32); o.append(dict(名=n, 材=m, V=V, F=F, C=C, N=N, 架=next((r for r in R if n.startswith(r)), None)))
    for f in ('塔', '厅', '件', '盒'): [solid(n, V, F, C) for n, (V, F, C, _) in k.load(f'{BOX}/{f}.npz').items()]
    def sheet(n, P, m, **kw): o.append(dict(名=n, 材=m, V=P.reshape(-1, 3), F=drape.tris(*P.shape[:2]), C=np.ones(P[..., 0].size), N=drape.normals(P).reshape(-1, 3), 格=P.shape[:2], 架=None, **kw))
    Z = np.load(f'{BOX}/旧布.npz'); [sheet(n, Z[n], '旧布') for n in Z.files]; Z = np.load(f'{BOX}/幕.npz')
    for n in [q[:-2] for q in Z.files if q.endswith('|P')]:
        L = str(Z[n + '|层']); sheet(n, Z[n + '|P'], '黑布' if n.startswith(rag) else n, **(dict(布=(Z[n + '|uv'].reshape(-1, 2), L)) if L else {}), **(dict(合=Z[n + '|合']) if n + '|合' in Z.files else {}))
    def cloth(n, V, F, uv, L, m, C=1.0, 架=None, **kw):
        W, G, _, i = l.weld(V, F); f = np.cross(W[G[:, 1]] - W[G[:, 0]], W[G[:, 2]] - W[G[:, 0]]); N = np.stack([np.bincount(G.ravel(), np.repeat(f[:, q], 3), len(W)) for q in range(3)], 1); o.append(dict(名=n, 材=m, V=np.asarray(V, float), F=np.asarray(F, np.int64), C=np.broadcast_to(np.asarray(C, float), (len(V),)).copy(), N=unit(N[i] + 1e-12), 布=(uv, L), 架=架, **kw))
    for n in [q[:-2] for q in Z.files if q.endswith('|点')]:
        if n[0] == '肩': solid(n, Z[n + '|点'], Z[n + '|面'], np.ones(len(Z[n + '|点'])))
        else: cloth(n, Z[n + '|点'], Z[n + '|面'], Z[n + '|uv'], str(Z[n + '|层']), '兜')
    Z = np.load(f'{BOX}/盒皮.npz'); cloth('件_盒皮', Z['点'], Z['面'], Z['位'], '盒补', '盒皮', 前=int(Z['前'])); one = lambda n, v=1.0: np.full(n, v)
    for i in (0, 1, 2): b = f'轮{i}|'; n = len(Z[b + '点']); cloth(f'轮_{i}', Z[b + '点'], Z[b + '面'], Z[b + '位'], '轮补', '轮', 1.0, '轮', 前=int(Z[b + '前']), 实=Z[b + '实'], 边=one(n), 露=Z[b + '露'], 偏=one(n, 0.0), 换=one(n), 布2=(Z[b + '位2'], '轮补'))
    Z = np.load(f'{BOX}/裙.npz')
    for q in Z.files:
        if q.startswith('裙') and q.endswith('|点'):
            b = q[:-1]; n = b.split('|')[0]; thin = Z[b + '偏']; cloth(b[:-1].replace('|', '_'), Z[q], Z[b + '面'], Z[b + '位'], str(Z[b + '图']), n, Z[b + '深'], n, 实=Z[b + '实'], 边=Z[b + '边'], 露=Z[b + '露'], 偏=thin, 换=Z[b + '换'], 布2=(Z[b + '位2'], str(Z[b + '图2'])), **({} if Z[b + '照'] else dict(前=0)))
            if thin.any(): o[-1]['N'] = np.broadcast_to(A(0, -1, 0), Z[q].shape)          # 窄条总朝着镜头
    return o


if __name__ == '__main__': P = parts(); print(len(P), '件', sum(len(q['F']) for q in P), '面', sum(len(q['V']) for q in P), '点'); d = {}; [d.__setitem__(q['材'], d.get(q['材'], 0) + len(q['F'])) for q in P]; print(d)
