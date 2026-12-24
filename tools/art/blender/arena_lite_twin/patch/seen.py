"""人看不看得清：有人的图减没人的图得出人在哪，量人身上多亮、身边一圈多亮（0 到 10）。seen.py 有人.png 没人.png"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation as D, label, find_objects
a, b = (np.asarray(Image.open(f).convert('RGB')).astype(np.float32) for f in sys.argv[1:3]); L = a @ [.2126, .7152, .0722] / 25.5
m = np.abs(a - b).max(2) > 24; m[int(m.shape[0] * .895):] = False; m &= np.abs(L - (b @ [.2126, .7152, .0722] / 25.5)) > .8                                                 # 倒影不算
l, n = label(D(m, iterations=3)); O = find_objects(l)
for i, o in enumerate(O):
    h, w = o[0].stop - o[0].start, o[1].stop - o[1].start
    if h < 120 or (l[o] == i + 1).sum() < 3000: continue
    q = (l == i + 1) & m; r = D(q, iterations=22) & ~D(q, iterations=4) & ~m; x = (o[1].start + o[1].stop) // 2; print(f'横 {x} 高 {h}：身上中位 {np.median(L[q]):.1f}（一成到九成 {np.percentile(L[q], 10):.1f} 到 {np.percentile(L[q], 90):.1f}），身边 {np.median(L[r]):.1f}（{np.percentile(L[r], 10):.1f} 到 {np.percentile(L[r], 90):.1f}）')
