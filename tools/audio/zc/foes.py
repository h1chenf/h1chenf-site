"""两只怪的声音：落壁影、濡墨鹤。没有叫声，都是它们身上的料子弄出来的：湿布、墨、骨头一样细的腿、扎进石头的喙。
听得出的规矩（全游戏的怪都照这个来）：架得住的招，金芒亮起来那一刻有一声灯芯爆开的脆响（gold）；架不住的招没有这一声，底下是水往回一吸，越吸越沉（red）。
每个函数返回立体声；最要紧的那一刻在第几秒，写在最底下 FOES 那张表里。"""
from .body import *
from .body import _lay
from .blade import _slide
from .rain import eave_drop
SKIP = set(); BIAS = {}          # 试的时候用：拿掉哪几层、哪几层加减几分贝
def _fin(rng, n, L, lead=.004, pk=.3, tau=.008, dv=1.6, ec=-15, tl=.32, dk=3200, th=-58, parts=None):
    if SKIP or BIAS: L = {k: (v[0], v[1] + BIAS.get(k, 0.), *v[2:]) for k, v in L.items() if not any(k == q or k.startswith(q + '_') for q in SKIP)}
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()})
    y = punch(mix2(n, L.values()), lead, pk, tau, dv); return trim(together(y, alley(rng, y, ec, 1., tl, dk)), th)
def _air(rng, n, fn): return fn(np.arange(n) / FS)
def flow(rng, n, lo, hi, e, k=220., slow=24., wet=.42):
    """水贴着东西淌过去：一片匀的，只微微地起伏。起伏深了就碎成噼啪声，像火"""
    return bp(rng.standard_normal(n), lo, hi, 1) * np.exp(wander(rng, n, k, wet) + wander(rng, n, slow, .32)) * e
def swell(t, T, p=2.2, off=.030): return np.where(t < T, np.clip(t / T, 0, 1) ** p, np.exp(-np.maximum(t - T, 0) / off))
def rain_down(rng, dur, t0, m, up=1.2, big=.45, wet=.75, plop=None, gap=None):
    """甩起来的墨点子落回石头上，隔一会儿，越来越稀。一颗一颗数得清：试过，撒得密了像放屁。plop 是"咚"的那半声留多少，gap 是两颗之间最少隔几秒（从多少到多少）"""
    k = int(np.clip(round(m * .30), 4, 18)); v = np.abs(rng.normal(0, up, k)) + .45; t = t0 + 2 * v / 9.8 * rng.uniform(.8, 1.2, k); x = np.zeros(smp(dur))
    if gap:
        o = np.argsort(t); t = t[o]; v = v[o]
        for i in range(1, k): t[i] = max(t[i], t[i - 1] + rng.uniform(*gap))
    q = t < dur - .12
    for a, u in zip(t[q], v[q]): put(x, eave_drop(rng, rng.uniform(1.2, 2.0) + 1.3 * big, rng.uniform(2.0, 3.2) + 2.0 * big, 1., wet + .1 if plop is None else plop, .16), a, rng.lognormal(0, .7) * (u / up) ** .4)
    return x
def runoff(rng, n, e, lo=480, hi=4600, rate=75., rm=2.0, k=210., slow=16., bub=.8):
    """水从身上往下淌：一片匀的水声，里头夹着大大小小的泡。光有前一样像远处的炮，光有后一样像鸽子叫。e 是 0 到 1 的多少"""
    q = swept(rng, n, rate * e); d = n / FS; q = q[q < d - .1]; b = fizz(rng, d, q, rng.gamma(1.5, .6, len(q)) * np.interp(q, np.arange(n) / FS, e) ** .5, rm, .55, .6, 10., grow=.3, short=2.0, rise=(-.12, .0)); return unit(flow(rng, n, lo, hi, e, k, slow), 40) + bub * unit(b, 40)
def splash2(rng, dur, t0, n, out, up, big=.3, wet=.5):
    """同 splash：往外挤的那一圈照旧，落回来的换成一颗一颗的"""
    return splash(rng, dur, t0, n, out, up, big, wet)[0], rain_down(rng, dur, t0 + out * .5, n * .08, up, big, wet)
def wring(rng, dur, k=9, lo=150, hi=1500, grow=1.4):
    """湿布拧紧、筋一样的长颈往回收：一口匀匀的摩擦越收越紧、越来越高，里头一格一格地涩一下。不能敲，一敲就像远处放炮"""
    n = smp(dur + .08); t = np.arange(n) / FS; u = np.clip(t / dur, 0, 1); q = dur * (1 - (1 - np.arange(k + 1) / k) ** (1 / grow)); st = np.ones(n)
    for a in q[1:-1]: st *= 1 - rng.uniform(.25, .6) * np.exp(-.5 * ((t - a - rng.normal(0, .01)) / rng.uniform(.010, .020)) ** 2)
    f = lo * 2.6 * (hi / lo / 4.6) ** u; y = unit(_slide(rng.standard_normal(n), f, 1.8, FS), 25) + .6 * unit(rub(rng, dur + .08, lo * 2.6, hi * 2.6, lambda v: np.ones_like(v), 70, .45)[:n], 25); return unit(y * swell(t, dur, grow, .02) * np.exp(wander(rng, n, 16, .35)) * st, 15)
def pry(rng, T=.26, m=6, f0=1.):
    """喙卡在石缝里往外别：石头咬着喙，一格一格地错开，"咯、咯咯"，最后松一下，蹦两粒碎石"""
    D = T + .30; n = smp(D); t = np.arange(n) / FS; y = np.zeros(n); q = np.r_[np.sort(T * rng.uniform(.08, .95, m)), T]; g = np.r_[rng.uniform(.25, .7, m) * (.5 + .5 * q[:-1] / T), 1.]
    for a, u in zip(q, g): put(y, unit(snap(rng, np.array([620., 1150, 1980, 3300]) * f0 * rng.uniform(.88, 1.12), (.0085, .0070, .0055, .004), 7e-5, 3, .0022), 4), a, u)
    r = unit(bp(rng.standard_normal(n), 300, 2400, 1) * swell(t, T, 1.4, .018) * np.exp(wander(rng, n, 14, .25)), 20); c = unit(chip(rng, D, T + .03 + rng.gamma(2., .04, 4), rng.lognormal(-.5, .5, 4), 900, 3200, (.002, .006), 1), 4); return y + .08 * r + .22 * c
def claw(rng, f0=300., k=1.):
    """细硬的爪子扣在湿木头上：木头"笃"一下，紧跟着指甲刮半寸"""
    n = smp(.2); x = tap(rng, 4, 1.1e-4, .0016, .2)[:n]; f = f0 * np.array([1., 1.63, 2.41, 3.9, 6.1]) * rng.uniform(.93, 1.08, 5); w = modes(x, f, np.array([.045, .034, .024, .015, .009]) * k, [1., .9, .7, .45, .3]); t = swept(rng, n, 2600 * np.exp(-((np.arange(n) / FS - .035) / .018) ** 2)); s = grit(rng, t, rng.lognormal(0, .8, len(t)) * rng.choice([-1, 1], len(t)), 6e-5, .2, 1.6)[:n]; return unit(w, 5) + .30 * unit(x, 2) + .28 * unit(bp(s, 900, 7000, 1), 8)
def stab_stone(rng, D, hard=1., n=18, bits_=10):
    """喙扎进石地：石头"咔"地裂一个小口，不响，几毫秒就停，碎石子跟着崩出去"""
    m = smp(D); y = np.zeros(m); put(y, unit(tap(rng, 9, 7e-5, .0024, .08), 3), 0., 1.); put(y, unit(crust(rng, .25, n, .009, 620, 3600, 1.2), 6), .001, .9)
    x = push(smp(.08), .0006, .0018); put(y, unit(modes(np.diff(x, prepend=0.), np.array([238., 395, 640, 1010, 1660, 2600]) * rng.uniform(.93, 1.08) * rng.uniform(.98, 1.03, 6), np.array([.036, .030, .022, .015, .010, .007]), [.8, 1, 1, .8, .6, .45]), 5), .0004, .95 * hard)
    t = .05 + rng.gamma(2.2, .07, bits_); a = rng.lognormal(-.4, .7, bits_); q = t < D - .1; c = chip(rng, D, t[q], a[q], 900, 3600, (.002, .006), 2); return y, unit(c, 6)

# ================= 两样通用的记号 =================
def gold(rng, lead=.004, parts=None):
    """能架：灯芯爆了一下，"啪、噼嚓"。头一下最脆，后头跟着几粒火星子，不到十分之一秒，干的，雨里一下就跳出来"""
    D = .34; n = smp(D); L, z, add = _lay(rng, n, lead); a = 5 * rng.choice([-1, 1]); m = rng.integers(5, 8); t = np.r_[0., np.sort(rng.gamma(1.5, .016, m))]; g = np.r_[.9, rng.uniform(.25, .7, m)]
    add('pop', z(unit(snaps(rng, .16, t + .0008, g, 1500, 4800, (.006, .014), (2.0e-5, 4.4e-5)), 3)), 0, a, -2, 1.3, False)
    k = smp(.09); add('puff', z(unit(bp(rng.standard_normal(k), 480, 2400, 1) * push(k, .0006, .008), 4)), -3, a, -4, 1.4)
    add('siz', z(unit(hiss(rng, .26, .002, .010, .085, .35, 2600, 11500), 12), .001), -9, a + 10, -2, 1.3, False)
    return _fin(rng, n, L, lead, .1, .004, 2.4, -19, .22, 5200, -56, parts)
def red(rng, T=.50, parts=None):
    """架不住：水贴着地往回一吸，越吸越沉，到打过来的那一刻正好收住。T 是收住的那一刻"""
    D = T + .20; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = swell(t, T, 1.9, .022)
    f = 1100 * (260 / 1100) ** np.clip(t / T, 0, 1); add('suck', unit(_slide(rng.standard_normal(n), f, 1.1, FS) * np.exp(wander(rng, n, 42, .45)) * e, 25), 0, 0, -30, 1.5)
    add('deep', unit(bp(rng.standard_normal(n), 62, 230, 1) * np.exp(wander(rng, n, 16, .35)) * e ** 1.2, 30), -2, 0, -40, 1.7)
    for s, az in (('l', -34), ('r', 34)): add('film_' + s, unit(flow(rng, n, 900, 4200, swell(t, T, 2.6, .012), 210, 24), 25), -9, az, -45, 1.7)
    q = T * rng.power(2.4, 46); add('bub', unit(fizz(rng, D, q, rng.gamma(1.5, .6, 46) * (q / T) ** 1.3, 3.0, .4, 1.2, 9., grow=.25, short=1.5, rise=(-.12, .0)), 20), -7, 6, -42, 1.7)
    return _fin(rng, n, L, T, 0., .02, 1.3, -18, .28, 2400, -50, parts)

# ================= 落壁影：一道墙影泡久了，洇成一摊会站起来的湿布 =================
def w_drip(rng, parts=None):
    """顺墙淌下来，一秒：先是墙纸吸水，再一滴赶一滴地落进墙根的水洼，最后"咕"地聚成一摊"""
    D = 1.35; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); u = np.clip(t / 1.0, 0, 1)
    add('soak', unit(_slide(rng.standard_normal(n), 2700 * (900 / 2700) ** u, .9, FS) * np.exp(wander(rng, n, 85, .65) + wander(rng, n, 7, .35)) * np.sin(np.pi * np.clip(t / 1.08, 0, 1) ** .7) ** 1.2, 40), -3, -8, 5, 1.6)
    q = swept(rng, n, 170 * np.sin(np.pi * np.clip(t / 1.05, 0, 1))); add('sip', unit(fizz(rng, D, q, rng.exponential(1., len(q)), 1.25, .4, .5, 5., grow=.2, short=1.6), 30), -6, 8, 0, 1.6)
    add('slip', unit(rub(rng, D, 260, 2600, lambda v: np.clip(np.sin(np.pi * np.clip(v / .78, 0, 1)), 0, 1) ** 1.2, 34, .8), 40), -3, -4, -8, 1.6)
    m = 15; q = .28 + .74 * np.sort(rng.power(1.7, m)); x = np.zeros(n)
    for a in q: put(x, eave_drop(rng, rng.uniform(1.9, 3.4), rng.uniform(3.6, 5.2), .7, 1.2), a, rng.uniform(.35, 1.) * (.5 + .5 * a))
    add('drops', unit(x, 12), -1, 5, -40, 1.7); add('pool', unit(gulp(rng, .4, .01, (7, 12), 4, 2.6), 12) if False else unit(put(np.zeros(n), gulp(rng, .4, .01, (7, 12), 4, 2.6), .93), 12), -3, 0, -44, 1.7)
    return _fin(rng, n, L, .93, 0., .02, 1.3, -14, .34, 3000, -56, parts)
def w_slide(rng, parts=None):
    """贴着地拖过来：一床湿透的被子在石板上飞快地拽，一路带着水。1.25 秒，没到这么久就提前收"""
    D = 1.42; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = np.minimum(t / .07, 1) ** .8 * np.where(t < 1.05, 1., np.clip((1.34 - t) / .29, 0, 1) ** 1.4); sg = np.exp(wander(rng, n, 6.5, .28))
    add('drag', unit(rub(rng, D, 170, 2700, lambda v: np.ones_like(v), 38, .75) * e * sg, 40), 0, -6, -50, 1.6); add('low', unit(bp(rng.standard_normal(n), 75, 300, 1) * np.exp(wander(rng, n, 22, .7)) * e * sg, 40), -4, 0, -50, 1.7)
    for s, az in (('l', -38), ('r', 36)): add('film_' + s, unit(flow(rng, n, 700, 5600, e * sg, 260, 30), 40), -7, az, -46, 1.7)
    q = swept(rng, n, 330 * e); add('bub', unit(fizz(rng, D, q, rng.gamma(1.5, .6, len(q)), 2.2, .45, .6, 8., grow=.25, short=1.5), 30), -6, 8, -48, 1.7); q = q[::3] + .05; q = q[q < D - .1]; add('spit', unit(spray(rng, D, q, rng.gamma(2., .5, len(q)), .35, .7), 30), -9, -20, -44, 1.8)
    return _fin(rng, n, L, .07, 0., .02, 1.4, -15, .30, 2800, -56, parts)
def w_rise(rng, parts=None):
    """立起来，半秒：从水里把自己拔出来，"嗉"地往上一提，身上的水哗啦往下淌"""
    D = 1.05; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); add('pull', z(unit(squelch(rng, .40 * rng.uniform(.93, 1.08), 210, 1050, 44), 20), .02), -2, 0, -30, 1.6)
    e = np.clip(t / .30, 0, 1) ** 1.3 * np.exp(-np.maximum(t - .34, 0) / .13)
    for s, az in (('l', -26), ('r', 28)): add('stream_' + s, unit(runoff(rng, n, e, 560, 4800, 80, 1.9), 30), -3, az, -34, 1.7)
    add('cloth', unit(rub(rng, D, 240, 2600, lambda v: np.exp(-.5 * ((v * D - .30) / .13) ** 2), 48, .85), 30), -3, -6, -20, 1.6); add('heave', unit(bp(rng.standard_normal(n), 70, 260, 1) * np.exp(-.5 * ((t - .33) / .12) ** 2) * np.exp(wander(rng, n, 24, .5)), 30), -4, 0, -30, 1.7)
    add('settle', z(unit(flop(rng, .22, .6, 100, 700, .024), 15), .42), -6, 6, -30, 1.6); add('fall', unit(rain_down(rng, D, .22, 46, 1.0, .5), 30), -5, 14, -46, 1.8)
    return _fin(rng, n, L, .30, 0., .02, 1.4, -15, .30, 2800, -56, parts)
def w_wring(rng, parts=None):
    """抬袖子，半秒不到：湿袖子一截一截拧紧，水从布缝里挤出来"""
    D = .62; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); add('wring', z(wring(rng, .42, 10, 170, 1700), .01), 0, 8, -6, 1.5); q = .05 + .40 * rng.power(1.5, 26); add('ooze', unit(fizz(rng, D, q, rng.gamma(1.5, .6, 26), 1.7, .4, .6, 6., grow=.25, short=1.6), 20), -7, 12, -20, 1.6)
    add('lift', unit(bp(rng.standard_normal(n), 110, 520, 1) * np.exp(wander(rng, n, 30, .6)) * swell(t, .40, 1.5, .03), 25), -6, 0, -10, 1.6); return _fin(rng, n, L, .40, 0., .02, 1.3, -17, .26, 3000, -54, parts)
def w_sweep(rng, pk=.17, parts=None):
    """横挥过来：一条浸透了的破袖子抡圆了，"呼——啪"，后头甩一串水"""
    D = .95; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); w = whoosh(rng, D, pk, .055 * rng.uniform(.92, 1.1), .040, 17 * rng.uniform(.93, 1.07), .021, 3.2, .42, -13)
    add('air', unit(w, 20), 0, -8 * s, -2, 1.5); add('cloth', unit(sleeve(rng, D, pk, .042, 1.), 20), -1, 8 * s, -6, 1.5); add('low', unit(bp(rng.standard_normal(n), 65, 240, 1) * np.exp(wander(rng, n, 26, .5)) * bell2(n, pk + .01, .062, .055), 25), -5, 0, -12, 1.7)
    add('snap', z(unit(flop(rng, .2, .9, 170, 1300, .016), 12), pk + .004), -5, 14 * s, -4, 1.5); q = pk + .01 + rng.gamma(1.6, .026, 90); q = q[q < D - .1]; add('fling', unit(fizz(rng, D, q, rng.gamma(1.6, .6, len(q)) * np.exp(-(q - pk) / .12), 1.5, .45, .5, 6., grow=.2), 20), -7, 22 * s, -8, 1.6)
    add('fall', unit(rain_down(rng, D, pk + .04, 40, 1.1, .4), 30), -10, 34 * s, -44, 1.9); return _fin(rng, n, L, pk, .15, .02, 1.5, -15, .32, 3000, -58, parts)
def w_push(rng, pk=.12, parts=None):
    """贴身推一把：湿袖子攒成一团，"噗"地杵过来，短、实"""
    D = .70; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); add('air', unit(whoosh(rng, D, pk, .034, .024, 19 * rng.uniform(.93, 1.07), .017, 2.8, .4, -14), 20), -3, -6, -4, 1.5); add('flop', z(unit(flop(rng, .22, .8, 130, 1050, .020), 12), pk - .008), 0, 5, -6, 1.5); add('puff', z(unit(linen(rng, .12, 180, 1700, .012), 8), pk - .002), -2, -4, -6, 1.5)
    add('low', z(unit(knock(rng, 104 * rng.uniform(.94, 1.06), .075, 1.7), 20), pk), -5, 0, -16, 1.8); q = pk + rng.gamma(1.5, .02, 44); add('fling', unit(fizz(rng, D, q, rng.gamma(1.6, .6, 44) * np.exp(-(q - pk) / .10), 1.6, .45, .5, 6., grow=.2), 20), -8, 16, -10, 1.6); return _fin(rng, n, L, pk, .2, .014, 1.5, -16, .30, 3000, -58, parts)
def w_flop(rng, lead=.004, parts=None):
    """被打飞了摔回地上：一大团湿布拍在石板的水里，"啪叽" """
    D = 1.0; n = smp(D); L, z, add = _lay(rng, n, lead); a = 6 * rng.choice([-1, 1]); add('flop', z(unit(flop(rng, .32, .7, 95, 900, .034), 15)), 0, a, -40, 1.7); add('hit', z(unit(thud(rng, .004, .012, -2., -5.), 12)), -2, 0, -48, 1.8); jt, fl = splash2(rng, D - lead, .002, 700, .060, 1.4, .4, .7); add('jet', z(unit(jt, 20)), -3, -a, -46, 1.7); add('fall', z(unit(fl, 30)), -10, a * 5, -46, 1.9)
    add('sheet', z(unit(sheet(rng, D - lead, .003, .008, .06, 700, 5200), 20)), -5, a * 3, -46, 1.7); add('gulp', z(unit(gulp(rng, .3, .03, (5.5, 9.5), 4, 2.6), 12)), -7, -a, -48, 1.8); return _fin(rng, n, L, lead, .4, .010, 1.8, -15, .32, 2800, -58, parts)
def w_die(rng, lead=.004, parts=None):
    """砍散了：绷着的那层一松，整个人哗地垮成墨，墨点子噼里啪啦落一地，最后一点渗进石缝里"""
    D = 1.75; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, lead); a = 6 * rng.choice([-1, 1]); add('burst', z(unit(flop(rng, .30, .9, 120, 1200, .030), 14)), 0, a, -16, 1.6); add('rip', z(unit(rip(rng, .085, 900, 2600, 7e-5, .6), 12)), -4, -a, -8, 1.6); add('body', z(unit(knock(rng, 92, .10, 1.9), 20)), -5, 0, -20, 1.9)
    for s, az in (('l', -30), ('r', 32)): b, f = ink(rng, D - lead, 420, .060, 2.4, 1.9, 60, 1.6, .06); add('ink_' + s, z(b), -3, az, -24, 1.7); add('fall_' + s, z(f), -6, az * 1.7, -48, 1.9)
    e = np.exp(-.5 * ((t - .42) / .26) ** 2); add('slump', unit(flow(rng, n, 420, 3400, e, 190, 18), 40), -7, 0, -44, 1.7); q = .35 + rng.gamma(2.4, .22, 60); q = q[q < D - .1]; add('seep', unit(fizz(rng, D, q, rng.gamma(1.4, .6, len(q)) * np.exp(-(q - .35) / .6), 1.3, .4, .5, 5., grow=.2, short=1.6), 40), -9, -a, -48, 1.7)
    return _fin(rng, n, L, lead, .35, .010, 1.7, -14, .36, 2800, -58, parts)
def w_sink(rng, parts=None):
    """挥完手，塌下去：半秒，一口气松了，软软地瘫回水里"""
    D = .95; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = np.clip(t / .20, 0, 1) * np.exp(-np.maximum(t - .30, 0) / .10); add('slide', unit(_slide(rng.standard_normal(n), 1500 * (330 / 1500) ** np.clip(t / .42, 0, 1), 1., FS) * np.exp(wander(rng, n, 70, .7)) * e, 30), 0, 0, -28, 1.6); add('cloth', unit(rub(rng, D, 200, 2300, lambda v: np.exp(-.5 * ((v * D - .27) / .11) ** 2), 44, .85), 30), -2, -7, -26, 1.6)
    add('settle', z(unit(flop(rng, .24, .7, 90, 640, .032), 15), .36), -2, 4, -42, 1.7); add('gulp', z(unit(gulp(rng, .35, .01, (7, 12), 4, 2.6), 12), .42), -5, -4, -46, 1.7); add('fall', unit(rain_down(rng, D, .30, 24, .7, .5), 30), -9, 18, -46, 1.8); return _fin(rng, n, L, .36, 0., .02, 1.4, -15, .30, 2600, -56, parts)

# ================= 濡墨鹤：滴着墨的长躯干，两条极细的反折腿，一根笔锋似的长喙 =================
def c_step(rng, lead=.012, parts=None):
    """细长的腿点进浅水里：尖的一下，几颗水珠，不重"""
    D = .62; n = smp(D); L, z, add = _lay(rng, n, lead); a = 9 * rng.choice([-1, 1]); add('tip', z(unit(tap(rng, 6, 1.7e-4, .0024, .1), 4)), -1, a, -48, 1.8); add('stone', z(unit(thud(rng, .0022, .0045, -9., -2., .3), 12)), -5, a, -50, 1.8); jt, fl = splash2(rng, D - lead, .001, 110, .030, .8, .2, .6); add('jet', z(unit(jt, 15)), -1, a, -48, 1.8); add('fall', z(unit(fl, 25)), -7, -a * 3, -47, 1.9)
    q = lead + rng.uniform(.14, .34, 3); x = np.zeros(n); [put(x, eave_drop(rng, rng.uniform(1.6, 2.6), 3.4, .8, .8), k_, rng.uniform(.3, .8)) for k_ in q]; add('ink', unit(x, 10), -10, -a, -42, 1.8); return _fin(rng, n, L, lead, .2, .006, 1.5, -16, .28, 3200, -58, parts)
def c_turn(rng, pk=.30, parts=None):
    """回身：长颈子抡半圈，身上挂着的湿絮甩起来"""
    D = .95; n = smp(D); L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); add('air', unit(whoosh(rng, D, pk, .095, .080, 12 * rng.uniform(.92, 1.08), .024, 2.4, .5, -12), 25), 0, -10 * s, 8, 1.6); add('rag', unit(sleeve(rng, D, pk, .085, .8), 25), -1, 10 * s, 0, 1.6); add('flap', unit(rub(rng, D, 300, 3400, lambda v: bell2(len(v), pk + .02, .10, .11), 26, 1.1), 25), -4, 0, -10, 1.6)
    q = pk + rng.gamma(1.6, .06, 40) - .05; q = q[(q > .02) & (q < D - .1)]; add('fling', unit(spray(rng, D, q, rng.gamma(2., .5, len(q)), .45, .7), 25), -8, 26 * s, -40, 1.9); return _fin(rng, n, L, pk, 0., .03, 1.35, -16, .32, 2800, -56, parts)
def c_coil(rng, T=.74, parts=None):
    """点墨起手：长颈一节一节收成 Z 字，像把一根湿缆绳越绞越紧，喙尖往下滴墨"""
    D = T + .22; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); add('wring', z(wring(rng, T - .02, 8, 130, 1150, 1.5), .01), 0, 6, 4, 1.6); add('pull', unit(bp(rng.standard_normal(n), 90, 420, 1) * np.exp(wander(rng, n, 20, .4)) * swell(t, T, 1.3, .03), 25), -5, -4, 0, 1.6)
    x = np.zeros(n); [put(x, eave_drop(rng, rng.uniform(2., 3.2), 4.2, .8, 1.), q, rng.uniform(.4, 1.)) for q in np.sort(rng.uniform(.06, T * .8, 3))]; add('drip', unit(x, 10), -7, 14, -42, 1.8); return _fin(rng, n, L, T, 0., .02, 1.35, -16, .30, 2800, -54, parts)
def c_stab(rng, pk=.10, parts=None):
    """平着刺出来：又窄又快的一道，"咻"，到头猛地一顿，喙尖的墨甩出去"""
    D = .70; n = smp(D); L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); add('air', unit(whoosh(rng, D, pk, .032, .017, 34 * rng.uniform(.94, 1.06), .0105, 4.6, .3, -13), 16), 0, -5 * s, 0, 1.4); add('neck', unit(sleeve(rng, D, pk, .024, .7), 16), -5, 5 * s, -4, 1.5); add('low', unit(bp(rng.standard_normal(n), 80, 300, 1) * bell2(n, pk + .006, .034, .030), 20), -7, 0, -10, 1.6)
    add('stop', z(unit(linen(rng, .1, 300, 2600, .008), 6), pk + .012), -5, 6 * s, -4, 1.5); q = pk + .012 + rng.gamma(1.4, .018, 46); add('ink', unit(fizz(rng, D, q, rng.gamma(1.6, .6, 46) * np.exp(-(q - pk) / .08), 1.3, .45, .5, 5., grow=.2), 16), -8, 16 * s, -4, 1.6); add('fall', unit(rain_down(rng, D, pk + .03, 16, .9, .35), 25), -14, 30 * s, -44, 1.9); return _fin(rng, n, L, pk, .2, .012, 1.5, -17, .30, 3400, -58, parts)
def c_stuck(rng, lead=.004, big=0., parts=None):
    """喙扎进石地，卡住了：石头"咔"地裂开，喙在里头别了两下"""
    D = 1.05; n = smp(D); L, z, add = _lay(rng, n, lead); a = 5 * rng.choice([-1, 1]); s, c = stab_stone(rng, D - lead, 1., int(18 + 10 * big), int(10 + 8 * big)); add('stone', z(unit(s, 5)), 0, a, -44, 1.7); add('chips', z(c), -11, -a * 6, -46, 1.8); add('body', z(unit(knock(rng, 92 - 24 * big, .080 + .05 * big, 1.9), 20)), -3 + 2 * big, 0, -30, 1.9); add('heel', z(unit(thud(rng, .0018, .005, -4., -1.), 12)), -3, a, -48, 1.8)
    jt, fl = splash2(rng, D - lead, .003, 300 + 500 * big, .045, 1.3 + .4 * big, .35, .6); add('jet', z(unit(jt, 20)), -8 + 3 * big, -a * 3, -46, 1.8); add('fall', z(unit(fl, 30)), -15 + 2 * big, a * 6, -46, 1.9)
    for i, (q, T_, m_, g) in enumerate(((rng.uniform(.10, .13), .10, 2, -7), (rng.uniform(.36, .42), .17, 4, -11))): add(f'pry{i}', z(unit(pry(rng, T_, m_), 8), q), g, a, -40, 1.7)
    return _fin(rng, n, L, lead, .5, .006, 2., -15, .30, 3400, -58, parts)
def c_pop(rng, lead=.004, parts=None):
    """喙从石头里拔出来：石头"嚓"地一松，带出几颗碎石子，长颈往上一甩。"啵"的那一口吸只留一点点，大了像青蛙"""
    D = .85; n = smp(D); L, z, add = _lay(rng, n, lead); a = 5 * rng.choice([-1, 1]); add('snap', z(unit(snap(rng, (420., 760, 1180, 1900), (.022, .018, .013, .009), 5e-5), 4)), -3, a, -42, 1.7); add('suck', z(unit(squelch(rng, .085, 330, 1700, 34), 10), .002), -9, -a, -40, 1.7); add('neck', z(unit(whoosh(rng, .5, .085, .045, .055, 17, .017, 2.6, .5, -13), 20), .0), -3, 0, 10, 1.6)
    k = smp(.16); u = np.arange(k) / FS; add('grit', z(unit(bp(rng.standard_normal(k), 900, 5200, 1) * np.exp(wander(rng, k, 160, .5)) * np.clip(u / .004, 0, 1) * np.exp(-u / .026), 8)), -3, a, -42, 1.6)
    q = .06 + rng.gamma(2.2, .06, 9); add('chips', z(unit(chip(rng, .7, q, rng.lognormal(-.4, .7, 9), 900, 3600, (.002, .006), 2), 6)), -11, a * 7, -46, 1.8); add('fall', z(unit(rain_down(rng, .8, .05, 16, 1.2, .45, plop=.1, gap=(.06, .13)), 25)), -8, -a * 6, -46, 1.9); return _fin(rng, n, L, lead, .3, .010, 1.6, -16, .30, 3000, -58, parts)
def c_dip(rng, lead=.004, parts=None):
    """喙往浅水里蘸一下"""
    D = .60; n = smp(D); L, z, add = _lay(rng, n, lead); x = np.zeros(n); [put(x, eave_drop(rng, r, 5., .7, 1.3), lead + q, g) for r, q, g in ((rng.uniform(2.6, 3.8), 0., 1.), (rng.uniform(1.8, 2.6), rng.uniform(.03, .06), .5))]; add('plop', unit(x, 10), 0, 6, -44, 1.7); jt, fl = splash2(rng, D - lead, .002, 90, .040, .7, .3, .75); add('jet', z(unit(jt, 15)), -4, -6, -46, 1.8); add('tip', z(unit(tap(rng, 4, 1.4e-4, .0018, .08), 4)), -9, 4, -46, 1.7); return _fin(rng, n, L, lead, .1, .006, 1.4, -16, .28, 3000, -56, parts)
def c_drag(rng, pk=.10, parts=None):
    """拖笔：长喙砸到地上往前一送，像一支饱蘸了墨的大笔在石头上拖一道，"唰——"，起头最快，拖着拖着慢下来，前头推着一层水"""
    D = 1.10; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); T = .17 * rng.uniform(.93, 1.08); v = np.where(t < pk, np.sin(np.pi / 2 * np.clip(t / pk, 0, 1)) ** 2.4, .30 * np.clip(1 - (t - pk) / .52, 0, 1) ** .8 + .70 * np.exp(-np.maximum(t - pk, 0) / T)) * np.clip((pk + .54 - t) / .05, 0, 1); f = lambda a: np.clip(a * np.maximum(v, .02) ** .42, 60, 15000)
    add('hair', unit(_slide(rng.standard_normal(n), f(3300), .9, FS) * v ** 1.1 * np.exp(wander(rng, n, 70, .30)), 30), 0, 6 * s, -44, 1.6); add('stone', unit(_slide(rng.standard_normal(n), f(980), 1.2, FS) * v * np.exp(wander(rng, n, 32, .35)), 30), 0, -6 * s, -44, 1.6); add('air', unit(whoosh(rng, D, pk - .015, .040, .030, 24, .013, 3.4, .35, -13), 18), -1, 0, -10, 1.5)
    add('low', unit(bp(rng.standard_normal(n), 85, 330, 1) * np.exp(wander(rng, n, 24, .4)) * v, 30), -6, 0, -48, 1.7); w = np.clip((t - .04) / .10, 0, 1) * np.exp(-np.maximum(t - pk - .06, 0) / .24)
    for k_, az in (('l', -34), ('r', 34)): add('water_' + k_, unit(runoff(rng, n, w, 480, 4600, 110, 1.7), 30), -5, az, -46, 1.7)
    add('fall', unit(rain_down(rng, D, pk + .06, 40, 1.2, .4), 30), -10, 24 * s, -46, 1.9); return _fin(rng, n, L, pk, .1, .03, 1.5, -16, .32, 3200, -58, parts)
def c_flick(rng, gap=.417, parts=None):
    """提笔一甩：长颈"呼"地往上一扬，隔二十五格，喙尖的墨才"噗"地飞出去，落一串点子"""
    D = 1.45; n = smp(D); L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); T = .06 + gap; add('air', unit(whoosh(rng, D, .075, .034, .040, 22, .013, 3.2, .4, -13), 18), -2, -6 * s, 8, 1.5); add('rag', unit(sleeve(rng, D, .080, .034, .7), 18), -10, 6 * s, 4, 1.5)
    add('jet', z(unit(jet(rng, .26, .10, 4600, 1700, 40., .8), 10), T - .012), -3, 8 * s, 0, 1.6); add('puff', z(unit(linen(rng, .1, 260, 2200, .009), 6), T - .004), -3, 10 * s, -4, 1.6); add('fall', z(unit(rain_down(rng, D - T, .06, 44, 1.4, .5, plop=.15, gap=(.035, .09)), 20), T), -5, 24 * s, -46, 1.9); return _fin(rng, n, L, T, .1, .012, 1.4, -16, .32, 3000, -58, parts)
def c_tug(rng, T=.17, parts=None):
    """扎住了，头一下没拔动：石头咬着喙"咯、咯"错两格，掉几滴墨"""
    D = .75; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); add('pry', unit(pry(rng, T, 3), 8)[:n] if smp(T + .30) >= n else z(unit(pry(rng, T, 3), 8)), 0, 4, -42, 1.7); add('pull', unit(bp(rng.standard_normal(n), 95, 420, 1) * swell(t, T, 1.4, .03), 25), -10, -5, -10, 1.6); add('drip', z(unit(rain_down(rng, .5, .05, 13, .45, .7, plop=.3, gap=(.05, .11)), 12), T), -10, 14, -44, 1.8); return _fin(rng, n, L, T, 0., .02, 1.4, -15, .28, 2600, -54, parts)
def c_bead(rng, lead=.004, parts=None):
    """站着、挂着的时候，喙尖隔一会儿掉一滴墨：稠，"嗒"，比雨滴低"""
    D = .34; n = smp(D); L, z, add = _lay(rng, n, lead); x = np.zeros(n)
    for _ in range(9):
        e = eave_drop(rng, rng.uniform(2.6, 3.8), 5.4, 1.1, 1.3, .2); k = smp(.004)
        if np.abs(e[k:k + smp(.05)]).max() > .22: break
    put(x, e, lead); add('drop', unit(x, 8), 0, rng.uniform(-6, 6), -44, 1.7); add('slap', z(unit(tap(rng, 5, 1.6e-4, .0018, .06), 3)), -7, 0, -46, 1.7); return _fin(rng, n, L, lead, .2, .005, 1.4, -14, .30, 3200, -54, parts)
def red2(rng, parts=None):
    """架不住的短一截：连踢起手只有十四格"""
    return red(rng, .233, parts)
def c_kick(rng, pk=.12, parts=None):
    """一条细腿踢过来：风声短，脚底带起来一层薄水，"唰"地跟着甩出去。甩成一颗一颗的就像放屁"""
    D = .80; n = smp(D); L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); add('air', unit(whoosh(rng, D, pk, .040, .024, 26 * rng.uniform(.93, 1.07), .0130, 4.0, .34, -13), 18), 0, -6 * s, -4, 1.5); add('low', unit(bp(rng.standard_normal(n), 85, 300, 1) * bell2(n, pk + .006, .040, .034), 22), -9, 0, -14, 1.7); add('rag', unit(rub(rng, D, 700, 5200, lambda v: bell2(len(v), pk + .012, .030, .040), 70, .4), 18), -8, 6 * s, -8, 1.5)
    k = smp(.45); u = np.arange(k) / FS
    add('mist', z(unit(flow(rng, k, 1800, 7800, (1 - np.exp(-u / .012)) * np.exp(-u / .075), 300, 30), 15), pk + .015), -15, 34 * s, -40, 1.9); return _fin(rng, n, L, pk, .12, .016, 1.45, -18, .28, 3000, -58, parts)
def c_skid(rng, lead=.03, parts=None):
    """往后滑一步：两只脚在湿石头上搓过去，"嗤"地推开一层水"""
    D = .75; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = np.sin(np.pi / 2 * np.clip(t / .05, 0, 1)) ** 2 * np.where(t < .15, 1., np.exp(-np.maximum(t - .15, 0) / .07)); add('stone', unit(_slide(rng.standard_normal(n), 1500 * np.maximum(e, .02) ** .4, 1.1, FS) * e * np.exp(wander(rng, n, 30, .3)), 25), 0, 0, -48, 1.7)
    for s, az in (('l', -26), ('r', 28)): add('water_' + s, unit(runoff(rng, n, e, 620, 5200, 120, 1.5), 25), -3, az, -47, 1.7)
    add('low', unit(bp(rng.standard_normal(n), 85, 340, 1) * e, 25), -9, 0, -48, 1.7); add('fall', unit(rain_down(rng, D, .10, 30, .8, .4, plop=.5), 12), -9, 18, -46, 1.9); return _fin(rng, n, L, .05, 0., .02, 1.4, -16, .28, 2800, -56, parts)
def c_dive(rng, pk=.16, parts=None):
    """从高处斜着、直着啄下来：越来越急，到地面戛然而止"""
    D = pk + .16; n = smp(D); L, z, add = _lay(rng, n, 0.); add('air', unit(whoosh(rng, D, pk, .058, .009, 38 * rng.uniform(.95, 1.05), .013, 4.2, .3, -12), 16), 0, 0, 12, 1.5); add('neck', unit(sleeve(rng, D, pk - .01, .040, .9), 16), -5, 0, 6, 1.5); add('low', unit(bp(rng.standard_normal(n), 80, 300, 1) * bell2(n, pk, .060, .012), 20), -6, 0, -4, 1.7); return _fin(rng, n, L, pk, 0., .02, 1.4, -18, .26, 3200, -54, parts)
def c_burst(rng, lead=.004, gap=.083, parts=None):
    """斜啄落地，炸开一圈墨：喙先扎到石头，"咔"；五格以后墨从底下往四面掀出去，"轰"，再劈头盖脸落下来"""
    D = 1.60; n = smp(D); L, z, add = _lay(rng, n, lead); s, c = stab_stone(rng, D - lead, .9, 22, 12); add('stone', z(unit(s, 5)), -2, 4, -44, 1.7); add('chips', z(c, gap * .5), -14, -24, -46, 1.8); add('heel', z(unit(thud(rng, .0024, .009, -1., -3.), 14)), -5, 0, -48, 1.8); add('body', z(unit(knock(rng, 64, .15, 2.1), 25), gap), 0, 0, -34, 1.9)
    for k_, az in (('l', -40), ('r', 42)): b, _ = ink(rng, D - lead - gap, 700, .070, 2.7, 2.3, 60, 1.7, .10); add('ink_' + k_, z(b, gap), -2, az, -34, 1.7); add('fall_' + k_, z(rain_down(rng, D - lead - gap, .08, 60, 2.0, .55), gap), -6, az * 1.6, -30, 1.9); k = smp(.5); u = np.arange(k) / FS; add('jet_' + k_, z(unit(flow(rng, k, 420, 4800, (1 - np.exp(-u / .006)) * np.exp(-u / .080)), 25), gap), -3, az * .7, -42, 1.7)
    return _fin(rng, n, L, lead + gap, .30, .012, 1.9, -13, .38, 2800, -58, parts)
def c_leap(rng, lead=.004, parts=None):
    """蹬地往檐上一窜：脚底"啪"地炸开一片水，身上的湿絮呼啦啦往上走"""
    D = 1.05; n = smp(D); L, z, add = _lay(rng, n, lead); add('kick', z(unit(thud(rng, .003, .008, -4., -3.), 12)), -3, 0, -48, 1.8); jt, fl = splash2(rng, D - lead, .002, 620, .055, 1.6, .4, .6); add('jet', z(unit(jt, 20)), 0, -8, -46, 1.7); add('fall', z(unit(fl, 30)), -7, 18, -46, 1.9); add('air', z(unit(whoosh(rng, .6, .13, .060, .110, 15, .020, 2.4, .5, -12), 25), 0.), -3, 0, 14, 1.6); add('rag', z(unit(rub(rng, .6, 260, 3000, lambda v: bell2(len(v), .16, .07, .13), 27, 1.1), 25)), -5, 6, 10, 1.6); return _fin(rng, n, L, lead, .3, .010, 1.6, -15, .32, 2800, -58, parts)
def c_grab(rng, lead=.004, parts=None):
    """爪子扣住残檐的木梁：先一只、隔十二格再一只，"笃，笃"，老木头受力闷闷地一沉，檐上抖下来几滴水"""
    D = 1.05; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, lead); x = np.zeros(n); g2 = rng.uniform(.19, .21); put(x, claw(rng, 250), lead); put(x, claw(rng, 290), lead + g2, .75); add('claw', unit(x, 6), 0, 5, 40, 1.8); b = np.zeros(n); put(b, knock(rng, 96, .10, 1.8), lead); put(b, knock(rng, 104, .08, 1.7), lead + g2, .7); add('beam', unit(b, 20), -3, 0, 30, 1.9)
    add('sag', unit(bp(rng.standard_normal(n), 60, 210, 1) * np.exp(-.5 * ((t - g2 - .06) / .05) ** 2), 25), -10, -8, 38, 1.9); add('drops', z(unit(rain_down(rng, D - lead, .14, 22, 1.3, .6, plop=.6), 12)), -9, 20, -34, 1.9); return _fin(rng, n, L, lead, .35, .008, 1.7, -14, .34, 2800, -58, parts)
def c_claw(rng, lead=.004, parts=None):
    """倒挂着挪一步：一只爪子松开、扣住，听得出它在上头往哪走"""
    D = .42; n = smp(D); L, z, add = _lay(rng, n, lead); add('claw', z(unit(claw(rng, rng.uniform(260, 330), .9), 6)), 0, 6, 42, 1.8); add('beam', z(unit(knock(rng, 118, .05, 1.5), 15)), -8, 0, 36, 1.9); add('groan', z(unit(hide(rng, .12, 2, 90, 520), 15), .05), -11, -6, 40, 1.9); return _fin(rng, n, L, lead, .3, .006, 1.5, -13, .32, 2800, -56, parts)
def c_drop(rng, lead=.004, parts=None):
    """悬针的预告：檐影里甩下来的一大滴墨，"嗒——咚"，砸在哪，它就啄哪"""
    D = .75; n = smp(D); L, z, add = _lay(rng, n, lead); x = np.zeros(n)
    for _ in range(9):          # 一定要兜住气泡，"咚"那一声是给人听的
        e = eave_drop(rng, rng.uniform(3.4, 4.2), 7.0, 1.5, 1.5); k = smp(.004)
        if np.abs(e[k:k + smp(.05)]).max() > .28: break
    put(x, e, lead); add('drop', unit(x, 8), 0, 0, -44, 1.6); add('slap', z(unit(tap(rng, 7, 1.3e-4, .0022, .08), 3)), -4, 0, -46, 1.6); add('weight', z(unit(knock(rng, 150, .045, 1.5), 15)), -8, 0, -46, 1.8); jt, fl = splash2(rng, D - lead, .001, 70, .022, 1.1, .3, .7); add('jet', z(unit(jt, 12)), -6, 10, -46, 1.7); add('fall', z(unit(fl, 25)), -12, -30, -46, 1.9); return _fin(rng, n, L, lead, .4, .006, 1.5, -13, .34, 3600, -56, parts)
def c_strike(rng, lead=.004, parts=None):
    """悬针扎到地：比点墨卡住那一下重一倍，石板整个一震"""
    D = 1.25; n = smp(D); L, z, add = _lay(rng, n, lead); a = 5 * rng.choice([-1, 1]); s, c = stab_stone(rng, D - lead, 1.1, 30, 20); add('stone', z(unit(s, 5)), 0, a, -44, 1.7); add('chips', z(c), -9, -a * 6, -46, 1.8); add('body', z(unit(knock(rng, 58, .17, 2.2), 25)), 1, 0, -34, 1.9); add('heel', z(unit(thud(rng, .0020, .008, -1., -1.), 14)), -1, 0, -48, 1.8); add('crack', z(unit(crack(rng, .4, 26, .035, 340, 2600, 1.4, .012), 10)), -7, -a * 3, -44, 1.8)
    jt, fl = splash2(rng, D - lead, .003, 700, .055, 1.8, .4, .6); add('jet', z(unit(jt, 20)), -5, 18, -46, 1.8); add('fall', z(unit(fl, 30)), -11, -40, -46, 1.9); return _fin(rng, n, L, lead, .55, .007, 2.2, -13, .36, 3200, -58, parts)
def c_struggle(rng, parts=None):
    """喙拔不出来：身子往上挣，喙在石缝里一格一格地错，一下长、一下短，身上的墨跟着往下掉。一圈一秒半"""
    D = 1.50; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.)
    for i, (c, w, g) in enumerate(((.38, .32, 0.), (1.13, .24, -4.))): add(f'pry{i}', z(unit(pry(rng, w, 4 - i, rng.uniform(.8, 1.)), 8), c - w), g, 4, -42, 1.7); add(f'pull{i}', unit(bp(rng.standard_normal(n), 95, 420, 1) * np.where(t < c - w, 0, swell(np.maximum(t - c + w, 0), w, 1.4, .03)), 25), g - 9, -5, -10, 1.6); add(f'drip{i}', z(unit(rain_down(rng, .37, .04, 13, .45, .7, plop=.3, gap=(.05, .10)), 12), c), g - 9, 14, -44, 1.8)
    return _fin(rng, n, L, .38, 0., .02, 1.4, -15, .30, 2600, -54, parts)
def c_land(rng, lead=.012, parts=None):
    """从檐上摔下来落地：两只脚前后砸进水里，一身的湿絮跟着"啪"地拍下来"""
    D = 1.35; n = smp(D); L, z, add = _lay(rng, n, lead); x = thud(rng, .0030, .009, -1., -3.); y2 = np.zeros(n); d = rng.uniform(.018, .034); put(y2, x, lead); put(y2, thud(rng, .0034, .010, -2., -4.), lead + d, .8); add('feet', unit(y2, 14), 0, 0, -48, 1.8); add('body', z(unit(knock(rng, 72, .12, 2.), 25)), -2, 0, -34, 1.9)
    for k_, az in (('l', -28), ('r', 30)): jt, fl = splash2(rng, D - lead, .002, 900, .075, 1.9, .42, .7); add('jet_' + k_, z(unit(jt, 25)), -3, az, -46, 1.7); add('fall_' + k_, z(unit(fl, 35)), -9, az * 2, -46, 1.9)
    add('gulp', z(unit(gulp(rng, .3, .02, (6, 10), 4, 2.4), 12)), -7, 0, -48, 1.8); add('rag', z(unit(flop(rng, .3, .9, 100, 820, .034), 15), .05), -4, -8, -20, 1.6); return _fin(rng, n, L, lead, .3, .010, 1.8, -14, .36, 2800, -58, parts)
def c_kneel(rng, lead=.004, parts=None):
    """两条腿一前一后跪折下去："咚、咚"，水漫开，长颈软下来扫过水面"""
    D = 1.35; n = smp(D); L, z, add = _lay(rng, n, lead); d = rng.uniform(.070, .095); x = np.zeros(n); put(x, unit(thud(rng, .0032, .010, 0., -4.), 14), lead); put(x, unit(thud(rng, .0036, .012, 1., -5.), 14), lead + d, .95); add('knee', x, 0, 0, -48, 1.8); x = np.zeros(n); put(x, unit(knock(rng, 74, .11, 2.), 25), lead); put(x, unit(knock(rng, 66, .13, 2.), 25), lead + d, .95); add('body', x, -1, 0, -36, 1.9)
    x = np.zeros(n); put(x, unit(snap(rng, (330., 610, 980, 1600), (.026, .020, .014, .010), 9e-5), 4), lead); put(x, unit(snap(rng, (290., 540, 900, 1450), (.026, .020, .014, .010), 1e-4), 4), lead + d, .8); add('bone', x, -6, 6, -44, 1.7)
    for k_, az in (('l', -30), ('r', 32)): jt, fl = splash2(rng, D - lead, .004, 620, .085, 1.4, .45, .75); add('jet_' + k_, z(unit(jt, 25), .02), -5, az, -47, 1.7); add('fall_' + k_, z(unit(fl, 35), .02), -12, az * 2, -46, 1.9)
    add('rag', z(unit(flop(rng, .34, .9, 90, 760, .040), 15), d + .06), -4, -8, -36, 1.7); return _fin(rng, n, L, lead, .3, .012, 1.9, -14, .36, 2600, -58, parts)
def c_getup(rng, parts=None):
    """站起来，一秒：身子从水里往上拔，水成片地淌，脚换着撑两下"""
    D = 1.5; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); add('pull', z(unit(squelch(rng, .62, 150, 640, 50), 25), .04), -4, 0, -30, 1.7); e = np.clip(t / .5, 0, 1) ** 1.2 * np.exp(-np.maximum(t - .62, 0) / .20)
    for s, az in (('l', -30), ('r', 32)): add('stream_' + s, unit(runoff(rng, n, e, 480, 4200, 70, 2.1), 40), -2, az, -36, 1.7)
    add('strain', z(unit(wring(rng, .60, 6, 100, 800, 1.2), 15), .06), -7, 5, -10, 1.6); [add(f'foot{i}', z(unit(tap(rng, 6, 2e-4, .003, .1), 5) + .8 * unit(thud(rng, .003, .006, -6., -4., .1)[:smp(.1)], 10), q), -6, 12 * s, -48, 1.8) for i, (q, s) in enumerate(((.31, -1), (.585, 1)))]; add('fall', unit(rain_down(rng, D, .5, 60, 1.2, .5), 40), -7, 20, -46, 1.9); return _fin(rng, n, L, .5, 0., .03, 1.4, -15, .34, 2600, -56, parts)
def c_neck(rng, lead=.004, parts=None):
    """斩颈以后长颈砸在水里：一根湿透的粗缆绳"啪"地摊下来"""
    D = 1.05; n = smp(D); L, z, add = _lay(rng, n, lead); x = np.zeros(n); [put(x, unit(flop(rng, .28, .6, 95, 820, .028), 15), lead + q, g) for q, g in ((0., 1.), (rng.uniform(.045, .07), .6), (rng.uniform(.10, .14), .35))]; add('flop', x, 0, 4, -44, 1.7); add('body', z(unit(knock(rng, 82, .10, 1.9), 20)), -3, 0, -36, 1.9); jt, fl = splash2(rng, D - lead, .003, 520, .070, 1.3, .42, .75); add('jet', z(unit(jt, 25)), -4, -10, -46, 1.7); add('fall', z(unit(fl, 30)), -11, 26, -46, 1.9); return _fin(rng, n, L, lead, .3, .012, 1.7, -14, .34, 2600, -58, parts)
def c_melt(rng, parts=None):
    """整只化成墨，一秒六：身子一点点垮进水里，气泡咕嘟着冒，越来越稀，最后只剩几滴"""
    D = 2.5; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = np.clip(t / .35, 0, 1) ** 1.2 * np.exp(-np.maximum(t - .55, 0) / .48)
    for s, az in (('l', -32), ('r', 34)): add('run_' + s, unit(runoff(rng, n, e, 380, 3300, 60, 2.3, 170, 11), 60), -3, az, -44, 1.7)
    add('slump', unit(_slide(rng.standard_normal(n), 900 * (240 / 900) ** np.clip(t / 1.4, 0, 1), 1., FS) * np.exp(wander(rng, n, 36, .7)) * e, 60), -3, 0, -40, 1.7); q = .15 + rng.gamma(2.2, .34, 110); q = q[q < D - .15]; add('bub', unit(fizz(rng, D, q, rng.gamma(1.5, .6, len(q)) * np.exp(-(q - .15) / 1.1), 2.3, .55, .7, 10., grow=.3, short=2.0, rise=(-.12, .0)), 60), -2, 6, -46, 1.7)
    x = np.zeros(n); [put(x, eave_drop(rng, rng.uniform(1.9, 3.4), 4.4, .8, 1.1), q, rng.uniform(.3, 1.) * np.exp(-q / 2.)) for q in np.sort(rng.uniform(.7, 2.2, 9))]; add('last', unit(x, 12), -9, 12, -44, 1.8); return _fin(rng, n, L, .5, 0., .03, 1.3, -14, .38, 2600, -56, parts)
# 名字：做法、文件夹、几个、从雨里露出来多少、最要紧的那一刻在第几秒、大概该像什么
FOES = dict(
    gold=(gold, '11_怪的记号/能架_灯芯爆', 4, 40, .004, 'crackle'), red=(red, '11_怪的记号/架不住_水往回吸', 3, 36, .50, 'water'), red2=(red2, '11_怪的记号/架不住_短', 3, 36, .233, 'water'),
    drip=(w_drip, '12_落壁影/淌下来', 2, 15, .93, 'water'), slide=(w_slide, '12_落壁影/拖过来', 3, 27, .07, 'water'), rise=(w_rise, '12_落壁影/立起来', 2, 28, .33, 'water'), wring=(w_wring, '12_落壁影/抬袖子', 4, 20, .42, 'cloth'), sweep=(w_sweep, '12_落壁影/横挥', 4, 42, .17, 'air'), push=(w_push, '12_落壁影/推袖', 3, 42, .12, 'air'), flop=(w_flop, '12_落壁影/摔下来', 3, 48, .004, 'splash'), die=(w_die, '12_落壁影/砍散', 3, 54, .004, 'splash'), sink=(w_sink, '12_落壁影/塌回去', 2, 24, .36, 'water'),
    step=(c_step, '13_濡墨鹤/踏水', 6, 13, .012, 'splash'), turn=(c_turn, '13_濡墨鹤/回身', 3, 20, .30, 'air'), coil=(c_coil, '13_濡墨鹤/收颈', 3, 24, .74, 'cloth'), stab=(c_stab, '13_濡墨鹤/平刺', 3, 46, .10, 'air'), stuck=(c_stuck, '13_濡墨鹤/喙卡进石头', 3, 62, .004, 'stone'), pop=(c_pop, '13_濡墨鹤/拔出来', 3, 42, .004, 'splash'), dip=(c_dip, '13_濡墨鹤/蘸水', 2, 20, .004, 'water'), drag=(c_drag, '13_濡墨鹤/拖笔', 3, 50, .10, 'air'), flick=(c_flick, '13_濡墨鹤/甩墨', 2, 30, .477, 'splash'), kick=(c_kick, '13_濡墨鹤/踢', 4, 44, .12, 'air'), skid=(c_skid, '13_濡墨鹤/后滑', 2, 28, .05, 'water'), dive=(c_dive, '13_濡墨鹤/啄下来', 3, 46, .16, 'air'), burst=(c_burst, '13_濡墨鹤/炸墨', 3, 80, .087, 'splash'), leap=(c_leap, '13_濡墨鹤/蹬地上檐', 2, 38, .004, 'splash'), grab=(c_grab, '13_濡墨鹤/扣住梁', 2, 42, .004, 'wood'), claw=(c_claw, '13_濡墨鹤/倒挂挪步', 4, 24, .004, 'wood'), drop=(c_drop, '13_濡墨鹤/甩下一滴墨', 3, 36, .004, 'water'), strike=(c_strike, '13_濡墨鹤/悬针扎地', 3, 88, .004, 'stone'), tug=(c_tug, '13_濡墨鹤/拔不动', 2, 34, .17, 'stone'), bead=(c_bead, '13_濡墨鹤/滴墨', 5, 9, .004, 'water'), struggle=(c_struggle, '13_濡墨鹤/挣扎', 2, 32, .38, 'stone'), land=(c_land, '13_濡墨鹤/摔回地上', 2, 66, .012, 'splash'), kneel=(c_kneel, '13_濡墨鹤/跪折', 2, 66, .004, 'splash'), getup=(c_getup, '13_濡墨鹤/站起来', 2, 28, .50, 'water'), neck=(c_neck, '13_濡墨鹤/颈子砸地', 2, 46, .004, 'splash'), melt=(c_melt, '13_濡墨鹤/化成墨', 2, 36, .50, 'water'))
