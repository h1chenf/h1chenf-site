"""分镜里放隐藏 BOSS 和白岸：Shore.plate() 用用户给的那张白岸图当底，Shot.hid() 摆他（能掉壳、只剩黑影、空壳），ringat() 摆线环，piece() 单独一块壳，moon() 新月剑气，wall() 劈开的水墙。"""
import os, sys, numpy as np, where
from PIL import Image, ImageFilter, ImageDraw
from rend import Shot, S, B, npz, vc, vcmat
import bpy
from mathutils import Matrix
HB = where.DATA + 'hidden/'; SH = where.SHORE
GR, PPM = 640., 104.      # 图里（1344×768）人站的那一行、每米多少像素
class Shore(Shot):
    def __init__(s, cx, wm, W=1120, H=700, gy=.83, spp=40): super().__init__(cx, wm, W, H, gy, spp, cz=2.3, dist=16.); s.burn = []
    def out(s, name):
        """人渲一张透明底的；身上有火就再渲一张黑底的火（名字_火.png），叠的时候往上加。"""
        f = B + 'raw/' + name + '_火.png'; os.path.exists(f) and os.remove(f); super().out(name); s.burn and flames(s, f)
    def plate(s, x0=0., dim=1., flipx=False):
        """x0：人站的 x = 0 对着图里正中往右多少米。"""
        im = Image.open(SH).convert('RGB'); im = im.transpose(Image.FLIP_LEFT_RIGHT) if flipx else im; k = PPM / s.ppm; u = 672 + (s.cx + x0) * PPM; b = [u - s.W / 2 * k, GR - s.gy * k, u + s.W / 2 * k, GR + (s.H - s.gy) * k]
        d = max(0, -b[0]) - max(0, b[2] - 1344); b[0] += d; b[2] += d; assert b[0] > -2 and b[2] < 1346 and b[1] > -3 and b[3] < 771, b; b = np.clip(b, 0, [1344, 768] * 2); o = im.resize((s.W, s.H), Image.BICUBIC, box=tuple(b)); return o if dim == 1 else o.point(lambda v: int(v * dim))
    def lit(s, k=1.):
        c = s.cx; S.world((.62, .66, .72), .30 * k); S.area((c + 7, 6, 4.), (c, 0, 1.2), 1500 * k, 2.6, (1., .90, .74)); S.area((c - 6, 6, 5), (c, 0, 1.4), 700 * k, 3., (.80, .88, 1.)); S.area((c - 4, -8, 6.5), (c, 0, 1.2), 850 * k, 3.6, (.95, .97, 1.)); S.area((c + 5, -7, 2.), (c, 0, 1.), 120 * k, 3., (1., .9, .8))
def _tx(s, k, base, n=None, **a): return s.mat(k, tex=HB + base, nor=HB + n if n else None, **a)
VEL = {'穿': (8.5, 0, 0), '刺': (5., 0, 0), '砍': (2.6, 0, 0), '斜砍': (2.2, 0, 0), '撩': (1.6, 0, .6), '踉跄': (-2.4, 0, 0)}      # 单张图里这个姿势正往哪冲（米每秒），火往反方向甩
ON = {'左臂': ('左护肩', '左上臂', '左前臂'), '右肘': ('右肘', '右上臂', '右前臂'), '兜帽': ('兜帽',), '披风': ('披风左',), '长衣': ('左侧摆', '后摆左', '左前摆')}      # 哪处的火靠哪几块壳撑着，壳没了火也没了
def hid(s, n, at=(0, 0, 0), mirror=False, off=(), only=None, sword=True, ring=True, k=1., fire=1., hist=None, t=2.5, **kw):
    """off：不在身上的壳；only='影' 只剩黑影，'壳' 只剩空壳。fire 火多大（0 不烧）；hist = (每根骨头在哪, 朝哪)，最近 150 格，不写就当他摆着这个姿势往前冲；t 第几秒。"""
    d = npz('hidden'); P = list(d['pieces']); mv = lambda V: s.move(V, at, mirror, k=k, **kw); bod = {'黑影身子'}; line = [i for i, q in enumerate(P) if q.startswith('缝线')]
    drop = set(P.index(q) for q in off) if off else set()
    if only == '影': drop = set(i for i, q in enumerate(P) if q not in bod and q != '战裤')
    if only == '壳': drop = {P.index('黑影身子')}
    g = ~np.isin(d['I'], list(drop)); T, I = d['T'][g], d['I'][g]; ms = [_tx(s, '壳', '整身_底色.jpg', '整身_法线.jpg', emi=HB + '整身_自发光.jpg', es=2.6, rough=.50, spec=.4, val=1.12), _tx(s, '影', '整身_底色.jpg', None, rough=.62, spec=.3)]; mi = np.isin(I, [P.index('黑影身子'), P.index('战裤')] + line).astype(int)
    o = [s.add('隐', mv(d[n + '_V']), T, None, d['UV'], mirror, mi=mi, mats=ms)]
    if sword: o.append(s.add('隐剑', mv(d[n + '_S']), d['ST'], _tx(s, '隐剑', '剑_底色.jpg', '剑_法线.jpg', rough=.35, spec=.5, val=1.2), d['SUV'], mirror))
    if ring: o.append(s.add('隐环', mv(d[n + '_W']), d['RT'], _tx(s, '隐环', '线环_底色.jpg', '线环_法线.jpg', rough=.5), d['RUV'], mirror))
    if fire:
        gone = lambda g: only == '影' or any(q.startswith(a) for q in off for a in ON[g]); w = {g: 0. if g != '剑' and gone(g) else fire * (g != '剑' or .45 * sword) for g in (*ON, '剑')}      # 剑上的火收短一点，不然一挥就像举着面旗
        if hist is None: age = np.arange(150, -1, -1)[:, None, None] / 60; hist = d[n + '_H'][None] - np.array(VEL.get(n, (0, 0, 0))) * .35 * (1 - np.exp(-age / .35)), np.repeat(d[n + '_R'][None], 151, 0)
        s.burn.append((*hist, mv, w, t))
    s.last = mv(d[n + '_p']); return o
_f = {}
def flames(s, fn):
    """火的代码在他自己那套脚本里（boss_hidden/fire.py）：根绑在骨头上，尾巴留在刚才走过的地方。人挖成黑的，挡在后头的火就不会透过来。"""
    if not _f:
        os.environ.setdefault('TAPER_ANIM', where.ANIM); os.environ.setdefault('HB_RIG', HB + '绑骨.npz'); os.environ.setdefault('HB_PACK', HB); sys.path += [where.HIDDEN, where.ANIM]; import fire; from rig import Rig; _f.update(m=fire, F=fire.Fire(Rig()))
    F, sc = _f['F'], bpy.context.scene
    for o in sc.objects:
        if o.type == 'LIGHT' or o.is_shadow_catcher: o.hide_render = True
        elif o.type == 'MESH': o.is_holdout = True
    for H, R, mv, w, t in s.burn:
        F.clear(); F.power.update(w); [F.feed(dict(head=h, Rw=r)) for h, r in zip(H, R)]; F.t = t + 2.5; O = mv(np.zeros((1, 3)))[0]; M = (mv(np.eye(3)) - O).T; q = _f['m'].Sheets(F, HB + '火苗.jpg', power=1.5); q.update(np.linalg.solve(M, np.array([s.cx, -s.dist, s.cz]) - O)); q.ob.matrix_world = Matrix([[*M[i], O[i]] for i in range(3)] + [[0, 0, 0, 1]])      # 直接给列表的话 Blender 会当成按列排
    S.world((0, 0, 0), 0.); sc.render.film_transparent = False; sc.cycles.samples = 8; sc.cycles.use_denoising = False; S.render(fn)
def ringat(s, c, R, tilt=0., yaw=0., th=1.4, cut=None, y=0.):
    """线环摆成一个大圆：圆心 (x, z)，半径 R，圆面朝镜头；tilt 往里躺多少度，th 粗几倍；cut = 只留一段（起、止角度）。"""
    d = npz('hidden'); V = d['站_W'].astype(float); C = V.mean(0); u, e, w = np.linalg.svd(V - C, full_matrices=False); a, b, nn = w; q = (V - C); x, z, h = q @ a, q @ b, q @ nn; r = np.hypot(x, z); t = np.arctan2(z, x); r0 = .73; rr = R + (r - r0) * th; X = np.stack([rr * np.cos(t), h * th, rr * np.sin(t)], 1)
    A = np.radians(tilt); X = X @ np.array([[1, 0, 0], [0, np.cos(A), np.sin(A)], [0, -np.sin(A), np.cos(A)]]); X = Shot.move(X, (0, 0, 0), yaw=yaw); T = d['RT']
    if cut: m = np.degrees(t[T].mean(1)) % 360; T = T[(m - cut[0]) % 360 < (cut[1] - cut[0])]
    return s.add('环', X + [c[0], y, c[1]], T, _tx(s, '隐环', '线环_底色.jpg', '线环_法线.jpg', rough=.5), d['RUV'])
def piece(s, nm, at, rot=(0, 0, 0), k=1., rest=False):
    d = npz('hidden'); i = list(d['pieces']).index(nm); T = d['T'][d['I'] == i]; q, r = np.unique(T, return_inverse=True); V = d['站_V'][q].astype(float); V = (V - V.mean(0)) * k
    for ax, a in zip((0, 1, 2), np.radians(rot)): c, z = np.cos(a), np.sin(a); M = {0: [[1, 0, 0], [0, c, -z], [0, z, c]], 1: [[c, 0, z], [0, 1, 0], [-z, 0, c]], 2: [[c, -z, 0], [z, c, 0], [0, 0, 1]]}[ax]; V = V @ np.array(M).T
    if rest: V[:, 2] -= V[:, 2].min()
    return s.add('壳片', V + np.asarray(at, float), r.reshape(-1, 3), _tx(s, '壳', '整身_底色.jpg', '整身_法线.jpg', rough=.50, spec=.4, val=1.12), d['UV'][q])
Shot.hid, Shot.ringat, Shot.piece = hid, ringat, piece
def flipw(c, n, gy, a=.42, amp=3., seed=2):
    """浅水里的倒影：翻下去，一行一行左右晃。"""
    im = Image.open(B + 'raw/' + n + '.png').convert('RGBA'); W, H = im.size; gy = int(round(gy)); h = H - gy; q = np.asarray(im)[max(0, gy - h):gy][::-1].astype('f4'); r = np.random.default_rng(seed); y = np.arange(len(q)); K = W / 1120
    sh = sum(np.sin(y / (p * K) + r.uniform(0, 6)) * amp * K * w * (.3 + y / (90 * K)) for p, w in ((3.1, .5), (5.7, .8), (11., .7))); x = np.arange(W); o = np.zeros((H, W, 4), 'f4')
    for k in y: j = np.clip(x + int(round(sh[k])), 0, W - 1); o[gy + k] = q[k][j]
    o[..., 3] *= a * np.clip(1 - (np.arange(H) - gy) / (h * 1.5), 0, 1)[:, None]; c.im.alpha_composite(Image.fromarray(o.astype('u1'), 'RGBA').filter(ImageFilter.GaussianBlur(.9 * K)))
    f = c.fire(n)
    if f: q = f.crop((0, max(0, gy - h), W, gy)).transpose(Image.FLIP_TOP_BOTTOM); z = Image.new('RGB', (W, H)); z.paste(q, (0, gy)); c.light(z, a * .8, .3)
    return c
def rip(c, s, x, r=.5, n=3, a=.6, y=0., col=(236, 240, 246)):
    """脚边一圈圈水纹。"""
    from comp import ring
    for k in range(n): X = ring(s.px, (x, y), r * (.55 + .5 * k), r * (.55 + .5 * k), 0, 360, 0., 60); c.line(X, 1.6 * c.W / 1120, col, a / (1 + .8 * k), (1, .5), taper=False)
    return c
def moon(c, p, R, face=0., wide=100., th=.24, sq=1., a=1., seed=3, feather=1., big=.62, up=1):
    """新月剑气（照用户给的那张）：里侧一道白净的刃，两头拖得又长又尖；最厚的地方外侧碎成一片片蜡壳，顺着弧往上飘，缝里透金光。
    p 圆心，R 半径（像素），face 朝哪边飞（度），big 最厚的地方（0 上头、1 下头），up=-1 碎壳往下飘。"""
    W, H = c.im.size; q = 2; f = np.radians(face); g = np.random.default_rng(seed); N = 120; w0 = np.radians(wide); u0 = np.linspace(0, 1, N); t = (u0 * 2 - 1) * w0; pa, pb = 3.2 * big, 3.2 * (1 - big); tp = u0 ** pa * (1 - u0) ** pb; tp /= tp.max(); fx, fy = np.array([np.cos(f), -np.sin(f)]), np.array([np.sin(f), np.cos(f)]); p = np.asarray(p, float)
    P = lambda tt, r: p + np.outer(np.cos(tt) * r, fx) + np.outer(np.sin(tt) * r * sq, fy); w = R * th * tp; ro = R + w * .25; ri = R - w * .75
    L = Image.new('RGBA', (W * q, H * q), (0, 0, 0, 0)); d = ImageDraw.Draw(L); Au = Image.new('L', (W * q, H * q), 0); da = ImageDraw.Draw(Au); ks = np.arange(int(150 * feather)); g.shuffle(ks)
    for k in range(int(150 * feather)):      # 碎蜡壳：先画远的、飘得开的，后画贴着刃的
        z = 1 - k / (150 * feather); j = int(np.clip(g.normal(N * big, N * .15), 4, N - 5)); b = tp[j]; l = g.uniform(.12, .40) * (.4 + .6 * b) * (.7 + .6 * z); v = np.linspace(0, 1, 9); tt = t[j] - up * l * v; r0 = ro[j] + w[j] * (.75 * z - .35) + R * .012 * g.normal(); rr = r0 + R * g.uniform(.03, .20) * (.35 + .9 * z) * v ** 1.7 * feather; C = P(tt, rr); T = np.gradient(C, axis=0); n = np.stack([-T[:, 1], T[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]; ww = (R * g.uniform(.010, .030) * (.5 + .5 * b) * np.sin(np.pi * np.clip(v * .84 + .16, 0, 1)) ** .9)[:, None]
        m = g.choice([232, 206, 176, 150, 122], p=[.26, .28, .22, .15, .09]); o = int(255 * (1 - .35 * z)); A, D = C + n * ww, C - n * ww; d.polygon([tuple(x * q) for x in np.concatenate([A, D[::-1]])], fill=(m, int(m * .985), int(m * .955), o)); d.polygon([tuple(x * q) for x in np.concatenate([C + n * ww * .1, D[::-1]])], fill=(int(m * .62), int(m * .60), int(m * .58), o))
        if g.random() < .30: da.line([tuple(x * q) for x in A[1:6]], fill=int(255 * g.uniform(.3, .9)), width=max(1, round(R * .006 * q)))
    for k in range(int(46 * feather)): j = int(np.clip(g.normal(N * (big - .10 * up), N * .22), 0, N - 1)); x = P(t[j:j + 1] - up * g.uniform(0, .3), ro[j] + R * g.uniform(.05, .42))[0]; e = R * g.uniform(.003, .012) * q; d.ellipse([x[0] * q - e, x[1] * q - e, x[0] * q + e, x[1] * q + e], fill=(210, 204, 194, 220))
    G = L.resize((W, H), Image.BOX); Au = Au.resize((W, H), Image.BOX); al = G.getchannel('A'); hz = al.filter(ImageFilter.GaussianBlur(R * .07)); Z = Image.new('RGBA', (W, H), (255, 214, 156, 0)); Z.putalpha(hz.point(lambda v: int(v * .42))); c.lay(Z, a); c.lay(G, a)
    for m, col, k in ((Au.filter(ImageFilter.GaussianBlur(R * .018)).point(lambda v: min(255, int(v * 2.2))), (255, 200, 118), .55), (Au, (255, 238, 204), .85)): Z = Image.new('RGBA', (W, H), (*col, 0)); Z.putalpha(m); c.lay(Z, k * a)
    bl = Image.new('RGBA', (W * q, H * q), (0, 0, 0, 0)); d = ImageDraw.Draw(bl)
    for k in range(14):      # 刃：里外两条边亮，中间带一点灰，像磨过的蜡
        e0, e1 = k / 14, (k + 1) / 14; I0, I1 = P(t, ro + (ri - ro) * e0), P(t, ro + (ri - ro) * e1); v = 255 - int(44 * np.exp(-((e0 - .42) / .20) ** 2)) - int(16 * e0); d.polygon([tuple(x * q) for x in I0] + [tuple(x * q) for x in I1[::-1]], fill=(v, int(v * .99), int(v * .965), 255))
    d.line([tuple(x * q) for x in P(t, R)], fill=(255, 254, 250, 255), width=max(1, round(R * .010 * q))); bl = bl.resize((W, H), Image.BOX); m = bl.getchannel('A')
    for bb, k, col in ((R * .16, .8, (255, 222, 170)), (R * .035, .8, (255, 246, 228))): Z = Image.new('RGBA', (W, H), (*col, 0)); Z.putalpha(m.filter(ImageFilter.GaussianBlur(bb)).point(lambda v: min(255, int(v * 1.5)))); c.lay(Z, k * a)
    return c.lay(bl, a)
def swell(c, s, y, h, lean=.35, seed=1, a=1., x0=-99., x1=99., curls=7, warm=.35, drops=90, lum=1., refl=.3, tw=1.):
    """劈开的海：一整面水被掀起来（画的）。y 离走道多远，h(x) 每处多高（米），lean 浪头往右歪多少。"""
    from scipy.ndimage import map_coordinates, gaussian_filter
    W, H = c.im.size; g = np.random.default_rng(seed); O = s.px([[0, y, 0], [1, y, 0], [0, y, 1]]); u0, v0 = O[0]; k = O[1][0] - u0; kz = v0 - O[2][1]; gr = g.random((64, 64)); gr2 = g.random((64, 64))
    X, Z = np.meshgrid((np.arange(W) - u0) / k, (v0 - np.arange(int(np.ceil(v0)))) / kz); X0 = X[0]; hx = np.array([h(v) if x0 < v < x1 else 0. for v in X0]); hm = hx.max()
    nz = lambda G, x, z, o=1: map_coordinates(G, [z % 64, x % 64], order=o, mode='grid-wrap'); fb = lambda G, x, z: .55 * nz(G, x, z, 3) + .28 * nz(G, 2.1 * x + 7, 2.1 * z + 3) + .17 * nz(G, 4.3 * x + 1, 4.3 * z + 9)
    Xs, Zs = X.copy(), Z.copy()
    for i in range(curls):      # 浪头打卷
        cx = g.uniform(max(x0, X0[0]), min(x1, X0[-1])); ch = np.interp(cx, X0, hx); 
        if ch < .25: continue
        r0 = ch * g.uniform(.16, .30); cz = ch * g.uniform(.74, .98); dx, dz = Xs - cx, Zs - cz; an = tw * g.uniform(1.4, 2.6) * np.sign(lean) * np.exp(-(dx * dx + dz * dz) / r0 ** 2); co, si = np.cos(an), np.sin(an); Xs, Zs = cx + co * dx - si * dz, cz + si * dx + co * dz
    Xs = Xs - lean * np.clip(Zs, 0, None) ** 1.5 / max(hm, .5) ** .5; hh = np.interp(Xs, X0, hx); hh = hh * (.62 + .55 * nz(gr, Xs * .55, Xs * 0 + 5.5, 3) + .34 * nz(gr, Xs * 1.5, Xs * 0 + 11.5, 3) + .20 * nz(gr, Xs * 4.2 + .6 * Zs, Xs * 0 + 23.5)); v = Zs / np.maximum(hh, 1e-3)
    ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1)); tx = fb(gr2, X * 2.6, Z * 2.6); st = fb(gr, Xs * 5.5 + .5 * tx, Zs * .55 + 30); fi = fb(gr2, Xs * 15 + tx, Zs * 1.6 + 40); dens = ss(1.02, .84, v + .34 * (tx - .5) + .22 * (fi - .5)) * (hx.max() > 0) * ss(.03, .12, hh)
    fo = ss(.60, .98, v + .55 * (tx - .5) + .30 * (fi - .5)); rib = ss(.52, .80, st * .7 + fi * .3 + .10 * v); bas = ss(.16, .0, Z / max(hm, .3) + .10 * (tx - .5)); f = np.clip(fo * (.55 + .6 * fi) + .62 * rib * (.35 + .65 * v.clip(0, 1)) + .75 * bas, 0, 1)
    deep, mid, foam = np.array([58, 62, 68.]), np.array([128, 130, 132.]), np.array([238, 236, 230.]); b = ss(.25, .75, st)[..., None]; I = deep * (1 - b) + mid * b; I = I * (1 - f[..., None]) + foam * f[..., None]; sh = (.86 + .28 * ss(.0, 1., v))[..., None]; wm = warm * np.clip((X - X0[0]) / (X0[-1] - X0[0]), 0, 1)[..., None] * ss(.2, 1., v)[..., None]; I = I * sh * lum * (1 - wm * np.array([0., .10, .28])) + wm * np.array([26, 16, 0.])
    ft = Z - .16 * (fb(gr, X * 1.7, X * 0 + 50) - .3) * min(hm, 1.5); al = np.clip(dens * (.70 + .34 * f), 0, 1) * ss(-.02, .10 * min(hm, 1.5) + .02, ft + .05 * (fi - .5)) * 255 * a; im = Image.fromarray(np.clip(np.dstack([I, al]), 0, 255).astype('u1'), 'RGBA'); full = Image.new('RGBA', (W, H), (0, 0, 0, 0)); full.paste(im, (0, 0))
    if refl: r = im.transpose(Image.FLIP_TOP_BOTTOM); z = Image.new('RGBA', (W, H), (0, 0, 0, 0)); z.paste(r, (0, im.height)); q = np.asarray(z).astype('f4'); q[..., 3] *= refl * (np.clip(1 - (np.arange(H) - im.height) / (H * .30), 0, 1) * np.clip((np.arange(H) - im.height) / (H * .02), 0, 1))[:, None]; c.lay(Image.fromarray(q.astype('u1'), 'RGBA').filter(ImageFilter.GaussianBlur(2.2 * W / 1120)))
    hz = full.getchannel('A').filter(ImageFilter.GaussianBlur(9 * W / 1120)); m = Image.new('RGBA', (W, H), (206, 206, 202, 0)); m.putalpha(hz.point(lambda q: int(q * .30))); c.lay(m, a); c.lay(full)
    fl = np.exp(-((np.arange(H)[:, None] - v0 + 5 * W / 1120 * np.sin(np.arange(W)[None] / 37. * 1120 / W + seed)) / (5.5 * W / 1120)) ** 2) * np.clip(np.interp(X0, X0, hx) / .4, 0, 1)[None] * (.25 + .75 * ss(.35, .7, map_coordinates(gr2, [np.zeros((H, W)) + 3.3, np.broadcast_to(X0[None] * 5 % 64, (H, W))], order=1, mode='grid-wrap'))); m = Image.new('RGBA', (W, H), (236, 234, 228, 0)); m.putalpha(Image.fromarray(np.clip(fl * 170 * a, 0, 255).astype('u1'))); c.lay(m)
    if drops:
        L = Image.new('L', (W * 2, H * 2), 0); d = ImageDraw.Draw(L); lv = [i for i in range(0, W, 2) if hx[i] > .3]
        for i in g.choice(lv, drops * 3) if lv else []:
            top = hx[i] * g.uniform(.8, 1.12); e = g.exponential(.16) * hx[i] ** .5; x, z = X0[i] + lean * top ** 1.5 / max(hm, .5) ** .5 + g.normal(0, .06) + lean * e, top + e; rr = g.uniform(.7, 3.0) * W / 1120 * (1 if g.random() < .85 else 1.7); q = (u0 + x * k, v0 - z * kz); d.ellipse([q[0] * 2 - rr, q[1] * 2 - rr * g.uniform(1, 1.7), q[0] * 2 + rr, q[1] * 2 + rr], fill=int(g.uniform(110, 240) * a))
        m = Image.new('RGBA', (W, H), (240, 238, 232, 0)); m.putalpha(L.resize((W, H), Image.BOX)); c.lay(m)
    return c
