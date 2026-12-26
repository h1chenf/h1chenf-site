"""旧金漆：像一面供了几百年的壁画，也像漆过、贴过金的木雕。平光，没有影子；东西是小片拼的，样样描清楚；金掉了，漆裂了。
用法：lacquer.py"""
from common import *
import build, math
S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); near = lambda *q: S.named(*q); of = S.of; sky = ~S.hit & ~S.pool; P = S.p; leaf = of('叶'); n1 = lambda c, s, o=2, st=1.0: noise(c, s, o, stretch=st)

# ---------- 一、线：每一块的边先抹顺，再描 ----------
plate = near('瓦_左二') & (S.id > 1 << 20); rf = np.where(plate, (S.id - 1 - (1 << 20)) // 20000, 0)          # 主屋那片瓦顶，拿甲片来做
def tidy(): a = np.where(leaf, 0, S.id.astype(np.int64) * 256 + S.kind); a[plate] = -rf[plate] - 100; m = near('车盖'); a[m] = -99; a[S.pool] = -S.pool_id[S.pool] - 1; return relabel(smooth(a, 2.4))[0]
I = keep('漆_块', tidy, np.int32); kind = np.where(S.hit, S.kind, 255); d1, d2 = away(border(I)), away(border(np.where(leaf, 254, np.where(S.pool, 253, kind)))); lw = 1 + .28 * n1(90, 3); far = ss(60, 9, S.far); line = lambda d, w: ss(w + .9, w - .9, d)
key = blur(np.clip(S.n @ np.float32([-.40, -.62, .67]), 0, 1), 1.6); fold = blur(key, 2.5) - blur(key, 12); soft = of('衣', '巾', '布', '裤', '麻', '皮', '靴'); ink = np.maximum(line(d1, .75 + .75 * far * lw), line(d2, 1.0 + 1.5 * far * lw)); ink = np.where(leaf, line(away(border(np.where(leaf, S.id, 0))), .9) * .8, ink); ink = np.maximum(ink, soft * ~near('皮_头') * ss(-.05, -.11, fold) * .85); wash = np.exp(-d1 / (4 + 22 * far)); say('线好了')

# ---------- 二、颜色：每样一个石头颜料，挨着边晕深一点 ----------
C = {'叶': ('4c7c62', '2c5442'), '灰泥': ('ddd0b0', 'b49c74'), '灰泥_左一': ('8c3524', '561a12'), '灰泥_右一': ('8aa287', '55755f'), '灰泥_左二': ('e2d6b6', 'bca47a'), '塔': ('e6dcc2', 'b8a47e'), '木': ('9c3422', '5c1810'), '石': ('6f8f7c', '3c5e52'), '路': ('b98a45', '8c5f28'), '土': ('8c6630', '6a4a20'), '瓦': ('9a4a2c', '642a18'), '玻璃': ('c9b384', '8c7448'), '玻璃_窗左': ('f0d690', 'c89a48'), '铁': ('2a1c14', '160e0a'), '布': ('3c5c6c', '223a48'), '麻': ('d8c69c', 'a88c5c'), '皮': ('ecd4b4', 'd09c7c'), '发': ('1e1612', '120c0a'), '衣': ('a03a26', '641c12'), '裤': ('c09a54', '8c6a30'), '靴': ('241a14', '140e0a'), '巾': ('5c8a6c', '2e5a46'), '树皮': ('8c6a48', '543a24'), '屋里': ('2a1a12', '1a0f0a'), '牌': ('1e1410', '120b08'), '字': ('d0a040', 'a87828'), '陶': ('6c4228', '40241a'), '水': ('3c6a70', '204850'), '亮': ('fff0c0', 'ffd070')}
T = np.zeros((2, 256, 3), np.float32)
for i, n in enumerate(S.names): T[:, i] = [rgb(h) for h in next(C[k] for k in (n[:5], n[:4], n.split('_')[0]) if k in C and (k != '玻璃_窗左' or n == '玻璃_窗左二'))]
a, b = T[0][kind], T[1][kind]; r = per(S.id, 5, 3); hexes = lambda s: np.stack([rgb(h) for h in s.split()]); red, green, blue, white, black = hexes('ac3a22 4c7c62 35566a e8dcc0 1a120e')
o = On(of('石'), r=r); q = (o.r[:, 0] * 5).astype(int).clip(0, 4); o.paint(a, hexes('6f8f7c 5e7f8c b09a6c 7c9c80 8a9a92')[q]); o.paint(b, hexes('3c5e52 2e4c5c 7c6438 466a54 54645c')[q]); o = On(near('石_阶', '石_槛', '石_台')); o.paint(a, rgb('cfc6ac')); o.paint(b, rgb('988a6a'))
o = On(leaf, r=r, n=S.n, p=P); u = np.clip(.28 + .55 * o.r[:, 1] + .35 * (o.n[:, 2] > 0) - .25 * ss(2.6, 4.2, o.p[:, 2]), 0, .999); q = hexes('2c5442 3c6a50 548264 7a9c72 98a870 b08a40')[(u * 6).astype(int)]; o.paint(a, q); o.paint(b, q * .55); a[of('路')] *= (.86 + .28 * r[of('路'), 2])[:, None]
c = mix(a, b, np.clip(wash * .85 + .055 * n1(26, 9) + .05 * n1(9, 10), 0, 1)); gold = np.zeros((H, W), np.float32); say('颜色好了')

# ---------- 三、花纹 ----------
band = lambda x, a, b, s: ss(a - s, a + s, x) * ss(b + s, b - s, x); px = 1 / S.ppm()          # px：一像素合几米
G = dict(uv=S.uv, p=P, n=S.n, px=px, d1=d1, far=far)
def roundel(u, v, s, px):          # 团花：错开的圆，一圈边，里头八瓣。返回 (外圈, 花瓣, 花心和圈外的点)
    j = np.floor(v / s); x = u / s + .5 * (j % 2); x, y = x - np.floor(x) - .5, v / s - j - .5; q = np.hypot(x, y); t = np.arctan2(y, x); f = 1.2 * px / s; return band(q, .36, .41, f), ss(.30 + f, .30 - f, q / (.86 + .14 * np.cos(8 * t))) - ss(.10 + f, .10 - f, q), ss(.10 + f, .10 - f, q) + band(q, .455, .47, f) * .6
def beam(m, w=.17, s=.92):          # 梁上的彩画：一段绿一段蓝，中间夹红，边上走白线和金线
    o = On(m, **G); u, v = o.uv[:, 0], np.abs(o.uv[:, 1]); q = u / s + .5; j = np.floor(q); t = np.abs(q - j - .5) * 2; z = t + .22 * np.cos(np.clip(v / (w / 2), 0, 1.4) * 1.57); h = np.hypot((q - j - .5) * s, v); e = o.px
    o.paint(c, np.where((j % 2)[:, None] > 0, green, blue), ss(.86, .84, z)); o.paint(c, white, band(z, .80, .86, .012)); o.paint(c, red, ss(.90, .92, z)); o.paint(c, white, band(h, .040, .050, e)); o.paint(c, red, ss(.040 + e, .040 - e, h)); o.top(gold, np.maximum.reduce([band(z, .87, .90, .010), band(v, w * .40, w * .46, e), ss(.018 + e, .018 - e, h)]))
beam(near('木_枋左二', '木_梁门', '木_梁左二', '木_枋右一', '木_梁右一', '木_枋左一', '木_梁左一', '木_枋右二', '木_梁右二')); o = On(near('木_柱', '木_门框', '木_窗', '木_牌框', '木_车身', '木_凳', '木_板窗', '木_门扇') & (S.far < 16), **G); o.top(gold, line(np.abs(o.d1 - (4 + 5 * o.far)), .8 + .5 * o.far) * .9)
gold[near('铁_桶箍', '铁_车箍', '铁_灯', '铁_牌', '铁_门环', '铁_扣子', '铁_水管')] = .95; gold[near('木_博风', '瓦_脊')] = .9; gold[of('字')] = 1
o = On(near('车盖'), **G); c_, s_ = math.cos(math.radians(-52)), math.sin(math.radians(-52)); X, Y = o.p[:, 0] - 1.72, o.p[:, 1] - 4.62; lx, ly = X * c_ + Y * s_, -X * s_ + Y * c_; q = roundel(ly, np.where(o.n[:, 2] > .55, lx, o.p[:, 2] * 1.05), .23, o.px); hem = np.minimum(np.abs(ly + .86), np.abs(ly - .04)); o.paint(c, red, q[1]); o.top(gold, q[0]); o.top(gold, q[2]); o.paint(c, red, ss(.062, .056, hem)); o.top(gold, band(hem, .060, .068, o.px) + band(hem, .012, .018, o.px))
t = math.radians(build.turn_of(build.L2)); org = (build.L2[0][0] + 1.56 * math.cos(t) + .24 * math.sin(t), build.L2[0][1] + 1.56 * math.sin(t) - .24 * math.cos(t), .28); o = On(of('衣'), slv=near('袖'), **G); w = np.arctan2(o.p[:, 1] - org[1], o.p[:, 0] - org[0]) * .21; h = o.p[:, 2] - org[2]; q = roundel(w, h, .155, o.px); hem = np.where(o.slv, .965, .585); o.top(gold, q[0] * .9); o.paint(c, green, q[1]); o.top(gold, q[2]); o.paint(c, green, ss(hem, hem - .005, h)); o.top(gold, band(h - hem, 0, .012, o.px))
for q in np.unique(rf[plate]):          # 瓦顶：黑漆的甲片，一排压一排，拿象牙白、苔绿、橙的绳子编起来
    m = plate & (rf == q); u, v = flat_uv(S.uv, m); o = On(m, u=u, v=v, px=px); u, v, e = o.u, o.v, o.px * 1.1; j = np.floor(v / .27); y = v / .27 - j; i = np.floor(u / .095); x = u / .095 - i; o.paint(c, rgb('4a2016')); o.paint(c, rgb('6e3322'), ss(.95, .30, y) * .75 * (.55 + .45 * np.sin(x * np.pi))); o.paint(c, rgb('160c08'), ss(.075, .02, np.minimum(x, 1 - x)))
    tw = np.sin((u / .052 + y * 5) * 2 * np.pi) * .5 + .5; o.paint(c, mix(np.broadcast_to(rgb('a8884e'), (len(u), 3)), rgb('efe0b4'), ss(.25, .6, tw)[:, None]), band(y, .03, .26, e / .27)); o.paint(c, rgb('1c100a'), band(y, .27, .32, e / .27) * .8); w = u / .62 + .5 * (j % 2) + .13 * (j % 3); k = np.floor(w); f = (w - k) * .62; w = f / .042; n = np.floor(w); w = w - n; cd = (k * 7 + j * 3).astype(int) % 5; cols = hexes('efe0b4 7f8f5c c4622c efe0b4 8a9a68'); on = (n < 3) * band(w, .14, .86, e / .042); o.paint(c, cols[cd] * (.72 + .28 * np.sin(np.pi * np.clip(w, 0, 1)) * (1 + .3 * np.sin(y * 40)))[:, None], on * ss(.24, .30, y)); o.top(gold, band(y, .93, .985, e / .27) * .9)
o = On(near('灰泥_左二'), p=P, px=px); L = np.array([math.cos(t), math.sin(t)]); q = np.array(cam.lamp()); E0 = np.array(cam.EYE); nv = np.array([-L[1], L[0], 0]); w0 = np.array([*build.L2[0], 0.0]); q = E0 + (q - E0) * ((w0 - E0) @ nv / ((q - E0) @ nv)); u, v = (o.p[:, :2] - q[:2]) @ L, o.p[:, 2] - q[2]; r_ = np.hypot(u, v); an = np.arctan2(v, u); e = o.px; ray = ss(.35, .65, .5 + .5 * np.sin(an * 28 + 2.2 * np.sin(r_ * 26)))          # 灯的光画成一圈圈的背光
o.paint(c, rgb('f2dfa6'), ss(.60 + e, .60 - e, r_)); o.paint(c, rgb('c4552c'), ray * band(r_, .17, .45, e) * .55); [o.paint(c, q_, band(r_, a_, b_, e)) for a_, b_, q_ in ((.455, .50, green), (.50, .515, white), (.515, .56, red), (.56, .60, rgb('e6cf94')))]; o.top(gold, band(r_, .445, .457, e) + band(r_, .592, .606, e) + ray * band(r_, .17, .44, e) * .5)

# 水：石青的底，鱼鳞一样的水纹；桶里也一样
gx, gy, gd = ground(); o = On(S.pool | near('水_桶'), x=gx, y=gy, d=gd); s_ = .17; e = o.d / (2 * cam.F) * 2.2 / s_; j = np.floor(o.y / s_ * 1.0); best = np.full(len(o.x), 9.0)
for k in (0, 1): J = np.floor(o.y / s_) + k; x = o.x / s_ + .5 * (J % 2); x = x - np.floor(x) - .5; r_ = np.hypot(x, (o.y / s_ - J + .0) * .9 + .0); best = np.where((r_ < .56) & (best > 8), r_, best)
b_ = np.clip(best, 0, .56); o.paint(c, rgb('2f6068')); [o.paint(c, q_, band(b_, a_ - .022, a_ + .022, np.minimum(e, .06)) * .9) for a_, q_ in ((.50, rgb('dfe6cf')), (.36, rgb('8fb8a8')), (.22, rgb('8fb8a8')))]; o.paint(c, rgb('1e4450'), ss(.12, .06, b_))
ink = np.where(S.pool, line(away(border(S.pool)), 2.6), ink)

# 天：一张张贴上去的金箔，当中几朵云
cx, cy = (xx + .03 * yy) / 168, (yy - .02 * xx) / 168; ix, iy = np.floor(cx).astype(int), np.floor(cy).astype(int); lf = per(ix + iy * 97 + 5000, 8, 2); seam = np.minimum(np.abs(cx - np.round(cx)), np.abs(cy - np.round(cy))) * 168; foil = .90 + .34 * (lf[..., 0] - .5) + .16 * n1(420, 41) + .05 * n1(9, 42); gold[sky] = 1; c[sky] = rgb('7a3420')
def cloud(cx, cy, s, flip=1):          # 一朵云：几条圆头的横条拼成大形，里头一圈一圈描
    m = np.zeros((H, W), np.uint8)
    for x0, x1, y, r in ((-2.6, 1.2, 0, .40), (-1.5, 2.3, .52, .34), (-.9, .9, -.52, .42), (.2, 3.2, .10, .26), (-3.4, -1.6, .42, .22)): cv2.line(m, (int(cx + flip * x0 * s), int(cy + y * s)), (int(cx + flip * x1 * s), int(cy + y * s)), 1, max(int(2 * r * s), 1))
    for x, y, r in ((-1.0, -.55, .55), (.35, -.85, .55), (1.35, -.35, .42), (-2.4, .05, .46), (2.3, .5, .36)): cv2.circle(m, (int(cx + flip * x * s), int(cy + y * s)), int(r * s), 1, -1)
    k = (m > 0) & sky; d = cv2.distanceTransform(m, cv2.DIST_L2, 5) / s; e = 1.3 / s; o = On(k, d=d.astype(np.float32)); f = o.d; gold.reshape(-1)[o.at] = 0
    for a_, b_, q_ in ((0, .09, 'efe6cc'), (.09, .17, 'a9c4a4'), (.17, .25, '6f9c84'), (.25, .33, '3f7468'), (.33, .41, 'efe6cc'), (.41, 9, 'b8452c')): o.paint(c, rgb(q_), band(f, a_, b_, e))
    for a_ in (.09, .17, .25, .33, .41): o.top(gold, band(f, a_ - .012, a_ + .012, e))
    L = []          # 卷儿
    for x, y, r in ((-1.0, -.55, .36), (.35, -.85, .36), (1.35, -.35, .27), (-2.4, .05, .30), (2.3, .5, .23)): th = np.linspace(0, 4.4 * np.pi, 60); q = r * (1 - th / th[-1] * .92); L.append((np.c_[cx + flip * (x + q * np.cos(th + 2.2)) * s, cy + (y + q * np.sin(th + 2.2)) * s], 2.6))
    g = draw(L) * k; global ink; ink = np.maximum(np.where(k, line(d * s, 1.8), ink), g * .9)
cloud(2050, 215, 66); cloud(2170, 640, 58, -1); cloud(2470, 60, 44, 1); say('花纹好了')
o = On(of('瓦') & ~plate & (S.far < 14), d1=d1, uv=S.uv); o.paint(c, rgb('4a2016')); o.paint(c, rgb('7a3a26'), ss(6, 30, o.d1) * .8); o.top(gold, line(np.abs(o.d1 - 7), 1.6) * .9)

# 脸
E = []; near_h = near('皮_头')
for q in (-1, 1): E += [(bend(f_([(q * .013, -.0965, 1.6425), (q * .030, -.0945, 1.6500), (q * .050, -.078, 1.6430)])), 1.5) for f_ in (head(),)] + [(bend(f_([(q * .015, -.0940, 1.6225), (q * .031, -.0955, 1.6275), (q * .049, -.0820, 1.6235)])), 1.5) for f_ in (head(),)] + [(f_([(q * .031, -.0945, 1.6245), (q * .031, -.0945, 1.6215)]), 2.0) for f_ in (head(),)]
f = head(); E += [(bend(f([(.010, -.1050, 1.6200), (.013, -.1120, 1.5975), (.002, -.1130, 1.5935), (-.010, -.1080, 1.5965)])), .9), (bend(f([(-.020, -.0980, 1.5690), (0, -.1035, 1.5670), (.020, -.0980, 1.5690)])), 1.0)]; ink = np.where(near_h, line(d2, 1.6), ink); ink = np.maximum(ink, draw(E)); ck = sum(np.exp(-((xx - q[0]) ** 2 + (yy - q[1]) ** 2) / 90) for q in f([(-.036, -.085, 1.596), (.036, -.085, 1.596)])); o = On(near_h, k=ck.astype(np.float32)); o.paint(c, rgb('cf6a50'), o.k * .55); lip = draw([(f([(-.012, -.1, 1.5665), (.012, -.1, 1.5665)]), 2.6)]); o = On(near_h, k=lip); o.paint(c, rgb('b03a2a'), o.k)

# ---------- 四、旧：裂、掉、灰 ----------
wx, wy = xx + 26 * n1(120, 51), yy + 26 * n1(120, 52); _, k1 = cells(wx / 150, wy / 190, 1); _, k2 = cells(wx / 44, wy / 52, 2); pat = ss(-.2, .7, n1(520, 53)); crack = np.maximum(ss(.020, .004, k1) * .75, ss(.05, .012, k2) * .42 * pat) * np.select([sky, soft | of('发')], [.35, .30], 1)
grp = (kind.astype(int) * 7) % 5; w = sum((grp == q) * n1(150, 540 + q, 5) for q in range(5)) + .40 * n1(26, 55, 3) + .55 * np.exp(-d2 / 26) + .35 * ss(.6, 0, P[..., 2]) * S.hit; th = np.select([of('灰泥', '塔'), of('木', '瓦'), of('路', '石'), sky, of('皮', '发', '牌', '字', '叶', '巾', '衣')], [1.42, 1.40, 1.55, 1.30, 3.2], 1.75).astype(np.float32); los = ss(th, th + .07, w); deep = ss(th + .05, th + .14, w); relief = blur(los, 1.4); emb = np.clip((np.roll(relief, (2, 2), (0, 1)) - np.roll(relief, (-2, -2), (0, 1))) * .42, -.3, .3)          # 掉皮：一样东西掉到自己的边就停，边角、墙根掉得多
gl = np.clip(ss(.55, .95, n1(26, 56, 4) * .5 + .5 + .25 * n1(190, 57)), 0, 1) * np.where(sky, .55, .8) + ss(3.2, .5, seam) * sky * .55; g = gold * (1 - np.clip(gl, 0, 1) * .85); hollow = np.clip(1 - blur(S.light['天'][..., 0], 3) / .36, 0, 1) * S.hit
lum = np.where(sky, foil, .52 + .62 * key + .14 * n1(60, 58)); shine = np.where(sky, .10 + .16 * ss(.3, 1.2, n1(260, 59)), ss(.72, .98, key + .08 * n1(40, 60))); metal = rgb('dcaa48') * (lum ** 1.7)[..., None] + rgb('fff0b8') * (shine * .55)[..., None]; bole = rgb('6e2c1a')
c = c * (1 + .10 * n1(7, 61) + .07 * n1(300, 62))[..., None]; c = c * (.86 + .20 * key)[..., None]; c = np.where(gold[..., None] > .02, c + (bole - c) * (gold * .8)[..., None], c); out = c + (metal - c) * g[..., None]; out = out * (1 - ink * .90 * (1 - .25 * ss(.3, 1.1, n1(24, 63))))[..., None] + rgb('1e120c') * (ink * .9)[..., None] * .6
geso = rgb('d3c39c') * (1 + .10 * n1(12, 64))[..., None]; clay = rgb('86603a') * (1 + .22 * n1(9, 65, 3))[..., None]; under = geso + (clay - geso) * deep[..., None]; under = np.where(sky[..., None], bole, under); out = out + (under - out) * los[..., None]; out = out * (1 + emb)[..., None]; out = out * (1 - crack)[..., None] + rgb('3a2616') * crack[..., None] * .5
dust = np.clip(.09 + .07 * n1(480, 66) + .02 * n1(20, 67), 0, .3); out = out + (rgb('b99d6c') - out) * dust[..., None]; out = out * (1 - .55 * hollow)[..., None]; vg = 1 - .38 * ss(.55, 1.25, np.hypot((xx / W - .52) * 1.15, yy / H - .50) * 1.35); out = out * vg[..., None] * np.float32([1.0, .965, .90]); save(out * 1.02, '旧金漆')
