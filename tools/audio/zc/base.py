"""《烛城》音效的底子：滤波、包络、共振、耳机里的方位、存盘。全部是算出来的，没有用任何录音。"""
import numpy as np, soundfile as sf, functools
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve
from scipy.special import spherical_jn, spherical_yn, eval_legendre
import numba as nb
FS = 48000

def db(x): return 10 ** (np.asarray(x) / 20)
def sec(n): return n / FS
def smp(t): return int(round(t * FS))

# ---------- 滤波（都是有因果的，不会在打击前头漏出预响） ----------
def lp(x, f, o=2): return sosfilt(butter(o, min(f, FS * .49), 'lp', fs=FS, output='sos'), x, axis=0)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'hp', fs=FS, output='sos'), x, axis=0)
def bp(x, a, b, o=2): return hp(lp(x, b, o), a, o)
def peakq(x, f, g, q=1.):
    """参数均衡：f 赫兹处抬或压 g 分贝"""
    A = 10 ** (g / 40); w = 2 * np.pi * f / FS; a = np.sin(w) / 2 / q
    b0, b1, b2, a0, a1, a2 = 1 + a * A, -2 * np.cos(w), 1 - a * A, 1 + a / A, -2 * np.cos(w), 1 - a / A
    return sosfilt(np.array([[b0 / a0, b1 / a0, b2 / a0, 1, a1 / a0, a2 / a0]]), x, axis=0)
def shelf(x, f, g, high=True, s=.7):
    A = 10 ** (g / 40); w = 2 * np.pi * f / FS; c = np.cos(w); a = np.sin(w) / 2 * np.sqrt((A + 1 / A) * (1 / s - 1) + 2); r = 2 * np.sqrt(A) * a; k = 1 if high else -1
    b0 = A * ((A + 1) + k * (A - 1) * c + r); b1 = -2 * k * A * ((A - 1) + k * (A + 1) * c); b2 = A * ((A + 1) + k * (A - 1) * c - r)
    a0 = (A + 1) - k * (A - 1) * c + r; a1 = 2 * k * ((A - 1) - k * (A + 1) * c); a2 = (A + 1) - k * (A - 1) * c - r
    return sosfilt(np.array([[b0 / a0, b1 / a0, b2 / a0, 1, a1 / a0, a2 / a0]]), x, axis=0)

# ---------- 噪声和包络 ----------
def noise(rng, n): return rng.standard_normal(n)
def tilt(rng, n, slope):
    """每倍频程斜 slope 分贝的噪声"""
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / FS); f[0] = f[1]
    X *= (f / 1000) ** (slope / 6.02); X[f < 15] = 0; return np.fft.irfft(X, n)
def wander(rng, n, rate, depth=1., loop=False):
    """慢慢飘的曲线，均值 0、起伏 depth；rate 是大约每秒变几回"""
    k = max(4, int(np.ceil(n / FS * rate)) + 1); p = rng.standard_normal(k) * depth
    if loop: p = np.r_[p, p[:1]]
    else: p = np.r_[p, p[-1:]]
    x = np.linspace(0, k, n, endpoint=False); i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u); return p[i] * (1 - u) + p[i + 1] * u
def adsr(n, a, d, curve=1.):
    """a 秒起来，之后按 d 秒掉 60 分贝"""
    t = np.arange(n) / FS; e = np.where(t < a, .5 - .5 * np.cos(np.pi * np.minimum(t / max(a, 1e-5), 1)), 10 ** (-3 * (np.maximum(t - a, 0) / d) ** curve)); return e
def fade(x, i=0., o=.01):
    x = x.copy(); a, b = smp(i), smp(o); s = (slice(None),) + (None,) * (x.ndim - 1)
    if a: x[:a] *= (.5 - .5 * np.cos(np.pi * np.arange(a) / a))[s]
    if b: x[-b:] *= (.5 + .5 * np.cos(np.pi * np.arange(b) / b))[s]
    return x
def put(buf, x, t, g=1.):
    """把 x 叠进 buf 的 t 秒处，出头的裁掉"""
    i = smp(t); j = max(0, -i); i = max(i, 0); m = min(len(x) - j, len(buf) - i)
    if m > 0: buf[i:i + m] += g * x[j:j + m]
    return buf
def norm(x, peak=1.): return x * (peak / (np.abs(x).max() + 1e-12))
def rms(x): return float(np.sqrt(np.mean(np.square(x)) + 1e-20))
def sat(x, drive=1.):
    """软压：大的地方压圆，添一点毛边"""
    return np.tanh(x * drive) / np.tanh(drive)

# ---------- 共振：一堆会自己停下来的弹簧 ----------
@nb.njit(cache=True, fastmath=True)
def _modes(x, f, t60, a, fs, y):
    n = len(x)
    for k in range(len(f)):
        r = 10 ** (-3 / (t60[k] * fs)); w = 2 * np.pi * f[k] / fs
        c1 = 2 * r * np.cos(w); c2 = -r * r; g = a[k] * np.sin(w); y1 = 0.; y2 = 0.
        for i in range(n):
            v = c1 * y1 + c2 * y2 + (x[i - 1] if i else 0.); y2 = y1; y1 = v; y[i] += g * v
    return y
def modes(x, f, t60, a, tail=0.):
    f, t60, a = (np.atleast_1d(np.asarray(v, float)) for v in (f, t60, a)); t60 = np.broadcast_to(t60, f.shape).copy(); a = np.broadcast_to(a, f.shape).copy()
    x = np.r_[x, np.zeros(smp(tail))]; ok = f < FS * .46; return _modes(x, f[ok], t60[ok], a[ok], FS, np.zeros(len(x)))

# ---------- 耳机里的方位：把头当成一个圆球，声波绕过它到两只耳朵（Duda 与 Martens 1998 的算式） ----------
NF = 512; HEAD = .0875; EAR = np.deg2rad(100)      # 耳朵比正侧面靠后 10 度
@functools.lru_cache(None)
def _sphere(rho):
    """离头心 rho 个头半径远的一个点，绕到球面上跟它夹 th 度的地方有多响、晚多少"""
    f = np.fft.rfftfreq(NF, 1 / FS); f[0] = f[1] * .5; mu = 2 * np.pi * f * HEAD / 343.; th = np.deg2rad(np.arange(0, 181, 3)); c = np.cos(th)
    S = np.zeros((len(th), len(f)), complex)
    for m in range(0, 90):
        jr, yr = spherical_jn(m, mu * rho), spherical_yn(m, mu * rho); dj, dy = spherical_jn(m, mu, True), spherical_yn(m, mu, True)
        with np.errstate(all='ignore'):
            t = (2 * m + 1) * (jr + 1j * yr) / (dj + 1j * dy)
        t = np.where(np.isfinite(t), t, 0); S += eval_legendre(m, c)[:, None] * t[None]
        if m > mu.max() + 12 and np.abs(t).max() < 1e-7 * np.abs(S).max(): break
    H = -(rho / mu) * np.exp(-1j * mu * rho) * S; return np.conj(H), f        # 转成 e^{+iwt}
def pinna(az, el, f):
    """耳廓：从下面来的声音在 5 到 8 千赫有个凹口，从后面来的高音少一点。只给一半的分量，外放听着才不怪。"""
    n1 = 7200 * 2 ** (el / 75.); g = -7 * np.exp(-(np.log2(f / n1) / .16) ** 2); back = max(0., -np.cos(az)); g = g - 3.5 * back / (1 + (4500 / f) ** 2); return 10 ** (g / 20)
def ears(az, el, dist=3., use_pinna=True):
    """az：0 正前、正数往右（度）；el：正数往上；返回左右耳的脉冲响应，已经带 1 米为准的远近"""
    a, e = np.deg2rad(az), np.deg2rad(el); H, f = _sphere(round(max(dist / HEAD, 1.15), 2) if dist < 2.5 else 40.); d = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); out = []
    for s in (-1, 1):
        u = np.array([s * np.sin(EAR), np.cos(EAR), 0]); th = np.degrees(np.arccos(np.clip(d @ u, -1, 1))) / 3; i = min(int(th), H.shape[0] - 2); w = th - i
        h = np.abs(H[i]) * (1 - w) + np.abs(H[i + 1]) * w; ph = np.unwrap(np.angle(H[i])) * (1 - w) + np.unwrap(np.angle(H[i + 1])) * w
        Y = h * np.exp(1j * (ph - 2 * np.pi * f * .0012))
        if use_pinna: Y = Y * pinna(a if s * np.sin(a) >= 0 else a, el, f)
        r = np.fft.irfft(Y, NF); r[-32:] *= np.linspace(1, 0, 32); out.append(r)
    return np.array(out)
def spat(x, az=0., el=-30., dist=2., g=1., pin=True):
    """单声道放到某个方位，出立体声；远近按 1 / 距离 """
    h = ears(az, el, dist, pin); n = len(x) + NF; y = np.zeros((n, 2))
    for c in (0, 1): y[:, c] = fftconvolve(x, h[c])[:n] if len(x) + NF - 1 >= n else np.r_[fftconvolve(x, h[c]), np.zeros(n - len(x) - NF + 1)]
    return y * g / max(dist, .12)
def air(x, dist):
    """空气吃高音：远了发闷"""
    n = len(x); X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(n, 1 / FS); a = 1.1e-4 * dist * (f / 1000) ** 1.75 * 1.0
    return np.fft.irfft(X * (10 ** (-a * 10 / 20))[(slice(None),) + (None,) * (x.ndim - 1)], n, axis=0)

# ---------- 巷子里的回声：几面石墙、木墙，几下就散 ----------
def alley(rng, x, g=-16., size=1., tail=.35, dark=3500):
    """x 单声道或立体声；返回立体声的回声（不含直达声）。g 是相对直达声的分贝"""
    m = x if x.ndim == 1 else x.mean(1); n = len(m) + smp(tail * 1.6); y = np.zeros((n, 2))
    for k in range(9):
        t = (.0065 + .0052 * k * size + rng.uniform(0, .004)) * size; a = .8 ** k * rng.uniform(.6, 1.); az = rng.uniform(-150, 150); h = ears(az, rng.uniform(-20, 25), 40 * HEAD)
        z = lp(m, dark * rng.uniform(.8, 1.5), 1); i = smp(t)
        for c in (0, 1): v = fftconvolve(z, h[c]); L = min(len(v), n - i); y[i:i + L, c] += a * v[:L]
    L = smp(tail); t = np.arange(L) / FS; ir = rng.standard_normal((L, 2)) * (10 ** (-3 * t / tail))[:, None] * np.minimum(t / .012, 1)[:, None]; ir = lp(hp(ir, 220, 1), dark * .8, 1); ir *= .55 / np.sqrt((ir ** 2).sum(0).mean())
    for c in (0, 1): v = fftconvolve(m, ir[:, c]); L2 = min(len(v), n); y[:L2, c] += v[:L2]
    return y * 10 ** (g / 20)
def together(*xs):
    n = max(map(len, xs)); y = np.zeros((n, 2))
    for x in xs:
        x = np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x; y[:len(x)] += x
    return y
def trim(x, th=-72, pad=.01):
    """尾巴切到听不见的地方，再淡掉"""
    a = np.abs(x).max(1) if x.ndim > 1 else np.abs(x); k = np.nonzero(a > a.max() * 10 ** (th / 20))[0]
    return fade(x[:min(len(x), k[-1] + smp(pad))], 0, min(pad, .02))
def save(p, x, bits=24): sf.write(p, np.clip(x, -1, 1), FS, subtype=f'PCM_{bits}')
