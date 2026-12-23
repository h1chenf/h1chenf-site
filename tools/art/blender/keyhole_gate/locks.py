"""台阶顶上左右各一把大挂锁：一人半高，锁梁和锁身都被蜡封住了，只从蜡缝里露出一小块银面和它自己的小钥匙孔。
概念图上这里是两团带圆洞的蜡堆，看不出是什么；圆洞正好是锁梁。
单位米，做在原点上，正面朝镜头，再摆到平台上。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from forms import both
from kit import M, A, unit, rng, ss, noise1, sweep, tube, rim, resample, box, circle
from melt import tallow, runs, TAU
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
    """锁身上扣着一层，正面豁开，露出银面；锁梁上半圈积着厚厚一层，沿外边挂几道，圈里留空；脚下摊开。"""
    m = M(); g = rng(12); m.put(tallow(1.30, FOOT + BH + .05, 700, .22, 4.2, (12, .35, 1.75, .20, .17), (12, .8, 2.2, .12, .09), .20, gap=1.25, taper=.06, foot=.34, sq=.62, na=130, ds=.045, by=1.30, bare=True)); zc = FOOT + BH + .50; ch = []; a = np.linspace(-.30, math.pi + .30, 60); q = np.clip(np.sin(a), 0, 1); r = 100 * RT + 4 + 15 * q ** .7 + 3.0 * noise1(a * 3.3, 5) + 1.5 * noise1(a * 8, 6); R = RC + .10 * q
    ch.append((np.c_[R * np.cos(a), 0 * a, zc + R * np.sin(a)], r, r * 1.02, None))
    for i in range(11): b = .10 + (math.pi - .20) * (i + g.uniform(.2, .8)) / 11; o = A((RC + .24) * math.cos(b), -.24, zc + (RC + .16) * math.sin(b)); L = g.uniform(.30, .80) * (.35 + 1.0 * abs(math.cos(b))); u = np.linspace(0, 1, 11); q = o + np.c_[.16 * L * np.sign(math.cos(b)) * ss(0, .6, u), -.04 * np.sin(math.pi * u), -L * u]; w = g.uniform(8, 12) * (1 - .35 * ss(.1, .7, u)); w[-3:] = np.array([.80, .86, .58]) * w[0]; ch.append((q, w, None, None))
    m.put(k.wax(ch, 3.2, 6)); return m


def parts():
    g, dk = metal(); w = wax(); st = box((-1.95, -1.15, -.1), (1.95, 1.05, FOOT), .06, 2); at = k.move((X, Y, ZL), 1, -.16); P = lambda *q: both('锁', *[(M().put(m, at), x) for m, x in q]); return {'挂锁': P((g, '银'), (dk, '石暗'), (st, '石')), '蜡_挂锁': both('蜡', (M().put(w, at), '蜡'))}


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n, m.arrays()[0].min(0).round(2), m.arrays()[0].max(0).round(2)) for m, x in q.meshes])
