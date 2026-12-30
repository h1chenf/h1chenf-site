#!/usr/bin/env python3
"""灯照在它自己这件东西上的光，烘成一张图。先 make.py 出好模型和贴图，再跑：glow.py zc_lamp_jar [--size 1024] [--rays 32]
出 <kit>/tex/<套>_glow.png：一张灰图。亮 = 这一点从火苗那儿吃到多少光，让自己挡住的、别处弹回来的都算好了。存的是开过方的，满格是 PEAK。
点灯的时候由 stage/shade/lamp_glow.gdshader 盖上去，灯灭就没有，所以窜一下、暗一下都不用重烘。火苗在哪儿、多高，读的就是 stage/lamp_open.gd 里那张表，只有那一处。"""
import argparse, ctypes as C, os, re, time
import numpy as np
from PIL import Image
from lib import HERE, OUT, Shape, spread
from make import read_sets
PEAK = 36.0
P = C.POINTER(C.c_float)


def lamps():
    s = open(os.path.join(HERE, 'stage', 'lamp_open.gd'), encoding='utf-8').read(); got = {}
    for m in re.finditer(r'"model": "(\w+)", "wick": Vector3\(([^)]*)\), "flame": Vector2\(([^)]*)\), "soft": ([\d.]+)', s):
        got[m[1]] = [float(x) for x in m[2].split(',')], [float(x) for x in m[3].split(',')], float(m[4])
    return got


def model(path):
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); raw = b[28 + n:]; a = g['meshes'][0]['primitives'][0]
    def get(i):
        A = g['accessors'][i]; V = g['bufferViews'][A['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[A['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[A['type']]
        return np.frombuffer(raw, t, A['count'] * k, V.get('byteOffset', 0)).reshape(-1, k).copy()
    return [get(a['attributes'][k]) for k in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0')] + [get(a['indices']).reshape(-1, 3).astype(int)]


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('set'); a.add_argument('--size', type=int, default=1024); a.add_argument('--rays', type=int, default=32); a.add_argument('--ground', type=float, default=0.0)
    o = a.parse_args(); t0 = time.time(); kit = os.path.join(OUT, 'kit'); S = o.size
    wick, flame, soft = lamps()[o.set]; piece = read_sets()[o.set]['pieces'][0]; shape = Shape(piece['src']); L = shape.L
    v, n, t, uv, f = model(os.path.join(kit, 'models', o.set + '.glb')); v = v - np.float32(piece.get('shift', [0, 0, 0]))
    tri, ba = np.zeros(S * S, np.int32), np.zeros(S * S * 2, np.float32); L.raster(len(f), uv[f].reshape(-1).astype(np.float32).copy(), S, S, 1.5, tri, ba)
    at = np.flatnonzero(tri >= 0); b = ba.reshape(-1, 2)[at]; b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1); ft = f[tri[at]]
    mix = lambda x: np.einsum('ij,ijk->ik', b, x[ft].astype(np.float64)); unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
    p, g = mix(v), unit(mix(n)); T = unit(mix(t[:, :3])); B = unit(mix(np.cross(n, t[:, :3]) * t[:, 3:4]))
    nor = np.asarray(Image.open(os.path.join(kit, 'tex', o.set + '_nor.png')).convert('RGB').resize((S, S), Image.BOX), np.float64).reshape(-1, 3)[at] / 127.5 - 1.0; m = unit(T * nor[:, :1] + B * nor[:, 1:2] + g * nor[:, 2:])
    k = np.arange(8); r = 0.16 * flame[0]; fire = np.stack([wick[0] + r * np.cos(k * 2.4), wick[1] + flame[1] * (0.12 + 0.62 * (k + 0.5) / 8), wick[2] + r * np.sin(k * 2.4)], 1).astype(np.float32)      # 火苗里上下撒八个点，影子边上才是软的
    out = np.zeros(len(at) * 2, np.float32); c = lambda x: np.ascontiguousarray(x, np.float32).ctypes.data_as(P); q = [np.ascontiguousarray(x, np.float32) for x in (p, g, m, fire)]
    L.fire_light.argtypes = [C.c_int, P, P, P, P, C.c_int, C.c_float, C.c_int, C.c_float, C.c_float, C.c_float, P]; L.fire_light(len(at), c(q[0]), c(q[1]), c(q[2]), c(q[3]), 8, soft, o.rays, 0.30, 1.6, o.ground, out.ctypes.data_as(P))
    out = out.reshape(-1, 2); img, on = np.zeros((S * S, 1), np.float32), np.zeros(S * S, bool); img[at, 0] = out.sum(1); on[at] = True; img = spread(img.reshape(S, S, 1), on.reshape(S, S))[..., 0]
    dst = os.path.join(kit, 'tex', o.set + '_glow.png'); d = np.random.default_rng(1).random(img.shape) - 0.5; Image.fromarray(np.uint8(np.clip(np.sqrt(np.clip(img / PEAK, 0, 1)) * 255 + 0.5 + 0.5 * d, 0, 255))).save(dst)
    print('%s　%d 个像素　直接照到的最亮 %.1f、弹回来的最亮 %.2f　吃得到光的占 %.0f%%　%.0f 秒' % (o.set, len(at), out[:, 0].max(), out[:, 1].max(), 100 * (out.sum(1) > 0.02).mean(), time.time() - t0))
