extends Camera3D
## 跟着人的镜头。长焦、正侧面，换“人在屏幕上多大”只推拉它，人和房间的尺寸不变。

## 三档：一屏竖着装下多少米。人高 1.75 米，所以 10.5 就是人占屏幕高的六分之一。
const SIZES: Array[Dictionary] = [
	{"name": "小", "view": 14.0, "say": "人高占屏幕八分之一"},
	{"name": "中", "view": 10.5, "say": "人高占屏幕六分之一，旧版就是这么大"},
	{"name": "大", "view": 7.875, "say": "人高占屏幕四分半之一"},
]
const FOV: float = 20.0
const FOOT_AT: float = 0.30          ## 脚站在屏幕从下往上三成的地方
const TILT: float = 0.055            ## 镜头比画面中心高一点往下看，看得见一窄条地面
const FOLLOW: float = 6.0
const LEAD: float = 0.55             ## 往脸朝的那边多看多少米

var target: Node3D
var room: Node3D
var size_index: int = 1
var view: float = SIZES[1].view      ## 眼下一屏装下多少米，换档时慢慢过去
var kick: Vector2 = Vector2.ZERO     ## 砍中时镜头顶一下，自己弹回来（米）
var _kick_a: Vector2 = Vector2.ZERO
var _kick_t: float = 9.0
var _at: Vector2
var _lead: float = 0.0
var _floor_y: float = 0.0


func _init() -> void:
	fov = FOV
	keep_aspect = Camera3D.KEEP_HEIGHT
	near = 1.0
	far = 400.0


func pick_size(i: int, now: bool = false) -> void:
	size_index = posmod(i, SIZES.size())
	if now:
		view = SIZES[size_index].view
		snap()


func snap() -> void:
	_lead = 0.0
	_floor_y = target.position.y
	_at = _goal()
	_place()


## 顺着刀顶一下再弹回来，不是乱抖。amount 是旧版的像素数（一屏高 360），按现在一屏多高折成米。
func push(dir: Vector2, amount: float) -> void:
	var m: float = amount / 360.0 * view
	if m > kick.length():
		_kick_a = dir.normalized() * m
		_kick_t = 0.0


## 每一格走一下。由 main 按顺序叫，这样练功房停住时镜头也停。
func step(delta: float) -> void:
	view = lerpf(view, SIZES[size_index].view, 1.0 - exp(-7.0 * delta))
	_lead = lerpf(_lead, float(target.facing) * LEAD, 1.0 - exp(-3.0 * delta))
	if target.is_on_floor():
		_floor_y = target.position.y
	else:
		# 跳起来镜头先不动，跳得太高或者掉下去了才跟
		_floor_y = clampf(_floor_y, target.position.y - view * 0.32, maxf(target.position.y, room.floor_min))
	_at = _at.lerp(_goal(), 1.0 - exp(-FOLLOW * delta))
	_kick_t += delta
	kick = _kick_a * exp(-_kick_t * 13.0) * cos(_kick_t * 41.0) if _kick_t < 0.35 else Vector2.ZERO
	_place()


func _goal() -> Vector2:
	var half: float = view * 0.5 * _aspect()
	var x: float = target.position.x + _lead
	var lo: float = room.left + half
	var hi: float = room.right - half
	x = clampf(x, lo, hi) if lo < hi else (room.left + room.right) * 0.5
	return Vector2(x, _floor_y + view * (0.5 - FOOT_AT))


func _aspect() -> float:
	var s: Vector2 = get_viewport().get_visible_rect().size if is_inside_tree() else Vector2(1920, 1080)
	return s.x / s.y


func _place() -> void:
	var dist: float = view * 0.5 / tan(deg_to_rad(FOV) * 0.5)
	var c: Vector3 = Vector3(_at.x + kick.x, _at.y + kick.y, 0.0)
	position = c + Vector3(0.0, sin(TILT), cos(TILT)) * dist
	rotation = Vector3(-TILT, 0.0, 0.0)
