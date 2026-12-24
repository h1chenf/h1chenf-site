"""第八步：几轮烘的合起来，去噪点（smooth.py 抹匀，再过一遍 OIDN），乘回底色，把每块的边往外抹开，存成 sRGB 的 png。

用法：python tex.py 场地名 输出目录 [第几张]          一张约一分半，要 6 GB 内存
"""
import ctypes
import glob
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

import lite
import smooth

FLOOR = .02                                     # 除底色时的保底，免得黑布上除出天大的数


def denoise(light):
    """OIDN 专管光照图的那个网络。它的 python 包没露出这个网络，所以直接调包里带的库。"""
    import oidn
    lib = ctypes.CDLL(glob.glob(os.path.dirname(oidn.__file__) + '/lib.linux.x64/libOpenImageDenoise.so*')[0])
    P, S, C = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    for name, args, ret in (('oidnNewDevice', [C], P), ('oidnCommitDevice', [P], None), ('oidnNewFilter', [P, S], P), ('oidnSetSharedFilterImage', [P, S, P, C] + [ctypes.c_size_t] * 5, None),
                            ('oidnSetFilter1i', [P, S, C], None), ('oidnCommitFilter', [P], None), ('oidnExecuteFilter', [P], None),
                            ('oidnGetDeviceError', [P, ctypes.POINTER(S)], C)):
        f = getattr(lib, name)
        f.argtypes, f.restype = args, ret
    h, w = light.shape[:2]
    out = np.zeros_like(light)
    d = lib.oidnNewDevice(0)
    lib.oidnCommitDevice(d)
    f = lib.oidnNewFilter(d, b'RTLightmap')
    for n, x in ((b'color', light), (b'output', out)):
        lib.oidnSetSharedFilterImage(f, n, x.ctypes.data, 3, w, h, 0, 0, 0)
    lib.oidnSetFilter1i(f, b'maxMemoryMB', 2000)
    lib.oidnCommitFilter(f)
    lib.oidnExecuteFilter(f)
    why = ctypes.c_char_p()
    if lib.oidnGetDeviceError(d, ctypes.byref(why)):
        raise RuntimeError(why.value)
    return out.clip(0, None)


def sheet(a, i, blocks, texels):
    """第 i 张烘好、去过噪点的图，线性的。"""
    read = lambda name: np.nan_to_num(np.load(a.path(f'{name}_{i}.npy')).astype(np.float32))
    total, count = 0, 0
    for turn, n in enumerate(a.conf['samples']):
        if os.path.exists(a.path(f'光{turn}_{i}.npy')):
            x = read(f'光{turn}')
            m = (x[..., 3:] > .5) * float(n)
            total, count = total + x[..., :3] * m, count + m
    s = smooth.Sheet(a, blocks, texels, count[..., 0] > 0)
    full = (count[..., 0] > 0) & s.on
    s.stray |= s.on & ~full                                                 # 射线没打到东西的格子（窝在缝里的），也到模型表面上找邻居的颜色
    color = (total / np.maximum(count, 1)).astype(np.float32)
    albedo, normal, fine = read('底色')[..., :3].clip(0, 1), read('法线')[..., :3] * 2 - 1, read('细底色')
    paint = np.where(fine[..., 3:] > .2, fine[..., :3], albedo).clip(0, 1)
    j = distance_transform_edt(~(full | s.stray), return_distances=False, return_indices=True)       # 空处填上最近的颜色，缩小时边上不发黑
    out_to = lambda x: np.ascontiguousarray(x[j[0], j[1]])
    light = smooth.tidy(a, s, color / (albedo + FLOOR), normal, full, paint)
    clean = denoise(out_to(light))
    clean[s.stray] = light[s.stray]                                         # 一格宽的条，网络会把它和旁边的件混在一起
    del fine, total, count, light
    gain = np.float32([a.by_name('gain', name) if a.conf.get('gain') else 1 for name, *_ in blocks])
    out = clean * (paint + FLOOR) * gain[s.block][..., None]
    print('第', i, '张：用上', f'{full.mean():.0%}', '去噪前后平均', (color[full] @ smooth.LUM).mean().round(4), (out[full] @ smooth.LUM).mean().round(4), flush=True)
    return out_to(out)


def main():
    a, out = lite.arena(), sys.argv[2]
    only = {int(i) for i in sys.argv[3:]}
    for i, (blocks, texels) in enumerate(a.load('sheets.pkl')):
        if only and i not in only:
            continue
        x = sheet(a, i, blocks, texels)
        np.save(a.path(f'图{i}.npy'), x.astype(np.float16))
        grain = np.random.default_rng(i).random(x.shape[:2] + (1,), np.float32)             # 存成 8 位前撒一点点颗粒，暗处不出条带
        Image.fromarray(np.clip(lite.srgb(x) * 255 + grain, 0, 255).astype(np.uint8)[::-1]).save(f'{out}/图{i}.png')


if __name__ == '__main__':
    main()
