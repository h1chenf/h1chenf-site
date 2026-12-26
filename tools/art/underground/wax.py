"""蜡根的光：缝里一盏盏小灯、光从蜡里透过来、挤在一起的缝发暖、别处冷。蜡根石阶、蜡根桥共用，各间自己定灯在哪、各把根吃几成。"""
import numpy as np
import kit as k, light as l
from kit import ss, unit
from light import LUM
A = lambda *a: np.array(a, float)
COLD, PLAIN, FIRE = A(.84, .945, 1.09), A(.985, 1.0, 1.02), A(1.05, 1.0, .90)          # 照石头的冷光、照蜡的冷光、烛火
DEPTH = A(.150, .132, .108)          # 光在蜡里走这么深（米）剩三分之一；红的走得最远


def eyes(p, n):
    """走一路过来，镜头在哪、朝哪看：头一个是图上那个。"""
    e = np.linspace(p.FROM, p.TO, n); E = np.stack([np.interp(e, p.EYES[:, 0], p.EYES[:, i]) for i in range(1, 6)], -1); a, b = np.radians(E[:, 3]), np.radians(E[:, 4]); return np.vstack([p.CAM, E[:, :3]]), np.vstack([[0, 1, 0], np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], -1)])
def seen(P, walls, E, L):
    """石壁上每一处，走一路过来看得见它的时候离得最近是几米；一路都看不见的给 99。返回一个函数：点 → 米。"""
    from scipy.spatial import cKDTree
    S, _ = l.scene([P[n][:2] for n in P if not n.startswith('根')]); X = np.vstack([P[n][0] for n in walls]); far = np.full(len(X), 99.0)
    for q, d in zip(E, L): v = X - q; r = np.linalg.norm(v, axis=1); s = np.nonzero((r < far) & ((v / r[:, None]) @ d > .69))[0]; h = S.run(np.repeat(q[None], len(s), 0).astype(np.float32), (v[s] / r[s, None]).astype(np.float32), dists=(r[s] - .45).astype(np.float32), query='OCCLUDED'); s = s[h < 0]; far[s] = r[s]
    T = cKDTree(X); return lambda m: far[T.query(m, 3)[1]].min(1)
def gaps(parts, S, have, seams, g):
    """蜡根和蜡根之间最深的缝里再各放一盏小灯，隔得密、每盏很弱，不会一团团的。seams：[(哪一把, 隔几米一盏, 多亮, 照多远, 最多几盏)]。"""
    D = l.ball(48).astype(np.float32); out = []; have = list(have)
    for n, step, s, far, most in seams:
        V, F, C, N = parts[n]; i = g.choice(len(V), min(20000, len(V)), False); O = (V[i] + N[i] * .05).astype(np.float32); a = np.zeros(len(i)); w = np.zeros(len(i)); took = 0
        for d in D: c = N[i] @ d; h = S.run(O, np.broadcast_to(d, O.shape).copy(), output=1); a += np.where(c > .02, c * np.clip(np.where(h['primID'] >= 0, h['tfar'], 9.0) / .8, 0, 1), 0); w += np.maximum(c, 0)
        a /= w
        for q in np.argsort(a + g.random(len(i)) * .05):
            if took >= most or a[q] > .42: break
            x = V[i[q]] + N[i[q]] * .07
            if a[q] < .06 or min(np.linalg.norm(np.array(have) - x, axis=1)) < step: continue
            have.append(x); out.append((x, FIRE * s * (.6 + .8 * g.random()), .13, far)); took += 1
    return out
def through(P, N, wax, W, sign):
    """灯在蜡后头：一路上在蜡里走多厚就暗多少。交给 light.shine 用。wax：哪些点是蜡；W、sign：只有蜡的场景。"""
    def f(j, s, u, r, c, fall):
        b = np.nonzero(wax[s])[0]; X = np.zeros((len(s), 3), np.float32)
        if len(b): q = s[b]; d = l.thick(P[q] - N[q] * .006, u[b], r[b], W, sign); X[b] = (fall[b] * (.35 + .65 * ss(.5, -.4, c[b])))[:, None] * np.exp(-d[:, None] / DEPTH)
        return X
    return f
def melted(V, F, e, L, X, tight, sky, glow=1.0, spread=3, lit=.5):
    """一把根上的光合起来：四面来的 e、灯和主光照的 L、透过来的 X、每个点有多挤 tight。返回 (e, L)。
    透出来的光只偏一点点暖；弱的压下去，缝边上才跳得出来；缝里最亮，再顺着蜡往两边化开二十来厘米（spread 抹几回）。挤在一起的缝里照不进天光，越深越暗、越偏黄。lit：缝里的火有多旺，一段亮一段黑。"""
    T = X * .80; T = T * .45 + (T @ LUM)[:, None] * .55; a = T @ LUM; T = T * (a / (a + .8))[:, None]; v = l.soften(V, F, tight, 1)[:, 0]; w = (.03 + 1.9 * ss(.30, .85, v))[:, None] * glow
    T = l.soften(V, F, l.soften(V, F, T, 2) * w, spread, .25); L = l.soften(V, F, L, 2)
    e = l.soften(V, F, e, 2) * sky * (1 - .78 * ss(.10, .60, v))[:, None] * np.exp(-A(0, .10, .30) * ss(.15, .7, v)[:, None]); L = L * (1 - .72 * ss(.22, .85, v))[:, None] + T
    g = ss(.42, .80, v) * ss(.10, .62, k.fbm(V * 1.15, 171, 2)); return e, L + FIRE * (6.5 * l.soften(V, F, g, 1) ** 1.3 + 4.5 * l.soften(V, F, g, 6)) * lit
def ridged(V, C, x, how):
    """石壁：脊发白，沟里全黑，亮的一片一片地跳出来，不是一整面均匀的灰。how：凿它的时候用的那几个数。返回 (深浅, 光)。"""
    v = k.ridges(V, how[4], *how[:3]); C = C * (.40 + .50 * ss(-.60, -.15, v) + 1.3 * ss(-.24, -.03, v)); return C, x * np.clip((x @ LUM / .12) ** .55, .12, 1.5)[:, None]
