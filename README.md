# 烛城 Taper

2D 横版动作游戏《烛城》的设定、可玩工程和美术工具。设定集网页：<https://h1chenf.com>

| 目录 | 里面是什么 |
| --- | --- |
| `docs/` | 设定文档 01–07，加上 `08-美术统一感规范.md` |
| `taper/` | 新的 Godot 工程，游戏以后都做在这里。现在只有标杆间：一间黑剪影加雾的灰模房，主角在里面能走能打 |
| `game/` | 旧试玩版的 Godot 工程。放下了，留着对照，不再往里加新内容 |
| `tools/art/` | 做图用的脚本，说明在 `tools/art/README.md` |
| `tools/billiards/` | 台球自检用的标准答案、球上的号码图、撞球吃库的声音是怎么出的；`pack/pack.sh` 把台球单独打成 Windows 压缩包发给别人玩 |
| `build/`、`public/` | 把 `docs/` 变成网页的脚本，和生成好的网页 |
| `制作总表.md` | 整个游戏要做的东西，一行一个，各做到哪一档 |
| `CLAUDE.md`、`AGENTS.md` | 给 AI 协作者的规矩，两份内容一样，改的时候一起改 |

## 新工程 `taper/`

用 Godot 4.7.2 导入 `taper/project.godot`，按 F5。世界用米和秒，打斗都在一个平面上，镜头从侧面看，不转。按键写在屏幕左下角，全的在 `tools/taper/先看我.txt`。Windows 上不用开编辑器，双击 `taper/玩灰模房.bat` 就能玩。

现在有五间：打开就是打濡墨鹤那间，按 Esc 能去别的。木桩和台子也是灰模；开局小镇、打裁缝两间是照“天光”这套画法试搭的，还没定（小镇照“冷、静、孤独”重调过，打裁缝那间还没），双击 `taper/试天光.bat` 从小镇开始。送行驿门口是试画法的一条街，不在地图里：勾线剪影、雾里三维、写实三维三套，按 1、2、3 或者在 Esc 那一页当场换，打的是倾担，双击 `taper/试三套画法.bat` 直接进。Esc 那一页还有镜头的开关和每招顺不顺手，点了就记进 `taper/打鹤那间_我挑的.txt`。F1 换着看镜头的三种远近，Tab 开练功房。

不开窗口的自检，改了 `taper/` 就要跑，要“全部通过”。合并请求动到 `taper/` 时，GitHub 会自动跑同一条：

```bash
bash taper/check.sh              # 全部，一分钟出头
bash taper/check.sh move,camera  # 只跑这几条
```

改了脑子、濡墨鹤的表或者它的身子，换几颗随机种子再看一眼，`--trace` 会印每一段挨了几刀：

```bash
godot --headless --path taper --fixed-fps 60 -- --selftest=duel --seed=7 --trace     # 换成 mind 就是看脑子自己
```

打成 Windows 包，解压就能双击开：

```bash
bash tools/taper/pack.sh /tmp/out    # 出 /tmp/out/烛城灰模房.zip。要先装 Godot 4.7.2 的导出模板
```

| 文件夹 | 放什么 |
| --- | --- |
| `core/` | 米和秒的口径、按键表、按键缓冲、临时的打击声、用户点了什么（`picks.gd`） |
| `camera/` | 跟人的镜头。平时一种大小，有特写时推近，要看清场景时拉远；哪些时刻推、拉写在 `MOMENTS` |
| `rooms/<名字>/` | 一间房一个文件夹，都从 `rooms/room.gd` 长出来；哪儿要看景，填在房间的 `sights` 里。`godot --path taper -- --room=<名字>` 直接进那一间。`skylight/` 不是房间，是小镇（`town/`）和裁缝戏台（`loom/`）共用的画法：画怎么贴在模型上、湿地、倒影、天。`street/` 是送行驿门口：模型一份，每套画法三张长卷（正着、朝左斜、朝右斜）照位置贴回去，远处是几张卡，三套的数都在 `street_room.gd` 的 `LOOKS` 里。上坡用 `room.gd` 的 `rise()`，坡和平地分开拼会绊脚 |
| `look/` | 灰模的雾和黑剪影。打到一半才用得上的材质，要在开头交给 `warm.gd` 先画一遍，不然头一回会卡一下 |
| `hero/` | 主角：`hero.gd` 管操控和出招，`loco.gd` 管走跑跳闪，`figure.gd` 摆骨架。手感的数在 `nums.gd` |
| `hero/data/` | 模型、每格的骨架、招式表。都是工具出的，别手改。每招用新版还是旧版写在 `tools/taper/pick_moves.py`，它从动作总包里挑 |
| `foes/` | 敌人都从 `foe.gd` 长出来。`body.gd`、`tiers.gd` 是挨打的身体和四级反应；`crane/` 是濡墨鹤，它的模型和动作由 `tools/art/blender/ruomohe/engine_pack.py` 导出；`tailor/` 是裁缝，抓取、对舞和演出还没搬；`qingdan/` 是倾担，由 `tools/art/blender/foes/engine_pack.py` 导出 |
| `mind/` | BOSS、精英共用的脑子，接法见 `说明.md` |
| `fx/` | 溅开的墨、金芒、引线 |
| `lab/`、`ui/` | 练功房；屏幕上的字、停住那一页 |
| `test/` | 自检，一条一个 `t_<名字>.gd`；`bot.gd` 是打鹤的假人，`bot_tailor.gd` 是打裁缝的，`bot_qingdan.gd` 是打倾担的，`bench.gd` 量帧（`-- --bench=30`，加 `--room=<名字>` 换一间量，有几套画法的加 `--look=1` 换一套，要能渲染） |

`godot --path taper --resolution 1920x1080 -- --shot=/tmp/a.png` 走一秒截一张图就退出，云端看画面用。

## 玩旧试玩版

用 Godot 4.7.2 导入 `game/project.godot`，按 F5。按键、招式和每个敌人的打法在 `game/怎么玩.txt`。

台球小游戏是单独的一个场景，还没接进地图：Windows 上双击 `game/打台球.bat`，或者 `godot --path game res://billiards/billiards.tscn`。只要鼠标、空格、Esc，写在 `game/billiards/怎么玩.txt`。

现在能走到的地方：灯芯家窗下 → 寄居巷 → 村子 → 崖边路 → 崖脚（落壁影）→ 残亭（濡墨鹤）→ 残亭往右两屏（六只洇影）。

不开窗口的自检，每条都要“全部通过”：

只有 feeltest 和 labtest 带 `--fixed-fps 60`。

```bash
godot --headless --path game -- --selftest      # 从头走一遍，每个敌人打一遍
godot --headless --path game -- --skilltest     # 每个技能放一遍
godot --headless --path game -- --locotest      # 走、跑、停、转身、闪避
godot --headless --path game --fixed-fps 60 -- --feeltest     # 打击手感：敌人分级、僵直、击飞、失衡
godot --headless --path game --fixed-fps 60 -- --labtest      # 练功房（游戏里按 Tab）：慢放、走一格、判定框、招式阶段
godot --headless --path game -- --savetest      # 存档、油灯、碎了复生、壳的阶段（存到另一个文件夹，不碰真存档）
```

改了 `game/billiards/`，再跑台球自己的一条，约 40 秒。后面加 `-- 规则,桌边` 可以只跑几样：

```bash
godot --headless --path game res://billiards/test/test.tscn
```

BOSS、精英怎么挑招，共用 `game/mind/` 里的一个脑子，每个 BOSS 只写自己的身子、填一张表，接法见 `game/mind/说明.md`。改了脑子或者哪张表以后跑：

```bash
godot --headless --path game --fixed-fps 60 res://mind/mind_test.tscn     # 脑子的自检，拿没有美术的样板 BOSS 打，要“全部通过”
godot --headless --path game --fixed-fps 60 res://oil/crane_bot.tscn      # 四种假人打濡墨鹤，只印数：挨几刀、它各招出几回、多久回头
```

`game/` 和用户电脑上的 `game\烛城开场灰盒_落壁影` 是同一份。改了哪一边，另一边也要跟上。

## 改设定，更新网页

1. 改 `docs/`。
2. 推到 `main`。GitHub Actions 重新生成 `public/index.html`，Cloudflare 自动部署到 h1chenf.com。

哪些内容上网页，由行尾的标记决定。标记在 GitHub 上看不见：

| 标记 | 意思 |
| --- | --- |
| `<!-- 剧透 -->` | 结局、净火蜡、主角怎么死的这类，不上网页 |
| `<!-- 内部 -->` | 制作备注和只给协作者看的规则，不上网页 |
| `<!-- 上网页 -->` | 「待讨论」默认不上网页，标了这个的小节才上，显示在“构思中” |

标在标题上管整节，标在别的行上只管那一行和它下面缩进的内容。08 整篇不上网页。

本地看效果：

```bash
pip install markdown
python3 build/build.py docs public/index.html build/template.html
```

网页的视觉改编自 [Antoine Wodniack 的 AW-2025-Portfolio](https://github.com/AntoineW/AW-2025-Portfolio)（CC BY-NC 4.0，不能商用），卖游戏之前要换掉。
