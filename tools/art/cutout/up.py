"""把用户的小图放大到两倍，拆图前先做这一步：1344 宽的图铺到 1080p 会糊。细节借 Real-ESRGAN 的，明暗、颜色全听原图的，再和普通放大掺着用，不然布会像塑料。
用法：up.py 图.png 出.png [借几成，默认 0.65]          四核、不用显卡，1344×768 两分钟
要先装：pip install ncnn；再从 PyPI 下 realesrgan-ncnn-py 这个包，不用装，解开就行，里头的 models 文件夹写进 ESRGAN"""
import os, sys, time
import cv2, ncnn, numpy as np
MODELS = os.environ.get('ESRGAN', os.path.expanduser('~/work/realesrgan_ncnn_py/models'))


def four(a, tile=224, pad=12):
    """放大四倍，一块块算。a：RGB，0..255。"""
    net = ncnn.Net(); o = net.opt; o.use_vulkan_compute = False; o.num_threads = 4
    for k in ('fp16_packed', 'fp16_storage', 'fp16_arithmetic', 'bf16_storage', 'int8_inference'): setattr(o, 'use_' + k, False)          # 省精度的开关一开，没有显卡的机器上出来全是花的
    net.load_param(f'{MODELS}/realesrgan-x4plus.param'); net.load_model(f'{MODELS}/realesrgan-x4plus.bin'); H, W = a.shape[:2]; out = np.zeros((H * 4, W * 4, 3), np.float32); b = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode='reflect'); t = time.time(); n = 0
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            y1, x1 = min(y + tile, H), min(x + tile, W); c = np.ascontiguousarray((b[y:y1 + 2 * pad, x:x1 + 2 * pad].astype(np.float32) / 255).transpose(2, 0, 1)); ex = net.create_extractor(); ex.input('data', ncnn.Mat(c).clone()); r = np.array(ex.extract('output')[1]).transpose(1, 2, 0); out[y * 4:y1 * 4, x * 4:x1 * 4] = r[pad * 4:(pad + y1 - y) * 4, pad * 4:(pad + x1 - x) * 4]; n += 1
    print(n, '块', round(time.time() - t, 1), '秒'); return out.clip(0, 1) * 255


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    a = cv2.imread(sys.argv[1]); part = float(sys.argv[3]) if sys.argv[3:] else .65; size = (a.shape[1] * 2, a.shape[0] * 2); low = lambda q: cv2.GaussianBlur(q, (0, 0), 6); plain = cv2.resize(a, size, interpolation=cv2.INTER_CUBIC).astype(np.float32); up = cv2.resize(four(a[..., ::-1])[..., ::-1], size, interpolation=cv2.INTER_AREA); up += low(plain) - low(up); q = up * part + plain * (1 - part)
    print('缩回去和原图差', round(float(np.abs(cv2.resize(q, a.shape[1::-1], interpolation=cv2.INTER_AREA) - a).mean()), 2)); cv2.imwrite(sys.argv[2], (q + .5).clip(0, 255).astype(np.uint8))
