"""雕花和小件，都从一朵烛焰变出来：焰叶、檐上立着的一排小焰、檐下挂着的一排倒焰、珠串、小柱、墙上的盲窗格、音管。
局部坐标：x 往右，z 往上，正面朝 -y。单位米。"""
import math, numpy as np
import plan as p, kit as k
from kit import M, A, unit, rng, ss, noise1, sweep, tube, lathe, circle, flame, flame_arch, rim, offset, resample, curve
UP = A(0, 0, 1)


def shell(X):
    """一圈圈的截面 (n, q, 3) 连成面，两头收口。每圈从上往下看是逆时针。"""
    X = np.asarray(X, float); n, q = X.shape[:2]; i = np.arange(n - 1)[:, None]; j = np.arange(q)[None]; j2 = (j + 1) % q; g = M().add(X.reshape(-1, 3), np.stack([i * q + j, i * q + j2, (i + 1) * q + j2, (i + 1) * q + j], -1).reshape(-1, 4)); a = np.arange(q)
    for r, rev in ((0, True), (n - 1, False)): T = np.stack([a, (a + 1) % q, np.full(q, q)], 1); g.add(np.vstack([X[r], X[r].mean(0)]), T[:, ::-1] if rev else T)
    return g


def leaf(w, h, curl=.55, n=9, th=.16, droop=.25):
    """一片焰叶：当中一道脊，两边凹下去，梢头往前翻。底在原点。"""
    t = np.linspace(0, 1, n); f = np.sqrt(np.clip(t, .06, 1)) * (1 - t) ** .75; f = np.maximum(f / f.max(), .02) * w / 2; y = -curl * w * (.10 * t + .90 * t ** 2.6); z = h * (t - droop * np.clip(t - .55, 0, 1) ** 2 / .45); d = th * w * (1 - .55 * t); s = np.linspace(-1, 1, 7); e = np.interp(np.abs(s), [0, .34, .7, 1], [-1.15, .10, .22, -.12])
    F = np.stack([f[:, None] * s, y[:, None] + d[:, None] * e, np.repeat(z[:, None], 7, 1)], -1); b = np.array([.55, 0, -.55]); B = np.stack([f[:, None] * b, np.repeat((y + d * .75)[:, None], 3, 1), np.repeat(z[:, None], 3, 1)], -1); return shell(np.concatenate([F, B], 1))


def spike(w, h, th=.42, n=7):
    """一朵实心的小焰，四道棱。底在原点。"""
    t = np.r_[0, .06, np.linspace(.18, 1, n - 2)]; f = np.sqrt(np.clip(t, .02, 1)) * (1 - t) ** .9; f = np.maximum(f / f.max(), .015) * w / 2; f[0] = w * .12; o = 0 * t; return shell(np.stack([np.stack([o, -f * th * 2, t * h], -1), np.stack([f, o, t * h], -1), np.stack([o, f * th * 2, t * h], -1), np.stack([-f, o, t * h], -1)], 1))


def ball(r, n=8): a = np.linspace(-math.pi / 2, math.pi / 2, 6)[1:-1]; return lathe(np.c_[r * np.cos(a), r * np.sin(a)], n)


def spots(P, step, closed=False, ends=.5):
    """沿折线隔 step 取一个点：(点, 走向, 走了几成)。"""
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(1, round(s[-1] / step)); q = (np.arange(n) + (0 if closed else ends)) * s[-1] / n; g = lambda x: np.stack([np.interp(x, s, P[:, i]) for i in range(3)], -1); e = s[-1] * .01; T = unit(g(np.clip(q + e, 0, s[-1])) - g(np.clip(q - e, 0, s[-1]))); return g(q), T, q / s[-1]


def out_of(T, side): return unit(np.cross(T, UP)) * side


def crest(P, step, h, w=None, side=1, closed=False, alt=.62):
    """檐上立着的一排小焰，一高一矮，矮的旁边一颗珠。side：正面在走向的右手边（1）还是左手边（-1）。"""
    m = M(); w = step * .62 if w is None else w; Q, T, _ = spots(P, step, closed); a, b = spike(w, h), spike(w * .72, h * alt)
    for i, (o, t) in enumerate(zip(Q, T)): n = out_of(t, side); m.put(b if i % 2 else a, k.frame(o, t * side, -n, UP))
    return m


def beads(P, step, r, closed=False):
    m = M(); b = ball(r, 7); [m.put(b, k.move(o)) for o in spots(P, step, closed)[0]]; return m


def lace(P, step, L, r=.022, side=1, closed=False, w=None, inner=True):
    """檐下挂着的一排倒焰：细骨弯的轮廓，里头一滴，尖上一颗珠。L：多长，可以是 (走了几成) 的函数。"""
    m = M(); w = step * .96 if w is None else w; Q, T, q = spots(P, step, closed); b = ball(r * 1.9, 7)
    for o, t, u in zip(Q, T, q):
        l = L(u) if callable(L) else L; n = out_of(t, side); F = k.frame(o, t * side, -n, -UP); m.put(rim(resample(flame(w, l, 9), max(.05, l / 9)), r, 0, 6), F); m.put(b, k.move(o - UP * (l + r)))
        if inner: m.put(spike(w * .34, l * .46), k.frame(o - UP * l * .16, t * side, -n, -UP))
    return m


def colonnette(h, r, n=10, leaves=6, ring=True):
    """一根小柱：座、身、腰上一道箍、焰叶柱头。立在原点。"""
    c = h - 3.6 * r; mid = [(r, h * .5 - .5 * r), (r * 1.32, h * .5 - .3 * r), (r * 1.32, h * .5 + .3 * r), (r, h * .5 + .5 * r)] if ring else []; m = lathe([(r * 1.95, 0), (r * 1.95, r * .6), (r * 1.55, r * .8), (r * 1.72, r * 1.1), (r * 1.55, r * 1.4), (r * 1.12, r * 1.6), (r, r * 2.0)] + mid + [(r * .97, c), (r * 1.3, c + .1 * r), (r * 1.3, c + .45 * r), (r * 1.0, c + .6 * r), (r * 1.12, c + 1.6 * r), (r * 1.62, c + 2.7 * r), (r * 1.95, c + 2.9 * r), (r * 1.95, h - .1 * r), (r * 1.75, h)], n)
    if leaves: q = leaf(r * 1.35, r * 2.5, .5, 7); [m.put(q, k.frame((r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), c + .5 * r), A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), UP)) for a in np.arange(leaves) * 2 * math.pi / leaves - math.pi / 2]
    return m


def stack(w, z0, z1, m=None, r=.026, y=0.0, x=0.0, drop=True, n=6):
    """一串往上叠的烛焰，一朵的尖顶着上一朵的底，里头各一滴。"""
    g = M(); m = m or max(1, round((z1 - z0) / (w * 2.1))); e = (z1 - z0) / m
    for i in range(m):
        g.put(rim(resample(flame(w, e * 1.0, 11, (x, z0 + e * i)), max(.05, e / 12)), r, y, n))
        if drop: g.put(spike(w * .30, e * .40), k.move((x, y, z0 + e * (i + .22))))
        if i: g.put(ball(r * 2.0, 7), k.move((x, y, z0 + e * i)))
    return g


def blind(w, z0, zs, zt, y=0.0, x=0.0, r=.05):
    """墙上的盲窗格：外头一道焰尖拱，里头一串叠焰，两边肩上各一小朵。"""
    g = M(); O = flame_arch(w, z0, zs, zt, 14, x); g.put(rim(resample(O, .16), r, y, 8)); I = flame_arch(w - r * 4.6, z0 + r * 2.3, zs, zt - r * 6, 14, x); g.put(rim(resample(I, .16), r * .45, y - r * .2, 6)); g.put(stack(w * .56, z0 + r * 3, zs + (zt - zs) * .50, None, r * .55, y, x)); return g


# ---------- 音管 ----------
def pipe(r, z0, z1, n=14, chase=0, seed=0, rich=True):
    """一根音管。正面朝 -y。脚收成尖，往上一道横口，口的上下各压平一片桂叶形的唇，唇边一道细棱，口两旁有耳；身上有箍。
    chase：1 身上錾一串叠焰，2 錾斜着绕上去的线，0 素的。返回网格，黑口也在里头（深浅直接写进去）。"""
    f = max(r * 3.0, .55); zm = z0 + f; cut = r * .46; h1, h2, w0 = r * 2.6, min(r * 2.1, f * .82), .80 * r; lip = lambda t: w0 * (1 - np.clip(t, 0, 1)) ** .60 * (1 + .32 * np.clip(t, 0, 1)); eps = .012 * r; body = lambda z: np.interp(z, [z0, z0 + f * .10, zm - f * .04, zm, z1 - r * .34, z1 - r * .22, z1 - r * .06, z1], [r * .17, r * .26, r * .985, r, r, r * 1.06, r * 1.06, r * .98])
    rows = [(z0, 0, 0), (z0 + f * .06, 0, 0), (zm - h2 * 1.02, 0, 0)] + [(zm - h2 * (1 - q), 1, 1 - q) for q in (.12, .30, .52, .76, 1.0)] + [(zm, 2, 0), (zm + cut, 2, 0)] + [(zm + cut + h1 * q, 1, q) for q in (0, .22, .44, .64, .80, .92)] + [(zm + cut + h1 * 1.01, 0, 0)]; top = zm + cut + h1; m_ = max(2, round((z1 - top) / 1.6)); rows += [(top + (z1 - r * .34 - top) * i / m_, 0, 0) for i in range(1, m_ + 1)] + [(z, 0, 0) for z in (z1 - r * .22, z1 - r * .06, z1)]
    k1 = 5; s = np.linspace(-1, 1, k1); X, C = [], []
    for z, kd, t in rows:
        R = float(body(z)); hw = min({0: eps, 1: float(lip(t)), 2: w0}[kd], R * .92); th = math.asin(hw / R); a = np.linspace(th, 2 * math.pi - th, n + 2)[1:-1]; yf = -R * math.cos(th); yf = -R * .30 if kd == 2 else yf; F = np.c_[s * hw, np.full(k1, yf), np.full(k1, z)]; F[1:-1, 1] += (.05 * R if kd == 1 else 0); X.append(np.vstack([F, np.c_[R * np.sin(a), -R * np.cos(a), np.full(n, z)]])); c = np.ones(k1 + n); c[:k1] = {0: 1, 1: 1.0, 2: .05}[kd]; C.append(c)
    X = np.array(X); g = shell(X); g.C[0] = np.concatenate(C)
    for q0, q1, zf in ((0, 1, lambda t: zm + cut + h1 * t), (0, 1, lambda t: zm - h2 * t)):               # 唇边的棱
        t = np.linspace(0, 1, 9); hw = np.maximum(lip(t), eps); z = zf(t); R = body(z); hw = np.minimum(hw, R * .92); y = -np.sqrt(np.maximum(R ** 2 - hw ** 2, 1e-6)) - r * .012; P = np.vstack([np.c_[hw, y, z], np.c_[-hw, y, z][::-1][1:]]); g.put(tube(P, r * .035, 5, up=(0, -1, 0)))
    if rich:
        e = r * .055
        for q in (-1, 1): y = -math.sqrt(r * r - w0 * w0); g.put(k.box((q * w0 - e, y - r * .26, zm - cut * .5), (q * w0 + e, y + r * .05, zm + cut * 1.5), e * .5))                               # 耳
        for z in ([zm + cut + h1 * 1.25] + [z for z in np.arange(zm + 4.4, z1 - 1.6, 4.1)] + [z1 - r * 1.2]): g.put(lathe([(r * .99, -r * .20), (r * 1.05, -r * .17), (r * 1.05, -r * .07), (r * 1.10, 0), (r * 1.05, r * .07), (r * 1.05, r * .17), (r * .99, r * .20)], n + 4, close=True), k.move((0, 0, z)))
    wrap = lambda x, z, e: np.c_[(r + e) * np.sin(x / r), -(r + e) * np.cos(x / r), z]
    if chase == 1:
        a, b = zm + cut + h1 * 1.42, z1 - r * 1.6; m = max(1, round((b - a) / (r * 3.9))); e = (b - a) / m
        for i in range(m):
            for w, u0, u1, q in ((r * 1.46, .02, .98, .020), (r * .80, .14, .72, .013)): L = resample(flame(w, e * (u1 - u0), 13, (0, a + e * (i + u0))), e / 15); P = wrap(L[:, 0], L[:, 1], .004); g.put(sweep(P, circle(q, 5), up=unit(P * [1, 1, 0]), closed=True))
    elif chase == 2:
        a, b = zm + cut + h1 * 1.42, z1 - r * 1.6; t = np.linspace(0, 1, int((b - a) / (r * .30)))
        for j in range(3): ph = 2 * math.pi * j / 3; x = r * (ph + (b - a) * t / (r * 1.9)); P = wrap(x, a + (b - a) * t, .003); g.put(sweep(P, circle(.015, 5), up=unit(P * [1, 1, 0])))
    return g


if __name__ == '__main__':
    for n, m in dict(leaf=leaf(.3, .8), spike=spike(.2, .5), lace=lace(A([0, 0, 0], [3, 0, 0]), .4, .8), col=colonnette(2.4, .09), pipe=pipe(.5, 14, 30, 16, 1), pipe2=pipe(.3, 13, 24, 14, 2)).items(): V, Q, T, _ = m.arrays(); print(n, len(V), len(Q) * 2 + len(T), V.min(0).round(2), V.max(0).round(2))
