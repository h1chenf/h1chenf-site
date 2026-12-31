"""改了 loco.py、loco_air.py，先别打包：整套走跑跳闪在这儿算一遍，一分钟，看哪几段变了、迈步的脚拖不拖地，再画成黑影子前后比。

    python 没打包先看.py 算 仓库 出.pkl                    整套三百多段，每格两只脚的脚跟、脚掌、脚尖在哪，胯多高，膝盖弯多少
    python 没打包先看.py 比 改前.pkl 改后.pkl [几厘米]      哪几段一点没变、哪几段胯跟着动了；贴着地往前蹭了这么多厘米以上的，前后并排（默认 12）；脚和膝盖抽得比原来厉害的
    python 没打包先看.py 画 出.png 改前仓库 改后仓库 段名:格~格~隔几格 …     上一排改前，下一排改后，镜头钉住不动，地上一小格十厘米

两份仓库各算各的，不会互相盖掉（每份存在 /tmp/没打包_…/ 里，改了 loco.py 自己会重算）。
量脚要看**脚尖那一点**（尖）：脚趾会往上折，脚掌抬起来了，脚尖还可以一直贴着地。12-30 只看脚掌那根骨头，“拖着脚尖走”漏过一回。
本来就该贴着地的，不用管：刹R、刹L、影穿的后脚，各样的“闪”，半空里的（跳、跨、…转24）。"""
import hashlib, os, pickle, subprocess, sys, tempfile, time
import numpy as np
NEAR = 0.8                                  # 最低那一点离地多少厘米以内算贴着


def lib(repo):
    """这份仓库的整套段。存处跟别的仓库分开。"""
    repo = os.path.abspath(repo); home = "/tmp/没打包_" + hashlib.md5(repo.encode()).hexdigest()[:8]; os.makedirs(home, exist_ok=True)
    os.environ["HOME"] = home; sys.path.insert(0, repo + "/tools/art/blender/anim"); os.chdir(repo + "/tools/art/blender/anim")
    import loco_lib
    return loco_lib.Lib.cached()


def feet(repo, out):
    out = os.path.abspath(out); t0 = time.time(); L = lib(repo); import loco as LO; from body3 import Z
    r, K, D = L.m.r, L.m.k, {}
    for nm, c in L.clips.items():
        q = {}
        for sd in "RL":
            i, k, ge, at, knee = r.i["foot_" + sd], r.i["toe_" + sd], K.geom[sd], [], []
            for t in range(c.n):
                st = c.sts[t]; Rf, Rt = st["Rw"][i], st["Rw"][k]; ball = st["head"][i] - Rf @ ge["ank"]             # 骨头已经在走到的地方，不用再加人走了多远
                at.append([(p[0] * 100, (p[2] + c.lift[t]) * 100) for p in (ball + Rf @ ge["heel"], st["head"][k] - Rt @ (Z * LO.TOE_Z), st["head"][k] + Rt @ (ge["toe"] - Z * LO.TOE_Z))])
                a, b, d = (st["head"][r.i[x + "_" + sd]] for x in ("thigh", "shin", "foot")); u, v = a - b, d - b; knee.append(180 - np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))
            q[sd], q["膝" + sd] = np.array(at), np.array(knee)
        q["胯"] = np.array([(c.sts[t]["head"][r.i["hips"]][2] + c.lift[t]) * 100 for t in range(c.n)]); q["圈"] = bool(c.loop); D[nm] = q
    pickle.dump(D, open(out, "wb")); print("%d 段，用了 %.0f 秒，存在 %s" % (len(D), time.time() - t0, out))


def scrape(q, sd):
    """贴着地往前蹭了多少厘米、一格最多多少。踩稳了的（一格挪不到一厘米）不算。"""
    p = q[sd]; low = p[:, :, 1].argmin(1); go = [p[t, j, 0] - p[t - 1, j, 0] for t, j in enumerate(low) if t and p[t, j, 1] < NEAR and not q["圈"]]; go = [v for v in go if v > 1.0]
    return sum(go), max(go, default=0.0)


def compare(a, b, least):
    A, B = [pickle.load(open(x, "rb")) for x in (a, b)]; both = [k for k in A if k in B]; same, moved = 0, []
    for k in sorted(set(A) ^ set(B)): print("只有一边有：" + k)
    for k in list(both):
        if len(A[k]["胯"]) != len(B[k]["胯"]): print("长短变了：%s %d 格 → %d 格（后头的编号都会挪）" % (k, len(A[k]["胯"]), len(B[k]["胯"]))); both.remove(k); continue
        hip, foot = np.abs(A[k]["胯"] - B[k]["胯"]).max(), max(np.abs(A[k][s] - B[k][s]).max() for s in "RL"); same += hip < 1e-3 and foot < 1e-3
        if hip > 0.05: moved.append("%s %.1f" % (k, hip))
    print("一点没变的 %d 段，一共 %d 段。胯跟着动了的（厘米）：%s" % (same, len(both), "、".join(moved) or "没有")); rows = []
    for k in both:
        for s in "RL": (x, _), (y, w) = scrape(A[k], s), scrape(B[k], s); rows.append((max(x, y), "%s %s脚 %.0f → %.0f，现在一格最多 %.1f" % (k, "右左"["RL".index(s)], x, y, w)))
    print("贴着地往前蹭（厘米，改前 → 改后）："); [print("  " + r[1]) for r in sorted(rows, reverse=True) if r[0] >= least]
    print("抽得比原来厉害的：")
    for k in both:
        for s in "RL":
            if len(A[k][s]) < 4: continue
            u, v = [np.linalg.norm(np.diff(D[k][s], 2, axis=0), axis=-1).max() for D in (A, B)]; m, n = [np.abs(np.diff(D[k]["膝" + s], 2)).max() for D in (A, B)]
            if v > u + 2.0 or n > m + 4.0 and n > 14.0: print("  %s %s脚：脚 %.1f → %.1f 厘米，膝盖 %.0f → %.0f 度（都是每格每格）" % (k, "右左"["RL".index(s)], u, v, m, n))


def shapes(repo, out, names):
    L = lib(repo); r = L.m.r; F = np.concatenate([r.T, r.ST + len(r.V)])
    for nm in names:
        c = L.clips[nm]; V = np.array([np.concatenate(r.skin(c.sts[t], c.sts[t]["c"]["fist"])) for t in range(c.n)], np.float32); V[:, :, 2] += np.array(c.lift[:c.n], np.float32)[:, None]
        np.savez(os.path.join(out, nm + ".npz"), V=V, F=F, x=np.array([c.sts[t]["head"][r.i["hips"]][0] for t in range(c.n)]))


def draw(out, before, after, want, px=165, wide=1.7, high=1.05, ss=2):
    from PIL import Image, ImageDraw, ImageFont
    out = os.path.abspath(out); names = [w.split(":")[0] for w in want]; tmp = tempfile.TemporaryDirectory(); dirs = [tmp.name + "/改前", tmp.name + "/改后"]; font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 15); P = px * ss; w, h = int(wide * P), int((high + 0.12) * P); g = h - int(0.12 * P); strips = []
    for d in dirs: os.makedirs(d, exist_ok=True)
    jobs = [subprocess.Popen([sys.executable, "-B", os.path.abspath(__file__), "形", os.path.abspath(r), d] + names) for r, d in zip((before, after), dirs)]          # 两份仓库的模块同名，各开一个进程
    if any([j.wait() for j in jobs]): sys.exit("有一边没算出来")
    for s in want:
        nm, f = s.split(":"); f = [int(x) for x in f.split("~")]; f = range(f[0], f[1] + 1, f[2] if len(f) > 2 else 1); Z = [np.load("%s/%s.npz" % (d, nm)) for d in dirs]; cam = Z[0]["x"][f[0]] + 0.12 * wide
        for z, who in zip(Z, ("改前", "改后")):
            row = Image.new("RGB", (w // ss * len(f), h // ss), (20, 22, 24)); V, F = z["V"], z["F"]
            for c, t in enumerate(f):
                if t >= len(V): break
                I = Image.new("RGB", (w, h), (134, 142, 150)); D = ImageDraw.Draw(I); D.rectangle((0, g, w, h), fill=(92, 98, 104))
                for k in range(int(np.ceil((cam - wide / 2) * 10)), int((cam + wide / 2) * 10) + 1): x = (k / 10 - cam + wide / 2) * P; D.line((x, g, x, g + (0.03 if k % 5 else 0.07) * P), fill=(190, 196, 200), width=ss)
                q = np.stack([(V[t][:, 0] - cam + wide / 2) * P, g - V[t][:, 2] * P], 1); [D.polygon([tuple(q[j]) for j in tri], fill=(10, 10, 12)) for tri in F]
                I = I.resize((w // ss, h // ss), Image.LANCZOS); ImageDraw.Draw(I).text((5, 3), "%s %s 第 %d 格" % (nm, who, t), font=font, fill=(30, 34, 40)); row.paste(I, (c * (w // ss), 0))
            strips.append(row)
    C = Image.new("RGB", (max(i.width for i in strips), sum(i.height for i in strips) + 8 * (len(strips) // 2 - 1)), (235, 235, 233)); y = 0
    for n, i in enumerate(strips): C.paste(i, (0, y)); y += i.height + (8 if n % 2 else 0)
    os.makedirs(os.path.dirname(out), exist_ok=True); C.save(out); print(out, C.size)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "算": feet(a[1], a[2])
    elif len(a) >= 3 and a[0] == "比": compare(a[1], a[2], float(a[3]) if len(a) > 3 else 12.0)
    elif len(a) >= 5 and a[0] == "画": draw(a[1], a[2], a[3], a[4:])
    elif a and a[0] == "形": shapes(a[1], a[2], a[3:])
    else: sys.exit(__doc__)
