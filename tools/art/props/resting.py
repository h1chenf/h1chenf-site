#!/usr/bin/env python3
"""歇着的背架上蒙的那块旧毯子：像人披着那样，边搭在脑门上，下巴底下拿绳一收，搭过膝盖，背后一直拖到地上，拿一块石头压着。先让它自己落下来，再照着风一步一步算（sway.cpp），记下来。
涂黑了得像个人坐着：肩比头宽，膝盖是平的，底下只露前头两条腿，后头两条盖住。
resting.py pose                只算落下来那一下（十秒来钟），存 /tmp/taper-props/rest/pose.npz，调形的时候用
resting.py sim                 接着 pose 往下算，存 /tmp/taper-props/rest/cloth.npz（一圈 14 秒；头里一阵大的把毯子掀起来，露出底下空着的架子，然后落回去，像个人）
resting.py black 出.png 0,40 [0,35]    涂黑看外形，旁边一张粗粗打了光看褶子：一圈里的第几格、转几度看；写 pose 就看落下来的样子
木头在哪儿、多粗，问 pack_frame.cpp 要（pack.hpp），两边一个数。"""
import ctypes as C, os, sys, time
import numpy as np
import drying as D
from drying import smooth
OUT = '/tmp/taper-props/rest'; os.makedirs(OUT, exist_ok=True)
FPS, LOOP, PRE, SETTLE = 15, 14.0, 2.0, 2.0; DT = 1 / 1200
GRID = 0.025; NX, NY = 121, 94; W, H = (NX - 1) * GRID, (NY - 1) * GRID         # 毯子多大：u 从前（人脸那边）往后背，v 从背着人的那侧到朝着人的这侧
U0, V0 = 1.500, 0.975                                                            # 毯子上哪一点搭在头顶
MORE = 15                                                                        # 落的时候背着人的那侧先多给这么多行，两边一样重才不往一边滑；落稳了再剪掉
SLIT = 43, 84                                                                    # 两幅布拼的那道缝，从肩胛底下往后开了线：第 43、44 行之间，从第 84 列起断开。风一来，朝着人的这半幅整个掀起来，压着石头的那半幅还拖在地上
WIND = np.array([-0.66, 0.32, 0.69]); WIND /= np.linalg.norm(WIND)               # 从背后来，往人这边斜一点，正好把朝着人的这一面掀开；崖边的风，往上兜
THICK, HEAVY, STIFF = 0.0125, 0.62, 1.6e-4                                       # 多厚、一平米多重（公斤）、多不愿意打弯
NARROW = lambda r: 1 - 0.38 * smooth(0.14, 0.46, r) - 0.10 * smooth(0.55, 1.00, r) - 0.04 * smooth(1.0, 1.5, r)      # 裁成多收腰：离头顶这么远的一圈，只有平铺着的几成长。一整块方布披上去下摆撑得像帐篷，收了才贴着背、贴着膝盖往下垂
MUCH = float(os.environ.get('MUCH', '0.40'))                                       # 朝着人的那一面、身子往下，横里多给几成布：垂下来才有褶子，不然平得像块板
FULL = lambda r, th: 1 + MUCH * smooth(0.42, 0.85, r) * np.exp(-((np.abs(th - 1.45)) / 0.62) ** 4)
f4 = lambda a: np.ascontiguousarray(a, np.float32); i4 = lambda a: np.ascontiguousarray(a, np.int32); ptr = lambda a: a.ctypes.data_as(C.c_void_p)


def frame():
    import lib as kit
    L = kit.Shape('pack_frame', build=not os.path.exists('/tmp/taper-props/pack_frame.so') or os.path.getmtime('/tmp/taper-props/pack_frame.so') < max(os.path.getmtime(os.path.join(D.HERE, f)) for f in ('pack_frame.cpp', 'pack.hpp'))).L
    o = np.zeros(8 * 200, np.float32); n = L.posts_(ptr(o)); k = np.zeros(12, np.float32); L.neck_(ptr(k)); return o[:n * 8].reshape(n, 8).copy(), k.reshape(4, 3).astype(float), L


def cut(more, ease=1.0):                                      # 每一格的边该多长：往外走的照旧，横着绕的照 NARROW 收；ease 大于 1 是还没收够
    ny = NY + more; U, V = np.meshgrid(np.arange(NX) * GRID - U0, np.arange(-more, NY) * GRID - V0); L = np.zeros((ny, NX, 4), np.float32)
    def far(a, b): m = (a + b) / 2; r = np.maximum(np.hypot(*m), 1e-6); d = b - a; out = (m[0] * d[0] + m[1] * d[1]) / r; side = (m[0] * d[1] - m[1] * d[0]) / r * np.minimum(NARROW(r) * FULL(r, np.arctan2(m[1], m[0])) * ease, 1.0); return np.hypot(out, side)
    P = np.stack([U, V]); L[:, :-1, 0] = far(P[:, :, :-1], P[:, :, 1:]); L[:-1, :, 1] = far(P[:, :-1], P[:, 1:]); L[:-1, :-1, 2] = far(P[:, :-1, :-1], P[:, 1:, 1:]); L[:-1, :-1, 3] = far(P[:, :-1, 1:], P[:, 1:, :-1]); return L.reshape(-1, 4)


def run(X, w, cap, gust, sec, tie, dl, drag=0.12, stiff=STIFF, every=None, cn=1.25, more=0, ease=1.0):
    """往前算 sec 秒。tie = 绳收住的那几点（毯子上的点，喉咙那一点），dl = 各自离喉咙最远多少"""
    X, w = f4(X).copy(), f4(w); every = every or int(round(1 / DT / FPS)); steps = int(round(sec / DT)); rec = max(steps // every, 1); F = np.zeros((rec, len(X), 3), np.float32); gdt = 0.05; gu = f4([gust(k * gdt) for k in range(int((sec + 4) / gdt))])
    ny = NY + more; sh, sp = i4([[0, NX, ny]]), f4([[GRID, 0.020, GRID ** 2 / (4 * stiff), cn]]); ro = i4([[0, 0]]); rl = f4([1]); wd = f4([*WIND, -6.0, 1.2, 0.30]); z = i4([[0, 0, 0, 0]]); zf = f4([[0, 0, 0, 0]]); tie, dl, cap = i4(tie), f4(dl), f4(cap)
    c = np.vstack([cut(more, ease), np.zeros((len(X) - NX * ny, 4), np.float32)]); D.lib().tailor(len(X), ptr(f4(c))); D.lib().sway(len(X), ptr(X), ptr(w), 1, ptr(sh), ptr(sp), 0, ptr(ro), ptr(rl), 0, ptr(z), ptr(zf), len(tie), ptr(tie), ptr(dl), len(cap), ptr(cap), ptr(gu), len(gu), C.c_float(gdt), ptr(wd), C.c_float(THICK), C.c_float(DT), C.c_float(drag), steps, every, ptr(F)); return X, F


GUST = [float(x) for x in os.environ.get('GUST', '7.0,0.45,3.6,4.8,3.0,0.30').split(',')]; WIND = np.array([-GUST[5], GUST[1], 0.85]); WIND /= np.linalg.norm(WIND)          # 最大多少（米每秒）、往上兜几成、从第几秒起收、第几秒收完、收的时候留多少慢慢放、往前头吹几成
TAG = os.environ.get('TAG', '')


def gust(t):                                                  # t 从一圈的开头数：静着；一阵大的，掀起来扑几下；落下来的时候还留一口，把前头那片送回膝盖上；再有一口小的，只动动下摆
    a = 0.45 + 0.20 * np.sin(t * 1.7) + 0.12 * np.sin(t * 4.1 + 1); top, _, e0, e1, tail, _ = GUST
    return a + top * smooth(1.2, 2.4, t) * smooth(e1, e0, t) * (1 + 0.20 * np.sin(t * 6.3)) + tail * smooth(e0, e1, t) * smooth(e1 + 2.4, e1 + 0.4, t) + 2.0 * smooth(8.6, 9.4, t) * smooth(11.0, 9.9, t)


def bump(x, c, w): return np.exp(-((x - c) / w) ** 2)


def hem(p):                                                   # 悬着的那几截下摆在多高（垂好了以后照位置剪）：搭过膝盖的垂下来一掌多，膝弯后头往上收，到了身子那儿就落地了（写成负的，不剪）。背着人的那一侧，身子那段只盖过肩：朝着人的这一片一掀开，底下就透亮了
    x, z = p[..., 0], p[..., 2]; g = smooth(-0.02, 0.06, z); knee = 0.315 + 0.020 * np.sin(x * 23 + 1.0) - 0.030 * bump(z, 0.13, 0.05) + 0.125 * smooth(-0.40, -0.23, x)
    near = knee - 0.80 * smooth(-0.215, -0.110, x); back = smooth(0.245, 0.330, x); far = knee + (0.62 - knee) * smooth(-0.26, -0.12, x); far = far * (1 - back) - 0.35 * back; return near * g + far * (1 - g)


def drag(a):                                                  # 拖在地上多长：背后一截最长，靠人这边的那个角再拖出去一点，身子跟前刚好扫着地
    return 0.050 + 0.165 * bump(a, -0.1, 0.55) + 0.075 * bump(a, 0.42, 0.20) + 0.030 * bump(a, 1.10, 0.16) - 0.022 * bump(a, 1.62, 0.20)


def trim(p, r, th):                                           # 剪：离剪口还有多远，负的剪掉
    y = p[..., 1]; low = y < 0.030; n = 240; k = ((th + np.pi) / (2 * np.pi) * n).astype(int) % n; first = np.full(n, 9.0); np.minimum.at(first, k[low], r[low]); ok = first < 9; i = np.arange(n); first = np.interp(i, i[ok], first[ok], period=n) if ok.any() else first
    pad = 6; g = np.exp(-0.5 * (np.arange(-pad, pad + 1) / 2.5) ** 2); g /= g.sum(); first = np.convolve(np.r_[first[-pad:], first, first[:pad]], g, 'valid'); s = r - np.interp((th + np.pi) / (2 * np.pi) * n - 0.5, i, first, period=n)
    a = np.arctan2(p[..., 2], p[..., 0] - 0.16); return np.minimum(y - hem(p), drag(a) - np.maximum(s, 0) + np.where(low, 0, 0.05))


def pose():
    cap, (neck, nax, crown, rock), _ = frame(); ground = len(cap); cap = np.vstack([cap, [0, -200.0, 0, 200.0, 0.01, -200.0, 0, 200.0]]); cap[:-1, [3, 7]] += 0.004; t0 = time.time(); hold = np.full(len(cap), 0.05, np.float32); hold[ground] = 0.35; D.lib().grip(len(cap), ptr(hold)); D.lib().slit(-1, 0); ny = NY + MORE
    U, V = np.meshgrid(np.arange(NX) * GRID, np.arange(-MORE, NY) * GRID); u, v = U - U0, V - V0; r = np.hypot(u, v); th = np.arctan2(v, u)
    R = np.linspace(0, 2.4, 2401); rho = R * NARROW(R); drop = np.r_[0, np.cumsum(np.sqrt(np.maximum(np.diff(R) ** 2 - np.diff(rho) ** 2, 0)))]; h = np.interp(r, R, drop); w_ = np.interp(r, R, rho) * (1 + 0.80 * smooth(0.10, 0.30, r) - 0.35 * smooth(0.6, 1.1, r)); floor = crown[1] - 0.05; past = np.maximum(h - floor, 0); h = np.minimum(h, floor); w_ = (w_ + 0.75 * past) * (1 + 0.42 * smooth(1.9, 2.5, np.abs(th)) * smooth(0.30, 0.65, r))         # 先照裁好的样子撑成一口钟，套在架子外头，再让它落；够着地的往外摊开
    X = np.stack([crown[0] + 0.150 * smooth(0.05, 0.40, h) + w_ * np.cos(th), crown[1] + 0.02 - h * 0.97 + 0.010 * D.noise(U * 2.2, V * 2.2, 5, 3), crown[2] + w_ * np.sin(th)], -1).reshape(-1, 3); m = HEAVY * GRID ** 2 * np.ones(len(X)); w = 1 / m
    X = np.vstack([X, neck, crown]); w = np.r_[w, 0.0, 0.0]; a = len(X) - 2; r1, t1 = r.ravel(), th.ravel(); ring = 0.300 - 0.035 * np.cos(t1); chin = smooth(1.45, 2.20, np.abs(t1)); on = np.nonzero((np.abs(r1 - ring) < GRID * 0.75) & (chin > 0))[0]; tie = np.stack([np.full(len(on), a), on], 1)      # 只在下巴底下收拢：脸两边的布往喉咙那儿归，后脖子松松搭着
    fold = 0.140 - 0.085 * chin[on] + 0.010 * np.sin(t1[on] * 9 + 1.0); still = lambda t: 0.0; top = np.nonzero(r1 < 0.17)[0]; k_ = len(on); tie = np.vstack([tie, np.stack([np.full(len(top), a + 1), top], 1)]); fold = np.r_[fold, r1[top] + 0.012]       # 头顶那一片挂在锅脐上，风再大也掀不掉：掀起来的是身子，头一直低着
    for k in np.linspace(1.8, 1.0, 14): X, _ = run(X, w, cap, still, 0.10, tie, np.where(np.arange(len(fold)) < k_, 9.0, fold), drag=2.0, more=MORE, ease=k)                       # 先是一整块没裁的，一点一点收到裁好的大小：一下子收会从木头里穿过去
    for k in np.linspace(0.36, 0.0, 14): X, _ = run(X, w, cap, still, 0.10, tie, fold + k * (np.arange(len(fold)) < k_), drag=2.5, more=MORE)                                                            # 一点一点收紧
    X, _ = run(X, w, cap, still, 2.0, tie, fold, drag=1.5, more=MORE); p = X[:a].reshape(ny, NX, 3); print('落好了 %.0f 秒' % (time.time() - t0), flush=True); np.savez(OUT + '/fall%s.npz' % TAG, X=p.reshape(1, -1, 3), q=np.full((ny, NX), 0.3), w=np.ones(a))
    d = trim(p, r, th); q = d.copy(); k = np.array([1, 4, 6, 4, 1.0]) / 16                                                                                    # 剪掉多余的：照垂好的样子量
    for _ in range(3):
        for ax in (0, 1): g = np.moveaxis(np.pad(q, [(2, 2) if e == ax else (0, 0) for e in (0, 1)], 'edge'), ax, 0); q = np.moveaxis(sum(k[i] * g[i:len(g) - 4 + i] for i in range(5)), 0, ax)
    q = np.where(r < 0.50, 0.3, q); from scipy import ndimage as nd; lab, _ = nd.label(q > -GRID * 1.5); keep = lab == lab[int(V0 / GRID) + MORE, int(U0 / GRID)]; q = np.where(keep, q, -0.2); print('多给的那几行里还剩 %d 点' % (q[:MORE] > -GRID * 1.5).sum())
    X = np.vstack([p[MORE:].reshape(-1, 3), X[a:]]); q = q[MORE:]; tie = tie - MORE * NX; a = NX * NY; D.lib().slit(*SLIT)                                                                     # 多给的那几行丢掉
    wet = 0.26 * smooth(0.22, 0.02, q); m = (HEAVY + wet) * GRID ** 2; w = np.where(q.ravel() > -GRID * 1.5, 1 / m.ravel(), -1.0); w = np.r_[w, 0.0, 0.0]; print('毯子剩下 %.0f%%' % (100 * (w > 0).mean())); got = (w[tie[:, 0]] >= 0) & (w[tie[:, 1]] >= 0); tie, fold = tie[got], fold[got]
    ends = np.array([[0.229, 0.925, 0.226, 0.006], [0.236, 0.938, -0.230, 0.006], [-0.450, 0.507, 0.083, 0.010], [-0.376, 0.504, -0.067, 0.010], [-0.367, 0.527, 0.134, 0.010]])          # 肩上那根横木的两头：毯子在那儿也拴了一下，不然风一过后背那片就搭到前头来，回不去了。膝盖上是让木杈钩住了毛
    for *e, slack in ends: o = len(X); X = np.vstack([X, e]); w = np.r_[w, 0.0]; d = np.linalg.norm(X[:a] - e, axis=1); k = np.nonzero((d < 0.062) & (w[:a] > 0))[0]; print('拴了 %d 点，最近 %.3f' % (len(k), d[w[:a] > 0].min())); tie = np.vstack([tie, np.stack([np.full(len(k), o), k], 1)]); fold = np.r_[fold, d[k] + slack]
    Y = X[:a]; k = np.nonzero((np.hypot((Y[:, 0] - rock[0]) / 0.065, (Y[:, 2] - rock[2]) / 0.055) < 1) & (Y[:, 1] < 0.05) & (w[:a] > 0))[0]; k = k[k // NX <= SLIT[0]]; print('石头底下压着 %d 点，最高 %.3f' % (len(k), Y[k, 1].max() if len(k) else -1)); X[k, 1] = np.minimum(X[k, 1], 0.010); w[k] = 0.0      # 压在石头底下的，不动了
    X, _ = run(X, w, cap, lambda t: gust(0) * smooth(0, 1, t), 1.2, tie, fold, drag=0.8)
    X, _ = run(X, w, cap, lambda t: gust(0), 1.0, tie, fold, drag=0.5); np.savez(OUT + '/pose%s.npz' % TAG, X=X[None], w=w, q=q, on=on, tie=tie, fold=fold, cap=cap, neck=neck, nax=nax, hold=hold); print('歇住了 %.0f 秒' % (time.time() - t0)); say(X[None], w)


def say(Y, w): low = Y[:, :NX * NY][:, w[:NX * NY] >= 0]; print('最低 %.2f　停着时最左 %.2f 最右 %.2f　掀起来时最左 %.2f　最高 %.2f' % (low[..., 1].min(), low[0, :, 0].min(), low[0, :, 0].max(), low[..., 0].min(), low[..., 1].max()))


def sim():
    t0 = time.time(); z = np.load(OUT + '/pose%s.npz' % TAG); X, w = z['X'][0], z['w']; hold = z['hold']; D.lib().grip(len(hold), ptr(hold)); D.lib().slit(*SLIT)
    g = lambda t: gust(t - SETTLE - PRE) if t > SETTLE + PRE - 1.0 else gust(0) * (0.8 + 0.2 * smooth(0, 1, t)); X, F = run(X, w, z['cap'], g, SETTLE + PRE + LOOP, z['tie'], z['fold'], drag=0.16); n = int(LOOP * FPS); k0 = int((SETTLE + PRE) * FPS); b = int(PRE * FPS); Y = F[k0:k0 + n].copy(); e = smooth(0, 1, (np.arange(b) + 1) / b)[:, None, None]; Y[n - b:] = Y[n - b:] * (1 - e) + F[k0 - b:k0] * e
    p0, on = Y[0][:NX * NY], w[:NX * NY] >= 0; back = np.linalg.norm(F[k0 + n - b][:NX * NY] - p0, axis=1)[on]; near = on & (z['q'].ravel() < 0.03) & (z['q'].ravel() > -0.01) & (p0[:, 2] > 0.05); print('%s　掀开的时候朝人这边的下摆平均多高：%s　风过了离原样：平均 %.3f 最多 %.3f' % (os.environ.get('GUST', ''), ' '.join('%.2f' % Y[k][:NX * NY][near][:, 1].mean() for k in (0, 36, 44, 52, 60, 68, 76, 90, 120)), back.mean(), back.max()))
    np.savez(OUT + '/cloth%s.npz' % TAG, X=Y, w=w, q=z['q'], on=z['on'], neck=z['neck'], nax=z['nax']); print('算好了 %.0f 秒　一圈 %d 格' % (time.time() - t0, n)); say(Y, w)


def tris(q, thr=-0.004):                                     # 还有布的那些格子
    on = q > thr; c = on[:-1, :-1] & on[:-1, 1:] & on[1:, :-1] & on[1:, 1:]; i = np.arange(q.size).reshape(q.shape)
    if len(q) == NY: c[SLIT[0], SLIT[1]:] = False; a, b, d, e = i[:-1, :-1][c], i[:-1, 1:][c], i[1:, :-1][c], i[1:, 1:][c]; return np.concatenate([np.stack([a, b, e], 1), np.stack([a, e, d], 1)]).astype(np.int32)


def black(path, which, turns='0', view=2.0, wh=(1000, 900), man=-0.80):
    from PIL import Image, ImageDraw
    z = np.load(OUT + ('/%s%s.npz' % (which, TAG) if which in ('pose', 'fall') else '/cloth%s.npz' % TAG)); frames = [0] if which in ('pose', 'fall') else list(map(int, which.split(','))); X, q = z['X'], z['q']; ny = len(q); T = tris(q); _, _, L = frame(); w, h = wh; foot = 0.12; f = L.black; f.argtypes = [C.c_int] * 2 + [C.c_float] * 6 + [np.ctypeslib.ndpointer(np.float32)]; ims = []; P = D.camera(view, [0, 0, 0], foot, 0.0)
    for turn in map(float, turns.split(',')):
        b = np.zeros((h, w), np.float32); t = np.radians(turn); f(w, h, 0.0, view * (0.5 - foot), 0.0, view, t, 0.0, b); M = np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]])
        for k in frames:
            g = D.calm_(X[k][:NX * ny].reshape(ny, NX, 3).astype(float), 1) @ M; n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; sp = f4(np.concatenate([P(g, h, w), -g[..., 2:]], -1).reshape(-1, 3)); A = f4(np.concatenate([n, np.ones((ny, NX, 1))], -1).reshape(-1, 4)); Z = np.full(h * w, 9e9, np.float32); O = np.zeros((h * w, 4), np.float32); D.lib().paint(len(T), ptr(T), ptr(sp), ptr(A), 4, w, h, ptr(Z), ptr(O)); O = O.reshape(h, w, 4); on = O[..., 3] > 0; N = O[..., :3] * np.sign(O[..., 2:3] + 1e-9)
            lig = 34 + 150 * (0.55 * np.clip(N @ np.array([0.45, 0.75, 0.48]), 0, 1) + 0.45 * np.clip(N @ np.array([-0.7, 0.2, 0.3]), 0, 1))
            for lit in (False, True):
                im = np.full((h, w), 177.0); im = im * (1 - b) + 9 * b; im = np.where(on, lig if lit else 9, im); im = Image.fromarray(np.uint8(im.clip(0, 255))).convert('RGB'); d = ImageDraw.Draw(im); d.line([(0, h * (1 - foot)), (w, h * (1 - foot))], fill=(140, 142, 144)); man is None or D.man(d, P, man, h, w, (74, 75, 77)); ims.append(im)
    n = 2 if len(ims) <= 4 else 4; o = Image.new('RGB', (w * n, h * -(-len(ims) // n)), (230, 230, 230)); [o.paste(im, (i % n * w, i // n * h)) for i, im in enumerate(ims)]; o.save(path)


if __name__ == '__main__':
    if sys.argv[1] == 'pose': pose()
    elif sys.argv[1] == 'sim': sim()
    elif sys.argv[1] == 'black': black(*sys.argv[2:])
