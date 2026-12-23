"""第五步：把线拎出来，另走一套。吊线、线头、烛芯、针的半径只有几毫米，减面会减没，贴图也烘不出来。

- 找：一圈几个点的管子，在主镜头里不到一个多像素粗的都算；配置里 thread_mats 点名的料子不管多粗都算，thread_skip 点名的（贴着身子的滚边）留给贴图。
  整件里只有上半截是一根竖着的细丝的（蜡滴到地上拉出来的那根），在配置的 drips 里写从多高算起。
- 烘：沿线每隔一小段烘一个颜色，存进顶点色。
- 画：godot/stage/thread.gdshader 保证它最细也有一个像素，再按真实粗细调淡，所以不会断成一截一截。

用法：blender-py threads.py 场地名          约一分半
"""
import collections

import bpy
import numpy as np

import lite

THIN = 1.3                                      # 比这么多像素细就算线
DRIP = .12                                      # 竖着的细丝每隔多少米取一圈
STEP = .35                                      # 沿线多少米烘一个颜色
FAT = 1.6                                       # 烘的时候套在原来的线外头，粗这么多倍
SIDES, SAMPLES = 8, 48                          # 采样次数可以在配置的 line_samples 里改（第一个数是线，第二个是 verts.py 的石条）
SOFT = .8                                       # 沿线把颜色抹匀，多少米
COLOR = .012                                    # 颜色差不到这么多的点省掉（显示值）
SHIFT = .33                                     # 走向差不到这么多像素的点省掉


def rings(v):
    """一串点是不是一圈一圈围成的管子：是就返回 (中线, 半径)。
    几种数法都说得通就取最细的：四个点一圈的细线，两圈并一圈数也是“圆”的，会当成一米粗的桶。"""
    found = []
    for n in (6, 5, 8, 7, 4, 10, 12, 3):
        if len(v) % n or len(v) // n < 2:
            continue
        q = v.reshape(-1, n, 3)
        c = q.mean(1)
        r = np.linalg.norm(q - c[:, None], axis=2)
        round_ = r.std(1) < .18 * r.mean(1)
        gap = np.linalg.norm(np.diff(c, axis=0), axis=1)
        if round_[0] and round_.mean() > .85 and gap.sum() > 6 * r.mean() and np.median(gap) > .05 * r.mean():
            found.append((c, r.mean(1)))
    return min(found, key=lambda q: q[1].mean()) if found else None


def find(a, hi):
    """返回 ([(件名, 料子, 中线, 半径)], {件名: 哪些原来的面已经算进线里})"""
    px = a.eye()[1]
    always, never = a.conf['thread_mats'], a.conf['thread_skip'] + a.conf['glow']
    lines, taken = [], {}
    for name, d in hi.items():
        if a.extra(d['mats']):
            continue
        V, T = d['V'].astype(float), d['T']
        n, piece = lite.pieces(V, T)
        if n > 30000:
            continue
        count, order = np.bincount(piece, minlength=n), np.argsort(piece, kind='stable')
        start = np.r_[0, count.cumsum()]
        mat = np.zeros(n, int)
        mat[piece[T[:, 0]]] = d['mat']
        gone, ends = np.zeros(n, bool), []
        for k in np.flatnonzero((count >= 6) & (count <= 4000)):
            m = d['mats'][mat[k]]
            v = V[order[start[k]:start[k + 1]]]
            r = None if m in never else rings(v)
            if r is None or (m not in always and 2 * r[1].max() * px / a.far(v).min() > THIN):
                continue
            lines.append((name, m, *r))
            gone[k] = True
            ends += [(r[0][0], r[1][0]), (r[0][-1], r[1][-1])]
        if not gone.any():
            continue
        at, wide = np.array([e[0] for e in ends]), np.array([e[1] for e in ends])
        for k in np.flatnonzero(~gone & (count <= 13)):                    # 管子两头的盖子也不要了
            c = V[order[start[k]:start[k + 1]]].mean(0)
            gone[k] = (np.linalg.norm(at - c, axis=1) < wide * 1.5).any()
        taken[name] = gone[piece[T[:, 0]]]
    for name, floor in a.conf['drips'].items():
        d = hi[name]
        V, T = d['V'].astype(float), d['T']
        up = V[:, 2] > floor
        k = ((V[:, 2] - floor) / DRIP).astype(int)
        c = np.array([V[up & (k == q)].mean(0) for q in np.unique(k[up])])
        r = np.median([np.linalg.norm(V[up & (k == q), :2] - m[:2], axis=1).mean() for q, m in zip(np.unique(k[up]), c)])
        taken[name] = up[T].all(1) | taken.get(name, False)
        lines.append((name, d['mats'][np.bincount(d['mat'][taken[name]]).argmax()], c, np.full(len(c), r)))
    return lines, taken


def along(P):
    return np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1).cumsum()]


def cut(a, P, r):
    """切成一小段一小段，离镜头十二米以外的按远近放长。"""
    d, out = along(P), []
    for i, (x, y) in enumerate(zip(d[:-1], d[1:])):
        n = max(int((y - x) / 6), 1) + 1                                    # 一段很长的，先看它各处离镜头多远
        q = P[i] + (P[i + 1] - P[i]) * np.linspace(0, 1, n)[:, None]
        w = np.cumsum(np.r_[0, np.linspace(x, y, n)[1:] - np.linspace(x, y, n)[:-1]] / (STEP * np.maximum(a.far(q) / 12, 1)))
        out.append(np.interp(np.linspace(0, w[-1], max(int(np.ceil(w[-1])), 1) + 1), w, np.linspace(x, y, n)))
    s = np.unique(np.concatenate(out))
    return np.stack([np.interp(s, d, P[:, k]) for k in range(3)], 1), np.interp(s, d, r)


def tube(P, r, sides):
    """沿中线围一圈面。返回 (点, 朝外的方向, 面)。"""
    t = np.gradient(P, axis=0) if len(P) > 2 else np.repeat((P[1] - P[0])[None], 2, 0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    x, X = np.cross(t[0], [0, 0, 1.] if abs(t[0, 2]) < .9 else [0, 1., 0]), []
    for q in t:                                                             # 方向一节一节带过去，不会拧
        x = x - q * (x @ q)
        x = x / np.linalg.norm(x)
        X.append(x)
    X = np.array(X)
    Y, g = np.cross(t, X), np.arange(sides) / sides * 2 * np.pi
    N = X[:, None] * np.cos(g)[None, :, None] + Y[:, None] * np.sin(g)[None, :, None]
    V = (P[:, None] + N * r[:, None, None]).reshape(-1, 3)
    q = np.arange(len(P) * sides).reshape(-1, sides)
    p = np.stack([q[:-1], np.roll(q[:-1], -1, 1), np.roll(q[1:], -1, 1), q[1:]], -1).reshape(-1, 4)
    F, N = np.concatenate([p[:, [0, 1, 2]], p[:, [0, 2, 3]]]), N.reshape(-1, 3)
    if (lite.face_normals(V, F) * N[F[:, 0]]).sum() < 0:
        F = F[:, ::-1]
    return V, N, F


def bake(a, hi, lines):
    """每根线每一圈的颜色（线性）。一根线朝镜头那面看到什么就是什么。"""
    bpy.ops.wm.open_mainfile(filepath=a.path('hires.blend'))
    s, where, eye = bpy.context.scene, a.load('where.pkl'), a.eye()[0]
    only = {c for o in s.objects if o.type == 'LIGHT' for c in (o.light_linking.receiver_collection, o.light_linking.blocker_collection) if c}
    s.render.engine, s.camera = 'CYCLES', bpy.data.objects[a.conf['camera']]
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = a.conf.get('line_samples', [SAMPLES])[0], False, False
    b = s.render.bake
    b.view_from, b.use_selected_to_active = 'ACTIVE_CAMERA', False
    b.use_pass_direct = b.use_pass_indirect = b.use_pass_color = True
    groups, out = collections.defaultdict(list), [None] * len(lines)
    for k, q in enumerate(lines):
        groups[where[q[0]]].append(k)
    for home, ks in groups.items():                                         # 受同一批灯照的一起烘
        mats = sorted({lines[k][1] for k in ks})
        bits, o = [], 0
        for k in ks:
            name, m, P, r = lines[k]
            v, n, f = tube(P, r * FAT, SIDES)
            back = np.linalg.inv(hi[name]['M'])
            bits.append((v, n, f + o, np.full(len(f), mats.index(m), np.int32), v @ back[:3, :3].T + back[:3, 3]))
            o += len(v)
        V, N, F, K, local = (np.concatenate(x) for x in zip(*bits))
        me = lite.new_mesh('线', V, F)
        me.polygons.foreach_set('material_index', K)
        me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        me.attributes.new('物坐标', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', local.astype(np.float32).ravel())
        me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.full(len(V) * 4, a.conf['tone_one'], np.float32))
        me.color_attributes.active_color = me.color_attributes.new('烘', 'FLOAT_COLOR', 'POINT')
        for m in mats:
            me.materials.append(bpy.data.materials[m])
        ob = bpy.data.objects.new('线', me)
        s.collection.objects.link(ob)
        for c in only:
            if home in c.objects:
                c.objects.link(ob)
        for x in s.objects:
            x.select_set(x is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type='COMBINED', target='VERTEX_COLORS')
        c = np.empty(len(V) * 4, np.float32)
        me.color_attributes['烘'].data.foreach_get('color', c)
        d = eye - V
        face = np.maximum((d / np.linalg.norm(d, axis=1, keepdims=True) * N).sum(1), 0)
        o = 0
        for k in ks:
            n = len(lines[k][2]) * SIDES
            w = face[o:o + n].reshape(-1, SIDES, 1)
            out[k] = (c.reshape(-1, 4)[o:o + n, :3].reshape(-1, SIDES, 3) * w).sum(1) / w.sum(1)
            o += n
        bpy.data.objects.remove(ob)
    return out


def soften(P, C):
    """埋在蜡里、布里的那几圈是黑的，不算数；剩下的沿线抹匀。"""
    lum, d = C @ [.2126, .7152, .0722], along(P)
    good = lum > .15 * np.median(lum)
    w = np.exp(-((d[:, None] - d[None]) / SOFT) ** 2 / 2) * good[None] + 1e-9
    return w @ C / w.sum(1)[:, None]


def thin(a, P, r, C):
    """走向和颜色都差不多的点省掉。"""
    F = np.concatenate([P * a.eye()[1] / a.far(P).mean() / SHIFT, C / COLOR], 1)
    d, keep, todo = along(P), [0, len(P) - 1], [(0, len(P) - 1)]
    while todo:
        x, y = todo.pop()
        if y - x < 2:
            continue
        t = ((d[x + 1:y] - d[x]) / max(d[y] - d[x], 1e-9))[:, None]
        e = np.abs(F[x + 1:y] - F[x] * (1 - t) - F[y] * t).max(1)
        k = int(e.argmax())
        if e[k] > 1:
            k += x + 1
            keep.append(k)
            todo += [(x, k), (k, y)]
    k = np.sort(keep)
    return P[k], r[k], C[k]


def main():
    a = lite.arena()
    hi = a.load('hi.pkl')
    lines, taken = find(a, hi)
    lines = [(n, m, *cut(a, P, r)) for n, m, P, r in lines]
    colors = bake(a, hi, lines)
    done = [(n, *thin(a, P, r, lite.srgb(soften(P, c)).clip(0, 1))) for (n, _, P, r), c in zip(lines, colors)]
    a.save('threads.pkl', (done, taken))                                    # ([(件名, 中线, 半径, 颜色)], {件名: 已经算进线里的面})
    print(len(done), '根线', sum(len(q[1]) for q in done), '节，从原来的面里拿走', int(sum(t.sum() for t in taken.values())))


if __name__ == '__main__':
    main()
