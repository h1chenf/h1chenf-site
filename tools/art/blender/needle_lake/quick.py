"""不进 Blender 的快看：直接按镜头光栅化，灰模打一盏灯，也能把轮廓叠到用户的图上。
用法：quick.py 出图.png 文件.npz[:件名] ... [镜=正|x,y,z,看x,看y,看z,焦距像素] [叠=1] [宽=1344]"""
import sys, numpy as np
import plan as p, kit as k, sdfkit as sk


def project(V, cam, w):
    s = w / 1344
    if cam == '正': E, R, f, cy = np.array([0, -p.D, p.HC]), np.eye(3)[[0, 2, 1]], p.F, p.HY
    else: a = [float(x) for x in cam.split(',')]; E = np.array(a[:3]); d = k.unit(np.array(a[3:6]) - E); r = k.unit(np.cross(d, [0, 0, 1])); R = np.stack([r, np.cross(r, d), d]); f, cy = (a[6] if len(a) > 6 else 800), 384
    q = (V - E) @ R.T; d = np.maximum(q[:, 2], .05); return np.stack([(672 + q[:, 0] / d * f) * s, (cy - q[:, 1] / d * f) * s, -1000 / d], 1), q[:, 2], E
def draw(items, cam='正', w=1344, light=(-.3, -.75, .45)):
    """一次画完，返回 (明暗图, 哪件)。"""
    h = round(w * 768 / 1344); Z = np.full((h, w), 1e30, np.float32); img = np.zeros((h, w)); who = np.full((h, w), -1); L = k.unit(np.array(light, float))
    for i, (V, F, N) in enumerate(items):
        S, d, E = project(V, cam, w); F = F[(d[F] > .1).all(1)]; Zi, T, B = np.empty((h, w), np.float32), np.empty((h, w), np.int32), np.empty((h, w, 2), np.float32); sk.raster(S, np.c_[F, F[:, 2]].astype(np.int32), Zi, T, B); m = (T >= 0) & (Zi < Z); Z[m] = Zi[m]
        f, b = F[T[m] // 2], B[m]; Nv = N if N is not None else k.normals(V, F); n = k.unit(Nv[f[:, 0]] * (1 - b[:, :1] - b[:, 1:]) + Nv[f[:, 1]] * b[:, :1] + Nv[f[:, 2]] * b[:, 1:]); img[m] = np.clip(n @ L, 0, 1) * .75 + .15 + .10 * n[:, 2]; who[m] = i
    return img, who
if __name__ == '__main__':
    from PIL import Image
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); it = []
    for a in sys.argv[2:]:
        if '=' in a: continue
        f, _, n = a.partition(':'); P = k.load(f if '/' in f else f'{p.WORK}/{f}'); it += [(P[q][0].astype(float), P[q][1], P[q][3]) for q in ([n] if n else P)]
    w = int(o.get('宽', 1344)); img, who = draw(it, o.get('镜', '正'), w); g = (np.clip(img, 0, 1) ** .8 * 235).astype(np.uint8); out = np.stack([g] * 3, -1)
    if '叠' in o: r = np.asarray(Image.open(p.REF).convert('RGB').resize((w, out.shape[0]))).astype(float); m = who >= 0; e = m ^ (np.roll(m, 1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 0) & np.roll(m, -1, 1) & m); r = r * 1.25 + 12; r[e] = [255, 60, 40]; out = np.vstack([np.clip(r, 0, 255).astype(np.uint8), out])
    Image.fromarray(out).save(sys.argv[1])
