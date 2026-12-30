"""崖壁和水岸这条串的清单。怎么写见 nature.py 开头。大件的格子、淋雨都放粗：一个像素五六毫米，格子三厘米够了。"""
SEE = (1, 1.4, 0.6)                         # 只从正面看：减面时先保左右和高低的轮廓
FALL = (260000, 0.030, 900, 0.998)          # 淋多少滴、格子多密、走多少步、一步剩几成
SETS = {
    'zc_cliff_a': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_a', faces=14000, dense=1.0, step=0.028, far=2.6, front=True, see=SEE, rain=FALL, window={1: (-8.5, -0.44)}),
    ]),
    'zc_cliff_b': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_b', faces=16000, dense=1.0, step=0.034, far=3.0, front=True, see=SEE, rain=FALL),
    ]),
    'zc_cliff_c': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_c', faces=16000, dense=1.0, step=0.030, far=2.8, front=True, see=SEE, rain=FALL),
    ]),
    'zc_shore_a': dict(size=2048, rays=8, pieces=[
        dict(src='shore_a', faces=13000, dense=1.0, step=0.018, far=1.2, front=True, see=SEE, rain=(200000, 0.016, 900, 0.998), window={1: (-1.04, 0.16), 2: (1.46, 4.05)}),
    ]),
    'zc_shore_b': dict(size=2048, rays=8, pieces=[
        dict(src='shore_b', faces=15000, dense=1.0, step=0.017, far=1.0, front=True, see=SEE, rain=(200000, 0.016, 900, 0.998), window={1: (-1.04, 0.06), 2: (1.46, 4.50)}),
    ]),
    'zc_mud_a': dict(size=2048, rays=8, pieces=[
        dict(src='mud_a', faces=12000, dense=[1.0, 1.0, 0.8], step=0.018, far=0.8, front=True, see=SEE, rain=(160000, 0.018, 700, 0.998), window={1: (-1.12, -0.70)}),
    ]),
}
