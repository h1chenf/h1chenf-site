"""主角和周围那些还没声音的：拔刀收刀、影穿、擦着刀躲开、起跳、点灯和灯火、翻窗、木地板上的脚步、菜单，还有崖边的风、桥下的水。
每个函数返回立体声；最要紧的那一刻在第几秒，写在最底下 AROUND 那张表里。规矩照旧：料子自己弄出来的声音，没有旋律，没有提示音。"""
from .foes import *
from .foes import _fin, _slide
from .body import _lay
from .clang import edge
from .room import *

# ================= 几样新料子 =================
def shiver(rng, e, ring=.16, L=.8, lo=1600, hi=13000, knee=3000., tilt_=2.5):
    """刀身被皮子、被手带得自己轻轻颤：一大把挨得很密的调子，用蹭出来的噪声去推。听得出是铁，听不出音高。e 是推它的劲（跟声音一样长）"""
    W, d, _, rad = edge(rng, L=L * rng.uniform(.97, 1.03), th=.0060, ring=ring, tilt_=tilt_, knee=knee, hold=.4, hi=.3, split=1, jit=.05); x = bp(rng.standard_normal(len(e)), lo, hi, 1) * np.exp(wander(rng, len(e), 260, .4)) * e; return lp(modes(x, W / 2 / np.pi, 6.9 / d, rad * rng.choice([-1, 1], len(W))), 8500, 1)
def drawn(rng, n, e, f0=1500., f1=3400., q=1.1, k=150., rough=.45, low=.35):
    """刀面贴着皮子抽过去："嚓"。越快越亮。e 是 0 到 1 的快慢"""
    f = np.clip(f0 + (f1 - f0) * e, 200, 14000); return unit(lp(_slide(rng.standard_normal(n), f, q, FS), 7500, 1) * np.exp(wander(rng, n, k, rough) + wander(rng, n, 34, .25)) * e ** 1.25, 15) + low * unit(bp(rng.standard_normal(n), 420, 1500, 1) * np.exp(wander(rng, n, 90, .5)) * e ** 1.6, 15)
def palm(rng, w=1.):
    """手掌握上缠着绳的刀柄："噗"地一小下，没有脆的"""
    n = smp(.10); return unit(bp(rng.standard_normal(n), 180, 1300 * w, 1) * push(n, .0022, .010) * np.exp(wander(rng, n, 240, .5)), 6) + .5 * unit(modes(np.diff(push(n, .0015, .004), prepend=0.), np.array([210., 340, 560]) * rng.uniform(.92, 1.08, 3), [.030, .022, .014], [1, .8, .5]), 6)
def board(rng, n, tr=.003, td=.008, f0=150., k=1., bright=0., F=None):
    """踩在楼板上：板子两头搁着、底下是空的。"笃"一下，板子跟着闷响，几十毫秒就停"""
    F = push(n, tr, td) if F is None else F; x = np.diff(F, prepend=0.) * FS * tr; f = f0 * np.array([.62, 1, 1.57, 2.31, 3.2, 4.4, 6.1, 8.6, 12.]) * rng.uniform(.93, 1.08, 9); T = np.array([.075, .066, .056, .043, .031, .021, .014, .009, .006]) * k * rng.uniform(.8, 1.25, 9)
    return modes(x, f, T, np.array([.45, 1, .95, .80, .60, .42, .28, .18, .10]) * 10 ** (bright * np.log2(f / f0) / 20) * rng.uniform(.7, 1.2, 9))
def groan(rng, dur=.18, m=4, base=820., th=.8):
    """老木板吃着劲错开："咯、咯咯"，隔开的三五下，一下比一下紧，听得出是木头。试过连着抖的，一密就像放屁"""
    n = smp(dur + .09); x = np.zeros(n); g = np.cumsum(np.r_[0, rng.uniform(.6, 1.4, m - 1) * np.linspace(1.35, .65, m - 1)]) if m > 1 else np.zeros(1); t = .003 + g / max(g[-1], 1e-6) * dur * .85; a = rng.uniform(.35, 1., m) * np.interp(np.arange(m), [0, (m - 1) * .6, m], [.6, 1, .7]); y = np.zeros(n)
    for q, b in zip(t, a):
        k = smp(.07); f = base * rng.uniform(.88, 1.14) * np.array([.52, 1, 1.63, 2.45, 3.7, 5.3]); w = np.diff(push(k, .00022, .0007), prepend=0.); put(y, modes(w, f, np.array([.020, .017, .013, .009, .006, .004]) * rng.uniform(.8, 1.3, 6), np.array([.5, 1, .8, .55, .4, .25]) * rng.uniform(.6, 1.3, 6) * rng.choice([-1, 1], 6)), q, b)
    e = np.interp(np.arange(n) / FS, [0, dur * .5, dur, dur + .06], [0, 1, .4, 0]); return unit(y, 6) + .16 * th * unit(bp(rng.standard_normal(n), 700, 3400, 1) * np.exp(wander(rng, n, 150, .8)) * e, 20)
def paper(rng, dur=.26, lobes=((.10, .035, 1.), (.17, .030, .6)), stiff=1., m=16):
    """一张厚麻纸：翻起来先绷后松，"唰、啪嗒"，纸面的摩擦里夹着几下脆折"""
    n = smp(dur); t = np.arange(n) / FS; e = sum(a * np.exp(-.5 * ((t - c) / np.where(t < c, w, w * .7)) ** 2) for c, w, a in lobes); y = lp(bp(rng.standard_normal(n), 1100, 6500, 1), 9500, 2) * np.exp(wander(rng, n, 170, .7) + wander(rng, n, 40, .5)) * e; q = rng.choice(len(lobes), m, p=np.array([l[2] for l in lobes]) / sum(l[2] for l in lobes)); s = np.array([rng.normal(lobes[i][0], lobes[i][1]) for i in q]); s = s[(s > .004) & (s < dur - .02)]
    k = snaps(rng, dur, s, rng.lognormal(0, .7, len(s)), 1300, 5200, (.0025, .007), (2.2e-5, 6e-5)); b = bp(rng.standard_normal(n), 160, 900, 1) * np.exp(wander(rng, n, 60, .6)) * e; return unit(y, 25) + .55 * stiff * unit(k, 6) + .30 * unit(b, 25)
def flicker(rng, n, e, lo=70, hi=420, rate=13., deep=.55):
    """火苗抖：一股热气一兜一兜地往上顶，"扑、扑扑"。e 是火有多大"""
    a = np.clip(1 + deep * wander(rng, n, rate, 1.) + .25 * wander(rng, n, rate * 2.3, 1.), .05, None); return bp(rng.standard_normal(n), lo, hi, 1) * a * e
def spit(rng, dur, t, a=None, lo=1500, hi=5200):
    """灯芯里的油星子爆一下"""
    t = np.atleast_1d(t); a = np.ones(len(t)) if a is None else a; return snaps(rng, dur, t, a, lo, hi, (.004, .010), (1.8e-5, 4.2e-5))

# ================= 刀：没有整根鞘，背上只有一片托刀的薄皮，刃那边敞着 =================
def b_draw(rng, T=.20, parts=None):
    """没人催的时候拔：左手拽一把背带，刀顺着皮子往上蹿，手搭上柄的那一刻在 T，再从头顶上慢慢绕到身前"""
    D = .92; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); a = 3
    s = smp(.18); add('strap', z(unit(hide(rng, .12, 3, 110, 800), 8), T - .145), -11, -20, -6, 1.4); e = np.exp(-.5 * ((t + .055) / np.where(t < -.055, .030, .024)) ** 2); add('rub', unit(drawn(rng, n, e, 1200, 3000, 1.1, 150, .30), 15), -3, a, 14, 1.3)
    g = .55 * e + np.where(t > 0, np.sin(np.pi * np.clip(t / .21, 0, 1)) ** 1.3 * .75, 0); add('blade', unit(shiver(rng, g, .07, lo=1200, knee=2200., tilt_=1.), 15), -11, a, 18, 1.2, False); h = np.where(t > 0, np.sin(np.pi * np.clip(t / .20, 0, 1)) ** 1.2, 0); add('slip', unit(drawn(rng, n, h, 1500, 3400, .9, 90, .22), 20), -9, a, 18, 1.3)
    add('palm', z(palm(rng), T), -8, a, 10, 1.3); add('air', unit(hp(sleeve(rng, D, T + .33, .085, .1), 220, 1), 25), -19, -a, 4, 1.4); return _fin(rng, n, L, T, 0., .02, 1.3, -18, .28, 3600, -56, parts)
def b_quick(rng, T=.016, parts=None):
    """按了攻击、架刀才抽：手一搭上就走，"嚓"，越抽越快越亮，六十几毫秒抽完；刀尖脱开皮子那一下，刀身自己细细地颤一口气，"锵"的尾巴"""
    D = .60; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); a = 3; up = .065
    e = np.clip(1 + t / .012, 0, 1) ** 2 * np.where(t < up, .30 + .70 * np.clip(t / up, 0, 1) ** 1.3, np.exp(-np.maximum(t - up, 0) / .017)); add('rub', unit(hp(drawn(rng, n, e, 1900, 4600, 1., 300, .9, .12), 800, 1), 8), 0, a, 14, 1.3); add('blade', unit(shiver(rng, e, .10, lo=1200, knee=2400., tilt_=1.), 10), -18, a, 16, 1.2, False)
    g = np.exp(-.5 * ((t - up) / .005) ** 2); add('free', unit(shiver(rng, g, .22, lo=1500, knee=2600., tilt_=1.5), 8), -11, a, 18, 1.2, False); add('edge', z(unit(shear(rng, .034, 7000, 5200, 2.4e-5, 3.4e-5, .4), 6), T + up - .014), -18, -a, 10, 1.3)
    add('palm', z(palm(rng, 1.3), T - .004), -13, a, 10, 1.3); add('strap', z(unit(hide(rng, .07, 2, 130, 900), 6), T + .004), -15, -20, -8, 1.4); add('air', unit(hp(sleeve(rng, D, T + .080, .026, .1), 180, 1), 15), -13, -a, 4, 1.4); return _fin(rng, n, L, T, 0., .010, 1.5, -18, .28, 4600, -56, parts)
def b_sheathe(rng, T=.012, seat=.267, parts=None):
    """收回背上：刀面往皮子上一贴，手松开，刀顺着自己往下滑，十六格落到底，"嚓——笃"；背带跟着松一下"""
    D = .82; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); a = 3; u = np.clip(t / seat, 0, 1); e = np.where((t > 0) & (t < seat), (4 * u * (1 - u)) ** 1.1 * np.clip((u - .18) / .2, 0, 1), 0)
    add('lay', z(unit(linen(rng, .08, 300, 2400, .006), 4) + .4 * unit(tap(rng, 3, 9e-5, .0015, .08), 2), T), -8, a, 14, 1.3); add('rub', unit(drawn(rng, n, e, 1100, 2900, 1.1, 130, .30), 20), -5, a, 10, 1.3); add('blade', unit(shiver(rng, e, .06, lo=1200, knee=2200., tilt_=.5), 20), -13, a, 12, 1.2, False)
    s = smp(.22); add('seat', z(unit(leather(rng, 205 * rng.uniform(.94, 1.06), .75, .45), 6)[:s] + .28 * unit(modes(np.diff(push(s, .0004, .001), prepend=0.), np.array([1450., 2300, 3650, 5300]) * rng.uniform(.95, 1.06, 4), [.020, .016, .011, .008], [1, .9, .7, .5]), 4), T + seat), -1, a, 8, 1.4); add('strap', z(unit(hide(rng, .13, 3, 100, 700), 8), T + seat + rng.uniform(.06, .10)), -12, -20, -10, 1.4); return _fin(rng, n, L, T, 0., .02, 1.35, -18, .28, 3400, -56, parts)
def b_raise(rng, T=.03, parts=None):
    """刀在手里、举起来架着：袖子一兜，刀身轻轻颤半下"""
    D = .34; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); e = np.exp(-.5 * (t / np.where(t < 0, .013, .024)) ** 2); add('air', unit(sleeve(rng, D, T, .024, .1), 12), 0, -6, 2, 1.4); add('blade', unit(shiver(rng, e, .08, lo=1200, knee=2200., tilt_=1.), 12), -10, 8, 6, 1.2, False); add('palm', z(palm(rng, 1.2), T + .012), -9, 8, -4, 1.3); return _fin(rng, n, L, T, 0., .02, 1.3, -20, .24, 3600, -54, parts)

# ================= 身子：影穿、擦着刀躲开、起跳 =================
def h_dash(rng, tier=0, T=.095, parts=None):
    """影穿：十三格里贴地滑出去一米九。影子就是一阵空心的风，壳越厚，后头拖的东西越多"""
    D = .62; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); w = np.where(t < 0, .046, .052 + .012 * tier); e = np.exp(-.5 * (t / w) ** 2); q = 1 - .10 * tier
    add('air', unit(hp(whoosh(rng, D, T, .050, .046 + .006 * tier, 15 * q * rng.uniform(.93, 1.07), .017 + .003 * tier, 2.2, .40, -11 - 1.5 * tier), [170, 150, 130, 90][tier], 1), 20), 0 - 1.5 * tier, -6 * s, -12, 1.5)
    f = (260 + 420 * np.exp(-np.maximum(t + .06, 0) / .07)) * rng.uniform(.92, 1.08); add('hollow', unit((_slide(rng.standard_normal(n), f, 4., FS) + .5 * _slide(rng.standard_normal(n), f * 2.3, 5., FS)) * np.exp(wander(rng, n, 36, .25)) * e, 25), [-3, -9, -17, -24][tier], 6 * s, -10, 1.4)
    add('dust', z(unit(flakes(rng, D - T, [16, 14, 10, 8][tier], .02, .10), 20), T), [-15, -17, -20, -24][tier], 14 * s, -30, 1.6); v = lambda x: np.exp(-.5 * ((x * D - T - .012) / (.036 + .008 * tier)) ** 2)
    if tier: add('cloth', unit(rub(rng, D, [0, 700, 420, 260][tier], [0, 6200, 4200, 2800][tier], v, 70, .7), 25), [0, -5, -5, -4][tier], -5 * s, -14, 1.5)
    if tier == 1: add('brass', z(lp(unit(clatter(rng, .3, [(.002, 1.), (.05, .4)], [1850, 2630], .030, 1.5e-4, 1.2)), 6500, 1), T - .01), -19, 20 * s, -10, 1.4)
    if tier == 2: add('hide', z(unit(hide(rng, .16, 5, 100, 850), 10), T - .055), -4, -5 * s, -12, 1.5); add('low', unit(bp(rng.standard_normal(n), 80, 300, 1) * np.exp(wander(rng, n, 30, .5)) * e, 25), -7, 0, -20, 1.6)
    if tier == 3:
        add('coat', z(unit(flop(rng, .30, .55, 85, 700, .036), 15), T - .010), 0, -10 * s, -26, 1.6); add('plate', z(unit(lp(clatter(rng, .5, [(.002, 1.), (.045, .6), (.10, .45), (.17, .25)], [225, 338, 480, 660], .080, 4e-4, 1.5), 2800, 1)), T - .035), -8, 8 * s, -14, 1.5); add('low', unit(bp(rng.standard_normal(n), 60, 240, 1) * np.exp(wander(rng, n, 24, .5)) * e, 30), -2, 0, -20, 1.7)
        k = T + .06 + rng.gamma(2., .055, 7); k = k[k < D - .1]; add('drip', unit(spray(rng, D, k, rng.gamma(2., .5, len(k)), .3, .6), 25), -25, 20 * s, -40, 1.8)
    return _fin(rng, n, L, T, 0., .02, 1.35, -17, .30, 3000, -56, parts)
def h_graze(rng, T=.045, parts=None):
    """擦着刀躲开：刃口贴着耳朵边过去，"嘶"地一线，削下来几片影屑；接着四周像憋住了一口气，三分之一秒才松开"""
    D = .85; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); w = whoosh(rng, D, T, .019, .013, 37 * rng.uniform(.95, 1.06), .0026, 4.5, .22, -9)
    for k, az, dt in (('l', -58 * s, -.006), ('r', 52 * s, .008)): add('edge_' + k, unit(np.roll(w, smp(dt)) * np.exp(-.5 * ((t - dt * 1.6) / .022) ** 2), 10), -2, az, 6, 1.1)
    e = np.exp(-.5 * (t / .012) ** 2); add('steel', unit(shiver(rng, e, .10, lo=2400, knee=3000., tilt_=1.), 10), -15, 40 * s, 6, 1.1, False); add('ash', z(unit(flakes(rng, .5, 7, .004, .06, 2600, 9000), 12), T), -15, 34 * s, -10, 1.4)
    u = np.clip(t / .36, 0, 1); h = np.where(t > 0, np.sin(np.pi * u) ** 1.1 * np.exp(-1.2 * u), 0); add('hush', unit(bp(rng.standard_normal(n), 80, 260, 1) * np.exp(wander(rng, n, 9, .25)) * h, 40), -10, 0, -14, 1.6); add('hold', unit(_slide(rng.standard_normal(n), 900 * np.exp(-np.maximum(t, 0) / .16) + 190, 2.2, FS) * h, 40), -13, 0, -8, 1.5); return _fin(rng, n, L, T, .1, .012, 1.4, -17, .34, 4200, -56, parts)
def h_jump(rng, tier=0, T=.020, parts=None):
    """起跳：身上的东西往上一提。脚蹬地那一下另有脚步，这里只管身子。风声自己往高走，光一团噪声像拍手"""
    D = .52; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); pk = T + .062; v = lambda x: np.exp(-.5 * ((x * D - pk) / np.where(x * D < pk, .036, .062 + .008 * tier)) ** 2); e = v(np.arange(n) / n)
    f = np.interp(t, [-.02, .05, .16, .34], [420, 900, 1500, 1100]) * [1.25, 1., .78, .6][tier] * rng.uniform(.92, 1.1); add('air', unit(_slide(rng.standard_normal(n), f, 3., FS) * np.exp(wander(rng, n, 26, .45)) * e, 30), [0, 0, -4, -9][tier], 0, -16, 1.5)
    if tier == 0: add('low', unit(_slide(rng.standard_normal(n), f * .42, 2.2, FS) * np.exp(wander(rng, n, 22, .45)) * e, 30), -3, 0, -16, 1.5)
    if tier:
        add('cloth', unit(rub(rng, D, [0, 620, 360, 230][tier], [0, 4300, 3000, 2300][tier], v, 38, 1.0), 25), [0, -3, -4, -4][tier], -5 * s, -14, 1.5)
        for i, (dt, g) in enumerate(((.03, -3), (.10, -6), (.17, -9))): add(f'flap{i}', z(unit(cloth(rng, .16 + .02 * tier, [0, .1, .3, .6][tier], .35), 20), T + dt * rng.uniform(.85, 1.2)), g + rng.normal(0, 1.), 8 * s * (-1) ** i, -14, 1.5)          # 衣角跟着扑两三下，有了它才不像拍手
    if tier == 1: add('brass', z(lp(unit(clatter(rng, .3, [(.002, 1.), (.06, .4)], [1850, 2630], .030, 1.5e-4, 1.2)), 6500, 1), T + .03), -17, 20 * s, -8, 1.4)
    if tier == 2: add('hide', z(unit(hide(rng, .15, 5, 105, 900), 10), T), 0, -5 * s, -14, 1.5)
    if tier == 3: add('coat', z(unit(flop(rng, .28, .5, 90, 720, .030), 15), T + .030), 0, -8 * s, -24, 1.6); add('plate', z(unit(lp(clatter(rng, .45, [(.002, 1.), (.035, .7), (.08, .45), (.14, .3)], [235, 352, 498, 690], .080, 4e-4, 1.5), 2800, 1)), T + .004), -5, 8 * s, -14, 1.5); add('heave', unit(bp(rng.standard_normal(n), 65, 260, 1) * e, 30), -4, 0, -26, 1.7)
    return _fin(rng, n, L, T, 0., .02, 1.3, -18, .28, 3000, -56, parts)

# ================= 灯：一根灯芯、一盏油 =================
def l_light(rng, parts=None):
    """点着：灯芯"噼"地接上火，火苗"呼"地窜起来，扑扑抖几下，慢慢站稳。抖得浅了就像爆炸、像浪头，得一兜一兜地抖"""
    D = 1.25; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); q = np.r_[.012, .05 + np.sort(rng.gamma(1.8, .05, 2)), rng.uniform(.45, .95, 2)]; add('spit', unit(spit(rng, D, q, np.r_[1., rng.uniform(.25, .5, 2), rng.uniform(.10, .25, 2)], 2200, 6500), 4), -11, 6, -6, 1.4, False)
    T = .16; e = np.where(t < T, np.sin(np.pi / 2 * np.clip((t - .02) / .14, 0, 1)) ** 2.2, .09 + .91 * np.exp(-(np.maximum(t - T, 0) / .10) ** 1.3)) * np.clip((D - .1 - t) / .8, 0, 1) ** 1.2; f = 420 + 1280 * np.exp(-((t - T + .03) / .09) ** 2)
    add('bloom', unit(flicker(rng, n, e, 200, 800, 15., .58), 40), 0, 0, -8, 1.4); add('breath', unit(_slide(rng.standard_normal(n), f, 1.3, FS) * np.exp(wander(rng, n, 30, .35)) * e ** 1.3, 40), 3, 0, -4, 1.4)
    add('hiss', unit(bp(rng.standard_normal(n), 2600, 9500, 1) * np.exp(wander(rng, n, 260, .4)) * np.exp(-.5 * ((t - .10) / .07) ** 2), 25), -15, 6, -2, 1.4, False); return _fin(rng, n, L, T, 0., .02, 1.3, -18, .30, 3200, -54, parts)
def l_sway(rng, parts=None):
    """亮着的灯晃一下：火苗先被压扁，再一兜一兜地弹回来。快慢照画面上那条线走"""
    D = 1.05; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); s = np.maximum(t - .01, 0); g = np.exp(-s * 3.6) * np.abs(np.sin(s * 11.)) ** 1.2 * (t > .01); add('flap', unit(flicker(rng, n, g, 110, 460, 17., .35), 40), 0, 0, -6, 1.4); add('air', unit(bp(rng.standard_normal(n), 500, 2200, 1) * np.exp(wander(rng, n, 60, .5)) * g ** 1.3, 40), -12, 0, -2, 1.4)
    add('spit', unit(spit(rng, D, rng.uniform(.10, .5, 2), rng.uniform(.4, 1., 2)), 4), -14, 6, -4, 1.4, False); return _fin(rng, n, L, .14, 0., .02, 1.3, -18, .28, 3000, -54, parts)
def l_gasp(rng, parts=None):
    """正打着，点不着：火苗刚窜起来又缩回去，"噗——"，剩一缕烟"""
    D = .85; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = np.sin(np.pi * np.clip(t / .433, 0, 1)) ** 1.4; add('spit', unit(spit(rng, D, np.r_[.012, .012 + np.sort(rng.gamma(1.6, .03, 3))], np.r_[1., rng.uniform(.3, .7, 3)]), 4), -4, 6, -6, 1.4, False); add('bloom', unit(flicker(rng, n, e, 110, 460, 15., .40), 30), 0, 0, -8, 1.4)
    add('breath', unit(_slide(rng.standard_normal(n), 360 + 800 * e, 1.0, FS) * np.exp(wander(rng, n, 34, .35)) * e, 30), -4, 0, -4, 1.4); add('smoke', unit(bp(rng.standard_normal(n), 2200, 8000, 1) * np.exp(wander(rng, n, 220, .4)) * np.clip((t - .30) / .06, 0, 1) * np.exp(-np.maximum(t - .36, 0) / .085), 25), -10, 6, 0, 1.4, False); return _fin(rng, n, L, .217, 0., .02, 1.3, -18, .28, 3200, -54, parts)

# ================= 翻窗 =================
def w_window(rng, T=.005, parts=None):          # 手一沾窗台就响，前头不留空
    """翻窗：手在窗台上一撑，"啪"，衣裳蹭着窗框过去，撑着的那半扇窗晃一下，木轴"嘎"地响半声"""
    D = .82; n = smp(D); L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); m = smp(.3); add('sill', z(unit(board(rng, m, .0026, .006, 235 * rng.uniform(.93, 1.07), .8, -2.), 6), T), -2, 8 * s, -24, 1.4); add('palm', z(palm(rng, 1.2), T), -5, 8 * s, -20, 1.4); add('drag', z(unit(rub(rng, .30, 380, 3400, bell(.42, .17), 62, .8), 25), T + .035), -4, -6 * s, -14, 1.4)
    add('axle', z(unit(groan(rng, .15 * rng.uniform(.85, 1.2), 4, 900), 6), T + .10), -9, 24 * s, 6, 1.5); c = .20 + rng.uniform(0, .04); add('leaf', z(unit(board(rng, m, .0018, .004, 330 * rng.uniform(.93, 1.07), .7, -1.), 6), T + c), -7, 26 * s, 8, 1.5); add('leaf2', z(unit(board(rng, m, .0018, .004, 345, .6, -2.), 6), T + c + rng.uniform(.06, .09)), -14, 26 * s, 8, 1.5); return _fin(rng, n, L, T, .1, .012, 1.4, -15, .28, 2800, -56, parts)

# ================= 木地板：同样四段身子，踩在空心的板子上 =================
WOOD = [None,          # 板子响得短、鞋底蹭得多，连着跑起来才像脚步；板子响得长、每一下一样，就成了敲门
    dict(thud=0, f0=225, tr=.0012, td=.009, k=.36, br=-2.5, tap=-11, w=3.0e-4, sp=.0072, dust=-18, cloth=-19, brass=-32, wet=-33, lo=120, sprd=.15, lag=.75),
    dict(thud=0, f0=158, tr=.0008, td=.008, k=.50, br=-1.0, tap=-5, w=2.1e-4, sp=.0060, dust=-14, cloth=-25, hide=-20, creak=-24, pc=.35, wet=-31, lo=80),
    dict(thud=0, f0=150, tr=.0005, td=.008, k=.66, br=0., tap=-1, w=1.6e-4, sp=.0052, dust=-11, cloth=-21, hide=-22, flap=-18, iron=-15, chain=-28, creak=-24, pc=.6, rattle=-19, wet=-25, lo=60)]
def soft_wood(rng, side=1, run=False, land=False, parts=None):
    """裸影：板子不知道他来过。软软地按上去一下，"嗒"的影子，带一丝"沙"；偶尔有块松板轻轻错半下"""
    D = .60; n = smp(D); L, z, add = _lay(rng, n, 0.); k = .7 if run else 1.; t = np.arange(n) / FS - .012; e = np.where(t < 0, 0, (1 - np.exp(-np.maximum(t, 0) / (.040 * k))) ** 1.5 * np.exp(-np.maximum(t, 0) / (.060 * k)))
    x = np.zeros(n); f0 = 250 * rng.uniform(.85, 1.2); put(x, board(rng, smp(.25), .0030, .010, f0, .55, -3.), .010); put(x, board(rng, smp(.25), .0036, .012, f0 * 1.15, .5, -4.), .010 + (.018 if land else .045 * k * rng.uniform(.8, 1.2)), rng.uniform(.4, .8)); add('pad', unit(hp(x, 140, 1), 8), 0, 9 * side, -50, 1.7)
    add('hush', unit(rub(rng, D, 420, 3200, lambda u: np.interp(u * D - .012, t, e), 46, .9), 40), -6, 9 * side, -50, 1.7); add('grain', unit(rub(rng, D, 1500, 7000, lambda u: np.interp(u * D - .012, t, e), 90, .7), 40), -17, 9 * side, -50, 1.7)
    if rng.random() < .25: add('tick', z(unit(groan(rng, .06, 2, 700 * rng.uniform(.85, 1.2), .3), 6), .03 + rng.uniform(.02, .09)), -12, 9 * side, -48, 1.8)
    return _fin(rng, n, L, .012, 0., .02, 1.3, -16, .26, 2200, -56, parts)
def plank(rng, tier=0, side=1, gait='walk', land=False, parts=None):
    """踩在木地板上一步。0 秒往后 12 毫秒是脚跟沾地"""
    if tier == 0: return soft_wood(rng, side, gait == 'run', land, parts)
    K = WOOD[tier]; run = gait == 'run'; D = .95; n = smp(D); L, z, add = _lay(rng, n, 0.); lead = .012; jig = lambda s=.8: rng.normal(0, s); az = 9 * side; roll = (.040 if run else .080) * rng.uniform(.88, 1.14) * (1 + .07 * tier) if not land else rng.uniform(.010, .024); hv, bl = (1., .62) if not run else (.8, 1.); m = smp(.35); f0 = K['f0'] * rng.uniform(1 - K.get('sprd', .10), 1 + K.get('sprd', .10) * 1.2); lag = K.get('lag', 1.); roll *= lag          # 每一块板子不一样高低
    x = np.zeros(n); put(x, board(rng, m, K['tr'] * rng.uniform(.85, 1.2), K['td'], f0, K['k'], K['br']), lead, hv * (1.25 if land else 1.)); put(x, board(rng, m, K['tr'] * 1.7, K['td'] * 1.2, f0 * rng.uniform(1.06, 1.22), K['k'], K['br'] - 2), lead + roll, bl * rng.uniform(.6, .95) * (1.3 if land else 1.)); add('board', unit(hp(x, K['lo'], 1), 8), K['thud'] + jig(), az, -50, 1.7)
    x = np.zeros(n); put(x, tap(rng, 6 + 2 * tier, K['w'], K['sp']), lead, hv); put(x, tap(rng, 6, K['w'] * 1.5, K['sp'] * 1.5), lead + roll, bl * rng.uniform(.4, .8)); add('sole', unit(x, 4), K['tap'] + jig(), az, -50, 1.7)
    d = np.arange(n) / FS; w = np.exp(-.5 * ((d - lead - roll * .5) / max(roll * .45, .012)) ** 2) * 2200 + 1500 * push(n, .003, .012, lead + roll) * bl; q = swept(rng, n, w * (.25 + .16 * tier)); add('dust', unit(lp(grit(rng, q, rng.exponential(1., len(q)) ** 1.3 * rng.choice([-1, 1], len(q)), 1.0e-4, D)[:n], 5200, 1), 10), K['dust'] + jig(), az, -50, 1.7)
    c = np.zeros(n); put(c, cloth(rng, .36 if not run else .25, [0, .1, .2, .6][tier], rng.uniform(.3, .45)), .010); add('cloth', unit(c, 30), K['cloth'] + jig() + (4 if land else 0), -az, -12, 1.4)
    q = lead + rng.gamma(2., .030, 26 * tier); q = q[q < D - .1]; add('wet', unit(fizz(rng, D, q, rng.gamma(1.5, .6, len(q)), 1.1 + .25 * tier, .45, grow=.2), 25), K['wet'] + jig(), az, -50, 1.7)          # 鞋底带进来的水
    if 'brass' in K and rng.random() < .7: add('brass', lp(unit(clatter(rng, D, [(lead + rng.uniform(.01, .05), 1.), (lead + rng.uniform(.07, .16), .4)], [1850], .030, 1.5e-4, 1.2)), 6500, 1), K['brass'] + jig(), 22, -8, 1.3)
    if 'hide' in K and (land or rng.random() < .7): add('hide', z(unit(hide(rng, rng.uniform(.10, .18), 4)), lead + rng.uniform(.02, .10)), K['hide'] + jig() + (4 if land else 0), -az, -10, 1.4)
    if 'flap' in K: add('flap', z(unit(flop(rng, .24, .35, 100, 720, .026), 15), lead + roll * .5 + rng.uniform(0, .04)), K['flap'] + jig() + (4 if land else 0), -az * 1.5, -30, 1.6)
    if 'iron' in K: h = [(lead + .006, 1.), (lead + rng.uniform(.022, .035), .6), (lead + rng.uniform(.045, .065), .4), (lead + roll + .008, .75), (lead + roll + rng.uniform(.03, .05), .4)]; add('iron', unit(lp(lp(clatter(rng, D, h, [235, 352, 498, 690], .085, 4.2e-4, 1.5), 2600, 1), 5000, 1)), K['iron'] + jig(), -az * .5, -14, 1.35)
    if 'chain' in K: q = np.sort(lead + .01 + rng.gamma(2., .045, 16)); add('chain', unit(lp(clatter(rng, D, [(a, b) for a, b in zip(q, rng.uniform(.2, 1., 16))], [1250, 1730, 2300], .020, 2.0e-4, 1.6), 4200, 1)), K['chain'] + jig(), az * 2, -8, 1.3)
    if 'rattle' in K:          # 旁边那块松板跟着跳一下
        for i, dt in enumerate((rng.uniform(.035, .055), rng.uniform(.08, .11))): add(f'rattle{i}', z(unit(board(rng, m, .0022, .004, f0 * rng.uniform(1.7, 2.3), .5, -3.), 6), lead + dt), K['rattle'] - 5 * i + jig(), -az * 2.5, -44, 1.9)
    if 'creak' in K and (land or rng.random() < K['pc']): add('creak', z(unit(groan(rng, rng.uniform(.09, .15), 2, 1350 * rng.uniform(.8, 1.25), .4), 6), lead + roll + rng.uniform(.05, .10)), K['creak'] + jig(1.2), az * .5, -46, 1.8)          # 分量压上去，老板子吃着劲
    return _fin(rng, n, L, lead, .3 if tier > 1 else .1, .008, 1.5 + .1 * tier, -15, .30, 2000, -58, parts)

# ================= 菜单：纸和木头，贴着耳朵，不带回声 =================
def _dry(n, L, parts=None, th=-54):
    if parts is not None: parts.update({k: v[0] * G(v[1]) for k, v in L.items()})
    return trim(mix2(n, L.values()), th)
def m_open(rng, parts=None):
    """摊开一页：厚纸翻过来，"唰——嗒"，边角落在桌上"""
    D = .46; n = smp(D); L, z, add = _lay(rng, n, 0.); c = .085 * rng.uniform(.9, 1.12); add('sheet', z(unit(paper(rng, .34, ((c, .034, 1.), (c + .085, .026, .62)), 1., 18), 20)), 0, -3, -20, 1.2); add('pat', z(unit(bp(rng.standard_normal(smp(.08)), 170, 1100, 1) * push(smp(.08), .002, .009), 6) + .5 * unit(tap(rng, 4, 1.6e-4, .003, .08), 3), c + .125), -7, 8, -26, 1.2); return _dry(n, L, parts)
def m_move(rng, parts=None):
    """换到下一个：指甲在木牌上轻轻碰一下"""
    D = .14; n = smp(D); L, z, add = _lay(rng, n, .003); add('nail', z(unit(tap(rng, int(rng.integers(2, 6)), 7.5e-5 * rng.uniform(.8, 1.3), rng.uniform(.0008, .0022), .06), 2)), rng.uniform(-5, -1), 0, -24, 1.2); add('wood', z(unit(hp(board(rng, smp(.12), .0004, .0016, 560 * rng.uniform(.84, 1.18), .28, 1.), 260, 1), 4)), 0, 0, -26, 1.2); return _dry(n, L, parts, -50)
def m_press(rng, parts=None):
    """定了：木牌扣在桌上，"嗒"，实的，底下垫着一层纸"""
    D = .26; n = smp(D); L, z, add = _lay(rng, n, .003); add('wood', z(unit(board(rng, smp(.22), .0008, .0040, 232 * rng.uniform(.94, 1.07), .5, -.5), 5)), 0, 0, -28, 1.2); add('face', z(unit(tap(rng, 6, 1.5e-4, .0022, .08), 3)), -6, 3, -26, 1.2); add('sheet', z(unit(bp(rng.standard_normal(smp(.09)), 900, 5200, 1) * np.exp(wander(rng, smp(.09), 220, .6)) * push(smp(.09), .002, .012), 8), .002), -9, -4, -28, 1.2); return _dry(n, L, parts, -52)
def m_back(rng, parts=None):
    """合上：纸页落回去，"噗"，比翻开短、比翻开低"""
    D = .30; n = smp(D); L, z, add = _lay(rng, n, 0.); c = .045 * rng.uniform(.9, 1.12); add('sheet', z(unit(paper(rng, .20, ((c, .022, 1.),), .5, 7), 15)), -2, 6, -22, 1.2); add('pat', z(unit(bp(rng.standard_normal(smp(.12)), 130, 760, 1) * push(smp(.12), .004, .016), 8), c + .022), 0, -4, -28, 1.2); return _dry(n, L, parts)

# 名字 → (函数, 存哪, 几个, 想要多响（雨里那把尺子）, 最要紧的那一刻在第几秒, 该像哪一类)
STEEL = 14
AROUND = {
 'draw': (b_draw, '14_拔刀收刀/慢慢拔', 4, 16, .20, 'steel'), 'quick': (b_quick, '14_拔刀收刀/一把抽出来', 5, 26, .070, 'steel'), 'sheathe': (b_sheathe, '14_拔刀收刀/收回背上', 4, 15, .279, 'cloth'), 'raise': (b_raise, '14_拔刀收刀/举刀架着', 4, 9, .03, 'cloth'),
 **{f'dash_{i}': ((lambda r, i=i, parts=None: h_dash(r, i, parts=parts)), f'15_身子/影穿_{b}', 4, w, .095, 'air') for i, (b, w) in enumerate(zip(('0裸影', '1缝腕', '2裹躯', '3披衣'), (14, 17, 23, 34)))},
 'graze': (h_graze, '15_身子/擦着刀躲开', 4, 34, .045, 'air'),
 **{f'jump_{i}': ((lambda r, i=i, parts=None: h_jump(r, i, parts=parts)), f'15_身子/起跳_{b}', 4, w, .065, 'cloth') for i, (b, w) in enumerate(zip(('0裸影', '1缝腕', '2裹躯', '3披衣'), (3, 7, 15, 34)))},
 'light': (l_light, '16_灯/点着', 3, 34, .16, 'fire'), 'sway': (l_sway, '16_灯/晃一下', 3, 15, .14, 'fire'), 'gasp': (l_gasp, '16_灯/点不着', 3, 22, .217, 'fire'),
 'window': (w_window, '17_翻窗', 4, 28, .005, 'wood'),
 'm_open': (m_open, '19_菜单/摊开', 3, 16, .085, 'paper'), 'm_move': (m_move, '19_菜单/换一个', 6, 6, .003, 'wood'), 'm_press': (m_press, '19_菜单/定了', 4, 16, .003, 'wood'), 'm_back': (m_back, '19_菜单/合上', 3, 11, .05, 'paper')}
