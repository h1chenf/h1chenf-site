"""第六步：烘底色和朝向，去噪点的时候拿来当参考。不用管灯，全部高面并成一件，一遍只要二十几秒。

底色往四个方向各挪四分之一格烘四遍，再平均：滚边、花边、地砖缝只有一个像素宽，只烘一遍会断成一截一截。

用法：blender-py paint.py 场地名          四核上约十分钟
"""
import time

import bpy
import numpy as np

import bake
import lite

SHIFTS = ((-.25, -.25), (.25, .25), (-.25, .25), (.25, -.25))


def main():
    a, start = lite.arena(), time.time()
    s = bake.ready(a)
    for o in [o for o in s.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(o)
    highs = [bpy.data.objects[n] for n in sorted(set(a.load('where.pkl').values()))]
    for o in s.objects:
        o.select_set(o in highs)
    bpy.context.view_layer.objects.active = one = highs[0]
    bpy.ops.object.join()
    if one.data.uv_layers:
        one.data.uv_layers[0].active_render = True
    s.render.use_persistent_data = True
    for i in range(a.conf['atlases']):
        board = bake.Board(a, i)
        one_time = lambda kind, **k: board.bake({one}, kind, 1, light=False, **k)
        np.save(a.path(f'底色_{i}.npy'), one_time('DIFFUSE').astype(np.float16))
        np.save(a.path(f'法线_{i}.npy'), one_time('NORMAL').astype(np.float16))
        total, count = 0, 0
        for shift in SHIFTS:
            x = one_time('DIFFUSE', shift=shift)
            full = x[..., 3:] > .5
            total, count = total + np.nan_to_num(x[..., :3]) * full, count + full
        np.save(a.path(f'细底色_{i}.npy'), np.concatenate([total / np.maximum(count, 1), count / len(SHIFTS)], -1).astype(np.float16))
        for o in (board.low, board.cage):
            bpy.data.objects.remove(o)
        print('第', i, '张', round(time.time() - start), 's', flush=True)


if __name__ == '__main__':
    main()
