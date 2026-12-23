"""轻量版，第一步：从搭好的场景里取件，减面，去掉看不见的面，展开，排进贴图。

这条廊有两个看的方向：进门先看图上的角度，镜头再转到侧面，横着跑三屏。反光、针上的亮线跟着镜头走，所以分两组烘：
  图：只有进门和转镜头时看得见的面，还有贴着进门镜头的，照图上的镜头烘；
  侧：别的都照侧面的镜头烘。侧面用平行的镜头，一路跑过去反光都对得上。
地面、近处两枚针、左边那只线轴，两个方向都看得清清楚楚，各烘一份，转镜头时换过去。

用法：light.py          四核约两分钟。减面、展开的小工具借 arena_lite 的。中间文件在 WORK/轻/
"""
import math
import os
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np

import plan as p
import kit as k
from tone import tris

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'arena_lite'))
import lite                                     # noqa: E402
OUT = f'{k.WORK}/轻'
SIZE = int(os.environ.get('LIGHT_SIZE', 4096))  # 一张贴图多大；小图试跑设 2048
WIDE = lite.SCREEN / p.W                        # 按 1920 宽的画面算误差和贴图密度
ERROR = .55                                     # 减面时轮廓最多挪几个像素
AROUND = 3                                      # 看得见的面往外多留几圈：留少了，蜡会碎成上万个小片，贴图排不满
DENSE = 1.15                                    # 一个画面像素配几个贴图像素（边长）
COARSE = {'楼板边': .55, '暗': .35, '拱面': .5, '凹': .6, '肋': .8, '石': .85}          # 又大又平的省着点，贴图留给蜡和花格
STEP = 1.25                                     # 远近差这么多倍以上的分开减、分开排
SIDE_X = (p.W / 144, 56 - p.W / 144)            # 侧面的镜头从哪走到哪
BOTH = ('针_大', '针_小', '线轴_左')            # 两个方向各烘一份的
WHOLE = ('蜡', '花格', '银枝', '钢', '线轴线', '黑线轴', '牙白', '旧铁', '坠子', '黑线', '白线')        # 这些料子一整块归一组，不在一块当中换
NEAR_GONE = .42                                 # 转镜头转到几成，靠镜头那排就看不见了（gallery.gd 里是 .38）
SHEETS = dict(图=2, 侧=2)


# ---------- 镜头 ----------
class View:
    """一个看的位置：在哪、朝哪、四边各看到多宽（正切）。"""

    def __init__(self, kind, at, yaw, tan, t=0.0):
        self.kind, self.at, self.yaw, self.tan, self.t = kind, np.array(at, float), yaw, np.array(tan, float), t
        self.fwd = np.array([math.cos(yaw), math.sin(yaw), 0])
        self.right = np.array([math.sin(yaw), -math.cos(yaw), 0])

    def inside(self, P, more=1.08):
        d = P - self.at
        z = d @ self.fwd
        x, y = d @ self.right, d[:, 2]
        l, r, u, b = self.tan * more
        return (z > .2) & (x > -l * z) & (x < r * z) & (y < u * z) & (y > -b * z)


def tans(c):
    return np.array([c.cx, p.W - c.cx, c.cy, p.H - c.cy]) / c.f


def swing(t):
    """转镜头：t 从 0（图上的角度）到 1（侧面）。绕着人画一道弧，从栏杆上头飘出廊外。返回 (在哪, 朝哪, 四边正切)。"""
    a, b = p.PIC, p.side(SIDE_X[0])
    s = t * t * (3 - 2 * t)
    F = np.array([SIDE_X[0], p.LANE])
    d = a.at[:2] - F
    a0, r0 = math.atan2(d[1], d[0]), np.hypot(*d)
    g = a0 + (1.5 * math.pi - a0) * s
    r = r0 + (p.SIDE_D - r0) * s
    at = (F[0] + r * math.cos(g), F[1] + r * math.sin(g), a.at[2] + (b.at[2] - a.at[2]) * s)
    return at, g - math.pi + (math.pi - a0) * (1 - s), tans(a) + (tans(b) - tans(a)) * s


def views():
    out = [View('图', p.PIC.at + d, 0, tans(p.PIC)) for d in ((0, 0, 0), (-.25, .2, 0), (.25, -.2, .1))]
    out += [View('转', *swing(t), t) for t in np.linspace(0, 1, 12)[1:-1]]
    for i, x in enumerate(np.linspace(*SIDE_X, 15)):
        for z in (2.05, 3.5 if i % 2 else 1.1):                                                   # 人跳起来镜头会跟着上下挪一点
            out.append(View('侧', (x, p.LANE - p.SIDE_D, z), math.pi / 2, tans(p.side(x))))
    return out


def dense(P, kind, near=False):
    """在这个方向看，P 处一米占多少像素（1920 宽）。"""
    if kind == '图':
        d = np.linalg.norm(P - p.PIC.at, axis=1)
        return np.where(P[:, 0] > .8, p.PIC.f * WIDE / np.maximum(d, 2.2), 0)
    if near:
        return np.zeros(len(P))
    dx = np.maximum(np.maximum(SIDE_X[0] - P[:, 0], P[:, 0] - SIDE_X[1]) - p.W / 144, 0)
    return p.SIDE_F * WIDE / np.hypot(P[:, 1] - p.LANE + p.SIDE_D, dx)


# ---------- 取件 ----------
def loose(name, mat):
    """不进贴图、另外画的：飞着的线、火、飞屑。地上那根粗黑线和窗上的针脚照样烘。"""
    return mat in ('灰线', '火', '碎屑') or mat == '黑线' and not name.startswith(('屏_缝着的', '黑线_地'))


def objects():
    """摆好的每一件：{名字: dict(V 世界坐标, T, mat 料子, near 是不是靠镜头那排)}"""
    import scene
    out = {}
    for name, q in scene.gather().items():
        for m, x in q.meshes:
            if not m.n:
                continue
            V, F = tris(m)
            many = q.at or [np.eye(4)]
            for i, M in enumerate(many):
                M = np.asarray(M, float)
                full = scene.label(name, x, q, M, i)
                out[full] = dict(V=V @ M[:3, :3].T + M[:3, 3], T=F[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else F, mat=x, near=scene.hidden(full, M))
    return out


def simplify(V, T, error):
    import meshoptimizer
    if len(T) < 24:
        return V, T
    dst, got = np.zeros(T.size, np.uint32), np.zeros(1, np.float32)
    size = float((V.max(0) - V.min(0)).max())
    n = meshoptimizer.simplify(dst, T.ravel().astype(np.uint32), np.ascontiguousarray(V, np.float32), target_index_count=12, target_error=error / size, options=0, result_error=got)
    return lite.used(V, dst[:n].reshape(-1, 3).astype(np.int64))


def slim(job):
    """一件：每一块按它最近的时候占多少像素定误差。"""
    name, V, T, near = job
    V, T = lite.weld(V, T)
    n, piece = lite.pieces(V, T)
    px = np.zeros(n)
    np.maximum.at(px, piece, np.maximum(np.maximum(dense(V, '图'), dense(V, '侧', near)), 6))
    ring = np.floor(np.log(px) / np.log(STEP)).astype(int)[piece][T[:, 0]]
    Vs, Ts, o = [], [], 0
    for r in np.unique(ring):
        v, t = simplify(*lite.used(V, T[ring == r]), ERROR / STEP ** (r + .5))
        Vs.append(v)
        Ts.append(t + o)
        o += len(v)
    return name, (np.concatenate(Vs), np.concatenate(Ts))


# ---------- 看不看得见 ----------
_views = _full = _rest = None


def look(job):
    """这些面从图上、转的时候、侧面各看不看得见。返回 (面, 3)。"""
    A, near = job
    see = np.zeros((len(A), 3), bool)
    spots = lite.corners(A, .93)
    slack = .014
    for v in _views:
        c = '图转侧'.index(v.kind)
        if near and (v.kind == '侧' or v.kind == '转' and v.t > NEAR_GONE):
            continue
        world = _full if v.kind == '图' or v.kind == '转' and (near or v.t < .35) else _rest
        for P in spots:
            i = np.flatnonzero(~see[:, c])
            i = i[v.inside(P[i])]
            if len(i):
                see[i[lite.seen_from(world, v.at, P[i], slack, .0006)[0]], c] = True
    return see


def sweep(i):
    """照着镜头扫一屏，打到了哪些面（大面只从缝里露一条时，上头那种办法会漏）。"""
    v = _views[i]
    l, r, u, b = v.tan * 1.06
    px = 1.6 / (p.SIDE_F * WIDE)
    x, z = np.arange(-l, r, px), np.arange(-b, u, px)
    X, Z = np.meshgrid(x, z)
    d = (v.fwd + X.reshape(-1, 1) * v.right + Z.reshape(-1, 1) * [0, 0, 1]).astype(np.float32)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o = np.repeat(np.float32(v.at)[None], len(d), 0)
    full = v.kind == '图' or v.kind == '转' and v.t < .35
    return i, full, np.unique((_full if full else _rest).run(o, d))


def seen(low, near):
    """{名字: (面, 3) 从图、转、侧看不看得见}"""
    global _views, _full, _rest
    names = list(low)
    rest = [n for n in names if not near[n]]
    _views, _full, _rest = views(), lite.rays([low[n] for n in names]), lite.rays([low[n] for n in rest])
    jobs = [(n, i) for n in names for i in range(0, len(low[n][1]), 12000)]
    with Pool() as q:
        a = q.map(look, [(low[n][0][low[n][1][i:i + 12000]].astype(float), near[n]) for n, i in jobs], chunksize=2)
        b = q.map(sweep, range(len(_views)), chunksize=1)
    see = {n: [] for n in names}
    for (n, _), r in zip(jobs, a):
        see[n].append(r)
    see = {n: np.concatenate(r) for n, r in see.items()}
    for i, full, hit in b:
        who = names if full else rest
        start = np.r_[0, np.cumsum([len(low[n][1]) for n in who])]
        m = np.zeros(start[-1] + 1, bool)
        m[hit] = True
        for n, x, y in zip(who, start[:-1], start[1:]):
            see[n][:, '图转侧'.index(_views[i].kind)] |= m[x:y]
    for n, (V, T) in low.items():                                                                 # 往外多留几圈
        spot = lite.spots(V)[1].ravel()
        for c in range(3):
            for _ in range(AROUND if see[n][:, c].any() else 0):
                m = np.zeros(spot.max() + 1, bool)
                m[spot[T[see[n][:, c]]]] = True
                see[n][:, c] |= m[spot[T]].any(1)
    return see


def group(low, see, mat, near):
    """[(名字, 点, 面, 图还是侧)]"""
    out = []
    for n, (V, T) in low.items():
        s = see[n]
        C = V[T].mean(1)
        a, b = dense(C, '图') * s[:, 0], dense(C, '侧', near[n]) * s[:, 2]
        if n.startswith(BOTH):
            out += [(n, V, T[s[:, 0] | s[:, 1]], '图'), (n, V, T[s[:, 2] | s[:, 1]], '侧')]
            continue
        on = s.any(1)
        size = np.linalg.norm(lite.face_normals(V, T), axis=1)
        if mat[n] in WHOLE:                                                                       # 一整块归一组：哪边看着大归哪边，差不多大的归侧面
            m, piece = lite.pieces(V, T)
            piece = piece[T[:, 0]]
            A, B = (np.bincount(piece, size * q ** 2, m) for q in (a, b))
            side = (B * 6 > A)[piece] & (B > 0)[piece]
        else:
            side = s[:, 2] & (b * 2.4 > a)
        for g, w in (('图', on & ~side), ('侧', on & side)):
            if w.any():
                out.append((n, V, T[w], g))
    return out


# ---------- 排图 ----------
def chunks(parts, near, mat):
    """每一组：[(第几件, 面, 每米多少贴图像素, 一共多少贴图像素)]"""
    out = {g: [] for g in SHEETS}
    for j, (n, V, T, g) in enumerate(parts):
        if not len(T):
            continue
        px = np.maximum(dense(V[T].mean(1), g, near[n]), 12) * DENSE * SIZE / 4096 * next((v for q, v in COARSE.items() if n.startswith(q) or mat[n] == q), 1)
        ring = np.floor(np.log(px) / np.log(STEP)).astype(int)
        area = np.linalg.norm(lite.face_normals(V, T), axis=1) / 2
        for r in np.unique(ring):
            m = ring == r
            s = STEP ** (r + .5)
            out[g].append((j, T[m], s, area[m].sum() * s * s))
    return {g: sorted(q, key=lambda c: -c[3]) for g, q in out.items()}


def fit(meshes, top):
    """能装下的最大密度。四个四个地试：先粗着找，再在装得下和装不下之间细分一次。返回 (密度, 排好的)。"""
    import atlas
    top, best, tries = min(top, 1.35), None, None
    for turn in range(3):
        if best is None:
            tries = [top * q for q in ((.95, .85, .76, .68) if tries is None else (.60, .52, .44, .36))]
        else:
            up = min([s for s in tries if s > best[0]], default=None)
            if up is None or turn == 2 and len(tries) == 3:
                break
            tries = [best[0] + (up - best[0]) * q for q in (.75, .5, .25)]
        with Pool(4) as q:                                                                       # 四个都跑完再收，半路掐断会卡死
            got = q.map(atlas.pack, [(meshes, SIZE, s) for s in tries], chunksize=1)
        ok = [(s, r) for s, r in zip(tries, got) if r]
        if ok and (best is None or ok[0][0] > best[0]):
            best = ok[0]
        if best is not None and len(tries) == 3:
            break
    if best is None:
        raise SystemExit('装不下，加一张图')
    return best


def main():
    t0 = time.time()
    say = lambda *a: print(*a, f'  {time.time() - t0:.0f} s', flush=True)
    os.makedirs(OUT, exist_ok=True)
    hi = {n: d for n, d in objects().items() if not loose(n, d['mat']) and d['mat'] != '地'}
    mat, near = {n: d['mat'] for n, d in hi.items()}, {n: d['near'] for n, d in hi.items()}
    with Pool() as q:
        low = dict(q.imap_unordered(slim, sorted([(n, d['V'], d['T'], d['near']) for n, d in hi.items()], key=lambda j: -len(j[2])), chunksize=4))
    low = {n: low[n] for n in hi if len(low[n][1])}
    say(len(hi), '件，三角面', sum(len(d['T']) for d in hi.values()), '→', sum(len(t) for _, t in low.values()))
    see = seen(low, near)
    parts = group(low, see, mat, near)
    say('去掉看不见的 →', sum(len(q[2]) for q in parts), {g: sum(len(q[2]) for q in parts if q[3] == g) for g in SHEETS})
    sheets, C = [], chunks(parts, near, mat)
    for g, N in SHEETS.items():
        bins, load = [[] for _ in range(N)], [0.] * N
        for c in C[g]:
            i = int(np.argmin(load))
            bins[i].append(c)
            load[i] += c[3]
        say(g, '要', round(sum(load) / 1e6, 1), '百万个贴图像素，', N, '张能放', round(N * SIZE * SIZE / 1e6, 1))
        for b in bins:
            meshes = [(parts[j][1], T, s) for j, T, s, _ in b]
            s, r = fit(meshes, math.sqrt(.9 * SIZE * SIZE / max(sum(c[3] for c in b), 1)))
            say('  第', len(sheets), '张，密度', round(s, 2), '用了', round(sum(c[3] for c in b) * s * s / SIZE ** 2, 2))
            sheets.append(([(parts[b[i][0]][0] + '@' + g, parts[b[i][0]][1][m], t, uv) for i, (m, t, uv) in enumerate(r)], [c[2] * s for c in b]))
    pickle.dump(sheets, open(f'{OUT}/sheets.pkl', 'wb'), 4)
    pickle.dump(dict(near={n for n in near if near[n]}, mat=mat), open(f'{OUT}/kinds.pkl', 'wb'), 4)
    say('存好', os.path.getsize(f'{OUT}/sheets.pkl') // 10 ** 6, 'MB')


if __name__ == '__main__':
    main()
