"""写看样台的清单：合照、涂黑一排、一件一件的近景。spec.py 会写到 ../stage/specs/flora_*.json"""
import json, os
from pieces import LIST
HERE = os.path.dirname(os.path.abspath(__file__))
W = -0.34                                                        # 看样台里的水面
OPEN = dict(path=False, bank=False, back=False, water=W, water_z=[-60.0, 18.0])   # 一片水，后头是雾
SWAY = {x[0]: x[4] for x in LIST}


def plant(name, x, y, z, **k):
    q = dict(glb='@MODELS@/%s.glb' % name, tex='@TEX@', at=[round(x, 3), round(y, 3), round(z, 3)])
    q.update(dict(moss=1) if name.startswith('zc_moss') else dict(plant=1, sway=SWAY[name]))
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
    items = [slab('zc_road_b', 0.0, -0.04, -0.1), plant('zc_reed_b', -7.3, W, 0.4), plant('zc_float_b', -5.9, W, 4.2), plant('zc_reed_c', -4.2, W, -0.6), plant('zc_calamus_a', -2.9, W, 1.5), plant('zc_reed_d', -1.9, W, 5.2), plant('zc_rush_a', 1.25, -0.02, -0.75),
             plant('zc_float_a', 2.3, W, 5.4), plant('zc_float_c', 3.75, W, 1.5), plant('zc_typha_a', 5.75, W, -0.3), plant('zc_reed_a', 8.35, W, -0.2), plant('zc_typha_b', 7.0, W, 2.9)]
    write('water', items, [dict(SHOT, name='water')], land=OPEN)


def land():
    """合照之二：荒地、路边、墙根、崖沿。左边那道石台一直伸到画面外头，别收成一个石匣子"""
    items = [slab('zc_road_b', -11.2, 0.28, -2.45), slab('zc_road_a', -7.4, 0.25, -2.5), slab('zc_road_a', -11.6, 0.93, -2.72), slab('zc_road_b', -7.75, 0.95, -2.75), stone('zc_stone_d', -4.75, 0.0, -1.05),
             plant('zc_sward_a', -8.3, 0.93, -2.3), plant('zc_sward_b', -6.95, 0.96, -1.47), plant('zc_litter_a', -6.3, 0.0, -0.62),
             plant('zc_umbel_a', -3.4, -0.03, -1.3), plant('zc_dock_a', -1.75, -0.03, -1.15), plant('zc_litter_b', -1.9, 0.02, 0.95),
             plant('zc_thistle_a', 1.75, -0.03, -1.35), plant('zc_sward_c', 3.2, -0.02, -1.0), plant('zc_teasel_a', 4.4, -0.04, -1.5), plant('zc_sward_d', 1.55, 0.0, 1.30), plant('zc_fern_b', 8.35, -0.03, -1.2)]
    write('land', items + mossy('zc_stone_b', -5.45, 0.24, -2.45) + fern_on(6.55, -0.02, -1.7), [dict(SHOT, name='land', wait=15)])          # 等到 15：雨丝不从主角身上穿过去


def row(names, name='row'):
    """涂黑一排，主角站最左头比大小。names = [(件, 往左多宽, 往右多宽)…]"""
    x, items = 1.0, []
    for n, l, r in names:
        x += l
        items.append(plant(n, x, 0.62 if n.startswith(('zc_fern_a', 'zc_moss')) else 0.98 if n == 'zc_sward_b' else 0.0, -0.3))
        x += r + 0.35
    write(name, items, [dict(name=name, view=3.6, at=[(x - 0.6) / 2, 0, 0], foot=0.12, hero=[0.0, 0.0], black=True, dof=False, size=[1920, int(1920 * 3.6 / (x + 0.9))])], land=False)


NEAR = dict(view=3.2, foot=0.10, dof=False, rain=True, wait=8, size=[1440, 1080])


WET = [('reed_a', -0.6, 3.2), ('reed_b', 0.0, 3.2), ('reed_c', 0.0, 3.2), ('reed_d', 0.0, 2.4), ('typha_a', -0.2, 3.2), ('typha_b', -0.2, 3.2), ('calamus_a', 0.0, 2.4), ('float_a', 0.0, 2.4), ('float_b', 0.0, 2.4), ('float_c', 0.0, 2.4)]


def near():
    """一件一件的近景，一屏 3.2 米（矮的 2.4 米），地上的旁边摆现成的扫描件比"""
    s = NEAR
    write('near_wet', [plant('zc_' + n, 9.0 * i - 40.5, W, 0.0) for i, (n, _, _) in enumerate(WET)],
          [dict(s, name=n, at=[9.0 * i - 40.5 + dx, W, 0.0], view=v, foot=0.32 if n.startswith('float') else 0.14) for i, (n, dx, v) in enumerate(WET)], land=OPEN)
    x = 13.8
    grass = [scan('grass_medium_01', '_%s_LOD0' % k, 14.95 + dx, -0.02, -1.2 + dz, leaf=True, shadow=False, scale=1.6) for k, dx, dz in [('large_a', 0, 0), ('large_b', 0.22, 0.05), ('large_c', 0.10, -0.16), ('tall_b', 0.12, 0.02), ('mid_a', 0.38, -0.05), ('tall_a', 0.28, -0.10)]]
    write('near_a', fern_on(0, -0.02, -1.5) + [scan('fern_02', '_b', 1.75, -0.02, -1.0, leaf=True, shadow=False)] + mossy('zc_stone_b', -14, -0.03, -1.5) + [scan('rock_moss_set_02', '_rock11', -11.9, -0.10, -1.5, scale=0.75)]
          + [plant('zc_sward_a', x, -0.02, -1.4), scan('grass_medium_01', '_tall_a_LOD0', 15.05, -0.02, -1.15, leaf=True, shadow=False)] + grass,
          [dict(s, name='fern_a', at=[0.45, -0.02, -1.5]), dict(s, name='moss', at=[-13.2, -0.03, -1.5]), dict(s, name='sward_a', at=[14.0, -0.02, -1.4])])
    write('near_b', [plant('zc_rush_a', x, -0.02, -1.0), plant('zc_fern_b', 0.35, -0.02, -1.2), scan('fern_02', '_b', 1.65, -0.02, -1.0, leaf=True, shadow=False),
                     slab('zc_road_b', -15.0, 0.25, -2.5), slab('zc_road_a', -14.6, 0.95, -2.7), plant('zc_sward_b', -13.9, 0.96, -1.42), stone('zc_stone_b', -12.55, -0.03, -1.0), plant('zc_sward_d', -12.1, 0.33, -0.75)],
          [dict(s, name='rush_a', at=[x, -0.02, -1.0], view=2.4), dict(s, name='fern_b', at=[0.35, -0.02, -1.0]), dict(s, name='sward_bd', at=[-13.3, -0.02, -1.0])])
    write('near_c', [plant('zc_umbel_a', x - 0.75, -0.02, -1.0), plant('zc_dock_a', x + 0.85, -0.02, -1.0), plant('zc_thistle_a', -0.7, -0.02, -1.0), plant('zc_teasel_a', 0.95, -0.02, -1.0), scan('weed_plant_02', '', 1.95, -0.02, -0.9, leaf=True, shadow=False),
                     plant('zc_sward_c', -13.9, -0.02, -1.0), plant('zc_litter_b', -13.6, 0.02, 0.6), slab('zc_road_b', -25.0, 0.62, -2.4), plant('zc_litter_a', -25.0, -0.01, -0.98)],
          [dict(s, name='umbel_dock', at=[x, -0.02, -1.0]), dict(s, name='thistle_teasel', at=[0.4, -0.02, -1.0]), dict(s, name='sward_c', at=[-13.9, -0.02, -1.0], view=2.4), dict(s, name='litter_a', at=[-25.0, -0.02, -1.0], view=2.4)])


LINE = [('zc_reed_a', 2.2, 0.85), ('zc_reed_b', 1.95, 2.05), ('zc_reed_c', 1.9, 0.55), ('zc_reed_d', 1.5, 1.25), ('zc_typha_a', 1.32, 1.28), ('zc_typha_b', 1.15, 1.25)]
LINE3 = [('zc_float_c', 1.13, 1.04), ('zc_lotus_a', 1.41, 1.36), ('zc_float_a', 1.3, 1.2), ('zc_float_b', 1.5, 1.28), ('zc_calamus_a', 0.85, 0.72), ('zc_rush_a', 0.8, 0.65), ('zc_litter_b', 0.83, 0.74), ('zc_sward_d', 0.31, 0.15)]
LINE2 = [('zc_umbel_a', 0.82, 0.56), ('zc_teasel_a', 0.7, 0.32), ('zc_thistle_a', 0.65, 0.25), ('zc_dock_a', 0.64, 0.46), ('zc_fern_b', 1.13, 0.52), ('zc_sward_a', 1.3, 0.72), ('zc_sward_b', 1.0, 0.86), ('zc_sward_c', 2.05, 1.8), ('zc_litter_a', 1.08, 1.04), ('zc_fern_a', 0.82, 0.45)]

if __name__ == '__main__':
    water()
    land()
    row(LINE, 'row_a')
    row(LINE3, 'row_b')
    row(LINE2, 'row_c')
    near()
