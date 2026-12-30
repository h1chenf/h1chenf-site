"""屋里听到的雨：头顶青瓦上一颗一颗的闷响、隔着木墙的一片、半扇窗漏进来的一点清亮、窗外檐水。全是算出来的，首尾相接。"""
from .rain import *
def under_tile(rng, D, dur=.085, leak=.5, wood=.4, top=5200):
    """一滴砸在瓦上，人在瓦底下听：瓦自己"嗒"半下，椽子跟着"咚"一点，高音都被瓦挡在外头"""
    n = smp(dur); v = fall_speed(D); A = D * v ** 3 / (2.5 * 7.4 ** 3); td = D * 1e-3 / v * rng.uniform(.9, 1.5); t = np.arange(n) / FS; F = (t / td) * np.exp(1 - t / td)
    for _ in range(rng.poisson(3 * (D / 2.5))): q = rng.gamma(1.4, .0012); u = np.maximum(t - q, 0) / (td * rng.uniform(.4, .9)); F += rng.uniform(.05, .3) * u * np.exp(1 - u)
    x = np.diff(F, prepend=0.); f = rng.uniform(620, 1250) * np.array([1, 1.57, 2.21, 2.95, 3.8]) * rng.uniform(.95, 1.05, 5); y = modes(x, f, rng.uniform(7, 12) / f * rng.uniform(.7, 1.2, 5), rng.uniform(.4, 1., 5) * np.array([1., .95, .8, .62, .45]))
    r = np.array([92, 148, 231, 352]) * rng.uniform(.82, 1.22, 4); y = y / np.sqrt((y ** 2).sum() + 1e-20); w = modes(x, r, rng.uniform(3.2, 5.5) / r, rng.uniform(.4, 1., 4) * np.array([.9, 1, .8, .6])) ; y += wood * w / np.sqrt((w ** 2).sum() + 1e-20)
    z = lp(drop(rng, D, 'tile', dur=dur, wet=.6)[:n], top, 1); z = np.r_[z, np.zeros(n - len(z))]; y += leak * z / np.sqrt((z ** 2).sum() + 1e-20)       # 瓦跟瓦之间有缝，漏进来一点脆的
    return fade(y * A, 0, .006)
def tiles(rng, k=110, dur=.085, **kw):
    N = smp(dur); K = np.zeros((len(BINS) * k, N), np.float32)
    for b, (a, c) in enumerate(BINS):
        for j in range(k): K[b * k + j] = under_tile(rng, rng.uniform(a, c), dur, **kw)
    return K, k
def roof(rng, secs, K, k, R=25., lo=1.4, w=8.8, d=5.6, h=1.45, x0=0., most=5200, gustv=None, naz=20):
    """瓦顶上的雨：每一滴落在头顶那片瓦的哪儿、多大，从那个方向传下来"""
    n = smp(secs); real = flux(R, lo) * w * d; rate = min(real, most); up = np.sqrt(real / rate); m = rng.poisson(rate * secs); at = rng.integers(0, n, m)
    if gustv is not None: at = at[rng.random(m) < gustv[at] / gustv.max()]; m = len(at)
    D = sizes(rng, m, R, lo); x = rng.uniform(-w / 2, w / 2, m) - x0; z = rng.uniform(-d * .7, d * .3, m); r = np.sqrt(x * x + z * z + h * h); az = np.mod(np.arctan2(x, -z), 2 * np.pi); el = np.degrees(np.arcsin(h / r))
    edges = np.array([b[1] for b in BINS]); b = np.minimum(np.searchsorted(edges, D), len(BINS) - 1); hi = (el > 42).astype(int); a = np.minimum((az / (2 * np.pi) * naz).astype(int), naz - 1) + naz * hi
    out = np.zeros((2 * naz, n), np.float32); scatter(out, K, at, b * k + rng.integers(0, k, m), (up * (.3 + .7 * h / r) / r).astype(np.float32), a); F = np.zeros((2, n // 2 + 1), complex)
    for q in range(2 * naz):
        H = ears(((q % naz) + .5) * 360 / naz, 62 if q >= naz else 28, 3.6); X = np.fft.rfft(out[q])
        for c in (0, 1): F[c] += X * np.fft.rfft(H[c], n)
    return np.fft.irfft(F, n, axis=1).T
def room_ir(rng, tail=.34, dark=1700, g=-7.):
    """木头小屋的回声：四面板壁、地板几下就回来，尾巴短，高音先没"""
    n = smp(tail * 1.4); y = np.zeros((n, 2)); t = np.arange(n) / FS
    for q in range(14): h = lp(ears(rng.uniform(-180, 180), rng.uniform(-40, 40), 3.6).T, dark * rng.uniform(1., 2.), 1); i = smp(.0024 + .0021 * q + rng.uniform(0, .002)); y[i:i + NF] += .87 ** q * rng.uniform(.5, 1.) * h[:max(0, n - i)]
    s = lp(rng.standard_normal((n, 2)), dark, 1) * (10 ** (-3 * t / tail) * np.minimum(t / .015, 1))[:, None] * .09; y = hp(y + s, 85, 1); return y * 10 ** (g / 20) / np.sqrt((y ** 2).sum(0).mean())
def through(x, pts):
    """隔着一层东西：按频率一路往下掉。pts：[(赫兹, 分贝)...]，首尾相接"""
    n = len(x); f = np.fft.rfftfreq(n, 1 / FS); g = 10 ** (np.interp(np.log(np.maximum(f, 20)), np.log([p[0] for p in pts]), [p[1] for p in pts]) / 20); return np.fft.irfft(np.fft.rfft(x, axis=0) * g[:, None], n, axis=0)
def from_side(x, az, el=0.):
    """一扇窗：外头那一片都从一个方向进来"""
    m = x.mean(1); n = len(m); h = ears(az, el, 3.6); X = np.fft.rfft(m); return np.stack([np.fft.irfft(X * np.fft.rfft(h[c], n), n) for c in (0, 1)], 1)
