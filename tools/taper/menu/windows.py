"""选档那一页窗里的那一块，写进 taper/ui/menu/：
  window.webp  点着灯的样子：土墙、台子的边、灯座，没有影子。只有火苗周围一圈是黄的，再远就是灰的
  shade.webp   影子：红的是她，绿的是猫
  flame.webp   灯上那点火：红的是外焰，绿的是里头亮的芯
哪扇亮、她的影子剩几成、外头的墙和雨，都在 windows.gdshader 里算。她的脸就是修锁铺墙上那道影子的（tools/taper/world/shop.py），别处照这一页的大小重画过。跑法见 menu.sh。"""
import sys
from pathlib import Path

import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw
from shapely import affinity as af
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/taper/world"))
import shop  # noqa: E402

OUT = ROOT / "taper/ui/menu"
F = np.float32
HALF, TALL = 196, 574                       # 窗半边多宽、多高，画布上的点；跟 windows.gdshader、title.gd 开头的一样
K = 2                                       # 画得比画布细几倍
M = 176.0                                   # 一米多少点
LAMP = (26.0, TALL - 34.0)                  # 灯座踩在哪儿：离窗正中往右、离窗顶往下
GLOW = 117.0                                # 火苗周围多大一圈是黄的：三分之一个窗宽
WALL = 20.0                                 # 墙有多厚，两边露出来多宽
W, H = HALF * 2 * K, TALL * K
yy, xx = np.mgrid[0:H, 0:W].astype(F)
xx, yy = (xx + .5) / K - HALF, (yy + .5) / K


def smooth(sx, sy, seed, octaves=3):
    """一片深浅不匀，平均 0，sx、sy 是一团多大（画布上的点）。"""
    r, z = np.random.default_rng(seed), np.zeros((H, W), F)
    for i in range(octaves):
        g = nd.gaussian_filter(r.standard_normal((H, W)).astype(F), (sy * K / 2 ** i, sx * K / 2 ** i), mode="wrap")
        z += g / g.std() * .5 ** i
    return (z - z.mean()) / z.std()


def raster(g):
    """轮廓 → 盖住几成。边上按四倍细算。"""
    s = 4
    im = Image.new("L", (W * s // K, H * s // K), 0)
    d = ImageDraw.Draw(im)
    at = lambda q: [((x + HALF) * s, y * s) for x, y in q]
    for p in getattr(g, "geoms", [g]):
        if not p.is_empty:
            d.polygon(at(p.exterior.coords), fill=255)
            for h in p.interiors:
                d.polygon(at(h.coords), fill=0)
    return np.asarray(im.resize((W, H), Image.BOX), F) / 255


def put(g, x, y, s):
    """米 → 窗里，y 朝上换成朝下。"""
    return af.translate(af.scale(g, s * M, -s * M, origin=(0, 0)), x, y)


def her():
    """灯芯低着头缝东西，脸朝右。脑后一个低低的髻，簪子从髻里穿过去，两头都露一点；手腕往下折，两根指头捏着一根针。
    单位是米。分三样给：身子、手、簪子和针，越细的边越要清楚。"""
    bow = lambda g: af.translate(af.rotate(g, -23, origin=(0, 0)), .318, 1.158)                                # 头低着，跟 shop.py 一样
    old, limb = shop.her(), shop.limb
    body = shop.curve((.268, 1.092), (.232, 1.056), (.190, 1.026), (.136, .990), (.084, .925), (.042, .835), (.006, .720), (-.016, .590), (-.026, .440),
                      (.230, .440), (.236, .590), (.246, .700), (.258, .800), (.266, .900), (.284, .985), (.312, 1.030), (.345, 1.052))
    knot = bow(af.rotate(af.scale(Point(-.118, -.078).buffer(1), .052, .043), 32))
    sleeve = limb((.190, .930, .058), (.280, .752, .052), (.342, .768, .047))
    big = unary_union([body, old["head"], old["hair"], knot, sleeve]).buffer(.016).buffer(-.016)                # 嘴唇那样的小缺口填平，不然边一化开像一排牙
    hand = unary_union([limb((.300, .752, .040), (.342, .768, .036), (.405, .812, .031), (.468, .852, .024)),   # 小臂
                        limb((.462, .850, .0240), (.502, .864, .0290), (.540, .858, .0260)),                    # 手背
                        limb((.538, .858, .0170), (.584, .842, .0140), (.605, .810, .0120), (.601, .784, .0100)),
                        limb((.496, .846, .0180), (.540, .814, .0145), (.578, .790, .0122), (.596, .780, .0100)),
                        limb((.542, .866, .0165), (.602, .858, .0135), (.632, .832, .0118), (.637, .812, .0098)),
                        limb((.540, .872, .0160), (.604, .876, .0130), (.644, .858, .0112), (.656, .840, .0092)),
                        limb((.534, .876, .0140), (.590, .890, .0115), (.630, .888, .0098), (.650, .876, .0080))])
    line = lambda a: np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
    c, u, n, v = np.array(knot.centroid.coords[0]), line(108), np.array([.599, .780]), line(-116)
    pin = limb((*(c - u * .090), .0066), (*(c + u * .070), .0078), (*(c + u * .098), .0100))
    return big, hand, unary_union([pin, LineString([n - v * .022, n + v * .080]).buffer(.0056)])


def cat():
    """猫「螺丝」朝着灯蹲着：背弓着，肚子一直到台子上，尾巴搭在身后，尖儿翘着。原点在肚子正下方。"""
    return unary_union([shop.curve((-.158, -.05), (-.166, .010), (-.150, .040), (-.140, .085), (-.128, .130), (-.075, .170), (-.030, .198), (.030, .222), (.088, .212), (.134, .172), (.160, .110), (.170, .045), (.166, -.05)),
                        af.scale(Point(-.122, .163).buffer(1), .060, .050),
                        Polygon([(-.180, .170), (-.180, .205), (-.170, .250), (-.143, .224), (-.128, .206)]), Polygon([(-.118, .208), (-.098, .225), (-.070, .250), (-.064, .206), (-.066, .168)]),
                        shop.limb((.120, .024, .026), (.178, .018, .0200), (.212, .022, .0180), (.234, .046, .0155), (.229, .078, .0120))]).buffer(.006).buffer(-.006)


def lamp_stand():
    g = unary_union([Polygon([(-.085, 0), (.085, 0), (.06, .025), (-.06, .025)]), rect(-.013, 0, .013, .17), Point(0, .085).buffer(.024),
                     Polygon([(-.030, .165), (.030, .165), (.082, .225), (-.100, .225)]), LineString([(.072, .21), (.115, .17), (.085, .12), (.02, .13)]).buffer(.007)])
    return put(g, *LAMP, 1.25)


soft = lambda a, px: nd.gaussian_filter(a, px * K)
lin, srgb = (lambda c: np.clip(c, 0, 1) ** 2.2), (lambda c: np.clip(c, 0, 1) ** (1 / 2.2))
fire = (LAMP[0], LAMP[1] - .285 * M * 1.25)                          # 火苗正中

# ───────── 点着灯的样子 ─────────
plaster = 1 + .040 * smooth(120, 90, 5) + .026 * smooth(150, 7, 8, 2) + .022 * smooth(22, 14, 6) + .016 * smooth(3, 3, 7, 1)
dx, dy = (xx - fire[0]) / M, (yy - fire[1]) / M
d2 = dx * dx + dy * dy
far = 1 / (1 + d2 / 2.9) ** 1.2
near = np.exp(-d2 / .24)
warm = np.stack([1 + .18 * near, 1 - .02 * near, 1 - .28 * near], -1) * np.array([1.04, 1.0, .93], F)
wall = lin(np.array([.565, .525, .466], F)) * (plaster ** 1.5)[..., None] * (1.26 * (far + .42 * near))[..., None] * warm
wood = lin(np.array([.40, .365, .32], F)) * (.34 * far * np.where(xx < WALL - HALF, .75, 1.0))[..., None] * warm          # 墙厚的那两条、窗顶那条
hole = np.clip((HALF - WALL - np.abs(xx)) * K + .5, 0, 1) * np.clip((yy - 16) * K + .5, 0, 1)
img = wall * hole[..., None] + wood * (1 - hole)[..., None]
top = np.where(yy < LAMP[1] + 5, .17, .024 * np.clip(1 - (yy - LAMP[1]) / 40, 0, 1)) * np.exp(-((xx - LAMP[0]) / 150) ** 2)
grain_ = 1 + .10 * smooth(60, 1.5, 9, 2)
board = (yy >= LAMP[1]).astype(F) * (np.abs(xx) < HALF - WALL)
img = img * (1 - board)[..., None] + (board * (top * grain_ + .0016))[..., None] * np.array([1.0, .80, .58], F)
stand = lamp_stand()
rim = stand.difference(af.translate(stand, 0, 2.0)).buffer(-.1)
s = raster(stand)[..., None]
img = img * (1 - s) + s * (.0024 + raster(rim)[..., None] * .30 * np.array([1.0, .70, .36], F))
away = np.clip(np.hypot(xx - fire[0], yy - fire[1]) / GLOW, 0, 1)
away = (away * away * (3 - 2 * away))[..., None]                      # 离火苗越远越灰，一样亮
img = img * (1 - away) + (img @ np.array([.2126, .7152, .0722], F))[..., None] * away
Image.fromarray((srgb(img) * 255 + .5).astype(np.uint8)).save(OUT / "window.webp", quality=96, method=6, exact=True)

# ───────── 影子 ─────────
only = hole * (1 - board) * (1 - s[..., 0])                          # 只落在墙上
low = 1 - .45 * np.clip((yy - 400) / 140, 0, 1) ** 2                 # 往下淡一点
her_ = np.zeros((H, W), F)
for g, px in zip(her(), (2.6, 1.4, 1.0)):
    her_ = np.maximum(her_, soft(raster(put(g, -196, TALL + 118, 1.875)), px))
cat_ = soft(raster(put(cat(), 106, LAMP[1], 1.545)), 1.8)
mask = np.stack([her_ * low * only, cat_ * only, np.zeros_like(only)], -1)
Image.fromarray((np.clip(mask, 0, 1) * 255 + .5).astype(np.uint8)).resize((W // 2, H // 2), Image.BOX).save(OUT / "shade.webp", lossless=True, exact=True)

# ───────── 火苗：框 72 × 144，火苗根在正中往下 40 ─────────
fw, fh, s = 72, 144, 8
curve = shop.curve((-.011, .222), (-.022, .248), (-.017, .283), (-.004, .318), (.003, .350), (.007, .316), (.018, .281), (.022, .248), (.011, .222), k=8)
inner = shop.curve((-.006, .232), (-.0125, .250), (-.009, .277), (.0015, .312), (.0095, .275), (.0125, .250), (.006, .232), k=8)
out = []
for g, blur in ((curve, .9), (inner, 1.5)):
    im = Image.new("L", (fw * s, fh * s), 0)
    q = af.translate(af.scale(g, 1.4 * M, -1.4 * M, origin=(0, .222)), fw / 2, fh / 2 + 40 - .222)
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in q.exterior.coords], fill=255)
    out.append(nd.gaussian_filter(np.asarray(im.resize((fw * 4, fh * 4), Image.BOX), F) / 255, blur * 4))
out.append(np.zeros_like(out[0]))
Image.fromarray((np.clip(np.stack(out, -1), 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / "flame.webp", lossless=True, exact=True)
for n in ("window", "shade", "flame"):
    p = OUT / (n + ".webp")
    print(p.name, Image.open(p).size, p.stat().st_size // 1024, "KB")
