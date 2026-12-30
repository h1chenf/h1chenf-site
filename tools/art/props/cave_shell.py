#!/usr/bin/env python3
"""跟 shell.py 一样给大件封后头，多管两样：
一、壳子换成黑的。shell.py 的壳子拿头一个点的颜色，多半是灰的：洞里、檐底下大形凹进去的地方，粗壳会从网格后头探出来一角，黑里飘着几片灰三角。这儿取贴图里最黑的那一点（洞底，或者最深的缝）。
二、朝上的台子也封。shell.py 不封朝上的面，怕从崖顶上露出来；可藏在石头后头的台子镜头看不见、网格里也没有，太阳从后头斜着照下来，正好从那儿漏进缝里，黑里冒出一个白点。这儿站在镜头那边一片一片问过，看不见的才补上。
cave_shell.py zc_mouth_split [--faces 500] [--step 0.10]：还漏就把 step 调小、faces 调多"""
import os, runpy, sys
import bpy                                                   # noqa: F401　先载它，mathutils 才找得着
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageFilter
import lib
HERE = os.path.dirname(os.path.abspath(__file__))
write = lib.write_glb
FINER = {'zc_mouth_brow': ['--faces', '900', '--step', '0.07']}          # 檐薄，十厘米一格的粗壳盖不全，太阳从檐底下漏到洞里的地上
if len(sys.argv) == 2:
    sys.argv += FINER.get(sys.argv[1], [])
EYES = [Vector((x, y, 30.0)) for x in (-9.0, 0.0, 9.0) for y in (3.7, 5.0)]          # 平时、看景两种镜头，左中右各站一次


def told(what, else_):
    return float(sys.argv[sys.argv.index(what) + 1]) if what in sys.argv else else_


def ledges(name, pieces):
    """藏在后头的朝上的面：跟 shell.py 同一张粗网格，挑它没要的、镜头又看不见的。顺手把粗壳探到前头来的角推回去"""
    from make import read_sets
    s = lib.Shape(read_sets()[name]['pieces'][0]['src'], False)
    v, f = s.mesh(2 * int(told('--faces', 500)), told('--step', 0.10), least=0.02)
    lo, hi = pieces[0][1]['v'].min(0) - 0.02, pieces[0][1]['v'].max(0) + 0.02
    v = np.clip(v - lib.smooth_normals(v, f) * 0.05, lo, hi).astype(np.float32)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rest = np.flatnonzero((n @ np.array([0.0, 0.34, 0.94]) >= 0.25) & (n[:, 1] > 0.3) & (n[:, 2] < 0.6))
    skin = pieces[0][1]
    tree = BVHTree.FromPolygons([Vector(p) for p in skin['v'].astype(float)], [tuple(map(int, t)) for t in skin['f']], epsilon=0.0)

    CORNERS = np.array([[1, 1, 1], [28, 1, 1], [1, 28, 1], [1, 1, 28]]) / np.array([[3], [30], [30], [30]])
    DENSE = np.array([[i, j, 5 - i - j] for i in range(6) for j in range(6 - i)]) / 5 * 0.94 + 0.02          # 大三角只有当中一小块戳出来的，只看三个角会漏掉

    def hidden(v, t, face=None, deep=0.0):                    # face：这片朝哪，背着镜头的本来就看不见；deep：至少藏在石头皮后头多深
        for p in (CORNERS if face is None else DENSE) @ v[t]:
            p = Vector(p.astype(float))
            for e in EYES:
                to = (e - p).normalized()
                if face is None or face.dot(to) > 0:
                    hit = tree.ray_cast(p, to, 60.0)
                    if hit[0] is None or hit[3] < deep:
                        return False
        return True
    q = pieces[-1][1]; w, g = q['v'], q['f']

    def poking(which, deep=0.0):                              # 粗壳从檐底下、沿口探到镜头这边来的角
        m = np.cross(w[g[which, 1]] - w[g[which, 0]], w[g[which, 2]] - w[g[which, 0]])
        return which[[not hidden(w, g[i], Vector(k.astype(float)), deep) for i, k in zip(which, m)]]
    def slip(ids, back, under):                               # 往后推；推不掉的多半在轮廓边上，塞到最近那块皮底下去
        w[ids, 2] = np.maximum(w[ids, 2] - back, lo[2])
        for i in ids if under else []:
            at, m, _, _ = tree.find_nearest(Vector(w[i].astype(float)))
            w[i] = np.clip(np.array(at - m * under), lo, hi)
    every = np.arange(len(g)); first = poking(every); out = poking(every, 0.025)          # 贴着皮的也算：特写镜头站得近，斜着一看就露出来
    for back, under in ((0.035, 0), (0.05, 0), (0.07, 0), (0.07, 0), (0, 0.05), (0, 0.08), (0, 0.12), (0, 0.16)):          # 光拿掉的话那儿又漏光
        if not len(out):
            break
        ids = np.unique(g[out]); slip(ids, back, under)
        out = poking(np.flatnonzero(np.isin(g, ids).any(1)), 0.0 if under else 0.025)
    out = poking(every); q['f'] = np.delete(g, out, 0)
    print('    探出来的 %d 个三角藏回去了，藏不住的 %d 个去掉' % (max(len(first) - len(out), 0), len(out)))
    keep = f[[i for i in rest if hidden(v, f[i])]]
    ahead = Vector((0.0, 0.0, 1.0))                           # 贴着皮的台子一样往皮底下塞；一片一片各塞各的，不牵连旁边
    keep = keep.reshape(-1, 3); v = v[keep.ravel()]; n = n[np.repeat(np.arange(len(keep)), 3)] if len(keep) else n; keep = np.arange(len(v), dtype=np.int32).reshape(-1, 3)
    for under in (0.04, 0.07, 0.11, 0.15):
        for t in keep:
            if hidden(v, t, ahead, 0.02):
                continue
            for i in t:
                at, m, _, _ = tree.find_nearest(Vector(v[i].astype(float)))
                if (Vector(v[i].astype(float)) - at).dot(m) > -under:
                    v[i] = np.clip(np.array(at - m * under), lo, hi)
    seen = np.array([not hidden(v, t, ahead) for t in keep], bool); print('    台子藏不住的 %d 个，去掉' % seen.sum())
    return v, n, keep[~seen] if len(keep) else keep


def dark(path, name, pieces):
    q = pieces[-1][1]
    v, _, f = ledges(name, pieces)
    if len(f):
        ids = np.unique(f); k = len(q['v']); at = np.zeros(len(v), np.int32); at[ids] = np.arange(len(ids)) + k
        for i, x in dict(v=v[ids], n=np.tile(np.float32([0, 1, 0]), (len(ids), 1)), t=np.tile(np.float32([1, 0, 0, 1]), (len(ids), 1)), uv=np.zeros((len(ids), 2), np.float32)).items():
            q[i] = np.concatenate([q[i], x])
        q['f'] = np.concatenate([q['f'], at[f].astype(np.int32)])
    print('    后头朝上的台子补了 %d 个三角' % len(f))
    uv = pieces[0][1]['uv']
    im = Image.open(os.path.join(os.path.dirname(path), '..', 'tex', name + '_alb.jpg')).convert('L').filter(ImageFilter.BoxBlur(4))
    a = np.asarray(im)
    h, w = a.shape
    k = a[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
    q['uv'][:] = uv[k.argmin()]
    print('    壳子取最黑的一点：%d / 255' % k.min())
    write(path, name, pieces)


lib.write_glb = dark
runpy.run_path(os.path.join(HERE, 'shell.py'), run_name='__main__')
