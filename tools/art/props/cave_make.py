#!/usr/bin/env python3
"""跟 make.py 一样用，大件多做三样。cave_make.py zc_mouth_split [--size …]
一、烘贴图用 bake_near：大件网格粗，得往里往外都找，还得找得远。清单里每件写 reach（米，默认 0.09）：真的石头面离网格最远能差多少。
二、贴图不平摊：八米高的件平摊下来一米才 180 个像素，走近了是糊的。清单里写 near（见 seen），看得见又会凑近看的那一截分得多，后背、洞里、高处分得少。
三、三角也不平摊：清单里写 crowd=(多高以下, 多高以上, 几倍, 前后从哪儿往后, 后头几倍)，凑近看的那一截棱角细几倍；写 dull（正中, 朝向 → 是不是挨着别的件的切口），那儿只留几百个面挡光。"""
import os, runpy, sys
import numpy as np
import fast_simplification as fs
import lib

HERE = os.path.dirname(os.path.abspath(__file__))
sets = {}
for p in sorted(os.listdir(os.path.join(HERE, 'sets'))):
    if p.endswith('.py'):
        sets.update(runpy.run_path(os.path.join(HERE, 'sets', p))['SETS'])
want = sets.get(sys.argv[1] if len(sys.argv) > 1 else '', {}).get('pieces', [{}])


# ---------------- 一 ----------------
first = lib.Shape.__init__
def near(self, name, build=True):
    first(self, name, build)
    self.piece = next((q for q in want if q.get('src') == name), {})
    if hasattr(self.L, 'bake_near'):
        f = self.L.bake_near
        f.argtypes = self.L.bake.argtypes
        self.L.bake = f
lib.Shape.__init__ = near
bake = lib.bake
def bake_(shape, *a, **k):
    k['reach'] = shape.piece.get('reach', 0.09)
    return bake(shape, *a, **k)
lib.bake = bake_


# ---------------- 三：减面之前先把要紧的地方撑大，减完再缩回来 ----------------
plain, mesh = fs.simplify, lib.Shape.mesh
def crowded(crowd):
    y0, y1, k, z0, kz = crowd
    y = np.linspace(-20, 40, 6001); s = np.interp(y, [y0, y1], [k, 1.0]); Y = np.concatenate([[0], np.cumsum((s[1:] + s[:-1]) * 0.5 * (y[1] - y[0]))]) + y[0]
    z = np.linspace(-40, 40, 8001); t = np.interp(z, [z0 - 0.6, z0], [kz, 1.0]); Z = np.concatenate([[0], np.cumsum((t[1:] + t[:-1]) * 0.5 * (z[1] - z[0]))]) + z[0]
    Z -= np.interp(0.0, z, Z)                              # 前后以 z=0 为准：不然撑大的时候整件斜出去
    def simplify(v, f, **kw):
        g = np.interp(v[:, 1], y, s)
        v2, f2 = plain(np.stack([v[:, 0] * g, np.interp(v[:, 1], y, Y), np.interp(v[:, 2], z, Z) * g], 1).astype(np.float32), f, **kw)
        b = np.interp(v2[:, 1], Y, y); g = np.interp(b, y, s)
        return np.stack([v2[:, 0] / g, b, np.interp(v2[:, 2] / g, Z, z)], 1).astype(np.float32), f2
    return simplify
def mesh_(self, *a, **k):
    fs.simplify = crowded(self.piece['crowd']) if 'crowd' in self.piece else plain
    try:
        return mesh(self, *a, **k)
    finally:
        fs.simplify = plain
lib.Shape.mesh = mesh_
slow = lib.thin                                            # careful 那条路是一条边一条边挑着并，每个三角带轻重：要紧的地方直接加重
def thin_(v, f, w, faces, see=(1, 1, 1), rim=1.0):
    crowd = next((q['crowd'] for q in want if q.get('careful') and 'crowd' in q), None)
    if crowd:
        y0, y1, k, z0, kz = crowd
        c = v[f].mean(1)
        w = w * (np.interp(c[:, 1], [y0, y1], [k, 1.0]) * np.interp(c[:, 2], [z0 - 0.6, z0], [kz, 1.0])).astype(np.float32) ** 3
    dull = next((q['dull'] for q in want if q.get('careful') and 'dull' in q), None)
    if dull:                                               # 跟别的件挨着、谁也看不见的切口：留着挡光就行，面数全让给看得见的
        c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        w = np.where(dull(c, n), w * 1e-4, w).astype(np.float32)
    return crumbs(*slow(v, f, w, faces, see, rim))
lib.thin = thin_
def crumbs(v, f, least=0.03):
    """去掉看不见的面以后，洞里头剩下些孤零零的碎三角，一片不到巴掌大：黑里飘着几粒白，扔掉"""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    _, lab = connected_components(csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v))), directed=False)
    big = np.bincount(lab[f[:, 0]], np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2)
    ok = big[lab[f[:, 0]]] > least
    print('    飘着的碎片扔了 %d 个三角' % (~ok).sum())
    return v, f[ok]
# 洞口、檐底是从下往上看得见的：多看一个仰着头的方向，檐底才不会缺一块
import inspect
src = inspect.getsource(lib.in_sight)
assert '[-6, -2, 2,' in src and 'range(2)' in src
exec(compile(src.replace('[-6, -2, 2,', '[-18, -14, -10, -6, -2, 2,').replace('range(2)', 'range(4)'), lib.__file__, 'exec'), lib.__dict__)      # 缝里头多留两圈，走近了斜着瞟也不漏光


# ---------------- 二：一件按看得见多少拆成几截去摊，摊完再合回来 ----------------
def seen(v, f, look, rounds=8, least=60):
    """look(正中, 朝向) 答每个三角分几成。边界抹顺，零星的小块并进旁边，省得摊得太碎"""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    c, n = v[f].mean(1), np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    lev, lab = np.unique(np.asarray(look(c, n), np.float32), return_inverse=True)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    t = np.tile(np.arange(len(f)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, t = e[o], t[o]
    same = (e[1:] == e[:-1]).all(1)
    a, b = t[:-1][same], t[1:][same]
    def vote(ok, own):
        w = np.zeros((len(f), len(lev)), np.float32)
        w[np.arange(len(f)), lab] += own
        np.add.at(w, (a, lab[b]), ok[b]); np.add.at(w, (b, lab[a]), ok[a])
        return w
    for _ in range(rounds):
        lab = vote(np.ones(len(f), np.float32), 1.01).argmax(1)
    for _ in range(60):
        k = lab[a] == lab[b]
        _, who = connected_components(csr_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(len(f), len(f))), directed=False)
        small = np.bincount(who)[who] < least
        w = vote((~small).astype(np.float32), 0.0)
        go = small & (w.max(1) > 0)
        if not go.any():
            break
        lab = np.where(go, w.argmax(1), lab)
    return lev[lab]


def unwrap(meshes, size, padding=6, cost=5.0, density=None, strips=None):
    import xatlas
    at, back = xatlas.Atlas(), []
    for i, (v, f) in enumerate(meshes):
        look, d = want[i].get('near'), np.float32(1.0 if density is None else density[i])
        k = seen(v, f, look) if look else np.ones(len(f), np.float32)
        nn = lib.smooth_normals(v, f).astype(np.float32)
        for s in np.unique(k)[::-1]:
            ids, g = np.unique(f[k == s], return_inverse=True)
            g = g.reshape(-1, 3)
            at.add_mesh((v[ids] * d * s).astype(np.float32), g.astype(np.uint32), nn[ids])
            back.append((i, ids, float(s), float(np.linalg.norm(np.cross(v[ids][g[:, 1]] - v[ids][g[:, 0]], v[ids][g[:, 2]] - v[ids][g[:, 0]]), axis=1).sum() / 2)))
    co, po = xatlas.ChartOptions(), xatlas.PackOptions()
    co.max_cost, co.normal_deviation_weight, co.roundness_weight, co.straightness_weight, co.max_iterations = cost, 1.6, 0.02, 4.0, 4
    po.resolution, po.padding, po.bilinear, po.rotate_charts, po.bruteForce = size, padding, True, True, False
    at.generate(co, po)
    print('    展开：%d 片，用上 %.0f%%，图 %dx%d，%d 张' % (at.chart_count, 100 * float(np.max(at.utilization)), at.width, at.height, at.atlas_count))
    assert at.atlas_count == 1, '一张放不下'
    big, out = max(at.width, at.height), {}
    for j, (i, ids, s, area) in enumerate(back):
        vm, idx, uv = at[j]
        uv = uv.astype(np.float32) * [at.width / big, at.height / big]
        p, q = meshes[i][0][ids][vm][idx], uv[idx]
        px = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])).sum() / 2 * size * size
        print('    第 %d 件 %.2f 的那一截：%.1f 平方米，一米 %d 个像素，%d 个三角' % (i, s, area, (px / max(area, 1e-9)) ** 0.5, len(idx)))
        out.setdefault(i, []).append((meshes[i][0][ids][vm], idx.astype(np.int32), uv.astype(np.float32), ids[vm]))
    done = []
    for i in range(len(meshes)):
        V, F, U, R, n = [], [], [], [], 0
        for v, f, uv, src in out[i]:
            V.append(v); F.append(f + n); U.append(uv); R.append(src); n += len(v)
        done.append((np.concatenate(V), np.concatenate(F).astype(np.int32), np.concatenate(U), np.concatenate(R)))
    return done
if any('near' in q for q in want):
    lib.unwrap = unwrap

sys.path.insert(0, HERE)
if __name__ == '__main__':
    runpy.run_path(os.path.join(HERE, 'make.py'), run_name='__main__')
