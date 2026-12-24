"""裁缝的戏台当背景：按米取一块，镜头照游戏里的（离台 16 米、高 1.055 米）。"""
import json, os, numpy as np, where
from functools import lru_cache
from PIL import Image, ImageFilter
D = where.DATA + 'stage/'; S = json.load(open(D + 'stage.json')); PPM, X0, GY, CZ, DIST = 1344 / 18.8, 756., 704.8, 1.055, 16.
@lru_cache(None)
def full(which):
    """整幅 3024×1728；which = 'back' 人后头那些，'front' 人前头那些（台口、裁衣台），'k' 场灯灭了只剩油灯的。"""
    im = Image.new('RGBA', (3024, 1728), (0, 0, 0, 0))
    for n in dict(back=['back', 'set', 'whiteL', 'whiteR', 'box', 'near'], front=['lip', 'table'], bare=['back', 'set', 'near'], k=['k_floor', 'k_near'], kfront=['k_lip', 'k_table'])[which]:
        b = S[n]['box']; a = Image.open(D + n + '.png').convert('RGBA'); w, h = round((b[2] - b[0]) * 2), round((b[3] - b[1]) * 2)
        if a.size != (w, h): a = a.resize((w, h), Image.LANCZOS)
        im.alpha_composite(a, (round(b[0] * 2), round(b[1] * 2)))
    return im
def crop(which, cx, wm, W, H, gy):
    """cx = 画面正中是台上第几米，wm = 画面多宽（米），gy = 地面在画面第几行。"""
    k = wm / W * PPM * 2; x = (X0 + (cx - wm / 2) * PPM) * 2; y = GY * 2 - gy * k
    return full(which).transform((W, H), Image.AFFINE, (k, 0, x, 0, k, y), Image.BICUBIC)
def cam(cx, wm, W, H, gy):
    """给 stage.camera 用的：位置、看向、焦距、平移。"""
    ppm = W / wm; hor = gy - CZ * ppm; return dict(at=(cx, -DIST, CZ), to=(cx, 0, CZ), lens=36 * DIST / wm, shift=(0, (hor - H / 2) / W))
