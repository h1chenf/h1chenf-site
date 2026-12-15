# 据点方向 B · 坡地村落（Fable 优化版）
# 两屏宽 1280x360 原生像素网格，34px/米，主角 60px。用法: python3 hub_b_fable.py out_raw.png
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw
SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC)
import lib
lib.W = 1280
from lib import mix, noise1, figure60

W, H = 1280, 360
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/hub_b_fable_raw.png'

# ------------------------------------------------------------------ 色板（沿用开局雨巷 v3b，一套冷灰 + 一种暖灯）
P = dict(
    sky_hi=(136, 142, 150), sky_lo=(116, 122, 131), mist=(126, 132, 140),
    ridge_far=(96, 102, 111), ridge=(78, 84, 94),
    tower=(194, 194, 188), tower_d=(160, 162, 160), tower_dd=(104, 108, 116), flame=(255, 247, 222),
    tile=(46, 49, 56), tile_hi=(66, 70, 78), tile_lo=(32, 34, 40), ridge_c=(28, 30, 35),
    wood=(36, 31, 28), board=(62, 56, 51), board_d=(52, 47, 43), board_l=(72, 65, 58),
    stone=(66, 68, 73), stone_d=(46, 48, 53), stone_l=(92, 96, 102),
    ground=(37, 39, 45), ground_mid=(28, 30, 35), ground_l=(46, 49, 56), ground_edge=(118, 124, 131),
    plaster=(148, 122, 92), plaster_d=(98, 82, 66), floor=(70, 56, 44),
    lit=(184, 134, 78), glow=(244, 196, 124), lamp=(255, 222, 160),
    paper=(178, 174, 164), paper_d=(134, 132, 126), brass=(160, 120, 66),
    ink=(11, 12, 15), rim=(208, 172, 122), rim_cool=(150, 156, 164),
    npc=(30, 28, 30), indigo=(44, 52, 70), indigo_l=(62, 72, 92), hemp=(120, 110, 94), straw=(104, 92, 66),
    moss=(46, 62, 50), moss_l=(60, 78, 60), rain=(170, 176, 184), fg=(15, 16, 19), fg2=(22, 23, 27),
    cloth=(96, 80, 66), cloth_d=(70, 59, 50))

im = Image.new('RGB', (W, H), P['sky_lo'])
d = ImageDraw.Draw(im)
def arr(): return np.array(im)
def put(a):
    global im, d
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); d = ImageDraw.Draw(im)
def hz(c, k): return mix(c, P['mist'], k)
INTERIOR = Image.new('L', (W, H), 0); idr = ImageDraw.Draw(INTERIOR)   # 屋檐下 / 室内：不下雨

# ------------------------------------------------------------------ 地形高程
A, B, C1, C2 = 340, 294, 294, 260
ST1 = (336, 416)      # A -> B 石阶
RAV = (772, 908)      # 山涧 / 廊桥
ST2 = (1068, 1118)    # C1 -> C2 石阶

# ================================================================== 天空
for y in range(H):
    d.line([(0, y), (W, y)], fill=mix(P['sky_lo'], P['sky_hi'], min(1, y / 300 * 1.35)))

# ================================================================== 烛塔：极远（与开局 v3b 同一造型：白烛 + 残破灯罩）
TX = 842
def far_tower(top_y=14, base_y=220):
    sky = P['sky_hi']; body = mix(sky, P['tower'], 0.30); shade = mix(sky, P['tower_d'], 0.18); edge = mix(sky, P['tower_dd'], 0.18)
    s = (base_y - top_y) / 219.0
    for y in range(top_y, base_y):
        t = (y - top_y) / (base_y - top_y); hw = (13 + 11 * t ** 1.4) * s
        d.line([(TX - hw, y), (TX + hw, y)], fill=body); d.line([(TX + hw * 0.45, y), (TX + hw, y)], fill=shade)
    for dx, y0, L in [(-9, 4, 150), (-3, 7, 210), (4, 3, 90), (9, 11, 170), (-6, 93, 90), (14, 103, 70)]:
        for y in range(int(top_y + y0 * s), min(base_y, int(top_y + (y0 + L) * s))):
            t = (y - top_y) / (base_y - top_y)
            d.point((TX + dx * s * (1 + 0.8 * t ** 1.4), y), fill=shade if dx > 0 else edge)
    d.polygon([(TX - 13, top_y + 3), (TX - 11, top_y - 1), (TX + 11, top_y - 1), (TX + 13, top_y + 3)], fill=body)
    for x in (TX - 11, TX - 6, TX - 1, TX + 5, TX + 9): d.line([(x, top_y + 1), (x, top_y + 4 + x % 4)], fill=shade)
    d.line([(TX, top_y - 1), (TX, top_y - 3)], fill=mix(sky, (40, 40, 42), 0.5))
    d.rectangle((TX, top_y - 7, TX + 1, top_y - 4), fill=P['flame']); d.point((TX, top_y - 8), fill=P['flame'])
    for (ry, rx, gaps) in [(top_y + 26, 30, [(0.1, 0.3)]), (top_y + 57, 34, [(0.55, 0.8)])]:
        for i in range(260):
            th = i / 260 * 2 * math.pi; u = i / 260
            if any(g0 < u < g1 for g0, g1 in gaps): continue
            x = TX + rx * math.cos(th); y = ry + 4 * math.sin(th)
            if math.sin(th) < 0 and abs(x - TX) < 15: continue
            d.point((int(round(x)), int(round(y))), fill=edge)
    for (x0, x1) in [(-30, -33), (29, 33), (-18, -20), (14, 16)]:
        d.line([(TX + x0, top_y + 27), (TX + x1, top_y + 58)], fill=edge)
    d.line([(TX + 33, top_y + 58), (TX + 39, top_y + 74)], fill=edge)
far_tower()
a = arr().astype(float); cn = noise1(W + 10, 33, 30); cc = np.array(P['sky_hi'], float)
for x in range(700, 1000):                                   # 云横过塔腰
    for y in range(84, 136):
        k = max(0.0, 1 - abs(y - (110 + 10 * (cn[x] - 0.5))) / (9 + 9 * cn[x]))
        al = 0.75 * k * min(1, (x - 700) / 50, (1000 - x) / 50)
        a[y, x] = a[y, x] * (1 - al) + cc * al
put(a)

# ================================================================== 群山五层 + 谷雾
def peaks_profile(seed, base, n, hmin, hmax, wmin, wmax, sharp, avoid=None):
    r = random.Random(seed); pk = []
    for i in range(n):
        x = r.uniform(-40, W + 40)
        if avoid and abs(x - avoid[0]) < avoid[1]: x += avoid[1] * (1 if x > avoid[0] else -1) * 1.2
        big = i < 3
        h = r.uniform(hmax * 0.85, hmax * 1.35) if big else r.uniform(hmin, hmax * 0.8)
        wl = r.uniform(wmin, wmax) * (1.5 if big else 1); wr = wl * r.uniform(0.5, 1.8)
        pk.append((x, h, (wl, wr), sharp * r.uniform(0.7, 1.4)))
    nz_ = noise1(W + 10, seed + 1, 7); prof = []
    for x in range(W):
        h = 0.0
        for (px_, ph, pw, sp) in pk:
            u = (px_ - x) / pw[0] if x < px_ else (x - px_) / pw[1]
            if u < 1:
                v = ph * (1 - u) ** sp
                if u < 0.12: v = ph * (1 - 0.12) ** sp + (ph - ph * (1 - 0.12) ** sp) * 0.4
                h = max(h, v)
        prof.append(int(base - h - 3 * nz_[x]))
    return prof
far_c, near_c = P['ridge_far'], P['ridge']
LAYERS = [(111, 182, 16, 30, 62, 50, 110, 1.35, mix(P['sky_hi'], far_c, 0.30), None),
          (212, 194, 18, 22, 48, 40, 95, 1.25, mix(P['sky_hi'], far_c, 0.55), (TX, 44)),
          (313, 206, 20, 16, 40, 34, 80, 1.15, mix(P['sky_hi'], far_c, 0.85), (TX, 70)),
          (414, 218, 22, 10, 30, 30, 70, 1.05, mix(far_c, near_c, 0.45), (TX, 90)),
          (515, 232, 26, 6, 20, 24, 60, 0.95, mix(far_c, near_c, 0.85), None)]
mist_c = np.array(P['mist'], float)
for li, (sd_, base, n, hmn, hmx, wmn, wmx, sp, col, av) in enumerate(LAYERS):
    prof = peaks_profile(sd_, base, n, hmn, hmx, wmn, wmx, sp, av)
    for x in range(W):
        d.line([(x, prof[x]), (x, H)], fill=col)
        if x > 0 and prof[x] < prof[x - 1]: d.point((x, prof[x]), fill=mix(col, P['sky_hi'], 0.35))
    if li == 4:
        rr = random.Random(9)
        for x in range(4, W, 3):
            if rr.random() < 0.35:
                h = rr.randint(2, 5); y = prof[x]; c = mix(col, P['ridge'], 0.6)
                d.line([(x, y - h), (x, y)], fill=c); d.point((x - 1, y - h // 2), fill=c); d.point((x + 1, y - h // 2), fill=c)
    a = arr().astype(float); top_m = base - hmx * 0.55; bot_m = base + 14
    for y in range(int(top_m), min(H, int(bot_m))):
        al = max(0.0, (y - top_m) / (bot_m - top_m)) ** 1.6 * 0.85
        a[y] = a[y] * (1 - al) + mist_c * al
    a[min(H, int(bot_m)):] = a[min(H, int(bot_m)):] * 0.15 + mist_c * 0.85
    put(a)

# ================================================================== 通用构件
def roof(x0, x1, y_ridge, y_eave, lift_l=4, lift_r=4, cols=None, inset=14, tiles=True, ridge_h=3, shadow=True):
    c = cols or P
    def ey(x):
        u = (x - x0) / (x1 - x0)
        return y_eave - lift_l * max(0, 1 - u * 6) ** 2 - lift_r * max(0, (u - 1) * 6 + 1) ** 2
    pts = [(x0 + inset, y_ridge), (x1 - inset, y_ridge)] + [(x, ey(x)) for x in range(int(x1), int(x0) - 1, -1)]
    d.polygon(pts, fill=c['tile'])
    if tiles:
        for x in range(int(x0) + 1, int(x1), 3):
            yt = y_ridge
            if x < x0 + inset: yt = y_ridge + (x0 + inset - x) * (y_eave - y_ridge) / inset
            if x > x1 - inset: yt = y_ridge + (x - (x1 - inset)) * (y_eave - y_ridge) / inset
            d.line([(x, yt + 1), (x, ey(x) - 1)], fill=c['tile_hi']); d.line([(x + 1, yt + 1), (x + 1, ey(x) - 1)], fill=c['tile_lo'])
    d.rectangle((x0 + inset - 2, y_ridge - ridge_h, x1 - inset + 2, y_ridge), fill=c['ridge_c'])
    d.polygon([(x0 + inset - 2, y_ridge - ridge_h), (x0 + inset - 7, y_ridge - ridge_h - 4), (x0 + inset + 2, y_ridge - ridge_h)], fill=c['ridge_c'])
    d.polygon([(x1 - inset + 2, y_ridge - ridge_h), (x1 - inset + 7, y_ridge - ridge_h - 4), (x1 - inset - 2, y_ridge - ridge_h)], fill=c['ridge_c'])
    for x in range(int(x0), int(x1) + 1):
        y = ey(x); d.point((x, y), fill=c['ridge_c']); d.point((x, y + 1), fill=c['tile_hi'] if x % 3 == 0 else c['ridge_c'])
    return ey

def roof_cols(k):
    return dict(tile=hz(P['tile'], k), tile_hi=hz(P['tile_hi'], k), tile_lo=hz(P['tile_lo'], k), ridge_c=hz(P['ridge_c'], k))

def lantern(x, y, L, lit=False, k=0.0, big=False, long_=False):
    col = hz(P['glow'] if lit else P['paper'], k); dk = hz(P['lit'] if lit else P['paper_d'], k); rope = hz(P['wood'], k)
    d.line([(x, y), (x, y + L)], fill=rope); cy = y + L
    rw, rh = (5, 12) if big else (3, 8)
    if long_: rw, rh = 3, 13
    d.rectangle((x - 2, cy, x + 2, cy + 1), fill=rope)
    d.ellipse((x - rw, cy + 1, x + rw, cy + 1 + rh), fill=col)
    d.line([(x + rw - 2, cy + 3), (x + rw - 2, cy + rh - 1)], fill=dk)
    if big: d.line([(x + rw - 1, cy + 4), (x + rw - 1, cy + rh - 2)], fill=dk); d.line([(x - 2, cy + 2), (x - 2, cy + rh)], fill=mix(col, dk, 0.4))
    d.rectangle((x - 1, cy + rh + 1, x + 1, cy + rh + 2), fill=rope)
    d.line([(x, cy + rh + 3), (x, cy + rh + (6 if big else 4))], fill=dk)
    if lit: d.point((x - 1, cy + rh // 2), fill=P['lamp']); d.point((x - 1, cy + rh // 2 + 1), fill=P['lamp'])

def frame_wall(x0, x1, y0, y1, k=0.0, bays=None, boards=True, col=None):
    """穿斗木板墙：立柱 + 穿枋 + 竖板（低反差）。"""
    c = hz(col or P['board'], k); cd = hz(P['board_d'], k); wd = hz(P['wood'], k)
    d.rectangle((x0, y0, x1, y1), fill=c)
    if boards:
        for x in range(x0 + 4, x1, 8): d.line([(x, y0 + 2), (x, y1 - 1)], fill=cd)
    bays = bays or [x0 + i * (x1 - x0) // 3 for i in range(4)]
    for bx in bays: d.rectangle((min(bx, x1 - 2), y0, min(bx, x1 - 2) + 2, y1), fill=wd)
    d.rectangle((x0, y0 + 13, x1, y0 + 14), fill=wd)

def lattice(x0, y0, x1, y1, k=0.0, lit=True, dim=0.0):
    wd = hz(P['wood'], k); lc = hz(mix(P['lit'], P['board'], dim), k) if lit else hz(P['board_d'], k)
    px = im.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            on = (x - x0) % 5 == 0 or (y - y0) % 6 == 0 or x in (x0, x1) or y in (y0, y1)
            px[x, y] = wd if on else lc
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y0 - 1), fill=wd); d.rectangle((x0 - 2, y1 + 1, x1 + 2, y1 + 2), fill=wd)

def interior(x0, y0, x1, y1, light, radius=90, wall=None):
    """敞开的铺面：暖土墙，灯下亮、四角暗（不平涂）。y1 = 地面。"""
    wall = wall or (P['plaster'], P['plaster_d'])
    a = arr().astype(float); yy, xx = np.mgrid[y0:y1, x0:x1]
    t = np.clip(1 - np.hypot((xx - light[0]) / 1.5, yy - light[1]) / radius, 0, 1)
    bay = np.array([[0.0, 0.5], [0.75, 0.25]])[yy % 2, xx % 2]
    t = np.floor(t * 2.6 + bay * 0.9) / 3.0                    # 三级色阶 + 抖动过渡，不要一圈圈的光环
    t = np.clip(t, 0, 1)
    hi = np.array(wall[0], float); lo = np.array(wall[1], float)
    a[y0:y1, x0:x1] = lo + (hi - lo) * t[..., None]
    put(a)
    d.rectangle((x0, y0, x1, y0 + 5), fill=mix(wall[1], P['wood'], 0.6))          # 檐下暗带
    d.rectangle((x0, y1 - 9, x1, y1), fill=mix(wall[1], P['wood'], 0.35))          # 墙裙
    idr.rectangle((x0, y0, x1, y1), fill=255)

def warm_spill(x0, x1, y, depth=10, strength=0.5, reach=40):
    """门口的灯光落在湿石板上。"""
    a = arr().astype(float); c = np.array(P['lit'], float)
    for yy in range(y, min(H, y + depth)):
        t = (yy - y) / depth
        for x in range(max(0, x0 - reach), min(W, x1 + reach)):
            u = 1.0 if x0 <= x <= x1 else max(0, 1 - (x0 - x if x < x0 else x - x1) / reach)
            f = strength * u * (1 - t) ** 1.5 * (1.0 if yy == y else 0.55)
            if (x + yy) % 2 == 0 or yy <= y + 1: a[yy, x] = a[yy, x] * (1 - f) + c * f
    put(a)

def trunk(x, y, w=26, h=15, moss=True, k=0.0):
    c1, c2, c3 = hz((56, 50, 42), k), hz((48, 43, 36), k), hz((40, 36, 32), k)
    d.rectangle((x, y - h, x + w, y), fill=c1)
    for xx in range(x + 2, x + w, 3): d.line([(xx, y - h + 1), (xx, y - 1)], fill=c2)
    d.rectangle((x - 1, y - h - 2, x + w + 1, y - h + 1), fill=c3)
    d.line([(x + 4, y - h + 2), (x + w - 4, y - 2)], fill=hz((150, 146, 136), k)); d.line([(x + w - 4, y - h + 2), (x + 4, y - 2)], fill=hz((150, 146, 136), k))
    if moss:
        for i in range(0, w, 3): d.point((x + i, y - h - 3), fill=P['moss'])

def moss_line(x0, x1, y, seed=0):
    r = random.Random(seed)
    for x in range(x0, x1):
        if r.random() < 0.6: d.point((x, y), fill=P['moss'])
        if r.random() < 0.18: d.point((x, y - 1), fill=P['moss_l'] if r.random() < 0.3 else P['moss'])

def stilt(x, y0, y1, pad=True, k=0.0):
    d.rectangle((x, y0, x + 2, y1), fill=hz(P['wood'], k))
    if pad:
        d.rectangle((x - 3, y1 - 4, x + 5, y1), fill=hz(P['stone'], k)); d.line([(x - 3, y1 - 4), (x + 5, y1 - 4)], fill=hz(P['stone_l'], k))

# ================================================================== 山涧对岸：雾里的远寨（沿坡往塔的方向爬）
def mid_house(x, base, w, h, rh, k, r, lit=False, stilts=8):
    col = hz((84, 88, 96), k); dark = hz((66, 70, 78), k)
    yb = base - stilts
    for sx in range(x + 2, x + w, max(6, w // 3)): d.line([(sx, yb), (sx, base)], fill=dark)
    d.rectangle((x, yb - h, x + w, yb), fill=col); d.line([(x, yb), (x + w + 3, yb)], fill=dark)
    if lit:
        wx = x + r.randint(3, max(4, w - 8)); d.rectangle((wx, yb - h + 4, wx + 3, yb - h + 8), fill=hz((150, 132, 104), k * 0.6))
    cols = dict(tile=mix(col, dark, 0.5), tile_hi=col, tile_lo=dark, ridge_c=dark)
    roof(x - 5, x + w + 5, yb - h - rh, yb - h + 1, 2, 2, cols, inset=max(4, rh), tiles=False, ridge_h=1)
r = random.Random(21)
for (xs, xe, b0, slope, k, sz) in [(700, 1010, 250, -0.10, 0.66, 0.8), (730, 990, 282, -0.06, 0.5, 1.0)]:
    x = xs
    while x < xe:
        w = int(r.randint(18, 28) * sz); base = int(b0 + (x - xs) * slope) + r.randint(-4, 4)
        mid_house(x, base, w, int(r.randint(14, 24) * sz), int(8 * sz), k, r, lit=r.random() < 0.35, stilts=r.randint(6, 14))
        x += w + r.randint(2, 12)
a = arr().astype(float)
for y in range(250, H):
    al = min(0.9, 0.2 + 0.6 * ((y - 250) / 60) ** 1.2); a[y] = a[y] * (1 - al) + mist_c * al
put(a)

# ================================================================== 后排：贴着山坡往上叠的吊脚楼（不可走，压低反差，不画亮顶边）
def back_house(x0, x1, base, storeys=2, k=0.4, sh=80, rh=30, over=12, lift=(4, 4), wins=(), lanterns=(), balcony=None, door=None, skirt=False):
    top = base - storeys * sh
    frame_wall(x0, x1, top, base, k=k, boards=k < 0.45)
    for s in range(1, storeys): d.rectangle((x0, base - s * sh - 1, x1, base - s * sh + 1), fill=hz(P['wood'], k))
    for (wx, wy, ww, wh, lit) in wins: lattice(x0 + wx, top + wy, x0 + wx + ww, top + wy + wh, k=k, lit=lit, dim=0.35)
    if door:
        dx0, dw = door; d.rectangle((x0 + dx0, base - 70, x0 + dx0 + dw, base), fill=hz(P['board_d'], k))
        for x in range(x0 + dx0 + 5, x0 + dx0 + dw, 6): d.line([(x, base - 69), (x, base)], fill=hz(P['wood'], k * 1.05 + 0.25))
    if balcony:
        bx0, bx1, by = balcony; wd = hz(P['wood'], k)
        d.rectangle((bx0, by, bx1, by + 2), fill=wd); d.rectangle((bx0, by - 17, bx1, by - 16), fill=wd)
        for x in range(bx0 + 1, bx1, 3): d.line([(x, by - 16), (x, by)], fill=wd)
    if skirt:                                                                              # 腰檐：两层之间一道披檐，把方盒子打断
        ys = base - sh
        roof(x0 - 9, x1 + 9, ys - 9, ys + 3, 2, 2, roof_cols(k), inset=7, tiles=k < 0.5, ridge_h=1)
        d.rectangle((x0, ys + 4, x1, ys + 5), fill=hz(P['wood'], k))
    ey = roof(x0 - over, x1 + over, top - rh, top + 1, lift[0], lift[1], roof_cols(k), inset=int(rh * 0.9), tiles=k < 0.5)
    d.rectangle((x0, top + 2, x1, top + 4), fill=hz(P['wood'], k))                       # 檐下阴影
    for (lx, L, lit) in lanterns: lantern(lx, int(ey(lx)) + 1, L, lit=lit, k=k * 0.8)
    return ey, top

# 最远一排（雾里，只剩屋顶层叠）
for (x0, x1, base, st, wins) in [(-30, 70, 236, 2, ()), (296, 388, 206, 2, [(60, 26, 14, 16, True)]), (410, 500, 176, 2, ()), (520, 610, 196, 2, [(20, 24, 14, 16, True)]),
                                 (1000, 1090, 178, 2, [(54, 24, 14, 16, True)]), (1100, 1200, 150, 2, ()), (1210, 1300, 134, 2, [(30, 22, 14, 16, True)])]:
    back_house(x0, x1, base, st, k=0.66, sh=64, rh=24, over=10, wins=wins)
a = arr().astype(float)
for y in range(120, 300):
    al = 0.30 * min(1, (y - 120) / 100); a[y, :700] = a[y, :700] * (1 - al) + mist_c * al; a[y, 920:] = a[y, 920:] * (1 - al) + mist_c * al
put(a)

# 老树（晒坪后面的一棵大黄葛树：全画面唯一的大块有机形，压在雾里）
def big_tree(cx, base, k=0.48):
    c = hz((44, 48, 52), k); c2 = hz((56, 61, 64), k); r = random.Random(4)
    d.polygon([(cx - 9, base), (cx - 6, base - 60), (cx - 16, base - 96), (cx - 10, base - 98), (cx - 1, base - 74), (cx + 6, base - 104), (cx + 12, base - 102), (cx + 7, base - 60), (cx + 12, base)], fill=c)
    d.line([(cx + 5, base - 70), (cx + 40, base - 110)], fill=c, width=3); d.line([(cx - 8, base - 80), (cx - 46, base - 112)], fill=c, width=3)
    blobs = [(-58, -128, 34, 18), (-24, -146, 40, 22), (18, -150, 42, 22), (56, -130, 34, 18), (-4, -122, 46, 18), (-70, -108, 22, 12), (74, -110, 22, 12), (34, -168, 26, 14), (-36, -166, 24, 13)]
    for (bx, by, rx, ry) in blobs: d.ellipse((cx + bx - rx, base + by - ry, cx + bx + rx, base + by + ry), fill=c)
    for (bx, by, rx, ry) in blobs:                                  # 顶部受天光的一层浅叶，成团不成点
        for i in range(int(rx * 1.2)):
            th = r.uniform(math.pi * 1.05, math.pi * 1.95); x = cx + bx + rx * 0.9 * math.cos(th) * r.uniform(0.6, 1); y = base + by + ry * 0.9 * math.sin(th) * r.uniform(0.7, 1)
            d.line([(x, y), (x + 2, y)], fill=c2)
big_tree(588, B)

# 紧贴活动层后面的一排（人物正后方：平、灰、比主角亮两阶以上）
KB = 0.36
# 低街后面：堡坎（石砌挡墙）上的人家
RW = A - 58
d.rectangle((236, RW, 440, A), fill=hz(P['stone_d'], 0.30))
rr = random.Random(3)
for row, y in enumerate(range(RW, A, 12)):
    d.line([(236, y), (440, y)], fill=hz(P['stone_d'], 0.18))
    for x in range(240 + (row % 2) * 9, 440, 19 + (row * 7) % 5): d.line([(x, y), (x, y + 11)], fill=hz(P['stone_d'], 0.18))
back_house(268, 398, RW, 2, k=KB, sh=74, rh=30, wins=[(18, 24, 24, 22, True), (86, 100, 24, 22, False)], lanterns=[(260, 6, False), (404, 9, False)], balcony=(306, 398, RW - 74), skirt=True)
# 晒坪后面
eyb1, _ = back_house(424, 544, B, 2, k=KB, sh=80, rh=32, wins=[(70, 24, 26, 24, True)], door=(74, 34), lanterns=[(550, 7, False)], skirt=True)
eyb2, _ = back_house(632, 742, B, 2, k=KB + 0.06, sh=84, rh=30, wins=[(22, 22, 24, 22, True), (74, 22, 24, 22, False)], door=(18, 32))
# 上半村后面
RW2 = C1 - 44
d.rectangle((RAV[1] - 14, RW2, 1080, C1), fill=hz(P['stone_d'], 0.30))
for row, y in enumerate(range(RW2, C1, 12)):
    d.line([(RAV[1] - 14, y), (1080, y)], fill=hz(P['stone_d'], 0.18))
    for x in range(908 + (row % 2) * 9, 1080, 19 + (row * 5) % 6): d.line([(x, y), (x, y + 11)], fill=hz(P['stone_d'], 0.18))
back_house(1046, 1128, RW2, 2, k=KB + 0.06, sh=72, rh=28, wins=[(14, 22, 22, 22, True)], lanterns=[(1040, 8, False)], skirt=True)
back_house(1210, 1300, C2, 2, k=KB, sh=80, rh=30, wins=[(16, 24, 22, 22, True)], door=(20, 30))

# ================================================================== 地面（可走层）：石板顶边一条湿亮线，本体压暗，下面是堡坎
def ground_block(x0, x1, top, masonry=True, seed=1):
    d.rectangle((x0, top, x1, H), fill=P['ground'])
    if masonry:
        r = random.Random(seed)
        for row, y in enumerate(range(top + 10, H, 13)):
            d.line([(x0, y), (x1, y)], fill=P['ground_mid'])
            x = x0 + (row % 2) * 11 - 20
            while x < x1:
                w = r.randint(20, 38)
                if x > x0: d.line([(x, y + 1), (x, min(H, y + 12))], fill=P['ground_mid'])
                if r.random() < 0.14: d.rectangle((max(x0, x + 1), y + 1, min(x1, x + w - 1), min(H, y + 12)), fill=P['ground_l'])
                if r.random() < 0.10:
                    for mx in range(max(x0, x + 2), min(x1, x + w - 2)):
                        if r.random() < 0.7: d.point((mx, y + 1), fill=P['moss'])
                x += w
def top_edge(x0, x1, y):
    d.line([(x0, y), (x1, y)], fill=P['ground_edge']); d.line([(x0, y + 1), (x1, y + 1)], fill=mix(P['ground_edge'], P['ground'], 0.62))
    r = random.Random(x0)
    x = x0
    while x < x1:
        x += r.randint(22, 40)
        if x < x1 - 2: d.line([(x, y + 2), (x, y + 9)], fill=P['ground_mid'])

ground_block(0, ST1[0], A, seed=1)
ground_block(ST1[0], RAV[0] + 14, B, seed=2)
ground_block(RAV[1] - 14, ST2[0], C1, seed=3)
ground_block(ST2[0], W, C2, seed=4)
# 山涧两岸的石岸往里收（上宽下窄），长满青苔
nzl = noise1(H + 4, 41, 9); nzr = noise1(H + 4, 42, 8)
EDGE_L = {}; EDGE_R = {}
for y in range(B + 4, H):
    t = (y - B) / (H - B)
    EDGE_L[y] = int(RAV[0] + 14 + 26 * t ** 0.8 + 8 * (nzl[y] - 0.5)); EDGE_R[y] = int(RAV[1] - 14 - 22 * t ** 0.8 - 8 * (nzr[y] - 0.5))
    d.line([(RAV[0] + 14, y), (EDGE_L[y], y)], fill=P['ground']); d.line([(EDGE_R[y], y), (RAV[1] - 14, y)], fill=P['ground'])
    d.point((EDGE_L[y], y), fill=P['ground_l'] if nzl[y] > 0.5 else P['moss']); d.point((EDGE_R[y], y), fill=P['moss'] if nzr[y] > 0.45 else P['ground_mid'])
# 石阶
def stairs(x0, x1, y_lo, y_hi):
    n = (x1 - x0) // 10; rise = (y_lo - y_hi) / n
    for i in range(n):
        x = x0 + i * 10; y = int(round(y_lo - (i + 1) * rise))
        d.rectangle((x, y, x1, H), fill=P['ground'])
        d.line([(x, y), (x + 9, y)], fill=P['ground_edge']); d.line([(x, y + 1), (x + 9, y + 1)], fill=mix(P['ground_edge'], P['ground'], 0.62))
        d.line([(x, y + 2), (x, int(y + rise))], fill=P['ground_mid'])
stairs(ST1[0], ST1[1], A, B)
stairs(ST2[0], ST2[1], C1, C2)
top_edge(0, ST1[0], A); top_edge(ST1[1], RAV[0] + 14, B); top_edge(RAV[1] - 14, ST2[0], C1); top_edge(ST2[1], W, C2)
moss_line(236, 336, A - 1, 5); moss_line(904, 1000, C1 - 1, 6)

# ================================================================== ① 灯芯的修锁铺（低街口，复活点）
X0, X1 = 34, 232
F1 = A; F2 = A - 88; TOP = F2 - 80
frame_wall(X0, X1, TOP, F1, bays=[X0, 92, 150, 208, X1 - 2])
d.rectangle((X0 - 2, F2 - 2, X1 + 26, F2 + 2), fill=P['wood'])                         # 楼板出挑
for x in range(X1 + 4, X1 + 26, 8): d.rectangle((x, F2 + 3, x + 2, F2 + 5), fill=P['wood'])
d.polygon([(X1, F2 + 3), (X1 + 9, F2 + 3), (X1, F2 + 22)], fill=P['wood'])              # 斜撑
# 铺面：三开间卸了排门板，门板靠在左边
SX0, SX1 = 94, 230
interior(SX0, F2 + 3, SX1, F1, light=(170, F1 - 40), radius=84)
for x in (150, 208): d.rectangle((x, F2 + 3, x + 2, F1), fill=P['wood'])
d.rectangle((SX0, F1 - 3, SX1, F1), fill=P['stone']); d.line([(SX0, F1 - 3), (SX1, F1 - 3)], fill=P['stone_l'])      # 门槛石
for i, x in enumerate((60, 68, 76)):                                                    # 卸下的门板
    d.polygon([(x, F1), (x + 7, F1), (x + 11 - i, F1 - 74), (x + 4 - i, F1 - 74)], fill=P['board_l'] if i == 2 else P['board']); d.line([(x + 7, F1), (x + 11 - i, F1 - 74)], fill=P['wood'])
# 钥匙挂板（后墙）
d.rectangle((104, F1 - 66, 142, F1 - 40), fill=P['floor']); d.rectangle((104, F1 - 67, 142, F1 - 66), fill=P['wood'])
for j, y in enumerate((F1 - 61, F1 - 53, F1 - 45)):
    for i, x in enumerate(range(108, 140, 5)):
        if (i + j) % 4 == 3: continue
        d.point((x, y), fill=P['wood']); d.line([(x, y + 1), (x, y + 3 + (i * j) % 2)], fill=P['brass'])
# 修锁台 + 黄铜油灯 + 半拆的铜锁
BY = F1 - 27
d.rectangle((150, BY, 212, BY + 2), fill=P['wood']); d.rectangle((153, BY + 3, 155, F1 - 3), fill=P['wood']); d.rectangle((207, BY + 3, 209, F1 - 3), fill=P['wood'])
d.rectangle((152, BY + 12, 210, BY + 13), fill=P['wood'])
LX = 166
d.rectangle((LX - 3, BY - 2, LX + 3, BY - 1), fill=P['brass']); d.rectangle((LX - 1, BY - 6, LX + 1, BY - 3), fill=P['brass'])
d.rectangle((LX - 1, BY - 10, LX, BY - 7), fill=P['lamp']); d.point((LX, BY - 11), fill=P['flame'])
d.rectangle((178, BY - 4, 186, BY - 1), fill=P['brass']); d.line([(187, BY - 3), (192, BY - 3)], fill=P['brass']); d.point((195, BY - 1), fill=P['brass']); d.point((198, BY - 1), fill=P['brass'])
# 门柱边她贴的纸条（代价：越贴越多）
for (x, y) in [(96, F1 - 58), (99, F1 - 50), (96, F1 - 43), (100, F1 - 64), (97, F1 - 35)]:
    d.rectangle((x, y, x + 3, y + 4), fill=P['paper']); d.point((x + 1, y + 2), fill=P['paper_d'])
# 楼上：她住的地方，格窗里一点暗灯；右边美人靠
lattice(108, TOP + 26, 138, TOP + 54, lit=True, dim=0.25)
lattice(170, TOP + 26, 194, TOP + 54, lit=False)
d.line([(X1 + 24, F2 - 2), (X1 + 28, F2 - 21)], fill=P['wood'], width=2); d.line([(X1, F2 - 21), (X1 + 28, F2 - 21)], fill=P['wood'], width=2)
for x in range(X1 + 3, X1 + 25, 3): d.line([(x, F2 - 2), (x + (x - X1) // 9, F2 - 20)], fill=P['wood'])
ey1 = roof(X0 - 46, X1 + 44, TOP - 44, TOP + 1, lift_l=0, lift_r=9, inset=34)
d.rectangle((X0, TOP + 2, X1, TOP + 4), fill=P['wood'])
lantern(X1 + 14, int(ey1(X1 + 14)) + 1, 8, big=True); lantern(X1 + 36, int(ey1(X1 + 36)) + 1, 5, big=True)
idr.rectangle((0, TOP, X1 + 28, F1), fill=255)
# 幌子：一把木头大锁，挂在檐柱外（不识字也知道这是修锁的）
HX, HY = X1 + 22, F2 + 8
d.line([(X1, HY), (HX + 6, HY)], fill=P['wood']); d.line([(HX, HY), (HX, HY + 5)], fill=P['wood'])
d.arc((HX - 6, HY + 5, HX + 6, HY + 21), 180, 360, fill=P['wood'], width=2)                # 锁梁
d.rectangle((HX - 9, HY + 13, HX + 9, HY + 25), fill=P['wood']); d.line([(HX - 9, HY + 13), (HX + 9, HY + 13)], fill=P['board_l'])
d.rectangle((HX - 1, HY + 17, HX + 1, HY + 19), fill=P['brass']); d.line([(HX, HY + 20), (HX, HY + 22)], fill=P['brass'])
d.line([(HX, HY + 26), (HX, HY + 31)], fill=P['paper_d'])
# 接雨的水缸 + 箱笼
d.polygon([(242, A), (239, A - 12), (241, A - 17), (257, A - 17), (259, A - 12), (256, A)], fill=P['stone_d']); d.line([(241, A - 17), (257, A - 17)], fill=P['stone_l']); d.line([(243, A - 16), (255, A - 16)], fill=hz(P['mist'], 0.3))
trunk(4, A, 26, 15); trunk(10, A - 18, 20, 12, moss=True)
moss_line(0, 60, A - 1, 8)

# ================================================================== 坡口的引路灯（主路提示：每段石阶顶上一盏）
def road_lamp(x, y):
    d.rectangle((x, y - 46, x + 1, y), fill=P['wood']); d.rectangle((x - 2, y - 3, x + 3, y), fill=P['stone'])
    d.line([(x, y - 44), (x + 8, y - 44)], fill=P['wood']); d.line([(x + 1, y - 38), (x + 6, y - 44)], fill=P['wood'])
    lantern(x + 8, y - 44, 2, lit=True)
road_lamp(420, B); road_lamp(1122, C2)

# 晒坪上晾的蓝靛布：高竹架，长布一幅一幅垂下来（人物身后一片平、暗、安静的底）
RX0, RX1 = 556, 632
for x in (RX0, RX1): d.line([(x, B - 78), (x, B)], fill=hz(P['straw'], 0.2))
d.line([(RX0 - 4, B - 76), (RX1 + 4, B - 74)], fill=hz(P['straw'], 0.15)); d.line([(RX0, B - 40), (RX0 + 14, B - 76)], fill=hz(P['straw'], 0.3))
for i, x in enumerate(range(RX0 + 5, RX1 - 8, 15)):
    L = [58, 50, 62, 44, 56][i % 5]; c = hz(P['indigo'], 0.12 + 0.06 * (i % 2))
    d.rectangle((x, B - 75, x + 11, B - 75 + L), fill=c); d.line([(x + 11, B - 75), (x + 11, B - 75 + L)], fill=hz(P['indigo_l'], 0.15))
    d.line([(x, B - 75 + L), (x + 11, B - 75 + L)], fill=hz(P['paper_d'], 0.3))
# ================================================================== ③ 茶摊（晒坪口）
TXa, TXb = 440, 540
d.polygon([(TXa - 6, B - 66), (TXb + 10, B - 84), (TXb + 10, B - 79), (TXa - 6, B - 60)], fill=P['cloth'])            # 油布棚
d.polygon([(TXa - 6, B - 60), (TXb + 10, B - 79), (TXb + 10, B - 77), (TXa - 6, B - 58)], fill=P['cloth_d'])
for i, x in enumerate(range(TXa, TXb + 8, 13)): d.line([(x, B - 60 - (x - TXa) * 0.19), (x, B - 56 - (x - TXa) * 0.19 + (i % 2))], fill=P['cloth_d'])
d.line([(TXa - 2, B - 60), (TXa - 2, B)], fill=P['wood']); d.line([(TXb + 6, B - 78), (TXb + 6, B)], fill=P['wood'])
idr.polygon([(TXa - 6, B - 60), (TXb + 10, B - 79), (TXb + 10, B), (TXa - 6, B)], fill=255)
lantern(488, B - 68, 3, lit=True, big=True)
# 泥灶 + 大铜壶 + 水汽
d.polygon([(452, B), (454, B - 20), (480, B - 20), (482, B)], fill=P['stone_d']); d.line([(454, B - 20), (480, B - 20)], fill=P['stone_l'])
d.rectangle((462, B - 9, 470, B - 3), fill=P['wood']); d.rectangle((464, B - 8, 468, B - 5), fill=P['glow']); d.point((466, B - 9), fill=P['lamp'])
d.ellipse((459, B - 33, 475, B - 20), fill=P['brass']); d.rectangle((464, B - 36, 470, B - 33), fill=P['brass']); d.line([(475, B - 28), (481, B - 33)], fill=P['brass'], width=2)
d.arc((461, B - 42, 473, B - 30), 180, 360, fill=P['wood'])
for (sx, sy) in [(482, B - 37), (484, B - 41), (483, B - 46), (486, B - 50), (485, B - 55)]: d.point((sx, sy), fill=P['paper']); d.point((sx + 1, sy - 1), fill=P['paper_d'])
# 条凳 + 矮桌 + 茶碗
d.rectangle((488, B - 16, 514, B - 14), fill=P['wood']); d.rectangle((490, B - 14, 491, B), fill=P['wood']); d.rectangle((511, B - 14, 512, B), fill=P['wood'])
d.rectangle((444, B - 12, 451, B - 11), fill=P['wood'])

# ================================================================== ② 送行亭（晒坪尽头，半个身子吊在山涧上，正对着塔）
PX0, PX1 = 652, 772
PT = B - 90
d.rectangle((PX0 - 4, B - 3, PX1 + 4, B), fill=P['stone']); d.line([(PX0 - 4, B - 3), (PX1 + 4, B - 3)], fill=P['stone_l'])
for x in (PX0, PX0 + 42, PX1 - 44, PX1 - 2): d.rectangle((x, PT, x + 2, B), fill=P['wood'])
d.rectangle((PX0, PT + 10, PX1, PT + 11), fill=P['wood'])
for x in (PX0, PX0 + 42, PX1 - 44, PX1 - 2):                                             # 雀替
    d.line([(x + 3, PT + 12), (x + 8, PT + 12)], fill=P['wood']); d.line([(x - 6, PT + 12), (x - 1, PT + 12)], fill=P['wood']); d.point((x + 3, PT + 13), fill=P['wood']); d.point((x - 1, PT + 13), fill=P['wood'])
# 美人靠（靠山涧一侧外撇）
d.line([(PX1 + 2, B - 1), (PX1 + 7, B - 20)], fill=P['wood'], width=2); d.line([(PX1 - 40, B - 20), (PX1 + 7, B - 20)], fill=P['wood'], width=2)
for x in range(PX1 - 38, PX1 + 2, 4): d.line([(x, B - 2), (x + (x - PX1 + 40) // 9, B - 19)], fill=P['wood'])
d.rectangle((PX1 - 42, B - 14, PX1 + 2, B - 13), fill=P['wood'])
d.rectangle((PX0 + 4, B - 15, PX0 + 40, B - 13), fill=P['wood']); d.rectangle((PX0 + 6, B - 13, PX0 + 7, B), fill=P['wood']); d.rectangle((PX0 + 37, B - 13, PX0 + 38, B), fill=P['wood'])
# 歇山小顶：两层檐，翘角，顶上一颗宝顶
eyp = roof(PX0 - 20, PX1 + 20, PT - 16, PT + 1, lift_l=9, lift_r=9, inset=30)
roof(PX0 + 22, PX1 - 22, PT - 38, PT - 19, lift_l=6, lift_r=6, inset=26)
d.rectangle((PX0 + 30, PT - 19, PX1 - 30, PT - 16), fill=P['wood'])
cxp = (PX0 + PX1) // 2
d.rectangle((cxp - 1, PT - 48, cxp + 1, PT - 41), fill=P['ridge_c']); d.ellipse((cxp - 3, PT - 53, cxp + 3, PT - 47), fill=P['ridge_c'])
for i, x in enumerate(range(PX0 + 12, PX1 - 4, 17)): lantern(x, PT + 12, 2 + (i * 3) % 5, big=(i % 3 == 1))   # 没点的送行白灯笼
idr.rectangle((PX0, PT, PX1, B), fill=255)

# ================================================================== ④ 风雨廊桥（跨山涧，通上半村；桥里挂满送过的人的名签，记事先生在这儿）
BX0, BX1 = RAV[0] + 14, RAV[1] - 14
# 伸臂木梁：两岸各三层木头一层比一层探得远，托住桥面（看得懂怎么撑住的）
for i in range(3):
    y = B + 4 + i * 6; ext = 40 - i * 12
    d.rectangle((BX0 - 6, y, BX0 + ext, y + 4), fill=P['wood']); d.rectangle((BX1 - ext, y, BX1 + 6, y + 4), fill=P['wood'])
    d.line([(BX0 - 6, y), (BX0 + ext, y)], fill=P['board']); d.line([(BX1 - ext, y), (BX1 + 6, y)], fill=P['board'])
d.rectangle((BX0, B, BX1, B + 3), fill=P['wood']); d.line([(BX0, B - 1), (BX1, B - 1)], fill=P['ground_edge']); d.line([(BX0, B), (BX1, B)], fill=mix(P['ground_edge'], P['wood'], 0.6))
RT = B - 74
posts = list(range(BX0 + 2, BX1, 25))
for x in posts: d.rectangle((x, RT, x + 2, B - 1), fill=P['wood'])
d.rectangle((BX0, RT + 12, BX1, RT + 13), fill=P['wood'])
d.rectangle((BX0 + 2, B - 17, BX1 - 2, B - 16), fill=P['wood'])
for x in range(BX0 + 5, BX1 - 2, 4): d.line([(x, B - 16), (x, B - 2)], fill=P['wood'])
# 名签：一张纸一个名字，挂在梁下，长短不齐（越靠近塔的一头越密）
r = random.Random(12)
for x in range(BX0 + 30, BX1 - 4, 3):
    if x in posts or x - 1 in posts or x - 2 in posts: continue
    dens = 0.45 + 0.5 * (x - BX0) / (BX1 - BX0)
    if r.random() > dens: continue
    L = r.randint(2, 9); y0 = RT + 14
    d.line([(x, y0), (x, y0 + L)], fill=P['wood'])
    c = mix(P['paper'], P['board'], r.choice([0.15, 0.3, 0.45]))
    d.rectangle((x, y0 + L, x + 1, y0 + L + r.randint(4, 7)), fill=c)
ey4 = roof(BX0 - 12, BX1 + 14, RT - 20, RT + 1, lift_l=6, lift_r=6, inset=20)
idr.rectangle((BX0, RT, BX1, B), fill=255)
# 记事先生的矮桌：一摞册子、一盏小灯、笔架
d.rectangle((BX0 + 8, B - 17, BX0 + 30, B - 15), fill=P['wood']); d.rectangle((BX0 + 10, B - 15, BX0 + 11, B - 1), fill=P['wood']); d.rectangle((BX0 + 27, B - 15, BX0 + 28, B - 1), fill=P['wood'])
d.rectangle((BX0 + 9, B - 23, BX0 + 16, B - 18), fill=P['paper_d']); d.line([(BX0 + 9, B - 21), (BX0 + 16, B - 21)], fill=P['wood']); d.rectangle((BX0 + 19, B - 19, BX0 + 26, B - 18), fill=P['paper'])
d.rectangle((BX0 + 29, B - 21, BX0 + 30, B - 18), fill=P['brass']); d.point((BX0 + 29, B - 23), fill=P['lamp']); d.point((BX0 + 29, B - 22), fill=P['glow'])
# 山涧：岸壁青苔 + 一线水
for y in range(B + 22, H):                                                               # 岸壁排水口挂下来的一线水
    d.point((EDGE_R[y] - 3 - (y - B) // 30, y), fill=hz(P['paper'], 0.35) if y % 5 else P['mist'])
for (vx, vy, L) in [(EDGE_L[B + 24] + 1, B + 24, 14), (EDGE_L[B + 40] + 1, B + 40, 9)]: d.line([(vx, vy), (vx + 1, vy + L)], fill=P['moss'])

# ================================================================== ⑤ 磨刀铺（上半村口）
MX0, MX1 = 918, 1052
MT = C1 - 88
frame_wall(MX0, MX1, MT - 70, C1, bays=[MX0, MX0 + 50, MX0 + 92, MX1 - 2])
d.rectangle((MX0, MT - 2, MX1, MT + 1), fill=P['wood'])
interior(MX0 + 3, MT + 2, MX0 + 92, C1, light=(MX0 + 54, C1 - 44), radius=76)
d.rectangle((MX0 + 50, MT + 2, MX0 + 52, C1), fill=P['wood'])
d.rectangle((MX0 + 3, C1 - 3, MX0 + 92, C1), fill=P['stone']); d.line([(MX0 + 3, C1 - 3), (MX0 + 92, C1 - 3)], fill=P['stone_l'])
for x in range(MX0 + 99, MX1 - 4, 7):                                                     # 右开间上着门板
    d.line([(x, MT + 16), (x, C1 - 1)], fill=P['wood'])
# 后墙刀架：一排等着取的刀（刀口一线亮）
d.rectangle((MX0 + 8, C1 - 70, MX0 + 46, C1 - 69), fill=P['wood']); d.rectangle((MX0 + 8, C1 - 34, MX0 + 46, C1 - 33), fill=P['wood'])
for i, x in enumerate(range(MX0 + 12, MX0 + 46, 6)):
    L = 26 + (i * 7) % 9
    d.line([(x, C1 - 68), (x, C1 - 68 + L)], fill=P['wood'], width=2); d.line([(x + 1, C1 - 62), (x + 1, C1 - 68 + L)], fill=mix(P['paper'], P['plaster'], 0.3))
    d.line([(x - 1, C1 - 62), (x + 2, C1 - 62)], fill=P['wood'])
# 脚踏大砂轮 + 滴水的竹筒
WXc, WYc = MX0 + 72, C1 - 20
d.line([(WXc - 13, C1 - 3), (WXc - 4, WYc)], fill=P['wood'], width=2); d.line([(WXc + 13, C1 - 3), (WXc + 4, WYc)], fill=P['wood'], width=2)
d.ellipse((WXc - 13, WYc - 13, WXc + 13, WYc + 13), fill=P['stone']); d.arc((WXc - 13, WYc - 13, WXc + 13, WYc + 13), 200, 330, fill=P['stone_l'])
d.ellipse((WXc - 9, WYc - 9, WXc + 9, WYc + 9), outline=P['stone_d']); d.rectangle((WXc - 2, WYc - 2, WXc + 2, WYc + 2), fill=P['wood'])
d.line([(WXc + 4, MT + 8), (WXc + 4, WYc - 24)], fill=P['wood']); d.rectangle((WXc + 1, WYc - 25, WXc + 7, WYc - 20), fill=P['straw']); d.point((WXc + 3, WYc - 17), fill=P['paper'])
# 楼上
lattice(MX0 + 14, MT - 50, MX0 + 40, MT - 24, lit=False); lattice(MX0 + 96, MT - 50, MX0 + 122, MT - 24, lit=True, dim=0.3)
eym = roof(MX0 - 22, MX1 + 20, MT - 70 - 40, MT - 69, lift_l=8, lift_r=5, inset=32)
d.rectangle((MX0, MT - 68, MX1, MT - 66), fill=P['wood'])
# 幌子：一把木头大刀，刀尖朝下
SXk = MX0 - 13
d.line([(MX0, MT + 6), (SXk - 4, MT + 6)], fill=P['wood']); d.line([(SXk, MT + 6), (SXk, MT + 10)], fill=P['wood'])
d.rectangle((SXk - 1, MT + 10, SXk + 1, MT + 18), fill=P['wood']); d.rectangle((SXk - 4, MT + 18, SXk + 4, MT + 19), fill=P['wood'])
d.polygon([(SXk - 3, MT + 20), (SXk + 3, MT + 20), (SXk + 3, MT + 46), (SXk - 3, MT + 54)], fill=P['board_l'])
d.line([(SXk + 3, MT + 20), (SXk + 3, MT + 46)], fill=P['paper_d']); d.line([(SXk - 3, MT + 20), (SXk - 3, MT + 54)], fill=P['wood'])
lantern(MX1 + 8, int(eym(MX1 + 8)) + 1, 6, big=True)
idr.rectangle((MX0, MT - 70, MX1, C1), fill=255)
# 水槽 + 磨刀石
d.rectangle((1010, C1 - 10, 1036, C1), fill=P['stone_d']); d.line([(1010, C1 - 10), (1036, C1 - 10)], fill=P['stone_l']); d.line([(1012, C1 - 9), (1034, C1 - 9)], fill=hz(P['mist'], 0.3))
moss_line(1006, 1040, C1 - 1, 9)

# ================================================================== ⑥ 灯笼铺（最高处，全村最亮：地图 / 捷径）
LX0, LX1 = 1132, 1216
LT = C2 - 86
frame_wall(LX0, LX1, LT - 64, C2, bays=[LX0, LX0 + 42, LX1 - 2])
d.rectangle((LX0 - 20, LT - 2, LX1 + 4, LT + 1), fill=P['wood'])
interior(LX0 + 3, LT + 2, LX1 - 2, C2, light=(LX0 + 40, C2 - 46), radius=80)
d.rectangle((LX0 + 42, LT + 2, LX0 + 44, C2), fill=P['wood'])
d.rectangle((LX0 + 3, C2 - 3, LX1 - 2, C2), fill=P['stone']); d.line([(LX0 + 3, C2 - 3), (LX1 - 2, C2 - 3)], fill=P['stone_l'])
for i, x in enumerate(range(LX0 + 9, LX1 - 4, 9)):                                         # 屋里挂的：有点了的，有糊好的，有只扎了骨架的
    L = 4 + (i * 7) % 15
    if i % 4 == 2:
        d.line([(x, LT + 6), (x, LT + 6 + L)], fill=P['wood']); d.ellipse((x - 3, LT + 7 + L, x + 3, LT + 15 + L), outline=P['wood']); d.line([(x, LT + 7 + L), (x, LT + 15 + L)], fill=P['wood'])
    else: lantern(x, LT + 6, L, lit=(i % 3 == 0), long_=(i % 5 == 4))
lattice(LX0 + 10, LT - 46, LX0 + 34, LT - 22, lit=True, dim=0.1); lattice(LX0 + 50, LT - 46, LX0 + 74, LT - 22, lit=True, dim=0.3)
eyl = roof(LX0 - 34, LX1 + 22, LT - 64 - 38, LT - 63, lift_l=10, lift_r=5, inset=30)
d.rectangle((LX0, LT - 62, LX1, LT - 60), fill=P['wood'])
# 门外晾灯的竹架，探到石阶上方：一串灯从高到低，把人往上引
d.line([(LX0 - 2, LT + 4), (LX0 - 58, LT + 22)], fill=P['straw']); d.line([(LX0 - 2, LT + 5), (LX0 - 58, LT + 23)], fill=P['wood'])
d.line([(LX0 - 56, LT + 22), (LX0 - 56, C1 - 0)], fill=P['straw']); d.rectangle((LX0 - 59, C1 - 3, LX0 - 54, C1), fill=P['stone'])
for i, x in enumerate(range(LX0 - 48, LX0 - 4, 11)):
    y = LT + 22 - (x - (LX0 - 58)) * 18 // 56
    lantern(x, y, 3 + (i * 5) % 7, lit=(i in (1, 3)), big=(i % 2 == 0))
idr.rectangle((LX0, LT - 64, LX1, C2), fill=255)

# ================================================================== ⑦ 守箱老人的箱笼堆 + 寨门（往塔的路从这里出村）
GX = 1262
d.rectangle((GX, C2 - 96, GX + 3, C2), fill=P['wood']); d.rectangle((GX - 3, C2 - 5, GX + 6, C2), fill=P['stone'])
d.rectangle((GX - 22, C2 - 84, W, C2 - 81), fill=P['wood']); d.rectangle((GX - 16, C2 - 76, W, C2 - 74), fill=P['wood'])
roof(GX - 30, W + 40, C2 - 108, C2 - 94, lift_l=7, lift_r=0, inset=12)
lantern(GX - 12, C2 - 80, 3, lit=True, big=True)
for (x, y, w, h) in [(1218, C2, 28, 16), (1244, C2, 20, 13), (1222, C2 - 19, 22, 13), (1229, C2 - 35, 16, 11)]: trunk(x, y, w, h)
moss_line(1214, 1268, C2 - 1, 11)

# ================================================================== 灯光落地（暖光只从敞开的铺面和灯里来）
warm_spill(SX0 + 4, SX1 + 24, A, depth=12, strength=0.5, reach=44)
warm_spill(MX0 - 6, MX0 + 92, C1, depth=10, strength=0.42, reach=30)
warm_spill(LX0 - 4, LX1, C2, depth=10, strength=0.45, reach=26)
warm_spill(456, 520, B, depth=8, strength=0.3, reach=24)

# ================================================================== 人
class Fig:
    """一个人：局部坐标 (dx 朝向为正, dy 向上为正)，画在独立图层上，最后合成并勾受光边。"""
    def __init__(s, x, foot, face=1):
        s.x, s.foot, s.f = x, foot, face
        s.im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def pt(s, p): return (s.x + s.f * p[0], s.foot - p[1])
    def poly(s, pts, col): s.d.polygon([s.pt(p) for p in pts], fill=col + (255,))
    def line(s, pts, col, w=1): s.d.line([s.pt(p) for p in pts], fill=col + (255,), width=w)
    def rect(s, x0, y0, x1, y1, col):
        a, b = s.pt((x0, y0)), s.pt((x1, y1)); s.d.rectangle((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), fill=col + (255,))
    def ell(s, x0, y0, x1, y1, col):
        a, b = s.pt((x0, y0)), s.pt((x1, y1)); s.d.ellipse((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), fill=col + (255,))
    def dot(s, x, y, col): s.d.point(s.pt((x, y)), fill=col + (255,))
    def stamp(s, rim='left', rimc=None, strength=1.0):
        global im, d
        al = np.array(s.im)[..., 3] > 0; a = arr(); src = np.array(s.im)[..., :3]
        a[al] = src[al]
        rimc = rimc or P['rim']
        ys, xs = np.nonzero(al)
        for y, x in zip(ys, xs):
            if y > s.foot - 3: continue
            nb = x - 1 if rim == 'left' else x + 1
            if 0 <= nb < W and not al[y, nb]: a[y, x] = mix(tuple(int(v) for v in src[y, x]), rimc, strength)
        put(a)
        d.line([(s.x - 7, s.foot + 1), (s.x + 7, s.foot + 1)], fill=mix(P['ground_edge'], P['ink'], 0.75))     # 接地影

N, IN, INL, HP, ST, PA = P['npc'], P['indigo'], P['indigo_l'], P['hemp'], P['straw'], P['paper']

def body_stand(f, h=55, robe=True, col=N, top=IN, wide=7):
    """站姿基本形：头 + 上衣 + 下摆/裤。h = 头顶高度。"""
    f.ell(-4, h, 4, h - 9, col)                                   # 头
    f.rect(-1, h - 9, 1, h - 11, col)                             # 颈
    f.poly([(-wide, h - 11), (wide, h - 11), (wide + 1, h - 30), (-wide - 1, h - 30)], top)     # 上衣
    if robe: f.poly([(-wide - 1, h - 30), (wide + 1, h - 30), (wide + 3, 0), (-wide - 3, 0)], col)
    else:
        f.poly([(-wide, h - 30), (-1, h - 30), (-2, 0), (-wide, 0)], col); f.poly([(1, h - 30), (wide, h - 30), (wide, 0), (2, 0)], col)
        f.rect(-wide - 1, 0, -1, 1, col); f.rect(1, 0, wide + 2, 1, col)

def douli(f, h, col=ST):                                          # 斗笠
    f.poly([(-11, h - 4), (11, h - 4), (2, h + 3), (-2, h + 3)], col); f.line([(-11, h - 5), (11, h - 5)], mix(col, N, 0.5))

# ---- 灯芯：坐在修锁台后，低头修锁（占位造型，形象未定）
f = Fig(190, A - 3, -1)
f.rect(-9, 0, 5, 14, P['wood']); f.rect(-10, 14, 6, 15, P['wood'])                     # 凳
f.poly([(-7, 15), (6, 15), (7, 37), (-6, 38)], IN)                                     # 上身前倾
f.poly([(-6, 15), (12, 15), (13, 0), (8, 0), (7, 10), (-6, 10)], N)                    # 腿
f.ell(2, 47, 10, 38, N); f.ell(-1, 49, 4, 44, N)                                       # 头（低着）+ 发髻
f.line([(5, 33), (15, 28), (22, 29)], IN, 2); f.dot(23, 29, P['hemp'])                 # 伸向台面的手
f.line([(-5, 37), (-7, 20)], PA)                                                       # 一条浅色围裙带
f.stamp('right', strength=0.9)
# ---- 猫「螺丝」：蜷在门槛石上
d.ellipse((216, A - 9, 229, A - 3), fill=P['npc']); d.ellipse((225, A - 12, 231, A - 6), fill=P['npc']); d.point((226, A - 13), fill=P['npc']); d.point((230, A - 13), fill=P['npc'])
d.line([(214, A - 4), (219, A - 3)], fill=P['npc']); d.line([(217, A - 9), (227, A - 9)], fill=P['rim'])

# ---- 茶摊嫂：提长嘴铜壶续水
f = Fig(532, B, -1)
body_stand(f, 53, robe=True, top=IN)
f.line([(-3, 53), (3, 53)], PA); f.line([(-4, 52), (-4, 49)], PA)                                                              # 白头帕
f.poly([(-5, 30), (5, 30), (6, 6), (-6, 6)], HP)                                       # 围裙
f.line([(6, 40), (12, 36)], IN, 2)
f.ell(10, 39, 17, 32, P['brass']); f.line([(16, 37), (27, 43)], P['brass'])    # 长嘴壶
f.stamp('right', strength=0.8)
# ---- 喝茶的过路人：戴斗笠，背篓放在脚边
f = Fig(500, B, 1)
f.poly([(-6, 16), (6, 16), (7, 38), (-5, 39)], N); f.ell(-3, 47, 5, 38, N); douli(f, 47)
f.poly([(-5, 16), (12, 16), (13, 0), (8, 0), (7, 11), (-5, 11)], N)
f.line([(5, 32), (12, 30)], N, 2); f.rect(12, 32, 15, 30, PA)                          # 端着碗
f.stamp('left', strength=0.7)
d.polygon([(516, B), (514, B - 15), (525, B - 15), (523, B)], fill=P['straw']); d.line([(514, B - 15), (525, B - 15)], fill=P['wood'])
for y in range(B - 12, B, 4): d.line([(515, y), (524, y)], fill=mix(P['straw'], P['wood'], 0.5))

# ---- 送行的一家：老太太坐着，男人提着没点的白灯笼站着，孩子踩在靠凳上指塔
f = Fig(716, B - 3, 1)                                                                     # 男人
body_stand(f, 56, robe=True, top=N, wide=7)
f.line([(6, 42), (12, 34)], N, 2); f.line([(12, 52), (12, 20)], P['wood'])              # 灯竿
f.stamp('left', rimc=P['rim_cool'], strength=0.55)
lantern(728, B - 52, 2, big=True)
f = Fig(690, B - 3, 1)                                                                     # 老太太（坐）
f.poly([(-7, 15), (6, 15), (6, 36), (-5, 38)], IN); f.ell(-3, 46, 5, 37, N); f.line([(-3, 45), (4, 45)], PA); f.line([(-4, 44), (-4, 41)], PA)
f.poly([(-6, 15), (11, 15), (12, 0), (7, 0), (6, 10), (-6, 10)], N)
f.line([(13, 30), (15, 0)], P['wood'])                                                 # 拐杖
f.stamp('left', rimc=P['rim_cool'], strength=0.5)
f = Fig(752, B - 14, 1)                                                                # 孩子（站在靠凳上）
f.ell(-3, 36, 4, 28, N); f.poly([(-5, 28), (5, 28), (6, 12), (-6, 12)], HP); f.poly([(-5, 12), (5, 12), (5, 0), (-5, 0)], N)
f.line([(4, 25), (13, 31)], HP, 2)                                                     # 手指着塔
f.dot(0, 37, N); f.dot(1, 38, N)                                                       # 小辫
f.stamp('left', rimc=P['rim_cool'], strength=0.5)

# ---- 记事先生：坐在桥头矮桌后，提笔
f = Fig(BX0 + 44, B - 1, -1)
f.rect(-8, 0, 4, 13, P['wood'])
f.poly([(-7, 14), (6, 14), (8, 36), (-4, 38)], HP); f.ell(0, 47, 8, 38, N); f.rect(1, 50, 7, 46, N); f.rect(-1, 47, 9, 46, N)   # 长衫 + 小帽
f.poly([(-6, 14), (10, 14), (11, 0), (6, 0), (5, 9), (-6, 9)], HP)
f.line([(6, 31), (15, 24)], HP, 2); f.line([(16, 28), (15, 20)], P['wood'])              # 笔
f.line([(4, 37), (6, 30)], PA)                                                         # 一绺白须
f.stamp('right', strength=0.6)

# ---- 磨刀匠：宽肩、皮围裙、弓着身把刀压在砂轮上
f = Fig(MX0 + 50, C1 - 3, 1)
f.poly([(-7, 0), (-1, 0), (0, 24), (-8, 26)], N); f.poly([(2, 0), (9, 0), (7, 24), (0, 24)], N)
f.poly([(-9, 24), (7, 22), (14, 44), (0, 50), (-8, 44)], N)                            # 前倾的躯干
f.poly([(-2, 26), (8, 23), (12, 40), (4, 43)], P['cloth'])                             # 皮围裙
f.ell(8, 56, 17, 47, N); f.line([(9, 55), (15, 55)], PA)                                     # 头 + 头巾
f.line([(10, 42), (20, 30)], N, 3); f.line([(4, 44), (16, 28)], N, 3)                    # 两条胳膊
f.line([(12, 30), (30, 22)], P['paper'], 1); f.line([(12, 31), (20, 28)], P['wood'], 2)  # 刀
f.stamp('left', strength=0.9)
d.point((MX0 + 82, C1 - 28), fill=P['lamp']); d.point((MX0 + 85, C1 - 31), fill=P['glow']); d.point((MX0 + 87, C1 - 26), fill=P['glow'])   # 两三点火星

# ---- 灯笼匠：坐在铺口小凳上扎一只大灯的竹骨架
f = Fig(LX0 + 26, C2 - 3, 1)
f.rect(-8, 0, 4, 11, P['wood'])
f.poly([(-7, 12), (6, 12), (7, 34), (-5, 36)], IN); f.ell(-2, 45, 6, 36, N); f.ell(-5, 46, 0, 41, N)
f.poly([(-6, 12), (11, 12), (12, 0), (7, 0), (6, 8), (-6, 8)], N)
f.line([(5, 30), (13, 26)], IN, 2)
f.stamp('right', strength=0.85)
cx_, cy_ = LX0 + 50, C2 - 22                                                           # 竹骨架（没糊纸，透着后墙）
for rx in (11, 7, 2): d.ellipse((cx_ - rx, cy_ - 13, cx_ + rx, cy_ + 13), outline=P['straw'])
d.line([(cx_ - 11, cy_), (cx_ + 11, cy_)], fill=P['straw']); d.line([(cx_ - 9, cy_ - 7), (cx_ + 9, cy_ - 7)], fill=P['straw']); d.line([(cx_ - 9, cy_ + 7), (cx_ + 9, cy_ + 7)], fill=P['straw'])

# ---- 守箱老人：披蓑衣戴斗笠，坐在自家没拆的箱笼上抽旱烟
f = Fig(1232, C2 - 32, -1)
f.poly([(-9, 0), (8, 0), (10, 8), (7, 24), (-6, 26), (-11, 8)], ST)                     # 蓑衣（下缘毛刺）
for x in range(-10, 10, 3): f.line([(x, 0), (x, -3)], ST)
f.ell(-1, 33, 7, 25, N); douli(f, 33)
f.poly([(2, 2), (14, 2), (15, -14), (10, -14), (9, -3), (2, -3)], N)                    # 垂着的腿
f.line([(6, 22), (18, 18)], P['wood']); f.dot(19, 18, P['glow'])                         # 旱烟杆 + 一点火
f.stamp('right', rimc=P['rim'], strength=0.5)

# ---- 背背篓上坡的村民（石阶上，路是活的）
f = Fig(1092, C1 - 14, 1)
body_stand(f, 53, robe=False, top=IN, wide=6); douli(f, 53)
f.poly([(-14, 44), (-6, 44), (-7, 24), (-12, 24)], ST); f.line([(-14, 44), (-6, 44)], P['wood'])
f.rect(-13, 48, -8, 44, P['paper_d'])
f.stamp('right', strength=0.5)

# ---- 鸡（晒坪上两只，啄食）
for (x, s) in [(566, 1), (642, -1)]:
    d.ellipse((x - 3, B - 6, x + 3, B - 1), fill=P['hemp']); d.rectangle((min(x + 2 * s, x + 3 * s), B - 8, max(x + 2 * s, x + 3 * s), B - 6), fill=P['hemp']); d.point((x + 4 * s, B - 3 if s > 0 else B - 7), fill=P['brass']); d.point((x, B), fill=P['wood'])

# ---- 主角：无面送行人 v2，刚出铺子，站在低街上（身后是平的灰石堡坎）
FX = 292
fig = figure60(flip=False); fw, fh = fig.size; fm = np.array(fig) > 0
ox, oy = FX - fw // 2, A - fh + 2
a = arr()
for y in range(fh):
    for x in range(fw):
        if fm[y, x]:
            left = x == 0 or not fm[y, x - 1]
            a[oy + y, ox + x] = P['rim'] if (left and y < fh - 4) else P['ink']
put(a)
d.line([(FX - 13, A + 1), (FX + 13, A + 1)], fill=mix(P['ground'], P['ink'], 0.6))

# ================================================================== 前景框景（只压四角和底边，不挡路）
fgP = dict(tile=P['fg'], tile_hi=P['fg2'], tile_lo=(10, 10, 12), ridge_c=(8, 8, 10))
roof(1150, 1340, -34, 24, lift_l=10, lift_r=0, cols=fgP, inset=4)                         # 右上角一角暗檐
d.line([(1186, 26), (1186, 36)], fill=(10, 10, 12)); d.ellipse((1181, 37, 1191, 50), fill=(24, 24, 27)); d.line([(1186, 51), (1186, 56)], fill=(14, 14, 16))
roof(430, 660, 338, 376, lift_l=6, lift_r=6, cols=fgP, inset=40)                          # 坡下人家的屋脊（村子还在往下延伸）
roof(590, 740, 350, 384, lift_l=4, lift_r=4, cols=fgP, inset=30)
d.rectangle((470, 324, 476, 342), fill=P['fg']); d.rectangle((468, 322, 478, 324), fill=P['fg'])                    # 烟囱
roof(950, 1120, 336, 374, lift_l=6, lift_r=6, cols=fgP, inset=36)
d.polygon([(0, 352), (36, 350), (60, 356), (70, 360), (0, 360)], fill=P['fg'])
# 左上：前景一枝老树杈
d.line([(0, 30), (40, 18), (70, 22), (96, 14)], fill=P['fg'], width=3); d.line([(40, 18), (58, 4)], fill=P['fg'], width=2); d.line([(70, 22), (88, 32)], fill=P['fg'], width=2)
d.polygon([(0, 0), (30, 0), (10, 26), (0, 34)], fill=P['fg'])

# ================================================================== 雨（檐下和室内不落）+ 檐口滴水
a = arr().astype(np.int16); r = random.Random(77); col = np.array(P['rain']); inside = np.array(INTERIOR) > 0
for _ in range(int(W * H * 0.0013)):
    x = r.randrange(W); y = r.randrange(H); L = r.randint(4, 8)
    for k in range(L):
        yy = y + k; xx = x - k // 6
        if 0 <= yy < H and 0 <= xx < W and not inside[yy, xx]: a[yy, xx] = a[yy, xx] * 0.68 + col * 0.32
put(a)
im.save(OUT); print('saved', OUT)
