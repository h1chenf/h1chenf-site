"""黑底：整张先涂黑，再一点点擦亮。只有黑和纸的颜色，边化在黑里；近看是炭精笔蹭在有纹的纸上。
用法：black.py"""
from common import *
S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); near = lambda *q: S.named(*q); L = {k: v[..., :3].mean(-1) for k, v in S.light.items()}; sky = ~S.hit; f = head(); fx, fy = f([(0, -.1, 1.6)])[0]
gl = lambda x, y, a, b: np.exp(-(((xx - x) / a) ** 2 + ((yy - y) / b) ** 2))

# ---------- 一、哪儿擦亮 ----------
lg = lambda a, k: np.log1p(k * np.maximum(a, 0)) / np.log1p(k); out_ = .42 + .58 * np.clip(1.18 * gl(1720, 1160, 1500, 900), 0, 1); lamp = lg(L['灯'], 90) ** 1.75 * out_
top = np.clip(L['天'] / .62, 0, 1.2) * ss(.25, 1.0, S.n[..., 2]) * np.exp(-np.minimum(S.far, 60) / 20); moon = top * (.05 + .46 * gl(2560, 1580, 560, 330) + .10 * gl(1900, 1700, 900, 420) + .24 * gl(1150, 400, 700, 300)) + .26 * np.clip(S.n @ np.float32([-.75, -.35, .55]), 0, 1) ** 1.5 * near('麻_袋', '车', '树皮')
man = near('皮_', '巾_', '衣_', '裤_', '靴_', '发_'); rim = np.clip(S.n @ np.float32([.74, -.58, .34]), 0, 1) ** 1.5; side = ss(-60, 70, xx - fx - .02 * (yy - fy)); body = np.select([near('皮_头'), near('皮_手'), S.of('巾'), S.of('衣'), S.of('裤'), S.of('靴')], [1.0, .95, .80, .34, .20, .26], .16)
w = lamp + moon; w = np.where(man, (rim * body * (.35 + .65 * side) + .12 * body) * 1.15 + lamp * .30, w); w = np.where(near('皮_头'), .16 + 1.05 * np.clip(S.n @ np.float32([.52, -.80, .30]), 0, 1) ** 1.8, w); w = np.where(S.of('屋里'), w * .3, w); w = np.where(near('玻璃_窗左二'), .46 + .3 * lamp + .10 * gl(1590, 1180, 90, 260), w)
w = np.where(near('玻璃_窗右一'), .05 + .26 * gl(3500, 1080, 150, 330), w); w = np.where(S.of('牌'), .34 + .34 * lamp + .10 * ss(1960, 1860, xx), w); w = np.where(S.of('字'), .02, w); w = np.where(S.of('叶'), w * .55, w)
hz = gl(2230, 800, 420, 520); st = keep('黑_天', lambda: strokes(np.dstack([np.ones((H, W)), .05 * noise(300, 4)]).astype(np.float32), 130, 5, 3.0)); w = np.where(sky, .045 + .10 * hz + .035 * st * (.4 + hz), w)
tw = S.of('塔'); lx = np.clip(S.n @ np.float32([-.80, -.55, .22]), 0, 1); w = np.where(tw, (.05 + .72 * lx) * ss(980, 300, yy) * (.55 + .45 * ss(700, 120, yy)), w); w = np.where(near('塔窗'), .02, w); w = np.where(S.hit & (S.far > 28) & ~tw, .03 + .22 * hz * L['天'] / .5, w)
wet = S.pool; w = np.where(wet, np.where(sky, .34, w * 1.25 + .01), w); hot = blur(near('亮', '玻璃_灯').astype(np.float32), 3); w = np.maximum(w, hot * 1.2); w += .30 * gl(1548, 922, 110, 100) + .14 * gl(1548, 922, 300, 280)

# ---------- 二、边化掉：离眼睛该看的地方越远、越暗，糊得越厉害 ----------
w = np.clip(w, 0, 1.3); eye = np.clip(gl(fx, fy + 60, 300, 300) + .9 * gl(1560, 930, 300, 240) + .9 * gl(1935, 975, 130, 200) + .75 * gl(2560, 1600, 620, 380) + .5 * gl(2320, 420, 260, 420), 0, 1); B = [w, blur(w, 2.5), blur(w, 6), blur(w, 14)]; dark = 1 - ss(.03, .40, blur(w, 10)); lv = np.clip((1 - eye) * (.75 + 1.25 * dark), 0, 2.9); out = np.zeros_like(w)
for i, b in enumerate(B): out += b * np.clip(1 - np.abs(lv - i), 0, 1)
w = out + .50 * (out - blur(out, 24)) * ss(.0, .25, out) + .20 * (out - blur(out, 90))          # 亮的旁边压暗一点，暗的旁边提亮一点（修拉那样）
E_ = []
for q in (-1, 1): E_ += [(bend(f([(q * .014, -.0965, 1.6400), (q * .030, -.0945, 1.6465), (q * .049, -.078, 1.6400)])), 2.0), (bend(f([(q * .018, -.0940, 1.6215), (q * .031, -.0955, 1.6250), (q * .046, -.0820, 1.6205)])), 2.6)]
E_ += [(bend(f([(-.010, -.1080, 1.5945), (.002, -.1130, 1.5925), (.012, -.1080, 1.5950)])), 1.4), (bend(f([(-.022, -.0980, 1.5680), (0, -.1035, 1.5670), (.022, -.0980, 1.5680)])), 1.7)]
w = w * (1 - .80 * blur(draw(E_), 1.0)); w = np.clip(w, 0, 1); say('亮处好了', w.mean().round(3))

# ---------- 三、纸和炭 ----------
paper = keep('黑_纸', lambda: flat(.60 * np.sin(2 * np.pi * (yy + 1.3 * noise(120, 11) + .6 * noise(14, 12)) / 6.0) + .85 * noise(4.4, 13) + .55 * noise(2.3, 14) + .25 * noise(40, 15)))
def marks(): D = S.flow(); D[S.of('灰泥', '牌')] = (0, 1); return .55 * strokes(blur(D, 1.5), 34, 21, 3.2) + .55 * strokes(np.broadcast_to(np.float32([.62, -.785]), D.shape), 60, 22, 3.6)
mark = keep('黑_笔', marks); k = 1 - w ** .72; k = k + mark * (.13 - .07 * eye) * (4 * k * (1 - k)) ** .7 + .03 * noise(150, 23, 3) * k; q = .30 + .22 * eye; ink = ss(-q, q, (k - .5) * (1 + q) * 1.02 + .5 - paper); deep = ss(.86, .985, k); ink = ink + (1 - ink) * deep
cream, coal = rgb('efe0bd'), rgb('0d0b0c'); tone = cream * (1 + .035 * noise(8, 31, 2) + .03 * noise(300, 32, 2))[..., None]; img = tone + (coal * (1 + .25 * noise(5, 33))[..., None] - tone) * (ink * .997)[..., None]; save(img, '黑底')
