#!/usr/bin/env python3
"""没烘以前先看影子：sil.py 出.png 名字=标题 … [--px 一米几个像素] [--wide 一行放多宽，米]
直接问形状函数（只看大形），一件几秒，几件排一排，最左头站着主角（1.75 米）。定了形再烘，省得返工。
画完顺手跟资产库里已经有的影子比一遍，说每件最像谁。"""
import argparse, os, sys
os.environ['TAPER_FORM'] = '1'
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('want', nargs='+'); a.add_argument('--px', type=int, default=150); a.add_argument('--wide', type=float, default=12.5); a.add_argument('--lib')
o = a.parse_args()


def mask(name):
    from lib import Shape
    s = Shape(name); h = 1.0 / o.px; lo, hi = np.array(s.lo, float), np.array(s.hi, float); lo[1] = 0.0
    n = np.ceil((hi - lo) / np.array([h, h, 0.012])).astype(int) + 1; step = 0.012; best = None
    n = np.ceil((hi - lo) / step).astype(int) + 1; g = np.zeros(int(np.prod(n)), np.float32)
    s.L.grid(*[float(x) for x in lo], step, int(n[0]), int(n[1]), int(n[2]), g)
    m = g.reshape(n[2], n[1], n[0]).min(0)                                     # 朝镜头压扁：这一格从前到后碰没碰着
    im = Image.fromarray(m[::-1].astype(np.float32), 'F').resize((round(n[0] * step * o.px), round(n[1] * step * o.px)), Image.BICUBIC)
    v = np.asarray(im); return np.clip(0.5 + v / (1.2 / o.px), 0, 1)               # 1 是空的


if __name__ == '__main__':
    pairs = [w.split('=') for w in o.want]
    with ProcessPoolExecutor(2) as ex: ms = list(ex.map(mask, [p[0] for p in pairs]))
    F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 22); BG, W = 154, round(o.wide * o.px)
    rows, row, x = [], [], round(1.15 * o.px)
    for (n, t), m in zip(pairs, ms):
        if row and x + m.shape[1] > W: rows.append(row); row, x = [], round(1.15 * o.px)
        row.append((x, t, m)); x += m.shape[1] + round(0.45 * o.px)
    rows.append(row); H = round(2.0 * o.px); S = Image.new('L', (W, len(rows) * (H + 44)), BG); d = ImageDraw.Draw(S)
    man = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage', 'hero.png'); hero = Image.open(man).convert('L') if os.path.exists(man) else None
    for r, row in enumerate(rows):
        y = r * (H + 44) + H
        if hero is not None: k = hero.resize((round(hero.width * 1.75 * o.px / hero.height), round(1.75 * o.px)), Image.LANCZOS); S.paste(0, (round(0.35 * o.px), y - k.height), Image.eval(k, lambda v: 255 - v))
        else: d.rectangle([round(0.45 * o.px), y - round(1.75 * o.px), round(0.75 * o.px), y], fill=0)
        for x, t, m in row:
            S.paste(Image.fromarray((m * BG).astype(np.uint8)), (x, y - m.shape[0])); d.text((x, y + 10), t, font=F, fill=40)
    S.save(o.out); print(o.out, S.size)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage'))
    from alike import Shelf
    try: shelf = Shelf(o.lib)
    except OSError as e: raise SystemExit('没跟库里比：%s' % e)
    for (n, t), m in zip(pairs, ms): print('%s，库里最像的：%s' % (t, shelf.say(shelf.near(m < 0.5, max(m.shape) / o.px, skip=['zc_%s_a' % n]))))       # 0.8 往上多半是撞了，见 stage/alike.py
