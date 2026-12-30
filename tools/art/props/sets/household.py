"""灯和家什这条串的清单。怎么写见 nature.py 开头。每件自己一套贴图，不共用。"""
def one(src, faces, step=0.0042, far=0.22, size=1024, **k):
    return dict(size=size, rays=8, pieces=[dict(src=src, faces=faces, step=step, far=far, dense=1.0, **k)])


SETS = {
    'zc_trunk_rope': one('trunk_rope', 7200, 0.0042),
    'zc_seat_bench': one('seat_bench', 5200, 0.0045, close=True),
    'zc_jar_brim': one('jar_brim', 4200, 0.0055, 0.30),
    'zc_pail_rope': one('pail_rope', 5600, 0.0036, 0.20, close=True),
    'zc_cord_coil': one('cord_coil', 6800, 0.0044, 0.12),
    'zc_bundle_sack': one('bundle_sack', 4600, 0.0046, 0.20, close=True),
}
