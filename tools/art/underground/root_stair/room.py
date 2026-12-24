"""蜡根石阶：打光，存给游戏。
用法：room.py [快]      全算，约一分半；存到 STAGE（默认 tools/art/godot/underground/stage）/蜡根石阶.bin、.json
      room.py 只配      光用上回算好的，重新配深浅、透光、材质，几秒
      room.py 只改      只换材质、雾、镜头，一秒"""
import os, pickle, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack, roots
from kit import ss, unit
from light import LUM
from plan import A
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage')); WARMED = f'{p.WORK}/光.pkl'
COLD, PLAIN, FIRE = A(.84, .945, 1.09), A(.985, 1.0, 1.02), A(1.05, 1.0, .90)          # 照石头的冷光、照蜡的冷光、烛火
KEY = unit(A(.42, -.42, .86))          # 主光：从镜头右后上方照下来，冷的
SHEEN = tuple(float(x) for x in pack.turn(KEY)); UP = pack.turn(unit(A(-.25, .75, .35))).tolist(); MIST = (.15, .165, .185)
HOW = {'崖_左': (.95, 6.0, (.10, .05, 1), .50, 61, 1.25), '崖_右': (1.15, 2.6, (-.62, .1, .8), .55, 62, 1.0), '崖_里': (1.5, 4.5, (.05, 0, 1), .70, 63, 1.8), '壁': (1.1, 3.2, (.05, 0, 1), .32, 64, 3.0), '壁_右': (.9, 3.2, (.05, 0, 1), .30, 65, 1.6), '柱': (.50, 3.4, (.05, 0, 1), .15, 66, 1.4)}          # 哪面石壁：隔几米一道脊、拉长几倍、往哪边斜、凿多深、第几号、切多粗
ROCK = dict(shader='solid', tex='纹_岩', gain=1.15, body=(.0205, .0218, .0250), pale=(.085, .090, .101), tile=2.7, wide=8.7, bump=1.0, bump_wide=2.0, shine=2.0, gloss=26.0, wear=1.0, sheen=SHEEN + (.5,), sheen_calm=.8, env=.35, env_dir=UP, env_col=MIST, patch=1.0, calm=.6, quiet=320.0)
LEAN = lambda n, w: [*pack.turn(unit(A(*HOW[n][2]))).tolist(), w]          # 细纹顺着这面石壁的脊拉长几倍
STEP = dict(shader='solid', tex='纹_岩', gain=3.0, body=(.022, .0228, .0250), pale=(.105, .108, .116), tile=1.7, wide=4.9, bump=1.2, bump_wide=1.2, shine=3.0, gloss=46.0, wear=.9, sheen=SHEEN + (.9,), env=.7, env_dir=UP, env_col=MIST, patch=.8, calm=.5, quiet=240.0)
WAX = dict(shader='solid', tex='纹_蜡', along='纹_根', grain=.04, body=(.70, .688, .66), pale=(.80, .788, .755), tile=.62, wide=2.3, bump=.08, bump_wide=.42, calm=1.0, shine=1.1, gloss=120.0, soft=.30, even=.35, wear=.5, limb=.30, gain=1.0, sheen=SHEEN + (2.6,), coat=2.7, coat_thin=.034, coat_fib=.11)
MATS = {
    '岩': dict(ROCK, gain=3.4), '岩左': dict(ROCK, fibre=LEAN('崖_左', 3.0)), '岩剖': dict(ROCK, fibre=LEAN('崖_右', 2.2), cuttable=1.0, cut_deep=20.0), '岩柱': dict(ROCK, gain=2.6, cuttable=1.0, cut_deep=20.0), '阶': STEP, '阶弯': dict(STEP, bump=.42, bump_wide=1.0, shine=1.3),          # 弯石阶的竖面正对着斜照的光，细纹一深就成一道道黑白条
    '地': dict(STEP, gain=4.6, env=2.4, tile=2.1, wide=6.5, bump=.8, bump_wide=.6),
    '蜡': WAX, '蜡剖': dict(WAX, gain=1.12, coat=3.2, coat_fib=.30, coat_crisp=.3, coat_thin=.036, sheen=SHEEN + (3.6,), cuttable=1.0, cut_deep=20.0), '蜡远': dict(WAX, gain=3.0, limb=.6), '蜡远剖': dict(WAX, gain=3.0, limb=.6, cuttable=1.0, cut_deep=20.0),
    '蜡粗': dict(WAX, along='纹_蜡皱', grain=1.0, gain=1.15, body=(.73, .725, .71), calm=.75, shine=.5, sheen=SHEEN + (1.5,), coat=2.4, coat_thin=.030, coat_col=(.92, .97, 1.05), coat_fib=.20, coat_crisp=.35, coat_halo=.22, coat_blur=0.0, bump_wide=.50, limb=.20, even=.10, self=(.62, .585, .505), deep=(1.0, .84, .60), mottle=1.0),
    '蜡滩': dict(WAX, body=(.50, .492, .47), pale=(.58, .572, .55), bump=.03, bump_wide=.26, even=.60, calm=1.0, shine=.9, sheen=SHEEN + (1.6,), coat=4.2, coat_col=(.92, .97, 1.05), coat_crisp=1.0, coat_blur=1.0, limb=.45, coat_halo=.012, env=1.0, env_dir=UP, env_col=MIST),
    '门': dict(shader='solid', tex='纹_砌石', gain=1.0, body=(.05, .05, .052), pale=(.17, .17, .175), tile=1.4, wide=6.0, bump=1.2, bump_wide=.8, shine=.8, gloss=24.0, wear=.8),
}
WHAT = [('根_柱', '蜡剖'), ('根_右', '蜡远剖'), ('根_里', '蜡远'), ('根_帘', '蜡远'), ('根_左', '蜡粗'), ('根_大', '蜡粗'), ('根_滩', '蜡滩'), ('根_薄', '蜡滩'), ('根', '蜡'), ('柱', '岩柱'), ('崖_右', '岩剖'), ('崖_左', '岩左'), ('阶_右', '阶弯'), ('阶', '阶'), ('地', '地'), ('门', '门'), ('', '岩')]
ALBEDO = {'根': (.80, .78, .73), '阶': (.03,) * 3, '崖': (.035,) * 3, '柱': (.03,) * 3, '地': (.03,) * 3, '深': (.03,) * 3, '壁': (.03,) * 3, '碎': (.03,) * 3, '门': (.08,) * 3, '洞': (.03,) * 3}
GORGE = [          # 冷光：(在哪, 多大一片, 照多远, 石头吃多少, 蜡吃多少)。都在画面外头或者被挡住。头四处是崖缝顶上漏下来的，后两处贴着左崖、右崖往下擦，石头的脊才亮得出来
    (A(-1, 27, 19), 1.6, 40, 380, 70), (A(4.5, 27, 16), 1.5, 40, 260, 55), (A(3, 33, 13.5), 1.2, 22, 60, 14), (A(4, 16, 3.4), .7, 12, 14, 3), (A(-1.6, 13.2, 8.6), .5, 14, 60, 8), (A(3.5, 8.8, 7.8), .5, 14, 34, 3)]
KEYS = [(A(-10, 1, 9), 2.4, 34, 120), (A(-9, 9, 15), 2.4, 34, 60)]          # 只照蜡、只被蜡挡住的主光，从左上来（崖后头，石头不挡它）：一面亮一面暗，才看得出一根根是圆的；也从蜡里透过去
SEAMS = (('根_左', .30, .034, 1.5, 330), ('根_柱', .34, .034, 1.4, 240), ('根_右', .7, .06, 2.0, 70), ('根_里', 1.0, .09, 2.4, 90), ('根_大', .35, .030, 1.2, 70))          # 蜡根的缝里各塞一排小灯：哪一把、隔几米一盏、多亮、照多远、最多几盏
DEPTH = A(.150, .132, .108)          # 光在蜡里走这么深（米）剩三分之一；红的走得最远


def sky(d): return COLD * (.030 + .45 * np.exp((d @ KEY - 1) / .09) + .045 * max(d[2], 0) + .55 * np.exp((d @ unit(A(-.10, .45, .88)) - 1) / .10))


# ---------- 起伏 ----------
def eyes(n):
    """走一路过来，镜头在哪、朝哪看：头一个是图上那个。"""
    e = np.linspace(p.FROM, p.TO, n); E = np.stack([np.interp(e, p.EYES[:, 0], p.EYES[:, i]) for i in range(1, 6)], -1); a, b = np.radians(E[:, 3]), np.radians(E[:, 4]); return np.vstack([p.CAM, E[:, :3]]), np.vstack([[0, 1, 0], np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1)])
def seen(P):
    """石壁上每一处，走一路过来看得见它的时候离得最近是几米；一路都看不见的给 99。返回一个函数：点 → 米。"""
    from scipy.spatial import cKDTree
    E, L = eyes(44); S, _ = l.scene([P[n][:2] for n in P if not n.startswith('根')]); X = np.vstack([P[n][0] for n in HOW]); far = np.full(len(X), 99.0)
    for q, d in zip(E, L): v = X - q; r = np.linalg.norm(v, axis=1); s = np.nonzero((r < far) & ((v / r[:, None]) @ d > .69))[0]; h = S.run(np.repeat(q[None], len(s), 0).astype(np.float32), (v[s] / r[s, None]).astype(np.float32), dists=(r[s] - .45).astype(np.float32), query='OCCLUDED'); s = s[h < 0]; far[s] = r[s]
    T = cKDTree(X); return lambda m: far[T.query(m, 3)[1]].min(1)
SMOOTH = {'根_左': 4, '根_大': 4, '根_滩': 6}
def cut(P):
    """石壁凿出一道道脊和沟，光斜着擦过来才有明有暗；台阶的大面也切细。只切看得见的，离得越近切得越细（画面上十来个像素一段）。蜡根贴着的地方不凿，免得根悬空。"""
    from scipy.spatial import cKDTree
    see = seen(P); wax = cKDTree(np.vstack([P[n][0][::3] for n in P if n.startswith('根')])); fine = lambda m: np.interp(see(m), [6, 12, 20, 30, 40], [.15, .24, .46, .80, 2.0]); free = lambda X: ss(.08, .40, wax.query(X, distance_upper_bound=1.0)[0].clip(0, 1)); out = {}
    for n, (V, F, C, _) in P.items():
        if n in HOW: size, long, lean, deep, seed, big = HOW[n]; V, F, C = l.carve(V, F, C, lambda m: big * fine(m), lambda X, N: deep * (k.ridges(X, seed, size, long, lean) + .22) * free(X))
        elif n in ('阶', '地'): V, F, C = l.refine(V, F, C, lambda m: np.interp(np.linalg.norm(m - p.CAM, axis=1), [6, 10, 16], [.12, .24, 1.2]))
        if n in ('根_左', '根_大'):          # 火沟边上切细，沟口才利；沟里多亮按切细了的点重新量
            H = np.load(f'{p.WORK}/火沟_{n}.npy'); near = cKDTree(H[:, :3]); V, F, C = l.refine(V, F, C, lambda m: np.interp(near.query(m)[0] - .05, [0, .04, .12, .25], [.024, .034, .07, 9])); C[:, 3] = roots.burning(V, [(H[:, :3], H[:, 3], H[:, 4])])
        if n in ('洞', '门'): V, F, C = l.refine(V, F, C, lambda m: np.full(len(m), .30), 4)
        out[n] = l.corners(V, F, C, 75 if n.startswith('根') else 34 if n in HOW else 26)
        if n in SMOOTH: V, F, C, N = out[n]; out[n] = V, F, C, unit(l.soften(V, F, N, SMOOTH[n], .3))          # 格子里蒙出来的面有细小的疙瘩，朝向抹匀，高光才不会碎
    return out


# ---------- 光 ----------
def gaps(parts, S, have, g):
    """蜡根和蜡根之间最深的缝里再各放一盏小灯，隔得密、每盏很弱，不会一团团的。"""
    D = l.ball(48).astype(np.float32); out = []; have = list(have)
    for n, step, s, far, most in SEAMS:
        V, F, C, N = parts[n]; i = g.choice(len(V), min(20000, len(V)), False); O = (V[i] + N[i] * .05).astype(np.float32); a = np.zeros(len(i)); w = np.zeros(len(i)); took = 0
        for d in D: c = N[i] @ d; h = S.run(O, np.broadcast_to(d, O.shape).copy(), output=1); a += np.where(c > .02, c * np.clip(np.where(h['primID'] >= 0, h['tfar'], 9.0) / .8, 0, 1), 0); w += np.maximum(c, 0)
        a /= w
        for q in np.argsort(a + g.random(len(i)) * .05):
            if took >= most or a[q] > .42: break
            x = V[i[q]] + N[i[q]] * .07
            if a[q] < .06 or min(np.linalg.norm(np.array(have) - x, axis=1)) < step: continue
            have.append(x); out.append((x, FIRE * s * (.6 + .8 * g.random()), .13, far)); took += 1
    return out
def shine(quick=False):
    t = time.time(); parts = cut(k.load(f'{p.WORK}/根.npz')); print('整理', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True)
    grain = {n: v[2][:, 1:] for n, v in parts.items() if v[2].ndim > 1}; parts = {n: (V, F, C[:, 0] if C.ndim > 1 else C, N) for n, (V, F, C, N) in parts.items()}; names = list(parts); st = np.r_[0, np.cumsum([len(parts[n][0]) for n in names])]; at = {n: slice(a, b) for n, a, b in zip(names, st, st[1:])}; P, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names]); wax = np.concatenate([np.full(len(parts[n][0]), n.startswith('根')) for n in names])
    S, _ = l.scene([parts[n][:2] for n in names]); W, sign = l.scene([parts[n][:2] for n in names if n.startswith('根')]); G = np.load(f'{p.WORK}/灯.npy'); lamps = [(A(x, y, z), FIRE * (.22 if y < 9 and x < -1.8 else .42) * s, .32 if y > 33.5 else .14, far) for x, y, z, s, far in G]; veil = np.r_[G[:, 1] > 33.5, np.zeros(9999, bool)]; lamps += gaps(parts, S, [q[0] for q in lamps], np.random.default_rng(5))
    def through(j, s, u, r, c, fall):          # 灯在蜡后头：一路上在蜡里走多厚就暗多少
        b = np.nonzero(wax[s])[0]; X = np.zeros((len(s), 3), np.float32)
        if len(b): q = s[b]; d = l.thick(P[q] - N[q] * .006, u[b], r[b], W, sign); X[b] = (fall[b] * (.35 + .65 * ss(.5, -.4, c[b])))[:, None] * np.exp(-d[:, None] / DEPTH)
        return X
    front = lambda j, s, u, r, c, e: e * np.where(wax[s], .8, 4.5) if veil[j] else e          # 最里头那几帘后头的灯：四周的黑石头要看得出被照亮一片
    E, X, M = l.shine(P, N, lamps, S, 5 if quick else 7, .015, through, front=front); cold = [l.shine(P, N, [(q, A(1, 1, 1), size, far)], S, 9 if quick else 24, .03, log=False)[0][:, 0] for q, size, far, *_ in GORGE]; key = [l.shine(P, N, [(q, A(1, 1, 1), size, far)], W, 9 if quick else 48, .02, through, log=False)[:2] for q, size, far, _ in KEYS]; key = [(np.where(wax, e[:, 0], 0), x) for e, x in key]; tight = np.zeros(len(P), np.float32); tight[wax] = l.tight(P[wax], N[wax], S); e, d = eyes(48); see = l.seen(P, N, S, [(q + o, v, .62) for q, v in zip(e, d) for o in A((0, 0, 0), (.7, 0, .4), (-.7, 0, -.3))])
    E2 = sum(e * np.where(wax, q[4], q[3]) for e, q in zip(cold, GORGE))[:, None] * COLD + sum((e[:, None] + x) * q[3] for (e, x), q in zip(key, KEYS)); B = l.bake(parts, [], sky, ALBEDO, 80 if quick else 200, block=(), lit={n: E[at[n]] + E2[at[n]] + X[at[n]] for n in names}); pickle.dump((parts, grain, at, B, E, X, M, cold, key, tight, see), open(WARMED, 'wb'), 4); print('光算好了', round(time.time() - t, 1), 's', flush=True)


# ---------- 配 ----------
def mix():
    from scipy.spatial import cKDTree
    t = time.time(); parts, grain, at, B, E, X, M, cold, key, tight, see = pickle.load(open(WARMED, 'rb')); items = []
    for n, (V, F, C, N) in parts.items():
        m = next(m for q, m in WHAT if n.startswith(q)); s = at[n]; e, q, o = B[n]; wax = n.startswith('根'); L, D = E[s].astype(float), M[s].astype(float)
        hot = 0.0
        for e2, (c, _, _, *w) in zip(cold, GORGE): a = e2[s] * w[wax] * HUSH.get(n, 1.0); L += a[:, None] * (PLAIN if wax else COLD); D += a[:, None] * unit(c - V)
        if wax:
            for (e2, x), (c, *_, w), h in zip(key, KEYS, HAVE.get(n, (1, 1))): a = e2[s] * w * h; L += a[:, None] * PLAIN + x[s] * w * h * HAZY; D += a[:, None] * unit(c - V)
            # 透出来的光：只偏一点点暖；弱的压下去，缝边上才跳得出来；缝里最亮，再顺着蜡往两边化开二十来厘米
            T = X[s] * .80; T = T * .45 + (T @ LUM)[:, None] * .55; a = T @ LUM; T = T * (a / (a + .8))[:, None]; v = l.soften(V, F, tight[s], 1)[:, 0]; w = (.03 + 1.9 * ss(.30, .85, v))[:, None] * GLOW.get(n, 1.0)
            T = l.soften(V, F, l.soften(V, F, T, 2) * w, {'根_左': 7, '根_大': 7}.get(n, 3), .25); L = l.soften(V, F, L, 2)
            e = l.soften(V, F, e, 2) * SKY * (1 - .78 * ss(.10, .60, v))[:, None] * np.exp(-A(0, .10, .30) * ss(.15, .7, v)[:, None])          # 挤在一起的缝里照不进天光，越深越暗、越偏黄
            L = L * (1 - .72 * ss(.22, .85, v))[:, None] + T
            g = ss(.42, .80, v) * ss(.10, .62, k.fbm(V * 1.15, 171, 2)); g = FIRE * (6.5 * l.soften(V, F, g, 1) ** 1.3 + 4.5 * l.soften(V, F, g, 6)) * LIT.get(n, .5); L = L + g          # 缝里有火：一段亮一段黑
            if grain[n].shape[1] > 2:          # 近处两把粗根上照图开的火沟：沟心一线最亮，往两边先快后慢地暗下去，不是一整块平的亮
                H = np.load(f'{p.WORK}/火沟_{n}.npy'); d, i = cKDTree(H[:, :3]).query(V, 6); r, a = H[i, 3], H[i, 4]; core = (a * np.exp(-(d / (SEAM[0] * r + .012)) ** 2)).max(1); tail = (a * np.exp(-d / (SEAM[1] * r + .05))).max(1); core, tail = l.soften(V, F, core, 2)[:, 0], l.soften(V, F, tail, 6)[:, 0]; L = L + FIRE * (SEAM[2] * tail ** 1.5)[:, None]; hot = (SEAM[3] * core ** 1.3 * (.70 + .45 * ss(-.35, .40, k.fbm(V * 7, 173, 2))) + SEAM[4] * tail ** 1.6).clip(0, 1)
        else: e = e * SKY
        f = l.calm(L @ LUM, TOP.get(n, 3.9) if wax else 7.0)[:, None]; x, d = l.mix(e, q, L * f, D * f); x = x / np.pi
        if n in HOW: v = k.ridges(V, HOW[n][4], *HOW[n][:3]); C = C * (.40 + .50 * ss(-.60, -.15, v) + 1.3 * ss(-.24, -.03, v)); a = x @ LUM; x = x * np.clip((a / .12) ** .55, .12, 1.5)[:, None]          # 石壁：脊发白，沟里全黑，亮的一片一片地跳出来，不是一整面均匀的灰
        if n.startswith(('根', '阶', '地', '碎')): x, d, o = l.unbury(V, x, d, o, *((.24, .8, .75) if n == '根_大' else (.10, .45, .18) if wax else ()))          # 根埋进别的根里的那半边压黑，两根挨着的地方就有一道细黑缝
        items.append(dict(名=n, 材=m, V=V, N=N, F=F[l.grow(V, F, see[s])[F].any(1)], 深浅=C, 光=x, 向=d, 敞=o, 亮=hot, 湿=.6 if wax else .55, 块=14.0 if n.startswith(('崖', '深')) else 8.0, 杂=l.worn(V, F, N), 纹=grain[n][:, :2] if n in grain else None))
    pack.save(f'{STAGE}/蜡根石阶', items, about(), size=10.0); print('配好', round(time.time() - t, 1), 's')
SEAM = (.70, 1.3, 1.5, 1.25, .30)          # 火沟：沟心多宽、往外散多远（都按沟的粗细算）、照亮旁边的蜡几成、沟心自己多亮、边上自己多亮
SKY, HAZY = .34, .30          # 四面来的光打几折；主光从蜡里透过去算几成
HAVE = {'根_左': (1.45, 1.4), '根_大': (.45, 1.1), '根_柱': (.55, .75), '根_帘': (.35, .35)}          # 两盏主光各把根吃几成
TOP = {'根_右': 1.5, '根_帘': 1.9}          # 最亮收到多少，没写的 3.9：这两把里头藏着灯，走到跟前会白成一片
HUSH = {'根_帘': .38}          # 漏下来的冷光只吃几成：这几帘要靠后头的灯透亮
LIT = {'根_帘': .35, '根_左': .30, '根_大': .25, '根_柱': .15, '根_里': .20, '根_右': .25, '根_滩': 0, '根_薄': 0}          # 缝里的火有多旺
GLOW = {'根_左': .9, '根_大': .9, '根_柱': .42, '根_里': .8, '根_帘': 1.35, '根_右': .8}          # 缝里透出来的光，各把根各亮几倍


def about():
    """材质、雾、镜头、路。"""
    s = np.arange(p.FROM, p.TO + .01, .5); foot = p.bend(s, 0 * s); foot[:, 2] = p.tread(s); from scipy.interpolate import PchipInterpolator; E_ = PchipInterpolator(p.EYES[:, 0], p.EYES[:, 1:])(s); a, b = np.radians(E_[:, 3]), np.radians(E_[:, 4]); v = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1); shift = (0, (p.HORIZON - p.H / 2) / p.W)
    puffs = [((-1.2, 30, 5.5), (15, 9), (.030, .035, .042), .60, (.6, .4)), ((6.2, 26, 1.0), (15, 9), (.034, .040, .048), .70, (.6, .4)), ((6.0, 31, 9.5), (13, 13), (.030, .036, .043), .55, (.5, .5)), ((3.6, 17.5, -2.6), (16, 5), (.026, .031, .037), .75, (.7, .3)), ((12.5, 36.9, 6.6), (13, 5.4), (.040, .046, .054), .55, (.6, .3)), ((2.0, 36.5, 7.4), (20, 5), (.040, .046, .054), .55, (.9, .3)), ((-6.6, 33.6, 7.6), (7, 5), (.036, .042, .049), .5, (.4, .3))]
    haze = [(*np.round(pack.turn(A(*q[:3])), 2).tolist(), round(float(.0032 * q[3]), 4)) for q in np.load(f'{p.WORK}/灯.npy')] + [(*pack.turn(A(*q)).tolist(), -w, .5) for q, w in (((-6.0, 27, 7.5), .030), ((-9.0, 35, 9.0), .050), ((3.0, 33, 6.0), .060), ((9.5, 34, 7.0), .045), ((3.0, 24, 1.0), .040))]          # 灯边上的雾；后面几处是崖缝里漏进来的冷光，都在路的后头，人衬在它前头；停在图上那个镜头只亮一半，不然后头的石壁、蜡帘全糊成一片
    q = np.arange(1.0, 58, 2.4) + p.FROM; at = p.bend(q, 0 * q); at[:, 2] = p.tread(q); b = np.radians(np.interp(q, p.EYES[:, 0], p.EYES[:, 4])); back = np.interp(q - p.FROM, [0, 13, 15, 17, 36, 38, 44, 48], [1.7, 1.7, 2.1, 1.8, 1.8, 1.1, 1.1, 1.5]); bank = at + np.stack([np.cos(b) * back, np.sin(b) * back, np.interp(q - p.FROM, [33, 38, 43, 47], [1.35, 1.7, 1.7, 1.35])], -1); thick = np.interp(q - p.FROM, [0, 5, 7, 9, 11, 13, 14.5, 16, 18, 20, 22, 25, 28, 33, 35, 37, 40, 44, 48, 52, 55, 57], [.018, .022, .036, .072, .076, .072, .088, .076, .064, .058, .038, .064, .058, .072, .084, .070, .072, .060, .046, .048, .048, .036])          # 人贴着黑崖走：崖跟前垫一层薄雾，钉在石阶后头
    return dict(mats=MATS, void=(.006, .0072, .009), flames=[], haze_walk=[(*pack.turn(x).round(2).tolist(), -round(float(w), 4)) for x, w in zip(bank, thick)], flame=dict(wide=1.0, glow=.1, tall=.3), haze=haze, fog=dict(low=(.028, .034, .042), high=(.015, .019, .024), band=(-3, 13), far=(17, 17), top=.94, glow=(.030, .036, .043), glow_dir=pack.turn(unit(A(.12, 1, .22))).tolist(), glow_wide=.09), fog_walk=dict(low=(.050, .060, .073), high=(.026, .032, .040), band=(-2, 18), far=(11.5, 9.5), top=.92), mats_walk={'岩': dict(gain=1.8, bump=.35, bump_wide=1.3, wear=.5, shine=1.0, patch=.5), '岩左': dict(gain=1.35), '岩剖': dict(gain=1.35), '岩柱': dict(gain=2.0), '阶': dict(gain=3.8), '阶弯': dict(gain=3.8), '地': dict(gain=5.0), '门': dict(gain=1.6), '蜡远': dict(gain=2.1), '蜡远剖': dict(gain=.45)},
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=shift)}, way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(E_[:, :3]).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, shift=shift, cut=np.clip(E_[:, 5], 0, 1).round(3).tolist()),
                clouds=[dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t_, rag=.6, scale=sc, drift=(.002, .001), upright=1.0)) for q, z, c, t_, sc in puffs])


if __name__ == '__main__':
    os.makedirs(STAGE, exist_ok=True)
    if '只改' in sys.argv: pack.retouch(f'{STAGE}/蜡根石阶', about())
    else: '只配' in sys.argv or shine('快' in sys.argv); mix()
