"""照 docs/08 第 7.4 节量短片里的画面：check08.py 出图.png 目录:格 目录:格 …
每格量：主角比身后亮多少（第 2 条）、两值化以后黑白各占多少（第 3 条）、极亮的点有几个在哪（第 4 条）；出图上排是缩到 1/4 的样子（第 1 条），下排是纯黑白。
V 按 0–10：0.299R+0.587G+0.114B。"""
import sys, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
S = '/home/user/feel/shots/'
out, picks = sys.argv[1], [a.split(':') for a in sys.argv[2:]]
top, bot = [], []
for d, n in picks:
    im = Image.open(f'{S}{d}/{int(n):04d}.jpg').convert('RGB'); a = np.asarray(im).astype(np.float32)
    V = (a @ np.array([0.299, 0.587, 0.114], np.float32)) / 25.5
    big = im.resize((480, 270), Image.BOX)
    # 主角：画面正中一带最黑的那一团（墨色主体 V < 1）。身后：它外面一圈 14–40 像素，不算脚下的地面
    h, w = V.shape
    m = np.zeros_like(V, bool); y0, y1 = int(h * .55), int(h * .885); x0, x1 = int(w * .36), int(w * .58)
    m[y0:y1, x0:x1] = V[y0:y1, x0:x1] < 0.75
    mi = Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    near = np.asarray(mi.filter(ImageFilter.BoxBlur(14))) > 3; far = np.asarray(mi.filter(ImageFilter.BoxBlur(34))) > 3
    m = np.asarray(mi) > 128; ring = far & ~near; ring[int(h * .87):] = False
    hot = np.argwhere(V > 8.8)
    where = '' if len(hot) == 0 else '，最左 %d 最右 %d 最上 %d 最下 %d' % (hot[:, 1].min(), hot[:, 1].max(), hot[:, 0].min(), hot[:, 0].max())
    med = 2.4
    bw = V > med
    print(f'{d}:{n}  主角 V {np.median(V[m]) if m.any() else -1:.1f}，身后 V {np.median(V[ring]) if ring.any() else -1:.1f}（最暗一成 {np.percentile(V[ring], 10) if ring.any() else -1:.1f}）；'
          f'黑 {100 * (1 - bw.mean()):.0f}% 白 {100 * bw.mean():.0f}%；V>8.8 的点 {len(hot)} 个{where}；整张最亮 {V.max():.1f}')
    top.append(big); bot.append(Image.fromarray((np.asarray(Image.fromarray(V * 25.5).convert('L').resize((480, 270), Image.BOX)) > med * 25.5).astype('uint8') * 255).convert('RGB'))
W = Image.new('RGB', (482 * len(top), 544), (120, 60, 60))
for i, (t, b) in enumerate(zip(top, bot)): W.paste(t, (482 * i, 0)); W.paste(b, (482 * i, 272))
W.save(out)
