"""彩窗大盾白骑士：成品 165 件，一件跟一处关节，摆姿势用。台上坐标：x 往右（他默认朝右），y 往里，z 往上；他的左手（盾）在里侧，右手（枪）靠镜头。
skin(姿势) → {件名: 顶点}，外加几个关节的位置；normals(姿势, 顶点) → 同一批点的法线。姿势是一个字典，见 REST。"""
import numpy as np, json, where
D = where.DATA + 'knight/'; M = dict(np.load(D + 'mesh.npz')); N = [str(x) for x in M['names']]; PART = [str(x) for x in M['part']]; MAT = [str(x) for x in M['mat']]
J = {k: np.array(v, float) for k, v in json.load(open(D + '部件和关节.json'))['关节_米'].items()}; unit = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)
def Rx(a): a = np.radians(a); c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): a = np.radians(a); c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): a = np.radians(a); c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
E3 = lambda y, p=0., r=0.: Rz(y) @ Ry(p) @ Rx(r)      # yaw 朝向（负 = 转向镜头），p 往前俯，r 往镜头这边歪
B0 = Rz(90.)
def rv(R):
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); return v * (a / (2 * np.sin(a)) if a > 1e-6 and a < 3.1 else .5)
def ex(v):
    a = np.linalg.norm(v); k = v / max(a, 1e-12); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
half = lambda A, B, w=.5: ex(rv(B @ A.T) * w) @ A
def swing(a, b):      # 把 a 转到 b 的最小转动
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b
    if c < -.9999: v = np.cross(a, [0, 1, 0.1]); return ex(unit(v) * np.pi)
    n = np.linalg.norm(v); return ex(v / n * np.arctan2(n, c)) if n > 1e-9 else np.eye(3)
def frame(d, n): d = unit(d); n = unit(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)
def ik(S, T, a, b, pole, warn=''):
    d = T - S; L = np.linalg.norm(d)
    if L > (a + b) * .999:
        if warn: print('  够不着', warn, round(L - a - b, 3))
        T = S + d / L * (a + b) * .999; d = T - S; L = np.linalg.norm(d)
    u = d / L; x = (a * a - b * b + L * L) / (2 * L); h = np.sqrt(max(a * a - x * x, 0)); p = np.asarray(pole, float); p = unit(p - u * (p @ u)); return S + u * x + p * h, T
ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1))
def wrist(R, c0, f, lim=(75, 40), keep=12):
    """手绕着握住的那根杆转，让护手的开口对着小臂；还差的再歪一点手腕。R 手里东西的转动（杆是它的 z），c0 站着时手到肘的方向，f 现在手到肘的方向，lim 绕杆、歪腕各最多几度，keep 差这么多度就不管。"""
    a = R[:, 2]; c = R @ c0; p, q = c - a * (a @ c), f - a * (a @ f); w = np.arctan2(a @ np.cross(p, q), p @ q) * min(1., np.linalg.norm(q) / .35); m = np.radians(lim[0]); R = ex(a * np.clip(w, -m, m)) @ R; v = rv(swing(R @ c0, f)); n = np.linalg.norm(v); return ex(v / max(n, 1e-9) * np.clip(n - np.radians(keep), 0, np.radians(lim[1]))) @ R
def shield_R(n, up=(0, 0, 1)): n = unit(n); u = np.asarray(up, float); u = unit(u - n * (u @ n)); return np.stack([np.cross(-n, u), -n, u], 1)
REST = dict(pel=(0, 0, 2.18), yaw=0, pit=0, rol=0, cy=None, cp=None, cr=0, hy=None, hp=0, RF=(-.05, -.36, .285, -8, 0), LF=(.05, .36, .285, 8, 0), RH=None, lance=(0, 0, 1), LH=None, sn=(1, 0, 0), su=(0, 0, 1), pr=(-.5, -.7, -.5), pl=(-.5, .6, -.6), kr=None, kl=None, drag=(0, 0, 0), free=False, ls=0.)
def skin(P, warn='', out=0.):
    """out：每个点先顺着自己的法线往外挪多少米，normals 用。"""
    p = {**REST, **P}; O = {}; pel = np.asarray(p['pel'], float); Rp = E3(p['yaw'], p['pit'], p['rol']); Ap = Rp @ B0; cy = p['yaw'] if p['cy'] is None else p['cy']; cp = p['pit'] if p['cp'] is None else p['cp']; Rc = E3(cy, cp, p['cr']); Ac = Rc @ B0; Rh = E3(cy if p['hy'] is None else p['hy'], p['hp']); Ah = Rh @ B0
    W = pel + Ap @ (J['腰'] - J['胯中心']); tp = lambda x: pel + (x - J['胯中心']) @ Ap.T; tc = lambda x: W + (x - J['腰']) @ Ac.T; nk = tc(J['颈根']); th = lambda x: nk + (x - J['颈根']) @ Ah.T; T = {'pel': tp, 'ch': tc, 'hd': th}; K = {'胯': pel, '腰': W, '颈': nk, '头': th(J['头']), '尖': th(J['盔尖'])}
    yw = Rz((cy + p['yaw']) / 2)
    for s in 'RL':
        S, E0, G0 = J['肩_' + s], J['肘_' + s], J['握把_' + s]; Sp = tc(S); g = p[s + 'H']; g = Sp + Rc @ np.array([.35, -.25 if s == 'R' else .25, -.75]) if g is None else np.asarray(g, float); a, b = np.linalg.norm(E0 - S), np.linalg.norm(G0 - E0); po = Rz(cy) @ np.array(p['p' + s.lower()], float); el, g = ik(Sp, g, a, b, po, warn + s + '手'); n0, n1 = np.cross(E0 - S, G0 - E0), np.cross(el - Sp, g - el); n1 = n1 if np.linalg.norm(n1) > 1e-3 else Rc @ [0, 1, 0]
        Ru = frame(el - Sp, n1) @ frame(E0 - S, n0).T; Rf = frame(g - el, n1) @ frame(G0 - E0, n0).T
        c0, fd = unit(E0 - G0), unit(el - g); Rw = swing(Rf @ [0, 0, 1], p['lance']) @ Rf if s == 'R' else shield_R(p['sn'], p['su']); Rg = wrist(Rw, c0, fd)
        if s == 'L' and p['free']: Rg = half(Rg, wrist(swing(Rf @ [0, 0, 1], Rc @ [.35, .1, .93]) @ Rf, c0, fd, (0, 90), 30), float(p['free']))      # 松开窗：0 握着，1 空手，中间是正在松
        K['腕' + s] = np.degrees(np.arccos(np.clip(unit(Rg @ (E0 - G0)) @ unit(el - g), -1, 1)))
        K['肩' + s], K['肘' + s], K['手' + s] = Sp, el, g; K['Rw' + s] = Rw; T['wp' + s] = lambda x, g=g, Rw=Rw, G0=G0: g + (x - G0) @ Rw.T; T['ua' + s] = lambda x, Sp=Sp, Ru=Ru, S=S: Sp + (x - S) @ Ru.T; T['fa' + s] = lambda x, el=el, Rf=Rf, E0=E0: el + (x - E0) @ Rf.T; T['hn' + s] = lambda x, g=g, Rg=Rg, G0=G0: g + (x - G0) @ Rg.T
        Hc = half(Ac, Ru, .55); T['sh' + s] = lambda x, Sp=Sp, Hc=Hc, S=S: Sp + (x - S) @ Hc.T; He = half(Ru, Rf); T['el' + s] = lambda x, el=el, He=He, E0=E0: el + (x - E0) @ He.T
        H0, K0, A0 = J['胯_' + s], J['膝_' + s], J['踝_' + s]; H1 = tp(H0); f = p[s + 'F']; A = np.array(f[:3], float); po = p['k' + s.lower()]; po = Rz(f[3] * .6 + p['yaw'] * .4) @ [1, 0, .1] if po is None else np.asarray(po, float); kn, A = ik(H1, A, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), po, warn + s + '脚'); n1 = np.cross(po, A - H1); n0 = np.array([1., 0, 0]); Rt = frame(kn - H1, n1) @ frame(K0 - H0, n0).T; Rs = frame(A - kn, n1) @ frame(A0 - K0, n0).T; Ro = E3(f[3], f[4]) @ B0; K['膝' + s], K['踝' + s] = kn, A
        T['th' + s] = lambda x, H1=H1, Rt=Rt, H0=H0: H1 + (x - H0) @ Rt.T; T['sn' + s] = lambda x, kn=kn, Rs=Rs, K0=K0: kn + (x - K0) @ Rs.T; T['ft' + s] = lambda x, A=A, Ro=Ro, A0=A0: A + (x - A0) @ Ro.T; Hk = half(Rt, Rs); T['kn' + s] = lambda x, kn=kn, Hk=Hk, K0=K0: kn + (x - K0) @ Hk.T
    mix = lambda a, b, w: a * (1 - w[:, None]) + b * w[:, None]
    def bend(x, s, A, B, C, t0, t1, r=.13): u = unit(unit(B - A) + unit(C - B)); return mix(T[t0 + s](x), T[t1 + s](x), ss(-r, r, (x - B) @ u))
    drag = np.asarray(p['drag'], float); bk = yw @ np.array([-1., 0, 0]); r = np.random.default_rng(4); ph = r.uniform(0, 6.28, 6)
    for i, n in enumerate(N):
        x = M[f'V{i}'] + out * M[f'N{i}'].astype(float); q = PART[i]; s = n[-1] if n[-1] in 'RL' else ''; b = n[:-2] if s else n
        if q in ('右腿', '左腿'):
            s = 'R' if q == '右腿' else 'L'; k = b.split('_')[0]
            if b.startswith('黑衬'): O[n] = bend(x, s, J['胯_' + s], J['膝_' + s], J['踝_' + s], 'th', 'sn')
            elif k in ('大腿箍', '腿甲'): O[n] = T['th' + s](x)
            elif k.startswith(('护膝', '膝翼')): O[n] = T['kn' + s](x)
            elif k in ('小腿包甲', '胫甲'): O[n] = T['sn' + s](x)
            else: O[n] = T['ft' + s](x)
        elif q in ('右臂', '左臂'):
            s = 'R' if q == '右臂' else 'L'
            if n.startswith('黑衬_臂'): O[n] = bend(x, s, J['肩_' + s], J['肘_' + s], J['握把_' + s], 'ua', 'fa')
            elif n.startswith('肩甲'): O[n] = T['sh' + s](x)
            elif n.startswith('肘尖'): O[n] = T['el' + s](x)
            elif n.startswith('小臂'): O[n] = T['fa' + s](x)
            else: O[n] = T['hn' + s](x)
        elif q == '头': O[n] = mix(tc(x), th(x), ss(3.30, 3.52, x[:, 2])) if n.startswith('里头') else th(x)
        elif q == '身子': O[n] = mix(tp(x), tc(x), ss(2.32, 2.66, x[:, 2])) if n.startswith('黑衬') else tp(x) if n.startswith(('胯甲', '腰')) else tc(x)
        elif n == '骑枪': O[n] = T['wpR'](x) + unit(p['lance']) * p['ls']
        elif q == '盾': O[n] = T['wpL'](x)
        elif n.startswith('胸花'): O[n] = tc(x)
        elif n.startswith('褶布'): O[n] = mix(tc(x), T['sh' + s](x), .75 * ss(.26, .62, np.abs(x[:, 0])))
        elif n == '头巾': O[n] = mix(tc(x), th(x), ss(3.18, 3.62, x[:, 2]))
        elif n.startswith('胯布'): O[n] = mix(tp(x), T['th' + s](x), .85 * ss(2.30, 1.70, x[:, 2])); O[n][:, 2] = np.maximum(O[n][:, 2], .02)
        elif n == '前襟':
            d = np.clip((2.34 - x[:, 2]) / 1.6, 0, 1); hg = pel + (x - J['胯中心']) @ (Rz(p['yaw']) @ B0).T; f = Rz(p['yaw']) @ np.array([1., 0, 0]); fw = max((K['膝' + c] - pel) @ f for c in 'RL'); hg = hg + f * (np.clip(fw * .62, 0, .8) * d)[:, None] + drag * (d ** 1.5)[:, None] * .5; O[n] = mix(tp(x), hg, ss(0, .35, d)); O[n][:, 2] = np.maximum(O[n][:, 2], .03)
        elif n == '披风':
            d = np.clip((3.2 - x[:, 2]) / 3.2, 0, 1); hg = nk + (x - J['颈根']) @ (yw @ B0).T; sp = 1 - .30 * d; c0 = nk + bk * .25; lat = yw @ np.array([0, 1., 0]); o = (hg - c0) @ lat; hg = hg + np.outer(o * (sp - 1), lat); hg = hg + drag * (d ** 1.6)[:, None] + np.outer(.10 * d * np.sin(3.1 * x[:, 0] + ph[0] + 4 * d) + .06 * d * np.sin(7 * x[:, 0] + ph[1]), bk); lo = np.minimum(hg[:, 2] - .03 - .05 * (1 + np.sin(5 * x[:, 0] + ph[2])), 0); hg = hg - np.outer(lo * .8, bk) * 1.; hg[:, 2] = np.maximum(hg[:, 2], .03 + .05 * (1 + np.sin(5 * x[:, 0] + ph[2] + 6 * d)) * d); O[n] = mix(tc(x), hg, ss(.04, .34, d))
        else: O[n] = tc(x)
    K['T'] = T; return O, K
def normals(P, O, e=.002):
    """法线也过一遍同样的变形：点往外挪一点再摆一次，看它跑到哪边去了。"""
    return {n: v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None] for n, v in ((n, q - O[n]) for n, q in skin(P, out=e)[0].items())}
