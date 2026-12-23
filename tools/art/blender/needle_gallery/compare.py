"""轻量版和做细版同一个镜头对着减：打印平均差多少，圈出差得最多的几处，并排存一张。
用法：compare.py 轻量版.png 做细版.png 输出.jpg [几处]"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BLOCK = 60


def main():
    a, b = (Image.open(x).convert('RGB') for x in sys.argv[1:3])
    b = b.resize((a.width, round(b.height * a.width / b.width)), Image.LANCZOS)                   # 两边的画面宽窄一样，做细版上下各多出几行
    y = (b.height - a.height) // 2
    b = b.crop((0, y, a.width, y + a.height))
    f = lambda im: np.asarray(im.filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32).mean(2) / 25.5
    x, z = f(a), f(b)
    d = np.abs(x - z)
    h, w = (np.array(d.shape) // BLOCK)
    q = d[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK).mean((1, 3))
    print(f'明度平均差 {d.mean():.2f}（满分 10），{np.mean(d > 1) * 100:.1f}% 的地方差过 1；整张 轻 {x.mean():.2f} 细 {z.mean():.2f}')
    o = Image.new('RGB', (a.width, a.height * 2 + 8))
    o.paste(a, (0, 0))
    o.paste(b, (0, a.height + 8))
    g = ImageDraw.Draw(o)
    for i in np.argsort(-q.ravel())[:int(sys.argv[4]) if len(sys.argv) > 4 else 0]:
        r, c = divmod(int(i), w)
        s = np.s_[r * BLOCK:(r + 1) * BLOCK, c * BLOCK:(c + 1) * BLOCK]
        print(f'  ({c * BLOCK}, {r * BLOCK}) 差 {q[r, c]:.2f}：轻 {x[s].mean():.1f} 细 {z[s].mean():.1f}')
        for t in (0, a.height + 8):
            g.rectangle((c * BLOCK, t + r * BLOCK, (c + 1) * BLOCK, t + (r + 1) * BLOCK), outline=(255, 60, 40), width=2)
    o.save(sys.argv[3], quality=92)


if __name__ == '__main__':
    main()
