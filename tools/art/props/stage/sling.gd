extends Node3D
## 修栈道的人坐的吊板：一根绳从上头垂下来，到头顶上分成两股，兜着一块坐歪了的板，家伙袋坠在低的那头。人不在，风里慢慢转。
## 原点在绳子咬住的那一点，板子在底下两米多。上头带着咬绳子的铁钉 zc_sling_pin，钉子往后扎进崖里，不跟着动。
## 摆的规矩：挂在断开的那一段栈道外头，身后得是亮雾，别贴着黑崖脸挂；一章只挂一只。
##
## 新工程残石古亭那套房间里：python3 tools/art/props/into_room.py sling --to <仓库>，引擎导入一遍，然后
##   var s: Node3D = Sling.put(kit)
##   s.position = Vector3(14.0, 3.6, -1.2)        # 铁钉在哪儿
##   add_child(s)
## s.push(1.0) = 有人从旁边跑过去，晃大一点，慢慢又静下来。
## 声音接 groaned：每回晃到头绳子吱一声，越晃得大越响（0 到 1）。

signal groaned(loud: float)

const LONG: float = 3.10                       ## 晃一个来回几秒：绳子加板两米四，就是这个数
const REST: float = 0.8                        ## 没人碰的时候风吹着晃几度

var pin: bool = true                           ## 要不要上头那根铁钉；挂在别的东西上就关掉
var _body: Node3D
var _t: float = 0.0
var _more: float = 0.0
var _held: bool = false


func build(scan: Callable) -> void:
	_body = Node3D.new()
	_body.add_child(scan.call("zc_sling_board"))
	add_child(_body)
	if pin:
		add_child(scan.call("zc_sling_pin"))
	_t = randf() * 60.0


func _ready() -> void:
	_pose()


## 推一把：1 = 晃到五六度，也跟着多转一点
func push(k: float = 1.0) -> void:
	_more = minf(_more + 5.0 * k, 8.0)


## 停在第几秒的样子（拍照用），-99 = 照常动
func hold(sec: float) -> void:
	_held = sec > -90.0
	if _held:
		_t = sec
		_pose()


func _process(delta: float) -> void:
	if _held:
		return
	var was: float = sin(TAU * _t / LONG)
	_t += delta
	_more *= exp(-delta / 16.0)
	if was > 0.0 and sin(TAU * _t / LONG) <= 0.0:
		groaned.emit(clampf(_big() / 7.0, 0.0, 1.0))
	_pose()


func _big() -> float:
	return REST * (0.65 + 0.35 * sin(_t * 0.13)) + _more


## 一根绳吊着的东西自己会转：绳子拧上去几圈，又慢慢松回来。最多转到三十来度，再多板子就侧成一条线，认不出是什么
func _pose() -> void:
	var twist: float = 20.0 * sin(TAU * _t / 19.0) + 7.0 * sin(TAU * _t / 8.3 + 1.7) + 6.0
	_body.rotation = Vector3(deg_to_rad(0.6 * _big() * sin(TAU * _t / (LONG * 1.02) + 0.8)), deg_to_rad(twist * (1.0 + 0.05 * _more)), deg_to_rad(_big() * cos(TAU * _t / LONG)))


static func put(kit: Object, wet: float = 0.6, with_pin: bool = true) -> Node3D:
	var s: Node3D = new()
	s.pin = with_pin
	s.name = "修栈道的吊板"
	s.build(func(n: String) -> Node3D: return kit.scan(n, "", wet))
	return s
