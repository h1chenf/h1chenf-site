# 量帧小脚本（12-22）

查“走到哪里会顿、打架时一帧花多久”用的。云端没有显卡也能跑，量的是处理器花的时间，一帧超过 16.7 毫秒玩家就会觉得卡。

只放进工程的**拷贝**里用，不要放进 `game/`，也不要装到用户电脑上。

```bash
mkdir 量 && git -C <仓库> archive HEAD game | tar x -C 量
cp route.gd fight.gd 量/game/

# 走一遍：开场 → 崖脚 → 残亭右头 → 原路走回来，不到半分钟
printf '[autoload]\nProbe="*res://route.gd"\n' > 量/game/override.cfg
Godot --headless --fixed-fps 60 --path 量/game -- --route 结果.csv
python3 route.py 结果.csv

# 打一遍：残亭里和鹤、六只洇影全打一遍，普攻、九个技能、闪、架、跳都乱按，不到半分钟
printf '[autoload]\nProbe="*res://fight.gd"\n' > 量/game/override.cfg
Godot --headless --fixed-fps 60 --path 量/game -- --fight canting
```

`--fight luobiying` 是和落壁影打。加了新技能，把名字补进 `fight.gd` 的 `ids`；加了新房间，改 `route.gd` 里掉头和结束的位置。

## 12-22 10:46Z 的数（PR #16 那版，拿来对比）

| | 中位 | 最长 |
|---|---|---|
| 走在落壁影那一屏 | 1.3 到 1.6 毫秒 | 不到 5 毫秒 |
| 残亭里全打一遍 | 1.9 毫秒 | 8 毫秒 |

换房间时全雾、全黑里会有一两帧一百多毫秒（送图进显卡、建房间），画面是一片雾，看不出来，不用管。

这样跑比真玩快十来倍，后台来不及解图，所以崖脚走进残亭那团雾（luobiying exit）会显得有一千多帧，这是量法造成的。按正常速度走只有 0.46 秒。
