"""拼：黑底、夜火两套，加上散着留的六张图，放进同一条街（../mix.py 搭的那条）。颜色归谁管，三种拼法，四张图：
  光     没光的地方是黑底，火照到哪儿，哪儿才有颜色
  物     整张是黑底，只有几样东西自己带颜色：灯、招牌、墙上的画、天
  黑 火  两套不混，各画一整张
用法：STREET_WORK=~/work/street_mix mix.py 光|物|黑|火
墙上的画、牌子上的龙直接取自大都会博物馆放开版权的照片，放在 STREET_WORK/图/（壁画.jpg 是 42716 号，龙.jpg 是 464565 号，拿法见 README）。"""
from common import *
import build, math
S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); near = lambda *q: S.named(*q); of = S.of; sky = ~S.hit; P = S.p; hexes = lambda s: np.stack([rgb(h) for h in s.split()]); lum = lambda c: c @ np.float32([.30, .59, .11])
q = np.array(cam.lamp()); lx, ly = 2 * cam.view(q)[:2]; f = head(); fx, fy = f([(0, -.1, 1.6)])[0]; TURN = math.radians(build.turn_of(build.L2)); ALONG = np.float32([math.cos(TURN), math.sin(TURN)]); OUTW = np.float32([math.sin(TURN), -math.cos(TURN)]); O = np.float32(build.L2[0])
gl = lambda x, y, a, b: np.exp(-(((xx - x) / a) ** 2 + ((yy - y) / b) ** 2))
wx, wy = (P[..., :2] - O) @ ALONG, (P[..., :2] - O) @ OUTW          # 主屋那面墙上：往右几米、往外几米
photo = lambda n: (cv2.imread(f'{WORK}/图/{n}.jpg')[..., ::-1].astype(np.float32) / 255) ** 2.2
def look(img, u, v, m): return np.maximum(cv2.remap(img, np.where(m, u, 0).astype(np.float32), np.where(m, v, 0).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), 0) * m[..., None]

# ---------- 一、六张散图 ----------
wall = near('灰泥_左二') & (wy > -.06) & (np.abs(S.n[..., :2] @ OUTW) > .8); a = photo('壁画'); a = a / (.45 * cv2.GaussianBlur(lum(a), (0, 0), 60)[..., None] + .55 * float(np.median(lum(a)[420:960, 710:1560]))) * .30; g_ = lum(a)[..., None]; a = np.maximum(g_ + (a - g_) * 1.9, 0); mural = look(a, 705 + wx * 185.5, 965 - (P[..., 2] - .52) * 185.5, wall)          # C3：站着的那几个人刚好落在门、窗两边
near_tub = S.pool & (yy < 1670) & (xx < 800); face_ = near('牌_圆'); D = look(photo('龙'), 935 - (wy - .54) * -800 / (.33 * .90), 933 - (P[..., 2] - 2.50) * 800 / (.33 * .90), face_)          # H2：街口看过去，右手边是往外
glass = near('彩_'); R0 = .20; zc = q[2] - 1.62 * R0; prof = np.array([(.10, .30), (.42, .42), (.72, .64), (.90, .92), (.94, 1.28), (.94, 2.10), (.90, 2.24), (.76, 2.46), (.52, 2.70), (.33, 2.94), (.23, 3.16), (.19, 3.34)])
def pane(a, z, seed=3):
    """灯罩上一点（绕着轴的角、多高，按肚子的半径算）是什么颜色，离铅条多远。上头竖着一条条，当中一圈睡莲，底下一片片。"""
    a = a / (2 * np.pi); k = np.select([z > 2.10, z > 1.22], [0, 1], 2); n = np.choose(k, (22, 18, 16)); y = np.choose(k, ((z - 2.1) * 2.3 + 40, (z - 1.22) * 3.5 + 80, (z - .3) * 4.2 + 120)); i, e = cells((a % 1) * n, y.astype(np.float32), seed); r = per(i, 17, 2); C = np.stack([hexes('1f6b45 4d9a48 7a3f92 b8322a d9782a 2f7f86 9cb84a 5a2f7a'), hexes('fff0d2 ffd2c0 ff9c88 ffe08a f4f0dc 4f9a52 ffb8a8 ffe9c0'), hexes('2350b8 2aa0a8 2f8a4c e0b444 3a6ad0 1f7a86 6cb060 f0dca0')]); return C[k, (r[..., 0] * 7.99).astype(int)] * (.75 + .5 * r[..., 1])[..., None], e
o = On(glass, p=P); ga = np.arctan2(o.p[:, 1] - q[1], o.p[:, 0] - q[0]) - TURN; gc, ge = pane(ga[None].astype(np.float32), ((o.p[:, 2] - zc) / R0)[None].astype(np.float32)); GLASS = np.zeros((H, W, 3), np.float32); LEAD = np.zeros((H, W), np.float32); GLASS.reshape(-1, 3)[o.at] = gc[0]; LEAD.reshape(-1)[o.at] = ss(.16, .06, ge[0])          # H4
d = P - np.float32(q); el = d[..., 2] / np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-3); t = (prof[:, 1] - 1.62) / prof[:, 0]; cast, ce = pane(np.arctan2(d[..., 1], d[..., 0]) - TURN, np.interp(el, t, prof[:, 1]).astype(np.float32)); cast = blur(cast * ss(.02, .30, ce)[..., None], 3) + .05          # 光穿过灯罩，落到别处是什么颜色
b = (540 + cam.SHIFT[1] * 1920 - (yy + .5) / 2) / cam.F; b = np.where(S.pool, -b, b); u = ((xx + .5) / 2 - 960) / cam.F; k = np.sqrt(1 + u * u + b * b); c_, s_ = math.cos(math.radians(cam.YAW)), math.sin(math.radians(cam.YAW)); ray = np.stack([(u * c_ + s_) / k, (c_ - u * s_) / k, b / k], -1).astype(np.float32); az, up_ = math.atan2(36.4, 168), math.radians(60); pole = np.float32([math.sin(az) * math.cos(up_), math.cos(az) * math.cos(up_), math.sin(up_)]); e1 = np.float32([math.cos(az), -math.sin(az), 0]); e2 = np.cross(pole, e1)
th, ph = np.arccos(np.clip(ray @ pole, -1, 1)), np.arctan2(ray @ e1, -(ray @ e2)); da, dt = math.radians(3.0), math.radians(1.25); i, j = np.round(ph / da), np.round(th / dt); rr = np.hypot((ph - i * da) * np.sin(th), th - j * dt) * 2 * cam.F; sz = 3.0 + 2.6 * per((i * 1000 + j + 500000).astype(np.int64), 5) ** 3; star = ss(sz + 1, sz - 1, rr) * sky * ss(.0, .10, b) * ~near_tub          # A6：一行行排齐，朝头顶收拢
say('六张散图好了')

# ---------- 二、黑底：哪儿擦亮（照 black.py 的办法，灯和地换了，重新调过） ----------
L = {k: v[..., :3].mean(-1) for k, v in S.light.items()}; lg = lambda a, k: np.log1p(k * np.maximum(a, 0)) / np.log1p(k); man = near('皮_', '巾_', '衣_', '裤_', '靴_', '发_'); stone = of('路') & (S.n[..., 2] > .3); slab_ = np.clip(1 + 3.2 * (S.tone - 1), .22, 1.8) * ss(.90, .995, S.n[..., 2] + .012 * noise(60, 43, 2))
bars_ = np.clip(.45 + .55 * L['灯'] / (.25 * L['火'] + .002), .35, 1.25)          # 灯架子挡出来的一道道
lamp = lg(L['火'], 60) ** 2.2 * bars_ * 1.3 * (.05 + .95 * gl(1480, 1150, 1250, 900)); pic = np.where(wall, ss(.15, .43, lum(mural)), 0).astype(np.float32); PIC = .30 + 1.15 * pic
def rub():
    top = np.clip(L['天'] / .62, 0, 1.2) * ss(.25, 1.0, S.n[..., 2]) * np.exp(-np.minimum(S.far, 60) / 20); moon = top * (.02 + .52 * gl(2560, 1580, 560, 330) + .22 * gl(1150, 400, 620, 260)) + .26 * np.clip(S.n @ np.float32([-.75, -.35, .55]), 0, 1) ** 1.5 * near('麻_袋', '车', '树皮'); w = lamp + moon; w = np.where(wall, lamp ** .80 * PIC, w)
    w = np.where(of('路'), np.where(stone, (lamp * 2.1 + top * (.10 + .75 * gl(1750, 1800, 1000, 420) + .30 * gl(2100, 1450, 500, 200))) * slab_, .0), w)
    alb = np.select([near('皮_头'), near('皮_手'), of('巾'), of('衣'), of('裤'), of('靴')], [.9, .8, 1.0, .20, .12, .14], .08); w = np.where(man, lg(L['火'] * alb, 60) ** 1.7 * 1.5 + alb ** .5 * (.34 * np.clip(S.n @ np.float32([-.80, -.45, .35]), 0, 1) ** 2.5 + .10), w); w = np.where(near('皮_头'), .16 + 1.05 * np.clip(S.n @ np.float32([.52, -.80, .30]), 0, 1) ** 1.8, w); w = np.where(of('巾'), np.maximum(w, .22 + .62 * np.clip(S.n @ np.float32([.60, -.70, .35]), 0, 1) ** 1.5), w)
    w = np.where(of('屋里'), w * .3, w); w = np.where(near('玻璃_窗左二'), .40 + .3 * lamp + .10 * gl(1590, 1180, 90, 260), w); w = np.where(near('玻璃_窗右一'), .03 + .24 * gl(3500, 1080, 150, 330), w); w = np.where(near('牌_牌面'), .50 + .5 * lamp, w); w = np.where(of('字'), .0, w); w = np.where(of('金'), .16 + .75 * np.clip(S.n @ np.float32([-.35, -.75, .55]), 0, 1) ** 2, w); w = np.where(face_, .06 + 1.25 * np.maximum(lum(D), .72 * D[..., 0]) ** .9, w); w = np.where(of('叶'), w * .55, w)
    hz = gl(2230, 800, 420, 520); w = np.where(sky, .012 + .07 * hz, w); tw = of('塔'); l_ = np.clip(S.n @ np.float32([-.80, -.55, .22]), 0, 1); w = np.where(tw, (.05 + .85 * l_) * ss(1040, 420, yy) * (.55 + .45 * ss(760, 160, yy)), w); w = np.where(near('塔窗'), .0, w); w = np.where(S.hit & (S.far > 28) & ~tw & ~near('塔窗'), .02 + .16 * hz * L['天'] / .3, w); w = np.where(S.pool, np.where(sky, .10 * ~near_tub, w * 1.15), w); w = w + (.20 * gl(lx, ly, 120, 130) + .10 * gl(lx, ly, 330, 320)) * ~man
    w = np.maximum(w - .030, 0) * 1.04; w = np.where(glass, np.clip(.30 + 1.1 * lum(GLASS), 0, 1.2) * (1 - LEAD), w); w = np.where(near('铁_灯'), .0, w); return np.maximum(w, blur(near('亮').astype(np.float32), 3) * 1.2)
def soften(w):          # 边化掉：离眼睛该看的地方越远、越暗，糊得越厉害
    w = np.clip(w, 0, 1.3); eye = np.clip(gl(fx, fy + 60, 300, 300) + .9 * gl(lx - 40, ly, 360, 330) + .9 * gl(1935, 985, 150, 240) + .75 * gl(2560, 1600, 620, 380) + .9 * gl(2320, 420, 300, 420) + .8 * gl(900, 1050, 420, 560) + .9 * gl(1700, 1800, 1000, 420), 0, 1); eye = np.where(near('铁_灯', '金_', '彩_') | face_, 1, eye); B = [w, blur(w, 2.5), blur(w, 6), blur(w, 14)]; dark = 1 - ss(.03, .40, blur(w, 10)); lv = np.clip((1 - eye) * (.75 + 1.25 * dark), 0, 2.9); lv = np.where(sky, 0, lv); o = np.zeros_like(w)
    for i, b in enumerate(B): o += b * np.clip(1 - np.abs(lv - i), 0, 1)
    w = o + .50 * (o - blur(o, 24)) * ss(.0, .25, o) + .20 * (o - blur(o, 90)); E = []
    for s in (-1, 1): E += [(bend(f([(s * .014, -.0965, 1.6400), (s * .030, -.0945, 1.6465), (s * .049, -.078, 1.6400)])), 2.0), (bend(f([(s * .018, -.0940, 1.6215), (s * .031, -.0955, 1.6250), (s * .046, -.0820, 1.6205)])), 2.6)]
    E += [(bend(f([(-.010, -.1080, 1.5945), (.002, -.1130, 1.5925), (.012, -.1080, 1.5950)])), 1.4), (bend(f([(-.022, -.0980, 1.5680), (0, -.1035, 1.5670), (.022, -.0980, 1.5680)])), 1.7)]; return np.clip(w * (1 - .80 * blur(draw(E), 1.0)), 0, 1), eye
paper = keep('黑_纸', lambda: flat(.60 * np.sin(2 * np.pi * (yy + 1.3 * noise(120, 11) + .6 * noise(14, 12)) / 6.0) + .85 * noise(4.4, 13) + .55 * noise(2.3, 14) + .25 * noise(40, 15)))
def marks(): D = S.flow(); D[of('灰泥', '牌')] = (0, 1); return .55 * strokes(blur(D, 1.5), 34, 21, 3.2) + .55 * strokes(np.broadcast_to(np.float32([.62, -.785]), D.shape), 60, 22, 3.6)
def coal(w, eye, fine=0.0, stars=True):          # 炭盖住多少：w 越亮盖得越少，露出来的是纸棱；星星是刮干净的
    mark = keep('黑_笔', marks); k = 1 - w ** .72; k = k + mark * (.13 - .07 * eye) * (4 * k * (1 - k)) ** .7 + .03 * noise(150, 23, 3) * k; s = .30 + .22 * eye + fine; ink = ss(-s, s, (k - .5) * (1 + s) * 1.02 + .5 - paper); ink = ink + (1 - ink) * ss(.86, .985, k); return ink * (1 - star) if stars else ink
cream, black = rgb('efe0bd'), rgb('0d0b0c'); chalk = cream * (1 + .035 * noise(8, 31, 2) + .03 * noise(300, 32, 2))[..., None]; pit = black * (1 + .25 * noise(5, 33))[..., None]

# ---------- 三、三种拼法 ----------
def by_none(): w, eye = soften(rub()); return chalk + (pit - chalk) * (coal(w, eye) * .997)[..., None]
OWN = {'石': 'b0a898', '石_阶': 'c4b8a0', '路': '9a8c7c', '土': '6c5a48', '木': 'a04428', '木_板窗': '2f7a68', '木_窗': '2f7a68', '木_凳': 'b88448', '木_桶': '8c6038', '木_椽': '8c3a24', '木_檐': '7c3422', '瓦': '50525c', '玻璃': 'ffd070', '铁': '3c3430', '布': '4f7ca0', '麻': 'dcc498', '皮': 'f4c8a0', '发': '3a2418', '衣': 'b02a1c', '裤': '46587c', '靴': '4a3224', '巾': 'f6ead0', '树皮': '8c6448', '叶': '7c9a4c', '屋里': '40241a', '牌': '1c3f9c', '字': 'f4c04c', '金': 'e8a83c', '陶': 'c0603a', '塔': '8c94a8', '亮': 'fff0c0', '水': '3a4a5a', '灰泥': 'd8b890'}
def own():
    """每样东西自己的颜色。"""
    T = np.ones((256, 3), np.float32) * .3
    for i, n in enumerate(S.names): T[i] = rgb(next(OWN[k] for k in (n[:4], n[:3], n.split('_')[0]) if k in OWN)) if n.split('_')[0] != '彩' else 1
    c = T[np.where(S.hit, S.kind, 255)]; r = per(S.id, 5, 3); m = of('路'); c[m] = (hexes('a08c70 7e8890 ac9068 868c84 b49c74 94806e')[(r[m, 0] * 5.99).astype(int)]); c = c * np.clip(1 + 1.6 * (S.tone - 1), .5, 1.6)[..., None]; m = of('石'); c[m] *= (.8 + .4 * r[m, 1])[:, None]; m = of('叶'); c[m] = hexes('5c8a44 8aa04a b09a3c 6c9a5c')[(r[m, 0] * 3.99).astype(int)]; c = np.where(wall[..., None], mural * 1.25, c); return np.where(face_[..., None], D * 1.3, c)
def touch():
    """近看才有的东西：粉笔道子、石头的麻面和磨亮的边、木纹、衣褶。乘在颜色上。"""
    mark = keep('黑_笔', marks); d1 = away(border(np.where(of('叶'), 0, S.id))); key = blur(np.clip(S.n @ np.float32([-.40, -.62, .67]), 0, 1), 1.6); fold = blur(key, 2.5) - blur(key, 14); f_ = 1 + np.where(wall, .11, .24) * mark; rock = of('石', '路'); f_ = np.where(rock, f_ * (1 + .22 * noise(30, 61, 3) + .20 * noise(6, 62, 2) - .30 * ss(.9, 1.6, noise(5, 63)) + .30 * np.exp(-((d1 - 5) / 3.5) ** 2) - .45 * np.exp(-d1 / 1.8)), f_); wood = of('木', '树皮'); f_ = np.where(wood, f_ * (1 - .34 * ss(.55, .95, np.sin(S.uv[..., 1] * 190 + 2.4 * noise(90, 64, 3)) * .5 + .5) * ss(22, 7, S.far) + .16 * np.exp(-((d1 - 4) / 3) ** 2)), f_); return np.where(of('衣', '巾', '裤', '布', '麻', '靴'), f_ * np.clip(1 + 5.5 * fold, .30, 1.7) * (.62 + .55 * key), f_)
def by_light():
    hot = lg(L['火'], 60) ** 1.6 * bars_ * (.05 + .95 * gl(1480, 1150, 1500, 1050)); hot = np.where(near('牌', '金', '字_'), np.maximum(hot, .42), hot); hot = np.where(S.pool & ~sky, hot * .85, hot) * ~sky * ~glass; hot = blur(hot.astype(np.float32), 1.2); w, eye = soften(rub()); c = own(); tint = np.stack([np.interp(hot, (0, .15, .40, .75, 1.1), v) for v in ((1.0, 1.0, 1.0, 1.0, 1.0), (.46, .56, .72, .84, .93), (.18, .26, .42, .62, .80))], -1).astype(np.float32); grit = .5 - paper
    dust = chalk + (np.clip(c * tint * 2.2, 0, 1) - chalk) * (.85 * ss(.03, .15, hot))[..., None]; img = dust + (pit - dust) * (coal(w * (1 - .35 * ss(.05, .2, hot)), eye) * .997)[..., None]          # 快照不到的地方，粉还是粉，颜色已经沾上一点
    form = np.where(near('衣_'), .80, np.where(man, 1.35, 1.0)) * np.where(near('铁_灯'), .10, 1); col = c * tint * ((.05 + 2.6 * hot ** 1.25) * form * touch() * (1 + (.34 - .26 * eye) * grit + .05 * noise(60, 34, 2)))[..., None]; col = np.where(near('皮_头')[..., None], c * tint * (.25 + 1.1 * np.clip(S.n @ np.float32([.52, -.80, .30]), 0, 1) ** 1.5)[..., None], col); col = 1 - np.exp(-1.55 * np.maximum(col, 0)); col = jewel(col) * np.where(near('牌', '金', '字_')[..., None], np.float32([1.0, .90, .74]), 1); t = ss(-.10, .10, (hot - .13) * 1.5 + .30 * grit); img = mix(img, col, t)
    img = img * (1 - .75 * blur(draw(face()), .8) * near('皮_头'))[..., None]; img = np.where(glass[..., None], GLASS * np.float32([1.5, 1.25, .95]) * (1 - .97 * LEAD)[..., None], img); return shine(img, .9)
def shine(img, a, air='ffb860'):          # 灯苗，和它周围一圈亮
    rr_ = np.hypot(xx - lx, yy - ly - 4); fl = lambda dx, dy, w, h: ss(1.05, .75, np.hypot((xx - lx - dx) / (w * np.clip(.30 + .9 * ss(-h, h * .75, yy - ly - dy), .05, 1.2)), (yy - ly - dy) / h)); m = ~near('铁_灯') | (rr_ < 22); img = mix(img, rgb('ffd27a') * 1.2, fl(0, 0, 12, 36) * m); img = mix(img, rgb('fffbe8') * 1.4, fl(0, 6, 7, 24) * m); hot = np.where(glass[..., None], img, 0); return img + a * (.45 * blur(hot, 22) + .60 * blur(hot, 70)) + a * rgb(air) * (.10 * gl(lx, ly, 210, 210) + .035 * gl(lx, ly, 520, 480))[..., None]
def jewel(img):          # 招牌：珐琅的龙，蓝底金字，金边。珐琅和金都有亮面，看得出是硬的
    n = S.n; v_ = np.float32(cam.EYE) - P; v_ /= np.linalg.norm(v_, axis=-1, keepdims=True); l_ = np.float32(q) - P; l_ /= np.linalg.norm(l_, axis=-1, keepdims=True); h_ = v_ + l_; h_ /= np.linalg.norm(h_, axis=-1, keepdims=True); gloss = np.clip((n * h_).sum(-1), 0, 1) ** 40; sheen = np.clip(n @ np.float32([-.45, -.62, .64]), 0, 1) ** 6
    img = np.where(face_[..., None], D * 1.35 + .10 * gloss[..., None], img); gold = rgb('d99a34') * (.18 + 1.0 * np.clip(n @ np.float32([-.30, -.72, .60]), 0, 1) ** 1.6 + .5 * lamp)[..., None] + rgb('fff0c0') * (.7 * sheen + .6 * gloss)[..., None]; img = np.where(of('金')[..., None], gold, img); img = np.where(near('牌_牌面')[..., None], rgb('1c3f9c') * (1.0 + .12 * noise(3, 51) + .12 * noise(9, 52, 2))[..., None] + .15 * gloss[..., None], img); return np.where(of('字')[..., None], rgb('f0b848') * 1.1, img)
def by_thing():
    w, eye = soften(rub()); img = chalk + (pit - chalk) * (coal(w, eye, 0.0, False) * .997)[..., None]; grain = .5 * noise(3, 51) + .5 * noise(9, 52, 2)
    v = np.clip(yy / 900, 0, 1); blue = np.stack([np.interp(np.where(S.pool, .55, v), np.linspace(0, 1, 5), x) for x in hexes('060d34 0d1c5c 1c3a92 3f66b4 7f9cc4').T], -1).astype(np.float32) * (1 + .10 * grain + .10 * keep('黑_天', lambda: strokes(np.dstack([np.ones((H, W)), .05 * noise(300, 4)]).astype(np.float32), 130, 5, 3.0)))[..., None]; blue = np.where(near_tub[..., None], blue * .16, blue); img = np.where(sky[..., None], blue, img); img = mix(img, rgb('ffe7a0') * 1.15, star)
    m = mural * (.34 + 1.7 * np.clip(lamp, 0, 1.1))[..., None] * (1 + .05 * grain)[..., None]; img = np.where(wall[..., None], m, img)
    img = jewel(img)
    img = np.where(glass[..., None], GLASS * 1.35 * (1 - .97 * LEAD)[..., None], img); return shine(img, .8, 'c8c0b0')

def by_fire():
    import fire
    def own_(loc): loc = loc.copy(); loc[wall] = (rgb('f4dcb0') * np.clip(PIC, .12, 1.6)[..., None])[wall]; loc[face_] = (rgb('ffe6b8') * (.07 + 1.1 * np.maximum(ss(.0, .10, D[..., 0] - D[..., 2]), ss(.35, .6, lum(D))))[..., None])[face_]; m = of('路'); loc[m] *= np.clip(1 + 2.2 * (S.tone[m] - 1), .5, 1.6)[:, None]; return loc
    out = fire.paint(S, own_, star, 176, gl(2330, 420, 520, 560)); g = noise(3.2, 11); v = np.clip(.52 + .62 * lum(GLASS) + .05 * g, 0, 1); R = hexes('641c18 a03416 d8661e f2a044 fad692 fff6d8'); i = np.clip(v * 5, 0, 4.999); k = i.astype(int); c = R[k] + (R[k + 1] - R[k]) * ss(.3, .7, i - k)[..., None]; out = np.where(near('铁_灯')[..., None], rgb('2a120a') * (.5 + 1.2 * np.clip(S.n @ np.float32([-.4, -.6, .6]), 0, 1))[..., None], out); return shine(np.where(glass[..., None], c * (1 - .97 * LEAD)[..., None], out), .7)


if __name__ == '__main__':
    for a in sys.argv[1:]:
        if a == '黑': save(by_none(), '拼_黑')
        if a == '光': save(by_light(), '拼_光')
        if a == '物': save(by_thing(), '拼_物')
        if a == '火': save(by_fire(), '拼_火')
