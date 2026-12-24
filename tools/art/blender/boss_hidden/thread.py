"""缝线：把 stitch.py 量好的每一针贴到壳面上，做成真的线。
两头都落在同一片壳上的，归那片壳；跨着两片的，单独成一件「缝线_…」，壳飞开时线就断在这里。
  python thread.py      结果存 threads.pkl（线的网格）和 holes.pkl（针眼位置，上色时画小黑洞）"""
import numpy as np, pickle
import scene, stitch, ref, form
from shell import unit
SIDES, PTS = 5, 6
def lift(x, y, d, v):
    """图像素 + 深度 → 世界坐标。"""
    if v == 'front': return np.stack([x-ref.FX, d, ref.ZY-y], -1)
    if v == 'back': return np.stack([ref.BX-x, -d, ref.ZY-y], -1)
    return np.stack([-d if v == 'side' else d, x-ref.SX, ref.ZY-y], -1)
def hull(s, h):
    """线绷在上头：(s,h) 的上凸包。"""
    k = [0]
    for i in range(1, len(s)):
        while len(k) > 1 and (h[k[-1]]-h[k[-2]])*(s[i]-s[k[-1]]) <= (h[i]-h[k[-1]])*(s[k[-1]]-s[k[-2]]): k.pop()
        k.append(i)
    return np.interp(s, s[k], h[k])
def tube(P, n, r):
    """一根线：沿 P 走，截面是压扁一点的圆。"""
    T = unit(np.gradient(P, axis=0)); B = unit(np.cross(T, n)); U = np.cross(B, T); a = np.arange(SIDES+1)/SIDES*2*np.pi+np.pi/2; m = len(P); c, s = np.cos(a), np.sin(a); O = B[:, None]*c[None, :, None]*1.12+U[:, None]*s[None, :, None]*.88; V = P[:, None]+O*r[:, None, None]; N = unit(B[:, None]*c[None, :, None]/1.12+U[:, None]*s[None, :, None]/.88); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; uv = np.stack(np.broadcast_arrays((l/l[-1])[:, None], (np.arange(SIDES+1)/SIDES)[None]), -1); k = SIDES+1; i, j = np.meshgrid(np.arange(m-1), np.arange(SIDES), indexing='ij'); q = (i*k+j).ravel(); F = np.vstack([np.stack([q, q+1, q+k+1], 1), np.stack([q, q+k+1, q+k], 1)]); a, b, c_ = V.reshape(-1, 3)[F[0]]
    if np.cross(b-a, c_-a)@N.reshape(-1, 3)[F[0, 0]] < 0: F = F[:, ::-1]
    return V.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), F
def build():
    Z, names = scene.depth(); O = {}; H = {}; lost = 0
    for s in stitch.all_():
        z, idm = Z[s.view]; x0, y0, _, _ = scene.BOX[s.view]; K = scene.K; h_, w_ = z.shape; px = lambda x, y: (np.clip(((y-y0)*K).astype(int), 0, h_-1), np.clip(((x-x0)*K).astype(int), 0, w_-1)); made = 0; own = []
        for c, d, hl, r in zip(s.c, s.d, s.h, s.r):
            t = np.linspace(-1, 1, 15); x, y = c[0]+d[0]*hl*t, c[1]+d[1]*hl*t; k = px(x, y); dp = z[k].astype(float); I = idm[k]
            g = np.isfinite(dp) & (np.abs(dp-np.median(dp)) < 7.)          # 正好落在缝里的几点看穿过去了，用两边的补上
            if g.sum() < 10 or not (g[0] and g[-1]): lost += 1; continue
            dp = np.interp(t, t[g], dp[g]); I = I[g]
            if np.abs(np.diff(dp)).max() > 5.: lost += 1; continue
            gx, gy = np.meshgrid(np.arange(-5, 5.1, 1.), np.arange(-5, 5.1, 1.)); q = px(c[0]+gx, c[1]+gy); D = z[q]; g = np.isfinite(D) & (np.abs(D-np.median(dp)) < 6); A = np.stack([gx[g], gy[g], np.ones(g.sum())], 1); co = np.linalg.lstsq(A, D[g], rcond=None)[0]; o = lift(c[0], c[1], np.array(co[2]), s.view); ex = lift(c[0]+1, c[1], np.array(co[2]+co[0]), s.view)-o; ey = lift(c[0], c[1]+1, np.array(co[2]+co[1]), s.view)-o; n = np.cross(ex, ey); n /= np.linalg.norm(n); vd = ref.viewdir(s.view); n = n if n@vd > 0 else -n
            S = lift(x, y, dp, s.view); u = unit((S[-1]-S[0])[None])[0]; l = (S-S[0])@u; h = S@n; hh = hull(l, h); w = np.linspace(-1, 1, PTS); w = np.sign(w)*np.abs(w)**.75; li = (w+1)/2*l[-1]; base = np.stack([np.interp(li, l, S[:, a]) for a in range(3)], 1); b = base@n; e = np.abs(w) > .999; top = np.interp(li, l, hh)+r*(.40+.45*(1-w**2)); top[e] = (b-.55)[e]; P = base+(top-b)[:, None]*n; V, N, uv, F = tube(P, n, r*np.where(e, .8, 1.)); a, b = names[I[1]] if I[1] >= 0 else None, names[I[-2]] if I[-2] >= 0 else None; key = a if a == b else '缝线_'+s.name; own.append(key); m = O.setdefault(key, []); m.append((V, N, uv, F)); made += 1
            for nm, pt in ((a, S[0]), (b, S[-1])): H.setdefault(nm, []).append(pt)
        print(s.name, s.view, f'{made}/{len(s.c)} 针', {k: own.count(k) for k in sorted(set(own))})
    R = {}; H = {k: form.long(k, np.array(v)) if k else np.array(v) for k, v in H.items()}
    for k, L in O.items(): o = np.r_[0, np.cumsum([len(l[0]) for l in L])]; R[k] = dict(V=np.vstack([l[0] for l in L]).astype(np.float32), N=np.vstack([l[1] for l in L]).astype(np.float32), uv=np.vstack([l[2] for l in L]).astype(np.float32), F=np.vstack([l[3]+a for l, a in zip(L, o)]).astype(np.int32))
    for k, r in R.items():
        if k in form.SKIRT: V, N = r['V'].astype(float), r['N'].astype(float); r['V'] = form.long(k, V).astype(np.float32); r['N'] = unit(form.long(k, V+.3*N)-form.long(k, V)).astype(np.float32)
    pickle.dump(R, open(scene.CACHE+'threads.pkl', 'wb'), 4); pickle.dump(H, open(scene.CACHE+'holes.pkl', 'wb'), 4); print('丢掉', lost, '针；面', sum(len(r['F']) for r in R.values()), '；', len(R), '件'); return R, H
if __name__ == '__main__': build()
