"""油画生产线 · 备图：把 Godot 出的结构图整理成给 Qwen 的输入图。

  clean   定稿画（参考图 B1）去掉角色和塔：Qwen 改图会把整张画重画一遍（山形会有一点点走样），
          所以只在“被去掉的东西”那几块用 Qwen 的结果，其余像素原封不动用 B1，接缝按低频差补平。
  wide    整屏结构图（游戏镜头）中间贴上干净的 B1，四周是 3D 结构 → 让 Qwen 把四周照着中间的画风补画出来。
  asset   从结构图里按遮罩抠出一件资产（例：右边的垒石），垫在平的雾色底上 → 让 Qwen 单独画成可复用的拼件。

用法：python prep_paint_inputs.py --b1 B1.png --clean Qwen去人图.png [别的种子.png ...] --struct 结构目录 --out 输出目录
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import cut_layers as C

# B1 里要去掉的东西的大致位置（左上右下）：主角、濡墨鹤、黑雨线、白塔
B1_OBJECTS = ((340, 395, 570, 735), (840, 165, 1175, 735), (805, 30, 845, 280), (770, 375, 1015, 668))


def clean_plate(b1, q, boxes, thr=26.0, grow=9, feather=5.0):
    """b1、q：同样大小的 RGB 浮点图。返回（干净的画，用了 Qwen 结果的权重）"""
    d = np.abs(b1 - q).max(-1)
    d = np.asarray(Image.fromarray(np.clip(d, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)
    inbox = np.zeros(d.shape, bool)
    for (x0, y0, x1, y1) in boxes:
        inbox[y0:y1, x0:x1] = True
    m = C.grow((d > thr) & inbox, grow)
    # 接缝补平：把“B1 和 Qwen 的差”在没动过的地方取出来，往去掉的区域里抹平延伸，加回 Qwen 的结果上
    low = C.fill_holes(np.clip(b1 - q + 128.0, 0, 255), ~m) - 128.0
    w = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather))).astype(np.float32)[..., None] / 255.0
    return b1 * (1 - w) + np.clip(q + low, 0, 255) * w, w[..., 0]


def despeck(img, box, dv=0.28, r=7):
    """box 里比周围暗一截的细东西（没去干净的线头）抹掉：用周围的颜色填"""
    x0, y0, x1, y1 = box
    sub = img[y0:y1, x0:x1]
    v = C.value(sub)
    vb = np.asarray(Image.fromarray(np.clip(v * 25.5, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 25.5
    m = C.grow(v < vb - dv, 4)
    img[y0:y1, x0:x1] = C.fill_holes(sub, ~m)
    return img


def clone_patch(img, box, dx, dy, feather=3.0):
    """box 里没去干净的一块（比如腿留下的暗影），用旁边 (dx, dy) 处同样材质的画盖掉，边上羽化，明暗按四周对齐"""
    x0, y0, x1, y1 = box
    p = 12
    X0, Y0, X1, Y1 = x0 - p, y0 - p, x1 + p, y1 + p
    dst = img[Y0:Y1, X0:X1].copy()
    src = img[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx].copy()
    m = np.zeros(dst.shape[:2], bool)
    m[p:-p, p:-p] = True
    low = C.fill_holes(np.clip(dst - src + 128.0, 0, 255), ~m) - 128.0      # 四周的明暗差往里抹平
    w = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather))).astype(np.float32)[..., None] / 255.0
    img[Y0:Y1, X0:X1] = dst * (1 - w) + np.clip(src + low, 0, 255) * w
    return img


# 去人之后还留着的暗渣：（左上右下），从右/下多少像素处借画。每张画自己看着填，没有就留空
B1_PATCHES = (
    ((378, 655, 401, 692), 24, 0),       # 主角后腿在矮墙上留下的一条暗影
    ((1088, 365, 1106, 428), 26, 0),     # 鹤身上滴下来的两截墨线
    ((1050, 432, 1070, 472), -28, 0),
    ((1070, 523, 1077, 530), -10, 0),    # 一粒暖色的点
    ((958, 612, 976, 634), 30, 0),       # 白塔底座剩下的两块
    ((802, 622, 848, 638), 0, -22),
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b1", required=True)
    ap.add_argument("--clean", required=True, nargs="+", help="Qwen 去人去塔的图；给多张时第一张为主，别的用来剔掉个别残渣")
    ap.add_argument("--struct", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    st = Path(a.struct)
    b1 = np.asarray(Image.open(a.b1).convert("RGB")).astype(np.float32)
    qs = [np.asarray(Image.open(f).convert("RGB").resize((1536, 768), Image.LANCZOS)).astype(np.float32) for f in a.clean]
    q = qs[0]
    if len(qs) >= 3:                 # 主图里某处和几张的中位数差得多（没去干净的残渣），就用中位数
        med = np.median(np.stack(qs), 0)
        bad = C.grow(np.abs(q - med).max(-1) > 22, 4)[..., None]
        q = np.where(bad, med, q)
    clean, w = clean_plate(b1, q, B1_OBJECTS)
    clean = despeck(clean, (800, 100, 850, 285))          # 黑雨线：Qwen 常留一截细线
    for box, dx, dy in B1_PATCHES:
        clean = clone_patch(clean, box, dx, dy)
    Image.fromarray(clean.astype(np.uint8)).save(out / "b1_clean.png")
    Image.fromarray((w * 255).astype(np.uint8)).save(out / "b1_clean_用了Qwen的地方.png")
    print("b1_clean.png：用了 Qwen 结果的面积 %.1f%%" % (w.mean() * 100))

    # 整屏：结构图（1920x1080）中间贴 B1
    g = Image.open(st / "结构_游戏镜头.png").convert("RGB")
    s = 1.0 / C.SCALE
    box = [int(round(v * s)) for v in (C.B1_X0, C.B1_Y0, C.B1_X0 + 1536, C.B1_Y0 + 768)]
    comp = g.copy()
    comp.paste(Image.fromarray(clean.astype(np.uint8)).resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS), (box[0], box[1]))
    comp.resize((1536, 864), Image.LANCZOS).save(out / "wide_comp_1536x864.png")
    comp.resize((1920, 1080), Image.LANCZOS).crop((0, 0, 1920, 1080)).save(out / "wide_comp_1920x1080.png")
    g.resize((1536, 864), Image.LANCZOS).save(out / "wide_struct_1536x864.png")
    Image.open(st / "远景结构_游戏镜头.png").convert("RGB").resize((1536, 864), Image.LANCZOS).save(out / "far_struct_1536x864.png")
    print("B1 在游戏镜头 1920 屏上的位置", box)

    # 一件资产：右边的垒石（推近机位的结构图按近层遮罩抠出来，垫在雾色底上）
    sp = np.asarray(Image.open(st / "结构_推近.png").convert("RGB")).astype(np.float32)
    mk = np.asarray(Image.open(st / "遮罩_推近.png").convert("RGB")).astype(np.float32)[..., 0:1] / 255.0
    iso = sp * mk + np.array([150.0, 150.0, 148.0]) * (1 - mk)
    Image.fromarray(iso.astype(np.uint8)).crop((1424, 500, 1920, 996)).resize((1024, 1024), Image.LANCZOS).save(out / "asset_pile_struct.png")
    Image.fromarray(clean.astype(np.uint8)).crop((1139, 352, 1536, 749)).resize((1024, 1024), Image.LANCZOS).save(out / "asset_pile_b1.png")


if __name__ == "__main__":
    main()
