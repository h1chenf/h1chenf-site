"""脚步：同一个步子，五档身子。0 裸影 1 缝腕 2 裹躯 3 披衣 4 完人壳。三种偏向：water 踏水，stone 踩实，shell 壳响。"""
from .solid import *
_B = {}
def wetbank():
    if not _B:
        r = np.random.default_rng(77); B = ((.7, 1.2), (1.2, 1.9), (1.9, 2.8), (2.8, 4.))
        _B['film'] = Bank(r, 'film', B, 70, .045, hard=1.1); _B['puddle'] = Bank(r, 'puddle', B, 70, .06)
        for b in _B.values(): b.K /= np.sqrt(b.E)[:, None] + 1e-9                    # 每颗先归一，轻重由踩的力气决定
    return _B
def spray(rng, dur, t, a, big=.3, wet=.5):
    """一把水珠：t 各自什么时候响，a 各自多响；big 越大珠子越大越闷，wet 越大越多气泡"""
    B = wetbank(); out = np.zeros((1, smp(dur + .1)), np.float32); m = len(t)
    if not m: return out[0][:smp(dur)].astype(float)
    b = np.minimum(rng.geometric(1 - np.clip(big, .02, .9), m) - 1, 3); w = rng.random(m) < wet
    for nm, q in (('film', ~w), ('puddle', w)): k = B[nm]; scatter(out, k.K, (np.asarray(t)[q] * FS).astype(np.int64), b[q] * 70 + rng.integers(0, 70, q.sum()), np.asarray(a, np.float32)[q], np.zeros(q.sum(), np.int64))
    return out[0][:smp(dur)].astype(float)
def tap(rng, m, w, spread, dur=.12):
    """鞋底落地的那一声"嗒"：几毫秒里的一小串碎拍子，头一下最重。w 越大越闷（脚软），越小越脆（钉子、铁）"""
    t = np.r_[0, np.sort(rng.gamma(1.1, spread / 1.1, m))] + .0015; a = np.r_[1., .75 * rng.standard_normal(m) * np.exp(-t[1:] / (spread * 1.8))]; return grit(rng, t, a, w, dur, 1.55)
def splash(rng, dur, t0, n, out, up, big=.3, wet=.5):
    """踩进水里。jet：从鞋底往外挤的那一圈，几十到一百多毫秒；fall：甩起来的水珠，隔一会儿噼里啪啦落回来"""
    m = rng.poisson(n); t = t0 + np.where(rng.random(m) < .7, rng.gamma(2., out / 2., m), rng.gamma(2.2, out * 1.1, m)); q = t < dur - .06; t = t[q]; jet = spray(rng, dur, t, rng.exponential(1., len(t)) ** 1.15 * np.exp(-(t - t0) / (out * 3.2)), big, wet)
    m = rng.poisson(n * .45); v = np.abs(rng.normal(0, up, m)) + .3; t = t0 + out * rng.random(m) + 2 * v / 9.8; q = t < dur - .06; fall = spray(rng, dur, t[q], (rng.exponential(1., m) * (v / up) ** .5)[q], big * .9, min(1, wet * 1.2)); return jet, fall
def sheet(rng, dur, t0, up, down, lo=900, hi=6500, rough=.85):
    """一层水被推开，"哗"一下：噪声，但里头一粒一粒的"""
    n = smp(dur); t = np.arange(n) / FS - t0; e = np.where(t < 0, 0, (1 - np.exp(-np.maximum(t, 0) / up)) * np.exp(-np.maximum(t, 0) / down)); y = 0
    for a, b, r in ((lo, lo * 2.1, 170), (lo * 2.1, lo * 4.2, 300), (lo * 4.2, hi, 520)): y = y + bp(rng.standard_normal(n), a, b, 1) * np.exp(wander(rng, n, r, rough) + wander(rng, n, r * .12, rough * .6)) * (a / lo) ** -.3
    return y * e
def gulp(rng, dur, t0, r=(5, 9), n=3, soft=2.2):
    """鞋底把水兜住又压破：低低的"咕"一下"""
    y = np.zeros(smp(dur))
    for k in range(n): q = rng.uniform(*r) * (1 if k == 0 else rng.uniform(.4, .8)); d = (6.9 / .06) * soft ** .5 * rng.uniform(.8, 1.3); ringing(y, smp(t0 + k * rng.uniform(.012, .034)), 3260. / q, d, rng.uniform(.03, .12) * d, (1. if k == 0 else .5) * rng.uniform(.6, 1.), FS)
    return y
# ---- 每一档身子：各样声音摆多高（分贝，每样都先归一；以完人壳脚跟那一下为 0），-99 是没有 ----
TIER = [
 dict(thud=-99, tr=.016, td=.030, low=-9., bright=-9., tap=-99, w=6e-4, sp=.004, grit=-99, sheet=-39, slo=1700, shi=9500, sup=.030, rough=.35, jet=-43, fall=-46, gulp=-99, n=90, out=.060, rm=.75, up=.45, big=.05, cloth=-99, air=-45),
 dict(thud=-25, tr=.0075, td=.012, low=-8., bright=-7., tap=-26, w=7.0e-4, sp=.0045, grit=-46, sheet=-35, jet=-27, fall=-37, gulp=-99, n=90, out=.035, rm=1.15, up=.6, big=.1, cloth=-33, brass=-40),
 dict(thud=-16, tr=.0034, td=.007, low=-9., bright=-3., tap=-12, w=3.6e-4, sp=.0032, grit=-30, sheet=-27, jet=-19, fall=-29, gulp=-31, n=240, out=.05, rm=1.4, up=.8, big=.2, cloth=-32, creak=-25),
 dict(thud=-9, tr=.0028, td=.006, low=-7., bright=-2., tap=-6.5, w=3.0e-4, sp=.0030, grit=-25, sheet=-19, jet=-11, fall=-22, gulp=-18, n=800, out=.075, rm=1.75, up=1.2, big=.3, cloth=-21, flap=-17, creak=-29, knock=-20),
 dict(thud=0, tr=.0026, td=.007, low=-2.5, bright=-1.5, tap=0, w=2.4e-4, sp=.0028, grit=-19, sheet=-12, jet=-4, fall=-15, gulp=-7, n=1500, out=.10, rm=2.15, up=1.55, big=.4, cloth=-23, creak=-24, iron=-10, chain=-21)]
LEAN = dict(water=dict(sheet=3, jet=4, fall=4, gulp=4, thud=0, tap=-3, grit=-7, iron=-4, cloth=-3, flap=-3, creak=-4, brass=-3, knock=-5, chain=-4, air=0),
            stone=dict(thud=0, tap=1, grit=4, sheet=-20, jet=-22, fall=-21, gulp=-20, iron=-3, cloth=-3, creak=-1, flap=-3, brass=0, knock=0, chain=-3, air=0),
            shell=dict(thud=-1., tap=-.5, grit=0, sheet=-18, jet=-18, fall=-17, gulp=-16, iron=4, cloth=6, creak=7, flap=5, brass=3, knock=5, chain=5, air=0))
def whisper(rng, side=1, run=False):
    """裸影：没有分量，踩不响地。只有石板上那层水皱了一下：一小撮水珠，底下一丝丝"沙" """
    dur = .72; n = smp(dur); y = np.zeros((n, 2)); lead = .012; k = .7 if run else 1.; m = rng.poisson(34) + 4; t = lead + rng.gamma(1.6, .075 * k, m); t = t[t < .6]; a = rng.gamma(2.2, .45, len(t)) * np.exp(-t / .25); c = rng.integers(0, 3, len(t)); K = [spray(rng, dur, t[c == i], a[c == i], .05, .95) for i in range(3)]; r = np.sqrt(np.convolve(sum(K) ** 2, np.ones(1440) / 1440, 'same').max() + 1e-20)
    for v, az in zip(K, (-28, 0, 28)): s = spat(v / r, az + 9 * side, -52, 1.75)[:n] * 1.75; y[:len(s)] += s
    z = sheet(rng, dur, lead, .07 * k, .10 * k, 1800, 9000, .3) + .8 * sheet(rng, dur, lead + .09 * k, .07 * k, .10 * k, 1800, 9000, .3); s = spat(unit(z, 40), 9 * side, -52, 1.75)[:n] * 1.75 * .4; y[:len(s)] += s; y = y * 10 ** (-38 / 20); return trim(together(y, alley(rng, y, -13.5, 1., .34, 3000)), -60)
def step(rng, tier, lean='water', side=1, gait='walk', parts=None, T=None, settle=False):
    """踩一步。side：右脚 1、左脚 -1。返回立体声，0 秒往后 12 毫秒是脚跟沾地。T 换掉这一档的配方，settle 是落地：脚不再抬起来"""
    if tier == 0: return whisper(rng, side, gait == 'run')
    T = TIER[tier] if T is None else T; L = LEAN[lean]; run = gait == 'run'; dur = 1.15; n = smp(dur); G = lambda k: 10 ** ((T.get(k, -99) + L.get(k, 0)) / 20) if T.get(k, -99) > -90 else 0.; f = 1.25 if run else 1.; u = np.arange(n) / FS
    roll = (.042 if run else .085) * rng.uniform(.88, 1.14) * (1 + .07 * tier); lead = .012; toe = lead + roll; y = np.zeros((n, 2)); P = {}; az = 9 * side; jig = lambda: 10 ** (rng.normal(0, .9) / 20); hv, bl = (1., .6) if not run else (.75, 1.)
    def add(k, x, az=0., el=-52, d=1.75, g=1.):
        s = spat(x[:n], az, el, d)[:n] * g * d; P[k] = P.get(k, 0) + s; y[:len(s)] += s
    if G('thud'):                      # 脚跟，然后脚掌
        z = np.zeros(n); put(z, thud(rng, T['tr'] * rng.uniform(.85, 1.2), T['td'], T['low'], T['bright']), lead, hv); put(z, thud(rng, T['tr'] * 1.8, T['td'] * 1.2, T['low'], T['bright'] - 2, size=1.12), toe, bl * rng.uniform(.6, .95)); add('thud', unit(z), az, g=G('thud') * f * jig())
    if G('tap'):
        z = np.zeros(n); put(z, tap(rng, 7 + 2 * tier, T['w'], T['sp']), lead, hv)
        for k in range(3): put(z, tap(rng, 6, T['w'] * 1.45, T['sp'] * 1.5), toe + rng.uniform(-.006, .012) * k, bl * rng.uniform(.3, .75))
        add('tap', unit(z, 4), az, g=G('tap') * f * jig())
    if G('grit'):                      # 从脚跟碾到脚掌
        d = np.exp(-.5 * ((u - lead - roll * .5) / (roll * .42)) ** 2) * 2600 + 3800 * push(n, .002, .006, lead) * hv + 2600 * push(n, .004, .012, toe) * bl; t = swept(rng, n, d * (.25 + .16 * tier)); a = rng.exponential(1., len(t)) ** 1.4 * rng.choice([-1, 1], len(t)); add('grit', unit(grit(rng, t, a, 8e-5 if tier < 4 else 6e-5, dur)), az, g=G('grit') * jig())
    N = T['n'] * (1.2 if run else 1.) * (1. if lean == 'water' else .5); O = T['out'] * (1. if lean == 'water' or not tier else .7)
    if G('sheet'): a, b, c = T.get('slo', 700), T.get('shi', 5000), T.get('sup', .010); q = T.get('rough', .85); z = sheet(rng, dur, lead + .002, c, O, a, b, q) * hv + sheet(rng, dur, toe, c * 1.4, O * 1.15, a, b, q) * bl * 1.2; add('sheet', unit(z, 30), az, g=G('sheet') * f * jig())
    if G('jet'):                       # 水被挤开、兜住、冒泡。左中右各一团，越重铺得越开
        J = []
        for s in (-1, 0, 1):
            t = []
            for t0, sh in ((lead, .42 * hv), (toe - .006, .85 * bl)): m = rng.poisson(N * sh / 3); t.append(t0 + np.where(rng.random(m) < .65, rng.gamma(2., O / 2, m), rng.gamma(2.5, O * 1.4, m)))
            t = np.concatenate(t); t = t[t < dur - .06]; J.append(fizz(rng, dur, t, rng.gamma(1.6, .625, len(t)) * np.exp(-(t - lead) / (O * 5)), T['rm'], .5, grow=.2))
        k = G('jet') * f * jig() / np.sqrt(np.convolve(sum(J) ** 2, np.ones(1440) / 1440, 'same').max() + 1e-20)
        for s, v in zip((-1, 0, 1), J): add('jet', v * k, az + s * rng.uniform(14 + 4 * tier, 26 + 6 * tier))
        m = rng.poisson(N * .22) + 2; v = np.abs(rng.normal(0, T['up'] * f, m)) + .35; t = lead + roll * rng.random(m) + O * rng.random(m) + 2 * v / 9.8; q = t < dur - .06; t, v = t[q], v[q]; w = rng.gamma(3., .33, len(t)) * (v / T['up']) ** .4; c = rng.integers(0, 4, len(t)); F = [spray(rng, dur, t[c == i], w[c == i], T['big'], .86) for i in range(4)]; k = G('fall') * f * jig() / np.sqrt(np.convolve(sum(F) ** 2, np.ones(2400) / 2400, 'same').max() + 1e-20)
        for v, a0 in zip(F, (-75, -35, 30, 70)): add('fall', v * k, az + a0 + rng.uniform(-12, 12), -47, 1.9)
        lift = lead + (.30 if run else .455) + rng.uniform(-.02, .02); m = rng.poisson(N * .06) + (tier > 0); t = lift + rng.gamma(1.5, .04, m); t = t[t < dur - .06]
        if len(t) and not settle: add('lift', unit(fizz(rng, dur, t, rng.gamma(1.5, .6, len(t)), T['rm'] * .8, .4, grow=.2) + .5 * spray(rng, dur, t + .02, rng.gamma(1.5, .6, len(t)), T['big'], .6), 30), az + side * 12, g=G('jet') * .16)          # 抬脚带起来的几滴
    if G('gulp'): add('gulp', unit(gulp(rng, dur, lead + roll * rng.uniform(.8, 1.2), (3.0 + .8 * tier, 4.6 + 1.4 * tier), 2 + tier // 2)), az, g=G('gulp') * jig())
    # 身上的壳
    if G('air'): m = smp(.30); z = np.zeros(n); put(z, bp(rng.standard_normal(m), 800, 5200, 1) * np.exp(wander(rng, m, 45, .5)) * np.sin(np.pi * np.arange(m) / m) ** 2, 0, 1); add('air', unit(z, 40), az, g=G('air'))          # 影子没有分量，只有贴地带过去的一丝气
    if G('cloth'): z = np.zeros(n); put(z, cloth(rng, .36 if not run else .25, [0, .1, .2, 1., .6][tier], rng.uniform(.3, .45)), 0 if tier < 3 else .015); add('cloth', unit(z, 30), -az, -12, 1.4, g=G('cloth') * jig())
    if G('flap'):                      # 湿透的长衣下摆甩过来，打在腿上
        z = np.zeros(n); t = lead + roll * .5 + rng.uniform(.0, .05); m = smp(.22); w = rng.standard_normal(m) * np.exp(wander(rng, m, 160, .6)); put(z, (bp(w, 110, 700, 1) + .4 * bp(w, 700, 3000, 1)) * push(m, .016, .028), t)
        if rng.random() < .6: put(z, (bp(w[::-1], 140, 900, 1) + .35 * bp(w[::-1], 900, 3600, 1)) * push(m, .012, .02), t + rng.uniform(.07, .13), rng.uniform(.3, .7))
        add('flap', unit(z, 20), -az * 1.5, -30, 1.6, g=G('flap') * jig())
    if G('creak') and rng.random() < (.85 if tier == 2 else .6): z = np.zeros(n); put(z, hide(rng, rng.uniform(.10, .18), 4 if tier == 2 else 3), lead + rng.uniform(.02, .12)); add('creak', unit(z), -az, -10, 1.4, g=G('creak') * jig())
    if G('brass') and rng.random() < .7: z = clatter(rng, dur, [(lead + rng.uniform(.01, .05), 1.), (lead + rng.uniform(.07, .16), .4)], [1850], .030, 1.5e-4, 1.2); add('brass', lp(unit(z), 6500, 1), 22, -8, 1.3, g=G('brass') * jig())
    if G('knock'): z = np.zeros(n); x = push(smp(.05), .0011, .002); put(z, modes(np.diff(x, prepend=0.), np.array([330, 560, 890, 1430]) * rng.uniform(.92, 1.1), np.array([.028, .022, .016, .010]), [1, .8, .5, .3]), lead + rng.uniform(.012, .03)); add('knock', unit(z), az, -45, 1.6, g=G('knock') * jig())
    if G('iron'):
        h = [(lead + .006, 1.), (lead + rng.uniform(.022, .035), .6), (lead + rng.uniform(.045, .065), .4), (toe + .008, .75), (toe + rng.uniform(.03, .05), .4), (toe + rng.uniform(.07, .12), .22)]; z = clatter(rng, dur, h, [235, 352, 498, 690], .085, 4.2e-4, 1.5); add('iron', unit(lp(lp(z, 2600, 1), 5000, 1)), -az * .5, -14, 1.35, g=G('iron') * jig())
    if G('chain'): t = np.sort(lead + .01 + rng.gamma(2., .045, 16)); z = clatter(rng, dur, [(q, a) for q, a in zip(t, rng.uniform(.2, 1., 16))], [1250, 1730, 2300], .020, 2.0e-4, 1.6); add('chain', unit(lp(z, 4200, 1)), az * 2, -8, 1.3, g=G('chain') * jig())
    if parts is not None: parts.update(P)
    if lean != 'water' and tier > 1:       # 尖头压圆一点：低的和高的分开压，低的压得多，垫出来的那点毛边让小喇叭也听得见分量
        p = np.abs(y).max(); lo = lp(y, 260, 1); hi = y - lo; y = sat(lo / np.abs(lo).max(), 2.6) * np.abs(lo).max() + sat(hi / np.abs(hi).max(), 1.7) * np.abs(hi).max(); y *= p / np.abs(y).max()
    e = alley(rng, y, -13.5, 1., .34, 3000); y = together(y, e); return trim(y, -66)
