#!/usr/bin/env python3
"""压水光：dull.py 套名。清单里那一套写了 dull 才动它的贴图：
glint=x：逆光照过来，哪一点反出来的光会亮过 x，就把那一点磨糙到不超过。湿泥、湿石头的棱最容易冒一条一条的白，比人还抢眼（8.8 以上只留给火和刀光）；
    平躺的水皮不朝着光，照旧又滑又亮
floor=x：整件先糙到至少这么多，再单独磨那几点。大片的泥要写，不然磨过的跟没磨的一块一块分得出来
alb=(k, s)：固有色亮过 k 的那一截只留 s 成，淋了雨的石头面不发白
烘完跑一次，别对着同一份贴图跑两遍；cliffs.sh 里已经排在封后壳之前。--src：从另一处留着的原样贴图读"""
import argparse, json, os, struct, numpy as np
from PIL import Image
from make import read_sets
from lib import OUT
a = argparse.ArgumentParser(); a.add_argument('set'); a.add_argument('--out', default=os.path.join(OUT, 'kit')); a.add_argument('--src'); o = a.parse_args()
d = read_sets()[o.set].get('dull', {})
to = os.path.join(o.out, 'tex', o.set); src = os.path.join(o.src, o.set) if o.src else to
WET = 0.6                                                          # 看样台上水边的件湿成这样


def load(k): return np.asarray(Image.open('%s_%s' % (src if k != 'nor.png' else to, k)).convert('RGB'), np.float32) / 255


def save(k, x): Image.fromarray((x * 255 + 0.5).clip(0, 255).astype(np.uint8)).save('%s_%s' % (to, k), quality=95, subsampling=0)


def faces(name):
    """贴图上每一点在世界里朝哪儿：把三角铺回贴图上，朝向连贴图的凹凸一起算"""
    b = open(os.path.join(o.out, 'models', name + '.glb'), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; doc, blob = json.loads(b[20:20 + n]), b[28 + n:]
    TYPE, WIDE = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}, {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read(i):
        c = doc['accessors'][i]; w = doc['bufferViews'][c['bufferView']]
        return np.frombuffer(blob, TYPE[c['componentType']], c['count'] * WIDE[c['type']], w['byteOffset']).reshape(-1, WIDE[c['type']])
    bump = load('nor.png') * 2 - 1; H, W = bump.shape[:2]; out = np.zeros((H, W, 3), np.float32)
    for m in doc['meshes']:
        if m['name'].endswith('_shell'):
            continue
        p = m['primitives'][0]; t = p['attributes']; N, T, uv = read(t['NORMAL']), read(t['TANGENT']), read(t['TEXCOORD_0']) * [W, H]
        for f in read(p['indices']).reshape(-1, 3):
            q = uv[f]; lo = np.floor(q.min(0) - 1).astype(int).clip(0); hi = np.ceil(q.max(0) + 1).astype(int); hi = np.minimum(hi, [W, H])
            e1, e2 = q[1] - q[0], q[2] - q[0]; area = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(area) < 1e-6 or (hi <= lo).any():
                continue
            x, y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5 - q[0][0], np.arange(lo[1], hi[1]) + 0.5 - q[0][1])
            b1 = (x * e2[1] - y * e2[0]) / area; b2 = (y * e1[0] - x * e1[1]) / area; gap = 1.5 / max(np.sqrt(abs(area)), 1e-6)
            on = (b1 > -gap) & (b2 > -gap) & (b1 + b2 < 1 + gap)
            if not on.any():
                continue
            k = np.stack([1 - b1 - b2, b1, b2], -1)[on].astype(np.float32); nn = k @ N[f]; tt = k @ T[f][:, :3]
            r, c = np.nonzero(on); r += lo[1]; c += lo[0]; s = bump[r, c]
            out[r, c] = s[:, :1] * tt + s[:, 1:2] * np.cross(nn, tt) * T[f[0], 3] + s[:, 2:] * nn
    return out / np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-6)


def shine(n, r):
    """逆光照过来最亮能反出多少：光从背后来，左右各偏到六十度、高二十五到四十五度都试，取最亮的。算法和看样台的 surface.gdshaderinc 一样"""
    V = np.float32([0, 0.13, 0.99]); best = np.zeros(len(n), np.float32); a = np.maximum(r * r, 0.0008)
    nv = np.maximum(n @ V, 0.0001)
    for az in np.radians([-50, -33, -15, 0, 15, 33, 50]):
        for el in np.radians([26, 34, 42]):
            L = np.float32([np.sin(az) * np.cos(el), np.sin(el), -np.cos(az) * np.cos(el)]); h = L + V; h /= np.linalg.norm(h)
            nl, nh, m = np.clip(n @ L, 0, 1), np.clip(n @ h, 0, 1), 1 - float(L @ h)
            k = a / (1 - nh * nh + (nh * a) ** 2)
            best = np.maximum(best, nl * k * k * 0.31831 * 0.5 / np.maximum(2 * nl * nv * (1 - a) + (nl + nv) * a, 1e-4) * (0.04 + 0.62 * m ** 5))
    return best


if 'glint' in d or 'floor' in d:
    from scipy.ndimage import gaussian_filter
    x = load('arm.jpg').copy(); was_g = x[..., 1].copy(); x[..., 1] = np.maximum(was_g, d['floor'] + 0.35 * was_g) if 'floor' in d else was_g
if 'glint' in d:
    n = faces(o.set); on = np.abs(n).sum(2) > 0.5; n = n[on]; top = d['glint']
    g, b = x[..., 1][on], x[..., 2][on]; r, w = g.copy(), b.copy(); eff = lambda i=slice(None): r[i] * (1 - 0.58 * WET * w[i]); was = shine(n, eff()); i = np.nonzero(was > top)[0]
    for t in range(60):                                            # 一小步一小步磨糙；糙到头了还亮，就再晾干一点，够了就停
        if not len(i):
            break
        rough = r[i] < 0.90; r[i[rough]] += 0.02; w[i[~rough]] = np.maximum(w[i[~rough]] - 0.05, 0.0)
        i = i[(shine(n[i], eff(i)) > top) & (w[i] > 0.0)]
    for c, new, old in ((1, r, g), (2, w, b)):                     # 磨过的和没磨的当中化开几厘米，不然像撕破的纸
        step = np.zeros(x.shape[:2], np.float32); step[on] = new - old; soft = gaussian_filter(step, 4) * 1.6; x[..., c] = (x[..., c] + np.where(np.abs(step) > np.abs(soft), step, soft)).clip(0, 1)
    print('磨糙了 %.0f%% 的面；最亮的千分之一从 %.2f 到 %.2f' % ((r > g + 0.01).mean() * 100, np.percentile(was, 99.9), np.percentile(shine(n, x[..., 1][on] * (1 - 0.58 * WET * x[..., 2][on])), 99.9)))
if 'glint' in d or 'floor' in d:
    save('arm.jpg', x)
if 'alb' in d:
    x = load('alb.jpg'); m = x.max(2, keepdims=True); k, s = d['alb']; save('alb.jpg', x * np.where(m > k, (k + (m - k) * s) / np.maximum(m, 1e-6), 1.0))
print(o.set, '压过水光' if d else '不用压')
