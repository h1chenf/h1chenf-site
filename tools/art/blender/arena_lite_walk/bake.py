"""第七步：把原场景里“最后看到的颜色”（灯、影子、反光、花纹、缝里的深浅都算上）烘到低面的贴图上。

原灯、原材质、原来的高面都在场，低面只当接收的板子。反光按主镜头的位置算。
雾不烘，游戏里按距离算。

用法：blender-py bake.py 场地名 第几张 [第几轮]
第 0 轮烘全部；后面几轮只烘配置里 more 点名的件（亮的白布，噪点最显眼）。每一轮的采样在配置的 samples 里。
四核上一张 4096 的图：第 0 轮（8 次采样）约 5 分钟，第 1 轮（24 次，只有白布）1 到 4 分钟。
"""
import sys
import time

import bpy
import numpy as np

import lite

REACH = 1.6                                     # 从低面外头多远开始往里找高面（画面上的像素）


class Board:
    """第 i 张图的接收板：低面、外头一圈笼子、要写进去的图。names：只要这些开头的件；view：只要归这个镜头管的件。"""

    def __init__(self, a, i, names=('',), view=None):
        self.sheet = [b for b in a.load('sheets.pkl')[i][0] if b[0].startswith(tuple(names)) and (view is None or a.by_name('views', b[0]) == view)]
        self.size = a.conf['size']
        if not self.sheet:
            return
        px = a.eye()[1]
        V, T, U, o = [], [], [], 0
        for _, v, t, uv in self.sheet:
            V.append(v)
            T.append(t + o)
            U.append(uv)
            o += len(v)
        V, T, self.uv = (np.concatenate(x) for x in (V, T, U))
        away = REACH * np.maximum(a.far(V), 6) / px
        self.faces = T
        self.low = bpy.data.objects.new('低', lite.new_mesh('低', V, T, self.uv))
        self.cage = bpy.data.objects.new('笼', lite.new_mesh('笼', V + lite.smooth_normals(V, T) * away[:, None], T, self.uv))
        for ob in (self.low, self.cage):
            bpy.context.scene.collection.objects.link(ob)
        self.cage.hide_render = True
        self.low.visible_shadow = self.low.visible_diffuse = self.low.visible_glossy = self.low.visible_transmission = False
        self.image = bpy.data.images.new('烘', self.size, self.size, float_buffer=True, alpha=True)
        self.image.colorspace_settings.name = 'Linear Rec.709'
        ma = bpy.data.materials.new('低')
        node = ma.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = self.image
        ma.node_tree.nodes.active = node
        self.low.data.materials.append(ma)

    def bake(self, highs, kind, samples, light=True, shift=(0, 0)):
        """从 highs 这些高面往板子上烘一遍，返回 (高, 宽, 4)。shift：贴图坐标挪几分之几格。"""
        s = bpy.context.scene
        uv = self.uv + np.array(shift) / self.size
        self.low.data.uv_layers['uv'].data.foreach_set('uv', uv[self.faces.ravel()].astype(np.float32).ravel())
        self.low.data.update()
        for ob in s.objects:
            ob.select_set(ob is self.low or ob in highs)
        bpy.context.view_layer.objects.active = self.low
        b = s.render.bake
        b.view_from, b.normal_space, b.use_pass_color = 'ACTIVE_CAMERA', 'OBJECT', True
        b.use_pass_direct = b.use_pass_indirect = light
        s.cycles.samples = samples
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, use_cage=True, cage_object=self.cage.name, margin=0, use_clear=True)
        x = np.empty(self.size * self.size * 4, np.float32)
        self.image.pixels.foreach_get(x)
        return x.reshape(self.size, self.size, 4)


def ready(a):
    """打开备好的高面场景，设好渲染。"""
    bpy.ops.wm.open_mainfile(filepath=a.path('hires.blend'))
    s = bpy.context.scene
    s.camera = bpy.data.objects[a.conf['camera']]
    s.render.engine = 'CYCLES'
    s.cycles.use_denoising = s.cycles.use_adaptive_sampling = False
    return s


def main():
    a = lite.arena()
    i, turn, start = int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0, time.time()
    s = ready(a)
    s.cycles.seed = turn
    where, total = a.load('where.pkl'), None
    views = sorted(set(a.conf['views'].values())) if 'views' in a.conf else [None]     # 反光按哪个镜头看到的算：走到哪一段，用那一段的镜头
    for view in views:
        if view:
            s.camera = bpy.data.objects[view]
        board = Board(a, i, a.conf['more'] if turn else ('',), view)
        if board.sheet:
            highs = {bpy.data.objects[n] for n in {where[c[0]] for c in board.sheet}}
            x = board.bake(highs, 'COMBINED', a.conf['samples'][turn])
            total = x if total is None else np.where(x[..., 3:] > total[..., 3:], x, total)
            for o in (board.low, board.cage):
                bpy.data.objects.remove(o)
            bpy.data.images.remove(board.image)
    if total is not None:
        np.save(a.path(f'光{turn}_{i}.npy'), total.astype(np.float16))
    print('第', i, '张 第', turn, '轮', round(time.time() - start), 's')


if __name__ == '__main__':
    main()
