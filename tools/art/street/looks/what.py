"""画面像什么做的：同一条街、同一条规矩（颜色归火管，火照不到的地方是黑底），换四种做法。会动的画就是 mix.py 的“光”。
  模   能走进去的手工模型（料是 ../real.py 算的“模”）
  影   动画电影
  真   真实的世界，只是颜色归火管（料是 ../real.py 算的“真”）
  新   没见过的：黑地方是画，火一照就成了真东西
用法：STREET_WORK=~/work/street_mix what.py 模|影|真|新"""
from mix import *
import fresco
GREY = np.float32([1.0, .985, .95]); e = np.maximum(L['火'], 0); gap = np.linalg.norm(P - np.float32(q), axis=-1)          # e：灯照到这儿有多亮（白东西上）；gap：离灯几米
def layer(n): k = np.load(f'{WORK}/层/料_{n}.npy').astype(np.float32); return cv2.resize(np.maximum(k, 0), (W, H), interpolation=cv2.INTER_CUBIC).clip(0)
def fill(n): out = np.zeros((H, W, 3), np.float32); k = np.maximum(np.load(f'{WORK}/层/料_{n}_补.npy').astype(np.float32)[..., :3], 0); out[960:1760, 1080:1440] = cv2.resize(k, (360, 800), interpolation=cv2.INTER_CUBIC).clip(0); return out          # 只算了门口那个人那一块
star0 = ss(sz + 1, sz - 1, rr) * ss(.0, .10, b) * ~near_tub * (~S.pool | sky)          # 星星，不管前头有没有东西挡着
who = man & ~of('树皮')          # 门口那个人（mix 里那份把树皮也算进去了）
def film_(x, k): return 1 - np.exp(-k * np.maximum(x, 0))          # 亮到头慢慢压住，不死白
def crisp(a, s=1.6, k=.6): return np.maximum(a + k * (a - cv2.GaussianBlur(a, (0, 0), s)), 0)          # 1920 放大到 4K，细处提一提
def air():
    """空气里的火光：从镜头看出去的每一条线上，被照亮的有多少。"""
    x, z = ((xx + .5) / 2 - 960) / cam.F, (540 + cam.SHIFT[1] * 1920 - (yy + .5) / 2) / cam.F; z = np.where(S.pool, -z, z); k = np.sqrt(1 + x * x + z * z); ez = -.028 - cam.EYE[2]; ez = np.where(S.pool, ez, cam.EYE[2]); s = ((q[0] - cam.EYE[0]) * (x * c_ + s_) + (q[1] - cam.EYE[1]) * (c_ - x * s_) + (q[2] - ez) * z) / k; h = np.sqrt(np.maximum((q[0] - cam.EYE[0]) ** 2 + (q[1] - cam.EYE[1]) ** 2 + (q[2] - ez) ** 2 - s * s, 1e-4)); far = np.minimum(S.far, 40); return ((np.arctan((far - s) / h) + np.arctan(s / h)) / (h + .05)).astype(np.float32)
def bloom(img, a=.10): hi = np.maximum(img - .75, 0); return img + a * (blur(hi, 12) * 1.2 + blur(hi, 40) + blur(hi, 120) * .8)
def features(img, k=.72): return img * (1 - k * blur(draw(face()), .8) * near('皮_头'))[..., None]


def ruled(a, b, e_=e, lo=.004, hi=.045, gap=gap):
    """颜色归火管。a 是火那一层：离灯近，墙上弹回来的一点光也算火光，留颜色；越远越淡，到头就没颜色了。b 是月光那一层，只留明暗，压到只剩几处亮的。"""
    k = blur(e_, 3); reach = ss(lo, hi, k) * np.where(sky, 0, np.exp(-np.maximum(gap - 2.3, 0) / .9)); reach = blur(reach.astype(np.float32), 2); g_ = lum(a)[..., None]; a = (g_ + (a - g_) * (1.08 * reach)[..., None]) * (.10 + .90 * ss(.0, .06, k) * np.exp(-np.maximum(gap - 2.2, 0) / .50))[..., None]
    b = lum(b); b = .60 * ss(.012, .20, b) ** 1.5 * (b + .02) / .20; return a, b * (.35 + .65 * ss(0, 800, xx)) * (.24 + .76 * gl(2620, 1580, 660, 420) + .55 * gl(2330, 480, 260, 460) + .30 * gl(1850, 1850, 850, 330))          # 月光从房子缝里漏下来，只落在几处
def real_fire(): a = layer('真_火'); return crisp(mix(a, lum(a)[..., None] * np.float32([1.30, .94, .68]), blur(near('皮_头').astype(np.float32), 2) * .60))          # 皮肤透光，明暗交界处会泛红，收一收
def by_real():
    a, b = ruled(real_fire(), crisp(layer('真_月'))); far = np.minimum(S.far, 400); b = np.where(sky, 0, b * np.exp(-np.maximum(far - 8, 0) / 160)); f_ = fill('真') * np.float32([1.10, .96, .80]); img = film_(a * 9.0 + (b * .50)[..., None] * GREY + f_ * 7.0, 1.0)
    img = np.where(sky[..., None], (.0016 + .0085 * gl(2330, 760, 620, 620) * (1 + .25 * noise(420, 3, 4)))[..., None] * GREY, img); img = img + (blur(star, 1.0) * .85 + blur(star, 5) * .5)[..., None] * GREY; return shine_real(features(img, .62))
def shine_real(img, a=1.0): v = air(); return bloom(img + (v * .0105 * a)[..., None] * np.float32([1.0, .66, .32]), .16) * (1 - .22 * ss(.55, 1.15, np.hypot((xx - W / 2) / W * 1.6, (yy - H / 2) / H * 1.5)))[..., None]



# ---------- 动画电影：形状收干净，光有形状，颜色一块一块调过 ----------
def shapes(cell, seed, cut=0.0, soft=.05, o=2, **k): return ss(cut - soft, cut + soft, noise(cell, seed, o, **k))          # 边干净的大色块
def edges():
    """每一块朝着灯的那条边、背着灯的那条边（画在块里头，几个像素宽），还有朝着月亮的边。"""
    I = np.where(of('叶'), 0, S.id); d = away(border(I)); gx, gy = cv2.Sobel(blur(d, 1.2), cv2.CV_32F, 1, 0), cv2.Sobel(blur(d, 1.2), cv2.CV_32F, 0, 1); n = np.hypot(gx, gy) + 1e-3; vx, vy = lx - xx, ly - yy; v = np.hypot(vx, vy) + 1; f = -(gx * vx + gy * vy) / n / v; m = -(gx * -.62 + gy * -.78) / n; return d, f, m
def repainted():
    """墙上那幅画，自己重画过的（../fresco.py）：干净的大色块、一笔一笔的线，旧掉的地方整块整块地掉。"""
    a = (fresco.paint()[..., ::-1].astype(np.float32) / 255) ** 2.2; k = 482.3 * fresco.K; wob = 5 * noise(260, 66, 2); c = look(a, (wx * k + wob), (fresco.METRES[1] - (P[..., 2] - .52)) * k + wob, wall); ground = rgb('d2a468'); old = shapes(300, 67, .62, .02, 4) + shapes(420, 68, .95, .02, 5); c = mix(c, ground, .16 + 0 * e); low = ss(.25, -.05, P[..., 2] - .72 + .10 * noise(200, 69, 3)); return np.where(wall[..., None], mix(c, ground * .86, np.clip(np.maximum(old, low), 0, 1) * .88), 0)
def by_film():
    d, f, m = edges(); wide = np.clip(S.ppm() * .010, 2.2, 7.0); rim = ss(wide + 1.2, wide - .6, d)
    # 火照到多少，分成四档，档和档之间的边是手画的
    x = lg(e, 60) ** 1.25 * np.clip(bars_, .7, 1.1) * np.where(who, 1.12, np.exp(-np.maximum(gap - 2.1, 0) / np.where(of('树皮'), 1.9, .95))); x = blur(np.where(sky, 0, x).astype(np.float32), 1.0); wob = .022 * noise(190, 71, 2) + .006 * noise(40, 72, 2); T = lambda c, w=.018: ss(c - w, c + w, x + wob * ss(.04, .3, x)); t1, t2, t3 = T(.25), T(.44), T(.70, .03); w_ = .010 + .045 * ss(2.2, 3.2, gap); t0 = np.maximum(ss(.115 - w_, .115 + w_, x + wob * ss(.04, .3, x)), .85 * who)
    # 每样东西自己的颜色，细处也是一块块的形状
    c = np.where(wall[..., None], repainted() * 1.15, own()); r = per(S.id, 5, 3); w_ = of('木', '树皮'); g = np.sin(S.uv[..., 1] * np.where(of('树皮'), 60, 120) + 2.6 * noise(130, 64, 2) + r[..., 0] * 40); f_ = 1 - .20 * ss(.55, .70, g) * w_ * ss(24, 9, S.far); rock = of('石', '路'); f_ = f_ * np.where(rock, 1 + .13 * (shapes(70, 61) - .5) - .16 * shapes(26, 62, .95), 1); pl = of('灰泥') & ~wall; f_ = f_ * np.where(pl, 1 + .16 * (shapes(330, 63, .1) - .5) - .20 * shapes(190, 65, 1.05, .03, 3), 1)
    key = np.clip(S.n @ np.float32([-.40, -.62, .67]), 0, 1); fold = blur(key, 5) - blur(key, 22); cl = of('衣', '巾', '裤', '布', '麻', '靴'); f_ = np.where(cl, f_ * (1 - .42 * ss(.015, .035, -fold) + .30 * ss(.02, .04, fold)), f_); l_ = np.clip((S.n * (lambda k: k / np.linalg.norm(k, axis=-1, keepdims=True))(np.float32(q) - P)).sum(-1), 0, 1); c = c * f_[..., None]
    c = np.clip(c, 0, 1); deep = c ** 1.18 * np.float32([.30, .125, .165]); mid = c ** 1.08 * np.float32([.66, .36, .30]); lit = c * np.float32([1.04, .84, .56]); hot = c * np.float32([1.25, 1.10, .80]) + np.float32([.16, .10, .035]); col = mix(mix(mix(deep, mid, t1), lit, t2), hot, t3) * ((.78 + .50 * x / (x + .5) * 1.5) * (.35 + .65 * ss(.06, .24, x)))[..., None]
    col = col * (1 + .55 * rim * ss(.15, .75, f) * ss(.12, .4, x) * (1 + .6 * rock) - .42 * rim * ss(.15, .75, -f))[..., None] + (rim * ss(.35, .85, f) * ss(.22, .55, x) * .10)[..., None] * np.float32([1.0, .72, .38])
    # 火外头：一层一层的黑影子，朝着月亮的边上有一道亮
    far = np.minimum(S.far, 190); z = np.interp(far, (2, 6, 10, 18, 30, 60, 190), (.0022, .0028, .0046, .0085, .015, .024, .055)).astype(np.float32); up = np.clip(S.n[..., 2], 0, 1); mo = np.clip(S.n @ np.float32([-.62, -.52, .59]), 0, 1); tw = of('塔'); moon_ = blur(cv2.medianBlur(L['月'].astype(np.float32), 5), 1.4); hit = np.where(tw, ss(.40, .46, mo) * .6 + ss(.68, .73, mo) * .7, (ss(.24, .30, moon_) * .55 + ss(.52, .58, moon_) * .45) * np.where(near('布_'), .45, 1)); val = np.clip(lum(own()), .04, .5); z = z * (1 + hit * np.where(tw, 3.4, .0) + .55 * ss(.7, .9, up) * of('路', '石')) + np.where(tw, 0, hit * (.010 + .085 * val) * f_) * (1 + .10 * noise(260, 74, 2)); z = np.where(tw, z * ss(1150, 380, yy) + .010, z); z = np.where(near('木_窗右一', '玻璃_窗右一'), z * .55, z); z = z + rim * ss(.25, .8, m) * np.interp(far, (2, 8, 20, 60, 190), (.105, .085, .036, .014, .05)) * ss(.05, .35, L['天']) * np.where(of('叶', '屋里', '玻璃'), .2, np.where(of('瓦'), .38, np.where(who, 1.7, 1))); z = np.where(near('玻璃_'), z * .5, z); z = np.where(S.pool & ~sky, z * 1.3, z); night = z[..., None] * GREY; night = np.where(sky[..., None], (np.interp(yy, (0, 900), (.0030, .0125)).astype(np.float32) * (1 + .22 * shapes(500, 75, 0, .5, 2)))[..., None] * GREY, night)
    skin_ = near('皮_头'); lean = np.clip(S.n @ np.float32([.60, -.72, .34]), 0, 1); col = np.where(skin_[..., None], c * mix(np.float32([.42, .20, .19]) * np.ones_like(c), np.float32([1.12, .88, .62]), ss(.40, .52, blur(lean, 1.5)))  * (.62 + .5 * lean)[..., None], col); t0 = np.where(skin_, 1, t0); img = mix(night, col, t0 * ~sky); jew = near('牌', '金', '字_'); img = np.where(jew[..., None], jewel(img) * (.55 + .75 * t1)[..., None], img); img = img + (blur(star, .8) * .95 + blur(star, 7) * .5)[..., None] * GREY; img = features(img, .62)
    img = np.where(glass[..., None], GLASS * np.float32([1.75, 1.45, 1.10]) * (1 - .98 * LEAD)[..., None], img); v = air(); cone = np.clip(1 - np.abs(np.arctan2(xx - lx, yy - ly - 40)) / 1.25, 0, 1) ** .6 * ss(0, 260, yy - ly); img = img + (v * (.0085 + .0060 * cone))[..., None] * np.float32([1.0, .64, .28])
    r = np.random.default_rng(12); D_ = np.zeros((H, W), np.float32)          # 光里浮着的灰
    for i in range(90): a, b_, s_ = lx + r.normal(0, 300), ly + abs(r.normal(0, 380)) - 60, r.uniform(1.8, 4.6); cv2.circle(D_, (int(a * 16), int(b_ * 16)), int(s_ * 16), float(r.uniform(.10, .42) * np.exp(-np.hypot(a - lx, b_ - ly) / 420)), -1, cv2.LINE_AA, 4)
    D_ = blur(D_, 1.5)
    return bloom(shine(img + D_[..., None] * np.float32([1.0, .80, .48]), .9), .13)


# ---------- 小模型 ----------
def by_model():
    """料是真料的算法，只是全是手做的东西；镜头景深浅。东西歪过、边也糊，所以遮罩用它自己算出来的那一份，不用街上量好的。"""
    q4 = layer('模_火'); full = np.clip(blur(q4[..., 3], 2.5), 0, 1); e_ = lum(layer('模_白')[..., :3]) * 1.05; floor_ = np.linalg.norm(np.float32(cam.EYE) + ray * [1, 1, -1] * (cam.EYE[2] / np.maximum(np.abs(ray[..., 2:]), .02)) - np.float32(q), axis=-1); far_ = blur(cv2.erode(np.where(S.pool, floor_ - .8, np.minimum(gap, 60)).astype(np.float32), np.ones((21, 21), np.uint8)), 5); a, b = ruled(crisp(q4[..., :3]), crisp(layer('模_月')[..., :3]), e_, gap=far_); f_ = fill('模') * np.float32([1.10, .96, .80]); k = strokes(np.dstack([.25 * noise(500, 81), np.ones((H, W))]).astype(np.float32), 90, 82, 5.0); board = (.0026 + .0100 * gl(2330, 700, 900, 700)) * (1 + .28 * k + .30 * noise(260, 83, 3)); img = film_(a * 9.0 + (b * .50)[..., None] * GREY + f_ * 6.0, 1.0) + (board * (1 - full))[..., None] * GREY
    dots = np.zeros((H, W), np.float32); n, lab, st, mid = cv2.connectedComponentsWithStats((star0 > .3).astype(np.uint8))          # 天是一块刷黑的板，星星是扎出来的洞，后头有光；离得远，糊成一个个小圆
    for i in range(1, n): s_ = 4.5 + 1.0 * np.sqrt(st[i, 4]); cv2.circle(dots, (int(mid[i, 0] * 16), int(mid[i, 1] * 16)), int(s_ * 16), 1.0, -1, cv2.LINE_AA, 4)
    gap_ = np.where(S.pool, .5 * ss(.35, .95, blur((S.pool & sky).astype(np.float32), 5)), 1 - full); img = img + ((blur(dots, 1.6) * .42 + blur(dots, 14) * .10) * gap_)[..., None] * np.float32([1.0, .97, .90]); return shine_real(img, .55)


# ---------- 没见过的：黑地方只是粉笔勾的一张画，火一照就成了真东西 ----------
def sketch():
    """黑纸上拿粉笔勾一遍：只勾大形，里头的缝只留眼睛要看的那几处；线有点抖，描了两遍。朝着月亮的面，粉笔侧过来抹一层。"""
    leaf_ = of('叶'); big = np.where(leaf_, 9999, np.where(S.hit, S.kind.astype(np.int32) + 1, 0)); D1 = away(border(big)); D2 = away(border(np.where(of('叶', '布'), 9999, S.id))); far = np.minimum(S.far, 190); w1 = np.interp(far, (2, 6, 14, 40, 190), (1.9, 1.7, 1.1, .7, 1.0)).astype(np.float32); w2 = np.interp(far, (2, 6, 14, 40), (1.0, .8, .45, .2)).astype(np.float32); out = np.zeros((H, W), np.float32)
    look_ = np.clip(gl(1480, 1130, 820, 640) + .85 * gl(2300, 400, 240, 470) + .85 * gl(2620, 1700, 560, 360) + .50 * gl(600, 1820, 230, 250) + .22 * gl(3480, 1130, 260, 300), 0, 1) ** 1.25          # 看的地方下笔重，别处越走越淡，到边上就没画了
    fine = ss(.40, .95, look_ + .30 * noise(260, 113, 2)) * np.where(of('瓦'), ss(.35, 1.1, noise(330, 114, 3)) * .8, np.where(of('路'), .75, 1))
    for k, a in ((0, 1.0), (1, .55)):
        dx, dy = 2.6 * noise(110, 101 + k, 2) + .8 * noise(18, 103 + k), 2.6 * noise(110, 105 + k, 2) + .8 * noise(18, 107 + k); m = lambda z: cv2.remap(z.astype(np.float32), xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); hold = ss(-1.0, .6, noise(150, 109 + k, 2)); out = np.maximum(out, a * np.maximum(ss(w1 + .9, w1 - .7, m(D1)) * (.40 + .60 * hold), .60 * ss(w2 + .8, w2 - .6, m(D2)) * hold * ss(-.4, .5, noise(90, 111 + k, 2)) * ss(60, 12, far) * fine))
    out = np.where(blur(leaf_.astype(np.float32), 8) > .10, out * .16 * ss(-.1, .8, noise(120, 115, 2)), out) * (.03 + 1.05 * look_) * (.58 + .66 * paper)
    moon_ = blur(cv2.medianBlur(L['月'].astype(np.float32), 5), 5); hatch = strokes(np.broadcast_to(np.float32([.80, -.60]), (H, W, 2)).astype(np.float32), 90, 116, 3.4); tone = ss(.12, .55, moon_) * np.where(sky | leaf_, 0, 1) * (.06 + .94 * gl(2660, 1560, 480, 330) + .85 * gl(2330, 480, 220, 420) + .34 * gl(1560, 330, 330, 260) + .40 * gl(2560, 1180, 420, 260)) * np.where(of('瓦'), .4, 1); side = ss(.34, .90, .5 + .34 * (paper - .5) * 2 + .15 * hatch + .50 * (tone - .5)) * ss(.04, .40, tone) * .52
    return np.clip(np.maximum(out, side), 0, 1)
def by_new():
    a, _ = ruled(real_fire(), layer('真_月')); solid_ = shine_real(features(film_(a * 9.0, 1.0), .55)); line = keep('粉笔线', sketch); skin_ = cv2.erode(near('皮_头').astype(np.uint8), np.ones((9, 9), np.uint8)) > 0; line = np.where(skin_, .70 * blur(draw(face()), .9) * (.58 + .66 * paper), line).astype(np.float32); drawn = mix(pit, chalk, line);          # 脸上只勾眉眼口鼻
    drawn = mix(drawn, chalk, star)
    hot = blur(np.where(sky, 0, lg(e, 60) ** 1.6 * bars_ * np.exp(-np.maximum(gap - 2.1, 0) / .75) * 1.05).astype(np.float32), 1.2); t = ss(-.026, .026, (hot - .150) * 1.2 + .042 * noise(120, 91, 4) + .020 * noise(420, 92, 2) + .022 * (.5 - paper)); t = np.where(near('皮_头', '发_'), ss(-6, 6, xx - fx + 5 * noise(70, 95, 2)), t); t = np.where(glass | near('铁_灯', '亮', '铁_灯链'), 1, t * ~sky); lip = np.exp(-((t - .45) / .25) ** 2) * (hot > .05)
    return mix(drawn, solid_, t) * (1 - .55 * lip)[..., None] + (line * t * ss(.62, .20, hot) * .28)[..., None] * cream          # 真东西的边上还留着几根起稿的线


if __name__ == '__main__':
    for a in sys.argv[1:]: save({'模': by_model, '影': by_film, '真': by_real, '新': by_new}[a](), f'像_{a}')
