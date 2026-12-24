"""线：从雕像的头发、肩、胳膊、手上拉出去的几百根银线，和两侧从高处垂到布山里的经线。
这座殿是一架织机：两边墙前垂着一排经线，牵着她的线像纬线一样从里头穿过去。绷着的线是亮的，断了的垂着、发暗。
每一股从她身上哪一处出来、往图上哪一点去，是照着图一股股量的（BUNDLES）；手往下那一扇像竖琴，角度均匀地排开。"""
import math, numpy as np
import plan as p, kit as k, statue, slope, stage
from plan import A, Part
from kit import M, rng, ss, noise1, unit, tube
SC = statue.SCALE
# (哪边, 从她身上多高出来（真人米）, 往图上哪一点（像素）, 那一点多深（Y）, 几根, 到头散开多少像素, 坠多少)
BUNDLES = [
    (-1, 2.44, 176, 62, 6.6, 8, 30, .030), (-1, 2.36, 172, 108, 6.6, 7, 26, .034), (-1, 2.28, 186, 150, 8.2, 7, 26, .030), (-1, 2.17, 173, 196, 6.8, 6, 24, .026), (-1, 2.09, 200, 234, 10.0, 7, 26, .022), (-1, 2.00, 190, 286, 8.4, 5, 20, .018), (-1, 1.87, 214, 334, 12.0, 7, 26, .016), (-1, 1.75, 236, 374, 15.0, 6, 24, .014), (-1, 1.62, 262, 422, 14.0, 6, 24, .012), (-1, 1.52, 286, 470, 13.0, 6, 26, .010),
    (1, 2.42, 1188, 112, 7.4, 8, 34, .030), (1, 2.34, 1186, 166, 8.0, 7, 26, .034), (1, 2.26, 1180, 206, 9.0, 8, 26, .032), (1, 2.12, 1190, 262, 7.6, 7, 26, .026), (1, 1.98, 1186, 322, 8.0, 7, 26, .020), (1, 1.86, 1120, 354, 11.0, 6, 24, .018), (1, 1.76, 1106, 398, 12.0, 7, 26, .016), (1, 1.66, 1010, 424, 16.0, 6, 24, .014), (1, 1.57, 905, 454, 20.0, 7, 26, .012), (1, 1.49, 835, 498, 21.0, 6, 26, .010)]


SLIM = 1.0                                     # 线有多粗，几成
def line(a, b, sag, r, n=18, seed=0):
    """a 到 b 一根线，中间坠下去 sag 米。"""
    t = np.linspace(0, 1, n); P = a + (b - a) * t[:, None]; P[:, 2] -= 4 * sag * t * (1 - t)
    if SLIM < 1:                                                                                                          # 脸前那一幕：从台子前头横过去的线不要，会挡着人
        Q = k.curve(P, 80); F = stage.FACE; d = Q - F
        if ((np.abs(d[:, 0]) < 3.9) & (d[:, 1] < .1) & (d[:, 1] > -4.5) & (d[:, 2] > -.8) & (d[:, 2] < 2.6)).any(): return M()
    return tube(P, r * SLIM * (1 + .2 * noise1(t * 3, seed)), 4)


class Skin:
    """雕像的表面：从外头往里打一根线，落在她身上哪一点。"""
    def __init__(s):
        import trimesh; b, g, s.B = statue.shape(); m = M().put(b, statue.place).put(g, statue.place); V, Q, T, _ = m.arrays(); F = np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T; s.m = trimesh.Trimesh(V, F, process=False)
    def hit(s, o, d):
        L, i, _ = s.m.ray.intersects_location(np.asarray(o, float).reshape(-1, 3), np.asarray(d, float).reshape(-1, 3), multiple_hits=False); out = np.full((len(np.reshape(o, (-1, 3))), 3), np.nan); out[i] = L; return out
    def out(s, z, a):
        """身子高 z（米，殿里的）处朝 a 方向（从正前往右量）最靠外的那一点。"""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float)); d = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); c = np.stack([0 * a + p.S[0], 0 * a + p.S[1], z], -1); return s.hit(c + d * 6, -d)


def warp(g):
    """两边垂着的经线：[(x, y, 底, 顶)]。右边的拴在窗台线脚上，不挡窗。"""
    out = []
    for side, C, n in (('左', A((-9.6, 6.7), (-10.2, 8.0), (-10.9, 11.0), (-11.8, 14.5), (-12.6, 18.0), (-12.9, 21.5)), 50), ('右', A((10.6, 7.0), (10.4, 8.6), (9.9, 11.0), (9.3, 13.6), (8.7, 16.5), (8.0, 19.6), (7.2, 23.0), (6.0, 26.5)), 62)):
        q = k.curve(np.c_[C, 0 * C[:, 0]], 200)[:, :2]; u = np.sort(np.clip(g.beta(1.0, 1.35, n), 0, 1)); hi = lambda y: 27.0 if side == '左' else 14.6 if y > 9.4 else 24.0
        for i in u: x, y = q[int(i * 199)] + g.normal(0, .16, 2); out.append((x, y, max(0, float(slope.height(A(x), A(y), side)[0])), hi(y)))
        for x, y, top, w in slope.SPIRES[side]: out.append((x, y, top - .6, hi(y)))
    return out


def rib(c, s):
    """拱肋底下的一点：从壁柱 c 起，走到殿心的几成。"""
    E = p.BOSS if c[1] > p.BOSS[1] else A(p.AXIS, c[1]); return np.r_[c + (E - c) * s, p.ZCAP + (p.RIDGE - p.ZCAP) * (1 - (1 - s) ** 2.37) ** .56 - .33]


def far(a):
    """从雕像往 a 方向走多远穿进后殿的墙。"""
    C = p.columns(); d = np.stack([np.sin(a), -np.cos(a)], 1); out = np.full(len(d), 14.)
    for P, Q in zip(C[:-1], C[1:]):
        e = Q - P; w = P - p.S[:2]; den = d[:, 0] * e[1] - d[:, 1] * e[0]; den = np.where(np.abs(den) < 1e-9, 1e-9, den); t = (w[0] * e[1] - w[1] * e[0]) / den; u = (w[0] * d[:, 1] - w[1] * d[:, 0]) / den; ok = (t > 0) & (u >= 0) & (u <= 1); out = np.where(ok, t + 1.2, out)
    return out


def _parts(K):
    g = rng(3); taut, dead, net, wrap = M(), M(), M(), M(); W = warp(g); H = p.TALL; S = p.S
    for x, y, z0, z1 in W: net.put(line(A(x, y, z1), A(x, y, z0), 0, g.uniform(.007, .012), 6))
    def pull(z, a, T, sag, r=(.0085, .0135), fat=.12):
        """从她身上 z 高、朝 a 的地方，一根根拉到 T。"""
        for i, (o, b) in enumerate(zip(K.out(np.asarray(z, float), np.asarray(a, float)), T)):
            if o[0] == o[0]: L = np.linalg.norm(b - o); taut.put(line(o - unit(b - o) * .06, b, sag * L * g.uniform(.6, 1.35), g.uniform(*r) * (1.7 if g.random() < fat else 1), 20 if L > 6 else 12, i))
    n = 64; a = g.uniform(0, math.tau, n); q = np.sqrt(g.random(n)); T = np.stack([p.BOSS[0] + 1.35 * q * np.sin(a) - .1, p.BOSS[1] + .8 + .9 * q * np.cos(a), 0 * a + p.RIDGE - .9], 1); O = np.stack([S[0] - .1 + .74 * q * np.sin(a), S[1] + .35 + .55 * q * np.cos(a), 0 * a + H + 1.0], 1); X = K.hit(O, np.tile([0, 0, -1.], (n, 1))); [taut.put(line(o - A(0, 0, .04), t, 0, g.uniform(.009, .015), 8)) for o, t in zip(X, T) if o[2] > H - .62]      # 头顶一束，直直吊到拱顶那一点
    for j, c in enumerate(p.columns()):                                                                                  # 从头发拉到每根拱肋上，一肋一小股
        d = unit(c - S); a0 = math.atan2(d[0], -d[1]); front = c[1] < 20; m = 7 if front else 5; s0 = g.uniform(.16, .60); T = [rib(c, np.clip(s0 + .013 * e, .02, .9)) for e in range(m)]; pull(SC * np.linspace(2.42, 2.55, m), a0 + np.linspace(-.35, .35, m), T, .008)
    for sg, h, x, y, Y, m, sp, sag in BUNDLES:                                                                           # 两边一股股拉进经线里，到头散开，各拴一根
        e = np.linspace(-.5, .5, m); e = e + g.normal(0, .06, m); T = [p.world(x + sg * g.uniform(-3, 16), y + sp * q, Y + g.uniform(-.8, 1.6)) for q in e]; pull(SC * (h - .035 * e + g.normal(0, .006, m)), sg * (1.32 + g.normal(0, .22, m)), T, sag)
        for q in e[::2]: a_ = p.world(x + sg * 14, y + sp * q, Y); b_ = a_ + A(sg * g.uniform(.3, 1.6), g.uniform(-.4, 1.2), g.uniform(-.1, .1)); net.put(line(a_, b_, .01, .008, 4))
    for sg, m in ((-1, 46), (1, 58)):                                                                                    # 手往下：像竖琴，角度从几乎竖直排到斜斜的，落在她四周的地上和布山脚
        u = np.linspace(0, 1, m); u = u + .30 * np.sin(u * math.tau * 7) / m; th = np.radians(77 - 50 * u); h = 1.22 + .26 * u; z0 = SC * h; x = (z0 - p.STEP_H) / np.tan(th) + 1.5; Y = S[1] + 7.5 - 12.5 * u ** 1.1 + g.normal(0, .5, m); T = np.stack([S[0] + sg * x, Y, 0 * x + p.STEP_H], 1); T[:, 2] = np.where(Y < p.STEP_Y, .02, T[:, 2]); T[:, 2] = np.maximum(T[:, 2], slope.height(T[:, 0], T[:, 1], '左' if sg < 0 else '右')); pull(z0 + g.normal(0, .05, m), sg * (1.35 - .5 * u) + g.normal(0, .06, m), T, .004, (.008, .012))
    for o, sg in statue.HOOKS: o = statue.place(o[None])[0]; y = p.px(o)[1]; b = p.world((1187 if sg > 0 else 174) + sg * g.uniform(-3, 16), y + g.uniform(-60, 55), 7.4 + g.uniform(-.6, 1.6)); taut.put(line(o, b, .012 * np.linalg.norm(b - o), g.uniform(.009, .014), 20, 7))      # 扯着脸上碎片的
    m = 40; a = g.uniform(2.15, 4.15, m); pull(SC * g.uniform(1.4, 2.2, m), a, np.stack([*(S[:2, None] + np.stack([np.sin(a), -np.cos(a)]) * far(a)), g.uniform(8, 14, m)], 1), .012, (.008, .012))                                   # 往后墙
    for side in ('左', '右'):                                                                                            # 经线之间横着绷的短线，织了一半
        B = sorted((w for w in W if (w[0] < 0) == (side == '左')), key=lambda w: w[1])
        for i in range(46): e = int(len(B) * g.beta(1, 2.2) * .8); L = int(g.integers(3, 7)); h = g.uniform(5.2, 13.4); Q = np.array([[w[0], w[1], h + .02 * q + g.normal(0, .02)] for q, w in enumerate(B[e:e + L])]); net.put(tube(Q, g.uniform(.007, .011), 4))
    for i in range(30):                                                                                                  # 断了的：从高处垂下来，梢头打卷
        w = W[int(g.integers(0, len(W)))]; h = g.uniform(8, 14); L = g.uniform(1.5, 5); t = np.linspace(0, 1, 16); f = int(g.integers(999)); dead.put(tube(np.stack([w[0] + .25 * noise1(t * 2, f) * t + .10 * np.sin(t * 22) * ss(.75, 1, t), w[1] + .25 * noise1(t * 2, f + 5) * t + .10 * np.cos(t * 22) * ss(.75, 1, t), h - L * t], 1), .009, 4))
    for h, tilt, ph in ((1.835, .03, .3), (1.80, -.035, 1.9), (1.775, .03, .9), (1.75, -.04, 2.6), (1.725, .05, 4.0), (1.69, .10, 5.2), (1.95, .06, 2.2)):      # 缠在身上的几圈：腰上勒得最紧，一圈斜着绕过胳膊，一圈在胸下
        a = np.linspace(0, math.tau, 90); X = K.out(SC * (h + tilt * np.sin(a + ph)), a)
        for q in range(3):
            Y = X + np.stack([np.sin(a), -np.cos(a), 0 * a], 1) * .035; Y[:, 2] += .07 * (q - 1) + .03 * noise1(a * 2, q); Y = Y[~np.isnan(Y[:, 0])]
            for _ in range(3): Y[1:-1] = (Y[:-2] + Y[1:-1] * 2 + Y[2:]) / 4
            wrap.put(tube(Y, .024, 5))
    return {'线_绷着': Part('线', [(taut, '银线')]), '线_经': Part('线', [(net, '经线')]), '线_断': Part('线', [(dead, '断线')]), '线_缠身': Part('线', [(wrap, '银线')])}


def parts():
    """最后一幕镜头凑到她脸前，原来那么粗的线看着像棍子，所以同一批线再出一份细的，出图时二选一。"""
    global SLIM; K = Skin(); P = _parts(K); SLIM = .42; near = _parts(K); SLIM = 1.0; P['线_绷着_近'] = Part('脸前', near['线_绷着'].meshes); return P


if __name__ == '__main__':
    import time; t = time.time(); Q = parts(); [print(n, sum(2 * sum(map(len, m.Q)) + sum(map(len, m.T)) for m, _ in q.meshes)) for n, q in Q.items()]; print(round(time.time() - t, 1), 's')
