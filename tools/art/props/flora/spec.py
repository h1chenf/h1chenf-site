"""写看样台的清单：合照、涂黑一排、一件一件的近景。spec.py 会写到 ../stage/specs/flora_*.json"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
W = -0.34                                                        # 看样台里的水面
SWAY = dict(zc_lotus=0.35, zc_typha=0.8, zc_fern=0.6, zc_moss=0.3)      # 一样草多爱动


def plant(name, x, y, z, **k):
    q = dict(glb='@MODELS@/%s.glb' % name, tex='@TEX@', at=[round(x, 3), round(y, 3), round(z, 3)], plant=1)
    for a, b in SWAY.items():
        if name.startswith(a):
            q['sway'] = b
    if name.startswith('zc_moss'):
        del q['plant'], q['sway']
        q['moss'] = 1
    elif abs(y - W) < 0.03:                     # 站在水里的
        q['dip'] = 1
    return dict(q, **k)


def stone(piece, x, y, z, **k):
    return dict(dict(glb='@MODELS@/zc_stone.glb', piece=piece, tex='@TEX@', at=[x, y, z], damp=1, wet=0.45), **k)


def scan(file, piece, x, y, z, **k):
    return dict(dict(glb='@STOCK@/models/%s.glb' % file, mat=file, piece=piece, tex='@STOCK@/tex', at=[x, y, z], wet=0.5), **k)


def mossy(piece, x, y, z):
    return [stone(piece, x, y, z), plant('zc_moss_' + piece[3:], x, y, z)]


def write(name, items, shots, land=True):
    q = dict(items=items, shots=shots)
    if land:
        q['land'] = {'tex': '@STOCK@/tex'}
    p = os.path.join(HERE, '..', 'stage', 'specs', 'flora_%s.json' % name)
    with open(p, 'w', encoding='utf8') as h:
        json.dump(q, h, ensure_ascii=False, indent=1)
    print(os.path.normpath(p))


def group():
    x, z = -7.9, -1.5
    items = mossy('zc_stone_a', x, -0.02, z) + [plant('zc_fern_a', x - 0.10, 0.96, z + 0.08), plant('zc_sward_a', -5.35, -0.02, -1.35), plant('zc_lotus_a', -2.55, W, 4.4), plant('zc_typha_a', 2.55, W, 3.75), plant('zc_reed_a', 7.3, W, 3.7)] + mossy('zc_stone_b', 4.75, -0.03, -1.7)
    write('group', items, [dict(name='play', view=10.5, at=[0, 0, 0], hero=[0.1, 0.2], rain=True, wait=10)])


def row(names, name='row'):
    """涂黑一排，主角站最左头比大小。names = [(件, 往左多宽, 往右多宽)…]"""
    x, items = 1.0, []
    for n, l, r in names:
        x += l
        items.append(plant(n, x, 0.62 if n.startswith(('zc_fern', 'zc_moss')) else 0.0, -0.3))
        x += r + 0.35
    write(name, items, [dict(name='black', view=3.6, at=[(x - 0.6) / 2, 0, 0], foot=0.12, hero=[0.0, 0.0], black=True, dof=False, size=[1920, int(1920 * 3.6 / (x + 0.9))])], land=False)


def near():
    s, w = dict(view=3.2, foot=0.10, dof=False, rain=True, wait=8, size=[1440, 1080]), 3.9
    items = mossy('zc_stone_a', 0, -0.02, -1.5) + [plant('zc_fern_a', -0.10, 0.96, -1.42), scan('fern_02', '_b', 1.75, -0.02, -1.0, leaf=True, shadow=False)]
    items += mossy('zc_stone_b', -14, -0.03, -1.5) + [scan('rock_moss_set_02', '_rock11', -11.9, -0.10, -1.5, scale=0.75)]
    items += [plant('zc_sward_a', 13.8, -0.02, -1.4), scan('grass_medium_01', '_tall_a_LOD0', 15.05, -0.02, -1.15, leaf=True, shadow=False)]
    items += [scan('grass_medium_01', '_%s_LOD0' % k, 14.95 + dx, -0.02, -1.2 + dz, leaf=True, shadow=False, scale=1.6) for k, dx, dz in [('large_a', 0, 0), ('large_b', 0.22, 0.05), ('large_c', 0.10, -0.16), ('tall_b', 0.12, 0.02), ('mid_a', 0.38, -0.05), ('tall_a', 0.28, -0.10)]]
    items += [plant('zc_typha_a', 24.3, W, w), plant('zc_reed_a', -36.6, W, w), plant('zc_lotus_a', 37.0, W, w)]
    write('near', items, [dict(s, name='fern', at=[0.45, -0.02, -1.5]), dict(s, name='moss', at=[-13.2, -0.03, -1.5]), dict(s, name='sward', at=[14.0, -0.02, -1.4]),
                          dict(s, name='typha', at=[24.0, W, w]), dict(s, name='reed', at=[-37.2, W, w]), dict(s, name='lotus', at=[37.0, W, w])])


if __name__ == '__main__':
    group()
    row([('zc_reed_a', 2.2, 0.85), ('zc_lotus_a', 1.4, 1.35), ('zc_typha_a', 1.32, 1.28), ('zc_sward_a', 1.3, 0.72), ('zc_fern_a', 0.82, 0.45), ('zc_moss_a', 0.55, 0.55)])
    near()
