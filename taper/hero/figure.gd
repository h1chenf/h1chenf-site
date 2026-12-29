extends Node3D
## 看得见的主角：一副带骨架的模型，每一格把 31 根骨头摆成数据里那一格的样子。
## 朝左就是整个镜像（和旧版把图左右翻过来是一回事，剪影一样）。

const MODEL: String = "res://hero/data/hero.glb"
const TABLE: String = "res://hero/data/moves.json"
const POSES: String = "res://hero/data/poses.bin.gz"
const PER_BONE: int = 7              ## 位置 xyz、朝向 xyzw
const FEET: PackedStringArray = ["shin_R", "foot_R", "shin_L", "foot_L", "chest", "head", "hand_R", "farm_L"]

var ink: ShaderMaterial

var _sk: Skeleton3D
var _body: MeshInstance3D
var _d: PackedFloat32Array
var _n: int = 0                      # 几根骨头
var _at: PackedInt32Array = []       # 数据里第几根 → 引擎里第几根（引擎会自己重排）
var _step: int = 0                   # 一格几个数
var _face: int = 1
var _pos: Array[Vector3] = []
var _rot: Array[Quaternion] = []
var _last_pos: Array[Vector3] = []   # 上一格的样子，慢镜里要两格之间的
var _last_rot: Array[Quaternion] = []
var _last_face: int = 1
var _was_pos: Array[Vector3] = []    # 接招时从哪个姿势揉过来
var _was_rot: Array[Quaternion] = []
var _was_face: int = 1
var _mix: int = 0                    # 揉了几格、一共几格
var _mix_n: int = 0
var _marks: Dictionary[int, PackedVector3Array] = {}


func _init() -> void:
	var m: Node3D = (load(MODEL) as PackedScene).instantiate()
	add_child(m)
	_sk = m.find_children("*", "Skeleton3D", true, false)[0]
	ink = ShaderMaterial.new()
	ink.shader = preload("res://look/silhouette.gdshader")
	for x: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		x.material_override = ink
		x.custom_aabb = AABB(Vector3(-5, -2, -5), Vector3(10, 6, 10))
		if x.get_blend_shape_count() >= 2:
			_body = x
	_n = _sk.get_bone_count()
	var names: Array = JSON.parse_string(FileAccess.get_file_as_string(TABLE))["bones"]
	assert(names.size() == _n)
	for nm: String in names:
		_at.append(_sk.find_bone(nm))
	_step = _n * PER_BONE + 2
	_d = FileAccess.get_file_as_bytes(POSES).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP).to_float32_array()
	_pos.resize(_n)
	_rot.resize(_n)
	read(0, _pos, _rot)
	_last_pos = _pos.duplicate()
	_last_rot = _rot.duplicate()
	_apply(_pos, _rot, 0)


func frames() -> int:
	return _d.size() / _step


func read(f: int, pos: Array[Vector3], rot: Array[Quaternion]) -> void:
	var i: int = f * _step
	for b: int in _at:
		pos[b] = Vector3(_d[i], _d[i + 1], _d[i + 2])
		rot[b] = Quaternion(_d[i + 3], _d[i + 4], _d[i + 5], _d[i + 6])
		i += PER_BONE


## 画着的人朝哪边。
func face() -> int:
	return _face


## 换到另一段动作：从现在的样子用 n 格揉过去。
func blend(n: int) -> void:
	_was_pos = _pos.duplicate()
	_was_rot = _rot.duplicate()
	_was_face = _face
	_mix = 0
	_mix_n = n


## 走一格，每一格都换（用户定的，不隔格）。
func show_frame(f: int, to: int) -> void:
	_mix += 1
	_last_face = _face
	_face = to
	var p: Array[Vector3] = _last_pos
	var r: Array[Quaternion] = _last_rot
	_last_pos = _pos
	_last_rot = _rot
	_pos = p
	_rot = r
	scale.x = float(to)
	read(f, _pos, _rot)
	if _mix < _mix_n and _was_face != to:
		_turn_was(to)
	if _mix < _mix_n and _was_face == to:
		var k: float = smoothstep(0.0, 1.0, float(_mix) / float(_mix_n))
		for b: int in _n:
			_pos[b] = _was_pos[b].lerp(_pos[b], k)
			_rot[b] = _was_rot[b].slerp(_rot[b], k)
	_apply(_pos, _rot, f)


## 招里转过身的，收招时朝向翻过来，动作数据里也跟着转回去：剪影是同一个，只是左右手、前后脚对调。把旧姿势绕竖轴转半圈，就能照常揉。
## 转完胯还差得远（真的背对着翻过来）就不揉，剪影本来也对得上。
func _turn_was(to: int) -> void:
	var half: Quaternion = Quaternion(Vector3.UP, PI)
	var hips: int = _sk.find_bone("hips")
	if (half * _was_rot[hips]).angle_to(_rot[hips]) > 1.6:
		return
	for b: int in _n:
		if _sk.get_bone_parent(b) == _sk.get_bone_parent(hips):
			_was_pos[b] = half * _was_pos[b]
			_was_rot[b] = half * _was_rot[b]
	_was_face = to


## 慢镜：上一格到这一格之间，走了几成。
func between(k: float) -> void:
	if _last_face != _face:
		return
	for b: int in _n:
		_sk.set_bone_pose_position(b, _last_pos[b].lerp(_pos[b], k))
		_sk.set_bone_pose_rotation(b, _last_rot[b].slerp(_rot[b], k))


func _apply(pos: Array[Vector3], rot: Array[Quaternion], f: int) -> void:
	for b: int in _n:
		_sk.set_bone_pose_position(b, pos[b])
		_sk.set_bone_pose_rotation(b, rot[b])
	if _body != null:
		var i: int = (f + 1) * _step - 2
		_body.set_blend_shape_value(0, _d[i])
		_body.set_blend_shape_value(1, _d[i + 1])


## 某根骨头现在在哪（相对这个人的根，已经算上朝向）。
func bone_at(bone_name: String) -> Vector3:
	var o: Vector3 = _sk.get_bone_global_pose(_sk.find_bone(bone_name)).origin
	return Vector3(o.x * _face, o.y, o.z)


## 一格里几个要紧的点在哪：比姿势像不像用。
func marks(f: int) -> PackedVector3Array:
	if not _marks.has(f):
		var p: Array[Vector3] = []
		var r: Array[Quaternion] = []
		p.resize(_n)
		r.resize(_n)
		read(f, p, r)
		_marks[f] = _measure(p, r)
	return _marks[f]


func _measure(p: Array[Vector3], r: Array[Quaternion]) -> PackedVector3Array:
	var g: Array[Transform3D] = []
	var out: PackedVector3Array = []
	for b: int in _n:
		var t: Transform3D = Transform3D(Basis(r[b]), p[b])
		var up: int = _sk.get_bone_parent(b)
		g.append(g[up] * t if up >= 0 else t)
	for nm: String in FEET:
		out.append(g[_sk.find_bone(nm)].origin)
	return out


## 现在两只脚离某一格里的位置多远，取大的那只。
func feet_off(f: int) -> float:
	var now: PackedVector3Array = _measure(_pos, _rot)
	var to: PackedVector3Array = marks(f)
	var far: float = 0.0
	for i: int in [FEET.find("foot_R"), FEET.find("foot_L")]:
		far = maxf(far, Vector2(now[i].x - to[i].x, now[i].y - to[i].y).length())
	return far


## 这些格里哪一格最像现在画着的样子。mirror = 朝向要翻过来比。
func nearest(list: PackedInt32Array, base: int, mirror: bool) -> int:
	var now: PackedVector3Array = _measure(_pos, _rot)
	if mirror:
		# 镜像以后左右脚对调着看才对得上，这里只比剪影：前后和高低
		for i: int in now.size():
			now[i].x = -now[i].x
	var best: int = list[0]
	var least: float = INF
	for f: int in list:
		var m: PackedVector3Array = marks(base + f)
		var e: float = 0.0
		for i: int in now.size():
			var d: Vector3 = m[i] - now[i]
			e += d.x * d.x + d.y * d.y + d.z * d.z * (0.0 if mirror else 0.3)
			if e >= least:
				break
		if e < least:
			least = e
			best = f
	return best
