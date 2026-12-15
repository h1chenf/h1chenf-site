#!/usr/bin/env python3
"""把 pixel_lab 截图模式的原始 640x360 帧拼成对照图 + 动图（只做最近邻放大，不改像素）。

用法：python3 make_sheets.py 截图目录 输出目录
需要 Pillow；中文字体默认用文泉驿正黑，没有就退回 Pillow 默认字体。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

XS = [170, 320, 470]           # 与 lab.gd 里三个角色的脚底 x 一致
GROUND = 300
HEIGHTS = [56, 60, 64]         # 与 lab.gd compare_heights 一致（[待定] 候选，不是定稿）
THREADS = ["黑", "暗红", "素麻"]   # 与 lab.gd thread_names 一致
SCENES = [("alley", "寄居巷 · 雨夜战斗区"), ("shop", "修锁铺 · 暖灯据点")]
BG = (18, 19, 22)
FG = (214, 210, 200)
DIM = (140, 138, 132)


def font(size):
    for p in ["/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "C:/Windows/Fonts/msyh.ttc"]:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


F_T, F_H, F_S = font(40), font(30), font(24)


def load(name):
    return Image.open(SRC / f"{name}.png").convert("RGB")


def up(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


class Sheet:
    def __init__(self, width):
        self.w = width
        self.parts = []  # (image, x, y)
        self.h = 0

    def text(self, s, f=F_H, color=FG, pad=16):
        bb = f.getbbox(s)
        im = Image.new("RGB", (self.w, bb[3] + pad * 2), BG)
        ImageDraw.Draw(im).text((24, pad), s, font=f, fill=color)
        self.add(im)

    def add(self, im, x=None):
        if x is None:
            x = (self.w - im.width) // 2
        self.parts.append((im, x, self.h))
        self.h += im.height

    def gap(self, h=20):
        self.h += h

    def save(self, path):
        out = Image.new("RGB", (self.w, self.h), BG)
        for im, x, y in self.parts:
            out.paste(im, (x, y))
        out.save(path)
        print("wrote", path, out.size)


def labels_under(frame_up, k, texts):
    """在放大后的整帧下面加一条标签栏，标签对齐每个角色"""
    bar = Image.new("RGB", (frame_up.width, 46), BG)
    d = ImageDraw.Draw(bar)
    for x, t in zip(XS, texts):
        w = F_H.getlength(t)
        d.text((x * k - w / 2, 6), t, font=F_H, fill=FG)
    out = Image.new("RGB", (frame_up.width, frame_up.height + bar.height), BG)
    out.paste(frame_up, (0, 0))
    out.paste(bar, (0, frame_up.height))
    return out


def heights_sheet():
    poses = [("idle0", "待机"), ("run5", "跑"), ("swing2", "挥刀·蓄力"), ("swing5", "挥刀·命中帧")]
    s = Sheet(1920)
    s.text("《烛城》3D 转像素 · 角色像素高度对照（[待定] 候选：56 / 60 / 64px）", F_T)
    s.text("几何体占位小人，只看尺度与可读性；背景为灰盒色块（明度取自 08 第 2.1 节）。上：游戏镜头 640×360 整帧 ×3；下：同一角色局部 ×3。", F_S, DIM)
    for key, title in SCENES:
        s.gap(24)
        s.text(f"■ {title}", F_H)
        s.add(labels_under(up(load(f"heights_{key}_run5"), 3), 3, [f"{h}px" for h in HEIGHTS]))
        s.gap(12)
        # 局部网格：行 = 高度，列 = 姿势
        cw, ch, k = 160, 120, 3
        head = Image.new("RGB", (1920, 44), BG)
        d = ImageDraw.Draw(head)
        for c, (_, name) in enumerate(poses):
            d.text((c * cw * k + 20, 6), name, font=F_S, fill=DIM)
        s.add(head)
        for r, (x, h) in enumerate(zip(XS, HEIGHTS)):
            row = Image.new("RGB", (1920, ch * k), BG)
            for c, (pose, _) in enumerate(poses):
                crop = load(f"heights_{key}_{pose}").crop((x - 80, GROUND - 105, x + 80, GROUND + 15))
                row.paste(up(crop, k), (c * cw * k, 0))
            ImageDraw.Draw(row).text((14, 10), f"{h}px", font=F_H, fill=FG)
            s.add(row)
    s.save(OUT / "高度对照_56-60-64px.png")


def threads_sheet():
    poses = [("idle0", "待机"), ("run5", "跑"), ("swing2", "挥刀·蓄力")]
    k, cw, ch = 5, 84, 86
    s = Sheet(cw * k * 3 + 40)
    s.text("《烛城》活扣引线颜色对照（[待定] 候选）", F_T)
    s.text("角色统一按 60px 渲染（仅为对照取中间值，不代表高度已定）。引线严格 1px，从右肘断处到刀柄。", F_S, DIM)
    s.text("上：整帧 ×2；下：局部 ×5。左→右：暗红 / 浅灰白 / 素麻。", F_S, DIM)
    for key, title in SCENES:
        s.gap(24)
        s.text(f"■ {title}", F_H)
        s.add(labels_under(up(load(f"threads_{key}_run5"), 2), 2, THREADS))
        s.gap(12)
        for pose, pname in poses:
            row = Image.new("RGB", (s.w, ch * k), BG)
            for c, x in enumerate(XS):
                crop = load(f"threads_{key}_{pose}").crop((x - 44, GROUND - 84, x + 40, GROUND + 2))
                row.paste(up(crop, k), (20 + c * cw * k, 0))
            ImageDraw.Draw(row).text((34, 10), pname, font=F_S, fill=FG)
            s.add(row)
            s.gap(6)
    s.save(OUT / "引线颜色对照.png")


def gif(layout, scene, name, k=2):
    frames = sorted(SRC.glob(f"seq_{layout}_{scene}_*.png"))
    ims = [up(Image.open(f).convert("RGB"), k) for f in frames]
    pal = ims[0].quantize(colors=64, method=Image.MEDIANCUT)
    ims = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    # 12 fps：GIF 只能精确到 10ms，交替 80/90ms 平均 ≈ 83ms
    dur = [80 if i % 2 == 0 else 90 for i in range(len(ims))]
    ims[0].save(OUT / name, save_all=True, append_images=ims[1:], duration=dur, loop=0, disposal=1)
    print("wrote", OUT / name, len(ims), "frames")


heights_sheet()
threads_sheet()
gif("heights", "alley", "动图_高度对照_雨巷_12fps.gif")
gif("threads", "shop", "动图_引线对照_修锁铺_12fps.gif")
