#!/usr/bin/env python3
"""大石头表面的细处从现成的扫描里取（Poly Haven，CC0）：大形、断面、雨沟还是自己的函数，指甲盖到半米的高低和深浅照真石头来。
scans.py [名字…] 下载、换成 cliff 那几份 .cpp 能直接读的 .scan，放在 ~/.cache/taper-tools/scans（环境变量 TAPER_SCANS 可以改）。
.scan：四个字 SCAN，一个整数 n，四个小数（这张图铺几米、最深到最高几米、平均多亮、平均多糙），再是 n×n 的高低（16 位）、亮（8 位，开方存）、糙（8 位）。"""
import json, os, struct, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

WANT = {'marble_cliff_05': '4k', 'marble_cliff_04': '4k', 'marble_cliff_03': '4k', 'marble_cliff_02': '4k', 'marble_cliff_01': '4k', 'dark_rock_02': '4k', 'dark_rock': '4k',
        'rock_face_03': '4k', 'lichen_rock': '4k', 'dry_riverbed_rock': '4k',
        'excavated_soil_wall': '2k', 'brown_mud_03': '2k', 'damp_sand': '2k', 'damp_beach_sand_02': '2k', 'muddy_tracks': '2k'}
HOME = os.environ.get('TAPER_SCANS', os.path.expanduser('~/.cache/taper-tools/scans'))


def get(url, path=None):
    q = urllib.request.Request(url, headers={'User-Agent': 'asset-fetch'})
    for k in range(4):
        try:
            b = urllib.request.urlopen(q, timeout=120).read()
            break
        except Exception as e:
            if k == 3:
                raise
    if path:
        open(path + '.part', 'wb').write(b); os.replace(path + '.part', path)
    return b


def fetch(name):
    raw = os.path.join(HOME, 'raw'); os.makedirs(raw, exist_ok=True)
    out = os.path.join(HOME, name + '.scan')
    if os.path.exists(out):
        return name, '有了'
    res = WANT.get(name, '4k')
    f = json.loads(get('https://api.polyhaven.com/files/' + name))
    info = json.loads(get('https://api.polyhaven.com/info/' + name))
    size = info['dimensions'][0] / 1000
    p = {}
    for key, tag, ext, r in (('Diffuse', 'diff', 'jpg', res), ('Displacement', 'disp', 'png', res), ('Rough', 'rough', 'jpg', res), ('nor_gl', 'nor', 'jpg', '2k')):
        p[tag] = os.path.join(raw, '%s_%s.%s' % (name, tag, ext))
        if not os.path.exists(p[tag]):
            get(f[key][r][ext]['url'], p[tag])
    H = np.asarray(Image.open(p['disp']))
    H = (H if H.ndim == 2 else H[..., 0]).astype(np.float32)
    H = H / (65535.0 if H.max() > 255 else 255.0)
    n = H.shape[0]
    L = np.asarray(Image.open(p['diff']).convert('RGB').resize((n, n), Image.LANCZOS), np.float32) / 255
    L = (np.where(L <= 0.04045, L / 12.92, ((L + 0.055) / 1.055) ** 2.4) @ np.float32([0.2126, 0.7152, 0.0722])).astype(np.float32)
    R = np.asarray(Image.open(p['rough']).convert('L').resize((n, n), Image.LANCZOS), np.float32) / 255
    # 高低图只有相对的数，真有多深从法线图里量：斜多少 = 高差 / 一个像素多宽
    N = np.asarray(Image.open(p['nor']).convert('RGB'), np.float32) / 127.5 - 1
    m = N.shape[0]
    h = np.asarray(Image.fromarray(H).resize((m, m), Image.BOX))
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2
    sx, sy = -N[..., 0] / np.maximum(N[..., 2], 0.2), -N[..., 1] / np.maximum(N[..., 2], 0.2)
    amp = float((gx * sx + gy * sy).sum() / (gx * gx + gy * gy).sum()) * size / m
    fit = float((gx * sx + gy * sy).sum() / np.sqrt((gx * gx + gy * gy).sum() * (sx * sx + sy * sy).sum()))
    H = H - H.mean()
    lo, hi = float(H.min()), float(H.max())
    with open(out + '.part', 'wb') as o:
        o.write(b'SCAN' + struct.pack('<i6f', n, size, amp * (hi - lo), float(L.mean()), float(R.mean()), -lo / (hi - lo), 0.0))
        o.write(((H - lo) / (hi - lo) * 65535 + 0.5).astype(np.uint16).tobytes())
        o.write((np.sqrt(np.clip(L, 0, 1)) * 255 + 0.5).astype(np.uint8).tobytes())
        o.write((np.clip(R, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    os.replace(out + '.part', out)
    return name, '%d 像素铺 %.2f 米，高低差 %.2f 米（跟法线图对得上 %.2f），亮 %.2f' % (n, size, amp * (hi - lo), fit, L.mean())


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        for name, say in ex.map(fetch, sys.argv[1:] or list(WANT)):
            print(name, say, flush=True)
