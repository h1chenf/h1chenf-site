"""拍照的做法，第二步：把 shoot.py 的照片贴回低面的大图上。

大图上每个像素知道自己在模型的哪里，到每张照片上找一找：
- 照片里那一处的远近和它对不上的，是被别的东西挡着，不用。
- 轮廓线上的像素掺了后面的颜色，先换成旁边同一个面上干净的颜色；棱上的像素，颜色更像隔壁那个面的也换掉（Photo.wipe）。
  不换的话，亮面的颜色会沾到暗面的边上，柱子上就是一溜白点。
- 剩下的，哪张拍得最密、最正就主要用哪张；越靠近轮廓线用得越少，几张之间慢慢过渡，不留接缝。
- 哪张都没拍到的，用模型表面上最近、朝向也一样的几处补。

用法：blender-py project.py 场地名 输出目录          四核上约三分钟
"""
import sys
import time
from multiprocessing import Pool

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

import lite
import smooth
import tex

JUMP = 3.                                       # 远近一下子差了这么多像素，就算轮廓线
TURN = .9                                       # 朝向差得比这（夹角的余弦）还多，就算棱
SOFT = 12.                                      # 离轮廓线多少像素以外才放心用
BEST = 8                                        # 越大越只认拍得最清楚的那一张
NEAR = 8                                        # 没拍到的，找几处来补
_a = _photos = None


class Photo:
    """一张照片：颜色、每个像素看到的面朝哪、1/远近（平面上它是均匀变化的，突然一折就是轮廓线）。"""

    def __init__(self, a, i, scene, normals):
        c = a.load('eye.pkl')
        x = np.load(a.path(f'照片{i}.npy')).astype(np.float32)
        self.color, (self.h, self.w) = np.nan_to_num(x[..., :3]).clip(0, None), x.shape[:2]
        self.at, self.turn, self.shift = np.array(c['at']) + (a.conf['shots'][i]['x'], 0, 0), np.array(c['turn']), np.array(c['shift'])
        self.half = np.array(c['half']) * lite.SPARE
        self.px = self.w / 2 / self.half[0]                                 # 一米外的一米占多少像素
        u, v = np.meshgrid((np.arange(self.w) + .5) / self.w * 2 - 1, 1 - (np.arange(self.h) + .5) / self.h * 2)
        D = np.stack([u * self.half[0] + self.shift[0], v * self.half[1] + self.shift[1], -np.ones_like(u)], -1).reshape(-1, 3) @ self.turn.T
        hit = scene.run(np.repeat(np.float32(self.at)[None], len(D), 0), D.astype(np.float32), output=1)
        self.q = 1 / np.clip(np.where(hit['primID'] < 0, 1e4, hit['tfar']), .1, 1e4).reshape(self.h, self.w)
        self.face = normals[hit['primID']].reshape(self.h, self.w, 3)
        self.wipe()

    def wipe(self):
        q, bend, slope, turn = self.q, np.zeros_like(self.q), np.zeros_like(self.q), np.zeros(self.q.shape, bool)
        for axis in (0, 1):
            d = np.diff(q, axis=axis, prepend=np.take(q, [0], axis), append=np.take(q, [-1], axis))
            a, b = (d[:-1], d[1:]) if axis == 0 else (d[:, :-1], d[:, 1:])
            bend, slope = np.maximum(bend, np.abs(a - b)), slope + np.minimum(np.abs(a), np.abs(b))
            a, b = (np.s_[1:], np.s_[:-1]) if axis == 0 else (np.s_[:, 1:], np.s_[:, :-1])
            c = np.einsum('ijk,ijk->ij', self.face[a], self.face[b]) < TURN
            turn[a] |= c
            turn[b] |= c
        self.tol = JUMP / self.px * q + slope                               # 1/远近 差多少以内算同一个面
        edge = bend > JUMP / self.px * q
        self.away = distance_transform_edt(~edge).astype(np.float32)
        for which in (edge, turn & ~edge):
            y, x = np.nonzero(which)
            mine, other = np.zeros((len(y), 4), np.float32), np.zeros((len(y), 4), np.float32)       # 同一个面、隔壁面：颜色乘分量、分量
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    r = np.hypot(dx, dy)
                    j, i = (y + dy).clip(0, self.h - 1), (x + dx).clip(0, self.w - 1)
                    w = np.exp(-r * r) * (~edge[j, i] & (np.abs(q[j, i] - q[y, x]) < self.tol[y, x] * max(r, 1)))
                    same = np.einsum('ij,ij->i', self.face[j, i], self.face[y, x]) > TURN
                    c = np.c_[self.color[j, i], np.ones(len(y), np.float32)]
                    if which is edge:
                        mine += c * w[:, None] * (.05 + same)[:, None]
                    else:
                        clear = ~turn[j, i] + .02
                        mine, other = mine + c * (w * same * clear)[:, None], other + c * (w * ~same * clear)[:, None]
            ok, mean = mine[:, 3] > 0, lambda c: c[:, :3] / np.maximum(c[:, 3:], 1e-9)
            if which is not edge:                                           # 棱上本来就有的亮线不动，只换沾了隔壁颜色的
                now = self.color[y, x]
                ok &= (other[:, 3] > 0) & (np.abs(now - mean(other)).sum(1) < np.abs(now - mean(mine)).sum(1))
            self.color[y[ok], x[ok]] = mean(mine)[ok]

    def look(self, P, N, k):
        """世界里的点 P（朝向 N，每米 k 个贴图像素）在照片上是什么颜色、信几分。"""
        C = (P - self.at) @ self.turn
        z = np.maximum(-C[:, 2], .1)
        x = ((C[:, 0] / z - self.shift[0]) / self.half[0] + 1) * self.w / 2 - .5
        y = (1 - (C[:, 1] / z - self.shift[1]) / self.half[1]) * self.h / 2 - .5
        inside = (x > 0) & (y > 0) & (x < self.w - 1) & (y < self.h - 1) & (C[:, 2] < 0)
        x, y = x.clip(0, self.w - 1.001), y.clip(0, self.h - 1.001)
        i, j = x.astype(np.int32), y.astype(np.int32)
        fx, fy, q = (x - i).astype(np.float32), (y - j).astype(np.float32), (1 / z).astype(np.float32)
        total, count, away = np.zeros((len(P), 3), np.float32), np.zeros(len(P), np.float32), np.zeros(len(P), np.float32)
        for dy in (0, 1):
            for dx in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) + 1e-4
                w *= np.abs(self.q[j + dy, i + dx] - q) < self.tol[j + dy, i + dx]
                w *= np.where(np.einsum('ij,ij->i', self.face[j + dy, i + dx], N) > TURN, 1, 1e-3)          # 尽量只取同一个面上的
                total, count, away = total + self.color[j + dy, i + dx] * w[:, None], count + w, away + self.away[j + dy, i + dx] * w
        count, seen = np.maximum(count, 1e-9), inside & (count > 1e-5)
        far = np.linalg.norm(C, axis=1)
        clear = self.px / far * np.abs(((P - self.at) * N).sum(1)) / far / k
        return total / count[:, None], (seen * np.minimum(clear, 4.) ** BEST * (np.minimum(away / count / SOFT, 1) ** 2 + 1e-3)).astype(np.float32)


def rims(blocks, size):
    """三角面的边经过哪些贴图像素：(第几格, 哪个面, 模型上哪一点)。比一格还窄的条，没有一格的正中踩在面上，只能靠边来找。"""
    out, o = [], 0
    for _, V, T, uv in blocks:
        for k in range(3):
            a, b = T[:, k], T[:, (k + 1) % 3]
            p, q = uv[a] * size, uv[b] * size
            n = np.ceil(np.linalg.norm(p - q, axis=1) * 2).astype(int) + 1
            i = np.repeat(np.arange(len(n)), n)
            t = ((np.arange(len(i)) - np.repeat(np.r_[0, n.cumsum()[:-1]], n)) / np.maximum(n - 1, 1)[i])[:, None]
            x, y = (p[i] * (1 - t) + q[i] * t).astype(int).clip(0, size - 1).T
            out.append((y * size + x, i + o, (V[a[i]] * (1 - t) + V[b[i]] * t).astype(np.float32)))
        o += len(T)
    cell, face, P = (np.concatenate(c) for c in zip(*out))
    cell, first = np.unique(cell, return_index=True)
    return cell, face[first], P[first]


def spots(blocks, size):
    """这张大图上用得着的每一格：(第几格, 哪个面, 模型上哪一点)。"""
    V, T, U, o = [], [], [], 0
    for _, v, t, uv in blocks:
        V.append(v)
        T.append(t + o)
        U.append(uv)
        o += len(v)
    V, T, U = np.concatenate(V).astype(np.float32), np.concatenate(T), np.concatenate(U)
    face, at, on = smooth.landing(U, T, size, np.zeros((size, size), bool))
    cell = np.flatnonzero(on)
    f, (u, v) = face.ravel()[cell], at.reshape(-1, 2)[cell].T[:, :, None]
    P = V[T[f, 0]] * (1 - u - v) + V[T[f, 1]] * u + V[T[f, 2]] * v
    c, g, Q = rims(blocks, size)
    k = ~on.ravel()[c]
    return np.r_[cell, c[k]], np.r_[f, g[k]], np.concatenate([P, Q[k]])


def sheet(i):
    """第 i 张大图，线性的。"""
    a, start, size = _a, time.time(), _a.conf['size']
    blocks, texels = a.load('sheets.pkl')[i]
    cell, face, P = spots(blocks, size)
    N = np.concatenate([lite.face_normals(v, t) for _, v, t, _ in blocks])
    N = (N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)).astype(np.float32)[face]
    k = np.repeat(np.array(texels, np.float32), [len(t) for _, _, t, _ in blocks])[face]
    total, count = np.zeros((len(P), 3), np.float32), np.zeros(len(P), np.float32)
    for p in _photos:
        for c in range(0, len(P), 1000000):
            m = np.s_[c:c + 1000000]
            color, w = p.look(P[m], N[m], k[m])
            total[m] += color * w[:, None]
            count[m] += w
    seen = count > 0
    total /= np.maximum(count, 1e-30)[:, None]
    F = np.concatenate([P * k[:, None], N * 5], 1)                          # 远近按贴图像素算
    tree = cKDTree(F[seen], leafsize=24, balanced_tree=False, compact_nodes=False)
    d, n = tree.query(F[~seen], k=NEAR, eps=.4)
    w = 1 / (d + .5) ** 2
    total[~seen] = np.einsum('nkc,nk->nc', total[seen][n], w) / w.sum(1)[:, None]
    out, full = np.zeros((size * size, 3), np.float32), np.zeros(size * size, bool)
    out[cell], full[cell] = total, True
    j = distance_transform_edt(~full.reshape(size, size), return_distances=False, return_indices=True)     # 空处填上最近的颜色，缩小时边上不发黑
    tex.save(a, sys.argv[2], i, out.reshape(size, size, 3)[j[0], j[1]])
    return i, len(P), float((~seen).mean()), round(time.time() - start)


def main():
    global _a, _photos
    _a, start = lite.arena(), time.time()
    hi, low = _a.load('hi.pkl'), _a.load('low.pkl')
    solid = [m for n, m in low.items() if not _a.is_air(hi[n])]
    N = np.concatenate([lite.face_normals(V, T) for V, T in solid] + [np.zeros((1, 3))])                    # 最后一格给什么都没打到的
    N = (N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)).astype(np.float32)
    scene = lite.rays(solid)
    _photos = [Photo(_a, i, scene, N) for i in range(len(_a.conf['shots']))]
    print('照片备好', round(time.time() - start), 's', flush=True)
    with Pool(2) as pool:                                                   # 一张要三四 GB 内存
        for i, n, blind, t in pool.imap(sheet, range(_a.conf['atlases'])):
            print('第', i, '张', n, '个贴图像素，哪张都没拍到、要补的', f'{blind:.1%}', t, 's', flush=True)


if __name__ == '__main__':
    main()
