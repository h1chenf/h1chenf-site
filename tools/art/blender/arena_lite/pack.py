"""第九步：低面、贴图坐标和线打成 glb，旁边再写一份 场地.json（雾、薄片和发光料子的颜色、镜头、人能走到哪），引擎照着它摆。

- 会动的件各自一件，名字、原点、谁跟着谁都和原场景一样。
- 不动的按离镜头远近并成几件（配置里的 groups），少叫几次显卡。
- 雾片、灯火、玻璃罩、亮着的窗不烘，留着自己的材质名，由 godot/stage/ 里的着色器画。
- 灯火和薄片的贴图坐标：U 是连在一起的这一块自己的号（0–1，让每朵火晃得不一样），V 是离它最低处多高（米，火越往上晃得越多）。
- 线（threads.py 拎出来的）顶点色是颜色，贴图坐标的 U 是半径（分米），由 thread.gdshader 画。会动的件身上的线跟着那一件。

用法：blender-py pack.py 场地名 输出.glb
"""
import collections
import ctypes
import json
import os
import sys

import bpy
import igl
import numpy as np
from mathutils import Matrix

import lite
import threads

THREAD, THREAD_SIDES = '线', 4
SHEET_MOVE, SHEET_TONE = 1.0, .003              # 减薄片：位置最多挪几个像素，浓淡最多差多少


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


def thin_cards(a, d):
    """薄片不是整齐的格子时：按位置和浓淡一起减面，完全透明的边不要。"""
    from meshoptimizer import simplifier
    F, I, Z = ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_uint), ctypes.c_size_t
    f = simplifier.lib.meshopt_simplifyWithAttributes                       # 它的 python 包忘了声明这个函数的参数，不补上会崩
    f.argtypes, f.restype = [I, I, Z, F, Z, Z, F, Z, F, Z, ctypes.POINTER(ctypes.c_ubyte), Z, ctypes.c_float, ctypes.c_uint, F], Z
    eye, px = a.eye()
    V, T, C = d['V'], d['T'], d['tone']
    T = T[C[T][..., 0].max(1) > .0015]
    piece = lite.pieces(V, T)[1][T[:, 0]]
    for k in np.unique(piece):
        u, f = np.unique(T[piece == k], return_inverse=True)
        v, c, f = V[u], C[u], f.reshape(-1, 3)
        size = float((v.max(0) - v.min(0)).max())
        error = SHEET_MOVE * max(np.linalg.norm(v - eye, axis=1).min(), 6.) / px / size
        dst = np.zeros(f.size, np.uint32)
        n = simplifier.simplify_with_attributes(dst, f.ravel().astype(np.uint32), np.ascontiguousarray(v, np.float32), np.ascontiguousarray(c[:, :1], np.float32),
                                                np.float32([error / SHEET_TONE]), target_index_count=6, target_error=error)
        if n:
            u, f = np.unique(dst[:n], return_inverse=True)
            yield v[u], f.reshape(-1, 3), c[u]


def own(V, T):
    """灯火和薄片的贴图坐标，见文件开头。"""
    n, piece = lite.pieces(V, T)
    low = np.full(n, np.inf)
    np.minimum.at(low, piece, V[:, 2])
    return np.stack([(piece * .618034) % 1, 1 - V[:, 2] + low[piece]], 1)       # glb 里 V 是倒着数的，先倒一次，进了引擎才是离最低处多高


def gather(a, hi, sheets, lines, taken, lit):
    """{件名: [(点, 面, 贴图坐标, 材质名, 顶点色, 法线)]}，后两样可以没有"""
    parts = collections.defaultdict(list)
    glow = a.glow
    home = lambda name, V: name if name.startswith(a.moving) else next(g for y, g in a.conf['groups'] if V[:, 1].mean() < y)
    for i, (sheet, _) in enumerate(sheets):
        for name, V, T, uv in sheet:
            d, drop = hi[name], taken.get(name)
            if drop is not None or set(glow) & set(d['mats']):              # 灯火、玻璃和线都另外画，这里不要
                other = np.isin(np.array(d['mats'])[d['mat']], glow)
                T = T[~(other if drop is None else other | drop)[faces_from(V, T, d)]]
            parts[home(name, V)].append((V, T, uv, f'图{i}', None, None))
    for name, d in hi.items():
        if a.is_air(d):
            for V, T, tone in fog_cards(d, a.by_name('air_grid', name)) if 'air_grid' in a.conf else thin_cards(a, d):
                parts[name].append((V, T, own(V, T), d['mats'][0], tone, None))
        if name in lit and name.startswith(a.floor):
            parts['镜面'].append((*lit[name], np.zeros((len(lit[name][0]), 2)), '镜面', None, None))
        for g in set(glow) & set(d['mats']):
            if name in lit:                                                 # 整件都发光的，用减过面的
                V, T = lite.weld(*lit[name])
            else:
                V, T = lite.used(d['V'], d['T'][np.array(d['mats'])[d['mat']] == g])
            parts[g if name in lit else name].append((V, T, own(V, T), g, None, None))
    for name, P, r, C in lines:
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


def look(a):
    """给引擎看的一张表。位置和方向已经换成引擎的（Y 朝上，-Z 往里）。"""
    c, shine = a.load('eye.pkl'), a.load('shine.pkl')
    turn = lambda v: [float(v[0]), float(v[2]), -float(v[1])]
    out = dict(camera=dict(at=turn(c['at']), right=turn(c['turn'][:, 0]), up=turn(c['turn'][:, 1]), back=turn(c['turn'][:, 2]), wide=2 * c['half'][0], shift=list(c['shift'])),
               air={m: shine[m] for m in a.air if shine[m]}, flat={m: shine[m] for m in a.glow if shine[m]})
    if 'floor' in a.conf:
        out['mirror'] = a.load('mirror.pkl')
    return out | a.conf.get('engine', {})


def main():
    a, path = lite.arena(), sys.argv[2]
    hi = a.load('hi.pkl')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = {n: build(n, bits, hi[n]['M'] if n in hi else np.eye(4)) for n, bits in gather(a, hi, a.load('sheets.pkl'), *a.load('threads.pkl'), a.load('glow.pkl')).items() if any(len(b[1]) for b in bits)}
    bpy.context.view_layer.update()
    for n, ob in obs.items():
        up = obs.get(hi[n]['parent']) if n in hi else None
        if up:
            m = ob.matrix_world.copy()
            ob.parent, ob.matrix_parent_inverse = up, up.matrix_world.inverted()
            ob.matrix_world = m
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_normals=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
    print(len(obs), '件', sum(len(o.data.polygons) for o in obs.values()), '个三角面')
    if 'engine' in a.conf:
        with open(os.path.join(os.path.dirname(path) or '.', '场地.json'), 'w', encoding='utf-8') as f:
            json.dump(look(a), f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
