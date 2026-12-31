#!/usr/bin/env python3
"""涂黑看影子，一秒出图，不用开引擎。镜头照看样台：视角 20°、往下歪 0.055、脚在画面三成高。
用法：sil.py 出图.png 一屏几米 "x,脚下y" 模型.glb@x,y,z[@左右转几度] … [--foot=0.30] [--w=1600] [--man=x,y]
认不认得出、像不像别的东西，看这张就够；明暗、水、草还是要上看样台拍。"""
import json, math, struct, sys
import numpy as np
from PIL import Image, ImageDraw


def load(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); raw = b[28 + n:]

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.ndarray((a['count'], k), t, raw, at, (v.get('byteStride', 0) or k * np.dtype(t).itemsize, np.dtype(t).itemsize)).copy()
    for m in g['meshes']:
        for p in m['primitives']:
            yield acc(p['attributes']['POSITION']).astype(np.float64), acc(p['indices']).reshape(-1, 3).astype(int)


def main():
    opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); arg = [a for a in sys.argv[1:] if not a.startswith('--')]
    out, view, (ax, ay), items = arg[0], float(arg[1]), map(float, arg[2].split(',')), arg[3:]
    W = int(opt.get('w', 1600)); H = W * 9 // 16; S = 2; foot = float(opt.get('foot', 0.30)); tilt = float(opt.get('tilt', 0.055)); half = math.tan(math.radians(10))
    # view 是一屏竖着几米（看样台那样算）
    dist = view * 0.5 / half; cy = ay + view * (0.5 - foot)
    eye = np.array([ax, cy + math.sin(tilt) * dist, math.cos(tilt) * dist]); fwd = np.array([0, -math.sin(tilt), -math.cos(tilt)]); up = np.array([0, math.cos(tilt), -math.sin(tilt)])
    im = Image.new('L', (W * S, H * S), 176); d = ImageDraw.Draw(im)

    def flat(P):
        q = P - eye; z = q @ fwd; k = H * S * 0.5 / half / z
        return np.stack([W * S * 0.5 + q[:, 0] * k, H * S * 0.5 - (q @ up) * k], 1)
    for it in items:
        part = it.split('@'); at = [float(v) for v in part[1].split(',')] if len(part) > 1 else [0, 0, 0]; a = math.radians(float(part[2])) if len(part) > 2 else 0
        for P, J in load(part[0]):
            c, s = math.cos(a), math.sin(a); P = np.stack([P[:, 0] * c + P[:, 2] * s, P[:, 1], -P[:, 0] * s + P[:, 2] * c], 1) + at; F = flat(P)
            for t in F[J]: d.polygon([tuple(v) for v in t], fill=14)
    if 'man' in opt:                                                                       # 一个人高的影子当尺子，1.75 米
        mx, my = map(float, opt['man'].split(',')); a, b = flat(np.array([[mx - 0.17, my, 0], [mx + 0.17, my + 1.75, 0]])); d.rounded_rectangle([a[0], b[1], b[0], a[1]], 12, fill=14)
    im.resize((W, H), Image.LANCZOS).save(out)


main()
