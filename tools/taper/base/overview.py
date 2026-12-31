# -*- coding: utf-8 -*-
"""总览：整个第一章从左到右一条，真画面贴在它拍的那一段底下。  python overview.py 真画面文件夹 出图文件夹 过程文件夹"""
import sys, os, json, glob
import numpy as np
from kit import *
from plots import *
import plots as D
from sheet import stepped, man, lamp, hill, ridge, glow, FILL

K = 16.5; XA, XB = -57.5, 199.0; ML = 70; X = lambda x: ML + (x - XA) * K; Wd = int(X(XB) + 60); FW = 18.667 * K; FH = FW * 9 / 16


def strip(s, line, ya, yb, top, xa, xb):
    road = LOW if line == "low" else UP; Y = lambda y: top + (yb - y) * K; bot = Y(ya)
    s.rect(X(xa), top, X(xb), bot, "none", 0, "#faf9f4")
    if line == "low":
        for p in P:
            if p["n"] in (29, 30): s.rect(X(p["x0"]), Y(p["y"]), X(p["x1"]), Y(p["y"] + p["h"]), "#c4c8c8", 1.6, "#eef0ef", "7 6")
    if line == "low": s.defs.append('<clipPath id="low"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (X(xa), top, (xb - xa) * K, bot - top)); s.raw('<g clip-path="url(#low)">'); ridge(s, X, Y, 1.4); s.raw("</g>")
    for p in sorted((p for p in P if p["line"] == line), key=lambda p: p["z"]):
        a, b, y0, h, n = p["x0"], p["x1"], p["y"], p["h"], p["n"]
        if n in (1, 20): continue
        if n == 27: s.line([(X(x), Y(y0 + y)) for x, y in ((186.1, 0), (186.3, 1.9), (187.4, 2.1), (187.6, 4.0), (189.4, 4.4), (190.2, 5.6), (193, 6.0), (194.4, 7.2), (196.5, 6.6), (196.5, 0))], INK, 2, close=True, fill=FILL["石"])
        elif n == 26: [s.rect(X(x - .15), Y(y0), X(x + .15), Y(y0 + 3.7), INK, 1.6, "#c3c8cb") for x in (166.6, 170.3, 174.0)]; s.line([(X(a), Y(y0 + 3.7)), (X(b), Y(y0 + 3.7)), (X(171.2), Y(y0 + 6.8))], INK, 2, close=True, fill="#8d9397")
        elif n == 18: s.line([(X(94.6), Y(y0)), (X(94.6), Y(y0 + 6))], INK, 4); [s.line([(X(94.6), Y(y0 + u)), (X(94.6 + v), Y(y0 + u + 2.6))], INK, 2.4) for u, v in ((4.2, -1.8), (4.8, 1.8), (6, -.7), (6, .9))]
        elif n == 17: s.line([(X(a), Y(y0 + h)), (X(b), Y(y0 + h))], INK, 2.4); [s.line([(X(x), Y(y0)), (X(x), Y(y0 + h))], INK, 2) for x in np.linspace(a, b, 9)]
        elif p["kind"] == "灯": q = next(l for l in D.LAMPS if a - .5 < l[1] < b + 1); m = q[1] - .5; s.line([(X(m), Y(y0)), (X(m), Y(y0 + h)), (X(q[1]), Y(y0 + h)), (X(q[1]), Y(q[2] + .3))], INK, 3)
        elif p["kind"] == "阶": s.rect(X(a), Y(y0), X(b), Y(y0 + h), INK, 1.8, FILL["阶"]); [s.line([(X(a), Y(y0 + h * i / 9)), (X(b), Y(y0 + h * i / 9))], "#a8a698", 1.4) for i in range(1, 9)]
        else:
            far = p["z"] < -6.5 and line == "low"; s.rect(X(a), Y(y0), X(b), Y(y0 + h), SOFT if far else INK, 2, "#eaebea" if far else FILL[p["kind"]])
            if n == 30: s.line([(X(a), Y(y0 + 2.7)), (X(b), Y(y0 + 2.7))], INK, 1.6); [s.line([(X(x), Y(y0)), (X(x), Y(y0 + 2.7))], "#8a9094", 2) for x in np.arange(a, b + .1, 2.75)]
    if line == "low":
        s.raw('<g clip-path="url(#low)">'); hill(s, X, Y, 2, False); s.raw("</g>"); s.text(X(-47.6), Y(1.1), "晴天", 22, LAMP, w=700)
    r = stepped(road)
    if line == "low": s.line([(X(min(max(x, XA), XB)), Y(y)) for x, y in r] + [(X(XB), bot), (X(XA), bot)], INK, 3, close=True, fill="#4a4e51")
    else: s.line([(X(x), Y(y)) for x, y in r + [(x, y - .45) for x, y in r[::-1]]], INK, 2, close=True, fill="#55595c")
    if line == "low":
        glow(s, X, Y, 6); w = D.WINDOW; s.rect(X(w["x"] - w["half"]), Y(w["y0"]), X(w["x"] + w["half"]), Y(w["y1"]), INK, 2, "#f0b160"); w = D.SOLID; s.rect(X(w["x0"]), Y(w["y0"]), X(w["x1"]), Y(w["y1"]), INK, 2, "url(#solid)"); [lamp(s, X(x), Y(y), 8) for _, x, y, z in D.LAMPS]
    for x in ([-41.8, 12, 23.8, 63.5, 98.5, 119, 160.5, 184] if line == "low" else [28, 52, 70]): man(s, X(x), Y(height(x, road)), K)
    for x, w, t in D.STOPS:
        if w == line: y = height(x, road); s.line([(X(x), Y(y)), (X(x), Y(y + 2.6))], RED, 5)
    up = {2: 2.7, 10: 2.9, 17: 2.6, 19: 4.2, 21: 2.8, 23: 3.5, 24: 5.4, 22: 4.7, 25: 4.2, 20: 4.6, 18: 7.9, 31: 1.9, 32: 4.0, 1: 6.6, 9: 3.2, 14: 3.2, 26: 5.2, 16: 4.4, 29: 4.7, 30: 5.6}
    for p in P:
        if p["line"] == line: n = p["n"]; m = {1: -38.4, 17: 102, 20: 113.4, 30: 57}.get(n, (p["x0"] + p["x1"]) / 2); s.tag(X(m), Y((height(m, road) if n == 20 else 0 if n == 1 else p["y"]) + up.get(n, min(p["h"] * .66, 5.6))), n, 17)
    s.rect(X(xa), top, X(xb), bot, INK, 2)


def pic(s, shots, n, x, y, w, cams, big=False):
    """一张真画面。x 是它左边沿。"""
    h = w * 9 / 16; s.raw('<image href="file://%s/%s.jpg" x="%.1f" y="%.1f" width="%.1f" height="%.1f" preserveAspectRatio="none"/>' % (shots, n, x, y, w, h)); s.rect(x, y, x + w, y + h, INK, 2.4); s.rect(x, y + h - 34, x + w, y + h, "none", 0, "rgba(10,12,14,.72)"); s.text(x + 9, y + h - 9, "%s %s" % (n, SHOTS[n][0]), 23, "#f4f3ec", "start", 700)


def build(shots, out, tmp):
    from PIL import Image
    cams = {c["name"]: c for f in sorted(glob.glob(shots + "/cam_*.json")) for c in json.load(open(f))}; small = tmp + "/small"; os.makedirs(small, exist_ok=True)
    for n in SHOTS: Image.open("%s/%s.png" % (shots, n)).convert("RGB").resize((960, 540), Image.LANCZOS).save("%s/%s.jpg" % (small, n), quality=92)
    s = Svg(Wd, 100); s.defs.append(hatch("solid", INK, 8, 2.2, -45)); span = 186.1 - D.SUN["stop"]
    s.text(ML, 76, "第一章底图　总览", 54, INK, "start", 700); s.text(ML + 520, 74, "从出城门洞到塌石，一条路 %.0f 米，%.0f 屏多一点；后头高处还有一条 73 米，4 屏。方块是能盖东西的地方，号码在最底下。" % (span, span / 18.667), 30, SOFT, "start")
    t0 = 120; s.text(X(5.5), t0 + 26, "上半村，在街后头 25 米的高处", 28, INK, "start", 700)
    y1 = t0 + 44; cx = {"U1": 24.5, "U2": 45.0, "U3": 65.3, "U4": 85.6}; [pic(s, small, n, X(x) - FW / 2, y1, FW, cams) for n, x in cx.items()]
    y2 = y1 + FH + 14; strip(s, "up", 3.2, 16.6, y2, 5.5, 97.5); h2 = 13.4 * K
    pic(s, small, "S1", X(-56.5), y1, FW * 1.55, cams); s.text(X(-56.5), t0 + 26, "起点，修锁铺屋里", 28, INK, "start", 700)
    s.text(X(-56.5), y1 + FW * 1.55 * 9 / 16 + 44, "左头要改的一处：山里一道石拱门，门里是晴天。", 28, LAMP, "start", 700); s.text(X(-56.5), y1 + FW * 1.55 * 9 / 16 + 82, "游戏里现在还是关死的门，没动。", 28, INK, "start")
    pic(s, small, "V11", X(103.0), y1, FW * 2.32, cams); s.text(X(103.0), t0 + 26, "走出寨门，镜头放开，整座塔都看得见", 28, INK, "start", 700)
    y3 = y2 + h2 + 64; s.text(X(XA), y3 - 14, "村里的低街，一直走到残亭", 28, INK, "start", 700); strip(s, "low", -4.2, 11.6, y3, XA, XB); h3 = 15.8 * K
    for a, b, t in ((-44, 13.4, "出城门洞、修锁铺"), (13.4, 48.9, "寄居巷"), (48.9, 86.4, "村街"), (86.4, 113, "崖边路"), (113, 151.7, "崖脚"), (151.7, 191.7, "残亭")): s.text(X((a + b) / 2), y3 + h3 - 16, t, 30, "#ffffff", w=700); b < 190 and s.line([(X(b), y3 + h3 - 46), (X(b), y3 + h3)], "#ffffff", 2)
    y4 = y3 + h3 + 16; r1 = dict(V1=None, V3=None, V5=None, V7=None, V9=None, V12=None, C1=None, C3=None, P2=None); r2 = dict(V2=None, V4=None, V6=None, V8=None, V10=None, V13=None, C2=None, P1=None, P3=None)
    for k, row in enumerate((r1, r2)):
        at = {n: cams[n]["cam"][0] for n in row}; order = sorted(at, key=at.get)
        for _ in range(60):                                                                           # 挤着的互相让一让
            for a, b in zip(order, order[1:]):
                gap = at[b] - at[a] - 18.667 - .5
                if gap < 0: at[a] += gap / 2; at[b] -= gap / 2
        at = {n: min(max(v, XA + 9.4), XB - 9.4) for n, v in at.items()}; yy = y4 + k * (FH + 12)
        for n in order: pic(s, small, n, X(at[n]) - FW / 2, yy, FW, cams)
    y5 = y4 + 2 * (FH + 12) + 44; cols = 6; per = int(np.ceil(len(P) / cols)); cw = (Wd - ML - 60) / cols
    for i, p in enumerate(P): x, y = ML + (i // per) * cw, y5 + (i % per) * 46; s.tag(x + 18, y - 9, p["n"], 17); s.text(x + 46, y, p["name"].split("，封")[0].split("，落")[0], 27, INK, "start", 700)
    s.h = int(y5 + per * 46 + 10); page(tmp + "/overview.html", s.out(), "body{width:%dpx}" % Wd); json.dump([dict(html=tmp + "/overview.html", out=out + "/0_总览.png", w=Wd, h=800)], open(tmp + "/overview.json", "w")); print(Wd, s.h)


if __name__ == "__main__": build(*sys.argv[1:4])
