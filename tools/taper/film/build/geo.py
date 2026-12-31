# 搭模型用的小工具。全用游戏里的坐标写：x 左右，y 往上，z 朝镜头；单位米。
# 每个“件”（part）攒一堆点和面，最后一起变成一个网格。面的朝向在这里就保证朝外，不靠事后重算。
import math, random
import numpy as np

PARTS = {}


class Part:
    def __init__(self, name):
        self.name = name
        self.v = []          # 点
        self.f = []          # 面（点的序号）
        self.uv = []         # 每个面每个角的 uv（米）
        self.sm = []         # 每个面平不平滑
        self.col = []        # 每个面每个角的顶点色 (r,g,b)：r = 苔，g = 湿/脏，b = 随机一个数
        self.n = 0

    def emit(self, verts, faces, uvs, smooth, centre=None, col=None):
        verts = np.asarray(verts, dtype=np.float64)
        if centre is not None:                 # 凸的东西：把朝里的面翻过来
            c = np.asarray(centre, dtype=np.float64)
            for i, f in enumerate(faces):
                p = verts[list(f)]
                nrm = np.zeros(3)
                for k in range(len(f)):        # Newell
                    a, b = p[k], p[(k + 1) % len(f)]
                    nrm += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
                if np.dot(nrm, p.mean(axis=0) - c) < 0:
                    faces[i] = tuple(reversed(f))
                    uvs[i] = list(reversed(uvs[i]))
        base = self.n
        self.v.extend(verts.tolist())
        self.n += len(verts)
        for i, f in enumerate(faces):
            self.f.append(tuple(base + k for k in f))
            self.uv.append(uvs[i])
            self.sm.append(smooth[i] if isinstance(smooth, (list, tuple)) else smooth)
            self.col.append([col if col is not None else (0.0, 0.0, 0.0)] * len(f))


def part(name):
    if name not in PARTS:
        PARTS[name] = Part(name)
    return PARTS[name]


def rot(rx=0.0, ry=0.0, rz=0.0):
    """绕 x、y、z 转（度），先 z 再 x 再 y。"""
    rx, ry, rz = math.radians(rx), math.radians(ry), math.radians(rz)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z


def box(p, c, size, R=None, bev=0.012, rng=None, jit=0.0, uvs=1.0, col=None):
    """倒了角的方块。c 中心，size 三边长。木纹（v）顺着最长的那条边。"""
    h = np.array(size, dtype=np.float64) * 0.5
    b = min(bev, h.min() * 0.45)
    V, idx = [], {}
    for a in (-1, 1):
        for bb in (-1, 1):
            for cc in (-1, 1):
                s = np.array([a, bb, cc], dtype=np.float64)
                for ax in range(3):            # 这个角上贴着三个大面的三个点
                    q = s * (h - b)
                    q[ax] = s[ax] * h[ax]
                    idx[(a, bb, cc, ax)] = len(V)
                    V.append(q)
    V = np.array(V)
    if rng is not None and jit > 0:
        V = V + (np.array([[rng.uniform(-1, 1) for _ in range(3)] for _ in range(len(V))]) * jit)
    F = []
    for ax in range(3):                        # 六个大面
        o = [k for k in range(3) if k != ax]
        for s in (-1, 1):
            quad = []
            for (u, w) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                key = [0, 0, 0]
                key[ax], key[o[0]], key[o[1]] = s, u, w
                quad.append(idx[(key[0], key[1], key[2], ax)])
            F.append(tuple(quad))
    for ax in range(3):                        # 十二条棱
        o = [k for k in range(3) if k != ax]
        for u in (-1, 1):
            for w in (-1, 1):
                quad = []
                for (s, face_ax) in ((-1, o[0]), (1, o[0]), (1, o[1]), (-1, o[1])):
                    key = [0, 0, 0]
                    key[ax], key[o[0]], key[o[1]] = s, u, w
                    quad.append(idx[(key[0], key[1], key[2], face_ax)])
                F.append(tuple(quad))
    for a in (-1, 1):                          # 八个角
        for bb in (-1, 1):
            for cc in (-1, 1):
                F.append((idx[(a, bb, cc, 0)], idx[(a, bb, cc, 1)], idx[(a, bb, cc, 2)]))
    g = int(np.argmax(h))                      # 最长的边
    off = (rng.uniform(0, 7), rng.uniform(0, 7)) if rng is not None else (0.0, 0.0)
    UV = []
    for f in F:
        pts = V[list(f)]
        nrm = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        k = int(np.argmax(np.abs(nrm)))
        o = [q for q in range(3) if q != k]
        if o[0] == g:
            o = [o[1], o[0]]
        UV.append([((pt[o[0]] + off[0]) * uvs, (pt[o[1]] + off[1]) * uvs) for pt in pts])
    if R is not None:
        V = V @ np.asarray(R).T
    V = V + np.asarray(c, dtype=np.float64)
    p.emit(V, F, UV, False, centre=c, col=col)


def _frame(d):
    d = d / np.linalg.norm(d)
    a = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.92 else np.array([1.0, 0.0, 0.0])
    u = np.cross(a, d)
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    return u, w


def tube(p, pts, radii, n=10, caps=(True, True), uvs=1.0, rng=None, col=None, squash=1.0):
    """顺着一串点走的圆管，粗细能变。柱子、檩、椽、树枝都用它。"""
    pts = [np.asarray(q, dtype=np.float64) for q in pts]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    rings = []
    u = w = None
    for i, q in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        if u is None:
            u, w = _frame(d)
        else:                                   # 顺着前一圈转过来，管子不拧
            dn = d / np.linalg.norm(d)
            u = u - dn * np.dot(u, dn)
            u /= np.linalg.norm(u)
            w = np.cross(dn, u)
        rings.append([q + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n) * squash) * radii[i] for k in range(n)])
    V = [x for r in rings for x in r]
    F, UV, S = [], [], []
    v0 = rng.uniform(0, 5) if rng is not None else 0.0
    run = [0.0]
    for i in range(1, len(pts)):
        run.append(run[-1] + float(np.linalg.norm(pts[i] - pts[i - 1])))
    for i in range(len(pts) - 1):
        ra = (radii[i] + radii[i + 1]) * 0.5
        for k in range(n):
            k2 = (k + 1) % n
            F.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k))
            ua, ub = 2 * math.pi * ra * k / n, 2 * math.pi * ra * (k + 1) / n
            UV.append([(ua * uvs, (run[i] + v0) * uvs), (ub * uvs, (run[i] + v0) * uvs), (ub * uvs, (run[i + 1] + v0) * uvs), (ua * uvs, (run[i + 1] + v0) * uvs)])
            S.append(True)
    base = len(V)
    for end, on in ((0, caps[0]), (len(pts) - 1, caps[1])):
        if not on:
            continue
        ring = rings[end]
        c = pts[end]
        s = len(V)
        V.extend(ring)                          # 盖子另用一圈点，边上的光不会糊
        f = tuple(range(s, s + n))
        F.append(f if end else tuple(reversed(f)))
        uvc = [((q - c)[0] * uvs + 0.5, (q - c)[2] * uvs + (q - c)[1] * uvs + 0.5) for q in ring]
        UV.append(uvc if end else list(reversed(uvc)))
        S.append(False)
    # 朝向：管壁按构造朝外，这里拿第一段验一下，不对就全翻
    V = np.array(V)
    f0 = F[0]
    q = V[list(f0)]
    nrm = np.cross(q[1] - q[0], q[2] - q[0])
    if np.dot(nrm, q.mean(axis=0) - (pts[0] + pts[1]) * 0.5) < 0:
        nside = (len(pts) - 1) * n
        for i in range(nside):
            F[i] = tuple(reversed(F[i]))
            UV[i] = list(reversed(UV[i]))
    # 盖子的朝向
    for i in range((len(pts) - 1) * n, len(F)):
        q = V[list(F[i])]
        nrm = np.zeros(3)
        for k in range(len(F[i])):
            a, b = q[k], q[(k + 1) % len(F[i])]
            nrm += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
        mid = (pts[0] + pts[-1]) * 0.5
        if np.dot(nrm, q.mean(axis=0) - mid) < 0:
            F[i] = tuple(reversed(F[i]))
            UV[i] = list(reversed(UV[i]))
    p.emit(V, F, UV, S, col=col)


def halfpipe(p, a, b, up, r, n=5, lift=0.0, uvs=1.0, col=None):
    """一片筒瓦：从 a 到 b 的半个圆筒，拱朝 up。下头（a）抬高 lift，压在下一片上。"""
    a, b, up = (np.asarray(q, dtype=np.float64) for q in (a, b, up))
    d = b - a
    L = float(np.linalg.norm(d))
    d /= L
    up = up - d * np.dot(up, d)
    up /= np.linalg.norm(up)
    side = np.cross(d, up)
    V, F, UV, S = [], [], [], []
    for end, c in ((0, a + up * lift), (1, b)):
        for k in range(n + 1):
            t = math.pi * k / n
            V.append(c + (side * math.cos(t) + up * math.sin(t)) * r)
    for k in range(n):
        F.append((k, k + 1, n + 1 + k + 1, n + 1 + k))
        ua, ub = r * math.pi * k / n, r * math.pi * (k + 1) / n
        UV.append([(ua * uvs, 0.0), (ub * uvs, 0.0), (ub * uvs, L * uvs), (ua * uvs, L * uvs)])
        S.append(True)
    s = len(V)                                  # 下头的半圆盖
    V.extend(V[0:n + 1])
    F.append(tuple(range(s, s + n + 1)))
    UV.append([(float(q[0]) * uvs, float(q[1]) * uvs) for q in V[s:s + n + 1]])
    S.append(False)
    V = np.array(V)
    q = V[list(F[0])]
    nrm = np.cross(q[1] - q[0], q[2] - q[0])
    if np.dot(nrm, q.mean(axis=0) - (a + b) * 0.5) < 0:
        for i in range(n):
            F[i] = tuple(reversed(F[i]))
            UV[i] = list(reversed(UV[i]))
    q = V[list(F[n])]
    nrm = np.cross(q[1] - q[0], q[2] - q[0])
    if np.dot(nrm, -d) < 0:
        F[n] = tuple(reversed(F[n]))
        UV[n] = list(reversed(UV[n]))
    p.emit(V, F, UV, S, col=col)


def lathe(p, c, profile, n=12, uvs=1.0, col=None):
    """绕竖轴转出来的东西：柱础、石灯、宝顶。profile 是一串 (半径, 高)，从下到上。"""
    c = np.asarray(c, dtype=np.float64)
    V, F, UV, S = [], [], [], []
    for (r, y) in profile:
        for k in range(n):
            t = 2 * math.pi * k / n
            V.append(c + np.array([math.cos(t) * r, y, math.sin(t) * r]))
    run = 0.0
    for i in range(len(profile) - 1):
        seg = math.hypot(profile[i + 1][0] - profile[i][0], profile[i + 1][1] - profile[i][1])
        ra = max(profile[i][0], profile[i + 1][0])
        for k in range(n):
            k2 = (k + 1) % n
            F.append((i * n + k, (i + 1) * n + k, (i + 1) * n + k2, i * n + k2))
            ua, ub = 2 * math.pi * ra * k / n, 2 * math.pi * ra * (k + 1) / n
            UV.append([(ua * uvs, run * uvs), (ua * uvs, (run + seg) * uvs), (ub * uvs, (run + seg) * uvs), (ub * uvs, run * uvs)])
            S.append(True)
        run += seg
    for end in (0, len(profile) - 1):
        if profile[end][0] < 1e-4:
            continue
        s = len(V)
        ring = V[end * n:(end + 1) * n]
        V.extend(ring)
        f = tuple(range(s, s + n))
        F.append(f if end == 0 else tuple(reversed(f)))
        uvc = [(float(q[0]) * uvs, float(q[2]) * uvs) for q in ring]
        UV.append(uvc if end == 0 else list(reversed(uvc)))
        S.append(False)
    mid = c + np.array([0.0, (profile[0][1] + profile[-1][1]) * 0.5, 0.0])
    p.emit(V, F, UV, S, centre=None, col=col)
    # 这类东西不一定凸，朝向按构造：从外面看逆时针。上面的写法已经是朝外的。


def quad(p, a, b, c, d, uv=None, smooth=False, col=None, two_sided=False):
    V = [a, b, c, d]
    if uv is None:
        la = float(np.linalg.norm(np.asarray(b) - np.asarray(a)))
        lb = float(np.linalg.norm(np.asarray(d) - np.asarray(a)))
        uv = [(0, 0), (la, 0), (la, lb), (0, lb)]
    p.emit(V, [(0, 1, 2, 3)], [list(uv)], smooth, col=col)
    if two_sided:
        p.emit(V, [(3, 2, 1, 0)], [list(reversed(list(uv)))], smooth, col=col)


def finish(bpy, G=None):
    """把攒好的件都变成物体。坐标在这里换成 Blender 的（z 朝上）。"""
    out = []
    for name, p in PARTS.items():
        if not p.f:
            continue
        me = bpy.data.meshes.new(name)
        V = np.array(p.v)
        Vb = np.stack([V[:, 0], -V[:, 2], V[:, 1]], axis=1)
        me.from_pydata(Vb.tolist(), [], p.f)
        me.update()
        uvl = me.uv_layers.new(name="UVMap")
        flat = [c for f in p.uv for uv in f for c in uv]
        uvl.data.foreach_set("uv", flat)
        cl = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        cflat = []
        for f in p.col:
            for c in f:
                cflat.extend((c[0], c[1], c[2], 1.0))
        cl.data.foreach_set("color", cflat)
        me.polygons.foreach_set("use_smooth", p.sm)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        me.materials.append(mat)
        out.append(ob)
        print("  %-14s %7d 面" % (name, sum(len(f) - 2 for f in p.f)))
    return out
