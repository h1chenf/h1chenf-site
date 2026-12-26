"""针尖栈道：打光，存给游戏。
用法：room.py [快]      全算，约两分钟；存到 STAGE（默认 tools/art/godot/underground/stage）/针尖栈道.bin、.json
      room.py 补冷      只重算改过的那几组冷光（GLOWS），二十来秒
      room.py 只配      光用上回算好的，重新配深浅、材质，几秒
      room.py 只改      只换材质、水、雾、镜头，一秒"""
import os, pickle, sys, time, numpy as np
import plan as p
import follow, kit as k, light as l, pack
from kit import ss, unit
from light import LUM
from plan import A
STAGE = p.STAGE; WARMED = f'{p.WORK}/光.pkl'
COLD, FIRE = A(.90, .975, 1.11), A(1.07, 1.0, .88)          # 冷光、烛火
LAKE = pack.turn(unit(A(.25, 1, .10))).tolist()          # 湖上亮雾在哪边
GLINT = tuple(float(x) for x in pack.turn(unit(A(.30, .55, .78))))          # 湿石头上映出来的那片天光从哪边来
CLIFF = dict(broad='纹_崖', broad_on=1.0, vein=1.25, wide=9.0)
ROCK = dict(shader='solid', tex='纹_岩', gain=1.0, body=(.026, .027, .031), pale=(.170, .172, .184), tile=2.7, bump=.9, bump_wide=1.25, shine=1.6, gloss=26.0, wear=.8, env=.35, env_dir=LAKE, sheen=GLINT + (.35,), sheen_calm=.8, patch=1.0, calm=.6, quiet=300.0, **CLIFF)
STONE = dict(shader='solid', tex='纹_砌石', gain=1.0, body=(.082, .081, .081), pale=(.27, .265, .26), tile=2.0, wide=9.0, bump=1.1, bump_wide=.6, shine=1.0, gloss=30.0, wear=.8, quiet=120.0)
MATS = {
    '崖': ROCK, '崖远': dict(ROCK, tile=5.0, wide=17.0, vein=.5, bump=.6, shine=.5), '崖右远': dict(ROCK, tile=5.0, wide=17.0, vein=.5, bump=.6, shine=.5, farther=-60.0), '崖中': dict(ROCK, tile=3.4, wide=12.0, vein=.9), '崖近': dict(ROCK, tile=2.0, wide=6.4, bump=1.0, bump_wide=.8, vein=.75), '岸': dict(ROCK, body=(.034, .0355, .041), tile=3.0, wide=8.0), '岸近': dict(ROCK, body=(.030, .0315, .036), tile=3.0, wide=8.0),
    '石': STONE,
    '地': dict(STONE, body=(.086, .085, .086), pale=(.24, .238, .236), tile=1.9, wide=6.5, bump=1.2, bump_wide=.9, shine=5.5, gloss=26.0, patch=.6, wear=.6, env=.5, env_dir=LAKE),
    '铁': dict(shader='solid', tex='纹_砌石', body=(.034, .034, .036), pale=(.11, .11, .11), tile=.8, wide=5.0, bump=.8, bump_wide=.2, shine=1.2, gloss=30.0),
    '蜡': dict(shader='solid', tex='纹_蜡', body=(.66, .62, .55), pale=(.80, .77, .70), tile=1.0, wide=4.0, bump=.5, bump_wide=.2, shine=.5, gloss=40.0, soft=.5, self=(.62, .50, .34)),
    '针': dict(shader='solid', gain=1.0, tex='纹_针', body=(.78, .775, .79), pale=(.13, .13, .15), tile=4.2, wide=11.0, bump=.5, bump_wide=.35, shine=.0, gloss=20.0, even=.25),
}
MATS['崖剖'] = dict(MATS['崖'], cuttable=1.0, cut_deep=20.0)          # 走在台阶上时挡在镜头和人当中的那面，剖开
GATE = dict(cuttable=1.0, cut_deep=20.0, cut_back=3.0, gate=1.0)          # 平台上那座拱门和门里的楼梯：镜头从它里头穿过去，也剖开，等它出了画面再放回来
for _m, _o in (('门崖', '崖近'), ('门岸', '岸'), ('门石', '石'), ('门地', '地'), ('门铁', '铁'), ('门蜡', '蜡')): MATS[_m] = dict(MATS[_o], **GATE)
WHAT = [('岸_门边石', '门岸'), ('崖_门边', '门崖'), ('路_门石', '门石'), ('路_门地', '门地'), ('路_门铁', '门铁'), ('路_门洞', '门崖'), ('路_门蜡', '门蜡'), ('崖_左上', '崖剖'), ('崖_右前', '崖近'), ('崖_远', '崖远'), ('崖_右后', '崖右远'), ('崖_左凹', '崖远'), ('崖_左后', '崖中'), ('崖_右缺', '崖中'), ('崖_右', '崖中'), ('崖', '崖'), ('岸_石格', '岸近'), ('岸', '岸'), ('路_地', '地'), ('路_缝', '崖'), ('路_石', '石'), ('路_柱', '石'), ('路_铁', '铁'), ('路_蜡', '蜡'), ('路_洞', '崖'), ('针', '针')]
MAT = lambda n: next(m for q, m in WHAT if n.startswith(q))
ALBEDO = {'崖': (.05,) * 3, '岸': (.05,) * 3, '路': (.12, .12, .118), '路_缝': (.04,) * 3, '路_蜡': (.6, .57, .5), '路_门蜡': (.6, .57, .5), '路_铁': (.03,) * 3, '路_门铁': (.03,) * 3, '路_洞': (.06,) * 3, '路_门洞': (.06,) * 3}
ROUGH = {'崖_左下': (.95, 3.0, .13, 71), '崖_左下_斜': (.7, 3.4, .11, 82), '崖_左上': (1.0, 3.4, .13, 72), '崖_托': (.9, 4.0, .09, 73), '崖_门边': (.7, 1.6, .13, 74), '崖_右前': (.62, 2.4, .13, 75), '崖_左后': (1.6, 4.0, .22, 76), '崖_右': (1.7, 4.0, .22, 77), '岸_石格': (1.1, 1.0, .10, 78), '岸_坡': (.8, 2.2, .16, 81), '岸_石块': (.8, 1.0, .10, 79), '岸_门边石': (.7, 1.0, .08, 80)}          # 石头面上凿的脊和沟：隔几米一道、竖着拉长几倍、多深、第几号
# 冷光一组一组算，配的时候再定各亮几成：[(在哪, 多亮, 多大, 照多远)…]
GLOWS = {
    '针': [((0, 0, z), w, 1.2, 130) for z, w in ((4, 80), (10, 160), (17, 250), (25, 320), (34, 350), (44, 350))],          # 白针自己亮，照着四面的崖
    '顶': [((10, 52, 110), 12000.0, 13.0, 420)],          # 洞顶偏里头漏下来的一片，断口的平顶、栏杆的上沿靠它
    '雾': [((-6, 205, 34), 14000.0, 12.0, 460)],          # 湖那头的亮雾，从背后勾边
    '近': [((-15.0, -47.0, 41.0), 46, 1.5, 36), ((-33.0, -30.0, 44.0), 26, 2.0, 34)],          # 右前那块石头、路上头各补一点
    '前': [((-85, -150, 105), 12000.0, 18.0, 460)],          # 镜头左后上方很弱的一片：朝着镜头的石头面不能全黑
}
HOW = {'崖_左下': dict(针=.36, 顶=.10, 雾=.45, 近=.4, 前=.55), '崖_左上': dict(针=.28, 顶=.32, 雾=.35, 近=.25, 前=.4), '崖_门边': dict(针=.55, 顶=.5, 雾=.4, 近=.4, 前=.5), '崖_右前': dict(针=.7, 顶=.45, 雾=.4, 近=.75, 前=.6), '崖_远': dict(针=2.0, 顶=1.6, 雾=0, 前=.6), '崖_右': dict(针=.45, 顶=.28, 雾=.45, 前=.3), '崖_左后': dict(针=.9, 顶=.6, 雾=.6, 前=.6), '岸_断柱': dict(针=1.0, 顶=.7, 雾=.8, 前=.6), '岸_坡': dict(针=.5, 顶=.35, 雾=.6, 前=.3), '岸': dict(针=.6, 顶=.4, 雾=.8, 前=.3), '路_门石': dict(火=2.6, 针=1.0, 顶=1.0, 雾=.8, 前=.35), '路_门地': dict(火=1.7, 针=1.0, 顶=1.0, 雾=.8, 前=.35), '路_门洞': dict(火=1.0, 针=.6, 顶=.6, 雾=.5, 前=.2), '路_地': dict(火=1.9, 针=.8, 顶=.8, 雾=.6, 近=.8, 前=.25), '路_石': dict(火=1.5, 针=.9, 顶=.9, 雾=.7, 近=.9, 前=.3), '': dict(针=1.0, 顶=1.0, 雾=.8, 近=1.0, 前=.35)}          # 每一坨各吃几成；火：身边的烛火再多吃几成


def sky(d):
    """洞顶那片天：上头暗蓝灰，湖那头亮一点。"""
    return COLD * (.012 + .10 * max(d[2], 0) ** 2 + .16 * np.exp((d @ unit(A(.05, 1, .16)) - 1) / .12)) if d[2] > -.2 else A(0, 0, 0)


# ---------- 看得见哪些、切多细 ----------
def eyes():
    """[(镜头在哪, 朝哪看, 挡路的崖从哪个面起剖掉)]：图上那个、滑到人身后的几个、跟着人走的一路。"""
    s = np.r_[np.arange(follow.FROM, follow.HOLD + 1, 2.5), follow.HOLD + 1]; E, L = follow.shot(s); foot = p.at(s); out = [(p.CAM, p.ROT[:, 2], None)]
    for q in (.2, .4, .6, .8): out.append((p.CAM * (1 - q) + E[0] * q, unit(p.ROT[:, 2] * (1 - q) + L[0] * q), None))
    for e, v, f in zip(E, L, foot): d = unit(A(*v[:2], 0)); out.append((e, v, (f + d * 5.0, d)))
    return out
SHUT = ('崖_左上', '崖_门边', '岸_门边石', '路_门')          # 镜头经过时会剖开的
def _hit(g, O, D):
    """每条线先碰到哪个面、多远。碰到背面的接着往后走：游戏里不画背面。"""
    t = np.zeros(len(D)); i = np.full(len(D), -1); on_ = np.arange(len(D))
    for _ in range(4):
        h = _G[g].run((O[on_] + D[on_] * t[on_, None]).astype(np.float32), D[on_], output=1); ok = h['primID'] >= 0; t[on_[~ok]] = 1e9; on_ = on_[ok]; f = h['primID'][ok].astype(np.int64) + _G[g + '0'][h['geomID'][ok]]; t[on_] += h['tfar'][ok]; back = (_G['N'][f] * D[on_]).sum(1) > 0; i[on_[~back]] = f[~back]; on_ = on_[back]; t[on_] += .004
        if not len(on_): break
    t[on_] = 1e9; return t, i
def _look(j):
    """第 j 个镜头里一个像素一条线打出去，打中哪些面、多远。"""
    e, v, cut_ = _G['eyes'][j]; w = 1500 if j == 0 else 1000; x, y = np.meshgrid(np.linspace(-1.02, 1.02, w), np.linspace(1.02, -1.02, w * 4 // 7)); r = unit(np.cross(v, A(0, 0, 1))) if j else p.ROT[:, 0]; up = np.cross(r, v); u = unit(v + (x[..., None] * r + y[..., None] * up * p.H / p.W) * p.W / 2 / p.F).reshape(-1, 3); O = np.repeat(e[None], len(u), 0).astype(np.float32); D = u.astype(np.float32); t, i = _hit('bare' if cut_ else 'full', O, D)
    if cut_: t0 = np.maximum((cut_[0] - e) @ cut_[1] / np.maximum(u @ cut_[1], 1e-3), 0); q, f = _hit('shut', O + (D * t0[:, None]).astype(np.float32), D); q = q + t0; near = q < t; i[near] = f[near]; t = np.minimum(t, q)
    ok = i >= 0; o = np.argsort(t[ok]); f, k_ = np.unique(i[ok][o], return_index=True); return f, t[ok][o][k_]
_G = {}
def seen(P):
    """每个面：看得见它的时候镜头离得最近几米，一路都看不见的给 9000。"""
    import multiprocessing as mp
    names = list(P); st = np.r_[0, np.cumsum([len(P[n][1]) for n in names])]; far = np.full(st[-1], 9e3); _G['eyes'] = eyes(); _G['N'] = np.vstack([np.cross(P[n][0][P[n][1][:, 1]] - P[n][0][P[n][1][:, 0]], P[n][0][P[n][1][:, 2]] - P[n][0][P[n][1][:, 0]]) for n in names]).astype(np.float32)
    for g, L in (('full', names), ('bare', [n for n in names if not n.startswith(SHUT)]), ('shut', [n for n in names if n.startswith(SHUT)])): _G[g] = l.scene([P[n][:2] for n in L])[0]; _G[g + '0'] = np.array([st[names.index(n)] for n in L])
    with mp.get_context('fork').Pool(4) as pool:
        for f, t in pool.imap_unordered(_look, range(len(_G['eyes']))): far[f] = np.minimum(far[f], t)
    return {n: far[a:b] for n, a, b in zip(names, st, st[1:])}
def cut(raw, fires):
    """扔掉一路都看不见的面（留着挡光），看得见的切细：离镜头近、离烛火近的切得细，石头面再凿出高低。"""
    from scipy.spatial import cKDTree
    t = time.time(); T = cKDTree(fires); P = {n: v[:3] for n, v in raw.items()}; hide = []
    for size in (2.2, None):          # 先整块地扔，剩下的切成两米大小再扔一遍
        see = seen(P)
        for n, (V, F, C) in P.items():
            on = l.grow(V, F, np.unique(F[see[n] < 9e3]), 1)[F].any(1) if size is None else see[n] < 9e3; on |= n == '针' or n.endswith('_背'); hide += [(V, F[~on])] if (~on).any() else []; see[n] = see[n][on]; V, F, C = (V, F[on], C) if size is None or n[0] not in '崖岸' or n.endswith('_背') else l.refine(V, F[on], C, lambda m: np.full(len(m), size), 6); P[n] = V, F, C
    print('看不见的扔了', round(time.time() - t, 1), 's', flush=True); parts = {}; lamp = lambda X, a: np.interp(T.query(X)[0], [.7, 1.6, 3.2, 6.5], a)
    for n, (V, F_, C) in P.items():
        q = see[n]
        if not len(F_): continue
        u, i = np.unique(F_, return_inverse=True); V, C, F_ = V[u], C[u], i.reshape(-1, 3)
        if n.endswith('_背'): pass
        elif n in ROUGH or n.startswith(('崖', '岸')):
            s = cKDTree(V[F_].mean(1)); d = q; near = lambda X: d[s.query(X, 3)[1]].min(1); size, long, deep, seed = ROUGH.get(n, (3, 3, 0, 0)); limit = lambda X: np.minimum(np.interp(near(X), [7, 14, 28, 50, 90, 160], [.24, .44, .85, 1.6, 3.4, 8]), lamp(X, [.14, .28, .7, 9])); V, F_, C = l.carve(V, F_, C, limit, lambda X, N: deep * (k.ridges(X, seed, size, long) + .30)) if deep else l.refine(V, F_, C, limit)
        elif n != '针': V, F_, C = l.refine(V, F_, C, lambda X: lamp(X, [.10, .18, .45, 1.5] if n == '路_地' else [.13, .24, .6, 1.8] if n in ('路_门地', '路_门洞', '路_门石') else [.17, .34, .9, 2.5]))
        parts[n] = l.corners(V, F_, C, 24 if n == '针' else 32 if n[0] in '崖岸' else 38)
    print('切好', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True); return parts, hide


# ---------- 光 ----------
def glow(P, N, S, L, quick=False):
    """一组冷光：（多亮，从哪边来 × 多亮）。"""
    e, _, m = l.shine(P, N, [(A(*q), A(1, 1, 1) * w, size, far) for q, w, size, far in L], S, 5 if quick else 12, .04, log=False); return e[:, 0].astype(np.float32), m.astype(np.float32)
def reglow(quick=False):
    parts, at, B, E, M, cold, hide, old = pickle.load(open(WARMED, 'rb')); names = list(at); P, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names]); S, _ = l.scene([parts[n][:2] for n in names if not n.endswith('蜡')] + hide); cold = {n: cold[n] if n in cold and old.get(n) == L else glow(P, N, S, L, quick) for n, L in GLOWS.items()}; under(P, N, names, parts, at, [], E.copy(), M.copy(), cold, quick); pickle.dump((parts, at, B, E, M, cold, hide, GLOWS), open(WARMED, 'wb'), 4)
def under(P, N, names, parts, at, lamps, E, M, cold, quick):
    """平台地面、底下的石头，有一片压在会剖开的崖和拱门边石头底下，照不到光，剖开以后露出来一块死黑。这些点改按那些石头不在来照。返回压住几成。"""
    pick = np.concatenate([np.arange(at[n].start, at[n].stop) for n in names if n.startswith(('路_地', '路_石', '路_缝', '崖_左下', '崖_托'))]); W, _ = l.scene([parts[n][:2] for n in names if n.startswith(SHUT)]); D = l.ball(96); w = np.zeros(len(pick)); a = np.zeros(len(pick)); O = (P[pick] + N[pick] * .03).astype(np.float32)
    for d in D: c = np.maximum(N[pick] @ d, 0); a += c; w += c * (W.run(O, np.broadcast_to(d, O.shape).astype(np.float32).copy(), dists=np.full(len(O), 3.0, np.float32), query='OCCLUDED') >= 0)
    w /= a; road = np.concatenate([np.full(at[n].stop - at[n].start, n.startswith('路_')) for n in names if n.startswith(('路_地', '路_石', '路_缝', '崖_左下', '崖_托'))]); least = np.where(road, .45 * ss(.05, .25, w), .30 * ss(.30, .60, w)); w = np.where(road, ss(.62, .90, w), .8 * ss(.90, .99, w)); i = least > 0; s = pick[i]; w, least = (x[i][:, None].astype(np.float32) for x in (w, least)); T, _ = l.scene([parts[n][:2] for n in names if not n.endswith('蜡') and not n.startswith(SHUT)])
    # 整个压在里头的，全按石头不在来照；在石头影子里的，至少留住三四成，剖开以后是一片暗影，不是一个黑窟窿
    def blend(x, v, y, u):
        g, h = (q @ LUM if q.ndim > 1 else q for q in (x[s], y)); q = np.maximum(w[:, 0], np.where(h > 1e-6, np.clip((least[:, 0] * h - g) / np.maximum(h - g, 1e-6), 0, 1), 0)).astype(np.float32); x[s] = x[s] * (1 - q[:, None] if x.ndim > 1 else 1 - q) + y * (q[:, None] if x.ndim > 1 else q); v[s] = v[s] * (1 - q[:, None]) + u * q[:, None]
    e, _, m = l.shine(P[s], N[s], lamps, T, 5 if quick else 9, .02); blend(E, M, e, m)
    for n, L in GLOWS.items(): blend(cold[n][0], cold[n][1], *glow(P[s], N[s], T, L, quick))
    u = np.zeros(len(P), np.float32); u[s] = w[:, 0]; print('剖开以后才露出来的', len(s), '点', flush=True); return u
def shine(quick=False):
    from scipy.spatial import cKDTree
    t = time.time(); raw = {n: v for f in ('崖', '岸', '路', '针') for n, v in k.load(f'{p.WORK}/{f}.npz').items() if n != '路_火'}; Q = np.load(f'{p.WORK}/烛.npy'); parts, hide = cut(raw, Q[:, :3] + A(0, 0, .2)); names = [n for n in parts if n != '针']; st = np.r_[0, np.cumsum([len(parts[n][0]) for n in names])]; at = {n: slice(a, b) for n, a, b in zip(names, st, st[1:])}; P, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names])
    S, _ = l.scene([parts[n][:2] for n in names if not n.endswith('蜡')] + hide); lamps = [(A(x, y, z + .22 * s), FIRE * 2.6 * s ** 2, .11 * s, 15.0 * s) for x, y, z, s, _ in Q] + [((*(p.ARCH_MID - p.ARCH_N * 2.6), p.FLOOR + 4.6), FIRE * 6, .3, 13.0), ((*(p.ARCH_MID - p.ARCH_N * 7.0 + p.ARCH_T * 1.2), p.FLOOR + 5.6), FIRE * 9, .3, 14.0)]          # 最后两盏藏在拱门里头：门洞是亮的
    E, _, M = l.shine(P, N, lamps, S, 5 if quick else 9, .02); cold = {n: glow(P, N, S, L, quick) for n, L in GLOWS.items()}; u = under(P, N, names, parts, at, lamps, E, M, cold, quick)
    B = l.bake({**{n: parts[n] for n in names}, '崖_背': (np.vstack([v for v, _ in hide]), np.vstack([f + o for (_, f), o in zip(hide, np.r_[0, np.cumsum([len(v) for v, _ in hide])])]), np.ones(sum(len(v) for v, _ in hide)), np.tile(A(0, 0, 1), (sum(len(v) for v, _ in hide), 1)))}, [], sky, ALBEDO, 80 if quick else 200, block=('路_蜡', '路_门蜡'), lit={n: E[at[n]] for n in names})
    for n in names:
        a = u[at[n]] > .5
        if a.any() and (~a).sum() > 8: e, q, o = B[n]; V = parts[n][0]; i = cKDTree(V[~a]).query(V[a])[1]; g = np.nonzero(~a)[0][i]; o = o.copy(); e = e.copy(); o[a] = np.maximum(o[a], .8 * o[g]); e[a] = np.maximum(e[a], .8 * e[g]); B[n] = (e, q, o)
    pickle.dump((parts, at, B, E, M, cold, hide, GLOWS), open(WARMED, 'wb'), 4); print('光算好了', round(time.time() - t, 1), 's', flush=True)


# ---------- 配 ----------
def needle_light(V, N):
    """白针自己发的光：一面亮、一面暗，边上一道亮边。照图配的。"""
    a = np.degrees(np.arctan2(N[:, 1], N[:, 0])); e = np.interp(a, [-180, -165, -150, -132, -105, -80, -63, -45, -30, -20, -8, 21, 76, 131, 180], [.80, .74, .50, .49, .50, .34, .25, .27, .80, .86, .60, .30, .52, .33, .80]); return (e * (.78 + .22 * k.ss(0, 30, V[:, 2])))[:, None] * A(.97, .985, 1.0)
def mix():
    from scipy.spatial import cKDTree
    t = time.time(); parts, at, B, E, M, cold, *_ = pickle.load(open(WARMED, 'rb')); T = cKDTree(np.load(f'{p.WORK}/烛.npy')[:, :3]); items = []
    for n, (V, F, C, N) in parts.items():
        m = MAT(n); d = dict(名=n, 材=m, V=V, N=N, F=F, 深浅=C)
        if n == '针': items.append(dict(d, 光=needle_light(V, N))); continue
        s = at[n]; e, q, o = B[n]; f = l.calm(E[s] @ LUM, 5.0)[:, None]; w = next(w for x, w in HOW.items() if n.startswith(x)); f = f * w.get('火', 1.0); L, D = E[s] * f, M[s] * f
        for g, (a, v) in cold.items(): L = L + (a[s] * w.get(g, 0))[:, None] * COLD; D = D + v[s] * w.get(g, 0)
        x, v = l.mix(e, q, L, D); x = x / np.pi; stone = n[0] in '崖岸'
        if stone: a = x @ LUM; x = x * np.clip((a / .10) ** .45, .15, 1.5)[:, None]; x, v, o = l.unbury(V, x, v, o)          # 石头：亮的跳出来，缝里全黑
        d.update(光=x, 向=v, 敞=o, 湿=np.clip(1.1 - V[:, 2] / 7, .35, 1) if stone else .6 if m[-1] == '地' else .35, 块=26.0 if stone else 12.0)
        if m[-1] != '蜡': d['杂'] = l.worn(V, F, N)
        else: d['亮'] = np.exp(-T.query(V)[0] / .11)          # 烛头上透着火
        items.append(d)
    pack.save(f'{STAGE}/针尖栈道', items, about()); print('配好', round(time.time() - t, 1), 's')


THICK = ([0, 90, 96, 98, 101], [.026, .026, .046, .066, .075])          # 走到第几米，那溜薄雾多浓：照 check.py 人 量出来的差几格配的
def about():
    """材质、水、雾、火苗、镜头、路。"""
    from shore import MAP; Q = np.load(f'{p.WORK}/烛.npy')
    lake = dict(shader='lake', wave='纹_水', shore='图_岸距', puff='纹_雾', chart=(MAP[0], -MAP[1], MAP[2]), deep=(.0016, .0021, .0031), low=(.0100, .0118, .0150), high=(.0022, .0027, .0036), foam=(.040, .046, .054), veil=0.0, veil_col=(.058, .067, .081), needle=1.0, puff_mid=(0.168, 0.788), posts=[(34.6, -30.0, 1.3, 10.0), (34.0, -9.4, 1.4, 6.5), (-22.0, -96.0, 2.4, 40.0), (0, 0, 0, 0)], posts_lit=[(.16, .165, .175), (.17, .175, .185), (.050, .056, .066), (0, 0, 0)])
    haze = [(*np.round(pack.turn(A(x, y, z + .2)), 2).tolist(), round(float(.0026 * s ** 2), 4)) for x, y, z, s, _ in Q] + [(0.0, z, 0.0, -w) for z, w in ((5.0, .016), (14.0, .034), (26.0, .050), (39.0, .060))]          # 后四盏：白针周围那层光
    s = np.arange(follow.FROM - 1, follow.HOLD + 3, 2.2); v = follow.shot(s)[1]; bank = p.at(s) + unit(v * A(1, 1, 0)) * 2.0 + A(0, 0, 1.25); thick = np.interp(s - follow.FROM, *THICK)          # 人走起来的时候，路外头贴着人身后的一溜薄雾
    meta = dict(mats=MATS, void=(.0060, .0078, .0112), lake=dict(at=(0, 0, -60), size=(320, 340), mat=lake), haze=haze, haze_walk=[(*pack.turn(x).round(2).tolist(), -round(float(w), 4)) for x, w in zip(bank, thick)], flame=dict(wide=1.0, glow=.24, tall=.55, plump=1.15, core=(1.0, .975, .92), halo=(1.0, .93, .80)),
                fog=dict(low=(.0118, .0140, .0180), high=(.0225, .0262, .0338), band=(2, 40), far=(74, 54), top=.86, glow=(.0165, .0186, .0222), glow_dir=pack.turn(p.ROT @ unit(A((910 - p.W / 2) / p.F, (40 - p.H / 2) / p.F, 1))).tolist(), glow_wide=.055, haze_wide=.95, pool=(0, 4.0, 25.0, 0), pool_col=(.021, .0245, .031)), void_walk=(.036, .042, .052), water=0.0,
                fog_walk=dict(low=(.040, .047, .058), high=(.034, .040, .049), band=(4, 60), far=(20, 66), top=.80, pool=(.050, 5.0, 14.0, 0), pool_col=(.046, .054, .066)),          # 跟着人走的时候湖上起一层薄雾，人是黑的，背后得亮；崖不靠雾，靠自己亮
                mats_walk={'水': dict(veil=.92), '崖': dict(gain=3.0), '崖剖': dict(gain=3.2), '崖近': dict(gain=2.1), '崖中': dict(gain=7.0), '崖远': dict(gain=7.0), '崖右远': dict(gain=7.0, farther=0.0), '岸': dict(gain=4.0), '岸近': dict(gain=2.4), '石': dict(gain=2.0), '地': dict(gain=2.2), '针': dict(gain=1.5)},
                flames=[(*pack.turn(f[:3] - A(0, 0, .10)).tolist(), float(f[3]), float(f[4])) for f in Q], cams={'图': pack.lens(p.CAM, *p.ROT.T, p.F, (p.W, p.H))})
    meta['clouds'] = [dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t, rag=.5, scale=(.5, .35), drift=(.002, 0))) for q, z, c, t in (((2, 118, 34), (120, 70), (.040, .046, .058), .55), ((-34, 100, 30), (60, 60), (.034, .039, .050), .45), ((40, 112, 26), (70, 56), (.036, .041, .052), .45), ((0, 62, 8), (110, 22), (.022, .026, .033), .40))]
    meta['way'] = follow.table(); return meta


if __name__ == '__main__':
    os.makedirs(STAGE, exist_ok=True)
    if '只改' in sys.argv: pack.retouch(f'{STAGE}/针尖栈道', about())
    else: '只配' in sys.argv or (reglow if '补冷' in sys.argv else shine)('快' in sys.argv); mix()
