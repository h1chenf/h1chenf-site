"""针尖栈道：把崖、路、岸、白针拼起来，打光，存给游戏。
用法：room.py [快|只改]      快：光算得粗一点，试看用；只改：光不重算，只换材质、雾、镜头。存到 STAGE（默认 tools/art/godot/underground/stage）/针尖栈道.bin、.json"""
import os, sys, time, numpy as np
import plan as p
import kit as k, light as l, pack
from plan import A
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage'))
COLD, FIRE = A(.93, .985, 1.10), A(1.08, 1.0, .87)          # 天光、烛光的颜色
KEY = k.unit(A(.10, .42, .90))          # 洞顶漏下来的那一片亮从哪边来

# 材质：底色、发白的棱、细纹一铺几米、湿光
MATS = {
    '崖': dict(shader='solid', gain=1.0, tex='纹_岩', body=(.040, .041, .046), pale=(.17, .172, .178), tile=3.4, wide=15.0, bump=1.5, bump_wide=1.6, shine=.55, gloss=20.0, wear=.85),
    '岸': dict(shader='solid', gain=1.0, tex='纹_岩', body=(.046, .048, .054), pale=(.17, .175, .185), tile=3.0, wide=12.0, bump=1.2, bump_wide=.8, shine=.6, gloss=24.0, wear=.7),
    '石': dict(shader='solid', gain=1.0, tex='纹_砌石', body=(.135, .133, .130), pale=(.34, .335, .32), tile=2.0, wide=9.0, bump=1.0, bump_wide=.5, shine=.45, gloss=28.0, wear=.6),
    '地': dict(shader='solid', gain=1.0, tex='纹_砌石', body=(.150, .148, .145), pale=(.34, .335, .325), tile=2.0, wide=8.0, bump=1.3, bump_wide=.7, shine=1.0, gloss=26.0, wear=.5),
    '铁': dict(shader='solid', tex='纹_砌石', body=(.030, .030, .032), pale=(.09, .09, .09), tile=.8, wide=5.0, bump=.6, bump_wide=.2, shine=.9, gloss=30.0),
    '蜡': dict(shader='solid', tex='纹_蜡', body=(.66, .62, .55), pale=(.80, .77, .70), tile=1.0, wide=4.0, bump=.5, bump_wide=.2, shine=.5, gloss=40.0, soft=.5, self=(.55, .42, .26)),
    '针': dict(shader='solid', gain=1.0, tex='纹_针', body=(.78, .775, .79), pale=(.13, .13, .15), tile=4.2, wide=11.0, bump=.3, bump_wide=.2, shine=.0, gloss=20.0, even=.55),
}
MATS['崖剖'] = dict(MATS['崖'], cuttable=1.0, cut_deep=20.0)          # 走在台阶上时挡在镜头和人当中的那面，剖开
for _m, _o in (('门崖', '崖'), ('门岸', '岸'), ('门石', '石'), ('门地', '地'), ('门铁', '铁'), ('门蜡', '蜡')): MATS[_m] = dict(MATS[_o], cuttable=1.0, cut_deep=20.0, cut_back=-1.2, gate=1.0)          # 平台上那座拱门和门里的楼梯：镜头从它里头穿过去，也剖开，等它出了画面再放回来
WHAT = [('岸_门边石', '门岸'), ('路_门石', '门石'), ('路_门地', '门地'), ('路_门铁', '门铁'), ('路_门洞', '门崖'), ('路_门蜡', '门蜡'), ('崖_左上', '崖剖'), ('崖', '崖'), ('岸', '岸'), ('路_地', '地'), ('路_缝', '崖'), ('路_石', '石'), ('路_柱', '石'), ('路_铁', '铁'), ('路_蜡', '蜡'), ('路_洞', '崖'), ('针', '针')]
ALBEDO = {'崖': (.06, .063, .07), '岸': (.06, .063, .07), '路': (.13, .13, .125), '路_缝': (.05, .05, .05), '路_蜡': (.6, .57, .5), '路_门蜡': (.6, .57, .5), '路_铁': (.03, .03, .03), '路_门铁': (.03, .03, .03), '路_洞': (.07, .07, .072), '路_门洞': (.07, .07, .072)}


def sky(d):
    """洞顶那片天：上头暗蓝灰，偏一边亮一块。"""
    if d[2] < .02: return A(0, 0, 0)
    return COLD * (.024 + .06 * d[2] ** 2 + 1.9 * np.exp((d @ KEY - 1) / .04))


def lamps():
    F = np.load(f'{p.WORK}/烛.npy'); L = [((x, y, z + .02), FIRE * 2.5 * s, .10, 16.0) for x, y, z, s in F[:, :4]]
    return L + [((0, 0, z), COLD * w, 1.2, 130.0) for z, w in ((4, 80), (10, 160), (17, 250), (25, 320), (34, 350), (44, 350))] + [((-15.0, -47.0, 41.0), COLD * 46, 1.5, 36.0), ((-33.0, -30.0, 44.0), COLD * 26, 2.0, 34.0), ((*(p.ARCH_MID - p.ARCH_N * 2.4), p.FLOOR + 3.4), FIRE * 7, .3, 12.0)]          # 白针照出来的光；右前那块石头、路上头、拱门里头各补一点


def needle_light(V, N):
    """白针自己发的光：一面亮、一面暗，边上一道亮边。照图配的。"""
    a = np.degrees(np.arctan2(N[:, 1], N[:, 0])); e = np.interp(a, [-180, -168, -140, -95, -60, -35, 0, 30, 180], [.36, .33, .37, .56, .36, .16, .72, .45, .36]); z = V[:, 2]; return (e * (.80 + .20 * k.ss(0, 26, z)))[:, None] * A(.97, .985, 1.0)


def mood(n, V):
    """照图再压一压、提一提：左下那面越往下越黑，远处的崖亮一点。"""
    z = V[:, 2]
    if n == '崖_左下': return .22 + .55 * k.ss(6, 24, z)
    if n == '崖_左上': return .80 + 0 * z
    return {'崖_远': 2.6, '崖_左后': 2.5, '崖_右后': 2.5, '崖_右前': 1.7}.get(n, 1.0) + 0 * z


def main(quick=False):
    t = time.time(); P = {n: v for f in ('崖', '岸', '路', '针') for n, v in k.load(f'{p.WORK}/{f}.npz').items()}; F = np.load(f'{p.WORK}/烛.npy')
    from scipy.spatial import cKDTree
    T = cKDTree(F[:, :3]); lim = lambda m: np.interp(T.query(m)[0], [.4, 1.2, 3.0, 9.0], [.32, .42, .85, 6.0]); parts = {}
    for n, (V, G, C, _) in P.items():
        if n == '路_火': continue
        if not n.startswith('针') and not quick: V, G, C = l.refine(V, G, C, lim)
        parts[n] = l.corners(V, G, C, 24 if n == '针' else 38)
    print('整理', sum(len(x[1]) for x in parts.values()), '面', sum(len(x[0]) for x in parts.values()), '点', round(time.time() - t, 1), 's', flush=True)
    E = l.bake({n: v for n, v in parts.items() if n != '针'}, lamps(), sky, ALBEDO, 120 if quick else 260, block=('路_蜡', '路_铁', '路_门蜡', '路_门铁'))
    items = []
    for n, (V, G, C, N) in parts.items():
        m = next(m for q, m in WHAT if n.startswith(q)); d = dict(名=n, 材=m, V=V, N=N, F=G, 深浅=C)
        if n == '针': d.update(光=needle_light(V, N))
        else:
            e, q, o = E[n]; d.update(光=e / np.pi * mood(n, V)[:, None], 向=q, 敞=o, 湿=np.clip(1 - V[:, 2] / 6, 0, 1) if n[0] in '崖岸' else .35)
            if m[-1] in '崖剖岸石地': d['杂'] = l.worn(V, G, N)
            if m[-1] == '蜡': r = T.query(V)[0]; d.update(亮=np.exp(-r / .10))          # 烛头上透着火
        items.append(d)
    pack.save(f'{STAGE}/针尖栈道', items, about()); print('共', round(time.time() - t, 1), 's')


def about():
    """材质、水、雾、火苗、镜头、路。"""
    from shore import MAP; F = np.load(f'{p.WORK}/烛.npy')
    lake = dict(shader='lake', wave='纹_水', shore='图_岸距', puff='纹_雾', chart=(MAP[0], -MAP[1], MAP[2]), deep=(.0016, .0021, .0031), low=(.0100, .0118, .0150), high=(.0022, .0027, .0036), foam=(.040, .046, .054), needle=1.0, puff_mid=(0.168, 0.788))
    meta = dict(mats=MATS, void=(.0060, .0078, .0112), lake=dict(at=(0, 0, -60), size=(320, 300), mat=lake), fog=dict(low=(.0100, .0118, .0155), high=(.0310, .0355, .0445), band=(2, 46), far=(56, 62), top=.80, pool=(0, 4.0, 25.0, 0), pool_col=(.021, .0245, .031)), void_walk=(.036, .042, .052), water=0.0,
                fog_walk=dict(low=(.036, .042, .052), high=(.046, .053, .064), far=(13, 40), top=.88, pool=(.045, 4.0, 14.0, 0), pool_col=(.046, .053, .064)),          # 跟着人走的时候湖上起雾，人是黑的，背后得亮
                mats_walk={'崖': dict(gain=2.0), '崖剖': dict(gain=2.0), '岸': dict(gain=1.8), '石': dict(gain=1.9), '地': dict(gain=2.0), '针': dict(gain=1.9)},
                flames=[(*pack.turn(f[:3] - A(0, 0, .10)).tolist(), float(f[3]), float(f[4])) for f in F], cams={'图': pack.lens(p.CAM, *p.ROT.T, p.F, (p.W, p.H))})
    meta['clouds'] = [dict(at=pack.turn(A(*q)).tolist(), size=z, mat=dict(puff='纹_雾', col=c, thick=t, rag=.5, scale=(.5, .35), drift=(.002, 0))) for q, z, c, t in (((2, 118, 34), (120, 70), (.040, .046, .058), .55), ((-34, 100, 30), (60, 60), (.034, .039, .050), .45), ((40, 112, 26), (70, 56), (.036, .041, .052), .45), ((0, 62, 8), (110, 22), (.022, .026, .033), .40))]
    import follow; meta['way'] = follow.table(); return meta


if __name__ == '__main__': pack.retouch(f'{STAGE}/针尖栈道', about()) if '只改' in sys.argv else main('快' in sys.argv)
