"""近景旁边摆一件真石头的扫描：从 Poly Haven（CC0）取一件，换成看样台能摆的 .glb 和贴图。
scan_model.py 名字 [2k] [出到哪]：默认出到 ~/.cache/taper-tools/scan_models/{models,tex}。底面中心在原点，米，y 朝上。
relief.py 也从这儿取东西：fetch 下载，read 读出点、法线、切线、贴图坐标、三角。"""
import json, os, struct, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HOME = os.environ.get('TAPER_SCAN_MODELS', os.path.expanduser('~/.cache/taper-tools/scan_models'))
KIND, WIDE = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}, {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def get(url):
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch'}), timeout=120).read()
        except Exception:
            if k == 3:
                raise


def fetch(name, res='2k', home=HOME):
    """下载一件，返回放在哪个文件夹、三张贴图各在哪"""
    raw = os.path.join(home, 'raw', name + '_' + res); os.makedirs(raw, exist_ok=True)
    g = json.loads(get('https://api.polyhaven.com/files/' + name))['gltf'][res]['gltf']
    files = {name + '.gltf': g['url'], **{k: v['url'] for k, v in g['include'].items()}}

    def one(k):
        p = os.path.join(raw, os.path.basename(k))
        if not os.path.exists(p):
            b = get(files[k]); open(p + '.part', 'wb').write(b); os.replace(p + '.part', p)
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(one, files))
    pick = lambda tag: next((os.path.join(raw, os.path.basename(k)) for k in g['include'] if tag in k), None)
    return raw, {'alb': pick('_diff_'), 'nor': pick('_nor_gl_'), 'arm': pick('_arm_')}


def read(raw, name):
    doc = json.load(open(os.path.join(raw, name + '.gltf'), encoding='utf8'))
    blob = [open(os.path.join(raw, os.path.basename(b['uri'])), 'rb').read() for b in doc['buffers']]

    def acc(i):
        a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]; k = WIDE[a['type']]; t = np.dtype(KIND[a['componentType']])
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', k * t.itemsize)
        b = np.frombuffer(blob[v['buffer']], 'u1')[o:o + s * (a['count'] - 1) + k * t.itemsize]
        return np.lib.stride_tricks.as_strided(b, (a['count'], k * t.itemsize), (s, 1)).copy().view(t).reshape(a['count'], k)
    P, N, T, U, F = [], [], [], [], []

    def walk(i, M):
        n = doc['nodes'][i]
        if 'matrix' in n:
            m = np.array(n['matrix']).reshape(4, 4).T
        else:
            x, y, z, w = n.get('rotation', [0, 0, 0, 1]); m = np.eye(4)
            m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * n.get('scale', [1, 1, 1])
            m[:3, 3] = n.get('translation', [0, 0, 0])
        M = M @ m
        if 'mesh' in n:
            for p in doc['meshes'][n['mesh']]['primitives']:
                a = p['attributes']; v = acc(a['POSITION']).astype(float); q = np.linalg.inv(M[:3, :3]).T
                nn = acc(a['NORMAL']) @ q.T; tt = acc(a['TANGENT']) if 'TANGENT' in a else np.tile([1.0, 0, 0, 1], (len(v), 1))
                F.append(acc(p['indices']).reshape(-1, 3).astype(np.uint32) + sum(len(x) for x in P)); P.append(v @ M[:3, :3].T + M[:3, 3]); N.append(nn / np.linalg.norm(nn, axis=1, keepdims=True)); T.append(np.concatenate([tt[:, :3] @ M[:3, :3].T, tt[:, 3:]], 1)); U.append(acc(a['TEXCOORD_0']))
        for c in n.get('children', []):
            walk(c, M)
    for i in doc['scenes'][doc.get('scene', 0)]['nodes']:
        walk(i, np.eye(4))
    return tuple(np.concatenate(x) for x in (P, N, T, U, F))


def main(name, res='2k', home=HOME):
    for d in ('models', 'tex'):
        os.makedirs(os.path.join(home, d), exist_ok=True)
    raw, tex = fetch(name, res, home)
    P, N, T, U, F = read(raw, name)
    lo, hi = P.min(0), P.max(0); P = P - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
    part = [x.astype(np.float32).tobytes() for x in (P, N, T, U)] + [F.tobytes()]; views, o = [], 0
    for x in part:
        views.append({'buffer': 0, 'byteOffset': o, 'byteLength': len(x)}); o += len(x)
    A = lambda v, t, n, k, **q: dict(bufferView=v, componentType=t, count=n, type=k, **q)
    out = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [{'name': name}], 'buffers': [{'byteLength': o}], 'bufferViews': views,
           'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TANGENT': 2, 'TEXCOORD_0': 3}, 'indices': 4, 'material': 0}]}],
           'accessors': [A(0, 5126, len(P), 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), A(1, 5126, len(P), 'VEC3'), A(2, 5126, len(P), 'VEC4'), A(3, 5126, len(P), 'VEC2'), A(4, 5125, F.size, 'SCALAR')]}
    j = json.dumps(out).encode(); j += b' ' * (-len(j) % 4); b = b''.join(part)
    open(os.path.join(home, 'models', name + '.glb'), 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(b), 0x004E4942) + b)
    for k, p in tex.items():
        if p:
            open(os.path.join(home, 'tex', '%s_%s.jpg' % (name, k)), 'wb').write(open(p, 'rb').read())
    print('%s　%d 个三角　宽 %.2f 高 %.2f 厚 %.2f 米　放在 %s' % (name, len(F), *(hi - lo), home))


if __name__ == '__main__':
    main(*sys.argv[1:4])
