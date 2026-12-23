"""第一步：从场地的 .blend 里把每一件取成世界坐标的三角面。原文件只读，不改。

用法：blender-py pull.py 场地名
"""
import bpy
import numpy as np

import lite


def main():
    a = lite.arena()
    bpy.ops.wm.open_mainfile(filepath=a.blend())
    s = bpy.context.scene
    skip = {o.name for c in s.collection.children if c.name.startswith(tuple(a.conf['skip'])) for o in c.objects}
    out = {}
    for o in s.objects:
        if o.type != 'MESH' or o.name in skip:
            continue
        m = o.data
        m.calc_loop_triangles()
        V = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get('co', V)
        T = np.empty(len(m.loop_triangles) * 3, np.int32)
        m.loop_triangles.foreach_get('vertices', T)
        k = np.empty(len(m.loop_triangles), np.int32)
        m.loop_triangles.foreach_get('material_index', k)
        M = np.array(o.matrix_world)
        d = dict(V=(V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(np.float32), T=T.reshape(-1, 3), mat=k, mats=[x.name for x in m.materials], M=M, parent=o.parent.name if o.parent else '')
        if a.air & set(d['mats']):                                      # 雾片的浓淡存在顶点色里
            c = np.empty(len(m.vertices) * 4, np.float32)
            m.color_attributes['tone'].data.foreach_get('color', c)
            d['tone'] = c.reshape(-1, 4)
        elif o.name.startswith(tuple(a.conf.get('by_vertex', ('\0',)))):     # 颜色存在点上的件，烘的时候要用原来的深浅
            c = np.empty(len(m.vertices) * 4, np.float32)
            m.color_attributes['tone'].data.foreach_get('color', c)
            d['tone'] = c.reshape(-1, 4)
        out[o.name] = d
    a.save('hi.pkl', out)
    c = bpy.data.objects[a.conf['camera']]
    view = lambda c: dict(at=list(c.matrix_world.translation), turn=np.array(c.matrix_world.to_3x3()).tolist(), lens=c.data.lens / c.data.sensor_width, shift=[c.data.shift_x, c.data.shift_y])
    a.save('eye.pkl', dict(view(c), px=c.data.lens / c.data.sensor_width * lite.SCREEN, more={n: view(bpy.data.objects[n]) for n in a.conf.get('cameras', [])}))
    print(len(out), '件', sum(len(d['T']) for d in out.values()), '个三角面')


if __name__ == '__main__':
    main()
