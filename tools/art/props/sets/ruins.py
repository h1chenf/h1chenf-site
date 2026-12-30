"""废墟残件这条串的清单。怎么写见 nature.py。
least：落在外头的石头是单独一块，最小到最大那块的千分之几还留着（要 ruin_make.py 来跑，它认这个）。
"""
SETS = {
    'zc_ruin_breach': dict(size=2048, rays=8, pieces=[dict(src='ruin_breach', faces=17000, dense=1.0, step=0.0095, far=0.45, least=0.0006)]),
    'zc_ruin_heap': dict(size=2048, rays=8, pieces=[dict(src='ruin_heap', faces=15000, dense=1.0, step=0.0085, far=0.45, least=0.0006)]),
    'zc_ruin_mill': dict(size=2048, rays=10, pieces=[dict(src='ruin_mill', faces=11000, dense=1.0, step=0.0065, far=0.40, least=0.0010)]),
    'zc_ruin_well': dict(size=2048, rays=10, pieces=[dict(src='ruin_well', faces=9000, dense=1.0, step=0.0065, far=0.40, least=0.0010)]),
}
