"""地图那张白蜡纸：摊开、整张铺开、翻到另一处、合上。比菜单那几声大一张、脆一点；墨洇过来的时候带一点水渗进纸里的声音。贴着耳朵，不带回声。"""
from .around import *
from .around import _lay, _dry

def lobes(t, L): return sum(a * np.exp(-.5 * ((t - c) / np.where(t < c, w, w * 1.5)) ** 2) for c, w, a in L)
def waxed(rng, dur, L, m=20, fine=30, crisp=1., big=1.):
    """一大张上过蜡的薄纸被扯开：纸面自己蹭，折痕一条一条绷开，蜡皮跟着裂出细细的响，纸兜住一口气"呼"地一鼓"""
    n = smp(dur); t = np.arange(n) / FS; e = lobes(t, L); c = np.cumsum(e ** 1.2); c /= c[-1]; pick = lambda k: np.sort(np.interp(rng.random(k), c, t)); ok = lambda s: s[(s > .003) & (s < dur - .02)]
    y = lp(bp(rng.standard_normal(n), 1700, 8200, 1), 11500, 2) * np.exp(wander(rng, n, 230, .7) + wander(rng, n, 30, .5)) * e ** 1.2
    s = ok(pick(m)); k = snaps(rng, dur, s, rng.lognormal(0, .6, len(s)), 1700, 6500, (.0012, .0040), (1.7e-5, 4.2e-5)); s = ok(pick(fine)); f = snaps(rng, dur, s, rng.lognormal(0, .6, len(s)), 3200, 9000, (.0012, .0032), (1.3e-5, 2.6e-5))
    b = bp(rng.standard_normal(n), 130, 620, 1) * np.exp(wander(rng, n, 46, .6)) * e ** 1.7; return unit(y, 25) + .42 * crisp * unit(k, 6) + .24 * crisp * unit(f, 6) + .20 * big * unit(b, 25)
def seep(rng, dur, t0, sp, m, a0, a1, big=1.1):
    """墨洇进纸里：零零星星几颗小湿点，从 a0 那边一路走到 a1 停住。别用一片水声垫着，一垫就像爆炸的尾巴"""
    n = smp(dur); q = np.sort(t0 + rng.gamma(2., sp / 2, m)); q = q[q < dur - .08]; a = rng.gamma(1.6, .6, len(q)); y = np.zeros((n, 2)); g = np.minimum((np.arange(len(q)) * 4) // max(len(q), 1), 3)
    for i in range(4):
        if (g == i).any(): put(y, spat(fizz(rng, dur, q[g == i], a[g == i], big, .5, grow=.2), a0 + (a1 - a0) * i / 3, -14, 1.4), 0.)
    return y / (np.sqrt(np.convolve((y ** 2).mean(1), np.ones(smp(.02)) / smp(.02), 'same').max()) + 1e-12)
def pat(rng, lo=130, hi=760, up=.004, td=.016): n = smp(.13); return unit(bp(rng.standard_normal(n), lo, hi, 1) * push(n, up, td), 8)

def _both(n, L, wet, g, parts, th=-54):
    """_dry 之外再叠一层已经摆好方位的湿点子"""
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()}); parts['seep'] = wet * G(g)
    return trim(mix2(n, L.values()) + wet[:n] * G(g), th)
def t_open(rng, parts=None):
    """摊开：指头先一捻，"唰啦"扯开，再绷平一折；墨从右手边洇过来，到走过的地方停住"""
    D = 1.05; n = smp(D); L, z, add = _lay(rng, n, 0.); j = rng.uniform(.92, 1.1); add('sheet', unit(waxed(rng, D, ((.030, .014, .30), (.115 * j, .040, 1.), (.235 * j, .046, .55), (.37 * j, .070, .15)), 40, 50), 20), 0, -4, -20, 1.2)
    add('pat', z(pat(rng), .27 * j), -14, 6, -28, 1.2); return _both(n, L, seep(rng, D, .13, .24, 10, 48, 4), -12, parts)
def t_wide(rng, parts=None):
    """整张铺开：再扯两折，"呼啦——啪"，比头一下大，纸角落在桌上"""
    D = 1.15; n = smp(D); L, z, add = _lay(rng, n, 0.); j = rng.uniform(.92, 1.1); add('sheet', unit(waxed(rng, D, ((.085 * j, .038, .75), (.225 * j, .048, 1.), (.40 * j, .080, .22)), 52, 66, 1., 2.0), 20), 0, 4, -20, 1.2)
    add('pat', z(pat(rng, 110, 640, .003, .018), .315 * j), -9, -8, -28, 1.2); return _both(n, L, seep(rng, D, .30, .26, 12, -44, 40, 1.3), -13, parts)
def t_turn(rng, parts=None):
    """翻到另一处：手掌推着蜡纸滑过去一截，"唰"，轻的"""
    D = .42; n = smp(D); L, z, add = _lay(rng, n, 0.); j = rng.uniform(.9, 1.12); add('sheet', unit(waxed(rng, D, ((.065 * j, .034, 1.), (.145 * j, .038, .45)), 9, 14, .6, .7), 20), 0, 4 * rng.choice([-1, 1]), -20, 1.2); return _dry(n, L, parts, -50)          # 偏得多了，两只耳朵合成一声会缺一块
def t_back(rng, parts=None):
    """合上：顺着折痕折回去，"唰——噗"。两下一样重就像按相机快门"""
    D = .62; n = smp(D); L, z, add = _lay(rng, n, 0.); j = rng.uniform(.92, 1.1); add('sheet', unit(waxed(rng, D, ((.062 * j, .030, 1.), (.148 * j, .042, .42)), 18, 22, .8, .8), 18), -1, 4, -22, 1.2); add('pat', z(pat(rng, 120, 700, .004, .018), .180 * j), -3, -4, -28, 1.2); return _dry(n, L, parts)
MAPS = {'map_open': (t_open, '20_地图/摊开', 3, 18, .115, 'paper'), 'map_wide': (t_wide, '20_地图/整张铺开', 3, 20, .225, 'paper'), 'map_turn': (t_turn, '20_地图/翻到另一处', 4, 9, .065, 'paper'), 'map_back': (t_back, '20_地图/合上', 3, 13, .055, 'paper')}
