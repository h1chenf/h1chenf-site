"""占位：裙子、吊线、裁衣台、主角和裁缝先用简单形体顶着，只为看大形的位置、大小和前后。
正式的裙子在 dress.py；这里的东西不进交付。单跑这个文件会打印每件的点数和范围。"""
import math, numpy as np
import kit as k, dress as d
from kit import M, A, lathe, tube, box, noise1, ss

# 名字: 脖子断口的位置 x, y, z；缩放；朝向(度)；裙长；岁数(1 大人，0 小时候)
DRESS = dict(
    A=(-3.2, 1.7, 6.2, 1.05, 35, 2.5, 1), B=(-1.53, 4.7, 5.57, 1, 180, 2.3, 1), C=(1.71, 4.7, 5.37, 1, 0, 2.4, 1), D=(4.58, 4.7, 5.39, 1, -127, 2.6, 1), E=(-6.04, 4.8, 4.04, 1, 38, 2.6, 1),
    F=(-3.47, 11.6, 5.3, .85, 10, 2.2, .8), G=(3.72, 11.6, 6.35, .85, -10, 2.2, .8), H=(-.76, 11.5, 3.25, .68, 5, 2.1, .5), I=(.96, 11.8, 3.05, .57, -8, 2.0, .3), J=(4.2, 11.5, 3.5, .79, -20, 2.3, .7),
    K=(-5.4, 10.2, 2.9, .8, 20, 2.2, .7), L=(-6.3, 10, 1.7, .62, 25, 2.0, .4), M=(5.47, 10.5, 1.05, .45, -10, 2.0, 0), N=(6.3, 10.5, 1.0, .45, -30, 1.9, 0))
# 后厅加深以后，远处的裙子不缩小，改成往里挪：图上还在原来的位置，真的有十几二十米远
DEEPER = dict(F=1, G=1, H=.95, I=.92, J=1, K=1, L=.92, M=.85, N=.85)
CAM_D, CAM_Z = 16.0, 1.055


def placed():
    """每件裙子最后摆在哪。"""
    out = dict(DRESS)
    for n, s1 in DEEPER.items():
        x, y, z, s, yaw, L, _ = DRESS[n]; q = s1 / s
        out[n] = (x * q, (y + CAM_D) * q - CAM_D, CAM_Z + (z - CAM_Z) * q, s1, yaw, L, 1 if s1 >= .95 else .8)
    for n, fx, z, L in (('M', 1.02, 2.05, 1.75), ('N', 1.04, 1.95, 1.65)):
        x, y, _, s, yaw, *_ = out[n]; out[n] = (x * fx, y, z, s, yaw, L, .6)
    return out


def dress(name, spec):
    """人台加两层破裙摆，再垂几根布条。"""
    x, y, z, s, yaw, L, age = spec; g = np.random.default_rng(ord(name)); V, Q = d.torso(age).mesh(h=2.0); m = M().add(V / 100, Q)
    q = np.linspace(0, 1, 97)[:-1]; a = 2 * np.pi * q
    for lay, (length, waist) in enumerate(((L * .50, 1.0), (L * .86, .84))):
        tips = 5 if lay == 0 else 6; tip = np.abs(((q * tips + ord(name) * .13 + lay * .3) % 1) * 2 - 1) ** 1.3; hem = length * (.74 + .34 * tip + .05 * noise1(q * 31, ord(name))); rows = []
        for v in np.linspace(0, 1, 20):
            e = ss(0, .2, v); r = (.14 + (.245 * waist - .14) * e + (.10 if lay == 0 else .085) * v) * (1 + (.055 + .05 * v) * np.sin(a * (15 if lay == 0 else 12) + lay) * e)
            rows.append(np.stack([r * np.sin(a), -r * .78 * np.cos(a), -.69 - hem * v], -1))
        R = np.array(rows); m.put(k.grid(np.concatenate([R, R[:, :1]], 1)))
    for i in range(4 if s > .7 else 2):
        t = g.uniform(0, 2 * np.pi); u = np.linspace(0, 1, 14); length = L * g.uniform(1.0, 1.42); w = .055 * (1 - .75 * u) * (1 + .5 * noise1(u * 7, i)); x0, y0 = .24 * math.sin(t), -.18 * math.cos(t); zz = -.9 - length * u; dx = .04 * noise1(u * 4, i + 9)
        m.put(k.grid(np.stack([np.stack([x0 + dx - w, 0 * u + y0, zz], -1), np.stack([x0 + dx + w, 0 * u + y0 + .02, zz], -1)], 1)))
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); turn = np.array([[c, n, 0], [-n, c, 0], [0, 0, 1.0]])
    return M().put(m, lambda P: (np.asarray(P) * s) @ turn + A(x, y, z))


def overskirt(spec):
    """最近那件外头罩着的一大片黑裙，往左飘。"""
    x, y, z, s, *_ = spec; q = np.linspace(0, 1, 40); rows = []
    for v in np.linspace(0, 1, 26):
        th = math.radians(-150) + q * math.radians(170); r = .19 + .24 * ss(0, .16, v) + .10 * v; f = 1 + .10 * np.sin(q * 50) * v; length = 2.35 * (.80 + .2 * np.sin(q * 7 + 1))
        rows.append(np.stack([r * np.sin(th) * f - 1.15 * v ** 1.35 * (1 - .35 * q), -r * .8 * np.cos(th) * f - .03, -.70 - length * v * .93], -1))
    return M().put(k.grid(np.array(rows)), lambda P: np.asarray(P) * s + A(x, y, z))


def threads(where):
    """吊裙子的线，和从裙子里拖到地上的线。"""
    m = M(); g = np.random.default_rng(3)
    for x, y, z, s, *_ in where.values():
        m.put(tube([(x, y, z - .02), (x, y, z + .55 * s)], .012 * s + .004, 6))
        for _ in range(4): m.put(tube([(x, y, z + .5 * s), (x + g.uniform(-.55, .55), y + g.uniform(-.3, .3), 16)], .0075, 5))
        if s > .9:
            for _ in range(3): dx, dy = g.uniform(-.2, .2), g.uniform(-.15, .15); m.put(tube([(x + dx, y + dy, z - 1.8), (x + dx * 1.2, y + dy, max(.02, z - g.uniform(3.6, 5.6)))], .006, 5))
    return m


def table():
    """近景左前角的裁衣台：线轴、小油灯、搭在台边的半件裙子。"""
    m = M(); x0, x1, y0, y1, zt = -7.15, -4.5, -4.55, -3.75, -.20; m.put(box((x0, y0, zt - .09), (x1, y1, zt), .02, 2)); m.put(box((x0 + .1, y0 + .08, zt - .34), (x1 - .1, y1 - .08, zt - .09), .02, 1))
    for x in (x0 + .16, x1 - .16):
        for y in (y0 + .14, y1 - .14): m.put(lathe([(.07, -1.9), (.05, -1.7), (.085, -1.5), (.05, -1.2), (.09, -.8), (.06, -.6), (.09, -.4)], 10), k.move((x, y, zt)))
    for x, h, r in ((x0 + .42, .30, .085), (x0 + .66, .20, .10), (x0 + .94, .24, .07)): m.put(lathe([(r * 1.35, 0), (r * 1.35, .03), (r, .05), (r * 1.05, h / 2), (r, h - .05), (r * 1.35, h - .03), (r * 1.35, h)], 16), k.move((x, y0 + .45, zt)))
    m.put(lathe([(.10, 0), (.12, .03), (.05, .07), (.035, .16), (.10, .21), (.13, .27), (.11, .32), (.05, .35), (.07, .38), (.085, .47), (.05, .60), (.04, .66)], 16), k.move((x0 + 1.45, y0 + .42, zt)))
    rows = [[[x1 - 1.05 + .85 * q + .05 * math.sin(q * 9 + v * 3), y0 + .55 - .62 * min(v * 2.2, 1) - .03 * math.sin(q * 14), zt + .03 + .05 * math.sin(q * 11) - max(v - .45, 0) * 1.9 * (1 + .25 * math.sin(q * 7))] for q in np.linspace(0, 1, 24)] for v in np.linspace(0, 1, 9)]
    m.put(k.grid(np.array(rows))); return m


def person(x, height, y=0.0, skirt=False):
    """一个比大小用的人。"""
    s = height / 1.75; F = k.sk.Field(); limb = lambda P, r, r2=None: F.chain(A(*P) * 100, r, r2, side=(1, 0, 0), k=3)
    F.ellipsoid((0, 0, 163), (8, 9.5, 11.5), side=(1, 0, 0), k=2); limb([(0, .01, 1.50), (0, 0, 1.40), (0, 0, 1.20), (0, 0, 1.02), (0, 0, .90)], A(5, 17, 14.5, 12.5, 15), A(5, 10, 10, 9, 10))
    for q in (-1, 1): limb([(q * .08, 0, .90), (q * .10, 0, .48), (q * .11, 0, .06)], A(8.5, 6, 4.5)); limb([(q * .19, 0, 1.41), (q * .24, 0, 1.12), (q * .25, -.05, .84)], A(5, 4, 3.2))
    if skirt: limb([(0, 0, 1.02), (0, 0, .7), (0, 0, .35), (0, 0, .04)], A(12, 19, 27, 33), A(9, 15, 21, 26))
    V, Q = F.mesh(h=2.2); return M().add(V / 100 * s + A(x, y, 0), Q)


def parts():
    """{名字: (网格, 材质)}。材质的深浅在 preview.py。"""
    W = placed(); P = {'裙子_' + n: (dress(n, w), '裙') for n, w in W.items()}
    P['吊线'] = (threads(W), '线'); P['裙子_A_罩裙'] = (overskirt(W['A']), '罩裙'); P['裁衣台'] = (table(), '近景'); P['乐池'] = (box((-14, -9, -2.12), (14, -2.4, -2.10)), '罩裙')
    P['主角'] = (person(-3.0, 1.75), '主角'); P['裁缝'] = (person(2.4, 2.62, skirt=True), '裁缝'); return P


if __name__ == '__main__':
    for n, (m, _) in parts().items(): V = m.arrays()[0]; print(n, len(V), '点', V.min(0).round(2), V.max(0).round(2))
