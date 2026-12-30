"""照新身子的后背，把刀重新贴一遍：离衣服一两厘米，中段、下段不许飘着透光，柄离头发脖子留够空。

    python 贴.py 模型.glb 记账文件夹 [出.json] [--从 刀背在哪.json]

记账文件夹是“演一遍.gd”记下来的，只看站、走、跑那几段的身子（刀在哪由这里重新摆）。还是从右肩胛斜到左胯后头，只调：
  整个往前往后挪多少、柄那头往后让还是刀尖那头往后让、高低两厘米以内。顺带量出左手拽背带该在身前多远（strap）。
要的是：贴着背，影子里又看得出是一把长刀。刀尖那头太往前，下半截就全躲到身子后头去了，只剩一截柄戳在外头。
出来的跟 刀背在哪.json 一个写法，直接能盖上去；最后一行是新身子上量出来的数。"""
import importlib, json, os, sys
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "sling"), os.path.join(HERE, "..", "刀不挨头")]; Q = importlib.import_module("量一遍"); S = importlib.import_module("背刀")
CLOSE, CLEAR, HEAD, SEEN = 0.004, 0.010, 0.080, 0.80              # 刀面最多陷进衣服多少、平时离衣服多少、柄离头发脖子至少多少（米）；刀身至少几成露在影子外头
SHOW = 6.0                                                         # “看得出是长刀”有多要紧
KINDS = {"站": (0, 390, 39), "走": (60, 140, 5), "跑": (60, 110, 3)}       # 哪一段的第几格到第几格、隔几格看一眼


def frames(B, rec):
    """站走跑里挑出来的格子：身子的点、后背的轮廓、头的影子。刀不算。"""
    J = json.load(open(os.path.join(rec, "记账.json"), encoding="utf-8")); D = np.fromfile(os.path.join(rec, "记账.bin"), np.float32).reshape(-1, J["each"]); n = len(J["bones"]) * 7; o = [J["bones"].index(b) for b in B.m["joints"]]; out = []
    for s in J["segs"]:
        if s["name"] not in KINDS: continue
        for k in range(*KINDS[s["name"]]):
            d = D[s["from"] + k]; v, M = B.pose(d[:n].reshape(-1, 7)[o].astype(float), d[n:n + 2]); hip = M[B.at["hips"], 0, 3]; img = B.shade(v, hip); P, N = B.pts(v, B.sf, B.sb); body = Q.BIT["身子"] | Q.BIT["下摆"] | Q.BIT["右腿"] | Q.BIT["左腿"] | Q.BIT["头"]
            back = np.array([np.flatnonzero(r & body)[0] * Q.PX + hip + Q.X0 if (r & body).any() else np.nan for r in img]); y, x = np.nonzero(img & Q.BIT["头"]); edge = np.stack([x * Q.PX + hip + Q.X0, y * Q.PX + Q.Y0], 1)
            out.append(dict(kind=s["name"], M=M, back=back, head=Q.cKDTree(edge), tree=Q.tree(P[B.soft]), N=N[B.soft], arm=Q.tree(P[B.larm]), v=v))
    return out


def shape(B):
    """刀自己的样子：柄上的点、刀身前后两条边，都按 sword 骨头自己的坐标（y 往刀尖）。"""
    p = B.loc[B.swv]; hilt = p[p[:, 1] < 0.083]; bl = p[p[:, 1] >= 0.083]; s = np.linspace(bl[:, 1].min(), bl[:, 1].max() - 0.02, 45); lo, hi = np.percentile(bl[:, 0], [2, 98]); z = bl[:, 2].mean(); return hilt, np.stack([np.stack([np.full(45, u), s, np.full(45, z)], 1) for u in (lo, (lo + hi) / 2, hi)])


def put(B, f, rest, place):
    """这一格里背着的刀：位置跟 chest，朝向照 spine（跟游戏里 figure.gd 的 _on_back 一样，人没转到侧着的时候）。"""
    M, d, e = place; c, s = B.at["chest"], B.at["spine"]; Ds = f["M"][s][:, :3] @ rest[s].T; m = S.C @ (np.asarray(M, float) - S.unit(d) * S.GRIP) - B.rest[c][:3, 3]; return f["M"][c][:, 3] + Ds @ m, Ds @ S.bone(d, e)


def score(B, F, rest, hilt, blade, place, full=False):
    r = dict(gap={}, deep={}, head={}, lean={}, arm={}, seen={}); cost = 0.0
    for f in F:
        o, R = put(B, f, rest, place); b = o + blade @ R.T; h = o + hilt @ R.T; k = f["kind"]; row = np.clip(((b[0, :, 1] - Q.Y0) / Q.PX).astype(int), 0, Q.NY - 1); g = np.maximum(f["back"][row] - b[:, :, 0].max(0), 0); low = np.linspace(0, 1, 45) > 0.35; q = b.reshape(-1, 3)
        dd, j = f["tree"].query(q); x = q - f["tree"].data[j]; sg = (x * f["N"][j]).sum(1); t = np.sqrt(np.maximum(dd * dd - sg * sg, 0)); inn = (sg < 0) & (t < 0.7 * -sg + 0.008) & (dd < 0.12); deep = dd[inn].max() if inn.any() else -dd.min(); hd = f["head"].query(h[:, :2])[0].min(); t = R[:, 1]; am = f["arm"].query(q)[0].min(); seen = np.mean(f["back"][row] - b[:, :, 0].min(0) > 0.008)
        for n, v in (("gap", np.nanmax(g[low])), ("deep", deep), ("head", hd), ("lean", np.degrees(np.arctan2(-t[0], -t[1]))), ("arm", am), ("seen", seen)): r[n].setdefault(k, []).append(float(v))
    w = {"站": 1.0, "走": 0.5, "跑": 0.5}
    for k in r["gap"]:
        g, d, h, l, v = (np.array(r[n][k]) for n in ("gap", "deep", "head", "lean", "seen")); cost += w[k] * (SHOW * np.maximum(SEEN - v, 0).mean() + np.maximum(g - 0.010, 0).mean() * 100 + 6 * np.maximum(d - CLOSE, 0).max() * 100 + 1.0 * np.maximum(-d.max() - CLEAR, 0) * 100 + 5 * np.maximum(HEAD - h, 0).max() * 100 + 0.15 * np.maximum(np.abs(l) - 12, 0).mean())
    return (cost, r) if full else cost


def front(B, y, z):
    """胸口上左 y、高 z 那一点，衣服在身前多远。"""
    T = B.m["V"][B.m["F"][np.isin(B.part, (Q.G["身子"], Q.G["下摆"]))]]; a = T[:, :, 1:] - np.array([z, -y]); d = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; w = np.stack([d(a[:, 1], a[:, 2]), d(a[:, 2], a[:, 0]), d(a[:, 0], a[:, 1])], 1); s = w.sum(1); ok = ((w >= 0).all(1) | (w <= 0).all(1)) & (np.abs(s) > 1e-12); return float((T[ok][:, :, 0] * (w[ok] / s[ok][:, None])).sum(1).max()) if ok.any() else 0.135


def words(r):
    f = lambda v, m=100: "%.1f" % (v * m); return "；".join("%s：透光最多 %s 厘米，陷进衣服 %s（负的是离着），柄离头 %s，斜 %.0f 到 %.0f 度，离左胳膊 %s，刀身露着 %.0f 成" % (k, f(max(r["gap"][k])), f(max(r["deep"][k])), f(min(r["head"][k])), min(r["lean"][k]), max(r["lean"][k]), f(min(r["arm"][k])), np.mean(r["seen"][k]) * 10) for k in r["gap"])


if __name__ == "__main__":
    a = sys.argv[1:]; SHOW = float(a[a.index("--露") + 1]) if "--露" in a else SHOW; B = Q.Body(a[0]); F = frames(B, a[1]); rest = B.rest[:, :3, :3]; rest = rest / np.linalg.norm(rest, axis=1, keepdims=True); hilt, blade = shape(B); src = json.load(open(a[a.index("--从") + 1], encoding="utf-8")) if "--从" in a else dict(mouth=S.BACK[0], d=S.BACK[1], e=S.BACK[2], guard=S.GRIP)
    M0, d0, e0 = np.array(src["mouth"], float), S.unit(src["d"]), np.array(src["e"], float); k = (B.rest[B.at["neck"]][1, 3]) / 1.4497 if "neck" in B.at else 1.0; M0[2] *= k; print("原来那样摆在这副身子上——", words(score(B, F, rest, hilt, blade, (M0, d0, e0), True)[1])); best = None
    for dz in (0.0, -0.02, 0.02):
        for mx in np.arange(M0[0] - 0.06, M0[0] + 0.07, 0.005):
            for dx in np.arange(-0.10, 0.161, 0.02):
                p = (np.array([mx, M0[1], M0[2] + dz]), S.unit([dx, d0[1], d0[2]]), e0); c = score(B, F, rest, hilt, blade, p) + abs(dz) * 20; best = min(best or (9e9, None), (c, (mx, dx, dz)), key=lambda q: q[0])
    mx, dx, dz = best[1]
    for x in np.arange(mx - 0.005, mx + 0.0051, 0.00125):
        for y in np.arange(dx - 0.02, dx + 0.0201, 0.005): p = (np.array([x, M0[1], M0[2] + dz]), S.unit([y, d0[1], d0[2]]), e0); c = score(B, F, rest, hilt, blade, p) + abs(dz) * 20; best = min(best, (c, (x, y, dz)), key=lambda q: q[0])
    x, y, dz = best[1]; d = S.unit([y, d0[1], d0[2]]); e = S.unit(e0 - d * (e0 @ d)); M = np.array([x, M0[1], M0[2] + dz]); print("重新贴过——", words(score(B, F, rest, hilt, blade, (M, d, e), True)[1])); new = dict(src, mouth=[round(float(v), 4) for v in M], d=[round(float(v), 4) for v in d], e=[round(float(v), 4) for v in e], strap=[[round(front(B, y, z) + 0.034, 3), y, z] for y, z in ((-0.005, 1.275), (0.095, 1.115))]); print(json.dumps({q: new[q] for q in ("mouth", "d", "e", "strap")}))
    if len(a) > 2 and not a[2].startswith("--"): json.dump(new, open(a[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
