"""开局小镇的远处：天、烛塔、压在塔身前头的山、廊子外头的雾、桥底下的水。全是手定的明暗，拿炭笔一笔一笔擦出来，不靠模型。
烛塔大得一屏装不下：抬头只看得见身子，针眼和那一点火在画面顶上头；低头，桥底下的水里正好照着它们。
用法：sky.py      出 FIGHT_WORK/镇/远.npy，和一张只有远处的图 画/远.png"""
import cam, layers
import os, sys; sys.path[1:1] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor')]
from hand import *
HORIZON = 742                                         # 眼睛平视的那一行；水里照出来的，就是以它为轴翻下去
FIRE, TALL, WIDE = (2034, -430), 6000, 3.55           # 塔火在画面外头的哪儿（人的正上头）；整座塔要是全画出来有多少像素高；身子比小镇模型里那座宽几倍
COLD, INK = rgb('bccbd6'), rgb('07090d')              # 这一屏的粉笔和纸：偏冷的灰白，偏冷的黑


# ---------- 塔 ----------
def shaft(row):
    """塔身在画面上某一行：当中在哪、半边多宽、针眼半边多宽（没到针眼是 0）、在塔的几成高。针眼是一条两头尖的长缝，火悬在当中。"""
    t = np.clip(.842 - (np.asarray(row, np.float32) - FIRE[1]) / TALL, 0, 1); lean = lambda t: .085 * t + .035 * t * t; u = (np.asarray(row, np.float32) - FIRE[1]) / 232; r = np.interp(t, (0, .4, .60, .69, .775, .80, .86, .925, .96, 1), (.058, .034, .0246, .0232, .0220, .0212, .0170, .0190, .010, 0)) * WIDE
    return FIRE[0] + (lean(t) - lean(.842)) * TALL, r * TALL, 70 * np.clip(1 - u * u, 0, 1) ** .85, t
_c, _r = shaft(np.arange(-400, H + 400))[:2]; mid_ = lambda q: np.interp(q, np.arange(-400, H + 400), _c); half = lambda q: np.interp(q, np.arange(-400, H + 400), _r)
def on_shaft(q, o, l):          # 顺着塔身的一笔：当中在哪一行、横着在几成（-1 左边 1 右边）、多长
    a, b = q - l / 2, q + l / 2; return np.c_[mid_(a) + o * half(a), a, mid_(b) + o * half(b), b]
ROUND = ((-1, -.965, -.86, -.55, -.10, .30, .62, .86, .97, 1), (1.08, 1.16, 1.0, .86, .62, .40, .24, .19, .30, .34))          # 圆柱横着看过去的明暗：左边迎着光，右边沉下去，最右边又回来一点点
def tower(m):
    """塔身：一根实心的白石头柱子。光从左后头来，右边沉得比天还黑，边是利的。"""
    g = np.random.default_rng(12); y = yy[:, :1]; c = mid_(y) + 1.8 * noise(90, 71, w=1); r = half(y); v = (xx - c) / r; body = ss(1 + 1.5 / r, 1 - 1.5 / r, np.abs(v)); form = np.interp(v, *ROUND); low = ss(600, 270, yy); top = .305 * (.80 + .20 * ss(-100, 120, yy)); val = (top * form).astype(np.float32)
    k = 900; q, o = g.uniform(-40, 560, k), g.uniform(-.99, .99, k); f = np.interp(o, *ROUND); val = chalk(val, on_shaft(q, o, g.uniform(90, 560, k)), v=.305 * f * g.uniform(.72, 1.30, k), on=smooth, wide=g.uniform(4, 26, k), press=.6, soft=.5, alpha=.40, head=.35, tail=.45, streak=.45, cell=3.8)          # 顺着塔身擦
    k = 230; q, o = g.uniform(-20, 560, k), -.97 + 1.1 * g.random(k) ** 1.6; f = np.interp(o, *ROUND); val = chalk(val, on_shaft(q, o, g.uniform(40, 260, k)), v=.42 * f * g.uniform(.8, 1.2, k), wide=g.uniform(2, 7, k), press=g.uniform(.25, .6, k), soft=.26, alpha=.75, head=.3, tail=.45, streak=.4, cell=3.0)          # 迎光那边干擦几道，露出纸纹
    k = 84; q, o = 560 - 420 * g.random(k) ** 1.5, g.uniform(-.88, .80, k); l = g.uniform(80, 420, k); val = chalk(val, on_shaft(q - l / 2, o, l), v=.045, on=smooth, wide=g.uniform(1.6, 6.0, k), press=.75, soft=.4, alpha=np.interp(q, (100, 560), (.30, .80)), head=.70, tail=.05, streak=.3, cell=2.6)          # 往上爬的影痕：下头密，越高越稀，头上收成尖
    for q in (36, 141, 262, 372, 470): s = np.linspace(-1, 1, 90); P = np.c_[mid_(q) + s * half(q), q - .085 * half(q) * (1 - s ** 2) ** .5 + np.cumsum(g.normal(0, .22, 90))]; S, U = cut(P, 74, 12, g, .3); val = chalk(val, S, v=.050, on=smooth, wide=g.uniform(1.6, 3.4, len(S)), press=.75, soft=.3, alpha=.78); S[:, 1::2] += 4.2; val = chalk(val, S, v=.27 * np.interp(U * 2 - 1, *ROUND), on=smooth, wide=1.5, press=.6, soft=.35, alpha=.7)          # 一圈圈石头接缝：往上拱着弯，因为是抬头看
    for i in range(17): q = 6 + 29 * i + g.normal(0, 2.5); x = mid_(q) - .20 * half(q) + g.normal(0, 1.5); u = np.hypot((xx - x) / g.uniform(2.8, 3.9), np.maximum(q - 3 - yy, 0) / 4.0); val = np.where((u < 1) & (yy > q - 7) & (yy < q + g.uniform(5, 9)) & (i not in (4, 9, 10)), .022, val)          # 一列小洞，针脚一样
    return m + (np.maximum(val, m * .55) - m) * body * low
def ring(m, back):
    """绕着塔身的断环，石头的，有厚度：先画塔后头那半圈，塔画完再画前头这半圈。抬头看，所以前头那半圈往上拱。"""
    q = 236; cx, R, tilt = mid_(q) + 6, 1.52 * half(q), np.radians(-2.6); a = np.radians(np.arange(-90, 270.5, 1.0)); near = np.sin(a) >= 0; gone = (a > np.radians(14)) & (a < np.radians(64)); ok = (near != back) & ~gone; X, Y = np.cos(a) * R, -np.sin(a) * R * .125; x, y = cx + X * np.cos(tilt) - Y * np.sin(tilt), q + X * np.sin(tilt) + Y * np.cos(tilt); tall = 17 if back else 23; g = np.random.default_rng(61 + back); f = np.interp((xx - cx) / R, (-1, -.5, .4, 1), (1.05, .90, .55, .36)) * (.50 if back else 1)
    for k in np.split(np.arange(len(a)), np.flatnonzero(np.diff(ok.astype(int))) + 1):
        if not ok[k[0]] or len(k) < 4: continue
        torn = lambda j, e: np.c_[x[j] + e * g.uniform(-.3, 1.0, 6), y[j] + np.linspace(-1, 1, 6) * tall]; lip = lambda: tall * (1 + .22 * np.clip(np.interp(np.arange(len(k)), np.arange(0, len(k) + 7, 7), g.normal(-.4, .8, len(np.arange(0, len(k) + 7, 7)))), -1, .3))          # 边上磕掉的豁口、两头的断茬
        deg = np.degrees(a); snap = lambda j: min(abs(deg[j] - 14), abs(deg[j] - 64)) < 2; none = np.zeros((0, 2)); P = np.r_[np.c_[x[k], y[k] - lip()], torn(k[-1], 20) if snap(k[-1]) else none, np.c_[x[k], y[k] + lip()][::-1], torn(k[0], 20)[::-1] if snap(k[0]) else none]; M = np.zeros((H, W), np.uint8); cv2.fillPoly(M, [np.round(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); M = M / np.float32(255); o = np.argsort(x[k]); u = (yy - np.interp(xx[0], x[k][o], y[k][o])[None]) / tall
        val = np.interp(u, (-1.1, -.86, -.74, .42, .52, 1.1), (1.30, 1.20, .74, .60, .20, .13)).astype(np.float32) * f * .29; n_ = 110; o = g.choice(k, n_); z = g.uniform(-.9, .4, n_); val = chalk(val, np.c_[x[o] - 26, y[o] + z * tall, x[o] + 26, y[o] + z * tall], v=.29 * g.uniform(.35, 1.1, n_) * np.interp(x[o], (cx - R, cx + R), (.95, .4)) * (.5 if back else 1), wide=g.uniform(1.5, 4, n_), press=.45, soft=.3, alpha=.45, streak=.4); m = m + (val - m) * M * (.80 if back else 1)          # 朝外一面、底下一道暗的厚边
        for j in k[g.integers(6, max(len(k) - 6, 7), 3)]: c = np.c_[x[j] + np.cumsum(g.normal(0, 3, 6)), y[j] + np.linspace(-1, .5, 6) * tall]; m = m + (.040 - m) * draw([(c, 1.6)]) * .8          # 几道裂纹
        if not back: m = m * (1 - .45 * cv2.GaussianBlur(np.roll(M, 34, 0), (0, 0), 7) * (1 - M) * ss(half(q), half(q) - 8, np.abs(xx - mid_(yy[:, :1]))))          # 环在塔身上压的一道暗
    return m
def threads(m):
    """塔上牵出来的线，绷直了，缝到山头上。"""
    L = [((1600, -60), (203, 344), 1.3), ((2300, -140), (3900, 190), 1.0)]; a = draw([(np.float32([p, q]), np.float32([r * 1.5, r])) for p, q, r in L]); return m + (np.maximum(m * 1.4, .105) - m) * a * (.55 + .35 * noise(90, 73))


# ---------- 山、天、雾 ----------
def rough1(c, s): return cv2.resize(np.random.default_rng(s).standard_normal((1, int(W / c) + 3)).astype(np.float32), (W, 1), interpolation=cv2.INTER_CUBIC)[0]
def crest(P, base, seed):
    """一排喀斯特的峰。P：(中间在哪, 半宽, 峰顶在哪一行)。返回每一列山顶在哪一行。"""
    x = np.arange(W, dtype=np.float32); y = np.full(W, base, np.float32); g = np.random.default_rng(seed); x = x + 9 * rough1(70, seed + 5)
    for c, a, top in P:
        for k in range(7): q = 0 if k == 0 else g.uniform(.08, .60); s = 0 if k == 0 else g.uniform(-.95, .95); w = a * (g.uniform(.36, .50) if k == 0 else g.uniform(.22, .60)); t = np.clip(np.abs(x - c - s * a) / w, 0, 1); y = np.minimum(y, base - (base - top) * (1 - q) * (1 - t ** g.uniform(1.4, 2.8)) ** g.uniform(.6, 1.1))
    return y + (7 * rough1(52, seed) + 5 * rough1(21, seed + 1) + 3.5 * rough1(9, seed + 2) + 2.4 * rough1(4, seed + 3)) * (y < base - 5)
def sweep(m, k, v, seed, box, long, wide, tilt=0.0, al=.45, on=None, press=.55, soft=.55):
    """大笔横着抹。v：每个像素该多亮；box：在哪一块里抹。"""
    g = np.random.default_rng(seed); x, y = g.uniform(box[0], box[2], k), g.uniform(box[1], box[3], k); q = v[np.clip(y, 0, H - 1).astype(int), np.clip(x, 0, W - 1).astype(int)]; return chalk(m, mid(x, y, g.uniform(*long, k), np.radians(tilt + g.normal(0, 5, k))), v=q * g.uniform(.62, 1.40, k), on=smooth if on is None else on, bend=g.uniform(-50, 50, k), wide=g.uniform(*wide, k), press=press, soft=soft, alpha=al, head=.42, tail=.45, streak=.42, cell=g.uniform(5, 11, k), seed=3.0)
def heaven():
    """天：上头是压下来的云底，只有塔背后那一片透一点白；廊子外头是一片雾，人就站在这片雾前头。"""
    glow = .010 + .070 * gl(1900, 360, 1150, 270) + .022 * gl(250, 430, 700, 230); glow = glow * (.46 + .54 * ss(-160, 330, yy)) + .010; low = .39 * gl(1960, 1300, 760, 280) + .15 * gl(1960, 1330, 1450, 320) + .040 * gl(1960, 1150, 2300, 420) + .050 * gl(330, 1330, 560, 220) + .035 * gl(3520, 1290, 240, 220); v = (glow * ss(900, 620, yy) + low * ss(640, 960, yy) + .012).astype(np.float32)
    m = sweep(v.copy(), 210, v, 5, (-200, -40, 4040, 640), (420, 1500), (26, 90), -5); m = sweep(m, 130, v, 6, (300, 900, 3700, 1500), (380, 1200), (24, 84), -2, .36); m = sweep(m, 200, v * 1.10, 7, (-100, 0, 3900, 620), (200, 800), (8, 40), -6, .42, paper, .42, .34); return m, v
def hills(m, v):
    """山：压在塔身前头。最高的一座也只到塔的膝盖，一座山没有塔身宽。"""
    for P, base, dark, seed, k in (([(230, 230, 398), (590, 170, 452), (1330, 150, 396), (2140, 90, 338), (2320, 140, 366), (2640, 240, 452)], 780, .60, 21, 90), ([(80, 190, 306), (400, 150, 420), (760, 130, 430), (1130, 130, 404), (1440, 80, 372), (2224, 84, 306), (2372, 70, 372), (3650, 220, 520)], 780, .42, 31, 110)):
        g = np.random.default_rng(seed + 7); top = crest(P, base, seed); c = ss(-2.2, 2.2, yy - top[None] + 1.4 * noise(6, seed + 3)); melt = 1 - .92 * ss(0, 1, (yy - top[None]) / np.maximum(base - 40 - top[None], 60)) ** .9; x = g.uniform(0, W - 1, k * 4); t = top[x.astype(int)]; o = t < base - 70; x, t = x[o], t[o]; n_ = len(x); u = g.uniform(0, .6, n_); rock = chalk(np.full((H, W), .5, np.float32), mid(x, t + u * (base - t), g.uniform(20, 110, n_), np.radians(90 + g.normal(0, 10, n_))), v=np.where(g.random(n_) < .6, .15, .95), on=smooth, wide=g.uniform(2, 9, n_), press=.6, soft=.45, alpha=.55, head=.2, tail=.6, streak=.4, cell=2.6); m = m + (np.maximum(v, .035) * (1 - dark * melt * (1.36 - .72 * rock)) - m) * c * ss(900, 640, yy)
    return m
def cloud(m, v):
    """横在塔腰上的一道云，还有山脚下的雾。"""
    g = np.random.default_rng(19); k = 48; x = g.uniform(1000, 2900, k); y = 300 + g.normal(0, 15, k) - .025 * (x - 1900); m = chalk(m, mid(x, y, g.uniform(260, 760, k), np.radians(-2 + g.normal(0, 1.5, k))), v=.112 * g.uniform(.8, 1.2, k), on=smooth, wide=g.uniform(7, 24, k), press=.6, soft=.55, alpha=.40, head=.45, tail=.5, streak=.35, cell=6.0); k = 46; x = g.uniform(-100, 3900, k); y = 520 + g.normal(0, 40, k); return chalk(m, mid(x, y, g.uniform(300, 900, k), np.radians(-1 + g.normal(0, 2, k))), v=.085 * g.uniform(.7, 1.2, k), on=smooth, wide=g.uniform(14, 44, k), press=.6, soft=.55, alpha=.34, head=.45, tail=.5, streak=.35, cell=7.0)


# ---------- 水 ----------
def water():
    """桥底下的水：黑的，横着一道道。照着天上头那一段：塔的针眼，倒过来的。火另外画（它有颜色）。"""
    g = np.random.default_rng(33); row = 2 * HORIZON - yy[:, 0]; c, r, e, t = (q[:, None] for q in shaft(row)); d = np.clip((yy - 1640) / 520, 0, 1); wob = (3 + 6 * d) * noise(34, 41, stretch=14.0) + (2 + 4 * d) * noise(12, 42, stretch=20.0); v = xx + wob - c; soft_ = 3 + 5 * d; body = ss(r + soft_, r - soft_, np.abs(v)) * (1 - np.where(e > 1, ss(e + soft_, e - soft_, np.abs(v)), 0)); a = .011 + .135 * body * np.interp(v / r, (-1, -.7, 0, .7, 1), (1, .95, .7, .74, .60)) * np.interp(d, (0, 1), (1.0, .66)); q = a.astype(np.float32)
    k = 1100; x, y = g.uniform(1100, 2260, k), g.uniform(1640, 2159, k); z = q[y.astype(int), x.astype(int)]; l = g.uniform(16, 90, k) * np.interp(y, (1640, 2160), (.7, 1.6)); q = chalk(q, np.c_[x - l / 2, y, x + l / 2, y + g.normal(0, .6, k)], v=z * g.uniform(.45, 1.35, k), on=smooth, wide=np.interp(y, (1640, 2160), (1.6, 4.2)) * g.uniform(.6, 1.5, k), press=.62, soft=.35, alpha=.66, head=.35, tail=.4, streak=.3, cell=2.6)
    k = 60; y = 1690 + 470 * g.random(k) ** .8; x = g.uniform(1880, 2240, k); l = g.uniform(60, 260, k) * np.interp(y, (1690, 2160), (.6, 1.3)); q = chalk(q, np.c_[x - l / 2, y, x + l / 2, y + g.normal(0, .8, k)], v=.014, on=smooth, wide=np.interp(y, (1690, 2160), (1.6, 5.0)) * g.uniform(.6, 1.5, k), press=.75, soft=.35, alpha=.75, head=.4, tail=.4, streak=.3, cell=2.6)
    k = 54; x, y = g.uniform(1120, 2220, k), g.uniform(1680, 2159, k); l = g.uniform(60, 240, k); return chalk(q, np.c_[x - l / 2, y, x + l / 2, y + g.normal(0, .8, k)], v=.042, on=smooth, wide=g.uniform(1.0, 2.2, k), press=g.uniform(.3, .6, k), soft=.3, alpha=.7, head=.35, tail=.4)


def backdrop(): m, v = heaven(); say('天'); m = ring(threads(m), True); m = ring(tower(m), False); say('塔'); m = cloud(hills(m, v), v); say('山和云'); return np.where(yy > 1600, water(), m).astype(np.float32)
def tint(w): return INK + (COLD * (1 + .025 * noise(260, 32))[..., None] - INK) * np.clip(w, 0, 1)[..., None]


if __name__ == '__main__': w = backdrop(); np.save(f'{layers.OUT}/远.npy', w.astype(np.float16)); save(tint(w), '远')
