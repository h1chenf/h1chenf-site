extends Node
## 踢下来的梯子。kit.whole("zc_ladder_drop") 拿出来就带着它，叫 drop。平时收着；把绳踢脱的那一格叫一声 kick()，它自己掉下去，脚砸到下头的路上 landed 响一声（出声、溅水、镜头颤一下都接它）。
## 照吊桥和栈道那条串的 tools/art/props/sway/ladder_drop.gd，算法没改。怎么掉是算好的一格一格，跟模型一起由 take.py 拿来。
## 四块照名字认：_a 桩和橛子不动，_b 梯子，_c 绷直的绳跟着梯子走，_d 松了的绳落地才现出来。
## 掉的时候碰撞别跟着动：没掉不能爬，landed 以后才开能爬的那条线。存过档、以前踢下来过的，叫 settle() 直接摆成放下的样子，不演也不响。

signal landed

var _at: Array[Transform3D] = []                       # 一格一格：挪到哪、转成什么样，绕这一套的原点
var _hit: int = 0                                      # 第几格脚砸到路上
var _now: int = -1                                     # 走到第几格，-1 = 还收着
var _part: Dictionary[String, Node3D] = {}
var _home: Dictionary[String, Transform3D] = {}


## how 就是那份 json：hit 第几格落地，at 一格一格挪多少，turn 一格一格转多少
func _init(how: Dictionary) -> void:
	_hit = int(how["hit"])
	for i: int in how["at"].size():
		var p: Array = how["at"][i]
		var q: Array = how["turn"][i]
		_at.append(Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3]).normalized()), Vector3(p[0], p[1], p[2])))


func _ready() -> void:
	for n: Node in get_parent().find_children("*", "MeshInstance3D", true, false):
		var k: String = str(n.name).right(1)
		_part[k] = n as Node3D
		_home[k] = (n as Node3D).transform
	_show(0)
	set_physics_process(false)


func kick() -> void:
	if _now < 0:
		_now = 0
		set_physics_process(true)


func settle() -> void:
	_now = _at.size() - 1
	_show(_now)
	set_physics_process(false)


## 脚着地了没有，能不能爬。
func is_down() -> bool:
	return _now >= _hit


func _physics_process(_d: float) -> void:
	_now += 1
	_show(_now)
	if _now == _hit:
		landed.emit()
	if _now >= _at.size() - 1:
		set_physics_process(false)


func _show(i: int) -> void:
	for k: String in ["b", "c"]:
		_part[k].transform = _at[i] * _home[k]
	_part["c"].visible = i < _hit
	_part["d"].visible = i >= _hit
