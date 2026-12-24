import sys, where; from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 18)
o, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = []
for n in sys.argv[4:]: i = Image.open(where.OUT + f'out/{n}.jpg'); i = i.resize((w, round(i.height * w / i.width)), Image.LANCZOS); ImageDraw.Draw(i).text((6, 4), n, font=F, fill=(255, 220, 120)); ims.append(i)
h = ims[0].height; r = -(-len(ims) // cols); S = Image.new('RGB', (cols * w + (cols - 1) * 6, r * h + (r - 1) * 6), (200, 60, 60))
for k, i in enumerate(ims): S.paste(i, (k % cols * (w + 6), k // cols * (h + 6)))
S.save(o, quality=88)
