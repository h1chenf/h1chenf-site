#!/usr/bin/env python3
"""把烘好的贴图缩一半：half.py zc_a zc_b … [--kit 文件夹]。两米以内的只给 1024，早先按 2048 烘的不用重烘。
颜色按光的多少平均，不是按数字平均；法线并掉的起伏算进糙度里。只缩 2048 的，缩过的再跑一遍不会接着缩。"""
import argparse
from lib import *

a = argparse.ArgumentParser(); a.add_argument('sets', nargs='+'); a.add_argument('--kit', default=os.path.join(OUT, 'kit')); a.add_argument('--big', type=int, default=2048)
o = a.parse_args()
for k in o.sets:
    p = lambda x: os.path.join(o.kit, 'tex', '%s_%s' % (k, x))
    rd = lambda x: np.asarray(Image.open(p(x)).convert('RGB'), np.float32) / 255
    alb, nor, arm = rd('alb.jpg'), rd('nor.png') * 2 - 1, rd('arm.jpg')
    if alb.shape[0] != o.big:
        print(k, alb.shape[:2], '没动'); continue
    lin = np.where(alb <= 0.04045, alb / 12.92, ((alb + 0.055) / 1.055) ** 2.4)
    nor = nor / np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-9)
    lin, nor, arm = [shrink(x, 2) for x in (lin, nor, arm)]
    long = np.linalg.norm(nor, axis=2, keepdims=True)
    was = float(arm[:, :, 1].mean()); arm[:, :, 1] = dull(arm[:, :, 1], long[:, :, 0])
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(u8(srgb(lin))).save(p('alb.jpg'), quality=95, subsampling=0)
    Image.fromarray(u8(nor / np.maximum(long, 1e-9) * 0.5 + 0.5)).save(p('nor.png'), compress_level=6)
    Image.fromarray(u8(arm)).save(p('arm.jpg'), quality=95, subsampling=0)
    print(k, alb.shape[0], '缩成', lin.shape[0], '　糙度平均加了 %.3f' % (float(arm[:, :, 1].mean()) - was))
