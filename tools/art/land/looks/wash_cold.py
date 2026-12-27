"""淡彩，照塔外的情绪重调（12-27 用户定的：冷、静、孤独，世界像睡着了，悲伤是收着的；远处压着人的是烛塔）。
还是淡彩的办法：钢笔线，一层层罩薄颜色，亮的地方留纸；颜色边上积一圈深的，里头深深浅浅透着纸的颗粒。
改的是罩什么、罩几层：
  颜料每样都往蓝灰里兑过；整张先湿着铺一层蓝灰，只有还点着的灯和塔留纸；暗的地方再罩两层（蓝灰一层，靛一层）；
  往里退的东西趁湿画，边是化开的，后排只剩一个淡影；暖的只留给还点着的那几盏灯，灯跟前一圈是洇出去的；
  天上添了塔、远山和一层云；雨是铺底色时顺着往下拖出来的水痕，外加几道拿湿笔提掉颜色的细线；湿地面上的倒影是少罩颜色留出来的。
用法：wash_cold.py 村 20 [没塔]          先跑 layers.py、lamps.py。出到 LAND_WORK/村/20/画/淡彩_冷.png（1920×1080）和 淡彩_冷_4K.jpg"""
from base import *
import mood
where, shot = sys.argv[1:3]; TOWER = '没塔' not in sys.argv[3:]; NAME = '淡彩_冷' + ('' if TOWER else '_没塔')
S = Scene(where, shot); Q = Parts(S); K, M, N, sky, piece = Q.K, Q.M, Q.N, Q.sky, Q.piece; yy, xx = mood.yy_, mood.xx_; v = yy / H; hit = ~sky
fog = mood.fog(S); L = S.light; LP = mood.lamps(S, Q); glow, lit, core, pane = LP['glow'], LP['lit'], LP['core'], LP['pane']; F = mood.far(); pt = (.6 * noise(4.5, 101) + .4 * noise(2.2, 102)).astype(np.float32)          # pt：纸的颗粒
def moved(a, amp, seed, cell=95, how=cv2.INTER_NEAREST):          # 手不会正好涂到线上：整片颜色挪开几个像素
    return cv2.remap(a, xx + amp * (noise(cell, seed, 2) + .35 * noise(cell / 4, seed + 1)), yy + amp * (noise(cell, seed + 2, 2) + .35 * noise(cell / 4, seed + 3)), how, borderMode=cv2.BORDER_REPLICATE)

# ---------- 一、颜料：每样都往蓝灰里兑过。每一类东西罩哪一种、罩几成 ----------
PIG = dict(石=('b7bbb3', .50), 路=('b3b8b5', .50), 路二=('9da5aa', .60), 土=('aeaaa0', .55), 褐=('7b736d', .85), 木=('8f867b', .75), 瓦=('8793a2', .85), 瓦二=('717e8d', .90), 铁=('54535a', .95), 夜=('3a3e4b', 1.0),
           树=('827a73', .80), 麻=('a69e8c', .70), 陶=('86705f', .80), 肉=('b3a79d', .60), 发=('413936', 1.0), 靛=('44536c', 1.0), 巾=('86605a', .80), 叶=('75867b', .80), 叶二=('5c7168', .85), 水=('9fb3c6', .60), 黑=('1d1c22', 1.30))
WASH = dict(瓦=('瓦', 1), 木=('褐', 1), 旧木=('树', .9), 板=('木', 1), 桥板=('木', .7), 石=('石', 1), 坎=('路二', 1), 路=('路', .85), 水=('水', .5), 苔=('叶', 1), 叶=('叶', 1), 竹=('叶二', .9), 屋里=('夜', 1), 土=('土', 1),
            靛=('靛', 1), 淡靛=('瓦二', .7), 麻=('麻', 1), 淡麻=('麻', .6), 草=('麻', .85), 发=('发', 1), 皮=('肉', 1), 铜=('陶', .8), 铁=('铁', 1), 钢=('瓦二', .8), 革=('陶', 1), 椒=('巾', 1), 苞=('麻', .8), 黑=('黑', 1))          # 纸灯笼、白布、蜡不单罩颜色
names = list(PIG); nb = lambda b: names.index(b) + 1; KB = np.zeros(256, np.uint8); KA = np.zeros(256, np.float32)
for i, m in enumerate(S.mat):
    if m in WASH: KB[i] = nb(WASH[m][0]); KA[i] = WASH[m][1]
C = KB[K]; A = KA[K].copy(); r = per(piece.astype(np.int64) + K.astype(np.int64) * 100003, 3, 3); C[M('路') & (r[..., 0] < .30)] = nb('路二'); C[M('瓦') & (r[..., 1] < .17)] = nb('瓦二')          # 石板、瓦：挑几块再罩一遍
off = M('亮') & (lit < .05); C[off & pane] = nb('夜'); A[off & pane] = 1; A[lit > .05] = 0          # 灭了的花窗是黑的；灭了的灯笼只有底色
small = M('皮', '发', '铁', '亮', '黑', '铜', '椒', '苞', '钢', '革', '线'); C = np.where(small, C, moved(C, 3.4, 201)); A = np.where(small, A, moved(A, 3.4, 201)); say('颜色分好了')

# ---------- 二、亮和暗 ----------
loose = M('叶', '苔', '竹', '草'); pale = M('纸', '白布', '蜡', '瀑') | (off & ~pane); G = mood.ground(S, Q); open_ = L['天']; top = blur(moved(whole(open_ > .20).astype(np.float32), 2.6, 211, how=cv2.INTER_LINEAR), 9.0)          # top：头顶上看得见天的地方，湿的顶面泛一点天光
# under：头顶上被挡住的地方。阴天的暗处是软的；瓦和树叶上暗得浅一点，屋顶整片是一个调子
wipe = ss(.10, .85, glow); under = ((1 - top) * (hit & ~pale & ~G) * np.where(M('瓦') | loose, .55, 1)).astype(np.float32); warm = hit & ~M('黑', '发', '铁', '屋里') & (lit < .05); inner = ss(1.5, 9, away(lit < .05))
occ = np.clip(1 - blur(np.where(hit, open_, .2), 16) / .10, 0, 1) * M('土', '石', '木', '板', '路', '瓦', '坎', '旧木', '桥板') * (1 - fog); hero = M('黑'); say('亮暗')

# ---------- 三、一层颜色怎么干在纸上 ----------
def dried(cov, seed, gran=.10, rim=.45, wet=.20, bloom=True, fine=.08):
    """cov：这一层涂在哪、多浓（0 到 1）。干了以后：边上积一圈深的，里头深浅不匀，颗粒沉在纸坑里，偶尔倒流出一朵水花。"""
    d = away(cov < .12); e = np.exp(-d / 3.6) * (cov > .12); a = cov * (1 + rim * e * (.6 + .5 * noise(40, seed, 2))) * (1 + wet * noise(240, seed + 1, 2) + fine * noise(46, seed + 2)) * (1 + gran * pt)
    if bloom: b = noise(360, seed + 3, 2) + .07 * noise(11, seed + 4); a = a * (1 - .26 * ss(.92, 1.10, b)) * (1 + .30 * ss(.07, 0, np.abs(b - .95)))
    return np.clip(a, 0, 1.25).astype(np.float32)
def glaze(w, cov, colour): w[...] = w * np.exp(np.clip(cov, 0, 1.4)[..., None] * np.log(rgb(colour)))
down = np.dstack([.04 + .03 * noise(600, 141, 2), np.ones((H, W), np.float32)]); down /= np.linalg.norm(down, axis=-1, keepdims=True); veil = blur(strokes(down, 150, 142, 3.0), 1.6)          # 雨：颜色湿着的时候顺着往下拖出来的水痕
rainl = blur(mood.rain(n=64, seed=12), 1.3) * (1 - .8 * ss(.2, .7, fog)); lip = blur(cv2.dilate(mood.lip(S, G).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), 1.4).clip(0, 1)          # 另外几道：拿湿笔提掉颜色的细线
palec, deepc = mood.sky_stack(F, v, TOWER, soft=True); skyc = moved(sky.astype(np.float32), 3.0, 221, how=cv2.INTER_LINEAR)

w0 = np.ones((H, W, 3), np.float32)          # 所有颜色层叠起来，纸还透过多少
keep = np.clip(1 - np.maximum(blur(lit, 2.5), core * (glow > .5)), 0, 1) * np.where(sky, 1 - .58 * palec, 1)          # 留纸：亮着的灯；塔照着的一侧
glaze(w0, blur(keep.astype(np.float32), 1.5) * (1 - .8 * wipe) * .62 * (1 + .16 * noise(420, 81, 2) + .05 * veil + .06 * pt), '98a3ae'); say('底色')          # 底色：整张湿着铺一层蓝灰
light = 1 - .22 * top * (hit & ~G); flick = 1 - .3 * ss(.45, .8, pt) * M('路', '瓦', '石', '坎')          # 泛天光的顶面颜色罩得薄；笔扫得快的地方，纸坑里没沾上颜色
for i, b in enumerate(names):
    m = C == i + 1
    if not m.any(): continue
    cov = (m * A * PIG[b][1] * (1 - .78 * fog) * light * (flick if b in ('路', '路二', '瓦', '瓦二', '石') else 1)).astype(np.float32); cov = np.where(fog > .6, blur(cov, 3.0), cov)          # 往里退的趁湿画，边化开
    glaze(w0, dried(cov, 300 + 11 * i, gran=.10 if b in ('瓦', '瓦二', '路二', '靛', '夜') else .05, rim=.32, fine=.05, bloom=b in ('瓦', '路', '夜', '木')), PIG[b][0])
glaze(w0, (M('瓦') * .22 * ss(-.2, .7, noise(300, 401, 2)) * (1 - fog)).astype(np.float32), '8c9db4'); glaze(w0, (M('路', '石', '坎') * .16 * ss(0, .8, noise(260, 402, 2)) * (1 - fog)).astype(np.float32), 'a9a39a'); glaze(w0, (M('叶', '竹', '苔') * .12 * ss(0, .8, noise(120, 403, 2)) * (1 - fog)).astype(np.float32), '8f9a6c')          # 瓦和石板里再洇进一点别的颜色
glaze(w0, np.maximum(blur(skyc * deepc, 2.2), sky * deepc * .9) * (1 + .14 * noise(200, 83, 2) + .07 * veil + .10 * pt), '596679')          # 天：顶上深，往下淡；塔和云是留出来的
glaze(w0, blur((hit * ss(.30, .72, fog)).astype(np.float32), 4) * .30 * (1 + .08 * veil + .08 * pt), '818d9c'); say('颜色罩好了')          # 后排：再薄薄罩一层，成一个淡影


def finish(wetc=None):
    w = w0.copy()
    a1 = hit * (1 - fog) ** 1.3 * np.where(M('白布'), .74, np.where(pale, .62, np.where(G, .40, np.where(M('瓦'), .84, .70)))) * (1 - lit) * (1 - .93 * wipe) * (1 - .45 * rainl) * (1 - lip * .8); a2 = (1 - fog) ** 1.6 * (1 - lit) * np.maximum(under * .62, M('坎') * (.46 + .40 * ss(.72, 1.0, v))); a2 = np.maximum(a2, hit * ss(.84, 1.03, v) * .5 * (1 - fog)) * (1 - .96 * wipe) * (1 - .45 * rainl) * (1 - lip)
    if wetc is not None: a1 = a1 * (1 - wetc['亮'] * .75) * (1 - wetc['黄'] * .8); a2 = np.maximum(a2, wetc['暗'] * .32) * (1 - wetc['黄'])
    glaze(w, dried(a1.astype(np.float32), 520, gran=.06, rim=.20, wet=.05, bloom=False, fine=.03), '6f7a8a'); glaze(w, dried(a2.astype(np.float32), 540, gran=.09, rim=.22, wet=.07, bloom=False, fine=.03), '4a5363')          # 暗的地方：蓝灰一层，靛一层；灯够得着的地方不罩
    glaze(w, blur((occ * .16 * (1 - wipe)).astype(np.float32), 5) * (1 + .15 * pt), '8f8ea8')
    glaze(w, np.maximum(glow ** 1.5 * warm * .46, lit * (.95 - .5 * inner)) * (1 + .1 * pt), 'f3c88c'); glaze(w, np.maximum(glow * (1 - glow) * 2.2 * .26 * warm, lit * pane * .35), 'e6a060')          # 灯：跟前留纸，外头洇一圈暖黄，再外头一圈橙
    if wetc is not None: glaze(w, wetc['黄'] * .55, 'f5cf8c'); glaze(w, wetc['黄'] * (1 - wetc['黄']) * 1.0, 'e6a060'); glaze(w, wetc['人'] * .9, '4a5363')
    return blur(w, .9)


# 先罩一遍不带倒影的，看地面最靠里那条边上方是亮是暗，再把倒影留出来重罩
paper = rgb('f4efe4') * (1 + .014 * pt + .020 * noise(420, 32, 3))[..., None]; first = paper * finish(); lum = (first @ np.float32([.2126, .7152, .0722])).clip(0, 1) ** (1 / 2.2); mir, dist, me = mood.wet(S, G, lum, hero); ymir, _, _ = mood.wet(S, G, np.maximum(lit, core)); say('倒影')
gaps = .55 + .45 * ss(-.75, .05, noise(34, 77, 2, stretch=9)); reach = np.exp(-dist / 620); band = cv2.blur(mir, (9, 71))          # 倒影是湿着画的：竖着拖开，横着断几处，边是软的
soft = lambda a: blur(a.astype(np.float32), 3.0)
wetc = dict(亮=soft(ss(.38, .52, band) * reach * gaps * G), 暗=soft(ss(.30, .18, band) * reach * gaps * G * .6), 黄=soft(ss(.10, .5, blur(mood.smear(ymir), 4)) * np.exp(-dist / 130) * gaps * G * .55), 人=soft(me * ss(380, 40, dist) * (.5 + .5 * gaps)))
out_w = finish(wetc); say('暗和灯')

# ---------- 四、钢笔线 ----------
E = Q.edges(); sw = 1 + .28 * noise(120, 61, 2) + .12 * noise(12, 62); ds = np.clip((S.ppm / 400) ** .5, .5, 1.1); near = front(S); fade = blur((1 - ss(1.4, 6.0, near)).astype(np.float32), 3)
press = np.clip(.70 + .36 * noise(100, 63, 2) + .20 * under - .10 * top, .15, 1) * ss(-1.25, -.75, noise(55, 64, 2))          # 下手轻重；有的地方断开
pen = np.maximum(stroke(E['粗'], 1.32 * sw * ds), stroke(E['细'], .98 * sw * ds) * .80) * press * fade; patch = lambda seed, lo=.15: ss(lo, lo + .35, noise(230, seed, 2))          # patch：只挑几处勾
pen = np.maximum.reduce([pen, stroke(E['瓦'], .85 * sw * ds) * patch(65, .2) * .6 * press * fade, stroke(E['路'], .9 * sw * ds) * patch(66, .0) * .45 * press * fade, stroke(E['坎'], .85 * sw * ds) * patch(67, .3) * .45 * press * fade])
lsd = cv2.createLineSegmentDetector(); Ls = []; rg = np.random.default_rng(4); drawn = cv2.dilate((E['粗'] | E['细']).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0          # 直的边一笔拉过去，收不住就出头
for seed in (21, 22):
    for x0, y0, x1, y1 in lsd.detect((per(np.where(sky, 0, S.id + 1), seed) * 255).astype(np.uint8))[0].reshape(-1, 4):
        n = np.hypot(x1 - x0, y1 - y0); a, b = int(np.clip((y0 + y1) / 2, 0, H - 1)), int(np.clip((x0 + x1) / 2, 0, W - 1))
        if n < 60 or not drawn[a, b] or loose[a, b] or near[a, b] > 3.5 or rg.random() < .35: continue
        d = np.array([x1 - x0, y1 - y0]) / n; o = np.minimum(rg.uniform(.1, 1, 2) * .12 * n, 26) * (rg.random(2) < .55); wd = .85 * float(ds) * (.75 + .5 * float(under[a, b])) * rg.uniform(.8, 1.15); k = np.linspace(0, 1, 5)
        Ls.append((np.array([x0, y0]) + d * (-o[0] + k * (n + o.sum()))[:, None] + np.array([-d[1], d[0]]) * (np.sin(k * np.pi) * rg.normal(0, 1.0) + rg.normal(0, .45, 5))[:, None], wd * np.array([.45, 1, 1.05, .9, .3])))
say('直线', len(Ls)); pen = np.maximum(pen, draw(Ls) * (.55 + .35 * noise(140, 68, 2)).clip(.2, 1) * fade)
pen = moved(pen.astype(np.float32), .9, 231, cell=34, how=cv2.INTER_LINEAR)
farE = border(K) & (near > 4.5) & ~cv2.dilate(loose.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); pencil = stroke(tidy(farE, 60), .8) * (.22 + .2 * noise(60, 69, 2)).clip(0, 1); say('线')          # 后排：铅笔轻轻带一下

# ---------- 五、落到纸上 ----------
out = paper * out_w; out = out * (1 - (pencil * .7)[..., None]) + rgb('424b5c') * (pencil * .7)[..., None]; k = np.clip(pen, 0, 1) * (.90 + .06 * noise(5, 44)); out = out * (1 - k[..., None]) + rgb('1c222c') * k[..., None]
h = blur(moved(hero.astype(np.float32), 1.2, 241, cell=40, how=cv2.INTER_LINEAR), .8); out = out * (1 - h[..., None]) + rgb('121116') * h[..., None]          # 主角：一笔浓墨，全黑
save(out, NAME)
