extends Node3D
## 看得见的主角：一副带骨架的模型，每一格把 31 根骨头摆成数据里那一格的样子。
## 朝左就是整个镜像（和旧版把图左右翻过来是一回事，剪影一样）。

const MODEL: String = "res://hero/data/hero.glb"
const TABLE: String = "res://hero/data/moves.json"
const POSES: String = "res://hero/data/poses.bin.gz"
const PER_BONE: int = 7              ## 位置 xyz、朝向 xyzw
const FEET: PackedStringArray = ["shin_R", "foot_R", "shin_L", "foot_L", "chest", "head", "hand_R", "farm_L"]
const LEG: PackedStringArray = ["thigh_", "shin_", "foot_", "toe_"]
const ON_GROUND: float = 0.05        ## 脚尖低过这么高，算踩着地
const BLADE: float = 1.068           ## 刀从握着的地方到刀尖多长

var ink: ShaderMaterial
var on_ground: bool = true           ## 人踩在地上。跳起来以后脚不用管蹭不蹭地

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
var _was_up: float = 0.0
var _tail: Vector2i = Vector2i(-1, -1)           # 旧动作接着放到第几格、最多放到第几格
var _half: bool = false              # 旧姿势转过半圈了
var _mix: int = 0                    # 揉了几格、一共几格
var _mix_n: int = 0
var _leg: Array[PackedInt32Array] = []           # 右腿、左腿：大腿、小腿、脚、脚尖，在引擎里第几根
var _hilt: int = 0                               # 刀那根骨头在引擎里第几根
var _drawn_x: float = 0.0                        # 上一格画的时候，人在哪
var _stood: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]      # 开始揉的时候，两只脚在哪（x 是房间里的）
var _down: Array[bool] = [false, false]          # 那时候踩没踩着地
var _lands: Array[bool] = [false, false]         # 那时候抬着，新动作里踩着地
var _span: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]       # 揉到几成起迈，到几成落下
var _lift: Array[float] = [0.0, 0.0]             # 迈的时候抬多高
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
	_hilt = _sk.find_bone("sword")
	for side: String in ["R", "L"]:
		var l: PackedInt32Array = []
		for nm: String in LEG:
			l.append(_sk.find_bone(nm + side))
		_leg.append(l)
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
## tail = 旧动作底下还接着放：从哪一格（画着的这格）到哪一格。身子正往上起的时候接过去，才不会顿一下。
func blend(n: int, tail: Vector2i = Vector2i(-1, -1)) -> void:
	_tail = tail
	_half = false
	_was_up = position.y
	_was_pos = _pos.duplicate()
	_was_rot = _rot.duplicate()
	var g: Array[Transform3D] = _globals(_pos, _rot)
	for s: int in 2:
		var at: Vector3 = g[_leg[s][2]].origin
		_stood[s] = Vector3(_drawn_x + _face * at.x, at.y + _was_up, at.z)
		_down[s] = g[_leg[s][3]].origin.y + _was_up < ON_GROUND
	_was_face = _face
	_mix = 0
	_mix_n = n


## 走一格，每一格都换（用户定的，不隔格）。up = 整个人抬高多少：半空里的招，动作自己带着高度，要减掉。
func show_frame(f: int, to: int, up: float = 0.0) -> void:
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
	position = Vector3(0.0, up, 0.0)
	read(f, _pos, _rot)
	_drawn_x = global_position.x
	if _mix < _mix_n and _tail.x >= 0:
		_tail.x = mini(_tail.x + 1, _tail.y)
		read(_tail.x, _was_pos, _was_rot)
		if _half:
			_spin_was()
	if _mix < _mix_n and _was_face != to:
		_turn_was(to)
	if _mix < _mix_n and _was_face == to:
		var goal: Array[Transform3D] = _globals(_pos, _rot)
		var k: float = smoothstep(0.0, 1.0, float(_mix) / float(_mix_n))
		position.y = lerpf(_was_up, up, k)          # 抬高多少也一起揉，不然换动作那一格人会蹿高一截
		for b: int in _n:
			_pos[b] = _was_pos[b].lerp(_pos[b], k)
			_rot[b] = _was_rot[b].slerp(_rot[b], k)
		if on_ground:
			_tread(goal, up)
	_apply(_pos, _rot, f)


## 招里转过身的，收招时朝向翻过来，动作数据里也跟着转回去：剪影是同一个，只是左右手、前后脚对调。把旧姿势绕竖轴转半圈，就能照常揉。
## 转完胯还差得远（真的背对着翻过来）就不揉，剪影本来也对得上。
func _turn_was(to: int) -> void:
	var hips: int = _sk.find_bone("hips")
	if (Quaternion(Vector3.UP, PI) * _was_rot[hips]).angle_to(_rot[hips]) > 1.6:
		return
	_spin_was()
	_half = true
	for s: int in 2:
		_stood[s].z = -_stood[s].z
	_was_face = to


func _spin_was() -> void:
	var half: Quaternion = Quaternion(Vector3.UP, PI)
	var root: int = _sk.get_bone_parent(_sk.find_bone("hips"))
	for b: int in _n:
		if _sk.get_bone_parent(b) == root:
			_was_pos[b] = half * _was_pos[b]
			_was_rot[b] = half * _was_rot[b]


## 揉的时候脚不许蹭着地挪。踩着地的要挪就抬起来迈过去，两只都要挪就先迈远的那只；原来抬着、这就要踩下去的，先到地方再落。
## goal = 新动作这一格的样子。
func _tread(goal: Array[Transform3D], up: float) -> void:
	var to: Array[Vector3] = []
	for s: int in 2:
		var at: Vector3 = goal[_leg[s][2]].origin
		to.append(Vector3(_drawn_x + _face * at.x, at.y + up, at.z))
	if _mix == 1:
		var far: Array[float] = [absf(to[0].x - _stood[0].x), absf(to[1].x - _stood[1].x)]
		var slow: bool = _mix_n >= 6            # 两三格就揉完的，来不及一只一只迈
		var both: bool = slow and _down[0] and _down[1] and minf(far[0], far[1]) > 0.04
		var first: int = 0 if far[0] >= far[1] else 1
		for s: int in 2:
			_lands[s] = slow and not _down[s] and goal[_leg[s][3]].origin.y + up < ON_GROUND
			_span[s] = Vector2(0.0, 1.0) if not both else (Vector2(0.0, 0.6) if s == first else Vector2(0.4, 1.0))
			_lift[s] = 0.0 if far[s] < 0.04 else clampf(0.02 + far[s] * 0.2, 0.03, 0.08)
	var g: Array[Transform3D] = _globals(_pos, _rot)
	var t: float = float(_mix) / float(_mix_n)
	for s: int in 2:
		var at: Vector3
		if _down[s]:
			var u: float = clampf((t - _span[s].x) / (_span[s].y - _span[s].x), 0.0, 1.0)
			at = _stood[s].lerp(to[s], smoothstep(0.0, 1.0, u))
			at.y += _lift[s] * sin(PI * u)
		elif _lands[s]:
			at = _stood[s].lerp(to[s], smoothstep(0.0, 0.6, t))
			at.y = lerpf(_stood[s].y, to[s].y, smoothstep(0.1, 0.8, t))
		else:
			continue
		at.x = (at.x - _drawn_x) * _face
		at.y -= position.y
		_reach(g, _leg[s], at)
	if minf(_stood[0].y, _stood[1].y) < 0.25 and minf(to[0].y, to[1].y) < 0.25:
		_clear(g)


## 刀从身后揉到身前，会从正下方过，刀尖要扎进地里：把刀往人侧面放平一点，剪影里只是短了一截。
func _clear(g: Array[Transform3D]) -> void:
	var at: Vector3 = g[_hilt].origin
	var way: Vector3 = g[_hilt].basis.y.normalized()
	var down: float = (0.03 - position.y - at.y) / BLADE
	if way.y >= down or down <= -1.0:
		return
	var x: float = clampf(way.x, -sqrt(1.0 - down * down), sqrt(1.0 - down * down))
	var flat: Vector3 = Vector3(x, down, sqrt(maxf(1.0 - x * x - down * down, 0.0)) * (-1.0 if way.z < 0.0 else 1.0))
	var hand: Quaternion = g[_sk.get_bone_parent(_hilt)].basis.get_rotation_quaternion()
	_rot[_hilt] = hand.inverse() * Quaternion(way, flat.normalized()) * g[_hilt].basis.get_rotation_quaternion()


## 把一条腿伸到 to：胯不动，膝盖朝原来的方向弯，脚掌的朝向不变。够不着就伸直到最近的地方。
func _reach(g: Array[Transform3D], leg: PackedInt32Array, to: Vector3) -> void:
	var hip: Vector3 = g[leg[0]].origin
	var knee: Vector3 = g[leg[1]].origin
	var foot: Vector3 = g[leg[2]].origin
	var up: float = hip.distance_to(knee)
	var low: float = knee.distance_to(foot)
	var way: Vector3 = (to - hip).normalized()
	var far: float = clampf(hip.distance_to(to), absf(up - low) + 0.01, (up + low) * 0.998)
	var bend: Vector3 = (knee - hip) - way * (knee - hip).dot(way)
	if bend.length() < 0.01:
		bend = g[leg[3]].origin - foot
		bend -= way * bend.dot(way)
	var c: float = clampf((up * up + far * far - low * low) / (2.0 * up * far), -1.0, 1.0)
	var new_knee: Vector3 = hip + way * up * c + bend.normalized() * up * sqrt(1.0 - c * c)
	var thigh: Quaternion = Quaternion((knee - hip).normalized(), (new_knee - hip).normalized()) * g[leg[0]].basis.get_rotation_quaternion()
	var shin: Quaternion = Quaternion((foot - knee).normalized(), (hip + way * far - new_knee).normalized()) * g[leg[1]].basis.get_rotation_quaternion()
	_rot[leg[0]] = g[_sk.get_bone_parent(leg[0])].basis.get_rotation_quaternion().inverse() * thigh
	_rot[leg[1]] = thigh.inverse() * shin
	_rot[leg[2]] = shin.inverse() * g[leg[2]].basis.get_rotation_quaternion()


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


## 每根骨头相对这个人的根在哪、朝哪。
func _globals(p: Array[Vector3], r: Array[Quaternion]) -> Array[Transform3D]:
	var g: Array[Transform3D] = []
	for b: int in _n:
		var t: Transform3D = Transform3D(Basis(r[b]), p[b])
		var up: int = _sk.get_bone_parent(b)
		g.append(g[up] * t if up >= 0 else t)
	return g


func _measure(p: Array[Vector3], r: Array[Quaternion]) -> PackedVector3Array:
	var g: Array[Transform3D] = _globals(p, r)
	var out: PackedVector3Array = []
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
