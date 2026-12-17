# 洇影批量（12-17 晚）：残亭往右两屏 + 六只新怪进可玩版

设计：Gemini 设计稿 d004（用户电脑 `交接\设计稿\d004\设计稿.md`）；概念图：本机 ComfyUI Qwen 批次 c006（用户电脑 `交接\概念图\c006\`）。
建模、绑骨、动作、烘帧：`tools/art/blender/foes/`（foekit.py 通用工具 + 每只怪一个脚本 + pack_foe.py 打图集）。

| id | 名 | 类型 | 血 | 概念图 |
|---|---|---|---|---|
| fushuan | 伏闩 | 杂兵 · 贴地伏击 | 4 | c006 #01 |
| fulong | 负笼 | 杂兵 · 硬面屏障（正面减半） | 7 | c006 #10（封条参考 #12） |
| xuanwei | 悬帷 | 杂兵 · 空中骚扰 | 3 | c006 #04（去掉木架，竹竿自己浮空） |
| jiansan | 缄伞 | 杂兵 · 远程 | 4 | c006 #07 |
| qingdan | 倾担 | 精英 · 换秤 | 26 | c006 #16（灯笼不点） |
| zhidu | 滞渡 | 精英 · 钉桩断缆 | 22（木桩 3） | c006 #15（铁链改缆绳） |

## 目录
- `game/oil/foes/`：foe.gd（通用底子：接口同濡墨鹤）、foe_view.gd（画法同 crane_view）、roster.gd（谁站哪）、每只怪的行为脚本。
- `game/oil/shaders/ground_haze.gdshader`：接出来两屏的贴地雨雾（托出墨黑剪影）。
- `apply/patch_game.py 工程目录`：按锚点改 oil_room.gd / room.gd / main.gd（CRLF）/ rooms.gd / level.gd / art_cache.gd / paint_card / crane_figure / selftest.gd，可重复跑。
- `prep_painted.py 五屏半画层目录 工程目录`：取生产线验证 1 画好的右边两屏（near_R1/R2、挡墙条右段、去残影远景板），near.png 只换最右 151 列接缝带。
- `test/foes_test.gd`：云端看画面用（不进用户工程）。main.gd 里加：
  ```
  var fi: int = args.find("--foestest")
  if fi >= 0: （load("res://oil/foes/foes_test.gd")，给 main / dir / mode / arg2，add_child）
  ```
  `godot --path . --fixed-fps 30 --resolution 1920x1080 -- --foestest 目录 walk|all|fight 怪名`

## 装一份
1. 工程拷一份；`python3 prep_painted.py <五屏半> <工程>`；`python3 apply/patch_game.py <工程>`
2. `game/oil/foes/*.gd`、`game/oil/shaders/ground_haze.gdshader` 拷进工程同名目录；
   每只怪 `blender-py tools/art/blender/foes/<id>.py 帧目录` 烘帧，`python3 tools/art/blender/foes/pack_foe.py 帧目录 工程/oil/art/foes/<id> <id>` 打图集。
3. `godot --headless --path . --import`（生成 .uid）；`godot --headless --path . -- --selftest` 要“全部通过”。

图集不进仓库（约 37 MB）：project-files `art-tools/foes-batch/怪物批量_12-17/`。
