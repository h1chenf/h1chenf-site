"""白衣碎壳女的胳膊：黑芯子、一节节往外翻边的碎瓷臂甲和刺、白瓷手；还有泡泡袖、高跟鞋。做左边，右边镜像。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
from white_body import fz, mirror, ARM, PUMP, footline, GZ
AX = ndi.gaussian_filter1d(curve(np.array([(x, y, fz(p), rx, ry) for p, x, rx, y, ry in ARM]), step=1.), 3., axis=0, mode='nearest')      # 臂的中轴
def axis(row):
    """中轴在某一行的点、走向和芯子半径。"""
    i = int(np.argmin(np.abs(AX[:, 2]-fz(row)))); T = unit(AX[min(i+6, len(AX)-1), :3]-AX[max(i-6, 0), :3]); return AX[i, :3], T, AX[i, 3], AX[i, 4]
def frame(T):
    """横着的两个方向：往外（+X 那边）和往后（+Y）。"""
    B = unit(np.array([0, 1., 0])-T*T[1]); O = np.cross(B, T); O *= np.sign(O[0]); return O, B
# 一节节臂甲 (上行, 下行, 上口多出来, 下口多出来)：下口往外翻，压住下一节
BRACER = [(276, 319, 1.6, 5.2), (314, 361, 1.8, 6.4), (352, 385, 1.6, 5.0), (378, 409, 1.4, 3.4), (402, 428, 1.2, 2.6), (422, 446, 1.0, 2.2)]
# 刺 (行, 角度（0=外 90=后 180=里 270=前）, 长, 半宽, 往下倒多少)
THORN = [(318, 5, 13, 4.2, .5), (317, 60, 8, 3.6, .6), (319, 118, 10, 4.0, .5), (320, 178, 9, 4.4, .7), (318, 235, 7, 3.8, .6), (318, 300, 8, 3.8, .5), (301, 20, 7, 3.0, .3), (300, 95, 8, 3.2, .3), (303, 330, 5, 2.6, .4),
         (359, 0, 9, 4.0, .6), (360, 55, 10, 4.0, .4), (357, 100, 12, 4.2, .2), (361, 160, 9, 4.6, .7), (361, 200, 11, 5.0, .6), (359, 262, 6, 3.6, .7), (341, 15, 9, 3.2, -.1), (338, 80, 8, 3.2, .0), (343, 340, 6, 2.8, .2),
         (384, 10, 6, 3.2, .7), (385, 75, 8, 3.2, .4), (383, 130, 7, 3.2, .5), (385, 195, 8, 3.8, .7), (384, 280, 5, 3.0, .7), (372, 40, 6, 2.6, .1),
         (408, 0, 6, 2.6, .6), (407, 90, 7, 2.6, .4), (408, 190, 5, 2.8, .8), (398, 30, 6, 2.2, .1), (420, 8, 8, 2.2, .3), (427, 70, 6, 2.2, .5), (427, 180, 4, 2.4, .8), (436, 350, 9, 2.0, .35), (441, 25, 10, 1.9, .55), (444, 330, 7, 1.8, .7), (445, 90, 5, 1.8, .7)]
# 手的关节 (X, Y, 行)：掌根、掌指、第一节、第二节、指尖
FJ = dict(idx=([(180, 21, 456), (196, 17, 479), (203, 17.4, 497), (207.6, 18.8, 511), (210.6, 20.4, 524)], [3.8, 3.9, 3.3, 2.8]),
          mid=([(180, 26, 456), (198, 25.4, 481), (204, 26.4, 501), (206, 28, 515.5), (205.6, 29.6, 529)], [3.8, 4.0, 3.4, 2.9]),
          rng=([(179, 31, 456), (196.4, 33.4, 480), (200.6, 35, 499), (200.2, 36.6, 511.5), (197, 37.8, 522.5)], [3.7, 3.8, 3.2, 2.7]),
          pky=([(177, 35, 456), (192.6, 40.2, 475.5), (195.4, 43.6, 489), (194.8, 46.8, 497.5), (192.6, 49.8, 506)], [3.4, 3.3, 2.7, 2.3]),
          thb=([(176.5, 19, 453), (177.6, 9, 469), (179.4, 2.4, 485.5), (182.4, -1.2, 499)], [4.6, 4.0, 3.4]))
def J3(n): return np.array([(x, y, fz(p)) for x, y, p in FJ[n][0]], float)
def hand(f, m, slim=1.):
    """手：掌骨到指尖一条连续的链；节节之间收一点、关节处鼓一点，指尖收尖（留一点长指甲的意思）。"""
    a, b = J3('idx')[1], J3('pky')[1]; w = J3('mid'); DN = unit(w[1]-w[0]); AC = unit(a-b); AC = unit(AC-(AC@DN)*DN); OUT = np.cross(AC, DN); OUT *= np.sign(OUT[0])
    C = curve(np.array([(177.2, 27.4, fz(444)), (180.5, 27.2, fz(454)), (186.5, 27.4, fz(464)), (193, 28.2, fz(474)), (196.4, 29, fz(480.5))]), step=1.); u = np.linspace(0, 1, len(C)); f.chain(m(C), lerpk(u, [(0, 8.6), (.3, 9.8), (.65, 13.2), (.9, 14.6), (1, 13.6)]), lerpk(u, [(0, 7.0), (.3, 6.2), (.65, 5.0), (.9, 4.2), (1, 3.4)]), side=m(AC), k=3., e=2.2, tag='palm')
    f.ellipsoid(m([179.6, 15.5, fz(463)]), (4.8, 5.0, 12.5), axis=m(unit(np.array([1., -8, -14]))), k=3.5, tag='thenar')
    for n, (_, r) in FJ.items():
        J = J3(n); r = np.array(r)*slim; s = arclen(J); C = curve(J, step=.7); d = np.linalg.norm(C[:, None]-J[None], axis=2); i = [int(np.argmin(d[:, j])) for j in range(len(J))]; t = np.interp(np.arange(len(C)), i, s); w = np.interp(t, s[:-1], r); a = np.zeros(len(C))
        for j in range(1, len(J)-1): a += np.exp(-((t-s[j])/(r[j]*.9))**2)
        w = w*(.92+.09*np.minimum(a, 1)); q = np.clip((t-s[-2])/(s[-1]-s[-2]), 0, 1); w = np.where(t > s[-2], r[-1]*1.01*(1-q**2.1)**.75*(1-.28*q)+.38*q, w); f.chain(m(C), w, w*.93, side=m(AC), k=1.7 if n != 'thb' else 2.6, tag='finger')
def shell(f, m, seed=0):
    """臂甲：每节一圈，边口参差往外翻，边上挑出刺来。"""
    rg = np.random.default_rng(5+seed)
    for n, (a, b, g0, g1) in enumerate(BRACER):
        i = np.flatnonzero((AX[:, 2] <= fz(a)) & (AX[:, 2] >= fz(b))); C = AX[i]; u = np.linspace(0, 1, len(C)); g = g0+(g1-g0)*u**2.6+.9*np.sin(np.pi*u)*(1 if n < 3 else .4)
        f.chain(m(C[:, :3]), C[:, 3]+g, C[:, 4]+g, side=(1, 0, 0), k=.9, e=2.2, tag='bracer')
    for p, an, L, w, dn in THORN:
        c, T, rx, ry = axis(p); O, B = frame(T); q = np.radians(an+rg.uniform(-5, 5)); d = O*np.cos(q)+B*np.sin(q); g = max([g0+(g1-g0)*np.clip((p-a)/(b-a), 0, 1)**2.6 for a, b, g0, g1 in BRACER if a <= p <= b] or [1.]); r = np.hypot(rx*np.cos(q), ry*np.sin(q))+g; e = unit(d+T*dn); R = c+d*(r-4.5); X = curve([R-e*1.5, R+e*4, R+e*(4+L*.55)+T*L*.06, R+e*(3+L)+T*L*.20], step=.8); uu = np.linspace(0, 1, len(X)); wd = np.interp(uu, [0, .3, .7, 1], [w*1.25, w, w*.42, .22]); f.shard(m(X), m(np.repeat((-T)[None], len(X), 0)), m(np.repeat(np.cross(T, d)[None], len(X), 0)), wd, wd, wd*.62, wd*.42, k=2.2, e=1.5, tag='thorn')
def arm(s=1):
    """整条胳膊（肩头藏在袖子里 → 指尖）。"""
    m = (lambda P: np.array(P, float)) if s > 0 else mirror; f = Field(); f.chain(m(AX[:, :3]), AX[:, 3], AX[:, 4], side=(1, 0, 0), k=0, tag='core'); shell(f, m); hand(f, m); return f
# ---------------------------------------------------------------- 泡泡袖
def sleeve(s=1):
    """羊腿袖：肩头收褶、中间鼓、下口翻出一圈尖角荷叶边再束进胳膊。褶子由图上的明暗压出来，这里只有大形和几道大褶。"""
    m = (lambda P: np.array(P, float)) if s > 0 else mirror; f = Field(); q = lambda P: m([(x, y, fz(p)) for x, y, p in P])
    f.ellipsoid(m([86, 33, fz(236)]), (28.5, 35, 40), axis=m([.16, .02, -1]), side=m([1, 0, 0]), k=0, tag='puff')
    f.ellipsoid(m([80, 31, fz(219)]), (26, 27, 24), axis=m([.3, 0, -1]), side=m([1, 0, 0]), k=9, tag='puff')
    f.ellipsoid(m([92.5, 34, fz(261)]), (31, 36.5, 13.5), axis=m([.16, 0, -1]), side=m([1, 0, 0]), k=5, e=2.0, tag='flare')
    f.ellipsoid(m([75, 33, fz(279)]), (17, 24, 14), axis=m([.2, 0, -1]), side=m([1, 0, 0]), k=5, tag='lobe')
    f.ellipsoid(m([97, 33, fz(280)]), (20.5, 23, 9), axis=m([.2, 0, -1]), side=m([1, 0, 0]), k=4, tag='gather')
    R = lambda P, w, h, k=5.: (lambda X: f.shard(X, unit(X-m([82, 33, fz(240)])), unit(np.cross(tangents(X), unit(X-m([82, 33, fz(240)])))), lerpk(np.linspace(0, 1, len(X)), w), lerpk(np.linspace(0, 1, len(X)), w), h, h, k=k, e=1.6, tag='fold'))(curve(q(P), step=1.5))
    W3 = [(0, 2), (.4, 5), (.8, 6), (1, 2)]
    R([(93, 27, 199), (103, 21, 214), (110, 15, 235), (119, 12, 257), (123, 13, 263)], W3, 2.6); R([(84, 12, 203), (90, 3, 220), (98, -2, 242), (106, -1, 259)], W3, 2.4); R([(72, 12, 208), (74, 2, 226), (78, -1, 246), (84, 0, 262)], W3, 2.0)      # 前面三道
    R([(95, 38, 199), (108, 46, 214), (113, 54, 236), (120, 56, 258), (123, 54, 263)], W3, 2.6); R([(85, 52, 204), (94, 64, 221), (100, 69, 243), (108, 67, 259)], W3, 2.4); R([(73, 52, 210), (76, 64, 228), (80, 67, 248), (86, 66, 262)], W3, 2.0)      # 后面三道
    R([(100, 32, 198), (113, 33, 214), (115, 34, 236), (123, 34, 257), (126, 34, 263)], W3, 2.4)
    return f
# ---------------------------------------------------------------- 高跟鞋
TOPLINE = [(-60, 922), (-34, 924), (-24, 921), (-16, 911), (-11.5, 899), (-8, 884), (-1, 868), (7, 856), (13, 849), (18, 846.5), (40, 845)]      # 鞋口 (Y, 行)：低口，从后跟上沿斜到脚背
def pump(s=1):
    """鞋身（实心，鞋口在外面切开）+ 细跟。底子做得比地面低一点，出网格以后压平，鞋底才是一块平的。"""
    m = (lambda P: np.array(P, float)) if s > 0 else mirror; f = Field(); C = footline(PUMP); f.chain(m(C[:, :3]), C[:, 3], C[:, 4], side=(1, 0, 0), k=0, e=2.25, tag='pump')
    f.ellipsoid(m([19.8, 17.5, fz(872)]), (13.6, 15.4, 17), axis=m([0, .16, 1]), k=6, tag='heelcup')
    H = curve(np.array([(19.8, 20.6, fz(878), 14.5, 11.5), (19.7, 21.6, fz(889), 10.4, 9.6), (19.6, 22.4, fz(900), 6.8, 6.8), (19.6, 22.9, fz(910), 5.0, 4.6), (19.6, 23.0, fz(921), 3.9, 3.2), (19.6, 22.9, fz(935), 3.0, 2.5), (19.6, 22.7, fz(945.4), 2.7, 2.2)], float), step=1.2); f.chain(m(H[:, :3]), H[:, 3], H[:, 4], side=(1, 0, 0), k=3.4, e=2.3, vert=True, tag='heel'); return f
def flat(V):
    """鞋底、跟底压平。"""
    V = np.array(V, float); V[:, 2] = np.maximum(V[:, 2], np.where(V[:, 1] < 10, 1.1, .4)); return V
def topline(V):
    """鞋口函数：大于 0 的是鞋口以上，要切掉。"""
    T = np.array(TOPLINE, float); dx = (np.abs(V[:, 0])-20.4)/14; return V[:, 2]-fz(np.interp(V[:, 1], T[:, 0], T[:, 1])+np.clip((V[:, 1]-2)/10, 0, 1)*9.5*np.clip(dx*dx, 0, 1))      # 后帮中间高、两边落下去
