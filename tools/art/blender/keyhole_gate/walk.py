"""人从左头跑到右头、镜头跟着慢慢挪的小片：看这间殿走起来有多宽。
一帧帧渲要一个多小时，所以只渲九张键图（镜头从最左到最右排开），当中的每一帧不渲：从那一帧的镜头往模型上打射线，
知道每个像素看到的是哪一点、离多远，再去左右两张键图上把那一点的颜色取回来。不闪、没有噪点，两分钟出一段。
人是游戏里的那套跑步（game/loco 的油画图），怎么接动作也照那张表。
用法：walk.py 键图 目录 [宽] [采样]              渲九张键图，1344 宽约十分钟
      walk.py 片 目录 输出.mp4                   出片
      walk.py 停 目录 某张底图.png 左|中|右 输出.png     把人贴到一张渲好的底图上（底图要是那个镜头渲的，多宽都行）"""
import json, math, multiprocessing as mp, os, pickle, subprocess, sys, numpy as np
from PIL import Image, ImageFilter
import plan as p
LOCO = os.path.join(p.HERE, '..', '..', '..', '..', 'game', 'loco'); N = 9; STOPS = np.linspace(-p.PAN, p.PAN, N); FPS = 30; SS = 2
INK, MIST, BLADE = np.array([(.030, .031, .036), (.50, .51, .53), (.045, .048, .053)])            # 墨、边上的雾色、刀比身子亮多少：和游戏的 hero_figure.gdshader 一样


# ---------- 人 ----------
class Hero:
    """按 loco.json 的表一格一格走（1/60 秒一格）。"""
    def __init__(s, x): s.J = json.load(open(f'{LOCO}/loco.json')); s.C = s.J['clips']; s.id = s.at('idle'); s.x = x; s.pages = {}
    def at(s, n): return next(c[1] for c in s.C if c[0] == n)
    def clip(s, i): return next(j for j, c in enumerate(s.C) if c[1] <= i < c[1] + c[2])
    def tick(s, run):
        j = s.J['go']['run' if run else 'idle'][s.id]
        if j >= 0 and (j & 31) >> 1 == 0: s.id = j >> 5
        c = s.clip(s.id); a, n, loop = s.C[c][1:4]; k = s.id - a + 1
        if k >= n:
            if loop: k = 0
            else: q = s.J['after'][c][2 if run else 0] >> 1; c = s.clip(q); a, n = s.C[c][1:3]; k = (q - a + 1) % n
        s.id = a + k; s.x += s.J['adv'][s.id] * 1.75 / 60
    def cell(s, i):
        """这一格的 (底色, 盖住多少, 脚底在哪)，每米 s.ppm 像素。"""
        g, x, y, w, h, ox, oy = s.J['oil']['rects'][s.J['img'][i]]
        if g not in s.pages: s.pages[g] = [Image.open(f'{LOCO}/oil_{g}{e}.png') for e in ('', '_n')]
        A, B = s.pages[g]; v = np.asarray(A.crop((x, y, x + w, y + h)).convert('L')).astype(np.float32) / 255; t = np.asarray(B.convert('RGB').resize((w, h), Image.BILINEAR, box=(x / 2, y / 2, (x + w) / 2, (y + h) / 2))).astype(np.float32) / 255; a = np.minimum(v * 4, 1); d = np.where(v < .25, v * 4, 1 + (v - .25) / .75 * 11); q = t[..., :2] * 2 - 1; q /= np.linalg.norm(q, axis=-1, keepdims=True) + 1e-4; f = np.clip(.45 + .55 * (q @ [.504, .864]), 0, 1); rim = np.clip(1 - d / 3, 0, 1) * .22 * f; return INK + (MIST - INK) * rim[..., None] + BLADE * np.clip(t[..., 2:] * 2 - 1, 0, 1), a, (ox, oy)


def paste(im, col, a, foot, at, s, flip=False, fade=None):
    """把一格人贴到图上：脚底 foot 落在 at，缩到 s 倍。"""
    h, w = a.shape; x0, y0 = int(at[0] - foot[0] * s) - 2, int(at[1] - (h - foot[1] if flip else foot[1]) * s) - 2; x1, y1 = int(x0 + w * s) + 6, int(y0 + h * s) + 6; Q = np.dstack([col * a[..., None], a]); Q = Q[::-1] if flip else Q; fy = h - foot[1] if flip else foot[1]; box = [foot[0] + (x0 - at[0]) / s, fy + (y0 - at[1]) / s, foot[0] + (x1 - at[0]) / s, fy + (y1 - at[1]) / s]; m = int(8 / s) + 2; Q = np.pad(Q, ((m, m), (m, m), (0, 0))); R = np.dstack([np.asarray(Image.fromarray(Q[..., i].astype(np.float32)).resize((x1 - x0, y1 - y0), Image.BOX if s < .5 else Image.BILINEAR, box=[b + m for b in box])) for i in range(4)])
    if fade is not None: R = R * fade(np.arange(y0, y1) - at[1])[:, None, None]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, im.shape[1]), min(y1, im.shape[0])
    if X1 > X0 and Y1 > Y0: R = R[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; im[Y0:Y1, X0:X1] = im[Y0:Y1, X0:X1] * (1 - R[..., 3:]) + R[..., :3]


def person(im, hero, i, x, dx):
    """人站在 x、画第 i 格；镜头挪了 dx。底下是冰面上的倒影，淡一点、越远越没。"""
    w = im.shape[1]; u, v = p.px(p.A(x - dx, 0, 0)) * w / p.W; s = p.PPM * w / p.W / hero.J['oil']['px_per_m']; col, a, foot = hero.cell(i); h = 1.75 * p.PPM * w / p.W
    paste(im, col * 0 + (.42, .44, .52), a, foot, (u, v), s, True, lambda y: .46 * np.clip(1 - y / (h * .8), 0, 1) * (y > -2)); paste(im, col, a, foot, (u, v), s)


# ---------- 键图之间的帧 ----------
def dirs(w, h): u, v = np.meshgrid((np.arange(w) + .5) * p.W / w, (np.arange(h) + .5) * p.H / h); return np.stack([(u - p.W / 2) / p.F, p.FWD[1] + p.UP3[1] * (p.H / 2 - v) / p.F, p.FWD[2] + p.UP3[2] * (p.H / 2 - v) / p.F], -1).reshape(-1, 3)


def world():
    import tone
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for q in pickle.load(open(tone.OUT, 'rb')).values():
        for m, x in q.meshes:
            if x in tone.AIR | {'雾底'} or not m.n: continue
            V, F = tone.tris(m); [TriangleMesh(S, tone.world(V, T).astype(np.float32), F) for T in (q.at or [None])]
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE'); return S


def far(S, D, n, dx, shape):
    """镜头挪了 dx，每个像素看到的东西离镜头平面多远（米）。n：射线方向的长，方向先归一。"""
    t = S.run(np.broadcast_to((p.CAM + [dx, 0, 0]).astype(np.float32), D.shape).copy(), D, query='DISTANCE'); return np.minimum(t, 150).reshape(shape) / n


def row(im, u):
    """每一行横着取样。im：(高, 宽, …)，u：(高, 宽) 取哪一列。"""
    w = im.shape[1]; u = np.clip(u, 0, w - 1.001); i = u.astype(np.int32); f = (u - i).astype(np.float32); y = np.arange(im.shape[0])[:, None]; f = f[..., None] if im.ndim == 3 else f; return im[y, i] * (1 - f) + im[y, i + 1] * f


def ready(d):
    """读键图、搭射线用的模型、算好每个镜头位的远近。每个像素分四份算（SS），边才不起锯齿。"""
    global KEY, DEEP, SCENE, RAY, LEN, HERO
    I = [Image.open(f'{d}/key_{i}.png').convert('RGB') for i in range(N)]; w, h = I[0].size; KEY = [np.asarray(q.resize((w, h * SS), Image.BICUBIC)).astype(np.float32) / 255 for q in I]; D = dirs(w * SS, h * SS); LEN = np.linalg.norm(D, axis=1).reshape(h * SS, w * SS).astype(np.float32); RAY = (D / LEN.reshape(-1, 1)).astype(np.float32); SCENE = world(); DEEP = [far(SCENE, RAY, LEN, q, LEN.shape).astype(np.float32) for q in STOPS]; HERO = Hero(0)


def frame(a):
    j, i, x, dx = a; H, w = KEY[0].shape[:2]; Z = far(SCENE, RAY, LEN, dx, LEN.shape).astype(np.float32); b = int(np.clip(np.searchsorted(STOPS, dx) - 1, 0, N - 2)); t = (dx - STOPS[b]) / (STOPS[1] - STOPS[0]); out, W = np.zeros((*Z.shape, 3), np.float32), np.full(Z.shape, 1e-12, np.float32); col = ((np.arange(w * SS) + .5) / SS - .5)[None].astype(np.float32); y = np.arange(H)[:, None]
    for q, k_ in ((b, 1 - t), (b + 1, t), (b - 1, 1e-3), (b + 2, 1e-3)):                                     # 平时用左右两张；都被挡住的地方再往外找一张
        if not 0 <= q < N: continue
        u = col + np.float32(p.F * w / p.W * (dx - STOPS[q])) / Z; z = DEEP[q][y, np.clip(np.round((u + .5) * SS - .5).astype(np.int32), 0, w * SS - 1)]; see = np.where((Z < z * 1.012 + .04) & (u > -1) & (u < w), 1.0, 1e-5).astype(np.float32) * max(k_, 1e-4); out += row(KEY[q], u) * see[..., None]; W += see
    out /= W[..., None]; out = out.reshape(H // SS, SS, w, SS, 3).mean((1, 3)); person(out, HERO, i, x, dx); Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{TMP}/{j:04d}.png', compress_level=1)


def film(d, out):
    """站一会儿，跑到右头，停住。镜头跟着人走过的路按比例挪，慢半拍。"""
    global TMP
    def play(stop):
        q = Hero(-p.WALK); o = []
        for t in range(stop + 95): q.tick(36 <= t < stop); o.append((q.id, q.x))
        return o
    stop = min(range(150, 420, 3), key=lambda s: abs(play(s)[-1][1] - p.WALK + .1)); P = play(stop); c, C = -p.PAN, []
    for i, x in P: c += (np.clip(x / p.WALK, -1, 1) * p.PAN - c) * .09; C.append(c)
    TMP = f'{d}/tmp'; os.makedirs(TMP, exist_ok=True); [os.remove(f'{TMP}/{f}') for f in os.listdir(TMP)]; ready(d); J = [(n, P[t][0], P[t][1], C[t]) for n, t in enumerate(range(0, len(P), 60 // FPS))]; print(len(J), '帧，人从', round(P[0][1], 1), '跑到', round(P[-1][1], 1), flush=True)
    with mp.get_context('fork').Pool(4) as pool: pool.map(frame, J, 4)
    subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{TMP}/%04d.png', '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out])


if __name__ == '__main__':
    what, d = sys.argv[1:3]
    if what == '键图':
        import scene, stage_view as v
        w = int(sys.argv[3]) if len(sys.argv) > 3 else 1344; scene.build(); [v.shot(f'{d}/key_{i}.png', scene.camera(q), w, round(w * p.H / p.W), int(sys.argv[4]) if len(sys.argv) > 4 else 6) for i, q in enumerate(STOPS)]
    elif what == '片': film(d, sys.argv[3])
    else: im = np.asarray(Image.open(sys.argv[3]).convert('RGB')).astype(np.float32) / 255; q = {'左': -1, '中': 0, '右': 1}[sys.argv[4]]; H = Hero(0); person(im, H, H.at('idle') + 40, q * p.WALK, q * p.PAN); Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[5])
