"""新手感的临时打击声（12-22）：全部用噪声滤出来，不用任何正弦、不用现成素材，所以没有音高，不会有“哔”“叮”。
用法：python3 make_sfx.py 输出目录      改完再跑一遍就行（随机种子写死，每次一样）
原则：第一毫秒就有东西（打中的那一格就响）；主体又闷又沉；尾巴是墨点、碎屑，稀稀拉拉地掉。"""
import sys, os, wave
import numpy as np
SR = 44100
out = sys.argv[1]; os.makedirs(out, exist_ok=True)

def noise(n, rng): return rng.standard_normal(n)

def band(x, lo, hi, soft=0.5):
    """软边带通：两头按倍频程慢慢降下去（soft = 降到底用几个八度），不会像尖滤波那样带出音高"""
    f = np.fft.rfftfreq(len(x), 1 / SR); f[0] = 1e-3
    l = np.log2(f)
    up = np.clip((l - (np.log2(lo) - soft)) / soft, 0, 1); dn = np.clip(((np.log2(hi) + soft) - l) / soft, 0, 1)
    g = np.sin(up * np.pi / 2) ** 2 * np.sin(dn * np.pi / 2) ** 2
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))

def env(n, attack, decay, power=1.0):
    t = np.arange(n) / SR
    return np.clip(t / max(attack, 1e-5), 0, 1) * np.exp(-np.maximum(t - attack, 0) / decay) ** power

def norm(x): return x / (np.abs(x).max() + 1e-9)

def thump(n, rng, lo, hi, decay, attack=0.001):
    """沉的那一下：低频噪声，头 10 毫秒最响"""
    y = norm(band(noise(n, rng), lo, hi, 0.8))
    k = np.argmax(np.abs(y[: SR // 12]))            # 让第一个大波峰落在开头
    y = np.roll(y, -max(k - 60, 0))
    return norm(y * env(n, attack, decay))

def crunch(n, rng, lo, hi, decay, rough=70.0, attack=0.0006):
    """撕开、咬进去：中频噪声，幅度本身再被一层随机抖动撕碎"""
    y = band(noise(n, rng), lo, hi, 0.7)
    r = np.abs(band(noise(n, rng), 8, rough, 1.0)); r = 0.35 + 0.65 * r / r.max()
    return norm(y * r * env(n, attack, decay))

def grains(n, rng, lo, hi, start, span, count, size=0.006):
    """掉下来的墨点、碎屑：几十粒很短的噪声，越往后越稀"""
    y = np.zeros(n)
    for _ in range(count):
        t = start + span * rng.random() ** 1.7; k = int(t * SR); m = int(size * rng.uniform(0.5, 2.2) * SR)
        if k + m >= n: continue
        g = band(noise(max(m * 4, 512), rng), lo * rng.uniform(0.7, 1.4), hi * rng.uniform(0.7, 1.3), 0.8)[:m]
        y[k:k + m] += g * np.exp(-np.arange(m) / (m * 0.3)) * rng.uniform(0.3, 1.0) * (1 - 0.6 * (t - start) / span)
    return norm(y)

def whoosh(n, rng, f0, f1, f2, peak):
    """挥刀：风声，中心频率先升后降（分成很多小段各滤各的再叠起来）"""
    y = np.zeros(n); hop = 512; win = np.hanning(hop * 2); src = noise(n + hop * 2, rng)
    for i in range(0, n - hop, hop):
        u = i / n; c = f0 + (f1 - f0) * u / peak if u < peak else f1 + (f2 - f1) * (u - peak) / (1 - peak)
        seg = band(src[i:i + hop * 2] * win, c * 0.55, c * 1.8, 0.8)
        m = min(hop * 2, n - i); y[i:i + m] += seg[:m]
    u = np.arange(n) / n
    e = np.where(u < peak, (u / peak) ** 1.6, ((1 - u) / (1 - peak)) ** 1.5)
    return norm(y * e)

def mix(sec, seed, *parts):
    n = int(sec * SR); rng = np.random.default_rng(seed); y = np.zeros(n)
    for amp, fn in parts: y += amp * fn(n, rng)
    y = np.tanh(y * 1.15)                              # 稍微压一下，更实
    y = band(y, 35, 7500, 0.6)                         # 太尖的一律去掉：闷
    k = int(0.012 * SR); y[-k:] *= np.linspace(1, 0, k)
    return norm(y) * 0.8

S = {}
for i, (a, b, c, d) in enumerate([(320, 1250, 420, .17), (280, 1050, 380, .19), (360, 1450, 460, .155)]):
    S[f'swing_{i+1}'] = mix(d, 10 + i, (1.0, lambda n, r, a=a, b=b, c=c: whoosh(n, r, a, b, c, 0.55)))
for i, (lo, hi, dc) in enumerate([(500, 2600, .030), (420, 2200, .034), (600, 3000, .027)]):
    S[f'cut_{i+1}'] = mix(.24, 20 + i, (0.75, lambda n, r, lo=lo, hi=hi, dc=dc: crunch(n, r, lo, hi, dc)),
        (0.85, lambda n, r: thump(n, r, 65, 210, .034)), (0.16, lambda n, r: grains(n, r, 700, 3200, .03, .16, 14)))
for i, (lo, hi) in enumerate([(230, 1300), (200, 1100)]):
    S[f'heavy_{i+1}'] = mix(.46, 30 + i, (1.0, lambda n, r: thump(n, r, 42, 150, .085)), (0.75, lambda n, r, lo=lo, hi=hi: crunch(n, r, lo, hi, .062, 55)),
        (0.30, lambda n, r: crunch(n, r, 1400, 4200, .016)), (0.20, lambda n, r: grains(n, r, 500, 2800, .05, .34, 34)))
for i in range(2):
    S[f'kill_{i+1}'] = mix(.75, 40 + i, (1.0, lambda n, r: thump(n, r, 38, 130, .125)), (0.85, lambda n, r: crunch(n, r, 180, 1500, .095, 45)),
        (0.35, lambda n, r: crunch(n, r, 1200, 4500, .024)), (0.32, lambda n, r: grains(n, r, 450, 3000, .06, .60, 80)))
for i, (lo, hi) in enumerate([(190, 520), (160, 450)]):
    S[f'box_{i+1}'] = mix(.26, 50 + i, (1.0, lambda n, r, lo=lo, hi=hi: thump(n, r, lo, hi, .030)), (0.55, lambda n, r: thump(n, r, 70, 190, .045)), (0.30, lambda n, r: crunch(n, r, 900, 2600, .010)))
for i, (lo, hi) in enumerate([(1100, 4200), (950, 3700)]):
    S[f'parry_{i+1}'] = mix(.36, 60 + i, (0.85, lambda n, r, lo=lo, hi=hi: crunch(n, r, lo, hi, .040, 120)), (0.9, lambda n, r: thump(n, r, 95, 330, .042)),
        (0.22, lambda n, r: crunch(n, r, 2200, 5600, .075, 160)), (0.10, lambda n, r: grains(n, r, 2000, 5200, .03, .22, 26, .003)))
for i in range(2):
    S[f'thud_{i+1}'] = mix(.42, 70 + i, (1.0, lambda n, r: thump(n, r, 40, 140, .075)), (0.80, lambda n, r: crunch(n, r, 300, 1700, .050, 60)), (0.30, lambda n, r: grains(n, r, 700, 3600, .02, .30, 46, .007)))
S['break_1'] = mix(1.05, 80, (1.0, lambda n, r: thump(n, r, 36, 120, .20)), (0.8, lambda n, r: crunch(n, r, 160, 1200, .16, 30)),
    (0.45, lambda n, r: grains(n, r, 250, 1700, .03, .75, 60, .014)), (0.35, lambda n, r: crunch(n, r, 1200, 3800, .02)))
for i in range(2):
    S[f'hurt_{i+1}'] = mix(.30, 90 + i, (1.0, lambda n, r: thump(n, r, 55, 190, .055)), (0.6, lambda n, r: crunch(n, r, 220, 950, .040, 60)))

def report(name, y):
    t = np.arange(len(y)) / SR; e = np.cumsum(y ** 2); e /= e[-1]
    Y = np.abs(np.fft.rfft(y * np.hanning(len(y)) if len(y) < 1 else y, 65536)) ** 2; f = np.fft.rfftfreq(65536, 1 / SR)
    cen = (Y * f).sum() / Y.sum(); low = Y[(f < 250)].sum() / Y.sum(); hi = Y[f > 6000].sum() / Y.sum()
    # 有没有音高：自相关在 40–2000 Hz 里最高的峰（纯音接近 1，噪声很低）
    z = y - y.mean(); a = np.fft.irfft(np.abs(np.fft.rfft(z, 1 << 17)) ** 2)[: SR // 40]; a /= a[0]
    k = SR // 2000; mi = np.argmax(a[k:] < 0) + k; pk = a[mi:].max()
    first = np.argmax(np.abs(y) > 0.25 * np.abs(y).max()) / SR * 1000
    print(f'{name:9s} {len(y)/SR:.2f}s  {first:5.1f}ms 就响  中心 {cen:5.0f}Hz  250 以下 {low*100:3.0f}%  6k 以上 {hi*100:4.1f}%  音高感 {pk:.2f}')

for k, y in S.items():
    w = wave.open(f'{out}/{k}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()); w.close(); report(k, y)
open(f'{out}/.gdignore', 'w').close()
