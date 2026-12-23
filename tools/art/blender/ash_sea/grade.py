"""天、雾、调色：读 view.py 存的 EXR，出成 PNG。这里试好的数再照样写回 Blender 的合成（look.py）。
用法：grade.py 名字 [亮|暗] [出.png] [镜=...跟 view.py 一样]"""
import os, sys, numpy as np
import plan as p
from plan import ss
# 天有多亮（0–10）：照用户的图量的。行 = 仰角的正切，列 = 偏左偏右的正切（正前方是 0，左负右正）
EL = np.array([558, 535, 500, 480, 440, 400, 360, 320, 280, 240, 200, 160, 120, 80, 40, 4]); EL = (562 - EL) / 1152
AZ = np.array([-2.2, -.566, -.323, -.193, .024, .11, .53, .571, 2.5])
SKY = np.array([[9.0, 8.93, 8.82, 8.80, 8.56, 8.45, 8.40, 8.30, 7.2], [9.0, 8.92, 8.82, 8.80, 8.62, 8.52, 8.30, 8.22, 7.1], [9.0, 8.88, 8.74, 8.64, 8.50, 8.45, 8.22, 8.14, 7.0], [8.95, 8.86, 8.66, 8.59, 8.42, 8.38, 8.05, 8.0, 6.8], [8.85, 8.74, 8.48, 8.28, 8.13, 8.06, 7.76, 7.72, 6.5], [8.75, 8.62, 8.32, 8.10, 7.90, 7.78, 7.34, 7.30, 6.2], [8.5, 8.34, 8.02, 7.90, 7.54, 7.36, 6.84, 6.74, 5.9], [8.25, 8.05, 7.80, 7.58, 7.06, 6.98, 6.44, 6.28, 5.6], [8.0, 7.83, 7.54, 7.28, 6.84, 6.72, 6.10, 5.94, 5.4],
    [7.85, 7.64, 7.24, 6.94, 6.56, 6.48, 5.86, 5.66, 5.2], [7.6, 7.32, 6.90, 6.60, 6.24, 6.18, 5.62, 5.46, 5.0], [7.2, 6.92, 6.54, 6.36, 5.98, 5.86, 5.34, 5.24, 4.9], [6.8, 6.50, 6.18, 5.96, 5.66, 5.55, 5.16, 5.04, 4.8], [6.4, 6.10, 5.76, 5.68, 5.36, 5.30, 5.02, 4.94, 4.7], [5.9, 5.66, 5.46, 5.40, 5.12, 5.12, 4.92, 4.84, 4.6], [5.6, 5.42, 5.28, 5.22, 5.08, 5.04, 4.84, 4.74, 4.5]])
TONE = {'亮': dict(sky=(1.0, 0.0), rho=.0030, low=.0125, H=2.6, start=20, expo=1.0, vig=.06), '暗': dict(sky=(.74, .0), rho=.0030, low=.0125, H=2.6, start=20, expo=.84, vig=.16)}
def lin(V): s = np.asarray(V, float) / 10; return np.where(s > .04045, (np.maximum(s, 0) + .055) ** 2.4 / 1.055 ** 2.4, s / 12.92)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
HAZE = np.array([1.004, 1.0, .994])


def exr(f):
    import OpenEXR
    C_ = {n: np.asarray(c.pixels, np.float32) for q in OpenEXR.File(f).parts for n, c in q.channels.items()}; g = lambda s: next(a for n, a in C_.items() if n.endswith(s)); C, P = g('.Combined'), np.stack([g('Position.' + a) for a in 'XYZ'], -1); bad = (np.abs(P).sum(-1) < 1e-6) & (C[..., 3] > 0)          # 边上有的点没记到位置，抄旁边的
    if bad.any(): from scipy.ndimage import distance_transform_edt as edt; i = edt(np.abs(P).sum(-1) < 1e-6, return_distances=False, return_indices=True); P = np.where(bad[..., None], P[tuple(i)], P)
    return C, P, g('.Emission')
def rays(cam, w, h, crop=(0, 0, 1344, 768)):
    x = np.linspace(crop[0], crop[2], w, endpoint=False) + (crop[2] - crop[0]) / w / 2; y = np.linspace(crop[1], crop[3], h, endpoint=False) + (crop[3] - crop[1]) / h / 2; X, Y = np.meshgrid(x, y)
    if cam == '正': return p.EYE, np.stack([(X - 672) / p.F, np.ones_like(X), (p.HY - Y) / p.F], -1)
    a = [float(q) for q in cam.split(',')]; e, t = np.array(a[:3]), np.array(a[3:6]); f = (t - e) / np.linalg.norm(t - e); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); L = (a[6] if len(a) > 6 else 35) / 36 * 1344; return e, f + ((X - 672) / L)[..., None] * r - ((Y - 384) / L)[..., None] * u
def sky(D):
    """某个方向的天有多亮。"""
    from scipy.interpolate import RegularGridInterpolator as R
    d = D / np.linalg.norm(D, axis=-1, keepdims=True); hz = np.hypot(d[..., 0], d[..., 1]); az = np.arctan2(d[..., 0], d[..., 1]); az = np.where(np.abs(az) < 1.2, np.tan(np.clip(az, -1.2, 1.2)), np.sign(az) * 2.5); el = np.clip(d[..., 2] / np.maximum(hz, 1e-6), EL[0], EL[-1]); V = R((EL, AZ), SKY)(np.stack([el, np.clip(az, AZ[0], AZ[-1])], -1)); from skin import noise; q = np.stack([az * 3.0, el * 8.5 + az * .8, 0 * el + 3.3], -1); return V + (.17 * noise(q, 1, 5, 4) + .20 * noise(q * [.35, .8, 1], 1, 6, 3)) * ss(.02, .20, el)          # 一层很淡的云，不抢


def grade(C, P, E, eye, D, t):
    a = np.clip(C[..., 3:4], 0, 1); S = sky(D) * t['sky'][0] + t['sky'][1]; bg = lin(S)[..., None] * HAZE; q = np.where(a > .02, P, eye + D * 1e4)
    r = q - eye; dist = np.linalg.norm(r, axis=-1); z = np.clip(q[..., 2], 0, None); z0 = eye[2]
    dz = z - z0; H = t['H']          # rgb：雾片和烟跟着天走，别的跟着曝光走
    g = np.where(np.abs(dz) < .05, np.exp(-z0 / H), H * (np.exp(-z0 / H) - np.exp(-z / H)) / np.where(np.abs(dz) < .05, 1, dz)); far = np.maximum(dist - t['start'], 0); tau = far * (t['rho'] + t['low'] * g); f = 1 - np.exp(-tau)
    hd = D.copy(); hd[..., 2] = np.maximum(hd[..., 2], .004 * np.hypot(D[..., 0], D[..., 1])); fog = lin(sky(hd) * t['sky'][0] + t['sky'][1])[..., None] * HAZE; soft = np.minimum(E, .9); rgb = ((C[..., :3] - soft) * t['expo'] + soft / .66 * fog * (1 + .8 * ss(9, 15, z) * (dist < 70))[..., None]) / np.maximum(a, 1e-3)
    out = (rgb * (1 - f[..., None]) + fog * f[..., None]) * a + bg * (1 - a); return out, f
def bloom(E, f, k=1.0):
    """火和烧着的边往外晕一点光。E 是自己发的光，只有够亮的才晕；k 是图放大了几倍。"""
    from scipy.ndimage import gaussian_filter as G
    e = np.clip(E - .95, 0, 5) * (1 - f[..., None]); return sum(a * np.stack([G(e[..., i], s * k) for i in range(3)], -1) for s, a in ((2.2, .35), (9, .50), (30, .55)))
def vignette(out, k): h, w = out.shape[:2]; y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x / w - .5) * 1.15, (y / h - .48)) / .72; return out * (1 - k * ss(.45, 1.1, r))[..., None]


if __name__ == '__main__':
    from PIL import Image
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); b = [a for a in sys.argv[2:] if '=' not in a]; t = TONE[next((a for a in b if a in TONE), '亮')]; f = next((a for a in b if a.endswith('.png')), f'{p.WORK}/t/{sys.argv[1]}.png'); C, P, E = exr(f'{p.WORK}/r/{sys.argv[1]}.exr'); h, w = C.shape[:2]; eye, D = rays(o.get('镜', '正'), w, h, [float(x) for x in o['裁'].split(',')] if '裁' in o else (0, 0, 1344, 768)); box = [float(x) for x in o['裁'].split(',')] if '裁' in o else (0, 0, 1344, 768); out, fog = grade(C, P, E, eye, D, t); out = out + bloom(E, fog, w / (box[2] - box[0])); out = vignette(out, t['vig']); Image.fromarray(np.clip(srgb(out) * 255 + np.random.default_rng(0).random(out.shape[:2])[..., None], 0, 255).astype(np.uint8)).save(f)          # 撒一点点噪，天上不出一圈圈的色阶; print(f)
