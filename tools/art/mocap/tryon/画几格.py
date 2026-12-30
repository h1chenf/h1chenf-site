"""把演过的几格画成侧影拼一张，看毛病在哪儿。

    python 画几格.py 模型.glb 记账文件夹 出.png 段名:格,格,格 [段名:格~格~隔几格 …] [--色] [--后面] [--钉住] [--高 1.9] [--宽 1.5]
    python 画几格.py 模型.glb 记账文件夹 出.png --毛病 量出来的文件夹            把“量一遍.py”说不过的那几格画出来

--色 把刀、下摆、腿、胳膊分开上色（平时全黑，跟游戏里一样）；--后面 旁边再画一个从背后看的。
--钉住 镜头不跟人，停在这一排头一格的地方，地上一小格十厘米：脚滑没滑、人往没往回退，一格一格比着看得出来。人走得远就把 --宽（一格几米）加大。"""
import importlib, json, os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); Q = importlib.import_module("量一遍")
FONT = next((p for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.exists(p)), None)
TINT = {"头": (52, 52, 58), "身子": (30, 30, 34), "下摆": (74, 78, 92), "右上臂": (96, 84, 70), "右小臂": (150, 128, 96), "左上臂": (58, 70, 60), "左小臂": (74, 104, 82), "右腿": (120, 72, 66), "左腿": (84, 52, 52), "柄": (214, 150, 60), "刀身": (190, 60, 48)}


def draw(B, L, more, tint=False, behind=False, px=200, w=1.5, high=2.0, ss=3, pin=None):
    """一格一张。px 一米几个像素。脸朝哪边照游戏里的来。pin = 镜头钉在哪：房间里的左右、地多高（米）。"""
    v, M = B.pose(L, more[:2], more[4]); hip = M[B.at["hips"]][:, 3]; face = more[3] if not behind else 1; P = px * ss; W, H = int(w * P), int((high + 0.12) * P); I = Image.new("RGB", (W, H), (134, 142, 150)); D = ImageDraw.Draw(I); g = H - int(0.12 * P); D.rectangle((0, g, W, H), fill=(92, 98, 104))
    h = (v[:, 0] - hip[0]) * face if not behind else v[:, 2]; up = more[2]
    if pin and not behind:
        h = v[:, 0] * face + more[6] - pin[0]; up += more[7] - pin[1]
        for k in range(int(np.ceil((pin[0] - w / 2) * 10)), int((pin[0] + w / 2) * 10) + 1): x = (k / 10 - pin[0] + w / 2) * P; D.line((x, g, x, g + (0.03 if k % 5 else 0.07) * P), fill=(190, 196, 200), width=ss)
    a = np.stack([h * P + W * 0.5, g - (v[:, 1] + up) * P], 1); F = B.m["F"]; dep = (v[:, 2] if not behind else -v[:, 0])[F].mean(1); od = np.argsort(dep) if tint or behind else range(len(F))
    for k in od: D.polygon([tuple(a[j]) for j in F[k]], fill=TINT[Q.GROUPS[B.part[k]]] if tint else (10, 10, 12))
    return I.resize((W // ss, H // ss), Image.LANCZOS)


def main(a):
    glb, rec, out = a[:3]; B = Q.Body(glb); J = json.load(open(os.path.join(rec, "记账.json"), encoding="utf-8")); D = np.fromfile(os.path.join(rec, "记账.bin"), np.float32).reshape(-1, J["each"]); n = len(J["bones"]) * 7; o = [J["bones"].index(b) for b in B.m["joints"]]; S = {s["name"]: s for s in J["segs"]}; tint, back = "--色" in a, "--后面" in a
    high, wide = [float(a[a.index(k) + 1]) if k in a else v for k, v in (("--高", 1.9), ("--宽", 1.5))]; rows = []
    if "--毛病" in a:
        for k, words, unit, nm, t, v, old in json.load(open(os.path.join(a[a.index("--毛病") + 1], "毛病.json"), encoding="utf-8")): rows.append(("%s：%s 第 %d 格 %.1f%s%s" % (words, nm, t, v, unit, "" if old is None else "（现在这副 %.1f）" % old), nm, [min(max(t + d, 0), S[nm]["n"] - 1) for d in (-6, -3, 0, 3, 6)]))
        tint = True
    for q in (x for x in a[3:] if ":" in x and not x.startswith("--")):
        nm, t = q.split(":"); f = []
        for x in t.split(","): y = [int(z) for z in x.split("~")]; f += [y[0]] if len(y) == 1 else list(range(y[0], y[1] + 1, y[2] if len(y) > 2 else 1))
        rows.append((nm, nm, f))
    pin = lambda nm, fr: (D[S[nm]["from"] + fr[0], n + 6] + D[S[nm]["from"] + fr[0], n + 3] * wide * 0.2, min(D[S[nm]["from"] + k, n + 7] for k in fr)) if "--钉住" in a else None          # 人先站在画面靠后的地方，往前走得开
    pics = [(t, [(k, [draw(B, D[S[nm]["from"] + k, :n].reshape(-1, 7)[o].astype(float), D[S[nm]["from"] + k, n:], tint, b, w=wide, high=high, pin=pin(nm, fr)) for b in ((False, True) if back else (False,))]) for k in fr]) for t, nm, fr in rows]
    if not pics: print("没有要画的：全过了"); return
    w, h = pics[0][1][0][1][0].size; each = w * (2 if back else 1); C = Image.new("RGB", (max(len(p[1]) for p in pics) * each, (h + 26) * len(pics)), (24, 26, 28)); T = ImageDraw.Draw(C); f = ImageFont.truetype(FONT, 17) if FONT else None
    for r, (t, fs) in enumerate(pics):
        T.text((6, r * (h + 26) + 3), t, font=f, fill=(255, 226, 150))
        for c, (k, im) in enumerate(fs):
            for j, i in enumerate(im): C.paste(i, (c * each + j * w, r * (h + 26) + 26))
            T.text((c * each + 6, r * (h + 26) + 30), str(k), font=f, fill=(30, 34, 40))
    C.save(out); print(out, C.size)


if __name__ == "__main__": main(sys.argv[1:])
