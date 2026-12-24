"""门前的台子、两段台阶、台阶两边的矮墙、台阶两旁一层层的石座。都在门自己的坐标里做，右边一份、左边镜像。"""
import math, numpy as np
import plan as p, kit as k, forms as f, shrine
from forms import Part, tube, rim, resample
from kit import M, A, box, lathe
from plan import ZL, ZM, STEP, T, VT, VM0, VM1, VF, N1, N2, SA, SB, DEEP, INNER, OUTER


def flight(v0, n, z0, u0, u1, deep, r=.028):
    """一段台阶：立面直上直下，棱倒圆，接住上头来的光，远看一道细细的亮线。v0：第一级立面在哪。deep：最上一级往里多深。"""
    P = [(v0, z0 - .05)]
    for i in range(n):
        v, z = v0 + i * T, z0 + (i + 1) * STEP; P += [(v, z - STEP * .5), (v, z - 1.5 * r)] + [(v + r - r * math.cos(a), z - r + r * math.sin(a)) for a in np.radians((0, 30, 60, 90))] + [(v + T - .02, z) if i < n - 1 else (v + deep, z)]
    P = np.array(P); U = np.linspace(u0, u1, int((u1 - u0) / .9) + 1); return k.grid(np.stack([np.repeat(U[:, None], len(P), 1), np.repeat(P[None, :, 0], len(U), 0), np.repeat(P[None, :, 1], len(U), 0)], -1)[:, ::-1])


def wing(u, q, v1, z1, v0, z0, w=.46, h=.62):
    """台阶边上的矮墙：顺着台阶斜下来，上头一条压顶。q：墙在 u 的哪一边。"""
    g = M(); a, b = sorted((u, u + q * w)); e = .07
    for (x0, x1, lo, hi) in ((a, b, -1.2, h), (a - e, b + e, h - .02, h + .17)):
        X = np.array([[(x0, v1, z1 + lo), (x1, v1, z1 + lo), (x1, v1, z1 + hi), (x0, v1, z1 + hi)], [(x0, v0, z0 + lo), (x1, v0, z0 + lo), (x1, v0, z0 + hi), (x0, v0, z0 + hi)]]); t = np.linspace(0, 1, 9)[:, None, None]; X = X[0] * (1 - t) + X[1] * t; n = 4; i = np.arange(8)[:, None]; j = np.arange(4)[None]; j2 = (j + 1) % 4; g.add(X.reshape(-1, 3), np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4)); g.add(X[-1], [[0, 1, 2, 3]]); g.add(X[0], [[3, 2, 1, 0]])
    return g


def post(u, v, z0, h=1.15, w=.40):
    """矮墙两头的方柱。"""
    g = box((u - w, v - w, z0), (u + w, v + w, z0 + .16), .03); g.put(box((u - w * .82, v - w * .82, z0 + .14), (u + w * .82, v + w * .82, z0 + h), .03)); g.put(box((u - w, v - w, z0 + h), (u + w, v + w, z0 + h + .14), .04)); g.put(box((u - w * .8, v - w * .8, z0 + h + .13), (u + w * .8, v + w * .8, z0 + h + .24), .04)); return g


def stairs(): return flight(VF + T, N2, 0, *SB, 1.9).put(flight(VM0 + T, N1, ZM, *SA, 1.0))


def body():
    """台子和石座：大块的石头，边上压一圈线脚。蜡会把大半盖住。"""
    g = M(); a, b = p.LEDGE_U; e = .10
    def slab(u0, u1, v0, v1, z, foot=True):
        g.put(box((u0, v0, 0), (u1, v1, z - .30), .03)); g.put(box((u0 - e, v0 - e, z - .32), (u1 + e, v1, z - .20), .03)); g.put(box((u0 - e * 1.8, v0 - e * 1.8, z - .21), (u1 + e * 1.8, v1, z), .05, 2))
        if foot: g.put(box((u0 - e * 1.4, v0 - e * 1.4, 0), (u1 + e * 1.4, v1, .26), .04))
    slab(a - .5, SA[0] + .1, VT - .02, DEEP, ZL); slab(SA[1] - .1, b + 1.2, VT - .02, DEEP, ZL); g.put(box((SA[0], VT + .5, 0), (SA[1], DEEP + .6, ZL - .004)))
    for q in INNER + OUTER: slab(*q)
    g.put(box((SB[0], VM1 + .3, 0), (SB[1], VT, ZM - .005))); g.put(box((SA[0], VM0 + 2.5, 0), (SA[1], VT + 1, ZM + 1)))
    u0, u1, v0, _, z = OUTER[1]                                                                       # 矮池正面一排小小的盲拱
    n = 9; w = (u1 - u0) / n
    for i in range(n): u = u0 + w * (i + .5); g.put(rim(resample(k.flame(w * .80, 1.25, 9, (u, .42)), .2), .045, v0 - .02, 5)); g.put(tube([(u0 + w * i, v0 - .02, .3), (u0 + w * i, v0 - .02, z - .3)], .05, 6, up=(1, 0, 0)))
    return g


def walls():
    g = M(); h = 1.15
    g.put(wing(SA[0], -1, VT - .1, ZL, VM0 + .5, ZM + STEP * .3)); g.put(wing(SB[0], -1, VM1 - .1, ZM, VF + .5, STEP * .3)); g.put(wing(SA[1], 1, VT - .1, ZL, VM0 + .5, ZM + STEP * .3))                                                        # 外头那半边下段没有矮墙：蜡从那儿漫下来
    for u, v, z in ((SA[0] - .25, VT + .3, ZL), (SA[0] - .25, VM0 + .25, ZM), (SB[0] - .25, VM1 + .2, ZM), (SB[0] - .25, VF + .1, 0), (SA[1] + .25, VT + .3, ZL), (SA[1] + .25, VM0 + .25, ZM)): g.put(post(u, v, z, h if z != 0 else .95))
    P = [(SA[1] + .9, VT + .2), (p.LEDGE_U[1] + .9, VT + .2)]; u = np.linspace(P[0][0], P[1][0], 11); g.put(box((P[0][0], VT + .08, ZL), (P[1][0], VT + .36, ZL + .16), .03)); g.put(box((P[0][0], VT + .04, ZL + 1.0), (P[1][0], VT + .40, ZL + 1.16), .04))      # 台子外头那半边的栏杆
    for a, b in zip(u[:-1], u[1:]): g.put(rim(resample(k.flame((b - a) * .84, .86, 9, ((a + b) / 2, ZL + .15)), .12), .040, VT + .22, 5)); g.put(tube([(a, VT + .22, ZL + .1), (a, VT + .22, ZL + 1.05)], .05, 6, up=(1, 0, 0)))
    return g


def small():
    """台阶脚下的小件：尖碑、高脚烛台、瓮；外侧那一大块蜡顶上也站着三只烛台。返回 (石, 烛台盘子在哪 [(u, v, z, 盘子多大)...])。"""
    g = M(); L = []; g.put(shrine.obelisk(2.15), k.move((-.05, VF - .1, 0)))
    for u, v, z, h, r in ((1.75, VF - .55, 0, 2.05, .24), (.95, VF + .5, 0, 1.55, .17), (-14.3, -10.9, 0, 1.75, .19), (3.0, VT + .9, ZL, 2.15, .21), (-3.3, -3.6, ZL, 1.55, .17), (4.7, -1.1, ZL, 1.7, .17), (9.55, -14.85, 4.36, 1.65, .10), (8.55, -13.7, 4.12, 1.35, .09), (12.1, -14.3, 4.22, 1.7, .11)): g.put(shrine.stand(h, r), k.move((u, v, z))); L.append((u, v, z + h - .03, r * 1.9))
    g.put(shrine.urn(1.7), k.move((3.05, VF + 1.1, 0))); g.put(shrine.urn(1.35), k.move((SB[0] - 1.35, VF + 3.4, 0))); return g, L


def parts(): return {'台阶': shrine.pair('台阶', (stairs(), '石阶')), '台子': shrine.pair('台阶', (body(), '石')), '矮墙': shrine.pair('台阶', (walls(), '石')), '小件': shrine.pair('小件', (small()[0], '石'))}


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]))
