"""云上风廊：白天的光，存给游戏。先跑 build.py（搭件）和 paint.py（天、石纹、细花格）。
用法：room.py [快]      全算；存到 STAGE（默认 tools/art/godot/underground/stage）/云上风廊.bin、.json
      room.py 只配      光用上回算好的，重新配材质，十来秒
      room.py 只改      只换材质、雾、镜头，一秒
光分三份：太阳（花窗挡的那部分现查一张图，影子边离花窗越远越糊；别的东西挡的算在点上），天上和四面弹来的光（弹三回，白的地方才亮得匀），蜡里透出来的。"""
import multiprocessing as mp, os, pickle, sys, time, numpy as np
import plan as p, build, paint
import kit as k, light as l, pack
from kit import ss, unit
from light import LUM
from PIL import Image
A = p.A; STAGE = paint.STAGE; WARMED = f'{p.WORK}/光.pkl'; SUN = p.SUN
E1 = unit(np.cross(A(0, 0, 1), SUN)); E2 = np.cross(SUN, E1); E1, E2 = (-E1, -E2) if E1 @ A(0, 1, 0) < 0 else (E1, E2)          # 顺着太阳看过去的横、竖
SUN_COL = A(1.0, .965, .925) * 1.20          # 正对太阳的白东西多照到多少
ALBEDO = {'墙': (.60, .60, .65), '地': (.70, .69, .72), '台': (.60, .60, .64), '蜡': (.86, .82, .77), '栏': (.58, .58, .62), '桥': (.58, .58, .62), '线': (.8, .8, .84), '图': (.7,) * 3, '': (.6,) * 3}
CHART = (-15.2, -15.6, 16.8, 53.1)          # 地面那张光图盖住哪一块：左、近边、宽、长
VEIL = .62          # 最里头那片细花格漏过来几成太阳
_G = {}


# ---------- 太阳 ----------
def _vis(j):
    P, N, S, wide, rays = (_G[x] for x in ('P', 'N', 'S', 'wide', 'rays')); a, b = j; O = (P[a:b] + N[a:b] * .02).astype(np.float32); v = np.zeros(b - a, np.float32); g = np.random.default_rng(a)
    for i in range(rays): r = wide * np.sqrt((i + g.random(b - a)) / rays); t = 2.399963 * i + g.random(b - a) * 6.283; d = unit(SUN + E1 * (r * np.cos(t))[:, None] + E2 * (r * np.sin(t))[:, None]).astype(np.float32); v += S.run(O, d, query='OCCLUDED') < 0
    return a, v / rays
def visible(P, N, S, wide=.0047, rays=12):
    """每个点晒得到几成太阳。wide：太阳半边有多宽（弧度）。"""
    _G.update(P=P, N=N, S=S, wide=wide, rays=rays); n = len(P); J = [(a, min(a + 20000, n)) for a in range(0, n, 20000)]; v = np.zeros(n, np.float32)
    with mp.get_context('fork').Pool(4) as pool:
        for a, q in pool.imap_unordered(_vis, J): v[a:a + len(q)] = q
    return v


def _row(j):
    S, V, T, alpha, box, size = (_G[x] for x in ('S', 'V', 'T', 'alpha', 'box', 'size')); a, b = np.meshgrid(box[0] + (np.arange(size[0]) + .5) / size[0] * box[2], box[1] + (np.arange(*j) + .5) / size[1] * box[3]); O = (E1 * a.reshape(-1, 1) + E2 * b.reshape(-1, 1) - SUN * 40).astype(np.float32); D = np.broadcast_to(SUN.astype(np.float32), O.shape).copy(); h = S.run(O, D, output=1); hit = h['primID'] >= 0; net = _G['R'].run(O, D, query='OCCLUDED') >= 0
    q = V.run(O, D, output=1); m = q['primID'] >= 0; t, u, v = T[q['primID'][m]], q['u'][m][:, None], q['v'][m][:, None]; uv = t[:, 0] * (1 - u - v) + t[:, 1] * u + t[:, 2] * v; H, W = alpha.shape; al = np.zeros(len(O)); al[m] = alpha[(uv[:, 1] % 1 * H).astype(int) % H, (uv[:, 0] % 1 * W).astype(int) % W]          # 细花格挡掉多少
    return j[0], ((1 - .45 * al) * (1 - NET * net) * ~hit).reshape(a.shape).astype(np.float32), np.where(hit, h['tfar'] - 40, np.nan).reshape(a.shape).astype(np.float32)
NET = .78          # 后头那层细网挡掉几成太阳（它离地远，影子边早糊开了）
def cookie(walls, veils, nets, size=(4096, 2048)):
    """顺着太阳看过去的花窗，黑的挡光、白的漏光；再存一张小的：那儿的花窗离多远。返回 json 里要写的那几样。"""
    import cv2
    t = time.time(); C = np.array([(x, y, z) for x in (CHART[0], CHART[0] + CHART[2] + 9) for y in (CHART[1], CHART[1] + CHART[3]) for z in (0, 9.5)]); a, b = C @ E1, C @ E2; box = (a.min() - 1, b.min() - 1, np.ptp(a) + 2, np.ptp(b) + 2); S, _ = l.scene(walls); F = np.concatenate([v[1] + o for v, o in zip(veils, np.r_[0, np.cumsum([len(v[0]) for v in veils])])]); X, T = np.vstack([v[0] for v in veils]), np.vstack([v[3] for v in veils]); V, _ = l.scene([(X, F)]); alpha = np.asarray(Image.open(f'{STAGE}/图_风廊_细格.png'))[..., 3] / 255.
    _G.update(S=S, V=V, R=l.scene(nets)[0], T=T[F], alpha=alpha, box=box, size=size); im, far = (np.zeros(size[::-1], np.float32) for _ in range(2))
    with mp.get_context('fork').Pool(4) as pool:
        for r, q, d in pool.imap_unordered(_row, [(r, r + 64) for r in range(0, size[1], 64)]): im[r:r + 64] = q; far[r:r + 64] = d
    im[[0, -1]] = 1; im[:, [0, -1]] = 1; Image.fromarray((im[::-1] * 255 + .5).astype(np.uint8)).save(f'{STAGE}/图_风廊_花影.png'); w = np.isfinite(far).astype(np.float32); d = np.where(w > 0, far, 0); s = (size[0] // 8, size[1] // 8); w, d = (cv2.resize(cv2.GaussianBlur(x, (0, 0), 14), s, interpolation=cv2.INTER_AREA) for x in (w, d)); d = np.where(w > .02, d / np.maximum(w, .02), np.nan)
    while np.isnan(d).any(): m = np.isnan(d).astype(np.float32); q = cv2.blur(np.nan_to_num(d), (9, 9)); c = cv2.blur(1 - m, (9, 9)); d = np.where((m > 0) & (c > 0), q / np.maximum(c, 1e-6), d)
    lo, hi = float(d.min()), float(d.max()); Image.fromarray(((d[::-1] - lo) / (hi - lo) * 255).astype(np.uint8)).save(f'{STAGE}/图_风廊_花远.png'); g1, g2 = pack.turn(E1) / box[2], -pack.turn(E2) / box[3]; print('花窗的影子', im.shape, f'漏光 {im.mean():.2f}', f'一格 {box[2] / size[0] * 100:.1f} 厘米', round(time.time() - t, 1), 's', flush=True); return dict(sun_u=[*g1.tolist(), -box[0] / box[2]], sun_v=[*g2.tolist(), 1 + box[1] / box[3]], sun_deep=[lo, hi], sun_grain=box[2] / size[0])


# ---------- 天 ----------
def heaven():
    """打光用的天：右边、头顶是云海，左边塔里头是一团蓝灰的雾。返回 方向 → 颜色。"""
    S = paint.around(paint.lin(np.asarray(Image.open(f'{STAGE}/图_风廊_天.png')).astype(np.float32) / 255), inner=True); S = S * S * 2; S = (S @ LUM)[..., None] * (1 - BLUE) * [1.0, .985, 1.03] + S * BLUE; h, w = S.shape[:2]
    def f(d): return S[min(int((.5 - np.arcsin(np.clip(d[2], -1, 1)) / np.pi) * h), h - 1), int((np.arctan2(d[0], d[1]) / (2 * np.pi) % 1) * w) % w] * SKY
    return f
DEEP = .11          # 光在蜡里走这么深（米）剩三分之一
SKY, BLUE = 1.25, .12          # 天光多亮；天的蓝照到东西上剩几成（他图上的石头是灰白的，只带一点紫）


# ---------- 光 ----------
def shine(quick=False):
    t = time.time(); parts = {n: v for n, v in build.load().items() if not n.startswith(('膜', '蜡芯'))}; veils = list(build.load('膜').values()); wall = lambda n: n.startswith('墙'); uv = {n: v[3] for n, v in parts.items()}; sun = cookie([parts[n][:2] for n in parts if wall(n) and '后' not in n], veils, [parts[n][:2] for n in parts if '墙_后' in n]); c = CHART; gx, gy = (np.arange(int(s / .10)) + .5 for s in c[2:]); X, Y = np.meshgrid(c[0] + gx * .10, c[1] + gy * .10); m = k.grid(np.stack([X, Y, 0 * X], -1)); shape = X.shape; Vg, Fg, _ = m.tris()
    parts = {n: (V, F, np.ones(len(V)), N) for n, (V, F, N, _) in parts.items()}; parts['图_地'] = (np.stack([X, Y, 0 * X], -1).reshape(-1, 3), Fg, np.ones(X.size), np.broadcast_to(A(0, 0, 1), (X.size, 3)).copy()); names = list(parts); real = [n for n in names if not n.startswith('图_')]; st = np.r_[0, np.cumsum([len(parts[n][0]) for n in names])]; at = {n: slice(a, b) for n, a, b in zip(names, st, st[1:])}; P, N = np.vstack([parts[n][0] for n in names]), np.vstack([parts[n][3] for n in names]); W = np.concatenate([np.full(len(parts[n][0]), wall(n)) for n in names]); print('点', len(P), '面', sum(len(parts[n][1]) for n in real), round(time.time() - t, 1), 's', flush=True)
    tick = lambda x: print(x, round(time.time() - t, 1), 's', flush=True); Sa, _ = l.scene([parts[n][:2] for n in real]); Sr, _ = l.scene([parts[n][:2] for n in real if not wall(n)]); own = np.zeros(len(P), np.float32); own[W] = visible(P[W], N[W], Sa) * VEIL; own[~W] = visible(P[~W], N[~W], Sr); wide = visible(P, N, Sa, .06, 16) * VEIL; c0 = np.maximum(N @ SUN, 0); S1 = (np.pi * SUN_COL * (c0 * wide)[:, None]).astype(np.float32); tick('太阳')
    soft = np.concatenate([np.full(len(parts[n][0]), n.startswith('蜡')) for n in names]); wax = [parts[n][:2] for n in real if n.startswith('蜡')]; glow = np.zeros(len(P), np.float32)
    if len(wax): Sw, sign = l.scene(wax); So, _ = l.scene([parts[n][:2] for n in real if not n.startswith('蜡')]); q = visible(P[soft], 0 * N[soft], So, .05, 8) * VEIL; d = l.thick(P[soft] - N[soft] * .006, np.broadcast_to(SUN, P[soft].shape), np.full(soft.sum(), 4.0), Sw, sign); glow[soft] = q * np.exp(-d / DEEP) * (.35 + .65 * ss(.5, -.4, N[soft] @ SUN))          # 太阳从蜡背后透过来几成
    tight = np.zeros(len(P), np.float32); body = np.concatenate([np.full(len(parts[n][0]), n.startswith(('蜡', '墙_肋', '墙_枝'))) for n in names]); tight[body] = l.tight(P[body], N[body], Sa, .30, 48); tick('透光、挤不挤')
    sky = heaven(); B = None
    for q in (24, 40, 72) if quick else (56, 96, 240): B = l.bake(parts, [], sky, ALBEDO, q, block=('图_',), log=False, lit={n: S1[at[n]] + (0 if B is None else B[n][0]) for n in names}); print('弹一回', q, round(time.time() - t, 1), 's', flush=True)
    pickle.dump((parts, uv, at, own, B, sun, shape, glow, tight), open(WARMED, 'wb'), 4)


def ground(B, own, shape):
    """地面那张光图：RGB 四面来的光（开方），A 不算花窗晒得到几成。埋在蜡和台阶底下的拿旁边的填。"""
    from scipy.ndimage import distance_transform_edt, zoom, gaussian_filter
    E, _, O = B; E = (E / np.pi).reshape(*shape, 3); bad = O.reshape(shape) < .06; i = distance_transform_edt(bad, return_distances=False, return_indices=True); E = E[tuple(i)]; o = own.reshape(shape)[tuple(i)]; E = np.dstack([gaussian_filter(E[..., q], .8) for q in range(3)]); im = np.dstack([np.sqrt(np.clip(E / pack.RANGE, 0, 1)), o]); im = np.dstack([zoom(im[..., q], 2, order=1) for q in range(4)]); Image.fromarray((np.clip(im[::-1], 0, 1) * 255 + np.random.default_rng(3).random(im.shape)).clip(0, 255).astype(np.uint8)).save(f'{STAGE}/图_风廊_地光.png'); return E


# ---------- 配 ----------
WHAT = [('线', '线'), ('栏', '栏'), ('桥_转角地', '角面'), ('桥_露台地', '面'), ('桥_圆台地', '圆面'), ('桥_圆骨', '弦骨'), ('桥', '桥'), ('墙_肋', '肋'), ('墙_枝', '枝'), ('墙_前', '花后'), ('墙_后', '花后'), ('墙', '座'), ('地', '地'), ('台_沿', '沿'), ('台_墩', '沿'), ('台', '石'), ('蜡芯', '芯'), ('蜡', '蜡'), ('', '石')]
SHEEN = (*pack.turn(unit(A(.80, -.30, .52))).tolist(), .55)          # 右边那片亮天在光滑的面上留下的一道亮
STONE = dict(shader='day', sheen=SHEEN, gloss=40.0, tex='纹_银', tile=1.6, body=(.50, .49, .515), bump=.35, tone_on=.6, wear=.6, metal=.30, coat=.25, blur=2.0, fibre=(0, 1, 0, 5.0))
MATS = {'线': dict(shader='thread'), '栏': dict(STONE, tex='纹_白石', tile=2.0, fibre=(0, 1, 0, 1.0), body=(.345, .338, .355), metal=.36, coat=.45, tone_on=.5, bump=.16, wear=1.3), '桥': dict(STONE, tex='纹_白石', tile=2.4, fibre=(0, 1, 0, 1.0), body=(.39, .382, .405), metal=.20, coat=.4, tone_on=.5, bump=.2, wear=1.2), '弦骨': dict(STONE, tex='纹_白石', tile=2.4, fibre=(0, 1, 0, 1.0), body=(.56, .55, .575), metal=.14, coat=.4, tone_on=.4, bump=.1, wear=.6), '面': dict(STONE, tex='纹_白石', tile=2.4, fibre=(0, 1, 0, 1.0), body=(.56, .555, .58), metal=.10, coat=.45, tone_on=.7, bump=.2, wear=.6), '肋': dict(STONE, body=(.42, .412, .425), metal=.32, coat=.5, blur=1.5, cookie_on=0.0, sheen=(*SHEEN[:3], .95), gloss=16.0), '枝': dict(STONE, body=(.42, .412, .425), metal=.32, coat=.5, blur=1.5, cookie_on=0.0, sheen=(*SHEEN[:3], .95), gloss=16.0), '花后': dict(STONE, body=(.305, .30, .314), metal=.22, coat=.4, blur=2.0, cookie_on=0.0, tile=2.4, sheen=(*SHEEN[:3], .55), gloss=14.0), '座': dict(STONE, cookie_on=0.0), '石': dict(STONE, tex='纹_白石', tile=2.4, fibre=(0, 1, 0, 1.0), body=(.80, .795, .82), gain=1.25, metal=.12, coat=.5, tone_on=.9, bump=.2, wear=1.1, seam=(1.9, .009, p.STEP_H, 0)),
        '沿': dict(STONE, tex='纹_白石', tile=3.2, fibre=(0, 1, 0, 1.0), body=(.50, .492, .52), metal=.10, coat=.3, tone_on=.8, bump=.25, wear=1.0),
        '蜡': dict(shader='day', sheen=(*SHEEN[:3], .42), gloss=70.0, tex='纹_蜡', tile=.9, body=(.87, .82, .765), bump=.14, tone_on=.12, gain=1.35, coat=.6, blur=1.0, wear=.3, deep_col=(1.0, .95, .90), through_col=(.62, .50, .37)), '芯': dict(STONE, body=(.05, .04, .04), metal=0.0, coat=0.0),
        '地': dict(shader='slab', tex='纹_石板', lightmap='图_风廊_地光', chart=(CHART[0], -(CHART[1] + CHART[3]), CHART[2], CHART[3]), use_mirror=True, body=(.43, .423, .443), vein_col=(.30, .30, .35), shine=1.6, sunny_gain=1.34), '膜': dict(shader='veil', tex='图_风廊_细格', order=1, fill=.94, melt=.20, puff='纹_雾', body=(.30, .31, .36), mist=(.22, .28, .39), mist_up=(.35, .41, .53), cloud=(.57, .60, .67), rise=(2, 22)), '天': dict(shader='dome', sky='图_风廊_天')}
PAVED = {'圆面': (*p.RING[:2], 1.11, 1.55, p.RING_IN), '面': (11.0 - 216, 29.0 + 336, 1.05, 1.7, 0.0), '角面': (3.7, 13.6 + 400, .95, 1.5, 0.0)}          # 台面铺的石板：绕着哪一点（放得很远就是直的）、一排多宽、一块多长、从离那一点几米起
MATS.update({n: dict(MATS['面'], paving=(x, -y, w, l), paving_from=f) for n, (x, y, w, l, f) in PAVED.items()})
BEHIND = ([0, 12, 19, 27, 34], [.42, .50, .84, 1.0, 1.0])          # 花窗后头有多亮：(沿墙第几米, 几成)。近处那几间后头是塔里的暗，往里才透出天
FOG = dict(low=(.70, .71, .775), high=(.455, .485, .57), band=(0, 36), far=(14, 60), top=.62)
PUNCH = {'肋': (.45, .34), '枝': (.45, .34), '花后': (.35, .40), '座': (.3, .30), '石': (.4, .34), '沿': (.5, .45), '栏': (.75, .36), '桥': (.75, .34), '弦骨': (.4, .36), '面': (.3, .38), '角面': (.3, .38), '圆面': (.3, .38), '蜡': (.45, .25)}          # 光的反差再拉大几成、以多亮为准
def about(sun, fires):
    C, E, L, _ = p.path(.5); cam = pack.lens(p.CAM, A(1, 0, 0), -p.UP3, p.FWD, p.F, (p.W, p.H))
    return dict(mats=MATS, flames=[[*pack.turn(f[:3]).round(3).tolist(), round(float(f[3]), 3)] for f in fires], flame=dict(wide=1.0, glow=.10, tall=.3), void=(.6, .66, .78), all=dict(sun, sun_dir=pack.turn(SUN).tolist(), sun_col=SUN_COL.tolist(), cookie='图_风廊_花影', cookie_far='图_风廊_花远', around='图_风廊_四周', sun_soft=.0036), fog=FOG, water=0.0, mirror=dict(mats=['地'], scale=.5, skip=['墙_后', '墙_拱', '桥_圆', '桥_花', '桥_撑', '桥_小墩', '台_', '栏_圆台', '栏_露台', '栏_小墩', '线_网', '线_长', '蜡芯']), cams={'图': dict(hero=False, **cam, shift=(0, 0))}, way=dict(step=.5, foot=pack.turn(C).round(4).tolist(), eye=pack.turn(E).round(4).tolist(), look=pack.turn(L).round(5).tolist(), lens=p.F / p.W, shift=(0, 0), cut=[0.0] * len(C), mirror=(36, 44)), sun=sun)
def dome(r=300.0): a, e = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(-np.pi / 2, np.pi / 2, 25), indexing='ij'); V, F, _ = k.grid(np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1) * r).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return V, F if (f * V[F[:, 0]]).sum() > 0 else F[:, ::-1]


def waxed(V, F, e, o, j):
    """蜡：四面来的光在里头化开；指头和指头当中的缝暗下去、偏一点暖。"""
    c = l.soften(V, F, e, 2); v = ss(.12, .80, l.soften(V, F, j, 1)[:, 0]); return c * (1 - A(.42, .46, .485) * v[:, None]), o * (1 - .85 * v)
def warm(V, fires):
    """离火苗近的蜡让火照暖。"""
    from scipy.spatial import cKDTree
    if not len(fires): return 0.0
    d, i = cKDTree(fires[:, :3]).query(V); return np.sqrt(np.clip(.55 * np.exp(-np.maximum(d - .03, 0) / (.22 * fires[i, 3] / .26)), 0, 1)) * (d < 1.4)


def mix():
    fires = np.vstack([np.load(f'{build.BOX}/{f}') for f in sorted(os.listdir(build.BOX)) if f.startswith('火_')] or [np.zeros((0, 4))]); t = time.time(); parts, uv, at, own, B, sun, shape, glow, tight = pickle.load(open(WARMED, 'rb')); g = ground(B['图_地'], own[at['图_地']], shape); print('地上四面来的光', np.percentile(g @ LUM, [5, 50, 95]).round(2)); items = []; mean = {}
    for n, (V, F, _, N) in parts.items():
        if n.startswith('图_'): continue
        e, q, o = B[n]; m = next(m for w, m in WHAT if n.startswith(w)); e = e / np.pi; j = tight[at[n]]; X = hot = 0.0
        if n.startswith(('桥', '栏')): e, q, o = l.unbury(V, np.c_[e, own[at[n]]], q, o, keep=.6); own[at[n]] = e[:, 3]; e = e[:, :3]          # 埋在柱里、梁里的点是黑的，拿旁边露着的填
        if n.startswith('蜡'): e, o = waxed(V, F, e, o, j); X = np.sqrt(np.clip(l.soften(V, F, glow[at[n]], 2)[:, 0], 0, 1)); hot = warm(V, fires)
        elif j.any(): e, o = e * (1 - .72 * ss(.10, .75, j))[:, None], o * (1 - .8 * ss(.10, .75, j))          # 柱和柱当中的缝压暗，一根根才分得开
        if m in PUNCH: y = e @ LUM; q0, mid = PUNCH[m]; e = e * (np.clip(y / mid, .05, 1.5 if m == '蜡' else 2.2) ** q0)[:, None]          # 明暗再拉开一点
        if n.startswith('蜡烛'): X = np.maximum(X, .62 * np.exp(-uv[n][:, 0] / .16) * (uv[n][:, 0] < 9)); hot = np.maximum(hot, .30 * np.exp(-uv[n][:, 0] / .10))          # 烛口那一圈薄，光透得出来
        mean.setdefault(m, []).append(np.median(e @ LUM)); items.append(dict(名=n, 材=m, V=V, N=N, F=F, 光=e, 向=q, 敞=o, 湿=own[at[n]], 亮=X, 暖=hot, 杂=l.worn(V, F, N), 纹=uv[n], 块=22.0))
    for n, (V, F, N, T) in build.load('膜').items(): s = np.interp(T[:, 0] * 7, BEHIND[0], BEHIND[1]); items.append(dict(名=n, 材='膜', V=V, N=N, F=F, 纹=T, 光=np.repeat(s[:, None], 3, 1), 块=99.0))
    for n, (V, F, N, T) in build.load('蜡芯').items(): items.append(dict(名=n, 材='芯', V=V, N=N, F=F, 光=np.full((len(V), 3), .4), 块=99.0))
    V, F = dome(); items.append(dict(名='天', 材='天', V=V, N=-unit(V), F=F, 块=9999.0)); print({m: round(float(np.mean(v)), 2) for m, v in mean.items()}); pack.save(f'{STAGE}/云上风廊', items, about(sun, fires), size=22.0); print('配好', round(time.time() - t, 1), 's')


if __name__ == '__main__':
    if '只改' in sys.argv: import json; pack.retouch(f'{STAGE}/云上风廊', about(json.load(open(f'{STAGE}/云上风廊.json'))['sun'], np.vstack([np.load(f'{build.BOX}/{f}') for f in sorted(os.listdir(build.BOX)) if f.startswith('火_')])))
    else: '只配' in sys.argv or shine('快' in sys.argv); mix()
