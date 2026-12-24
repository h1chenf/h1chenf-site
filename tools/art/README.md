# 美术工具

把 3D 模型做成游戏里用的图。出好的图在 `game/` 里，这里是出图的脚本。
动手之前先读 `docs/08-美术统一感规范.md`。

## 装工具

```bash
bash tools/art/setup.sh     # 云端每个新环境跑一次，重复跑会跳过装过的
```

| 工具 | 用来做什么 | 怎么叫 |
| --- | --- | --- |
| Blender 5.3.1（PyPI 的 `bpy`，没有界面） | 建模、绑骨、动作、渲染 | `tools/art/bin/blender-py 脚本.py` |
| Godot 4.7.2 | 跑游戏、自检、截图 | `tools/art/bin/godot --path game`（没有显卡也能渲染；加 `--headless` 就不渲染） |
| Tripo | 用图片出粗模 | `python3 tools/art/tripo/tripo.py --help`。会花积分，**每次都要先问用户** |

Tripo 的密钥只从环境变量 `TRIPO_API_KEY` 读，不要贴进聊天，也不要提交进仓库。云端网络还要放行 `openapi.tripo3d.com`。

## 目录

| 目录 | 做什么 | 出到游戏哪里 |
| --- | --- | --- |
| `blender/diaojiao/` | 开场的寄居巷、村子、村民、崖边路、崖脚 | `game/art/` |
| `blender/ruomohe/` | 濡墨鹤：建模、绑骨、动作、笔锋化 | `game/oil/art/crane/` |
| `blender/foes/` | 伏闩、负笼、悬帷、缄伞、倾担、滞渡 | `game/oil/art/foes/` |
| `blender/boss_hidden/` | 隐藏 BOSS「满壳的自己」：照三视图搭的整个人、49 块能拆下来的壳、三块碎壳，见它的 `README.md` | 还没进游戏 |
| `blender/oil/`、`godot/oil_live/` | 残亭这几屏的油画画面 | `game/oil/art/painted/` |
| `godot/feel_game/` | 打击手感：量刀刃和敌人身子、合成临时打击声、逐格看画面；敌人分级怎么接也写在这里 | `game/feel/` |
| `blender/tailor_stage/`、`blender/organ_hall/` | BOSS 战的场地：裁缝的戏台、蜡封的管风琴大殿 | 还没进游戏 |
| `blender/silk_sanctuary/` | 千线雕像大殿，照用户的图搭的大形；不是 BOSS 场景 | 停在大形，用户说不用细化 |
| `blender/needle_lake/` | 地底针尖黑湖：倒扎白针、黑湖、两岸旧城那一屏，照图搭、出图、出湖面要的几张贴图 | 还没进游戏 |
| `underground/`、`godot/underground/` | 地底连着的四间：空壳静海、针尖栈道、蜡根石阶、蜡根桥。直接按游戏里的面数搭，光算到每个点上，能在 Godot 里从头走到尾 | 还没进游戏 |
| `blender/arena_lite/`、`godot/arena_lite/` | 把做细的 BOSS 场地减面、烘成贴图，变成游戏里跑得动的轻量版；试看工程和着色器 | 还没进游戏 |
| `tripo/` | Tripo 命令行 | |
| `blender/protagonist/v4/` | 主角现行模型和骨架（`rig_hero.py` 从模型绑骨、配刀） | `game/hero/` |
| `blender/boss_moves/` | 五个 BOSS 的专属招式：分镜和会动的样片，只出样图 | 不进游戏 |
| `blender/anim/` | 主角的动作：走跑闪避、招式、技能、出图、出短片，见它的 `README.md` | `game/hero/`、`game/oil/art/hero/`、`game/acts/`、`game/loco/` |
| `godot/hero_blade_game/` | 主角招式、技能进游戏的做法和坑；没装的刀痕特效也在这儿 | |
| `godot/hero_locomotion/` | 走、跑、停、转身、闪避进游戏的做法和坑；在云端截游戏真画面的 `look.py` | |

濡墨鹤、小怪、油画房间各自的跑法和坑写在它们目录的 `README.md` 里。

### 开场场景（`blender/diaojiao/`）

```bash
bash tools/art/blender/diaojiao/build_game_art.sh    # 重出 3D 图层，约 8 分钟，直接写进 game/art/
cd game && node art/bake.cjs                          # 重画 2D 图层：远山、腰云、路面、松枝、檐口（Node 22 以上）
```

- `kit.py` 是吊脚楼构件（屋顶、墙段、门窗、柱子、栏杆），`scene.py` 搭开局雨巷，`village.py` 搭村子，`villagers.py` 是十个村民，`descent.py` 是下崖石阶到空寨坡入口。
- `strips.py` 把场景渲成横向卷轴的分层长图：活动层用正交相机，后排和远景用透视相机，每层都是透明底。`strips_px.py` 再加雾、分色，存成 PNG。
- 只看一张雨巷：`blender-py scene.py alley 出.exr`，再 `python pixelize.py 出.exr 输出目录/`。想摆一个主角比大小，把模型路径放进环境变量 `TAPER_HERO_GLB`。
- `export_controls.py` 给 ComfyUI 导出底图、深度和线稿。

## 设计图在哪

设计图和参考图不进仓库，在项目文件 `art-tools/` 下：

| 内容 | 文件 |
| --- | --- |
| 灯芯墙影（选的是方案 B） | `shadow-options/灯芯墙影_三种含蓄画法.png` |
| 尺度表 | `region-styles/尺度表.md` |
| 各地区建筑风格 | `region-styles/地区建筑风格_初步提案.md` |
| 据点村落 | `region-styles/据点方向B_坡地村落_fable优化.png` |
| 开局雨巷 | `region-styles/开局_寄居巷_中式吊脚楼_关键图_v3_群山层次.png`、`3d-alley-v1/` |
| 针塔 | `tower-design/烛塔造型探索_8个剪影方向.png`（选的是 ⑦） |
| 入火世界的螺旋塔 | `tower-spiral/` |
| 据点里的人 | `npc-design/据点NPC角色设计_v1.png`、`_v2.png` |
| 主角模型和绑骨 | `protagonist-model-v1/`、`protagonist-rig-v1/` |
| 主角九招和技能 | `hero-blade-moves/` |
| 濡墨鹤 | `ruomohe-elite-v3/`、`ruomohe-moves/` |
| 六只洇影 | `foes-batch/` |
| 油画房间 | `oil-layers/`、`line-verify/` |
| BOSS 场地，和它们的轻量版 | `boss-arenas/` |
| 全图地图（还在讨论） | `world-map/` |

## 通用的坑

- `bpy` 模块里只有 Cycles 的 CPU 渲染能用，EEVEE 要显卡。
- Blender 导 GLB 用 `export_anim_slide_to_zero=True`，第 1 帧才对得上 t=0。
- Godot 用的是兼容渲染器（gl_compatibility）。灰度加透明的 PNG 在不同显卡上通道排法不一样，`game/art_cache.gd` 把它当 RG8 读。
- 新图装进 `game/` 要登记到 `game/rooms.gd` 的 `art_of()`（残亭是 `game/oil/oil_room.gd` 的 `art_list()`），漏了就会在打的时候现读，画面猛地一顿；`--selftest` 会报漏了哪张。一张图别超过 4096×4096，动作表用 `ArtCache.table()` 读。
