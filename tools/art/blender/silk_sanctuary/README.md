# 千线雕像大殿（大形）

黑石大殿里一尊被几百根线牵着的白石雕像，两边是碎布山。照用户 12-23 发的图搭，镜头和图对齐。现在是大形，等他点头再做细。

| 文件 | 管什么 |
| --- | --- |
| `plan.py` | 尺寸、平面、镜头，别的文件都从这里取数 |
| `hall.py` `front.py` | 后殿、拱顶、高窗；前面的大拱、栅门、台面 |
| `figure.py` `statue.py` | 借裁缝的绑骨模型摆成垂手站着；缠布、长裙。脸默认是碎掉的（用户 12-23 选的），`STATUE_FACE=有/无` 换另外两种 |
| `drape.py` | 盖在坡上、淌到地上的布：照布垂着的样子直接捏，一层压一层 |
| `cloths.py` | 吊着的碎布库，按布模拟出来的，摆很多份 |
| `slope.py` | 布山和布台的地形：山脚线、多高、哪根线拎着尖 |
| `heap.py` `litter.py` | 两边的碎布山和脚下布台；线轴、柱子上的布条、柱脚的布、地上的线头 |
| `thread.py` | 牵着雕像的线、墙前垂着的经线 |
| `melt.py` `air.py` `mist.py` | 蜡、光柱、雾片 |
| `bake.py` `tone.py` | 攒网格存盘；算缝里的暗和棱上的亮 |
| `paint.py` `view.py` | 材质、灯、雾；出图 |
| `check.py` | 查挡人、查悬空、量成图的明暗 |

```bash
PY=tools/art/.venv/bin/python; cd tools/art/blender/silk_sanctuary
$PY view.py 正 out.png 1920 1097 16 人=-1.4,0     # 改过的模块会自己重做
$PY check.py
```

- 要用到裁缝的绑骨文件，默认在项目文件夹 `art-tools/boss-tailor/绑骨_第1版/`，换地方用环境变量 `TAILOR_FILES` 指。
- 中间文件存在 `STAGE_WORK`，默认 `/home/user/work/silk`。
- 整间摆出来一千一百多万个面，去掉重复摆的还有五百五十万，差不多全在碎布上。进引擎前要减面，或者先渲成分层的图。
