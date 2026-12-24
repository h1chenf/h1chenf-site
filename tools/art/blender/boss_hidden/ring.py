"""背后那圈线环：照 hidden_05_vfx_360_parry_ring 那张单图的拧法，大小和松散劲照新设计图。
  python ring.py      结果存 pack/线环.npz 和几张贴图
四股银线拧在一起，每股四根，有几处拧松了张开口；外面绕着几根散线，断头支出来；三十来个针结，每个结上两根交叉的短针。
圆心在原点，环面朝 -Y，要转就绕 Y 轴转。贴图横着能一直接下去。"""
import numpy as np
from noise import fbm
from shell import unit
from atlas import PK, tangents
from sword import save, lin, ss, vnormals
M = 1.9/721; R0 = .73/M*(1-.028)          # 环的半径：外径 1.46 米
CM = .01/M
def tube(P, r, sides=3, closed=False, up=None, ph=0., u=(0, 1), v=(0, 1)):
    """沿 P 走的一根线；closed 首尾相接。返回 点、法线、uv、面。"""
    P = np.asarray(P, float); n = len(P); T = unit(np.roll(P, -1, 0)-np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); up = np.array([0, 1., 0]) if up is None else up; B = unit(np.cross(T, up)+1e-9); U = np.cross(B, T); i = np.r_[np.arange(n), 0] if closed else np.arange(n); m = len(i); a = np.arange(sides+1)/sides*2*np.pi+ph; O = B[i][:, None]*np.cos(a)[None, :, None]+U[i][:, None]*np.sin(a)[None, :, None]; r = np.broadcast_to(np.asarray(r, float), (n,))[i]; V = P[i][:, None]+O*r[:, None, None]; uv = np.stack(np.broadcast_arrays((u[0]+(u[1]-u[0])*np.arange(m)/(m-1))[:, None], (v[0]+(v[1]-v[0])*np.arange(sides+1)/sides)[None]), -1); k = sides+1; a, b = np.meshgrid(np.arange(m-1), np.arange(sides), indexing='ij'); q = (a*k+b).ravel(); F = np.vstack([np.stack([q, q+1, q+k+1], 1), np.stack([q, q+k+1, q+k], 1)]); V = V.reshape(-1, 3); N = O.reshape(-1, 3); f = V[F]; g = (np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0])*N[F].mean(1)).sum(1); return V, N, uv.reshape(-1, 2), np.where((g < 0)[:, None], F[:, ::-1], F)
def around(t, rad, ph):
    """环上角度 t，离线束中心 rad、绕着它转到 ph 的点。"""
    c, s = np.sin(t), np.cos(t); d = rad*np.cos(ph); return np.stack([(R0+d)*c, rad*np.sin(ph), (R0+d)*s], -1)
def loose(t, seed):
    """哪几段拧松了（0..1），绕一圈接得上。"""
    return ss(fbm((np.sin(t)*3).astype(np.float32), (np.cos(t)*3+seed*7.3).astype(np.float32), 1.15, 60+seed, 3, .5), .05, .75)
def build(seed=3):
    r = np.random.default_rng(seed); L = []; add = lambda *a: L.append(a); n = 72; t = np.arange(n)/n*2*np.pi
    for s in range(4):
        q = 2*np.pi*s/4+5*t+.35*np.sin(3*t+s*1.7); lo = loose(t, s); rs = CM*(1.05+.95*lo)
        c = around(t, rs, q); k = 6+s % 2*2
        for w in range(4): p = 2*np.pi*w/4+k*t*(1 if s % 2 else -1)+r.uniform(0, 6.28); rw = CM*(.42+.28*loose(t, 5+s*4+w)); P = c+around(t, rw, p)-around(t, 0*t, p); add(*tube(P, .175*CM, 3, True, ph=r.uniform(0, 6), u=(r.random(), 14+round(r.random())), v=(0, .5)))
    for k in range(5):      # 散线：松松地绕，离得远，两头断在外面
        a0 = r.uniform(0, 2*np.pi); ln = r.uniform(3.2, 5.6); m = int(ln*12); a = a0+np.linspace(0, ln, m); e = np.linspace(0, 1, m); far = 1.9+1.5*np.abs(fbm((a*4).astype(np.float32), 0*a.astype(np.float32)+k, 3.2, 80+k, 3))+4.2*(np.clip((e-.93)/.07, 0, 1)**1.5+np.clip((.07-e)/.07, 0, 1)**1.5); P = around(a, CM*far, r.uniform(0, 6.28)+a*r.uniform(2.2, 4.4)*r.choice([-1, 1])); add(*tube(P, .12*CM*np.minimum(1, np.minimum(e, 1-e)*30+.25), 3, u=(0, ln*2), v=(0, .5)))
    for k in range(14):      # 断头：从线束里支出来的短线
        a0 = r.uniform(0, 2*np.pi); d = r.choice([-1, 1]); e = np.linspace(0, 1, 7); q = r.uniform(0, 6.28); P = around(a0+d*e*r.uniform(.05, .13), CM*(1.2+e**1.6*r.uniform(2.4, 5.2)), q+d*e*r.uniform(-.6, .6)); add(*tube(P, .12*CM*(1-.7*e), 3, u=(0, 1.2), v=(0, .5)))
    A = np.array([5.5, 13, 29, 42, 48, 58, 66, 78, 85, 93, 100, 108, 116, 124, 133, 145, 153, 171, 180, 188, 199, 206, 217, 231, 244, 252, 262, 270, 279, 288, 297, 304, 313, 327, 339, 351]); A = np.radians(A+r.normal(0, 1.5, len(A)))
    for a in A:      # 针结：细线勒两圈，两根短针交叉着穿过去
        b = np.arange(9)/8*2*np.pi*1.5; big = r.uniform(.75, 1.15); C = around(np.array([a]), np.zeros(1), np.zeros(1))[0]; er = np.array([np.sin(a), 0, np.cos(a)]); et = np.array([np.cos(a), 0, -np.sin(a)]); ey = np.array([0, 1., 0]); tb = lambda s_: C+(er*np.cos(b)[:, None]+ey*np.sin(b)[:, None])*CM*(2.0+.3*loose(np.array([a]), 0)[0])+et*((b/b[-1]-.5)*CM*1.1*s_)[:, None]; add(*tube(tb(1), .15*CM, 3, up=et, u=(0, 1.5), v=(0, .5)))
        for j in range(2):
            d = unit((er*r.choice([-1, 1])+ey*r.normal(0, .45)+et*(.42*(-1)**j+r.normal(0, .15)))[None])[0]; l = CM*big*r.uniform(3.6, 5.6)*np.array([1, r.uniform(.55, .95)]); e = np.array([-1, -.12, .12, 1.]); P = C+d*np.where(e < 0, e*l[1], e*l[0])[:, None]+ey*CM*.5*(-1)**j; add(*tube(P, np.array([.02, .24, .24, .02])*CM, 3, up=et, u=(0, 1), v=(.5, 1)))
    o = np.r_[0, np.cumsum([len(x[0]) for x in L])]; return np.vstack([x[0] for x in L]), np.vstack([x[1] for x in L]), np.vstack([x[3]+k for x, k in zip(L, o)]), np.vstack([x[2] for x in L])
def paint(w=512, h=64):
    """上半：线，几根细丝拧着；下半：针，横着有磨痕。横着首尾相接。"""
    y, x = np.mgrid[:h, :w].astype(np.float32); u, v = (x+.5)/w, (y+.5)/h; up = v < .5; per = lambda sz, sd, ky=1.: (lambda a, b, t: a*(1-t)+b*t)(fbm(x, y*ky, sz, sd, 3), fbm(x-w, y*ky, sz, sd, 3), ss(u, .7, 1)); tw = (u*22+v*4) % 1; H = np.where(up, np.sqrt(np.clip(np.minimum(tw, 1-tw)*2, 0, 1)), .55+.25*per(3., 5, .3)); n = per(26., 6, 2.); a = np.where(up[..., None], lin(206, 207, 211)*(.55+.52*H+.14*n)[..., None], lin(212, 214, 218)*(.86+.22*per(5., 7, .4)+.12*n)[..., None]); gx, gy = np.gradient(H, axis=1)*2.2*up, np.gradient(H, axis=0)*2.2*up; N = unit(np.stack([-gx, gy, np.ones_like(gx)], -1)); orm = np.stack([.6+.4*H, np.where(up, .46, .34)+.08*n, np.where(up, .35, .6)+0*n], -1); hot = np.clip(.34+.75*n, .06, 1)*np.where(up, .55+.45*H, .25); E = hot[..., None]*np.array([1., .93, .82], np.float32); return np.clip(a, .004, 1).astype(np.float32), N.astype(np.float32), np.clip(orm, 0, 1).astype(np.float32), E.astype(np.float32)
if __name__ == '__main__':
    V, N, F, uv = build(); save(PK+'线环', V, N, F, uv, np.full(len(F), '线环'), *paint()); print('线环', len(F), '面  外径 %.2f 米  厚 %.3f 米' % (np.ptp(V[:, 0])*M, np.ptp(V[:, 1])*M))
