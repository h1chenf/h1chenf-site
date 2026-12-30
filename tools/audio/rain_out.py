"""把 mix_rain.py 配好的三种雨存成成品：-23 LUFS，24 位，文件里写好循环点（Godot 导入时自己认得出要循环）"""
import sys, struct, os; sys.path.insert(0, '/tmp/sfx/src')
import numpy as np; from zc.base import *; from zc.rain import lufs
NAMES = {'甲': '甲_细密贴耳', '乙': '乙_大雨压顶', '丙': '丙_站在檐下'}; OUT = '/tmp/sfx/final/1_雨打青石/'
def loop_points(p, n):
    d = open(p, 'rb').read(); assert d[:4] == b'RIFF' and b'smpl' not in d[-80:]
    s = struct.pack('<9I', 0, 0, round(1e9 / FS), 60, 0, 0, 0, 1, 0) + struct.pack('<6I', 0, 0, 0, n - 1, 0, 0)
    d += b'smpl' + struct.pack('<I', len(s)) + s; open(p, 'wb').write(d[:4] + struct.pack('<I', len(d) - 8) + d[8:])
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for k, nm in NAMES.items():
        y = np.load(f'/tmp/sfx/out/rain48/{k}.npy'); p = f'{OUT}rain_{nm}.wav'; save(p, y); loop_points(p, len(y))
        z, _ = sf.read(p); print(nm, len(z) / FS, '秒', f'{lufs(z):.1f} LUFS', '和配好的差', f'{np.abs(z - y).max():.1e}')
