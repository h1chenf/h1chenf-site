#!/usr/bin/env python3
"""跟 shell.py 一样给大件封后头，壳子换成黑的。shell.py 的壳子拿头一个点的颜色，多半是灰的：洞里、檐底下大形凹进去的地方，粗壳会从网格后头探出来一角，
黑里飘着几片灰三角。这儿改取贴图里最黑的那一点（洞底，或者最深的缝）。cave_shell.py zc_mouth_split"""
import os, runpy, sys
import numpy as np
from PIL import Image, ImageFilter
import lib
HERE = os.path.dirname(os.path.abspath(__file__))
write = lib.write_glb


def dark(path, name, pieces):
    uv = pieces[0][1]['uv']
    im = Image.open(os.path.join(os.path.dirname(path), '..', 'tex', name + '_alb.jpg')).convert('L').filter(ImageFilter.BoxBlur(4))
    a = np.asarray(im)
    h, w = a.shape
    k = a[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
    pieces[-1][1]['uv'][:] = uv[k.argmin()]
    print('    壳子取最黑的一点：%d / 255' % k.min())
    write(path, name, pieces)


lib.write_glb = dark
runpy.run_path(os.path.join(HERE, 'shell.py'), run_name='__main__')
