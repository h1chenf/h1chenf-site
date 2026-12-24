"""带贴图快看：正交，一盏主灯加天光，有影子，几秒一张。只给自己检查用，交出去的图用 shot.py（Cycles）渲。
  python look.py 输出.png [件名…] [yaw=0,60] [pitch=0] [box=x0,y0,x1,y1] [k=1.5] [raw=底色|法线|遮挡粗糙金属] [ref=1 左边放原图] [key=x,y,z]"""
import sys, time, numpy as np, cv2
import export, parts, shield, glasstex
from kit import unit, normals, rot
from paint import tangents, embree, lin, srgb, S
from raster import ZBuf, sample
from parts import WK
def load(names):
    P = export.sheet(); P = {n: p for n, p in P.items() if not names or any(n.startswith(a) for a in names)}
    if not names or '盾' in names or '玻璃' in names:
        for n, (m, mt) in parts.get(['大盾']).items():
            if mt == 'glass': V, N, F, _, _ = normals(m); P[n] = dict(V=V, N=N, F=F, U=glasstex.guv(n[3:], V[:, 0]+405-shield.X0, 1135-V[:, 2]), mat='glass')
    for p in P.values(): p['T'], p['sg'] = tangents(p)
    return P
def tex(): r = lambda n, k: cv2.imread(f'{WK}/pack/{n}', k); a = lambda x: np.ascontiguousarray(x[..., [2, 1, 0]+([3] if x.shape[2] == 4 else [])], np.float32)/255; return [a(r(f'白骑士_{k}.jpg', 1)) for k in ('底色', '法线', '遮挡粗糙金属')], [a(r(f'彩窗_{k}', -1)) for k in ('底色.png', '法线.jpg', '遮挡粗糙金属.jpg', '自发光.jpg')]
def env(d, r):
    """假的环境：上亮下暗，右上一扇大窗。d 方向，r 粗糙度。"""
    z = d[:, 2]; b = .30+.62*np.clip(z*.5+.5, 0, 1)**1.2; w = np.clip((d@unit(np.array([.55, -.62, .56]))-.55+.25*r)/(.18+.6*r), 0, 1); return (b+1.5*w*(1-.55*r))[:, None]*np.array([.98, 1., 1.05])
def render(P, TX, yaw=0., pitch=0., box=(0, 0, 832, 1248), k=1.5, ss=2, key=(.62, -.60, .72), raw=None, bg=(.50, .525, .57), ctr=(0, 0, 560)):
    KK = k*ss; x0, y0, x1, y1 = box; w, h = int((x1-x0)*KK), int((y1-y0)*KK); R = rot((1, 0, 0), pitch)@rot((0, 0, 1), yaw); ctr = np.array(ctr, float); im = np.broadcast_to(np.array(bg)**2.2, (h, w, 3)).copy(); L = unit(np.array(key, float)); sc = embree(*(lambda G: (np.vstack([g[0] for g in G]), np.vstack([g[1]+o for g, o in zip(G, np.r_[0, np.cumsum([len(g[0]) for g in G])])])))([(((p['V']-ctr)@R.T+ctr), p['F']) for p in P.values() if p['mat'] != 'glass'])); Zo = None
    for glass in (False, True):
        z = ZBuf(h, w); L_ = [(n, p) for n, p in P.items() if (p['mat'] == 'glass') == glass]
        if not L_: continue
        for n, p in L_: V = (p['V']-ctr)@R.T+ctr; z.add(np.stack([(V[:, 0]+405-x0)*KK-.5, (1135-V[:, 2]-y0)*KK-.5, V[:, 1]], 1), p['F'], n, True)
        for i, (n, p) in enumerate(L_):
            (y, x), f, b = z.pixels(i)
            if not len(y): continue
            if glass and Zo is not None: ok = z.Z[y, x] < Zo[y, x]; y, x, f, b = y[ok], x[ok], f[ok], b[ok]
            if not len(y): continue
            g = lambda a: (a[f]*b[..., None]).sum(1); N, T, U = unit(g(p['N'])), g(p['T']), g(p['U']); T = unit(T-(T*N).sum(1, keepdims=True)*N); B = np.cross(N, T)*p['sg'][f[:, 0]][:, None]; tx = TX[1] if glass else TX[0]; H_, W_ = tx[0].shape[:2]; q = [sample(t, U[:, 0]*W_-.5, U[:, 1]*H_-.5) for t in tx]; nt = q[1]*2-1; n_ = unit(T*nt[:, :1]+B*nt[:, 1:2]+N*nt[:, 2:3]); N, n_ = N@R.T, n_@R.T; Pw = (g(p['V'])-ctr)@R.T+ctr
            if raw: im[y, x] = lin(q[('底色', '法线', '遮挡粗糙金属').index(raw)][:, :3]); continue
            alb, (ao, ro, me) = lin(q[0][:, :3]), q[2].T; v = np.array([0, -1., 0]); nl = np.clip(n_@L, 0, 1)*np.clip((N@L)*8+.4, 0, 1); lit = np.flatnonzero(nl > 0); sh = np.ones(len(y)); d = np.full(len(y), 1e9); d[lit] = sc.run((Pw[lit]+N[lit]*.6).astype(np.float32), np.broadcast_to(L, (len(lit), 3)).astype(np.float32), query='DISTANCE'); sh = (d > 1e8)*1.
            hv = unit(L+v); nh = np.clip(n_@hv, 0, 1); a2 = np.maximum(ro, .12)**4; D = a2/(np.pi*(nh*nh*(a2-1)+1)**2); F0 = .045*(1-me)[:, None]+alb*me[:, None]; fr = np.clip(1-n_@v*1., 0, 1)**5; F = F0+(1-F0)*fr[:, None]*(1-ro)[:, None]; r_ = 2*(n_@v)[:, None]*n_-v; sky = np.array([.62, .66, .74])*(.55+.45*n_[:, 2:3]); amb = (sky*.72+.05)*ao[:, None]; dif = alb*(1-me)[:, None]; c = dif*(amb+1.45*(nl*sh)[:, None]*np.array([1., .985, .96]))+F0*np.minimum(D, 12)[:, None]*(nl*sh)[:, None]*.6+F*env(r_, ro)*(ao**1.2)[:, None]*.8
            if glass: em = lin(q[3]); a = q[0][:, 3:4]; c = c*.55+em*1.1; im[y, x] = im[y, x]*(1-a)+c*a
            else: im[y, x] = c
        if not glass: Zo = z.Z
    if not raw: im = np.where(im < .7, im, .7+.42*(1-np.exp(-(im-.7)/.42)))      # 亮处收一收
    o = srgb(np.clip(im, 0, 1)); o = cv2.resize(o, (w//ss, h//ss), interpolation=cv2.INTER_AREA); return (np.clip(o, 0, 1)*255+.5).astype(np.uint8)
def refcrop(box, k): from PIL import Image; I = Image.open(f'{WK}/ref/orig.png').convert('RGB').crop([int(v) for v in box]); return np.asarray(I.resize((int((box[2]-box[0])*k), int((box[3]-box[1])*k)), Image.LANCZOS))
if __name__ == '__main__':
    from PIL import Image
    t = time.time(); a = [x for x in sys.argv[2:] if '=' not in x]; o = dict(x.split('=', 1) for x in sys.argv[2:] if '=' in x); P = load(a); TX = tex(); f = lambda k, d: [float(v) for v in o.get(k, d).split(',')]; box = f('box', '0,0,832,1248'); k = float(o.get('k', 1.5)); ims = [refcrop(box, k)] if 'ref' in o else []; ims += [render(P, TX, y, float(o.get('pitch', 0)), box, k, raw=o.get('raw'), key=f('key', '.62,-.60,.72')) for y in f('yaw', '0')]; h = min(i.shape[0] for i in ims); Image.fromarray(np.hstack([i[:h] for i in ims])).save(sys.argv[1], compress_level=1); print(f'{time.time()-t:.1f}s')
