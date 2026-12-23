"""空壳静海：打光，存给游戏。
用法：room.py [快]      存到 STAGE（默认 tools/art/godot/underground/stage）/空壳静海.bin、.json"""
import os, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack
from plan import A
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage'))
COLD, FIRE = A(.92, .985, 1.12), A(1.06, 1.0, .88)
FAR = k.unit(A(.02, 1, .13))          # 天边那座城在哪边
MATS = {
    '塔': dict(shader='solid', tex='纹_砌石', body=(.026, .0255, .027), pale=(.105, .10, .10), tile=5.0, wide=19.0, bump=2.2, bump_wide=1.6, shine=.35, gloss=18.0, wear=.8),
    '岩': dict(shader='solid', tex='纹_岩', body=(.0125, .013, .0145), pale=(.115, .118, .128), tile=1.7, wide=6.3, bump=1.9, bump_wide=1.8, shine=.95, gloss=26.0, wear=.8),
    '顶': dict(shader='solid', tex='纹_岩', body=(.060, .064, .070), pale=(.19, .20, .215), tile=47.0, wide=133.0, bump=3.2, bump_wide=2.6, shine=.1, gloss=12.0, wear=.8, gain=4.6),
    '挂': dict(shader='solid', tex='纹_岩', body=(.014, .0145, .016), pale=(.045, .047, .052), tile=4.0, wide=15.0, bump=2.0, bump_wide=1.6, shine=.5, gloss=18.0, wear=.6, gain=2.2),
    '街': dict(shader='solid', tex='纹_砌石', body=(.095, .095, .097), pale=(.26, .26, .26), tile=2.0, wide=8.0, bump=1.2, bump_wide=.6, shine=1.3, gloss=26.0, wear=.5),
    '壳': dict(shader='solid', tex='纹_壳', body=(.74, .715, .68), pale=(.50, .47, .44), tile=1.7, wide=5.0, bump=.35, bump_wide=.25, shine=.32, gloss=26.0, soft=.12, even=.10, gain=2.3, self=(1.25, 1.13, .93)),
    '幕': dict(shader='solid', tex='纹_岩', body=(.0, .0, .0), pale=(.0, .0, .0), tile=90.0, wide=190.0, bump=.0, bump_wide=.0, shine=.0, gloss=10.0, self=(.105, .128, .152)),
    '城': dict(shader='solid', tex='纹_砌石', body=(.4, .42, .46), pale=(.6, .6, .62), tile=9.0, wide=31.0, bump=.6, bump_wide=.4, shine=.0, gloss=10.0, self=(1.5, 1.62, 1.75)),
}
WHAT = [('塔', '塔'), ('远塔', '塔'), ('壳', '壳'), ('小壳', '壳'), ('顶', '顶'), ('挂', '挂'), ('幕', '幕'), ('滩', '岩'), ('石', '岩'), ('街', '街'), ('城', '城'), ('门', '街'), ('洞', '岩'), ('崖', '岩')]
ALBEDO = {'塔': (.05,) * 3, '远塔': (.05,) * 3, '壳': (.68, .66, .62), '小壳': (.68, .66, .62), '顶': (.05,) * 3, '挂': (.02,) * 3, '幕': (.05,) * 3, '滩': (.035,) * 3, '石': (.035,) * 3, '街': (.10,) * 3, '城': (.4,) * 3, '门': (.10,) * 3, '洞': (.04,) * 3, '崖': (.035,) * 3}


def sky(d):
    """四面的光：正前方天边最亮，头顶和镜头这边各有一点柔的。"""
    return COLD * (.035 + .16 * max(d[2], 0) + .13 * max(.45 * d[2] - .85 * d[1] - .25 * d[0], 0) + .55 * np.exp((d @ FAR - 1) / .10))


def main(quick=False):
    t = time.time(); P = k.load(f'{p.WORK}/海.npz'); F = np.load(f'{p.WORK}/灯.npy'); parts, lit = {}, {}
    from scipy.spatial import cKDTree
    for n, (V, G, C, _) in P.items():
        e = np.load(f'{p.WORK}/亮_{n}.npy') if os.path.exists(f'{p.WORK}/亮_{n}.npy') and n in ('壳', '小壳', '城', '幕') else None; parts[n] = l.corners(V, G, C, 38 if '壳' in n else 24 if n in ('石', '滩', '塔', '挂') else 40)
        if e is not None: lit[n] = e[cKDTree(V).query(parts[n][0])[1]]
    print('整理', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True)
    lamps = [((x, y, z + .16 * min(s, 1.2)), FIRE * 1.5 * s * s, .16 * s, 12.0 * max(s, 1)) for x, y, z, s in F]
    E = l.bake({n: v for n, v in parts.items()}, lamps, sky, ALBEDO, 100 if quick else 240, block=('顶', '壳', '小壳', '挂', '城', '幕'), off=('壳', '小壳', '城'))
    items = []
    for n, (V, G, C, N) in parts.items():
        m = next(m for q, m in WHAT if n == q or n.startswith(q + '_')); e, q, o = E[n]; d = dict(名=n, 材=m, V=V, N=N, F=G, 深浅=C, 光=e / np.pi, 向=q, 敞=o, 湿=np.clip(1 - V[:, 2] / 1.2, 0, 1) if m in '岩街' else 0.0, 块={'顶': 60.0, '塔': 40.0, '远塔': 200.0, '挂': 50.0, '小壳': 130.0, '滩': 26.0, '幕': 2000.0, '城': 200.0}.get(n, 12.0))
        if n in lit: d['亮'] = lit[n]
        if n in ('壳', '小壳'): d['深浅'] = C * (.24 + .92 * np.clip(N @ k.unit(A(.45, -.45, .85)), 0, 1))          # 上头和右边亮，左边、底下暗
        if m in '塔岩街顶': d['杂'] = l.worn(V, G, N)
        items.append(d)
    pack.save(f'{STAGE}/空壳静海', items, about(), size=16.0); print('共', round(time.time() - t, 1), 's')


def about():
    """材质、水、雾、火苗、镜头、路。"""
    F = np.load(f'{p.WORK}/灯.npy')
    lake = dict(shader='lake', wave='纹_水', shore='图_岸距_静海', puff='纹_雾', net='纹_沫网', chart=(p_.MAP[0], -p_.MAP[1], p_.MAP[2]), deep=(.0008, .0015, .0026), low=(.02, .023, .029), high=(.004, .005, .007), foam=(.17, .18, .195), use_mirror=True, rough=.030, net_on=1.0, mirror_gain=1.0)
    s = np.arange(0, p.LONG, .5); foot = p.way(s); e, v = p.view(s)
    return dict(mats=MATS, void=(.010, .012, .015), water=0.0, lake=dict(at=(10, 0, -130), size=(560, 330), mat=lake, mirror=True), flames=[(*pack.turn(f[:3]).tolist(), float(.44 + .36 * f[3])) for f in F], flame=dict(wide=1.1, glow=.10, tall=.30),
                fog=dict(low=(.066, .081, .097), high=(.0230, .0300, .0380), band=(8, 104), far=(104, 165), top=.985, pool=(.024, 1.6, 40.0, 0), pool_col=(.060, .070, .083), glow=(.074, .088, .102), glow_dir=pack.turn(FAR).tolist(), glow_wide=.05), fog_walk=dict(pool=(.020, 1.2, 14.0, 0)),
                cams={'图': dict(pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=(0, (p.HORIZON - p.H / 2) / p.W))}, way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(e).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, shift=(0, (p.HORIZON - p.H / 2) / p.W), wet=0.0),
                clouds=[dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t_, rag=.5, scale=sc, drift=(.0015, 0), upright=1.0)) for q, z, c, t_, sc in (((3.5, 322, 46), (150, 130), (.115, .126, .145), .85, (.3, .3)), ((3.5, 300, 40), (46, 84), (.30, .32, .35), .60, (.2, .2)), ((-60, 190, 9), (190, 30), (.055, .061, .072), .5, (1.0, .4)), ((70, 170, 8), (200, 26), (.050, .056, .066), .5, (1.1, .4)), ((10, 90, 3), (170, 12), (.046, .052, .062), .42, (1.4, .4)), ((-30, 52, 2), (90, 7), (.040, .045, .054), .35, (1.4, .4)), ((52, 50, 2), (90, 7), (.040, .045, .054), .35, (1.4, .4)), ((-17, 13.4, 1.5), (17, 3.4), (.066, .078, .092), .80, (.55, .3)), ((-27, 12.6, 1.9), (9, 3.6), (.060, .071, .084), .75, (.4, .3)), ((36.6, 15.2, 1.7), (13, 3.8), (.066, .078, .092), .80, (.5, .3)), ((41.5, 16.6, 2.1), (8, 4.0), (.062, .073, .086), .75, (.4, .3)))])


class p_:          # 岸线图：离水边的石头、空壳多远。盖住近处这一块
    MAP = (-36.0, -2.0, 92.0)
def chart():
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    P = k.load(f'{p.WORK}/海.npz'); n = 1024; g = np.zeros((n, n), bool)
    for q in ('滩', '石', '壳', '塔', '门', '崖_左', '崖_右'):
        V, F, *_ = P[q]; T = V[F]; a = T[..., 2].min(1) < .02; b = T[..., 2].max(1) > -.02; T = T[a & b]; w = np.random.default_rng(1).dirichlet((1, 1, 1), (len(T), 24)); X = np.einsum('nkj,njd->nkd', w, T).reshape(-1, 3); X = X[np.abs(X[:, 2]) < .06]; u = ((X[:, 0] - p_.MAP[0]) / p_.MAP[2] * n).astype(int); v = ((X[:, 1] - p_.MAP[1]) / p_.MAP[2] * n).astype(int); m = (u >= 0) & (u < n) & (v >= 0) & (v < n); g[v[m], u[m]] = True
    d = distance_transform_edt(~g) * p_.MAP[2] / n; x, y = np.meshgrid(p_.MAP[0] + (np.arange(n) + .5) / n * p_.MAP[2], p_.MAP[1] + (np.arange(n) + .5) / n * p_.MAP[2]); m = sum(np.exp(-((x - a) / r) ** 2 - ((y - b) / q) ** 2) for a, b, r, q in ((-2.6, 7.0, 3.0, 3.2), (-3.4, 11.5, 2.2, 2.4), (13.5, 19.5, 4.5, 2.0), (34.0, 11.5, 3.0, 3.0), (22.0, 13.4, 6.0, 1.2))); Image.fromarray((np.dstack([np.clip(.5 - d / 12, 0, 1), np.clip(m, 0, 1), 0 * d]) * 255 + .5).astype(np.uint8)[::-1]).save(f'{STAGE}/图_岸距_静海.png')


if __name__ == '__main__': os.makedirs(STAGE, exist_ok=True); pack.retouch(f'{STAGE}/空壳静海', about()) if '只改' in sys.argv else (chart(), main('快' in sys.argv))
