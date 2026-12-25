"""云上风廊：把每一件搭成网格，存到 WORK/件/名字.npz。四核一起搭。
用法：build.py [墙 地 …]     不写就全搭；写了只搭名字以这些开头的"""
import os
os.environ.setdefault('OMP_NUM_THREADS', '1')          # 四个进程各用一个核，不然互相抢
import multiprocessing as mp, sys, time, numpy as np
import plan as p, kit as k, light as l, lace, ribs, walk, candle, thread
from kit import unit
BOX = f'{p.WORK}/件'


def smooth(V, F, UV=None, angle=40):
    """棱上的点拆开。返回 (点, 面, 朝向, 纹)。"""
    C = np.zeros((len(V), 3)) if UV is None else np.c_[np.zeros(len(V)), UV]; V, F, C, N = l.corners(V, F, C, angle); return V, F, N, C[:, 1:]
def mesh(m, angle=40): V, F, _ = m.tris(); return smooth(V, F, None, angle)
def threads(m):
    """线：棱不拆开，朝向从中线往外；纹的横坐标记这根线多粗。"""
    V, F, K = m.tris(); N = k.normals(V, F); _, i = np.unique(V.round(5), axis=0, return_inverse=True); i = i.ravel(); N = unit(np.stack([np.bincount(i, N[:, j]) for j in range(3)], 1))[i]; return V, F, N, np.c_[K, 0 * K]          # 一圈首尾那两列点叠在一处，朝向也得一样，不然着色器收细的时候合不拢
def veil(i, nx=6, dz=2.2):
    """最里头那片细花格贴的底：灯罩面往里半米的一片格子，两面都看得见。纹按 7×14 米一铺。"""
    Z = float(p.top(i + .5)); z = np.linspace(p.SILL - .4, Z, int((Z - p.SILL) / dz) + 1); u = np.linspace(0, 1, nx + 1); s, h = np.meshgrid(i + u, z, indexing='ij'); m = k.grid(p.wall(s, h, -.62)); V, F, _ = m.tris(); n, _, _ = p.facing(s.ravel(), h.ravel()); W = np.r_[0, np.cumsum([p.wide(j) for j in range(p.NR - 1)])]; x = (W[i] + u * p.wide(i))[:, None] + 0 * h; f = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]); return V, F if f @ n[F[0, 0]] > 0 else F[:, ::-1], n, np.c_[x.ravel() / 7, -h.ravel() / 14]


JOBS = {**{f'墙_肋{i}': (lambda i=i: smooth(*(lambda V, F, N, T: (V, F, T))(*ribs.rib(i, 1.0 if lace.NEAR.get(i, .3) > .6 else .6)))) for i in range(p.NR)}, **{f'墙_枝{i}': (lambda i=i: smooth(*(lambda V, F, N, T: (V, F, T))(*ribs.sprays(i, 1.0 if lace.NEAR[i] > .6 else .6)), 60)) for i in range(p.NR - 1)}, **{f'墙_{"前后"[b]}{i}': (lambda i=i, b=b: lace.wallpaper(i, b)) for i in range(p.NR - 1) for b in (0, 1)}, **{f'墙_拱{i}': (lambda i=i: ribs.blind(i)) for i in range(p.NR - 1)}, **{f'膜_{i}': (lambda i=i: veil(i)) for i in range(p.NR - 1)},
        '墙_座': lambda: smooth(*ribs.dado()), '地': lambda: mesh(walk.floor()), '台_沿': lambda: mesh(walk.rim()), '台_阶': lambda: mesh(walk.steps(), 50), '栏_石台': lambda: mesh(walk.rails()), '桥_冠': lambda: mesh(walk.crowns()), '桥_钩': lambda: mesh(walk.hook(), 60), '楼': walk.climb, '圆': walk.ring, '线': thread.parts, **{f'蜡_{n}': None for n in candle.JOBS}}


def wax(n):
    """一堆蜡：皮、烛、芯分开存，火记在 火_ 里。"""
    s = candle.JOBS[n]()
    for q, m, a in (('皮', s.m, 70), ('烛', s.c, 60), ('芯', s.wick, 80)):
        if m.V: V, F, K = m.tris(); V, F, N, T = smooth(V, F, np.c_[K, 0 * K], a); np.savez(f'{BOX}/蜡{q}_{n}.npz', V=V.astype(np.float32), F=F.astype(np.int32), N=N.astype(np.float32), T=np.asarray(T, np.float32))
    np.save(f'{BOX}/火_{n}.npy', np.array(s.fire, float).reshape(-1, 4)); return f'蜡_{n}', sum(len(m.tris()[1]) for m in (s.m, s.c))
def job(n):
    if n.startswith('蜡'): return wax(n[2:])
    if n in ('楼', '圆', '线'): return n, sum(len(F) for q, m in JOBS[n]().items() for V, F, N, T in [threads(m) if q.startswith('线') else mesh(m)] if np.savez(f'{BOX}/{q}.npz', V=V.astype(np.float32), F=F.astype(np.int32), N=N.astype(np.float32), T=np.asarray(T, np.float32)) is None)
    V, F, N, T = JOBS[n](); np.savez(f'{BOX}/{n}.npz', V=V.astype(np.float32), F=F.astype(np.int32), N=N.astype(np.float32), T=np.asarray(T, np.float32)); return n, len(F)
def load(*start): return {f[:-4]: (lambda z: (z['V'].astype(float), z['F'].astype(np.int64), z['N'].astype(float), z['T']))(np.load(f'{BOX}/{f}')) for f in sorted(os.listdir(BOX)) if f.endswith('.npz') and (not start or f.startswith(start))}


if __name__ == '__main__':
    os.makedirs(BOX, exist_ok=True); t = time.time(); L = [n for n in JOBS if not sys.argv[1:] or n.startswith(tuple(sys.argv[1:]))]; L.sort(key=lambda n: -2 * (n in ('蜡_左', '蜡_二')) - ('后' in n))
    with mp.get_context('fork').Pool(4) as pool: r = dict(pool.imap_unordered(job, L, 1))
    c = {}; [c.__setitem__(q := n.rstrip('0123456789'), c.get(q, 0) + m) for n, m in r.items()]; print(c, sum(r.values()), '面', round(time.time() - t, 1), 's')
