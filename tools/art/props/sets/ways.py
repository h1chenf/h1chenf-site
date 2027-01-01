"""路和桥这条串的清单：石板路、石阶、踏脚石、石桥、独木桥。怎么写见 nature.py 开头。
路和石阶都是 x 从 0 到 4 写的，出来挪到正中（shift）；走的面 y = 0，斜的那几截左头 0、右头升多少写在各自的 .cpp 里。"""


def way(src, faces, top=0.0, **k):                              # 四米一截的：两头收在 zc_road 那个断面上，镜头看不见的背面、底面不要
    return dict(dict(src=src, faces=faces, dense=[1.0, 1.0, 0.45], step=0.010, far=0.40, window={0: (-0.012, 4.012), 1: (-0.66, 0.09 + top), 2: (-1.10, 1.56)}, shift=[-2.0, 0, 0], front=True, wet=True), **k)


def verge(src, faces, **k):                                         # 路前头的地：左右 8 米一整块，往镜头这边铺到 10 米。贴着地看过去，前后那个方向贴图给一半就够
    return dict(dict(src=src, faces=faces, dense=[1.0, 1.0, 0.5], strips=2, step=0.0125, see=(1.0, 1.5, 0.6), far=0.50, window={0: (-0.002, 8.002), 1: (-1.32, 0.09), 2: (0.95, 10.28)}, shift=[-4.0, 0, 0], front=True, wet=True, least=0.0015), **k)


def foot(src, faces, wide, deep, **k):                             # 路脚坡：旱地那头，叠在 zc_verge_ 上头，让地爬上来接住路沿（foot.hpp）
    return dict(dict(src=src, faces=faces, dense=[1.0, 1.0, 0.7], strips=3 if wide > 7 else 2, step=0.0090, see=(1.0, 1.4, 0.7), far=0.45, window={0: (0.0, wide), 1: (-1.00, 0.11), 2: (0.74, deep)}, shift=[-0.5 * wide, 0, 0], front=True, wet=True, least=0.0), **k)


def brink(src, faces, wide, deep, **k):                            # 路沿底下水边上的小件：有水的房间用，水面在路面往下 0.31，只做到水底下二十厘米（brink.hpp）
    return dict(dict(src=src, faces=faces, dense=[1.0, 1.0, 0.7], strips=3 if wide > 7 else 2, step=0.0090, see=(1.0, 1.4, 0.7), far=0.40, window={0: (0.0, wide), 1: (-0.51, 0.09), 2: (0.96, deep)}, shift=[-0.5 * wide, 0, 0], front=True, wet=True, least=0.0010), **k)


def inner(src, faces=12000, **k):                                  # 路里头那半边：左右 8 米，从路的后沿（z -1.06）往里到 -3.80，薄薄地埋进后头的地里（inner.hpp）
    return dict(dict(src=src, faces=faces, dense=[1.0, 1.3, 0.45], strips=2, step=0.0095, see=(1.0, 1.5, 0.6), far=0.50, window={0: (-0.002, 8.002), 1: (-0.29, 0.43), 2: (-3.80, -1.06)}, shift=[-4.0, 0, 0], front=True, wet=True, least=0.0012, straw=True), **k)


def stair(src, faces, z0, z1, y0, y1, **k):                       # 往后山上去的长石阶：背朝镜头往上爬，原点在脚下，上下两截都不挪，放在同一个地方就接上
    return dict(dict(src=src, faces=faces, dense=[1.0, 1.0, 0.55], step=0.0125, see=(1.0, 1.4, 0.6), far=0.50, window={0: (-2.70, 2.22), 1: (y0, y1), 2: (z0, z1)}, front=True, wet=True, least=0.0015, core=600), **k)


def dirt(src, faces=12000, front=1.66, low=-0.66, **k):            # 泥路，荒径上用的：四米一截，两头收在 zc_dirt_rut 那个断面上（dirt.hpp）
    return way(src, faces, **dict(dict(window={0: (-0.012, 4.012), 1: (low, 0.13), 2: (-1.10, front)}), **k))


def pave(src, faces=10000, front=1.62, low=-0.66, **k):            # 平路，安静的那种：四米一截，样子变在朝镜头那面的路基上（pave.hpp）；石板缝里漏太阳，底下竖挡光的薄片（veil，数是多宽的口子也算缝，厘米）
    return way(src, faces, **dict(dict(veil=13, window={0: (-0.012, 4.012), 1: (low, 0.12), 2: (-1.10, front)}), **k))


SETS = {
    'zc_foot_mud': dict(size=2048, rays=8, calm=True, quiet=4.0, pieces=[foot('foot_mud', 12000, 4.8, 4.00, straw=True)]),          # 路脚坡三样：泥坡、乱石、草皮
    'zc_foot_rubble': dict(size=2048, rays=8, calm=True, quiet=4.3, pieces=[foot('foot_rubble', 15000, 4.6, 3.90)]),
    'zc_foot_sod': dict(size=2048, rays=8, calm=True, quiet=4.0, pieces=[foot('foot_sod', 11000, 4.8, 3.80, straw=True, window={0: (0.0, 4.8), 1: (-1.00, 0.155), 2: (0.62, 3.80)})]),
    'zc_inner_still': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_still')]),
    'zc_inner_pool': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_pool')]),
    'zc_inner_ledge': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_ledge')]),
    'zc_inner_silt': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_silt')]),
    'zc_inner_heave': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_heave')]),
    'zc_inner_cobble': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_cobble', 15000)]),
    'zc_inner_drain': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_drain')]),
    'zc_inner_turf': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_turf')]),
    'zc_inner_rut': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_rut')]),
    'zc_inner_stones': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_stones', 14000, window={0: (-0.002, 8.002), 1: (-0.29, 0.55), 2: (-3.80, -1.06)})]),
    'zc_inner_fade': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_fade')]),
    'zc_inner_join': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_join')]),
    'zc_inner_lap': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_lap', 13000, window={0: (-0.002, 8.002), 1: (-0.55, 0.43), 2: (-3.80, -1.06)})]),                    # 后沿外头是水（房间自己的，路面往下 0.31 到 0.46）
    'zc_inner_shelf': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_shelf', 13000, window={0: (-0.002, 8.002), 1: (-0.55, 0.43), 2: (-3.80, -1.06)})]),                    # 后沿外头是水（房间自己的，路面往下 0.31 到 0.46）
    'zc_inner_kerb': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_kerb', 14000, window={0: (-0.002, 8.002), 1: (-0.55, 0.43), 2: (-3.80, -1.06)})]),                    # 后沿外头是水（房间自己的，路面往下 0.31 到 0.46）
    'zc_inner_seep': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_seep')]),
    'zc_inner_cut': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_cut', 14000, window={0: (-0.002, 8.002), 1: (-0.29, 0.55), 2: (-3.80, -1.06)})]),
    'zc_inner_scree': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_scree', 15000, window={0: (-0.002, 8.002), 1: (-0.29, 0.55), 2: (-3.80, -1.06)})]),
    'zc_inner_gully': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_gully')]),
    'zc_inner_spread': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_spread', 14000, window={0: (-0.002, 8.002), 1: (-0.29, 0.55), 2: (-3.80, -1.06)})]),
    'zc_inner_ghost': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_ghost')]),
    'zc_inner_slough': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[inner('inner_slough', 13000, window={0: (-0.002, 8.002), 1: (-0.55, 0.43), 2: (-3.80, -1.06)})]),                    # 后沿外头是水
    'zc_inner_fork': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_fork', 13000)]),
    'zc_inner_bare': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_bare', 15000)]),
    'zc_inner_drop': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_drop', 14000, window={0: (-0.002, 8.002), 1: (-0.29, 0.55), 2: (-3.80, -1.06)})]),
    'zc_inner_push': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_push', 14000)]),
    'zc_inner_void': dict(size=2048, rays=6, calm=True, pieces=[inner('inner_void', 14000, window={0: (-0.002, 8.002), 1: (-0.50, 0.43), 2: (-3.80, -1.06)})]),
    'zc_pave_crag': dict(size=2048, rays=6, calm=True, pieces=[pave('pave_crag', 13000, front=1.72, low=-0.74)]),          # 压暗的见末尾那张 PRESS
    'zc_pave_sward': dict(size=2048, rays=6, calm=True, pieces=[pave('pave_sward', 13000, straw=True, window={0: (-0.012, 4.012), 1: (-0.66, 0.17), 2: (-1.10, 1.62)})]),
    'zc_step_slab': dict(size=2048, rays=6, pieces=[way('step_slab', 9000, top=1.0)]),
    'zc_step_rock': dict(size=2048, rays=6, pieces=[way('step_rock', 12000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.70)})]),
    'zc_step_mono': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_mono', 14000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.70)})]),
    'zc_step_fault': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_fault', 14000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.70)})]),
    'zc_step_hung': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_hung', 18000, top=2.2, front=False, careful='round', window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.76)})]),
    'zc_step_spoil': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_spoil', 19000, top=2.2, careful='round', focus=[(1.66, 2.18, 2.6), (2.52, 3.04, 1.8)], window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.70)})]),
    'zc_step_slate': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_slate', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.70)})]),
    'zc_step_grip': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_grip', 18000, top=2.2, careful='round', window={0: (-0.012, 4.012), 1: (-0.66, 2.32), 2: (-1.10, 1.74)})]),
    'zc_step_still': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_still', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_kerb': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_kerb', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_tide': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_tide', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.70)})]),
    'zc_step_heap': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_heap', 18000, core=600, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.34), 2: (-1.10, 1.74)})]),
    'zc_step_float': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_float', 17000, core=600, top=1.0, window={0: (-0.012, 4.012), 1: (-0.66, 1.34), 2: (-1.10, 1.76)})]),
    'zc_step_notch': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_notch', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)}, core=500)]),
    'zc_step_slide': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_slide', 19000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.60), 2: (-1.10, 1.80)})]),
    'zc_dirt_bank': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('dirt_bank', 16500, core=600, window={0: (-0.012, 4.012), 1: (-0.66, 2.15), 2: (-1.10, 1.76)})]),
    'zc_step_rammed': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_rammed', 18000, core=600, window={0: (-0.012, 4.012), 1: (-0.66, 2.34), 2: (-1.10, 1.80)})]),
    'zc_dirt_paddy': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('dirt_paddy', 17000, core=600, straw=True, window={0: (-0.012, 4.012), 1: (-0.66, 2.20), 2: (-1.10, 1.78)})]),
    'zc_step_drift': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_drift', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_rest': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_rest', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_sag': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_sag', 17000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_cheek': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_cheek', 16000, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.76)})]),
    'zc_step_boulder': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_boulder', 15000, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.78)})]),
    'zc_step_creek': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_creek', 22000, step=0.0125, window={0: (-0.012, 8.012), 1: (-0.76, 2.30), 2: (-1.10, 1.62)}, shift=[-4.0, 0, 0], dense=[1.0, 1.0, 0.5])]),      # 八米长、两米高，天生的
    'zc_step_quarry': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_quarry', 24000, core=900, step=0.0125, window={0: (-0.012, 8.012), 1: (-0.70, 3.30), 2: (-1.10, 1.84)}, shift=[-4.0, 0, 0], dense=[1.0, 1.0, 0.5])]),      # 八米长、三米高
    'zc_step_ramp': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_ramp', 16000, top=1.0, window={0: (-0.012, 4.012), 1: (-0.66, 1.10), 2: (-1.10, 1.74)})]),
    'zc_step_silt': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_silt', 16000, top=2.2, core=500, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 2.36)})]),
    'zc_step_slime': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_slime', 16000, top=1.0, straw=True, window={0: (-0.012, 4.012), 1: (-0.66, 1.10), 2: (-1.10, 1.80)})]),
    'zc_step_mend': dict(size=2048, rays=6, pieces=[way('step_mend', 13000, window={0: (-0.012, 4.012), 1: (-1.66, 0.12), 2: (-1.10, 1.60)})]),
    'zc_step_root': dict(size=2048, rays=6, pieces=[way('step_root', 16000, window={0: (-0.012, 4.012), 1: (-2.66, 0.20), 2: (-1.10, 1.70)})]),
    # 下崖的石阶，左右两截，原点都在左头那个高度：上半截 x 从 -2 到 2，下半截挪 4 米接着放
    'zc_step_giant': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_giant', 13000, window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.70)})]),
    'zc_step_upright': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_upright', 14000, window={0: (-0.012, 4.012), 1: (-1.66, 0.44), 2: (-1.10, 1.78)})]),
    'zc_step_twice': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_twice', 16500, window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.76)})]),
    'zc_step_half': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_half', 17000, window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.76)})]),
    'zc_step_band': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_band', 17000, window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.74)})]),
    'zc_step_lean': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_lean', 16500, front=False, careful='round', window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.74)})]),
    'zc_step_saw': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_saw', 15000, window={0: (-0.012, 4.012), 1: (-1.66, 0.12), 2: (-1.10, 1.68)}, core=500)]),
    'zc_step_basin': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_basin', 13000, window={0: (-0.012, 4.012), 1: (-1.66, 0.12), 2: (-1.10, 1.70)})]),
    'zc_step_hinge': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_hinge', 15000, front=False, careful='round', window={0: (-0.012, 4.012), 1: (-1.66, 0.12), 2: (-1.10, 1.70)})]),
    'zc_step_leaf': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_leaf', 18000, top=1.0, window={0: (-0.012, 4.012), 1: (-0.66, 1.10), 2: (-1.10, 1.70)})]),
    'zc_step_cobble': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_cobble', 17500, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_plank': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_plank', 18000, top=2.2, front=False, careful='round', window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_trio': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_trio', 17000, core=500, top=2.2, window={0: (-0.012, 4.012), 1: (-0.66, 2.30), 2: (-1.10, 1.74)})]),
    'zc_step_wall': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_wall', 18000, window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.74)})]),
    'zc_step_mule': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_mule', 16000, window={0: (-0.012, 4.012), 1: (-2.66, 0.13), 2: (-1.10, 1.74)}, core=500)]),
    'zc_step_chain': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_chain', 25000, careful='round', window={0: (-0.012, 4.012), 1: (-0.66, 2.92), 2: (-1.10, 1.74)})]),
    'zc_step_shingle': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_shingle', 15000, window={0: (-0.012, 4.012), 1: (-2.66, 0.12), 2: (-1.10, 1.98)})]),
    'zc_step_scree': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('step_scree', 18000, top=0.35, window={0: (-0.012, 4.012), 1: (-2.66, 0.40), 2: (-1.10, 1.98)})]),
    'zc_step_ledge_up': dict(size=2048, rays=6, pieces=[way('step_ledge_a', 17000, core=500, dense=[1.0, 1.0, 0.70], far=0.6, step=0.0125, window={0: (-0.012, 4.012), 1: (-3.76, 0.14), 2: (-2.75, 1.86)})]),
    'zc_step_ledge_low': dict(size=2048, rays=6, pieces=[way('step_ledge_b', 17000, core=500, dense=[1.0, 1.0, 0.70], far=0.6, step=0.0125, window={0: (3.988, 8.012), 1: (-3.76, -0.50), 2: (-2.75, 1.96)}, shift=[-6.0, 0, 0])]),
    'zc_slab_heave': dict(size=2048, rays=6, pieces=[way('slab_heave', 12000, window={0: (-0.012, 4.012), 1: (-0.70, 0.46), 2: (-1.10, 1.62)})]),
    'zc_beam_snap': dict(size=2048, rays=6, pieces=[dict(src='beam_snap', faces=20000, dense=1.0, step=0.0088, careful='round', far=0.35, rain=(60000, 0.012, 260, 0.998))]),
    'zc_slab_end': dict(size=2048, rays=6, pieces=[way('slab_end', 10000, focus=[(3.75, 4.3, 1.8)], window={0: (-0.012, 4.33), 1: (-1.085, 0.12), 2: (-1.10, 1.58)})]),
    'zc_slab_lip': dict(size=2048, rays=6, pieces=[way('slab_lip', 10000, focus=[(-0.2, 1.4, 1.5)], window={0: (-0.23, 4.012), 1: (-0.72, 0.12), 2: (-1.10, 1.58)})]),
    'zc_slab_sunk': dict(size=2048, rays=6, pieces=[way('slab_sunk', 10500, window={0: (-0.012, 4.012), 1: (-0.72, 0.12), 2: (-1.10, 1.58)})]),
    'zc_slab_one': dict(size=2048, rays=6, pieces=[way('slab_one', 9500, window={0: (-0.012, 4.012), 1: (-1.05, 0.12), 2: (-1.10, 1.58)}, front=False)]),
    'zc_log_fork': dict(size=2048, rays=6, pieces=[dict(src='log_fork', faces=17000, dense=1.0, step=0.0080, careful='round', focus=[(0.88, 1.40, 3.0)], far=0.35, rain=(60000, 0.012, 260, 0.998)),
                                                  dict(src='log_rope', faces=2400, dense=1.1, step=0.0036, careful='round', far=0.20, rain=(3000, 0.010, 200, 0.998))]),        # 垂着的绳头另切，两块原点一样，一起放
    'zc_slab_twin': dict(quiet=5.2, size=2048, rays=6, calm=True, pieces=[dict(src='slab_twin', faces=17000, careful='round', dense=[1.0, 1.0, 0.7], step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.00, 4.00), 1: (-1.60, 0.72), 2: (-1.44, 1.70)})]),
    'zc_slab_vee': dict(quiet=5.2, size=2048, rays=6, calm=True, pieces=[dict(src='slab_vee', faces=16000, careful='round', dense=[1.0, 1.0, 0.7], step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.00, 4.00), 1: (-1.60, 0.10), 2: (-1.34, 1.70)})]),
    'zc_hop_crag': dict(quiet=5.2, size=2048, rays=6, calm=True, pieces=[dict(src='hop_crag', faces=18000, careful='round', dense=[1.0, 1.0, 0.7], step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.00, 4.00), 1: (-1.60, 0.46), 2: (-1.34, 1.60)})]),
    'zc_pier_stub': dict(quiet=5.2, size=2048, rays=6, calm=True, pieces=[dict(src='pier_stub', faces=20000, careful='round', dense=[1.0, 1.0, 0.7], step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.00, 4.00), 1: (-1.60, 0.20), 2: (-1.64, 1.70)})]),
    'zc_log_jam': dict(quiet=5.2, size=2048, rays=6, calm=True, pieces=[dict(src='log_jam', faces=21000, careful='round', dense=[1.0, 1.0, 0.7], step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.00, 4.00), 1: (-1.60, 0.94), 2: (-1.58, 1.76)})]),
    'zc_beam_bare': dict(quiet=5.2, size=2048, rays=6, calm=True, pieces=[dict(src='beam_bare', faces=19000, careful='round', dense=[1.0, 1.0, 0.7], step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.00, 4.00), 1: (-1.60, 0.20), 2: (-1.40, 1.66)})]),
    'zc_hop_ford': dict(size=2048, rays=6, pieces=[dict(src='hop_ford', faces=13000, dense=1.0, step=0.0095, far=0.35, wet=True, least=0.0015, window={0: (-4.22, 4.18), 1: (-0.62, 0.165), 2: (-0.97, 1.15)})]),
    'zc_dirt_rut': dict(size=2048, rays=6, quiet=5.2, pieces=[way('dirt_rut', 10000, window={0: (-0.012, 4.012), 1: (-0.66, 0.12), 2: (-1.10, 1.56)})]),
    'zc_dirt_stone': dict(size=2048, rays=6, quiet=5.2, pieces=[way('dirt_stone', 10000, window={0: (-0.012, 4.012), 1: (-0.66, 0.12), 2: (-1.10, 1.66)})]),
    'zc_stair_worn_low': dict(size=2048, rays=6, pieces=[stair('stair_worn_a', 17000, -9.219, 0.06, -0.55, 3.76, rain=(160000, 0.009))]),
    'zc_stair_worn_up': dict(size=2048, rays=6, pieces=[stair('stair_worn_b', 17000, -18.58, -9.195, 1.85, 7.00, window={0: (-2.70, 2.80), 1: (1.85, 7.00), 2: (-18.58, -9.195)}, rain=(160000, 0.009))]),
    'zc_stair_crag_low': dict(size=2048, rays=6, pieces=[stair('stair_crag_a', 20000, -9.308, 0.06, -0.33, 5.05, hide=0.3, window={0: (-3.26, 3.32), 1: (-0.46, 5.05), 2: (-9.308, 0.06)}, rain=(160000, 0.012))]),
    'zc_stair_crag_up': dict(size=2048, rays=6, pieces=[stair('stair_crag_b', 20000, -19.38, -9.284, 1.95, 9.55, hide=0.3, step=0.0160, window={0: (-4.82, 4.36), 1: (1.65, 9.55), 2: (-19.38, -9.284)}, rain=(200000, 0.014))]),
    'zc_verge_rut': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_rut', 18000)]),
    'zc_verge_drain': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_drain', 20000)]),
    'zc_verge_pool': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_pool', 18000)]),
    'zc_verge_field': dict(size=2048, rays=6, calm=True, pieces=[verge('verge_field', 13000, straw=True)]),
    'zc_verge_shelf': dict(size=2048, rays=6, calm=True, quiet=4.4, pieces=[verge('verge_shelf', 20000)]),
    'zc_verge_slip': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_slip', 20000)]),
    'zc_verge_rill': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_rill', 20000)]),
    'zc_verge_path': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_path', 20000)]),
    'zc_verge_furrow': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_furrow', 20000)]),
    'zc_verge_edge': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_edge', 20000)]),
    'zc_verge_fan': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_fan', 20000)]),
    'zc_verge_drift': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_drift', 20000)]),
    'zc_verge_terrace': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_terrace', 20000)]),
    'zc_verge_bend': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_bend', 20000)]),
    'zc_verge_block': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_block', 20000, window={0: (-0.002, 8.002), 1: (-1.32, 0.16), 2: (0.95, 10.28)})]),
    'zc_verge_sink': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_sink', 20000)]),
    'zc_verge_skid': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_skid', 20000)]),
    'zc_verge_yard': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_yard', 20000)]),
    'zc_verge_wallow': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_wallow', 20000)]),
    'zc_verge_ditch': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_ditch', 20000)]),
    'zc_verge_hewn': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_hewn', 20000)]),
    'zc_verge_weir': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_weir', 20000)]),
    'zc_verge_footing': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_footing', 20000)]),
    'zc_verge_gully': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_gully', 20000)]),
    'zc_verge_steps': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_steps', 20000)]),
    'zc_verge_planks': dict(size=2048, rays=6, calm=True, quiet=4.6, pieces=[verge('verge_planks', 20000)]),
    'zc_verge_calm': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_calm', 20000)]),
    'zc_verge_dyke': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_dyke', 20000)]),
    'zc_verge_lane': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_lane', 20000)]),
    'zc_verge_karst': dict(size=2048, rays=6, calm=True, quiet=5.4, pieces=[verge('verge_karst', 20000)]),
    'zc_pave_rock': dict(size=2048, rays=6, pieces=[pave('pave_rock', 10000, front=1.72, veil=45)]),
    'zc_pave_down': dict(size=2048, rays=6, pieces=[pave('pave_down', 11000, front=2.05, low=-0.72)]),          # 压暗的见末尾那张 PRESS
    'zc_pave_fall': dict(size=2048, rays=6, pieces=[pave('pave_fall', 12000, front=2.05, low=-0.72)]),
    'zc_pave_hole': dict(size=2048, rays=6, pieces=[pave('pave_hole', 11000, front=2.05, low=-0.72)]),
    'zc_pave_hang': dict(size=2048, rays=6, pieces=[pave('pave_hang', 10000, front=1.72, low=-0.70, core=500)]),
    'zc_pave_wall': dict(size=2048, rays=6, pieces=[pave('pave_wall', 13000, front=1.76, low=-0.70)]),
    'zc_pave_drum': dict(size=2048, rays=6, pieces=[pave('pave_drum', 11000, front=1.72, low=-0.70)]),
    'zc_pave_patch': dict(size=2048, rays=6, pieces=[pave('pave_patch', 13000, front=1.62, low=-0.68)]),
    'zc_pave_two': dict(size=2048, rays=6, pieces=[pave('pave_two', 10500, front=1.7, low=-0.68, veil=81)]),
    'zc_pave_vein': dict(size=2048, rays=6, pieces=[pave('pave_vein', 10500, front=1.66, low=-0.7, veil=45)]),
    'zc_pave_pier': dict(size=2048, rays=6, pieces=[pave('pave_pier', 11500, front=1.72, low=-0.76, veil=81)]),
    'zc_pave_split': dict(size=2048, rays=6, pieces=[pave('pave_split', 10500, front=1.6, low=-0.7)]),
    'zc_pave_brace': dict(size=2048, rays=6, pieces=[pave('pave_brace', 12500, front=1.84, low=-0.76, core=500)]),
    'zc_pave_wedge': dict(size=2048, rays=6, pieces=[pave('pave_wedge', 12500, front=1.7, low=-0.74, veil=81)]),
    'zc_pave_shard': dict(size=2048, rays=6, pieces=[pave('pave_shard', 15500, front=1.72, low=-0.74)]),
    'zc_pave_mass': dict(size=2048, rays=6, pieces=[pave('pave_mass', 10000, front=1.7, low=-0.74, veil=81)]),
    'zc_pave_one': dict(size=2048, rays=6, pieces=[pave('pave_one', 10500, front=1.7, low=-0.76, core=500, shade=[(1.30, 2.85, -0.108, -0.16, 0.10)])]),
    'zc_pave_pair': dict(size=2048, rays=6, pieces=[pave('pave_pair', 12500, front=1.84, low=-0.78, core=500, veil=81)]),
    'zc_pave_cut': dict(size=2048, rays=6, pieces=[pave('pave_cut', 14500, front=1.8, low=-0.76)]),          # 压暗的见末尾那张 PRESS
    'zc_pave_spill': dict(size=2048, rays=6, pieces=[pave('pave_spill', 16000, front=2.0, low=-0.80)]),
    'zc_pave_board': dict(size=2048, rays=6, pieces=[pave('pave_board', 13500, front=1.72, low=-0.76, core=500, shade=[(1.28, 2.62, -0.108, -0.16, 0.10)])]),
    'zc_pave_pull': dict(size=2048, rays=6, pieces=[pave('pave_pull', 11500, front=1.72, low=-0.76, veil=31)]),
    'zc_pave_cleft': dict(size=2048, rays=6, pieces=[pave('pave_cleft', 13500, straw=True, window={0: (-0.012, 4.012), 1: (-0.78, 0.17), 2: (-1.10, 1.70)})]),
    'zc_pave_flake': dict(size=2048, rays=6, pieces=[pave('pave_flake', 13000, front=1.94, low=-0.80, veil=81)]),
    'zc_pave_sag': dict(size=2048, rays=6, pieces=[pave('pave_sag', 13500, core=500, front=1.94, low=-0.84)]),
    'zc_pave_rope': dict(size=2048, rays=6, pieces=[pave('pave_rope', 13000, front=1.72, low=-0.80)]),
    'zc_pave_jut': dict(size=2048, rays=6, pieces=[pave('pave_jut', 13500, core=500, front=1.94, low=-0.82)]),
    'zc_pave_cob': dict(size=2048, rays=6, pieces=[pave('pave_cob', 14000, front=1.84, low=-0.76)]),
    'zc_pave_root': dict(size=2048, rays=6, pieces=[pave('pave_root', 14500, window={0: (-0.012, 4.012), 1: (-0.74, 0.26), 2: (-1.10, 1.74)})]),
    'zc_dirt_root': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_root', 14000, front=1.66, low=-0.68)]),
    'zc_dirt_rock': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_rock', 13000, front=1.74, low=-0.72)]),
    'zc_dirt_wash': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_wash', 15500, front=1.98, low=-0.74)]),
    'zc_dirt_wall': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_wall', 16000, front=1.76, low=-0.72)]),
    'zc_dirt_split': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_split', 14000, front=1.80, low=-0.74)]),
    'zc_dirt_trunk': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_trunk', 14000, front=1.76, low=-0.74)]),
    'zc_dirt_span': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_span', 14500, front=1.74, low=-0.74)]),
    'zc_dirt_tier': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_tier', 14500, front=1.94, low=-0.76)]),
    'zc_dirt_gully': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_gully', 14500, front=1.94, low=-0.74)]),
    'zc_dirt_midden': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_midden', 14500, front=1.80, low=-0.74)]),
    'zc_dirt_crust': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_crust', 14500, front=1.82, low=-0.74)]),
    'zc_dirt_back': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_back', 13500, front=1.70, low=-0.72)]),
    'zc_dirt_hump': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('dirt_hump', 13500, window={0: (-0.012, 4.012), 1: (-0.70, 0.48), 2: (-1.10, 1.72)})]),
    'zc_pave_rag': dict(size=2048, rays=6, pieces=[pave('pave_rag', 9500, front=1.62, veil=81)]),
    'zc_pave_bite': dict(size=2048, rays=6, pieces=[pave('pave_bite', 9500, front=1.62)]),
    'zc_pave_long': dict(size=2048, rays=6, pieces=[pave('pave_long', 8500, front=1.58)]),
    'zc_pave_log': dict(size=2048, rays=6, pieces=[pave('pave_log', 12000, front=1.82, low=-0.72, veil=81)]),
    'zc_pave_slant': dict(size=2048, rays=6, pieces=[pave('pave_slant', 12000, front=1.66, low=-0.70)]),
    'zc_pave_boulder': dict(size=2048, rays=6, pieces=[pave('pave_boulder', 11000, front=1.96, low=-0.76)]),
    'zc_pave_mill': dict(size=2048, rays=6, pieces=[pave('pave_mill', 11000, front=1.78, low=-0.70)]),
    'zc_pave_silt': dict(size=2048, rays=6, pieces=[pave('pave_silt', 10000, front=1.98, low=-0.72)]),
    # 有水的房间，路沿底下水边上的三件
    'zc_brink_slab': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_slab', 7000, 3.6, 3.00)]),
    'zc_brink_gap': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_gap', 8000, 3.8, 3.00)]),
    'zc_brink_spit': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_spit', 7000, 4.0, 3.70)]),
    'zc_brink_ledge': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_ledge', 8000, 4.4, 3.70)]),   # 三层石层从路沿底下一级一级伸进水里，往左沉
    'zc_brink_road': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_road', 9000, 5.2, 4.40)]),     # 沉在水里的一段老路：大石板缝还对得齐，整片往右前头歪下去
    'zc_brink_rocks': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_rocks', 9000, 4.4, 3.40)]),   # 从坡上滚下来的四块大石头，左大右小，一块比一块沉得深
    'zc_brink_wall': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_wall', 9000, 4.2, 2.90)]),     # 路脚的石墙整片滑下去，斜着靠在路根上，右边裂开一截
    'zc_brink_wrack': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_wrack', 11000, 5.4, 2.60)]),    # 发大水冲下来的烂枝碎草，搅成一长溜，一根大树杈斜着拦在当中
    'zc_brink_fan': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_fan', 8000, 4.4, 3.40)]),       # 路基漏出来的石子，一扇铺进水里
    'zc_brink_silt': dict(size=2048, rays=8, quiet=4.8, pieces=[brink('brink_silt', 9000, 8, 2.40)]),   # 一溜淤泥，八米，贴着路根
    'zc_brink_grit': dict(size=2048, rays=8, quiet=4.8, pieces=[brink('brink_grit', 11000, 8, 2.50)]),   # 一溜碎石，八米
    'zc_brink_shard': dict(size=2048, rays=8, quiet=4.8, pieces=[brink('brink_shard', 11000, 8, 2.70)]),   # 一溜碎石板，八米
    'zc_brink_row': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_row', 9000, 4.2, 2.70)]),   # 一排往左倒下去的石板，一块靠着一块
    'zc_brink_spur': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_spur', 9000, 4.8, 3.80)]),   # 挑水的石垛子：三角形的乱石堆，尖朝外，左边一层一层矮下去
    'zc_brink_weir': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_weir', 9000, 5.6, 4.00)]),   # 拦鱼的石头：两溜石头往外收成一个口
    'zc_brink_wash': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_wash', 9000, 4, 2.90)]),   # 洗衣裳的斜石板，当中磨得光
    'zc_brink_lintel': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_lintel', 9000, 5.2, 3.90)]),   # 旧桥上拆下来的两条长石板，断了一条
    'zc_brink_crib': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_crib', 9000, 4.6, 3.20)]),   # 装石头的木笼，散了，石头淌进水里
    'zc_brink_cobble': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_cobble', 11000, 5.2, 3.60)]),   # 一滩大圆石头，左后头高
    'zc_brink_clod': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_clod', 9000, 5, 3.30)]),   # 路根的土坎一块一块往外掰，缝里灌着水
    'zc_brink_halves': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_halves', 10000, 4.8, 3.20)]),   # 一整块大石头裂成三瓣，缝两边的茬口还对得上
    'zc_brink_tufa': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_tufa', 9000, 5, 3.70)]),   # 石灰华：一个比一个低的浅池子
    'zc_brink_mire': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_mire', 9000, 5.4, 3.60)]),   # 牛下水踩出来的烂泥坡
    'zc_brink_tiles': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_tiles', 11000, 4.8, 3.10)]),   # 翻修屋顶倒下来的碎瓦
    'zc_brink_delta': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_delta', 8000, 6, 3.80)]),   # 沟水带下来的一片浅沙滩，几条弯沟分成几瓣
    'zc_brink_pier': dict(size=1024, rays=8, quiet=4.8, pieces=[brink('brink_pier', 9000, 5.6, 4.10)]),   # 旧桥的桥台和一个桥墩的底脚
    'zc_dirt_log': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_log', 13000, front=1.66)]),
    'zc_dirt_flood': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_flood', 12000, front=1.80)]),
    'zc_dirt_cobble': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_cobble', 14000, front=1.80)]),
    'zc_dirt_wattle': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_wattle', 14000, front=1.88, low=-0.69, step=0.008, core=500)]),
    'zc_dirt_slump': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_slump', 12000, front=2.00, low=-0.73)]),
    'zc_dirt_rise': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('dirt_rise', 14000, window={0: (-0.012, 4.012), 1: (-0.66, 1.14), 2: (-1.10, 1.66)}, core=500)]),
    'zc_dirt_fall': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[way('dirt_fall', 14500, window={0: (-0.012, 4.012), 1: (-1.66, 0.13), 2: (-1.10, 1.68)}, core=500)]),
    'zc_dirt_turf': dict(size=2048, rays=6, calm=True, quiet=5.2, pieces=[dirt('dirt_turf', 11000, front=1.58)]),
}

# 连成长条拍过照，路沿底下那条黑里还有几处比天亮，又压了一道：烘完、quiet 过了，make.py 照这张表接着压（quiet.py 的 under、spot、pale、cap）。
# under 是走的面往下几米起才压，spot 是 x、z、半径，都是件自己的坐标。
LIP = [(round(-1.92 + 0.32 * i, 2), 0.86, 0.22) for i in range(13)]            # 泥路的路沿，从左到右一溜
PRESS = {
    'zc_pave_cut': [dict(under=-0.10, cap=4.2)], 'zc_pave_crag': [dict(under=-0.03, cap=4.2),          # 腰上横着的一条像枯枝、右边垂下来的一条像挂了根线，压没了
                     dict(under=-0.235, cap=0.6, spot=[(-0.95, 1.30, 0.22), (-0.65, 1.25, 0.26), (-0.40, 1.42, 0.16)]), dict(under=-0.15, cap=0.6, spot=[(1.38, 1.06, 0.13), (1.46, 1.26, 0.15)])],
    'zc_pave_down': [dict(under=-0.10, cap=4.2), dict(spot=[(0.55, 0.22, 0.62)], pale=0.105, cap=5.0)],
    'zc_pave_two': [dict(under=-0.03, cap=4.4), dict(spot=[(0.18, 0.98, 0.20), (-0.22, 0.98, 0.14), (0.46, 0.98, 0.14), (-0.44, 0.98, 0.14), (0.88, 0.98, 0.14)], cap=3.6)],
    **{'zc_pave_' + n: [dict(under=-0.03, cap=4.4)] for n in 'bite brace cob drum fall flake hang hole jut log long mill pair pier pull rag rock sag shard slant spill split vein'.split()},
    **{'zc_pave_' + n: [dict(under=-0.03, cap=4.3)] for n in 'mass cleft board'.split()},
    'zc_dirt_rock': [dict(spot=LIP + [(-1.93, 0.87, 0.17), (-0.2, 0.95, 0.24), (0.45, 0.7, 0.24)], cap=4.3), dict(spot=[(-0.4, 0.97, 0.22), (-0.16, 1, 0.18)], cap=3.7)],
    'zc_dirt_wall': [dict(spot=LIP + [(0.35, 0.84, 0.18), (-0.02, 0.81, 0.18)], cap=4.3)],
    'zc_dirt_gully': [dict(spot=LIP + [(1.59, 0.94, 0.18)], cap=4.3)],
    'zc_dirt_root': [dict(spot=LIP + [(-1.93, 0.87, 0.17)], cap=4.3)],
    'zc_dirt_slump': [dict(spot=LIP + [(-1.93, 0.87, 0.17)], cap=4.3)],
    'zc_dirt_trunk': [dict(spot=LIP + [(1.8, 0.87, 0.2)], cap=4.3)],
    'zc_dirt_crust': [dict(spot=LIP + [(-1.93, 0.87, 0.17)], cap=4.3)],
    'zc_dirt_wattle': [dict(spot=LIP, cap=4.3)],
    'zc_dirt_back': [dict(spot=LIP, cap=4.3)],
    'zc_dirt_flood': [dict(spot=LIP + [(-1.93, 0.87, 0.17)], cap=4.3)],
    'zc_dirt_split': [dict(spot=LIP + [(1.84, 0.84, 0.22)], cap=4.3)],
    'zc_dirt_stone': [dict(spot=LIP + [(-0.12, 0.68, 0.18), (0.12, 0.51, 0.18)], cap=4.3)],
    'zc_dirt_tier': [dict(spot=LIP + [(-1.93, 0.87, 0.17)], cap=4.3)],
    'zc_dirt_span': [dict(spot=LIP + [(-1.93, 0.87, 0.17), (-0.36, 0.75, 0.18)], cap=4.3)],
    'zc_dirt_midden': [dict(spot=LIP + [(1.8, 0.84, 0.18)], cap=4.3)],
    'zc_verge_rut': [dict(spot=[(2.77, 1.57, 0.3), (2.48, 2.47, 0.22), (2.52, 1.37, 0.22), (1.52, 1.5, 0.22), (1.6, 1.2, 0.3), (2, 1.2, 0.3), (2.4, 1.3, 0.3), (2.8, 1.5, 0.35), (3.1, 1.2, 0.3), (2.8, 1.95, 0.28)], cap=4.3)],
    'zc_verge_field': [dict(spot=[(2.99, 1.61, 0.28)], cap=4.3)],
    'zc_pave_silt': [dict(spot=[(-0.54, 1.16, 0.25)], cap=4.3)],
    'zc_brink_delta': [dict(spot=[(-1.55, 1.35, 0.32), (-1.84, 1.53, 0.32)], cap=4.3)],
    'zc_brink_rocks': [dict(spot=[(-0.98, 1.44, 0.22), (-1.25, 1.3, 0.28)], cap=4.3)],
    'zc_verge_drain': [dict(spot=[(-1.98, 1.41, 0.34), (-2.48, 1.54, 0.22), (-1.7, 1.33, 0.22)], cap=4.4)],
    'zc_verge_karst': [dict(spot=[(-1.8, 2.61, 0.24), (-2.3, 2.22, 0.22)], cap=4.4)],
    'zc_brink_lintel': [dict(spot=[(-1.77, 1.35, 0.25)], cap=4.4)],
}
for _n, _q in PRESS.items():
    SETS[_n]['press'] = _q
