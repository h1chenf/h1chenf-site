"""浮雕：墙面和塔身都先当成一张高低图来雕（窗坑、壁柱、线脚、齿饰、裂缝、掉渣），再摊成网格。
只有朝外的一层皮，正反是定死的，别拿 kit.outward 去翻。"""
import numpy as np
import kit as k
from kit import ss, fbm, noise1
STEP = .12                                    # 雕多细（米）。旧城离镜头 75 米往外，1920 宽的画面里约 1.6 个像素
DARK = .10                                    # 窗洞里多黑


def eye(u, v, w, h): return np.hypot(u, np.maximum(np.abs(v - h / 2) - np.maximum(h - w, 0) / 2, 0)) < w / 2          # 针眼：两头圆的长孔。u 离中线，v 离窗底
def door(u, v, w, h): t = np.clip(v / h, 0, 1); return (v > -.01) & (v < h) & (np.abs(u) < w / 2 * (1 - np.clip((t - .52) / .48, 0, 1) ** 1.8))
def band(z, lo, hi, soft=.10): return ss(lo - soft, lo, z) * (1 - ss(hi, hi + soft, z))
def worn(D, S, P, seed, much=1.0):
    """风化：大面起伏、往下淌的水沟、裂缝、线脚一段段掉渣。D 往外凸多少，S 深浅，P 每点在哪（米）。"""
    lose = ss(.06, .34, fbm(P / 1.9, seed + 3, 4)); D = D - lose * np.clip(D, 0, 9) * .85 * much; D = D + much * (.055 * fbm(P / 1.2, seed, 4) + .050 * fbm(P / [.30, .30, 2.4], seed + 1, 3) + .030 * fbm(P / .28, seed + 2, 2)); crack = np.abs(fbm(P / [2.1, 2.1, 3.2], seed + 4, 4)); c = 1 - ss(.0, .022, crack); wet = ss(.05, .42, fbm(P / [.55, .55, 5.5], seed + 6, 4)); return D - .16 * c * much, S * (1 - .55 * c) * (1 - .34 * wet) * (1 + .16 * fbm(P / 2.6, seed + 7, 3))


def topline(w, H, ruin, seed, step=.9):
    """墙头：一级一级塌下去，两个角留着。返回一个函数：横着 u 米处墙有多高。"""
    q = k.rng(seed); n = max(int(w / step), 4); d = np.abs(np.cumsum(q.normal(0, 1, n))); d = d / d.max() * H * .34 * ruin * (q.random(n) < .55 + ruin); d[[0, -1]] = .25; x = np.linspace(-w / 2, w / 2, n + 1); j = q.uniform(-.12, .12, (n, 4)) * min(1, ruin * 4)
    def at(u): i = np.clip(np.searchsorted(x, u) - 1, 0, n - 1); f = (u - x[i]) / (x[1] - x[0]); return H - d[i] + (j[i, 0] * (1 - f) + j[i, 1] * f) * (np.abs(u) < w / 2 - .5)
    return at
def wall(w, H, floors, bays, seed, ruin=.2, big=None):
    """一面墙，正面朝 -y，墙脚在 z=0（往下多做一米）。big：(横着在哪, 离地, 宽, 高) 一个大针眼。"""
    nu, nz = max(int(w / STEP), 8) + 1, int((H + 1) / STEP) + 1; U, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nu), np.linspace(-1, H, nz)); T = topline(w, H, ruin, seed)(U); D, S = 0 * U, 1 + 0 * U; fh = H / floors; bw = w / bays; q = k.rng(seed); near = lambda a: np.abs((U + w / 2 + a * bw) / bw - np.round((U + w / 2 + a * bw) / bw)) * bw
    for i in range(floors + 1):          # 每层一道线脚，底下一排齿；最上头那道最大
        z, o = i * fh - .05 if i < floors else H - .50, .50 if i == floors else .30 * (i > 0) + .14 * (i == 0); D = np.maximum(D, o * band(Z, z, z + .34, .06)); D = np.maximum(D, o * .62 * band(Z, z - .30, z, .04) * (np.sin(U * 2 * np.pi / .46) > 0)); S = S * (1 - .30 * band(Z, z - .75, z - .25, .3))
    pier = (near(0) < .26) & ((np.round((U + w / 2) / bw) % 3 == 0) | (np.abs(U) > w / 2 - .4)); D = np.maximum(D, .22 * pier); D = D + .05 * pier * (np.abs(near(0) - .13) > .06); D = D + .08 * (near(0) < .34) * band(Z % fh, fh - .62, fh - .40, .04)
    hole = np.zeros(U.shape, bool)
    for i in range(floors):
        z0, hh, ww = (0.0, fh * .76, min(bw * .42, 1.8)) if i == 0 else (i * fh + .26 * fh, fh * .50, min(bw * .30, .95)); f = door if i == 0 else eye
        for j in range(bays):
            x = (j + .5) * bw - w / 2; gone = q.random() < .03 + ruin * .16; o = q.uniform(-.10, .10)
            if big and abs(x - big[0]) < big[2] * .5 + bw * .55: continue
            D = np.where(f(U - x, Z - z0 + .20, ww + .44, hh + .42) & ~gone, np.maximum(D, .15), D); D = np.maximum(D, .24 * band(Z, z0 - .34, z0 - .14, .03) * (np.abs(U - x) < ww * .5 + .34) * (i > 0 and not gone)); h = f(U - x - o * gone, Z - z0, ww * (1.45 if gone else 1), hh * (1.12 if gone else 1)); hole |= h
    if big: x, z0, ww, hh = big; r = eye(U - x, Z - z0 + .7, ww + 1.7, hh + 1.5); D = np.where(r, .42, D); D = np.where(eye(U - x, Z - z0 + .35, ww + .8, hh + .75), .24, D); hole |= eye(U - x, Z - z0, ww, hh)
    P = np.stack([U + seed * 7.7, 0 * U, Z], -1); D, S = worn(D, S, P, seed, .5); burst = fbm(P / 2.6, seed + 9, 4) > .70 - .45 * ruin; hole |= burst & (np.abs(U) < w / 2 - .7) & (Z > .5); D = np.where(hole, -1.25, D); S = np.where(hole, DARK, S)
    e = [0, 1, -2, -1]; clean = np.stack([np.interp(Z[:, 0] % fh, [0, .34, .36, fh - .3, fh], [.30, .30, .22, .22, .30])] * 4, 1); D[:, e], S[:, e] = clean, .95          # 两头的边和拐过去那面墙对得上
    X = U.copy(); X[:, 0], X[:, -1] = -w / 2 - D[:, 0], w / 2 + D[:, -1]; Zt = np.minimum(Z, T); live = (Z[:-1, :-1] < T[:-1, :-1]) | (Z[:-1, 1:] < T[:-1, 1:]); g = k.grid(np.stack([X, -D, Zt], -1), S.ravel()); g.Q = [g.Q[0][live.ravel()]]; return g


def turret(H, top, base, flare, seed, sq=1.0, rings=(), crown=1.0, slits=True, spikes=True, step=STEP):
    """塔和立柱。top、base：上头和根上的半宽；flare：根化开到多高（占全高几成）；sq 1 是方的，0 是圆的；rings：半腰的托盘 [(多高, 多出多少)]。"""
    q = k.rng(seed); na, nz = int(np.clip(2 * np.pi * top * 1.25 / step, 18, 260)), int(np.clip(H / step, 30, 460)); a, t = np.meshgrid(np.linspace(0, 2 * np.pi, na + 1) + np.pi / 4, np.linspace(0, 1, nz)); ph = q.uniform(0, 6.3); lean = q.normal(0, .010 * H, 2)
    box = 1 / (np.abs(np.cos(a)) ** 9 + np.abs(np.sin(a)) ** 9) ** (1 / 9); r = top + (base - top) * (np.exp(-t / max(flare, 1e-3) * 1.6) if flare else 1 - t); m = np.exp(-t / flare * 1.3) if flare else 0 * t; Z = t * H; C = np.stack([np.cos(a), np.sin(a)], -1)
    f = (a / (np.pi / 2)) - np.round(a / (np.pi / 2)); s = np.tan(np.clip(f, -.5, .5) * np.pi / 2) * r; L = max(top * 2.3, 1.2)          # s：离这一面中线多少米；L：一节多高
    D, S = 0 * a, 1 + 0 * a
    if sq > .3: D += .10 * r * ss(.62, .70, np.abs(s) / r) - .05 * r * band(np.abs(s) / r, .16, .54, .05) * (sq > .6)          # 四角的扶壁，当中凹进去一条
    z = Z % L; D = np.maximum(D, .15 * top * band(z, 0, .16 * top, .05 * top)); S *= 1 - .25 * band(L - z, 0, .35 * top, .2 * top)
    for h, o in rings: D = np.maximum(D, o * top * band(Z, h * H - .10 * top, h * H + .18 * top, .05 * top)); D = np.maximum(D, o * .6 * top * band(Z, h * H - .34 * top, h * H - .10 * top, .03 * top) * (np.sin(s * 2 * np.pi / max(.3 * top, .34)) > 0)); S *= 1 - .4 * band(Z, h * H - .9 * top, h * H - .3 * top, .4 * top)
    if crown: c = H - 1.15 * top; [D := np.maximum(D, o * crown * top * band(Z, c + x * top, c + (x + .30) * top, .03 * top)) for x, o in ((.05, .16), (.35, .30), (.66, .42))]; D = np.maximum(D, .24 * crown * top * band(Z, c - .26 * top, c + .06 * top, .03 * top) * (np.sin(s * 2 * np.pi / max(.36 * top, .34)) > 0)); S *= 1 - .45 * band(Z, c - 1.0 * top, c - .15 * top, .5 * top)
    hole = np.zeros(a.shape, bool)
    if slits:
        for i in range(int(H * (1 - 1.3 * top / H) / L)):
            w = top * (.34 if sq > .6 else .26); h = L * .56; z0 = Z - i * L - L * .26; ok = (m < .30) & (Z < H - 1.5 * top); D = np.where(eye(s, z0 + .1 * top, w + .26 * top, h + .22 * top) & ok, np.maximum(D, .09 * top), D); hole |= eye(s, z0, w, h) & ok & (np.floor(a / (np.pi / 2) + .5) % 2 == i % 2 if sq > .6 and i % 3 == 2 else True)
    root = .72 + .50 * np.abs(np.sin(a * 3.5 + ph + .5 * noise1(t * 9, seed))) ** .7 + .20 * np.abs(np.sin(a * 8 + 2 * ph + noise1(t * 14, seed + 2))) - .16; R = r * ((1 - m) * (sq * box + 1 - sq) + m * root); P = np.concatenate([C * R[..., None], Z[..., None]], -1) + seed * 3.7; D = D * (1 - m); D, S = worn(D, S, P, seed, np.clip(top / 1.1, .5, 1.6)); R = R * (1 + (.16 * m + .04) * fbm(P / [top, top, 4.5 * top], seed + 8, 4)); R = R + D; R = np.where(hole, R * .55, R); S = np.where(hole, DARK, S * (1 - .25 * m))
    n = max(na // 4, 6); u = (a - np.pi / 4) / (2 * np.pi) * n; i = np.floor(u).astype(int) % n; bite = np.abs(np.cumsum(q.normal(0, 1, n))); bite = bite / bite.max() * q.uniform(.9, 2.4) * top * (.35 + .65 * (q.random(n) < .6)); corner = ss(.72, .92, np.abs(s) / r) if sq > .3 else 0; Zt = np.minimum(Z, H - bite[i] * (1 - .8 * corner)); R = np.where(Z > H - bite[i], R * 1.0, R)
    X = np.stack([R * np.cos(a) + lean[0] * t ** 2, R * np.sin(a) + lean[1] * t ** 2, Zt], -1); X[:, -1] = X[:, 0]; g = k.grid(X, S.ravel()); live = (Z[:-1] < H - (bite[i] * (1 - .8 * corner))[:-1])[:, :-1]; g.Q = [g.Q[0][live.ravel()]]
    if spikes and top > .5:          # 塔头四角立着的小尖，缺一两个
        for j in range(4):
            if q.random() < .72: b = (j + .5) * np.pi / 2; e = top * (1.18 if sq > .6 else 1.0) * 1.12; h = top * q.uniform(.9, 2.1); g.put(pin(h, top * .17), k.move((e * np.cos(b) + lean[0], e * np.sin(b) + lean[1], H - .55 * top), rx=q.normal(0, .05), ry=q.normal(0, .05)))
    return g
def pin(h, r):
    """立在墙头、塔角上的小尖：一只小线轴上头竖一根断针。"""
    return k.lathe([(r * 1.25, 0), (r * 1.25, h * .06), (r * .72, h * .10), (r * .60, h * .26), (r * 1.05, h * .30), (r * 1.05, h * .36), (r * .42, h * .42), (r * .30, h * .62), (r * .46, h * .65), (r * .22, h * .70), (.012, h)], 7)
def thimble(r, h, seed, na=96, nz=44):
    """顶针圆顶：下沿一道卷边，身上一圈圈小坑，竖着几道筋，顶上立一根短针。"""
    a, t = np.meshgrid(np.linspace(0, 2 * np.pi, na + 1), np.linspace(0, 1, nz)); R = r * np.where(t < .10, 1.12, np.where(t < .15, 1.04, np.maximum(1 - np.clip((t - .15) / .85, 0, 1) ** 2.5, .0) ** .5)); row = np.floor((t - .15) / .085); pit = np.exp(-(((a * 11 / np.pi + .5 * (row % 2)) % 1 - .5) / .30) ** 2 - ((((t - .15) / .085) % 1 - .5) / .30) ** 2) * (t > .17) * (t < .9); rib = (np.abs((a * 8 / (2 * np.pi)) % 1 - .5) < .05) * (t > .15); P = np.stack([R * np.cos(a), R * np.sin(a), t * h], -1); D, S = worn(.05 * r * rib - .055 * r * pit, 1 - .30 * pit, P + seed, seed, .8); R = R + D
    g = k.grid(np.stack([R * np.cos(a), R * np.sin(a), t * h], -1), S.ravel()); g.put(pin(r * 1.3, r * .16), k.move((0, 0, h - r * .10))); return g
def drum(r, H, seed, n=8, na=160):
    """钟楼的鼓身：一圈针眼窗，窗和窗当中立着小线轴柱，上下各一道托盘。"""
    nz = int(H / .10) + 2; a, z = np.meshgrid(np.linspace(0, 2 * np.pi, na + 1), np.linspace(0, H, nz)); f = (a * n / (2 * np.pi)) % 1 - .5; s = f * 2 * np.pi * r / n; w = 2 * np.pi * r / n; D = .10 * r * (np.abs(np.abs(s) - w * .5) < w * .13); D = np.maximum(D, .18 * r * np.maximum(band(z, 0, .10 * H, .03 * H), band(z, .86 * H, H, .02 * H))); D = np.where(eye(s, z - .15 * H, w * .62, H * .70), np.maximum(D, .05 * r), D); hole = eye(s, z - .18 * H, w * .46, H * .62); P = np.stack([r * np.cos(a), r * np.sin(a), z], -1); D, S = worn(D, 1 - .3 * band(z, .70 * H, .84 * H, .1 * H), P + seed, seed, .7); R = np.where(hole, .62 * r, r + D); return k.grid(np.stack([R * np.cos(a), R * np.sin(a), z], -1), np.where(hole, DARK, S).ravel())
