extends Node3D
## 修栈道的人坐的吊板：一根绳从上头垂下来，到头顶上分成两股，兜着一块坐歪了的板，家伙袋坠在低的那头。人不在，风里慢慢转。
## 原点在头顶那个绳头上，板子在底下两米四。绳子有两种接法：
##   up = 0：绳子就咬在原点那根铁钉上（zc_bosun_pin），钉子往后扎进崖里，后头得有石头
##   up = 4、8、12…：绳子一直往上，从画面顶上垂下来，看不见挂在哪儿；多接几截 zc_bosun_rope，四米一截，要接到出画为止
## 摆的规矩：挂在断开的那一段栈道外头，身后得是亮雾，别贴着黑崖脸挂；一章只挂一只。
##
## 新工程残石古亭那套房间里：python3 tools/art/props/into_room.py bosun --to <仓库>，引擎导入一遍，然后
##   var s: Node3D = Bosun.put(kit, 0.6, 4.0)
##   s.position = Vector3(14.0, 3.4, 0.6)         # 头顶那个绳头在哪儿，板子就在它底下两米四
##   add_child(s)
## s.push(1.0) = 有人从旁边跑过去，晃大一点，慢慢又静下来。
## 声音接 groaned：每回晃到头绳子吱一声，越晃得大越响（0 到 1）。

signal groaned(loud: float)

const REST: float = 0.8                        ## 没人碰的时候风吹着晃几度
const DULL: Dictionary = {"key_gain": 0.22, "sheen": 0.25}          ## 板子和家伙袋接几成逆光、反几成天光

var up: float = 0.0                            ## 原点往上还有几米绳
var long: float = 3.1                          ## 晃一个来回几秒，绳子越长越慢，build 里算
var _body: Node3D
var _t: float = 0.0
var _more: float = 0.0
var _held: bool = false


func build(scan: Callable) -> void:
	_body = Node3D.new()
	var board: Node3D = scan.call("zc_bosun_board")
	board.position.y -= up
	_body.add_child(board)
	var y: float = 0.0
	while y < up - 0.01:
		var line: Node3D = scan.call("zc_bosun_rope")
		line.position.y += y - up
		_body.add_child(line)
		y += 4.0
	_body.position.y = up
	add_child(_body)
	if up <= 0.0:
		add_child(scan.call("zc_bosun_pin"))
	long = TAU * sqrt((2.4 + up) / 9.8)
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
	var was: float = sin(TAU * _t / long)
	_t += delta
	_more *= exp(-delta / 16.0)
	if was > 0.0 and sin(TAU * _t / long) <= 0.0:
		groaned.emit(clampf((REST + _more) / 7.0, 0.0, 1.0))
	_pose()


func _big() -> float:
	return (REST * (0.65 + 0.35 * sin(_t * 0.13)) + _more) * 2.4 / (2.4 + up)          # 绳子长，板子还是晃那么远，歪的度数就小


## 一根绳吊着的东西自己会转：绳子拧上去几圈，又慢慢松回来。最多转到三十来度，再多板子就侧成一条线，认不出是什么
func _pose() -> void:
	var twist: float = 20.0 * sin(TAU * _t / 19.0) + 7.0 * sin(TAU * _t / 8.3 + 1.7) + 6.0
	_body.rotation = Vector3(deg_to_rad(0.6 * _big() * sin(TAU * _t / (long * 1.02) + 0.8)), deg_to_rad(twist * (1.0 + 0.05 * _more)), deg_to_rad(_big() * cos(TAU * _t / long)))


static func put(kit: Object, wet: float = 0.6, more_rope: float = 0.0) -> Node3D:
	var s: Node3D = new()
	s.up = more_rope
	s.name = "修栈道的吊板"
	# 板面朝人歪下来，淋湿了正好把身后的天光照进镜头里，板子会跟天一样亮、看着像没了：它自己少接一点光
	s.build(func(n: String) -> Node3D: return kit.scan(n, "", wet, DULL if n == "zc_bosun_board" else {}))
	return s
