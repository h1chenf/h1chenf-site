"""脆不脆的尺子。尖：DIN 45692 的尖锐度（acum，越大越亮）；清：铃声里尖峰比底噪高多少（分贝，越大越干净）；
闷：500 赫兹以下占多少；亮带：2 到 9 千赫占多少；余：2 到 9 千赫那一段掉 10/20/30 分贝各用多少毫秒。用法 crisp.py 文件..."""
import sys, os, warnings; sys.path.insert(0, '/tmp/sfx/src'); warnings.filterwarnings('ignore')
import numpy as np
from scipy.signal import butter, sosfiltfilt
from scipy.ndimage import median_filter
from meter import load, FS
from mosqito.sq_metrics import loudness_zwtv, sharpness_din_from_loudness
def on(x):
    e = np.convolve(x * x, np.ones(48) / 48, 'same'); return int(np.argmax(e > e.max() * .02))
def crisp(x, spl=80.):
    if x.ndim > 1: x = x.mean(1)
    i = on(x); x = x[max(0, i - 48):]; r = np.sqrt(np.convolve(x * x, np.ones(2400) / 2400, 'same').max()); x = x / r; y = np.r_[np.zeros(2400), x[:int(FS * .8)], np.zeros(4800)] * 2e-5 * 10 ** (spl / 20)
    N, Ns, bark, t = loudness_zwtv(y, FS, 'free'); S = sharpness_din_from_loudness(N, Ns, 'din'); q = N > N.max() * .25; o = {}
    o['son'] = float(N.max()); o['sharp'] = float((S * N)[q].sum() / N[q].sum()); late = (t > .05 + .05) & (t < .05 + .15); o['late'] = float((S * N)[late].sum() / (N[late].sum() + 1e-9))
    a = x[:int(.15 * FS)]; X = np.abs(np.fft.rfft(a, FS)) ** 2; f = np.arange(len(X)); T = X[30:].sum(); o['mud'] = X[30:500].sum() / T; o['mid'] = X[500:2000].sum() / T; o['bright'] = X[2000:9000].sum() / T; o['air'] = X[9000:].sum() / T
    b = x[int(.02 * FS):int(.105 * FS)]; b = np.pad(b, (0, max(0, 4080 - len(b)))); B = 10 * np.log10(np.abs(np.fft.rfft(b * np.hanning(len(b)), 16384)) ** 2 + 1e-15); fr = np.fft.rfftfreq(16384, 1 / FS); k = (fr > 900) & (fr < 11000); m = median_filter(B, 175); d = (B - m)[k]; pk = (d[1:-1] > d[:-2]) & (d[1:-1] > d[2:]) & (d[1:-1] > 9); o['clear'] = float(np.sort(d[1:-1][pk])[-12:].mean()) if pk.any() else 0.; o['peaks'] = int(pk.sum())
    h = sosfiltfilt(butter(4, [2000, 9000], 'bp', fs=FS, output='sos'), x); e = np.sqrt(np.convolve(h * h, np.hanning(289) / np.hanning(289).sum(), 'same')); db = 20 * np.log10(e / e.max() + 1e-9); p = int(np.argmax(e)); o['t'] = [round((np.nonzero(db > v)[0][-1] - p) / 48) for v in (-10, -20, -30)]
    o['crest'] = 20 * np.log10(np.abs(x).max()); return o
def row(n, o): return f"{n[:26]:26s} 尖{o['sharp']:4.2f} 尾巴尖{o['late']:4.2f} 清{o['clear']:5.1f}({o['peaks']:2d}) 闷{o['mud'] * 100:3.0f} 中{o['mid'] * 100:3.0f} 亮{o['bright'] * 100:3.0f} 气{o['air'] * 100:3.0f} 余{o['t'][0]:4d}{o['t'][1]:4d}{o['t'][2]:4d}ms 尖峰{o['crest']:4.0f} 响{o['son']:3.0f}"
if __name__ == '__main__':
    for p in sys.argv[1:]: print(row(os.path.basename(p), crisp(load(p, mono=True)[:FS * 3])), flush=True)
