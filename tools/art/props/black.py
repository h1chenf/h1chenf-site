#!/usr/bin/env python3
"""涂黑看外形，几件摆一排，左边站一个 1.75 米的人：black.py 出.png 件:左右位置[:转几度[:抬高多少米[:前后多少米]]] … [--view 一屏多高（米）] [--size 宽x高]
名字前头加 @ 是拿资产库里做好的模型来垫：@zc_ruin_heap:1.2
细处全没了还认得出是什么，外形才算过。"""
import argparse, ctypes as C, os
os.environ['TAPER_FORM'] = '1'
import numpy as np
from PIL import Image, ImageDraw
from lib import *
a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('what', nargs='+'); a.add_argument('--view', type=float, default=2.4); a.add_argument('--size', default='1600x620'); a.add_argument('--man', type=float); a.add_argument('--tilt', type=float, default=0.06); a.add_argument('--flat', action='store_true')        # --flat 每件都正对着镜头看，不管摆在左边右边
o = a.parse_args(); w, h = map(int, o.size.split('x')); sky = np.zeros((h, w), np.float32)
def ready(name):                                         # 资产库里的模型：只读点和三角
    import json, struct
    lib = os.environ.get('LIB', '/mnt/project-files/art-tools/烛城资产库_12-30') + '/模型/'; raw = open(lib + name + '.glb', 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n]); B = raw[28 + n:]; out = []
    def get(i):
        A = J['accessors'][i]; V = J['bufferViews'][A['bufferView']]; t = {5123: '<u2', 5125: '<u4', 5126: '<f4', 5121: 'u1'}[A['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[A['type']]; at = V.get('byteOffset', 0) + A.get('byteOffset', 0); w = np.dtype(t).itemsize * k; step = V.get('byteStride', w)
        return np.frombuffer(B[at:at + step * (A['count'] - 1) + w], np.uint8)[np.arange(A['count'])[:, None] * step + np.arange(w)].copy().view(t).reshape(-1, k)
    def walk(i, M):
        N = J['nodes'][i]; L = np.eye(4)
        if 'matrix' in N: L = np.array(N['matrix'], float).reshape(4, 4).T
        else:
            if 'rotation' in N: a, b, c, w = N['rotation']; L[:3, :3] = [[1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w)], [2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w)], [2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b)]]
            if 'scale' in N: L[:3, :3] = L[:3, :3] * np.array(N['scale'])
            if 'translation' in N: L[:3, 3] = N['translation']
        M = M @ L
        if 'mesh' in N:
            for p in J['meshes'][N['mesh']]['primitives']: v = get(p['attributes']['POSITION']).astype(float) @ M[:3, :3].T + M[:3, 3]; out.append(v[get(p['indices'])[:, 0].reshape(-1, 3)])
        for c in N.get('children', []): walk(c, M)
    for i in J['scenes'][J.get('scene', 0)]['nodes']: walk(i, np.eye(4))
    return np.concatenate(out)
def cover(name, x, r, y, z):                             # 照 look() 同一只镜头，三角一个个涂
    P = ready(name).reshape(-1, 3); c, s = np.cos(np.radians(r)), np.sin(np.radians(r)); P = np.stack([c * P[:, 0] + s * P[:, 2] + x, P[:, 1] + y, -s * P[:, 0] + c * P[:, 2] + z], 1); D = o.view * 0.5 / 0.17632698
    fw = np.array([0, -np.sin(o.tilt), -np.cos(o.tilt)]); up = np.array([0, np.cos(o.tilt), -np.sin(o.tilt)]); e = P - (np.array([0, o.view * 0.42, 0]) - fw * D); q = e @ fw; S = 2
    X = (w / 2 + e[:, 0] / q * D / o.view * h) * S; Y = (h / 2 - e @ up / q * D / o.view * h) * S; im = Image.new('L', (w * S, h * S)); d = ImageDraw.Draw(im)
    for a in np.stack([X, Y], 1).reshape(-1, 6): d.polygon(a.tolist(), fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255
for t in o.what:
    if t[0] == '@':
        n, x, r, y, z = (t[1:] + ':0:0:0:0').split(':')[:5]; sky = np.maximum(sky, cover(n, float(x), float(r), float(y), float(z))); continue
    n, x, r, y = (t + ':0:0').split(':')[:4]; s = Shape(n); f = s.L.black; f.argtypes = [C.c_int] * 2 + [C.c_float] * 6 + [np.ctypeslib.ndpointer(np.float32)]
    b = np.zeros((h, w), np.float32); f(w, h, -float(x) if float(r) == 0 and not o.flat else 0.0, o.view * 0.42 - float(y), 0.0, o.view, np.radians(float(r)), o.tilt, b)
    if float(r) or o.flat:
        b = np.roll(b, int(float(x) / o.view * h), 1)
    sky = np.maximum(sky, b)
im = Image.fromarray(np.uint8(np.clip(np.array([176, 178, 180]) * (1 - sky[..., None]) + np.array([9, 9, 10]) * sky[..., None], 0, 255))); d = ImageDraw.Draw(im); gy = h * (0.5 + 0.42)
d.line([(0, gy), (w, gy)], fill=(120, 122, 124), width=1)
if o.man is not None:                                    # 一个站着的人，只为看大小
    k = h / o.view; cx = w / 2 + o.man * k; P = lambda x, y: (cx + x * k, gy - y * k)
    d.ellipse([*P(-0.095, 1.75), *P(0.095, 1.50)], fill=(60, 61, 62)); d.polygon([P(-0.21, 1.45), P(0.21, 1.45), P(0.17, 0.85), P(0.13, 0.0), P(0.02, 0.0), P(0.0, 0.75), P(-0.02, 0.0), P(-0.13, 0.0), P(-0.17, 0.85)], fill=(60, 61, 62))
im.save(o.out)
