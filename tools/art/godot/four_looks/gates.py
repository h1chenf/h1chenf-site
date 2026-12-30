"""五道关里能在云端量的三道：看得清、动起来稳、发得出去。跑得动用 pc/量帧.ps1 在真显卡上量，做得起是人记的账。
先录：godot --path . -- --size 1920x1080 --roll 目录
再量：blender-py gates.py 目录 [--kbps 3000,6000] [--floor 0.835]
结果打在屏幕上，也写进 目录/量出来的数.json；压过的样子和原样并排，存成 目录/画面名/压_码率.png。"""
import argparse, glob, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np

a = argparse.ArgumentParser()
a.add_argument("dir")
a.add_argument("--kbps", default="3000,6000", help="压成多少码率，我取的两档，不是哪家网站的规定")
a.add_argument("--floor", type=float, default=.835, help="人走的那条线在画面的几成高")
a = a.parse_args()

WIDTH, REACH, RUN = 18.67, 3.0, 4.5                  # 和 main.gd 一样：一屏多宽、镜头挪多远、多快
HERO, TALL = 1.75, 2                                  # 人高（米）；人和身后至少差几档


def value(bgr):
    """8 位图 → docs/08 的 0–10 明暗"""
    c = bgr.astype(np.float32) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([.0722, .7152, .2126], np.float32)
    return np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y) / 10


def clear(files):
    """黑剪影的人站在哪都要看得清：每 2 米量一次，他上身那一块身后有多亮。人是 0 档，身后就要够 2 档"""
    out, im = [], cv2.imread(files[len(files) // 2])
    h, w = im.shape[:2]
    x0 = min(-REACH + RUN / 60 * (len(files) // 2), REACH)
    m = w / WIDTH
    for x in np.arange(-7, 7.1, 2):
        u, v = w / 2 + (x - x0) * m, a.floor * h
        if .3 * m < u < w - .3 * m:
            box = im[int(v - HERO * m):int(v - HERO * .5 * m), int(u - .3 * m):int(u + .3 * m)]
            out.append((round(float(x), 1), round(float(np.median(value(box))), 2)))
    return out


def steady(files):
    """镜头每格只挪四分之一像素，画面该一点一点匀着变。连着三格的二阶差就是闪：0 是一点不闪。
    除以画面自己的反差，明暗不一样的画法才好比。只抓得到闪和跳；纸纹跟不跟着爬要看录像"""
    g = [cv2.imread(f, 0).astype(np.float32) for f in files]
    d = np.mean([np.abs(p - 2 * q + r) for p, q, r in zip(g, g[1:], g[2:])], 0)
    return dict(shake=round(float(d.mean() / g[0].std() * 100), 3), worst=round(float(np.percentile(d, 99.9)), 1))


def squeeze(d, n, k):
    """压一遍再解开，和原样比。SSIM 越靠近 1 越好；细节是还剩几成的细碎反差"""
    mp4 = f"{d}/压_{k}.mp4"
    ff = lambda *q: subprocess.run(["ffmpeg", "-y", "-v", "error", *q], check=True, capture_output=True, text=True)
    ff("-framerate", "60", "-i", f"{d}/run/%04d.png", "-c:v", "libx264", "-preset", "medium", "-b:v", f"{k}k", "-maxrate", f"{int(k * 1.5)}k", "-bufsize", f"{2 * k}k", "-pix_fmt", "yuv420p", mp4)
    i = n * 3 // 4
    ff("-i", mp4, "-vf", f"select=eq(n\\,{i})", "-frames:v", "1", f"{d}/压_{k}_一格.png")
    p, q = cv2.imread(f"{d}/run/{i:04d}.png"), cv2.imread(f"{d}/压_{k}_一格.png")
    os.remove(f"{d}/压_{k}_一格.png")
    g, r = [cv2.cvtColor(t, cv2.COLOR_BGR2GRAY).astype(np.float32) for t in (p, q)]
    fine = lambda t: np.abs(t - cv2.GaussianBlur(t, (0, 0), 1.5)).mean()
    B = lambda t: cv2.GaussianBlur(t, (0, 0), 1.5)
    mg, mr = B(g), B(r)
    s = ((2 * mg * mr + 6.5) * (2 * (B(g * r) - mg * mr) + 58.5) / ((mg ** 2 + mr ** 2 + 6.5) * (B(g * g) - mg ** 2 + B(r * r) - mr ** 2 + 58.5))).mean()
    h, w = g.shape
    y, x = h // 3, w // 2 - w // 4
    cv2.imwrite(f"{d}/压_{k}.png", np.hstack([t[y:y + h // 2, x:x + w // 2] for t in (p, q)]))
    return dict(kbps=k, ssim=round(float(s), 3), fine=round(float(fine(r) / fine(g)), 2))


def one(d):
    run, slow = sorted(glob.glob(f"{d}/run/*.png")), sorted(glob.glob(f"{d}/slow/*.png"))
    return dict(look=os.path.basename(d), clear=clear(run), steady=steady(slow), squeeze=[squeeze(d, len(run), int(k)) for k in a.kbps.split(",")])


if __name__ == "__main__":
    dirs = [d for d in sorted(glob.glob(f"{a.dir}/*")) if os.path.isdir(f"{d}/run")]
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(one, dirs))
    json.dump(res, open(f"{a.dir}/量出来的数.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res:
        low = [f"{x:+g} 米只有 {v}" for x, v in r["clear"] if v < TALL]
        print("==", r["look"])
        print("看得清：人身后", " ".join(str(v) for _, v in r["clear"]), "档。", "都过两档" if not low else "没过：" + "，".join(low))
        print("动起来稳：闪", r["steady"]["shake"], "，最厉害的地方差", r["steady"]["worst"], "级（满 255）")
        for q in r["squeeze"]:
            print(f"发得出去：{q['kbps']} kbps，像原样 {q['ssim']}，细节还剩 {q['fine']}")
