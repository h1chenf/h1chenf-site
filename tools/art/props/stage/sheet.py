"""把几张图拼成一张给人看：sheet.py 出图 宽 行…；每行：图|裁x0,y0,x1,y1|说明;图|裁|说明"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, W, rows = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
gap, cap = 14, 46
done = []
for r in rows:
    cells = [c.split('|') for c in r.split(';')]
    ims = []
    for p, b, t in cells:
        im = Image.open(p).convert('RGB')
        k = 1.0
        if '*' in b:
            b, k = b.split('*'); k = float(k)
        if b: im = im.crop(tuple(map(int, b.split(','))))
        ims.append((im, t, k))
    room = W - gap * (len(ims) + 1)
    h = room / sum(i.width / i.height for i, _, _ in ims)
    done.append(([(i.resize((max(1, round(i.width / i.height * h)), round(h)), Image.LANCZOS), t) for i, t, _ in ims], round(h)))
H = gap + sum(h + cap + gap for _, h in done)
S = Image.new('RGB', (W, H), (24, 24, 24)); d = ImageDraw.Draw(S); y = gap
for ims, h in done:
    x = gap
    for im, t in ims:
        S.paste(im, (x, y)); d.text((x + 4, y + h + 8), t, font=F(26), fill=(205, 205, 205)); x += im.width + gap
    y += h + cap + gap
S.save(out, quality=93)
print(out, S.size)
