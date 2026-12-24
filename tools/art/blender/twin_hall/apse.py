"""殿心和尽头：斜铺的大理石地、当中那块矮台和托线的小座、半圆的尽头墙（一圈盲拱）、拱上头挂下来的一整面蜡帘。"""
import math, numpy as np
import plan as p, kit as k, carve as c, forms as f, shrine, sky
from forms import Part, tube, rim, resample
from kit import M, A, rng, ss, noise1, lathe, box
from plan import YC, RW, NARCH, AW, AS, AT, DAIS, YD, RIMZ


def ground():
    """一整片地。砖、石纹都在 paint.py 里。"""
    x, y = np.linspace(-62, 62, 32), np.linspace(-16, 50, 18); X, Y = np.meshgrid(x, y); return Part('地面', [(k.grid(np.stack([X, Y, 0 * X], -1)), '地')])


def dais():
    """当中的矮台：两级很矮的圆阶，线从天上落到它正中。"""
    R = DAIS; g = lathe([(R + .62, -.02), (R + .62, .075), (R + .60, .09), (R + .02, .09), (R, .10), (R, .135), (R - .02, .15), (R - .9, .15), (R - .92, .142), (R - 1.0, .142), (R - 1.02, .15), (0, .15)], 160); return Part('地面', [(g, '矮台')], [_at(0, YD)])
def _at(x, y, z=0.0, rz=0.0, s=1.0): T = np.eye(4); a, b = math.cos(rz) * s, math.sin(rz) * s; T[:2, :2] = [[a, -b], [b, a]]; T[2, 2] = s; T[:3, 3] = x, y, z; return T


def post():
    """托线的小座：三层台、一圈焰叶、一只往上收的口，线都收进去。"""
    g = lathe([(1.05, 0), (1.05, .16), (.92, .20), (.92, .34), (.66, .42), (.60, .62), (.42, .74), (.36, 1.0), (.52, 1.18), (.52, 1.27), (.34, 1.38), (.30, 1.62), (.44, 1.80), (.62, 1.98), (.66, 2.02), (.66, 2.12), (.40, 2.16), (0, 2.16)], 24)
    for n, R, z, w, h, curl in ((10, .56, .60, .34, .50, .5), (9, .36, 1.36, .28, .62, .7)): L = c.leaf(w, h, curl, 6); [g.put(L, k.frame((R * math.cos(a), R * math.sin(a), z), A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), f.UP)) for a in np.arange(n) * 2 * math.pi / n]
    return g


# ---------- 尽头墙 ----------
def bay():
    """一间盲拱：三层线脚、里头两朵并着的小焰和一只圆窗格、两边一根通上去的细柱。u 顺墙，v 往墙里，正面朝 -v。返回 (石, 暗)。"""
    g, dk = M(), M(); w = 2.66; P = shrine.bow(w, AS, AT, .55, 0, 14, 5); g.put(k.grid(np.stack([np.c_[Q[:, 0], np.full(len(Q), v), Q[:, 1]] for d, v in ((.46, 0), (.46, -.10), (.38, -.17), (.28, -.16), (.22, -.04), (.20, .10), (.12, .06), (.05, .12), (.02, .30), (0, .62)) for Q in (f.shift(P, d),)], 1)[:, ::-1])); O = shrine.Open(f.shift(P, .45)); a = AW / 2 + .06; g.put(shrine.turn(f.pierced(-a, a, 0, 26.5, O, 0, 4, 16))); dk.put(shrine.turn(f.pane(w + .1, .4, AS, AT, 0, .60, 5, 8)))
    for u in (-.62, .62): g.put(rim(resample(k.flame(1.12, 3.4, 9, (u, AS - 1.9)), .28), .055, .34, 5)); g.put(tube([(u, .40, .4), (u, .40, AS - 1.8)], .05, 5, up=(1, 0, 0)))
    g.put(tube([(0, .32, .4), (0, .32, AS + .9)], .07, 6, up=(1, 0, 0))); g.put(f.rose(.50, 0), lambda V: V + [0, .30, AS + 1.75]); g.put(box((-w / 2 - .3, -.12, .30), (w / 2 + .3, .6, .56), .04)); g.put(box((-a, -.30, 0), (a, .1, .34), .05))
    G = resample(shrine.bow(w + 1.24, AS + .2, AT + 1.7, AS + .2, 0, 12, 2), .3); g.put(rim(G, .085, -.05, 6)); g.put(c.spike(.44, 1.3, .4), k.move((0, -.05, AT + 1.65)))
    g.put(f.shaft(.34, 19.0, .15, 9, (AS,), cap=False), k.move((AW / 2, -.10, 0))); [g.put(f.shaft(.34, AS + .3, .075, 7), k.move((AW / 2 + q * .27, -.02, 0))) for q in (-1, 1)]; return g, dk


def ring(n=NARCH):
    """盲拱一间间摆成半圆：每间是平的，拼起来像灯罩的一片片。"""
    a = p.arcs(n); R = RW * math.cos((a[1] - a[0]) / 2); return [_at(R * math.sin(q), YC + R * math.cos(q), 0, -q) for q in a]


def way(s):
    """尽头墙顺着走：s 是从正中起、往右走了几米。半圆走到 58 度以后拐出去，接到门的侧面。返回 (X, Y, 朝殿心的方向)。"""
    a1 = math.radians(58); L1 = RW * a1; P1 = A(RW * math.sin(a1), YC + RW * math.cos(a1)); E = A(31.2, 36.0); P2 = P1 + A(math.cos(a1), -math.sin(a1)) * 3.0; q = np.abs(s); t = np.clip((q - L1) / 10.5, 0, 1)[..., None]; B = (1 - t) ** 2 * P1 + 2 * (1 - t) * t * P2 + t ** 2 * E; a = np.minimum(q / RW, a1); C = np.stack([RW * np.sin(a), YC + RW * np.cos(a)], -1); W = np.where((q > L1)[..., None], B, C); n = np.stack([-np.sin(a), -np.cos(a)], -1); W[..., 0] *= np.sign(s + 1e-9); n[..., 0] *= np.sign(s + 1e-9); return W, n


def strips(L, z0, z1, n, seed, low, W=(.09, .15, .24, .40, .70), P=(.30, .30, .22, .13, .05), film=.10, rim=9.0, step=.115, tip=None):
    """一整面垂着的蜡，摊平了算：横着 2L 米，从 z1 挂到 z0。一条压一条，上宽下细。low(r, 位置, 多宽) 说每条挂到多低。
    深浅也在这儿定：条子亮、条子之间的沟沉下去，每条自己再差一点。film、rim：条子后头垫一层薄皮，多厚、从多高往上才有（可以顺着横向变）。tip(位置)：哪一条挂得比这还低，末了几米慢慢收成尖，别齐头断掉。返回 (横, 高, 鼓出多少, 深浅)。"""
    r = rng(seed); s = np.linspace(-L, L, int(2 * L / step)); z = np.linspace(z0, z1, max(int((z1 - z0) / .36), 12)); S, Z = np.meshgrid(s, z); D = np.full(S.shape, -.35); K = np.full(S.shape, .42)
    for i in range(n):
        c0, w = r.uniform(-L, L), float(r.choice(W, p=P)); lo = low(r, c0, w); t = np.clip((Z - lo) / (z1 - lo), -1, 1); wz = w * (.42 + .58 * ss(0, .55, t)) * (1 + .12 * noise1(Z * .7, i)); c1 = c0 + .16 * noise1(Z * .30, 900 + i); th = (.12 + .50 * w ** .8) * (.55 + .45 * ss(0, .4, t)) * r.uniform(.7, 1.5); lum = r.uniform(.62, 1.12); m = np.abs(s - c0) < w * 1.4 + .3; X, z_, wz, c1, th = S[:, m], Z[:, m], wz[:, m], c1[:, m], th[:, m]; q = np.abs(X - c1) / wz; end = lo + 3 * q ** 2 if tip and lo < tip(c0) else lo; h = np.where((q < 1) & (z_ > end), th * np.sqrt(np.clip(1 - q ** 2, 0, 1)) * np.clip((z_ - end) / (1.6 * w), 0, 1) ** .5, -9.0); D0, K0 = D[:, m], K[:, m]; e = np.maximum(.07 - np.abs(D0 - h), 0); K[:, m] = np.where(h > D0, lum * (.52 + .48 * np.sqrt(np.clip(1 - q ** 2, 0, 1))) * (.72 + .28 * ss(0, .35, (z_ - lo) / (z1 - lo + 1e-6))), K0); D[:, m] = np.maximum(D0, h) + e * e / .28
    rim = rim(S) if callable(rim) else rim; base = film * ss(rim - 3, rim + 3, Z + 2.2 * noise1(S * .5, 77)); D = np.where(D < -.3, -.35 + (base + .35) * ss(0, 1, base / max(film, 1e-3)), np.maximum(D, base)); return S, Z, D, K


def hung(S, Z, D, K, place, off, keep=.42, top=None):
    """摊平的蜡帘贴到墙上。place(s)：顺着墙走 s 米在哪、朝哪。top(X, Y)：各处最高挂到哪，再往上是云。挨不着顶的碎条不要。"""
    W, n = place(S); W = W + n * (off + np.maximum(D, -.02))[..., None]; g = k.grid(np.concatenate([W, Z[..., None]], -1), K.ravel()); F = g.Q[0]; u = _patched(D > -.30).ravel(); F = F[u[F].any(1)]; V, _, _, C = g.arrays(); H = np.full(len(V), Z.max()) if top is None else top(V[:, 0], V[:, 1]); F = F[(V[F, 2] < H[F] + .2).all(1)]; F = _rooted(V, F, H); u = np.zeros(len(V), bool); u[F] = True; n = np.cumsum(u) - 1; return k.simplify(M().add(V[u], n[F], C[u]), keep)


def _patched(m, least=14):
    """帘子当中几格大的小洞补上：远看是一个个小黑方块。m：格子点上有没有蜡；四个角都没有的那一格才是空的。"""
    from scipy.ndimage import label
    no = ~(m[1:, 1:] | m[:-1, 1:] | m[1:, :-1] | m[:-1, :-1]); l, _ = label(no); fill = no & (np.bincount(l.ravel())[l] < least); m = m.copy(); m[1:, 1:] |= fill; m[:-1, :-1] |= fill; return m


def _rooted(V, F, H):
    """只留够得着顶上的那些片。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    l = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V),) * 2), directed=False)[1]; ok = np.zeros(l.max() + 1, bool); u = np.unique(F); ok[l[u[V[u, 2] > H[u] - 1.2]]] = True; return F[ok[l[F[:, 0]]]]


def veil():
    """尽头的蜡帘：从云边挂下来。当中的盲拱让开，只挂到拱尖上头；越往两边挂得越长、越密，后头的薄皮也垫得越低，不然条子当中会露出一道平顶的黑缝。盲拱前头独自拖得长的那几条要收尖，齐头断掉像块白板。蜡从云上的线上淌下来，顺墙往下爬。"""
    def low(r, c0, w):
        side = ss(11, 26, abs(c0)); lo = 13.2 + 9 * r.random() ** 1.3 - side * (3 + 8.5 * r.random()); return lo - (7 * r.random() if w < .2 and r.random() < .14 else 0)
    top = lambda x, y: np.minimum(sky.low(np.arctan2(x, y - YC - .6)) + 2.6 + 16 * ss(25, 27.5, np.abs(x)), 46.0)                       # 挨着门的那几米挂到云里头去：镜头滑到边上，从蜡柱和云的缝里看得见它的上沿
    return hung(*strips(RW * math.radians(58) + 10.5, 2.6, 46.0, 620, 5, low, rim=lambda s: 17 - 9 * ss(20, 25, np.abs(s)), tip=lambda c: 11.6 if abs(c) < 21.5 else 0), way, RW * (1 - math.cos(AW / 2 / RW)) + .14, top=top)


def flank(s): return A(8.0, 1.15) + np.stack([s + 8.5, .035 * (s + 8.5) ** 1.6 * 0 + 0 * s], -1), np.stack([0 * s, 0 * s - 1], -1)
def drape():
    """门外侧矮拱上头那面蜡帘：从暗云里垂到矮拱的檐上，沉在暗处。门自己的坐标，右边一份。"""
    low = lambda r, c0, w: 21.7 + 12 * r.random() ** 1.5
    return hung(*strips(8.5, 21.6, 41.0, 210, 15, low, rim=26.0, film=.08), flank, .1)


def drape2():
    """门外侧矮拱前头垂着的：从矮檐上稀稀拉拉挂到半腰，盖住拱的一半。"""
    low = lambda r, c0, w: 3.0 + 13 * r.random() ** 1.2
    return hung(*strips(8.5, 2.0, 21.2, 120, 25, low, W=(.09, .15, .24, .40), P=(.30, .34, .24, .12), rim=99.0, film=.001), lambda s: (A(8.0, .30) + np.stack([s + 8.5, 0 * s], -1), np.stack([0 * s, 0 * s - 1], -1)), .02)


def backdrop():
    """门外侧那面蜡帘后头的暗墙，不然帘子缝里会漏出天光。"""
    u, z = np.linspace(7.4, 25, 8), np.linspace(20.5, 47, 8); return k.grid(np.stack([np.stack([u, np.full(8, 1.9), np.full(8, q)], -1) for q in z], 0))


def backing():
    """蜡帘后头的墙：从地到云里，暗的，哪儿都不透。"""
    s = np.linspace(-1, 1, 90) * (RW * math.radians(58) + 10.5); W, n = way(s); z = np.linspace(0, 48, 11); return k.grid(np.stack([np.c_[W - n * .75, np.full(len(s), q)] for q in z], 0))


def parts():
    g, dk = bay(); q = M(); q.put(post()); return {'地': ground(), '矮台': dais(), '托线的座': Part('小件', [(q, '石')], [_at(0, YD, .14)]), '盲拱': Part('尽头', [(g, '墙石'), (dk, '墙暗')], ring()), '蜡帘': Part('尽头', [(veil(), '帘')]), '外侧蜡帘': shrine.pair('尽头', (drape().put(drape2()), '暗帘')), '尽头底墙': Part('尽头', [(backing(), '墙暗')]), '外侧底墙': shrine.pair('尽头', (backdrop(), '墙暗'))}


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]))
