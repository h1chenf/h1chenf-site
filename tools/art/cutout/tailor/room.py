"""裁缝戏台：把切好的二十几层立起来，存给游戏。没有要算的光，光都在用户那张图里；台面上的倒影、裙子慢慢的晃是现算的。
用法：room.py [只改]          存 STAGE/裁缝戏台.bin、.json 和贴图；只改：只换材质和镜头"""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), *q) for q in (('..', '..', 'underground'), ('..',))]
import cv2, numpy as np
import pack, plan as p
from cutout import ss
from cut import ORDER, TOP
from shapes import FAR
A = lambda *a: np.array(a, float); NAME = '裁缝戏台'; FULL = ('厅', '板')          # FULL：不透明的两层
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage'))
FROM = pack.turn(p.CAM).round(4).tolist(); SHOT = (p.F / p.W, p.W / p.H, p.HORIZON / p.H); SHIFT = (0, (p.HORIZON - p.H / 2) / p.W)
part = lambda b: (b[0] / p.W, b[1] / p.H, (b[2] - b[0]) / p.W, (b[3] - b[1]) / p.H)          # 图上的左上右下 → 占几成
foot = lambda P, u: p.depth(np.interp(u, P[:, 0], P[:, 1]))
D = {'裙A': 17.7, '盒': 20.0, '裙C': 20.7, '裙D': 20.7, '裙B': 20.9, '裙E': 21.6, '后幕左': 22.5, '后幕右': 22.8, '板': p.depth(p.EDGE), '裙1': 26.5, '裙2': 27.0, '裙3': 28.5, '裙4': 29.6, '裙5': 30.0, '裙6': 28.8, '裙7': 26.5, '裙8': 26.8, '裙9': 26.0}          # 离镜头几米
#        底下晃几米、几秒一个来回、从哪儿晃起、吊在图上第几行、底下在第几行
SWAY = {'裙A': (.050, 7.3, .3, -40, 600), '裙B': (.045, 6.4, 1.9, -40, 600), '裙C': (.045, 6.9, 3.6, -40, 600), '裙D': (.045, 6.1, 5.0, 120, 560), '裙E': (.035, 5.7, 2.6, 335, 620), '盒': (.020, 9.1, .9, -60, 600), '裙1': (.05, 6.6, 1.1, 380, 600), '裙2': (.05, 7.1, 2.3, 430, 580), '裙3': (.06, 7.7, 4.2, -40, 508), '裙4': (.05, 6.8, .7, 380, 590), '裙5': (.05, 7.4, 3.1, 400, 556), '裙6': (.06, 7.9, 5.4, -40, 456), '裙7': (.05, 7.0, 1.5, -40, 595), '裙8': (.03, 5.9, 2.9, 480, 612), '裙9': (.03, 6.2, 4.6, 480, 612)}
LIFT = {'台口左': (2.0, .42), '台口右': (2.0, .42), '黑幕左': (1.5, .42), '黑幕右': (1.5, .42), '后幕左': (.6, .58), '后幕右': (.6, .58), '厅': (.15, .62)}          # 人走起来的时候，两边暗处的底下亮多少
SPARK = {'裙A': (473, 228), '裙C': (766.5, 300), '裙D': (926, 300)}


def far(n, u, v):
    """图上每个点离镜头多远。"""
    if n == '厅':          # 墙脚在台面上哪一行就有多远；往上顺着拱顶收近
        r = np.hypot((u - p.W / 2) * .9, np.maximum(p.HORIZON - v, 0)); return np.minimum(foot(p.WALL, u), 25 + 6.5 * ss(585, 370, r))
    if n == '台口左': return np.where(u < 154, foot(p.FOOT, u), 18.3)
    if n == '台口右': return np.where(u > 1191, foot(p.FOOT_R, u), 18.3)
    if n == '黑幕左': return 19.2 + (foot(p.FOOT, np.maximum(u, 155)) - 19.2) * ss(400, 600, v)
    if n == '黑幕右': return 19.2 + (foot(p.FOOT_R, np.minimum(u, 1190)) - 19.2) * ss(400, 600, v)
    if n == '白幕左': return 20.3 + (foot(p.FOOT, np.clip(u, 200, 330)) - 20.3) * ss(400, 600, v)
    if n == '白幕右': return 20.3 + (foot(p.FOOT_R, np.clip(u, 1026, 1150)) - 20.3) * ss(400, 600, v)
    return np.full_like(u, D[n])


def cards(o):
    """每一层一张立着的网格，点都落在用户那个镜头的视线上。"""
    out = []
    for n in ORDER:
        if n == '地': continue
        x0, y0, x1, y1 = (float(q) for q in o[n + '_框']); y0 = -34.0 if y0 <= 0 else y0; y1 = 900.0 if n == '板' else y1; nu, nv = max(int((x1 - x0) / 9), 2), max(int((y1 - y0) / 9), 2); U, V = np.meshgrid(np.linspace(x0, x1, nu + 1), np.linspace(y0, y1, nv + 1)); X = p.at(U, V, far(n, U, V)).reshape(-1, 3); i = np.arange(nu * (nv + 1)).reshape(nv + 1, nu)[:-1] + np.arange(nv)[:, None]; i = i.ravel(); F = np.r_[np.c_[i, i + nu + 1, i + 1], np.c_[i + 1, i + nu + 1, i + nu + 2]]; out.append(dict(名=f'图_{n}', 材=n, V=X, N=np.tile(A(0, -1, 0), (len(X), 1)), F=F, 块=1e9))
    return out


def meta(o):
    MATS = {n: dict(shader='photo', pic=f'图_戏台_{n}', box=part(o[n + '_框']), **{'from': FROM}, shot=SHOT, order=i - 40, mixed=0.0 if n in FULL else 1.0) for i, n in enumerate(ORDER) if n != '地'}
    for n, (a, t, f, top, end) in SWAY.items(): d = D[n]; h = lambda v: p.TALL + (p.HORIZON - v) * d / p.F; MATS[n].update(hang=(a, t, f, round(h(top), 3)), drop=round(h(top) - h(end), 3))
    for n, (u, v) in SPARK.items(): MATS[n]['spark'] = (u / p.W, v / p.H, 9 / p.W, .5)
    MATS['厅'].update(puff='纹_雾', alive=.10)
    for n in LIFT: MATS[n]['lift'] = (0.0, 0.0)
    near, back = -(p.depth(p.EDGE) + p.CAM[1]), -(36 + p.CAM[1]); mat = dict(shader='boards', skin='图_戏台_地', box=part(o['地_框']), streak='图_戏台_影', streak_box=part((-p.MARGIN, TOP, p.W + p.MARGIN, p.EDGE)), **{'from': FROM}, shot=SHOT, order=ORDER.index('地') - 40)
    s = np.arange(-p.WALK, p.WALK + .01, .4); foot = np.c_[s, 0 * s, 0 * s]; E = [p.eye(x) for x in s]
    return dict(mats=MATS, mats_walk={n: dict(lift=q) for n, q in LIFT.items()}, void=(.004, .004, .006), water=0.0, lake=dict(at=(0, 0, (near + back) / 2), size=(56, near - back), mat=mat, mirror='人'), fog=dict(far=(300.0, 90.0), top=0.0),
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=SHIFT)},
                way=dict(step=.4, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(np.array([e for e, _ in E])).round(4).tolist(), look=[[0, 0, -1]] * len(s), lens=p.F / p.W, shift=SHIFT, shifts=[round(q, 6) for _, q in E]))


if __name__ == '__main__':
    o = np.load(f'{p.WORK}/层.npz'); o = {k: o[k] for k in o.files}; to = f'{STAGE}/{NAME}'
    cv2.imwrite(f'{STAGE}/图_戏台_影.png', o['影'][..., ::-1])
    if '只改' in sys.argv: pack.retouch(to, meta(o))
    else:
        for n in ORDER: q = o[n]; cv2.imwrite(f'{STAGE}/图_戏台_{n}.png', q[..., [2, 1, 0]] if n in FULL else (np.dstack([q[..., 2::-1] * (q[..., 3:] / 255.0), q[..., 3]]) + .5).astype(np.uint8) if n != '地' else q[..., [2, 1, 0, 3]])
        pack.save(to, cards(o), meta(o))
