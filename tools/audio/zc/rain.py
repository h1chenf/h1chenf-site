"""雨：地上每一滴有自己的大小、位置和落点材料，再按方位放进两只耳朵。首尾天生相接。"""
from .water import *
BINS = ((1., 1.6), (1.6, 2.3), (2.3, 3.2), (3.2, 4.4), (4.4, 5.6)); EARH = 1.6
def sizes(rng, n, R=25., lo=1.):
    """雨滴大小：Marshall-Palmer 乘上落速。R 是每小时多少毫米的雨"""
    L = 4.1 * R ** -.21; g = np.linspace(lo, 5.6, 600); w = np.exp(-L * g) * fall_speed(g); c = np.cumsum(w); return np.interp(rng.random(n) * c[-1], c, g)
def flux(R, lo):
    L = 4.1 * R ** -.21; g = np.linspace(lo, 5.6, 600); return np.trapezoid(8000 * np.exp(-L * g) * fall_speed(g), g)          # 每平方米每秒几滴
def gust(rng, n, depth, rate=.12): return np.exp(wander(rng, n, rate, depth, True))
def ring(rng, banks, mix, secs, r0, r1, R=25., lo=1.4, gustv=None, most=26000, naz=24, puddles=None, front=None):
    """一圈地面上的雨。banks：材料 → 雨滴库；mix：材料 → 占多少；puddles：水洼在哪（方位角、远近、多大）"""
    n = smp(secs); area = np.pi * (r1 ** 2 - r0 ** 2); real = flux(R, lo) * area; rate = min(real, most); up = np.sqrt(real / rate); m = rng.poisson(rate * secs); at = rng.integers(0, n, m)
    if gustv is not None: keep = rng.random(m) < gustv[at] / gustv.max(); at = at[keep]; m = len(at); up *= np.sqrt(1.)
    D = sizes(rng, m, R, lo); r = np.sqrt(rng.random(m) * (r1 ** 2 - r0 ** 2) + r0 ** 2); az = rng.random(m) * 2 * np.pi; d = np.sqrt(r ** 2 + EARH ** 2)
    if front is not None:                                        # 站在檐下：头顶和身后有屋檐挡着，只有前头那一片在下
        q = r * np.cos(az) > front; at, D, r, az, d = at[q], D[q], r[q], az[q], d[q]; m = len(at)
    names = list(mix); w = np.array([mix[k] for k in names]); s = rng.choice(len(names), m, p=w / w.sum())
    if puddles is not None and 'puddle' in names:
        for (pa, pr, ps) in puddles: x, y = r * np.sin(az) - pr * np.sin(pa), r * np.cos(az) - pr * np.cos(pa); s[x * x + y * y < ps * ps] = names.index('puddle')
    edges = np.array([b[1] for b in BINS]); b = np.minimum(np.searchsorted(edges, D), len(BINS) - 1); out = np.zeros((naz, n), np.float32); a = np.minimum((az / (2 * np.pi) * naz).astype(int), naz - 1)
    for i, nm in enumerate(names):
        q = s == i; B = banks[nm]; dip = EARH / d[q]                         # 撞击的力是竖直的，贴着地听就弱：偶极子
        amp = up * (dip * .8 + .2 if nm != 'puddle' else dip * .35 + .65) / d[q]; scatter(out, B.K, at[q], b[q] * B.k + rng.integers(0, B.k, q.sum()), amp.astype(np.float32), a[q])
    y = np.zeros((n, 2)); el = -np.degrees(np.arctan2(EARH, (r0 + r1) / 2)); dd = np.hypot((r0 + r1) / 2, EARH); F = np.zeros((2, n // 2 + 1), complex)
    for k in range(naz):
        h = ears((k + .5) * 360 / naz, el, 3.6); X = np.fft.rfft(out[k])
        for c in (0, 1): F[c] += X * np.fft.rfft(h[c], n)
    if dd > 6: f = np.fft.rfftfreq(n, 1 / FS); F *= 10 ** (-1.1e-4 * dd * (f / 1000) ** 1.75 / 2)
    return np.fft.irfft(F, n, axis=1).T
def wash(rng, secs, spec, naz=12, el=0., wob=.12):
    """远处的一整片：各个方向各下各的，彼此不相干。spec：[(赫兹, 分贝)...]；有一点点颗粒，不是死白噪声"""
    n = smp(secs); f = np.fft.rfftfreq(n, 1 / FS); g = 10 ** (np.interp(np.log(np.maximum(f, 20)), np.log([p[0] for p in spec]), [p[1] for p in spec]) / 20); g[f < 25] = 0; F = np.zeros((2, len(f)), complex)
    for k in range(naz):
        x = rng.standard_normal(n) * np.exp(wander(rng, n, 7., .10, True) + wander(rng, n, .5, wob, True)); X = np.fft.rfft(x) * g; h = ears((k + .5) * 360 / naz, el, 3.6)
        for c in (0, 1): F[c] += X * np.fft.rfft(h[c], n)
    return np.fft.irfft(F, n, axis=1).T / np.sqrt(naz)
def eave_drop(rng, r0, D=5.2, click=1., plop=1., dur=.24):
    """檐口落下来的一大滴，砸进自己滴出来的小石窝：先是石头上"嗒"一下，紧跟着水里"咚"一声，再有几颗碎珠子落回来"""
    y = np.zeros(smp(dur)); k = rng.random() < .8                                           # 五滴里有一滴没兜住气泡，只有干脆的一声
    put(y, drop(rng, D * rng.uniform(.92, 1.06), 'film', v=6.4, dur=.06, wet=1.3, hard=1.15, stone=1.6), .0005, click * .3 * rng.uniform(.7, 1.1))
    if k:
        t = .007 + rng.gamma(3, .0022); r = r0 * rng.uniform(.86, 1.16); bubble(y, t, r, plop * .62 * rng.uniform(.5, 1.), rng.uniform(.03, .1))
        for _ in range(rng.poisson(3.)): bubble(y, t + rng.exponential(.016) + .002, np.clip(r * rng.uniform(.28, .75), .45, 4), plop * .22 * rng.uniform(.2, 1.), rng.uniform(.03, .14))
    for _ in range(rng.poisson(6)):
        q = rng.uniform(.045, .2); put(y, drop(rng, rng.uniform(1., 2.), 'film' if rng.random() < .6 else 'puddle', v=2., dur=.03, hard=1.2) * 9, q, rng.uniform(.2, 1.) * .5)
    return y
def drips(rng, secs, pts, plop=1., click=1.):
    """檐水：一排固定的滴水口，各有各的快慢，各有各的石窝。pts：(方位, 远近, 每几秒一滴, 石窝里气泡多大毫米)"""
    n = smp(secs); y = np.zeros((n, 2))
    for (az, r, T, r0) in pts:
        m = max(1, int(round(secs / T))); at = (np.arange(m) + rng.normal(0, .08, m) + rng.random()) * secs / m; K = np.array([eave_drop(rng, r0, click=click, plop=plop) for _ in range(20)], np.float32); out = np.zeros((1, n), np.float32)
        idx = np.concatenate([rng.permutation(20) for _ in range(m // 20 + 1)])[:m]; scatter(out, K, (at * FS).astype(np.int64) % n, idx, rng.uniform(.55, 1.1, m).astype(np.float32), np.zeros(m, np.int64)); d = np.hypot(r, EARH); h = ears(az, -np.degrees(np.arctan2(EARH, r)), 3.6); X = np.fft.rfft(out[0])
        for c in (0, 1): y[:, c] += np.fft.irfft(X * np.fft.rfft(h[c], n), n) / d
    return y
def circ(x, ir):
    """首尾相接地加回声"""
    n = len(x); return np.stack([np.fft.irfft(np.fft.rfft(x[:, c]) * np.fft.rfft(ir[:, c], n), n) for c in (0, 1)], 1)
def lane_ir(rng, tail=.4, dark=3800, g=-13.):
    """巷子两边墙的回声：十来下早反射，后面一小截散的"""
    n = smp(tail * 1.3); y = np.zeros((n, 2)); t = np.arange(n) / FS
    for k in range(12): h = ears(rng.uniform(-170, 170), rng.uniform(-10, 30), 3.6); i = smp(.005 + .0065 * k + rng.uniform(0, .005)); y[i:i + NF] += (.82 ** k * rng.uniform(.5, 1.) * h.T)[:max(0, n - i)]
    d = rng.standard_normal((n, 2)) * (10 ** (-3 * t / tail) * np.minimum(t / .02, 1))[:, None] * .03; y = lp(hp(y + d, 250, 1), dark, 1); return y * 10 ** (g / 20) / np.sqrt((y ** 2).sum(0).mean())
def trickle(rng, secs, az, r, rate=130., rm=1.5):
    """石沟里的细流：一串大小不一的气泡，时密时疏"""
    n = smp(secs); L = smp(.12); K = np.zeros((160, L), np.float32)
    for j in range(160):
        z = np.zeros(L); bubble(z, .0005, np.clip(rng.lognormal(np.log(rm), .38), .5, 5.), 1., rng.uniform(.0, .22)); K[j] = z
    dens = np.exp(wander(rng, n, 5., .55, True) + wander(rng, n, .7, .3, True)); m = int(rate * secs * 2.2); at = rng.integers(0, n, m); at = at[rng.random(m) < dens[at] / 3.2]; out = np.zeros((1, n), np.float32)
    scatter(out, K, at, rng.integers(0, 160, len(at)), (rng.exponential(1., len(at)) ** 1.2).astype(np.float32), np.zeros(len(at), np.int64)); d = np.hypot(r, EARH); h = ears(az, -np.degrees(np.arctan2(EARH, r)), 3.6); X = np.fft.rfft(out[0]); return np.stack([np.fft.irfft(X * np.fft.rfft(h[c], n), n) for c in (0, 1)], 1) / d
def lufs(x):
    import pyloudnorm as pl; return pl.Meter(FS).integrated_loudness(x)
def at_lufs(x, L): return x * 10 ** ((L - lufs(x)) / 20)
