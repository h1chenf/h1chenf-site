"""裁缝自己的临时声音：扫刃、合剪、剪断线、弹线、扎进地里、跪地、裙摆、接刃。

和主角新手感那套打击声（feel/sfx）同一个做法：全部从噪声里滤出来，没有音高，不会有“哔”“叮”；又闷又沉。
用法：python3 make_sfx.py 输出目录 [看]      随机种子写死，每次出来都一样；加“看”会印每个声音的长短、响在哪、有没有音高
"""

import os
import sys
import wave

import numpy as np

SR = 44100


def band(x, lo, hi, soft=0.7):
    """软边带通：两头按倍频程慢慢降下去，不像尖滤波那样带出音高。"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    f[0] = 1e-3
    o = np.log2(f)
    up = np.clip((o - (np.log2(lo) - soft)) / soft, 0, 1)
    dn = np.clip(((np.log2(hi) + soft) - o) / soft, 0, 1)
    return np.fft.irfft(np.fft.rfft(x) * np.sin(up * np.pi / 2) ** 2 * np.sin(dn * np.pi / 2) ** 2, len(x))


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def at(n, start, y):
    """把一小段声音放到第 start 秒。"""
    out = np.zeros(n)
    k = int(start * SR)
    m = min(len(y), n - k)
    out[k : k + m] = y[:m]
    return out


def hit(n, r, lo, hi, decay, rough=0.0, attack=0.0008):
    """一下：噪声从头就响，然后掉下去。rough 是撕得多碎（每秒抖几下，0 = 不撕）。"""
    y = band(r.standard_normal(n), lo, hi)
    if rough:
        q = np.abs(band(r.standard_normal(n), 8, rough, 1.0))
        y *= 0.35 + 0.65 * q / q.max()
    elif hi < 700:  # 沉的那一下：让第一个大波峰落在开头
        k = int(np.argmax(np.abs(y[: SR // 12])))
        y = np.roll(y, -max(k - 60, 0))
    t = np.arange(n) / SR
    return norm(y * np.clip(t / attack, 0, 1) * np.exp(-np.maximum(t - attack, 0) / decay))


def wind(n, r, f0, f1, f2, peak, wide=1.8):
    """风声：中心频率先升后降，最响在 peak（0..1）那里。"""
    y, hop = np.zeros(n), 512
    src = r.standard_normal(n + hop * 2)
    for i in range(0, n - hop, hop):
        u = i / n
        c = f0 + (f1 - f0) * u / peak if u < peak else f1 + (f2 - f1) * (u - peak) / (1 - peak)
        m = min(hop * 2, n - i)
        y[i : i + m] += band(src[i : i + hop * 2] * np.hanning(hop * 2), c / wide, c * wide, 0.8)[:m]
    u = np.arange(n) / n
    return norm(y * np.where(u < peak, (u / peak) ** 1.6, ((1 - u) / (1 - peak)) ** 1.5))


def bits(n, r, lo, hi, start, span, count, size=0.006):
    """掉下来的碎屑：几十粒很短的噪声，越往后越稀。"""
    y = np.zeros(n)
    for _ in range(count):
        t = start + span * r.random() ** 1.7
        k, m = int(t * SR), int(size * r.uniform(0.5, 2.2) * SR)
        if k + m < n:
            g = band(r.standard_normal(max(m * 4, 512)), lo * r.uniform(0.7, 1.4), hi * r.uniform(0.7, 1.3), 0.8)[:m]
            y[k : k + m] += g * np.exp(-np.arange(m) / (m * 0.3)) * r.uniform(0.3, 1.0) * (1 - 0.6 * (t - start) / span)
    return norm(y)


def scrape(n, r, lo, hi, long):
    """两片刃贴着磨过去：越磨越响，到头就断。"""
    m = int(long * SR)
    y = np.zeros(n)
    y[:m] = hit(m, r, lo, hi, 9.0, 160) * np.linspace(0, 1, m) ** 1.8
    return y


def make():
    S = {}

    def put(name, sec, seed, *parts):
        n, r = int(sec * SR), np.random.default_rng(seed)
        y = band(np.tanh(1.15 * sum(a * f(n, r) for a, f in parts)), 35, 7500, 0.6)  # 太尖的去掉
        k = int(0.012 * SR)
        y[-k:] *= np.linspace(1, 0, k)
        S[name] = norm(y) * 0.8

    for i, (a, b, c, d) in enumerate([(210, 860, 280, 0.33), (190, 760, 250, 0.36), (230, 960, 320, 0.30)]):
        put(  # 长刃扫过去：比主角的刀低、长，底下带一丝铁擦着风的沙声
            f"sweep_{i + 1}",
            d,
            200 + i,
            (1.0, lambda n, r, a=a, b=b, c=c: wind(n, r, a, b, c, 0.5)),
            (0.16, lambda n, r: wind(n, r, 1800, 4200, 2200, 0.5, 1.5)),
        )
    for i, g in enumerate((0.085, 0.075)):
        put(  # 合剪：磨过去，咔地合上
            f"snip_{i + 1}",
            0.34,
            210 + i,
            (0.50, lambda n, r, g=g: scrape(n, r, 1300, 4600, g)),
            (1.0, lambda n, r, g=g: at(n, g, hit(n, r, 900, 4200, 0.020, 110))),
            (0.9, lambda n, r, g=g: at(n, g, hit(n, r, 110, 420, 0.036))),
            (0.20, lambda n, r, g=g: at(n, g, hit(n, r, 2200, 5400, 0.070, 170))),
        )
    put(  # 剪断一根线：很短，断了以后线头抽回去
        "snap_1",
        0.30,
        220,
        (1.0, lambda n, r: hit(n, r, 1600, 5200, 0.008)),
        (0.4, lambda n, r: hit(n, r, 160, 520, 0.018)),
        (0.22, lambda n, r: at(n, 0.02, wind(int(0.24 * SR), r, 3600, 1500, 700, 0.12, 1.5))),
    )
    for i, (a, b) in enumerate([(700, 4300), (600, 3700), (820, 4800)]):
        put(  # 弹线：嗖地绷直，到头一顿
            f"thread_{i + 1}",
            0.26,
            230 + i,
            (0.75, lambda n, r, a=a, b=b: at(n, 0.0, wind(int(0.17 * SR), r, a, b, b, 0.92, 1.35))),
            (0.8, lambda n, r: at(n, 0.155, hit(n, r, 700, 2800, 0.016, 120))),
        )
    for i in range(2):
        put(  # 剪尖扎进地里
            f"stab_{i + 1}",
            0.62,
            240 + i,
            (1.0, lambda n, r: hit(n, r, 40, 145, 0.090)),
            (0.8, lambda n, r: hit(n, r, 500, 2600, 0.045, 70)),
            (0.25, lambda n, r: hit(n, r, 1800, 4800, 0.030, 150)),
            (0.32, lambda n, r: bits(n, r, 600, 3400, 0.03, 0.45, 60, 0.007)),
        )
    for i in range(2):
        put(  # 膝盖落地：布和身子，闷的
            f"knee_{i + 1}",
            0.36,
            250 + i,
            (1.0, lambda n, r: hit(n, r, 55, 190, 0.060, attack=0.004)),
            (0.35, lambda n, r: hit(n, r, 250, 1100, 0.070, 40, attack=0.010)),
        )
    for i, d in enumerate((0.52, 0.46, 0.58)):
        put(f"cloth_{i + 1}", d, 260 + i, (1.0, lambda n, r: wind(n, r, 260, 780, 340, 0.42, 2.2)))  # 裙摆转起来
    for i in range(2):
        put(  # 手接住刃、两片一铆
            f"grip_{i + 1}",
            0.20,
            270 + i,
            (0.9, lambda n, r: hit(n, r, 800, 3200, 0.012, 130)),
            (0.8, lambda n, r: hit(n, r, 150, 480, 0.024)),
        )
    for i in range(3):
        put(  # 高跟点地
            f"heel_{i + 1}",
            0.12,
            280 + i,
            (0.8, lambda n, r: hit(n, r, 700, 2400, 0.007)),
            (1.0, lambda n, r: hit(n, r, 170, 520, 0.014)),
        )
    return S


def look(name, y):
    Y = np.abs(np.fft.rfft(y, 1 << 16)) ** 2
    f = np.fft.rfftfreq(1 << 16, 1 / SR)
    a = np.fft.irfft(np.abs(np.fft.rfft(y - y.mean(), 1 << 17)) ** 2)[: SR // 40]
    a /= a[0]
    k = SR // 2000
    k += int(np.argmax(a[k:] < 0))
    print(
        f"{name:9s} {len(y) / SR:.2f} 秒  最响在 {np.abs(y).argmax() / SR:.3f} 秒  中心 {(Y * f).sum() / Y.sum():5.0f} Hz"
        f"  6k 以上 {Y[f > 6000].sum() / Y.sum() * 100:4.1f}%  音高感 {a[k:].max():.2f}（纯音接近 1）"
    )


def write(out, show=False):
    os.makedirs(out, exist_ok=True)
    for name, y in make().items():
        with wave.open(f"{out}/{name}.wav", "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
        if show:
            look(name, y)


if __name__ == "__main__":
    write(sys.argv[1], len(sys.argv) > 2)
