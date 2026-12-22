# 六只洇影

残亭往右两屏的四只杂兵和两只精英。每只怪一个脚本，建模、绑骨、动作、烘帧都在里面。

| 脚本 | 名字 | 类型 | 血 |
| --- | --- | --- | --- |
| `fushuan.py` | 伏闩 | 杂兵，贴地伏击 | 4 |
| `fulong.py` | 负笼 | 杂兵，正面砍只算一半 | 7 |
| `xuanwei.py` | 悬帷 | 杂兵，浮在空中 | 3 |
| `jiansan.py` | 缄伞 | 杂兵，远程 | 4 |
| `qingdan.py` | 倾担 | 精英，两头换秤 | 26 |
| `zhidu.py` | 滞渡 | 精英，钉桩，砍断缆绳会瘫 | 22（木桩 3） |

`foekit.py` 是共用的工具（网格、骨架、关键帧、弹簧随动、烘帧），`pack_foe.py` 打图集。

## 重新出图

在这个目录里跑：

```bash
SAMPLES=12 ../../bin/blender-py fushuan.py 帧目录
../../.venv/bin/python pack_foe.py 帧目录 ../../../../game/oil/art/foes/fushuan fushuan
```

## 加一只新的

1. 照 `fushuan.py` 写一个脚本，烘帧、打图集，放进 `game/oil/art/foes/<名字>/`。
2. 在 `game/oil/foes/` 写它的行为脚本，底子是 `foe.gd`。
3. 在 `game/oil/foes/roster.gd` 里写它站在哪、走多近醒。
4. 跑自检，每只怪都会被打一遍。

血量、伤害、出手框都是设计稿的提议值，还没定。
