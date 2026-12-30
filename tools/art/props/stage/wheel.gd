extends Node3D
## 磨针的石轮：石头架子上一只大石轮，脚踩踏板带着转；后头插一根直树杈，吊着一只短胖的小罐，罐底锥了眼，一滴一滴往轮沿上滴水。原点在轮轴正底下的地上，占地 1.9 米宽。
## 轮子磕掉过一角，两边不一样重：踹一脚转起来，越转越慢，末了晃两下，重的那边停到底下。踏板、连杆都跟着走，尺寸照 wheel_grind.hpp，一处一个数。
##
## 新工程残石古亭那套房间里：python3 tools/art/props/into_room.py wheel --to <仓库>，引擎导入一遍，然后
##   var w: Node3D = Wheel.put(kit)
##   w.position = Vector3(9.0, 0.0, -1.2)
##   add_child(w)
## 平时停着，只有小罐在滴，风里轻轻晃。w.kick(0.8) = 踹一脚，一秒转 0.8 圈，转十来秒，末了来回晃几下，半分钟停死。想让人觉得“刚走”，进屋那一刻踹一下。
## 声音接：dripped（水滴在石头上）、creaked（踏板到顶、到底那两下）；speed 是现在一秒转几圈，磨石头的声音照着它变高变低。

signal dripped(at: Vector3)
signal creaked(down: bool)

const Drop: GDScript = preload("drop.gd")
const AX: Vector3 = Vector3(0.0, 0.770, 0.0)
const CRANK: float = 0.105
const PINZ: float = 0.585
const TURN: float = 0.90                       ## 停着的时候曲柄转到哪儿（弧度）
const HINGE: Vector3 = Vector3(-0.640, 0.085, 0.585)
const HOOK: float = 0.660
const ROD: float = 0.640
const HANG: Vector3 = Vector3(-0.066, 1.640, -0.052)      ## 小罐的绳子搭在树杈的哪儿
const SPOUT: Vector3 = Vector3(-0.088, 1.292, -0.040)     ## 水从哪儿滴下来
const HEAVY: float = 1.15                      ## 偏心那一角有多大劲往底下坠
const DRAG: float = 0.12                      ## 轴里的涩，和越快越大的那一点
const DRAG_FAST: float = 0.06

var speed: float = 0.0:                        ## 一秒几圈
	get:
		return _spin / TAU
var _angle: float = TURN
var _spin: float = 0.0
var _up: bool = false
var _stone: Node3D
var _rod: Node3D
var _tread: Node3D
var _pot: Node3D
var _wind: float = 0.0
var _held: bool = false


func build(scan: Callable) -> void:
	add_child(scan.call("zc_wheel_grind"))
	_stone = scan.call("zc_wheel_grind_stone")
	_stone.position = AX
	_rod = scan.call("zc_wheel_grind_rod")
	_tread = scan.call("zc_wheel_grind_tread")
	_tread.position = HINGE
	_pot = scan.call("zc_wheel_grind_pot")
	_pot.position = HANG
	for n: Node3D in [_stone, _rod, _tread, _pot]:
		add_child(n)
	_pose()


func _ready() -> void:
	var d: MeshInstance3D = Drop.new()
	d.down = SPOUT.y - 0.004 - AX.y - sqrt(0.390 * 0.390 - SPOUT.x * SPOUT.x)      # 落到轮沿上
	d.every = 3.1
	d.splash = 0.45
	d.fat = 0.0036
	d.position = SPOUT
	d.hit.connect(func(at: Vector3) -> void: dripped.emit(at))
	add_child(d)


## 踹一脚：一秒加上几圈，负的往回转
func kick(turns: float = 0.8) -> void:
	_spin += turns * TAU


## 停在曲柄转到哪儿（弧度，拍照用），-99 = 照常转
func hold(angle: float) -> void:
	_held = angle > -90.0
	if _held:
		_angle = angle
		_pose()


func _process(delta: float) -> void:
	if not _held:                                # 小罐在风里晃：偏不到一度，水还是落在轮沿上
		_wind += delta
		_pot.rotation = Vector3(0.009 * sin(_wind * 1.31), 0.05 * sin(_wind * 0.47), 0.013 * sin(_wind * 1.83) + 0.006 * sin(_wind * 0.71))
	if _held or (_spin == 0.0 and absf(sin(_angle - TURN)) * HEAVY <= DRAG):
		return
	_spin -= HEAVY * sin(_angle - TURN) * delta
	_spin -= signf(_spin) * minf(absf(_spin), (DRAG + DRAG_FAST * absf(_spin)) * delta)
	_angle = fposmod(_angle + _spin * delta, TAU)
	_pose()


func _pose() -> void:                            # 曲柄转到这儿，连杆长短不变，踏板抬多高是两个圆的交点
	var now: Vector2 = _solve(_angle)
	var was: Vector2 = _solve(TURN)
	_stone.rotation.z = _angle - TURN
	_rod.position = AX + Vector3(cos(_angle) * CRANK, sin(_angle) * CRANK, PINZ)
	_rod.rotation.z = now.y - was.y
	_tread.rotation.z = now.x - was.x
	var up: bool = cos(_angle) > 0.0
	if up != _up:
		_up = up
		if is_inside_tree() and absf(_spin) > 0.4:
			creaked.emit(up == (_spin < 0.0))


func _solve(a: float) -> Vector2:                # 踏板抬到几度、连杆朝哪儿
	var p: Vector2 = Vector2(AX.x + CRANK * cos(a), AX.y + CRANK * sin(a))
	var h: Vector2 = Vector2(HINGE.x, HINGE.y)
	var d: float = p.distance_to(h)
	var t: float = (p - h).angle() - acos(clampf((HOOK * HOOK + d * d - ROD * ROD) / (2.0 * HOOK * d), -1.0, 1.0))
	return Vector2(t, (h + Vector2(cos(t), sin(t)) * HOOK - p).angle())


static func put(kit: Object, wet: float = 0.5) -> Node3D:
	var w: Node3D = new()
	w.name = "石轮"
	w.build(func(n: String) -> Node3D: return kit.scan(n, "", wet))
	return w
