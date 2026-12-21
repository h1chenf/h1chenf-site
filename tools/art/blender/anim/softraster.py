"""极简正交软件光栅器（纯 numpy）：给 3D→像素精灵烘焙用。

为什么不用 Cycles：精灵只有 60px 高，要的是"每个像素属于哪块材质、朝向哪"这种干净的硬边数据，
不是带抗锯齿和噪点的照片。自己光栅化可以直接出材质 ID 图、法线图、深度图，逐帧稳定、没有随机噪点，
4 千多面的角色一帧不到半秒。

坐标约定：画面右 = right，画面上 = up，朝向镜头 = toward（三者互相垂直的单位向量，世界坐标）。
"""
from __future__ import annotations

import numpy as np


def rasterize(verts, tris, tri_id, vnormals, right, up, toward,
              px_per_unit, width, height, origin_px, ss=1):
    """返回 (ids, normals, depth)。

    verts      (N,3) 世界坐标
    tris       (M,3) 顶点序号
    tri_id     (M,)  每个三角面的材质编号（>=1；0 留给"空"）
    vnormals   (N,3) 顶点法线（世界），或 (M,3,3) 每面每角法线
    origin_px  世界原点（脚底）落在画面的哪个像素 (x, y)，y 向下
    ss         超采样倍数；输出尺寸 = (height*ss, width*ss)

    ids      (H,W) int16，0 = 空
    normals  (H,W,3) float32，画面空间法线 (x 右, y 上, z 朝镜头)
    depth    (H,W) float32，越大越靠近镜头；空 = -inf
    """
    right = np.asarray(right, np.float64)
    up = np.asarray(up, np.float64)
    toward = np.asarray(toward, np.float64)
    V = np.asarray(verts, np.float64)
    s = px_per_unit * ss
    W, H = width * ss, height * ss
    sx = V @ right * s + origin_px[0] * ss
    sy = origin_px[1] * ss - V @ up * s
    sz = V @ toward
    basis = np.stack([right, up, toward], axis=1)      # 世界 → 画面
    per_corner = np.asarray(vnormals).ndim == 3
    N = np.asarray(vnormals, np.float64) @ basis

    ids = np.zeros((H, W), np.int16)
    nrm = np.zeros((H, W, 3), np.float32)
    depth = np.full((H, W), -np.inf, np.float32)

    T = np.asarray(tris)
    x0, x1, x2 = sx[T[:, 0]], sx[T[:, 1]], sx[T[:, 2]]
    y0, y1, y2 = sy[T[:, 0]], sy[T[:, 1]], sy[T[:, 2]]
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    xmin = np.clip(np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(int), 0, W - 1)
    xmax = np.clip(np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(int), 0, W - 1)
    ymin = np.clip(np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(int), 0, H - 1)
    ymax = np.clip(np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(int), 0, H - 1)
    for i in range(len(T)):
        a = area[i]
        if abs(a) < 1e-12:
            continue
        xs = np.arange(xmin[i], xmax[i] + 1) + 0.5
        ys = np.arange(ymin[i], ymax[i] + 1) + 0.5
        if xs.size == 0 or ys.size == 0:
            continue
        px, py = np.meshgrid(xs, ys)
        w0 = ((x1[i] - px) * (y2[i] - py) - (x2[i] - px) * (y1[i] - py)) / a
        w1 = ((x2[i] - px) * (y0[i] - py) - (x0[i] - px) * (y2[i] - py)) / a
        w2 = 1.0 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue
        i0, i1, i2 = T[i]
        z = w0 * sz[i0] + w1 * sz[i1] + w2 * sz[i2]
        sl = (slice(ymin[i], ymax[i] + 1), slice(xmin[i], xmax[i] + 1))
        win = inside & (z > depth[sl])
        if not win.any():
            continue
        depth[sl][win] = z[win]
        ids[sl][win] = tri_id[i]
        if per_corner:
            n0, n1, n2 = N[i, 0], N[i, 1], N[i, 2]
        else:
            n0, n1, n2 = N[i0], N[i1], N[i2]
        n = w0[..., None] * n0 + w1[..., None] * n1 + w2[..., None] * n2
        nrm[sl][win] = n[win]
    # 背面（布片的反面）法线翻向镜头，否则薄布背面会是黑的
    back = nrm[..., 2] < 0
    nrm[back] *= -1
    ln = np.linalg.norm(nrm, axis=2, keepdims=True)
    nrm = np.where(ln > 1e-8, nrm / np.maximum(ln, 1e-8), 0).astype(np.float32)
    return ids, nrm, depth


def downsample(ids, nrm, depth, ss, n_ids, min_cover=0.5, thin_ids=(), thin_cover=0.2):
    """把超采样结果压成像素：每个像素取覆盖最多的材质；覆盖不到一半算空。
    thin_ids 里的材质（刀这种细东西）只要占到 thin_cover 就保留，免得细刀断成虚线。
    返回 (ids, normals, depth, alpha_cover)。"""
    H, W = ids.shape[0] // ss, ids.shape[1] // ss
    blk = ids.reshape(H, ss, W, ss).transpose(0, 2, 1, 3).reshape(H, W, ss * ss)
    nb = nrm.reshape(H, ss, W, ss, 3).transpose(0, 2, 1, 3, 4).reshape(H, W, ss * ss, 3)
    db = depth.reshape(H, ss, W, ss).transpose(0, 2, 1, 3).reshape(H, W, ss * ss)
    counts = np.stack([(blk == k).sum(axis=2) for k in range(n_ids + 1)], axis=2)   # (H,W,n+1)
    cover = 1.0 - counts[..., 0] / (ss * ss)
    fg = counts.copy()
    fg[..., 0] = -1
    best = fg.argmax(axis=2)
    out = np.where(cover >= min_cover, best, 0)
    for t in thin_ids:
        frac = counts[..., t] / (ss * ss)
        out = np.where((frac >= thin_cover) & (frac >= cover * 0.5), t, out)
    sel = (blk == out[..., None]) & (out[..., None] > 0)
    cnt = np.maximum(sel.sum(axis=2), 1)
    n = (nb * sel[..., None]).sum(axis=2) / cnt[..., None]
    ln = np.linalg.norm(n, axis=2, keepdims=True)
    n = np.where(ln > 1e-8, n / np.maximum(ln, 1e-8), 0)
    d = np.where(sel, db, -np.inf).max(axis=2)
    return out.astype(np.int16), n.astype(np.float32), d.astype(np.float32), cover.astype(np.float32)
