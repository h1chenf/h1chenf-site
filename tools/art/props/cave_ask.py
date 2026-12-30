#!/usr/bin/env python3
"""看样图上不对劲的地方先问清楚是什么，再决定改不改石头。
cave_ask.py 图.png …　　　　　　　　　　　一屏里黑（1 格以下）占几成、过 6.5 和过 8 的亮点有多少（地底：黑不过六成五，过 8 的只留给火）
cave_ask.py stage/specs/清单.json 镜头名 x,y [x,y…] [--beam 第几盏灯]
　　图上那一点（1920×1080 的像素）是哪件、在哪儿、面朝哪；那盏灯照不照得到，让谁挡了。露天的不写 --beam，问的是太阳。
　　它说照得到、图上却是一块边角很利的死黑：是垫在后头的黑石头戳出来了，挪垫的，别改石头。"""
import json, math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit', 'models')
TOWARD_SUN = np.array([0.45, 0.55, -0.70])                    # 跟 stage/main.gd 的 KEY_DIR 反过来


def tally(files):
    from PIL import Image
    for f in files:
        a = np.asarray(Image.open(f).convert('L'), float) / 25.5
        print('%s　黑 %.0f%%　1 到 2 %.0f%%　过 6.5 %.2f%%　过 8 %.3f%%　最亮 %.1f' % (os.path.basename(f), 100 * (a < 1).mean(), 100 * ((a >= 1) & (a < 2)).mean(), 100 * (a > 6.5).mean(), 100 * (a > 8).mean(), np.percentile(a, 99.99)))


def meshes(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 28 + n

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(b, t, a['count'] * k, o + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    for m in g['meshes']:
        p = m['primitives'][0]
        yield m['name'], acc(p['attributes']['POSITION']).astype(float), acc(p['indices']).reshape(-1, 3).astype(int)


def ask(spec, shot, spots, beam):
    import bpy                                               # noqa: F401　先载它，mathutils 才找得着
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d = json.load(open(spec)); s = next(q for q in d['shots'] if q['name'] == shot)
    V, T, who, names = [], [], [], []
    base = 0
    for it in d['items']:
        if it.get('water') or not it['glb'].startswith('@MODELS@/') or it.get('yaw') or it.get('scale', 1) != 1:          # 转过、放大过的先不管
            continue
        for name, v, f in meshes(os.path.join(KIT, it['glb'].split('/')[-1])):
            V.append(v + np.array(it.get('at', [0, 0, 0]), float)); T.append(f + base); who += [len(names)] * len(f); names.append(name); base += len(v)
    tree = BVHTree.FromPolygons([Vector(p) for p in np.concatenate(V)], [tuple(map(int, t)) for t in np.concatenate(T)], epsilon=0.0)
    view, at, tilt = s.get('view', 10.5), s.get('at', [0, 0, 0]), s.get('tilt', 0.055)
    dist = view * 0.5 / math.tan(math.radians(s.get('fov', 20)) / 2)
    c = Vector((at[0], at[1] + view * (0.5 - s.get('foot', 0.30)), at[2] if len(at) > 2 else 0.0))
    eye, up = c + Vector((0, math.sin(tilt), math.cos(tilt))) * dist, Vector((0, math.cos(tilt), -math.sin(tilt)))
    lamp = Vector(d['air']['beams'][beam]['from']) if beam is not None else None
    for a in spots:
        x, y = map(float, a.split(','))
        ray = (c + Vector(((x - 960) / 1080 * view, 0, 0)) + up * ((540 - y) / 1080 * view) - eye).normalized()
        p, n, i, _ = tree.ray_cast(eye, ray)
        if p is None:
            print(a, '后头是空的'); continue
        to = (lamp - p) if lamp else Vector(TOWARD_SUN) * 60
        far = to.length; to.normalize()
        q, _, j, r = tree.ray_cast(p + n * 0.01 + to * 0.02, to, far)
        print('%s　%s　在 %.2f %.2f %.2f　面朝 %.2f %.2f %.2f　迎着光 %.2f　%s' % (a, names[who[i]], *p, *n, n.dot(to), '照得到' if q is None else '%s 挡了，隔 %.2f 米' % (names[who[j]], r)))


if __name__ == '__main__':
    a = sys.argv[1:]
    beam = int(a.pop(a.index('--beam') + 1)) if '--beam' in a else None
    a = [x for x in a if x != '--beam']
    if not a:
        print(__doc__)
    elif a[0].endswith('.json'):
        ask(a[0], a[1], a[2:], beam)
    else:
        tally(a)
