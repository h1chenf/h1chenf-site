"""架刀、砍中、剪线：每样三种做法。返回立体声，打到的那一刻都在 lead 秒处。"""
from .blade import *
G = lambda d: 10 ** (d / 20)
def _mix(n, items):
    """items：[(声音, 分贝, 方位, 高低, 远近)]"""
    y = np.zeros((n, 2))
    for x, g, az, el, d in items: s = spat(x[:n], az, el, d)[:n] * d * G(g); y[:len(s)] += s
    return y
def punch(y, t0, p=1.2, tau=.008, drive=1.5):
    """头几毫秒往前顶一下，后面让开，再轻轻压圆：打击要有"尖"，不能是一块砖"""
    t = np.arange(len(y)) / FS - t0; e = 1 + p * np.exp(-np.maximum(t, 0) / tau) * (t >= -.001); y = y * e[:, None]; return sat(y / np.abs(y).max(), drive)
PARRY = dict(
    jia=dict(ring=.30, hold=.40, steep=.3, grind=.4, gt=.05, press=70., th=(.0085, .0100), dark=7500, m=4, sc=-12, sd=.045, cr=-8, ct=.009, co=.022, cn=30, bo=-1, f0=62, bd=1.2, bt=.125, tk=-7, sh=-23),
    yi=dict(ring=1.10, hold=.20, steep=.2, grind=.4, gt=.08, press=40., th=(.0062, .0075), dark=4000, m=3.5, sc=-11, sd=.09, cr=-9, ct=.005, co=.016, cn=18, bo=-5, f0=66, bd=1.1, bt=.115, tk=-8, sh=-23),
    bing=dict(ring=.55, hold=.3, steep=.5, grind=.3, gt=.05, press=120., th=(.0140, .0165), dark=4200, m=3, sc=-18, sd=.04, cr=-12, ct=.009, co=.028, cn=22, bo=1.5, f0=50, bd=1.5, bt=.165, tk=-5, sh=-25))
def parry(rng, kind='jia', lead=.004, parts=None, **tw):
    """架刀。jia 压得住：铁味一闪，马上被碎裂和闷响盖住；yi 金鸣留一口气：多响三分之一秒，粗的、发毛的；bing 闷铁：又厚又沉的一声"哐" """
    n = smp(.95); z = lambda x, t=0., g=1.: put(np.zeros(n), x, lead + t, g); jig = lambda s=1.: rng.normal(0, s); K = {**PARRY[kind], **tw}
    m, F = clash(rng, K['ring'], rng.uniform(4.6, 6.4), K['hold'], 1.6e8, K['th'], K['dark'], .85, K['grind'], K['gt'], 900., K['steep'], K['press']); m = m - .8 * lp(m, 200, 1); s = scrape(rng, .3, K['sd'] * 2.2, .03 + K['ring'] * .2, 1500, 7000); c = unit(crack(rng, .3, K['cn'], K['co'], 520, 3200, 1.6, .001), 8); c = c + .3 * unit(crack(rng, .3, 12, K['co'] * 2.2, 380, 1500, 1.3, .012), 8)
    b = boom(rng, K['f0'] * rng.uniform(.95, 1.06), K['bt'], K['bd'], .002, 2.2, .42, 1.1, .015); t = tap(rng, 10, 2.6e-4, .0035); j, r = shake(rng); a = 6 * rng.choice([-1, 1])
    L = dict(metal=(z(unit(m, 6)), K['m'] + jig(.6), a, -5, 1.6), scrape=(z(unit(s, 10), .0025), K['sc'] + jig(), a, -3, 1.6), crack=(z(unit(c, 8), K['ct']), K['cr'] + jig(), -a, -8, 1.7), boom=(z(unit(b, 25), .002), K['bo'] + jig(.5), 0, -20, 2.), knock=(z(unit(t, 5)), K['tk'], 0, -10, 1.6), spray_l=(z(j), K['sh'], -48, 0, 1.7), spray_r=(z(np.roll(j, 211) * .9), K['sh'], 44, 5, 1.7), fall_l=(z(r), K['sh'] - 3, -60, -45, 1.9), fall_r=(z(np.roll(r, 1733)), K['sh'] - 3, 57, -45, 1.9))
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()})
    y = punch(_mix(n, L.values()), lead, 1.3, .008, 1.5); return trim(together(y, alley(rng, y, -13, 1., .32, 2600)), -62)
def rip(rng, dur=.06, r0=900, r1=3200, coarse=5.5e-5, wet=.5, late=.6):
    """湿布撕开：线一根接一根地崩，越崩越快。late 越大越往后使劲"""
    n = smp(dur + .06); u = np.arange(n) / FS / dur; d = np.where(u < 1, r0 + (r1 - r0) * u ** 1.4, 0); t = swept(rng, n, d); q = t / dur; a = rng.lognormal(0, .8, len(t)) * np.sin(np.pi * np.clip(q, 0, 1) ** late) ** .8 * rng.choice([-1, 1], len(t)); g = grit(rng, t, a, coarse, dur + .06, 1.7); body = bp(g, 420, 2300, 1); w = bp(rng.standard_normal(n), 800, 5200, 1) * np.exp(wander(rng, n, 260, .9)) * np.interp(u, [0, .25, .9, 1.1, 1.35], [0, .8, 1, .2, 0]); return unit(g, 15) * .8 + unit(body, 15) * .8 + wet * unit(w, 15)
def ink(rng, dur, n=500, out=.03, rm=2.6, up=1.5, drops=40, thick=1.8, late=.05):
    """墨泼出去：稠的，气泡大、停得快；一大口先出来，墨点子隔一会儿落在石头上。返回（泼，落）"""
    m = rng.poisson(n); t = .001 + np.where(rng.random(m) < .7, rng.gamma(1.8, out / 1.8, m), rng.gamma(2.2, out * 1.6, m)); t = t[t < dur - .05]; b = unit(fizz(rng, dur, t, rng.gamma(1.6, .625, len(t)) * np.exp(-t / (out * 5)), rm, .55, .6, 11, grow=.35, short=thick, rise=(-.03, .1)), 20)
    b += .75 * unit(sheet(rng, dur, .001, .003, out * .8, 320, 3600), 20) + .5 * unit(gulp(rng, dur, .006, (7, 12), 3, 3.), 10)
    v = np.abs(rng.normal(0, up, drops)) + .7; t = late + 2 * v / 9.8 + rng.uniform(.0, .05, drops); q = t < dur - .07; t = t[q]; f = spray(rng, dur, t, rng.gamma(2., .5, len(t)) * np.exp(-t / .5), .5, .75) + .5 * fizz(rng, dur, t + .004, rng.gamma(2., .5, len(t)) * np.exp(-t / .5) * .5, 1.9, .3, grow=.2, short=1.6); return b, unit(f, 30)
SLASH = dict(
    jia=dict(sl=-3, w=1.6e-4, rp=0, rd=.085, co=5.2e-5, wet=.6, bo=-4, f0=66, bd=1.1, bt=.10, ik=-13, N=380, out=.026, rm=2.2, fl=-20, sq=-40, st=.05),
    yi=dict(sl=-3, w=2.2e-4, rp=-11, rd=.045, co=6e-5, wet=.5, bo=-3, f0=62, bd=1.2, bt=.11, ik=1, N=900, out=.034, rm=2.7, fl=-13, sq=-40, st=.05),
    bing=dict(sl=-1, w=3.0e-4, rp=-12, rd=.05, co=7.5e-5, wet=.5, bo=2, f0=50, bd=1.5, bt=.15, ik=-9, N=420, out=.028, rm=3.2, fl=-20, sq=-9, st=.055))
def slash(rng, kind='jia', heavy=0., lead=.004, parts=None, **tw):
    """砍中。jia 撕：湿布豁开一道口子；yi 泼：一大口墨；bing 闷：刀砍进厚的里头，再带出来。heavy 0 轻刀、1 重刀收尾"""
    n = smp(1.25 + .25 * heavy); z = lambda x, t=0.: put(np.zeros(n), x, lead + t); jig = lambda s=1.: rng.normal(0, s); h = heavy; K = {**SLASH[kind], **tw}
    m = smp(.1); s = np.zeros(m); put(s, unit(tap(rng, 14, K['w'], .0045, .1), 5), 0); put(s, unit(bp(rng.standard_normal(m), 220, 2400, 1) * np.exp(wander(rng, m, 330, .7)) * push(m, .0016, .010 + .006 * h), 8), 0, .8)
    r = rip(rng, K['rd'] * (1 + .7 * h) * rng.uniform(.85, 1.2), 900, rng.uniform(2600, 3800), K['co'] * rng.uniform(.85, 1.2), K['wet']); b = boom(rng, K['f0'] * (1 - .12 * h) * rng.uniform(.94, 1.07), K['bt'] * (1 + .45 * h), K['bd'], .002, 2.2, .42, 1.1, .015); D = n / FS; i1, f1 = ink(rng, D, K['N'] * (1 + .5 * h) * .5, K['out'] * (1 + .35 * h), K['rm'], 1.45 + .35 * h, int(26 + 16 * h)); i2, f2 = ink(rng, D, K['N'] * (1 + .5 * h) * .5, K['out'] * (1 + .35 * h), K['rm'] * .9, 1.5 + .35 * h, int(24 + 16 * h)); a = 8 * rng.choice([-1, 1]); q = squelch(rng, .10 * rng.uniform(.8, 1.3) * (1 + .4 * h), rng.uniform(380, 560), rng.uniform(1500, 2300))
    L = dict(slap=(z(s), K['sl'] + jig(), a, -8, 1.6), rip=(z(r, .002), K['rp'] + jig(.7), -a, -4, 1.6), boom=(z(unit(b, 25), .001), K['bo'] + 2. * h + jig(.6), 0, -20, 2.), ink_l=(z(i1, .004), K['ik'] - 3 + jig(), -24, -14, 1.7), ink_r=(z(i2, .006), K['ik'] - 3 + jig(), 27, -10, 1.7), pull=(z(q, K['st'] * (1 + .5 * h) * rng.uniform(.8, 1.3)), K['sq'] + jig(), -a, -10, 1.6), fall_l=(z(f1), K['fl'] - 1, -52, -48, 1.9), fall_r=(z(f2), K['fl'] - 1, 49, -48, 1.9))
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()})
    y = punch(_mix(n, L.values()), lead, 1.2, .009, 1.4); return trim(together(y, alley(rng, y, -14, 1., .32, 2600)), -62)
STEEL = np.array([2350., 3420, 4810, 6630, 8900, 11600])
SNIP = dict(jia=dict(D=.17, bl=-10, th=-3, cl=-3, rec=-24, soft=-12, fall=-27, rel=-19), yi=dict(th=0, soft=-4, rec=-15, fall=-24, tail=-14), bing=dict(th=0, soft=-6, rec=-13, fall=-19, strain=-11, stretch=-19, tail=-15))
def snip(rng, kind='jia', side=1, parts=None, **tw):
    """剪线，贴着耳朵。jia 剪子合上：两片刃擦过去，线断，刃尖轻轻一碰；yi 线断：没有铁，只有棉线绷断那一小下；bing 绷着的线：先吱吱地绷，断开，线头软下去"""
    K = {**SNIP[kind], **tw}; dur = .85; n = smp(dur); P = {}; y = np.zeros((n, 2)); blank = lambda: np.zeros(n); t0 = dict(jia=.03 + K.get('D', 0), yi=.02, bing=.34)[kind]
    def near(k, x, t, az, d=.16, el=4):
        nonlocal y; s = spat(put(blank(), x, t), side * az, el, d)[:n] * d * G(K[k]); P[k] = s; y = y + s
    def threads(m, w, sp, g0=.3):          # 一股棉线几十根纤维，挨个断，最后一根最响
        t = np.sort(rng.beta(2.2, 1.3, m)) * w; a = (g0 + (1 - g0) * (t / w) ** 1.5) * rng.lognormal(0, .5, m) * rng.choice([-1, 1], m); return grit(rng, t + .001, a, sp, .06, 1.7)
    def slide(D, lo, hi, w, up=True):      # 刃贴着刃滑：细齿一格一格，越合越快越亮
        m = smp(D); u = np.arange(m) / m; e = u if up else 1 - .8 * u; t = swept(rng, m, lo + hi * e ** 1.5); q = np.interp(t / D, u, e); a = rng.gamma(1.4, .7, len(t)) * (.10 + .90 * q ** 2.) * rng.choice([-1, 1], len(t)); g = grit(rng, t, a, w, D + .02, 1.4); return unit(modes(g, STEEL * rng.uniform(.96, 1.04), .010, [.35, .8, 1, .9, .6, .4]), 10) + 1.8 * unit(hp(g, 2600, 1), 10)
    if kind == 'jia':
        near('bl', slide(K['D'], 900, 4200, 3.2e-5), t0 - K['D'], 74); near('th', unit(threads(30, .008, 5.5e-5), 4), t0 - .009, 78)
        c = unit(modes(tap(rng, 3, 9e-5, .0012, .06), STEEL * rng.uniform(.94, 1.02) * .92, np.array([.022, .024, .022, .017, .012, .008]), [.35, .8, 1, .8, .5, .3]), 4) + .7 * unit(bp(tap(rng, 6, 1.5e-4, .002, .06), 900, 9000, 1), 4); near('cl', c, t0 + .001, 72); near('rel', slide(.05, 500, 2600, 3.0e-5, False), t0 + rng.uniform(.10, .15), 70)          # 松手，刃又退开一丝
    else: near('th', unit(threads(46 if kind == 'yi' else 60, .0070 if kind == 'yi' else .012, 7.0e-5), 4), t0, 80, .15)
    near('soft', unit(tap(rng, 6, 3.2e-4, .0022, .06), 4), t0 + .004, 80, .15)
    if kind == 'bing':                     # 断之前绷得一根一根地响
        t = np.sort(.03 + (t0 - .035) * rng.power(2.2, 11)); g = grit(rng, t, rng.uniform(.3, 1., 11) * (t / t0) ** 1.2, 6.5e-5, dur, 1.5); near('strain', unit(modes(g, np.array([1450., 2300, 3700, 5600]) * rng.uniform(.95, 1.05), .005, [.6, .8, .8, .6])[:n] + .6 * g[:n], 3), 0, 76)
        near('stretch', unit(rub(rng, .30, 1500, 8000, lambda u: u ** 2.4, 120, .7), 20), t0 - .30, 76)
    if 'tail' in K: near('tail', unit(threads(7, .02, 6e-5, .8), 3), t0 + rng.uniform(.028, .045), 70, .17)          # 线头弹回来，扫到一下布
    k = smp(.10); w = bp(rng.standard_normal(k), 140, 900, 1) * push(k, .002, .011); near('rec', unit(w, 8), t0 + .006, 84, .15)          # 绷着的劲一下松了，只有一点闷，没有音高
    near('fall', unit(rub(rng, .26, 1900, 9000, lambda u: np.exp(-u * 4.5) * np.minimum(u * 25, 1), 130, .7), 20), t0 + .02, 60, .22, -30)
    if parts is not None: parts.update(P)
    return trim(y, -58)
