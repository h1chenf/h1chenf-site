#!/usr/bin/env python3
"""往做好的件里塞一个挡光的芯子：core.py zc_step_ledge_up [--out 文件夹]（不写就是 kit）
只从前头看的件，背面为了省面数去掉了。逆光从后头钻进空壳，前脸上那些窄窄的沿就漏出一丝亮；壳子自己离沿太近，落在影子的偏差里，挡不住。
所以在离表皮十来厘米深的地方放一个粗粗的、封了口的芯子（几百个三角，外头永远看不见），光就进不来。
sets/ 里给那一件写 core=几百，make.py 出的时候就带上；已经出好的 glb 用这个脚本补，贴图不用重烘。
--veil：石板路另有一种漏法。石板一排一排，当中那条缝通到底，太阳从缝里钻下去，路沿底下那条黑里就亮一块，比天还亮。
路面底下每隔十厘米竖一片背朝镜头的薄片（镜头看不见，太阳那边看得见，所以照样投影子），光进了缝走不出十厘米。只竖在上头有石板盖着的地方，缺了石板的口子照旧亮着。
sets/ 里写 veil=True；出好的 glb 跑 core.py 名字… --veil，再跑一回是换掉上一回的，不会越加越多。"""
import json, os, struct, sys
import numpy as np
from lib import Shape, write_glb, OUT


def core(s, p, inset=0.13, step=0.055):
    """返回 (点, 三角)，坐标跟形状函数里一样（没挪过）"""
    import fast_simplification as fs
    from skimage.measure import marching_cubes
    lo, hi = s.lo.copy(), s.hi.copy()
    for k, (a, b) in (p.get('window') or {}).items():
        lo[k], hi[k] = a, b
    n = np.ceil((hi - lo) / step).astype(int) + 1
    n = np.maximum(n, 3)
    h = float(((hi - lo) / (n - 1)).max())                      # 三个方向得一样密，格子大的那边多伸出去一点，下面再裁回来
    n = np.floor((hi - lo) / h + 1e-4).astype(int) + 1
    o = lo + ((hi - lo) - (n - 1) * h) / 2
    g = np.zeros(int(np.prod(n)), np.float32)
    ask = s.L.grid_limb if p.get('thick') or p.get('wet') else s.L.grid
    ask.argtypes = s.L.grid.argtypes
    ask(*[float(x) for x in o], h, int(n[0]), int(n[1]), int(n[2]), g)
    if g.min() > -inset:                                        # 路和石阶的格子里头，深过八厘米就不往下记了：那就放在八成深的地方
        inset = -0.80 * float(g.min())
    g = np.pad(g.reshape(n[2], n[1], n[0]) + inset, 1, constant_values=1e-3)      # 外头补一圈，框切开的地方封上口
    if g.min() >= 0:
        return None
    v, f, _, _ = marching_cubes(g, 0.0)
    v = ((v[:, ::-1] - 1) * h + o).astype(np.float32)
    v = np.clip(v, lo, hi).astype(np.float32)
    f = f[:, ::-1].astype(np.int32)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
        f = f[:, ::-1].copy()
    v, f = fs.simplify(v, f, target_count=int(p['core']), agg=5)
    v, f = np.asarray(v, np.float32), np.asarray(f, np.int32)
    def deep(q):                                                 # 这几个点离表皮多深（负的在里头）
        d = np.zeros(len(q), np.float32); q = q.astype(np.float32)
        for i in range(len(q)):
            ask(*[float(x) for x in q[i]], 1e-3, 1, 1, 1, d[i:i + 1])
        return d
    for _ in range(6):                                           # 减面以后有几处会戳到外头来：点和面当中都量一遍，浅的顺着往里推
        q = np.concatenate([v, v[f].mean(1)]); d = deep(q); bad = np.where(d > -0.02)[0]
        if not len(bad):
            break
        g = np.stack([deep(q[bad] + np.float32(e)) - deep(q[bad] - np.float32(e)) for e in np.eye(3) * 0.006], 1)
        g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
        push = np.zeros_like(v); hit = np.zeros(len(v), np.float32)
        for b, n_ in zip(bad, g):
            for k in ([b] if b < len(v) else f[b - len(v)]):
                push[k] -= n_ * (d[b] + 0.03); hit[k] += 1
        v = np.clip(v + push / np.maximum(hit, 1)[:, None], lo, hi).astype(np.float32)
    q = np.concatenate([v, v[f].mean(1)]).astype(np.float32); d = deep(q)
    edge = np.any((q <= lo + 1e-3) | (q >= hi - 1e-3), 1)
    print('    芯子：%d 个三角，最浅的地方离表皮 %.1f 厘米' % (len(f), -100 * d[~edge].max()))
    for x0, x1, y, z0, z1 in p.get('shade', ()):                 # 两排石板当中那条缝是真通到底的，芯子够不着：贴着缝底横一片朝上的，光就下不去
        v, f = np.concatenate([v, np.float32([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]])]), np.concatenate([f, np.int32([[0, 2, 1], [0, 3, 2]]) + len(v)])
    return v, f


DEEP, STEP = -0.80, 0.10                                         # 薄片往下到哪儿；前后隔多远一片


def veil(m, gap=13):
    """m 是挪好了的一件（左右 -2 到 2，路面 y 0）。回来 (点, 三角)：上头有石板盖着的地方，底下竖一排一排背朝镜头的薄片。
    gap 厘米：窄过它的缝当是盖着的；宽的是缺了石板的口子，敞着，亮该亮的"""
    from scipy import ndimage as nd
    G = 0.01; x0, z0, nx, nz = -2.0, -0.32, 400, 138
    T = m['v'][m['f']].astype(np.float64); nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(nn, axis=1) / 2
    R = np.random.default_rng(7); k = int(min(1_500_000, ar.sum() * 1e4 * 5)); i = R.choice(len(T), k, p=ar / ar.sum()); a, b = R.random(k), R.random(k); q = a + b > 1; a[q], b[q] = 1 - a[q], 1 - b[q]
    P = T[i, 0] + a[:, None] * (T[i, 1] - T[i, 0]) + b[:, None] * (T[i, 2] - T[i, 0])
    u, w = np.floor((P[:, 0] - x0) / G).astype(int), np.floor((P[:, 2] - z0) / G).astype(int); ok = (u >= 0) & (u < nx) & (w >= 0) & (w < nz)
    top = np.full((nx, nz), -9.0); np.maximum.at(top, (u[ok], w[ok]), P[ok, 1])
    gap = int(gap) | 1; lid = nd.binary_closing(np.pad(top > -0.085, gap, mode='edge'), np.ones((gap, gap)))[gap:-gap, gap:-gap]
    V, F = [], []
    for z in np.arange(-0.12, 0.985, STEP):
        edge = np.flatnonzero(np.diff(np.pad(lid[:, int((z - z0) / G)], 1).astype(int)))
        for s, e in zip(edge[::2], edge[1::2]):
            if e - s >= 4:
                a, b, h = x0 + s * G, x0 + e * G, -0.10; n = len(V)
                V += [[a, DEEP, z], [b, DEEP, z], [b, h, z], [a, h, z]]; F += [[n, n + 2, n + 1], [n, n + 3, n + 2]]
    return np.float32(V).reshape(-1, 3), np.int32(F).reshape(-1, 3)


def bare(m):
    """把以前竖的薄片去掉：四个点一组，都在 DEEP 那么深、朝向写的是 0,0,-1"""
    k = int((np.abs(m['n'] - np.float32([0, 0, -1])).max(1) < 1e-4)[::-1].argmin())                  # 薄片总在最后头，朝向正好是 0,0,-1
    if not k:
        return m
    n = len(m['v']) - k
    return dict(m, **{i: m[i][:n] for i in ('v', 'n', 'uv', 't') if i in m}, f=m['f'][(m['f'] < n).all(1)])


def with_core(m, got, shift, face=(0, 1, 0)):
    """m = make.py 里那一件的 dict(v, n, t, uv, f)"""
    v, f = got
    k = len(m['v'])
    v = v + np.float32(shift)
    n = np.tile(np.float32(face), (len(v), 1))
    out = dict(m, v=np.concatenate([m['v'], v]).astype(np.float32), n=np.concatenate([m['n'], n]).astype(np.float32), f=np.concatenate([m['f'], f + k]).astype(np.int32),
               uv=np.concatenate([m['uv'], np.tile(m['uv'][:1], (len(v), 1))]).astype(np.float32))
    if 't' in m:
        out['t'] = np.concatenate([m['t'], np.tile(np.float32([1, 0, 0, 1]), (len(v), 1))]).astype(np.float32)
    return out


def read(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    doc, blob = json.loads(b[20:20 + n]), b[20 + n + 8:]
    kind = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
    wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    def get(i):
        a = doc['accessors'][i]; w = doc['bufferViews'][a['bufferView']]
        return np.frombuffer(blob, kind[a['componentType']], a['count'] * wide[a['type']], w.get('byteOffset', 0)).reshape(a['count'], -1)
    out = []
    for m in doc['meshes']:
        q = m['primitives'][0]; at = q['attributes']
        d = dict(v=get(at['POSITION']), n=get(at['NORMAL']), uv=get(at['TEXCOORD_0']), f=get(q['indices']).reshape(-1, 3).astype(np.int32))
        if 'TANGENT' in at:
            d['t'] = get(at['TANGENT'])
        out.append((m['name'], d))
    return doc['materials'][0]['name'], out


if __name__ == '__main__':
    from make import read_sets
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    root = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(OUT, 'kit')
    names = [n for n in names if n != root]
    S = read_sets()
    for name in names:
        path = os.path.join(root, 'models', name + '.glb')
        mat, got = read(path)
        if '--veil' in sys.argv:
            new, k = [], 0; gap = S[name]['pieces'][0].get('veil') or 13; gap = 13 if gap is True else gap
            for n, m in got:
                c = veil(bare(m), gap); k += len(c[1]); new.append((n, with_core(bare(m), c, [0, 0, 0], (0, 0, -1)) if len(c[1]) else bare(m)))
            write_glb(path, mat, new)
            print(name, '底下竖了挡光的薄片', k, '个三角，一共', sum(len(m['f']) for _, m in new), '个')
            continue
        ps = S[name]['pieces']
        assert len(ps) == len(got), '这一套几块对不上，重出一回'
        new = []
        for p, (n, m) in zip(ps, got):
            p = dict(p, core=p.get('core', 500))
            c = core(Shape(p['src']), p)
            new.append((n, with_core(m, c, p.get('shift', [0, 0, 0])) if c else m))
        write_glb(path, mat, new)
        print(name, '补好了，一共', sum(len(m['f']) for _, m in new), '个三角')
