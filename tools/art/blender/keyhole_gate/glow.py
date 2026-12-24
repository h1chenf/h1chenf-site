"""光和雾：都是一片片很薄的面，顶点色存的是浓淡，不受光、不投影。
光从钥匙孔里泼出来，像一匹布顺着台阶淌到人脚下；门脚下的光被雾接住，往两边漫开。
侧廊口各挂一道发蓝的雾，拱廊才从后头跳出来；门前一道薄雾，把墙和前头的蜡烛塔分开。每朵火外头有一小圈暖晕。
浓淡都写在各个函数里；颜色在 paint.py 的 AIR 里。"""
import math, numpy as np
import plan as p, kit as k
from forms import Part
from kit import M, A, ss, noise1
from melt import noise2
from plan import YD, YW, ZP, ZL, KZ, KR, XW, TW, XA


def sheet(X, a):
    """一张片。X：(行, 列, 3) 的点阵；a：每点多浓。"""
    m = k.grid(X); m.C = [np.clip(a, 0, 1).astype(np.float32).ravel()]; return m


def upright(x0, x1, z0, z1, y, a, nx=90, nz=70):
    """正对镜头竖着的一片，a(x, z) 是各处多浓。"""
    x, z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz)); return sheet(np.stack([x, np.full_like(x, y), z], -1), a(x, z))


def fall():
    """光瀑：从门槛起，顺着两段台阶淌下来，再铺到地上。三层叠着，每层的纹错开。"""
    m = M(); way = A([YD + .3, ZP + .06], [p.YP, ZP + .10], [p.Y2 - .1, ZL + .22], [p.YL, ZL + .12], [p.Y1 - .1, .20], [p.Y1 - .9, .05], [6, .035], [0, .03], [-4, .03]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; q = np.linspace(0, s[-1], 150); y, z = np.interp(q, s, way[:, 0]), np.interp(q, s, way[:, 1]); x = np.linspace(-1, 1, 111); x = 7.2 * np.sign(x) * np.abs(x) ** 1.5
    for i, (up, a, wide) in enumerate(((.0, .70, 1.15), (.10, .46, 1.9), (.24, .32, 3.0))):
        X, Q = np.meshgrid(x, q); Y, Z = y[:, None] + 0 * X, z[:, None] + (up * ss(-1, 12, y) + .014 * i)[:, None] + 0 * X; core = np.interp(y, [-4, 0, 6, p.Y1, p.YL, p.YP, YD], [1.05, .95, .80, .85, 1.25, 2.0, 2.7])[:, None] * wide; e = np.exp(-(np.abs(X) / core) ** 2.2) * .86 + .20 * np.exp(-(X / (core * 2.6)) ** 2)
        v = (.80 + .26 * noise1(X * 3.1 / wide + .5 * noise1(Q * .5, 60 + i), 50 + i) + .16 * noise1(X * 8.3 + i, 55 + i)) * (.88 + .22 * noise2(X * .6 + 9 * i, Q * .45, 70 + i)); m.put(sheet(np.stack([X, Y, Z], -1), a * e * v * np.interp(y, [-4, 1, 7, 11, 24], [.46, .52, .66, .90, 1])[:, None] * ss(1, .82, np.abs(X) / 7.2)))
    X, Y = np.meshgrid(np.linspace(-6.5, 6.5, 90), np.linspace(17.0, YD, 60)); Z = np.interp(Y, [17.0, p.Y2 - .1, p.YP, YD], [ZL + .3, ZL + .55, ZP + .40, ZP + .25]); a_ = .74 * np.exp(-(np.abs(X) / np.interp(Y, [17, 20.5, YD], [1.6, 2.9, 3.6])) ** 2.4) * ss(17.0, 20.2, Y) * (.85 + .3 * noise2(X * .9, Y * .8, 77)); m.put(sheet(np.stack([X, Y, Z], -1), a_))                                # 门槛外头最亮的那一团
    return m


def puff(x, z, seed):
    """一团团鼓着的边，像云，不像烟。-1..1。"""
    return sum(w * (1 - 2.4 * np.abs(noise2(x * s + 3.1 * i, z * s - 1.7 * i, seed + 10 * i))) for i, (s, w) in enumerate(((1, .52), (2.1, .28), (4.3, .14), (8.8, .06))))


def foot():
    """门脚下的雾：光冲下来砸在台面上，溅起一团团往两边漫，越高越淡，一层层错开。"""
    m = M()
    for i, (y, a, h, w, o) in enumerate(((YD - .42, 1.0, 2.6, 1.7, 2.5), (YD - .60, .85, 1.9, 2.6, 3.0), (YD - 1.3, .66, 1.7, 2.6, 3.4), (21.2, .52, 1.4, 2.7, 3.7), (20.35, .42, 1.1, 2.9, 3.6))):
        def f(x, z, i=i, a=a, h=h, w=w, o=o):
            c = 1.05 * puff(x * .60 + 7 * i, z * .72, 82 + i) + .10; t = np.maximum(z - ZP, 0) / (h * (.85 + .55 * noise1(np.abs(x) * .55 + 3 * i, 81))) + (np.maximum(np.abs(x) - o, 0) / w) ** 2 * .8 - .55 * c; return a * np.exp(-np.maximum(t, 0) ** 1.4) * ss(8.4, 6.6, np.abs(x)) * ss(0, .5, 7.6 - (z - ZP))
        m.put(upright(-8.5, 8.5, ZP - .02, ZP + 8, y, f, 200, 110))
    return m


def halo():
    """钥匙孔边上的一圈光晕，贴着门。"""
    from scipy.spatial import cKDTree
    K = p.key(200); L = k.resample(np.vstack([[p.SLIT, ZP - 2], K, [-p.SLIT, ZP - 2]]), .08, False); T = cKDTree(L)
    def f(x, z): d = T.query(np.c_[x.ravel(), z.ravel()])[0].reshape(x.shape); inn = np.where(z < p.NZ, np.abs(x) < p.slit(z), np.hypot(x, z - KZ) < KR); return np.where(inn, 0.0, .40 * np.exp(-d / .30) + .10 * np.exp(-d / 2.3)) * ss(7.3, 5.6, np.abs(x)) * ss(35, 31, z)
    return upright(-7.3, 7.3, ZP, 35, YD - .30, f, 150, 260)


def side():
    """侧廊口的蓝雾：右边一片，左边镜像。越往里越浓；人走的那条线上没有，走进侧廊还是一个清清楚楚的黑影。"""
    m = M()
    for x, a, y0 in ((XW + TW + .35, .56, 5.5), (XA - .55, .56, -12.5)): y, z = np.meshgrid(np.linspace(y0, 21.6, 70), np.linspace(0, 17.6, 40)); m.put(sheet(np.stack([np.full_like(y, x), y, z], -1), a * ss(y0, y0 + 3, y) * (.72 + .28 * ss(-6, 14, y)) * (1 + .20 * noise2(y * .22, z * .25, 91)) * (1.12 - .42 * ss(4, 16, z))))
    return m


def panes():
    """高窗跟前各一团光：窗子才像真的亮着，不是贴在墙上的一块白。右边一片片，左边镜像。返回 (高窗的, 侧廊外墙长窗的)。"""
    m, low = M(), M(); Y = []
    for y0, y1 in p.BAYS + [(p.PIERS[-1], p.CORNER)]: c = (y0 + y1) / 2; Y += [(y0 + c) / 2 + .15, (c + y1) / 2 - .15] if y1 - y0 > 6 else [c]
    for c in Y: y, z = np.meshgrid(np.linspace(c - 1.7, c + 1.7, 21), np.linspace(17.6, 37, 40)); e = np.maximum(np.abs(y - c) - .55, 0); m.put(sheet(np.stack([np.full_like(y, p.XC - .62), y, z], -1), .36 * np.exp(-(e / .60) ** 2) * ss(17.6, 23, z) * ss(37, 32.5, z)))
    B = [*p.PIERS, 21.2, 25.6, 30.0]                             # 侧廊一间只有一扇窗，和高窗不在一条线上
    for c in [(a + b) / 2 for a, b in zip(B[:-1], B[1:])]: y, z = np.meshgrid(np.linspace(c - 1.8, c + 1.8, 21), np.linspace(4.6, 16.2, 40)); e = np.maximum(np.abs(y - c) - .50, 0); low.put(sheet(np.stack([np.full_like(y, p.XA - .30), y, z], -1), .50 * np.exp(-(e / .55) ** 2) * ss(4.6, 7.4, z) * ss(16.2, 13.6, z)))                 # 侧廊里雾浓，窗要更亮，不然被蓝雾压成一块灰
    return m, low


def haze():
    """门前一道薄雾，两边浓、正中空着；顶上越高越浓；台阶两旁的平台上贴地一层。"""
    m = M(); f = lambda x, z: .20 * ss(3.5, 9, np.abs(x)) * (1 + .3 * noise2(x * .2, z * .12, 95)) * ss(ZP - 1, ZP + 2, z) * ss(16, 14, np.abs(x)); m.put(upright(-16, 16, ZL, 44, 20.62, f, 70, 60)); g = lambda x, z: .62 * ss(27, 43, z) * (1 + .15 * noise2(x * .15, z * .2, 96)); m.put(upright(-17, 17, 24, 46.5, 16.0, g, 40, 40)); m.put(upright(-17, 17, 24, 46.5, 4.0, g, 40, 40))
    f = lambda x, z: .15 * ss(4.8, 8.0, np.abs(x)) * ss(14.4, 12.6, np.abs(x)) * ss(ZL - .5, ZL + 2.5, z) * ss(24, 13, z) * (1 + .35 * noise2(x * .35, z * .22, 99)); m.put(upright(-15, 15, ZL, 25, 16.3, f, 90, 60))                       # 前头的烛和后头两堆大蜡之间隔一层
    for i, (y, a, h) in enumerate(((15.3, .30, 1.2), (17.0, .26, 1.6), (18.9, .24, 2.0))): f = lambda x, z, i=i, a=a, h=h: a * np.exp(-np.maximum(z - ZL, 0) / (h * (.8 + .6 * noise1(np.abs(x) * .6 + 2 * i, 97)))) * ss(8.4, 10.5, np.abs(x)) * ss(16.4, 14.8, np.abs(x)) * (.7 + .5 * noise2(x * .5 + 5 * i, z * .9, 98)); m.put(upright(-16.5, 16.5, ZL, ZL + 7, y, f, 150, 40))
    return m


def rings(at, seed=0):
    """每朵火外头的一圈暖晕，朝着镜头。"""
    n = 18; a = np.arange(n) * 2 * math.pi / n; R = A(0, .22, .5, 1.0); K = A(.62, .34, .10, 0); m = M(); u, w = A(1, 0, 0), k.unit(A(0, math.sin(-.12), math.cos(.12)))
    for x, y, z, h in at:
        o = A(x, y - .06, z + h * .55); r = h * 2.7; V = np.vstack([[o]] + [o + r * q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for q in R[1:]]); F = [np.c_[np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n]]; m.add(V, F[0], np.r_[K[0], np.repeat(K[1:], n)]); i = np.arange(n); j = (i + 1) % n
        for b in range(2): c = 1 + b * n; d = c + n; m.T.append(np.vstack([np.c_[c + i, d + i, d + j], np.c_[c + i, d + j, c + j]]) + m.n - len(V))
    return m


def far():
    """殿外头：四面和顶上都是一片发亮的雾，哪里开着口看出去都不是黑的。"""
    m = M(); m.put(k.box((-38, -46, -.5), (38, 36, 47.5))); V, Q, T, C = m.arrays(); return M().add(V, Q[:, ::-1])


def parts(fires=None):
    from forms import I4, MX
    P = {'雾底': Part('光', [(far(), '雾底')]), '光瀑': Part('光', [(fall(), '光片')]), '门脚的雾': Part('光', [(foot(), '光片')]), '孔边的晕': Part('光', [(halo(), '光片')]), '侧廊的雾': Part('光', [(side(), '侧雾')], [I4, MX]), '高窗的光': Part('光', list(zip(panes(), ('窗晕', '廊窗晕'))), [I4, MX]), '薄雾': Part('光', [(haze(), '雾片')])}
    if fires is not None: P['烛晕'] = Part('光', [(rings(fires), '烛晕')])
    return P


if __name__ == '__main__':
    for n, q in parts(np.zeros((1, 4)) + 1).items(): print(n, [(x, m.n, float(np.concatenate(m.C).max().round(2))) for m, x in q.meshes])
