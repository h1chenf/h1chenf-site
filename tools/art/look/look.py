# -*- coding: utf-8 -*-
"""look.py：一张截图够不够“一幅画”，照同一个目录的 README.md 量。只要 Python 加 PIL、numpy。
  python3 -I look.py 图.png 图2.png …            一张一行，哪条没过写在后头
  python3 -I look.py 夹子/ --bing 出图.jpg        整个夹子一起量，拼成一张：原图、眯眼看、黑灰亮三块
  --ren 左,上,右,下   主角那个框（像素，按原图），写了才量“人衬在亮上”；多张图共用同一个框
  --wu               屋里、塔里、地底：黑可以占到六成半，天亮不亮、黑偏不偏不管
数是照残石古亭定的（用户点过头的那张）。过了数不等于好看，没过一定有毛病。"""
import sys, os, glob
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

LO, HI = 1.6, 4.0                      # 黑、灰、亮从哪儿分，0 到 10 格
L = lambda im: np.asarray(im.convert("L"), float) / 25.5


def parts(M, least):
    """连成一块的：[(占整张几成, 重心 x, 重心 y, 那一块)]，大的在前。"""
    h, w = M.shape; seen = np.zeros_like(M, bool); out = []
    for y0, x0 in zip(*np.nonzero(M)):
        if seen[y0, x0]: continue
        st = [(y0, x0)]; seen[y0, x0] = True; ys = []; xs = []
        while st:
            y, x = st.pop(); ys.append(y); xs.append(x)
            for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= a < h and 0 <= b < w and M[a, b] and not seen[a, b]: seen[a, b] = True; st.append((a, b))
        if len(ys) >= least * h * w: out.append((len(ys) / (h * w), float(np.mean(xs)) / w, float(np.mean(ys)) / h, (np.array(ys), np.array(xs))))
    return sorted(out, key=lambda t: -t[0])


def look(path, ren=None, wu=False):
    im = Image.open(path).convert("RGB"); W, H = im.size; V = L(im); r = {}; bad = []
    sq = im.convert("L").resize((160, 90), Image.BOX).filter(ImageFilter.GaussianBlur(2.2)); S = L(sq); t = np.digitize(S, [LO, HI])
    # 一、几块大形
    n = sum(len(parts(t == k, .012)) for k in (0, 1, 2)); r["大形"] = n
    if not 3 <= n <= 8: bad.append("一：%d 块大形，%s" % (n, "太碎" if n > 8 else "太空"))
    # 二、拉不拉得开
    gray = float(((S > 2) & (S < 4)).mean()); blk = float((V < 1).mean()); lo, hi = np.percentile(S, [2, 98]); r["灰"], r["黑"], r["最暗最亮"] = round(gray, 2), round(blk, 2), (round(float(lo), 1), round(float(hi), 1))
    if gray > .35: bad.append("二：中间灰 %d%%，发闷（不过 35%%）" % round(gray * 100))
    if not .18 <= blk <= (.65 if wu else .42): bad.append("二：黑 %d%%（要 18 到 %d%%）" % (round(blk * 100), 65 if wu else 42))
    if not wu and hi < 5.4: bad.append("二：最亮的一片才 %.1f 格，天不够亮（要 5.5 往上）" % hi)
    # 三、黑是不是一块有形的东西；底下空着的不算
    dead = 0
    for y in range(89, -1, -1):
        if S[y].mean() < 1.7 and S[y].std() < .22: dead += 1
        else: break
    r["底下空"] = round(dead / 90, 2); B = t == 0; B[90 - dead:] = False; big = parts(B, .01); r["压得住的黑"] = round(big[0][0], 2) if big else 0
    # 偏不偏只看脚线以上（人的脚在底边往上三成），水里的倒影不算
    if dead / 90 > .10: bad.append("三：底下 %d%% 是一条空黑边" % round(dead / .9))
    if not big or big[0][0] < .08: bad.append("三：没有一块压得住的黑")
    o = []
    for top in (HI, 2.0):                                      # 连灰带黑算一遍，只算黑再算一遍，哪个偏得多听哪个
        d = np.clip(top - S, 0, None); d[min(90 - dead, 66):] = 0; o.append(float((d.sum(0) * (np.arange(160) + .5)).sum() / max(d.sum(), 1e-6) / 160 - .5))
    off = max(o, key=abs); r["黑偏"] = round(off, 2)
    if not wu and abs(off) < .03: bad.append("三：黑的正正压在当中，没有轻重")
    # 四、最亮只有一处
    q = L(im.resize((480, 270), Image.BOX)); bs = parts(q > 8, 4 / q.size); ov = float((V > 8).mean()); r["过8格"] = round(ov * 100, 2)
    if ov > .006: bad.append("四：过 8 格的占 %.1f%%，太多（不过 0.6%%）" % (ov * 100))
    if bs:
        a = np.array([b[:3] for b in bs]); c = (a[:, :1] * a[:, 1:]).sum(0) / a[:, 0].sum(); sp = float((a[:, 0] * np.hypot(a[:, 1] - c[0], (a[:, 2] - c[1]) * 9 / 16)).sum() / a[:, 0].sum()); r["亮在"] = (round(float(c[0]), 2), round(float(c[1]), 2))
        if sp > .06: bad.append("四：最亮的散在好几处")
    # 五、横杠
    G = np.asarray(im.convert("L").resize((320, 180), Image.BOX).filter(ImageFilter.GaussianBlur(3)), float); gy, gx = np.gradient(G); m = np.hypot(gx, gy); an = np.degrees(np.arctan2(np.abs(gx), np.abs(gy))); m = np.where(m > np.percentile(m, 80), m, 0); s = m.sum() + 1e-9
    hz, vt = float(m[an < 20].sum() / s), float(m[an > 70].sum() / s); xi = 1 - hz - vt; r["横竖斜"] = (round(hz, 2), round(vt, 2), round(xi, 2))
    if hz > .55: bad.append("五：横边 %d%%，一条一条的（不过 55%%）" % round(hz * 100))
    if xi < .28 and vt < .40: bad.append("五：斜边只有 %d%%，缺一样大东西斜着穿过去" % round(xi * 100))
    # 七、人衬在亮上
    if ren:
        x0, y0, x1, y1 = ren; w = x1 - x0; h = y1 - y0; me = float(np.median(V[y0 + h // 6:y1 - h // 8, x0 + w // 3:x1 - w // 3])); bg = [float(np.median(q)) for q in (V[y0:y1, max(0, x0 - w):x0], V[y0:y1, x1:min(W, x1 + w)]) if q.size]; r["人"], r["人身后"] = round(me, 1), tuple(round(b, 1) for b in bg)
        if min(bg) - me < 2.0: bad.append("七：人身后只比人亮 %.1f 格（要 2 往上）" % (min(bg) - me))
    return r, bad, im, sq, t


def font(n):
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf", "C:/Windows/Fonts/msyh.ttc"):
        try: return ImageFont.truetype(p, n)
        except OSError: pass
    return ImageFont.load_default()


def panel(rows, out, w=560):
    h = w * 9 // 16; pad = 12; txt = 74; f = font(17); S = Image.new("RGB", (w * 3 + pad * 4, (h + txt) * len(rows) + pad), (22, 22, 22)); d = ImageDraw.Draw(S)
    for i, (name, r, bad, im, sq, t) in enumerate(rows):
        y = pad + i * (h + txt); S.paste(im.resize((w, h), Image.LANCZOS), (pad, y)); S.paste(sq.resize((w, h), Image.BICUBIC).convert("RGB"), (pad * 2 + w, y))
        S.paste(Image.fromarray(np.array([18, 105, 225], "uint8")[t]).resize((w, h), Image.NEAREST).convert("RGB"), (pad * 3 + w * 2, y))
        d.text((pad, y + h + 4), "%s   %s" % (name, "数都过了" if not bad else "%d 处没过" % len(bad)), font=f, fill=(240, 240, 240)); d.text((pad, y + h + 28), "    ".join(bad)[:150], font=font(15), fill=(205, 170, 120))
    S.save(out, quality=90)


if __name__ == "__main__":
    a = sys.argv[1:]; ren = None; out = None; wu = "--wu" in a; a = [x for x in a if x != "--wu"]
    for k in ("--ren", "--bing"):
        if k in a:
            i = a.index(k); v = a[i + 1]; del a[i:i + 2]
            if k == "--ren": ren = [int(x) for x in v.split(",")]
            else: out = v
    fs = [];
    for p in a: fs += sorted(glob.glob(os.path.join(p, "*.png")) + glob.glob(os.path.join(p, "*.jpg"))) if os.path.isdir(p) else [p]
    rows = []
    for p in fs:
        r, bad, im, sq, t = look(p, ren, wu); n = os.path.splitext(os.path.basename(p))[0]; rows.append((n, r, bad, im, sq, t)); print(n, "过了" if not bad else "没过 %d 处" % len(bad)); print("   ", r)
        for b in bad: print("    -", b)
    if out: panel(rows, out)
