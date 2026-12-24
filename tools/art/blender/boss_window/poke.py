"""动起来数一数：腿有没有从布里戳出来。  python poke.py 骨架.npz [乱换几个架子]
先数几个试摆的姿势；再很快地乱换一串架子（大步、抬腿、拧腰、往后仰，0.13~0.3 秒换一个），每一帧都数。
怎么算戳出来：从腿骨当中往腿上的点看过去，要是先穿过布才到这个点，这个点就在布外头，露了多少就是它离布多远。
光看图说“没穿帮”靠不住，改过 sway.py 或者编了新招都要跑一遍。"""
import sys, time, numpy as np
import pose
from paint import embree
from sway import Cloth
LEG = ('thigh', 'shin', 'knee', 'foot', 'toe')
CLO = {'披风': 'cape', '前襟': 'tabard', '胯布_R': 'skirt_R', '胯布_L': 'skirt_L'}
class Poke:
    def __init__(self, r):
        self.r = r; own = np.repeat(np.arange(len(r.parts)), np.diff(r.off)); dom = r.wi[np.arange(len(r.wi)), r.ww.argmax(1)]; k = [r.names[i].rsplit('_', 1) for i in dom]; leg = np.array([q[0] in LEG for q in k]); self.v = np.flatnonzero(leg); self.F = {n: r.F[own[r.F[:, 0]] == r.parts.index(n)] for n in CLO}
        self.a = np.array([r.i[{'thigh': 'thigh_', 'knee': 'shin_', 'shin': 'shin_', 'foot': 'foot_', 'toe': 'foot_'}[k[i][0]]+k[i][1]] for i in self.v]); self.b = np.array([r.i[{'thigh': 'shin_', 'knee': 'foot_', 'shin': 'foot_', 'foot': 'toe_', 'toe': 'toe_'}[k[i][0]]+k[i][1]] for i in self.v]); self.part = own[self.v]
    def __call__(self, h, R, deep=.008):
        """返回 {布: (戳出来几个点, 最深多少米, 是哪几件)}。"""
        P = self.r.skin(h, R); X = P[self.v]; A, B = h[self.a], h[self.b]; ab = B-A; t = np.clip(((X-A)*ab).sum(1)/(ab*ab).sum(1), 0, 1); C = A+ab*t[:, None]; d = X-C; L = np.linalg.norm(d, axis=1); d = d/L[:, None]; o = {}
        for n, F in self.F.items():
            q = embree(P, F).run(C.astype(np.float32), d.astype(np.float32), query='DISTANCE'); m = L-q
            if (m > deep).any(): o[n] = (int((m > deep).sum()), round(float(m.max()), 3), sorted({self.r.parts[j] for j in self.part[m > deep]})[:4])
        return o
def wild(g, r):
    """随手一个架子。"""
    u = g.uniform; up = u() < .3; s = g.integers(2); f = [[u(.1, 1.15), u(.2, .4), u(-5, 20), 0, 0], [u(-1., -.1), -u(.2, .4), u(-55, 0), u(0, 34), 0]]
    if s: f = [[f[1][0], -f[1][1], -f[1][2], f[1][3], 0], [f[0][0], -f[0][1], -f[0][2], 0, 0]]
    if up: k = g.integers(2); f[k][0] = u(-.4, .9); f[k][4] = u(.2, .8); f[k][3] = u(0, 40)
    return dict(pel=[u(-.3, .4), u(-.1, .1), u(-.6, -.05)], hip=[u(-35, 35), u(-8, 12), u(-4, 4)], spine=[u(-12, 14), u(-5, 5), u(-16, 16)], foot_L=f[0], foot_R=f[1])
def main(fn, n=12):
    r = pose.Rig(fn); K = Poke(r); A = pose.poses(r); S = pose.rest(r); bad = 0
    for k in A: h, R, _ = pose.drape(r, {**S, **A[k]}); o = K(h, R); bad += bool(o); print(k, o or '没有戳出来', flush=True)
    g = np.random.default_rng(7); c = Cloth(r); a = S; per = []; t0 = time.time()
    for j in range(n):
        b = {**S, **wild(g, r), 'free': ('lance', 'shield')}; N = int(g.integers(8, 20))
        for q in range(N+6): u = min(1., (q+1)/N); h, R, _ = pose.solve(r, pose.mix(a, b, u*u*(3-2*u))); c.step(h, R); o = K(h, R); per.append((j, q, max([v[1] for v in o.values()], default=0.), o))
        a = b
    d = np.array([x[2] for x in per]); print(f'快换 {n} 个架子，{len(per)} 帧，戳出来 8 毫米以上的 {(d > 0).sum()} 帧，3 厘米以上的 {(d > .03).sum()} 帧，最深 {d.max()*100:.1f} 厘米，{time.time()-t0:.0f} 秒')
    for n in CLO: q = [x[3][n] for x in per if n in x[3] and x[3][n][1] > .03]; print('  ', n, '3 厘米以上', len(q), '帧', sorted({b for v in q for b in v[2]}))
    for x in sorted(per, key=lambda x: -x[2])[:6]:
        if x[2] > 0: print('   第', x[0], '个架子第', x[1], '帧', x[3])
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12)
