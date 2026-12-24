"""台面的大理石。一层层流动的石纹（像伊斯坦布尔圣索菲亚铺的那种条纹石），以台子正中那条缝左右对拼，两边的纹合起来是一朵套一朵、往台里烧的焰。
花纹是算出来的一张图，存在 WORK/大理石.png：u 从正中往两边、v 从台口往里，都用镜像接着铺，所以一张就够铺到后厅尽头。
用法：stone.py          重画这张图（约半分钟）
      stone.py 看 图.png  从上往下看，和从主镜头看过去各一条"""
import sys, numpy as np
import kit as k
from kit import A, ss
FILE = f'{k.WORK}/大理石.png'
W, H, PPM = 11.4, 15.2, 200                    # 一张图盖多宽、多深（米），一米多少像素
Y0 = -2.34                                     # 图的下边对着台口边
DARK, LIGHT = 2.1, 6.3                         # 石头最深、最浅的明度（docs/08 的 0–10）
SLOPE = 1.15, 1.25                               # 石纹斜着走：往两边、往台里各走一米，过几层。斜的纹从镜头看是一道道往台心收的线，台子才显得深
TW, TL, GAP, SLIP = .95, 1.9, .007, (.22, .40)   # 石板宽、长、半条缝（米）；每块石板的纹往两边、往前后各错开多少：错开了才看得出是一块块拼的，不然像一片水
ROUGH, WAVE, MATTE = (.12, .24), .0008, .45      # 粗糙从多少到多少；石面起伏多高（米）；几成不反光（贴着地面看，全反光就只剩倒影、看不见石纹了）


def _hash(i, j, s): h = (i * 374761393 + j * 668265263 + s * 974711) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff).astype(np.float32) / 65535
def _noise(x, y, s):
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, w = (x - i).astype(np.float32), (y - j).astype(np.float32); u, w = (t * t * t * (t * (t * 6 - 15) + 10) for t in (u, w)); a, b, c, d = _hash(i, j, s), _hash(i + 1, j, s), _hash(i, j + 1, s), _hash(i + 1, j + 1, s); return ((a + (b - a) * u) * (1 - w) + (c + (d - c) * u) * w) * 2 - 1
def _fbm(x, y, s, n=4, g=.5):
    r, a, t = 0, 1, 0
    for i in range(n): r = r + a * _noise(x * 2 ** i + i * 17.3, y * 2 ** i - i * 9.1, s + i * 31); t += a; a *= g
    return r / t


def cracks(shape, ppm, seed=5):
    """斜着穿过石纹的脉：从一处起头，歪歪扭扭往前走，半路岔出一两支，越走越细，两边洇开一点。白的一层、深的一层。"""
    from PIL import Image, ImageDraw, ImageFilter
    g = k.rng(seed); out = []
    for n, wide, lean in ((30, .058, (.55, 1.35)), (18, .036, (.8, 1.45))):
        im = Image.new('L', (shape[1], shape[0]), 0); dr = ImageDraw.Draw(im)
        def walk(p, a, length, w, deep):
            step, a0 = .06, a
            for i in range(int(length / step)):
                a += g.normal(0, .16) + .10 * (a0 - a); q = p + step * A(np.cos(a), np.sin(a)); f = (1 - i * step / length) ** .8; dr.line([*(p * ppm), *(q * ppm)], fill=int(60 + 195 * f * g.uniform(.6, 1)), width=max(1, int(round(w * f * ppm * g.uniform(.5, 1.3))))); p = q
                if deep < 3 and g.random() < .035: walk(p, a0 + g.choice((-1, 1)) * g.uniform(.4, .9), length * g.uniform(.15, .4), w * .55, deep + 1)
        for i in range(n): walk(A(g.uniform(-1, W), g.uniform(0, H)), g.choice((-1, 1)) * g.uniform(*lean), g.uniform(3, 9), wide * g.uniform(.35, 1), 0)
        v = np.asarray(im, np.float32); s = np.asarray(im.filter(ImageFilter.GaussianBlur(.006 * ppm)), np.float32); wash = np.asarray(im.filter(ImageFilter.GaussianBlur(.035 * ppm)), np.float32); out.append(np.clip((.25 * v + .65 * s + .7 * wash) / 255, 0, 1))
    return out


def sheet(ppm=PPM, seed=4):
    """整张石头的明度（0–10），第一行是靠台口的那头。"""
    x, y = np.meshgrid((np.arange(int(W * ppm)) + .5) / ppm, (np.arange(int(H * ppm)) + .5) / ppm); x, y = x.astype(np.float32), y.astype(np.float32); cloud = _fbm(x * .35, y * .5, seed + 21, 5); fold = _fbm(x * .42 + 2, y * .55, seed + 11, 5, .55)
    f = SLOPE[0] * x + SLOPE[1] * y + 1.05 * _fbm(x * .15 + 5, y * .13 + 3, seed + 7, 4) + .34 * fold + .06 * _fbm(x * 2.2, y * 2.6, seed + 13, 4)                # 顺着这个数走，就是一层层的石纹：从两边台口斜着往正中、往台里收，半路揉皱
    line = lambda q, s: _noise(q, np.full_like(q, s * 3.7), seed + s); wide = _noise(x * .5, y * .8, seed + 71) * .5 + .5                                                 # 细层有的地方清楚，有的地方化掉
    t = .5 + .60 * (.62 * line(f * 1.05, 1) + .38 * line(f * 2.6, 2)) + .26 * ss(.35, .75, wide) * (.6 * line(f * 8, 3) + .4 * line(f * 19, 4)) + .24 * cloud + .10 * _fbm(x * 3, y * 4, seed + 61, 5)
    white, black = cracks(x.shape, ppm); V = DARK + (LIGHT - DARK) * ss(.12, .88, t); return np.clip(V + (LIGHT + .7 - V) * .70 * white - 1.5 * black, DARK - .2, LIGHT + .6)


def paint():
    """上色存图：深的地方偏蓝灰，浅的地方近白。除掉 TONE_K，乘上顶点色才是原来的深浅，和别的材质一个规矩。"""
    from PIL import Image
    V = sheet()[..., None] / 10; h0, h1 = A(.955, .975, 1.075), A(1.015, .990, .985); s = ss(.33, .72, V); C = V * (h0 + (h1 - h0) * s); lin = lambda q: np.where(q <= .04045, q / 12.92, ((q + .055) / 1.055) ** 2.4); C = lin(C) / k.TONE_K; C = np.where(C <= .0031308, C * 12.92, 1.055 * C ** (1 / 2.4) - .055); Image.fromarray((np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(FILE)


def lay(me):
    """给铺好的地面贴上石纹的坐标。"""
    n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); i = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', i); me.uv_layers.new(name='石纹').data.foreach_set('uv', uv(V.reshape(-1, 3))[i].astype(np.float32).ravel())


def dress(ma, b, plain):
    """材质：石纹那张图乘上顶点色；抛光的石头，亮得不匀，微微起伏，倒影就一道一道地晃。"""
    import bpy
    N, K = ma.node_tree.nodes, ma.node_tree.links; t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(FILE, check_existing=True); t.extension = 'MIRROR'; t.interpolation = 'Cubic' if not plain else 'Linear'; x = b.inputs['Base Color'].links[0].from_node; K.new(t.outputs[0], x.inputs[7])
    if plain: return
    co = N.new('ShaderNodeTexCoord').outputs['Object']
    def noise(scale, detail=3): m = N.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = scale; K.new(co, m.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; K.new(m.outputs[0], n.inputs['Vector']); return n.outputs[0]
    r = N.new('ShaderNodeMapRange'); [setattr(r.inputs[i], 'default_value', q) for i, q in ((1, .3), (2, .7), (3, ROUGH[0]), (4, ROUGH[1]))]; K.new(noise((.7, .45, 1), 4), r.inputs[0]); K.new(r.outputs[0], b.inputs['Roughness'])
    u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 1; u.inputs['Distance'].default_value = WAVE; K.new(noise((.55, 1.5, 1), 2), u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])
    d = N.new('ShaderNodeBsdfDiffuse'); K.new(x.outputs[2], d.inputs[0]); w = N.new('ShaderNodeMixShader'); w.inputs[0].default_value = MATTE; K.new(b.outputs[0], w.inputs[1]); K.new(d.outputs[0], w.inputs[2]); K.new(w.outputs[0], next(q for q in N if q.type == 'OUTPUT_MATERIAL').inputs[0])


def plank(x, y):
    """(x, y) 落在哪块石板上：(第几列, 第几行)。一列隔一列错开半块。"""
    i = np.floor(np.asarray(x) / TW); return i, np.floor((np.asarray(y) - Y0 - .16) / TL + .5 * (i % 2))


def uv(V):
    """每个点在图上的位置。每块石板错开一点，缝两边的纹就不会接得一丝不差。"""
    V = np.asarray(V); c = V[:, 0], V[:, 1]; i, j = plank(*c); q = lambda n: _hash(i.astype(np.int64), j.astype(np.int64), n) - .5; return np.stack([(c[0] + q(91) * SLIP[0]) / W, (c[1] - Y0 + q(92) * SLIP[1]) / H], 1)


if __name__ == '__main__':
    from PIL import Image
    if sys.argv[1:2] != ['看']: paint(); print(FILE)
    a = np.asarray(Image.open(FILE).convert('L'))[::-1]; a = np.vstack([a, a[::-1], a, a[::-1]]); a = np.hstack([a[:, ::-1], a]); r = np.arange(590, 659, .25); d = 1152 * 1.055 / (r - 569 + .5); X = (np.arange(1344) - 672) * d[:, None] / 1152; Y = d[:, None] - 16 + 0 * X; cam = a[np.clip((Y - Y0) * PPM, 0, len(a) - 1).astype(int), np.clip(X * PPM + W * PPM, 0, a.shape[1] - 1).astype(int)]
    top = Image.fromarray(a[:int(H * PPM)][::-1]).resize((1344, round(1344 * H / W / 2)), Image.BOX); im = Image.new('L', (1344, top.height + 290), 0); im.paste(top, (0, 0)); im.paste(Image.fromarray(cam), (0, top.height + 10)); im.save(sys.argv[2] if len(sys.argv) > 2 else '/tmp/大理石.png')
