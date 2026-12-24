"""一块块壳怎么切、压什么褶。每个函数造一块 Patch；REG 里登记名字。"""
import os, sys
if __name__ == '__main__' and len(sys.argv) != 2: os.environ['NUMBA_NUM_THREADS'] = '1'        # 几块一起造时每个进程只用一个核
import numpy as np, time, pickle
import form, shell, noise, ref, raster, wraps, burn
from lines_coat import *
from shell import Patch, inpoly, sdist
OUT = os.environ.get('HB_PARTS', '/home/user/work/hb/parts/'); os.makedirs(OUT, exist_ok=True)
REG = {}
def piece(name, group, **kw):
    def d(f): REG[name] = dict(f=f, group=group, **kw); return f
    return d
def cat(*a): return np.vstack(a)
def rev(a): return a[::-1]
def near(x, y, L):
    """画布上每点到图上一条线的距离（图像素）。"""
    from scipy.spatial import cKDTree
    d = np.empty(x.shape, np.float32); k = 4; q = cKDTree(noise.resample(L, .7)).query(np.stack([x[::k, ::k].ravel(), y[::k, ::k].ravel()], 1))[0].reshape(x[::k, ::k].shape).astype(np.float32); import cv2; return cv2.resize(q, x.shape[::-1], interpolation=cv2.INTER_LINEAR)
def sm(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def lift(p, view, poly, amp=1., low=14., high=1.1, face=(.25, .6), soft=2.2, **kw):
    """把图上那一片的起伏搬到壳面上；到圈的边上渐渐收平。"""
    from scipy import ndimage as ndi
    h, m, o, K = ref.relief(poly, low=low, high=high, **kw); e = np.clip((ndi.distance_transform_edt(m)/K)/(2*soft), 0, 1).astype(np.float32); e = e*e*(3-2*e); x, y = p.xy(view); f = sm(p.facing(view), *face); X, Y = (x-o[0]+.5)*K-.5, (y-o[1]+.5)*K-.5; r = raster.sample(np.stack([h*e, e], -1), X, Y); ins = (X > 0) & (X < h.shape[1]-1) & (Y > 0) & (Y < h.shape[0]-1); p.H += (amp*r[..., 0]*f*ins).astype(np.float32); return r[..., 1]*ins*f
def bumps(p, amp, size=18., seed=0, asp=1.3, w=1.):
    """手缝的瓷片不会平：按空间位置取的小起伏，相邻两片接得上。"""
    p.H += (amp*noise.fbm3(p.P0, size, 5, 3, .5, asp)*w).astype(np.float32)
def folds(p, amp=2.8, wid=34., seed=0, y0=370, y1=690, asp=9.):
    """下摆竖着的大褶，越往下越明显。前后左右几片用同一套数，缝两边才接得平。"""
    y = 738-p.P0[..., 2]; p.H += (amp*sm(y, y0, y1)*noise.fbm3(p.P0, wid, 9, 2, .45, asp)).astype(np.float32)
def drape(p):
    """披风背后垂下来的布褶：从兜帽后垂底下出来，一条条竖着，往下散开、变平。位置照背视图量的。"""
    x, y = p.xy('back')
    for x0, x1, y0, y1, w, a in ((1157, 1149, 150, 520, 4.2, 1.5), (1168, 1163, 165, 470, 3.6, 2.0), (1178, 1176, 180, 560, 4.4, 1.7), (1189, 1190, 195, 440, 3.4, 1.8), (1200, 1203, 205, 620, 5.0, 1.4), (1211, 1214, 215, 400, 3.2, 1.1), (1232, 1231, 212, 430, 3.4, 1.4), (1243, 1246, 200, 600, 4.6, 1.7), (1254, 1259, 188, 450, 3.4, 1.9), (1264, 1271, 172, 540, 4.2, 1.7), (1274, 1284, 158, 480, 3.6, 1.6)):
        t = np.clip((y-y0)/(y1-y0), 0, 1); c = x0+(x1-x0)*t+1.3*noise.fbm(y*0+x0, y, 60., 7, 2); s = w*(1+.9*t); u = (x-c)/s; p.H += (1.5*a*sm(y, y0-26, y0+34)*(1-sm(y, y0+.5*(y1-y0), y1+60))*(np.exp(-np.abs(np.where(u > 0, u*1.5, u))**1.6)-.55*np.exp(-((u-1.75)/.75)**2))).astype(np.float32)
def inside(p, view, poly):
    """在图上那个圈里面多深（单位），圈外是 0。被别的片盖住的地方往里收，免得从褶子的谷底戳出来。"""
    from scipy import ndimage as ndi
    x0, y0 = poly.min(0)-1; w, h = (np.ptp(poly, 0)+2)*4; X, Y = np.meshgrid(np.arange(int(w)), np.arange(int(h))); d = ndi.distance_transform_edt(inpoly(x0+(X+.5)/4, y0+(Y+.5)/4, poly)).astype(np.float32)/4; x, y = p.xy(view); return raster.sample(d, (x-x0)*4-.5, (y-y0)*4-.5)*sm(p.facing(view), .1, .3)
def hem(p, amp, wid, w=1.): p.H += (amp*np.exp(-(np.maximum(p.sd, 0)/wid)**2)*w).astype(np.float32)      # 卷起来的厚边
def side_x(p, sgn): return p.Q0[..., 1]+ref.SX, 738-p.Q0[..., 2]          # 侧视图坐标（左右两侧共用）
def seam_side(p, back=False, shift=0.):
    """侧缝前面（或后面）的那一半。"""
    x, y = side_x(p, 1); X = np.interp(y, SEAM[:, 1], SEAM[:, 0])+shift; return x > X if back else x < X
def two_view(p, a, va, b, vb):
    """朝哪面就用哪张图上的边。a、b 是遮罩。"""
    return np.where(p.facing(va) >= p.facing(vb), a, b)
INSET = .22
def NECKO(p): return ~(p.poly('front', COL_IN) & (p.P0[..., 1] < 6)) & (738-p.P0[..., 2] > 108)      # 领口下面留空，露出颈上的缠带
def coat_patch(name, s0, s1, y0, y1, off=0., thick=4., tpu=6., **kw): return Patch(name, form.coat_grid(s0, s1, y0, y1, off, dy=7.), tpu, thick, **kw)
def robe_patch(name, s0, s1, y0, y1, off=0., thick=4., tpu=6., **kw): G, O = form.robe_grid(s0, s1, y0, y1, off); return Patch(name, G, tpu, thick, old=O, **kw)      # 下摆：照成图放长、拖地，切边还是照三视图上描的线

# ================= 长衣 =================
def lift_l(y): return np.where(y < 262, 3.*sm(-y, -300, -120), 1.6*sm(-y, -300, -180)+1.2*sm(y, 262, 296))      # 左半边前面几片离身多远：和下面的前摆（1.2）接平
def lift_r(y): return 1.2*sm(y, 240, 292)
FAR = 90
@piece('右胸甲', '长衣')
def _():
    p = coat_patch('右胸甲', .72, 1.03, 104, 266, off=lambda s, y: 0.); m = p.poly('front', cat(A((150,100),(330,100),(334,186)), CR1_R, A((150,262)))) & seam_side(p) & NECKO(p); p.cut(m); lift(p, 'front', [(262,150),(284,150),(316,186),(300,204),(278,224),(270,243),(262,212)], .8); bumps(p, .5, 20, 3); return p
@piece('左胸甲', '长衣')
def _():
    p = coat_patch('左胸甲', -.04, .285, 104, 266, off=lambda s, y: 3.*sm(-y, -300, -120)); m = p.poly('front', cat(A((500,262),(500,96),(356,96)), rev(SASH_IN), CR1_L[CR1_L[:, 0] > 338.6])) & seam_side(p) & NECKO(p); p.cut(m); lift(p, 'front', [(334,166),(350,156),(360,116),(388,120),(396,164),(392,204),(380,240),(340,194)], .8); lift(p, 'side', [(708,150),(716,136),(730,128),(748,130),(744,146),(730,166),(710,172)], 1.2, low=7); bumps(p, .5, 20, 4); return p
@piece('腹甲', '长衣')
def _():
    p = coat_patch('腹甲', -.15, .15, 172, 322, off=-4.5, thick=3.6); inR = LIP_R-[9, 0]; inL = LIP_L+[9, 0]; k = LIP_R[:, 1] < 320; q = LIP_L[:, 1] < 320
    m = p.poly('front', cat(A((306,176),(342,176)), inL[q], A((372,330),(260,330)), rev(inR[k]))) & p.poly('front', cat(A((200,150)), A((250,322)), BELLY, A((400,270),(400,150)))); p.cut(m); lift(p, 'front', [(318,192),(332,192),(340,230),(346,275),(330,298),(300,296),(284,300),(298,250),(302,220)], 1.1, low=9); return p
@piece('右腰甲', '长衣')
def _():
    p = coat_patch('右腰甲', .72, 1.0, 170, 306, off=lambda s, y: lift_r(y)); m = p.poly('front', cat(CR1_R[CR1_R[:, 0] < 318], A((150,262),(150,300)), rev(CR2_R), LIP_R[(LIP_R[:, 1] < 250) & (LIP_R[:, 1] > 186)][::-1])) & seam_side(p); p.cut(m); lift(p, 'front', [(312,198),(300,232),(297,250),(264,282),(268,250),(280,226)], .8); bumps(p, .5, 20, 5); return p
@piece('左腰甲', '长衣')
def _():
    p = coat_patch('左腰甲', -.0, .285, 170, 336, off=lambda s, y: 1.6*sm(-y, -300, -180)+1.2*sm(y, 262, 296)); m = p.poly('front', cat(CR1_L[CR1_L[:, 0] > 334], A((500,262),(500,334)), rev(CR2_L), rev(LIP_L[(LIP_L[:, 1] < 254) & (LIP_L[:, 1] > 190)]))) & seam_side(p); p.cut(m); lift(p, 'front', [(338,198),(354,212),(376,240),(384,262),(394,306),(366,276),(346,254)], .8); bumps(p, .5, 20, 6); return p
def front_skirt(name, right):
    sg = -1 if right else 1; s0, s1 = (.70, 1.0) if right else (0., .30); p = robe_patch(name, s0, s1, 236, 726, off=1.2, thick=4.2); e = 150 if right else 520
    CR2, LIP, IN, SL, HM = (CR2_R, LIP_R, IN_R, SLIT_R, HEM_R) if right else (CR2_L, LIP_L, IN_L, SLIT_L, HEM_L); yc = IN[-1, 1]; lipy = 250 if right else 254
    fr = p.poly('front', cat(rev(CR2), LIP[LIP[:, 1] > lipy], IN, SL[SL[:, 1] > yc], HM, A((e-60*sg*-1, 700), (e+60*sg, 300)) if False else A((HM[-1, 0]+sg*120, 694), (HM[-1, 0]+sg*120, 300))))
    v = 'side' if not right else 'right'; sh = SHEM_F if not right else SHEM_F+[3., 0]; x, y = p.xy(v); sd = inpoly(x, y, cat(sh, A((900,655),(900,200),(600,200),(600,690)))); m = np.where(np.abs(p.M0[..., 1]) > .62, fr, sd & (p.poly('front', cat(rev(CR2), A((CR2[0, 0], 760)), A((CR2[-1, 0]+sg*150, 760)), A((CR2[-1, 0]+sg*150, CR2[-1, 1])))))) & seam_side(p, shift=0. if not right else 2.); p.cut(m)
    if right: q = [(262,288),(276,330),(256,400),(250,440),(244,470),(254,500),(238,575),(226,646),(190,690),(166,690),(200,520),(225,423),(248,310)]
    else: q = [(352,266),(392,312),(412,380),(430,450),(447,523),(463,590),(480,684),(446,684),(420,620),(420,580),(398,508),(380,440),(374,412),(382,398),(364,344),(356,308)]
    lift(p, 'front', q, 1.4, low=13); folds(p, 1.3); bumps(p, .6, 22, 7+right); curl(p, cat(LIP, IN, SL[SL[:, 1] > yc])); return p
def curl(p, L, amp=3.4, wid=8.):
    """衣襟的沿往外翘一点，底下那层才压得出影子来。"""
    x, y = p.xy('front'); p.H += (amp*np.exp(-(near(x, y, L)/wid)**2)*sm(y, 310, 400)*(1-sm(y, 660, 700))).astype(np.float32)
@piece('右前摆', '长衣')
def _(): return front_skirt('右前摆', True)
@piece('左前摆', '长衣')
def _(): return front_skirt('左前摆', False)
def inner_front(name, right):
    """中襟：上半截照三视图；三视图上它到膝盖就没了，成图上一直拖到地，两片把正中合得只剩一道缝。"""
    s0, s1 = (.78, 1.004) if right else (-.004, .22); p = robe_patch(name, s0, s1, 268, 726, off=lambda s, y: -4.2-.5*sm(y, 400, 470), thick=3.6); LIP, IN, MID, HM = (LIP_R, IN_R, MID_R, MHEM_R) if right else (LIP_L, IN_L, MID_L, MHEM_L); sg = -1 if right else 1
    top = LIP[LIP[:, 1] > 262]; un = cat(top, IN)+[sg*9, 0]; un = un[un[:, 1] > (300 if right else 278)]; b = BELLY[BELLY[:, 0] < 325] if right else rev(BELLY[BELLY[:, 0] > 323]); e = un[-1]
    m = p.poly('front', cat(rev(b), un, A((e[0]+sg*26, 662), (e[0]+sg*44, 690)), rev(HM[np.abs(HM[:, 0]-324) < abs(e[0]-324)+46]), rev(MID))); p.cut(m); q = [(284,310),(320,306),(314,335),(297,415),(283,460),(270,510),(256,560),(246,590),(252,520),(254,492),(246,470),(256,410)] if right else [(330,304),(342,288),(352,300),(366,352),(380,396),(374,416),(386,466),(400,520),(416,580),(412,606),(388,535),(376,485),(350,395),(344,356)]; lift(p, 'front', q, .9, low=11); folds(p, 1.6, 30, 5); bumps(p, .6, 18, 9+right); curl(p, MID, 2.6, 7.); return p
@piece('右内襟', '长衣')
def _(): return inner_front('右内襟', True)
@piece('左内襟', '长衣')
def _(): return inner_front('左内襟', False)
def lining(name, right):
    """里衬：中襟底下再往里一条，三视图上没有。成图上正中那道黑缝两边露出来的窄条就是它。"""
    s0, s1 = (.80, 1.002) if right else (-.002, .20); p = robe_patch(name, s0, s1, 326, 726, off=-12., thick=3.2); ST, MID, HM = (STRIP_R, MID_R, SHEM_R) if right else (STRIP_L, MID_L, SHEM_L); sg = -1 if right else 1; o = MID[MID[:, 1] > 332]; o = o+np.stack([sg*(6+26*sm(o[:, 1], 332, 470)), 0*o[:, 1]], 1); m = p.poly('front', cat(ST[:1], o, rev(HM[np.abs(HM[:, 0]-324) < abs(o[-1, 0]-324)]), rev(ST))); p.cut(m); folds(p, 2.4, 20, 7, 340, 560); bumps(p, .8, 13, 19+right); p.H = np.minimum(p.H, 1.8*np.tanh(p.H/1.8)); return p
@piece('右里衬', '长衣')
def _(): return lining('右里衬', True)
@piece('左里衬', '长衣')
def _(): return lining('左里衬', False)
def side_skirt(name, right):
    s0, s1 = (.21, .455) if not right else (.545, .79); p = robe_patch(name, s0, s1, 282, 726, off=lambda s, y: 1.4+1.6*sm(np.abs(s-.5)*-1, -.18, -.09)*sm(y, 500, 640), thick=4.2); v = 'side' if not right else 'right'; sh = SHEM_B if not right else SHEM_B+[-2., 3.]; SB, BH = (SLITB_L, BHEM_SL) if not right else (SLITB_R, BHEM_SR); W = WAIST_B; e = -1 if not right else 1
    x, y = p.xy(v); sd = inpoly(x, y, cat(sh, A((900,690),(900,200),(600,200),(600,655)))); bk = p.poly('back', cat(SB, BH, A((SB[0, 0]+e*200, 692), (SB[0, 0]+e*200, 200)))); m = np.where(p.M0[..., 1] > .55, bk, sd & p.poly('back', cat(A((SB[0, 0], 200)), SB[SB[:, 1] < 560], A((SB[0, 0]-e*30, 760), (SB[0, 0]+e*200, 760), (SB[0, 0]+e*200, 200))))); m &= p.poly('back', cat(W, A((1500,900),(900,900)))) & seam_side(p, True, 0. if not right else 2.); p.cut(m)
    if not right: lift(p, 'side', [(764,330),(796,330),(815,407),(830,495),(842,590),(848,640),(836,690),(804,660),(794,630),(778,577),(772,515),(764,440)], .9, low=13); lift(p, 'back', [(1128,420),(1138,500),(1132,560),(1112,640),(1098,686),(1076,680),(1100,533),(1117,467)], .7, low=11, face=(.6, .8))
    else: lift(p, 'back', [(1304,400),(1318,410),(1334,487),(1351,560),(1368,640),(1374,682),(1344,688),(1326,630),(1310,565),(1300,520)], .8, low=11, face=(.3, .6))
    folds(p, 1.3); bumps(p, .6, 20, 17+right); return p
@piece('左侧摆', '长衣')
def _(): return side_skirt('左侧摆', False)
@piece('右侧摆', '长衣')
def _(): return side_skirt('右侧摆', True)
def back_half(name, right, low):
    s0, s1 = (.345, .52) if not right else (.48, .655); e = -1 if not right else 1
    if low:
        p = robe_patch(name, s0, s1, 282, 712, off=-2.2, thick=4.2); SB, BK = (SLITB_L, BACK_L) if not right else (SLITB_R, BACK_R); w = cat(A((900,60)), A((900,292)), WAIST_B, A((1550,292),(1550,60))); y0 = 527 if not right else 535; up = SB[SB[:, 1] < y0]; h = BHEM if not right else rev(BHEM)
        m = p.poly('back', cat(up, BK, h)) if False else p.poly('back', cat(up, BK, BHEM[(BHEM[:, 0] > BK[-1, 0]) & (BHEM[:, 0] < 1221)] if not right else rev(BHEM[(BHEM[:, 0] < BK[-1, 0]) & (BHEM[:, 0] > 1221)]), A((1221+(-e)*40, 621), (1221+(-e)*40, 250)))); mid = p.poly('back', cat(BMID, A((1221+e*300, 760), (1221+e*300, 96)))); m = m & mid & ~p.poly('back', w); p.cut(m); folds(p, 1.3); bumps(p, .7, 20, 33+right)
    else:
        # 侧缝上和前片一样高，往后背渐渐收进披风底下
        s0, s1 = (.215, .52) if not right else (.48, .785); f = (lambda s, y: lift_r(y)+(-1.5-lift_r(y))*sm(-s, -.735, -.66)) if right else (lambda s, y: lift_l(y)+(-1.5-lift_l(y))*sm(s, .265, .34)); p = coat_patch(name, s0, s1, 104, 312, off=f); w = cat(A((900,60)), A((900,292)), WAIST_B, A((1550,292),(1550,60))); m = p.poly('back', w) & p.poly('back', cat(BMID, A((1221+e*300, 760), (1221+e*300, 96)))) & seam_side(p, True) & NECKO(p); p.cut(m); bumps(p, .8, 22, 41+right)
    return p
@piece('背甲左', '长衣')
def _(): return back_half('背甲左', False, False)
@piece('背甲右', '长衣')
def _(): return back_half('背甲右', True, False)
@piece('后摆左', '长衣')
def _(): return back_half('后摆左', False, True)
@piece('后摆右', '长衣')
def _(): return back_half('后摆右', True, True)
@piece('斜襟', '领披')
def _():
    p = coat_patch('斜襟', .74, 1.10, 100, 212, off=form.sash_off, thick=4.4); m = p.poly('front', cat(SASH_OUT, SASH_IN, A((352,140),(346,141),(338,145),(324,146),(316,142),(308,137),(299,129),(291,120),(283,113),(276,106),(262,96)))) & (p.P0[..., 1] < 12); p.cut(m); lift(p, 'front', [(258,118),(272,114),(284,122),(294,130),(306,142),(326,152),(346,146),(348,156),(332,167),(331,185),(318,180),(306,164),(282,146),(264,128)], 1.7, low=10); x, y = p.xy('front'); hem(p, 1.0, 3.2, (noise.lines([(SASH_OUT, 0.)], (4, 4), 1.)[0].size > 0)*np.exp(-np.maximum(near(x, y, SASH_OUT)-2, 0)**2/18)); return p
# ================= 头 =================
@piece('面罩', '头')
def _():
    p = Patch('面罩', form.mask(), 6., 3.4); p.cut(p.poly('front', MASK_O)); lift(p, 'front', MASK_O, .22, low=8); return p
def hood_h(name, left):
    rim = [(-49, 38), (-46.5, 45), (-42, 56), (-37, 65), (-33, 80), (-31, 96), (-31, 114), (-32, 126)] if not left else [(-50, 50), (-47.5, 54.5), (-42, 60), (-37, 66), (-33, 80), (-31, 96), (-31, 114), (-32, 126)]
    neck = [(-32, 126), (-20, 124), (-6, 119), (8, 111), (20, 106), (30, 104), (41, 104)]; p = Patch(name, form.hood_half(left, rim, neck), 6., 4.6, it=30, smooth=.9); v = 'side' if left else 'right'; x, y = p.xy(v); m = inpoly(x, y-form.neck_b(p.P0[..., 0], p.P0[..., 1]), cat(NECK_S, A((830,60),(830,0),(690,0),(690,128))))
    R = RIM_L if left else RIM_R; fx, fy = p.xy('front'); side = A((322.5,150),(322.5,R[0, 1])); op = inpoly(fx, fy, cat(R, A((R[-1, 0], 160)), A((322.5, 160)))) & (p.P0[..., 1] < -12); m &= ~op & ((p.P0[..., 0] > 0) == left); from scipy import ndimage as ndi; m = ndi.binary_closing(m, np.ones((3, 3)), iterations=9) & p.ok; p.cut(m); p.t += 1.6*np.exp(-np.maximum(p.sd, 0)/3)*(p.P0[..., 1] < -14)
    if left: lift(p, 'side', [(726,42),(750,24),(776,34),(785,50),(787,72),(792,92),(772,99),(752,113),(738,116),(738,90),(733,68)], 1.2, low=10)
    else: lift(p, 'back', [(1222,24),(1246,38),(1254,60),(1258,80),(1264,97),(1222,94)], .8, low=10, face=(.5, .8))
    bumps(p, .35, 14, 51+left); return p
@piece('兜帽左', '头')
def _(): return hood_h('兜帽左', True)
@piece('兜帽右', '头')
def _(): return hood_h('兜帽右', False)
@piece('围领', '领披')
def _():
    p = Patch('围领', form.collar(), 6., 4.4, it=30); p.cut(p.ok & (p.P0[..., 1] < -12+2*np.sin(p.v*.9))); p.sd = np.minimum(sdist(p.ok, p.tpu)-1.2, p.sd); lift(p, 'front', [(294,118),(306,130),(324,133),(342,130),(356,120),(364,124),(350,134),(338,148),(324,148),(306,138),(292,122)], 1.9, low=8); X, Y = p.P0[..., 0], p.P0[..., 1]; p.H += (2.0*np.exp(-np.abs(X-.4)/2.6)*sm(-Y, 14, 24)*sm(np.minimum(p.v-p.v[p.ok].min(), p.v[p.ok].max()-p.v), 1., 5.)).astype(np.float32); bumps(p, .8, 9, 61); return p
@piece('兜帽后垂', '领披')
def _():
    p = Patch('兜帽后垂', form.mantle_grid(.045, .80), 6., 4.4, it=40, smooth=.9); sx, sy = p.xy('side'); X, Y = p.P0[..., 0], p.P0[..., 1]; bx, by = p.xy('back'); fx, fy = p.xy('front'); f = p.N0[..., 1]
    bk = p.poly('back', MANT_B); sd = inpoly(sx, sy, MANT_S); fr = p.poly('front', MANT_F); m = np.where(X < 0, bk & (Y > 9.5+1.6*np.sin(p.v*.8)), np.where(Y > 38, bk, np.where(Y > -10, sd, fr))); m &= ((sy > form.neck_y(Y)+form.neck_b(X, Y)) | (Y < -9)) & ~(p.poly('front', COL_IN) & (Y < 6)); p.cut(m)
    w = lift(p, 'back', [(1160,121),(1174,115),(1200,106),(1240,106),(1282,116),(1266,150),(1246,180),(1221,206),(1196,186),(1187,166),(1168,134)], 3.1, low=10, face=(.35, .65))
    # 右半边迎着光，明暗里看不出褶，照左半边镜过去补
    from scipy import ndimage as ndi
    h, mm, o, K = ref.relief(A((1160,121),(1174,115),(1200,106),(1219,106),(1219,204),(1196,186),(1187,166),(1168,134)), low=10); e = np.clip(ndi.distance_transform_edt(mm)/K/4, 0, 1).astype(np.float32); mx = 2*1221-bx; r = raster.sample(h*e, (mx-o[0]+.5)*K-.5, (by-o[1]+.5)*K-.5); p.H += (2.2*r*(X < 0)*sm(p.facing('back'), .35, .65)*sm(-X, 0, 10)).astype(np.float32)
    hem(p, 1.3, 3., (near(bx, by, MANT_B) < 7)*(Y > 10)); lift(p, 'side', [(748,128),(766,118),(790,112),(806,126),(808,138),(790,127),(766,127)], .8, low=7); lift(p, 'front', [(350,128),(360,118),(372,112),(384,118),(376,132),(364,136),(356,146),(350,140)], 1.1, low=7, face=(.3, .6)); bumps(p, .45, 14, 62, 1., 1-w*.6); return p
WAIST = {-1: [(180, 72), (200, 66.4), (220, 64.), (240, 58.2), (260, 60.3), (280, 65.6), (300, 72.5), (320, 78.4), (340, 83.5), (360, 88), (380, 93), (400, 98)], 1: [(180, 70), (200, 64.2), (220, 60.), (240, 54.8), (260, 56.5), (280, 63.2), (300, 69.), (320, 74.3), (340, 79.3), (360, 83.8), (380, 89), (400, 94.5)]}      # 长衣从正面看的半宽
def tuck(C, e):
    """披风两侧的边在腰上往里收，不超出长衣的腰身（两张图对不上，照正视图）。"""
    from scipy.ndimage import gaussian_filter1d
    w = np.array(WAIST[e], float); y = C[:, 1]; X = np.abs(C[:, 0]-1221); g = (X > 40) & (y > 150) & (y < 400); d = np.where(g, np.maximum(X-(np.interp(y, w[:, 0], w[:, 1])-2.6), 0), 0); d = np.maximum(gaussian_filter1d(d, 14), d*(gaussian_filter1d(d, 3) > .3)); d = gaussian_filter1d(d, 4); C = C.copy(); C[:, 0] -= e*d*(X > 40); return C
def cape_h(name, left):
    p = Patch(name, form.cape(left), 6., 4.6); flat0 = form.unsweep(p.P0); p.xy = lambda v: ref.project(flat0, v)[:2]; e = -1 if left else 1; C = (CAPE_L if left else CAPE_R)+0.; C = tuck(C, e); m = p.poly('back', cat(C, CAPE_M[::-1]) if left else cat(C, CAPE_M)); m &= ((p.P0[..., 0] > 0) == left) | (p.xy('back')[1] < 366); p.cut(m)
    q = [(1158,126),(1186,168),(1194,186),(1221,212),(1221,364),(1212,397),(1206,520),(1200,633),(1196,680),(1140,680),(1137,633),(1148,520),(1147,470),(1132,395),(1141,300),(1152,190)] if left else [(1221,212),(1246,184),(1266,154),(1279,164),(1281,190),(1288,300),(1297,480),(1303,633),(1303,680),(1243,680),(1238,600),(1232,480),(1226,370),(1221,364)]
    drape(p); lift(p, 'back', q, .9, low=8, high=1.4); d = inside(p, 'back', MANT_B); p.H -= (2.8*sm(d, 0, 6)).astype(np.float32); folds(p, 1.6, 26, 0, 230, 600); folds(p, 2.6, 44, 0, 480, 735); bumps(p, .4, 16, 73+left); return p
@piece('披风左', '领披')
def _(): return cape_h('披风左', True)
@piece('披风右', '领披')
def _(): return cape_h('披风右', False)
# ================= 肩 =================
@piece('右护肩', '右臂')
def _():
    p = Patch('右护肩', form.pauldron(), 6., 5., it=40, smooth=.8); f = p.poly('front', PAUL_F); b = p.poly('back', PAUL_B); Y = p.P0[..., 1]; y = 738-p.P0[..., 2]; m = np.where(Y < 5, f, np.where(Y > 21, b, True)) & (y < 173+np.abs(Y-12)*.35) & ~(p.poly('back', MANT_B) & (Y > 16)); p.cut(m); p.chip(3.2, 9, 1.0, 3.6, 3, keep=sm(y, 146, 158)*np.where((Y > 1) & (Y < 25), 1., .35)); lift(p, 'front', [(214,134),(232,126),(252,122),(262,134),(272,146),(262,155),(238,160),(222,170),(212,168),(212,150)], .9, low=9, face=(.1, .3)); lift(p, 'back', [(1274,140),(1286,122),(1320,128),(1336,140),(1338,166),(1316,166),(1294,162),(1274,152)], .9, low=9, face=(.1, .3)); bumps(p, .5, 14, 81); return p
@piece('右护肩下片', '右臂')
def _():
    p = Patch('右护肩下片', form.arm_grid(True, .5+.03, 1.0+.02, 150, 210, off=lambda a, y: 4.6+.03*(y-170)), 6., 4.2, it=30); m = np.where(p.P0[..., 1] < 17, p.poly('front', PLOW_F), p.poly('back', PLOW_B)) & (p.P0[..., 0] < -72); p.cut(m); p.chip(0, 9, .9, 3.5, 7); bumps(p, .6, 14, 82); return p
def low_edge(p, S_, O_, v):
    """绕着胳膊走的下沿：侧面照侧视图的线，转到正面（或背面）慢慢换成那张图的线。一刀切换会在交界处挂出方角。"""
    w = sm(p.N0[..., 0], .35, .88); x, _ = p.xy(v); return w*np.interp(p.xy('side')[0], S_[:, 0], S_[:, 1])+(1-w)*np.interp(x, O_[:, 0], O_[:, 1])
def cap_l(name, front):
    a0, a1 = (-.08, .30) if front else (.18, .60); p = Patch(name, form.arm_grid(False, a0, a1, 126.22, 200, off=.6, dy=3.), 6., 4.6, it=40, smooth=.8); sx, sy = p.xy('side'); mid = np.interp(sy, CAP_M[:, 1], CAP_M[:, 0])
    if front: m = (sx < mid) & (sy < low_edge(p, CAP_S, CAP_F, 'front'))
    else: m = (sx > mid) & (sy < low_edge(p, CAP_S, CAP_B, 'back')) & (p.P0[..., 0] > 58)
    p.cut(m); q = [(750,158),(756,142),(766,133),(771,131),(771,186),(760,186),(756,174)] if front else [(773,131),(790,131),(801,140),(805,152),(804,170),(800,180),(784,184),(773,187)]; lift(p, 'side', q, .9, low=9); bumps(p, .4, 12, 83+front); return p
@piece('左护肩前', '左臂')
def _(): return cap_l('左护肩前', True)
@piece('左护肩后', '左臂')
def _(): return cap_l('左护肩后', False)
def up_l(name, k):
    off, y0, y1, F_, S_, B_ = [(-1.6, 150, 214, UP1_F, UP1_S, UP1_B), (-3.0, 186, 250, UP2_F, UP2_S, UP2_B)][k]; p = Patch(name, form.arm_grid(False, -.035, .60, y0, y1, off=lambda a, y: off+1.4*sm(y, y0+20, y1), dy=3.), 6., 3.8, it=40); sy = p.xy('side')[1]
    m = (sy < np.where(p.N0[..., 1] < 0, low_edge(p, S_, F_, 'front'), low_edge(p, S_, B_, 'back'))) & (sy > y0+4) & (p.P0[..., 0] > 60) & (tail(p, True) > 2.4+4.2*noise.fbm(p.v, p.v*0+k*7, 12., 61+k, 4, .6)); p.cut(m); p.chip(0, 9, .7, 3.5, 11+k)
    if k == 0: lift(p, 'side', [(757,187),(775,190),(802,184),(801,197),(775,197),(756,197)], .8, low=7)
    else: lift(p, 'side', [(754,203),(775,200),(799,200),(796,236),(784,230),(765,228),(756,232)], 1.1, low=7)
    bumps(p, .5, 11, 85+k); return p
@piece('左上臂甲', '左臂')
def _(): return up_l('左上臂甲', 0)
@piece('左上臂叠片', '左臂')
def _(): return up_l('左上臂叠片', 1)

# ================= 缠壳 =================
def tilt(p, a):
    """上下沿跟着缠带的斜度走，绕一圈回到原处。"""
    u = p.u; return a*np.sin((u-(u[0, 0]+u[0, -1])/2)/(u[0, -1]-u[0, 0])*2*np.pi)
SEAM_A = {False: -.34, True: -.66}      # 绕胳膊一圈的壳在哪儿接头：里侧偏后，正面看不见
def round_(right, y0, y1, off=0., k=.028, **kw): a0, a1, f = form.lap(SEAM_A[right], off, k, first=right); return form.arm_grid(right, a0, a1, y0, y1, off=f, **kw)      # 绕胳膊一整圈，首尾压着；盖在上面那头的断边朝里，背面也看不见
def ring(K, a0, y0, y1, off=0., k=.028, first=False, **kw): a0, a1, f = form.lap(a0, off, k, first=first); return form.tube(K, a0, a1, y0, y1, off=f, **kw)
def tail(p, first=False):
    """离收尾（first：起头）那条边多远。"""
    return p.u-np.where(p.ok, p.u, 1e9).min(1)[:, None] if first else np.where(p.ok, p.u, -1e9).max(1)[:, None]-p.u
def wrap(name, g, n, thick=3., tpu=6., amp=.85, slope=.15, seed=0, geo=1.3, cut=None, wid=(.85, 2.1), first=False, **kw):
    """缠带做的壳：高的那层进模型，细的留给法线。"""
    import cv2
    p = Patch(name, g, tpu, thick, it=16); H, I, E, G = wraps.strands(p.u, p.v, tpu, n, slope=slope, seed=seed, wid=wid, **kw); H = (H-np.percentile(H, 40))*amp; lo = cv2.GaussianBlur(H.astype(np.float32), (0, 0), geo*tpu); p.H += lo; p.D += (H-lo).astype(np.float32); p.tags['strand'] = I; p.tags['spos'] = E; p.tags['sgro'] = G; m = p.ok if cut is None else p.ok & cut(p); m &= tail(p, first) > 5.6*((np.maximum(I, 0)*.7548776662+.37) % 1)**1.4; p.cut(m); p.sd = np.minimum(p.sd, sdist(p.ok, tpu)-1.); p.chip(0, 9, .5, 3.2, seed); p.kind = 'wrap'; return p      # 收尾：一条条长短不齐
def arm_a(p, right=False):
    """画布上每点绕臂的角度（0 正前，.25 他的外侧），和 form.arm_grid 的 a 一套数。"""
    X, hx, Y, hy = np.moveaxis(form.dome(form.ARM_R if right else form.ARM_L, 738.-p.P0[..., 2].astype(float), 126.2), -1, 0); a = np.arctan2((p.P0[..., 0]-X)/hx, -(p.P0[..., 1]-Y)/hy)/(2*np.pi); return np.where(a < (-.75 if right else -.25), a+1, a)-(1. if right else 0.)*(a > .25)
def fore_top(a): return np.interp(a, [-.25, 0, .12, .25, .5, .62, .75], [281, 272, 266, 261.5, 258.5, 267, 281])      # 左前臂甲的上沿：外侧高、里侧低，正视图上是一道斜线
@piece('左上臂缠壳', '左臂')
def _():
    c = lambda p: (738-p.P0[..., 2] < fore_top(arm_a(p))+10) & (738-p.P0[..., 2] > 158); return wrap('左上臂缠壳', round_(False, 154, 294, lambda a, y: -4.6-1.3*sm(a, 0., .07)*sm(-a, -.58, -.50)*sm(-y, -238, -226)-1.2*sm(y, 246, 262)+3.7*(sm(-a, -.07, .01)+sm(a, .64, .71))*sm(y, 205, 226)*(1-sm(y, fore_top(a)-4., fore_top(a)+2.5))), 176, slope=-.16, seed=101, cut=c)
def plate_l(name, y0, y1, off, cut, seed, q=None, chip=.6, amp=1., thick=3.8, hemw=0.):
    p = Patch(name, round_(False, y0, y1, off, dy=3.), 6., thick, it=30); p.cut(p.ok & cut(p) & (tail(p) > 2.4+2.2*noise.fbm(p.v, p.v*0+seed, 11., seed, 4, .6))); p.sd = np.minimum(p.sd, sdist(p.ok, p.tpu)-1.); p.chip(0, 9, chip, 3., seed); p.t *= 1-.46*np.exp(-(np.maximum(p.sd, 0)/3.6)**2)
    if q is not None: lift(p, 'side', q, amp, low=8)
    if hemw: hem(p, hemw, 2.6)
    bumps(p, .45, 11, seed); return p
@piece('左肘甲', '左臂')
def _():
    def c(p): n = p.N0; f = p.poly('front', cat(ELB_F, A((500,200),(300,200)))); sd = inpoly(*p.xy('side'), ELB_S); X = p.P0[..., 0]; return np.where(n[..., 0] > .45, sd, (n[..., 1] < 0) & f & False) | (sd & (n[..., 1] > 0) & (n[..., 0] > -.35))
    sp = lambda a, y: -2.2+7.*np.exp(-((a-.40)/.075)**2-((y-253.5)/7)**2)+7.*np.exp(-((a-.47)/.055)**2-((y-253)/3.6)**2)+1.2*np.exp(-((y-259)/5)**2)      # 肘后面翘出来一个尖
    p = Patch('左肘甲', form.arm_grid(False, .02, .66, 226, 270, off=sp, dy=2.5), 6., 3.6, it=30); p.cut(c(p)); lift(p, 'side', [(757,238),(774,232),(790,240),(795,256),(776,257),(760,260)], 1., low=7); bumps(p, .4, 10, 121); return p
@piece('左前臂甲上片', '左臂')
def _():
    def c(p): x, y = p.xy('side'); b = np.interp(x, FA1_B[:, 0], FA1_B[:, 1]); f = sm(p.N0[..., 0], .25, .6)*sm(p.N0[..., 1], -.75, -.4); t = np.interp(x, FA1_T[:, 0], FA1_T[:, 1])*f+fore_top(arm_a(p))*(1-f)+.9*noise.fbm(p.u, p.v, 7., 5, 3); return (y > t) & (y < b-2.5*np.clip(-p.N0[..., 0], 0, 1))
    return plate_l('左前臂甲上片', 246, 318, lambda a, y: .3+1.7*np.exp(-((a-.34)/.11)**2-((y-257)/8)**2)+.25*sm(y, 290, 306), c, 131, [(748,268),(760,264),(794,263),(792,282),(778,304),(760,307),(744,303)], hemw=.25)
@piece('左前臂甲下片', '左臂')
def _():
    def c(p): x, y = p.xy('side'); return (y > 296) & (y < np.interp(x, FA2_B[:, 0], FA2_B[:, 1])-1.5*np.clip(-p.N0[..., 0], 0, 1))
    return plate_l('左前臂甲下片', 290, 362, lambda a, y: -2.1+1.0*sm(y, 303, 311)+1.5*sm(y, 331, 342)+.6*sm(y, 342, 350), c, 132, [(742,312),(757,314),(774,310),(772,330),(766,346),(750,340),(738,337)], hemw=.6)
@piece('右上臂缠壳', '右臂')
def _():
    c = lambda p: (738-p.P0[..., 2] > 158) & (738-p.P0[..., 2] < np.interp(p.xy('back')[0], RUP_B[:, 0], RUP_B[:, 1])); return wrap('右上臂缠壳', round_(True, 154, 250, -1.), 132, slope=.26, seed=103, cut=c, first=True)
@piece('右肘缠壳', '右臂')
def _():
    c = lambda p: (738-p.P0[..., 2] > 238+tilt(p, 4.6)+1.1*np.sin(p.u*.23)) & (738-p.P0[..., 2] < 262+tilt(p, 4.6)+np.sin(p.u*.19+1)); return wrap('右肘缠壳', round_(True, 232, 268, lambda a, y: .6+2.8*np.exp(-((a+.25)/.07)**2-((y-242.5)/4.5)**2)), 64, slope=.30, seed=104, cut=c, first=True)
@piece('右前臂缠壳', '右臂')
def _():
    c = lambda p: (738-p.P0[..., 2] > 254.5+tilt(p, 3.6)+1.*np.sin(p.u*.21+2)) & (738-p.P0[..., 2] < 345.5+1.2*np.sin(p.u*.3)); return wrap('右前臂缠壳', round_(True, 248, 352, lambda a, y: .3-1.9*sm(-y, -268, -260)+1.2*sm(y, 331, 336)), 146, slope=.24, seed=105, cut=c, first=True)
def calf(name, right):
    c = lambda p: (738-p.P0[..., 2] > (549 if not right else 551)+3.5*np.sin(p.u*.11+right)+1.5*np.sin(p.u*.5)-9*np.exp(-((p.u-(8 if right else -8))/9)**2)*0) & (738-p.P0[..., 2] < 692+2*np.sin(p.u*.13)); a0 = -.62 if right else -.38; return wrap(name, ring(form.CALF_R if right else form.CALF_L, a0, 536, 698, first=right), 176, slope=.0, seed=107+right, wid=(.95, 2.4), wob=2.2, cut=c, first=right)
@piece('右小腿缠壳', '腿')
def _(): return calf('右小腿缠壳', True)
@piece('左小腿缠壳', '腿')
def _(): return calf('左小腿缠壳', False)
@piece('颈缠带', '身子')
def _():
    c = lambda p: p.ok; return wrap('颈缠带', ring(form.NECK, -.5, 74, 133, dy=3.), 84, thick=2., slope=.0, dslope=.10, seed=111, wid=(.8, 2.0), curve=lambda U: 13.*np.exp(-(U/(U[-1]-U[0])/.15)**2)-3., cut=c)      # 下巴底下兜成 U 形

# 露在外面的边沿崩掉的碎口：(大口深, 大口宽, 小口深, 小口宽)。和邻片对缝的地方不崩
RAG = {'兜帽左': (.9, 9., .28, 3.4), '兜帽右': (.9, 9., .28, 3.4), '围领': (1.7, 7., 1., 3.), '兜帽后垂': (2.2, 8., 1.1, 3.2), '斜襟': (1.7, 7., 1., 3.), '披风左': (1.3, 9., .9, 3.2), '披风右': (1.3, 9., .9, 3.2), '左护肩前': (1.2, 7., .8, 3.), '左护肩后': (1.2, 7., .8, 3.), '左肘甲': (1., 6., .6, 2.8), '左前臂甲上片': (.8, 7., .4, 2.8), '左前臂甲下片': (.8, 7., .4, 2.8), '面罩': (0, 8., .35, 2.6)}
RAG.update({k: (1.1, 8., .8, 3.) for k in ('右前摆', '左前摆', '左侧摆', '右侧摆', '后摆左', '后摆右')}); RAG.update({k: (2.8, 17., .55, 3.6) for k in ('右内襟', '左内襟', '右里衬', '左里衬')})
def rag(p, name, J):
    """对缝处（离别的片边沿不到两三个单位）不动，其余的边按胞格崩掉一点。"""
    import cv2
    k = 4; P = p.surf()[::k, ::k]; m = np.abs(p.sd[::k, ::k]) < 6; d = np.full(m.shape, 9., np.float32)
    if J is not None and m.any(): d[m] = J(P[m])
    p.chip(*RAG[name], sum(map(ord, name)) % 97, keep=cv2.resize(np.clip((d-1.8)/2.4, 0, 1).astype(np.float32), p.sd.shape[::-1], interpolation=cv2.INTER_LINEAR))
TOL = {'兜帽左': .22, '兜帽右': .22, '面罩': .11, '围领': .26, '披风左': .5, '披风右': .5}
def joints(name):
    """到别的片边沿的距离：上一轮造好的片都在，就知道哪段边是对缝、哪段是露着的断边。"""
    from scipy.spatial import cKDTree
    import glob
    E = []
    for f in glob.glob(OUT+'*.pkl'):
        n = os.path.basename(f)[:-4]
        if n == name or n not in REG: continue
        try: d = pickle.load(open(f, 'rb')); E.append(d.get('edge0', d['mesh']['edge']))      # 用崩口以前的边，不然崩过的地方会越崩越开
        except Exception: pass
    if not E: return None
    T = cKDTree(np.vstack(E)); return lambda P: T.query(P)[0]
def make(name, tol=None, force=False):
    fn = OUT+name+'.pkl'
    t = time.time(); r = REG[name]; p = r['f'](); J = joints(name); e0 = p.surf()[np.abs(p.sd) < 1.6/p.tpu][::3].astype(np.float32)
    if name in RAG: rag(p, name, J)
    if burn.ON: burn.cut(p, name)
    wr = getattr(p, 'kind', '') == 'wrap'; tol = tol or TOL.get(name, .46 if wr else .32)
    p.sd = p.sd-INSET; M = p.build(joint=J, **(dict(minloop=burn.MIN, isles=60.) if burn.ON and name in burn.CUT else {}), bstep=.32 if r['group'] in ('长衣', '领披') else .24, tol=tol, tolin=1.1 if wr else .6, grid=15. if not wr else 12., seed=abs(hash(name)) % 997 if False else sum(map(ord, name)) % 997); d = dict(name=name, group=r['group'], mesh=M, tpu=p.tpu, org=p.org, P0=p.P0.astype(np.float32), N0=p.N0.astype(np.float16), H=p.H, sd=p.sd, t=p.t.astype(np.float16), ok=p.ok, D=p.D, tags={k: v for k, v in p.tags.items()}, kind=getattr(p, 'kind', 'shell'), edge0=e0, **({} if p.Q0 is p.P0 else dict(Q0=p.Q0.astype(np.float32), M0=p.M0.astype(np.float16))))
    with open(fn+'~', 'wb') as f: pickle.dump(d, f, 4)
    os.replace(fn+'~', fn)          # 写完再换上去：别的进程正在读邻片的边
    print(f"{name}  {p.w}x{p.h}  拉伸{p.st}  面{len(M['F'])}（外{(M['part']==0).sum()} 内{(M['part']==1).sum()} 断口{(M['part']==2).sum()}） {time.time()-t:.1f}s", flush=True); return d
def safe(n):
    try: make(n)
    except Exception as e: import traceback; print('!!', n, traceback.format_exc()[-900:], flush=True)
if __name__ == '__main__':
    n = [a for a in sys.argv[1:]] or list(REG)
    from multiprocessing import Pool
    import numba; names = [k for k in REG if k in n or REG[k]['group'] in n]
    if len(names) == 1: safe(names[0])
    else:
        with Pool(4) as P: P.map(safe, names, chunksize=1)
