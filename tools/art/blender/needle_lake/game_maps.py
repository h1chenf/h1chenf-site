"""湖面在游戏里要用的几张图，从 WORK 里的水_*.png 改成显卡好读的样子。
用法：先 blender-py view.py 水雾，再 game_maps.py 输出目录          存 水_线、水_裂、水_斜、水_雾、水_薄雾.png，一分钟
水_斜：红绿是水面往右、往里歪多少，0.5 是平的，两头是 ±STEEP。水_雾：红是多厚，绿是深浅的一半。水_薄雾：view.cards 那五层，一层一条。"""
import sys
import numpy as np
from PIL import Image
import plan as p, water, kit as k
Image.MAX_IMAGE_PIXELS = None
STEEP, BUMP = .12, .075                          # 和 needle_lake.gdshader 的 STEEP、paint.lake 里 Bump 的 Distance 一样


def read(n): return np.asarray(Image.open(f'{p.WORK}/{n}.png'))
def half(a): return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
def slope():
    h = read('水_起伏').astype(np.float32)[::-1] / 65535 * BUMP; m = water.SIZE / len(h); y, x = np.gradient(h, m); s = np.stack([half(x), half(y)], -1); print('最陡', np.abs(s).max().round(3), '一般', s.std().round(4)); return np.clip(s / STEEP * .5 + .5, 0, 1)[::-1]
def puff(w=512, h=32):
    u, v = np.meshgrid(np.linspace(-1, 1, w), np.linspace(1, -1, h)); return np.vstack([np.clip((.75 + .5 * k.fbm(np.stack([u * 5 + 3 * i, v * 1.3, 0 * u + i], -1), 31 + i, 3)) / 1.5, 0, 1)[::-1] for i in range(5)])
def save(a, path): a = np.clip(a * 255 + .5, 0, 255).astype(np.uint8); a = np.dstack([a, np.zeros(a.shape[:2], np.uint8)]) if a.ndim == 3 and a.shape[2] == 2 else a; Image.fromarray(a).save(path); print(path, a.shape)


if __name__ == '__main__':
    out = sys.argv[1]; Image.open(f'{p.WORK}/水_线.png').convert('L').save(f'{out}/水_线.png'); c = Image.open(f'{p.WORK}/水_裂.png').convert('L'); c.resize((4096, 4 * round(4096 * c.height / c.width / 4)), Image.BOX).save(f'{out}/水_裂.png')
    save(slope(), f'{out}/水_斜.png'); save(np.asarray(Image.open(f'{p.WORK}/水_雾.png').convert('RGB'))[..., :2] / 255, f'{out}/水_雾.png'); save(puff(), f'{out}/水_薄雾.png')
