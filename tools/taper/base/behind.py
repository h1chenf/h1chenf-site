# -*- coding: utf-8 -*-
"""他走过去会不会糊进黑里：拿一张画面，沿他脚踩的那条线一路量，站在每一处，身后够不够亮。
“看画.py”只量他停着的那一处，这个量他走得到的每一处。0 到 10 格，他自己 0.5：身后不到 1.5 就看不见人了，1.5 到 2.5 是偏暗（主美要的是 2.5 往上）。
  python behind.py <真画面夹子>                                        一张一张全量，镜头照 cam_*.json
  python behind.py 图.png … --cam 正中的x,脚下多高,一屏几米 --he 他停的x   别处来的图：小样、搭了一半的截图。镜头照平时的规矩放
他自己挡住的那一米半量不到，照两边看。"""
import glob, json, math, os, sys
import numpy as np
from PIL import Image
from plots import LOW, UP, height
from overlay import project

LOST, DIM, RUN, TILT = 1.5, 2.5, 4.375, .055
STOP = dict(low=(-42.4, 186.1), up=(16.2, 88.9), shop=(2.4, 10.6))            # 他走得到的两头


def camera(cx, foot, view, he, w, h):
    """平时那样放的镜头：张角 20 度，低头 0.055，人脚在底边往上三成。"""
    d = view / 2 / math.tan(math.radians(10)); near = 1.0
    return dict(cam=[cx, foot + .2 * view + math.sin(TILT) * d, math.cos(TILT) * d], hero=[he, foot, 0.0], size=2 * near * math.tan(math.radians(10)), near=near, off=[0, 0], tilt=-TILT, screen=[w, h], room="")


def walk(path, c):
    """→ [(x, 身后几格)]"""
    # project 出来的是 1920×1080 上的位置，图是别的大小就折过去
    V = np.asarray(Image.open(path).convert("L"), float) / 25.5; h, w = V.shape; k = (w / 1920, h / 1080); z = c["hero"][2]; where = {"upper": "up", "shop": "shop"}.get(c["room"], "low"); out = []
    for x in np.arange(*STOP[where], .1):
        y = c["hero"][1] if where == "shop" else height(x, UP if where == "up" else LOW)
        if abs(x - c["hero"][0]) < .75: continue
        p = project(c, np.array([[x - .22, y + 1.70, z], [x + .22, y + .05, z]]))[:, :2] * k; (x0, y0), (x1, y1) = p
        if x0 < 0 or x1 > w or y0 < 0 or y1 > h: continue
        out.append((float(x), float(np.median(V[int(y0):int(y1) + 1, int(x0):int(x1) + 1]))))
    return out


def runs(rows, lo, hi):
    """身后在 lo 到 hi 格之间、连成一片的几段。不到半米的是经过一根柱子，不算。"""
    seg = []
    for x, v in rows:
        if not lo <= v < hi: continue
        if seg and x - seg[-1][1] < .25: seg[-1][1] = x; seg[-1][2].append(v)
        else: seg.append([x, x, [v]])
    return [s for s in seg if s[1] - s[0] >= .45]


def tell(name, rows):
    """→ 看不见人的一共几米"""
    if not rows: print(name, "他走不到这一屏"); return 0
    lost, dim = runs(rows, -1, LOST), runs(rows, LOST, DIM); print(name, "x %.1f 到 %.1f" % (rows[0][0], rows[-1][0]), "" if lost or dim else "全看得清")
    for word, seg in (("看不见", lost), ("偏暗", dim)):
        for a, b, v in seg: print("    %s：x %.1f 到 %.1f，%.1f 米，跑过去 %.1f 秒，身后 %.1f 格" % (word, a, b, b - a + .1, (b - a + .1) / RUN, float(np.median(v))))
    return sum(b - a + .1 for a, b, _ in lost)


if __name__ == "__main__":
    A = sys.argv[1:]; opt = {}
    for k in ("--cam", "--he"):
        if k in A: i = A.index(k); opt[k] = [float(t) for t in A[i + 1].split(",")]; del A[i:i + 2]
    if not A: sys.exit(__doc__)
    if os.path.isdir(A[0]):
        cams = [c for f in sorted(glob.glob(A[0] + "/cam_*.json")) for c in json.load(open(f))]; bad = sum(tell(c["name"], walk("%s/%s.png" % (A[0], c["name"]), c)) for c in cams); print("看不见人的一共 %.1f 米" % bad)
    else:
        if "--cam" not in opt: sys.exit("别处来的图要写 --cam 正中的x,脚下多高,一屏几米")
        for f in A:
            w, h = Image.open(f).size; cx, foot, view = opt["--cam"]
            if abs(w / h - 16 / 9) > .01: sys.exit("%s 是 %d×%d，不是 16 比 9，对不上镜头" % (f, w, h))
            tell(os.path.basename(f), walk(f, camera(cx, foot, view, opt.get("--he", [-999])[0], w, h)))
