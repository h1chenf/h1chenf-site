"""把一处的模型、贴图、摆法打成 Godot 能开的一个文件夹：WORK/处/名字/{场景.json, *.glb, *.png}。
用法：build.py 路 裂 岸 桌"""
import json
import os
import shutil
import sys

import numpy as np

import kit as k
import plan as p
import relief as r
import shards as sh

HERO = '/mnt/project-files/art-tools/boss-tailor/绑骨_第1版/hero_poses.npz'
BOSS = os.environ.get('BOSS_PNG', f'{p.W}/boss_q.png')


def tri(H, W):
    """H×W 的格子连成三角。"""
    j, i = np.meshgrid(np.arange(W - 1), np.arange(H - 1))
    a = (i * W + j).ravel()
    return np.vstack([np.stack([a, a + W, a + W + 1], 1), np.stack([a, a + W + 1, a + 1], 1)])


def lattice(Z, x, y, uv, ix, iy, wrap_y=False):
    """高度图按不匀的行列取点 → 低面数网格。Z[行 = x, 列 = y]。"""
    ys = np.r_[y[iy], y[-1] + y[1] - y[0]] if wrap_y else y[iy]
    X, Y = np.meshgrid(x[ix], ys, indexing='ij')
    q = Z[np.ix_(ix, np.r_[iy, 0] if wrap_y else iy)]
    return np.stack([X, Y, q], -1).reshape(-1, 3), tri(*q.shape), uv(X, Y).reshape(-1, 2)


def hero(turn=0.0):
    """比大小用的主角剪影：1.75 米。turn 0 = 脸朝左，90 = 背对镜头。"""
    Z = np.load(os.environ.get('HERO_POSES', HERO))
    V = Z['ready'].astype(float)
    V[:, 2] -= V[:, 2].min()
    V *= 1.75 / V[:, 2].max()
    return k.move((0, 0, 0), 1, np.radians(turn))(V * [-1, 1, 1]), Z['F'].reshape(-1, Z['F'].shape[-1])[:, 2::-1]


def write(n, spec, models, tex):
    d = f'{p.W}/处/{n}/'
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f, q in models.items():
        r.glb(d + f, q)
    for t in tex:
        shutil.copy(f'{p.W}/出/{t}' if os.path.exists(f'{p.W}/出/{t}') else f'{p.W}/{t}', d)
    spec['models'] = list(models)
    json.dump(spec, open(d + '场景.json', 'w'), ensure_ascii=False, indent=1, default=float)


def cam(*names):
    return {q: vars(p.CAM[q]) for q in names}


def plane(name, mat, z, x=2600., near=-14., far=2400.):
    V = np.array([(-x, near, z), (x, near, z), (x, far, z), (-x, far, z)], float)
    return dict(name=name, mat=mat, V=V, F=np.array([(0, 1, 2), (0, 2, 3)]), N=np.tile([0, 0, 1.], (4, 1)), uv=np.zeros((4, 2)))


def road():
    import road as rd
    c, W = p.CAM['路'], np.load(f'{p.W}/路.npz')['loop']
    s, N = c.sea, np.load(f'{p.W}/沿.npz')['loop']
    up = np.tile([0, 0, 1.], (4, 1))
    F4 = np.array([(0, 1, 2), (0, 2, 3)])
    y0, y1 = -14., 2400.
    rng = np.random.default_rng(7)
    parts = [plane('海', '海', s, far=3800.), dict(name='路面', mat='路面', V=np.array([(-rd.KERB, y0, 0), (rd.KERB, y0, 0), (rd.KERB, y1, 0), (-rd.KERB, y1, 0)]), F=F4, N=up, uv=np.array([(0, -y0 / W), (1, -y0 / W), (1, -y1 / W), (0, -y1 / W)]))]
    for i, side in enumerate((-1, 1)):          # 两边的路沿错开半圈，不对称
        a, b = side * rd.KERB, side * (rd.KERB + rd.RISE)
        parts.append(dict(name=f'路沿_{i}', mat='路沿', V=np.array([(a, y0, 0), (b, y0, rd.RISE), (b, y1, rd.RISE), (a, y1, 0)]), F=F4, N=up, uv=np.array([(0, .37 * i - y0 / N), (1, .37 * i - y0 / N), (1, .37 * i - y1 / N), (0, .37 * i - y1 / N)])))
    # 沿外头立着的尖石：小的一米多一块，隔一阵一块大的，越大越少；远处叠在一起也看得出高高低低
    z = np.load(f'{p.W}/路_石.npz')
    info, at = z['info'], z['at']
    big = np.argsort(-info[:, 3])[:8]          # 大的只用图上本来就大的几块，放大了不糊
    put_ = [(y, side, 1.25 * rng.uniform(.8, 1.25), rng.integers(len(info))) for side in (-1, 1) for y in np.cumsum(rng.uniform(.6, 1.6, 300)) + 9.]
    for gap, size, end in ((6., 1.5, 330.), (19., 1.9, 420.), (55., 2.3, 640.)):
        for side in (-1, 1):
            put_ += [(y, side, size * rng.uniform(.85, 1.15), rng.choice(big)) for y in np.cumsum(rng.uniform(.6, 1.4, 90) * gap) + 12. if y < end]
    put_.sort(key=lambda q: -q[0])
    Vs, us = [], []
    for y, side, g, i in put_:
        px, py, w, h, slant, low = info[i]          # 都从天边正中量起：右边的样子，左边翻过来
        e = y + c.D
        m = 11. / c.f * g          # 一个像素几米：照它在图上离镜头十来米算
        k_ = .985 * rng.uniform(1.0, 1.03)          # .985：火槽外沿
        za = .45
        X0 = k_ * (c.hc - za)          # 贴着火槽那条线、最低那行的点
        q = np.array([(px, py + h), (px + w, py + h), (px + w, py), (px, py)], float)
        x_, z_ = X0 + (q[:, 0] - slant * low) * m, za - (q[:, 1] - low) * m
        l, t, tw, th = at[i]
        Vs.append(np.stack([side * x_, np.full(4, y), z_], 1))
        us.append([(l, t + th), (l + tw, t + th), (l + tw, t), (l, t)])
    parts.append(dict(name='尖石', mat='尖石', V=np.vstack(Vs), F=(np.arange(len(Vs))[:, None, None] * 4 + F4).reshape(-1, 3), N=np.tile([0, -1., 0], (4 * len(Vs), 1)), uv=np.vstack(us)))
    z = np.load(f'{p.W}/路_柱.npz')
    of = {n: (q, at) for n, q, at in zip(z['name'], z['box'], z['at'])}
    posts, deep = [], []
    def post(n, x, top=None, d=None, thin=1., flip=False):
        """立一根石柱。n：哪一根；x：脚在图上第几列；d：离镜头几米（不给就照图上脚落在海面上算）；top：尖到图上第几行；thin：粗细打几折。"""
        (x0, v0, w, h, foot), (l, t, tw, th) = of[n]
        e = d or min(c.f * (c.hc - s) / (foot - c.yh), 2200.)
        g = 1. if top is None else (c.yh + c.f * (c.hc - s) / e - top) / (foot - v0)          # 比图上大几倍（按像素）
        m = e / c.f * g
        X = (x - 672) / c.f * e
        u = np.array([(l, t + th), (l + tw, t + th), (l + tw, t), (l, t)])
        lo, hi = s - (v0 + h - foot) * m, s + (foot - v0) * m
        off = np.array([x0 - x, x0 + w - x] if top is None else [-w / 2, w / 2]) * m * thin
        off = -off[::-1] if flip else off
        u = u[[1, 0, 3, 2]] if flip else u
        V = lambda a, b: np.array([(X + off[0], e - c.D, a), (X + off[1], e - c.D, a), (X + off[1], e - c.D, b), (X + off[0], e - c.D, b)])
        posts.append((e, V(lo, hi), u))
        deep.append((e, V(2 * s - lo, 2 * s - hi), u))
    for n in of:
        post(n, {'左': 228, '右': 1122}.get(str(n), of[n][0][0] + of[n][0][2] / 2))
    # 往前走了才看得见的几根：站在他那个镜头里，正好整根藏在前两根后头，所以细一些、矮一些
    post('右', 228, 95, 96, .62, True), post('左', 228, 215, 190, .6), post('左', 1122, 215, 122, .62, True), post('右', 1122, 240, 235, .6)
    for name, q in (('石柱', posts), ('倒影', deep)):
        q.sort(key=lambda o: -o[0])
        parts.append(dict(name=name, mat=name, V=np.vstack([o[1] for o in q]), F=(np.arange(len(q))[:, None, None] * 4 + F4).reshape(-1, 3), N=np.tile([0, -1., 0], (4 * len(q), 1)), uv=np.vstack([o[2] for o in q])))
    put = [dict(name=q['name'], always=True) for q in parts] + [dict(name='主角', at=[0, 0, 0])]
    Vh, Fh = hero(90)
    parts.append(dict(name='主角', mat='主角', V=Vh, F=Fh))
    mats = {'天': dict(shader='sky', tex=dict(tex='天_路.png'), order=-100), '海': dict(shader='ashsea', tex=dict(tex='海_纹.png', his_tex='海_图.png', base_tex='海_底.png'), set=dict(eye=[c.f, c.yh, c.D]), order=-20),
            '倒影': dict(shader='mirror', tex=dict(tex='路_柱.png'), set=dict(sea=s, most=.30, fade=5.), order=-15), '石柱': dict(shader='card', tex=dict(tex='路_柱.png'), order=-14),
            '路面': dict(shader='road', tex=dict(tex='路_面.png', gain_tex='路_远近.png'), set=dict(reach=[10.5, rd.FAR], path=.019), order=-10), '路沿': dict(shader='road', tex=dict(tex='路_沿.png', gain_tex='沿_远近.png'), set=dict(reach=[10., rd.FAR], kind=1), order=-9), '尖石': dict(shader='road', tex=dict(tex='路_石.png', gain_tex='沿_远近.png'), set=dict(reach=[10., rd.FAR], kind=2), order=-8),
            '主角': dict(shader='dark')}
    spec = dict(walk=dict(cam='路', x=[-64., 0.], into=True, shade=.55), camera=cam('路'), sky='天_路.png', haze='雾_路.png', materials=mats, put=put, air=dict(air=[9999., 1., 0., 1.], low=[0., 1., 1., 1.], low_col=[0., 0., 0.]))
    write('路', spec, {'路.glb': parts}, ['天_路.png', '雾_路.png', '海_纹.png', '海_图.png', '海_底.png', '路_柱.png', '路_面.png', '路_沿.png', '路_石.png', '路_远近.png', '沿_远近.png'])


def quads(P, size, col, seed=0):
    """一堆小方片：P 是中心（或脚底），四个点叠在一处，引擎里按 uv 撑开、转向镜头、动起来。uv2 = (随机数, 大小)。"""
    n = len(P)
    q = k.rng(seed)
    U = np.tile(np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float), (n, 1))
    U2 = np.stack([np.repeat(q.random(n), 4), np.repeat(np.broadcast_to(size, n), 4)], 1)
    F = (np.arange(n)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 2, 3)])).reshape(-1, 3)
    return dict(V=np.repeat(np.asarray(P, float), 4, 0), F=F, uv=U, uv2=U2, N=np.tile([0, 0, 1.], (n * 4, 1)), col=np.repeat(np.asarray(col, float), 4, 0))


def sparks_far(seed=0):
    """天边的火星：用户图里一颗颗量出来的，位置记成画面比例，引擎里慢慢往上飘。"""
    S = np.load(f'{p.W}/火星.npz')['S']
    S = S[S[:, 1] < 345]          # 再往下的留在「天边火」那一条里
    q = k.rng(seed)
    P = np.c_[S[:, 0] / 1344, S[:, 1] / 768, q.random(len(S))]
    size = np.clip(S[:, 2], 1.1, 5.0) * .66
    c = np.array([1., .50, .14]) + q.random((len(S), 1)) * np.array([0, .16, .12])
    return quads(P, size / 768, np.c_[c, np.clip(S[:, 3] * 1.7, .12, 1)], seed)


def strip(name, mat, z, box, step, rows):
    """照镜头排的一条地面：每 step 米一列，从下到上 rows 行。点就落在镜头看过去碰到的地方。"""
    l, w = z['Y'].shape
    ix = np.unique(np.round(np.linspace(0, w - 1, int((box[1] - box[0]) / step))).astype(int))
    iy = np.unique(np.round(np.linspace(0, l - 1, rows)).astype(int))
    x = z['X'][ix].copy()
    x[0], x[-1] = box[:2]
    X = np.broadcast_to(x, (len(iy), len(ix)))
    U = np.stack(np.broadcast_arrays((x - box[0]) / (box[1] - box[0]), (1 - (iy + .5) / l)[:, None]), -1)
    return dict(name=name, mat=mat, V=np.stack([X, z['Y'][np.ix_(iy, ix)], z['Z'][np.ix_(iy, ix)]], -1).reshape(-1, 3), F=tri(len(iy), len(ix))[:, ::-1], uv=U.reshape(-1, 2))


def flats(names, z, more=()):
    """一片片立着的画面，从远到近叠成一件。z：每片叫什么、离镜头几米、在图上哪儿、在拼图里哪儿；more：同一片再摆到别处 (名, X, 离镜头几米, 翻不翻)。"""
    one = []
    for n, d, (x, y, w, h), at in zip(z['name'], z['d'], z['box'], z['at']):
        if n in names:
            one.append((d, p.deep('裂', [x, x, x + w, x + w], [y, y + h, y + h, y], d), at, False))
        for m, X, e, flip in more:
            if m == n:          # 挪到别处：大小不变，脚还踩着地
                P = p.deep('裂', [x, x, x + w, x + w], [y, y + h, y + h, y], d)
                one.append((e, np.c_[P[:, 0] - P[:, 0].mean() + X, np.full(4, e - p.CAM['裂'].D), P[:, 2]], at, flip))
    one.sort(key=lambda q: -q[0])
    U = [np.array([(l, t), (l, t + h), (l + w, t + h), (l + w, t)]) for *_, (l, t, w, h), _ in one]
    U = [q[[3, 2, 1, 0]] if o[3] else q for q, o in zip(U, one)]
    F = (np.arange(len(one))[:, None, None] * 4 + np.array([(0, 1, 2), (0, 2, 3)])).reshape(-1, 3)
    return dict(V=np.vstack([o[1] for o in one]), F=F, N=np.tile([0, -1., 0], (4 * len(one), 1)), uv=np.vstack(U))


def burnt():
    import burnt as bn
    z = dict(np.load(f'{p.W}/裂_片.npz'))
    feet = p.CAM['裂'].D + .3          # 人脚下那条往后让一点，不跟人叠在一个面上
    z['d'] = np.where((z['name'] == '条') & (np.abs(z['d'] - p.CAM['裂'].D) < .01), feet, z['d'])
    far = z['d'] > feet + .1
    q = k.rng(5)
    parts = [dict(name='地_后', mat='地_后', **flats(['条', *bn.HEAP], {n: v[far] for n, v in z.items()}, bn.MORE)), dict(name='地_前', mat='地_前', **flats(['条'], {n: v[~far] for n, v in z.items()})),
             dict(name='天边火', mat='天边火', V=np.array([(-1, 0, 1), (-1, 0, 0), (1, 0, 0), (1, 0, 1.)]), F=np.array([(0, 1, 2), (0, 2, 3)]), N=np.tile([0, -1., 0], (4, 1)), uv=np.array([(0, 0), (0, 1), (1, 1), (1, 0.)])),
             dict(name='天边火星', mat='天边火星', **sparks_far())]
    P = np.c_[q.uniform(-31, 31, 230), q.uniform(-3.5, 26, 230), q.uniform(0, 9, 230)]
    parts.append(dict(name='近处火星', mat='近处火星', **quads(P, .012 + .030 * q.random(230) ** 2.5, np.c_[np.tile([1., .62, .22], (230, 1)), q.uniform(.4, 1, 230)], 2)))
    for j, (Y, tall) in enumerate(((.75, 1.1), (1.7, 2.4), (3.0, 2.4))):          # 人身后贴地的薄烟，多高写在 uv 里
        parts.append(dict(name=f'薄烟_{j}', mat='薄烟', V=np.array([(-40, Y, -.35), (40, Y, -.35), (40, Y, tall), (-40, Y, tall)], float), F=np.array([(0, 1, 2), (0, 2, 3)]), N=np.tile([0, -1., 0], (4, 1)), uv=np.full((4, 2), tall)))
    put = [dict(name=q['name'], always=True) for q in parts]
    Vh, Fh = hero(0)
    parts.append(dict(name='主角', mat='主角', V=Vh, F=Fh))
    put.append(dict(name='主角', at=[0, 0, 0]))
    mats = {'天': dict(shader='sky', tex=dict(tex='天_裂.png'), order=-100), '地_后': dict(shader='flats', tex=dict(tex='裂_片.png'), order=-60), '天边火星': dict(shader='sparks_far', order=-50), '天边火': dict(shader='skyfire', tex=dict(tex='天边火_裂.png'), order=-49),
            '薄烟': dict(shader='smoke', tex=dict(tex='桌_雾.png'), order=-10), '地_前': dict(shader='flats', tex=dict(tex='裂_片.png'), order=-5), '近处火星': dict(shader='sparks_near', order=4), '主角': dict(shader='dark')}
    spec = dict(walk=dict(cam='裂', x=[-23.7, 23.7], pan=[-bn.PAN, bn.PAN], lead=-1.5, shade=.6), camera=cam('裂'), sky='天_裂.png', haze='雾_裂.png', materials=mats, put=put, air=dict(air=[9999., 1., 0., 1.], low=[0., 1., 1., 1.], low_col=[0., 0., 0.]))
    write('裂', spec, {'裂.glb': parts}, ['天_裂.png', '雾_裂.png', '天边火_裂.png', '桌_雾.png', '裂_片.png'])


def card(name, mat, far, box, step=12):
    """从用户图上取的一块画面，按 far(x, y) 说的远近立起来。box：图上从哪儿到哪儿。"""
    x0, y0, x1, y1 = box
    x, y = np.linspace(x0, x1, int((x1 - x0) / step) + 1), np.linspace(y0, y1, int((y1 - y0) / step) + 1)
    X, Y = np.meshgrid(x, y)
    V = p.deep('岸', X, Y, far(X, Y))
    return dict(name=name, mat=mat, V=V.reshape(-1, 3), F=tri(len(y), len(x)), uv=np.stack([(X - x0) / (x1 - x0), (Y - y0) / (y1 - y0)], -1).reshape(-1, 2))


def shore():
    import shore as so
    c = p.CAM['岸']
    PART = so.PART
    z = {n: dict(np.load(f'{p.W}/岸_{n}.npz')) for n in PART}
    parts, put, mats = [], [], {}
    for n, box in PART.items():
        parts.append(strip(f'地_{n}', f'地_{n}', z[n], box, *dict(近左=(.16, 70), 近右=(.16, 70), 中=(.40, 34))[n]))
        put.append(dict(name=f'地_{n}', always=True))
        mats[f'地_{n}'] = dict(shader='wax', tex=dict(tex=f'岸_色_{n}.png', tex2=f'岸_色{2 if box[0] < 10 else str()}_{n}.png'))
    # 三层蜡山
    flat = lambda y: c.f * c.hc / np.maximum(y - c.yh, 1e-3)
    top = np.array([q for q in so.NEAR if q[1] < 770], float)
    def near(x, y):
        a = np.interp(x, top[:, 0], top[:, 1])
        d = np.interp(x, [0, 480, 562], [14.6, 14.2, 12.6])
        return d - np.clip((y - a) / (776 - a), 0, 1) * (d - 11.2)
    def fold(x, y):
        d = np.interp(x, [-8, 100, 190, 215, 240, 290, 340, 400, 460, 560, 700], [50, 56, 64, 54, 47, 40, 36, 33.5, 32, 30.8, 30.4])
        up = (d + .45 * c.hc) / (1 + .45 * (y - c.yh) / c.f)
        return np.where(y < c.yh + c.f * c.hc / d, up, flat(y)) * .985
    back = lambda x, y: np.minimum(150., np.where(y > c.yh + 1, .985 * flat(y), 150.))
    for n, fn, box, o in (('远', back, (56, 262, 700, 442), -4), ('褶', fold, (0, 250, 688, 652), -2), ('近', near, (0, 420, 576, 768), 2)):
        parts.append(card(f'山_{n}', f'山_{n}', fn, box))
        put.append(dict(name=f'山_{n}', always=True))
        mats[f'山_{n}'] = dict(shader='card', tex=dict(tex=f'岸_山_{n}.png'), order=o)
    parts.append(plane('水', '水', c.sea, near=-8., far=2600.))
    put.append(dict(name='水', always=True))
    mats['水'] = dict(shader='mirrorsea', tex=dict(tex='岸_水纹.png', sky_tex='天_岸.png', deep_tex='岸_水深.png'), set=dict(area=[-40., -6., 112., 56.]), order=-5)
    # 两根白石柱连着倒影、亮雾：两张竖着的画，水面以下的部分由着色器压平到水面上
    for n, foot, o in (('远', 461, -4), ('近', 486, -3)):
        e = c.f * (c.hc - c.sea) / (foot - c.yh)
        box = so.MIST[n]
        parts.append(card(f'雾_{n}', f'雾_{n}', lambda x, y: e + 0 * x, box, 14))
        put.append(dict(name=f'雾_{n}', always=True))
        mats[f'雾_{n}'] = dict(shader='card', tex=dict(tex=f'岸_雾_{n}.png', wave_tex='海_路.png'), set=dict(sea=c.sea), order=o)
    # 水面上慢慢升起来的几道光尘
    q = k.rng(8)
    n = 14
    P = np.c_[np.where(np.arange(n) % 2, q.normal(27.2, 1.5, n), q.normal(29.8, .9, n)), np.where(np.arange(n) % 2, 40.5, 59.) + q.uniform(-2, 2, n), np.full(n, c.sea)]
    parts.append(dict(name='光尘', mat='光尘', **quads(P, q.uniform(1.6, 6.5, n), np.c_[np.tile([1., .86, .66], (n, 1)), q.uniform(.25, 1, n) ** 1.5], 4)))
    P = np.c_[q.uniform(-6, 46, 70), q.uniform(-2, 40, 70), q.uniform(0, 7, 70)]
    parts.append(dict(name='近处光点', mat='近处光点', **quads(P, .008 + .014 * q.random(70) ** 2, np.c_[np.tile([1., .84, .62], (70, 1)), q.uniform(.2, .7, 70)], 6)))
    mats |= {'天': dict(shader='sky', tex=dict(tex='天_岸.png'), order=-100), '光尘': dict(shader='shaft', set=dict(power=.03), order=6), '近处光点': dict(shader='sparks_near', set=dict(speed=.10, top=7.), order=7), '主角': dict(shader='dark')}
    Vh, Fh = hero(0)
    parts.append(dict(name='主角', mat='主角', V=Vh, F=Fh))
    put += [dict(name=n, always=True) for n in ('光尘', '近处光点')] + [dict(name='主角', at=[5.2, 0, .02])]
    if os.path.exists(BOSS):          # 隐藏 BOSS 站位：先拿第一版模型的一张图立在那儿，看个头、看清不清楚
        x = np.array([.625, -.625])
        V = np.array([(a, 0, b) for b in (-.054, 1.955) for a in x])
        parts.append(dict(name='BOSS', mat='BOSS', V=V, F=np.array([(0, 1, 3), (0, 3, 2)]), N=np.tile([0, -1., 0], (4, 1)), uv=np.array([(0, 1), (1, 1), (0, 0), (1, 0.)])))
        put.append(dict(name='BOSS', at=[1.2, .05, .02]))
        mats['BOSS'] = dict(shader='card', tex=dict(tex='boss.png'), order=20)
        shutil.copy(BOSS, f'{p.W}/出/boss.png')
    spec = dict(walk=dict(cam='岸', x=[3.6, 33.4], pan=[0., 24.], lead=-2.5, shade=.35), camera=cam('岸'), sky='天_岸.png', haze='雾_岸.png', materials=mats, put=put, air=dict(air=[24., 260., .70, .80], low=[0., .9, 14., 8.0], low_col=[.2, .19, .18]))
    write('岸', spec, {'岸.glb': parts}, ['天_岸.png', '雾_岸.png', '海_路.png', '岸_水深.png', '岸_水纹.png', '岸_色2_近左.png', '岸_色2_中.png'] + [f'岸_色_{n}.png' for n in PART] + [f'岸_山_{n}.png' for n in '近褶远'] + [f'岸_雾_{n}.png' for n in '远近'] + ['boss.png'] * os.path.exists(BOSS))


def table():
    import table as tb
    c = p.CAM['桌']
    ref = [c.f, c.yh, c.hc, c.D]
    parts, put, mats = [], [], {}
    q = k.rng(12)
    m = tb.mesh()
    V, F = tb.whole(m.values())
    eye, _ = tb.seen(m)
    parts.append(dict(name='球桌', mat='球桌', V=V, F=F, col=np.c_[np.ones((len(V), 3)), eye]))
    parts.append(plane('地', '地', 0., x=900., near=-14., far=900.))
    # 吊灯：罩子是一张剪影，链子一节节往上接
    d = c.D
    flat = lambda x, y: np.stack([(np.asarray(x, float) - 672) / c.f * d, 0 * np.asarray(x, float), c.hc - (np.asarray(y, float) - c.yh) / c.f * d], -1)
    def quad(x0, y0, x1, y1, box):
        P = flat([x0, x1, x1, x0], [y1, y1, y0, y0])
        U = np.stack([(np.array([x0, x1, x1, x0]) - box[0]) / (box[2] - box[0]), (np.array([y1, y1, y0, y0]) - box[1]) / (box[3] - box[1])], -1)
        return P, U
    P, U = quad(596, 0, 746, 192, (596, 0, 746, 192))
    a, b = tb.LINK
    for i in range(62):
        Q, W = quad(664, a, 678, b, (596, 0, 746, 192))
        Q[:, 2] += (i + 1) * (b - a) / c.f * d
        P, U = np.vstack([P, Q]), np.vstack([U, W])
    F4 = (np.arange(len(P) // 4)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 2, 3)])).reshape(-1, 3)
    parts.append(dict(name='吊灯', mat='吊灯', V=P, F=F4, N=np.tile([0, -1., 0], (len(P), 1)), uv=U))
    P, U = quad(*tb.BEAM, tb.BEAM)
    parts.append(dict(name='灯光', mat='灯光', V=P + [0, .02, 0], F=F4[:2], N=np.tile([0, -1., 0], (4, 1)), uv=U))
    # 往上飘的余烬：地上那两小堆火、桌子上头
    n = 54
    who = q.integers(0, 3, n)
    at = np.array([[(225 - 672) / c.f * 6.06, 6.06 - d], [(1088 - 672) / c.f * 4.94, 4.94 - d], [.05, .3]])[who]
    P = np.c_[at + q.normal(0, 1, (n, 2)) * np.array([[.10, .10], [.10, .10], [.45, .35]])[who], q.uniform(0, 2.4, n)]
    parts.append(dict(name='余烬', mat='余烬', **quads(P, .0022 + .0030 * q.random(n) ** 2, np.c_[np.tile([1., .42, .10], (n, 1)), q.uniform(.3, .8, n)], 5)))
    P = np.array([(-.5, 1.6, -.25), (5.1, 1.6, -.25), (5.1, 1.6, 3.4), (-.5, 1.6, 3.4)], float)
    parts.append(dict(name='薄雾', mat='薄雾', V=P, F=F4[:2], N=np.tile([0, -1., 0], (4, 1)), uv=np.array([(0, 1), (1, 1), (1, 0), (0, 0.)])))
    # 雾门：从 X=7.6 往左一整片雾，一层层隔开；开门时散掉
    for j, Y in enumerate((-2.6, -1.9, .4, 2.0, 4.0)):
        P = np.array([(-34, Y, -.3), (13, Y, -.3), (13, Y, 9.5), (-34, Y, 9.5)], float)
        parts.append(dict(name=f'雾门_{j}', mat='雾门', V=P, F=np.array([(0, 1, 2), (0, 2, 3)]), N=np.tile([0, -1., 0], (4, 1)), uv=np.zeros((4, 2)) + j))
        put.append(dict(name=f'雾门_{j}', always=True))
    P = np.array([(-34, -13., .03), (16, -13., .03), (16, -1., .03), (-34, -1., .03)], float)          # 贴着地往外漫的一层，竖着的雾落地才不是一条直线
    parts.append(dict(name='雾门_地', mat='雾门', V=P, F=np.array([(0, 1, 2), (0, 2, 3)]), N=np.tile([0, 0, 1.], (4, 1)), uv=np.zeros((4, 2))))
    put.append(dict(name='雾门_地', always=True))
    Vh, Fh = hero(0)
    parts.append(dict(name='主角', mat='主角', V=Vh, F=Fh))
    put += [dict(name=n, always=True) for n in ('地', '球桌', '吊灯', '灯光', '余烬', '薄雾')] + [dict(name='主角', at=[1.98, 0, 0])]
    x0, y0, x1, y1 = tb.FLOOR
    mats |= {'天': dict(shader='void', tex=dict(tex='桌_空场.png'), set=dict(ref_hy=c.yh / 768, rows=300. / 768), order=-100),
             '球桌': dict(shader='photo', tex=dict(tex='桌_桌子.png'), set=dict(ref=ref, box=[tb.BOX[0], tb.BOX[1], tb.BOX[2] - tb.BOX[0], tb.BOX[3] - tb.BOX[1]])),
             '地': dict(shader='ashfloor', tex=dict(tex='桌_地.png', ash_tex='桌_灰.png', tide_tex='桌_深浅.png'), set=dict(ref=ref, box=[x0, y0, x1 - x0, y1 - y0])),
             '灯光': dict(shader='lampglow', tex=dict(tex='桌_光.png'), order=3), '吊灯': dict(shader='card', tex=dict(tex='桌_灯.png'), order=4), '薄雾': dict(shader='lampglow', tex=dict(tex='桌_薄雾.png'), order=2),
             '余烬': dict(shader='sparks_near', set=dict(speed=.11, top=2.4), order=5), '雾门': dict(shader='fogdoor', tex=dict(tex='桌_雾.png'), set=dict(open=1.0), order=8), '主角': dict(shader='dark')}
    spec = dict(walk=dict(cam='桌远', x=[1.9, 19.], pan=[0., 10.], lead=-3., shade=.6, push=dict({'from': 6.5, 'to': 2.4, 'cam': '桌'}), gate=dict(x=8.1, mat='雾门')), camera=cam('桌', '桌远'), sky='桌_空场.png', haze='雾_桌.png', materials=mats, put=put, air=dict(air=[9999., 1., 0., 1.], low=[0., 1., 1., 1.], low_col=[0., 0., 0.]))
    write('桌', spec, {'桌.glb': parts}, ['桌_空场.png', '雾_桌.png', '桌_桌子.png', '桌_地.png', '桌_灰.png', '桌_深浅.png', '桌_薄雾.png', '桌_灯.png', '桌_光.png', '桌_雾.png'])


if __name__ == '__main__':
    for n in sys.argv[1:]:
        dict(路=road, 裂=burnt, 岸=shore, 桌=table)[n]()
