"""给主美看的那一张：show.py 出.jpg 合照.png 近景.png 影子.png [标题]。上头是平时镜头的合照，下头左边缩到四分之一、右边近景，最底下一排黑影子。"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, play, near, black = sys.argv[1:5]; title = sys.argv[5] if len(sys.argv) > 5 else ''
F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 24); W, g, cap = 1920, 12, 40
P, N, B = [Image.open(x).convert('RGB') for x in (play, near, black)]
P = P.resize((W, round(P.height * W / P.width)), Image.LANCZOS)
q = P.resize((W // 4, P.height // 4), Image.LANCZOS)
n = N.resize((W - q.width - g, round(N.height * (W - q.width - g) / N.width)), Image.LANCZOS)
b = B.resize((W, round(B.height * W / B.width)), Image.LANCZOS) if B.width > W else B
S = Image.new('RGB', (W, P.height + n.height + b.height + 3 * cap), (24, 24, 24)); d = ImageDraw.Draw(S); y = 0
S.paste(P, (0, y)); d.text((8, y + P.height + 7), '平时镜头，一屏 10.5 米高　' + title, font=F, fill=(205, 205, 205)); y += P.height + cap
S.paste(q, (0, y)); S.paste(n, (q.width + g, y)); d.text((8, y + q.height + 7), '缩到四分之一', font=F, fill=(205, 205, 205)); d.text((q.width + g + 8, y + n.height + 7), '近景，一屏 3.2 米高', font=F, fill=(205, 205, 205)); y += n.height + cap
S.paste(b, (0, y)); d.text((8, y + b.height + 7), '涂黑的影子', font=F, fill=(205, 205, 205))
S.save(out, quality=93); print(out, S.size)
