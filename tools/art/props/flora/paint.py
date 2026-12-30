"""几样常用的料子：窄叶子、杆子、穗子、撕断的茬。每样收 (宽, 高) 像素，还回颜色、高低（毫米）、糙、湿、缝暗。
颜色只当明暗用（进游戏一律变灰），留一点点黄绿的差别，火照着的时候才看得见。
明暗的规矩：根上压黑，一半的叶子整片暗、不反光，只有几片留亮，亮也只亮在上半截和水淌过的地方。"""
import numpy as np
from kit import bell, fbm, noise, step

GREEN = np.array([0.93, 1.06, 0.62])
STRAW = np.array([1.12, 1.00, 0.72])
BROWN = np.array([1.22, 0.98, 0.66])


def grid(w, h):
    """x 横着 -1 到 1，s 从根（图的底下）到梢 0 到 1"""
    return np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h)


def tint(t, a, b, k):
    """明暗 t 染一点点颜色：k = 0 偏 a，1 偏 b"""
    return t[..., None] * (a * (1 - k[..., None]) + b * k[..., None])


def leaf(seed, real, tone=0.17, dry=0.3, fold=0.30, rib=1.0, dim=False, foot=(0.10, 0.55), black=0.88, tip=0.45, spots=16, veins=4, streak=1.0, rot=0.0, fine=1.0):
    """一片长叶子。tone 干了的地方多亮，dry 黄了几成（从梢往下、从边往里黄），fold 中间折多深，fine 纤维画多细（一厘米来宽的窄叶子给 0.35，画细了屏幕上发花），dim 整片压黑不反光，foot 根上黑到哪儿、black 黑几成，tip 梢上再亮几成"""
    def paint(w, h):
        x, s = grid(w, h)
        mw, ml = real
        y = s * ml                                                    # 走到第几毫米
        r = np.random.default_rng(seed)
        sway = x + 0.10 * noise(y / 90, 0 * s + 3.3, seed)              # 主脉不是一条直线
        ax = np.abs(sway)
        side = np.sign(sway)
        # 高低：中间折下去，主脉一道圆棱压在沟底，两边几股平行的细脉，边上往回卷，干了的地方皱
        vein = 0.5 + 0.5 * np.cos(ax * np.pi * 2 * veins + 0.8 * noise(y / 130, side * 2 + 7, seed + 3))
        old = fbm(sway * 1.1 + 5, y / 170, seed + 4, 4) * 0.55 + 1.9 * (s - (1.12 - dry)) + 0.75 * step(0.45, 1.0, ax) * (dry + 0.25) + 0.25 * noise(sway * 3.0, y / 28, seed + 6)
        old = step(-0.22, 0.30, old)                                  # 边界是硬的：枯的一块和还没枯的一块
        rim = bell(old - 0.42, 0.20)                                  # 两块交界一道深边
        hgt = (-fold * (1 - ax) * mw / 2 * (0.75 + 0.25 * noise(y / 200, 0 * s, seed + 8)) + 0.40 * rib * bell(sway, 0.10) + 0.11 * vein * step(1.0, 0.75, ax)
               + 0.9 * step(0.72, 1.0, ax) * noise(y / 60, side * 3.0, seed + 9)
               + old * (0.35 * noise(sway * 1.4, y / 9, seed + 5) + 0.22 * noise(sway * 4, y / 22, seed + 7)))
        fibre = fbm(sway * 7 * fine, y / 90, seed + 1, 3) * 0.6 + noise(sway * 14 * fine, y / 210, seed + 2) * 0.4
        t = tone * (0.50 + 0.50 * old) * (1 + 0.24 * fibre + 0.20 * (vein - 0.5)) * (1 - 0.55 * fine * rim) * (1 + 0.55 * rib * bell(sway, 0.085)) * (1 - 0.28 * bell(ax - 0.17, 0.06))
        t = t * (1 + 0.20 * step(0.70, 0.98, ax))
        # 病斑：顺着脉长的长点子，实心、毛边，外头淡淡一圈浅
        for k in range(spots):
            cx, cy = r.uniform(-0.95, 0.95), r.uniform(0.10, 0.99) * ml
            a, b = r.uniform(0.05, 0.16), r.uniform(6, 30)
            q = np.sqrt(((sway - cx) / a) ** 2 + ((y - cy) / b) ** 2) + 0.55 * noise(sway * 9, y / 5, seed + 40 + k) + 0.35 * noise(sway * 3, y / 16, seed + 60 + k)
            t = t * (1 - r.uniform(0.35, 0.66) * step(1.15, 0.45, q)) * (1 + 0.22 * bell(q - 1.45, 0.3))
            hgt = hgt - 0.12 * step(1.1, 0.4, q)
        bad = step(0.62 - rot, 0.80 - rot, 0.5 + 0.5 * fbm(sway * 1.6 + 9, y / 55, seed + 12, 4)) if rot else 0 * s      # 沤烂了的地方
        t = t * (1 - 0.70 * bad)
        # 根上黑，梢上亮
        low = step(foot[1], foot[0], s + 0.06 * fibre)
        t = t * (1 - black * low) * (1 + tip * step(0.55, 0.95, s))
        # 水：顺着沟淌，一段一段的，滑
        run = streak * step(0.36, 0.08, np.abs(sway + 0.10 * noise(y / 55, 0 * s + 1, seed + 9))) * step(-0.10, 0.25, noise(y / 60, 0 * s + 5, seed + 10))
        bead = streak * step(0.30, 0.62, noise(sway * 3.2, y / 6.5, seed + 11)) * (1 - run)
        rough = 0.60 + 0.16 * old + 0.08 * fibre - 0.26 * run - 0.14 * bead
        damp = 0.40 + 0.35 * run + 0.15 * bead
        mute = np.maximum(1.0 if dim else 0.0, step(foot[1] + 0.12, foot[1] - 0.12, s))
        rough, damp = rough + (0.92 - rough) * mute, damp * (1 - 0.90 * mute)
        if dim:
            t = t * 0.42
        ao = (1 - 0.30 * bell(ax - 0.12, 0.10)) * (1 - 0.55 * low)
        return dict(c=tint(t, GREEN, STRAW, np.clip(old, 0, 1)), h=hgt, rough=rough, damp=damp, ao=ao, real=real)
    return paint


def cane(seed, real, nodes, tone=0.20, foot=(0.06, 0.38), sheath=0.55, mould=1.0, ring=1.0, scale=1.0, mark=1.0):
    """杆子。x 是绕着一圈，nodes 是节在几成高。每个节上头包着一截叶鞘，鞘口一道边；节底下一圈发黑，mark 黑多少（重了像竹子）"""
    def paint(w, h):
        x, s = grid(w, h)
        mw, ml = real
        y = s * ml
        a = x * np.pi
        cx, cy = np.cos(a) * 1.6, np.sin(a) * 1.6                       # 绕一圈接得上
        fibre = 0.6 * noise(cx * 5 + 9, cy * 5 + y / 700, seed) + 0.4 * noise(cx * 11, cy * 11 + y / 420, seed + 1)
        hgt = 0.10 * fibre
        t = tone * (1 + 0.20 * fibre)
        wrap = 0 * s
        cut = list(nodes) + [1.0]
        for k, n in enumerate(nodes):
            top = n + (cut[k + 1] - n) * (sheath + 0.25 * noise(np.array(k * 1.7), np.array(2.5), seed + 2))
            lip = top - (0.10 * (cut[k + 1] - n)) * (0.5 + 0.5 * np.cos(a - 1.3 - 2.4 * k))      # 鞘口是斜的
            on = step(n, n + 2.0 / ml, s) * step(lip + 1.5 / ml, lip - 1.5 / ml, s)
            wrap = np.maximum(wrap, on)
            d = (s - n) * ml
            hgt = hgt + ring * (0.85 * bell(d, 3.2) - 0.30 * bell(d + 5.5, 3.0))
            t = t * (1 - 0.62 * mark * bell(d + 7, 7) - 0.25 * mark * bell(d - 3, 2.0)) * (1 - 0.40 * mark * bell((s - lip) * ml, 2.2))
        hgt = hgt + 0.55 * wrap
        t = t * (0.80 + 0.32 * wrap)
        spot = step(0.35, 0.62, noise(cx * 2.4, cy * 2.4 + y / 16, seed + 3)) * step(0.0, 0.5, noise(cx, cy + y / 130, seed + 4))      # 霉点
        t = t * (1 - 0.55 * mould * spot)
        low = step(foot[1], foot[0], s + 0.05 * fibre)
        t = t * (1 - 0.86 * low) * scale
        return dict(c=tint(t, GREEN * 0.5 + STRAW * 0.5, STRAW, wrap), h=hgt, rough=0.72 + 0.10 * fibre + 0.12 * low, damp=0.30 + 0.2 * low, ao=1 - 0.5 * low, real=real)
    return paint


def lock(seed, real, tone=0.17, dark=0.45):
    """湿透的一绺穗毛：细丝黏成几股，股和股中间黑，尖上白"""
    def paint(w, h):
        x, s = grid(w, h)
        y = s * real[1]
        bend_ = x + 0.35 * noise(y / 30, 0 * s, seed) * s
        strand = noise(bend_ * 2.6, y / 60, seed + 1)
        hair = noise(bend_ * 7, y / 26, seed + 2) * 0.6 + noise(bend_ * 12 + s * 3, y / 14, seed + 3) * 0.4
        seedy = bell(((y / 9.0 + 0.5 * np.sign(x)) % 1.0) - 0.5, 0.22) * step(0.75, 0.2, np.abs(x)) * step(0.85, 0.5, s)      # 贴着轴的小粒
        t = tone * (dark + (1 - dark) * step(-0.35, 0.45, strand)) * (1 + 0.45 * hair) * (0.55 + 0.75 * s) * (1 - 0.45 * seedy)
        hgt = 0.9 * strand + 0.35 * hair + 0.5 * seedy
        return dict(c=tint(np.maximum(t, 0.004), BROWN, STRAW, np.clip(s, 0, 1)), h=hgt, rough=0.78 - 0.16 * step(0.1, 0.6, strand), damp=0.45 + 0 * s, ao=0.55 + 0.45 * step(-0.6, 0.2, strand), real=real)
    return paint


def snap(seed, real, tone=0.26):
    """折断的地方撕开的纤维"""
    def paint(w, h):
        x, s = grid(w, h)
        f = noise(x * 6, s * 1.5, seed) * 0.6 + noise(x * 13, s * 3, seed + 1) * 0.4
        t = tone * (1 + 0.55 * f) * (0.35 + 0.65 * step(0.0, 0.5, s))
        return dict(c=tint(np.maximum(t, 0.004), STRAW, STRAW, s * 0), h=0.7 * f, rough=0.86 + 0.05 * f, damp=0.2 + 0 * s, ao=0.6 + 0.4 * step(0, 0.4, s), real=real)
    return paint


def pad(seed, real, spokes=22, tone=0.17, rot=0.45, wet=1.0, spin=0.0):
    """枯了的荷叶，正中是杆子头。脉从正中放出去，半路上一分二；叶肉一块一块地烂，脉两边先黑；边上焦，皱得最厉害"""
    def paint(w, h):
        X, Y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h * 2)
        X, Y = X / 0.97, Y / 0.97
        u = np.hypot(X, Y)
        a = (np.arctan2(Y, X) / (2 * np.pi)) % 1.0
        R = real[0] / 2 * 0.97                                       # 半径，毫米
        ribs = spokes // 2
        wob = 0.10 * noise(X * 3 + 5, Y * 3, seed) * u
        k = a * ribs + wob
        near = np.abs(k - np.round(k)) / ribs * 2 * np.pi * u * R      # 离最近那根主脉几毫米
        thick = 5.2 * (1 - 0.72 * np.clip(u, 0, 1.1)) + 0.8
        main = np.exp(-(near / thick) ** 2)
        fork = step(0.50, 0.66, u)                                   # 半路上分的岔
        off = np.abs(k - np.floor(k) - 0.5)                            # 0 在两根脉正中
        twig = np.exp(-(((0.5 - off) - 0.24 * step(0.50, 1.05, u)) / ribs * 2 * np.pi * u * R / 2.0) ** 2) * fork
        net = 1 - step(0.02, 0.22, np.abs(noise(X * R / 11, Y * R / 11, seed + 1))) * step(0.02, 0.22, np.abs(noise(X * R / 9 + 40, Y * R / 9, seed + 2)))
        cx, cy = np.cos(a * 2 * np.pi), np.sin(a * 2 * np.pi)
        ray = fbm(cx * 3.2 + 9, cy * 3.2 + u * 0.9, seed + 3, 4)                    # 顺着脉一绺一绺地枯，不是一块块的花斑
        old = 0.75 * ray + 0.35 * fbm(X * 2.4 + 9, Y * 2.4, seed + 13, 4) + 0.50 * (u - 0.50)
        patch = step(-0.16, 0.26, old)
        rag = 0.6 * fbm(cx * 4.4 + 20, cy * 4.4 + u * 1.6, seed + 4, 4) + 0.5 * fbm(X * 4.6, Y * 4.6, seed + 14, 4)
        dead = step(0.60 - rot * 0.5, 0.78 - rot * 0.5, 0.5 + 0.5 * rag + 0.22 * (u - 0.45))      # 沤黑的
        rim_ = 0.6 * np.exp(-((old - 0.05) / 0.05) ** 2)
        crease = noise(k * 1.0 + 3, u * R / 9, seed + 5) * 0.6 + noise(X * R / 26, Y * R / 26, seed + 6) * 0.8 + 0.4 * noise(X * R / 9, Y * R / 9, seed + 7)      # 干出来的皱
        hgt = 2.6 * main + 1.5 * twig + 0.22 * net - 2.0 * (0.5 - off) * u * 2.4 * 2 + crease * (0.5 + 1.6 * u ** 2) * (0.5 + 0.7 * patch)
        t = tone * (0.42 + 0.58 * patch) * (1 + 0.30 * fbm(X * 9, Y * 9, seed + 8, 3)) * (1 - 0.40 * rim_)
        t = t * (1 - 0.72 * dead) * (1 + 1.1 * main ** 1.6 * (0.35 + 0.65 * patch) + 0.40 * twig * patch) * (1 - 0.32 * np.exp(-((near - thick * 1.7) / (thick * 0.8)) ** 2))
        t = t * (1 - 0.16 * net) * (1 + 0.16 * crease) * (1 - 0.45 * step(0.86, 1.0, u + 0.06 * crease))
        t = t * (0.55 + 0.45 * step(0.05, 0.40, u))
        pool = step(0.25, 0.6, noise(X * 4.0, Y * 4.0, seed + 9)) * wet
        bead = step(0.40, 0.66, noise(X * R / 7, Y * R / 7, seed + 10)) * wet
        rough = 0.66 + 0.12 * patch - 0.22 * pool - 0.16 * bead + 0.16 * dead
        ao = (1 - 0.35 * np.exp(-((near - thick * 1.6) / thick) ** 2)) * (0.65 + 0.35 * step(-0.9, 0.2, crease)) * (0.6 + 0.4 * step(0.0, 0.25, u))
        return dict(c=tint(np.maximum(t, 0.005), GREEN, BROWN, np.clip(patch, 0, 1)), h=hgt, rough=rough, damp=0.35 + 0.35 * pool + 0.2 * bead, ao=ao, real=real)
    return paint


def thorny(seed, real, tone=0.10, foot=(0.05, 0.42)):
    """荷杆：圆的，一身小刺，泡黑了，一段深一段浅"""
    def paint(w, h):
        x, s = grid(w, h)
        mw, ml = real
        y = s * ml
        a = x * np.pi
        cx, cy = np.cos(a) * 1.6, np.sin(a) * 1.6
        long_ = 0.6 * noise(cx * 4 + 9, cy * 4 + y / 500, seed) + 0.4 * noise(cx * 9, cy * 9 + y / 260, seed + 1)
        gx, gy = x * mw / 2 / 7.0 + 0.5 * np.floor(y / 9.0), y / 9.0
        q = np.hypot((gx % 1.0) - 0.5 + 0.25 * noise(np.floor(gx), np.floor(gy), seed + 2), (gy % 1.0) - 0.5 + 0.25 * noise(np.floor(gx), np.floor(gy), seed + 3))
        prick = np.exp(-(q / 0.17) ** 2) * (noise(np.floor(gx) * 1.3, np.floor(gy) * 1.7, seed + 4) > -0.1)
        band = fbm(y / 110, cx * 0.4, seed + 5, 3)
        t = tone * (1 + 0.30 * long_ + 0.55 * band) * (1 + 0.9 * prick)
        low = step(foot[1], foot[0], s + 0.05 * long_)
        t = t * (1 - 0.80 * low)
        return dict(c=tint(np.maximum(t, 0.004), BROWN * 0.6 + GREEN * 0.4, BROWN, np.clip(0.5 + band, 0, 1)), h=1.1 * prick + 0.25 * long_, rough=0.70 + 0.1 * long_ - 0.10 * step(0.1, 0.5, band), damp=0.4 + 0.3 * low, ao=1 - 0.4 * low, real=real)
    return paint


def pod_side(seed, real, tone=0.13):
    """莲蓬的侧面：从细脖子往上放出去的棱，口沿一圈箍"""
    def paint(w, h):
        x, s = grid(w, h)
        a = x * np.pi
        cx, cy = np.cos(a), np.sin(a)
        rib = 0.5 + 0.5 * np.cos(a * 11 + 1.2 * noise(cx * 2, cy * 2 + s * 2, seed))
        crk = noise(cx * 5, cy * 5 + s * 1.6, seed + 1) * 0.6 + noise(cx * 11, cy * 11 + s * 5, seed + 2) * 0.4
        lip = np.exp(-((s - 0.93) / 0.05) ** 2)
        t = tone * (0.75 + 0.35 * rib) * (1 + 0.35 * crk) * (1 + 0.5 * lip) * (0.55 + 0.45 * step(0.0, 0.5, s))
        return dict(c=tint(np.maximum(t, 0.004), BROWN, STRAW, lip), h=1.4 * rib + 0.9 * crk + 2.2 * lip, rough=0.78 - 0.1 * lip, damp=0.35 + 0 * s, ao=0.6 + 0.4 * rib, real=real)
    return paint


def pod_top(seed, real, holes=15, tone=0.15):
    """莲蓬的面：一个个掏空的莲子窝，有几个里头还卡着黑了的莲子"""
    def paint(w, h):
        X, Y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h * 2)
        r = np.random.default_rng(seed)
        u = np.hypot(X, Y)
        t = tone * (1 + 0.35 * fbm(X * 4, Y * 4, seed, 3)) * (1 - 0.3 * step(0.8, 1.0, u))
        hgt, ao = 1.0 * fbm(X * 3, Y * 3, seed + 1, 3) + 1.6 * np.exp(-((u - 0.94) / 0.06) ** 2), np.ones_like(u)
        for k in range(holes):
            d = np.sqrt((k + 0.4) / holes) * 0.80
            q = k * 2.399963 + r.normal(0, 0.12)
            z = np.hypot((X - d * np.cos(q)), (Y - d * np.sin(q)) * r.uniform(0.9, 1.15)) / r.uniform(0.105, 0.135)
            pit = step(1.05, 0.80, z)
            t = t * (1 - 0.90 * pit) * (1 + 0.55 * np.exp(-((z - 1.18) / 0.16) ** 2))
            hgt = hgt - 4.0 * pit + 1.0 * np.exp(-((z - 1.18) / 0.18) ** 2)
            ao = ao * (1 - 0.85 * pit)
            if r.uniform() < 0.3:                                    # 还没掉的莲子
                nut = np.sqrt(np.clip(1 - (z / 0.62) ** 2, 0, 1))
                t = np.where(z < 0.62, tone * 0.42, t)
                hgt = hgt + 3.0 * nut
                ao = np.maximum(ao, 0.8 * (z < 0.62))
        return dict(c=tint(np.maximum(t, 0.004), BROWN, STRAW, np.clip(u, 0, 1)), h=hgt, rough=0.74 + 0 * u, damp=0.4 + 0 * u, ao=ao, real=real)
    return paint


def velvet(seed, real, tone=0.075):
    """水烛的棒子：又密又短的绒，深褐；挂破了的地方翻出里头的白絮"""
    def paint(w, h):
        x, s = grid(w, h)
        mw, ml = real
        y = s * ml
        a = x * np.pi
        cx, cy = np.cos(a) * 1.7, np.sin(a) * 1.7
        nap = 0.6 * noise(cx * 9, cy * 9 + y / 2.6, seed) + 0.4 * noise(cx * 17, cy * 17 + y / 1.4, seed + 1)
        rub = step(0.30, 0.55, fbm(cx * 1.2 + 4, cy * 1.2 + y / 38, seed + 2, 4) + 0.25 * step(0.80, 1.0, s) + 0.2 * step(0.12, 0.0, s))
        streak = fbm(cx * 2.4, cy * 2.4 + y / 160, seed + 3, 3)
        t = tone * (1 + 0.45 * nap + 0.45 * streak) * (1 - rub) + 0.30 * rub * (1 + 0.5 * nap)
        return dict(c=tint(np.maximum(t, 0.004), BROWN, STRAW, rub), h=0.5 * nap - 1.3 * rub, rough=0.90 - 0.10 * step(0.2, 0.5, streak), damp=0.30 + 0.2 * streak, ao=1 - 0.35 * rub, real=real)
    return paint


def pinna(seed, real, tone=0.24, dry=0.3, dim=False):
    """蕨的一片小叶：当中一道脉，两边平行的侧脉斜着出去，边上一溜孢子囊"""
    def paint(w, h):
        x, s = grid(w, h)
        mw, ml = real
        ax = np.abs(x)
        rib = bell(x, 0.13)
        side = 0.5 + 0.5 * np.cos((s * ml / 2.6 - ax * 1.5) * 2 * np.pi)
        old = step(-0.1, 0.35, fbm(x * 1.2, s * 5, seed, 3) + dry - 0.5 + 0.5 * step(0.6, 1.0, s) * dry)
        spore = bell(ax - 0.80, 0.09) * (0.5 + 0.5 * np.sign(np.cos(s * ml / 1.9 * 2 * np.pi)))
        t = tone * (0.62 + 0.38 * old) * (1 + 0.6 * rib + 0.22 * (side - 0.5) + 0.25 * fbm(x * 3, s * 14, seed + 1, 3)) * (1 - 0.62 * spore) * (0.45 + 0.55 * step(0.0, 0.25, s))
        bead = step(0.30, 0.55, noise(x * 2.4, s * ml / 7, seed + 2))
        rough = 0.62 + 0.12 * old - 0.20 * bead + 0.2 * spore
        if dim:
            t, rough = t * 0.42, np.full_like(t, 0.92)
        return dict(c=tint(np.maximum(t, 0.004), GREEN, BROWN, old), h=0.5 * rib + 0.10 * side + 0.35 * spore - 0.5 * ax ** 2, rough=rough, damp=(0.35 + 0.3 * bead) * (0.1 if dim else 1), ao=1 - 0.3 * bell(ax - 0.2, 0.12), real=real)
    return paint
