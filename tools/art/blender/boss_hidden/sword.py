"""剑：照 hidden_04_weapon_pallbearer_blade 那张单图量的。剑尖朝 -Z，剑身的宽在 X，正面朝 -Y，原点在右手握的地方。
  python sword.py      结果存 pack/剑.npz 和五张贴图（多一张自发光：缝着线的血槽、两条刃、剑尖）
正反两面是同一份，绕 Z 转半圈，共用一块贴图。数都是在单图上量的像素：x 从中线量，y 往下。"""
import os
os.environ.setdefault('NUMBA_NUM_THREADS', '4')
import numpy as np, cv2, triangle as tr
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString
import raster, noise, form
from noise import fbm
from shell import unit
from atlas import PK, tangents
PX = 721/1900*1.106*1000/(1006-10.4)          # 单图一个像素是多少单位；全长 1.106 米
MM = 721/1900                                  # 一毫米是多少单位
GY = 160.                                      # 原点：右手握在这一行
W, H = 2048, 512
EDGE = [(250, 26.9), (330, 26.6), (600, 24.2), (900, 22.4), (946, 22.), (952, 21.6), (960, 20.), (968, 18.), (976, 15.), (984, 12.), (992, 8.4), (1000, 4.4), (1006, .15)]      # 剑身：y 半宽
BEV = [(250, 15.6), (330, 15.2), (900, 13.4), (946, 13.), (956, 11.2), (966, 7.6), (975, 1.2), (1006, .05)]      # 两条棱离中线多远：到了剑尖并成一道
BOX = dict(blade=(4, 4, 2040, 196), guard=(4, 206, 552, 302), pommel=(560, 206, 206, 192), grip=(770, 206, 486, 302), collar=(1262, 206, 470, 60), ring=(1262, 270, 470, 24), wall=(1262, 298, 780, 22), wall2=(1262, 324, 516, 30), thread=(1262, 360, 96, 24))
lin = lambda *c: (np.array(c, np.float32)/255.)**2.2
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def world(x, z, y): return np.stack(np.broadcast_arrays(np.asarray(x, float)*PX, -np.asarray(z, float)*MM, (GY-np.asarray(y, float))*PX), -1)      # x、y 图上像素，z 离中面多厚（毫米，朝看的人）

# ---------- 护手、剑首：正面的高低（毫米） ----------
def sym(P): P = np.array(P, float); return np.vstack([P, (P*[-1, 1])[::-1]])
G_OUT = sym([(0, 218.5), (-21.5, 218.5), (-27.3, 222.2), (-27.9, 226.8), (-30.5, 229.4), (-35.5, 230.7), (-41.1, 231.1), (-51.1, 230.5), (-59.9, 229.4), (-67.2, 238.9), (-59.9, 248.4), (-55.5, 248.9), (-49.9, 246.9), (-41.1, 245.6), (-35, 246.4), (-29.9, 248.3), (-24, 251.4), (-18.8, 255), (-9.9, 261.7), (0, 268.6)])[:-1]; G_OUT = G_OUT[np.r_[True, np.abs(np.diff(G_OUT, axis=0)).sum(1) > 1e-6]]
PYR = np.array([(0, 209.5), (-26.6, 235), (0, 260.4), (26.6, 235)], float); LANG = np.array([(-7.6, 256), (-10.3, 270.2), (0, 284.2), (10.3, 270.2), (7.6, 256)], float)
P_OUT = sym([(0, 10.4), (-13, 24.6), (-24.9, 36.9), (-22.7, 40.8), (-19.8, 45), (-17.6, 49.2), (-16.4, 54.8), (0, 54.8)])[:-1]; P_OUT = P_OUT[np.r_[True, np.abs(np.diff(P_OUT, axis=0)).sum(1) > 1e-6]]
def curve(P, n=24): return form.spline(np.array(P, float), n)
class Plate:
    """一块画布上的浮雕：先登记各处的高低，再按画布的精细度算出来。"""
    def __init__(s, box, x0, y0, k): s.x0, s.y0, s.k = x0, y0, k; w, h = box[2:]; s.w, s.h = w, h; s.y, s.x = np.meshgrid((np.arange(h*2)+.5)/2/k+y0, (np.arange(w*2)+.5)/2/k+x0, indexing='ij'); s.H = np.full(s.x.shape, -9., np.float32); s.dark = np.zeros_like(s.H)
    def dist(s, P):
        """离轮廓多远，里面为正。"""
        q = ((np.asarray(P)-[s.x0, s.y0])*s.k*2*16).round().astype(np.int32); m = np.zeros(s.x.shape, np.uint8); cv2.fillPoly(m, [q], 1, shift=4); a = ndi.distance_transform_edt(m); b = ndi.distance_transform_edt(1-m); return ((a-b)/(2*s.k)).astype(np.float32)
    def line(s, P, wd):
        """离一条线多远（像素），粗细 wd 以内归零到一。"""
        D, _, _ = noise.lines([(np.asarray(P, float), .001)], s.x.shape, 2*s.k, (s.x0, s.y0), 9.); return np.clip(1-(np.abs(D)/wd)**2, 0, 1)
    def rib(s, P, wd, ht, m=1.): s.H += ht*s.line(P, wd)**.8*m
    def put(s, m, h): s.H = np.where(m, np.maximum(s.H, h), s.H)
    def small(s, I): return cv2.resize(I, (s.w, s.h), interpolation=cv2.INTER_AREA)
def rim(D, wd, top, floor, bev=.9, soft=.8): return floor+(top-floor)*(1-ss(D, wd, wd+soft))-(top-floor)*.55*(1-ss(D, 0, bev))
def guard_h(x, y, D, Dp, Dl):
    """护手正面有多厚（毫米）：一圈亮边、陷下去的板、正中的四面锥、压在剑身上的舌头。x、y 像素；D、Dp、Dl 是离三个轮廓多远。"""
    a = np.abs(x); mid = np.exp(-(a/17.)**2); base = rim(D, 2.5, 6.+3.2*mid, 4.3+2.4*mid); q = np.maximum(a/26.6+np.abs(y-235)/25.4, 0); p = 13.8-5.4*np.clip(q, 0, 1)+6.4*np.clip((235-y)/25.4, 0, 1); rr = np.clip((q-.84)/.06, 0, 1); p = p-1.5*(1-rr)*(1-np.clip(1.6-a/1.1, 0, 1)*(1-.0*a))*(1-np.clip(1.6-np.abs(y-235)/1.0, 0, 1)); p = p-.8*ss(q, .955, 1.)
    l = 5.9-1.5*np.clip(a/10.3, 0, 1)-.9*ss(Dl, 1.9, 2.7)*(1-np.clip(1.7-a/.9, 0, 1)); return np.where(Dp > 0, np.maximum(p, base), np.where(D > 0, base, np.where(Dl > 0, l, 0.)))
def guard_plate():
    s = Plate(BOX['guard'], -69., 209.3, 4.); D, Dp, Dl = s.dist(G_OUT), s.dist(PYR), s.dist(LANG); s.H = guard_h(s.x, s.y, D, Dp, Dl).astype(np.float32); s.D = np.maximum(np.maximum(D, Dp), Dl); s.f = lambda P: guard_h(P[:, 0], P[:, 1], *[sd_poly(P, o) for o in (G_OUT, PYR, LANG)])
    up = (Dp > 1.) & (s.y < 234); lo = (Dp > 1.) & (s.y > 236)
    for e in (-1, 1):
        s.rib(curve([(e*2.4, 219.5), (e*7.5, 224.5), (e*9.5, 230), (e*6.5, 232.4), (e*2.4, 232.4)]), .75, .75, up); s.rib(curve([(e*8.5, 226.4), (e*11.8, 229.6), (e*15.5, 232.3)]), .6, .55, up); s.rib(curve([(e*5.6, 227), (e*4.2, 229), (e*6.2, 230.6)], 12), .55, .5, up)
        s.rib(curve([(e*7., 236.6), (e*3.4, 240.4), (e*1., 243.6)]), .8, .8, lo); s.rib(curve([(e*10.6, 240.), (e*9.6, 246), (e*5.2, 251.6), (0, 256.8)]), .8, .8, lo); s.rib(curve([(e*6.6, 240.5), (e*6.2, 246.5), (e*3.4, 251)]), .55, .45, lo)
        pan = (D > 2.6) & (Dp < -.6); s.rib(curve([(e*31, 235.6), (e*43, 237.2), (e*55, 236.6)]), .55, .35, pan); s.rib(curve([(e*33, 241.6), (e*44, 240.6), (e*54, 241.4)]), .55, .35, pan); s.rib(curve([(e*57.4, 234.6), (e*61.4, 238.8), (e*57.4, 243.6)]), .7, .55, pan); s.rib(curve([(e*18, 246.6), (e*11.5, 253.5), (e*5, 258.6)]), .7, .6, pan)
    return s
def pommel_h(x, y, D): f = 4.*np.clip((y-37)/17.8, 0, 1)**1.3; return rim(D, 4.6, 8.2, 5.6, 1.1, 1.)+f
def pommel_plate():
    s = Plate(BOX['pommel'], -25.6, 9.6, 4.); D = s.dist(P_OUT); s.H = pommel_h(s.x, s.y, D).astype(np.float32); s.D = D; s.f = lambda P: pommel_h(P[:, 0], P[:, 1], sd_poly(P, P_OUT)); pan = D > 4.4; s.H -= .7*np.exp(-((D-2.4)/.45)**2)      # 边框上一道细槽
    s.rib([(0, 17), (.2, 53.5)], 1.25, 2., pan); [s.rib(curve(c), 1., 1.7, pan) for c in ([(0, 40.5), (4, 43.6), (8, 41.6), (12.2, 36.6)], [(0, 40.5), (-4.6, 43.4), (-10, 39.8), (-16, 37.2)])]; [s.rib(c, .8, 1.3, pan) for c in ([(-4.6, 43.4), (-5.6, 47.6)], [(4.6, 44.4), (7.6, 51.6)], [(-16.6, 38), (-10.6, 52.6)], [(15.8, 38.4), (10., 52.8)], [(2.6, 45), (3.6, 50.5)])]; s.H += 1.3*np.clip(1-((s.x-12.2)**2+(s.y-36.4)**2)/2.2, 0, 1)*pan; return s
def sd_poly(P, O):
    """点到多边形的距离，里面为正。"""
    A, B = O, np.roll(O, -1, 0); d = B-A; t = np.clip(((P[:, None]-A)*d).sum(2)/(d*d).sum(1), 0, 1); r = np.linalg.norm(P[:, None]-A-t[..., None]*d, axis=2).min(1); c = (A[:, 1] > P[:, 1:2]) != (B[:, 1] > P[:, 1:2]); xx = A[:, 0]+(P[:, 1:2]-A[:, 1])/np.where(d[:, 1] == 0, 1e-9, d[:, 1])*d[:, 0]; return np.where((c & (P[:, :1] < xx)).sum(1) % 2 == 1, r, -r)

# ---------- 网格 ----------
class Mesh:
    """一块块往里加；uv 是画布像素。half=True 的加两份，第二份绕 Z 转半圈。"""
    def __init__(s): s.V, s.F, s.U, s.pc, s.n = [], [], [], [], 0; s.N = []
    def add(s, name, V, F, U, N=None, half=True, keep=None):
        V, F, U = np.asarray(V, float), np.asarray(F, np.int64), np.asarray(U, float); g = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); F = F[np.linalg.norm(g, axis=1) > 1e-7]; N = vnormals(V, F) if N is None else N
        for r in (1, -1) if half else (1,): k = np.array([r, r, 1.]); s.V.append(V*k); s.N.append(N*k); s.F.append(F+s.n); s.U.append(U); s.pc += [name]*len(F); s.n += len(V)
    def done(s): return np.vstack(s.V), unit(np.vstack(s.N)), np.vstack(s.F), np.vstack(s.U), np.array(s.pc)
def vnormals(V, F):
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3):
        for q in range(3): N[:, q] += np.bincount(F[:, k], n[:, q], len(V))
    return unit(N)
def flip(V, F, d):
    """绕向要朝外：d 是大概朝外的方向（一个向量，或每点一个）。"""
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); d = np.broadcast_to(d, V.shape)[F].mean(1); return np.where(((n*d).sum(1) < 0)[:, None], F[:, ::-1], F)
def relief(m, name, s, box, outline, h, inner=(), side=2., lines=(), step=5., wall=None, base=0.):
    """浮雕件：轮廓、往里收的几圈、几条棱都当约束去剖分，点的高低按 h 取；四边立一圈墙接到中面。"""
    P = Polygon(outline); segs = []; pts = []
    def add(L, closed):
        L = np.asarray(L, float); q = []; n = len(L)
        for i in range(n if closed else n-1): a, b = L[i], L[(i+1) % n]; k = max(1, int(np.ceil(np.hypot(*(b-a))/step))); q += [a+(b-a)*t/k for t in range(k)]
        if not closed: q.append(L[-1])
        o = len(pts); pts.extend(q); k = len(q); segs.extend([(o+i, o+(i+1) % k) for i in range(k if closed else k-1)]); return o, k
    o0, k0 = add(outline, True)
    for d in inner:
        q = P.buffer(-d, join_style=2, mitre_limit=2.)
        for g in getattr(q, 'geoms', [q]):
            if g.area > 1: add(np.array(g.simplify(.12).exterior.coords)[:-1], True)
    for L in lines: add(L, False)
    q = np.array(pts); u, inv = np.unique(np.round(q, 3), axis=0, return_inverse=True); inv = inv.ravel(); sg = np.array([(inv[a], inv[b]) for a, b in segs if inv[a] != inv[b]]); t = tr.triangulate(dict(vertices=u, segments=sg), 'pq12'); p, F = t['vertices'], t['triangles'].astype(np.int64); z = h(p); on = sd_poly(p, outline) < 1e-3; z = np.where(on, side, z); V = world(p[:, 0], z, p[:, 1]); F = flip(V, F, [0, -1., 0]); U = (p-[s.x0, s.y0])*s.k+box[:2]; m.add(name, V, F, U)
    # 墙：一圈，宽到中面
    b = p[on]; O = q[o0:o0+k0]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([O, O[:1]]), axis=0).T))]; O2 = np.vstack([O, O[:1]]); n = len(O2); c = O.mean(0); Va = world(O2[:, 0], side+0*l, O2[:, 1]); Vb = world(O2[:, 0], base+0*l, O2[:, 1]); wb = wall or (*box[:2], 0, 0)
    ua = np.stack([wb[0]+2+l/l[-1]*(wb[2]-4), wb[1]+1.5+0*l], 1) if wall else (O2-[s.x0, s.y0])*s.k+box[:2]; ub = ua+[0, wb[3]-3] if wall else ua+(c-O2)/np.maximum(np.hypot(*(c-O2).T), 1)[:, None]*3.; i = np.arange(n-1)
    A, B = O, np.roll(O, -1, 0); a2 = np.sum(A[:, 0]*B[:, 1]-B[:, 0]*A[:, 1]); e = unit(B-A); en = np.stack([e[:, 1], -e[:, 0]], 1)*np.sign(a2); pv = np.roll(en, 1, 0); sm_ = (en*pv).sum(1) > .55; nv = np.where(sm_[:, None], unit(en+pv), en); nw = np.where(np.roll(sm_, -1)[:, None], np.roll(nv, -1, 0), en)      # 拐得急的地方断开法线
    VV = np.vstack([Va[i], Va[i+1], Vb[i+1], Vb[i]]); UU = np.vstack([ua[i], ua[i+1], ub[i+1], ub[i]]); w3 = lambda v: np.stack([v[:, 0], 0*v[:, 0], -v[:, 1]], 1); NN = np.vstack([w3(nv), w3(nw), w3(nw), w3(nv)]); k = n-1; F = np.vstack([np.stack([i, i+k, i+2*k], 1), np.stack([i, i+2*k, i+3*k], 1)]); m.add(name, VV, flip(VV, F, NN), UU, NN)
def loft(m, name, rows, box, n=28, half=True, p=2.4, swap=False, lip=()):
    """椭圆截面的一段。rows: (y, 半宽 px, 半厚 毫米)。half：只铺半圈，另半圈转过去。lip：在哪几行断开法线。"""
    R = np.array(rows, float); a = np.linspace(-np.pi/2, np.pi/2, n//2+1) if half else np.linspace(-np.pi, np.pi, n+1); sx, cy = np.sin(a), np.cos(a); q = 2/p; ex, ey = np.sign(sx)*np.abs(sx)**q, np.sign(cy)*np.abs(cy)**q; G = world(R[:, 1:2]*ex, R[:, 2:3]*ey, R[:, :1]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[len(G)//2], axis=0), axis=1))]; l /= l[-1]; v = np.r_[0, np.cumsum(np.hypot(np.diff(R[:, 0])*PX, np.diff(R[:, 2])*MM))]; v /= v[-1]; nu = np.stack([ex*np.abs(ex)**(p-2)/R[:, 1:2]/PX, -ey*np.abs(ey)**(p-2)/R[:, 2:3]/MM], -1)
    dz = np.gradient(R[:, 1])*PX/np.maximum(-np.gradient(R[:, 0])*PX*-1, 1e-6); N = unit(np.concatenate([unit(nu), np.repeat(dz[:, None, None], len(a), 1)], -1)); U = np.stack(np.broadcast_arrays(l[None], v[:, None]), -1); U = U[..., ::-1] if swap else U; U = np.array(box[:2])+2+U*(np.array(box[2:])-4); c = len(a); cuts = [0, *lip, len(R)-1]
    for r0, r1 in zip(cuts[:-1], cuts[1:]):
        g, u, nn = G[r0:r1+1], U[r0:r1+1], N[r0:r1+1].copy()
        if lip:
            d = np.gradient(R[r0:r1+1, 1])*PX/np.maximum(np.gradient(R[r0:r1+1, 0])*PX, 1e-6); nn = unit(np.concatenate([unit(nu[r0:r1+1]), np.repeat(d[:, None, None], c, 1)], -1))
        i, j = np.meshgrid(np.arange(r1-r0), np.arange(c-1), indexing='ij'); k = (i*c+j).ravel(); F = np.vstack([np.stack([k, k+1, k+c+1], 1), np.stack([k, k+c+1, k+c], 1)]); V = g.reshape(-1, 3); m.add(name, V, flip(V, F, nn.reshape(-1, 3)), u.reshape(-1, 2), nn.reshape(-1, 3), half)
def thick(y): return np.interp(y, [250, 600, 946, 975, 1006], [3.6, 3.1, 2.5, 2.2, .12])      # 平面那块离中面多厚（毫米）
def blade_x(y): return form.key(EDGE, y), np.minimum(form.key(BEV, y), form.key(EDGE, y)*.8)
def blade_uv(x, y): b = BOX['blade']; return np.stack(np.broadcast_arrays(b[0]+(np.asarray(y, float)-250)/(1006.6-250)*b[2], b[1]+b[3]/2+np.asarray(x, float)/27.6*b[3]/2), -1)
GROOVE = [(284, .3), (289, 1.2), (440, 1.2), (446, 1.35), (930, 1.25), (966, .95), (975, .05), (1006, .02)]      # 血槽半宽
def blade(m):
    """剑身半面：刃口一条窄棱、斜面、平面、血槽。每个面自己一份顶点，棱才利。"""
    Y = np.unique(np.r_[250, 284, 289, 340, 390, 440, 446, 520, 600, 690, 780, 860, 930, 946, 952, 959, 966, 975, 984, 992, 1000, 1006.]); e, b = blade_x(Y); g = np.interp(Y, *np.array(GROOVE).T); t = thick(Y); tm = np.minimum(t*.34, .9)*(e/np.maximum(e, 6))**.5; em = e-np.minimum(1.5, e*.16); dp = np.minimum(1.5, t*.62)*np.clip(g/1.2, 0, 1); ridge = t+.12*np.clip((975-Y)/20, 0, 1)
    P = [(e, 0*t+.10), (em, tm), (b, ridge), (g, t), (0*g, t-dp)]
    for s_ in (-1, 1):
        for (xa, za), (xb, zb) in zip(P[:-1], P[1:]):
            A, B = world(s_*xa, za, Y), world(s_*xb, zb, Y); V = np.vstack([A, B]); U = np.vstack([blade_uv(s_*xa, Y), blade_uv(s_*xb, Y)]); n = len(Y); i = np.arange(n-1); F = np.vstack([np.stack([i, i+1, i+n+1], 1), np.stack([i, i+n+1, i+n], 1)]); m.add('剑身', V, flip(V, F, [0, -1., 0]), U)
    A = [world(s_*e, 0*t+z, Y) for s_, z in ((1, .10), (1, -.10))]; V = np.vstack(A); n = len(Y); i = np.arange(n-1); F = np.vstack([np.stack([i, i+1, i+n+1], 1), np.stack([i, i+n+1, i+n], 1)]); m.add('剑身', V, flip(V, F, [1., 0, 0]), np.vstack([blade_uv(e, Y), blade_uv(e, Y)]))
def stitches(seed=5):
    """横跨血槽的二十二针：图上像素。返回 [(左端, 右端)]。"""
    r = np.random.default_rng(seed); y = 290.5+np.arange(22)*7.05+r.normal(0, .45, 22); a = 3.9+r.normal(0, .3, (22, 2)); d = r.normal(0, .7, (22, 2)); return [((-a[i, 0], y[i]+d[i, 0]), (a[i, 1], y[i]+d[i, 1])) for i in range(22)]
def threads(m):
    b = BOX['thread']; r = .62
    for (x0, y0), (x1, y1) in stitches():
        t = np.array([0, .18, .5, .82, 1.]); x, y = x0+(x1-x0)*t, y0+(y1-y0)*t; z = thick(y)+np.array([-.7, .55, .72, .55, -.7]); C = world(x, z, y); a = np.arange(5)/4*np.pi; w = np.array([.9, 1.3, .72, 1.3, .9])*r; n = len(t); O = np.stack([0*a, -np.sin(a), np.cos(a)], 1); V = (C[:, None]+O[None]*w[:, None, None]*PX).reshape(-1, 3); N = np.repeat(O[None], n, 0).reshape(-1, 3); U = np.stack(np.broadcast_arrays((b[0]+2+t*(b[2]-4))[:, None], (b[1]+3+np.arange(5)/4*(b[3]-6))[None]), -1).reshape(-1, 2); i, j = np.meshgrid(np.arange(n-1), np.arange(4), indexing='ij'); k = (i*5+j).ravel(); F = np.vstack([np.stack([k, k+1, k+6], 1), np.stack([k, k+6, k+5], 1)]); m.add('针脚', V, flip(V, F, N), U, N)
GRIP = [(59, 15.2, 11.6), (62, 15.9, 12.), (75, 16.1, 12.2), (100, 16.3, 12.4), (130, 16.4, 12.5), (165, 16.2, 12.4), (190, 16.1, 12.3), (203, 16.3, 12.4), (208, 15.4, 11.8)]
def build():
    g, p = guard_plate(), pommel_plate(); m = Mesh(); blade(m); threads(m)
    relief(m, '护手', g, BOX['guard'], LANG, lambda q: guard_h(q[:, 0], q[:, 1], 0*q[:, 0]-1, 0*q[:, 0]-1, sd_poly(q, LANG)), (1.9, 2.7), 4.1, [[(0, 257), (0, 280)]], step=12., base=1.)
    relief(m, '护手', g, BOX['guard'], G_OUT, lambda q: rim(sd_poly(q, G_OUT), 2.5, 6.+3.2*np.exp(-(q[:, 0]/17.)**2), 4.3+2.4*np.exp(-(q[:, 0]/17.)**2)), (.9, 2.5, 3.3), 4.6, wall=BOX['wall'])
    a, c = 1.1, 1.0; relief(m, '护手', g, BOX['guard'], PYR, g.f, (1.6, 2.7), 6.4, [[(e*a, 217.5), (e*a, 252.5)] for e in (-1, 1)]+[[(-20.4, 235+e*c), (20.4, 235+e*c)] for e in (-1, 1)], step=14., base=3.)
    relief(m, '剑首', p, BOX['pommel'], P_OUT, lambda q: pommel_h(q[:, 0], q[:, 1], sd_poly(q, P_OUT)), (1.1, 4.6, 5.6), 5.4, [[(-.9, 18), (-.9, 49)], [(.9, 18), (.9, 49)]], step=7., wall=BOX['wall2'])
    loft(m, '剑首', [(53.6, 16.2, 11.6), (54.4, 17.3, 12.8), (56.6, 17.3, 12.8), (57.4, 16.6, 12.2), (60., 16.5, 12.1), (60.6, 15.6, 11.6)], BOX['ring'], 28, lip=(3,)); loft(m, '护手', [(203.6, 15.8, 12.), (204.2, 17.4, 13.4), (207., 17.7, 13.6), (208.2, 17.2, 13.2), (212., 18.9, 13.6), (218.6, 21., 13.9), (221.6, 21.2, 13.4), (223.5, 18., 9.)], BOX['collar'], 32, lip=(3, 6)); loft(m, '握把', GRIP, BOX['grip'], 26, half=False, swap=True); return m, g, p

# ---------- 贴图 ----------
def tangent(N3, V, N, F, U, T, S, box, sel):
    """世界方向的法线图 → 切线方向的。N3 是画布那一块（h,w,3）。"""
    x, y, w, h = box; at = np.hstack([N, T, S[:, None]]); I, t = raster.uv(U-[x, y]-.5, F[sel], at, h, w, .6); ok = t >= 0; n, tt, sg = unit(I[..., :3]), I[..., 3:6], np.sign(I[..., 6:7]); tt = unit(tt-(tt*n).sum(-1, keepdims=True)*n); b = np.cross(n, tt)*sg; z = np.maximum((N3*n).sum(-1), .12); r = unit(np.stack([(N3*tt).sum(-1), (N3*b).sum(-1), z], -1)); r[~ok] = [0, 0, 1]; return r
def bump(h, k): gx, gy = np.gradient(h*k, axis=1), np.gradient(h*k, axis=0); return unit(np.stack([-gx, gy, np.ones_like(gx)], -1))      # 画布自己的高低 → 切线法线（图往下是 -V）
def brass(h_mm, x, y, k, seed=0):
    """黄铜：凹处是发黑的包浆，棱上磨亮。返回 底色 粗糙 金属。"""
    lo = cv2.GaussianBlur(h_mm, (0, 0), 1.5*k); lo2 = cv2.GaussianBlur(h_mm, (0, 0), 5*k); c = np.clip((lo-h_mm)/.7, 0, 1)*.6+np.clip((lo2-h_mm)/1.6, 0, 1)*.8; e = np.clip((h_mm-lo)/.34, 0, 1); n = fbm(x, y, 7., seed, 4, .55); n2 = fbm(x, y, 1.6, seed+3, 3, .6); w = np.clip(.40+.20*n+.14*n2-1.05*c+.95*e, 0, 1); a = lin(38, 32, 24)+(lin(128, 103, 66)-lin(38, 32, 24))*ss(w, .02, .62)[..., None]; a = a+(lin(206, 180, 130)-a)*(ss(w, .66, 1.25)*.95)[..., None]; a = a*(1+.10*n2)[..., None]; g = np.clip(fbm(x, y, 11., seed+7, 3)-.35, 0, 1)*np.clip(c*2+.2, 0, 1); a = a+(lin(74, 82, 74)-a)*(g*.5)[..., None]; return np.clip(a, .004, 1), np.clip(.62-.26*ss(w, .3, 1.)+.10*n2, .28, .9), np.clip(.55+.35*w, 0, .92)
def joined(I, n):
    """横着多画出来的那截揉进开头，左右就接得上。"""
    k = I.shape[1]-n; t = ss(np.arange(k)/k, 0, 1).astype(np.float32); J = I[:, :n].astype(np.float32); J[:, :k] = I[:, n:]*(1-t)+J[:, :k]*t; return J
def paint(m, g, p):
    V, N, F, U, pc = m.done(); uv = np.stack([U[:, 0]/W, 1-U[:, 1]/H], 1); T, S = tangents(V, F, uv, N); alb = np.zeros((H, W, 3), np.float32)+lin(90, 80, 64); nor = np.zeros((H, W, 3), np.float32)+[0, 0, 1]; orm = np.zeros((H, W, 3), np.float32)+[1, .6, .5]; emi = np.zeros((H, W, 3), np.float32); at = lambda b: (slice(b[1], b[1]+b[3]), slice(b[0], b[0]+b[2])); front = N[F].mean(1)[:, 1] < -.05
    # 护手、剑首：正面按浮雕算
    for s, k, nm in ((g, 'guard', '护手'), (p, 'pommel', '剑首')):
        b = BOX[k]; h = s.H; kk = s.k*2; hm = cv2.GaussianBlur(h, (0, 0), .7); mu = MM/PX; gx, gy = np.gradient(hm*mu, axis=1)*kk, np.gradient(hm*mu, axis=0)*kk; micro = fbm(s.x.astype(np.float32), s.y.astype(np.float32), 1.3, 11, 3, .6)*.05; mx, my = np.gradient(micro, axis=1)*kk*.5, np.gradient(micro, axis=0)*kk*.5; n = unit(np.stack([-(gx+mx), -np.ones_like(gx), (gy+my)], -1)); n = unit(np.stack([s.small(n[..., i].astype(np.float32)) for i in range(3)], -1))      # 图往下是 -Z
        q = (U >= [b[0]-1, b[1]-1]).all(1) & (U <= [b[0]+b[2]+1, b[1]+b[3]+1]).all(1); sel = q[F].all(1) & front & (pc == nm) & (np.arange(len(F)) >= 0); half = sel & (V[F].mean(1)[:, 1] < 0); nor[at(b)] = tangent(n, V, N, F, U, T, S, b, half); a, r, me = brass(h, s.x.astype(np.float32), s.y.astype(np.float32), kk, 3 if k == 'guard' else 4); alb[at(b)] = np.stack([s.small(a[..., i].astype(np.float32)) for i in range(3)], -1); hs = cv2.GaussianBlur(h, (0, 0), 3*kk/2); orm[at(b)] = np.stack([np.clip(1-.55*s.small(np.clip((hs-h)/1.6, 0, 1)), 0, 1), s.small(r.astype(np.float32)), s.small(me.astype(np.float32))], -1)
    for k, sd, lx, ly in (('collar', 21, 47., 21.), ('ring', 22, 43., 8.), ('wall', 23, 330., 5.5), ('wall2', 24, 152., 6.)):
        b = BOX[k]; y, x = np.mgrid[:b[3], :b[2]].astype(np.float32); kx, ky = b[2]/lx, b[3]/ly; u, v = (x+.5)/kx, (y+.5)/ky; h = .13*fbm(u, v, 2.6, sd, 4, .6)      # u、v 是单图上的像素
        if k == 'collar': c = u-lx/2; h += .8*np.exp(-((v-1.6)/.8)**2)+.7*np.exp(-((v-17.2)/.9)**2)+.45*np.exp(-((v-4.6)/.6)**2); q = np.abs(((np.abs(c)-v*.95)/5.6+20.2) % 1-.5)*2; h += .6*np.clip(1-((1-q)/.30)**2, 0, 1)*ss(v, 5., 6.2)*(1-ss(v, 15.6, 16.6))      # 斜着压过去的几道棱，正面对成人字
        if k == 'ring': h += .5*np.exp(-((v-2.6)/1.)**2)+.35*np.exp(-((v-5.6)/.6)**2)
        a, r, me = brass(h.astype(np.float32), u+91, v, 4., sd); a = a*(.8 if 'wall' in k else 1.); alb[at(b)] = a; gx, gy = np.gradient(cv2.GaussianBlur(h.astype(np.float32), (0, 0), .6), axis=1)*kx*MM/PX, np.gradient(cv2.GaussianBlur(h.astype(np.float32), (0, 0), .6), axis=0)*ky*MM/PX; nor[at(b)] = unit(np.stack([-gx, gy, np.ones_like(gx)], -1)); orm[at(b)] = np.stack([0*r+.95, r, me], -1)
    # 握把：深蓝灰的旧布条，一条压一条缠下去（和他胳膊上的缠带一个做法），绕一圈接得上
    b = BOX['grip']; import wraps; per = 104*MM; ln = 149*PX; tp = b[2]/ln; nu = int(per*tp); uu, vv = np.meshgrid((np.arange(int(nu*1.25))+.5)/tp, (np.arange(b[2])+.5)/tp); h, _, _, gr = wraps.strands(uu, vv, tp, 66, slope=.09, dslope=.09, wid=(.75, 1.7), lift=.8, wob=.8, seed=77, cross=.20, creases=2, ht=(.7, 1.3)); fit = lambda I: cv2.resize(joined(I, nu), (b[3], b[2]), interpolation=cv2.INTER_AREA).T; h = fit(h); near, wide = wraps.hollow(h, tp, .8); gr = fit(gr)
    x = ((np.arange(b[2])+.5)/tp)[None].repeat(b[3], 0).astype(np.float32); th = ((np.arange(b[3])+.5)/b[3]*2*np.pi)[:, None].repeat(b[2], 1); cx, cy = (np.cos(th)*6).astype(np.float32), (np.sin(th)*6).astype(np.float32); n1, n2 = noise.fbm3(np.stack([cx, cy, x], -1), 9., 5, 3, .55, 1.), noise.fbm3(np.stack([cx, cy, x], -1), .8, 6, 2, .5, 1.); lo = cv2.GaussianBlur(h, (0, 0), 1.2*tp); hi = np.clip((h-lo)/.9, 0, 1); a = lin(47, 49, 60)*(1+.30*n1+.16*n2)[..., None]; a = a+(lin(122, 125, 138)-a)*(hi*.62*(1+.5*n1))[..., None]; a = a*(1-.85*near)[..., None]*(1-.55*wide)[..., None]*(1-.45*gr)[..., None]; alb[at(b)] = np.clip(a, .003, 1); g_ = cv2.GaussianBlur(h+.05*n2, (0, 0), .7); gx, gy = np.gradient(g_, axis=1)*tp, np.gradient(g_, axis=0)*b[3]/per; nor[at(b)] = unit(np.stack([-gx, gy, np.ones_like(gx)*1.1], -1)); orm[at(b)] = np.stack([1-.6*np.maximum(near, wide*.7), np.clip(.72+.10*n1, .5, .95), 0*n1], -1)
    # 剑身
    b = BOX['blade']; Y, X = np.meshgrid(250+(np.arange(b[2]*1)+.5)/b[2]*756.6, ((np.arange(b[3])+.5)/b[3]*2-1)*27.6); X, Y = X.astype(np.float32), Y.astype(np.float32); e, bv = blade_x(Y[0]); e, bv = e[None].astype(np.float32), bv[None].astype(np.float32); ax = np.abs(X); gw = np.interp(Y[0], *np.array(GROOVE).T)[None].astype(np.float32)
    long_ = fbm(X*3.2, Y*.10, 2.2, 31, 4, .6); cloud = fbm(X, Y, 16., 32, 4, .55); pit = np.clip(fbm(X, Y, 1.5, 33, 3, .6)-.95, 0, 1); hand = fbm(X*.7, Y*.7, 6., 34, 3, .5); ang = np.clip(1-np.abs(fbm(X+Y*.35, Y, 1.1, 35, 2, .5))*7, 0, 1)*np.clip(fbm(X, Y, 14., 36, 2)-.1, 0, 1)
    out = ax > bv; mic = ax > e-1.5; t = .54+.10*cloud+.07*long_-.10*pit; a = lin(160, 163, 168)[None, None]*(1+.10*cloud+.11*long_)[..., None]; a = np.where(out[..., None], a*np.where(X > 0, 1.36, .56)[..., None], a*np.where(X > 0, 1.04, .92)[..., None]); a = np.where(mic[..., None], a+(lin(236, 238, 240)-a)*.72, a); a = a*(1-.55*pit)[..., None]; rg = np.exp(-((ax-bv)/.42)**2)*(Y < 974); a = a+(lin(226, 229, 233)-a)*(.62*rg)[..., None]; a = a+(lin(212, 215, 220)-a)*(.4*ang)[..., None]; ctr = np.exp(-(ax/.5)**2)*ss(Y, 975, 984); a = a+(lin(232, 234, 238)-a)*(.7*ctr)[..., None]
    lip_ = np.exp(-((ax-gw-.55)/.42)**2)*ss(Y, 284, 289)*(1-ss(Y, 966, 975)); a = a+(lin(222, 225, 230)-a)*(.55*lip_)[..., None]; ing = np.clip((gw+.25-ax)/.35, 0, 1)*(gw > .12); a = a*(1-ing)[..., None]+lin(26, 25, 27)*ing[..., None]; h = .10*hand+.05*long_-.35*pit+.05*cloud
    stain = np.clip(fbm(X, Y, 22., 37, 4, .6)-.25, 0, 1)*ss(-Y, -520, -260); a = a*(1-.25*stain)[..., None]
    for (x0, y0), (x1, y1) in stitches():      # 针眼：两头各一个小黑洞，周围一圈细裂
        for x_, y_ in ((x0, y0), (x1, y1)): d = np.hypot(X-x_, Y-y_); q_ = np.clip((1.35-d)/.5, 0, 1); a = a*(1-.93*q_)[..., None]; h = h-.6*q_; a = a*(1-.35*np.exp(-((d-1.9)/.7)**2))[..., None]
    alb[at(b)] = np.clip(a, .004, 1); nor[at(b)] = bump(cv2.GaussianBlur(h.astype(np.float32), (0, 0), .7), 1.4); orm[at(b)] = np.stack([1-.45*ing-.25*np.clip((bv-ax)/3, 0, 1)*0, np.clip(.40+.10*cloud+.25*pit+.12*stain-.10*mic+.3*ing, .22, .95), np.clip(.80-.75*ing-.3*pit, 0, 1)], -1)
    # 自发光：血槽里透出来的白金光，往剑尖越来越盛，两条刃和剑尖烧白
    up = ss(Y, 288, 330)*(.62+.38*ss(Y, 500, 1000)); core = np.clip((gw+.35-ax)/.6, 0, 1)*(Y < 976); hal = np.exp(-np.maximum(ax-gw, 0)/2.1)*ss(Y, 284, 300)*(1-ss(Y, 985, 1004)*.2); ed = np.exp(-np.maximum(e-ax, 0)/1.0)*(.10+.90*ss(Y, 430, 985)**1.4); tip = ss(Y, 900, 1002)**1.6; fl = np.clip(.80+.42*fbm(X, Y, 9., 41, 3), .34, 1.3); hot, gold = np.array([1., .93, .80], np.float32), np.array([1., .74, .42], np.float32); E = (core*up*fl)[..., None]*hot+(.20*hal*up*fl)[..., None]*gold+(ed*fl)[..., None]*(gold+(hot-gold)*ss(ed, .3, .9)[..., None])*.85+(.62*tip)[..., None]*hot
    for (x0, y0), (x1, y1) in stitches(): D, _, _ = noise.lines([(np.array([(x0, y0), (x1, y1)], float), .001)], X.shape, 1., (0, 0), 9.) if False else (np.hypot(np.maximum(np.maximum(x0-X, X-x1), 0), Y-(y0+y1)/2), 0, 0); E = E*(1-.85*np.clip((1.1-D)/.6, 0, 1))[..., None]      # 针脚底下挡着光
    E = np.where((ax > e+.6)[..., None], 0, E); emi[at(b)] = np.clip(E, 0, 1)
    b = BOX['thread']; from atlas import thread_tex; a, n, r = thread_tex(b[3], b[2]); alb[at(b)] = a; nor[at(b)] = n; orm[at(b)] = np.stack([0*r+1, r, 0*r], -1)
    return V, N, F, uv, pc, alb, nor, orm, emi
def save(fn, V, N, F, uv, pc, alb, nor, orm, emi, q=95):
    from paint import srgb8
    wr = lambda k, X: cv2.imwrite(f'{fn}_{k}', X[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); u8 = lambda X: (np.clip(X, 0, 1)*255+.5).astype(np.uint8); wr('底色.jpg', srgb8(alb)); wr('法线.jpg', u8(nor*.5+.5)); wr('遮挡粗糙金属.jpg', u8(orm)); wr('自发光.jpg', srgb8(emi)); np.savez_compressed(fn+'.npz', V=V.astype(np.float32), N=N.astype(np.float32), F=F.astype(np.int32), UV=uv.astype(np.float32), piece=pc, kind=pc, size=np.array(alb.shape[1::-1]))
if __name__ == '__main__':
    m, g, p = build(); r = paint(m, g, p); save(PK+'剑', *r); V, F, pc = r[0], r[2], r[4]; print('剑', len(F), '面', {k: int((pc == k).sum()) for k in dict.fromkeys(pc)}, '长 %.3f 米 宽 %.3f 米 厚 %.3f 米' % tuple(np.ptp(V, axis=0)[[2, 0, 1]]*1.9/721))
