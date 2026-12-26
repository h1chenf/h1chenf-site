"""新画法里共用的大形：石塔。一根根棱、一层层收分都是真的面，边是利的；不靠高模减面，搭出来就是游戏里用的面数。
坐标：脚在原点，Z 朝上，米。"""
import math, numpy as np
import kit as k
from kit import M, block, fbm, ss, unit
A = lambda *a: np.array(a, float)
ZP = (0, .15, .165, .20, .27, .35, .60, .90, 1.0); RP = (.96, .90, .78, .70, .615, .555, .485, .445, .44)          # 塔身的芯子：高到几成，粗到几成
RF = (.96, .90, .83, .775, .725, .675, .595, .535, .51)          # 远一点的：直筒子，只在石座上头收一下


def _rib(m, a, hw, out, zs, core, R, top, g, tip=1.0):
    """塔身上竖着的一道棱：当中一条脊、两边斜下去，顶上收成一个小尖。a：在哪个方向；hw：半宽（跟着塔身粗细走）；out：鼓出来多少；zs：一节节的高（按塔高几成）；top：尖有多长。"""
    H = m.H; rows = []; t, n = A(-math.sin(a), math.cos(a), 0), A(math.cos(a), math.sin(a), 0)
    for i, z in enumerate(zs): c = core(z); s = (c / core(.4)) ** .45; q = g.normal(0, .010) * R; rows.append((c * R + q, hw * R * s, out * R * s * (1 + .12 * g.normal()), z * H))
    r, w, o, z = rows[-1]; dz = top * H; rows += [(r, w * 1.18, o * 1.25, z + dz * .05), (r, w * .92, o * 1.0, z + dz * .12), (r, w * .52 * tip, o * .80, z + dz * .48), (r - .3 * o, w * .04, o * .45, z + dz)] if top > 0 else [(r - .6 * o, w * .7, o * .1, z + .012 * H)]
    V = np.array([[n * (r - .35 * w) + t * -w + [0, 0, z], n * (r + .55 * o) + t * -w * .72 + [0, 0, z], n * (r + o) + [0, 0, z], n * (r + .55 * o) + t * w * .72 + [0, 0, z], n * (r - .35 * w) + t * w + [0, 0, z]] for r, w, o, z in rows]); m.put(k.grid(V))


def _arch(half, spring, top, n=6):
    """尖拱的轮廓，从左脚往上绕到右脚。"""
    u = np.linspace(0, 1, n + 1); x = half * np.cos(u * np.pi / 2) ** .75; z = spring + (top - spring) * np.sin(u * np.pi / 2) ** 1.15; right = np.c_[np.r_[half, x], np.r_[0, z]]; return np.vstack([right * [-1, 1], right[::-1][1:]])


def tower(seed, R, H, kind, level=2):
    """一座石塔。底下八角石座，八面有尖拱龛，角上立着小尖塔；往上是一束长短不一的竖棱，到一段就断在那儿；顶上按 kind：0 收成尖顶、1 一颗石雕的花苞、2 挑出来的一圈断垛口。
    level：2 近的（四五千面）、1 中间的（一千来面）、0 雾里只剩影子的（一百来面）。"""
    g = k.rng(seed); m = M(); m.H = H; end = .80 if kind == 0 else .905
    prof = RP if level == 2 else RF
    def core(z): r = float(np.interp(z, ZP, prof)); return r if kind or z < .80 else float(np.interp(.80, ZP, prof)) * max(1 - (z - .80) / .20, .02) ** 1.1
    n = (6, 10, 16)[level]; seg = (2, 4, 9)[level]; zc = np.r_[np.linspace(0, .35, (3, 5, 8)[level]), np.linspace(.35, 1.0 if kind == 0 else .93, (3, 5, 9)[level])[1:]]; m.put(k.lathe([(core(z) * R * .97, z * H) for z in zc], (6, 10, 16)[level], math.pi / 16))
    # 塔身：里头一圈细棱通到顶，外头一圈粗棱断在半路
    for ring, cnt, hw, out in ((0, n, .078 * 16 / n, .050), (1, (0, 8, 13)[level], (0, .105, .078)[level], .165)):
        turn = g.random() * 6
        for i in range(cnt):
            a = turn + (i + .5 * ring + g.normal(0, .06)) * 2 * math.pi / cnt; e = end if ring == 0 else float(g.choice([.34, .47, .60, .74, end], p=[.22, .24, .22, .16, .16])) + g.normal(0, .02); e = min(e, end); z0 = .155 if level else .10; zs = np.r_[np.linspace(z0, .32, max(2, seg // 2)), np.linspace(.32, e, max(2, seg - seg // 2))[1:]] if e > .36 else np.linspace(z0, e, max(2, seg // 2 + 1)); tip = (.10 * g.uniform(.6, 1.3) if kind == 0 else .0) if ring == 0 else .085 * g.uniform(.5, 1.25) if g.random() < .78 else 0; _rib(m, a, hw * g.uniform(.75, 1.15), out * g.uniform(.8, 1.35), zs, core, R, tip, g)
        if ring == 0 and kind == 0 and level:          # 尖顶上接着往上收的棱
            for i in range(cnt // 2): a = turn + (i * 2 + 1) * 2 * math.pi / cnt; _rib(m, a, hw * .8, out * 1.1, np.linspace(.79, .95, 4), core, R, .05, g)
    if level:          # 几道箍，断断续续
        for z in np.sort(g.uniform(.36, end - .05, 3 if level == 2 else 2)):
            r = core(z) * R; c = 16 if level == 2 else 10; L = k.lathe([(r * 1.02, (z - .006) * H), (r * 1.19, (z - .001) * H), (r * 1.19, (z + .004) * H), (r * 1.02, (z + .010) * H)], c, g.random(), False); V, Q, T, C = L.arrays(); keep = (np.arange(c) + int(g.integers(c))) % c < c * g.uniform(.35, .8); Q = Q.reshape(3, c, 4)[:, keep].reshape(-1, 4); m.add(V, Q) if len(Q) else None
    # 石座
    e8 = 1 / math.cos(math.pi / 8); f8 = math.pi / 8; ap = .90 * R; hf = .108 * H
    if level == 0: m.put(k.lathe([(1.06 * R, 0), (1.0 * R, .02 * H), (.95 * R, .115 * H), (1.05 * R, .122 * H), (1.0 * R, .145 * H), (.70 * R, .175 * H)], 8, f8)); top0 = end
    else:
        m.put(k.lathe(np.array([(1.26, 0), (1.24, .010), (1.12, .012), (1.10, .026), (1.0, .028)]) * [R * e8 * .93, H], 8, f8, False)); m.put(k.lathe(np.array([(.98, .104), (1.05, .108), (1.10, .114), (1.10, .121), (1.0, .125), (1.0, .139), (1.06, .143), (1.04, .150), (.86, .156), (.80, .172)]) * [R * e8 * .93, H], 8, f8, False))
        wf = ap * math.tan(math.pi / 8); arch = _arch(.42 * wf, .050 * H, .082 * H, 6 if level == 2 else 3) + [0, .022 * H]
        for i in range(8):
            a = i * math.pi / 4; put = lambda V, a=a: np.c_[-V[:, 0] * math.sin(a) + (ap - V[:, 1]) * math.cos(a), V[:, 0] * math.cos(a) + (ap - V[:, 1]) * math.sin(a), V[:, 2]]          # 朝 -y 的板转到第 i 面
            m.put(k.plate(np.array([(-wf, .012 * H), (wf, .012 * H), (wf, hf), (-wf, hf)]), [arch], .24 * R), put); z = arch.max(0)[1]; m.add([[-.5 * wf, .235 * R, .01 * H], [.5 * wf, .235 * R, .01 * H], [.5 * wf, .235 * R, z + .01 * H], [-.5 * wf, .235 * R, z + .01 * H]], [[0, 1, 2, 3]], .55, put)
            if level == 2:          # 龛边一圈凸出来的石条
                L = arch; q = L - L.mean(0) * [1, 0] - [0, .04 * H]; out_ = L + unit(q) * .075 * R; V = np.vstack([np.c_[L[:, 0], 0 * L[:, 0] - .001 * R, L[:, 1]], np.c_[L[:, 0], 0 * L[:, 0] - .055 * R, L[:, 1]], np.c_[out_[:, 0], 0 * L[:, 0] - .055 * R, out_[:, 1]], np.c_[out_[:, 0], 0 * L[:, 0] - .0 * R, out_[:, 1]]]); c = len(L); j = np.arange(c - 1); m.add(V, np.vstack([np.c_[j + s * c, j + 1 + s * c, j + 1 + (s + 1) * c, j + (s + 1) * c] for s in range(3)]), 1.0, put)
            b_ = a + math.pi / 8; r0 = ap * e8; w = .105 * R; d = .13 * R; hh = H * (.128 + .012 * g.random()); turn = lambda V, b_=b_: np.c_[V[:, 0] * math.cos(b_) - V[:, 1] * math.sin(b_), V[:, 0] * math.sin(b_) + V[:, 1] * math.cos(b_), V[:, 2]]; solid_ = (lambda lo, hi: block(lo, hi, .012 * R)) if level == 2 else k.box; m.put(solid_((r0 - d, -w, 0), (r0 + .55 * d, w, .055 * H)), turn); m.put(solid_((r0 - d, -w * .82, .05 * H), (r0 + .30 * d, w * .82, hh)), turn)
            if g.random() < .86: t_ = H * g.uniform(.040, .085); m.put(k.lathe([(.115 * R, 0), (.125 * R, t_ * .10), (.09 * R, t_ * .14), (.075 * R, t_ * .45), (.095 * R, t_ * .50), (.045 * R, t_ * .72), (0, t_)], 6 if level == 2 else 4, g.random()), lambda V: V + [(r0 - .25 * d) * math.cos(b_), (r0 - .25 * d) * math.sin(b_), hh - .002 * H])
        for i in range(8):          # 石座往塔身过渡：八片斜撑，弯着贴上去
            a = i * math.pi / 4 + math.pi / 8 * (i % 2 == 0) * 0; z = np.linspace(.145, .31, 6 if level == 2 else 4); u = (z - z[0]) / (z[-1] - z[0]); r = np.interp(z, ZP, prof) * R + R * .10 * (1 - u) ** 1.6; w = R * (.080 - .040 * u); t, n_ = A(-math.sin(a), math.cos(a), 0), A(math.cos(a), math.sin(a), 0); V = np.array([[n_ * (q - .28 * R) - t * s + [0, 0, h], n_ * q - t * s * .8 + [0, 0, h], n_ * (q + .035 * R) + [0, 0, h], n_ * q + t * s * .8 + [0, 0, h], n_ * (q - .28 * R) + t * s + [0, 0, h]] for q, s, h in zip(r, w, z * H)]); m.put(k.grid(V))
        for i in range(12 if level == 2 else 5): a = g.random() * 6.283; s = R * g.uniform(.10, .30); m.put(k.crag(int(g.integers(1 << 20)), A(s * 1.2, s, s * g.uniform(.45, .95)), 60 if level == 2 else 24), k.move((R * g.uniform(1.02, 1.42) * math.cos(a), R * g.uniform(1.02, 1.42) * math.sin(a), .1), 1.0, rz=g.random() * 6))          # 脚边的碎石
    # 塔顶
    r = core(.90) * R; c = (6, 10, 18)[level]
    if kind == 2:
        m.put(k.lathe(np.array([(1.02, .895), (1.10, .910), (1.30, .928), (1.42, .936), (1.42, .950), (1.30, .953), (1.28, .962), (1.08, .963)]) * [r, H], c, 0, False)); m.put(k.lathe([(1.1 * r, .945 * H), (0, .944 * H)], c, 0, False)) if level else None
        for i in range(c // 2 + 3 if level else 4):
            if g.random() < .16 and level: continue
            a = (i + g.normal(0, .06)) * 2 * math.pi / (c // 2 + 3 if level else 4); hw = r * (.21 if level == 2 else .30 if level else .45) * g.uniform(.75, 1.15); h1, h2 = H * .958, H * (.958 + (.040 if level else .035) * g.uniform(.25, 1.0)); b_ = block((1.02 * r, -hw, h1), (1.34 * r, hw, h2), .01 * r); V, Q, T, C = b_.arrays(); V = V + np.c_[0 * V[:, 0], 0 * V[:, 0], (V[:, 2] > (h1 + h2) / 2) * V[:, 1] / hw * (h2 - h1) * g.normal(0, .22)]; q = M(); q.add(V, Q); q.add(V, T); m.put(q, lambda V, a=a: np.c_[V[:, 0] * math.cos(a) - V[:, 1] * math.sin(a), V[:, 0] * math.sin(a) + V[:, 1] * math.cos(a), V[:, 2]])
        if level == 2: [m.put(k.grid(np.array([[[1.0 * r, -.05 * r, .895 * H], [1.0 * r, .05 * r, .895 * H]], [[1.12 * r, -.06 * r, .908 * H], [1.12 * r, .06 * r, .908 * H]], [[1.40 * r, -.07 * r, .930 * H], [1.40 * r, .07 * r, .930 * H]], [[1.38 * r, -.07 * r, .938 * H], [1.38 * r, .07 * r, .938 * H]]])), lambda V, a=i * 2 * math.pi / 18: np.c_[V[:, 0] * math.cos(a) - V[:, 1] * math.sin(a), V[:, 0] * math.sin(a) + V[:, 1] * math.cos(a), V[:, 2]]) for i in range(18)]
    elif kind == 1:
        m.put(k.lathe(np.array([(1.02, .885), (1.14, .900), (1.30, .912), (1.34, .922), (1.20, .926), (1.22, .932), (1.02, .936)]) * [r, H], c, 0, False)); q = (5, 8, 14)[level]; u = np.linspace(0, 1, (3, 4, 7)[level]); a = np.arange(q + 1) * 2 * math.pi / q; w = r * (1.02 * (1 - u) ** .85 + .02)[:, None] * (1 + .22 * np.cos(a * (q // 2)) * (1 - u)[:, None]); V = np.stack([w * np.cos(a), w * np.sin(a), np.repeat((.930 + .070 * u[:, None]) * H, q + 1, 1)], -1); V += .26 * r * np.stack([fbm(V / (r * A(.6, .6, 1.3)), seed + i, 3) for i in range(3)], -1) * (level > 0) * (1 - .6 * u[:, None, None]); V[:, -1] = V[:, 0]; m.put(k.grid(V))          # 当中一根风化的石锥
        for i in range((4, 7, 11)[level]): a_ = (i + g.normal(0, .12)) * 2 * math.pi / (4, 7, 11)[level]; t_ = H * g.uniform(.022, .058); m.put(k.lathe([(.20 * r, 0), (.23 * r, t_ * .12), (.15 * r, t_ * .18), (.13 * r, t_ * .55), (.06 * r, t_ * .78), (0, t_)], (3, 4, 5)[level], g.random()), k.move((1.12 * r * math.cos(a_), 1.12 * r * math.sin(a_), .920 * H), 1.0, rx=g.normal(0, .06), ry=g.normal(0, .06)))          # 边上一圈小尖
    V, F, C = m.tris(); V, F, C = (*k.slim(V, F, 2600, agg=3)[:2], None) if level == 1 and len(F) > 2600 else (V, F, C); C = np.ones(len(V)) if C is None else C; amp = (.0, .012, .016)[level] * R; V = V + amp * np.stack([fbm(V / (R * .42) + 7 * i, seed + 11 + i, 3) for i in range(3)], -1) * [1, 1, .6] + (.022 * R * np.stack([fbm(np.c_[0 * V[:, 0], 0 * V[:, 0], V[:, 2] / (R * 2.4)] + 5 * i, seed + 31 + i, 2) for i in range(2)] + [0 * V[:, 2]], -1)) * ss(.16 * H, .4 * H, V[:, 2])[:, None]          # 风化：直线都歪一点；整座塔微微拧着
    return V, F, C
