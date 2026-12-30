"""灯和家什这条串的清单。怎么写见 nature.py 开头。每件自己一套贴图，不共用。"""
def one(src, faces, step, top, far=0.22, size=1024, low=-0.018, **k):
    """top = 多高（米）。底下只埋到 low，坐在地里的那面不建，贴图省给看得见的"""
    return dict(size=size, rays=8, pieces=[dict(src=src, faces=faces, step=step, far=far, dense=1.0, window={1: (low, top)}, **k)])


SETS = {
    'zc_trunk_rope': one('trunk_rope', 7600, 0.0042, 0.60),
    'zc_seat_bench': one('seat_bench', 5200, 0.0045, 0.56),
    'zc_jar_brim': one('jar_brim', 4200, 0.0055, 0.90, 0.30),
    'zc_pail_rope': one('pail_rope', 6400, 0.0034, 0.49, 0.20),
    'zc_cord_coil': one('cord_coil', 7600, 0.0044, 0.285, 0.12),
    'zc_cart_stuck': one('cart_stuck', 13000, 0.0070, 1.32, 0.30, size=2048),
    'zc_bundle_roll': one('bundle_roll', 6800, 0.0036, 0.42, 0.20),
    'zc_creel': one('creel_torn', 6800, 0.0036, 0.56, 0.20),
    'zc_bundle_sack': one('bundle_sack', 7200, 0.0036, 0.50, 0.20),
}
