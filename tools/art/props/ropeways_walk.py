"""走的线：从烘好的吊桥、栈道模型上量出来的底数。半米一个弯，别直接铺成碰撞，他会绊住；房间里用 taper/rooms/film/walks.gd 的线，
是 tools/taper/film/walks.py 照这张表配的。改了模型、添了要走的件，先跑这个，再跑那个。样子会晃，碰撞不晃。
  ../.venv/bin/python ropeways_walk.py [模型文件夹] [出到哪个 .json]
每一座：line = 一串 (左右, 高低)，踩的面，照模型自己的原点；deck = 头一块板从哪儿起、末一块到哪儿；
holes = 中间板没了的地方从哪儿到哪儿（宽过 25 厘米才写）。
rock = 插进崖里的那几处 [左右, 高低, 多宽, 多高]，这几处后头的石头要留实；steps = 一级一级的踏步 [从哪儿, 到哪儿, 多高]。
梯子没有面，climb = 爬的那条线两头各在哪 (左右, 高低, 前后)，step = 一级大概多高。
zc_ladder_drop：climb 是放下来以后的；kick = 踢橛子上哪儿，land = 脚砸在哪儿。zc_ladder_well：climb 是吊着的那截，climb_b 是掉下来搭着的那截，原点在井底的地面。zc_shaft_pegs：rungs = 一根一根 [踩的那头从哪儿, 到哪儿, 多高, 前后]。
废梯井的件插进左右井壁里：wall = [左或右, 前后, 高低, 多宽, 多高]，井壁在 x = ±2。"""
import json, os, struct, sys, warnings
import numpy as np
from ropeways import OUT, SETS

import ropeways_sling, ropeways_gallery, ropeways_climb, ropeways_more, ropeways_third  # noqa: F401  件都登记在 SETS 里

HALF = {'zc_sling12': (6.0, .60), 'zc_sling8': (4.0, .35), 'zc_sling16': (8.0, .90)}
FLAT = {'zc_gallery_strut': (-2, 2, 0, 0), 'zc_gallery_chain': (-2, 2, 0, 0), 'zc_gallery_gap': (-2, 2, 0, 0), 'zc_gallery_head': (-1, 1, 0, 0), 'zc_gallery_up1': (-2, 2, 0, 1), 'zc_gallery_up2': (-2, 2, 0, 2),
        'zc_gallery_dn1': (-2, 2, 0, -1), 'zc_gallery_dn2': (-2, 2, 0, -2), 'zc_gallery_rest': (-2, 2, 0, 0), 'zc_gallery_rib': (-2, 2.4, 0, .06), 'zc_gallery_hang': (-2, 2, 0, -.03), 'zc_gallery_tail': (-1, 1, 0, 0),
        'zc_shaft_deck': (-2, .52, 0, 0), 'zc_shaft_tub': (-.88, .88, -.05, .13)}
SHAFT = ('zc_shaft_deck', 'zc_shaft_tub')
# 走的面拐来拐去的：先给个大概 [(左右, 高低)…]，再照模型量准；走的是窄板子，再写上板子正中在前后哪儿
BENT = {'zc_sling_float': [(-4.3, .06), (-2.45, -.03), (-1.0, -.40), (.4, -.37), (2.5, -.09), (3.2, -.08), (4.14, .07)], 'zc_gallery_crush': [(-2, 0, 0), (-1.9, .05, .10), (-.5, .42, .04), (-.15, .62, 0), (.3, .64, -.05), (.56, .62, -.16), (1.97, .06, -.10), (2, 0, 0)]}
WITH = {'zc_gallery_crush': ('zc_crush_rock',)}                              # 配着一起量的件
CLIMB = {'zc_ladder_log': dict(climb=[[.62, 0, 0], [-.62, 3.0, 0]], step=.36), 'zc_ladder_pole': dict(climb=[[0, 0, .15], [0, 4.0, -.75]], step=.35), 'zc_ladder_iron': dict(climb=[[0, 0, .17], [0, 4.0, .17]], step=.32), 'zc_ladder_rope': dict(climb=[[0, -6.0, .10], [0, 0, .05]], step=.38),
         'zc_ladder_drop': dict(climb=[[1.10, -4.0, .88], [.21, 0, -.20]], step=.36, kick=[-2.46, .20, -.36], land=[1.10, -4.0, .88]),
         'zc_shaft_rope': dict(climb=[[.86, -7.7, 0], [.86, -.6, 0]], step=.52),
         'zc_shaft_pegs': dict(rungs=[[-2.0, -1.32, 2.16, .15], [-2.0, -1.38, 2.69, -.19], [-2.45, -2.00, 3.27, .05], [-2.42, -1.74, 3.42, .20], [-2.3, -1.34, 3.86, -.17], [-2.22, -1.34, 4.31, .17], [-2.0, -1.40, 4.82, -.09]]),
         'zc_ladder_well': dict(climb=[[1.00, 3.70, -.36], [1.40, 7.0, -.50]], step=.33, climb_b=[[2.39, 1.27, -.34], [3.44, 4.56, -.75]]),
         'zc_shaft_ladder': dict(climb=[[0, 0, 0], [0, 5.6, -.35]], step=.38, gap=[1.75, 3.45])}


def read(path, ropes=True):
    """glb 里所有的三角（带骨架的就是静止时的样子）。ropes = 假：绳子、铁链不要（点色的绿、蓝不是 0 的）"""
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
            f = arr(p['indices']).ravel().astype(int).reshape(-1, 3)
            if not ropes and 'COLOR_0' in p['attributes']:
                f = f[arr(p['attributes']['COLOR_0'])[f][:, :, 1:3].max((1, 2)) == 0]
            out.append(arr(p['attributes']['POSITION'])[f])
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
    mid, wide = lambda x: 0, (-.30, -.15, 0, .15, .30)
    if name in BENT:
        q = np.array(BENT[name]); x0, x1, want = q[0, 0], q[-1, 0], lambda x: float(np.interp(x, q[:, 0], q[:, 1]))
        if q.shape[1] > 2:
            mid, wide = lambda x: float(np.interp(x, q[:, 0], q[:, 2])), (-.10, -.05, 0, .05, .10)
    elif name in HALF:
        S, drop = HALF[name]
        x0, x1, want = -S, S, lambda x: -drop * (1 - min(abs(x) / S, 1) ** 2)
    else:
        x0, x1, y0, y1 = FLAT[name]
        want = lambda x: y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    T = T[n[:, 1] > .35 * np.linalg.norm(n, axis=1)]
    xs = np.arange(x0 + .02, x1, .04)
    room = .34 if name in ('zc_gallery_up2', 'zc_gallery_dn2') else .22
    lo, hi = T[:, :, 0].min(1), T[:, :, 0].max(1)
    y = np.array([np.nanmedian([top_at(T[(lo <= x) & (hi >= x)], x, mid(x) + z, want(x) - room, want(x) + room) for z in wide]) for x in xs])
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
    step = .2 if name == 'zc_gallery_crush' else .5
    px = np.arange(x0, x1 + .01, step)                                       # 板高低不平，半米取一个点，取附近的中间数，走起来不磕；翻石头那段拐得急，取密些
    px = np.append(px, x1) if x1 - px[-1] > .05 else px
    py = [float(np.median(y[np.abs(xs - x) < .64 * step])) for x in px]
    return [[round(float(a), 2), round(b, 3)] for a, b in zip(px, py)], deck, holes


def treads(T, rise=2):
    """一级一级的踏步：[从哪儿, 到哪儿, 多高]。rise = 从左到右升多少（往下走就是负的）"""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    T = T[n[:, 1] > .8 * np.linalg.norm(n, axis=1)]
    xs = np.arange(-1.99, 2, .02)
    y = np.array([np.nanmedian([top_at(T, x, z, (x + 2) / 4 * rise - .4, (x + 2) / 4 * rise + .4) for z in (-.3, -.1, .1, .3)]) for x in xs])
    out, i = [], 0
    while i < len(xs):
        k = i + 1
        while k < len(xs) and abs(y[k] - y[k - 1]) < .025:
            k += 1
        if k - i > 4 and not np.isnan(y[i]):
            out.append([round(float(xs[i]) - .01, 2), round(float(xs[k - 1]) + .01, 2), round(float(np.median(y[i:k])), 2)])
        i = k
    return out


def rock(T, face):
    """穿过崖面（z = face）的那几处：在那个深浅切一刀，挨着的算一处"""
    a = T[(T[:, :, 2].min(1) < face) & (T[:, :, 2].max(1) > face)]
    q = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        p0, p1 = a[:, i], a[:, j]
        m = (p0[:, 2] - face) * (p1[:, 2] - face) < 0
        t = ((face - p0[m, 2]) / (p1[m, 2] - p0[m, 2]))[:, None]
        q.append((p0[m] + (p1[m] - p0[m]) * t)[:, :2])
    q = np.concatenate(q) if q else np.zeros((0, 2))
    out, left = [], np.ones(len(q), bool)
    while left.any():
        near = np.zeros(len(q), bool)
        near[np.flatnonzero(left)[0]] = True
        while True:
            k = left & ~near & (np.abs(q[:, None] - q[near][None]).max(2).min(1) < .07)
            if not k.any():
                break
            near |= k
        left &= ~near
        lo, hi = q[near].min(0), q[near].max(0)
        if (hi - lo).max() > .03:
            out.append([*lo, *hi])
    i = 0
    while i < len(out):                                                      # 隔不到一巴掌的并成一处，零碎的不要：后头留实石头的人只要知道大概哪一块
        k = next((k for k in range(i + 1, len(out)) if max(out[i][0] - out[k][2], out[k][0] - out[i][2], out[i][1] - out[k][3], out[k][1] - out[i][3]) < .09), None)
        if k is None:
            i += 1
            continue
        b, a = out.pop(k), out[i]
        out[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
        i = 0
    return sorted([round(float(v), 2) for v in ((a + c) / 2, (b + d) / 2, c - a, d - b)] for a, b, c, d in out if max(c - a, d - b) > .10)


if __name__ == '__main__':
    warnings.simplefilter('ignore')
    src = sys.argv[1] if len(sys.argv) > 1 else OUT + '/kit/models'
    out = {}
    for name in SETS:
        if name in CLIMB:
            out[name] = dict(CLIMB[name])
            if name == 'zc_ladder_iron' and os.path.exists('%s/%s.glb' % (src, name)):
                out[name]['rock'] = rock(read('%s/%s.glb' % (src, name), False), -.03)
        elif name in HALF or name in FLAT or name in BENT:
            if not os.path.exists('%s/%s.glb' % (src, name)):
                continue
            T = np.concatenate([read('%s/%s.glb' % (src, n)) for n in (name, *WITH.get(name, ()))])
            l, d, h = line(name, T)
            out[name] = dict(line=l, deck=d, holes=h)
            W = read('%s/%s.glb' % (src, name), False)
            if name in SHAFT:
                out[name]['wall'] = [[side, *r] for side, x in (('左', -2.0), ('右', 2.0)) for r in rock(W[:, :, [2, 1, 0]], x)]
            elif name in FLAT or name == 'zc_gallery_crush':
                out[name]['rock'] = rock(W, -1.36)
            if name in ('zc_gallery_up2', 'zc_gallery_dn2'):
                out[name]['steps'] = treads(T, 2 if name.endswith('up2') else -2)
    s = '{\n' + ',\n'.join('  %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in out.items()) + '\n}\n'
    (open(sys.argv[2], 'w').write(s) if len(sys.argv) > 2 else print(s))
