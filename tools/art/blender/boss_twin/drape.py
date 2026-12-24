"""布：照用裁缝那套布料（boss_tailor/cloth.py），多加一层密的碰撞。

原来只有 8×5 个布点会被腿挡住，点和点隔着十几到三十厘米，迈大步、往后仰的时候，后面那条小腿会从空当里戳出来。
这里在布里子上隔五六厘米取一个小点，小点碰到腿，就把带着它走的那几个布点一起推开；腿也照模型量成一节一节的，
小腿肚子、靴筒、鞋跟都算在里面。取哪些小点、腿有多粗，rig.py 量好存在 .npz 里（smp、legs、legb）。

给动作引擎用：Drape(rig, silk, 骨架.npz)，后面和 Cloth 一样用。boss_tailor 要在 sys.path 里，或者用环境变量 TAILOR 指过去。
"""
import os, sys, numpy as np, numba as nb
if os.environ.get('TAILOR') and os.environ['TAILOR'] not in sys.path: sys.path.append(os.environ['TAILOR'])
import cloth as base

GAP = .012      # 布里子离腿至少多远（米）


@nb.njit(cache=True, fastmath=True)
def near(o, sw, si, p, leg, hit, gap, far):
    """这一 tick 里哪个小点可能碰到哪几节腿：隔得远的先剔掉，省得每小步都量。返回 每个小点的名单从哪到哪、名单。"""
    m = len(si); a = np.zeros(m+1, np.int64); out = []
    for k in range(m):
        x = o[k].copy()
        for j in range(4): x += sw[k, j]*p[si[k, j]]
        for c in range(len(leg)):
            if not hit[k, c]: continue
            d = x-leg[c, :3]; b = leg[c, 3:6]-leg[c, :3]; t = min(1., max(0., (d[0]*b[0]+d[1]*b[1]+d[2]*b[2])/(b[0]*b[0]+b[1]*b[1]+b[2]*b[2]+1e-9))); e = d-b*t
            if np.sqrt(e[0]*e[0]+e[1]*e[1]+e[2]*e[2]) < max(leg[c, 6], leg[c, 7])+gap[k, c]+far: out.append(c)
        a[k+1] = len(out)
    return a, np.array(out, np.int64)


@nb.njit(cache=True, fastmath=True)
def push(p, q, w, W, si, sw, o, leg, at, who, gap, fric):
    """小点扎进腿里多少，就把带着它的布点一起往外推多少。"""
    for k in range(len(si)):
        if W[k] < 1e-6 or at[k] == at[k+1]: continue
        x, y, z = o[k, 0], o[k, 1], o[k, 2]
        for j in range(4): a = si[k, j]; x += sw[k, j]*p[a, 0]; y += sw[k, j]*p[a, 1]; z += sw[k, j]*p[a, 2]
        for i in range(at[k], at[k+1]):
            c = who[i]; ax, ay, az = leg[c, 0], leg[c, 1], leg[c, 2]; bx, by, bz = leg[c, 3]-ax, leg[c, 4]-ay, leg[c, 5]-az; t = min(1., max(0., ((x-ax)*bx+(y-ay)*by+(z-az)*bz)/(bx*bx+by*by+bz*bz+1e-9))); dx = x-ax-bx*t; dy = y-ay-by*t; dz = z-az-bz*t; D = np.sqrt(dx*dx+dy*dy+dz*dz)+1e-9; r = leg[c, 6]+(leg[c, 7]-leg[c, 6])*t+gap[k, c]
            if D >= r: continue
            f = (r-D)/D
            for j in range(4):
                a = si[k, j]; h = f/W[k]*sw[k, j]*w[a]
                if h > 0.: p[a, 0] += dx*h; p[a, 1] += dy*h; p[a, 2] += dz*h; q[a] += (p[a]-q[a])*fric*sw[k, j]
            x += dx*f; y += dy*f; z += dz*f


@nb.njit(cache=True, fastmath=True)
def simulate(p, q, w, tgt0, tgt1, stf, e, el, ew, caps0, caps1, capm, fric, nsub, dt, g, drag, wind, iters, floor, lat, lv0, lv1, W, si, sw, o0, o1, leg0, leg1, at, who, gap):
    """前面的参数和 cloth.simulate 一样；W、si、sw：每个小点由哪四个布点带着、各占多少；o：布点以外的那部分位移；leg：腿上每一节（两头、两头粗细）；at、who：每个小点可能碰到哪几节（near 给的名单）；gap：最少离多远。"""
    n = len(p)
    for s in range(nsub):
        u = (s+1)/nsub; lv = lv0*(1-u)+lv1*u; o = o0*(1-u)+o1*u; leg = leg0*(1-u)+leg1*u
        for i in range(n):
            t0 = tgt0[i]*(1-u)+tgt1[i]*u
            if w[i] == 0.: q[i] = p[i]; p[i] = t0; continue
            v = p[i]-q[i]; sp = np.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])/dt; k = max(0., 1.-drag*dt*(1.+.35*sp)); q[i] = p[i]; p[i] = p[i]+v*k; p[i, 2] -= g*dt*dt; p[i] += wind[i]*dt*dt; p[i] += (t0-p[i])*stf[i]
        for it in range(iters):
            for c in range(len(e)):
                a, b = e[c, 0], e[c, 1]; d = p[b]-p[a]; L = np.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9; ws = w[a]+w[b]
                if ws == 0: continue
                k = ew[c]*(.35 if L < el[c] else 1.); mv = d*((L-el[c])/L*k/ws); p[a] += mv*w[a]; p[b] -= mv*w[b]
            for i in range(n):
                if w[i] == 0: continue
                if lat[i] > 0:
                    dv = p[i]-(tgt0[i]*(1-u)+tgt1[i]*u); sl = dv[0]*lv[0]+dv[1]*lv[1]+dv[2]*lv[2]
                    if sl > lat[i]: p[i] -= lv*(sl-lat[i])
                    elif sl < -lat[i]: p[i] -= lv*(sl+lat[i])
                for c in range(len(caps0)):
                    if not capm[i, c]: continue
                    A = caps0[c, :3]*(1-u)+caps1[c, :3]*u; ab = caps0[c, 3:6]*(1-u)+caps1[c, 3:6]*u-A; L2 = ab[0]*ab[0]+ab[1]*ab[1]+ab[2]*ab[2]+1e-9
                    t = min(1., max(0., ((p[i, 0]-A[0])*ab[0]+(p[i, 1]-A[1])*ab[1]+(p[i, 2]-A[2])*ab[2])/L2)); cc = A+ab*t; dd = p[i]-cc; D = np.sqrt(dd[0]*dd[0]+dd[1]*dd[1]+dd[2]*dd[2])+1e-9; r = caps1[c, 6]+(caps1[c, 7]-caps1[c, 6])*t
                    if D < r: p[i] = cc+dd*(r/D); q[i] += (p[i]-q[i])*fric
            push(p, q, w, W, si, sw, o, leg, at, who, gap, fric)
            for i in range(n):
                if w[i] > 0 and p[i, 2] < floor[i]: p[i, 2] = floor[i]; q[i, 0] += (p[i, 0]-q[i, 0])*.25; q[i, 1] += (p[i, 1]-q[i, 1])*.25
    return p, q


class Drape(base.Cloth):
    def __init__(s, rig, silk=0., data=None):
        super().__init__(rig, silk); z = data if data is not None else rig.z; z = z if hasattr(z, 'files') else np.load(z, allow_pickle=True); k = z['smp']; at = {b: j for j, b in enumerate(s.ids)}
        s.sP = z['P'][k].astype(float); s.wi, s.ww = z['wi'][k].astype(int), z['ww'][k].astype(float); cl = np.vectorize(lambda b: at.get(b, -1))(s.wi); s.on = cl >= 0; s.si = np.where(s.on, cl, 0); s.sw = np.where(s.on, s.ww, 0.)
        L = z['legs'].astype(float); s.lb = z['legb'].astype(int); s.lA, s.lB, s.lr = L[:, :3], L[:, 3:6], L[:, 6:]; s.skull = z['skull']; s.SKULL = s.skull[:, :3]; col, sd = np.zeros(s.n), np.zeros(s.n)
        a = z['caps']; q = [(a[0], a[1]), (a[2], a[3]), (a[4], a[5])]*2+[(a[6], a[7]), (a[7], a[8]), (a[8], a[9]), (.06, .045), (.06, .045), (.07, .07), (.07, .07), (a[6], a[7])]; s.C = [(x[0], x[1], r0, r1, x[4]) for x, (r0, r1) in zip(s.C, q)]      # 挡布的粗细换成这个人的
        for n, v in (('skL', 1), ('skR', -1)): g = s.loc[n]; col[g] = np.arange(g.shape[1]); sd[g] = v
        side = np.sign((sd[s.si]*s.sw).sum(1)); c = (col[s.si]*s.sw).sum(1)/np.maximum(s.sw.sum(1), 1e-6); leg = np.array([1 if rig.names[b].endswith('_L') else -1 for b in s.lb]); s.hit = (c >= 1.5)[:, None] | (side[:, None] == leg[None])      # 靠前沿的几列不理另一条腿，免得卡在两腿中间
        d = s.sP[:, None]-s.lA[None]; ab = s.lB-s.lA; t = np.clip((d*ab[None]).sum(2)/((ab**2).sum(1)+1e-9), 0, 1); D = np.linalg.norm(d-ab[None]*t[..., None], axis=2)-(s.lr[:, 0]+(s.lr[:, 1]-s.lr[:, 0])*t); s.gap = np.minimum(GAP, D)      # 站着时本来就贴着的地方，照原来贴着

    def reset(s): super().reset(); s.keep = None

    def caps(s, h, R): c = super().caps(h, R); c[-1, 6:] = s.skull[:, 3]; return c

    def moved(s, h, R, on):
        """小点跟着骨头走到哪。on：只算布点自己转出来的那部分；不然只算归身上骨头管的那部分。"""
        o = np.zeros_like(s.sP)
        for c in range(4): b = s.wi[:, c]; w = s.ww[:, c]*(s.on[:, c] == on); o += w[:, None]*(np.einsum('nij,nj->ni', R[b], s.sP-s.r.H[b])+(0 if on else h[b]))
        return o

    def step(s, h, R, **kw):
        f = lambda X: h[s.lb]+np.einsum('nij,nj->ni', R[s.lb], X-s.r.H[s.lb]); leg = np.c_[f(s.lA), f(s.lB), s.lr]; body = s.moved(h, R, False); body0, leg0, R0 = s.keep or (body, leg, np.repeat(R[s.r.i['hips']][None], len(R), 0)); turn = s.moved(h, R0, True); W = (s.sw**2*s.w[s.si]).sum(1); old = base.simulate
        def sim(p, *a): s.at, s.who = near(turn+body0, s.sw, s.si, p, leg0, s.hit, s.gap, .10+np.abs(leg-leg0)[:, :6].max()); return simulate(p, *a, W, s.si, s.sw, turn+body0, turn+body, leg0, leg, s.at, s.who, s.gap)
        base.simulate = sim
        try: super().step(h, R, **kw)
        finally: base.simulate = old
        for _ in range(3):      # 布点的朝向变了，小点也跟着挪了：照新朝向再推两下，免得差那么一层皮
            o = s.moved(h, R, True)+body
            for _ in range(3): push(s.p, s.q, s.w, W, s.si, s.sw, o, leg, s.at, s.who, s.gap, .25)
            s.write(h, R)
        s.keep = (body, leg, R.copy())
