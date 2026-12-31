#!/usr/bin/env python3
"""给一件挑石纹：这件的正脸贴到拍平的真崖上，有几成贴到了没拍到的空白、几成是照镜子折回来的重影；--find 自己找一段两样都最少的。
window.py 扫描 mid --box=左,右,底,顶 --front x,y --turn 度 --zoom 倍 [--half 米] [--slope 每米抬多少] [--out 图.jpg]
window.py 扫描 mid --box=左,右,底,顶 --find [--zooms 1.2,1.5] [--turns -15,0,15] [--seen 底边露到哪个高度]
图里：黑是空白，发红是重影（发青是折了两回），灰的是照得好好的。左、右、底、顶是这件的米数；折回来的规矩跟 crag.hpp 一样"""
import argparse, os, struct
import numpy as np
from PIL import Image
OUT = os.environ.get('TAPER_SCANS', os.path.expanduser('~/.cache/taper-tools/scans'))


def read(name, k=8):
    f = open(os.path.join(OUT, name + '.relief'), 'rb'); assert f.read(4) == b'RELF'; w, h = struct.unpack('<2i', f.read(8)); q = struct.unpack('<8f', f.read(32)); n = w * h
    H = np.frombuffer(f.read(2 * n), np.uint16).reshape(h, w)[::k, ::k].astype(np.float32) * (q[2] - q[1]) / 65535 + q[1]; f.seek(2 * n, 1); d = np.frombuffer(f.read(n), np.uint8).reshape(h, w)[::k, ::k]
    return H, d, q[0] * k, w * q[0], h * q[0]


def main():
    a = argparse.ArgumentParser(); a.add_argument('scan'); a.add_argument('mid', type=float); a.add_argument('--box', required=True); a.add_argument('--front'); a.add_argument('--turn', type=float, default=0); a.add_argument('--zoom', type=float, default=1); a.add_argument('--half', type=float, default=99)
    a.add_argument('--slope', type=float, default=0.5); a.add_argument('--find', action='store_true'); a.add_argument('--zooms', default='1.0,1.2,1.4,1.6'); a.add_argument('--turns', default='-20,-10,0,10,20'); a.add_argument('--seen', type=float); a.add_argument('--out'); a = a.parse_args()
    H, d, s, W, T = read(a.scan); x0, x1, y0, y1 = [float(v) for v in a.box.split(',')]; g = 0.08 if not a.find else 0.2
    X, Y = np.meshgrid(np.arange(x0, x1, g), np.arange(y1, y0, -g)); on = Y < a.slope * (X - x0) + (y1 - a.slope * (x1 - x0) if a.slope > 0 else y1); seen = np.where(Y > (a.seen if a.seen is not None else y0), 1.0, 0.25) * on

    def lay(fx, fy, turn, zoom, half=99):
        c, n = np.cos(np.radians(turn)), np.sin(np.radians(turn)); u, v = X / zoom, (Y - a.mid) / zoom; px, py = c * u - n * v + fx, n * u + c * v + fy
        lo, hi = max(fx - half, 0), min(fx + half, W); m = np.abs(np.floor((px - lo) / (hi - lo))) + np.abs(np.floor(py / T)); f = lambda x, n: n - np.abs(np.mod(x, 2 * n) - n)
        i, j = np.clip((f(px - lo, hi - lo) + lo) / s, 0, H.shape[1] - 1).astype(int), np.clip((T - f(py, T)) / s, 0, H.shape[0] - 1).astype(int); return i, j, m, d[j, i] == 0
    score = lambda m, bad: ((seen * bad).sum() / seen.sum(), (seen * (m > 0)).sum() / seen.sum())
    if a.find:
        o = []
        for z in map(float, a.zooms.split(',')):
            for t in map(float, a.turns.split(',')):
                for fx in np.arange(1, W - 1, 0.6):
                    for fy in np.arange(0.5, T, 0.6):
                        i, j, m, bad = lay(fx, fy, t, z, a.half); e = score(m, bad); o.append((e[0] * 1.5 + e[1], z, t, round(fx, 2), round(fy, 2), *e))
        o.sort(); kept = []
        for r in o:
            if all(abs(r[3] - k[3]) + abs(r[4] - k[4]) > 1.3 or abs(r[1] - k[1]) > 0.05 or abs(r[2] - k[2]) > 1 for k in kept):
                kept.append(r); print('放大 %.2f 转 %+.0f 度 front %.1f, %.1f　空白 %.0f%% 重影 %.0f%%' % (r[1], r[2], r[3], r[4], 100 * r[5], 100 * r[6]))
            if len(kept) >= 14:
                break
        return
    fx, fy = [float(v) for v in a.front.split(',')]; i, j, m, bad = lay(fx, fy, a.turn, a.zoom, a.half); e = score(m, bad); print('%s　空白 %.0f%% 重影 %.0f%%' % (a.scan, 100 * e[0], 100 * e[1]))
    if a.out:
        gy, gx = np.gradient(H, s); l = np.float32([-0.62, 0.55, 0.55]); l /= np.linalg.norm(l); sh = ((-gx * l[0] + gy * l[1] + l[2]) / np.sqrt(gx ** 2 + gy ** 2 + 1)).clip(0, 1); q = np.repeat(np.sqrt(sh * 0.8)[j, i][..., None], 3, 2)
        q[m == 1] *= [1, 0.72, 0.62]; q[m > 1] *= [0.6, 0.85, 1]; q[bad] = 0; q[~on] = 1; im = Image.fromarray((q * 255).astype(np.uint8)); im.resize((im.width * 4, im.height * 4), Image.BICUBIC).save(a.out, quality=90)


if __name__ == '__main__':
    main()
