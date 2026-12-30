"""袖子、下摆、手掌有的地方一格就翻过去一大截，正常放是闪一下，慢放、一格格走就很扎眼。这里把它摊到前后几格里转完。

只动三样：上臂和小臂绕自己转了多少（袖口朝哪边）、手掌朝哪边、下摆每片的朝向。刀、脚、头和每个关节在哪，一点不动。新旧两版用同一套，
这样比的还是动作。袖子翻是因为胳膊快伸直的时候，胳膊肘朝哪边算不准；手掌翻是换握法那一格；下摆翻是被腿顶着，一格就从腿这边穿到那边。"""
import numpy as np


def ease(y, w, lam):
    """带权重的平滑：w 大的格照原来的走，w 小的格听前后的。y 是 [格, 几个数]。"""
    n = len(y)
    D = np.zeros((n - 2, n))
    k = np.arange(n - 2)
    D[k, k], D[k, k + 1], D[k, k + 2] = 1, -2, 1
    return np.linalg.solve(np.diag(w) + lam * D.T @ D, w[:, None] * y)


def turn(ax, deg):
    """一串绕轴转：ax [格, 3]，deg 是弧度。"""
    c, s = np.cos(deg)[:, None, None], np.sin(deg)[:, None, None]
    x, y, z = ax.T
    K = np.stack([0 * x, -z, y, z, 0 * x, -x, -y, x, 0 * x], 1).reshape(-1, 3, 3)
    return np.eye(3) * c + s * K + (1 - c) * ax[:, :, None] * ax[:, None, :]


unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def sleeve(H, R, i, kid, rh, bent, lam=1.5, end=None):
    """第 i 根骨头（上臂或小臂）绕自己转的角度理顺；bent = 胳膊弯了多少，伸直的时候那个角度不作数。"""
    a = unit(H[:, kid] - H[:, i])
    a0 = unit(rh[kid] - rh[i])
    p0 = unit(np.cross(a0, [0.0, 1.0, 0.0] if abs(a0[1]) < 0.9 else [1.0, 0.0, 0.0]))
    u = np.empty_like(a)                                                     # 量角度的起点：跟着胳膊一格一格转过来，自己不拧
    u[0] = unit(p0 - a[0] * (p0 @ a[0])) if abs(p0 @ a[0]) < 0.9 else unit(np.cross(a[0], p0))
    for t in range(1, len(a)):
        c, v = a[t - 1] @ a[t], np.cross(a[t - 1], a[t])
        q = u[t - 1]
        q = q * c + np.cross(v, q) + v * (v @ q) / max(1.0 + c, 1e-6)
        u[t] = unit(q - a[t] * (q @ a[t]))
    p = R[:, i] @ p0
    th = np.unwrap(np.arctan2((p * np.cross(a, u)).sum(1), (p * u).sum(1)))
    w = np.clip(bent, 0.0, 1.0) ** 2 + 0.01
    if end is not None:
        w[end:] = 1e6
    new = ease(th[:, None], w, lam)[:, 0]
    n = len(a) if end is None else end
    R[:n, i] = turn(a[:n], (new - th)[:n]) @ R[:n, i]


def mat(q):
    x, y, z, s = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * s), 2 * (x * z + y * s), 2 * (x * y + z * s), 1 - 2 * (x * x + z * z), 2 * (y * z - x * s), 2 * (x * z - y * s), 2 * (y * z + x * s), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)


def mend(R, base, i, jump, end=None):
    """骨头 i 相对 base 这根骨头的朝向：哪一格突然转得比前后两格都多出 jump 度，就把前后几格重新匀着转过去。end = 从这一格起一点不动。"""
    from 主角骨架 import quat
    q = quat(np.einsum("tji,tjk->tik", R[:, base], R[:, i]))
    top = len(q) - 1 if end is None else end
    fix = np.zeros(len(q), bool)
    for _ in range(4):
        g = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
        e = np.zeros_like(g)
        e[1:-1] = g[1:-1] - np.maximum(g[:-2], g[2:])
        run = []
        for k in np.where(e[:top] > jump)[0]:
            m = 1 if g[k] < 50 else 2 if g[k] < 110 else 3                   # 翻得越多，匀到越多格里
            a, b = max(0, k - m), min(top, k + 1 + m)
            if run and a <= run[-1][1]:
                run[-1][1] = b
            else:
                run.append([a, b])
        if not run:
            break
        for a, b in run:
            c = float(q[a] @ q[b])
            z = q[b] * (1 if c >= 0 else -1)
            w = np.arccos(min(1.0, abs(c)))
            u = np.linspace(0, 1, b - a + 1)[:, None]
            q[a:b + 1] = q[a] * (1 - u) + z * u if w < 1e-4 else (np.sin((1 - u) * w) * q[a] + np.sin(u * w) * z) / np.sin(w)
            fix[a:b + 1] = True
        q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]
    if fix.any():
        near = np.convolve(fix, np.ones(3), "same") > 0
        w = np.where(near, 1.0, 60.0)
        w[0] = w[-1] = 60.0
        if end is not None:
            w[end:] = 1e6
        q = unit(ease(q, w, 0.4))                                            # 接头的地方揉圆
        n = len(q) if end is None else end
        R[:n, i] = R[:n, base] @ mat(q[:n])
        near[n:] = False
        return near
    return fix


def floor(H, R, one, two, off, tip, out, on, low=0.02):
    """匀过去的那几格，下摆可能要从地底下穿过去：扎下去的那一节抬到贴着地面。off、tip = 上节、下节在原来站姿里有多长、朝哪；out = 这一片朝外的方向（跟着胯）。"""
    def lift(v, z, o):
        n = float(np.linalg.norm(v))
        if v[2] >= z:
            return np.eye(3)
        z = min(z, 0.95 * n)
        h = np.array([v[0] + 0.1 * n * o[0], v[1] + 0.1 * n * o[1], 0.0])
        a, b = v / n, unit(h) * np.sqrt(1 - (z / n) ** 2) + np.array([0, 0, z / n])
        w, c = np.cross(a, b), float(a @ b)
        K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
        return np.eye(3) + K + K @ K / max(1.0 + c, 1e-6)

    for t in np.where(on)[0]:
        R[t, one] = lift(R[t, one] @ off, low - H[t, one, 2], out[t]) @ R[t, one]
        H[t, two] = H[t, one] + R[t, one] @ off
        R[t, two] = lift(R[t, two] @ tip, low - H[t, two, 2], out[t]) @ R[t, two]


def calm(rig, H, R, end=None):
    """就地改 H、R（编排坐标，每格每根骨头的头和朝向）。end = 从这一格起是锁过版的，一点不动。"""
    i, rh = rig.r.i, np.asarray(rig.r.rh, float)
    for s in "RL":
        u, f, h = i["uarm_" + s], i["farm_" + s], i["hand_" + s]
        bent = np.linalg.norm(np.cross(unit(H[:, f] - H[:, u]), unit(H[:, h] - H[:, f])), axis=1)
        sleeve(H, R, u, f, rh, bent, end=end)
        sleeve(H, R, f, h, rh, bent, end=end)
        mend(R, f, h, 30.0, end)
    for s, o in (("F", (1, 0, 0)), ("B", (-1, 0, 0)), ("R", (0, -1, 0)), ("L", (0, 1, 0))):
        one, two = i["skirt_%s1" % s], i["skirt_%s2" % s]
        on = mend(R, i["hips"], one, 8.0, end) | mend(R, i["hips"], two, 8.0, end)
        n = len(H) if end is None else end
        H[:n, two] = H[:n, one] + R[:n, one] @ (rh[two] - rh[one])
        floor(H, R, one, two, rh[two] - rh[one], np.asarray(rig.r.rr[two])[:, 1] * float(rig.r.len[two]), R[:, i["hips"]] @ np.array(o, float), on)
