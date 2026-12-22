# 残亭的油画画面

画风还在对比（见 `docs/04-美术.md`「画风的具体形式」）。这里是现在残亭这几屏的做法：3D 定结构，Qwen 照着画表面，再按 3D 的遮罩切成几层，游戏里实时拼起来。

## 顺序

1. `export_scene.py 输出目录/`：搭残亭场景（`stage.py`，左右接屏在 `stage_ext.py`），导出 GLB。
2. `prep_live.py`：把场景、笔触贴图、雨、主角和鹤的图放进测试工程 `../../godot/oil_live/art/`。
3. 用测试工程出结构图和遮罩：`godot --path tools/art/godot/oil_live -- --structure 目录`；三屏的用 `-- --shader --at 目录 -9.4,9.4`。
4. `prep_paint_inputs.py`（残亭这一屏）、`prep_side_inputs.py`（左右两屏）：备好给 Qwen 的输入图。
5. 在用户电脑的 ComfyUI 上跑 Qwen，挑图。
6. `cut_layers.py`：切成近层（带透明）、远景板和针塔。左右两屏用 `prep_side_inputs.py cut`。
7. `compare_painted.py`、`check_side.py`：和参考图并排，量明度和饱和度。
8. 放进游戏：残亭这一屏的画层拷到 `game/oil/art/painted/`，右边两屏用 `side_to_game.py`。

主角在这几屏里是高清剪影：`bake_hero_hd.py` 烘待机、受击、架刀，`pack_hero_game.py` 排成宽格子，九招由 `../anim/bake_blade.py`、`bake_flow.py` 接在后面，最后过 `../anim/pack_hero.py` 才进 `game/oil/art/hero/`（见 `../anim/README.md`「图怎么存」）。

`candle.py` 是墙脚残烛的暖光，做好了还没装进游戏，等用户定。游戏那一侧的改动在分支 `claude/project-thread-nqzlid`。

## 坑

- 给 Qwen 的图是整张重画的，山形会走样一点。所以只在要换的那几块用它的结果，其余像素保留原来的画。
- 近层的边不能直接用 3D 遮罩：画和模型对不到一个像素，边界附近那一圈按明度重新描边。
- 画层和贴图的 `art/` 不进仓库，原始素材在项目文件 `art-tools/oil-layers/` 和 `art-tools/line-verify/`。
