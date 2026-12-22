# 主角的动作

骨架和模型在 `../protagonist/v4/`。图烘好以后进 `game/`，这里是做动作和出图的脚本。
摆姿势之前先看 `pose_rules.py` 开头：那是制作人定的硬约束（前倾、拧转、手腕不过额头、刀不竖在身前这些）。

三代做法都在用，新招用第三代。走、跑、停、转身、闪避另有一套（见下面）：

| 做法 | 文件 | 现在用在 |
|---|---|---|
| 关键姿势 + 停帧（侧面平面里摆） | `planar_pose.py`、`moves_hero.py`、`moves_blade.py`、`moves_blade_anim.py` → `bake_hero.py`、`bake_blade.py` | 跳、架刀、受击、开场翻窗，惊鸿等六招 |
| 连续运动（每个 tick 一张，身子一直在动） | `flow.py`、`flow_jjj.py`、`flow_moves.py` → `bake_flow.py`；短片 `flow_clip.py`、`flow_show.py` | 断水、逆鳞、折竹、回风、裂碑 |
| 三维身子（能转身、腾空、脚拧地，两手去够刀） | `body3.py`、`skills3.py`、`skills4.py` → `acts_lib.py` + `bake3.py` | 缠丝、翻鹞、穿针、一闪、飞梭、剪烛、回针 |

## 加一招技能

```bash
bin=../../bin/blender-py                       # 或者任何装了 bpy、numpy、Pillow 的 python
$bin skill_view.py 招名 看.png --r 0,60,2 --check     # 灰模逐格看 + 自检（滑脚、够不着、刀入地、手腕过额头、刀穿身子）
$bin skill_show.py --move 招名 --out 目录 --art <项目文件>/art-tools --foes ../../../../game/oil/art/foes    # 放进残亭出短片
$bin bake3.py --rule 招名                             # 查规矩：刀碰到身上的那一刻就出伤害
$bin bake3.py --out ../../../../game/acts 招名        # 烘成动作包，直接进游戏
$bin bake3.py --out ../../../../game/acts --retune 招名     # 只改伤害、顿帧、推力这些数
```

然后在 `game/acts/技能按键.json` 写一行，跑 `godot --headless --path game -- --skilltest`。
动作包的格式写在 `bake3.py` 开头，登记的写法在 `acts_lib.py` 开头，为什么这样查见 `../../godot/hero_blade_game/acts/README.md`。

第一次用 `body3.py` 会用 bpy 从 `../protagonist/v4/hero_rigged.blend` 导一份骨架缓存到 `~/.cache/`，之后只要 numpy。
这个 `.blend` 不进仓库，没有就先跑一遍 `../protagonist/v4/rig_hero.py`（几秒钟）。

## 图怎么存

| | 存法 | 谁来做 |
|---|---|---|
| 像素房间（60px） | 一张颜色、一张法线、一张遮罩，每帧裁到有东西的地方 | 技能 `bake3.py`、走跑 `bake_loco.py`，烘出来就是；待机和九招 `pack_hero.py` |
| 油画房间（360px） | 分页，每像素两字节：`<名>_<第几页>.png` 存轮廓和离轮廓多远，`<名>_<第几页>_n.png` 一半大小，存法线和“刀、引线、普通” | `oil_pages.py`，上面三个脚本都调它 |

`bake_hero.py`、`bake_blade.py`、`bake_flow.py` 烘出来的是宽格子（每帧一样大，油画那套八字节一像素），**不能直接放进 `game/`**，再过一遍 `pack_hero.py`：

```bash
python pack_hero.py --pixel <烘出来的 hero 目录> --oil <烘出来的 oil_hero 目录> --game ../../../../game
```

这三个脚本要一份宽格子的底图（`--base-pixel`、`--base-hd`）。现在 `game/` 里的是裁过的，底图从提交记录里取：`git archive 86f9da8 game/hero game/oil/art/hero | tar x -C 目录`。
重烘别的招不会动到没烘的：`pack_hero.py` 只收游戏在用的动作（开头的 `LIVE`）。

## 走、跑、停、转身、闪避

| 文件 | 做什么 |
|---|---|
| `loco.py` | 动作本身：步态（胯、上身、胳膊、刀各摆各的，错开时间）、起步、刹停、转身、影穿。用 `body3.py` 的身子和下摆 |
| `loco_lib.py` | 把所有动作摊成一格一格的库，再算“现在这一格，换去做别的接哪一格”；`Player` 就是游戏里那套规则 |
| `loco_check.py` | 自检：滑脚、够不着、脚陷地、刀入地、刀穿身子、哪个关节一跳 |
| `loco_view.py`、`loco_show.py` | 灰模逐格图；新旧上下对比的短片 |
| `bake_loco.py` | 烘成 `game/loco/` 的图和表 |

怎么改、怎么烘、怎么进游戏见 `../../godot/hero_locomotion/README.md`。

## 别的

- `hero_palette.py`：主角的颜色，按 `docs/08`。`hero_lighting.py`：近灯、远灯怎么打光的参考。
- `softraster.py`、`fastraster.c`：把三维面片画成图，不用显卡。
- `pose_sheet_hero.py`、`anim_sheet.py`、`preview_hero.py`、`preview_rig.py`：关键姿势图、逐帧对照图、静态预览。
- `blade_fx.py`：刀光和刀痕的形状。现在游戏里都不画，做法留着。
