"""碎布库：真的按布模拟出来的二十来块碎布，布山、挂条、雕像脚下的布台都拿它们一块块摆。
每块自己的坐标：米，挂着的原点在钉住的地方，朝镜头是 -y，往下是 -z；摊着的原点在底下正中。
  尖 cone：被一根线拎住一点吊起来，收成一个尖，褶子从尖上往下散开；条是它的窄长版      帘 curtain：上边攒成一道横褶挂着，底下一排碎角
  卷 roll：横着攒成一条，搁在阶沿上，两头耷拉下来      堆 pile：几条压在一起，扔在地上的一摊
用法：cloths.py 某.png      把整个库排成一张图看"""
import math, os, pickle, sys, multiprocessing as mp, numpy as np
import plan as p, kit as k, sdfkit as sk
from plan import A, Part
from kit import M, rng, ss, noise1, unit
FILE = f'{k.WORK}/cloths.pkl'
wrap = lambda f, D, lo, h: (np.transpose(f(np.stack(np.meshgrid(*[lo[i] + np.arange(int(math.ceil(D[i] / h)) + 1) * h for i in range(3)], indexing='ij'), -1)), (2, 1, 0)).copy(), A(*lo), h)      # 距离函数铺成格子给布碰


def folds(q, v, n, seed, wander=.5):
    """不匀的深褶，-1..1：一道宽一道窄，有的往下并成一道；峰比谷圆。q 沿着布边 0..1，v 是离顶多远（米）。"""
    a = q * n + wander * noise1(v * .9 + q * 2.3, seed + 11) + .35 * noise1(q * n * .45, seed + 12); w = np.sin(math.tau * a); w = np.sign(w) * np.abs(w) ** .8; return .80 * w + .30 * noise1(a * 2.9 + .6 * noise1(v * 1.6, seed + 13), seed + 14)


def ragged(L, g, zig, n=90, tips=(3, 6)):
    """碎布下边：长短不齐，拖着几个尖角，再加细毛边。返回 u(0..1) 上的长度。"""
    u = np.linspace(0, 1, n); m = int(g.integers(*tips)); x = (np.arange(m) + g.uniform(.2, .8, m)) / m; X = np.sort(np.r_[0, x, (x[1:] + x[:-1]) / 2, 1]); l = np.where(np.isin(X, x), 1 - zig * g.uniform(0, .35, len(X)), 1 - zig * g.uniform(.55, 1.2, len(X))); s = int(g.integers(1 << 20)); return u, L * (np.interp(u, X, l) + .020 * noise1(u * 14, s) + .012 * noise1(u * 47, s + 1))


def cone(seed, L, sheet=2.6, half=11, n=9, cover=1.55, h=.028, zig=.35, tips=(4, 7), hold=.62, frames=80, floor=None):
    """拎着一点吊起来的布。sheet：裁片张开多少弧度；half：垂下来撑开多少度；cover：绕着轴围几个 π（背面埋在山里，不做）；floor：离尖多深是地，拖着的铺开。"""
    g = rng(seed); u, l = ragged(L, g, zig, tips=tips); f = (u - .5) * sheet; v0 = .05; s0, s1 = np.linspace(v0, l[0], 26)[:-1], np.linspace(l[-1], v0, 26)[1:]; e = lambda s, i: .020 * noise1(s * 9, seed + i) * ss(.1, .4, s)
    P = np.vstack([np.c_[s0, f[0] + e(s0, 3)], np.c_[l, f], np.c_[s1, f[-1] + e(s1, 4)], np.c_[np.full(3, v0), np.linspace(f[-1], f[0], 5)[1:-1]]]); UV, T = k.cut(np.c_[P[:, 0] * np.cos(P[:, 1]), P[:, 0] * np.sin(P[:, 1])], (), h, .75); v = np.hypot(*UV.T); q = np.arctan2(UV[:, 1], UV[:, 0]) / sheet + .5
    t = math.tan(math.radians(half)); r = .022 + v * t * (.75 + .25 * ss(.2, .9 * L, v)); full = sheet * v / np.maximum(cover * math.pi * r, 1e-6); am = np.minimum(np.minimum(v * sheet / n * .24 * np.sqrt(np.clip(1 - 1 / np.maximum(full, 1.02) ** 2, 0, 1)), r * .85 + .01), .20); w = folds(q, v, n, seed); th = (q - .5) * cover * math.pi; rr = np.maximum(r + am * w, .006); z = -v * math.cos(math.radians(half)) * .985
    X = np.stack([rr * np.sin(th), -rr * np.cos(th), z], 1); lo = (-1.2, -1.2, -L - .3); sd = wrap(lambda G: (np.hypot(G[..., 0], G[..., 1]) - np.maximum(-G[..., 2] * t * hold - .015, 0)) * .92, (2.4, 2.4, L + .4), lo, .05); c = k.Cloth(); c.add(UV, T, X, bend=.12, dens=.22, shape='褶'); pin = np.flatnonzero(v < v0 + h * .7); c.pin(pin, X[pin]); i = np.flatnonzero(v > v0 + h); c.tether(i, np.full(len(i), pin[0]), v[i] * 1.02 + .02)
    return c.run(frames=frames, sub=12, thick=h * .5, self_every=3, damp=2.0, sdf=sd, col=.012, col_mu=.5, floor=-floor if floor else -1e3, floor_mu=.8)[0], T


def curtain(seed, W, L, n=9, full=2.1, a=82, bump=.09, h=.028, zig=.34, sag=.10, hooks=(), frames=80):
    """上边攒着横挂的一片。W：挂好以后多宽；full：布是它的几倍宽；hooks：只在这几处（0..1）钩住，当中自己坠下去。"""
    g = rng(seed); u, l = ragged(L, g, zig, tips=(4, 8)); F = W * full; s0 = np.linspace(0, l[0], 26)[:-1]; s1 = np.linspace(l[-1], 0, 26)[1:]; e = lambda s, i: .03 * noise1(s * 5, seed + i); O = np.vstack([np.c_[-F / 2 + e(s0, 3), -s0], np.c_[(u - .5) * F, -l], np.c_[F / 2 + e(s1, 4), -s1], np.c_[np.linspace(F / 2, -F / 2, 40)[1:-1], 0 * np.zeros(38)]]); UV, T = k.cut(O, (), h, .75); v = -UV[:, 1]; q = UV[:, 0] / F + .5
    al = math.radians(a); N = A(0, -math.sin(al), math.cos(al)); D = A(0, -math.cos(al), -math.sin(al)); wide = W * (1 + .10 * ss(.2, L, v)); am = wide * full / n * .24 * (1 - 1 / full ** 2) ** .5 * (.55 + .45 * ss(0, .35, v)); w = folds(q, v, n, seed, .9); x = (q - .5) * wide + .03 * noise1(v * 2 + q * 5, seed + 21) * ss(0, .3, v); H = A(*(hooks or (0, 1))); i = np.clip(np.searchsorted(H, q) - 1, 0, len(H) - 2); t = np.clip((q - H[i]) / (H[i + 1] - H[i]), 0, 1); top = -sag * 4 * t * (1 - t) + .05 * noise1(q * 6, seed + 22)
    X = np.outer(x, A(1, 0, 0)) + np.outer(v * .985, D) + np.outer(.03 + bump * .8 + am * (1 + w), N) + np.outer(top, A(0, 0, 1)); g2 = rng(seed + 5); B = [(g2.uniform(-W / 2, W / 2), g2.uniform(.1, L), g2.uniform(.14, .34), g2.uniform(.5, 1.2)) for _ in range(8)]
    def solid(G): d = G @ N; s = G @ D; H = np.zeros(d.shape); [np.maximum(H, bump * b * np.exp(-((G[..., 0] - x0) ** 2 + (s - y0) ** 2) / r ** 2), out=H) for x0, y0, r, b in B]; return (d - H) * .9
    lo = (-W * .75 - .2, -1.0, -L - .4); sd = wrap(solid, (W * 1.5 + .4, 1.5, L + .8), lo, .05); c = k.Cloth(); c.add(UV, T, X, bend=.03, dens=.22, shape='褶'); pin = np.flatnonzero((v < h * .5) & ((np.abs(q[:, None] - H[None]).min(1) < .035) if len(hooks) else True)); c.pin(pin, X[pin]); i = np.flatnonzero(v > h); j = pin[np.argmin(np.abs(q[pin][None] - q[i][:, None]), 1)]; c.tether(i, j, np.hypot(v[i], (q[i] - q[j]) * F) * 1.02 + .015)
    return c.run(frames=frames, sub=12, thick=h * .5, self_every=3, damp=2.0, sdf=sd, col=.012, col_mu=.6)[0], T


def shell(X):
    """一圈的格子接上缝，变成点和三角。"""
    V, Q, T, _ = k.weld(k.grid(X)).arrays(); return V, np.vstack([T.reshape(-1, 3), Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])[:, ::-1]


def roll(seed, span, r, n=5, twist=1.2, drop=.35, m=80, c=64):
    """横着攒成一条的布：褶子顺着长、慢慢拧过去，两头散开耷拉下来。这种软塌塌的厚褶模拟出来像揉皱的纸，所以是直接捏的。"""
    g = rng(seed); t = np.linspace(-1, 1, m); a = np.linspace(0, math.tau, c + 1); R = r * (1 - .55 * ss(.55, 1, np.abs(t))) * (1 + .22 * noise1(t * 2.3, seed)); x = t * span / 2; y = -.05 + .11 * noise1(t * 1.7, seed + 1); z = r * .55 + .55 * r * noise1(t * 2.3, seed + 2) - drop * ss(.62, 1.05, np.abs(t)) ** 1.5 * np.where(t < 0, g.uniform(.5, 1), g.uniform(.5, 1)); T_, F = np.meshgrid(t, a, indexing='ij')
    ph = F * n / math.tau + twist * T_ + .55 * noise1(T_ * 1.6 + np.cos(F) * .7, seed + 3) + .30 * noise1(T_ * 4.1 + np.sin(F) * 1.1, seed + 4); w = 1 - np.abs(2 * (ph - np.floor(ph)) - 1) ** 1.7; w2 = 1 - np.abs(2 * (2.3 * ph + .4 * T_ - np.floor(2.3 * ph + .4 * T_)) - 1); w2 = w2 * ss(0, .12, np.minimum(F, math.tau - F) / math.tau); w = w * 1.0 + .22 * w2 * w; rr = R[:, None] * (.52 + .62 * w); rr[:, -1] = rr[:, 0]
    X = np.stack([x[:, None] + .10 * r * noise1(F * 1.3 + T_ * 6, seed + 6) * np.sin(F / 2), y[:, None] - rr * np.cos(F) * 1.15, z[:, None] + rr * np.sin(F) * (.80 + .20 * (np.sin(F) < 0))], -1); X[:, -1] = X[:, 0]; return shell(X)


def pile(seed, w, n=5, r=.13, flat=.62):
    """软软堆在地上的一摊：几条攒着的布横七竖八压在一起，两头搭到地上。"""
    g = rng(seed); V, T, o = [], [], 0
    for i in range(n):
        q = r * g.uniform(.75, 1.25); X, F = roll(seed * 10 + i, w * g.uniform(.62, 1.0), q, n=int(g.integers(4, 7)), twist=g.uniform(-1.6, 1.6), drop=.10 + .5 * i / n * r, m=44, c=48); X = X * A(1, 1.25, flat); a = g.uniform(-.7, .7) + math.pi * .55 * (i % 2) * g.choice([-1, 1]); c, s = math.cos(a), math.sin(a); X = X @ A((c, s, 0), (-s, c, 0), (0, 0, 1)) + A(g.uniform(-.16, .16) * w, g.uniform(-.16, .16) * w, r * .55 * i / n * 1.6 - .03); X[:, 2] = np.where(X[:, 2] < .02, .02 * np.exp((X[:, 2] - .02) * 6) - .01, X[:, 2]); V.append(X); T.append(F + o); o += len(X)
    return np.vstack(V), np.vstack(T)


# 名字: (怎么做, 参数)
SPEC = dict(
    尖1=(cone, dict(seed=1, L=1.75, sheet=2.5, half=11, n=9)), 尖2=(cone, dict(seed=2, L=1.50, sheet=2.9, half=15, n=10, zig=.45)), 尖3=(cone, dict(seed=3, L=2.05, sheet=2.1, half=9, n=8, zig=.42)), 尖4=(cone, dict(seed=4, L=1.35, sheet=3.2, half=19, n=11, zig=.30)), 尖5=(cone, dict(seed=5, L=1.85, sheet=2.7, half=13, n=10, zig=.5)), 尖6=(cone, dict(seed=6, L=1.60, sheet=3.0, half=17, n=9, zig=.38)),
    拖1=(cone, dict(seed=7, L=2.05, sheet=2.6, half=13, n=9, floor=1.55, zig=.25)), 拖2=(cone, dict(seed=8, L=1.80, sheet=3.0, half=17, n=10, floor=1.28, zig=.30)),
    高1=(cone, dict(seed=61, L=3.5, sheet=1.75, half=8.5, n=11, cover=1.5, h=.044, zig=.30, tips=(5, 8))), 高2=(cone, dict(seed=62, L=3.2, sheet=2.1, half=11, n=12, cover=1.5, h=.044, zig=.36, tips=(5, 8))), 高3=(cone, dict(seed=63, L=3.8, sheet=1.45, half=7, n=9, cover=1.5, h=.044, zig=.42, tips=(4, 7))), 高4=(cone, dict(seed=64, L=2.9, sheet=2.4, half=14, n=13, cover=1.5, h=.044, zig=.34, tips=(5, 9))),
    幕1=(curtain, dict(seed=71, W=1.7, L=2.3, n=12, full=1.9, h=.042, sag=.22, hooks=(.02, .30, .62, .98), zig=.30, bump=.14)), 幕2=(curtain, dict(seed=72, W=1.4, L=2.7, n=10, full=2.0, h=.042, sag=.18, hooks=(.02, .55, .98), zig=.36, bump=.12)), 幕3=(curtain, dict(seed=73, W=2.0, L=1.9, n=13, full=1.9, h=.042, sag=.26, hooks=(.02, .24, .55, .80, .98), zig=.34, bump=.16)),
    帘1=(curtain, dict(seed=11, W=1.05, L=1.35, n=8, hooks=(.02, .38, .98), sag=.13)), 帘2=(curtain, dict(seed=12, W=1.35, L=1.15, n=9, sag=.18, hooks=(.02, .30, .66, .98))), 帘3=(curtain, dict(seed=13, W=.85, L=1.60, n=7, zig=.45)), 帘4=(curtain, dict(seed=14, W=1.20, L=1.45, n=8, a=76, bump=.14, sag=.20, hooks=(.02, .55, .98))), 帘5=(curtain, dict(seed=15, W=1.0, L=.95, n=8, a=70, bump=.14, zig=.45)),
    卷1=(roll, dict(seed=21, span=1.5, r=.13, drop=.5)), 卷2=(roll, dict(seed=22, span=1.9, r=.16, n=6, twist=.8, drop=.6)), 卷3=(roll, dict(seed=23, span=1.2, r=.12, n=5, twist=1.7, drop=.4)), 卷4=(roll, dict(seed=24, span=1.7, r=.14, n=7, twist=-1.1, drop=.8)),
    堆1=(pile, dict(seed=31, w=1.1)), 堆2=(pile, dict(seed=32, w=.9, r=.12, n=4)), 堆3=(pile, dict(seed=33, w=1.4, n=6)), 堆4=(pile, dict(seed=34, w=1.0, r=.15, n=5, flat=.75)),
    条1=(cone, dict(seed=41, L=2.6, sheet=.62, half=3.6, n=4, cover=1.7, zig=.62, tips=(3, 5), h=.030, hold=.3)), 条2=(cone, dict(seed=42, L=3.0, sheet=.50, half=2.8, n=3, cover=1.7, zig=.75, tips=(3, 5), h=.030, hold=.3)), 条3=(cone, dict(seed=43, L=2.1, sheet=.85, half=5.0, n=5, cover=1.7, zig=.60, tips=(3, 6), h=.030, hold=.3)))


def one(n):
    f, a = SPEC[n]; X, T = f(**a); Q = np.c_[T, T[:, 2]]; X = sk.smooth(X, Q, 1, .35).astype(float); N = sk.normals(X * 100, Q); a = sk.ao(X * 100, Q, N, 48, 700); return n, X, T, .20 + .88 * np.clip(a, 0, 1) ** 1.15


def library():
    """{名字: 网格}。做过一次就存着，改了这个文件才重做。"""
    if not os.path.exists(FILE) or os.path.getmtime(FILE) < os.path.getmtime(__file__):
        k._lib()
        with mp.get_context('fork').Pool(4) as q: R = q.map(one, SPEC, chunksize=1)
        tmp = f'{FILE}.{os.getpid()}'; pickle.dump({n: (X, T, c) for n, X, T, c in R}, open(tmp, 'wb')); os.replace(tmp, FILE)
    return {n: M().add(X, T, c) for n, (X, T, c) in pickle.load(open(FILE, 'rb')).items()}


def T44(o, rz, s, tilt=0.0):
    """摆一块：先放大，再绕横轴歪 tilt（负的是下头往外翘），再转到朝 rz。"""
    c, q = math.cos(rz), math.sin(rz); R = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.]]); a, b = math.cos(tilt), math.sin(tilt); m = np.eye(4); m[:3, :3] = R @ np.array([[1, 0, 0], [0, a, -b], [0, b, a]]) @ np.diag(np.broadcast_to(s, 3)); m[:3, 3] = o; return m


TALL, WIDE = ['高1', '高2', '高3', '高4'], ['幕1', '幕2', '幕3']
TENT, CURTAIN, ROLL, PILE, STRIP = (['尖1', '尖2', '尖3', '尖4', '尖5', '尖6'], ['帘1', '帘2', '帘3', '帘4', '帘5'], ['卷1', '卷2', '卷3', '卷4'], ['堆1', '堆2', '堆3', '堆4'], ['条1', '条2', '条3'])
COLORS = ('白绸', '灰绸', '蓝灰绸')
class Lay:
    """往下摆：记着哪块碎布、什么颜色、摆在哪。"""
    def __init__(s, seed): s.at = {}; s.g = rng(seed)
    def put(s, n, T, col=None): col = col or s.g.choice(COLORS, p=(.66, .27, .07)); s.at.setdefault((n, col), []).append(T)
    def parts(s, name, group='碎布'): B = library(); return {f'{name}_{n}_{c}': Part(group, [(B[n], c)], at) for (n, c), at in s.at.items()}


if __name__ == '__main__':
    from PIL import Image, ImageDraw, ImageFont
    import time; t = time.time(); B = library(); print(round(time.time() - t, 1), 's'); f = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'; rows = []; row = []
    for n, m in B.items():
        V, Q = m.quads(); V = V * 100; lo, hi = V.min(0), V.max(0); N = sk.normals(V, Q); s = 310 / max(hi[2] - lo[2], (hi - lo)[0], 90); S = sk.Shot(V, Q, 20, 14, 300, 330, (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, s); im = Image.fromarray(S.image(sk.clay(S, N, m.arrays()[3], key=(.6, -.55, .6)), (40, 42, 48))); d = ImageDraw.Draw(im); d.text((6, 4), f'{n} {len(V)}', fill=(255, 220, 120), font=ImageFont.truetype(f, 18) if os.path.exists(f) else None); row.append(np.asarray(im))
        if len(row) == 6: rows.append(sk.strip(row)); row = []
    if row: row += [np.full(row[0].shape, 40, np.uint8)] * (6 - len(row)); rows.append(sk.strip(row))
    Image.fromarray(np.vstack(rows)).save(sys.argv[1])
