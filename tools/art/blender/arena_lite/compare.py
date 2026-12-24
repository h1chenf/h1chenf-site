"""对照：原场景从主镜头裸渲一张（没有雾、雾片、晕光，也没有配置里 skip 的件），和低面加烘好的图比。

用法：blender-py compare.py 场地名 输出.png          左边低面，右边原场景；每一件的明暗比打在屏幕上
"""
import os
import sys

import numpy as np

import lite

W, H = 1344, 768


def original(a):
    """原场景裸渲，存一份线性的，下次直接用。"""
    if not os.path.exists(a.path('裸渲.npy')):
        import bpy
        bpy.ops.wm.open_mainfile(filepath=a.blend())
        s = bpy.context.scene
        for o in s.objects:
            if o.type == 'MESH' and (a.conf['air'] in [m.name for m in o.data.materials] or any(c.name.startswith(tuple(a.conf['skip'])) for c in o.users_collection)):
                o.hide_render = True
        s.camera = bpy.data.objects[a.conf['camera']]
        s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.render.use_compositing = W, H, 32, False
        s.render.image_settings.file_format, s.render.image_settings.color_depth = 'OPEN_EXR', '32'
        s.render.filepath = a.path('裸渲.exr')
        if not os.path.exists(s.render.filepath):
            bpy.ops.render.render(write_still=True)
        import OpenEXR
        got = OpenEXR.File(a.path('裸渲.exr')).parts[0].channels
        np.save(a.path('裸渲.npy'), got['RGBA' if 'RGBA' in got else 'RGB'].pixels[..., :3])
    return np.load(a.path('裸渲.npy'))


def directions(a):
    """主镜头每个像素往哪看。"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=a.blend())
    c = bpy.data.objects[a.conf['camera']]
    f = c.data.lens / c.data.sensor_width * W
    x, y = np.meshgrid(np.arange(W) + .5 - W / 2 + c.data.shift_x * W, H / 2 - np.arange(H) - .5 + c.data.shift_y * W)
    D = np.stack([x / f, y / f, -np.ones_like(x)], -1).reshape(-1, 3) @ np.array(c.matrix_world.to_3x3()).T
    return D / np.linalg.norm(D, axis=1, keepdims=True)


def owners(a, D):
    """原场景里，每个像素先看到的是哪一件。线另外画，写成“线”。"""
    hi, taken = a.load('hi.pkl'), a.load('threads.pkl')[1]
    names = [n for n, d in hi.items() if a.conf['air'] not in d['mats']]
    own = np.concatenate([np.where(taken.get(n, np.zeros(len(hi[n]['T']), bool)), '线', n) for n in names] + [['']])
    return own[lite.rays([(hi[n]['V'], hi[n]['T']) for n in names]).run(np.repeat(a.eye()[0][None], len(D), 0).astype(np.float32), D.astype(np.float32))]


def inner(names):
    """上下左右两格之内都还是同一件的像素。边上两边差半个像素，比不准。"""
    q = names.reshape(H, W)
    return np.all([np.roll(q, s, axis) == q for s in (-2, -1, 1, 2) for axis in (0, 1)], 0).ravel()


def main():
    from PIL import Image
    a = lite.arena()
    ref, D = original(a), directions(a)
    V, T, U, S, N, o = [], [], [], [], [], 0
    for i, (sheet, _) in enumerate(a.load('sheets.pkl')):
        for name, v, t, uv in sheet:
            V.append(v)
            T.append(t + o)
            U.append(uv)
            S.append(np.full(len(t), i))
            N += [name] * len(t)
            o += len(v)
    V, T, U, S, N = np.concatenate(V), np.concatenate(T), np.concatenate(U), np.concatenate(S), np.array(N)
    hit = lite.rays([(V, T)]).run(np.repeat(a.eye()[0][None], len(D), 0).astype(np.float32), D.astype(np.float32), output=1)
    p, u, v = hit['primID'], hit['u'][:, None], hit['v'][:, None]
    t = T[p]
    uv = U[t[:, 0]] * (1 - u - v) + U[t[:, 1]] * u + U[t[:, 2]] * v
    out = np.zeros((W * H, 3), np.float32)
    for i in range(a.conf['atlases']):
        x = np.load(a.path(f'图{i}.npy'), mmap_mode='r')
        k = (p >= 0) & (S[p] == i)
        q = (uv[k] * len(x)).astype(int).clip(0, len(x) - 1)
        out[k] = x[q[:, 1], q[:, 0]]
    flat, names = ref.reshape(-1, 3), np.where(p >= 0, N[p], '')
    same = (names == owners(a, D)) & (names != '')
    names = np.where(same & inner(np.where(same, names, '')), names, '')                    # 前头挡着线的、挨着边的不算
    count = lambda n: (names == n).sum()
    for n in sorted(set(names) - {''}, key=count, reverse=True)[:40]:
        x, y = (q[names == n].mean() for q in (out, flat))
        print(n, count(n), '个像素  低面', x.round(4), ' 原来', y.round(4), ' 比', (x / y).round(2))
    Image.fromarray((lite.srgb(np.concatenate([out.reshape(H, W, 3), ref], 1)).clip(0, 1) * 255).astype(np.uint8)).save(sys.argv[2])


if __name__ == '__main__':
    main()
