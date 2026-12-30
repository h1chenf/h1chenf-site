class_name LadderDrop
extends Node
## 踢下来的梯子：zc_ladder_drop 那一套，挂在它底下就行。平时收着；把绳踢脱的那一格叫一声 kick()，它自己掉下去，脚砸到下头的路上 landed 响一声（出声、溅水、镜头颤一下都接它）。
## 四块照名字认：_a 桩和橛子不动，_b 梯子，_c 绷直的绳跟着梯子走，_d 松了的绳落地才现出来。怎么掉是算好的一格一格，在 frames 那份 json 里（清单/ 夹子）。
## 掉的时候碰撞别跟着动：没掉不能爬，landed 以后才开那条能爬的线。存过档、以前踢下来过的，叫 settle() 直接摆成放下的样子。

signal landed

@export_file("*.json") var frames: String

var _at: Array[Transform3D] = []
var _hit: int = 0
var _now: int = -1                                     # 走到第几格，-1 = 还收着
var _part: Dictionary[String, Node3D] = {}
var _home: Dictionary[String, Transform3D] = {}


func _ready() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(frames))
	_hit = int(d["hit"])
	for i: int in d["at"].size():
		var p: Array = d["at"][i]
		var q: Array = d["turn"][i]
		_at.append(Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3])), Vector3(p[0], p[1], p[2])))
	for n: Node in get_parent().find_children("*", "MeshInstance3D", true, false):
		var k: String = String(n.name).right(1)
		_part[k] = n as Node3D
		_home[k] = (n as Node3D).transform
	_show(0)
	set_physics_process(false)


func kick() -> void:
	if _now < 0:
		_now = 0
		set_physics_process(true)


## 直接摆成放下的样子，不演
func settle() -> void:
	_now = _at.size() - 1
	_show(_now)
	set_physics_process(false)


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
