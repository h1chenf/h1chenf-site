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


def curbs(t, h, f, x, y, L):
    """一段路两边竖着的碎石，合成一件。"""
    q = k.rng(70 + '甲乙'.index(t))
    at = lambda Z, X, Y: Z[np.searchsorted(x, X).clip(0, len(x) - 1), (np.asarray(Y) / L * Z.shape[1]).astype(int) % Z.shape[1]]
    line = []
    for sd in (-1, 1):          # 火线上取点，给碎石照火光
        ys = np.arange(0, L, .22)
        U = np.linspace(3.7, 4.4, 24)
        g = np.array([at(f, sd * U, np.full(24, v)) for v in ys])
        b = g.argmax(1)
        line.append(np.c_[sd * U[b], ys, at(h, sd * U[b], ys) + .08, g.max(1)])
    line = np.vstack(line)
    line = np.vstack([line + [0, d, 0, 0] for d in (-L, 0, L)])
    line = line[(line[:, 1] > -2) & (line[:, 1] < L + 2)]
    Vs, Fs, Cs, Us, n = [], [], [], [], 0
    for sd in (-1, 1):
        v = 0.
        while v < L:
            v += q.uniform(.035, .14)
            big = q.random() ** 3.0
            U = 4.22 + q.gamma(1.5, .22)
            if U > 5.4:
                continue
            w, tall = .14 + .28 * big + q.uniform(0, .07), (.15 + .66 * big + .12 * q.random()) * (1 - .30 * (U - 4.3))
            V, F = sh.shard(int(q.integers(1 << 30)), w, tall, q.uniform(.45, .95), int(q.integers(7, 12)))
            V = k.move((sd * U, v, float(at(h, sd * U, v)) - .08), 1, q.uniform(0, 6.28), q.uniform(-.40, .40), sd * q.uniform(-.15, .60))(V)
            P, T, N = sh.split(V, F)
            N3 = np.repeat(N, 3, 0)
            c = sh.light(P, N3, .0055 * q.uniform(.5, 1.5), foot=P[:, 2].min() + .1, tall=.5) + .010 * sh.fire(P, N3, line[:, :3], line[:, 3], .22)
            shine = np.clip(N3[:, 2] * .75 + N3[:, 1] * .45, 0, 1) ** 4 * q.uniform(0, 1) ** 2
            Vs.append(P); Fs.append(T + n); Cs.append(np.c_[c, shine]); Us.append(sh.flat_uv(P, N) + q.uniform(0, 1, 2)); n += len(P)
    V, F, C, U = map(np.vstack, (Vs, Fs, Cs, Us))
    return dict(name=f'碎石_{t}', mat='碎石', V=V, F=F, uv=U, col=np.c_[np.clip(C[:, :3], 0, 1) ** (1 / 2.2), np.clip(C[:, 3:], 0, 1)])          # 顶点色只有 8 位，开方存，暗处才不断层


def tower(t, ribs, rings, name):
    """石柱：从高度图取稀一点的点。"""
    Z = np.load(f'{p.W}/柱_{t}.npz')
    R, H = Z['R'], float(Z['H'])
    m, n = R.shape
    kz = np.unique(np.round(rings * (m - 1)).astype(int))
    ka = np.round(np.linspace(0, n, ribs + 1)).astype(int)
    A = ka * 2 * np.pi / n
    q = R[np.ix_(kz, ka % n)]
    z = kz / (m - 1)
    X = np.stack([q * np.cos(A), q * np.sin(A), np.repeat(z[:, None] * H, len(A), 1)], -1)
    U = np.stack(np.broadcast_arrays(A[None] / (2 * np.pi), 1 - z[:, None]), -1)
    F = tri(len(kz), len(A))[:, ::-1]
    return dict(name=f'{name}_{t}', mat=f'石柱_{t}', V=X.reshape(-1, 3), F=F, uv=U.reshape(-1, 2))


def road():
    import road as rd
    L, HF = rd.L, rd.HALF
    sh.grain('石纹.png')
    near, far, rocks = [], [], []
    uv = lambda X, Y: np.stack([Y / L, (X + HF) / (2 * HF)], -1)
    for t in '甲乙':
        Z = np.load(f'{p.W}/路_{t}.npz')
        h, f = Z['h'], Z['f']
        x, y = np.linspace(-HF, HF, h.shape[0]), np.arange(h.shape[1]) * L / h.shape[1]
        ix = lambda v: np.unique(np.searchsorted(x, v).clip(0, len(x) - 1))
        out = np.r_[3.05, 3.3, 3.55, np.arange(3.7, 5.61, .14)]
        mid = np.r_[-2.99, -2.93, -2.87, -2.85, -2.34, -2.29, np.linspace(-2.25, 2.25, 13), 2.29, 2.34, 2.85, 2.87, 2.93, 2.99]
        for sink, name, xs, n in ((near, '路段', np.r_[-out[::-1], mid, out], 160), (far, '路段远', np.r_[-5.6, -5.0, -4.5, -4.0, -3.3, -2.9, 2.9, 3.3, 4.0, 4.5, 5.0, 5.6], 24)):
            V, F, U = lattice(h, x, y, uv, ix(xs), np.round(np.arange(n) * len(y) / n).astype(int), True)
            sink.append(dict(name=f'{name}_{t}', mat=f'石路_{t}', V=V, F=F, uv=U))
        rocks.append(curbs(t, h, f, x, y, L))
    pil = []
    for t in '甲乙':
        pil.append(tower(t, 64, np.r_[np.linspace(0, .22, 34), np.linspace(.23, 1, 56)], '柱'))
        pil.append(tower(t, 14, np.r_[np.linspace(0, .16, 6), np.linspace(.2, 1, 12)], '柱远'))
    c = p.CAM['路']
    s = c.sea
    Vh, Fh = hero(90)
    put = [dict(name='海', always=True)]
    for i in range(-1, 40):
        t = '甲乙'[i % 2]
        put.append(dict(name=('路段_' if i < 6 else '路段远_') + t, at=[0, -12 + 24 * i, 0]))
        if i < 12:
            put.append(dict(name=f'碎石_{t}', at=[0, -12 + 24 * i, 0]))

    def post(px, foot, top, t, d=None, name='柱_', thin=1.):
        """石柱：脚在图上 (px, foot)，尖到 top；d 指定离镜头几米（不给就按脚落在海面上算）；thin 粗细打几折。"""
        e = d or p.at('路', px, foot, s)[1] + c.D
        size = (foot - top) / c.f * e / 22
        one = dict(name=name + t, at=[(px - 672) / c.f * e, e - c.D, s], size=[size * thin, size * thin, size])
        put.extend([one, one | dict(mat='倒影_' + t, always=True)])

    post(228, 473, 26, '甲')
    post(1122, 449, 146, '乙')
    # 往前走了才看得见的几根：站在他那个镜头里，正好整根藏在前两根后头，所以细一些、矮一些
    for px, top, t, d, thin in ((228, 95, '乙', 96, .55), (228, 215, '甲', 190, .40), (1122, 215, '甲', 122, .45), (1122, 240, '乙', 235, .36)):
        post(px, c.yh + c.f * (c.hc - s) / d, top, t, d, thin=thin)
    for px, foot, top, d, t in ((548, 374, 303, 520, '甲'), (853, 374, 283, 480, '乙'), (741, 372, 314, 610, '乙'), (590, 371, 340, 800, '甲'), (708, 370.5, 346, 900, '乙'), (629, 370.5, 347, 1000, '甲')):
        post(px, foot, top, t, d, '柱远_')
    put.append(dict(name='主角', at=[0, 0, 0]))

    mats = {'天': dict(shader='sky', tex=dict(tex='天_路.png'), order=-100),
            '海': dict(shader='ashsea', tex=dict(tex='海_路.png'), set=dict(tile=24., deep_col=[.0062, .0060, .0084], sheen=[.108, .105, .118], flat_at=.165, vein=2.6, glow=.75), order=-1),
            '碎石': dict(shader='shard', tex=dict(grain='石纹.png'), set=dict(gain=1.0)),
            '主角': dict(shader='dark')}
    for t in '甲乙':
        col = dict(tex=f'柱_色_{t}.png')
        mats[f'石路_{t}'] = dict(shader='baked', tex=dict(tex=f'路_色_{t}.png', fire_tex=f'路_火_{t}.png'), set=dict(gain=.80, gloss=.10, fire=1.8, path=.10))
        mats[f'石柱_{t}'] = dict(shader='baked', tex=col, set=dict(gain=.85, fire_a=1.6))
        mats[f'倒影_{t}'] = dict(shader='mirror', tex=col, set=dict(sea=s, most=.34, fade=4.0), order=1)
    spec = dict(walk=dict(cam='路', x=[-64., 0.], into=True, shade=.55), camera=cam('路'), sky='天_路.png', haze='雾_路.png', materials=mats, put=put,
                air=dict(air=[90., 800., .97, 1.0], low=[.05, 1.0, 14.0, 10.0], low_col=[.070, .066, .066]))
    write('路', spec, {'路.glb': near + far + rocks + pil + [plane('海', '海', s), dict(name='主角', mat='主角', V=Vh, F=Fh)]},
          ['天_路.png', '雾_路.png', '海_路.png', '石纹.png'] + [f'{a}_{t}.png' for a in ('路_色', '路_火', '柱_色') for t in '甲乙'])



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
    S = S[S[:, 1] < 372]
    q = k.rng(seed)
    P = np.c_[S[:, 0] / 1344, S[:, 1] / 768, q.random(len(S))]
    size = np.clip(S[:, 2], 1.1, 5.0) * .80
    c = np.clip(S[:, 4:7] / S[:, 4:7].max(1, keepdims=True), 0, 1) ** 2.3
    return quads(P, size / 768, np.c_[c, np.clip(S[:, 3] * 1.7, .12, 1)], seed)


def ground_at(parts, X, Y):
    """某处地面多高。"""
    for z in parts:
        if z['x'][0] <= X <= z['x'][-1] and z['y'][0] <= Y <= z['y'][-1]:
            return float(z['h'][np.searchsorted(z['y'], Y).clip(0, len(z['y']) - 1), np.searchsorted(z['x'], X).clip(0, len(z['x']) - 1)])
    return 0.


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


def burnt():
    import burnt as bn
    sh.grain('石纹.png')
    PART = {n: v for n, v in bn.PART.items() if n != '试'}
    z = {n: dict(np.load(f'{p.W}/裂_{n}.npz')) for n in PART}
    parts, put, mats = [], [], {}
    q = k.rng(5)
    for n, box in PART.items():
        parts.append(strip(f'地_{n}', f'地_{n}', z[n], box, *dict(近左=(.16, 74), 近右=(.16, 74), 中=(.45, 44), 远=(1.0, 30))[n]))
        put.append(dict(name=f'地_{n}', always=True))
        mats[f'地_{n}'] = dict(shader='baked', tex=dict(tex=f'裂_色_{n}.png', fire_tex=f'裂_火_{n}.png'), set=dict(gain=1.0, gloss=.55, fire=.88, fire_lo=[1., .15, .03], fire_hi=[1., .55, .18], column=[.488, .045, .32 if n in '中远' else .20, .30]))
    # 碎石堆：一块块断石堆上去；裂口边上再散一些小的
    Vs, Fs, Cs, Us, m = [], [], [], [], 0
    def stone(X, Y, w, tall, sink, lamp, tone=.0036):
        nonlocal m
        V, F = sh.shard(int(q.integers(1 << 30)), w, tall, q.uniform(.15, .65), int(q.integers(9, 16)))
        base = ground_at(list(z.values()), X, Y)
        V = k.move((X, Y, base - sink), 1, q.uniform(0, 6.28), q.uniform(-.5, .5), q.uniform(-.5, .5))(V)
        P, T, N = sh.split(V, F)
        N3 = np.repeat(N, 3, 0)
        c = sh.light(P, N3, tone * q.uniform(.55, 1.5), glow=(1.9, 1.35, .80), low=(.40, .33, .26), high=(.16, .16, .165), back=(.30, .285, .28), foot=P[:, 2].min() + .1, tall=.35)
        if lamp is not None and len(lamp):
            c = c + .0028 * sh.fire(P, N3, lamp[:, :3], lamp[:, 3], .18) * [1., .62, .45]
        shine = np.clip(N3[:, 2] * .7 + N3[:, 1] * .5, 0, 1) ** 4 * q.uniform(0, 1) ** 2 * .7
        Vs.append(P); Fs.append(T + m); Cs.append(np.c_[c, shine]); Us.append(sh.flat_uv(P, N, 1.1) + q.uniform(0, 1, 2)); m += len(P)
    flames = []
    for cx, cy, a, b, tall in bn.MOUNDS:
        lamps = []
        for t in np.linspace(3.3, 6.1, 9):
            X, Y = cx + a * .96 * np.cos(t), cy + b * .96 * np.sin(t)
            if q.random() < .62:
                lamps.append((X, Y, ground_at(list(z.values()), X, Y) + .08, q.uniform(.5, 1.6)))
        lamps = np.array(lamps).reshape(-1, 4)
        far = cy > 25
        for j in range(int((34 if far else 80) * min(1.4, a * b / 2.6) + 10)):
            d, t = np.sqrt(q.random()) * 1.02, q.uniform(0, 6.28)
            big = q.random() ** 1.6
            w = (.16 + .40 * big) * (1.5 if far else 1.)
            stone(cx + a * d * np.cos(t), cy + b * d * np.sin(t), w, w * q.uniform(.6, 1.15), .06, lamps)
        for X, Y, Z, pw in lamps:
            for _ in range(int(q.integers(0, 4))):
                flames.append((X + q.normal() * .22, Y - q.uniform(0, .2), Z - .10, q.uniform(.08, .24) * (.6 + .5 * pw)))
    for cx, cy, a, b in bn.HOLES:
        for j in range(15):
            t = q.uniform(0, 6.28)
            X, Y = cx + a * 1.05 * np.cos(t) * q.uniform(.5, 1.2), cy + b * 1.05 * np.sin(t) * q.uniform(.5, 1.2)
            if abs(Y + .1) > .8:
                w = .07 + .26 * q.random() ** 2.5
                stone(X, Y, w, w * .9, .05, None, .0045)
    parts.append(dict(name='断石', mat='断石', V=np.vstack(Vs), F=np.vstack(Fs), uv=np.vstack(Us), col=np.c_[np.clip(np.vstack(Cs)[:, :3], 0, 1) ** (1 / 2.2), np.clip(np.vstack(Cs)[:, 3:], 0, 1)]))
    fl = np.array(flames)
    parts.append(dict(name='火苗', mat='火苗', **quads(fl[:, :3], fl[:, 3], np.tile([1., .7, .3, 1.], (len(fl), 1)), 1)))
    parts.append(dict(name='天边火星', mat='天边火星', **sparks_far()))
    P = np.c_[q.uniform(-34, 34, 260), q.uniform(-3.5, 26, 260), q.uniform(0, 9, 260)]
    size = .012 + .030 * q.random(260) ** 2.5
    parts.append(dict(name='近处火星', mat='近处火星', **quads(P, size, np.c_[np.tile([1., .62, .22], (260, 1)), q.uniform(.4, 1, 260)], 2)))
    parts.append(plane('远地', '远地', -.6, near=80.))
    for j, (Y, tall) in enumerate(((1.8, 1.9), (4.2, 2.3), (8.0, 2.8))):          # 人身后贴地的薄烟
        parts.append(dict(name=f'薄烟_{j}', mat='薄烟', V=np.array([(-40, Y, -.35), (40, Y, -.35), (40, Y, tall), (-40, Y, tall)], float), F=np.array([(0, 1, 2), (0, 2, 3)]), N=np.tile([0, -1., 0], (4, 1)), uv=np.zeros((4, 2))))
        put.append(dict(name=f'薄烟_{j}', always=True))
    Vh, Fh = hero(0)
    parts.append(dict(name='主角', mat='主角', V=Vh, F=Fh))
    put += [dict(name='远地', always=True), dict(name='断石'), dict(name='火苗', always=True), dict(name='天边火星', always=True), dict(name='近处火星', always=True), dict(name='主角', at=[0, 0, .02])]
    mats |= {'天': dict(shader='skyfire', tex=dict(tex='天_裂.png', fire_tex='天边火_裂.png'), set=dict(strip=[300. / 768, 440. / 768]), order=-100),
             '远地': dict(shader='farland', tex=dict(tex='海_路.png'), set=dict(tile=30., base=[.0062, .0056, .0050]), order=-1),
             '断石': dict(shader='shard', tex=dict(grain='石纹.png'), set=dict(gain=1.0, shine_col=[.055, .050, .046])),
             '薄烟': dict(shader='smoke', tex=dict(tex='桌_雾.png'), order=2), '火苗': dict(shader='flame', order=3), '天边火星': dict(shader='sparks_far', order=-50), '近处火星': dict(shader='sparks_near', order=4), '主角': dict(shader='dark')}
    spec = dict(walk=dict(cam='裂', x=[-26., 26.], pan=[-16.65, 16.65], lead=-1.5, shade=.6), camera=cam('裂'), sky='天_裂.png', haze='雾_裂.png', materials=mats, put=put, air=dict(air=[50., 420., .85, .55], low=[.20, .9, 12.6, 6.0], low_col=[.036, .030, .025]))
    write('裂', spec, {'裂.glb': parts}, ['天_裂.png', '雾_裂.png', '天边火_裂.png', '海_路.png', '石纹.png', '桌_雾.png'] + [f'裂_{c}_{n}.png' for c in '色火' for n in PART])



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
