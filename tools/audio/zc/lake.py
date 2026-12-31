"""一大片静水：雨落在水面上，边上的石头底下水一下一下轻轻地晃。给崖脚那一带挨着水的房间垫在雨底下。"""
from .foes import *
from .room import *
def dimple(rng, D, dur=.075):
    """一滴掉进深水里：水面软软地"嗒"一下，凹下去的坑合上，大一点的滴子兜住一个气泡，"啵"。没有石头那种脆的"""
    v = fall_speed(D); A = D * v ** 3 / (2.5 * 7.4 ** 3); fs = FS * HI; y = soxr.resample(splat(rng, D, v, 2.6, int(dur * fs), fs, .8) * A * .30, fs, FS, 'VHQ'); m = rng.poisson(5 * (D / 2.5) ** 1.2); t = rng.gamma(1.8, .0030 * (D / 2.5) ** .5, m) + .0006
    for q in t: bubble(y, q, np.clip(rng.lognormal(np.log(.72), .34), .42, 1.7), .085 * A * rng.exponential(1.) * rng.choice([-1, 1]), .05)
    if rng.random() < np.clip((D - 1.7) / 1.5, 0, .82):
        r = np.clip(rng.lognormal(np.log(.72 + .40 * D), .26), .9, 4.6); q = .004 + rng.gamma(2, .0045); bubble(y, q, r, .60 * A ** .65 * rng.uniform(.35, 1.), rng.uniform(.05, .20))
        if rng.random() < .3: bubble(y, q + .004 + rng.gamma(2, .005), r * rng.uniform(.45, .75), .28 * A ** .65 * rng.uniform(.2, 1.), .12)
    return fade(y, 0, .006)
class Lake:
    """一把各不相同的落水的雨滴，给 rain.ring 用（顶着"水洼"那个名字，远近照水的算法走）"""
    def __init__(s, rng, k=110, dur=.06):
        N = smp(dur); s.k = k; s.K = np.zeros((len(BINS) * k, N), np.float32)
        for b, (a, c) in enumerate(BINS):
            for j in range(k): s.K[b * k + j] = dimple(rng, rng.uniform(a, c), dur + .01)[:N]
def swell(rng, w=1., dur=2.2):
    """一道很小的水涌到石头跟前：慢慢拱上来，收得比起来快；水声靠一大把大小不一的气泡，挤在漫上来的那一会儿，沙沙的只垫一点。w 是大小。
    一上来就响、再慢慢散掉的，单放像爆炸，垫着雨像海浪"""
    n = smp(dur); t = np.arange(n) / FS; T = rng.uniform(.85, 1.15); a, b = rng.uniform(.30, .44), rng.uniform(.16, .24); e = np.exp(-.5 * ((t - T) / np.where(t < T, a, b)) ** 2)
    y = .55 * unit(bp(rng.standard_normal(n), 130, 420, 1) * np.exp(wander(rng, n, 9., .5)) * e, 40) + .32 * unit(bp(rng.standard_normal(n), 420, 1200, 1) * np.exp(wander(rng, n, 17., .7)) * e ** 1.4, 40); g = np.zeros(n)
    for q in rng.normal(T - .05, .26, 9 + rng.poisson(12 * w)):
        r = np.clip(rng.lognormal(np.log(3.9 * w ** .3), .42), 1.6, 9.)
        if .05 < q < dur - .12: bubble(g, q, r, min(rng.exponential(1.), 2.) * (4. / r) ** .3 * rng.choice([-1, 1]), rng.uniform(.02, .14))
    return fade(y + 1.25 * unit(g, 40), .05, .15)
def glug(rng, w=1., dur=1.9):
    """石头缝里兜住的气往上冒：两三串，每串几个气泡挨着，一串比一串小"""
    n = smp(dur); t = np.arange(n) / FS; g = np.zeros(n); z = np.zeros(n); q = rng.uniform(.25, .45)
    for s in range(2 + rng.poisson(.9)):
        r0 = np.clip(rng.lognormal(np.log(5.2 * w ** .3), .25), 3., 9.) * .82 ** s; z += np.exp(-.5 * ((t - q - .07) / .075) ** 2) * .8 ** s
        for j in range(3 + rng.poisson(3 * w)): bubble(g, min(q + rng.gamma(2., .026) + .018 * j, dur - .12), np.clip(r0 * rng.lognormal(-.10 * j, .22), 1.3, 9.), rng.uniform(.35, 1.) * .86 ** j * .8 ** s, rng.uniform(.03, .16))
        q += rng.uniform(.22, .48)
        if q > dur - .4: break
    return fade(unit(g, 40) + .42 * unit(bp(rng.standard_normal(n), 140, 900, 1) * np.exp(wander(rng, n, 16., .6)) * z, 40), .03, .12)
