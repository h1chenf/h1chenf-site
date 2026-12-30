"""裁一块放大看，顺便量明暗：crop.py 图 x0,y0,x1,y1 倍数 出图"""
import sys
import numpy as np
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB'); b = tuple(map(int, sys.argv[2].split(','))); k = float(sys.argv[3])
c = im.crop(b); c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS).save(sys.argv[4])
x = np.asarray(c, float) / 255; x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4); y = (x * [0.2126, 0.7152, 0.0722]).sum(-1)
L = np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y) / 10
print('明暗 平均 %.1f，五档 %s' % (L.mean(), ' '.join('%.1f' % q for q in np.percentile(L, [5, 25, 50, 75, 95]))))
