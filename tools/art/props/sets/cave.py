"""洞口和地底的石头这条串的清单。写法见 sets/nature.py。
大件（八米的洞口）网格照 3 厘米一格建，贴图 2048，一像素大约 1 厘米；两三米的细一倍。"""
SETS = {
    'zc_mouth_split': dict(size=2048, rays=16, pieces=[dict(src='mouth_split', faces=16000, dense=1.0, step=0.032, far=1.2, rain=(160000, 0.020, 500, 0.998))]),
    'zc_cavewall_scoop': dict(size=2048, rays=16, pieces=[dict(src='cavewall_scoop', faces=9000, dense=1.0, step=0.020, far=0.9, rain=(120000, 0.014, 500, 0.998))]),
    'zc_drip_seam': dict(size=2048, rays=16, pieces=[dict(src='drip_seam', faces=11000, dense=1.0, step=0.011, far=0.5, close=True, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_dam': dict(size=2048, rays=16, pieces=[dict(src='rim_dam', faces=10000, dense=[1.0, 1.0, 0.8], step=0.011, far=0.4, rain=(40000, 0.012, 300, 0.998))]),
}
