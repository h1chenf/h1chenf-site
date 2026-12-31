"""主角碎了，刀整把掉在地上：先磕着一头，再整条拍下去。
刀当成一根两头都没人握着的扁铁条，真的让它砸一回石头：碰上、弹开、又落回来，碰着的地方不止一处，石头一挨上就把铁按哑。
声音拆三样：铁条自己颤，石头挨那一下，石板上那层水。"""
from .limbs import *
from .clang import knock
from .body import _lay
from .foes import _fin
MASS, LONG_, TIP, BUTT = 1.10, 1.28, .708, -.570          # 一公斤出头；从柄尾的环到刀尖 1.28 米；两头离刀的分量多远（米），跟 fx/shards.gd 的一样
@nb.njit(cache=True, fastmath=True)
def _fall(w, d, P, gap, y0, u0, a0, o0, X, M, I, k, hz, grav, n, fs, slip):
    """一根会弯的铁条往石头上掉。P[j, m]：第 j 处碰得着地的地方，第 m 种弯法在那儿抬多高；gap：石头那儿凹下去多少。返回每种弯法的快慢、每一处的碰地力"""
    J, K = P.shape; q = np.zeros(K); v = np.zeros(K); h = 1. / fs; y, u, a, o = y0, u0, a0, o0; V = np.zeros((n, K), np.float32); F = np.zeros((n, J), np.float32)
    for i in range(n):
        su = -grav; so = 0.; f = np.zeros(J)
        for j in range(J):
            z = y + a * X[j]; s = u + o * X[j]
            for m in range(K): z += q[m] * P[j, m]; s += v[m] * P[j, m]
            z += gap[j]
            if z < 0: f[j] = max(0., k[j] * (-z) ** 1.5 * (1. - hz * s))
            F[i, j] = f[j]; su += f[j] / M; so += f[j] * X[j] / I
        for m in range(K):
            g = 0.
            for j in range(J): g += f[j] * P[j, m]
            v[m] += h * (g - w[m] ** 2 * q[m] - 2 * d[m] * v[m]); q[m] += h * v[m]; V[i, m] = v[m]
        u += h * su; o += h * so; y += h * u; a += h * o
    return V, F
def bar(rng, th=.0062, w=.034, L=LONG_, fmax=16000., jit=.035, ring=.5, hi=.4, own=1., hf=6., knee=2600., slope=2., tilt_=0., air_=11000., tors=.55, double=1, wide=.012):
    """刀的弯法、扭法。返回（角频率，停得多快，每处抬多高的函数，往外放出多少声）。double：一头厚一头薄、中间还有血槽，每个调子旁边挨着一两个差不多的，听着是铁，不是铃"""
    f1 = 1.028 * th / L ** 2 * 5050; m = np.arange(1, 140); f = f1 * ((2 * m + 1) / 3.011) ** 2; m = m[f < fmax]; f = f[f < fmax]; g = np.arange(1, 90); t = 3150. / (2 * L) * 2 * th / w * g ** 1.02; g = g[t < fmax]; t = t[t < fmax]
    B = [(f * (1 + rng.normal(0, jit, len(f))), m, np.zeros(len(f), bool), np.ones(len(f)))] + [(t * (1 + rng.normal(0, jit * 1.6, len(t))), g, np.ones(len(t), bool), np.full(len(t), tors))]
    for _ in range(double): B += [(x[0] * (1 + rng.normal(0, wide, len(x[0]))), x[1], x[2], x[3] * rng.uniform(.4, .95, len(x[0])) * rng.choice([-1, 1], len(x[0]))) for x in B[:2]]
    F = np.concatenate([x[0] for x in B]); N = np.concatenate([x[1] for x in B]); T = np.concatenate([x[2] for x in B]); G = np.concatenate([x[3] for x in B]); s = np.where(N % 2, 1., -1.); k = (2 * N + 1) * np.pi / 2; ph = rng.uniform(-.15, .15, len(N))
    def shape(x):
        u = np.clip((x - BUTT) / L, 0, 1); b = np.cos(k * u + ph) - np.sin(k * u + ph) + np.exp(-k * u) + s * np.exp(-k * (1 - u)); c = 1.4 * np.cos(N * np.pi * u + ph); return np.where(T, c, b) * G / np.sqrt(MASS)
    d = own * (4 + 6.9 / ring * (F / 5000) ** hi * rng.lognormal(0, .25, len(F)) + hf * (F / 10000) ** 2); r = np.minimum(F / knee, 1.) ** slope * (np.maximum(F, knee) / knee) ** (tilt_ / 6.02) / (1 + (F / air_) ** 4) ** .5; return 2 * np.pi * F, d, shape, r * rng.uniform(.6, 1.2, len(F)) * np.where(T, .8, 1.)
def fall(rng, flat, v=8., dur=.5, stiff=2.4e8, soft=1., hz=.16, k=None, end=1, **b):
    """flat：一头已经贴着地，整条拍下去；不然斜着磕下来，只碰得着一头。v 是碰着地的那头多快（米每秒）。返回（铁的声，石头吃到的力）。soft 小于 1 是木头、是垫着水"""
    fs = FS * 4; n = int(dur * fs); w, d, shape, r = bar(rng, **b); I = MASS * LONG_ ** 2 / 12
    if flat:
        X = np.sort(np.r_[BUTT, TIP, rng.uniform(BUTT * .75, TIP * .8, 4)]); gap = np.r_[[abs(rng.normal(0, .0010)) + .0002 for _ in X]]; gap[0] = gap[-1] = 0.; o = -v / LONG_ * (-1 if end > 0 else 1); y, u, a = 1e-6, -v * (TIP if end < 0 else -BUTT) / LONG_, 0.; u = -v * .5; o = (v / LONG_) * (1 if end < 0 else -1) * 1.
        P = np.stack([shape(x) for x in X]); 
    else:
        X = np.r_[(TIP if end > 0 else BUTT)] * .62; gap = np.zeros(1); y, u, a, o = 1e-6, -v, 0., 0.; P = shape(TIP if end > 0 else BUTT)[None] * .62          # 斜着下来的：只有横着那一份把刀弯起来
        X = np.atleast_1d(X)
    V, F = _fall(w, d, P, gap, y, u, a, o, X, MASS, I, np.full(len(X), stiff * soft), hz, 28.6, n, fs, 0.); z = soxr.resample((V @ (r * np.sqrt(MASS))).astype(float), fs, FS, 'VHQ'); f = soxr.resample(F.sum(1).astype(float), fs, FS, 'VHQ'); return z, np.maximum(f, 0)

HZ, RING, KNEE = [.45, .35], [.48, .30], [2900., 2100.]
def hush(n, at, off): t = np.arange(n) / FS; return np.where(t < at, 1., np.exp(-np.maximum(t - at, 0) / off))
def stone(rng, F, f0=1., k=1.):
    """石板挨了这几下：每一下都"笃"，几十毫秒就停"""
    x = np.diff(F, prepend=0.); return modes(x, np.array([238., 395, 640, 1010, 1660, 2600, 3900]) * f0 * rng.uniform(.94, 1.07) * rng.uniform(.97, 1.04, 7), np.array([.036, .030, .022, .015, .010, .007, .005]) * k, [.7, 1, 1, .85, .7, .55, .35])
def d_knock(rng, ground='wet', lead=.004, parts=None):
    """一头先着地：刀尖磕在石头上，"锵"一声，短、硬，跟着抖两抖。刀没人握着，铁自己响，但不许拖成"叮——" """
    D = .62; n = smp(D); L, z, add = _lay(rng, n, lead); a = 6 * rng.choice([-1, 1]); w = ground == 'wood'
    m, F = fall(rng, False, 6.5 * rng.uniform(.92, 1.08), .24, soft=.16 if w else 1., end=rng.choice([-1, 1]), hz=HZ[0], ring=RING[0], hi=.35, knee=KNEE[0], tilt_=-.5, jit=.05, double=2, air_=9000.); m = m * hush(len(m), .16, .05)
    add('steel', z(unit(m, 6)), -3 if w else 0, a, -46, 1.7, False)
    if w: add('board', z(unit(board(rng, smp(.35), f0=205 * rng.uniform(.93, 1.08), k=.8, bright=1.5, F=F[:smp(.35)]) if len(F) >= smp(.35) else board(rng, len(F), f0=205 * rng.uniform(.93, 1.08), k=.8, bright=1.5, F=F), 8)), 0, a, -46, 1.7); add('nick', z(unit(snap(rng, (520., 930, 1500, 2400), (.020, .016, .011, .008), 4e-5), 4)), -7, a, -46, 1.7)
    else:
        add('stone', z(unit(stone(rng, F, 1.12), 6)), -3, a, -46, 1.7); add('nick', z(unit(tap(rng, 5, 6e-5, .0010, .05), 3)), -8, a, -46, 1.7)
        q = .012 + rng.gamma(1.8, .035, 6); add('chips', z(unit(chip(rng, D - lead - .1, q, rng.lognormal(-.4, .6, 6), 1300, 4200, (.002, .006), 1), 6)), -21 if ground == 'wet' else -15, -a * 4, -46, 1.8)
    add('low', z(unit(knock(rng, 150 * rng.uniform(.94, 1.07), .045, 1.6), 15)), -9, 0, -48, 1.8)
    if ground == 'wet': j, f = splash2(rng, D - lead, .002, 90, .030, 1.1, .22, .55); add('jet', z(unit(j, 20)), -15, a * 3, -46, 1.8); add('fall', z(unit(f, 30)), -22, -a * 4, -44, 1.9)
    return _fin(rng, n, L, lead, .45, .006, 1.7, -15, .30, 4200, -56, parts)
def d_flat(rng, ground='wet', lead=.004, parts=None):
    """整条拍下去："哐啷"，另一头砸实了，刀身在石头上磕几磕，一挨平就哑了；底下的水给拍得"啪"地一片"""
    D = .72; n = smp(D); L, z, add = _lay(rng, n, lead); a = 6 * rng.choice([-1, 1]); w = ground == 'wood'
    m, F = fall(rng, True, 8. * rng.uniform(.94, 1.06), .4, soft=.16 if w else 1., end=rng.choice([-1, 1]), hz=HZ[1], ring=RING[1], hi=.35, knee=KNEE[1], tilt_=-2., jit=.05, double=2, air_=8000., own=1.2); m = m * hush(len(m), .20, .05)
    add('steel', z(unit(m, 8)), -4 if w else -1, a, -48, 1.7, False)
    if w: add('board', z(unit(board(rng, len(F), f0=128 * rng.uniform(.93, 1.08), k=1.1, bright=.5, F=F), 10)), 0, a, -48, 1.7); add('nick', z(unit(snap(rng, (430., 790, 1280, 2050), (.028, .022, .015, .010), 5e-5), 4)), -6, a, -48, 1.7)
    else:
        add('stone', z(unit(stone(rng, F, .86, 1.2), 8)), -1, a, -48, 1.7)
        q = .015 + rng.gamma(1.8, .04, 8); add('chips', z(unit(chip(rng, D - lead - .1, q, rng.lognormal(-.4, .6, 8), 1100, 3800, (.002, .006), 1), 6)), -20 if ground == 'wet' else -14, -a * 4, -46, 1.8)
    add('low', z(unit(knock(rng, 92 * rng.uniform(.94, 1.07), .075, 1.9), 20)), -4, 0, -50, 1.8)
    if ground == 'wet':
        add('slap', z(unit(sheet(rng, D - lead, .0005, .0022, .026, 800, 6200), 12)), -5, -a, -48, 1.7)
        for k, az in (('l', -30), ('r', 32)): j, f = splash2(rng, D - lead, .003, 200, .040, 1.3, .30, .6); add('jet_' + k, z(unit(j, 20)), -12, az, -46, 1.8); add('fall_' + k, z(unit(f, 30)), -19, az * 1.5, -42, 1.9)
    return _fin(rng, n, L, lead, .4, .008, 1.8, -15, .32, 3400, -56, parts)

G3 = dict(wet='湿石头', dry='檐下', wood='木板')
DROP = {**{f'knock_{g}': ((lambda r, g=g, parts=None: d_knock(r, g, parts=parts)), f'26_碎开时掉的刀/磕一头_{c}', 3, 68, .008, 'clang') for g, c in G3.items()},
        **{f'flat_{g}': ((lambda r, g=g, parts=None: d_flat(r, g, parts=parts)), f'26_碎开时掉的刀/拍平_{c}', 3, 60, .008, 'clang') for g, c in G3.items()}}          # 轻重按碰地那一头每秒八米定的，慢了小、快了大，由 sound.gd 的 fell() 管
