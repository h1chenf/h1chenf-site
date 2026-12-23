"""把出好的图拼成给人看的：
sheet.py 对照 我的.png 输出.jpg            上头是概念图，下头是同一个镜头的
sheet.py 路线 立面.png 输出.jpg            整面平着看的那张，标上路怎么走、一屏有多大
sheet.py 拼 输出.jpg 图.png=说明 ...       两张一排拼起来，底下一行字"""
import sys, numpy as np
import plan as p, kit as k
from PIL import Image, ImageDraw, ImageFont
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
INK, RED, PAPER = (28, 32, 44), (196, 40, 40), (245, 246, 249)
SCREEN = (W_, H_) = p.W / p.PPM, p.H / p.PPM                                   # 一屏多大（米）
ROUTE = [('石台 44 米', [(-3.6, -11.0, 0), (-3.9, 10, 0), (-7.6, 27.5, 0), (-7.3, 30.6, 0)]), ('长阶', p.FLIGHT1), ('转角', [p.FLIGHT1[-1], (4.0, 13.1, 3.6), p.FLIGHT2[0]]), ('陡阶', p.FLIGHT2), ('小露台', [p.FLIGHT2[-1], (9.4, 28.6, 9.0), p.BRIDGE[0]]), ('窄桥', p.BRIDGE), ('吊着的圆台，14 米宽', [p.BRIDGE[-1], (20.6, 38.6, 14.6), (25.5, 41.0, 14.6)])]


def font(s): return ImageFont.truetype(FONT, s)
def text(d, xy, t, s, c=INK, anchor='mm', back=True):
    f = font(s); b = d.textbbox(xy, t, f, anchor=anchor); e = s * .32
    if back: d.rounded_rectangle((b[0] - e, b[1] - e * .8, b[2] + e, b[3] + e * .8), e, fill=PAPER)
    d.text(xy, t, c, f, anchor=anchor)


def dashed(d, a, b, c, w, on=16, off=10):
    a, b = np.array(a, float), np.array(b, float); l = np.linalg.norm(b - a); u = (b - a) / l; [d.line([*(a + u * q), *(a + u * min(q + on, l))], fill=c, width=w) for q in np.arange(0, l, on + off)]


def compare(mine, out):
    a = Image.open(f'{k.WORK}/ref.png').convert('RGB'); b = Image.open(mine).convert('RGB'); w = max(a.width, b.width); f = lambda im: im if im.width == w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); a, b = f(a), f(b); o = Image.new('RGB', (w, a.height + b.height + 10), INK); o.paste(a, (0, 0)); o.paste(b, (0, a.height + 10)); d = ImageDraw.Draw(o); s = w // 56; text(d, (s, s), '你的图', s, anchor='lt'); text(d, (s, a.height + 10 + s), 'Blender 里搭的，同一个镜头（黑影是主角，摆着比大小）', s, anchor='lt'); o.save(out, quality=92)


def route(img, out):
    import scene
    (_, y0, z0), _, wide = scene.FLAT['立面']; im = Image.open(img).convert('RGB'); m = im.width / wide; to = lambda q: (im.width / 2 + (q[1] - y0) * m, im.height / 2 - (q[2] - z0) * m); d = ImageDraw.Draw(im); s = im.width // 72; lw = max(3, im.width // 260)
    a, b = to((0, -12.2, -3.2 + H_)), to((0, -12.2 + W_, -3.2)); [dashed(d, *e, INK, max(2, lw // 2)) for e in (((a[0], a[1]), (b[0], a[1])), ((b[0], a[1]), (b[0], b[1])), ((b[0], b[1]), (a[0], b[1])), ((a[0], b[1]), (a[0], a[1])))]; text(d, ((a[0] + b[0]) / 2, a[1]), f'一屏这么大（{W_:.1f} × {H_:.1f} 米）', s)
    L = []; at = {}
    for n, P in ROUTE: C = k.curve(np.asarray(P, float), 40); U = [to(q) for q in C]; at[n] = U; L += U
    for c, w in ((PAPER, lw * 3), (RED, lw * 3 // 2)): d.line(L, fill=c, width=w, joint='curve')
    for n, U in at.items():                                                                             # 每一段当中一个箭头
        i = len(U) // 2; q, r = np.array(U[i - 2]), np.array(U[i + 3]); u = (r - q) / (np.linalg.norm(r - q) + 1e-9); v = np.array([-u[1], u[0]]); t = np.array(U[i]) + u * lw * 3; b_ = t - u * lw * 7; d.polygon([tuple(t), tuple(b_ + v * lw * 3.4), tuple(b_ - v * lw * 3.4)], fill=RED, outline=PAPER)
    off = {'石台 44 米': (-8.0, -2.0), '长阶': (3.0, -2.6), '转角': (-3.0, .2), '陡阶': (-3.2, 1.2), '小露台': (1.2, 1.9), '窄桥': (-2.6, 1.0), '吊着的圆台，14 米宽': (2.0, 2.4)}
    for n, U in at.items(): x, y = U[len(U) // 2]; text(d, (x + off[n][0] * m, y - off[n][1] * m), n, s, RED)
    im.save(out, quality=92)


def grid(out, items, w=960):
    I = []
    for it in items: f, t = it.split('='); im = Image.open(f).convert('RGB'); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); d = ImageDraw.Draw(im); text(d, (14, im.height - 14), t, 20, anchor='lb'); I.append(im)
    h, r = I[0].height, (len(I) + 1) // 2; o = Image.new('RGB', (w * 2 + 8, h * r + 8 * (r - 1)), INK); [o.paste(im, ((w + 8) * (i % 2), (h + 8) * (i // 2))) for i, im in enumerate(I)]; o.save(out, quality=90)


if __name__ == '__main__': {'对照': lambda a: compare(*a), '路线': lambda a: route(*a), '拼': lambda a: grid(a[0], a[1:])}[sys.argv[1]](sys.argv[2:])
