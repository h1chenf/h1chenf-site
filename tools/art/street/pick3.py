"""还是那条街，把用户单挑的三张图里的东西放进去（Fable 这一支，12-26）：
B4 那对眼睛镶在招牌上（招牌改成横的，不写字）；F1 泰坦的酒杯立在远处，换掉那座塔；E3 的老梅换掉那棵树。月亮是画上去的，在 looks 里。
街心另外站一个全黑的人，看黑剪影在这种画法里站不站得住，不是主角的造型。镜头、房子、门口的人、灯、车都不动。
用法：STREET_WORK=~/work/street_pick pick3.py      存成另一条街，之后照 README 拆层（形、倒、天、日、灯）
      STREET_WORK=~/work/street_pick pick3.py 月 [采=24]      月夜那张的月光：月亮画在天上哪儿，光就从哪儿来（不用 cam.py 里左后方那个月亮）"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build as b
from build import A, S, at, bar, block, disc, join, k, loft, solid, tone, unit
import cam, person
BLACK = (.50, 7.00, 158.0)          # 全黑的人站哪儿（往右、往里几米），身子转多少度：背对着镜头，朝着梅和远处的杯子
MOON_AT = (1320, 84, 23)          # 月亮画在画面上哪儿（1920×1080 里的横、竖、半径）：杯子右边那条天里，梅枝后头
def spot(x, y, deep):
    """画面上的一点、离镜头往里 deep 米 → 世界里的点。摆梅枝的时候照着画面摆。"""
    d = ray(x, y); return tuple(A(*cam.EYE) + d * (deep / d[1]))
def ray(x, y):
    """画面上的一点 → 从镜头看出去的方向。"""
    u, w = (x - 960 + cam.SHIFT[0] * 1920) / cam.F, (540 + cam.SHIFT[1] * 1920 - y) / cam.F; c, s = math.cos(math.radians(cam.YAW)), math.sin(math.radians(cam.YAW)); return unit(A(u * c + s, -u * s + c, w))


# ---------- B4：一对眼睛，镶在横牌上 ----------
def eye(put, mirror):
    """一只眼：杏仁形的白石眼球，一圈浅色的环套着深红的眼珠，上下两排铜睫毛。put 把眼睛自己的 (右, 上, 朝外) 放到牌子上。mirror：左眼和右眼对着长。"""
    a, hu, hl = .225, .112, .082; top = lambda u: hu * (1 - (u / a) ** 2) ** .78; low = lambda u: -hl * (1 - (u / a) ** 2) ** .9
    U = np.linspace(-a, a, 21); T = np.linspace(0, 1, 9); X = np.array([[[u * mirror, low(u) + (top(u) - low(u)) * t, .004 + .030 * (1 - (u / a) ** 2) ** .6 * math.sin(math.pi * t) ** .7] for t in T] for u in U]); V, F, C = solid(k.grid(X if mirror > 0 else X[::-1])); put('眼白_眼', (V, F, C))
    c = A(.012 * mirror, .012); disc_ = lambda r0, r1, z: solid(k.lathe([(r0, z - .004), (r0, z), (r1, z), (r1, z - .004)] if r0 > 0 else [(0, z), (r1, z), (r1, z - .004)], 28, 0, False)); onto = lambda m: (m[0] + [c[0], c[1], 0], m[1], m[2])
    put('眼圈_眼', onto(disc_(.066, .086, .040))); put('眼珠_眼', onto(disc_(.026, .066, .043))); put('眼仁_眼', onto(disc_(0, .026, .046)))
    L = [loft(np.array([[u * mirror, f(u) + s * .006, .012] for u in np.linspace(-a, a, 25)]), disc(.0075, 5), (0, 0, 1)) for f, s in ((top, 1), (low, -1))]          # 上下两道铜边
    for f, s, n, long in ((top, 1, 11, (.060, .105)), (low, -1, 9, (.036, .060))):          # 睫毛：一根根尖的，往外撑开，中间的长
        for u in np.linspace(-a * .86, a * .86, n):
            e = 1e-3; d = unit(A(-(f(u + e) - f(u - e)) / (2 * e), 1.0)) * s; d = unit(d + A(u / a * .35, 0)); n_ = long[0] + (long[1] - long[0]) * (1 - (u / a) ** 2); p = A(u, f(u) + s * .004); q = p + d * n_; L.append(loft(np.array([[p[0] * mirror, p[1], .012], [(p[0] + q[0]) / 2 * mirror, (p[1] + q[1]) / 2, .013], [q[0] * mirror, q[1], .010]]), np.array([(.016, -.004), (.016, .004), (-.016, .004), (-.016, -.004)]), (0, 0, 1), np.array([1.0, .55, .06])))
    put('铜_睫', join(L))
def sign(xf, x, z):
    y0, y1, t = -1.34, -.20, .56; bz = z - .13 - t          # 横牌：从哪儿到哪儿（往外是负的）、多高
    S.put('铁_牌臂', join([bar((x, 0, z), (x, y0 - .08, z), .022, .022), loft(A((x, -.01, z - .34), (x, -.22, z - .22), (x, -.44, z - .02)), disc(.009, 6), (1, 0, 0)), solid(block((x - .04, -.02, z - .40), (x + .04, .02, z + .08), .008))]), xf); [S.put('铁_牌链', bar((x, y, z - .01), (x, y, z - .13), .012, .02, (1, 0, 0), 0), xf) for y in (y0 + .12, y1 - .12)]
    S.put('木_牌框', join([bar((x, y, bz - .02), (x, y, bz + t + .02), .058, .045, (0, 1, 0)) for y in (y0, y1)] + [bar((x, y0 - .05, q), (x, y1 + .05, q), .062, .05) for q in (bz, bz + t)]), xf); S.put('牌_牌面', solid(block((x - .016, y0 + .02, bz + .02), (x + .016, y1 - .02, bz + t - .02), .004)), xf)
    for side in (-1, 1): yc = (y0 + y1) / 2 - side * .275; eye(lambda n, m, yc=yc: S.put(n, m, lambda V: xf(np.c_[x - .016 - V[:, 2], yc - V[:, 0], bz + t / 2 + V[:, 1]])), side)          # 牌子朝街口那面：右手边是往外


# ---------- F1：泰坦的酒杯，换掉远处那座塔 ----------
def goblet(x=34.4, y=168.0):
    X = at(x, y, 0, 14); prof = np.array([(11.5, 0), (12.2, 1.8), (11.6, 3.4), (8.6, 5.0), (5.8, 7.6), (4.6, 11.5), (4.1, 22), (4.0, 33), (4.6, 36.5), (6.4, 38.6), (6.9, 40), (6.3, 41.4), (4.6, 43.2), (4.2, 46.5), (5.0, 49.5), (8.2, 52.2), (12.4, 55.2), (15.2, 58.8), (16.5, 62.5), (16.9, 65.2), (16.3, 66.0), (15.8, 65.1), (14.0, 61)]); S.put('塔_杯', solid(k.lathe(prof, 32, 0, True)), X)          # 碗浅、柄粗，柄中间一道箍；底座让房子挡着
    g = k.rng(7); near = math.radians(-102.2 - 14)          # 杯子朝镜头的那一边（杯子自己的角度）
    for da, z1, w in ((-52, 24, 1.2), (-6, 33, .9), (47, 20, 1.4)):          # 三道水从杯沿漫出来，直落下去
        a = near + math.radians(da); p = A(16.75 * math.cos(a), 16.75 * math.sin(a)); S.put('瀑_杯', loft(np.array([[*p, 65.6], [*p * 1.012, 55], [*p * 1.018, 42], [*p * 1.02, z1]]), np.array([(w / 2, -.2), (w / 2, .2), (-w / 2, .2), (-w / 2, -.2)]), (*unit(p), 0), np.array([.75, 1.0, 1.2, 1.4])), X)
    L = []
    for i in range(150):          # 杯沿上一圈林子：远看只是一排小疙瘩，才显得杯子大
        a = g.uniform(0, 2 * np.pi); r = g.uniform(15.9, 16.7); h = g.uniform(.6, 1.7) * (1.8 if g.random() < .10 else 1); m = solid(k.lathe([(g.uniform(.5, 1.0), 0), (g.uniform(.35, .8), h * .6), (0, h)], 6)); L.append((m[0] + [r * math.cos(a), r * math.sin(a), 65.8], m[1], m[2]))
    for da, w, h in ((-24, 2.6, 1.5), (21, 1.8, 2.6), (74, 2.2, 1.3)):          # 几间小屋
        a = near + math.radians(da); m = solid(block((-w / 2, -w / 3, 0), (w / 2, w / 3, h), .05)); L.append((m[0] + [16.2 * math.cos(a), 16.2 * math.sin(a), 65.8], m[1], m[2]))
    S.put('林_杯沿', join(L), X)


# ---------- E3：老梅，换掉那棵树 ----------
def plum(x=2.95, y=7.55, seed=9):
    g = k.rng(seed); L, tw = [], []          # tw：能开花的细枝
    def limb(P, w0, w1, knob=.10):          # 一段一段直着走，拐弯是硬的
        P = np.asarray(P, float); Q = [P[0]]
        for a, c in zip(P[:-1], P[1:]): m = max(int(round(np.linalg.norm(c - a) / .20)), 1); Q += [a + (c - a) * i / m for i in range(1, m + 1)]
        Q = np.array(Q); Q[1:-1] += g.normal(0, .010, (len(Q) - 2, 3)); s = np.linspace(w0, w1, len(Q)) * (1 + knob * g.normal(0, 1, len(Q))).clip(.6, 1.5); t = unit(Q[-1] - Q[0]); L.append(loft(Q, disc(1.0, 8 if w0 > .05 else 6 if w0 > .02 else 5), (0, .15, 1) if abs(t[2]) < .6 else (1, .13, .1), s)); return Q
    def twigs(Q, w, every=.25, long=(.26, .60), deep=0, start=0.0):          # 梅的小枝直着往上蹿；start：前面多长一段不长小枝
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; u = d[-1] * start + g.uniform(.08, every)
        while u < d[-1]:
            p = np.array([np.interp(u, d, Q[:, i]) for i in range(3)]); a = g.uniform(0, 2 * np.pi); way = unit(A(.60 * math.cos(a), .35 * math.sin(a), 1.0) + g.normal(0, .18, 3)); n = g.uniform(*long); mid = p + way * n * .55; tip = mid + unit(way + g.normal(0, .38, 3) + [0, 0, .25]) * n * .45; T = limb([p, mid, tip], w, w * .35, .05); tw.append(T)
            if deep < 1 and g.random() < .45: twigs(T, w * .62, .22, (.13, .28), deep + 1)
            u += g.uniform(.6, 1.4) * every
    fork = (2.45, 7.40, 2.50)
    limb([(x, y, -.05), (x - .10, y - .02, .50), (x + .09, y - .05, 1.05), (x - .13, y - .08, 1.62), (x - .40, y - .13, 2.10), fork], .215, .105, .13)          # 老干：粗，歪着往左上去
    limb([(x - .02, y - .06, 1.30), (x - .22, y - .16, 1.52), (x - .27, y - .20, 1.74)], .075, .058, .04)          # 一截断了的老枝
    plan = [([fork, (2.05, 7.28, 2.92), (1.62, 7.18, 3.02), (1.22, 7.08, 3.30), (.85, 7.0, 3.34), (.50, 6.92, 3.62), (.20, 6.85, 3.60)], .074, .016, .45),          # 最长的一枝：从杯子底下横过去，伸到左边屋顶前头
            ([fork, spot(1335, 340, 7.45), spot(1318, 250, 7.50), spot(1376, 172, 7.55), spot(1394, 96, 7.60), spot(1432, 26, 7.62)], .070, .014, .25),          # 往上，从月亮右边绕过去
            ([(2.80, 7.46, 1.75), (3.25, 7.60, 2.30), (3.30, 7.66, 2.95), (3.72, 7.78, 3.45), (3.62, 7.84, 4.20), (3.95, 7.95, 4.75)], .068, .016, .15),          # 往右上去
            ([(3.02, 7.50, 1.15), (3.45, 7.30, 1.55), (3.85, 7.18, 1.50), (4.10, 7.05, 1.85)], .050, .014, .2),          # 低处往右探出来的一枝
            ([spot(1376, 172, 7.55), spot(1420, 130, 7.60), spot(1452, 138, 7.62), spot(1486, 88, 7.66)], .032, .010, 0), ([(.85, 7.0, 3.34), (.62, 6.90, 3.05), (.34, 6.82, 3.08)], .028, .010, 0), ([(3.30, 7.66, 2.95), (3.02, 7.72, 3.40), (3.10, 7.80, 3.95)], .030, .010, 0)]
    for P, w0, w1, start in plan: twigs(limb(P, w0, w1), .014, start=start)
    S.put('树皮_树', join(L)); S.put('树皮_树', join([loft(A((x + .12 * math.cos(a), y + .12 * math.sin(a), .18), (x + .27 * math.cos(a), y + .27 * math.sin(a), .03), (x + .46 * math.cos(a), y + .46 * math.sin(a), -.05)), disc(1.0, 6), (0, 0, 1), np.array([.10, .065, .02])) for a in np.arange(5) * 1.257 + .4]))
    P, C_, n = [], [], 0; ring = lambda c, e1, e2, r, m=8: c + r * (np.cos(np.arange(m) * 2 * np.pi / m)[:, None] * e1 + np.sin(np.arange(m) * 2 * np.pi / m)[:, None] * e2); fan = lambda c, R: (np.vstack([c, R]), np.c_[0 * np.arange(len(R)), np.arange(len(R)) + 1, (np.arange(len(R)) + 1) % len(R) + 1])
    for T in tw:          # 花：五瓣，朝着看的人；还有没开的花苞
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = g.uniform(.03, .12)
        while u < d[-1]:
            p = np.array([np.interp(u, d, T[:, i]) for i in range(3)]) + g.normal(0, .012, 3); nrm = unit(unit(A(*cam.EYE) - p) + g.normal(0, .40, 3)); e1 = unit(np.cross(nrm, A(.3, .2, 1))); e2 = np.cross(nrm, e1); s = g.uniform(.82, 1.18)
            if g.random() < .60:
                t0 = g.uniform(0, 2 * np.pi)
                for i in range(5): c = p + .034 * s * (math.cos(t0 + i * 1.2566) * e1 + math.sin(t0 + i * 1.2566) * e2) + nrm * i * 4e-4; P.append(fan(c, ring(c, e1, e2, .027 * s)))
                c = p + nrm * .004; C_.append(fan(c, ring(c, e1, e2, .010 * s, 6)))
            else: c = p; P.append(fan(c, ring(c, e1, e2, .015 * s, 6)))
            u += g.uniform(.06, .16)
    for name, Q in (('花_梅', P), ('蕊_梅', C_)): S.put(name, join([(V, F, tone(V)) for V, F in Q]))
    print('梅：细枝', len(tw), '花和苞', len(P), '花心', len(C_))


# ---------- 街心一个全黑的人 ----------
_things = b.things
def things():
    _things(); t = math.radians(BLACK[2]); c, s = math.cos(t), math.sin(t)
    for n, p in person.parts().items(): S.put('黑_人', p, lambda V: np.c_[V[:, 0] * c - V[:, 1] * s + BLACK[0], V[:, 0] * s + V[:, 1] * c + BLACK[1], V[:, 2] + .005])


if __name__ == '__main__':
    if '月' in sys.argv[1:]: import layers; cam.MOON = tuple(ray(*MOON_AT[:2])); layers.light('月', int(dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a).get('采', 24)))
    else: import json; b.sign, b.tower, b.tree, b.things = sign, goblet, plum, things; b.store(b.build()); json.dump(MOON_AT, open(f'{b.WORK}/月.json', 'w'))
