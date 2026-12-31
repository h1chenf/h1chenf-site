"""废墟残件这条串的清单。怎么写见 nature.py。
window：地面以下八九厘米再往下的不要。
least：落在外头的石头是单独一块，最小到最大那块的千分之几还留着。
wet：建网格时先把石头之间三厘米以内的缝填平（masonry_skin.hpp 的 grid_limb），省下的面给外头的棱；缝有多深由贴图来说。
"""
SETS = {
    'zc_ruin_breach': dict(size=2048, rays=8, pieces=[dict(src='ruin_breach', faces=20000, wet=True, dense=1.0, step=0.0095, window={1: (-0.09, 1.62)}, far=0.45, least=0.0006)]),
    'zc_ruin_heap': dict(size=2048, rays=8, pieces=[dict(src='ruin_heap', faces=18000, wet=True, dense=1.0, step=0.0085, window={1: (-0.09, 1.78)}, far=0.45, least=0.0006)]),
    'zc_ruin_mill': dict(size=2048, rays=10, pieces=[dict(src='ruin_mill', faces=15000, wet=True, dense=1.0, step=0.0065, window={1: (-0.09, 1.03)}, far=0.40, least=0.0010)]),
    'zc_ruin_well': dict(size=2048, rays=10, pieces=[dict(src='ruin_well', faces=10000, wet=True, dense=1.0, step=0.0065, window={1: (-0.09, 0.90)}, far=0.40, least=0.0010)]),
    # ---- 第二批 ----
    'zc_ruin_corner': dict(size=2048, rays=8, pieces=[dict(src='ruin_corner', faces=20000, wet=True, dense=1.0, step=0.0095, window={1: (-0.09, 2.42)}, far=0.45, least=0.0006)]),
    'zc_ruin_prop': dict(size=2048, rays=8, pieces=[dict(src='ruin_prop', faces=20000, wet=True, dense=1.0, step=0.0090, window={1: (-0.09, 2.56)}, far=0.45, least=0.0006)]),
    'zc_ruin_stack': dict(size=2048, after=[dict(rough=0.75)], rays=8, pieces=[dict(src='ruin_stack', shift=[0.44, 0, 0], faces=15000, wet=True, dense=1.0, step=0.0062, window={1: (-0.09, 1.70)}, far=0.45, least=0.0010)]),
    'zc_ruin_trough': dict(size=2048, rays=10, pieces=[dict(src='ruin_trough', faces=14000, wet=True, dense=1.0, step=0.0060, window={1: (-0.09, 1.09)}, far=0.40, least=0.0010)]),
    'zc_ruin_quern': dict(size=1024, rays=14, pieces=[dict(src='ruin_quern', faces=8000, wet=True, dense=1.0, step=0.0048, window={1: (-0.09, 0.92)}, far=0.35, least=0.0015)]),
    'zc_ruin_slip': dict(size=2048, rays=8, pieces=[dict(src='ruin_slip', faces=18000, wet=True, dense=1.0, step=0.0090, window={1: (-0.09, 1.60)}, far=0.45, least=0.0008)]),
    'zc_ruin_sweep': dict(size=2048, rays=10, pieces=[dict(src='ruin_sweep', faces=10000, wet=True, dense=1.0, step=0.0062, window={1: (-0.09, 4.02)}, far=0.35, least=0.0015)]),
    # ---- 崖脚那间的两面大断墙：用 ruin_wallbake.py 烘，背面少占地方 ----
    'zc_ruin_gable': dict(size=2048, rays=8, pieces=[dict(src='ruin_gable', faces=20000, wet=True, dense=1.0, step=0.0160, window={1: (-0.09, 8.10)}, far=0.45, least=0.0004)]),
    'zc_ruin_window': dict(size=2048, rays=8, pieces=[dict(src='ruin_window', faces=20000, wet=True, dense=1.0, step=0.0120, window={1: (-0.09, 3.75)}, far=0.45, least=0.0004)]),
    # ---- 第三批：第一章底图上点名的三处。每处两件，原点是同一个，后头那件以后要拿走 ----
    'zc_ruin_drywell_base': dict(size=2048, rays=10, pieces=[dict(src='ruin_drywell_base', faces=12000, wet=True, dense=1.0, step=0.0064, window={1: (-0.09, 1.42)}, far=0.40, least=0.0010)]),
    'zc_ruin_drywell_lid': dict(size=1024, rays=12, pieces=[dict(src='ruin_drywell_lid', faces=4500, wet=True, dense=1.0, step=0.0046, far=0.40, least=0.0100)]),
    'zc_ruin_hatch_base': dict(size=2048, rays=10, pieces=[dict(src='ruin_hatch_base', faces=12000, wet=True, dense=1.0, step=0.0064, window={1: (-0.09, 1.76)}, far=0.40, least=0.0010)]),
    'zc_ruin_hatch_lid': dict(size=1024, rays=12, pieces=[dict(src='ruin_hatch_lid', faces=5000, wet=True, dense=1.0, step=0.0046, far=0.35, least=0.0050)]),
    'zc_ruin_barred_base': dict(size=2048, rays=10, pieces=[dict(src='ruin_barred_base', faces=12000, wet=True, dense=1.0, step=0.0074, window={1: (-0.09, 1.20)}, far=0.40, least=0.0010)]),
    'zc_ruin_barred_bar': dict(size=2048, rays=12, pieces=[dict(src='ruin_barred_bar', faces=8000, wet=True, dense=1.0, step=0.0060, window={1: (-0.09, 1.62)}, far=0.35, least=0.0020)]),
    'zc_ruin_barred_one': dict(size=2048, rays=12, pieces=[dict(src='ruin_barred_one', faces=8000, wet=True, dense=1.0, step=0.0064, window={1: (-0.09, 2.26)}, far=0.35, least=0.0040)], after=[dict(rough=0.9, tone=0.92)]),      # 单根的：崖脚前一间山石底下的口子用
    # ---- 第四批：采石头、运石头 ----
    'zc_ruin_quarry': dict(size=2048, rays=10, pieces=[dict(src='ruin_quarry', faces=16000, wet=True, dense=1.0, step=0.0070, window={1: (-0.09, 1.66)}, far=0.40, least=0.0008)]),
    'zc_ruin_sledge': dict(size=2048, rays=10, pieces=[dict(src='ruin_sledge', faces=14000, wet=True, dense=1.0, step=0.0056, window={1: (-0.09, 1.34)}, far=0.35, least=0.0012)]),
    # ---- 第五批：水推的磨、拖石头的 ----
    'zc_ruin_wheel': dict(size=2048, rays=10, pieces=[dict(src='ruin_wheel', faces=17000, wet=True, dense=1.0, step=0.0068, window={1: (-0.09, 2.12)}, far=0.35, least=0.0008)]),
    'zc_ruin_flume': dict(size=2048, rays=10, pieces=[dict(src='ruin_flume', faces=14000, wet=True, dense=1.0, step=0.0074, window={1: (-0.09, 2.04)}, far=0.35, least=0.0008)]),
    'zc_ruin_winch': dict(size=2048, rays=10, pieces=[dict(src='ruin_winch', faces=15000, wet=True, dense=1.0, step=0.0064, window={1: (-0.09, 1.76)}, far=0.35, least=0.0008)]),
    'zc_ruin_split': dict(size=2048, rays=10, pieces=[dict(src='ruin_split', faces=15000, wet=True, dense=1.0, step=0.0076, window={1: (-0.09, 1.70)}, far=0.35, least=0.0008)]),
    'zc_ruin_weir': dict(size=2048, rays=10, pieces=[dict(src='ruin_weir', faces=18000, wet=True, dense=1.0, step=0.0092, window={1: (-0.05, 1.08)}, far=0.35, least=0.0008)]),
    'zc_ruin_dugout': dict(size=2048, after=[dict(rough=0.6)], rays=10, pieces=[dict(src='ruin_dugout', faces=17000, wet=True, dense=1.0, step=0.0070, window={1: (-0.07, 1.62)}, far=0.35, least=0.0008)]),
    # ---- 第七批。石壁用 ruin_wallbake.py 烘，背面少占地方 ----
    'zc_ruin_face': dict(size=2048, after=[dict(rough=0.8, tone=0.9)], rays=8, pieces=[dict(src='ruin_face', faces=20000, wet=True, dense=1.0, step=0.0125, window={1: (-0.09, 3.15)}, far=0.45, least=0.0004)]),
    'zc_ruin_cage': dict(size=2048, rays=10, pieces=[dict(src='ruin_cage', faces=20000, thick=True, dense=1.0, step=0.0078, window={1: (-0.07, 1.68)}, far=0.35, least=0.0004)], after=[dict(rough=0.85, tone=0.9)]),      # 用 ruin_seen.py 烘：荆条一根一根扫成圆条子
    'zc_ruin_hammer': dict(size=2048, after=[dict(rough=0.7, tone=0.92)], rays=10, pieces=[dict(src='ruin_hammer', faces=16000, wet=True, dense=1.0, step=0.0068, window={1: (-0.09, 1.34)}, far=0.35, least=0.0008)]),
    # ---- 第八批 ----
    'zc_ruin_grown': dict(size=2048, rays=10, pieces=[dict(src='ruin_grown', faces=15000, wet=True, dense=1.0, step=0.0072, window={1: (-0.09, 3.71)}, far=0.35, least=0.0006)]),
    'zc_ruin_slide': dict(size=2048, rays=8, pieces=[dict(src='ruin_slide', faces=20000, wet=True, dense=1.0, step=0.0100, window={1: (-0.09, 3.09)}, far=0.40, least=0.0006)], after=[dict(rough=0.9, tone=0.84)]),
    # ---- 第九批。影子主美过了 ----
    'zc_ruin_shaft': dict(size=2048, rays=8, pieces=[dict(src='ruin_shaft', faces=20000, wet=True, dense=1.0, step=0.0095, window={1: (-0.09, 3.00)}, far=0.40, least=0.0006,
                               wood=dict(faces=2400, step=0.005, box=((-2.12, 0.30), (2.00, 2.60), (-0.10, 0.44))))], after=[dict(rough=0.62, tone=0.93)]),      # 磨出槽的那根木头要多分面，单独建：用 ruin_fine.py 烘
}
