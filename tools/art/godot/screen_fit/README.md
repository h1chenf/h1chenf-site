# 画面外框：像素房间和残亭一样大、不留黑边（12-17）

工程：用户电脑 `DesktopStaging\烛城\game\烛城开场灰盒_落壁影`。`game/` 下是要放进工程的 9 个文件（`工程改动.zip` 是同一批，解压到工程根目录覆盖即可；`md5.txt` 是放进去后应有的校验值）。

## 问题

窗口不是 640×360 整数倍时（编辑器内嵌的 721×406），像素房间只能按 1 倍画、四周留黑边（左右 40、上下 23），
残亭（`main._set_oil_mode` 切成 1920×1080 + FRACTIONAL）按比例铺满，两种房间不一样大。
另外 Godot 4.7 兼容渲染器把根视口贴到窗口时固定用最近点（`drivers/gles3/rasterizer_gles3.cpp` `_blit_render_target_to_screen`），
小窗口里油画是“隔几个像素取一个”缩小的。

## 做法

- `screen.tscn` / `screen.gd`（新主场景）：窗口不再缩放内容（`content_scale_mode = DISABLED`），游戏 `main.tscn` 生在一块 SubViewport 画布里，
  `TextureRect` + `shaders/screen_fit.gdshader` 把画布按比例铺满窗口（居中、16:9，窗口不是 16:9 时两种房间留同样的边）。
  - 像素画布 640×360：锐利放大（格子里取本色，只在格子交界 1 个屏幕像素内线性过渡）。整数倍窗口与最近点放大逐像素一样。
  - 油画画布 1920×1080：框比画布小时每个屏幕像素取 4×4 点平均，框比画布大时线性放大。
  - 子画布照抄根视口的取样等设置（最近点等来自 project.godot），按键用 `push_input` 转给画布。
- `main.gd`：`_set_oil_mode` 改画布尺寸（不再动窗口）；`view_canvas()` / `view_size()`；`_ready` 里不在画布中（F6 单独跑 main.tscn、编辑器还记着旧主场景）就换成 screen.tscn；按 R 重来前把键标成已处理（否则旧画布出树后 push_input 报错）。main.gd 保持 CRLF。
- `selftest.gd`：两条 `content_scale_size` 断言改成 `main.view_size()`，加一条“残亭和像素房间在窗口里的框一样大”。
- `project.godot`：`run/main_scene` 改成 `res://screen.tscn`（编辑器里要重新载入工程才会用新的主场景；不重载也行，main 会自己换过去）。
- `怎么玩.txt`：加“画面外框”一节。

## 验证（云端 Godot 4.7-stable，xvfb + llvmpipe，`--fixed-fps 30`）

- 自检 34 条全过（改前 33 条 + 新加 1 条）；从 `res://main.tscn` 起跑自检也全过。
- `--capture` 22 张（00–18 像素 640×360、19–21 油画 1920×1080）与改前逐像素一致。
- 窗口级截图（根视口贴图）：721×406 两种房间都铺满 721×406、没有黑边；1366×768 两种都是 1365×768 的框；
  1920×1080 = 画布最近点 3 倍逐像素一致，2560×1440 = 4 倍逐像素一致，油画 1920×1080 窗口 1:1 一致。
- 按 R 重来：新外框、新 main，不报错。
- 注意：从 main.tscn 起要多一帧才换到外框，`TIME` 晚一帧，截图里雨丝位置会不同（其余一致）。

## 放进用户电脑

改前四个文件的 md5（12-17 09:07 快照）：main.gd `c0ad5d4b204631b6157755c5e1ea4622`、selftest.gd `ba9b2845406997ecacf9a333a60a1b61`、
project.godot `a2e321e78ce98e82372706ba6afc416d`、怎么玩.txt `c9224e0035fbbbfa28d6f2d4a70870b2`。对不上说明别的线程改过，先合并再放。
放之前整份备份到 `game\_画面铺满前备份_落壁影_12-17`。
