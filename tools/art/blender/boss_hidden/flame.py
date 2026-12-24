"""火苗的动图。先在平面上真的算一遍火（热气往上冒、打卷、越往上越快越凉），再存成一格格的小图，给火片贴。
  python flame.py [输出目录]      出 火苗.jpg：4096×2048 灰图，每格 256×512，上两排是一段 32 格的火，下两排是另一段，每段首尾都接得上
灰度就是烫不烫，颜色用的时候再配（heat 的颜色表 RAMP）。火里一根根跟着卷的丝，是记下"这一格的火从左右哪儿冒上来"画出来的。"""
import os, sys, time, numpy as np, numba as nb, cv2
from scipy import fft
OUT = os.environ.get('HB_PACK', '/home/user/work/hb/pack/'); COLS, ROWS, FRAMES, CW, CH = 16, 4, 32, 256, 512
RAMP = np.array([[0, 0, 0, 0], [.12, .058, .042, .033], [.34, .265, .207, .163], [.58, .71, .61, .495], [.82, 1.265, 1.175, 1.035], [1., 1.725, 1.655, 1.52]])      # 烫 → 颜色（线性，加到底色上）：不够烫的地方薄得能看穿，只有根上和丝上发白，火才不会糊成一片
def color(h): return np.stack([np.interp(h, RAMP[:, 0], RAMP[:, i]) for i in (1, 2, 3)], -1)
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
@nb.njit(cache=True, fastmath=True, parallel=True)
def _adv(I, U, V, dt, O):
    """顺着风往回找，三次插值取数；取到的值不许超出附近几格的范围，边才利、又不会冒出假的亮边。左右、上下都是接着的。"""
    h, w = I.shape
    for y in nb.prange(h):
        for x in range(w):
            u = U[y, x]; v = V[y, x]; xm = x-.5*dt*u; ym = y-.5*dt*v; i = int(np.floor(xm)); j = int(np.floor(ym)); f = xm-i; g = ym-j; i0 = i % w; i1 = (i+1) % w; j0 = j % h; j1 = (j+1) % h
            u = (U[j0, i0]*(1-f)+U[j0, i1]*f)*(1-g)+(U[j1, i0]*(1-f)+U[j1, i1]*f)*g; v = (V[j0, i0]*(1-f)+V[j0, i1]*f)*(1-g)+(V[j1, i0]*(1-f)+V[j1, i1]*f)*g
            xs = x-dt*u; ys = y-dt*v; i = int(np.floor(xs)); j = int(np.floor(ys)); f = xs-i; g = ys-j; a = 0.; lo = 1e9; hi = -1e9
            wx = (((-.5*f+1.)*f-.5)*f, (1.5*f-2.5)*f*f+1., ((-1.5*f+2.)*f+.5)*f, (.5*f-.5)*f*f); wy = (((-.5*g+1.)*g-.5)*g, (1.5*g-2.5)*g*g+1., ((-1.5*g+2.)*g+.5)*g, (.5*g-.5)*g*g)
            for q in range(4):
                jj = (j+q-1) % h; r = 0.
                for p in range(4):
                    s = I[jj, (i+p-1) % w]; r += wx[p]*s
                    if 0 < p < 3 and 0 < q < 3: lo = min(lo, s); hi = max(hi, s)
                a += wy[q]*r
            O[y, x] = min(max(a, lo), hi)
def adv(I, U, V): O = np.empty_like(I); _adv(I, U, V, np.float32(1), O); return O
def cyc(seed, m):
    """转一圈接得上的随机曲线，m 个点，0..1。"""
    A = np.random.default_rng(seed).random(m)
    def g(q): q = (q % 1)*m; i = int(q); f = q-i; f = f*f*(3-2*f); return A[i % m]*(1-f)+A[(i+1) % m]*f
    return g
class Sim:
    """一块平面上的火，y 往上。乱风和火源每 per 步转一圈，火自己就首尾接得上。lift：四周往上的风；pull：越往上越快多少，火舌靠它抽长、抽尖。"""
    def __init__(s, k=4/3, per=160, seed=23, sd=47, buoy=.05, cool=.0095, swirl=.15, gust=1.45, gsize=90., lift=2.8, pull=1.4, drag=.012, visc=1.5, blur=.2, tongues=((-48, 24, 6), (-18, 33, 5), (17, 33, 4), (46, 24, 6)), wander=16.):
        w, h = s.w, s.h = round(240*k), round(432*k); s.k, s.per, s.buoy, s.cool, s.swirl, s.gust, s.gs, s.drag, s.tongues, s.wander, s.t = k, per, buoy*k, cool, swirl, gust, gsize*k, drag, tongues, wander*k, 0; kx, ky = np.meshgrid(fft.rfftfreq(w)*2*np.pi, fft.fftfreq(h)*2*np.pi); s.kx, s.ky = kx.astype(np.float32), ky.astype(np.float32); s.k2 = np.maximum(kx*kx+ky*ky, 1e-9).astype(np.float32)
        s.U, s.V, s.T, s.P = (np.zeros((h, w), np.float32) for _ in range(4)); y, x = np.arange(h)[:, None]/h, np.arange(w)[None]-w/2; s.wall = (np.exp(-.5*(np.clip((y-.90)/.08, 0, 1)+np.clip((.035-y)/.03, 0, 1))**2)*np.exp(-.4*np.clip((np.abs(x/w)-.40)/.08, 0, 1)**2)).astype(np.float32); l = lift*k; o = np.ones((h, w), np.float32); s.V0, s.U0 = (l*(1+pull*y)*o).astype(np.float32), (-l*pull/h*x*np.clip(1.15-np.abs(x)/(w/2), 0, 1)*o).astype(np.float32)
        s.lap, s.bl = np.exp(-s.k2*visc*k*k).astype(np.float32), np.exp(-s.k2*blur*k*k).astype(np.float32); r = np.random.default_rng(seed); s.X, s.Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); s.curve = [(cyc(sd+7*i, m), cyc(sd+7*i+3, m+1)) for i, (_, _, m) in enumerate(tongues)]; band = np.exp(-s.k2*(s.gs/6)**2)*(s.k2 > (2*np.pi/(s.gs*4))**2)
        s.wind = [f/f.std() for f in (s.inv(fft.rfft2(r.normal(size=(h, w)).astype(np.float32))*band) for _ in range(9))]
    def inv(s, F): return fft.irfft2(F, s=(s.h, s.w), workers=4).astype(np.float32)
    def source(s):
        """几条火舌的根：一会儿宽一会儿窄，左右挪；刚冒头的时候不够烫，火尖先灭，才是尖的。"""
        m = np.zeros((s.h, s.w), np.float32); q = s.t/s.per
        for (c, wd, _), (a, b) in zip(s.tongues, s.curve): p = .1+.9*np.clip(1.6*a(q)-.3, 0, 1); r = np.hypot((s.X-s.w/2-c*s.k-s.wander*(b(q)*2-1))/(wd*s.k*(.35+.65*p)), (s.Y-.075*s.h)/(.021*s.h)); m = np.maximum(m, np.clip(1.15-r, 0, 1)*np.float32(p**1.15))
        return m
    def step(s):
        d = lambda I, ax: (np.roll(I, -1, ax)-np.roll(I, 1, ax))*.5; s.T = np.maximum(s.T, s.source()); q = (s.t % s.per)/s.per*len(s.wind); i = int(q); f = q-i; psi = (np.cos(f*np.pi/2)*s.wind[i]+np.sin(f*np.pi/2)*s.wind[(i+1) % len(s.wind)])*s.gust*s.gs*.032
        hot = np.clip(s.T*2.2, 0, 1); U, V = s.U+d(psi, 0)*hot, s.V+s.buoy*s.T-d(psi, 1)*hot; W = d(V, 1)-d(U, 0); gx, gy = d(np.abs(W), 1), d(np.abs(W), 0); m = np.sqrt(gx*gx+gy*gy)+1e-4; c = s.wall*np.float32(1-s.drag); U, V = (U+s.swirl*gy/m*W)*c, (V-s.swirl*gx/m*W)*c      # 把快要抹平的小卷重新拧起来
        a, b = fft.rfft2(U.astype(np.float32), workers=4), fft.rfft2(V.astype(np.float32), workers=4); e = (s.kx*a+s.ky*b)/s.k2; U, V = s.inv((a-s.kx*e)*s.lap), s.inv((b-s.ky*e)*s.lap); X, Y = U+s.U0, V+s.V0; s.P = adv(s.P, X, Y)-X; s.P[:6] = 0; s.U, s.V = adv(U, X, Y), adv(V, X, Y)
        s.T = np.clip(s.inv(fft.rfft2(adv(s.T, X, Y), workers=4)*s.bl)-np.float32(s.cool), 0, 1)*s.wall; s.t += 1
def hash1(i, s): q = np.sin((i+s)*12.9898)*43758.5453; return q-np.floor(q)
def wave(x, s): i = np.floor(x); f = x-i; f = f*f*(3-2*f); return hash1(i, s)*(1-f)+hash1(i+1, s)*f
def heat(T, P, k):
    """一格火画成灰度：火身子 + 火苗的边 + 里头的丝，根上淡出。"""
    grad = lambda I: np.hypot(np.gradient(I, axis=1), np.gradient(I, axis=0)); X = np.arange(T.shape[1], dtype=np.float32)[None]+P; Y = np.arange(T.shape[0], dtype=np.float32)[:, None]; e = (T-.05)/((grad(T)+1e-4)*1.4+.004); E = np.exp(-np.where(e < 0, e*1.6, e*.55)**2)*ss(T, .004, .04)*(.25+.75*wave(X/(26*k)+.004*Y/k, 3.))      # 边：外侧利、里侧化开，有粗有细有断
    gap = 9.*k; d = grad(X)+1e-3; i = np.floor(X/gap); f = np.abs(X/gap-i-.5+.5*(hash1(i, 1.7)-.5))*gap/d; S = np.exp(-(f/(.95*(.7+.9*hash1(i, 5.1))))**2)*np.clip(gap/d/(3.*k), 0, 1)*(.15+.85*hash1(i, 9.3)**1.5)*ss(T, .03, .20)        # 丝：挤得太密的地方不画
    return np.clip(.34*np.maximum(E, .8*S)*(.4+.6*ss(T, 0, .2))+.36*(.55*ss(T, .02, .22)+.45*T)+.65*T*T, 0, 1)*(.05+.95*ss(Y/T.shape[0], .066, .125))
def loop(every=5, **q):
    s = Sim(per=FRAMES*every, **q); y0, x0 = round(.075*s.h)-16, (s.w-CW)//2; y, x = np.arange(CH)[:, None]/CH, np.abs((np.arange(CW)[None]+.5)/CW-.5); edge = ss(y, 1., .90)*ss(x, .5, .46)*ss(y, 0, .02); out = []
    for i in range(s.per*2):
        s.step()
        if i >= s.per and (i+1) % every == 0: out.append((heat(s.T, s.P, s.k)[y0:y0+CH, x0:x0+CW]*edge)[::-1])
    return out
if __name__ == '__main__':
    o = sys.argv[1] if len(sys.argv) > 1 else OUT; t = time.time(); F = loop(seed=23, sd=47)+loop(seed=3, sd=5); A = np.vstack([np.hstack(F[r*COLS:(r+1)*COLS]) for r in range(ROWS)]); cv2.imwrite(os.path.join(o, '火苗.jpg'), (A*255+.5).astype(np.uint8), [1, 93]); d = lambda a, b: float(np.abs(a-b).mean())
    print('火苗.jpg', A.shape, '接头和平常相邻两格的差', [(round(d(F[j], F[j+31]), 4), round(d(F[j], F[j+1]), 4)) for j in (0, 32)], f'{time.time()-t:.0f} 秒')
