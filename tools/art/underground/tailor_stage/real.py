"""真布：把 curtain.py、gown.py 算好的一格格布打上光，存给游戏照着放。
每一格的褶子不一样，光就一格一格重新照：灯一盏盏打过去（布自己挡自己、台上的东西挡它），四周弹过来的光按朝向和多敞亮给，缝里再添一点布和布之间来回弹的。颜色不从图上来，只有布本来什么颜色。
用法：real.py            全都照，存 STAGE/裁缝戏台_真布.bin、.json
      real.py 幕右 A C   只照这几样（别的用上回照好的）；加“快”少打一半光线，加“格=0,20,60”只照这几格
      real.py 身 A C     只重照人台和袖子，布的颜色接着用上回的
      real.py 存         不照，拿上回照好的重新存一遍"""
import json, math, multiprocessing as mp, os, pickle, sys, time, numpy as np
from scipy import ndimage as ni
import plan as p, cloth, curtain, dress, gown, pattern, room, light as l, kit as k, pack
from kit import ss, unit, fbm
from light import LUM
A = p.A; OUT = f'{p.STAGE}/{room.NAME}_真布'; WIDE = 4096; BIG, FAR = 'ABCDE', 'FG'          # 五条大裙子；远处九条小的用两种裁法
QUICK = '快' in sys.argv; SOFT, AROUND = (2, 14) if QUICK else (4, 28)          # 每盏灯往几处打、四周打几根
AMBIENT = .22          # 四周弹来的光算几成：给足了褶子就平了，不给暗处就死黑


# ---------- 四周弹过来的光 ----------
def nine(n): x, y, z = n[..., 0], n[..., 1], n[..., 2]; return np.stack([1 + 0 * x, x, y, z, x * y, y * z, x * z, 3 * z * z - 1, x * x - y * y], -1)
GX, GZ = A(0, 2.3, 4.6, 6.9, 9.2), A(.4, 2.8, 5.6, 8.6, 12.2)          # 右边那幅幕跟前，一格格量四周来的光
def solid(w): return [q for q in w['P'] if not q['名'].startswith(room.MOVES + ('白幕',))]
def probes():
    """不动的东西弹过来多少光：{名: (哪儿, 每处九个数一组)}。灯直接照的不算在里头。量一回存着。"""
    at = f'{cloth.HOME}/四周.pkl'
    if os.path.exists(at) and os.path.getmtime(at) > os.path.getmtime(room.WARMED): return pickle.load(open(at, 'rb'))
    t = time.time(); w = pickle.load(open(room.WARMED, 'rb')); P = solid(w); parts = {q['名']: (q['V'], q['F'], q['C'], q['N']) for q in P}; parts.update({'背_' + q['名']: room.flip(q) for q in P if '格' in q or q['材'] == '兜'}); c = room.CHART; X, Y = np.meshgrid(c[0] + np.arange(.125, c[2], .25), c[1] + np.arange(.125, c[3], .25)); G = k.grid(np.stack([X, Y, 0 * X], -1)); parts['图_地'] = (np.stack([X, Y, 0 * X], -1).reshape(-1, 3), G.tris()[1], np.ones(X.size), np.broadcast_to(A(0, 0, 1), (X.size, 3)).copy()); al = {n: room.albedo(q['材']) for q in P for n in (q['名'], '背_' + q['名'])}; al.update({'图_地': (.52, .53, .56), '朝_': (0, 0, 0)}); D = l.ball(120); spots = {'幕': np.stack([A(x, curtain.rail(x) - .1, z) for z in GZ for x in GX]), **{'裙' + n: np.stack([A(d.axis[0], d.axis[1], z) for z in (max(d.waist - 3.4, .5), d.waist - 1.6, d.waist + .5)]) for n in BIG for d in [gown.Doll(n)]}}; lit = {n: w['L'][n][0] for n in parts if n in w['L']}
    for n, S in spots.items(): parts.update({f'朝_{n}_{i}': (np.broadcast_to(s, D.shape).copy(), np.array([[0, 1, 2]]), np.ones(len(D)), D) for i, s in enumerate(S)})
    want = [n for n in parts if n.startswith('朝_')]; B = l.bake(parts, [], lambda d: room.SKY, al, 400, {'厅_尽头_窗': A(.10, .13, .19) * room.GLASS}, room.MOVES + ('朝_',), log=False, lit=lit, only=want); fit = lambda e: np.linalg.lstsq(nine(D), e, rcond=None)[0]; o = {n: (S, np.stack([fit(B[f'朝_{n}_{i}'][0]) for i in range(len(S))])) for n, S in spots.items()}; pickle.dump(o, open(at, 'wb')); print('四周的光量好了', round(time.time() - t, 1), 's', flush=True); return o
def around(kind, V, N, W):
    """V 那儿朝 N 看过去，四周弹来多少光。"""
    S, C = W.get(kind, W['裙C']); B = nine(N); z = V[:, 2]
    if kind != '幕': i = np.clip(np.searchsorted(S[:, 2], z) - 1, 0, len(S) - 2); f = np.clip((z - S[i, 2]) / (S[i + 1, 2] - S[i, 2]), 0, 1)[:, None, None]; return np.maximum(np.einsum('ij,ijk->ik', B, C[i] * (1 - f) + C[i + 1] * f), 0)
    x = np.abs(V[:, 0]); i, j = (np.clip(np.searchsorted(g, q) - 1, 0, len(g) - 2) for g, q in ((GX, x), (GZ, z))); f, h = (np.clip((q - g[a]) / (g[a + 1] - g[a]), 0, 1)[:, None, None] for g, q, a in ((GX, x, i), (GZ, z, j))); C = C.reshape(len(GZ), len(GX), 9, 3); return np.maximum(np.einsum('ij,ijk->ik', B, (C[j, i] * (1 - f) + C[j, i + 1] * f) * (1 - h) + (C[j + 1, i] * (1 - f) + C[j + 1, i + 1] * f) * h), 0)


# ---------- 一格 ----------
_G = {}
def normals(P, side): return unit(np.cross(P[side[:, 1]] - P[side[:, 0]], P[side[:, 3]] - P[side[:, 2]]) + 1e-12)
def one(i):
    """第 i 格照成什么样：每个点，从看戏的镜头看过去的颜色。骰子每一格用同一套，放起来才不闪。"""
    g = _G; V = g['P'][i].astype(float); N = normals(V, g['side']) if 'N' not in g else g['N'][i]; F = g['F'][g['solid']]; T = g['tint']; n = len(V); S = l.scene([(V, F)] + ([(g['mate'][0][i].astype(float), g['mate'][1])] if g['mate'] else []))[0]; V, N = V[g['just']], N[g['just']]; n = len(V); r = np.random.default_rng(7); E = np.zeros((2, n, 3)); gl = np.zeros((n, 3)); v = unit(p.CAM - V); face = (N * v).sum(1); lift = g['lift']; run = lambda S, O, d, far: S.run(O.astype(np.float32), d.astype(np.float32), dists=np.asarray(far, np.float32), query='OCCLUDED') < 0
    nb = g['side']; w = np.clip((N[nb] * N[:, None]).sum(2), 0, 1) ** 6 * (nb != np.arange(n)[:, None]); w = np.concatenate([np.ones((n, 1)), w], 1); w = (w / w.sum(1, keepdims=True))[..., None]
    def even(a, k=3):          # 光线打得少会有麻点：和朝向差不多的邻居匀一匀，褶子的亮暗不糊
        for _ in range(k): a = a * w[:, 0] + (a[nb] * w[:, 1:]).sum(1)
        for _ in range(g['along']): a = .5 * a + .25 * (a[nb[:, 2]] + a[nb[:, 3]])          # 幕上的褶一道道从上通到下，顺着它匀，缝里才不会一节黑一节白
        return a
    for (at, col, size, reach, calm, cue), skin in zip(g['lamps'], g['skin']):
        d = at - V; col = np.where(g['shut'][:, None], skin, 1) * (col if cue is None else col * cue[i]); rr = np.linalg.norm(d, axis=1); u = d / rr[:, None]; c = (N * u).sum(1); s = np.nonzero((np.abs(c) > .01) & (rr < reach))[0]
        if not len(s): continue
        sg = np.sign(c[s]); O = V[s] + N[s] * (sg * lift)[:, None]; see = np.zeros(len(s))
        for _ in range(SOFT): t = at + unit(r.normal(size=(len(s), 3))) * size * .8 - O; m = np.linalg.norm(t, axis=1); t /= m[:, None]; see += np.where(run(S, O, t, m - .05), 1, g['veil']) * (1 if g['still'] is None else run(g['still'], O, t, m - .05))
        fall = (1 - (rr[s] / reach) ** 4) ** 2 / (rr[s] ** 2 + 2 * size * size + calm) * see / SOFT; e = (np.clip((np.abs(c[s]) + .10) / 1.10, 0, 1) * fall)[:, None] * col[s]; f = sg > 0; E[0, s[f]] += e[f]; E[1, s[~f]] += e[~f]; h = unit(u[s] + v[s]); hit = np.abs((h * N[s]).sum(1)) ** g['gloss'] * (np.sign(face[s]) == sg); gl[s] += (hit * fall)[:, None] * col[s]
    open_ = np.zeros((2, n)); back = ~g['shut']
    for q, sg, m in ((0, 1.0, np.arange(n)), (1, -1.0, np.nonzero(back)[0])):
        O = V[m] + N[m] * sg * lift
        for _ in range(AROUND): d = unit(unit(r.normal(size=(len(m), 3))) + N[m] * sg * 1.0001); h = S.run(O.astype(np.float32), d.astype(np.float32), output=1); open_[q, m] += np.where(h['primID'] >= 0, g['veil'] + (1 - g['veil']) * np.clip(h['tfar'] / g['near'], 0, 1), 1)
    open_ = np.stack([even(q[:, None])[:, 0] for q in open_ / AROUND]); Ea = np.stack([around(g['kind'], V, N, g['W']), around(g['kind'], V, -N, g['W'])]) * open_[..., None]; E = np.stack([even(q) for q in E]) + AMBIENT * np.where(g['shut'][:, None], g['skin'][-1], 1) * Ea; near = E.copy()
    for _ in range(g['round'][0]): near = .4 * near + .15 * near[:, nb].sum(2)
    E += g['round'][1] * T[None] * (1 - open_[..., None]) * near; k_ = np.where(back, ss(-.15, .15, face), 1)[:, None]; a, b = E[1] * (1 - k_) + E[0] * k_, (E[0] * (1 - k_) + E[1] * k_) * back[:, None]; o = (T * (a + g['through'] * b) + g['sheen'] * np.where(g['shut'][:, None], 2.5, 1) * even(gl, 1)) / np.pi
    c = np.abs(face); e = ss(.10, .42, c)[:, None] if g['along'] else ss(.04, .22, c)[:, None]; own, m = o, nb[:, :2] if g['along'] else nb          # 侧对着镜头的那一溜挤得不到一个像素宽，时隐时现的：颜色从两边正着的地方借过来，才不会描出一串点
    for _ in range(10): o = own * e + o[m].mean(1) * (1 - e)
    if g['along']:          # 两层布贴着的地方，后头那层会从前头那层里一点点冒出来：给它前头那层的颜色，冒出来也看不见
        h = S.run((V + v * .004).astype(np.float32), v.astype(np.float32), output=1); m = np.nonzero((h['geomID'] == 0) & (h['tfar'] < .06))[0]; f = F[h['primID'][m]]; own = (f == m[:, None]).any(1); m, f = m[~own], f[~own]; x, y = h['u'][m][:, None], h['v'][m][:, None]; e = (1 - ss(.03, .06, h['tfar'][m]))[:, None]; o[m] = o[m] * (1 - e) + ((1 - x - y) * o[f[:, 0]] + x * o[f[:, 1]] + y * o[f[:, 2]]) * e
    return o.astype(np.float32)
def shine(kind, P, side, F, tint, solid_, lamps, still, N=None, shut=None, lift=.03, near=1.6, gloss=9.0, sheen=.08, mate=None, along=0, through=.16, round_=(7, .6), veil=0.0, skin=1, just=None):
    """一格格照。P：(格, 点, 3)；mate：对面那幅幕 (格×点×3, 面)，也挡光。along：顺着褶匀几遍；through：背后的光透过来几成；round_：布和布之间来回弹，传多远、给几成；veil：布薄，挡住的光还漏过来几成；skin：每盏灯照人台给几成，最后一个是四周的光；just：只照这几个点（邻居也都得在里头），别的只管挡光。返回 (格, 点, 3) 的颜色。"""
    shut = np.zeros(P.shape[1], bool) if shut is None else shut; to = np.full(P.shape[1], -1); just = np.arange(len(to)) if just is None else just; to[just] = np.arange(len(just))
    _G.clear(); _G.update(mate=mate, just=just, skin=np.broadcast_to(np.asarray(skin, float), len(lamps) + 1), along=along, through=through, round=round_, veil=veil, kind=kind, P=P, side=to[side[just]], F=F, tint=tint[just], solid=solid_, lamps=lamps, still=still, W=probes(), lift=lift, near=near, gloss=gloss, sheen=sheen, shut=shut[just])
    if N is not None: _G['N'] = N
    t = time.time()
    with mp.get_context('fork').Pool(4) as pool: o = np.stack(pool.map(one, range(len(P)), 1))
    print(kind, len(P), '格', P.shape[1], '点，照完', round(time.time() - t, 1), 's', flush=True); return o


# ---------- 幕 ----------
def close_up(clip, last):
    """一段结尾几格慢慢并到 last 那个样子，下一段从那儿接着放，不会跳一下。"""
    n = len(clip); e = ss(n - 14, n - 1, np.arange(n))[:, None, None]; return clip * (1 - e) + last * e
def finer(P):
    """幕的褶一道道从上到下，一个褶才六七列，挡着后头的那条边就成了锯齿。横着添一倍，照顺滑的线补；竖着省一半，面数不变。P：(…, 行, 列, 几个数)。"""
    P = np.concatenate([P[..., :1, :, :], .25 * P[..., 1:-3:2, :, :] + .5 * P[..., 2:-2:2, :, :] + .25 * P[..., 3:-1:2, :, :], P[..., -1:, :, :]], -3); a, b, c, d = (P[..., np.clip(np.arange(P.shape[-2] - 1) + i, 0, P.shape[-2] - 1), :] for i in (-1, 0, 1, 2)); o = np.empty((*P.shape[:-2], 2 * P.shape[-2] - 1, P.shape[-1]), np.float32); o[..., ::2, :] = P; o[..., 1::2, :] = (9 * (b + c) - a - d) / 16; return o
def drape_(side):
    """一幅白幕算好的一格格。返回 (格×点×3, 放有几格, 那张布, 每一点离上头多远)。收完最后几格并回开头那个样子，放完并到收的开头。"""
    Z = np.load(f'{cloth.HOME}/幕{side}.npz'); names = [str(q) for q in Z['名']]; P = finer(Z['P']); pick = lambda c, end: np.stack([P[i] for i, q in enumerate(names) if q[0] == c and float(q[1:]) <= end]).reshape(-1, P.shape[1] * P.shape[2], 3); a, b = pick('放', 6.5), pick('收', 6.2); return np.concatenate([close_up(a, b[0]), close_up(b, a[0])]), len(a), cloth.Panel(P[0], float(Z['步'])), finer(Z['长'][..., None])[..., 0]
def drapes(side):
    """一幅白幕。返回 dict。放：松开绑带拉严；收：再兜回去。左边那幅连屋里的东西都在镜子里照，存的时候翻回来（flip）。"""
    X, na, c, y = drape_(side); n, m = c.n, c.m; f = -1 if side == '左' else 1; Y, _, o, _ = drape_('右' if f < 0 else '左'); s_ = curtain.EVERY / curtain.FPS; cue = np.r_[1 - .8 * ss(.2, 1.3, np.arange(na) * s_), .2 + .8 * ss(2.6, 4.4, np.arange(len(X) - na) * s_)]; step = curtain.WIDE / (m - 1); r, q = np.mgrid[:n, :m]; w = np.stack([q * step * 2.2, y * .17, 0 * r + 9 * (f < 0)], -1).reshape(-1, 3); g = 1 + .08 * fbm(w, 3, 3) + .05 * fbm(w * [3.1, 1, 1], 7, 2); hem = ss(0, .13, (y[-1:] - y).ravel()); T = A(.76, .715, .725) * (g * (.80 + .20 * hem))[:, None]; x = q * step; tall = y[-1:]; k_ = lambda f_, h, s_: fbm(np.stack([(x + y) * f_, 0 * x, 0 * x + h], -1).reshape(-1, 3), s_ + 40 * (f < 0), 3).reshape(n, m); rag = lambda s_: .035 + .05 * k_(1.1, 0, s_) + .035 * k_(4.5, 3, s_) + .16 * ss(.35, .9, k_(.55, 7, s_)); away = np.minimum(x - rag(21) * ss(5.5, 9.5, y), tall - y - rag(33)) + .02; s = pickle.load(open(room.WARMED, 'rb')); still = l.scene([(q_['V'] * [f, 1, 1], q_['F'][:, ::f]) for q_ in solid(s)])[0]
    return dict(name='白幕' + side, kind='幕', flip=f, P=X, side=c.side(), F=c.tris(), tint=T, clips={'放': (0, na - 1), '收': (na, len(X) - 1)}, still=still, cue=cue, away=away.ravel(), on=np.stack([x, y], -1).reshape(-1, 2), lift=.02, near=1.6, mate=((Y * A(-1, 1, 1)).astype(np.float32), o.tris()[:, ::-1]), instead=['白幕' + side], more=dict(sway=.5, hem=.05, fine=.15, late=.16 * (f < 0)))


# ---------- 裙子 ----------
DYE = dict(白=((.76, .71, .71), (.72, .67, .69)), 里=((.62, .58, .60), (.42, .39, .44)), 兜=((.78, .73, .71),) * 2, 身=((.63, .575, .56),) * 2, 肩=((.66, .61, .59),) * 2, 黑=((.035, .033, .04),) * 2, 亮=((.74, .73, .76),) * 2,
           薄=((.60, .565, .58), (.54, .50, .53)), 米=((.64, .58, .54), (.56, .50, .48)), 灰=((.25, .235, .25), (.22, .208, .225)), 暗=((.098, .093, .109),) * 2, 纱=((.046, .043, .055), (.074, .070, .090)), 紫=((.088, .081, .104), (.104, .095, .124)), 藕=((.56, .51, .60),) * 2, 旧=((.47, .435, .435), (.41, .38, .39)), 袖=((.42, .39, .405), (.37, .345, .365)))          # 每样料子：上头、下头什么颜色
RANK = (('里', '中', '外'), ('片', '瓣', '碎', '纱'), ('兜',))          # 从里到外；没写的（长布条、袖子）自己待着
def beside(F, n):
    """每个点挑四个邻居，匀光用；不够的拿自己顶。"""
    e = np.unique(np.vstack([F[:, [0, 1]], F[:, [1, 0]], F[:, [1, 2]], F[:, [2, 1]], F[:, [2, 0]], F[:, [0, 2]]]), axis=0); at = np.searchsorted(e[:, 0], np.arange(n + 1)); o = np.repeat(np.arange(n)[:, None], 4, 1); many = np.diff(at); m = np.nonzero(many > 0)[0]
    for k_ in range(4): o[m, k_] = e[at[m] + (k_ * many[m]) // 4, 1]
    return o
def _tuck(V):
    g = _G; V = V.astype(np.float32).copy()
    for over, under, deep in g['pairs']:          # 朝轴心打过去，碰到的是外头那层：说明这一点冒到它外头去了
        O = V[under]; d = np.stack([-O[:, 0], -O[:, 1], 0 * O[:, 0]], 1); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); h = l.scene([(V.astype(float), over)])[0].run(O, d, output=1); s = (h['primID'] >= 0) & (h['tfar'] < deep); V[under[s]] = O[s] + d[s] * (h['tfar'][s] + .012)[:, None]
    return V
def tuck(P, F, away, layer, names):
    """里头那层从外头那层底下冒出来的点，按回布底下一厘米。"""
    rank = np.array([next((i for i, q in enumerate(RANK) if n[-1] in q), -1) for n in names])[layer]; whole = away[F].min(1) > .01; pairs = [(F[whole & (rank[F[:, 0]] == a)], np.nonzero(rank == b)[0], .07 if a == 2 else .09) for a, b in ((1, 0), (2, 0), (2, 1))]; _G.clear(); _G['pairs'] = [q for q in pairs if len(q[0])]
    with mp.get_context('fork').Pool(4) as pool: return np.stack(pool.map(_tuck, P, 4))
def dress_(name):
    """一条大裙子连人台。起：转满第一圈；转：再一圈，可以一圈圈接着放；停：刹住，荡回原样。"""
    Z = np.load(f'{cloth.HOME}/裙{name}.npz'); d = gown.Doll(name); how = pattern.spin(name); t, a = Z['秒'], Z['角']; P = Z['P'] - d.O; F, away, layer, side = Z['面'], Z['离'].astype(float), Z['层'], Z['边']; dye = [str(q) for q in Z['色']]; sheer = Z['薄'] if '薄' in Z else 0 * away; use = np.unique(F); at = np.full(len(away), -1); at[use] = np.arange(len(use)); me = np.arange(len(use)); F = at[F]; side = at[side[use]]; side = np.where(side < 0, me[:, None], side); P, away, layer, sheer = P[:, use], away[use], layer[use], sheer[use]
    i1, i2 = (int(round(q * curtain.FPS / gown.EVERY)) for q in (how.T1, how.T2)); w = 8          # 转：最后几格并到上一圈的同一处，接得上；停：最后一秒半并回开头那个样子
    for j in range(w + 1): e = ss(0, 1, j / w); P[i2 - w + j] = (1 - e) * P[i2 - w + j] + e * P[i1 - w + j]
    P = tuck(P, F, away, layer, [str(q) for q in Z['名']]); last = P[0]; e = ss(len(P) - 16, len(P) - 1, np.arange(len(P)))[:, None, None]; P = P * (1 - e) + last * e; N = np.stack([normals(q.astype(float), side) for q in P]); n = len(use); T = np.zeros((n, 3)); down = d.waist - P[0][:, 2]
    for i, q in enumerate(dye): m = layer == i; e = ss(.3, 1.7, down[m])[:, None]; T[m] = A(*DYE[q][0]) * (1 - e) + A(*DYE[q][1]) * e
    T *= (1 + .10 * fbm(np.stack([P[0][:, 0] * 9, P[0][:, 1] * 9, P[0][:, 2] * 1.6], -1), 5, 3))[:, None]; VV, NN, FF, TT = [], [], [F], [T]; sides = [side]
    for V, f, c, much in pattern.trim(d):
        q = np.zeros_like(V); g = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); [np.add.at(q, f[:, k_], g) for k_ in range(3)]; m = len(V); VV.append(V); NN.append(unit(q + 1e-12)); FF.append(f + n); TT.append(np.broadcast_to(A(*DYE[c][0]) * much, (m, 3))); sides.append(beside(f, m) + n); n += m
    VV, NN = np.vstack(VV), np.vstack(NN); TT = [np.vstack(TT) * (A(.90, .98, 1.14) if name in FAR else 1)]; m = len(VV); on = np.vstack([Z['布上'][use], np.full((m, 2), -9.0)]); names = [str(q) for q in Z['名']]; again = np.r_[np.isin(layer, [i for i, q in enumerate(names) if '袖' in q]), np.ones(m, bool)]; hard = np.stack([gown.spun(VV, q) for q in a]).astype(np.float32); P = np.concatenate([P, hard], 1) + d.O; N = np.concatenate([N, np.stack([gown.spun(NN, q) for q in a])], 1); F = np.vstack(FF); away = np.r_[away, np.ones(m)]; sheer = np.r_[sheer, np.zeros(m)]; j = np.unique(np.round(np.r_[layer * 100 + Z['布上'][use][:, 0], np.full(m, -1.0)], 4), return_inverse=True)[1].ravel(); far = (np.bincount(j, P[0][:, 1]) / np.bincount(j))[j]; s = pickle.load(open(room.WARMED, 'rb')); still = l.scene([(q['V'], q['F']) for q in solid(s)])[0]; kind = '裙' + name
    q = dict(name=kind, kind=kind, P=P.astype(np.float32), N=N, side=np.vstack(sides), F=F, tint=np.vstack(TT), clips={'起': (0, i1), '转': (i1, i2), '停': (i2, len(P) - 1)}, still=still, away=away, sheer=sheer, far=far, shut=np.arange(n) >= n - m, again=again, lift=.010, near=.8, rig=kind, at=d.axis, on=on, instead=[kind], more=dict(hem=.03, fine=.22, late=LATE.get(name, 0)))
    if name in FAR: who = [n_ for n_, (f, _) in pattern.FAR.items() if f == name]; q.update(still=None, instead=who); q['more'].update(fine=.0, many=[small(n_) for n_ in who])
    return q
def small(n):
    """远处的一条：按图上脖子到腰多高定多大，小的荡得快一点，各自等一会儿才起。"""
    v0, waist, far = dress.SMALL[n]; q = dress.SPEC['C']; big = (waist - v0) * far / ((q['waist'] - q['trunk'][0][0]) * q['far']); return dict(rig=n, size=[big * pattern.FAR[n][1], big, big], pace=min(big ** -.5, 1.3), late=.25 + .13 * (int(n[1:]) * 5 % 11))
LATE = dict(A=.0, B=.35, C=.15, D=.5, E=.6)          # 叫转以后各等几秒才起，免得五条齐步走


# ---------- 料子上的细褶 ----------
def crease(w=512, h=1024, wide=2.6, tall=5.2, seed=6, many=210):
    """布上那种折痕，横竖都能接着铺。一道一道单独撒：长短、深浅、斜多少都不一样，有的地方密有的地方空。用一整片起伏的噪声做出来是一圈圈的，像木纹。
    当成高低起伏来做，再按光从左上来算哪面亮。"""
    g = np.random.default_rng(seed); H = np.zeros((h, w)); cw, ch = wide / w, tall / h; thick = np.abs(ni.gaussian_filter(g.normal(size=(h, w)), (90, 60), mode='wrap')); thick /= thick.max()
    for i in range(many):
        side = g.random() < .18; long = .35 + (.6 if side else 2.1) * g.random() ** 2.2; lean = g.normal(0, .13) if not side else g.choice([-1, 1]) * g.uniform(.5, 1.25); fat = g.uniform(.010, .030) * (1 + .5 * (long > 1)); deep = fat * g.uniform(.25, 1.0); bow = g.normal(0, .05) * long; at = g.random(2) * (h, w)
        if g.random() > .25 + .75 * thick[int(at[0]), int(at[1])]: continue
        r = int((long / 2 + .15) / ch); q = int((long / 2 * abs(math.sin(lean)) + 6 * fat + abs(bow) + .05) / cw); y, x = np.mgrid[-r:r + 1, -q:q + 1]; Y, X = y * ch, x * cw; t = (Y * math.cos(lean) + X * math.sin(lean)) / (long / 2); d = X * math.cos(lean) - Y * math.sin(lean) - bow * (t * t - .3); np.add.at(H, ((y + int(at[0])) % h, (x + int(at[1])) % w), deep * np.clip(1 - t * t, 0, 1) ** 1.5 * np.exp(-np.abs(d) / fat))
    H = ni.gaussian_filter(H, .7, mode='wrap'); dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * cw); dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * ch); s = -(.85 * dx + .5 * dy); s = np.tanh(s / (3.0 * s.std())); return np.clip(127.5 + 118 * (s - s.mean()), 0, 255).astype(np.uint8)


# ---------- 幕落在台面上的影子 ----------
UNDER = (0.0, -3.0, 70, 74, .15)          # 从哪儿起（X、纵深），几列几行，一格几米
def _under(i):
    g = _G; V = g['P'][i].astype(float); F = g['F'][g['solid']]; S = l.scene([(V, F), (g['mate'][0][i].astype(float), g['mate'][1])])[0]; O = g['O']; n = len(O); r = np.random.default_rng(3); e = np.zeros(n); hid = lambda d, far: S.run(O, d.astype(np.float32), dists=np.asarray(far, np.float32), query='OCCLUDED') >= 0
    for at, col, size, reach in room.bulbs()[:-1]:
        for _ in range(3): d = at + unit(r.normal(size=(n, 3))) * size - O; m = np.linalg.norm(d, axis=1); e += (col @ LUM) * d[:, 2] / m / (m * m + 2 * size * size) * ~hid(d / m[:, None], m - .05) / 3
    a = np.zeros(n)
    for _ in range(40): d = unit(unit(r.normal(size=(n, 3))) + A(0, 0, 1.0001)); h = S.run(O, d.astype(np.float32), output=1); a += np.where(h['primID'] >= 0, np.clip(h['tfar'] / 3.0, 0, 1), 1) / 40
    return e + .9 * a
def underfoot(q):
    """每一格，台面上每一小块比幕收着的时候暗几成（收着的影子图上已经有了）。灯让布挡掉的、四周让布挡掉的都算。返回 (格, 行, 列)，0 到 1。"""
    x0, y0, w, h, c = UNDER; X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * c, y0 + (np.arange(h) + .5) * c); _G.clear(); _G.update(P=q['P'], F=q['F'], mate=q['mate'], solid=(q['away'][q['F']] > 0).any(1), O=np.stack([X, Y, 0 * X + .02], -1).reshape(-1, 3).astype(np.float32)); t = time.time()
    with mp.get_context('fork').Pool(4) as pool: e = np.stack(pool.map(_under, range(len(q['P'])), 1)).reshape(-1, h, w)
    k_ = np.stack([ni.gaussian_filter(v, .8) for v in np.clip(e / e[:1], .08, 1)]); print('台面上的影子', k_.shape, '最暗', k_.min().round(2), round(time.time() - t, 1), 's', flush=True); return k_


# ---------- 存 ----------
NEAR = .03          # 离撕口这么近的三角才画软边
KNEE, WHITE = .50, .84          # 亮过 KNEE 就慢慢压，再亮也到不了 WHITE：裙子转到灯跟前褶子还在，不是一片死白
FLOOR = .036          # 褶缝、破口里头再暗也有布本来颜色的这几成：图上最暗的地方也是深灰，不是死黑
SHADE = dict(右=((0, 1), (2.4, 1), (3.4, .68), (6.6, .70), (8.2, .97), (10, 1)), 左=((0, .86), (2.6, .86), (4.0, .95), (5.8, .92), (7.6, .72), (10, .72), (12, .85)))          # 图上两幅白幕挨着黑幕的那一段压暗了：(离地几米, 剩几成)，只管台口两边
def shade(P, side): h, k_ = zip(*SHADE[side]); return 1 - (1 - np.interp(P[..., 2], h, k_)) * ss(3.6, 5.2, P[..., 0])
def soft(C): l = C.max(2); return C * (np.where(l > KNEE, KNEE + (WHITE - KNEE) * (1 - np.exp(-np.maximum(l - KNEE, 0) / (WHITE - KNEE))), l) / np.maximum(l, 1e-6))[..., None]
def store(items):
    """items：[dict(name, kind, P 格×点×3, C 格×点×3, F, away, clips, rig, instead)]。"""
    blob, at, head = [], 0, []
    def push(a):
        nonlocal at
        b = np.ascontiguousarray(a).tobytes(); r = [at, len(b)]; blob.append(b); at += len(b); return r
    fold = crease(); lines = [*push(fold), fold.shape[1], fold.shape[0]]
    for q in items:
        f_ = q.get('flip', 1); P, C, n = q['P'] * np.float32([f_, 1, 1]), q['C'], q['P'].shape[1]; mid = (P.reshape(-1, 3).min(0) + P.reshape(-1, 3).max(0)) / 2 if not q.get('rig') else np.asarray(q['at'], float); G = pack.turn(P - mid); sheer = q.get('sheer', 0 * q['away']); f = np.asarray(q['F'])[:, [0, 2, 1] if f_ > 0 else [0, 1, 2]].astype(np.uint32); u = q['away'][f]; core = f[(sheer[f].min(1) < .01) & (u.max(1) > 0)]; edge = f[(u.max(1) > 0) & ((u.min(1) < NEAR) | (sheer[f].max(1) >= .01))]; edge = edge[np.argsort(np.where(sheer[edge].max(1) < .01, -1e3, -q['far'][edge].mean(1) if 'far' in q else 0), kind='stable')];          # 薄的一溜溜从远到近画，叠起来才不花
        rows = -(-n // WIDE); H = rows * len(P); C = soft(np.hypot(C * (shade(q['P'], q['name'][-1])[..., None] if q['kind'] == '幕' else 1), FLOOR * q['tint'])); top = float(C.max()); big = np.zeros((len(P), rows * WIDE, 4), np.float16); big[:, :n, :3] = G; lit = np.zeros((len(P), rows * WIDE, 4), np.uint8); lit[:, :n, :3] = pack.u8(np.sqrt(np.clip(C / top, 0, 1)), np.random.default_rng(2)); lit[..., 3] = 255; print(q['name'], '一格', n, '点', len(P), '格', len(core), '面，软边', len(edge), '面；图', WIDE, '×', H, round((big.nbytes + lit.nbytes) / 1e6), 'MB；最亮', round(top, 3))
        head.append(dict(name=q['name'], kind=q['kind'], n=n, wide=WIDE, rows=rows, keys=len(P), clips=q['clips'], fps=q['fps'], top=top, mid=pack.turn(mid).tolist(), box=[G.reshape(-1, 3).min(0).tolist(), G.reshape(-1, 3).max(0).tolist()], pose=push(big), light=push(lit), idx=push(core), edge=push(edge), uv=push(np.stack([q['away'], sheer], 1).astype(np.float32)), on=push(q['on'].astype(np.float32)), rig=q.get('rig', ''), instead=q['instead'], **q.get('more', {})))
        if 'under' in q:          # 一格一小张，十张一排；四边各留一格，免得取到隔壁那张
            u = q['under'][..., ::f_]; m_, h_, w_ = u.shape; T = np.full((-(-m_ // 10) * h_, 10 * w_), 255, np.uint8)
            for i in range(m_): T[i // 10 * h_:(i // 10 + 1) * h_, i % 10 * w_:(i % 10 + 1) * w_] = np.round(u[i] * 255)
            head[-1]['under'] = [*push(T), T.shape[1], T.shape[0], UNDER[0] if f_ > 0 else -UNDER[0] - UNDER[2] * UNDER[4], *UNDER[1:]]
    open(OUT + '.bin', 'wb').write(b''.join(blob)); json.dump(dict(cloths=head, crease=lines), open(OUT + '.json', 'w'), ensure_ascii=False); print('存好', round(at / 1e6), 'MB', flush=True)
def lamps(kind='幕', cue=None):
    """照布的灯：在哪、什么颜色、多大、照多远、远近差得多缓（越大越匀）、每一格给几成。多亮是照着图上十块地方凑出来的。算的是右边，左边照镜子。
    cue：台面靠右那盏跟着幕走，幕一拉上就暗下去，不然拉严了下半截一片死白。"""
    w = A(1, .955, .94); her = kind != '幕'; d = gown.Doll(kind[-1]) if her else None; own = [(A(d.axis[0], d.axis[1], d.waist) + at, w * much, .3, 60.0, .3, None) for at, much in zip(SPOTS, HER[kind[-1]])] if her else [(at, w * much, size, 60.0, calm, cue if j == len(OWN) - 1 else None) for j, (at, much, size, calm) in enumerate(OWN)]; return own + [(at, np.asarray(col) * REST * (.5 if her else 1), size, reach, 0.0, None) for at, col, size, reach in room.bulbs()[2:-1]]
OWN = [(A(.3, .8, 12.6), 38, 1.0, 40.0), (A(-5.5, -2.4, 8.6), 48, .8, 60.0), (A(-5.0, -2.4, 3.2), 11, .8, 60.0), (A(.5, -1.0, .3), 7, .8, 40.0), (A(4.4, -2.5, .3), 32, .8, 11.0), (A(4.9, 1.0, .3), 50, .8, 3.0)]          # 头顶、左前上、左前下、台面偏左、台口靠右、台面靠右；每盏：在哪、多亮、多大、差得多缓
SPOTS = A((0, -1.2, 2.6), (0, 1.2, 2.6), (-2, 1.5, .6), (2, 1.5, .6), (-2.2, -2.2, 1.6), (2.2, -2.2, 1.6), (-2, -1, -2.2), (2, -1, -2.2), (-2.6, -.25, -.9), (2.6, -.25, -.9), (0, -.35, 1.5))          # 照裙子的灯，离腰那一点往右、往里、往上几米：头顶前后、两侧背后（勾边）、左前上右前上、底下左右、裙摆两侧、吊线上那颗星
HER = dict(A=(12, 8, 20, 32, 1.5, 4.5, 3, 10, 3, 15, 3), B=(12, 8, 16, 32, 1, 5, 5, 12, 4, 20, 3), C=(13, 9, 28, 28, 1.5, 3, 8, 9, 8, 10, 3), D=(12, 8, 30, 22, 3.5, 1.5, 8, 7, 16, 7, 3), E=(12, 8, 18, 22, 1.5, 3, 6, 8, 6, 8, 3), F=(6.5, 5, 9, 11, 1.5, 1.5, 2.5, 2.5, 2.5, 4, 0), G=(8, 6, 13, 12, 2, 2, 3.5, 3.5, 4, 3.5, 0))          # 每条裙子各给多亮。都是一边亮一边暗，和图上一个方向；正面给得少，胸口、弧褶才有明有暗。远处的小裙子隔着雾，不勾边
REST = .35          # 房间里背后来的那些灯算几成
SKIN = dict(A=(1.6, .6, .6, .5, .6, 1.5, .1, .08, .5, .25, .45), B=(1.2, .6, .5, .4, 9, .1, .1, .06, .4, .10, .40), C=(1.4, .6, .5, .4, 6.5, .2, .1, .06, .4, .15, .40), D=(1.25, .6, .5, .4, 3.8, .1, .1, .06, .4, .15, .40), E=(1.5, .6, .6, .4, 5, .6, .1, .08, .5, .25, .45), F=(2.2, 1, 1, .8, 4, .7, .3, .3, .7, .4, 1), G=(2.2, 1, 1, .8, 4, .7, .3, .3, .7, .4, 1))          # 同一盏灯照人台给几成：人台没有褶子，灯照得匀就是一团白石膏。只留头顶和图上那一边斜着来的，胸口、衣边才有明有暗。远处的隔着雾，匀一些


def _onto(old, C, again):
    """上回照好的布，加上这回重照的人台、袖子。布的点数没变，人台可以变。"""
    o = np.zeros((len(C), len(again), 3), np.float32); n = np.nonzero(~again)[0][-1] + 1; o[:, :n] = old['C'][:, :n]; o[:, again] = C; return o
def lit(q, few=None, old=None):
    """照好一样。few：只照这几格，别的借最近的那一格，调颜色时用。old：上回照好的，只重照人台和袖子，布的颜色接着用。"""
    P = q['P']; n = q['name'][1:]; again = q.pop('again', None); bulbs = lamps(q['kind'], None if 'cue' not in q else q.pop('cue')[slice(None) if few is None else np.array(few)]); pick = np.arange(len(P)) if few is None else np.array(few); C = shine(q['kind'], P[pick], q['side'], q['F'], q['tint'], (q['away'][q['F']] > 0).any(1), bulbs, q.pop('still'), N=q['N'][pick] if 'N' in q else None, shut=q.get('shut'), lift=q['lift'], near=q['near'], mate=(q['mate'][0][pick], q['mate'][1]) if 'mate' in q else None, just=None if old is None else np.nonzero(again)[0], **(dict(along=4, through=.30, round_=(24, .9), veil=.35) if q['kind'] == '幕' else dict(skin=np.r_[SKIN.get(n, SKIN['C']), np.full(len(bulbs) - len(SPOTS), .30), .55]))); q.pop('N', 0); q.pop('shut', 0); C = C if few is None else C[np.abs(np.arange(len(P))[:, None] - pick).argmin(1)]; q['C'] = C if old is None else _onto(old, C, again); q['fps'] = curtain.FPS / curtain.EVERY; return q


if __name__ == '__main__':
    probes(); keep = lambda n: f'{cloth.HOME}/照好_{n}.pkl'; few = next(([int(i) for i in q[2:].split(',')] for q in sys.argv if q.startswith('格=')), None); every = ('幕右', '幕左', *BIG, *FAR); want = [n for n in every if n in sys.argv] or (() if '存' in sys.argv else (*BIG, *FAR) if '身' in sys.argv else every)
    for n in want:
        q = lit(drapes(n[1]) if n[0] == '幕' else dress_(n), few, pickle.load(open(keep(n), 'rb')) if '身' in sys.argv else None)
        if n[0] == '幕' and few is None: q['under'] = underfoot(q)
        q.pop('mate', 0); pickle.dump(q, open(keep(n), 'wb'), 4)
    store([pickle.load(open(keep(n), 'rb')) for n in every if os.path.exists(keep(n))])
