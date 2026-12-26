"""刻线：铜版画。没有一块涂满的颜色，明暗全看线排得密还是疏、下手重还是轻；太阳照着的地方就露着纸。
每样东西的线顺着它自己走：石板一圈圈往里收，墙一片一片斜着排，木头顺着纹，人身上绕着身子；越远线越细、越淡。
用法：line.py"""
from common import *
S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); near = lambda *q: S.named(*q); of = S.of; sky = ~S.hit; P = S.p; pool = S.pool; leaf = of('叶'); r = per(S.id, 5, 3); f3 = lambda *v: np.float32(v); far = S.far

# ---------- 一、明暗：从 0（露纸）到 1（最黑） ----------
C = dict(灰泥=.88, 石=.64, 路=.66, 土=.4, 木=.46, 瓦=.52, 玻璃=.22, 铁=.16, 布=.80, 麻=.86, 皮=.98, 发=.16, 衣=.46, 裤=.36, 靴=.10, 巾=.95, 树皮=.50, 叶=.48, 屋里=.10, 牌=.95, 字=.02, 陶=.55, 塔=.90, 水=.30, 亮=1.6)
T = np.ones(256, np.float32) * .5
for i, n in enumerate(S.mat): T[i] = C.get(n, .5)
kind = np.where(S.hit, S.kind, 255); L = {k: v.mean(-1) for k, v in S.light.items()}; dark = 1 - np.clip((L['日'] * 1.05 + L['天'] * 2.1) * T[kind] * (.88 + .24 * r[..., 0]) / .335, 0, 1) ** .66; tub = pool & (yy < 1670) & (xx < 800)
form = 1 - np.clip(S.n @ (f3(-.52, -.50, .69)), 0, 1); m = near('叶_'); o = P[m].mean(0); v = P - o; form = np.where(m, 1 - np.clip(v @ f3(-.52, -.40, .75) / (np.linalg.norm(v, axis=-1) + .5) * .9 + .25, 0, 1), form); soft = of('衣', '裤', '巾', '布', '麻', '陶', '皮', '叶', '树皮') | near('木_桶'); valley = np.clip(-(blur(form, 3) - blur(form, 16)) * -3.2, 0, .35) * of('衣', '裤', '巾', '布'); dark = np.where(soft, np.clip(dark * .62 + .50 * form ** 1.3 + valley, 0, .92), dark); dark = np.where(of('皮', '巾'), dark * .62, dark); dark = np.where(of('发'), .88, dark); dark = np.where(tub, .74, dark); dark = np.where(sky & ~pool, 0, dark) * (1 - .45 * ss(9, 60, far))          # 软的、圆的东西再顺着起伏添一点

# ---------- 二、线怎么排 ----------
c_, s_ = np.cos(np.radians(cam.YAW)), np.sin(np.radians(cam.YAW)); cR, cF, cU = f3(c_, -s_, 0), f3(s_, c_, 0), f3(0, 0, 1); ray = (((xx + .5) / 2 - 960) / cam.F)[..., None] * cR + cF + ((540 + cam.SHIFT[1] * 1920 - (yy + .5) / 2) / cam.F)[..., None] * cU; D = np.where(S.hit, (P - f3(*cam.EYE)) @ cF, 30)
hand = .15 * noise(64, 1, 2) + .06 * noise(15, 2); press = 1 + (.30 * noise(46, 3, 2) + .22 * noise(11, 4)) * (1 - .8 * dark)          # 手抖、下手轻重
def lay(u, px, w):          # u：第几条线（小数）；px：线和线隔几个像素；w：线占多宽，0 到 1
    w = np.clip(w * press, 0, 1); return np.clip((w - np.abs(u - np.rint(u)) * 2) * px / 2 + .5, 0, 1) * ss(.45, 1.25, w * px)
@njit(parallel=True, fastmath=True)
def _ruled(P, A, N, R, D, w, slip, hand, press, cR, gap, F2):
    h, m = D.shape; out = np.zeros((h, m), np.float32)
    for y in prange(h):
        for x in range(m):
            v = min(w[y, x] * press[y, x], 1.0)
            if v <= .02: continue
            a, n, r = A[y, x], N[y, x], R[y, x]; nr = n[0] * r[0] + n[1] * r[1] + n[2] * r[2]
            if abs(nr) < .05: nr = -.05
            ar = (a[0] * r[0] + a[1] * r[1] + a[2] * r[2]) / nr; g = max(np.hypot(a[0] * cR[0] + a[1] * cR[1] - ar * (n[0] * cR[0] + n[1] * cR[1]), a[2] - ar * n[2]) * D[y, x] / F2, 1e-7)          # 挪一个像素，合几米
            k = np.log2(max(gap[y, x] * g / .01, 1e-6)); kf = np.floor(k); t = min(max((k - kf - .45) / .5, 0.0), 1.0); o = 1 - t * t * (3 - 2 * t); s = .01 * 2 ** kf; u = (P[y, x, 0] * a[0] + P[y, x, 1] * a[1] + P[y, x, 2] * a[2] + slip[y, x] * .4 + hand[y, x] * gap[y, x] * g) / s; j = np.rint(u); v = v * 2 / (1 + o) * (o if int(j) % 2 else 1.0); px = s / g; t = min(max((v * px - .45) / .8, 0.0), 1.0); out[y, x] = min(max((v - abs(u - j) * 2) * px / 2 + .5, 0.0), 1.0) * t * t * (3 - 2 * t)
    return out
def ruled(a, w, gap=8.0):
    """在东西的表面上排线。a：垂直于线的方向（世界里的）；线隔多远按画面算，远了自动两条并一条，不会糊成一片。"""
    gap = np.broadcast_to(np.float32(gap), (H, W)).copy()
    return _ruled(P, a.astype(np.float32), S.n, ray, D.astype(np.float32), w.astype(np.float32), slip, hand, press, cR, gap, 2 * cam.F)
e1 = np.stack([-S.n[..., 1], S.n[..., 0], np.zeros((H, W), np.float32)], -1); m = np.linalg.norm(e1, axis=-1, keepdims=True); e1 = np.where(m > .2, e1 / np.maximum(m, 1e-6), f3(1, 0, 0)); e2 = np.cross(S.n, e1); across = lambda th: e1 * -np.sin(th)[..., None] + e2 * np.cos(th)[..., None]          # e1、e2：表面上横着、竖着的两个方向
zoom = 2 ** np.rint(np.log2(np.maximum(far, 1) / 6)); pid, _ = cells((P * e1).sum(-1) / (.95 * zoom) + .16 * noise(150, 6, 2), (P * e2).sum(-1) / (.62 * zoom) + .16 * noise(150, 7, 2), 3); q = per(pid.astype(np.int64) + S.kind.astype(np.int64) * 70000, 8, 2); slip = q[..., 1]          # 墙上一小片一小片地排，手够得着那么大
flatw = of('灰泥', '牌', '石', '土', '玻璃', '屋里', '塔', '字'); base = per(np.where(of('石'), S.id, S.kind.astype(np.int64) + 9_000_000), 9); base = np.select([base < .25, base < .5, base < .75], [.95, .35, -.75], -.30).astype(np.float32); th = base + (q[..., 0] - .5) * .34; A = across(th)
for n, a in (('衣', (.30, .05, .95)), ('裤', (.05, .05, 1)), ('巾', (.75, .1, .65)), ('皮', (.35, .1, .93)), ('发', (.9, .2, .2)), ('靴', (.2, .1, .97)), ('布', (.42, .62, .66)), ('麻', (.25, .15, .95)), ('陶', (0, 0, 1)), ('铁', (0, .1, 1))): A[of(n)] = f3(*a) / np.linalg.norm(a)
body = of('衣', '裤', '巾', '皮', '发', '靴', '布', '麻', '陶', '铁'); slip = np.where(body, 0, slip).astype(np.float32); B = across(th + 1.15); B[body] = np.cross(S.n[body], A[body]); say('方向定了')
ink = np.where(flatw | body, ruled(A, np.clip(dark * 1.12, 0, .50), np.where(of('衣', '裤', '皮', '巾', '发', '靴'), 5.2, 8.0)), 0); grain = flat(strokes(S.flow(), 56, 5, 2.2) + .22 * noise(4, 8)); woody = of('木', '树皮', '瓦', '叶'); ink = np.where(woody, ss(dark * .62 + .06, dark * .62 - .06, grain), ink)
I = np.where(leaf, 0, S.id.astype(np.int64) * 256 + S.kind); I[pool] = -S.pool_id[pool] - 1; I = keep('线_块', lambda: relabel(smooth(I, 1.6))[0], np.int32); d1, d2 = away(border(I)), away(border(np.where(leaf, 254, np.where(pool, 253, kind)))); top = of('路') | (of('石') & (S.n[..., 2] > .7)); road = far > 13; ink = np.where(of('路') & road, lay(yy / 7 + hand * .6, 7, np.clip(dark * .62, 0, .4)), np.where(top, lay(d1 / 8.5 + hand * .8 + .5, 8.5, np.clip(dark * 1.0, .08, .56)), ink))          # 石板：一圈一圈往里收
ink = np.maximum(ink, ruled(B, np.clip((dark - .36) * 1.10, 0, .46))); ink = np.maximum(ink, ruled(across(th - .85), np.clip((dark - .62) * 1.6, 0, .62))); say('线排好了')

# 天：一道道长横线，云的地方空着。水：也是横线，映着的东西跟着断开
v = yy / 900; cl = noise(250, 11, 4, stretch=2.4); ds = np.clip((.42 - .40 * v) * ss(.55, -.15, cl) + .16 * ss(.25, .05, np.abs(cl - .45)) * (1 - v), 0, .5); press_, press = press, 1 + .45 * noise(34, 13, 2, stretch=26); ink = np.where(sky & ~pool, lay(yy / 11 + 1.3 * noise(640, 12, 2, stretch=2.5) + hand * .35, 11, ds), ink); press = press_
dw = cv2.remap(np.where(pool, dark, 0).astype(np.float32), (xx + 5 * noise(9, 14, 1, stretch=14)).astype(np.float32), yy, cv2.INTER_LINEAR); ink = np.where(pool, lay(yy / 7.5 + .35 * noise(26, 15, 2, stretch=6), 7.5, np.clip(dw * .95 + .07, 0, .80)), ink)

# ---------- 三、轮廓：直的边一笔拉过去，收不住就划出头 ----------
lsd = cv2.createLineSegmentDetector(); E = []; rg = np.random.default_rng(4); near_ = np.minimum.reduce([np.roll(far, s, a) for s in (-4, 4) for a in (0, 1)])
for seed in (21, 22):
    seg = lsd.detect((per(I, seed) * 255).astype(np.uint8))[0].reshape(-1, 4)
    for x0, y0, x1, y1 in seg:
        n = np.hypot(x1 - x0, y1 - y0); a, b = int(np.clip((y0 + y1) / 2, 0, H - 1)), int(np.clip((x0 + x1) / 2, 0, W - 1))
        if n < 34 or leaf[a, b]: continue
        d = np.array([x1 - x0, y1 - y0]) / n; o = np.minimum(rg.uniform(.1, 1, 2) * .13 * n, 30) * (rg.random(2) < .6); w = (1.0 + 1.5 * (d2[a, b] < 4) * rg.uniform(.6, 1.2)) * (1 - .5 * float(ss(8, 45, near_[a, b]))) * (.8 + .5 * dark[a, b]); k = np.linspace(0, 1, 5); m = np.array([x0, y0]) + d * (-o[0] + k * (n + o.sum()))[:, None] + np.array([-d[1], d[0]]) * (np.sin(k * np.pi) * rg.normal(0, 1.1) + rg.normal(0, .5, 5))[:, None]; E.append((m, w * np.array([.5, 1, 1.05, .9, .35])))
say('轮廓', len(E)); edge = np.clip(1.15 - d1, 0, 1) * ss(-.9, .1, noise(30, 23, 2)); ink = np.maximum.reduce([ink, edge * .85 * (1 - .4 * ss(9, 50, far)), draw(E), np.where(near('皮_头'), 0, 0)]); ink = np.where(near('皮_头') & (dark < .5), ink * .55, ink); ink = np.maximum(ink, draw(face())); ink = np.where(near('字'), np.maximum(ink, .93), ink)

# ---------- 四、印到纸上 ----------
paper = rgb('ede4d0') * (1 + .022 * noise(3, 31) + .030 * noise(420, 32, 3) + .012 * noise(26, 33, 2, stretch=5))[..., None]; paper = paper * (1 - .10 * ss(.5, 1.2, np.hypot((xx / W - .5) * 1.3, (yy / H - .5) * 1.3)))[..., None]; black = rgb('2a1d14') * (1 + .5 * ss(8, 60, far))[..., None]; ink = ink * (.95 - .34 * ss(10, 70, far) * ~sky - .30 * (sky & ~pool)) * (1 + .06 * noise(5, 34)); out = paper + (black - paper) * np.clip(blur(ink, .6), 0, 1)[..., None]; save(out, '刻线')
