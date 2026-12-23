"""天：脚底下一层翻着的云海，半空的积云，高处一大团被风卷着的卷云，天边几道淡淡的山。算法在 sky.c 里，这里管颜色和云有多满。
颜色照概念图量的：蓝天 (131,150,184)，云的亮面 240，背阴 190 左右发蓝，地平线 (221,226,233)。
用法：sky.py [宽] [看]      存 WORK/天.exr（360 度，给 Blender 当天空和环境光），半分钟；带“看”就再按主镜头切一张 jpg
      sky.py 图 天.png     把存好的天转成 Godot 的全景图（正前方在最左边一列）"""
import ctypes as C, math, os, subprocess, sys, time, numpy as np
import plan as p, kit as k
FILE, SMALL = f'{k.WORK}/天.exr', f'{k.WORK}/天_小.exr'                       # 镜头看见的、照亮东西用的
lin = lambda c: tuple(((v / 255 + .055) / 1.055) ** 2.4 for v in c)
ZENITH, MID, PALE = lin((92, 120, 170)), lin((150, 172, 206)), lin((226, 230, 236))
LIT, DIM, FLOOR, HILL = (1.42, 1.38, 1.33), (.38, .50, .76), lin((158, 184, 218)), lin((186, 202, 224))
HAZE, GAIN, SWIRL = 18.0, 1.0, (.80, .62, 5.2, 3.0)                                   # 雾里走多远；总亮；卷云绕着哪儿转（往右多少弧度、多高），花样换一副，几条臂转到哪
BODY, EDGE, SIDE = lin((186, 193, 211)), (1.12, 1.13, 1.16), -1.0                          # 卷云厚的地方、薄的边和丝、哪一边更亮
# 一层云：底、顶（千米）、有多满、一团多大、边咬掉多少、碎边多细、多浓、挪一挪、样子（0 海，1 积云）
LAYERS = [(-1.25, -.18, .19, 1.7, .44, 2.2, 26, .55, 0), (.50, 2.50, .47, 1.5, .44, 2.2, 24, .45, 1)]
_L = None


def lib():
    global _L
    if _L is None:
        src, so = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sky.c'), os.path.expanduser('~/.cache/taper_wind_sky.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _L = C.CDLL(so)
    return _L


def panorama(W=4096, lo=-60.0):
    """(H, W, 3)，线性。lo 度以下不算云，抹成云海底下的颜色。"""
    H = W // 2; r1 = int(H * (.5 - lo / 180)); o = np.zeros((r1, W, 3), np.float32); P = np.array([*ZENITH, *MID, *PALE, HAZE, *LIT, *DIM, *FLOOR, *HILL, GAIN, *SWIRL, *BODY, *EDGE, SIDE], np.float32); L = np.array(LAYERS, np.float32); q = lambda a: a.ctypes.data_as(C.c_void_p); lib().sky(q(o), W, H, 0, r1, q(P), q(L), len(L)); return np.concatenate([o, np.broadcast_to(o[-1:].mean(1, keepdims=True), (H - r1, W, 3))])


def smooth(W):
    """按两倍大小算，再四格并一格。云边上的碎絮比一格还细，直接算会变成一粒粒麻点。"""
    S = panorama(W * 2); return S.reshape(W // 2, 2, W, 2, 3).mean((1, 3))


def look(S, w=1344, cam=None):
    """从这张天里切出主镜头看到的那一块。"""
    from scipy.ndimage import map_coordinates
    h = round(w * p.H / p.W); u, v = np.meshgrid((np.arange(w) + .5) / w * p.W, (np.arange(h) + .5) / h * p.H); D = p.FWD + A_(1, 0, 0) * ((u - p.W / 2) / p.F)[..., None] + p.UP3 * ((p.H / 2 - v) / p.F)[..., None]; D /= np.linalg.norm(D, axis=-1, keepdims=True); az, el = np.arctan2(D[..., 0], D[..., 1]), np.arcsin(D[..., 2]); H, W = S.shape[:2]; return np.stack([map_coordinates(S[..., i], [(.5 - el / math.pi) * H - .5, (az / (2 * math.pi) + .5) * W - .5], order=1, mode='grid-wrap') for i in range(3)], -1)
def A_(*a): return np.array(a, float)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x > .0031308, 1.055 * x ** (1 / 2.4) - .055, 12.92 * x)


def save(S, path):
    """Blender 的 360 度图：正中间那一列朝 +X，往左转是 +Y。这里的列从 -Y 起往右转，挪四分之一圈再翻个面。"""
    import OpenEXR
    W = S.shape[1]; c = (np.arange(W) + .5) / W; az = math.pi / 2 - (.5 - c) * 2 * math.pi; i = np.floor(((az / (2 * math.pi) + .5) % 1) * W).astype(int) % W; a = np.ascontiguousarray(S[:, i].astype(np.float16)); OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': a}).write(path)


if __name__ == '__main__' and sys.argv[1:2] == ['图']:
    from PIL import Image
    S = np.roll(np.load(f'{k.WORK}/天.npy').astype(np.float32), -(np.load(f'{k.WORK}/天.npy', mmap_mode='r').shape[1] // 2), 1); Image.fromarray(np.clip(srgb(S) * 255 + np.random.default_rng(1).random(S.shape[:2] + (1,), np.float32), 0, 255).astype(np.uint8)).save(sys.argv[2])
elif __name__ == '__main__':
    t = time.time(); W = int(next((x for x in sys.argv[1:] if x.isdigit()), 4096)); S = smooth(W); np.save(f'{k.WORK}/天.npy', S.astype(np.float16)); save(S, FILE); f = W // 512; save(S.reshape(S.shape[0] // f, f, W // f, f, 3).mean((1, 3)), SMALL); print('天', W, round(time.time() - t, 1), 's')
    if '看' in sys.argv:
        from PIL import Image
        Image.fromarray((srgb(look(S)) * 255).astype(np.uint8)).save('/tmp/look/sky.jpg', quality=90); Image.fromarray((srgb(S[:int(S.shape[0] * .7)][::max(1, W // 2048), ::max(1, W // 2048)]) * 255).astype(np.uint8)).save('/tmp/look/sky_all.jpg', quality=85)
