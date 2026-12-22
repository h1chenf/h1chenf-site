"""悬帷（d004 方案 B · 杂兵 · 空中骚扰 / 落点封锁）：一根浮空斜竹竿，垂着一长一短两片吸饱黑雨的湿蓝靛布。

  SAMPLES=12 ../../bin/blender-py xuanwei.py 帧目录 [动作 ...] [--still 图.png]

概念图取 c006 #04（竹竿下一长一短两片破布、布尾滴墨、两布缝里透一点光），按设计稿去掉木架和立柱：竹竿自己浮在
离地 2.3 米（布尾离地约 0.8 米），前端略低。长布在前（朝主角那头）、短布在后，两布之间的缝里藏一点淡核光。

骨架：root（地面）→ hov（竿中心）→ poleF / poleB（竿的前后两半，死的时候从中间折断）；
长布两条边各一串三节（cLa* 前边、cLb* 后边），短布两条边各两节（cSa*、cSb*），挂在各自那半根竿上，
宽度方向按位置在两串之间分权重，弹簧随动时两条边甩得不一样，看着像湿布不是木板。
高度烘进图里（根往上下走）：倒影按地面镜像正好对，判定框跟着关键点走。布落到地上会堆（弹簧之后再按地面把垂到地下的节放平）。
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foekit as K  # noqa: E402

H0 = 2.30                    # 竿中心离地
SLANT = 0.07                 # 竿前端比中心低多少（米，竿半长 0.72）
SEG = 0.5                    # 布每节长
LONG_X = (-0.64, -0.08)      # 长布挂在竿上的 x 范围（前、后）
SHORT_X = (0.0, 0.46)
FLOOR = 0.025


def pole_z(x):
    return H0 + x * (SLANT / 0.72)


def build_model():
    rng = random.Random(11)
    M = K.Mesh()
    BONES = {
        "root": ((0, 0, 0), (0, 0, 0.2), None),
        "hov": ((0, 0, H0), (0, 0, H0 + 0.15), "root"),
        "poleF": ((0, 0, H0), (-0.72, 0, pole_z(-0.72)), "hov"),
        "poleB": ((0, 0, H0), (0.72, 0, pole_z(0.72)), "hov"),
    }
    chains = {}
    for name, (xa, xb), nseg, parent in (("cL", LONG_X, 3, "poleF"), ("cS", SHORT_X, 2, "poleB")):
        for edge, x in (("a", xa + 0.04), ("b", xb - 0.04)):
            z = pole_z(x) - 0.03
            prev = parent
            bl = []
            for i in range(nseg):
                bn = "%s%s%d" % (name, edge, i + 1)
                BONES[bn] = ((x, 0, z - i * SEG), (x, 0, z - (i + 1) * SEG), prev)
                prev = bn
                bl.append(bn)
            chains[name + edge] = bl

    # ---- 竹竿：前后两截（中间各多出 2 厘米交叠，平时看着是一根），竹节一圈圈，两头斜削开裂
    for half, sgn, bone in (("F", -1, "poleF"), ("B", 1, "poleB")):
        pts = []
        n = 16
        for i in range(n + 1):
            t = i / n
            x = -0.02 * sgn + sgn * (0.74 * t)
            r = 0.027 * (1.0 + 0.06 * math.sin(t * 9 + sgn))
            pts.append((x, 0.0, pole_z(x) + 0.004 * math.sin(t * 7 + sgn * 2), r, r))
        M.tube(pts, seg=10, mat="ink", weights={bone: 1.0}, cap=(True, False))
        # 斜削的竿头 + 两根劈开的竹篾
        end = pts[-1]
        M.tube([end[:3] + (0.024, 0.024), (end[0] + sgn * 0.05, 0.004, end[2] + 0.012, 0.012, 0.02), (end[0] + sgn * 0.08, 0.0, end[2] + 0.02, 0.002, 0.006)],
               seg=8, mat="ink", weights={bone: 1.0})
        for k, dz in enumerate((0.018, -0.02)):
            M.tube([(end[0] - sgn * 0.02, 0.0, end[2] + dz * 0.5, 0.006, 0.004), (end[0] + sgn * 0.1, 0.006 * k, end[2] + dz * 2.4, 0.003, 0.002)],
                   seg=5, mat="ink_edge", weights={bone: 1.0})
        # 竹节
        for k in range(1, 3):
            x = sgn * (0.24 * k + 0.02)
            M.tube([(x - 0.012, 0, pole_z(x), 0.031, 0.031), (x, 0, pole_z(x), 0.034, 0.034), (x + 0.012, 0, pole_z(x), 0.031, 0.031)],
                   seg=10, mat="ink_edge", weights={bone: 1.0}, up=(0, 0, 1))
        # 折断处的毛刺（平时被另一截盖住，折断后露出来）
        for k in range(4):
            a = k * 1.57 + 0.4
            M.tube([(0.0, 0.016 * math.cos(a), H0 + 0.016 * math.sin(a), 0.005, 0.004),
                    (sgn * 0.05, 0.02 * math.cos(a), H0 + 0.02 * math.sin(a) + 0.004 * k, 0.001, 0.001)], seg=4, mat="ink_edge", weights={bone: 1.0})

    # ---- 两片布：网格，宽度方向在两条边的骨串之间插权重；上端裹在竿上（一卷），下端撕成一条条、挂墨滴
    def cloth(name, x0, x1, length, nseg, seed):
        ca, cb = chains[name + "a"], chains[name + "b"]
        nw, nh = 12, int(length / 0.05)
        base = len(M.v)
        # 每一列的长度不一样（破）：几条长舌头
        lens = []
        for j in range(nw + 1):
            w = j / nw
            tear = 0.10 * max(0.0, K.noise.noise(K.Vector((w * 5.0 + seed, 0.3, 1.1)))) + 0.06 * abs(math.sin(w * 13 + seed))
            lens.append(length * (1.0 - tear))
        for i in range(nh + 1):
            h = i / nh
            for j in range(nw + 1):
                w = j / nw
                L = lens[j]
                d = h * L
                flare = 1.0 + 0.10 * h                                    # 往下略张
                xc = (x0 + x1) / 2
                x = xc + (x0 + (x1 - x0) * w - xc) * flare
                x += 0.012 * K.noise.noise(K.Vector((w * 3 + seed, h * 4, 0.5)))
                ztop = pole_z(x) - 0.025
                z = ztop - d
                y = (0.05 * math.sin(w * math.pi * 3.2 + h * 2.0 + seed) + 0.018 * math.sin(w * math.pi * 9.0 + h * 5.0 + seed * 2)) * (0.4 + 0.6 * h) + 0.012 * K.noise.noise(K.Vector((w * 8, h * 8, seed)))
                M.v.append(K.Vector((x, y, z)))
                u = d / SEG                                               # 在骨串上的位置（0..nseg）
                ch_a = [(bn, k + 1) for k, bn in enumerate(ca)]
                ch_b = [(bn, k + 1) for k, bn in enumerate(cb)]
                wa = K.blend_chain(ch_a, u, 0.5)
                wb = K.blend_chain(ch_b, u, 0.5)
                wt = {}
                for k_, v_ in wa.items():
                    wt[k_] = wt.get(k_, 0.0) + v_ * (1 - w)
                for k_, v_ in wb.items():
                    wt[k_] = wt.get(k_, 0.0) + v_ * w
                M.w.append(wt)
        mi = M._mi("paper")          # 布用单独一种材质（下面改成湿靛布的明度）
        for i in range(nh):
            for j in range(nw):
                a = base + i * (nw + 1) + j
                M.f.append((a, a + 1, a + nw + 2, a + nw + 1))
                M.fm.append(mi)
        # 裹在竿上的一卷
        pb = "poleF" if name == "cL" else "poleB"
        roll = []
        for k in range(9):
            x = x0 - 0.01 + (x1 - x0 + 0.02) * k / 8
            roll.append((x, 0.0, pole_z(x) - 0.004, 0.042 + 0.006 * math.sin(k * 2.1 + seed), 0.045))
        M.tube(roll, seg=10, mat="paper", weights={pb: 1.0}, rough=0.12, seed=seed)
        # 系布的草绳两道
        for x in (x0 + 0.02, x1 - 0.02):
            M.tube([(x - 0.01, 0, pole_z(x), 0.05, 0.05), (x + 0.01, 0, pole_z(x), 0.05, 0.05)], seg=10, mat="ink_edge", weights={pb: 1.0}, up=(0, 0, 1))
        # 布尾滴墨：沿下沿每隔几厘米一缕，挂在最下一节（按宽度给前后边）
        for j in range(0, nw + 1, 2):
            w = j / nw
            if rng.random() < 0.25:
                continue
            xc = (x0 + x1) / 2
            x = xc + (x0 + (x1 - x0) * w - xc) * 1.1
            z = pole_z(x) - 0.025 - lens[j]
            bone = ca[-1] if w < 0.5 else cb[-1]
            M.strand((x, 0.0, z + 0.01), rng.uniform(0.05, 0.22), rng.uniform(0.007, 0.013), bone, rng, sway=0.01,
                     bead=rng.random() < 0.5, mat="ink_wet", n=6)

    cloth("cL", LONG_X[0], LONG_X[1], 1.5, 3, 1.3)
    cloth("cS", SHORT_X[0], SHORT_X[1], 1.0, 2, 4.1)
    # 竿两头也滴
    for x in (-0.66, 0.68):
        M.strand((x, 0.0, pole_z(x) - 0.025), 0.12, 0.009, "poleF" if x < 0 else "poleB", rng, bead=True, mat="ink_wet", n=6)
    # 两布缝里的淡核光（藏在两片布后面一点，只从缝里透出一线）
    M.blob((-0.04, 0.08, 1.98), 0.03, {"hov": 1.0}, rng, mat="core", squash=(0.8, 0.6, 1.8), rough=0.1)
    return M, BONES, chains


# ---------------------------------------------------------------- 平面 FK（布落地堆起来用）
def _rot(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def world_delta(allb, ang, bn, root_rot=0.0):
    d = ang.get(bn, 0.0)
    p = allb[bn][2]
    while p:
        d += ang.get(p, 0.0)
        p = allb[p][2]
    return d + root_rot


def head_world(allb, ang, root_xz, bn):
    h, _, parent = allb[bn]
    if not parent:
        return (h[0] + root_xz[0], h[2] + root_xz[1])
    ph = allb[parent][0]
    phw = head_world(allb, ang, root_xz, parent)
    off = _rot((h[0] - ph[0], h[2] - ph[2]), world_delta(allb, ang, parent))
    return (phw[0] + off[0], phw[1] + off[1])


def floor_clamp(allb, ang, root_xz, chains):
    """布的骨串垂到地面以下的节：放平在地上（朝原来偏的那边），后面的节跟着平铺。"""
    out = dict(ang)
    for ch in chains:
        for i, bn in enumerate(ch):
            h, t, _ = allb[bn]
            L = math.dist(h, t)
            pos = head_world(allb, out, root_xz, bn)
            th = K.rest_angle(allb, bn) + world_delta(allb, out, bn)
            tail_z = pos[1] + L * math.sin(math.radians(th))
            if tail_z >= FLOOR:
                continue
            c = math.cos(math.radians(th))
            side = 1.0 if c >= 0.0 else -1.0
            if pos[1] <= FLOOR + 1e-3:
                new = 0.0 if side > 0 else 180.0
                new += -6.0 * side * (i % 2 * 2 - 1) * 0.0 + (4.0 if side > 0 else -4.0)    # 微微拱起
            else:
                s = max(-1.0, min(1.0, (FLOOR - pos[1]) / L))
                a = math.degrees(math.asin(s))                                       # 负角：往下
                new = a if side > 0 else 180.0 - a
            out[bn] = out.get(bn, 0.0) + K.angdiff(new, th)
    return out


class GroundSprings(K.Springs):
    chains_for_floor = []

    def step(self, ang, root_xz, root_rot, dt, settle=False):
        out = super().step(ang, root_xz, root_rot, dt, settle)
        return floor_clamp(self.allb, out, root_xz, GroundSprings.chains_for_floor)


# ---------------------------------------------------------------- 参数空间动作
DEF = {"rx": 0.0, "rz": 0.0, "tilt": 0.0, "pF": 0.0, "pB": 0.0, "la": 0.0, "lb": 0.0, "sa": 0.0, "sb": 0.0, "whip": 0.0}
SPLIT3 = (0.45, 0.3, 0.25)
SPLIT2 = (0.55, 0.45)
WHIP3 = (0.15, 0.35, 0.5)


def make_pose(chains, p):
    pose = {"hov": p["tilt"], "poleF": p["pF"], "poleB": p["pB"]}
    for key, ch, split in (("la", chains["cLa"], SPLIT3), ("lb", chains["cLb"], SPLIT3), ("sa", chains["cSa"], SPLIT2), ("sb", chains["cSb"], SPLIT2)):
        for bn, f in zip(ch, split):
            pose[bn] = p[key] * f
    for bn, f in zip(chains["cLa"], WHIP3):
        pose[bn] += p["whip"] * f
    for bn, f in zip(chains["cLb"], WHIP3):
        pose[bn] += p["whip"] * f * 0.55
    return pose, (p["rx"], p["rz"])


def dense(chains, ctrl, length, extra=None, step=1.0 / 60):
    keys = []
    n = int(round(length / step))
    for i in range(n + 1):
        t = i * step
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
            pa, pb = dict(DEF, **a[1]), dict(DEF, **b[1])
            prm = {k: pa[k] + (pb[k] - pa[k]) * e for k in DEF}
        if extra:
            extra(t, prm)
        pose, root = make_pose(chains, prm)
        keys.append({"t": round(t, 5), "pose": pose, "root": root, "ease": "lin"})
    return keys


def P_(**kw):
    return kw


def bob(amp=0.05, period=2.4, tilt=2.0):
    def f(t, p):
        p["rz"] += amp * math.sin(t / period * 2 * math.pi)
        p["tilt"] += tilt * math.sin(t / period * 2 * math.pi + 1.1)
        p["la"] += 4.0 * math.sin(t / period * 2 * math.pi + 0.4)
        p["sb"] += 5.0 * math.sin(t / period * 2 * math.pi + 2.0)
    return f


def clips_of(chains):
    C = {}
    C["idle"] = {"len": 2.4, "loop": True, "keys": dense(chains, [(0.0, {}), (2.4, {})], 2.4, bob()),
                 "events": [(0.5, "drip@whip"), (1.4, "drip@clothS"), (2.0, "drip@clothL")]}
    # 滑移：竿往前略低，布往后拖（弹簧再加一层），一起一伏
    C["walk"] = {"len": 1.6, "loop": True, "move": -1.0, "keys": dense(chains, [(0.0, {}), (1.6, {})], 1.6,
                 lambda t, p: (bob(0.04, 1.6, 1.5)(t, p), p.update(tilt=p["tilt"] + 3.0, la=p["la"] + 10.0, lb=p["lb"] + 8.0, sa=p["sa"] + 8.0, sb=p["sb"] + 10.0)))}
    # 湿角斜抽：起手 0.20（长布角往后拧卷收紧、整片往下沉）→ 预警 0.50（布尖亮金芒、滴墨停）
    #          → 出手 0.18（斜下鞭抽长弧）→ 收招 0.45（借反力飘回原高）
    C["choushi"] = {"len": 1.33, "keys": dense(chains, [
        (0.0, {}),
        (0.20, P_(rz=-0.30, tilt=-4.0, la=40.0, whip=60.0, lb=14.0), "out"),
        (0.60, P_(rz=-0.40, tilt=-6.0, la=46.0, whip=80.0, lb=18.0, sb=6.0), "io"),
        (0.64, P_(rz=-0.40, tilt=-6.0, la=46.0, whip=82.0, lb=18.0, sb=6.0), "io"),
        (0.74, P_(rz=-0.46, rx=-0.10, tilt=9.0, la=-70.0, whip=-110.0, lb=-30.0, sa=-10.0), "snap"),
        (0.88, P_(rz=-0.40, rx=-0.12, tilt=7.0, la=-60.0, whip=-80.0, lb=-24.0, sa=-8.0), "out"),
        (1.33, P_(), "io")], 1.33),
        "events": [(0.20, "glint@whip"), (0.78, "sweep@whip")],
        "hits": [{"id": "chou", "t0": 0.70, "t1": 0.88, "dmg": 1, "heavy": False,
                  "box": {"kp": ["whip", "clothLmid"], "grow": 0.12, "pad": [0.9, 0.15, 0.0, 0.1]}}]}
    # 覆水沉压：起手 0.25（竿打平、升到主角头顶 2.6、两片布展宽）→ 预警 0.45（布下沿落一排墨雨标落区，不亮）
    #          → 出手 0.22（整片重重拍到地上溅墨）→ 收招 0.75（贴着地，慢慢浮回去）
    C["fushui"] = {"len": 1.67, "keys": dense(chains, [
        (0.0, {}),
        (0.25, P_(rz=0.30, tilt=-5.6, la=-52.0, lb=-6.0, sa=10.0, sb=56.0), "out"),
        (0.70, P_(rz=0.34, tilt=-5.6, la=-58.0, lb=-8.0, sa=12.0, sb=60.0), "io"),
        (0.92, P_(rz=-1.96, tilt=-5.6, la=-70.0, lb=-10.0, sa=16.0, sb=70.0), "in"),
        (1.10, P_(rz=-1.92, tilt=-4.0, la=-75.0, lb=-12.0, sa=18.0, sb=74.0), "out"),
        (1.30, P_(rz=-1.80, tilt=-3.0, la=-40.0, lb=-6.0, sa=10.0, sb=40.0), "io"),
        (1.67, P_(), "io")], 1.67),
        "events": [(0.25, "rain"), (0.90, "slam@base"), (0.95, "splash@clothL")],
        "hits": [{"id": "fu", "t0": 0.72, "t1": 0.94, "dmg": 1, "heavy": True,
                  "box": {"kp": ["poleF", "poleB"], "grow": 0.04, "ground": True, "pad": [0.28, 0.0, 0.28, 0.06]}}]}
    # 被架住：从斜抽的低处被震落，竿掉到离地不到 1 米、布堆在地上；等一会儿再浮回去
    C["knock"] = {"len": 2.0, "keys": dense(chains, [
        (0.0, P_(rz=-0.46, rx=-0.10, tilt=9.0, la=-70.0, whip=-110.0, lb=-30.0, sa=-10.0)),
        (0.12, P_(rz=-0.9, rx=0.05, tilt=-14.0, la=20.0, whip=30.0, lb=10.0, sb=12.0), "snap"),
        (0.40, P_(rz=-1.42, rx=0.08, tilt=-8.0, la=10.0, lb=4.0, sb=8.0), "out"),
        (1.35, P_(rz=-1.38, rx=0.08, tilt=-6.0, la=6.0, lb=2.0, sb=6.0), "io"),
        (2.0, P_(), "io")], 2.0, lambda t, p: p.update(tilt=p["tilt"] + (2.5 * math.sin(t * 17) * max(0.0, 1.0 - t / 0.6)))),
        "events": [(0.08, "spit@whip"), (0.4, "splash@clothL")]}
    C["hit"] = {"len": 0.5, "keys": dense(chains, [
        (0.0, {}), (0.07, P_(rz=0.08, rx=0.10, tilt=-9.0, la=24.0, lb=20.0, sa=18.0, sb=16.0), "snap"),
        (0.5, P_(), "io")], 0.5), "events": [(0.0, "spit@clothLmid")]}
    # 死：竹竿从中间折断，两半往下耷，整片坠到地上，布堆成一摊；之后游戏里化墨
    C["death"] = {"len": 1.5, "keys": dense(chains, [
        (0.0, {}), (0.10, P_(rz=0.06, rx=0.06, pF=18.0, pB=-18.0, la=20.0, sb=20.0), "snap"),
        (0.30, P_(rz=-0.2, rx=0.04, pF=36.0, pB=-34.0, la=10.0, sb=10.0), "out"),
        (0.78, P_(rz=-2.12, rx=0.0, pF=44.0, pB=-42.0, tilt=-6.0), "in"),
        (0.95, P_(rz=-2.08, rx=0.0, pF=40.0, pB=-40.0, tilt=-4.0), "out"),
        (1.5, P_(rz=-2.12, rx=0.0, pF=42.0, pB=-41.0, tilt=-5.0), "io")], 1.5),
        "events": [(0.08, "spit@mid"), (0.78, "splash@mid")]}
    return C


KP = {"poleF": ("poleF", 1.0), "poleB": ("poleB", 1.0), "mid": ("hov", 0.0), "whip": ("cLa3", 1.0), "clothL": ("cLb3", 1.0),
      "clothLmid": ("cLa2", 0.5), "clothS": ("cSa2", 1.0), "clothSb": ("cSb2", 1.0), "core": ("cLb1", 0.75), "base": ("root", 0.0),
      "glint_at": ("cLa3", 1.0), "fx_at": ("cLa3", 1.0)}

SPEC = {"name": "xuanwei", "height_m": 2.4,
        "hurt": {"body": {"kp": ["poleF", "poleB", "whip", "clothL", "clothLmid", "clothS", "clothSb"], "grow": 0.07}},
        "kp_keep": list(KP)}

VIEW = (-2.9, 1.9, -0.05, 2.95)


def springs_of(chains, allb, g=0.8, hz=1.25, zeta=0.32):
    out = []
    for key in ("cLa", "cLb", "cSa", "cSb"):
        out.append({"bones": chains[key], "hz": hz, "zeta": zeta, "g": g, "drag": 1.6, "limit": 85})
    for b in allb:
        if b.startswith("drip"):
            out.append({"bones": [b], "hz": 2.6, "zeta": 0.35, "g": 0.9, "drag": 1.0, "limit": 60})
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = argv[0]
    rest = argv[1:]
    still = None
    if "--still" in rest:
        still = rest[rest.index("--still") + 1]
        rest = [a for a in rest if a not in ("--still", still)]
    sc = K.new_scene()
    M, BONES, chains = build_model()
    ob, arm, allb = K.build(M, BONES, "xuanwei")
    mats = {m.name: m for m in K.bpy.data.materials}
    cloth = mats["xuanwei_paper"].node_tree.nodes["Principled BSDF"]
    cloth.inputs["Base Color"].default_value = (0.0094, 0.0101, 0.0118, 1)   # 湿靛布：比竿亮一点、极低饱和的冷
    cloth.inputs["Roughness"].default_value = 0.32
    core = mats["xuanwei_core"].node_tree.nodes["Principled BSDF"]
    core.inputs["Emission Strength"].default_value = 0.95    # 缝里的淡核光：打包后 V ≈ 6.8
    core.inputs["Base Color"].default_value = (0.18, 0.18, 0.17, 1)
    K.ortho_camera(sc, VIEW, K.PPM_DUEL)
    GroundSprings.chains_for_floor = [chains["cLa"], chains["cLb"], chains["cSa"], chains["cSb"]]
    K.Springs = GroundSprings
    clips = clips_of(chains)
    os.makedirs(out, exist_ok=True)
    if still:
        pose, root = make_pose(chains, dict(DEF))
        K.pose_still(sc, ob, arm, allb, pose, still, root_xz=root)
        print("mesh", len(M.v), "verts", len(M.f), "faces")
        return
    names = rest or list(clips)
    json.dump(SPEC, open(os.path.join(out, "spec.json"), "w"), ensure_ascii=False)
    # 布弹簧：平时（待机、滑移、受击）重、往下坠；出招的几段放轻，关键姿势里甩布、展布才看得出来
    soft = [n for n in names if n in ("idle", "walk", "hit")]
    whip = [n for n in names if n == "choushi"]
    keyed = [n for n in names if n not in soft and n not in whip]
    if whip:      # 斜抽要甩得脆：布弹簧调硬、阻尼大一点，布尖最远的那一下正好落在出手判定的 0.70–0.88 里
        K.bake(sc, ob, arm, allb, clips, whip, out, KP, VIEW, springs=springs_of(chains, allb, 0.45, hz=2.1, zeta=0.45), fps=12)
    if soft:
        K.bake(sc, ob, arm, allb, clips, soft, out, KP, VIEW, springs=springs_of(chains, allb, 0.8), fps=12)
    if keyed:
        K.bake(sc, ob, arm, allb, clips, keyed, out, KP, VIEW, springs=springs_of(chains, allb, 0.45), fps=12)


if __name__ == "__main__":
    main()
