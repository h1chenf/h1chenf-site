"""量五道关里能在云端量的几样。跑得动要在真显卡上量，用 pc/量帧.ps1。
  blender-py gates.py 录 目录 [房=米] [纵深 0 压平 1 留一点]      每一档录两段（没显卡的机器十来分钟，分几份同时跑）
  blender-py gates.py 量 目录              录好的：抖不抖、压成视频还剩几成、眼睛歇的地方占几成、极亮占几成"""
import glob, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {"打光3D_无线": "0,1,0,1,1", "打光3D_灯边": "0,1,1,1,1", "打光3D_铺满": "0,1,2,1,1", "像素60_无线": "1,0,0,1,1", "像素60_灯边": "1,0,1,1,1",
        "像素90_无线": "1,1,0,1,1", "像素90_灯边": "1,1,1,1,1", "像素90_铺满": "1,1,2,1,1", "像素120_无线": "1,2,0,1,1", "像素120_灯边": "1,2,1,1,1", "像素120_铺满": "1,2,2,1,1"}
KBPS = (3000, 6000)                                    # 我取的两档，不是哪家网站的规定
LUMA = np.array([.0722, .7152, .2126], np.float32) / 25.5


def record(out, at="空壳静海=9", deep="1"):
    room, go = at.split("=")

    def one(kv):
        subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24", os.path.join(HERE, "../../bin/godot"), "--rendering-driver", "opengl3", "--path", HERE, "--resolution", "1920x1080", "--",
                        "--size", "1920x1080", "--room", room, "--deep", deep, "--go", go, "--set", kv[1], "--roll", f"{out}/{kv[0]}", "--slow", "8", "--run", "36", "--zoom"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("录完", kv[0], flush=True)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, SETS.items()))


def steady(files):
    """镜头每格只挪四分之一像素，画面该匀着变；连着三格的二阶差就是闪。除以画面自己的反差，几档才好比"""
    g = [cv2.resize(cv2.imread(f, 0), (1920, 1080), interpolation=cv2.INTER_NEAREST).astype(np.float32) for f in files[1:]]
    d = np.mean([np.abs(p - 2 * q + r) for p, q, r in zip(g, g[1:], g[2:])], 0)
    return round(float(d.mean() / g[0].std() * 100), 2), round(float((d > 12).mean() * 100), 2)


def squeeze(d, n, k):
    mp4 = f"{d}/压_{k}.mp4"
    ff = lambda *q: subprocess.run(["ffmpeg", "-y", "-v", "error", *q], check=True)
    ff("-framerate", "60", "-i", f"{d}/run/%04d.png", "-vf", "scale=1920:1080:flags=neighbor", "-c:v", "libx264", "-preset", "medium", "-b:v", f"{k}k", "-maxrate", f"{int(k * 1.5)}k", "-bufsize", f"{k}k", "-pix_fmt", "yuv420p", mp4)
    i = n * 3 // 4
    ff("-i", mp4, "-vf", f"select=eq(n\\,{i})", "-frames:v", "1", f"{d}/压_{k}.png")
    p, q = [cv2.resize(cv2.imread(f, 0), (1920, 1080), interpolation=cv2.INTER_NEAREST).astype(np.float32) for f in (f"{d}/run/{i:04d}.png", f"{d}/压_{k}.png")]
    fine = lambda t: np.abs(t - cv2.GaussianBlur(t, (0, 0), 1.5)).mean()
    return round(float(fine(q) / fine(p)), 2)


def rest(f):
    """重打光那条串 check.py 规范 的量法：小块里几乎没起伏的算眼睛歇的地方，docs/08 要一半以上；极亮 docs/08 要 3–5% 以内"""
    v = cv2.resize(cv2.imread(f), (1344, 768), interpolation=cv2.INTER_AREA).astype(np.float32) @ LUMA
    flat = np.sqrt(np.maximum(cv2.blur(v * v, (24, 24)) - cv2.blur(v, (24, 24)) ** 2, 0))
    return round(float((flat < .35).mean() * 100)), round(float((v > 8.8).mean() * 100), 2)


def zooms(d):
    """镜头推近、拉远时闪不闪，和平着挪用同一个量法；文件夹名是推近到百分之几"""
    return {k.rsplit("_", 1)[1]: steady(sorted(glob.glob(f"{k}/*.png"))) for k in sorted(glob.glob(f"{d}/zoom_*"))}


def measure(out):
    def one(d):
        run, slow = sorted(glob.glob(f"{d}/run/*.png")), sorted(glob.glob(f"{d}/slow/*.png"))
        return dict(name=os.path.basename(d), shake=steady(slow), zoom=zooms(d), fine=[squeeze(d, len(run), k) for k in KBPS], rest=rest(run[-1]))
    with ThreadPoolExecutor(2) as ex:
        rows = list(ex.map(one, [f"{out}/{k}" for k in SETS if os.path.isdir(f"{out}/{k}/run")]))
    json.dump(rows, open(f"{out}/量出来的数.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows:
        print(f"{r['name']}　闪 {r['shake'][0]}，看得出在跳的点 {r['shake'][1]}%　压到 3000／6000 kbps 细节还剩 {r['fine'][0]}／{r['fine'][1]}　歇的地方 {r['rest'][0]}%，极亮 {r['rest'][1]}%")
        print("　　推拉：" + "，".join(f"{k}% 闪 {v[0]}、跳 {v[1]}%" for k, v in r["zoom"].items()))


if __name__ == "__main__":
    if sys.argv[1] == "录":
        record(*sys.argv[2:])
    else:
        measure(sys.argv[2])
