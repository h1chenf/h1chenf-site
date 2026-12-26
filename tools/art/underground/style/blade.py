"""光刀的那张图。站在光那边正着看过来，每一点最先碰到的东西有多远；再按 mask 把不要光的地方遮掉。着色器在 blade.gdshaderinc 里拿它比一比，就知道照没照到。
只管不会挪的东西挡出来的影子。人不进这张图，人身上的明暗是走进去现比的。"""
import numpy as np
from PIL import Image
from kit import unit
import pack
SLACK = .03          # 存的时候让出三厘米，面自己不挡自己


class Blade:
    def __init__(s, to, mask, box, col, power, res=.014):
        """to：往光那边看的方向；mask(点) → 这一处放几成光，0 到 1；box：管哪一块地方（两个对角）；col、power：正对着光、底色 1 的东西有多亮；res：图上一格几米。"""
        s.to = unit(np.asarray(to, float)); s.mask, s.col = mask, np.asarray(col, float) * power; s.a = unit(np.cross(s.to, [0, 0, 1.0])); s.b = np.cross(s.to, s.a); lo, hi = np.asarray(box, float); X = np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[m][2]] for i in (0, 1) for j in (0, 1) for m in (0, 1)]); q = np.stack([X @ s.a, X @ s.b, X @ s.to], 1); s.lo, s.hi = q.min(0), q.max(0); s.far = s.hi[2] - s.lo[2]; s.size = np.ceil((s.hi[:2] - s.lo[:2]) / res).astype(int)
    def bake(s, scene, path):
        w, h = s.size; u, v = (s.lo[0] + (np.arange(w) + .5) / w * (s.hi[0] - s.lo[0])), (s.lo[1] + (np.arange(h) + .5) / h * (s.hi[1] - s.lo[1])); d = np.empty((h, w), np.float32); m = np.empty((h, w), np.float32); D = np.broadcast_to((-s.to).astype(np.float32), (w, 3)).copy()
        for i in range(0, h, 64):
            V, U = np.meshgrid(v[i:i + 64], u, indexing='ij'); O = (U[..., None] * s.a + V[..., None] * s.b + s.hi[2] * s.to).reshape(-1, 3); E = np.broadcast_to(D[:1], O.shape).copy(); r = scene.run(O.astype(np.float32), E, output=1); t = np.where(r['primID'] >= 0, r['tfar'], s.far); t = np.minimum(t, s.far); d[i:i + 64] = t.reshape(V.shape); m[i:i + 64] = s.mask(O - s.to * t[:, None]).reshape(V.shape)
        s.d, s.m = d, m; q = np.clip((d + SLACK) / s.far, 0, 1) * 65535; q = q.astype(np.uint16); Image.fromarray(np.dstack([q >> 8, q & 255, m * 255]).astype(np.uint8)).save(path, compress_level=4); s.name = path.split('/')[-1][:-4]; return s
    def lit(s, P, N=None):
        """这些点照到几成（粗算，给弹光用）。"""
        q = np.stack([P @ s.a, P @ s.b], 1); i = ((q - s.lo[:2]) / (s.hi[:2] - s.lo[:2]) * s.size).astype(int); ok = ((i >= 0) & (i < s.size)).all(1); i = np.clip(i, 0, s.size - 1); deep = s.hi[2] - P @ s.to; e = ok & (deep <= s.d[i[:, 1], i[:, 0]] + .06); return e * s.m[i[:, 1], i[:, 0]] * (1.0 if N is None else np.clip(N @ s.to, 0, 1))
    def shader(s, k):
        """着色器要的那几样，k 是 a 或 b。"""
        w = s.hi - s.lo; row = lambda e, lo, w: [*(pack.turn(e) / w).astype(float).tolist(), float(-lo / w)]; return {f'blade_{k}': s.name, f'blade_{k}_x': row(s.a, s.lo[0], w[0]), f'blade_{k}_y': row(s.b, s.lo[1], w[1]), f'blade_{k}_z': row(-s.to, -s.hi[2], s.far), f'blade_{k}_to': pack.turn(s.to).tolist(), f'blade_{k}_col': s.col.tolist()}
