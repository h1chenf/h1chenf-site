"""戏台的笔画：9 号炭笔白粉、13 号刮蜡收色。
先在画面上照样图那套规矩排线、描边，再把每一笔放回模型表面，存成三维的折线。进了游戏它们长在模型上，镜头动、裙子动，线跟着走，不重新算，所以不抖。
从正中的镜头排一遍；镜头挪到两边才露出来的地方，再从那边补排。
用法：blender-py strokes.py 几何通道目录 stage.json 输出目录 [9] [13]"""
import json, sys, time
from pen import *

GEO, STAGE, OUT = sys.argv[1:4]
WANT = sys.argv[4:] or ["9", "13"]
MI, OI = names(GEO)
NODES = {n["name"]: (np.array(n["b"]).reshape(3, 3).T, np.array(n["t"])) for n in json.load(open(STAGE))}
FRONT = [(0, .15), (1, .45), (2, .95), (3, 1.7), (4, 2.7), (5, 3.8), (6, 4.9), (7, 5.9), (8, 6.8), (10, 8.2)]
curve = lambda v, p: np.interp(v, [a for a, _ in p], [b for _, b in p]).astype(np.float32)
ON = {i: n for n, i in OI.items() if n in NODES}                 # 能单独动的件：笔画挂在它身上


class View:
    def __init__(s, x):
        s.x = x
        s.P, s.N, s.mat, s.obj, s.z = geo(GEO, x)
        s.z = np.minimum(s.z, 200.)
        t = cv2.imread(f"{GEO}/tone_{x:g}.png")[..., ::-1].astype(np.float32) / 255
        s.v0 = value(lum(dec(t)))
        s.X, s.Zh = s.P[..., 0], s.P[..., 2]
        s.cvx, s.sil, s.ccv = scan(s.P, s.N, s.z, F, .90, 4.)
        s.rid = ridge(s.N, s.obj)
        n = np.dstack([B(s.N[..., i], 1.0) for i in range(3)])
        s.lat, s.mer = dirs(n, s.X - x, s.Zh - EYE, s.z)
        s.fog = np.where(s.z > 150, 1, 1 - .5 ** (np.clip(s.z - 19, 0, 200) / 34)).astype(np.float32)
        s.lab = s.obj * 64 + s.mat
        s.new = np.ones((H, W), bool)

    def is_(s, *n):
        return np.isin(s.mat, [MI[k] for k in n])

    def tone(s, fogv, fmax, top_, side_):
        """构图用的明暗：高处和两边沉下去，人站的那一带留灰。shader 里 look.gdshaderinc 的 tone() 是同一套"""
        near = s.z < 21.5
        box = np.isin(s.obj, [i for n, i in OI.items() if n.startswith(("八音盒", "弦轮"))])
        v = curve(s.v0, FRONT) * (1 - top_ * np.clip((s.Zh - 3.2) / 5.5, 0, 1) * near * ~box) * (1 - side_ * np.clip((np.abs(s.X) - 6.7) / 1.5, 0, 1) * near)
        v = np.where(box, curve(s.v0, [(0, .5), (1, 1.3), (2, 2.2), (4, 4.2), (6, 6.0), (8, 7.6), (10, 8.6)]), v)
        v = np.where(s.ccv > .3, v * .72, v)
        f = np.clip(s.fog, 0, fmax)
        return (v * (1 - f) + fogv * f).astype(np.float32)

    def contours(s, minlen, sig):
        cloth, st = s.is_(*CLOTH), s.is_(*LINE).astype(np.uint8)
        st2, k = cv2.dilate(st, np.ones((3, 3))) > 0, np.ones((3, 3), np.uint8)
        m = lambda a: a & s.new
        return dict(ccv=trace(m(s.ccv > .45), minlen, sig), crv=trace(m((s.cvx > .45) & (s.sil <= .3) & ~st2), minlen, sig),
                    rid=trace(m((s.rid > .42) & cloth & (s.sil <= .3)), minlen + 8, sig + 1.), sil=trace(m((s.sil > .30) & ~st2), minlen, sig),
                    str=trace(cv2.morphologyEx(st, cv2.MORPH_CLOSE, k) * s.new, 30, 6.))

    def unseen(s, others):
        """从别的镜头位置已经排过的地方不再排"""
        s.new = s.mat > 0
        for o in others:
            u, v, z = project(s.P, o.x)
            i, j = np.clip(u.astype(int), 0, W - 1), np.clip(v.astype(int), 0, H - 1)
            zz = cv2.dilate(np.where(o.new | (o.mat > 0), o.z, 0).astype(np.float32), np.ones((3, 3)))
            seen = (u > 2) & (u < W - 2) & (v > 0) & (v < H) & (z < zz[j, i] * 1.012 + .05)
            s.new &= ~seen
        s.new = cv2.morphologyEx(s.new.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0

    def lift(s, book, L, w, col, al, kind=0., seed=0, edge=False):
        """画面上的线 → 贴着模型的三维折线。edge：描边线，取旁边最近的那一层"""
        if L.n == 0:
            return
        full = lambda a: np.broadcast_to(np.asarray(a, np.float32), (len(L.X),) + np.shape(a)[1:]) if np.ndim(a) < 2 else np.asarray(a, np.float32)
        k, off = thin(L)
        x, y = L.X[k], L.Y[k]
        i, j = np.clip(x.astype(int), 0, W - 1), np.clip(y.astype(int), 0, H - 1)
        zz = s.zmin if edge else s.z
        z = zz[j, i].copy()
        # 一条线该在一层上：离这条线自己的中位太远的点，是落到旁边那层去了
        n = len(off) - 1
        for a in range(n):
            q = z[off[a]:off[a + 1]]
            m = np.median(q)
            bad = np.abs(q - m) > .12 * m if (q.max() - q.min()) > .25 * m else None
            if bad is not None and bad.any() and not bad.all():
                t = np.arange(len(q))
                q[bad] = np.interp(t[bad], t[~bad], q[~bad])
        P = np.stack([(x - W / 2) / F * z + s.x, z - DIST, (HZ * H - y) / F * z + EYE], -1)
        ob = s.obj[j, i]
        mid = ob[(off[:-1] + off[1:]) // 2]                       # 整条线归中间那点的那一件
        run = L.ends()[1][k].astype(np.float32)
        w, al, col = full(w)[k], full(al)[k], np.broadcast_to(np.asarray(col, np.float32), (len(L.X), 3))[k]
        G, NN = to_gd(P), to_gd(s.N[j, i])
        for name in set(ON.get(o, "") for o in np.unique(mid)):
            pick = np.array([ON.get(o, "") == name for o in mid])
            pm = np.repeat(pick, np.diff(off))
            o2 = np.concatenate([[0], np.cumsum(np.diff(off)[pick])]).astype(int)
            p, nn = G[pm], NN[pm]
            if name:
                R, t = NODES[name]
                p, nn = (p - t) @ np.linalg.inv(R).T, nn @ R
                nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6)
            book.run = run[pm]
            book.add(name, p, nn, o2, w[pm], col[pm], al[pm], kind, seed)


def per(L, seed, lo=0., hi=1.):
    return L.each(np.random.default_rng(seed).uniform(lo, hi, L.n).astype(np.float32))


def lerp(pts, t):
    c = np.stack([hexc(b) for _, b in pts])
    return np.stack([np.interp(t, [a for a, _ in pts], c[:, i]) for i in range(3)], -1).astype(np.float32)


def scratch(s, book):
    """13 号：黑蜡板上刮。光越亮刮得越密；没刮的就是黑"""
    T, far = s.tone(3.5, .86, .62, .46), s.z > 30
    near, cloth, fl, win = ~far, s.is_(*CLOTH), s.is_("大理石", "石缝"), s.is_("窗纸", "光") & far
    hall = lerp([(0, 'e6efe6'), (.35, 'b4cdc9'), (1., '7f9fa8')], np.clip(s.Zh / 24. + .03 * noise(H, W, 150, 5), 0, 1))
    U = np.where(far[..., None], hall, hexc('a9c0be'))
    U = np.where(s.is_('白幕', '白布', '灰布', '花边', '人台', '蜡', '窗纸')[..., None], hexc('e9ebdf'), U)
    g = np.clip(1 - np.hypot(s.X + 7.3, (s.Zh - .6) * 1.05) / 5.2, 0, 1)[..., None] ** 1.1 * ~far[..., None]
    U = (U * (1 - g) + hexc('f0b45a') * g).astype(np.float32)
    cx = np.clip(np.abs(s.X) / 13., 0, 1)
    wb = cv2.morphologyEx(win.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((17, 17), np.uint8))
    halo = np.exp(-cv2.distanceTransform(1 - wb, cv2.DIST_L2, 5) / 44.)
    base = T
    T = np.where(far & ~win, T * (.40 - .16 * cx) + 3.6 * halo, T)
    T = np.where(win, 8., T)
    T = np.where(fl, np.maximum(T * .60 + .1, 1.15), T)
    T = np.where(far & (s.Zh < 1.2), np.maximum(T, 2.0), T)
    lt = np.clip(T / 7.2, 0, 1).astype(np.float32)
    a1 = np.where(cloth | far, s.mer, s.lat)
    hv = noise(H, W, 70, 8) * .10

    def lay(mask, a, sp, ln, hwf, seed, al=.96, cl=.6, tone=lt, kind=0.):
        L = hatch(a, s.lab, np.where(mask & s.new, sp, 0), ln, 8, seed=seed, close=cl)
        v = np.clip(L.at(tone), 0, 1)
        j = 1 + .13 * per(L, seed + 70, -1, 1)
        c = L.at(U) * (j * (.30 + .95 * v ** 1.1) * (1 + .22 * per(L, seed, -1, 1)))[:, None] + (v ** 3 * .20)[:, None]
        s.lift(book, wob(L, .45, 54, seed), hwf(v) * taper(L, 13, .55, .10) * (1 + .25 * per(L, seed + 9, -1, 1)) / 2, c, al, kind, seed)
    sp = np.where(lt > .13, np.interp(lt, [.13, .3, .6, 1], [10., 6.6, 5., 4.2]), 0)
    lay(~win, a1 + hv * far, sp, np.where(cloth, 110, np.where(far, 74, 60)), lambda v: .60 + 3.0 * v ** 1.35, 1)
    lay(win, s.mer + .02, np.full_like(lt, 3.7), 70, lambda v: 3.6 * np.ones_like(v), 2, .97, .8)
    lay(win, s.mer - .03, np.full_like(lt, 9.), 40, lambda v: 2.2 * np.ones_like(v), 12, .9)
    lay(cloth & (lt > .62), a1 + .62, np.interp(lt, [.40, .6, 1], [11., 8., 6.]), 34, lambda v: .35 + 1.5 * np.clip(v - .3, 0, 1), 3, .85)
    lay(near & ~cloth & ~fl & (lt > .52), s.lat + .75, np.interp(lt, [.30, .6, 1], [10., 7.5, 5.5]), 26, lambda v: .35 + 1.6 * np.clip(v - .2, 0, 1), 4, .85)
    lay(far & ~win & ~cloth & (lt > .60), s.mer + .55, np.interp(lt, [.42, .6, 1], [13., 9., 6.]), 30, lambda v: .35 + 1.4 * np.clip(v - .25, 0, 1), 5, .75)
    # 人走到哪儿，身后多刮的那几道（平时不画，人到跟前才显出来）
    lt2 = np.clip(lt + .42, 0, 1).astype(np.float32)
    lay((far & ~win & (s.Zh < 6.5)) | (fl & far), a1 + hv, np.interp(lt2, [.13, .3, .6, 1], [10., 6.6, 5.4, 4.6]), 60, lambda v: .60 + 2.6 * v ** 1.35, 6, .96, .6, lt2, 1.)
    for k, w0, al in (("ccv", .7, .45), ("crv", 1.25, .9), ("rid", 1.2, .9), ("sil", 1.8, 1.), ("str", 1.2, .95)):
        L = s.C2[k]
        f, v = np.clip((L.at(s.z) - 20) / 30, 0, 1), np.clip(L.at(s.v0) / 6.5, 0, 1)
        c = (L.at(U) * .62 + .38) * (.36 + .95 * v)[:, None]
        s.lift(book, wob(L, .45, 60, 5), w0 * (1 - .38 * f) * (.62 + .75 * v) * taper(L, 11, .55, .12) / 2, c,
               al * (1 - .30 * f) * np.where(f > .5, np.clip(.16 + 1.7 * L.at(lt), 0, 1), 1.), 0., 40, True)


def chalk(s, book):
    """9 号：灰蓝纸，暗处擦炭，亮处提白粉。底子（擦的炭、纸纹）在 chalk_fill 里当场算，这里只出线"""
    far = s.z > 30
    near, cloth, fl, win = ~far, s.is_(*CLOTH), s.is_("大理石", "石缝"), s.is_("窗纸", "光") & far
    lite = s.is_('白幕', '白布', '灰布', '花边', '人台', '蜡')
    v = np.clip(s.tone(5., .88, .50, .34) / 7., 0, 1)
    vb = B(v, 1.)
    ax = np.abs(s.X)
    dk = np.select([win, fl & near, far, lite & near, near],
                   [0 * v, .34 * (1 - vb) + .30 * np.clip(ax / 9 - .3, 0, 1), .30 + .42 * np.clip((s.Zh - 3) / 14., 0, 1) - .30 * vb + .10 * np.clip(ax / 12, 0, 1),
                    .80 * np.clip(1 - vb * 1.5, 0, 1), np.interp(vb, [0, .10, .40, .9], [1.02, .86, .48, .10])], .5)
    dk = np.clip(dk, 0, 1).astype(np.float32)
    lt = np.select([win, fl & near, far, lite & near, near], [.96 + 0 * v, np.clip(vb - .56, 0, 1) * .9, np.clip(vb - .66, 0, 1) * .8, np.clip(vb - .36, 0, 1) * 1.75, np.clip(vb - .44, 0, 1) * 1.4], 0.)
    lt = np.clip(lt, 0, 1).astype(np.float32)
    CO, CH = hexc('101114'), hexc('f4f0e6')
    un = np.clip(1.15 - .45 * np.clip((ax - 7) / 2.2, 0, 1), .4, 1)
    wave = np.random.default_rng(6).standard_normal(66)
    for k, w, pr in (('ccv', 1.5, .36), ('rid', 1.5, .55), ('crv', 1.6, .60), ('sil', 2.9, .92), ('str', 1.3, .60)):
        L = s.C1[k]
        d, q, vv = np.clip((L.at(s.z) - 20) / 40, 0, 1), L.at(dk), np.clip(L.at(s.v0) / 5., 0, 1)
        dark = (q > .62) & (d < .3)
        pv = np.clip(1 + .36 * np.interp(np.arange(len(L.X)) % 1501, np.arange(0, 1501, 23), wave), .30, 1.5)
        w_ = w * (1 - .42 * d) * (.8 + .35 * pv) * taper(L, 26, .6, .12) / 2
        L2 = wob(L, .75, 80, 5)
        s.lift(book, L2, w_ * .72, CH, np.where(dark & (k != 'ccv'), pr * (.10 + .62 * vv) * pv, 0), 3., 21, True)
        s.lift(book, L2, w_, CO, np.where(dark, 0, pr * (1 - .38 * d) * L.at(un) * pv), 2., 22, True)
    L = hatch(s.mer, s.lab, np.where(cloth & near & (dk > .25) & (dk < .9) & s.new, np.interp(dk, [.25, .9], [17., 11.]), 0), 200, 30, seed=3, close=.75, sig=4.)
    q = L.at(dk)
    s.lift(book, wob(L, .7, 90, 3), (.8 + 2.2 * q) * taper(L, 40, .7, .05) / 2, CO, .30 + .45 * q, 2., 23)
    L = hatch(s.mer, s.lab, np.where(cloth & (lt > .14) & s.new, np.interp(lt, [.14, 1], [14., 8.]), 0), 170, 24, seed=4, close=.75, sig=4.)
    q = L.at(lt)
    s.lift(book, wob(L, .7, 90, 4), (1.2 + 4. * q) * taper(L, 34, .7, .05) / 2, CH, .30 + .60 * q, 3., 24)
    L = hatch(np.zeros((H, W), np.float32), s.lab, np.where(fl & near & (vb > .42) & s.new, np.interp(vb, [.42, .8], [17., 8.]), 0), 150, 26, seed=8, close=.85, sig=3.)
    q = np.clip(L.at(vb) * 1.4 - .4, 0, 1)
    s.lift(book, wob(L, .6, 120, 8), (1.2 + 2.6 * q) * taper(L, 40, .7, .05) / 2, CH, .30 + .55 * q, 3., 25)


if __name__ == "__main__":
    t0, books, done = time.time(), {"9": Book(), "13": Book()}, []
    for x in (0, -3, 3):
        s = View(x)
        if done:
            s.unseen(done)
        s.zmin = cv2.erode(s.z.astype(np.float32), np.ones((3, 3), np.uint8))
        s.C1, s.C2 = s.contours(20, 3.2), s.contours(10, 2.)
        if "13" in WANT:
            scratch(s, books["13"])
        if "9" in WANT:
            chalk(s, books["9"])
        done.append(s)
        print("镜头", x, "新露出来", round(float(s.new.mean()), 3), round(time.time() - t0, 1), "秒", flush=True)
    if "9" in WANT:
        books["9"].save(f"{OUT}/stage_3")
    if "13" in WANT:
        books["13"].save(f"{OUT}/stage_4")
