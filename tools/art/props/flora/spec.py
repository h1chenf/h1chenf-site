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
        q['land'] = dict({'tex': '@STOCK@/tex'}, **(land if isinstance(land, dict) else {}))
    p = os.path.join(HERE, '..', 'stage', 'specs', 'flora_%s.json' % name)
    with open(p, 'w', encoding='utf8') as h:
        json.dump(q, h, ensure_ascii=False, indent=1)
    print(os.path.normpath(p))


def slab(piece, x, y, z, **k):
    return dict(dict(glb='@MODELS@/zc_road.glb', piece=piece, tex='@TEX@', at=[x, y, z], damp=1, wet=0.45), **k)


def fern_on(x, y, z):
    """资产师那块立石：苔和蕨都是照着它长的，摆在同一处"""
    return mossy('zc_stone_a', x, y, z) + [plant('zc_fern_stone_a', x, y, z)]


SHOT = dict(name='play', view=10.5, at=[0, 0, 0], hero=[0.1, 0.2], rain=True, wait=12)


def water():
    """合照之一：水里、水边的。不铺路、不铺岸，全站在水里，后头是雾；人脚下垫一块石板"""
    items = [slab('zc_road_b', 0.0, -0.04, -0.1), plant('zc_reed_b', -7.2, W, 0.6), plant('zc_float_b', -4.9, W, 2.7), plant('zc_reed_c', -3.9, W, -0.6), plant('zc_calamus_a', -2.75, W, 1.35), plant('zc_float_c', -1.2, W, 3.7), plant('zc_rush_a', 1.25, -0.02, -0.75),
             plant('zc_float_a', 1.5, W, 3.3), plant('zc_reed_d', 3.6, W, 1.7), plant('zc_typha_a', 5.0, W, 0.2), plant('zc_reed_a', 8.1, W, 0.1), plant('zc_typha_b', 7.1, W, 2.3)]
    write('water', items, [dict(SHOT, name='water')], land=dict(path=False, bank=False, back=False, water=W, water_z=[-60.0, 18.0]))


def land():
    """合照之二：荒地、路边、墙根、崖沿。左边那道石台一直伸到画面外头，别收成一个石匣子"""
    items = [slab('zc_road_b', -11.2, 0.28, -2.45), slab('zc_road_a', -7.4, 0.25, -2.5), slab('zc_road_a', -11.6, 0.93, -2.72), slab('zc_road_b', -7.75, 0.95, -2.75), stone('zc_stone_d', -5.35, 0.0, -1.2), stone('zc_stone_c', -4.95, -0.02, -1.55),
             plant('zc_sward_a', -8.3, 0.93, -2.3), plant('zc_sward_b', -6.95, 0.96, -1.47), plant('zc_litter_a', -6.8, -0.01, -1.05),
             plant('zc_umbel_a', -3.4, -0.03, -1.3), plant('zc_dock_a', -1.75, -0.03, -1.15), plant('zc_litter_b', -1.9, 0.02, 0.95),
             plant('zc_thistle_a', 1.75, -0.03, -1.35), plant('zc_sward_c', 3.2, -0.02, -1.0), plant('zc_teasel_a', 4.4, -0.04, -1.5), plant('zc_sward_d', 1.55, 0.0, 1.30), plant('zc_fern_b', 8.35, -0.03, -1.2)]
    write('land', items + fern_on(6.55, -0.02, -1.7), [dict(SHOT, name='land')])


def row(names, name='row'):
    """涂黑一排，主角站最左头比大小。names = [(件, 往左多宽, 往右多宽)…]"""
    x, items = 1.0, []
    for n, l, r in names:
        x += l
        items.append(plant(n, x, 0.62 if n.startswith(('zc_fern_a', 'zc_moss')) else 0.98 if n == 'zc_sward_b' else 0.0, -0.3))
        x += r + 0.35
    write(name, items, [dict(name=name, view=3.6, at=[(x - 0.6) / 2, 0, 0], foot=0.12, hero=[0.0, 0.0], black=True, dof=False, size=[1920, int(1920 * 3.6 / (x + 0.9))])], land=False)


NEAR = dict(view=3.2, foot=0.10, dof=False, rain=True, wait=8, size=[1440, 1080])


def near():
    """一件一件的近景，一屏 3.2 米，旁边摆现成的扫描件比"""
    s, w = NEAR, 3.9
    grass = [scan('grass_medium_01', '_%s_LOD0' % k, 14.95 + dx, -0.02, -1.2 + dz, leaf=True, shadow=False, scale=1.6) for k, dx, dz in [('large_a', 0, 0), ('large_b', 0.22, 0.05), ('large_c', 0.10, -0.16), ('tall_b', 0.12, 0.02), ('mid_a', 0.38, -0.05), ('tall_a', 0.28, -0.10)]]
    write('near_a', fern_on(0, -0.02, -1.5) + [scan('fern_02', '_b', 1.75, -0.02, -1.0, leaf=True, shadow=False)] + mossy('zc_stone_b', -14, -0.03, -1.5) + [scan('rock_moss_set_02', '_rock11', -11.9, -0.10, -1.5, scale=0.75)]
          + [plant('zc_sward_a', 13.8, -0.02, -1.4), scan('grass_medium_01', '_tall_a_LOD0', 15.05, -0.02, -1.15, leaf=True, shadow=False)] + grass,
          [dict(s, name='fern_a', at=[0.45, -0.02, -1.5]), dict(s, name='moss', at=[-13.2, -0.03, -1.5]), dict(s, name='sward_a', at=[14.0, -0.02, -1.4])])
    write('near_b', [plant('zc_typha_a', 24.3, W, w), plant('zc_reed_a', -36.6, W, w), plant('zc_lotus_a', 37.0, W, w)], [dict(s, name='typha_a', at=[24.0, W, w]), dict(s, name='reed_a', at=[-37.2, W, w]), dict(s, name='lotus_a', at=[37.0, W, w])])
    write('near_c', [plant('zc_reed_b', 37.0, W, w), plant('zc_reed_c', 24.6, W, w), plant('zc_reed_d', 25.4, W, w + 0.7)], [dict(s, name='reed_b', at=[37.0, W, w]), dict(s, name='reed_cd', at=[24.6, W, w])])
    write('near_d', [plant('zc_typha_b', 36.9, W, w), plant('zc_float_a', 24.4, W, w + 0.3), plant('zc_float_b', -36.8, W, w + 0.3), plant('zc_float_c', -36.4, W, w + 1.1)], [dict(s, name='typha_b', at=[36.7, W, w]), dict(s, name='float_a', at=[24.4, W, w], foot=0.30, view=2.4), dict(s, name='float_bc', at=[-36.8, W, w], foot=0.30, view=2.4)])
    x = 13.8
    many = lambda file, mats, x, z, k: [scan(file, m, x + dx, -0.02, z + dz, leaf=True, shadow=False, scale=k) for m, dx, dz in mats]
    write('near_e', [plant('zc_rush_a', x - 0.95, -0.02, -1.0), plant('zc_calamus_a', x + 0.95, -0.02, -1.0), plant('zc_fern_b', 0.35, -0.02, -1.2), scan('fern_02', '_b', 1.65, -0.02, -1.0, leaf=True, shadow=False), slab('zc_road_a', -13.8, 0.95, -2.4), plant('zc_sward_b', -13.8, 0.96, -1.14), stone('zc_stone_b', -13.0, -0.03, -1.0), plant('zc_sward_d', -12.55, 0.33, -0.75)],
          [dict(s, name='rush_calamus', at=[x, -0.02, -1.0]), dict(s, name='fern_b', at=[0.35, -0.02, -1.0]), dict(s, name='sward_bd', at=[-13.6, -0.02, -1.0])])
    write('near_f', [plant('zc_umbel_a', x - 0.75, -0.02, -1.0), plant('zc_dock_a', x + 0.85, -0.02, -1.0), plant('zc_thistle_a', 0.05 - 0.75, -0.02, -1.0), plant('zc_teasel_a', 0.95, -0.02, -1.0), scan('weed_plant_02', '', 1.95, -0.02, -0.9, leaf=True, shadow=False),
                     plant('zc_sward_c', -13.9, -0.02, -1.0), plant('zc_litter_b', -13.6, 0.02, 0.6), slab('zc_road_b', -25.0, 0.62, -2.4), plant('zc_litter_a', -25.0, -0.01, -0.98)],
          [dict(s, name='umbel_dock', at=[x, -0.02, -1.0]), dict(s, name='thistle_teasel', at=[0.4, -0.02, -1.0]), dict(s, name='sward_c', at=[-13.9, -0.02, -1.0], view=2.4), dict(s, name='litter_a', at=[-25.0, -0.02, -1.0], view=2.4)])


LINE = [('zc_reed_a', 2.2, 0.85), ('zc_reed_b', 1.95, 2.05), ('zc_reed_c', 1.9, 0.55), ('zc_typha_a', 1.32, 1.28), ('zc_typha_b', 1.15, 1.25), ('zc_reed_d', 1.5, 1.25), ('zc_rush_a', 0.8, 0.65), ('zc_calamus_a', 0.85, 0.72)]
LINE2 = [('zc_umbel_a', 0.82, 0.56), ('zc_teasel_a', 0.7, 0.32), ('zc_thistle_a', 0.65, 0.25), ('zc_dock_a', 0.64, 0.46), ('zc_fern_b', 1.13, 0.52), ('zc_sward_a', 1.3, 0.72), ('zc_sward_b', 1.0, 0.86), ('zc_sward_c', 2.05, 1.8), ('zc_litter_a', 1.08, 1.04), ('zc_fern_a', 0.82, 0.45)]

if __name__ == '__main__':
    water()
    land()
    row(LINE, 'row_water')
    row(LINE2, 'row_land')
    near()
