"""快速看样：把几块壳的网格从正、侧、背（和斜的）几个方向画出来，跟三视图并排。"""
import numpy as np, cv2, raster, ref
def cam(yaw, pitch=0.):
    a, p = np.radians(yaw), np.radians(pitch); r = np.array([np.cos(a), np.sin(a), 0.]); d = np.array([-np.sin(a)*np.cos(p), np.cos(a)*np.cos(p), -np.sin(p)]); return r, np.cross(r, d), d
def shot(parts, yaw=0, pitch=0, box=(-175, 10, 175, 735), k=2., ss=2, light=(.55, .62, -.65), bg=(222, 221, 219), col=None, ao=True):
    """parts=[(V,N,F,颜色)]；box：画面范围 (右向最小, 高度最小, 右向最大, 高度最大)。颜色可为 (3,) 或每顶点 (n,3)，0..1 线性。"""
    r, u, d = cam(yaw, pitch); K = k*ss; W, H = int((box[2]-box[0])*K), int((box[3]-box[1])*K); Z = raster.ZBuf(H, W); im = np.zeros((H, W, 3), np.float32); im[:] = (np.array(bg)/255.)**2.2; Nn = np.zeros((H, W, 3), np.float32); C = np.zeros((H, W, 3), np.float32); hit = np.zeros((H, W), bool); c0 = np.array([0, 0, 0.])
    for V, N, F, c in parts: P = V-c0; Z.add(np.stack([(P@r-box[0])*K-.5, (box[3]-P@u)*K-.5, P@d], 1), F)
    for i, (V, N, F, c) in enumerate(parts):
        (y, x), t, b = Z.pixels(i)
        if not len(y): continue
        n = (N[t]*b[..., None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); Nn[y, x] = n; c = np.asarray(c, float); C[y, x] = c if c.ndim == 1 else (c[t]*b[..., None]).sum(1); hit[y, x] = True
    l = np.array(light, float); l /= np.linalg.norm(l); L = r*l[0]+u*l[1]+d*l[2]; nz = -(Nn@d); flip = nz < 0; Nn[flip] *= -1; dif = np.clip(Nn@L, 0, 1); up = Nn[..., 2]*.5+.5; a = ssao(Z.Z, K) if ao else 1.; lum = (.95*dif*(.5+.5*a)+(.26+.30*up)*a); im[hit] = (C*lum[..., None])[hit]; im = cv2.resize(im, None, fx=1/ss, fy=1/ss, interpolation=cv2.INTER_AREA); return (np.clip(im, 0, 1)**(1/2.2)*255).astype(np.uint8)
def ssao(Z, K):
    """按深度差估遮挡：周围比自己近的越多越暗。"""
    z = np.where(np.isfinite(Z), Z, np.nanmax(np.where(np.isfinite(Z), Z, np.nan))+200).astype(np.float32); a = np.ones_like(z); 
    for rad, w in ((2.5, .5), (7., .5), (18., .45)): b = cv2.blur(z, (int(rad*K)|1,)*2); a -= w*np.clip((z-b)/(rad*1.1)-.02, 0, 1)
    return np.clip(a, .08, 1)
VB = dict(front=(0, (-174, -2, 176, 728)), side=(90, (-75, -2, 120, 728)), back=(180, (-169, -2, 171, 728)))
def views(parts, k=2., names=('front', 'side', 'back'), **kw): return [shot(parts, VB[n][0], 0, VB[n][1], k, **kw) for n in names]
def refs(k=2., names=('front', 'side', 'back')):
    im = ref.sheet(); o = []
    for n in names: b = VB[n][1]; c = dict(front=ref.FX, side=ref.SX, back=ref.BX)[n]; x0, x1, y0, y1 = int(c+b[0]), int(c+b[2]), int(ref.ZY-b[3]), int(ref.ZY-b[1]); p = np.full((y1-y0, x1-x0, 3), 222, np.uint8); yy = slice(max(y0, 0), min(y1, im.shape[0])); p[yy.start-y0:yy.stop-y0] = im[yy, x0:x1]; o.append(cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC))
    return o
def side_by(a, b): return np.vstack([np.hstack(a), np.hstack(b)])
def save(fn, im): cv2.imwrite(fn, im[:, :, ::-1])
