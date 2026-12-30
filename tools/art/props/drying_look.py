#!/usr/bin/env python3
"""晒坪上三块旧布的料子和模型。先跑 drying.py sim，再跑这个：
drying_look.py            画贴图、出模型和一圈风的数，写进 /tmp/taper-props/kit/{models,tex}
drying_look.py maps       只画贴图

zc_dry.glb                网格 zc_dry_a（最大那块，粗麻）、_b（打过补丁）、_c（薄）、_bits（绳、夹子）、_drop（下沿的水珠）。材质名就是网格名
zc_dry_{a,b,c}_alb.png    颜色，第四路是镂空（撕了的边、洞、毛须）
zc_dry_{a,b,c}_nor.png    凹凸（折痕、针脚、补丁边）
zc_dry_{a,b,c}_arm.png    红 = 透光几成（接缝、补丁、两层叠着的地方透得少，磨薄的地方多），绿 = 多糙，蓝 = 多湿（下沿一掌宽是浸透的）
zc_dry_bits_{alb,nor,arm} 左半张是绳，右半张是木头夹子
zc_dry_weave.png          经纬线的细纹，一小块反复铺：红绿 = 凹凸，蓝 = 透光（线和线之间的眼最亮），平均正好是 0.4
zc_dry_move.exr / _turn.png  每个点每一格在哪儿、朝哪边。横着一个点一列，2048 列换一行；竖着一格接一格
zc_dry.json               上面这些的大小、一圈几格、每块布动起来占多大地方"""
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw
import drying as D
from drying import smooth
KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit')
PIX = {'a': (2048, 1152), 'b': (1152, 896), 'c': (1152, 1088)}       # 一个像素两毫米（薄的那块一毫米半）；再细的经纬线归 weave 那张小图
HANG = {'a': (2.02, 1.0), 'b': (1.40, 9.0), 'c': (0.92, -6.5)}       # 前头垂多少、搭歪了几度：跟 drying.py 的 lines() 对着
SHIFT = {'a': (0.0, 0.0), 'b': (23.7, 11.3), 'c': (41.1, 37.9)}; here = ['a']                    # 三块布各用各的一片乱数，水渍、霉点没有一处一样
u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)
bell = lambda x, w: np.exp(-(x / w) ** 2)


def noise(x, y, seed, oct=4, gain=0.55): a, b = SHIFT[here[0]]; return D.noise(np.asarray(x) + a, np.asarray(y) + b, seed, oct, gain)


def slant(name, u): f, k = HANG[name]; return f - u * np.tan(np.radians(k))            # 搭着绳子的那一道，在布上多高


class Page:
    """一块布的一整张：U 从左往右多少米，V 从下沿往上多少米；画线用两倍大再缩"""
    def __init__(s, name, k=2):
        s.name, s.k = name, k; s.W, s.H = D.SIZE[name]; s.w, s.h = PIX[name][0] * k, PIX[name][1] * k; s.U, s.V = np.meshgrid((np.arange(s.w, dtype=np.float32) + 0.5) / s.w * s.W, (1 - (np.arange(s.h, dtype=np.float32) + 0.5) / s.h) * s.H); s.mm = 1000 * s.W / s.w

    def xy(s, u, v): return (u / s.W * s.w, (1 - v / s.H) * s.h)

    def lines(s, many, wide):                              # many = [[(u, v)…]…]；wide 米。返回 0..1
        im = Image.new('L', (s.w, s.h), 0); d = ImageDraw.Draw(im); k = max(1, int(round(wide * 1000 / s.mm)))
        for q in many: d.line([s.xy(*p) for p in q], fill=255, width=k, joint='curve')
        return np.asarray(im, np.float32) / 255


def shrink(a, k): h, w = a.shape[0] // k, a.shape[1] // k; return a.reshape(h, k, w, k, -1).mean((1, 3)).squeeze()


def tide(s, level, seed, up=True, wob=0.030, thin=0.0035):
    """一次水走到哪儿停住：level 停在多高。返回（水里头 0..1，那道印子 0..1）。印子一边齐一边化开，断断续续"""
    n = wob * noise(s.U * 4.1, s.V * 4.1, seed) + 0.35 * wob * noise(s.U * 15, s.V * 15, seed + 1) + 0.0035 * noise(s.U * 70, s.V * 70, seed + 2, 2); e = (level - s.V + n) * (1 if up else -1)
    keep = np.clip(0.55 + 0.75 * noise(s.U * 2.6, s.V * 2.6, seed + 3, 2), 0.05, 1); return smooth(-0.004, 0.012, e), np.where(e > 0, np.exp(-e / (thin * 5)), bell(e, thin)) * keep


def stain(s, seed, scale, cuts, thin=0.060):               # 一圈套一圈的水渍：同一块湿地方干了好几回
    f = noise(s.U * scale, s.V * scale * 1.15, seed, 4, 0.5) + 0.05 * noise(s.U * 22, s.V * 22, seed + 1, 3); g = np.zeros_like(f); inn = np.zeros_like(f)
    for c, a in cuts: e = f - c; g = np.maximum(g, a * np.where(e > 0, np.exp(-e / (thin * 1.6)), bell(e, thin * 0.35))); inn = np.maximum(inn, a * smooth(0, 0.03, e))
    return g, inn


def fringe(s, d, seed, every=0.0046, long=0.012, most=0.060, wide=0.0019):
    """毛边：从布边上抽出来的线头，多半往下耷拉，隔一阵有一根特别长的。返回线头画在哪儿 0..1"""
    r = np.random.default_rng(seed); out = []; on = d > 0; e = np.zeros_like(on); e[:-1] |= on[:-1] & ~on[1:]; e[1:] |= on[1:] & ~on[:-1]; e[:, :-1] |= on[:, :-1] & ~on[:, 1:]; e[:, 1:] |= on[:, 1:] & ~on[:, :-1]; edge = np.argwhere(e)
    n = int(len(edge) * s.mm / 1000 / every)
    for y, x in edge[r.choice(len(edge), min(n, len(edge)), replace=False)]:
        u, v = (x + 0.5) / s.w * s.W, (1 - (y + 0.5) / s.h) * s.H
        if min(u, s.W - u) < 0.004 or v > s.H - 0.01: continue
        L = min((r.exponential(long) + 0.002) * (3.0 if r.random() < 0.10 else 1), most); a = -np.pi / 2 + r.normal(0, 0.42); q = [(u, v + 0.004)]
        for i in range(6): a += r.normal(0, 0.30); a += (-np.pi / 2 - a) * 0.15; q.append((q[-1][0] + L / 6 * np.cos(a), q[-1][1] + L / 6 * np.sin(a)))
        out.append(q)
    return s.lines(out, wide)


def seams(s, name):
    """旧布门面窄，几幅拼起来的。返回 [(哪个方向, 在哪儿)]：'v' 横着走、在多高；'u' 竖着走、在多左"""
    return {'a': [('v', 0.385), ('v', 0.782), ('v', 1.170), ('v', 1.566), ('v', 1.955)], 'b': [('v', 0.415), ('v', 0.838), ('v', 1.262)], 'c': [('v', 0.545), ('v', 1.092)]}[name]


def paint(name):
    here[0] = name; s = Page(name); U, V, r = s.U, s.V, np.random.default_rng({'a': 51, 'b': 52, 'c': 53}[name]); d = D.whole(name, U, V).astype(np.float32); N = lambda a, b, seed, o=3, g=0.55: noise(U * a, V * b, seed, o, g)
    hair = fringe(s, d, 72, wide={'a': 0.0021, 'b': 0.0019, 'c': 0.0014}[name]); thr = np.ones_like(U); tone = np.ones_like(U); hgt = np.zeros_like(U); damp = np.zeros_like(U); rough = np.full_like(U, 0.86)
    # 线：横竖都有粗细不匀的，粗麻最厉害
    slub = {'a': 0.17, 'b': 0.12, 'c': 0.13}[name]; wf, wp = N(2.4, 260, 21, 2), N(230, 2.0, 22, 2); thick = np.clip(N(5.0, 120, 23, 2) - 0.25, 0, 1) * 1.6 + np.clip(N(105, 4.2, 24, 2) - 0.42, 0, 1) * 0.9
    thr *= 1 - slub * (0.62 * wf + 0.30 * wp) - slub * 0.9 * thick; hgt += 0.00022 * thick + 0.00007 * (wf + wp); tone *= 1 + 0.10 * wf + 0.08 * wp + 0.10 * thick
    # 一幅一幅的深浅；接缝是两层布边叠着缝的，针脚一道斜一道
    for way, at in seams(s, name):
        A, B = (V, U) if way == 'v' else (U, V); wave = 0.0085 * noise(B * 1.7 + at * 9, 0 * B, 31) + 0.0016 * noise(B * 11, 0 * B + at, 32, 2); e = A - at - wave; side = smooth(-0.003, 0.003, e); thr *= 1 + side * r.uniform(-0.11, 0.11); tone *= 1 + side * r.uniform(-0.10, 0.10)
        band = smooth(0.0068, 0.0046, np.abs(e)); thr *= 1 - (0.33 + 0.16 * noise(B * 2.1 + at * 5, 0 * B, 133, 2)) * band; hgt += 0.0011 * band; pucker = noise(B * 34, 0 * B + at * 3, 33, 2) * np.exp(-np.abs(e) / 0.030); hgt += 0.0011 * pucker; thr *= 1 - 0.05 * pucker
        t = np.arange(0.01, (s.W if way == 'v' else s.H) - 0.01, 0.0078); st = []
        for q in t + r.normal(0, 0.0012, len(t)):
            if r.random() < 0.06: continue                     # 断了线的地方少几针
            w0 = 0.0085 * float(noise(np.array([q * 1.7 + at * 9]), np.zeros(1), 31)[0]); a, b = (q, at + w0 - 0.0052 + r.normal(0, 0.0006)), (q + 0.0030, at + w0 + 0.0052 + r.normal(0, 0.0006)); st.append([a, b] if way == 'v' else [a[::-1], b[::-1]])
        k = s.lines(st, 0.0013); thr *= 1 - 0.40 * k; hgt += 0.0005 * k; tone *= 1 + 0.25 * k
    if name == 'a':                                          # 有一段接缝开了线，张着一条缝，只剩几根线还拽着
        e = V - 0.782 - 0.0085 * noise(U * 1.7 + 0.782 * 9, 0 * U, 31) - 0.0016 * noise(U * 11, 0 * U + 0.782, 32, 2); x = np.clip((U - 2.99) / 0.40, 0, 1); f = np.power(x, 0.7) * np.power(1 - x, 1.3) / 0.274; low = 0.037 * f * (1 + 0.14 * noise(U * 22, 0 * U, 131, 2)); slot = np.where((x > 0) & (x < 1), np.maximum(e - 0.0040 * np.sqrt(f), -low - e), 9.0)
        hair = np.maximum(hair, s.lines([[(q + k * t + 0.0015 * np.sin(t * 160 + q * 50), 0.782 + 0.0085 * float(noise(np.array([q * 1.7 + 0.782 * 9]), np.zeros(1), 31)[0]) + t) for t in np.linspace(0.008, -low_ - 0.004, 9)] for q, k, low_ in ((3.058, 0.10, 0.034), (3.108, -0.05, 0.040), (3.152, -0.16, 0.040), (3.247, 0.10, 0.030), (3.301, 0.22, 0.020))], 0.0021))          # 上头那幅绷着，底下那幅坠下去一点，几根线还拽着
        d = np.minimum(d, slot); thr *= 1 + 0.22 * np.exp(-np.maximum(slot, 0) / 0.012) * (slot < 1)
    # 搭绳的那一道：磨得发白、压出一道折，顺着它有硬褶
    fold = V - slant(name, U); front = smooth(0.004, -0.004, fold); thr *= 1 + 0.10 * bell(fold, 0.05); tone *= 1 + 0.35 * bell(fold, 0.035) * (0.6 + 0.5 * N(12, 12, 34, 2)); hgt += 0.0016 * bell(fold, 0.007)
    flap = s.H - slant(name, U); back = noise(U * 2.3, 0 * V, 35, 3) * 0.030 + N(9, 9, 135, 3) * 0.010; under = front * smooth(-0.006, 0.006, fold + flap - 0.02 + back)                 # 后头那片垂下来，逆着光看得见它的影子
    if name == 'a': under *= smooth(0.86, 1.02, U + 0.35 * fold)                                                                                # 左上角滑下来了，那一截后头没有布
    thr *= 1 - {'a': 0.44, 'b': 0.42, 'c': 0.27}[name] * under * (1 + 0.10 * N(3, 3, 136, 2))
    # 揉过、折过的旧印子
    crush = 1 - np.abs(noise(U * 5.2 + 1.5 * N(2, 2, 36, 2), V * 3.4, 37, 3)); ridge = np.clip(crush - 0.70, 0, 1) / 0.30; hgt += 0.0013 * ridge ** 2 + 0.0046 * N(7.5, 3.2, 38, 3); thr *= 1 - 0.03 * ridge
    # 水印：从绳子上渗下来的一道、从下沿洇上来的两道、当中几圈老的
    lv = lambda a, k, sd: a + k * noise(U * 1.9, 0 * U, sd, 3); top = slant(name, U)
    for level, up, seed, dark, line in {'a': [(lv(0.44, 0.11, 41), True, 42, 0.13, 0.36), (lv(0.86, 0.17, 43), True, 44, 0.06, 0.26), (top - lv(0.62, 0.22, 45), False, 46, -0.05, 0.24)],
                                         'b': [(lv(0.36, 0.09, 47), True, 48, 0.14, 0.36), (top - lv(0.40, 0.15, 49), False, 50, -0.05, 0.28)], 'c': [(lv(0.30, 0.08, 51), True, 52, 0.12, 0.30), (top - lv(0.34, 0.12, 53), False, 54, -0.04, 0.24)]}[name]:
        inn, g = tide(s, level, seed, up); thr *= (1 - dark * inn) * (1 - line * g); tone *= (1 - 0.5 * dark * inn) * (1 - 0.8 * line * g)
    for seed, scale, cuts in ((61, 1.15, [(0.20, 0.30), (0.33, 0.20)]), (161, 1.9, [(0.30, 0.24), (0.41, 0.18)])): g, inn = stain(s, seed, scale, cuts); thr *= (1 - g) * (1 - 0.16 * inn); tone *= (1 - 0.7 * g)
    # 霉点：爱长在潮的地方，一簇一簇
    dots = np.clip(noise(U * 170, V * 170, 63, 2) - 0.60, 0, 1) * 5 * np.clip(noise(U * 2.7, V * 2.7, 64, 3) - 0.26, 0, 1) * 4 * smooth(1.1, 0.2, V); dots = np.clip(dots, 0, 1); thr *= 1 - 0.34 * dots; tone *= 1 - 0.45 * dots
    # 湿：整块都潮；下沿一掌宽浸透；水顺着夹子底下、褶子里往下淌
    soak = lv(0.105, 0.030, 65) + 0.020 * noise(U * 13, 0 * U, 66, 3) + 0.008 * noise(U * 55, 0 * U, 67, 2); wet = smooth(0.012, -0.020, V - soak); climb = np.exp(-np.maximum(V - soak, 0) / 0.16); damp = 0.30 + 0.38 * climb + 0.10 * N(2.2, 1.1, 68)
    for u0, w0, a in {'a': [(0.95, 0.045, 0.30), (2.30, 0.07, 0.34), (3.08, 0.040, 0.24), (3.72, 0.05, 0.20), (1.52, 0.05, 0.18)], 'b': [(0.16, 0.03, 0.24), (1.15, 0.06, 0.30), (2.04, 0.035, 0.24)], 'c': [(0.10, 0.03, 0.22), (0.92, 0.055, 0.32), (1.60, 0.03, 0.22)]}[name]:
        run = bell(U - u0 - 0.030 * noise(V * 2.3, 0 * V + u0, 69, 2), w0 * (0.7 + 0.5 * noise(V * 3.1, 0 * V + u0, 70, 2))) * front; damp += a * run; thr *= 1 - 0.32 * a * run
    damp = np.clip(np.maximum(damp, wet), 0, 1); g, _ = np.maximum(0, bell(V - soak - 0.006, 0.005)), 0; thr *= 1 - 0.30 * g; thr *= 1 - 0.62 * wet - 0.20 * climb * (1 - wet); tone *= 1 - 0.42 * wet - 0.18 * climb * (1 - wet); rough = 0.86 - 0.52 * damp ** 1.5
    # 洞和撕口边上：线松了，透得多；抽出来的线头
    near = np.exp(-np.maximum(d, 0) / 0.016); thr *= 1 + 0.20 * near * (1 - wet) * N(40, 40, 71, 2);
    if name == 'b': d, thr, tone, hgt = patch(s, d, thr, tone, hgt, r)
    if name == 'c': d, thr, tone, hgt = darn(s, d, thr, tone, hgt, r)
    thr = np.where(thr > 0.92, 0.92 + (thr - 0.92) * 0.42, thr)
    whole = np.clip(0.5 + d / (3.0 * s.mm / 1000), 0, 1)
    # 颜色：蓝靛染过，洗得发灰。画面里照规矩是灰的，火照着才看得出一点蓝
    base, fade = {'a': ((0.052, 0.064, 0.086), (0.125, 0.140, 0.158)), 'b': ((0.050, 0.058, 0.066), (0.118, 0.128, 0.134)), 'c': ((0.076, 0.088, 0.104), (0.165, 0.178, 0.190))}[name]; pale = np.clip(0.36 + 0.30 * N(1.6, 1.2, 73) + 0.45 * bell(fold, 0.05), 0, 1)[..., None]
    col = (np.array(base) * (1 - pale) + np.array(fade) * pale) * tone[..., None]
    if name == 'b': m = s.mend[..., None]; col = col * (1 - m) + np.array([0.105, 0.094, 0.078]) * tone[..., None] * m                          # 补丁是没染过的麻
    gy, gx = np.gradient(hgt, s.mm / 1000); n = np.stack([-gx, gy, np.ones_like(gx)], -1)                                                  # 图上往上是布上往上
    a, hair, n, col, thr, rough, damp = [shrink(q, s.k) for q in (whole, hair, n, col, thr, rough, damp)]; a = np.maximum(a, np.clip(hair * 1.9, 0, 1)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    f = os.path.join(KIT, 'tex', 'zc_dry_%s_' % name); Image.fromarray(np.dstack([u8(srgb(col)), u8(a)])).save(f + 'alb.png', compress_level=6); Image.fromarray(u8(n * 0.5 + 0.5)).save(f + 'nor.png', compress_level=6); Image.fromarray(u8(np.stack([np.clip(thr, 0, 1.4) / 1.4, rough, damp], -1))).save(f + 'arm.png', compress_level=6)
    return name, float(thr.mean()), float((a > 0.5).mean())


def patch(s, d, thr, tone, hgt, r):
    """中间那块打的补丁：另一种布，斜着贴上去，四边折进去缝了一圈大针脚。底下原来的破洞逆着光还看得见"""
    c, half, turn = (0.62, 0.545), (0.172, 0.132), 0.13; x, y = s.U - c[0], s.V - c[1]; p, q = x * np.cos(turn) + y * np.sin(turn), y * np.cos(turn) - x * np.sin(turn); p, q = p + 0.0055 * noise(q * 11, 0 * q, 81, 3) + 0.42 * q * p + 0.10 * q, q + 0.0055 * noise(p * 11, 0 * p, 82, 3) + 0.030 * p
    e = np.minimum(half[0] - np.abs(p), half[1] - np.abs(q)); m = smooth(-0.0010, 0.0014, e); lap = m * smooth(0.0150, 0.0125, e); old = smooth(-0.005, 0.005, 0.050 - np.hypot(p * 0.62 - 0.020, q * 1.15 + 0.022) + 0.030 * noise(s.U * 13, s.V * 17, 83, 2) + 0.010 * noise(s.U * 70, s.V * 70, 87, 2)); old *= 1 - 0.75 * (np.abs(np.mod(q + 0.004 * noise(p * 20, 0 * p, 88, 1), 0.017) - 0.008) < 0.0011)
    own = 0.80 * (1 - 0.15 * noise(p * 210, q * 4, 84, 2) - 0.15 * noise(p * 4, q * 200, 85, 2)); inside = own * (0.74 + 0.22 * old) * (1 - 0.36 * lap); thr = thr * (1 - m) + inside * m * (0.45 + 0.55 * np.minimum(thr, 1.1)); hgt = hgt * (1 - 0.6 * m) + 0.0020 * m + 0.0009 * lap
    st, t, eye = [], 0.0, []; corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; back = lambda a, b: (c[0] + a * np.cos(turn) - b * np.sin(turn), c[1] + a * np.sin(turn) + b * np.cos(turn))
    for i in range(4):
        a, b = np.array(corners[i]) * (np.array(half) - 0.0075), np.array(corners[(i + 1) % 4]) * (np.array(half) - 0.0075); L = np.hypot(*(b - a)); t = 0.004; k = (b - a) / L
        while t < L - 0.008:
            w = r.uniform(0.0105, 0.0165); side = r.normal(0, 0.0014, 2); g = np.array([-k[1], k[0]]); st.append([back(*(a + k * t + g * side[0])), back(*(a + k * (t + w) + g * side[1]))]); t += w + r.uniform(0.0065, 0.0115); eye.append(st[-1][1])
    k = s.lines(st, 0.0030); thr *= 1 - 0.55 * k; pin = s.lines([[(a - 0.0008, b), (a + 0.0008, b)] for a, b in eye], 0.0026); thr = np.maximum(thr, 0.95 * pin); tone = tone * (1 + 0.70 * k) * (1 + 0.10 * m); hgt += 0.0011 * k; along = np.where(half[0] - np.abs(p) < half[1] - np.abs(q), q, p); hgt += 0.0016 * noise(along * 55, 0 * along, 86, 2) * np.exp(-np.abs(e - 0.0075) / 0.018); s.mend = m
    return np.where(e > -0.004, np.maximum(d, 0.01), d), thr, tone, hgt


def darn(s, d, thr, tone, hgt, r):
    """小的那块：当中磨稀了，横线断了一片，只剩竖线挂着；旁边有一处拿粗线来回织补过"""
    U, V = s.U, s.V; w = smooth(0.10, 0.62, np.exp(-((U - 1.06) / 0.20) ** 2 - ((V - 0.315) / 0.120) ** 2) + 0.22 * noise(U * 6, V * 6, 91, 3)); thr *= 1 + 0.30 * w; p = 0.0043; k = np.floor(U / p + 0.35 * noise(U * 3, V * 7, 92, 2)); mid = (k + 0.5 - 0.35 * noise(U * 3, V * 7, 92, 2)) * p          # 竖线一根挨一根，断了横线的地方张成一道道细缝
    f = noise(k * 17.31, V * 13, 93, 2) + 0.35 * noise(U * 14, V * 14, 94, 2); open_ = np.clip((f - (1.10 - 1.12 * w)) / 0.40, 0, 1); weft = np.abs(np.mod(V + 0.006 * noise(U * 12, V * 0, 96, 2), 0.0165) - 0.008) < 0.0010; gap = np.abs(U - mid) - 0.5 * p * 0.74 * np.sqrt(open_); d = np.where((w > 0.02) & (open_ > 0) & ~(weft & (noise(k * 5.7, np.floor(V / 0.0165) * 3.1, 97, 1) > -0.25)), np.minimum(d, gap), d)
    c, half = (0.36, 0.215), (0.066, 0.046); p, q = U - c[0] + 0.12 * (V - c[1]), V - c[1]; e = 1 - np.maximum(np.abs(p) / half[0], np.abs(q) / half[1]) + 0.16 * noise(U * 30, V * 30, 95, 2); m = smooth(0.0, 0.10, e); a, b = np.sin(p / 0.0052 * np.pi), np.sin(q / 0.0052 * np.pi); over = np.sign(np.sin(p / 0.0104 * np.pi + 0.5 * np.pi) * np.sin(q / 0.0104 * np.pi + 0.5 * np.pi)); g = np.where(over > 0, a * a, b * b)
    thr *= 1 - m * (0.14 + 0.30 * g); hgt += 0.0011 * m * g; tone *= 1 + 0.30 * m * g; d = np.where(m > 0.5, np.maximum(d, 0.01), d); return d, thr, tone, hgt


def weave(n=512, m=64):
    """经纬线：一格一格上下压着，粗细不匀；线和线之间漏着小眼。反复铺，边对得上"""
    r = np.random.default_rng(7); c = n / m; y, x = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5, indexing='ij'); t = np.arange(n) / n
    def wob(k): a = np.zeros((m, n)); [a.__iadd__(r.normal(0, k / f, (m, 1)) * np.sin(2 * np.pi * (f * t + r.random((m, 1))))) for f in (1, 2, 3, 5, 9, 14)]; return a
    H = []; O = []
    for way in (0, 1):
        A, B = (y, x) if way == 0 else (x, y); mid = (np.arange(m) + 0.5)[:, None] + 0.09 * wob(0.8); rad = np.clip(0.385 + 0.05 * r.normal(size=(m, 1)) + 0.05 * wob(0.9), 0.26, 0.50); at = B.astype(int); best, off, who = np.full((n, n), -9.0), np.zeros((n, n)), np.zeros((n, n), int)
        for e in (-1, 0, 1):
            k = (A / c).astype(int) + e; q = k % m; g = A / c - (mid[q, at] + (k - q)); R = rad[q, at]; z = 1 - (g / R) ** 2; f = z > best; best = np.where(f, z, best); off = np.where(f, R, off); who = np.where(f, q, who)
        up = np.cos(np.pi * (B / c - 0.5) + np.pi * who) * (1 if way == 0 else -1); fib = 0.05 * np.sin(2 * np.pi * (A / c * 3.2 + B / c * 0.9)) * (best > 0); H.append(np.where(best > 0, np.sqrt(np.maximum(best, 0)) * off + 0.24 * up + fib, -1.0)); O.append(best > 0)
    h = np.maximum(H[0], H[1]); h = np.where(h < -0.5, -0.5, h); hole = ~O[0] & ~O[1]; thin = np.where(O[0] & O[1], 0.70, np.where(hole, 3.4, 1.05)); w = lambda a, k: (np.roll(a, k, 0) + np.roll(a, -k, 0) + np.roll(a, k, 1) + np.roll(a, -k, 1) + 2 * a) / 6; h, thin = w(h, 1), w(thin, 1); thin /= thin.mean()
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; k = 2.6; q = np.stack([-gx * k, gy * k, np.ones_like(gx)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True)
    Image.fromarray(np.dstack([u8(q[..., :2] * 0.5 + 0.5), u8(thin * 0.4)])).save(os.path.join(KIT, 'tex', 'zc_dry_weave.png'), compress_level=6); return float(hole.mean())


def bits(n=512):
    """左半张：三股麻绳（横着一圈，竖着一个来回）；右半张：劈开的木头夹子"""
    r = np.random.default_rng(9); y, x = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n // 2) + 0.5) / (n // 2), indexing='ij'); loop = lambda a, b, seed: noise(a * 64, b * 64, seed, 1)          # 64 格一圈，接得上
    p = 3 * (x + y); k = np.mod(p, 1) * 2 - 1; strand = np.sqrt(np.maximum(1 - k * k, 0)); yarn = 0.5 + 0.5 * np.sin(2 * np.pi * (9 * x - 15 * y) + 1.6 * loop(x / 8, y / 8, 4)); fuzz = loop(np.mod(x * 0.5 + y * 2, 1), y / 4, 5); h = 0.0027 * strand + 0.0004 * yarn * strand + 0.0002 * fuzz; occ = 0.35 + 0.65 * smooth(0.0, 0.6, strand); a = (0.115 + 0.040 * yarn + 0.018 * fuzz) * occ; rope = np.stack([a * 1.02, a * 0.96, a * 0.84], -1)
    grain = noise(x * 26 + 0.8 * noise(x * 2, y * 5, 6), y * 2.2, 7, 4); ring = 0.5 + 0.5 * np.sin(2 * np.pi * (x * 7 + 0.7 * noise(x * 2, y * 3, 8))); w = 0.105 + 0.030 * grain + 0.020 * ring; crack = np.clip(noise(x * 34, y * 1.6, 10, 2) - 0.45, 0, 1); w *= 1 - 1.3 * np.clip(crack, 0, 0.6); wood = np.stack([w * 1.0, w * 0.95, w * 0.87], -1); hw = 0.0006 * grain - 0.0020 * crack
    gy, gx = [np.hstack(q) for q in zip(np.gradient(h, 0.085 / n, 0.0785 / (n // 2)), np.gradient(hw, 0.09 / n, 0.05 / (n // 2)))]; q = np.stack([-gx, gy, np.ones_like(gx)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); f = os.path.join(KIT, 'tex', 'zc_dry_bits_'); one = np.ones_like(x)
    Image.fromarray(u8(srgb(np.hstack([rope, wood])))).save(f + 'alb.png'); Image.fromarray(u8(q * 0.5 + 0.5)).save(f + 'nor.png'); Image.fromarray(u8(np.dstack([np.hstack([occ, 1 - 1.2 * crack]), np.hstack([0.82 * one, 0.74 * one]), np.hstack([0.55 * one, 0.45 * one])]))).save(f + 'arm.png')


if __name__ == '__main__':
    os.makedirs(KIT + '/tex', exist_ok=True); os.makedirs(KIT + '/models', exist_ok=True); t = time.time()
    for n in (sys.argv[2] if len(sys.argv) > 2 else 'abc'): q = paint(n); print('zc_dry_%s 透光平均 %.2f　布占了 %.0f%%　%.0f 秒' % (q[0], q[1], q[2] * 100, time.time() - t), flush=True)
    print('细纹里的眼 %.1f%%' % (weave() * 100)); bits(); print('%.0f 秒　贴图画好了' % (time.time() - t))
