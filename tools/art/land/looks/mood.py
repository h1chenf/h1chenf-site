"""塔外的情绪落到一屏上，要添、要改的东西。12-27 用户定的：烛塔外面的世界“冷、静、孤独，世界像睡着了，悲伤是收着的”，
远处压着人的庞然大物就是烛塔。两种画法共用这一份数，各用各的办法去画：
  lamps  哪几盏灯还点着（别的灭掉），灯够得着哪儿
  fog    往里退的东西化进雨雾里多少
  far    天上的东西：塔、塔上的风洞和影痕、断环、横穿过去的云、塔脚前头的远山
  rain   雨丝一道道落在哪儿（很稀）
  wet    湿地面：每一列里，地面最靠里那条边上方的亮暗倒过来映在地上；黑主角自己的倒影
先跑 layers.py 和 lamps.py。"""
from base import *
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)

# 这一屏留着的灯：灯.json 里第几盏 → 亮几成；没写的全灭。'窗'：右边楼上那扇花窗，模型里它自己亮着、没配灯
ON = {('村', '20'): {6: 1.0, 5: .7, 8: .7, 9: .22, 19: .5, '窗': .85}}
WINDOW = dict(x=(26.0, 27.4), z=(4.6, 5.6))
PANES = {('村', '20'): (3, 19, 20)}          # 这几盏灯跟前“亮”的面是花窗（灭了是黑的）；别的是灯笼（灭了和白纸灯笼一样，是灰白的）


def lamps(S, Q, on=None, reach=7.0):
    """返回一个字典。glow：灯够得着的地方（0 到 1）；lit：模型上“亮”的那些面里还点着的（0 到 1，灭了的是 0）；core：灯芯跟前最亮的一小圈；pane：“亮”的面里是花窗的那些。"""
    on = ON[(S.where, S.shot)] if on is None else on; panes = PANES.get((S.where, S.shot), ()); E = np.load(f'{S.dir}/灯各.npz'); num = [int(i) for i in E['号']]; w = np.float32([on.get(i, 0.) for i in num]); lamp = lift(np.tensordot(w, E['光'].astype(np.float32), 1), S.id)[..., 0]
    em = Q.M('亮'); n_, lab = cv2.connectedComponents(em.astype(np.uint8), connectivity=8); idx = lab[em]; P = S.p[em].astype(np.float64); cnt = np.maximum(np.bincount(idx, minlength=n_), 1); at = np.stack([np.bincount(idx, P[:, i], n_) for i in range(3)], 1) / cnt[:, None]
    d = np.linalg.norm(at[:, None] - E['在'][None].astype(np.float64), axis=-1); near = d.argmin(1); k = np.zeros(n_, np.float32); win = np.zeros(n_, bool)
    for j in range(1, n_):
        if d[j, near[j]] < 1.3: k[j] = on.get(num[near[j]], 0.); win[j] = num[near[j]] in panes
        elif WINDOW['x'][0] < at[j, 0] < WINDOW['x'][1] and WINDOW['z'][0] < at[j, 2] < WINDOW['z'][1]: k[j] = on.get('窗', 0.); win[j] = True
    lit = (k[lab] * em).astype(np.float32); halo = np.clip(blur(lit, 46) * 2.6, 0, 1) * .55          # 亮着的窗和灯笼自己往四周洇出去的一圈
    glow = np.maximum(1 - np.exp(-blur(lamp, 26) / reach), halo).astype(np.float32) * S.hit; core = np.clip(blur(lit, 5) * 1.6, 0, 1).astype(np.float32); say('灯', {i: v for i, v in on.items()}); return dict(glow=glow, lit=lit, core=core, pane=win[lab] & em)


def fog(S, start=2.0, fall=7.5):
    """往里退了多少，就化进雨雾多少：人走的那条线上是 0，后排七八成，再远的只剩一个影。"""
    return (1 - np.exp(-np.clip(np.minimum(S.deep, 80) - start, 0, None) / fall)).astype(np.float32)


# 天上：塔和远山。数按 1920×1080 的像素写，画的时候乘二。塔只露中下一截，顶在画面外头（平时的镜头平着看，看不到针眼）
TOWER = dict(x=1010, lean=.085, half=78, taper=.014, foot=190)          # 塔身中线在第 foot 行过 x；每往上一行往右偏 lean；半宽 half，每往上一行收 taper
ARCH = .20          # 从底下往上看，绕着塔身的一圈是往上拱的；拱起来的高是半宽的几成（照镜头算是一成，画重一点才看得出塔是圆的）
SEAMS = ((14, .55, -1, .45), (58, 1.0, -1, 1), (97, .7, -.55, 1), (126, .5, -1, .15))          # 塔身上的接缝：(第几行, 多重, 从塔身哪儿, 到哪儿；-1 是左边、1 是右边)
RING = dict(y=58, a=1.85, thick=10.5, front=-.10, back=-.93, right=(.50, .93))          # 断环：套在第 y 行，半径是塔身半宽的 a 倍，环自己高 thick。剩两截：左边一截从后头绕到塔身前面、到 front 断掉；右后一截 right
PEAKS = dict(远=[(668, 150, 30), (742, 112, 34), (806, 158, 30), (880, 126, 36), (948, 150, 30), (1096, 112, 34), (1150, 90, 38), (1196, 140, 30), (60, 40, 60), (160, 20, 50)],
             近=[(640, 176, 34), (716, 166, 38), (900, 170, 44), (1052, 170, 34), (1120, 150, 40), (1180, 160, 34), (110, 52, 70)])          # (峰顶 x, 峰顶 y, 半宽)


def far(seed=5):
    """天上的东西，各是一张 0 到 1 的图（4K）。从远到近：天、塔（背：背光的一侧，只分两块，给套色；圆：从照着的一侧慢慢转到背光，给淡彩；洞：风廊的小洞；痕：往上爬的影痕；
    箍：塔身上一圈圈的接缝，往上拱；环前、环后、环底、环影、环亮：断环绕到塔身前面的一截、绕在后头的、环的底面、环落在塔身上的影子、前面那一截有多亮；
    显：塔越往下越化进雨雾里，顶上是 1）、远山、云（横穿塔腰，挡在远山前头）、近山。只在天那一块有用，房子挡住的地方由画法自己拿天的范围去裁。"""
    X, Y = xx_ / 2, yy_ / 2; T = TOWER; c = T['x'] + (T['foot'] - Y) * T['lean']; w = T['half'] - (T['foot'] - Y) * T['taper']; u = (X - c) / w; body = ss(1.014, .986, np.abs(u)).astype(np.float32); rg = np.random.default_rng(seed)
    side = (body * ss(.20, .30, u + .05 * noise(60, 301, 2))).astype(np.float32)          # 背光的那一侧（右边三成多），边有点起伏
    th = np.arcsin(np.clip(u, -1, 1)); rnd = ((np.clip(np.cos(th + 1.05), 0, 1) + .20 * ss(.70, 1.0, u)) * body).astype(np.float32)          # 光从左前方来；最右边沿上有一点从天上返回来的光
    cx = lambda y: T['x'] + (T['foot'] - y) * T['lean']; hw = lambda y: T['half'] - (T['foot'] - y) * T['taper']; holes = []; marks = []
    for y0 in range(9, 132, 15):          # 塔腰那一列风廊的洞：一列很小的黑点（洞越小，塔越显得大）
        x0 = cx(y0) + .06 * hw(y0); holes.append((np.float32([[x0, y0 - 2.4], [x0 + .2, y0 + 2.4]]) * 2, np.float32([1.15, 1.45]) * 2))
    for k in range(5):          # 往上爬的影痕：几溜，低处密、高处稀，越往上越小
        q = rg.uniform(-.8, .8); y0 = 200.0
        while y0 > 4:
            y0 -= rg.uniform(3, 9) * (1 + (200 - y0) / 45); q += rg.normal(0, .035); n = rg.uniform(2.5, 6) * (.5 + .5 * y0 / 200); x0 = cx(y0) + np.clip(q, -.9, .9) * hw(y0)
            if rg.random() < .8: marks.append((np.float32([[x0, y0], [x0 + T['lean'] * n, y0 - n]]) * 2, np.float32([.85, .55]) * 2 * rg.uniform(.7, 1.2)))
    hole = draw(holes) * body; mark = draw(marks) * body; root = np.sqrt(np.clip(1 - u * u, 0, 1)); band = np.zeros((H, W), np.float32)
    for yr, k, u0, u1 in SEAMS: band = np.maximum(band, k * np.exp(-((Y - (yr - ARCH * w * root + (X - c) * T['lean'])) / 1.5) ** 2) * body * ss(u0 - .14, u0 + .14, u) * ss(u1 + .14, u1 - .14, u))
    R = RING; yc = R['y']; x0 = cx(yc); a = R['a'] * hw(yc); b = ARCH * a; s = (X - x0) / a; rt = np.sqrt(np.clip(1 - s * s, 0, 1)); tilt = (X - x0) * T['lean']; yf = yc - b * rt + tilt; yb = yc + b * rt + tilt; t = R['thick'] * (1 + .10 * noise(50, 331, 2)); jag = s + .012 * noise(5, 332, 2)
    piece = lambda y0, s0, s1: ss(-.7, .7, Y - y0) * ss(.7, -.7, Y - y0 - t) * ss(s0 - .008, s0 + .008, jag) * ss(s1 + .008, s1 - .008, jag) * (np.abs(s) < 1)          # 环上的一截：断口不齐
    front = piece(yf, -1.01, R['front']).astype(np.float32); back = (np.maximum(piece(yb, -1.01, R['back']), piece(yb, *R['right']) * (1 - body)) * (1 - front)).astype(np.float32)
    under = (ss(-.6, .6, Y - yf - t) * ss(.6, -.6, Y - yf - t - 3.0) * ss(-1.01, -.99, s) * ss(R['front'] + .008, R['front'] - .008, jag)).astype(np.float32)          # 前面那一截底下露出来的底面：一道暗边
    cast = (ss(0, 5, Y - yf - t) * ss(30, 7, Y - yf - t) * ss(R['front'] + .10, R['front'] - .02, s) * body * (1 - front)).astype(np.float32)          # 环落在塔身上的影子
    shine = (.82 - .20 * ss(-.95, -.35, s)).astype(np.float32)          # 朝左的那一头最亮
    show = (1 - .62 * ss(30, 215, Y)).astype(np.float32)
    y0 = 142 + 7 * noise(700, 311, 2); thick = 13 + 7 * noise(420, 312, 2) + 3 * noise(90, 313); cloud = (ss(1.12, .88, np.abs(Y - y0) / np.maximum(thick, 3)) * ss(-.75, -.35, noise(900, 314, 2, stretch=3))).astype(np.float32)          # 一层云从塔腰横穿过去：一条平的带子，边是起伏的，有的地方断开
    def ridge(peaks, base=236, seed=0):
        q = np.full_like(X, base)
        for px, py, r in peaks: q = np.minimum(q, py + (base - py) * np.clip(np.abs(X - px) / r, 0, 1) ** 2.1)
        return ss(-.6, .6, Y - q - 2.2 * noise(18, 320 + seed, 2)).astype(np.float32)
    return dict(塔=body, 背=side, 圆=rnd, 洞=np.clip(hole, 0, 1).astype(np.float32), 痕=np.clip(mark, 0, 1).astype(np.float32), 箍=band.astype(np.float32), 环前=front, 环后=back, 环底=under, 环影=cast, 环亮=shine, 显=show, 云=cloud, 远山=ridge(PEAKS['远']), 近山=ridge(PEAKS['近'], seed=7))


def sky_stack(F, v, tower=True, soft=False):
    """天这一块从远到近叠好，给两种画法用同一份：返回 (浅, 深) 两张 0 到 1 的图。浅：这儿有多白（塔照着的一侧最白）；深：这儿要压多暗（天顶最暗，远山次之）。
    soft：塔身从亮到暗慢慢转过去（淡彩）；不然只分亮、暗两块（套色）。"""
    deep = .34 + .50 * ss(.20, 0, v) ** 1.3; pale = np.zeros_like(deep)
    if tower:
        t = F['塔'] * F['显']; lit_ = F['圆'] if soft else 1 - F['背']; pale = t * (.30 + .70 * lit_); deep = deep * (1 - t) + t * np.clip((1 - lit_) * .16 + F['洞'] * .9 + F['痕'] * .42 + F['箍'] * .30 + F['环影'] * .26, 0, 1)
        g = F['环后'] * F['显']; pale = pale * (1 - g) + g * .34; deep = deep * (1 - g) + g * .20
        f = F['环前'] * F['显']; pale = pale * (1 - f) + f * F['环亮']; deep = deep * (1 - f) + f * .02
        d = F['环底'] * F['显']; pale = pale * (1 - .8 * d); deep = np.maximum(deep, d * .62)
    m = F['远山']; pale = pale * (1 - m); deep = deep * (1 - m) + .70 * m
    if tower: c = F['云'] * .78; pale = pale * (1 - c); deep = deep * (1 - c) + .30 * c          # 云在远山前头、近山后头：远山的尖从云上头露出来
    m = F['近山']; pale = pale * (1 - m); deep = deep * (1 - m) + .84 * m
    return pale.astype(np.float32), deep.astype(np.float32)


def rain(n=150, seed=9, slant=.035, long=(260, 760)):
    """雨丝：直直地落（没有风），很稀。返回一张 0 到 1 的图，每一道深浅不一样。"""
    rg = np.random.default_rng(seed); out = np.zeros((H, W), np.float32)
    for k in range(4):          # 分四档深浅，各画一遍
        Ls = []
        for i in range(n // 4): x, y, m = rg.uniform(0, W), rg.uniform(-500, H), rg.uniform(*long); s = slant + rg.normal(0, .008); Ls.append((np.float32([[x, y], [x + s * m * .5, y + m * .5], [x + s * m, y + m]]), np.float32([.5, 1, .6]) * rg.uniform(.9, 1.5)))
        out = np.maximum(out, draw(Ls) * (.35 + .65 * k / 3))
    return out


def ground(S, Q):
    """朝上的湿地面：石板路、桥板、积水、石头的顶面，离人走的线不远的。"""
    return Q.M('路', '桥板', '水', '石') & (S.n[..., 2] > .7) & (S.deep < 7) & S.hit


def wet(S, G, lum, hero=None):
    """湿地面上的倒影。每一级地面各算各的：每一列里这级地面最靠里的那一行当镜子的边，边上方的亮暗倒过来映下来（挡在这条边前头的东西不算，拿两旁的补）。
    返回 (映下来的亮暗, 离那条边多少像素, 主角的倒影 0 到 1)。"""
    z = np.round(S.p[..., 2].astype(np.float32) / .25).astype(np.int32); out = np.zeros((H, W), np.float32); dist = np.zeros((H, W), np.float32); rows = np.arange(H, dtype=np.int32)[:, None]; cols = np.arange(W)
    for b in np.unique(z[G]):
        g = G & (z == b)
        if g.sum() < 6000: continue
        has = g.any(0); top = np.where(has, g.argmax(0), 0); edge = S.deep[top, cols]; ok = (S.deep >= edge[None] - .4).astype(np.float32); src = blur(lum * ok, 9) / np.maximum(blur(ok, 9), .05)
        d = rows - top[None]; m = np.take_along_axis(src, np.clip(top[None] - 1 - d, 0, H - 1), 0); out[g] = m[g]; dist[g] = d[g]
    me = np.zeros((H, W), np.float32)
    if hero is not None and hero.any():
        y1 = int(np.nonzero(hero.any(1))[0].max()); n = min(y1 + 1, H - y1 - 1); me[y1 + 1:y1 + 1 + n] = hero[y1 - n + 1:y1 + 1][::-1]; me = me * G          # 人的倒影：照脚底那一行翻过来
    return out, dist, me


def smear(a, up=220, down=300):
    """灯的倒影在湿石头上是竖着拖开的一道：往上拖到镜子的边，往下拖一截。"""
    return cv2.dilate(cv2.dilate(a, np.ones((up, 1), np.uint8), anchor=(0, 0)), np.ones((down, 1), np.uint8), anchor=(0, down - 1))


def lip(S, G):
    """地面靠外的那条边（底下接着立面的地方）：湿的边上有一道反光，脚底下哪儿能站一眼看得清。"""
    below = np.roll(G, -5, 0); below[-5:] = True; side = np.roll(S.hit & (np.abs(S.n[..., 2]) < .5), -5, 0); return (G & ~below & side)
