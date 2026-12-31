"""出好的模型自动查一遍毛病：audit.py [套名…]（不写就查 /tmp/taper-props/kit 里全部，二十几件三秒）
翻面 = 三角朝里翻了；碎渣 = 悬着的小碎块；开口 = 地面以上没封口的边（单独扫的细绳、叶子两头本来就开着，不算毛病）；侧水 = 水从侧面露出来，多半是水面比缸壁宽，从外头戳出来了。
数出来的地方不一定是错，照着坐标去看一眼。"""
import glob, json, os, struct, sys
import numpy as np
from PIL import Image

KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit')


def load(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); raw = b[28 + n:]

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        step = v.get('byteStride', 0) or k * np.dtype(t).itemsize
        return np.ndarray((a['count'], k), t, raw, at, (step, np.dtype(t).itemsize)).copy()
    for m in g['meshes']:
        for p in m['primitives']:
            yield m['name'], acc(p['attributes']['POSITION']), acc(p['attributes']['NORMAL']), acc(p['attributes']['TEXCOORD_0']), acc(p['indices']).reshape(-1, 3).astype(int), g['materials'][p['material']]['name'] if 'material' in p else None


def islands(J, n):
    boss = np.arange(n)

    def top(x):
        while boss[x] != x: boss[x] = boss[boss[x]]; x = boss[x]
        return x
    for t in J:
        a = top(t[0])
        for v in t[1:]:
            b = top(v)
            if a != b: boss[b] = a
    return np.array([top(t[0]) for t in J])


for path in ([os.path.join(KIT, 'models', n + '.glb') for n in sys.argv[1:]] or sorted(glob.glob(KIT + '/models/*.glb'))):
    set_ = os.path.basename(path)[:-4]
    for name, P, N, U, I, _ in load(path):
        _, same = np.unique(np.round(P * 20000).astype(np.int64), axis=0, return_inverse=True); same = same.ravel(); J = same[I]; n = J.max() + 1
        a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; f = np.cross(b - a, c - a); size = np.linalg.norm(f, axis=1); area = size / 2; f /= np.maximum(size, 1e-12)[:, None]; mid = (a + b + c) / 3
        soft = N[I].sum(1); up = mid[:, 1] > 0.012
        flip = np.where(((f * soft).sum(1) < 0) & (area > 10e-6) & up)[0]
        root = islands(J, n); bits = [np.where(root == r)[0] for r in np.unique(root)]; whole = len(bits)
        crumb = [mid[s].mean(0) for s in bits if area[s].sum() < 4e-4 and mid[s][:, 1].max() > 0.012]
        e, k = np.unique(np.sort(np.concatenate([J[:, [0, 1]], J[:, [1, 2]], J[:, [2, 0]]]), axis=1), axis=0, return_counts=True)
        k[e[:, 0] == e[:, 1]] = 2      # 两头是同一个点的边不算开口，那是缩成一点的废三角
        spot = np.zeros((n, 3)); spot[same] = P; edge = (spot[e[k == 1][:, 0]] + spot[e[k == 1][:, 1]]) / 2; edge = edge[edge[:, 1] > 0.012]
        water = np.zeros(0, int); arm = os.path.join(KIT, 'tex', set_ + '_arm.jpg')
        if os.path.exists(arm):
            R = np.asarray(Image.open(arm).convert('RGB')); h, w = R.shape[:2]; uv = np.clip((U[I].mean(1) * [w, h]).astype(int), 0, [w - 1, h - 1]); t = R[uv[:, 1], uv[:, 0]]
            water = np.where((t[:, 1] < 26) & (t[:, 2] > 240) & (f[:, 1] < 0.4) & (area > 8e-6) & up)[0]
        line = '%-18s 面 %6d　连成 %3d 块　翻面 %d　碎渣 %d　开口 %d　侧水 %d' % (name, len(I), whole, len(flip), len(crumb), len(edge), len(water))
        for word, at in (('翻面', mid[flip]), ('碎渣', crumb), ('侧水', mid[water])):
            if len(at): line += '　%s在 %s' % (word, ' '.join('(%.2f, %.2f, %.2f)' % tuple(q) for q in at[:3]))
        print(line)
