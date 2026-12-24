"""烧着的那条左臂、右肘，还有左边披风的边。照用户给的那张成图：火从壳里头烧出来，壳裂开、缺口，破口边上烤成淡金色。
pieces.py 切壳、paint.py 上色都来这里问；环境变量 HB_BURN=0 就是没烧的那套（和三视图一样完好）。
  python burn.py 图 输出.jpg      把左右胳膊展开成平面，看破口开在哪
破口都写在胳膊展开的坐标里：a 是绕臂一圈的位置（0 正前，左臂 .25 是外侧、-.25 贴着身子；右臂反过来），y 是三视图上的高度，宽窄按实际长度算。"""
import os, sys, numpy as np, numba as nb
import form, noise
ON = os.environ.get('HB_BURN', '1') == '1'
def sm(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def ell(y, right=False): return np.moveaxis(form.dome(form.ARM_R if right else form.ARM_L, np.clip(y, 126.3, 352.).astype(float), 126.2), -1, 0)
def ay(P, right=False):
    """空间里的点 → (a, y, 那个高度上一圈多长)。"""
    y = 738.-P[..., 2]; X, hx, Y, hy = ell(y, right); return (np.arctan2((P[..., 0]-X)/hx, -(P[..., 1]-Y)/hy)/(2*np.pi)).astype(np.float32), y.astype(np.float32), (np.pi*(hx+hy)).astype(np.float32)

# ---------- 破口的形状。返回陷进破口多深（单位），外面是负的 ----------
@nb.njit(cache=True, fastmath=True, parallel=True)
def _line(A, Y, C, P, O):
    for k in nb.prange(A.size):
        a = A.flat[k]; y = Y.flat[k]; c = C.flat[k]; b = -99.
        for i in range(len(P)-1):
            ax = P[i, 0]-a; ax -= np.round(ax); ax *= c; bx = ax+(P[i+1, 0]-P[i, 0])*c; ay_ = P[i, 1]-y; by = P[i+1, 1]-y; dx = bx-ax; dy = by-ay_; t = min(max(-(ax*dx+ay_*dy)/(dx*dx+dy*dy+1e-9), 0.), 1.); e = P[i, 2]+(P[i+1, 2]-P[i, 2])*t-np.sqrt((ax+dx*t)**2+(ay_+dy*t)**2)
            if e > b: b = e
        O.flat[k] = b
@nb.njit(cache=True, fastmath=True, parallel=True)
def _poly(A, Y, C, P, O):
    n = len(P)
    for k in nb.prange(A.size):
        a = A.flat[k]; y = Y.flat[k]; c = C.flat[k]; d = 1e9; s = False; j = n-1
        for i in range(n):
            ax = (P[j, 0]-a)*c; ay_ = P[j, 1]-y; bx = (P[i, 0]-a)*c; by = P[i, 1]-y; dx = bx-ax; dy = by-ay_; t = min(max(-(ax*dx+ay_*dy)/(dx*dx+dy*dy+1e-9), 0.), 1.); e = (ax+dx*t)**2+(ay_+dy*t)**2
            if e < d: d = e
            if (ay_ > 0) != (by > 0) and ax+(bx-ax)*(-ay_)/(by-ay_) > 0: s = not s
            j = i
        O.flat[k] = np.sqrt(d) if s else -np.sqrt(d)
def run(f, a, y, c, P): O = np.empty(a.shape, np.float32); f(*(np.ascontiguousarray(v, np.float32) for v in (a, y, c)), np.asarray(P, np.float32), O); return O
line = lambda P: lambda a, y, c: run(_line, a, y, c, P)
poly = lambda P: lambda a, y, c: run(_poly, a, y, c, P)
def teeth(a, y, c, w, amp, seed): u = a*c/w+.35*noise.fbm(a*c, y*0+seed, w*1.7, seed, 2); return (2*np.abs(u-np.floor(u)-.5)-.5)*amp*(1+.7*noise.fbm(a*c, y*0+seed+9., w*2.3, seed+1, 2))      # 一排长短不齐的尖茬
def band(top, bot, t=(8., 5.), b=(7., 3.5), seed=0):
    """横着绕过去的一道缺口：上沿、下沿各是一条 (a, y) 线，边上带尖茬。"""
    T, B = np.array(top, float), np.array(bot, float); return lambda a, y, c: np.minimum(y-np.interp(a, T[:, 0], T[:, 1])-teeth(a, y, c, *t, seed+3), np.interp(a, B[:, 0], B[:, 1])+teeth(a, y, c, *b, seed+7)-y).astype(np.float32)
SHAPE = dict(
    seam=line([(.196, 133, .2), (.205, 141, 1.3), (.212, 150, 2.1), (.218, 160, 2.9), (.222, 171, 2.6), (.223, 181, 3.6), (.226, 193, 4.6)]),      # 护肩前后两半的接缝撑开了，针脚横在火上
    capf=line([(.218, 160, 1.7), (.165, 166, 1.2), (.125, 161, 1.0), (.09, 164, .5)]), capb=line([(.222, 170, 1.8), (.28, 163, 1.3), (.33, 167, .9), (.372, 160, .2)]),
    lace=poly([(-.05, 135), (.0, 131.5), (.05, 133), (.10, 138), (.122, 147), (.10, 156), (.062, 155), (.045, 163), (.03, 174), (-.05, 176)]),      # 肩头里侧烧成一片镂空的花边
    arch=poly([(-.06, 166), (.03, 165), (.058, 174), (.066, 186), (.05, 198), (.02, 205), (-.06, 206)]),
    spots=line([(.018, 178, 2.6), (.024, 181, 2.2)]), slit=line([(.052, 192, 1.6), (.068, 198, 2.8), (.05, 206, 1.8)]), inner=line([(-.15, 190, .8), (-.128, 203, 2.4), (-.152, 216, 3.0), (-.128, 230, 3.4), (-.15, 243, 4.4), (-.14, 256, 6.)]),
    up=line([(.226, 188, 3.4), (.205, 197, 2.5), (.24, 206, 3.2), (.212, 216, 2.3), (.25, 226, 3.4), (.225, 236, 2.3), (.255, 246, 3.0), (.235, 256, 2.8), (.25, 264, 3.4)]),      # 胳膊外侧从肩一直裂到腕，正面看就是那道烧亮的轮廓
    up1=line([(.24, 206, 1.6), (.30, 211, 1.1), (.345, 207, .3)]), up2=line([(.212, 216, 1.7), (.15, 221, 1.2), (.11, 216, .3)]),
    elbow=band([(-.5, 266), (-.42, 262.5), (-.34, 264), (-.25, 262), (-.12, 256), (0, 252), (.08, 253.5), (.16, 257.5), (.22, 259), (.30, 257), (.38, 258), (.46, 264), (.5, 266)], [(-.5, 262), (-.42, 265.5), (-.34, 274), (-.25, 282), (-.12, 278.5), (0, 274), (.08, 270.5), (.16, 266.5), (.22, 264.5), (.30, 262.5), (.38, 261), (.46, 260), (.5, 262)], (9., 7.), (7.5, 4.), 11),
    fore=line([(.25, 262, 3.4), (.275, 272, 2.3), (.24, 284, 3.2), (.268, 296, 1.9), (.235, 308, 2.8), (.262, 320, 1.9), (.24, 332, 3.0), (.255, 347, 3.8)]), fo1=line([(.24, 284, 1.8), (.17, 289, 1.4), (.12, 285, 1.0), (.09, 291, .3)]), fo2=line([(.268, 296, 1.6), (.34, 301, 1.1), (.39, 296, .3)]), fo3=line([(.262, 320, 1.4), (.33, 326, 1.0), (.365, 321, .3)]),
    strip=line([(-.17, 272, 4.5), (-.13, 288, 5.2), (-.15, 300, 4.0), (-.11, 312, 4.8), (-.13, 323, 3.8), (-.10, 336, 5.)]),
    wrist=band([(-.5, 347), (-.36, 341), (-.25, 331), (-.10, 325.5), (0, 324), (.1, 325), (.2, 328), (.3, 333), (.42, 344), (.5, 347)], [(-.5, 372), (.5, 372)], (7.5, 6.), (7., 0.), 23),
    rgap=band([(-.5, 247.5), (-.25, 249.5), (0, 247), (.13, 243.5), (.27, 241.5), (.4, 244), (.5, 247.5)], [(-.5, 258), (-.36, 256), (-.25, 256.5), (-.1, 260), (0, 266), (.13, 275), (.27, 280), (.4, 270), (.5, 258)], (6., 2.2), (6.5, 3.), 37))
# 哪几块上开哪几处；数是比原形状多开（正）或少开（负）多少。底下一层比上面一层开得小，破口才看得出一层层的厚度
CUT = {'左护肩前': dict(seam=0, capf=0, lace=0), '左护肩后': dict(seam=0, capb=0), '左上臂甲': dict(seam=-1.1, lace=-1.6, arch=0, up=0, up1=0), '左上臂叠片': dict(up=0, up1=0, up2=0, arch=-1.5, slit=.8), '左上臂缠壳': dict(seam=-2.2, lace=-3.4, spots=0, slit=0, inner=0, up=-1.5, elbow=-.8),
       '左肘甲': dict(up=0, elbow=0), '左前臂甲上片': dict(elbow=0, fore=0, fo1=0, fo2=0, strip=0), '左前臂甲下片': dict(fore=0, fo2=0, fo3=0, strip=0, wrist=0), '右上臂缠壳': dict(rgap=0), '右前臂缠壳': dict(rgap=0)}
LACE = {'左护肩前': ('lace', 6.6, .95, .16), '左前臂甲上片': ('strip', 7.5, .8, .12), '左前臂甲下片': ('strip', 7.5, .8, .12)}      # 镂空处留着细细的筋：(哪一处, 格子多大, 筋半宽, 留几成实心的)
SPIKE = [(-.285, 236.5, 9.), (-.155, 232.5, 10.), (-.035, 240, 8.6)]      # 右肘外侧竖着的三片尖壳：(a, 尖有多高, 半宽)
def opening(name, a, y, c, only=None):
    """这一块上，每点陷进破口多深。位置先整体抖一抖（各层抖得一样），线条才不像尺子画的。"""
    S = np.full(a.shape, -99., np.float32); u = a*c; a, y = a+(2.6*noise.fbm(u, y, 13., 611, 3)+.9*noise.fbm(u, y, 4., 613, 2))/c, y+2.4*noise.fbm(u, y, 12., 612, 3)
    for k, g in CUT[name].items():
        if only is None or k in only: S = np.maximum(S, SHAPE[k](a, y, c)+g)
    return S
def right(name): return name[0] == '右'
def spikes(a, y, c):
    """右肘外侧：前臂口上翻起来的一圈碎沿，竖着三片尖壳，尖朝外撇。"""
    low = 266.+1.6*noise.fbm(a*c, y*0, 9., 621, 3); S = np.minimum(y-262.+1.6*noise.fbm(a*c, y*0, 7., 622, 3), np.minimum(np.interp(a, [-.47, -.42, .05, .10], [255, 267, 267, 255])-y+low-266, 9.))
    for q, t, w in SPIKE: k = np.clip((y-t)/(266-t), 0, 1); S = np.maximum(S, np.where(y > t, np.minimum(w*k**1.15-np.abs((a-q)*c+3.4*(1-k)**2+.7*np.sin(y*.45+q*40)), low-y), -9.))
    return S.astype(np.float32)
def cut(p, name):
    """在造壳的画布上开破口。"""
    if name == '披风左': return cape(p)
    if name not in CUT and name != '右肘缠壳': return
    from shell import sdist
    P = p.surf(); a, y, c = ay(P, right(name)); sd0 = sum(map(ord, name)) % 91
    if name == '右肘缠壳':      # 缠带烧没了，换成三片尖的瓷
        p.kind = 'shell'; p.tags = {}; p.D[:] = 0; p.H = (1.1+.5*noise.fbm3(p.P0, 9., 71, 3)+2.6*sm(-y, -262, -238)).astype(np.float32); p.t[:] = 1.3+2.1*sm(y, 236, 262); S = spikes(a, y, c)-(noise.cells(p.u, p.v, 3.2, sd0, warp=.5)[1]*.8).astype(np.float32); p.sd = np.minimum(sdist(p.ok, p.tpu)-1., S); return
    S = opening(name, a, y, c); r1, r2 = noise.cells(p.u, p.v, 7.5, sd0, warp=1.2)[1], noise.cells(p.u, p.v, 2.9, sd0+5, warp=.5)[1]; w = np.clip(1.6+S*.5, .35, 1.)      # 细缝里抖得轻一点，免得堵死
    if 'strand' in p.tags: I = np.maximum(p.tags['strand'], 0); r1 = ((I*.7548776662+.37) % 1).astype(np.float32); e = S+((r1-.5)*5.2+(r2-.5)*1.2)*w      # 缠带：一条条断得长短不齐
    else: e = S+((r1-.5)*3.4+(r2-.5)*1.7)*w
    hole = e > 0
    if name in LACE:
        k, z, rib, solid = LACE[name]; L = opening(name, a, y, c, [k]); D, q, _ = noise.cells(p.u, p.v*.8, z, sd0+31, warp=1.6, wsize=6.); D2 = noise.cells(p.u, p.v, z*.5, sd0+37, warp=.7)[0]; keep = (D < rib*(.55+.9*q)) | (q < solid) | ((D2 < .42) & (q > .62)); others = opening(name, a, y, c, [j for j in CUT[name] if j != k]) if len(CUT[name]) > 1 else L*0-99; hole = np.where(L > others, hole & ~keep, hole)
    p.sd = np.minimum(p.sd, -sdist(hole & p.ok, p.tpu)); p.tags['burn'] = np.clip(-e, -2, 60).astype(np.float32)
def cape_zone(P): y = 738.-P[..., 2]; return sm(y, 250, 380)*sm(np.abs(P[..., 0]), 14, 34)+sm(y, 610, 650)*(P[..., 0] > 4)      # 左披风外侧那条边，从肘往下，连着底边
def cape(p): z = np.clip(cape_zone(p.P0), 0, 1); r = noise.cells(p.u, p.v, 13., 7, warp=2.)[1]; r2 = noise.cells(p.u, p.v, 4.6, 8, warp=.8)[1]; p.sd = p.sd-(z*(6.5*r**2.2+2.2*r2**1.5)).astype(np.float32)
MIN = 7.      # 破口多小就不要了（一圈的长度）

# ---------- 上色 ----------
GOLD, SOOT, WARM = np.array([.52, .345, .155], np.float32), np.array([.055, .034, .020], np.float32), np.array([1.03, .96, .83], np.float32)
PAINT = {*CUT, '右肘缠壳', '披风左', '左手套壳', '左侧摆'}
def shade(name, kind, P, N, sd, alb, rough, crack, h):
    """给已经上好色的一张画布加上火烤的痕迹。返回 底色、粗糙、起伏、亮度（0..1，给自发光贴图）。"""
    from paint import ss, mix, fbm3, cells3
    y = 738.-P[:, 2]; n = len(P); n1, n2, n3 = fbm3(P, 7., 301, 3), fbm3(P, 2.6, 302, 3), fbm3(P, 16., 303, 2)
    if name in ('披风左', '左侧摆'):
        z = np.clip(cape_zone(P), 0, 1) if name == '披风左' else .55*sm(y, 600, 660)*sm(P[:, 0], 40, 70); d = np.abs(sd) if sd is not None else np.zeros(n, np.float32); z = z*ss(n3+.5*n1, -.55, .35)
        if kind == 'rim': d = np.zeros(n, np.float32)+.4
        lit = z*np.exp(-d/1.5)*(.75+.35*n2); soot = z*np.exp(-((d-3.)/3.2)**2)*.62; w = z*np.exp(-d/9)
        alb = mix(alb, SOOT, soot*(.7+.4*n1).clip(0, 1)); alb = mix(alb, alb*WARM, w); return alb, rough, h, np.clip(lit, 0, 1)*(.8 if kind != 'in' else .5)
    if name == '左手套壳': S = 338.5-y-1.5*np.abs(n1); d = np.maximum(y-338.5, 0); cap = sm(y, 372, 350)
    elif name == '右肘缠壳': a, y, c = ay(P, True); S = spikes(a, y, c); d = np.abs(S)*1.9 if kind == 'out' else np.full(n, .4, np.float32)*1.; cap = sm(y, 265.5, 261)*(.34+.62*sm(y, 240, 258))*np.clip(.85+.5*n1, .3, 1)      # 贴着火的根上最亮，往尖上暗下去，压在前臂上的底边不亮
    else: a, y, c = ay(P, right(name)); S = opening(name, a, y, c); d = np.maximum(-S, 0); cap = np.ones(n, np.float32)
    if kind == 'out' and sd is not None and name != '左手套壳': d = np.where((d < 7) & (sd < 6), np.minimum(np.maximum(sd, 0)+.0, d+1.5), d)
    if name in LACE: L = SHAPE[LACE[name][0]](a, y, c); d = np.where(L > 0, np.minimum(d, .8+.9*np.abs(n2)), d)
    d = d*(1+.35*n1)+.5*np.maximum(n2, 0)
    tan = .35 if name == '右肘缠壳' else 1.      # 那三片尖壳太窄，整片烤黄了就不像瓷的
    if kind == 'rim': near = ss(d, 4.5, 1.); lit = near*np.clip(.86+.25*n2, .25, 1); alb = mix(alb, GOLD, .75*near*tan); return alb, rough, h, np.clip(lit*cap, 0, 1)
    if kind == 'in': near = np.exp(-d/9.); alb = mix(alb, GOLD*1.1, .8*tan*np.exp(-d/6.)); return alb, rough, h, np.clip(near*(.62+.25*n1)*cap, 0, 1)
    # 外面：最外一线白亮，往里一两单位是烤透的淡金色，再往里是一圈焦痕，慢慢回到白瓷；裂纹里还透着光
    edge, gold, ring, far = np.exp(-(d/.42)**1.2), np.exp(-(d/2.3)**1.5), np.exp(-((d-2.9)/1.7)**2), np.exp(-d/9.); dc, cc, _ = cells3(P, 2.6, 311, warp=.5, wsize=2.); burnt = ss(cc, .74, .92)*ss(dc, .05, .4)
    alb = mix(alb, alb*WARM, far); alb = mix(alb, GOLD*(.75+.60*cc)[:, None], .86*tan*np.exp(-(d/3.6)**1.6)); alb = mix(alb, SOOT*1.6, np.clip(ring*(.30+.40*n1)+.75*burnt*np.exp(-d/4.5), 0, .8)); k = np.clip(crack, 0, 1)*np.exp(-d/4.2)
    lit = np.maximum(.92*edge, .50*gold*(1-.75*burnt)*(.8+.5*n2)); lit = np.maximum(lit, .62*k); return alb, np.clip(rough+.1*gold, 0, 1), h-.25*burnt*gold, np.clip(lit*cap, 0, 1)
RAMP = np.array([(0, 0, 0, 0), (.12, .015, .006, .0015), (.30, .085, .039, .011), (.50, .24, .138, .052), (.70, .46, .335, .172), (.86, .72, .63, .44), (1., 1., .965, .86)], np.float32)      # 照材质里 3 倍亮度配的：淡金色那段乘完还不到 1，只有白热的地方会晕光
def glow(h):
    """亮度 → 颜色（线性）：深琥珀 → 淡金 → 近白。最亮处就是规范色板里塔顶火的那个白。"""
    h = np.clip(h, 0, 1); return np.stack([np.interp(h, RAMP[:, 0], RAMP[:, k]) for k in (1, 2, 3)], -1).astype(np.float32)

# ---------- 壳里头的火：贴着黑影胳膊的一层，只在破口底下亮 ----------
CORE = {'左臂内火': (False, 131., 353., ('左护肩前', '左护肩后', '左上臂甲', '左上臂缠壳', '左前臂甲上片', '左前臂甲下片')), '右肘内火': (True, 236., 288., ('右上臂缠壳', '右前臂缠壳'))}
def under(name, a, y, c):
    """从外往里一层层看进来，这里是不是露着。左上臂的内层是缠壳，前臂没有缠壳。"""
    if name == '右肘内火': return SHAPE['rgap'](a, y, c)+2.5
    w = opening('左上臂缠壳', a, y, c); f = np.maximum(opening('左前臂甲上片', a, y, c), opening('左前臂甲下片', a, y, c)); cap = np.maximum(opening('左护肩前', a, y, c), opening('左护肩后', a, y, c)); return np.where(y < 158, cap, np.where(y < form_top(a)+4, w, f))
def form_top(a): return np.interp(a, [-.5, -.38, -.25, 0, .12, .25, .5], [258.5, 267, 281, 272, 266, 261.5, 258.5])
def body(R, a, y):
    """黑影胳膊的表面离胳膊大形多远：从胳膊中线往外打射线量。"""
    import scene
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    M = scene.load('黑影身子')['mesh']; g = rs.EmbreeScene(); TriangleMesh(g, M['V'][M['F']].astype(np.float32)); q = form.arm(R, a, y).reshape(-1, 3); X, hx, Y, hy = ell(y, R); o = np.stack([X, Y, 738.-y], -1).reshape(-1, 3); d = q-o; l = np.linalg.norm(d, axis=1)
    return np.clip((g.run(o.astype(np.float32), (d/l[:, None]).astype(np.float32), query='DISTANCE')-l).reshape(a.shape), -14, np.where(y > 300, 5, -2))
def core(name):
    """一层薄管子，按破口剪掉用不着的格子。"""
    R, y0, y1, _ = CORE[name]; ys = np.linspace(y0, y1, int((y1-y0)/4.2)+1); A = np.linspace(-.5, .5, 37); a, y = np.meshgrid(A, ys); c = ay(form.arm(R, a, y), R)[2]; lum = noise.fbm(a*c, y, 8., 77, 3); off = np.maximum(body(R, a, y)+.8, -9.)+.5*lum.astype(float)*np.where(y > 318, .3, 1.); off[:, -1] = off[:, 0]; V = form.arm(R, a, y, off); ni, nj = a.shape; S = under(name, a.astype(np.float32), y.astype(np.float32), c)
    i = np.arange(ni*nj).reshape(ni, nj); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); keep = np.stack([S[:-1, :-1], S[1:, :-1], S[1:, 1:], S[:-1, 1:]]).max(0) > -7.5; q = q[keep]; F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); V = V.reshape(-1, 3); C = np.stack([form.arm(R, a, y, -40.)], 0)[0].reshape(-1, 3); fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]])
    if (fn*(V[F].mean(1)-C[F].mean(1))).sum() < 0: F = F[:, ::-1]
    N = np.zeros_like(V); fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); [np.add.at(N, F[:, k], fn) for k in range(3)]; N.reshape(ni, nj, 3)[:, 0] += N.reshape(ni, nj, 3)[:, -1]; N.reshape(ni, nj, 3)[:, -1] = N.reshape(ni, nj, 3)[:, 0]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); k, r = np.unique(F, return_inverse=True); r = r.reshape(-1, 3)
    return dict(sub='core', right=R, fn={}, dense=(V[k].astype(np.float32), N[k].astype(np.float32)), mesh=dict(V=V[k].astype(np.float32), N=N[k].astype(np.float32), F=r.astype(np.int32), part=np.zeros(len(r), np.int8), vpart=np.zeros(len(k), np.int8)))
def core_shade(name, P):
    """火芯：白亮的底子上浮着一片片暗下去的炭皮，离破口越远越暗。"""
    from paint import ss, mix, fbm3, cells3
    a, y, c = ay(P, right(name)); S = under(name, a, y, c); n1, n2 = fbm3(P, 9., 401, 3), fbm3(P, 3., 402, 3); d1, c1, _ = cells3(P, 5.2, 403, warp=1.2, wsize=4.); crust = ss(c1+.25*n2, .62, .86)*ss(d1, .1, .8); hot = ss(S, -6.5, .3); lit = hot*(.84+.16*n1+.10*n2)*(1-.34*crust)
    if name == '左臂内火': lit = lit*np.clip(np.where(y < 176, .80, np.where(y < 246, .86, 1.)), 0, 1)
    alb = mix((SOOT*.8)[None], (GOLD*.7)[None], np.clip(lit, 0, 1)); return alb.astype(np.float32), np.full(len(P), .9, np.float32), np.zeros(len(P), np.float32), (.35*n2-.5*crust).astype(np.float32), np.clip(lit, 0, 1).astype(np.float32)
if __name__ == '__main__':
    import cv2
    K, KY, y0, y1 = 1000, 4.6, 124., 356.; Y, X = np.mgrid[0:int((y1-y0)*KY), 0:K]; a, y = (X/K-.5).astype(np.float32), (Y/KY+y0).astype(np.float32); ims = []
    for R in (False, True):
        c = ay(form.arm(R, a, y), R)[2]; im = np.zeros((*a.shape, 3), np.float32)+.12
        for n in CUT:
            if right(n) != R: continue
            S = opening(n, a, y, c); g = np.array(np.random.default_rng(sum(map(ord, n))).uniform(.25, 1., 3), np.float32); im = np.where((S > 0)[..., None], im+g*.22, im); im = np.where((np.abs(S) < .35)[..., None], g, im)
        if R: im = np.where((spikes(a, y, c) > 0)[..., None], .9, im)
        im = (np.clip(im, 0, 1)*255).astype(np.uint8).copy()
        for v in range(130, 356, 10): cv2.line(im, (0, int((v-y0)*KY)), (K, int((v-y0)*KY)), (80, 80, 80) if v % 50 else (150, 130, 30), 1); cv2.putText(im, str(v), (2, int((v-y0)*KY)-2), 0, .4, (255, 255, 255), 1)
        for v in np.arange(-.5, .5, .1): cv2.line(im, (int((v+.5)*K), 0), (int((v+.5)*K), im.shape[0]), (80, 80, 80), 1); cv2.putText(im, f'{v:.1f}', (int((v+.5)*K)+2, 12), 0, .4, (255, 255, 255), 1)
        ims.append(im)
    cv2.imwrite(sys.argv[2], np.hstack(ims), [1, 92])
