"""套色，照塔外的情绪重调（12-27 用户定的：冷、静、孤独，世界像睡着了，悲伤是收着的；远处压着人的是烛塔）。
还是套色的办法：一版线，几版平涂的颜色，一版里不调明暗，深浅靠同一版里擦出来，每版对不太准。颜料还是街上那一盒，只用冷的那一半。
改的是印什么、印几遍：
  整张先铺一版蓝灰的底色，只有还点着的灯和塔留纸；暗的地方再叠两版（蓝灰一版，靛一版）；
  往里退的东西少印，后排只剩底色上一个平的影子，化进雨雾里；暖的只留一版黄给还点着的那几盏灯；
  天上添了塔、远山和一层云；雨丝是从暗的几版上刻掉的细线；湿地面上的倒影是把暗版擦掉留出来的。
用法：print_cold.py 村 20 [没塔]          先跑 layers.py、lamps.py。出到 LAND_WORK/村/20/画/套色_冷.png（1920×1080）和 套色_冷_4K.jpg"""
from base import *
import mood
where, shot = sys.argv[1:3]; TOWER = '没塔' not in sys.argv[3:]; NAME = '套色_冷' + ('' if TOWER else '_没塔')
S = Scene(where, shot); Q = Parts(S); K, M, N, sky, piece = Q.K, Q.M, Q.N, Q.sky, Q.piece; yy, xx = mood.yy_, mood.xx_; v = yy / H; hit = ~sky
fog = mood.fog(S); L = S.light; LP = mood.lamps(S, Q); glow, lit, core, pane = LP['glow'], LP['lit'], LP['core'], LP['pane']; F = mood.far(); loose = M('叶', '苔', '竹', '草'); skyf = blur(sky.astype(np.float32), 1.2)

# ---------- 一、颜料：街上那一盒里冷的那一半，暖的只留一版黄 ----------
INK = dict(靛='263f5b', 夜='1c2533', 瓦='8496a3', 石二='c2baab', 褐='70503f', 皮树='7b6755', 叶暗='3b6957', 黄='e4b84f', 影='8d9bb6', 墨='221e1c', 夜罩='6a7c9d')
# 每一类东西自己印哪一版、印多满。没写的（纸灯笼、白布、跌水、蜡、线）不单印，只有底色
PLATE = dict(瓦=('瓦', 1), 木=('皮树', 1), 旧木=('皮树', .8), 板=('皮树', .75), 桥板=('皮树', .5), 石=('石二', .9), 坎=('石二', 1), 路=('石二', .65), 水=('影', .5), 苔=('叶暗', .9), 叶=('叶暗', 1), 竹=('叶暗', .8), 屋里=('夜', 1),
             土=('石二', .9), 靛=('靛', 1), 淡靛=('影', .9), 麻=('皮树', .5), 淡麻=('皮树', .3), 草=('皮树', .5), 发=('墨', 1), 皮=('皮树', .4), 铜=('皮树', .9), 铁=('墨', .9), 钢=('瓦', .7), 革=('褐', 1), 椒=('褐', 1), 苞=('皮树', .45), 黑=('墨', 1))
names = sorted(INK); nb = lambda b: names.index(b) + 1; KB = np.zeros(256, np.uint8); KA = np.zeros(256, np.float32)
for i, m in enumerate(S.mat):
    if m in PLATE: KB[i] = nb(PLATE[m][0]); KA[i] = PLATE[m][1]
B = KB[K]; A = KA[K].copy(); r = per(piece.astype(np.int64) + K.astype(np.int64) * 100003, 3, 3)
A[M('瓦')] *= (.86 + .28 * r[..., 0])[M('瓦')]; m = M('板', '坎', '石', '木', '旧木'); A[m] *= (.90 + .18 * r[..., 0])[m]          # 一片片瓦、一块块板深浅不一样，不靠线分
off = M('亮') & (lit < .05); B[off & pane] = nb('夜'); A[off & pane] = 1          # 灭了的花窗是黑的；灭了的灯笼和白纸灯笼一样，只有底色
A *= 1 - .82 * fog; A[lit > .05] = 0; say('版分好了')          # 往里退的，自己的颜色印得淡

# ---------- 二、整张的几版：底色、天、远、暗一、暗二 ----------
open_ = L['天']; top = whole(open_ > .20); pale = M('纸', '白布', '蜡', '瀑') | (off & ~pane); G = mood.ground(S, Q); wipe = ss(.10, .85, glow)
palec, skyc = mood.sky_stack(F, v, TOWER)
base = np.ones((H, W), np.float32); base = np.where(sky, 1 - .52 * palec, base); base *= 1 - np.maximum(lit, core * (glow > .5))          # 底色：亮着的灯留纸；塔照着的一侧少印
farc = hit * ss(.30, .72, fog) * .30          # 远：后排只印这一个平的影子
d1 = hit * (1 - fog) ** 1.3 * np.where(M('白布'), .80, np.where(pale, .68, np.where(G, .48, .80))) * (1 - lit)          # 暗一：蓝灰，跟前的东西都盖
under = (~top & hit & ~pale & ~G).astype(np.float32); d2 = (1 - fog) ** 1.6 * np.maximum(under * .56, M('坎') * (.46 + .40 * ss(.72, 1.0, v))) * (1 - lit)          # 暗二：靛，屋檐底下、桥底下、路底下的堡坎
d2 = np.maximum(d2, hit * ss(.84, 1.03, v) * .5 * (1 - fog)).astype(np.float32); say('整张的版')

# ---------- 三、线 ----------
sw = 1 + .30 * noise(150, 61, 2) + .10 * noise(13, 62); ds = np.clip((S.ppm / 400) ** .55, .42, 1.12); E = Q.edges(); fade = blur((1 - ss(1.2, 5.5, front(S))).astype(np.float32), 3); patch = lambda seed, lo=.15: ss(lo, lo + .35, noise(230, seed, 2))
key = np.maximum(stroke(E['粗'], 2.2 * sw * ds), stroke(E['细'], 1.0 * sw * ds) * .7) * fade; chip = ss(1.55, 1.9, noise(5, 64) + .5 * noise(40, 65)); key = key * (1 - .7 * chip)
tl = stroke(E['瓦'], 1.0 * sw * ds) * (.25 + .75 * patch(65, .25)) * fade; rd = stroke(E['路'], 1.0 * sw * ds) * ss(-.75, -.1, noise(70, 63, 2)) * fade; wl = stroke(E['坎'], 1.0 * sw * ds) * patch(66, .35) * fade; say('线')

# ---------- 四、印 ----------
paper = rgb('efe6d2') * (1 + .020 * noise(2.5, 31) + .022 * noise(300, 32, 3) + .012 * noise(30, 33, 2, stretch=6))[..., None]
grain = blur(strokes(np.dstack([np.cos(.10 * noise(500, 71, 2) + .03), np.sin(.10 * noise(500, 71, 2) + .03)]), 70, 72, 3.0), 1.2); tex = 1 + .055 * noise(3, 41) + .05 * noise(70, 42, 2) - .10 * ss(1.5, 1.9, noise(2.2, 43)); wood = 1 + .035 * grain
rainl = mood.rain() * (1 - .75 * ss(.2, .7, fog)); lip = blur(cv2.dilate(mood.lip(S, G).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), 1.0).clip(0, 1); hero = M('黑')
warm = hit & ~M('黑', '发', '铁', '屋里') & (lit < .05); inner = ss(1.5, 9, away(lit < .05))          # warm：灯照上去会显出来的料；inner：亮着的面，越往里越白


def run(d1, d2, wetc=None):
    out = paper.copy(); rg = np.random.default_rng(8)
    def press(cov, colour, shift=None):
        dx, dy = rg.integers(-1, 2, 2) if shift is None else shift; cov = np.roll(cv2.dilate(np.asarray(cov, np.float32), np.ones((3, 3), np.uint8)), (dy, dx), (0, 1)); out[...] = out * (1 - np.clip(cov, 0, 1)[..., None] * (1 - rgb(colour)))
    press(base * .94 * tex * wood, INK['影'], (0, 0)); press(skyc * skyf * (1 - .5 * rainl) * tex * wood, INK['夜罩']); press(farc * (1 - .5 * rainl) * tex, INK['夜罩'])
    deepc = np.isin(B, [nb(q) for q in ('夜', '靛', '墨', '褐')]); dens = A * np.where(deepc, 1 + (tex - 1) * .3, tex)
    for i, b in enumerate(names):
        cov = np.where(B == i + 1, dens, 0).astype(np.float32)
        if cov.max() > 0: press(cov, INK[b])
    a1 = d1 * (1 - .93 * wipe) * (1 - .7 * rainl) * (1 - lip * .9); a2 = d2 * (1 - .96 * wipe) * (1 - .7 * rainl) * (1 - lip)
    if wetc is not None: a1 = a1 * (1 - wetc['亮'] * .85) * (1 - wetc['黄'] * .9); a2 = np.maximum(a2, wetc['暗'] * .55) * (1 - wetc['黄'])
    press(a1 * tex * wood, INK['夜罩'], (1, 1)); press(a2 * (1 + (tex - 1) * .5) * wood, INK['靛'], (-1, 1))
    y = np.maximum(glow ** 1.5 * warm * .50, lit * (.95 - .45 * inner)); press(y * tex, INK['黄']); press(np.maximum(glow * (1 - glow) * 2.2 * warm * .30, lit * pane * .30) * tex, 'd9793f')          # 黄：灯够得着的地方；外头再擦一圈橙
    if wetc is not None: press(wetc['黄'] * .62 * tex, INK['黄']); press(wetc['黄'] * (1 - wetc['黄']) * 1.2 * tex, 'd9793f'); press(wetc['人'] * .7, INK['夜'])
    press(tl * .42, INK['夜'], (0, 0)); press(rd * .26, INK['夜'], (0, 0)); press(wl * .35, INK['夜'], (0, 0))
    k = np.clip(key, 0, 1) * (.96 + .025 * noise(4, 44)); out = out * (1 - k[..., None]) + rgb(INK['夜']) * k[..., None]; press(blur(hero.astype(np.float32), .8), INK['墨'], (0, 0)); return out


# 先印一遍不带倒影的，看地面最靠里那条边上方是亮是暗，再把倒影刻进暗版里重印
first = run(d1, d2); lum = (first @ np.float32([.2126, .7152, .0722])).clip(0, 1) ** (1 / 2.2); mir, dist, me = mood.wet(S, G, lum, hero); ymir, _, _ = mood.wet(S, G, np.maximum(lit, core)); say('倒影')
gaps = ss(-.55, -.15, noise(11, 77, 1, stretch=14)) * ss(-.9, -.4, noise(60, 78, 2, stretch=5))          # 倒影不是一整条：横着断成一截一截
reach = np.exp(-dist / 620); band = blur(mir, 2.0)
wetc = dict(亮=(ss(.40, .50, band) * reach * gaps * G).astype(np.float32), 暗=(ss(.30, .20, band) * reach * gaps * G * .8).astype(np.float32),
            黄=(ss(.10, .5, blur(mood.smear(ymir), 2.5)) * np.exp(-dist / 170) * (.35 + .65 * gaps) * G).astype(np.float32), 人=(me * ss(380, 40, dist) * gaps).astype(np.float32))
save(run(d1, d2, wetc), NAME)
