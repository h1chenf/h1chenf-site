"""蜡根桥：打光，存给游戏。
用法：room.py [快]      存到 STAGE（默认 tools/art/godot/underground/stage）/蜡根桥.bin、.json"""
import os, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack
from plan import A
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage'))
COLD, WARM = A(.95, .985, 1.07), A(1.06, 1.0, .86)
KEY = k.unit(A(.12, .20, .97))          # 主光：从正上头偏后照下来，冷的，根的上沿亮、朝人的一面暗
SHEEN = tuple(float(x) for x in pack.turn(KEY))
ROCK = dict(shader='solid', tex='纹_岩', gain=1.0, body=(.019, .0198, .022), pale=(.085, .088, .097), tile=3.4, wide=11.0, bump=.75, bump_wide=1.3, shine=.35, gloss=15.0, wear=1.0, sheen=SHEEN + (.14,))
ROOT = dict(shader='solid', tex='纹_蜡', along='纹_根', grain=1.25, body=(.60, .605, .62), pale=(.84, .845, .85), tile=.50, wide=2.1, bump=.35, bump_wide=.6, shine=.10, gloss=26.0, soft=.10, even=.0, wear=1.6, limb=.55, gain=1.5, sheen=SHEEN + (.22,), coat=.9)
MATS = {
    '岩': ROCK,
    '根': ROOT,
    '棱': dict(ROOT, body=(.62, .598, .55), pale=(.76, .74, .69), grain=.6, even=.0, shine=.3, gloss=50.0, soft=.22, limb=.50, gain=2.3, sheen=SHEEN + (.6,)),
    '道': dict(shader='solid', tex='纹_岩', gain=1.0, body=(.034, .035, .038), pale=(.17, .174, .187), tile=1.9, wide=5.3, bump=1.2, bump_wide=1.2, shine=.7, gloss=26.0, wear=.9, sheen=SHEEN + (.6,)),
    '门': dict(shader='solid', tex='纹_砌石', gain=1.0, body=(.05, .05, .052), pale=(.17, .17, .175), tile=1.4, wide=6.0, bump=1.2, bump_wide=.8, shine=.8, gloss=24.0, wear=.8),
}
MATS['瀑'] = dict(MATS['棱'], grain=.22, bump=.5)          # 蜡瀑布：圆肩膀上不要一圈圈的木纹
WHAT = [('根', '根'), ('棱_崖', '瀑'), ('棱', '棱'), ('芯', '根'), ('道', '道'), ('门', '门'), ('', '岩')]
ALBEDO = {'根': (.56, .56, .56), '棱': (.60, .59, .55), '芯': (.5, .5, .5), '崖': (.025,) * 3, '台': (.028,) * 3, '道': (.03,) * 3, '门': (.08,) * 3, '洞': (.03,) * 3}
LAMP = 1.0
def sky(d): return COLD * (.022 + 6.2 * np.exp((d @ KEY - 1) / .07) + .06 * max(d[2], 0) + .16 * np.exp((d @ k.unit(A(-.12, .80, .45)) - 1) / .10))


def main(quick=False):
    t = time.time(); P = k.load(f'{p.WORK}/桥.npz'); G = np.load(f'{p.WORK}/灯.npy'); parts = {}
    for n, (V, F, C, _) in P.items(): parts[n] = l.corners(V, F, C, 75 if n[0] in '根棱芯' else 26)
    print('整理', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True)
    grain = {n: v[2][:, 1:] for n, v in parts.items() if v[2].ndim > 1}; parts = {n: (V, F, C[:, 0] if C.ndim > 1 else C, N) for n, (V, F, C, N) in parts.items()}
    lamps = [((x, y, z), (COLD if c else WARM) * LAMP * s, .5 if c else .20, far) for x, y, z, s, far, c in G]
    E = l.bake(parts, lamps, sky, ALBEDO, 100 if quick else 240, block=('崖_远',)); items = []
    for n in ('崖_远', '崖_远左', '崖_远右'): e, q, o = E[n]; b = e.max(1); E[n] = (e * np.minimum(1, np.percentile(b, 90) * 1.15 / np.maximum(b, 1e-6))[:, None], q, o)          # 远处的崖别有一小片一小片反光的
    for n, (V, F, C, N) in parts.items():
        m = next(m for q, m in WHAT if n.startswith(q)); e, q, o = l.unbury(V, *E[n]) if n[0] in '根棱' else E[n]
        items.append(dict(名=n, 材=m, V=V, N=N, F=F, 深浅=C, 光=e / np.pi, 向=q, 敞=o, 湿=.3 if m == '根' else .5, 块=14.0 if n.startswith(('崖', '台')) else 9.0, 杂=l.worn(V, F, N), 纹=grain.get(n)))
    pack.save(f'{STAGE}/蜡根桥', items, about(), size=10.0); print('共', round(time.time() - t, 1), 's')


def about():
    """材质、雾、镜头、路。"""
    s = np.arange(p.FROM, p.TO + .01, .5); foot = p.mid(s); foot[:, 2] = p.tread(foot[:, 0]); from scipy.interpolate import PchipInterpolator; E_ = PchipInterpolator(p.EYES[:, 0], p.EYES[:, 1:])(s); a, b = np.radians(E_[:, 3]), np.radians(E_[:, 4]); v = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1); shift = (0, (p.HORIZON - p.H / 2) / p.W)
    puffs = [((-4.4, 72, 14), (8, 34), (.046, .067, .083), .85, (.3, .5)), ((-7.0, 60, -2), (18, 10), (.017, .023, .030), .7, (.5, .4)), ((-14.2, 25.2, -11.2), (9.5, 11), (.084, .097, .117), 1.0, (.45, .5)), ((-9.6, 26.4, -14.6), (12, 6.5), (.060, .070, .086), .95, (.5, .5)), ((-6.0, 35, -15), (20, 9), (.042, .051, .064), .95, (.6, .4)), ((4, 42, -9), (26, 11), (.014, .0195, .027), .70, (.6, .4)), ((16.4, 20.2, -6.8), (3.6, 5.6), (.062, .066, .074), .85, (.6, .6)), ((-9.0, 26.8, .8), (8, 4.0), (.036, .040, .046), .45, (.6, .5)), ((-15.0, 26.6, 4.2), (4, 3.0), (.045, .046, .048), .40, (.6, .5)), ((4.5, 27.8, 1.2), (12, 4.2), (.026, .031, .038), .45, (.6, .5))]
    return dict(mats=MATS, void=(.0105, .0145, .0195), void_walk=(.050, .058, .068), flames=[], flame=dict(wide=1.0, glow=.1, tall=.3), fog=dict(low=(.0105, .0145, .0195), high=(.015, .0205, .0265), band=(-14, 12), far=(27, 26), top=.97), fog_walk=dict(low=(.050, .058, .069), high=(.056, .065, .077), band=(-8, 12), far=(9.6, 3.6), top=.84), mats_walk={'岩': dict(gain=1.8), '道': dict(gain=1.8), '门': dict(gain=1.4)},
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=shift)}, way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(E_[:, :3]).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, shift=(0, 0), cut=np.clip(E_[:, 5], 0, 1).round(3).tolist()),
                clouds=[dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t_, rag=.6, scale=sc, drift=(.002, .001), upright=1.0)) for q, z, c, t_, sc in puffs])


if __name__ == '__main__': os.makedirs(STAGE, exist_ok=True); pack.retouch(f'{STAGE}/蜡根桥', about()) if '只改' in sys.argv else main('快' in sys.argv)
