# 残亭油画房间接进正式游戏（12-17）

把 `oil_live`（油画测试工程）的残亭一屏接到正式可玩版（用户电脑 `game\烛城开场灰盒_落壁影`，即 PR #10 `opening_greybox` 再加 12-16 新连招的那一份）里，当崖脚房间右边的第三个房间 `canting`。

## 这里有什么
- `game/`：要放进游戏工程的文件，按工程里的相对路径放。
  - 改过的：`main.gd`（油画模式切换、雨雾转场、截图 19–21、`--oiltest`）、`rooms.gd`（残亭一行、崖脚出口）、`room.gd`（有 `oil` 的房间生油画节点）、`art_cache.gd`（`oil/` 下的图、给画层和笔触生 mipmap）、`level.gd`（地面延到 5400；没图层的房间不留垫底块）、`selftest.gd`（多 4 段：进残亭、推近、砍鹤、回崖脚）、`怎么玩.txt`、`分段说明.md`。
  - 新的：`rooms/canting.tscn`、`oil/oil_room.gd`（3D 画层 + 2D 剪影叠层 + 镜头）、`oil/crane_target.gd`（鹤的挨打靶子）、`oil/oil_test.gd`（云端拍转场每一格）、`oil/shaders/`。
  - `main.gd` 在用户电脑上是 CRLF 行尾，这里保持一样。
- `scene.json`：油画房间用的镜头、主角/鹤位置、针塔纵深、水洼坐标（从 oil_live 的 scene.json 摘出来再加上手量的两项）。
- `prep_art.py`：备齐 `oil/art/`（约 17 MB，解开约 275 MB）：画层和贴图从 `oil_live/art` 拷，主角用 `bake_hero_hd.py --scale 6` 的输出经 `pack_hero_game.py` 打包。

## 跑法
```
python tools/art/godot/game_oil_room/prep_art.py <bake_hero_hd 输出目录> <游戏工程>
godot --headless --path <游戏工程> -- --selftest
godot --path <游戏工程> --rendering-driver opengl3 --fixed-fps 30 -- --capture <目录>     # 00–18 应和改前逐像素一样，多 19–21
godot --path <游戏工程> --rendering-driver opengl3 --fixed-fps 30 -- --oiltest <目录> [残亭]
```

## 怎么接的
- 主角只有一个：像素世界里照常跑物理和招式，油画房间每帧照抄他的动作、帧、朝向、刀光、火花，画成 360px 剪影；像素主角在残亭里不画。
- 进残亭时窗口内容 640×360（整数倍）换成 1920×1080（按比例），远景和像素雨收起来；回崖脚换回去。
- 转场经一层雨雾色：像素那边 6 档一格一格淡，油画那边平滑淡，雾最浓时换。进 0.45 + 0.15 + 0.85 秒，出 0.45 + 0.15 + 0.45 秒。
- 刀光：像素版三档硬边的月牙，这里改成一笔（`pack_hero_game.py` 在 R 放亮度渐变、G 放离外缘多深；`slash.gdshader` 两边揉虚、刀尾变细、顺弧的笔触深浅）。

## 还没做
鹤的战斗；整屏卷动（远景板被挡的部分没画干净，平移限 0.6 米）；60px 像素和 1080 油画全游戏怎么定（docs/08 §8 待定）。
