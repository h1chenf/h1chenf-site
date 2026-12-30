"""清脆的打铁声。跟上一轮不同的地方：刀身只有三厘米多宽，3 千赫以下本来就放不出多少声音，上一轮把 500 到 2000 赫兹放得太多，所以闷。
这里照刀真正往外放声音的样子算，再把碎裂声拿掉、闷响收短，让铁自己响完。"""
from .hits import *
from .blade import _clash, _slide
from .hits import _mix
def edge(rng, L=.8, th=.0062, w=.034, at=.6, fmax=17000., hold=.2, knee=3200., slope=2., tilt_=0., jit=.03, ring=.6, hi=.55, air_=11000., split=0, sp_=.012, hf=6.):
    """一把刀的弯法和扭法。hold 手握得多死；ring 掉 60 分贝要几秒（5 千赫那儿）；hi 越大高的调子停得越快；knee 往下放不出声"""
    f1 = 1.028 * th / L ** 2 * 5050; n = np.arange(1, 90); f = f1 * ((2 * n + 1) / 3.011) ** 2 * (1 + rng.normal(0, jit, 89)); q = f < fmax; f = f[q]; k = (2 * n[q] + 1) * np.pi / 2; p = 1.9 * np.cos(k * at + rng.uniform(-.25, .25)) + rng.normal(0, .3, len(k))
    m = np.arange(1, 90); g = (2 * m - 1) * 3150. / (4 * L) * 2 * th / w * (1 + rng.normal(0, jit, 89)); g = g[g < fmax]; pg = .9 * np.sin((2 * m[:len(g)] - 1) * np.pi / 2 * at) + rng.normal(0, .25, len(g))
    f = np.r_[f, g]; p = np.r_[p, pg]
    for _ in range(split): f = np.r_[f, f[:len(n) and len(f)] * (1 + rng.normal(0, sp_, len(f)))]; p = np.r_[p, p * rng.uniform(.35, .95, len(p)) * rng.choice([-1, 1], len(p))]          # 厚铁块不是一根细棍：每个调子旁边都挨着一两个差不多的，听着才是铁砧不是铃铛
    q = f < fmax; f, p = f[q], p[q]; W = 2 * np.pi * f; d = 6.9 / ring * (f / 5000) ** hi * rng.lognormal(0, .28, len(f)) + hold * (10 + 60 * np.exp(-f / 900)) + hf * (f / 10000) ** 2; rad = np.minimum(f / knee, 1.) ** slope * (np.maximum(f, knee) / knee) ** (tilt_ / 6.02) / (1 + (f / air_) ** 4) ** .5; return W, d, p / np.sqrt(.55), rad * p
def ringing_steel(rng, a, b, v=5., stiff=1.2e9, dur=.9, press=0., grind=0., gt=.05, hz=.10, bal=1.):
    """两把刀在时间里真的撞一回。a、b 是两把刀的参数。返回（声音，接触力）"""
    fs = FS * 4; n = int(dur * fs); wa, da, pa, ra = edge(rng, **a); wb, db_, pb, rb = edge(rng, **b); g = np.zeros(n)
    if grind:
        t = .002 + rng.gamma(1.2, gt / 2.2, int(3200 * gt * 2)); t = t[t < dur - .01]; k = 6
        for q in t: i = int(q * fs); g[i:i + k] += rng.exponential(1.) * np.hanning(k) * np.exp(-q / gt)
        g *= grind * 900.
    ya, yb, F = _clash(wa, da, pa, wb, db_, pb, stiff, v, hz, n, fs, g, press); y = bal * (ya @ ra) + yb @ rb; return soxr.resample(y, fs, FS, 'VHQ'), np.maximum(soxr.resample(F, fs, FS, 'VHQ'), 0)
def sparks(rng, dur=.35, n=130, out=.05, t0=.001, lo=5200, hi=15000, top=8.):
    """火星子：一把极细的爆点，头几十毫秒最密，往后零星几粒"""
    m = rng.poisson(n); t = t0 + np.where(rng.random(m) < .7, rng.exponential(out * .55, m), rng.gamma(2., out, m)); t = t[t < dur - .02]; a = rng.pareto(1.7, len(t)).clip(0, top) + .12; y = grit(rng, t, a * rng.choice([-1, 1], len(t)) * np.exp(-t / (out * 4)), 1.7e-5, dur, 1.6); return bp(y, lo, hi, 1)
def knock(rng, f0=120., t60=.06, drive=1.6):
    """手上那一下分量：短、低、停得干净"""
    n = smp(.2); t = np.arange(n) / FS; f = f0 * (1 + .55 * np.exp(-t / .009)); y = np.sin(2 * np.pi * np.cumsum(f) / FS + .3) * (1 - np.exp(-t / .0012)) * 10 ** (-3 * t / t60) + .35 * unit(bp(rng.standard_normal(n), 180, 900, 1) * push(n, .001, t60 * .10), 5) * .5; return sat(y / np.abs(y).max(), drive)
def mix2(n, items):
    """items：[(声音, 分贝, 方位, 高低, 远近, 要不要耳廓)]。铁和火星不过耳廓那一道，不然七千赫那儿会被吃掉一块"""
    y = np.zeros((n, 2))
    for x, g, az, el, d, pin in items: s = spat(x[:n], az, el, d, 1., pin)[:n] * d * G(g); y[:len(s)] += s
    return y
CLANG = dict(
    # 丁 脆：干干净净一声"锵"，铁先冒头，四分之一秒收完
    ding=dict(a=dict(L=.80, th=.0062, ring=.22, tilt_=3.5, knee=3400, hold=.55, hi=.35), b=dict(L=.74, th=.0075, ring=.20, tilt_=3.5, knee=3400, hold=.55, hi=.35), v=5.5, m=0, sc=-26, sd=.018, sp=-27, sn=90, so=.030, kn=-10, kf=122, kt=.055, cl=-14, pk=.85, tau=.006, drive=2.2, echo=-15, dk=6500, sh=-31),
    # 戊 铁砧：打铁那一声"铛"，尾巴留到半秒
    wu=dict(bal=5., a=dict(L=.27, th=.0215, ring=3.0, tilt_=.5, w=.06, split=2, hi=.25, knee=4300, slope=2.6, hold=.45, hf=12.), b=dict(L=.78, th=.0066, ring=.26, tilt_=4., knee=3600), v=5.0, m=0, sc=-24, sd=.02, sp=-25, sn=70, so=.03, kn=-9, kf=98, kt=.070, cl=-13, pk=.75, tau=.007, drive=2.0, echo=-15, dk=6500, sh=-31),
    # 己 火星：刃口咬着刃口带过去，迸一把火星，"嚓锵"
    ji=dict(a=dict(L=.80, th=.0060, ring=.44, tilt_=3.5, knee=3400, hold=.5, hi=.4), b=dict(L=.72, th=.0072, ring=.40, tilt_=3.5, knee=3400, hold=.5, hi=.4), v=5.5, m=1, sc=-4, sd=.10, sp=-9, sn=600, top=2.5, so=.075, kn=-10, kf=128, kt=.050, cl=-14, pk=.65, tau=.007, drive=2.3, echo=-15, dk=6500, sh=-31),
    # 庚 当啷：刀弹开又磕一下，"锵、锵"挨着
    geng=dict(low=1.17, a=dict(L=.80, th=.0064, ring=.24, tilt_=2.5, knee=3200, hold=.5, hi=.4), b=dict(L=.70, th=.0080, ring=.26, tilt_=2.5, knee=3200, hold=.5, hi=.4), v=5.5, m=0, two=(.072, .096, -1.), sc=-20, sd=.02, sp=-22, sn=90, so=.03, kn=-10, kf=112, kt=.055, cl=-14, pk=.7, tau=.006, drive=1.9, echo=-15, dk=6500, sh=-31))
def clangs(rng, kind='ding', lead=.004, parts=None, **tw):
    K = {**CLANG[kind], **tw}; n = smp(1.15); z = lambda x, t=0., g=1.: put(np.zeros(n), x, lead + t, g); jig = lambda s=1.: rng.normal(0, s); mv = lambda d: {**d, 'at': rng.uniform(.5, .7), 'L': d['L'] * rng.uniform(.985, 1.015)}
    m, F = ringing_steel(rng, mv(K['a']), mv(K['b']), K['v'] * rng.uniform(.9, 1.12), bal=K.get('bal', 1.)); m = z(unit(m, 4))
    if 'two' in K: t0, t1, g = K['two']; w = K.get('low', 1.); q, _ = ringing_steel(rng, mv({**K['a'], 'L': K['a']['L'] * w}), mv({**K['b'], 'L': K['b']['L'] * w}), K['v'] * .7); m = m + z(unit(q, 4), rng.uniform(t0, t1), G(g + jig(.7)))
    s = scrape(rng, .3, K['sd'] * 2.4, .02, 2600, 9500); j, r = shake(rng, .6, 60); f1, f2 = sparks(rng, .45, K['sn'], K['so'], top=K.get('top', 8.)), sparks(rng, .45, K['sn'], K['so'], top=K.get('top', 8.)); k = knock(rng, K['kf'] * rng.uniform(.94, 1.07), K['kt']); c = bp(tap(rng, 4, 6e-5, .0008, .05), 1500, 14000, 1); a = 1.5 * rng.choice([-1, 1])
    L = dict(metal=(m, K['m'], a, -4, 1.6, False), click=(z(unit(c, 2)), K['cl'], a, -4, 1.6, False), scrape=(z(unit(s, 10), .0015), K['sc'] + jig(), -a, -3, 1.6, False), spark_l=(z(unit(f1, 20)), K['sp'] + jig(), -34, -2, 1.6, False), spark_r=(z(unit(f2, 20)), K['sp'] + jig(), 34, 2, 1.6, False), knock=(z(unit(k, 20)), K['kn'] + jig(.5), 0, -18, 1.9, True), spray_l=(z(j), K['sh'], -48, 0, 1.7, True), fall_r=(z(r), K['sh'] - 2, 50, -45, 1.9, True))
    if parts is not None: parts.update({k_: v[0] * G(v[1]) for k_, v in L.items()})
    y = punch(mix2(n, L.values()), lead, K['pk'], K['tau'], K['drive']); return trim(together(y, alley(rng, y, K['echo'], 1., .34, K['dk'])), -60)
