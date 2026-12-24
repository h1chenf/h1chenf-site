"""数一数腿有没有从布里戳出来。check.py w|m [换架子的次数]   要设 TAILOR。
先数四个架子，再快速换一串乱七八糟的架子（大步、抬腿、拧腰、往后仰），每一帧都数腿和布有多少对三角面交叉；全是 0 才算过。"""
import sys, time, numpy as np
import bpy      # noqa: F401  先导入它才有 mathutils
from mathutils.bvhtree import BVHTree
from pose import *
from poses import W_, M_


def faces(B):
    """腿和鞋的面、布的面（布最上头一截本来就贴着胯，不算）。"""
    L = B.L.astype(str); F = B.z['F']; clo = np.char.startswith(L, '裙') | np.char.startswith(L, '摆'); dom = B.wi[np.arange(len(B.wi)), B.ww.argmax(1)]; leg = np.isin(dom, [B.i[n+s] for n in ('thigh_', 'shin_', 'foot_', 'toe_') for s in 'LR']) & ~clo; row = np.zeros(len(B.H))
    for k in ('skL', 'skR'):
        for j, r in enumerate(B.grid[k]): row[r] = j
    r = (B.ww*row[B.wi]).sum(1); return F[leg[F].all(1)], F[clo[F].all(1) & (r[F].min(1) > 1.2)]


def cross(B, fl, fc, h, R):
    V = B.skin(h, R)[0].tolist(); a, b = (BVHTree.FromPolygons(V, f.tolist()) for f in (fl, fc)); return len(a.overlap(b))


def wild(rng, who):
    """随手一个架子：胯的高低、前后左右拧、两只脚踩哪、抬不抬。"""
    g = lambda a, b: rng.uniform(a, b); w = .10 if who == 'w' else .18; up = rng.random() < .35; s = rng.integers(2); f = [(g(.1, .7), g(w, w+.15), 0, g(0, 25), 0), (g(-.75, -.1), -g(w, w+.15), 0, g(-30, 0), g(5, 35))]; f = f if s else [(b[0], -b[1], b[2], -b[3], b[4]) for b in f[::-1]]
    if up: k = rng.integers(2); q = list(f[k]); q[0] = g(-.6, .8); q[2] = g(.15, .6); q[4] = g(0, 50); f[k] = tuple(q)
    top = 1.44 if who == 'w' else 1.47; return dict(root=(0, 0, g(top-.36, top-.03)), yaw=g(-25, 25), hips=(g(-8, 8), g(-22, 16), 0), spine=(g(-8, 8), g(-18, 12), g(-12, 12)), chest=(0, g(-12, 12), g(-20, 20)), head=(0, 0, g(-20, 20)), LF=f[0], RF=f[1])


def main(who, n=12):
    B = Body(who, 256); fc = faces(B); bad = 0
    for k, S in (W_ if who == 'w' else M_).items(): h, R = run(B, S); c = cross(B, *fc, h, R); bad += c > 0; print(who, k, '交叉', c, flush=True)
    rng = np.random.default_rng(7); C = B.cloth(); S = wild(rng, who); A = rest(B, S); per = []; t0 = time.time()
    for j in range(n):
        N = int(rng.integers(8, 20))      # 换一个架子只用 8~19 帧（0.13~0.3 秒）
        for k in range(N+6): u = min(1., (k+1)/N); loc, root = B.solve(mix(A, S, u*u*(3-2*u))); h, R = B.fk(loc, root); C.step(h, R); per.append(cross(B, *fc, h, R))
        A, S = S, wild(rng, who)
    per = np.array(per); print(who, '快换', n, '个架子共', len(per), '帧，有交叉的', int((per > 0).sum()), '帧，最多', per.max(), '对', round(time.time()-t0, 1), '秒'); print('  哪几帧', np.flatnonzero(per > 0)[:60].tolist()); return bad == 0 and not per.any()


if __name__ == '__main__': sys.exit(0 if main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12) else 1)
