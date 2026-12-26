"""蜡根桥：打光，存给游戏。
用法：room.py [快]      全算，约两分钟；存到 STAGE（默认 tools/art/godot/underground/stage）/蜡根桥.bin、.json
      room.py 只配      光用上回算好的，重新配深浅、透光、材质，十来秒
      room.py 只改      只换材质、雾、镜头，一秒"""
import os, pickle, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack, wax
from kit import ss, unit
from light import LUM
from plan import A
from wax import COLD, FIRE
PLAIN = A(.975, .985, 1.06)          # 照在根上的冷光：影子里偏一点青紫
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage')); WARMED = f'{p.WORK}/光.pkl'
KEY = unit(A(-.14, .30, .94))          # 主光：从头顶偏左偏后漏下来，冷的，根的上沿亮、朝人的一面暗
SHEEN = tuple(float(x) for x in pack.turn(KEY)); UP = pack.turn(unit(A(-.05, .80, .60))).tolist(); MIST = (.15, .175, .200)
HOW = {          # 哪面石壁：隔几米一道脊、拉长几倍、往哪边斜、凿多深、第几号、切多粗
    '台_左': (1.7, 3.6, (.28, .05, 1), .62, 61, 1.1), '台_右': (1.7, 4.0, (-.20, .05, 1), .56, 62, 1.1), '崖_右前': (1.8, 3.6, (-.35, .05, 1), .62, 63, 1.1), '崖_左后': (2.3, 5.0, (.12, .05, 1), .90, 64, 1.3), '崖_右后': (2.2, 4.8, (-.22, .05, 1), .85, 65, 1.3), '崖_右后下': (2.4, 5.0, (-.05, .05, 1), .85, 66, 1.5),
    '崖_左头': (1.0, 3.0, (.05, 0, 1), .30, 67, 1.6), '崖_右头': (1.0, 3.0, (.05, 0, 1), .30, 68, 1.6), '碎_底左': (1.1, 2.8, (.25, 0, 1), .28, 69, .9), '碎_底右': (1.0, 2.8, (-.2, 0, 1), .24, 70, .9), '碎_沿1': (.9, 2.6, (.25, 0, 1), .20, 71, .9), '碎_沿2': (.8, 2.6, (.25, 0, 1), .18, 72, .9), '碎_沿3': (.8, 2.6, (.25, 0, 1), .17, 73, .9), '碎_沿4': (.8, 2.6, (.25, 0, 1), .18, 74, .9)}
LEAN = lambda n, w: [*pack.turn(unit(A(*HOW[n][2]))).tolist(), w]          # 细纹顺着这面石壁的脊拉长几倍
ROCK = dict(shader='solid', tex='纹_岩', gain=1.7, body=(.0165, .0180, .0215), pale=(.066, .072, .084), tile=3.4, wide=10.5, bump=.50, bump_wide=1.35, shine=1.3, gloss=22.0, wear=.85, sheen=SHEEN + (.38,), sheen_calm=.85, env=.26, env_dir=UP, env_col=MIST, patch=1.0, calm=.7, quiet=300.0)
WAX = dict(shader='solid', tex='纹_蜡', along='纹_筋', grain=.75, body=(.62, .612, .600), pale=(.92, .905, .875), tile=.62, wide=2.3, bump=.08, bump_wide=.42, calm=.75, shine=.12, gloss=14.0, soft=.25, even=.0, wear=.9, limb=.30, gain=1.0, sheen=SHEEN + (.30,), coat=.0)
BARK = dict(WAX, grain=1.7, soft=.12, body=(.590, .588, .612), pale=(.93, .925, .925), bump_wide=.62, self=(.62, .585, .505), deep=(1.0, .84, .60), mottle=1.0)
MATS = {
    '岩': ROCK, '岩左': dict(ROCK, fibre=LEAN('台_左', 2.6), gain=1.4), '岩右': dict(ROCK, fibre=LEAN('台_右', 2.4)), '岩前': dict(ROCK, fibre=LEAN('崖_右前', 2.4), gain=1.4), '岩后': dict(ROCK, tile=3.6, wide=12.0, fibre=LEAN('崖_左后', 2.2)), '岩远': dict(ROCK, tile=6.0, wide=20.0, bump=.5, bump_wide=1.0, shine=.4, env=.1), '岩剖': dict(ROCK, fibre=LEAN('台_左', 2.6), gain=1.4, cuttable=1.0, cut_deep=20.0),
    '道': dict(ROCK, gain=3.0, body=(.030, .031, .034), pale=(.13, .134, .145), tile=1.9, wide=5.3, bump=1.1, bump_wide=1.0, shine=2.4, gloss=36.0, quiet=200.0), '门': dict(shader='solid', tex='纹_砌石', gain=1.0, body=(.05, .05, .052), pale=(.17, .17, .175), tile=1.4, wide=6.0, bump=1.2, bump_wide=.8, shine=.8, gloss=24.0, wear=.8),
    '蜡桥': dict(BARK, gain=1.0), '蜡把': dict(BARK, gain=1.0), '蜡丝': dict(WAX, gain=1.15, grain=.5, limb=.2), '蜡帘': dict(WAX, gain=1.4, limb=.5), '蜡芯': dict(WAX, body=(.74, .70, .62), pale=(.86, .82, .74), gain=1.6, grain=.9, limb=0.0, soft=.6, coat=0.0, shine=0.0),
    '棱': dict(WAX, body=(.72, .692, .632), pale=(.84, .815, .755), gain=1.9, grain=.30, bump_wide=.30, shine=.5, gloss=50.0, soft=.50, limb=.30, even=.15, coat=.9, coat_thin=.055, sheen=SHEEN + (.7,)),
    '瀑丝': dict(WAX, body=(.72, .70, .655), pale=(.84, .82, .77), gain=1.3, grain=.30, shine=.4, gloss=30.0, soft=.45, limb=.30, coat=.5, coat_thin=.07, sheen=SHEEN + (.5,)),
    '瀑': dict(WAX, along='纹_根', body=(.70, .680, .640), pale=(.82, .800, .755), tex='纹_蜡', gain=1.3, grain=.30, tile=.50, bump=.22, bump_wide=.70, shine=.25, gloss=26.0, soft=.45, limb=.34, even=.10, coat=.4, coat_thin=.07, sheen=SHEEN + (.45,)),
}
WHAT = [('根_棱', '棱'), ('根_瀑丝', '瀑丝'), ('根_瀑', '瀑'), ('根_桥', '蜡桥'), ('根_把', '蜡把'), ('根_帘', '蜡帘'), ('根_衬', '蜡芯'), ('根', '蜡丝'), ('碎_沿', '岩剖'), ('碎_底左', '岩左'), ('台_左', '岩左'), ('台_右', '岩右'), ('碎_底右', '岩前'), ('崖_右前', '岩前'), ('崖_远', '岩远'), ('崖_左头', '岩'), ('崖_右头', '岩'), ('崖', '岩后'), ('道', '道'), ('门', '门'), ('', '岩')]
ALBEDO = {'根': (.80, .78, .73), '崖': (.035,) * 3, '台': (.035,) * 3, '碎': (.035,) * 3, '道': (.05,) * 3, '门': (.08,) * 3, '洞': (.03,) * 3}
GORGE = [          # 冷光：(在哪, 多大一片, 照多远, 石头吃多少, 蜡吃多少)。都在画面外头：裂谷顶上当中漏下来的一大片，两边崖后头各一处往下擦，石头的脊才亮得出来
    (A(-1, 44, 30), 3.0, 90, 620, 240), (A(-7.5, 30, 15), 1.4, 40, 170, 40), (A(8.5, 32, 15), 1.4, 40, 190, 40), (A(-10.5, 20.5, -1.0), .8, 18, 46, 6), (A(9.6, 19.0, -1.5), .8, 20, 46, 8), (A(0, 34, -16), 2.4, 40, 60, 24)]
KEYS = [(A(-1, 28.6, 16), 2.0, 60, 560), (A(-15, 6, 22), 3.0, 60, 70)]          # 只照蜡、只被蜡挡住的主光：头顶一片，桥面亮、桥肚子暗；左前上方很弱的一片，朝人的一面不能全黑
SEAMS = (('根_桥', .32, .034, 1.4, 360), ('根_把右', .36, .034, 1.5, 160), ('根_把左', .34, .034, 1.4, 60), ('根_瀑', .55, .040, 1.6, 80))          # 蜡根的缝里各塞一排小灯：哪一把、隔几米一盏、多亮、照多远、最多几盏
SOLID = ('根_桥', '根_把左', '根_把右', '根_瀑')          # 格子里化出来的，朝向要抹匀


def sky(d): return COLD * (.026 + .75 * np.exp((d @ KEY - 1) / .10) + .05 * max(d[2], 0) + .30 * np.exp((d @ unit(A(-.02, .90, .42)) - 1) / .10))


# ---------- 起伏 ----------
def cut(P):
    """石壁凿出一道道脊和沟，光斜着擦过来才有明有暗。只切看得见的，离得越近切得越细（画面上十来个像素一段）。蜡根贴着的地方不凿，免得根悬空。"""
    from scipy.spatial import cKDTree
    see = wax.seen(P, HOW, *wax.eyes(p, 44)); root = cKDTree(np.vstack([P[n][0][::3] for n in P if n.startswith('根')])); fine = lambda m: np.interp(see(m), [7, 13, 22, 34, 46], [.16, .26, .48, .85, 2.0]); free = lambda X: ss(.08, .40, root.query(X, distance_upper_bound=1.0)[0].clip(0, 1)); flat = lambda X: ss(1.35, 2.2, np.abs(X[:, 1] - p.lane(X[:, 0]))) + ss(.5, 1.5, np.abs(X[:, 2] - p.walk(X[:, 0]))); out = {}
    for n, (V, F, C, _) in P.items():
        if n in HOW: size, long, lean, deep, seed, big = HOW[n]; V, F, C = l.carve(V, F, C, lambda m: big * fine(m), lambda X, N: deep * (k.ridges(X, seed, size, long, lean) + .22) * free(X) * (np.minimum(flat(X), 1) if n[0] == '台' else 1))
        elif n[0] == '道': V, F, C = l.refine(V, F, C, lambda m: np.full(len(m), .22))
        elif n[0] in '洞门': V, F, C = l.refine(V, F, C, lambda m: np.full(len(m), .30), 4)
        out[n] = l.corners(V, F, C, 75 if n.startswith('根') else 52 if n in HOW else 26)
        if n in HOW: V, F, C, N = out[n]; out[n] = V, F, C, unit(l.soften(V, F, N, 2, .3))          # 石头的褶子是圆的，棱磨掉一点
        if n in SOLID: V, F, C, N = out[n]; out[n] = V, F, C, unit(l.soften(V, F, N, 3, .3))          # 格子里蒙出来的面有细小的疙瘩，朝向抹匀，高光才不会碎
    return out


# ---------- 光 ----------
def shine(quick=False):
    t = time.time(); parts = cut(k.load(f'{p.WORK}/桥.npz')); print('整理', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True)
    grain = {n: v[2][:, 1:] for n, v in parts.items() if v[2].ndim > 1}; parts = {n: (V, F, C[:, 0] if C.ndim > 1 else C, N) for n, (V, F, C, N) in parts.items()}; names = list(parts); st = np.r_[0, np.cumsum([len(parts[n][0]) for n in names])]; at = {n: slice(a, b) for n, a, b in zip(names, st, st[1:])}; P, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names]); soft = np.concatenate([np.full(len(parts[n][0]), n.startswith('根')) for n in names])
    S, _ = l.scene([parts[n][:2] for n in names]); W, sign = l.scene([parts[n][:2] for n in names if n.startswith('根')]); G = np.load(f'{p.WORK}/灯.npy'); lamps = [(A(x, y, z), (COLD if c else FIRE * .55) * s, .5 if c else .14, far) for x, y, z, s, far, c in G]; lamps += wax.gaps(parts, S, [q[0] for q in lamps], SEAMS, np.random.default_rng(5)); through = wax.through(P, N, soft, W, sign)
    E, X, M = l.shine(P, N, lamps, S, 5 if quick else 7, .015, through); cold = [l.shine(P, N, [(q, A(1, 1, 1), size, far)], S, 9 if quick else 24, .03, log=False)[0][:, 0] for q, size, far, *_ in GORGE]; key = [l.shine(P, N, [(q, A(1, 1, 1), size, far)], W, 9 if quick else 48, .02, through, log=False)[:2] for q, size, far, _ in KEYS]; key = [(np.where(soft, e[:, 0], 0), x) for e, x in key]; print('冷光', round(time.time() - t, 1), 's', flush=True)
    tight = np.zeros(len(P), np.float32); tight[soft] = l.tight(P[soft], N[soft], S); e, d = wax.eyes(p, 40); clear, _ = l.scene([parts[n][:2] for n in names if not n.startswith('碎_沿')]); see = l.seen(P, N, clear, [(q + o, v, .62) for q, v in zip(e, d) for o in A((0, 0, 0), (.7, 0, .4), (-.7, 0, -.3))])          # 会剖开的石头不算挡着
    E2 = sum(e * np.where(soft, q[4], q[3]) for e, q in zip(cold, GORGE))[:, None] * COLD + sum((e[:, None] + x) * q[3] for (e, x), q in zip(key, KEYS)); B = l.bake(parts, [], sky, ALBEDO, 80 if quick else 180, block=('崖_远',), lit={n: E[at[n]] + E2[at[n]] + X[at[n]] for n in names}); pickle.dump((parts, grain, at, B, E, X, M, cold, key, tight, see), open(WARMED, 'wb'), 4); print('光算好了', round(time.time() - t, 1), 's', flush=True)


# ---------- 配 ----------
def mix():
    t = time.time(); parts, grain, at, B, E, X, M, cold, key, tight, see = pickle.load(open(WARMED, 'rb')); items = []
    for n, (V, F, C, N) in parts.items():
        m = next(m for q, m in WHAT if n.startswith(q)); s = at[n]; e, q, o = B[n]; soft = n.startswith('根'); kind = next((x for x in ('根_桥', '根_把', '根_棱', '根_瀑', '根_帘', '根') if n.startswith(x)), ''); L, D = E[s].astype(float), M[s].astype(float)
        for e2, (c, _, _, *w) in zip(cold, GORGE): a = e2[s] * w[soft]; L += a[:, None] * (PLAIN if soft else COLD); D += a[:, None] * unit(c - V)
        if soft:
            for (e2, x), (c, *_, w), h in zip(key, KEYS, HAVE.get(kind, (1, 1))): a = e2[s] * w * h; L += a[:, None] * PLAIN + x[s] * w * h * HAZY; D += a[:, None] * unit(c - V)
            e, L = wax.melted(V, F, e, L, X[s], tight[s], SKY, GLOW.get(kind, 1.0), 4 if n in SOLID else 2, LIT.get(kind, 0))
        else: e = e * SKY
        f = l.calm(L @ LUM, TOP.get(kind, 3.9) if soft else 7.0)[:, None]; x, d = l.mix(e, q, L * f, D * f); x = x / np.pi
        if n in HOW: C, x = wax.ridged(V, C, x, HOW[n])
        if n.startswith('崖_远'): b = x.max(1); x = x * np.minimum(1, np.percentile(b, 90) * 1.15 / np.maximum(b, 1e-6))[:, None]          # 远处的崖别有一小片一小片反光的
        if soft or n[0] in '道碎': x, d, o = l.unbury(V, x, d, o, *((.10, .45, .18) if soft else ()))          # 根埋进别的根里的那半边压黑，两根挨着的地方就有一道细黑缝
        if n in SOLID: q = l.soften(V, F, np.c_[x, o], 2 if n == '根_瀑' else 1, .4); x, o = q[:, :3], q[:, 3]          # 格子里蒙出来的面上零星的小黑点抹掉
        items.append(dict(名=n, 材=m, V=V, N=N, F=F[l.grow(V, F, see[s])[F].any(1)], 深浅=C, 光=x, 向=d, 敞=o, 湿=.6 if soft else .55, 块=14.0 if n[0] in '崖台' else 9.0, 杂=l.worn(V, F, N), 纹=grain[n][:, :2] if n in grain else None))
    pack.save(f'{STAGE}/蜡根桥', items, about(), size=10.0); print('配好', round(time.time() - t, 1), 's')
SKY, HAZY = .24, .42          # 四面来的光打几折；主光从蜡里透过去算几成
HAVE = {'根_把': (.8, 1.0), '根_棱': (1.0, 3.2), '根_瀑': (.7, 1.2), '根_帘': (.6, .6)}          # 两盏主光各把根吃几成
TOP = {'根_桥': 7.0, '根_把': 5.0, '根_帘': 2.2, '根_棱': 2.8, '根_瀑': 4.4, '根_衬': 3.6, '根_丝': 4.0}          # 最亮收到多少，没写的 3.9
LIT = {'根_桥': .34, '根_把': .34, '根': .30}          # 缝里的火有多旺
GLOW = {'根_桥': 1.0, '根_把': 1.0, '根_棱': 1.0, '根_瀑': 1.6, '根_衬': 1.0, '根': 1.2}          # 缝里透出来的光，各把根各亮几倍


def about():
    """材质、雾、镜头、路。"""
    s = np.arange(p.FROM, p.TO + .01, .5); foot = p.mid(s); foot[:, 2] = p.tread(foot[:, 0]) + .05 * ss(p.LEFT + .3, p.LEFT - .2, foot[:, 0]) * ss(-20.6, -20.0, foot[:, 0]); from scipy.interpolate import PchipInterpolator; E_ = PchipInterpolator(p.EYES[:, 0], p.EYES[:, 1:])(s); a, b = np.radians(E_[:, 3]), np.radians(E_[:, 4]); v = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1); shift = (0, (p.HORIZON - p.H / 2) / p.W)
    puffs = [((-4.0, 72, 15), (11, 44), (.082, .116, .140), 1.0, (.2, .35)), ((-3.0, 74, 20), (8, 34), (.092, .130, .156), 1.0, (.25, .4)), ((-7.0, 60, -2), (18, 10), (.017, .023, .030), .5, (.5, .4)), ((-14.6, 25.2, -9.4), (6.4, 10), (.095, .109, .132), .95, (.5, .5)), ((-11.8, 25.6, -13.6), (10, 8.4), (.108, .124, .150), 1.0, (.5, .5)), ((-7.4, 26.0, -16.0), (13, 5.2), (.080, .093, .115), .95, (.55, .5)), ((4, 42, -9), (26, 11), (.012, .017, .024), .55, (.6, .4)),
             ((15.4, 18.6, -5.6), (3.8, 5.6), (.150, .165, .190), 1.0, (.6, .6)), ((-8.6, 26.8, .6), (10, 4.6), (.045, .051, .060), .55, (.6, .5)), ((-15.0, 26.6, 4.4), (5, 4.4), (.078, .076, .072), .55, (.6, .5)), ((4.5, 27.8, 1.2), (12, 4.2), (.026, .031, .038), .45, (.6, .5))]
    haze = [(*np.round(pack.turn(A(*q[:3])), 2).tolist(), round(float(.0028 * min(q[3], 1.4)), 4)) for q in np.load(f'{p.WORK}/灯.npy') if not q[5]]          # 灯边上的雾
    q = np.arange(-3.8, p.TO - p.FROM + 4, 2.4) + p.FROM; late = ss(49, 54, q - p.FROM); bank = p.mid(q) + (np.maximum(q - p.TO, 0) + np.minimum(q - p.FROM, 0))[:, None] * A(1, 0, 0) + A(0, 2.4, .9) - late[:, None] * A(0, 1.2, 0); thick = .040 + .024 * ss(46, 53, q - p.FROM) + .050 * ss(51, 55, q - p.FROM) + .022 * ss(5, 1, q - p.FROM)          # 人走起来的时候，桥后头贴着人身后的一溜薄雾，钉在场景里
    return dict(mats=MATS, void=(.0085, .0122, .0170), void_walk=(.036, .043, .052), flames=[], flame=dict(wide=1.0, glow=.1, tall=.3), haze=haze, haze_walk=[(*pack.turn(x).round(2).tolist(), -round(float(w), 4)) for x, w in zip(bank, thick)], fog=dict(low=(.0072, .0104, .0147), high=(.0108, .0154, .0205), band=(-14, 12), far=(27, 26), top=.97), fog_walk=dict(low=(.040, .048, .058), high=(.036, .043, .052), band=(-8, 14), far=(13, 16), top=.90), mats_walk={'蜡桥': dict(grain=.95, bump_wide=.45, gain=.93), '蜡把': dict(grain=.8, bump_wide=.45, gain=.86), '蜡芯': dict(gain=1.15, grain=.5), '蜡丝': dict(gain=.95, grain=.3), '棱': dict(gain=1.2, grain=.2), '瀑': dict(gain=1.05, grain=.15), '瀑丝': dict(gain=1.05, grain=.15)},
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=shift)}, way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(E_[:, :3]).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, shift=(0, 0), cut=np.clip(E_[:, 5], 0, 1).round(3).tolist()),
                clouds=[dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t_, rag=.6, scale=sc, drift=(.002, .001), upright=1.0)) for q, z, c, t_, sc in puffs])


if __name__ == '__main__':
    os.makedirs(STAGE, exist_ok=True)
    if '只改' in sys.argv: pack.retouch(f'{STAGE}/蜡根桥', about())
    else: '只配' in sys.argv or shine('快' in sys.argv); mix()
