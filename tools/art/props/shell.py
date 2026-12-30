#!/usr/bin/env python3
"""大崖只做朝镜头的那一面，后头是空的，逆光会从后头漏进来，把每道缝都照亮。给它后头封一层几百面的粗壳，只挡光，镜头看不见。
shell.py zc_cliff_b [--faces 500]：写回同一个 .glb，多一块 …_shell"""
import argparse, os
os.environ['TAPER_FORM'] = '1'                       # 只要大形，不淋雨
from lib import *
a = argparse.ArgumentParser()
a.add_argument('set'); a.add_argument('--faces', type=int, default=500); a.add_argument('--out', default=os.path.join(OUT, 'kit')); a.add_argument('--step', type=float, default=0.10); a.add_argument('--least', type=float, default=0.02)
o = a.parse_args()
from make import read_sets
src = read_sets()[o.set]['pieces'][0]['src']
path = os.path.join(o.out, 'models', o.set + '.glb')
b = open(path, 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
doc, blob = json.loads(b[20:20 + n]), b[28 + n:]
TYPE = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def read(i):
    c = doc['accessors'][i]; w = doc['bufferViews'][c['bufferView']]
    x = np.frombuffer(blob, TYPE[c['componentType']], c['count'] * WIDE[c['type']], w['byteOffset'])
    return x.reshape(-1, WIDE[c['type']]) if c['type'] != 'SCALAR' else x


pieces = []
for m in doc['meshes']:
    if m['name'].endswith('_shell'):
        continue
    p = m['primitives'][0]; t = p['attributes']
    pieces.append((m['name'], dict(v=read(t['POSITION']), n=read(t['NORMAL']), t=read(t['TANGENT']), uv=read(t['TEXCOORD_0']), f=read(p['indices']).reshape(-1, 3).astype(np.int32))))
s = Shape(src, False)
v, f = s.mesh(o.faces * 2, o.step, least=o.least)
lo, hi = pieces[0][1]['v'].min(0) - 0.02, pieces[0][1]['v'].max(0) + 0.02
N = smooth_normals(v, f)
v = np.clip(v - N * 0.05, lo, hi).astype(np.float32)
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
w, f = used(dict(v=v, n=N.astype(np.float32)), f[fn @ np.array([0.0, 0.34, 0.94]) < 0.25])
f = f if len(f) else np.zeros((0, 3), np.int32)
w['uv'] = np.tile(pieces[0][1]['uv'][:1], (len(w['v']), 1)).astype(np.float32)
w['t'] = np.tile(np.float32([1, 0, 0, 1]), (len(w['v']), 1))
pieces.append((o.set + '_shell', dict(w, f=f)))
write_glb(path, doc['materials'][0]['name'], pieces)
print('%s 后头封了 %d 个三角' % (o.set, len(f)))
