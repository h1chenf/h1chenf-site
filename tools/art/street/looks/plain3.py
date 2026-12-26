"""放进三样东西以后那条街，没画之前的样子：灰模加光，给套色、淡彩当底片对着看。
用法：plain3.py [夜]          白天：天光、太阳、灯；夜：天光压暗、月亮、灯，天上画出月亮。存成 灰模 / 灰模_夜"""
from common import *
from parts import moon_at
NIGHT = '夜' in sys.argv[1:]; S = Street(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
G = dict(灰泥=.62, 石=.42, 路=.34, 土=.18, 木=.30, 瓦=.30, 玻璃=.10, 铁=.10, 布=.60, 麻=.55, 皮=.60, 发=.10, 衣=.24, 裤=.18, 靴=.10, 巾=.62, 叶=.30, 树皮=.24, 塔=.50, 水=.3, 屋里=.05, 牌=.60, 字=.04, 陶=.36, 亮=8,
         眼白=.70, 眼圈=.10, 眼珠=.22, 眼仁=.03, 铜=.16, 瀑=.85, 林=.18, 花=.75, 蕊=.50, 黑=.006)
T = np.ones(256, np.float32)
for i, n in enumerate(S.mat): T[i] = G.get(n, .4)
L = {k: q.mean(-1) for k, q in S.light.items()}; t = np.where(S.hit, T[np.where(S.hit, S.kind, 255)] * 1.5, 1) * np.where(S.pool, .6, 1)
if not NIGHT: v = (L['天'] * 1.7 + L['日'] * 1.0 + L['灯'] * .6) * t; v = np.where(S.hit | S.pool, v, .62)
else:
    mx, my, mr = moon_at(); dm = np.hypot(xx - mx, yy - my); sky = .060 + .10 * ss(.0, .46, yy / H) + .16 * np.exp(-(np.maximum(dm - mr, 0) / (mr * 2.5)) ** 2); sky = np.where(dm < mr, 2.2, sky)
    v = (L['天'] * .42 + L['月'] * .30 + L['灯'] * 2.4) * t; v = np.where(S.hit | S.pool, v, sky)
v = v / (1 + v * .35); save(np.repeat(v[..., None], 3, -1), '灰模' + ('_夜' if NIGHT else ''))
