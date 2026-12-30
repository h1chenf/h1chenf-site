"""先看一眼：不开引擎，几秒钟出一张，只为改形。光照着看样台那一盏（右后上方来的逆光），明暗是大概的，真要量还得进看样台。
peek.py 出.png zc_reed_a [zc_…] [--view 3.2] [--turn 0,60,-60] [--black] [--foot 0.12]
顺便数一数一屏里一个像素上叠了几层（layers：画过的像素次数 / 看得见的像素）。"""
import argparse, json, os, struct, sys
import numpy as np
import numba as nb
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import OUT, unit

SUN = unit(np.array([0.45, 0.55, -0.70]))              # 朝着光


def load(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g, blob = json.loads(b[20:20 + n]), b[28 + n:]
    kind = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}

    def get(i):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        x = np.frombuffer(blob, kind[a['componentType']], a['count'] * w, v.get('byteOffset', 0)).reshape(-1, w)
        return x.astype(np.float64) / (255.0 if a.get('normalized') else 1)
    out = []
    for m in g['meshes']:
        for p in m['primitives']:
            at = p['attributes']
            out.append(dict(name=m['name'], mat=g['materials'][p['material']]['name'], v=get(at['POSITION']), n=get(at['NORMAL']), uv=get(at['TEXCOORD_0']), t=get(at['TANGENT']),
                            col=get(at['COLOR_0']) if 'COLOR_0' in at else None, f=get(p['indices']).astype(int).reshape(-1, 3)))
    return out


@nb.njit(cache=True)
def raster(P, f, W, H):
    z = np.full((H, W), 1e9)
    tri = np.full((H, W), -1, np.int64)
    ba = np.zeros((H, W, 2))
    many = np.zeros((H, W), np.int32)
    for t in range(len(f)):
        a, b, c = P[f[t, 0]], P[f[t, 1]], P[f[t, 2]]
        x0, x1 = max(int(min(a[0], b[0], c[0])), 0), min(int(max(a[0], b[0], c[0])) + 1, W - 1)
        y0, y1 = max(int(min(a[1], b[1], c[1])), 0), min(int(max(a[1], b[1], c[1])) + 1, H - 1)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12:
            continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5, y + 0.5
                u = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den
                w = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den
                if u >= 0 and w >= 0 and u + w <= 1:
                    many[y, x] += 1
                    d = u * a[2] + w * b[2] + (1 - u - w) * c[2]
                    if d < z[y, x]:
                        z[y, x] = d
                        tri[y, x] = t
                        ba[y, x, 0], ba[y, x, 1] = u, w
    return tri, ba, many


def shot(meshes, tex, view, W, H, turn=0.0, tilt=0.055, foot=0.12, cx=0.0, black=False, ss=2, wet=0.5):
    W, H = W * ss, H * ss
    k = H / view
    a = np.radians(turn)
    R = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
    T = np.array([[1, 0, 0], [0, np.cos(tilt), -np.sin(tilt)], [0, np.sin(tilt), np.cos(tilt)]])
    M = T @ R
    img = np.zeros((H, W, 3))
    yy = np.linspace(1, 0, H)[:, None]
    img[:] = (0.115 + 0.05 * np.exp(-((yy - foot - 0.10) / 0.22) ** 2) - 0.055 * np.clip(yy - 0.35, 0, 1))[..., None] if not black else 0.34
    P, F, src, off = [], [], [], 0
    for i, m in enumerate(meshes):
        q = (m['v'] + m.get('at', 0)) @ M.T
        P.append(np.stack([W / 2 + (q[:, 0] - cx) * k, H * (1 - foot) - q[:, 1] * k, -q[:, 2]], 1))
        F.append(m['f'] + off)
        src.append(np.full(len(m['f']), i))
        off += len(q)
    P, F, src = np.concatenate(P), np.concatenate(F), np.concatenate(src)
    tri, ba, many = raster(P, F, W, H)
    hit = tri >= 0
    layers = many[hit].mean() if hit.any() else 0
    if black:
        img[hit] = 0.003
    else:
        att = {key: np.concatenate([m[key] if m[key] is not None else np.ones((len(m['v']), 4)) for m in meshes]) for key in ('n', 'uv', 't', 'col', 'v')}
        ft = F[tri[hit]]
        b = np.stack([ba[hit][:, 0], ba[hit][:, 1], 1 - ba[hit].sum(1)], 1)
        mix = lambda x: np.einsum('ij,ijk->ik', b, x[ft])
        n, uv, t, col = unit(mix(att['n'])), mix(att['uv']), mix(att['t']), mix(att['col'])
        n = unit(n + 0.0)
        bt = np.cross(n, t[:, :3]) * np.sign(t[:, 3:])
        which = src[tri[hit]]
        alb, nor, arm = [np.zeros((len(uv), 3)) for _ in range(3)]
        for i, m in enumerate(meshes):
            s = which == i
            maps = tex(m['mat'])
            for dst, im in zip((alb, nor, arm), maps):
                h, w = im.shape[:2]
                dst[s] = im[np.clip((uv[s, 1] * h).astype(int), 0, h - 1), np.clip((uv[s, 0] * w).astype(int), 0, w - 1)]
        tn = nor * 2 - 1
        n = unit(unit(t[:, :3]) * tn[:, :1] + bt * tn[:, 1:2] + n * tn[:, 2:])
        V = np.array([0, 0, 1.0]) @ M                    # 往镜头
        n = np.where((n @ V)[:, None] < 0, -n, n)
        fn = P[F[tri[hit], 1]] - P[F[tri[hit], 0]]
        y = alb @ [0.2126, 0.7152, 0.0722]
        damp = wet * arm[:, 2]
        ro = arm[:, 1] * (1 - 0.58 * damp)
        y = y * (1 - 0.48 * damp) * (0.35 + 0.65 * col[:, 3])
        nl = n @ SUN
        lit = 1.7 * (np.clip(nl, 0, 1) + 0.45 * np.clip(-nl, 0, 1)) / np.pi * 1.0
        sky = 0.085 * (0.6 + 0.4 * n[:, 1]) * arm[:, 0] * col[:, 3] * 1.7
        hv = unit(V + SUN)
        nh = np.clip(n @ hv, 0, 1)
        a2 = np.maximum(ro ** 2, 1e-3) ** 2
        D = a2 / (np.pi * (nh * nh * (a2 - 1) + 1) ** 2)
        spec = 1.7 * np.clip(nl, 0, 1) * D * 0.11 * 0.25 / np.maximum(np.clip(nl, 0, 1) * 0.5 + np.clip(n @ V, 0, 1) * 0.5, 0.15)
        img[hit] = (y * (lit * np.pi * 0.32 + sky * np.pi) + np.minimum(spec, 1.2) * col[:, 3])[:, None]
    img = img.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    return img, layers


def show(x):
    x = np.maximum(x, 0)
    y = x * (1 + x / 4.0) / (1 + x)
    y = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(np.maximum(y, 1e-9), 1 / 2.4) - 0.055)
    s = y * y * (3 - 2 * y)
    return (np.clip(y + (s - y) * 0.35, 0, 1) * 255 + 0.5).astype(np.uint8)


_maps = {}


def tex_from(folder):
    def get(name):
        if name not in _maps:
            rd = lambda k: np.asarray(Image.open(os.path.join(folder, '%s_%s' % (name, k))).convert('RGB'), float) / 255
            a = rd('alb.jpg')
            _maps[name] = (np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4), rd('nor.png'), rd('arm.jpg'))
        return _maps[name]
    return get


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('out'); a.add_argument('want', nargs='+'); a.add_argument('--view', type=float, default=3.2); a.add_argument('--turn', default='0')
    a.add_argument('--black', action='store_true'); a.add_argument('--foot', type=float, default=0.12); a.add_argument('--size', default='960,1080'); a.add_argument('--cx', type=float)
    a.add_argument('--kit', default=os.path.join(OUT, 'kit'))
    o = a.parse_args()
    W, H = map(int, o.size.split(','))
    cells = []
    for w in o.want:
        ms = load(os.path.join(o.kit, 'models', w + '.glb'))
        lo, hi = min(m['v'][:, 0].min() for m in ms), max(m['v'][:, 0].max() for m in ms)
        for t in map(float, o.turn.split(',')):
            im, layers = shot(ms, tex_from(os.path.join(o.kit, 'tex')), o.view, W, H, t, foot=o.foot, cx=(lo + hi) / 2 * np.cos(np.radians(t)) if o.cx is None else o.cx, black=o.black)
            cells.append(show(im))
            print('%s　转 %d 度　%d 面　叠 %.1f 层' % (w, t, sum(len(m['f']) for m in ms), layers))
    Image.fromarray(np.concatenate(cells, 1)).save(o.out)
