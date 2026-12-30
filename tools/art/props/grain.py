#!/usr/bin/env python3
"""贴近看的细粒：一张小图反复铺在大石头上，补上两厘米以下的高低、深浅。大崖一张贴图管十来米，一个像素五六毫米，人站在跟前会糊，靠它补。
grain.py 名字 [--size 1024] [--under 0.05] --out 文件夹  →  zc_grain_<名字>.png：红绿 = 凹凸往哪边歪（跟法线图一样），蓝 = 深浅（0.5 是平均），透明那一路 = 糙（0.5 是平均）
只留比 under 米小的起伏：大的照石头自己的来，铺开了也看不出是一张图反复贴。素材是 scans.py 下好的 Poly Haven 扫描（CC0）。"""
import argparse, json, os, urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scans import HOME, get
Image.MAX_IMAGE_PIXELS = None
a = argparse.ArgumentParser()
a.add_argument('name'); a.add_argument('--size', type=int, default=1024); a.add_argument('--under', type=float, default=0.05); a.add_argument('--out', required=True); a.add_argument('--gain', type=float, default=1.0)
o = a.parse_args()
m = json.loads(get('https://api.polyhaven.com/info/' + o.name))['dimensions'][0] / 1000
raw = lambda k: Image.open(os.path.join(HOME, 'raw', '%s_%s.jpg' % (o.name, k)))
n = o.size
wide = o.under / m * n
soft = lambda x: gaussian_filter(x, wide, mode='wrap')
N = np.asarray(raw('nor').convert('RGB').resize((n, n), Image.BOX), np.float32) / 127.5 - 1
s = N[..., :2] / np.maximum(N[..., 2:], 0.25)
s = np.stack([s[..., 0] - soft(s[..., 0]), s[..., 1] - soft(s[..., 1])], -1) * o.gain
L = np.asarray(raw('diff').convert('L').resize((n, n), Image.BOX), np.float32) / 255
L = np.maximum(L, 0.02) ** 2.2
t = L / np.maximum(soft(L), 1e-3)
R = np.asarray(raw('rough').convert('L').resize((n, n), Image.BOX), np.float32) / 255
r = R - soft(R)
u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
out = os.path.join(o.out, 'zc_grain_%s.png' % o.name)
os.makedirs(o.out, exist_ok=True)
Image.fromarray(np.stack([u8(s[..., 0] * 0.5 + 0.5), u8(s[..., 1] * 0.5 + 0.5), u8(t * 0.5), u8(r + 0.5)], -1), 'RGBA').save(out)
print('%s：铺 %.2f 米，一米 %d 个像素；斜度 %.2f，深浅 %.2f，糙 %.2f（都是上下浮动多少）' % (out, m, n / m, s.std(), t.std(), r.std()))
