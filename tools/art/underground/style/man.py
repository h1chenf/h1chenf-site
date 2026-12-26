"""把新工程里的主角（taper/hero/data）搬一份到试走工程：带骨头的模型，和跑、走、站三段动作。
游戏里按场地的灯现照他，不再是一片平黑的图。
用法：man.py [STAGE]      存 人模.bin、人模.json（man.gd 读）"""
import gzip, json, os, struct, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', '..', '..', '..', 'taper', 'hero', 'data'); sys.path.insert(0, os.path.join(HERE, '..'))
KIND = dict(hair=2, face=3, skin=3, vest=0, robe=0, belt=1, sleeve=0, guard=1, thread_arm=4, boot=1, blade=5, blade_edge=6, hilt=1)          # 0 布 1 皮和铜 2 头发 3 皮肤 4 黑线 5 刀身 6 刀刃


def glb(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); raw = b[28 + n:]
    T = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; W = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def get(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = W[a['type']]; d = np.dtype('<' + T[a['componentType']]); at = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', 0) or d.itemsize * w; return np.stack([np.frombuffer(raw, d, w, at + s * k) for k in range(a['count'])]) if s != d.itemsize * w else np.frombuffer(raw, d, w * a['count'], at).reshape(-1, w)
    return j, get
def mat(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    x, y, z, w = n.get('rotation', (0, 0, 0, 1)); s = np.array(n.get('scale', (1, 1, 1)), float); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); M = np.eye(4); M[:3, :3] = R * s; M[:3, 3] = n.get('translation', (0, 0, 0)); return M


def smooth(V, F, rounds=1):
    """一个三角切成四个，新点按两头的朝向往外鼓一点：边上不见折线。返回 (点, 朝向, 别的数, 面)。"""
    V, N, X = V
    for _ in range(rounds):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, ix = np.unique(E, axis=0, return_inverse=True); a, b = u.T; d = V[b] - V[a]; bow = ((d * N[b]).sum(1)[:, None] * N[b] - (d * N[a]).sum(1)[:, None] * N[a]) / 8; bow *= np.minimum(1, .12 * np.linalg.norm(d, axis=1) / np.maximum(np.linalg.norm(bow, axis=1), 1e-9))[:, None]; m = (V[a] + V[b]) / 2 + bow; q = N[a] + N[b]; k = np.linalg.norm(q, axis=1); q = np.where((k > .3)[:, None], q / np.maximum(k, 1e-9)[:, None], N[a])
        e = ix.reshape(3, -1).T + len(V); V, N, X = np.vstack([V, m]), np.vstack([N, q]), [np.concatenate([x, (x[a] + x[b]) / 2]) for x in X]; F = np.vstack([np.c_[F[:, 0], e[:, 0], e[:, 2]], np.c_[e[:, 0], F[:, 1], e[:, 1]], np.c_[e[:, 2], e[:, 1], F[:, 2]], e])
    return V, N, X, F
def weigh(J, W):
    """每个点跟着哪几根骨头、各几成：拉成一张宽表，切面的时候好取平均。"""
    A = np.zeros((len(J), 31)); np.add.at(A, (np.arange(len(J))[:, None], J), W); return A / np.maximum(A.sum(1), 1e-9)[:, None]


def main(stage):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    j, get = glb(f'{DATA}/hero.glb'); sk = j['skins'][0]; bones = [j['nodes'][i]['name'] for i in sk['joints']]; up = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}; world = {}
    def at(i): world[i] = world.get(i, (at(up[i]) if i in up else np.eye(4)) @ mat(j['nodes'][i])); return world[i]
    rest = [mat(j['nodes'][i]) for i in sk['joints']]; bind = [m.reshape(4, 4).T for m in get(sk['inverseBindMatrices'])]; parent = [sk['joints'].index(up[i]) if up.get(i) in sk['joints'] else -1 for i in sk['joints']]
    parts = []
    for m in j['meshes']:
        for q in m['primitives']: a = q['attributes']; parts.append(dict(mesh=m['name'], name=j['materials'][q['material']]['name'], V=get(a['POSITION']).astype(float), N=get(a['NORMAL']).astype(float), J=get(a['JOINTS_0']).astype(int), W=get(a['WEIGHTS_0']).astype(float) / (255 if get(a['WEIGHTS_0']).dtype == np.uint8 else 65535 if get(a['WEIGHTS_0']).dtype == np.uint16 else 1), F=get(q['indices']).reshape(-1, 3).astype(int), M=[get(t['POSITION']).astype(float) for t in q.get('targets', [])]))
    # 站着的时候哪儿挤：衣褶里、胳肢窝、下摆底下暗一点
    S = rs.EmbreeScene(); [TriangleMesh(S, x['V'][x['F']].astype(np.float32)) for x in parts if x['mesh'] != 'm_sword']; g = np.random.default_rng(3); D = g.normal(0, 1, (96, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    for x in parts:
        o = np.zeros(len(x['V'])); w = np.zeros(len(x['V']))
        for d in D: c = x['N'] @ d; s = np.nonzero(c > .05)[0]; O = (x['V'][s] + x['N'][s] * .012).astype(np.float32); h = S.run(O, np.broadcast_to(d.astype(np.float32), O.shape).copy(), dists=np.full(len(s), .45, np.float32), query='OCCLUDED'); o[s] += c[s] * (h < 0); w[s] += c[s]
        x['O'] = o / np.maximum(w, 1e-6)
    blob, head, n = [], [], 0
    def push(a):
        nonlocal n
        b = np.ascontiguousarray(a).tobytes(); blob.append(b); n += len(b); return [n - len(b), len(b)]
    for x in parts:
        A = weigh(x['J'], x['W']); fine = 0 if x['mesh'] == 'm_sword' else 1; V, N, X, F = smooth((x['V'], x['N'], [A, x['O'][:, None]] + x['M']), x['F'], fine); A, O, *M = X; J = np.argsort(-A, 1)[:, :4]; W = np.take_along_axis(A, J, 1); W /= W.sum(1)[:, None]
        head.append(dict(mesh=x['mesh'], name=x['name'], kind=KIND[x['name']], n=len(V), tris=len(F), v=push(V.astype('<f4')), nrm=push(N.astype('<f4')), bone=push(J.astype('<i4')), weight=push(W.astype('<f4')), rest=push(np.c_[V, O].astype('<f4')), idx=push(F[:, [0, 2, 1]].astype('<i4')), morph=[push(m.astype('<f4')) for m in M]))
    t = json.load(open(f'{DATA}/moves.json')); L = json.load(open(f'{DATA}/loco.json')); d = np.frombuffer(gzip.open(f'{DATA}/poses.bin.gz').read(), '<f4').reshape(t['frames'], -1); at0 = t['clips']['loco']['start']; clips, out, k = {}, [], 0
    for c, s, l, *_ in L['clips'][:3]: out.append(d[at0 + s:at0 + s + l]); clips[c] = [k, l]; k += l          # 走、跑、站三段，头尾接得上
    q = np.vstack(out); poses = push(q.astype('<f4')); T = lambda M: np.asarray(M).round(7).reshape(-1).tolist()
    os.makedirs(stage, exist_ok=True); open(f'{stage}/人模.bin', 'wb').write(b''.join(blob)); json.dump(dict(bones=bones, order=t['bones'], parent=parent, rest=[T(m) for m in rest], bind=[T(m) for m in bind], floats=d.shape[1], clips=clips, poses=poses, parts=head), open(f'{stage}/人模.json', 'w'), ensure_ascii=False); print('人', sum(h['tris'] for h in head), '面', {c: v for c, v in clips.items()}, round(n / 1e6, 2), 'MB')


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'godot', 'underground', 'stage'))
