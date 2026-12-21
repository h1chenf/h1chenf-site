# 《烛城》美术工具链（3D 转像素管线）

> 动手做任何美术产出前，先按仓库根目录 `CLAUDE.md` 读 `docs/08-美术统一感规范.md`。
> 这里的脚本只是工具，冒烟测试里的分辨率、帧数都是测试值，**不代表**第 8 节 `[待定]` 参数已定。

## 一键安装

```bash
bash tools/art/setup.sh            # 安装 + 冒烟测试（云端约 1 分钟）
bash tools/art/setup.sh --no-test  # 只安装
```

云端环境是临时的，每个新会话先跑一次即可；重复执行会跳过已装好的部分。

| 工具 | 用途 | 装好后怎么调用 |
|---|---|---|
| Blender（PyPI 官方 `bpy` 5.3.1） | 主力：建模、绑骨、渲染序列帧、导出 GLB | `tools/art/bin/blender-py 脚本.py` |
| Godot 4.6.3 | 3D 转像素、游戏本体 | `tools/art/bin/godot --path 工程目录`（自带 xvfb，无显卡可渲染；加 `--headless` 则不渲染） |
| Sculta（原名 Forma）0.4.7 | 可选：用声明式语言快速出建筑/场景粗模（布尔、倒角），有 MCP | `tools/art/bin/sculta eval --scene --out x.glb --render x.png 文件.sculta` |
| Tripo3D API | 文字/图片出粗模、自动绑骨、套预设动画 | `python3 tools/art/tripo/tripo.py --help` |

## 冒烟测试做了什么

1. `blender/smoke_rig_render.py`：几何体小人 → 5 根骨骼自动蒙皮 → 8 帧走路循环 → Cycles CPU 透明底序列帧 + GLB + .blend。
2. `godot/pixel_smoke/`：运行时加载上一步 GLB → 低分辨率 `SubViewport` + 最近邻放大 + 正交侧视 → 逐帧截图存 PNG（对应 08 第 7.2 节的引擎渲染要求）。
3. `sculta/smoke_wall.sculta`：带门洞的墙 + 台阶，布尔运算后导出 GLB。

产物默认在 `/tmp/taper-smoke`。

## 已有的美术脚本（12-14 / 12-15，均为暂定方向的工作稿）

| 目录 | 内容 | 怎么跑 |
|---|---|---|
| `godot/pixel_lab/` | 第 0 阶段 3D 转像素测试场：几何体小人、60px 高度、黑色活扣引线（挥刀拉紧瞬间闪亮）、雨巷/修锁铺背景 | `tools/art/bin/godot --path tools/art/godot/pixel_lab -- --capture 输出目录`；拼对照图用同目录 `make_sheets.py` |
| `blender/diaojiao/` | 开局寄居巷：吊脚楼模块化构件 `kit.py`、开局雨巷场景 `scene.py`（V 形梯田河谷、喀斯特峰林、针塔）、`pixelize.py`（雾/雨/分色到 640×360）、`export_controls.py`（给 ComfyUI 的底图/深度/线稿） | 需要 `pip install bpy==5.3.1 OpenEXR numpy`；`python scene.py alley out.exr` → `python pixelize.py out.exr 输出目录/` |
| `blender/protagonist/` | 主角「无面送行人」第一版模型 `protagonist_v1.glb`（约 500 面、18 骨、idle/run/swing），`scene.py` 默认把它放进雨巷；可用环境变量 `TAPER_HERO_GLB` 换别的模型 | 生成它的脚本 `protagonist_v1.py` 当时只留在一个临时会话里，没能入库；以后改主角直接在 Blender 里改或重写生成脚本 |
| `concept/tower_silhouettes.py` | 烛塔 8 个剪影方向（用户已选 ⑦ 针塔） | `python3 tools/art/concept/tower_silhouettes.py 输出.png` |

| `blender/protagonist/v4/` | 主角现行模型（12-16，用户给的 Tripo 模型）：`debun.py` 去发髻 → `rig_hero.py` 绑骨（29 根骨头，含下摆四片布骨）、分材质、配直身环首刀 → `hero_rigged.glb`、`huanshoudao.glb`、`hero_rig.json`；`sprites/` 是烘好的 60px 精灵 | `bin/blender-py blender/protagonist/v4/rig_hero.py`（不用 Tripo、不花积分） |
| `blender/anim/` | 侧视动作管线：`planar_pose.py`（按画面角度摆姿势、自动踩地、下摆布料规则）、`moves_hero.py`（18 个动作的关键帧表：待机、走、跑、跳三段、落地、劈 / 撩 / 力劈 / 扎、蹬地突进、空中斩、坠刺、架刀、架崩、受击、翻窗）、`softraster.py` + `bake_hero.py`（烘成颜色 / 法线 / 遮罩 / 刀光四张图 + 帧表）、`hero_palette.py`（色板，可调）、`hero_lighting.py`（近灯 / 远灯打光的参考实现）、`preview_hero.py` / `preview_rig.py`（静态预览图）；12-17 加：`moves_blade.py`（14 招刀谱里 0 死就有的 9 招的关键姿势，每招 蓄势 / 爆发 / 过冲 / 收刀）、`hero_render.py`（任意倍数画一个姿势）、`pose_rules.py`（用户定的姿势硬约束逐拍自动检查：前倾、拧转、沉胯、手腕不过额、副手、刀不竖，以及第三版加的刀不穿腰、不拗腕、不挡脸、爆发帧两两不撞脸）、`pose_sheet_hero.py`（关键姿势图 + 判定帧按 180px 实际大小的图，每格底下印量出来的数）、`blade_fx.py`（爆发帧的刀光：以握刀肩为轴的弧片，立面劈撩 `plane`、横扫 `round`、贯刺气环 `thrust`，可带墨边 `ink` 和砸地墨溅 `splash`，颜色用 08 的刀光素白；现在只画在姿势图上，进游戏时照这几种形态做进 `hero_fx.png`），`planar_pose.py` 多了拧腰 `twist` / `hip_twist`、出画面 `<关节>_z`、`sword_roll`、双手握刀 `grip2`、两脚踩实 `planted()`（姿势里写 `support="f"` 换支撑腿、`lift=True` 另一只脚离地）、回头 `head_yaw`、回身出刀 `back=True`（前倾按朝身后量）、脚尖朝身后写 `foot_n=180`（脚掉头后脚底仍朝下） | 先跑上一行的 `rig_hero.py`，再 `bin/blender-py blender/anim/bake_hero.py --actions`；预览：`.venv/bin/python blender/anim/preview_hero.py blender/protagonist/v4/sprites 输出目录`；关键姿势图：`bin/blender-py blender/anim/pose_sheet_hero.py --out 输出目录`（约 20 秒） |
| `blender/anim/moves_blade_anim.py` + `bake_blade.py` + `anim_sheet.py` | 主角刀谱九招进游戏（12-17；12-18 补过程图：预备 + 蓄势到爆发之间 1–2 张半路，不靠刀光也看得出刀走哪条路，节奏放慢；`anim_sheet.py` 出逐帧对照图并逐帧查硬约束）：把 `moves_blade.py` 的关键姿势排成逐帧动作（每帧停几个 1/60 秒），接在现有图集后面烘成像素 60px 一招一行 + 油画 360px 一招一组图；身子烘在原点，位移写进帧表 `adv_px` 由游戏推节点；刀光默认不烘，加 `--fx` 才烘；加 `--wake` 另把每招出刀那一帧“刀扫过的空间”写进帧表的 `wake`（`blade_fx.wake_ribbons`），给透明的折射刀痕用（刀痕暂时没装，默认不写） | `.venv/bin/python blender/anim/bake_blade.py --base-pixel <工程>/hero --base-hd <工程>/oil/art/hero --out 输出目录` |
| `godot/hero_blade_game/` | 九招的游戏侧：`game/` 是盖进可玩工程（开场 + 落壁影 + 残亭）的文件（`player.gd` 按 tick 驱动的招式表、`selftest.gd` 加九招检查、图集和帧表），`apply/` 是把改动打到别人改过的文件上的补丁脚本；`wake/` 是 12-17 做的刀痕：挥刀不出白光，刀扫过的空间把背后的画面折一下再荡平（`blade_wake.gd` + `shaders/blade_wake.gdshader`，像素房间和残亭各一层）；制作人说先去掉、做法留着，所以没在 `game/` 里 | 见该目录 README |

### 主角精灵怎么用（给接进游戏的人）

- `sprites/hero_sprites.json`：每个动作一行，`row_y` 是这一行在图里的起始 y，帧从左到右，`origin` 是脚底在帧里的像素位置，`events` 里是打击帧 / 架刀判定帧 / 引线闪亮帧。`root_px` 是每一帧身子相对脚底原点往前送了多少像素（攻击的前踏；游戏里收招时按它把角色节点往前补，人就不会退回原地）。`sprites/hero_fx.png` 是刀光，和本体同一套格子，R 通道三级（255 刃口 / 170 中 / 85 尾），`events.slash` 标的第一帧出新刀光、下一帧留一个暗一级的残痕。12 帧/秒，跳帧播放（不要插值）。
- `hero_color.png` 当 diffuse，`hero_normal.png` 当法线（Godot：`CanvasTexture`）。角色朝右；朝左时水平翻转。
- `hero_mask.png`：R = 右小臂引线（拉紧闪亮用），G = 刀身，B = 刃口。
- 近灯 / 远灯的样子不是两套贴图，是同一张贴图 + 灯光：离灯远时整体乘一个偏冷的颜色，靠近灯时朝灯那侧出 1px 暖轮廓光。算法见 `hero_lighting.py`，数值在 `hero_palette.py` 底部，都是可调的暂定值。
- `hero_anim.glb` 里是同一套动作的骨骼动画（想在 Godot 里直接用 3D 模型实时转像素时用）；导入后把动画插值设成 Nearest 才是跳帧。
- 改动作只改 `moves_hero.py` 再重烘；改颜色只改 `hero_palette.py` 再重烘。

渲染出的图不进仓库，放在项目文件 `art-tools/` 下（`3d-alley-v1/`、`pixel-lab-phase0/`、`protagonist-v1/`、`tower-design/`）。

## Tripo3D

密钥只从环境变量 `TRIPO_API_KEY` 读，**不要贴进聊天或提交进仓库**。在 claude.ai 云端环境设置里配置（环境变量或网络密钥），新会话生效。云端网络还需要放行 `openapi.tripo3d.com`（以及首次下载模型时提示被拦的文件域名）。

```bash
T=tools/art/tripo/tripo.py
python3 $T balance                                     # 验证密钥，不扣费
python3 $T --dry-run text "低模 旧木门" --face-limit 1500   # 只打印请求
python3 $T text "..." --face-limit 2000 --out out/     # 出模并下载
python3 $T rig-check <task_id>
python3 $T rig <task_id> --spec tripo                  # 自动绑骨
python3 $T retarget <task_id> --anim preset:walk --anim preset:idle
```

08 第 7.2 节要求角色 ~1,000–2,000 面、平涂材质，所以出模时建议带 `--face-limit`，贴图拿回来后在 Blender 里换成平涂色块。

## 已知注意点

- bpy 模块里只有 Cycles CPU 可靠可用（EEVEE 需要 GPU 上下文），小分辨率像素渲染几秒内完成。
- Blender 导 GLB 时用 `export_anim_slide_to_zero=True`，让第 1 帧对齐 t=0，Godot 里按帧率逐帧 `seek` 才能一一对应。
- Godot 官方最新已到 4.8，这里按 08 第 7.3 节钉在 4.6；升级只改 `setup.sh` 顶部版本号。
