#!/usr/bin/env python3
"""边石坝里一盆一盆兜着的水面：cave_water.py [套名，不写就是 zc_rim_dam] [出图文件夹]。照水的道理来：先从头顶上往下量一遍石头有多高，再从外头往里漫，
每一窝能兜到多高就是它最低的那个豁口，水面比豁口低一厘米；兜不住的地方没有水，水位比外头的湖面还低的也不要（那儿铺着湖水）。平片的边往石头里藏一点。
四米一截，左右接着放正好对上（所以是接着三截一起算的）。写成 套名_water.glb，材质名 water，进游戏换成游戏里的水（没有贴图）。"""
import heapq, sys
from scipy import ndimage as ni
from scipy.spatial import Delaunay
from skimage import measure
from lib import *

STEP, LOW, LEAST, LAKE = 0.0160, 0.010, 0.010, -0.600           # 一格多大；水面比豁口低多少；小于这么多平方米的小水窝不要；外头的湖面多高
NAME = next((a for a in sys.argv[1:] if a.startswith('zc_')), 'zc_rim_dam')
DIR = next((a for a in sys.argv[1:] if not a.startswith('zc_')), os.path.join(OUT, 'kit'))
s = Shape(NAME[3:])
s.L.ask.argtypes = [C.c_int, F, F]
NX, (Z0, Z1) = int(round(4.0 / STEP)), (float(s.lo[2]), float(s.hi[2]))
NZ = int((Z1 - Z0) / STEP) + 1


def tops():
    """从头顶往下，每一格石头有多高"""
    xs, zs = -2.0 + (np.arange(NX) + 0.5) * STEP, Z0 + np.arange(NZ) * STEP
    p = np.zeros((NZ, NX, 3), np.float32)
    p[..., 0], p[..., 1], p[..., 2] = xs, s.hi[1], zs[:, None]
    p, d = p.reshape(-1, 3).copy(), np.zeros(NZ * NX, np.float32)
    go = np.arange(len(p))
    for _ in range(400):
        q, e = p[go].copy(), np.zeros(len(go), np.float32)
        s.L.ask(len(go), q, e)
        more = (e > 0.0015) & (q[:, 1] > s.lo[1])
        p[go, 1] -= np.where(more, np.maximum(e * 0.7, 0.0015), 0)
        go = go[more]
        if not len(go):
            break
    return p[:, 1].reshape(NZ, NX)


def flood(h):
    """从前头后头两边往里漫：每一格的水最高能到哪"""
    nz, nx = h.shape
    w, heap = np.full(h.shape, np.inf), []
    for i in range(nx):
        for k in (0, nz - 1):
            w[k, i] = h[k, i]
            heap.append((h[k, i], k, i))
    heapq.heapify(heap)
    while heap:
        y, k, i = heapq.heappop(heap)
        if y > w[k, i]:
            continue
        for dk, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = k + dk, (i + di) % nx
            if 0 <= a < nz:
                t = max(y, h[a, b])
                if t < w[a, b]:
                    w[a, b] = t
                    heapq.heappush(heap, (t, a, b))
    return w


def area(q):
    x, z = q[:, 0], q[:, 1]
    return 0.5 * np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z)


def clip(q, axis, at, keep):
    """一圈点裁掉一边：keep=1 留大的，-1 留小的"""
    out = []
    for a, b in zip(q, np.roll(q, -1, 0)):
        da, db = keep * (a[axis] - at), keep * (b[axis] - at)
        if da >= 0:
            out.append(a)
        if da * db < 0:
            out.append(a + (b - a) * (da / (da - db)))
    return np.array(out)


def cut(q):
    """一圈点铺成三角：先整个铺满，再把落在圈外头的扔掉"""
    f = Delaunay(q).simplices
    return f[measure.points_in_poly(q[f].mean(1), q)]


one = ni.gaussian_filter(tops(), 0.6, mode=('nearest', 'wrap'))
h = np.concatenate([one] * 3, 1)
w = np.concatenate([flood(one)] * 3, 1)
lab, k = ni.label(w - h > LOW + 0.002)
out, wet = [], 0.0
for c, box in enumerate(ni.find_objects(lab), 1):
    pool = lab[box] == c
    if pool.sum() * STEP * STEP < LEAST or box[1].stop * STEP - 6.0 <= -2.0 or box[1].start * STEP - 6.0 >= 2.0:
        continue
    y = float(np.median(w[box][pool])) - LOW
    if y < LAKE:
        continue
    a, b = max(box[0].start - 4, 0), max(box[1].start - 4, 0)
    win = (slice(a, box[0].stop + 4), slice(b, box[1].stop + 4))
    deep = np.where(ni.binary_dilation(lab[win] == c, iterations=2), y - h[win], -0.05)
    line = max(measure.find_contours(np.pad(deep, 1, constant_values=-0.05), -0.004), key=lambda q: abs(area(q))) - 1
    q = measure.approximate_polygon(line, 0.35)[:-1, ::-1]
    q = np.stack([(q[:, 0] + b + 0.5) * STEP - 6.0, (q[:, 1] + a) * STEP + Z0], 1)
    for axis, at, keep in ((0, -2.0, 1), (0, 2.0, -1)):          # 骑在接头上的那只，左右各出半只
        q = clip(q, axis, at, keep) if len(q) else q
    if len(q) < 3 or abs(area(q)) < 0.002:
        continue
    f = cut(q)
    v = np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1).astype(np.float32)
    up = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 1] < 0
    f = np.where(up[:, None], f[:, ::-1], f).astype(np.int32)
    lost = abs(area(q)) - 0.5 * np.abs(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 1]).sum()
    if abs(lost) > 0.02 * abs(area(q)) + 0.002:
        print('这一片没铺满，差 %.3f 平方米' % lost)
    wet += abs(area(q))
    out.append(('%s_water_%02d' % (NAME, len(out)), dict(v=v, f=f, n=np.tile(np.float32([0, 1, 0]), (len(v), 1)), uv=v[:, [0, 2]].copy(), t=np.tile(np.float32([1, 0, 0, 1]), (len(v), 1)))))
p = os.path.join(DIR, 'models', NAME + '_water.glb')
write_glb(p, 'water', out)
print(p, '　%d 片水面，一共 %.2f 平方米，%d 个三角' % (len(out), wet, sum(len(m['f']) for _, m in out)))
for name, m in out:
    print('  %s　水位 %+.3f　%.2f 平方米' % (name[-2:], m['v'][0, 1], abs(area(m['v'][:, [0, 2]]))))
