"""图三：海上长路。路是一段 24 米、头尾接得上的高度图，顺着往前铺；石柱是绕着轴的高度图；海是一张纹；路边竖着的碎石是一块块真石头。
用法：road.py [路] [柱] [海]        出 WORK/出/路_*.png、海_路.png、柱_*.png；模型和摆法在 build.py。QUICK=2 贴图缩一半，试的时候快。"""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter as blur

import kit as k
import plan as p
import relief as r
import skylight as s
from kit import ss

L, HALF = 24.0, 5.6
Q = int(os.environ.get('QUICK', 1))
WARM, HOT = np.array([1.0, .47, .13]), np.array([1.0, .80, .46])
SKY = dict(glow=(7.0, 6.0, 5.0), at=90, wide=24, low=(.50, .48, .52), high=(.20, .20, .24), back=(.42, .42, .50))


def noise(x, y, f, seed, oct=4, per=None):
    """平的噪声；per：y 方向每 per 米接上头（绕成一个圈再取）。"""
    if per is None:
        return k.fbm(np.stack([x * f, y * f, 0 * x], -1), seed, oct)
    a = 2 * np.pi * y / per
    R = per * f / (2 * np.pi)
    return k.fbm(np.stack([x * f, R * np.cos(a), R * np.sin(a)], -1), seed, oct)


def tile(X, Y, f, sd, o=4, st=(1, 1)):
    """四方连续的噪声：四角的权重混一下。st：两个方向各压扁多少。"""
    q = lambda a, b: k.fbm(np.stack([(X + a) * f * st[0], (Y + b) * f * st[1], 0 * X + sd], -1), sd, o)
    u, v = ss(0, 1, X / L), ss(0, 1, Y / L)
    z = q(0, 0) * (1 - u) * (1 - v) + q(-L, 0) * u * (1 - v) + q(0, -L) * (1 - u) * v + q(-L, -L) * u * v
    return z / np.sqrt((1 - u) ** 2 + u ** 2) / np.sqrt((1 - v) ** 2 + v ** 2)


# ---- 路 ----
def border(u, v):
    """石边那条回纹：一格 .56 米，方方的一圈往里绕，抄他图上的样子，不是字。"""
    a = np.abs(((v / .56) % 1) - .5) * 2
    b = np.abs(u - 2.59) / .27
    q = np.maximum(a * 1.06, b)
    line = lambda c, t: 1 - ss(t, t + .05, np.abs(q - c))
    m = np.maximum(line(.80, .05), line(.44, .06))
    gap = ((v / .56) % 1 < .5) & (np.abs(u - 2.59) < .045)
    m = np.where(gap & (q < .62) & (q > .30), 0, m)
    return np.maximum(m, 1 - ss(.02, .05, np.abs(b - 1.0)))


def road(w=2048 // Q, l=4096 // Q, seed=0):
    """返回 高度、底色、火、多光滑；行是横着过路（从左到右），列是顺着路。"""
    x = np.linspace(-HALF, HALF, w)
    y = np.arange(l) * L / l
    Y, X = np.meshgrid(y, x)
    U, side = np.abs(X), np.where(X > 0, 1.0, 0.0)
    n = lambda f, sd, o=4: noise(X, Y, f, seed * 100 + sd, o, L)
    wx, wy = n(.9, 1) * .26 + n(4, 81, 3) * .035, n(.9, 2) * .26 + n(4, 82, 3) * .035
    grit = n(9, 83, 4) * .006 + n(2.6, 84, 4) * .016

    # 石板：大块里头再裂几道细的，面上坑坑洼洼
    e, i, ox, oy = r.cells((X + wx) / 1.0, (Y + wy) / 1.0, 11 + seed, .95, int(L))
    e2, i2, *_ = r.cells((X + wx * 1.4) / .5, (Y + wy * 1.4) / .5, 12 + seed, .95, int(L / .5))
    gap = 1 - ss(.004, .024, e)
    crack = np.where(i2 > .45, 0, 1 - ss(.002, .020, e2))
    chip = ss(.52, .9, n(1.6, 9)) * ss(0, .25, .25 - e)
    flag = (i - .5) * .035 + ox * (i - .5) * .08 + oy * (((i * 7) % 1) - .5) * .08 + grit - .028 * gap - .012 * crack - .05 * chip
    # 回纹边、路肩的大石片（直直地一块接一块）
    key = border(U, Y)
    carve = .035 - .022 * key - .05 * ss(.35, .8, n(1.1, 21)) + grit * .6
    step = Y / 1.5 + side * .37 + .05 * n(1.5, 33)
    nth = np.floor(step) % int(L / 1.5)
    rnd = lambda q: (np.sin(nth * 12.9898 + side * 78.2 + q * 37.7 + seed * 5.1) * 43758.5453) % 1
    joint = np.minimum(step % 1, 1 - step % 1) * 1.5
    slab = .02 + (rnd(1) - .5) * .09 + (U - 3.3) * (rnd(2) - .6) * .22 + (step % 1 - .5) * (rnd(3) - .5) * .12 - .06 * (1 - ss(.008, .035, joint)) + grit * 1.4 + .03 * n(1.3, 34)
    # 外头的石脊：高低不平，往外掉进海里；竖着的碎石另外立在它上头（build.py）
    H = 0
    E = np.full_like(U, 9.)
    for sz, amp, sd in ((.60, .30, 41), (.30, .15, 42), (.15, .06, 43)):
        e4, i4, ox4, oy4 = r.cells(U / sz + side * 77 + wx / sz * .5, (Y + wy * .6) / (sz * 4 / 3), sd + seed, .95, int(round(L / (sz * 4 / 3))))
        H = H + amp * ((i4 - .45) + ox4 * (.9 - i4) * .9 + oy4 * (((i4 * 9) % 1) - .5) * .8)
        E = np.minimum(E, e4 * sz) if sz > .2 else E
    line = 4.45 + .16 * n(.35, 51) + side * .05
    rock = .20 * np.exp(-((U - line) / .42) ** 2) - 1.55 * ss(line + .15, 5.55, U) + H * ss(3.62, 4.2, U) + .03 * n(3.5, 44) + grit
    h = np.select([U < 2.27, U < 2.32, U < 2.87, U < 2.99], [flag, -.06, carve, -.30], slab)
    t = ss(3.60, 3.90, U + .13 * n(1.2, 55))
    h = np.where(U > 2.99, slab * (1 - t) + rock * t, h)

    # 火：贴着石片和碎石的交界走一条，忽粗忽细，往两边分叉；石板缝里一小片一小片的细金线
    hot = 3.95 + .17 * n(.42, 61) + .08 * n(1.7, 62) + .03 * n(6, 60)
    d = np.abs(U - hot)
    on = ss(-.42, .22, n(.22, 63, 3))
    w1 = .010 + .034 * ss(-.1, .7, n(.8, 64))
    vein = np.exp(-(d / w1) ** 1.6) * (.45 + .75 * ss(-.3, .5, n(3, 65)))
    fork = 3.95 + .30 * n(.8, 87) + .10 * n(2.6, 88)
    vein = np.maximum(vein, .7 * np.exp(-(np.abs(U - fork) / (w1 * .6)) ** 1.6) * ss(-.1, .4, n(.7, 89)))
    br = (1 - ss(.0, .018, E)) * np.exp(-(d / .30) ** 2) * ss(-.15, .4, n(1.3, 66))
    side_fire = (vein + .60 * br) * (.06 + .94 * on)
    spot = ss(.02, .38, n(.42, 67))
    web = np.maximum(1 - ss(.0, .011, e), np.where(i2 > .45, 0, 1 - ss(.0, .008, e2)))
    tiny = web * spot * ss(-.10, .45, n(3.5, 68)) * .62
    edge = (np.exp(-(np.abs(U - 2.33) / .012) ** 2) + key * .35) * ss(.15, .6, n(.45, 69))
    fire = np.select([U < 2.27, U < 2.87, U < 3.0], [tiny, edge * .55, 0], side_fire)
    h = h - .10 * np.clip(fire, 0, 1) * (U > 3.0)

    # 颜色：几乎是黑的；坑里积一点灰
    tone = np.where(U < 2.27, .014 + .007 * (i - .5) + .008 * n(2.4, 71), np.where(U < 2.99, .014 + .006 * n(3, 72), .015 + .009 * (rnd(4) - .5) * (1 - t) + .007 * n(2, 73)))
    ash = ss(.15, .85, n(.7, 74) + .35 * n(4, 75)) * (U < 4.2)
    tone = np.clip(tone, .004, 1) * (1 + .8 * ash)
    worn = np.exp(-((X + .35 * n(.12, 88, 2)) / 1.25) ** 2)
    gloss = np.where(U < 2.27, (.18 + .82 * worn) * (.80 - .75 * gap - .35 * crack - .35 * ss(-.1, .6, n(1.5, 76)) + .55 * n(6, 85) + .5 * (i - .5)), np.where(U < 2.99, .55 - .4 * key, .80 + .4 * n(5, 86) - .5 * t) * np.where(U < 2.99, 1, .45))
    f4 = lambda a, hi=9.: np.clip(a, -9., hi).astype(np.float32)
    return f4(h), f4(np.clip(tone, 0, 1)), f4(np.clip(fire, 0, 1.6)), f4(np.clip(gloss, 0, 1))


def joined(seed):
    """乙段的两头跟甲段一样，前后随便怎么接都没有缝。"""
    A = road(seed=0)
    if seed == 0:
        return A
    w, l = A[0].shape
    y, x = np.arange(l) * L / l, np.linspace(-HALF, HALF, w)
    Y, X = np.meshgrid(y, x)
    t = ss(0, .30, np.minimum(Y, L - Y) - 1.3 - .9 * noise(X, Y, .8, 990, 3, L))
    return tuple((a * (1 - t) + b * t).astype(np.float32) for a, b in zip(A, road(seed=seed)))


def bake_road(seed=0, tag='甲'):
    h, a, f, gl = joined(seed)
    dx = L / h.shape[1]
    o, ao = r.light(h, dx, s.dome(**SKY), 6.0, 18, 2)
    near = [blur(f, q / Q, mode=('nearest', 'wrap')) for q in (10, 44)]
    lit = o * (a[..., None] * np.array([1.0, .98, 1.02])) + (near[0] * .5 + near[1] * .9)[..., None] * a[..., None] * 9 * WARM * (.3 + .7 * ao[..., None])
    print('路', tag, '高', h.min(), h.max(), '亮', np.round(np.percentile(lit.mean(-1), [5, 50, 95]), 4), flush=True)
    r.png(f'路_色_{tag}.png', np.concatenate([lit, gl[..., None] * np.clip(ao * 1.2, 0, 1)[..., None]], -1))
    r.png(f'路_火_{tag}.png', np.clip(f / 1.6, 0, 1)[..., None].repeat(3, -1), True)
    z = max(1, 4 // Q)
    np.savez(f'{p.W}/路_{tag}.npz', h=h[::z, ::z], f=near[1][::z, ::z])


# ---- 石柱 ----
def pillar(seed, H=22.0, R=.95, n=768 // Q, m=2048 // Q, tip=.90, taper=.20, foot=1.0, jag=1.0, chip=1.0):
    """石柱：一片片竖着的石皮，长短不一，尖着头，一片搭一片；脚底下炸开一圈石刺。行是高（从脚到尖），列是绕一圈。
    tip：从几成高开始收尖；taper：越往上细多少；foot：脚下撇开几倍；jag：石皮参差几成；chip：外头凿痕几成。返回 半径、底色、火、角、高。"""
    spread = foot
    q = k.rng(seed + 40)
    a = np.arange(n) * 2 * np.pi / n
    z = np.linspace(0, H, m)
    A, Z = np.meshgrid(a, z)
    c, d = np.cos(A), np.sin(A)
    no = lambda f, fz, sd, o=4: k.fbm(np.stack([c * R * f, d * R * f, Z * fz], -1), seed * 50 + sd, o)
    core = R * (.80 - taper * ss(0, H, Z)) * np.sqrt(np.clip(1 - ss(H * tip, H, Z) ** 1.3, 0, 1)) + .55 * spread * np.exp(-Z / 1.1)
    rad, who = core.copy(), np.zeros_like(A)
    seam = np.ones_like(A)
    def skin(t0, wide, z0, z1, thick, tip, foot=0.0, lean=0.0):
        """一片石皮：t0 角，wide 半宽（米），z0..z1，thick 多厚，tip 尖头占几成，foot 脚下往外撇多少。"""
        nonlocal rad, who, seam
        v = np.clip((Z - z0) / (z1 - z0), 0, 1)
        w = wide / R * np.clip((1 - v) / tip, 0, 1) ** .7 + 1e-6
        mid = t0 + .05 * k.noise1w(Z * .22 + t0 * 9, 3) + lean * v
        g = 1 - np.abs((A - mid + np.pi) % (2 * np.pi) - np.pi) / w
        inside = (g > 0) & (Z >= z0) & (Z <= z1)
        body = core + thick * (.62 + .38 * np.clip(g, 0, 1) ** .6) * (1 if z0 <= 0 else ss(0, .45, v)) + foot * np.exp(-Z / 1.0) * np.clip(g, 0, 1) ** .5 + foot * .25 * np.exp(-Z / 3.0)
        top = inside & (body > rad)
        seam = np.where(top, np.clip(g * w * R / .05, 0, 1), seam)
        rad = np.where(top, body, rad)
        who = np.where(top, q.random(), who)
    for j in range(60):
        z0 = q.uniform(-2, H * .86)
        skin(q.uniform(0, 2 * np.pi), q.uniform(.12, .36), z0, min(z0 + q.uniform(3.5, 11), H * .992), q.uniform(.05, .30) * jag, q.uniform(.25, .7), 0, q.uniform(-.1, .1))
    for j in range(17):
        skin(2 * np.pi * (j + q.uniform(-.3, .3)) / 17, q.uniform(.12, .30), 0, q.uniform(.7, 4.6), q.uniform(.16, .40) * jag, q.uniform(.5, .9), q.uniform(.25, 1.25) * spread, q.uniform(-.12, .12))
    T = A / (2 * np.pi)
    facet = 0
    for kx, tall, amp, sd in ((11, 2.6, .16, 5), (23, 1.3, .085, 6), (47, .55, .035, 7)):
        w = .30 * no(1.2, .35, sd + 20)
        e, i, ox, oy = r.cells(T * kx + w, Z / tall + w * .6, sd + seed * 9, .95, 0)
        facet = facet + chip * amp * ((i - .5) + ox * (i - .5) * 1.6 - oy * .55 - .5 * (1 - ss(0, .10, e)))
    fibre = facet + .020 * no(6, .8, 7, 3) + .012 * no(12, 3, 9, 2)
    rad = np.maximum(rad + fibre * ss(0, .4, core) - .03 * (1 - seam) * chip, .004)
    f = np.zeros_like(A)
    face = .75                  # 正对镜头的那一面（-Y）
    for off, z0, z1, amp in ((.045, .52, .93, 1.0), (.10, .22, .60, .55), (-.10, .08, .40, .35), (-.16, .45, .80, .30), (.45, .10, .9, .7)):
        t0 = face + off * (1 if seed == 0 else -1) + .030 * k.noise1w(Z * .40 + 9 * off, 3 + seed) + .012 * k.noise1w(Z * 1.7 + off, 4 + seed) + .004 * k.noise1w(Z * 6 + off, 14)
        gap = np.abs((T - t0 + .5) % 1 - .5) * 2 * np.pi * R
        on = ss(z0 * H, z0 * H + 1.5, Z) * ss(z1 * H, z1 * H - 2, Z) * ss(-.35, .25, k.noise1w(Z * .42 + 31 * off, 5 + seed))
        wd = .014 + .040 * ss(-.05, .8, k.noise1w(Z * .9 + off * 7, 6))
        f = np.maximum(f, amp * np.exp(-(gap / wd) ** 1.5) * on * (.5 + .7 * ss(-.2, .5, k.noise1w(Z * 2.1 + off, 15))))
    f = np.maximum(f, (1 - seam) * ss(.22, .55, no(.9, .3, 9)) * .28)
    rad = rad - .03 * np.clip(f, 0, 1)
    tone = np.clip(.0085 + .006 * (who - .5) + .004 * no(2, .7, 10) + .006 * np.exp(-Z / 1.6), .002, 1)
    return rad, tone, f, A, Z


def bake_pillar(seed, tag, H=22.0):
    """左边的柱子亮边在右，右边的亮边在左：天边那团光在正前方中间。"""
    R, a, f, A, Z = pillar(seed, H)
    X = np.stack([R * np.cos(A), R * np.sin(A), Z], -1)
    du = np.roll(X, -1, 1) - np.roll(X, 1, 1)
    N = np.cross(du, np.gradient(X, axis=0))
    N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    b = 96 // Q
    wrap = np.concatenate([R[:, -b:], R, R[:, :b]], 1)
    _, ao = r.light(wrap - blur(wrap, (60 // Q, 30 // Q)), H / R.shape[0], np.ones((12, 6, 3), np.float32), 1.6, 14)
    ao = np.clip(ao[:, b:-b], 0, 1)[..., None]
    glow = 40 if seed == 0 else 140
    G = s.on(N, (2.6, 2.0, 1.35), glow, (.55, .50, .50), (.18, .18, .22), (.50, .50, .58))
    # 贴着边看会反出海面的灰白，脚底下湿，反得最多
    v = np.array([.0, -1.0, .06])
    rim = np.clip(1 - np.abs(N @ v), 0, 1)[..., None] ** 4 * np.clip(N[..., 2:3] + .75, 0, 1)
    wet = .004 + .070 * np.exp(-Z / 2.0)[..., None]
    near = blur(np.concatenate([f, f, f], 1), 8 // Q)[:, f.shape[1]:2 * f.shape[1]][..., None]
    lit = a[..., None] * (G * ao ** 1.3 + 14.0 * near * WARM * ao) + rim * wet * ao * np.array([1.0, .96, 1.04])
    print('柱', tag, np.round(np.percentile(lit.mean(-1), [5, 50, 95]), 4), flush=True)
    r.png(f'柱_色_{tag}.png', np.concatenate([lit, np.clip(f, 0, 1)[..., None]], -1)[::-1])
    np.savez(f'{p.W}/柱_{tag}.npz', R=R, H=H)


# ---- 海 ----
def sea():
    """海面的纹：红 = 一道道发白的灰丝（细，带毛边），绿 = 深浅的云块，蓝 = 远处横着的丝。24 米一张，四方连续。"""
    n = 2048 // Q
    x = np.arange(n) * L / n
    X, Y = np.meshgrid(x, x)
    t = lambda f, sd, o=4, st=(1, 1): tile(X, Y, f, sd, o, st)
    wx = t(.26, 1, 5) * 1.9 + t(1.5, 31, 3) * .20
    wy = t(.26, 2, 5) * 1.5 + t(1.5, 32, 3) * .20
    warp = np.stack([X + wx * .5, Y + wy * .5], -1)
    def hair(f, sd, w, st=(.55, 1.4)):
        """顺着 X 拉长的细毛丝。"""
        n1 = tile(warp[..., 0], warp[..., 1], f, sd, 3, st)
        return np.exp(-(np.abs(n1) / w) ** 1.2) * ss(-.35, .35, t(f * .6, sd + 50, 3))
    fine = np.maximum.reduce([hair(.9, 41, .030), .85 * hair(1.7, 42, .045), .7 * hair(3.3, 44, .07)])
    veil = 0
    for size, amp, sd in ((3.0, 1.0, 3), (1.5, .60, 4)):
        e = r.cells((X + wx) / size, (Y + wy) / size, sd, .95, int(L / size))[0] * size
        on = ss(-.40, .30, t(.33, 9 + sd))
        w = .014 + .040 * ss(-.2, .7, t(.6, 6 + sd))
        veil = np.maximum(veil, amp * on * (np.exp(-(e / w) ** .9) * (.45 + .55 * ss(-.4, .3, t(2.2, 12 + sd, 3))) + .75 * np.exp(-e / .24) * fine + .12 * np.exp(-e / .30)))
    veil = np.maximum(veil, .55 * fine * ss(-.35, .45, t(.4, 43)))
    cloud = .5 + .5 * np.clip(t(.22, 21, 4) * 1.0 + t(.9, 23, 5, (.6, 1.3)) * .85, -1, 1)
    streak = .5 + .5 * np.clip(t(.5, 22, 5, (.12, 1.6)) * 1.6, -1, 1)
    r.png('海_路.png', np.stack([np.clip(veil, 0, 1), cloud, streak], -1), True)
    print('海 好了', flush=True)


if __name__ == '__main__':
    todo = sys.argv[1:] or ['路甲', '路乙', '柱甲', '柱乙', '海']
    for w in todo:
        if w in ('路甲', '路乙'):
            bake_road('甲乙'.index(w[1]), w[1])
        elif w in ('柱甲', '柱乙'):
            bake_pillar('甲乙'.index(w[1]), w[1])
        elif w == '海':
            sea()
