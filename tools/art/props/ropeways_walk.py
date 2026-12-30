"""走的线：从烘好的吊桥、栈道模型上量出来，给摆房间的人放碰撞用。样子会晃，碰撞照这条线，不晃。
  ../.venv/bin/python ropeways_walk.py [模型文件夹] [出到哪个 .json]
每一座：line = 一串 (左右, 高低)，踩的面，照模型自己的原点；deck = 头一块板从哪儿起、末一块到哪儿；
holes = 中间板没了的地方从哪儿到哪儿（宽过 25 厘米才写）。
梯子没有面，climb = 爬的那条线两头各在哪 (左右, 高低, 前后)，step = 一级大概多高。"""
import json, struct, sys, warnings
import numpy as np
from ropeways import OUT, SETS

import ropeways_sling, ropeways_gallery, ropeways_climb                      # noqa: F401  件都登记在 SETS 里

HALF = {'zc_sling12': (6.0, .60), 'zc_sling8': (4.0, .35), 'zc_sling16': (8.0, .90)}
FLAT = {'zc_gallery_strut': (-2, 2, 0, 0), 'zc_gallery_chain': (-2, 2, 0, 0), 'zc_gallery_gap': (-2, 2, 0, 0), 'zc_gallery_head': (-1, 1, 0, 0), 'zc_gallery_up1': (-2, 2, 0, 1), 'zc_gallery_up2': (-2, 2, 0, 2)}
CLIMB = {'zc_ladder_log': dict(climb=[[.62, 0, 0], [-.62, 3.0, 0]], step=.36), 'zc_ladder_pole': dict(climb=[[0, 0, .15], [0, 4.0, -.75]], step=.35), 'zc_ladder_iron': dict(climb=[[0, 0, .17], [0, 4.0, .17]], step=.32), 'zc_ladder_rope': dict(climb=[[0, -6.0, .10], [0, 0, .05]], step=.38)}


def read(path):
    """glb 里所有的三角，照节点摆好（带骨架的就是静止时的样子）"""
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    j, base = json.loads(b[20:20 + n]), 20 + n + 8

    def arr(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        return np.frombuffer(b, t, a['count'] * w, base + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    out = []
    for m in j['meshes']:
        for p in m['primitives']:
            out.append(arr(p['attributes']['POSITION'])[arr(p['indices']).ravel().astype(int)].reshape(-1, 3, 3))
    return np.concatenate(out).astype(float)


def top_at(T, x, z, lo, hi):
    """从上往下看，(x, z) 这一点踩着多高；只认 lo 到 hi 之间朝上的面"""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d
    v = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
    ok = (u >= 0) & (v >= 0) & (u + v <= 1)
    y = u[ok] * a[ok, 1] + v[ok] * b[ok, 1] + (1 - u[ok] - v[ok]) * c[ok, 1]
    y = y[(y > lo) & (y < hi)]
    return y.max() if len(y) else np.nan


def line(name, T):
    if name in HALF:
        S, drop = HALF[name]
        x0, x1, want = -S, S, lambda x: -drop * (1 - min(abs(x) / S, 1) ** 2)
    else:
        x0, x1, y0, y1 = FLAT[name]
        want = lambda x: y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    T = T[n[:, 1] > .35 * np.linalg.norm(n, axis=1)]
    xs = np.arange(x0 + .02, x1, .04)
    room = .30 if name == 'zc_gallery_up2' else .22
    lo, hi = T[:, :, 0].min(1), T[:, :, 0].max(1)
    y = np.array([np.nanmedian([top_at(T[(lo <= x) & (hi >= x)], x, z, want(x) - room, want(x) + room) for z in (-.30, -.15, 0, .15, .30)]) for x in xs])
    holes, i = [], 0
    while i < len(xs):
        k = i
        while k < len(xs) and np.isnan(y[k]):
            k += 1
        if i and k < len(xs) and xs[k] - xs[i] > .25:
            holes.append([round(float(xs[i]) - .02, 2), round(float(xs[k]) - .02, 2)])
        i = max(k, i + 1)
    ok = ~np.isnan(y)
    deck = [round(float(xs[ok][0]) - .02, 2), round(float(xs[ok][-1]) + .02, 2)]
    y = np.interp(xs, xs[ok], y[ok])
    if name == 'zc_gallery_up2':                                            # 一级一级的，照原样给
        keep = np.r_[True, np.abs(np.diff(y)) > .03, True][:len(xs)] | np.r_[np.abs(np.diff(y)) > .03, True]
        return [[round(float(a), 2), round(float(b), 3)] for a, b in zip(xs[keep], y[keep])], deck, holes
    step = .5
    px = np.arange(x0, x1 + .01, step)                                       # 板高低不平，半米取一个点，取附近的中间数，走起来不磕
    py = [float(np.median(y[np.abs(xs - x) < .32])) for x in px]
    return [[round(float(a), 2), round(b, 3)] for a, b in zip(px, py)], deck, holes


if __name__ == '__main__':
    warnings.simplefilter('ignore')
    src = sys.argv[1] if len(sys.argv) > 1 else OUT + '/kit/models'
    out = {}
    for name in SETS:
        if name in CLIMB:
            out[name] = CLIMB[name]
        elif name in HALF or name in FLAT:
            try:
                l, d, h = line(name, read('%s/%s.glb' % (src, name)))
            except FileNotFoundError:
                continue
            out[name] = dict(line=l, deck=d, holes=h)
    s = '{\n' + ',\n'.join('  %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in out.items()) + '\n}\n'
    (open(sys.argv[2], 'w').write(s) if len(sys.argv) > 2 else print(s))
