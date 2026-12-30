class_name RopeSway
extends Node
## 让带骨架的吊桥、绳梯、挂着的断桥跟着风晃。放进读进来的 .glb 底下就行，自己去找骨架；只动样子，走路的碰撞另摆，不跟着动。
## 骨头照名字认：deck_ 桥面，railb_、railf_ 后头、前头的扶手绳（两头不动，中间晃）；hang_、drop_ 从上头垂下来的（上头不动，越往下晃得越开）；raft_ 浮在水上的（一只一根，自己起伏，有人站上来就沉）；root 不动。
## 风跟草木、雾同一个数、同一套阵风：1 = 残石古亭现在这么大，从右往左吹；0 = 停，回到建模时的样子；最大 2。

@export_range(0.0, 2.0) var wind: float = 1.0
@export_range(0.0, 3.0) var much: float = 1.0          ## 这一件多爱动：木板桥 1，藤网桥 1.5
@export_range(0.0, 0.1) var sink: float = 0.035        ## 浮桥：主角站上去，脚下那一只沉多少（米）
@export var always: bool = false                       ## 真 = 不在画面里也算（拍照、自检用）

var clock: float = -1.0                                ## 给个时间就照它算（拍照、自检用），负的 = 走真时间

var _sk: Skeleton3D
var _bones: Array[Dictionary] = []                     # 每根会动的骨头：{i 第几根, rest 静止在哪, kind 哪一种, s 走到几成, down 离上头多远, x 世界里的横着在哪, luck 乱数}
var _rafts: Array[Dictionary] = []                     # 浮着的，从左到右：{i, rest, x 世界里的横着在哪, y 沉了多少, vy 多快, lean 往哪头歪, vl 多快, luck 乱数}
var _tread: Array[Dictionary] = []                     # 脚底下的板，一格十公分：{p 静止在哪, j 跟哪几根, w 各几成, b 蒙皮记的那份}
var _tread0: float = 0.0
var _eye: VisibleOnScreenNotifier3D


func _ready() -> void:
	if _sk == null:
		_sk = _find(get_parent())
	if _sk != null:
		_learn()


## 不让它自己找，直接告诉它是哪副骨架（一间房里好几件、挂在别处的时候用）
func take(sk: Skeleton3D) -> void:
	_sk = sk
	if is_inside_tree():
		_learn()


func _find(n: Node) -> Skeleton3D:
	var got: Array[Node] = n.find_children("*", "Skeleton3D", true, false)
	return got[0] as Skeleton3D if not got.is_empty() else null


## 浮桥：谁站在上头，每个物理帧说一声，不说就是没人。heavy：1 = 主角
func stand(x: float, heavy: float = 1.0) -> void:
	for r: Dictionary in _rafts:
		var n: float = _bear(r, x) * heavy
		r["y_to"] -= sink * n
		r["lean_to"] -= 0.030 * n * clampf((x - float(r["x"])) / 0.8, -1.0, 1.0)


## 浮桥：跳下来、摔下来的那一下。hard：1 = 平地跳起来落下
func land(x: float, hard: float = 1.0) -> void:
	for r: Dictionary in _rafts:
		var n: float = _bear(r, x) * hard
		r["vy"] -= 4.0 * sink * n
		r["vl"] -= 0.10 * n * clampf((x - float(r["x"])) / 0.8, -1.0, 1.0)


## 横着 x 这儿脚底下的板，这会儿比静止的时候高多少（米，负的 = 沉下去了）。碰撞不动，把主角的样子跟着挪这么多，脚就踩实了。吊桥也能问
func dip(x: float) -> float:
	if _tread.is_empty():
		_measure()
	if _tread.is_empty():
		return 0.0
	var u: float = clampf((x - _sk.global_position.x - _tread0) / 0.1, 0.0, _tread.size() - 1.0)
	return lerpf(_up(_tread[int(u)]), _up(_tread[mini(int(u) + 1, _tread.size() - 1)]), u - int(u))


func _up(q: Dictionary) -> float:
	if q.is_empty():
		return 0.0
	var y: float = 0.0
	for k: int in 4:
		var m: Transform3D = _sk.get_bone_global_pose(q["j"][k]) * (q["b"][k] as Transform3D)
		y += (m * (q["p"] as Vector3)).y * float(q["w"][k])
	return y - float(q["p"].y)


# 脚底下踩的是哪些点：路正中三十公分以内、朝上的，一格里挑最高的
func _measure() -> void:
	var best: Dictionary[int, Dictionary] = {}
	for mi: MeshInstance3D in _sk.find_children("*", "MeshInstance3D", true, false):
		if mi.skin == null:
			continue
		var a: Array = mi.mesh.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var per: int = (a[Mesh.ARRAY_BONES] as PackedInt32Array).size() / v.size()
		for i: int in v.size():
			if absf(v[i].z) > 0.3 or n[i].y < 0.6:
				continue
			var c: int = floori(v[i].x / 0.1)
			if best.has(c) and best[c]["p"].y >= v[i].y:
				continue
			var j: Array[int] = []
			var w: Array[float] = []
			var b: Array[Transform3D] = []
			for k: int in 4:
				var at: int = a[Mesh.ARRAY_BONES][i * per + k]
				j.append(mi.skin.get_bind_bone(at) if mi.skin.get_bind_bone(at) >= 0 else _sk.find_bone(mi.skin.get_bind_name(at)))
				w.append(a[Mesh.ARRAY_WEIGHTS][i * per + k])
				b.append(mi.skin.get_bind_pose(at))
			best[c] = {"p": v[i], "j": j, "w": w, "b": b}
	if best.is_empty():
		return
	var lo: int = best.keys().min()
	_tread0 = (lo + 0.5) * 0.1
	for c: int in range(lo, int(best.keys().max()) + 1):
		_tread.append(best.get(c, _tread[-1] if not _tread.is_empty() else {}))


# 站在 x，这一只浮的分到几成分量：板架在两只当中，离哪只近哪只吃得多；两头架在岸上
func _bear(r: Dictionary, x: float) -> float:
	var k: int = _rafts.find(r)
	var d: float = x - float(r["x"])
	var next: float = 1.5
	if d > 0.0 and k + 1 < _rafts.size():
		next = float(_rafts[k + 1]["x"]) - float(r["x"])
	elif d < 0.0 and k > 0:
		next = float(r["x"]) - float(_rafts[k - 1]["x"])
	return clampf(1.0 - absf(d) / next, 0.0, 1.0)


# 沉和歪都像弹簧：过了头再荡回来，荡两三下才停
func _float(dt: float) -> void:
	for r: Dictionary in _rafts:
		r["vy"] += ((float(r["y_to"]) - float(r["y"])) * 20.0 - float(r["vy"]) * 2.4) * dt
		r["y"] = clampf(float(r["y"]) + float(r["vy"]) * dt, -3.0 * sink, sink)
		r["vl"] += ((float(r["lean_to"]) - float(r["lean"])) * 27.0 - float(r["vl"]) * 2.4) * dt
		r["lean"] = clampf(float(r["lean"]) + float(r["vl"]) * dt, -0.09, 0.09)
		r["y_to"] = 0.0
		r["lean_to"] = 0.0


func _learn() -> void:
	_bones.clear()
	_rafts.clear()
	_tread.clear()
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
	for i: int in chains.get("raft", []):
		_rafts.append({"i": i, "rest": _sk.get_bone_rest(i), "x": (_sk.global_transform * _sk.get_bone_global_rest(i).origin).x, "y": 0.0, "vy": 0.0, "y_to": 0.0, "lean": 0.0, "vl": 0.0, "lean_to": 0.0, "luck": 2.4 * _rafts.size()})
	chains.erase("raft")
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
		for q: Dictionary in _bones + _rafts:
			box = box.expand(_sk.get_bone_global_rest(q["i"]).origin)
		_eye.aabb = box.grow(1.5)


func _physics_process(d: float) -> void:
	if _sk == null or (_eye != null and not _eye.is_on_screen()):
		return
	_float(d)
	step(clock if clock >= 0.0 else Time.get_ticks_msec() * 0.001)


## 照 t 这一刻摆一回。不用 randf，同一刻摆出来的总是一样
func step(t: float) -> void:
	var w: float = wind * much
	var lap: float = w * 1.6 / (1.0 + 0.6 * w)          # 水比风钝：风大一倍，水只多晃四成五
	for r: Dictionary in _rafts:                       # 浮着的：各起伏各的，比风慢；人踩的那一份在 _float 里算好了
		var k: float = r["luck"]
		var by: Vector3 = Vector3(0.006 * sin(t * 0.41 + k), 0.009 * sin(t * 1.05 + k) + 0.003 * sin(t * 2.30 + 1.7 * k), 0.009 * sin(t * 0.53 + 0.7 * k)) * lap
		var tip: Vector3 = Vector3(0.010 * sin(t * 0.97 + 1.3 * k + 0.6), 0.0, 0.006 * sin(t * 0.83 + 2.1 * k)) * lap
		_sk.set_bone_pose_position(r["i"], (r["rest"] as Transform3D).origin + by + Vector3(0, r["y"], 0))
		_sk.set_bone_pose_rotation(r["i"], Quaternion.from_euler(tip + Vector3(0, 0, r["lean"])) * (r["rest"] as Transform3D).basis.get_rotation_quaternion())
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
