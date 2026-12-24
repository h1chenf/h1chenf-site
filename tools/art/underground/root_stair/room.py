"""蜡根石阶：打光，存给游戏。
用法：room.py [快]      存到 STAGE（默认 tools/art/godot/underground/stage）/蜡根石阶.bin、.json"""
import os, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack
from plan import A
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage'))
COLD, WARM = A(.95, .985, 1.07), A(1.06, 1.0, .89)
KEY = k.unit(A(.42, -.42, .86))          # 主光：从镜头右后上方照下来，冷的
SHEEN = tuple(float(x) for x in pack.turn(KEY))
ROCK = dict(shader='solid', tex='纹_岩', gain=1.0, body=(.021, .0218, .024), pale=(.13, .134, .146), tile=2.7, wide=8.7, bump=1.05, bump_wide=1.5, shine=.7, gloss=17.0, wear=1.0, sheen=SHEEN + (.28,))
MATS = {
    '岩': ROCK,
    '岩剖': dict(ROCK, cuttable=1.0, cut_deep=20.0),
    '阶': dict(shader='solid', tex='纹_岩', gain=1.0, body=(.040, .0415, .045), pale=(.21, .215, .23), tile=1.7, wide=4.9, bump=1.5, bump_wide=1.2, shine=1.0, gloss=30.0, wear=.9, sheen=SHEEN + (1.1,)),
    '蜡': dict(shader='solid', tex='纹_蜡', along='纹_根', grain=.05, body=(.62, .578, .492), pale=(.76, .72, .635), tile=.62, wide=2.3, bump=.16, bump_wide=.75, shine=.7, gloss=85.0, soft=.20, even=.15, wear=1.3, limb=.62, gain=.92, self=(1.5, 1.34, 1.04), sheen=SHEEN + (2.0,), coat=2.0),
    '门': dict(shader='solid', tex='纹_砌石', gain=1.0, body=(.05, .05, .052), pale=(.17, .17, .175), tile=1.4, wide=6.0, bump=1.2, bump_wide=.8, shine=.8, gloss=24.0, wear=.8),
}
MATS['地'] = dict(MATS['阶'], body=(.031, .0322, .035), pale=(.15, .155, .168), tile=2.1, wide=6.5, bump=.62, bump_wide=.42, shine=.62, gloss=26.0, wear=.75, sheen=SHEEN + (.75,))
MATS['蜡剖'] = dict(MATS['蜡'], cuttable=1.0, cut_deep=20.0)
MATS['蜡远'] = dict(MATS['蜡'], gain=2.6); MATS['蜡远剖'] = dict(MATS['蜡远'], cuttable=1.0, cut_deep=20.0)          # 图上最里头的那几处比照到的光亮
WHAT = [('根_柱', '蜡剖'), ('根_右', '蜡远剖'), ('根_里', '蜡远'), ('根', '蜡'), ('柱', '岩剖'), ('崖_右', '岩剖'), ('阶', '阶'), ('地', '地'), ('门', '门'), ('', '岩')]
ALBEDO = {'根': (.60, .57, .50), '阶': (.03,) * 3, '崖': (.025,) * 3, '柱': (.025,) * 3, '地': (.03,) * 3, '深': (.025,) * 3, '壁': (.025,) * 3, '碎': (.03,) * 3, '门': (.08,) * 3, '洞': (.03,) * 3}

def sky(d): return COLD * (.042 + 2.0 * np.exp((d @ KEY - 1) / .09) + .05 * max(d[2], 0) + .42 * np.exp((d @ k.unit(A(-.45, .62, .62)) - 1) / .14))


def main(quick=False):
    t = time.time(); P = k.load(f'{p.WORK}/根.npz'); G = np.load(f'{p.WORK}/灯.npy'); parts = {}
    near = lambda m: np.interp(np.linalg.norm(m - p.CAM, axis=1), [6, 10, 16], [.12, .24, 1.2])          # 台阶的大面切细，不然蜡底下那一个黑点会拖黑半块石头
    for n, (V, F, C, _) in P.items():
        if n == '阶': V, F, C = l.refine(V, F, C, near)
        parts[n] = l.corners(V, F, C, 75 if n.startswith('根') else 26)
    print('整理', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True)
    grain = {n: v[2][:, 1:3] for n, v in parts.items() if v[2].ndim > 1}; seep = {n: v[2][:, 3] for n, v in parts.items() if v[2].ndim > 1 and v[2].shape[1] > 3}; parts = {n: (V, F, C[:, 0] if C.ndim > 1 else C, N) for n, (V, F, C, N) in parts.items()}
    lamps = [((x, y, z), WARM * LAMP * s, .09, far) for x, y, z, s, far in G]
    E = l.bake(parts, lamps, sky, ALBEDO, 100 if quick else 240, block=('崖',)); items = []
    for n, (V, F, C, N) in parts.items():
        m = next(m for q, m in WHAT if n.startswith(q)); e, q, o = l.unbury(V, *E[n], *((.24, .8, .75) if n == '根_大' else ())) if n.startswith(('根', '阶', '地', '碎')) else E[n]; d = dict(名=n, 材=m, V=V, N=N, F=F, 深浅=C, 光=e / np.pi, 向=q, 敞=o, 湿=.55 if m == '蜡' else .4, 块=14.0 if n.startswith(('崖', '深')) else 8.0, 杂=l.worn(V, F, N), 纹=grain.get(n), 亮=seep.get(n, 0.0))
        items.append(d)
    pack.save(f'{STAGE}/蜡根石阶', items, about(), size=10.0); print('共', round(time.time() - t, 1), 's')


def about():
    """材质、雾、镜头、路。"""
    s = np.arange(p.FROM, p.TO + .01, .5); foot = p.bend(s, 0 * s); foot[:, 2] = p.tread(s); from scipy.interpolate import PchipInterpolator; E_ = PchipInterpolator(p.EYES[:, 0], p.EYES[:, 1:])(s); a, b = np.radians(E_[:, 3]), np.radians(E_[:, 4]); v = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1); shift = (0, (p.HORIZON - p.H / 2) / p.W)
    puffs = [((-1.2, 30, 5.5), (15, 9), (.030, .035, .042), .60, (.6, .4)), ((6.2, 26, 1.0), (15, 9), (.034, .040, .048), .70, (.6, .4)), ((6.0, 31, 9.5), (13, 13), (.030, .036, .043), .55, (.5, .5)), ((3.6, 17.5, -2.6), (16, 5), (.026, .031, .037), .75, (.7, .3)), ((12.5, 36.9, 6.6), (13, 5.4), (.040, .046, .054), .55, (.6, .3)), ((2.0, 36.5, 7.4), (20, 5), (.040, .046, .054), .55, (.9, .3)), ((-6.6, 33.6, 7.6), (7, 5), (.036, .042, .049), .5, (.4, .3))]
    return dict(mats=MATS, void=(.006, .0072, .009), flames=[], flame=dict(wide=1.0, glow=.1, tall=.3), fog=dict(low=(.050, .059, .070), high=(.034, .040, .048), band=(-4, 16), far=(11, 22), top=.96), mats_walk={'岩': dict(gain=1.5), '岩剖': dict(gain=1.5), '阶': dict(gain=1.8), '门': dict(gain=1.6), '蜡远': dict(gain=1.35), '蜡远剖': dict(gain=1.35)}, fog_walk=dict(low=(.082, .095, .110), high=(.072, .083, .096), band=(0, 20), far=(8.8, 3.3), top=.90),
                cams={'图': dict(hero=False, **pack.lens(p.CAM, A(1, 0, 0), A(0, 0, -1), A(0, 1, 0), p.F, (p.W, p.H)), shift=shift)}, way=dict(step=.5, foot=pack.turn(foot).round(4).tolist(), eye=pack.turn(E_[:, :3]).round(4).tolist(), look=pack.turn(v).round(5).tolist(), lens=p.F / p.W, shift=shift, cut=np.clip(E_[:, 5], 0, 1).round(3).tolist()),
                clouds=[dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t_, rag=.6, scale=sc, drift=(.002, .001), upright=1.0)) for q, z, c, t_, sc in puffs])
LAMP = .52


if __name__ == '__main__': os.makedirs(STAGE, exist_ok=True); pack.retouch(f'{STAGE}/蜡根石阶', about()) if '只改' in sys.argv else main('快' in sys.argv)
