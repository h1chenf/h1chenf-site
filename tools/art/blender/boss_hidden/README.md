# 隐藏 BOSS：满壳的自己

照用户给的三视图，用代码一块一块搭出来的（没用 Tripo）。身上 49 块壳各是一件单独的模型，壳底下是一具全黑没脸的影子身子和一条旧战裤。另外照三张碎壳单图做了三块飞出去的碎片。

成品在 `/mnt/project-files/art-tools/boss-hidden/`，不进仓库（贴图太大）。还没进游戏。

## 重新出一遍

参考图放在 `/home/user/work/hb/ref/`（`sheet.png` 三视图，`shard_a.png`、`shard_c.png`、`shards.png` 碎壳单图），中间结果都写在 `/home/user/work/hb/`。换地方用环境变量：`HB_REF`、`HB_PARTS`、`HB_TEX`、`HB_AO`、`HB_CACHE`、`HB_PACK`。

```bash
cd tools/art/blender/boss_hidden
./run.sh 输出目录            # 从头跑：整身 .glb 和 .blend，约 5 分钟
./run.sh 输出目录 色         # 壳的形状没动，只重新上色，约 3 分钟
./run.sh 输出目录 图         # 只重新拼贴图、导出
./single.sh 输出目录         # 每块壳单独一个 .glb、单独一套贴图（战裤和底下的黑身子也各一个），再加三块碎壳
../../.venv/bin/python check.py 输出目录      # 读回来查：里外朝反的面、尺寸、贴图、拼回去差多少
../../.venv/bin/python show.py 三面 输出目录   # 出对照图；另有 拆开、总表、碎壳
```

## 文件

| 文件 | 做什么 |
| --- | --- |
| `ref.py` | 三视图的坐标换算；从图上取裂纹和褶子 |
| `form.py`、`grid.py` | 身上各处的大形，数都是在图上打格子量的 |
| `pieces.py`、`lines_coat.py`、`stitch.py` | 每块壳怎么切、哪儿有褶、每一针缝在哪 |
| `shell.py`、`flat.py` | 把一块面摊平、切出形状，给上厚度、断口和里面 |
| `wraps.py` | 缠带：一条条布带一圈圈压着绕 |
| `solid.py`、`blob.py` | 手套、靴子、战裤；壳底下的黑身子是完整的一个人，壳脱光了也能看 |
| `thread.py` | 把每一针做成真的线 |
| `scene.py` | 各个方向看过去谁挡着谁；裂纹离每个点多远 |
| `paint.py`、`noise.py`、`raster.py` | 上色、法线、粗糙、裂纹遮罩 |
| `ao.py`、`atlas.py`、`export.py` | 遮挡、拼贴图、出 .glb 和 .blend |
| `shard.py` | 三块碎壳，瓷面直接取自单图（去掉光影） |
| `shot.py`、`show.py`、`look.py` | 出图看样 |
| `check.py` | 成品自检 |
| `web.py`、`web/index.html` | 网页上转着看、拆开看、一块一块点着看：`python web.py 成品目录 输出目录`，把输出目录整个发出去就行 |

## 约定

- 一个单位就是三视图上的一个像素。X 朝他的左手，脸朝 -Y，脚底是 0。换成米只在 `export.py` 开头的 `M` 一处，现在按全高 1.9 米，没定死。
- 整身里每块壳的原点在自己的重心上，拆下来能直接转。单块的 .glb 放在原点，原来的位置写在 `拼装位置.json`。
- 跨着两块壳的针脚单独成件，叫「缝线_…」。壳飞开的时候把它们藏掉，就是线断了。
- 裂纹里只有干净的炭灰槽，不画火。`裂纹遮罩` 那张图标出了裂纹在哪，要点火时接到自发光上。

## 改的时候要知道

- 改了某块壳的边，挨着它的那几块也要重跑，而且要跑两遍：第二遍才知道邻居的边在哪，对缝才严。`run.sh` 已经这么做了。
- 长衣各片用的是同一套褶子（`pieces.folds`）。单给一片加褶，侧缝就对不上，针脚会掉。
- 裂纹是从图上取的。图上暗的地方（衣服里面、后摆开口）看着像裂纹的其实是阴影，`scene.crackfield` 已经挡掉。
- 边上两个原图就缺了口的地方写在 `scene.TORN`，手描的裂纹写在 `scene.DRAW`。
