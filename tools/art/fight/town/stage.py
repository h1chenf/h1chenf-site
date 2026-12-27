"""把开局小镇现有的模型收进来，给打光线、画画用。模型一点没改：是“天光”那条串在旧开场那条街上改的，存在项目文件里，说明在那边的 说明.md。
用法：from stage import parts; parts() → {名: (点, 面, 深浅)}，名是“料_哪一组”。组：前 = 街上的屋、桥、村民；地 = 路面；罩 = 挡在人前头的；后 = 后排的楼和树；贴 = 紧贴镜头的竹梢。"""
import json, os, zlib, numpy as np
BOX = os.environ.get('TOWN_MODEL', '/mnt/project-files/art-tools/天光_落地_Opus版/小镇模型')
WAY = dict(pos=('f4', 3), nor=('f4', 3), uv=('f4', 2), mat=('f4', 2), piv=('f4', 5), idx=('i4', 3))


def group(n):
    b, J = zlib.decompress(open(f'{BOX}/{n}.bin', 'rb').read()), json.load(open(f'{BOX}/{n}.json')); return {k: np.frombuffer(b, '<' + t, count=J[k][1] // 4, offset=J[k][0]).reshape(-1, w) for k, (t, w) in WAY.items()}
def parts(groups=('前', '地', '罩', '后', '贴'), near=(6, 34)):
    """near：只要左右在这一段里的（米）。"""
    names = json.load(open(f'{BOX}/town.json'))['mats']; P = {}
    for g in groups:
        A = group(g); V = np.stack([A['pos'][:, 0], -A['pos'][:, 2], A['pos'][:, 1]], 1).astype(np.float64); T = A['idx'].astype(np.int64)[:, ::-1]; m = A['mat'][T[:, 0], 0].astype(int); c = V[T, 0].mean(1); ok = (c > near[0]) & (c < near[1])
        for i in np.unique(m[ok]): f = T[ok & (m == i)]; u, k = np.unique(f, return_inverse=True); P[f'{names[i]}_{g}'] = V[u], k.reshape(-1, 3), A['mat'][u, 1:2].astype(np.float32)
    return P


def worn(P):
    """没人管的样子：桥上挂的灯笼，左数第三盏挂歪了，第六盏只剩一个圈。"""
    def turn(V, m, x, z, a):
        c, s = np.cos(a), np.sin(a); d = V[m] - [x, 0, z]; V[m] = np.stack([d[:, 0] * c - d[:, 2] * s, d[:, 1], d[:, 0] * s + d[:, 2] * c], 1) + [x, 0, z]
    Q = {}
    for n, (V, F, c) in P.items():
        if n in ('paper_罩', 'wood_罩', 'glow_罩'):
            V = V.copy(); m = (np.abs(V[:, 0] - 17.425) < .36) & (V[:, 1] < -1.4) & (V[:, 2] < 4.02) & (V[:, 2] > 2.8) & ((n != 'wood_罩') | (np.abs(V[:, 0] - 17.425) < .22)); turn(V, m, 17.425, 4.0, np.radians(15)); k = V[F].mean(1); F = F[~((np.abs(k[:, 0] - 20.575) < .36) & (k[:, 1] < -1.4) & (k[:, 2] < 3.72) & (k[:, 2] > 2.8))]
        Q[n] = (V, F, c)
    return Q


if __name__ == '__main__': P = parts(); [print(n, len(q[0]), len(q[1]), q[0].min(0).round(1), q[0].max(0).round(1)) for n, q in P.items()]
