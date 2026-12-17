"""缄伞（d004 方案 C · 杂兵 · 远程牵制 / 逼近身）：一把合死不肯撑开的旧油纸伞，45° 前倾，伞尖朝前上当“炮口”，
弯钩伞柄从伞沿后面翘出来，破伞沿下滴出两根细撑脚。伞一直合着，只在出招时裂开一道伞缝（露出一点内腔淡核光）、
惊撑时撑开三分之一。

  SAMPLES=12 ../../bin/blender-py jiansan.py 帧目录 [动作 ...] [--still 图.png]

概念图取 c006 #07（合死的伞、弯钩柄、两根细撑脚、伞沿破碎滴墨）。和图的出入：图里伞柄在上、伞沿在下；
设计稿写“伞尖抬至 55° / 压低至 35°”，伞尖是瞄准的炮口，所以这里伞尖朝前上、伞柄在后，伞沿（布最鼓、最破的那头）
在后下方，撑脚从伞沿下面滴出来。

骨架（全在侧视平面里转）：root（地面）→ body（伞干，从伞沿中心到伞尖）→ tipb（铁尖）；ribU / ribD（上下两半伞面，
铰在伞尖下面的上巢，往外转 = 撑开）；handle（伞柄 + 弯钩）→ tas1 / tas2（钩上的破伞穗，弹簧）；
legF1/legF2、legB1/legB2（两根细撑脚，挂在 root 上，用 2D 两节 IK 让脚贴地）。
动作在“参数空间”里写（俯仰、撑开、根位移、两脚落点和抬脚、颤），每 1/60 秒解一次 IK 生成关键姿势。
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foekit as K  # noqa: E402

D45 = (-math.sqrt(0.5), math.sqrt(0.5))       # 伞轴静止方向（朝前上 45°）
P = (0.12, 0.62)                              # 伞沿中心（伞干下端、身子的转轴）
L_AX = 1.0                                    # 伞沿中心到上巢
L_TIP = 0.13                                  # 铁尖
HIP_F = (-0.20, 0.50)                         # 撑脚根（伞腹下）
HIP_B = (0.03, 0.46)
FOOT_F = -0.36                                # 站着时两脚的 x
FOOT_B = 0.25
LEG1, LEG2 = 0.29, 0.25                       # 大小腿长


def ax(u, off=0.0):
    """伞轴上 u（0 = 伞沿中心，1 = 上巢）往“上后”法向偏 off 的点（x, z）。"""
    nx, nz = math.sqrt(0.5), math.sqrt(0.5)    # 上后法向
    return (P[0] + D45[0] * u * L_AX + nx * off, P[1] + D45[1] * u * L_AX + nz * off)


def r_of(u):
    """合拢伞面的半径：伞沿略收、靠后一成多最鼓，往伞尖收成尖锥。"""
    if u < 0.12:
        return 0.17 + 0.035 * (u / 0.12)
    return 0.205 * (1 - (u - 0.12) / 0.88) ** 1.25 + 0.022


def build_model():
    rng = random.Random(7)
    M = K.Mesh()
    Q = ax(0.92)                               # 上巢（伞骨铰点）
    hemU = ax(0.0, 0.245)
    hemD = ax(0.0, -0.245)
    hook0 = (P[0] - D45[0] * 0.26, P[1] - D45[1] * 0.26)
    BONES = {
        "root": ((0, 0, 0), (0, 0, 0.25), None),
        "body": ((P[0], 0, P[1]), (ax(1.0)[0], 0, ax(1.0)[1]), "root"),
        "tipb": ((ax(1.0)[0], 0, ax(1.0)[1]), (ax(1.0 + L_TIP)[0], 0, ax(1.0 + L_TIP)[1]), "body"),
        "ribU": ((Q[0], 0, Q[1]), (hemU[0], 0, hemU[1]), "body"),
        "ribD": ((Q[0], 0, Q[1]), (hemD[0], 0, hemD[1]), "body"),
        "handle": ((P[0], 0, P[1]), (hook0[0], 0, hook0[1]), "body"),
        "tas1": ((0.47, 0, 0.53), (0.49, 0, 0.40), "handle"),
        "tas2": ((0.49, 0, 0.40), (0.50, 0, 0.27), "tas1"),
        "legF1": ((HIP_F[0], 0, HIP_F[1]), (HIP_F[0] - 0.06, 0, HIP_F[1] - LEG1), "root"),
        "legF2": ((HIP_F[0] - 0.06, 0, HIP_F[1] - LEG1), (FOOT_F, 0, 0.0), "legF1"),
        "legB1": ((HIP_B[0], 0, HIP_B[1]), (HIP_B[0] + 0.12, 0, HIP_B[1] - LEG1), "root"),
        "legB2": ((HIP_B[0] + 0.12, 0, HIP_B[1] - LEG1), (FOOT_B, 0, 0.0), "legB1"),
    }

    # ---- 伞面：上下两半各一张（上半管 ribU，下半管 ribD），在朝镜头那一侧交叠一点；撑开时交叠处裂成一道缝
    def shell(th0, th1, bone, scale, nth=24, nu=26, mat="ink"):
        base = len(M.v)
        for i in range(nu + 1):
            u = i / nu
            uu = -0.14 + u * (0.95 + 0.14)                  # 伞沿外面再垂一截破布
            for j in range(nth + 1):
                th = math.radians(th0 + (th1 - th0) * j / nth)
                # 破布边：每个方向垂出去的长度不一样（撕开的、泡烂的）
                flap = 0.015 + 0.13 * max(0.0, K.noise.noise(K.Vector((th * 2.3, 1.7, 3.3))) + 0.35) * (0.6 + 0.4 * max(0.0, -math.cos(th)))
                ue = max(uu, -flap)
                cx, cz = ax(ue)
                # 褶：8 根骨处鼓、两骨之间的湿纸往里塌；伞沿那头塌得更深
                rib = abs(math.cos(th * 4.0)) ** 0.6
                sag = 0.82 + 0.18 * rib
                sag = 1.0 - (1.0 - sag) * (0.5 + 0.8 * (1 - u))
                rr = r_of(max(ue, 0.0)) * scale * sag
                rr *= 1.0 + 0.06 * K.noise.noise(K.Vector((ue * 6.0, th * 1.3, scale * 9))) * (1.2 - u)
                if ue < 0.0:
                    rr *= 1.0 + 0.9 * (-ue)                   # 破布往外张
                nx, nz = math.sqrt(0.5), math.sqrt(0.5)
                x = cx + nx * rr * math.cos(th)
                z = cz + nz * rr * math.cos(th)
                if ue < 0.0:
                    z -= (-ue) * 0.9 * (0.6 + 0.4 * (1 - math.cos(th)))   # 湿布往下坠
                y = -rr * math.sin(th) * 0.92
                M.v.append(K.Vector((x, y, z)))
                wr = min(1.0, max(0.0, (0.88 - u) / 0.6))       # 伞沿那头跟伞骨走，伞尖那头跟伞干
                w = {bone: wr} if wr > 0.999 else ({"body": 1.0} if wr < 0.001 else {bone: wr, "body": 1 - wr})
                M.w.append(w)
        mi = M._mi(mat)
        for i in range(nu):
            for j in range(nth):
                a = base + i * (nth + 1) + j
                b = a + 1
                M.f.append((a, b, b + nth + 1, a + nth + 1))
                M.fm.append(mi)

    shell(-104, 104, "ribU", 1.03)       # 上半（含朝镜头那一侧的上半截）
    shell(76, 284, "ribD", 1.0)          # 下半

    # 伞沿露出的伞骨头（竹骨，细、带一点节）
    for k in range(7):
        th = math.radians(-150 + k * 50)
        bone = "ribU" if math.cos(th) > 0 else "ribD"
        pts = []
        for u in (0.10, 0.02, -0.07, -0.15):
            cx, cz = ax(u)
            rr = r_of(max(u, 0.0)) * (1.04 + (-u * 2.2 if u < 0 else 0.0))
            nx, nz = math.sqrt(0.5), math.sqrt(0.5)
            pts.append((cx + nx * rr * math.cos(th), -rr * math.sin(th) * 0.92, cz + nz * rr * math.cos(th) - (0.03 if u < -0.1 else 0.0), 0.009, 0.009))
        M.tube(pts, seg=6, mat="ink_edge", weights={bone: 1.0})

    # 束伞的布带：伞腰一圈（洇过墨的旧纸带，压在晕边那档），系结垂一小截
    cx, cz = ax(0.42)
    rr = r_of(0.42) * 1.06
    ring = []
    for j in range(17):
        th = math.radians(-180 + j * 22.5)
        nx, nz = math.sqrt(0.5), math.sqrt(0.5)
        ring.append((cx + nx * rr * math.cos(th) + D45[0] * 0.01 * math.sin(th * 3), -rr * math.sin(th) * 0.94,
                     cz + nz * rr * math.cos(th), 0.018, 0.006))
    M.tube(ring, seg=6, mat="ink_edge", weights=[{"ribU": 0.5, "body": 0.5} if math.cos(math.radians(-180 + j * 22.5)) > 0 else {"ribD": 0.5, "body": 0.5} for j in range(17)], cap=(False, False))
    knot = ax(0.42, -rr)
    M.blob((knot[0], -0.05, knot[1]), 0.03, {"ribD": 0.6, "body": 0.4}, rng, mat="ink_edge", rough=0.3)
    M.strand((knot[0] + 0.01, -0.05, knot[1] - 0.01), 0.16, 0.012, "ribD", rng, sway=0.02, mat="ink_edge", n=5)

    # 内腔核光：伞缝裂开时才露出来（合着时被两半伞面盖住）
    for u, r in ((0.30, 0.045), (0.44, 0.038), (0.56, 0.028)):
        c = ax(u)
        M.blob((c[0], 0.0, c[1]), r, "body", rng, mat="core", squash=(1.4, 0.8, 1.0), rough=0.15)

    # 铁尖：伞尖露出一截（细、带个箍）
    a, b = ax(0.93), ax(1.0 + L_TIP)
    M.tube([(a[0], 0, a[1], 0.03, 0.03), (ax(0.99)[0], 0, ax(0.99)[1], 0.022, 0.022), (ax(1.01)[0], 0, ax(1.01)[1], 0.026, 0.026),
            (ax(1.06)[0], 0, ax(1.06)[1], 0.014, 0.014), (b[0], 0, b[1], 0.004, 0.004)], seg=8, mat="ink_wet",
           weights=[{"body": 1.0}, {"body": 0.5, "tipb": 0.5}, {"tipb": 1.0}, {"tipb": 1.0}, {"tipb": 1.0}])

    # 伞柄：从伞沿中心穿出（一道箍），直一截后弯成钩往上翘；钩头挂破伞穗
    collar = ax(-0.04)
    h1 = ax(-0.13)
    M.tube([(ax(0.02)[0], 0, ax(0.02)[1], 0.035, 0.035), (collar[0], 0, collar[1], 0.042, 0.042),
            (ax(-0.07)[0], 0, ax(-0.07)[1], 0.03, 0.03)], seg=10, mat="ink_edge", weights={"handle": 1.0})
    M.path([(P[0], 0, P[1], 0.022, 0.022), (h1[0], 0, h1[1], 0.022, 0.022), (hook0[0], 0, hook0[1], 0.022, 0.022),
            (0.37, 0, 0.37, 0.023, 0.023), (0.46, 0, 0.345, 0.024, 0.024), (0.54, 0, 0.39, 0.024, 0.024),
            (0.565, 0, 0.48, 0.022, 0.022), (0.53, 0, 0.55, 0.02, 0.02), (0.485, 0, 0.535, 0.018, 0.018)],
           36, seg=8, mat="ink", weights={"handle": 1.0}, rough=0.06, seed=3.0)
    # 钩头的破穗（两节软骨）
    for k, dx in enumerate((-0.018, 0.0, 0.02)):
        M.path([(0.47 + dx * 0.5, 0.01 * k, 0.545, 0.016, 0.01), (0.475 + dx, 0.01 * k, 0.45, 0.02, 0.012),
                (0.49 + dx * 1.4, 0.01 * k, 0.35, 0.014, 0.009), (0.495 + dx * 1.8, 0.01 * k, 0.27, 0.004, 0.004)],
               12, seg=6, mat="ink_edge", chain=[("handle", 0.6), ("tas1", 1.8), ("tas2", 3)], rough=0.15, seed=k)

    # 破伞沿往下滴的墨丝（下半挂 ribD、上半挂 ribU；自己一根小骨，做动作时垂）
    for k in range(9):
        th = math.radians(100 + k * 20 + rng.uniform(-6, 6))
        bone = "ribU" if math.cos(th) > 0 else "ribD"
        u = rng.uniform(-0.03, 0.05)
        cx, cz = ax(u)
        rr = r_of(max(u, 0)) * 1.0
        nx, nz = math.sqrt(0.5), math.sqrt(0.5)
        st = (cx + nx * rr * math.cos(th), -rr * math.sin(th) * 0.9, cz + nz * rr * math.cos(th))
        M.strand(st, rng.uniform(0.07, 0.2), rng.uniform(0.009, 0.015), bone, rng, sway=0.015, bead=k % 3 == 0, mat="ink_wet", n=6)
    # 伞腹也挂几缕
    for u in (0.2, 0.33, 0.5):
        cx, cz = ax(u, -r_of(u) * 0.95)
        M.strand((cx, -0.02, cz), rng.uniform(0.08, 0.16), 0.011, "ribD", rng, sway=0.012, bead=True, mat="ink_wet", n=6)

    # 两根细撑脚：从伞腹下滴出来（上粗下细，膝处一个结），脚掌是三根摊开的墨趾 + 一小摊
    for side, hip, knee, foot in (("F", HIP_F, (HIP_F[0] - 0.06, HIP_F[1] - LEG1), FOOT_F),
                                  ("B", HIP_B, (HIP_B[0] + 0.12, HIP_B[1] - LEG1), FOOT_B)):
        y = -0.05 if side == "F" else 0.05
        top = (hip[0] + 0.03, hip[1] + 0.09)
        M.path([(top[0], y, top[1], 0.05, 0.04), (hip[0], y, hip[1], 0.03, 0.026), ((hip[0] + knee[0]) / 2, y, (hip[1] + knee[1]) / 2, 0.019, 0.017),
                (knee[0], y, knee[1], 0.022, 0.02), ((knee[0] + foot) / 2, y, knee[1] / 2, 0.014, 0.013), (foot, y, 0.03, 0.011, 0.011)],
               26, seg=8, mat="ink", chain=[("body", 0.8), ("leg%s1" % side, 3.0), ("leg%s2" % side, 5)], rough=0.12, seed=4 + (side == "B"))
        w = {"leg%s2" % side: 1.0}
        for dx, dy, ln in ((-0.09, -0.015, 1.0), (-0.07, 0.03, 0.8), (0.05, 0.0, 0.6)):
            M.tube([(foot, y, 0.03, 0.012, 0.012), (foot + dx * 0.5, y + dy * 0.5, 0.012, 0.009, 0.009),
                    (foot + dx * ln, y + dy, 0.004, 0.003, 0.003)], seg=6, mat="ink_wet", weights=w)
        M.blob((foot, y, 0.012), 0.04, w, rng, mat="ink_wet", squash=(1.6, 1.0, 0.25), rough=0.3)
    return M, BONES


# ---------------------------------------------------------------- IK + 参数空间动作
def solve_leg(hip, foot, l1, l2, knee_back=True):
    """2D 两节 IK：返回大腿、小腿的世界角度（度，画面逆时针为正，x 右 z 上）。膝往后（+x）折。"""
    dx, dz = foot[0] - hip[0], foot[1] - hip[1]
    d = max(min(math.hypot(dx, dz), l1 + l2 - 1e-4), abs(l1 - l2) + 1e-4)
    a = math.atan2(dz, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(max(-1.0, min(1.0, c)))
    # 两个解：a ± b；膝往 +x 的那个
    cand = []
    for s in (1, -1):
        t1 = a + s * b
        kx = hip[0] + l1 * math.cos(t1)
        kz = hip[1] + l1 * math.sin(t1)
        t2 = math.atan2(foot[1] - kz, foot[0] - kx) if d < l1 + l2 - 2e-4 else a
        cand.append((kx, math.degrees(t1), math.degrees(t2)))
    cand.sort(key=lambda c_: -c_[0] if knee_back else c_[0])
    return cand[0][1], cand[0][2]


def _blen(allb, bn):
    h, t, _ = allb[bn]
    return math.dist(h, t)


def make_pose(allb, p):
    """p：pitch（伞干转，度，+ = 伞尖压低）、open（伞面撑开，度）、crack（只裂缝，度）、rx/rz（根位移）、
    fF/fB（两脚 x）、lF/lB（抬脚高）、hook（伞柄摆）、tip（铁尖颤）、trem（高频颤的相位幅度，已算进别的量）。"""
    pose = {}
    pose["body"] = p.get("pitch", 0.0)
    op = p.get("open", 0.0) + p.get("crack", 0.0)
    pose["ribU"] = p.get("open", 0.0) * 0.7 + p.get("crack", 0.0)
    pose["ribD"] = -(p.get("open", 0.0) + p.get("crack", 0.0) * 0.9)
    pose["handle"] = p.get("hook", 0.0)
    pose["tipb"] = p.get("tip", 0.0)
    rx, rz = p.get("rx", 0.0), p.get("rz", 0.0)
    for side, hip, fx_, lift in (("F", HIP_F, p.get("fF", FOOT_F), p.get("lF", 0.0)), ("B", HIP_B, p.get("fB", FOOT_B), p.get("lB", 0.0))):
        h = (hip[0] + rx, hip[1] + rz)
        f = (fx_ + rx * p.get("slide", 0.0), lift)
        a1, a2 = solve_leg(h, f, _blen(allb, "leg%s1" % side), _blen(allb, "leg%s2" % side))
        r1 = K.rest_angle(allb, "leg%s1" % side)
        r2 = K.rest_angle(allb, "leg%s2" % side)
        d1 = K.angdiff(a1, r1)
        d2 = K.angdiff(a2 - d1, r2)
        pose["leg%s1" % side] = d1
        pose["leg%s2" % side] = d2
    return pose, (rx, rz)


def P_(**kw):
    return kw


def lerp_params(a, b, e):
    out = {}
    for k in set(a) | set(b):
        va = a.get(k, DEF.get(k, 0.0))
        vb = b.get(k, DEF.get(k, 0.0))
        out[k] = va + (vb - va) * e
    return out


DEF = {"pitch": 0.0, "open": 0.0, "crack": 0.0, "rx": 0.0, "rz": 0.0, "fF": FOOT_F, "fB": FOOT_B, "lF": 0.0, "lB": 0.0,
       "hook": 0.0, "tip": 0.0, "slide": 1.0}


def dense(allb, ctrl, length, extra=None, step=1.0 / 60):
    """ctrl：[(t, params, ease)] → foekit 的 keys（每 1/60 秒一个、线性插值）。extra(t, params) 可再加颤动等。"""
    keys = []
    n = int(round(length / step))
    for i in range(n + 1):
        t = i * step
        a, b = ctrl[0], ctrl[-1]
        e = 0.0
        if t <= ctrl[0][0]:
            prm = dict(DEF, **ctrl[0][1])
        elif t >= ctrl[-1][0]:
            prm = dict(DEF, **ctrl[-1][1])
        else:
            for c0, c1 in zip(ctrl, ctrl[1:]):
                if c0[0] <= t <= c1[0]:
                    a, b = c0, c1
                    break
            u = (t - a[0]) / max(b[0] - a[0], 1e-6)
            e = K.EASE[b[2] if len(b) > 2 else "io"](u)
            prm = lerp_params(dict(DEF, **a[1]), dict(DEF, **b[1]), e)
        if extra:
            extra(t, prm)
        pose, root = make_pose(allb, prm)
        keys.append({"t": round(t, 5), "pose": pose, "root": root, "ease": "lin"})
    return keys


def walk_cycle(allb, length, move, step_h=0.05):
    """碎步：两脚交替，着地 60%、抬 40%；着地的脚相对身子往后（move<0 往前走）匀速退，抬起的脚往前补。"""
    def extra(t, p):
        ph = (t / length) % 1.0
        for side, off, base in (("F", 0.0, FOOT_F), ("B", 0.5, FOOT_B)):
            q = (ph + off) % 1.0
            d = -move * 0.6            # 着地期间相对身子挪的距离（往前走 = 往后挪）
            if q < 0.6:
                fx_ = base + d * (q / 0.6 - 0.5)
                lift = 0.0
            else:
                s = (q - 0.6) / 0.4
                fx_ = base + d * (0.5 - s)
                lift = step_h * math.sin(math.pi * s)
            p["f" + side] = fx_
            p["l" + side] = lift
            p["slide"] = 0.0
        p["rz"] = -0.012 * math.cos(ph * 4 * math.pi)
        p["pitch"] = 1.5 * math.sin(ph * 4 * math.pi + 0.6)
        p["hook"] = 3.0 * math.sin(ph * 4 * math.pi + 1.3)
    return dense(allb, [(0.0, {}), (length, {})], length, extra)


def tremble(t0, t1, amp, hz=11.0, keyname="pitch"):
    def f(t, p):
        if t0 <= t <= t1:
            k = 1.0 - (t - t0) / (t1 - t0)
            p[keyname] = p.get(keyname, 0.0) + amp * k * math.sin((t - t0) * hz * 2 * math.pi)
    return f


def chain_extra(*fs):
    def f(t, p):
        for g in fs:
            g(t, p)
    return f


def clips_of(allb):
    C = {}
    # 待机（倚着）：慢慢起伏，伞缝偶尔一合一张，伞柄微摆
    C["idle"] = {"len": 2.0, "loop": True, "keys": dense(allb, [(0.0, {}), (2.0, {})], 2.0,
                 lambda t, p: p.update(pitch=1.8 * math.sin(t * math.pi), rz=-0.01 * (1 - math.cos(t * math.pi)),
                                       hook=2.5 * math.sin(t * math.pi + 0.8), crack=0.8 * max(0.0, math.sin(t * math.pi * 2 - 1.0))))}
    # 往前碎步 / 踮步后挪
    C["walk"] = {"len": 0.9, "loop": True, "move": -0.36, "keys": walk_cycle(allb, 0.9, -0.36)}
    C["back"] = {"len": 0.9, "loop": True, "move": 0.36, "keys": walk_cycle(allb, 0.9, 0.36)}

    # 弹墨落滴：起手 0.25（伞尖抬到 55°、竹簧轻响）→ 预警 0.50（伞缝裂开、核光、蓄）→ 出手 0.15（伞面一拍合死、墨弹从伞尖甩出）
    #          → 收招 0.55（伞身回颤）。墨弹由游戏里飞（fire 事件）。
    C["tanmo"] = {"len": 1.45, "keys": dense(allb, [
        (0.0, {}),
        (0.25, P_(pitch=-10.0, rz=-0.05, crack=3.0, hook=-6.0), "out"),
        (0.62, P_(pitch=-12.0, rz=-0.085, crack=9.0, hook=-9.0), "io"),
        (0.75, P_(pitch=-13.0, rz=-0.09, crack=10.0, hook=-10.0), "io"),
        (0.81, P_(pitch=-3.0, rz=-0.02, crack=-1.0, hook=8.0, tip=6.0, rx=0.05), "snap"),
        (0.90, P_(pitch=4.0, rz=-0.03, crack=0.0, hook=10.0, tip=-4.0, rx=0.07), "out"),
        (1.45, P_(), "io")], 1.45, tremble(0.9, 1.4, 2.5, 9.0)),
        "events": [(0.25, "click"), (0.76, "fire")]}

    # 斜扇三点：起手 0.20（伞尖压到 35°）→ 预警 0.55（伞骨连响两声）→ 出手 0.25（三滴低平扫出去）→ 收招 0.60（合拢回喘）
    C["xieshan"] = {"len": 1.6, "keys": dense(allb, [
        (0.0, {}),
        (0.20, P_(pitch=10.0, rz=-0.04, fF=FOOT_F - 0.04, crack=2.0), "out"),
        (0.42, P_(pitch=11.0, rz=-0.05, fF=FOOT_F - 0.04, crack=6.0), "snap"),
        (0.50, P_(pitch=10.0, rz=-0.05, fF=FOOT_F - 0.04, crack=1.0), "io"),
        (0.66, P_(pitch=11.0, rz=-0.055, fF=FOOT_F - 0.04, crack=7.0), "snap"),
        (0.75, P_(pitch=11.5, rz=-0.06, fF=FOOT_F - 0.04, crack=8.0), "io"),
        (0.80, P_(pitch=8.0, rz=-0.05, fF=FOOT_F - 0.04, crack=2.0, rx=0.025, tip=-4.0), "snap"),
        (0.88, P_(pitch=12.0, rz=-0.06, fF=FOOT_F - 0.04, crack=6.0, rx=0.03, tip=3.0), "snap"),
        (0.95, P_(pitch=8.0, rz=-0.05, fF=FOOT_F - 0.04, crack=1.5, rx=0.05, tip=-4.0), "snap"),
        (1.00, P_(pitch=7.0, rz=-0.05, fF=FOOT_F - 0.04, crack=0.0, rx=0.06), "out"),
        (1.6, P_(), "io")], 1.6, chain_extra(tremble(1.0, 1.55, 1.8, 7.0), tremble(1.0, 1.55, 2.0, 7.0, "hook"))),
        "events": [(0.2, "click"), (0.42, "click"), (0.66, "click"), (0.76, "fan")]}

    # 惊撑顶伞：起手 0.12（缩身蓄势）→ 预警 0.42（伞尖亮金芒）→ 出手 0.15（伞面骤撑三分之一往前顶，身子同时后滑 1.4 米）
    #          → 收招 0.45（收合回锥）。能架（亮金芒），架住在游戏里止退。
    C["jingcheng"] = {"len": 1.14, "move": 1.4, "keys": dense(allb, [
        (0.0, {}),
        (0.12, P_(pitch=-4.0, rz=-0.08, rx=0.04, hook=-4.0), "out"),
        (0.50, P_(pitch=-6.0, rz=-0.10, rx=0.06, crack=2.0, hook=-6.0), "io"),
        (0.54, P_(pitch=-6.0, rz=-0.10, rx=0.06, crack=3.0, hook=-6.0), "io"),
        (0.60, P_(pitch=20.0, rz=-0.02, rx=0.10, open=24.0, hook=12.0, tip=-6.0), "snap"),
        (0.69, P_(pitch=22.0, rz=-0.02, rx=0.55, open=30.0, hook=14.0), "out"),
        (0.86, P_(pitch=14.0, rz=-0.03, rx=1.25, open=18.0, hook=8.0), "out"),
        (1.14, P_(pitch=0.0, rz=0.0, rx=1.40, open=0.0, hook=0.0), "io")], 1.14,
        tremble(0.86, 1.12, 2.0, 8.0, "open")),
        "events": [(0.12, "glint@tip"), (0.55, "spit@tip"), (0.62, "sweep@footF")],
        "hits": [{"id": "cheng", "t0": 0.58, "t1": 0.72, "dmg": 1, "heavy": False,
                  "box": {"kp": ["tip", "hem"], "grow": 0.06, "ground": True, "pad": [0.86, 0.0, -0.35, 0.2]}}]}

    # 受击：伞骨抖、伞身往后一仰
    C["hit"] = {"len": 0.5, "keys": dense(allb, [
        (0.0, {}), (0.06, P_(pitch=-9.0, rx=0.06, rz=-0.02, crack=6.0, hook=12.0), "snap"),
        (0.5, P_(), "io")], 0.5, chain_extra(tremble(0.06, 0.45, 5.0, 13.0, "crack"), tremble(0.06, 0.45, 3.0, 9.0)))}

    # 死：伞骨崩开（撑到一半往外翻）、身子往前栽，两脚折倒，伞柄甩起再落；之后游戏里从上往下化墨
    C["death"] = {"len": 1.4, "keys": dense(allb, [
        (0.0, {}), (0.12, P_(pitch=-14.0, rx=0.08, crack=10.0, hook=16.0), "snap"),
        (0.35, P_(pitch=8.0, rx=0.05, open=46.0, rz=-0.12, hook=-10.0), "out"),
        (0.85, P_(pitch=40.0, rx=-0.05, open=58.0, rz=-0.32, fF=FOOT_F - 0.12, fB=FOOT_B + 0.10, hook=-28.0, tip=10.0), "in"),
        (1.0, P_(pitch=46.0, rx=-0.06, open=60.0, rz=-0.36, fF=FOOT_F - 0.13, fB=FOOT_B + 0.11, hook=-20.0, tip=6.0), "out"),
        (1.4, P_(pitch=47.0, rx=-0.06, open=61.0, rz=-0.37, fF=FOOT_F - 0.13, fB=FOOT_B + 0.11, hook=-22.0, tip=7.0), "io")], 1.4),
        "events": [(0.12, "spit@core"), (0.9, "splash@tip")]}
    return C


KP = {"tip": ("tipb", 1.0), "core": ("body", 0.45), "hem": ("body", 0.0), "top": ("ribU", 0.55), "belly": ("ribD", 0.6),
      "hook": ("handle", 1.0), "footF": ("legF2", 1.0), "footB": ("legB2", 1.0), "base": ("root", 0.0), "glint_at": ("tipb", 1.0),
      "fx_at": ("tipb", 1.0)}

SPEC = {"name": "jiansan", "height_m": 1.55,
        "hurt": {"body": {"kp": ["tip", "hem", "top", "belly", "hook", "footF", "footB"], "grow": 0.07, "ground": True}},
        "kp_keep": ["tip", "core", "hem", "top", "hook", "footF", "footB", "base", "glint_at", "fx_at"]}

VIEW = (-2.4, 2.4, -0.05, 1.85)
SPRINGS_BASE = [{"bones": ["tas1", "tas2"], "hz": 2.2, "zeta": 0.3, "g": 0.75, "drag": 1.2, "limit": 70}]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = argv[0]
    rest = argv[1:]
    still = None
    if "--still" in rest:
        still = rest[rest.index("--still") + 1]
        rest = [a for a in rest if a not in ("--still", still)]
    sc = K.new_scene()
    M, BONES = build_model()
    ob, arm, allb = K.build(M, BONES, "jiansan")
    core = K.bpy.data.materials["jiansan_core"].node_tree.nodes["Principled BSDF"]
    core.inputs["Emission Strength"].default_value = 0.28            # 淡核光：只从伞缝里透一点（08：核光 6.5–8.0）
    core.inputs["Base Color"].default_value = (0.16, 0.16, 0.15, 1)
    K.ortho_camera(sc, VIEW, K.PPM_DUEL)
    drips = [b for b in allb if b.startswith("drip")]
    springs = SPRINGS_BASE + [{"bones": [b], "hz": 2.6, "zeta": 0.35, "g": 0.9, "drag": 1.0, "limit": 60} for b in drips]
    clips = clips_of(allb)
    os.makedirs(out, exist_ok=True)
    if still:
        pose, root = make_pose(allb, dict(DEF))
        K.pose_still(sc, ob, arm, allb, pose, still, root_xz=root)
        print("mesh", len(M.v), "verts", len(M.f), "faces")
        return
    names = rest or list(clips)
    json.dump(SPEC, open(os.path.join(out, "spec.json"), "w"), ensure_ascii=False)
    K.bake(sc, ob, arm, allb, clips, names, out, KP, VIEW, springs=springs, fps=12)


if __name__ == "__main__":
    main()
