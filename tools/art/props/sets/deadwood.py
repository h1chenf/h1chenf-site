"""枯树、树桩、倒木、露在外头的根、藤这条串的清单。怎么写见 sets/nature.py。"""
RAIN = (40000, 0.012, 260, 0.998)
SETS = {
    'zc_snag_wind': dict(size=2048, rays=5, pieces=[dict(src='snag_wind', careful='round', faces=10500, dense=1.0, step=0.009, far=0.45, thick=True, rain=RAIN, twig=0.55)]),
    'zc_fallen_root': dict(size=2048, rays=5, pieces=[dict(src='fallen_root', careful='round', faces=10900, dense=1.0, step=0.010, far=0.45, thick=True, rain=RAIN, twig=0.55)]),
    'zc_snag_split': dict(size=2048, rays=5, pieces=[dict(src='snag_split', careful='round', faces=12500, dense=1.0, step=0.009, far=0.45, thick=True, rain=RAIN, twig=0.55)]),
    'zc_stump_torn': dict(size=2048, rays=5, pieces=[dict(src='stump_torn', careful='round', faces=8500, dense=1.0, step=0.0065, far=0.35, thick=True, rain=(40000, 0.010, 200, 0.998), twig=0.9)]),
    'zc_vine_hang': dict(size=2048, rays=5, pieces=[dict(src='vine_hang', careful='round', faces=7000, dense=1.0, step=0.0055, far=0.20, thick=True, twig=0.8, rain=(30000, 0.008, 300, 0.998))]),
    'zc_snag_rock': dict(size=2048, rays=5, pieces=[dict(src='snag_rock', careful='round', faces=12500, dense=1.0, step=0.009, far=0.45, thick=True, rain=RAIN, twig=0.55)]),
    'zc_snag_lean': dict(size=2048, rays=5, pieces=[dict(src='snag_lean', careful='round', faces=10400, dense=1.0, step=0.009, far=0.45, thick=True, rain=RAIN, twig=0.50)]),
    'zc_snag_drown': dict(size=2048, rays=5, pieces=[dict(src='snag_drown', careful='round', faces=8500, dense=1.0, step=0.009, far=0.45, thick=True, rain=RAIN, twig=0.60)]),
    'zc_snag_shrub': dict(size=2048, rays=5, pieces=[dict(src='snag_shrub', careful='round', faces=6500, dense=1.0, step=0.0065, far=0.35, thick=True, rain=RAIN, twig=0.60)]),
    'zc_snag_sapling': dict(size=2048, rays=5, pieces=[dict(src='snag_sapling', careful='round', faces=6500, dense=1.0, step=0.0065, far=0.35, thick=True, rain=RAIN, twig=0.65)]),
    'zc_fallen_snap': dict(size=2048, rays=5, pieces=[dict(src='fallen_snap', careful='round', faces=12500, dense=1.0, step=0.0085, far=0.45, thick=True, rain=RAIN, twig=0.55)]),
    'zc_fallen_bough': dict(size=2048, rays=5, pieces=[dict(src='fallen_bough', careful='round', faces=8000, dense=1.0, step=0.0075, far=0.40, thick=True, rain=RAIN, twig=0.60)]),
    'zc_stump_hollow': dict(size=2048, rays=6, pieces=[dict(src='stump_hollow', careful='round', faces=9500, dense=1.0, step=0.0065, far=0.40, thick=True, rain=(40000, 0.010, 200, 0.998), twig=0.9)]),
    'zc_fallen_log': dict(size=2048, rays=6, pieces=[dict(src='fallen_log', careful='round', faces=11500, dense=1.0, step=0.0065, far=0.40, thick=True, rain=(40000, 0.010, 200, 0.998), twig=0.9)]),
    'zc_stump_saw': dict(size=2048, rays=6, pieces=[dict(src='stump_saw', careful='round', faces=8000, dense=1.0, step=0.0055, far=0.35, thick=True, rain=(40000, 0.009, 200, 0.998), twig=0.9)]),
    'zc_root_bank': dict(size=2048, rays=6, pieces=[dict(src='root_bank', careful='round', faces=11500, dense=1.0, step=0.0070, far=0.40, thick=True, rain=(40000, 0.010, 200, 0.998), twig=0.8)]),
    'zc_root_run': dict(size=2048, rays=6, pieces=[dict(src='root_run', careful='round', faces=10000, dense=1.0, step=0.0060, far=0.35, thick=True, rain=(40000, 0.009, 200, 0.998), twig=0.8)]),
    'zc_root_wall': dict(size=2048, rays=6, pieces=[dict(src='root_wall', careful='round', faces=14500, dense=1.0, step=0.0070, far=0.40, thick=True, rain=(40000, 0.010, 200, 0.998), twig=0.7)]),
    'zc_vine_wall': dict(size=2048, rays=5, pieces=[dict(src='vine_wall', careful='round', faces=9500, dense=1.0, step=0.0055, far=0.20, thick=True, twig=0.75, rain=(30000, 0.008, 300, 0.998))]),
    'zc_vine_swag': dict(size=2048, rays=5, pieces=[dict(src='vine_swag', careful='round', faces=8500, dense=1.0, step=0.0060, far=0.22, thick=True, twig=0.75, rain=(30000, 0.008, 300, 0.998))]),
    'zc_vine_coil': dict(size=2048, rays=5, pieces=[dict(src='vine_coil', careful='round', faces=8000, dense=1.0, step=0.0055, far=0.22, thick=True, twig=0.8, rain=(30000, 0.008, 300, 0.998))]),
    'zc_vine_bramble': dict(size=2048, rays=5, pieces=[dict(src='vine_bramble', careful='round', faces=4000, dense=1.0, step=0.0050, far=0.22, thick=True, twig=0.8, rain=(30000, 0.008, 300, 0.998))]),
    'zc_snag_gate': dict(size=2048, rays=5, pieces=[dict(src='snag_gate', careful='round', faces=11500, dense=1.0, step=0.012, far=0.50, thick=True, rain=RAIN, twig=0.50)]),      # 第一章寨门口那棵，底图 18 号位
    'zc_snag_reach': dict(size=2048, rays=5, pieces=[dict(src='snag_reach', careful='round', faces=11500, dense=1.0, step=0.011, far=0.45, thick=True, rain=RAIN, twig=0.50)]),      # 第一章塌石那棵，底图 27 号位
    # 往下两样是拍照用的架子，不进资产库：挂藤的一对枯树、爬藤的一堵石墙
    'zc_prop_pair': dict(size=2048, rays=5, pieces=[dict(src='prop_pair', careful='round', faces=11000, dense=1.0, step=0.010, far=0.45, thick=True, rain=RAIN, twig=0.55)]),
    'zc_prop_wall': dict(size=2048, rays=6, pieces=[dict(src='prop_wall', careful='round', faces=9000, dense=1.0, step=0.010, far=0.40, thick=True, rain=RAIN, twig=0.9)]),
}
