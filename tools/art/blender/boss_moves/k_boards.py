"""彩窗大盾白骑士五招的分镜。python k_boards.py [lo] K1a …"""
import sys, numpy as np
from knight_rend import *; from comp import *
LO = 'lo' in sys.argv; W, H, SP = (560, 350, 10) if LO else (1120, 700, 40); Q = W / 1120; A3 = lambda *v: np.array(v, float)
def shot(cx, wm, gy=.86): return Hall(cx, wm, W, H, gy, SP)
def through(P, pane, d, l):
    """枪从 pane 这一格穿过去：枪尖在那格前头 l 米。"""
    w = Win(P['LH'], P['sn'], P.get('su', (0, 0, 1))); d = unit(d); return {**P, 'RH': w.pane(pane) + d * (l - 1.9), 'lance': d}
def dirl(p, to, e=150, size=.8, col=(.80, .89, 1.)):
    o = S.area(tuple(p), tuple(to), e, size, col); o = o or [q for q in bpy.data.objects if q.type == 'LIGHT'][-1]; o.data.spread = np.radians(70); o.visible_camera = o.visible_glossy = o.visible_transmission = False; return o
def base(s, n, L=None, dim=.80, off=(), dark=(), wall=None, y1=2.4, k=1., ghosts=(), hl=None, **kw):
    """渲人物、把彩光投到场地上、铺倒影。"""
    s.floor(y0=-3.6, y1=y1); lit(s, k)
    if L is not None and hl is not None: q = s.win.G; d = unit(np.asarray(q) - np.asarray(L)); dirl(q + [np.sign(d[0]) * .55, -.7, -.5], np.asarray(hl, float) + [0, 0, .9])
    s.out(n); im = s.plate('暗', dim=dim); s.T = None
    for (w2, L2, g2) in ghosts: im, _ = cast(im, s, w2, L2, off, dark, wall=wall, **{**kw, 'g': kw.get('g', 1.9) * g2, 'amb': .10 * g2, 'shade': kw.get('shade', .45) * g2, 'blur': 3.5})
    if L is not None: im, s.T = cast(im, s, s.win, L, off, dark, wall=wall, **kw)
    c = Comp(im); flip(c, n, s.gy, .34); return c
def tint(n, s, k=.9, only=None):
    """人站在彩光里：把脚下那片花照到人身上一点。"""
    return None
def fin(c, n, v=.40): c.vig(v).save(n)
推 = dict(pel=(.02, 0, 1.95), yaw=-24, pit=10, cy=-46, cp=12, hy=-10, hp=10, LF=(.74, .24, .285, -4, 0), RF=(-.82, -.30, .36, -30, 16), LH=(.80, .16, 2.56), sn=(.74, -.67, 0), su=(-.03, 0, 1), drag=(-.5, .1, .1))
捅 = dict(pel=(.34, -.02, 1.72), yaw=-10, pit=16, cy=6, cp=20, hy=0, hp=4, LF=(1.04, .26, .285, -4, 0), RF=(-1.12, -.36, .42, -30, 28), LH=(.98, .22, 2.56), sn=(.74, -.67, 0), drag=(-.9, .1, .25))
晃 = dict(pel=(-.25, 0, 1.98), yaw=-30, pit=-6, cy=-46, cp=-12, cr=-4, hy=-20, hp=-14, LF=(.55, .26, .285, 0, 0), RF=(-.95, -.30, .285, -40, 0), LH=(.62, .20, 2.54), sn=(.76, -.64, -.08), su=(-.10, 0, 1), RH=(-.80, -.85, 2.25), lance=(.45, -.35, .82), drag=(.2, 0, .05))
def K1a():
    s = shot(-.2, 10.8); P = through(推, '中4', (.95, .18, -.12), .10); s.knight(P, (-2.7, 0, 0), dark=('中4',), warn='K1a'); w = s.win; s.hero('架', (1.95, -.1, 0)); L = w.G + A3(-2.5, .95, 2.9); c = base(s, 'K1a', L, hl=(1.95, 0, 0), dark=('中4',)); shaft(c, s, w, L, dark=('中4',), a=.05); c.raw('K1a'); fin(c, 'K1a')
def K1b():
    s = shot(-.2, 10.8); P = through(捅, '中4', (.96, .12, -.17), 1.62); s.knight(P, (-2.7, 0, 0), off=('中4',), warn='K1b'); w = s.win; bits(s, w, '中4', (3.6, -.2, .5), dt=.42, k=1.3); s.hero('架紧', (s.tipw[0] + .62, -.1, 0)); L = w.G + A3(-2.5, .95, 2.9); c = base(s, 'K1b', L, hl=s.tipw * [1, 1, 0], off=('中4',)); shaft(c, s, w, L, off=('中4',), a=.05); c.raw('K1b'); x = s.px(s.tipw - A3(.05, .3, 0)); c.spark(x, 84 * Q, 30); c.star(x, 50 * Q); fin(c, 'K1b')
def K1c():
    s = shot(-.2, 10.8); s.knight(晃, (-2.5, 0, 0), off=('中4',), warn='K1c'); w = s.win; C = w.pane('中4'); s.hero('刺', (C[0] + 1.35, -.35, .0)); L = w.G + A3(-2.5, .95, 2.9); c = base(s, 'K1c', L, off=('中4',)); shaft(c, s, w, L, off=('中4',), a=.05); shaft(c, s, w, L, off=('中4',), a=.16, panes=('中4',)); c.raw('K1c'); c.spark(s.px(C), 66 * Q, 26, WHITE, dirn=180, wide=200); fin(c, 'K1c')
转 = dict(pel=(-.42, .78, 1.98), yaw=-50, pit=8, cy=-64, cp=12, hy=-40, hp=8, LF=(-.05, 1.05, .285, -40, 0), RF=(-.85, .30, .32, -70, 10), RH=(-1.05, .02, 2.75), lance=(-.42, .10, .90), drag=(-.45, .35, .15))
def rnd(c, s, P0, r, a0, a1, z=.03, w=2.6, a=.8, n=3):
    """转起来的弧线，贴着地。"""
    for k in range(n): c.line(ring(s.px, P0, r * (1 + .10 * k), r * (1 + .10 * k), a0 - 14 * k, a1 - 22 * k, z, 80), w * Q * (1 - .2 * k), WHITE, a / (1 + .7 * k), (0, 1))
def spin(tip, ang, L0, ks, gs):
    """转过去的那几个位置：窗和灯一起绕窗尖转。"""
    o = []
    for d, g in zip(ks, gs): R = Rz(d); w = Win.tip(tip, R @ np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0])); o.append((w, np.asarray(tip, float) + R @ L0, g))
    return o
def K2a():
    s = shot(.2, 10.8); tip = A3(-1.5, .1, .03); w = Win.tip(tip, (.50, -.87, 0)); P = {**转, 'LH': w.G - A3(-1.9, .1, 0), 'sn': w.n}; s.knight(P, (-1.9, .1, 0), warn='K2a'); w = s.win; s.hero('架', (2.3, -.1, 0)); L = tip + A3(-1.5, 2.6, 5.0); c = base(s, 'K2a', L, hl=(2.3, 0, 0), ghosts=spin(tip, -60, L - tip, (-46, -23), (.16, .36))); rnd(c, s, tip, .8, -170, 10); rnd(c, s, tip, 1.6, -140, 24, a=.45); shaft(c, s, w, L, a=.05); c.raw('K2a'); fin(c, 'K2a')
def K2b():
    s = shot(.2, 10.8); tip = A3(-1.6, -.1, .03); w = Win.tip(tip, (.55, .83, 0)); P = {**转, 'pel': (-.75, -.35, 1.98), 'yaw': 10, 'cy': 22, 'hy': 30, 'LF': (-.35, .20, .285, 30, 0), 'RF': (-1.2, -.75, .34, 0, 12), 'RH': (-1.35, -1.05, 2.62), 'lance': (-.70, -.25, .66), 'LH': w.G - A3(-1.9, 0, 0), 'sn': w.n, 'drag': (-.5, -.35, .15)}; s.knight(P, (-1.9, 0, 0), warn='K2b'); w = s.win; s.hero('下腰', (2.0, -.1, 0)); L = tip + A3(-1.75, -2.6, 2.05); c = base(s, 'K2b', L, wall=7.5, wallg=1.0, g=1.55, amb=.05, blur=2.2, halo=.7, shade=.25, ghosts=spin(tip, 56.5, L - tip, (-17, -8.5), (.18, .42))); rnd(c, s, tip, .8, -60, 130); rnd(c, s, tip, 1.6, -30, 120, a=.45); c.raw('K2b'); fin(c, 'K2b')
def K2c():
    s = shot(-.2, 10.8); P = {**捅, 'LH': (.98, .02, 2.56), 'sn': (.76, .65, 0), 'RH': (.62, -.52, 1.95), 'lance': (.97, .04, -.19), 'pl': (-.5, .3, -.7)}; s.knight(P, (2.45, .1, 0), yaw=180, warn='K2c'); w = s.win; s.hero('架紧', (s.tipw[0] - .6, -.05, 0), mirror=False); L = w.G + A3(2.4, 1.7, 2.7); c = base(s, 'K2c', L, hl=s.tipw * [1, 1, 0]); rnd(c, s, w.G * [1, 1, 0], .8, 190, 40, a=.6); rnd(c, s, w.G * [1, 1, 0], 1.6, 160, 60, a=.35); shaft(c, s, w, L, a=.05); c.raw('K2c'); x = s.px(s.tipw - A3(-.05, .3, 0)); c.spark(x, 80 * Q, 30); c.star(x, 48 * Q); fin(c, 'K2c')
FD = unit((.82, -.57, 0)); FT = A3(-1.45, .95, .05)
def fall(a, lift=0.): a = np.radians(a); return Win.tip(FT + [0, 0, lift], FD * np.cos(a) - [0, 0, np.sin(a)], FD * np.sin(a) + [0, 0, np.cos(a)])      # 从直立往前倒 a 度
松 = dict(pel=(-.05, 0, 2.02), yaw=-26, pit=6, cy=-10, cp=10, hy=-14, hp=12, LF=(.60, .24, .285, 0, 0), RF=(-.72, -.28, .32, -30, 10), LH=(.98, .30, 2.95), free=True, RH=(-.42, -.95, 2.52), lance=(-.10, -.04, 1), drag=(-.35, .1, .1))
def K3a():
    s = shot(.0, 11.2); w = fall(44); s.window(w, off=('中2',)); s.knight(松, (-2.9, .2, 0), shield=False, warn='K3a'); s.win = w; f = fall(90).pane('中2'); s.hero('抬头', (f[0], f[1], 0)); L = w.G + A3(-2.3, 1.5, 4.2); c = base(s, 'K3a', L, off=('中2',)); shaft(c, s, w, L, off=('中2',), a=.05); c.raw('K3a'); fin(c, 'K3a')
def K3b():
    s = shot(.0, 11.2); w = fall(89, .10); s.window(w, off=('中2',), es=7.); C = w.pane('中2'); P = {**松, 'pel': (-.05, 0, 2.05), 'yaw': -20, 'pit': 2, 'cy': -20, 'cp': 4, 'hp': 20, 'LH': (.55, .62, 2.15), 'LF': (.50, .24, .285, 0, 0), 'RF': (-.62, -.28, .285, -30, 0), 'drag': (-.7, .1, .30)}; s.knight(P, (-2.9, .2, 0), shield=False, warn='K3b'); s.win = w; s.hero('站', (C[0], C[1], .02)); m = w.pane('中3'); c = base(s, 'K3b', None, dim=.74); glow(c, s.px([m[0], m[1], 0]), 250 * Q, (196, 214, 250), .55, .24); glow(c, s.px([C[0], C[1], 0]), 70 * Q, (255, 246, 226), .8, .30)
    for r, a in ((2.7, .85), (3.4, .5), (4.3, .28)): c.line(ring(s.px, (m[0], m[1]), r, r, 0, 360, .02, 140), 2.6 * Q, WHITE, a, (1, 1), taper=False)
    [dust(c, s.px([m[0] + 3.1 * np.cos(t), m[1] + 2.4 * np.sin(t), .10]), 90 * Q, 24 * Q, .13, seed=int(t * 9)) for t in np.linspace(.2, 2.9, 8)]; c.raw('K3b'); g = np.random.default_rng(5)
    for k in range(40): t = g.uniform(0, 6.28); r = g.uniform(2.2, 2.7); P0 = np.array([m[0] + r * np.cos(t), m[1] + r * .8 * np.sin(t), .05]); c.line(s.px([P0, P0 + [.5 * np.cos(t), .3 * np.sin(t), g.uniform(.15, .75)]]), g.uniform(1.5, 3) * Q, WHITE, .6, (1, 0))
    fin(c, 'K3b')
def K3c():
    s = shot(.2, 11.2); a = np.radians(38); w = Win.tip((-1.75, .1, .92), (np.sin(a), -.62, -np.cos(a)), (np.cos(a), 0, np.sin(a))); s.window(w, off=('中2',)); P = {**松, 'pel': (-.18, 0, 2.06), 'yaw': -18, 'pit': -10, 'cy': -8, 'cp': -8, 'hy': 0, 'hp': 8, 'LF': (.92, .16, 1.02, 0, -34), 'RF': (-.36, -.24, .285, -30, 0), 'LH': (.80, .30, 2.55), 'RH': (-.62, -.90, 2.50), 'lance': (-.28, -.06, .95), 'drag': (-.3, .1, .2)}; s.knight(P, (-2.9, 0, 0), shield=False, warn='K3c'); s.win = w; s.hero('后跳', (2.75, -.1, .35)); L = w.G + A3(-2.2, .9, 3.6); c = base(s, 'K3c', L, off=('中2',)); shaft(c, s, w, L, off=('中2',), a=.04); t = np.linspace(-6, 36, 50); T = w.at([.83, SG[1], 4.2]); o = w.at([.83, SG[1], .0]); R = np.linalg.norm((T - o)[[0, 2]])
    [c.line(s.px(np.stack([o[0] + (R - .30 * k) * np.cos(np.radians(t)), np.full(50, .1), o[2] + (R - .30 * k) * np.sin(np.radians(t - 1.5 * k))], 1)), 3. * Q, WHITE, .85 / (1 + .45 * k), (0, 1)) for k in range(5)]; c.raw('K3c'); fin(c, 'K3c')
PIKE = (A3(1.50, -.05, 1.22), unit((-.955, 0, .30)))      # 扎在身后的枪：枪尖在哪、朝哪
def K4a():
    s = shot(1.0, 12.4); s.spear(*PIKE); P = {**捅, 'pel': (.18, 0, 1.92), 'yaw': 10, 'pit': 12, 'cy': 26, 'cp': 20, 'hy': 0, 'hp': 2, 'LF': (.92, .30, .285, 0, 0), 'RF': (-.95, -.30, .40, -20, 26), 'LH': (.45, .72, 2.62), 'sn': (.72, -.69, 0), 'RH': (1.20, -.40, 3.15), 'drag': (-.7, .1, .2)}; s.knight(P, (-3.6, 0, 0), lance=False, warn='K4a'); w = s.win; s.hero('望', (.55, -.05, 0), mirror=False); L = w.G + A3(-2.4, 1.2, 3.0); c = base(s, 'K4a', L, hl=(.55, 0, 0)); t = np.linspace(0, 1, 60)[:, None]; p0, p1, p2 = A3(-2.3, -.3, 3.3), A3(1.6, -.2, 6.2), A3(5.0, 0, .15); X = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * p2; c.line(s.px(X), 2.6 * Q, WHITE, .75, (.15, 1), dash=13 * Q, taper=False); g = PIKE[0] - PIKE[1] * (PIKE[0][2] / PIKE[1][2]); crack(c, s.px(g * [1, 1, 0]), 120 * Q, 9, seed=3, w=3. * Q); shaft(c, s, w, L, a=.045); c.raw('K4a'); splash(c, s.px(g * [1, 1, 0]), 70 * Q, 36, seed=6, col=(150, 154, 164)); fin(c, 'K4a')
def K4b():
    s = shot(1.0, 12.4); s.spear(*PIKE); P = {**推, 'pel': (.25, 0, 1.80), 'pit': 18, 'cp': 24, 'hp': 8, 'LF': (.95, .26, .285, 0, 0), 'RF': (-1.12, -.32, .42, -20, 30), 'LH': (1.12, .10, 2.56), 'sn': (.80, -.60, 0), 'RH': (.62, -.42, 2.35), 'drag': (-1.0, .1, .3)}; hx = PIKE[0][0] - .62; s.knight(P, (hx - 1.12 - .92, 0, 0), lance=False, warn='K4b'); w = s.win; s.hero('架紧', (hx, -.15, 0)); L = w.G + A3(-2.4, 1.0, 2.9); c = base(s, 'K4b', L, hl=(hx, 0, 0)); [c.streak(s.px(np.stack([np.linspace(hx - 1.7, hx + .15, 24), np.full(24, y), np.full(24, .03)], 1)), 3, 10 * Q, 2.4 * Q, a=.8, seed=i) for i, y in enumerate((-.35, .05))]; shaft(c, s, w, L, a=.05); c.raw('K4b'); dust(c, s.px([hx + .45, -.2, .05]), 60 * Q, 16 * Q, .16); x = s.px([hx - .56, -.35, 1.42]); c.spark(x, 46 * Q, 20); c.star(x, 32 * Q); c.star(s.px(PIKE[0] - A3(0, .2, 0)), 24 * Q, WHITE); fin(c, 'K4b')
def K4c():
    P = {**捅, 'pel': (-.10, 0, 1.95), 'yaw': 20, 'pit': -4, 'cy': 44, 'cp': -4, 'hy': 24, 'hp': 6, 'LF': (.72, .34, .285, 10, 0), 'RF': (-.80, -.34, .285, -10, 0), 'LH': (.50, .75, 2.60), 'sn': (.42, .91, 0), 'RH': (.55, -.78, 2.55), 'lance': (.86, -.10, .50), 'ls': -.30, 'drag': (.55, .1, .1)}
    for k in range(4): g = shot(1.0, 12.4); g.hero('穿', (-.55 + .80 * k, .0, 0)); g.lit('暗'); g.out(f'K4c_{k}')
    s = shot(1.0, 12.4); s.knight(P, (3.35, .1, 0), yaw=180, off=('中4',)); w = s.win; C = w.pane('中4'); s.hero('穿', (-1.45, -.1, 0)); L = w.G + A3(2.2, 1.3, 3.); c = base(s, 'K4c', L, off=('中4',), hl=(-1.4, 0, 0)); [c.ghost(f'K4c_{k}', .80 - .15 * k, (10, 11, 14), .9, 1.4, smear=34 * Q) for k in (3, 2, 1, 0)]
    for z, a in ((.55, .7), (.85, .9), (1.10, .7)): t = np.linspace(0, 1, 40)[:, None]; c.streak(s.px((1 - t) * (C + [0, 0, z - .85]) + t * A3(-1.2, -.05, z)), 4, 16 * Q, 3. * Q, (12, 13, 16), a)
    shaft(c, s, w, L, off=('中4',), a=.045); c.raw('K4c'); splash(c, s.px([5.2, -.1, 0]), 90 * Q, 50, seed=6, col=(150, 154, 164)); fin(c, 'K4c')
跪 = dict(pel=(-.10, 0, 1.28), yaw=-14, pit=2, cy=-10, cp=-6, hy=-20, hp=-22, LF=(.60, .30, .285, 0, 0), RF=(-1.02, -.26, .40, -10, 62), kr=(.55, -.1, -1.), LH=(.34, .34, 3.26), sn=(0, .42, .91), su=(1, 0, 0), RH=(-.22, -.40, 3.10), lance=(1, 0, .0), drag=(-.3, .05, 0), pr=(-.3, -.8, -.4))
def K5a():
    s = shot(-.2, 11.2); s.knight(跪, (-1.6, .1, 0), lance=False, warn='K5a'); w = s.win; s.spear((-3.75, .5, 4.1), (-.10, 0, 1)); s.hero('抬头', (2.55, -.1, 0)); L = w.G + A3(-.6, .5, 11.); c = base(s, 'K5a', L, dim=.60, g=2.2); shaft(c, s, w, L, a=.07, ln=1.); x0, x1 = s.px([w.G[0] - 1.7, 0, 3.3]), s.px([w.G[0] + 1.75, 0, 3.3]); I = Image.new('L', (W, H)); ImageDraw.Draw(I).polygon([(x0[0] + 70 * Q, 0), (x1[0] - 70 * Q, 0), tuple(x1), tuple(x0)], fill=95); I = I.filter(ImageFilter.GaussianBlur(14 * Q)); G = Image.new('RGBA', (W, H), (214, 228, 255, 0)); G.putalpha(I); c.lay(G); c.raw('K5a'); fin(c, 'K5a')
def K5b():
    s = shot(-.2, 11.2); s.knight(跪, (-1.6, .1, 0), lance=False, warn='K5b'); w = s.win; s.spear((-3.75, .5, 4.1), (-.10, 0, 1)); c0 = (-1.6, .1); S1, S2 = 2.05, 2.5; hx = c0[0] + S1 * (1.61 + .35); hp = A3(hx, .05, 0); s.hero('架', hp); s.floor(y0=-3.6, y1=2.4); lit(s); dirl(hp + [-.5, -1.2, 4.6], hp + [0, 0, .8], 260, .7, (1., .98, .95)); s.out('K5b'); j, nm = cellat(hp, c0, S1); print('主角站在', j, nm, flush=True); im = s.plate('暗', dim=.56); gn = np.array([1., .95, .82, .68, .56, .46, .40, .38, .40, .50, .66, .85]); wl = (-1.35, 3.35)
    im, _ = rose(im, s, wl, 1.42, 'wall', 7.5, 12, 15, gain=np.roll(gn, 2), g=1.15, amb=.045, blur=2.0); im, _ = rose(im, s, wl, 1.75, 'wall', 7.5, 12, 0, r0=1.75, gain=np.roll(gn, 2) * .8, g=1.0, amb=.035, blur=2.2); im, _ = rose(im, s, c0, S2, 'floor', 7.5, 12, 15, r0=1.45, gain=gn * .9, clear=(*hp[:2], .80)); im, _ = rose(im, s, c0, S1, 'floor', 7.5, 12, 0, gain=gn, off=[(j, nm)] if nm else ()); c = Comp(im); flip(c, 'K5b', s.gy, .28); q = w.at([.83, SG[1], 2.1]); glow(c, s.px(q), 200 * Q, a=.70)
    x0, x1 = s.px(hp + [-.40, 0, 0]), s.px(hp + [.40, 0, 0]); I = Image.new('L', (W, H)); ImageDraw.Draw(I).polygon([tuple(x0), tuple(x1), (x1[0] - 40 * Q, 0), (x0[0] - 70 * Q, 0)], fill=105); I = I.filter(ImageFilter.GaussianBlur(9 * Q)); G = Image.new('RGBA', (W, H), (226, 234, 250, 0)); G.putalpha(I); c.lay(G); glow(c, s.px(hp), 130 * Q, (232, 240, 255), .55, .26); E_ = s.px(np.stack([hp[0] + .62 * np.cos(np.linspace(0, 6.283, 60)), hp[1] + .62 * np.sin(np.linspace(0, 6.283, 60)), np.zeros(60)], 1)); I2 = Image.new('L', (W, H)); ImageDraw.Draw(I2).polygon([tuple(v) for v in E_], fill=250); G2 = Image.new('RGBA', (W, H), (250, 252, 255, 0)); G2.putalpha(I2.filter(ImageFilter.GaussianBlur(2.2 * Q))); c.lay(G2); c.raw('K5b'); G.putalpha(I.point(lambda v: int(v * .08))); c.lay(G); fin(c, 'K5b')
def K5c():
    g = shot(0, 6.); g.hero('望', (0, 0, 0), mirror=False, sword=False); g.lit('暗'); g.out('K5c_h'); rg = saint('K5c_h')
    s = shot(.2, 10.8); tip = A3(-1.6, -.1, .03); w = Win.tip(tip, (.55, .83, 0)); P = {**转, 'pel': (-.75, -.35, 2.05), 'yaw': 10, 'cy': 22, 'hy': 34, 'hp': -8, 'LF': (-.42, .14, .285, 30, 0), 'RF': (-1.05, -.70, .285, 0, 0), 'RH': (-1.30, -1.05, 2.52), 'lance': (-.05, -.04, 1), 'LH': w.G - A3(-1.9, 0, 0), 'sn': w.n, 'drag': (-.25, -.15, .05)}; s.knight(P, (-1.9, 0, 0), warn='K5c'); w = s.win; L = tip + A3(-1.75, -2.6, 2.05)
    S.quad('刀', (1.5, -.30, .02), (2.55, -.12, .02), (2.55, -.17, .02), (1.5, -.36, .02), s.mat('刀', col=(.62, .64, .67), rough=.3, metal=.7)); c = base(s, 'K5c', L, dim=.62, wall=7.5, wallg=1.15, g=1.7, amb=.07, blur=1.3, halo=.5, shade=.25, rgb0=rg); c.raw('K5c'); fin(c, 'K5c')
if __name__ == '__main__':
    import time
    for n in [a for a in sys.argv[1:] if a != 'lo'] or [k for k in sorted(globals()) if k[0] == 'K' and len(k) == 3]: t = time.time(); globals()[n](); print(n, round(time.time() - t, 1), flush=True)
