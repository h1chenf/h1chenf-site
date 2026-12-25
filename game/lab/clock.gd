extends RefCounted
## 游戏自己的钟（12-24 练功房）。慢放、停住的时候真实时间照走、游戏只走几格，
## 按真实时间算的东西（顿帧、慢镜、松手多久还算跑）得跟着游戏走，都来这里问。
## 练功房没开过的时候，这两个数就是引擎自己的数，一分不差。
## 用的地方写 const Clock = preload("res://lab/clock.gd")，不要写类型（写了引擎会把里面的变量当常数）。

static var skipped: int = 0             # 一共有多少个物理帧游戏没走
static var held: bool = false
static var _ms: float = 0.0             # 停住以后游戏走到几毫秒了
static var _off: int = 0                # 比真实时间慢了多少毫秒


static func ms() -> int:
	return int(_ms) if held else Time.get_ticks_msec() - _off


static func frames() -> int:
	return Engine.get_physics_frames() - skipped


static func hold() -> void:
	if not held:
		_ms = float(ms())
		held = true


static func step() -> void:
	_ms += 1000.0 / 60.0


static func release() -> void:
	if held:
		held = false
		_off = Time.get_ticks_msec() - int(_ms)
