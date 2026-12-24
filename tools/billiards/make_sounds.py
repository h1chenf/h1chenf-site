"""台球的声音，全是照物理算出来的，不用录音，也就没有版权的事。

  python3 tools/billiards/make_sounds.py game/billiards/sound

球碰球：两颗酚醛球撞在一起不到半毫秒，球被猛地一推，推动空气“嗒”的一声（加速度噪声，不是球自己在响），撞得越快越脆。
出杆：皮头软，碰得久，声音闷一点，再带上木杆自己的几个弯曲振动。
吃库：胶条压下去好几毫秒，只剩低频，外加台帮的木头。
进袋：撞皮圈、落进皮桶、顺着木槽滚走。
每种几个力度、几个花样，免得连着听一模一样。

每个文件开头都空着 20 毫秒：游戏一帧里可能撞十几下（开球），放的时候从空白的不同地方开始放，先后就分得出来。"""
import os
import sys
import wave
import numpy as np
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

SR = 48000
C = 343.0
R = 0.028575
LEAD = 0.020                                   # 开头空多少秒，和 play/sound.gd 里的 LEAD 是同一个数


def t_of(sec):
    return np.arange(int(round(sec * SR))) / SR


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        s = butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    elif lo:
        s = butter(order, lo, 'highpass', fs=SR, output='sos')
    else:
        s = butter(order, hi, 'lowpass', fs=SR, output='sos')
    return sosfilt(s, x)


def modes(sec, freqs, decays, amps, rng, wob=0.01):
    t = t_of(sec)
    o = np.zeros_like(t)
    for f, d, a in zip(freqs, decays, amps):
        f = f * (1 + rng.uniform(-wob, wob))
        o += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 0.6)) * np.exp(-t / d)
    return o


def pulse(T, p=1.5, over=16):
    """撞那一下的推力：半个正弦的 1.5 次方（赫兹接触），用 16 倍采样算完再降下来"""
    n = max(4, int(T * SR * over))
    x = np.sin(np.pi * (np.arange(n) + 0.5) / n) ** p
    pad = np.zeros(over * 8)
    x = np.concatenate([pad, x, pad])
    x = band_over(x, over)
    return x[::over] / max(1e-9, x[::over].sum())


def band_over(x, over):
    s = butter(6, 0.45 / over * 2, 'lowpass', output='sos')
    return sosfilt(s, np.concatenate([x, np.zeros(over * 16)]))


def radiate(a):
    """半径 a 的硬球被推一下，往外传的声音：一个很短、马上就停的摆动（基尔霍夫 1876 的老公式）"""
    w = C / a
    t = np.arange(int(0.0012 * SR * 8)) / (SR * 8)
    h = np.exp(-w * t) * (np.cos(w * t) - np.sin(w * t))
    h = np.concatenate([h, np.zeros((8 - len(h) % 8) % 8)]).reshape(-1, 8).mean(1)
    return h


def room(x, rng, dry=13.0, sec=0.35, bright=5200):
    """近处的反射（石板、台帮、灯、墙）加一点点房间尾巴：尾巴的能量比直达声低 dry 分贝。大的混响在游戏里再加"""
    n = len(x) + int(sec * SR)
    ir = np.zeros(int(0.045 * SR))
    ir[0] = 1.0
    for d, g in ((0.00017, 0.55), (0.0021, 0.11), (0.0036, -0.08), (0.0058, 0.085), (0.0093, 0.065), (0.0127, -0.05), (0.0171, 0.045), (0.0223, 0.038), (0.0290, -0.03), (0.0364, 0.026)):
        ir[int(d * rng.uniform(0.93, 1.07) * SR)] += g * rng.uniform(0.8, 1.2)
    o = np.zeros(n)
    y = fftconvolve(x, ir)[:n]
    o[:len(y)] = y
    t = t_of(sec)
    tail = band(band(rng.normal(size=len(t)) * np.exp(-t / 0.085) * (1 - np.exp(-t / 0.008)), 180), hi=bright)
    w = fftconvolve(x, tail)[:n]
    w *= np.sqrt((o ** 2).sum() * 10 ** (-dry / 10) / (w ** 2).sum())
    o[:len(w)] += w
    return o


def fade(x, a=0.0002, b=0.02):
    x = x.copy()
    i, j = max(1, int(a * SR)), int(b * SR)
    x[:i] *= np.linspace(0, 1, i)
    x[-j:] *= np.linspace(1, 0, j) ** 2
    return x


def save(folder, name, x, peak, dull=False):
    """dull：没有高频的声音只存一半采样率，省地方"""
    x = fade(x)
    x = x / np.abs(x).max() * peak
    # 尾巴静到听不见就剪掉
    e = np.abs(x)
    last = np.nonzero(e > 0.0009)[0]
    x = fade(x[:min(len(x), last[-1] + int(0.03 * SR))])
    x = np.concatenate([np.zeros(int(LEAD * SR)), x])
    if dull:
        x = resample_poly(x, 1, 2)
    with wave.open(os.path.join(folder, name + '.wav'), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR // 2 if dull else SR)
        d = np.random.default_rng(1).uniform(-0.5, 0.5, len(x))
        f.writeframes(np.clip(np.round(x * 32767 + d), -32768, 32767).astype('<i2').tobytes())


def click(v, rng):
    """球碰球。v：撞得多快（米每秒）"""
    T = 3.1e-4 * v ** -0.2
    x = fftconvolve(pulse(T), radiate(R))
    x = np.concatenate([x, np.zeros(int(0.12 * SR))])
    # 两颗球往相反方向推，低频互相抵掉一大半，剩下的就是脆的那一段
    x = 0.62 * x + np.concatenate([[0], np.diff(x)]) * SR * 3.2e-5
    n = len(x)
    k = np.clip((v - 0.3) / 6.0, 0, 1)
    ring = modes(n / SR, [8900, 13100, 16700], [0.0016, 0.0011, 0.0008], [0.05 + 0.10 * k, 0.03 + 0.09 * k, 0.02 + 0.07 * k], rng, 0.02)
    body = modes(n / SR, [610, 1130, 1870, 2950], [0.012, 0.008, 0.005, 0.003], [0.006 + 0.014 * k, 0.010 + 0.014 * k, 0.018, 0.034], rng, 0.05)
    p = np.abs(x).max()
    x = x / p + (ring[:n] + body[:n])
    # 撞得重的时候，球底在石板上一顿
    thud = modes(n / SR, [142, 233, 371], [0.030, 0.022, 0.014], [0.012 * k, 0.014 * k, 0.012 * k], rng, 0.04)
    x = x + thud[:n]
    x = band(x, 260 - 140 * k)
    return room(x, rng, 11.0, 0.30, 7000)


def strike(v, rng):
    """出杆：皮头碰球一两毫秒，杆身跟着弯两下"""
    k = np.clip(v / 8.0, 0, 1)
    T = 1.7e-3 - 1.05e-3 * k ** 0.6
    x = np.concatenate([pulse(T, 1.2), np.zeros(int(0.16 * SR))])
    d = np.concatenate([[0], np.diff(x)])
    x = d / np.abs(d).max()
    n = len(x)
    wood = modes(n / SR, [318, 742, 1265, 1990, 2870, 3950, 5300], [0.024, 0.019, 0.013, 0.009, 0.006, 0.004, 0.003],
                 [0.28 - 0.1 * k, 0.40 - 0.1 * k, 0.36, 0.28 + 0.34 * k, 0.18 + 0.50 * k, 0.09 + 0.55 * k, 0.04 + 0.45 * k], rng, 0.015)
    grit = band(rng.normal(size=n), 1500, 6000) * np.exp(-t_of(n / SR)[:n] / 0.0022) * (0.10 + 0.10 * k)
    ball = fftconvolve(pulse(T * 0.55), radiate(R))
    b = np.zeros(n)
    b[:len(ball)] = ball / np.abs(ball).max() * (0.35 + 0.95 * k)
    low = modes(n / SR, [96, 171], [0.035, 0.026], [0.06 + 0.20 * k, 0.06 + 0.16 * k], rng, 0.03)
    return room(0.55 * x + wood[:n] * 0.9 + grit + b + low[:n], rng, 13.0, 0.32, 4800)


def slate(rng):
    """大力开球垫在底下的那一声：石板和桌架一起闷响"""
    x = np.concatenate([pulse(0.0045, 1.2), np.zeros(int(0.5 * SR))])
    n = len(x)
    m = modes(n / SR, [58, 83, 117, 164, 241, 352], [0.110, 0.095, 0.070, 0.045, 0.028, 0.016], [0.8, 1.0, 0.75, 0.5, 0.3, 0.16], rng, 0.05)
    return room(m[:n] + 0.4 * x / np.abs(x).max(), rng, 12.0, 0.35, 1800)


def cushion(v, rng):
    """吃库：胶条把球兜住再弹出去，闷；重一点带出台帮的木头声"""
    k = np.clip(v / 6.0, 0, 1)
    T = 0.0062 - 0.0020 * k
    x = np.concatenate([pulse(T, 1.3), np.zeros(int(0.24 * SR))])
    d = np.concatenate([[0], np.diff(x)])
    d /= np.abs(d).max()
    n = len(d)
    wood = modes(n / SR, [88, 134, 209, 318, 471, 690], [0.050, 0.044, 0.030, 0.020, 0.013, 0.008], [0.30, 0.42, 0.55, 0.52 + 0.1 * k, 0.40 + 0.15 * k, 0.22 + 0.20 * k], rng, 0.05)
    t = t_of(n / SR)[:n]
    cloth = band(rng.normal(size=n), 700, 3400) * np.exp(-((t - 0.004) / 0.0045) ** 2) * (0.30 + 0.35 * k)
    return room(0.8 * d + wood[:n] + cloth, rng, 14.0, 0.30, 3200)


def jaw(v, rng):
    """磕在袋角上：比吃库脆一点，胶条薄，底下就是木头"""
    return 0.75 * _pad(cushion(v, rng), 0.60) + 0.35 * _pad(band(strike(v * 0.5, rng), hi=2200), 0.60)


def _pad(x, sec):
    n = int(sec * SR)
    return np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]


def pocket(v, rng, others):
    """进袋：撞上皮圈、掉进皮桶，再顺着木槽滚走；槽里有球就嗒一声"""
    sec = 2.1
    n = int(sec * SR)
    o = np.zeros(n)

    def put(x, at, g):
        i = int(at * SR)
        m = min(len(x), n - i)
        o[i:i + m] += x[:m] * g

    k = np.clip(v / 5.0, 0, 1)

    def thump(hard, seed):
        r = np.random.default_rng(seed)
        m = modes(0.22, [74, 121, 188, 276, 405, 640, 980], [0.050, 0.042, 0.032, 0.022, 0.015, 0.009, 0.005], [0.6, 0.8, 0.6, 0.42, 0.28, 0.12 + 0.2 * hard, 0.05 + 0.18 * hard], r, 0.06)
        t = t_of(0.22)
        m += band(r.normal(size=len(t)), 300, 2600) * np.exp(-t / 0.005) * (0.10 + 0.25 * hard)
        return room(m / np.abs(m).max(), r, 14.0, 0.2, 2400)

    s = int(rng.integers(1 << 30))
    if v > 0.7:
        put(thump(k, s), 0.0, 0.55 + 0.45 * k)
    put(thump(0.25 + 0.3 * k, s + 1), 0.055 + 0.05 * (1 - k), 0.85)
    put(thump(0.15, s + 2), 0.155 + 0.05 * (1 - k), 0.34)
    put(thump(0.1, s + 3), 0.235 + 0.05 * (1 - k), 0.16)
    # 木槽里滚：窄的低频噪声，一颠一颠
    t = t_of(1.45)
    roll = band(rng.normal(size=len(t)), 130, 620) + 0.5 * band(rng.normal(size=len(t)), 620, 1500) * 0.6
    bump = 1 + 0.55 * np.sin(2 * np.pi * np.cumsum(6.5 + 7.0 * t) / SR + 1.0) + 0.35 * band(rng.normal(size=len(t)), hi=24) * 12
    env = np.interp(t, [0, 0.12, 0.5, 1.15, 1.45], [0, 0.7, 1.0, 0.35, 0])
    roll = roll * np.clip(bump, 0.1, 2.2) * env
    put(roll / np.abs(roll).max(), 0.32, 0.20)
    if others:
        put(band(click(0.55, rng), hi=3600) * 0.9, 1.62, 0.20)
    else:
        put(thump(0.35, s + 4), 1.62, 0.16)
    return o


def rolling(rng):
    """球在呢子上滚的沙沙声，能一直循环"""
    sec = 4.0
    n = int(sec * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    # 从频谱直接造，头尾天然接得上
    a = np.exp(-((np.log2(np.maximum(f, 1) / 330) / 1.25) ** 2)) + 0.22 * np.exp(-((np.log2(np.maximum(f, 1) / 1500) / 0.9) ** 2)) + 0.5 * np.exp(-((np.log2(np.maximum(f, 1) / 95) / 0.6) ** 2))
    a[f < 40] = 0
    x = np.fft.irfft(a * np.exp(1j * rng.uniform(0, 2 * np.pi, len(f))), n)
    m = np.fft.irfft((f > 0) * (f < 9) * np.exp(1j * rng.uniform(0, 2 * np.pi, len(f))), n)
    return x * (1 + 0.25 * m / np.abs(m).max())


def chalk(rng):
    """抹巧粉：三四下带沙的摩擦"""
    sec = 1.15
    n = int(sec * SR)
    o = np.zeros(n)
    at = 0.02
    for _ in range(4):
        d = rng.uniform(0.13, 0.19)
        t = t_of(d)
        env = np.sin(np.pi * t / d) ** 1.4
        gran = np.abs(band(rng.normal(size=len(t)), 30, 260))
        x = band(rng.normal(size=len(t)), 1800, 7200) * env * (0.35 + 5 * gran) + modes(d, [2350 * rng.uniform(0.9, 1.1)], [1.0], [0.05], rng)[:len(t)] * env
        i = int(at * SR)
        m = min(len(x), n - i)
        o[i:i + m] += x[:m] * rng.uniform(0.7, 1.0)
        at += d + rng.uniform(0.05, 0.10)
    return room(o, rng, 18.0, 0.2, 5000)


def loop_save(folder, name, x, peak):
    x = x / np.abs(x).max() * peak
    x = np.fft.irfft(np.fft.rfft(x)[:len(x) // 4 + 1], len(x) // 2) / 2      # 循环的，降采样也要首尾接得上
    x = x / np.abs(x).max() * peak
    with wave.open(os.path.join(folder, name + '.wav'), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR // 2)
        f.writeframes(np.round(x * 32767).astype('<i2').tobytes())


def main():
    folder = sys.argv[1]
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(97)
    for k, v in enumerate((0.35, 1.0, 2.6, 6.5)):
        for j in range(3):
            save(folder, 'ball_%d%s' % (k, 'abc'[j]), click(v, rng), 0.92)
    for k, v in enumerate((0.6, 2.2, 6.0)):
        for j in range(2):
            save(folder, 'cue_%d%s' % (k, 'ab'[j]), strike(v, rng), 0.92)
    for k, v in enumerate((0.6, 2.0, 5.0)):
        for j in range(2):
            save(folder, 'rail_%d%s' % (k, 'ab'[j]), cushion(v, rng), 0.92, True)
    for k, v in enumerate((0.8, 3.0)):
        save(folder, 'jaw_%d' % k, jaw(v, rng), 0.92, True)
    for k, v in enumerate((0.5, 1.6, 4.0)):
        for j in range(2):
            save(folder, 'pocket_%d%s' % (k, 'ab'[j]), pocket(v, rng, j == 1), 0.92, True)
    for j in range(2):
        save(folder, 'slate_%s' % 'ab'[j], slate(rng), 0.92, True)
    save(folder, 'chalk', chalk(rng), 0.7)
    loop_save(folder, 'roll', rolling(rng), 0.7)


main()
