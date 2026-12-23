"""第二套光（mood.py 换的灯，比如只剩蜡烛）不整张存，只存它是第一套的几倍：花纹、棱角第一套里都有了，剩下的是光的明暗，小一半的图就够。
着色器里拿第一套乘上去，两套之间想怎么过渡都行：一半亮一半暗，或者整间慢慢暗下去（godot/stage/twin_light.gdshaderinc）。

贴图上的存成 图0暗.png……，存的是 √(倍数 ÷ TOP)。颜色存在点上的（verts.py 的条、threads.py 的线）没有贴图，
条的倍数拆成“天光几份、烛光几份”两个数，线只有一个数，都写进 夜.pkl，pack.py 把它们放进用不着的贴图坐标里。

用法：python night.py 场地名 哪一种 输出目录          第一套、第二套都烘完、去完噪点以后跑，几秒钟
"""
import os
import pickle
import sys

import numpy as np
from PIL import Image

import lite

TOP = 8.0                                       # 最多存到几倍：烛火边上本来暗的地方要亮好几倍
LEAST = .003                                    # 两边都垫这么多（线性），免得黑处除出天大的数
SKY = .45                                       # 剩下的天光最多这么多份。再多就是贴着烛火、亮到顶削成了白的，算成烛光，不然会跟着天光染蓝
LUM = np.array([.2126, .7152, .0722])


def linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def times(night, day):
    return (night + LEAST) / (day + LEAST)


def sheet(a, there, i):
    """第 i 张：暗的是亮的几倍。亮的那张缩到暗的那么大再比。两边都按存成图以后的算：比 1 还亮的已经削平了。"""
    day, night = np.minimum(np.load(a.path(f'图{i}.npy')), 1), np.minimum(np.load(f'{there}/图{i}.npy'), 1).astype(np.float32)
    n = len(night)
    k = len(day) // n
    day = np.stack([day[j::k, l::k].astype(np.float32) for j in range(k) for l in range(k)]).mean(0)
    return times(night, day)


def two(R):
    """一堆倍数（每行红绿蓝）里最冷的和最暖的两种颜色，亮度归成 1：只有天光照着的，和贴着烛火的。"""
    h = R / np.maximum(R @ LUM, 1e-6)[:, None]
    w = h[:, 0] - h[:, 2]
    lo, hi = np.percentile(w, [3, 97])
    pick = lambda m: (lambda c: c / (c @ LUM))(np.median(h[m], 0))
    return pick(w <= lo), pick(w >= hi)


def split(R, cool, warm):
    """倍数拆成 (天光几份, 烛光几份)，外加天光里头多出来、挪给烛光的有几份。"""
    q = R @ np.linalg.pinv(np.stack([cool, warm], 1)).T
    over = np.maximum(q[..., :1] - SKY, 0)
    return q + over * np.array([-1, 1]), over


def main():
    a, name, out = lite.arena(), sys.argv[2], sys.argv[3]
    there = a.path(name)
    tint = np.array(a.conf['moods'][name].get('tint', [1, 1, 1]), float)    # 剩下的那点天光往冷里偏多少，烛光的暖才跳得出来
    tint /= tint @ LUM
    more = np.array(a.conf['moods'][name].get('more', [1, 1]), float)       # 暗的那套嫌黑嫌亮，在这儿把天光、烛光各乘几倍，不用重烘
    for i in range(a.conf['atlases']):
        r = sheet(a, there, i)
        some = r[::7, ::7].reshape(-1, 3)
        cool, warm = two(some[(some @ LUM > .03) & (some @ LUM < TOP)])
        q, over = split(r, cool, warm)
        r = r + over * (warm - cool) + q[..., :1] * (more[0] * tint - 1) * cool + q[..., 1:] * (more[1] - 1) * warm
        print('第', i, '张：是亮的几倍，十分位', np.percentile(r @ LUM, [1, 10, 50, 90, 99]).round(3), '天光的颜色', cool.round(3), '烛光的颜色', warm.round(3))
        grain = np.random.default_rng(i).random(r.shape[:2] + (1,), np.float32)
        Image.fromarray((np.sqrt(np.clip(r / TOP, 0, 1)) * 255 + grain).clip(0, 255).astype(np.uint8)[::-1]).save(f'{out}/图{i}暗.png')

    load = lambda f: pickle.load(open(f'{there}/{f}', 'rb'))
    keep = {'cool': tint.tolist()}
    if a.conf.get('by_vertex'):
        day, night, room = a.load('条色.pkl'), load('条色.pkl'), a.conf.get('bar_room', 1.0)
        R = {n: times(linear(night[n][2]) * room, linear(day[n][2]) * room) for n in day}
        cool, warm = two(np.concatenate(list(R.values())))
        keep = {'bars': {n: (split(r, cool, warm)[0] * more).clip(0, TOP) for n, r in R.items()}, 'cool': (cool * tint).tolist(), 'warm': warm.tolist()}
        miss = np.concatenate([split(r, cool, warm)[0] @ np.stack([cool, warm]) - r for n, r in R.items()])
        print('条：天光的颜色', cool.round(3), '烛光的颜色', warm.round(3), '拆完差', np.abs(miss).mean().round(4))
    lines = []
    for (_, P, _, C), (_, Q, _, D) in zip(a.load('threads.pkl')[0], load('threads.pkl')[0]):       # 两边省掉的点不一样，按走到几成对上
        s, t = (np.r_[0, np.linalg.norm(np.diff(x, axis=0), axis=1).cumsum()] for x in (P, Q))
        lines.append(times(np.interp(s / s[-1], t / t[-1], linear(D) @ LUM), linear(C) @ LUM).clip(0, TOP) * more[0])
    a.save('夜.pkl', {**keep, 'lines': lines, 'top': TOP})
    print(len(lines), '根线，中位', np.median(np.concatenate(lines)).round(3), '倍')


if __name__ == '__main__':
    main()
