"""把渲好的图拼成给用户看的：上下对照、近看。
用法：show.py 对照 我的图.png 存成.jpg ["下面那张叫什么"]
      show.py 近看 我的图.png 存成.jpg 左,上,右,下 [宽=1600]      框按 1344×768 的坐标写
      show.py 轻量 Blender的图.png 游戏截图.png 输出目录          同镜头上下比一张，四处放大左右比一张"""
import sys
from PIL import Image, ImageDraw, ImageFont
import plan as p
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'; f = lambda s: ImageFont.truetype(FONT, s)
BAR = (14, 15, 19)


def pair(mine, out, name='Blender 里做的'):
    b = Image.open(mine).convert('RGB'); w, h = b.size; a = Image.open(p.REF).convert('RGB').resize((w, h), Image.LANCZOS); t = round(w * .033); o = Image.new('RGB', (w, (h + t) * 2), BAR); d = ImageDraw.Draw(o)
    for i, (m, s) in enumerate(((a, '你的图'), (b, name))): y = i * (h + t); o.paste(m, (0, y + t)); d.text((round(t * .4), y + t / 2), s, font=f(round(t * .55)), fill=(235, 235, 238), anchor='lm')
    o.save(out, quality=93); print(out, o.size)
def near(mine, out, box, wide='宽=1600'):
    m = Image.open(mine).convert('RGB'); s = m.width / 1344; m = m.crop([round(float(x) * s) for x in box.split(',')]); w = int(wide.split('=')[1]); m = m.resize((w, round(m.height * w / m.width)), Image.LANCZOS); m.save(out, quality=93); print(out, m.size)

SPOTS = (('左岸的空壳', (60, 440, 330, 590)), ('针尖和水里的倒影', (540, 470, 810, 620)), ('白针旁边的岩顶', (690, 10, 960, 160)), ('右岸的旧城', (1020, 250, 1290, 400)))
def light(blend, game, out):
    g = Image.open(game).convert('RGB'); w, h = g.size; b = Image.open(blend).convert('RGB').resize((w, round(w * 768 / 1344)), Image.LANCZOS); cut = (b.height - h) // 2; b = b.crop((0, cut, w, cut + h)); t = round(w * .033)
    def bar(o, d, x, y, s): d.text((x + round(t * .4), y + t / 2), s, font=f(round(t * .55)), fill=(235, 235, 238), anchor='lm')
    o = Image.new('RGB', (w, (h + t) * 2), BAR); d = ImageDraw.Draw(o)
    for i, (m, s) in enumerate(((b, 'Blender 里的'), (g, '游戏里跑的轻量版'))): o.paste(m, (0, i * (h + t) + t)); bar(o, d, 0, i * (h + t), s)
    o.save(f'{out}/1_同镜头_上Blender_下游戏里.jpg', quality=93); k, S = w / 1344, 2
    W, H = round(270 * k * S), round(150 * k * S); o = Image.new('RGB', (W * 2 + 8, (H + t) * len(SPOTS)), BAR); d = ImageDraw.Draw(o)
    for i, (s, q) in enumerate(SPOTS):
        y = i * (H + t); box = [round(q[0] * k), round(q[1] * k) - cut, round(q[2] * k), round(q[3] * k) - cut]
        for j, (m, n) in enumerate(((b, 'Blender'), (g, '游戏里'))): o.paste(m.crop(box).resize((W, H), Image.LANCZOS), (j * (W + 8), y + t)); bar(o, d, j * (W + 8), y, f'{s}　{n}')
    o.save(f'{out}/2_放大看_左Blender_右游戏里.jpg', quality=93); print(out, o.size)


if __name__ == '__main__': {'对照': pair, '近看': near, '轻量': light}[sys.argv[1]](*sys.argv[2:])
