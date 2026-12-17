"""油画生产线 · 切层：把画好的图按 3D 结构的遮罩切成“近处一层（带透明）+ 远景板”，给 Godot 当活的图层用。

输入
  --wide    整屏的画（游戏镜头取景，Qwen 照结构图画的；任意分辨率）
  --center  可选：中间那块更清楚的画（参考图 B1 取景，1536x768；这一屏用的就是去掉人和塔的 B1）
  --far     可选：只有远景的画（游戏镜头取景），垫在近层后面，镜头平移时从近层边上露出来的就是它
  --farc    可选：中间那块只有远景的画（B1 取景）
  --masks   Godot `-- --structure` 出的目录（遮罩_游戏镜头.png、遮罩_推近.png：红 = 近处，绿 = 塔，蓝 = 远山）
  --out     输出目录：near.png（RGBA）、far.png（RGB）、layers.json（画布大小、每米像素、B1 在画布上的位置）

做法
  画布按 B1 的密度（164.57 像素 / 米）铺满游戏镜头的 18.8 米：3094x1740。整屏的画放大铺满，B1 那块原大贴在中间（边上羽化）。
  近层的透明度：离 3D 遮罩边界远的地方直接信遮罩；边界附近一圈（画和模型对不到一个像素）看画面明度——
  近处的东西是暗的、后面的雾是亮的，按明度在这一圈里重新描边。
  远景板：近层盖住的地方用周围的远景颜色抹平填上（看不到，只是防止平移时露黑边）。
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

PXM = 288 / 1.75                 # B1：像素 / 米
VIEW_W = 18.8                    # 游戏镜头宽（米）
CW, CH = 3094, 1740              # 画布
SCALE = CW / 1920.0              # 游戏镜头 1920 屏 → 画布
CAM_DIST, PITCH, PLAY_Y = 60.0, math.radians(6), -1.0
CAM_Z = 3.54 + CAM_DIST * math.tan(PITCH)


def game_feet_row():
    """游戏镜头里脚底线在第几行（1080 屏）"""
    z0 = (PLAY_Y + CAM_DIST) * math.cos(PITCH) + CAM_Z * math.sin(PITCH)
    v0 = (PLAY_Y + CAM_DIST) * math.sin(PITCH) - CAM_Z * math.cos(PITCH)
    tan_v = VIEW_W / (2 * CAM_DIST) * 1080 / 1920
    return (1 - (v0 / z0) / tan_v) * 540


B1_X0 = int(round(CW / 2 - 768))                         # B1 左上角在画布上的位置
B1_Y0 = int(round(game_feet_row() * SCALE - 693))


def value(rgb):
    """明度 V = L* / 10"""
    c = rgb.astype(np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y) / 10.0


def grow(mask, r):
    """把遮罩往外扩 r 像素（r<0 往里缩）"""
    im = Image.fromarray((mask * 255).astype(np.uint8))
    for _ in range(abs(r) // 4):
        im = im.filter(ImageFilter.MaxFilter(9) if r > 0 else ImageFilter.MinFilter(9))
    return np.asarray(im) > 127


def fill_holes(img, valid):
    """把 valid=False 的地方用周围的颜色抹平填上（逐级缩小求平均，再逐级放大回填）"""
    img = img.astype(np.float32)
    levels = [(img, valid.astype(np.float32))]
    while min(levels[-1][0].shape[:2]) > 2:
        a, w = levels[-1]
        h2, w2 = (a.shape[0] + 1) // 2, (a.shape[1] + 1) // 2
        ap = np.zeros((h2 * 2, w2 * 2, 3), np.float32)
        wp = np.zeros((h2 * 2, w2 * 2), np.float32)
        ap[:a.shape[0], :a.shape[1]] = a * w[..., None]
        wp[:a.shape[0], :a.shape[1]] = w
        s = ap.reshape(h2, 2, w2, 2, 3).sum((1, 3))
        ws = wp.reshape(h2, 2, w2, 2).sum((1, 3))
        levels.append((s / np.maximum(ws, 1e-6)[..., None], (ws > 0).astype(np.float32)))
    cur = levels[-1][0]
    for a, w in reversed(levels[:-1]):
        up = np.asarray(Image.fromarray(np.clip(cur, 0, 255).astype(np.uint8)).resize((a.shape[1], a.shape[0]), Image.BILINEAR)).astype(np.float32)
        cur = np.where(w[..., None] > 0, a, up)
    return cur


def feather_rect(h, w, px):
    """矩形四边往里羽化 px 像素的权重"""
    y = np.minimum(np.arange(h), np.arange(h)[::-1]).astype(np.float32)
    x = np.minimum(np.arange(w), np.arange(w)[::-1]).astype(np.float32)
    return np.clip(np.minimum(y[:, None], x[None, :]) / px, 0, 1)


def load_mask(path, size, box=None):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    a = np.asarray(im.resize(size, Image.BILINEAR)).astype(np.float32) / 255.0
    return a[..., 0] > 0.5, a[..., 1] > 0.5, a[..., 2] > 0.5


def cut_tower(a, out):
    """针塔单独一层：颜色用 Qwen 画的，透明度用 3D 针塔的遮罩（边上放松一点，塔脚化进雾里）。"""
    x0, y0, x1, y1 = [int(t) for t in a.tower_box.split(",")]
    w, h = x1 - x0, y1 - y0
    q = np.asarray(Image.open(a.tower).convert("RGB").resize((w, h), Image.LANCZOS)).astype(np.float32)
    m = np.asarray(Image.open(a.tower_mask).convert("RGB").crop((0, 60, 1920, 1020)).resize((1536, 768), Image.BILINEAR))[y0:y1, x0:x1, 1] > 127
    if a.tower_in:
        # Qwen 每次都会把整张图重画一遍，明暗会整体飘一点：按塔以外的地方把它拉回输入图（只动低频）
        src = np.asarray(Image.open(a.tower_in).convert("RGB").resize((w, h), Image.LANCZOS)).astype(np.float32)
        d = fill_holes(src - q + 128.0, ~grow(m, 24))
        d = np.asarray(Image.fromarray(np.clip(d, 0, 255).astype(np.uint8)).resize((w // 8, h // 8), Image.BILINEAR)
                       .filter(ImageFilter.GaussianBlur(4)).resize((w, h), Image.BILINEAR)).astype(np.float32) - 128.0
        q = q + d
    ys, xs = np.where(m)
    f0, f1 = [float(t) for t in a.tower_fade.split(",")]
    top, bot = ys.min(), ys.max()
    al = np.asarray(Image.fromarray((grow(m, 4) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))).astype(np.float32) / 255.0
    t = np.clip(((np.arange(h) - top) / max(bot - top, 1) - f0) / (f1 - f0), 0, 1)
    al = al * (1 - t * t * (3 - 2 * t))[:, None]
    pad = 28
    bx = (max(xs.min() - pad, 0), max(top - pad, 0), min(xs.max() + pad, w), min(bot + pad, h))
    rgba = np.dstack([q, al * 255.0])[bx[1]:bx[3], bx[0]:bx[2]]
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(out / "tower.png")
    return {"file": "tower.png", "box": [B1_X0 + x0 + int(bx[0]), B1_Y0 + y0 + int(bx[1]), B1_X0 + x0 + int(bx[2]), B1_Y0 + y0 + int(bx[3])]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wide", required=True)
    ap.add_argument("--center")
    ap.add_argument("--far")
    ap.add_argument("--farc")
    ap.add_argument("--masks", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--band", type=int, default=24, help="遮罩边界两侧各多少像素按明度重新描边（整屏的画）")
    ap.add_argument("--band-center", type=int, default=32, help="同上，B1 那块")
    ap.add_argument("--reach", type=int, default=96, help="遮罩外多远以内，很暗的像素仍算近处")
    ap.add_argument("--in-gap", type=float, default=0.45, help="遮罩里侧：比身后的雾暗不到这么多档的，算漏出来的远景")
    ap.add_argument("--far-match", type=float, default=40.0, help="被挡住的远景，多大尺度以上的明暗跟着看得见的远景走（像素）")
    ap.add_argument("--far-keep", type=float, default=200.0, help="离看得见的远景多远以内做上面这件事（像素；镜头平移最多露出这么宽）")
    ap.add_argument("--junk", type=float, default=99.0, help="远景板上被近层盖住的地方，比周围暗多少档算暗渣（默认不清）")
    ap.add_argument("--v-near", type=float, default=2.3, help="比这暗的算近处")
    ap.add_argument("--v-far", type=float, default=3.5, help="比这亮的算远景")
    ap.add_argument("--seam", type=int, default=28, help="B1 那块贴进整屏时边上羽化多少像素")
    ap.add_argument("--seam-reach", type=float, default=140.0, help="四周往中间那块的明暗上靠，影响到多远（像素）")
    ap.add_argument("--tower", help="可选：画好的针塔（Qwen 在整幅画里重画的那张，B1 取景；或者只画了塔周围一块，配 --tower-box）")
    ap.add_argument("--tower-box", default="0,0,1536,768", help="--tower 那张画盖住 B1 取景里的哪一块：x0,y0,x1,y1")
    ap.add_argument("--tower-in", help="送去画塔的那张输入图（和 --tower 同一块），用来把明暗对齐")
    ap.add_argument("--tower-mask", help="Godot `-- --tower` 出的 塔_遮罩_推近.png")
    ap.add_argument("--tower-fade", default="0.62,0.92", help="塔身从上往下多少比例开始化进雾、到多少比例化完")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    masks = Path(a.masks)

    paint = np.asarray(Image.open(a.wide).convert("RGB").resize((CW, CH), Image.LANCZOS)).astype(np.float32)
    near3d, _, _ = load_mask(masks / "遮罩_游戏镜头.png", (CW, CH))
    box = (B1_X0, B1_Y0, B1_X0 + 1536, B1_Y0 + 768)
    if a.center:
        c = np.asarray(Image.open(a.center).convert("RGB").resize((1536, 768), Image.LANCZOS)).astype(np.float32)
        # 四周是 Qwen 另画的，明暗和中间那块不会正好一样（比如下面的挡墙比 B1 的亮）：
        # 按中间那块边上的大块明暗给四周乘一个渐变的系数，离得越远改得越少，接缝处就不会有一条明暗的坎
        lo = lambda im: np.asarray(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).resize((96, 48), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
        g = (lo(c) + 6.0) / (lo(paint[box[1]:box[3], box[0]:box[2]]) + 6.0)
        g = np.asarray(Image.fromarray(np.clip(g * 100, 0, 255).astype(np.uint8)).resize((1536, 768), Image.BILINEAR)).astype(np.float32) / 100.0
        gf = np.ones((CH, CW, 3), np.float32)
        gf[box[1]:box[3], box[0]:box[2]] = g
        inb0 = np.zeros((CH, CW), bool)
        inb0[box[1]:box[3], box[0]:box[2]] = True
        gf = fill_holes(gf * 100.0, inb0) / 100.0
        yy, xx = np.mgrid[0:CH, 0:CW]
        dist = np.hypot(np.maximum(np.maximum(box[0] - xx, xx - box[2]), 0), np.maximum(np.maximum(box[1] - yy, yy - box[3]), 0))
        paint *= 1.0 + (gf - 1.0) * np.exp(-dist / a.seam_reach)[..., None]
        w = feather_rect(768, 1536, a.seam)[..., None]
        paint[box[1]:box[3], box[0]:box[2]] = paint[box[1]:box[3], box[0]:box[2]] * (1 - w) + c * w
        n3, _, _ = load_mask(masks / "遮罩_推近.png", (1536, 768), (0, 60, 1920, 1020))
        near3d[box[1]:box[3], box[0]:box[2]] = n3
    Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8), "RGB").save(out / "whole.png")      # 拼好的整幅画（没切层），留着出“只有远景”的输入和对照
    v = value(paint)
    # 边界两侧多宽算“说不准”：Qwen 照结构图画的地方偏差小；B1 那块是先有画、后搭的 3D，偏差大一点
    sure_near = grow(near3d, -a.band)
    sure_far = ~grow(near3d, a.band)
    if a.center:
        inb = np.zeros((CH, CW), bool)
        inb[box[1]:box[3], box[0]:box[2]] = True
        sure_near = np.where(inb, grow(near3d, -a.band_center), sure_near)
        sure_far = np.where(inb, ~grow(near3d, a.band_center), sure_far)
    # 遮罩外侧的这一圈：够暗才算近处（远山再暗也比近处亮一截）。
    # 遮罩里侧的这一圈：湿瓦、水面会反天光，不能按“亮就是远景”切；只有亮到和身后那片雾差不多的才算漏出来的远景。
    bg_v = value(np.clip(fill_holes(paint, sure_far), 0, 255))
    a_out = np.clip((a.v_far - v) / (a.v_far - a.v_near), 0, 1)
    a_in = np.clip((bg_v - a.in_gap - v) / 0.8, 0, 1)
    alpha = np.where(near3d, a_in, a_out)
    alpha = np.where(sure_near, 1.0, np.where(sure_far, 0.0, alpha)).astype(np.float32)
    # 再往外一圈（画出来的东西比 3D 多伸出去一截：脊兽、翘起的椽头）：只收很暗的，远山再暗也到不了这个数
    outer = grow(near3d, a.reach) & sure_far
    alpha = np.where(outer, np.clip((a.v_near + 0.3 - v) / 0.8, 0, 1), alpha).astype(np.float32)
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255.0
    # 远景板。看得见的远景以整屏的画为准（原样保留）；近层盖住的地方用“只有远景”的那张画，没有就用周围颜色抹平。
    # 看得见的范围往里收 8 像素再算，免得近处东西的暗边留在远景板上（镜头一平移就是一圈鬼影）。
    seen = grow(alpha < 0.02, -8)
    vis = np.asarray(Image.fromarray((seen * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255.0
    flat = fill_holes(paint, seen)
    if a.far:
        far = np.asarray(Image.open(a.far).convert("RGB").resize((CW, CH), Image.LANCZOS)).astype(np.float32)
    else:
        far = flat.copy()
    if a.farc:
        fc = np.asarray(Image.open(a.farc).convert("RGB").resize((1536, 768), Image.LANCZOS)).astype(np.float32)
        w = feather_rect(768, 1536, a.seam)[..., None]
        far[box[1]:box[3], box[0]:box[2]] = far[box[1]:box[3], box[0]:box[2]] * (1 - w) + fc * w
    if a.far or a.farc:
        # 两张画的明暗不会完全一样：把“只有远景”那张的大块明暗往整屏的画上靠（只动低频，不动笔触）
        small = (CW // 8, CH // 8)
        # （被挡住的地方没有原画可比，就和“周围颜色抹平”的那张比：大块明暗跟着看得见的远景走，细节留“只有远景”那张的）
        d = np.asarray(Image.fromarray(np.clip(flat - far + 128.0, 0, 255).astype(np.uint8)).resize(small, Image.BILINEAR)
                       .filter(ImageFilter.GaussianBlur(a.far_match / 8.0)).resize((CW, CH), Image.BILINEAR)).astype(np.float32) - 128.0
        # 只在看得见的远景附近这样靠（镜头平移会露出来的就是这一圈）；离得远的地方没有可靠的参照，保持那张画自己的明暗
        sm = Image.fromarray((seen * 255).astype(np.uint8)).resize(small, Image.BILINEAR)
        for _ in range(int(a.far_keep / 8 / 4)):
            sm = sm.filter(ImageFilter.MaxFilter(9))
        nearby = np.asarray(sm.filter(ImageFilter.GaussianBlur(a.far_keep / 8 / 3)).resize((CW, CH), Image.BILINEAR)).astype(np.float32)[..., None] / 255.0
        far = far + d * nearby
        # “只有远景”的画在近处东西原来的位置偶尔会留一点暗渣：比周围抹平的颜色暗很多的，换成抹平的颜色
        junk = (~seen) & (value(np.clip(far, 0, 255)) < value(np.clip(flat, 0, 255)) - a.junk)
        jw = np.asarray(Image.fromarray((junk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32)[..., None] / 255.0
        far = far * (1 - jw) + flat * jw
    far = np.clip(far * (1 - vis) + paint * vis, 0, 255)

    # 近层的颜色：解出来，使“近层叠在远景板上”正好等于原画（镜头不动时和画一模一样；一平移，露出来的是干净的远景）。
    # 透明度不够就解不出来（近层的颜色得比纯黑更黑、或比纯白更白才凑得上）：这种像素把透明度提到刚好够
    need = np.max(np.where(paint < far, (far - paint) / np.maximum(far, 1.0), (paint - far) / np.maximum(255.0 - far, 1.0)), axis=-1)
    alpha = np.where((alpha < 0.15) & (need < 0.15), 0.0, np.maximum(alpha, np.minimum(need + 0.01, 1.0)))
    al = alpha[..., None]
    near_rgb = np.clip((paint - (1 - al) * far) / np.maximum(al, 1e-3), 0, 255)
    # 近层全透明的像素，远景板就该是原画那个颜色
    far = np.where(al < 0.02, paint, far)
    # 全透明的地方也填上近处的颜色（防止缩放时边上渗进别的颜色）
    near_rgb = np.where(al > 0.02, near_rgb, fill_holes(near_rgb, alpha > 0.6))
    Image.fromarray(np.clip(np.dstack([near_rgb, alpha * 255.0]), 0, 255).astype(np.uint8), "RGBA").save(out / "near.png")
    Image.fromarray(far.astype(np.uint8), "RGB").save(out / "far.png")
    err = np.abs(paint - (al * near_rgb + (1 - al) * far)).mean()
    meta = {"canvas": [CW, CH], "px_per_m": PXM, "view_w_m": VIEW_W, "b1_box": list(box), "game_feet_row": game_feet_row(),
            "near_cover": float((alpha > 0.5).mean()), "recompose_err": float(err)}
    if a.tower and a.tower_mask:
        meta["tower"] = cut_tower(a, out)
    json.dump(meta, open(out / "layers.json", "w"), indent=1)
    print("near.png far.png ->", out, "| B1 在画布上", box, "| 近层占", round(float((alpha > 0.5).mean()) * 100, 1), "% | 两层叠回去和原画平均差", round(float(err), 2), "/255")


if __name__ == "__main__":
    main()
