"""把主角刀谱的九招（moves_blade_anim.py）烘成游戏用的图，接在现有主角图集后面。

    blender-py bake_blade.py --base-pixel <现有 hero/ 目录> --base-hd <现有 oil/art/hero 目录> --out <输出目录>
                             [--only duanshui,nilin] [--no-hd] [--scale 6]

输出（都是“可以直接盖进游戏工程”的整套文件）：
  <out>/hero/           像素房间用（60px）：hero_color / hero_normal / hero_mask / hero_fx.png + hero_sprites.json
                        原来的行原封不动（从 --base-pixel 抄过来），九招接在下面，一招一行。
  <out>/oil_hero/       油画房间用（360px）：每招 <名字>.png / _mask.png / _fx.png + hero.json（原来的动作条目照抄）
  <out>/预览_像素.png、预览_油画.png   逐帧对照图，自己检查用

像素和油画两套的做法分别照 bake_hero.py 和 oil 线程的 bake_hero_hd.py + pack_hero_game.py，格式一致，
所以 hero_actor.gd 和 oil_room.gd 不用改就能放。和它们不同的只有三处：
  1. 身子不带位移：每帧烘在格子原点上，位移写进帧表的 adv_px（每帧相对起手位置往前多少像素），游戏推节点；
  2. 帧表多一项 ticks：每帧停几个 1/60 秒，player.gd 按它翻帧（不是 12 fps 匀速放）；
  3. 刀光默认不烘（12-17 用户：刀光效果他后面再做），九招在 hero_fx 里的格子是空的、油画那套不出 _fx 图。
     加 --fx 才烘，烘法：用 blade_fx.py 的九种形态（不是“上一拍到这一拍扫过的月牙”），带墨的那几招多一个 B 通道：
       像素：R = 85 / 170 / 255 三档硬边，B = 255 是墨，A = 有没有；
       油画：R = 亮度（刀尾暗、贴刀身亮），G = 离外缘多深（穿刺那几道细线直接给满），B = 墨，A = 覆盖率。
     刀光有一半在身后：烘的时候已经把被身子挡住的那部分抠掉，游戏里只要把这一张画在身子上面。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import moves_blade_anim as MBA                    # noqa: E402
from blade_fx import trail_layers, wake_ribbons   # noqa: E402
from hero_render import RIGHT, TOWARD, UP, HeroRenderer   # noqa: E402
from softraster import downsample, rasterize      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--base-pixel", required=True)
ap.add_argument("--base-hd", default="")
ap.add_argument("--out", required=True)
ap.add_argument("--only", default="")
ap.add_argument("--no-hd", action="store_true")
ap.add_argument("--fx", action="store_true", help="把刀光也烘进去（默认不烘：12-17 用户说刀光他后面自己做）")
ap.add_argument("--wake", action="store_true",
                help="帧表里写每招出刀那一帧刀扫过的空间（给游戏里透明的折射刀痕用，见 godot/hero_blade_game/wake/）。"
                     "默认不写：12-17 用户看过刀痕后说“保留这个特效的方法，先去掉这个特效”")
ap.add_argument("--scale", type=int, default=6)
ap.add_argument("--ss", type=int, default=6)
ap.add_argument("--ss-hd", type=int, default=3)
if __name__ == "__main__":
    args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
    OUT = os.path.abspath(args.out)
    os.makedirs(os.path.join(OUT, "hero"), exist_ok=True)
else:                                   # 被别的脚本 import（bake_flow.py）：只借用下面的出图函数，参数用默认值
    args = ap.parse_args(["--base-pixel", "-", "--out", "-"])
    OUT = ""

R = HeroRenderer()
MID = R.mid
PPM = R.spec_j["px_per_m"]
THIN = (MID["blade"], MID["blade_edge"], MID["hilt"])
FW, FH, OX, OY = 192, 128, 80, 118          # 和原来的动作同一种格子（moves_hero.BIG）
S = args.scale
EDGE_PX = 4.0 * S
PAD, MAX_W = 8, 4096
FX_DEPTH = 14.0
FOG = np.array([150, 154, 160], np.float32)
FIG = np.array([30, 32, 36], np.float32)
WHITE = np.array([224, 222, 209], np.float32)


# ---------------------------------------------------------------- 姿势
def prepare(a):
    """返回 (烘图用的姿势, 每帧往前多少米, 每帧姿势表里写的离地高度)。"""
    poses = R.prepare(a["frames"], ground=a["ground"], plant=True)
    out, adv, lift = [], [], []
    for p, g in zip(poses, a["ground"]):
        dx, dz = p["root"]
        adv.append(float(dx))
        lift.append(0.0 if g else float(dz))
        q = dict(p)
        if g:
            q["root"] = (0.0, dz)
        else:
            q["root"] = (0.0, 0.0)
            q = R.poser.grounded(q)              # 空中：最低的脚尖贴着节点（同起跳 / 下落帧）
        out.append(q)
    return out, adv, lift


# ---------------------------------------------------------------- 像素（同 bake_hero.py）
def clean(ids):
    f = ids > 0
    p = np.pad(f, 1)
    n4 = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    n8 = n4 + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]
    out = ids.copy()
    out[f & (n8 == 0)] = 0
    return out


def pixel_frame(pose, ground):
    R.poser.apply(pose)
    bpy.context.view_layer.update()
    V, T, N, ID = R._grab()
    ids, nrm, dep = rasterize(V, T, ID, N, RIGHT, UP, TOWARD, PPM, FW, FH, (OX, OY), ss=args.ss)
    ids, nrm, dep, _ = downsample(ids, nrm, dep, args.ss, R.nid, thin_ids=THIN)
    ids = clean(ids)
    if ground:
        ids[OY:] = 0                             # 踩地的帧：地面以下不画（断岳落地时刀尖扎进地里的那一截）
    import hero_palette as PAL
    sky = np.array(PAL.SKY_DIR, float)
    sky /= np.linalg.norm(sky)
    band = np.where(nrm @ sky < PAL.BANDS[0], 0, np.where(nrm @ sky > PAL.BANDS[1], 2, 1))
    on = ids > 0
    col = np.zeros(ids.shape + (4,), np.uint8)
    col[..., :3] = np.clip(R.lut[ids, band] * 255 + 0.5, 0, 255).astype(np.uint8)
    col[..., 3] = np.where(on, 255, 0)
    nm = np.zeros(ids.shape + (4,), np.uint8)
    nm[..., :3] = np.clip((nrm * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    nm[~on, :3] = (128, 128, 255)
    nm[..., 3] = col[..., 3]
    mk = np.zeros(ids.shape + (4,), np.uint8)
    mk[..., 0] = np.where(ids == MID["thread_arm"], 255, 0)
    mk[..., 1] = np.where(ids == MID["blade"], 255, 0)
    mk[..., 2] = np.where(ids == MID["blade_edge"], 255, 0)
    mk[..., 3] = col[..., 3]
    return col, nm, mk


def shift(img, dx, dy):
    """整张图平移（空出来的地方透明）。"""
    out = np.zeros_like(img)
    h, w = img.shape[:2]
    x0, x1 = max(0, dx), min(w, w + dx)
    y0, y1 = max(0, dy), min(h, h + dy)
    if x1 > x0 and y1 > y0:
        out[y0:y1, x0:x1] = img[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    return out


def trail(pose, spec, ppm, size, origin, body_cov, dxy=(0, 0)):
    """一道刀光：返回 (alpha 0–255, 墨 0–1)。被身子挡住的那一半已经抠掉。ss=1：不做抗锯齿，边由调用的人决定。"""
    under, over = trail_layers(R, pose, spec, ppm, size, origin, ss=1)
    if dxy != (0, 0):
        under, over = shift(under, *dxy), shift(over, *dxy)
    under = under * (1.0 - body_cov[..., None])
    ao = over[..., 3:4] / 255.0
    prem = under * (1.0 - ao) + over
    a = prem[..., 3]
    lum = prem[..., :3].sum(-1) / np.maximum(a, 1e-3) / 3.0      # 预乘前的亮度（0–255）：墨很暗，素白很亮
    ink = ((lum < 120) & (a > 1)).astype(np.float32)
    return a, ink


def pixel_fx(pose, spec, body, dim, dxy):
    a, ink = trail(pose, spec, PPM, (FW, FH), (OX, OY), body.astype(np.float32), dxy)
    lv = np.where(a >= 150, 255, np.where(a >= 75, 170, np.where(a >= 28, 85, 0)))
    is_ink = (ink > 0) & (a >= (90 if dim else 45))
    lv = np.where(is_ink, 170, lv)
    if dim:
        lv = np.where(is_ink, lv, np.clip(lv - 85, 0, 255))      # 余光：整体暗一档，最暗那档消失
    out = np.zeros((FH, FW, 4), np.uint8)
    out[..., 0] = lv
    out[..., 2] = np.where(is_ink & (lv > 0), 255, 0)
    out[..., 3] = np.where(lv > 0, 255, 0)
    return out


# ---------------------------------------------------------------- 油画（同 oil/bake_hero_hd.py + pack_hero_game.py）
def inner_distance(alpha):
    m = Image.fromarray(((alpha > 0.5) * 255).astype(np.uint8))
    d = np.zeros(alpha.shape, np.float32)
    cur = m
    for _ in range(int(EDGE_PX)):
        a = np.asarray(cur) > 127
        d += a
        if not a.any():
            break
        cur = cur.filter(ImageFilter.MinFilter(3))
    return d


def hd_frame(pose, ground):
    R.poser.apply(pose)
    bpy.context.view_layer.update()
    V, T, N, ID = R._grab()
    ss, W, H = args.ss_hd, FW * S, FH * S
    ids, nrm, dep = rasterize(V, T, ID, N, RIGHT, UP, TOWARD, PPM * S, W, H, (OX * S, OY * S), ss=ss)
    if ground:
        ids[OY * S * ss:] = 0
    on = (ids > 0).astype(np.float32)
    cov = on.reshape(H, ss, W, ss).mean((1, 3))
    n = (nrm * on[..., None]).reshape(H, ss, W, ss, 3).sum((1, 3)) / np.maximum(on.reshape(H, ss, W, ss).sum((1, 3))[..., None], 1)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)

    def share(k):
        return (ids == k).astype(np.float32).reshape(H, ss, W, ss).mean((1, 3))
    thread = share(MID["thread_arm"])
    blade = share(MID["blade"]) + share(MID["blade_edge"]) + share(MID["hilt"])
    shape = np.zeros((H, W, 4), np.uint8)
    shape[..., :3] = np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    shape[..., 3] = np.clip(cov * 255 + 0.5, 0, 255).astype(np.uint8)
    mask = np.zeros((H, W, 4), np.uint8)
    mask[..., 0] = np.clip(thread / np.maximum(cov, 1e-3) * 255, 0, 255).astype(np.uint8)
    mask[..., 1] = np.clip(blade / np.maximum(cov, 1e-3) * 255, 0, 255).astype(np.uint8)
    mask[..., 2] = np.clip(inner_distance(cov) / EDGE_PX * 255, 0, 255).astype(np.uint8)
    mask[..., 3] = shape[..., 3]
    return shape, mask, cov


def _blur(x, r):
    return np.asarray(Image.fromarray(np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0


def fx_depth(shape):
    m = Image.fromarray((shape * 255).astype(np.uint8))
    d = np.zeros(shape.shape, np.float32)
    for _ in range(int(FX_DEPTH) + 4):
        d += np.asarray(m) > 0
        m = m.filter(ImageFilter.MinFilter(3))
    return _blur(np.clip(d / FX_DEPTH, 0, 1), 2.0)


def hd_fx(pose, spec, cov, dim, dxy):
    a, ink = trail(pose, spec, PPM * S, (FW * S, FH * S), (OX * S, OY * S), cov, dxy)
    shape = (a > 3).astype(np.float32)
    if not shape.any():
        return np.zeros((FH * S, FW * S, 4), np.uint8)
    thin = spec.get("mode") == "thrust"
    if thin:
        # 穿刺的气环和几道短线只有两三像素粗：加粗一点，深度直接给满（不然会被“两边揉虚”整个吃掉）
        fat = np.asarray(Image.fromarray((a).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))).astype(np.float32)
        a, shape = fat, (fat > 3).astype(np.float32)
    lv = _blur(np.clip(a / 235.0, 0, 1), 1.0 if thin else 4.0) / np.maximum(_blur(shape, 1.0 if thin else 4.0), 1e-3)
    lv = np.clip(lv, 0, 1) * (0.62 if dim else 1.0)
    out = np.zeros((FH * S, FW * S, 4), np.uint8)
    out[..., 0] = np.clip(lv * shape * 255 + 0.5, 0, 255).astype(np.uint8)
    out[..., 1] = np.clip((shape if thin else fx_depth(shape)) * 255 + 0.5, 0, 255).astype(np.uint8)
    out[..., 2] = np.clip(_blur(ink * shape, 1.5) * (0.6 if dim else 1.0) * 255 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(_blur(shape, 1.0) * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


# ---------------------------------------------------------------- 预览
def font(size):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "C:/Windows/Fonts/msyh.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
              "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def preview_pixel(rows, path, zoom=4):
    """像素：放大 4 倍，雨雾底；刀光按 hero_fx.gdshader 的三档颜色画。"""
    edge, mid_, tail, ink = (224, 222, 209), (153, 158, 161), (92, 99, 107), (30, 32, 36)
    strips = []
    for name, a, col, fxs in rows:
        n = len(col)
        im = np.empty((FH, FW * n, 3), np.uint8)
        im[:] = FOG.astype(np.uint8)
        im[OY:] = (112, 116, 122)
        for i in range(n):
            cell = im[:, i * FW:(i + 1) * FW]
            m = col[i][..., 3] > 0
            cell[m] = col[i][..., :3][m]
            f = fxs[i]
            r, b, al = f[..., 0], f[..., 2], f[..., 3] > 0
            cell[al & (r > 212)] = edge
            cell[al & (r > 127) & (r <= 212)] = mid_
            cell[al & (r <= 127)] = tail
            cell[al & (b > 127)] = ink
        big = Image.fromarray(im).resize((FW * n * zoom, FH * zoom), Image.NEAREST)
        d = ImageDraw.Draw(big)
        for i in range(n):
            d.text((i * FW * zoom + 8, 6), "%s %d·%s  %df" % (a["name"] if i == 0 else "", i, a["labels"][i], a["ticks"][i]),
                   fill=(20, 22, 26), font=font(20))
        strips.append(np.asarray(big))
    W = max(s.shape[1] for s in strips)
    sheet = np.full((sum(s.shape[0] for s in strips), W, 3), 232, np.uint8)
    y = 0
    for s in strips:
        sheet[y:y + s.shape[0], :s.shape[1]] = s
        y += s.shape[0]
    Image.fromarray(sheet).save(path)


def preview_hd(rows, path, zoom=0.5):
    strips = []
    for name, a, shapes, fxs in rows:
        n = len(shapes)
        H, W = shapes[0].shape[:2]
        im = np.empty((H, W * n, 3), np.float32)
        im[:] = FOG
        im[OY * S:] = (112, 116, 122)
        for i in range(n):
            cell = im[:, i * W:(i + 1) * W]
            c = shapes[i][..., 3:4].astype(np.float32) / 255.0
            cell[:] = cell * (1 - c) + FIG * c
            f = fxs[i].astype(np.float32) / 255.0
            al = (f[..., 3] * np.clip(f[..., 1] / 0.6, 0, 1) * np.clip(f[..., 0] / 0.9, 0, 1) * 0.85)[..., None]
            colr = WHITE * (1 - f[..., 2:3]) + FIG * f[..., 2:3]
            al = np.maximum(al, f[..., 2:3] * f[..., 3:4] * 0.8)
            cell[:] = cell * (1 - al) + colr * al
        big = Image.fromarray(np.clip(im + 0.5, 0, 255).astype(np.uint8)).resize((int(W * n * zoom), int(H * zoom)), Image.LANCZOS)
        d = ImageDraw.Draw(big)
        for i in range(n):
            d.text((int(i * W * zoom) + 8, 6), "%s %d·%s  %df" % (a["name"] if i == 0 else "", i, a["labels"][i], a["ticks"][i]),
                   fill=(20, 22, 26), font=font(20))
        strips.append(np.asarray(big))
    Wd = max(s.shape[1] for s in strips)
    sheet = np.full((sum(s.shape[0] for s in strips), Wd, 3), 232, np.uint8)
    y = 0
    for s in strips:
        sheet[y:y + s.shape[0], :s.shape[1]] = s
        y += s.shape[0]
    Image.fromarray(sheet).save(path)


# ---------------------------------------------------------------- 主流程
def main():
    global OUT
    only = [s for s in args.only.split(",") if s]
    names = [n for n in MBA.ANIMS if not only or n in only]
    pix_rows, hd_rows, prev_pix, prev_hd = {}, {}, [], []
    table = {}
    for name in names:
        a = dict(MBA.ANIMS[name])
        if not args.fx:
            a["fx"] = {}
            a["events"] = dict(a["events"], slash=[])
        poses, adv, lift = prepare(a)
        n = len(poses)
        cols, nms, mks, fxs = [], [], [], []
        for p, g in zip(poses, a["ground"]):
            c, nm, mk = pixel_frame(p, g)
            cols.append(c); nms.append(nm); mks.append(mk)
        for i in range(n):
            if i in a["fx"]:
                spec, ref, dim = a["fx"][i]
                dxy = (int(round(-(adv[i] - adv[ref]) * PPM)), int(round((lift[i] - lift[ref]) * PPM)))
                fxs.append(pixel_fx(poses[ref], spec, cols[i][..., 3] > 0, dim, dxy))
            else:
                fxs.append(np.zeros((FH, FW, 4), np.uint8))
        pix_rows[name] = tuple(np.concatenate(x, 1) for x in (cols, nms, mks, fxs))
        prev_pix.append((name, a, cols, fxs))
        # 判定那一帧刀光 + 刀身占的范围（相对节点，像素；x 往前为正，y 往上为负）：给 player.gd 定判定框时参考
        box = {}
        for i in a["events"]["hit"]:
            m = (fxs[i][..., 3] > 0) | (mks[i][..., 1] > 0) | (mks[i][..., 2] > 0)
            ys, xs = np.nonzero(m)
            box[str(i)] = [int(xs.min() - OX), int(ys.min() - OY), int(xs.max() + 1 - OX), int(ys.max() + 1 - OY)]
        table[name] = {"frames": n, "loop": False, "fps": 12, "events": a["events"], "root_px": [0] * n,
                       "ticks": a["ticks"], "adv_px": [round(v * PPM, 2) for v in adv], "kinds": a["kinds"],
                       "labels": a["labels"], "blade_box": box}
        if "turn_at" in a:
            table[name]["turn_at"] = a["turn_at"]
        # 出刀那一帧刀扫过的空间（折射刀痕用，和烘不烘白刀光无关；加 --wake 才写）：像素，相对节点，x 往前、y 往下
        wake = {}
        for i, (spec, ref, dim) in sorted(MBA.ANIMS[name]["fx"].items()):
            if dim:
                continue
            wake[str(i)] = [{"prof": rb["prof"], "t0": rb["t0"],
                             "pts": [[round(xo * PPM, 1), round(-yo * PPM, 1), round(xi * PPM, 1), round(-yi * PPM, 1), round(w, 2)]
                                     for xo, yo, xi, yi, w in rb["pts"]]}
                            for rb in wake_ribbons(R, poses[ref], spec, floor=0.0 if a["ground"][ref] else None)]
        if args.wake:
            table[name]["wake"] = wake
        print("像素", name, n, "帧  位移(px)", table[name]["adv_px"], " 刀光范围", box, flush=True)
        if args.no_hd:
            continue
        shapes, masks, covs, hfx = [], [], [], []
        for p, g in zip(poses, a["ground"]):
            s_, m_, c_ = hd_frame(p, g)
            shapes.append(s_); masks.append(m_); covs.append(c_)
        for i in range(n):
            if i in a["fx"]:
                spec, ref, dim = a["fx"][i]
                dxy = (int(round(-(adv[i] - adv[ref]) * PPM * S)), int(round((lift[i] - lift[ref]) * PPM * S)))
                hfx.append(hd_fx(poses[ref], spec, covs[i], dim, dxy))
            else:
                hfx.append(np.zeros((FH * S, FW * S, 4), np.uint8))
        hd_rows[name] = (shapes, masks, hfx)
        prev_hd.append((name, a, shapes, hfx))
        print("油画", name, n, "帧", flush=True)

    # ---- 像素：接在原图集下面
    base = os.path.abspath(args.base_pixel)
    meta = json.load(open(os.path.join(base, "hero_sprites.json"), encoding="utf-8"))
    old = {k: v for k, v in meta["anims"].items() if k not in MBA.ANIMS}
    y_old = max(v["row_y"] + v["frame_h"] for v in old.values())
    W = max(meta["sheet_size"][0], max(r[0].shape[1] for r in pix_rows.values()))
    keep = {k: v for k, v in meta["anims"].items() if k in MBA.ANIMS and k not in pix_rows}   # --only 时没重烘的招：从原图里留着
    order = [k for k in MBA.ANIMS if k in pix_rows or k in keep]
    sheets = []
    for k, fn in enumerate(("hero_color.png", "hero_normal.png", "hero_mask.png", "hero_fx.png")):
        src = np.asarray(Image.open(os.path.join(base, fn)).convert("RGBA"))
        sheet = np.zeros((y_old + FH * len(order), W, 4), np.uint8)
        if k == 1:
            sheet[..., :3] = (128, 128, 255)
        sheet[:y_old, :src.shape[1]] = src[:y_old]
        for j, name in enumerate(order):
            y = y_old + j * FH
            if name in pix_rows:
                r = pix_rows[name][k]
                sheet[y:y + FH, :r.shape[1]] = r
            else:
                y0 = keep[name]["row_y"]
                sheet[y:y + FH, :src.shape[1]] = src[y0:y0 + FH]
        Image.fromarray(sheet).save(os.path.join(OUT, "hero", fn))
        sheets.append(sheet)
    anims = dict(old)
    for j, name in enumerate(order):
        e = dict(table[name]) if name in table else {k: v for k, v in keep[name].items()}
        e.update({"row_y": y_old + j * FH, "frame_w": FW, "frame_h": FH, "origin": [OX, OY]})
        anims[name] = e
    meta["anims"] = anims
    meta["sheet_size"] = [W, y_old + FH * len(order)]
    meta["fx"] = "hero_fx.png：刀光，和颜色图同一套格子；R = 85 / 170 / 255 三档亮度，B = 255 是墨（刀谱九招才有），A = 有没有"
    meta["blade"] = ("刀谱九招（moves_blade_anim.py）：ticks = 每帧停几个 1/60 秒；adv_px = 每帧身子相对起手位置往前多少像素"
                     "（图里不带位移，游戏推节点）；blade_box = 判定帧刀光和刀身占的范围 [x0, y0, x1, y1]（相对节点）")
    if args.wake:
        meta["blade"] += ("；wake = 出刀那一帧刀扫过的空间（blade_fx.wake_ribbons），游戏里的折射刀痕照它铺网格："
                          "每条带子 pts = [外缘 x, 外缘 y, 内缘 x, 内缘 y, 强弱]（像素，相对节点），prof = 带子的样子（0 立着抡的弧 1 刺 2 贴地荡开 3 横扫），"
                          "t0 = 晚多少秒开始")
    with open(os.path.join(OUT, "hero", "hero_sprites.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    preview_pixel(prev_pix, os.path.join(OUT, "预览_像素.png"))
    print("像素图集", meta["sheet_size"])

    # ---- 油画：每招一组图，帧表并进原来的 hero.json
    if not args.no_hd:
        hd_out = os.path.join(OUT, "oil_hero")
        os.makedirs(hd_out, exist_ok=True)
        res = {"px_per_m": PPM * S, "height_px": 60 * S, "edge_px": EDGE_PX, "anims": {}}
        if args.base_hd:
            res = json.load(open(os.path.join(os.path.abspath(args.base_hd), "hero.json"), encoding="utf-8"))
        for name, (shapes, masks, hfx) in hd_rows.items():
            n = len(shapes)
            used = np.zeros(shapes[0].shape[:2], bool)
            for c in shapes + hfx:
                used |= c[..., 3] > 0
            ys, xs = np.nonzero(used)
            x0, y0 = int(max(0, xs.min() - PAD)), int(max(0, ys.min() - PAD))
            x1, y1 = int(min(FW * S, xs.max() + 1 + PAD)), int(min(FH * S, ys.max() + 1 + PAD))
            cw, ch = x1 - x0, y1 - y0
            cols_n = max(1, min(n, MAX_W // cw))
            rows_n = (n + cols_n - 1) // cols_n
            has_fx = any(c[..., 3].any() for c in hfx)
            for cells, suffix in ((shapes, ""), (masks, "_mask"), (hfx, "_fx")):
                if suffix == "_fx" and not has_fx:
                    continue
                sheet = np.zeros((rows_n * ch, cols_n * cw, 4), np.uint8)
                for i, c in enumerate(cells):
                    r, q = divmod(i, cols_n)
                    sheet[r * ch:(r + 1) * ch, q * cw:(q + 1) * cw] = c[y0:y1, x0:x1]
                Image.fromarray(sheet).save(os.path.join(hd_out, f"{name}{suffix}.png"))
            t = table[name]
            res["anims"][name] = {"frame_w": cw, "frame_h": ch, "cols": cols_n, "frames": n,
                                  "origin": [OX * S - x0, OY * S - y0], "fps": 12, "loop": False,
                                  "events": t["events"], "fx": bool(has_fx), "ticks": t["ticks"]}
            print("油画 %-9s %d 帧  格子 %dx%d  %d 列" % (name, n, cw, ch, cols_n))
        with open(os.path.join(hd_out, "hero.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        preview_hd(prev_hd, os.path.join(OUT, "预览_油画.png"))
    print("done", OUT)



if __name__ == "__main__":
    main()
