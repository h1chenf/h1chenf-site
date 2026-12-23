"""分镜里放彩窗大盾白骑士：Shot.knight() 摆他，Shot.window()/spear() 单独摆窗和枪，cast() 把窗上的彩光照着光源投到地上、墙上，shaft() 光柱。场地借双拱大殿的暗场。"""
import sys, numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance
from rend import Shot, S, B, vc, vcmat, npz
from twin_rend import Hall, flip
from knight_fit import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull
import bpy
IX = {n: i for i, n in enumerate(N)}; PANES = [n[3:] for n in N if n.startswith('玻璃_')]; SG = J['握把_L']
TEX = D + 'tex/'; _c, _t = {}, {}
def shards(F, n):
    """一格里互不相连的小片：每个点属于第几片。"""
    return connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(n, n)), directed=False)
def petals():
    """每格的玻璃：点、面、每个点的颜色（贴图上它那一小片的平均色，提亮一点当透过来的光）。"""
    if _c: return _c
    A = np.asarray(Image.open(TEX + '彩窗_底色.png').convert('RGB'), 'f4') / 255; h, w = A.shape[:2]
    for n in PANES:
        i = IX['玻璃_' + n]; V, F, u = M[f'V{i}'], M[f'F{i}'], M[f'U{i}'].mean(1); k, lab = shards(F, len(V)); c = A[((1 - u[:, 1]) * h).astype(int).clip(0, h - 1), (u[:, 0] * w).astype(int).clip(0, w - 1)]; f = lab[F[:, 0]]
        col = np.stack([np.bincount(f, c[:, q], k) for q in range(3)], 1) / np.maximum(np.bincount(f, minlength=k), 1)[:, None]; _c[n] = (V, F, np.clip(col * 1.22, 0, 1)[lab])
    return _c
PX = 460; TX0, TZ0, TW_, TH_ = .29, -.06, 1.08, 4.36
def tex():
    """整扇窗正面摊平：透过来的光什么颜色（成品那张光斑）、哪一格（1 起）、窗框的影子。"""
    if _t: return _t['rgb'], _t['id'], _t['fr']
    q = 2; W, H = int(TW_ * PX * q), int(TH_ * PX * q); I = Image.new('L', (W, H)); R = Image.new('L', (W, H)); di, dr = ImageDraw.Draw(I), ImageDraw.Draw(R); uv = lambda V: np.stack([(V[:, 0] - TX0) * PX * q, (TZ0 + TH_ - V[:, 2]) * PX * q], 1)
    for n in N:
        if n in ('盾框', '花窗格') or n.startswith('窗芯_'): U = uv(M[f'V{IX[n]}']); [dr.polygon([tuple(p) for p in U[t]], fill=255) for t in M[f'F{IX[n]}']]
    for k, (n, (V, F, C)) in enumerate(petals().items()): U = uv(V); [di.polygon([tuple(p) for p in U[t]], fill=k + 1) for t in F]
    G = Image.open(D + '彩窗_光斑.png').convert('RGB'); y = np.flatnonzero(np.asarray(G).max((1, 2)) > 15); G = ImageEnhance.Color(G.crop((0, y[0], G.width, y[-1] + 1)).point(lambda v: int(255 * (v / 255) ** 1.4))).enhance(1.8); P = np.concatenate([v[0] for v in petals().values()]); a, b = uv(P[[P[:, 0].argmin(), P[:, 2].argmax()]])[[0, 1], [0, 1]], uv(P[[P[:, 0].argmax(), P[:, 2].argmin()]])[[0, 1], [0, 1]]      # 光斑正好盖住全部玻璃；颜色压深一点，不然照到地上一片白
    a, b = (np.round(v / q).astype(int) for v in (a, b)); A = Image.new('RGB', (W // q, H // q)); A.paste(G.resize(tuple(int(v) for v in b - a), Image.LANCZOS), tuple(int(v) for v in a))
    _t['rgb'] = np.asarray(A); _t['id'] = np.asarray(I.resize((W // q, H // q), Image.NEAREST)); _t['fr'] = np.asarray(R.resize((W // q, H // q), Image.BOX)); return tex()
def hull(n): V = petals()[n][0]; return V[ConvexHull(V[:, [0, 2]]).vertices]
def hole_mask():
    if 'hole' in _t: return _t['hole']
    tex(); H, W = _t['id'].shape; I = Image.new('L', (W, H)); d = ImageDraw.Draw(I)
    for k, n in enumerate(PANES): h = hull(n); d.polygon([((v[0] - TX0) * PX, (TZ0 + TH_ - v[2]) * PX) for v in h], fill=k + 1)
    _t['hole'] = np.asarray(I); return _t['hole']
class Win:
    """窗的位置：G 握把在哪，n 正面朝哪，u 上头朝哪。"""
    def __init__(w, G, n=(1, 0, 0), u=(0, 0, 1)): w.G, w.R = np.asarray(G, float), shield_R(n, u); w.n = -w.R[:, 1]
    def at(w, x): return w.G + (np.asarray(x, float) - SG) @ w.R.T
    def pane(w, n): return w.at(petals()[n][0].mean(0))
    @staticmethod
    def tip(P, n=(1, 0, 0), u=(0, 0, 1)): R = shield_R(n, u); return Win(np.asarray(P, float) - (np.array([.83, SG[1], -.02]) - SG) @ R.T, n, u)      # 窗尖顶在 P 上
def kmat(s): f = TEX + '白骑士_'; return s.mat('骑士', tex=f + '底色.jpg', nor=f + '法线.jpg', orm=f + '遮挡粗糙金属.jpg', ao=1.4, spec=.5)
def gmat(s, es=2.2, clear=.42):
    """玻璃：自己发一点光，也透得过去；点上的颜色 Col 用来把某一格调暗。"""
    if '玻璃' in s.m: return s.m['玻璃']
    m = bpy.data.materials.new('玻璃'); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); L = T.links.new; new = T.nodes.new; im = new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEX + '彩窗_底色.png', check_existing=True); h = new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = 1.35; h.inputs['Value'].default_value = 1.7; L(im.outputs[0], h.inputs['Color']); v = new('ShaderNodeVertexColor'); v.layer_name = 'Col'; x = new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; L(h.outputs[0], x.inputs[0]); L(v.outputs[0], x.inputs[1])
    e = new('ShaderNodeEmission'); e.inputs[1].default_value = es; L(x.outputs[0], e.inputs[0]); t = new('ShaderNodeBsdfTransparent'); L(x.outputs[0], t.inputs[0]); gl = new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .12; a = new('ShaderNodeMixShader'); a.inputs[0].default_value = clear; L(e.outputs[0], a.inputs[1]); L(t.outputs[0], a.inputs[2]); b = new('ShaderNodeMixShader'); b.inputs[0].default_value = .06; L(a.outputs[0], b.inputs[1]); L(gl.outputs[0], b.inputs[2]); o = new('ShaderNodeOutputMaterial'); L(b.outputs[0], o.inputs[0]); s.m['玻璃'] = m; return m
def parts(s, O, Nn, at, mirror, skip=(), es=2.2, dark=(), **k):
    """O、Nn：件名 → 摆好的点、法线。玻璃单独一个物体，别的并成一个。"""
    cat = lambda A, L: np.concatenate([A[n] for n in L]); mv = lambda V: s.move(V, at, mirror, **k)
    for glass in (False, True):
        L = [n for n in O if n not in skip and n.startswith('玻璃_') == glass]
        if not L: continue
        c = np.cumsum([0] + [len(O[n]) for n in L]); F = np.concatenate([M[f'F{IX[n]}'] + c[i] for i, n in enumerate(L)]); U = np.concatenate([M[f'U{IX[n]}'] for n in L]); o = s.add('玻璃' if glass else '骑士', mv(cat(O, L)), F, gmat(s, es) if glass else kmat(s), U, mirror, vn=mv(cat(Nn, L)) - mv(np.zeros((1, 3))))
        if glass: vc(o, np.repeat([[.03 if n[3:] in dark else 1.] * 3 + [1.] for n in L], np.diff(c), 0)); o.visible_shadow = False
def gone(off): return [f'{a}_{n}' for n in off for a in ('玻璃', '窗芯')]
WIN = [n for n in N if PART[IX[n]] == '盾']
def knight(s, P, at=(0, 0, 0), mirror=False, lance=True, shield=True, off=(), dark=(), es=2.2, warn='', **k):
    O, K = skin(P, warn); Nn = normals(P, O); s.K = K; O['骑枪'] = O['骑枪'] + K['RwR'][:, 2] * P.get('ls', 0.); sk = gone(off) + ([] if lance else ['骑枪']) + ([] if shield else WIN); parts(s, O, Nn, at, mirror, sk, es, dark, **k); mv = lambda x: s.move(np.asarray(x, float)[None], at, mirror, **k)[0]; T = K['T']; s.tipw = mv(T['hnR'](np.array([[-.7476, -.3123, 4.38 + P.get('ls', 0.)]]))[0]); s.butt = mv(T['hnR'](np.array([[-.7476, -.3123, -.02 + P.get('ls', 0.)]]))[0]); s.kp = {q: mv(v) for q, v in K.items() if np.shape(v) == (3,)}
    if shield: w = Win(K['手L'], P['sn'], P.get('su', (0, 0, 1))); Y = Rz(k.get('yaw', 0.)); w.G = Y @ w.G + np.asarray(at, float); w.R = Y @ w.R; w.n = Y @ w.n; assert not mirror; s.win = w
    return K
def window(s, w, off=(), dark=(), es=2.2): parts(s, {n: w.at(M[f'V{IX[n]}']) for n in WIN}, {n: M[f'N{IX[n]}'] @ w.R.T for n in WIN}, (0, 0, 0), False, gone(off), es, dark); s.win = w
def spear(s, tip, d):
    """单独一杆枪：枪尖在 tip，枪尖朝 d。"""
    d = unit(d); R = swing([0, 0, 1], d); i = IX['骑枪']; g = J['握把_R']; s.add('骑枪', np.asarray(tip, float) + (M[f'V{i}'] - np.array([g[0], g[1], 4.38])) @ R.T, M[f'F{i}'], kmat(s), M[f'U{i}'], vn=M[f'N{i}'] @ R.T)
Shot.knight, Shot.window, Shot.spear = knight, window, spear
def rays(s, plane='floor', yw=8.5):
    y, x = np.mgrid[0:s.H, 0:s.W].astype('f4'); x = x + .5; y = y + .5; cxp = s.W / 2 - s.cx * s.ppm
    with np.errstate(all='ignore'):
        if plane == 'floor': k = (y - s.hor) / s.cz; Y = s.f / k - s.dist; X = (x - cxp) / k; ok = (k > 0) & (Y < yw) & (Y > -s.dist + 1); return np.stack([X, Y, np.zeros_like(X)], -1), ok
        k = s.f / (s.dist + yw); X = (x - cxp) / k; Z = s.cz - (y - s.hor) / k; return np.stack([X, np.full_like(X, yw), Z], -1), Z > .0
def sample(P, ok, w, L, off=(), dark=(), rgb0=None):
    """P 每个点往光源 L 看过去，穿过窗上哪一点，那一点什么颜色。"""
    rgb, idm, fr = tex(); rgb = rgb if rgb0 is None else rgb0; hm = hole_mask(); d = np.asarray(L, float) - P; o = w.at([SG[0], -.46, SG[2]]); den = d @ w.n; t = ((o - P) @ w.n) / np.where(np.abs(den) < 1e-6, 1e-6, den); hit = ok & (t > 1e-3) & (t < 1); q = (P + d * t[..., None] - w.G) @ w.R + SG; u = (q[..., 0] - TX0) * PX; v = (TZ0 + TH_ - q[..., 2]) * PX; hit &= (u >= 0) & (v >= 0) & (u < rgb.shape[1] - 1) & (v < rgb.shape[0] - 1); u = np.where(hit, u, 0).astype(int); v = np.where(hit, v, 0).astype(int); c = rgb[v, u].astype('f4') / 255; i = idm[v, u]; h = hm[v, u]; sh = np.maximum(fr[v, u] / 255., (h > 0)) * hit
    for n in off: c[h == PANES.index(n) + 1] = (1., .97, .90)
    for n in dark: c[h == PANES.index(n) + 1] = 0
    return c * hit[..., None], sh
def cast(im, s, w, L, off=(), dark=(), g=1.9, amb=.10, blur=1.1, wall=None, shade=.45, fall=0., halo=.5, wallg=.6, mask=None, ss_=2, rgb0=None):
    """底图上投彩光：先压下窗影，再把花照上去。"""
    from types import SimpleNamespace as NS
    a = np.asarray(im.convert('RGB'), 'f4') / 255; k = ss_; big = NS(W=s.W * k, H=s.H * k, hor=s.hor * k, cz=s.cz, f=s.f * k, dist=s.dist, ppm=s.ppm * k, cx=s.cx); T = np.zeros(a.shape, 'f4'); Z = np.zeros(a.shape[:2], 'f4'); dn = lambda x: x.reshape(s.H, k, s.W, k, *x.shape[2:]).mean((1, 3))
    for pl, gg in (('floor', 1.), ('wall', wallg)) if wall else (('floor', 1.),):
        P, ok = rays(big, pl, wall or 60.); c, sh = sample(P, ok, w, L, off, dark, rgb0); q = dn(c); f = 1 / (1 + fall * np.linalg.norm(dn(P) - w.G, axis=-1)) if fall else 1.; T += q * gg * (f[..., None] if fall else 1.); Z = np.maximum(Z, dn(sh))
    b = lambda x, r: np.asarray(Image.fromarray(np.clip(x * 255, 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(r * s.W / 1120)), 'f4') / 255
    T = b(T, blur); hl = b(T, 16) * halo; Z = b(Z, 2.)[..., None]; m = 1 if mask is None else mask[..., None]; a = a * (1 - shade * Z * m) ; lum = a.max(-1, keepdims=True); o = a + (T * (g * (.25 + lum) + amb) + hl * (.25 + .5 * lum)) * m; o = 1 - np.exp(-1.25 * o * (1 + .25 * o)) * 1. if False else np.where(o > .8, .8 + .2 * np.tanh((o - .8) / .2), o); return Image.fromarray(np.clip(o * 255, 0, 255).astype('u1')), T
def onfloor(P, L, yw=60.):
    P, L = np.asarray(P, float), np.asarray(L, float); d = P - L; t = L[2] / np.where(d[..., 2] > -1e-3, -1e-3, d[..., 2]) * -1; q = L + d * np.abs(t)[..., None]; return q
def shaft(c, s, w, L, off=(), dark=(), a=.10, panes=None, blur=7., ln=1.):
    """光柱：每一格从窗上到地上拉一条。"""
    A = np.zeros((s.H, s.W, 3), 'f4')
    for n in panes or PANES:
        if n in dark: continue
        h = w.at(hull(n)); q = onfloor(h, L); q = h + (q - h) * ln; far = np.linalg.norm(q - h, axis=1).max()
        if far > 14: q = h + (q - h) * (14 / far)
        X = np.concatenate([s.px(h), s.px(q)]); X = np.clip(X, -3000, 4000); v = ConvexHull(X).vertices; I = Image.new('L', (s.W, s.H)); ImageDraw.Draw(I).polygon([tuple(p) for p in X[v]], fill=255); col = np.array([1., .95, .84]) * 1.9 if n in off else petals()[n][2].mean(0); A += np.asarray(I, 'f4')[..., None] / 255 * col
    I = Image.fromarray(np.clip(A * a * 255, 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(blur * s.W / 1120)); o = 255 - (255 - np.asarray(c.im.convert('RGB'), 'f4')) * (1 - np.asarray(I, 'f4') / 255); al = c.im.getchannel('A'); c.im = Image.fromarray(np.clip(o, 0, 255).astype('u1')).convert('RGBA'); return c
def glow(c, p, r, col=(214, 228, 255), a=.7, sq=1.):
    y, x = np.mgrid[0:c.H, 0:c.W]; d = np.hypot(x - p[0], (y - p[1]) / sq) / r; m = np.clip(np.exp(-d * d * 2.2) * 255 * a, 0, 255).astype('u1'); G = Image.new('RGBA', c.im.size, (*col, 0)); G.putalpha(Image.fromarray(m)); c.im.alpha_composite(G); return c
def bits(s, w, n, v=(2., 0, .3), k=1., seed=2, dt=.5, grav=.5):
    """碎掉的那格：小片玻璃按 v 飞出去。"""
    V, F, _ = petals()[n]; g = np.random.default_rng(seed); m, lab = shards(F, len(V)); X = w.at(V); v = np.asarray(v, float); O = X.copy(); cc = X.mean(0)
    for j in range(m): q = lab == j; c = X[q].mean(0); t = dt * g.uniform(.25, 1.25); R = ex(g.normal(0, 1, 3) * 2.2); O[q] = c + (X[q] - c) @ R.T * k + v * t + (c - cc) * 2.4 * t + g.normal(0, .12, 3) - [0, 0, grav * t * t]
    O[:, 2] = np.maximum(O[:, 2], .02); o = s.add('碎玻璃', O, F, gmat(s), M[f"U{IX['玻璃_' + n]}"]); vc(o, np.ones((len(V), 4))); return O
def lit(s, k=1., warm=1., key=1.):
    c = s.cx; S.world((.46, .53, .66), .17 * k); S.area((c + 5.5, 5., 3.6), (c, 0, 1.8), 760 * k * warm, 1.8, (1., .74, .47)); S.area((c - 6., 5.5, 6.), (c, 0, 2.2), 900 * k, 2.6, (.72, .83, 1.)); S.area((c - 3, -7.5, 7), (c, 0, 1.8), 520 * k * key, 3., (.82, .90, 1.)); S.area((c + 6, -6, 2.), (c, 0, 1.6), 110 * k, 2., (1., .78, .54))

def rose(im, s, c0, S, plane='floor', yw=7.5, n=12, rot=0., r0=.35, gain=None, off=(), g=1.7, amb=.06, blur=1.3, halo=.6, shade=.3, fade=None, k=2, clear=None):
    """一整朵花窗：把这扇窗绕着 c0 摆成 n 瓣，铺在地上或后墙上。S = 放大几倍，off = [(第几瓣, 哪格)] 漏白光。"""
    from types import SimpleNamespace as NS
    a = np.asarray(im.convert('RGB'), 'f4') / 255; big = NS(W=s.W * k, H=s.H * k, hor=s.hor * k, cz=s.cz, f=s.f * k, dist=s.dist, ppm=s.ppm * k, cx=s.cx); P, ok = rays(big, plane, yw); X = P[..., 0] - c0[0]; Y = (P[..., 1] if plane == 'floor' else P[..., 2]) - c0[1]; r = np.hypot(X, Y); th = np.degrees(np.arctan2(Y, X)) - rot; j = np.round(th / (360 / n)); d = np.radians(th - j * 360 / n); j = (j % n).astype(int)
    rgb, idm, fr = tex(); hm = hole_mask(); u = (.83 + r * np.sin(d) / S - TX0) * PX; v = (TZ0 + TH_ - ((r * np.cos(d)) / S - r0)) * PX; hit = ok & (u >= 0) & (v >= 0) & (u < rgb.shape[1] - 1) & (v < rgb.shape[0] - 1); u = np.where(hit, u, 0).astype(int); v = np.where(hit, v, 0).astype(int); c = rgb[v, u].astype('f4') / 255; h = hm[v, u]; m = np.zeros(j.shape, bool)
    for q, nm in off: m |= (j == q) & (h == PANES.index(nm) + 1) & hit
    gn = np.asarray([1.] * n if gain is None else gain, 'f4')[j] * hit; f = np.exp(-(r / fade) ** 2) if fade else 1.; T = c * (gn * f)[..., None]
    if clear: T *= np.clip((np.hypot(P[..., 0] - clear[0], P[..., 1] - clear[1]) - clear[2]) / .12, 0, 1)[..., None]
    T[m] = (1.25, 1.2, 1.08); sh = np.maximum(fr[v, u] / 255., h > 0) * gn; dn = lambda x: x.reshape(s.H, k, s.W, k, *x.shape[2:]).mean((1, 3)); T, sh = dn(T), dn(sh)
    b = lambda x, q: np.asarray(Image.fromarray(np.clip(x * 200, 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(q * s.W / 1120)), 'f4') / 200
    T = b(T, blur); hl = b(T, 18) * halo; a = a * (1 - shade * b(sh, 2.)[..., None]); lum = a.max(-1, keepdims=True); o = a + T * (g * (.25 + lum) + amb) + hl * (.22 + .5 * lum); o = np.where(o > .8, .8 + .2 * np.tanh((o - .8) / .2), o); return Image.fromarray(np.clip(o * 255, 0, 255).astype('u1')), (j, h, hit)
def cellat(P, c0, S, n=12, rot=0., r0=.35):
    """地上这一点落在第几瓣、哪一格。"""
    X, Y = P[0] - c0[0], P[1] - c0[1]; r = np.hypot(X, Y); th = np.degrees(np.arctan2(Y, X)) - rot; j = int(np.round(th / (360 / n))); d = np.radians(th - j * 360 / n); h = hole_mask()[int((TZ0 + TH_ - (r * np.cos(d) / S - r0)) * PX), int((.83 + r * np.sin(d) / S - TX0) * PX)]; return j % n, PANES[h - 1] if h else None
def saint(raw, box=None, seed=4):
    """把主角的剪影拼成彩窗里的一个人：一片片玻璃、黑铅线、头后面一圈光。返回换过的整窗颜色。"""
    rgb, idm, fr = [x.copy() for x in tex()]; H, W = idm.shape; im = Image.open(B + 'raw/' + raw + '.png').getchannel('A'); im = im.crop(im.getbbox()); hz = 1.95 * PX; k = hz / im.height; im = im.resize((int(im.width * k), int(hz)), Image.LANCZOS); a = np.asarray(im) > 110; x0 = int((.86 - TX0) * PX - a.shape[1] / 2); y0 = int((TZ0 + TH_ - 3.25) * PX); g = np.random.default_rng(seed)
    pts = np.stack([g.uniform(0, a.shape[1], 150), g.uniform(0, a.shape[0], 150)], 1); yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; from scipy.spatial import cKDTree; from scipy.ndimage import binary_erosion, binary_dilation, sobel
    dd, ii = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1), k=2); lead = ((dd[:, 1] - dd[:, 0]) < 3.6).reshape(a.shape); lab = ii[:, 0].reshape(a.shape); pal = np.array([(40, 52, 88), (54, 70, 112), (34, 40, 66), (76, 92, 138), (206, 164, 92)]); col = pal[g.choice(5, 150, p=[.30, .26, .24, .14, .06])][lab]; F = np.where(lead[..., None], 8, col); edge = binary_dilation(a, iterations=5) & ~a
    cy, cx = np.argwhere(a[:int(a.shape[0] * .10)]).mean(0) if a[:int(a.shape[0] * .10)].any() else (20, a.shape[1] / 2); Y, X = np.mgrid[0:H, 0:W]; r = np.hypot(X - (x0 + cx), Y - (y0 + cy + 10)); gl = (idm > 0) | True; hr = PX * .235; m = r < hr; ry = ((np.degrees(np.arctan2(Y - (y0 + cy + 10), X - (x0 + cx))) % 30) < 2.2) & (r > hr * .5); rgb[m] = (246, 206, 128); rgb[m & (ry | (np.abs(r - hr * .72) < 2.2) | (r > hr - 4))] = 10
    ys, xs = np.nonzero(a); q = (ys + y0 >= 0) & (ys + y0 < H) & (xs + x0 >= 0) & (xs + x0 < W); ys, xs = ys[q], xs[q]; rgb[ys + y0, xs + x0] = F[ys, xs]; ys, xs = np.nonzero(edge); q = (xs + x0 >= 0) & (xs + x0 < W); rgb[ys[q] + y0, xs[q] + x0] = 6; return rgb
