"""套色：木版套色印。一版墨线，十来版平涂的颜色，一版里不调明暗；远近和天色靠同一版里擦出来的深浅（晕色），影子是多印的一版蓝灰。
平的地方留着不动（墙是纸的本色），细的东西交给线：瓦一片片的、木头的缝、衣服的褶、脸。远处不勾墨线，只印淡淡一块颜色。
夜里（街的文件夹里要有 光_月 和 月.json）：颜色还是那几版，上面再盖一版蓝灰，月亮照着的地方盖得薄、背着的盖得厚；灯照到的地方这一版擦掉；月亮是留出来的纸。
用法：print.py [样=街] [夜]          样：存出来的图叫 套色_样；夜：画月夜那张，名字后面再加 _夜"""
from common import *
from parts import *
TAG = dict(a.split('=') for a in sys.argv[1:] if '=' in a).get('样', ''); NIGHT = '夜' in sys.argv[1:]; NAME = '套色' + ('_' + TAG if TAG else '') + ('_夜' if NIGHT else '')
S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); far = S.far; f3 = lambda *v: np.float32(v)

# ---------- 一、哪儿是哪一块：边抹圆了的 ----------
Q = Parts(S); C, kind, piece, mat, M, N, sky, pool, leaf, near_ = Q.C, Q.kind, Q.piece, Q.mat, Q.M, Q.N, Q.sky, Q.pool, Q.leaf, Q.near; say('块')

# ---------- 二、颜色分哪几版 ----------
INK = dict(蓝='2c669d', 靛='263f5b', 夜='1c2533', 瓦='8496a3', 石='cfc3ab', 石二='c2baab', 石三='d9c6a6', 土='b89d79', 红='a9503b', 褐='70503f', 木='c4935a', 绿='6b8e78', 叶='5f8d63', 叶暗='3b6957',
           黄='e4b84f', 麻='d9be86', 肉='ecc6a6', 陶='a3613f', 裤='6b6159', 塔='aebdc8', 远='c3cbcd', 皮树='7b6755', 粉='efc0a0', 影='8d9bb6', 墨='221e1c')
def block(n):
    m, t = (n.split('_', 1) + [''])[:2]
    if m == '灰泥': return '远' if t == '远' else ''
    if m == '木': return '绿' if '板窗' in t else '红' if any(k in t for k in ('窗', '门框', '梁', '牌框')) else '褐' if any(k in t for k in ('枋', '柱', '檐', '椽', '博风')) else '木'
    if m == '屋里': return '塔窗' if '塔' in t else '夜'
    return dict(石='石', 路='石', 土='土', 瓦='瓦', 玻璃='靛', 铁='墨', 亮='黄', 牌='', 字='墨', 树皮='皮树', 麻='麻', 布='', 陶='陶', 皮='肉', 发='墨', 衣='靛', 裤='裤', 靴='墨', 巾='红', 塔='塔',
                眼圈='靛', 眼珠='陶', 眼仁='墨', 铜='绿', 林='叶暗', 黑='墨').get(m, '')          # 眼白、瀑布不印，留纸
names = sorted(INK) + ['塔窗', '花', '夜天']; INK.update(塔窗='7f9cb8', 花='e58f86', 夜天='27416b', 夜罩='6a7c9d'); B = np.zeros((H, W), np.uint8); KB = np.zeros(256, np.uint8)
for i, n in enumerate(S.names): b = '黄' if n == '铁_扣子' else '瓦' if n == '铁_水管' else block(n); KB[i] = names.index(b) + 1 if b else 0
B = KB[kind]; nb = lambda b: names.index(b) + 1; A = np.ones((H, W), np.float32)          # B：这个像素印哪一版；A：这一版在这儿上多少颜料
r = per(piece + kind.astype(np.int64) * 100003, 3, 3)

# 石板：三种石头轮着来。叶子：一片一个颜色，照着太阳的浅、背着的深
m = M('路'); B[m & (r[..., 0] > .62)] = nb('石二'); B[m & (r[..., 0] < .2)] = nb('石三')
L = {k: v.mean(-1) for k, v in S.light.items()}; sun = L['日']; rawleaf = S.of('叶') & ~S.pool; lid = np.where(rawleaf, S.id, 0); cnt = np.bincount(lid.ravel()); tot = np.bincount(lid.ravel(), sun.ravel()); lsun = (tot / np.maximum(cnt, 1))[lid]; rl = per(lid, 7)
clump = blur(np.where(rawleaf, lsun, 0).astype(np.float32), 9) / np.maximum(blur(rawleaf.astype(np.float32), 9), 1e-3); B[leaf] = nb('叶'); B[leaf & ((clump < .13) | (rl < .07))] = nb('叶暗'); A[leaf] = np.where(rl > .90, .70, 1)[leaf]
flo = leaf & (S.of('花', '蕊') | ~rawleaf.any()); B[flo] = nb('花'); A[flo] = .42 if NIGHT else .92; B[flo & S.of('蕊')] = nb('黄'); A[flo & S.of('蕊')] = 1          # 梅花：一版粉，花心点黄；不勾线

# ---------- 三、影子那一版：太阳照不到的地方，边是硬的 ----------
roof = M('瓦'); lit = Q.sun(key='月' if NIGHT else '日', least=.11 if NIGHT else .115, speck=7000 if NIGHT else 900)
shade = (~lit & S.hit & ~leaf & ~pool & ~sky & ~M('屋里', '铁', '发', '靴', '字', '亮', '塔', '瓦') & (far < 30)).astype(np.float32); say('影')

# ---------- 四、晕色：同一版里擦出深浅 ----------
v = yy / H
A[sky] = (ss(.30, -.02, v) ** 1.25 * 1.0)[sky]; B[sky] = nb('蓝'); cl = noise(110, 81, 3, stretch=4.5) + .35 * noise(26, 82, 2, stretch=2.2) - 2.2 * np.abs(v - .115) / .09; cloud = sky & (cl > .12)
if not NIGHT: A[cloud] = 0; A[sky & ~cloud & (cl > -.18)] *= .55          # 天：顶上一道深蓝往下擦没
moon = np.zeros((H, W), bool)
if NIGHT:          # 夜里的天：一版深蓝从顶上往下擦淡，云是擦薄的一道，月亮和它周围一圈留出来
    mx, my, mr = moon_at(); dm = np.hypot(xx - mx, yy - my); moon = sky & (dm < mr); B[sky] = nb('夜天'); A[sky] = ((.50 + .48 * ss(.44, -.02, v) ** 1.15) * (1 - .36 * np.exp(-(np.maximum(dm - mr, 0) / (mr * 2.6)) ** 2)))[sky]; A[cloud] *= .70; A[moon] = 0
glow = sky & (v > .2); pink = np.where(sky, ss(.22, .44, v) * (.30 if NIGHT else .55), 0).astype(np.float32)          # 天脚另印一版淡红
ground = M('路', '土') | N('石_阶', '石_槛'); A[ground] *= (1 - .10 * ss(.60, 1.0, v))[ground]; foot = np.where(M('路', '土'), ss(.80, 1.02, v) * .55, 0).astype(np.float32)          # 地：画面最底下压一道灰蓝
A[roof] *= (.80 + .28 * ss(2.6, 0, S.uv[..., 1]))[roof] * (1 - .30 * ss(9, 40, far))[roof]          # 瓦：靠屋脊深，越远越淡
tower = M('塔') | (KB[kind] == nb('塔窗')); gob = N('塔_杯'); A[tower] *= np.where(gob, ss(.56, .22, v) * .72 + .28, ss(.50, .16, v) * .9 + .12)[tower]          # 塔：下半截擦进雾里（杯子的柄要看得见，擦得少一点）
farm = (far > 30) & ~tower & ~sky & ~pool; A[farm] *= .55
mid = (far > 8) & (far <= 30) & ~leaf; A[mid] *= (1 - .22 * ss(8, 30, far))[mid]
A[M('屋里') & ~tower] *= (.92 + .08 * ss(.3, .7, v))[M('屋里') & ~tower]
wall = M('灰泥') & (far < 30); occ = np.clip(1 - blur(np.where(wall, L['天'], .16), 28) / .15, 0, 1); eave = (wall * ss(.10, .62, occ) * .5).astype(np.float32)          # 墙：檐口底下擦一道暖灰
lamp = np.clip(blur(L['灯'], 26) / .10, 0, 1) ** .8 * (M('灰泥', '石', '木', '路', '牌') & (far < 14)); lamp = lamp.astype(np.float32)          # 灯照着的地方：影子那一版擦掉，另擦一圈黄
shade_far = (~lit & N('塔_杯')).astype(np.float32) * ss(.50, .16, v)          # 远处那只杯子背光的一面，也印一道淡影
say('晕色')

# ---------- 五、花：印在布上的花不跟着褶子走 ----------
coat = M('衣'); stripe = (np.abs(((xx + .18 * yy) / 17) % 1 - .5) < .09) & (away(~coat) > 6); A[coat & stripe] = .08          # 外套：靛蓝细条
cloth = M('布'); u, w_ = (xx + yy * .5) / 58, (yy - xx * .5) / 58; dot = (np.abs((u % 1) - .5) < .055) | (np.abs((w_ % 1) - .5) < .055) ; B[cloth & dot] = nb('靛'); A[cloth & dot] = .9          # 车上的布：白底蓝点

# ---------- 六、水：一版蓝，倒影是再深一点的一块，不描细的 ----------
wob = 7 * noise(26, 51, 2, stretch=7) + 3 * noise(7, 52, stretch=5); refl = cv2.remap((S.hit & S.pool).astype(np.float32), xx + wob, yy, cv2.INTER_LINEAR) > .5; dk = cv2.remap(np.where(S.pool & S.hit & S.of('屋里', '瓦', '木', '衣', '树皮', '铁', '叶'), 1, 0).astype(np.float32), xx + wob, yy, cv2.INTER_LINEAR) > .5
k9 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)); dk = cv2.morphologyEx(dk.astype(np.uint8), cv2.MORPH_OPEN, k9) > 0; refl = cv2.morphologyEx(refl.astype(np.uint8), cv2.MORPH_OPEN, k9) > 0
B[pool] = nb('蓝'); A[pool] = (.30 + .26 * ss(.55, 1.0, v))[pool]; A[pool & refl] = (.52 + .20 * ss(.55, 1.0, v))[pool & refl]
tub = pool & (yy < 1670) & (xx < 800); A[tub] = .55          # 桶里那一汪水：平平一块蓝
if NIGHT: B[pool] = nb('夜天'); A[pool] = (.34 + .16 * ss(.55, 1.0, v))[pool]; A[pool & refl] = (.74 + .12 * ss(.55, 1.0, v))[pool & refl]; A[tub] = .70          # 夜里水比地亮：照着天
rip = pool & (np.abs(((yy + 9 * noise(60, 53, 2, stretch=9)) / 34) % 1 - .5) < .028) & (noise(160, 54, 2, stretch=9) > .62); A[rip] = .05          # 几道留白的水纹
say('版分好了')

# ---------- 七、墨线 ----------
sw = 1 + .30 * noise(150, 61, 2) + .10 * noise(13, 62); ds = np.clip((2 * cam.F / np.maximum(near_, .5) / 400) ** .55, .42, 1.12)          # 手上的轻重、远了细
E = Q.edges(); farE = near_ > 30; key = np.maximum(stroke(E['粗'], 2.9 * sw * ds), stroke(E['细'], 1.25 * sw * ds)); tileE, roadE, poolE = E['瓦'], E['路'], E['水']; say('线')
tl = stroke(tileE, 1.15 * sw * ds) * (1 - .5 * ss(9, 26, far)); rd = stroke(roadE, 1.2 * sw * ds) * ss(-.75, -.1, noise(70, 63, 2)) * (1 - .6 * ss(9, 30, far)); pl = stroke(poolE, 1.3 * sw)

fold = folds(S)
key = np.maximum.reduce([key, fold * .95, draw(face())]); key = np.where(M('字'), 1, key)
chip = ss(1.55, 1.9, noise(5, 64) + .5 * noise(40, 65)); key = key * (1 - .7 * chip)          # 版上崩掉的小口子
say('墨线')

# ---------- 八、印：一版一版叠，每版对不太准 ----------
paper = rgb('efe6d2') * (1 + .020 * noise(2.5, 31) + .022 * noise(300, 32, 3) + .012 * noise(30, 33, 2, stretch=6))[..., None]; out = paper.copy()
grain = strokes(np.dstack([np.cos(.10 * noise(500, 71, 2) + .03), np.sin(.10 * noise(500, 71, 2) + .03)]), 70, 72, 3.0); tex = 1 + .055 * noise(3, 41) + .05 * noise(70, 42, 2) - .10 * ss(1.5, 1.9, noise(2.2, 43)); big = sky | roof | M('路', '灰泥') | pool
rg = np.random.default_rng(8)
def press(cov, colour, shift=None):
    dx, dy = rg.integers(-1, 2, 2) if shift is None else shift; cov = np.roll(cv2.dilate(cov, np.ones((3, 3), np.uint8)), (dy, dx), (0, 1)); out[...] = out * (1 - np.clip(cov, 0, 1)[..., None] * (1 - rgb(colour)))
grain = blur(grain, 1.2); deep = np.isin(B, [nb(q) for q in ('夜', '靛', '墨', '褐', '红')]); dens = A * np.where(deep, 1 + (tex - 1) * .3, tex) * np.where(big, 1 + .035 * grain, 1)
for i, b in enumerate(names):
    cov = np.where(B == i + 1, dens, 0).astype(np.float32)
    if cov.max() > 0: press(cov, INK[b])
press(pink * tex, INK['粉']); press(foot * tex * (1 + .035 * grain), INK['影']); press(eave * tex * (1 - lamp), 'b7ab9c')
g2 = strokes(np.dstack([np.cos(.35 + .08 * noise(400, 73, 2)), np.sin(.35 + .08 * noise(400, 73, 2))]), 70, 74, 3.0)
g2 = blur(g2, 1.5)
if not NIGHT: press((shade * .56 * (1 - .92 * lamp) + shade_far * .30) * tex * (1 + .03 * g2), INK['影'], (1, 1)); press(lamp * .34 * tex, INK['黄'])
else:
    glow = ((1 - np.exp(-blur(L['灯'], 30) / .030)) * (S.hit & ~pool & (far < 16))).astype(np.float32)          # 灯够得着的地方：夜里那一版在这儿擦掉
    nd = np.where(lit, .60, 1.0); nd = np.where(far > 30, np.where(tower | N('林_杯沿'), np.where(lit, .62, .80) * (.5 + .5 * ss(.56, .22, v)), .86), nd); nd = nd - .07 * ground; nd = np.where(flo, .10, nd); nd = np.where(M('眼白', '瀑'), nd * .55, nd); nd = nd * (S.hit & ~pool & ~sky) * (1 - .93 * ss(.10, .85, glow))          # 背着月亮的地方这一版印满，平平一块；照着的印六成
    press(nd.astype(np.float32) * (1 + (tex - 1) * .35) * (1 + .012 * g2), INK['夜罩'], (1, 1)); press(glow ** 1.6 * (M('灰泥', '石', '木', '路', '牌', '眼白') & (far < 16)) * .50 * tex, INK['黄']); press(glow * (1 - glow) * 2.2 * (M('灰泥', '石', '木', '路', '牌') & (far < 16)) * .34 * tex, 'd9793f')          # 灯光：里头黄，外头一圈橘
press(tl * .55, '3f5263', (0, 0)); press(rd * .5, '6b5f52', (0, 0)); press(pl * .6, '1f4f80', (0, 0))
if gob.any(): press(stroke(border(np.where(gob, 1, 0)) & (near_ > 30), 1.15) * .8, '2c3d5a' if NIGHT else '5b7186', (0, 0))          # 远处那只杯子：细细勾一道蓝灰的边
k = np.clip(key, 0, 1) * (.96 + .025 * noise(4, 44)) * (1 - .25 * ss(10, 30, near_)); out = out * (1 - k[..., None]) + rgb(INK['墨']) * k[..., None]
save(out, NAME)
