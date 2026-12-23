# 花窗大盾白骑士（名字暂定：琉璃花窗盾卫）

照用户那张图，用代码一笔一笔搭出来的模型，直接就是游戏里能跑的面数（12.3 万三角面，165 件），没有高模，没用 Tripo，不花积分。带骨架，布能自己垂。

## 要先有什么

- `bash tools/art/setup.sh`，再往 `tools/art/.venv` 里装：`numba embreex xatlas triangle opencv-python-headless scikit-image fast-simplification mapbox_earcut shapely`
- 参考图放到 `$WK/ref/orig.png`（832×1248，在用户电脑 ComfyUI 的 `output\烛城\boss_gacha_wave4` 里，`wave4_06` 那张）。`WK` 不设就是 `/home/user/work/wk`
- 中间文件都在 `$WK`，丢了照下面重跑

## 重建

```bash
cd tools/art/blender/boss_window; P=../../bin/blender-py; W=/home/user/work/wk
bash run.sh                                      # 描图、展开、上色、出 .blend .glb、自检，约 1 分半
$P rig.py $W/pack                                # 绑骨，出 白骑士_骨架.blend .glb 和 骨架.npz，7 秒
$P check.py $W/pack/白骑士_骨架.glb $W/pack/骨架.npz      # 带骨架的读回来核对
$P paint.py 骑枪 盾框                            # 只重画几件（再跑一次 export.py 和 rig.py）
```

看样子：`look.py` 十几秒一张，不求好看；`shot.py` 用 Cycles 正式出图（同图、转圈、特写、姿势，用法写在文件头上）。

网页上转着看：`$P web.py $W/pack 输出目录 主角.glb` 把模型、五个姿势、缩小的贴图和 `web/index.html` 放到一起，整个目录就是一个网页（点一格玻璃碎一格，能看骨头、能叫主角站旁边）。主角用 `art-tools/protagonist-rig-v1/hero_anim.glb`。

## 坐标

- 建模时 1 单位 = 参考图上 1 像素，点写成 `(x, y, d)`：x y 就是图上的位置，d 是往镜头这边鼓出来多少。`kit.p3()` 换成模型坐标：他的左手在 +X，脸朝 -Y，脚踩 Z=0。
- 导出缩到 4.4 米高（到头盔尖），在 `export.py` 的 `M`，一处改全改。主角 1.75 米。
- 算动作用另一套（和主角、别的 BOSS 一样）：x 朝前、y 朝他左手、z 朝上，米。`骨架.npz` 和 `pose.py` 都是这一套。

## 文件

| 文件 | 管什么 |
|---|---|
| `kit.py` `thorn.py` | 搭面的工具：扫掠、旋转体、曲面、带厚度的片、荆棘 |
| `helm.py` `torso.py` `arms.py` `legs.py` | 头盔、躯干和胯甲、手臂和手、腿脚 |
| `cloth.py` | 披风、前襟、胯布、肩上的褶布、头巾 |
| `shield.py` `lance.py` | 花窗大盾、骑枪 |
| `parts.py` `export.py` | 把所有件收齐；材质、命名、出文件、`部件和关节.json` |
| `front.py` `lines.py` | 正面每个像素是哪一件；从图上描荆棘和裂纹，描不清的地方手画（`TREE`、`HAND`） |
| `skin.py` `glasstex.py` `paint.py` `noise.py` `raster.py` | 展开、玻璃贴图、身上的贴图 |
| `rig.py` `sway.py` `pose.py` | 绑骨、布的模拟、摆姿势 |
| `look.py` `show.py` `view.py` `shot.py` | 预览和出图 |
| `web.py` `web/index.html` | 网页上转着看的那一份 |
| `check.py` | 成品读回来自检 |
| `hall.py` | 场地想法图，只给人看个大概 |

## 盾上的窗

一共 27 格，名字是 `顶 底 中1…中5 左1…左5 右1…右5 边左1…边左5 边右1…边右5`。每格有 `玻璃_格名`（一格里十几到几十片）、`窗芯_格名`（细铅条，跟着玻璃一起碎），有花的格还有 `花心_格名`。粗格子 `花窗格` 和外框 `盾框` 留着。藏掉哪几件，哪几格就空了。`shield.cell_of(x, y)` 说某个位置是哪一格。

`彩窗_光斑.png` 是整扇窗投在地上的那张影子，游戏里直接贴一张会发光的片，不用真算光。

## 骨架

303 根：身子 64 根，布 239 根。甲片一块只跟一根骨头，不会拉扯变形；黑衬和鞋底几根骨头分着带。

- 身子：`root hips spine chest neck head`，左右各有 `shoulder uarm farm hand thigh shin foot toe`，手指 `idx mid rng pky thb` 各三节
- 跟着走的甲（`pose.follow` 按比例算，不用摆）：`cuff`、`elbow`、`knee` 跟下一节一半，`pauld` 跟大臂四成半，`tasset` 跟大腿六成，往后伸不带
- `lance` 挂在右手，`shield` 挂在左手。姿势里写 `free=('shield',)` 就是脱手，自己给位置
- 布是一格一格的：`cape` 9×9，`tabard` 9×3，`skirt_L/R` 7×4，`mantle_L/R` 6×5，`cowl` 3×5。`sway.Cloth` 每帧真算，要僵一点、软一点改 `sway.SPEC`

摆姿势看 `pose.py` 开头的说明和 `poses()` 里的四个例子。枪和盾只说握把在哪、朝哪，手怎么转、杆在拳头里斜多少、胳膊肘往哪摆，`grab()` 会挑手腕最顺的。

几个尺寸：盾高 4.27 米，握把离下尖 2.5 米，所以盾要竖着立，左手得抬到 2.5 米以上；枪长 4.4 米，握把离枪尖 1.9 米，`slide` 让手往枪尾滑。镜头在他右手那一侧，身子转过来三十多度，盾面才对着人，花窗才看得见。

## 坑

- 膝盖、肘上的刺会戳穿披风：模型里披风在胳膊肘后面鼓了两个包，动起来靠 `sway` 里的胶囊挡。布点之间也要取点去挡，不然腿会从两个布点中间漏出来。
- 布碰着腿，只能直直往外顶。以前每碰一下都偏着往前推，前襟就被一下一下搓上去，横在膝盖外头像块板；现在陷得深了才偏着推（`simulate` 里的 `out`）。
- 大盾也会挡布（`sway.SLAB`）：布点从盾边上绕过来的时候记住自己在哪一面，之后就不许穿过去。盾压到身前时，前襟和披风都从盾背后垂。
- 布上不要死画甲片贴着它的黑影，一动就露馅（`paint.py` 里布的遮挡有下限）。
- 盾框、枪头的表面噪声要小，一大就像揉皱的锡纸。
- 手和盾的参考图上手腕本来就是拧着的，靠大护手圈挡住；别的姿势照 `grab()` 挑，手腕弯不超过 50 度。
- 检查碎块时射线要排除自己那一块，不然整块都会误报成“飘着”。
