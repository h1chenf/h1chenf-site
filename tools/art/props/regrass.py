#!/usr/bin/env python3
"""烘好的件上，把枯草重长一遍（straw.py 改了样子以后用，贴图不用重烘）：regrass.py zc_inner_still … [--out 文件夹]
草是最后接在模型尾巴上的：照老样子先算出来有几个点，切掉，在贴图上原来那块秸秆皮的地方长新的。"""
import ctypes as C
import os
import sys
import numpy as np
from core import read
from lib import Shape, write_glb, OUT
from make import read_sets
from straw import grow, wisp

names = [a for a in sys.argv[1:] if not a.startswith('--')]
root = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(OUT, 'kit')
names = [n for n in names if n != root]
S = read_sets()
for name in names:
    path = os.path.join(root, 'models', name + '.glb')
    mat, got = read(path)
    p, (part, m) = S[name]['pieces'][0], got[0]
    fn = Shape(p['src']).L.stubs
    fn.argtypes = [np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS'), C.c_int]
    fn.restype = C.c_int
    n = fn(np.zeros(8, np.float32), 0)
    rows = np.zeros(n * 8, np.float32)
    fn(rows, n)
    rows = rows.reshape(n, 8)
    straight = rows.copy()
    straight[:, 7] = np.abs(rows[:, 7])
    shift = np.float32(p.get('shift', [0, 0, 0]))
    for old in (grow(straight, (0, 0, 1, 1)), wisp(rows, (0, 0, 1, 1))):          # 尾巴上那些点对得上哪一种，就是哪一种
        k = len(m['v']) - len(old['v'])
        if k > 0 and np.abs(m['v'][k:] - old['v'] - shift).max() < 2e-3:
            break
    else:
        raise SystemExit(name + '：尾巴上的点对不上，草的表改过了，这件得重烘')
    a, b = m['uv'][k:].min(0), m['uv'][k:].max(0)
    lo, hi = old['uv'].min(0), old['uv'].max(0)                                  # 原来那块皮在贴图上哪儿：照着算回去
    size = (b - a) / (hi - lo)
    at = a - lo * size
    g = wisp(rows, (at[0], at[1], at[0] + size[0], at[1] + size[1]))
    keep = m['f'][(m['f'] < k).all(1)]
    new = {q: np.concatenate([m[q][:k], g[q] + shift if q == 'v' else g[q]]).astype(np.float32) for q in ('v', 'n', 't', 'uv')}
    write_glb(path, mat, [(part, dict(new, f=np.concatenate([keep, g['f'] + k]).astype(np.int32)))])
    print('%s　草重长了 %d 丛，%d 个三角换成 %d 个，一共 %d 个' % (name, n, len(m['f']) - len(keep), len(g['f']), len(keep) + len(g['f'])))
