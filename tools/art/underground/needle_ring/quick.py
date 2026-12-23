"""不进 Blender 的快看：直接按镜头光栅化，灰模打一盏灯，几秒一张。背对镜头的面不画，和游戏里一样。
用法：quick.py 出图.png [镜=图|x,y,z,看x,看y,看z,焦距像素|走=米数] [宽=1344] [件=名字开头,...] [叠]      叠：和用户的图上下并排"""
import glob, sys, numpy as np
import plan as p, kit as k, sdfkit as sk


def cam(q):
    """(镜头位置, 三行：右下前, 焦距)"""
    if q == '图': return p.CAM, p.ROT.T, p.F
    if q.startswith('走'): import follow; e, d = follow.shot(float(q[1:])); f = p.F
    else: a = [float(x) for x in q.split(',')]; e = np.array(a[:3]); d = k.unit(np.array(a[3:6]) - e); f = a[6] if len(a) > 6 else p.F
    r = k.unit(np.cross(d, [0, 0, 1])); return e, np.stack([r, np.cross(d, r), d]), f


def parts(only=None):
    P = {n: v for f in ('崖', '岸', '路', '针') for g in glob.glob(f'{p.WORK}/{f}.npz') for n, v in k.load(g).items()}; return {n: v for n, v in P.items() if not only or n.startswith(tuple(only))}


def draw(P, q='图', w=1344, light=(-.35, -.45, .82), fog=90.0):
    h = round(w * p.H / p.W); e, R, f = cam(q); s = w / p.W; Z = np.full((h, w), 1e30, np.float32); img = np.zeros((h, w)); L = k.unit(np.array(light, float))
    for n, (V, F, C, N) in P.items():
        V = V.astype(np.float64); c = (V - e) @ R.T; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); keep = ((fn * (V[F[:, 0]] - e)).sum(1) < 0) & (c[F][..., 2] > .3).all(1); F, fn = F[keep], k.unit(fn[keep])
        if not len(F): continue
        S = np.stack([(p.W / 2 + f * c[:, 0] / np.maximum(c[:, 2], .01)) * s, (p.H / 2 + f * c[:, 1] / np.maximum(c[:, 2], .01)) * s, -1000 / np.maximum(c[:, 2], .01)], 1)
        Zi, T, B = np.empty((h, w), np.float32), np.empty((h, w), np.int32), np.empty((h, w, 2), np.float32); sk.raster(S, np.c_[F, F[:, 2]].astype(np.int32), Zi, T, B); m = (T >= 0) & (Zi < Z); Z[m] = Zi[m]; t = T[m] // 2; d = 1000 / -Zi[m]; a = (np.clip(fn[t] @ L, 0, 1) * .8 + .12 + .08 * fn[t, 2]) * C[F[t, 0]]; g = np.exp(-np.maximum(d - 30, 0) / fog); img[m] = a * g + .42 * (1 - g)
    return img


if __name__ == '__main__':
    from PIL import Image
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); w = int(o.get('宽', 1344)); g = draw(parts(o['件'].split(',') if '件' in o else None), o.get('镜', '图'), w); g = (np.clip(g, 0, 1) ** .8 * 235).astype(np.uint8)
    if '叠' in sys.argv: r = np.asarray(Image.open(p.REF).convert('L').resize((w, g.shape[0]))).astype(float); g = np.vstack([(255 * (r / 255) ** .55).astype(np.uint8), g])
    Image.fromarray(g).save(sys.argv[1])
