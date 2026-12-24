"""查两样东西。
用法：check.py                    查模型：人走的那条线上有没有东西伸进来、镜头和人之间有没有东西挡着、有没有悬空的碎块、有没有里外朝反的面、地上有没有洞
      check.py 图.png [图2.png..]  量主镜头出的图：各处的明度（docs/08 的 0–10）、主角走到哪儿身后有多亮、太黑和太亮的各占多少。第一列总是用户那张图"""
import os, sys, numpy as np
import plan as p
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage'))
# 各处在 1344×768 的图上圈一块：左,上,右,下
AREA = {'天_左上': (20, 20, 200, 100), '天_右上': (1240, 20, 1330, 200), '天_当中': (500, 200, 700, 300), '雾_左': (20, 440, 200, 480), '雾_当中': (480, 470, 620, 520), '壳_左片': (850, 330, 885, 400), '壳_正面上': (1030, 190, 1090, 260), '壳_正面中': (960, 300, 1060, 345), '壳_右边影子里': (1170, 300, 1225, 420), '壳_脚下右': (1100, 490, 1200, 540), '大裂口': (915, 290, 935, 330), '洞里': (870, 500, 915, 530), '灰丘': (820, 562, 1100, 582), '灰山_左': (720, 505, 770, 540), '海_远': (100, 585, 700, 605), '海_人脚下': (100, 630, 1240, 650), '海_近': (100, 670, 1240, 690), '海_更近': (150, 710, 1080, 730), '最底下': (150, 745, 1080, 765), '左下角石头': (0, 715, 45, 765), '右下大石': (1130, 715, 1200, 750)}


def light(path):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB').resize((1344, 768), Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10
def measure(paths):
    P = [light(q) for q in paths]; row = lambda n, f: print(f'{n:　<8}', *(f(a) for a in P), sep='   '); mid = lambda q: f'{np.median(q):4.2f}'; row('整张', mid); row('比0.5黑', lambda a: f'{(a < .5).mean() * 100:4.1f}%'); row('比8.8亮', lambda a: f'{(a > 8.8).mean() * 100:4.1f}%')
    for n, (x0, y0, x1, y1) in AREA.items(): row(n, lambda a: mid(a[y0:y1, x0:x1]) + f'±{a[y0:y1, x0:x1].std():3.1f}')
    for X in np.arange(-7.4, 7.41, 1.85): c = 672 + 72 * X; row(f'人在{X:+.1f}米', lambda a: mid(a[512:638, int(max(0, c - 34)):int(c + 34)]))
def clear():
    """人走的那条线：X ±7.4 米、前后 0.9 米、离地 7 米以内。"""
    import land; bad = 0
    for f in ('四周_省.npz', '针线.npz'):
        at = np.load(f'{p.WORK}/{f}')
        for n, m in land.load(f'{p.WORK}/{f}').items():
            V = m.arrays()[0]; V = V @ at[f'{n}@'][1:] + at[f'{n}@'][0] if f'{n}@' in at else V; d = V[:, 1] + p.D; X, Z = V[:, 0] / d * p.D, p.HC + (V[:, 2] - p.HC) / d * p.D
            for what, q in (('伸到人走的线上', (abs(V[:, 0]) < p.LANE[0]) & (abs(V[:, 1]) < p.LANE[1]) & (V[:, 2] > .03) & (V[:, 2] < p.LANE[2])), ('挡在人前面', (V[:, 1] < -.9) & (d > 1) & (abs(X) < 9.2) & (Z > .03) & (Z < 7))):
                if q.any(): bad += 1; print(what, n, V[q].min(0).round(2), V[q].max(0).round(2))
    print('没有东西挡' if not bad else f'{bad} 处')


def pieces():
    """{件名: (点, 三角, 每个三角属于这件里的第几小块)}，都换到场景里的位置。飘着的灰和雾本来就悬空，不算。"""
    import slim
    out = {}
    for f in ('壳_省.npz', '四周_省.npz', '针线.npz'):
        Z = np.load(f'{p.WORK}/{f}')
        for n in ['大壳'] if '壳' in f else dict.fromkeys(q.split('|')[0] for q in Z.files if '|' in q):
            if n.startswith(('飘灰', '雾')): continue
            V, F = (Z['V'], Z['T']) if n == '大壳' else (Z[f'{n}|V'], slim.tri(Z[f'{n}|Q'], Z[f'{n}|T'])); V = V @ Z[f'{n}@'][1:] + Z[f'{n}@'][0] if f'{n}@' in Z else V
            out[n] = V.astype(np.float32), F, slim.lumps(V, F)
    return out
def loose(P, reach=.08, k=26, most=40):
    """每一小块抽几十个点，往四面八方打 8 厘米的短线，碰不到别的块就是悬空。撞到自己的，从那里接着往外打。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S, g, base, lab, off, O, C, name = rs.EmbreeScene(), np.random.default_rng(0), 0, [], [0], [], [], []
    for n, (V, F, l) in P.items():
        if n == '灰地_边': l = l * 0
        TriangleMesh(S, V, F.astype(np.int32)); lab.append(l + base); off.append(off[-1] + len(F)); c = V[F].mean(1); o = np.argsort(l + g.random(len(l)) * .9, kind='stable'); st = np.searchsorted(l[o], np.arange(l.max() + 2)); low = np.lexsort((c[:, 2], l)); pick = np.concatenate([w[a:min(b, a + m)] for w, m in ((o, most), (low, 16)) for a, b in zip(st, st[1:])])          # 随便挑几十个，再加上最靠下的十几个
        O += [c[pick], V[F[pick, 0]]]; C += [l[pick] + base] * 2; name += [n] * (l.max() + 1); base += l.max() + 1
    lab, O, C, off = np.concatenate(lab), np.vstack(O).astype(np.float32), np.concatenate(C), np.array(off); hit = np.zeros(base, bool); a = np.arccos(1 - 2 * (np.arange(k) + .5) / k); b = np.pi * (1 + 5 ** .5) * np.arange(k)
    z0, z1 = np.full(base, 9e9), np.full(base, -9e9); np.minimum.at(z0, C, O[:, 2]); np.maximum.at(z1, C, O[:, 2]); tall = (z1 - z0)[C].astype(np.float32)          # 最后一条线直直朝上打一整个身子那么高：深深插在地里的，打得着地皮
    for d in [*np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1).astype(np.float32), None]:
        Q, left, live = O.copy(), np.full(len(O), reach, np.float32) if d is not None else tall.copy(), ~hit[C]; d = np.float32([0, 0, 1]) if d is None else d
        for _ in range(4):
            ix = np.flatnonzero(live)
            if not len(ix): break
            r = S.run(Q[ix], np.tile(d, (len(ix), 1)), output=1); ok = (r['geomID'] >= 0) & (r['tfar'] < left[ix]); w, t = ix[ok], r['tfar'][ok]; other = lab[off[r['geomID'][ok]] + r['primID'][ok]] != C[w]; hit[C[w[other]]] = True; w, t = w[~other], t[~other]; Q[w] += d * (t[:, None] + 1e-3); left[w] -= t + 1e-3; live[:] = False; live[w] = True; live &= (left > 0) & ~hit[C]
    bad = np.array([j for j in np.flatnonzero(~hit) if name[j] != '灰地_边'], int); print(f'悬空：{len(bad)} 块（一共 {base} 块）', {n: sum(name[j] == n for j in bad) for n in dict.fromkeys(name[j] for j in bad)}); [print('  ', name[j], '在', O[C == j].mean(0).round(1), '大小', np.ptp(O[C == j], axis=0).round(2)) for j in bad[:12]]; out = {}
    for n in dict.fromkeys(name[j] for j in bad): first = name.index(n); out[n] = [j - first for j in bad if name[j] == n]
    return out          # {件名: 哪几小块}
def flipped(P):
    """里外朝反的面：成块的看体积是不是负的，摊开的地皮看是不是朝下。"""
    import slim; bad = 0; P = dict(P)
    if '壳片断口' in P: (V, F, _), (V2, F2, _) = P.pop('壳片'), P.pop('壳片断口'); V, F = np.vstack([V, V2]), np.vstack([F, F2 + len(V)]); P['壳片连断口'] = V, F, slim.lumps(V, F)
    for n, (V, F, l) in P.items():
        m = l.max() + 1; flat = n.startswith(('灰海', '灰地', '灰山')); q = np.flatnonzero((np.bincount(l, np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2], m) if flat else slim.volume(V, F, l)) < -1e-7)
        if len(q): bad += len(q); print('  朝反了', n, len(q), '块 / 一共', m, '在', V[F[l == q[0]]].mean((0, 1)).round(1))
    print('没有朝反的面' if not bad else f'{bad} 块朝反')

def holes(P):
    """从天上每半米往下打一条线，打不着地皮的就是洞。底下垫的那张平板不算，它只兜头发丝细的缝。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene(); [TriangleMesh(S, V, F[~np.isclose(V[F][:, :, 2], -.16).all(1)].astype(np.int32)) for n, (V, F, _) in P.items() if n.startswith(('灰海', '灰地'))]; X, Y = (a.ravel() for a in np.meshgrid(np.arange(-90, 120, .5) + .013, np.arange(-70, 110, .5) + .017)); O = np.stack([X, Y, 0 * X + 80], 1).astype(np.float32); r = S.run(O, np.tile(np.float32([0, 0, -1]), (len(O), 1)), output=1); bad = r['geomID'] < 0
    print('地上没有洞' if not bad.any() else f'地上有洞：{bad.sum()} 处，在 {O[bad][:6, :2].round(1).tolist()}')


if __name__ == '__main__':
    if len(sys.argv) > 1: measure([f'{p.WORK}/concept.png', *sys.argv[1:]])
    else: clear(); P = pieces(); loose(P); flipped(P); holes(P)
