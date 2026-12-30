#!/usr/bin/env python3
"""只改深浅、不重烘：ruin_retone.py 名字
照模型的贴图坐标算出每个像素在石头上的哪儿，再按 TONE 里写的公式压暗、弄干。急着看深浅的时候用；看准了，同样的公式写进那件的 .cpp（own_paint），重烘出来就是对的。
写进去了的名字填进 BAKED：从那以后重烘的已经是压过的，再跑就压两回，所以不让跑。没写进去的每套也只许跑一回，改过的旁边留一个 _toned 记号。"""
import json, os, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage

KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit')
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def quarry(p):
    """没凿下来的磨盘：圆圈外头的石面压到四格上下，盘面留亮一点，沟不动"""
    up, east, near, on = np.array([.5417, .6428, .5417]), np.array([.7071, 0, -.7071]), np.array([.4545, -.7660, .4545]), np.array([.72, .08, .2288])
    v = p - np.array([0, .5, -.1]) - on
    lay, r = v @ up, np.hypot(v @ east, v @ near)
    face = step(-.110, -.060, lay) * step(.060, .030, lay)
    out = step(.462, .485, r)
    k, dry = 1 + face * (out * -.24 + (1 - out) * .04), face * (.75 + .20 * out)      # 颜色乘几；弄干几成（糙度往 0.92 拉，湿痕抹淡）
    g, w = np.array([.416, .8744, .2498]), p - np.array([1.68, .195, .60]); lay = w @ g                      # 摔成两半、翘起来的那半扇：湿断口正接着光，比圆圈还抢眼
    half = step(-.09, -.06, lay) * step(.16, .13, lay) * step(.52, .46, np.linalg.norm(w - lay[:, None] * g, axis=1)) * step(1.33, 1.40, p[:, 0])
    g, w = np.array([-.2005, .3008, .9323]), p - np.array([-.72, 1.10, .2305]); lay = w @ g                  # 左边掏走的那半个圆，里头的壁
    hole = step(.50, .44, np.linalg.norm(w - lay[:, None] * g, axis=1)) * step(.72, .80, p[:, 1])
    return k * (1 - .52 * half) * (1 - .36 * hole), np.maximum(dry, np.maximum(.90 * half, .65 * hole))


def sledge(p):
    """石头橇：方石头的顶面正接着光，湿亮的地方过了八格，压到五格半"""
    lay = p @ np.array([.3148, .8849, .3432]) - 1.0346
    k = step(-.075, -.035, lay) * step(.075, .055, lay) * step(-.42, -.34, p[:, 0]) * step(1.02, .94, p[:, 0]) * step(.52, .60, p[:, 1])
    m = piles(p, [(1.502, .073, .840, .17), (1.857, .045, .313, .13), (1.511, .031, 1.053, .10)])
    return (1 - .48 * k) * (1 - .42 * m), np.maximum(.80 * k, .85 * m)


def piles(p, stones):
    """散石头：正中在哪、多大（settled/ 里头写着）"""
    m = np.zeros(len(p))
    for x, y, z, r in stones: m = np.maximum(m, step(1.12 * r, .96 * r, np.linalg.norm(p - np.array([x, y, z]), axis=1)))
    return m


def winch(p):
    """绞盘：右边压着架子的那几块石头，湿亮的面过了八格"""
    m = piles(p, [(.940, .194, .062, .275), (1.599, .097, -.374, .215), (1.519, .069, .377, .185), (1.388, .070, .618, .185), (.611, .049, .852, .130)])
    return 1 - .28 * m, .75 * m


TONE = {'quarry': quarry, 'sledge': sledge, 'winch': winch}
BAKED = {'quarry', 'sledge', 'winch'}             # 公式已经写进 .cpp 的


def read(path):
    raw = open(path, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n]); B = raw[28 + n:]
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        t = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1', 5122: '<i2', 5120: 'i1'}[a['componentType']]
        x = np.frombuffer(B, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
        return x.astype(np.float64) / ({'<u2': 65535, 'u1': 255}.get(t, 1) if a.get('normalized') else 1)
    out = []
    for m in J['meshes']:
        for q in m['primitives']:
            out.append((acc(q['attributes']['POSITION']), acc(q['attributes']['TEXCOORD_0']), acc(q['indices']).astype(int).reshape(-1, 3)))
    return out


def where(path, size):
    """每个像素在哪儿（没人用的是 nan）"""
    P = np.full((size, size, 3), np.nan)
    for v, uv, f in read(path):
        for t in f:
            a, b, c = uv[t] * size - 0.5
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; w0 = 1 - w1 - w2
            ok = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
            P[Y[ok], X[ok]] = w0[ok][:, None] * v[t[0]] + w1[ok][:, None] * v[t[1]] + w2[ok][:, None] * v[t[2]]
    return P


if __name__ == '__main__':
    for name in sys.argv[1:]:
        if name in BAKED: sys.exit('%s 的公式已经写进 ruin_%s.cpp 了，直接 make.py 重烘就对，别再压一回' % (name, name))
        alb, arm, mark = (os.path.join(KIT, 'tex', 'zc_ruin_%s_%s' % (name, e)) for e in ('alb.jpg', 'arm.jpg', 'toned'))
        if os.path.exists(mark) and os.path.getmtime(mark) >= os.path.getmtime(alb): sys.exit('%s 已经压过一回了，重烘以后再来' % name)
        A, R = np.asarray(Image.open(alb).convert('RGB'), float) / 255, np.asarray(Image.open(arm).convert('RGB'), float) / 255; size = A.shape[0]
        P = where(os.path.join(KIT, 'models', 'zc_ruin_%s.glb' % name), size); has = ~np.isnan(P[:, :, 0])
        near = ndimage.distance_transform_edt(~has, return_distances=False, return_indices=True)                   # 边上多抹出去的几个像素跟着最近的走
        k, dry = TONE[name](P[near[0], near[1]].reshape(-1, 3)); k, dry = k.reshape(size, size), dry.reshape(size, size)
        lin = np.where(A <= .04045, A / 12.92, ((A + .055) / 1.055) ** 2.4) * k[:, :, None]
        A = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - .055); R[:, :, 1] += (.92 - R[:, :, 1]) * dry * (R[:, :, 1] < .92); R[:, :, 2] *= 1 - .85 * dry
        for path, x in ((alb, A), (arm, R)): Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=95, subsampling=0)
        open(mark, 'w').write('ok'); print('%s：压暗的像素 %.0f%%，最暗乘 %.2f' % (name, 100 * (k[has] < .95).mean(), k[has].min()))
