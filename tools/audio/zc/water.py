"""水：一滴雨砸在湿石头上、砸进水洼、溅开、冒泡。每一滴都按大小和落速算。"""
from .base import *
import soxr
HI = 4                                    # 打击那一下太快，用四倍采样率算完再降下来
def fall_speed(D): return 9.65 - 10.3 * np.exp(-.6 * D)         # 直径 D 毫米的雨滴落到地上多快（米每秒，Atlas 1973）
@nb.njit(cache=True, fastmath=True)
def ringing(y, i0, f, d, sig, a, fs):
    """一个气泡：频率 f 往上滑一点，按 d 衰减"""
    n = len(y); ph = 0.; L = int(7.5 / d * fs)
    for i in range(L):
        j = i0 + i
        if j >= n: break
        t = i / fs; g = np.exp(-d * t) * (1 - np.exp(-t * f * 1.8)); ph += 2 * np.pi * f * (1 + sig * t) / fs; y[j] += a * g * np.sin(ph)
def bubble(y, t, r, a, rise=.1, fs=FS):
    """r 毫米半径的气泡（Minnaert：3.26 / r 千赫）"""
    f = 3260. / r; rm = r * 1e-3; d = .13 / rm + .0072 * rm ** -1.5
    if f < fs * .45: ringing(y, int(t * fs), f, d, rise * d, a, fs)
SLABS = [np.array(v, float) for v in ([610, 1040, 1730, 2650, 3900], [540, 930, 1490, 2380, 3500], [720, 1220, 1890, 3050, 4300], [480, 860, 1420, 2100, 3300], [660, 1150, 1640, 2860, 4100])]
def splat(rng, D, v, soft, n, fs, hard=1.):
    """水滴拍上去、摊开的那两三毫秒：头一下最重，后面跟着一串越来越轻的碎拍子。每一拍都是一正一负的小波，不是一根针"""
    y = np.zeros(n); k = (D / 2.5); m = 5 + rng.poisson(9 * k ** .8); t = np.r_[0, np.sort(rng.gamma(1.15, 3.6e-4 * k ** .8 * soft ** .5, m))] + 1.2e-4 * soft; g = np.r_[1, .62 * rng.standard_normal(m) * np.exp(-t[1:] / (7.5e-4 * k ** .7 * soft ** .4))]; w = np.r_[1, rng.uniform(.45, 1.7, m)] * 4.3e-5 * k ** .55 * soft / hard
    tt = np.arange(n) / fs
    for a, b, c in zip(t, g, w):
        i0, i1 = max(0, int((a - 5 * c) * fs)), min(n, int((a + 5 * c) * fs) + 1); u = (tt[i0:i1] - a) / c; y[i0:i1] += -b * u * np.exp(.5 - u * u / 2)
    return y
def drop(rng, D, surf='film', v=None, dur=.06, wet=1., stone=1., spark=1., hard=1.):
    """一滴。surf：film 薄水膜的石板，puddle 水洼，moss 青苔和泥缝，leaf 叶子，tile 瓦。返回 1 米处的声音，相对大小按 ρDv³ 走。"""
    v = fall_speed(D) if v is None else v; fs = FS * HI; n = int(dur * fs); soft = dict(film=1., puddle=1.5, moss=3.2, leaf=1.9, tile=.85)[surf]; A = D * v ** 3 / (2.5 * 7.4 ** 3)          # 以 2.5 毫米的雨滴为 1
    y = splat(rng, D, v, soft, n, fs, hard) * A * dict(film=1., puddle=.6, moss=.9, leaf=.8, tile=1.)[surf]; y = soxr.resample(y, fs, FS, 'VHQ'); n = len(y)
    if surf in ('film', 'tile') and stone > 0:                          # 石板自己那一下，压在泥里，几毫秒就没
        s = SLABS[rng.integers(5)] * rng.uniform(.88, 1.14) * (1.5 if surf == 'tile' else 1); y += stone * .16 * modes(y, s, (14. / s) * rng.uniform(.6, 1.2, 5) * (2.5 if surf == 'tile' else 1), rng.uniform(.4, 1, 5) * np.array([.8, 1, .9, .6, .4]))[:n]
    if surf == 'leaf':
        s = np.array([310, 520, 900]) * rng.uniform(.7, 1.5); y += .3 * modes(y, s, 8. / s, [1, .7, .4])[:n]
    # 水花：一把很小的气泡和碎珠子，挤在头几毫秒
    m = rng.poisson(dict(film=16, puddle=12, moss=3, leaf=3, tile=12)[surf] * (D / 2.5) ** 1.3 * wet); t0 = rng.gamma(1.6, .0021 * (D / 2.5) ** .5, m) + .0003
    for k in range(m):
        r = np.clip(rng.lognormal(np.log(.5), .36), .26, 1.3); bubble(y, t0[k], r, spark * .10 * A * rng.exponential(1.) * (.5 / r) ** .3 * rng.choice([-1, 1]), .05)
    if surf == 'puddle' or (surf == 'film' and rng.random() < .1 * wet):       # 水洼里兜进一个大气泡，"啵"
        r = np.clip(rng.lognormal(np.log(.55 + .28 * D), .3), .6, 4.2) * (1 if surf == 'puddle' else .6); bubble(y, .002 + rng.gamma(2, .0035), r, .5 * A ** .7 * rng.uniform(.25, 1.), rng.uniform(.04, .16))
        if rng.random() < .35: bubble(y, .006 + rng.gamma(2, .006), r * rng.uniform(.45, .8), .3 * A ** .7 * rng.uniform(.2, 1.), .1)
    return fade(y, 0, .004)
class Bank:
    """先算好一大把各不相同的雨滴，下雨时随手抓"""
    def __init__(s, rng, surf, bins, k=96, dur=.05, **kw):
        s.bins = bins; s.k = k; N = smp(dur); s.K = np.zeros((len(bins) * k, N), np.float32); s.E = np.zeros(len(bins) * k)
        for b, (a, c) in enumerate(bins):
            for j in range(k): z = drop(rng, rng.uniform(a, c), surf, dur=dur, **kw)[:N]; s.K[b * k + j, :len(z)] = z; s.E[b * k + j] = (z ** 2).sum()
@nb.njit(cache=True, fastmath=True)
def scatter(out, K, at, idx, amp, bin_):
    """把每一滴叠到它那个方位的轨道上；头尾相接，循环播没有缝"""
    n = out.shape[1]; m = K.shape[1]
    for e in range(len(at)):
        i = at[e]; k = idx[e]; a = amp[e]; b = bin_[e]
        if i + m <= n:
            for j in range(m): out[b, i + j] += a * K[k, j]
        else:
            for j in range(m): out[b, (i + j) % n] += a * K[k, j]
