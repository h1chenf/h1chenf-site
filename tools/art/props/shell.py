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


def tuck(front, w, f, rounds=8, k=4):
    """粗壳是大块拼的，拐弯的地方会从细脸前头戳出来，近看是几片没有花纹的平灰。镜头看得见哪片，就把哪片往后推（只往后，不挪左右：挪了会从边上冒出个尖）；
    推了半米还看得见的不要。返回留下的三角"""
    if not len(f):
        return f
    dirs, n0, m0 = [], len(front['v']), len(front['f'])
    for yaw in np.radians(np.arange(-18, 19, 6)):
        for pitch in np.radians([-5, 3, 11]):
            dirs += [np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch), np.cos(yaw), 0.0, -np.sin(yaw)]
    ij = [(i, j) for i in range(k) for j in range(k - i)]
    bits = [[(i, j), (i + 1, j), (i, j + 1)] for i, j in ij] + [[(i + 1, j), (i + 1, j + 1), (i, j + 1)] for i, j in ij if i + j < k - 1]      # 一片切成十六小片再看：整片一起看，只要一个角靠前就全算露着
    B = np.array([[(1 - (i + j) / k, i / k, j / k) for i, j in t] for t in bits], np.float32)
    L = tool('thin')
    L.sight.argtypes = [C.c_int, F, C.c_int, I, C.c_int, F, C.c_float, C.c_float, C.c_float, C.c_float, F]
    for r in range(rounds + 1):
        small = np.einsum('tcb,fbx->ftcx', B, w['v'][f]).reshape(-1, 3)
        v = np.ascontiguousarray(np.concatenate([front['v'], small]), np.float32)
        g = np.ascontiguousarray(np.concatenate([front['f'], np.arange(len(small)).reshape(-1, 3) + n0]), np.int32)
        best = np.zeros(len(g), np.float32)
        L.sight(len(v), v, len(g), g, len(dirs) // 6, np.float32(dirs), 0.014, 2.0, 0.0, 0.2, best)
        out = (best[m0:] > 0).reshape(len(f), -1).any(1)
        if not out.any() or r == rounds:
            break
        w['v'][np.unique(f[out]), 2] -= 0.06
    return f[~out]


full = len(f)
f = tuck(pieces[0][1], w, f)


def darkest(front):
    """贴图上最黑的那一处：粗壳整片用它"""
    from PIL import Image
    im = np.asarray(Image.open(os.path.join(o.out, 'tex', o.set + '_alb.jpg')).convert('L').resize((256, 256), Image.BOX), np.float32)
    at = (np.clip(front['uv'], 0, 0.9999) * 256).astype(int)
    return front['uv'][[np.argmin(im[at[:, 1], at[:, 0]])]]


def lined(front, w, f, k=5):
    """前头缺一小块的地方，正对着的那几片粗壳翻个面再补一层：从洞里望进去是黑的里子，不是一粒亮三角。故意透天的口子后头没有壳，照样透。
    粗壳一片有半米，整片翻过来会从轮廓外头戳出一粒黑渣，所以切成小片，只留正对着洞的，露到外头的不要。返回里子的点和三角"""
    if not len(f):
        return np.zeros((0, 3), np.float32), f
    dirs = []
    for yaw in np.radians(np.arange(-24, 25, 4)):
        for pitch in np.radians([-5, -1, 3, 7, 11, 16]):
            dirs += [np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch), np.cos(yaw), 0.0, -np.sin(yaw)]
    ij = [(i, j) for i in range(k + 1) for j in range(k + 1 - i)]; at = {c: n for n, c in enumerate(ij)}
    B = np.array([(1 - (i + j) / k, i / k, j / k) for i, j in ij], np.float32)
    bits = np.array([[at[i, j], at[i + 1, j], at[i, j + 1]] for i, j in ij if i + j < k] + [[at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]] for i, j in ij if i + j < k - 1], np.int32)
    fine = np.einsum('cb,fbx->fcx', B, w['v'][f]).reshape(-1, 3)
    small = (np.arange(len(f))[:, None, None] * len(ij) + bits[None]).reshape(-1, 3)
    v = np.ascontiguousarray(np.concatenate([front['v'], fine]), np.float32)
    g = np.ascontiguousarray(np.concatenate([front['f'], small + len(front['v'])]), np.int32)
    hits, past, L = np.zeros(len(g), np.int32), np.zeros(len(g), np.int32), tool('thin')
    L.lining.argtypes = [C.c_int, F, C.c_int, I, C.c_int, C.c_int, F, C.c_float, I, I]
    L.lining(len(v), v, len(g), g, len(front['f']), len(dirs) // 6, np.float32(dirs), 0.014, hits, past)
    hits, past = hits[len(front['f']):], past[len(front['f']):]
    near = np.zeros(len(fine), bool); near[small[hits > 1]] = True
    keep = near[small].any(1) & (past <= hits // 4)                        # 洞边上多留一圈
    return fine, small[keep]


w['uv'] = np.tile(darkest(pieces[0][1]), (len(w['v']), 1)).astype(np.float32)
w['t'] = np.tile(np.float32([1, 0, 0, 1]), (len(w['v']), 1))
fine, back = lined(pieces[0][1], w, f)
if len(back):
    u, k = np.unique(np.round(fine[back].reshape(-1, 3), 4), axis=0, return_inverse=True)
    f = np.concatenate([f, k.reshape(-1, 3)[:, ::-1] + len(w['v'])]).astype(np.int32)
    w = dict(v=np.concatenate([w['v'], u.astype(np.float32)]), n=np.concatenate([w['n'], np.tile(np.float32([0, 0, 1]), (len(u), 1))]), uv=np.concatenate([w['uv'], np.tile(w['uv'][:1], (len(u), 1))]), t=np.concatenate([w['t'], np.tile(np.float32([1, 0, 0, 1]), (len(u), 1))]))
pieces.append((o.set + '_shell', dict(w, f=f)))
zoom = read_sets()[o.set].get('zoom', 1.0)              # 雾里的远山照真大小做，出来缩一半：看样台和房间里的雾只有八十来米厚，摆太远就全化没了
if zoom != 1.0:
    pieces = [(k, dict(m, v=m['v'] * zoom)) for k, m in pieces]
write_glb(path, doc['materials'][0]['name'], pieces)
print('%s 后头封了 %d 个三角%s%s' % (o.set, len(f), '，露在前头推不进去的 %d 片扔了' % (full - len(f) + len(back)) if full > len(f) - len(back) else '', '，洞里补了 %d 片黑里子' % len(back) if len(back) else ''))
