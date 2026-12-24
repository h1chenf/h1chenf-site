"""不进游戏的快看：直接按镜头光栅化，灰模打一盏灯，几秒一张。背对镜头的面不画，和游戏里一样。
用法：quick.py 房 出图.png [镜=图|走=第几米|x,y,z,看x,看y,看z,焦距像素] [宽=1344] [框=u0,v0,u1,v1] [件=名字开头,...] [叠]
框：只看用户那张图上的这一块，放大到 宽；叠：和用户的图上下并排"""
import glob, importlib, os, sys, numpy as np
ROOMS = {'空壳静海': ('SEA_WORK', 'shell_sea', '*'), '针尖栈道': ('RING_WORK', 'needle_ring', '崖 岸 路 针'), '蜡根石阶': ('ROOT_WORK', 'root_stair', '根'), '蜡根桥': ('BRIDGE_WORK', 'root_bridge', '桥')}
ENV, WHERE, FILES = ROOMS[sys.argv[1]]; HERE = os.path.dirname(os.path.abspath(__file__)); os.environ.setdefault(ENV, os.path.expanduser(f'~/work/underground/{sys.argv[1]}')); sys.path.insert(0, os.path.join(HERE, WHERE)); sys.path.insert(1, HERE)
import plan as p, kit as k, sdfkit as sk


def cam(q):
    """(镜头位置, 三行：右下前, 焦距, 画面正中往下偏几个像素)"""
    if q == '图': return (p.CAM, p.ROT.T, p.F, 0) if hasattr(p, 'ROT') else (p.CAM, np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float), p.F, p.HORIZON - p.H / 2)
    if q.startswith('走') and WHERE == 'needle_ring': e, d = importlib.import_module('follow').shot(float(q[1:])); f = p.F
    elif q.startswith('走'): from scipy.interpolate import PchipInterpolator; E = PchipInterpolator(p.EYES[:, 0], p.EYES[:, 1:])(p.FROM + float(q[1:])); a, b = np.radians(E[3]), np.radians(E[4]); e, d, f = E[:3], np.array([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)]), p.F
    else: a = [float(x) for x in q.split(',')]; e = np.array(a[:3]); d = k.unit(np.array(a[3:6]) - e); f = a[6] if len(a) > 6 else p.F
    r = k.unit(np.cross(d, [0, 0, 1])); return e, np.stack([r, np.cross(d, r), d]), f, 0


def parts(only=None):
    P = {n: v for f in FILES.split() for g in glob.glob(f'{getattr(p, "WORK")}/{f}.npz') for n, v in k.load(g).items()}; return {n: v for n, v in P.items() if not only or n.startswith(tuple(only))}


def draw(P, q='图', w=1344, light=(-.35, -.45, .82), fog=90.0, box=None):
    e, R, f, down = cam(q); u0, v0, u1, v1 = box or (0, 0, p.W, p.H); s = w / (u1 - u0); h = round((v1 - v0) * s); Z = np.full((h, w), 1e30, np.float32); img = np.zeros((h, w)); L = k.unit(np.array(light, float))
    for n, (V, F, C, *_) in P.items():
        C = C if C.ndim == 1 else C[:, 0]; V = V.astype(np.float64); c = (V - e) @ R.T; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); keep = ((fn * (V[F[:, 0]] - e)).sum(1) < 0) & (c[F][..., 2] > .3).all(1); F, fn = F[keep], k.unit(fn[keep] + 1e-15)
        if not len(F): continue
        S = np.stack([(p.W / 2 + f * c[:, 0] / np.maximum(c[:, 2], .01) - u0) * s, (p.H / 2 + down + f * c[:, 1] / np.maximum(c[:, 2], .01) - v0) * s, -1000 / np.maximum(c[:, 2], .01)], 1)
        Zi, T, B = np.empty((h, w), np.float32), np.empty((h, w), np.int32), np.empty((h, w, 2), np.float32); sk.raster(S, np.c_[F, F[:, 2]].astype(np.int32), Zi, T, B); m = (T >= 0) & (Zi < Z); Z[m] = Zi[m]; t = T[m] // 2; d = 1000 / -Zi[m]; a = (np.clip(fn[t] @ L, 0, 1) * .8 + .12 + .08 * fn[t, 2]) * C[F[t, 0]] * (1.0 if n[0] in '根棱芯针' else .45); g = np.exp(-np.maximum(d - 30, 0) / fog); img[m] = a * g + .42 * (1 - g)
    return img


if __name__ == '__main__':
    from PIL import Image
    o = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a); w = int(o.get('宽', 1344)); q = '走' + o['走'] if '走' in o else o.get('镜', '图'); box = [float(x) for x in o['框'].split(',')] if '框' in o else None; g = draw(parts(o['件'].split(',') if '件' in o else None), q, w, box=box); g = (np.clip(g, 0, 1) ** .8 * 235).astype(np.uint8)
    if '叠' in sys.argv: r = Image.open(p.REF).convert('L'); r = r.crop([int(x) for x in box]) if box else r; r = np.asarray(r.resize((w, g.shape[0]), Image.LANCZOS)).astype(float); g = np.vstack([(255 * (r / 255) ** .55).astype(np.uint8), g])
    Image.fromarray(g).save(sys.argv[2])
