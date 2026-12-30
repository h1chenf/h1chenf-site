"""给主美看的四张，拼好写上字：sheet.py 合照.png 影子.png 近景文件夹 出图文件夹 名字=说明 名字=说明 …
出 1_合照 2_缩到四分之一 3_涂黑 4_近景（两行三列）"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
play, black, near, out = sys.argv[1:5]
what = [x.split('=', 1) for x in sys.argv[5:]]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
os.makedirs(out, exist_ok=True)


def save(im, name):
    p = os.path.join(out, name + '.jpg')
    im.convert('RGB').save(p, quality=93)
    print(p, im.size)


P = Image.open(play).convert('RGB')
save(P, '1_合照_一屏10.5米')
save(P.resize((P.width // 4, P.height // 4), Image.LANCZOS), '2_缩到四分之一')
save(Image.open(black), '3_涂黑')
w, h, cap, g = 1200, 900, 44, 8
cols = 3 if len(what) > 4 else 2
rows = -(-len(what) // cols)
S = Image.new('RGB', (cols * w + (cols - 1) * g, rows * (h + cap)), (22, 22, 22))
d = ImageDraw.Draw(S)
for i, (n, t) in enumerate(what):
    x, y = i % cols * (w + g), i // cols * (h + cap)
    S.paste(Image.open(os.path.join(near, n + '.png')).convert('RGB').resize((w, h), Image.LANCZOS), (x, y))
    d.text((x + 10, y + h + 6), t, font=F(27), fill=(208, 208, 208))
save(S, '4_近景_一屏3.2米')
