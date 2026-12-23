"""巨门：一整块雪花石膏，没有门缝、没有把手，正中一个人都走得进去的钥匙孔。孔边镶银，银边上长着焰叶卷草；
门洞外两根大柱托着一道拱，拱尖挂一只灯芯圈，圈下吊一根针，针尖正指着钥匙孔。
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
    C = resample(K(.555, 160), .045, False); T = unit(np.gradient(C, axis=0)); side = np.c_[-T[:, 1], T[:, 0]]; q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = 2 * round(q[-1] / 2 / .92); f_ = q / q[-1] * n * math.pi; b = c.ball(.062, 7)
    for e in (1, -1): X = C + side * (.200 * e * np.sin(f_))[:, None]; g.put(tube(np.c_[X[:, 0], YD - .21 - .055 * e * np.cos(f_), X[:, 1]], .078, 8, up=up))                 # 一上一下地绞
    for i in range(n): j = int(np.argmin(np.abs(f_ - (i + .5) * math.pi))); g.put(b, k.move((C[j, 0], YD - .20, C[j, 1])))                                                           # 每个绞眼里一粒珠
    return g, dark


# ---------- 焰叶卷草 ----------
def curl(c0, R, a0, turns=1.5, sgn=1, n=34):
    """一个往里卷的圈：从外圈 a0 处起，越卷越紧。"""
    t = np.linspace(0, 1, n); a = a0 + sgn * 2 * math.pi * turns * t; r = R * (1 - .80 * t ** .85); return np.c_[c0[0] + r * np.cos(a), c0[1] + r * np.sin(a)]


def stem(g, P, r0, r1, y=YD - .16, bulge=.10):
    """一根茎：两头细、中段鼓出门面一点。"""
    P = np.asarray(P, float); s = np.linspace(0, 1, len(P)); X = lay(P, y); X[:, 1] -= bulge * np.sin(np.pi * s); g.put(tube(X, np.interp(s, [0, .08, 1], [r0 * .6, r0, r1]), 7, up=(0, -1, 0)))


def blade(g, o, d, L, w=None, curl_=.7, y=YD - .16):
    """从茎上长出来的一片焰叶：o 根，d 朝哪，L 多长。"""
    d = unit(A(d[0], 0, d[1])); g.put(c.leaf(w or L * .36, L, curl_, 9, .20), k.frame((o[0], y, o[1]), np.cross(d, (0, 1, 0)), (0, 1, 0), d))


def scroll(g, u, v, R, a0, q, S, r=.12, turns=1.6, leaves=(2, 6, 10, 14, 18)):
    """一个卷：圆心在图上 (u, v)，外圈半径 R 像素，从 a0 度起往里卷；外沿一路翻出焰叶，心里一粒珠。"""
    o = at(u, v); P = curl(o, R * S, math.radians(a0), turns, q, 40); stem(g, P, r, r * .45, YD - .16, .06); g.put(c.ball(r * 1.35, 8), k.move((*A(P[-1][0], YD - .19), P[-1][1])))
    for i, j in enumerate(leaves): d = unit(P[j] - o); t = unit(P[j + 1] - P[j]); blade(g, P[j] + d * r * .3, d * .9 + t * .9, R * S * (.95 - .055 * i), R * S * .40, .7, YD - .15 - .01 * i)


def vines():
    """右边一半的卷草。像素照概念图左边那一半量的，换到门面上再镜像。门脚一大丛，沿着锁边往上越爬越瘦；圆孔两侧各一丛刺叶。"""
    g = M(); G = rng(5); S = p.depth(A(0, YD, 14)) / p.F                                              # 一像素合多少米
    def line(*q, n=30): u, v = zip(*q); P = at(u, v); return curve(P, n)
    S1 = line((622, 296), (611, 330), (597, 360), (583, 386), (567, 412), (548, 438), (531, 466), (519, 508)); S2 = line((617, 372), (607, 404), (592, 430), (574, 454), (557, 478), (546, 508)); S3 = line((613, 420), (604, 446), (592, 471), (578, 508)); S0 = line((640, 248), (628, 268), (621, 296), (613, 330), (612, 352))
    for P, r in ((S1, .20), (S2, .16), (S3, .14), (S0, .12)): stem(g, P, r, r * .7, YD - .17)
    for q in ((597, 384, 12, 60, 1), (580, 412, 14, 40, 1), (559, 441, 15.5, 30, 1), (536, 477, 16, 20, 1), (610, 404, 9.5, 200, -1), (599, 434, 13, 210, -1), (580, 462, 15, 215, -1), (559, 495, 14, 220, -1), (616, 440, 8.5, 20, 1), (606, 470, 12, 30, 1), (589, 497, 12.5, 35, 1), (613, 499, 10, 40, 1), (609, 366, 8.5, 200, -1), (527, 503, 9, 60, 1), (617, 345, 7, 30, 1)): scroll(g, *q, S)
    for i, (P, n_, L0) in enumerate(((S1, 19, .78), (S0, 8, .50), (S2, 9, .48), (S3, 7, .44))):                   # 茎外侧一路往上翘的尖叶
        for j in range(n_):
            q = (j + .5) / n_ * .94 + .03; m = q * (len(P) - 1); i0 = int(m); o = P[i0] + (P[min(i0 + 1, len(P) - 1)] - P[i0]) * (m - i0); t = unit(P[max(i0 - 1, 0)] - P[min(i0 + 2, len(P) - 1)]); out = A(-t[1], t[0]) * (1 if A(-t[1], t[0])[0] < 0 else -1); e = 1 if i < 2 or j % 2 else -1; blade(g, o, out * e * .85 + t * .8, L0 * G.uniform(.75, 1.30) * (1.3 if j % 4 == 1 else .95), None, .8)
    for u, v, du, dv, L in ((599, 352, -1, .55, 1.25), (586, 377, -1, .25, 1.2), (570, 404, -1, .55, 1.15), (550, 432, -1, .35, .95), (608, 326, -1, .8, .95)): blade(g, at(u, v), (du, dv), L, L * .32, .9)
    zc = at(672, 198); R0 = KR + RIM * 1.02
    for a, L, b in ((141, .60, -.5), (151, .95, .45), (162, 1.25, -.42), (173, 1.45, .40), (184, 1.45, -.45), (195, 1.30, .45), (206, 1.05, -.42), (217, .78, .4), (227, .55, -.4)):          # 圆的两侧：一丛朝外张开的刺叶
        a = math.radians(a); d = A(math.cos(a), math.sin(a)); s_ = A(-d[1], d[0]); o = A(0, zc[1]) + d * R0; t = np.linspace(0, 1, 12)[:, None]; P = o + d * L * t + s_ * b * L * .35 * t ** 2; stem(g, P, .10, .03, YD - .15, .16)
        for q, e in ((.12, -1), (.24, 1), (.38, -1), (.52, 1), (.66, -1), (.82, 1)): i = int(q * 11); blade(g, P[i], d * .9 + s_ * e * .95, (L * .36 + .14) * (1.15 - q * .6), (L * .36 + .14) * .30, .8)
        blade(g, P[-1] - d * .1, d + s_ * b * .7, L * .34 + .16, L * .10 + .05, .9)
    for u, v, R, a0, q in ((603, 154, 9, 200, 1), (596, 186, 8, 170, -1), (597, 214, 8.5, 190, 1), (607, 242, 8, 230, -1)): scroll(g, u, v, R, a0, q, S, .08, 1.4, (3, 8, 13))
    for a, L in ((94, 1.20), (103, .95), (112, .76), (121, .62), (130, .52)): a = math.radians(a); d = A(math.cos(a), math.sin(a)); blade(g, A(0, zc[1]) + d * R0, d + A(-d[1], d[0]) * .55, L, L * .44, .8)                           # 圆顶上的叶冠
    E = shift(arch(2 * DW, DZS, DZT, 0, 30, ZP), -.50)[1:30][::-1] * [-1, 1]; E = resample(E, .25, False); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; T = unit(np.gradient(E, axis=0)); n = int(s[-1] / .80)                       # 门洞边上的一道，越往上越密
    E1 = E + (T[:, ::-1] * [1, -1]) * (.16 * np.sin(s * 3.4))[:, None]; stem(g, E1, .09, .09, YD - .14, 0)
    for i in range(n):
        q = (i + .5) / n; j = int(np.searchsorted(s, q * s[-1])); j = min(j, len(E) - 2); inn = A(T[j][1], -T[j][0]); inn = inn if inn @ (A(0, KZ) - E[j]) > 0 else -inn; z = float(np.exp(-abs(q - .28) / .42)) if q < .6 else .45; R = .44 * (.55 + .75 * z)
        P = curl(E1[j] + inn * R * 1.05, R, math.atan2(*(-inn)[::-1]), 1.3, 1 if i % 2 else -1, 22); stem(g, P, .075, .03, YD - .13, .03); blade(g, E1[j], inn * .9 + T[j] * (.8 if i % 2 else -.8), R * 2.1, None, .7, YD - .14); blade(g, P[8], inn * 1.0 + T[j] * (-.4 if i % 2 else .4), R * 1.5, None, .8, YD - .14)
    return M().put(g, k.mirror_x)


def plate():
    """卷草底下的暗底：从锁边到最外头那根茎之间，银线才从暗处亮出来。"""
    P = at(*zip((622, 296), (611, 330), (597, 360), (583, 386), (567, 412), (548, 438), (531, 466), (519, 508))); P = curve(P, 40)[::-1]; z = np.linspace(ZP, P[-1, 1], 40); xo = np.interp(z, P[:, 1], P[:, 0]); xi = -p.slit(z, 1.0); t = np.linspace(0, 1, 14); g = k.grid(np.stack([xi[:, None] + (np.minimum(xo, xi) - xi)[:, None] * t, np.full((40, 14), YD - .03), np.repeat(z[:, None], 14, 1)], -1)); return M().put(g).put(g, k.mirror_x)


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
    for q in (-1, 1):
        for x, L, t in ((.12, 1.7, .50), (.05, 1.4, 1.1), (.0, 1.0, 1.9)): d = unit(A(q * t, 0, -1)); g.put(c.leaf(.46, L, .7, 9, .2), k.frame((q * x, y - .05, z0 - R - .05), np.cross(d, (0, 1, 0)), (0, 1, 0), d))
    zt, zb = z0 - R, at(672, 128)[1]; g.put(tube([(0, y, zt), (0, y + .1, (zt + zb) / 2), (0, YD - .35, zb)], [.10, .085, .012], 8, up=(0, 1, 0))); m = .70; o = A(0, y + (YD - .35 - y) * m, zt + (zb - zt) * m); g.put(f.star(1.75, 3.7, .26), k.move(o)); g.put(f.star(.62, 1.35, .25), k.move(A(0, y + .15, zt + (zb - zt) * .34))); return g


def parts():
    s, w = slab(); g, col = surround(); fr, dark = frame(); dark.put(plate())
    P = {'门板': Part('巨门', [(s, '膏')]), '孔壁': Part('巨门', [(w, '孔壁')]), '孔里的光': Part('光', [(light(), '孔光')]), '银锁边': Part('银饰', [(fr, '银'), (dark, '银底')]), '卷草': both('银饰', (vines(), '银')), '门洞': Part('巨门', [(g, '石')]), '门边大柱': both('巨门', (col, '石')), '灯芯圈和针': Part('银饰', [(needle(), '银')])}; P['灯芯圈和针'].dim = .74; return P


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n) for m, x in q.meshes])
