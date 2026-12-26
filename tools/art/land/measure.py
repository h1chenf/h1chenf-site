"""量三样（docs/08 里的三条）：眼睛能歇的地方占多少、亮到顶的占多少、全黑的主角身后比他自己亮几格（一共十格）。
和街那页第二张表是同一个量法：图缩到 1344 宽；“能歇”是周围 24 个像素里明暗起伏不到 0.35 格的地方；“亮到顶”是 8.8 格以上；
“身后”是主角上身三分之二外头一圈的亮度，减去他自己的亮度。主角在哪儿，从拆层存的 形.npz 里读。
用法：measure.py <村|台> <站位> [图 …]          不给图，就量 画/ 里的套色、淡彩和它们天黑的那两张
"""
import os, sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
Image.MAX_IMAGE_PIXELS = None
LUMA = np.array([.2126, .7152, .0722]) / 25.5; SIZE = (1344, 756)
WORK = os.path.expanduser(os.environ.get('LAND_WORK', '~/work/land'))


def figure(where, shot):
    """主角在画面上占的地方（缩到量的那个大小）：身后那一圈、身子本身。"""
    Z = np.load(f'{WORK}/{where}/{shot}/形.npz'); names = [str(n) for n in Z['名']]; m = Z['有'] & (Z['样'] == names.index('墨_人'))
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(SIZE, Image.BOX)) > 127; ys = np.nonzero(m.any(1))[0]; upper = m.copy(); upper[int(ys[0] + (ys[-1] - ys[0]) * 2 / 3):] = False
    return nd.binary_dilation(upper, iterations=18) & ~nd.binary_dilation(m, iterations=3), nd.binary_erosion(m, iterations=2)


def measure(f, ring=None, body=None):
    """ring、body 不给，就只量前两样（旧截图里主角不在同一个地方，没法量第三样）。"""
    v = np.asarray(Image.open(f).convert('RGB').resize(SIZE, Image.LANCZOS)) @ LUMA; flat = np.sqrt(np.maximum(nd.uniform_filter(v * v, 24) - nd.uniform_filter(v, 24) ** 2, 0))
    q = dict(安静=100 * (flat < .35).mean(), 极亮=100 * (v > 8.8).mean(), 整张=float(v.mean()))
    if ring is not None: q |= dict(身后=float(v[ring].mean()), 身后最暗=float(np.percentile(v[ring], 10)))
    if body is not None: q |= dict(人=float(v[body].mean()))
    return q


if __name__ == '__main__':
    where, shot = sys.argv[1:3]; R = figure(where, shot); fs = sys.argv[3:] or [f'{WORK}/{where}/{shot}/画/{n}.png' for n in ('套色', '套色_夜', '淡彩', '淡彩_夜')]
    for f in fs:
        q = measure(f, *R); print(f"{f.split('/')[-1]:14s} 能歇 {q['安静']:3.0f}%  亮到顶 {q['极亮']:5.2f}%  身后 {q['身后']:4.1f}（最暗一成 {q['身后最暗']:4.1f}）  人 {q['人']:4.1f}  差 {q['身后'] - q['人']:4.1f}  整张 {q['整张']:4.1f}")
