"""砍中，第二轮：五条跟上一轮（撕、泼、闷）都不一样的路。打到的那一刻在 lead 秒处。heavy 0 轻刀、1 重刀收尾。"""
from .clang import *
from .blade import _slide
def shear(rng, dur=.045, d0=9000, d1=3200, w0=2.2e-5, w1=4.6e-5, last=1.2, floor=.55):
    """快刀划开一层紧绷的东西：纤维一根根断得极快，先尖后沉，走到头"嚓"地一下全开"""
    n = smp(dur + .05); u = np.arange(n) / FS / dur; t = swept(rng, n, np.where(u < 1, d0 + (d1 - d0) * u, 0)); q = t / dur; a = rng.lognormal(0, .7, len(t)) * (floor + (1 - floor) * np.exp(-q / .10) + last * np.exp(-((q - .93) / .07) ** 2)) * rng.choice([-1, 1], len(t)); y = np.zeros(n)
    for lo, hi, w in ((0, .33, w0), (.33, .66, (w0 * w1) ** .5), (.66, 1.01, w1)): k = (q >= lo) & (q < hi); y += grit(rng, t[k], a[k], w, dur + .05, 1.5)[:n]
    return y
def silk(rng, dur=.05, f0=7000., f1=2100., q=.9, rough=.55):
    """刀面带起来的那一声"唰"，由高往低滑"""
    n = smp(dur * 1.9); u = np.arange(n) / FS / dur; f = f0 * (f1 / f0) ** np.clip(u, 0, 1.2); e = np.minimum(u / .02, 1) * np.exp(-np.maximum(u - .25, 0) / .42); return _slide(rng.standard_normal(n) * np.exp(wander(rng, n, 420, rough)), f, q, FS) * e
def chip(rng, dur, t, a, lo=1300, hi=4600, ring=(.0025, .0085), hops=3, back=.52):
    """碎片落在石头上，弹几下"""
    y = np.zeros(smp(dur))
    for t0, a0 in zip(t, a):
        f = np.exp(rng.uniform(np.log(lo), np.log(hi))) * np.array([1., 1.62, 2.41]) * rng.uniform(.94, 1.06, 3); T = rng.uniform(*ring) * np.array([1., .7, .5]); gap = rng.uniform(.035, .10); c = rng.uniform(2.6e-5, 5.5e-5); s = a0; q = t0
        for _ in range(1 + rng.integers(0, hops + 1)):
            if q > dur - .05: break
            m = smp(.03); k = np.arange(m) / FS - 3e-4; x = -k / c * np.exp(.5 - (k / c) ** 2 / 2); put(y, .55 * x + modes(x, f * rng.uniform(.86, 1.16, 3), T, rng.uniform(.4, 1., 3)) * .7, q, s * rng.choice([-1, 1])); q += gap; gap *= back * rng.uniform(.85, 1.15); s *= rng.uniform(.4, .65)
    return y
def snap(rng, f=(640., 1190., 1830., 2700.), T=(.034, .026, .018, .011), w=2.6e-5, m=4, spread=.0011):
    """空心的干东西断了，"喀"：先是极尖的一下，里头的空腔跟着响一小截"""
    x = tap(rng, m, w, spread, .08); f = np.array(f) * rng.uniform(.92, 1.09) * rng.uniform(.97, 1.03, 4); return .75 * unit(x, 2) + 1.2 * unit(modes(x, f, np.array(T) * rng.uniform(.8, 1.25), [1, .85, .6, .4]), 3)
def jet(rng, dur=.42, t60=.34, f0=6800., f1=2600., sput=38., q=.8):
    """憋着的墨从口子里滋出来：一股气夹着水，断断续续，劲儿越来越小"""
    n = smp(dur); u = np.arange(n) / FS; f = f1 + (f0 - f1) * np.exp(-u / (t60 * .35)); am = np.exp(wander(rng, n, sput, .85) + wander(rng, n, 300, .6)); y = _slide(rng.standard_normal(n), f, q, FS) * am * (1 - np.exp(-u / .003)) * 10 ** (-3 * u / t60); return y
CUTS = dict(
    # 丁 利：快刀划过去，"唰嚓"，几乎没有闷响，刀身留一丝铁
    ding=dict(sd=.060, floor=.22, last=.70, sg=0, si=-4, ti=-3, bk=150, bt=.040, bo=-11, ch=-11, st=-17, ik=-19, N=260, rm=1.7, fl=-23, dr=14, pk=0.56, tau=.006, dv=2.52),
    # 戊 碎壳：外头那层干壳裂了，碎片掉一地
    wu=dict(cr=1, cn=64, co=.015, lo=1300, hi=6200, ta=-1, bk=100, bt=.060, bo=-9, ch=-10, sh=-9, sn=20, ik=-17, N=260, rm=2.0, fl=-25, dr=12, pk=0.59, tau=.006, dv=2.52),
    # 己 断竹：里头有根骨头，"喀嚓"地断开
    ji=dict(sn2=5, rp=-9, sp=-4, bk=105, bt=.055, bo=-10, ch=-12, ik=-15, N=300, rm=2.1, fl=-23, dr=16, pk=0.56, tau=.006, dv=2.52),
    # 庚 喷：一刀捅破，顿一下，墨憋着劲滋出来，再淅淅沥沥落地
    geng=dict(po=-3, sl=-1, je=-3, jt=.32, jd=.045, bk=150, bt=.045, bo=-8, ch=-7, ik=-9, N=620, rm=1.9, fl=-12, dr=54, pk=0.52, tau=.006, dv=2.52),
    # 辛 铮：刀咬进去，刀身自己"铮"地颤一下，铁声比架刀薄、比架刀短
    xin=dict(sd=.022, sg=-6, si=-13, ti=-7, zh=2, zr=.40, bk=122, bt=.070, bo=-3, ch=-3, st=-40, ik=-17, N=280, rm=1.9, fl=-23, dr=14, pk=0.52, tau=.006, dv=2.52),
    # 壬 劈（没拿出去）：像斧子剁进湿木头，"咄"，再拔出来
    ren=dict(th=1, cr=-3, cn=34, co=.009, lo=700, hi=4200, ta=-2, bk=92, bt=.075, bo=-8, ch=-6, pu=-13, ik=-16, N=300, rm=2.4, fl=-24, dr=14, pk=0.56, tau=.007, dv=2.62))
def cut(rng, kind='ding', heavy=0., lead=.004, parts=None, **tw):
    K = {**CUTS[kind], **tw}; h = heavy; D = 1.25 + .3 * h; n = smp(D); z = lambda x, t=0., g=1.: put(np.zeros(n), x, lead + t, g); jig = lambda s=.8: rng.normal(0, s); a = 6 * rng.choice([-1, 1]); L = {}; big = 1 + .45 * h
    def add(k, x, db_, az=0., el=-6, d=1.6, pin=False): L[k] = (x, db_, az, el, d, pin)
    # 身子接住的那一下：低的一小截，中的一团
    k = knock(rng, K['bk'] * (1 - .14 * h) * rng.uniform(.93, 1.08), K['bt'] * (1 + .55 * h), 1.9); add('body', z(unit(k, 20), .0005), K['bo'] + 2.5 * h + jig(.5), 0, -18, 1.9, True)
    m = smp(.14); c = bp(rng.standard_normal(m), 260, 1300, 1) * np.exp(wander(rng, m, 340, .6)) * push(m, .0009, .0075 * (1 + .6 * h)); add('chunk', z(unit(c, 5)), K['ch'] + 1.2 * h + jig(), a, -8, 1.6, True)
    if 'sg' in K:
        sd = K['sd'] * (1 + .45 * h) * rng.uniform(.88, 1.15); add('shear', z(unit(shear(rng, sd, floor=K.get('floor', .55), last=K.get('last', 1.2)), 8)), K['sg'] + jig(.5), a); add('silk', z(unit(silk(rng, sd * 1.1), 8)), K['si'] + jig(), -a * 2); add('tick', z(unit(tap(rng, 4, 5.5e-5, .0011, .05), 2)), K['ti'], a); add('tick2', z(unit(tap(rng, 3, 8e-5, .0014, .05), 2), sd * .93), K['ti'] - 2 + jig(), -a)
        s, _ = ringing_steel(rng, dict(ring=.22, tilt_=2., knee=3800), dict(L=.5, th=.004, ring=.03), 4., dur=.45); add('steel', z(unit(s, 6), .001), K['st'] + jig(), a)
    if 'zh' in K: s, _ = ringing_steel(rng, dict(L=.82 * rng.uniform(.98, 1.02), th=.0056, ring=K['zr'] * (1 + .35 * h), tilt_=3., knee=3300, hi=.45, at=rng.uniform(.5, .7)), dict(L=.12, th=.010, ring=.012, knee=6000), 4.5, stiff=6e8, dur=.8); add('blade', z(unit(s, 6), .0005), K['zh'] + jig(.5), a * .4, -4)
    if 'cr' in K: add('crack', z(unit(crack(rng, .3, int(K['cn'] * big), K['co'] * (1 + .5 * h), K['lo'], K['hi'], 1.4, .0006), 6)), K['cr'] + jig(.5), a); add('tap', z(unit(tap(rng, 6, 5.5e-5, .0018, .06), 2)), K['ta'], -a)
    if 'sh' in K:
        for sd_, az in (('l', -38), ('r', 36)): q = int(K['sn'] * big * .5); t = .09 + rng.gamma(2.6, .062 * (1 + .25 * h), q); add('shard_' + sd_, z(unit(chip(rng, D, t[t < D - .1], rng.lognormal(-.3, .6, (t < D - .1).sum())), 6)), K['sh'] + jig(), az, -46, 1.8, True)
    if 'sn2' in K:
        s = np.zeros(smp(.2)); put(s, unit(snap(rng), 3), 0.); put(s, unit(snap(rng, (820., 1420, 2150, 3100)), 3), rng.uniform(.022, .034), rng.uniform(.6, .9))
        put(s, unit(snap(rng, (520., 1010, 1660, 2500)), 3), rng.uniform(.052, .074), rng.uniform(.4, .65) + .25 * h)
        add('snap', z(s), K['sn2'] + jig(.5), a); u = np.arange(smp(.12)) / FS; t = swept(rng, len(u), 2600 * np.exp(-u / .028)); add('splinter', z(unit(grit(rng, t, rng.pareto(1.8, len(t)).clip(0, 6) * rng.choice([-1, 1], len(t)), 2.9e-5, .12, 1.6), 6), .002), K['sp'] + jig(), -a); add('rip', z(unit(rip(rng, .03 * big, 1800, 5200, 4.2e-5, .35), 6), .001), K['rp'] + jig(), a)
    if 'je' in K:
        p = smp(.09); b = bp(rng.standard_normal(p), 240, 1900, 1) * push(p, .0007, .0055); add('pop', z(unit(b, 4), K['jd'] * .85), K['po'] + jig(.5), a, -8, 1.6, True); add('slit', z(unit(shear(rng, .016 * (1 + .4 * h), 9000, 5000, 2.4e-5, 4.2e-5, .3), 6)), K['sl'] + jig(.5), a); J = jet(rng, .5 + .25 * h, K['jt'] * (1 + .5 * h) * rng.uniform(.85, 1.2)); add('jet', z(unit(J, 12), K['jd'] * (1 + .2 * h)), K['je'] + jig(.6), -a * 2, -2)
    if 'th' in K: x = push(smp(.09), .0006, .0016); f = np.array([262., 418, 655, 1040, 1680, 2600]) * rng.uniform(.93, 1.07) * rng.uniform(.98, 1.02, 6) * (1 - .1 * h); add('thock', z(unit(modes(np.diff(x, prepend=0.), f, np.array([.050, .042, .032, .021, .013, .008]) * (1 + .3 * h), [.7, .9, 1, .9, .7, .5]), 6)), K['th'] + jig(.4), a, -8, 1.6, True)
    if 'pu' in K: add('pull', z(unit(squelch(rng, .10 * rng.uniform(.8, 1.25) * (1 + .35 * h), rng.uniform(360, 520), rng.uniform(1500, 2400)), 8), rng.uniform(.085, .125) * (1 + .4 * h)), K['pu'] + jig(), -a, -8, 1.6, True)
    # 墨：每种都有，只是多少不一样
    o = .026 * (1 + .35 * h); I = [ink(rng, D, K['N'] * big * .5, o, K['rm'] * r, 1.4 + .35 * h, int(K['dr'] * big * .5), 1.5) for r in (1., .9)]
    for (i1, f1), sd_, az in zip(I, 'lr', (-26, 28)): add('ink_' + sd_, z(i1, K.get('jd', .004)), K['ik'] - 3 + 1.5 * h + jig(), az, -14, 1.7, True); add('fall_' + sd_, z(f1), K['fl'] - 1 + 1.5 * h, az * 1.9, -48, 1.9, True)
    if parts is not None: parts.update({k_: v[0] * G(v[1]) for k_, v in L.items()})
    y = punch(mix2(n, L.values()), lead, K['pk'], K['tau'], K['dv']); return trim(together(y, alley(rng, y, -15, 1., .32, 4200)), -60)
