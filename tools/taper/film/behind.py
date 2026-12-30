#!/usr/bin/env python3
"""从左到右一米一米量人身后有多亮。人是全黑的，身后太暗就看不清，换完一间房拿它过一遍。

先连着拍一排图，拍完旁边会有一份 镜头.json，记着每张的镜头在哪、一屏几米高：
    …… -- --room=street --film-tier=1 --script=res://rooms/film/shoot.gd --out=<文件夹> --clean --list="a:-9,b:-3,c:4,d:10.4,e:17,f:22,g:27,h:30.5"
再量（要 Pillow、numpy）：
    tools/art/.venv/bin/python tools/taper/film/behind.py <文件夹> [--low 1.5]

明暗写成 0 到 10，是屏幕上看见的灰度。腿 = 脚往上 0.05 到 0.9 米，身子 = 0.9 到 1.8 米。
低于 1.5 就算看不清：先让墙自己亮一点，或者把身后的房子挪开、露出亮雾；不给人打光，不铺灰雾，不把天压暗。
"""
import argparse, json, os
import numpy as np
from PIL import Image

FOOT = 0.70                                         # 脚在画面从上往下七成的地方（follow_cam.gd 的 FOOT_AT）
BANDS = (('腿', 0.05, 0.9), ('身子', 0.9, 1.8))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--low', type=float, default=1.5, help='低于这个数算看不清')
    a = ap.parse_args()
    seen = {}                                       # 第几米 → 每张图量到的 [腿, 身子]
    for name, (cam, view, hero) in json.load(open(os.path.join(a.folder, '镜头.json'), encoding='utf-8')).items():
        rgb = np.asarray(Image.open(os.path.join(a.folder, name + '.png')).convert('RGB'), dtype=np.float64) / 255
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722]) * 10
        h, w = lum.shape
        k = h / view                                # 一米几个像素
        print('%s：整张 %.2f，黑的（不到 0.8）占 %.0f%%，亮的（过 6）占 %.1f%%' % (name, lum.mean(), (lum < 0.8).mean() * 100, (lum > 6).mean() * 100))
        for x in range(int(np.ceil(cam - w / 2 / k)) + 1, int(cam + w / 2 / k) - 1):      # 画面两头有暗角，各让出一米
            if hero - 1.6 < x < hero + 1.6:         # 他自己站在这儿，刀往前伸出去一米多
                continue
            l, r = int(w / 2 + (x - cam) * k), int(w / 2 + (x + 1 - cam) * k)
            seen.setdefault(x, []).append([lum[int(h * FOOT - top * k):int(h * FOOT - low * k), l:r].mean() for _, low, top in BANDS])
    dim = []
    print('\n从第几米起　' + '　'.join(n for n, _, _ in BANDS))
    for x in sorted(seen):
        got = np.min(seen[x], axis=0)               # 几张都照到的，取最暗的那张
        print('%8d　%s%s' % (x, '　'.join('%4.1f' % v for v in got), '　← 看不清' if got.min() < a.low else ''))
        if got.min() < a.low:
            dim.append(x)
    print('\n' + ('看不清的有 %d 米，从这几米起：%s' % (len(dim), '、'.join(map(str, dim))) if dim else '从头到尾都看得清'))


if __name__ == '__main__':
    main()
