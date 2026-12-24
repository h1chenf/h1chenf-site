"""分镜里放双影和白蜡双拱大殿：Shot.twin() 摆一个人，Hall.plate() 切底图（亮、暗、一半一半），refl() 地上的倒影，thorn() 黑白荆棘柱。"""
import sys, numpy as np, where
from PIL import Image, ImageFilter
from rend import Shot, S, B, vc, vcmat, npz
import twin_rig as T
import bpy
HD = where.DATA + 'hall/'; _s = {}
class Hall(Shot):
    """镜头照双拱大殿那条串定的：离人 8.04 米、高 1.426 米。底图是在 x = 0 拍的，人也从 x = 0 看，取景往旁边挪。"""
    def __init__(s, cx, wm, W=1120, H=700, gy=.86, spp=40):
        super().__init__(cx, wm, W, H, gy, spp, cz=1.426, dist=8.04); bpy.data.objects.remove(bpy.context.scene.camera)
        S.camera((0, -s.dist, s.cz), (0, 0, s.cz), lens=36 * s.dist / wm, shift=(cx / wm, (s.hor - H / 2) / W))
    def px(s, p): p = np.asarray(p, float); k = s.f / (s.dist + p[..., 1]); return np.stack([s.W / 2 + p[..., 0] * k - s.cx * s.ppm, s.hor + (s.cz - p[..., 2]) * k], -1)
    def plate(s, mode='亮', edge=0., soft=1.5, name='c0', wmP=18.8, gyP=.86, dim=1.):
        """mode：亮、暗、亮暗（左亮右暗）、暗亮。"""
        def one(t):
            im = Image.open(f'{HD}{name}_{t}.png').convert('RGB'); q = im.width / wmP; x0 = im.width / 2 + (s.cx - s.wm / 2) * q; y0 = im.height * gyP - s.gy / s.ppm * q; b = (x0, y0, x0 + s.wm * q, y0 + s.H / s.ppm * q); assert b[0] > -2 and b[1] > -2 and b[2] < im.width + 2 and b[3] < im.height + 2, b; return im.resize((s.W, s.H), Image.LANCZOS, box=tuple(np.clip(b, 0, [im.width, im.height] * 2)))
        if len(mode) == 1: o = one(mode)
        else: x = (np.arange(s.W) - s.px([edge, 0, 0])[0]) / (soft * s.ppm) * .5 + .5; m = np.clip(x, 0, 1); m = m * m * (3 - 2 * m); o = Image.composite(one(mode[1]), one(mode[0]), Image.fromarray(np.repeat((m * 255).astype('u1')[None], s.H, 0)))
        return o if dim == 1 else o.point(lambda v: int(v * dim))
    def lit(s, m, k=1.):
        c = s.cx
        if m == '亮': S.world((.93, .96, 1.), .62 * k); S.area((0, 6, 12), (c, 0, 1.4), 3600 * k, 7., (.96, .98, 1.)); S.area((c - 4, -7, 6), (c, 0, 1.4), 760 * k, 4., (1., 1., 1.))
        else: S.world((.50, .56, .68), .15 * k); S.area((c + 5.5, 5., 3.4), (c, 0, 1.4), 620 * k, 1.6, (1., .72, .44)); S.area((c - 6., 5.5, 5.), (c, 0, 1.5), 560 * k, 2.4, (.70, .82, 1.)); S.area((c - 3, -7, 6), (c, 0, 1.4), 300 * k, 3., (.80, .88, 1.)); S.area((c + 6, -6, 2.), (c, 0, 1.2), 90 * k, 2., (1., .76, .50))
def _tm(s, k, **a): f = f'{T.D}tex/{k}_'; return s.mat('双' + k + ('亮' if a else ''), tex=f + '底色.jpg', nor=f + '法线.jpg', orm=f + '遮挡粗糙金属.jpg', spec=.5, **(dict(emi=f + '底色.jpg', es=a['es']) if a else {}))
def sword(s, who, G, u, z, at=(0, 0, 0), mirror=False, **k):
    """一把剑：握把当中在 G，剑尖朝 u，宽面朝 z。瓷白是她的，暗银是他的。回剑尖在哪。"""
    if who not in _s: _s[who] = dict(np.load(f'{T.D}剑{who}.npz'))
    q = _s[who]; u = np.asarray(u, float) / np.linalg.norm(u); z = np.asarray(z, float); z = z - u * (z @ u); z /= np.linalg.norm(z); M = np.stack([np.cross(u, z), u, z]); mv = lambda X: s.move(X, at, mirror, **k)
    s.add('剑' + who, mv(np.asarray(G, float) + q['V'] @ M), q['F'], _tm(s, '剑' + who), q['UV'], mirror, vn=mv(q['N'] @ M) - mv(np.zeros((1, 3)))); return mv(np.asarray(G, float) + u * T.TIP)
def body(s, who, V, N, keep=None, mirror=False, cam=True, ink=False):
    """一个人的网格，点和法线已经摆好。keep：留哪些面。面具自己带一点亮，暗处也认得出那半张脸。
    ink：只画纹路（白的是纹）：她身上的裂口，他身上的白线和那半张面具。"""
    z = T.data(who); F, U = z['F'], z['FUV']; L = z['L'][F[:, 0]]; mi = np.isin(L, ('半面具', '面具线脚')).astype(int)
    if keep is not None: F, U, mi = F[keep], U[keep], mi[keep]
    if ink: ms = [s.mat('纹' + who, col=(0, 0, 0), spec=0., rough=1., emi=T.D + {'女': '裂口遮罩_她.png', '男': '缝线遮罩_他.png'}[who])] + [s.mat('纹白', col=(0, 0, 0), spec=0., emit=(1., 1., 1.))] * (who == '男')
    else: ms = [_tm(s, who)] + [_tm(s, who, es=.14)] * (who == '男')
    return s.add('双' + who, V, F, None, U, mirror, cam, mi=mi, mats=ms, vn=N)
def twin(s, n, at=(0, 0, 0), mirror=False, blade=True, who=None, cut=None, swho=None, only=None, ink=False, **k):
    """摆一个人。blade 手里有没有剑，swho 拿的是谁的剑；cut(面在哪, 骨头在哪) 只留一部分，only 只留哪几件。"""
    who = who or n[0]; d = npz('twin'); q = n + who if n[0] == '合' else n; h = d[q + '_h']; V, N = T.skin(who, h, d[q + '_R']); mv = lambda X: s.move(X, at, mirror, **k); z = T.data(who); keep = None
    if only: keep = np.isin(z['L'][z['F'][:, 0]], only)
    if cut is not None: keep = cut(V[z['F']].mean(1), h)
    o = body(s, who, mv(V), mv(N) - mv(np.zeros((1, 3))), keep, mirror, ink=ink); s.last = mv(d[q + '_p']); s.tips = []
    if blade:
        for G, u, w in d[q + '_g']: s.tips.append(sword(s, swho or who, G, u, w, at, mirror, **k))
    return o
Shot.twin, Shot.sword, Shot.body = twin, sword, body
def flip(c, n, gy, a=.42, blur=1.6):
    """把一层人物照着地面线翻下去，淡掉、抹一点：镜面地上的倒影。"""
    im = Image.open(B + 'raw/' + n + '.png').convert('RGBA'); W, H = im.size; gy = int(round(gy)); h = H - gy; q = im.crop((0, max(0, gy - h), W, gy)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(blur * W / 1120)); g = np.linspace(a, a * .25, q.height)[:, None]; A = np.asarray(q.getchannel('A'), 'f4') * g; q.putalpha(Image.fromarray(A.astype('u1'))); o = Image.new('RGBA', im.size); o.paste(q, (0, gy)); c.im.alpha_composite(o); return c
def fade(n, a, gain=1.):
    """人淡到 a，只有纹路（名字纹.png，见 body 的 ink）还是实的。回 (人, 只剩纹路的一层，黑底)。"""
    im = Image.open(f'{B}raw/{n}.png').convert('RGBA'); k = Image.open(f'{B}raw/{n}纹.png').convert('RGBA'); al = np.asarray(im.getchannel('A'), 'f4'); m = np.clip(np.asarray(k.convert('RGB').getchannel('G'), 'f4') / 255 * gain, 0, 1) * np.asarray(k.getchannel('A'), 'f4') / 255
    im.putalpha(Image.fromarray((al * (a + (1 - a) * m)).astype('u1'))); return im, Image.fromarray(np.repeat((m * 255).astype('u1')[..., None], 3, 2))
def thorn(s, at, h=3.6, dark=False, ph=0., seed=1, r0=.13, R=.22, tw=1.5):
    """一根拧着的荆棘柱：下粗上尖，身上长刺。"""
    g = np.random.default_rng(seed); n, m = 90, 10; t = np.linspace(0, 1, n); P = np.stack([R * (1 - t * .55) * np.cos(ph + tw * 2 * np.pi * t), R * (1 - t * .55) * np.sin(ph + tw * 2 * np.pi * t), h * t], 1); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, [0, 0, 1.]); N /= np.linalg.norm(N, axis=1)[:, None]; M = np.cross(T, N)
    rr = r0 * np.where(t < .8, 1 - .45 * t, (1 - .45 * .8) * (1 - (t - .8) / .2) ** 1.1) * (1 + .12 * np.sin(t * 50)) + .001; a = np.arange(m) * 2 * np.pi / m; V = [(P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * M[:, None])).reshape(-1, 3)]; F = [[(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m), (i * m + j, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)] for i in range(n - 1) for j in range(m)]; F = [np.array(F).reshape(-1, 3)]; c = n * m
    for k in range(34): i = g.integers(4, int(n * .86)); b = g.uniform(0, 6.28); d = np.cos(b) * N[i] + np.sin(b) * M[i] + [0, 0, .5]; d /= np.linalg.norm(d); l = g.uniform(.12, .34); w = l * .17; u = np.cross(d, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(d, u); o = P[i] + d * rr[i] * .6; V.append(np.array([o + w * u, o + w * v, o - w * u, o - w * v, o + d * l])); F.append(np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]) + c); c += 5
    V, F = np.concatenate(V), np.concatenate(F); return s.add('荆棘', V + np.asarray(at, float), F, s.mat('棘黑' if dark else '棘白', col=(.012, .012, .014) if dark else (.80, .78, .73), rough=.22, spec=.55))
def wax(c, s, P, w=2.6, a=1., glow=0.):
    """白蜡线：白芯，带一道暗边，亮处也看得见。"""
    X = s.px(np.asarray(P, float)) if np.shape(P)[-1] == 3 else np.asarray(P, float); q = c.W / 1120; c.line(X, (w + 2.4) * q, (52, 54, 62), .62 * a, (1, 1), taper=False); c.line(X, w * q, (246, 244, 238), a, (1, 1), taper=False, glow=glow * q); return c
def coil(c0, c1, r, z0, z1, turns, ph=0., n=160): t = np.linspace(0, 1, n); a = ph + turns * 2 * np.pi * t; return np.stack([c0 + (c1 - c0) * t + r * np.cos(a), r * .8 * np.sin(a), z0 + (z1 - z0) * t], 1)
