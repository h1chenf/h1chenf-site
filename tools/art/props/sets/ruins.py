"""废墟残件这条串的清单。怎么写见 nature.py。
window：地面以下八九厘米再往下的不要。
least：落在外头的石头是单独一块，最小到最大那块的千分之几还留着。
wet：建网格时先把石头之间三厘米以内的缝填平（masonry_skin.hpp 的 grid_limb），省下的面给外头的棱；缝有多深由贴图来说。
"""
SETS = {
    'zc_ruin_breach': dict(size=2048, rays=8, pieces=[dict(src='ruin_breach', faces=20000, wet=True, dense=1.0, step=0.0095, window={1: (-0.09, 1.62)}, far=0.45, least=0.0006)]),
    'zc_ruin_heap': dict(size=2048, rays=8, pieces=[dict(src='ruin_heap', faces=18000, wet=True, dense=1.0, step=0.0085, window={1: (-0.09, 1.78)}, far=0.45, least=0.0006)]),
    'zc_ruin_mill': dict(size=2048, rays=10, pieces=[dict(src='ruin_mill', faces=12000, wet=True, dense=1.0, step=0.0065, window={1: (-0.09, 1.20)}, far=0.40, least=0.0010)]),
    'zc_ruin_well': dict(size=2048, rays=10, pieces=[dict(src='ruin_well', faces=10000, wet=True, dense=1.0, step=0.0065, window={1: (-0.09, 0.90)}, far=0.40, least=0.0010)]),
}
