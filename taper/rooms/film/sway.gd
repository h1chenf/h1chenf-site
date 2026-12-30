extends Node
## 让带骨架的吊桥、绳梯、挂着的断桥跟着风晃。kit.whole() 见到带骨架的自己挂上，风也归 kit.weather() 管；只动样子，走路的碰撞另摆，不跟着动。
## 照吊桥和栈道那条串的 tools/art/props/sway/rope_sway.gd，算法没改，只把时间换成走了几个物理帧：玩的时候一样，拍图能重来。
## 骨头照名字认：deck_ 桥面，railb_、railf_ 后头、前头的扶手绳（两头不动，中间晃）；hang_、drop_ 从上头垂下来的（上头不动，越往下晃得越开）；root 不动。
## 风跟草木、雾同一个数、同一套阵风：1 = 残石古亭现在这么大，从右往左吹；0 = 停，回到建模时的样子；最大 2。

@export_range(0.0, 2.0) var wind: float = 1.0
@export_range(0.0, 3.0) var much: float = 1.0          ## 这一件多爱动：木板桥 1，藤网桥 1.5
@export var always: bool = false                       ## 真 = 不在画面里也算（拍照、自检用）

var clock: float = -1.0                                ## 给个时间就照它算（拍照、自检用），负的 = 走真时间

var _sk: Skeleton3D
var _bones: Array[Dictionary] = []                     # 每根会动的骨头：{i 第几根, rest 静止在哪, kind 哪一种, s 走到几成, down 离上头多远, x 世界里的横着在哪, luck 乱数}
var _eye: VisibleOnScreenNotifier3D


func _ready() -> void:
	if _sk == null:
		_sk = _find(get_parent())
	if _sk != null:
		_learn()


## 不让它自己找，直接告诉它是哪副骨架（断桥有两副，一副挂一个）
func take(sk: Skeleton3D) -> void:
	_sk = sk
	if is_inside_tree():
		_learn()


func _find(n: Node) -> Skeleton3D:
	var got: Array[Node] = n.find_children("*", "Skeleton3D", true, false)
	return got[0] as Skeleton3D if not got.is_empty() else null


func _learn() -> void:
	_bones.clear()
	var chains: Dictionary[String, Array] = {}
	for i: int in _sk.get_bone_count():
		var n: String = _sk.get_bone_name(i)
		var cut: int = n.rfind("_")
		if n.begins_with("root") or cut < 0:
			continue
		var c: Array = chains.get_or_add(n.left(cut), [])
		c.append(i)
	var a: float = 0.0
	var b: float = 1.0
	if chains.has("deck"):                             # 扶手绳跟着桥面走，所以大家都照桥面从哪儿到哪儿算
		a = _sk.get_bone_global_rest(chains["deck"][0]).origin.x
		b = _sk.get_bone_global_rest(chains["deck"][-1]).origin.x
	for name_: String in chains:
		var c: Array = chains[name_]
		var first: Vector3 = _sk.get_bone_global_rest(c[0]).origin
		var last: Vector3 = _sk.get_bone_global_rest(c[-1]).origin
		for i: int in c:
			var p: Vector3 = _sk.get_bone_global_rest(i).origin
			var hang: bool = name_ in ["hang", "drop"]
			_bones.append({
				"i": i, "rest": _sk.get_bone_rest(i), "kind": 2 if hang else (0 if name_ == "deck" else 1),
				"s": clampf((first.y - p.y) / maxf(first.y - last.y, 0.01), 0.0, 1.0) if hang else clampf((p.x - a) / (b - a), 0.0, 1.0),
				"own": 0.0 if hang else clampf((p.x - first.x) / maxf(last.x - first.x, 0.01), 0.0, 1.0),
				"down": first.y - p.y, "x": (_sk.global_transform * p).x, "luck": fmod(name_.hash() * 0.000618, 1.0) * TAU})
	if _eye == null and not always:
		_eye = VisibleOnScreenNotifier3D.new()
		_sk.add_child(_eye)
	if _eye != null:
		var box: AABB = AABB(_sk.get_bone_global_rest(0).origin, Vector3.ZERO)
		for q: Dictionary in _bones:
			box = box.expand(_sk.get_bone_global_rest(q["i"]).origin)
		_eye.aabb = box.grow(1.5)


func _physics_process(_d: float) -> void:
	if _sk == null or (_eye != null and not _eye.is_on_screen()):
		return
	step(clock if clock >= 0.0 else float(Engine.get_physics_frames()) / Engine.physics_ticks_per_second)


## 照 t 这一刻摆一回。不用 randf，同一刻摆出来的总是一样
func step(t: float) -> void:
	var w: float = wind * much
	for q: Dictionary in _bones:
		var rest: Transform3D = q["rest"]
		var x: float = q["x"]
		var s: float = q["s"]
		var gust: float = _gust(t, x)
		var off: Vector3
		var turn: Vector3                              # 绕三根轴各转多少
		if q["kind"] == 2:
			# 垂着的：上头拴死，越往下越晚跟上。总的往左歪一点（风从右边来），一阵阵加大
			var late: float = t - 0.55 * s
			var g: float = _gust(late, x)
			var lean: float = w * (0.030 * g + 0.016 * sin(late * 1.55 + q["luck"]) * (0.4 + 0.6 * g) + 0.005 * sin(late * 3.7 + 1.1) * s)
			var d: float = q["down"]
			var z: float = w * 0.022 * sin(late * 1.12 + 0.7) * (0.4 + 0.6 * g)
			off = Vector3(-lean * d, 0.5 * lean * lean * d, z * d)
			turn = Vector3(-z, w * 0.16 * s * sin(t * 0.83 + q["luck"] - s * 0.9) * (0.35 + 0.65 * g), -lean)
		else:
			# 两头拴着的：中间整个起伏慢，叠一道来回跑的快的，左右两半不同步
			var e: float = sin(PI * s)
			var e2: float = sin(TAU * s)
			var slow: float = sin(t * 1.35 + x * 0.10)
			var y: float = e * (0.011 * slow * (0.4 + 0.6 * gust) - 0.004 * gust) + e2 * 0.006 * sin(t * 2.3 + 0.8) * (0.3 + 0.7 * gust)
			var zz: float = e * (0.030 * sin(t * 0.92 + 1.9) + 0.012 * sin(t * 2.05)) * (0.35 + 0.65 * gust)
			off = Vector3(-0.010 * e * gust, y, zz)
			turn = Vector3(e * 0.030 * sin(t * 0.92 + 1.5) * (0.35 + 0.65 * gust), 0.0, 0.0)
			if q["kind"] == 1:                         # 扶手绳轻，在桥面的动静上自己再抖一层
				var r: float = sin(PI * float(q["own"]))
				var k: float = q["luck"]
				off += r * Vector3(-0.022 * gust, 0.016 * sin(t * 2.15 + k + x * 0.45) * (0.3 + 0.7 * gust) + 0.004 * sin(t * 5.3 + x * 1.1 + k), 0.040 * sin(t * 1.65 + k + x * 0.3) * (0.3 + 0.7 * gust))
				turn = Vector3.ZERO
			off *= w
			turn *= w
		_sk.set_bone_pose_position(q["i"], rest.origin + off)
		_sk.set_bone_pose_rotation(q["i"], Quaternion.from_euler(turn) * rest.basis.get_rotation_quaternion())


## 一阵一阵的风，跟 surface_plant.gdshader 里草木那一套一样：0 到 1，从右往左推过去
static func _gust(t: float, x: float) -> float:
	return 0.5 + 0.5 * sin(t * 0.42 + x * 0.11) * sin(t * 0.23 + x * 0.05 + 1.3)
