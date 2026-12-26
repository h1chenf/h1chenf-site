"""把画出来的两张和现在的戏台放到一起。用法：sheet.py 出到哪个文件夹"""
import os, shutil, sys, numpy as np, cv2, cam
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 34); w, h, gap, top = 1600, 900, 16, 62
now = cv2.imread(os.environ.get('TAILOR_NOW', '/mnt/project-files/art-tools/boss-arenas/裁缝/真布_12-26/整台_停着.png')); k = h / now.shape[0]; now = cv2.resize(now, (round(now.shape[1] * k), h), interpolation=cv2.INTER_AREA); side = (w - now.shape[1]) // 2; now = cv2.copyMakeBorder(now, 0, 0, side, w - now.shape[1] - side, cv2.BORDER_REPLICATE); new = cv2.resize(cv2.imread(f'{cam.WORK}/画/架住_4K.jpg'), (w, h), interpolation=cv2.INTER_AREA)
S = Image.new('RGB', (w + 2 * gap, 2 * (h + top) + gap), (24, 24, 24)); d = ImageDraw.Draw(S)
for i, (a, t) in enumerate(((now, '现在的戏台：模型加打光'), (new, '同一批模型、同一个镜头，画出来'))): d.text((gap + 4, i * (h + top) + 14), t, fill=(235, 230, 218), font=F); S.paste(Image.fromarray(a[..., ::-1]), (gap, i * (h + top) + top))
S.save(f'{OUT}/现在的戏台和画出来.jpg', quality=92); [shutil.copyfile(f'{cam.WORK}/画/{a}_4K.jpg', f'{OUT}/{b}.jpg') for a, b in (('架住', '架住'), ('静', '没打的时候'))]
