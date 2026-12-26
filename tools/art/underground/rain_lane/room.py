"""雨巷：打光、配料子，存给游戏。
用法：room.py [快]     全算，存到 STAGE/雨巷.bin、.json；快：天光算粗一点，看大明暗
      room.py 只配     光用上回算好的，重配深浅、料子，几秒
      room.py 只改     只换料子、雾、雨、镜头，一秒
      room.py 灰模     同一套料子和光，房子全换成没有细节的方块，看这一套自己立不立得住；存成“雨巷灰模” """
import math, os, pickle, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack
from kit import ss, unit
from light import LUM
from plan import A
from style import probe
from style.blade import Blade
GREY = '灰模' in sys.argv; NAME = '雨巷灰模' if GREY else '雨巷'
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage')); WARMED = f'{p.WORK}/光{"_灰" if GREY else ""}.pkl'
COLD, FIRE = A(.86, .98, 1.14), A(1.16, .74, .36)
GLOW = pack.turn(unit(A(p.TOWER[0] - 13, p.TOWER[1] + 10, 40))).tolist()          # 针塔在哪边，那边的雾最亮
OPEN = ('灯笼', '布', '天幕', '山', '针塔', '塔火', '灯火', '窗纸', '远窗纸')          # 不挡光的
kind = lambda n: n.split('_')[0]


# ---------- 料子：只有四样脾气。石头、瓦、湿木头只反光；纸只透光；泥墙、布只吃光；铜只闪一线 ----------
SEEN = dict(mist_seen=(.150, .185, .220), mist_dir=GLOW, key=(.36, .80, -.48, 1.0), key_col=(.27, .33, .40))
UP, ALONG, IN = (0, 1, 0), (1, 0, 0), (0, 0, 1)
stone = lambda **q: dict(dict(shader='stone', tex='纹_石板', **SEEN), **q)
wood = lambda way, **q: stone(**dict(dict(tex='纹_木', body=(.0225, .0172, .0132), tile=.95, wide=3.3, bump=.16, bump_wide=.12, wet=.62, film=.62, lamp_film=1.2, ridge=.22, fibre=way + (9.0,)), **q))
paper = lambda **q: dict(dict(shader='wax', grain=0.0, body=(.60, .605, .595), film=.4, hue=0.0, **SEEN), **q)
street = lambda **q: dict(dict(shader='street', tex='纹_石板', puff='纹_雾', body=(.0185, .0188, .0200), tile=2.3, wide=7.3, bump=.55, bump_wide=.35, film=1.0, lamp_film=1.7, mirror_gain=1.15, uneven=.040, level=.001, **SEEN), **q)
MATS = {
    '瓦': stone(tex='纹_湿石', body=(.0118, .0128, .0148), tile=1.3, wide=4.3, bump=.26, bump_wide=.22, wet=1.0, film=1.15, lamp_film=1.6, ridge=.35),
    '木竖': wood(UP), '木横': wood(ALONG), '木进': wood(IN), '檐底': wood(IN, body=(.0140, .0108, .0086), film=.22),
    '泥': stone(tex='纹_泥', body=(.176, .162, .144), tile=1.8, wide=5.3, bump=.60, bump_wide=.30, wet=.10, film=.10, lamp_film=.10, moss=(.024, .036, .018)),
    '台阶': stone(body=(.0245, .0248, .0262), tile=1.9, wide=5.7, bump=.50, bump_wide=.4, wet=.95, film=.75, lamp_film=1.5, ridge=.30, moss=(.012, .021, .009)),
    '地底': stone(body=(.0110, .0125, .0110), tile=1.4, wide=5.2, bump=.6, bump_wide=.5, wet=.8, film=.4, moss=(.012, .021, .009)),
    '街面': street(), '上街': street(ground=p.UP, rain=0.0, level=-.007, uneven=.030, film=.95),
    '缸': stone(body=(.0105, .0095, .0085), tile=1.2, wide=4.0, bump=.15, bump_wide=.12, wet=1.0, film=1.8, lamp_film=2.0),
    '竹编': stone(tex='纹_编', body=(.070, .055, .036), tile=.40, wide=3.0, bump=.8, bump_wide=.0, wet=.35, film=.30, moss=(.016, .030, .012)),
    '铜': stone(body=(.085, .058, .024), tile=.6, wide=2.0, bump=.10, bump_wide=.10, wet=1.0, film=2.2, lamp_film=4.0),
    '布': stone(tex='纹_布', body=(.0260, .0420, .0900), tile=.8, wide=2.6, bump=.30, bump_wide=.15, wet=.0, film=.04, lamp_film=.05, swing=.035, slack=.15),
    '窗纸': paper(body=(.42, .40, .36), fire=(1.10, .72, .36), deep=(1.0, .46, .15), glow=1.0), '封条': paper(body=(.62, .62, .605)), '灯笼纸': paper(body=(.66, .665, .655), soft=.60, swing=.055, slack=.55), '灯笼木': wood(UP, film=.3, swing=.055),
    '塔火': paper(body=(.8, .8, .8), fire=(1.35, 1.18, .90), deep=(1.35, 1.18, .90), farther=-326.0), '灯火': paper(fire=(1.2, .85, .5), deep=(1.2, .85, .5)),
    '针塔': paper(body=(.70, .715, .72), farther=-302.0, film=0.0, fire=(.95, .95, .92), deep=(.72, .86, 1.06)), '天幕': stone(body=(.02, .02, .02), farther=900.0, film=0.0),
}
MATS.update({f'山{i + 1}': stone(tex='纹_湿石', body=(.016, .020, .024), tile=17.0, wide=47.0, bump=.8, bump_wide=.8, wet=.2, film=.25, fibre=UP + (2.4,), farther=-y + d) for i, (y, d) in enumerate(((88, 52.0), (128, 66.0), (182, 84.0), (250, 104.0)))})
FAR = {'远瓦': '瓦', '远木竖': '木竖', '远木横': '木横', '远木进': '木进', '远檐底': '檐底', '远泥': '泥', '远窗纸': '窗纸'}
MATS.update({n: dict(MATS[m], **({'bump': MATS[m]['bump'] * .5} if 'bump' in MATS[m] else {})) for n, m in FAR.items()})
ALBEDO = {'瓦': .035, '木': .035, '檐底': .03, '泥': .26, '台阶': .06, '地底': .04, '街面': .05, '上街': .05, '缸': .03, '竹编': .10, '铜': .10, '布': .03, '窗纸': .4, '封条': .6, '灯笼纸': .6, '灯笼木': .03, '灰': .12}; ALBEDO = {n: (v * 1.02, v, v * .95) for n, v in ALBEDO.items()}; ALBEDO.update({n: ALBEDO.get(m, ALBEDO['木']) for n, m in {**FAR, '塔火': '封条', '灯火': '封条', '针塔': '封条', '山1': '瓦', '山2': '瓦', '山3': '瓦', '山4': '瓦', '天幕': '瓦', '木竖': '木', '木横': '木', '木进': '木'}.items()})


def sky(d):
    """四面的光：头顶那一条窄窄的天最亮，山谷那边一片雾也亮，镜头这边是对面一排屋，几乎没有。"""
    up, back = max(d[2], 0), max(d[1], 0); front = max(-d[1], 0) * ss(.25, .70, d[2]); return COLD * (.034 + .60 * up ** 2.2 + .40 * back * ss(-.25, .30, d[2]) + .46 * front)


# ---------- 整理 ----------
def load():
    Z = np.load(f'{p.WORK}/{"灰模" if GREY else "巷"}.npz'); P = {n[:-2]: (Z[n].astype(float), Z[n[:-1] + 'F'].astype(np.int64), Z[n[:-1] + 'C'].astype(float)) for n in Z.files if n.endswith('|V')}; O = {}
    for n, v in P.items(): O.setdefault(kind(n), []).append(v)
    from style.house import join
    return {n: join(v) for n, v in O.items()}          # 同一样料子并成一份，存的时候再按地方切块
def hang(H):
    """挂着会晃的：属性后头多两列，离挂的地方多远、各自的拍子。"""
    out = {}; g = k.rng(9)
    for a, b, at, x, y in H:
        beat = g.random()
        for n, q in ((a, x), (b, y)):
            if n and q: V, F, C = q; out.setdefault(n, []).append((V + at, F, np.c_[C, np.clip(-V[:, 2], 0, None), np.full(len(V), beat)]))
    from style.house import join
    return {n: join(v) for n, v in out.items()}
def cut(P, lamps):
    """面切细，光才有地方落：挨着灯的切得细，远处的随它去。"""
    from scipy.spatial import cKDTree
    T = cKDTree(np.array([q[0] for q in lamps])); out = {}
    for n, (V, F, C) in P.items():
        if n[0] == '山' or n in ('天幕', '针塔', '塔火', '灯火', '灯笼纸', '灯笼木', '布'): out[n] = l.corners(V, F, C, 60); continue
        far = n.startswith('远'); lim = lambda X: np.minimum(np.interp(T.query(X)[0], [.6, 1.6, 3.5, 7], [.14, .24, .50, 9.0]), np.interp(X[:, 1], [2, 5, 12, 30], [.70, 1.0, 1.8, 3.0]) * (1.5 if n in ('檐底', '木进', '地底') else 1.0) if n != '瓦' else 9.0); V, F, C = l.refine(V, F, C, (lambda X: np.full(len(X), 2.4)) if far else lim, 4); out[n] = l.corners(V, F, C, {'瓦': 50, '远瓦': 50, '泥': 40, '竹编': 40, '缸': 60, '铜': 60, '窗纸': 60}.get(n, 34))
    return out


# ---------- 光 ----------
def shine(quick=False):
    t = time.time(); P = load(); drip, H = pickle.load(open(f'{p.WORK}/挂.pkl', 'rb')); H = {} if GREY else hang(H); lamps = [(A(*q[:3]), FIRE * q[3], q[4], q[5]) for q in np.load(f'{p.WORK}/灯.npy')]; parts = cut({**P, **H}, lamps)
    solid = [n for n in parts if not n.startswith(OPEN)]; S, _ = l.scene([parts[n][:2] for n in solid]); shade = l.scene([parts[n][:2] for n in solid + [q for q in ('灯笼纸', '灯笼木', '布', '窗纸') if q in parts]])[0]
    blades = [Blade(**b).bake(shade, f'{STAGE}/图_光刀_{NAME}_{q}.png') for b, q in zip(p.BLADES, 'ab')]; shafts(blades[1], f'{STAGE}/图_光柱_{NAME}.png'); print('光刀', [b.size.tolist() for b in blades], round(time.time() - t, 1), 's', flush=True)
    thin = [n for n in ('灯笼纸', '布') if n in parts]; parts.update({f'{n}背': (*parts[n][:3], -parts[n][3]) for n in thin}); names = list(parts); st = np.r_[0, np.cumsum([len(parts[n][0]) for n in names])]; at = {n: slice(a, b) for n, a, b in zip(names, st, st[1:])}; X, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names]); print('整理', sum(len(x[1]) for x in parts.values()), '面', len(X), '点', round(time.time() - t, 1), 's', flush=True)
    E, _, M = l.shine(X, N, lamps, S, 5 if quick else 12, .02); direct = sum((b.lit(X, N) * np.pi)[:, None] * b.col for b in blades)
    B = l.bake({n: (v[0], v[1], v[2][:, 0], v[3]) for n, v in parts.items()}, [], sky, {n: ALBEDO[n[:-1] if n.endswith('背') else n] for n in names}, 90 if quick else 260, block=(*OPEN, *[f'{n}背' for n in thin]), lit={n: (E + direct)[at[n]].astype(np.float32) for n in names})
    G, L = eyes(24); see = np.zeros(len(X), bool)
    for e in np.vstack([G, G * [1, 1, -1]]): v = e - X; see |= (v * N).sum(1) > -.05 * np.linalg.norm(v, axis=1)
    drips = drop(drip, S); cover(S); pickle.dump((parts, at, B, E, M, see, drips), open(WARMED, 'wb'), 4); print('光算好了', round(time.time() - t, 1), 's', flush=True)
def eyes(n): e, f = p.view(np.linspace(.5, p.LONG, n)); return e, f
def drop(lines, S):
    """檐口每一垄往下滴：掉到碰着东西为止。返回 (檐口的点, 多长)。"""
    X = np.vstack(lines) if lines and not GREY else np.zeros((0, 3)); X = X[(X[:, 0] > -13) & (X[:, 0] < 52)]
    if not len(X): return X, X[:, 0]
    r = S.run((X - [0, .02, .10]).astype(np.float32), np.broadcast_to(np.array([0, 0, -1], np.float32), X.shape).copy(), output=1); return X, np.where(r['primID'] >= 0, r['tfar'], 6.0) + .10
AREA = (-14.0, -8.0, 70.0, 36.0)
def cover(S):
    """从天上往下看，每处最高的东西有多高：檐底下没有雨。"""
    from PIL import Image
    w, h = 560, 288; x, y = np.meshgrid(AREA[0] + (np.arange(w) + .5) / w * AREA[2], AREA[1] + (np.arange(h) + .5) / h * AREA[3]); O = np.stack([x, y, np.full(x.shape, 40.0)], -1).reshape(-1, 3).astype(np.float32); r = S.run(O, np.broadcast_to(np.array([0, 0, -1], np.float32), O.shape).copy(), output=1); z = np.where(r['primID'] >= 0, 40 - r['tfar'], -8).reshape(h, w); Image.fromarray((np.clip(z / 16, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(f'{STAGE}/图_遮雨_{NAME}.png')


# ---------- 配 ----------
def mix():
    t = time.time(); parts, at, B, E, M, see, (dx, dl) = pickle.load(open(WARMED, 'rb')); items = []
    for n, (V, F, C, N) in parts.items():
        if n.endswith('背'): continue
        s = at[n]; e, q, o = B[n]; f = l.calm(E[s] @ LUM, 9.0)[:, None]; x, d = l.mix(e, q, E[s] * f, M[s] * f); x = x / np.pi
        if f'{n}背' in parts: j = at[f'{n}背']; x = x + .55 * (B[f'{n}背'][0] + E[j]) / np.pi; d = d * .5
        if n in ('台阶', '地底', '街面', '上街', '泥', '木竖', '木横', '木进'): x, d, o = l.unbury(V, x, d, o, reach=.30)
        c = C[:, 0]
        if n in ('台阶', '街面', '上街', '木横', '竹编', '缸'): q = 1 - .80 * ss(-2.8, -6.0, V[:, 1]); c = c * q; o = o * q; x = x * (.35 + .65 * q)[:, None]          # 越靠镜头越沉下去，画面底下是一条黑的
        z = dict(名=n, 材=n, V=V, N=N, F=F[l.grow(V, F, see[s], 1)[F].any(1)], 深浅=np.clip(c, 0, 2), 光=x, 向=d, 敞=o, 湿=.9 if n in ('台阶', '瓦', '街面', '上街', '缸') else np.clip(1.0 - V[:, 2] / 3.0, .15, 1), 亮=C[:, 1], 暖=C[:, 2], 块={'天幕': 900.0, '远瓦': 26.0}.get(n, 200.0 if n[0] == '山' else (60.0 if n.startswith('远') else 14.0)))
        if n in ('瓦', '台阶', '街面', '上街', '木竖', '木横', '木进', '竹编'): z['杂'] = .5 + (l.worn(V, F, N) - .5) * (1 - .9 * ss(-2.8, -5.5, V[:, 1]))
        if C.shape[1] > 3: z['纹'] = C[:, 3:5]
        items.append(z)
    np.save(f'{p.WORK}/人光.npy', np.array([man(items)], object), allow_pickle=True); pack.save(f'{STAGE}/{NAME}', items + air_(dx, dl), about(), size=16.0); print('配好', round(time.time() - t, 1), 's')
def quads(at, uv, more):
    n = len(at); return dict(V=np.repeat(at, 4, 0), N=np.tile([[0, -1.0, 0]], (4 * n, 1)), F=(np.arange(n)[:, None] * 4 + np.array([[0, 1, 2, 0, 2, 3]])).reshape(-1, 3), 纹=np.tile(uv, (n, 1)), 纹2=np.repeat(more, 4, 0), 光=np.zeros((4 * n, 3)), 块=9e9)
def air_(dx, dl):
    """雨丝、檐口的滴水、光柱里的雾。"""
    g = k.rng(5); uv = A((0, 0), (1, 0), (1, 1), (0, 1)); out = [dict(名='雨', 材='雨', **quads(g.random((3400, 3)), uv, np.zeros((3400, 2))))]
    if len(dx): out.append(dict(名='滴水', 材='滴水', **quads(dx, uv, np.c_[dl, g.random(len(dx)) * 9])))
    n, w, h, half, top = p.SHEETS; D = p.D2 / p.D2[2]; V, T, K = [], [], []
    for i, y in enumerate(sheet_y()): a, b = i % 6, i // 6; V += [(p.BEAM[0] + u + D[0] * z, y + D[1] * z, z) for u, z in ((-half, 0), (half, 0), (half, top), (-half, top))]; T += [((a * w + q) / (6 * w), (b * h + r) / (-(-n // 6) * h)) for q, r in ((.5, h - .5), (w - .5, h - .5), (w - .5, .5), (.5, .5))]; K += [((1.35 if y > .15 else .30) / n, 0)] * 4          # 人前头的几片淡，不然黑的人蒙上一层灰
    out.append(dict(名='光柱', 材='光柱', V=np.array(V), N=np.tile([[0, -1.0, 0]], (4 * n, 1)), F=(np.arange(n)[:, None] * 4 + np.array([[0, 1, 2, 0, 2, 3]])).reshape(-1, 3), 纹=np.array(T), 纹2=np.array(K), 光=np.zeros((4 * n, 3)), 块=9e9)); return out
def sheet_y(): return np.linspace(p.BEAM[2] + .15, p.BEAM[3] - .15, p.SHEETS[0])[::-1]          # 从里往外画
def shafts(b, path):
    """光柱：顺着光立一片片斜板，板上哪儿有光先问好，边上糊开一点，拼成一张图。"""
    from PIL import Image; from scipy.ndimage import gaussian_filter
    n, w, h, half, top = p.SHEETS; D = p.D2 / p.D2[2]; out = np.zeros((-(-n // 6) * h, 6 * w), np.float32); u, z = np.meshgrid((np.arange(w * 3) + .5) / (w * 3) * 2 * half - half, top - (np.arange(h * 2) + .5) / (h * 2) * top)
    for i, y in enumerate(sheet_y()): L = b.lit(np.stack([p.BEAM[0] + u + D[0] * z, y + D[1] * z, z], -1).reshape(-1, 3)).reshape(u.shape); L = gaussian_filter(L, (2.6, 5.5)).reshape(h, 2, w, 3).mean((1, 3)); a, r = i % 6, i // 6; out[r * h:(r + 1) * h, a * w:(a + 1) * w] = L * ss(0, .06, np.linspace(0, 1, w)) * ss(1, .94, np.linspace(0, 1, w))
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(path)
def man(items):
    s = np.arange(0, p.LONG, .5); lamps = [(A(*q[:3]), float(q[3]) / np.pi, float(q[4]), float(q[5]), 0) for q in np.load(f'{p.WORK}/灯.npy')]
    def colour(i): m = MATS[i['材']]; n = len(i['V']); c = np.asarray(i['光']) * np.asarray(m['body']) * m.get('gain', 1.0) * np.broadcast_to(np.asarray(i['深浅'], float), (n,))[:, None]; return c + np.asarray(i['亮'])[:, None] * A(1.0, .75, .45) if i['材'] == '窗纸' else c
    return probe.man(p.way(s), .5, lamps, items, colour, lambda d: sky(d) / np.pi, block=OPEN)


def about():
    s = np.arange(0, p.LONG, .5); foot = p.way(s); e, f = p.view(s); fire = np.load(f'{p.WORK}/塔火.npy'); Q = np.load(f'{p.WORK}/灯.npy'); shift = (0, (p.HORIZON - p.H / 2) / p.W)
    puff = lambda at, size, col, thick, sc, rag=.5, dx=.0015: dict(at=pack.turn(A(*at)).tolist(), size=size, mat=dict(puff='纹_雾', col=col, thick=thick, rag=rag, scale=sc, drift=(dx, 0), upright=1.0))
    clouds = [puff((p.TOWER[0] + 4, 322, 122), (190, 40), (.170, .205, .240), .90, (.6, .3), .50), puff((fire[0], fire[1] - 2, fire[2]), (30, 30), (.95, .80, .56), .42, (.1, .1), .05, 0), puff((14, 150, 16), (210, 40), (.165, .200, .235), .70, (1.0, .4)), puff((18, 52, 8), (80, 18), (.140, .172, .205), .60, (1.1, .4)), puff((36, 40, -1.5), (64, 9), (.140, .172, .205), .75, (1.2, .5)), puff((30, 14.5, -.6), (26, 5.0), (.120, .142, .165), .60, (.9, .4)), puff((44, 15.5, -.4), (26, 5.4), (.120, .142, .165), .60, (.9, .4)), puff((-.4, 9.0, 1.6), (3.0, 5.0), (.085, .100, .118), .6, (.4, .6))]
    haze = [(*np.round(pack.turn(A(*q[:3])), 3).tolist(), round(float(.0034 * (q[3] / 2.2) ** .75), 5)) for q in Q]
    lamps = [(*pack.turn(A(*q[:3]) + [0, 0, .02]).tolist(), .085, 0) for q in Q if q[4] < .2]
    o = dict(mats=dict(MATS, 雨=dict(shader='rain', blade_gain=.34, mist=(.036, .044, .054), trail=.040, thin=.0030, cover=f'图_遮雨_{NAME}', cover_at=(AREA[0], -AREA[1], AREA[2], AREA[3])), 滴水=dict(shader='drip'), 光柱=dict(shader='shaft', puff='纹_雾', sheet=f'图_光柱_{NAME}', thick=.40)), void=(.015, .023, .037), water=0.0, mirror=dict(mats=['街面', '上街'], scale=.5, skip=['雨', '滴水', '山']), all={}, flames=lamps, flame=dict(wide=1.0, glow=.30, tall=.5, plump=1.2, core=(1.0, .90, .66), halo=(1.0, .72, .36)), haze=haze, clouds=clouds,
             fog=dict(low=(.112, .148, .182), high=(.015, .023, .037), band=(1.0, 25), reach=40.0, far=(13.5, 26), top=1.0, glow=(.105, .130, .150), glow_dir=GLOW, glow_wide=.050), way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(e).round(4).tolist(), look=np.tile([[0.0, 0.0, -1.0]], (len(s), 1)).tolist(), lens=p.F / p.W, lenses=(f / p.W).round(5).tolist(), shift=shift, wet=.02, mirror=(24.6, 26.6), mirror_up=(27.0, 29.4, p.UP, 0.0)),
             cams={'图': dict(pack.lens(A(17.0, -10, 1.42), A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.FAR_F, (p.W, p.H)), shift=shift)})
    blades = [Blade(**b) for b in p.BLADES]
    for b, q in zip(blades, 'ab'): b.name = f'图_光刀_{NAME}_{q}'; o['all'].update(b.shader(q))
    if os.path.exists(f'{p.WORK}/人光.npy'): o['man'] = dict(np.load(f'{p.WORK}/人光.npy', allow_pickle=True)[0], mat=dict(lamp_col=(1.14, .76, .40), rim=9.0, blade_soak=.12, blade_rim=.09))
    return o


if __name__ == '__main__':
    os.makedirs(STAGE, exist_ok=True)
    if '只改' in sys.argv: pack.retouch(f'{STAGE}/{NAME}', about())
    else: '只配' in sys.argv or shine('快' in sys.argv); mix()
