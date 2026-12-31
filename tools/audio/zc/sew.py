"""碎了、换一段壳的那三回：全黑里只剩血条，多的那一块盖上去，三针一针一针收紧（taper/ui/blood.gd）。贴在跟前，很轻，比剪线那一下小得多。
一块料子一整道：盖上去、嗤、嗤、嗤，一针比一针紧，最后一针勒住。粗布是他手腕上缠的，皮子是胸前那块，大衣是披上去的。
哪一刻收紧照 blood.gd 的 DROP、PULL、SLOW 算，那边改了，这儿跟着改，再跑一遍 make5.py sew_。"""
from .limbs import *
from .foes import _fin
from .body import _lay
DROP, PULL, TIE, SLOW = 9., 5., 4., .7
START = [(DROP + PULL * i) / SLOW / 60 for i in range(3)]; LONG = TIE / SLOW / 60          # 第几秒开始抽线、抽多久勒住
STUFF = (dict(f=(1700, 3100), rough=.50, body=(300, 2300), rate=(330, 760), w=4.2e-5),          # 粗布：线从麻眼里过，毛
         dict(f=(950, 1750), rough=.62, body=(150, 1100), rate=(190, 430), w=9e-5),             # 皮子：线从锥眼里勒过去，涩，低一截
         dict(f=(1150, 2000), rough=.42, body=(100, 800), rate=(240, 540), w=7e-5))             # 大衣：厚，湿，闷
def tug_(rng, t, starts, T, keep=.20):
    """一根线从头抽到尾，三回使劲：每回越抽越紧，勒住了松一口，不全停。试过抽一下停一下，隔得匀，垫着闷雨像三声枪响"""
    e = np.zeros(len(t)); k = np.zeros(len(t))
    for i, a in enumerate(starts):
        b = a + T; r = (.62, .80, 1.)[i]; u = np.clip((t - a) / T, 0, 1); x = np.where(t < b, np.sin(np.pi / 2 * np.clip(u / .85, 0, 1)) ** 2, np.exp(-np.maximum(t - b, 0) / (.016 if i < 2 else .012))) * (t >= a) * r; k = np.where((t >= a) & (x >= e), i + u, k); e = np.maximum(e, x)
    hold = keep * np.clip((t - starts[0]) / .05, 0, 1) * np.where(t < starts[2], 1., 0.); return np.maximum(e, hold), k
def twist(rng, n, e, q, lo, hi, w):
    """线是拧起来的，一股一股从眼儿里硌过去："嘶吱"。抽得快就密，一回比一回紧，密得高一点；隔得不太匀，不成调"""
    u = q % 1.; v = np.clip(np.minimum(u / .35, (1.04 - u) / .22), .25, 1); f = (lo + (hi - lo) * v) * (1 + .13 * np.floor(q)) * np.exp(wander(rng, n, 45, .10)); ph = np.cumsum(f) / FS; i = np.nonzero(np.diff(np.floor(ph)) > 0)[0]; i = i[e[i] > .03]
    a = e[i] * rng.lognormal(0, .35, len(i)); return grit(rng, i / FS + rng.normal(0, .12, len(i)) / f[i], a, w, n / FS + .01, 1.35)[:n]
def s_sew(rng, k=0, parts=None):
    K = STUFF[k]; D = START[2] + LONG + .20; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); az = -17 + rng.uniform(-3, 3); w = rng.uniform(.95, 1.06)
    # 盖上去：料子从上头落下来，前快后慢，贴住
    v = lambda u: np.exp(-.5 * ((u * D - .115) / np.where(u * D < .115, .048, .040)) ** 2); add('drop', unit(rub(rng, D, K['body'][0], K['body'][1] * 1.7, v, 38, .7), 25), -9, az, -14, .5)
    st = [a + rng.normal(0, .004) for a in START]; e, q = tug_(rng, t, st, LONG * rng.uniform(.96, 1.04)); f = (K['f'][0] + (K['f'][1] - K['f'][0]) * np.clip(q / 3, 0, 1) ** .8) * w * (.86 + .14 * np.clip(e, 0, 1))
    add('twist', unit(twist(rng, n, e, q, *K['rate'], K['w']), 12), 0, az, -10, .45, False)
    add('thread', unit(lay(rng, n, f, e, K['rough']), 12), -6, az, -10, .45)
    add('eye', unit(bp(rng.standard_normal(n), K['f'][0] * 1.6, 9500, 1) * np.exp(wander(rng, n, 330, .7)) * e ** 1.2, 12), -7 if k == 0 else -13, az, -10, .45, False)          # 线上的毛刮着眼儿的边
    for i, a in enumerate(st):             # 勒住：麻丝吃上劲，料子跟着一紧
        b = a + LONG; g = (-5., -2.5, 0)[i]; add(f'fibre{i}', z(unit(strand(rng, .016, 3 + i, 7e-5), 4), max(0., b - .014)), g - (8 if k == 0 else 11), az, -10, .45, False)
        c = lambda u, b=b: np.exp(-.5 * ((u * D - b + .004) / .020) ** 2); add(f'tight{i}', unit(rub(rng, D, K['body'][0], K['body'][1], c, 70, .8), 12) if k != 1 else z(unit(lp(hide(rng, .07, 2, 160, 900), 2200, 1), 8), b - .035), g - (9, 7, 7)[k], az, -14, .5)
    return _fin(rng, n, L, START[2] + LONG, 0., .02, 1.2, -30, .16, 2200, -54, parts)
CN_ = ('粗布', '皮子', '大衣')
SEW = {f'sew_{k}': ((lambda r, k=k, parts=None: s_sew(r, k, parts)), f'24_黑屏里缝一块/{k}{CN_[k]}', 4, 2.2, START[2] + LONG, 'sew') for k in range(3)}
