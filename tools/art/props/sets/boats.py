"""船和码头这条串里用石头那一套做的：只有系船的石头（_a 石头，_b 套在上头的缆绳）。船、码头、木桩、别的绳子是一块块木头搭的，清单在 boats/，用 boats/make.py 出。"""
SETS = {
    'zc_moor_stone': dict(size=1024, rays=16, pieces=[
        dict(src='moor_stone', faces=4700, dense=[1.0, 1.0, 1.0], step=0.0050, far=0.30, wet=True, least=0.002),      # wet：网格只照石头建，绳子另算
        dict(src='moor_rope', faces=460, dense=[2.0, 2.0, 2.0], step=0.0030, far=0.30, thick=True, twig=1.5, reach=0.006, window={0: (0.04, 0.27), 1: (0.60, 0.86), 2: (-0.10, 0.14)}),      # 绳扣照形状建，别处扫出来
    ]),
}
