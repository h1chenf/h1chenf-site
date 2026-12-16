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
| `godot/opening_greybox/` | 开场可玩段，约 35 秒：灯芯家亮着的窗、翻窗 → 寄居巷 → 坡地村落 → 出寨门走崖边路见针塔。近景（会走到、会重复用的构件）是 3D 建模渲染的分层长图；远景（天、针塔、五层喀斯特山、流云谷雾）、前景压边和四角压暗是 2D 直接画的；地面倒影、雨、檐滴、水花在 Godot 里实时做。主角用 `protagonist_v1.glb`。A/D 走、空格跳、J 挥刀、R 重来、F2 关掉雨雾前景看底图 | `tools/art/bin/godot --path tools/art/godot/opening_greybox`；自动走一遍加 `-- --demo`，存关键截图用 `-- --capture 输出目录`；重新生成图层跑同目录 `build_art.sh`（只重跑 2D 部分加 `SKIP_RENDER=1`） |
| `blender/diaojiao/strips.py` | 把 3D 场景渲染成横向卷轴用的分层 EXR（颜色 + 深度；活动层正交、后排透视，各层透明底）。调试开关：`ONLY`、`SKIP_LIGHTS`、`KEY`、`FILL`、`WET`、`AMB`。`far` 模式和 `strips_px.py` 是上一版的做法，开场已不用 | 见 `godot/opening_greybox/build_art.sh` |
| `godot/opening_greybox/paint/` | 开场的 2D 部分。`grade_near.py` 读 EXR，用深度分出路面、瓦顶、立面，保留渲染图的明暗层次，颜色收拢成蓝灰的瓦石、暖褐的木、黄绿的苔（不分色不抖动），加垂藤和草；路面中灰带湿反光、路沿一条高光线、后排进雾，并出湿地倒影图 `*_wet.png`、灯晕图 `*_glow.png`、檐滴位置 `drips.json`；`paint_far.py` 画远景各层和流云谷雾；`paint_fg.py` 画前景松枝草石（只压画面边角，不进活动带）；`paint_fx.py` 画四角压暗 | 同上 |
| `blender/diaojiao/village.py` | 据点坡地村落的 3D 场景：照「坡地村落 Fable 版」设计图建模（三级坡地、茶摊、晒坪蓝靛布、送行亭、廊桥名签、磨刀铺、灯笼铺、守箱老人、寨门、后排鼓楼）；古建构件都转译成村里自己的东西（檐角风铎、起翘檐角、斜格窗、针和线的脊刹、瓦猫、鱼梆、望柱石栏、须弥座、墀头、影壁、送行石幢、出水石嘴、土地龛） | `strips.py village 输出目录` |
| `blender/diaojiao/villagers.py` | 村民低模：一个带姿势的人体 `person()` 加十个角色（茶嫂、过路客、老太太、送行人、孩子、记事先生、磨刀匠、背篓村民、灯笼匠、守箱老人），肤色脸手、浅麻和淡靛蓝衣服、每人一件认得出的东西 | 由 `village.py` 调用 |
| `godot/pixel_lab/` | 第 0 阶段 3D 转像素测试场：几何体小人、60px 高度、黑色活扣引线（挥刀拉紧瞬间闪亮）、雨巷/修锁铺背景 | `tools/art/bin/godot --path tools/art/godot/pixel_lab -- --capture 输出目录`；拼对照图用同目录 `make_sheets.py` |
| `blender/diaojiao/` | 开局寄居巷：吊脚楼模块化构件 `kit.py`、开局雨巷场景 `scene.py`（V 形梯田河谷、喀斯特峰林、针塔）、`pixelize.py`（雾/雨/分色到 640×360）、`export_controls.py`（给 ComfyUI 的底图/深度/线稿） | 需要 `pip install bpy==5.3.1 OpenEXR numpy`；`python scene.py alley out.exr` → `python pixelize.py out.exr 输出目录/` |
| `blender/protagonist/` | 主角「无面送行人」第一版模型 `protagonist_v1.glb`（约 500 面、18 骨、idle/run/swing），`scene.py` 默认把它放进雨巷；可用环境变量 `TAPER_HERO_GLB` 换别的模型 | 生成它的脚本 `protagonist_v1.py` 当时只留在一个临时会话里，没能入库；以后改主角直接在 Blender 里改或重写生成脚本 |
| `concept/tower_silhouettes.py` | 烛塔 8 个剪影方向（用户已选 ⑦ 针塔） | `python3 tools/art/concept/tower_silhouettes.py 输出.png` |

渲染出的图不进仓库，放在项目文件 `art-tools/` 下（`opening-greybox/`、`3d-alley-v1/`、`pixel-lab-phase0/`、`protagonist-v1/`、`tower-design/`）。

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
