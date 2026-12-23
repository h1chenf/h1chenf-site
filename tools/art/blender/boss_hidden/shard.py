"""三块飞出去的碎壳（肩弧、胸甲、锐片）：照单物图建。正面的瓷面就是图上那一面（把光影除掉），断口、侧边、背面和线另外做。
  python shard.py          三块一起：建壳 → 线 → 上色 → 遮挡 → 每块一套贴图
深度是照着图一点点估的：先给一把（图上像素, 往前鼓多少），中间用薄板样条补平。"""
import os, sys
ROOT = os.environ.get('HB_SHARD', '/home/user/work/hb/shard/')
if __name__ == '__main__':          # 和整个人分开放：换掉各步的存放位置
    for k, d in (('HB_PARTS', 'parts'), ('HB_TEX', 'tex'), ('HB_AO', 'ao'), ('HB_CACHE', 'cache'), ('HB_PACK', 'pack')): os.environ[k] = f'{ROOT}{d}/'; os.makedirs(f'{ROOT}{d}', exist_ok=True)
import numpy as np, cv2, pickle, time
from scipy import ndimage as ndi
import noise, raster, ref
from shell import Patch, unit
K = 6.                         # 图上 6 个像素 = 1 单位（和三视图的 1 像素一样大）
def P(s): return np.array([[float(b) for b in a.split(',')] for a in s.strip('()').split(')(')])
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
# 每块：图、外形（粗描，下面再抠准）、深度点、缝（线, 针距, 针长, 两边量多远）、脊、叠片的边（上面那片翘起来）、厚
S = {
 '肩弧碎壳': dict(img='shard_a.png', at=-105., thick=5.4, out="(323,258)(430,205)(500,150)(520,118)(545,113)(580,120)(640,165)(705,240)(690,265)(682,300)(697,345)(695,400)(650,425)(640,450)(645,490)(632,520)(636,590)(612,635)(612,690)(600,740)(585,762)(550,770)(545,800)(520,830)(490,890)(470,910)(430,908)(400,885)(370,840)(368,750)(355,660)(355,560)(372,530)(350,500)(345,400)(330,290)",
  dep=[(330,262,10),(400,310,60),(480,365,100),(560,450,125),(430,205,0),(500,150,-30),(530,118,-40),(600,150,10),(700,240,40),(540,260,75),(620,330,95),(690,350,70),(690,400,62),(330,290,0),(345,400,5),(350,500,5),(355,660,5),(368,750,5),(370,840,10),(440,440,95),(440,560,105),(440,650,100),(440,760,90),(440,880,60),(470,910,50),(600,500,90),(630,560,62),(610,690,50),(590,760,40),(545,800,45),(500,880,45),(540,560,105),(540,680,95),(520,780,75)],
  seams=[("(330,262)(345,272)(365,284)(383,296)(404,311)(435,328)(457,347)(493,377)(516,398)(537,420)(565,455)(577,470)",13,30,9),("(447,600)(437,665)(429,728)(441,765)(452,801)(450,825)(445,848)(441,872)(437,900)",13,30,8)], r=.42, crest=[("(330,262)(365,284)(404,311)(457,347)(516,398)(570,460)",.9,9.)],
  plates=[("(346,488)(362,510)(388,543)(412,537)(440,522)(470,508)(500,501)(530,494)(556,487)",1.25,60),("(355,660)(372,661)(392,663)(415,674)(436,686)(462,672)(490,655)(515,630)(541,600)",1.45,64)],
  hem="(521,121)(530,116)(545,114)(560,117)(578,122)(600,136)(622,152)(642,170)(662,192)(682,214)(700,236)", hemat=[(547,130,549,121,562,116),(566,142,570,131,582,126),(594,160,596,150,607,146),(619,179,626,168,637,163),(641,200,645,190,655,185),(655,216,659,206,672,201),(678,230,683,223,689,221),(517,132,520,125,523,120),(524,126,527,120,531,117),(531,124,534,118,538,114)]),
 '胸甲碎壳': dict(img='shards.png', at=0., thick=5.0, out="(470,275)(530,245)(640,208)(652,208)(672,238)(668,262)(690,312)(720,330)(730,385)(712,440)(710,500)(718,560)(690,590)(660,680)(645,740)(600,790)(580,825)(555,833)(540,790)(485,690)(470,620)(458,510)(455,430)(475,400)(460,370)(480,340)(470,300)",
  dep=[(590,420,92),(590,300,72),(540,330,68),(650,340,70),(520,420,64),(660,440,72),(600,520,86),(540,520,62),(660,540,58),(560,640,64),(620,640,56),(570,740,42),(560,828,18),(470,275,8),(560,235,22),(645,210,20),(672,240,14),(690,312,26),(725,360,10),(712,440,18),(715,560,8),(690,590,10),(660,680,14),(645,740,8),(600,790,16),(485,690,4),(470,620,4),(458,510,4),(455,430,6),(462,370,6),(476,335,10),(530,770,14)],
  seams=[("(605,388)(632,412)(650,440)(668,470)(684,495)",10,22,7),("(505,548)(530,572)(556,590)(580,612)(600,650)(622,688)(634,697)",10,22,7)], r=.34, crest=[], plates=[("(684,495)(668,470)(650,440)(632,412)(605,388)",.5,40),("(634,697)(622,688)(600,650)(580,612)(556,590)(530,572)(505,548)",.6,44)], hem=None, hemat=[]),
 '锐片碎壳': dict(img='shard_c.png', at=95., thick=4.6, out="(432,130)(445,115)(470,110)(540,180)(590,200)(595,215)(590,350)(592,570)(575,690)(545,790)(515,905)(500,913)(490,895)(485,800)(465,700)(482,690)(467,620)(480,590)(455,500)(470,470)(460,400)(475,370)(450,240)(465,205)(445,200)",
  dep=[(573,205,52),(555,300,64),(570,400,68),(565,520,68),(552,640,62),(532,735,50),(508,840,30),(498,890,18),(502,912,10),(436,130,16),(470,110,4),(540,182,34),(592,205,30),(592,280,18),(590,400,14),(590,500,12),(590,570,8),(576,690,10),(548,790,10),(520,890,8),(500,160,34),(500,240,44),(500,340,42),(500,450,40),(510,560,44),(500,660,38),(500,760,26),(450,205,14),(462,300,14),(466,400,12),(460,500,10),(478,590,16),(468,640,10),(470,710,8),(487,810,8)],
  seams=[("(573,205)(560,240)(555,300)(566,340)(573,400)(570,450)(565,520)(562,590)(552,640)(543,680)(532,735)(520,790)(508,840)(498,880)",9,17,6)], r=.29, crest=[("(573,205)(556,270)(560,330)(573,400)(565,520)(552,640)(532,735)(508,840)(498,890)",1.0,8.)], plates=[], hem=None, hemat=[])}

def picture(c):
    """图、抠准的外形、哪里是炭灰的断面、除掉光影的瓷面底色（线性）、裂纹深浅。"""
    im = cv2.imread(ref.REF+c['img']); p = P(c['out']).astype(np.int32); m = np.zeros(im.shape[:2], np.uint8); cv2.fillPoly(m, [p], 1); el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)); g = np.full(m.shape, cv2.GC_BGD, np.uint8); g[cv2.dilate(m, el(13)) > 0] = cv2.GC_PR_BGD; g[m > 0] = cv2.GC_PR_FGD; g[cv2.erode(m, el(13)) > 0] = cv2.GC_FGD
    x0, y0 = np.maximum(p.min(0)-40, 0); x1, y1 = p.max(0)+40; sl = (slice(y0, y1), slice(x0, x1)); lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); lab[..., 1:] = (lab[..., 1:]-128)*4+128; lab = np.clip(lab, 0, 255).astype(np.uint8); gg = g[sl].copy(); cv2.setRNGSeed(3); cv2.grabCut(lab[sl], gg, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK); r = cv2.medianBlur(((gg == 1) | (gg == 3)).astype(np.uint8)*255, 5)//255; lb = ndi.label(r)[0]; M = np.zeros(m.shape, bool); M[sl] = lb == 1+np.bincount(lb.ravel())[1:].argmax(); M = ndi.binary_fill_holes(M)
    if c['hem']: yy, xx = np.mgrid[:M.shape[0], :M.shape[1]]; D, t = side(xx.astype(float), yy.astype(float), c['hem'], 30.); n_ = (np.abs(D) < 29) & (t > .01) & (t < .99); M = (M | n_ & (D > 0) & (D < 16)) & ~(n_ & (D < 0))          # 翻边那一条和背景一样白，抠不出来，照描的线算
    st = staples(im, c); gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); hole = np.zeros(m.shape, np.uint8)
    for a, d, h in st: q = np.stack([a-d*(h+2.5), a+d*(h+2.5)]); cv2.line(hole, tuple(int(v) for v in q[0]), tuple(int(v) for v in q[1]), 1, 9 if c['hem'] else 7)
    for h in c['hemat']: cv2.polylines(hole, [np.array(h, np.int32).reshape(-1, 2)], False, 1, 13)
    dk = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, el(3)).astype(np.float32); char = (dk < 122) & M & (hole == 0); char = ndi.binary_opening(char, el(2)); char = ndi.binary_closing(char, el(4)) & M; lb, n = ndi.label(char); sz = np.bincount(lb.ravel()); char = (sz > 110)[lb] & char; hole[cv2.dilate(char.astype(np.uint8), el(3)) > 0] = 0
    pic = cv2.inpaint(im, hole, 5, cv2.INPAINT_TELEA); L = (pic[..., ::-1].astype(np.float32)/255)**2.2
    inn = ndi.binary_erosion(M, el(2)); _, (iy, ix) = ndi.distance_transform_edt(~inn, return_indices=True); L = L[iy, ix]; char = char[iy, ix]          # 边上一圈往外延，免得沾上背景
    y = L.mean(-1); cl = cv2.morphologyEx(cv2.medianBlur(y, 3), cv2.MORPH_CLOSE, el(6)); w = (inn & ~ndi.binary_dilation(char, el(5))).astype(np.float32); bl = lambda I, s: cv2.GaussianBlur(I, (0, 0), s); sh = bl(cl*w, 17)/np.maximum(bl(w, 17), 1e-3); _, (jy, jx) = ndi.distance_transform_edt(bl(w, 17) < .06, return_indices=True); sh = sh[jy, jx]; from paint import IVORY; a = L/np.maximum(sh, .05)[..., None]; mean = np.median(a[w > 0], 0); a = a*(IVORY*1.04/mean); s = ss(bl(char.astype(np.float32), 1.6), .25, .75)[..., None]; a = a*(1-s)+np.clip(L*.95, 0, .25)*s
    ck = np.clip(1-y/np.maximum(bl(cl, 2.), .02), 0, 1); return dict(M=M, char=char & M, alb=np.clip(a, .004, .86).astype(np.float32), ck=ck.astype(np.float32), st=st)
def staples(im, c):
    """沿着缝找针脚：横着缝的短黑线。返回 [(中点, 方向, 半长)]（图像素）。"""
    from scipy.signal import find_peaks
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32); q = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))); D = np.clip(1-g/np.maximum(cv2.GaussianBlur(q, (0, 0), 6), 1), 0, 1); R = []
    for line, gap, ln, off in c['seams']:
        q = noise.resample(P(line), 1.); T = np.gradient(ndi.gaussian_filter1d(q, 6, axis=0, mode='nearest'), axis=0); T /= np.hypot(*T.T)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); o = np.r_[np.arange(-off-2, -off+3), np.arange(off-2, off+3)]; v = np.stack([raster.sample(D, q[:, 0]+N[:, 0]*a, q[:, 1]+N[:, 1]*a) for a in o], 1); a, b = v[:, :5].mean(1), v[:, 5:].mean(1); pk = find_peaks(ndi.gaussian_filter1d(np.minimum(a, b)+.35*np.maximum(a, b), 1.5), distance=gap, height=.22, prominence=.10)[0]; got = []
        ds, sh, an = (v.ravel() for v in np.meshgrid(np.arange(-3, 3.1), np.arange(-5, 5.1), np.radians(np.arange(-32, 33, 8)), indexing='ij')); tt = np.linspace(-ln*.8, ln*.8, 37); mid = np.abs(tt) <= ln/2
        for k in pk:          # 位置、角度挨个试，挑线上最黑、两头外面最白的
            dd = N[k]*np.cos(an)[:, None]+T[k]*np.sin(an)[:, None]; ee = q[k]+T[k]*ds[:, None]+N[k]*sh[:, None]; w = raster.sample(D, ee[:, :1]+dd[:, :1]*tt, ee[:, 1:]+dd[:, 1:]*tt); j = np.argmax(w[:, mid].mean(1)-.55*w[:, ~mid].mean(1)-.004*np.abs(sh)-.0006*np.abs(np.degrees(an))); e, d = ee[j], dd[j]
            t = np.arange(-ln, ln+.1, .5); z = raster.sample(D, e[0]+d[0]*t, e[1]+d[1]*t) > .33; i = len(t)//2; a = b = i
            while a > 0 and z[max(a-3, 0):a].any(): a -= 1
            while b < len(t)-1 and z[b+1:b+4].any(): b += 1
            got.append((k, e+d*(t[a]+t[b])/2, d, np.clip((t[b]-t[a])/2, ln*.38, ln*.60)))
        ks = [g_[0] for g_ in got]; step = np.median(np.diff(ks)) if len(ks) > 3 else 99
        for a, b in zip(ks[:-1], ks[1:]):          # 图上太糊没认出来的，按间距补上
            n = int(round((b-a)/step))-1
            for i in range(n if ln < 20 else 0): k = int(a+(b-a)*(i+1)/(n+1)); got.append((k, q[k], N[k], ln*.44))
        R += [g_[1:] for g_ in sorted(got, key=lambda v: v[0])]
    return R
def side(X, Y, line, R):
    """到折线的距离（带正负：走向左手边是正的）和沿线位置（0..1）。"""
    q = noise.resample(P(line), 2.); 
    from scipy.spatial import cKDTree
    d, i = cKDTree(q).query(np.stack([X.ravel(), Y.ravel()], 1), distance_upper_bound=R); i = np.minimum(i, len(q)-1); t = np.gradient(q, axis=0)[i]; v = np.stack([X.ravel(), Y.ravel()], 1)-q[i]; s = np.sign(t[:, 0]*v[:, 1]-t[:, 1]*v[:, 0]); return (np.where(np.isfinite(d), d, R)*s).reshape(X.shape).astype(np.float32), (i/(len(q)-1)).reshape(X.shape).astype(np.float32)
def build(name):
    """一块碎壳的画布和网格。"""
    from scipy.interpolate import RBFInterpolator
    c = S[name]; I = picture(c); o = P(c['out']); x0, y0 = o.min(0)-26; x1, y1 = o.max(0)+26; cx, cy = (o.min(0)+o.max(0))/2; d = np.array(c['dep'], float); f = RBFInterpolator(d[:, :2], d[:, 2], kernel='thin_plate_spline', smoothing=2.); gx, gy = np.meshgrid(np.arange(x0, x1, 5.), np.arange(y0, y1, 5.)); z = f(np.stack([gx.ravel(), gy.ravel()], 1)).reshape(gx.shape); G = np.stack([(gx-cx)/K+c['at'], -z/K, (cy-gy)/K], -1)
    p = Patch(name, G, 8., c['thick'], it=24, smooth=.8); X, Y = (p.P0[..., 0]-c['at'])*K+cx, cy-p.P0[..., 2]*K; at = lambda A: raster.sample(np.asarray(A, np.float32), X, Y); r = sum(map(ord, name)) % 97
    p.cut(at(cv2.GaussianBlur(I['M'].astype(np.float32), (0, 0), 1.2)) > .5)
    for l, a, w in c['crest']: D, _ = side(X, Y, l, 60.); p.H += a*np.exp(-np.abs(D)/w)
    for l, a, w in c['plates']: D, t = side(X, Y, l, 90.); e = ss(t, 0, .05)*ss(1-t, 0, .05); p.H += (a*e*ss(-D, -1.6, 1.0)*np.exp(-(np.maximum(-D, 0)/w)**2)).astype(np.float32)          # 走向往右，线上面那片翘起来
    # 炭灰的断面：外沿退下去，露出一截斜的断口
    ch = I['char']; d1 = ndi.distance_transform_edt(ch); d2 = ndi.distance_transform_edt(I['M']); lb, n = ndi.label(ch); tk = np.zeros(ch.shape, np.float32)
    for i in range(1, n+1): m = lb == i; edge = d2[m].min() < 5; tk[m] = c['thick']*.80*(d1[m]/(d1[m]+d2[m]+1e-3) if edge else np.minimum(d1[m]/7., .62))
    bev = np.maximum(at(cv2.GaussianBlur(tk, (0, 0), 1.6)), 0); Q = p.P0.reshape(-1, 3).astype(np.float32); dc, cc, _ = noise.cells3(Q, 2.6, r+5, warp=.6, wsize=2.); rk = (.9*(cc-.5)-.5*np.clip(1-dc/.35, 0, 1)).reshape(bev.shape); on = ss(bev, .25, 1.2); p.H += -bev+rk*on; p.t = np.maximum(p.t-bev*.92, 1.1).astype(np.float32); p.H += .30*noise.fbm3(p.P0, 13., r, 3, .5)*(1-on)
    ck = at(I['ck'])*(1-on); p.H = p.H.astype(np.float32); p.chip(0, 8., .5, 2.4, r); p.tags.update(alb=np.stack([at(I['alb'][..., k]) for k in range(3)], -1), ck=ck.astype(np.float32), char=on.astype(np.float32)); p.kind = 'shard'
    M = p.build(tol=.11, tolin=.45, grid=9., bstep=.20, seed=r, maxpts=5200); return p, M, I, (cx, cy)
def threads(name, p, M, I, c0):
    """照图上量的针脚搭线；翻边那一圈的线从正面绕过边沿、兜到背面。"""
    from thread import hull, tube
    c = S[name]; cx, cy = c0; k = 8; V = M['V'].astype(float); x = (V[:, 0]-c['at'])*k; y = -V[:, 2]*k; ox, oy = x.min()-8, y.min()-8; Z = raster.ZBuf(int(y.max()-oy)+10, int(x.max()-ox)+10); Z.add(np.stack([x-ox, y-oy, V[:, 1]], 1), M['F']); o3 = lambda a: np.array([(a[0]-cx)/K+c['at'], 0, (cy-a[1])/K]); O, H = [], []; rg = np.random.default_rng(7)
    for a, d, h in I['st']:
        A = o3(a); D = unit(np.array([[d[0], 0, -d[1]]]))[0]; t = np.linspace(-1, 1, 17); q = A+D*(h/K)*t[:, None]; ix, iy = np.round((q[:, 0]-c['at'])*k-ox).astype(int), np.round(-q[:, 2]*k-oy).astype(int); ix, iy = np.clip(ix, 0, Z.Z.shape[1]-1), np.clip(iy, 0, Z.Z.shape[0]-1); dp = Z.Z[iy, ix].astype(float); g = np.isfinite(dp) & (np.abs(dp-np.nanmedian(np.where(np.isfinite(dp), dp, np.nan))) < 4)
        if g.sum() < 9: continue
        dp = np.interp(t, t[g], dp[g]); q[:, 1] = dp; yy, xx = np.mgrid[-14:15:4, -14:15:4]; b = Z.Z[np.clip(iy[8]+yy, 0, Z.Z.shape[0]-1), np.clip(ix[8]+xx, 0, Z.Z.shape[1]-1)]; w = np.isfinite(b) & (np.abs(b-dp[8]) < 4); co = np.linalg.lstsq(np.stack([xx[w]/k, -yy[w]/k, np.ones(w.sum())], 1), b[w], rcond=None)[0]; n = unit(np.array([[co[0], -1., co[1]]]))[0]; e = unit((q[-1]-q[0])[None])[0]; l = (q-q[0])@e; hh = hull(l, q@n); w = np.linspace(-1, 1, 7); w = np.sign(w)*np.abs(w)**.75; li = (w+1)/2*l[-1]; base = np.stack([np.interp(li, l, q[:, j]) for j in range(3)], 1); r = c['r']*rg.uniform(.9, 1.1); tp = np.interp(li, l, hh)+r*(.62+.6*(1-w**2)); s = np.abs(w) > .999; tp[s] = (base@n-.6)[s]; O.append(tube(base+(tp-base@n)[:, None]*n, n, r*np.where(s, .8, 1.))); H += [q[0], q[-1]]
    if c['hemat']:          # 翻边的线：正面扎进去，绕过边沿，兜到背面
        R = p.surf(); X, Y = (p.P0[..., 0]-c['at'])*K+cx, cy-p.P0[..., 2]*K; near = lambda a, m: (lambda j: m[j].astype(float))(np.argmin((X[m[:, 0], m[:, 1]]-a[0])**2+(Y[m[:, 0], m[:, 1]]-a[1])**2)); inn = np.argwhere(p.sd > .1); bd = np.argwhere(np.abs(p.sd) < .12)
        for h in c['hemat']:
            h = np.array(h, float).reshape(-1, 2); A, B = near(h[0], inn)[::-1], near(h[2], bd)[::-1]; Md = near(h[1], inn)[::-1]; L = np.linalg.norm(A-B)/p.tpu; g = unit((Md-B)[None])[0]; at = lambda q, o: (raster.sample(R, q[:1], q[1:])+raster.sample(p.N0, q[:1], q[1:])*o)[0]; r = c['r']*rg.uniform(.92, 1.1)*(1. if L > 2.2 else .8); T = c['thick']; mix = lambda t: (1-t)**2*A+2*t*(1-t)*Md+t*t*B; Gd = unit((at(B+g*12, 0)-at(B, 0))[None])[0]
            pts = np.array([at(A, -.6), at(mix(.12), r*.9), at(mix(.45), r*1.15), at(mix(.8), r*1.05), at(B, r*.6)-Gd*r*.8, at(B, -T*.5)-Gd*r*1.7, at(B, -T)-Gd*r*.8, at(B+g*1.2*p.tpu, -T-r*1.1), at(B+g*2.2*p.tpu, -T+.6)]); q = ndi.gaussian_filter1d(noise.resample(pts, .7), .9, axis=0, mode='nearest'); nn = unit(q-at(B+g*2.2*p.tpu, -T*.5)); O.append(hoop(q, np.cross(unit(np.gradient(q, axis=0)), nn), r)); H += [at(A, 0)]
    off = np.r_[0, np.cumsum([len(a[0]) for a in O])]; return dict(V=np.vstack([a[0] for a in O]).astype(np.float32), N=np.vstack([a[1] for a in O]).astype(np.float32), uv=np.vstack([a[2] for a in O]).astype(np.float32), F=np.vstack([a[3]+b for a, b in zip(O, off)]).astype(np.int32)), np.array(H), len(O)
def hoop(q, B, r, sides=5):
    """绕弯的线：每一点给了横向 B，截面跟着转。"""
    T = unit(np.gradient(q, axis=0)); B = unit(B-(B*T).sum(1, keepdims=True)*T); U = np.cross(B, T); a = np.arange(sides+1)/sides*2*np.pi; m = len(q); O = B[:, None]*np.cos(a)[None, :, None]+U[:, None]*np.sin(a)[None, :, None]; rr = r*np.where((np.arange(m) == 0) | (np.arange(m) == m-1), .8, 1.); V = q[:, None]+O*rr[:, None, None]; k = sides+1; i, j = np.meshgrid(np.arange(m-1), np.arange(sides), indexing='ij'); s = (i*k+j).ravel(); F = np.vstack([np.stack([s, s+1, s+k+1], 1), np.stack([s, s+k+1, s+k], 1)]); x, y, z = V.reshape(-1, 3)[F[0]]
    if np.cross(y-x, z-x)@O.reshape(-1, 3)[F[0, 0]] < 0: F = F[:, ::-1]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; uv = np.stack(np.broadcast_arrays((l/l[-1])[:, None], (np.arange(k)/sides)[None]), -1); return V.reshape(-1, 3), O.reshape(-1, 3), uv.reshape(-1, 2), F
def face(A, d):
    """正面：图上的瓷面；转到侧边看不见的地方换成程序画的瓷。"""
    import paint
    ok = A['ok']; T = A['tags']; Pw = (A['P']+A['H'][..., None]*A['N0'])[ok].astype(np.float32); N = A['N0'][ok]; sd = A['sd'][ok]; sg = sum(map(ord, d['name'])) % 900; a0, rg, c0, h0 = paint.ceramic(Pw, N, sd, d['name'], '碎壳', sg, dict(img=False, dens=.8, big=.6)); f = ss(-N[:, 1], .16, .40); c1 = T['ck'][ok]; ch = T['char'][ok]; f = np.maximum(f, ch); ck = ss(c1, .16, .55); alb = paint.mix(a0, T['alb'][ok], f); c = paint.mix(c0, ck, f); h = paint.mix(h0, -.30*ck+.10*noise.fbm3(Pw, 5., sg+4, 3), f); rg = paint.mix(rg, .56+.26*ck+.05*noise.fbm3(Pw, 12., sg+3, 2), f); rg = paint.mix(rg, np.full(len(rg), .88, np.float32), ch)
    e = ss(.45*noise.cells3(Pw, 2.2, sg+3, warp=.4, wsize=2.)[1]-sd, -.05, .2)*(1-ch); alb = paint.mix(alb, paint.CLAY*.62, .7*e); h = h-.2*e; return alb, np.clip(rg, .3, 1).astype(np.float32), c.astype(np.float32), h.astype(np.float32)
def shape(name):
    t = time.time(); p, M, I, c0 = build(name); th, H, n = threads(name, p, M, I, c0); pickle.dump(dict(name=name, group='碎壳', mesh=M, tpu=p.tpu, org=p.org, P0=p.P0.astype(np.float32), N0=p.N0.astype(np.float16), H=p.H, sd=p.sd, t=p.t.astype(np.float16), ok=p.ok, D=p.D, tags=p.tags, kind='shard'), open(f'{ROOT}parts/{name}.pkl', 'wb'), 4); print(f"{name} {p.w}x{p.h} 拉伸{p.st} 面{len(M['F'])}（外{(M['part']==0).sum()} 内{(M['part']==1).sum()} 断口{(M['part']==2).sum()}） 线{n}根{len(th['F'])}面 {time.time()-t:.1f}s", flush=True); return name, th, H
if __name__ == '__main__':
    from multiprocessing import get_context
    a = [n for n in S if n in sys.argv[1:]] or list(S)
    with get_context('fork').Pool(3) as Q: R = Q.map(shape, a, chunksize=1)
    old = [pickle.load(open(f'{ROOT}cache/{f}.pkl', 'rb')) if os.path.exists(f'{ROOT}cache/{f}.pkl') else {} for f in ('threads', 'holes')]
    for n, th, H in R: old[0][n] = th; old[1][n] = H
    for f, v in zip(('threads', 'holes'), old): pickle.dump(v, open(f'{ROOT}cache/{f}.pkl', 'wb'), 4)
    import subprocess
    for s in (['paint.py'], ['ao.py'], ['atlas.py', '单片']): subprocess.run([sys.executable, *s, *a], check=True)
