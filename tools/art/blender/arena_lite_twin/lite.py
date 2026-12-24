"""大家共用的：读场地的配置、几何小工具、从镜头打射线。

配置在 scenes/ 里，一个场地一份 json。中间结果放在环境变量 ARENA_WORK 指的目录（默认 ~/work/arena_lite/场地名）。
"""
import json
import os
import pickle
import shutil
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
SCREEN = 1920                                   # 按多宽的画面算误差和贴图密度


class Arena:
    """一个场地：配置、中间文件、主镜头。"""

    def __init__(self, name):
        self.conf = json.load(open(f'{HERE}/scenes/{name}.json', encoding='utf-8'))
        self.conf['size'] = int(os.environ.get('ARENA_SIZE', self.conf['size']))      # 试跑时用小图
        if os.environ.get('ARENA_SAMPLES'):                                  # 试跑时少采几次，比如 3 或者 3,8
            self.conf['samples'] = [int(x) for x in os.environ['ARENA_SAMPLES'].split(',')]
            self.conf['line_samples'] = [6, 3]
        self.work = os.environ.get('ARENA_WORK') or os.path.expanduser(f'~/work/arena_lite/{name}')
        os.makedirs(self.work, exist_ok=True)
        self.moving = tuple(self.conf['moving'])                            # 会动的件：单独成件，背面也留着
        self.loose = self.moving + tuple(self.conf['loose'])                # 算遮挡时不当挡板的件
        air = self.conf['air']
        self.air = {air} if isinstance(air, str) else set(air)              # 雾片的料子，可以有几种

    def path(self, name):
        return os.path.join(self.work, name)

    def blend(self):
        """原场景在中间目录里的副本。原文件在网盘上，每次现读要两三分钟，也免得不小心写回去。"""
        there, here = os.path.expanduser(self.conf['blend']), self.path('原场景.blend')
        if not os.path.exists(here) or os.path.getmtime(here) < os.path.getmtime(there):
            shutil.copyfile(there, here)
        return here

    def save(self, name, data):
        with open(self.path(name), 'wb') as f:
            pickle.dump(data, f)

    def load(self, name):
        with open(self.path(name), 'rb') as f:
            return pickle.load(f)

    def by_name(self, table, name):
        """配置里按名字开头查一个数，查不到用 "" 那一项。"""
        t = self.conf[table]
        return next((v for k, v in t.items() if k and name.startswith(k)), t[''])

    def extra(self, mats):
        """整件都不烘：雾片；配置的 apart 里点了名的灯火（单独成件、不照亮别的东西）。打包的时候照原样带上。"""
        return set(mats) <= self.air | (set(self.conf.get('apart', ())) & set(self.conf['glow']))

    def apart(self, mats):
        """整件都不用排进贴图：上面那些，加上 apart 里点了名、单独成件的线（threads.py 会把它们整件拎走）。"""
        return self.extra(mats) or set(mats) <= set(self.conf.get('apart', ()))

    def eye(self):
        """主镜头在哪、一米外的一米在画面上占多少像素。"""
        c = self.load('eye.pkl')
        return np.array(c['at']), c['px']

    def stands(self, below=False):
        """镜头可能去到的地方，和在那儿往哪边看。below：倒影由地底下另一个镜头现画的场地（配置里写了 below），每一处再加一个翻到地底下、平着往前看的。
        配置里的 reach 有两种写法：x、yz 是一排格子，都朝 +Y 看；path 是一条路（人一路走过去、镜头跟着转的场地），every 隔几个点取一个，wiggle 上下各多看几米，more 另外补几处。"""
        r = self.conf['reach']
        if 'path' not in r:
            E = np.array([(x, y, z) for x in r['x'] for y, zs in r['yz'] for z in zs], float)
            L = np.tile([0., 1, 0], (len(E), 1))
        else:
            q = json.load(open(f'{HERE}/scenes/{r["path"]}', encoding='utf-8'))
            E, L = np.array(q['eye'])[::r['every']], np.array(q['look'])[::r['every']]
            E[:, 2] += r['wiggle'] * np.resize([1, 0, -1, 0], len(E))
            m = np.array(r['more'], float)
            E, L = np.concatenate([self.eye()[0][None], m[:, 0], E]), np.concatenate([m[:1, 1], m[:, 1], L])
        if below and self.conf.get('below'):
            E, L = np.concatenate([E, E * [1, 1, -1]]), np.concatenate([L, np.tile([0., 1, 0], (len(E), 1))])
        return E, L

    def reach(self):
        """打起来镜头可能去到的地方。"""
        return self.stands()[0]

    def far(self, P):
        """这些点离镜头多远：一般按主镜头算；镜头跟着人走的场地，按一路上离得最近的那一处算。"""
        E = self.reach() if 'path' in self.conf['reach'] else self.eye()[0][None]
        P, d = np.asarray(P, float), None
        for e in E:
            q = ((P - e) ** 2).sum(-1)
            d = q if d is None else np.minimum(d, q)
        return np.sqrt(d)


def arena():
    """命令行第一个参数是场地名。"""
    return Arena(sys.argv[1])


def face_normals(V, T):
    """没归一的面法线，长度是面积的两倍。"""
    return np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).astype(float)


def spots(V, step=2e-5):
    """每个点属于哪个位置（位置一样的点同一个号）。"""
    return np.unique(np.round(V / step).astype(np.int64), axis=0, return_index=True, return_inverse=True)[1:]


def weld(V, T):
    """位置一样的点并成一个，去掉没面积的面。"""
    first, inv = spots(V)
    T = inv.ravel()[T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    return V[first], T.astype(np.int32)


def used(V, T):
    """只留用到的点。"""
    u, i = np.unique(T, return_inverse=True)
    return V[u], i.reshape(-1, 3).astype(np.int32)


def pieces(V, T):
    """连在一起的算一块，返回 (几块, 每个点属于哪块)。"""
    e = np.concatenate([T[:, :2], T[:, 1:]])
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2), False)


def smooth_normals(V, T):
    """平滑法线。同一处、朝向差不多的点一起算；一张薄片正反两面的点位置一样，但不能混，混了法线会抵掉。"""
    f = face_normals(V, T)
    n = np.zeros((len(V), 3))
    for k in range(3):
        np.add.at(n, T[:, k], f)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
    p = spots(V)[1].ravel()
    o = np.argsort(p, kind='stable')
    pairs = []
    for s in range(1, 7):                                                   # 一处一般不超过六七个点
        a, b = o[:-s], o[s:]
        m = (p[a] == p[b])
        a, b = a[m], b[m]
        k = (n[a] * n[b]).sum(1) > -.2
        pairs.append(np.stack([a[k], b[k]], 1))
    e = np.concatenate(pairs)
    g = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2), False)[1]
    n = np.zeros((g.max() + 1, 3))
    for k in range(3):
        np.add.at(n, g[T[:, k]], f)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
    return n[g]


def rays(meshes):
    """把一堆 (点, 面) 放进一个能打射线的场景。"""
    from embreex import rtcore_scene
    from embreex.mesh_construction import TriangleMesh
    V, T, o = [], [], 0
    for v, t in meshes:
        V.append(v)
        T.append(t + o)
        o += len(v)
    s = rtcore_scene.EmbreeScene()
    TriangleMesh(s, np.concatenate(V).astype(np.float32), np.concatenate(T).astype(np.int32))
    return s


def seen_from(scene, eye, P, slack, slope):
    """从 eye 看 P 里的每个点有没有被挡住。slack + slope × 距离 是允许的误差（米）。返回 (看得见, 视线方向)。"""
    d = P - eye
    r = np.linalg.norm(d, axis=1)
    d = d / r[:, None]
    h = scene.run(np.repeat(np.asarray(eye, np.float32)[None], len(P), 0), d.astype(np.float32), query='DISTANCE')
    return h > r - (slack + slope * r), d


def corners(A, near=.8):
    """每个三角面取一圈点：正中、三个角附近、三条边附近。A 是 (面, 3, 3)。"""
    far = (1 - near) / 2
    w = [(1 / 3,) * 3, (near, far, far), (far, near, far), (far, far, near), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)]
    return [np.einsum('nij,i->nj', A, np.array(b)) for b in w]


def new_mesh(name, V, T, uv=None):
    """点和三角面做成 Blender 的网格。uv 是每个点一个坐标。"""
    import bpy
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(T.size)
    me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32))
    me.polygons.add(len(T))
    me.polygons.foreach_set('loop_start', np.arange(0, T.size, 3, dtype=np.int32))
    if uv is not None:
        me.uv_layers.new(name='uv').data.foreach_set('uv', uv[T.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    return me


def srgb(x):
    x = np.clip(x, 0, None)
    return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
