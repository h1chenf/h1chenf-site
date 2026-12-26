"""主角身上的光：沿着路每半米站一站，看哪几盏灯照得到他的腿、腰、头，四面八方各有多亮。man.gd 读。"""
import numpy as np
from kit import unit
import light as l, pack
TALL = (.30, .95, 1.58)


def man(feet, step, lamps, items, colour, sky, block=(), log=True):
    """feet：一站一站脚在哪；lamps：[(位置, 多亮, 灯多大, 照多远, 冷不冷)]；items：pack.save 的那一份；colour(件) → 每个点看上去多亮（三色）；sky(方向) → 颜色；block：哪些件不挡光。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    solid = [i for i in items if len(i['F']) and not i['名'].startswith(tuple(block))]; S = rs.EmbreeScene(); [TriangleMesh(S, np.asarray(i['V'], float)[i['F']].astype(np.float32)) for i in solid]; rad = np.vstack([colour(i)[i['F']].mean(1) for i in solid]).astype(np.float32); first = np.r_[0, np.cumsum([len(i['F']) for i in solid])][:-1]; g = np.random.default_rng(1); out = []; n = len(feet); P = np.stack([feet + [0, 0, h] for h in TALL], 1).reshape(-1, 3)
    for at, w, size, reach, cold in lamps:
        d = np.asarray(at) - P; far = np.linalg.norm(d, axis=1); s = np.nonzero(far < reach)[0]; v = np.zeros(len(P))
        if len(s):
            for q in np.vstack([np.zeros(3), unit(g.normal(0, 1, (15, 3)))]) * size: t = np.asarray(at) + q - P[s]; m = np.linalg.norm(t, axis=1); v[s] += S.run(P[s].astype(np.float32), (t / m[:, None]).astype(np.float32), dists=(m - .03).astype(np.float32), query='OCCLUDED') < 0
            v[s] *= (1 - (far[s] / reach) ** 4) ** 2 / 16
        v = v.reshape(n, 3); e = (v.mean(1) * w / ((far.reshape(n, 3)[:, 1]) ** 2 + .3)); hit = np.nonzero(e > .0015)[0]
        if len(hit): a, b = hit[0], hit[-1] + 1; out.append({'at': pack.turn(at).round(3).tolist(), 'w': round(float(w), 4), 'from': int(a), 'see': v[a:b].round(2).reshape(-1).tolist(), **({'cold': float(cold)} if cold else {})})
    D = l.ball(600); amb = np.zeros((n, 6, 3)); ax = np.array([(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0)], float)          # Godot 的 +x -x +y -y +z -z 在这边是哪
    sk = np.array([sky(d) for d in D])
    for d, c in zip(D, sk): h = S.run(P.astype(np.float32), np.broadcast_to(d.astype(np.float32), P.shape).copy(), output=1); i = h['primID']; L = np.where((i >= 0)[:, None], rad[first[h['geomID'].clip(0)] + i.clip(0)], c); amb += L.reshape(n, 3, 3).mean(1)[:, None] * np.maximum(ax @ d, 0)[None, :, None] * 4 / len(D)
    if log: print('主角身上的光', n, '站', len(out), '盏灯照得到，最亮一站', round(max(sum(np.mean(q['see'][(i - q['from']) * 3:(i - q['from']) * 3 + 3]) * q['w'] / (np.sum((np.array(q['at']) - pack.turn(feet[i] + [0, 0, .95])) ** 2) + .3) for q in out if 0 <= i - q['from'] < len(q['see']) // 3) for i in range(n)), 2))
    return dict(step=step, lamps=out, amb=amb.reshape(n, 18).round(5).tolist())
