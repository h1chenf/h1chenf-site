"""不带画风的样子：灰模加三盏光，给五种画法当底片对着看。
用法：plain.py"""
from common import *
S = Street(); G = dict(灰泥=.62, 石=.42, 路=.34, 土=.18, 木=.30, 瓦=.30, 玻璃=.10, 铁=.10, 布=.60, 麻=.55, 皮=.60, 发=.10, 衣=.24, 裤=.18, 靴=.10, 巾=.62, 叶=.30, 树皮=.24, 塔=.50, 水=.3, 屋里=.05, 牌=.60, 字=.04, 陶=.36, 亮=8)
T = np.ones(256, np.float32)
for i, n in enumerate(S.mat): T[i] = G.get(n, .4)
v = (S.light['天'].mean(-1) * 1.7 + S.light['日'].mean(-1) * 1.0 + S.light['灯'].mean(-1) * .6) * np.where(S.hit, T[np.where(S.hit, S.kind, 255)] * 1.5, 1) * np.where(S.pool, .6, 1); v = np.where(S.hit | S.pool, v, .62); v = v / (1 + v * .35); save(np.repeat(v[..., None], 3, -1), '灰模')
