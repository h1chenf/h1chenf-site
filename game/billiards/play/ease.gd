extends RefCounted
## 画质。显卡跟不上就自己一档一档往下降，只降不升，免得来回跳。玩家自己挑过一档就不再自动。

## 抗锯齿、画面缩到几倍再放大、叫什么、参考线要画粗几倍（画面缩小了，细线会断）
const LEVELS: Array = [[Viewport.MSAA_4X, 1.0, "高", 1.0], [Viewport.MSAA_2X, 0.85, "中", 1.2], [Viewport.MSAA_2X, 0.7, "低", 1.6], [Viewport.MSAA_2X, 0.5, "最低", 2.3]]
const SLOW: float = 48.0                       # 每秒少于这么多帧就算跟不上
const LOOK: float = 1.5                        # 看这么久再下结论（秒）
const SETTLE: float = 1.0                      # 刚打开、刚换档那一会儿不算

var level: int = 0
var auto: bool = true
var _wait: float = SETTLE
var _t: float = 0.0
var _n: int = 0


## 每帧喂一次这一帧用了多久。该换档就回 true
func feed(delta: float) -> bool:
	if not auto or level >= LEVELS.size() - 1 or delta > 0.25:       # 特别长的一帧是拖窗口、切出去，不算
		return false
	if _wait > 0.0:
		_wait -= delta
		return false
	_t += delta
	_n += 1
	if _t < LOOK:
		return false
	var slow: bool = _n / _t < SLOW
	_t = 0.0
	_n = 0
	if slow:
		level += 1
		_wait = SETTLE
	return slow


func pick(to: int) -> void:
	auto = false
	level = clampi(to, 0, LEVELS.size() - 1)


func put_on(w: Window) -> void:
	w.msaa_3d = LEVELS[level][0]
	w.scaling_3d_scale = LEVELS[level][1]


func name() -> String:
	return LEVELS[level][2]


func line() -> float:
	return LEVELS[level][3]
