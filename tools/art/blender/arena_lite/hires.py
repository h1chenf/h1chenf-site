"""第四步：给烘图备一份高面的 .blend，存在中间目录里，原文件不动。

- 里外反的面翻正（见 orient.py）。
- 受同一批灯照、挡同一批灯的件并成一件：烘图时每件都要把整个场景重新备一遍，三百件要半小时，并成十几件只要半分钟。
  并之前把每件自己的坐标存成属性，木纹、布纹这些按物体坐标长的花纹才不会变。
- 雾片不烘，默认整片拿掉；配置里 mirror 点名的料子留着，地上的倒影里要有它们。

用法：blender-py hires.py 场地名          约一分钟
"""
import collections

import bpy
import bmesh                                    # 要排在 bpy 后面，不然找不到
import numpy as np

import lite
import orient

COORD = '物坐标'


def turn(me, tris):
    """tris：每个三角面要不要翻。翻的和没翻的之间断开，免得平滑法线抵掉。"""
    me.calc_loop_triangles()
    of = np.empty(len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get('polygon_index', of)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    faces = [bm.faces[i] for i in np.unique(of[tris])]
    turned = set(faces)
    edge = {e for f in faces for e in f.edges if any(g not in turned for g in e.link_faces)}
    if edge:
        bmesh.ops.split_edges(bm, edges=list(edge))
    bmesh.ops.reverse_faces(bm, faces=faces)
    bm.to_mesh(me)
    bm.free()


SEEN = ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow')           # 弹来弹去的光、倒影、影子里算不算它


def main():
    a = lite.arena()
    hi = a.load('hi.pkl')
    flip = orient.flips(a, {n: (d['V'], d['T']) for n, d in hi.items() if not a.is_air(d)})
    bpy.ops.wm.open_mainfile(filepath=a.blend())
    s = bpy.context.scene
    mirror = [o for o in s.objects if o.type == 'MESH' and {m.name for m in o.data.materials} & set(a.conf.get('mirror', ()))]
    for o in [o for o in s.objects if o.type == 'MESH' and o.name not in flip and o not in mirror]:         # 雾片、比大小的人
        bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        for n in [n for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == 'TEX_COORD']:
            c = m.node_tree.nodes.new('ShaderNodeAttribute')
            c.attribute_name = COORD
            for link in list(n.outputs['Object'].links):
                m.node_tree.links.new(c.outputs['Vector'], link.to_socket)
    links = [o.light_linking for o in s.objects if o.type == 'LIGHT']
    only = [c for q in links for c in (q.receiver_collection, q.blocker_collection) if c]           # 只照谁、只被谁挡
    groups = collections.defaultdict(list)
    for o in s.objects:
        if o.type == 'MESH' and o not in mirror:
            groups[tuple(c.name for c in only if o.name in c.objects), tuple(getattr(o, k) for k in SEEN), o.name.startswith(a.floor)].append(o)
    where = {}
    for i, ((lit, seen, _), objs) in enumerate(groups.items()):
        for o in objs:
            where[o.name] = f'高_{i}'
            if o.data.users > 1:
                o.data = o.data.copy()
            if flip[o.name].any():
                turn(o.data, flip[o.name])
            v = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get('co', v)
            o.data.attributes.new(COORD, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v)
        big = bpy.data.objects.new(f'高_{i}', bpy.data.meshes.new('高'))
        s.collection.objects.link(big)
        for c in lit:
            bpy.data.collections[c].objects.link(big)
        for k, v in zip(SEEN, seen):
            setattr(big, k, v)
        for o in s.objects:
            o.select_set(False)
        for o in objs:
            m = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = m
            o.hide_select = o.hide_viewport = False
            o.select_set(True)
        big.select_set(True)
        bpy.context.view_layer.objects.active = big
        bpy.ops.object.join()
        if big.data.uv_layers:                                              # 并完以后要重新点名用哪套贴图坐标（大理石用）
            big.data.uv_layers[0].active_render = True
    a.save('where.pkl', where)
    bpy.ops.wm.save_as_mainfile(filepath=a.path('hires.blend'), compress=False)
    print(len(where), '件并成', len(groups), '件，翻正', int(sum(f.sum() for f in flip.values())), '个面')


if __name__ == '__main__':
    main()
