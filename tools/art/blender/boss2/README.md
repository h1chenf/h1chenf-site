# 垂蜡檐羽（BOSS 2）手工模型

不用雕刻软件，全部用代码雕：自己写的隐式曲面（`sdfkit.py`，C 内核）堆出底形，再把三张造型图里的筋纹“梳”出来压到表面上，底色也照图上那一处的明暗调。

坐标：1 单位 = 参考图 1 像素，正面朝 -Y，角色的左手在 +X；导出时统一缩到 3.5 米高（含冠）。

## 要先有什么

- `bash tools/art/setup.sh`（bpy、numpy、scipy、scikit-image、fast-simplification、xatlas）
- 参考图放在 `/home/user/work/b2/ref/`：`front side back lance wing trap hook`.png（1024×1024，用户给的造型图裁出来的）
- 中间文件都在 `/home/user/work/b2/`，丢了照下面重建

## 重建

```bash
cd tools/art/blender/boss2; PY=../../.venv/bin/python
$PY build.py .55 body & $PY build.py .55 arms veil & $PY build.py .55 wings & $PY build.py .55 crown cape & wait   # 约 1 分钟，约 700 万点
$PY props.py lance wing hook trap                 # 道具，约 1.5 分钟
for g in 身体 骨 蜡布 长枪 飞羽 檐钩 蜡刺; do $PY pack.py 烘 $g; done      # 减面、展 UV、烘贴图；可以两三个同时跑
$PY pack.py 装 输出目录                            # 出 .blend 和两个 .glb
$PY view_glb.py 输出目录/垂蜡檐羽_手工版.glb 前缀 f=0,0,1.75,250,820,960     # 重新读进来渲一张，和参考图同比例
```

只改颜色（`paint.py`）时用 `pack.py 色 组名`，不用重新减面。

## 文件

| 文件 | 管什么 |
|---|---|
| `sdfkit.py` | 曲面堆叠、出网格、遮挡、软光栅 |
| `body.py` `legs.py` `hips.py` `back.py` `armor.py` | 躯干、腿靴、胯、背 |
| `gaunt.py` `hands.py` | 小臂甲、手和腕口（每根手指是单独一串，关节点在 `FJ`，绑骨直接用） |
| `crown.py` `veil.py` `wings.py` `cape.py` | 骨冠、蜡面纱、肩甲骨翼、披风和飘带 |
| `shards.py` `strands.py` `ridge.py` `trace.py` | 骨片、描线、脊线这些小工具；`strands.REG` 是各部位在三张图上的范围 |
| `comb.py` `relief.py` | 把图上的筋纹梳清楚，变成高度压到表面 |
| `chisel.py` | 从图上的明暗找脊线，做成“平面 + 硬棱”（骨冠、肩甲用），代替一堆圆鼓包 |
| `paint.py` `look.py` `render.py` `clay.py` | 上色、预览 |
| `props.py` | 长枪、飞羽、檐钩、地上的蜡刺 |
| `pack.py` `view_glb.py` | 出成品、读回来检查 |
| `rig.py` | 绑骨：拼成一具能动的身子，存 `rig.npz`（约 15 秒，先跑过三组人身的烘） |
| `anim/engine.py` `cloth.py` `taper_math.py` | 动作引擎：写关键帧，脚钉地、手抓枪、挂绳、披风面纱自己算 |
| `anim/moves.py` `moves2.py` | 招式「人和枪各挂一头」，一招一个函数：前一个是一阶段，后一个是二阶段、出场、碎翼、落败 |
| `anim/view.py` | 把某一格画出来（灰底快看） |
| `anim/ink.py` | 平涂画法：大块黑、大块骨白、几道亮边，给人看姿势用，临时的 |
| `anim/rows.py` | 姿势图要画哪些格：哪招第几 tick、主角站哪、飞羽和蜡刺摆哪、写什么字 |
| `anim/sheet.py` | 照 `rows.py` 把格摆进场地，跟主角同一个比例，拼成页。`sheet.py 格 坠枪砸台` 画格（约 20 秒一招，可以开三个一起跑），`sheet.py 页 二阶段` 拼页 |

## 学到的

- 减面要按“一块块连着的壳”分开减，用 Blender 的 Decimate；fast_simplification 会把长薄的骨刃整片压没。
- 暗处的明暗差取对数前要加一个底（42），不然噪点会放大成满身皱纹。
- 三张造型图彼此对不齐（侧视的肩高 19 像素，背视的手低 10 像素），取样前要按部位各自配准。
- 骨头发软是因为用圆棍堆：大块的肩甲要先手工描出主筋，筋之间拉平面，再压细纹；胸、背、胯的筋用 `legs.crisp()` 做成立起来的硬棱，两头加宽接到骨节上，不能收成尖。
- 立着的筋从图上取色会取到暗处发棕，亮度要托底（≥.50）；甲面的起伏压到 .16 以下，不然像流动的金属。
- 枪和骨头是白的，背景的雾也浅，眯眼看枪会整根糊掉：背景浅处要压到明度 5 到 6，黑的主角和白的枪才都跳得出来。做场地时也照这个来。
- 摆姿势先看下盘：几招都是弓步就等于一招。现在是跪、悬空、后倒、贴地铲、坐后腿、盖步，各不一样。吊着时两条腿一曲一直；往后拽时前腿要蹬直，不然像坐着。
- 每招的最后一格要能当下一招的第一格：砸完插着枪跪住 → 从跪着被绳子拽起来；抡完枪扬在头侧 → 一提膝就是砸。
- 停住不动的格，披风要塌下来：`m.limp = lambda t: …` 把硬度调低，不然它一直平伸在背后。
- 两样东西要在台子中间交叉时，别画正撞上的那一格（枪会像扎进自己身上），画合拢之前和错开之后。
- 飞羽很薄，贴着绳子摆会被绳子盖掉：往镜头这边挪 8 厘米，羽面正对镜头。
- 画风还没定，材质只分骨、蜡、铁、黑甲、布五种；进游戏怎么画另说。
