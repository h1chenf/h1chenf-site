"""把画出来的小镇和现在游戏里的样子上下摆到一起，连同大图一起收好。用法：sheet.py 出到哪个文件夹"""
import os, shutil, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import cam

OUT = sys.argv[1]
NOW = os.environ.get('TOWN_NOW', '/mnt/project-files/art-tools/套色淡彩_落地_Fable版/图/v2_now.jpg')          # 现在的小镇，同一个镜头
FONT = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 34)
W, H, GAP, TOP = 1600, 900, 16, 62

os.makedirs(OUT, exist_ok=True)
sheet = Image.new('RGB', (W + 2 * GAP, 2 * (H + TOP) + GAP), (24, 24, 24))
pen = ImageDraw.Draw(sheet)
for i, (path, name) in enumerate(((NOW, '现在的小镇'), (f'{cam.WORK}/画/小镇_4K.jpg', '同一个地方、同一个镜头，画出来'))):
    a = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    pen.text((GAP + 4, i * (H + TOP) + 14), name, fill=(226, 230, 233), font=FONT)
    sheet.paste(Image.fromarray(a[..., ::-1]), (GAP, i * (H + TOP) + TOP))
sheet.save(f'{OUT}/现在和画出来.jpg', quality=92)
shutil.copyfile(f'{cam.WORK}/画/小镇_4K.jpg', f'{OUT}/小镇.jpg')
