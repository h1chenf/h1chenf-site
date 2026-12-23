"""上色：按每一件在图集里占的位置，逐个像素算底色、凹凸、遮挡、粗糙、金属。
  python paint.py [件名…]      不写件名就全部重画，写了就只重画那几件；结果是 pack/白骑士_底色.jpg 等三张
正面看得见的地方，花纹和深浅照参考图；被挡住的地方左右对称着借；侧面背面在片上自己长一丛同样的荆棘。只有料子本身的深浅，不把图上的光影画死进去。"""
import os, sys, time
if __name__ == '__main__': os.environ.setdefault('NUMBA_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, pickle, cv2, zlib
from PIL import Image
from scipy import ndimage as ndi
import export, front, lines, raster
from kit import unit, sm
from noise import fbm, fbm3, cells
from parts import WK
S, KF, KP = 4096, front.K, 3.; TMP = '/dev/shm/wk_'
lin = lambda c: np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
srgb = lambda c: np.where(c <= .0031308, c*12.92, 1.055*np.maximum(c, 1e-9)**(1/2.4)-.055)
rgb = lambda *c: lin(np.array(c)/255.)
# 料子：颜色、金属、粗糙
MAT = dict(plate=(rgb(204, 203, 206), .32, .37), cloth=(rgb(214, 212, 213), 0., .86), dark=(rgb(34, 34, 37), 0., .74), silver=(rgb(176, 175, 179), .55, .37), gold=(rgb(240, 221, 182), .15, .34))
# 背面侧面自己长的荆棘：多密、多粗
VINE = {'胸甲': (.085, 1.25), '背甲': (.085, 1.3), '头盔': (.040, .85), '护颈圈': (.07, .8), '胯甲': (.07, 1.1), '腰带上': (.06, .8), '腰带下': (.06, .8), '腿甲': (.065, 1.05), '大腿箍': (.05, .7), '胫甲': (.07, 1.05), '小腿包甲': (.075, 1.1), '护膝': (.05, .8), '护膝垫': (.05, .7), '肩甲': (.06, 1.), '小臂护圈': (.07, .95), '护手': (.065, .95), '手背': (.06, .7), '鞋头': (.05, .8), '脚背甲1': (.04, .7), '脚背甲2': (.04, .7), '脚背甲3': (.04, .7), '鞋跟': (.05, .8), '褶布': (.028, .75)}
def mirror(n): return n[:-1]+{'L': 'R', 'R': 'L'}[n[-1]] if n[-1] in 'LR' else n
def frontmaps():
    """参考图上取来的几层，放大 3 倍：凸起的两个坡度、枝子、暗缝、深浅；另有小图的色偏。"""
    I = np.asarray(Image.open(lines.REF).convert('RGB'), np.float32)/255; L = lines.gray(I); b = L
    for _ in range(2): b = cv2.bilateralFilter(b, 0, .12, 6.)
    D = np.clip(L/np.maximum(b, .04), .55, 1.35); K = front.K; ID = _ID[K//2::K, K//2::K]; E = _E[K//2::K, K//2::K]; x_ = np.arange(front.W)[None]
    for i in np.unique(ID[ID >= 0]):      # 再叠一层他原画里的细笔触：每一件自己跟自己比，中脊两边分开比，只留小的深浅，大的光影不要
        if _names[i].split('_')[0] in ('盾框', '花窗格', '花心', '窗芯', '骑枪', '披风', '内衬'): continue
        for sd in ((x_ < 408, x_ >= 408) if _names[i] in ('胸甲', '腰牌', '前襟', '护颈圈') else (x_ >= 0,)):
            m = ((ID == i) & (E > .8) & sd).astype(np.float32)
            if m.sum() < 40: continue
            ys, xs = np.nonzero(m); s = np.s_[max(ys.min()-20, 0):ys.max()+20, max(xs.min()-20, 0):xs.max()+20]; g = lambda a, w=13. if _names[i].split('_')[0] in ('褶布', '头巾') else 5.5: cv2.GaussianBlur(a, (0, 0), w); mu = g(L[s]*m[s])/np.maximum(g(m[s]), 1e-3); q = np.clip(L[s]/np.maximum(mu, .05), .62, 1.32); D[s] = np.where(m[s] > 0, q, D[s])
    up = lambda a: cv2.resize(a, (front.W*KF, front.H*KF), interpolation=cv2.INTER_CUBIC); D = up(D); A, B = lines.strokes(); H, M, C, R = lines.relief(sum(A.values(), []), sum(B.values(), []), D.shape, KF); hp = cv2.GaussianBlur(np.clip(np.log(D), -.40, .28), (0, 0), .5*KF)*1.1; H = H+hp*(1-.7*M); Hy, Hx = np.gradient(H); c = lin(cv2.bilateralFilter(I, 0, .10, 4.)); t = c/np.maximum(c@np.array([.2126, .7152, .0722], np.float32), .004)[..., None]; return np.stack([Hx*KF, Hy*KF, M, C, D, R], -1).astype(np.float32), np.clip(t, .7, 1.4).astype(np.float32)
def look(P, N, k, flip=False):
    """这些点在参考图上看到的东西，和有多可信（0..1）。k 是这一件在正面表里的号。"""
    x, y, d = P[:, 0]*(-1 if flip else 1)+405, 1135-P[:, 2], P[:, 1]; X, Y = x*KF-.5, y*KF-.5; h, w = _ID.shape; ix, iy = np.clip(np.round(X).astype(int), 0, w-1), np.clip(np.round(Y).astype(int), 0, h-1); same = (_ID[iy, ix] == k) & (np.abs(_Z[iy, ix]-d) < 5) & (X > 0) & (Y > 0) & (X < w-1) & (Y < h-1); W = same*sm(-N[:, 1], .16, .52)*sm(_E[iy, ix], .5, 2.4); i = np.flatnonzero(W > 0); o = np.zeros((len(P), 6), np.float32); o[:, 4] = 1; t = np.ones((len(P), 3), np.float32)
    if len(i): o[i] = raster.sample(_FM, X[i], Y[i]); t[i] = raster.sample(_TI, x[i]-.5, y[i]-.5)
    if flip: o[:, 0] *= -1
    return W.astype(np.float32), o, t
def uvgrad(p):
    """片上坐标 uv 在空间里往哪边长、长多快：每个点两根向量。"""
    F = p['F']; a = p['V'][F]; e1, e2 = a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]; n = np.cross(e1, e2); A2 = np.maximum((n*n).sum(1), 1e-9)[:, None]; g1, g2 = np.cross(e2, n)/A2, np.cross(n, e1)/A2; u = p['uv'][F]; o = np.zeros((len(p['V']), 6))
    for j in (0, 1): g = g1*(u[:, 1, j]-u[:, 0, j])[:, None]+g2*(u[:, 2, j]-u[:, 0, j])[:, None]; w = np.sqrt(A2); [np.add.at(o[:, j*3:j*3+3], F[:, c], g*w) for c in range(3)]
    s = np.zeros(len(p['V'])); [np.add.at(s, F[:, c], np.sqrt(A2[:, 0])) for c in range(3)]; return o/np.maximum(s, 1e-9)[:, None]
def bend(p):
    """每个点是棱（正）还是沟（负）。"""
    _, w = np.unique(np.round(p['V'], 2), axis=0, return_inverse=True); w = w.ravel(); F = p['F']; f = w[F]; m = w.max()+1; a = p['V'][F]; fn = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); n = np.zeros((m, 3)); [np.add.at(n, f[:, c], fn) for c in range(3)]; n = unit(n); q = np.zeros((m, 3)); q[w] = p['V']; s, k = np.zeros(m), np.zeros(m)
    for i, j in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)): d = q[f[:, j]]-q[f[:, i]]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-6); np.add.at(s, f[:, i], -(n[f[:, i]]*d).sum(1)/l); np.add.at(k, f[:, i], 1)
    return (s/np.maximum(k, 1))[w]
def tangents(p):
    """和 Blender、glTF 一样的切线（MikkTSpace），直接让 Blender 算。"""
    import bpy
    V, F, N, u = p['V'], p['F'], p['N'], p['U']; me = bpy.data.meshes.new('t'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F)*3, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True); q = me.uv_layers.new(name='UV'); q.data.foreach_set('uv', np.c_[u[:, 0], 1-u[:, 1]][F.ravel()].astype(np.float32).ravel()); me.validate(); me.normals_split_custom_set_from_vertices(N.astype(np.float32)); me.calc_tangents(uvmap='UV'); m = len(me.loops); t = np.empty(m*3, np.float32); b = np.empty(m, np.float32); k = np.empty(m, np.int32); me.loops.foreach_get('tangent', t); me.loops.foreach_get('bitangent_sign', b); me.loops.foreach_get('vertex_index', k); t = t.reshape(-1, 3);      # 先 validate：有坏面时 Blender 会卡死
    T = np.stack([np.bincount(k, t[:, c], len(V)) for c in range(3)], 1); s = np.bincount(k, b, len(V)); bpy.data.meshes.remove(me); return unit(T+1e-9), np.where(s >= 0, 1., -1.)
def rays(sc, P, N, seed, n=24, far=46., near=8.):
    """遮挡：往外打一把线。返回 大范围的、贴身缝隙的。"""
    r = np.random.default_rng(seed); a, b = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32); P = (P+N*.15).astype(np.float32); t = unit(np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))); u = np.cross(N, t)
    for _ in range(n): x, v = r.random(len(P)), r.random(len(P)); q = np.sqrt(v); d = sc.run(P, (t*(q*np.cos(2*np.pi*x))[:, None]+u*(q*np.sin(2*np.pi*x))[:, None]+N*np.sqrt(1-v)[:, None]).astype(np.float32), query='DISTANCE'); a += np.where(d < far, np.clip(1-d/far, 0, 1)**.7, 0); b += np.where(d < near, 1-d/near, 0)
    return 1-a/n, 1-b/n
def embree(V, F):
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    s = rs.EmbreeScene(); TriangleMesh(s, V[F].astype(np.float32)); return s
CROWD = {'盾': lambda g, n: g == '盾', '骑枪': lambda g, n: g == '骑枪', '披风': lambda g, n: g not in ('盾', '骑枪'), '身': lambda g, n: g not in ('盾', '骑枪') and n != '披风'}
_sc = {}
def crowd(n):
    """算遮挡时旁边还有谁：盾、枪各算各的，披风会掀开，不给身子留影子。"""
    g = export.group(n); k = n if n == '披风' else (g if g in ('盾', '骑枪') else '身')
    if k not in _sc: L = [p for m, p in _ALL.items() if CROWD[k](export.group(m), m)]; o = np.r_[0, np.cumsum([len(p['V']) for p in L])]; _sc[k] = embree(np.vstack([p['V'] for p in L]), np.vstack([p['F']+b for p, b in zip(L, o)]))
    return _sc[k]
def bake(n):
    t0 = time.time(); p = _ALL[n]; base = n.split('_')[0].rstrip('LR') if n[:2] in ('胯甲', '领口') else n.split('_')[0]; mt = p['mat']; seed = zlib.crc32(base.encode()) % 9973; T, sg = tangents(p); G = uvgrad(p); cv = bend(p); A = np.hstack([p['V'], p['N'], T, sg[:, None], p['uv'], p['e'][:, None], G, cv[:, None]]).astype(np.float32); f = p['F'][p['own']]; sd = p['side'][p['own']]; U = p['U']*S; lb = export.islands(f, len(U))[f[:, 0]]; Q, yy, xx, ss_, ch = [], [], [], [], []; aoL, aoS = [], []; sc = crowd(n)
    for c in np.unique(lb):
        k = lb == c; g = f[k]; i, r = np.unique(g, return_inverse=True); u = U[i]; x0, y0 = np.maximum(np.floor(u.min(0)).astype(int)-2, 0); x1, y1 = np.minimum(np.ceil(u.max(0)).astype(int)+3, S); I, t = raster.uv(u-[x0, y0]-.5, r.reshape(-1, 3), A[i], y1-y0, x1-x0, .03); m = t >= 0
        if not m.any(): continue
        y, x = np.nonzero(m); q = I[m]; nn = unit(q[:, 3:6]).astype(np.float32); h = ((y+y0) % 2 == 0) & ((x+x0) % 2 == 0); h = h if h.sum() > 6 else np.ones(len(y), bool); a, b = rays(sc, q[h, :3], nn[h], c+seed); w = np.zeros(m.shape, np.float32); w[y[h], x[h]] = 1; za, zb = np.zeros_like(w), np.zeros_like(w); za[y[h], x[h]] = a; zb[y[h], x[h]] = b; bl = lambda z, s: cv2.GaussianBlur(z, (0, 0), s); wa, wb = bl(w, 3.), bl(w, 1.6); aoL.append((bl(za, 3.)/np.maximum(wa, 1e-5))[m]); aoS.append((bl(zb, 1.6)/np.maximum(wb, 1e-5))[m]); Q.append(q); yy.append(y+y0); xx.append(x+x0); ss_.append(sd[k][t[m]])
    Q = np.vstack(Q); yy, xx, sd, ao, cav = (np.concatenate(z) for z in (yy, xx, ss_, aoL, aoS)); P, N, T, sg, uv, e, Gu, Gv, cv = Q[:, :3], unit(Q[:, 3:6]), Q[:, 6:9], np.sign(Q[:, 9:10]), Q[:, 10:12], Q[:, 12], Q[:, 13:16], Q[:, 16:19], Q[:, 19]; out = sd != 1; m = len(P)
    if mt == 'cloth': f = .35 if base in ('褶布', '头巾') else .6; ao, cav = f+(1-f)*ao, f+(1-f)*cav      # 布会动，别把甲片贴着它的黑影死死画在布上
    # ---- 参考图：直接看得见的，和左右对称借来的
    kk = _names.index(n) if n in _names else -9; W1, a1, t1 = look(P, N, kk)
    if export.group(n) in ('盾', '骑枪'): W2, a2, t2 = np.zeros(m, np.float32), a1, t1
    else: km = _names.index(mirror(n)) if mirror(n) in _names else -9; W2, a2, t2 = look(P, N, km, True); W2 = W2*(1-W1)
    if n in ('盾框',): W1 = W1*np.where(sd == 3, .35, 1.)
    W1, W2 = W1*out, W2*out; Wf = W1+W2; gr = np.stack([a1[:, 0]*W1+a2[:, 0]*W2, 0*W1, -(a1[:, 1]*W1+a2[:, 1]*W2)], 1); M = a1[:, 2]*W1+a2[:, 2]*W2; C = a1[:, 3]*W1+a2[:, 3]*W2; D = 1+(a1[:, 4]-1)*W1+(a2[:, 4]-1)*W2; R = a1[:, 5]*W1+a2[:, 5]*W2; tint = 1+(t1-1)*W1[:, None]+(t2-1)*W2[:, None]
    if base in ('褶布', '头巾'): gr *= 2.4      # 布上的褶比甲上的刻纹宽，坡度要拉开
    # ---- 侧面背面自己长的
    if base in VINE:
        rest = (1-Wf)*(sd == 0)*sm(e, 3.5, 7.); o0 = uv[sd == 0].min(0) if (sd == 0).any() else np.zeros(2); wh = (uv[sd == 0].max(0)-o0) if (sd == 0).any() else np.ones(2); d, w0 = VINE[base]; a, b = lines.grow(wh[0], wh[1], np.random.default_rng(seed+5), d, w0); z = np.stack(lines.relief(a, b, (int(wh[1]*KP)+3, int(wh[0]*KP)+3), KP), -1); hy, hx = np.gradient(z[..., 0]); z = np.concatenate([z, (hx*KP)[..., None], (hy*KP)[..., None]], -1).astype(np.float32); s = raster.sample(z, (uv[:, 0]-o0[0])*KP-.5, (uv[:, 1]-o0[1])*KP-.5); gr += (Gu*s[:, 4:5]+Gv*s[:, 5:6])*rest[:, None]; M += s[:, 1]*rest; C += s[:, 2]*rest; R += s[:, 3]*rest
    # ---- 料子
    c0, metal, rough = MAT[mt]; n1, n2, n3 = fbm3(P, 46., seed+1, 4), fbm3(P, 11., seed+2, 3), fbm3(P, 3.2, seed+3, 2); tone = np.ones(m); edge = sm(-e, -1.7, -.2)*(e < 50); ridge = np.clip(cv*2.2, 0, 1); hollow = np.clip(-cv*2.2, 0, 1); cv_ = 1-cav; me = np.full(m, metal); ro = np.full(m, rough); col = np.broadcast_to(c0, (m, 3)).copy()
    def noise_grad(H, amp, d=.45):      # 噪声的坡度，拿空间差分算
        g = np.zeros_like(P); h0 = H(P)
        for k in range(3): q = P.copy(); q[:, k] += d; g[:, k] = (H(q)-h0)/d
        return g*amp
    if mt == 'plate':
        rim = (1-sm(e, 3.6, 5.2))*(sd == 0)*(base not in ('手背', '指1', '指2', '指3', '指4', '拇指')); tone *= 1+.055*n1+.045*n2+.02*n3+.05*rim; ro += .06*n1+.05*n2-.05*rim; gr += noise_grad(lambda q: fbm3(q, 22., seed+9, 2), .16)*(sd != 1)[:, None]
    elif mt == 'cloth':
        z_ = .16 if base != '褶布' else .9; fold = lambda q: fbm3(q*np.array([1, 1, z_], np.float32), 5.5 if base != '褶布' else 10., seed+9, 2); gr += noise_grad(fold, .17 if base != '褶布' else .14); st = fbm3(P*np.array([1, 1, .10 if base != '褶布' else 1.], np.float32), 9., seed+4, 3); tone *= 1+.045*n1+(.032*st if base != '褶布' else .03*st)+.02*n3; ro += .04*n2; hem = np.exp(-np.maximum(e, 0)/26.)*(e < 90) if base in ('披风', '胯布', '前襟') else 0*e; low = sm(-P[:, 2], -230, -10)*(base == '披风'); dirt = np.clip(hem*.55+low*.5+.35*n1*(hem+low > .1), 0, 1)*(.6+.4*st); col = col*(1-.16*dirt)[:, None]+rgb(120, 118, 120)*(.16*dirt)[:, None]; col[sd == 1] *= np.array([.93, .93, .945])
    elif mt == 'dark': gr += noise_grad(lambda q: fbm3(q*np.array([.6, .6, 1.5], np.float32), 9., seed+9, 2), .8); tone *= 1+.10*n2+.05*n3; ro += .08*n2
    elif mt == 'silver':
        bark = lambda q: fbm3(q, 3.4 if (sd == 3).mean() > .5 or base == '骑枪' else 4.5, seed+9, 3, .55, 3.2); y = 1135-P[:, 2]; q_ = sm(y, 205, 285)*(1-sm(y, 440, 490)) if base == '骑枪' else np.ones(m); a = np.where(sd == 3, .20, .12)*(.15+.85*q_); D = 1+(D-1)*(.25+.45*q_)
        if base == '骑枪': gr[:] = gr*(.45*q_)[:, None]; M, C, R = M*q_, C*q_, R*q_      # 枪头枪杆是磨光的，只有中间那段荆棘糙
        gr += noise_grad(bark, 1.)*a[:, None]; tone *= 1+(.05*n1+.05*n2+.03*n3)*(.3+.7*q_)+.30*ridge-.42*hollow; ro += .05*n2-.08*ridge+.05*(sd == 3); out_ = np.abs(P[:, 0]+405-627.5) > 88.5; tone = np.where((base == '盾框') & out_ & (sd != 3), tone*.95, tone)
    elif mt == 'gold': tone *= 1+.08*n2-.35*np.clip(cv_*1.2, 0, 1)
    if base == '骑枪': y = 1135-P[:, 2]; k = sm(y, 215, 285)*(1-sm(y, 440, 490)); tone *= (1.02-.22*k)*(1-.30*sm(y, 560, 640)); ro += .12*k-.06
    if base == '胸花': tone *= .93+.4*ridge-.4*hollow; gr += noise_grad(lambda q: fbm3(q, 6., seed+9, 2), .4)
    if mt in ('plate', 'cloth') or base in ('胸花', '骑枪'):      # 枝子：偏灰暖一点，根下暗，顶上亮一线
        br = rgb(118, 114, 112) if mt == 'plate' else rgb(138, 134, 134); tp = rgb(205, 203, 203); br = br+(tp-br)*(.85*R)[:, None]; col = col*(1-.88*M)[:, None]+br*(.88*M)[:, None]; tone *= 1-.55*C*(1-.6*M); ro += .12*M; me = me*(1-.3*M)
    k = {'plate': 1., 'cloth': .8, 'silver': .85, 'gold': .8, 'dark': .5}[mt]; tone *= np.exp(np.log(np.clip(D, .6, 1.3))*k*(1-.55*M)); tone *= (1+.13*edge*(mt != 'dark'))*(1-(.56 if mt == 'silver' else .50)*np.clip(cv_*1.5, 0, 1)**1.2)*(1-.13*(1-ao)); tone = np.where(sd == 2, tone*.94, tone); ro = np.clip(ro+.16*np.clip(cv_, 0, 1)-.05*edge, .16, .95); tk = {'plate': .6, 'cloth': .35, 'silver': .7, 'gold': .8, 'dark': .3}[mt]; col = np.clip(col*tone[:, None]*(1+(tint-1)*tk), .002, .80)
    # ---- 法线换到贴图用的切线方向
    gr = np.where(np.abs(gr) > 2.2, np.sign(gr)*2.2, gr)*(.85 if mt == 'cloth' else 1.); gr[sd == 1] *= .5; w = unit(N-(gr-N*(gr*N).sum(1, keepdims=True))); T = unit(T-(T*N).sum(1, keepdims=True)*N); B = np.cross(N, T)*sg; nt = np.stack([(w*T).sum(1), (w*B).sum(1), np.maximum((w*N).sum(1), .10)], 1); nt = unit(nt); ao = np.clip(ao*(.55+.45*cav), 0, 1)
    for k, z in (('alb', srgb(col)), ('nor', nt*.5+.5), ('orm', np.stack([ao, ro, me], 1))): _O[k][yy, xx] = (np.clip(z, 0, 1)*255+.5).astype(np.uint8)
    _O['hit'][yy, xx] = 1; return n, time.time()-t0, m
def area2(p): a = p['U'][p['F'][p['own']]]; e, f = a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]; return np.abs(e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]).sum()
def arrays(new):
    o = {}
    for k, sh in (('alb', (S, S, 3)), ('nor', (S, S, 3)), ('orm', (S, S, 3)), ('hit', (S, S))): f = f'{TMP}{k}'; ok = os.path.exists(f) and not new; o[k] = np.memmap(f, np.uint8, 'r+' if ok else 'w+', shape=sh)
    return o
def start(new):
    """每个进程自己装一份参考图和全身的网格。"""
    global _ALL, _ID, _Z, _E, _names, _FM, _TI, _O
    cv2.setNumThreads(1); _ID, _, _Z, _E, nm = front.load(); _names = [str(n) for n in nm]; _FM, _TI = frontmaps(); _ALL = export.sheet(); _O = arrays(False)
def main(names):
    from multiprocessing import get_context
    t = time.time(); P_ = export.sheet(); todo = sorted((n for n in P_ if not names or any(n.startswith(a) for a in names)), key=lambda n: -area2(P_[n])); O = arrays(not names)
    with get_context('spawn').Pool(4, start, (0,)) as P: r = [(print(f'    {x[0]} {x[1]:.1f}s {x[2]}', flush=True) if x[1] > 4 or '-v' in sys.argv else None, x)[1] for x in P.imap_unordered(bake, todo, chunksize=1)]
    print(f'  画完 {len(todo)} 件 {sum(x[2] for x in r)/1e6:.1f}M 像素 {time.time()-t:.0f}s，最慢', sorted([(round(x[1], 1), x[0]) for x in r])[-3:], flush=True); cv2.setNumThreads(4); save(O); print(f'{time.time()-t:.0f}s')
def save(O):
    hit = np.asarray(O['hit']) > 0; d, (iy, ix) = ndi.distance_transform_edt(~hit, return_indices=True); far = d > 24; os.makedirs(export.PK, exist_ok=True)
    def one(a): k, fn, fill = a; X = np.asarray(O[k])[iy, ix]; X[far] = fill; cv2.imwrite(f'{export.PK}白骑士_{fn}.jpg', X[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as T: list(T.map(one, (('alb', '底色', (150, 150, 154)), ('nor', '法线', (128, 128, 255)), ('orm', '遮挡粗糙金属', (255, 130, 40)))))
if __name__ == '__main__': main([a for a in sys.argv[1:] if a[0] != '-'])
