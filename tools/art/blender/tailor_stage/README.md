# 裁缝的戏台

按用户 12-22 发来的概念图（1344×768）在 Blender 里搭的整间戏台，全是真模型，不贴图。单位米，X 向右，Y 往台里，Z 向上，人在 Y=0 这条线上走。

**现在到哪一步：大形。** 房子、幕布、八音盒已经是正式模型；裙子和裁衣台还没做，没头裙子的代码在 `dress.py`，还没跑过。用户 12-22 要求想法先给他看、问过再往下做，所以做细之前先等他点头。

## 文件

| 文件 | 干什么 |
| --- | --- |
| `kit.py` | 车削、扫掠、开洞的板、融蜡、布的模拟、转成 Blender 物体 |
| `cloth.c` | 布的内核（小步长 XPBD），第一次用时自动编译 |
| `sdfkit.py` `sdfkit.c` | 隐式曲面雕刻，和垂蜡檐羽用的是同一份 |
| `arch.py` | 地面、台沿、后厅、大窗、台口柱、两侧的门和灯罩包厢 |
| `curtains.py` | 六幅大幕和四兜楣幕：按裁片挂上去、绑带收紧、自己垂下来 |
| `musicbox.py` | 八音盒、弦轮、吊具、滴蜡 |
| `dress.py` | 没头的裙子：人台、缝线、袖笼、裙片（没跑过） |
| `stage_view.py` | 照概念图反推的镜头、材质、快看渲染 |
| `build.py` | 把各部分拼成一整台，材质的深浅也在这里 |

## 怎么跑

先跑一次 `tools/art/setup.sh` 装好云端的 Blender，再装 `triangle`、`scipy`、`matplotlib`。

```
cd tools/art/blender/tailor_stage
../../.venv/bin/python curtains.py          # 十幅幕，四个一起跑，约一分钟，结果放在 /home/user/work/stage/
```

然后在脚本里 `import build, stage_view`，`stage_view.reset()` 以后用 `build.put(build.arch_parts(), build.mats())` 和 `build.put(build.cloth_parts(), build.mats())` 放进场景，`stage_view.main_cam()` 就是和概念图对齐的镜头。

## 尺寸

镜头在 (0, −16, 1.055) 平视，人走的那条线上每米 72 像素。台口边 Y=−2.34，后墙 Y=13.6，两根台柱之间 14.4 米，大窗高约 10 米。
