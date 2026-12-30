extends Node3D
## 看得见的濡墨鹤：一副骨架，每一格把骨头摆成数据里那一格的样子。只管样子，怎么打在 crane.gd。
## 骨头全是平级的：每根各自有位置、角度、拉长多少，颈才能像墨一样拉长。往里往外（z）从来不动。

const Clips: GDScript = preload("res://foes/crane/clips.gd")
const Warm: GDScript = preload("res://look/warm.gd")
const MODEL: String = "res://foes/crane/data/crane.glb"
const MIX: int = 6                   ## 换一段动作，从旧样子揉过去用几格
const FLASH: Vector3 = Vector3(0.26, 0.27, 0.30)         ## 挨刀那几格亮成这样
const INK: Vector3 = Vector3(0.045, 0.048, 0.060)

var _flip: Node3D = Node3D.new()     # 朝右就整个镜像
var _spin: Node3D = Node3D.new()     # 转身那一段绕竖轴转
var _sk: Skeleton3D
var _skin: Array[MeshInstance3D] = []
var _ink: ShaderMaterial = ShaderMaterial.new()
var _melt: ShaderMaterial = ShaderMaterial.new()
var _at: PackedInt32Array = []       # 数据里第几根 → 引擎里第几根
var _whole: PackedByteArray = []     # 这一根是整个放大，不是只拉长
var _rest: Array[Quaternion] = []
var _z: PackedFloat32Array = []

var _now: PackedFloat32Array = []    # 每根骨头 x y 角 长；这一格的
var _last: PackedFloat32Array = []   # 上一格的，慢镜里要两格之间的
var _from: PackedFloat32Array = []   # 换动作前的
var _now_x: float = 0.0              # 画那一格的时候脚下在哪（世界里）
var _last_x: float = 0.0
var _from_x: float = 0.0
var _side: float = 1.0
var _mix: int = MIX
var _mix_n: int = MIX                # 这一回揉几格


func _init() -> void:
	Clips.read_once()
	add_child(_flip)
	_flip.add_child(_spin)
	var m: Node3D = (load(MODEL) as PackedScene).instantiate()
	_spin.add_child(m)
	_sk = m.find_children("*", "Skeleton3D", true, false)[0]
	_ink.shader = preload("res://look/silhouette.gdshader")
	_melt.shader = preload("res://look/melting.gdshader")
	add_child(Warm.new(_melt))
	for x: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		x.material_override = _ink
		x.custom_aabb = AABB(Vector3(-8, -2, -5), Vector3(16, 12, 10))
		_skin.append(x)
	for b: String in Clips.info["bones"]:
		var i: int = _sk.find_bone(b)
		assert(i >= 0, "鹤的模型里没有骨头 " + b)
		_at.append(i)
		_rest.append(_sk.get_bone_rest(i).basis.get_rotation_quaternion())
		_z.append(_sk.get_bone_rest(i).origin.z)
		_whole.append(int(b in Clips.info["whole"]))


## 换一段动作了：从现在的样子揉过去，用 n 格。0 = 平常那么快。
func blend(n: int = 0) -> void:
	_mix_n = n if n > 0 else MIX
	_from = _now.duplicate()
	_from_x = _now_x
	_mix = 0


## 摆成第 at 行的样子。x = 脚下在世界的哪儿，face = 脸朝哪边。
func show_row(at: int, x: float, face: int) -> void:
	_last = _now
	_last_x = _now_x
	_now_x = x
	_side = -float(face)
	_flip.scale.x = _side
	_spin.rotation.y = Clips.turned(at)
	_now = Clips.d.slice(at + Clips.bones_at, at + Clips.wide)
	_mix += 1
	if _mix < _mix_n and not _from.is_empty():
		_now = _between(_from, _from_x, _now, smoothstep(0.0, 1.0, float(_mix) / _mix_n))
	_pose(_now)


## 慢镜：上一格到这一格之间，走了几成。
func between(k: float) -> void:
	if not _last.is_empty():
		_pose(_between(_last, _last_x, _now, k))


## 两个样子之间。a 是脚在 a_x 的时候画的，先挪到现在脚下来比，不然往前走了一步的那一格会晃回去。
func _between(a: PackedFloat32Array, a_x: float, b: PackedFloat32Array, k: float) -> PackedFloat32Array:
	var out: PackedFloat32Array = b.duplicate()
	var off: float = (a_x - _now_x) * _side
	for i: int in range(0, b.size(), 4):
		out[i] = lerpf(a[i] + off, b[i], k)
		out[i + 1] = lerpf(a[i + 1], b[i + 1], k)
		out[i + 2] = lerp_angle(a[i + 2], b[i + 2], k)
		out[i + 3] = lerpf(a[i + 3], b[i + 3], k)
	return out


func _pose(p: PackedFloat32Array) -> void:
	var i: int = 0
	for n: int in _at.size():
		var b: int = _at[n]
		_sk.set_bone_pose_position(b, Vector3(p[i], p[i + 1], _z[n]))
		_sk.set_bone_pose_rotation(b, Quaternion(Vector3.BACK, p[i + 2]) * _rest[n])
		var s: float = p[i + 3]
		_sk.set_bone_pose_scale(b, Vector3(s, s, s) if _whole[n] else Vector3(1.0, s, 1.0))
		i += 4


## 某根骨头现在在哪（世界里，只看左右和高低）。自检拿它和数据里的关键点对。
func bone_at(bone: String) -> Vector2:
	var o: Vector3 = _sk.global_transform * _sk.get_bone_global_pose(_sk.find_bone(bone)).origin
	return Vector2(o.x, o.y)


## 挨刀亮一下。
func flash(on: bool) -> void:
	_ink.set_shader_parameter("tint", FLASH if on else INK)


## 化成墨，从上往下没掉。k = 没了几成，low、high = 身子从多低到多高。
func melt(k: float, low: float, high: float) -> void:
	for x: MeshInstance3D in _skin:
		x.material_override = _melt
	_melt.set_shader_parameter("edge", lerpf(high + 0.3, low - 0.3, k))
