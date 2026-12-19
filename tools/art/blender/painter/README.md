# painter：把吊脚楼模型逐笔重画成油画层（不用生图模型）

12-19 试做。把开场村子的现成模型按油画规格（1920×1080、主角 180 像素）渲成带各种通道的分层 EXR，
再由一个“画家”程序一笔一笔重画，出带透明的画层和一张拼好的样张。

```
PY=tools/art/.venv/bin/python        # 需要 bpy numpy pillow scipy numba OpenEXR
# 1. 渲染：keep = 保守版（打光构图不动），stage = 突破版（逆光、湿石板、檐廊框、灯收到五处）
$PY tools/art/blender/painter/render_screen.py <EXR 目录> stage            # 四层约 3 分钟（64 采样）
SCALE=0.5 SAMPLES=24 $PY tools/art/blender/painter/render_screen.py <EXR 目录> stage   # 小样约 20 秒
# 2. 上笔触 + 拼一屏 + 量数（约 30 秒）；--no-paint 只看明暗不上笔触（约 4 秒，调光用）
$PY tools/art/blender/painter/paint_screen.py <EXR 目录> stage <输出目录> --assets <素材目录>
```

素材目录要有：`far_clean.png`（残亭远景板）、`tower.png`（针塔板）、`rain_far.png` `rain_near.png`、
`hero/walk.png` `hero/hero.json`（都在 project-files 的 art-tools/ 下，见 12-19 的交付说明）。

- `render_screen.py`：取景（`X0` 环境变量，默认寨门一屏）、分层、灯光分组（sky / rim / warm）、
  每个构件的随机编号和长轴方向（给画家当“笔往哪走、到哪停”的依据）。突破版的改动都只在这里做，不动构件库。
- `brush.py`：画家内核。大笔铺满、小笔只补“还不够像”的地方；笔顺着构件走，碰到别的构件且颜色差得多才停。
- `paint_screen.py`：两个版本各自怎么定明暗和“哪里值得细画”，拼屏，量明暗分布和主角可读性（08 §7.4 第 2 条）。
