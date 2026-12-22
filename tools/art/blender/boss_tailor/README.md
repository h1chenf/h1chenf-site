# 裁缝（BOSS 3，银发版）：模型、骨架、招式、关键姿势图

> 动手前先按仓库根目录 `CLAUDE.md` 读 `docs/08-美术统一感规范.md`。招式名字、节奏、二阶段的路数都是工作稿，用户点头前不算定案，也不装进游戏。

用户定过的（12-22）：银发版，用 Tripo 建过一次，够用；身高是主角的 1.5 倍（2.62 米，含高跟），不加大；**没有任何台词**；普攻打不飞、打不断她；不许“一刀过去停住摆姿势，然后才出伤害”。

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
$PYTHON preview.py sanbu t=0,24,40,80,120 cols=5
# 重出给用户看的姿势图
./render_sheet.sh "sanbu huaxian" "0"
```

## 文件

- `taper_math.py`：向量、旋转、时间线 `Curve`、落脚 `Feet`、刀转的斜面 `plane/wheel`。从主角的 `body3.py` 抄来的公共部分。
- `engine.py`：动作引擎。一招 = 一个 `Move`，`m.key(tick, ...)` 写姿势，`build()` 出每 tick 全身，`check()` 自检。
- `cloth.py`：裙摆（左右两片各 8×5 个布点）、前襟、长发，每 tick 真算，会自己飘，不穿腿。
- `moves_phase1.py`：圆舞三步、踩线滑斩、飞刃回线、合剪、邀舞、转离、背刺、挑空。
- `moves_phase2.py`：剪尽（转阶段）、圆舞合剪、纺锤突刺、弹粉线三裁、坠裁，还有被架开、瘫、踩线滑行、落败。
- `key_sheet.py` `export_godot.py` `godot_sheet/`：姿势图排版，Godot 无头渲染人和剪刃。

## 坑

- Tripo 的贴图坐标是按面角存的，不是按点；V 从下往上，进 Godot 要翻。
- 模型右手、左手都多长了一截第六指，`s3` 里压掉了。
- 合剪时铆钉放太高会挡脸，放太远两只手够不着指环。
- 刃停着不动时要让刃面朝镜头（`edgeR/edgeL=90`），不然侧面只剩一条线。
- 脸在侧视图里只看得见头发，所以 `LOOK3` 让她的脸往镜头这边让 26 度。
- 前襟窄，布料里限制了它往两边最多甩多少（`lat`），不然会翻到大腿外侧。
