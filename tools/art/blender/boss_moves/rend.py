"""一格分镜 = 人物在 Cycles 里透明底渲一张，再由 comp.py 叠到场地图上。镜头照游戏：离人 16 米、高 1.055 米、平视。"""
import sys, os, numpy as np, where
from PIL import Image
sys.path.insert(0, where.HERE)
import stage as S, bpy
DIST, CZ = 16., 1.055
B = where.OUT; TD = where.DATA + 'tailor/'
lin = lambda c: tuple(np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4))
_n = {}
def npz(n):
    if n not in _n: _n[n] = dict(np.load(B + 'pose/' + n + '.npz'))
    return _n[n]
HERO = {1: (.050, .051, .052), 2: (.147, .15, .154), 3: (.126, .129, .132), 4: (.085, .087, .09), 5: (.115, .117, .12), 6: (.17, .15, .13), 7: (.10, .102, .104), 8: (.15, .148, .144), 9: (.033, .034, .035), 10: (.055, .056, .057), 11: (.62, .64, .67), 12: (.86, .88, .90), 13: (.12, .108, .098)}

class Shot:
    def __init__(s, cx, wm, W=1120, H=700, gy=.86, spp=40, cz=CZ, dist=DIST, clear=True):
        s.cx, s.wm, s.W, s.H, s.gy, s.cz, s.dist = cx, wm, W, H, gy * H, cz, dist; s.ppm = W / wm; s.f = s.ppm * dist; s.hor = s.gy - cz * s.ppm
        sc = S.reset(W, H, spp); sc.render.film_transparent = clear
        S.camera((cx, -dist, cz), (cx, 0, cz), lens=36 * dist / wm, shift=(0, (s.hor - H / 2) / W)); s.m = {}
    def px(s, p):
        """世界里的点在画面第几像素。"""
        p = np.asarray(p, float); k = s.f / (s.dist + p[..., 1]); return np.stack([s.W / 2 + (p[..., 0] - s.cx) * k, s.hor + (s.cz - p[..., 2]) * k], -1)
    def mat(s, k, **a):
        if k not in s.m: s.m[k] = S.mat(k, **a)
        return s.m[k]
    @staticmethod
    def move(V, at=(0, 0, 0), mirror=False, tilt=0., piv=(0, 0, 0), k=1., yaw=0., thin=1.):
        """tilt = 在画面里转多少度（顺时针为正），绕 piv；yaw = 绕竖轴转。"""
        V = np.array(V, float) * k
        if yaw: a = np.radians(yaw); c, q = np.cos(a), np.sin(a); V = V @ np.array([[c, -q, 0], [q, c, 0], [0, 0, 1]]).T
        if tilt: a = np.radians(tilt); c, q = np.cos(a), np.sin(a); V = (V - piv) @ np.array([[c, 0, q], [0, 1, 0], [-q, 0, c]]).T + piv
        if mirror: V[..., 0] *= -1
        V[..., 1] *= thin
        return V + np.asarray(at, float)
    def add(s, name, V, F, m, uv=None, mirror=False, cam=True, shadow=True, **k):
        F = np.asarray(F)
        if mirror:
            F = F[:, ::-1]
            if uv is not None and np.ndim(uv) == 3: uv = uv[:, ::-1]
        o = S.mesh(name, V, F, m, uv=uv, **k)
        if not cam: o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
        if not shadow: o.visible_shadow = False
        return o
    def tailor(s, n, at=(0, 0, 0), mirror=False, blades='RL', cam=True, shadow=True, cut=None, mat=None, **k):
        d, t = npz('tailor'), npz('top_tailor'); mv = lambda V: s.move(V, at, mirror, **k); o = []
        a = mat or s.mat('t_cloth', tex=TD + 'tex0.jpeg', nor=TD + 'tex2.png', sat=.5, rough=.55, val=1.15); b = mat or s.mat('t_shear', tex=TD + 'half_shear_tex.png', rough=.22, metal=.75, sat=.3, val=1.25)
        V, F, U = mv(d[n + '_V']), t['F'], t['FUV']
        if cut is not None: q = cut(V[F].mean(1)); F, U = F[q], U[q]
        o.append(s.add('t', V, F, a, U, mirror, cam, shadow))
        for q in blades:
            if f'{n}_{q}' in d: V = mv(d[f'{n}_{q}']); g = V[t['SF']][..., 2].max(1) > .0; o.append(s.add('t' + q, V, t['SF'][g], b, t['SUV'][g], mirror, cam, shadow))      # 插进地里的那截不画
        s.last = mv(d[n + '_p']); return o
    def blade(s, o, d, face=(0, -1, 0), size=1., k='half'):
        """单独一片剪刃：o = 铆钉在哪，d = 刃尖朝哪，face = 宽面朝哪。"""
        t = npz('top_tailor'); d = np.asarray(d, float) / np.linalg.norm(d); z = np.asarray(face, float); z = z - d * (z @ d); z /= np.linalg.norm(z); x = np.cross(d, z)
        V = np.asarray(o, float) + t['SV'] * size @ np.stack([x, d, z], 1).T; return s.add('fly', V, t['SF'], s.mat('t_shear', tex=TD + 'half_shear_tex.png', rough=.22, metal=.75, sat=.3, val=1.25), t['SUV'])
    def hero(s, n, at=(0, 0, 0), mirror=True, sword=True, cam=True, shadow=True, col=None, k=1., src='hero', **kw):
        d = npz(src); mv = lambda V: s.move(V, at, mirror, k=k, **kw); ids = sorted(HERO)
        ms = [s.mat(f'h{i}', col=lin(HERO[i]), rough=.3 if i in (11, 12) else .8, metal=.7 if i in (11, 12) else 0., spec=.5 if i in (11, 12) else .25) if col is None else col for i in ids]; o = []
        for q, T, I in ((d[n + '_V'], d['T'], d['I']), (d[n + '_S'], d['ST'], d['SI'])):
            if q is d[n + '_S'] and not sword: continue
            o.append(s.add('h', mv(q), T, None, None, mirror, cam, shadow, mi=np.searchsorted(ids, I), mats=ms, smooth=len(T) > 1000))
        s.last = mv(d[n + '_p']); return o
    def gown(s, n, at, cut=None, extra=None, **k):
        from gown import gown; V, F, c = gown(n, at, **k)
        if cut is not None: F = F[cut(V[F].mean(1))]
        o = s.add('g' + n, V, F, s.mat('gown', rough=.85, spec=.2)); vc(o, np.c_[np.clip(c[:, :3] * 1.1, 0, 1), np.ones(len(c))]); vcmat(s.m['gown']); return V, F
    def floor(s, x0=-14, x1=14, y0=-2.3, y1=8., z=0.):
        o = S.quad('floor', (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), s.mat('floor', col=(.35, .36, .38), rough=.6)); o.is_shadow_catcher = True; return o
    def house(s, key=1., rim=1., warm=1., fill=1., amb=1.):
        """场灯全亮：头顶前上方一片冷白，窗子从背后勾边，左边台口一点油灯。"""
        c = s.cx; S.area((c - 4.5, -8, 8.5), (c, 0, 1.4), 1500 * key, 3.2, (.93, .96, 1.)); S.area((c + 3., 7.5, 6.5), (c, 0, 1.5), 1300 * rim, 4., (.72, .84, 1.)); S.area((c - 5.5, 5, 3.2), (c, 0, 1.6), 420 * rim, 2., (.80, .88, 1.))
        S.area((c + 6, -7, 2.4), (c, 0, 1.2), 260 * fill, 3., (1., .82, .62)); S.world((.30, .34, .40), .34 * amb)
    def out(s, name):
        """渲到 raw/名字.png。环境变量 REUSE=1：已经有同样大小的就不重渲，只改火、刀痕这些后期的时候用。"""
        f = B + 'raw/' + name + '.png'
        if not (os.environ.get('REUSE') and os.path.exists(f) and Image.open(f).size == (s.W, s.H)): S.render(f)
        return f

def vc(o, c):
    a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.asarray(c, np.float32).ravel())
def vcmat(m, sat=1.):
    T = m.node_tree
    if 'vc' in T.nodes: return
    n = T.nodes.new('ShaderNodeVertexColor'); n.layer_name = 'Col'; n.name = 'vc'; T.links.new(n.outputs[0], T.nodes['Principled BSDF'].inputs['Base Color'])
def _bmat(s, k):
    if k not in s.m:
        with bpy.data.libraries.load(where.DATA + 'eave/v2.blend') as (a, b): b.materials = ['材质_' + k]
        s.m[k] = b.materials[0]
    return s.m[k]
def eave(s, n, at=(0, 0, 0), mirror=False, lance=True, cam=True, shadow=True, **k):
    d = npz('eave'); mv = lambda V: s.move(V, at, mirror, **k); ms = [_bmat(s, q) for q in ('身体', '骨', '蜡布')]
    o = [s.add('e', mv(d[n + '_V']), d['top_F'], None, d['top_UV'], mirror, cam, shadow, mi=d['top_mat'], mats=ms)]
    if lance and n + '_W' in d: o.append(s.add('eW', mv(d[n + '_W']), d['top_LF'], _bmat(s, '长枪'), d['top_LUV'], mirror, cam, shadow))
    s.last = mv(d[n + '_p']); return o
def spear(s, tip, th, y=0., face=0.):
    """单独一杆长枪：枪尖在哪（x, z），朝哪边（度，-90 = 朝下）；回枪尾环在哪。"""
    d = npz('eave'); a = np.radians(th); u = np.array([np.cos(a), 0, np.sin(a)]); z = np.array([0, -1., 0]); x = np.cross(u, z); o = np.array([tip[0], y, tip[1]]) - u * 2.985
    s.add('spear', o + d['top_LV'] @ np.stack([x, u, z], 1).T, d['top_LF'], _bmat(s, '长枪'), d['top_LUV']); return o - u * .445
def prop(s, k, at, tilt=0., size=1., yaw=0.):
    d = np.load(where.DATA + f'eave/pack/{k}.npz'); s.add(k, s.move(d['V'], at, False, tilt, k=size, yaw=yaw), d['F'], _bmat(s, k), d['UV'])
Shot.eave, Shot.spear, Shot.prop = eave, spear, prop
