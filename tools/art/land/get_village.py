"""收新手村：旧试玩版那座坡地村落的模型（tools/art/blender/diaojiao/village.py 搭的，像素画面就是拿它渲的），一点不改，存成拿光线碰、拿来画的样子。
用法：get_village.py          存 LAND_WORK/村/件.pkl：{名: (点, 三角, 深浅)}，名是“料_哪一排”（料名里的下划线换成短横）；灯.json：点着的灯在哪、多少瓦、哪一排"""
import json, os, pickle, random, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'blender', 'diaojiao'))
import kit, village          # noqa: E402
WORK = os.path.expanduser(os.environ.get('LAND_WORK', '~/work/land')); OUT = f'{WORK}/村'
ROUND = ('moss', 'leaf', 'bamboo_g', 'straw', 'hemp', 'indigo', 'npc_dark', 'water')          # 圆的、软的料：朝向在点和点之间匀过去；别的料一面是一面
WATTS = dict(spill=22, dim=4.5, shop=90, lamp=120)          # strips.py 里这几种灯各多少瓦
ROW = dict(front='街', over='罩', back='后', fg='贴')          # 街上的、挡在人前头的、后排、紧贴镜头的


def mesh(verts, faces, tints, soft):
    V = np.array([tuple(v) for v in verts], np.float32); n = np.array([len(f) for f in faces]); tone = np.array([float(np.mean(t)) for t in tints], np.float32); T, C = [], []
    for k in np.unique(n):          # 几边形都从头一个点扇开
        f = np.array([f for f in faces if len(f) == k], np.int64); t = tone[n == k]
        for j in range(1, k - 1): T.append(f[:, [0, j, j + 1]]); C.append(t)
    T, C = np.concatenate(T), np.concatenate(C); a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-9; T, C = T[a], C[a]
    if not soft: return V[T].reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), np.repeat(C, 3)[:, None]          # 一面一个深浅：点不共用
    s, c = np.zeros(len(V)), np.zeros(len(V)); [np.add.at(s, T[:, q], C) for q in range(3)]; [np.add.at(c, T[:, q], 1) for q in range(3)]; return V, T, (s / np.maximum(c, 1)).astype(np.float32)[:, None]


if __name__ == '__main__':
    groups, lights = village.build(random.Random(7)); P = {}          # 种子和 strips.py 一样，搭出来就是游戏里那一座
    for g, Bs in groups.items():
        for B in Bs:
            for m, (verts, faces, tints) in B.parts.items():
                if faces: P[f"{m.replace('_', '-')}_{ROW[g]}"] = mesh(verts, faces, tints, m in ROUND)
    L = []
    for q in lights:
        row = '街'
        if q[0] == 'back': row, q = '后', q[1]
        kind, at = (q[0], q[1:]) if isinstance(q[0], str) else ('lamp', q); L.append(dict(at=[float(v) for v in at], watts=WATTS[kind], kind=kind, row=row))
    os.makedirs(OUT, exist_ok=True); pickle.dump(P, open(f'{OUT}/件.pkl', 'wb')); json.dump(L, open(f'{OUT}/灯.json', 'w'), ensure_ascii=False)
    print(len(P), '件', sum(len(q[1]) for q in P.values()), '个三角', len(L), '盏灯')
    for n, q in sorted(P.items()): print(f'{n:<18}', len(q[1]), q[0].min(0).round(1), q[0].max(0).round(1), '深浅 %.2f' % q[2].mean())
