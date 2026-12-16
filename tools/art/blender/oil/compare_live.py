"""油画样片 · 活的 3D 版：和参考图 B1、AI 画的那版并排 + 量数。

  python compare_live.py --live 截图目录 --b1 参考图B1.png --painted AI画的样片.png --out 目录

出：
  对照_活的3D_参考图_AI画版.png   上：参考图 B1 | 活的 3D 推近机位（裁成参考图的 2:1 画幅）
                                  下：AI 画的那版（游戏镜头）| 活的 3D 游戏镜头
  量数_活的3D.json                每张图的明度分档、饱和度、V>8.8、两值休息区；活的 3D 另量主角与身后背景的明度差和几处定点明度
"""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont

_spec = importlib.util.spec_from_file_location("oil_compare", Path(__file__).with_name("compare.py"))
cmp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmp)

B1_ROWS = (60, 1020)          # 参考图是 2:1，放进 16:9 时上下各留 60 行；推近机位裁掉这两条再比
# 游戏镜头 1920x1080 上的几处定点（x0, y0, x1, y1）
SPOTS = {
    "近景框·檐": (300, 20, 1600, 120), "近景框·左柱": (90, 300, 140, 800), "近景框·左下角石": (20, 960, 260, 1070),
    "条石墙": (380, 600, 470, 680), "亭柱": (575, 560, 590, 760), "石台顶面": (700, 880, 1200, 930),
    "针塔": (1046, 600, 1060, 760), "塔旁的雾": (900, 560, 1000, 700), "天": (800, 200, 1100, 260),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--b1", required=True)
    ap.add_argument("--painted", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hero-feet-game", default="735,907")
    ap.add_argument("--hero-feet-duel", default="504,926")
    a = ap.parse_args()
    live = Path(a.live)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    game = Image.open(next(live.glob("L1_*.png"))).convert("RGB")
    duel = Image.open(next(live.glob("L3_*.png"))).convert("RGB")
    duel_c = duel.crop((0, B1_ROWS[0], 1920, B1_ROWS[1]))
    b1 = Image.open(a.b1).convert("RGB")
    painted = Image.open(a.painted).convert("RGB")

    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 26)
    cw = 1280
    top = [cmp.label(b1.resize((cw, cw // 2), Image.LANCZOS), "参考图 B1（Qwen 文生图，一张静态图）", font),
           cmp.label(duel_c.resize((cw, cw // 2), Image.LANCZOS), "活的 3D · 推近机位（Godot 里 3D 模型加 shader 渲染的截图，没有任何画好的背景图）", font)]
    bh = cw * 9 // 16
    bot = [cmp.label(painted.resize((cw, bh), Image.LANCZOS), "上一版：AI 画的背景 + 剪影主角（游戏镜头）", font),
           cmp.label(game.resize((cw, bh), Image.LANCZOS), "活的 3D · 游戏镜头（同一个场景、同一套 shader，只是镜头拉远）", font)]
    gap = 12
    sheet = Image.new("RGB", (cw * 2 + gap, cw // 2 + bh + gap), (20, 20, 22))
    sheet.paste(top[0], (0, 0)); sheet.paste(top[1], (cw + gap, 0))
    sheet.paste(bot[0], (0, cw // 2 + gap)); sheet.paste(bot[1], (cw + gap, cw // 2 + gap))
    sheet.save(out / "对照_活的3D_参考图_AI画版.png")

    v = cmp.value_map(game)
    num = {
        "参考图B1": cmp.stats(b1),
        "活的3D_推近机位(裁成参考图画幅)": cmp.stats(duel_c),
        "活的3D_游戏镜头": cmp.stats(game),
        "AI画的上一版_游戏镜头": cmp.stats(painted),
        "活的3D_游戏镜头_主角对比": cmp.hero_contrast(game, tuple(int(x) for x in a.hero_feet_game.split(","))),
        "活的3D_游戏镜头_定点明度V(中位)": {k: round(float(np.median(v[y0:y1, x0:x1])), 2) for k, (x0, y0, x1, y1) in SPOTS.items()},
    }
    json.dump(num, open(out / "量数_活的3D.json", "w"), ensure_ascii=False, indent=1)
    for k, d in num.items():
        print(k, json.dumps(d, ensure_ascii=False))


if __name__ == "__main__":
    main()
