"""绑骨。甲片一块跟一根骨头，不拉不扯；布（披风、前襟、胯布、肩上的褶布、头巾）各有一格一格的布骨；盾和枪各一根骨头，能脱手。
  python rig.py 输出目录      出 骨架.npz（给算动作的脚本）、白骑士_骨架.blend、白骑士_骨架.glb

坐标：npz 里是动作用的 x 朝前、y 朝他左手、z 朝上，米，脚踩 z=0（和主角、别的 BOSS 一样）；.blend .glb 里人朝 -y。
骨头朝向一律记“比静止时转了多少”，静止时都是单位阵。静止姿势就是参考图上那个站姿。
跟着走的小骨头（骨头自己不用摆，照这个比例算，见 pose.py 的 follow）：护手圈跟手一半，肘甲、护膝跟下一节一半，肩甲跟大臂四成半，胯甲跟大腿五成半。"""
import sys, os, time, numpy as np
import export, arms, cloth
from kit import p3, unit, sm
M = export.M
J = lambda x, y, d: p3(np.array([x, y, d], float))*M      # 参考图坐标 → 模型坐标（米）
ACT = lambda V: np.stack([-V[..., 1], V[..., 0], V[..., 2]], -1)      # 模型坐标 → 动作坐标
FN = ('idx', 'mid', 'rng', 'pky')
B = []
def bone(n, p, h, t): B.append((n, p, np.array(h, float), np.array(t, float))); return n
HIP, WAI, CHE, NEC, HEA, TOP = (J(405, y, d) for y, d in ((566, 0), (535, 0), (497, 0), (262, 4), (226, 8), (8, 0)))
SIDE = (('R', -1), ('L', 1)); W = {s: np.array([g[0]+k*10, 501., 22.]) for (s, k), g in zip(SIDE, (arms.G_R, arms.G_L))}; GRIP = {'R': arms.G_R, 'L': arms.G_L}; ELB = {'R': arms.E_R, 'L': arms.E_L}; SHO = {'R': arms.S_R, 'L': arms.S_L}
FOOT = dict(R=((243.5, 1134, 100.3), (320.8, 1118.5, -36.8)), L=((534.1, 1134, 114.8), (492.7, 1118.5, -38.8)))
def fingers(G, s):
    """四指和拇指的关节（和 arms.hand 里摆指节用的是同一条线）。"""
    q = lambda x, y, d: J(G[0]+s*x, G[1]+y, G[2]+d); path = [(-25, -24), (-23.5, 4), (-9.5, 19.5), (11.5, 18), (19, 3), (14, -9)]; o = {}
    for k, (y, sc) in enumerate(((-23.5, 1.), (-7.8, 1.04), (7.9, 1.), (22.6, .9))): K = [q(x*(.96+.04*sc)-(1.5 if k == 3 else 0), y, d*sc) for x, d in path]; o[FN[k]] = [K[0], K[1], K[3], K[5]]
    o['thb'] = [q(*p) for p in ((1, 13, -22), (21, 6, -18), (28.5, -10, -5), (22.5, -25.5, 8))]; return o
bone('root', '', (0, 0, 0), (0, 0, .3)); bone('hips', 'root', HIP, WAI); bone('spine', 'hips', WAI, CHE); bone('chest', 'spine', CHE, NEC); bone('neck', 'chest', NEC, HEA); bone('head', 'neck', HEA, TOP); HF, FT = {}, {}
for s, k in SIDE:
    S_, E_, W_, G_ = J(*SHO[s]), J(*ELB[s]), J(*W[s]), J(*GRIP[s]); f = fingers(GRIP[s], -k)
    bone('shoulder_'+s, 'chest', J(405+k*30, 290, 0), S_); bone('uarm_'+s, 'shoulder_'+s, S_, E_); bone('farm_'+s, 'uarm_'+s, E_, W_); bone('hand_'+s, 'farm_'+s, W_, f['mid'][0]); bone('cuff_'+s, 'farm_'+s, W_, W_+(W_-E_)*.3); bone('elbow_'+s, 'uarm_'+s, E_, E_+(E_-S_)*.25); bone('pauld_'+s, 'shoulder_'+s, S_, S_+(E_-S_)*.3)
    for n, q in f.items(): [bone(f'{n}{j+1}_{s}', 'hand_'+s if j == 0 else f'{n}{j}_{s}', q[j], q[j+1]) for j in range(3)]
    Y = unit(f['mid'][0]-W_); Z = unit(f['idx'][1]-f['pky'][1]); Z = unit(Z-Y*(Z@Y)); HF[s] = np.stack([np.cross(Y, Z), Y, Z], 1)
    H_, K_, A_ = J(405+k*47, 566, 0), J(405+k*81.5, 826, 7), J(405+k*93, 1062, -4); t, h = (np.array(q, float) for q in FOOT[s]); d = unit((t-h)*[1, 0, 1]); b = t-d*55+[0, -6, 0]; FT[s] = [J(*q) for q in (b, t, h)]
    bone('thigh_'+s, 'hips', H_, K_); bone('shin_'+s, 'thigh_'+s, K_, A_); bone('knee_'+s, 'thigh_'+s, K_, K_+(A_-K_)*.3); bone('foot_'+s, 'shin_'+s, A_, J(*b)); bone('toe_'+s, 'foot_'+s, J(*b), J(*t)); bone('tasset_'+s, 'hips', J(405+k*80, 498, 0), J(405+k*88, 640, 0))
bone('lance', 'hand_R', J(*GRIP['R']), J(GRIP['R'][0], 12, GRIP['R'][2])); bone('shield', 'hand_L', J(*GRIP['L']), J(GRIP['L'][0], 48, GRIP['L'][2])); NB = len(B)
# ---------------------------------------------------------------- 布骨：行从上到下，列从一边到另一边。行距、列距按布上的坐标给
CLOTH = {'披风': ('cape', 'chest', [0, .07, .17, .29, .42, .56, .70, .85, 1.], [0, .1, .22, .36, .5, .64, .78, .9, 1.]), '前襟': ('tabard', 'hips', [0, .10, .22, .34, .47, .60, .73, .87, 1.], [0, .5, 1.]), '头巾': ('cowl', 'head', [0, .45, 1.], [0, .25, .5, .75, 1.]),
         '胯布_R': ('skirt_R', 'tasset_R', [0, .16, .33, .5, .67, .83, 1.], [0, .33, .67, 1.]), '胯布_L': ('skirt_L', 'tasset_L', [0, .16, .33, .5, .67, .83, 1.], [0, .33, .67, 1.]), '褶布_R': ('mantle_R', 'chest', [0, 1/3, 1/2, 2/3, 5/6, 1.], [0, .25, .5, .75, 1.]), '褶布_L': ('mantle_L', 'chest', [0, 1/3, 1/2, 2/3, 5/6, 1.], [0, .25, .5, .75, 1.])}
GRID = {}
def surface(V, u, v, uq, vq, deg=3):
    """散点 (u,v)→位置 拟合成一张光滑的面，取格点。边上缺的地方也给得出数。"""
    A = lambda a, b: np.stack([a**i*b**j for i in range(deg+1) for j in range(deg+1-i)], -1); X = A(u*2-1, v*2-1); c = np.linalg.solve(X.T@X+np.eye(X.shape[1])*4e-3*len(u)/100, X.T@V); return A(uq*2-1, vq*2-1)@c
def grids(P):
    for n, (k, par, R_, C_) in CLOTH.items():
        p = P[n]; uv = p['uv']; lo, hi = (np.zeros(2), np.array([900., 900.])) if n == '披风' else (uv.min(0), uv.max(0)); q = (uv-lo)/(hi-lo); cc, rr = np.meshgrid(C_, R_)
        if n == '披风':
            from scipy.ndimage import gaussian_filter1d, map_coordinates
            G = gaussian_filter1d(cloth.cape(True)[1], 13, axis=1); X = np.stack([map_coordinates(G[..., i], [rr*(G.shape[0]-1), cc*(G.shape[1]-1)], order=1) for i in range(3)], -1)
        elif n[:2] == '褶布':      # 照控制点取：六行（贴脖子 → 下摆）五列（胸花 → 肩外侧 → 背后）；每个点归哪一格，找没压褶子的面上最近的地方
            from scipy.spatial import cKDTree
            T = np.array(cloth.MANT, float); T[..., 0] = T[..., 0] if n[-1] == 'R' else 2*cloth.M0-T[..., 0]; X = p3(T[np.round(np.array(R_)*6).astype(int)]); nu, nv = [7, 7, 7, 8, 8, 9], [14, 20, 18, 14]; G = cloth.dense(T, nu, nv, k=.6, cv=(1,)); a = np.interp(np.arange(G.shape[0]), np.r_[0, np.cumsum(nu)], np.arange(7))/6; b = np.interp(np.arange(G.shape[1]), np.r_[0, np.cumsum(nv)], np.arange(5))/4; j = cKDTree(G.reshape(-1, 3)).query(p['V'])[1]; q = np.stack([b[j % G.shape[1]], a[j//G.shape[1]]], 1)
        else: X = surface(p['V'], q[:, 0], q[:, 1], cc, rr)
        X = X*M; X[..., 2] = np.maximum(X[..., 2], .004); ids = np.zeros(cc.shape, int); W_ = weave(q, R_, C_); GRID[k] = (ids, n, W_)
        for r in range(len(R_)):
            for c in range(len(C_)): ids[r, c] = len(B); e = X[r+1, c] if r+1 < len(R_) else X[r, c]*2-X[r-1, c]; bone(f'{k}_{r}_{c}', par if r == 0 else f'{k}_{r-1}_{c}', X[r, c], e)
def weave(q, R_, C_):
    """布上每个点归哪四个格点、各占多少。"""
    def one(x, g): g = np.array(g); i = np.clip(np.searchsorted(g, x, 'right')-1, 0, len(g)-2); return i, np.clip((x-g[i])/(g[i+1]-g[i]), 0, 1)
    c, a = one(q[:, 0], C_); r, b = one(q[:, 1], R_); n = len(C_); return np.stack([r*n+c, r*n+c+1, (r+1)*n+c, (r+1)*n+c+1], 1), np.stack([(1-a)*(1-b), a*(1-b), (1-a)*b, a*b], 1)
# ---------------------------------------------------------------- 谁跟哪根骨头
def who(n):
    a = n.split('_'); s = a[-1] if a[-1] in 'LR' and len(a) > 1 else n[-1]; b = a[0]
    if b in ('盾框', '花窗格', '盾背', '窗芯', '花心', '玻璃'): return 'shield'
    if b == '骑枪': return 'lance'
    if b == '头盔': return 'head'
    if b in ('护颈圈', '胸甲', '背甲', '胸花') or b[:4] == '领口弯边': return 'chest'
    if b == '腰带上': return 'spine'
    if b in ('腰带下', '腰牌'): return 'hips'
    if b[:2] == '胯甲': return 'tasset_'+s
    if b == '拇指': return f'thb{a[1]}_{s}'
    if b[0] == '指': return f'{FN[int(b[1])-1]}{a[1]}_{s}'
    for bs, k in ((('肩甲',), 'pauld'), (('小臂护圈', '小臂护圈2', '小臂刃'), 'farm'), (('肘尖',), 'elbow'), (('护手', '护手刺叶'), 'cuff'), (('手背', '手掌'), 'hand'), (('大腿箍', '腿甲'), 'thigh'), (('护膝', '护膝边', '护膝垫', '膝翼a', '膝翼b'), 'knee'), (('胫甲', '小腿包甲'), 'shin'), (('脚背甲1', '脚背甲2', '脚背甲3', '鞋跟', '踝刺a', '踝刺b'), 'foot'), (('鞋头',), 'toe')):
        if b in bs: return f'{k}_{s}'
    if n.startswith('黑衬_护手里'): return 'cuff_'+s
def chain(p, pts, width):
    """一串关节，中间每个关节按角平分面慢慢过渡，返回每一段的权重。"""
    pts = [np.asarray(q, float) for q in pts]; n = len(pts)-1; o = np.zeros((len(p), n)); acc = np.ones(len(p))
    for k in range(n):
        if k < n-1: nn = unit(unit(pts[k+1]-pts[k])+unit(pts[k+2]-pts[k+1])); t = sm((p-pts[k+1])@nn, -width[k], width[k])
        else: t = 0
        o[:, k] = acc*(1-t); acc = acc*t
    return o
def soft(n, p):
    """里头那层黑衬、鞋底：弯的地方要拉伸，几根骨头分着带。返回 {骨头: 权重}。"""
    s = n[-1]
    if n == '黑衬_躯干': return dict(zip(('hips', 'spine', 'chest', 'neck'), chain(p, [HIP-[0, 0, .3], WAI, CHE, NEC, HEA], (.05, .05, .05)).T))
    if n == '里头_脖子和头': return dict(zip(('chest', 'neck', 'head'), chain(p, [CHE, NEC, HEA, TOP], (.04, .04)).T))
    if n[:4] == '黑衬_臂': S_, E_, W_, G_ = J(*SHO[s]), J(*ELB[s]), J(*W[s]), J(*GRIP[s]); return dict(zip((f'shoulder_{s}', f'uarm_{s}', f'farm_{s}', f'cuff_{s}'), chain(p, [S_-(E_-S_)*.5, S_, E_, W_, G_], (.07, .10, .05)).T))
    H_, K_, A_ = (next(b[2] for b in B if b[0] == f'{k}_{s}') for k in ('thigh', 'shin', 'foot')); b, t, h = FT[s]
    if n[:4] == '黑衬_腿': return dict(zip(('hips', f'thigh_{s}', f'shin_{s}', f'foot_{s}'), chain(p, [H_+[0, 0, .4], H_, K_, A_, A_-[0, 0, .3]], (.13, .10, .05)).T))
    if n[:2] == '鞋底': w = sm((p-b)@unit((t-b)*[1, 1, 0]), -.03, .03); return {f'foot_{s}': 1-w, f'toe_{s}': w}
    raise KeyError(n)
def build():
    """返回合好的一具：每件自己的点、面、贴图坐标、四根骨头和权重。"""
    P = export.pieces(); S = export.sheet(); grids(S); bi = {b[0]: i for i, b in enumerate(B)}; out = {}
    for n, g in P.items():
        V, N, U, F, mt = (g[k] for k in ('V', 'N', 'U', 'F', 'mat')) if isinstance(g, dict) else g[:5]; m = len(V); wi, ww = np.zeros((m, 4), np.int32), np.zeros((m, 4), np.float32); k = next((k for k in GRID if GRID[k][1] == n), None)
        if k: ids, _, (j, w) = GRID[k]; assert len(j) == m, n; wi[:], ww[:] = ids.ravel()[j], w
        elif who(n): wi[:, 0], ww[:, 0] = bi[who(n)], 1
        else: d = soft(n, V*M); A = np.stack(list(d.values()), 1); I = np.array([bi[b] for b in d]); q = np.argsort(-A, 1)[:, :4]; ww[:, :q.shape[1]] = np.take_along_axis(A, q, 1); wi[:, :q.shape[1]] = I[q]
        ww /= ww.sum(1, keepdims=True); out[n] = dict(V=V*M, N=N, U=U, F=F, mat=mt, wi=wi, ww=ww)
    return out
def save(out, D):
    o = np.r_[0, np.cumsum([len(d['V']) for d in D.values()])]; cat = lambda k: np.concatenate([d[k] for d in D.values()]); bi = {b[0]: i for i, b in enumerate(B)}; F = np.concatenate([d['F']+a for d, a in zip(D.values(), o)]); nm = np.array(list(D))
    np.savez(out, P=ACT(cat('V')).astype(np.float32), N=ACT(cat('N')).astype(np.float32), UV=cat('U').astype(np.float32), F=F.astype(np.int32), wi=cat('wi'), ww=cat('ww'), part=np.repeat(nm, np.diff(o)), names=nm, off=o, mat=np.array([d['mat'] for d in D.values()]), H=ACT(np.array([b[2] for b in B])), TT=ACT(np.array([b[3] for b in B])), bn=np.array([b[0] for b in B]), par=np.array([bi[b[1]] if b[1] else -1 for b in B]), nbody=NB, hfL=ACT(HF['L'].T).T, hfR=ACT(HF['R'].T).T, grip_R=ACT(J(*GRIP['R'])), grip_L=ACT(J(*GRIP['L'])),
             **{f'{k}_{s}': ACT(v) for s in 'LR' for k, v in zip(('ball', 'tip', 'heel'), FT[s])}, **{'grid_'+k: g[0] for k, g in GRID.items()})
def blend(out, D, name='白骑士_骨架'):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.view_settings.view_transform = 'Standard'; ms = export.materials(); col = bpy.data.collections.new('白骑士'); sc.collection.children.link(col); ad = bpy.data.armatures.new('骨架'); ar = bpy.data.objects.new('骨架', ad); col.objects.link(ar); bpy.context.view_layer.objects.active = ar; ar.show_in_front = True; ad.display_type = 'STICK'; bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, t in B:
        e = ad.edit_bones.new(n); e.head = Vector(h); e.tail = Vector(t if np.linalg.norm(t-h) > .01 else h+[0, 0, .05])
        if p: e.parent = ad.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); cs = {k: ad.collections.new(k) for k in ('身子', '手指', '跟着走的', '盾和枪', '布')}
    for b in ad.bones: n = b.name; cs['布' if n.split('_')[0] in ('cape', 'tabard', 'cowl', 'skirt', 'mantle') else '手指' if n[:3] in (*FN, 'thb') else '盾和枪' if n in ('lance', 'shield') else '跟着走的' if n.split('_')[0] in ('cuff', 'elbow', 'pauld', 'knee', 'tasset') else '身子'].assign(b)
    names = [b[0] for b in B]
    for n in sorted(D, key=lambda n: (export.group(n), n)):
        d = D[n]; ob = export.put(n, d['V']/M, d['N'], d['U'], d['F'], ms[d['mat']], col, np.zeros(3), ar); me = ob.data; nv = len(me.vertices)
        assert nv == len(d['V']), n
        for k in np.unique(d['wi'][d['ww'] > 1e-4]):
            w = np.where(d['wi'] == k, d['ww'], 0).sum(1); g = ob.vertex_groups.new(name=names[k])
            for v in np.unique(np.round(w[w > 1e-4], 3)): g.add(np.flatnonzero(np.round(w, 3) == v).tolist(), float(v), 'REPLACE')
        md = ob.modifiers.new('骨架', 'ARMATURE'); md.object = ar
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB', use_selection=True, export_image_format='AUTO', export_yup=True, export_skins=True, export_def_bones=False, export_animations=False, export_all_influences=False); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend', compress=True)
if __name__ == '__main__':
    t = time.time(); out = sys.argv[1]; os.makedirs(out, exist_ok=True); D = build(); save(out+'/骨架.npz', D); print('骨头', len(B), '身子', NB, {k: g[0].shape for k, g in GRID.items()}, f'{time.time()-t:.1f}s', flush=True)
    if 'npz' not in sys.argv: blend(out, D); print({f: round(os.path.getsize(f'{out}/{f}')/1e6, 1) for f in sorted(os.listdir(out)) if '骨架' in f}, f'{time.time()-t:.1f}s')
