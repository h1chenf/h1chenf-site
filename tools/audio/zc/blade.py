"""刀：两片钢真的撞一回（弹、贴、再弹），再加碎裂、闷响、刀上震飞的雨水。"""
from .steps import *
from .rain import lufs, at_lufs
@nb.njit(cache=True, fastmath=True)
def _clash(wa, da, pa, wb, db_, pb, k, v0, hz, n, fs, g, pr):
    """两把刀各有几十种弯法。撞上时互相顶着，分开时各颤各的。返回两把刀各自的颤动速度和接触力"""
    A = len(wa); B = len(wb); qa = np.zeros(A); va = np.zeros(A); qb = np.zeros(B); vb = np.zeros(B); h = 1. / fs; ya = np.zeros((n, A)); yb = np.zeros((n, B)); F = np.zeros(n); xa = 0.; ua = v0; xb = 0.; ub = 0.
    for i in range(n):
        d = xa - xb + (qa * pa).sum() - (qb * pb).sum(); dv = ua - ub + (va * pa).sum() - (vb * pb).sum(); f = 0.
        if d > 0: f = max(0., k * d ** 1.5 * (1. + hz * dv))
        f += g[i]; F[i] = f; e = pr * (1. if i < pr * 0 + .09 * fs else max(0., 1. - (i - .09 * fs) / (.05 * fs))); ua += h * ((e - f) / .55 - 260. * ua * (i > 0) * (pr == 0) - 60. * ua * (pr > 0)); ub += h * ((f - e) / .7 - 260. * ub * (pr == 0) - 60. * ub * (pr > 0)); xa += h * ua; xb += h * ub          # 握刀的手把整把刀拖住
        for m in range(A): va[m] += h * (-f * pa[m] - wa[m] ** 2 * qa[m] - 2 * da[m] * va[m]); qa[m] += h * va[m]; ya[i, m] = va[m]
        for m in range(B): vb[m] += h * (f * pb[m] - wb[m] ** 2 * qb[m] - 2 * db_[m] * vb[m]); qb[m] += h * vb[m]; yb[i, m] = vb[m]
    return ya, yb, F
def blade(rng, L=.82, th=.0062, at=.62, fmax=14000., hold=1., knee=900.):
    """一把刀的弯法和扭法：长 L 米、厚 th 米，在 at 处挨撞。越高的调停得越快；hold 越大手握得越死"""
    f1 = 1.028 * th / L ** 2 * 5050; n = np.arange(1, 80); f = f1 * ((2 * n + 1) / 3.011) ** 2 * (1 + rng.normal(0, .035, 79)); q = f < fmax; f = f[q]; k = (2 * n[q] + 1) * np.pi / 2; p = 1.9 * np.cos(k * at + rng.uniform(-.25, .25)) + rng.normal(0, .25, len(k))
    m = np.arange(1, 60); g = (2 * m - 1) * 3150. / (4 * L) * 2 * th / .034 * (1 + rng.normal(0, .03, 59)); g = g[g < fmax]; pg = .8 * np.sin((2 * m[:len(g)] - 1) * np.pi / 2 * at) + rng.normal(0, .2, len(g))          # 刀身拧着颤，调子一格一格挨得密，听着才像铁不像玻璃
    f = np.r_[f, g]; p = np.r_[p, pg]; w = 2 * np.pi * f; d = hold * (14 + 9 * (f / 1000) ** 1.05); rad = np.minimum(f / knee, 1.) ** 1.2 / (1 + (f / 7500) ** 2) ** .5; return w, d, p / np.sqrt(.55), rad * p
def clash(rng, ring=.07, v=5., hold=1., stiff=1.6e8, th=(.0062, .0075), dark=6500, dur=.6, grind=0., gt=.09, knee=900., steep=0., press=0.):
    """press：两边手上还顶着多大的劲（牛），刀弹开又被压回去，嗑几下才咬死。ring：金属声留多久（秒，掉 60 分贝）。grind：两把刀咬住、刃口一格一格磨过去的劲，让响声发毛，不是干净的"叮"；gt 磨多久"""
    fs = FS * 4; n = int(dur * fs); wa, da, pa, ra = blade(rng, .80 * rng.uniform(.97, 1.03), th[0], rng.uniform(.52, .68), hold=hold, knee=knee); wb, db_, pb, rb = blade(rng, .74 * rng.uniform(.97, 1.03), th[1], rng.uniform(.45, .7), hold=hold, knee=knee); c = 6.9 / ring; h = lambda w: .6 + .4 * (w / 2 / np.pi / 2500) ** .5 + steep * (w / 2 / np.pi / 2200) ** 1.6; da = da + c * h(wa); db_ = db_ + c * h(wb)
    g = np.zeros(n)
    if grind:
        t = .004 + rng.gamma(1.2, gt / 2.2, int(2600 * gt * 2)); t = t[t < dur - .01]; w = 6                      # 一格一格的咬合，每下 30 微秒上下
        for q in t: i = int(q * fs); g[i:i + w] += rng.exponential(1.) * np.hanning(w) * np.exp(-q / gt)
        g *= grind * 900.
    ya, yb, F = _clash(wa, da, pa, wb, db_, pb, stiff, v, .12, n, fs, g, press); y = ya @ ra + yb @ rb; y = soxr.resample(y, fs, FS, 'VHQ'); f = soxr.resample(F, fs, FS, 'VHQ'); return lp(y, dark, 1), np.maximum(f, 0) / (f.max() + 1e-9)
def scrape(rng, dur, t60, ring=.05, lo=1800, hi=9000, dens=2600):
    """刀刃贴着刀刃滑过去，锯齿一样一格一格的"""
    n = smp(dur); u = np.arange(n) / FS; t = swept(rng, n, dens * 10 ** (-3 * u / t60)); a = rng.exponential(1., len(t)) * 10 ** (-3 * t / t60) * rng.choice([-1, 1], len(t)); g = grit(rng, t, a, 4e-5, dur, 1.5); f = np.sort(rng.uniform(lo, hi, 14)); return bp(.5 * g + unit(modes(g, f, ring * (2500 / f) ** .6, rng.uniform(.4, 1, 14))) * .5 * np.abs(g).max(), lo * .7, hi, 1)
def crack(rng, dur=.2, n=34, out=.028, lo=600, hi=3600, power=1.5, first=0.):
    """碎裂：一把大小不等的断茬，头几下最狠，越往后越碎。每一截有自己的闷脆"""
    y = np.zeros(smp(dur)); t = np.r_[first, first + np.sort(rng.gamma(1.05, out, n))]; a = np.r_[1.2, rng.pareto(power, n).clip(0, 6) / 3 + .06] * np.exp(-(t - first) / (out * 3))
    for i in range(len(t)):
        if t[i] > dur - .03: continue
        m = smp(.03); x = np.zeros(m); c = rng.uniform(4e-5, 1.6e-4); k = np.arange(m) / FS - 6e-4; x = -k / c * np.exp(.5 - (k / c) ** 2 / 2); f = np.exp(rng.uniform(np.log(lo), np.log(hi))) * np.array([1, 1.7, 2.6]); put(y, .35 * x + modes(x, f, np.array([13., 11, 9]) / f, [1, .7, .4]), t[i], a[i] * rng.choice([-1, 1]))
    return y
def boom(rng, f0=78., t60=.16, drop_=.35, click=.0025, drive=2.2, dur=.42, air_=.5, fall=.022):
    """闷响：身子接住那一下。低频往下坠，再压一压，外放小喇叭也听得见。坠得快、停得快，才是"咚"，不是"嗡" """
    n = smp(dur); t = np.arange(n) / FS; f = f0 * (1 + drop_ * np.exp(-t / fall)); y = np.sin(2 * np.pi * np.cumsum(f) / FS + .4) * (1 - np.exp(-t / click)) * 10 ** (-3 * t / t60); y += .45 * np.sin(2 * np.pi * np.cumsum(f * 1.83) / FS) * (1 - np.exp(-t / click)) * 10 ** (-3 * t / (t60 * .6)); y += air_ * unit(bp(rng.standard_normal(n), 90, 520, 1) * push(n, .003, t60 * .16), 8); return sat(y / np.abs(y).max(), drive)
def squelch(rng, dur=.13, lo=520, hi=2300, bub=60):
    """刀从稠墨里带出来那一下：吸住、放开，声音往上滑；里头是气泡和湿噪声，不是哨子"""
    n = smp(dur + .05); u = np.clip(np.arange(n) / FS / dur, 0, 1); f = lo * (hi / lo) ** (u ** .8); w = rng.standard_normal(n) * np.exp(wander(rng, n, 190, .9)); y = np.zeros(n); z1 = z2 = 0.
    y = _slide(w, f, 2.2, FS); e = np.sin(np.pi * u ** .7) ** 1.4 * (np.arange(n) / FS < dur); t = np.sort(rng.uniform(.004, dur, bub)); r = 3.26 / np.interp(t, np.arange(n) / FS, f) * 1000; z = np.zeros(n)
    for i in range(bub): ringing(z, smp(t[i]), 3260. / r[i] * rng.uniform(.8, 1.25), (.13 / (r[i] * 1e-3)) * 2.2, .05, rng.uniform(.3, 1), FS)
    return (unit(y, 15) + .8 * unit(z, 15)) * e
@nb.njit(cache=True, fastmath=True)
def _slide(x, f, q, fs):
    """会动的带通"""
    y = np.zeros(len(x)); a = 0.; b = 0.
    for i in range(len(x)):
        g = np.tan(np.pi * f[i] / fs); k = 1. / q; h = 1. / (1. + g * (g + k)); v = h * (x[i] - (g + k) * a - b); w = g * v + a; a = g * v + w; u = g * w + b; b = g * w + u; y[i] = w * k
    return y
def shake(rng, dur=.6, n=120, t0=.004, up=1.4, big=.12):
    """刀上挂着的雨水被震飞：先是一蓬细的，再零星落地"""
    a = t0 + .012 + rng.gamma(1.6, .03, n); j = fizz(rng, dur, a[a < dur - .05], rng.gamma(2, .5, (a < dur - .05).sum()), .75, .35, grow=.2); m = n // 3; v = np.abs(rng.normal(0, up, m)) + .5; t = t0 + 2 * v / 9.8 * rng.uniform(.7, 1.3, m); t = t[t < dur - .06]; return .7 * unit(j, 20), .5 * unit(spray(rng, dur, t, rng.gamma(2.5, .4, len(t)), big, .8), 30)
