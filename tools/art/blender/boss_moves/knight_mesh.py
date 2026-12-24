"""把白骑士成品（白骑士.blend，165 件）抽成 mesh.npz：每件的点、法线、面、贴图坐标、料子、部位；贴图取到 tex/。"""
import bpy, json, os, numpy as np, where
D = where.DATA + 'knight/'


def read(seq, key, shape, kind='f4'):
    a = np.zeros(int(np.prod(shape)), kind); seq.foreach_get(key, a); return a.reshape(shape)


def main():
    P = json.load(open(D + '部件和关节.json'))['部件']; bpy.ops.wm.open_mainfile(filepath=D + '白骑士.blend'); o, names = {}, []
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name not in P: continue
        i, m = len(names), ob.data; names.append(ob.name); m.calc_loop_triangles(); M = np.array(ob.matrix_world); k, t = len(m.loops), len(m.loop_triangles)
        V = read(m.vertices, 'co', (len(m.vertices), 3)) @ M[:3, :3].T + M[:3, 3]; F = read(m.loop_triangles, 'vertices', (t, 3), 'i4'); L = read(m.loop_triangles, 'loops', (t, 3), 'i4')
        n = np.zeros_like(V); n[read(m.loops, 'vertex_index', (k,), 'i4')] = read(m.corner_normals, 'vector', (k, 3)) @ M[:3, :3].T      # 出成品时每个点只有一条法线
        o.update({f'V{i}': V.astype('f4'), f'F{i}': F, f'N{i}': n.astype('f4'), f'U{i}': read(m.uv_layers[0].data, 'uv', (k, 2))[L]})
    np.savez(D + 'mesh.npz', names=np.array(names), part=np.array([P[n]['部位'] for n in names]), mat=np.array([P[n]['料子'] for n in names]), **o); os.makedirs(D + 'tex', exist_ok=True)
    for im in bpy.data.images:
        if im.packed_file: open(D + 'tex/' + os.path.basename(im.name), 'wb').write(im.packed_file.data)
    print(len(names), '件', sum(len(o[f'F{i}']) for i in range(len(names))), '面', '少了' if len(names) < len(P) else '', [n for n in P if n not in names], sorted(os.listdir(D + 'tex')))


main()
