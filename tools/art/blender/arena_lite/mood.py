"""另一种光：场地不变，灯换一套再烘一遍（比如天窗的光收掉，只剩蜡烛）。模型、排图、底色都用原来的，只多出几张贴图。

在中间目录里另开一个小目录，放一份换过灯的 hires.blend，别的都连回原来的。之后把 ARENA_WORK 指过去，bake.py、tex.py 照跑。
配置里 moods 写每一种怎么换：lights 是灯名开头对应的倍数，sky 是天光的倍数，emit 是自己发光的料子的倍数；"" 是其余的。

用法：blender-py mood.py 场地名 哪一种          几秒钟，最后印出新目录
"""
import os
import sys

import bpy

import lite


def times(table, name):
    return next((k for n, k in table.items() if n and name.startswith(n)), table.get('', 1.0))


def main():
    a, name = lite.arena(), sys.argv[2]
    m, there = a.conf['moods'][name], a.path(name)
    os.makedirs(there, exist_ok=True)
    for f in os.listdir(a.work):                                            # 光是要重烘的，别的都一样
        old, new = a.path(f), os.path.join(there, f)
        if f.endswith(('.pkl', '.npy', '.so')) and not f.startswith(('光', '图', '条色')) and not os.path.lexists(new):
            os.symlink(old, new)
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
