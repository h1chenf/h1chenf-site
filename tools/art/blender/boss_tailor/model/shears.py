"""半片剪刃：照用户那张单物图描轮廓；柄按图里的明暗把花纹真的刻出来（亮处鼓、暗处凹），刃用一圈圈截面放样，刃线和血槽是干净的折面。

输入 half_blade_prop.png（= tailor_silver_04_half_blade_prop.png）；输出 shear_low.npz（约 1.7 万面）和 half_shear_tex.png。
局部坐标：原点 = 铆钉，+Y 刀尖，+X 刃口那边，Z 厚。"""

import fast_simplification as fs, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.interpolate import UnivariateSpline
from skimage import measure
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import DATA

SRC = DATA / "half_blade_prop.png"
L_M = 1.55  # 全长（米）
rgb = np.asarray(Image.open(SRC).convert("RGB"))
im = rgb.astype(np.int16)
bg = np.median(im[:60].reshape(-1, 3), axis=0)
m = np.abs(im - bg).max(axis=2) > 26
m = ndi.binary_closing(m, iterations=1)
lab, n = ndi.label(m)
sz = ndi.sum(m, lab, range(1, n + 1))
m = lab == (np.argmax(sz) + 1)
lab, n = ndi.label(~m)
sz = ndi.sum(~m, lab, range(1, n + 1))
for i in range(1, n + 1):
    if sz[i - 1] < 2500:
        m |= lab == i  # 金属高光造成的假洞填上，只留指环那个真洞
y0, y1 = 17, 984
cx = 512.0
S = 2  # 亚像素
x0c, x1c = 445, 580
sub = m[y0 - 6 : y1 + 7, x0c:x1c].astype(np.float32)
sub = ndi.zoom(ndi.gaussian_filter(sub, 0.7), S, order=1) > 0.5
dist = (ndi.distance_transform_edt(sub) - ndi.distance_transform_edt(~sub)) / S
H, W = dist.shape
yy, xx = np.mgrid[0:H, 0:W]
py = yy / S + y0 - 6
px = xx / S + x0c
s = L_M / (y1 - y0)
lum = ndi.gaussian_filter(rgb.astype(np.float32).mean(2), 0.8)
base = ndi.gaussian_filter(np.where(m, lum, 0), 9) / np.maximum(ndi.gaussian_filter(m.astype(np.float32), 9), 0.05)
rel = np.clip((lum - base) / 55.0, -1.2, 1.4)
rl = ndi.zoom(rel[y0 - 6 : y1 + 7, x0c:x1c], S, order=1)
rl = rl[:H, :W]
rl = np.pad(rl, ((0, H - rl.shape[0]), (0, W - rl.shape[1])), mode="edge")
body = 6.2 * np.sqrt(np.clip(1 - (1 - np.clip(dist / 6.0, 0, 1)) ** 2, 0, 1))
h = np.where(dist < 0, dist * 1.2, body + rl * 3.0 * np.clip(dist / 2.0, 0, 1))
r = np.hypot(px - 504, py - 331)
h = np.where(r < 15, np.maximum(h, 6 + 9 * np.sqrt(np.clip(1 - (r / 15) ** 2, 0, 1))), h)
h = ndi.gaussian_filter(h, 0.7)
Hc = int((440 - (y0 - 6)) * S)
hh = h[:Hc].copy()
zs = np.arange(-18, 19, 0.75)
vol = hh[None] - np.abs(zs)[:, None, None]
vol = np.pad(vol, ((1, 1), (1, 1), (1, 1)), constant_values=-3.0)
V, F, N_, _ = measure.marching_cubes(vol, 0.0, spacing=(0.75, 1 / S, 1 / S))
V -= [0.75, 1 / S, 1 / S]
z = V[:, 0] + zs[0]
y = V[:, 1] + y0 - 6
x = V[:, 2] + x0c
P = np.stack([(x - 504) * s, (y - 331) * s, z * s], 1).astype(np.float32)
F = F.astype(np.int32)
print("handle raw", len(F))
for tgt in (200000, 90000, 45000, 24000, 15000):
    if len(F) > tgt:
        P, F = fs.simplify(P, F, target_count=tgt, agg=6)
        P = P.astype(np.float32)
        F = F.astype(np.int32)
        print(tgt, len(F))
c = P[F]
if np.einsum("ij,ij->i", c[:, 0], np.cross(c[:, 1], c[:, 2])).sum() < 0:
    F = F[:, ::-1]
uv = np.stack([(P[:, 0] / s + 504) / 1024.0, (P[:, 1] / s + 331) / 1024.0], 1)
# 刃
rows = np.arange(425, y1 + 1)
lx = []
rx_ = []
for yy_ in rows:
    q = np.where(m[yy_])[0]
    lx.append(q.min() if len(q) else np.nan)
    rx_.append(q.max() + 1 if len(q) else np.nan)
lx = np.array(lx, float)
rx_ = np.array(rx_, float)
ok = np.isfinite(lx) & (rows > 436)
sl = UnivariateSpline(rows[ok], lx[ok], k=3, s=ok.sum() * 0.5)
sr = UnivariateSpline(rows[ok], rx_[ok], k=3, s=ok.sum() * 0.5)
ys = np.concatenate([np.linspace(426, 900, 50), np.linspace(908, 983, 16)])
BV = []
BU = []
prof = np.array([0, 0.10, 0.36, 0.44, 0.50, 0.56, 0.64, 0.90, 1.0])  # 横向：刃口、开锋、坡面、槽边、槽底……
for yv in ys:
    a, b = float(sl(max(yv, 437))), float(sr(max(yv, 437)))
    w = b - a
    if yv > 975:
        t = (983.5 - yv) / 8.5
        cxx = (a + b) / 2
        a, b = cxx + (a - cxx) * t, cxx + (b - cxx) * t
        w = b - a
    g = np.clip((860 - yv) / 120, 0, 1)
    hm = np.clip(w * 0.13, 0, 5.2)
    hz = np.array([0, 0.42, 1.0, 1.02, 1.02 - 0.55 * g, 1.02, 1.0, 0.42, 0]) * hm
    xs = a + w * prof
    ring = [(q, yv, hv) for q, hv in zip(xs, hz)] + [(q, yv, -hv) for q, hv in zip(xs[-2:0:-1], hz[-2:0:-1])]
    BV.append(ring)
BV = np.array(BV)
nr, nc = BV.shape[:2]
PB = np.stack([(BV[..., 0] - 504) * s, (BV[..., 1] - 331) * s, BV[..., 2] * s], -1).reshape(-1, 3)
f = []
for i in range(nr - 1):
    for j in range(nc):
        k = (j + 1) % nc
        f += [(i * nc + j, (i + 1) * nc + j, (i + 1) * nc + k), (i * nc + j, (i + 1) * nc + k, i * nc + k)]
f = np.array(f)
c = PB[f]
if np.einsum("ij,ij->i", c[:, 0] - PB.mean(0), np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])).sum() < 0:
    f = f[:, ::-1]
ub = np.stack([BV[..., 0] / 1024.0, BV[..., 1] / 1024.0], -1).reshape(-1, 2)
Vv = np.concatenate([P, PB])
Ff = np.concatenate([F, f + len(P)])
UVv = np.concatenate([uv, ub])
np.savez(DATA / "shear_low.npz", V=Vv, F=Ff, FUV=UVv[Ff].astype(np.float32), nh=len(F))
print("final", len(Vv), len(Ff), "y", Vv[:, 1].min(), Vv[:, 1].max(), "blade w", (float(sr(500) - sl(500))) * s)
# 贴图：把轮廓外的底色往外推成金属色，免得边上露出灰白
a = rgb.copy()
inside = ndi.binary_erosion(m, iterations=2)
idx = ndi.distance_transform_edt(~inside, return_distances=False, return_indices=True)
a = a[idx[0], idx[1]]
Image.fromarray(a).save(DATA / "half_shear_tex.png")
