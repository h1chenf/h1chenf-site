"""第一步：从场地的 .blend 里把每一件取成世界坐标的三角面。原文件只读，不改。

用法：blender-py pull.py 场地名
"""
import bpy
import numpy as np

import lite


def shine(m):
    """料子自己发多亮的光（线性，亮几倍已经乘上）。颜色是接了花纹算出来的就不管，返回 None。"""
    for n in m.node_tree.nodes:
        if n.type in ('EMISSION', 'BSDF_PRINCIPLED'):
            c, k = (n.inputs['Color'], n.inputs['Strength']) if n.type == 'EMISSION' else (n.inputs['Emission Color'], n.inputs['Emission Strength'])
            return None if c.is_linked or k.is_linked else [x * k.default_value for x in c.default_value[:3]]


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
        if a.is_air(d):                                                     # 雾片的浓淡存在顶点色里
            c = np.empty(len(m.vertices) * 4, np.float32)
            m.color_attributes['tone'].data.foreach_get('color', c)
            d['tone'] = c.reshape(-1, 4)
        out[o.name] = d
    a.save('hi.pkl', out)
    c = bpy.data.objects[a.conf['camera']]
    k, r = c.data.sensor_width / c.data.lens, s.render                      # 一米外画面有多宽
    a.save('eye.pkl', dict(at=list(c.matrix_world.translation), px=lite.SCREEN / k, turn=np.array(c.matrix_world.to_3x3()),
                           half=(k / 2, k / 2 * r.resolution_y / r.resolution_x), shift=(c.data.shift_x * k, c.data.shift_y * k)))
    a.save('shine.pkl', {m: shine(bpy.data.materials[m]) for m in a.air + a.glow})
    print(len(out), '件', sum(len(d['T']) for d in out.values()), '个三角面')


if __name__ == '__main__':
    main()
