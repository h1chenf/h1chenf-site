"""轻量版，第三步：低面、贴图坐标、飞着的线、灯火、飞屑打成一个 glb。

- 按料子（哪张贴图）和离哪间近并成几十件，镜头外头的一整件不画。
- 名字开头：近 = 靠镜头那排，转到侧面就隐掉（照图上角度烘的那份地面跟着它走，因为上头有它的影子）；图、侧 = 两个方向各烘了一份的，转镜头时换；余 = 一直在的。
- 线是一条条带子，每一节两个点叠在一处，由 godot 里的 thread.gdshader 朝着镜头撑开：
  法线 = 线的走向，贴图坐标 = (半径（分米），哪一边)，顶点色 = 颜色（显示值），透明度那一格 = 随风摆多大。
- 飞屑：贴图坐标 = (自己中心的 X，快慢)，在着色器里往后飘，飘出头再绕回来。

用法：light_pack.py 输出.glb
"""
import json
import math
import pickle
import struct
import sys

import numpy as np

import plan as p
import light_bake
from light import OUT, BOTH, dense
from tone import tris

ZONE = p.BAY                                    # 每多长并成一件（米）
KEEP = .3                                       # 线上的点，挪不到这么多像素就省掉
INK = {'黑线': 2.05, '灰线': 4.3}               # 线的明度，从做细版的图上量的


class Glb:
    """只写用得到的那几样。Blender 里 Z 朝上，glb 里 Y 朝上。"""

    def __init__(self):
        self.bin, self.views, self.acc, self.meshes, self.nodes, self.mats = bytearray(), [], [], [], [], []

    def put(self, a, kind, target):
        a = np.ascontiguousarray(a)
        while len(self.bin) % 4:
            self.bin.append(0)
        self.views.append(dict(buffer=0, byteOffset=len(self.bin), byteLength=a.nbytes, target=target))
        self.bin += a.tobytes()
        d = dict(bufferView=len(self.views) - 1, componentType={'f': 5126, 'I': 5125, 'H': 5123, 'B': 5121}[a.dtype.char], count=len(a), type=kind)
        if a.dtype.char == 'B':
            d['normalized'] = True
        if kind == 'VEC3' and not self.acc or kind == 'VEC3' and target == 34962 and a.dtype.char == 'f':
            d |= dict(min=a.min(0).tolist(), max=a.max(0).tolist())
        self.acc.append(d)
        return len(self.acc) - 1

    def add(self, name, mat, V, T, uv, normal=None, color=None):
        turn = lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1).astype(np.float32)
        if mat not in self.mats:
            self.mats.append(mat)
        at = dict(POSITION=self.put(turn(V), 'VEC3', 34962), TEXCOORD_0=self.put(np.asarray(uv, np.float32), 'VEC2', 34962))
        if normal is not None:
            at['NORMAL'] = self.put(turn(normal), 'VEC3', 34962)
        if color is not None:
            at['COLOR_0'] = self.put(np.clip(np.asarray(color) * 255 + .5, 0, 255).astype(np.uint8), 'VEC4', 34962)
        T = np.asarray(T)
        i = self.put(T.ravel().astype(np.uint16 if len(V) < 65535 else np.uint32), 'SCALAR', 34963)
        self.meshes.append(dict(name=name, primitives=[dict(attributes=at, indices=i, material=self.mats.index(mat))]))
        self.nodes.append(dict(name=name, mesh=len(self.meshes) - 1))

    def save(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        j = dict(asset=dict(version='2.0', generator='needle_gallery/light_pack.py'), scene=0, scenes=[dict(nodes=list(range(len(self.nodes))))], nodes=self.nodes, meshes=self.meshes,
                 materials=[dict(name=m, doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0)) for m in self.mats], accessors=self.acc, bufferViews=self.views, buffers=[dict(byteLength=len(self.bin))])
        j = json.dumps(j, ensure_ascii=False).encode()
        j += b' ' * (-len(j) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(self.bin)))
            f.write(struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(self.bin), b'BIN\0') + self.bin)


def merge(bits):
    V, T, U, o = [], [], [], 0
    for v, t, uv in bits:
        V.append(v)
        T.append(t + o)
        U.append(uv)
        o += len(v)
    return np.concatenate(V), np.concatenate(T), np.concatenate(U)


def surfaces(g):
    """烘好的面：一块块按间拆开，再按 (哪一类, 哪张贴图, 第几间) 并起来。"""
    near = pickle.load(open(f'{OUT}/kinds.pkl', 'rb'))['near']
    out, n = {}, 0
    for i, (blocks, _) in enumerate(pickle.load(open(f'{OUT}/sheets.pkl', 'rb'))):
        for name, V, T, uv in blocks:
            who, view = name.split('@')
            kind = '近' if who in near else view if who.startswith(BOTH) else '余'
            z = np.floor(V[T].mean(1)[:, 0] / ZONE).astype(int) if kind == '余' else np.zeros(len(T), int)
            for q in np.unique(z):
                u, t = np.unique(T[z == q], return_inverse=True)
                out.setdefault((kind, i, q), []).append((V[u], t.reshape(-1, 3), uv[u]))
    for (kind, i, q), bits in sorted(out.items()):
        V, T, U = merge(bits)
        g.add(f'{kind}_图{i}' + (f'_{q}' if kind == '余' else ''), f'图{i}', V, T, np.c_[U[:, 0], 1 - U[:, 1]])
        n += len(T)
    for name, V, T, uv in light_bake.floors():
        g.add(name, '地_图' if name == '近_地' else '地', V, T, np.c_[uv[:, 0], 1 - uv[:, 1]])
        n += len(T)
    return n


def lines(m):
    """一堆四棱管子 → [(中线, 半径)]。kit.tube 一圈四个点、一圈挨一圈存的。"""
    V, Q, _, _ = m.arrays()
    jump = np.r_[True, np.zeros(len(V) - 1, bool)]                                                # 每根管子的点是连着的，面只在自己里头
    top = np.zeros(len(V), int)
    np.maximum.at(top, Q.min(1), Q.max(1))
    reach = np.maximum.accumulate(top)
    jump[1:] = np.arange(1, len(V)) > reach[:-1]
    for a, b in zip(np.flatnonzero(jump), np.r_[np.flatnonzero(jump)[1:], len(V)]):
        R = V[a:b].reshape(-1, 4, 3)
        c = R.mean(1)
        yield c, np.linalg.norm(R - c[:, None], axis=2).mean(1)


def thin(P, px):
    """走向差不多的点省掉，留下的点的序号。"""
    d, keep, todo = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1).cumsum()], [0, len(P) - 1], [(0, len(P) - 1)]
    while todo:
        x, y = todo.pop()
        if y - x < 2:
            continue
        t = ((d[x + 1:y] - d[x]) / max(d[y] - d[x], 1e-9))[:, None]
        e = np.linalg.norm(P[x + 1:y] - P[x] * (1 - t) - P[y] * t, axis=1) * px[x + 1:y]
        i = int(e.argmax())
        if e[i] > KEEP:
            i += x + 1
            keep.append(i)
            todo += [(x, i), (i, y)]
    return np.sort(keep)


def threads(g, P):
    """飞着的线。"""
    import scene
    r, bits, total, count = np.random.default_rng(5), {}, 0, 0
    for name, q in P.items():
        if not name.startswith('黑线_') or name == '黑线_地':
            continue
        tied, near = name in scene.TIED, any(x in name for x in scene.NEAR_SIDE)
        for m, mat in q.meshes:
            for C, w in lines(m) if m.n else ():
                k = thin(C, np.maximum(dense(C, '图'), dense(C, '侧', near)))
                s = np.r_[0, np.linalg.norm(np.diff(C, axis=0), axis=1).cumsum()]
                u = (s / s[-1])[k]
                C, w, S = C[k], w[k], s[-1]
                t = np.gradient(C, axis=0) if len(C) > 1 else C
                t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
                sway = np.sin(math.pi * u) * .55 if tied else u ** 1.6 * min(1, S / 8)
                v = (INK[mat] * r.uniform(.88, 1.12)) / 10
                n = len(C)
                i = np.arange(n - 1) * 2
                bits.setdefault(('近' if near else '余', int(C[:, 0].mean() // (2 * ZONE))), []).append((
                    np.repeat(C, 2, 0), np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)]),
                    np.stack([np.repeat(w * 10, 2), np.tile([0., 1.], n)], 1), np.repeat(t, 2, 0), np.c_[np.full((2 * n, 3), v) * [.985, 1, 1.03], np.repeat(sway, 2)]))
                count += 1
    for (kind, z), b in sorted(bits.items()):
        V, T, U = merge([x[:3] for x in b])
        g.add(f'{kind}_线_{z}', '线', V, T, U, np.concatenate([x[3] for x in b]), np.concatenate([x[4] for x in b]))
        total += len(T)
    return count, total


def small(g, P):
    """灯火和飞屑。"""
    from lite import pieces
    n = 0
    for name, q in P.items():
        for m, mat in q.meshes:
            if mat not in ('火', '碎屑') or not m.n:
                continue
            V, T = tris(m)
            for M in q.at or [np.eye(4)]:
                W = V @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
                k, piece = pieces(W, T)
                c = np.stack([np.bincount(piece, W[:, a], k) for a in range(3)], 1) / np.bincount(piece, minlength=k)[:, None]
                uv = np.stack([c[piece, 0], np.random.default_rng(3).random(k)[piece]], 1)
                if mat == '碎屑':                                                                    # 比人更靠镜头的不要，免得老在人前头晃
                    ok = (c[:, 1] > p.LANE + .5)[piece[T[:, 0]]]
                    T = T[ok]
                g.add(f'余_{mat}_{n}', mat, W, T, uv)
                n += 1


def main():
    import scene
    g, P = Glb(), scene.gather(tone=False)
    a = surfaces(g)
    b = threads(g, P)
    small(g, P)
    g.save(sys.argv[1])
    print('烘好的面', a, ' 飞着的线', b[0], '根', b[1], '面  一共', sum(g.acc[m['primitives'][0]['indices']]['count'] for m in g.meshes) // 3, '面', len(g.nodes), '件', round((len(g.bin)) / 1e6, 1), 'MB')


if __name__ == '__main__':
    main()
