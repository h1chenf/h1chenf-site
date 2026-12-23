"""轻量版，第二步：把原场景里最后看到的颜色（灯、影子、反光、花纹、缝里的深浅）烘到低面的贴图上。

原灯、原材质、原来的高面都在场，低面只当接收的板子。
“图”那一组照图上的镜头烘；“侧”那一组用平行的侧面镜头烘，靠镜头那排藏起来，和做细版出图时一样。
地面单独一张：最上头一条按图上的镜头投影着贴，画面上一个像素正好对一个多贴图像素；底下两条是侧面用的，长廊对半切开。
雾不烘，游戏里按距离算。

用法：light_bake.py 备               把高面并成几件，存一份 .blend，约一分钟
      light_bake.py 底 第几张        底色和朝向，去噪点时当参考
      light_bake.py 光 第几张 采样   光
      light_bake.py 地 采样          地面那张：底色、光一起烘
      light_bake.py 图 第几张        去噪点，存成 图N.png；还有 地 和 天。要先设 LD_LIBRARY_PATH，见 light.sh
"""
import math
import os
import pickle
import sys
import time

import numpy as np

import plan as p
import light
from light import OUT, SIZE, lite

REACH = 1.7                                     # 从低面外头多远开始往里找高面（画面上的像素）
SHIFTS = ((-.25, -.25), (.25, .25), (-.25, .25), (.25, -.25))
SAMPLES = 12
PITCH = dict(侧=6.0, 地=-6.6)                   # 平行的侧面镜头往上（下）斜几度：墙和柱子大半在镜头上头，地在底下
# 地面那张图
FW, FH = SIZE, SIZE // 2
FA = 1.33 * light.WIDE * SIZE / 4096            # 图上的角度：1344 宽的画面里一个像素配几个贴图像素
FA_BOX = (-100, 500, 1444, 800)                 # 这一条装下画面里的哪一块（左、上、右、下）
FB_X, FB_Y = (-3.0, 28.5, 60.0), (-p.FLOOR_OUT + .06, p.HALF + .12)
FB_K = (108 * SIZE / 4096, 72 * SIZE / 4096)    # 侧面：顺着廊、横着廊，一米几个贴图像素
FB_TOP = [round((580 + 612 * i) * SIZE / 4096) for i in (0, 1)]


# ---------- 备高面 ----------
def prepare():
    import bpy
    import scene
    t = time.time()
    scene.build()
    s = bpy.context.scene
    s.compositing_node_group = None
    s.view_layers.remove(s.view_layers['天'])
    bpy.data.objects.remove(bpy.data.objects['天'])
    for o in [o for o in bpy.data.objects if o.get('只在') == '侧']:                                 # 飞着的线不进贴图，留一份投影子就够
        bpy.data.objects.remove(o)
    for m in bpy.data.materials:                                                                  # 并成一件以后没有各自的物体坐标了，先存成属性
        for n in [n for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == 'TEX_COORD']:
            a = m.node_tree.nodes.new('ShaderNodeAttribute')
            a.attribute_name = '物坐标'
            for x in list(n.outputs['Object'].links):
                m.node_tree.links.new(a.outputs['Vector'], x.to_socket)
    kind = lambda o: '高_地' if o.name == '地面_地' else '高_线' if light.loose(o.name, o.data.materials[0].name) else '高_近' if scene.hidden(o.name, np.array(o.matrix_world)) else '高_余'
    for name in ('高_地', '高_线', '高_近', '高_余'):
        objs = [o for o in bpy.data.collections['物件'].objects if not o.name.startswith('高_') and kind(o) == name]
        for o in objs:
            if o.data.users > 1:
                o.data = o.data.copy()
            v = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get('co', v)
            o.data.attributes.new('物坐标', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v)
            if o.matrix_world.determinant() < 0:                                                  # 镜像摆的件并进去面会朝里，光从背后打，烘出来是黑的
                o.data.flip_normals()
        big = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        bpy.data.collections['物件'].objects.link(big)
        for o in s.objects:
            o.select_set(o is big or o in objs)
        bpy.context.view_layer.objects.active = big
        bpy.ops.object.join()
        print(name, len(objs), '件', len(big.data.polygons), '面', round(time.time() - t), 's', flush=True)
    p.PIC.make('图')
    for n, deg in PITCH.items():
        c = bpy.data.cameras.new('平_' + n)
        o = bpy.data.objects.new('平_' + n, c)
        s.collection.objects.link(o)
        c.type, c.ortho_scale = 'ORTHO', 60
        o.location, o.rotation_euler = (28, -60, 2.05 - 42 * math.tan(math.radians(deg))), (math.pi / 2 + math.radians(deg), 0, 0)
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/高.blend', compress=False)


def open_high(view, near):
    """view：照哪个镜头烘。near：靠镜头那排在不在。"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=f'{OUT}/高.blend')
    s = bpy.context.scene
    s.camera = bpy.data.objects[view]
    s.cycles.use_denoising = s.cycles.use_adaptive_sampling = False
    s.render.use_persistent_data = True
    bpy.data.objects['高_近'].hide_render = not near
    import paint
    paint.floor_tone(not near)
    return s


# ---------- 接收的板子 ----------
class Board:
    def __init__(self, V, T, uv, away, w, h):
        """V、T、uv：低面。away：每个点的笼子往外撑多远。"""
        import bpy
        self.T, self.uv, self.w, self.h = T, uv, w, h
        self.low = bpy.data.objects.new('低', lite.new_mesh('低', V, T, uv))
        self.cage = bpy.data.objects.new('笼', lite.new_mesh('笼', V + lite.smooth_normals(V, T) * np.reshape(away, (-1, 1)), T, uv))
        for o in (self.low, self.cage):
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = o is self.cage
        self.low.visible_shadow = self.low.visible_diffuse = self.low.visible_glossy = self.low.visible_transmission = False
        self.image = bpy.data.images.new('烘', w, h, float_buffer=True, alpha=True)
        self.image.colorspace_settings.name = 'Linear Rec.709'
        ma = bpy.data.materials.new('低')
        ma.use_nodes = True
        n = ma.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = self.image
        ma.node_tree.nodes.active = n
        self.low.data.materials.append(ma)

    def bake(self, highs, kind, samples, light=True, shift=(0, 0), seed=0):
        import bpy
        s = bpy.context.scene
        self.low.data.uv_layers['uv'].data.foreach_set('uv', (self.uv + np.array(shift) / (self.w, self.h))[self.T.ravel()].astype(np.float32).ravel())
        self.low.data.update()
        for o in s.objects:
            o.select_set(o is self.low or o.name in highs)
        bpy.context.view_layer.objects.active = self.low
        b = s.render.bake
        b.view_from, b.normal_space, b.use_pass_color = 'ACTIVE_CAMERA', 'OBJECT', True
        b.use_pass_direct = b.use_pass_indirect = light
        s.cycles.samples, s.cycles.seed = samples, seed
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, use_cage=True, cage_object=self.cage.name, margin=0, use_clear=True)
        x = np.empty(self.w * self.h * 4, np.float32)
        self.image.pixels.foreach_get(x)
        return x.reshape(self.h, self.w, 4)

    def paint(self, highs):
        """(底色, 朝向, 细底色)：细底色错开四分之一格烘四遍再平均，细条才不断。不管灯，别的件先藏起来，省时间。"""
        import bpy
        for o in bpy.context.scene.objects:
            if o.type in ('MESH', 'LIGHT') and o is not self.low and o.name not in highs:
                o.hide_render = True
        one = lambda kind, **q: self.bake(highs, kind, 1, light=False, **q)
        a, n, total, count = one('DIFFUSE'), one('NORMAL'), 0, 0
        for q in SHIFTS:
            x = one('DIFFUSE', shift=q)
            m = x[..., 3:] > .5
            total, count = total + np.nan_to_num(x[..., :3]) * m, count + m
        return a, n, np.concatenate([total / np.maximum(count, 1), count / len(SHIFTS)], -1)


def sheet_board(i):
    blocks, _ = pickle.load(open(f'{OUT}/sheets.pkl', 'rb'))[i]
    V, T, U, o = [], [], [], 0
    for _, v, t, uv in blocks:
        V.append(v)
        T.append(t + o)
        U.append(uv)
        o += len(v)
    V, T, U = np.concatenate(V), np.concatenate(T), np.concatenate(U)
    side = blocks[0][0].endswith('@侧')
    px = np.maximum(np.maximum(light.dense(V, '图'), light.dense(V, '侧')), 12)
    s = open_high('平_侧' if side else '图', not side)
    return s, Board(V, T, U, REACH / px, SIZE, SIZE), ['高_余'] + ['高_近'] * (not side)


# ---------- 地 ----------
def floors():
    """地面的低面：[(名字, 点, 面, 贴图坐标)]。贴图坐标从左下角起。"""
    def grid(X, Y, U, V_):
        n, m = X.shape
        q = np.arange(n * m).reshape(n, m)
        a, b, c, d = q[:-1, :-1].ravel(), q[1:, :-1].ravel(), q[1:, 1:].ravel(), q[:-1, 1:].ravel()
        P, T = np.stack([X, Y, 0 * X], -1).reshape(-1, 3).astype(np.float32), np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        area = lite.face_normals(P, T)
        T = np.where(area[:, 2:] < 0, T[:, ::-1], T)[np.abs(area[:, 2]) > 1e-7]
        uv = np.stack([U / FW, 1 - V_ / FH], -1).reshape(-1, 2)
        u, i = np.unique(T, return_inverse=True)
        return P[u], i.reshape(-1, 3), uv[u]
    c, (l, t, r, b) = p.PIC, FA_BOX
    X = np.geomspace(c.f * c.at[2] / (b - c.cy), c.f * c.at[2] / (t - c.cy), 70)                   # 一排一排，远近按比例
    x = np.linspace(l, r, 40)
    Y = np.clip(c.at[1] - (x[None] - c.cx) * X[:, None] / c.f, *FB_Y)
    X = np.repeat(X[:, None], len(x), 1)
    out = [('近_地', *grid(X, Y, (c.cx + (c.at[1] - Y) * c.f / X - l) * FA + 2, (c.cy + c.at[2] * c.f / X - t) * FA + 2))]
    for i in (0, 1):
        X, Y = np.meshgrid(np.linspace(FB_X[i], FB_X[i + 1], 22), np.linspace(*FB_Y, 8), indexing='ij')
        out.append((f'余_地{i + 1}', *grid(X, Y, (X - FB_X[i]) * FB_K[0] + 2, FB_TOP[i] + (FB_Y[1] - Y) * FB_K[1])))
    return out


def bake_floor(samples):
    t = time.time()
    F = floors()
    for view, near, parts in (('图', True, F[:1]), ('平_地', False, F[1:])):
        open_high(view, near)
        V, T, U, o = [], [], [], 0
        for _, v, q, uv in parts:
            V.append(v)
            T.append(q + o)
            U.append(uv)
            o += len(v)
        B = Board(np.concatenate(V), np.concatenate(T), np.concatenate(U), .02, FW, FH)
        k = view[-1]
        np.save(f'{OUT}/地光_{k}.npy', B.bake(['高_地'], 'COMBINED', samples).astype(np.float16))
        np.savez(f'{OUT}/地底_{k}.npz', a=B.paint(['高_地'])[2].astype(np.float16))
        print('地', view, round(time.time() - t), 's', flush=True)


# ---------- 去噪点，存图 ----------
class Box:
    """给 arena_lite 的 tex.py、smooth.py 看的那几样。"""

    def __init__(self, samples):
        self.conf = dict(size=SIZE, samples=[samples])

    def path(self, n):
        return f'{OUT}/{n}'


def save(x, name):
    from PIL import Image
    import paint
    x = paint.shoulder(x)
    grain = np.random.default_rng(3).random(x.shape[:2] + (1,), np.float32)                     # 撒一点点颗粒，大片的灰才不出条带
    Image.fromarray(np.clip(lite.srgb(x) * 255 + grain, 0, 255).astype(np.uint8)[::-1]).save(f'{OUT}/{name}.png')


def finish(what):
    if what == '天':
        import weather
        return save(np.load(weather.FILE)[::-1], '天')
    import tex
    if what != '地':
        i = int(what)
        x = tex.sheet(Box(SAMPLES), i, *pickle.load(open(f'{OUT}/sheets.pkl', 'rb'))[i])
        return save(x, f'图{i}')
    from scipy.ndimage import distance_transform_edt
    out, on = np.zeros((FH, FW, 3), np.float32), np.zeros((FH, FW), bool)
    for k in '图地':
        a, c = np.load(f'{OUT}/地底_{k}.npz')['a'].astype(np.float32), np.nan_to_num(np.load(f'{OUT}/地光_{k}.npy').astype(np.float32))
        m = (c[..., 3] > .5) & (a[..., 3] > .2)
        j = distance_transform_edt(~m, return_distances=False, return_indices=True)
        A, C = a[..., :3][j[0], j[1]], c[..., :3][j[0], j[1]]
        clean = tex.denoise(np.ascontiguousarray(C / (A + .1), np.float32)) * (A + .1)
        out[m], on[m] = clean[m], True
    j = distance_transform_edt(~on, return_distances=False, return_indices=True)
    save(out[j[0], j[1]], '地')


def main():
    what, t = sys.argv[1], time.time()
    if what == '备':
        return prepare()
    if what == '地':
        return bake_floor(int(sys.argv[2]))
    if what == '图':
        return finish(sys.argv[2])
    i = int(sys.argv[2])
    _, B, highs = sheet_board(i)
    if what == '底':
        for n, x in zip(('底色', '法线', '细底色'), B.paint(highs)):
            np.save(f'{OUT}/{n}_{i}.npy', x.astype(np.float16))
    else:
        np.save(f'{OUT}/光0_{i}.npy', B.bake(highs, 'COMBINED', int(sys.argv[3]) if len(sys.argv) > 3 else SAMPLES).astype(np.float16))
    print('第', i, '张', what, round(time.time() - t), 's', flush=True)


if __name__ == '__main__':
    main()
