"""真材实料：给街上每样东西配一种料，拿 Blender 照实算光。两套料：
  真   老灰泥、湿石板、掉漆的木头、生锈的铁、粗呢、珐琅，照真东西配
  模   手做的小模型：卡纸、黏土、细木条、铜丝、毡子、玻璃纸，刷子和手的印子都看得见；东西略歪，镜头景深很浅
用法：STREET_WORK=~/work/street_mix real.py 真|模 火|月|补|白 [宽=1920] [采=96] [框=左,上,右,下] [贴] [圈=.040]      贴：只重算框里那一块，贴回算好的整张里；宽=3840 就是把那一块补到原大
火 是门口那盏灯；月 是天光和月亮；补 只照门口那个人，免得他背光的半边融进门里（只算他那一块）；白 是东西全涂白、灯照着，量哪儿有火光。
分开存成 STREET_WORK/层/料_真_火.npy（线性；模 多一层，存每个像素被东西盖住多少）。合的时候只有火那一层留颜色，见 looks/what.py。"""
import json, math, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'looks')]
import cv2, fresco, loose
from loose import ALONG, DRAGON, LEAVES, MURAL, O, OUTW, STONES, TURN, own
import bpy, cam, layers, render
from nodes import Net, hexed
WORK = render.WORK; R0 = .20; LAMP = cam.lamp(); PIC = f'{WORK}/图'


def pictures():
    """壁画拉匀了、壁画自己重画了、灯罩的彩玻璃摊开了，各存一张图给材质用。"""
    if not os.path.exists(f'{PIC}/壁画_匀.png'): cv2.imwrite(f'{PIC}/壁画_匀.png', (np.clip(loose.mural() * 1.25, 0, 1)[..., ::-1] ** (1 / 2.2) * 255 + .5).astype(np.uint8))
    if not os.path.exists(f'{PIC}/壁画_重画.png'): cv2.imwrite(f'{PIC}/壁画_重画.png', fresco.paint())
    if not os.path.exists(f'{PIC}/灯罩.png'):
        a, z = np.meshgrid((np.arange(4096) + .5) / 4096 * 2 * np.pi, np.linspace(3.5, .2, 2048)); c, e = loose.pane(a.astype(np.float32), z.astype(np.float32)); t = np.clip((e - .05) / .07, 0, 1); cv2.imwrite(f'{PIC}/灯罩.png', (np.dstack([np.clip(c[..., ::-1], 0, 1) ** (1 / 2.2), t]) * 255 + .5).astype(np.uint8))


# ---------- 真东西 ----------
def wall_uv(n): return n.op('DOT_PRODUCT', n.P - (*map(float, O), 0.0), (*map(float, ALONG), 0.0)), n.op('DOT_PRODUCT', n.P - (*map(float, O), 0.0), (*map(float, OUTW), 0.0))          # 主屋墙上：往右几米、往外几米
def painted(n):          # 墙上的老画：照片上的旧颜色，压着自己重画的那一层（位置对得上），隔远了也认得出是人
    along, _ = wall_uv(n); c = n.img(f'{PIC}/壁画_匀.png', (along * MURAL[2] + MURAL[0]) / 1905, 1 - (MURAL[1] - (n.z - .52) * MURAL[2]) / 1508, 'MIRROR'); c = c * n.op('POWER', n.op('DOT_PRODUCT', c, (.30, .59, .11)) / .30 + .02, .55); d = n.img(f'{PIC}/壁画_重画.png', along / fresco.METRES[0], (n.z - .52) / fresco.METRES[1], 'MIRROR'); left = n.ss(.66, .40, n.noise(n.P, 6.5, 6, .62, seed=6)) * .62 + .16; return n.mix(c, d * (c * 1.5 + .42) * .92, left)
def dragon(n): _, off = wall_uv(n); u, v, r_, r, out, up = DRAGON; return n.img(f'{PIC}/龙.jpg', (u + (off - out) * r_ / r) / 1856, 1 - (v - (n.z - up) * r_ / r) / 1852)
def lamp_way(n, d): x, y, z = n.split(d); return (n.op('ARCTAN2', y, x) - TURN) / (2 * math.pi), z          # 绕着灯转了几圈、多高


def plaster(n, name):
    P = n.P; c = hexed(own(name)); along = wall_uv(n)[0] - .46; up = n.z - 2.24; keep = n.ss(.55, .30, n.op('SQRT', along * along + up * up)) * .14 if '左二' in name else 0.0; lost = n.ss(.600, .612, n.noise(P, 1.5, 8, .58, .3) + (n.noise(P, 17, 3) - .5) * .05 - keep); e = n.cells(P + (n.noise(P, 2.3, 3, vec=True) - .5) * .4, .85, 'DISTANCE_TO_EDGE'); crack = n.ss(.011, .001, e) * n.ss(.47, .56, n.noise(P, .75, 2, seed=2)); damp = n.ss(1.15, .10, n.z + (n.noise(P, 1.7, 4, seed=3) - .5) * 1.1)
    base = c * (n.noise(P, 2.1, 6, .62) * .75 + .55) * (n.noise(P * (7.0, 7.0, .55), 1, 5, .6, seed=4) * .6 + .62)
    if '左二' in name: worn = n.ss(.50, .60, n.noise(P, 2.7, 7, .64, seed=5)); base = n.mix(painted(n) * (n.noise(P, 31, 4) * .3 + .95), base, worn * .55)
    col = n.mix(base, n.pick('5c4632 6e5540 7a6048', n.noise(P, 23, 5, .7)), lost); col = col * (1 - damp * .5) * (1 - crack * .8) * n.tone
    h = n.noise(P, 4.5, 4) * .0050 + n.noise(P, 33, 6, .62) * .0016 + n.noise(P, 210, 2) * .0004 - lost * .006 - crack * .003 + lost * n.noise(P, 60, 4) * .004; n.done(n.body(col, .92 - damp * .42, h, spec=.35))
def stone(n, name):
    P = n.P; r = n.rnd(); c = hexed(own(name)); m = n.noise(P, 8, 7, .66); wet = n.ss(.34, .02, n.z + (n.noise(P, 3, 3) - .5) * .3); pit = n.ss(.60, .72, n.noise(P, 52, 3, .6)); moss = n.ss(.56, .66, n.noise(P, 5.2, 7, .62, seed=2)) * n.ss(.9, .1, n.z)
    col = n.mix(c * (r * .55 + .55) * (m * .9 + .42), hexed('5a6038'), moss * .55) * (1 - pit * .45) * (1 - wet * .45) * n.tone; h = n.noise(P, 5, 5) * .010 + m * .0045 + n.noise(P, 44, 5, .62) * .0022 - pit * .0030 + n.noise(P, 190, 2) * .0004; n.done(n.body(col, .86 - wet * .50, h, n.soft(.012), spec=.45))
def paving(n, name):
    P = n.P; flat = n.join(n.x, n.y); wet = n.ss(.40, .60, n.noise(flat, .95, 5, .55, .4)); m = n.noise(P, 7, 7, .66); pit = n.ss(.58, .70, n.noise(P, 38, 4, .62)); grit = n.noise(P, 120, 3, .6)
    col = n.pick(STONES, n.rnd()) * (n.rnd(1) * .5 + .60) * (m * 1.0 + .38) * (1 - pit * .4) * (1 - wet * .52) * (n.tone * 1.6 - .6); h = n.noise(P, 3.2, 4) * .012 + m * .0050 + n.noise(P, 28, 6, .64) * .0024 - pit * .0024 + grit * .0006; n.done(n.body(col, .70 - wet * .52 + (grit - .5) * .16, h * (1 - wet * .35), n.soft(.010), spec=.55))
def wood(n, name):
    P = n.P; q = n.id * 3.17; grain = n.noise(n.join(n.u * 1.7, n.v * 42, q), 1, 6, .62, .5); fine = n.noise(n.join(n.u * 6, n.v * 190, q), 1, 3); crack = n.ss(.36, .28, n.noise(n.join(n.u * 1.2, n.v * 55, q * 1.7), 1, 4, .55)); bare = n.mix(hexed('4c3c2c'), hexed('a08a6c'), grain * 1.2 - .1) * (n.rnd(2) * .4 + .7); paint = hexed(own(name)) * (n.noise(P, 6, 5, .6) * .8 + .55) * (grain * .4 + .78)
    plain = any(k in name for k in ('_凳', '_桶', '_车')); peel = n.ss(.555, .600, n.noise(n.join(n.u * 2.6, n.v * 17, q), 1, 7, .64, .3) + (n.noise(P, 1.4, 2) - .5) * .25); bare = bare * hexed('ffdca8') * 1.5 if plain else bare; col = (bare if plain else n.mix(paint, bare, peel)) * (1 - crack * .7) * n.tone; h = grain * .0016 + fine * .0004 - crack * .0030 + (0.0 if plain else (1 - peel) * .0007); n.done(n.body(col, .55 + grain * .3, h, n.soft(.005), spec=.4))
def tile(n, name): P = n.P; r = n.rnd(); m = n.noise(P, 16, 6, .66); moss = n.ss(.57, .68, n.noise(P, 4.2, 7, .64)); col = n.mix(n.mix(hexed('44464f'), hexed('6a5046'), n.ss(.62, .9, n.rnd(3))) * (r * .9 + .45) * (m * .9 + .5), hexed('565c3c'), moss * .5); n.done(n.body(col, .62 + m * .25, m * .0040 + n.noise(P, 70, 4) * .0014, spec=.45))
def iron(n, name): P = n.P; rust = n.ss(.50, .66, n.noise(P, 11, 6, .66)) * (.35 if '灯' in name or '牌' in name else 1.0); m = n.noise(P, 75, 4, .6); n.done(n.body(n.mix(hexed('2a2826'), hexed('6e3c1c'), rust * .8), .36 + rust * .4 + (m - .5) * .25, m * .0010 + n.noise(P, 18, 3) * .0020, metal=.92 - rust * .8, spec=.5))
def pane(n, name): P = n.P; wave = n.noise(P, 5.5, 3) * .0060 + n.noise(P, 26, 2) * .0006; dirt = n.ss(.42, .74, n.noise(P, 5, 6, .62)) * .45 + .12; n.done(n.blend(n.body((.006, .007, .008), .045, wave, spec=.75), n.body(hexed('b58a50'), .9), dirt * .55))
def lampglass(n, name): a, z = lamp_way(n, n.P - (*map(float, LAMP),)); c, clear = n.img(f'{PIC}/灯罩.png', a, (z / R0 + 1.62 - .2) / 3.3, 'REPEAT', True); near = n.ss(.42, .0, n.op('ABSOLUTE', z)); glow = n.shade('Emission', Color=c * c * .8 + c * .5, Strength=near * 1.1 + .20); glass = n.plus(n.blend(n.shade('BsdfTransparent', Color=c * 1.1), glow, .62), n.shade('BsdfGlossy', Color=(.05, .05, .05), Roughness=.08)); n.done(n.blend(n.body((.012, .011, .010), .4, metal=.8), glass, clear))
def flame(n, name): _, z = lamp_way(n, n.P - (*map(float, LAMP),)); t = n.ss(-.05, .07, z); n.done(n.shade('Emission', Color=n.mix((1.0, .86, .55), (1.0, .60, .20), t), Strength=18.0))
def skin(n, name): P = n.P; m = n.noise(P, 55, 4); n.done(n.body(n.mix(hexed('e8b48e'), hexed('d08a68'), m) * .92, .50, n.noise(P, 380, 3) * .0006 + m * .0004, sss=.22, sss_far=.018, spec=.42))
def hair(n, name): P = n.P; s = n.noise(P * (210.0, 210.0, 18.0), 1, 3); n.done(n.body(n.mix(hexed('140c08'), hexed('3c2618'), s), .42, s * .0030, spec=.5))
def cloth(n, name, thread=.0032):
    P = n.P; c = hexed(own(name)); f = n.noise(P, 340, 3, .7); fold = n.noise(P * (7.0, 7.0, 1.0), 1, 4, .5, .4); w = n.noise(P, 24, 5, .62); col = c * (w * .55 + .62) * (f * .5 + .72); h = f * .0016 + fold * .020 + w * .0030
    if '麻' in name or '布_' in name: warp = n.op('SINE', n.u * (math.pi / thread / 2)); weft = n.op('SINE', n.v * (math.pi / thread / 2)); h = h + (warp * weft) * .0010 + n.noise(P, 9, 4) * .010
    if '巾' in name: h = h + n.op('ABSOLUTE', n.op('SINE', n.v * (math.pi / .011))) * .0030 + n.op('SINE', n.u * (2 * math.pi / .009) + n.op('SINE', n.v * (math.pi / .011)) * 1.6) * .0010
    n.done(n.body(col, .94, h, sheen=.45, sheen_tint=c, spec=.2))
def leather(n, name): P = n.P; m = n.noise(P, 38, 5, .6); n.done(n.body(hexed(own(name)) * (m * .8 + .35), .30 + m * .30, m * .0030 + n.cells(P, 170) * .0006, spec=.5))
def bark(n, name): q = n.join(n.u * 3.2, n.v * 20, n.id * 2.3); r = n.noise(q, 1, 6, .64, .6); n.done(n.body(n.mix(n.mix(hexed('2c2018'), hexed('8a7058'), r), hexed('5c6640'), n.ss(.56, .68, n.noise(n.P, 3.3, 6, .62)) * .5), .88, r * .022 + n.noise(n.P, 60, 4) * .0025, spec=.3))
def leaf(n, name): c = n.pick(LEAVES, n.rnd()) * (n.rnd(1) * .7 + .5); n.done(n.blend(n.body(c, .48, spec=.4), n.shade('BsdfTranslucent', Color=c * 1.3), .38))
def pot(n, name): P = n.P; run = n.ss(.02, -.02, n.z - .24 - (n.noise(n.join(n.x, n.y), 26, 2) - .5) * .20); m = n.noise(P, 21, 5, .6); n.done(n.body(n.mix(hexed('8c3a1c') * (m * .5 + .7), hexed('c88a5c') * (m * .7 + .6), run), .22 + run * .55, m * .0024 + n.op('SINE', n.z * 420) * .0004, spec=.55))
def gold(n, name): P = n.P; m = n.noise(P, 60, 4, .62); dirt = n.ss(.50, .72, n.noise(P, 24, 5, .62)); n.done(n.body(n.mix((.92, .58, .18), hexed('5c3c1c'), dirt * .75), .24 + m * .22, m * .0014, metal=1 - dirt * .5))
def enamel(n, name): P = n.P; c = dragon(n) * 1.5 if '圆' in name else hexed('1c3f9c') * (n.noise(P, 40, 5, .6) * .6 + .72); chip = n.ss(.70, .712, n.noise(P, 14, 6, .66)); n.done(n.body(n.mix(c, hexed('2c1a12'), chip), .18 + chip * .5, n.noise(P, 26, 3) * .0012 - chip * .0010, spec=.6, coat=(1 - chip) * .45, coat_rough=.06))
def letters(n, name): n.done(n.body((.95, .62, .20), .38, n.noise(n.P, 90, 3) * .0008, metal=.40))          # 全当金属会照出背后的黑，笔画断掉
def tower(n, name): P = n.P; m = n.noise(P, .35, 7, .62); n.done(n.body(hexed(own(name)) * (m * .9 + .5), .9, m * .5 + n.noise(P, 2.0, 3) * .10, spec=.2))
def water(n, name): P = n.join(n.x, n.y); n.done(n.body((.010, .010, .009), .012, n.noise(P, 5.0, 2) * .0011 + n.noise(P, 21, 2) * .00016, ior=1.333))
def earth(n, name): P = n.P; n.done(n.body(hexed('4a3c2c') * (n.noise(P, 9, 6, .65) * .9 + .4), .45, n.noise(P, 14, 5, .6) * .02, spec=.5))
def inside(n, name): n.done(n.body(hexed(own(name)) * n.tone, .9))
REAL = {'灰泥': plaster, '石': stone, '路': paving, '木': wood, '瓦': tile, '铁': iron, '玻璃': pane, '彩': lampglass, '亮': flame, '皮': skin, '发': hair, '衣': cloth, '巾': cloth, '裤': cloth, '麻': cloth, '布': cloth, '靴': leather, '树皮': bark, '叶': leaf, '陶': pot, '金': gold, '牌': enamel, '字': letters, '塔': tower, '水': water, '土': earth, '屋里': inside}


# ---------- 小模型：一比十二，手做的。真的一毫米，在这儿是十二毫米 ----------
def worn(n, r=.018): return n.ss(.012, .20, 1 - n.op('DOT_PRODUCT', n.soft(r, 6), n.facing))          # 棱角：漆磨掉的、拿干笔扫亮的，都在这儿
def brush(n, a, b, seed=0.0):          # 刷子印：一片一片，有的横着刷，有的竖着刷。a、b：板子上的横竖，米
    q = n.join(a, b, seed); way = n.ss(.47, .53, n.noise(q, 1.5, 2, seed=1)); bent = (n.noise(q, 1.1, 2, seed=2) - .5) * .5; k = [n.noise(n.join(x * 1.1, (y + bent * .55) * 58, seed + i * 5.0), 1, 3, .6) for i, (x, y) in enumerate(((a, b), (b, a)))]; return n.mix(k[0], k[1], way), way
def board(n, name):          # 卡纸板刷水粉
    P = n.P; a, _ = wall_uv(n); a = n.x + n.y * .8 if '左二' not in name else a; k, way = brush(n, a, n.z); e = worn(n); base = hexed(own(name)) * (n.noise(P, 1.3, 3) * .5 + .78)
    if '左二' in name: thin = n.ss(.55, .72, n.noise(P, 2.2, 4, .6)) * .35; u = wall_uv(n)[0]; wob = n.split((n.noise(P, 9, 3, vec=True) - .5) * .020); c = n.img(f'{PIC}/壁画_重画.png', (u + wob[0]) / fresco.METRES[0], (n.z + wob[2] - .52) / fresco.METRES[1], 'MIRROR'); base = n.mix(c, base, thin)
    col = n.mix(base * (k * .55 + .72) * (way * .10 + .95), hexed('a88e6a') * (n.noise(P, 40, 3) * .5 + .7), e * n.ss(.40, .52, n.noise(P, 7, 4))); n.done(n.body(col * (n.tone * .5 + .5), .72 + k * .15, k * .0060 + n.noise(P, 2.0, 3) * .016 + n.noise(P, 120, 3) * .0010, n.soft(.010), spec=.35))
def clay(n, name, colors=None):          # 黏土捏的，上了色，凸的地方拿干笔扫过
    P = n.P; dent = n.noise(P, 6.5, 3, .45); m = n.noise(P, 30, 4, .55); print_ = n.op('SINE', (n.cells(P + (n.noise(P, 6, 2, vec=True) - .5) * .10, 5.5) * 70 + n.noise(P, 9, 2) * 6) * 2.6) * n.ss(.52, .60, n.noise(P, 4.1, 2, seed=3)); e = worn(n, .030); c = n.pick(colors, n.rnd()) if colors else hexed(own(name)); c = c * (n.rnd(1) * .45 + .62) * (m * .35 + .75); dry = n.op('MAXIMUM', e * .95, n.ss(.56, .74, dent) * .45) * n.ss(.36, .60, n.noise(P, 64, 4, .65)); col = n.mix(c * (dent * .9 + .42), n.mix(c, hexed('f0e6d0'), .62) * 1.25, dry); n.done(n.body(col, .62 + m * .2, dent * .022 + m * .0040 + print_ * .0008 + n.noise(P, 150, 2) * .0006, n.soft(.024, 6), spec=.45))
def slab(n, name): clay(n, name, STONES)
def stick(n, name):          # 冰棍棒、细木条，薄薄刷一层色，木纹透出来
    P = n.P; q = n.id * 3.17; ring = n.op('SINE', n.v * 150 + n.noise(n.join(n.u * .8, n.v * 5, q), 1, 3) * 26) * .5 + .5; pore = n.noise(n.join(n.u * 4, n.v * 85, q), 1, 3, .6); wood_ = n.mix(hexed('b88a58'), hexed('ecd0a0'), ring * .55 + pore * .45) * (n.rnd(2) * .25 + .85); k = n.noise(n.join(n.u * 2.2, n.v * 60, q + 9), 1, 3, .6); paint = hexed(own(name)) * (n.rnd(1) * .35 + .95); e = worn(n, .014); plain = any(k in name for k in ('_凳', '_桶', '_车'))
    col = wood_ * hexed('f0d8b0') if plain else n.mix(paint * (ring * .22 + .84) * (k * .5 + .75), wood_, n.op('MAXIMUM', e * .85, n.ss(.60, .72, k) * .55)); n.done(n.body(col * (n.tone * .5 + .5), .66, ring * .0022 + pore * .0022 + k * .0020 + n.noise(P, 5, 2) * .006, n.soft(.009, 6), spec=.35))
def card_tile(n, name): P = n.P; r = n.rnd(); k = n.noise(n.join(n.u * 34, n.v * 3, n.id), 1, 3, .6); e = worn(n, .014); c = n.mix(hexed('4c5266'), hexed('7c5a4c'), n.ss(.70, .72, n.rnd(3))) * (r * .9 + .55) * (k * .5 + .75); n.done(n.body(n.mix(c, hexed('b8a888'), e * n.ss(.35, .5, n.noise(P, 30, 3)) * .8), .70, k * .0030 + n.noise(P, 9, 3) * .012, n.soft(.010, 4), spec=.4))
def wire(n, name): P = n.P; m = n.noise(P, 45, 3, .6); e = n.op('MAXIMUM', worn(n, .010) * n.ss(.42, .56, m), n.ss(.62, .66, n.noise(P, 16, 5, .62))); n.done(n.body(n.mix(hexed('201e1e') * (m * .8 + .6), (.86, .42, .22), e), .30 + m * .22, m * .0024 + n.noise(P, 15, 2) * .005, metal=e, spec=.5))          # 铜丝刷黑漆，磨掉的地方露铜
def acetate(n, name): P = n.P; smear = n.ss(.45, .75, n.noise(P, 6, 5, .65)); n.done(n.blend(n.body((.012, .016, .018), .06 + smear * .14, n.noise(P, 3.2, 2) * .020, spec=.8), n.body(hexed('9a9484'), .8), smear * .10 + .03))
def cellophane(n, name): a, z = lamp_way(n, n.P - (*map(float, LAMP),)); c, clear = n.img(f'{PIC}/灯罩.png', a, (z / R0 + 1.62 - .2) / 3.3, 'REPEAT', True); q = n.P + (n.noise(n.P, 14, 2, vec=True) - .5) * .05; fold = n.cells(q, 26, 'DISTANCE_TO_EDGE'); near = n.ss(.42, .0, n.op('ABSOLUTE', z)); glow = n.shade('Emission', Color=c * c * .7 + c * .55, Strength=(near * 1.0 + .20) * (n.ss(.0, .18, fold) * .5 + .62)); film = n.shade('BsdfGlossy', Color=(.16, .16, .16), Roughness=.05, Normal=n.bump(fold * .020)); n.done(n.blend(n.body((.02, .018, .016), .5), n.plus(n.blend(n.shade('BsdfTransparent', Color=c * 1.1), glow, .66), film), clear))
def carved(n, name): P = n.P; cut = n.cells(P, 46); g = n.op('SINE', n.z * 260 + n.noise(P, 9, 2) * 14) * .5 + .5; n.done(n.body(n.mix(hexed('f0c49c'), hexed('d89a70'), g * .35 + cut * .5) * (n.noise(P, 30, 3) * .25 + .88), .42, cut * .0085 + g * .0004, spec=.45))          # 木头刻的，一刀一刀
def yarn(n, name): P = n.P; k = n.noise(P * (70.0, 70.0, 10.0), 1, 3, .55); n.done(n.body(n.mix(hexed('1a100a'), hexed('5a3a24'), k), .8, k * .012, sheen=.4))
def felt(n, name):          # 毡子：毛茸茸的，下摆一圈缝线
    P = n.P; c = hexed(own(name)); f = n.noise(P, 95, 5, .72); lump = n.noise(P, 9, 3); fold = n.noise(P * (5.0, 5.0, .9), 1, 3); hem = n.ss(.010, .006, n.op('ABSOLUTE', n.z - .875)) * n.ss(.0, .25, n.op('SINE', (n.x + n.y) * 130)) if name == '衣_外套' else 0.0; col = n.mix(c * (f * .8 + .52) * (lump * .3 + .86), hexed('f4e4c0'), hem); n.done(n.body(col, 1.0, f * .0060 + lump * .008 + fold * .024 + hem * .004 if name == '衣_外套' else f * .0060 + lump * .008 + fold * .020, sheen=.9, sheen_tint=n.mix(c, (1, 1, 1), .3), spec=.1))
def weave(n, name, thread=.0125):          # 真布头：线粗得一根根数得清
    P = n.P; c = hexed(own(name)); thread = {'麻': .016, '布': .010, '裤': .010}.get(name.split('_')[0], thread); a, b = n.u * (math.pi / thread), n.v * (math.pi / thread); wob = (n.noise(P, 8, 2) - .5) * 2.4; s1, s2 = n.op('SINE', a + wob), n.op('SINE', b + wob); over = n.ss(-.12, .12, s1 * s2); k = n.mix(n.op('ABSOLUTE', s1), n.op('ABSOLUTE', s2), over); f = n.noise(P, 120, 3, .7); lump = n.noise(P, 6, 3); n.done(n.body(c * (k * .75 + .42) * (f * .5 + .75), .95, k * .0052 + f * .0014 + lump * .016, sheen=.3, sheen_tint=c, spec=.15))
def knit(n, name): P = n.P; c = hexed(own(name)); r = n.op('ABSOLUTE', n.op('SINE', n.v * (math.pi / .026))); zig = n.op('SINE', n.u * (2 * math.pi / .022) + r * 2.6) * .5 + .5; f = n.noise(P, 110, 4, .7); n.done(n.body(c * (r * .4 + .55) * (zig * .35 + .72) * (f * .4 + .8), 1.0, r * .0095 + zig * .0040 + f * .0020, sheen=.7, spec=.1))
def twist(n, name): P = n.P; t = n.op('ABSOLUTE', n.op('SINE', n.v * 38 + n.u * 11)); k = n.noise(P, 26, 5, .62); n.done(n.body(n.mix(hexed('5a4030'), hexed('b89468'), t * .5 + k * .5) * (k * .5 + .6), .85, t * .026 + k * .010 + n.noise(P, 90, 2) * .0014, spec=.25))          # 铜丝拧成一股，外头裹纸
def paper_leaf(n, name): c = n.pick(LEAVES, n.rnd()) * (n.rnd(1) * .5 + .75); n.done(n.blend(n.body(c * (n.noise(n.P, 60, 3) * .4 + .8), .92, spec=.15), n.shade('BsdfTranslucent', Color=c * 1.4), .42))
def bisque(n, name): P = n.P; k = n.op('SINE', n.z * 150 + n.noise(P, 5, 2) * 5); m = n.noise(P, 32, 4); n.done(n.body(n.mix(hexed('b8562e'), hexed('e09a68'), m) * (k * .10 + .85), .80, k * .0035 + m * .0040, spec=.3))
def foil(n, name): q = n.P + (n.noise(n.P, 12, 2, vec=True) - .5) * .06; k = n.cells(q, 42, 'DISTANCE_TO_EDGE'); m = n.noise(n.P, 30, 3); n.done(n.body((.96, .66, .24), .26 + m * .2, k * .018 + m * .006, metal=1.0))
def sign_card(n, name): P = n.P; _, off = wall_uv(n); k, _ = brush(n, off * 2.2, n.z * 2.2, 3.0); c = dragon(n) * 1.5 if '圆' in name else hexed('2348b0'); e = worn(n, .010); n.done(n.body(n.mix(c * (k * .6 + .70), hexed('c0a884'), e * .7), .34, k * .0040 + n.noise(P, 10, 2) * .004, spec=.5))
def cut_paper(n, name): m = n.noise(n.P, 60, 3); n.done(n.body((.94, .66, .26), .38 + m * .2, m * .0030, metal=.85))
def far_card(n, name): P = n.P; k = n.noise(P * (.35, .35, 2.2), 1, 4, .6); n.done(n.body(hexed('a8a498') * (k * .7 + .62), .85, k * .25, spec=.2))
def resin(n, name): P = n.join(n.x, n.y); bubble = n.ss(.020, .012, n.cells(P, 13)) * n.ss(.55, .6, n.noise(P, 3, 2)); n.done(n.body((.020, .018, .014), .03 + bubble * .2, n.noise(P, 2.6, 2) * .0045 + bubble * .004, ior=1.5))
def sawdust(n, name): P = n.P; m = n.noise(P, 42, 4, .7); n.done(n.body(hexed('6a5038') * (m * 1.1 + .35), .95, m * .020))
def white(n, name): n.done(n.shade('BsdfDiffuse', Color=(.8, .8, .8)))
def gone(n, name): n.done(n.shade('BsdfTransparent', Color=(1, 1, 1)))
WHITE = {**dict.fromkeys(REAL, white), '彩': gone, '亮': gone}
MODEL = {'灰泥': board, '石': clay, '路': slab, '木': stick, '瓦': card_tile, '铁': wire, '玻璃': acetate, '彩': cellophane, '亮': flame, '皮': carved, '发': yarn, '衣': felt, '巾': knit, '裤': weave, '麻': weave, '布': weave, '靴': clay, '树皮': twist, '叶': paper_leaf, '陶': bisque, '金': foil, '牌': sign_card, '字': cut_paper, '塔': far_card, '水': resin, '土': sawdust, '屋里': inside}
def crooked(V):          # 手做的东西没有一根线是直的：整条街轻轻歪一点，挨着的东西一起歪，不会裂开
    from kit import fbm
    far = np.maximum(np.linalg.norm(V[:, :2], axis=1) / 11, 1)[:, None]; return V + far * np.stack([fbm(V / far * .75, 91 + i, 2) * .030 + fbm(V / far * 2.3, 95 + i, 2) * .010 for i in range(3)], -1) * [1, 1, .8]


# ---------- 搭起来 ----------
def tile_ids(name, V, F):
    """瓦顶是连成一片的，照位置数出每个面是第几垄、第几片。"""
    x0, y0, turn, w, ends, mid, reach, steep, rib, course = json.load(open(f'{WORK}/瓦顶.json'))[name]; P = V[F].mean(1); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); x, y = (P[:, 0] - x0) * c + (P[:, 1] - y0) * s, -(P[:, 0] - x0) * s + (P[:, 1] - y0) * c; i = np.floor((x + ends) / w * max(2, round(w / rib))); j = np.floor(np.abs(y - mid) / reach * max(2, round(steep / course)) + .02); return i + 100 * j + 10000 * (y > mid)
def scene(book, warp=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; Z = np.load(f'{WORK}/街.npz'); roofs = json.load(open(f'{WORK}/瓦顶.json')); done = {}
    for n in [q[:-2] for q in Z.files if q.endswith('|V')]:
        V, F, I, U, C = (Z[f'{n}|{a}'] for a in 'VFIUC'); kind = n.split('_')[0]; V = warp(V) if warp else V
        if n in roofs: I = np.repeat(tile_ids(n, V, F), 3); U, C, V, F = U[F].reshape(-1, 2), C[F].reshape(-1, C.shape[1]), V[F].reshape(-1, 3), np.arange(F.size).reshape(-1, 3)
        me = bpy.data.meshes.new(n); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3)); me.update(calc_edges=True)
        for a, v in (('块', I), ('深浅', C[:, 0])): me.attributes.new(a, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32))
        me.attributes.new('量', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.c_[U, 0 * U[:, 0]].astype(np.float32).ravel())
        if kind in ('衣', '巾', '皮', '发', '裤', '靴', '布', '麻', '树皮', '陶'): me.shade_smooth()
        key = n if '_左二' in n or kind in ('木', '铁', '牌') else kind; key = key if kind != '木' else f"木_{own(n)}_{any(k in n for k in ('_凳', '_桶', '_车'))}"
        if key not in done: done[key] = m = bpy.data.materials.new(key); book[kind](Net(m), n)
        o = bpy.data.objects.new(n, me); s.collection.objects.link(o); me.materials.append(done[key])
    done['亮'].cycles.emission_sampling = 'NONE'; done['彩'].cycles.emission_sampling = 'NONE'; c = bpy.data.cameras.new('镜'); o = bpy.data.objects.new('镜', c); s.collection.objects.link(o); s.camera = o; c.sensor_width = 36; c.lens = cam.F / 1920 * 36; c.clip_end = 1000; c.shift_x, c.shift_y = cam.SHIFT; o.location = cam.EYE; o.rotation_euler = (math.pi / 2, 0, -math.radians(cam.YAW)); return s


MAN = ('皮_', '巾_', '衣_', '裤_', '靴_', '发_')          # 门口那个人身上的东西
def light(s, which, small=False):
    w = bpy.data.worlds.new('天'); s.world = w; n = Net(w); bg = n.node('Background'); out = n.node('OutputWorld'); n.T.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = 0.0
    if which in ('月', '补'):          # 灯灭着
        for m in bpy.data.materials:
            for q in m.node_tree.nodes if m.name in ('亮', '彩') else []:
                if q.type == 'EMISSION': [m.node_tree.links.remove(k) for k in q.inputs['Strength'].links]; q.inputs['Strength'].default_value = 0
    if which == '补':          # 对面墙上弹回来的一点光，从镜头左边低低地过来
        c = bpy.data.collections.new('人'); [c.objects.link(o) for o in s.collection.objects if o.name.startswith(MAN)]; l = bpy.data.lights.new('补', 'AREA'); l.energy = 60; l.size = 1.6; o = bpy.data.objects.new('补', l); s.collection.objects.link(o); from mathutils import Vector; at = Vector(np.mean([np.mean([v.co[:] for v in q.data.vertices], 0) for q in c.objects if q.name.startswith('衣_')], 0)); o.location = at + Vector((-1.7, -2.4, .5)); o.rotation_euler = (o.location - at).to_track_quat('Z', 'Y').to_euler(); o.light_linking.receiver_collection = c
    elif which == '月':
        d = n.split(V_(n, 'TexCoord', 'Generated')); n.set(bg.inputs[0], n.mix((.55, .55, .55), (1.0, 1.0, 1.0), n.ss(-.1, .6, d[2]))); bg.inputs[1].default_value = .10; l = bpy.data.lights.new('月', 'SUN'); l.energy = 1.5; l.angle = math.radians(9 if small else .8); o = bpy.data.objects.new('月', l); o.rotation_euler = __import__('mathutils').Vector(cam.MOON).to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o)
    else:
        l = bpy.data.lights.new('灯', 'POINT'); l.energy = cam.LAMP_W; l.shadow_soft_size = .03; o = bpy.data.objects.new('灯', l); o.location = LAMP; s.collection.objects.link(o); n = Net(l); e = n.node('Emission'); n.T.links.new(e.outputs[0], n.node('OutputLight').inputs[0]); a, z = lamp_way(n, V_(n, 'TexCoord', 'Normal')); flat = n.op('SQRT', n.op('MAXIMUM', 1 - z * z, .001)); up = z / flat          # 从灯芯往外看，这一线光穿过哪块玻璃
        c, clear = n.img(f'{PIC}/灯罩.png', a, (n.op('MULTIPLY', up, .94) + 1.62 - .2) / 3.3, 'REPEAT', True); rib = n.ss(.55, 1.0, n.op('COSINE', (a - .0625) * (16 * math.pi))); tint = n.mix((1.0, 1.0, 1.0), c * 1.7 + .10, .42); n.set(e.inputs[0], tint * (1.0, .70, .38) * (1 - rib * .55) * (clear * .35 + .65)); n.set(e.inputs[1], 1.0)
        for o in s.collection.objects:          # 灯架子不挡光：一道道黑影已经画在光里了
            if o.name.split('_')[-1] in ('灯', '灯罩', '灯芯', '灯链'): o.visible_shadow = False
def V_(n, kind, out):
    from nodes import V
    return V(n, n.node(kind).outputs[out], True)


if __name__ == '__main__':
    which, lit = sys.argv[1:3]; o = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a); small = which == '模'; pictures(); t = time.time(); s = scene(WHITE if lit == '白' else MODEL if small else REAL, crooked if small else None); light(s, lit, small)
    if small: c = s.camera.data; c.dof.use_dof = True; c.dof.focus_distance = 6.7; c.dof.aperture_fstop = c.lens / 1000 / (2 * float(o.get('圈', .040)))          # 镜头离得近，景深浅：前头的车、远处的塔都是糊的；圈 是光圈的半径，米
    path = f"{layers.OUT}/料_{which}_{lit}{o.get('名', '_块' if '贴' in sys.argv else '')}.exr"; box = [float(x) for x in o['框'].split(',')] if '框' in o else None; render.go(s, int(o.get('宽', 1920)), int(o.get('采', 96)), path, box, small); D = layers.exr(path); q = np.stack([next(v for k, v in D.items() if k.split('.')[-1] == a) for a in ('RGBA' if small else 'RGB')], -1); np.save(path[:-4] + '.npy', q.astype(np.float16)); os.remove(path)
    if '贴' in sys.argv: f = f'{layers.OUT}/料_{which}_{lit}.npy'; a = np.load(f).astype(np.float32); big = int(o.get('宽', 1920)); a = cv2.resize(a, (big, big * 9 // 16), interpolation=cv2.INTER_CUBIC) if a.shape[1] < big else a; x, y = round(box[0] * a.shape[1] / 1920), round(box[1] * a.shape[1] / 1920); h, w = q.shape[:2]; d = np.minimum(np.minimum(np.arange(w), np.arange(w)[::-1])[None], np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]); soft = np.clip(d / 10, 0, 1)[..., None]; a[y:y + h, x:x + w] += (q - a[y:y + h, x:x + w]) * soft; np.save(f, a.astype(np.float16)); os.remove(path[:-4] + '.npy')
    print(which, lit, q.shape, q.mean((0, 1)).round(4), round(time.time() - t, 1), '秒')
