# 烛城建筑语言：蜡（肉）+ 灯罩格栅（骨）
# 全部在 640x360 原生像素网格上绘制（与 60px 主角同一尺度），最后整数倍放大。
import math, random
import numpy as np
from PIL import Image, ImageDraw

W, H = 640, 360

def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

class Canvas:
    def __init__(self, bg):
        self.im = Image.new('RGB', (W, H), bg)
        self.d = ImageDraw.Draw(self.im)
    @property
    def px(self):
        return self.im.load()
    def a(self):
        return np.array(self.im)
    def put(self, arr):
        self.im = Image.fromarray(arr); self.d = ImageDraw.Draw(self.im)

def noise1(n, seed, smooth=6):
    r = random.Random(seed)
    v = [r.random() for _ in range(n // smooth + 3)]
    out = []
    for i in range(n):
        k = i / smooth; j = int(k); f = k - j; f = f * f * (3 - 2 * f)
        out.append(v[j] * (1 - f) + v[j + 1] * f)
    return out

# ---------------------------------------------------------------- 罩屋（灯罩屋）
FLAME_HOLE = [(1, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2), (1, 3)]   # 烛焰/蜡滴形椭圆镂孔（城市签名母题）

class LanternHouse:
    """一栋“罩屋”：多层八角灯罩笼体错位叠搭（歪斜），顶一顶褶边灯罩檐，肋脚吊起落在蜡垫上。
    tiers: [(h, hw_bottom, hw_top, dx)] 自下而上；lean: 每升高 1px 横移多少。"""
    def __init__(self, cx, base_y, tiers, wax=0.1, brim=10, hood_h=8, legs=14, seed=1,
                 finial=True, lean=0.0, facets=4):
        self.cx, self.base_y, self.tiers = cx, base_y, tiers
        self.wax, self.brim, self.hood_h, self.legs = wax, brim, hood_h, legs
        self.seed, self.finial, self.lean, self.facets = seed, finial, lean, facets
        self.geo = []; y = base_y - legs; ox = 0
        for (h, hb, ht, dx) in tiers:
            ox += dx; self.geo.append((y - h, y, hb, ht, ox)); y -= h
        self.top = y
        self.top_cx = self.X(0, self.top) + self.geo[-1][4]
    def X(self, dx, y):
        return self.cx + dx + self.lean * (self.base_y - y)
    def hw(self, ti, y):
        y0, y1, hb, ht, ox = self.geo[ti]
        t = (y - y0) / max(1, y1 - y0)          # 0 top .. 1 bottom
        return ht + (hb - ht) * t + 1.6 * math.sin(math.pi * t)
    def angs(self):
        n = self.facets
        return [-math.pi / 2 + math.pi * k / n for k in range(n + 1)]

    def draw(self, cv, P, lit=(), holes=(), light_from=None):
        d = cv.d; px = cv.px; ink = P['rib_dark']
        sil = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(sil)
        angs = self.angs(); n = self.facets
        # facet shades: lit from the sky (upper-left), darker toward the right edge
        shades = [mix(P['membrane'], P['membrane_d'], v) for v in
                  ([0.1, 0.0, 0.35, 0.8] if n == 4 else [0.2, 0.0, 0.0, 0.3, 0.6, 0.9][:n])]
        # stilts + cross braces
        y0b, y1b, hb, ht, ox = self.geo[0]
        feet = []
        for k in (0, n // 2, n):
            if n // 2 == k and n < 4: continue
            xt = self.X(ox, y1b) + hb * math.sin(angs[k]) * 0.92
            xb = self.X(ox, self.base_y) + (hb + 3) * math.sin(angs[k]) * 0.92
            d.line([(xt, y1b), (xb, self.base_y)], fill=ink, width=2)
            sd.line([(xt, y1b), (xb, self.base_y)], fill=255, width=2)
            feet.append(xb)
        if self.legs > 10 and len(feet) >= 2:
            ym = y1b + self.legs * 0.45
            d.line([(feet[0], self.base_y - 2), (self.X(ox, ym) , ym)], fill=P['rib'])
            d.line([(feet[-1], self.base_y - 2), (self.X(ox, ym), ym)], fill=P['rib'])
        self.feet = feet
        for ti, (y0, y1, hb, ht, ox) in enumerate(self.geo):
            L, R = [], []
            for y in range(y0, y1 + 1):
                c = self.X(ox, y); h = self.hw(ti, y)
                for k in range(n):
                    xa = c + h * math.sin(angs[k]); xb = c + h * math.sin(angs[k + 1])
                    d.line([(xa, y), (xb, y)], fill=shades[k])
                L.append((c - h, y)); R.append((c + h, y))
            sd.polygon(L + R[::-1], fill=255)
            # lit window panels: warm membrane + dark lattice grid
            for (lt, k, f0, f1) in lit:
                if lt != ti: continue
                ya = int(y0 + (y1 - y0) * f0); yb = int(y0 + (y1 - y0) * f1)
                for y in range(ya, yb + 1):
                    c = self.X(ox, y); h = self.hw(ti, y)
                    xa = c + h * math.sin(angs[k]); xb = c + h * math.sin(angs[k + 1])
                    for x in range(int(math.ceil(xa)) + 1, int(xb)):
                        gx = (x - y) % 6 == 0; gy = (x + y) % 6 == 0
                        px[x, y] = P['rib'] if (gx or gy or y in (ya, yb)) else P['panel_lit']
            # flame-shaped perforations leaking light (signature motif)
            for (lt, k, f0, f1, col) in holes:
                if lt != ti: continue
                ya = int(y0 + (y1 - y0) * f0); yb = int(y0 + (y1 - y0) * f1)
                row = 0
                for y in range(ya, yb - 4, 8):
                    c = self.X(ox, y); h = self.hw(ti, y)
                    xa = c + h * math.sin(angs[k]); xb = c + h * math.sin(angs[k + 1])
                    off = 3 if row % 2 else 0
                    for x in range(int(xa) + 2 + off, int(xb) - 3, 7):
                        for (dx, dy) in FLAME_HOLE:
                            px[x + dx, y + dy] = col
                    row += 1
            # facet edges = ribs (bone)
            for k, a in enumerate(angs):
                pts = [(self.X(ox, y) + self.hw(ti, y) * math.sin(a), y) for y in range(y0, y1 + 1)]
                d.line(pts, fill=ink if k in (0, n) else P['rib'], width=1)
            # ring bands with bracket stubs (structure carrying the next tier)
            for (yy, hh) in ((y1, hb), (y0, ht)):
                c = self.X(ox, yy)
                d.rectangle((c - hh - 2, yy - 1, c + hh + 2, yy + 1), fill=ink)
                sd.rectangle((c - hh - 2, yy - 1, c + hh + 2, yy + 1), fill=255)
                for k in (0, n):
                    xs = c + (hh + 2) * math.sin(angs[k])
                    s = -1 if k == 0 else 1
                    d.polygon([(xs, yy - 1), (xs + 3 * s, yy - 1), (xs, yy + 4)], fill=ink)
        # hood: wide shallow shade with pleated (scalloped) brim
        top = self.top; c = self.top_cx; ht = self.geo[-1][3]
        bx = ht + self.brim; hh = self.hood_h
        hood = []
        for i in range(0, 41):
            u = i / 40; hood.append((c - bx * u, top + 2 - hh * (1 - u) ** 2.2))
        hood = hood[::-1] + [(c + bx * (i / 40), top + 2 - hh * (1 - i / 40) ** 2.2) for i in range(41)]
        self.hood_poly = hood
        d.polygon(hood, fill=P['hood']); sd.polygon(hood, fill=255)
        for i in range(int(-bx), int(bx) + 1):   # pleats: tiny scallops hang under the brim
            if i % 4 == 0:
                d.line([(c + i, top + 2), (c + i, top + 3)], fill=P['hood'])
                sd.line([(c + i, top + 2), (c + i, top + 3)], fill=255)
        d.line([(c - bx, top + 2), (c + bx, top + 2)], fill=ink)
        for k in range(-4, 5):
            pts = [(c + k * bx / 4.0 * u, top + 2 - hh * (1 - abs(k) / 4.0 * u) ** 2.2) for u in [i / 12 for i in range(13)]]
            d.line(pts, fill=ink)
        if self.finial:
            d.rectangle((c - 1, top - hh - 5, c + 1, top - hh), fill=ink)
            d.rectangle((c - 3, top - hh - 6, c + 3, top - hh - 5), fill=ink)
            sd.rectangle((c - 3, top - hh - 6, c + 3, top - hh), fill=255)
        self.sil = sil
        return sil

    # ---- wax: seal drips at joints, curtains from the brim, pooled mounds at the base
    def wax_mask(self, extra_spread=0):
        w = self.wax; rnd = random.Random(self.seed * 7 + 3)
        m = Image.new('L', (W, H), 0); md = ImageDraw.Draw(m)
        def drip(x, y, L, wd):
            wd = max(1, wd); r = wd / 2
            md.rectangle((x - r, y, x + r - (1 if wd > 1 else 0), y + L), fill=255)
            if wd >= 2: md.ellipse((x - r - 0.5, y + L - r, x + r + 0.5, y + L + r + 1), fill=255)
            else: md.point((x, y + L + 1), fill=255)
        angs = self.angs()
        # 1) every joint gets sealed with wax (always; small early, thick late)
        for (y0, y1, hb, ht, ox) in self.geo:
            for (yy, hh) in ((y1, hb), (y0, ht)):
                c = self.X(ox, yy)
                if w > 0.3: md.rounded_rectangle((c - hh - 3, yy - 2, c + hh + 3, yy + 2 + int(w * 3)), radius=2, fill=255)
                for a in angs:
                    if rnd.random() < 0.3 - w * 0.3: continue
                    x = int(c + (hh + 1) * math.sin(a))
                    L = int(1 + rnd.random() * (2 + 30 * w * w))
                    drip(x, yy, L, 1 + int(w * 3 + rnd.random() * w * 3))
                if w > 0.3:   # extra strands along the ring
                    for x in range(int(c - hh), int(c + hh), 5 + rnd.randint(0, 4)):
                        if rnd.random() < w: drip(x, yy, int(rnd.random() * 26 * w * w), 2 + rnd.randint(0, int(3 * w)))
        # 2) curtains from the shade brim: discrete drips of varied width, short sheet between
        top = self.top; c = self.top_cx; ht = self.geo[-1][3]; bx = ht + self.brim
        x = c - bx
        while x < c + bx:
            wd = 1 + int(rnd.random() * (1 + 6 * w)); u = abs(x - c) / bx
            L = int((2 + rnd.random() ** 2 * 70 * w * w) * (0.5 + 0.5 * (1 - u)) + rnd.random() * 3)
            if w < 0.2 and rnd.random() < 0.55: L = 1
            drip(x, top + 1, L, wd)
            x += wd + rnd.randint(1, 3 + int(3 * (1 - w)))
        if w > 0.3:
            md.rectangle((c - bx, top + 1, c + bx, top + 3 + int(w * 5)), fill=255)
        if w > 0.35:
            md.polygon([(xx, yy + 1) for xx, yy in self.hood_poly], fill=255)
            if w > 0.55:  # the shade has become a candle top: a rounded crown (wick drawn by caller)
                hh = self.hood_h
                md.ellipse((c - ht * 0.55, top - hh - 6, c + ht * 0.55, top - hh + 4), fill=255)
        # 3) base: pad under each foot; grows into rounded mounds that swallow the stilts
        y0b, y1b, hb, ht0, ox = self.geo[0]
        cb = self.X(ox, self.base_y)
        for f in getattr(self, 'feet', []):
            md.ellipse((f - 4 - 3 * w, self.base_y - 3 - 2 * w, f + 4 + 3 * w, self.base_y + 1), fill=255)
        if w > 0.15:
            hmax = (self.base_y - self.top) * (w ** 1.6) * 0.85
            spread = hb + 4 + w * 30 + extra_spread
            for i in range(5):
                mx = cb + (rnd.random() - 0.5) * spread * 1.1
                mh = hmax * (0.45 + 0.55 * rnd.random()) * (1 - abs(mx - cb) / spread * 0.6)
                mw = spread * (0.35 + 0.3 * rnd.random())
                md.ellipse((mx - mw, self.base_y - mh, mx + mw, self.base_y + mh), fill=255)
            md.ellipse((cb - spread - 10, self.base_y - 4, cb + spread + 10, self.base_y + 4), fill=255)
        md.rectangle((0, self.base_y + 1, W, H), fill=0)
        return m

def apply_wax(cv, mask, P, glow=None, glow_r=60, sil_hint=None):
    """mask: L image. 着色：顶边 1px 高光，底边 1px 暗，内部按离灯远近半透出暖光。"""
    a = cv.a(); m = np.array(mask) > 0
    up = np.zeros_like(m); up[1:] = m[:-1]
    dn = np.zeros_like(m); dn[:-1] = m[1:]
    lf = np.zeros_like(m); lf[:, 1:] = m[:, :-1]
    ys, xs = np.nonzero(m)
    base = np.array(P['wax']); sh = np.array(P['wax_d']); hi = np.array(P['wax_hi'])
    gl = np.array(P['wax_glow'])
    for y, x in zip(ys, xs):
        c = base.copy()
        if glow is not None:
            dd = math.hypot(x - glow[0], y - glow[1])
            t = max(0.0, 1 - dd / glow_r)
            c = base + (gl - base) * (t ** 1.4)
        if not dn[y, x]: c = sh * 0.6 + c * 0.4
        elif not lf[y, x]: c = sh * 0.5 + c * 0.5
        if not up[y, x]: c = hi * 0.7 + c * 0.3
        a[y, x] = c.astype(np.uint8)
    cv.put(a)

def rain(cv, seed, color, density=0.0016, length=(4, 8), avoid=None, alpha=0.45):
    a = cv.a().astype(np.int16); r = random.Random(seed)
    n = int(W * H * density); col = np.array(color)
    for _ in range(n):
        x = r.randrange(W); y = r.randrange(H); L = r.randint(*length)
        if avoid and avoid(x, y): continue
        for k in range(L):
            yy = y + k; xx = x - k // 6
            if 0 <= yy < H and 0 <= xx < W:
                a[yy, xx] = (a[yy, xx] * (1 - alpha) + col * alpha)
    cv.put(a.clip(0, 255).astype(np.uint8))

def figure60(flip=False, widen=1.5):
    """主角 v2（无面送行人）60px 剪影 + 刀，取自 protagonist-redesign/src/fig.py。"""
    import sys, os
    sys.path.insert(0, os.path.dirname(__file__))
    from fig import figure_mask, blade
    m = figure_mask(400, 680, forearm=True); blade(ImageDraw.Draw(m))
    s = m.resize((int(round(40 * widen)), 68), Image.BOX).point(lambda v: 255 if v > 110 else 0)   # 12-15: 原草图到 60px 后肩宽只有 8px，像火柴棍；横向放宽到约 13px 肩宽
    if flip: s = s.transpose(Image.FLIP_LEFT_RIGHT)
    return s


# ---------------------------------------------------------------- 蜡泪：一股一股往下流的蜡（柱状明暗，末端圆滴，落地摊开）
def wax_strands(hs, extra=0.0):
    """按蜡占比生成蜡股: (x, y0, L, wd)。来源：灯罩檐、每道环箍；长的一直流到地面摊开。"""
    w = min(1.0, hs.wax + extra); r = random.Random(hs.seed * 13 + 1); out = []
    ground = hs.base_y
    def on_wall(x, y):
        try: return hs.sil.getpixel((int(x), int(y) + 6)) > 0 and hs.sil.getpixel((int(x), int(y) + 30)) > 0
        except Exception: return False
    def src(xa, xb, y, density, maxlen):
        x = xa
        while x < xb:
            wd = 2 + int((r.random() ** 1.5) * (2 + 9 * w))
            if r.random() < density:
                ml = maxlen if on_wall(x, y) else min(maxlen, 6 + 46 * w)
                L = int(2 + (r.random() ** 1.3) * ml)
                out.append((x, y, min(L, ground - y), wd))
            x += max(2, int(wd * (0.5 + 0.6 * r.random())) + int((1 - w) * 6 * r.random()))
    c = hs.top_cx; ht = hs.geo[-1][3]; bx = ht + hs.brim
    src(c - bx, c + bx, hs.top + 1, 0.25 + 0.75 * w, 4 + w * w * (ground - hs.top) * 1.2)
    for (y0, y1, hb, ht_, ox) in hs.geo:
        for (yy, hh) in ((y1, hb), (y0, ht_)):
            cc = hs.X(ox, yy)
            src(cc - hh - 2, cc + hh + 2, yy + 1, 0.12 + 0.8 * w, 3 + w * w * (ground - yy) * 1.1)
    return out

def render_wax(cv, hs, strands, P, glow=None, glow_r=60, pool=True):
    a = cv.a().astype(float)
    wax, wd_, hi, gl = (np.array(P[k], float) for k in ('wax', 'wax_d', 'wax_hi', 'wax_glow'))
    w = hs.wax
    def shade(x, y, t, edge_top=False):
        t = min(1.0, max(0.0, t)); c = wd_ + (wax - wd_) * (math.sin(math.pi * t) ** 0.6)
        if 0.18 < t < 0.42: c = c * 0.6 + hi * 0.4          # glossy streak (sky light from upper left)
        if glow is not None:
            dd = math.hypot(x - glow[0], y - glow[1]); g = max(0.0, 1 - dd / glow_r) ** 1.5
            c = c + (gl - c) * g
        if edge_top: c = c * 0.3 + hi * 0.7
        return c
    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H: a[y, x] = c
    # crown + rings first (sheets), then strands over them
    rings = []
    if w > 0.3:
        for (y0, y1, hb, ht, ox) in hs.geo:
            for (yy, hh) in ((y1, hb), (y0, ht)):
                rings.append((hs.X(ox, yy), yy, hh + 3, 2 + int(w * 3)))
        c = hs.top_cx; ht = hs.geo[-1][3]; bx = ht + hs.brim
        rings.append((c, hs.top + 1, bx, 2 + int(w * 4)))
    for (cx, yy, hh, th) in rings:
        for y in range(yy - 1, yy + th):
            for x in range(int(cx - hh), int(cx + hh) + 1):
                put(x, y, shade(x, y, 0.5, edge_top=(y == yy - 1)))
    if w > 0.35 and hasattr(hs, 'hood_poly'):   # hood fully coated
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(hs.hood_poly, fill=255)
        if w > 0.55:
            c = hs.top_cx; ht = hs.geo[-1][3]; hh = hs.hood_h
            ImageDraw.Draw(m).ellipse((c - ht * 0.55, hs.top - hh - 6, c + ht * 0.55, hs.top - hh + 4), fill=255)
        mm = np.array(m) > 0
        for y, x in zip(*np.nonzero(mm)):
            top = y == 0 or not mm[y - 1, x]
            t = 0.5 + 0.4 * math.sin((x - hs.top_cx) / 9.0)
            a[y, x] = shade(x, y, t, edge_top=top)
    for (x0, y0, L, wd) in strands:
        x0 = int(x0); reach = y0 + L >= hs.base_y - 1
        for y in range(y0, y0 + L + 1):
            # strands thicken a little as they run down; feet flare where they meet the ground
            grow = int((y - y0) / 22) if w > 0.4 else 0
            flare = max(0, 4 - (hs.base_y - y)) * 2 if reach else 0
            ww = wd + grow + flare; xl = x0 - (grow + flare) // 2
            for x in range(xl, xl + ww):
                put(x, y, shade(x, y, (x - xl + 0.5) / ww))
        if not reach and wd >= 2:   # rounded drop at the tip
            ww = wd + (int(L / 22) if w > 0.4 else 0); xl = x0 - (ww - wd) // 2
            for x in range(xl, xl + ww):
                put(x, y0 + L + 1, shade(x, y0 + L + 1, (x - xl + 0.5) / ww) * 0.85)
            for x in range(xl + 1, xl + ww - 1):
                put(x, y0 + L + 2, wd_ * 0.9)
    if w > 0.45:  # built-up wax at the foot: rounded stub columns swallowing the stilts
        r = random.Random(hs.seed + 77)
        y0b, y1b, hb, ht0, ox = hs.geo[0]; cb = hs.X(ox, hs.base_y)
        spread = hb + 10 + w * 18
        cols = []
        for i in range(int(10 + 16 * w)):
            x = cb + (r.random() * 2 - 1) * spread
            u = abs(x - cb) / spread
            hgt = int((hs.base_y - y1b + 46) * (1 - u ** 1.6) * (0.4 + 0.8 * r.random()) * w)
            cols.append((x, hgt, 4 + int(r.random() * 9)))
        cols.sort(key=lambda c: -c[1])
        for (x, hgt, wd) in cols:
            xl = int(x - wd / 2); yt = hs.base_y - hgt
            for y in range(yt, hs.base_y + 1):
                for xx in range(xl, xl + wd):
                    t = (xx - xl + 0.5) / wd
                    # rounded top: corners cut
                    if y == yt and (t < 0.25 or t > 0.75): continue
                    if y == yt + 1 and (t < 0.1 or t > 0.9): continue
                    put(xx, y, shade(xx, y, t, edge_top=(y <= yt + 1)))
    if pool:  # thin pooled sheet along the ground: grounds the house (08 §4.2)
        y0b, y1b, hb, ht0, ox = hs.geo[0]; cb = hs.X(ox, hs.base_y)
        spread = hb + 6 + w * 40
        th = 1 + int(w * 5)
        for y in range(hs.base_y - th, hs.base_y + 1):
            k = (hs.base_y - y) / max(1, th)
            half = spread * math.sqrt(max(0, 1 - k * k))
            for x in range(int(cb - half), int(cb + half) + 1):
                put(x, y, shade(x, y, 0.55, edge_top=(y == hs.base_y - th)))
        for f in getattr(hs, 'feet', []):
            for y in range(hs.base_y - 3, hs.base_y + 1):
                for x in range(int(f) - 3, int(f) + 4):
                    put(x, y, shade(x, y, (x - f + 3.5) / 7, edge_top=(y == hs.base_y - 3)))
    cv.put(a.clip(0, 255).astype(np.uint8))
