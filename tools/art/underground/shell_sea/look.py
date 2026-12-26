"""空壳静海，新画法：东西摆的地方、镜头、路都和 room.py 那一版一样，换的是料子、光和主角。存成“空壳静海新”，和旧的并排看。
用法：look.py 搭       空壳换新的形，别的照旧重搭一遍（一分钟）
      look.py [快]     打光、配色，存给游戏
      look.py 只配     光用上回算好的，重配
      look.py 只改     只换材质、水、雾"""
import math, os, pickle, sys, time, numpy as np
os.environ['SEA_WORK'] = os.environ.get('LOOK_SEA_WORK', os.path.expanduser('~/work/underground/空壳静海新'))
import plan as p
import kit as k, light as l, pack, build as b, room as r
from kit import M, fbm, ss, unit
from light import LUM
from plan import A
from style import forms, probe
NAME = '空壳静海新'


# ---------- 空壳：几片大壳板，一片压一片 ----------
def shell(seed, wide, face, rows=30, cols=26, fire=True):
    """一只空壳：圆滚滚的一个穹，三四片宽窄不一的壳板叠出来，前一片的边压在后一片上头，边外头一道软的影子。口是圆头的小拱，边很薄，里头光滑，只套着浅浅的两层。
    用法和返回同 build.shell。"""
    g = k.rng(seed); w = wide / 2; f = np.linspace(-.30, np.pi + .30, cols + 1); co, si = np.cos(f), (np.sin(f) + .2955) / 1.2955; tall, long = g.uniform(1.46, 1.56), g.uniform(1.05, 1.35); peak = g.uniform(.02, .12); up = .06 / w
    def ring(a, h, x, pt, back): y = -a * np.sign(co) * np.abs(co) ** (1 + .55 * pt); z = h * np.maximum(si, 0) ** (1 - .06 * pt); X = np.stack([x - back * (z / 1.6) ** 1.3, y, z], -1); return np.vstack([X[0] + [0, 0, -.22], X, X[-1] + [0, 0, -.22]])
    t0 = .30; few = wide * rows < 14; n = 3 if wide > 1.45 else 2 if wide > .8 else 1; S = np.sort(np.array({3: (.62, 1.08, 1.66), 2: (.78, 1.42), 1: (1.0,)}[n]) * g.uniform(.90, 1.12, n)); step = .052 if not few else .050; f2 = np.r_[f[0], f, f[-1]]; lean = g.normal(0, .07, n); sway = np.stack([lean[i] * np.cos(f2) + .075 * fbm(np.c_[f2 * .8, 0 * f2 + 7 * i, 0 * f2], seed + 40 + i, 2) for i in range(n)])          # 每道边自己歪着走，不是一圈圈同心的
    t = np.unique(np.r_[np.linspace(t0, 3.13, rows), np.ravel(S[:, None] + ([-.05, -.006, .006, .06] if few else [-.10, -.045, -.018, -.005, .004, .016, .040, .085, .15]))]); tint = g.normal(0, .025, n + 1)
    G, lit, tone = [], [], []; hot = A(.68, 0, .24 + .08 / w); near = lambda R, q: np.exp(-np.linalg.norm((R - hot) * [1, 1, .74], axis=1) / q)
    for x, a, h, c in ((.10, .002, .02, .9), (.105, .08, .20, .55), (.14, .150, .36, .60), (.24, .195, .46, .70), (.37, .215, .505, .82), (.445, .221, .520, 1.0), (.455, .224, .525, .40), (.462, .240, .550, .62), (.50, .252, .572, .97), (.63, .264, .600, 1.0), (.745, .270, .612, 1.0), (.790, .272, .615, 1.02), (.800, .275, .618, .42), (.808, .286, .634, .66), (.86, .294, .648, 1.0), (.925, .300, .656, 1.04), (.950, .306, .664, 1.10), (.960, .312, .670, 1.16)): R = ring(a * .96, h * 1.10, x, .55, .10); G.append(R); lit.append(.07 + .90 * near(R, .27)); tone.append(np.full(len(R), c))
    for T in t:
        T2 = T + np.array([np.interp(T, np.r_[t0, S, 3.2], np.r_[0, sway[:, i], 0]) for i in range(len(f2))]); T2 = np.clip(T2, t0, 3.135); q = int((T > S).sum()); lo, hi = np.r_[t0, S][q], np.r_[S, np.pi + .3][q]; e = min(max((T - lo) / (hi - lo), 0), 1); a = T - lo; z = hi - T
        up_ = 1 - (step * (1 - float(ss(0, .75, e))) if q else 0) + (.007 * math.exp(-(z / .045) ** 2) if q < n else 0); s = np.maximum(np.sin(T2), .012); mix = ss(t0, t0 + .5, T); c_ = np.cos(T2); y_ = -np.sign(np.r_[co[0], co, co[-1]]) * np.abs(np.r_[co[0], co, co[-1]]) ** (1 + .55 * (.55 * (1 - mix) + peak * mix)); z_ = np.maximum(np.r_[si[0], si, si[-1]], 0) ** (1 - .06 * (.55 * (1 - mix) + peak * mix)) * tall * s ** .68 * up_; x_ = np.where(c_ > 0, c_, c_ * long) - .15 * ss(2.4, 1.2, T) * (z_ / 1.6) ** 1.3
        R = np.stack([x_, y_ * s ** .94 * up_, z_], -1); R = R * (1 + .020 * fbm(np.c_[b.f_(R, 1.0), np.full(len(R), T * .9)], seed, 2)[:, None] * mix); R[0, 2] -= .22; R[-1, 2] -= .22; G.append(R); lit.append(.10 * near(R, .42))
        dark = (.62 * math.exp(-a / .035) + .34 * math.exp(-a / .20)) if q else 0; tone.append((.66 + .36 * ss(-.05, 1.2, R[:, 2])) * (1 + tint[q]) * (1 - dark * (.55 + .45 * ss(-.4, .3, fbm(np.c_[b.f_(R, 1.1), np.full(len(R), q * 5.0)], seed + 6, 2))) + (.42 * math.exp(-(z / .018) ** 2) if q < n else 0)) + .09 * fbm(R * 1.5, seed + 3, 3) + .05 * fbm(R * 4.0, seed + 4, 2))
    V1, F1, _ = k.grid(np.stack(G)).tris(); lit, tone = np.concatenate(lit), np.concatenate(tone); a = np.arange(9) * 2 * np.pi / 9; V2 = np.vstack([[.68, 0, 1.55 * up]] + [np.c_[.68 + q * np.cos(a), q * np.sin(a), 0 * a + z * up] for q, z in ((.05, 1.45), (.085, 1.0), (.16, .35), (.19, -.2))]); n_ = np.arange(9); F2 = np.vstack([np.c_[0 * n_, 1 + n_, 1 + (n_ + 1) % 9]] + [np.vstack([np.c_[q + n_, q + 9 + n_, q + 9 + (n_ + 1) % 9], np.c_[q + n_, q + 9 + (n_ + 1) % 9, q + (n_ + 1) % 9]]) for q in (1, 10, 19)])          # 火苗底下的一小坨蜡
    V = np.vstack([V1, V2]) * w; F = np.vstack([F1, F2 + len(V1)]); lit = np.r_[lit, .10 + .70 * near(V2, .30)] * (1 if fire else .08); tone = np.r_[tone, np.full(len(V2), .95)]; c, s_ = math.cos(face), math.sin(face); return np.c_[V[:, 0] * c - V[:, 1] * s_, V[:, 0] * s_ + V[:, 1] * c, V[:, 2]], F, tone, np.clip(lit, 0, 1), A(.68 * c * w, .68 * s_ * w, 1.4 * up * w)


# ---------- 石塔、石头 ----------
class Whole:
    def __init__(s, q): s.q = q
    def tris(s): return s.q
def tower(seed, R, H, kind, rows=90, cols=64, detail=1.0): return Whole(forms.tower(seed, R, H, kind, 0))
def tall(seed, x, y, R, H, kind, tris, turn=0.0): V, F, C = forms.tower(seed, R, H, kind, 2 if tris > 3500 else 1); return k.move((x, y, -.4), 1.0, rz=turn)(V), F, C
def cut(P, fires):
    """面切细，光才有地方落。石头不再凿一道道碎的脊，只留大的劈面。"""
    from scipy.spatial import cKDTree
    T = cKDTree(fires); out = {}; lamp = lambda X: np.interp(T.query(X)[0], [.5, 1.6, 3.2, 6], [.12, .23, .50, 9.0])
    for n, (V, F, C, _) in P.items():
        if n.startswith('崖'): size, long, lean, deep, seed = r.HOW[n]; V, F, C = l.carve(V, F, C, lambda X: np.full(len(X), .8), lambda X, N: deep * .55 * (k.ridges(X, seed, size * 1.6, long, lean) + .25))
        elif n in ('街', '塔', '门', '洞', '滩', '石'): V, F, C = l.refine(V, F, C, lamp if n != '洞' else lambda X: np.full(len(X), .35), 4)
        out[n] = l.corners(V, F, C, 38 if '壳' in n else 26 if n == '塔' else 34 if n in ('石', '滩', '挂') else 44)
    return out


def city():
    """天边那座亮着的城，照图上的样子：当中一根针，两边几根往里弯的石柱围成一顶冠，底下一团亮；越往下越化进雾里。返回 (V, F, 深浅), 多亮。"""
    c = p.at(p.CITY[0], p.CITY[1], p.CITY[2]); out, lit = [], []
    def put(V, F, e): out.append((V + [c[0], c[1], 0], F, np.ones(len(V)))); lit.append(np.asarray(e, float))
    V, F, _ = k.lathe(np.array([(1.9, 0), (1.7, 24), (1.25, 33), (.95, 40), (1.25, 40.6), (.75, 41.4), (.62, 49), (1.0, 49.6), (.42, 50.6), (.30, 56), (0, 62)]), 10, .3).tris(); put(V, F, ss(18, 34, V[:, 2]) * 1.0); V, F, _ = k.lathe(np.array([(0, 26.5), (1.7, 28), (2.2, 31), (1.8, 34), (1.2, 36.5)]), 10, .1).tris(); put(V, F, .85 * ss(25, 33, V[:, 2]))
    for dx, top, w, bow, e in ((-5.6, 51, .75, 1.6, .62), (5.8, 48.5, .80, 1.7, .55), (-8.4, 41, .7, 1.3, .30), (8.8, 43, .7, 1.4, .34), (-3.0, 45, .45, .5, .42), (3.1, 44, .45, .5, .36), (12.5, 33, .8, .8, .18), (-12.0, 31, .8, .8, .16)):
        z = np.linspace(0, 1, 9); x = dx - np.sign(dx) * bow * np.clip(z - .55, 0, 1) ** 1.8 * 5.0; r = w * (1.25 - .75 * z ** 2); a = np.arange(7) * 2 * np.pi / 6; V = np.stack([x[:, None] + r[:, None] * np.cos(a), abs(dx) * .4 + r[:, None] * np.sin(a), np.repeat(z[:, None] * top, 7, 1)], -1); V, F, _ = k.grid(V).tris(); put(V, F, e * ss(14, 38, V[:, 2]) * (.55 + .45 * ss(.7, 1.0, V[:, 2] / top)))
    for x0, x1, top, e in ((-5.4, 5.4, 37, .20), (-8.2, 8.4, 31, .13), (-12, 12.4, 24, .07)): V, F, _ = k.box((x0, 1.5, 0), (x1, 3.0, top)).tris(); put(V, F, e * ss(8, 28, V[:, 2]))
    V, F, C = k.join(out); return (V, F, C, None), np.concatenate(lit).astype(np.float32)
def crowd(n=620):
    """水边上再添一层小圆壳：天边那一线是它们亮出来的。"""
    g = k.rng(77); _, _, _, height = b.isles(); P = np.c_[g.uniform(-200, 240, 26000), 40 + 200 * g.random(26000) ** 1.2]; h = height(P); w = k.fbm(np.c_[P / 11, 0 * P[:, 0]], 5, 2); P = P[(h > -.08) & (h < .38) & (np.abs(P[:, 0]) < .95 * P[:, 1] + 30) & (w > -.05)][:n]; h = height(P); out, lit = [], []
    for i, (x, y) in enumerate(P): r = g.uniform(.30, .75) if i % 3 else g.uniform(.7, 1.35); r *= .7 + .3 * min(y / 100, 1.4); big = p.F * r / y; V, F, C = b.pearl(1700 + i, r, 4 if big < 5 else 6); e = np.exp(-np.linalg.norm(V - A(g.normal(0, .4), -.75, .25) * r, axis=1) / (.55 * r)) * (1.0 if i % 4 == 0 else .3) + .22; out.append((V + [x, y, h[i] - .1], F, C)); lit.append(e)
    return out, lit
def dress():
    """build.py 搭完以后换上：城、天边那一线小壳。"""
    P = k.load(f'{p.WORK}/海.npz'); P['城'], e = city(); np.save(f'{p.WORK}/亮_城.npy', e); more, lit = crowd(); P['小壳'] = (*k.join([P['小壳'][:3]] + more), None); np.save(f'{p.WORK}/亮_小壳.npy', np.concatenate([np.load(f'{p.WORK}/亮_小壳.npy')] + lit).astype(np.float32)); k.save(f'{p.WORK}/海.npz', P)


# ---------- 料子 ----------
SEEN = dict(mist_seen=(.115, .138, .165), mist_dir=r.GLOW, key=(-.42, .66, -.62, 1.0), key_col=(.62, .70, .82))
stone = lambda **q: dict(dict(shader='stone', tex='纹_湿石', gain=2.0, **SEEN), **q)
wax = lambda **q: dict(dict(shader='wax', along='纹_珠', body=(.66, .665, .655), gain=1.25, **SEEN), **q)
UP = (0, 1, 0)
MATS = {
    '塔': stone(body=(.0190, .0170, .0165), tile=3.0, wide=11.0, bump=.75, bump_wide=.6, wet=.55, film=1.0, lamp_film=1.2, ridge=.10, fibre=UP + (2.0,), farther=-60.0),
    '远塔': stone(body=(.012, .0122, .0135), tile=8.0, wide=23.0, bump=.8, wet=.1, film=.3, fibre=UP + (2.6,), farther=-75.0),
    '中塔': stone(body=(.0140, .0134, .0140), tile=8.0, wide=27.0, bump=.8, wet=.2, film=.8, ridge=.06, fibre=UP + (4.0,), farther=-15.0),
    '中塔近': stone(body=(.0150, .0140, .0142), tile=6.0, wide=21.0, bump=.8, wet=.3, film=1.0, ridge=.08, fibre=UP + (4.0,), farther=-30.0),
    '岩': stone(body=(.0100, .0090, .0086), tile=2.6, wide=6.8, bump=.55, bump_wide=.75, wet=1.0, film=.85, lamp_film=1.8, ridge=.05),
    '洞': stone(body=(.0120, .0105, .0098), tile=4.2, wide=11.0, bump=.35, bump_wide=.5, wet=.5, film=.4, lamp_film=.35, ridge=.0),
    '崖': stone(body=(.0085, .0080, .0081), tile=4.0, wide=13.0, bump=.40, bump_wide=.9, wet=.6, film=.7, ridge=.12, fibre=UP + (2.6,)),
    '顶': stone(body=(.020, .022, .025), tile=26.0, wide=70.0, bump=1.0, bump_wide=1.0, wet=.1, film=.25, fibre=(0, .7, .7, 2.0), gain=9.0),
    '挂': stone(body=(.0095, .0095, .0103), tile=6.0, wide=19.0, bump=.6, bump_wide=.8, wet=.4, film=.9, fibre=UP + (3.0,), gain=3.0),
    '帘远': stone(body=(.012, .0126, .0142), tile=13.0, wide=37.0, bump=.9, bump_wide=1.0, wet=.1, film=.5, fibre=UP + (3.0,), gain=9.0),
    '街': stone(body=(.0110, .0104, .0104), tile=2.2, wide=7.0, bump=.4, bump_wide=.4, wet=1.0, film=.65, lamp_film=1.8, ridge=.25),
    '壳': wax(),
    '小壳': wax(grain=0.0, body=(.60, .605, .60)),
    '城': dict(r.MATS['城'], self=(.62, .66, .70), farther=-230.0),
}


SHAFTS = [(39.0, 17.4, 1.5, 2.2), (-16.4, 15.8, 1.3, 1.6)]          # 洞顶裂缝里漏下来的两道冷光：落在哪、多粗、多亮。都在图上那个镜头外头，人走到那儿衬在它前头
def mix():
    from scipy.spatial import cKDTree
    t = time.time(); parts, lit, own, at, B, E, X, Mo, cold, key, see = pickle.load(open(r.WARMED, 'rb')); items = []
    for n, (V, F, C, N) in parts.items():
        m = '洞' if n == '洞' else next(m for q, m in r.WHAT if n == q or n.startswith(q + '_')); s = at[n]; e, q, o = B[n]; f = l.calm(E[s] @ LUM, 7.0)[:, None]; w = m in ('壳', '小壳'); back = cold[s] * r.BEHIND[3] * (.0 if w else r.BACK.get(n, 1.0)); top = key[s] * r.KEY[3] * (1.0 if w else .5)
        if w: lean = ss(-.30, 1.0, N @ unit(A(.42, -.18, .89))); e = e * (.05 + .72 * lean ** 1.6)[:, None]; top = top * (.03 + 1.95 * lean ** 1.8)          # 冷光从头顶偏右来，往左、往下暗下去
        if m in '岩崖街': top = top + sum(w_ * np.exp(-((V[:, 0] - x_) ** 2 + (V[:, 1] - y_) ** 2) / r_ ** 2) * np.clip(N[:, 2], 0, 1) for x_, y_, r_, w_ in SHAFTS)
        x, d = l.mix(e, q, E[s] * f + back[:, None] * r.COLD + top[:, None] * (A(.90, .97, 1.08) if w else A(.97, .99, 1.02)), Mo[s] * f + (.35 if not w else 1.0) * (back[:, None] * unit(r.BEHIND[0] - V) + top[:, None] * unit(r.KEY[0] - V))); x = x / np.pi
        if w: x = .35 * x + .65 * l.soften(V, F, x, 6 if n == '壳' else 1)          # 光渗进去会往旁边走，影子边是软的
        if m in '岩崖洞': x, d, o = l.unbury(V, x, d, o)
        if m == '岩':          # 比路还靠镜头的乱石是一道黑的前景：人和灯都在它后头
            i = cKDTree(p._P[::4, :2]).query(V[:, :2])[1]; q_ = 1 - .84 * ss(.8, 3.0, p._P[::4, 1][i] - V[:, 1]); x = x * q_[:, None]; o = o * q_
        z = dict(名=n, 材=m, V=V, N=N, F=F[l.grow(V, F, see[s], 1)[F].any(1)], 深浅=C if w else np.clip(C, .5, 1.4), 光=x, 向=d, 敞=o, 湿=np.clip(1.15 - V[:, 2] / 2.2, .3, 1) if m in '岩崖街' else np.clip(1 - V[:, 2] / 8, .1, 1) if m == '塔' else .3, 块={'顶': 120.0, '帘': 120.0, '帘_远': 120.0, '塔': 60.0, '中塔': 120.0, '中塔_近': 120.0, '远塔': 260.0, '挂': 70.0, '小壳': 160.0, '滩': 40.0, '石': 26.0, '街': 26.0, '壳': 26.0, '城': 300.0}.get(n, 20.0))
        if n == '壳': z['亮'] = np.where(own[:, 0] >= 0, np.maximum(inner(V, own[:, 0].astype(int), N), .46 * lit[n] ** 1.35), np.where(own[:, 0] == -2, .95 * lit[n] ** 1.3, 0)).clip(0, 1); z['纹'] = own[:, 1:]
        elif n in lit: z['亮'] = lit[n] ** 1.2 if n == '小壳' else lit[n]
        if m in '塔岩崖街顶挂' or m in ('中塔近', '帘远'): z['杂'] = l.worn(V, F, N)
        items.append(z)
    np.save(f'{p.WORK}/人光.npy', np.array([man(items)], object), allow_pickle=True); pack.save(f'{r.STAGE}/{NAME}', items, about(), size=16.0); print('配好', round(time.time() - t, 1), 's')
def inner(V, j, N):
    """火从壳里头透到外皮上还剩几成：离火越远、穿过的蜡越厚越暗；拱板下半截、口边上最亮。"""
    Q = np.load(f'{p.WORK}/灯.npy'); q = Q[j.clip(0)]; w = q[:, 3] * 1.9; d = V - q[:, :3] - np.c_[0 * w, 0 * w, .10 * w]; far = np.linalg.norm(d * [1, 1, .85], axis=1) / w; return np.where(j >= 0, .26 * np.exp(-(far / .17) ** 1.3), 0)
def man(items):
    """主角一路上身上的光。"""
    Q = np.load(f'{p.WORK}/灯.npy'); s = np.arange(1.5, p.LONG, .5); lamps = [(A(x, y, z + .16 * min(q, 1.2)), 1.9 * q * q / np.pi, .12 * q, 14.0 * max(q, 1), 0) for x, y, z, q in Q] + [(A(46.1, 17.8, 2.6), 11.0 / np.pi, .35, 18.0, 0), (r.KEY[0], .5 * r.KEY[3] / np.pi, r.KEY[1], 1200.0, 1), (r.BEHIND[0], r.BEHIND[3] / np.pi, r.BEHIND[1], 900.0, 1)]          # 后两盏是头顶和天边的冷光
    def colour(i):
        m = MATS[i['材']]; n = len(i['V']); c = np.asarray(i['光']) * np.asarray(m['body']) * m.get('gain', 1.0) * np.broadcast_to(np.asarray(i['深浅'], float), (n,))[:, None]
        return c + np.broadcast_to(np.asarray(i.get('亮', 0.0), float), (n,))[:, None] * np.array([1.0, .84, .62]) if i['材'] in ('壳', '小壳') else c
    return probe.man(p.way(s), .5, lamps, items, colour, lambda d: r.sky(d) / np.pi, block=('顶', '帘', '挂', '远塔', '城'))


def about():
    o = r.about(); o['mats'] = MATS; [o.pop(q, None) for q in ('fog_walk', 'mats_walk', 'haze_walk', 'void_walk')]
    o['fog'] = dict(o['fog'], far=(45, 75), low=(.0415, .0585, .0715), high=(.0012, .0017, .0024), band=(0, 68), glow=(.098, .121, .138), pool=(.021, 1.6, 52.0, 0), pool_col=(.076, .092, .108))
    for c in o['clouds']:          # 跟前那几团贴地的雾压薄：人靠灯和水衬出来，不靠垫一层灰
        if -c['at'][2] < 20: c['mat'] = dict(c['mat'], thick=c['mat']['thick'] * (.9 if c['at'][0] > 33 else .5))          # 右头崖下是全场最黑的地方，人要衬在光柱落地散开的那摊雾上
    puff = lambda at, size, col, thick, sc, rag: dict(at=pack.turn(A(*at)).tolist(), size=size, mat=dict(puff='纹_雾', col=col, thick=thick, rag=rag, scale=sc, drift=(.0008, 0), upright=1.0))
    for x, y, w, q in SHAFTS: o['clouds'] += [puff((x, y, 8.6), (w * 2.6, 21), (.17, .205, .245), .30 + .05 * q, (.22, 1.3), .22), puff((x + .3, y - .3, 8.0), (w * 1.1, 19), (.24, .285, .33), .30, (.15, 1.1), .18), puff((x - .6, y - 1.2, 1.5), (w * 8, 4.2), (.120, .146, .175), .72, (.7, .4), .45)]
    o['flame'] = dict(o['flame'], glow=.60, tall=.50, plump=1.25)
    o['lake'] = dict(o['lake'], mat=dict(shader='black', wave='纹_水', shore='图_岸距_静海', puff='纹_雾', net='纹_沫网', chart=o['lake']['mat']['chart'], reach=3.0, use_mirror=True, mirror_gain=.64))
    if os.path.exists(f'{p.WORK}/人光.npy'): o['man'] = dict(np.load(f'{p.WORK}/人光.npy', allow_pickle=True)[0], mat={})
    return o


if __name__ == '__main__':
    r.cut = cut
    if '搭' in sys.argv: b.shell, b.tower, b.tall = shell, tower, tall; b.ALONG[3] = (-13.6, 4.2, 1.2, -60); b.build(); dress(); sys.exit()
    os.makedirs(r.STAGE, exist_ok=True)
    if '只改' in sys.argv: pack.retouch(f'{r.STAGE}/{NAME}', about())
    else: '只配' in sys.argv or (r.chart(), r.shine('快' in sys.argv)); mix()
