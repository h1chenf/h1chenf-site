"""裁缝戏台：打光、配材质、把能动的件挂好，存给游戏。先跑 tower.py dress.py drape.py hall.py props.py box.py（搭件）和 paint.py（细纹）。
用法：room.py [快]      全算；存到 STAGE/裁缝戏台.bin、.json 和两张图
      room.py 只配      光用上回算好的，重新配材质，十几秒
      room.py 只裙      只重搭了裙子或弦轮：别的光不用重算
      room.py 只改      只换材质、雾、镜头，一秒
光先算好存在点上：灯一盏盏照（软影子），再弹三回。布的颜色和细褶从用户那张图来：图上的颜色除掉照在上面的光，剩下的就是布自己的，所以停在图上那个镜头时和图一样，拉幕、转身的时候光又是真的。
会转的裙子、弦轮不能把光存死：量那一处四面八方来的光，拟合成 9 个数一组，由着色器按这会儿的朝向现算。"""
import math, os, pickle, sys, time, numpy as np, cv2
from scipy import ndimage as ni
import plan as p, scene, drape, box, onto, hall, tower
import kit as k, light as l, pack
from kit import ss, unit
from light import LUM
from PIL import Image
A = p.A; STAGE = p.STAGE; NAME = '裁缝戏台'; WARMED = f'{p.WORK}/光.pkl'
# 灯：在哪、多大、照多远、颜色、多亮。都藏在画面外头或者台沿底下
WHITE, COOL, NIGHT = A(1.0, .985, 1.0), A(.86, .93, 1.08), A(.74, .87, 1.13)
LAMPS = {
    '台顶': ([(0, 3.6, 13.5)], 1.6, 60, WHITE, 90), '台前': ([(0, -10, 8)], 1.4, 60, WHITE, 140), '台面映上来': ([(-2.2, 4.6, .7), (2.2, 4.6, .7)], 1.2, 30, WHITE, 9.0),
    '脚灯': ([(x, -2.95, .07) for x in (-6, -4, -2, 0, 2, 4, 6)], .30, 26, A(1.0, .96, .96), 6.0), '左侧': ([(-7.2, 10.5, 8.5)], 1.2, 40, COOL, 40), '右侧': ([(7.2, 10.5, 8.5)], 1.2, 40, COOL, 46),
    '厅顶': ([(0, 20, 25)], 3.5, 80, NIGHT, 300), '厅底': ([(0, 40, 3)], 3.0, 60, NIGHT, 150), '窗前': ([(0, 44.6, 7), (0, 44.6, 14), (0, 44.6, 20), (-7.95, 44.6, 14), (7.95, 44.6, 14)], 2.2, 80, NIGHT, 40),
    '台口': ([(-6.0, -9.5, 5.0), (6.0, -9.5, 5.0)], 1.5, 30, COOL, 10)}
WICK = p.A(-6.28, -4.12, .20); FIRE = (1.0, .62, .30)          # 小油灯的火苗
BODY = {'黑木': (.030, .029, .032), '银': (.19, .16, .14), '暗': (.006,) * 3, '过道': (.006, .006, .0075), '门卡': (.02, .02, .024), '铁': (.014, .0142, .017), '石': (.20, .205, .225), '窗': (.3,) * 3, '外': (.3,) * 3, '铅': (.05, .05, .056), '远木': (.10, .10, .11), '盒木': (.035, .034, .037), '盒皮': (.13, .128, .135), '盒银': (.34, .333, .345), '轮': (.30, .295, .305), '蜡': (.80, .77, .73), '台木': (.0065, .0062, .0070), '桌木': (.050, .044, .040), '铜': (.34, .22, .10), '灯罩': (.3,) * 3, '线团': (.55, .53, .50), '裁片': (.34, .33, .325), '线头': (.7, .68, .64), '旧布': (.10, .102, .115), '黑布': (.030, .030, .034)}
CLOTH = {'白': (.70, .68, .69), '后': (.17, .17, .19), '黑': (.045, .045, .050), '兜': (.045, .045, .050), '裙': (.72, .70, .69)}
albedo = lambda m: BODY[m] if m in BODY else CLOTH[m[0]]
MOVES = ('裙', '轮', '件_灯罩')          # 会转的：不挡别人的光，自己的光另算
CHART = (-13.0, -2.645, 26.0, 50.0)          # 台面那张光图盖住哪一块：左、近边、宽、长
FOG = dict(low=(.050, .060, .078), high=(.030, .037, .050), band=(0, 24), far=(24, 34), top=.92, haze_far=2.3, haze_wide=5.1)          # haze_far：两边那溜薄雾散得多开，小一点黑塔才还是黑的


# ---------- 光 ----------
def bulbs(): return [(at, col * w, size, reach) for at_, size, reach, col, w in LAMPS.values() for at in at_ for col in [col]] + [(WICK, A(*FIRE) * 1.6, .05, 9)]
def flip(q): return q['V'] - q['N'] * .006, q['F'][:, ::-1], q['C'], -q['N']          # 布的背面：另当一张，挪开半厘米
def own(P, spots):
    """裙子、轮子自己挡自己。{名: 点上挤不挤}。轮子当中那片是镂空的，不算挡。"""
    o = {}
    for n in spots:
        g = [q for q in P if q['架'] == n]; S, _ = l.scene([(q['V'], q['F']) for q in g if q['名'] != '轮_0']); V, N = np.vstack([q['V'] for q in g]), np.vstack([q['N'] for q in g]); T = l.tight(V, N, S, .55 if n[0] == '裙' else .3, 72); a = 0
        for q in g: o[q['名']] = T[a:a + len(q['V'])]; a += len(q['V'])
    return o
def swap():
    """裙子不挡别人的光：只改了裙子的话，别的都用上回算好的。"""
    w = pickle.load(open(WARMED, 'rb')); P = scene.parts(); w.update(P=P, R=scene.rigs()); w['tight'].update(own(P, w['spots'])); pickle.dump(w, open(WARMED, 'wb'), 4)
def shine(quick=False):
    t = time.time(); tick = lambda x: print(x, round(time.time() - t, 1), 's', flush=True); P = scene.parts(); R = scene.rigs(); parts = {q['名']: (q['V'], q['F'], q['C'], q['N']) for q in P}; soft = [q for q in P if '格' in q or q['材'] == '兜']; parts.update({'背_' + q['名']: flip(q) for q in soft})
    X, Y = np.meshgrid(CHART[0] + np.arange(.125, CHART[2], .25), CHART[1] + np.arange(.125, CHART[3], .25)); G = k.grid(np.stack([X, Y, 0 * X], -1)); _, Fg, _ = G.tris(); parts['图_地'] = (np.stack([X, Y, 0 * X], -1).reshape(-1, 3), Fg, np.ones(X.size), np.broadcast_to(A(0, 0, 1), (X.size, 3)).copy()); D = l.ball(160); spots = {}
    for n in R:
        if not n.startswith(('裙', '轮')): continue
        V = np.vstack([q['V'] for q in P if q['架'] == n]); lo, hi = V[:, 2].min(), V[:, 2].max(); c = V[:, :2].mean(0) if n[0] == '轮' else R[n][0][:2]; spots[n] = [max(lo + (hi - lo) * h, .3) for h in (.12, .5, .92)]
        for i, z in enumerate(spots[n]):
            for j, o in enumerate((box.WS * .5, -box.WS * .5) if n == '轮' and i == 1 else ((0, 0, 0),)): parts[f'朝_{n}_{i}_{j}'] = (np.broadcast_to(A(*c, z) + o, D.shape).copy(), np.array([[0, 1, 2]]), np.ones(len(D)), D)          # 轮心让轮毂包着，量两边的
    out = MOVES + ('朝_',); al = {n: albedo(q['材']) for q in P for n in (q['名'], '背_' + q['名'])}; al.update({'图_地': (.52, .53, .56), '朝_': (0, 0, 0)}); glow = {'厅_尽头_窗': A(.10, .13, .19) * GLASS}; solid = [n for n in parts if not n.startswith(out)]; want = [n for n in parts if not n.startswith(MOVES)]
    def lit(parts, want, base=None, turns=((40, 72, 160) if quick else (72, 120, 300))):
        """want 里的几件照到多少光（台面自己映上来的那份不照台面）：{名: (光, 从哪边来 × 有多集中, 多敞亮)}。base：别的东西已经有多亮。"""
        S, _ = l.scene([parts[n][:2] for n in parts if not n.startswith(out)]); st = np.r_[0, np.cumsum([len(parts[n][0]) for n in want])]; at = {n: slice(a, b) for n, a, b in zip(want, st, st[1:])}; flat = np.concatenate([np.full(len(parts[n][0]), n == '图_地') for n in want]); own = [n == '台面映上来' for n, v in LAMPS.items() for _ in v[0]] + [False]; E, _, M = l.shine(np.vstack([parts[n][0] for n in want]), np.vstack([parts[n][3] for n in want]), bulbs(), S, 5 if quick else 13, .02, log=False, front=lambda j, s, u, r, c, e: np.where(flat[s], 0, e) if own[j] else e); B = None; tick('灯照完')
        for n_ in turns: have = {n: E[at[n]] + (0 if B is None else B[n][0]) for n in want}; base and have.update(base); B = l.bake(parts, [], lambda d: SKY, al, n_, glow, out, log=False, lit=have, only=want); tick(f'弹一回 {n_}')
        return {n: (*l.mix(B[n][0], B[n][1], E[at[n]], M[at[n]]), B[n][2]) for n in want}
    L = lit(parts, want); late = {q['名']: dict(q, V=q['合'].reshape(-1, 3), N=drape.normals(q['合']).reshape(-1, 3)) for q in P if '合' in q}; P2 = dict(parts); [P2.update({n: (q['V'], q['F'], q['C'], q['N']), '背_' + n: flip(q)}) for n, q in late.items()]; two = [w + n for n in late for w in ('', '背_')]; L2 = lit(P2, two, {n: v[0] for n, v in L.items() if n not in two}, ((160,) if quick else (300,)))
    S, _ = l.scene([parts[n][:2] for n in solid]); hard = [q for q in P if q['材'] in ('黑木', '银', '铁', '盒木', '盒银', '台木', '桌木', '石', '铜')]; tight = {}; V, N = np.vstack([q['V'] for q in hard]), np.vstack([q['N'] for q in hard]); a = 0; T = l.tight(V, N, S, .16, 48)
    for q in hard: tight[q['名']] = T[a:a + len(q['V'])]; a += len(q['V'])
    tight.update(own(P, spots)); pickle.dump(dict(P=P, R=R, L=L, late={n: (late[n]['V'], L2[n][0], L2['背_' + n][0]) for n in late}, tight=tight, spots=spots, D=D, shape=X.shape), open(WARMED, 'wb'), 4); tick('存好')
SKY = A(.010, .012, .016); GLASS = 1.0          # 一点到处都有的底光；窗玻璃自己多亮


# ---------- 会转的：九个数一组 ----------
def nine(n): x, y, z = n[:, 0], n[:, 1], n[:, 2]; return np.stack([1 + 0 * x, x, y, z, x * y, y * z, x * z, 3 * y * y - 1, x * x - z * z], 1)          # 和 turning.gdshaderinc 里的一样，Y 朝上
def fit(w, n): B = nine(pack.turn(w['D'])); return np.concatenate([np.linalg.lstsq(B, np.mean([v[0] for k_, v in w['L'].items() if k_.startswith(f'朝_{n}_{i}_')], 0) / np.pi, rcond=None)[0] for i in range(3)]).round(5)
def around(sh, at, N, z):
    """和着色器里的 around 一样：朝 N、离地 z 米的地方照到多少。"""
    B = nine(pack.turn(N)); a, b, c = (B @ sh[i * 9:i * 9 + 9] for i in range(3)); t, u = (np.clip((z - at[i]) / (at[i + 1] - at[i]), 0, 1)[:, None] for i in (0, 1)); return np.maximum(np.where((z < at[1])[:, None], a + (b - a) * t, b + (c - b) * u), 0)


# ---------- 布的颜色：图上的除掉照在上面的光 ----------
THROUGH, HOLLOW = .25, .35
def spread(V, F, X, box):
    """点上的数 X 摊到图上：V 是点在图上的位置，box 左上右下。返回 (图, 哪儿有)。"""
    import sdfkit as sk
    h, w = round((box[3] - box[1]) * 2), round((box[2] - box[0]) * 2); Z, T, B = np.empty((h, w), np.float32), np.empty((h, w), np.int32), np.empty((h, w, 2), np.float32); F = np.asarray(F); S = np.c_[(V - box[:2]) * 2, np.zeros(len(V))]; n = np.cross(S[F[:, 1]] - S[F[:, 0]], S[F[:, 2]] - S[F[:, 0]])[:, 2]; F = np.where((n < 0)[:, None], F[:, ::-1], F)
    for G in (F, F[:, ::-1]):
        sk.raster(S, np.c_[G, G[:, 2]].astype(np.int32), Z, T, B); m = (T >= 0) & (T % 2 == 0)
        if m.sum() > 50: break
    o = np.zeros((h, w, X.shape[1]), np.float32); f = G[T[m] // 2]; b = B[m]; o[m] = X[f[:, 0]] * (1 - b[:, :1] - b[:, 1:]) + X[f[:, 1]] * b[:, :1] + X[f[:, 2]] * b[:, 1:]; return o, m
def fill(o, m): i = ni.distance_transform_edt(~m, return_distances=False, return_indices=True); return o[tuple(i)]
def trust(a): return (a >= .9) | (a >= .15) & (ni.distance_transform_edt(a < .9) > 5)          # 哪些像素的颜色信得过：实的，还有离实的远远的细线；实的边上那一圈半透明的，掺了后头的颜色
def dyes(w, light):
    """每层布一张：{层: (颜色和透明 (高, 宽, 4), 左上角, 乘多少, 平均什么颜色)}。light：{名: 点上照到多少光}。透明只有裙子用。"""
    drape.house('左'); drape.house('右'); box.skin(); own = {}; lim = {}
    for q in w['P']:
        if '布' not in q: continue
        uv, L = q['布']; b = np.r_[uv.min(0) - 5, uv.max(0) + 5]; lim[L] = np.r_[np.minimum(lim[L][:2], b[:2]), np.maximum(lim[L][2:], b[2:])] if L in lim else b
        if q.get('前') != 0 and L.startswith(q['架'] or L): own.setdefault(L, []).append(q)
    o = {}
    for L, Q in own.items():
        c, a, at = drape.layer(L); b = lim[L]; b = np.r_[np.maximum(b[:2], [at[0], -40]), np.minimum(b[2:], [at[0] + c.shape[1] / 2, at[1] + c.shape[0] / 2])]; b = np.round(b * 2) / 2; h, wd = round((b[3] - b[1]) * 2), round((b[2] - b[0]) * 2); y, x = np.mgrid[:h, :wd]; yy, xx = (np.clip(y + round((b[1] - at[1]) * 2), 0, c.shape[0] - 1), np.clip(x + round((b[0] - at[0]) * 2), 0, c.shape[1] - 1)); sure = drape._L.get(L + '信', np.zeros(a.shape, bool)); C = drape.bleed(c, a, trust(a) | sure if L[0] in '裙轮' else a >= .9)[yy, xx]; al, sure = a[yy, xx], sure[yy, xx]; E, M, near = np.zeros((h, wd, 3), np.float32), np.zeros((h, wd), bool), np.full((h, wd), 1e9)
        for q in Q: e, m = spread(q['布'][0], q['F'][:q.get('前')], np.c_[light[q['名']] * q['C'][:, None], p.seen(q['V'])[:, 2]], b); far = float(np.median(e[m][:, 3])) if m.any() else far; m &= e[..., 3] < near; E[m] = e[m][:, :3]; near[m] = e[m][:, 3]; M |= m
        E = fill(E, M); g = np.array([ni.gaussian_filter(E[..., i], 1.2) for i in range(3)]).transpose(1, 2, 0); T = 1 - (1 - 2 ** (-max(far - FOG['far'][0], 0) / FOG['far'][1])) * FOG['top']; thick = A(*FOG['low']) * (1 - T); y_ = np.maximum(g @ LUM, 1e-4); X = np.maximum(C - thick, .0006) / (np.maximum(g, .4 * y_[..., None]) * T); lum = X @ LUM; ok = M & (sure | (al > min(.8, .6 * al[M].max()))); X = X if L[0] in '轮盒' else lum[..., None] * np.clip(X / np.maximum(lum, 1e-6)[..., None], *((.80, 1.24) if L[0] == '裙' else (.72, 1.32))); mid = np.median(lum[ok]); keep = np.clip(lum, mid * .10, mid * {'裙': 8.0, '轮': 12.0}.get(L[0], 60.0)); X = X * (keep / np.maximum(lum, 1e-6))[..., None]; hi = np.percentile(X[ok].max(1), 99.7); o[L] = (np.dstack([np.clip(X / hi, 0, 1), al if L[0] in '裙轮' else 1 + 0 * al]), b[:2], hi, X[ok].mean(0)); w.setdefault('账', {})[L] = (float(np.median(y_[ok])), float(mid), float(hi))
    return o
def atlas(D, W=4096, H=2048):
    """拼成一张大图。返回 (图, {层: (左上角像素, 图上的左上角)})。"""
    im, put = np.zeros((H, W, 4), np.float32), {}; x = y = tall = 0
    for L in sorted(D, key=lambda n: -D[n][0].shape[0]):
        h, w = D[L][0].shape[:2]
        if x + w + 8 > W: x, y, tall = 0, y + tall + 8, 0
        assert y + h <= H, (L, x, y, h, w)
        im[y:y + h, x:x + w] = D[L][0]; q = im[y:y + h, x + w:x + w + 8]; q[:] = D[L][0][:, -1:][:, :1]; put[L] = (A(x, y), D[L][1]); x += w + 8; tall = max(tall, h)
    for L, (o, _) in put.items(): h, w = D[L][0].shape[:2]; x, y = int(o[0]), int(o[1]); im[y + h:y + h + 8, x:x + w] = im[y + h - 1:y + h, x:x + w]
    return im, put


# ---------- 照图投上去的 ----------
def seen(w, which, still=False):
    """which 挑出来的几件（后厅，或者两边的塔和台沿）并成一张网。still：不算会动的。返回 (点, 面, 从图上那个镜头看过去什么颜色，雾算进去了, 朝向, 有多敞亮)。"""
    V, F, C, N, O, n = [], [], [], [], [], 0
    for q in w['P']:
        if not which(q['名']) or still and q['架']: continue
        a, _, c = w['L'][q['名']]; j = ss(.15, .85, w['tight'].get(q['名'], np.zeros(len(a)))); o = A(.105, .130, .185) * pane(q['V'])[:, None] if q['材'] == '窗' else A(*albedo(q['材'])) * a / np.pi * ((1 - .72 * j) * q['C'])[:, None]; far = np.linalg.norm(q['V'] - p.CAM, axis=1); f = ((1 - 2 ** (-np.maximum(far - FOG['far'][0], 0) / FOG['far'][1])) * FOG['top'])[:, None]; V.append(q['V']); F.append(q['F'] + n); N.append(q['N']); O.append(c * (1 - .7 * j)); n += len(a); C.append(o * (1 - f) + f * (A(*FOG['low']) + (A(*FOG['high']) - A(*FOG['low'])) * ss(*FOG['band'], q['V'][:, 2])[:, None]))
    return np.vstack(V), np.vstack(F), np.vstack(C).astype(np.float32), np.vstack(N), np.concatenate(O)


# ---------- 线 ----------
def tube(C, r):
    """一根线：四面的细管子。返回 (点, 面, 朝向)。"""
    T = unit(np.gradient(C, axis=0)); a = unit(np.cross(T, A(.31, .87, .13))); b = np.cross(T, a); t = np.linspace(0, 2 * np.pi, 5); N = a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]; V = (C[:, None] + N * r).reshape(-1, 3); N = N.reshape(-1, 3); F = drape.tris(len(C), 5); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return V, F if (f * N[F[:, 0]]).sum() > 0 else F[:, ::-1], N
BRIGHT = {'裙A': .45, '裙B': .75, '裙C': .85, '裙D': .30, '裙E': .30}          # 吊线多亮：后头几件的线图上淡得快看不见，往上和墙一样亮，再暗就成了黑线
def strings():
    """每件裙子的吊线：上头钉死（跟着走 0 成），下头跟着裙子。{名: [(点, 面, 朝向, 多亮, (多粗, 跟着走几成))…]}。"""
    Z = np.load(f'{scene.BOX}/裙.npz'); o = {}
    for q in Z.files:
        if '|线' in q and not q.endswith('粗'): n = q.split('|')[0]; C, r = Z[q], float(Z[q + '|粗']); C = C if C[0, 2] < C[-1, 2] else C[::-1]; C = np.vstack([C, C[-1] + [0, 0, 26 - C[-1, 2]]]); w = np.clip((26 - C[:, 2]) / (26 - C[0, 2]), 0, 1); o.setdefault(n, []).append((*tube(C, r), np.repeat(np.maximum(BRIGHT.get(n, .10) * (.40 + .60 * np.exp(-np.abs(C[:, 2] - Z[n + '|轴'][2]) / 1.6)), .115), 5), np.stack([np.full(len(C) * 5, r), np.repeat(w, 5)], 1)))
    return o
def stars(): Z = np.load(f'{scene.BOX}/裙.npz'); return {q[:-2]: Z[q] for q in Z.files if q.endswith('|星')}


# ---------- 配 ----------
WOOD = dict(shader='solid', tex='纹_黑木', tile=2.4, wide=7.0, bump=.22, bump_wide=.25, pale=(.055, .053, .058), vein=.10, wear=.9, shine=3.2, gloss=26.0, calm=.6, quiet=30.0, fibre=(0, 1, 0, 1.0))
SILVER = dict(shader='solid', tex='纹_银', tile=1.1, wide=4.0, bump=.35, bump_wide=.3, pale=(.55, .545, .565), vein=.2, wear=1.0, shine=9.0, gloss=30.0, calm=.5, quiet=30.0)
STONE = dict(shader='solid', tex='纹_砌石', tile=2.6, wide=11.0, bump=.6, bump_wide=.4, pale=(.30, .305, .33), vein=.2, wear=.7, shine=.25, gloss=16.0, quiet=20.0)
def mats():
    b = lambda m, base, **kw: {**base, 'body': BODY[m], **kw}; return {'黑木': b('黑木', WOOD), '台木': b('台木', WOOD, fibre=(1, 0, 0, 3.0), pale=(.018, .017, .019), shine=1.6), '远木': b('远木', STONE), '盒木': b('盒木', WOOD, tile=1.2, body=(.012, .0117, .013), pale=(.03, .029, .031), shine=1.5), '桌木': b('桌木', WOOD, fibre=(1, 0, 0, 3.0), tile=1.4), '过道': b('过道', STONE), '暗': dict(b('暗', STONE), wear=0.0, shine=0.0), '铁': b('铁', SILVER, pale=(.035, .035, .040), shine=1.0, self=(.0135, .0138, .0175), mottle=.8), '银': b('银', SILVER, pale=(.40, .33, .28), shine=3.0), '盒银': b('盒银', SILVER), '铜': b('铜', SILVER, pale=(.70, .48, .24)), '铅': b('铅', STONE, wear=.2), '外': dict(shader='solid', tex='纹_雾', body=(0, 0, 0), self=(.42, .49, .70), mottle=.35, tile=7.0, bump=0.0, bump_wide=0.0, shine=0.0), '石': b('石', STONE), '窗': dict(shader='solid', tex='纹_雾', body=(.02, .022, .028), self=(.105, .130, .185), mottle=.55, tile=6.0, bump=0.0, bump_wide=0.0, shine=0.0),
                '蜡': dict(shader='solid', tex='纹_蜡', body=BODY['蜡'], pale=(.9, .87, .82), tile=1.2, wide=5.0, bump=.3, soft=.35, shine=.5, gloss=50.0, even=.6, wear=.4), '线团': b('线团', STONE, tex='纹_蜡'), '裁片': b('裁片', STONE, tex='纹_蜡', bump=.05, bump_wide=.1, wear=.2, even=.85, vein=0.0), '线头': b('线头', STONE, tex='纹_蜡'), '灯罩': dict(shader='glass'), '旧布': dict(shader='cloth', drawn=0.0, body=BODY['旧布'], through=THROUGH), '黑布': dict(shader='cloth', drawn=0.0, body=BODY['黑布'], through=THROUGH), '线': dict(shader='thread', body=(.95, .94, .97), edge_col=(.55, .55, .62), by_light=1.0, thin=.70),
                **{n: dict(shader='onto', pic=f'图_戏台_{t}', near_map=f'图_戏台_{t}深', box=onto.box(b), shot=onto.from_['shot'], deep=onto.DEEP, last=end, **{'from': onto.from_['cam']}) for n, t, b, end in (('后厅', '厅', onto.BOX, (607.0 - onto.BOX[1]) / (onto.BOX[3] - onto.BOX[1])), ('台口', '框', onto.FRAME, 1.0))},
                '地': dict(shader='marble', tex='纹_大理石', lightmap='图_戏台_地光', drawn='图_戏台_石纹', drawn_box=onto.box(onto.FLOOR), behind='图_戏台_厅', behind_box=onto.box(onto.BOX), shot=onto.from_['shot'], walls=(11.3, -hall.YE), chart=(CHART[0], -(CHART[1] + CHART[3]), CHART[2], CHART[3]), use_mirror=True, span=(13.0, 22.0), gain=1.9, shine=1.2, body=(.66, .665, .70), vein_col=(.035, .035, .05), **{'from': onto.from_['cam']})}
SWAY = {'裙A': (.050, 7.3, .3), '裙B': (.045, 6.4, 1.9), '裙C': (.045, 6.9, 3.6), '裙D': (.045, 6.1, 5.0), '裙E': (.035, 5.7, 2.6), '裙1': (.05, 6.6, 1.1), '裙2': (.05, 7.1, 2.3), '裙3': (.06, 7.7, 4.2), '裙4': (.05, 6.8, .7), '裙5': (.05, 7.4, 3.1), '裙6': (.06, 7.9, 5.4), '裙7': (.05, 7.0, 1.5), '裙8': (.03, 5.9, 2.9), '裙9': (.03, 6.2, 4.6)}          # 吊着自己晃：多少弧度、几秒一来回、从哪儿起
RISE = {'裙A': 2.0, '裙B': 2.6, '裙C': 2.6, '裙D': 1.8, '裙E': 2.8, '裙1': 3.0, '裙2': 3.0, '裙3': 1.6, '裙4': 2.8, '裙5': 2.4, '裙6': 1.2, '裙7': 2.8, '裙8': 3.2, '裙9': 3.2}          # 收线的时候往上提几米
def moves(R):
    """能动的件归哪一类、动多少，见 godot 那边的 act.gd。late：几件一起动的时候谁先谁后，0 最先。"""
    o = {}
    for n, (at, _) in R.items():
        if n[0] == '裙': o[n] = dict(kind='裙', sway=SWAY[n], speed=round(1.15 + .35 * math.sin(at[0] * 2.1), 3), rise=RISE[n], late=round(float(np.clip((at[0] + 6.5) / 13, 0, 1)), 3))
        elif n[0] == '轮': o[n] = dict(kind='轮', speed=.9)
        else: o[n] = dict(kind='门', open=1.75 if n[0] == '门' else 1.35, late=0.0 if n[0] == '门' else 1.0)
    return o
SHOW = dict(long=38.0, at=[(0, -8.0), (1.7, -5.0), (5.4, 7.4), (31.0, 7.4), (35.0, 14.8)], cue=[(6.5, '裙转', 1), (10.5, '裙升', 1), (15.0, '裙升', 0), (17.5, '裙转', 0), (18.5, '门', 1), (20.0, '轮', 1), (23.0, '幕', 1), (28.0, '幕', 0), (31.5, '轮', 0), (33.5, '门', 0)])          # 录片子的时候：第几秒走到第几米，第几秒叫哪一样动
MIST = [(3.6, 4.2, .9, .030), (4.8, 3.8, .9, .055), (6.0, 3.0, .9, .080), (7.2, 2.6, .9, .100), (8.4, 2.0, .9, .080)]          # 人走起来的时候，两边黑幕、黑塔跟前贴着台面的一溜薄雾：离中线几米、多靠里、多高、多浓。钉在台上，不跟着人
def about(w, M):
    s = np.arange(-p.WALK, p.WALK + .01, .4); foot = np.c_[s, 0 * s, 0 * s]; E = [p.eye(x) for x in s]; SHIFT = (0, (p.HORIZON - p.H / 2) / p.W)
    return dict(mats=M, rigs={n: dict(轴=a, 绕=b) for n, (a, b) in w['R'].items()}, void=(.004, .005, .007), water=0.0, haze=[[*pack.turn(A(x, y, z)).tolist(), w_] for x, y, z, w_ in ((0, 41, 2.5, -.030), (-7, 37, 2.5, -.014), (7, 37, 2.5, -.014), (0, 30, 1.5, -.010))], haze_walk=[[*pack.turn(A(t * x, y, z)).tolist(), -w_] for t in (-1, 1) for x, y, z, w_ in MIST], mirror=dict(mats=['地'], scale=.5, skip=[]), fog=FOG, moves=moves(w['R']), pulls=['白幕左', '白幕右'], show=SHOW, lit={'过道': dict(by='门', self=[.120, .140, .208])}, flames=[[*pack.turn(WICK).round(3).tolist(), .36]], flame=dict(core=(1.0, .78, .48), halo=(1.0, .60, .30), wide=1.5, glow=.16, tall=.27),
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=SHIFT)},
                way=dict(step=.4, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(np.array([e for e, _ in E])).round(4).tolist(), look=[[0, 0, -1]] * len(s), lens=p.F / p.W, shift=SHIFT, shifts=[round(q, 6) for _, q in E]))
def ground(E, shape):
    """台面那张光图（开方存）。"""
    e = np.dstack([ni.zoom(ni.gaussian_filter((E / np.pi)[:, i].reshape(shape), .8), 2, order=1) for i in range(3)]); Image.fromarray((np.clip(np.sqrt(np.clip(e[::-1] / pack.RANGE, 0, 1)), 0, 1) * 255 + np.random.default_rng(3).random(e.shape)).clip(0, 255).astype(np.uint8)).save(f'{STAGE}/图_戏台_地光.png'); return e


def mix():
    t = time.time(); w = pickle.load(open(WARMED, 'rb')); L, tight = w['L'], w['tight']; e = ground(L['图_地'][0], w['shape']); print('台面照到的光', np.percentile(e @ LUM, [5, 50, 95]).round(3)); M = mats(); sh = {n: fit(w, n) for n in w['spots']}; light, back = {}, {}
    for q in w['P']:
        n = q['名']
        if q['架'] in sh:
            if q['偏'].any(): tight[n] = 0 * tight[n]
            a = around(sh[q['架']], w['spots'][q['架']], q['N'], q['V'][:, 2]); b = around(sh[q['架']], w['spots'][q['架']], -q['N'], q['V'][:, 2]); light[n] = (a + THROUGH * b) * shade(tight[n])[:, None]
        elif '背_' + n in L: f, b = L[n][0] / np.pi, L['背_' + n][0] / np.pi; light[n] = f + THROUGH * b; back[n] = np.clip(((b + THROUGH * f) @ LUM) / np.maximum(light[n] @ LUM, 1e-5), 0, 1)
        elif '布' in q: light[n] = L[n][0] / np.pi; back[n] = np.zeros(len(q['V']))
        if n in light and '布' in q: y = light[n] @ LUM; light[n] = light[n] + np.maximum(.12 * np.median(y) - y, 0)[:, None]          # 夹缝里一点光都没照到的：除不出颜色，图上就是个黑点
    for q in w['P']:          # 停着的幕布是图上的颜色除掉光、画的时候再乘回来，光是多少都一样；网格挤得很斜的地方（束起来那一圈）抵不干净，会花成一道道细条，照不到光的地方又除不动，所以给一个数
        if '格' in q and '布' in q: n = q['名']; light[n] = np.broadcast_to(np.median(light[n], 0), light[n].shape); back[n] = np.ones(len(light[n]))
    drape.veil(onto.save(seen(w, onto.is_hall)[:3], seen(w, onto.is_frame)[:3]), onto.BOX[:2]); D = dyes(w, light); im, put = atlas(D); im[..., :3] = np.sqrt(np.clip(im[..., :3], 0, 1)); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(f'{STAGE}/图_戏台_布.png'); print('布', {n: tuple(round(x, 3) for x in v) for n, v in w['账'].items()}, round(time.time() - t, 1), 's'); items = []; mean = {}; use = {}; suit = {}; [use.setdefault(q['材'], set()).add(q['布'][1]) for q in w['P'] if '布' in q]; strong = lambda m: round(max(max(D[n][2] for n in use[m]) / 1.9, 1.0), 3)          # 点上的深浅最多存到 2，再亮的放在材质里
    for q in w['P']:
        n, m = q['名'], q['材']; o = dict(名=n, 材=m, V=q['V'], N=q['N'], F=q['F'], 深浅=q['C'], 架=q['架'], 块=99.0)
        if onto.is_hall(n):
            if q['架']: M[n] = dict(M['后厅'], home=pack.turn(w['R'][q['架']][0]).tolist()); items.append(dict(o, 材=n))
            continue
        if onto.is_frame(n): continue
        if m == '门卡': M[n] = dict(shader='grille', pic='图_戏台_框', box=onto.box(onto.FRAME), shot=onto.from_['shot'], home=pack.turn(w['R'][q['架']][0]).tolist(), **{'from': onto.from_['cam']}); items.append(dict(o, 材=n)); continue
        if '布' in q: uv, L_ = q['布']; a, b = put[L_]; o['纹'] = (a + (uv - b) * 2) / [im.shape[1], im.shape[0]]; uv2, L2 = q.get('布2', q['布']); a, b = put[L2]; o['纹2'] = (a + (uv2 - b) * 2) / [im.shape[1], im.shape[0]]; o['深浅'] = q['C'] * D[L_][2] / strong(m)
        if m[0] in '裙轮': o.update(向=np.broadcast_to(A(float(q['布'][1].endswith('纱')), 0, 0), q['V'].shape), 光=np.stack([shade(tight[n]), q['边'] ** 2, q.get('换', 0 * q['边']) ** 2], 1) * pack.RANGE, 敞=shade(tight[n]), 湿=q['实'], 亮=q['露'], 暖=.5 + q['偏'] * 2, 杂=np.full(len(q['V']), float(q['偏'].any()))); suit.setdefault(m, []).append(o); M.setdefault(m, dict(shader='dress', atlas='图_戏台_布', sh=sh[m].tolist(), sh_at=w['spots'][m], through=THROUGH, hollow=HOLLOW if m[0] == '裙' else 1.0, metal=float(m[0] == '轮'), gain=strong(m))); continue
        elif n in back:
            o.update(光=light[n], 暖=back[n]); r, c = q.get('格', (0, 0))
            if '布' in q: M.setdefault(m, dict(shader='cloth', atlas='图_戏台_布', body=np.mean([D[L_[:-1] + s][3] for s in '左右'] if L_[-1] in '左右' and L_[:-1] + '左' in D and L_[:-1] + '右' in D else [D[L_][3]], 0).round(4).tolist(), through=THROUGH, gain=strong(m), sway={'白': 1.0, '后': .8, '黑': .35}.get(m[0], 0.0)))
            if m == '盒皮': o.update(暖=1.0)
            if r: s, v = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)); s = s if '左' in n else 1 - s; o.update(湿=s.ravel(), 亮=v.ravel())
            if n in w['late']: V2, a, b = w['late'][n]; o['合'] = (V2, pleats((a + THROUGH * b) / np.pi, r, c))
        elif n in L:
            a, d, c = L[n]; j = tight.get(n, np.zeros(len(q['V']))); j = ss(.15, .85, j); o.update(光=a / np.pi * (1 - .72 * j)[:, None], 向=d, 敞=c * (1 - .7 * j), 湿=1.0 - .8 * j, 杂=l.worn(q['V'], q['F'], q['N']), 块=16.0 if m == '石' else 99.0)
            if m in ('窗', '外', '过道', '铁'): o['亮'] = dict(窗=pane, 外=misty, 过道=deep_, 铁=lambda V: np.ones(len(V)))[m](q['V'])
        o.pop('纹2', 0); items.append(o); mean.setdefault(m, []).append(float(np.median(o.get('光', np.zeros((1, 3))) @ LUM)))
    for m, Q in suit.items(): at = np.cumsum([0] + [len(o['V']) for o in Q]); items.append(dict(名=m, 材=m, 架=m, 块=99.0, F=np.vstack([o['F'] + a for o, a in zip(Q, at)]), **{k_: np.concatenate([np.asarray(o[k_], float) for o in Q]) for k_ in ('V', 'N', '深浅', '光', '敞', '湿', '亮', '暖', '杂', '纹', '纹2')}))          # 一件裙子一张网：先背面后正面
    for n, c in stars().items(): items.append(dict(名=f'星_{n}', 材=f'星_{n}', 架=n, 块=99.0, V=np.broadcast_to(c[:3], (4, 3)), N=np.broadcast_to(A(0, -1, 0), (4, 3)), F=np.array([[0, 1, 2], [0, 2, 3]]), 纹=A((-1, -1), (1, -1), (1, 1), (-1, 1)))); M[f'星_{n}'] = dict(shader='spark', size=round(float(c[3]) * .24, 3))
    for n, Q in strings().items():
        for i, (V, F, N, e, uv) in enumerate(Q): items.append(dict(名=f'线_{n}_{i}', 材=f'线_{n}', V=V, N=N, F=F, 光=np.repeat(e[:, None], 3, 1), 纹=uv, 架=n, 块=99.0))
        M[f'线_{n}'] = dict(M['线'], hang=1.0, home=pack.turn(w['R'][n][0]).tolist())
    for i, (C, r, b) in enumerate(box.ropes()): r, b = (np.repeat(np.broadcast_to(q, len(C)), 5).astype(float) for q in (r, b)); V, F, N = tube(C, r.reshape(-1, 5, 1)); items.append(dict(名=f'吊线_{i}', 材='线', V=V, N=N, F=F, 光=np.repeat(b[:, None], 3, 1), 纹=np.stack([r, np.ones(len(V))], 1), 块=99.0))
    for n, which in (('后厅', onto.is_hall), ('台口', onto.is_frame)): V, F, _, N, O = seen(w, which, still=True); items.append(dict(名=n, 材=n, V=V, N=N, F=F, 敞=O, 块=999.0))
    c = CHART; V = A((c[0], c[1], 0), (c[0] + c[2], c[1], 0), (c[0] + c[2], c[1] + c[3], 0), (c[0], c[1] + c[3], 0)); V, F, C = l.refine(V, np.array([[0, 1, 2], [0, 2, 3]]), np.ones(4), lambda q: np.full(len(q), 4.0)); items.append(dict(名='地', 材='地', V=V, N=np.broadcast_to(A(0, 0, 1), V.shape), F=F, 块=999.0)); print({m: round(float(np.mean(v)), 3) for m, v in mean.items()}); pack.save(f'{STAGE}/{NAME}', items, about(w, M), size=99.0); print('配好', round(time.time() - t, 1), 's')
def pleats(E, r, c, much=1.6):
    """拉上的幕：褶子的明暗加重一点。匀光底下算出来的褶子太平，隔远了像一块板。"""
    y = np.log(np.maximum(E @ LUM, 1e-5)).reshape(r, c); return E * np.exp((y - ni.gaussian_filter(y, (6, 7))) * (much - 1)).reshape(-1, 1)
shade = lambda j: (1 - .80 * np.clip(j, 0, 1)) ** 1.15          # 挤着的地方暗下去多少
def misty(V):
    """大窗底下那对门外头：近的暗、远的淡，脚底下都化在雾里。"""
    d, z = V[:, 1] - hall.YE, V[:, 2]; a = np.interp(d, [.5, 6, 15, 18, 29, 32, 39, 41, 44], [.10, .10, .13, .16, .32, .36, .56, .58, 1.0]); return a + (1 - a) * .85 * np.exp(-np.maximum(z - .5, 0) / .85) - .34 * a * ss(3, 12, z) * (d > 42)
def deep_(V):
    """铁花门后头的过道：越往里越亮，亮在人胸口那么高的地方。"""
    d = (tower.AT - np.c_[-np.abs(V[:, 0]), V[:, 1]]) @ tower.N; return np.clip(.05 + .95 * ss(.30, 1.35, d), 0, 1) * (.30 + .70 * np.exp(-((V[:, 2] - 1.5) / 1.15) ** 2))
def pane(V): return np.clip(.55 + .45 * ss(2, 16, V[:, 2]) - .25 * ss(20, 26, V[:, 2]), 0, 1)          # 窗玻璃从上到下多亮


if __name__ == '__main__':
    if '只改' in sys.argv: import json; w = pickle.load(open(WARMED, 'rb')); old = json.load(open(f'{STAGE}/{NAME}.json'))['mats']; M = mats(); [M.setdefault(n, v) for n, v in old.items() if n not in M]; [M[n].update({q: old[n][q] for q in ('sh', 'sh_at') if q in old[n]}) for n in M if n in old]; pack.retouch(f'{STAGE}/{NAME}', about(w, M))
    else: '只配' in sys.argv or (swap() if '只裙' in sys.argv else shine('快' in sys.argv)); mix()
