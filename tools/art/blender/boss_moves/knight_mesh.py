"""把白骑士灰模的 165 件抽成 npz：每件的顶点、面、料子、骨头。"""
import bpy, json, numpy as np, where
D = where.DATA + 'knight/'; J = json.load(open(D + '部件和关节.json')); bpy.ops.wm.open_mainfile(filepath=D + '白骑士_灰模.blend'); o = {}; names = []
dg = bpy.context.evaluated_depsgraph_get()
for ob in bpy.data.objects:
    if ob.type != 'MESH': continue
    e = ob.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); V = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get('co', V); M = np.array(ob.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; T = np.zeros(len(m.loop_triangles) * 3, int); m.loop_triangles.foreach_get('vertices', T); sm = np.zeros(len(m.polygons), bool); m.polygons.foreach_get('use_smooth', sm)
    i = len(names); names.append(ob.name); o[f'V{i}'] = V.astype('f4'); o[f'F{i}'] = T.reshape(-1, 3).astype('i4'); e.to_mesh_clear()
P = J['部件']; o['names'] = np.array(names); o['part'] = np.array([P[n]['部位'] if n in P else '?' for n in names]); o['mat'] = np.array([P[n]['料子'] if n in P else '?' for n in names]); np.savez(D + 'mesh.npz', **o); print(len(names), [n for n in names if n not in P], sum(len(o[f'F{i}']) for i in range(len(names)))); print(json.dumps(J['关节_米'], ensure_ascii=False)[:2500])
import collections
for n in ('盾框', '骑枪', '披风', '前襟', '胯布_L', '褶布_L', '玻璃_中2'): i = names.index(n); V = o[f'V{i}']; print(n, V.min(0).round(2), V.max(0).round(2))
