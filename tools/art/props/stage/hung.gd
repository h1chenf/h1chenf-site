extends Node3D
## 挂在崖外的箱子：从路边滑出去，绳子卡住了，没人下去捞。原点在绳子卡住的那一点，箱子在底下两米多，慢慢转、慢慢晃，垂下来的湿袖子尖上滴水，往深处掉。
## 绳子上头带着它卡住的那一截 zc_trunk_snag：拉绳的横棍别在两块石头后头，把绳子拽住了。右边是崖的就这么摆，左边是崖的整个 scale.x = -1。
## 摆的规矩（主美 12-30 定的）：身后得是亮雾，别挂在黑崖脸前头；一章只挂一只。
##
## 新工程残石古亭那套房间里：python3 tools/art/props/into_room.py hung --to <仓库>，引擎导入一遍，然后
##   var h: Node3D = Hung.put(kit)
##   h.position = Vector3(14.0, 0.4, -1.4)        # 绳子卡在哪儿
##   add_child(h)
## h.push(1.0) = 人从上头跑过去、石头掉下去，晃大一点，慢慢又静下来。
## 声音接 groaned：每回晃到头绳子吱一声，越晃得大越响（0 到 1）。

signal groaned(loud: float)

const Drop: GDScript = preload("drop.gd")
const CUFF: Vector3 = Vector3(0.370, -2.858, 0.250)
const LONG: float = 2.92                       ## 晃一个来回几秒：绳子两米多长就是这个数
const REST: float = 1.1                        ## 没人碰的时候风吹着晃几度

var snag: bool = true                          ## 要不要绳头卡住的那一截（石头在左、右边是空的）；挂在别的东西上就关掉
var _body: Node3D
var _drop: MeshInstance3D
var _t: float = 0.0
var _more: float = 0.0
var _held: bool = false


func build(scan: Callable) -> void:
	_body = Node3D.new()
	_body.add_child(scan.call("zc_trunk_hung"))
	add_child(_body)
	if snag:                                     # 绳子上头卡住的那一截：横棍别在两块石头后头，不跟着晃
		add_child(scan.call("zc_trunk_snag"))
	_t = randf() * 60.0


func _ready() -> void:
	_drop = Drop.new()
	_drop.down = 9.0
	_drop.every = 3.7
	_drop.splash = 0.0
	_drop.pull = Vector3(-0.9, -9.8, 0.0)
	add_child(_drop)
	_pose()


## 推一把：1 = 晃到七八度
func push(k: float = 1.0) -> void:
	_more = minf(_more + 7.0 * k, 9.0)


## 停在第几秒的样子（拍照用），-99 = 照常动
func hold(sec: float) -> void:
	_held = sec > -90.0
	if _held:
		_t = sec
		_pose()
		_drop.hold(fposmod(sec, 1.3) - 0.2)


func _process(delta: float) -> void:
	if _held:
		return
	var was: float = sin(TAU * _t / LONG)
	_t += delta
	_more *= exp(-delta / 14.0)
	if was > 0.0 and sin(TAU * _t / LONG) <= 0.0:
		groaned.emit(clampf(_big() / 8.0, 0.0, 1.0))
	_pose()


func _big() -> float:
	return REST * (0.65 + 0.35 * sin(_t * 0.11)) + _more


func _pose() -> void:
	_body.rotation = Vector3(deg_to_rad(0.45 * _big() * sin(TAU * _t / (LONG * 1.03) + 0.9)), deg_to_rad(13.0 * sin(TAU * _t / 23.0) + 4.0 * sin(TAU * _t / 9.7 + 1.0) - 4.0), deg_to_rad(_big() * cos(TAU * _t / LONG) + 0.5))
	if _drop != null and not _drop.falling():
		_drop.position = _body.basis * CUFF


static func put(kit: Object, wet: float = 0.6, with_snag: bool = true) -> Node3D:
	var h: Node3D = new()
	h.snag = with_snag
	h.name = "挂在崖外的箱子"
	h.build(func(n: String) -> Node3D: return kit.scan(n, "", wet))
	return h
