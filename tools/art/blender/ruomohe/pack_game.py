"""濡墨鹤：把烘好的动作帧压成游戏（油画残亭）用的图集和判定表。

输入：anim.py 按决斗镜头烘出来的帧（--ppm 205.714 --light duel --bake 1：每帧 1275×1101 透明图 + 每段一份 json）。
输出（放进工程 oil/art/crane/）：
  <动作>.png       每段动作一张图集，灰度 + 透明（LA）：
                     L = 渲染的明度（乘 LUMA_K，和原来那张静止鹤 crane.png 的明度对齐）
                     A = 覆盖率和“往里离轮廓多远”合在一个字节里（游戏里 crane_figure.gdshader 拆开）：
                         0–100   边上的像素，覆盖率 = A/100
                         100–255 实心像素，离轮廓 1–24 像素（干笔吃边用，和原来 crane_mask 的 B 通道一样）
  crane_anim.json  每段：fps、循环、整段位移、事件、伤害时段；每帧：图集里的框、世界原点在框里的位置、
                   挨打的框（腿 / 身子 / 颈 / 头，米，鹤脚下为原点、朝左）、出手的框、几个关键点（喙尖等，给特效用）。
地面以下裁掉（喙插地就是插进去了）；檐口以上渲的时候就没渲（游戏里还按檐口线再裁一次）。

python3 pack_game.py 帧目录 输出目录 [--ink]
python3 pack_game.py --rehit 输出目录      只按 clips.py 现在的 hits 重算判定（伤害时段、出手框），不重打图集（几秒）
--ink：打图集前每帧先过一遍 inkify.py（毛笔的笔锋：飞白、毛边、拖笔淡墨、脚下洇墨，12-18 起游戏里用的是这一版）。
       四个进程并行，418 帧约 8 分钟。
"""
import json
import math
import os
import sys

from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter

EDGE = 24                 # 往里离轮廓的距离量程（像素），和原来 crane_mask 一样
LUMA_K = 0.82             # 决斗灯下新渲的明度比原来那张 crane.png 亮一点（中位数 35.3 → 29）
TINT = (0.931, 0.986, 1.083)   # 原来 crane.png 的冷色倾向（各通道 / 明度），只存明度，游戏里乘回去
PAD = 2
MAX_W = 4096

KP_KEEP = ("tip", "beak_root", "head", "neck_base", "shoulder", "hips", "kneeF", "ankF", "toeF", "kneeB", "ankB", "toeB")


def inner_distance(mask):
    """mask（bool）里每个像素往里离轮廓多远（8 邻接，封顶 EDGE）：反复 3×3 腐蚀。"""
    cur = Image.fromarray(np.where(mask, 255, 0).astype(np.uint8))
    dist = np.zeros(mask.shape, np.float32)
    for _ in range(EDGE):
        a = np.asarray(cur) > 0
        if not a.any():
            break
        dist += a
        cur = cur.filter(ImageFilter.MinFilter(3))
    return dist


def encode(rgba, ground_row, ink=None):
    """rgba：H×W×4（0..1）。ink：给了就先笔锋化（dict：anchor 髋的像素位置、kp 关键点像素位置、ppm、frame_i）。
    返回 (LA 图 uint8 H×W×2, 不透明的范围 bbox)。"""
    h, w = rgba.shape[:2]
    a = rgba[..., 3].copy()
    # 地面以下裁掉：像素上沿在地面线以下的不要，跨地面线的那一行按覆盖算
    rows = np.arange(h, dtype=np.float32)[:, None]
    ground = np.clip(ground_row - rows, 0.0, 1.0)
    a *= ground
    a[a < 0.004] = 0.0
    rgb = rgba[..., :3]
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    if ink is not None and (a > 0).any():
        import inkify
        ys, xs = np.nonzero(a > 0)
        m = 16
        x0, x1 = max(xs.min() - m, 0), min(xs.max() + m + 1, w)
        y0, y1 = max(ys.min() - m, 0), min(ys.max() + m + 1, h)
        kp = {k: (v[0] - x0, v[1] - y0) for k, v in ink["kp"].items()}
        a2, l2 = inkify.inkify(a[y0:y1, x0:x1], lum[y0:y1, x0:x1], (ink["anchor"][0] - x0, ink["anchor"][1] - y0),
                               ink["ppm"], ground_row - y0, ink["frame_i"], kp=kp)
        a = np.zeros_like(a)
        a[y0:y1, x0:x1] = a2
        lum = lum.copy()
        lum[y0:y1, x0:x1] = l2
        a *= ground
        a[a < 0.004] = 0.0
    lum = lum * LUMA_K
    solid = a >= 0.5
    # 透明处的明度往外补几圈（双线性取样时边上不发黑也不发亮）
    lum = np.where(a > 0.0, lum, 0.0)
    filled = lum.copy()
    have = a > 0.0
    for _ in range(3):
        img = Image.fromarray((filled * 255).astype(np.uint8))
        grown = np.asarray(img.filter(ImageFilter.MaxFilter(3))).astype(np.float32) / 255.0
        filled = np.where(have, filled, grown)
        have = have | (grown > 0)
    dist = inner_distance(solid)
    code = np.where(a < 0.98, np.round(a * 100.0),
                    100.0 + np.round((np.clip(dist, 1.0, EDGE) - 1.0) / (EDGE - 1.0) * 155.0))
    code[a <= 0.0] = 0.0
    la = np.stack([np.clip(np.round(filled * 255.0), 0, 255), np.clip(code, 0, 255)], axis=-1).astype(np.uint8)
    ys, xs = np.nonzero(a > 0.0)
    if len(xs) == 0:
        return la, None
    return la, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def box_pts(pts, grow):
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return [round(min(xs) - grow, 3), round(max(0.0, min(zs) - grow), 3), round(max(xs) + grow, 3), round(max(zs) + grow, 3)]


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def hurt_boxes(kp):
    """挨打的框（米，鹤脚下为原点，画面朝左）。腿 = 膝以下两条腿（修脚攒失衡）；身子；颈；头（喙根以里，喙本身不算）。"""
    legs = [kp[k] for k in ("kneeF", "ankF", "toeF", "kneeB", "ankB", "toeB")]
    leg = box_pts(legs, 0.07)
    leg[3] = round(min(max(kp["kneeF"][1], kp["kneeB"][1]) + 0.22, kp["hips"][1]), 3)
    body = box_pts([kp["shoulder"], kp["hips"], kp["neck_base"]], 0.2)
    neck = box_pts([kp["neck_base"], kp["head"]], 0.08)
    head = box_pts([kp["head"], kp["beak_root"]], 0.12)
    return {"leg": leg, "body": body, "neck": neck, "head": head}


def attack_box(part, kp):
    tip, root = kp["tip"], kp["beak_root"]
    if part == "needle":                     # 悬针急啄：喙尖往上一整根竖针（从檐下扎穿到地，主角站哪儿都挨）
        return box_pts([tip, (tip[0], min(tip[1] + 2.2, kp["head"][1]))], 0.12)
    if part == "beak":                       # 喙的前半截
        return box_pts([lerp(root, tip, 0.45), tip], 0.10)
    if part == "thrust":                     # 点墨：整根喙（刺出去时喙根也在主角那一段，站在 2 米也挨得到）
        return box_pts([root, tip], 0.10)
    if part == "beak_low":                   # 拖笔：整根喙贴地扫，往下一直到地面（跳得过去）
        b = box_pts([root, tip], 0.10)
        b[1] = 0.0
        return b
    if part == "footF":                      # 鹤步连踢：前脚
        return box_pts([kp["ankF"], kp["toeF"]], 0.12)
    if part == "burst":                      # 落墨炸开的墨点：喙尖落地处一圈
        return [round(tip[0] - 0.9, 3), 0.0, round(tip[0] + 0.9, 3), 0.6]
    raise ValueError(part)


def pack(rects):
    """货架式装箱：按高度从高到低一行行排。rects: [(i, w, h)] → {i: (x, y)}, 宽, 高"""
    order = sorted(rects, key=lambda r: (-r[2], -r[1]))
    pos = {}
    x = y = row_h = 0
    width = 0
    for i, w, h in order:
        if x + w > MAX_W:
            y += row_h
            x = row_h = 0
        pos[i] = (x, y)
        x += w
        row_h = max(row_h, h)
        width = max(width, x)
    return pos, width, y + row_h


def atk_of(hits, kp, t0, fps):
    atk = []
    for hdef in hits:
        if t0 + 1.0 / fps > hdef["t0"] and t0 < hdef["t1"] + 1e-6:
            part = "needle" if hdef["id"] == "xuanzhen" else hdef["part"]
            atk.append({"id": hdef["id"], "r": attack_box(part, kp)})
    return atk


def hits_out(hits):
    return [{"id": h["id"], "t0": h["t0"], "t1": h["t1"], "dmg": h["dmg"], "heavy": h["heavy"]} for h in hits]


def rehit(out):
    """改了 clips.py 的 hits（时段、部位、伤害、能不能架）以后：按存下的关键点重算每帧出手框，图集不动。"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import clips
    path = os.path.join(out, "crane_anim.json")
    meta = json.load(open(path))
    for name, c in meta["clips"].items():
        hits = clips.CLIPS[name].get("hits", [])
        for i, fr in enumerate(c["frames"]):
            fr["atk"] = atk_of(hits, fr["kp"], i / c["fps"], c["fps"])
        c["hits"] = hits_out(hits)
    json.dump(meta, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("重算判定：%d 段" % len(meta["clips"]))


def frame_job(job):
    path, ox, oy, ppm, fr, ink = job
    im = np.asarray(Image.open(path)).astype(np.float32)
    im /= 65535.0 if im.max() > 255.0 else 255.0
    opt = None
    if ink:
        kp = {k: (ox + v[0] * ppm, oy - v[1] * ppm) for k, v in fr["keypoints"].items()}
        opt = {"anchor": kp["hips"], "kp": kp, "ppm": ppm, "frame_i": fr["i"]}
    la, bb = encode(im, oy, opt)
    if bb is None:
        bb = (int(ox), int(oy) - 1, int(ox) + 1, int(oy))
    x0, y0 = max(bb[0] - PAD, 0), max(bb[1] - PAD, 0)
    x1, y1 = min(bb[2] + PAD, la.shape[1]), min(bb[3] + PAD, la.shape[0])
    return la[y0:y1, x0:x1].copy(), (x0, y0)


def main():
    if sys.argv[1] == "--rehit":
        rehit(sys.argv[2])
        return
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    ink = "--ink" in sys.argv
    src, out = args[0], args[1]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    pool = Pool(4) if ink else None
    os.makedirs(out, exist_ok=True)
    names = sorted(f[:-5] for f in os.listdir(src) if f.endswith(".json"))
    allmeta = {"px_per_m": None, "edge_px": EDGE, "luma_k": LUMA_K, "tint": TINT, "ink": ink, "clips": {}}
    total = 0
    for name in names:
        d = json.load(open(os.path.join(src, name + ".json")))
        ppm = float(d["px_per_m"])
        vx0, vx1, vz0, vz1 = d["view"]
        allmeta["px_per_m"] = ppm
        allmeta["eave_z"] = d["eave_z"]
        allmeta["beam_z"] = d["beam_z"]
        ox, oy = (0.0 - vx0) * ppm, (vz1 - 0.0) * ppm        # 世界原点（鹤脚下、地面）在整张帧里的像素位置
        fps = d["fps"]
        crops, rects = [], []
        jobs = [(os.path.join(src, "%s_%03d.png" % (name, fr["i"])), ox, oy, ppm, fr, ink) for fr in d["frames"]]
        for fr, (crop, (x0, y0)) in zip(d["frames"], pool.map(frame_job, jobs) if pool else map(frame_job, jobs)):
            crops.append((crop, (x0, y0)))
            rects.append((fr["i"], crop.shape[1], crop.shape[0]))
        pos, aw, ah = pack(rects)
        atlas = np.zeros((ah, aw, 2), np.uint8)
        frames = []
        hits = d.get("hits", [])
        for fr, (crop, (x0, y0)) in zip(d["frames"], crops):
            px, py = pos[fr["i"]]
            h, w = crop.shape[:2]
            atlas[py:py + h, px:px + w] = crop
            kp = fr["keypoints"]
            atk = atk_of(hits, kp, fr["i"] / fps, fps)
            frames.append({"r": [px, py, w, h], "o": [round(ox - x0, 2), round(oy - y0, 2)],
                           "hurt": hurt_boxes(kp), "atk": atk,
                           "kp": {k: [round(kp[k][0], 3), round(kp[k][1], 3)] for k in KP_KEEP}})
        Image.fromarray(atlas, "LA").save(os.path.join(out, name + ".png"))
        total += aw * ah
        allmeta["clips"][name] = {
            "fps": fps, "loop": d["loop"], "move": d["move"], "len": d["len"], "n": len(frames),
            "events": [{"frame": e["frame"], "t": e["t"], "name": e["name"]} for e in d["events"]],
            "hits": hits_out(hits),
            "frames": frames,
        }
        print("%-13s %3d 帧  图集 %4d×%-5d %5.1f MP" % (name, len(frames), aw, ah, aw * ah / 1e6), flush=True)
    json.dump(allmeta, open(os.path.join(out, "crane_anim.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("合计 %.1f MP（显存约 %.0f MB）" % (total / 1e6, total * 2 / 1e6))


if __name__ == "__main__":
    main()
