#!/usr/bin/env python3
"""影子撞没撞：跟资产库里已经有的比，免得一件东西做两遍（飞宇要的：暂时打算都不要重复）。

  alike.py                                  全库里最像的二十对
  alike.py zc_rock_moat_a zc_ruin_split_a   这几件各跟谁最像
  alike.py 涂黑.png --wide 2.4               拿一张涂黑的图去比，2.4 是它真有多宽（米）

大形刚出来还没烘，用 sil.py 看影子的时候，它顺手就比了。库里的影子存在 图/总图/影子.npz，补总图的时候 catalog.py 会重写。
分数是三样合的：叠在一起重几成，再减掉边对边差多远；翻面、挪一点、放大一点也算，因为房间里会翻着摆。大小差一倍以上的不比。
0.8 往上多半看着是一件，拿眼睛瞧一下：路、矮墙这种一长条的天生就像，不算撞。"""
import argparse, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt

LIB = '/mnt/project-files/art-tools/烛城资产库_12-30'
N = 96


def trim(m):
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def fit(m, flip=False, k=1.0, shift=0):
    """放进 96 见方的格子：最长的边 86，脚踩在同一条线上"""
    q = Image.fromarray((np.asarray(m) * 255).astype(np.uint8)); s = 86 * k / max(q.size)
    q = q.resize((max(1, round(q.width * s)), max(1, round(q.height * s))), Image.LANCZOS); c = Image.new('L', (N, N), 0); c.paste(q, ((N - q.width) // 2, N - 3 - q.height))
    a = np.asarray(c) > 110; a = a[:, ::-1] if flip else a
    return np.roll(a, shift, 1)


def edge(a):
    return a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))


def save(path, rows):
    """rows = [(名字, 叫什么, '01·3', 宽, 高, 影子)…]"""
    np.savez_compressed(path, name=np.array([r[0] for r in rows]), title=np.array([r[1] for r in rows]), at=np.array([r[2] for r in rows]), size=np.array([max(r[3], r[4]) for r in rows], np.float32), shape=np.packbits(np.stack([fit(trim(r[5])) for r in rows]).reshape(len(rows), -1), axis=1))


class Shelf:
    def __init__(self, lib=None):
        z = np.load((lib or os.environ.get('LIB') or LIB) + '/图/总图/影子.npz'); self.name, self.title, self.at, self.size = z['name'], z['title'], z['at'], z['size']
        self.flat = np.unpackbits(z['shape'], axis=1)[:, :N * N].astype(np.float32); self.all = self.flat.sum(1)

    def near(self, m, size, skip=(), top=3):
        """m 是一张影子（真是东西），size 是它最长那边多少米。回 [(分, 重几成, 边差, 第几件, 翻没翻)…]"""
        m = trim(m); var = [fit(m, f, k, s) for f in (0, 1) for k in (0.92, 1.0, 1.08) for s in (-6, -3, 0, 3, 6)]; V = np.stack(var).reshape(len(var), -1).astype(np.float32)
        both = V @ self.flat.T; iou = both / (V.sum(1)[:, None] + self.all[None] - both); r = size / self.size
        best = iou.max(0) * ((r > 0.5) & (r < 2.0)) * np.array([n not in skip for n in self.name]); out = []
        for i in np.argsort(-best)[:max(12, top * 3)]:
            if best[i] <= 0: break
            k = int(iou[:, i].argmax()); a, b = edge(self.flat[i].reshape(N, N) > 0.5), edge(var[k]); far = 0.5 * (edt(~a)[b].mean() + edt(~b)[a].mean()); out.append((float(best[i] - 0.055 * far), float(best[i]), float(far), int(i), k >= 15))
        return sorted(out, reverse=True)[:top]

    def say(self, rows):
        return '；'.join('%s %s %s %.2f%s' % (self.at[i], self.title[i], self.name[i], s, '（翻着看）' if f else '') for s, _, _, i, f in rows) or '没有大小差不多的'


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('want', nargs='*'); a.add_argument('--wide', type=float, default=2.0); a.add_argument('--lib'); a.add_argument('--top', type=int, default=3); o = a.parse_args(); S = Shelf(o.lib); shape = lambda i: S.flat[i].reshape(N, N) > 0.5
    for w in o.want:
        if os.path.exists(w): m = trim(np.asarray(Image.open(w).convert('L')) < 90); print(w, '最像：', S.say(S.near(m, o.wide * max(1.0, m.shape[0] / m.shape[1]), top=o.top)))
        else:
            hit = [i for i, n in enumerate(S.name) if n.startswith(w)]
            if not hit: print(w, '总图里没有，先补一格')
            for i in hit: print(S.at[i], S.title[i], S.name[i], '最像：', S.say(S.near(shape(i), S.size[i], skip=(S.name[i],), top=o.top)))
    if not o.want:
        seen = {}
        for i in range(len(S.name)):
            for s, _, _, j, f in S.near(shape(i), S.size[i], skip=(S.name[i],), top=4): seen[min(i, j), max(i, j)] = max(seen.get((min(i, j), max(i, j)), (0, 0)), (s, f))
        for (i, j), (s, f) in sorted(seen.items(), key=lambda t: -t[1][0])[:20]: print('%.2f　%s %s | %s %s%s' % (s, S.at[i], S.title[i], S.at[j], S.title[j], '（翻着看）' if f else ''))
