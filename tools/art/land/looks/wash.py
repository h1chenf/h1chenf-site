"""淡彩，落到现有的场景上。和街那张是同一套办法、同一盒颜料：褐色墨水的钢笔线，一层层罩薄颜色，亮的地方留纸；
颜色不照着线填满，每片颜色边上积一圈深的，里头深深浅浅透着纸的颗粒；暗的地方另罩一层蓝灰，灯够得着的地方换暖黄。
和街那张不一样的只有三处，都是因为换成了游戏的镜头：线只勾前后错开的地方，瓦和石头只挑几处带；后排往里退的只剩淡颜色和铅笔印；
天是阴的（这座村子自己的光就是阴天加灯），所以“影子”改成天光斜下来照不到的地方。
用法：wash.py 村 20 [夜]          出到 LAND_WORK/村/20/画/淡彩.png（1920×1080）和 淡彩_4K.jpg；夜：天黑了的那张，名字后面加 _夜"""
from base import *
where, shot = sys.argv[1:3]; NIGHT = '夜' in sys.argv[3:]; NAME = '淡彩' + ('_夜' if NIGHT else '')
S = Scene(where, shot); Q = Parts(S); K, M, N, sky, piece, near_ = Q.K, Q.M, Q.N, Q.sky, Q.piece, Q.near; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = yy / H
back = ss(1.6, 9.0, S.deep).astype(np.float32); hit = ~sky; L = S.light; pt = (.6 * noise(4.5, 101) + .4 * noise(2.2, 102)).astype(np.float32)          # back：往里退了多少；pt：纸的颗粒
def moved(a, amp, seed, cell=95, how=cv2.INTER_NEAREST):          # 手不会正好涂到线上：整片颜色挪开几个像素
    return cv2.remap(a, xx + amp * (noise(cell, seed, 2) + .35 * noise(cell / 4, seed + 1)), yy + amp * (noise(cell, seed + 2, 2) + .35 * noise(cell / 4, seed + 3)), how, borderMode=cv2.BORDER_REPLICATE)

# ---------- 一、颜料：和街那张同一盒。每一类东西罩哪一种、罩几成 ----------
PIG = dict(远墙=('c6cfd6', .42), 石=('cfc1a6', .45), 路=('d3c5a8', .42), 路二=('c3b9ad', .52), 土=('c0a680', .50), 红=('b56f55', .72), 绿=('93a57f', .72), 褐=('8d705d', .78), 木=('cba26c', .66),
           瓦=('c2a79b', .58), 瓦二=('a8a4ad', .66), 玻=('7f90a6', .80), 铁=('54535a', .95), 夜=('474552', 1.0), 黄=('f2c75e', .95), 树=('917e6b', .80), 麻=('d9bd86', .72), 陶=('b4714d', .88),
           肉=('efc8ab', .70), 发=('413936', 1.0), 靛=('4b5b74', 1.0), 巾=('cf6347', .92), 塔=('b5c4d2', .62), 叶=('97ad6c', .80), 叶二=('6f9670', .85), 天=('a4c2dc', .80), 黑=('1d1c22', 1.30))
WASH = dict(村=dict(瓦=('瓦', 1), 木=('褐', 1), 旧木=('树', .9), 板=('木', 1), 桥板=('木', .7), 石=('石', 1), 坎=('路二', 1), 路=('路', .85), 水=('天', .5), 苔=('叶', 1), 叶=('叶', 1), 竹=('叶二', .9), 亮=('黄', 1), 屋里=('夜', 1), 土=('土', 1),
                   靛=('靛', 1), 淡靛=('玻', .7), 麻=('麻', 1), 淡麻=('麻', .6), 草=('麻', .85), 发=('发', 1), 皮=('肉', 1), 铜=('陶', .8), 铁=('铁', 1), 钢=('瓦二', .8), 革=('陶', 1), 椒=('巾', 1), 苞=('黄', .8), 黑=('黑', 1)),
            台=dict(木=('褐', 1), 暗=('夜', 1), 铁=('铁', 1), 绒=('靛', .9), 布=('靛', .6), 体=('麻', .5), 盒=('树', 1), 石=('石', 1), 外=('天', .3), 铅=('瓦二', .8), 地=('路二', .8), 银=('瓦二', .6), 铜=('黄', .8), 玻=('黄', 1), 线=('麻', 1), 黑=('黑', 1)))[where]          # 白幕、白裙子、窗不罩颜色，留纸
names = list(PIG); nb = lambda b: names.index(b) + 1; KB = np.zeros(256, np.uint8); KA = np.zeros(256, np.float32)
for i, m in enumerate(S.mat):
    if m in WASH: KB[i] = nb(WASH[m][0]); KA[i] = WASH[m][1]
G = KB[K]; A = KA[K].copy(); r = per(piece.astype(np.int64) + K.astype(np.int64) * 100003, 3, 3); G[M('路') & (r[..., 0] < .30)] = nb('路二'); G[M('瓦') & (r[..., 1] < .17)] = nb('瓦二')          # 石板、瓦：挑几块再罩一遍
m = M('叶'); G[m & (blur(np.where(m, L['日'], 0), 9) / np.maximum(blur(m.astype(np.float32), 9), 1e-3) < .32)] = nb('叶二')
small = M('皮', '发', '铁', '亮', '黑', '铜', '椒', '苞', '钢', '革', '玻', '银', '线'); G = np.where(small, G, moved(G, 3.4, 201)); A = np.where(small, A, moved(A, 3.4, 201)); say('颜色分好了')

# ---------- 二、亮和暗 ----------
lit = whole(L['日'] > .30); loose = M('叶', '苔', '竹', '草'); stage = where == '台'; can = hit & ~loose & ~M('屋里', '铁', '发', '黑', '亮', '纸', '白布', '蜡', '线', '水', '瀑', '暗', '玻', '窗', '外', '铜', '银') & ~(M('地') & stage)
shade = moved((~lit & can).astype(np.float32), 2.6, 211, how=cv2.INTER_LINEAR); shade = ss(.25, .75, blur(shade, 1.3)) * (1 - .55 * back); shade = np.maximum(shade, M('坎') * .8 + (M('石') & stage) * .90 * (1 - .15 * back)).astype(np.float32)          # 路底下的堡坎、戏台的后厅：整片都算暗的
lamp = glow(S) * hit; wipe = np.maximum(lamp, np.clip(blur(M('窗').astype(np.float32), 70) * 2.2, 0, 1) * hit) if stage else lamp; warm = (lamp * M('土', '石', '木', '板', '桥板', '路', '旧木', '坎', '纸', '白布', '皮', '麻', '淡麻', '淡靛', '白', '地', '体')).astype(np.float32)
occ = np.clip(1 - blur(np.where(hit, L['天'], .2), 16) / (.10 if where == '村' else .45), 0, 1) * M('土', '石', '木', '板', '路', '瓦', '坎', '旧木', '桥板', '白', '绒', '地', '体') * (1 - back); say('亮暗')

# ---------- 三、一层颜色怎么干在纸上 ----------
def dried(cov, seed, gran=.10, rim=.45, wet=.20, bloom=True, fine=.08):
    """cov：这一层涂在哪、多浓（0 到 1）。干了以后：边上积一圈深的，里头深浅不匀，颗粒沉在纸坑里，偶尔倒流出一朵水花。"""
    d = away(cov < .12); e = np.exp(-d / 3.6) * (cov > .12); a = cov * (1 + rim * e * (.6 + .5 * noise(40, seed, 2))) * (1 + wet * noise(240, seed + 1, 2) + fine * noise(46, seed + 2)) * (1 + gran * pt)
    if bloom: b = noise(360, seed + 3, 2) + .07 * noise(11, seed + 4); a = a * (1 - .26 * ss(.92, 1.10, b)) * (1 + .30 * ss(.07, 0, np.abs(b - .95)))
    return np.clip(a, 0, 1.25).astype(np.float32)
out_w = np.ones((H, W, 3), np.float32)          # 所有颜色层叠起来，纸还透过多少
def glaze(cov, colour): out_w[...] = out_w * np.exp(np.clip(cov, 0, 1.4)[..., None] * np.log(rgb(colour)))
edge_fade = 1 - .40 * ss(.90, 1.25, np.hypot((xx / W - .5) * 2, (yy / H - .5) * 2))          # 四个角画得松，颜色淡出去
nlit = moved(lit.astype(np.float32), 2.6, 211, how=cv2.INTER_LINEAR); depth = 1 - .50 * back; light = 1 - (.12 if NIGHT else .38) * nlit * can          # 往里退的淡；照着的地方颜色罩得薄
flick = 1 - .5 * ss(.45, .8, pt) * M('路', '瓦', '石', '坎')          # 笔扫得快的地方，纸坑里没沾上颜色
for i, b in enumerate(names):
    m = G == i + 1
    if not m.any(): continue
    cov = m * A * PIG[b][1] * depth * light * edge_fade * (flick if b in ('路', '路二', '瓦', '瓦二', '石') else 1); glaze(dried(cov.astype(np.float32), 300 + 11 * i, gran=.16 if b in ('瓦', '瓦二', '路二', '玻', '靛', '夜') else .08, bloom=b in ('瓦', '路', '夜', '木')), PIG[b][0])
say('颜色罩好了')
glaze((M('瓦') * .30 * ss(-.2, .7, noise(300, 401, 2)) * depth * edge_fade).astype(np.float32), '9fb0c2'); glaze((M('路', '石', '坎') * .22 * ss(0, .8, noise(260, 402, 2)) * depth * edge_fade).astype(np.float32), 'd9b9a6'); glaze((M('叶', '竹') * .30 * ss(0, .8, noise(120, 403, 2)) * depth).astype(np.float32), 'e6cf6a')          # 瓦和石板里再洇进一点别的颜色；叶子里洇黄

# 天：阴的，湿着刷一层蓝灰，从上往下淡出去
skyc = moved(sky.astype(np.float32), 3.0, 221, how=cv2.INTER_LINEAR)
if not NIGHT: glaze(skyc * .85 * ss(.42, .0, v) ** .9 * (1 + .22 * noise(200, 83, 2)) * (1 + .10 * pt), PIG['塔'][0])
else: glaze(skyc * (.50 + .68 * ss(.46, .0, v)) * (1 + .15 * noise(200, 83, 2)) * (1 + .12 * pt), '4f6288')

# 暗的地方：另罩一层蓝灰。灯够得着的地方不罩，换一层暖黄
if not NIGHT: glaze(dried(shade * .38 * (1 - .9 * wipe) * edge_fade, 500, gran=.18, rim=.35, wet=.09, bloom=False), '8c9bb6'); glaze(blur((occ * .20 * (1 - wipe)).astype(np.float32), 5) * (1 + .15 * pt) * edge_fade, '9896ae'); glaze(warm * .40 * (1 + .1 * pt), 'f5cf8c')
else:
    ng = (.98 - .40 * np.where(can, nlit, lit)) * (1 - .30 * back); ng = ng * (hit & ~M('亮', '黑', '玻')) * (1 - .93 * ss(.10, .85, wipe)) * (.78 + .22 * edge_fade)          # 天黑了：再罩一层蓝灰，照得到的地方薄，灯够得着的地方不罩
    glaze(dried(ng.astype(np.float32), 520, gran=.08, rim=.18, wet=.028, bloom=False, fine=.03), '667a9c'); glaze(blur((occ * .16 * (1 - wipe)).astype(np.float32), 5) * (1 + .15 * pt) * edge_fade, '8f8ea8'); glaze(lamp ** 1.5 * .55 * (1 + .1 * pt) * (warm > 0), 'f5cf8c'); glaze(lamp * (1 - lamp) * 2.2 * .26 * (warm > 0), 'e6a060')
foot = (ss(.74, 1.0, v) * .20 * M('路', '坎', '石', '木') * edge_fade).astype(np.float32); glaze(foot * (1 + .2 * pt), '8c9bb6'); out_w = blur(out_w, .9); say('暗和灯')

# ---------- 四、钢笔线 ----------
E = Q.edges(); sw = 1 + .28 * noise(120, 61, 2) + .12 * noise(12, 62); ds = np.clip((S.ppm / 400) ** .5, .5, 1.1); near = front(S); fade = blur((1 - ss(2.2, 7.5, near)).astype(np.float32), 3)
press = np.clip(.74 + .36 * noise(100, 63, 2) + .26 * shade - .12 * lit * can, .15, 1) * ss(-1.25, -.75, noise(55, 64, 2))          # 下手轻重；亮处线淡，有的地方断开
pen = np.maximum(stroke(E['粗'], 1.32 * sw * ds), stroke(E['细'], .98 * sw * ds) * .88) * press * fade; patch = lambda seed, lo=.15: ss(lo, lo + .35, noise(230, seed, 2))          # patch：只挑几处勾
pen = np.maximum.reduce([pen, stroke(E['瓦'], .85 * sw * ds) * patch(65, .2) * .7 * press * fade, stroke(E['路'], .9 * sw * ds) * patch(66, .0) * .6 * press, stroke(E['坎'], .85 * sw * ds) * patch(67, .3) * .5 * press * fade])

# 直的边一笔拉过去，收不住就出头
lsd = cv2.createLineSegmentDetector(); Ls = []; rg = np.random.default_rng(4); drawn = cv2.dilate((E['粗'] | E['细']).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
for seed in (21, 22):
    for x0, y0, x1, y1 in lsd.detect((per(np.where(sky, 0, S.id + 1), seed) * 255).astype(np.uint8))[0].reshape(-1, 4):
        n = np.hypot(x1 - x0, y1 - y0); a, b = int(np.clip((y0 + y1) / 2, 0, H - 1)), int(np.clip((x0 + x1) / 2, 0, W - 1))
        if n < 60 or not drawn[a, b] or loose[a, b] or near[a, b] > 4 or rg.random() < .25: continue
        d = np.array([x1 - x0, y1 - y0]) / n; o = np.minimum(rg.uniform(.1, 1, 2) * .12 * n, 26) * (rg.random(2) < .55); w = .85 * float(ds) * (.75 + .5 * float(shade[a, b])) * rg.uniform(.8, 1.15); k = np.linspace(0, 1, 5)
        Ls.append((np.array([x0, y0]) + d * (-o[0] + k * (n + o.sum()))[:, None] + np.array([-d[1], d[0]]) * (np.sin(k * np.pi) * rg.normal(0, 1.0) + rg.normal(0, .45, 5))[:, None], w * np.array([.45, 1, 1.05, .9, .3])))
say('直线', len(Ls)); pen = np.maximum(pen, draw(Ls) * (.55 + .35 * noise(140, 68, 2)).clip(.2, 1))
pen = moved(pen.astype(np.float32), .9, 231, cell=34, how=cv2.INTER_LINEAR); ink = pen * ~cv2.erode(M('黑').astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)          # 全黑的人身上不落线：线比他浅，落上去反倒透出来
farE = border(K) & (near > 4.5) & ~cv2.dilate(loose.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); pencil = stroke(tidy(farE, 60), .8) * (.30 + .25 * noise(60, 69, 2)).clip(0, 1); say('线')          # 后排：铅笔轻轻带一下

# ---------- 五、落到纸上 ----------
paper = rgb('f4efe4') * (1 + .014 * pt + .020 * noise(420, 32, 3))[..., None]; out = paper * out_w
out = out * (1 - (pencil * .8)[..., None]) + rgb('424b5c' if NIGHT else '77808c') * (pencil * .8)[..., None]; k = np.clip(ink * (1.15 if NIGHT else 1), 0, 1) * (.90 + .06 * noise(5, 44)); out = out * (1 - k[..., None]) + rgb('2b2731' if NIGHT else '4c392d') * k[..., None]          # 天黑了换深一点的墨水，褐线压在蓝灰上看不清
save(out, NAME)
