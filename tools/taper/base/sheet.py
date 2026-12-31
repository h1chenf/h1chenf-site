# -*- coding: utf-8 -*-
"""一段一段的底图：上头侧面，下头俯视，再下头是每块地能动什么、不能动什么。  python sheet.py 真画面文件夹 出图文件夹 过程文件夹"""
import sys, json, glob, html
import numpy as np, contourpy
from kit import *
from plots import *
import plots as D

S = 46; ML, MR = 150, 60
GROUND = None                                                                            # now.py 量的地：行 z = 4 … -60，列 x = -60 … 211，一米一格
TOP = lambda z: 3.737 + .12011 * (29.73 - z)                                             # 平时镜头：离脚这么高的地方就出画面顶了
NOWHERE = "游戏里还没动"
SHEETS = [("1", "出城门洞到修锁铺", -57.5, 13.5, "low", (-3.4, 12.2), (-17.5, 3.0)), ("2", "寄居巷到磨刀匠", 11.5, 64.5, "low", (-3.4, 13.0), (-30.5, 3.0)),
          ("3", "村街、寨门、崖边路", 62.5, 118.5, "low", (-3.4, 14.0), (-30.5, 3.0)), ("4", "崖脚", 107.5, 155.5, "low", (-4.2, 9.4), (-17.5, 3.0)),
          ("5", "残亭", 150.0, 198.5, "low", (-4.2, 8.8), (-17.5, 3.0)), ("6", "晒坪和风雨廊桥，在街后头 25 米的高处", 5.5, 93.0, "up", (1.6, 17.8), (-31.5, -17.5))]
FILL = {"房": "#dcdfe1", "洞": "#cfd3d6", "阶": "#e6e3d8", "件": "#c3c8cb", "墙": "#c3c8cb", "桥": "#e2e0d8", "石": "#cdd0d1", "灯": "none"}
# 名字放哪：(左右挪几米, 离地几米)；不写就放在方块当中
LABEL = {2: (0, 3.5), 4: (0, 7.4), 9: (0, 5.2), 10: (0, 3.5), 14: (0, 4.9), 16: (0, 4.7), 17: (1.2, 3.1), 18: (0, 7.0), 19: (0, 5.0), 20: (.2, 5.4), 21: (0, 3.6), 22: (-.3, 5.8), 23: (0, 4.5), 24: (.3, 6.4), 25: (0, 5.0),
         26: (0, 5.7), 27: (0, 4.4), 29: (-6.0, 5.5), 30: (-9.0, 6.4), 31: (0, 2.4), 32: (.6, 6.6)}
TOPAT = {"1": -31.6, "2": 22.4, "3": 98.0, "4": 118.0, "5": 150.6, "6": 16.4}                      # “画面顶”三个字写在哪


def man(s, x, y, k, face=1, c=INK):
    """一个 1.75 米高的人，k = 一米几个像素。"""
    f = lambda pts: [(x + face * a * k, y - b * k) for a, b in pts]
    s.dot(x + face * .02 * k, y - 1.62 * k, .125 * k, c)
    s.line(f([(-.13, .80), (-.20, 1.12), (-.17, 1.44), (-.05, 1.52), (.09, 1.50), (.19, 1.40), (.20, 1.10), (.15, .80), (.24, .04), (.33, 0), (.10, 0), (.03, .70), (-.08, .70), (-.16, .06), (-.08, 0), (-.30, 0), (-.27, .10)]), c, .5, close=True, fill=c)
    s.line(f([(.12, .82), (.62, .26)]), c, max(.035 * k, 1.2), cap="round")


def lamp(s, x, y, r=11):
    s.dot(x, y, r * 2.1, LAMP + "33"); s.dot(x, y, r, LAMP); s.dot(x, y, r * .45, "#ffe9c4")


def stepped(line, tread=.30):
    """陡的那几截画成台阶。"""
    o = []
    for (a, p), (b, q) in zip(line, line[1:]):
        if abs(q - p) / (b - a) > .4:
            n = max(round((b - a) / tread), 1)
            for i in range(n): x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; y0, y1 = p + (q - p) * i / n, p + (q - p) * (i + 1) / n; o += [(x0, max(y0, y1)), (x1, max(y0, y1))] if q > p else [(x0, y0), (x1, y0), (x1, y1)]
        else: o += [(a, p), (b, q)]
    return o


def size(p):
    if p["kind"] == "灯": return "灯架高 %.1f" % p["h"]
    if p["kind"] == "洞": return "洞口宽 11.5 高 8.3，石拱门净高 3.4"
    if p["n"] == 9 or p["n"] == 14: return "净宽 2.3，升 %.1f" % p["h"]
    if p["n"] == 20: return "左右 4.8，下 3.2"
    return "宽 %.1f 深 %.1f 高 %.1f" % (p["x1"] - p["x0"], p["d"], p["h"])


def ridge(s, X, Y, w=1.8):
    """山后头那三层，往雾里退。先画，别的压在上头。"""
    for (_, pts), f in zip(D.BEHIND[::-1], ("#eff0ee", "#e8eaea", "#dfe2e3")): s.line([(X(x), Y(y)) for x, y in pts], "#a9aeb0", w, close=True, fill=f)


def hill(s, X, Y, w=3.0, words=True):
    """出城门洞，正面看：山崖上一个大洞，洞口里横一道石墙，一个石拱门，光从门里斜着铺到路上。"""
    g = D.SUN; P2 = lambda pts: [(X(x), Y(y)) for x, y in pts]; path = lambda pts: "M" + " L".join("%.1f,%.1f" % q for q in P2(pts)) + " Z"
    s.line(P2(D.HOLE), "none", 0, close=True, fill="#a9aeb1"); (a, _), (b, _) = D.gate(g["wa"], 0), D.gate(g["wb"], 0)
    s.rect(X(a), Y(0), X(b), Y(g["wall"]), INK, w * .8, "#e4e6e6")
    q = [(D.gate(u, 0)[0], v) for u, v in D.arch()]; s.line(P2(q), "none", 0, close=True, fill="#ffffff"); s.line(P2(q), LAMP, w * 1.2)
    s.raw('<path d="%s %s" fill="#c9ccce" fill-rule="evenodd" stroke="%s" stroke-width="%.1f"/>' % (path(D.CLIFF), path(D.HOLE), INK, w))
    if words:
        s.text(X(g["ax"]), Y(1.25), "晴天", 30, LAMP, w=700); s.text(X(-55.6), Y(5.6), "山", 30, SOFT, w=700); s.text(X(-37.1), Y(1.25), "他从山前头走 7 米半", 22, INK); s.text(X(-37.1), Y(.65), "这一条别做成死黑", 22, INK)
        x = X(g["stop"]); s.text(x + 14, Y(3.55), "他走到 x %s 停" % g["stop"], 24, RED, "start", 700, halo="#c9ccce")


def glow(s, X, Y, w=9):
    """路面上被晴天照亮的那一截。"""
    g = D.SUN; q = D.light(); s.line([(X(q[3][0]), Y(0) + w * .4), (X(g["line"]), Y(0) + w * .4)], LAMP, w)


def side(s, xa, xb, line, ya, yb, top, no):
    """侧面。top = 这一栏的上沿。"""
    X = lambda x: ML + (x - xa) * S; Y = lambda y: top + (yb - y) * S; road = LOW if line == "low" else UP; hy = lambda x: height(x, road); bot = Y(ya); clip = "c%d" % top
    s.defs.append('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (clip, X(xa), top, (xb - xa) * S, bot - top)); s.raw('<g clip-path="url(#%s)">' % clip)
    s.rect(X(xa), top, X(xb), bot, "none", 0, "#faf9f4")
    for x in range(int(np.ceil(xa / 5)) * 5, int(xb) + 1, 5): s.line([(X(x), top), (X(x), bot)], "#dedcd3", 1.4)
    for y in range(int(np.ceil(ya / 2)) * 2, int(yb) + 1, 2): s.line([(X(xa), Y(y)), (X(xb), Y(y))], "#dedcd3", 1.4)
    mine = [p for p in P if p["line"] == line and p["x1"] > xa and p["x0"] < xb]
    if line == "low":                                                                                  # 后头高处那条路，淡淡画一层
        u = [(x, y) for x, y in UP ]; s.line([(X(x), Y(y)) for x, y in u], "#a9aeb0", 3, "14 8")
        for p in P:
            if p["line"] == "up" and p["n"] in (29, 30): s.rect(X(p["x0"]), Y(p["y"]), X(p["x1"]), Y(p["y"] + p["h"]), "#b4b8b9", 1.8, "#eef0ef", "9 7")
        for a, b, t in ((16, 43.6, "后头高处是晒坪，台面高 6.0，在 z -25"), (45.4, 89.4, "后头高处是风雨廊桥，桥面高 7.2，在 z -25")):
            a, b = max(a, xa), min(b, xb)
            if b - a > 12: s.text(X((a + b) / 2), Y(9.72 if a < 45 else 11.75), t, 24, SOFT)
    band = [(x, hy(x)) for x in np.unique(np.r_[xa, xb, [q for q, _ in road if xa < q < xb]])]
    if line == "up": band = [q for q in band if 15.7 <= q[0] <= 91] + ([] if xb < 91 else [(91, 7.2)])
    s.line([(X(x), Y(y)) for x, y in band] + [(X(x), Y(y + 2.2)) for x, y in band[::-1]], "none", 0, close=True, fill="url(#pale)")
    if line == "low" and xa < -34: ridge(s, X, Y)
    for p in sorted(mine, key=lambda p: p["z"]):
        a, b, y0, h, n = p["x0"], p["x1"], p["y"], p["h"], p["n"]; f = FILL[p["kind"]]; far = p["z"] < -6.5 and line == "low"
        if n == 1: continue
        if p["kind"] == "阶" and not p.get("slope"):
            s.rect(X(a), Y(y0), X(b), Y(y0 + h), INK, 2.4, f); [s.line([(X(a + .26), Y(y0 + h * i / 17)), (X(b - .26), Y(y0 + h * i / 17))], "#a8a698", 2) for i in range(1, 17)]
        elif n == 20: pass
        elif n == 17: s.line([(X(a), Y(y0 + h)), (X(b), Y(y0 + h))], INK, 3); [s.line([(X(x), Y(y0)), (X(x), Y(y0 + h))], INK, 3) for x in np.linspace(a, b, 8)]
        elif n == 18: s.rect(X(a), Y(y0), X(b), Y(y0 + h), INK, 2.2, "none", "10 7"); s.line([(X(94.6), Y(y0)), (X(94.6), Y(y0 + 5.2))], INK, 7)
        elif n == 26:
            s.rect(X(a), Y(y0), X(b), Y(y0 + h), INK, 2.2, "none", "10 7"); s.line([(X(a), Y(y0 + 3.7)), (X(b), Y(y0 + 3.7)), (X(171.2), Y(y0 + 6.8))], INK, 2.6, close=True, fill="#8d9397")
            for x in (166.6, 170.3, 174.0): s.rect(X(x - .13), Y(y0), X(x + .13), Y(y0 + 3.7), INK, 2, "#c3c8cb")
        elif n == 27: s.line([(X(x), Y(y0 + y)) for x, y in ((186.1, 0), (186.3, 1.9), (187.4, 2.1), (187.6, 4.0), (189.4, 4.4), (190.2, 5.6), (193, 6.0), (194.4, 7.2), (196.5, 6.6), (196.5, 0))], INK, 2.4, close=True, fill=f)
        elif p["kind"] == "灯":
            q = next(l for l in D.LAMPS if a - .5 < l[1] < b + 1); m = q[1] - .5; s.line([(X(m), Y(y0)), (X(m), Y(y0 + h)), (X(q[1]), Y(y0 + h)), (X(q[1]), Y(q[2] + .3))], INK, 4)
        elif n == 30:
            s.rect(X(a), Y(y0), X(b), Y(y0 + h), INK, 2.4, f); s.line([(X(a), Y(y0 + 2.7)), (X(b), Y(y0 + 2.7))], INK, 2)
            for x in np.arange(a, b + .1, 2.75): s.line([(X(x), Y(y0)), (X(x), Y(y0 + 2.7))], "#8a9094", 3)
            for c, w, t in ((51.6, 3.9, 7.2), (67.4, 5.4, 8.7), (83.2, 3.9, 7.2)): s.rect(X(c - w / 2), Y(y0 + h), X(c + w / 2), Y(y0 + t), INK, 2, "none", "10 7")
        else: s.rect(X(a), Y(y0), X(b), Y(y0 + h), SOFT if far else INK, 2.4, "#eaebea" if far else f)
    if line == "low" and xa < -34: hill(s, X, Y)                                                         # 出城门洞：正面看
    r = stepped([q for q in road if 1]); r = [(x, y) for x, y in r]                                       # 路
    if line == "up": thick = [(x, y - (.5 if x > 45 else .35)) for x, y in r[::-1]]; s.line([(X(x), Y(y)) for x, y in r + thick], INK, 3, close=True, fill="#55595c")
    else: s.line([(X(x), Y(y)) for x, y in r] + [(X(r[-1][0]), bot + 9), (X(r[0][0]), bot + 9)], INK, 5, close=True, fill="#4a4e51")
    if line == "low" and xa < -34: glow(s, X, Y); s.line([(X(D.SUN["stop"]), Y(0)), (X(D.SUN["stop"]), Y(3.3))], RED, 6)
    if line == "up":
        for c in (48.4, 61.2, 75.3, 86.4): s.rect(X(c - 1.3), Y(6.7), X(c + 1.3), bot + 9, INK, 2, "#cfd2d2")
        for c in np.linspace(16.5, 42.5, 7): s.line([(X(c), Y(5.65)), (X(c), bot + 9)], INK, 5)
    for (a, p), (b, q) in zip(road, road[1:]):
        if abs(p - q) > .1 and xa < (a + b) / 2 < xb: s.text(X((a + b) / 2), Y(min(p, q)) + 62, "%s %.2f" % ("升" if q > p else "降", abs(q - p)), 24, "#fff" if line == "low" else INK, w=700)
        elif min(b, xb) - max(a, xa) > 8: s.text(X((max(a, xa) + min(b, xb)) / 2), Y(p) + (62 if line == "low" else 58), "路面高 %s" % (("%.2f" % p).rstrip("0").rstrip(".")), 24, "#fff" if line == "low" else INK, w=700)
    f = [(x, hy(x) + TOP(-5 if line == "low" else 0)) for x in np.unique(np.r_[xa, xb, [q for q, _ in road if xa < q < xb]])]
    if line == "up": f = [q for q in f if 15.7 <= q[0] <= 91]
    s.line([(X(x), Y(y)) for x, y in f], BLUE, 3, "18 10")
    if xa < 10.1 < xb and line == "low":                                                                # 修锁铺那扇窗、正门
        w = D.WINDOW; s.rect(X(w["x"] - w["half"]), Y(w["y0"]), X(w["x"] + w["half"]), Y(w["y1"]), INK, 3, "#f0b160"); d = D.DOOR; s.rect(X(d["x0"]), Y(d["y0"]), X(d["x1"]), Y(d["y1"]), INK, 2, "none", "8 6"); s.text(X(6.05), Y(1.55), "正门在这一块里开", 24, INK)
        s.rect(X(2.0), Y(.5), X(10.8), Y(3.4), INK, 1.6, "none", "3 6")
    if xa < 136 < xb: w = D.SOLID; s.rect(X(w["x0"]), Y(w["y0"]), X(w["x1"]), Y(w["y1"]), INK, 3, "url(#solid)")
    for _, x, y, z in D.LAMPS:
        if line == "low" and xa < x < xb: lamp(s, X(x), Y(y))
    for a, b, t in D.CLEAR:                                                                             # 空着的地方
        a0, b0 = max(a, xa + .2), min(b, xb - .2)
        if line == "low" and b0 - a0 > .5 * (b - a): y = max(hy(a0), hy(b0)) + (6.9 if a < 100 else 6.4); s.line([(X(a0), Y(y - .35)), (X(a0), Y(y)), (X(b0), Y(y)), (X(b0), Y(y - .35))], BLUE, 3); s.text(X((a0 + b0) / 2), Y(y + .28), t, 26, BLUE, w=700, halo="#faf9f4")
    for x, w, t in D.STOPS:
        if w == line and xa < x < xb and x > 0: s.line([(X(x), Y(hy(x))), (X(x), Y(hy(x) + 2.9))], RED, 6); s.text(X(x) + (12 if x < 100 and x < 20 else -12), Y(hy(x) + 2.6), t, 24, RED, "start" if x < 20 else "end", 700, halo="#faf9f4")
    for x in ([-41.9, -22, -10.8, 11.5] if xa < -40 else [24.0, 33.6, 50, 62.4] if xa < 20 and line == "low" else [28, 40, 52, 70, 82] if line == "up" else [63.7, 87.4, 97.6, 109] if xa < 65 else [118, 135, 147] if xa < 109 else [161, 168, 184]): man(s, X(x), Y(hy(x)), S)
    for p in mine:                                                                                      # 号码、名字、大小
        n = p["n"]; a, b = max(p["x0"], xa), min(p["x1"], xb); m = (a + b) / 2; dx, dy = LABEL.get(n, (0, None)); y0 = height(m, road) if p.get("slope") else p["y"]
        if b - a < .5 * (p["x1"] - p["x0"]): continue
        if n == 1: m, dy, y0 = -38.2, 6.4, 0
        if n == 28: dy = 6.4
        if n == 6: dy = 6.6
        if dy is None: dy = min(p["h"] * .72, 6.4) if p["h"] > 4 else p["h"] + 1.4
        x, y = X(m + dx), Y(y0 + dy); s.tag(x, y, n); s.text(x, y + 50, p["name"], 27, INK, w=700, halo="#faf9f4"); s.text(x, y + 82, size(p), 22, INK, halo="#faf9f4")
    s.raw("</g>"); s.rect(X(xa), top, X(xb), bot, INK, 2.5)
    for y in range(int(np.ceil(ya / 2)) * 2, int(yb) + 1, 2): s.text(X(xa) - 14, Y(y) + 9, "%d 米" % y, 24, SOFT, "end")
    q = TOPAT[no]; s.text(X(q), Y(hy(q) + TOP(-5 if line == "low" else 0)) - 12, "平时镜头的画面顶，再高就看不见了", 24, BLUE, "start", 700, halo="#faf9f4")


def plan(s, xa, xb, line, za, zb, top, no):
    """俯视：下头是看的人，越往上越往画面里头。"""
    X = lambda x: ML + (x - xa) * S; Z = lambda z: top + (z - za) * S; bot = Z(zb); clip = "p%d" % top
    s.defs.append('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (clip, X(xa), top, (xb - xa) * S, bot - top)); s.raw('<g clip-path="url(#%s)">' % clip); s.rect(X(xa), top, X(xb), bot, "none", 0, "#faf9f4")
    xs, zs = np.arange(-60, 212, 1.0), np.arange(4, -61, -1.0); g = contourpy.contour_generator(xs, zs, GROUND)
    for lv, t in ((-1.5, ""), (-5, "-5"), (-10, "-10"), (-20, "-20"), (-30, "-30"), (2, "2"), (4, "4")):
        for c in g.lines(lv):
            if len(c) > 5: s.line([(X(x), Z(z)) for x, z in c], "#c9c2ae" if lv < 0 else "#b9c3b4", 2, "" if lv < 0 else "4 5")
            if t:
                k = [i for i, (x, z) in enumerate(c) if xa + 2 < x < xb - 2 and za + .8 < z < zb - 1.2]
                if len(k) > 7: i = k[len(k) // 3]; s.text(X(c[i][0]), Z(c[i][1]) + 8, t, 21, "#9a927b" if lv < 0 else "#7f8c79", halo="#faf9f4")
    for x in range(int(np.ceil(xa / 5)) * 5, int(xb) + 1, 5): s.line([(X(x), top), (X(x), bot)], "#e6e4db", 1.4)
    for lo, hi, l, w in ((FRONT, BACK, LOW, "low"), (UPF, UPB, UP, "up")):                               # 路
        if hi < za or lo > zb + 3: continue
        a, b = max(l[0][0], xa), min(l[-1][0], xb); s.rect(X(a), Z(hi), X(b), Z(lo), INK, 3, "#e3ddcb")
        for (p, u), (q, v) in zip(l, l[1:]):
            if abs(u - v) > .1: n = max(round((q - p) / .3), 2); [s.line([(X(p + (q - p) * i / n), Z(hi)), (X(p + (q - p) * i / n), Z(lo))], "#a49b80", 2) for i in range(n + 1)]
    for p in sorted(P, key=lambda p: p["z"]):
        a, b, z0, z1, n = p["x0"], p["x1"], p["z"], p["z"] - p["d"], p["n"]; mine = p["line"] == line
        if b < xa or a > xb or n == 20 or (n == 16 and 0): continue
        f = FILL[p["kind"]] if mine else "#eef0ef"; c = INK if mine else "#a4a9ab"; dash = "" if mine else "9 7"
        if n == 1:
            g = D.SUN; P2 = lambda pts: [(X(x), Z(z)) for x, z in pts]; zf, zb = D.CLIFFZ; lx, rx = D.HOLE[0][0], D.HOLE[1][0]; T = g["thick"]
            [s.line(P2([(pts[0][0], z), (pts[1][0], z), (pts[1][0] - 1.0, z - t), (pts[0][0], z - t)]), "#a9aeb0", 2, close=True, fill="#e8eaea") for (z, pts), t in zip(D.BEHIND, (2.0, 3.0, 4.0))]
            s.line(P2([(xa - 1, zf), (lx, zf), (lx - .3, zb), (lx - .3, -6.0), (xa - 1, -6.0)]), INK, 3, close=True, fill="#c9ccce"); s.line(P2([(rx, zf), (-33.2, zf), (-33.8, zb), (-35.6, -5.5), (-36.6, -11.5), (rx + .6, -11.5), (rx + .4, zb)]), INK, 3, close=True, fill="#c9ccce")
            wall = [D.gate(g["wa"], 0), D.gate(g["wb"], 0), D.gate(g["wb"], -T), D.gate(g["wa"], -T)]; s.line(P2(wall), INK, 3, close=True, fill="#e4e6e6")
            q = D.light(); s.line(P2([D.gate(-g["half"], -T), D.gate(g["half"], -T), D.gate(g["half"], 0), D.gate(-g["half"], 0)]), INK, 2, close=True, fill="#ffffff")
            s.line(P2([q[0], q[1], q[2], q[3]]), "none", 0, close=True, fill="#fffdf4"); s.line(P2([q[1], q[2]]), LAMP, 6); s.line(P2([q[0], q[3]]), LAMP, 2.4, "9 7")
            s.text(X(-45.7), Z(-1.0), "晴天", 28, LAMP, w=700); s.text(X(-55.6), Z(-3.6), "山", 30, SOFT, w=700); s.text(X(-41.6), Z(.95), "明暗线", 24, LAMP, "start", 700); s.text(X(-50.6), Z(-6.4), "石墙", 24, SOFT); s.text(X(-35.0), Z(-9.6), "后头几层山", 22, SOFT)
        elif n == 16: s.rect(X(a), Z(-2.6), X(b), Z(-2.95), c, 2.4, "#c3c8cb"); s.rect(X(a), Z(1.56), X(b), Z(-3.7), c, 2.2, "none", "10 7")
        elif p["kind"] == "阶": s.rect(X(a), Z(z1), X(b), Z(z0), c, 2.4, f, dash); [s.line([(X(a + .26), Z(z0 - p["d"] * i / 24)), (X(b - .26), Z(z0 - p["d"] * i / 24))], "#a8a698", 2) for i in range(1, 24)]
        elif n in (29, 30): s.rect(X(a), Z(z1), X(b), Z(z0), c, 2.4, "none", dash)
        elif n == 26: s.rect(X(a), Z(-2.0), X(b), Z(1.5), c, 2.2, "none", "10 7"); [s.rect(X(x - .13), Z(-9.3), X(x + .13), Z(-9.0), c, 2, "#8d9397") for x in (166.6, 170.3, 174.0)]; s.line([(X(166.6), Z(-9.15)), (X(174), Z(-9.15))], c, 2)
        elif p["kind"] == "灯": continue
        elif n == 18: s.dot(X(94.6), Z(-4.4), .45 * S, "#c3c8cb", c, 2.4); s.dot(X(94.6), Z(-4.4), 2.0 * S, "none", c, 1.6)
        else: s.rect(X(a), Z(z1), X(b), Z(z0), c, 2.4, f, dash)
        if n == 6 and mine: w = D.WINDOW; s.rect(X(w["x"] - w["half"]), Z(z0) - 9, X(w["x"] + w["half"]), Z(z0) + 5, INK, 2, "#f0b160")
        if n == 22 and mine: w = D.SOLID; s.rect(X(w["x0"]), Z(z1), X(w["x1"]), Z(z0), INK, 3, "url(#solid)")
        if not mine or b - a < .5 * (min(b, xb) - max(a, xa)): continue
        m = (max(a, xa) + min(b, xb)) / 2; big = min(b, xb) - max(a, xa) > 3.6 and p["d"] > 2
        if n == 1: s.tag(X(-37.6), Z(-5.4), 1)
        elif n == 26: s.tag(X(170.7), Z(-4.4), n); s.text(X(170.7), Z(-4.4) + 50, "檐盖到这么宽；柱子和栏杆在后头 z -9", 22, INK, halo="#faf9f4")
        elif n == 16: s.tag(X(88.4), Z(-4.6), n)
        elif n in (29, 30): s.tag(X(m) - 30, Z(z1 + 1.0), n)
        elif n == 17: s.tag(X(103.0), Z(z1) - 24, n)
        elif n == 18: s.tag(X(94.6), Z(-7.0), n)
        elif big: s.tag(X(m), Z((z0 + z1) / 2) - 8, n); s.text(X(m), Z((z0 + z1) / 2) + 40, "前沿 z %.1f" % z0, 23, INK)
        else: s.tag(X(m), Z(z1) - 26, n)
    for _, x, y, z in D.LAMPS:
        if line == "low" and xa < x < xb: lamp(s, X(x), Z(z)); x > 20 and s.tag(X(x), Z(z) - 46, 19 if x < 120 else 25)
    for x, w, t in D.STOPS:
        if w == line and xa < x < xb: lo, hi = (FRONT, BACK) if w == "low" else (UPF, UPB); s.line([(X(x), Z(hi)), (X(x), Z(lo))], RED, 6)
    s.raw("</g>"); s.rect(X(xa), top, X(xb), bot, INK, 2.5)
    for z in range(int(np.ceil(za / 5)) * 5, int(zb) + 1, 5): s.text(X(xa) - 14, Z(z) + 9, "z %d" % z, 24, SOFT, "end"); s.line([(X(xa) - 8, Z(z)), (X(xa), Z(z))], SOFT, 2)
    q = {-57.5: -31.8, 107.5: 116.4}.get(xa, xa + .4)
    if line == "low": s.text(X(q), Z(.2) + 9, "路，人走在 z 0 这条线上", 24, SOFT, "start")
    if za < -25: s.text(X(17.0 if xa < 20 else xa + .4), Z(-24.8) + 9, "上半村的路，人走在 z -25", 24, SOFT, "start")
    if no == "2": s.text(X(25.0), Z(-13.6), "这一片是往上走的坡，从街上抬头看得见，现在空着", 24, SOFT); s.text(X(25.0), Z(-12.8), "可以放后排的房子和树，顶别高过 5.5 米，不然挡住后头的晒坪", 24, SOFT)
    if no == "3": [s.text(X(62.9), Z(-14.4 + .8 * i), t, 24, SOFT, "start") for i, t in enumerate(("这一片是往上走的坡，从街上抬头", "看得见，现在空着。可以放后排的房子", "和树，顶别高过 6 米，不然挡住后头的桥"))]
    if no == "1": s.text(X(-1.0), Z(-13.6), "屋后的地往下掉，再往里是水和天，背后是亮的", 24, SOFT)
    if no == "4": s.text(X(131), Z(-14.9), "屋后就是崖，三十米底下是水，背后是亮雾和塔", 24, SOFT, halo="#faf9f4")


def ruler(s, xa, xb, y):
    X = lambda x: ML + (x - xa) * S
    for x in range(int(np.ceil(xa / 5)) * 5, int(xb) + 1, 5):
        s.line([(X(x), y - 26), (X(x), y - 16)], INK, 2)
        if .8 < x - xa and xb - x > .8: s.text(X(x), y + 10, "x %d" % x, 24, INK, w=700)


def bars(s, xa, xb, line, y, cams):
    """每张真画面拍的是哪一段。"""
    X = lambda x: ML + (x - xa) * S; row = [-1e9, -1e9, -1e9]; k = 0
    for n, c in cams:
        if (c["room"] == "upper") != (line == "up") or c["room"] == "shop": continue
        q = (c["cam"][2] + (25 if line == "up" else 0)) * c["size"] / c["near"] * 8 / 9; a, b = c["cam"][0] - q, c["cam"][0] + q; m = (a + b) / 2
        if not xa <= m <= xb: continue
        r = next(i for i in range(3) if row[i] < a - .3); row[r] = b; a, b = max(a, xa), min(b, xb); yy = y + r * 54; k = max(k, r + 1)
        s.rect(X(a), yy, X(b), yy + 42, BLUE, 2.4, "#e4ebf0"); s.text(X((a + b) / 2), yy + 30, "%s %s" % (n, SHOTS[n][0]), 24, BLUE, w=700)
    return k * 54


def note(p):
    return '<div class="n"><b><i>%d</i>%s</b><span class="z">%s</span><p><em>不能动</em>%s</p><p><em>能改</em>%s</p><p class="w">多半归：%s</p></div>' % (p["n"], html.escape(p["name"]), size(p) + ("，前沿 z %.1f" % p["z"] if p["kind"] in "房件墙" else ""), html.escape(p["lock"]), html.escape(p["free"]), html.escape(p["who"]))


CSSN = """.b{width:%dpx;padding:0 60px 60px 150px;display:grid;grid-template-columns:repeat(%d,1fr);gap:26px 44px}.n b{font-size:28px;font-weight:700;display:block}.n i{font-style:normal;display:inline-block;min-width:40px;height:40px;line-height:40px;border-radius:20px;background:#1b1e21;color:#fff;text-align:center;font-size:22px;margin-right:12px;vertical-align:3px}.n .z{display:block;font-size:22px;color:#6d7378;margin:4px 0 6px}.n p{margin:0 0 5px;font-size:24px;line-height:1.5}.n em{font-style:normal;font-weight:700;margin-right:12px;color:#b0402b}.n p+p em{color:#2f6d9a}.n .w{color:#6d7378;font-size:22px}"""


def build(out, tmp, cams):
    jobs = []
    for no, title, xa, xb, line, (ya, yb), (za, zb) in SHEETS:
        w = int(ML + (xb - xa) * S + MR); h1, h2 = int((yb - ya) * S), int((zb - za) * S); t1 = 130; t2 = t1 + h1 + 74; t3 = t2 + h2 + 24; s = Svg(w, t3 + 190)
        s.defs += [hatch("pale", "#8fb0c4", 13, 2.2), hatch("solid", "#1b1e21", 10, 2.6, -45)]
        s.text(ML, 74, "第一章底图 %s　%s" % (no, title), 46, INK, "start", 700); s.text(w - MR, 70, "一格 5 米，数都是米。这不是样子，是地方和大小", 26, SOFT, "end"); s.text(ML - 14, t1 - 18, "侧面", 26, INK, "end", 700); s.text(ML - 14, t2 - 18, "俯视", 26, INK, "end", 700)
        side(s, xa, xb, line, ya, yb, t1, no); ruler(s, xa, xb, t1 + h1 + 40); plan(s, xa, xb, line, za, zb, t2, no); k = bars(s, xa, xb, line, t3, cams); s.text(ML - 14, t3 + 30, "真画面", 26, BLUE, "end", 700); s.h = t3 + k + 30
        y = s.h + 6; s.h += 56; s.rect(ML, y - 4, ML + 46, y + 26, "none", 0, "url(#pale)"); s.text(ML + 60, y + 22, "人背后这一条，离地 2.2 米以内，要比他亮两格半以上，别做成死黑", 25, INK, "start"); s.rect(ML + 960, y - 4, ML + 1006, y + 26, INK, 3, "url(#solid)"); s.text(ML + 1020, y + 22, "死的，照原样留着", 25, INK, "start"); s.line([(ML + 1330, y + 11), (ML + 1380, y + 11)], RED, 6); s.text(ML + 1394, y + 22, "人走到这儿过不去", 25, INK, "start"); lamp(s, ML + 1730, y + 11); s.text(ML + 1764, y + 22, "点得亮的灯、亮着的窗", 25, INK, "start")
        ps = [p for p in P if p["line"] == line and xa < (p["x0"] + p["x1"]) / 2 < xb]; col = 3 if w < 3400 else 4
        page("%s/sheet%s.html" % (tmp, no), s.out() + '<div class="b">%s</div>' % "".join(map(note, ps)), CSSN % (w, col)); jobs.append(dict(html="%s/sheet%s.html" % (tmp, no), out="%s/%s_%s.png" % (out, no, title.split("，")[0]), w=w, h=600))
    return jobs


if __name__ == "__main__":
    shots, out, tmp = sys.argv[1:4]; GROUND = np.load(tmp + "/now.npz")["ground"]; cams = {c["name"]: c for f in sorted(glob.glob(shots + "/cam_*.json")) for c in json.load(open(f))}
    order = [n for n in SHOTS if n in cams]; jobs = build(out, tmp, [(n, cams[n]) for n in order]); json.dump(jobs, open(tmp + "/sheets.json", "w")); print(len(jobs), "张")
