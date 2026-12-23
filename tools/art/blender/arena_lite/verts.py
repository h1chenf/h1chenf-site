"""第五步半：又细又密的石条（窗花格这类）不排进贴图，颜色直接存在点上。

一根石条在贴图上只有三四格宽，四周还要留空，几千根排下来一半的图都空着；它自己的点本来就密，光在上头变得又慢，存在点上反而清楚。
配置里 by_vertex 点名的件走这一步，atlas.py 会把它们看得见的面存进 条.pkl。没有点名就什么也不做。

用法：blender-py verts.py 场地名          十几万个点约两分钟
"""
import collections
import time

import bpy
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

import lite

SAMPLES = 12                                    # 每个面的每个角采几次；一个点周围有五六个角，合起来六七十次
OFF = .004                                      # 从原来的面上抬起来几米再烘，免得被它自己挡住
IN, FAR = .30, .35                              # 每个角往面当中收这么多再采，最多收几米：石条两头常埋在别的石头里，在角上采是黑的
DARK = .2                                       # 比这一整条里偏亮的地方暗到这个份上，算埋住了，不算数
ROUNDS = 2                                      # 和旁边的点匀几遍


def corners(V, T, N):
    """每个面的三个角各自往面当中收一点。返回 (点, 朝向)，一面三个，挨着排。"""
    P, Q = V[T], N[T]
    c, n = P.mean(1, keepdims=True), Q.mean(1, keepdims=True)
    d = np.linalg.norm(c - P, axis=2, keepdims=True)
    k = np.minimum(IN, FAR / np.maximum(d, 1e-9))
    Q = Q + (n - Q) * k
    return (P + (c - P) * k).reshape(-1, 3), (Q / np.maximum(np.linalg.norm(Q, axis=2, keepdims=True), 1e-9)).reshape(-1, 3)


def gather(V, T, C):
    """角上的颜色并回点上。埋住的不算；一圈全埋住的，从旁边的点接过来。"""
    lum, piece = C @ [.2126, .7152, .0722], np.repeat(lite.pieces(V, T)[1][T[:, 0]], 3)
    order = np.lexsort((lum, piece))
    count = np.bincount(piece)
    top = lum[order][np.r_[0, count.cumsum()[:-1]] + count * 3 // 4]        # 四分之三位
    a = np.repeat(np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1), 3)
    w = np.where(lum > DARK * np.maximum(top[piece], .25 * np.median(lum)), a + 1e-7, 0)
    k, W = T.ravel(), np.zeros(len(V))
    np.add.at(W, k, w)
    out = np.stack([np.bincount(k, w * C[:, i], len(V)) for i in range(3)], 1) / np.maximum(W, 1e-12)[:, None]
    good, e = W > 0, np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    for _ in range(12):
        if good.all():
            break
        f = e[good[e[:, 0]] & ~good[e[:, 1]]]
        if not len(f):
            break
        n = np.bincount(f[:, 1], minlength=len(V))
        for i in range(3):
            out[:, i] = np.where(good | (n == 0), out[:, i], np.bincount(f[:, 1], out[f[:, 0], i], len(V)) / np.maximum(n, 1))
        good = good | (n > 0)
    if not good.all():                                                      # 整条都埋着的，照抄离它最近的那条
        out[~good] = out[good][cKDTree(V[good]).query(V[~good])[1]]
    return out


def even(V, T, N, C):
    """和同一处的点、旁边朝向差不多的点匀一匀，去掉麻点。"""
    spot = lite.spots(V)[1].ravel()
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    order = np.argsort(spot, kind='stable')
    same = np.stack([order[:-1], order[1:]], 1)[spot[order[:-1]] == spot[order[1:]]]
    e = np.concatenate([e, same])
    w = np.clip((N[e[:, 0]] * N[e[:, 1]]).sum(1), 0, 1) ** 2 * .5 + 1e-6
    A = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(V),) * 2).tocsr()
    total = np.asarray(A.sum(1)).ravel() + 1
    for _ in range(ROUNDS):
        C = (A @ C + C) / total[:, None]
    return C


def main():
    a, start = lite.arena(), time.time()
    if not a.conf.get('by_vertex'):
        return
    hi, parts = a.load('hi.pkl'), a.load('条.pkl')
    bpy.ops.wm.open_mainfile(filepath=a.path('hires.blend'))
    s, where = bpy.context.scene, a.load('where.pkl')
    only = {c for o in s.objects if o.type == 'LIGHT' for c in (o.light_linking.receiver_collection, o.light_linking.blocker_collection) if c}
    s.render.engine, s.camera = 'CYCLES', bpy.data.objects[a.conf['camera']]
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = a.conf.get('line_samples', [0, SAMPLES])[1], False, False
    b = s.render.bake
    b.view_from, b.use_selected_to_active = 'ACTIVE_CAMERA', False
    b.use_pass_direct = b.use_pass_indirect = b.use_pass_color = True
    groups, out, own = collections.defaultdict(list), {}, tuple(a.conf.get('own_light', ('\0',)))       # own_light：自己发光、不靠灯的件（写在点上的云），没有麻点，匀了反而糊
    for n in parts:
        groups[where[n]].append(n)
    for home, names in groups.items():                                      # 受同一批灯照的一起烘
        mats = sorted({m for n in names for m in hi[n]['mats']})
        bits, o = [], 0
        for n in names:
            V, T = lite.used(*parts[n])
            d = hi[n]
            N = lite.smooth_normals(V, T)
            P, Q = corners(V, T, N)
            i = cKDTree(d['V']).query(V)[1][T.ravel()]                      # 深浅从原来最近的那个点上抄
            back = np.linalg.inv(d['M'])
            bits.append((P + Q * OFF, Q, np.arange(len(P)).reshape(-1, 3) + o, np.full(len(T), mats.index(d['mats'][0]), np.int32), P @ back[:3, :3].T + back[:3, 3], d['tone'][i], V, T, N))
            o += len(P)
        P, Q, T, K, local, tone = (np.concatenate(x) for x in list(zip(*bits))[:6])
        me = lite.new_mesh('条', P, T)
        me.polygons.foreach_set('material_index', K)
        me.normals_split_custom_set_from_vertices(Q.astype(np.float32))
        me.attributes.new('物坐标', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', local.astype(np.float32).ravel())
        me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', tone.astype(np.float32).ravel())
        me.color_attributes.active_color = me.color_attributes.new('烘', 'FLOAT_COLOR', 'POINT')
        for m in mats:
            me.materials.append(bpy.data.materials[m])
        ob = bpy.data.objects.new('条', me)
        s.collection.objects.link(ob)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
        for c in only:
            if home in c.objects:
                c.objects.link(ob)
        for x in s.objects:
            x.select_set(x is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type='COMBINED', target='VERTEX_COLORS')
        c = np.empty(len(P) * 4, np.float32)
        me.color_attributes['烘'].data.foreach_get('color', c)
        c, o = np.nan_to_num(c.reshape(-1, 4)[:, :3]).clip(0, 4), 0
        for n, q in zip(names, bits):
            v, t = q[6], q[7]
            x = gather(v, t, c[o:o + 3 * len(t)])
            x = x if n.startswith(own) else even(v, t, q[8], x)
            out[n] = (v.astype(np.float32), t, lite.srgb(x).clip(0, 1).astype(np.float32))
            o += 3 * len(t)
        bpy.data.objects.remove(ob)
    a.save('条色.pkl', out)
    print(sum(len(v) for v, _, _ in out.values()), '个点', sum(len(t) for _, t, _ in out.values()), '个面', round(time.time() - start), 's')


if __name__ == '__main__':
    main()
