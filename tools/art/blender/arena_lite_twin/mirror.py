"""第九步半：大理石地面照出旁边那面墙的样子。镜头一路在走，倒影没法烘死，得现算；又不能真把墙再画一遍。

办法是把墙摊平成一长条：沿墙脚走多远是横，多高是竖，从墙外头平着看过去是什么颜色就存什么颜色（从烘好的贴图上取，几秒钟）。
地面的着色器 stage/shine.gdshader 顺着反光的方向找到打在墙脚线哪一处、多高，再从这一条上取色，越远抹得越开。

配置里的 mirror：parts 哪些件照得出倒影；line 墙脚线（平面上一串点，顺着走墙在左手边），tall 取多高，away 从线外多远看过去，reach 过了线再往里看多深；
gloss 倒影多亮，rough 每远一米抹开多少，deep 底色暗处再压多少（这三样只给着色器用，改了不用重跑，重新打包就行）。没写 mirror 就什么也不做。

用法：python mirror.py 场地名 输出目录          要在 tex.py 后面跑，写出 映.png
"""
import sys

import numpy as np
from PIL import Image

import lite

W, H, FINE = 2048, 512, 2                       # 多大一张；每格横竖各取几次


def line(a):
    """墙脚线：(点, 走到每个点占全长几成)。"""
    P = np.array(a.conf['mirror']['line'], float)
    q = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1).cumsum()]
    return P, q / q[-1]


def main():
    a, out = lite.arena(), sys.argv[2]
    m = a.conf.get('mirror')
    if not m:
        return
    V, T, U, S, C, o = [], [], [], [], [], 0
    for i, (sheet, _) in enumerate(a.load('sheets.pkl')):
        for _, v, t, uv in sheet:
            V.append(v), T.append(t + o), U.append(uv), S.append(np.full(len(t), i)), C.append(np.zeros((len(v), 3)))
            o += len(v)
    for v, t, c in (a.load('条色.pkl') if a.conf.get('by_vertex') else {}).values():
        V.append(v), T.append(t + o), U.append(np.zeros((len(v), 2))), S.append(np.full(len(t), -1)), C.append(c)
        o += len(v)
    scene = lite.rays(list(zip([np.concatenate(V)], [np.concatenate(T)])))
    V, T, U, S, C = (np.concatenate(x) for x in (V, T, U, S, C))
    P, q = line(a)
    w, h = W * FINE, H * FINE
    u, z = (np.arange(w) + .5) / w, (1 - (np.arange(h) + .5) / h) * m['tall']
    foot = np.stack([np.interp(u, q, P[:, k]) for k in (0, 1)], 1)
    k = np.exp(-np.linspace(-2, 2, 2 * (w // 60) + 1) ** 2)                  # 朝向抹匀，折线拐角不裂开
    d = np.gradient(foot, axis=0)
    d = np.stack([np.convolve(np.pad(d[:, j], len(k) // 2, mode='edge'), k / k.sum(), 'valid') for j in (0, 1)], 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    face = np.stack([d[:, 1], -d[:, 0]], 1)                                 # 墙朝外的方向：顺着线走，在右手边
    eye = np.c_[np.tile(foot + face * m['away'], (h, 1)), np.repeat(z, w)].astype(np.float32)
    way = np.c_[np.tile(-face, (h, 1)), np.zeros(w * h)].astype(np.float32)
    x = np.zeros((w * h, 4), np.float32)
    r = scene.run(eye, way, output=1)
    g = np.flatnonzero((r['primID'] >= 0) & (r['tfar'] < m['away'] + m.get('reach', 2.5)))
    f, b1, b2 = r['primID'][g], r['u'][g], r['v'][g]
    b = np.stack([1 - b1 - b2, b1, b2], 1)
    uv, c = np.einsum('nk,nkj->nj', b, U[T[f]]), np.einsum('nk,nkj->nj', b, C[T[f]])
    for i in range(a.conf['atlases']):
        im, n = np.asarray(Image.open(f'{out}/图{i}.png').convert('RGB')), S[f] == i
        size = im.shape[0]
        px = np.clip((uv[n] * size).astype(int), 0, size - 1)
        c[n] = im[size - 1 - px[:, 1], px[:, 0]] / 255
    x[g, :3], x[g, 3] = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1
    x = x.reshape(H, FINE, W, FINE, 4).mean((1, 3))
    rgb = x[..., :3] / np.maximum(x[..., 3:], 1e-6)
    some = x[..., 3] > .02                                                  # 洞里没颜色的地方填个中间色，缩小的时候边上不发黑
    rgb = np.where(some[..., None], rgb, np.median(rgb[some], 0))
    Image.fromarray((np.concatenate([lite.srgb(rgb).clip(0, 1), x[..., 3:]], 2) * 255 + .5).astype(np.uint8)).save(f'{out}/映.png')
    print('墙摊平', round(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())), '米长', m['tall'], '米高，', f'{x[..., 3].mean():.0%} 有东西')


if __name__ == '__main__':
    main()
