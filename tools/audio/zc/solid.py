"""硬东西和软东西：石头地、鞋底、布、皮、铁、铜。都是一下一下撞出来、磨出来的，不用录音。"""
from .water import *
def unit(x, ms=10):
    """按最响的那 10 毫秒归一，后面用分贝摆高低"""
    k = smp(ms / 1e3); e = np.convolve(x * x, np.ones(k) / k, 'same'); return x / np.sqrt(e.max() + 1e-20)
def push(n, tr, td, t0=0., p=1.6):
    """踩下去的力：tr 秒压到顶，td 秒松开"""
    t = np.arange(n) / FS - t0; return np.where(t < 0, 0, np.where(t < tr, np.sin(np.pi / 2 * np.clip(t / tr, 0, 1)) ** p, np.exp(-np.maximum(t - tr, 0) / td)))
GF = np.array([58., 91, 137, 205, 310, 465, 700, 1050, 1580, 2400]); GT = 6.5 / GF          # 压在泥里的石头不会响，晃六七下就停
def thud(rng, tr, td, low=0., bright=0., dur=.4, size=1.):
    """脚跟砸在压实的青石板上：石头、地、腿一起"咚"一下。tr 越短越硬越亮；low、bright 是每倍频程往哪边歪（分贝）"""
    n = smp(dur); F = push(n, tr, td); x = np.diff(F, prepend=0.) * FS * tr; f = GF * size * rng.uniform(.93, 1.08, 10); a = 10 ** ((low * np.log2(310 / GF) * (GF < 310) + bright * np.log2(GF / 310) * (GF >= 310)) / 20) * rng.uniform(.7, 1.2, 10); return modes(x, f, GT * rng.uniform(.85, 1.2, 10), a / f ** .0)
def grit(rng, times, amps, w=6e-5, dur=.5, spread=1.8):
    """鞋底碾过砂粒和石头的毛面：每一粒一个小尖拍"""
    fs = FS * 2; n = int(dur * fs); y = np.zeros(n); tt = np.arange(n) / fs
    for t, a in zip(times, amps):
        c = w * rng.lognormal(0, np.log(spread)) ; i0, i1 = max(0, int((t - 5 * c) * fs)), min(n, int((t + 5 * c) * fs) + 2)
        if i1 > i0: u = (tt[i0:i1] - t) / c; y[i0:i1] -= a * u * np.exp(.5 - u * u / 2)
    return soxr.resample(y, fs, FS, 'VHQ')
def swept(rng, n, dens): return np.nonzero(rng.random(n) < dens / FS)[0] / FS          # 按密度随机撒点（每秒几粒）
def rub(rng, dur, lo, hi, vel, grain=60., rough=.8):
    """布蹭布、布蹭腿：噪声的粗细跟着快慢走，里头一簇一簇的，不是平的沙沙声。vel 是 0 到 1 的快慢曲线（函数，吃 0..1 的进度）"""
    n = smp(dur); u = np.arange(n) / n; v = np.clip(vel(u), 0, None); y = np.zeros(n); edges = np.geomspace(lo, hi, 5)
    for a, b in zip(edges[:-1], edges[1:]): y += bp(rng.standard_normal(n), a, b, 2) * np.exp(wander(rng, n, grain, rough) + wander(rng, n, grain * .23, rough * .7)) * (a / lo) ** -.35
    return y * v ** 1.3
def bell(c, w): return lambda u: np.exp(-.5 * ((u - c) / w) ** 2)
def creak(rng, dur=.14, f0=70., f1=150., base=620., jit=.12):
    """上过蜡的旧皮子拧一下：黏住、滑开、又黏住，一连串小噼啪"""
    n = smp(dur + .05); x = np.zeros(n); t = .002
    while t < dur:
        u = t / dur; f = f0 + (f1 - f0) * np.sin(np.pi * u) ** .8; x[smp(t)] += np.sin(np.pi * u) ** .9 * rng.uniform(.4, 1.) ; t += rng.normal(1, jit) / f
    x = lp(x, 5200, 1); s = base * np.array([1, 1.62, 2.47, 3.7, 5.3]) * rng.uniform(.93, 1.08, 5); return modes(x, s, np.array([.022, .018, .013, .009, .006]) * rng.uniform(.8, 1.3, 5), np.array([1, .9, .75, .45, .25]) * rng.uniform(.6, 1.2, 5))
PLATE = np.array([1, 1.51, 1.98, 2.44, 3.02, 3.71, 4.35, 5.2, 6.4, 7.7])
def plate(rng, x, f0, t60=.06, dull=1.):
    """一片贴着皮子的铁甲：有铁味，但响不起来"""
    f = f0 * PLATE * rng.uniform(.97, 1.03, 10); return modes(x, f, t60 * (f0 / f) ** (.55 * dull) * rng.uniform(.7, 1.25, 10), rng.uniform(.4, 1, 10) * (f0 / f) ** (.35 * dull), tail=.0)
def clatter(rng, dur, hits, f0s, t60=.06, w=1.6e-4, dull=1.):
    """几片甲互相磕：hits 是 [(秒, 轻重)]"""
    y = np.zeros(smp(dur))
    for f0 in f0s:
        p = np.zeros(smp(dur))
        for (t, a) in hits:
            q = t + abs(rng.normal(0, .004)); c = w * rng.uniform(.7, 1.5); k = np.arange(-6, 7) / FS; i = smp(q)
            if 6 < i < len(p) - 8 and rng.random() < .8: p[i - 6:i + 7] += a * rng.uniform(.4, 1.) * np.exp(-.5 * (k / c) ** 2)
        y += plate(rng, np.diff(p, prepend=0.), f0 * rng.uniform(.95, 1.06), t60, dull)
    return y
def fizz(rng, dur, t, a, rm=1.6, sg=.45, lo=.45, hi=7., grow=.8, rise=(.0, .16), short=1.):
    """一团气泡：t 各自什么时候冒，a 各自多响；rm 是中等大小（毫米），越大声音越低。踩水、泼墨都靠它"""
    n = smp(dur); y = np.zeros(n); r = np.clip(rng.lognormal(np.log(rm), sg, len(t)), lo, hi)
    for i in range(len(t)):
        q = r[i] * 1e-3; d = (.13 / q + .0072 * q ** -1.5) * short * rng.uniform(.9, 1.6); k = smp(t[i])
        if 0 <= k < n - 8: ringing(y, k, 3260. / r[i], d, rng.uniform(*rise) * d, a[i] * (r[i] / rm) ** grow * rng.choice([-1, 1]), FS)
    return y
def hide(rng, dur=.16, k=4, lo=95, hi=850):
    """旧皮子跟着身子折一下：几下没规律的闷响，外面一层干涩的摩擦。录音里的皮子就是这样，没有"吱呀"的调子"""
    n = smp(dur + .06); y = .34 * unit(rub(rng, dur + .06, 1100, 9500, bell(rng.uniform(.3, .6), .2), 65, .95)[:n], 20); c = rng.uniform(.15, .7) * dur
    for i in range(rng.poisson(k) + 2):
        m = smp(.07); a = rng.uniform(lo, lo * 2.2); put(y, unit(bp(rng.standard_normal(m), a, rng.uniform(.5, 1) * hi, 1) * push(m, rng.uniform(.0012, .005), rng.uniform(.004, .013)), 6), max(.002, rng.normal(c, dur * .28)), rng.gamma(2., .22))
        if rng.random() < .5: put(y, unit(bp(rng.standard_normal(smp(.01)), 1500, 7000, 1) * push(smp(.01), .0004, .0012), 2), max(.002, rng.normal(c, dur * .3)), rng.uniform(.1, .5))
    return y
def cloth(rng, dur, heavy=0., c=.4):
    """布跟着腿走：外面是摩擦，里头有一点布兜风的闷响；heavy 越大布越厚越湿"""
    n = smp(dur); y = unit(rub(rng, dur, 1000 - 550 * heavy, 7500 - 3200 * heavy, bell(c, .16), 75, .85), 20); m = bp(rng.standard_normal(n), 65, 420, 1) * np.exp(wander(rng, n, 28, .8)) * bell(c, .13)(np.arange(n) / n); return y + (.35 + .75 * heavy) * unit(m, 20)
