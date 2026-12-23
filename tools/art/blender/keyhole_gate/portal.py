"""巨门：一整块雪花石膏，没有门缝、没有把手，正中一个人都走得进去的钥匙孔。孔边镶银，银边上长出一丛丛带刺的枝；
门洞外两根大柱托着一道拱，拱尖挂一只灯芯圈，圈下吊一根针，针尖正指着钥匙孔。银枝在 thorn.py 里长。
右边做一份，左边镜像。概念图上的位置用 at(像素) 换到门面上。"""
import math, numpy as np
import plan as p, kit as k, carve as c, forms as f
from forms import Part, both, UP, arch, orders, mould, shift, back, tube, rim, resample
from kit import M, A, unit, rng, ss, sweep, lathe, circle, curve
from plan import YD, YW, DW, DZS, DZT, ZP, KX, KZ, KR, RIM, NZ, NECK

FACE = YD - .10                                            # 银饰贴在这个面上


def at(u, v, y=FACE): q = p.on(np.asarray(u, float), np.asarray(v, float), y=y) if np.ndim(u) == 0 else np.array([p.on(a, b, y=y) for a, b in zip(u, v)]); return q[..., [0, 2]]
def lay(P, y=FACE): P = np.asarray(P, float); return np.c_[P[:, 0], np.full(len(P), y), P[:, 1]]


# ---------- 门板 ----------
def slab():
    """门板：从银锁边到门洞边，一行行铺。背后再有两米多厚的孔壁。"""
    zc, r = KZ, KR + RIM * .45; z = np.unique(np.r_[np.linspace(ZP - .1, NZ, 26), zc + r * np.sin(np.linspace(math.asin((NZ - zc) / r), math.pi / 2, 40)), np.linspace(zc + r, DZT, 24), f.halfw(2 * DW, DZS, DZT)[0]]); zh, hw = f.halfw(2 * DW, DZS, DZT)
    inn = np.where(z < NZ, p.slit(z, RIM * .45), np.where(z < zc + r, np.sqrt(np.maximum(r * r - (z - zc) ** 2, 0)), 0)); out = np.where(z < DZS, DW, np.interp(z, zh, hw)) + .02; s = np.linspace(0, 1, 22); g = M(); X = np.stack([inn[:, None] + (out - inn)[:, None] * s, np.full((len(z), 22), YD), np.repeat(z[:, None], 22, 1)], -1); g.put(k.grid(X[:, ::-1])); g = M().put(g).put(g, k.mirror_x)
    K = [(RIM * .30, YD - .02, .0), (.06, YD + .06, .10), (0, YD + .20, .30), (0, YD + .6, .7), (0, YD + 1.15, 1.0)]; w = M(); L = [p.key(64, e) for e, *_ in K]; w.put(k.grid(np.stack([np.c_[q[:, 0], np.full(len(q), y), q[:, 1]] for q, (_, y, _) in zip(L, K)], 1))); w.C = [np.tile([c_ for *_, c_ in K], len(L[0]))]; return g, w


def light():
    """孔里的光：一块比孔大一圈的亮面，放在门背后两米。"""
    z = np.linspace(ZP - .5, KZ + KR + 1.5, 60); x = np.linspace(-6, 6, 30); X, Z = np.meshgrid(x, z); return k.grid(np.stack([X, np.full_like(X, YD + 1.12), Z], -1)[::-1])


# ---------- 银锁边 ----------
def frame():
    """锁边：外沿两道棱，里沿一道棱，中间一条暗槽，槽里两股银线绞着走，像一根搓好的灯芯。返回 (亮的银, 暗槽)。"""
    g, dark = M(), M(); up = (0, -1, 0); K = lambda e, n=72: p.key(n, e)
    dark.put(sweep(lay(K(.56), YD - .06), k.rect(.84, .16, .03), up=up)); [g.put(sweep(lay(K(e, 110), YD - y), circle(r, 9), up=up)) for e, y, r in ((1.06, .20, .125), (.86, .20, .045), (1.24, .10, .055), (.10, .17, .095), (.25, .19, .038))]
    C = resample(K(.555, 160), .045, False); T = unit(np.gradient(C, axis=0)); side = np.c_[-T[:, 1], T[:, 0]]; q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = 2 * round(q[-1] / 2 / .74); f_ = q / q[-1] * n * math.pi; b = c.ball(.052, 7)
    for e in (1, -1): X = C + side * (.205 * e * np.sin(f_))[:, None]; g.put(tube(np.c_[X[:, 0], YD - .20 - .055 * e * np.cos(f_), X[:, 1]], .068, 8, up=up))                 # 一上一下地绞
    for i in range(n): j = int(np.argmin(np.abs(f_ - (i + .5) * math.pi))); g.put(b, k.move((C[j, 0], YD - .20, C[j, 1])))                                                           # 每个绞眼里一粒珠
    return g, dark


# ---------- 银枝 ----------
def plate():
    """银枝底下的暗底：从锁边到最外头那根枝之间，银线才从暗处亮出来。"""
    import thorn
    P = thorn.sway(curve(thorn.S1, 90)[::-1], .13, 2.9, .4) * [-1, 1] + [.03, 0]; z = np.linspace(ZP, P[-1, 1], 60); xo = np.interp(z, P[:, 1], P[:, 0]); xi = -p.slit(z, 1.0); t = np.linspace(0, 1, 14); g = k.grid(np.stack([xi[:, None] + (np.minimum(xo, xi) - xi)[:, None] * t, np.full((60, 14), YD - .03), np.repeat(z[:, None], 14, 1)], -1)); return M().put(g).put(g, k.mirror_x)


# ---------- 门洞、大柱、垂针 ----------
def surround():
    """门洞四层线脚往里收；外头两根刻槽的大柱托着一道粗的拱圈。"""
    g = M(); P = arch(2 * DW, DZS, DZT, 0, 40, ZP); P = np.vstack([np.linspace(P[0], P[1], 24)[::-1][:-1][::-1] if False else np.c_[np.full(20, DW), np.linspace(ZP, DZS, 20)], P[2:-1], np.c_[np.full(20, -DW), np.linspace(DZS, ZP, 20)]]); W = back(0, YW, 0); g.put(mould(P, orders(3, .34, .50, .13, .12)), W)
    top = P[20 - 1:-(20 - 1)]
    for d, y, r in ((1.62, -.42, .30), (1.22, -.30, .12), (2.02, -.30, .13), (2.30, -.06, .09)): Q = shift(top, d); g.put(tube(lay(Q, YW + y), r, 14 if r > .2 else 8, up=(0, -1, 0)))
    q = f.shift(top, 1.62); s = c.spots(lay(q, YW - .70), .95); L = c.leaf(.42, .85, .5, 8)
    for i, (o, t) in enumerate(zip(s[0], s[1])): g.put(L, k.frame(o, np.cross(t * (1 if o[0] > 0 else -1), (0, 1, 0)), (0, 1, 0), t * (1 if o[0] > 0 else -1)))                                              # 拱圈正面一片接一片的焰叶，往拱尖爬
    col = M(); n, R = 16, p.COL_R; a = np.linspace(0, 2 * math.pi, n * 6, endpoint=False); fl = R * (1 - .075 * np.abs(np.sin(a * n / 2)) ** .7); Z = np.r_[ZP + 2.1, np.linspace(ZP + 2.4, p.COL_Z - 2.6, 18), p.COL_Z - 2.35]; col.put(c.shell(np.stack([np.c_[fl * (1.02 - .06 * i / len(Z)) * np.cos(a), fl * (1.02 - .06 * i / len(Z)) * np.sin(a), 0 * a + z] for i, z in enumerate(Z)])))
    ring = lambda e: (R + .02 + e) * np.c_[np.cos(a[::3]), np.sin(a[::3])]; col.put(f.base(ring, ZP, 2.1)); col.put(f.capital(ring, p.COL_Z, 1.9, .46)); [col.put(lathe([(R * .97, -.13), (R * 1.10, -.09), (R * 1.10, .09), (R * .97, .13)], 32, close=True), k.move((0, 0, z))) for z in (p.COL_Z - 2.7, 14.6, 15.0)]; g2 = M().put(col, k.move((p.COL_X, p.COL_Y, 0)))
    return g, g2


def needle():
    """拱尖上的灯芯圈，和圈下吊着的针。"""
    g = M(); z0 = 33.15; y = YW - .95; a = np.linspace(0, 2 * math.pi, 49)[:-1]; R = .98; r = .14 + .15 * (1 - np.sin(a)) / 2; g.put(sweep(np.c_[R * np.cos(a), np.full(48, y), z0 + R * np.sin(a)], circle(1, 10), up=(0, 1, 0), scale=r, closed=True))
    import thorn
    zt, zb = z0 - R, at(672, 128)[1]; Y = lambda z: np.interp(z, [zb, zt], [YD - .42, y]); jag = thorn.jag
    for q in (-1, 1):                                                                                   # 圈下的花托：三对往下收、梢头往外撇的长叶，把针握在当中
        for L, t, h, w in ((2.5, .10, .55, .50), (1.75, .42, 1.05, .46), (1.15, .85, 1.7, .40)): E = thorn.tendril((q * .06, zt + .10), A(q * t, -1), L, 0, q * h); r = np.linspace(1, .10, len(E)) ** .8 * w * .34; g.put(k.sweep(np.c_[E[:, 0], Y(E[:, 1]) - .10 - .16 * np.sin(np.linspace(0, 2.6, len(E))), E[:, 1]], circle(1, 8), up=(0, -1, 0), scale=np.c_[r, r * .45]))
    zz = np.linspace(zt + .1, zb, 40); u = (zt + .1 - zz) / (zt + .1 - zb); g.put(tube(np.c_[0 * zz, Y(zz), zz], np.interp(u, [0, .12, .35, .55, .72, 1], [.30, .17, .085, .10, .085, .010]), 10, up=(0, 1, 0))); m = .62; o = A(0, Y(zt + (zb - zt) * m) - .02, zt + (zb - zt) * m); g.put(f.star(2.05, 4.3, .26), k.move(o)); g.put(f.star(.75, 1.5, .25), k.move(A(0, Y(zt + (zb - zt) * .30) - .05, zt + (zb - zt) * .30))); return g


def parts():
    import thorn
    s, w = slab(); g, col = surround(); fr, dark = frame(); dark.put(plate())
    P = {'门板': Part('巨门', [(s, '膏')]), '孔壁': Part('巨门', [(w, '孔壁')]), '孔里的光': Part('光', [(light(), '孔光')]), '银锁边': Part('银饰', [(fr, '银'), (dark, '银底')]), '银枝': both('银饰', (thorn.parts(), '银')), '门洞': Part('巨门', [(g, '石')]), '门边大柱': both('巨门', (col, '石')), '灯芯圈和针': Part('银饰', [(needle(), '银')])}; P['灯芯圈和针'].dim = .74; return P


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n) for m, x in q.meshes])
