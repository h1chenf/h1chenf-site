"""塔墙：一张往外翻的灯罩。一根根肋是一束石柱并成的，从墙脚一直翻到顶；肋和肋之间是镂空的格栅，光从镂孔里漏下来。
下半截每一间是一扇大拱，里头一层套一层地分叉；上半截是叠着的烛焰，越往上越密。最远那根肋翻得最狠，梢头弯成一只钩，吊着断环台。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, sweep, tube, lathe
from forms import Part
from lace import Net, SHADE, tracery, lead, UP, HEX, DIA
# 一根肋是一束分开的石柱：(横, 往外, 粗)，米。柱和柱之间留着缝，缝里是黑的，远看才是一道一道
RODS = [(0, .52, .36), (-.60, .30, .29), (.60, .30, .29), (-1.06, .0, .23), (1.06, .0, .23), (-1.40, -.30, .16), (1.40, -.30, .16), (-.31, .50, .085), (.31, .50, .085), (-.84, .22, .075), (.84, .22, .075)]
FAR = (0, 1, 12, 13)                             # 主镜头里看不见的几间，少用点面


def girth(z, i):
    """肋有多粗：脚下撑开一点，越往上越细。"""
    return (1.0 - .42 * ss(6, p.top(i), z)) * (1 + .22 * np.exp(-np.maximum(z - p.DADO, 0) / 1.3))


def rib(i):
    far = i in FAR; z = np.r_[np.linspace(p.DADO - .4, 4, 4)[:-1], np.linspace(4, p.top(i), 9 if far else 15)]; N = SHADE.normal(np.full(len(z), float(i)), z); G = girth(z, i); T = unit(np.gradient(p.wall(i, z, 0), axis=0)); S = unit(np.cross(T, N)); C = p.wall(i, z, p.PROUD); g = M()
    core = np.array([(-1.30, -.55), (1.30, -.55), (1.22, -.22), (.55, .10), (0, .22), (-.55, .10), (-1.22, -.22)]); g.put(sweep(C, core, up=N, scale=np.repeat(G[:, None], 2, 1)))
    for u, v, r in RODS[:7 if far else None]: g.put(sweep(C + S * (u * G)[:, None] + N * (v * G)[:, None], k.circle(1, 5 if r < .1 or far else 8 if r > .25 else 6), up=N, scale=np.repeat((r * G)[:, None], 2, 1)))
    return g


def bay(i, g):
    """第 i 根和第 i+1 根肋之间那一间，前后三层：最前头是粗枝（从肋上分出来的拱，一层套一层往上叠），当中一片大格子，最里头一片细格子。返回 (粗的两层, 细的一层)。
    太阳照地的时候不算最里头那层，地上的花影才是一瓣一瓣的。"""
    W = float(np.linalg.norm(p.FOOT[i + 1] - p.FOOT[i])); K = p_skin(i); N = Net(K, W); e = 1.10 / W; far = i in FAR; Z = p.top(i + .5); mid = .5 + g.uniform(-.05, .05); zs, zt = 7.2 + g.uniform(-.8, .8), 15.6 + g.uniform(-1.4, 1.4)
    out_ = lambda a, z, b, r, r1, o: N.strand(np.vstack([[(a * .30 + (a > .5) * .70, z - 3.2), (a * .62 + (a > .5) * .38, z - 1.7)], lead((a, z), b, 11, .95)]), r * .8, r1, o)      # 从肋里头长出来，贴着肋走一段再分开：根上不露断口
    for a in (e, 1 - e): out_(a, zs, (mid, zt), .22, .15, .16)                                      # 第一层拱
    z1 = p.SILL + g.uniform(2.4, 4.0); N.strand(np.c_[np.full(3, mid), np.linspace(p.SILL, z1 + .03, 3)], .155, .205, .10); zq = (zs + zt) / 2      # 主干往上长粗一点，把分叉的根包住，接口上不露台阶
    for q in ((e + mid) / 2, (1 - e + mid) / 2): N.strand(lead((mid, z1), (q, zq), 9, .9), .19, .13, .10); y = p.SILL + g.uniform(.8, 2.0); N.strand(np.c_[np.full(3, q), np.linspace(p.SILL, y, 3)], .13, .12, .06); [N.strand(lead((q, y), (q + s * (mid - e) * .24, (y + zq) / 2 + g.uniform(0, .8)), 7, .85), .12, .08, .06) for s in (-1, 1)]
    N.flame(mid, z1 + (zt - z1) * .16, .20, (zt - z1) * .52, .10, .08, 7)
    L = Z - zt                                                                                          # 往上再叠两层拱，一层比一层收得高
    for j, (q0, q1, r) in enumerate(((zt - 1.5, zt + L * .50, .18), (zt + L * .36, Z, .155))): m2 = mid + g.uniform(-.07, .07); [out_(a, q0, (m2, q1), r, r * .65, .15) for a in (e * (.9 - .15 * j), 1 - e * (.9 - .15 * j))]; b0 = zt if j == 0 else zt + L * .50; N.strand(np.c_[np.linspace(mid if j == 0 else m2, m2, 4), np.linspace(b0, b0 + (q1 - b0) * .45, 4)], .17, .15, .12) if j == 0 else None; [N.strand(lead((m2 if j else mid, b0 + (.0 if j else (q1 - b0) * .30)), (m2 + s * .25, min(Z, q1 + L * .10)), 9, .85), .15, .09, .12) for s in (-1, 1)]
    tracery(N, (.04, .96), p.SILL, Z, 3, 2.15 if not far else 2.8, .098, -.06, g, 6 if not far else 4, motif=.95, small=.72, low=8 if 0 < i < 6 else 5)
    B = Net(K, W); tracery(B, (.03, .97), p.SILL, Z, 6 if not far else 4, 1.25 if not far else 2.0, .046, -.62, g, 4, DIA, .70 if not far else .4, .70, low=4)
    return N.m, B.m


def p_skin(i):
    from lace import Skin
    return Skin(lambda f, z, o: p.wall(i + np.asarray(f), z, o), .01, .05)


def dado():
    """墙脚的矮墙和窗台：一圈线脚，一间里一排盲窗格。"""
    g = M(); s = np.linspace(0, p.NR - 1, (p.NR - 1) * 9 + 1); prof = [(.95, p.DADO - .05), (.95, 1.62), (.62, 1.78), (.62, 2.95), (.74, 3.05), (.80, 3.2), (.98, 3.32), (.98, 3.5), (.40, 3.56), (-.45, 3.56), (-.45, p.DADO - .05)]
    g.put(k.grid(np.stack([p.wall(s, np.full(len(s), z), o - .15) for o, z in prof], 1)[:, ::-1]))
    for i in range(1, p.NR - 2):
        W = float(np.linalg.norm(p.FOOT[i + 1] - p.FOOT[i])); N = Net(p_skin(i), W); n = 5
        for j in range(n): f = (j + .5) / n * (1 - 2.6 / W) + 1.3 / W; w = (1 - 2.6 / W) / n; N.flame(f, 1.84, w * .72, 1.06, .035, .49, 6)
    return g.put(N.m)


def crest():
    """灯罩的沿：一道厚边，上头一排焰。"""
    g = M(); s = np.linspace(0, p.NR - 1, (p.NR - 1) * 7 + 1); sec = np.array([(-.32, -.28), (.40, -.28), (.52, .05), (.30, .34), (-.32, .30)]); z = p.top(s); P = p.wall(s, z, .05); T = unit(np.gradient(P, axis=0)); N = SHADE.normal(s, z); g.put(sweep(P, sec[::-1, ::-1], up=UP))
    q = np.linspace(.15, p.NR - 1.15, 84); B = p.wall(q, p.top(q) + .25, .05); T = unit(np.gradient(B, axis=0)); a, b = c.spike(.62, 1.9, .34, 6), c.spike(.44, 1.15, .34, 6)
    for i in range(len(q)): n = unit(np.cross(T[i], UP)); g.put(b if i % 2 else a, k.frame(B[i], T[i], -n, UP))
    return g


def hook():
    """最远那根肋的梢头弯过来，像挂灯的钩：断环台就吊在上头。"""
    g = M(); i = 11; Z = p.top(i); B = p.wall(i, Z, p.PROUD); d = B - p.wall(i, Z - 2, p.PROUD); H = p.HUB + [0, 0, 5.6]; C = k.curve(np.array([p.wall(i, Z - 5, p.PROUD), p.wall(i, Z - 2, p.PROUD), B, B + unit(d) * 5.0 + [0, -1.2, 1.2], (B + H) / 2 + [2.2, 0, 7.2], H + [1.0, 3.2, 5.6], H + [.2, .9, 3.2], H]), 40); T = unit(np.gradient(C, axis=0)); side = unit(np.cross(T, UP)); r = np.linspace(.62, .34, 40)
    for a in (0, 1, 2): q = a * 2 * math.pi / 3 + np.linspace(0, 2.4, 40); n = unit(np.cross(side, T)); g.put(tube(C + (side * np.cos(q)[:, None] + n * np.sin(q)[:, None]) * (r * .62)[:, None], r * .60, 7, up=UP))
    for a in range(7): z = p.top(11) * (.40 + .085 * a); q = p.wall(11, z, p.PROUD + .5); n = SHADE.normal(11.0, z); t = unit(p.wall(11, z + .5) - p.wall(11, z)); g.put(sweep(k.curve(np.array([q - n * .3, q + n * .55 + t * .7, q + n * .95 + t * 1.9]), 7), HEX, up=t, scale=np.linspace(.17, .02, 7)))       # 沿上一枚枚往外撇的尖
    for t in (.40, .52, .64, .76, .88): j = int(t * 39); g.put(lathe([(r[j] * 1.25, -.22), (r[j] * 1.55, 0), (r[j] * 1.25, .22)], 9, close=True), k.frame(C[j], side[j], unit(np.cross(T[j], side[j])), T[j]))
    return g


def parts():
    o = {}
    for i in range(p.NR): o[f'肋_{i:02d}'] = Part('灯罩', [(rib(i), '石')])
    for i in range(p.NR - 1): a, b = bay(i, rng(70 + i)); o[f'格栅_{i:02d}'] = Part('灯罩', [(a, '银')]); o[f'细格_{i:02d}'] = Part('灯罩', [(b, '细银')])
    o['矮墙'] = Part('灯罩', [(dado(), '石')]); o['灯罩沿'] = Part('灯罩', [(crest(), '银')]); o['灯钩'] = Part('灯罩', [(hook(), '石')]); return o


if __name__ == '__main__': [print(n, sum(2 * len(m.arrays()[1]) + len(m.arrays()[2]) for m, _ in q.meshes)) for n, q in parts().items()]
