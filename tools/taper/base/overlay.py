# -*- coding: utf-8 -*-
"""把地块照游戏的镜头投到真画面上。每一处出两张：_底图.jpg（真画面加方块和名字）、_线.png（透明底，只有线，1920×1080，跟真画面严丝合缝）。  python overlay.py 真画面文件夹 出图文件夹 过程文件夹"""
import sys, os, json, glob, math
import numpy as np
from kit import *
from plots import *
import plots as D
from sheet import stepped, man

W, H = 1920, 1080; LINE, COOL, WARM = "#f4f3ec", "#a9d0e8", "#ffb35c"


def project(c, p):
    """照游戏的镜头投。p 是地图上的点 [..., 3]，出来是屏幕上的 x、y 和离镜头多远。"""
    p = np.asarray(p, float); d = p - np.array(c["cam"]); a = c["tilt"]; y = d[..., 1] * math.cos(a) + d[..., 2] * math.sin(a); z = -d[..., 1] * math.sin(a) + d[..., 2] * math.cos(a)
    k = c["near"] / -z; h = c["size"] / 2
    return np.stack([(d[..., 0] * k - c["off"][0]) / (h * W / H) * W / 2 + W / 2, H / 2 - (y * k - c["off"][1]) / h * H / 2, -z], -1)


class Over(Svg):
    def two(s, pts, c=LINE, w=3.0, dash="", close=False, fill="none", op=1.0):
        """白线外头裹一圈黑，放在深的浅的画面上都看得见。"""
        s.line(pts, "#0b0d0f", w + 2.6, dash, .55 * op, close); s.line(pts, c, w, dash, op, close, fill)


def shop_room(s, c, q):
    """屋里那间：剖开的匣子、楼板、窗、门、灯。坐标是地图上的。"""
    ox, oy, oz = 6.4, .5, -5.0; B = lambda x, y, z: (x + ox, y + oy, z + oz)
    s.two(q([B(-4.4, 0, 1.6), B(4.4, 0, 1.6), B(4.4, 2.9, 1.6), B(-4.4, 2.9, 1.6)]), w=4, close=True); s.two(q([B(-4.4, 0, -4), B(4.4, 0, -4), B(4.4, 2.9, -4), B(-4.4, 2.9, -4)]), w=1.8, close=True)
    for x, y in ((-4.4, 0), (4.4, 0), (4.4, 2.9), (-4.4, 2.9)): s.two(q([B(x, y, 1.6), B(x, y, -4)]), w=1.8)
    s.two(q([B(4.4, .7, -.36), B(4.4, .7, .36), B(4.4, 2.27, .36), B(4.4, 2.27, -.36)]), WARM, 3, close=True); l = q([B(-.30, 1.03, -2.30)])[0]; s.dot(l[0], l[1], 9, WARM)
    for p, t, a in ((B(-4.3, 3.05, 1.6), "屋里净宽 8.8，净高 2.9，前头从 z 1.6 剖开，后墙在 z -4（按屋里自己的坐标）", "start"), (B(4.95, 1.75, 1.6), "窗台离楼板 0.7", "start"), (B(4.95, 1.45, 1.6), "外头的街低 0.5", "start"), (B(-4.3, -.62, 1.6), "左墙是正门，闩着", "start"), (B(-.3, 2.35, -2.3), "唯一的一盏灯", "middle")): x, y = q([p])[0][:2]; s.text(x, y, t, 25, LINE, a, 700, halo="#0b0d0f")


def gate_lines(s, q):
    """出城门洞：山的外形、洞口、斜着的石墙、石拱门。"""
    g = D.SUN; zf, zb = D.CLIFFZ; at = lambda u, v, t=0.0: (lambda p: (p[0], v, p[1]))(D.gate(u, t))
    s.two(q([(x, y, zf) for x, y in D.CLIFF[1:-1]]), LINE, 3.4); s.two(q([(x, y, zf) for x, y in D.HOLE[1:] + D.HOLE[:1]]), LINE, 3.4); s.two(q([(x, y, zb) for x, y in D.HOLE[1:] + D.HOLE[:1]]), LINE, 1.6, op=.7)
    [s.two(q([(x, y, z) for x, y in pts[1:-1]]), LINE, 1.8, op=.7) for z, pts in D.BEHIND]
    s.two(q([at(g["wa"], 0), at(g["wa"], g["wall"]), at(7.6, g["wall"]), at(7.6, 0)]), LINE, 2.4)                      # 石墙右头藏在洞壁后头，只画看得见的
    s.two(q([at(u, v, -g["thick"]) for u, v in D.arch()]), LINE, 1.6, op=.8); s.two(q([at(u, v) for u, v in D.arch()]), WARM, 5)


def draw(name, c, words, sun=False):
    s = Over(W, H); q = lambda pts: project(c, np.array(pts, float))[:, :2]; up = c["room"] == "upper"; foot = c["hero"][1]
    s.defs.append(hatch("solid", LINE, 12, 2.4, -45))
    if c["room"] == "shop": shop_room(s, c, q); return s
    vis = lambda pts: (lambda v: v[:, 0].max() > 8 and v[:, 0].min() < W - 8 and v[:, 1].max() > 8 and v[:, 1].min() < H - 8)(q(pts)); tags = []
    big = c["open"] > .5; far = 9 if big else 4
    for p in sorted(P, key=lambda p: p["z"]):
        if (up and p["line"] == "low") or (not up and p["n"] == 28): continue
        a, b, y0, y1, z0, z1, n = p["x0"], p["x1"], p["y"], p["y"] + p["h"], p["z"], p["z"] - p["d"], p["n"]
        if n in (17, 18, 19, 20, 25, 30, 31, 32, 27, 26, 1, 2, 10, 21) and big and n not in (18, 19): continue
        f = [(a, y0, z0), (b, y0, z0), (b, y1, z0), (a, y1, z0)]; k = [(a, y0, z1), (b, y0, z1), (b, y1, z1), (a, y1, z1)]; own = p["line"] == ("up" if up else "low"); col, w, op = (LINE, 3.4, 1.0) if own else ("#b9c0c4", 2.0, .8)
        if not vis(f + k) or p["kind"] == "灯" or n == 20: continue
        if n == 1:
            if sun: gate_lines(s, q); tags.append((n, p["name"], (-38.2, 6.6, D.CLIFFZ[0])))
            else: s.two(q([(-60, 4.1, 1.6), (-33.2, 4.1, 1.6), (-33.2, 13, 1.6)]), LINE, 3.4); s.two(q([(-33.2, 0, -2.72), (-33.2, 4.1, -2.72), (-60, 4.1, -2.72)]), LINE, 2); tags.append((n, p["name"], (-36.0, 6.2, 1.6)))
            continue
        if n == 26:
            s.two(q([(a, y0 + 3.7, 1.5), (b, y0 + 3.7, 1.5), (171.2, y0 + 6.8, 1.5)]), LINE, 3.4, close=True); [s.two(q([(x, y0, -9), (x, y0 + 3.7, -9)]), LINE, 2) for x in (166.6, 170.3, 174.0)]; tags.append((n, "檐口离地 3.7", (170.7, y0 + 4.7, 1.5))); continue
        if n == 27: s.two(q([(x, y0 + y, .9) for x, y in ((186.1, 0), (186.3, 1.9), (187.4, 2.1), (187.6, 4.0), (189.4, 4.4), (190.2, 5.6), (193, 6.0), (194.4, 7.2))]), LINE, 3.4); tags.append((n, "塌石", (188.9, y0 + 3.0, .9))); continue
        if n == 16:
            t = y0 + 3.4; g = [(a, t, z0), (b, t, z0), (b, y1, z0), (a, y1, z0)]; h = [(a, t, z1), (b, t, z1), (b, y1, z1), (a, y1, z1)]; [s.two(q([g[i], h[i]]), col, 1.6, op=.8) for i in range(4)]; s.two(q(g), col, w, close=True); s.two(q([(a, y0, -2.6), (b, y0, -2.6), (b, t, -2.6), (a, t, -2.6)]), col, 2.2, close=True); tags.append((n, p["name"] + ("" if big else "，净高 3.4"), ((a + b) / 2, t + 1.1, z0))); continue
        if n == 18: s.two(q([(94.6, y0, -4.4), (94.6, y0 + 5.2, -4.4)]), LINE, 5); s.two(q([(92.6, y0 + 5.2, -4.4), (96.6, y0 + 5.2, -4.4), (96.6, y0 + 9.5, -4.4), (92.6, y0 + 9.5, -4.4)]), LINE, 2, "12 8", True); tags.append((n, p["name"], (95.5, y0 + 3.2, -4.4))); continue
        if n == 17: s.two(q([(a, y0 + p["h"], z0), (b, y0 + p["h"], z0)]), LINE, 3); s.two(q([(a, y0, z0), (b, y0, z0)]), LINE, 2); tags.append((n, "栏杆，高不过 1 米", (min(max(c["cam"][0], a + 3), b - 3), y0 + p["h"], z0))); continue
        if n in (9, 14):
            zt = z1; run = [(a, y0, -4.6), (b, y0, -4.6), (b, y1, zt), (a, y1, zt)]; s.two(q(run), col, w, close=True); [s.two(q([(a + .26, y0 + (y1 - y0) * i / 8, -4.6 + (zt + 4.6) * i / 8), (b - .26, y0 + (y1 - y0) * i / 8, -4.6 + (zt + 4.6) * i / 8)]), col, 1.4) for i in range(1, 8)]; tags.append((n, p["name"], ((a + b) / 2, y0 + 1.3, -5.0))); continue
        if n in (29, 30):
            t = y0 + (2.7 if n == 30 else 0); s.two(q([(a, y0, z0), (b, y0, z0)]), col, w); s.two(q([(a, y0, z1), (b, y0, z1)]), col, 1.6)
            if n == 30: s.two(q([(a, t, z0), (b, t, z0), (b, y1, UPZ), (a, y1, UPZ)]), col, w, close=True)
            else: s.two(q([(a + 2.5, y1, -26.6), (b - 2.6, y1, -26.6)]), col, 2, "12 8")
            if own: tags.append((n, p["name"], (min(max(c["cam"][0], a + 4), b - 4), y1 + (.1 if n == 30 else .4), z0)))
            continue
        for i in range(4): s.two(q([f[i], k[i]]), col, 1.6, op=.8 * op)
        s.two(q(k), col, 1.6, close=True, op=.8 * op); s.two(q(f), col, w, "" if own else "12 8", True, op=op)
        if own and p["x1"] - p["x0"] > .0: m = np.clip((a + b) / 2, c["cam"][0] - 8.2, c["cam"][0] + 8.2) if not big else (a + b) / 2; tags.append((n, p["name"].split("，落")[0], (min(max(m, a + .3), b - .3), y1 if p["h"] < 3 or n in (23,) else y0 + min(p["h"] * .8, 5.6), z0)))
    road = UP if up else LOW; r = stepped(road); z0, z1 = (UPF, UPB) if up else (FRONT, BACK)                          # 路
    s.two(q([(x, y, z0) for x, y in r]), LINE, 3.4); s.two(q([(x, y, z1) for x, y in r]), LINE, 2.2)
    if not big: s.two(q([(x, y + 2.2, z1) for x, y in road]), COOL, 2.6, "16 10")
    if not up:
        w = D.WINDOW; f = [(w["x"] - w["half"], w["y0"], w["z"]), (w["x"] + w["half"], w["y0"], w["z"]), (w["x"] + w["half"], w["y1"], w["z"]), (w["x"] - w["half"], w["y1"], w["z"])]; vis(f) and s.two(q(f), WARM, 4, close=True)
        w = D.DOOR; f = [(w["x0"], w["y0"], w["z"]), (w["x1"], w["y0"], w["z"]), (w["x1"], w["y1"], w["z"]), (w["x0"], w["y1"], w["z"])]; vis(f) and not big and s.two(q(f), LINE, 2, "10 7", True)
        w = D.SOLID; f = [(w["x0"], w["y0"], w["z"]), (w["x1"], w["y0"], w["z"]), (w["x1"], w["y1"], w["z"]), (w["x0"], w["y1"], w["z"])]
        if vis(f) and not big: s.two(q(f), LINE, 3, close=True, fill="url(#solid)"); x, y = q([(136.7, -.87, 1.6)])[0]; s.text(x, y + 40, "这一块墙空着，影子贴在上头", 25, LINE, "middle", 700, halo="#0b0d0f")
        for t, x, y, z in D.LAMPS[1:]:
            v = q([(x, y, z)])[0]
            if 0 < v[0] < W: s.dot(v[0], v[1], 26 if not big else 13, "none", WARM, 4); tags.append((19 if x < 120 else 25, "灯，离路 2.2", (x, y + .55, z)))
    if sun:
        g = D.SUN; l = [(x, .0, z) for x, z in D.light()]; s.two(q(l), WARM, 2.4, "12 8", True, "rgba(255,240,205,.30)"); s.two(q([l[1], l[2]]), WARM, 5)
        x, y = q([(g["stop"], 0, 0)])[0]; man(s, x, y, H / g["view"], -1, "#050607")
        for t, p, sz, a in (("晴天", (g["ax"] - .1, 1.5, g["az"]), 34, "middle"), ("明暗线，斜着横过整条路", (-41.7, -.62, 1.6), 25, "start"), ("他走到 x %s 停" % g["stop"], (g["stop"] + .25, 2.75, 0), 25, "start"), ("他从山前头走 7 米半，这一条别做成死黑", (-40.5, .92, D.CLIFFZ[0]), 25, "start")): x, y = q([p])[0]; s.text(x, y, t, sz, WARM if a == "middle" or "暗线" in t else "#ff8b73" if "停" in t else LINE, a, 700, halo="#0b0d0f")
    for x, w, t in D.STOPS:
        if w == ("up" if up else "low") and (sun or x > 0): y = height(x, road); vis([(x, y, z0), (x, y + 2.5, z1)]) and s.two(q([(x, y, z0), (x, y + 2.6, z0)]), "#ff8b73", 5)
    done = []
    for n, t, p in sorted(tags, key=lambda t: -t[2][2]):
        x, y = q([p])[0]; y -= 34; wide = 15 * len(t) + 26
        if not (-40 < x < W + 40): continue
        x = min(max(x, wide + 6), W - wide - 6); y = max(y, 62)
        if big and n not in (6, 13, 16, 18, 19): continue
        for _ in range(6):
            if any(abs(x - a) < wide + b and abs(y - d) < 66 for a, b, d in done): y -= 34
        done.append((x, wide, y)); s.tag(x, y - 26, n, 20, "#f4f3ec", "#14171a"); s.text(x, y + 22, t, 27, LINE, "middle", 700, halo="#0b0d0f")
    return s


NEW = ("出城门洞，改成晴天以后", "整屏只有一个亮门洞，走不过去。样子照主美选的“洞口石墙”；位置照那座黑影子量的，游戏里还没动。")


def newgate(cams):
    v = dict(cams["V1"]); g = D.SUN; far = g["view"] / 2 / math.tan(math.radians(10)); a = .055
    v.update(name="V1新", view=g["view"], hero=[g["stop"], 0, 0], cam=[g["stop"] - .55, round(.2 * g["view"] + far * math.sin(a), 4), round(far * math.cos(a), 4)]); return v


def build(shots, out, tmp):
    cams = {c["name"]: c for f in sorted(glob.glob(shots + "/cam_*.json")) for c in json.load(open(f))}; jobs = []
    cams["V1新"] = newgate(cams)                                                                            # 门洞改好以后的镜头：看景那一档，一屏 14 米
    words = dict(SHOTS); words["V1新"] = NEW
    for n, (a, b) in words.items():
        c = cams[n]; s = draw(n, c, b, sun=n == "V1新"); keep = list(s.o); safe = a.replace("，", "_"); stem = "%s/%s_%s" % (out, n, safe)
        page("%s/%s_line.html" % (tmp, n), s.out(), "html,body{background:transparent!important}"); jobs.append(dict(html="%s/%s_line.html" % (tmp, n), out=stem + "_线.png", clear=True, w=W, h=H))
        big = c["open"] > .5; y = 92 if big else H; s.rect(0, y - 92, W, y, "none", 0, "rgba(8,10,12,.62)"); s.text(34, y - 50, "%s　%s" % (n, a), 34, LINE, "start", 700); s.text(34, y - 16, b, 25, "#c9cccb", "start")
        s.text(W - 34, y - 50, "镜头放开，整座塔都在里头" if big else "一屏 %.1f × %.1f 米，正中 x %.1f，脚底高 %s" % (c["view"] * 16 / 9, c["view"], c["cam"][0], ("%.2f" % c["hero"][1]).rstrip("0").rstrip(".")), 25, "#c9cccb", "end")
        if c["room"] != "shop" and not big: s.text(W - 34, y - 16, "蓝虚线离地 2.2 米，人背后这一条要亮", 25, COOL, "end")
        bg = '<img src="file://%s/%s.png" style="position:absolute;left:0;top:0;width:1920px;height:1080px;filter:%s">' % (os.path.abspath(shots), n, "none") if n in SHOTS else '<div style="position:absolute;left:0;top:0;width:1920px;height:1080px;background:linear-gradient(#4a5157,#7d868d 62%,#1a1d20 73%)"></div>'
        page("%s/%s.html" % (tmp, n), bg + '<div style="position:relative">%s</div>' % s.out(), "body{width:1920px;height:1080px;overflow:hidden}", "#000"); jobs.append(dict(html="%s/%s.html" % (tmp, n), out=stem + "_底图.jpg", w=W, h=H, q=90))
    json.dump(jobs, open(tmp + "/over.json", "w")); print(len(jobs), "张")


if __name__ == "__main__": build(*sys.argv[1:4])
