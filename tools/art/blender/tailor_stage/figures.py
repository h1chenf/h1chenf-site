"""比大小用的两个人：主角（站架的纯黑剪影）和裁缝（她站架的第一格），都是现成的模型和姿势，只摆着看，不进资产。
数据在 project-files 的 art-tools/boss-tailor/（没有这个目录时 preview.py 改用 standins.py 的简单人偶）。"""
import gzip, json, os, numpy as np
from kit import M, A
SRC = os.environ.get('TAILOR_FILES', '/mnt/project-files/art-tools/boss-tailor'); GAME, RIG = f'{SRC}/游戏数据_12-22', f'{SRC}/绑骨_第1版'
ready = lambda: os.path.exists(f'{GAME}/tailor_pose.bin.gz') and os.path.exists(f'{RIG}/hero_poses.npz')
def mats(q): x, y, z, w = (q / np.linalg.norm(q, axis=-1, keepdims=True)).T; return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def hero(x, pose='ready', face=1):
    """站在 x 处，朝 face 那边。引擎坐标 x 前、y 左、z 上。"""
    z = np.load(f'{RIG}/hero_poses.npz'); V = z[pose].astype(float); V = np.c_[V[:, 0] * face, V[:, 1], V[:, 2] - V[:, 2].min()]; F = z['F'] if face > 0 else z['F'][:, ::-1]; return M().add(V + A(x, 0, 0), F)


def tailor(x, clip='zhan1', tick=0, face=-1):
    """返回 (身子网格, 身子的贴图坐标, 剪刃网格, 剪刃的贴图坐标)。她朝 face 那边。"""
    J = json.load(open(f'{GAME}/tailor.json')); T = json.load(open(f'{GAME}/tailor_mesh.json')); B = gzip.open(f'{GAME}/tailor_mesh.bin.gz').read(); g = lambda k, ty, n: np.frombuffer(B, ty, T[k][1] // 4, T[k][0]).reshape(-1, n); S, nb, nc = J['stride'], J['nb'], J['nc']
    P = np.frombuffer(gzip.open(f'{GAME}/tailor_pose.bin.gz').read(), np.float32); r = P[(J['clips'][clip]['at'] + tick) * S:][:S].astype(float); rest = np.array(J['rest'], float); hips = J['names'].index('hips'); Q = mats(r[2:2 + 4 * nb].reshape(-1, 4)); C = r[2 + 4 * nb:2 + 4 * nb + 7 * nc].reshape(-1, 7); CQ = mats(C[:, 3:]); R, O = [np.eye(3)], [np.zeros(3)]
    for b in range(1, nb): p = J['par'][b]; R.append(R[p] @ Q[b]); O.append(A(0, r[0], r[1]) if b == hips else O[p] + R[p] @ (rest[b] - rest[p]))
    for c in range(nc): p = J['car'][c]; R.append(R[p] @ CQ[c]); O.append(O[p] + R[p] @ C[c, :3])
    R, O = np.array(R), np.array(O); D = O - np.einsum('nij,nj->ni', R, rest) if len(rest) == nb + nc else None; bo, w = g('bone', np.int32, 4), g('weight', np.float32, 4); V0 = g('pos', np.float32, 3).astype(float); V = sum(w[:, i:i + 1] * (np.einsum('nij,nj->ni', R[bo[:, i]], V0) + D[bo[:, i]]) for i in range(4))
    to = lambda V: np.c_[V[:, 0] * face + x, -V[:, 2], V[:, 1]]; fl = lambda F: F if face < 0 else F[:, ::-1]; idx = g('idx', np.int32, 3); body = M().add(to(V), fl(idx)); sh, su = M(), []; sv, sf, uv2 = g('s_pos', np.float32, 3).astype(float), g('s_idx', np.int32, 3), g('s_uv', np.float32, 2)
    for i in range(2):
        q = r[S - 18 + 9 * i:][:9]
        if q[0] < 0: continue
        m = mats(q[None, 4:8])[0]; h = J['names'].index('hand_R' if q[0] == 1 else 'hand_L'); W = (sv * q[8]) @ m.T + q[1:4]; W = W @ R[h].T + O[h] if q[0] > 0 else W; sh.add(to(W), fl(sf)); su.append(uv2)
    return body, g('uv', np.float32, 2), sh, np.vstack(su)


def place(hx=-3.05, tx=2.55):
    """放进场景。"""
    import bpy, kit as k, look, stage_view as v
    v.obj('主角_比大小', hero(hx), bpy.data.materials.get('主角') or look.materials(['主角'])['主角']); b, bu, s, su = tailor(tx)
    for n, m, uv, img, rough, metal in (('裁缝_比大小', b, bu, 'tailor_skin.jpg', .7, 0), ('裁缝的剪刃_比大小', s, su, 'tailor_shear.png', .35, .3)):
        me = k.to_mesh(n, m, 60); l = me.uv_layers.new(name='uv'); ix = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', ix); q = uv[ix].astype(np.float32).copy(); q[:, 1] = 1 - q[:, 1]; l.data.foreach_set('uv', q.ravel()); ma = bpy.data.materials.new(n); ma.use_nodes = True; bs = next(x for x in ma.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); t = ma.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{GAME}/{img}'); ma.node_tree.links.new(t.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal; v.obj(n, me, ma)


if __name__ == '__main__':
    b, u, s, _ = tailor(0); V = b.arrays()[0]; print('裁缝', len(V), V.min(0).round(2), V.max(0).round(2)); V = s.arrays()[0]; print('剪刃', V.min(0).round(2), V.max(0).round(2)); V = hero(0).arrays()[0]; print('主角', V.min(0).round(2), V.max(0).round(2))
