#!/usr/bin/env python3
"""歇着的背架上蒙的那块旧布：先让它自己落下来、脖子上勒一道，再照着风一步一步算（sway.cpp），记下来。
resting.py sim                 算，存 /tmp/taper-props/rest/cloth.npz（一圈 14 秒；头里一阵大的把布掀起来，露出底下空着的架子，然后落回去，像个人）
resting.py black 出.png 0,40    涂黑看外形：一圈里的第几格
木头在哪儿、多粗，问 pack_frame.cpp 要（pack.hpp），两边一个数。"""
import ctypes as C, os, sys, time
import numpy as np
import drying as D
from drying import smooth
OUT = '/tmp/taper-props/rest'; os.makedirs(OUT, exist_ok=True)
FPS, LOOP, PRE, SETTLE = 15, 14.0, 2.0, 2.0; DT = 1 / 1200
GRID = 0.024; NX, NY = 99, 85; W, H = (NX - 1) * GRID, (NY - 1) * GRID          # 布多大：x 是左右（人朝左），z 是前后
U0, V0 = 1.176, 0.888                                                            # 布上哪一点搭在头顶：披歪了，朝着人的这一侧长
WIND = np.array([-0.70, 0.14, 0.70]); WIND /= np.linalg.norm(WIND)               # 从背后来，往人这边斜一点，正好把朝着人的这一面掀开
THICK = 0.0125
f4 = lambda a: np.ascontiguousarray(a, np.float32); i4 = lambda a: np.ascontiguousarray(a, np.int32); ptr = lambda a: a.ctypes.data_as(C.c_void_p)


def frame():
    import lib as kit
    L = kit.Shape('pack_frame', build=not os.path.exists('/tmp/taper-props/pack_frame.so') or os.path.getmtime('/tmp/taper-props/pack_frame.so') < max(os.path.getmtime(os.path.join(D.HERE, f)) for f in ('pack_frame.cpp', 'pack.hpp'))).L
    o = np.zeros(8 * 200, np.float32); n = L.posts_(ptr(o)); k = np.zeros(9, np.float32); L.neck_(ptr(k)); return o[:n * 8].reshape(n, 8).copy(), k.reshape(3, 3).astype(float), L


def run(X, w, cap, gust, sec, tie, dl, drag=0.12, stiff=5.0e-4, every=None, cn=1.25, tails=()):
    """往前算 sec 秒。tie = 勒住的那一圈（布上的点，脖子正中），dl = 各自离脖子正中最远多少"""
    X, w = f4(X).copy(), f4(w); every = every or int(round(1 / DT / FPS)); steps = int(round(sec / DT)); rec = max(steps // every, 1); F = np.zeros((rec, len(X), 3), np.float32); gdt = 0.05; gu = f4([gust(k * gdt) for k in range(int((sec + 4) / gdt))])
    sh, sp = i4([[0, NX, NY]]), f4([[GRID, 0.020, GRID ** 2 / (4 * stiff), cn]]); ro = i4([[o, n] for o, n, _ in tails] or [[0, 0]]); rl = f4([s for *_, s in tails] or [1]); wd = f4([*WIND, -6.0, 1.2, 0.30]); z = i4([[0, 0, 0, 0]]); zf = f4([[0, 0, 0, 0]]); tie, dl, cap = i4(tie), f4(dl), f4(cap)
    D.lib().sway(len(X), ptr(X), ptr(w), 1, ptr(sh), ptr(sp), len(tails), ptr(ro), ptr(rl), 0, ptr(z), ptr(zf), len(tie), ptr(tie), ptr(dl), len(cap), ptr(cap), ptr(gu), len(gu), C.c_float(gdt), ptr(wd), C.c_float(THICK), C.c_float(DT), C.c_float(drag), steps, every, ptr(F)); return X, F


def gust(t):                                                  # t 从一圈的开头数：静着；一阵大的，掀起来扑几下；落下；再有一口小的，只动动下摆
    a = 0.45 + 0.20 * np.sin(t * 1.7) + 0.12 * np.sin(t * 4.1 + 1)
    return a + 8.4 * smooth(1.2, 2.3, t) * smooth(4.6, 3.3, t) * (1 + 0.20 * np.sin(t * 6.3)) + 2.0 * smooth(6.6, 7.4, t) * smooth(9.0, 7.9, t)


def hem(p):                                                   # 下摆落在多高：前头短、背后拖下来一个角。背着人的那一侧只盖过肩：朝着人的这一片一掀开，底下就透亮了。p 是垂好了以后的样子
    x, z = p[..., 0], p[..., 2]; a = np.arctan2(z, x - 0.02); h = 0.275 - 0.075 * np.cos(a) + 0.040 * np.cos(2 * a + 0.6); far = smooth(-0.55, -1.05, a) * smooth(-2.95, -2.45, a)
    return h * (1 - far) + 0.66 * far - 0.100 * np.exp(-((a + 0.10) / 0.30) ** 2) - 0.050 * np.exp(-((a - 1.15) / 0.22) ** 2) + 0.055 * np.exp(-((a - 2.2) / 0.25) ** 2)


def sim():
    cap, (neck, nax, crown), _ = frame(); cap = np.vstack([cap, [0, -60.0, 0, 60.0, 0.01, -60.0, 0, 60.0]]); cap[:-1, [3, 7]] += 0.004; t0 = time.time()
    U, V = np.meshgrid(np.arange(NX) * GRID, np.arange(NY) * GRID); u, v = U.ravel() - U0, V.ravel() - V0; r = np.hypot(u, v); th = np.arctan2(v, u); rng = np.random.default_rng(4)
    X = np.stack([crown[0] + u, crown[1] + 0.02 - 0.16 * r ** 2 + 0.012 * D.noise(U.ravel() * 2.2, V.ravel() * 2.2, 5, 3), crown[2] + v], -1); m = (0.46 * GRID ** 2) * np.ones(len(X)); w = 1 / m
    X = np.vstack([X, neck]); w = np.r_[w, 0.0]; a = len(X) - 1; ring = 0.285 - 0.050 * np.cos(th); chin = smooth(1.15, 2.05, np.abs(th)); on = np.nonzero((np.abs(r - ring) < GRID * 0.75) & (chin > 0))[0]; tie = np.stack([np.full(len(on), a), on], 1)      # 只在下巴底下收拢：脸两边的布往喉咙那儿归，后脖子松松搭着
    fold = 0.150 - 0.095 * chin[on] + 0.012 * np.sin(th[on] * 9 + 1.0); still = lambda t: 0.0
    X, _ = run(X, w, cap, still, 0.9, tie, np.full(len(on), 9.0), drag=1.5)
    for k in np.linspace(0.34, 0.0, 14): X, _ = run(X, w, cap, still, 0.10, tie, fold + k, drag=2.5)                                                            # 一点一点勒紧
    X, _ = run(X, w, cap, still, 2.2, tie, fold, drag=1.5); p = X[:a].reshape(NY, NX, 3); print('落好了 %.0f 秒' % (time.time() - t0), flush=True)
    d = p[..., 1] - hem(p); low = np.minimum.accumulate(np.where(np.hypot(U - U0, V - V0) > 0.45, d, 9.0)[:, :], 1); del low
    q = d.copy(); k = np.array([1, 4, 6, 4, 1.0]) / 16                                                                                                       # 剪掉拖到地上的：照垂好的样子量高低
    for _ in range(3):
        for ax in (0, 1): g = np.moveaxis(np.pad(q, [(2, 2) if e == ax else (0, 0) for e in (0, 1)], 'edge'), ax, 0); q = np.moveaxis(sum(k[i] * g[i:len(g) - 4 + i] for i in range(5)), 0, ax)
    q = np.where(np.hypot(U - U0, V - V0) < 0.50, 0.3, q); from scipy import ndimage as nd; lab, _ = nd.label(q > -GRID * 1.5); keep = lab == lab[int(V0 / GRID), int(U0 / GRID)]; q = np.where(keep, q, -0.2)
    wet = 0.26 * smooth(0.22, 0.02, q); m = (0.46 + wet) * GRID ** 2; w = np.where(q.ravel() > -GRID * 1.5, 1 / m.ravel(), -1.0); w = np.r_[w, 0.0]; print('布剩下 %.0f%%' % (100 * (w > 0).mean()))
    # 系布的两截绳头，从脖子朝人这一侧耷拉下来
    tails = []; Z = np.cross(nax, [1, 0, 0]); Z /= np.linalg.norm(Z)
    for e, (long, out) in enumerate(((0.27, [-0.030, -0.030, 0.082]), (0.17, [0.006, -0.046, 0.080]))): n = int(long / 0.03) + 1; s = long / (n - 1); b = neck + np.array(out); tails.append((len(X), n, s)); X = np.vstack([X, b - np.outer(np.arange(n), [0, s, 0])]); w = np.r_[w, 0.0, np.full(n - 1, 1 / 0.0022)]
    g = lambda t: gust(t - SETTLE - PRE) if t > SETTLE + PRE - 1.0 else gust(0) * 0.8 * smooth(0, 1, t); X, F = run(X, w, cap, g, SETTLE + PRE + LOOP, tie, fold, drag=0.16, tails=tails); n = int(LOOP * FPS); k0 = int((SETTLE + PRE) * FPS); b = int(PRE * FPS); Y = F[k0:k0 + n].copy(); e = smooth(0, 1, (np.arange(b) + 1) / b)[:, None, None]; Y[n - b:] = Y[n - b:] * (1 - e) + F[k0 - b:k0] * e
    np.savez(OUT + '/cloth.npz', X=Y, q=q, on=on, tails=np.array([[o, c] for o, c, _ in tails]), neck=neck, nax=nax); print('算好了 %.0f 秒　一圈 %d 格' % (time.time() - t0, n)); low = Y[:, :NX * NY][:, w[:NX * NY] > 0]; print('最低 %.2f　停着时最左 %.2f　掀起来时最左 %.2f　最高 %.2f' % (low[..., 1].min(), low[0, :, 0].min(), low[..., 0].min(), low[..., 1].max()))


def tris(q):                                                 # 还有布的那些格子
    on = q > -0.004; c = on[:-1, :-1] & on[:-1, 1:] & on[1:, :-1] & on[1:, 1:]; i = np.arange(NX * NY).reshape(NY, NX); a, b, d, e = i[:-1, :-1][c], i[:-1, 1:][c], i[1:, :-1][c], i[1:, 1:][c]; return np.concatenate([np.stack([a, b, e], 1), np.stack([a, e, d], 1)]).astype(np.int32)


def black(path, frames, view=2.0, wh=(1500, 1000), man=-1.15):
    from PIL import Image, ImageDraw
    z = np.load(OUT + '/cloth.npz'); X, q = z['X'], z['q']; T = tris(q); _, _, L = frame(); w, h = wh; foot = 0.12; tilt = 0.0; b = np.zeros((h, w), np.float32); f = L.black; f.argtypes = [C.c_int] * 2 + [C.c_float] * 6 + [np.ctypeslib.ndpointer(np.float32)]; f(w, h, 0.0, view * (0.5 - foot), 0.0, view, 0.0, tilt, b); ims = []; P = D.camera(view, [0, 0, 0], foot, tilt)
    for k in frames:
        im = Image.new('RGB', (w, h), (176, 178, 180)); d = ImageDraw.Draw(im); d.line([(0, h * (1 - foot)), (w, h * (1 - foot))], fill=(140, 142, 144)); s = P(X[k][:NX * NY], h, w)
        for t in T: d.polygon([tuple(s[i]) for i in t], fill=(9, 9, 10), outline=(9, 9, 10))
        for o, c in z['tails']: d.line([tuple(a) for a in P(X[k][o:o + c], h, w)], fill=(9, 9, 10), width=int(0.013 / view * h))
        im = Image.fromarray(np.uint8(np.asarray(im) * (1 - b[..., None]) + np.array([9, 9, 10]) * b[..., None])); D.man(ImageDraw.Draw(im), P, man, h, w, (74, 75, 77)); ims.append(im)
    n = 2 if len(ims) > 2 else 1; o = Image.new('RGB', (w * n, h * -(-len(ims) // n)), (230, 230, 230)); [o.paste(im, (i % n * w, i // n * h)) for i, im in enumerate(ims)]; o.save(path)


if __name__ == '__main__':
    if sys.argv[1] == 'sim': sim()
    elif sys.argv[1] == 'black': black(sys.argv[2], list(map(int, sys.argv[3].split(','))))
