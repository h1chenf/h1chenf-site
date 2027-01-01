"""稻茬、枯草茬、搭在石头沿上的水草：一根一根的细杆，不进形状函数。形状函数里做几毫米粗的杆子，减完面就成了一颗颗小尖锥。
件的 .cpp 里给一张表 stubs（每丛一行：x、y、z、一把多粗、多高、往外歪多少、往哪边歪、种子），make.py 烘完了在这里长出杆子，
贴图上找一块空着的长方块画上秸秆的皮。sets/ 里那一件写 straw=True。"""
import ctypes as C
import numpy as np


def room(mask, high, wide):
    """贴图上空着的地方里找一块 high×wide 的（像素），找不到就一点点改小"""
    H, W = mask.shape
    while high > 20:
        s = np.pad(np.cumsum(np.cumsum(mask.astype(np.int64), 0), 1), ((1, 0), (1, 0)))
        full = s[high:, wide:] - s[:-high, wide:] - s[high:, :-wide] + s[:-high, :-wide]
        y, x = np.unravel_index(np.argmin(full), full.shape)
        if full[y, x] == 0:
            return int(y), int(x), high, wide
        high, wide = int(high * 0.9), max(int(wide * 0.94), 10)
    raise SystemExit('贴图上找不到放秸秆的空地方')


def rnd(seed):
    return np.random.default_rng(int(seed) * 7919 + 13)


def grow(rows, box):
    """rows 一行一丛；box = 贴图上那一块（0 到 1 的 x0、y0、x1、y1，y0 是梢、y1 是根）。返回 dict(v, n, t, uv, f)"""
    V, N, T, U, F = [], [], [], [], []
    base = 0
    x0, y0, x1, y1 = box
    for r in rows:
        g = rnd(r[7]); at, fat, tall, lean, way = np.array(r[:3], float), r[3], r[4], r[5], r[6]
        gone = g.random()                                                        # 烂得只剩一两根的、还齐整的
        count = int(2.5 + 6.5 * (1 - gone) ** 0.8)
        for k in range(count):
            a, q = 6.283 * g.random(), np.sqrt(g.random())
            foot = at + fat * q * 0.9 * np.array([np.cos(a), 0, np.sin(a)])
            out = np.array([np.cos(a), 0, np.sin(a)]) * (0.10 + 0.42 * q) + lean * np.array([np.cos(way), 0, np.sin(way)]) + 0.10 * g.normal(size=3) * [1, 0, 1]
            long = tall * (0.62 + 0.50 * g.random()) * (0.55 if g.random() < 0.18 else 1.0)
            up = np.array([0, 1.0, 0]) + out; up /= np.linalg.norm(up)
            bent = g.random() < 0.20                                             # 折了，搭到水里去
            pts = [foot - up * 0.05, foot + up * long * (0.55 if bent else 1.0)]
            if bent:
                side = out / max(np.linalg.norm(out), 1e-6); d = side * 0.8 + np.array([0, -0.55, 0]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * long * 0.75)
            w0 = 0.0042 + 0.0028 * g.random(); yaw = 6.283 * g.random(); lane = g.integers(0, 4)
            ring = []
            total = sum(np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)); run = 0.0
            for i, p in enumerate(pts):
                d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d = d / np.linalg.norm(d)
                e = np.cross(d, [0.3, 0.2, 1.0]); e /= np.linalg.norm(e); b = np.cross(d, e)
                if i:
                    run += np.linalg.norm(p - pts[i - 1])
                w = w0 * (1.0 - 0.30 * run / total)
                for j in range(4):                                               # 三个面，头尾那条棱拆成两份，贴图才接得上
                    c = yaw + 2.0944 * (j % 3); nn = np.cos(c) * e + np.sin(c) * b
                    V.append(p + nn * w); m = nn + 0.35 * d; N.append(m / np.linalg.norm(m)); T.append(np.r_[-np.sin(c) * e + np.cos(c) * b, 1.0])
                    U.append([x0 + (x1 - x0) * (lane + 0.10 + 0.80 * j / 3.0) / 4.0, y1 + (y0 - y1) * (0.03 + 0.94 * run / total)])
                ring.append(base); base += 4
            for i in range(len(ring) - 1):
                for j in range(3):
                    a0, b0 = ring[i] + j, ring[i + 1] + j; F += [[a0, b0, a0 + 1], [a0 + 1, b0, b0 + 1]]
            F.append([ring[-1], ring[-1] + 2, ring[-1] + 1])                     # 割断的那一头
    V, F = np.array(V, np.float32), np.array(F, np.int32)
    q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); mean = np.array(N)[F].mean(1)
    turn = np.einsum('ij,ij->i', nn, mean) < 0; F[turn] = F[turn][:, ::-1]
    return dict(v=V, n=np.array(N, np.float32), t=np.array(T, np.float32), uv=np.array(U, np.float32), f=F)


def wisp(rows, box):
    """枯草：一把十来片细叶子，各弯各的，梢子往外耷拉，有几片折断了搭在地上。一片是一条两面坡的扁带子，收成一个尖。一行跟 grow 一样，种子写成负的"""
    V, N, T, U, F = [], [], [], [], []
    base = 0
    x0, y0, x1, y1 = box
    for r in rows:
        g = rnd(-r[7]); at, fat, tall = np.array(r[:3], float), float(r[3]), float(r[4]); way = np.array([np.cos(r[6]), 0, np.sin(r[6])]) * float(r[5]); over = r[5] > 0.92          # 往外歪到这么狠的，是搭在沿口外头的一把：先拱一点，再挂下去
        for k in range(int(8 + 7 * g.random() + 150 * max(fat - 0.024, 0))):
            a, q = 6.283 * g.random(), np.sqrt(g.random()); round_ = np.array([np.cos(a), 0, np.sin(a)])
            out = round_ * (0.16 + 0.50 * q) + 1.1 * way + 0.12 * g.normal(size=3) * [1, 0, 1]; foot = at + fat * 0.85 * q * round_
            long = tall * (0.50 + 0.80 * g.random()) * (0.45 if g.random() < 0.28 else 1.0); droop = 0.15 + 1.0 * g.random() ** 1.6; torn = g.random() < 0.14
            pts = [foot - [0, 0.03, 0]]
            for u in (0.40, 0.76, 1.0):
                y = u - 0.55 * droop * u ** 3 - (1.15 * max(u - 0.42, 0) if torn else 0.0)
                pts.append(foot + out * long * (0.62 * u - 0.16 * u * u if over else 0.55 * u + 0.75 * droop * u * u) + np.array([0, long * (0.55 * u - (0.95 + 0.45 * droop) * u * u if over else max(y, 0.02)), 0]))
            w0 = 0.0024 + 0.0021 * g.random(); lane = g.integers(0, 4); turn = 0.9 * (g.random() - 0.5); total = sum(np.linalg.norm(pts[i + 1] - pts[i]) for i in range(3)); run = 0.0; ring = []
            for i, p in enumerate(pts):
                d = pts[min(i + 1, 3)] - pts[max(i - 1, 0)]; d = d / np.linalg.norm(d); e = np.cross([np.sin(turn), 0.0, np.cos(turn)], d); e /= np.linalg.norm(e) + 1e-9; b = np.cross(e, d); b *= 1.0 if b[2] + 0.4 * b[1] >= 0 else -1.0
                run += np.linalg.norm(p - pts[i - 1]) if i else 0.0
                w = w0 * (1.0 - 0.45 * run / total); last = i == 3
                for j, (c, h) in enumerate(((0.0, 0.0),) if last else ((-1.0, 0.0), (0.0, 0.6), (1.0, 0.0))):
                    V.append(p + e * c * w + b * h * w); m = 0.7 * c * e + b + np.array([0, 0.55, 0]); N.append(m / np.linalg.norm(m)); T.append(np.r_[e, 1.0])
                    U.append([x0 + (x1 - x0) * (lane + (0.5 if last else 0.12 + 0.38 * j)) / 4.0, y1 + (y0 - y1) * (0.03 + 0.94 * run / total)])
                ring.append(base); base += 1 if last else 3
            for i in range(2):
                for j in range(2):
                    a0, b0 = ring[i] + j, ring[i + 1] + j; F += [[a0, b0, a0 + 1], [a0 + 1, b0, b0 + 1]]
            F += [[ring[2], ring[3], ring[2] + 1], [ring[2] + 1, ring[3], ring[2] + 2]]
    V, F = np.array(V, np.float32), np.array(F, np.int32)
    q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); mean = np.array(N)[F].mean(1)
    turn = np.einsum('ij,ij->i', nn, mean) < 0; F[turn] = F[turn][:, ::-1]
    return dict(v=V, n=np.array(N, np.float32), t=np.array(T, np.float32), uv=np.array(U, np.float32), f=F)


def hang(rows, box):
    """搭在石头沿上往下垂的水草：一绺十来根，湿的，垂下去慢慢并到一处。一行：x、沿口多高、沿口多靠外、多宽、垂多长（负的）、往哪边飘、没用、种子"""
    V, N, T, U, F = [], [], [], [], []
    base = 0
    x0, y0, x1, y1 = box
    for r in rows:
        g = rnd(r[7]); x, top, edge, wide, tall, drift = float(r[0]), float(r[1]), float(r[2]), float(r[3]), -float(r[4]), float(r[5]); count = int(8 + 150 * wide)
        tips = np.sort(g.uniform(-0.5, 0.5, 2 + int(wide > 0.05))) * wide * 0.7                    # 并成两三绺
        for k in range(count):
            s = (k + g.random()) / count - 0.5; long = tall * (0.30 + 0.80 * g.random() ** 0.7); a = x + s * wide * 1.6; tip = x + tips[np.argmin(abs(tips - s * wide))] + 0.004 * g.normal()
            back = 0.02 + 0.10 * g.random() ** 2; off = 0.006 + 0.007 * g.random(); sway = 0.012 * g.normal(size=4)
            pts = [np.array([a + 0.5 * back * g.normal(), top + 0.001, edge - back]), np.array([a, top + 0.003 + 0.002 * g.random(), edge - 0.004])]
            for i, u in enumerate((0.10, 0.38, 0.70, 1.0)):
                pts.append(np.array([a + (tip - a) * u ** 0.8 + drift * long * u * u + sway[i] * u * long * 4, top - 0.012 - u * long, edge + off * (1 - 0.35 * u) + 0.004 * g.normal() * u]))
            w0 = 0.0024 + 0.0024 * g.random(); lane = g.integers(0, 4); ring = []; total = sum(np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)); run = 0.0
            for i, p in enumerate(pts):                                          # 一根是一条两面坡的扁带子，朝镜头那面鼓一道脊
                d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d = d / np.linalg.norm(d); e = np.cross([0.0, 0.0, 1.0], d) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0]); e /= np.linalg.norm(e); b = np.cross(e, d); b *= np.sign(b[2] + 0.5 * b[1] + 1e-9)
                if i:
                    run += np.linalg.norm(p - pts[i - 1])
                w = w0 * (1.0 - 0.75 * (run / total) ** 2)
                for j, (q, h) in enumerate(((-1.0, 0.0), (0.0, 0.7), (1.0, 0.0))):
                    V.append(p + e * q * w + b * h * w); m = 0.75 * q * e + b; N.append(m / np.linalg.norm(m)); T.append(np.r_[e, 1.0]); U.append([x0 + (x1 - x0) * (lane + 0.12 + 0.38 * j) / 4.0, y1 + (y0 - y1) * (0.03 + 0.94 * run / total)])
                ring.append(base); base += 3
            for i in range(len(ring) - 1):
                for j in range(2):
                    a0, b0 = ring[i] + j, ring[i + 1] + j; F += [[a0, b0, a0 + 1], [a0 + 1, b0, b0 + 1]]
    V, F = np.array(V, np.float32), np.array(F, np.int32)
    q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); mean = np.array(N)[F].mean(1)
    turn = np.einsum('ij,ij->i', nn, mean) < 0; F[turn] = F[turn][:, ::-1]
    return dict(v=V, n=np.array(N, np.float32), t=np.array(T, np.float32), uv=np.array(U, np.float32), f=F)


def skin(high, wide, fine, weed=False):
    """秸秆的皮：四条不一样的，根上黑、湿，往上发白、起毛。返回 (high*fine)×(wide*fine)×12"""
    H, W = high * fine, wide * fine; g = np.random.default_rng(5)
    u = 1 - (np.arange(H) + 0.5)[:, None] / H; x = (np.arange(W) + 0.5)[None] / W; lane = np.minimum((x * 4).astype(int), 3)
    streak = np.repeat(g.normal(size=(1, W)), H, 0); slow = np.interp(np.arange(H) / H * 9, np.arange(10), g.normal(size=10))[:, None]
    fleck = g.normal(size=(H // (6 * fine) + 1, W)).repeat(6 * fine, 0)[:H]
    joint = np.exp(-((u - np.array([0.34, 0.47, 0.28, 0.61])[lane]) / 0.018) ** 2)                        # 节
    tone = (0.026 + 0.150 * np.clip(u, 0, 1) ** 1.3) * np.exp(0.30 * streak + 0.18 * slow + 0.22 * fleck) * np.array([1.0, 0.72, 1.18, 0.55])[lane] * (1 - 0.55 * joint)
    if weed:                                                                     # 水草：黑绿，湿，滑
        tone = 0.040 * np.exp(0.35 * streak + 0.20 * slow + 0.18 * fleck) * np.array([1.0, 0.7, 1.35, 0.85])[lane]
    o = np.zeros((H, W, 12), np.float32); o[..., 3] = 1; o[..., 1] = 0.22 * np.tanh(np.gradient(streak, axis=1)); o[..., 1:4] /= np.linalg.norm(o[..., 1:4], axis=2, keepdims=True)
    if weed:
        o[..., 4] = 0.85; o[..., 5:8] = tone[..., None] * [0.95, 1.0, 0.72]; o[..., 8] = 0.62; o[..., 9] = 0.9; return o
    o[..., 4] = np.clip(0.30 + 1.4 * u, 0, 1); o[..., 5:8] = tone[..., None] * [1.06, 1.0, 0.86]; o[..., 8] = 0.88; o[..., 9] = np.broadcast_to(np.clip(0.75 - 1.6 * u, 0.12, 1), (H, W))
    return o


def add(shape, m, parts, size, fine, shift):
    """m = make.py 里那一件的 dict(v, n, t, uv, f)；parts 里添一块秸秆的皮"""
    fn = shape.L.stubs; fn.argtypes = [np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS'), C.c_int]; fn.restype = C.c_int
    n = fn(np.zeros(8, np.float32), 0); rows = np.zeros(n * 8, np.float32); fn(rows, n); rows = rows.reshape(n, 8)
    S = size * fine; mask = np.zeros(S * S, bool)
    for at, _ in parts:
        mask[at] = True
    small = mask.reshape(size, fine, size, fine).any((1, 3))
    y, x, h, w = room(small, 120, 44); pad = 3
    weed = rows[0, 4] < 0; o = skin(h, w, fine, weed); yy, xx = np.mgrid[y * fine:(y + h) * fine, x * fine:(x + w) * fine]
    parts.append(((yy * S + xx).ravel(), o.reshape(-1, 12)))
    g = (hang if weed else wisp if rows[0, 7] < 0 else grow)(rows, ((x + pad) / size, (y + pad) / size, (x + w - pad) / size, (y + h - pad) / size)); k = len(m['v'])
    print('    ' + ('水草' if weed else '枯草' if rows[0, 7] < 0 else '秸秆') + '：%d 丛，%d 个三角，皮画在 %d×%d 像素上' % (n, len(g['f']), h, w))
    return dict(m, v=np.concatenate([m['v'], g['v'] + np.float32(shift)]).astype(np.float32), n=np.concatenate([m['n'], g['n']]), t=np.concatenate([m['t'], g['t']]), uv=np.concatenate([m['uv'], g['uv']]), f=np.concatenate([m['f'], g['f'] + k]).astype(np.int32))
