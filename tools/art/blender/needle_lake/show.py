"""把渲好的图拼成给用户看的：上下对照、近看。
用法：show.py 对照 我的图.png 存成.jpg ["下面那张叫什么"]
      show.py 近看 我的图.png 存成.jpg 左,上,右,下 [宽=1600]      框按 1344×768 的坐标写"""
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


if __name__ == '__main__': {'对照': pair, '近看': near}[sys.argv[1]](*sys.argv[2:])
