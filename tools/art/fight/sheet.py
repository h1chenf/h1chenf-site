"""把画出来的两格和游戏里现在的样子并排放，裁到打架那一块。用法：sheet.py 出到哪个文件夹"""
import os, shutil, sys, numpy as np, cv2, cam, layers
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 30); w, h, gap, top = 960, 540, 14, 58
crop = lambda p: Image.fromarray(cv2.resize(cv2.imread(p)[700:1600, 1150:2750, ::-1], (w, h), interpolation=cv2.INTER_AREA))
S = Image.new('RGB', (2 * w + 3 * gap, top + 2 * (h + top) + gap), (24, 24, 24)); d = ImageDraw.Draw(S)
for i, t in enumerate(('游戏里现在', '画出来')): d.text((gap + i * (w + gap) + 4, 14), t, fill=(235, 230, 218), font=F)
for r, (tick, name, t) in enumerate((('056', '亮', '它要刺过来，嘴尖先亮一下'), ('084', '打', '你架住，嘴插进地里'))):
    y = top + r * (h + top)
    for i, p in enumerate((f'{cam.WORK}/out/{tick}.png', f'{layers.WORK}/画/{name}_4K.jpg')): S.paste(crop(p), (gap + i * (w + gap), y))
    d.text((gap + 4, y + h + 10), t, fill=(190, 186, 176), font=F)
S.save(f'{OUT}/游戏里现在和画出来.jpg', quality=92); [shutil.copyfile(f'{layers.WORK}/画/{a}_4K.jpg', f'{OUT}/{b}.jpg') for a, b in (('打', '架住'), ('亮', '要刺过来'), ('静', '没打的时候'))]
