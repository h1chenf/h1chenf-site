"""裁缝的声音：一身拖地的旧绸子、两片一米一长的剪刀刃、细高跟踩在大理石上、缝着她的线，还有顶上吊着的那只八音盒。没有叫声，没有旋律。
试过没留的：吊着她的那三根线勒着木头轴“咯、咯”，怎么算都像放炮仗、像放屁。
裙子、刃、脚的快慢都照她的动作抄（tailor.json，tailor_curves.py 量的）：动作哪儿快声音就哪儿快，刃碰上停住，风声也停住。
听得出的规矩跟别的怪一样：架得住的有一声灯芯爆（gold，共用）；架不住的底下往回一吸，越吸越沉，打过来那一刻正好收住，只是带着走的水换成了她的绸子。
每个函数返回立体声；最要紧的那一刻在第几秒写在最底下。这一张表接在 foes.py 的 FOES 后头，import 它就都有了。"""
import json, os
from .around import *
from .foes import _fin, _slide, FOES
from .clang import edge
from .body import _lay
CUR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tailor.json')))
KB = np.array([-112, 0, 40, 80, 160, 200, 320, 334, 440, 572]); KF = np.array([float(CUR['beat'][str(b)]) for b in KB])          # 拍子的第几格对上动作的第几格，跟 act1.gd 的 KEYS 一样
def frame(b): return np.interp(b, KB, KF)
def line(what, b0, b1, clip_='lai'):
    """从拍子第 b0 格到 b1 格，这样东西一秒几米。跟游戏里放的一样快：动作拖着放，它也慢"""
    n = smp((b1 - b0) / 60); b = b0 + np.arange(n) / FS * 60; f = frame(b) if clip_ == 'lai' else b; r = np.gradient(f, b) if clip_ == 'lai' else 1.; c = np.array(CUR[clip_][what]); return np.interp(f, np.arange(len(c)), c) * r
def edges(n, i=.03, o=.05): t = np.arange(n) / FS; return np.sin(np.pi / 2 * np.clip(t / i, 0, 1)) ** 2 * np.sin(np.pi / 2 * np.clip((n / FS - t) / o, 0, 1)) ** 2

# ================= 几样料子 =================
RUF = .34
def gown(rng, v, air=1., fine=1., top=11., folds=3):
    """一大幅拖地的旧绸子抡起来：底下是布兜着的风，中间一整片沙沙的，面上是绸子自己起褶子的细响。照真布料的录音：两千五百赫兹往上一路暗下去，太亮就成了雨、成了放炮。
    只跟着快慢起伏，不能匀匀地扑扑扑，一匀就像机关枪；褶子的细响要密，稀了一颗一颗的像放炮仗。
    folds：甩得最快的那一截里，有两三幅裙褶前后脚地翻开，"呼噜、扑"，隔得有长有短。没有它，一整片涨上来又退下去，听着是海浪"""
    n = len(v); u = np.clip(v / top, 0, 1.4); a = np.exp(wander(rng, n, 34, .26) + wander(rng, n, 9, .18))
    y = unit(_slide(rng.standard_normal(n), 340 + 900 * u, .85, FS) * a * u ** 1.7, 30) + .42 * air * unit(bp(rng.standard_normal(n), 85, 330, 1) * np.exp(wander(rng, n, 14, .28)) * u ** 2.1, 30)
    t = swept(rng, n, 9000 * np.sqrt(np.clip(u, 0, 1))); g = bp(grit(rng, t, rng.lognormal(0, .5, len(t)) * rng.choice([-1, 1], len(t)), 6.5e-5, n / FS + .01, 1.6)[:n], 1000, 4200, 1); y = lp(y, 5200, 1) + .30 * fine * unit(lp(g, 7000, 1) * a * u ** 1.6, 20)
    if folds:
        c = np.cumsum(np.clip(u, 0, None) ** 2.2); q = np.interp(np.sort(rng.uniform(.12, .92, folds)), c / c[-1], np.arange(n) / FS); w = np.zeros(n); last = -1.
        for k in q:
            k = max(k, last + rng.uniform(.085, .15)); last = k; m = smp(rng.uniform(.10, .19)); x = bp(rng.standard_normal(m), 130, rng.uniform(700, 1500), 1) * np.exp(wander(rng, m, 60, .5)) * np.sin(np.pi * np.linspace(0, 1, m) ** rng.uniform(.55, .8)) ** 1.5; put(w, unit(x, 25), k - m / FS * .4, rng.uniform(.5, 1.) * np.interp(k, np.arange(n) / FS, u) ** 1.4)
        y = y + .85 * w * np.max(u) ** -1.4
    return y
def slice_(rng, v, th=.0052, q=5.2, rag=.24, hiss=-17, pw=2.6):
    """一片长刃划过空气，跟 whoosh 一个算法，只是快慢照动作来"""
    n = len(v); p = max(v.max(), 1e-3); y = np.zeros(n); z = np.zeros(n)
    for r in np.linspace(.55, 1., 6):
        u = v * r * rng.uniform(.95, 1.05); f = np.clip(.2 * u / th, 70, 15000); y += _slide(rng.standard_normal(n), f, q, FS) * np.exp(wander(rng, n, 95, rag) + wander(rng, n, 420, rag * .8)) * (u / p) ** pw; z += _slide(rng.standard_normal(n), np.clip(f * 4.2, 900, 16500), .8, FS) * np.exp(wander(rng, n, 240, rag)) * (u / p) ** (pw + 1)
    return unit(y, 20) + G(hiss) * unit(z, 20)
def dress(add, rng, v, db_, az=30, el=-34, ruf=RUF, **k):
    """裙子围着人一圈：左、右、跟前各算一遍，不是一个点。抖起来是一整幅一起抖（三处用同一条起伏），各抖各的就匀成了一片海浪；跟前那一份两只耳朵都有，手机、一只喇叭放也不缺"""
    n = len(v); m = np.exp(wander(rng, n, 19, ruf) + wander(rng, n, 47, ruf * .6))
    for s, a, g in (('l', -az, -5.4), ('r', az, -5.4), ('m', rng.uniform(-4, 4), -3.6)): add('silk_' + s, gown(rng, v, **k) * m, db_ + g, a, el, 1.7)
def spike(rng, hard=1.):
    """细高跟的那一点钢钉在大理石上：又硬又小，"嗒"，几毫秒就停"""
    n = smp(.16); f = np.array([1050., 1780, 2850, 4300, 6300]) * rng.uniform(.88, 1.13) * rng.uniform(.94, 1.06, 5); x = np.diff(push(n, .00012 / hard, .0004), prepend=0.)
    return unit(.75 * unit(modes(x, f, np.array([.014, .012, .009, .007, .005]) * rng.uniform(.85, 1.2, 5), [.7, 1, .9, .7, .45]), 3) + .65 * unit(tap(rng, 3, 3.6e-5, .0008, .16)[:n], 2), 3)
def steel(rng, L=1.1, ring=.06, v=6., stiff=1.2e9, th=.0090, dur=.4, **k):
    """两片大剪刀的刃磕上：厚、长，手里攥着，响不起来。声音往低里压，太亮就成了玻璃杯"""
    k = {'knee': 1400., 'tilt_': -3., **k}
    return ringing_steel(rng, dict(L=L, th=th, w=.050, ring=ring, hold=1.2, split=1, at=rng.uniform(.3, .5), **k), dict(L=L * rng.uniform(.96, 1.04), th=th * 1.1, w=.052, ring=ring * .9, hold=1.2, split=1, at=rng.uniform(.3, .5), **k), v, stiff, dur)[0]
def hone(rng, e, L=1.1, ring=.05, knee=1200., tilt_=-3., dense=5200, mix=.5, top=9500):
    """两条刃咬着滑过去：刃口上一粒一粒的毛刺去敲刃身自己的那一大把调子。别拿一片噪声盖上去，那样末了一合，听着是开枪；太亮又成了玻璃。越滑越快，粒越密。e 是 0 到 1 的快慢"""
    n = len(e); W, d, _, rad = edge(rng, L=L * rng.uniform(.97, 1.03), th=.0060, ring=ring, tilt_=tilt_, knee=knee, hold=.4, hi=.3, split=1, jit=.05); q = swept(rng, n, dense * e); g = grit(rng, q, rng.lognormal(0, .8, len(q)) * rng.choice([-1, 1], len(q)), 2.6e-5, n / FS + .01, 1.5)[:n]
    x = mix * unit(bp(g, 1200, 13000, 1), 8) + (1 - mix) * unit(bp(rng.standard_normal(n), 1200, 13000, 1) * np.exp(wander(rng, n, 260, .4)) * e, 8); return unit(lp(modes(x, W / 2 / np.pi, 6.9 / d, rad * rng.choice([-1, 1], len(W))), top, 1), 8)

# ================= 她的那几下 =================
def s_whirl(rng, b0=-54, b1=12, parts=None):
    """沉下去、转起来：裙子越甩越开，末了左手那片刃从外头抡进来，碰上那一刻停住"""
    n = smp((b1 - b0) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .10, .06); dress(add, rng, line('hem', b0, b1) * e, 0); add('left', slice_(rng, line('L', b0, b1) * e), -1, -10, -4, 1.5); add('right', slice_(rng, line('R', b0, b1) * e, .0085), -7, 16, 0, 1.6)
    return _fin(rng, n, L, .80, 0., .02, 1.35, -15, .40, 3200, -56, parts)
def s_over(rng, b0=20, b1=48, parts=None):
    """右手那片从头顶上劈下来：全套里最快的一刀，"嗖"，又窄又薄"""
    n = smp((b1 - b0) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .05, .05); s = rng.choice([-1, 1]); v = line('R', b0, b1) * e; add('right', slice_(rng, v, .0058, 5.6), 0, 8 * s, 12, 1.4); add('low', unit(bp(rng.standard_normal(n), 85, 320, 1) * (v / v.max()) ** 2.2, 20), -10, 0, 0, 1.6); dress(add, rng, line('hem', b0, b1) * e, -11); add('cloth', unit(rub(rng, n / FS, 500, 4200, lambda u: np.interp(u, np.arange(n) / n, (v / v.max()) ** 1.2), 60, .5)[:n], 20), -11, -8 * s, 6, 1.5)
    return _fin(rng, n, L, .262, .1, .014, 1.4, -17, .36, 3800, -56, parts)
def s_spin(rng, b0=46, b1=100, parts=None):
    """整个人转一圈，裙子全甩开，左手那片刃跟着抡过来；刃停了，裙子还得再扫半圈才落"""
    n = smp((b1 - b0) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .06, .14); dress(add, rng, line('hem', b0, b1) * e, 0); add('left', slice_(rng, line('L', b0, b1) * e, .0044), 0, -10, -2, 1.4); add('right', slice_(rng, line('R', b0, b1) * e, .0090), -10, 18, 4, 1.6)
    return _fin(rng, n, L, .46, 0., .02, 1.35, -15, .40, 3200, -56, parts)
def s_skim(rng, b0=126, b1=172, parts=None):
    """蹲下去拿腿扫：裙摆贴着大理石一整片地拖过去，"唰——"，低、宽，听得出是从脚底下来的"""
    n = smp((b1 - b0) / 60); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = edges(n, .10, .16); v = (.55 * line('hem', b0, b1) + .55 * line('fL', b0, b1)) * e; u = v / v.max(); dress(add, rng, v, 0, 30, -48, air=1.3, fine=.8, top=7.)
    add('floor', unit(_slide(rng.standard_normal(n), 620 + 1500 * u, .8, FS) * np.exp(wander(rng, n, 40, .30)) * u ** 1.5, 25), -3, 4, -50, 1.6); add('low', unit(bp(rng.standard_normal(n), 70, 240, 1) * np.exp(wander(rng, n, 22, .35)) * u ** 2, 30), -6, 0, -46, 1.7); add('blade', slice_(rng, line('R', b0, b1) * e, .0095), -14, 20, 4, 1.7)
    return _fin(rng, n, L, .31, 0., .02, 1.4, -15, .40, 2800, -56, parts)
def s_lift(rng, b0=172, b1=210, parts=None):
    """右手那片从底下往上撩：先提一口气，再"嗖"地上来"""
    n = smp((b1 - b0) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .08, .07); v = line('R', b0, b1) * e; add('right', slice_(rng, v, .0036, 5.4, pw=3.6), 0, 8, -10, 1.4); add('low', unit(bp(rng.standard_normal(n), 85, 300, 1) * (v / v.max()) ** 2.2, 25), -11, 0, -10, 1.6); dress(add, rng, line('hem', b0, b1) * e, -7)
    return _fin(rng, n, L, .478, .1, .014, 1.4, -17, .36, 3800, -56, parts)
def s_mate(rng, T=.11, parts=None):
    """两片刃在头顶上交叉、扣到一根轴上：刃贴着刃轻轻一擦，"嚓、咔"，剪子拼成了"""
    D = .62; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); e = np.exp(-.5 * ((t + .03) / np.where(t < -.03, .035, .020)) ** 2); add('rub', unit(hp(drawn(rng, n, e, 2100, 4600, 1., 260, .7, .08), 900, 1), 12), -11, -6, 40, 1.6); add('blade', hone(rng, e, ring=.06, dense=3600), -4, 6, 42, 1.5, False)
    add('pin', z(unit(steel(rng, ring=.030, v=2.2, stiff=4e8), 4), T), -2, 0, 42, 1.6, False); add('seat', z(unit(knock(rng, 330, .022, 1.4), 8), T), -9, 0, 38, 1.7); return _fin(rng, n, L, T, .1, .006, 1.4, -14, .55, 3600, -56, parts)
def s_gape(rng, D=.92, parts=None):
    """举过头顶憋着，剪口一点一点张开：钢在轴上慢慢地磨，涩着走，隔一会儿挪过一格。很轻，是让人屏住气的"""
    n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = np.clip(t / .2, 0, 1) ** 1.4 * (.45 + .55 * (t / D) ** 1.5) * np.clip((D - t) / .05, 0, 1); g = np.exp(wander(rng, n, 9, .5) + wander(rng, n, 46, .4)); add('grind', unit(_slide(rng.standard_normal(n), 1500 + 1500 * t / D, 1.0, FS) * e * g, 60), -4, -5, 42, 1.6); add('blade', unit(hone(rng, np.clip(e * g, 0, 1.6), ring=.08, dense=1500, mix=.35), 60), -3, 8, 42, 1.5, False)
    q = np.sort(np.r_[rng.uniform(.18, .45, 1), rng.uniform(.5, D - .10, 2)]); x = np.zeros(n)
    for a in q: put(x, unit(snap(rng, np.array([900., 1480, 2300, 3700]) * rng.uniform(.9, 1.1), (.012, .010, .008, .006), 4.5e-5, 2, .0008), 3), a, rng.uniform(.3, .8) * (.5 + .5 * a / D))
    add('slip', unit(x, 6), -10, 0, 42, 1.6, False); return _fin(rng, n, L, D - .12, 0., .02, 1.3, -14, .50, 3400, -54, parts)
def s_shut(rng, T=.150, parts=None):
    """整把剪子合上，"嚓——咔！"：两条刃咬着滑到头，越滑越快；合死那一下又厚又干，不留"叮"的尾巴，声音也比架住的那一声低一截，两样分得开。两只脚同时钉在地上"""
    D = 1.05; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); g = t + .012; u = np.clip(1 + g / (T - .012), 0, 1); e = u ** 1.7 * np.where(g < 0, 1., np.exp(-np.maximum(g, 0) / .005)); f = 1900 + 3300 * u ** 1.4          # 刃在合死前十来毫秒就滑到头了，那一下才单独听得见
    add('rub', hone(rng, e), 0, 0, 6, 1.4, False); add('slide', unit(hp(_slide(rng.standard_normal(n), f, 1.3, FS), 900, 1) * np.exp(wander(rng, n, 480, .75) + wander(rng, n, 60, .2)) * e, 8), -8, 0, 6, 1.4, False); v = line('R', 309.5, 309.5 + D * 60) * edges(n, .02, .05); add('air', slice_(rng, v, .0070, 3.8), -16, 0, 4, 1.5)
    add('snap', z(unit(steel(rng, ring=.085, v=8., stiff=1.6e9), 4), T), 0, 4, 4, 1.4, False); add('snap2', z(unit(steel(rng, ring=.055, v=5., stiff=9e8, th=.0110), 4), T + rng.uniform(.011, .016)), -4, -4, 2, 1.5, False)
    add('knock', z(unit(knock(rng, 128 * rng.uniform(.95, 1.05), .055, 1.9), 20), T), -12, 0, -16, 1.8); add('feet', z(unit(thud(rng, .0020, .008, -1., -2.), 12), T + rng.uniform(.006, .016)), -16, 0, -48, 1.8); return _fin(rng, n, L, T, .5, .006, 2.0, -15, .55, 4200, -58, parts)          # 裙子的声音不能放在这儿：跟着这一下散开来，就成了开枪。它另有一声（ebb）
def s_ebb(rng, b0=331, b1=364, parts=None):
    """合死了，人还探着，裙子顺着劲往前扑一下，再落"""
    n = smp((b1 - b0) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .05, .18); dress(add, rng, line('hem', b0, b1) * e, 0, top=6.); return _fin(rng, n, L, .16, 0., .02, 1.3, -16, .36, 2800, -54, parts)
def s_home(rng, b0=434, b1=500, parts=None):
    """借着劲转一圈回去：裙子全甩开，两片刃一前一后收到身边，末了裙摆"沙"地落下来"""
    n = smp((b1 - b0) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .08, .20); dress(add, rng, line('hem', b0, b1) * e, 0); add('left', slice_(rng, line('L', b0, b1) * e, .0085), -7, -16, 2, 1.6); add('right', slice_(rng, line('R', b0, b1) * e, .0080), -4, 14, 4, 1.5); return _fin(rng, n, L, .54, 0., .02, 1.35, -15, .40, 3000, -56, parts)
def s_twirl(rng, a=14, b=98, parts=None):
    """没逮着他，拧着身子转回来面朝他"""
    n = smp((b - a) / 60); L, z, add = _lay(rng, n, 0.); e = edges(n, .08, .22); dress(add, rng, line('hem', a, b, 'hui') * e, 0); add('left', slice_(rng, line('L', a, b, 'hui') * e, .0085), -6, -16, 2, 1.6); add('right', slice_(rng, line('R', a, b, 'hui') * e, .0085), -6, 16, 4, 1.6); return _fin(rng, n, L, .56, 0., .03, 1.35, -15, .40, 3000, -56, parts)
def s_settle(rng, D=.90, parts=None):
    """转完了，抱着那个空位置站住：一身绸子一层一层落到地上，"沙……" """
    n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); v = 4.6 * np.sin(np.pi * np.clip(t / D, 0, 1) ** .62) ** 1.4 * np.exp(-t / .55); dress(add, rng, v, 0, 24, -48, air=.35, fine=1.2, top=6.); add('fold', unit(rub(rng, D, 420, 3600, lambda u: np.exp(-.5 * ((u - .22) / .12) ** 2) + .5 * np.exp(-.5 * ((u - .48) / .12) ** 2), 40, .7)[:n], 30), -5, 6, -46, 1.6); return _fin(rng, n, L, .20, 0., .02, 1.25, -15, .40, 2800, -52, parts)
def s_reel(rng, T=.07, parts=None):
    """挨了一刀，往后一让：裙子一抖，刃跟着晃开"""
    D = .50; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); v = 7. * np.exp(-.5 * (t / np.where(t < 0, .030, .075)) ** 2); dress(add, rng, v, 0, 24, -28, top=8.); add('blade', slice_(rng, 24 * np.exp(-.5 * ((t + .005) / np.where(t < 0, .024, .040)) ** 2), .0085), -9, 14, 0, 1.5); return _fin(rng, n, L, T, 0., .02, 1.35, -17, .32, 3000, -56, parts)

# ================= 脚、线、别的零碎 =================
def s_heel(rng, lead=.004, parts=None):
    """细高跟点在大理石上，轻轻一下。大屋子，后头跟着一点点回声"""
    D = .34; n = smp(D); L, z, add = _lay(rng, n, lead); a = 6 * rng.choice([-1, 1]); add('spike', z(spike(rng)), 0, a, -48, 1.8); add('sole', z(unit(tap(rng, 6, 1.6e-4, .0026, .09), 5), rng.uniform(.014, .026)), -9, a, -48, 1.8); add('stone', z(unit(thud(rng, .0011, .0030, -8., -2., .2), 10)), -10, a, -50, 1.8); return _fin(rng, n, L, lead, .2, .004, 1.5, -13, .55, 4200, -54, parts)
def s_stamp(rng, lead=.004, parts=None):
    """腿从齐胸高甩下来，跟钉在地上：石头"咔"地一下，底下跟着闷一声"""
    D = .60; n = smp(D); L, z, add = _lay(rng, n, lead); a = 5 * rng.choice([-1, 1]); add('spike', z(spike(rng, 1.25)), 0, a, -48, 1.8); add('sole', z(unit(tap(rng, 8, 1.5e-4, .0024, .09), 5), rng.uniform(.008, .014)), -5, a, -48, 1.8); add('stone', z(unit(thud(rng, .0014, .0055, -2., -2., .3), 12)), -3, a, -50, 1.8); add('body', z(unit(knock(rng, 112, .050, 1.6), 18)), -9, 0, -40, 1.9)          # 裙子落下来那点声音不放在这儿：试过，再轻再晚，跟着这一下散开都像放炮。那一段的裙子在“转一圈砍”里
    return _fin(rng, n, L, lead, .35, .005, 1.7, -14, .55, 3600, -56, parts)
def s_seam(rng, lead=.004, parts=None):
    """砍进去一刀，缝着她的线断一针：两三股先松，最后一股"嘣"地断开，布跟着张了口"""
    D = .46; n = smp(D); L, z, add = _lay(rng, n, lead); a = 8 * rng.choice([-1, 1]); q = np.sort(rng.uniform(.0, .030, 2)); x = np.zeros(n)
    for t0, g in zip(np.r_[q, .042], (.35, .5, 1.)): put(x, stitch(rng, .15), lead + t0, g)
    add('thread', unit(x, 4), 0, a, 2, 1.3, False); add('rip', z(unit(rip(rng, .050, 1300, 4200, 4.4e-5, .1), 10), .040), -8, -a, 0, 1.4); k = smp(.20); add('slack', z(unit(linen(rng, .12, 320, 2600, .012), 8), .046), -10, a, -6, 1.5); return _fin(rng, n, L, .046, .2, .004, 1.6, -17, .32, 4200, -56, parts)
def s_hook(rng, T=.004, parts=None):
    """他这一刀被两片刃夹住了：钢咬着钢，顺着刀身"嘶"地滑到头，脱开"""
    D = .58; n = smp(D); t = np.arange(n) / FS - T; L, z, add = _lay(rng, n, 0.); W = .17 * rng.uniform(.92, 1.1); u = np.clip(t / W, 0, 1); e = np.where((t > 0) & (t < W), np.sin(np.pi * u ** .8) ** 1.1, 0.); add('bite', z(unit(steel(rng, L=.9, ring=.035, v=2.6, stiff=5e8), 4), T), -3, 5, 2, 1.4, False)
    add('slide', unit(hp(_slide(rng.standard_normal(n), 2300 + 2300 * u, 1.2, FS), 900, 1) * np.exp(wander(rng, n, 420, .7)) * e, 12), -8, -5, 2, 1.4, False); add('blade', hone(rng, e, .9, .06, 1700., -2., 4200), 0, 6, 4, 1.3, False); add('off', z(unit(tap(rng, 3, 6e-5, .0009, .05), 2), T + W), -9, 6, 4, 1.3, False); return _fin(rng, n, L, T + W * .45, 0., .02, 1.45, -16, .40, 4200, -56, parts)
def s_rustle(rng, parts=None):
    """抱着空位置慢慢晃：绸子蹭着绸子，若有若无"""
    D = rng.uniform(.75, 1.0); n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); s = rng.choice([-1, 1]); v = 2.6 * np.sin(np.pi * np.clip(t / D, 0, 1) ** rng.uniform(.8, 1.2)) ** 1.6 * np.exp(wander(rng, n, 5, .25)); add('silk', gown(rng, v, .25, 1.2, 4.), 0, -14 * s, -38, 1.7); return _fin(rng, n, L, D * .5, 0., .02, 1.2, -15, .40, 2800, -52, parts)
def s_pawl(rng, lead=.004, parts=None):
    """顶上那只八音盒走过一齿：小铜爪子落进轮子的齿里，"嗒"，隔着一屋子空气，发闷"""
    D = .46; n = smp(D); L, z, add = _lay(rng, n, lead); f = np.array([1180., 1870, 2760, 4200]) * rng.uniform(.93, 1.07) * rng.uniform(.96, 1.04, 4); k = smp(.1); x = np.diff(push(k, .00030, .0010), prepend=0.); add('pawl', z(unit(modes(x, f, [.016, .013, .010, .007], [1, .9, .6, .4]), 4)), 0, 4, 58, 1.9); add('box', z(unit(board(rng, k, .0012, .003, 380, .6), 8), .0008), -6, 0, 58, 1.9); add('drag', z(unit(bp(rng.standard_normal(k), 1200, 4200, 1) * push(k, .0010, .007), 6), .003), -12, 0, 58, 1.9)
    return _fin(rng, n, L, lead, .1, .005, 1.3, -10, .70, 2600, -52, parts)
def pull(rng, T=.47, parts=None):
    """架不住：跟别的怪同一口往回吸的气，越吸越沉，到打过来的那一刻收住。水换成绸子：满屋子的布都往她那儿抽"""
    D = T + .20; n = smp(D); t = np.arange(n) / FS; L, z, add = _lay(rng, n, 0.); e = swell(t, T, 1.9, .022); f = 1100 * (260 / 1100) ** np.clip(t / T, 0, 1); add('suck', unit(_slide(rng.standard_normal(n), f, 1.1, FS) * np.exp(wander(rng, n, 42, .45)) * e, 25), 0, 0, -30, 1.5); add('deep', unit(bp(rng.standard_normal(n), 62, 230, 1) * np.exp(wander(rng, n, 16, .35)) * e ** 1.2, 30), -2, 0, -40, 1.7)
    for s, az in (('l', -36), ('r', 36)): w = swell(t, T, 2.6, .012); q = swept(rng, n, 4200 * w); add('silk_' + s, unit(bp(grit(rng, q, rng.lognormal(0, .8, len(q)) * rng.choice([-1, 1], len(q)), 5e-5, D, 1.7)[:n], 800, 5200, 1) * np.exp(wander(rng, n, 60, .4)) * w ** .6, 25), -8, az, -20, 1.7)
    return _fin(rng, n, L, T, 0., .02, 1.3, -17, .32, 2400, -50, parts)
def pull2(rng, parts=None): return pull(rng, .333, parts)

SILK = '24_裁缝/'
FOES.update(
    pull=(pull, '11_怪的记号/架不住_绸往回抽', 3, 36, .47, 'water'), pull2=(pull2, '11_怪的记号/架不住_绸_短', 3, 36, .333, 'water'),
    whirl=(s_whirl, SILK + '头一转', 3, 36, .80, 'silk'), over=(s_over, SILK + '从头顶劈', 3, 42, .262, 'air'), spin=(s_spin, SILK + '转一圈砍', 3, 42, .46, 'silk'), skim=(s_skim, SILK + '拿腿扫', 3, 40, .31, 'silk'), lift=(s_lift, SILK + '往上撩', 3, 40, .478, 'air'),
    mate=(s_mate, SILK + '两片刃扣上', 3, 20, .11, 'steel'), gape=(s_gape, SILK + '剪口张开', 2, 12, .80, 'steel'), shut=(s_shut, SILK + '合上', 3, 88, .150, 'steel'), ebb=(s_ebb, SILK + '合上以后裙子扑一下', 2, 17, .16, 'silk'),
    home=(s_home, SILK + '转回去', 3, 30, .54, 'silk'), twirl=(s_twirl, SILK + '拧回来', 3, 32, .56, 'silk'), settle=(s_settle, SILK + '裙子落定', 3, 9, .20, 'silk'), reel=(s_reel, SILK + '挨了一让', 4, 22, .07, 'silk'),
    heel=(s_heel, SILK + '鞋跟', 6, 11, .004, 'heel'), stamp=(s_stamp, SILK + '腿甩下来钉在地上', 3, 28, .004, 'heel'), seam=(s_seam, SILK + '断一针', 5, 30, .046, 'thread'), hook=(s_hook, SILK + '夹住他的刀', 3, 30, .080, 'steel'),
    rustle=(s_rustle, SILK + '绸子蹭着', 5, 6, .43, 'silk'), pawl=(s_pawl, SILK + '八音盒走一齿', 5, 8, .004, 'tick'))
