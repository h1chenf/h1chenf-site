"""把绑好骨架的人装进 Blender。
  python bind.py 绑骨 输出目录                      隐藏BOSS_绑骨.blend / .glb：带骨架和权重，每块壳一个物体，剑、线环各一个
  python bind.py 动作 输出.glb 招名[,招名…]         同上，再带上通用招谱里的几招（一招一条动画，60 格一秒），拿来看骨架行不行
画图、摆分镜用下面的 Figure，不用绑骨：
  f = Figure(rig); f.pose(st)                      在当前场景里放一个他，摆成动作引擎算出来的 st 那个姿势。坐标照引擎：x 朝前，y 朝他左手，镜头在 -y
贴图从 HB_PACK 那个目录里读（整身_*.jpg、剑_*.jpg、线环_*.jpg）。"""
import os, sys, time, numpy as np
from export import GLOW, material, reset
from rig import DATA, Rig
PK = os.path.dirname(DATA)+'/'; TURN = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]])      # 引擎坐标 → 导出时的坐标（人脸朝 -Y，和没绑骨那份一样）
def mats(): m = {k: material('材质_'+k, PK+'整身', glow=GLOW['整身']) for k in ('素瓷壳', '黑影身子', '战裤')}; return {**m, **{k: material('材质_'+k, PK+k, glow=GLOW[k]) for k in GLOW}}
def mesh(name, V, N, F, UV, mat):
    """一个物体的网格：顶点原样放，返回网格和用到的点号。"""
    import bpy
    k, r = np.unique(F, return_inverse=True); r = r.reshape(-1, 3); me = bpy.data.meshes.new(name); me.vertices.add(len(k)); me.vertices.foreach_set('co', V[k].astype(np.float32).ravel()); me.loops.add(len(r)*3); me.loops.foreach_set('vertex_index', r.astype(np.int32).ravel()); me.polygons.add(len(r)); me.polygons.foreach_set('loop_start', np.arange(0, len(r)*3, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(r), bool)); me.update(calc_edges=True); me.uv_layers.new(name='UV').data.foreach_set('uv', UV[k][r.ravel()].astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N[k].astype(np.float32)); me.materials.append(mat); return me, k
def parts(r):
    """[(名字, 面, 用哪份点, 材质)]：点 0 = 身上，1 = 剑，2 = 线环。"""
    return [(n, r.T[r.I == k], 0, n if n in ('黑影身子', '战裤') else '素瓷壳') for k, n in enumerate(r.pieces)]+[('剑', r.ST, 1, '剑'), ('线环', r.RT, 2, '线环')]
class Figure:
    def __init__(s, rig, name='隐藏BOSS', ring=True):
        import bpy
        r = s.r = rig; M = mats(); s.obs = {}; s.col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(s.col); P = ((r.V, r.N, r.UV), (r.SV, r.SN, r.SUV), (r.RV, r.RN, r.RUV))
        for n, F, q, m in parts(r):
            if n == '线环' and not ring: continue
            me, k = mesh(n, *P[q][:2], F, P[q][2], M[m]); o = bpy.data.objects.new(n, me); s.col.objects.link(o); s.obs[n] = (o, k, q)
    def pose(s, st):
        V, v, N, n = s.r.skin(st, normals=True); w, m = s.r.ring(st, normals=True); P = ((V, N), (v, n), (w, m)); off = st.get('off') or {}
        for nm, (o, k, q) in s.obs.items():
            o.hide_render = o.hide_viewport = nm in off and off[nm] is None
            if o.hide_render: continue
            o.data.vertices.foreach_set('co', P[q][0][k].astype(np.float32).ravel()); o.data.normals_split_custom_set_from_vertices(P[q][1][k].astype(np.float32)); o.data.update()
def armature(r, col):
    import bpy
    from mathutils import Matrix, Vector
    ar = bpy.data.armatures.new('骨架'); ob = bpy.data.objects.new('骨架', ar); col.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); ar.display_type = 'STICK'
    for k, n in enumerate(r.names):
        e = ar.edit_bones.new(n); h, R = TURN@r.rh[k], TURN@r.rr[k]; e.head = h; e.tail = h+R[:, 1]*max(float(r.len[k]), .02); e.align_roll(Vector(R[:, 2]))
        if r.par[k] >= 0: e.parent = ar.edit_bones[r.names[r.par[k]]]
    bpy.ops.object.mode_set(mode='OBJECT'); return ob
def skinned(r):
    """带骨架、带权重的整个人（引擎的静止姿势）。壳底下的黑影缩进去 3 毫米，弯起来不从壳里顶出来。"""
    import bpy
    bpy_, sc = reset(); col = bpy.data.collections.new('隐藏BOSS'); sc.collection.children.link(col); arm = armature(r, col); M = mats(); V = r.V.copy(); V[r.under] -= r.N[r.under]*.003; i = r.i; one = lambda n, k: (np.tile([i[k], 0, 0, 0], (n, 1)), np.tile([1., 0, 0, 0], (n, 1))); P = ((V, r.N, r.UV, r.wi, r.ww), (r.SV, r.SN, r.SUV, *one(len(r.SV), 'sword')), (r.RV, r.RN, r.RUV, *one(len(r.RV), 'ring'))); obs = [arm]
    for n, F, q, m in parts(r):
        A, B, U, wi, ww = P[q]; me, k = mesh(n, A@TURN.T, B@TURN.T, F, U, M[m]); o = bpy.data.objects.new(n, me); col.objects.link(o); o.parent = arm; md = o.modifiers.new('骨架', 'ARMATURE'); md.object = arm; wi, ww = wi[k], ww[k]
        for b in np.unique(wi[ww > 1e-4]):
            g = o.vertex_groups.new(name=r.names[b]); a, c = np.nonzero((wi == b) & (ww > 1e-4)); w = ww[a, c]; q8 = np.round(w*255).astype(int)
            for z in np.unique(q8): g.add(a[q8 == z].tolist(), float(w[q8 == z].mean()), 'REPLACE')
        obs.append(o)
    return bpy, sc, arm, obs
def action(bpy, arm, r, name, frames):
    """把一段成片（每格一个 st）写成骨架动画。"""
    from bpy_extras import anim_utils
    n, K = len(frames), len(r.names); H = np.stack([st['head'] for st in frames])@TURN.T; R = np.einsum('ij,tbjk,kl->tbil', TURN, np.stack([st['Rw'] for st in frames]), TURN.T); W = np.tile(np.eye(4), (n, K, 1, 1)); W[:, :, :3, :3], W[:, :, :3, 3] = R, H; W[:, :, :3, 3] -= np.einsum('tbij,bj->tbi', R, r.rh@TURN.T)      # W：相对静止的整体变换
    B = np.array([np.array(arm.data.bones[x].matrix_local) for x in r.names]); D = W@B; L = np.empty_like(D)      # D：姿势里的骨头矩阵
    for b in range(K): p = r.par[b]; L[:, b] = np.linalg.inv(B[b])@D[:, b] if p < 0 else np.linalg.inv(np.linalg.inv(B[p])@B[b])@np.linalg.inv(D[:, p])@D[:, b]
    from scipy.spatial.transform import Rotation
    Q = Rotation.from_matrix(L[..., :3, :3].reshape(-1, 3, 3)).as_quat().reshape(n, K, 4)[..., [3, 0, 1, 2]]
    for t in range(1, n): Q[t] *= np.where((Q[t]*Q[t-1]).sum(-1, keepdims=True) < 0, -1, 1)
    act = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = act; slot = act.slots.new('OBJECT', arm.name); arm.animation_data.action_slot = slot; bag = anim_utils.action_ensure_channelbag_for_slot(act, slot); x = np.arange(n, dtype=np.float32)
    for b, nm in enumerate(r.names):
        arm.pose.bones[nm].rotation_mode = 'QUATERNION'
        for path, A in (('rotation_quaternion', Q[:, b]), ('location', L[:, b, :3, 3])):
            if path == 'location' and np.ptp(A, 0).max() < 1e-5 and np.abs(A).max() < 1e-5: continue
            for c in range(A.shape[1]): f = bag.fcurves.new(f'pose.bones["{nm}"].{path}', index=c, group_name=nm); f.keyframe_points.add(n); f.keyframe_points.foreach_set('co', np.stack([x, A[:, c].astype(np.float32)], 1).ravel()); f.keyframe_points.foreach_set('interpolation', np.ones(n, np.int8)); f.update()
    t = arm.animation_data.nla_tracks.new(); t.name = name; q = t.strips.new(name, 0, act); q.action_slot = slot; arm.animation_data.action = None; return act
def save(bpy, obs, fn, anim=False):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_image_format='AUTO', export_yup=True, export_skins=True, export_def_bones=False, export_animations=anim, export_animation_mode='NLA_TRACKS', export_force_sampling=False, export_optimize_animation_size=False)
if __name__ == '__main__':
    t = time.time(); r = Rig(); bpy, sc, arm, obs = skinned(r); sc.render.fps = 60
    if sys.argv[1] == '绑骨':
        d = sys.argv[2].rstrip('/'); os.makedirs(d, exist_ok=True); save(bpy, obs, d+'/隐藏BOSS_绑骨.glb'); bpy.ops.wm.save_as_mainfile(filepath=d+'/隐藏BOSS_绑骨.blend', compress=True); print({f: round(os.path.getsize(f'{d}/{f}')/1e6, 1) for f in os.listdir(d)})
    else:
        import stage; stage.join(); import skills5
        for m in sys.argv[3].split(','): s = skills5.perform(m, 'hidden', player=True); action(bpy, arm, r, skills5.MOVES[m][2], s.m.frames); print(m, len(s.m.frames), '格')
        save(bpy, obs, sys.argv[2], True); print(round(os.path.getsize(sys.argv[2])/1e6, 1), 'MB')
    print(f'{time.time()-t:.0f}s')
