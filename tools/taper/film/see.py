"""看不看得清：拿 shoot.gd --strip 连拍的图，量主角的身子、刀和背后各差几格。

    python see.py <连拍的文件夹> [--out 对照图.jpg]

每一张 xx_01.png 旁边有一张 xx_01_位.png（红 = 身子，绿 = 刀，蓝 = 敌人）。沿着身子和刀的外边一圈，
一个点一个点比：边里头 6 像素内有多暗，边外头 4 到 14 像素有多亮（先跳过抗锯齿和颗粒那一两像素），差几格。
格 = 规范 08 的 0 到 10（L*/10）。规范要主角身后至少亮 2 格；差不到 1 格就是看不出边。
“看得清”按这一圈里差够 2 格的占几成算；差 1 到 2 格算勉强。
"""
import argparse, glob, os, sys
import cv2
import numpy as np


def grey_steps(bgr):
    """屏幕上的颜色 → 0 到 10 格。"""
    x = bgr[..., ::-1].astype(np.float32) / 255.0
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return (116 * f - 16) / 10.0


def mean_in(v, m, r):
    """只在 m 里头取的局部平均，和那一块里有没有东西可取。"""
    k = (2 * r + 1, 2 * r + 1)
    a = cv2.blur((v * m).astype(np.float32), k)
    b = cv2.blur(m.astype(np.float32), k)
    return a / np.maximum(b, 1e-6), b > 1e-3


def edge(v, part, whole, s):
    """part 外边那一圈每个点差几格。whole = 人和刀合起来（刀贴着身子的那段不算边）。"""
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    p = part.astype(np.uint8)
    w = whole.astype(np.uint8)
    rim = cv2.dilate(w, k(1)) - w                         # 整个人外头第一圈
    rim &= cv2.dilate(p, k(2))                            # 只要挨着这一样东西的
    inside, ok1 = mean_in(v, p.astype(np.float32), max(int(6 * s), 2))
    far = 1 - cv2.dilate(w, k(max(int(3 * s), 1)))
    outside, ok2 = mean_in(v, far.astype(np.float32), max(int(12 * s), 4))
    at = (rim > 0) & ok1 & ok2
    return at, outside - inside, outside, inside


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out")
    a = ap.parse_args()
    shots = sorted(p for p in glob.glob(os.path.join(a.dir, "*.png")) if not p.endswith("_位.png") and os.path.exists(p[:-4] + "_位.png"))
    if not shots:
        sys.exit("没有连拍的图：" + a.dir)
    tiles = []
    print("%-16s %6s %6s %6s %6s   %6s %6s   %6s %6s   %6s" % ("哪一张", "身清", "身勉强", "腿清", "腿勉强", "刀清", "刀勉强", "身子", "身后", "敌清"))
    for p in shots:
        img = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
        where = cv2.imdecode(np.fromfile(p[:-4] + "_位.png", np.uint8), cv2.IMREAD_COLOR)
        s = img.shape[0] / 1080.0
        v = grey_steps(cv2.GaussianBlur(img, (0, 0), 1.2 * s))            # 颗粒不算
        body, blade, foe = where[..., 2] > 127, where[..., 1] > 127, where[..., 0] > 127
        whole = body | blade
        ys = np.where(body.any(1))[0]
        knee = ys.max() - 0.27 * (165 * s) if len(ys) else 0              # 膝盖以下：人高约 165 像素，脚往上两成七
        out = img.copy()
        row = []
        for part, name in ((body, "身"), (blade, "刀"), (foe, "敌")):
            if part.sum() < 30:
                row += [None] * (4 if name == "身" else 2)
                continue
            at, d, o, i = edge(v, part, whole if name != "敌" else foe, s)
            yy, xx = np.where(at)
            dv = d[at]
            share = lambda sel: (float((dv[sel] >= 2).mean()), float(((dv[sel] >= 1) & (dv[sel] < 2)).mean())) if sel.any() else (float("nan"),) * 2
            if name == "身":
                row += [*share(yy < knee), *share(yy >= knee)]
                inn, out_ = float(np.median(v[body])), float(np.median(o[at]))
            else:
                row += [*share(np.ones(len(yy), bool))]
            for y, x, q in zip(yy, xx, dv):
                c = (90, 220, 90) if q >= 2 else ((60, 200, 250) if q >= 1 else (60, 60, 255))
                cv2.circle(out, (int(x), int(y)), max(int(1.2 * s), 1), c, -1)
        f = lambda q: "   没有" if q is None else "%5.0f%%" % (q * 100)
        print("%-16s %s %s %s %s   %s %s   %6.2f %6.2f   %s" % (os.path.basename(p)[:-4], f(row[0]), f(row[1]), f(row[2]), f(row[3]), f(row[4]), f(row[5]), inn, out_, f(row[6]) if len(row) > 6 else "没有"))
        cx, cy = (int(np.where(whole.any(0))[0].mean()), int(ys.mean())) if len(ys) else (img.shape[1] // 2, img.shape[0] // 2)
        w, h = int(420 * s), int(330 * s)
        x0, y0 = int(np.clip(cx - w // 2, 0, img.shape[1] - w)), int(np.clip(cy - h * 0.62, 0, img.shape[0] - h))
        tiles.append(np.vstack([img[y0:y0 + h, x0:x0 + w], out[y0:y0 + h, x0:x0 + w]]))
    if a.out:
        cols = min(len(tiles), 6)
        while len(tiles) % cols:
            tiles.append(np.zeros_like(tiles[0]))
        sheet = np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])
        cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(a.out)
        print("对照图", a.out, sheet.shape[1], "x", sheet.shape[0], "　绿 = 差够 2 格，黄 = 1 到 2 格，红 = 不到 1 格")


if __name__ == "__main__":
    main()
