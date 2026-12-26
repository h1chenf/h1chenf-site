"""淡彩：钢笔线加水彩。先用褐色墨水勾形，再一层层罩薄颜色；亮的地方不画，留着纸。
颜色不照着线填满：有的地方出去一点，有的地方留一条白；每一片颜色的边上积一圈深的，里头深深浅浅，还透着纸的颗粒。
影子是另罩的一层蓝灰。线不排满：瓦和石板只挑几处勾，暗的地方靠颜色压，不靠线。远处只剩淡淡一层颜色和铅笔印。
夜里（街的文件夹里要有 光_月 和 月.json）：颜色照旧罩，上面再罩一层蓝灰，月亮照着的地方薄、背着的厚；灯够得着的地方不罩，换暖黄；月亮和梅花是留出来的纸。
用法：wash.py [样=街] [夜]          样：存出来的图叫 淡彩_样；夜：画月夜那张，名字后面再加 _夜"""
from common import *
from parts import *
TAG = dict(a.split('=') for a in sys.argv[1:] if '=' in a).get('样', ''); NIGHT = '夜' in sys.argv[1:]; NAME = '淡彩' + ('_' + TAG if TAG else '') + ('_夜' if NIGHT else '')
S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); far = S.far; v = yy / H
Q = Parts(S); C, kind, piece, M, N, sky, pool, leaf, near_ = Q.C, Q.kind, Q.piece, Q.M, Q.N, Q.sky, Q.pool, Q.leaf, Q.near; say('块')
L = {k: q.mean(-1) for k, q in S.light.items()}; pt = (.6 * noise(4.5, 101) + .4 * noise(2.2, 102)).astype(np.float32)          # pt：纸的颗粒
def moved(a, amp, seed, cell=95, how=cv2.INTER_NEAREST):          # 手不会正好涂到线上：整片颜色挪开几个像素
    return cv2.remap(a, xx + amp * (noise(cell, seed, 2) + .35 * noise(cell / 4, seed + 1)), yy + amp * (noise(cell, seed + 2, 2) + .35 * noise(cell / 4, seed + 3)), how, borderMode=cv2.BORDER_REPLICATE)

# ---------- 一、每样东西罩什么颜色 ----------
PIG = dict(远墙=('c6cfd6', .42), 石=('cfc1a6', .45), 路=('d3c5a8', .42), 路二=('c3b9ad', .52), 土=('c0a680', .50), 红=('b56f55', .72), 绿=('93a57f', .72), 褐=('8d705d', .78), 木=('cba26c', .66),
           瓦=('c2a79b', .58), 瓦二=('a8a4ad', .66), 玻=('7f90a6', .80), 铁=('54535a', .95), 夜=('474552', 1.0), 黄=('f2c75e', .95), 字=('3a2e28', 1.0), 树=('917e6b', .80), 麻=('d9bd86', .72), 陶=('b4714d', .88),
           肉=('efc8ab', .70), 发=('413936', 1.0), 靛=('4b5b74', 1.0), 裤=('82776d', .88), 巾=('cf6347', .92), 塔=('b5c4d2', .62), 塔窗=('97adc4', .75), 叶=('97ad6c', .80), 叶二=('6f9670', .85), 天=('a4c2dc', .80),
           花=('eba39d', .78), 黑=('1d1c22', 1.30))
def group(n):
    m, t = (n.split('_', 1) + [''])[:2]
    if m == '灰泥': return '远墙' if t == '远' else ''
    if m == '木': return '绿' if '板窗' in t else '红' if any(k in t for k in ('窗', '门框', '梁', '牌框')) else '褐' if any(k in t for k in ('枋', '柱', '檐', '椽', '博风')) else '木'
    if m == '屋里': return '塔窗' if '塔' in t else '夜'
    return dict(石='石', 路='路', 土='土', 瓦='瓦', 玻璃='玻', 铁='铁', 亮='黄', 字='字', 树皮='树', 麻='麻', 陶='陶', 皮='肉', 发='发', 衣='靛', 裤='裤', 靴='发', 巾='巾', 塔='塔',
                眼圈='靛', 眼珠='陶', 眼仁='发', 铜='绿', 林='叶二', 黑='黑').get(m, '')          # 眼白、瀑布不罩颜色，留纸
names = list(PIG); nb = lambda b: names.index(b) + 1; KB = np.zeros(256, np.uint8)
for i, n in enumerate(S.names): g = '黄' if n == '铁_扣子' else '瓦二' if n == '铁_水管' else group(n); KB[i] = nb(g) if g else 0
KB[LEAF] = nb('叶'); KB[SKY] = nb('天'); kind2 = np.where(S.pool, np.where(S.hit, S.kind, SKY), kind); kind2 = np.where(pool & ~S.pool, SKY, kind2); G = KB[kind2]          # 水里看见的，是倒过来的那一份
r = per(piece + kind.astype(np.int64) * 100003, 3, 3); G[M('路') & (r[..., 0] < .30)] = nb('路二'); G[M('瓦') & (r[..., 1] < .17)] = nb('瓦二')          # 石板、瓦：挑几块再罩一遍
rawleaf = S.of('叶') & ~S.pool; lid = np.where(rawleaf, S.id, 0); sun = L['日']; clump = blur(np.where(rawleaf, sun, 0).astype(np.float32), 9) / np.maximum(blur(rawleaf.astype(np.float32), 9), 1e-3); G[leaf & ((clump < .13) | (per(lid, 7) < .10))] = nb('叶二')
flo = leaf & (S.of('花', '蕊') | ~rawleaf.any()); G[flo] = nb('花')          # 梅花：一朵一点粉
small = M('皮', '发', '铁', '亮', '字', '巾', '黑', '眼白', '眼圈', '眼珠', '眼仁', '铜') | N('扣子'); G = np.where(small, G, moved(G, 3.4, 201)); say('颜色分好了')

# ---------- 二、亮和暗 ----------
lit = Q.sun(key='月' if NIGHT else '日', least=.11 if NIGHT else .115, speck=7000 if NIGHT else 900); can = S.hit & ~leaf & ~pool & ~sky & ~M('屋里', '发', '靴', '字', '亮', '塔', '黑') & (far < 30); shade = moved(((~lit) & can).astype(np.float32), 2.6, 211, how=cv2.INTER_LINEAR); shade = ss(.25, .75, blur(shade, 1.3))
lamp = (np.clip(blur(L['灯'], 30) / .10, 0, 1) ** .8 * (M('灰泥', '石', '木', '路', '牌', '衣', '皮', '巾', '裤') & (far < 14))).astype(np.float32)
occ = np.clip(1 - blur(np.where(S.hit, L['天'], .2), 16) / .135, 0, 1) * (M('灰泥', '石', '木', '路', '土', '瓦') & (far < 30)); say('亮暗')

# ---------- 三、一层颜色怎么干在纸上 ----------
def dried(cov, seed, gran=.10, rim=.45, wet=.20, bloom=True, fine=.08):
    """cov：这一层涂在哪、多浓（0 到 1）。干了以后：边上积一圈深的，里头深浅不匀，颗粒沉在纸坑里，偶尔倒流出一朵水花。"""
    d = away(cov < .12); e = np.exp(-d / 3.6) * (cov > .12); a = cov * (1 + rim * e * (.6 + .5 * noise(40, seed, 2))) * (1 + wet * noise(240, seed + 1, 2) + fine * noise(46, seed + 2)) * (1 + gran * pt)
    if bloom: b = noise(360, seed + 3, 2) + .07 * noise(11, seed + 4); a = a * (1 - .26 * ss(.92, 1.10, b)) * (1 + .30 * ss(.07, 0, np.abs(b - .95)))
    return np.clip(a, 0, 1.25).astype(np.float32)
out_w = np.ones((H, W, 3), np.float32)          # 所有颜色层叠起来，纸还透过多少
def glaze(cov, colour): out_w[...] = out_w * np.exp(np.clip(cov, 0, 1.4)[..., None] * np.log(rgb(colour)))
edge_fade = 1 - .40 * ss(.90, 1.25, np.hypot((xx / W - .5) * 2, (yy / H - .5) * 2))          # 四个角画得松，颜色淡出去
nlit = moved(lit.astype(np.float32), 2.6, 211, how=cv2.INTER_LINEAR); depth = np.where(far > 30, .62, 1 - .30 * ss(8, 30, far)) * np.where(pool, .62, 1); light = 1 - (.12 if NIGHT else .38) * nlit * can          # 远的淡；太阳照着的地方颜色罩得薄
flick = 1 - .5 * ss(.45, .8, pt) * M('路', '瓦', '石')          # 笔扫得快的地方，纸坑里没沾上颜色
for i, b in enumerate(names):
    m = G == i + 1
    if b == '天' or not m.any(): continue
    cov = m * PIG[b][1] * depth * light * edge_fade * (flick if b in ('路', '路二', '瓦', '瓦二', '石') else 1); glaze(dried(cov.astype(np.float32), 300 + 11 * i, gran=.16 if b in ('瓦', '瓦二', '路二', '玻', '靛', '夜') else .08, bloom=b in ('瓦', '路', '夜', '木')), PIG[b][0])
say('颜色罩好了')

# 瓦和石板里再洇进一点别的颜色；叶子里洇黄
glaze((M('瓦') * .30 * ss(-.2, .7, noise(300, 401, 2)) * depth * edge_fade).astype(np.float32), '9fb0c2'); glaze((M('路', '石') * .22 * ss(0, .8, noise(260, 402, 2)) * depth * edge_fade).astype(np.float32), 'd9b9a6'); glaze(((leaf & ~flo) * .30 * ss(0, .8, noise(120, 403, 2))).astype(np.float32), 'e6cf6a')

# 天：湿着画的，云是留出来的纸，边是软的
cl = noise(150, 81, 3, stretch=3.0) + .3 * noise(40, 82, 2, stretch=2); cloud = ss(.05, .55, cl - 1.6 * np.abs(v - .13) / .10); skyc = moved((G == nb('天')).astype(np.float32), 3.0, 221, how=cv2.INTER_LINEAR)
if not NIGHT: glaze(skyc * np.where(pool, .42, .80 * ss(.40, .0, v) ** .9 * (1 - .92 * cloud)) * (1 + .15 * noise(200, 83, 2)) * (1 + .10 * pt), PIG['天'][0]); glaze(skyc * ~pool * .30 * ss(.20, .40, v), 'f3d9b4')
else:          # 夜里的天：一层靛灰从上往下淡，云那儿薄一点；月亮和它周围一圈水气不画，留着纸
    mx, my, mr = moon_at(); dm = np.hypot(xx - mx, yy - my); halo = np.exp(-(np.maximum(dm - mr, 0) / (mr * 3.2)) ** 2); NSKY = '4f6288'
    glaze(skyc * np.where(pool, .62, (.50 + .68 * ss(.46, .0, v)) * (1 - .45 * cloud) * (1 - .66 * halo)) * (1 + .15 * noise(200, 83, 2)) * (1 + .12 * pt) * ss(mr - 1.5, mr + 1.5, np.where(pool, 1e4, dm)), NSKY); glaze(skyc * ~pool * .22 * ss(.20, .42, v), 'ecc9ae')
tw = M('塔') | (KB[kind] == nb('塔窗')); gob = N('塔_杯'); out_w[tw] = out_w[tw] ** np.where(gob, ss(.58, .24, v) * .68 + .32, ss(.52, .22, v) * .85 + .15)[tw][:, None]          # 塔脚化在水气里（杯子的柄要看得见，化得少一点）

# 影子：另罩一层蓝灰。灯照着的地方不罩，换一层暖黄
shade_far = blur((~lit & N('塔_杯')).astype(np.float32), 2.5) * ss(.50, .16, v)          # 远处那只杯子背光的一面
if not NIGHT: glaze(dried((shade * .38 * (1 - .9 * lamp) + shade_far * .36) * edge_fade, 500, gran=.18, rim=.35, wet=.09, bloom=False), '8c9bb6'); glaze(blur((occ * .20 * (1 - lamp)).astype(np.float32), 5) * (1 + .15 * pt) * edge_fade, '9896ae'); glaze(lamp * .40 * (1 + .1 * pt), 'f5cf8c')
else:
    glow = ((1 - np.exp(-blur(L['灯'], 34) / .030)) * (S.hit & ~pool & (far < 16))).astype(np.float32)          # 灯够得着的地方不罩夜色
    ng = np.where(far > 30, np.where(tw | N('林_杯沿'), (.56 - .09 * lit) * (.45 + .55 * ss(.58, .24, v)), .80), .98 - .44 * np.where(can, nlit, lit)) - .06 * M('路', '土'); ng = np.where(flo, .10, ng); ng = np.where(M('眼白', '瀑'), ng * .6, ng) * (S.hit & ~pool & ~sky) * (1 - .93 * ss(.10, .85, glow)) * (.78 + .22 * edge_fade)
    glaze(dried(ng.astype(np.float32), 520, gran=.08, rim=.18, wet=.028, bloom=False, fine=.03), '667a9c'); glaze(blur((occ * .16 * (1 - glow)).astype(np.float32), 5) * (1 + .15 * pt) * edge_fade, '8f8ea8'); glaze(glow ** 1.5 * .55 * (1 + .1 * pt) * ~M('黑'), 'f5cf8c'); glaze(glow * (1 - glow) * 2.2 * .26 * ~M('黑'), 'e6a060')
foot = (ss(.74, 1.0, v) * .20 * M('路', '土', '石') * edge_fade).astype(np.float32); glaze(foot * (1 + .2 * pt), '8c9bb6'); say('影子')

# 水：倒影上下拖开，再罩一层天色，留几道白
wsh = cv2.blur(out_w, (5, 41)); pm = blur(pool.astype(np.float32), 1.5)[..., None]; out_w = out_w * (1 - pm) + wsh * pm; glaze(pool * (.30 if NIGHT else .34) * (1 + .2 * noise(120, 601, 2)) * (1 + .12 * pt), NSKY if NIGHT else PIG['天'][0])
tub = pool & (yy < 1670) & (xx < 800); glaze(tub * .45 * (1 + .12 * pt), NSKY if NIGHT else PIG['天'][0])          # 桶里那一汪水再罩一遍
st = cv2.dilate((S.of('蕊') & ~S.pool).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32); glaze(blur(st, 1.0) * .9, 'cf5a48')          # 花心点一点深红
rip = pool & (np.abs(((yy + 8 * noise(70, 602, 2, stretch=9)) / 38) % 1 - .5) < .03) & (noise(150, 603, 2, stretch=9) > .5); out_w[rip] = out_w[rip] ** (.55 if NIGHT else .25)
out_w = blur(out_w, .9); say('水')

# ---------- 四、钢笔线 ----------
E = Q.edges(); sw = 1 + .28 * noise(120, 61, 2) + .12 * noise(12, 62); ds = np.clip((2 * cam.F / np.maximum(near_, .5) / 400) ** .5, .5, 1.1)
press = np.clip(.74 + .36 * noise(100, 63, 2) + .26 * shade - .12 * lit * can, .15, 1) * ss(-1.25, -.75, noise(55, 64, 2))          # 下手轻重；亮处线淡，有的地方断开
pen = np.maximum(stroke(E['粗'], 1.32 * sw * ds), stroke(E['细'], .98 * sw * ds) * .88) * press
patch = lambda seed, lo=.15: ss(lo, lo + .35, noise(230, seed, 2))          # 只挑几处勾
pen = np.maximum.reduce([pen, stroke(E['瓦'], .85 * sw * ds) * patch(65) * .75 * (1 - .8 * ss(8, 24, far)) * press, stroke(E['路'], .9 * sw * ds) * patch(66, .0) * .7 * (1 - .7 * ss(8, 26, far)) * press, stroke(E['水'], .9 * sw) * .5 * press])
lf = border(np.where(rawleaf, lid, 0)) & rawleaf; pen = np.maximum(pen, stroke(lf, .75 * sw * ds) * patch(67, .35) * .6)          # 叶子：只在几丛里勾几片

# 直的边一笔拉过去，收不住就出头
lsd = cv2.createLineSegmentDetector(); Ls = []; rg = np.random.default_rng(4); I = relabel(np.where(leaf, 0, C))[0]
for seed in (21, 22):
    for x0, y0, x1, y1 in lsd.detect((per(I, seed) * 255).astype(np.uint8))[0].reshape(-1, 4):
        n = np.hypot(x1 - x0, y1 - y0); a, b = int(np.clip((y0 + y1) / 2, 0, H - 1)), int(np.clip((x0 + x1) / 2, 0, W - 1))
        if n < 60 or leaf[a, b] or pool[a, b] or near_[a, b] > 30 or rg.random() < .25: continue
        d = np.array([x1 - x0, y1 - y0]) / n; o = np.minimum(rg.uniform(.1, 1, 2) * .12 * n, 26) * (rg.random(2) < .55); w = .85 * float(ds[a, b]) * (.75 + .5 * float(shade[a, b])) * rg.uniform(.8, 1.15); k = np.linspace(0, 1, 5)
        Ls.append((np.array([x0, y0]) + d * (-o[0] + k * (n + o.sum()))[:, None] + np.array([-d[1], d[0]]) * (np.sin(k * np.pi) * rg.normal(0, 1.0) + rg.normal(0, .45, 5))[:, None], w * np.array([.45, 1, 1.05, .9, .3])))
say('直线', len(Ls)); pen = np.maximum(pen, draw(Ls) * (.55 + .35 * noise(140, 68, 2)).clip(.2, 1))
pen = np.maximum.reduce([pen, ss(.5, .85, folds(S)) * .75, draw(face()) * .95]); pen = moved(pen.astype(np.float32), .9, 231, cell=34, how=cv2.INTER_LINEAR) * (1 - .40 * ss(9, 30, near_))
ink = np.where(M('字'), 1, pen) * ~cv2.erode(M('黑').astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)          # 全黑的人身上不落线：线比他浅，落上去反倒透出来
pencil = stroke(border(kind) & (near_ > 30) & ~cv2.dilate(leaf.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), .8) * (.30 + .25 * noise(60, 69, 2)).clip(0, 1)          # 远处：铅笔轻轻带一下
pencil = np.clip(pencil * np.where(cv2.dilate(gob.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0, 2.0, 1), 0, 1)          # 杯子是这条街认路的东西，铅笔下得重一点
say('线')

# ---------- 五、落到纸上 ----------
paper = rgb('f4efe4') * (1 + .014 * pt + .020 * noise(420, 32, 3))[..., None]; out = paper * out_w
out = out * (1 - (pencil * .8)[..., None]) + rgb('424b5c' if NIGHT else '77808c') * (pencil * .8)[..., None]; k = np.clip(ink * (1.15 if NIGHT else 1), 0, 1) * (.90 + .06 * noise(5, 44)); out = out * (1 - k[..., None]) + rgb('2b2731' if NIGHT else '4c392d') * k[..., None]          # 夜里换深一点的墨水，褐线压在蓝灰上看不清
save(out, NAME)
