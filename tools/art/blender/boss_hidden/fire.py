"""身上的火：哪儿冒火、怎么跟着人走。火苗的动图是 flame.py 出的那张。
每一簇火是一条面朝镜头的软带子：根绑在骨头上；往上的每一截，留在根刚才待过的地方。人站着，火直着往上；一冲一挥，火就甩在后头。
  python fire.py 输出.json         火根的表（位置、跟哪几根骨头、多高），网页和游戏里照着它冒火
在 Blender 里：
  f = Fire(rig); f.feed(st)        每 1/60 秒喂一格（st 是动作引擎的一格），换了一段先 f.clear()
  Sheets(f).update(eye)            摆到场景里。eye：镜头位置；平行投影就给 (方向,)，方向指着镜头
  f.power['剑'] = 1.6              哪一处火大火小（0 是灭）：左臂 右肘 兜帽 剑 披风 长衣"""
import json, os, sys, numpy as np
from scipy.spatial import cKDTree
import burn, flame, form
from rig import Rig, lbs
from skel import M, P3, b3
GROUP = ('左臂', '右肘', '兜帽', '剑', '披风', '长衣'); SEG, COL, FINE = 14, 3, 40      # 带子分几截、横着分几格；中线先细分成几段再匀
FPS, KEEP = 24., 170                                                   # 动图一秒放几格（小火放得快一点）；记住根最近多少格的位置
RISE = 19.                                                             # 动图里的火从根冒到顶要走几格
def licks(n, y, sides, H, tall, seed):
    """一溜小火舌，沿着胳膊排开、绕着臂错开，高矮不一，隔几簇冒一簇高的。一行是：绕臂的位置 a、高度 y（同 burn.py）、火多高（厘米）、多亮。"""
    q = np.random.default_rng(seed); return tuple((sides[i % len(sides)]+q.uniform(-.03, .03), y[0]+(y[1]-y[0])*(i+.5)/n, q.uniform(*(tall if i % 7 == 3 else H)), q.uniform(.85, 1.)) for i in range(n))
ARM_L = licks(32, (132, 345), (.25, .02, .44, .27, .12, .36), (12, 22), (26, 33), 11)
ARM_R = licks(10, (252, 270), (-.25, .05, -.38, -.12, .40), (9, 16), (18, 22), 3)
BACK = ((34, 26, 106, 17, .9), (42, 32, 112, 24, .9), (52, 30, 118, 19, .95), (62, 28, 124, 27, 1.), (72, 24, 130, 18, 1.), (-36, 28, 108, 15, .7), (-46, 32, 114, 22, .75), (-58, 32, 122, 16, .7), (-70, 28, 130, 21, .7))      # 兜帽和肩膀后头：X、Y、y、多高、多亮
def spots(r):
    """每簇火的根。g 哪一处；p、n 静止时的位置和朝外的方向；wi、ww 跟哪几根骨头；H 多高（米）；out 往外拱多少（按高度算）；set 用哪一段动图、ph 从第几格起、flip 左右翻；life 甩起来拖多长（各不一样，才不像一排穗子）；gain 多亮。"""
    trees, O = {}, []
    def near(p, names):
        if names not in trees: i = np.nonzero(np.isin(r.own, [r.piece[n] for n in names if n in r.piece]))[0]; trees[names] = (cKDTree(r.V[i]), i)
        t, i = trees[names]; return i[t.query(p)[1]]
    def add(g, p, n, H, gain, like=None, bone=None, out=.05):
        k = len(O); wi, ww = (r.wi[like], r.ww[like]) if bone is None else ([r.i[bone], 0, 0, 0], [1., 0, 0, 0]); q = (k*.61803+.13) % 1; O.append(dict(g=GROUP.index(g), p=p, n=np.asarray(n, float)/np.linalg.norm(n), wi=wi, ww=ww, H=H, out=out, set=k % 2, ph=q*32, flip=1-2*((k//2) % 2), life=.55+.9*((k*.41421+.37) % 1), gain=gain))
    for R, rows, g in ((False, ARM_L, '左臂'), (True, ARM_R, '右肘')):
        side = '右' if R else '左'; names = tuple(n for n in r.pieces if n[0] == side and any(q in n for q in ('护肩', '臂', '肘', '手套')) and '火' not in n)
        for a, y, h, k in rows: q, o = (form.arm(R, np.array([a]), np.array([float(y)]), e)[0] for e in (0., 5.)); add(g, b3(q), b3(o-q), h/100, k, near(b3(q), names), out=min(.45, 6.5/h))
    for x, y, h, H, k in BACK: add('兜帽', b3(P3(x, y, h)), (-.8, .5*np.sign(x), .2), H/100, k, bone='chest', out=.04)
    s0 = r.rh[r.i['sword']]
    row = lambda n, a, b, H, K: [(a+(b-a)*t, (H[0]+(H[1]-H[0])*t)*(.85, 1.5, .95, .8, 1.2)[i % 5], K[0]+(K[1]-K[0])*t) for i, t in enumerate(np.linspace(0, 1, n))]      # 一排火：位置从 a 到 b，越往后越高、越亮，挨着的高矮错开
    for e in (1, -1):
        for t, h, k in row(11, .24, .90, (8, 15), (.95, 1.25)): add('剑', s0+[e*.0125, 0, -min(t+.03*(e > 0)+.012*np.sin(t*75+e), .915)], (e, .0, .15), h/100, k, bone='sword', out=.12)
    add('剑', s0+[0, 0, -.925], (0, 0, -1), .26, 1.3, bone='sword', out=.02)
    i = np.nonzero(r.own == r.piece['披风左'])[0]; V = r.V[i]
    for z, h, k in row(14, .99, .06, (10, 20), (.55, 1.)): m = np.nonzero(np.abs(V[:, 2]-z) < .02)[0]; j = i[m[V[m, 1].argmax()]]; add('披风', r.V[j].astype(float), (-.45, 1, 0), h/100, k, j, out=.2)
    for y, h, k in row(11, .10, .96, (9, 20), (.55, 1.)): m = np.nonzero(np.abs(V[:, 1]-y*V[:, 1].max()) < .02)[0]; j = i[m[V[m, 2].argmin()]]; add('披风', r.V[j].astype(float), (-.7, .6, 0), h/100, k, j, out=.2)
    i = np.nonzero(np.isin(r.own, [r.piece[n] for n in ('左侧摆', '后摆左', '左前摆')]))[0]; V = r.V[i]      # 披风的火从长衣左边绕出来，一路舔到拖在地上的底边
    for z, h, k in row(13, .90, .04, (11, 21), (.55, 1.)): m = np.nonzero((np.abs(V[:, 2]-z) < .02) & (V[:, 0] < .02))[0]; j = i[m[V[m, 1].argmax()]]; add('长衣', r.V[j]+np.array([-.02, 0, 0]), (-.35, 1, 0), h/100, k, j, out=.2)
    for a, h, k in row(8, 48, 136, (15, 16), (.9, .9)): d = np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0]); m = np.nonzero(V[:, 2] < .03)[0]; j = i[m[(V[m]@d).argmax()]]; add('长衣', r.V[j].astype(float), d, h/100, k, j, out=.15)
    return {k: np.array([o[k] for o in O]) for k in O[0]}
def wob(x): return np.sin(x)+.5*np.sin(x*2.17+1.3)+.25*np.sin(x*4.31+.7)
class Fire:
    def __init__(s, rig, wind=(0, 0, 0)):
        s.r, s.o, s.wind = rig, spots(rig), np.asarray(wind, float); s.power = dict.fromkeys(GROUP, 1.); o = s.o; s.rate = FPS*np.clip((.34/o['H'])**.5, .85, 1.7); s.v = np.linspace(0, 1, SEG+1); s.lag = (RISE*o['life']/s.rate)[:, None]*np.log(1+1.4*s.v)/np.log(2.4); s.clear()      # lag：带子上每一截是多久以前从根冒出来的
        q = np.random.default_rng(5); w = o['H']*o['gain']*np.where(o['g'] == 3, .5, 1); s.sp = [dict(k=int(q.choice(len(w), p=w/w.sum())), T=q.uniform(1.1, 2.4), ph=q.uniform(), a=q.uniform(0, 6.28, 3), up=q.uniform(.20, .46), r=q.uniform(.0016, .0034)) for _ in range(34)]
    def clear(s): s.t, s.P, s.N = 0., None, None
    def feed(s, st):
        o = s.o; f = lambda x: np.ascontiguousarray(x, np.float32); p, n = lbs(f(o['p']), f(o['n']), o['wi'].astype(np.int16), f(o['ww']), f(s.r.rh), f(st['head']), f(st['Rw']), np.ones(len(s.r.names), np.float32))
        if s.P is None: s.P, s.N = np.repeat(p[None], KEEP, 0), n
        else: s.P = np.concatenate([p[None], s.P[:-1]]); s.N = n; s.t += 1/60
    def past(s, k, sec):
        """第 k 簇的根 sec 秒以前在哪（两格之间顺着弧线取）。"""
        x = np.clip(np.asarray(sec)*60, 0, KEEP-3.001); i = x.astype(int); f = (x-i)[..., None]; a, b, c, d = (s.P[np.maximum(i+j, 0), k] for j in (-1, 0, 1, 2)); return b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)))
    def spine(s, H):
        """每簇火的中线：根刚才走过的路，加上火自己往上冒的那一截。走得再快，尾巴也只留最近的一段（两个多火高），按长短匀开。返回 点 (n, SEG+1, 3)、多长。"""
        o, n = s.o, len(H); q = np.linspace(0, 1, FINE+1); t = q*s.lag[:, -1:]; up = (2.4**q-1)/1.4; c = s.past(np.arange(n)[:, None], t)+s.wind*t[..., None]+s.N[:, None]*(H[:, None]*o['out'][:, None]*(1-np.exp(-4*up)))[..., None]; c[..., 2] += H[:, None]*(up-.03)
        l = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(c, axis=1), axis=-1), 1)], 1); end = np.minimum(l[:, -1], (2.2*H+.16)*o['life']); g = end[:, None]*s.v; out = np.stack([[np.interp(g[k], l[k], c[k, :, j]) for j in range(3)] for k in range(n)]).transpose(0, 2, 1)
        for _ in range(3): out[:, 1:-1] = out[:, 1:-1]*.5+.25*(out[:, :-2]+out[:, 2:])
        return out, end
    def sheets(s, eye):
        """eye 看过去的火。返回 顶点、每点的 (左右 u, 上下 v, 第几格, 多亮)、四边面。"""
        o, v = s.o, s.v; n = len(o['H']); w = np.array([s.power[g] for g in GROUP])[o['g']]; H = o['H']*np.sqrt(np.clip(w, 1e-4, 4)); c, l = s.spine(H); k = H/np.maximum(l, H)      # k：1 是站着不动，越小甩得越长；火甩起来往两边铺开，挨着的连成一片
        ph = o['ph'][:, None]*7.7; c[..., :2] += np.stack([wob(ph+s.t*2.3-v*2.6), wob(ph*1.7+s.t*2.0-v*2.3)], -1)*((H*k*.045)[:, None]*v**1.4)[..., None]
        e = np.asarray(eye, float); e = e-c if e.ndim == 1 else np.broadcast_to(e[0], c.shape); T = np.gradient(c, axis=1); a = np.cross(T, e); a /= np.linalg.norm(a, axis=-1, keepdims=True)+1e-9
        for j in range(1, SEG+1): a[:, j] = np.where((a[:, j]*a[:, j-1]).sum(-1, keepdims=True) < 0, -a[:, j], a[:, j])      # 带子扭过去的地方不许翻面
        for _ in range(2): a[:, 1:-1] = a[:, 1:-1]*.5+.25*(a[:, :-2]+a[:, 2:])
        W = (.5*H*k**.3*(1+np.where(o['g'] == 3, 3.4, 2.2)*(1-k)))[:, None, None]; u = np.linspace(0, 1, COL+1); V = c[:, :, None]+(a*W)[:, :, None]*(u[:, None]-.5)*o['flip'][:, None, None, None]; fr = (s.t*s.rate+o['ph']) % flame.FRAMES
        i = np.arange((SEG+1)*(COL+1)).reshape(SEG+1, COL+1); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); F = (q[None]+np.arange(n)[:, None, None]*i.size).reshape(-1, 4); g = o['gain']*np.clip(w, 0, 1.6)**.7*k**.15
        return V.reshape(-1, 3), np.stack(np.broadcast_arrays(u, v[:, None], (fr+o['set']*flame.FRAMES)[:, None, None], g[:, None, None]), -1).reshape(-1, 4), F[np.repeat(w > .02, len(q))]
    def sparks(s):
        """火星：从火根上蹦出来，飘着往上，越来越暗。返回 位置、速度、亮度、半径。"""
        O = []
        for q in s.sp:
            x = s.t/q['T']+q['ph']; a = (x % 1)*q['T']; b = 6.28*q['ph']+np.floor(x)*2.4; w = s.power[GROUP[s.o['g'][q['k']]]]; f = lambda a: s.past(q['k'], min(a0, s.t))+s.N[q['k']]*.03+np.array([.09*wob(b+q['a'][0]+a*1.7)*a, .09*wob(b*1.3+q['a'][1]+a*1.5)*a, q['up']*a+.05*a*a])+s.wind*a; a0 = a; O.append((f(a), (f(a+.01)-f(a-.01))/.02, min(1, a/.08)*(1-a/q['T'])**.8*(.7+.3*np.sin(a*31+b))*min(w, 1), q['r']))
        return tuple(np.array(z) for z in zip(*O))
class Sheets:
    """把火摆进当前的 Blender 场景：一张会变的网格，不挡光、只加亮。"""
    def __init__(s, fire, tex, power=1.5):
        import bpy
        s.f = fire; s.me = bpy.data.meshes.new('火'); s.ob = bpy.data.objects.new('火', s.me); bpy.context.scene.collection.objects.link(s.ob); m = s.mat = bpy.data.materials.new('火'); m.use_nodes = True; T = m.node_tree; N = T.nodes; N.clear(); L = T.links.new; im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(tex, check_existing=True); im.image.colorspace_settings.name = 'Non-Color'; g = N.new('ShaderNodeAttribute'); g.attribute_name = '亮'; k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(im.outputs[0], k.inputs[0]); L(g.outputs['Fac'], k.inputs[1])
        r = N.new('ShaderNodeValToRGB'); L(k.outputs[0], r.inputs[0]); top = flame.RAMP[:, 1:].max(); E = r.color_ramp.elements; [E.new(.5) for _ in range(len(flame.RAMP)-2)]
        for e, q in zip(E, flame.RAMP): e.position = q[0]
        for e, q in zip(E, flame.RAMP): e.color = (*q[1:]/top, 1)
        e, t, a, o = (N.new('ShaderNode'+q) for q in ('Emission', 'BsdfTransparent', 'AddShader', 'OutputMaterial')); L(r.outputs[0], e.inputs[0]); e.inputs[1].default_value = top*power; L(e.outputs[0], a.inputs[0]); L(t.outputs[0], a.inputs[1]); L(a.outputs[0], o.inputs[0]); s.me.materials.append(m); s.ob.visible_shadow = False; c = bpy.context.scene.cycles; c.transparent_max_bounces = max(c.transparent_max_bounces, 96)      # 火一层叠一层，光线要穿得过去
    def update(s, eye):
        V, U, F = s.f.sheets(eye); P, S, A, R = s.f.sparks(); e = np.asarray(eye, float); e = e-P if e.ndim == 1 else np.broadcast_to(e[0], P.shape); f = np.floor(U[:, 2]); u = (f % flame.COLS+U[:, 0])/flame.COLS; v = 1-(f//flame.COLS+1-U[:, 1])/flame.ROWS; un = lambda x: x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9); a = un(S)*(R*(1.2+2.2*np.linalg.norm(S, axis=1)))[:, None]; b = un(np.cross(a, e))*R[:, None]*.8; n = len(V); V = np.concatenate([V, np.stack([P-a, P+b, P+a, P-b], 1).reshape(-1, 3)]); F = np.concatenate([F, n+np.arange(4*len(P)).reshape(-1, 4)]); g = np.concatenate([U[:, 3], np.repeat(A, 4)*4.]); hot = np.unravel_index(s.hot(), (flame.ROWS*flame.CH, flame.COLS*flame.CW)); u, v = np.concatenate([u, np.full(4*len(P), (hot[1]+.5)/(flame.COLS*flame.CW))]), np.concatenate([v, np.full(4*len(P), 1-(hot[0]+.5)/(flame.ROWS*flame.CH))])
        me = s.me; me.clear_geometry(); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.uv_layers.new(name='UV').data.foreach_set('uv', np.stack([u, v], 1)[F.ravel()].astype(np.float32).ravel()); me.attributes.new('亮', 'FLOAT', 'POINT').data.foreach_set('value', g.astype(np.float32))
    def hot(s):
        """火星不用另画贴图：全取动图里最亮的那一点。"""
        if not hasattr(s, '_h'): import cv2; s._h = int(cv2.imread(s.mat.node_tree.nodes['Image Texture'].image.filepath_from_user(), 0).argmax())
        return s._h
if __name__ == '__main__':
    o = spots(Rig()); json.dump({k: np.round(v, 5).tolist() for k, v in o.items()}, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':')); print({g: int((o['g'] == k).sum()) for k, g in enumerate(GROUP)}, len(o['g'])*SEG*COL*2, '个三角面', os.path.getsize(sys.argv[1]), '字节')
