"""把各部分拼成一整台：parts() 给出每一件（在哪个集合、网格、材质、摆在哪），place() 放进 Blender 场景。
能单独动的都是单独的物体，原点就在转轴上：裙子在脖子断口，吊线在滑轮，弦轮在轮心，幕布在挂杆。"""
import math, numpy as np, bpy
import air, arch, dress, gate, hall, kit as k, look, musicbox as mb, rigging, shade, stone, trim, wax, worktable
from kit import M, A
CLOTH = dict(黑幕_左='黑幕', 黑幕_右='黑幕', 白幕_左='白幕', 白幕_右='白幕', 后幕_左='灰幕', 后幕_右='黑幕', 楣幕_左1='黑幕', 楣幕_左2='黑幕', 楣幕_右1='黑幕', 楣幕_右2='黑幕')
SOFT = {'黑幕', '白幕', '灰幕', '白布', '灰布', '黑布', '蜡', '花边', '拉绳'}      # 整件都抹平，不留硬边的


KEEP = {'灯骨蜡': .20, '开间蜡': .35, '尽头蜡': .35, '侧门蜡': .45, '台口柱蜡': .45, '台沿蜡': .55, '地上的蜡堆': .5, **{f'裙子_{n}': .38 for n in 'FGHIJKLMN'}}      # 化开的蜡和远处的裙子减面，留几成

DIM = {'侧门蜡': .50, '裙子_A': .78, '裙子_C': .88, '裙子_D': .84}      # 离灯近、会亮过 8.8 的几件压一压：最亮的留给火和出招提示


class Part:
    """一件：meshes 是 [(网格, 材质)]；at 是平移列表（一份网格摆好几处）；frame 是 (3×3 行向量基, 原点)，网格是它的局部坐标。
    cut 是布上每点在裁片里的位置（米），细褶顺着它走。"""
    def __init__(s, group, meshes, at=None, frame=None, cut=None): s.group, s.meshes, s.at, s.frame, s.cut = group, meshes, at, frame, cut


def movable(group, meshes, o, ex=(1, 0, 0), ez=(0, 0, 1)):
    """能动的一件：原点落在转轴上 o，局部 X 朝 ex、Z 沿转轴 ez。meshes 是已经摆在台上的。"""
    ex, ez = A(*ex), A(*ez); B = np.stack([ex, np.cross(ez, ex), ez]); o = A(*o); return Part(group, [(M().put(m, lambda V: (np.asarray(V, float) - o) @ B.T), x) for m, x in meshes], frame=(B, o))


def house():
    P = {}; fl_, bed, lip = arch.floor(); w, tr, fl = arch.stage_front(); one = lambda g, m, x: Part(g, [(m, x)])
    P['地砖'] = one('台前', fl_, '大理石'); P['地面_底'] = one('台前', bed, '石缝'); P['台口_压边'] = one('台前', lip, '台木'); P['台沿_木'] = one('台前', w, '台木'); P['台沿_线脚'] = one('台前', tr, '台线脚'); P['台沿_焰板'] = one('台前', fl, '台木')
    for n, (m, x, at) in hall.parts().items(): P[n] = Part('后厅', [(m, look.HALL.get(x, x))], at)
    side = dict(zip(('台口柱_骨', '台口柱_线脚'), zip(arch.prosc(), ('墙骨', '旧银')))); side.update(gate.parts())
    for n, (m, x) in side.items(): P[n + '_右'] = one('台前', m, x); P[n + '_左'] = one('台前', k.mirrored(m), x)
    for g, L in (('台前', gate.leaves()), ('后厅', hall.doors())):
        for n, (ms, o, e) in L.items(): P[n] = movable(g, ms, o, e)
    for n, (m, x, at) in wax.parts().items(): P[n] = Part('蜡', [(m, x)], at)
    return P


def curtains():
    """一幅幕连同它的花边、毛边、束带是一个物体；拉绳、杆、环另外放。"""
    P = {}; Z = trim.parts()
    for n, x in CLOTH.items(): z = np.load(f'{k.WORK}/cloth_{n}.npz'); V = z['X'].astype(float); o = A((V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].mean(), V[:, 2].max()); P[n] = Part('幕布', [(M().add(V - o, z['T'], cloth_dirt(V)), x)] + [(M().put(Z.pop(q)[0], k.move(-o)), y) for q, (_, y) in list(Z.items()) if q.startswith(n + '_')], frame=(np.eye(3), o), cut=z['UV'])
    for n, (m, x) in Z.items(): P[n] = Part('幕布', [(m, x)])
    return P


def cloth_dirt(V):
    """拖在地上的那一截蹭脏了：离地一米以内越往下越灰，灰得不匀。"""
    n = k.noise1(V[:, 0] * 3.1 + V[:, 1] * 2.3, 7) * .6 + k.noise1(V[:, 0] * 9.7 - V[:, 1] * 7.1, 8) * .4; return 1 - .34 * (1 - k.ss(.05, 1.25 + .5 * n, V[:, 2]))


def musicbox():
    Q = {**mb.parts(), **mb.wax_parts()}; box = ('盒身', '线脚', '浮雕', '梳齿', '坠子', '蜡'); P = {'八音盒': movable('八音盒', [Q['八音盒_' + q] for q in box], mb.W(A([0, 0, mb.LZ / 2]))[0], mb.SIDE, mb.AX), '音筒': movable('八音盒', [Q['八音盒_音筒']], mb.W(A([0, 0, mb.LZ / 2]))[0], mb.SIDE, mb.AX)}; P.update({'八音盒_' + q: Part('八音盒', [Q['八音盒_' + q]]) for q in ('吊具', '吊索')}); o = mb.W(A([0, 0, mb.WHEEL_Z]))[0]; B = mb.W(A([1, 0, mb.WHEEL_Z], [0, 1, mb.WHEEL_Z], [0, 0, mb.WHEEL_Z + 1])) - o
    P['弦轮'] = Part('八音盒', [(m, x) for m, x in mb.wheel_parts().values()], frame=(B, o)); return P


def dresses():
    P = {}; main, fine, floor, iron = rigging.threads()
    for n, (x, y, z, s, yaw) in rigging.PLACE.items():
        P['裙子_' + n] = Part('裙子', [(m, q.split('_')[1]) for q, m in dress.load(n).items()], frame=(rigging.turn(yaw) * s, A(x, y, z))); top = A(x, y + .02, rigging.ceiling(y)); P['吊线_' + n] = Part('线', [(M().put(main[n]).put(fine[n]) if fine[n].V else main[n], '线')], frame=(np.eye(3), top)); P['吊线_' + n].meshes = [(M().put(P['吊线_' + n].meshes[0][0], k.move(-top)), '线')]
    P['拖地的线'] = Part('线', [(floor, '线')]); P['滑轮'] = Part('线', [(iron, '旧银深')]); return P


def table():
    Q = worktable.parts(); P = {'油灯': movable('裁衣台', [Q.pop('油灯_' + n) for n in ('铜', '玻璃', '芯', '火')], (-6.28, -4.06, worktable.ZT)), '剪子': movable('裁衣台', [Q.pop('剪子')], (-4.99, -4.33, worktable.ZT))}
    for n, (m, x) in Q.items(): P[n] = Part('裁衣台', [(m, x)])
    return P
def parts(shaded=True):
    P = {**house(), **curtains(), **musicbox(), **dresses(), **table(), **{n: Part('雾', [(m, '雾片')]) for n, m in air.parts().items()}}
    for n, p in P.items():
        q = next((v for a, v in KEEP.items() if n.startswith(a)), None)
        if q: p.meshes = [(k.simplify(m, q) if m.n > 1500 else m, x) for m, x in p.meshes]
        c = next((v for a, v in DIM.items() if n.startswith(a)), None)
        if c: p.meshes = [(M().put(m, c=c), x) for m, x in p.meshes]
    for n in ('侧门蜡_左', '侧门蜡_右'): P[n].meshes = [(M().put(m, c=1 - .48 * k.ss(4.4, 5.4, m.arrays()[0][:, 2])), x) for m, x in P[n].meshes]            # 二层腰檐上的蜡在暗处，压下去，不然两个角上各亮一块
    P = shade.refine(P); return shade.apply(P) if shaded else P


def place(P, ma, hide=()):
    """放进场景，返回 {名字: 物体}。"""
    out = {}; root = bpy.context.scene.collection
    for n, p in P.items():
        if n in hide: continue
        c = bpy.data.collections.get(p.group) or bpy.data.collections.new(p.group)
        if c.name not in root.children: root.children.link(c)
        me = k.to_mesh(n, [(m, i, 180 if x in SOFT else 38) for i, (m, x) in enumerate(p.meshes)]); [me.materials.append(ma[x]) for _, x in p.meshes]; stone.lay(me) if p.meshes[0][1] == '大理石' else None
        if p.cut is not None: q = np.zeros((len(me.vertices), 3), np.float32); q[:len(p.cut), :2] = p.cut; me.attributes.new('裁片', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q.ravel())
        for i, d in enumerate(p.at or [(0, 0, 0)]):
            o = bpy.data.objects.new(n if not p.at or len(p.at) == 1 else f'{n}_{i + 1}', me); c.objects.link(o); o.location = d; out[o.name] = o
            if p.group == '雾': o.visible_shadow = o.visible_diffuse = False; o.display_type = 'WIRE'                      # 编辑窗口里只画线框，不然一片白挡着后厅
            if p.frame: from_, at = p.frame; import mathutils; o.matrix_world = mathutils.Matrix([[*from_[:, r], at[r]] for r in range(3)] + [[0, 0, 0, 1]])
    return out
