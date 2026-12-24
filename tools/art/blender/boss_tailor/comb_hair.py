"""她头顶那块头发模型是一整片光的，低头时头顶朝着镜头，看着像个光脑袋。这里照头缝把它梳成一绺一绺，直接画在贴图上。

    comb(贴图, 顶点, 法线, 贴图坐标, 三角, 哪些点跟着头) → 新贴图

位置都是站直时的（x 朝前，y 朝上，z 朝镜头，米）。头发从正中的头缝分到两边，绕过头顶往后收到辫子那儿；
先分大绺，大绺里再分细的，缝有深有浅、走一段就合上，不然像斑马。辫子以下模型自己有起伏，不画；刘海底下的额头也不画。
"""
import numpy as np
from scipy import ndimage as nd

AXIS_Y = 2.44                    # 头发绕着这么高的一根前后轴往两边分
BRAID_Y, BRAID_SLOPE = 2.475, -0.10      # 辫子那一圈多高：前低后高
BROW_Y = 2.535                   # 额头最高到这儿
LOCKS = ((9.0, 21.0, 2.1, (0.20, 0.58), 0.12), (3.5, 8.0, 0.95, (0.04, 0.30), 0.06))      # 一绺多宽（度，从到）、缝多宽、缝多深、绺和绺差多少明暗


def _step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _strands(q, mid, seed=5):
    """头上这些点，颜色各乘多少。"""
    x, y, z = q.T
    turn = np.degrees(np.arctan2(z - mid, np.maximum(y - AXIS_Y, -0.02)))      # 离正顶多少度
    right = turn >= 0
    back = 1 - _step(0.02, 0.27, x)                                             # 越往后，从头缝里分出来的头发越往两边走
    s = np.abs(turn) - 34 * back + 2.6 * np.sin(x * 31 + right * 1.7) + 1.4 * np.sin(x * 67 + turn * 0.06 + right)
    r = np.random.default_rng(seed)
    k = np.ones(len(q))
    for half in (False, True):
        m = right == half
        for lo, hi, wide, deep, tone in LOCKS:
            w = r.uniform(lo, hi, 60)
            edge = np.concatenate([[-45], -45 + np.cumsum(w)])
            depth, phase, often, shade = r.uniform(*deep, 61), r.uniform(0, 6.28, 61), r.uniform(14, 34, 61), r.uniform(-1, 1, 61)
            i = np.clip(np.searchsorted(edge, s[m]) - 1, 0, 59)
            f = (s[m] - edge[i]) / w[i]
            j = np.where(f > 0.5, i + 1, i)
            along = 0.65 + 0.35 * np.sin(x[m] * often[j] + phase[j])
            gap = np.exp(-(np.minimum(f, 1 - f) * w[i] / (wide * (0.5 + 0.5 * along))) ** 2)
            k[m] *= (1 - depth[j] * along * gap) * (1 + tone * shade[i]) * (0.90 + 0.10 * np.sin(np.pi * f))
    k *= 1 - 0.50 * np.exp(-(np.abs(turn) / 3.2) ** 2) * _step(0.05, 0.12, x)      # 头缝
    return 1 + (k - 1) * _step(BRAID_Y - 0.030, BRAID_Y + 0.012, y - BRAID_SLOPE * (x - 0.14))


def comb(tex, P, N, U, F, head):
    size = tex.shape[0]
    top = P[head & (P[:, 1] > P[head][:, 1].max() - 0.07)]
    mid = float(top[:, 2].min() + top[:, 2].max()) / 2
    F = F[head[F].all(1)]
    F = F[P[F][:, :, 1].max(1) > BRAID_Y - 0.04]
    k = np.ones((size, size), np.float32)
    done = np.zeros((size, size), bool)
    for t in F:
        uv = U[t] * size - 0.5
        lo = np.maximum(np.floor(uv.min(0)).astype(int) - 1, 0)
        hi = np.minimum(np.ceil(uv.max(0)).astype(int) + 2, size)
        a, b, c = uv
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if (hi <= lo).any() or abs(d) < 1e-9:
            continue
        gx, gy = (g.ravel() for g in np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])))
        w1 = ((gx - a[0]) * (c[1] - a[1]) - (gy - a[1]) * (c[0] - a[0])) / d
        w2 = ((b[0] - a[0]) * (gy - a[1]) - (b[1] - a[1]) * (gx - a[0])) / d
        w = np.stack([1 - w1 - w2, w1, w2], 1)
        ok = (w >= -0.7 / max(abs(d) ** 0.5, 1)).all(1)
        if not ok.any():
            continue
        q, n = w[ok] @ P[t], w[ok] @ N[t]
        v = _strands(q, mid)
        v[(np.abs(q[:, 2] - mid) < 0.085) & (q[:, 0] > 0.20) & (n[:, 0] > 0.35) & (q[:, 1] < BROW_Y)] = 1      # 额头
        k[gy[ok], gx[ok]] = v
        done[gy[ok], gx[ok]] = True
    far, at = nd.distance_transform_edt(~done, return_indices=True)      # 每一小块往外多画几格，缩小了看边上才不露原色
    rim = (far > 0) & (far <= 4) & (tex.mean(2) > 120)
    k[rim] = k[at[0][rim], at[1][rim]]
    return np.clip(tex * k[..., None], 0, 255).astype(np.uint8)
