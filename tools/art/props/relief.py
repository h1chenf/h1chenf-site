#!/usr/bin/env python3
"""把一件扫描的真崖（Poly Haven，CC0）从正前头拍平，记下每个像素多高、多深浅、多糙，给自己做的崖当两三米以下的起伏用（crag.hpp 读）。
大形、轮廓、断口是自己设计的；层理怎么断、棱上怎么崩、缝往哪儿裂，照真崖来。镜头只从正前头看，拍平了不丢什么。
relief.py 名字 [--res 8k] [--mm 5] [--from front|top] [--yaw 度] [--win x0,x1,y0,y1] [--keep 3.2] [--step 0.17] [--steep 2.6] [--as 另存的名字]
.relief：四个字 RELF，两个整数（宽、高几个像素），八个小数（一个像素几米、最低、最高、平均多亮、平均多糙、三个空着），再是高低 16 位、亮 8 位（开方存）、糙 8 位、离没拍到的地方多远 8 位（一格 5 厘米）。一行一行从上往下。"""
import argparse, ctypes as C, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'stage')]
import numpy as np
from PIL import Image
from scipy import fft, ndimage
import scan_model
Image.MAX_IMAGE_PIXELS = None
OUT = os.environ.get('TAPER_SCANS', os.path.expanduser('~/.cache/taper-tools/scans'))


def flat(P, F, w, h):
    from lib import tool
    L = tool('relief'); z, i, b = np.empty((h, w), np.float32), np.empty((h, w), np.int32), np.zeros((h, w, 2), np.float32)
    p = lambda a: a.ctypes.data_as(C.c_void_p); P, F = np.ascontiguousarray(P, np.float32), np.ascontiguousarray(F, np.int32)
    L.flatten(len(P), p(P), len(F), p(F), w, h, p(z), p(i), p(b)); return z, i, b


def cone(H, k):
    from lib import tool
    H = np.ascontiguousarray(H, np.float32).copy(); tool('relief').cone(H.shape[1], H.shape[0], H.ctypes.data_as(C.c_void_p), C.c_float(k)); return H


def main():
    a = argparse.ArgumentParser(); a.add_argument('name'); a.add_argument('--res', default='8k'); a.add_argument('--mm', type=float, default=5); a.add_argument('--from', dest='side', default='front'); a.add_argument('--yaw', type=float, default=0); a.add_argument('--pitch', type=float, default=0)
    a.add_argument('--win'); a.add_argument('--as', dest='name2'); a.add_argument('--keep', type=float, default=3.2); a.add_argument('--step', type=float, default=0.17); a.add_argument('--steep', type=float, default=2.6); a.add_argument('--look', help='顺手存几张小图看看'); a = a.parse_args(); t0 = time.time(); say = lambda *x: print('%6.1f 秒' % (time.time() - t0), *x, flush=True)
    raw, tex = scan_model.fetch(a.name, a.res); P, N, T, U, F = scan_model.read(raw, a.name); say('读进来了，%d 个三角' % len(F))
    if a.side == 'top':                                       # 从正上头看：x 还是往右，画面往上是 -z
        R = np.float64([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    else:
        R = np.eye(3)
    y, q = np.radians(a.yaw), np.radians(a.pitch)
    R = R @ np.float64([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]]); R = np.float64([[1, 0, 0], [0, np.cos(q), -np.sin(q)], [0, np.sin(q), np.cos(q)]]) @ R
    P, N, T = P @ R.T, N @ R.T, np.concatenate([T[:, :3] @ R.T, T[:, 3:]], 1)
    lo, hi = P.min(0), P.max(0); win = [float(v) for v in a.win.split(',')] if a.win else [0, hi[0] - lo[0], 0, hi[1] - lo[1]]
    g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); face = g[:, 2] > 0.05 * np.linalg.norm(g, axis=1); m = g[face].sum(0); say('全件宽 %.2f 高 %.2f 厚 %.2f 米；朝镜头的面平均朝 %s（左右偏 %.1f 度）' % (*(hi - lo), np.round(m / np.linalg.norm(m), 2), np.degrees(np.arctan2(m[0], m[2]))))
    s = a.mm / 1000; w, h = int((win[1] - win[0]) / s), int((win[3] - win[2]) / s)
    px = np.stack([(P[:, 0] - lo[0] - win[0]) / s, h - (P[:, 1] - lo[1] - win[2]) / s, P[:, 2]], 1)
    z, tri, b = flat(px, F[face], w, h); F = F[face]; ok = tri >= 0; say('拍平了，%d×%d，拍到 %.0f%%' % (w, h, 100 * ok.mean()))
    f = F[tri.clip(0)]; k = np.stack([1 - b.sum(2), b[..., 0], b[..., 1]], 2).astype(np.float32)
    mixed = lambda A: (A[f].astype(np.float32) * k[..., None]).sum(2)
    uv = mixed(U); n0, t0_ = mixed(N), mixed(T[:, :3]); sign = T[f[..., 0], 3].astype(np.float32)[..., None]

    def sample(path, band=None):
        A = np.asarray(Image.open(path).convert('RGB')); H, W = A.shape[:2]; out = []
        x, y = (uv[..., 0] % 1) * W - 0.5, (uv[..., 1] % 1) * H - 0.5
        for c in (band if band is not None else range(3)):
            out.append(ndimage.map_coordinates(A[..., c], [y, x], output=np.float32, order=1, mode='grid-wrap'))
        return np.stack(out, 2)
    nm = sample(tex['nor']) / 127.5 - 1; bt = np.cross(n0, t0_) * sign
    nn = t0_ * nm[..., :1] + bt * nm[..., 1:2] + n0 * nm[..., 2:3]; nn /= np.linalg.norm(nn, axis=2, keepdims=True).clip(1e-6); say('贴图取好了')
    # 高低：大的跟网格走，细的从法线图积出来。网格自己在两像素之间跳一大截的地方（檐口、断口）信网格，别的地方信法线图
    zf = np.where(ok, z, np.nan); j = ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True) if (~ok).any() else None
    zf = z if j is None else z[j[0], j[1]]
    gx, gy = np.diff(zf, axis=1, append=zf[:, -1:]), np.diff(zf, axis=0, append=zf[-1:])
    sx, sy = np.clip(-nn[..., 0] / nn[..., 2].clip(0.12), -4, 4) * s, np.clip(nn[..., 1] / nn[..., 2].clip(0.12), -4, 4) * s
    trust = (np.maximum(np.abs(gx), np.abs(gy)) < 3.0 * s) & (nn[..., 2] > 0.12) & ok; soft = ndimage.uniform_filter(trust.astype(np.float32), 3)
    sx, sy = gx + (sx - gx) * soft, gy + (sy - gy) * soft
    def solve(gx, gy, lam, pull=None):                          # 找一张高低图：坡度尽量是 gx、gy，又被轻轻拉向 pull（没有就拉向 0，等于把大起伏去掉）
        r = lam * pull if pull is not None else np.zeros((h, w), np.float32)
        r[:, :-1] -= gx[:, :-1]; r[:, 1:] += gx[:, :-1]; r[:-1] -= gy[:-1]; r[1:] += gy[:-1]
        e = fft.dctn(r.astype(np.float32), type=2, workers=4); e /= lam + (2 - 2 * np.cos(np.pi * np.arange(h) / h))[:, None].astype(np.float32) + (2 - 2 * np.cos(np.pi * np.arange(w) / w))[None].astype(np.float32); e[0, 0] = 0 if pull is None else e[0, 0]
        return fft.idctn(e, type=2, workers=4).astype(np.float32)
    H = solve(sx, sy, (s / 0.05) ** 2, zf); say('高低积好了，跟网格差 %.1f 毫米' % (1000 * np.std((H - zf)[ok])))      # 五厘米以上听网格的
    # 檐口底下一退一两米：照搬会把自己的大形盖掉。一步跳得越大收得越狠（两米收成半米），再把比 keep 米大的起伏去掉
    gx, gy = np.diff(H, axis=1, append=H[:, -1:]), np.diff(H, axis=0, append=H[-1:]); near = ndimage.minimum_filter(ok, 3)
    for g in (gx, gy):
        j_ = np.abs(g); g[:] = np.where(j_ > 2.5 * s, np.sign(g) * (2.5 * s + a.step * np.log1p((j_ - 2.5 * s).clip(0) / a.step)), g) * near
    H = cone(solve(gx, gy, (s * 2 * np.pi / a.keep) ** 2), a.steep * s); say('比 %.1f 米大的起伏去掉了，剩下的高低 %s 米' % (a.keep, np.round(np.percentile(H[ok], [0.5, 5, 25, 50, 75, 95, 99.5]), 3)))
    L = sample(tex['alb']) / 255; L = np.where(L <= 0.04045, L / 12.92, ((L + 0.055) / 1.055) ** 2.4) @ np.float32([0.2126, 0.7152, 0.0722]); A = sample(tex['arm'], (1,))[..., 0] / 255
    if j is not None:
        L, A = L[j[0], j[1]], A[j[0], j[1]]
    d = np.clip(ndimage.distance_transform_edt(np.pad(ok, 1))[1:-1, 1:-1] * s / 0.05, 0, 255).astype(np.uint8)
    H = H - np.median(H[ok]); a0, a1 = float(H.min()), float(H.max()); os.makedirs(OUT, exist_ok=True); out = os.path.join(OUT, (a.name2 or a.name) + '.relief')
    with open(out + '.part', 'wb') as o:
        o.write(b'RELF' + struct.pack('<2i8f', w, h, s, a0, a1, float(L[ok].mean()), float(A[ok].mean()), 0, 0, 0))
        o.write(((H - a0) / (a1 - a0) * 65535 + 0.5).astype(np.uint16).tobytes()); o.write((np.sqrt(np.clip(L, 0, 1)) * 255 + 0.5).astype(np.uint8).tobytes()); o.write((np.clip(A, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()); o.write(d.tobytes())
    os.replace(out + '.part', out); say('存好了 %s　高低差 %.2f 米，平均亮 %.2f、糙 %.2f' % (out, a1 - a0, L[ok].mean(), A[ok].mean()))
    if a.look:                                                # 斜着照一照；原来的深浅；高低
        k = max(1, w // 1900); q = H[::k, ::k]; low = 0; gy_, gx_ = np.gradient(q, s * k); l = np.float32([0.62, 0.55, 0.55]); l /= np.linalg.norm(l)
        sh = ((-gx_ * l[0] + gy_ * l[1] + l[2]) / np.sqrt(gx_ ** 2 + gy_ ** 2 + 1)).clip(0, 1); im = np.concatenate([np.sqrt(sh * 0.8), np.sqrt((L[::k, ::k] / L[ok].mean() * 0.25).clip(0, 1)), ((q - low) / 0.6 + 0.5).clip(0, 1)], 0); Image.fromarray((im * 255).astype(np.uint8)).save(a.look, quality=90)


if __name__ == '__main__':
    main()
