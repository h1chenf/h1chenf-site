"""选档那一页：夜里，人站在雨里，隔着三扇窗看。空的那扇，灯在里头点上；清掉一个，灯在里头给捻灭；挑定了，全黑里只剩一点火，挪到他身边那盏灯上。
窗里的两声隔着一层窗纸：低的不挡，越高挡得越多。挪过来的那一点火就在耳朵边上，不隔东西。"""
from .around import *
from .foes import _fin, _slide
from .body import _lay
from .room import through

def pane(x, k=1.):
    """隔着一扇糊了纸的窗。k 越大隔得越实"""
    n = len(x); y = np.r_[x, np.zeros((smp(.12),) + x.shape[1:])]; y = y if y.ndim == 2 else y[:, None]; y = through(y, [(20, 0), (300, 0), (900, -2.5 * k), (2200, -6 * k), (4500, -11 * k), (9000, -19 * k), (16000, -30 * k)]); return y[:n] if x.ndim == 2 else y[:n, 0]
def latch(rng, w=1.):
    """手底下的一下：木闩轻轻一拨"""
    n = smp(.16); return unit(board(rng, n, .0006, .0026, 330 * rng.uniform(.92, 1.10), .36, -.4), 5) * w + .35 * unit(np.r_[tap(rng, 4, 1.1e-4, .0016, .06), np.zeros(n)][:n], 3)
def s_kindle(rng, parts=None):
    """窗里的灯点上：木闩一拨，灯芯"噼"地接上火，火苗"呼"地起来，扑扑两下站稳。比他自己伸手点的那盏小、闷"""
    D = 1.05; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); T = .165; q = np.r_[.050, .085 + np.sort(rng.gamma(1.8, .045, 2)), rng.uniform(.42, .8, 1)]
    e = np.where(t < T, np.sin(np.pi / 2 * np.clip((t - .045) / (T - .045), 0, 1)) ** 2., .30 + .70 * np.exp(-(np.maximum(t - T, 0) / .11) ** 1.25)) * np.clip((D - .1 - t) / .75, 0, 1) ** 1.3; e = e * (1 - .75 * np.abs(np.sin(np.pi * (t - T) * rng.uniform(7., 8.5))) ** 1.4 * np.clip((t - T) / .03, 0, 1)); f = 460 + 1200 * np.exp(-((t - T + .03) / .09) ** 2)
    add('latch', z(latch(rng), .003), -5, 0, -26, 1.2); add('spit', pane(unit(spit(rng, D, q, np.r_[1., rng.uniform(.25, .5, 2), .15], 1900, 5600), 4), .8), -6, 0, -8, 1.5, False)
    add('bloom', pane(unit(flicker(rng, n, e, 200, 800, 15., .62), 40), .5), -6, 0, -10, 1.5); add('breath', pane(unit(_slide(rng.standard_normal(n), f, 1.3, FS) * np.exp(wander(rng, n, 34, .42)) * e ** 1.3, 40), .5), 3, 0, -6, 1.5)
    add('hiss', pane(unit(bp(rng.standard_normal(n), 2600, 9500, 1) * np.exp(wander(rng, n, 260, .4)) * np.exp(-.5 * ((t - .11) / .06) ** 2), 25), .5), -10, 6, -2, 1.5, False)
    return _fin(rng, n, L, T, 0., .02, 1.4, -20, .26, 2600, -54, parts)
def s_out(rng, parts=None):
    """窗里的灯捻灭：湿手指慢慢捏拢，"嘶——"越来越紧，一下断了，火苗"噗"地没了。后头不留东西，只剩雨。
    那一口"嘶"不能一上来就响、再慢慢散掉，在雨里那样听着是放烟花；要慢慢起、一下收"""
    D = .60; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); a = .010; T = .165 * rng.uniform(.9, 1.12); u = np.clip((t - a) / (T - a), 0, 1)
    h = u ** 1.5 * np.where(t < T, 1., np.exp(-np.maximum(t - T, 0) / .007)); add('latch', z(latch(rng, .8), .003), -7, 0, -26, 1.2)
    y = _slide(rng.standard_normal(n), 2700 + 2100 * u, 1.7, FS) * np.exp(wander(rng, n, 420, .28) + wander(rng, n, 42, .22)) * h
    add('hiss', pane(unit(hp(y, 1100, 1), 20), .45), 0, 0, -10, 1.5, False); e = np.clip((t - T + .006) / .010, 0, 1) * np.exp(-np.maximum(t - T - .004, 0) / .034); add('puff', pane(unit(bp(rng.standard_normal(n), 130, 560, 1) * np.exp(wander(rng, n, 40, .3)) * e, 12), .6), -5, 0, -12, 1.5)
    return _fin(rng, n, L, .16, 0., .012, 1.4, -26, .18, 2600, -54, parts)
def s_ember(rng, parts=None):
    """全黑里那点火挪过来：火苗被风带得往后倒，"呼——"地一道，挪到了，"噼"地接上他身边那盏灯，站直。二十四格走完，中间最快。
    试过一兜一兜地抖，隔得匀了像机关枪；要一整道，只在里头微微地颤"""
    D = 1.0; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); u = np.clip(t / .43, 0, 1); v = (4 * u * (1 - u)) ** 1.6; w = .20 * np.clip((t - .30) / .14, 0, 1) * np.clip((D - .08 - t) / .45, 0, 1) ** 1.2; e = v + w
    f = 340 + 950 * v * rng.uniform(.85, 1.15); s = np.exp(wander(rng, n, 24, .35) + wander(rng, n, 11, .22))
    add('sweep', unit(_slide(rng.standard_normal(n), f, 1.5, FS) * s * e, 40), 0, -10, -6, 1.); add('low', unit(bp(rng.standard_normal(n), 120, 420, 1) * np.exp(wander(rng, n, 17, .4)) * e, 40), -6, 0, -8, 1.)
    add('edge', unit(bp(rng.standard_normal(n), 1800, 6500, 1) * np.exp(wander(rng, n, 180, .45)) * v ** 1.6, 30), -9, 10, -2, 1., False)
    add('spit', unit(spit(rng, D, np.r_[.430, .430 + np.sort(rng.gamma(1.7, .035, 2)), rng.uniform(.64, .85, 1)], np.r_[1., rng.uniform(.25, .5, 2), .2], 2000, 6000), 4), -14, 0, -8, 1., False)
    return _fin(rng, n, L, .215, 0., .02, 1., -26, .22, 2600, -54, parts)
SLOTS = {'menu_kindle': (s_kindle, '19_菜单/窗里点灯', 3, 24, .165, 'fire'), 'menu_out': (s_out, '19_菜单/窗里灭灯', 3, 16, .16, 'fire'), 'menu_ember': (s_ember, '19_菜单/只剩一点火', 3, 14, .215, 'fire')}
