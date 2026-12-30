"""散了架的栈桥腿：三根高桩站成三角，斜撑拉着，最高那根的顶上还挂着断了的横梁，一头垂进水里；一根斜撑下头的钉子锈断了，吊着晃。
前后错开着站，正面看不成“两根柱子一根梁”。y = 0 是水面，脚伸到水下 2.6 米。_a 桩和斜撑，_b 垂下来的横梁和绳子。"""
from rig import *

SIZE = 2048


def make():
    k = Kit('zc_pile_brace', 179)
    k.moss = 0.8
    rng = k.rng
    k.water(0.0, scum=0.8, slime=1.0, wob=0.016, tide=0.26)
    q = dict(crack=2.0, soak=1.0, relief=0.0038, tol=0.0045, deep=0.22, wander=0.013)
    B = -2.6
    a = post(k, [-0.86, B, 0.52], [-0.72, 1.93, 0.46], [0.150, 0.142, 0.134, 0.128], bend=0.03, ends=(hid(), rot(0.025, 0.05, bev=0.014)), cols=16, **q)
    b = post(k, [0.98, B, 0.10], [0.80, 1.52, 0.16], [0.138, 0.130, 0.124, 0.116], bend=0.03, ends=(hid(), snap(0.36, 0.034, bev=0.006)), cols=15, tone=0.92, **q)
    c = post(k, [-0.02, B, -0.92], [0.09, 1.13, -0.82], [0.130, 0.126, 0.120, 0.114], bend=0.03, ends=(hid(), rot(0.09, 0.05, bev=0.014, hollow=0.05)), cols=14, tone=1.08, **q)
    knob(k, a, (0.72, -1, 0.042), (1.40, 1, 0.030)); knob(k, b, (0.40, 1, 0.038)); knob(k, c, (0.72, 1, 0.034))
    k.feat(a, KNOT, upto(a, 1.22), 2.2, 1, 0, 0.036, 0.024); k.feat(a, SPLIT, a['L'], 1.9, 1, 0.70, 0.011, 0.045); k.feat(a, SPLIT, upto(a, 0.85), 1.1, 0, 0.45, 0.008, 0.028); k.feat(b, KNOT, upto(b, 0.62), 1.0, 1, 0, 0.030, 0.018)

    def bolt(at, out, l=0.05):
        """一根大铁钉：方帽、垫片"""
        out = unit(np.array(out, float)); at = np.array(at, float); u = unit(np.cross(out, [0.1, 1.0, 0.0]))
        k.iron([at - out * 0.10, at + out * l], u, 0.011, 0.022, round=0.006)
        k.iron([at + out * (l - 0.004) - u * 0.024, at + out * (l - 0.004) + u * 0.024], out, 0.024, 0.016, round=0.005)

    def brace(p, y0, r, y1, w, h, over=0.16, e=(None, None), front=1.0, **kw):
        """斜撑：一块厚方木，从 p 桩 y0 高拉到 r 桩 y1 高，钉在朝外的一面"""
        s0, s1 = k.spot(p, upto(p, y0), 0, 0), k.spot(r, upto(r, y1), 0, 0)
        o = np.cross(unit(s1 - s0), [0, 1.0, 0]); o = unit(o) * front
        r0, r1 = [float(np.interp(y, z['nodes']['c'][:, 1], z['nodes']['e1'])) for y, z in ((y0, p), (y1, r))]
        s0, s1 = s0 + o * (r0 + h / 2 - 0.022), s1 + o * (r1 + h / 2 - 0.022)
        d = unit(s1 - s0)
        kw_ = dict(crack=1.7, soak=1.0, relief=0.0034, chip=0.014, round=0.008, tol=0.004, oil=0.0); kw_.update(kw)
        x = k.board([s0 - d * over, (s0 + s1) / 2 + rng.uniform(-0.012, 0.012, 3), s1 + d * over], o, w, h, ends=e, **kw_)
        for s, at in ((over, s0), (x['L'] - over, s1)):
            bolt(at + o * h / 2, o, 0.016); k.feat(x, RUST, s, 0.0, 1, 0.16, 0.024, 1.0)
        return x, o
    x1, o1 = brace(a, 0.30, b, 1.10, 0.070, 0.060, e=(sawn(bev=0.006, slu=0.1), rot(0.05, 0.05, bev=0.010)), front=1.0)
    x2, o2 = brace(a, 1.62, c, 0.42, 0.062, 0.055, e=(rot(0.03, 0.05, bev=0.010), sawn(bev=0.006)), front=1.0)
    # 掉了一头的斜撑：上头还钉在 b 桩上，下头荡进水里
    s1 = k.spot(b, upto(b, 0.92), 0, 0) + [0.128, 0, 0.055]
    d = unit(np.array([0.30, -1.0, 0.06]))
    x3 = k.board([s1 - d * 0.20, s1 + d * 0.5, s1 + d * 1.42], unit(np.array([0.88, 0.24, 0.42])), 0.060, 0.050, ends=(sawn(bev=0.006), rot(0.10, 0.05, bev=0.010)), crack=1.9, soak=1.1, relief=0.0034, chip=0.014, round=0.008, tol=0.004)
    f = x3['nodes']['b'][3]; bolt(s1 + f * 0.025, f, 0.016); k.feat(x3, RUST, 0.20, 0, 1, 0.2, 0.024, 1.0); k.feat(x3, HOLE, x3['L'] - 0.34, 0.004, 1, 0, 0.011, 0)
    # 断了的横梁：架在 a 桩顶上（别横在桩腰里，横着就成十字了），拿绳子捆着，桩左边只露一小截；滑歪了，往右斜下去，一出头就折断了，另一截头朝下垂进水里，靠绳子连着。
    # 后头那根桩得矮一大截：跟这根一般高的话，正面看就成了两根柱子顶一根横梁
    m = k.spot(a, a['L'], 0, 0) + [0.02, 0.058, 0]
    u = unit(np.array([0.94, -0.33, 0.12]))
    # 横梁是拿斧子砍方的：面歪着，往右上让出一条来，逆光里就它最亮
    sq = dict(piece='_b', cols=3, crack=2.0, relief=0.0036, adze=0.0030, chip=0.016, round=0.010, wander=0.008, tol=0.0045)
    b1 = k.board([m - u * 0.42, m, m + u * 0.60], [0.30, 0.80, 0.45], [0.080, 0.084, 0.082], 0.160, ends=(rot(0.05, 0.05, bev=0.014), snap(0.30, 0.036, bev=0.004)), under=0.7, **sq)
    v = unit(np.array([0.42, -1.0, 0.10])); j = m + u * 0.60 + [0.03, -0.03, 0.05]
    b2 = k.board([j - v * 0.10, j + v * 0.9, j + v * 2.45], [0.80, 0.48, 0.35], [0.076, 0.082, 0.078], 0.152, ends=(snap(0.34, 0.036, bev=0.004), sawn(bev=0.012)), soak=1.0, **sq)
    R = 0.0135
    # 绳子斜着打叉：从横梁这一侧翻过去，兜住桩的另一侧
    up = unit(k.spot(a, a['L'], 0, 0) - k.spot(a, a['L'] - 0.3, 0, 0))
    for sg in (1, -1):                                                   # 绕的轴垂直于横梁和桩当中那个方向；照着横梁自己的方向绕，绳子就会甩到梁头外面去
        ax = np.cross(unit(u + up * sg), unit(np.cross(u, up)))
        w = lash(k, [a, b1, x2], k.spot(a, a['L'], 0, 0) + [0, -0.035, 0.01], ax, 3.2, 0.030, R, start=1.4 + 0.6 * sg, n=22)      # 斜撑的头也兜在里头
        k.rope(np.concatenate([[w[0] + [0, 0, -0.03]], w]), R, piece='_b', cols=6, tol=0.005)
    # 从捆的地方甩下来一截，兜着折断的那一段
    p0 = m + u * 0.36; q0 = j + v * 0.42
    w = lash(k, [b2], q0, v, 2.2, 0.030, R, start=0.4, n=18)
    w1 = lash(k, [b1], p0, u, 2.6, 0.030, R, start=2.4, n=18)
    w1 = w1[:len(w1) - 18 + int(np.argmin(w1[-18:, 1])) + 1]            # 从横梁底下松开往下走，别从断口里穿过去
    mid = (w1[-1] + w[0]) / 2 + [0.02, -0.07, 0.06]
    k.rope(np.concatenate([w1, [w1[-1] + [0.004, -0.030, 0.010], mid], w, [w[-1] + [0.02, -0.08, 0.02], w[-1] + [0.03, -0.30, 0.03]]]), R, piece='_b', cols=6, tol=0.005)
    return k
