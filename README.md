# 烛城 Taper

2D 横版动作游戏《烛城》的设定、可玩工程和美术工具。设定集网页：<https://h1chenf.com>

| 目录 | 里面是什么 |
| --- | --- |
| `docs/` | 设定文档 01–07，加上 `08-美术统一感规范.md` |
| `taper/` | 新的 Godot 工程，游戏以后都做在这里。现在是黑剪影加雾的灰模：第一章从村子一路走到残亭，主角在里面能走能打 |
| `game/` | 旧试玩版的 Godot 工程。放下了，留着对照，不再往里加新内容 |
| `tools/art/` | 做图用的脚本，说明在 `tools/art/README.md` |
| `tools/billiards/` | 台球自检用的标准答案、球上的号码图、撞球吃库的声音是怎么出的；`pack/pack.sh` 把台球单独打成 Windows 压缩包发给别人玩 |
| `site/`、`public/` | 网站。`site/` 是源头：模板、样式、脚本、图和字体；`public/` 是生成好的网页，别手改 |
| `制作总表.md` | 整个游戏要做的东西，一行一个，各做到哪一档 |
| `CLAUDE.md`、`AGENTS.md` | 给 AI 协作者的规矩，两份内容一样，改的时候一起改 |

## 新工程 `taper/`

用 Godot 4.7.2 导入 `taper/project.godot`，按 F5。世界用米和秒，打斗都在一个平面上，镜头从侧面看，不转。按键写在屏幕最上面，头一次打起来自己收掉，按 F2 叫回来；全的在 `tools/taper/先看我.txt`。Windows 上不用开编辑器，双击 `taper/烛城.bat` 从标题开始玩，能挑三个档、调音量、改键；`taper/走第一章.bat` 不过标题，直接接着上回走第一章，头一回从修锁铺屋里走起；`taper/给别人试.bat` 给没玩过的人，每开一回是一个新的空档，试玩用的键和开关都不管用；`taper/玩灰模房.bat` 进单独试打的房间，`taper/打裁缝.bat` 直接进打裁缝那间。

打开就是打濡墨鹤那间，按 Esc 能去走第一章、打裁缝那间、木桩和台子那间。

第一章从修锁铺屋里开始，门闩着，跳过右边的窗台出去；外头分四段：村子（出城门洞到崖边路）、上头的晒坪和风雨廊桥、崖脚、残亭。走到头自己换到下一段，有石阶的地方按上、按下换上下两条路，在修锁铺那扇亮着的窗下按上能翻回屋里。四段身后是同一片真的地形，看得见的塔和对岸都在它该在的地方。崖脚头一截残墙上贴着一只落壁影，走近了会淌下来拦路。

崖边路、崖脚各有一盏能点的灯，四米以内按 E，自己走过去点上、歇脚，回满血；正打着不行，灯火窜一下就灭；他站在落壁影够不着的地方，两秒半以后它自己回墙上，就能歇了。碎了在最后用过的那盏边上醒；头一次碎，或者一盏都没点过，回修锁铺屋里。点灯、歇脚、打赢濡墨鹤、碎的那一刻都当场存盘，关了再开接着走，存在 `%APPDATA%\Godot\app_userdata\烛城\save\`，三个档一个一份，设置在旁边的 `settings.json`；要从头走，按 Esc 点“从头走第一章”。在残亭按 Z 是再打一场，存档里也不算赢了。单独试打的几间不沾存档，碎了回门口。

走第一章的时候按 T（手柄 LT）看地图：眼前这一幕缩进一张白蜡纸里，走过的房间是黑影，没走过的是墨，走进哪间记哪间，跟着存档走。再按一下看整张图，左右挑地区，按 J 凑近看；Esc 随时直接回去。打着的时候打不开。

给别人试的时候，这个人的存档、设置和一份 `流水.txt` 放在 `taper/给别人试/几月几日_几点几分/` 里，不碰自己的三个档。流水记的是几分几秒走到哪、在哪儿站了半天、跟谁打了多久、碎在哪、哪句提示写了几回才会、按了哪些没用的键、在哪儿按了没反应，只在这台电脑上，不联网，标题那页写着；看完了把那个文件夹删掉就行。

打裁缝那间只有她第一幕的一个来回，八秒，反复打：两个人每一轮都补满血，她砍不死。Esc 那一页还有镜头的开关和每招顺不顺手，点了就记进 `taper/打鹤那间_我挑的.txt`；壳的四段也在那一页点着换：血、伤害、架刀当场跟着变。F1 换着看镜头的三种远近，Tab 开练功房。

不开窗口的自检，改了 `taper/` 就要跑，要“全部通过”。合并请求动到 `taper/` 时，GitHub 会自动跑同一条：

```bash
bash taper/check.sh              # 全部，一分钟左右
bash taper/check.sh move,camera  # 只跑这几条
```

改了脑子、濡墨鹤的表或者它的身子，换几颗随机种子再看一眼，`--trace` 会印每一段挨了几刀：

```bash
godot --headless --path taper --fixed-fps 60 -- --selftest=duel --seed=7 --trace     # 换成 mind 就是看脑子自己
```

打成 Windows 包，解压就能双击开：

```bash
bash tools/taper/pack.sh /tmp/out           # 出 /tmp/out/烛城灰模房.zip：打开就是打濡墨鹤那间，试手感用。要先装 Godot 4.7.2 的导出模板
bash tools/taper/pack.sh /tmp/out 第一章    # 出 /tmp/out/烛城_第一章试玩.zip：给没玩过的人，从标题进来，没有试玩用的键；存档和流水在 exe 旁边的 试玩记录/，玩完发回来。画面换好以前别往外发
```

| 文件夹 | 放什么 |
| --- | --- |
| `core/` | 米和秒的口径、按键表、按键缓冲、声音（`sound.gd`；声音文件、每样放多大、怪哪一格响哪一声，都在 `sfx/`）、用户点了什么（`picks.gd`）、存档（`save.gd`）、设置（`settings.gd`） |
| `camera/` | 跟人的镜头。平时一种大小，有特写时推近，要看清场景时拉远；哪些时刻推、拉写在 `MOMENTS` |
| `rooms/<名字>/` | 一间房一个文件夹，都从 `rooms/room.gd` 长出来；哪儿要看景，填在房间的 `sights` 里。`godot --path taper -- --room=<名字>` 直接进那一间 |
| `rooms/outdoors.gd` | 外头的房间从它长出来：路只写一条折线，碰撞和看得见的石板都照它搭；走到头换到哪间，填在 `ways` 里 |
| `world/` | 外头几间共用的那片地形，和它的天、水、雾、塔。网格 `chapter1.scn` 由 `tools/taper/world/bake.sh` 出，别手改。哪几盏灯能点写在 `lamps.gd` |
| `look/` | 灰模的雾和黑剪影。打到一半才用得上的材质，要在开头交给 `warm.gd` 先画一遍，不然头一回会卡一下 |
| `hero/` | 主角：`hero.gd` 管操控和出招，`loco.gd` 管走跑跳闪，`blade.gd` 管刀在背上还是在手里、怎么拔怎么收，`figure.gd` 摆骨架。手感的数在 `nums.gd` |
| `hero/data/` | 模型、每格的骨架、招式表、第几格响什么。都是工具出的，别手改。每招用新版还是旧版写在 `tools/taper/pick_moves.py`，它从动作总包里挑，脚落在哪、第几格响什么跟着一起重算 |
| `foes/` | 敌人都从 `foe.gd` 长出来。`body.gd`、`tiers.gd` 是挨打的身体和四级反应；`crane/` 是濡墨鹤，它的模型和动作由 `tools/art/blender/ruomohe/engine_pack.py` 导出；`tailor/` 是裁缝，怎么打在 `act1.gd`，动作由 `tools/art/blender/boss_tailor/bake_act1.py` 导出；`waver/` 是落壁影，打法在 `waver.gd`，黑剪影每一格现画，在 `look.gd` |
| `mind/` | BOSS、精英共用的脑子，接法见 `说明.md` |
| `fx/` | 溅开的墨、金芒、引线；`shards.gd` 是主角碎开：碎的那一格把他的身影拍下来，印在裂好了的平面上散开，不认模型 |
| `lab/` | 练功房 |
| `ui/` | 打架时的血条（`blood.gd`）和 BOSS 的针脚（`stitches.gd`）；不会的键写在脚底下的教学提示（`teach.gd`）；按键说明；标题（`title.gd`）、停住（`pause.gd`）、设置（`options.gd`）三页，都从 `page.gd` 长出来；地图（`map.gd`）。`ui/data/` 里的料子是 `tools/taper/ui_cloth.py` 画的，`ui/map/` 里的是 `tools/taper/map/draw/` 画的，`ui/menu/` 里的字体、窗、笔画是 `tools/taper/menu/` 做的，都别手改；地图上加一间房、菜单上换字体改窗，照那两处的 `读我.md` |
| `test/` | 自检，一条一个 `t_<名字>.gd`；`bot.gd` 是打鹤的假人，`bench.gd` 量帧（`-- --bench=30`，要能渲染） |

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
2. 推到 `main`。GitHub Actions 重新生成 `public/`，Cloudflare 自动部署到 h1chenf.com。

合并请求动到 `docs/` 或 `site/` 时，GitHub 会先生成一遍。死链接、剧透词、找不到的小节都会在这里拦下来。

哪些内容上网页，由行尾的标记决定。标记在 GitHub 上看不见：

| 标记 | 意思 |
| --- | --- |
| `<!-- 剧透 -->` | 结局、净火蜡、主角怎么死的这类，不上网页 |
| `<!-- 内部 -->` | 制作备注和只给协作者看的规则，不上网页 |
| `<!-- 上网页 -->` | 「待讨论」默认不上网页，标了这个的小节才上，显示在“构思中” |

标在标题上管整节，标在别的行上只管那一行和它下面缩进的内容。08 整篇不上网页。

本地看效果：

```bash
pip install -r site/requirements.txt
python3 site/build.py --out /tmp/site
python3 -m http.server -d /tmp/site 8000      # 打开 http://localhost:8000
```

## 改网站

首页背后是一片当场算出来的雨夜，往下滚就从崖边一路爬到塔顶的火跟前。七章各一页。

| 在 `site/` 里 | 管什么 |
| --- | --- |
| `site.toml` | 正文以外的字、首页用哪几张实机图、哪些表格换一种摆法。多数时候只用改这里 |
| `templates/` | 网页的骨架。`blocks/` 是表格换的几种摆法，`parts/` 是署名和章节号 |
| `css/`、`js/` | 样子和动作。`js/tower/` 是那片雨夜：塔的形状、贴图、光、镜头 |
| `static/` | 图片、字体，还有要放在网站根上的几个文件 |
| `build.py`、`content.py`、`check.py` | 生成网页、读 `docs/`、生成完自己检查一遍 |
| `tools/` | 下面三样，偶尔才用 |

```bash
python3 site/tools/fonts.py        # 提醒“字体里缺字”时跑，重新挑字。要装 fonttools brotli skia-pathops
node site/tools/stills.js          # 改了雨夜的画面以后跑，重拍七章的页头和分享封面。要装 playwright
python3 site/tools/figures.py      # 主角换了模型以后跑，重出网页上的几张剪影。要装 numpy pillow
```

字体是朱雀仿宋和思源宋体，都是 SIL OFL 1.1，可以商用，许可证在 `site/static/fonts/OFL.txt`。
