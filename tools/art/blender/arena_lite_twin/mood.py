"""另一种光：场地不变，灯换一套再烘一遍（比如天窗的光收掉，只剩蜡烛）。模型、排图、底色都用原来的，只多出几张贴图。

在中间目录里另开一个小目录，放一份换过灯的 hires.blend，别的都连回原来的。之后把 ARENA_WORK 指过去，threads.py、verts.py、bake.py、tex.py 照跑。
配置里 moods 写每一种怎么换：lights 是灯名开头对应的倍数，sky 是天光的倍数，emit 是自己发光的料子的倍数；"" 是其余的。
只存它是第一套的几倍的话（night.py），图小一半就够：设 ARENA_SIZE=2048，底色和朝向这几张参考图也一起缩小。

用法：blender-py mood.py 场地名 哪一种          几秒钟，最后印出新目录
"""
import os
import pickle
import sys

import bpy
import numpy as np

import lite

GUIDES = ('底色', '法线', '细底色')
AGAIN = ('光', '图', '条色', 'threads', '夜')                               # 这些要重烘，别连回去：连着的话会把第一套的盖掉


def times(table, name):
    return next((k for n, k in table.items() if n and name.startswith(n)), table.get('', 1.0))


def shrink(x, size):
    """缩成 size 见方的。第四个数是这一格烘到没有，没烘到的不算进平均。"""
    k = len(x) // size
    x = np.nan_to_num(x.astype(np.float32)).reshape(size, k, size, k, 4)
    full = (x[..., 3:] > .5).astype(np.float32)
    n = full.sum((1, 3))
    return np.concatenate([(x[..., :3] * full).sum((1, 3)) / np.maximum(n, 1), n / k ** 2], -1).astype(np.float16)


def main():
    a, name = lite.arena(), sys.argv[2]
    m, there, size, small = a.conf['moods'][name], a.path(name), a.conf['size'], 1
    os.makedirs(there, exist_ok=True)
    for f in os.listdir(there):                                             # 上回连的先断开
        if os.path.islink(os.path.join(there, f)):
            os.remove(os.path.join(there, f))
    for f in os.listdir(a.work):
        old, new = a.path(f), os.path.join(there, f)
        if not f.endswith(('.pkl', '.npy', '.so')) or f.startswith(AGAIN):
            continue
        guide = np.load(old, mmap_mode='r') if f.startswith(GUIDES) else None
        if guide is not None and len(guide) != size:
            np.save(new, shrink(guide, size))
            small = size / len(guide)
        else:
            os.symlink(old, new)
    if small != 1:                                                          # 每米多少贴图像素，跟着一起降
        os.remove(os.path.join(there, 'sheets.pkl'))
        with open(os.path.join(there, 'sheets.pkl'), 'wb') as f:
            pickle.dump([(blocks, [k * small for k in texels]) for blocks, texels in a.load('sheets.pkl')], f)
    bpy.ops.wm.open_mainfile(filepath=a.path('hires.blend'))
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.data.energy *= times(m['lights'], o.name)
    for n in bpy.context.scene.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs['Strength'].default_value *= m['sky']
    for ma in bpy.data.materials:
        k = times(m['emit'], ma.name)
        for n in ma.node_tree.nodes if ma.node_tree else ():
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Emission Strength'].default_value *= k
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(there, 'hires.blend'), compress=False)
    print(there)


if __name__ == '__main__':
    main()
