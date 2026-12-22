"""把各部分拼成一整台：parts() 给出每一件（在哪个集合、网格、材质、摆在哪），place() 放进 Blender 场景。
能单独动的都是单独的物体，原点就在转轴上：裙子在脖子断口，吊线在滑轮，弦轮在轮心，幕布在挂杆。"""
import math, numpy as np, bpy
import arch, dress, gate, hall, kit as k, look, musicbox as mb, rigging, wax, worktable
from kit import M, A
CLOTH = dict(黑幕_左='黑幕', 黑幕_右='黑幕', 白幕_左='白幕', 白幕_右='白幕', 后幕_左='灰幕', 后幕_右='黑幕', 楣幕_左1='黑幕', 楣幕_左2='黑幕', 楣幕_右1='黑幕', 楣幕_右2='黑幕')
SOFT = {'黑幕', '白幕', '灰幕', '白布', '灰布', '黑布', '蜡'}      # 整件都抹平，不留硬边的


class Part:
    """一件：meshes 是 [(网格, 材质)]；at 是平移列表（一份网格摆好几处）；frame 是 (3×3 行向量基, 原点)，网格是它的局部坐标。"""
    def __init__(s, group, meshes, at=None, frame=None): s.group, s.meshes, s.at, s.frame = group, meshes, at, frame


def house():
    P = {}; f1, f2, bed, lip = arch.floor(); w, tr, fl = arch.stage_front(); one = lambda g, m, x: Part(g, [(m, x)])
    P['地砖_深'] = one('台前', f1, '地砖深'); P['地砖_浅'] = one('台前', f2, '地砖浅'); P['地面_底'] = one('台前', bed, '暗处'); P['台口_压边'] = one('台前', lip, '台木'); P['台沿_木'] = one('台前', w, '台木'); P['台沿_线脚'] = one('台前', tr, '台线脚'); P['台沿_焰板'] = one('台前', fl, '台木')
    for n, (m, x, at) in hall.parts().items(): P[n] = Part('后厅', [(m, look.HALL.get(x, x))], at)
    side = dict(zip(('台口柱_骨', '台口柱_线脚'), zip(arch.prosc(), ('墙骨', '旧银')))); side.update(gate.parts())
    for n, (m, x) in side.items(): P[n + '_右'] = one('台前', m, x); P[n + '_左'] = one('台前', k.mirrored(m), x)
    for n, (m, x, at) in wax.parts().items(): P[n] = Part('蜡', [(m, x)], at)
    return P


def curtains():
    P = {}
    for n, x in CLOTH.items(): z = np.load(f'{k.WORK}/cloth_{n}.npz'); V = z['X'].astype(float); o = A((V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].mean(), V[:, 2].max()); P[n] = Part('幕布', [(M().add(V - o, z['T']), x)], frame=(np.eye(3), o))
    return P


def musicbox():
    P = {n: Part('八音盒', [(m, x)]) for n, (m, x) in {**mb.parts(), **mb.wax_parts()}.items()}; o = mb.W(A([0, 0, mb.WHEEL_Z]))[0]; B = mb.W(A([1, 0, mb.WHEEL_Z], [0, 1, mb.WHEEL_Z], [0, 0, mb.WHEEL_Z + 1])) - o
    P['弦轮'] = Part('八音盒', [(m, x) for m, x in mb.wheel_parts().values()], frame=(B, o)); return P


def dresses():
    P = {}; main, fine, floor, iron = rigging.threads()
    for n, (x, y, z, s, yaw) in rigging.PLACE.items():
        P['裙子_' + n] = Part('裙子', [(m, q.split('_')[1]) for q, m in dress.load(n).items()], frame=(rigging.turn(yaw) * s, A(x, y, z))); top = A(x, y + .02, rigging.ceiling(y)); P['吊线_' + n] = Part('线', [(M().put(main[n]).put(fine[n]) if fine[n].V else main[n], '线')], frame=(np.eye(3), top)); P['吊线_' + n].meshes = [(M().put(P['吊线_' + n].meshes[0][0], k.move(-top)), '线')]
    P['拖地的线'] = Part('线', [(floor, '线')]); P['滑轮'] = Part('线', [(iron, '旧银深')]); return P


def table(): return {n: Part('裁衣台', [(m, x)]) for n, (m, x) in worktable.parts().items()}
def parts(): return {**house(), **curtains(), **musicbox(), **dresses(), **table()}


def place(P, ma, hide=()):
    """放进场景，返回 {名字: 物体}。"""
    out = {}; root = bpy.context.scene.collection
    for n, p in P.items():
        if n in hide: continue
        c = bpy.data.collections.get(p.group) or bpy.data.collections.new(p.group)
        if c.name not in root.children: root.children.link(c)
        me = k.to_mesh(n, [(m, i, 180 if x in SOFT else 38) for i, (m, x) in enumerate(p.meshes)]); [me.materials.append(ma[x]) for _, x in p.meshes]
        for i, d in enumerate(p.at or [(0, 0, 0)]):
            o = bpy.data.objects.new(n if not p.at or len(p.at) == 1 else f'{n}_{i + 1}', me); c.objects.link(o); o.location = d; out[o.name] = o
            if p.frame: from_, at = p.frame; import mathutils; o.matrix_world = mathutils.Matrix([[*from_[:, r], at[r]] for r in range(3)] + [[0, 0, 0, 1]])
    return out
