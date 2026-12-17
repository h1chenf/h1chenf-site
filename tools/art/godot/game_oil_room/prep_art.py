"""把残亭油画房间要的图备齐到 <游戏工程>/oil/art/（12-17）。

    python prep_art.py <bake_hero_hd 输出目录> <游戏工程> [oil_live --geo 输出目录]

- 画层、笔触贴图、雨、鹤：直接用 oil_live/art 里现成的（先按 oil-painted-layers 的流程出好，cut_layers.py 切的画层在 painted/）；
- scene.json：oil_live 的 scene.json 里油画房间用得到的那几项，加上针塔纵深和水洼的世界坐标（这一屏手量好的，跟这个脚本放在一起）；
- 主角：bake_hero_hd.py --scale 6 烘的 360px 全部动作（带刀光），用 pack_hero_game.py 裁好打进 hero/。
- 残烛（12-17）：painted/geo.png（3D 结构的朝向和纵深，make_geo_map.py，烛光照石头用；要先跑
  `godot --path tools/art/godot/oil_live --rendering-driver opengl3 -- --shader --geo 目录`，把目录作第三个参数传进来）
  和 painted/candles/（蜡烛本体的小图和 candles.json，tools/art/blender/oil/candle.py 用 Blender 建模渲染，约半分钟）。
- 鹤：12-17 濡墨鹤线程换了加粗的新鹤，oil_live/art 里的 crane*.png/json 要先换成
  project-files art-tools/ruomohe-elite-v3/放进游戏_oil_art/ 那一套，别把旧鹤拷回去。
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent / "oil_live" / "art"
PACK = HERE.parents[1] / "blender" / "oil" / "pack_hero_game.py"
CANDLE = HERE.parents[1] / "blender" / "oil" / "candle.py"
BLENDER_PY = HERE.parents[1] / "bin" / "blender-py"
COPY = ["brush_albedo.png", "brush_noise.png", "rain_far.png", "rain_near.png",
        "crane.png", "crane_mask.png", "crane.json",
        "painted/far.png", "painted/near.png", "painted/tower.png", "painted/layers.json"]


def main():
    bake, game = Path(sys.argv[1]), Path(sys.argv[2])
    art = game / "oil" / "art"
    (art / "painted").mkdir(parents=True, exist_ok=True)
    (art / ".gdignore").touch()          # 运行时自己读 PNG，不让编辑器导入
    for name in COPY:
        src = LIVE / name
        if not src.exists():
            sys.exit(f"缺 {src}：先按 oil_live 的流程把画层和贴图出好")
        shutil.copy2(src, art / name)
    shutil.copy2(HERE / "scene.json", art / "scene.json")
    subprocess.run([sys.executable, str(PACK), str(bake), str(art / "hero")], check=True)
    subprocess.run([str(BLENDER_PY), str(CANDLE), str(art / "painted" / "candles")], check=True)
    if len(sys.argv) > 3:
        subprocess.run([sys.executable, str(HERE / "make_geo_map.py"), "--geo", sys.argv[3],
                        "--out", str(art / "painted" / "geo.png")], check=True)
    else:
        print("没给 oil_live --geo 的目录：painted/geo.png 没出（烛光照石头要用）")
    print("备齐了：", art)


if __name__ == "__main__":
    main()
