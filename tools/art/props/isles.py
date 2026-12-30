"""出好模型以后收拾断茬上的碎渣：isles.py 目录 套名…　（枯树和藤用）
断口撕成一根根尖茬，网格粗，最细的地方会断开，剩几块指甲盖大的悬在半空，离旁边三五毫米。照函数把它们认出来，从 .glb 里去掉。
顺着扫出来的细枝、挨着地的、埋着的都不算。只改面的顺序表，点和贴图不动。"""
import sys, json, struct, ctypes as C, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from make import read_sets, Shape
F = np.ctypeslib.ndpointer(np.float32, flags='C')
KIND = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}


def loose(p, f, limb, most):
    """哪些面是悬着的碎渣：跟别处不连，点都落在粗的那层皮上，块头小"""
    u, inv = np.unique(np.round(p, 4), axis=0, return_inverse=True)
    j = inv.ravel()[f]
    k, lab = connected_components(coo_matrix((np.ones(len(j) * 2), (np.r_[j[:, 0], j[:, 1]], np.r_[j[:, 1], j[:, 2]])), shape=(len(u),) * 2), directed=False)
    n = np.bincount(lab)
    out, told = np.zeros(k, bool), []
    for c in np.flatnonzero((n >= 3) & (n <= most)):
        q = u[lab == c]
        if q[:, 1].min() < 0.02 or np.median([abs(limb(x)) for x in q[::max(1, len(q) // 12)]]) > 0.006:
            continue
        out[c] = True
        told.append('%d 点 %.0f 厘米' % (len(q), 100 * (q.max(0) - q.min(0)).max()))
    return out[lab[j[:, 0]]], told


def main(folder, names):
    sets = read_sets()
    for name in names:
        path = '%s/models/%s.glb' % (folder, name)
        b = bytearray(open(path, 'rb').read())
        n = struct.unpack('<I', b[12:16])[0]
        g, start = json.loads(b[20:20 + n]), 28 + n
        for piece, m in zip(sets[name]['pieces'], g['meshes']):
            s = Shape(piece['src'], False)
            s.L.grid_limb.argtypes = [C.c_float] * 4 + [C.c_int] * 3 + [F]
            o = np.zeros(1, np.float32)

            def limb(q):
                s.L.grid_limb(*[float(x) for x in q], .01, 1, 1, 1, o)
                return float(o[0])

            def read(i, wide):
                a = g['accessors'][i]
                v = g['bufferViews'][a['bufferView']]
                at = start + v.get('byteOffset', 0) + a.get('byteOffset', 0)
                return np.frombuffer(bytes(b[at:at + a['count'] * wide * np.dtype(KIND[a['componentType']]).itemsize]), KIND[a['componentType']]).reshape(-1, wide), a, v, at

            q = m['primitives'][0]
            p = read(q['attributes']['POSITION'], 3)[0]
            flat, a, v, at = read(q['indices'], 1)
            f = flat.reshape(-1, 3).astype(int)
            bad, told = loose(p, f, limb, 80)
            keep = f[~bad].astype(flat.dtype).tobytes()
            b[at:at + len(keep)] = keep
            a['count'], v['byteLength'] = int((~bad).sum() * 3), len(keep)
            print(m['name'], '去掉悬着的碎渣 %d 块，%d 个面，剩 %d 个面' % (len(told), bad.sum(), (~bad).sum()), told[:6])
        js = json.dumps(g, separators=(',', ':')).encode()
        js += b' ' * (-len(js) % 4)
        rest = bytes(b[20 + n:])
        with open(path, 'wb') as h:
            h.write(struct.pack('<4sII', b'glTF', 2, 20 + len(js) + len(rest)) + struct.pack('<I4s', len(js), b'JSON') + js + rest)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
