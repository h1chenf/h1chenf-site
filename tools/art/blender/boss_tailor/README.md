# 裁缝（BOSS 3，银发版）：模型、骨架、招式、关键姿势图

> 动手前先按仓库根目录 `CLAUDE.md` 读 `docs/08-美术统一感规范.md`。招式名字、节奏、二阶段的路数都是工作稿，用户点头前不算定案，也不装进游戏。

用户定过的（12-22）：银发版，用 Tripo 建过一次，够用；身高是主角的 1.5 倍（2.62 米，含高跟），不加大；**没有任何台词**；普攻打不飞、打不断她；不许“一刀过去停住摆姿势，然后才出伤害”；行动逻辑和动作参考《影之刃零》，第一版嫌太呆；场地和整体大概动作先给他看，他点头再往下做；**脚踝和靴子一定要注意，别再断脚踝，必要时脚可以不贴地**；平涂不行（没有细节）。

现在到哪了：一阶段的新打法做完了（短片发给用户，等他说方向对不对）；二阶段是草稿，**等他点头才往下做**；断脚踝修好了，两个阶段都量过。

## 数据

大文件不进仓库，在项目文件 `art-tools/boss-tailor/` 里（`模型_第1次/`、`绑骨_第1版/`）。拷到一个目录，用 `TAILOR_DATA` 指过去：

| 文件 | 是什么 | 谁生成 |
|---|---|---|
| `src.glb` | Tripo 出的原模型（项目文件里叫 `模型_第1次/model.glb`） | 用户批准过的那一次，别再跑 |
| `half_blade_prop.png` | 半片剪刃单物图（`tailor_silver_04_half_blade_prop.png`） | 用户的图 |
| `tex0.jpeg` `tex2.png` | 底色、法线 | `model/s1_import_glb.py` |
| `tailor_rig.npz` `ao.npy` | 骨架、权重、布点；遮挡 | `model/s2` 到 `s5` |
| `shear_low.npz` `half_shear_tex.png` | 剪刃模型和贴图 | `model/shears.py` |
| `hero_poses.npz` | 主角的几个黑色剪影，只用来比大小 | `hero_silhouette.py`（要主角那套 `body3.py`） |
| `LXGWWenKai-Regular.ttf` | 出图用的霞鹜文楷 | 自备 |

## 跑法

要 Python 3.13、`bpy numpy scipy scikit-image numba pillow fast_simplification`，Godot 4.7，`xvfb-run`。

```bash
export TAILOR_DATA=~/tailor_data TAILOR_OUT=/tmp/taper_tailor GODOT=/path/to/godot PYTHON=python3
# 从原模型重搭骨架（约 20 秒；平时不用跑）
for s in s1_import_glb s2_label_parts s3_skeleton s4_cloth_rig s5_occlusion shears; do $PYTHON model/$s.py; done
# 摆动作时看灰模，顺便打印自检（滑脚、够不着、刀尖入地、穿身、关节一跳）
$PYTHON preview.py kuai1 t=0,16,28,41,54,62 cols=6
# 重出第一版的姿势图（只认旧招名，见“还没做”）
./render_sheet.sh "sanbu huaxian" "0"
```

## 进游戏（现在只在云端试打，没装给用户，也没进 `game/`）

```bash
$PYTHON bake_game.py all          # 动作、伤害框、模型烘成游戏读的数据，四核约四分钟；只改了几招就 clips 招名 …，只改了数就 pack
$PYTHON bake_game.py reach        # 每一刀在她面前多远挨得着，看有没有贴身的死角
./try.sh build                    # 拼一份试打副本，底是仓库的 game/（要和用户电脑上的一样；不一样就用 BASE 指过去）
./try.sh bot fight 3 60 log       # 假人打一遍，不开窗口；假人有哪几种、能加什么选项，见 game/zz_test/tailor_bot.gd 开头
./try.sh bot dodge 1 11 tu        # 查图：有没有哪张图漏了登记、打的时候才现读（要报“没有”）
./try.sh bot fight 1 3 jiao       # 量脚踝：折过头的要是 0，鞋底不扎地，踩实的脚一格别漂太多
./try.sh shots 目录 kuai1:28,41,54:2.0:1      # 某一招某几格的画面；再加一个 :-1.7 就是主角这段时间里往左走 1.7 米（看绕背、穿身）
./try.sh film 目录 9 11 dodge 41              # 第 9 到 11 次换动作的衔接画面，号照 log 印的
./try.sh lu 目录 200 800 show 25   # 把整场画面一格一张录下来（720p），响过的声音和她的拍子记在 lu_*.txt 里，剪短片用
./try.sh test                     # 装了她以后，游戏原有的四条自检
```

- 她不改别的敌人，只在 `player.gd`、`room.gd`、`rooms.gd`、`art_cache.gd` 里按锚点插几行（`patch_game.py`）：投技抓人、封一项能力、房间自己指定场地和图清单、认得 `boss/` 里的图。锚点对不上会停下来报错，不乱改。
- **不顿的规矩**（全游戏一样）：她的三张贴图走 `ArtCache.tex()`，名字在 `tailor_data.gd` 的 `ART`；她在哪个房间，那间的场地脚本就写一个 `static func art_list()`，把 `TailorData.art_list()` 带上（照 `game/zz_test/tailor_arena.gd` 抄）。人还在隔壁，贴图和动作表就在后台读好了。加了新图要写进 `ART`，一张最多 4096 见方；别在每格里开文件。
- **怎么打和怎么画是分开的**：`tailor.gd` 只管打，`tailor_view.gd` + `tailor_body.gd` + 着色器只管画。最后要什么画风还没定（用户：画面里不能像一个 3D 人物），现在是活的 3D 直接渲，算临时的；换画法不用动打架的部分。`tailor_figure.gdshader` 里压成四块平色的那一档（`flat_look`）默认关着，用户看了平涂说不行。
- 投影子用的是另一个 1.2 万面的粗身子（数据里 `c_` 开头的那几组），画面上看到的那个不投影，省一半多时间。
- 挨打、失衡、被架开用全游戏共用的 `feel/body.gd`，数在 `feel/分级表.json` 的 BOSS 那一级，这里不另写。她自己的数（血量、远近、一串几招、踱几格、封多久）全在 `fight_table.py` 的 `FIGHT` 和 `MIND`。

她怎么打（都是起步的做法，用户没逐条点过头；挑招在 `tailor_mind.gd`，招和份量在 `fight_table.py` 的 `MIND`）：

- **两个架子**：一阶段 N（左脚在前，双刃张成剪口对着人）和 A（右脚在前，刚砍完）；二阶段换成一把大剪，T（拖在身后，表里也写 N）和 F（扛在左肩后头，表里也写 A）。每一招从一个架子起、落到一个架子，谁都接得住谁。
- **一串一串地打**：每一招有一格“能接”（`link`）和一格“又挡得住”（`free`）。走到能接的那格才看上一组刀的结果和主角在哪，再按份量挑下一招：架住了借力换一边或者照抡，闪到背后就回身劈，退远了就追刺，砍中了有时候不追、压着步子逼过去。刚用过的招份量打折。一串接几招、两串之间踱几格看谁占上风（`edge`）。
- **没出手的时候**她不站着：远了逼近，近了往后绕；正面砍她都挡得开，挡两三下就反斩（`riposte`）。两秒里真挨了三刀就往后跃开再扑回来，或者当场抢一刀（`press`）。
- **还手的空子**：一串里被架开三次、收不住的大招（`stuck` 那几格）、绕背和跳起来的那一下。失衡攒满照全游戏的规矩瘫 3 秒。
- **给主角的公平**：一口气的几刀算一组（同一个 `id`），架住或闪过头一刀，后面几刀不追。下一组碰到人之前，主角的架刀和影穿一定已经能用了，不够就拉长起手；碰到人之前最后 8 格快慢永远一样。0 死的主角每一招都有办法应付：金的能架能闪，红的和投技只能闪。
- **脚下**：进游戏以后按主角站在哪把步子放大缩小（`flow` 的 `arm`、`lo`、`hi`），踩住的脚由 `tailor_pose.gd` 钉在地上；换招带着上一招的惯性接过去。钉住的脚离该在的地方太远（换了动作、往前冲被人挡住），就抬起来迈一小步，不贴着地拖过去。
- **挨刀**：只有身子一缩（`flinch`），手和刃不动；刃被架住才整个人往回晃（`nudge`）。
- 有余地的时候，碰到人的那一格会凑到曲子的三分之一拍上（`_time_it`）。瘫着、露空子的那几秒不跟拍子，按实际时间算。
- 剪断腕上的线封一项能力，砍中她三下或者十秒还回来；影穿封着的时候不出只能靠影穿躲的招。

照着《影之刃零》学的是这几条：敌人一串一串不停地出招，攻和挡混在一起；挑下一刀先看局面、看上一刀打成什么样（他们自己说的是最高难度的 BOSS）；几乎每个动作都能接进下一个；往后一跃是要扑回来的提示。按情形给招换份量再抽，是看《只狼》的敌人逻辑分析学的。
出处：[PC Gamer 试玩](https://www.pcgamer.com/games/action/chinese-action-game-phantom-blade-zero-didnt-click-for-me-until-i-realized-its-deep-commitment-to-wuxia-film-authenticity-meant-i-had-to-relearn-how-swords-work/)、[GamesRadar 采访](https://www.gamesradar.com/games/action/phantom-blade-zero-bosses-might-normally-have-soulslike-elements-but-on-harder-difficulties-their-ai-borrows-from-fighting-games-he-will-analyze-the-situation)、[Vice 采访](https://www.vice.com/en/article/soulframe-ceo-of-s-game-and-the-creator-of-phantom-blade-zero-details-how-it-differs-from-any-other-action-game-on-the-market-exclusive-interview/)、[Epic 采访](https://store.epicgames.com/news/phantom-blade-zero-interview-kung-fu-combat-approachability-authentic-wuxia-homage)、[腾讯](https://news.qq.com/rain/a/20251226A089TI00)、[UCG](https://www.ucg.cn/newsinfo/11367956.html)、[《只狼》敌人逻辑分析](https://www.163.com/dy/article/IJITRK2U0526DPBA.html)。

自检要看的几样：假人被哪一刀打中（只会躲、只会架、老跳、老离远的都该是空的）、她站着最久几秒（超过四秒多半是有个站位她什么都出不了）、只会躲的假人那一局里有没有哪一招来回放（缺接法）、换招时哪儿一跳（`pop`）、会还手的假人 0 死打得赢、只会贴脸乱砍的（greedy，两个阶段都要）一局都赢不了。

## 脚踝和靴子

她穿硬筒细高跟，静止时脚背差不多已经绷直，小腿和靴子之间最多：往前压 17 度、往后绷 20 度、往边上歪 10 度、拧 12 度。原来 58 段动作里 77% 的脚折过了头，真打起来 85%；现在都是 0。

- 招式里照旧写“脚想摆成什么样”，不用自己算。`boots.py` 照小腿的朝向把靴子收回到弯得到的范围里，再重新踩到地上：弯到头就提跟、立到鞋尖、细跟点地、翻到鞋边，或者离地。角度前后几格揉匀，膝盖跟着脚尖走。
- 进了游戏，接动作、钉脚都会让小腿和靴子再错开，所以 `tailor_boots.gd` 画之前每一格再收一遍。度数和鞋底的轮廓从 `boots.py` 导过去（`tailor.json` 的 `boots`），只改一处。
- `foot` 表里每只脚两个数：怎么放着（0 抬着，1 踩实，2 贴着地自己滑，3 踩着线跟胯一起滑）和鞋底离地多高。
- 贴地滑（`slide`）头几格慢慢带起来，会比写的时刻早动两三格，不然膝盖一格弹过去。腾空的脚快蹭到地时，提前几格自己往上收。
- 只看脚踝角度查不出腿的毛病，改了腿要逐格看膝盖和脚走的路（`preview.py 招名 zoom=foot_R`）。
- 只改腿脚的话，同一个种子的假人改前改后打出来的前二十来招一样，时刻也一样：各跑一场，能一格一格对着看。

## 文件

- `taper_math.py`：向量、旋转、时间线 `Curve`、落脚 `Feet`、刀转的斜面 `plane/wheel`。从主角的 `body3.py` 抄来的公共部分。
- `engine.py`：动作引擎。一招 = 一个 `Move`，`m.key(tick, ...)` 写姿势（同一个 tick 再写一遍 = 改掉前面的），`build()` 出每 tick 全身，`check()` 自检。`shorter(k)` 同一招走小步，`about(t0, t1)` 一整圈改成半圈。
- `boots.py`：脚踝能弯多少，弯到头了脚怎么离地。`engine.py` 每格都过一遍。
- `cloth.py`：裙摆（左右两片各 8×5 个布点）、前襟、长发，每 tick 真算，会自己飘，不穿腿。
- `moves_flow1.py`、`moves_set1.py`：一阶段现在用的动作，前一个是架子、步法、连打、挡和被架开，后一个是四个大招（合剪、踩线滑斩、飞刃回线、邀舞）。
- `moves_flow2.py`：二阶段现在用的动作（草稿，等用户点头）。
- `moves_phase1.py`、`moves_phase2.py`、`moves_extra.py`：第一版的招，大半不用了；还在用的是邀舞抓住人那段、瘫、剪尽、落败，和几个公共的手型、挂线函数。等用户说完撤掉的两招要不要留，再一起清。
- `move_list.py`：招名 → 编排函数。
- `fight_table.py`：哪几格有伤害、架不架得住、预警在哪（`HITS`）；每段动作从哪个架子到哪个架子、哪一格能接（`CLIPS`）；她怎么挑招（`MIND`）。
- `bake_game.py`：烘成 `boss/tailor/data/`。剪刃换手、脱手的那几格会揉一下（`settle`）；线头系在哪只手、哪片刃也记下来，换招时跟着走。
- `make_sfx.py`：她的临时声音，跟着 `pack` 一起出，默认不放进游戏（要听就 `SFX=1 ./try.sh sync`）。
- `game/boss/tailor/`：游戏里的脚本（`tailor_mind.gd` 想，`tailor.gd` 打，`tailor_pose.gd` 接动作、钉脚，`tailor_boots.gd` 收脚踝，`tailor_view.gd` 画，`tailor_body.gd` 渲她，`tailor_sound.gd` 出声）。`game/zz_test/`：云端试打的房间和假人，不装给用户。
- `key_sheet.py` `export_godot.py` `godot_sheet/`：第一版姿势图的排版，Godot 无头渲染人和剪刃。

## 坑

- Tripo 的贴图坐标是按面角存的，不是按点；V 从下往上，进 Godot 要翻。
- 模型右手、左手都多长了一截第六指，`s3` 里压掉了。
- 合剪时铆钉放太高会挡脸，放太远两只手够不着指环。
- 刃停着不动时要让刃面朝镜头（`edgeR/edgeL=90`），不然侧面只剩一条线。
- 脸在侧视图里只看得见头发，所以 `LOOK3` 让她的脸往镜头这边让 26 度。
- 前襟窄，布料里限制了它往两边最多甩多少（`lat`），不然会翻到大腿外侧。
- 前臂拧过半圈，角度从 180 度那边绕回来，画面上会一格之内拧一整圈：`_unroll` 逐格挑不绕的那条。
- 胳膊肘、手腕朝哪边是按姿势猜的，伸直的那一格会翻面：限制每格最多转多少度。
- 接动作时骨头要按“相对胸口、相对胯”各走各的近路，一节一节相对父骨去转，手会抡一大圈。
- 左右翻过来画（`facing` 换边）会把转圈的方向也反过来，所以转身不能靠翻，要单做一段（`flip`：走完是反着的架子，接下一招的时候才翻面）。挑下一招要按翻过来以后的方向量远近（`_eyes`），不然会又转一次。
- 主角站在她身子里（距离差不多是 0）要算“在背后”，不然她什么都挑不出来。
- 只会躲的假人老绕到背后：那一格要是只有一招可接，整局就一招来回放。每种情形至少留两招。
- 腿的合页轴要用“胯到脚踝”去叉膝盖朝的方向，不能用大腿的方向：蹲到底时膝盖比胯还高，会反过来，整条腿拧半圈。
- 截图时 3D 那边的位置要手动推一把（`force_update_transform`），不然 2D 已经翻过来了、3D 还是上一格的，人会跑到屏幕另一头。那是截图的毛病，不是游戏的。

## 还没做

- 二阶段等用户点头。点头以后要修的：`chuan2` 从身上钻过去的那几格比算好的早 3 到 6 格碰到人，该按头一格活的刃去量；`lun2` 接 `hui4` 剪尖跳 0.43 米；再录两个阶段连起来的整局。
- 撤掉的两招（吊在线上弹三道粉线再剪、圆舞合剪）留不留，等用户说；说完把三个旧文件、`key_sheet.py` 里的旧招名、`tailor.gd` 里只给弹粉线用的 `aim` 一起清掉。
- 主角“被请住手”的图：现在借受击的那一张，手没抬起来，看着像要剪他的头。要用主角那套 `body3.py` 补一张。
- 真正的场地（针塔二层风廊，用户给了歌剧院戏台的概念图，在另一个线程定）：净高至少 7 米（踩着剪子扎下来那招最高的时候头在 6.8 米；再矮就让她钻进梁上的黑里，只看得见剪尖）；石墙黑的地方要有雾或者灯把主角托出来；主角走得到的边比她的边最多宽 1 米，再宽他缩在墙角她就够不着。
- 她自己的声音先关着：用户说先不用出声音，等他开口再做。第几格该响什么已经写在 `fight_table.py` 的 `SOUNDS`；`make_sfx.py` 滤出来的那几样只是占位（没有音高），真做的时候换 wav 就行，规矩看 `docs/07` 的“音效的质感”。

## 曲子

两首主题曲（用户电脑 `Suno精修实验\曲子1`、`曲子2`）量过，都是一分钟 98 拍上下（第一首 97.96，第一拍在 0.240 秒；第二首是 3/4，一小节 1.218 秒，正好是她的两拍，第一拍在 0.232 秒）。照原速打，圆舞两刀之间不到 0.6 秒，0 死的架刀和影穿冷却都赶不上（只会架的假人挨打，会打的 4 局全输），所以把曲子放慢到 90 拍配她，不改音高：第一首 `ffmpeg -af rubberband=tempo=0.91875`，第二首 `0.91352`。曲子怎么跟着转阶段走还没定。

- 两首都是一拍分三份（一份 13.3 格）。新打法不照拍子排招，只在有余地的时候把刀凑到“份”上。
- 刃碰到人比标的那一格平均晚 3 格，所以曲子要早 3 格放。
- 影穿蹭着刃的那一下慢动作、瘫和落败开头的慢动作里，曲子要跟着一起慢（`pitch_scale = Engine.time_scale`），不然拍子会错开。
