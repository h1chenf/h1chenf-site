"""真布的裙子。一圈圈椭圆叠起来的人台，腰上一层层挂着撕碎的布。转起来自己甩开，停下来自己荡回去。
这儿是人台、几样裁法、怎么转；每条裙子用哪几块布、撕成什么样，写在 pattern.py。
坐标和台上一样；绕着脖子顶那根吊线转，角度 0 正对镜头。绕身子的方向 phi：0 朝着看戏的，正的往右手边。
用法：gown.py C [几厘米一个点] [停]     存 WORK/cloth/裙C.npz；停：只垂好，不转"""
import functools, math, os, sys, time, numpy as np
from scipy.interpolate import PchipInterpolator as Pchip
from scipy.ndimage import gaussian_filter1d as g1, label
import plan as p, cloth, dress, light
from kit import ss, fbm, unit
A = p.A; FPS, EVERY = 60, 6
HIP = .17          # 裙摆挂在腰底下多少米，再往上由兜着的布裹着


def cord(P, r, sides=6):
    """一根圆的细绳、铁丝。返回 (点, 面)。"""
    P = A(*P) if isinstance(P, list) else P; T = unit(np.gradient(P, axis=0)); a = unit(np.cross(T, A(.03, 1, .11))); b = np.cross(T, a); h = np.linspace(0, 2 * math.pi, sides + 1)[:-1]; V = P[:, None] + np.broadcast_to(r, len(P))[:, None, None] * (np.cos(h)[None, :, None] * a[:, None] + np.sin(h)[None, :, None] * b[:, None]); n, m = V.shape[:2]; i, j = np.mgrid[:n - 1, :m]; k = (j + 1) % m; q = lambda x, y: (x * m + y).ravel(); return V.reshape(-1, 3), np.vstack([np.c_[q(i, j), q(i, k), q(i + 1, j)], np.c_[q(i, k), q(i + 1, k), q(i + 1, j)]])
def knob(at, r, n=11):
    """一个鼓包：肩头、胳膊肘上的珠子。r 给三个数就是压扁的。"""
    e, h = np.meshgrid(np.linspace(-math.pi / 2, math.pi / 2, n), np.linspace(0, 2 * math.pi, n + 6)[:-1], indexing='ij'); V = A(*at) + np.stack([np.cos(e) * np.cos(h), np.cos(e) * np.sin(h), np.sin(e)], -1) * r; n, m = e.shape; i, j = np.mgrid[:n - 1, :m]; k = (j + 1) % m; q = lambda x, y: (x * m + y).ravel(); return V.reshape(-1, 3), np.vstack([np.c_[q(i, j), q(i, k), q(i + 1, j)], np.c_[q(i, k), q(i + 1, k), q(i + 1, j)]])


class Layer:
    """一层布：格子、每个点离撕口多远、什么颜色、钉着的点相对身子在哪、往捏好的样子收回几成、透过去几成。"""
    def __init__(s, name, panel, away, dye, pin, at, hug=0.0, sheer=0.0): away = whole(np.asarray(away, float), pin); s.sheer = np.broadcast_to(sheer, away.shape); s.name, s.panel, s.away, s.dye, s.pin, s.at, s.hug = name, panel, away, dye, pin, at, np.broadcast_to(hug, away.shape); H = panel.home; w = np.linalg.norm(np.diff(H, axis=1), axis=2).mean(); d = np.linalg.norm(np.diff(H, axis=0), axis=2).mean(); r, c = np.mgrid[:H.shape[0], :H.shape[1]]; s.on = np.stack([r * d, c * w] if name.endswith('兜') else [c * w, r * d], -1)          # 细褶顺着布垂的方向；兜着的那块顺着弧褶


def whole(d, pin):
    """撕断了、和钉着的地方不连着的碎片不要，不然悬在半空。d：(行, 列) 离撕口多远；首尾接着的一圈也认得。"""
    m = d.shape[1]; k = label(np.hstack([d, d]) > 0)[0]; keep = np.unique(k[np.unravel_index(np.r_[pin, pin], d.shape)[0], np.r_[pin % m, pin % m + m]]); ok = np.isin(k, keep[keep > 0]); return np.where((d > 0) & ~(ok[:, :m] | ok[:, m:]), -.01 - d, d)
def torn(s, t, wide, pieces, seed, rough=.03):
    """每个点离撕口多远（米，负的是撕掉了）。s 绕了几成（0 朝着看戏的、.25 右手边、.5 背后、.75 左手边），t 离腰几米，wide 这一行一圈多长；pieces：[(左边, 右边, 左边从几米开始裂, 右边从几米开始裂, 尖在几成, 尖到几米)…]。"""
    d = np.full(s.shape, -9.0); n = lambda f, q: fbm(np.stack([s * wide * f, t * f * .8, 0 * s + q], -1), seed + q, 3); jag = rough * (2.2 * n(4.0, 0) + 1.2 * n(11.0, 3)) + .5 * rough * np.abs(n(23.0, 5)) * 3
    for a, b, qa, qb, tip, end in pieces:
        x = (s - a) % 1.0; w = (b - a) % 1.0 or 1.0; tip = tip * w; u = lambda q: np.clip((t - q) / (end - q), 0, 1) ** 1.35; qa, qb = qa - .12, qb - .12; v = lambda q: .15 * ss(.32, 0, t - q); L = np.where(t > qa, (x - tip * u(qa)) * wide + v(qa), 9.0); R = np.where(t > qb, (w - (w - tip) * u(qb) - x) * wide + v(qb), 9.0); e = np.minimum(np.minimum(L, R) * .93, (end - t) * .5); e = np.where(x < w, e, -9.0); d = np.maximum(d, e)
    N = max(int(np.max(wide) / .34), 1); g = np.random.default_rng(seed + 5); at, deep, gap = (np.arange(N) + g.uniform(.2, .8, N)) / N, g.uniform(.06, .24, N), g.uniform(.012, .050, N); i = np.minimum((s * N).astype(int), N - 1); slit = np.abs(s - at[i]) * wide - gap[i] * np.clip(1 - d / deep[i], 0, 1) ** .8          # 顺着布纹豁的口子，越往下越开
    d = np.where(d < deep[i], np.minimum(d, slit), d); return np.where(d > 8, 1.0, d + jag * ss(.2, .9, t))


class Doll:
    """一个人台。身子每一行多宽从图上量（dress.SPEC；远处的小裙子借裙C 的身子），布都从它身上裁。返回的点一律相对轴心。"""
    def __init__(s, name): q = s.Q = dress.SPEC.get(name, dress.SPEC['C']); t = q['trunk'][0]; s.name, s.far, s.M = name, q['far'], q['far'] / p.F; s.axis = p.at((t[1] + t[2]) / 2, t[0], s.far); s.waist = float(s.Z(q['waist'])); s.O = A(s.axis[0], s.axis[1], 0); s.g = np.random.default_rng(ord(name)).uniform(0, 6.28, 6); s.lines = []          # M：图上一个像素几米
    def Z(s, v): return p.TALL + (p.HORIZON - np.asarray(v, float)) * s.M          # 图上第几行 → 离地几米
    def X(s, u): return (np.asarray(u, float) - p.W / 2) * s.M - s.axis[0]          # 图上第几列 → 离轴心几米
    @functools.cached_property
    def trunk(s):
        """身子一圈圈：[z, 往右偏, 往里偏, 横半径, 纵半径]，从低到高。腰以下是布底下的胯，图上看不见，照人台补的。"""
        q = s.Q; T = A(*q['trunk']); v = T[:, 0]; w = (T[:, 2] - T[:, 1]) / 2 * s.M; c = s.X((T[:, 1] + T[:, 2]) / 2); k = np.interp(v, [v[0], q['neck'], q['neck'] + 5, q['chest'], q['waist']], [.95, .72, .52, .66, .78]); up = np.stack([s.Z(v), c, 0 * v, w, k * w], 1)[v <= q['waist'] + .1]
        i = np.argmin(np.abs(up[:, 0] - s.waist)); w = up[i, 3]; g = q.get('hip', 1.0); c = up[i, 1] * .35; hip = A(*((s.waist - d, c, .010 if d > .1 else .005, w * (1 + (a - 1) * g), .78 * w * (1 + (b - 1) * g)) for d, a, b in ((.10, 1.16, 1.18), (.25, 1.40, 1.44), (.42, 1.46, 1.57), (.62, 1.40, 1.53), (.78, 1.09, 1.22), (.86, .41, .44)))); B = np.vstack([up, hip]); return B[np.argsort(B[:, 0])]
    def ring(s, phi, grow=0.0, z=None):
        """身子在 z 那么高的一圈上，朝 phi 那边、离身子 grow 米的地方。"""
        z = s.waist if z is None else z; B = s.trunk; cx, cy, a, b = (np.interp(z, B[:, 0], B[:, i]) for i in (1, 2, 3, 4)); return np.stack([cx + (a + grow) * np.sin(phi), cy - (b + grow) * np.cos(phi), np.broadcast_to(z, np.shape(phi))], -1)

    # ---------- 人台和它身上的零碎 ----------
    @functools.cached_property
    def bust(s):
        """人台的上身，画出来的那一层：比 trunk 细，胸是鼓的，衣裳上的褶、缝鼓起一道。返回 (点, 面)。"""
        B, M = s.trunk, s.M; n, m = (40, 48) if s.name in 'FG' else (84, 112); z = np.r_[np.linspace(s.waist - .30, s.waist, 8)[:-1], np.linspace(s.waist, B[-1, 0], n)]; phi = np.linspace(-math.pi, math.pi, m + 1)[:-1]; q = Pchip(B[:, 0], B[:, 1:])(z); V = np.stack([q[:, :1] + q[:, 2:3] * np.sin(phi), q[:, 1:2] - q[:, 3:] * np.cos(phi), np.broadcast_to(z[:, None], (len(z), len(phi)))], -1); near = V[..., 1] < q[:, 1:2]
        for u, v, r, h in s.Q['bust']: d = np.hypot((V[..., 0] - s.X(u)) * 1.12, (V[..., 2] - s.Z(v)) * np.where(V[..., 2] > s.Z(v), .72, 1.55)) / (r * M); V[..., 1] -= np.where(near, 1.25 * h * np.exp(-d ** 2.4), 0)          # 上头缓，底下收得陡
        for P, w, h in s.Q.get('ridge', ()): V[..., 1] -= np.where(near, h * np.exp(-(s.to(V, P) / (w * M)) ** 2), 0)          # 鼓起来的一道道：衣裳搭过来的边、抽出来的褶。照着图上的折线，w 宽几个像素，h 高几米，负的是凹下去
        n, m = V.shape[:2]; r, c = np.mgrid[:n - 1, :m]; k = (c + 1) % m; a, b, d, e = (x.ravel() for x in (r * m + c, r * m + k, (r + 1) * m + c, (r + 1) * m + k)); F = np.vstack([np.c_[a, b, d], np.c_[b, e, d]]); top = V[-1].mean(0) + [0, 0, .012]; V = np.vstack([V.reshape(-1, 3), V[-1] * [1, 1, 0] + (top * [1, 1, 0] - V[-1] * [1, 1, 0]) * .25 + [0, 0, z[-1] + .010], top[None]]); i = np.arange(m); j = (i + 1) % m; o = (n - 1) * m; F = np.vstack([F, np.c_[o + i, o + j, o + m + i], np.c_[o + j, o + m + j, o + m + i], np.c_[o + m + i, o + m + j, np.full(m, n * m + m)]]); return V, F
    def to(s, V, P):
        """从正面看，每个点离图上那根折线多远，米。"""
        P = A(*P); a = np.stack([s.X(P[:, 0]), s.Z(P[:, 1])], 1); X = V[..., [0, 2]]; d = np.full(X.shape[:-1], 9.0)
        for a0, a1 in zip(a, a[1:]): e = a1 - a0; t = np.clip(((X - a0) @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(X - a0 - t[..., None] * e, axis=-1))
        return d
    def worn(s):
        """人台上身每个点的颜色乘几成：领口往下是衣裳，比脖子灰一点；衣边、缝跟前压暗一道；料子深一块浅一块。"""
        V = s.bust[0]; near = V[:, 1] < np.interp(V[:, 2], s.trunk[:, 0], s.trunk[:, 2]); P = A(*s.Q.get('collar', [(0, 0), (1, 0)])); below = ss(.3, -.5, (V[:, 2] - np.interp(V[:, 0], s.X(P[:, 0]), s.Z(P[:, 1]))) / s.M) if 'collar' in s.Q else 0 * V[:, 0]; o = 1 - .20 * below
        for P, back in s.lines: o *= 1 - np.where(near ^ back, .40 * np.exp(-(s.to(V, P) / (1.15 * s.M)) ** 2), 0)
        return (o * (1 + .10 * fbm(V * [11, 11, 5], 31, 3) + .06 * fbm(V * 34, 32, 2)))[:, None] * (1 - below[:, None] * [.03, .0, -.02])
    @functools.cached_property
    def skin(s): return light.scene([s.bust])[0]
    def on(s, P, back=False, off=.007):
        """图上的折线贴到身上去：从镜头照着图上那一点打过去，碰到身子哪儿就贴在哪儿；back：贴背后。"""
        s.lines.append((P, back)); P = A(*P); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, t[-1], 30); u, v = np.interp(q, t, P[:, 0]), np.interp(q, t, P[:, 1]); z = s.Z(v); B = s.trunk; cx, a = np.interp(z, B[:, 0], B[:, 1]), np.interp(z, B[:, 0], B[:, 3]); x = cx + np.clip(s.X(u) - cx, -.93 * a, .93 * a)
        if back: O, D = np.stack([x, 0 * x + 2, z], 1), np.broadcast_to(A(0, -1, 0), (30, 3))
        else: E = np.stack([x, 0 * x, z], 1); O = np.broadcast_to(p.CAM - s.O, (30, 3)); D = unit(E - O)
        h = s.skin.run(O.astype(np.float32), D.astype(np.float32), output=1); d = np.where(h['primID'] >= 0, h['tfar'], np.median(h['tfar'][h['primID'] >= 0])) - off; return O + D * g1(d, .8)[:, None]
    def wave(s, phi, n): return np.cos(phi * n + 1.3 * np.sin(phi * 2 + s.g[0]) + .8 * np.sin(phi * 3 + s.g[1])) * (.72 + .28 * np.cos(phi * 2 + s.g[2]))          # 裙摆一圈上的大褶：n 道，深浅、宽窄不匀；同一条裙子几层布的褶在一处，不打架
    def band(s, v, r, grow=.001, a=0.0, b=2 * math.pi, z=None): return cord(np.vstack([s.ring(q, grow, s.Z(v) if z is None else z) for q in np.linspace(a, b, 41)]), r)          # 绕身子一圈（从 a 到 b）的绳
    def bent(s, P, back=0.0, r=.0085, n=40): t = np.linspace(0, len(P) - 1, n); Q = A(*((s.X(u), back - .03 * i, s.Z(v)) for i, (u, v) in enumerate(P))); return cord(np.stack([np.interp(t, range(len(P)), Q[:, i]) for i in range(3)], 1), r)          # 铁丝胳膊、垂着的线
    def hole(s, at, way, high, wide, r=.007, deep=.05):
        """断口：胳膊该接的地方，一个朝着 way 的椭圆，黑的，一圈亮边，后头鼓着一截肩膀。at：图上哪儿，第三个数是往里几米。"""
        w = unit(A(*way)); a = unit(np.cross(A(0, 0, 1), w)); b = np.cross(w, a); C = A(s.X(at[0]), at[2] if len(at) > 2 else 0, s.Z(at[1])); h = np.linspace(0, 2 * math.pi, 33); R = lambda k, d=0.0: C + w * d + np.cos(h)[:, None] * a * wide * k + np.sin(h)[:, None] * b * high * k; V = np.vstack([R(1)[:-1], C[None] - w * .012]); i = np.arange(32); cap = V, np.c_[i, (i + 1) % 32, np.full(32, 32)]; n = 7; q = np.linspace(0, 1, n); U = np.vstack([R(1 - .10 * x * x, -deep * x)[:-1] for x in q]); k = np.arange(n - 1)[:, None] * 32; j = (i + 1) % 32; F = np.vstack([np.c_[(k + i).ravel(), (k + 32 + i).ravel(), (k + j).ravel()], np.c_[(k + j).ravel(), (k + 32 + i).ravel(), (k + 32 + j).ravel()]]); return [(*cap, '黑'), (*cord(R(1.0, .002), r), '亮'), (U, F, '身')]

    # ---------- 裁法 ----------
    def skirt(s, name, full, flare, long, m, grow, pieces, dye, seed, step=.04, rough=.03, bend=1.2e-4, pleats=24, lean=None, flute=(11, .05), hold=0.0):
        """一层裙摆：一块扇形卷成的筒，腰上抽着褶。full：布比腰长几倍；flare：扇形张开几弧度，越大下摆越宽；lean(t, phi)：离腰 t 米、朝 phi 那边的布往右歪几米；flute：一圈几道大褶、多深；hold：往这个样子收得多紧。"""
        B = s.trunk; a, b = (np.interp(s.waist - HIP, B[:, 0], B[:, i]) + grow for i in (3, 4)); C = 2 * math.pi * math.sqrt((a * a + b * b) / 2) * full; r0 = C / flare; k = flare / (2 * math.pi); n = int(long / step) + 1; t = np.arange(n)[:, None] * step; phi = 2 * math.pi * (np.arange(m)[None] + .5) / m + math.pi; R = (r0 + t) * k; home = np.stack([R * np.sin(phi), -R * np.cos(phi), np.broadcast_to(-(r0 + t) * math.sqrt(1 - k * k), (n, m))], -1)
        from curtain import fold
        f, x, y = fold(full); u = (np.arange(m) + .5) / m * pleats; j = np.floor(u); u = u - j; amp = np.random.default_rng(seed).uniform(.6, 1.3, pleats)[j.astype(int)]; phi0 = 2 * math.pi * (j + np.interp(u, f, x)) / pleats + math.pi; out = np.interp(u, f, y) * 2 * math.pi * a / pleats * amp * .7; top = s.ring(phi0, grow, s.waist - HIP) + np.stack([out * np.sin(phi0), -out * np.cos(phi0), 0 * out], -1)
        X = top[None] + np.stack([t * k * np.sin(phi0), -t * k * np.cos(phi0), np.broadcast_to(-t * math.sqrt(1 - k * k), (n, m))], -1); w = flute[1] * ss(0, 1.3, t) * s.wave(phi0, flute[0]); X[..., 0] += w * np.sin(phi0) + (0 if lean is None else lean(t, phi0)); X[..., 1] -= w * np.cos(phi0); s_ = np.broadcast_to((phi / (2 * math.pi)) % 1, (n, m)); T = np.broadcast_to(t, (n, m)); d = torn(s_, T + HIP, (r0 + T) * flare, pieces, seed, rough); hole = d < -1.5 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + s.O, home=home, wrap=True, hole=hole, bend=bend), d, dye, np.arange(m), top, hold)
    def strip(s, name, at, wide, long, dye, seed, step=.03, tip=.5, bend=3e-5):
        """一条长碎布，从 at（朝哪边、离轴心多远、多高）垂下来。"""
        phi, r, z = at; m = max(int(round(wide / step)) + 1, 3); n = int(long / step) + 1; x = (np.arange(m) - (m - 1) / 2) * step; c, s_ = math.cos(phi), math.sin(phi); top = np.stack([r * s_ + x * c, -r * c + x * s_, np.full(m, z)], -1); t = np.arange(n) * step; X = top[None] + np.stack([0 * t, 0 * t, -t], -1)[:, None]; g = lambda f, q: fbm(np.stack([t * f, 0 * t, 0 * t + q], -1), seed, 3); u = t / long; half = wide / 2 * (1 - .15 * ss(0, .4, u)) * (1 - ss(.45, 1.02, u) ** 1.4) + .004; mid = (tip - .5) * wide * ss(.3, 1, u); rag = min(.045, .22 * wide); L, R = mid - half - rag * g(6, 1.0), mid + half + rag * g(6, 5.0); d = np.minimum(x[None] - L[:, None], R[:, None] - x[None]); d = np.minimum(d, (long - t)[:, None]); hole = d < -1.6 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + s.O, step, hole=hole, bend=bend), d, dye, np.arange(m), top)
    def sash(s, name, mid, half, deep, drop, dye, seed, m=76, n=52, folds=7, tip=.55, lean=.12, hold=.30, point=1.6, fold=1.0, loose=1.0, rag=0.0):
        """裹在胯上兜着的一块：两头收在胯边，当中往下坠，底下是个尖。弧褶照图捏：一道从左胯来、一道从右胯来，过了当中就化进布里，越往下越深。摊平了就是捏好的样子，动起来才当布算。
        mid、half：正对着哪边、往两边各绕多少；deep：当中坠多深；drop：左右两头各占多高；lean：最深的地方偏多少；tip、point：两边比当中短几成、底边多尖（1 是直着收成一个角，2 是圆的）；fold：褶多深；loose：离身子多松；hold：往捏好的样子收得多紧；rag：底边撕得多毛，米。"""
        W_ = s.waist; g = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(-1, 1, m), np.linspace(0, 1, n)); phi = mid + u * half; e = np.abs(np.clip((u - lean) / (1 - lean * np.sign(u - lean)), -1, 1)); hang = 1 - e ** 1.75; z = W_ + .012 - (drop[0] * (1 - u) / 2 + drop[1] * (1 + u) / 2) * v - deep * v ** .72 * hang; q = v + .035 * fbm(np.stack([u * 1.6, v * 2.0, 0 * u], -1), seed, 2); lift = 0 * u
        for k in range(folds):          # 一道褶：正面缓、底下陡，像水波
            at = ((k + .55) / folds) ** .92 + g.uniform(-.02, .02); side = 1 if (k + seed) % 2 else -1; at = at + g.uniform(-.045, .045); wide_ = g.uniform(.45, .85); d = (q - at - g.uniform(.10, .20) * side * u * (1 - .6 * v)) * folds; w = np.where(d < 0, np.exp(-(d / wide_) ** 2), np.exp(-(d / (.62 * wide_)) ** 2)); lift = lift + w * (.030 + .022 * at) * g.uniform(.45, 1.35) * (.18 + .82 * ss(-.75, .25, -side * u)) * (.25 + .75 * hang)
        t_ = np.maximum(W_ - HIP - z, 0); out = .007 + .011 * ss(0, .12, v) + np.maximum(.056 * loose * ss(.05, .42, v), .052 + .20 * t_ - np.maximum(W_ - HIP - np.maximum(z, W_ - .40), 0) * .05) * ss(.05, .42, v) + fold * lift * ss(0, .10, v)
        X = s.ring(phi, 0, np.maximum(z, W_ - .40)); X += np.stack([out * np.sin(phi), -out * np.cos(phi), 0 * out], -1); X[..., 2] = z; t = v * (deep + .2); wide = (deep + .2) * (1 - tip * np.abs(u - lean) ** point) - .015 + .05 * fbm(np.stack([u * 3.5, 0 * u + 2, 0 * u], -1), seed + 1, 3) + rag * fbm(np.stack([u * 13, 0 * u + 5, v * 3], -1), seed + 2, 2); d = wide - t; hole = d < -.03; hole[0] = False; hole[:, [0, -1]] = False; i = np.arange(n) * m; return Layer(name, cloth.Panel(X + s.O, home=X, hole=hole, bend=2e-6, shear=1e-7), d, dye, np.r_[np.arange(m), i[1:], i[1:] + m - 1], np.vstack([X[0], X[1:, 0], X[1:, -1]]), hold * (1 - ss(.60, 1.0, v)) + .010)
    def flap(s, name, a, b, wide, long, corner, dye, seed, step=.035, grow=.014, short=.5, round_=.8, rough=1.0, flute=(0, 0), hold=0.0, out=.24, clear=.05, cuts=()):
        """腰侧搭下来的一片：上头从 a 到 b 抽着褶钉在腰上，压着前兜的两头；下头斜着撕，一个角最长。corner：角在几成；short：两边是最长的几成；round_：越大底边越圆；flute：几道褶、多深；hold：往捏好的样子收得多紧；out：往下一米往外撇几米，撇得少、布又宽，自己就起褶；clear：离里头的裙摆让开几米；cuts：从底边往上豁的口子，(在几成, 多深, 底下半边多宽)，不豁就是一整块板。"""
        m = max(int(wide / step) + 1, 8); n = int(long / step) + 1; u = np.linspace(0, 1, m); t = np.arange(n) * step; phi = a + (b - a) * u; top = s.ring(phi, grow + .008 * np.sin(u * math.pi * 7), s.waist - .005); L0 = np.linalg.norm(np.diff(top, axis=0), axis=1).sum() * 1.35; w = L0 + (wide - L0) * ss(0, .8, t / long)[:, None]; home = np.stack([(u - .5) * w, 0 * w * u, np.broadcast_to(-t[:, None], (n, m))], -1); X = top[None] + np.stack([out * t[:, None] * np.sin(phi), -out * t[:, None] * np.cos(phi), np.broadcast_to(-.97 * t[:, None], (n, m))], -1); q_ = clear * ss(0, .6, t)[:, None] + flute[1] * ss(0, .7 * long, t)[:, None] * np.cos(2 * math.pi * flute[0] * u + 1.6 * np.sin(u * 5 + s.g[3])); X[..., 0] += q_ * np.sin(phi); X[..., 1] -= q_ * np.cos(phi)
        g = lambda f, q: fbm(np.stack([np.broadcast_to(u * wide * f, (n, m)), np.broadcast_to(t[:, None] * f, (n, m)), np.full((n, m), float(q))], -1), seed + q, 3); end = long * (1 - (1 - short) * np.where(u < corner, (corner - u) / max(corner, 1e-6), (u - corner) / max(1 - corner, 1e-6)) ** round_); d = np.minimum(np.minimum(u * w, (1 - u) * w) + .01, (end - t[:, None]) * .7) + rough * (.022 * g(5, 0) + .016 * g(14, 3))
        for at, deep, half in cuts: y = t[:, None] - (np.interp(at, u, end) - deep); x = np.abs((u - at) * w + .05 * g(3, 7 + int(at * 50))); d = np.minimum(d, np.where(y < 0, np.hypot(x, y), x - half * np.clip(y / deep, 0, 1) ** .8))
        d = np.where(t[:, None] < .08, np.maximum(d, .02), d); hole = d < -1.5 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + s.O, home=home, hole=hole, bend=2e-5), d, dye, np.arange(m), top, hold)
    def sleeve(s, name, P, r, dye, seed, m=24, step=.035, rough=.03, hold=.004, end=.06, sheer=0.0):
        """一只空袖子：照着图上当中那根线 P 走，r 是一路上的半径（米）。上头那一圈钉在肩上，袖口撕着；hold 让它还鼓着。"""
        C = A(*((s.X(q[0]), q[2] if len(q) > 2 else 0, s.Z(q[1])) for q in P)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = int(l[-1] / step) + 1; t = np.linspace(0, l[-1], n); C = np.stack([g1(np.interp(t, l, C[:, i]), 1.2, mode='nearest') for i in range(3)], 1); T = unit(np.gradient(C, axis=0)); a = unit(np.cross(T, A(0, 1, 0))); b = np.cross(T, a); h = 2 * math.pi * np.arange(m) / m; R = np.interp(t / l[-1], np.linspace(0, 1, len(r)), r); f = fbm(np.stack([np.broadcast_to(np.cos(h) * 1.5, (n, m)), np.broadcast_to(np.sin(h) * 1.5, (n, m)), np.broadcast_to(t[:, None] * 5, (n, m))], -1), seed, 3); g = R[:, None] * (1 + .16 * f * ss(.02, .15, t)[:, None]); X = C[:, None] + g[..., None] * (np.cos(h)[None, :, None] * a[:, None] + np.sin(h)[None, :, None] * b[:, None]); d = l[-1] - t[:, None] - end * (.5 + .5 * np.cos(h * 2 + seed)) + rough * 2 * f; hole = d < -1.5 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + s.O, home=X, wrap=True, hole=hole, bend=1e-6, shear=1e-7), np.broadcast_to(d, (n, m)), dye, np.arange(m), X[0], hold, sheer)
    def sheet(s, name, X, d, dye, pin, hold, bend=1e-5, sheer=0.0):
        """直接给形状的一片（拖出去的纱）：X 每个点在哪，d 离撕口多远，pin 哪几个点钉着。"""
        return Layer(name, cloth.Panel(X + s.O, home=X, hole=d < -.12, bend=bend), d, dye, pin, X.reshape(-1, 3)[pin], hold, sheer)


# ---------- 转 ----------
START, BRAKE = 1.2, 1.6          # 起来、刹住各用几秒
class Spin:
    """turn 秒一圈（十分之一秒的整倍数，几个时刻才都落在存的那一格上，一圈圈接得上）；way：朝哪边转。
    起：转满第一圈；转：再一圈，可以来回放；停：最后一圈里刹住，再荡一会儿。"""
    def __init__(s, turn=2.8, way=1, rest=3.0): s.turn, s.way, s.fast = turn, way, 2 * math.pi / turn; s.T1 = turn + START / 2; s.T2 = s.T1 + turn; s.T3 = s.T2 + turn + BRAKE / 2; s.end = s.T3 + rest
    def __call__(s, t):
        """第 t 秒转到几弧度：起 1 圈、转 1 圈、停 1 圈。"""
        f = lambda u: u * u * u * (1 - u / 2)          # ss 的积分
        if t < START: return s.way * s.fast * START * f(t / START)
        if t < s.T3 - BRAKE: return s.way * s.fast * (t - START / 2)
        u = min((t - (s.T3 - BRAKE)) / BRAKE, 1); return s.way * (6 * math.pi - s.fast * BRAKE * f(1 - u))
def spun(P, a): c, s = math.cos(a), math.sin(a); return np.stack([c * P[..., 0] - s * P[..., 1], s * P[..., 0] + c * P[..., 1], P[..., 2]], -1)          # 绕轴心转


def run(d, L, how, spin=True, every=EVERY, log_=True):
    """d：人台，L：一层层的布，how：怎么转。返回 (布, [(秒, 角度, 全部点)…])。"""
    t0 = time.time(); pin = []; at = []; c = cloth.Cloth([q.panel for q in L], thick=.0155, reach=.027, subs=16, air=3.0, slip=.6, fast=9, cling=.12, rub=.3); [(pin.append(q.panel.at + q.pin), at.append(q.at)) for q in L]; pin, at = np.concatenate(pin), np.vstack(at); B = d.trunk; c.solid(np.c_[B[:, :3], B[:, 3:] + .008], d.axis[:2]); c.hold(pin, at + d.O); c.hug[:] = np.concatenate([q.hug.ravel() for q in L]); c.shape[:] = c.x - d.O; print('裙' + d.name, len(c.x), '个点', int((c.w > 0).sum()), '个在动', flush=True); c.set.slip = 3.0
    for i in range(190): c.set.slip = 3.0 - 2.4 * ss(80, 170, i); c.go()
    log = [(0.0, 0.0, c.x.copy())]
    if spin:
        for i in range(int(round(how.end * FPS))):
            t = (i + 1) / FPS; a = how(t); c.go(spun(at, a) + d.O, turn=a)
            if (i + 1) % every == 0: log.append((t, a, c.x.copy()))
    print('裙' + d.name, '算完', round(time.time() - t0, 1), 's', flush=True); return c, log


def make(name, step=.04, spin=True):
    import pattern
    d, L, how = pattern.cut(name, step); c, log = run(d, L, how, spin)
    np.savez(f'{cloth.HOME}/裙{name}.npz', 秒=np.array([q[0] for q in log]), 角=np.array([q[1] for q in log]), P=np.array([q[2] for q in log], np.float32), 面=np.vstack([q.panel.tris() + q.panel.at for q in L]), 离=np.concatenate([q.away.ravel() for q in L]).astype(np.float32), 层=np.concatenate([np.full(q.away.size, i) for i, q in enumerate(L)]), 名=np.array([q.name for q in L]), 色=np.array([q.dye for q in L]), 薄=np.concatenate([q.sheer.ravel() for q in L]).astype(np.float32), 边=c.side, 轴=d.axis, 布上=np.concatenate([q.on.reshape(-1, 2) + [i * .7, i * 1.3] for i, q in enumerate(L)]))


if __name__ == '__main__':
    for n in [q for q in sys.argv[1:] if q[0] in 'ABCDEFG']: make(n, next((float(q) / 100 for q in sys.argv[1:] if q[0].isdigit()), .085 if n in 'FG' else .04), '停' not in sys.argv)
