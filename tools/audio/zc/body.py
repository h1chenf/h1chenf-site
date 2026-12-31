"""身子和刀自己的声音：挥刀、挨打、碎掉、落地、被阳光灼退。
挨打、碎掉、落地跟着主角的四段走：0 裸影 1 缝腕 2 裹躯 3 披衣。规矩照 docs/07：裸影落地无声、挨打是虚空的风声，裹躯以后是闷重的革响，越往后越沉。"""
from .cuts import *
from .blade import _slide
E = lambda n, a, d: (1 - np.exp(-np.arange(n) / FS / a)) * 10 ** (-3 * np.arange(n) / FS / d)          # a 秒冒头，d 秒掉 60 分贝

# ================= 挥刀：没砍中只有风声 =================
def bell2(n, peak, sr, sf): t = np.arange(n) / FS - peak; return np.exp(-.5 * (t / np.where(t < 0, sr, sf)) ** 2)
def whoosh(rng, dur, peak, sr, sf, vp=28., th=.006, q=1.4, rag=.5, hiss=-9., seg=7, pw=2.6):
    """刀划过空气。刀身一截一截各带各的旋涡：离手越远越快，声音越高越响；th 是刀迎风的厚薄（米），越薄越尖。rag 越大越毛"""
    n = smp(dur); v = bell2(n, peak, sr, sf); y = np.zeros(n); z = np.zeros(n)
    for r in np.linspace(.34, 1., seg):
        u = v * vp * r * rng.uniform(.94, 1.06); f = np.clip(.2 * u / th, 70, 15000); am = np.exp(wander(rng, n, 95, rag) + wander(rng, n, 420, rag * .8)); y += _slide(rng.standard_normal(n), f, q, FS) * am * (u / vp) ** pw
        z += _slide(rng.standard_normal(n), np.clip(f * 4.2, 900, 16500), .8, FS) * np.exp(wander(rng, n, 240, rag)) * (u / vp) ** (pw + 1)
    return unit(y, 20) + G(hiss) * unit(z, 20)
def sleeve(rng, dur, peak, w, heavy=0.):
    """袖子和衣摆跟着刀带起来，布兜住风"噗"地一下"""
    n = smp(dur); m = bp(rng.standard_normal(n), 95, 520, 1) * np.exp(wander(rng, n, 46, .75)) * bell2(n, peak + .012, w * .8, w * 1.3); r = rub(rng, dur, 900, 6000 - 1800 * heavy, lambda u: bell2(n, peak + .02, w, w * 1.5), 80, .85); return unit(m, 20) + .5 * unit(r, 20)
def sweep3(rng, x, a0=-22, a1=22, peak=.06, w=.05, el=0., d=1.5):
    """一边响一边从一侧走到另一侧，走得不多，外放也不怪"""
    n = len(x); u = np.clip((np.arange(n) / FS - peak) / (2.2 * w) + .5, 0, 1); y = np.zeros((n + NF, 2)); W = (np.clip(1 - 2 * u, 0, 1), 1 - np.abs(2 * u - 1), np.clip(2 * u - 1, 0, 1))
    for k, a in zip(W, (a0, (a0 + a1) / 2, a1)): s = spat(x * np.sin(np.pi / 2 * k), a, el, d); y[:len(s)] += s[:len(y)]
    return y * d
def settle_at(y, at, ms=45):
    """把最响的那一刻挪到 at 秒，几遍挥刀换着放才都对得上刀"""
    k = smp(ms / 1e3); i = int(np.argmax(np.convolve((y ** 2).sum(1), np.ones(k) / k, 'same'))) - smp(at); y = y[i:] if i > 0 else np.r_[np.zeros((-i, 2)), y]; m = smp(.006); y = y.copy(); y[:m] *= np.linspace(0, 1, m)[:, None] ** 2; return y
SWING = dict(          # pk 是最响的那一刻（秒），出刀要提前这么多开始放。照真棍子真刀的录音：起得慢，过了最响那一点马上没
    # 甲 薄：刃口朝前，又快又窄，"嗖"
    jia=dict(th=.0058, vp=31, pk=.082, sr=.034, sf=.019, q=4.6, rag=.28, hiss=-14, cl=-16, lo=-24),
    # 乙 沉：刀身带着分量，"呼"，底下垫一口气
    yi=dict(th=.0120, vp=30, pk=.090, sr=.040, sf=.025, q=4.6, rag=.36, hiss=-17, cl=-13, lo=-13),
    # 丙 撕：空气是被扯开的，毛的，"嘶啦"
    bing=dict(th=.0085, vp=31, pk=.085, sr=.036, sf=.022, q=4.0, rag=.50, hiss=-12, cl=-14, lo=-19, tear=-10))
def swing(rng, kind='jia', heavy=0., parts=None, **tw):
    K = {**SWING[kind], **tw}; h = heavy; pk = K['pk'] * (1 + .55 * h); sr = K['sr'] * (1 + .60 * h); sf = K['sf'] * (1 + .95 * h) * rng.uniform(.9, 1.15); dur = pk + sf * 6 + .08; n = smp(dur); jig = lambda s=.7: rng.normal(0, s); sd = rng.choice([-1, 1]); L = {}
    L['air'] = unit(whoosh(rng, dur, pk, sr, sf, K['vp'] * rng.uniform(.93, 1.08), K['th'] * (1 + .55 * h), K['q'], K['rag'], K['hiss'] - 2 * h), 20)
    L['cloth'] = unit(sleeve(rng, dur, pk, sf * .9, h), 20)[:n] * G(K['cl'] + 2 * h + jig())
    L['low'] = unit(bp(rng.standard_normal(n), 70, 260 - 60 * h, 1) * np.exp(wander(rng, n, 30, .5)) * bell2(n, pk + .01, sr * 1.1, sf * 1.2), 25) * G(K['lo'] + 5 * h + jig())
    if 'tear' in K: t = swept(rng, n, 5200 * bell2(n, pk, sr * .8, sf * .8)); L['tear'] = unit(bp(grit(rng, t, rng.lognormal(0, .9, len(t)) * rng.choice([-1, 1], len(t)), 5.2e-5 * (1 + .35 * h), dur, 1.8), 500, 9000, 1), 20)[:n] * G(K['tear'] + jig())
    x = sum(v[:n] for v in L.values())
    if parts is not None: parts.update(L)
    y = sweep3(rng, x, -20 * sd, 20 * sd, pk, sf); y = settle_at(sat(y / np.abs(y).max(), 1.25), pk); return trim(together(y, alley(rng, y, -19, 1., .28, 3600)), -56)

# ================= 挨打 =================
def hollow(rng, dur=.6, f0=640., f1=210., gl=.14, q=7., att=.055, t60=.65, fl=12., dp=.30, second=.5, brea=.05, ratio=2.42):
    """虚空的风：刀从空心的影子里穿过去，一股气跟着灌进来又漏光。窄窄的一条往下滑，边上抖几下，听得出是空的，听不出调"""
    n = smp(dur); t = np.arange(n) / FS; f = (f1 + (f0 - f1) * np.exp(-t / gl)) * np.exp(wander(rng, n, 7, .10)); ph = 2 * np.pi * np.cumsum(fl * (1 + .35 * wander(rng, n, 6, 1.))) / FS; am = np.clip(1 - dp * (.5 - .5 * np.cos(ph)), 0, 1) * np.exp(wander(rng, n, 40, .22)); a = np.sin(np.pi / 2 * np.clip(t / att, 0, 1)) ** 2 * 10 ** (-3 * np.maximum(t - att, 0) / t60)
    return (_slide(rng.standard_normal(n), f, q, FS) + second * _slide(rng.standard_normal(n), f * ratio, q * 1.3, FS) + brea * _slide(rng.standard_normal(n), np.clip(f * 6, 0, 12000), .7, FS)) * am * a
def through_(rng, pk=.014, sr=.007, sf=.016, f=2600, q=1.):
    """刃口从影子里过去的那一下，很短"""
    n = smp(.16); v = bell2(n, pk, sr, sf); return _slide(rng.standard_normal(n), np.clip(f * v, 90, 9000), q, FS) * v ** 2.4 * np.exp(wander(rng, n, 200, .35))
def snaps(rng, dur, t, a, lo=1800, hi=7500, ring=(.0048, .018), c=(1.6e-5, 4.2e-5)):
    """又薄又脆的东西一下一下断：每一下一个极窄的尖，后头带一小截脆响。零零星星的才像碎，挤成一片就成了放屁"""
    y = np.zeros(smp(dur) + 700)
    for q, g in zip(t, a):
        w = rng.uniform(*c); m = smp(.014); k = np.arange(m) / FS - 5 * w; x = -k / w * np.exp(.5 - (k / w) ** 2 / 2); f = np.exp(rng.uniform(np.log(lo), np.log(hi))) * np.array([1., 1.47, 2.2]) * rng.uniform(.95, 1.06, 3); put(y, .5 * x + .8 * modes(x, f, rng.uniform(*ring) * np.array([1., .75, .5]), rng.uniform(.4, 1., 3)), q, g * rng.choice([-1, 1]))
    return y[:smp(dur)]
def ash(rng, dur=.34, tau=.05, big=34, fine=9000, mix=.55, tail=.12, lo=1800, hi=7500, p=1.35):
    """一把纸灰攥碎："嚓"，几十下清楚的脆断，外头裹一层极细的沙"""
    n = smp(dur); u = np.arange(n) / FS; m = rng.poisson(big) + 3; t = np.where(rng.random(m) < .7, rng.gamma(1.2, tau * .8, m), rng.gamma(2., tail, m)); t = t[t < dur - .02]; s = snaps(rng, dur, t + .001, (rng.pareto(p, len(t)) + .25).clip(0, 5) * np.exp(-t / (tau * 5)), lo, hi)
    q = swept(rng, n, fine * np.exp(-u / tau) * np.minimum(u / .004 + .2, 1)); return unit(s, 6) + mix * unit(hp(grit(rng, q, rng.standard_normal(len(q)), 2.6e-5, dur, 1.5)[:n], 1500, 1), 12)
def crust(rng, dur=.3, m=24, out=.012, lo=900, hi=4600, p=1.3):
    """一层干蜡壳裂开：头一下最狠，后头跟着一串越来越碎的断茬，比纸灰厚，响得低"""
    t = np.r_[0., np.sort(rng.gamma(1.1, out, m))]; t = t[t < dur - .02]; return snaps(rng, dur, t + .0005, np.r_[1.6, (rng.pareto(p, len(t) - 1) + .2).clip(0, 4) * np.exp(-t[1:] / (out * 4))], lo, hi, (.010, .034), (3.2e-5, 9.5e-5))
def flakes(rng, dur, m, t0=0., spread=.10, lo=2200, hi=8500, late=1.6, fall=None):
    """影屑：烧过的纸灰那样的薄片，零零星星落下来。又干又轻，没有音高"""
    m = rng.poisson(m) + 2; t = t0 + rng.gamma(late, spread / late, m) if fall is None else t0 + np.sqrt(2 * rng.uniform(*fall, m) / 9.8) + rng.uniform(0, .02, m); t = t[t < dur - .01]; y = snaps(rng, dur, t, rng.lognormal(0, .7, len(t)), lo, hi, (.003, .010), (1.5e-5, 3.6e-5))
    n = len(y); e = np.zeros(n); [put(e, np.hanning(smp(.05)), q - .02) for q in t]; w = hp(rng.standard_normal(n), 2600, 1) * np.exp(wander(rng, n, 220, .8)) * e; return unit(y, 6) + .16 * unit(w, 25)
def bits(rng, dur, t, a, lo=900, hi=3000, ring=(.003, .010), hops=1, back=.45, c=(2.4e-5, 5.5e-5), nz=2.):
    """蜡壳的碎片落在湿石头上：干的、薄的，"嗒"一下就没，再轻轻弹一下。几个音挤在一起又停得快，听不出是铜钱还是玻璃"""
    R = np.array([1., 1.37, 1.83, 2.61]); y = np.zeros(smp(dur) + 1200)
    for q, g in zip(t, a):
        gap = rng.uniform(.045, .10)
        for _ in range(1 + rng.integers(0, hops + 1)):
            if q > dur - .02: break
            w = rng.uniform(*c); m = smp(.02); k = np.arange(m) / FS - 5 * w; x = -k / w * np.exp(.5 - (k / w) ** 2 / 2); f = np.exp(rng.uniform(np.log(lo), np.log(hi))) * R * rng.uniform(.9, 1.1, 4); b = bp(rng.standard_normal(m), lo * .7, min(hi * 1.6, 15000), 1) * push(m, .0002, rng.uniform(.0008, .0026)); put(y, .5 * x + .7 * modes(x, f, rng.uniform(*ring) * np.linspace(1, .55, 4), rng.uniform(.4, 1., 4)) + nz * .35 * unit(b, 2), q, g * rng.choice([-1, 1])); q += gap; g *= rng.uniform(.3, .55); gap *= back
    return y[:smp(dur)]
def linen(rng, dur=.12, lo=260, hi=2600, td=.0075):
    """缠紧的粗麻挨了一下："噗"地闷住，带一点毛"""
    n = smp(dur); return bp(rng.standard_normal(n), lo, hi, 1) * np.exp(wander(rng, n, 380, .75)) * push(n, .0011, td) + .35 * unit(bp(rng.standard_normal(n), 2200, 7000, 1) * push(n, .0004, .0022), 3) * .4
def leather(rng, f0=150., k=1., slap=.7, stiff=1.):
    """浸过蜡的厚革挨了一下：里头"嘭"地鼓一下，皮面"啪"，都停得很快。几处一起鼓，听不出调"""
    n = smp(.22); x = push(n, .0010 / stiff, .0030); d = np.diff(x, prepend=0.); f = f0 * np.array([1, 1.42, 1.93, 2.74, 3.9, 5.7, 8.3]) * rng.uniform(.93, 1.08, 7); T = np.array([.060, .052, .042, .030, .020, .013, .008]) * k * rng.uniform(.85, 1.2, 7)
    b = modes(d + .02 * rng.standard_normal(n) * push(n, .0012, .006), f, T, rng.uniform(.6, 1.1, 7) * np.array([1, 1, .95, .8, .6, .42, .28])); s = bp(rng.standard_normal(n), 420, 3400, 1) * np.exp(wander(rng, n, 420, .7)) * push(n, .0007, .0052); return unit(b, 8) + slap * unit(s, 4)
def flop(rng, dur=.26, wet=.5, lo=110, hi=800, td=.026):
    """湿透的长衣甩过来拍在身上"""
    n = smp(dur); w = rng.standard_normal(n) * np.exp(wander(rng, n, 160, .65)); return unit((bp(w, lo, hi, 1) + .45 * bp(w, hi, hi * 4.4, 1)) * push(n, .010, td), 15) + wet * unit(sheet(rng, dur, .010, .006, .035, 900, 6000, .8), 20)
HURT = dict(
    # 甲 闷：裸影是一阵穿堂风，往后越来越实，到披衣是一整身湿衣旧甲挨了一下
    jia=[dict(gu=0, ga=.055, gt=.65, f0=640, pi=-7, fl=-24, fm=8, bo=None, pk=0., dv=1.2, ec=-20),
         dict(gu=-4, ga=.030, gt=.46, f0=560, pi=-10, fl=-22, fm=8, li=0, bo=(142, .050, -5), br=-16, pk=.45, dv=1.7),
         dict(gu=-14, ga=.026, gt=.40, f0=430, pi=-18, le=0, lf=150, lk=.6, ls=1.2, li=-10, bo=(104, .070, -3), fp=-7, cr=-11, ck=5, pk=.55, dv=2.1),
         dict(le=-2, lf=112, li=-9, bo=(74, .120, 0), pl=-10, fp=-5, wa=-21, cr=-16, ck=3, pk=.5, dv=2.3)],
    # 乙 裂：底子一样，外头那层蜡壳每挨一下就崩开一道小口子。裸影没有壳，是影子自己被划散了一片
    yi=[dict(gu=-3, ga=.045, gt=.55, f0=760, pi=-6, as_=-3, ab=16, fl=-17, fm=16, bo=None, pk=.15, dv=1.4),
        dict(gu=-7, ga=.028, gt=.42, f0=600, pi=-10, fl=-19, fm=12, li=-2, bo=(150, .045, -6), br=-14, ck_=-4, cn=7, pk=.55, dv=1.8),
        dict(gu=-16, ga=.026, gt=.38, f0=440, pi=-18, le=-2, lf=165, bo=(112, .070, -4), cr=-17, ck=3, ck_=-2, cn=9, sh=-16, sn=4, pk=.6, dv=2.1),
        dict(le=-4, lf=120, bo=(80, .105, -2), pl=-9, fp=-8, wa=-23, ck_=-1, cn=11, sh=-14, sn=6, pk=.55, dv=2.3)])
def _lay(rng, n, lead):
    L = {}; return L, (lambda x, t=0., g=1.: put(np.zeros(n), x, lead + t, g)), (lambda k, x, d, az=0., el=-6, r=1.6, pin=True: L.__setitem__(k, (x, d, az, el, r, pin)))
def hurt(rng, tier=0, kind='jia', lead=.004, parts=None, **tw):
    """挨打，打到的那一刻在 lead 秒处"""
    K = {**HURT[kind][tier], **tw}; D = .95; n = smp(D); L, z, add = _lay(rng, n, lead); jig = lambda s=.7: rng.normal(0, s); a = 7 * rng.choice([-1, 1])
    if 'gu' in K:
        g = K['gt'] * rng.uniform(.88, 1.15); f0 = K['f0'] * rng.uniform(.88, 1.12)
        for q, az in (('l', -24), ('r', 26)): add('gust_' + q, z(unit(hollow(rng, .85, f0 * rng.uniform(.96, 1.04), f0 * .33, .14, 7., K['ga'], g), 25)), K['gu'] - 3 + jig(.4), az, -4, 1.4)
        add('pierce', z(unit(through_(rng, f=rng.uniform(2000, 3100)), 12)), K['pi'] + jig(), -a)          # 刃口穿过影子的那一下
    if 'fl' in K: add('flakes', z(unit(flakes(rng, D, K['fm'], .006, .11), 20)), K['fl'] + jig(), a, -20)
    if 'as_' in K: add('ash', z(unit(ash(rng, .34, .035, K['ab'], 9000, .6, .07), 12)), K['as_'] + jig(.4), a)
    if 'li' in K: add('linen', z(unit(linen(rng), 6)), K['li'] + jig(.5), a)
    if 'le' in K: add('leather', z(unit(leather(rng, K['lf'] * rng.uniform(.94, 1.07), K.get('lk', 1.), K.get('ls', .7)), 8)), K['le'] + jig(.4), a * .5, -8)
    if K.get('bo'): f, t, g = K['bo']; add('body', z(unit(knock(rng, f * rng.uniform(.94, 1.07), t, 1.9), 20), .0005), g + jig(.4), 0, -18, 1.9)
    if 'br' in K: add('brass', z(lp(unit(clatter(rng, .3, [(.002, 1.), (.020 + rng.uniform(0, .02), .45)], [1850, 2630], .045, 1.3e-4, 1.2)), 7500, 1)), K['br'] + jig(), 18, -6, 1.4)
    if 'pl' in K: add('plate', z(unit(lp(clatter(rng, .5, [(.002, 1.), (.024, .55), (.052 + rng.uniform(0, .03), .4), (.11 + rng.uniform(0, .04), .22)], [235, 352, 498, 690], .085, 3.4e-4, 1.5), 3000, 1))), K['pl'] + jig(), -a, -10, 1.5)
    if 'fp' in K: add('flop', z(unit(flop(rng), 15), .018 + rng.uniform(0, .012)), K['fp'] + jig(), -a * 2, -16, 1.6)
    if 'cr' in K: add('creak', z(unit(hide(rng, rng.uniform(.13, .20), K['ck'])), .030), K['cr'] + jig(), -a, -8, 1.5)
    if 'ck_' in K: add('crack', z(unit(crust(rng, .3, K['cn'], .010 + .004 * tier, 1700 - 200 * tier, 6600 - 500 * tier), 6)), K['ck_'] + jig(.5), a)
    if 'sh' in K:
        for s, az in (('l', -40), ('r', 38)): t = np.sqrt(2 * rng.uniform(.10, .8, K['sn']) / 9.8); add('chip_' + s, z(unit(bits(rng, D - .1, t, rng.lognormal(-.3, .8, len(t)), 1000 - 80 * tier, 3400 - 200 * tier), 6)), K['sh'] + jig(), az, -46, 1.8)
    if 'wa' in K: j, _ = shake(rng, .6, 70); add('wet_l', z(j), K['wa'], -45, 0, 1.7); add('wet_r', z(np.roll(j, 173)), K['wa'], 43, 3, 1.7)          # 衣服上震出来的一层水雾
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()})
    y = punch(mix2(n, L.values()), lead, K['pk'], .007, K['dv']); return trim(together(y, alley(rng, y, K.get('ec', -15), 1., .32, 3200)), -58)

# ================= 碎掉：游戏里 0.32 秒看着他碎，0.5 秒全黑，0.53 秒剪线，所以半秒之内得散干净 =================
def stitch(rng, big=0.):
    """一针崩开，跟留用的"线断"是同一根线：几十根纤维挨个断，最后一根最响；线一松，缝着的布轻轻"噗"一下，听不出调"""
    n = smp(.07); t = np.sort(rng.beta(2.2, 1.3, 40)) * .007 * rng.uniform(.6, 1.2); x = grit(rng, t + .001, (.3 + .7 * (t / t.max()) ** 1.5) * rng.lognormal(0, .5, 40) * rng.choice([-1, 1], 40), 7e-5 * rng.uniform(.75, 1.2), .07, 1.7)[:n]; s = bp(rng.standard_normal(n), 300 - 90 * big, 1900 - 800 * big, 1) * push(n, .0007, .0036 + .0025 * big)
    f = rng.uniform(900, 2600) * (1 - .2 * big) * np.array([1, 1.71, 2.63]) * rng.uniform(.93, 1.07, 3); return unit(x, 4) + .65 * unit(np.roll(s, smp(.003)), 4) + .35 * unit(modes(push(n, .0003, .0008), f, np.array([.010, .008, .006]), [1, .8, .6]), 4)
SHATTER = dict(
    # 甲 散：像一把纸灰攥碎了扬出去，壳越厚，灰里头的硬片越多
    jia=[dict(cm=0, ct=.045, cb=34, mx=.75, ou=-7, fl=-13, fn=30, pk=.25, dv=1.4),
         dict(cm=0, ct=.050, cb=42, mx=.65, ou=-8, fl=-14, fn=32, rp=-9, bo=(150, .05, -13), br=-15, pk=.35, dv=1.6),
         dict(cm=-1, ct=.055, cb=52, mx=.55, ou=-10, fl=-15, fn=34, ck=-5, cn=14, bo=(110, .075, -7), hi=-8, sh=-13, sn=10, pk=.4, dv=1.8),
         dict(cm=-2, ct=.060, cb=64, mx=.5, ou=-12, fl=-16, fn=36, ck=-2, cn=22, bo=(78, .12, -3), hi=-9, sh=-11, sn=16, pl=-9, co=-4, pk=.4, dv=2.)],
    # 乙 裂：先"喀"地裂透，停一口气，再哗啦塌下来
    yi=[dict(ck=0, cn=8, co_=.007, cl=1700, ch=7000, cm=-4, ct=.030, cb=20, ou=-10, fl=-14, fn=24, pk=.45, dv=1.6),
        dict(ck=0, cn=12, co_=.009, cl=1200, ch=6000, cm=-7, ct=.035, cb=24, sn2=-6, bo=(150, .05, -10), fl=-15, fn=24, sh=-14, sn=8, br=-14, pk=.5, dv=1.8),
        dict(ck=0, cn=18, co_=.012, cl=850, ch=5000, tw=1, cm=-9, ct=.040, cb=28, sn2=-3, bo=(108, .08, -5), hi=-10, fl=-17, fn=24, sh=-10, sn=14, pk=.5, dv=2.),
        dict(ck=0, cn=26, co_=.015, cl=560, ch=4200, tw=1, cm=-11, ct=.045, cb=32, sn2=-1, bo=(76, .13, -2), hi=-11, fl=-18, fn=24, sh=-9, sn=20, pl=-7, co=-6, pk=.5, dv=2.2)],
    # 丙 崩线：缝住他的线一针接一针崩开，越崩越快，最后整个人散掉。裸影没缝过，只有一根活扣绷紧了没断
    bing=[dict(st=0, cm=-1, ct=.045, cb=30, mx=.75, ou=-7, fl=-14, fn=28, tug=-9, pk=.25, dv=1.4),
          dict(st=3, sg=-1, sd=.085, cm=-3, ct=.045, cb=34, mx=.6, ou=-9, fl=-15, fn=28, bo=(150, .05, -12), br=-15, pk=.35, dv=1.6),
          dict(st=5, sg=0, sd=.130, cm=-4, ct=.050, cb=40, ou=-11, fl=-16, fn=30, ck=-7, cn=12, bo=(110, .075, -6), hi=-9, sh=-13, sn=8, pk=.35, dv=1.8),
          dict(st=7, sg=1, sd=.165, cm=-5, ct=.055, cb=48, ou=-13, fl=-17, fn=30, ck=-4, cn=20, bo=(78, .12, -2), hi=-10, sh=-11, sn=14, pl=-9, co=-5, pk=.35, dv=2.)])
def shatter(rng, tier=0, kind='bing', lead=.004, parts=None, **tw):
    """碎掉。0 秒开始碎，半秒之内散干净"""
    K = {**SHATTER[kind][tier], **tw}; D = .74; n = smp(D); L, z, add = _lay(rng, n, lead); jig = lambda s=.6: rng.normal(0, s); a = 6 * rng.choice([-1, 1]); T = K.get('sd', 0.) * rng.uniform(.9, 1.1)          # T：线崩完、身子散开的那一刻
    if K.get('st'):
        m = K['st']; t = T * (1 - (1 - np.arange(m) / m) ** 1.45) + rng.normal(0, .009, m) * (np.arange(m) > 0); g = np.linspace(.45, 1., m) * rng.uniform(.35, 1.2, m); g[0] = max(g[0], .55)
        for j, (s, az) in enumerate((('l', -30), ('c', 4), ('r', 32))):
            x = np.zeros(n)
            for i in range(j, m, 3): put(x, stitch(rng, tier / 3), lead + max(t[i], 0.), g[i])
            add('stitch_' + s, unit(x, 4), K['sg'] + jig(.3), az, 0, 1.3)
    if 'tug' in K: k = smp(.16); x = grit(rng, np.sort(.004 + .13 * rng.power(1.6, 8)), rng.uniform(.4, 1., 8), 7e-5, .16, 1.5)[:k]; add('tug', z(unit(modes(x, np.array([620., 1050, 1720, 2800]) * rng.uniform(.95, 1.06, 4), .007, [.8, 1, .8, .5]) + .5 * x, 4)), K['tug'], 28, -10, 1.3)          # 右手那根活扣绷紧了，没断
    if 'cm' in K:
        for s, az in (('l', -22), ('r', 24)): add('ash_' + s, z(unit(ash(rng, .40, K['ct'], K['cb'], 9000, K.get('mx', .5), .10, 1900 - 180 * tier, 7800 - 500 * tier), 12), T), K['cm'] - 3 + jig(.4), az, -6, 1.4)
    if 'ou' in K: k = smp(.30); w = _slide(rng.standard_normal(k), 420 + 1500 * np.exp(-np.arange(k) / FS / .05), .8, FS) * np.exp(wander(rng, k, 60, .5)) * E(k, .016, .24); add('out', z(unit(w, 20), T), K['ou'] + jig(), a, 0, 1.5)          # 往外挣的那一口气
    if 'fl' in K:
        for s, az in (('l', -48), ('r', 46)): add('fall_' + s, z(unit(flakes(rng, D - T - lead, K['fn'], .02, fall=(.03, .75)), 30), T), K['fl'] - 3 + jig(.4), az, -30, 1.7)
    if 'rp' in K: add('rip', z(unit(rip(rng, .055, 1200, 3600, 5e-5, .3), 10), T), K['rp'] + jig(), -a)
    if 'ck' in K:
        c = crust(rng, .34, K['cn'], K.get('co_', .014), K.get('cl', 800), K.get('ch', 4600))
        if 'tw' in K: put(c, crust(rng, .25, K['cn'] // 2, .02, K.get('cl', 800) * .8, K.get('ch', 4600) * .8), rng.uniform(.060, .085), .85)
        add('crack', z(unit(c, 8), T), K['ck'] + jig(.4), a, -4, 1.5)
    if 'sn2' in K: s = np.zeros(smp(.2)); put(s, unit(snap(rng, np.array([560., 1010, 1620, 2450]) * (1 - .14 * tier), np.array([.030, .024, .017, .011]) * (1 + .15 * tier)), 3), 0.); put(s, unit(snap(rng, np.array([720., 1290, 1950, 2900]) * (1 - .14 * tier)), 3), rng.uniform(.028, .042), .7); add('snap', z(unit(s, 5), T), K['sn2'] + jig(.4), -a, -4, 1.5)
    if K.get('bo'): f, t, g = K['bo']; add('body', z(unit(knock(rng, f * rng.uniform(.94, 1.07), t, 1.9), 20), T + .002), g + jig(.4), 0, -20, 1.9)
    if 'hi' in K: add('hide', z(unit(leather(rng, 170 - 14 * tier, 1., .8), 8), T + rng.uniform(.010, .022)), K['hi'] + jig(), -a, -10, 1.6)
    if K.get('sn') and 'sh' in K:          # 壳的碎片掉在石头上
        for s, az in (('l', -42), ('r', 40)): t = np.sqrt(2 * rng.uniform(.06, .62, K['sn'] // 2) / 9.8); add('shard_' + s, z(unit(bits(rng, D - T - lead, t, rng.lognormal(-.2, .9, len(t)), 1100 - 150 * tier, 3800 - 400 * tier), 6), T), K['sh'] + jig(), az, -46, 1.8)
    if 'br' in K: add('brass', z(lp(unit(clatter(rng, .3, [(.002, 1.), (.060, .5), (.098, .3)], [1650, 2410], .055, 1.5e-4, 1.2)), 7000, 1), T + rng.uniform(.17, .23)), K['br'] + jig(), 30, -44, 1.7)          # 护腕磕在石头上
    if 'pl' in K: h = np.sort(rng.uniform(.10, .30, 5)); add('plate', z(unit(lp(clatter(rng, .5, [(q, w) for q, w in zip(h, rng.uniform(.4, 1., 5))], [225, 338, 505, 710], .080, 3.2e-4, 1.5), 3200, 1)), T), K['pl'] + jig(), -30, -40, 1.7)
    if 'co' in K: t = T + rng.uniform(.17, .21); add('coat', z(unit(flop(rng, .24, .8, 85, 620, .022), 15), t), K['co'] + jig(.5), a * 2, -40, 1.7); add('slump', z(unit(thud(rng, .005, .012, -4., -4.), 15), t + .008), K['co'] - 3, 0, -48, 1.8)          # 空了的长衣塌在水里
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()})
    t = np.arange(n) / FS; y = mix2(n, L.values()) * np.where(t < .445, 1., np.exp(-np.maximum(t - .445, 0) / .036))[:, None]; y = punch(y, lead + (T if K.get('st') else 0.), K['pk'], .008, K['dv']); return trim(together(y, alley(rng, y, -17, 1., .22, 3000)), -58)

# ================= 落地：接着留用的脚步做，两只脚几乎一起到，水溅得更高 =================
def land(rng, tier=0, lean='water', parts=None):
    """从跳起来的高处落下来。0 秒往后 12 毫秒是先到的那只脚"""
    if tier == 0:                          # 裸影落地无声：只有水皮皱一下，比走路多一小撮水珠，跟着一丝气
        y = together(whisper(rng, 1, False), np.r_[np.zeros((smp(.02), 2)), whisper(rng, -1, False)]); k = smp(.16); w = unit(bp(rng.standard_normal(k), 300, 2400, 1) * np.exp(wander(rng, k, 40, .5)) * np.sin(np.pi * np.arange(k) / k) ** 2, 30); return trim(together(y, spat(w, 0, -50, 1.7) * 1.7 * G(-47)), -60)
    t = 3 if tier == 2 else 4 if tier == 3 else tier; t = tier if tier < 3 else 4; B = TIER[t]; k = [0, 3., 4., 4.5][tier]; T2 = {**B, 'n': int(B['n'] * 1.6), 'up': B['up'] * 1.15, 'out': B['out'] * 1.15, 'big': min(.6, B['big'] * 1.2), 'fall': B['fall'] + 1, 'jet': B['jet'] + 2, 'sheet': B['sheet'] + 3, 'thud': B['thud'] + k, 'tap': B['tap'] + 1.5, 'gulp': B['gulp'] + 3 if B.get('gulp', -99) > -90 else -99, 'grit': B['grit'] - (3 if lean != 'water' else 0), 'cloth': B['cloth'] + 4}
    P1, P2 = {}, {}; d = rng.uniform(.010, .026); s = rng.choice([-1, 1]); y = step(rng, t, lean, s, 'run', P1, T2, settle=True); y = together(y, np.r_[np.zeros((smp(d), 2)), step(rng, t, lean, -s, 'run', P2, {**T2, 'cloth': -99, 'flap': -99}, settle=True) * rng.uniform(.75, .95)])
    # 膝盖一沉，身上的东西跟着往下一坐
    n = len(y); z = np.zeros(n)
    if tier >= 2: put(z, unit(hide(rng, rng.uniform(.12, .18), 4)), .055 + rng.uniform(0, .02), G([0, 0, -14, -17][tier]))
    if tier == 3: put(z, unit(lp(clatter(rng, .4, [(.01, 1.), (.045, .6), (.085, .4), (.13, .25)], [235, 352, 498, 690], .080, 4e-4, 1.5), 2800, 1)), .045, G(-9)); put(z, unit(flop(rng, .24, .3), 15), .05 + rng.uniform(0, .02), G(-9))
    if tier == 1: put(z, unit(linen(rng, .1, 300, 2000, .012), 8), .05, G(-22))
    if parts is not None: parts.update(P1); parts['settle'] = z
    g = np.abs(y).max(); m = spat(z, 0, -22, 1.5)[:n] * 1.5 * (g / 2.2); return trim(together(y, m), -64)

# ================= 灼退：影子踩近阳光那道线，被烫得缩回来。只是退回来，不算碎 =================
def hiss(rng, dur=1.1, att=.012, hold=.30, fall=.42, am=.14, lo=2300, hi=13000):
    """"嗤——"：照一滴水浇在火上的真录音，是很匀的一口气，不是一粒一粒的。先稳一会儿，再越收越快"""
    n = smp(dur); u = np.arange(n) / FS; e = (1 - np.exp(-u / att)) * 10 ** (-1.5 * (np.maximum(u - hold, 0) / fall) ** 1.7); c = np.exp(-u / .25); y = unit(bp(rng.standard_normal(n), lo, hi, 2), 25) * (.75 + .25 * c) + .35 * unit(bp(rng.standard_normal(n), lo * .45, hi * .45, 1), 25) * (1.2 - .6 * c); return y * e * np.exp(wander(rng, n, 300, am) + wander(rng, n, 14, am * .8))
BURN = dict(jia=dict(sz=0, ho=.30, fa=.42, am=.14, pp=-16, m=5, rc=-8, pk=0.),          # 甲 嗤：像水滴在烧红的铁上
            yi=dict(sz=-12, ho=.12, fa=.40, am=.30, cu=0, pp=-12, m=7, rc=-7, pk=.1))       # 乙 卷：像纸边挨了火，干的，一点点卷起来
def burn(rng, kind='jia', lead=.004, parts=None, **tw):
    """0 秒是踩到光里的那一下；后头垫着他往回一缩带起来的那口空心的风"""
    K = {**BURN[kind], **tw}; D = 1.3; n = smp(D); L, z, add = _lay(rng, n, lead); jig = lambda s=.6: rng.normal(0, s); a = -6          # 光在左边
    for s, az in (('l', a - 20), ('r', a + 20)): add('siz_' + s, z(unit(hiss(rng, 1.1, .012, K['ho'] * rng.uniform(.88, 1.14), K['fa'] * rng.uniform(.9, 1.12), K['am']), 25)), K['sz'] - 3 + jig(.4), az, -2, 1.3, False)
    if 'cu' in K: add('curl', z(unit(ash(rng, .8, .13, 44, 5200, .5, .19, 1500, 6800, 1.2), 12)), K['cu'] + jig(.4), a, -2, 1.3)
    t = rng.gamma(1.3, .10, K['m']); t = t[t < .7]; add('pops', z(unit(snaps(rng, 1., t + .004, rng.lognormal(0, .6, len(t)), 2200, 8000, (.003, .009)), 4)), K['pp'] + jig(), a + 8, -4, 1.3)
    add('recoil', z(unit(hollow(rng, .8, 600 * rng.uniform(.9, 1.1), 210, .13, 6., .06, .7), 25), .030), K['rc'] + jig(), 10, -6, 1.4)
    if parts is not None: parts.update({k_: v[0] * G(v[1]) for k_, v in L.items()})
    y = punch(mix2(n, L.values()), lead, K['pk'], .010, 1.4); return trim(together(y, alley(rng, y, -16, 1., .36, 3400)), -58)
