"""空壳静海：打光，存给游戏。
用法：room.py [快]      全算；存到 STAGE（默认 tools/art/godot/underground/stage）/空壳静海.bin、.json
      room.py 只配      光用上回算好的，重新配深浅、透光、材质，几秒
      room.py 只改      只换材质、水、雾、镜头，一秒"""
import os, pickle, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack
from kit import ss, unit
from light import LUM
from plan import A
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage')); WARMED = f'{p.WORK}/光.pkl'
COLD, FIRE = A(.90, .98, 1.11), A(1.08, 1.0, .86)
FAR = unit(A(.02, 1, .13)); GLOW = pack.turn(FAR).tolist()          # 天边那座城在哪边
GLINT = tuple(float(x) for x in pack.turn(unit(A(-.45, -.35, .82))))          # 壳面上那一大片柔的亮从哪边来：左上
ROCK = dict(shader='solid', tex='纹_岩', gain=3.0, body=(.0100, .0103, .0114), pale=(.040, .041, .044), tile=2.6, wide=7.3, bump=.75, bump_wide=2.4, shine=2.2, gloss=34.0, wear=.7, env=1.4, env_dir=GLOW, sheen_calm=.9, patch=1.0, calm=.6, quiet=320.0)
MATS = {
    '塔': dict(shader='solid', tex='纹_砌石', body=(.017, .0172, .0186), pale=(.165, .163, .166), tile=5.0, wide=19.0, bump=2.2, bump_wide=1.6, shine=3.0, gloss=30.0, wear=1.4, gain=2.2, env=.10, env_dir=GLOW, fibre=(0, 1, 0, 2.6)),
    '远塔': dict(shader='solid', tex='纹_砌石', body=(.024, .0245, .027), pale=(.08, .08, .085), tile=5.0, wide=19.0, bump=2.0, bump_wide=1.4, shine=.3, gloss=18.0, wear=.8, gain=1.6, fibre=(0, 1, 0, 2.6), farther=120.0),
    '中塔': dict(shader='solid', tex='纹_砌石', body=(.0125, .0128, .0140), pale=(.040, .040, .043), tile=9.0, wide=31.0, bump=1.8, bump_wide=1.8, shine=.2, gloss=18.0, wear=.3, gain=3.6, fibre=(0, 1, 0, 4.0), farther=150.0),
    '中塔近': dict(shader='solid', tex='纹_砌石', body=(.0125, .0128, .0140), pale=(.050, .050, .053), tile=7.0, wide=25.0, bump=2.2, bump_wide=1.8, shine=.4, gloss=18.0, wear=.8, gain=5.0, fibre=(0, 1, 0, 4.0), farther=62.0),
    '岩': ROCK,
    '崖': dict(ROCK, gain=3.6, pale=(.055, .057, .062), shine=.9, gloss=22.0, env=.08, calm=.8, fibre=(0, 1, 0, 2.2)),
    '顶': dict(shader='solid', tex='纹_岩', body=(.050, .055, .062), pale=(.17, .18, .20), tile=26.0, wide=90.0, bump=.35, bump_wide=1.0, fibre=(0, .7, .7, 6.0), shine=.1, gloss=12.0, wear=.2, gain=3.0),
    '挂': dict(shader='solid', tex='纹_岩', body=(.019, .0203, .0232), pale=(.046, .049, .056), tile=6.0, wide=21.0, bump=.9, bump_wide=1.6, shine=.5, gloss=26.0, wear=.3, gain=2.0, env=.08, env_dir=GLOW, fibre=(0, 1, 0, 6.0), farther=60.0),
    '帘远': dict(shader='solid', tex='纹_岩', body=(.019, .0203, .0232), pale=(.050, .053, .060), tile=11.0, wide=37.0, bump=1.4, bump_wide=1.8, shine=.2, gloss=18.0, wear=.3, gain=4.0, fibre=(0, 1, 0, 6.0), farther=60.0),
    '街': dict(shader='solid', tex='纹_砌石', body=(.022, .0225, .024), pale=(.074, .074, .078), tile=2.0, wide=8.0, bump=2.0, bump_wide=.8, shine=2.2, gloss=60.0, wear=.7, env=.22, patch=.6, env_dir=GLOW),
    '壳': dict(shader='solid', tex='纹_壳', along='纹_壳丝', grain=.24, nacre=1.2, body=(.695, .705, .710), pale=(.91, .92, .925), tile=1.25, wide=2.2, bump=.30, bump_wide=.70, shine=7.0, gloss=22.0, soft=.10, gain=1.42, calm=.8, sheen=GLINT + (.30,), coat=.75, coat_thin=.060, coat_halo=.20, coat_col=(.95, .99, 1.05), self=(1.08, 1.04, .96), deep=(1.0, .95, .87), mottle=.6, env=.10, env_dir=GLOW),
    '小壳': dict(shader='solid', tex='纹_壳', body=(.60, .605, .62), pale=(.7, .7, .7), tile=1.7, wide=5.0, bump=.35, bump_wide=.25, shine=.3, gloss=26.0, soft=.12, even=.35, gain=1.1, self=(1.22, 1.16, 1.05), deep=(1.0, .90, .76), mottle=.6),
    '城': dict(shader='solid', tex='纹_砌石', body=(.4, .42, .46), pale=(.6, .6, .62), tile=9.0, wide=31.0, bump=.6, bump_wide=.4, shine=.0, gloss=10.0, self=(1.05, 1.10, 1.17), mottle=.6),
}
WHAT = [('塔', '塔'), ('中塔_近', '中塔近'), ('中塔', '中塔'), ('远塔', '远塔'), ('帘_远', '帘远'), ('帘', '挂'), ('壳', '壳'), ('小壳', '小壳'), ('顶', '顶'), ('挂', '挂'), ('滩', '岩'), ('石', '岩'), ('街', '街'), ('城', '城'), ('门', '街'), ('洞', '岩'), ('崖', '崖')]
ALBEDO = {'塔': (.05,) * 3, '中塔': (.04,) * 3, '帘': (.03,) * 3, '远塔': (.05,) * 3, '壳': (.68, .66, .62), '小壳': (.68, .66, .62), '顶': (.05,) * 3, '挂': (.02,) * 3, '滩': (.035,) * 3, '石': (.035,) * 3, '街': (.10,) * 3, '城': (.4,) * 3, '门': (.10,) * 3, '洞': (.04,) * 3, '崖': (.035,) * 3}
HOW = {'滩': (.62, 2.2, (.5, .25, .8), .11, 81), '石': (.48, 2.4, (.3, .1, 1), .13, 82), '崖_右': (1.5, 4.0, (.10, .05, 1), .60, 83), '崖_左': (1.9, 4.0, (-.10, .05, 1), .70, 84)}          # 石头上凿的脊和沟：隔几米一道、拉长几倍、往哪边斜、多深、第几号


def sky(d):
    """四面的光：天边那座城那边最亮，左上方一片冷的，头顶不强，镜头这边几乎没有。"""
    side = max(-.80 * d[0] + .15 * d[1] + .55 * d[2], 0) ** 2; back = max(.75 * d[0] + .55 * d[1] + .10 * d[2], 0) ** 3; return COLD * (.016 + .20 * max(d[2], 0) ** 1.5 + .24 * side + .08 * back + .75 * np.exp((d @ FAR - 1) / .10) + .035 * max(-d[2], 0))
BEHIND = (A(9, 225, 30), 7.0, 420, 12000.0)          # 天边那片亮的背后打过来的冷光：洞顶的起伏、石塔的棱都靠它；不照壳
KEY = (A(62, -118, 290), 14.0, 900, 50000.0)          # 照壳的主光：差不多正头顶，略偏右前：壳顶亮，两边和底下暗下去，一片片拱板的边才有影子
def eyes(n):
    """走一路过来镜头在哪，头一个是图上那个。都平平地朝图里头看。"""
    return np.vstack([p.CAM, p.view(np.linspace(1.5, p.LONG, n))[0]])


# ---------- 起伏 ----------
def cut(P, fires):
    """石头凿出脊和沟；灯边上切细，光才落得出一圈圈由亮到暗。"""
    from scipy.spatial import cKDTree
    T, E = cKDTree(fires), eyes(40); out = {}
    def near(X):          # 走一路过来，离镜头最近是几米（镜头后头的不算）
        r = np.full(len(X), 99.0)
        for e in E: v = X - e; d = np.linalg.norm(v, axis=1); r = np.where((v[:, 1] > .5 * d) & (d < r), d, r)
        return r
    lamp = lambda X: np.interp(T.query(X)[0], [.5, 1.6, 3.2, 6], [.12, .23, .50, 9.0])
    for n, (V, F, C, _) in P.items():
        if n in HOW: size, long, lean, deep, seed = HOW[n]; road = lambda X: 1.0 if n.startswith('崖') else ss(.95, 1.7, p.side(X)) * ss(-.10, .10, X[:, 2]); V, F, C = l.carve(V, F, C, lambda X: np.minimum(np.interp(near(X), [6.5, 11, 18, 36], [.26, .48, 1.2, 6.0]), lamp(X)), lambda X, N: deep * (k.ridges(X, seed, size, long, lean) + .25) * road(X))
        elif n in ('街', '塔', '门', '洞'): V, F, C = l.refine(V, F, C, lamp if n != '洞' else lambda X: np.full(len(X), .35), 4)
        out[n] = l.corners(V, F, C, 38 if '壳' in n else 24 if n in ('石', '滩', '塔', '挂') else 40)
    return out


# ---------- 光 ----------
def shine(quick=False):
    from scipy.spatial import cKDTree
    t = time.time(); raw = k.load(f'{p.WORK}/海.npz'); Q = np.load(f'{p.WORK}/灯.npy'); parts = cut(raw, Q[:, :3]); lit, own_ = {}, None
    for n in ('壳', '小壳', '城'): i = cKDTree(raw[n][0]).query(parts[n][0])[1]; lit[n] = np.load(f'{p.WORK}/亮_{n}.npy')[i]; own_ = np.load(f'{p.WORK}/壳.npy')[i] if n == '壳' else own_
    names = list(parts); st = np.r_[0, np.cumsum([len(parts[n][0]) for n in names])]; at = {n: slice(a, b) for n, a, b in zip(names, st, st[1:])}; P, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names]); print('整理', sum(len(x[1]) for x in parts.values()), '面', len(P), '点', round(time.time() - t, 1), 's', flush=True)
    wide = Q[:, 3] * 1.9; lamps = [(A(x, y, z + .16 * min(s, 1.2)), FIRE * 1.9 * s * s, .10 * s, 12.0 * max(s, 1)) for x, y, z, s in Q]; big = len(lamps)          # 每朵火一盏；右头石拱门里头再藏一盏，门洞是亮的，走近了人衬在它前头
    lamps.append((A(46.1, 17.8, 2.6), FIRE * 11.0, .35, 18.0)); V, F, *_ = parts['小壳']; m, lab = l.pieces(V, F); c = np.stack([np.bincount(lab, V[:, i], m) for i in range(3)], 1) / np.bincount(lab, minlength=m)[:, None]; r = np.sqrt(np.bincount(lab, ((V - c[lab]) ** 2).sum(1), m) / np.bincount(lab, minlength=m)); hot = np.zeros(m); np.maximum.at(hot, lab, lit['小壳']); lamps += [(c[i] + A(0, -1.15 * r[i], -.35 * r[i]), FIRE * 1.1 * r[i] ** 2, .3 * r[i], 9.0 * r[i]) for i in np.nonzero(hot > .55)[0]]          # 远处亮着的小圆壳，照着自己脚边的石头
    own = np.full(len(P), -1); own[at['壳']] = own_[:, 0]; thin = np.zeros(len(P)); thin[at['壳']] = np.clip(parts['壳'][2], .15, 1.4) ** 1.5
    def through(j, s, u, r, c, fall): X = np.zeros(len(s), np.float32); a = own[s] == j; X[a] = fall[a] * ss(.12, -.35, c[a]) * np.exp(-r[a] / (.34 * max(wide[j], .3))) * thin[s[a]] if a.any() else 0; return X          # 壳里的火从壳身上透出来：只透自己这一只，离火越远越暗
    def front(j, s, u, r, c, e):
        a = own[s] == j
        if a.any(): w = max(wide[j], .3); e = e.copy(); e[a] = e[a] * .038 + .10 * ss(-.35, .12, c[a]) * np.exp(-r[a] / (.26 * w)) / (w * w * .25)
        return e
    S, _ = l.scene([parts[n][:2] for n in names if not n.startswith(('顶', '帘', '挂', '城', '小壳', '远塔'))]); E, X, M = l.shine(P, N, lamps, S, 5 if quick else 9, .02, through, front=front)
    cold, key = (l.shine(P, N, [(q[0], A(1, 1, 1), q[1], q[2])], S, 5 if quick else 16, h, log=False)[0][:, 0] for q, h in ((BEHIND, .05), (KEY, .006))); see = np.zeros(len(P), bool); G = eyes(16)
    for e in np.vstack([G, G * [1, 1, -1]]): v = e - P; see |= (v * N).sum(1) > -.08 * np.linalg.norm(v, axis=1)          # 一路上都背对镜头的面不用给显卡；水里的倒影是从水底下往上看的，也算上
    B = l.bake(parts, [], sky, ALBEDO, 80 if quick else 200, block=('顶', '帘', '挂', '城', '小壳', '远塔'), lit={n: E[at[n]] for n in names}); pickle.dump((parts, lit, own_, at, B, E, X, M, cold, key, see), open(WARMED, 'wb'), 4); print('光算好了', round(time.time() - t, 1), 's', flush=True)


# ---------- 配 ----------
BACK = {'壳': 0, '小壳': 0, '顶': .30, '帘': .5, '帘_远': .5, '挂': .6}          # 背后那片冷光各吃几成
def mix():
    t = time.time(); parts, lit, own, at, B, E, X, M, cold, key, see = pickle.load(open(WARMED, 'rb')); items = []
    for n, (V, F, C, N) in parts.items():
        m = next(m for q, m in WHAT if n == q or n.startswith(q + '_')); s = at[n]; e, q, o = B[n]; f = l.calm(E[s] @ LUM, 2.6 if m == '街' else 7.0)[:, None]; a, b = cold[s] * BEHIND[3] * BACK.get(n, 1.0), key[s] * KEY[3] * ((.92 + .85 * ss(.76, .985, N @ unit(A(-.16, -.70, .69)))) if n == '壳' else 1.0 if n == '小壳' else 1.25 if m == '岩' else .30 if n == '塔' else .10); e = e * (.46 if m == '岩' and n != '洞' else (.08 + .46 * ss(-.55, .85, N @ unit(A(.55, -.25, .80))))[:, None] if n == '壳' else 1.0); x, d = l.mix(e, q, E[s] * f + a[:, None] * COLD + b[:, None] * A(1.0, .99, .97), M[s] * f + a[:, None] * unit(BEHIND[0] - V) + b[:, None] * unit(KEY[0] - V)); x = x / np.pi
        if n == '壳': x = x * np.clip((x @ LUM) / .21, .2, 2.4)[:, None] ** .45          # 壳面滑：亮的更亮、暗的更暗
        if m in '岩崖':
            if n in HOW: v = k.ridges(V, HOW[n][4], *HOW[n][:3]); C = C * (.55 + .45 * ss(-.60, -.15, v) + .8 * ss(-.24, -.03, v))          # 脊发白，沟里黑
            x, d, o = l.unbury(V, x, d, o)
        z = dict(名=n, 材=m, V=V, N=N, F=F[l.grow(V, F, see[s], 1)[F].any(1)], 深浅=C, 光=x, 向=d, 敞=o, 湿=np.clip(1.15 - V[:, 2] / 1.6, .25, 1) if m in '岩崖街' else np.clip(1 - V[:, 2] / 6, 0, 1) if m == '塔' else .3 if m == '挂' else 0.0, 块={'顶': 120.0, '帘': 120.0, '帘_远': 120.0, '塔': 60.0, '中塔': 120.0, '中塔_近': 120.0, '远塔': 260.0, '挂': 70.0, '小壳': 160.0, '滩': 40.0, '石': 26.0, '街': 26.0, '壳': 26.0, '城': 300.0}.get(n, 20.0))
        if n == '壳': a = 1 - np.exp(-(X[s] @ LUM) / 5.0); z['亮'] = np.where(own[:, 0] >= 0, .42 * a ** 1.25, np.where(own[:, 0] == -2, lit[n], .42 * lit[n])).clip(0, 1); z['纹'] = own[:, 1:]
        elif n in lit: z['亮'] = lit[n] ** 1.35 if n == '小壳' else lit[n]
        if m in '塔岩崖街顶挂' or m in ('中塔近', '帘远'): z['杂'] = l.worn(V, F, N)
        items.append(z)
    pack.save(f'{STAGE}/空壳静海', items, about(), size=16.0); print('配好', round(time.time() - t, 1), 's')


BANK = [(8.8, 1.0, .008), (9.9, 1.1, .024), (11.0, 1.1, .020), (12.1, 1.0, .010), (42.6, 1.1, .018), (43.8, 1.1, .010), (60.0, 1.1, .009), (61.6, 1.1, .011), (63.2, 1.1, .009), (64.6, 1.1, .008)]          # 走到第几米、多高、多浓：人身后是黑石头的几处，在路和石头当中垫一小团贴地的薄雾


def about():
    """材质、水、雾、火苗、镜头、路。"""
    Q = np.load(f'{p.WORK}/灯.npy'); c0 = p.at(p.CITY[0], p.CITY[1], p.CITY[2])
    lake = dict(shader='lake', wave='纹_水', shore='图_岸距_静海', puff='纹_雾', net='纹_沫网', chart=(p_.MAP[0], -p_.MAP[1], p_.MAP[2]), reach=3.0, tint=(.83, .98, 1.13), deep=(.0002, .0009, .0023), low=(.02, .023, .029), high=(.004, .005, .007), foam=(.15, .158, .17), use_mirror=True, rough=.034, net_on=.95, mirror_gain=.74, streak=2.0, grey=.6)
    puff = lambda q, z, c, thick, sc, rag=.5, dx=.0015: dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=thick, rag=rag, scale=sc, drift=(dx, 0), upright=1.0))
    puffs = [puff(*q) for q in (((3.5, 342, 46), (150, 130), (.115, .126, .145), .85, (.3, .3)), ((3.5, 342, 40), (46, 84), (.30, .32, .35), .60, (.2, .2)), ((-60, 190, 9), (190, 30), (.055, .061, .072), .5, (1.0, .4)), ((70, 170, 8), (200, 26), (.050, .056, .066), .5, (1.1, .4)), ((10, 90, 3), (170, 12), (.046, .052, .062), .42, (1.4, .4)), ((-30, 52, 2), (90, 7), (.040, .045, .054), .35, (1.4, .4)), ((52, 50, 2), (90, 7), (.040, .045, .054), .35, (1.4, .4)), ((-17, 13.4, 1.5), (17, 3.4), (.066, .078, .092), .80, (.55, .3)), ((-27, 12.6, 1.9), (9, 3.6), (.060, .071, .084), .75, (.4, .3)), ((36.6, 15.2, 1.7), (14, 4.2), (.088, .103, .121), .85, (.5, .3)), ((41.0, 16.4, 2.1), (11, 4.8), (.086, .100, .118), .85, (.4, .3)), ((43.6, 15.6, 1.9), (9, 4.4), (.080, .092, .108), .85, (.4, .3)),
        ((c0[0], 344, 78), (12, 150), (.36, .385, .42), .36, (.05, .3), .15), ((c0[0], 343, 70), (34, 150), (.22, .245, .275), .36, (.1, .3), .2), ((c0[0], 300, 3.5), (110, 10), (.24, .262, .29), .50, (1.2, .3)), ((-46, 96, 1.6), (90, 5.0), (.085, .089, .094), .55, (1.3, .3)), ((60, 92, 1.4), (90, 4.6), (.085, .089, .094), .55, (1.3, .3)))]
    haze = [(*np.round(pack.turn(A(x, y - .25, z + .25)), 2).tolist(), round(float(.0030 * q ** 1.5), 4)) for x, y, z, q in Q] + [(*pack.turn(A(x, y, 1.6)).tolist(), -.030) for x, y in ((-22, 52), (4, 58), (30, 50), (52, 60))]          # 火边上的雾；后四处是水面尽头几片冷的亮雾：塔脚和人都衬在它前头
    s = np.arange(1.5, p.LONG, .5); foot = p.way(s); e, v = p.view(s)          # 头一米半在塌塔的影子里，看不清人，从亮处开始
    bank = [(*pack.turn(p.way(A(m + 1.5))[0] + A(0, 1.5, h)).round(2).tolist(), -w) for m, h, w in BANK]
    return dict(mats=MATS, void=(.010, .012, .015), water=0.0, lake=dict(at=(10, 0, -130), size=(560, 330), mat=lake, mirror=True), flames=[(*pack.turn(q[:3]).tolist(), float(.44 + .36 * q[3])) for q in Q], flame=dict(wide=1.0, glow=.34, tall=.42, plump=1.65, core=(1.0, .98, .93), halo=(1.0, .92, .78)), haze=haze, haze_walk=bank, clouds=puffs,
                fog=dict(low=(.053, .071, .092), high=(.0125, .0165, .0215), band=(14, 100), far=(165, 170), top=.985, pool=(.020, 1.4, 60.0, 0), pool_col=(.056, .066, .079), glow=(.118, .136, .156), glow_dir=GLOW, glow_wide=.046), fog_walk=dict(pool=(.062, 1.9, 6.0, 0), pool_col=(.064, .076, .091)), mats_walk={'岩': dict(env=.8)},
                cams={'图': dict(pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=(0, (p.HORIZON - p.H / 2) / p.W))}, way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(e).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, shift=(0, (p.HORIZON - p.H / 2) / p.W), wet=0.0))


class p_:          # 岸线图：离水边的石头、空壳多远。盖住近处这一块
    MAP = (-36.0, -2.0, 92.0)
def chart():
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    P = k.load(f'{p.WORK}/海.npz'); n = 2048; g = np.zeros((n, n), bool)
    for q in ('滩', '石', '壳', '塔', '门', '崖_左', '崖_右'):
        V, F, *_ = P[q]; T = V[F]; a = T[..., 2].min(1) < .02; b = T[..., 2].max(1) > -.02; T = T[a & b]; w = np.random.default_rng(1).dirichlet((1, 1, 1), (len(T), 60)); X = np.einsum('nkj,njd->nkd', w, T).reshape(-1, 3); X = X[np.abs(X[:, 2]) < .06]; u = ((X[:, 0] - p_.MAP[0]) / p_.MAP[2] * n).astype(int); v = ((X[:, 1] - p_.MAP[1]) / p_.MAP[2] * n).astype(int); m = (u >= 0) & (u < n) & (v >= 0) & (v < n); g[v[m], u[m]] = True
    d = gaussian_filter(distance_transform_edt(~g), 2.2) * p_.MAP[2] / n; x, y = np.meshgrid(p_.MAP[0] + (np.arange(n) + .5) / n * p_.MAP[2], p_.MAP[1] + (np.arange(n) + .5) / n * p_.MAP[2]); m = sum(np.exp(-((x - a) / r) ** 2 - ((y - b) / q) ** 2) for a, b, r, q in ((-2.6, 7.0, 3.0, 3.2), (-3.4, 11.5, 2.2, 2.4), (13.5, 19.5, 4.5, 2.0), (34.0, 11.5, 3.0, 3.0), (22.0, 13.4, 6.0, 1.2))); Image.fromarray((np.dstack([np.clip(.5 - d / 3, 0, 1), np.clip(m, 0, 1), 0 * d]) * 255 + .5).astype(np.uint8)[::-1]).save(f'{STAGE}/图_岸距_静海.png')


if __name__ == '__main__':
    os.makedirs(STAGE, exist_ok=True)
    if '只改' in sys.argv: pack.retouch(f'{STAGE}/空壳静海', about())
    else: '只配' in sys.argv or (chart(), shine('快' in sys.argv)); mix()
