"""对照：原场景从主镜头裸渲一张（没有雾、雾片、晕光），和低面加烘好的图比。

用法：blender-py compare.py 场地名 输出.png [镜头名]          左边低面，右边原场景；每一件的明暗比打在屏幕上
"""
import os
import sys

import numpy as np

import lite

W, H = 1344, 768


def original(a, cam):
    """原场景裸渲，存一份线性的，下次直接用。"""
    keep = a.path(f'裸渲_{cam}.npy')
    if not os.path.exists(keep) or os.path.getmtime(keep) < os.path.getmtime(a.blend()):
        import bpy
        bpy.ops.wm.open_mainfile(filepath=a.blend())
        s = bpy.context.scene
        for o in s.objects:
            if o.type == 'MESH' and a.air & {m.name for m in o.data.materials}:
                o.hide_render = True
        s.camera = bpy.data.objects[cam]
        s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.render.use_compositing = W, H, 32, False
        s.render.image_settings.file_format, s.render.image_settings.color_depth = 'OPEN_EXR', '32'
        s.render.filepath = a.path('裸渲.exr')
        bpy.ops.render.render(write_still=True)
        import OpenEXR
        c = OpenEXR.File(a.path('裸渲.exr')).parts[0].channels
        np.save(keep, c['RGBA' if 'RGBA' in c else 'RGB'].pixels[..., :3])                    # 场景存的是带不带透明度的，两种都有
    return np.load(keep)


def directions(a, cam):
    """镜头在哪、每个像素往哪看。"""
    c = a.load('eye.pkl')
    c = c if cam == a.conf['camera'] else c['more'][cam]
    f = c['lens'] * W
    x, y = np.meshgrid(np.arange(W) + .5 - W / 2 + c['shift'][0] * W, H / 2 - np.arange(H) - .5 + c['shift'][1] * W)
    D = np.stack([x / f, y / f, -np.ones_like(x)], -1).reshape(-1, 3) @ np.array(c['turn']).T
    return np.repeat(np.array(c['at'])[None], len(D), 0).astype(np.float32), (D / np.linalg.norm(D, axis=1, keepdims=True)).astype(np.float32)


def owners(a, O, D):
    """原场景里，每个像素先看到的是哪一件。线另外画，写成“线”。"""
    hi, taken = a.load('hi.pkl'), a.load('threads.pkl')[1]
    names = [n for n, d in hi.items() if not a.air & set(d['mats'])]
    own = np.concatenate([np.where(taken.get(n, np.zeros(len(hi[n]['T']), bool)), '线', n) for n in names] + [['']])
    return own[lite.rays([(hi[n]['V'], hi[n]['T']) for n in names]).run(O, D)]


def inner(names):
    """上下左右两格之内都还是同一件的像素。边上两边差半个像素，比不准。"""
    q = names.reshape(H, W)
    return np.all([np.roll(q, s, axis) == q for s in (-2, -1, 1, 2) for axis in (0, 1)], 0).ravel()


def main():
    from PIL import Image
    a = lite.arena()
    cam = sys.argv[3] if len(sys.argv) > 3 else a.conf['camera']
    ref, (O, D) = original(a, cam), directions(a, cam)
    V, T, U, S, N, o = [], [], [], [], [], 0
    for i, (sheet, _) in enumerate(a.load('sheets.pkl')):
        for name, v, t, uv in sheet:
            V.append(v)
            T.append(t + o)
            U.append(uv)
            S.append(np.full(len(t), i))
            N += [name] * len(t)
            o += len(v)
    C = [np.zeros((o, 3), np.float32)]
    for name, (v, t, c) in (a.load('条色.pkl') if a.conf.get('by_vertex') else {}).items():        # 颜色存在点上的
        V.append(v)
        T.append(t + o)
        U.append(np.zeros((len(v), 2)))
        S.append(np.full(len(t), -1))
        C.append(np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92))
        N += [name] * len(t)
        o += len(v)
    V, T, U, S, N, C = np.concatenate(V), np.concatenate(T), np.concatenate(U), np.concatenate(S), np.array(N), np.concatenate(C)
    hit = lite.rays([(V, T)]).run(O, D, output=1)
    p, u, v = hit['primID'], hit['u'][:, None], hit['v'][:, None]
    t = T[p]
    uv = U[t[:, 0]] * (1 - u - v) + U[t[:, 1]] * u + U[t[:, 2]] * v
    out = np.where(((p >= 0) & (S[p] < 0))[:, None], C[t[:, 0]] * (1 - u - v) + C[t[:, 1]] * u + C[t[:, 2]] * v, 0).astype(np.float32)
    for i in range(a.conf['atlases']):
        x = np.load(a.path(f'图{i}.npy'), mmap_mode='r')
        k = (p >= 0) & (S[p] == i)
        q = (uv[k] * len(x)).astype(int).clip(0, len(x) - 1)
        out[k] = x[q[:, 1], q[:, 0]]
    flat, names = ref.reshape(-1, 3), np.where(p >= 0, N[p], '')
    same = (names == owners(a, O, D)) & (names != '')
    names = np.where(same & inner(np.where(same, names, '')), names, '')                    # 前头挡着线的、挨着边的不算
    count = lambda n: (names == n).sum()
    for n in sorted(set(names) - {''}, key=count, reverse=True)[:40]:
        x, y = (q[names == n].mean() for q in (out, flat))
        print(n, count(n), '个像素  低面', x.round(4), ' 原来', y.round(4), ' 比', (x / y).round(2))
    Image.fromarray((lite.srgb(np.concatenate([out.reshape(H, W, 3), ref], 1)).clip(0, 1) * 255).astype(np.uint8)).save(sys.argv[2])


if __name__ == '__main__':
    main()
