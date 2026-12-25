"""台口两侧的黑木塔：铁花门、门头的雕花带、小阳台、双联尖窗、焰形山花、小尖塔，和一直顶到上头的大柱。只搭左边，右边照镜子。
先在墙面上画：横 s 米（往台里走），竖 z 米，朝外 o 米；再立到台上。墙差不多顺着人看过去的方向，两排线脚才都往画面当中收，和用户图上一样。
用法：tower.py          存 WORK/stage/塔.npz"""
import math, os, sys, numpy as np
import plan as p, kit as k
sys.path.append(os.path.join(p.HERE, '..', 'wind_gallery'))
import lace, walk
from kit import M, ss, unit, fbm, lathe, move, grid, plate
from walk import rod, beam, boxy
A = p.A; TAU = 2 * math.pi
E = unit(A(.094, 1)); N = A(E[1], -E[0]); AT = A(-9.28, 1.0)          # 沿墙、朝台心；门左边的墙脚
def stand(V): V = np.asarray(V, float); return np.stack([AT[0] + E[0] * V[..., 0] - N[0] * V[..., 1], AT[1] + E[1] * V[..., 0] - N[1] * V[..., 1], V[..., 2]], -1)          # (横, 往墙里, 高) → 台上
def wall(u, v, o=0.0):
    """图上一点 → 墙面上 (横, 高)。o：离墙面往外几米。"""
    q = (np.asarray(u, float) - p.W / 2) / p.F; d = (o + AT @ N + 16 * N[1]) / (q * N[0] + N[1]); X = np.stack([q * d, d - 16], -1); return (X - AT) @ E, p.TALL + (p.HORIZON - np.asarray(v, float)) * d / p.F


# ---------- 小零件：都摆在 (横, 往里, 高) 里，正面朝 −往里 ----------
class Kit:
    def __init__(s): s.m = {}
    def __getitem__(s, n): return s.m.setdefault(n, M())
def path(P, o=0.0): P = np.asarray(P, float); return np.c_[P[:, 0], np.full(len(P), -o) if np.ndim(o) == 0 else -np.asarray(o), P[:, 1]]
def sweep(P, prof, o=0.0, up=None):
    """沿墙面上的一条线 P (横, 高) 拖一道线脚 prof [(往左边多少, 往外多少)…]。左边：顺着线走的左手边。"""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); n = np.c_[-T[:, 1], T[:, 0]]; X = np.stack([np.c_[P[:, 0] + n[:, 0] * a, np.full(len(P), -(o + b)), P[:, 1] + n[:, 1] * a] for a, b in prof], 1); g = grid(X); V, F, _ = g.tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return M().add(V, F if f[:, 1].sum() < 0 else F[:, ::-1])
def cornice(a, b, z, prof, ends=True, o=0.0):
    """一道横着的线脚，从横 a 到 b。prof：[(往外, 高)…] 从下到上。两头也包过去。"""
    prof = np.asarray(prof, float); n = max(2, int((b - a) / .22) + 1); s = np.linspace(a, b, n); X = [np.c_[np.full(len(prof), a - 0 * prof[:, 0]) - prof[:, 0] * ends, 0 * prof[:, 0] + .02, z + prof[:, 1]]] if ends else []; X += [np.c_[np.where(ends, x + (-(prof[:, 0]) if i == 0 else prof[:, 0] if i == n - 1 else 0 * prof[:, 0]), x), -(o + prof[:, 0]), z + prof[:, 1]] for i, x in enumerate(s)]; X += [np.c_[np.full(len(prof), b) + prof[:, 0], 0 * prof[:, 0] + .02, z + prof[:, 1]]] if ends else []; V, F, _ = grid(np.array(X)).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return M().add(V, F if f[:, 1].sum() < 0 else F[:, ::-1])
def slab(a, b, z0, z1, o0, o1, e=.012): return k.block((a, -o1, z0), (b, -o0, z1), e)          # 倒了边的方块：往外 o0 到 o1
def arch(w, s0, top, x=0.0, n=15, turn=68):
    """一扇尖拱的边：(左边从脚往上, 右边从尖往下) 接成一条。w：半宽，s0：起弧多高，top：尖多高。"""
    L = lace.arc(x - w, s0, x, top, turn, n); return np.vstack([L, (L * [-1, 1] + [2 * x, 0])[::-1][1:]])
def door(w, s0, top, x, foot=0.0, n=15): a = arch(w, s0, top, x, n); return np.vstack([np.c_[np.full(5, x - w), np.linspace(foot, s0, 6)[:-1]], a, np.c_[np.full(5, x + w), np.linspace(s0, foot, 6)[1:]]])
def leaf(at, tip, w, bulge=.6, curl=.25):
    """一片卷叶：从 at 长到 tip，当中起一道棱，梢头往外翻。at、tip：(横, 往里, 高)。"""
    at, tip = A(*at), A(*tip); d = tip - at; L = np.linalg.norm(d); d /= L; out = A(0, -1, 0); s = unit(np.cross(d, out)); out = np.cross(s, d); t = np.linspace(0, 1, 7); h = w * A(.42, .82, 1, .98, .78, .46, .08); c = at + d * (L * (t - .22 * curl * np.maximum(t - .62, 0) / .38 * t))[:, None] + out * (L * (bulge * .30 * np.sin(np.pi * t * .8) + curl * t ** 4))[:, None]; X = np.stack([c - s * h[:, None] * .5, c - s * h[:, None] * .26 + out * w * .10, c + out * w * .20, c + s * h[:, None] * .26 + out * w * .10, c + s * h[:, None] * .5], 1); return grid(X)
def spire(x, o, z0, z1, r, knob=True, n=6, wax=0.0):
    """一支小尖塔：叠着的脚、鼓肚、一圈卷叶、收成针。"""
    h = z1 - z0; g = M(); q = [(1.0, 0), (1.25, .02), (1.25, .055), (.95, .075), (.86, .12), (.62, .30), (.50, .36), (.78, .385), (.78, .415), (.40, .44), (.30, .55), (.16, .78), (.03, 1.0)]; g.put(lathe([(a * r, z0 + b * h) for a, b in q], n, math.pi / n), move((x, -o, 0)))
    if knob:
        for i in range(n): a = TAU * i / n; g.put(leaf((0, 0, 0), (r * 1.1, -r * .1, h * .10), r * .9), lambda V, a=a: np.stack([x + V[..., 0] * math.cos(a) - V[..., 1] * math.sin(a), -o + V[..., 0] * math.sin(a) + V[..., 1] * math.cos(a), z0 + h * .385 + V[..., 2]], -1))
    return g
def ringed(x, o, prof, n=18): return lathe(prof, n), move((x, -o, 0))
def shaft(x, o, r, z0, z1, n=18, flutes=0, swell=.03):
    """柱身：两头略收，flutes：几道竖槽。"""
    z = np.linspace(z0, z1, max(3, int((z1 - z0) / .45) + 1)); t = (z - z0) / (z1 - z0); R = r * (1 + swell * np.sin(np.pi * t ** .8)); m = n if not flutes else flutes * 4; a = np.arange(m + 1) / m * TAU; q = 1 - (.055 * (.5 - .5 * np.cos(a * flutes)) ** .6 if flutes else 0 * a); return grid(np.stack([x + R[:, None] * q * np.cos(a), -o + R[:, None] * q * np.sin(a), np.broadcast_to(z[:, None], (len(z), m + 1))], -1)[:, ::-1])
def capital(x, o, z0, z1, r0, r1, wood, silver, n=8):
    """柱头：一只往外翻的花篮，两圈银叶，顶上一块八角的板。"""
    h = z1 - z0; wood.put(lathe([(r0 * 1.15, z0 - .05), (r0 * 1.32, z0 - .03), (r0 * 1.32, z0 + .01), (r0 * 1.05, z0 + .03), (r0 * 1.02, z0 + h * .35), (r0 * 1.12, z0 + h * .62), (r1 * .90, z0 + h * .80)], 14), move((x, -o, 0))); wood.put(lathe([(r1 * 1.0, z0 + h * .80), (r1 * 1.12, z0 + h * .84), (r1 * 1.12, z0 + h * .95), (r1 * 1.02, z1)], 8, math.pi / 8), move((x, -o, 0)))
    for j, (zz, L, q, w) in enumerate(((.04, .46, 1.04, .62), (.36, .46, 1.10, .58))):
        for i in range(n): a = TAU * (i + .5 * j) / n; c, s_ = math.cos(a), math.sin(a); silver.put(leaf((r0 * q, 0, 0), (r0 * q + (r1 - r0) * (.55 + .5 * j), 0, h * L), r0 * w * 1.25, .5, .5), lambda V, c=c, s_=s_, zz=zz: np.stack([x + V[..., 0] * c - V[..., 1] * s_, -o + V[..., 0] * s_ + V[..., 1] * c, z0 + h * zz + V[..., 2]], -1))
def footing(x, o, z0, z1, r, R, g, n=16): h = z1 - z0; g.put(lathe([(R * 1.0, z0), (R * 1.0, z0 + h * .16), (R * .92, z0 + h * .22), (R * 1.0, z0 + h * .34), (R * .98, z0 + h * .46), (r * 1.12, z0 + h * .54), (r * 1.10, z0 + h * .62), (r * 1.30, z0 + h * .70), (r * 1.28, z0 + h * .80), (r * 1.02, z0 + h * .90), (r, z1)], n), move((x, -o, 0)))
def plinth(x, o, z1, R, g): g.put(lathe([(R * 1.06, -.02), (R * 1.06, z1 * .30), (R, z1 * .36), (R, z1 * .90), (R * .93, z1)], 8, math.pi / 8), move((x, -o, 0)))
def scroll(P, r, w, o, g, m=6):
    """一条卷草：中线 P (横, 高)，粗 r，压扁一点贴在墙上。"""
    C = path(P, o); X = rod(C, r, m); V, F, K = X.tris(); V[:, 1] = -o + (V[:, 1] + o) * w; g.add(V, F)
def curl(x, z, R, turns=1.35, a0=0.0, hand=1, n=26): t = np.linspace(0, 1, n); a = a0 + hand * TAU * turns * t; r = R * (1 - .86 * t); return np.c_[x + r * np.cos(a), z + r * np.sin(a)]          # 一只涡卷，从外往里


# ---------- 门 ----------
DW, DS, DT, DX = .80, 2.15, 3.05, .81          # 半宽、起弧、尖、门当中在横着第几米
def leafs(g, iron, silver):
    """一扇铁花门（左边那扇，合页在 0，往右 .70 米）：框、竖条、尖顶的格、底下的斜格、上头的卷草、把手。都是薄的，正面朝外。"""
    w, t = DW, .035; O = arch(w, DS, DT, DX, 25); half = O[:25] - [DX - DW, 0]; I = half; bar = lambda P, r, m=6, o=0.0: iron.put(rod(path(P, o), r, m)); sq = lambda a, b, z0, z1: iron.put(slab(a, b, z0, z1, -.022, .022, .006))
    sq(.012, .062, .03, DS); sq(w - .052, w - .006, .03, DT - .06); sq(.03, w - .03, .03, .115); sq(.03, w - .03, DS - .035, DS + .030); sq(.05, w - .05, .905, .935); bar(I + [.030, -.02], .026)
    X = np.linspace(.062, w - .052, 7)[1:-1]
    for x in X: bar([(x, .1), (x, DS - .32)], .0105, 5)
    d = X[1] - X[0]
    for i, x in enumerate(np.r_[.062, X]):          # 竖条顶上：交叉的小尖拱
        for q in (1, -1): c = lace.arc(x if q > 0 else x + d, DS - .34, x + d * (1.5 if q > 0 else -.5), DS - .045, 66, 9); c = c[(c[:, 0] > .055) & (c[:, 0] < w - .045)]; len(c) > 2 and bar(c, .0095, 5)
    for q in range(-7, 9):          # 底下：斜着的格，当中一片尖叶
        for sgn in (1, -1): x = np.linspace(.062, w - .052, 9); z = .12 + sgn * (x - w / 2) * 1.5 + q * .155; ok = (z > .115) & (z < .62 + .26 * (1 - np.abs(x - w / 2) / (w / 2)) ** 1.3); len(x[ok]) > 1 and bar(np.c_[x, z][ok], .0082, 4)
    e = np.linspace(.062, w - .052, 13); bar(np.c_[e, .62 + .26 * (1 - np.abs(e - w / 2) / (w / 2)) ** 1.3], .013, 5); [bar(lace.drop((w / 2, .13), (w / 2, h), a, 0, 14), r, 5) for h, a, r in ((.80, .085, .013), (.62, .050, .010))]
    # 横档上头：从当中长上去的卷草
    for P, r in ((lace.sway(w - .05, DS + .04, .30, DS + .56, 12), .013), (curl(.235, DS + .25, .125, 1.4, 1.2, 1), .012), (np.vstack([[(.10, DS + .05)], curl(.40, DS + .20, .10, 1.2, 3.4, -1)]), .011), (lace.sway(w - .05, DS + .28, .46, DS + .70, 10), .011), (lace.sway(.10, DS + .05, .33, DS + .46, 10), .011), (lace.arc(w - .06, DS + .42, .50, DS + .74, 60, 8), .010), (curl(.555, DS + .50, .070, 1.2, 4.2, 1), .009)):
        c = np.asarray(P); lim = np.interp(c[:, 0], half[:, 0], half[:, 1]) - .03; c = c[(c[:, 1] < lim) & (c[:, 0] > .05)]; len(c) > 2 and bar(c, r, 5)
    silver.put(slab(w - .105, w - .060, .70, 1.08, .020, .034, .006)); silver.put(rod(path([(w - .083, .76), (w - .083, .80), (w - .083, .98), (w - .083, 1.02)], A(.03, .085, .085, .03)), .013, 6)); [silver.put(lathe([(.002, 0), (.022, .012), (.018, .03), (.002, .038)], 8), lambda V, z=z: np.stack([w - .083 + V[..., 0], -.034 - V[..., 2], z + V[..., 1]], -1)) for z in (.73, 1.05)]
    return g


def doorway(K):
    """门洞四周：一层套一层往里退的拱、贴着外圈的卷叶、门边的细柱、拱顶石、拱肩。"""
    w, g = DW, K['木']; o = door(w + .02, DS, DT + .02, DX)
    for off, prof in ((.0, [(-.0, -.34), (.0, -.10), (.02, -.075), (.045, -.075), (.055, -.09), (.055, -.03), (.085, .0), (.115, .0), (.13, -.02), (.13, .03), (.17, .062), (.215, .062), (.235, .035), (.235, .0)]),): g.put(sweep(door(w + .005, DS, DT + .005, DX, 0, 19), prof))
    O = door(w + .175, DS, DT + .22, DX, 0, 21); e, s = k.even(O, .115); T = unit(np.gradient(e, axis=0)); n = np.c_[-T[:, 1], T[:, 0]]
    for q, t, m in zip(e, T, n):
        if q[1] > DS - .1: K['银'].put(leaf((*(q - t * .03), 0), (*(q + t * .055 + m * .030), 0), .060, .7, .5), lambda V: V - [0, .062, 0])          # 外圈上一片接一片的银叶
    for x in (-.10, 2 * DX + .10): g.put(*ringed(x, .055, [(.055, 0), (.055, .16), (.040, .19), (.034, .24), (.034, DS - .20), (.046, DS - .18), (.034, DS - .15), (.055, DS - .02), (.062, DS + .03), (.04, DS + .05)], 10))
    # 拱顶石：一只往外卷的托，正面一片叶
    t = np.linspace(0, 1, 15); zz = 3.12 + .46 * t; oo = .06 + .07 * np.sin(np.pi * t) ** 1.2 + .13 * ss(.5, 1, t); X = np.stack([np.c_[DX + a * (.75 + .5 * t), -oo * c, zz] for a, c in ((-.068, .3), (-.068, .94), (-.048, 1.0), (-.024, .92), (0, 1.05), (.024, .92), (.048, 1.0), (.068, .94), (.068, .3))], 1); g.put(grid(X[:, ::-1])); [K['银'].put(rod(np.c_[DX + s * .070 * (.75 + .5 * t), -oo * .96, zz], .012, 5)) for s in (-1, 1)]; [K['银'].put(rod(np.c_[DX + s * (.055 + 0 * c[:, 0]), c - [oo[-1] - .075, 0]], .012, 5)) for s in (-1, 1) for c in [curl(0, 3.52, .062, 1.4, math.pi / 2, 1, 18)]]; [K['银'].put(leaf((DX, -.105 - .02 * j, 3.16 + .15 * j), (DX, -.15 - .05 * j, 3.33 + .15 * j), .085, .4, .3)) for j in (0, 1)]
    for s in (-1, 1):          # 拱肩：往里陷的三角
        x0, x1 = DX + s * .98, DX + s * .16; a = np.array([(x0, 2.42), (x0, 3.34), (x1, 3.34)]); c = lace.arc(DX - w - .26, DS + .15, DX - .12, 3.32, 60, 9); c = c if s < 0 else c * [-1, 1] + [2 * DX, 0]; P = np.vstack([[(x0, 3.33)], [(x1, 3.33)], c[::-1][1:-1], [(x0, 2.45)]]); P = np.vstack([P, P[:1]]); g.put(rod(path(P, .012), .016, 5)); m = P[:-1].mean(0); g.put(rod(path(m + (P - m) * .80, .010), .009, 4)); [scroll(curl(m[0] + s * a, m[1] + b, r, 1.3, q, -s, 18), .010, .8, .014, K['银']) for a, b, r, q in ((.08, .12, .10, 2.2), (.13, -.12, .06, 1.0))]; scroll(lace.sway(m[0] + s * .15, m[1] - .42, m[0] + s * .17, m[1] + .10, 8), .010, .8, .014, K['银'])


# ---------- 门头：雕花带、齿、阳台 ----------
def frieze(K):
    g, s = K['木'], K['银']; a, b = -.10, 1.92
    g.put(cornice(a, b, 3.36, [(.0, -.02), (.035, 0), (.035, .03), (.075, .055), (.105, .07), (.105, .10), (.06, .125), (.03, .15), (.0, .16)])); g.put(cornice(a, b, 4.12, [(.0, -.02), (.03, .0), (.05, .03), (.05, .055), (.12, .085), (.15, .10), (.15, .135), (.10, .155), (.05, .18), (.0, .19)])); g.put(cornice(a, b, 4.55, [(.0, -.02), (.05, .0), (.05, .02), (.13, .05), (.19, .065), (.19, .115), (.15, .13), (-.40, .135)]))
    P = np.array([(a + .08, 3.58), (b - .08, 3.58), (b - .08, 4.07), (a + .08, 4.07), (a + .08, 3.58)]); m = P[:4].mean(0)
    for q in range(4): c, d = P[q], P[q + 1]; g.put(rod(path([c, (c + d) / 2, d], .018), .022, 6)); g.put(rod(path([c + unit(m - c) * .06, (c + d) / 2 + (m - (c + d) / 2) * (.045 if q % 2 else .17), d + unit(m - d) * .06], .008), .010, 4))
    for i in range(17): x = a + .06 + i * (b - a - .12) / 16; g.put(slab(x - .030, x + .030, 4.36, 4.50, 0, .055, .010))
    # 当中一只菱形徽，缠着一条银带；两边各一枝往外卷的草
    c, z = DX + .03, 3.86; g.put(k.lathe([(.02, .12), (.10, .10), (.17, .045), (.20, 0)], 4), lambda V: np.stack([c + V[..., 0] * 1.05, -.02 - V[..., 2], z + V[..., 1] * 1.5], -1)); R = A((0, .32), (.12, .17), (.235, 0), (.12, -.16), (0, -.30), (-.12, -.16), (-.235, 0), (-.12, .17), (0, .32)); scroll(k.spline(R + [c, z], 5), .020, .8, .070, s)
    for t in (-1, 1): scroll(k.spline(A((c - t * .06, z + .36), (c + t * .10, z + .20), (c + t * .02, z + .04), (c - t * .10, z - .10), (c - t * .02, z - .25), (c + t * .07, z - .36)), 6), .013, .8, .118, s); scroll(curl(c + t * .10, z + .33, .055, 1.2, math.pi / 2 - t * 1.2, -t, 18), .010, .8, .075, s); scroll(curl(c + t * .09, z - .31, .050, 1.2, -math.pi / 2 + t * 1.2, t, 18), .010, .8, .075, s)
    for t in (-1, 1):
        for P_, r in ((k.spline(A((.25, -.10), (.34, .06), (.46, .04), (.56, -.10), (.70, -.04), (.86, .08)), 7), .017), (curl(.42, -.06, .105, 1.3, 1.6, -1), .012), (curl(.60, .08, .105, 1.3, -1.2, 1), .012), (curl(.78, -.09, .075, 1.2, 1.9, -1), .010)): scroll(P_ * [t, 1] + [c, z - .02], r, .75, .022, s)
        for x, h, dx, dz, w in ((.30, .04, -.02, .15, .10), (.42, .06, .07, .11, .10), (.50, -.02, -.03, -.15, .10), (.56, -.10, .10, -.06, .09), (.66, -.05, .02, .16, .11), (.80, .04, .06, .12, .09), (.84, .06, .07, -.09, .09)): s.put(leaf((c + t * x, -.02, z + h - .02), (c + t * (x + dx), -.035, z + h + dz - .02), w, .5, .4))
def balcony(K):
    g = K['木']; a, b = -.10, 1.80; o = .13
    g.put(cornice(a, b, 5.02, [(.0, -.03), (.03, -.02), (.045, .0), (.045, .03), (.02, .05), (-.06, .05), (-.085, .03), (-.085, .0), (-.06, -.03)], False, o - .02))
    for i in range(21): x = a + .06 + i * (b - a - .12) / 20; g.put(lathe([(.020, 4.67), (.020, 4.70), (.013, 4.72), (.024, 4.80), (.021, 4.84), (.011, 4.90), (.018, 4.95), (.018, 5.0)], 6), move((x, -o, 0)))
    for x in (a, b): g.put(slab(x - .05, x + .05, 4.66, 5.10, o - .05, o + .05)); g.put(lathe([(.05, 5.10), (.055, 5.13), (.03, 5.15), (.042, 5.19), (.004, 5.30)], 8), move((x, -o, 0)))


# ---------- 双联窗和山花 ----------
BACK = .10
def windows(K):
    """比门面退十厘米的一面墙：两扇尖窗，窗里各一根细梃、一朵三瓣；上头一道焰形山花，花心镂空，当中全是流着走的石花。"""
    g = K['木']; f = lambda P, o: path(P, o - BACK); X, w, s0, top = (.40, 1.28), .315, 5.86, 6.52
    L = lambda t: k.spline(A((.84 + t * .92, 6.34), (.84 + t * .74, 6.52), (.84 + t * .47, 6.86), (.84 + t * .24, 7.26), (.84 + t * .09, 7.64), (.84 + t * .035, 7.90)), 5)          # 山花的焰形边
    H = [door(w, s0, top, x, 4.70, 11) for x in X]; O = np.vstack([[(-.10, 4.55), (1.90, 4.55), (1.90, 6.34)], L(1)[:-1], L(-1)[::-1][1:], [(-.10, 6.34)]]); e = lambda t: np.array([(.84 + t * a, z) for a, z in ((.0, 7.52), (.13, 7.24), (.31, 6.90), (.45, 6.70), (.32, 6.66), (.16, 6.46), (.0, 6.16))]); T = np.vstack([k.spline(e(1), 4), k.spline(e(-1), 4)[::-1][1:-1]])
    g.put(plate(O, [*H, T], .22, area=.03), lambda V: V + [0, BACK, 0])
    for h, x in zip(H, X):
        for off, o, r in ((.025, .012, .024), (.075, .055, .032), (.13, .035, .022)): g.put(rod(f(door(w + off, s0, top + off * 1.35, x, 4.70, 11), o), r, 6))
        q = lambda P, r, m=5: g.put(rod(f(P, -.10), r, m)); q(lace.stem(x, 4.7, s0 + .02, 4), .020, 6)
        for t in (-1, 1): q(lace.arc(x + t * w, s0 - .16, x + t * w / 2, s0 + .17, 70, 8), .015); q(lace.arc(x, s0 - .16, x + t * w / 2, s0 + .17, 70, 8), .015)
        [q(c, .012, 4) for c in lace.foils(x, s0 + .31, .135, 3, math.pi / 2)]; q(lace.ring(x, s0 + .31, .145, 18), .014); [q([(x - w, z), (x + w, z)], .008, 4) for z in (5.05, 5.40)]
    for t in (-1, 1):          # 山花的边：四股并着走，外头一片片往外卷的叶
        c = L(t); D = unit(np.gradient(c, axis=0)); m = np.c_[-D[:, 1], D[:, 0]] * -t
        for q, o, r in ((0, .11, .044), (.075, .06, .028), (-.075, .06, .030), (.13, .02, .018)): g.put(rod(f(c + m * q, o), np.linspace(r, r * .6, len(c)), 6))
        for q in k.even(c, .20)[0][1:-2]: i = np.argmin(np.hypot(*(c - q).T)); d = -m[i]; v = c[i] + d * .04; g.put(leaf((*v, 0), (*(v + unit(d + D[i] * .8) * .16), 0), .10, .5, .6), lambda V: V + [0, BACK - .13, 0])
        for P_, r in ((lace.sway(.84 + t * .10, 6.30, .84 + t * .02, 7.50, 14), .020), (lace.sway(.84 + t * .20, 6.50, .84 + t * .05, 7.30, 12), .017), (lace.sway(.84 + t * .42, 6.70, .84 + t * .10, 7.02, 10), .017), (lace.sway(.84 + t * .02, 6.22, .84 + t * .30, 6.88, 12), .018), (lace.drop((.84 + t * .20, 6.62), (.84 + t * .24, 6.98), .07), .013), (lace.drop((.84 + t * .06, 6.86), (.84 + t * .10, 7.20), .05), .012)): g.put(rod(f(P_, -.03), r, 6))
    g.put(rod(f(lace.stem(.84, 4.6, 6.20, 6), .04), .050, 8)); g.put(lathe([(.05, 6.18), (.085, 6.22), (.085, 6.28), (.04, 6.32), (.006, 6.44)], 8), move((.84, BACK - .04, 0)))
    g.put(slab(.84 - .10, .84 + .10, 7.80, 7.86, -.12, .02)); g.put(slab(.84 - .13, .84 + .13, 7.86, 7.93, -.14, .05)); g.put(slab(.84 - .085, .84 + .085, 7.93, 8.0, -.12, .01)); g.put(spire(.84, -BACK + .04, 7.98, 8.82, .085))
    K['暗'].put(grid(np.array([[(x, .95, z) for x in np.linspace(-.6, 2.3, 4)] for z in np.linspace(4.4, 9.5, 5)])[:, ::-1]))          # 窗后头黑的


def pin(g, x, o, z0, z1, z2, w):
    """一根扶壁顶着一支小尖塔：身子、两道箍、四面小山花、塔。"""
    B = -.32; q = lambda e, a, b: g.put(slab(x - w * e, x + w * e, a, b, B, o + w * e)); q(.50, z0, z1 - .34); q(.72, z1 - .35, z1 - .28); q(.42, z1 - .28, z1 - .05); q(.66, z1 - .07, z1); q(.70, z0 + (z1 - z0) * .42, z0 + (z1 - z0) * .42 + .07)
    for t in (-1, 1): g.put(rod(np.array([(x + t * w * .30, -(o + w * .5 + .004), z0 + .15), (x + t * w * .30, -(o + w * .5 + .004), z0 + (z1 - z0) * .38)]), .008, 4)); g.put(rod(np.c_[lace.arc(x + t * w * .62, z1, x, z1 + w * 1.7, 40, 6)[:, 0], np.full(6, -(o + w * .55)), lace.arc(x + t * w * .62, z1, x, z1 + w * 1.7, 40, 6)[:, 1]], .012, 5))
    g.put(spire(x, o, z1, z2, w * .42))
def posts(K):
    g = K['木']; pin(g, -.20, .04, 4.6, 6.90, 8.10, .16); pin(g, 1.62, .04, 4.6, 7.16, 8.34, .125); pin(g, .16, -.30, 4.6, 7.0, 8.32, .085); pin(g, 1.50, -.30, 4.6, 6.95, 7.95, .07)


# ---------- 柱 ----------
def pane(K, x0, x1, z0, z1, o):
    """一块嵌板：框，和框里一枝对称的银花格。"""
    P = np.array([(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]); [K['木'].put(rod(path([a, b], o), .020, 6)) for a, b in zip(P[:-1], P[1:])]; m, w = (x0 + x1) / 2, (x1 - x0) / 2 - .03; h = (z1 - z0) / 3
    for i in range(3):
        z = z0 + h * i
        for t in (-1, 1): [K['银'].put(rod(path(np.asarray(c), o - .012), r, 4)) for c, r in ((lace.sway(m - t * w, z, m + t * w * .1, z + h * .98, 10), .010), (lace.sway(m + t * w * .1, z, m + t * w, z + h * .98, 10), .009), (curl(m + t * w * .52, z + h * .44, w * .30, 1.15, 1.6, t, 16), .008))]
def columns(K):
    g, s = K['木'], K['银']
    # 门左边那根
    x, o = -.62, .20; plinth(x, o, .30, .155, g); footing(x, o, .29, .60, .093, .145, g); g.put(shaft(x, o, .093, .58, 3.06, 16, 8)); capital(x, o, 3.05, 3.42, .093, .165, g, s); wrap(x, o, .100, .70, 1.75, s); g.put(slab(x - .19, x + .19, 3.42, 3.55, -.22, o + .19)); g.put(slab(x - .145, x + .145, 3.55, 4.12, -.22, o + .145)); q = [(-.095, 3.62), (.095, 3.62), (.095, 4.05), (-.095, 4.05), (-.095, 3.62)]; [g.put(rod(np.array([(x + a, -(o + .148), z0), (x + b, -(o + .148), z1)]), .010, 4)) for (a, z0), (b, z1) in zip(q[:-1], q[1:])]; g.put(slab(x - .20, x + .20, 4.12, 4.26, -.22, o + .20)); g.put(slab(x - .135, x + .135, 4.26, 4.52, -.22, o + .135)); g.put(slab(x - .21, x + .21, 4.52, 4.68, -.22, o + .21)); g.put(slab(x - .125, x + .125, 4.68, 6.72, -.22, o + .12)); g.put(slab(x - .18, x + .18, 6.72, 6.86, -.22, o + .18))
    g.put(slab(-1.10, .02, 2.2, 6.70, -.34, -.02))          # 柱子身后的墙
    g.put(lathe([(.10, 6.84), (.10, 6.90), (.125, 6.93), (.095, 6.98), (.11, 7.02), (.08, 7.08)], 12), move((x, -o, 0))); g.put(shaft(x, o, .078, 7.06, 8.44, 12)); capital(x, o, 8.44, 8.92, .078, .17, g, s, 7); [g.put(rod(k.spline(A((x, -o, 8.9), (x + .12 * q, -o - .1, 9.7), (x + .5 * q, -o - .15, 10.5), (x + 1.1 * q, -o - .15, 11.2)), 5), .05, 6)) for q in (-1, .4, 1)]
    # 最靠外的一根粗的
    x, o = -1.42, .30; plinth(x, o, .46, .32, g); footing(x, o, .45, .98, .148, .30, g, 20); g.put(shaft(x, o, .148, .96, 3.10, 20, 10)); wrap(x, o, .158, 1.05, 3.0, s, 2.2, 1.2); capital(x, o, 3.09, 3.66, .148, .25, g, s, 9); g.put(lathe([(.22, 3.64), (.27, 3.68), (.27, 3.76), (.31, 3.84), (.35, 3.90), (.35, 3.98), (.31, 4.04), (.27, 4.10), (.25, 4.16)], 24), move((x, -o, 0)))
    g.put(slab(-2.3, -1.02, 4.14, 4.36, -.3, .30)); g.put(slab(-2.26, -1.08, 4.36, 6.30, -.3, .24)); g.put(slab(-2.32, -1.0, 6.30, 6.44, -.3, .34)); g.put(slab(-2.28, -1.04, 6.44, 6.75, -.3, .26)); g.put(slab(-2.35, -.96, 6.75, 6.92, -.3, .38)); pane(K, -1.62, -1.14, 4.50, 6.16, .245); pane(K, -2.18, -1.70, 4.50, 6.16, .245)
    x, o = -1.50, .18; g.put(lathe([(.21, 6.90), (.21, 7.0), (.24, 7.05), (.20, 7.12), (.22, 7.18), (.165, 7.26)], 20), move((x, -o, 0))); g.put(shaft(x, o, .16, 7.25, 12.2, 20, 10)); [g.put(shaft(x + a, b, .055, 6.9, 12.2, 9)) for a, b in ((.25, .05), (-.25, .05))]
    # 门右边的大柱：底下两根并着，上头一根粗的
    x, o = 1.76, .26; x1 = 2.13; g.put(lathe([(.30, -.02), (.30, .09), (.28, .11), (.28, .24), (.26, .26)], 8, math.pi / 8), lambda V: V * [1.55, 1.05, 1] + [x + .18, -o, 0]); footing(x, o, .25, .54, .148, .235, g, 20); footing(x1, o + .02, .25, .52, .068, .115, g, 14); g.put(shaft(x, o, .148, .52, 3.02, 20, 10)); g.put(shaft(x1, o + .02, .068, .50, 3.02, 12)); wrap(x1, o + .02, .074, .8, 2.8, s, 2.6, .8); capital(x, o, 3.0, 3.38, .148, .225, g, s, 9); capital(x1, o + .02, 3.0, 3.38, .068, .135, g, s, 7)
    xc = x + .13; block = lambda z0, z1, q, e=.0: g.put(lathe([(q, z0), (q + e, z0 + .02), (q + e, z1 - .02), (q, z1)], 8, math.pi / 8), lambda V: V * [1.35, 1, 1] + [xc, -o - .01, 0])
    block(3.38, 3.43, .25, .02); block(3.43, 3.53, .30, .02); block(3.53, 4.22, .235); block(4.22, 4.30, .26, .02); block(4.30, 4.42, .31, .02); block(4.42, 4.50, .26, .0)
    R = .235 * math.cos(math.pi / 8)
    for m in np.arange(8) * TAU / 8:          # 当中那截墩子，每面一框
        c = lambda b, z, q=1.012: (xc + 1.35 * R * q * (math.cos(m) - math.sin(m) * b), -o - .01 + R * q * (math.sin(m) + math.cos(m) * b), z); q = [c(-.29, 3.62), c(.29, 3.62), c(.29, 4.12), c(-.29, 4.12), c(-.29, 3.62)]; [g.put(rod(np.array([a_, b_]), .010, 4)) for a_, b_ in zip(q[:-1], q[1:])]
    x = 1.85; g.put(lathe([(.30, 4.48), (.27, 4.52), (.24, 4.66), (.262, 4.70), (.262, 4.76), (.225, 4.80), (.214, 4.92)], 24), move((x, -o, 0))); g.put(shaft(x, o, .212, 4.90, 8.72, 24, 12, .02)); g.put(lathe([(.213, 8.66), (.245, 8.70), (.245, 8.77), (.215, 8.80), (.215, 8.85), (.26, 8.90), (.275, 8.96), (.24, 9.0)], 24), move((x, -o, 0))); g.put(shaft(x, o - .02, .185, 9.0, 13.5, 20, 10))
    x2, o2 = 2.20, o + .06; g.put(shaft(x2, o2, .055, 4.45, 8.9, 10)); [g.put(lathe([(.055, z), (.08, z + .02), (.08, z + .06), (.055, z + .09), (.09, z + .16), (.055, z + .30), (.075, z + .33), (.055, z + .36)], 12), move((x2, -o2, 0))) for z in (6.2, 6.62, 7.04)]; g.put(lathe([(.055, 8.55), (.095, 8.62), (.105, 8.74), (.125, 8.86), (.06, 8.92)], 12), move((x2, -o2, 0)))
    K['银'].put(foliage(1.93, o + .02))
def wrap(x, o, r, z0, z1, g, turns=1.3, w=1.0):
    """绕着柱身往上爬的一条银带，隔一截长一片叶。"""
    n = int(turns * 22); t = np.linspace(0, 1, n); a = -TAU * turns * t - 1.2; C = np.c_[x + (r + .004) * np.cos(a), -o + (r + .004) * np.sin(a), z0 + (z1 - z0) * t]; g.put(rod(C, .015 * w * (1 - .4 * np.abs(2 * t - 1) ** 3), 5))
    for i in range(2, n - 2, 3): e = 1 if i % 2 else -1; b = a[i] - .62; g.put(leaf(C[i], (x + (r + .025) * math.cos(b), -o + (r + .025) * math.sin(b), C[i, 2] + (.10 if e > 0 else -.05)), .085 * w, .4, .6))
def foliage(x, o):
    """大柱顶上那一团银：几股往上卷的叶裹着柱身。"""
    g = M(); G = k.rng(5)
    for j in range(5):
        for i in range(9): a = TAU * (i + .5 * (j % 2)) / 9 + G.uniform(-.1, .1); r = .20 + .015 * j; z = 9.05 + .36 * j + G.uniform(-.05, .05); L = G.uniform(.30, .46); g.put(leaf((x + r * math.cos(a), -o + r * math.sin(a), z), (x + (r + .13) * math.cos(a + .18), -o + (r + .13) * math.sin(a + .18), z + L), G.uniform(.13, .18), .5, .55))
    for q in range(3): a = np.linspace(0, TAU * .9, 30) + q * 2.1; z = np.linspace(9.05, 10.9, 30); g.put(rod(np.c_[x + (.235 + .02 * np.sin(z * 6)) * np.cos(a), -o + (.235 + .02 * np.sin(z * 6)) * np.sin(a), z], .020, 6))
    return g


# ---------- 从大柱上撒出去的拱肋 ----------
RIBS = [(18.95, .115, [(153, 200), (154, 173), (160, 150), (169, 123), (185, 96), (208, 75), (231, 60), (256, 46), (277, 35), (308, 21), (338, 6), (368, -10), (400, -28)]), (19.05, .085, [(152, 186), (154, 163), (163, 135), (173, 108), (183, 83), (192, 58), (204, 35), (217, 17), (231, 8.7), (248, 6.7), (263, 15), (276, 32)]), (19.10, .060, [(152, 150), (158, 115), (167, 81), (173, 38), (177, 6), (182, -30)]), (19.15, .055, [(246, -26), (258, 2), (277, 33)]), (19.15, .050, [(188, 68), (210, 63), (238, 56), (262, 44)]), (19.2, .055, [(277, 34), (290, 8), (300, -26)]), (19.12, .045, [(154, 128), (150, 80), (147, 30), (146, -20)])]
def fan(K):
    """每根是并着走的三四股，往上越分越细。"""
    for d, r, P in RIBS:
        C = p.at(*np.array(P, float).T, d); C = k.spline(C, 5); T = unit(np.gradient(C, axis=0)); a = unit(np.cross(T, A(0, 1, 0))); b = np.cross(T, a); t = np.linspace(1, .62, len(C))[:, None]
        for u, v, q in ((0, -.55, .62), (-.72, .1, .42), (.72, .1, .42), (0, .5, .5)): K['肋'].put(rod(C + (a * u + b * v) * r * t, r * q * t[:, 0], 6))
    for u, v, d, r in ((277, 34, 19.0, .16), (188, 90, 19.0, .10), (154, 170, 19.0, .13)):
        c = p.at(u, v, d)
        for i in range(7): a = TAU * i / 7; K['肋银'].put(leaf((0, 0, 0), (r * 1.2 * math.cos(a), -.04, r * 1.2 * math.sin(a)), r * .75, .4, .4), lambda V, c=c: V + c - [0, .10, 0])


def build():
    """{名: 网格}，都在左边；门扇的原点在合页上。"""
    K = Kit(); g = K['木']; g.put(plate([(-2.3, 0), (2.02, 0), (2.02, 4.62), (-2.3, 4.62)], [door(DW + .01, DS, DT + .01, DX)], .34, area=.05)); doorway(K); frieze(K); balcony(K); windows(K); posts(K); columns(K); fan(K); iron, silver = M(), M(); leafs(None, iron, silver)
    back = M(); back.put(grid(np.array([[(x, y, z) for x, y in ((-.05, .34), (-.05, 2.6), (1.67, 2.6), (1.67, .34))] for z in (0, .8, 1.6, 2.4, 3.4)])))          # 门里头的过道
    back.put(grid(np.array([[(x, y, 3.4) for x in (-.05, .8, 1.67)] for y in (.34, 1.4, 2.6)]))); back.put(grid(np.array([[(x, y, .0) for x in (-.05, .8, 1.67)] for y in (2.6, 1.4, .34)])))
    o = {f'塔_{n}': (m if n in ('肋', '肋银') else M().put(m, stand)) for n, m in K.m.items()}; o['塔_过道'] = M().put(back, stand)
    return o, (iron, silver)


HINGE = ((DX - DW, 1), (DX + DW, -1))          # 两扇门的合页在横着第几米；第二扇照镜子
def both(side):
    """一边塔的全部：{名: 网格}，和门扇 {名: (网格, 合页在哪, 往哪边开)}。side：'左' 或 '右'。"""
    o, (iron, silver) = build(); m = 1 if side == '左' else -1; flip = lambda V: np.asarray(V, float) * [m, 1, 1]; parts = {f'{n}_{side}': M().put(g, flip) for n, g in o.items()}; doors = {}
    for j, (h, t) in enumerate(HINGE):
        at = flip(stand(A(h, .13, 0)))
        for q, g in (('铁', iron), ('银', silver)): L = M().put(g, lambda V, t=t: stand(np.asarray(V) * [t, 1, 1] + [h, .13, 0])); doors[f'门_{side}{"外里"[j]}_{q}'] = (M().put(L, lambda V: flip(V) - at), at, t * m)
    return parts, doors


if __name__ == '__main__':
    os.makedirs(f'{p.WORK}/stage', exist_ok=True); o = {}
    for s in '左右': P, D = both(s); o.update(P); o.update({n: M().put(g, lambda V, a=a: V + a) for n, (g, a, _) in D.items()})
    k.save(f'{p.WORK}/stage/塔.npz', {n: g for n, g in o.items() if len(g)})
