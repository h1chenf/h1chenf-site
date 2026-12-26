"""空壳静海的东西：石塔、空壳、洞顶和倒挂的石头、乱石滩、右头的崖和石拱门。
用法：build.py      存 WORK/海.npz、WORK/灯.npy（空壳里的火）、WORK/岸线.npy"""
import math, os, sys, time, numpy as np
import plan as p
import kit as k
from kit import M, block, fbm, ss, unit
from plan import A
sys.path.insert(2, os.path.join(p.HERE, '..', 'needle_ring'))
FIRES = []


# ---------- 石塔 ----------
def ogive(x, h, w, top): """尖拱里头是 1：x 离中线、h 多高、w 半宽、top 拱顶。"""; s = top * .62; return ((np.abs(x) < w) & (h > 0) & (h < s)) | ((h >= s) & (np.abs(x) < w * np.sqrt(np.clip(1 - np.clip((h - s) / (top - s), 0, 1) ** 1.6, 0, 1))))
def tower(seed, R, H, kind, rows=90, cols=64, detail=1.0):
    """一座风化的石塔，脚在原点。底下是八角的石座，八面有拱龛；往上收成一束竖棱，断得一高一低；顶上一圈挑出来的檐，再往上看样式。"""
    g = k.rng(seed); fine = np.r_[np.linspace(0, .20, int(rows * .34)), np.linspace(.20, .86, int(rows * .40))[1:], np.linspace(.86, 1, int(rows * .28))[1:]]; z = np.unique(np.round(np.r_[fine, .118, .122, .176, .180, .872, .876, .905, .909], 5)); a = np.linspace(0, 2 * np.pi, cols + 1); Z, T = np.meshgrid(z, a, indexing='ij')
    n = 8; f = (T / (2 * np.pi) * n) % 1 - .5; octa = np.cos(np.pi / n) / np.cos(f * 2 * np.pi / n)          # 八角
    prof = np.interp(Z, [0, .012, .03, .118, .121, .150, .176, .180, .24, .34, .60, .86, .873, .905, .909, .935, 1.0], [1.16, 1.12, 1.0, .97, 1.05, 1.03, .92, .74, .585, .515, .425, .355, .39, .46, .49, .46, .43])
    r = prof * R * np.where(Z < .18, octa * 1.04, 1.0)
    # 石座八面的拱龛和两边的扶壁
    x = f * 2 * np.pi / n * R; zz = Z * H; deep = ogive(x, zz - .008 * H, .17 * R, .088 * H) * (Z < .118); r -= .20 * R * deep; r += .07 * R * ((np.abs(f) > .40) & (Z < .112)); r += .05 * R * (ogive(x, zz - .004 * H, .23 * R, .100 * H) * (Z < .118) * (~deep.astype(bool)))
    # 竖棱：一根根，各断在各的高度
    m = 18; q = T / (2 * np.pi) * m + .5; i = np.floor(q).astype(int) % m; u = q % 1 - .5; up = ss(.15, .22, Z) * (Z < .872); cut = np.sort(g.uniform(.2, .88, (m, 4)), 1); lv = (Z[..., None] > cut[i]).sum(-1); amp = (1.0 + g.uniform(-.5, .9, (m, 5)))[i, lv]; r += up * R * .060 * amp * np.sqrt(np.clip(1 - (u / .46) ** 2, 0, 1)); r -= up * R * .062 * (np.abs(u) > .40)
    big = np.floor(q / 2).astype(int) % 9; cut2 = np.sort(g.uniform(.24, .92, (9, 2)), 1); lv2 = (Z[..., None] > cut2[big]).sum(-1); r += up * R * (np.array([.055, .0, -.050])[lv2])          # 两根一组，越往上越收
    for h in np.sort(g.uniform(.3, .84, 3)): r += .022 * R * (np.abs(Z - h) < .006)          # 几道箍
    # 顶
    if kind == 1: d = np.clip((Z - .935) / .065, 0, 1); r = np.where(Z > .935, R * .43 * np.sqrt(np.clip(1 - d ** 2.2, 0, 1)) * (1 + .12 * np.cos(T * 8)), r)
    elif kind == 0: d = np.clip((Z - .80) / .20, 0, 1); r = np.where(Z > .80, R * (.365 * (1 - d) ** 1.1 + .015) * (1 + .10 * np.cos(T * 8) * (1 - d)), r); r += .06 * R * (np.abs(Z - .80) < .006)
    zt = Z * H
    if kind == 2: teeth = .5 + .5 * np.sign(np.sin(T * 8 + .4)) * (g.random(cols + 1)[None] > .18); zt = np.where(Z > .935, .935 * H + (Z - .935) * H * (.25 + .75 * teeth * (.5 + .5 * k.noise1(a * 2.2, seed))[None]), zt); r = np.where(Z > .985, r * .72, r)
    e = np.stack([r * np.cos(T), r * np.sin(T), zt], -1); S = R * .5; w = fbm(e / A(S, S, S * 2.6), seed, 4); chip = np.floor(4 * (.5 + .5 * fbm(e / A(S * .45, S * .45, S * 1.5), seed + 1, 3))) / 4 - .5          # 石头一块块崩掉，边是直的
    r += detail * R * (.026 * w + .055 * chip * ss(.0, .02, Z)) - detail * R * .085 * (fbm(e / A(S * .8, S * .8, S * 2.8), seed + 2, 3) > .33); V = np.stack([r * np.cos(T), r * np.sin(T), zt], -1); V[:, -1] = V[:, 0]; g_ = k.grid(V)
    top = V[-1, :-1]; c = top.mean(0) - [0, 0, .10 * R if kind == 2 else 0]; b = len(top); g_.add(np.vstack([top, c]), np.stack([np.arange(b), (np.arange(b) + 1) % b, np.full(b, b)], 1)); return g_
def pinnacle(R, h): return k.lathe([(R, 0), (R * .9, h * .1), (R * 1.15, h * .12), (R * .75, h * .3), (R * .3, h * .75), (0, h)], 5)
def spike(seed, R, h):
    """塔脚下立着的一片尖石头。"""
    g = k.rng(seed); n = 7; u = np.linspace(0, 1, 9); a = np.arange(n + 1) * 2 * np.pi / n; rr = 1 + .35 * g.normal(0, 1, n + 1).clip(-1, 1); rr[-1] = rr[0]; w = R * (1.25 * (1 - u) ** 1.25 + .03) * (1 + .12 * g.normal(0, 1, 9)); V = np.stack([w[:, None] * rr * np.cos(a) + R * .5 * u[:, None] ** 2 * g.normal(), w[:, None] * rr * np.sin(a), np.repeat((h * u)[:, None], n + 1, 1)], -1); return k.grid(V)
def tall(seed, x, y, R, H, kind, tris, turn=0.0):
    """塔摆好：石座四角立几根小尖塔。"""
    big = tris > 3500; m = tower(seed, R, H, kind, *((104, 96) if big else (60, 48) if tris > 1000 else (30, 24)))
    if big: [m.put(pinnacle(R * .095, H * (.045 + .02 * (i % 3 == 0))), lambda V, i=i: V + [R * .845 * math.cos(i * math.pi / 4), R * .845 * math.sin(i * math.pi / 4), .164 * H]) for i in range(8)]          # 八角的石座，角在 0、45、90 度……立在两角当中就悬到座子外头去了
    V, F, C = m.tris(); V, F, _ = k.slim(V, F, tris, agg=4) if len(F) > tris else (V, F, 0); return k.move((x, y, -.4), 1.0, rz=turn)(V), F, np.ones(len(V))


# ---------- 空壳 ----------
def shell(seed, wide, face, rows=30, cols=26, fire=True):
    """一只空壳：像潮虫的背，圆滚滚的一个穹，一片压一片的拱板，后一片的边薄薄地搭在前一片身上，留一道细缝。口是圆头的小拱，边厚厚地卷进去，里头又套着两层，照得暖暖的；口里就是水面，火苗立在一小坨蜡上。
    从里头的尽头翻过口边、一直到背后是一整张皮，没有缝。wide：多宽（米）；face：口朝哪（弧度）。返回 (点, 面, 深浅, 亮, 火在哪)，脚在原点。"""
    g = k.rng(seed); w = wide / 2; f = np.linspace(-.30, np.pi + .30, cols + 1); co, si = np.cos(f), (np.sin(f) + .2955) / 1.2955; tall, long = g.uniform(1.48, 1.60), g.uniform(1.0, 1.30); peak = g.uniform(.0, .14); up = .06 / w
    def ring(a, h, x, pt, back):          # 一道拱：半宽、多高、在前后哪儿、顶多尖、往后仰多少；两头各接一截埋到地里
        y = -a * np.sign(co) * np.abs(co) ** (1 + .55 * pt); z = h * np.maximum(si, 0) ** (1 - .06 * pt); X = np.stack([x - back * (z / 1.6) ** 1.3, y, z], -1); return np.vstack([X[0] + [0, 0, -.22], X, X[-1] + [0, 0, -.22]])
    t0 = .43; few = wide * rows < 14; S = [t0 + g.uniform(.16, .24)]
    while S[-1] < 2.6: S.append(S[-1] + g.uniform(.24, .46) * (1.4 if few else 1.0) * (1 + .7 * float(ss(.9, 1.5, S[-1]))))
    S = np.array(S[:-1]); m = len(S); dark = .34 if rows >= 28 else .24 if rows >= 18 else .16; t = np.unique(np.r_[np.linspace(t0, 3.13, rows), np.ravel(S[:, None] + ([-.03, -.004, .010] if few else [-.05, -.016, -.004, .003, .012, .034]))]); bent = np.vstack([0 * f] + [.045 * fbm(np.c_[f * .9, 0 * f + 7 * i, 0 * f], seed + 40 + i, 2) for i in range(m)] + [0 * f])          # 每道缝自己歪一点
    G, lit, tone = [], [], []; hot = A(.60, 0, .24 + .08 / w); near = lambda R, r: np.exp(-np.linalg.norm((R - hot) * [1, 1, .72], axis=1) / r)
    for x, a, h, c in ((.05, .001, .02, .8), (.052, .06, .20, .8), (.07, .13, .38, .85), (.12, .185, .50, .9), (.22, .205, .535, .95), (.29, .190, .505, 1.0), (.312, .196, .515, 1.1), (.318, .225, .565, .55), (.33, .275, .655, .62), (.40, .300, .700, .9), (.50, .292, .685, 1.0), (.555, .258, .630, 1.0), (.577, .262, .640, 1.12), (.583, .285, .690, .55), (.60, .320, .760, .68), (.69, .334, .785, .95), (.80, .312, .765, 1.0), (.87, .288, .740, 1.05)): R = ring(a, h, x, .15, .10); G.append(R); lit.append(.10 + .80 * near(R, .24)); tone.append(np.full(len(R), c))          # 里头套着的两层，一层比一层小
    for x, a, h in ((.905, .280, .732), (.930, .288, .742), (.942, .310, .768), (.938, .345, .800)): R = ring(a, h, x, .15, .12); G.append(R); lit.append(.05 + .34 * near(R, .24)); tone.append(np.full(len(R), 1.08))          # 卷进去的厚边
    for T in t:
        q = int((T > S).sum()); lo, hi = np.r_[t0, S][q], np.r_[S, np.pi + .3][q]; e = min(max((T - lo) / (hi - lo), 0), 1); d = (T - S)[np.abs(T - S).argmin()]; T_ = np.clip(T + np.array([np.interp(T, np.r_[t0, S, 3.2], bent[:, i]) for i in range(len(f))]), t0, 3.135)
        r = 1 + (.022 - .010 * float(ss(1.0, 1.5, T)) if q else .0) * (1 - e) ** 1.5 * ss(-.002, .010, T - lo) + .014 * math.sin(np.pi * e) - .006 * math.exp(-((d + .006) / .009) ** 2); s = np.maximum(np.sin(T_), .012); mix = ss(t0, t0 + .5, T); c_ = np.cos(T_)
        R = ring(s ** .94 * r, tall * s ** .68 * r, np.where(c_ > 0, c_, c_ * long), .15 * (1 - mix) + peak * mix, .16 * ss(2.4, 1.2, T)); R = R * (1 + .024 * fbm(np.c_[f_(R, 1.1), np.full(len(R), T * 1.3)], seed, 2)[:, None] * mix); G.append(R); lit.append(.13 * near(R, .42))
        tone.append((.40 + .66 * ss(-.05, 1.15, R[:, 2])) * (1.17 - .40 * e ** 1.15 if q else 1.0) + (.35 + .65 * ss(-.35, .25, fbm(np.c_[f_(R, 1.3), np.full(len(R), q * 5.0)], seed + 6, 2))) * (-dark * math.exp(-((d + .003) / .006) ** 2) + .10 * math.exp(-((d - .018) / .014) ** 2) - .09 * math.exp(-(d / .10) ** 2) * (d < 0)) + .10 * fbm(np.c_[f_(R, .7), np.full(len(R), T * 15)], seed + 3, 3) + .10 * fbm(np.c_[f_(R, 1.8), np.full(len(R), T * 1.8)], seed + 4, 2))
    V1, F1, _ = k.grid(np.stack(G)).tris(); lit, tone = np.concatenate(lit), np.concatenate(tone); a = np.arange(9) * 2 * np.pi / 9; V2 = np.vstack([[.60, 0, 1.55 * up]] + [np.c_[.60 + q * np.cos(a), q * np.sin(a), 0 * a + z * up] for q, z in ((.05, 1.45), (.085, 1.0), (.17, .35), (.20, -.2))]); n = np.arange(9); F2 = np.vstack([np.c_[0 * n, 1 + n, 1 + (n + 1) % 9]] + [np.vstack([np.c_[b + n, b + 9 + n, b + 9 + (n + 1) % 9], np.c_[b + n, b + 9 + (n + 1) % 9, b + (n + 1) % 9]]) for b in (1, 10, 19)])          # 火苗底下的一小坨蜡
    V = np.vstack([V1, V2]) * w; F = np.vstack([F1, F2 + len(V1)]); lit = np.r_[lit, .08 + .55 * near(V2, .30)] * (1 if fire else .10); tone = np.r_[tone, np.full(len(V2), .9)]; c, s_ = math.cos(face), math.sin(face); X = np.c_[V[:, 0] * c - V[:, 1] * s_, V[:, 0] * s_ + V[:, 1] * c, V[:, 2]]; return X, F, tone, np.clip(lit, 0, 1), A(.60 * c * w, .60 * s_ * w, 1.4 * up * w)
def f_(R, q): return np.c_[np.arctan2(R[:, 1], R[:, 2] + .3) * q, 0 * R[:, 0]]          # 绕着拱的坐标，给花纹用
def pearl(seed, r, n=10, low=-.5):
    """没有口的小圆壳。low：底下收到哪儿（半趴在地上的 -.5，立起来看得见底的 -1.2）。"""
    a = np.linspace(low, np.pi / 2, n); m = k.lathe(np.c_[np.cos(a) * (1 + 0 * a), np.sin(a) * 1.1 + .1], n + 4, seed); V, F, C = m.tris(); V = V * (1 + .05 * fbm(V * 1.4, seed, 2))[:, None] * r; return V, F, C


# ---------- 洞顶 ----------
def roof(x, y):
    """洞顶多高：近处低，往里越来越高，两边压下来。"""
    P = np.stack([x / 40, y / 40, 0 * x], -1); return np.interp(y, [-30, 5, 40, 90, 170, 230, 300, 345, 365, 378], [17, 20, 36, 60, 82, 92, 90, 70, 26, -8]) * (1 - .30 * np.clip(np.abs(x - 12) / 190, 0, 1.25) ** 1.6) + (8 * fbm(P, 5, 3) + 2.0 * fbm(P * 4, 6, 3)) * (1 + .9 * ss(120, 260, y)) * ss(380, 340, y)
def vault():
    x = np.r_[np.linspace(-340, -190, 40)[:-1], np.linspace(-190, 230, 120), np.linspace(230, 380, 24)[1:]]; y = np.r_[np.linspace(-26, 70, 40), np.linspace(70, 377, 80)[1:]]; X, Y = np.meshgrid(x, y); Z = roof(X, Y); m = k.grid(np.stack([X, Y, Z], -1)); V, F, _ = m.tris(); V, F, _ = k.slim(V, F[:, ::-1], 14000, agg=6); return V, F, np.ones(len(V))
def drape(seed, y, mid, side):
    """一道横过洞顶的石帘：一条条竖着的褶子往下挂，下边参差不齐、收成尖。近的在画面最上头露一截，远的在雾里一层淡过一层，当中空出一个拱。mid、side：当中和两边挂到图上第几行。"""
    g = k.rng(seed); q = y / p.F; x = np.arange(-30 - .98 * y, 50 + .98 * y, q * 3.4); u = np.abs(x - .0125 * y) / q; v = np.interp(u, [0, 90, 210, 380, 640, 1100], [mid, mid + 8, mid + .42 * (side - mid), mid + .85 * (side - mid), side, side + 20]) + 26 * fbm(np.c_[x / q / 150, 0 * x, 0 * x], seed, 3); long, fat = np.zeros(len(x)), np.zeros(len(x))
    for each, L, W, thin_ in ((95, (50, 150), (26, 60), 2.7), (24, (16, 105), (7, 15), 1.7), (8, (6, 48), (3, 7), 1.25)):          # 大的一挂挂，腰细尖长；边上再带中的、小的。一阵密一阵疏
        n = int((x[-1] - x[0]) / q / each); a = g.uniform(x[0], x[-1], n); l_ = g.uniform(*L, n) * np.clip(.62 + 1.1 * fbm(np.c_[a / q / 130, 0 * a + 3, 0 * a], seed + 5, 2), .12, 1.25); w = g.uniform(*W, n) * q; e = 1 - np.abs(x[:, None] - a) / w; hit = np.where(e > 0, l_ * np.maximum(e, 0) ** thin_, 0); long = np.maximum(long, hit.max(1)); fat = np.maximum(fat, (w * np.sqrt(np.clip(1 - (1 - np.clip(e, 0, 1)) ** 2, 0, 1)) * (e > 0)).max(1))
    away = [np.exp(-((672 + x / q - t[0]) / 74) ** 2) for t in p.TOWERS if y < .98 * p.at(t[0], t[1])[1]]; v, long = (v - 175 * away[0], long * (1 - .85 * away[0])) if away else (v, long)          # 挡在大塔前头的那几层，到塔顶这儿往上收，露出塔顶
    low = 2.6 + (470 - v - long) * q; top = np.maximum(roof(x, np.full(len(x), float(y))) + 3, low + 6 * q); s = np.linspace(0, 1, 11) ** 1.6; Z = low + s[:, None] * (top - low); X = np.broadcast_to(x, Z.shape); P = np.stack([X / (q * 26), Z / (q * 340), 0 * Z], -1); P2 = np.stack([X / (q * 8), Z / (q * 210), 0 * Z], -1); keep = ss(0, .12, s)[:, None]
    Y = y + 26 * q * fbm(np.c_[x / q / 170, 0 * x + 9, 0 * x], seed + 1, 2) - keep * (fat * .9 + 13 * q * fbm(P, seed + 2, 2) + 4.5 * q * fbm(P2, seed + 3, 2)); V, F, _ = k.grid(np.stack([X, Y, Z], -1)).tris(); V, F, _ = k.slim(V, F, len(F) * 45 // 100, agg=4); return V, F, np.ones(len(V))
def hang(seed, x, y, r, tip, n=7):
    """一挂倒悬的石头：三五根并着，长短不一，越往下越细，边上毛糙。根上撑开成喇叭口，顺着洞顶化进去，不然顶上一刀平。"""
    g = k.rng(seed); m = M(); z0 = float(roof(np.array(x), np.array(y))) + 2.5
    for i in range(int(g.integers(9, 15))):
        o = g.normal(0, 1.0, 2) * r * (i > 0) * A(1.25, .7); q = r * (1 if i == 0 else g.uniform(.16, .52)); e = tip if i == 0 else z0 - (z0 - tip) * g.uniform(.40, .97) * math.exp(-.10 * (o[0] / r) ** 2); up = float(roof(np.array(x + o[0]), np.array(y + o[1]))) + 2.5; u = np.linspace(0, 1, 12) ** 1.15; w = q * (1.5 * (1 - u) ** 2.4 + .66 * (1 - u) ** .8) * (1 + .30 * g.normal(0, 1, 12).clip(-1, 1) * (u > .1)) + 1.7 * q * np.exp(-(up - e) * u / (1.1 * q)); a = np.arange(n + 1) * 2 * np.pi / n; rr = 1 + .30 * np.cos(a * 3 + g.random() * 6) + .18 * g.normal(0, 1, n + 1); rr[-1] = rr[0]; V = np.stack([x + o[0] + w[:, None] * rr * np.cos(a), y + o[1] + w[:, None] * rr * np.sin(a), np.repeat((up - (up - e) * u)[:, None], n + 1, 1)], -1); d = .75 * q * np.stack([fbm(V / (q * A(.9, .9, 2.5)), seed + i, 3), fbm(V / (q * A(.9, .9, 2.5)) + 5, seed + i, 3)], -1) * (1 - .6 * u[:, None, None]); V[..., :2] += d; V[:, -1] = V[:, 0]; m.put(k.grid(V[::-1]))
    return m


def thin(m): V, F, C = m.tris(); V, F, _ = k.slim(V, F, len(F) * 45 // 100, agg=5); return V, F, np.ones(len(V))


# ---------- 乱石滩 ----------
def shore(P):
    """水面附近的地有多高：左边一片石滩，右边一溜，塔脚下各一圈，中间一条水路空着。"""
    x, y = P[..., 0], P[..., 1]; Q = np.stack([x, y, 0 * x], -1); n = fbm(Q / 6.5, 11, 4); n2 = fbm(Q / 1.7, 12, 3); left = ss(-3.4, -8.5, x + .10 * np.maximum(y - 9, 0) + 1.6 * n); left *= ss(46, 20, y); h = -.55 + left * (.95 + .55 * n + .22 * n2) + .75 * np.exp(-((x + 6.3) / 2.0) ** 2 - ((y - 6.7) / 1.1) ** 2) + .5 * ss(-14, -30, x) + .9 * ss(17, 40, y) * ss(-9, -26, x)
    r = ss(15.0, 19.5, x - .0 * y + 1.5 * n) * ss(17.5, 21.0, y + 2.0 * n) * ss(46, 30, y); h = np.maximum(h, -.55 + r * (1.05 + .5 * n + .25 * n2)); e = ss(33.5, 38, x + 1.2 * n); h = np.maximum(h, -.55 + e * (1.2 + .5 * n + .25 * n2)); return h
def flat(P, h):
    """路两边一米多以内压平，顺着路的高低走；路跟前的石头不高过镜头看脚的那条线，走过来看得见腿。"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(p._P[::4, :2]).query(P[..., :2]); z = p._P[::4, 2][i]; back = P[..., 1] - p._P[::4, 1][i]; h = np.where((back > 0) & (back < 11), np.minimum(h, z + .06 + .085 * np.maximum(back - 1, 0) + .9 * ss(8, 11, back)), h); h = np.where(back < -.6, np.minimum(h, z + .03 - .125 * back), h); return np.where(z > -.02, h + (z - .05 - h) * ss(2.3, 1.0, d), np.minimum(h, h + (-.42 - h) * ss(2.6, 1.5, d)))
NEST = []          # 每只壳压着哪一块：x、y、多大、脚多高
BODY = []          # 每只壳自己：x、y、半宽、口朝哪
def under(q, pad=.0):
    """这一点在不在哪只壳里头（俯视）。"""
    for x, y, w, a in BODY:
        u, v = (q[0] - x) * math.cos(a) + (q[1] - y) * math.sin(a), -(q[0] - x) * math.sin(a) + (q[1] - y) * math.cos(a)
        if abs(v) < w * .96 + pad and -1.25 * w - pad < u < .92 * w + pad: return True
    return False
def ground(box, cell, tris, seed):
    """一片乱石地：高低场上叠碎块。水底下的不留。"""
    x = np.arange(box[0], box[1] + cell, cell); y = np.arange(box[2], box[3] + cell, cell); X, Y = np.meshgrid(x, y); P = np.stack([X, Y], -1); h = shore(P); import cliff as rock; a = rock.facet(X, Y, .70, .70, seed) * .46 + rock.facet(X, Y, .30, .30, seed + 1) * .20 + .05 * fbm(np.stack([X, Y, 0 * X], -1) / .5, seed + 2, 3); h = flat(P, h + a * ss(-.35, .3, h) * 1.15)
    for u, v, r, z in NEST: d = np.hypot(X - u, Y - v); h = np.where(d < r, np.minimum(h, z + .05 + 1.2 * np.maximum(d - r * .8, 0)), h)          # 壳底下、门口的石头按下去，别从壳里头戳出来
    m = k.grid(np.stack([X, Y, h], -1)); V, F, _ = m.tris(); F = F[(V[F][..., 2] > -.12).any(1)]; V, F, _ = k.slim(V, F, tris, agg=4); return V, F, np.ones(len(V))
def isles(seed=31):
    """远处一溜溜贴着水的石滩，当中留一条亮的水路。"""
    x = np.arange(-210, 250, 1.7); y = np.r_[np.arange(44, 130, 1.5), np.arange(130, 300, 3.2)]; X, Y = np.meshgrid(x, y); Q = np.stack([X, Y * 1.9, 0 * X], -1); lane = np.abs(X - .012 * Y) / (.105 * Y + 4); h = -.75 + 1.5 * (fbm(Q / 17, seed, 4) + .18) + .7 * ss(.9, 2.4, lane) - 2.2 * ss(1.15, .75, lane) + .5 * np.abs(fbm(Q / 5, seed + 1, 3))
    for u, v, t, w, _ in p.TOWERS + [q for q in p.MIDS if q[3] > 40]: c = p.at(u, v); r = w / p.F * c[1] / 2; h = np.maximum(h, -.3 + 1.5 * np.exp(-((X - c[0]) ** 2 + (Y - c[1]) ** 2) / (r * 1.45) ** 2) + .5 * fbm(Q / 3.1, seed + 3, 3) - .25)
    for u, v, r, z in NEST:          # 远处的空壳蹲在水边：脚底下的石滩压低，跟前七米让开，不然埋得只剩一条边
        if v > 40: d = np.hypot(X - u, Y - v); h = np.where(d < r + 4, np.minimum(h, z + .02 + .30 * np.maximum(d - r - .9, 0)), h); h = np.where((np.abs(X - u) < r + 1.2) & (Y < v) & (Y > v - 7), np.minimum(h, -.25), h)
    m = k.grid(np.stack([X, Y, np.where(h > -.2, h, -.6)], -1)); V, F, _ = m.tris(); F = F[(V[F][..., 2] > -.18).any(1)]; V, F, _ = k.slim(V, F, 26000, agg=4); return V, F, np.ones(len(V)), lambda P: _pick(x, y, h, P)
def _pick(x, y, h, P): from scipy.interpolate import RegularGridInterpolator; return RegularGridInterpolator((y, x), h, bounds_error=False, fill_value=-1)(np.c_[P[:, 1], P[:, 0]])
def rocks():
    """立在滩上、水边的大石头：照图左右两堆，外加路上几处近景。"""
    g = k.rng(41); m = M(); put = lambda x, y, z, s: m.put(k.crag(int(g.integers(1 << 20)), A(*s) * 1.12, 420 if y < 9 else 240), k.move((x, y, z), 1.0, rz=g.random() * 6, rx=g.normal(0, .15), ry=g.normal(0, .15)), float(np.clip(1 + g.normal(0, .12), .7, 1.3)))
    for x, y, z, s in [(-6.15, 8.25, .0, (.42, .50, .62)), (-6.35, 7.35, .0, (.55, .42, .50)), (-5.85, 6.95, -.04, (.36, .30, .24)), (-5.15, 6.75, -.10, (.42, .26, .17)), (-6.6, 6.25, .0, (.8, .45, .22)), (-3.45, 8.7, -.12, (.34, .4, .26)), (-3.1, 9.0, -.12, (.42, .3, .20)),
                       (31.2, 45, -.3, (3.0, 2.0, 1.6)), (34.2, 42.6, -.3, (3.2, 2.2, 2.8)), (37.6, 40.4, -.3, (3.0, 2.2, 3.3)), (40.6, 39.8, -.3, (3.0, 2.2, 3.0)), (36.0, 46.0, -.3, (3.2, 2.4, 4.6)), (-6.9, 7.3, .20, (.75, .6, .55)), (-6.0, 6.6, .05, (.55, .5, .35)), (-7.9, 7.9, .3, (.8, .6, .7)), (-6.9, 8.6, .0, (.42, .35, .25)), (-7.2, 5.6, .05, (1.0, .6, .28)), (-6.1, 5.5, -.05, (.7, .5, .22)), (-4.9, 5.55, -.1, (.5, .35, .16)), (-12.0, 12.7, .4, (1.3, .9, 1.1)), (-8.6, 13.9, .3, (.8, .7, .6)), (-10.8, 15.8, .6, (1.2, .9, 1.4)), (-12.4, 14.4, .8, (1.4, 1.0, 1.6)), (-7.4, 17.0, .3, (.9, .7, .6)), (-4.35, 10.7, -.05, (.40, .34, .24)), (-4.3, 11.7, .0, (.45, .4, .3)), (-4.9, 11.1, .05, (.5, .5, .3)), (-2.9, 12.3, -.05, (.4, .3, .18)), (-6.7, 20.2, .2, (.9, .6, .5)), (-8.0, 21.0, .3, (1.1, .7, .7)),
                       (16.0, 20.9, .1, (.7, .5, .8)), (17.6, 21.4, .3, (.9, .7, .8)), (18.9, 20.6, .4, (1.2, .9, .9)), (20.3, 21.2, .6, (1.4, 1.0, 1.4)), (21.9, 20.2, .5, (1.5, 1.0, 1.0)), (14.7, 20.4, .0, (.6, .4, .3)), (23.6, 21.6, .7, (1.6, 1.1, 1.5)), (13.1, 21.2, -.05, (.7, .4, .2)),
                       (33.6, 5.0, .0, (1.0, .7, .4)), (35.2, 5.6, .1, (1.2, .8, .6)), (-15.6, 5.6, .3, (1.1, .8, .5)), (-20.4, 6.0, .4, (1.3, .9, .7)), (-12.2, 5.4, .1, (.8, .6, .35)), (37.6, 8.2, .4, (1.1, .9, .8)), (36.0, 16.2, .3, (1.2, .9, 1.0)), (38.4, 17.6, .5, (1.5, 1.2, 1.6))]: put(x, y, z, s)
    return m
def causeway():
    """水底下那条石街：大石板刚没在水里，边上歪着的几块露出水面。岸上的一段铺着旧石板。"""
    from scipy.spatial import cKDTree
    import walk as w
    g = k.rng(51); m = M(); s = 0.0
    while s < p.LONG - .4:
        d = g.uniform(.55, .95); n = int(g.integers(2, 4)); x = -1.05 + np.r_[0, np.cumsum(np.exp(g.normal(0, .3, n)))]; x = -1.05 + (x + 1.05) / (x[-1] + 1.05) * 2.1; c = p.way(s + d / 2); wet = c[2] < 0
        for l, r in zip(x[:-1], x[1:]):
            if g.random() < (.10 if not wet else .05): continue
            q = np.array([(s, l), (s + d, l), (s + d, r), (s, r)]) + g.normal(0, .02, (4, 2))
            if any(under(o) for o in np.vstack([bend(q[:, 0], q[:, 1]), bend(q[:, 0], q[:, 1]).mean(0)])): continue          # 石板别从壳里穿出来
            z = 0.0 if not wet else g.normal(-.02, .012); t = w.stone(q, 0.0, g, gap=.022, e=.03, deep=.16); m.put(t, lambda V: np.c_[bend(V[:, 0], V[:, 1]), np.interp(V[:, 0], p._S, p._P[:, 2]) + z + V[:, 2]])
        if wet and (c[0] < -4.2 or c[0] > 29) and g.random() < .5:          # 街边翘出水面的一块
            e = g.choice([-1, 1]); q = np.array([(0, 0), (.9, 0), (.9, .5), (0, .5)]) * g.uniform(.6, 1.1) + g.normal(0, .05, (4, 2)); t = w.stone(q, 0, g, gap=.01, e=.03, deep=.3); m.put(t, lambda V: np.c_[bend(V[:, 0] + s, V[:, 1] + (1.3 if e > 0 else -1.9)), .02 + .05 * g.random() + V[:, 2] + (V[:, 1] - .25) * g.normal(0, .22)])
        s += d
    return m
def bend(s, side): T = np.stack([np.interp(s, p._S, np.gradient(p._P[:, i], p._S)) for i in (0, 1)], -1); T = unit(T); c = p.way(s); return c[:, :2] + np.c_[-T[:, 1] * side, T[:, 0] * side]


# ---------- 两头 ----------
def cliffs():
    """右头的崖，路从石拱门里进去；左头挨着塌塔的崖。"""
    import cliff as rock
    R = dict(wide=1.7, cell=.24, tris=20000, seg=(1.5, 5.0), rough=.8, fine=1.6, curves=[(-1.0, [(37.0, 26.0), (39.6, 20.6), (42.6, 17.4), (45.6, 14.4), (48.8, 10.6), (51.0, 4), (52, -6)]), (26.0, [(39.0, 28.0), (40.6, 22.0), (43.6, 18.2), (46.2, 15.2), (48.8, 11.0), (50.4, 4), (51, -6)])]); L = dict(wide=2.0, cell=.34, tris=13000, seg=(2.5, 9), rough=1.0, fine=1.4, curves=[(-1.0, [(-36, -4), (-34.5, 6), (-33.0, 14), (-31.0, 21), (-33, 30), (-42, 40), (-58, 46)]), (30.0, [(-35, -4), (-33.5, 6), (-32.0, 14), (-30.5, 22), (-33.5, 32), (-43, 42), (-60, 48)])])
    out = {}
    for n, w, i in (('右', R, 201), ('左', L, 202)):
        g = k.rng(i); wall = rock.Wall(w['curves']); z0, z1, a = wall.Z[0], wall.Z[-1], w['cell']; s = np.linspace(0, wall.long, int(wall.long / a) + 1); z = np.linspace(z0, z1, int((z1 - z0) / a / 1.15) + 1); S, Z = np.meshgrid(s, z); X, N = wall.at(np.interp(s, wall.s, wall.t), z); h = rock.relief(g, S, Z, w['wide'], w['seg'], w['rough'], i, (), w['fine'])
        if n == '右': d = gate_dist(X, Z); h = h * ss(-.1, 2.4, d) - .12 * (1 - ss(0, .8, d))
        q = k.grid(np.concatenate([X + N * h[..., None], Z[..., None]], -1)); V, F, _ = q.tris(); c = V[F].mean(1)
        if n == '右': F = F[~(gate_dist(c[:, :2], c[:, 2]) < -.22)]
        V, F, _ = k.slim(V, F, w['tris'], agg=4); V, F = (V, F) if n == '左' else (V, F); out['崖_' + n] = (V, F, np.ones(len(V)))
    return out
GATE = dict(mid=A(44.15, 15.9), T=unit(A(3.0, -3.0)), half=1.75, spring=3.1, crown=4.6, z=.55); GATE['N'] = A(GATE['T'][1], -GATE['T'][0])
def gate_dist(X, Z): q = X - GATE['mid']; x, y, h = np.abs(q @ GATE['T']), q @ GATE['N'], Z - GATE['z']; a, c = GATE['half'] + .5, GATE['crown'] + .5; d = np.where(h < GATE['spring'], x - a, np.hypot(x, (h - GATE['spring']) * a / (c - GATE['spring'])) - a); return np.where(np.abs(y) < 6, d, 9.0)


def collar(b, T, N, half, spring, crown):
    """拱门框后头垫的一圈石头：崖面减过面，挨着门框会裂开一条细缝，从缝里看得见老远的洞壁。"""
    a = np.linspace(0, math.pi / 2, 9); right = np.vstack([np.c_[np.full(4, half), np.linspace(0, spring, 5)[:-1]], np.c_[half * np.cos(a) ** .92, spring + (crown - spring) * np.sin(a) ** 1.08]]); L = np.vstack([right, right[:-1][::-1] * [-1, 1]]); d = unit(np.gradient(L, axis=0)); n = np.stack([d[:, 1], -d[:, 0]], 1)
    V = np.stack([np.c_[b[:2] + (L[:, :1] + n[:, :1] * o) * T + y * N, b[2] + L[:, 1] + n[:, 1] * o] for o, y in ((.30, -.50), (.70, -.70), (1.2, -1.0))], 1); V, F, _ = k.grid(V).tris(); q = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, :2] @ N; return V, F if np.median(q) > 0 else F[:, ::-1], np.ones(len(V))


ALONG = [(-13.6, 12.4, 1.6, -70), (-17.8, 13.2, 1.9, -50), (-19.6, 8.0, 1.3, -30), (-12.4, 7.0, 1.2, -60), (35.6, 13.9, 1.5, 10), (31.0, 7.4, 1.25, -30), (11.6, 7.0, .95, -20)]          # 路两边另外摆的几只空壳：x、y、多宽、口朝哪
def build():
    import walk as w
    t = time.time(); g = k.rng(1); o = {n: [] for n in ('塔', '中塔', '中塔_近', '远塔', '壳', '小壳', '顶', '帘', '帘_远', '挂', '滩', '石', '街', '城', '门', '洞')}; lit = {n: [] for n in o}; coat = []
    def put(n, q, e=0.0, own=-1, uv=0.0):
        o[n].append(q[:3]); lit[n].append(np.broadcast_to(e, (len(q[0]),)))
        if n == '壳': coat.append(np.c_[np.full(len(q[0]), own), np.broadcast_to(uv, (len(q[0]), 2))])
    def bead(V, c, r): q = V - c - r * A(.25, -.75, -.45); return np.exp(-(np.linalg.norm(q, axis=1) / (.62 * r)) ** 2) * .62 + .10          # 没有口的小圆壳：光窝在底下靠镜头这一边
    for i, (u, v, top, wd, kind) in enumerate(p.TOWERS): c = p.at(u, v); R = wd / p.F * c[1] / 2 / 1.12; put('塔', tall(300 + i, c[0], c[1], R, (v - top) / p.F * c[1], kind, 14000, .3 + i))
    for u, v, y, r in ((1190, 408, 44.5, .55), (1204, 432, 44, .42), (1236, 388, 45, .75), (1249, 418, 44.4, .5), (1262, 402, 45.4, .5), (1288, 372, 41.5, .5), (1222, 440, 43, .4)): c = p.at(u, v, y); V, F, C = spike(int(u) + 7, r, c[2] + .4).tris(); put('塔', (V + [c[0], y, -.4], F, C * .8))
    for u, v, h, wd in ((385, 484, 34, 22), (404, 487, 22, 14), (512, 490, 26, 16), (524, 486, 34, 16), (368, 487, 20, 16), (790, 494, 28, 18), (806, 492, 44, 18), (944, 492, 40, 20), (958, 495, 26, 16), (1000, 490, 34, 18), (178, 480, 30, 16), (1200, 478, 78, 26), (1247, 478, 96, 30), (1222, 480, 52, 22), (1262, 480, 60, 24)): c = p.at(u, v); q = c[1] / p.F; V, F, C = spike(int(u), wd * q / 2, h * q + .3).tris(); put('塔', (V + [c[0], c[1], -.3], F, C))
    c = p.at(450, 396, 92.9); V, F, C = pearl(619, 1.0, 12, -1.2); put('壳', (V + c, F, C), bead(V + c, c, 1.0), -2); q = c - [0, 0, .62]; b = q[2] - 9.95; V, F, C = k.lathe(np.array([(.98, 0), (.98, .10), (.66, .20), (.56, .55), (.60, .72), (.90, .90), (1.0, .96), (.98, 1.0), (.0, 1.0)]) * [1, b], 14, 3).tris(); put('塔', (V + [q[0], q[1], 9.95], F, C * 3)); FIRES.append((*(p.at(450, 484, 88.0)), 4.0))          # 左边那座塔门里的光；石座的台上立一只小石墩，托着一只小壳
    for i, (u, v, top, wd, kind) in enumerate(p.MIDS): y = min(p.F * 2.6 / max(v - 470, 1), 210) if v > 474 else {474: 150, 473: 185, 472: 235}[v]; y *= .60 if wd >= 40 else .82; c = p.at(u, 0, y); R = wd / p.F * y / 2 / 1.1; put('中塔_近' if u in p.CLOSE else '中塔', tall(330 + i, c[0], y, R, (470 - top) / p.F * y + 2.6, kind, 3400 if wd > 40 else 1300, i * .7))
    put('塔', tall(320, 39.0, 43.0, 3.7, 29.8, 2, 14000, .2)); put('塔', tall(321, -27.6, 15.4, 4.6, 26.0, 2, 8000, math.radians(-67.5 + 22.5)))          # 图右边那座；左头塌了的坠井
    for i in range(150):          # 更远的一片影子
        y = g.uniform(150, 290); x = g.uniform(-1.05, 1.15) * y + 10
        if abs(x - .012 * y) < .10 * y: continue
        h = g.uniform(.10, .34) * y * (1 if g.random() < .8 else 1.5); m = tower(400 + i, g.uniform(.010, .020) * y, h, int(g.integers(3)), 9, 7, .8); V, F, C = m.tris(); put('远塔', (V + [x, y, -.5], F, C))
    print('塔', round(time.time() - t, 1), flush=True)
    def cocoon(seed, x, y, wd, face, fire, z=None, far=False):
        V, F, C, e, f = shell(seed, wd, face, *((28, 34) if wd * p.F / y > 70 else (18, 22) if wd * p.F / y > 30 else (10, 12)), fire); z = -.06 if z is None else z; u, v = V[:, 0] * math.cos(face) + V[:, 1] * math.sin(face), -V[:, 0] * math.sin(face) + V[:, 1] * math.cos(face); put('壳' if not far else '小壳', (V + [x, y, z], F, C), e, len(FIRES) if fire else -1, np.c_[np.arctan2(v, V[:, 2] + .18 * wd) * wd * .55 / 1.6 + seed * .37, (u + .10 * V[:, 2]) / .75 + seed * .23]); NEST.append((x, y, wd * .60, z)); NEST.append((x + .55 * wd * math.cos(face), y + .55 * wd * math.sin(face), wd * .50, z)); BODY.append((x, y, wd / 2, face))
        if fire: FIRES.append((x + f[0], y + f[1], z + f[2] + .03 * (wd > 1), wd / 1.9))
    lay = lambda x, y: float(np.clip(flat(A(x, y)[None], shore(A(x, y)[None]))[0], -.12, .8)) - .05
    for i, (u, v, wd, face, fire) in enumerate(p.SHELLS): c = p.at(u, v); R = wd / p.F * c[1]; cocoon(500 + i, c[0], c[1] + R * .42, R, math.radians(face), bool(fire), lay(c[0], c[1] + R * .4) if v > 540 else -.05)
    for i, (x, y, wd) in enumerate(p.QUEUE): cocoon(540 + i, x, y, wd, math.radians(-14 + 6 * math.sin(i * 2.1)), i % 3 != 1)
    for i, (x, y, wd, face) in enumerate(ALONG): cocoon(560 + i, x, y, wd, math.radians(face), i % 4 != 3, lay(x, y))
    for i, (u, v, wd) in enumerate(p.PEARLS): c = p.at(u, v); r = wd / p.F * c[1] / 2; V, F, C = pearl(600 + i, r); q = A(c[0], c[1], max(lay(c[0], c[1]), -.05)); put('壳', (V + q, F, C), bead(V + q, q, r), -2)
    V, F, C, height = isles(); put('滩', (V, F, C)); P = np.c_[g.uniform(-190, 230, 6000), 46 + 214 * g.random(6000) ** 1.5]; h = height(P); P = P[(h > -.10) & (h < .9) & (np.abs(P[:, 0]) < .95 * P[:, 1] + 45)][:760]; Q = np.c_[g.uniform(-60, 90, 5000), 27 + 50 * g.random(5000)]; hq = height(Q); Q = Q[(hq > -.06) & (hq < .7) & (np.abs(Q[:, 0]) < .95 * Q[:, 1] + 8)][:150]; P = np.vstack([P, Q]); h = height(P)          # 近一点的滩上也散着一些
    for i, (x, y) in enumerate(P):
        r = (g.uniform(.55, 1.1) if i % 4 == 0 else g.uniform(.25, .6)) if i < len(P) - len(Q) else g.uniform(.14, .42); big = p.F * r / y; V, F, C = pearl(700 + i, r, 4 if big < 4 else 6 if big < 8 else 9); e = np.exp(-np.linalg.norm(V - A(g.normal(0, .4), -.75, .25) * r, axis=1) / (.55 * r)) * (1.0 if i % 3 == 0 else .35) + .20; put('小壳', (V + [x, y, h[i] - .1], F, C), e)
    print('壳', round(time.time() - t, 1), flush=True); put('顶', vault())
    H = [(130, 150, 24, 1.5), (95, 172, 21, .9), (188, 98, 30, 1.2), (232, 130, 34, 1.0), (300, 205, 28, 1.3), (326, 214, 27, .8), (372, 120, 36, 1.2), (500, 252, 46, 1.6), (368, 176, 44, 1.3), (520, 120, 40, 1.0), (700, 190, 70, 1.9), (775, 272, 34, 1.5), (742, 150, 32, .9), (820, 110, 40, 1.1), (930, 132, 33, 1.3), (905, 80, 30, .9), (1040, 298, 31, 1.7), (1010, 190, 31, 1.1), (1085, 160, 34, 1.0), (1190, 178, 38, 1.4), (1240, 90, 33, 1.0), (1290, 120, 29, 1.0), (610, 130, 80, 2.2), (560, 90, 60, 1.6), (650, 60, 66, 1.6), (30, 70, 27, 1.2), (400, 60, 33, 1.0), (1140, 230, 60, 1.6), (720, 330, 120, 2.4), (508, 288, 128, 2.6)]
    for i, (u, v, y, r) in enumerate(H): c = p.at(u, v, y); put('挂', thin(hang(800 + i, c[0], y, r, c[2])))
    for i in range(30):          # 图外头两边、头顶上接着长
        y = g.uniform(16, 90); x = 10 + g.choice([-1, 1]) * (.95 * y + g.uniform(0, 55)); x = x if g.random() < .6 else 10 + g.choice([-1, 1]) * g.uniform(18, 60); z = float(roof(np.array(x), np.array(y))); put('挂', thin(hang(840 + i, x, y, g.uniform(.8, 1.9), max(z - g.uniform(4, 17), 9.5), 6)))
    for i, q in enumerate(((66, -70, 105), (88, 0, 150), (114, 58, 190), (146, 104, 218), (184, 142, 242), (228, 172, 262), (282, 204, 288))): put('帘' if q[0] < 100 else '帘_远', drape(880 + i, *q))
    print('顶', round(time.time() - t, 1), flush=True); put('滩', ground((-34, -1, .6, 44), .17, 26000, 61)); put('滩', ground((12, 50, .6, 44), .2, 24000, 62)); put('石', rocks().tris()); put('街', causeway().tris())
    c = p.at(p.CITY[0], p.CITY[1], p.CITY[2])
    for i, (dx, hh, r) in enumerate([(0, 62, 3.6), (-7, 44, 3.0), (7, 47, 3.0), (-13, 32, 3.4), (13, 35, 3.2), (-19, 22, 3.4), (20, 24, 3.6), (3.4, 52, 2.0), (-3.6, 50, 2.0)]): m = tower(900 + i, r * .62, hh * (1.0 if dx == 0 else .80), 0, 24, 14, .5); V, F, C = m.tris(); put('城', (V + [c[0] + dx * .62, c[1] + abs(dx) * .3, 0], F, C), ss(16, 40, V[:, 2]) * (1 - .5 * abs(dx) / 20) * ((.40 + .75 * np.exp(-(np.arctan2(V[:, 0], -V[:, 1]) / .30) ** 2)) if dx == 0 else .42))          # 只有正中那座朝着人的一道棱最亮，别的都淡在雾里
    for i in range(26): y = g.uniform(215, 300); dx = g.normal(0, 26); h = g.uniform(10, 26) * (1 if abs(dx) > 6 else .55); V, F, C = tower(960 + i, h * .10, h, 0, 9, 7, .8).tris(); put('远塔', (V + [p.at(681, 0, y)[0] + dx, y, -.5], F, C))
    G = GATE; b = A(*G['mid'], G['z']); put('门', w.gate(b, G['T'], G['N'], G['half'], G['spring'], G['crown'], frame=.5, seed=9).tris()); put('洞', w.tube(b, G['T'], G['N'], G['half'] + .05, G['spring'], G['crown'] + .1, [(-.02, 0, 0, 1), (1.5, 0, 0, 1), (3.5, .2, 0, .95), (6, .9, 0, .9), (6.4, 1.0, 0, .03)], 33)); put('洞', collar(b, G['T'], G['N'], G['half'], G['spring'], G['crown'])); q = np.array([b + A(*(x * G['T'] - 6.75 * G['N']), z) for x, z in ((.1, -.4), (2.0, -.4), (2.0, 3.6), (.1, 3.6))]); f = np.array([[0, 1, 2], [0, 2, 3]]); f = f if np.cross(q[1] - q[0], q[2] - q[0])[:2] @ G['N'] > 0 else f[:, ::-1]; put('洞', (q, f, np.ones(4))); [o.setdefault(n, []).append(v) for n, v in cliffs().items()]
    for x, y, z in ((-1.35, -.9, .0), (1.4, -1.6, .0)): q = G['mid'] + G['T'] * x + G['N'] * y; FIRES.append((*q, G['z'] + z + .25, .9))
    out = {}
    for n, L in o.items(): V, F, C = k.join(L); out[n] = (V, F, C, None); np.save(f'{p.WORK}/亮_{n}.npy', np.concatenate(lit[n]).astype(np.float32)) if n in lit else None
    np.save(f'{p.WORK}/灯.npy', np.array(FIRES)); np.save(f'{p.WORK}/壳.npy', np.concatenate(coat)); k.save(f'{p.WORK}/海.npz', out); print('共', round(time.time() - t, 1), 's', len(FIRES), '朵火')


if __name__ == '__main__': build()
