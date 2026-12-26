"""套色，落到现有的场景上。和街那张是同一套办法、同一盒颜料：一版墨线，十来版平涂的颜色，一版里不调明暗；远近靠同一版里擦出来的深浅，
暗的地方多印一版蓝灰，灯够得着的地方这一版擦掉、另擦一圈黄。
和街那张不一样的只有三处，都是因为换成了游戏的镜头：线只描前后错开的地方，瓦和石头不一块块描；后排往里退的印得淡、不勾线；
天是阴的（这座村子自己的光就是阴天加灯），所以“影子”改成天光斜下来照不到的地方。
用法：print.py 村 20 [夜]          出到 LAND_WORK/村/20/画/套色.png（1920×1080）和 套色_4K.jpg；夜：天黑了的那张，名字后面加 _夜"""
from base import *
where, shot = sys.argv[1:3]; NIGHT = '夜' in sys.argv[3:]; NAME = '套色' + ('_夜' if NIGHT else '')
S = Scene(where, shot); Q = Parts(S); K, M, N, sky, piece = Q.K, Q.M, Q.N, Q.sky, Q.piece; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = yy / H
back = ss(1.6, 9.0, S.deep).astype(np.float32); hit = ~sky          # back：往里退了多少，0 是街上，1 是后排

# ---------- 一、颜料：和街那张同一盒 ----------
INK = dict(蓝='2c669d', 靛='263f5b', 夜='1c2533', 瓦='8496a3', 石='cfc3ab', 石二='c2baab', 石三='d9c6a6', 土='b89d79', 红='a9503b', 褐='70503f', 木='c4935a', 绿='6b8e78', 叶='5f8d63', 叶暗='3b6957',
           黄='e4b84f', 麻='d9be86', 肉='ecc6a6', 陶='a3613f', 皮树='7b6755', 粉='efc0a0', 影='8d9bb6', 墨='221e1c', 夜天='27416b', 夜罩='6a7c9d')
# 每一类东西印哪一版、印多满。没写的（灯笼的纸、白布、跌水、蜡、绷着的线）不印，留纸
PLATE = dict(村=dict(瓦=('瓦', 1), 木=('褐', 1), 旧木=('皮树', .85), 板=('木', 1), 桥板=('木', .62), 石=('石', 1), 坎=('石二', 1), 路=('石', .50), 水=('蓝', .40), 苔=('绿', 1), 叶=('叶', 1), 竹=('叶暗', .9), 亮=('黄', 1), 屋里=('夜', 1),
                    土=('土', 1), 靛=('靛', 1), 淡靛=('蓝', .5), 麻=('麻', 1), 淡麻=('麻', .55), 草=('麻', .8), 发=('墨', 1), 皮=('肉', 1), 铜=('陶', .8), 铁=('墨', .9), 钢=('瓦', .7), 革=('陶', 1), 椒=('红', 1), 苞=('黄', .8), 黑=('墨', 1)),
             台=dict(木=('褐', 1), 暗=('夜', 1), 铁=('夜', 1), 绒=('靛', .9), 布=('靛', .6), 体=('麻', .45), 盒=('皮树', .9), 石=('石', 1), 外=('蓝', .15), 铅=('瓦', .8), 地=('石二', .7), 银=('瓦', .5), 铜=('黄', .8), 玻=('黄', 1), 线=('麻', 1), 黑=('墨', 1)))[where]          # 白幕、白裙子、窗不印，留纸
names = sorted(INK); nb = lambda b: names.index(b) + 1; KB = np.zeros(256, np.uint8); KA = np.zeros(256, np.float32)
for i, m in enumerate(S.mat):
    if m in PLATE: KB[i] = nb(PLATE[m][0]); KA[i] = PLATE[m][1]
B = KB[K]; A = KA[K].copy(); r = per(piece.astype(np.int64) + K.astype(np.int64) * 100003, 3, 3)          # B：这个像素印哪一版；A：这一版在这儿上多少颜料；r：每一块自己的随机数
A[M('瓦')] *= (.84 + .30 * r[..., 0])[M('瓦')]; m = M('板', '坎', '石', '木', '旧木'); A[m] *= (.90 + .18 * r[..., 0])[m]          # 一片片瓦、一块块板深浅不一样，不靠线分
m = M('路'); B[m & (r[..., 0] > .62)] = nb('石二'); B[m & (r[..., 0] < .2)] = nb('石三'); say('版分好了')

# ---------- 二、暗的那一版：天光斜下来照不到的地方，边是整的 ----------
L = S.light; lit = whole(L['日'] > .30); lamp = glow(S) * hit; loose = M('叶', '苔', '竹', '草'); stage = where == '台'
wipe = np.maximum(lamp, np.clip(blur(M('窗').astype(np.float32), 70) * 2.2, 0, 1) * hit) if stage else lamp          # 戏台后厅那几扇窗也是亮的来处：暗的那一版在窗跟前擦掉，可是不擦黄，窗外来的光是冷的
can = hit & ~loose & ~M('屋里', '铁', '发', '黑', '亮', '纸', '白布', '蜡', '线', '水', '瀑', '暗', '玻', '窗', '外', '铜', '银') & ~(M('地') & stage); shade = (~lit & can).astype(np.float32) * (1 - .55 * back)
shade = np.maximum(shade, M('坎') * .75 + (M('石') & stage) * .95 * (1 - .15 * back)).astype(np.float32); say('暗')          # 路底下的堡坎、戏台的后厅：整片都算暗的

# ---------- 三、晕色：同一版里擦出深浅 ----------
B[sky] = nb('影'); A[sky] = (ss(.34, -.02, v) ** 1.2 * .80)[sky]          # 天：阴的，顶上一道蓝灰往下擦没
A[hit] *= (1 - .50 * back)[hit]; A[M('屋里')] *= (1 - .35 * back)[M('屋里')]          # 往里退的印得淡
foot = (ss(.80, 1.02, v) * .55 * M('坎', '路', '石', '木')).astype(np.float32)          # 画面最底下压一道灰蓝
leafl = L['日']; m = M('叶'); B[m & (blur(np.where(m, leafl, 0), 9) / np.maximum(blur(m.astype(np.float32), 9), 1e-3) < .32)] = nb('叶暗')          # 叶子：照着的浅，背着的深
say('晕色')

# ---------- 四、墨线 ----------
sw = 1 + .30 * noise(150, 61, 2) + .10 * noise(13, 62); ds = np.clip((S.ppm / 400) ** .55, .42, 1.12); E = Q.edges(); fade = (1 - ss(2.2, 7.5, front(S))).astype(np.float32)
key = np.maximum(stroke(E['粗'], 2.6 * sw * ds), stroke(E['细'], 1.1 * sw * ds) * .9) * blur(fade, 3); patch = lambda seed, lo=.15: ss(lo, lo + .35, noise(230, seed, 2))
tl = stroke(E['瓦'], 1.0 * sw * ds) * (.25 + .75 * patch(65, .25)) * blur(fade, 3); rd = stroke(E['路'], 1.1 * sw * ds) * ss(-.75, -.1, noise(70, 63, 2)); wl = stroke(E['坎'], 1.0 * sw * ds) * patch(66, .35) * blur(fade, 3)
chip = ss(1.55, 1.9, noise(5, 64) + .5 * noise(40, 65)); key = key * (1 - .7 * chip); say('墨线')

# ---------- 五、印：一版一版叠，每版对不太准 ----------
paper = rgb('efe6d2') * (1 + .020 * noise(2.5, 31) + .022 * noise(300, 32, 3) + .012 * noise(30, 33, 2, stretch=6))[..., None]; out = paper.copy()
grain = strokes(np.dstack([np.cos(.10 * noise(500, 71, 2) + .03), np.sin(.10 * noise(500, 71, 2) + .03)]), 70, 72, 3.0); tex = 1 + .055 * noise(3, 41) + .05 * noise(70, 42, 2) - .10 * ss(1.5, 1.9, noise(2.2, 43)); big = sky | M('瓦', '路', '坎', '土', '板', '地', '石')
rg = np.random.default_rng(8)
def press(cov, colour, shift=None):
    dx, dy = rg.integers(-1, 2, 2) if shift is None else shift; cov = np.roll(cv2.dilate(cov, np.ones((3, 3), np.uint8)), (dy, dx), (0, 1)); out[...] = out * (1 - np.clip(cov, 0, 1)[..., None] * (1 - rgb(colour)))
grain = blur(grain, 1.2); deepc = np.isin(B, [nb(q) for q in ('夜', '靛', '墨', '褐', '红')]); dens = A * np.where(deepc, 1 + (tex - 1) * .3, tex) * np.where(big, 1 + .035 * grain, 1)
for i, b in enumerate(names):
    cov = np.where(B == i + 1, dens, 0).astype(np.float32)
    if cov.max() > 0: press(cov, INK[b])
press(foot * tex * (1 + .035 * grain), INK['影'])
g2 = strokes(np.dstack([np.cos(.35 + .08 * noise(400, 73, 2)), np.sin(.35 + .08 * noise(400, 73, 2))]), 70, 74, 3.0); g2 = blur(g2, 1.5); warm = (lamp * M('土', '石', '木', '板', '桥板', '路', '旧木', '坎', '纸', '白布', '白', '地', '体')).astype(np.float32)
if not NIGHT: press(shade * .56 * (1 - .92 * wipe) * tex * (1 + .03 * g2), INK['影'], (1, 1)); press(warm * .34 * tex, INK['黄'])
else:
    nd = np.where(lit, .62, 1.0) * (1 - .30 * back); nd = nd * (hit & ~M('亮', '黑', '发', '玻')) * (1 - .93 * ss(.10, .85, wipe)); nd = np.where(sky, .9 * (.55 + .45 * ss(.5, 0, v)), nd)          # 天黑了：上面再盖一版蓝灰，照得到的地方盖六成，灯够得着的地方擦掉
    press(nd.astype(np.float32) * (1 + (tex - 1) * .35) * (1 + .012 * g2), INK['夜罩'], (1, 1)); press(lamp ** 1.6 * warm.astype(bool) * .50 * tex, INK['黄']); press(lamp * (1 - lamp) * 2.2 * warm.astype(bool) * .34 * tex, 'd9793f')
press(tl * .42, '3f5263', (0, 0)); press(rd * .45, '6b5f52', (0, 0)); press(wl * .35, '6b5f52', (0, 0))
k = np.clip(key, 0, 1) * (.96 + .025 * noise(4, 44)); out = out * (1 - k[..., None]) + rgb(INK['墨']) * k[..., None]
save(out, NAME)
