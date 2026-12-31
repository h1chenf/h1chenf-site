"""招里头除了风声和砍中以外的动静：脚贴着地滑出去、断岳把刀砍进地里、肩膀撞上去、飞梭和穿针的那根线、碎了再醒从地上站起来。
脚步不在这儿，招里踩下去的每一步照旧用脚步那几套。每个函数返回立体声；最要紧的那一刻在第几秒，写在最底下 LIMBS 那张表里。"""
from .around import *
from .foes import stab_stone, pry, _fin, _slide
from .body import _lay

# ================= 滑：脚掌贴着地出去一两米 =================
def glide(t, T, up=.43, off=.018, end=.8):
    """滑得多快：分量压上去了才响足，边滑边慢，脚钉住的那一刻收住。起头太急、收得太拖就像放炮（量过），踩下去那一声由脚步管"""
    u = np.clip(t / T, 0, 1); return np.sin(np.pi / 2 * np.clip(u / up, 0, 1)) ** 2 * np.where(t < T, 1 - (1 - end) * u ** 1.3, end * np.exp(-np.maximum(t - T, 0) / off))
def s_skid(rng, ground='wet', T=.26, parts=None, big=False):
    """贴着地滑。big = 裹躯、披衣那两段壳：身子沉，声音往下走，水推得多。wet：脚底推着一层水走，"唰——"；dry：砂子和石头面咬着鞋底，"嚓——"；wood：板子跟着空空地响一路"""
    D = T + (.40 if ground == 'wet' else .28); n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); e = glide(t, T * rng.uniform(.95, 1.06)); w = lambda k, d: np.exp(wander(rng, n, k, d)); far = T > .2; q0 = .75; k0 = .80 if big else 1.; b = 3.5 if big else 0.
    if ground == 'wet':
        add('sole', unit(_slide(rng.standard_normal(n), 1350 * k0 * np.maximum(e, .03) ** .45, q0, FS) * e * w(34, .32), 25), -2, 0, -48, 1.7)
        g = np.clip((t - .008) / .03, 0, 1) * np.where(t < T, 1., np.exp(-np.maximum(t - T, 0) / .075)) * np.maximum(e, .35 * (t > T))
        for k, az in (('l', -32), ('r', 32)):
            add('film_' + k, unit(flow(rng, n, 1500, 7600, e ** 1.2, 260, 24), 25), -4, az * .7, -47, 1.7); add('push_' + k, unit(runoff(rng, n, g, 560 * k0, 5200, 120, 1.7), 25), -4 + b * .6, az, -46, 1.8)
        add('fall', unit(rain_down(rng, D, T * .6, (30 if far else 16) * (2 if big else 1), .85, .4, plop=.35, gap=(.018, .05)), 12), -14 + b, 22 * s, -46, 1.9)
    elif ground == 'dry':
        q = swept(rng, n, 6200 * e); add('grit', unit(bp(grit(rng, q, rng.lognormal(0, .5, len(q)) * rng.choice([-1, 1], len(q)), 6.5e-5, D, 1.7)[:n], 420, 8000, 1), 20), -1, 5 * s, -48, 1.7)
        add('sole', unit(_slide(rng.standard_normal(n), 950 * k0 * np.maximum(e, .03) ** .4, q0, FS) * e * w(38, .42), 25), -2, 0, -48, 1.7); add('damp', unit(flow(rng, n, 900, 5200, e, 240, 26), 25), -11, -14 * s, -47, 1.7)
        m = rng.poisson((5 if far else 3) * (2 if big else 1)) + 1; add('chips', unit(chip(rng, D, T * rng.uniform(.3, 1.1, m), rng.lognormal(-.5, .6, m), 1100, 3800, (.002, .006), 1), 5), -14, 18 * s, -46, 1.8)
    else:
        f0 = 170 * (.86 if big else 1.) * rng.uniform(.92, 1.1); x = bp(rng.standard_normal(n), 90, 2600, 1) * e ** 1.2 * w(46, .55); f = f0 * np.array([.62, 1, 1.57, 2.31, 3.2, 4.4, 6.1]) * rng.uniform(.94, 1.07, 7); add('board', unit(modes(x, f, np.array([.050, .046, .040, .031, .022, .015, .010]), [.5, 1, .9, .7, .5, .35, .25]), 25), -2, 0, -48, 1.7)
        add('sole', unit(_slide(rng.standard_normal(n), 1150 * k0 * np.maximum(e, .03) ** .4, .9, FS) * e * w(42, .45), 25), -1, 5 * s, -48, 1.7); add('grain', unit(rub(rng, D, 1500, 7000, lambda u: np.interp(u * D, t, e), 90, .7), 25), -10, -8 * s, -48, 1.7)
        if rng.random() < .5: add('tick', z(unit(groan(rng, .07, 2, 720 * rng.uniform(.85, 1.2), .3), 6), T * rng.uniform(.4, .9)), -15, 9 * s, -48, 1.8)
    add('low', unit(bp(rng.standard_normal(n), 80, 320, 1) * w(26, .4) * e, 25), (-9 if ground != 'wood' else -7) + b, 0, -48, 1.7); return _fin(rng, n, L, .04, 0., .02, 1.4, -16, .28, 2900, -56, parts)

# ================= 断岳：人从半空坠下来，整把刀砍进地里 =================
def s_slam(rng, ground='wet', lead=.004, parts=None):
    """石头地裂一道口子，刀身在里头闷闷地别一下，马上被压住；湿的地方水炸起来；木板是"咔嚓"劈开。铁声只留一口气，不许"叮" """
    D = 1.25; n = smp(D); t = np.arange(n) / FS - lead; L, z, add = _lay(rng, n, lead); a = 5 * rng.choice([-1, 1]); e = np.where(t < 0, 0, np.exp(-np.maximum(t, 0) / .012)); add('steel', unit(shiver(rng, e, .10, lo=900, hi=9000, knee=2000., tilt_=0.), 8), -9, a, -20, 1.4, False); add('body', z(unit(knock(rng, 72 * rng.uniform(.94, 1.06), .13, 2.1), 20)), -1, 0, -34, 1.9)
    if ground == 'wood':
        m = smp(.4); add('board', z(unit(board(rng, m, .0010, .006, 118 * rng.uniform(.93, 1.07), 1.25, .5), 8)), 0, a, -46, 1.7); add('split', z(unit(crack(rng, .34, 30, .016, 480, 3000, 1.35, .0006), 6)), -1, -a, -44, 1.6); add('thock', z(unit(snap(rng, (430., 790, 1280, 2050), (.030, .024, .017, .011), 5e-5), 4)), -2, a, -42, 1.6)
        q = .05 + rng.gamma(2., .06, 9); add('bits', z(unit(bits(rng, D - lead, q, rng.lognormal(-.3, .7, 9), 700, 2400, (.003, .010)), 6)), -13, -a * 6, -46, 1.8); add('groan', z(unit(groan(rng, .20, 4, 640), 6), .12), -13, a, -44, 1.7); add('heel', z(unit(thud(rng, .0024, .009, -2., -3.), 14)), -4, 0, -48, 1.8)
    else:
        s, c = stab_stone(rng, D - lead, 1.1, 24, 14 if ground == 'wet' else 7); add('stone', z(unit(s, 5)), 0, a, -44, 1.7); q = .10 + np.cumsum(rng.uniform(.05, .13, 4))
        add('chips', z(c, .01) if ground == 'wet' else z(unit(chip(rng, D - lead - .1, q, rng.lognormal(-.3, .5, 4) * np.array([1., .8, .6, .4]), 1300, 3600, (.003, .007), 1), 5)), -12 if ground == 'wet' else -15, -a * 6, -46, 1.8)          # 干石头上的碎屑一颗一颗蹦，连成一串就像放屁
        add('heel', z(unit(thud(rng, .0020, .008, -1., -2.), 14)), -2, -a, -48, 1.8)
        k = smp(.30); u = np.arange(k) / FS; add('bite', z(unit(_slide(rng.standard_normal(k), 1500 * np.exp(-u / .06) + 380, 1.1, FS) * np.exp(wander(rng, k, 90, .5)) * np.clip(u / .003, 0, 1) * np.exp(-u / .038), 10)), -5, a, -44, 1.6); add('pry', z(unit(pry(rng, .11, 3, .9), 8), .10), -13 if ground == 'wet' else -17, a, -42, 1.7)
        if ground == 'wet':
            for k_, az in (('l', -34), ('r', 36)):
                jt, fl = splash2(rng, D - lead, .002, 620, .055, 1.7, .4, .6); add('jet_' + k_, z(unit(jt, 20)), -5, az, -44, 1.8); add('fall_' + k_, z(unit(fl, 30)), -12, az * 1.7, -40, 1.9)
            add('sheet', z(unit(sheet(rng, D - lead, .003, .007, .065, 650, 5600), 20)), -5, 0, -46, 1.7)
        else: add('dust', z(unit(hp(rng.standard_normal(n), 2600, 1) * np.exp(wander(rng, n, 160, .6)) * np.where(t < 0, 0, np.exp(-np.maximum(t, 0) / .075)), 25)), -9, a * 3, -40, 1.7); jt, fl = splash2(rng, D - lead, .002, 120, .040, 1., .3, .5); add('jet', z(unit(jt, 20)), -12, -a, -46, 1.8)
    return _fin(rng, n, L, lead, .5, .007, 2.0, -14, .34, 3200, -58, parts)

# ================= 回针：架住了，肩膀撞进去 =================
def s_ram(rng, lead=.004, parts=None):
    """肩膀顶着湿衣裳撞上一团吃饱了水的东西："嘭"，没有一点脆的，后头挤出一口水"""
    D = .62; n = smp(D); L, z, add = _lay(rng, n, lead); a = 6 * rng.choice([-1, 1]); add('body', z(unit(knock(rng, 86 * rng.uniform(.93, 1.07), .115, 2.0), 20)), 0, 0, -16, 1.8); add('hide', z(unit(leather(rng, 118 * rng.uniform(.93, 1.08), .9, .55), 8)), -2, a, -8, 1.6); add('cloth', z(unit(flop(rng, .24, .35, 110, 820, .022), 15)), -4, -a, -8, 1.6); add('linen', z(unit(linen(rng, .12, 220, 1900, .011), 6)), -3, a, -6, 1.6)
    q = .006 + rng.gamma(1.6, .022, 60); add('ooze', z(unit(fizz(rng, D - lead, q, rng.gamma(1.5, .6, 60) * np.exp(-q / .08), 2.0, .45, .6, 7., grow=.25), 20)), -9, a * 3, -14, 1.7); add('creak', z(unit(hide(rng, .13, 3, 100, 800), 8), .045), -14, -a, -8, 1.5); return _fin(rng, n, L, lead, .5, .009, 1.9, -16, .28, 2600, -58, parts)

# ================= 那根黑引线：麻芯浸过蜡，拇指那么粗 =================
def lay(rng, n, f, e, rough=.45):
    """线从手心里磨过去：线是几股拧起来的，一股一股硌着手，"嗤"里头带毛"""
    return unit(_slide(rng.standard_normal(n), np.broadcast_to(np.asarray(f, float), n).copy(), 1.25, FS) * np.exp(wander(rng, n, 240, rough) + wander(rng, n, 46, .35)) * e, 20) + .35 * unit(bp(rng.standard_normal(n), 380, 1500, 1) * np.exp(wander(rng, n, 120, .6)) * e, 20)
def strand(rng, dur, m, w=9e-5, p=1.5):
    """线绷紧，里头的麻丝一根根吃上劲："咯、咯咯"，越来越密。m 是几下"""
    n = smp(dur + .05); t = dur * (1 - (1 - np.linspace(0, 1, m)) ** p) + rng.normal(0, dur * .012, m); t = np.clip(t, .001, dur); a = np.linspace(.35, 1., m) * rng.lognormal(0, .45, m); y = np.zeros(n)
    for q, g in zip(t, a): k = smp(.03); x = np.diff(push(k, w * 3, w * 9), prepend=0.); f = np.array([760., 1350, 2200, 3500, 5200]) * rng.uniform(.80, 1.25); put(y, modes(x, f, np.array([.009, .008, .006, .004, .003]) * rng.uniform(.8, 1.3, 5), np.array([.7, 1, .9, .6, .35]) * rng.uniform(.5, 1.2, 5)), q, g * rng.choice([-1, 1]))
    return y
def twang(rng, f0=92., t60=.13, dur=.4):
    """粗线猛地绷直，"嘣"地一下：又低又短，自己马上闷住，听不出调"""
    n = smp(dur); t = np.arange(n) / FS; f = f0 * np.array([1, 1.52, 2.07, 2.66, 3.4, 4.3, 5.6]) * rng.uniform(.95, 1.06, 7); x = np.diff(push(n, .0011, .0040), prepend=0.) + .015 * rng.standard_normal(n) * push(n, .001, .012); return modes(x, f, t60 * (f0 / f) ** .7 * rng.uniform(.8, 1.2, 7), [1, .95, .8, .6, .45, .3, .2])
def r_fling(rng, T=.117, parts=None):
    """胳膊往前一送，刀脱手（0.117 秒），线一圈一圈从手心里抽出去，"呼——噗噜噜"，六格半放完，到头轻轻一顿"""
    D = T + .30; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); R = .108
    e = np.where(t < R, np.sin(np.pi / 2 * np.clip((t + .010) / .045, 0, 1)) ** 2 * (1 - .35 * np.clip(t / R, 0, 1)), np.exp(-np.maximum(t - R, 0) / .006)); w = np.cumsum(np.interp(t, [0, R], [78, 44])) / FS * rng.uniform(.93, 1.07); coil = .30 + .70 * np.abs(np.sin(np.pi * w + rng.uniform(0, 3))) ** 1.6
    add('lay', lay(rng, n, 2500 - 800 * np.clip(t / R, 0, 1), e * np.exp(wander(rng, n, 60, .25)) * coil), -2, 5 * s, -14, 1.3)
    x = unit(whoosh(rng, D, T + .050, .058, .034, 30 * rng.uniform(.95, 1.05), .0095, 3.4, .35, -12), 18); add('blade', lp(x, 5600, 1), 0, -8 * s, 0, 1.8); add('sleeve', unit(sleeve(rng, D, T - .02, .045, .35), 18), -9, 8 * s, -8, 1.4); add('palm', z(palm(rng, 1.0), T - .006), -18, 5 * s, -12, 1.3)
    add('end', z(unit(twang(rng, 128 * rng.uniform(.93, 1.07), .075, .16), 10), T + R), -9, -6 * s, -4, 2.0); add('end2', z(unit(strand(rng, .03, 4), 5), T + R - .006), -14, -6 * s, -4, 2.0); return _fin(rng, n, L, T, 0., .02, 1.4, -17, .30, 3200, -56, parts)
SPIN = np.array([(38, 10.), (40, 21), (42, 29), (44, 34), (46, 35.5), (50, 36), (54, 36), (56, 37), (58, 38), (60, 39.4), (62, 41.4), (64, 44.5), (66, 46.7), (68, 48.7), (70, 49.9), (72, 50.5), (74, 35), (76, 13), (78, 8.9), (80, 6.8), (84, 3)])          # 第几格、刀飞多快（米每秒），照姿势数据量的
SPOT = np.array([(38, 4.05, -.19), (42, 3.06, -1.11), (46, 1.46, -1.96), (50, -.25, -1.98), (54, -1.57, -1.08), (57, -1.93, .1), (60, -1.57, 1.24), (64, .02, 2.03), (68, 1.91, 1.24), (72, 2.50, -.86), (76, 2.17, -2.20), (84, 2.70, -2.14)])          # 第几格、刀在他前头几米、离镜头近几米
def r_whirl(rng, parts=None):
    """刀拴着线抡满一圈：先从背后绕过去，"呜"，再从身前扫过来，"呜——"，后一声近得多。线自己在风里也嗡着，粗，不成调。0 秒是第 38 格"""
    D = .92; n = smp(D); k = 38 + np.arange(n) / FS * 60; v = np.interp(k, SPIN[:, 0], SPIN[:, 1]) / 50.; x, near = np.interp(k, SPOT[:, 0], SPOT[:, 1]), np.interp(k, SPOT[:, 0], SPOT[:, 2]); far = np.sqrt((x * .8) ** 2 + (3.4 - near) ** 2); g = (1.9 / far) ** 1.5; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); c = 1 + np.gradient(-far, 1 / FS) / 343.; c = np.convolve(c, np.ones(960) / 960, 'same')
    y = np.zeros(n); h = np.zeros(n)
    for r in (.55, .78, 1.): u = v * r * rng.uniform(.96, 1.04); y += _slide(rng.standard_normal(n), np.clip(1080 * u * c, 60, 9000), 3.4, FS) * np.exp(wander(rng, n, 85, .32)) * (u + 1e-3) ** 2.6; h += _slide(rng.standard_normal(n), np.clip(330 * u * c, 50, 2000), 3.6, FS) * np.exp(wander(rng, n, 50, .30)) * (u + 1e-3) ** 2.2
    add('blade', unit(y * g, 25), 0, 8 * s, -4, 1.6); add('rope', unit(h * g, 25), -1, -8 * s, -6, 1.6); add('edge', unit(_slide(rng.standard_normal(n), np.clip(5200 * v * c, 200, 14000), .9, FS) * v ** 3.6 * g * np.exp(wander(rng, n, 200, .35)), 25), -13, 8 * s, -4, 1.6)
    add('low', unit(bp(rng.standard_normal(n), 60, 230, 1) * np.exp(wander(rng, n, 24, .35)) * v ** 2 * g, 30), -7, 0, -14, 1.7); return _fin(rng, n, L, .45, 0., .03, 1.35, -17, .30, 3000, -56, parts)
def r_yank(rng, T=.020, parts=None, back=True):
    """往回猛地一拽：线"嘣"地绷直，麻丝齐齐一紧，跟着刀"唰"地飞回来"""
    D = .60; n = smp(D); L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); add('twang', z(unit(twang(rng, 84 * rng.uniform(.94, 1.07), .15), 12), T), 0, -4 * s, -8, 1.5); add('snap', z(unit(tap(rng, 5, 8e-5, .0016, .06), 3), T), -6, 6 * s, -4, 1.4); add('fibre', z(unit(strand(rng, .030, 7, 7e-5), 5), T - .012), -4, 6 * s, -6, 1.4)
    add('sleeve', unit(sleeve(rng, D, T + .012, .030, .35), 18), -5, 10 * s, -8, 1.4); add('body', z(unit(knock(rng, 98, .055, 1.7), 20), T), -9, 0, -20, 1.8)
    if back: add('back', unit(whoosh(rng, D, T + .085, .040, .034, 30 * rng.uniform(.94, 1.06), .012, 3.2, .38, -13), 20), -6, -8 * s, -2, 1.6)
    else: add('slit', z(unit(lay(rng, smp(.12), 1900, np.exp(-np.arange(smp(.12)) / FS / .030)), 12), T + .004), -9, -8 * s, -4, 1.4)          # 穿针那一下刀不飞回来，是线从它身上勒过去
    return _fin(rng, n, L, T, .25, .012, 1.6, -17, .30, 3000, -57, parts)
def r_catch(rng, lead=.004, parts=None):
    """刀柄拍回手心里："啪"，线圈跟着落在胳膊上"""
    D = .40; n = smp(D); t = np.arange(n) / FS - lead; L, z, add = _lay(rng, n, lead); a = 7 * rng.choice([-1, 1]); add('palm', z(palm(rng, 1.7), 0.), 0, a, -12, 1.3); add('hilt', z(unit(tap(rng, 4, 1.5e-4, .0016, .06), 3)), -5, a, -12, 1.3); add('wrap', z(unit(leather(rng, 240 * rng.uniform(.93, 1.08), .45, .6), 6)), -5, a, -12, 1.3); add('steel', unit(shiver(rng, np.where(t < 0, 0, np.exp(-np.maximum(t, 0) / .010)), .09, lo=1200, knee=2300., tilt_=1.), 10), -15, a, -4, 1.2, False)
    for i in range(2): add(f'coil{i}', z(unit(linen(rng, .1, 240, 1800, .010), 8), .045 + .055 * i * rng.uniform(.8, 1.3)), -11 - 4 * i, -a, -14, 1.4)
    return _fin(rng, n, L, lead, .25, .006, 1.6, -18, .26, 3000, -56, parts)
def r_taut(rng, T=.267, parts=None):
    """穿针：线搭过肩膀一寸寸绷紧，麻丝"咯、咯咯"地吃上劲，越来越紧，到拽断的那一格正好收住"""
    D = T + .12; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = swell(t, T, 1.5, .012); add('strand', unit(strand(rng, T - .01, 13)[:n] if smp(T + .04) >= n else put(np.zeros(n), strand(rng, T - .01, 13), 0.), 5), 0, 6, -4, 1.3); add('rub', lay(rng, n, 900 + 900 * np.clip(t / T, 0, 1), e, .5), -4, -5, -6, 1.3)
    add('pull', unit(bp(rng.standard_normal(n), 95, 420, 1) * np.exp(wander(rng, n, 22, .4)) * e, 25), -7, 0, -10, 1.6); add('cloth', unit(rub(rng, D, 500, 3400, lambda v: np.exp(-.5 * ((v * D - .10) / .06) ** 2), 60, .8), 25), -9, 10, -8, 1.4); return _fin(rng, n, L, T, 0., .02, 1.35, -18, .26, 2900, -54, parts)

# ================= 碎了再醒：单膝跪着站起来 =================
def h_rise(rng, tier=0, T=.200, parts=None):
    """从跪着到站直，半秒多。影子只有一口空心的气往上提；壳越厚，从地上带起来的东西越多。膝盖离开湿地那一下，水皮跟着皱一皱"""
    D = .95; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); w = .085 + .010 * tier; v = lambda x: np.exp(-.5 * ((x * D - T) / np.where(x * D < T, w * .8, w * 1.25)) ** 2); e = v(np.arange(n) / n)
    q = .03 + rng.gamma(1.6, .045, [5, 7, 10, 18][tier]); q = q[q < D - .1]; add('lift', unit(spray(rng, D, q, rng.gamma(2., .5, len(q)), [.05, .1, .2, .35][tier], .8), 30), [-6, -10, -12, -11][tier], -4 * s, -50, 1.8)
    f = np.interp(t, [0, T, T + .3], [300, 760, 620]) * [1.15, 1., .8, .62][tier] * rng.uniform(.93, 1.08); add('air', unit((_slide(rng.standard_normal(n), f, 3.2, FS) + .4 * _slide(rng.standard_normal(n), f * 2.3, 4., FS)) * np.exp(wander(rng, n, 24, .35)) * e, 30), [0, -5, -11, -16][tier], 0, -20, 1.5)
    if tier == 0: add('flakes', unit(flakes(rng, D, 7, .06, .16), 20), -14, 12 * s, -30, 1.6)
    if tier: add('cloth', unit(rub(rng, D, [0, 620, 380, 240][tier], [0, 4400, 3200, 2300][tier], v, 34, .95), 25), [0, 0, 0, 0][tier], -5 * s, -20, 1.5); add('fold', z(unit(cloth(rng, .22 + .03 * tier, [0, .1, .35, .7][tier], .4), 20), T + .10 * rng.uniform(.8, 1.2)), [0, -5, -5, -4][tier], 7 * s, -18, 1.5)
    if tier == 1: add('brass', z(lp(unit(clatter(rng, .3, [(.002, 1.), (.07, .4)], [1850, 2630], .030, 1.5e-4, 1.2)), 6000, 1), T + .02), -19, 20 * s, -14, 1.4)
    if tier == 2: add('hide', z(unit(lp(hide(rng, .26, 7, 100, 850), 1800, 1), 10), T - .11), -4, -5 * s, -18, 1.5)
    if tier == 3: add('coat', z(unit(flop(rng, .30, .5, 85, 640, .040), 15), T + .02), -1, -7 * s, -28, 1.6); add('plate', z(unit(lp(clatter(rng, .6, [(.002, .7), (.06, 1.), (.13, .6), (.22, .35)], [235, 352, 498, 690], .080, 4e-4, 1.5), 2200, 1)), T - .06), -10, 7 * s, -18, 1.5); add('heave', unit(bp(rng.standard_normal(n), 62, 250, 1) * np.exp(wander(rng, n, 22, .5)) * e, 30), -3, 0, -28, 1.7); add('drip', unit(rain_down(rng, D, T, 26, .6, .45, plop=.35, gap=(.03, .08)), 15), -13, 18 * s, -46, 1.8)
    return _fin(rng, n, L, T, 0., .02, 1.3, -17, .30, 2900, -56, parts)

CN = dict(wet='湿石头', dry='檐下', wood='木板'); TI = ('0裸影', '1缝腕', '2裹躯', '3披衣')
LIMBS = {
 **{f'{k}_{g}{"_big" if big else ""}': ((lambda r, g=g, T=T, big=big, parts=None: s_skid(r, g, T, parts, big)), f'21_招里的脚和刀/{cn}_{CN[g]}_{"沉" if big else "轻"}', 3, w * (1. if big else .16), at, 'scuff')
    for k, cn, T, w, at in (('skid', '滑一长道', .26, 34, .14), ('slip', '蹭一下', .15, 26, .08)) for g in CN for big in (False, True)},
 **{f'slam_{g}': ((lambda r, g=g, parts=None: s_slam(r, g, parts=parts)), f'21_招里的脚和刀/断岳砍进地里_{CN[g]}', 3, 78, .006, 'smash') for g in CN},
 'ram': (s_ram, '21_招里的脚和刀/肩膀撞上去', 4, 66, .006, 'thump'),
 'fling': (r_fling, '22_引线/掷出去', 3, 27, .167, 'rope'), 'whirl': (r_whirl, '22_引线/抡一圈', 3, 40, .46, 'air'), 'yank': (r_yank, '22_引线/猛地一拽', 4, 46, .024, 'rope'), 'tug': ((lambda r, parts=None: r_yank(r, parts=parts, back=False)), '22_引线/穿着它拽', 4, 46, .024, 'rope'), 'catch': (r_catch, '22_引线/接回手里', 4, 22, .006, 'thump'), 'taut': (r_taut, '22_引线/绷紧', 3, 19, .24, 'rope'),
 **{f'rise_{i}': ((lambda r, i=i, parts=None: h_rise(r, i, parts=parts)), f'23_醒来/站起来_{b}', 3, w, .20, 'cloth') for i, (b, w) in enumerate(zip(TI, (2.6, 6, 13, 30)))}}
