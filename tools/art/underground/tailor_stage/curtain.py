"""白幕：一整块布，挂在横杆的滑轮上，半腰一根绑带把它兜到台口外头去。松开绑带，滑轮一个拉着一个往台中央走，褶子自己散开；收回去是倒过来。
两边一样，左边照镜子。这儿算的是右边（X 从台中央往外）。
用法：curtain.py [几厘米一个点]     存 WORK/cloth/幕.npz"""
import math, os, pickle, sys, time, numpy as np
from scipy import ndimage as ni
import plan as p, cloth
from kit import ss
A = p.A
WIDE, TALL, RAIL = 15.6, 13.31, 13.35          # 布有多宽多长、横杆多高：靠里的下摆离台面一指，拖着地就荡不到台中央
TRAIN = .40          # 靠外那头再长出多少，拖在台面上
PLEATS, OUT, END = 60, 2.62, 9.35          # 几个褶；收着的时候最里头那个滑轮在哪；最外头那个在哪
TIE = A(6.5, 4.45, 6.05)          # 绑带停在哪
HELD = .68          # 从里往外这么些布兜进绑带，再往外的直直垂着
TWIST = .8          # 收的时候那一把顺手拧过去多少弧度：打头那条平边让开一点，露出后头一道道斜着跌下来的褶
FPS, EVERY = 60, 6          # 一秒推几格，每几格存一格


def rail(x):
    """横杆在纵深哪儿：当中从弦轮和裙A 的纱之间过去，两头退到黑幕后面。"""
    return 3.15 + 1.35 * ss(4.2, 6.4, x)
def fold(ratio, q=2048):
    """一个褶弯成波浪，布长是占地的 ratio 倍，要弯多深（按占地算）；连同顺着布走几成时横着走了几成、偏了多少。"""
    a, b = 0.0, 3.0; t = np.linspace(0, 1, q)
    for _ in range(40):
        c = (a + b) / 2; l = np.trapezoid(np.sqrt(1 + (c * 2 * np.pi * np.cos(2 * np.pi * t)) ** 2), t); a, b = (c, b) if l < ratio else (a, c)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(t), np.diff(c * np.sin(2 * np.pi * t))))]; return s / s[-1], t, c * np.sin(2 * np.pi * t)
_tab = [(r, *fold(r)) for r in np.linspace(1.02, 4.2, 60)]
class Rail:
    """顶上一行：每个点在第几个褶、褶里几成。滑轮在每个褶的开头，沿着横杆走。"""
    def __init__(s, m, seed=4):
        g = np.random.default_rng(seed); w = 1 + .16 * (g.random(PLEATS) * 2 - 1); s.w = w / w.sum(); s.edge = np.r_[0, np.cumsum(s.w)]; u = np.linspace(0, 1, m); s.k = np.clip(np.searchsorted(s.edge, u, 'right') - 1, 0, PLEATS - 1); s.f = (u - s.edge[s.k]) / s.w[s.k]; s.long = s.w * WIDE
        x = np.linspace(-.5, END + .5, 2000); y = rail(x); s.C = np.stack([x, y], 1); s.S = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; T = np.gradient(s.C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; s.N = np.stack([-T[:, 1], T[:, 0]], 1); s.a, s.b = np.interp([0, END], x, s.S); s.o = np.interp(OUT, x, s.S)
    def at(s, lead):
        """lead：最里头的滑轮，0 收着、1 到台中央。后头的一个个让它拽着走。"""
        lead = s.o + (s.a - s.o) * lead; op, cl = s.o + (s.b - s.o) * s.edge, lead + (s.b - s.a) * s.edge; K_ = np.minimum(op, cl); o = np.empty((len(s.k), 3)); R = np.array([q[0] for q in _tab]); S = np.empty(len(s.k)); Y = np.empty(len(s.k))
        for j in range(PLEATS): m = s.k == j; w = K_[j + 1] - K_[j]; _, a, t, y = _tab[int(np.argmin(np.abs(R - s.long[j] / w)))]; S[m] = K_[j] + np.interp(s.f[m], a, t) * w; Y[m] = np.interp(s.f[m], a, y) * w
        for i in (0, 1): o[:, i] = np.interp(S, s.S, s.C[:, i]) + Y * np.interp(S, s.S, s.N[:, i])
        o[:, 2] = RAIL; return o
def fields(cell=.15):
    """前后不许过的两张高度图（两边的都算上，左边照镜子）：前头是黑幕、几兜、裙A 的纱，后头是吊着的裙子、弦轮。"""
    P = {q['名']: q for q in pickle.load(open(f'{p.WORK}/光.pkl', 'rb'))['P']}; nx, nz = int(11 / cell) + 1, int(15 / cell) + 1; lo, hi = np.full((nz, nx), 2.75), np.full((nz, nx), 6.1)
    for n, q in P.items():
        front = n.startswith(('黑幕', '兜_', '肩_', '裙A')) and n != '兜_右后'; back = n.startswith(('裙', '轮', '件_盒皮', '件_盒芯', '后幕', '侧幕', '兜_右后')) and not n.startswith('裙A')
        if not (front or back): continue
        V = q['V']; T = V[q['F']]; V = np.vstack([V, T.mean(1), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 0] + T[:, 2]) / 2]); i, j = np.clip((np.abs(V[:, 0]) / cell).round().astype(int), 0, nx - 1), np.clip((V[:, 2] / cell).round().astype(int), 0, nz - 1); np.maximum.at(lo, (j, i), V[:, 1] + .08) if front else np.minimum.at(hi, (j, i), V[:, 1] - .08)
    lo = ni.gaussian_filter(ni.grey_dilation(lo, (3, 3)), .8); hi = ni.gaussian_filter(ni.grey_erosion(hi, (3, 3)), .8); mid = (lo + hi) / 2; bad = hi - lo < .12; return np.where(bad, mid - .06, lo), np.where(bad, mid + .06, hi), cell


def cord(u):
    """绑带是一根穿在布上的绳子，斜着从里边低处穿到外边高处。第 u 成那一列，绳子在横杆往下多长的地方：收好了正好够得着绑带，越靠里越松，坠出一兜。"""
    x = OUT + (END - OUT) * u; d = np.sqrt((x - TIE[0]) ** 2 + (rail(x) - TIE[1]) ** 2 + (RAIL - TIE[2]) ** 2); return d * (1.015 + .20 * np.clip(1 - u / HELD, 0, 1) ** 1.3)
def ring(q, thick):
    """绳子收到几成（0 到 1）：勒住的那一把布在哪、多粗。顺着绳子那条线从台中央往外走，一路把布捎上，最后停在 TIE。"""
    u = HELD * q; e = ss(.55, 1, q); at = A(END * u + .15, rail(END * u) + .1, RAIL - cord(u)) * (1 - e) + TIE * e; b = math.sqrt(1.5 * max(u, .03) * WIDE * thick * .45 / math.pi / .85); return A(*at, .85 * b, b)
BEND = 1.5e-6
def run(step=.042, every=EVERY):
    """返回 (布, {段: [(第几秒, 网)…]})。收一遍、放一遍，再收再放；只留后一遍的，这样收完的样子正好就是接着放的样子。"""
    t0 = time.time(); m = int(WIDE / step) + 1; step = WIDE / (m - 1); n = int(TALL / step / 1.3) + 1; u = np.linspace(0, 1, m); long = TALL + TRAIN * ss(.5, .85, u); R = Rail(m); top = R.at(1.0); r = np.arange(n)[:, None]; down = r * long / (n - 1); X = np.zeros((n, m, 3)); y0 = rail(top[:, 0]); X[..., 0], X[..., 1] = top[:, 0], y0 + (top[:, 1] - y0) * (1 - .25 * r / n); X[..., 2] = RAIL - down; low = X[..., 2] < .02; X[..., 1] += np.where(low, .5 * (.02 - X[..., 2]), 0); X[..., 2] = np.maximum(X[..., 2], .02)
    thick = step * .82; home = np.stack([np.broadcast_to(u * WIDE, (n, m)), 0 * down, down], -1); c = cloth.Cloth([cloth.Panel(X, home=home, bend=BEND, shear=2e-7)], thick=thick, reach=thick * 1.6, wall=.0, band=.5, bite=.3, grip=.2, subs=round(14 * (.12 / step) ** .7)); lo, hi, cell = fields(); c.walls(lo, hi, 0, 0, cell); c.hold(np.arange(m), top); c.cord = cloth.f32((down - cord(u)).ravel()); c.when = cloth.f32(np.broadcast_to(np.where(u < HELD, u / HELD * .97, 1e9), (n, m)).ravel()); clip = {}; say = lambda k: print(k, round(time.time() - t0, 1), 's', flush=True)
    def gather(name, T=3.2, rest=2.6):
        o = [(0.0, c.grid())]
        for i in range(int((T + rest) * FPS)):
            t = (i + 1) / FPS; q = float(ss(0, 1, min(t / T, 1))); c.set.now = q; c.set.twist = TWIST * (.4 * T < t < T) / (.6 * T); c.set.slip = 1.0 + 1.2 * ss(T - .3, T + 1, t); c.go(R.at(1 - ss(.12, 1.06, t / T)), ring(q, thick))
            if (i + 1) % every == 0: o.append((t, c.grid()))
        c.set.twist = 0; clip[name] = o; say(name)
    def release(name, T=2.8, rest=3.8):
        o = [(0.0, c.grid())]; end = ring(1, thick)
        for i in range(int((T + rest) * FPS)):            # 刚松开那会儿让布能穿过自己，免得兜成一团的地方打了结解不开；散开了再慢慢管起来
            t = (i + 1) / FPS; q = end.copy(); q[3:] *= 1 + 9 * max(t - .02, 0) ** 1.3; c.set.grip = .2 * max(1 - t / .2, 0); c.set.slip = .3 + 1.9 * ss(4.6, 6.2, t); c.set.rub = .15 + .35 * ss(5, 6, t); c.set.thick = thick * (1 - ss(.1, .5, t) + ss(2.4, 4.0, t)); c.go(R.at(ss(.15, .15 + T, t)), q if t < .4 else None)
            if (i + 1) % every == 0: o.append((t, c.grid()))
        c.set.grip = .2; clip[name] = o; say(name)
    c.set.slip = 2.5
    for i in range(80): c.go()
    say('垂好'); gather('头一遍收'); release('头一遍放'); gather('收'); release('放'); return c, {k: clip[k] for k in ('放', '收')}


if __name__ == '__main__':
    step = float(sys.argv[1]) / 100 if len(sys.argv) > 1 else .042; c, clip = run(step); names = [f'{k}{t:.2f}' for k, o in clip.items() for t, _ in o]; np.savez(sys.argv[2] if len(sys.argv) > 2 else f'{cloth.HOME}/幕.npz', 名=np.array(names), P=np.array([g for o in clip.values() for _, g in o], np.float32), 面=c.P[0].tris(), 步=step, 长=c.P[0].home[..., 2])
