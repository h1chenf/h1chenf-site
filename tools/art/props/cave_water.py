#!/usr/bin/env python3
"""边石坝里兜着的三级水面：cave_water.py [出图文件夹]。照形状函数里埂子的线裁出来的平片，边藏在埂子肚子里。
写成 zc_rim_dam_water.glb，材质名 water，进游戏换成游戏里的水（没有贴图）。"""
import sys
from lib import *

s = Shape('rim_dam')
n = 72
x = np.linspace(-2.13, 2.13, n).astype(np.float32)
z, y = np.zeros(3 * n, np.float32), np.zeros(3, np.float32)
s.L.rims.argtypes = [C.c_int, F, F, F]
s.L.rims(n, x, z, y)
z = z.reshape(3, n)
out = []
for k in range(3):
    a = np.full(n, -1.22, np.float32) if k == 0 else z[k - 1] + 0.01
    v = np.concatenate([np.stack([x, np.full(n, y[k]), a], 1), np.stack([x, np.full(n, y[k]), z[k]], 1)]).astype(np.float32)
    i = np.arange(n - 1)
    f = np.concatenate([np.stack([i, i + n, i + 1], 1), np.stack([i + 1, i + n, i + n + 1], 1)]).astype(np.int32)
    nn = np.tile(np.float32([0, 1, 0]), (len(v), 1))
    out.append(('zc_rim_dam_water_%s' % 'abc'[k], dict(v=v, f=f, n=nn, uv=v[:, [0, 2]].copy(), t=np.tile(np.float32([1, 0, 0, 1]), (len(v), 1)))))
p = os.path.join(sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, 'kit'), 'models', 'zc_rim_dam_water.glb')
write_glb(p, 'water', out)
print(p, '　水面高', ' '.join('%.3f' % q for q in y))
