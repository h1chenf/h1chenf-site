"""台阶顶上左右各一把大挂锁：一人半高，锁梁和锁身都被蜡封住了，只从蜡缝里露出半张银面和它自己的小钥匙孔。
概念图上这里是两团带圆洞的蜡堆，看不出是什么；圆洞正好是锁梁。
单位米，做在原点上，正面朝镜头，再摆到平台上。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from forms import both
from kit import M, A, unit, rng, ss, noise1, sweep, tube, rim, resample, box, circle
from flow import Vat, TAU
from plan import ZL
X, Y = 12.15, 16.75                                        # 立在哪
BW, BD, BH, FOOT = 2.50, 1.66, 2.05, .34                   # 锁身宽、厚、高，底下石座多高
RC, RT = .92, .21                                          # 锁梁弯的半径、多粗


def metal():
    """锁身、锁梁、正面的一圈边和小钥匙孔。"""
    g, dk = M(), M(); z0 = FOOT; f = -BD / 2; g.put(box((-BW / 2, f, z0), (BW / 2, BD / 2, z0 + BH), .22, 4)); zc = z0 + BH + .50; a = np.linspace(-.05, math.pi + .05, 40); P = np.c_[RC * np.cos(a), 0 * a, zc + RC * np.sin(a)]; P = np.vstack([[RC, 0, z0 + BH - .1], P, [-RC, 0, z0 + BH - .1]]); g.put(sweep(P, circle(RT, 14), up=(0, -1, 0)))
    O = k.rect(BW - .34, BH - .34, .18, 4) + [0, z0 + BH / 2]; g.put(rim(resample(O, .12), .035, f - .01, 8)); g.put(rim(resample(k.rect(BW - .52, BH - .52, .12, 4) + [0, z0 + BH / 2], .12), .016, f - .01, 6))
    s = .046; K = (p.key(40) - [0, p.SZ]) * s + [0, z0 + BH / 2 - .44]; g.put(rim(resample(k.offset(K, .055), .05), .042, f - .02, 8)); g.put(rim(resample(k.offset(K, .13), .05), .016, f - .015, 6)); L = K; dk.put(M().add(np.vstack([np.c_[L[:, 0], np.full(len(L), f - .012), L[:, 1]], [[0, f - .012, L[:, 1].mean()]]]), np.c_[np.arange(len(L)), (np.arange(len(L)) + 1) % len(L), np.full(len(L), len(L))]))
    for i in range(10): a_ = TAU * i / 10; g.put(c.leaf(.13, .30, .3, 7, .2), k.frame((.30 * math.cos(a_), f - .02, z0 + BH / 2 + .02 + .52 * math.sin(a_)), (-math.sin(a_), 0, math.cos(a_)), (0, 1, 0), (math.cos(a_), 0, math.sin(a_))))
    return g, dk


def wax():
    """蜡从锁梁顶上倒下来：梁上积着厚厚一圈，圈里的洞还空着；顺着锁身往下漫，正面当中豁开一块，露出钥匙孔；脚下摊到石座外头。"""
    V = Vat((-2.5, -1.9, -.1), (2.5, 1.6, 4.4), .028); g = rng(12); zc, zt = FOOT + BH + .50, FOOT + BH; V.box((-9, -9, -9), (9, 9, .02)); V.box((-1.95, -1.15, -1), (1.95, 1.05, FOOT), .06); V.box((-BW / 2, -BD / 2, FOOT), (BW / 2, BD / 2, zt), .16); a = np.linspace(-.05, math.pi + .05, 26); P = np.c_[RC * np.cos(a), 0 * a, zc + RC * np.sin(a)]
    V.slab(lambda X, Y, Z: np.sqrt((np.sqrt(X ** 2 + np.maximum(Z - zc, -.55) ** 2) - RC - .05) ** 2 + Y ** 2) - (RT + .05 + .15 * ss(-.2, .9, (Z - zc) / RC) + .03 * noise1(X * 4 + 5, 5)), (-1.6, -.7, zt - .1), (1.6, .7, zc + RC + .7)); V.slab(lambda X, Y, Z: (np.sqrt((X / 1.42) ** 4 + (Y / 1.0) ** 4 + ((Z - zt + .02) / .30) ** 4) ** .5 - 1) * .3, (-1.7, -1.3, zt - .5), (1.7, 1.3, zt + .5)); L = []
    for i in range(30): b = math.pi * g.uniform(.02, .98); w = g.uniform(.06, .14); L.append(dict(x=(RC + .06) * math.cos(b), y=-.12 - .2 * g.random(), z=zc + (RC + .10) * math.sin(b) + .1, r=w, L=g.uniform(.4, 2.4), seed=i, wob=.18, hang=g.uniform(.1, .5) * (.4 + abs(math.cos(b))), wide=1.6, k=w * .5))
    for i in range(46):                                                                                 # 锁身四周：两边长、当中短，把钥匙孔让出来
        u = g.uniform(-1.3, 1.3); w = g.uniform(.07, .16); far = abs(u - .08) / 1.2; L.append(dict(x=u, y=-.75, z=zt + .22, r=w, L=.35 + .25 * g.random() + 3.0 * ss(.36, .75, far) * g.uniform(.6, 1.2), seed=60 + i, wob=.14, wide=1.8, k=w * .5, hang=.2))
    for i in range(26): e = g.choice((-1, 1)); w = g.uniform(.08, .17); L.append(dict(x=e * 1.15, y=g.uniform(-.7, .8), z=zt + .22, r=w, L=g.uniform(1.0, 4.2), dx=e, dy=-.2, seed=120 + i, wob=.2, wide=1.9, k=w * .5, hang=.3))
    V.pour(L); return V.mesh(.4)


def parts():
    g, dk = metal(); w = wax(); st = box((-1.95, -1.15, -.1), (1.95, 1.05, FOOT), .06, 2); at = k.move((X, Y, ZL), 1, -.16); P = lambda *q: both('锁', *[(M().put(m, at), x) for m, x in q]); return {'挂锁': P((g, '银'), (dk, '石暗'), (st, '石')), '蜡_挂锁': both('蜡', (M().put(w, at), '蜡'))}


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n, m.arrays()[0].min(0).round(2), m.arrays()[0].max(0).round(2)) for m, x in q.meshes])
