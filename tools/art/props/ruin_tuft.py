#!/usr/bin/env python3
"""石头缝里、墙脚下长出来的草：ruin_tuft.py breach [--out 文件夹]。
草叶的贴图用场景资产师的 zc_grass（不另做），这里只管长在哪儿：照这一件自己的形状去找——土挨着石头的那条线上、石头缝的泥里。
出 <out>/models/zc_ruin_breach_tuft.glb，材质名 zc_grass，跟 zc_ruin_breach 放在同一个位置就对上；点色跟 zc_grass 一样（红 = 让风吹动多少）。"""
import argparse
from grass import Clump, maps
from lib import *

# 每件：种子；脚下几撮大的、几撮小的；缝里几撮；只在这几段里长（x 从哪到哪，越靠前的段越要紧）
PLAN = {
    'breach': dict(seed=5, foot=(4, 11), joint=5, top=3, zones=[(-2.35, -1.55), (0.95, 1.35), (-0.45, 0.05), (2.0, 2.45)]),
    'heap': dict(seed=11, foot=(3, 10), joint=3, top=2, zones=[(-1.5, -1.15), (0.1, 0.5), (1.75, 2.1)]),
    'mill': dict(seed=17, foot=(4, 11), joint=2, top=0, zones=[(-1.50, -1.12), (-0.62, -0.38), (1.28, 1.55)], keep_off=(0.36, 1.26)),
    'well': dict(seed=29, foot=(3, 10), joint=0, top=0, zones=[(-1.75, -1.35), (-0.45, -0.15), (0.95, 1.4)]),
    'corner': dict(seed=37, foot=(4, 11), joint=4, top=2, zones=[(-0.55, -0.1), (-1.9, -1.4), (0.9, 1.4)]),
    'prop': dict(seed=41, foot=(3, 11), joint=4, top=2, zones=[(0.75, 1.15), (-2.0, -1.5), (2.2, 2.6)]),
    'stack': dict(seed=43, foot=(4, 10), joint=0, top=0, zones=[(-2.46, -2.24), (-1.64, -1.40), (0.68, 1.12)], keep_off=(-1.30, 0.56), shift=(0.44, 0, 0)),      # shift：和 sets/ruins.py 里那一套挪得一样多
    'trough': dict(seed=47, foot=(4, 10), joint=0, top=0, zones=[(-1.52, -1.02), (-0.40, -0.14), (0.86, 1.26)], keep_off=(-0.02, 0.80)),
    'quern': dict(seed=53, foot=(3, 8), joint=0, top=0, zones=[(0.0, 0.3), (-0.9, -0.6), (0.8, 1.05)]),
    'slip': dict(seed=59, foot=(4, 11), joint=4, top=3, zones=[(0.80, 1.20), (-2.1, -1.6), (1.7, 2.1)]),
    'sweep': dict(seed=61, foot=(3, 8), joint=0, top=0, zones=[(-0.95, -0.35), (1.1, 1.7)]),
    'quarry': dict(seed=89, foot=(3, 10), joint=0, top=0, zones=[(-1.75, -1.30), (1.70, 2.05), (-0.45, -0.15)], keep_off=(0.20, 1.25)),      # 圆圈前头不长草
    'sledge': dict(seed=97, foot=(3, 9), joint=0, top=0, zones=[(-1.55, -1.15), (1.60, 1.95), (0.05, 0.35)]),
    'wheel': dict(seed=101, foot=(4, 11), joint=0, top=0, zones=[(-1.35, -0.95), (0.95, 1.30), (-0.15, 0.20)]),
    'flume': dict(seed=103, foot=(4, 10), joint=0, top=0, zones=[(-1.95, -1.40), (1.05, 1.60), (-0.25, 0.20)]),
    'winch': dict(seed=107, foot=(3, 10), joint=0, top=0, zones=[(-1.25, -0.80), (0.95, 1.45), (-0.15, 0.25)]),
    'split': dict(seed=109, foot=(4, 11), joint=0, top=0, zones=[(-1.60, -1.15), (1.05, 1.45), (0.10, 0.35)]),
    'weir': dict(seed=113, foot=(0, 0), joint=5, top=3, zones=[(-1.10, -0.55), (1.75, 2.15), (-1.80, -1.35)]),      # 脚在水里，只在缝里和顶上长
    'dugout': dict(seed=127, foot=(3, 9), joint=0, top=0, zones=[(-1.90, -1.45), (1.25, 1.65), (-0.95, -0.65)]),
    'face': dict(seed=131, foot=(4, 11), joint=3, top=3, zones=[(-2.95, -2.35), (2.05, 2.55), (-0.75, -0.35)]),
    'cage': dict(seed=137, foot=(4, 11), joint=2, top=0, zones=[(-1.60, -1.15), (1.45, 1.85), (-0.45, -0.10)]),
    'hammer': dict(seed=139, foot=(3, 9), joint=0, top=0, zones=[(-1.95, -1.50), (-0.60, -0.20), (1.30, 1.60)]),
    'barred_one': dict(seed=149, foot=(4, 11), joint=0, top=0, zones=[(2.35, 2.70), (1.62, 1.84), (1.18, 1.34)], keep_off=(-2.0, 1.12)),      # 梁底下人要钻，不长草
    'grown': dict(seed=151, foot=(4, 11), joint=0, top=0, zones=[(-1.60, -1.28), (0.95, 1.40), (-0.48, -0.16)]),      # 掉下来那块的沟槽前头不长草
    'slide': dict(seed=157, foot=(5, 13), joint=4, top=3, zones=[(-3.05, -2.35), (-1.75, -1.10), (1.25, 1.75), (2.35, 2.70)], keep_off=(-0.55, 1.15)),      # 掏空的那一截底下不长草，要透天
    'shaft': dict(seed=163, foot=(4, 11), joint=2, top=0, zones=[(-2.45, -2.05), (-0.35, -0.02), (1.95, 2.45)], sod=(24, 30, 0.62),      # 顶上那层草皮、滑下来的那块，都长着草
                  hang=(1.95, [(-0.19, 0.42, 0.62), (-0.17, 0.10, 0.36), (-0.15, -0.20, 0.20), (0.12, 0.66, 0.52), (0.36, 0.67, 0.18), (0.61, 0.66, 0.40), (0.88, 0.64, 0.24)])),      # 草皮底下吊着的须根：从多高往上找、每一处的 x、z、多长
    'gable': dict(seed=67, foot=(5, 16), joint=8, top=3, zones=[(-3.3, -2.7), (0.7, 1.3), (-1.3, -0.8), (2.5, 2.9)]),
    'window': dict(seed=71, foot=(4, 10), joint=3, top=3, zones=[(-8.3, -7.8), (-7.0, -6.6), (-9.0, -8.6)], keep_off=(-6.35, -4.35)),      # 影子怪贴墙那一段不长草
    'drywell_base': dict(seed=73, foot=(3, 10), joint=3, top=0, zones=[(-0.90, -0.50), (1.05, 1.40), (0.10, 0.40)]),
    'hatch_base': dict(seed=79, foot=(4, 11), joint=3, top=1, zones=[(-1.00, -0.60), (0.05, 0.35), (1.00, 1.35)]),
    'barred_base': dict(seed=83, foot=(4, 12), joint=2, top=1, zones=[(-2.40, -1.90), (1.90, 2.30), (1.15, 1.50)], keep_off=(-1.05, 1.05)),      # 口子当中人要走，不长草
}


def ask(s, p):
    s.L.what_near.argtypes = [C.c_int, F, F]
    out = np.zeros((len(p), 3), np.float32)
    s.L.what_near(len(p), np.ascontiguousarray(p, np.float32), out)
    return out


def march(s, p, d, steps=160):
    """一排点顺着 d 往前走，走到碰上为止；没碰上的扔掉"""
    p, live = p.astype(np.float32).copy(), np.ones(len(p), bool)
    for _ in range(steps):
        h = ask(s, p)[:, 0]
        p[live] += (np.maximum(h, 0.0015)[:, None] * d * 0.9)[live]
        live &= h > 0.002
        if not live.any():
            break
    e = 0.012
    n = np.stack([ask(s, p + np.eye(3)[k] * e)[:, 0] - ask(s, p - np.eye(3)[k] * e)[:, 0] for k in range(3)], 1)
    ok = ~live & (p[:, 1] > s.lo[1] + 0.03)
    return p[ok], (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))[ok]


def scatter(r, p, weight, many, apart):
    """挑 many 个：越合适的越先挑，彼此离开 apart 米"""
    got = []
    for i in np.argsort(-(weight + 0.35 * r.random(len(p)))):
        if len(got) == many:
            break
        if all(np.linalg.norm(p[i] - p[j]) > apart for j in got):
            got.append(i)
    return p[got]


def tuft(c, at, size, many, out=0.0):
    """一撮：三样叶子，长的往左搭，短的暗的窝在根上。out = 从墙缝里往外伸几成"""
    r = c.r
    for k in range(many):
        g = (k + r.uniform(0.1, 0.9)) / many
        root = at + r.normal(0, 0.013 + 0.02 * size, 3) * [1, 0.15 + out, 0.7]
        long, kink = size * r.uniform(0.55, 1.15), (r.uniform(0.5, 0.75), r.uniform(50, 95)) if k % 6 == 3 else None
        face = r.normal(0, 42) * (1 - out) + out * r.normal(70, 34)
        lean = (-20 + 62 * g) * (1 - out) + out * r.uniform(28, 74) + r.uniform(-6, 6)
        c.blade(root, long, r.uniform(0.0115, 0.0150), lean, face, r.uniform(35, 95) * (0.4 if kink else 1), ['叶甲', '叶乙', '叶丙', '叶丁', '枯叶'][r.integers(5)], rings=5 if long > 0.2 else 4,
                twist=(r.choice([-1, 1]) * r.uniform(40, 85), r.uniform(-60, 60)), power=r.uniform(1.4, 2.2), kink=kink, soft=0.7)
    for k in range(int(many * 0.8)):
        root = at + r.normal(0, 0.016 + 0.03 * size, 3) * [1, 0.1 + out, 0.6]
        c.blade(root, size * r.uniform(0.28, 0.62), r.uniform(0.0125, 0.0185), r.uniform(-28, 52) * (1 - out) + out * r.uniform(30, 85), r.normal(0, 50) * (1 - out) + out * r.normal(80, 40), r.uniform(20, 70), '暗叶' if k % 4 else '枯叶', rings=4,
                twist=(r.choice([-1, 1]) * r.uniform(45, 88), r.uniform(-50, 50)), power=r.uniform(1.4, 2.2), soft=0.4)


def grow(name):
    plan, s = PLAN[name], Shape('ruin_' + name)
    r = np.random.default_rng(plan['seed'])
    c = Clump(plan['seed'], maps()[1])
    r = c.r
    box = lambda n: s.lo + (s.hi - s.lo) * r.random((n, 3))
    zone = lambda p: np.max([(1 - 0.12 * i) * ((p[:, 0] > a) & (p[:, 0] < b)) for i, (a, b) in enumerate(plan['zones'])], 0)
    # 脚下：从上往下看，落在土上、又紧挨着石头的
    p = box(9000); p[:, 1] = s.hi[1]
    p, n = march(s, p, np.array([0, -1, 0]))
    off = plan.get('keep_off', (0, 0))                      # 这一段脚下和墙面上不长
    ok = (p[:, 0] < off[0]) | (p[:, 0] > off[1]) | (p[:, 1] > 2.8)
    p, n = p[ok], n[ok]
    w = ask(s, p)
    ok = (n[:, 1] > 0.55) & (w[:, 2] < 0.05) & (w[:, 1] > 0.006) & (w[:, 1] < 0.055)
    low = ok & (p[:, 1] < 0.32)
    q = p[low]
    front = np.clip(q[:, 2] / s.hi[2], -0.6, 1)
    big, small = plan['foot']
    A = scatter(r, q, zone(q) + 0.30 * front, big, 0.38)
    far = np.min(np.linalg.norm(q[:, None] - A[None], axis=2), 1) if len(A) else np.full(len(q), 9.0)      # 脚在水里的件，脚下一撮也不长
    B = scatter(r, q[far > 0.07], (0.5 * zone(q) + 0.35 * front + 0.6 * np.exp(-far / 0.30))[far > 0.07], small, 0.12)
    for i, a in enumerate(A):
        tuft(c, a - [0, 0.012, 0], [0.40, 0.33, 0.28, 0.24, 0.24][i], [13, 10, 9, 8, 8][i])
    for a in B:
        z = r.uniform(0.09, 0.19)
        tuft(c, a - [0, 0.008, 0], z, int(4 + 18 * z))
    # 顶上积了土的窝里：矮的，顶着天看得见
    hi = p[ok & (p[:, 1] > 0.62)]
    for a in scatter(r, hi, zone(hi), plan['top'], 0.45) if len(hi) and plan['top'] else []:
        tuft(c, a - [0, 0.010, 0], r.uniform(0.15, 0.24), 6)
    # 草皮：剩下的老地面、连草滑下来的土块，一丛挨一丛；长在边上的往外耷拉
    sod = 0
    if plan.get('sod'):
        big, small, low = plan['sod']
        on = (n[:, 1] > np.where(p[:, 1] > 2.1, 0.34, 0.62)) & (w[:, 2] < 0.05) & (w[:, 1] > 0.004) & (p[:, 1] > low)      # 半腰只长在平一点的地方：长在陡面上，黑乎乎一团像乱涂的
        q, edge = p[on], np.clip((0.90 - n[on][:, 1]) / 0.35, 0, 1)
        near = np.clip(q[:, 2] / s.hi[2], -0.6, 1)
        A2 = scatter(r, q, 0.55 * edge + 0.30 * near, big, 0.17)
        for a in A2:
            tuft(c, a - [0, 0.014, 0], r.uniform(0.20, 0.38), int(r.integers(8, 12)), 0.38 * float(np.clip(a[2] / s.hi[2] + 0.25, 0, 1)))
        for a in scatter(r, q, 0.25 * near, small, 0.11):
            tuft(c, a - [0, 0.010, 0], r.uniform(0.10, 0.19), 5)
        sod = big + small
    if plan.get('hang'):
        y, where = plan['hang']
        for x, z, l in where:
            q, _ = march(s, np.array([[x, y, z]], np.float32), np.array([0, 1, 0]))
            for k in range((2 if l < 0.3 else 3) if len(q) else 0):      # 弯弯曲曲、有长有短，最长的那根只有一根
                c.blade(q[0] + [r.normal(0, 0.014), 0.02, r.normal(0, 0.014)], l * (1.0 if k == 0 else r.uniform(0.35, 0.7)), r.uniform(0.0130, 0.0175), 180 + r.uniform(-15, 15), r.uniform(-60, 60), r.uniform(-24, 24), '暗叶', rings=6,
                        twist=(r.uniform(30, 80), r.uniform(-60, 60)), power=1.3, kink=(r.uniform(0.3, 0.7), r.uniform(-36, 36)), soft=0.25)
    # 缝里：从镜头这边看过去，露着泥的
    if plan['joint']:
        q = box(7000); q[:, 2] = s.hi[2]
        q, n = march(s, q, np.array([0, 0, -1]))
        w = ask(s, q)
        ok = (w[:, 1] > 0.006) & (w[:, 1] < 0.05) & (q[:, 1] > 0.30) & (n[:, 1] > -0.35) & ((q[:, 0] < off[0]) | (q[:, 0] > off[1]))
        for a in scatter(r, q[ok], 0.4 * zone(q[ok]), plan['joint'], 0.40):
            tuft(c, a - [0, 0, 0.010], r.uniform(0.13, 0.22), 6, 0.85)
    m = c.done()
    m['v'] = m['v'] + np.float32(plan.get('shift', (0, 0, 0)))
    print('    %s：%d 撮，%d 个三角' % (name, len(A) + len(B) + plan['top'] + plan['joint'] + sod, len(m['f'])))
    return m


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('names', nargs='+'); a.add_argument('--out', default=os.path.join(OUT, 'kit'))
    o = a.parse_args()
    for name in o.names:
        write_glb(os.path.join(o.out, 'models', 'zc_ruin_%s_tuft.glb' % name), 'zc_grass', [('zc_ruin_%s_tuft' % name, grow(name))])
