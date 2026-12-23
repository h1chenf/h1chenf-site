"""第九步：低面、贴图坐标和线打成 glb。

- 会动的件各自一件，名字、原点、谁跟着谁都和原场景一样。
- 不动的按离镜头远近并成几件（配置里的 groups），少叫几次显卡。
- 雾片、灯火、玻璃罩不烘，留着自己的材质名，由 godot/stage/ 里的着色器画。
- 线（threads.py 拎出来的）顶点色是颜色，贴图坐标的 U 是半径（分米），由 thread.gdshader 画。会动的件身上的线跟着那一件。

- 旁边再写一份同名的 .json：雾的颜色和远近、天的图、几个镜头、人走的那条路，试看工程照着它摆。

用法：blender-py pack.py 场地名 输出.glb
"""
import collections
import json
import sys

import bpy
import igl
import numpy as np
from mathutils import Matrix

import lite
import mirror
import threads

THREAD, THREAD_SIDES = '线', 4
BAR = '条'                                      # 颜色存在点上的石条（verts.py）


def faces_from(V, T, d):
    """减过的每个面，是从原来哪个面来的。"""
    return igl.point_mesh_squared_distance(V[T].mean(1).astype(float), d['V'].astype(float), d['T'].astype(np.int64))[1]


def fog_cards(d, grid):
    """雾片是平滑的，隔一个取一个点；完全透明的边不要。"""
    ny, nx = grid
    V = d['V'].reshape(-1, ny, nx, 3)[:, ::2, ::2]
    C = d['tone'].reshape(-1, ny, nx, 4)[:, ::2, ::2]
    h, w = V.shape[1:3]
    q = np.arange(h * w).reshape(h, w)
    a, b, c, e = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
    F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, e], 1)])
    for v, t in zip(V.reshape(len(V), -1, 3), C.reshape(len(C), -1, 4)):
        f = F[t[F][..., 0].max(1) > .0015]
        u, i = np.unique(f, return_inverse=True)
        yield v[u], i.reshape(-1, 3), t[u]


def finer(a, P, r, C):
    """镜头会从线旁边走过去的场地：长线切短。多粗、淡不淡是在点上算的（thread.gdshader），一节比离镜头还长就不准了。"""
    long, far = np.linalg.norm(np.diff(P, axis=0), axis=1), a.far((P[1:] + P[:-1]) / 2)
    n = np.maximum(np.ceil(long / np.maximum(far / 3, .5)), 1).astype(int)
    t = np.concatenate([i + np.arange(k) / k for i, k in enumerate(n)] + [[len(n)]])
    at = np.arange(len(P))
    return np.stack([np.interp(t, at, x) for x in P.T], 1), np.interp(t, at, r), np.stack([np.interp(t, at, x) for x in C.T], 1)


def gather(a, hi, sheets, bars, lines, taken):
    """{件名: [(点, 面, 贴图坐标, 材质名, 顶点色, 法线)]}，后两样可以没有"""
    parts = collections.defaultdict(list)
    glow, cell = a.conf['glow'], a.conf.get('cell')

    def home(name, V):
        """这一块并到哪一件里：会动的自己一件；cell：按平面上的格子（米）分，镜头照不到的格子整件不画；不然按 Y 分。"""
        if name.startswith(a.moving):
            return name
        if cell:
            return '块_%d_%d' % tuple(np.floor(V[:, :2].mean(0) / cell).astype(int))
        return next(g for y, g in a.conf['groups'] if V[:, 1].mean() < y)

    for i, (sheet, _) in enumerate(sheets):
        for name, V, T, uv in sheet:
            d, drop = hi[name], taken.get(name)
            if drop is not None or set(glow) & set(d['mats']):              # 灯火、玻璃和线都另外画，这里不要
                other = np.isin(np.array(d['mats'])[d['mat']], glow)
                T = T[~(other if drop is None else other | drop)[faces_from(V, T, d)]]
            shine = name.startswith(tuple(a.conf.get('mirror', {}).get('parts', ['\0'])))                  # 照得出倒影的地面，另一个着色器
            parts[home(name, V)].append((V, T, uv, f'图{i}映' if shine else f'图{i}', None, None))
    for name, (V, T, C) in bars.items():
        parts[home(name, V)].append((V, T, np.zeros((len(V), 2)), BAR, np.c_[C, np.ones(len(C))], None))
    for name, d in hi.items():
        if a.air & set(d['mats']):
            for V, T, tone in fog_cards(d, a.by_name('air_grid', name)):
                parts[name].append((V, T, np.zeros((len(V), 2)), d['mats'][0], tone, None))
        for g in set(glow) & set(d['mats']):
            V, T = lite.used(d['V'], d['T'][np.array(d['mats'])[d['mat']] == g])
            parts[name].append((V, T, np.zeros((len(V), 2)), g, None, None))
    for name, P, r, C in lines:
        if 'path' in a.conf['reach']:
            P, r, C = finer(a, P, r, C)
        V, N, T = threads.tube(P, r, THREAD_SIDES)
        r, C = np.repeat(r, THREAD_SIDES), np.repeat(C, THREAD_SIDES, 0)
        key = home(name, V)
        parts[key if key == name else THREAD + '_' + key].append((V, T, np.stack([r * 10, 0 * r], 1), THREAD, np.c_[C, np.ones(len(C))], N))
    return parts


def build(name, bits, M):
    """一件：几块并在一起，一种材质一段。"""
    back, o = np.linalg.inv(M), 0
    bits = [b for b in bits if len(b[1])]
    mats = list(dict.fromkeys(b[3] for b in bits))
    V, T, U, K, C, N = [], [], [], [], [], []
    for v, t, uv, m, tone, n in bits:
        V.append(v @ back[:3, :3].T + back[:3, 3])
        T.append(t + o)
        U.append(uv)
        K.append(np.full(len(t), mats.index(m), np.int32))
        C.append(np.ones((len(v), 4)) if tone is None else tone)
        N.append(np.zeros((len(v), 3)) if n is None else n @ np.linalg.inv(back[:3, :3]))
        o += len(v)
    V, T, U, K, C, N = (np.concatenate(x) for x in (V, T, U, K, C, N))
    me = lite.new_mesh(name, V, T, U)
    me.polygons.foreach_set('material_index', K)
    if any(b[4] is not None for b in bits):
        c = me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', C.astype(np.float32).ravel())
        me.color_attributes.active_color = c
    given = np.abs(N).sum(1) > 0
    N = np.where(given[:, None], N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12), lite.smooth_normals(V, T))
    me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    for m in mats:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = Matrix(M.tolist())
    return ob


def tell(a, path):
    """试看工程要知道的几样数，都是 Blender 的坐标，Godot 那边再换。"""
    eye, view = a.load('eye.pkl'), a.conf.get('view', {})
    cams = {a.conf['camera']: {k: eye[k] for k in ('at', 'turn', 'lens', 'shift')}, **eye['more']}
    out = dict(view, cameras=cams, one_side=bool(a.conf.get('closed')))        # 面都朝对了的场地，背面不用画
    m = a.conf.get('mirror')
    if m:
        P, q = mirror.line(a)
        out['mirror'] = {'img': '映.png', 'line': P.tolist(), 'along': q.round(5).tolist(), **{k: m[k] for k in ('tall', 'gloss', 'rough', 'deep')}}
    r = a.conf['reach']
    if 'path' in r:
        out['path'] = json.load(open(f'{lite.HERE}/scenes/{r["path"]}', encoding='utf-8'))
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False)


def main():
    a, path = lite.arena(), sys.argv[2]
    hi = a.load('hi.pkl')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = {n: build(n, bits, hi[n]['M'] if n in hi else np.eye(4)) for n, bits in gather(a, hi, a.load('sheets.pkl'), a.load('条色.pkl') if a.conf.get('by_vertex') else {}, *a.load('threads.pkl')).items() if any(len(b[1]) for b in bits)}
    bpy.context.view_layer.update()
    for n, ob in obs.items():
        up = obs.get(hi[n]['parent']) if n in hi else None
        if up:
            m = ob.matrix_world.copy()
            ob.parent, ob.matrix_parent_inverse = up, up.matrix_world.inverted()
            ob.matrix_world = m
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_normals=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
    tell(a, path.rsplit('.', 1)[0] + '.json')
    print(len(obs), '件', sum(len(o.data.polygons) for o in obs.values()), '个三角面')


if __name__ == '__main__':
    main()
