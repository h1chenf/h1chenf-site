extends Node3D
## 看得见的倾担：一副骨架，每一格把骨头摆成数据里那一格的样子。只管样子，怎么打在 qingdan.gd。
## 骨头全是平级的，每根各自有位置、角度、拉长多少。往里往外（z）从来不动。
## 画法跟着房间走：房间叫一声 wear()，墨多黑、沾不沾光、边洇不洇开、灯笼多亮就换一套；没人叫就是灰模那种黑剪影。

const Clips: GDScript = preload("res://foes/qingdan/clips.gd")
const Warm: GDScript = preload("res://look/warm.gd")
const MODEL: String = "res://foes/qingdan/data/qingdan.glb"
const SKIN: Shader = preload("res://foes/qingdan/qingdan.gdshader")
const BLEED: Shader = preload("res://foes/qingdan/bleed.gdshader")
const MIX: int = 6                   ## 换一段动作，从旧样子揉过去用几格
const PAPER: int = 1                 ## 模型的第几块料是灯笼纸
const OPEN: Vector2 = Vector2(0.38, 0.62)        ## 墨囊瘪到这么小，底下的灯笼才露出来、才亮

var lit: Vector2 = Vector2(0.0, 1.0)             ## 前头、后头那盏灯笼这会儿各多亮
var faded: float = 0.0               ## 化掉了几成，倒影跟着淡
var sole: float = 0.055              ## 脚底离地差多少，倒影照着往上提

var _flip: Node3D = Node3D.new()     # 朝右就整个镜像
var _sk: Skeleton3D
var _body: MeshInstance3D
var _ink: ShaderMaterial = ShaderMaterial.new()
var _paper: ShaderMaterial = ShaderMaterial.new()
var _at: PackedInt32Array = []       # 数据里第几根 → 引擎里第几根
var _whole: PackedByteArray = []     # 这一根是整个放大，不是只拉长
var _rest: Array[Quaternion] = []
var _z: PackedFloat32Array = []
var _sacks: Vector2i                 # 两只墨囊是数据里第几根
var _lamps: Vector2i                 # 两盏灯笼

var _now: PackedFloat32Array = []    # 每根骨头 x y 角 长；这一格的
var _last: PackedFloat32Array = []   # 上一格的，慢镜里要两格之间的
var _from: PackedFloat32Array = []   # 换动作前的
var _now_x: float = 0.0              # 画那一格的时候脚下在哪（世界里）
var _last_x: float = 0.0
var _from_x: float = 0.0
var _side: float = 1.0
var _mix: int = MIX


func _init() -> void:
	Clips.read_once()
	add_child(_flip)
	var m: Node3D = (load(MODEL) as PackedScene).instantiate()
	_flip.add_child(m)
	_sk = m.find_children("*", "Skeleton3D", true, false)[0]
	_body = m.find_children("*", "MeshInstance3D", true, false)[0]
	_body.custom_aabb = AABB(Vector3(-8, -2, -5), Vector3(16, 12, 10))
	for s: ShaderMaterial in [_ink, _paper]:
		s.shader = SKIN
	_paper.set_shader_parameter("lantern", 1.0)
	_body.set_surface_override_material(0, _ink)
	_body.set_surface_override_material(PAPER, _paper)
	_body.set_meta("shine", PAPER)             # 倒影里，这一块是亮的
	var bones: Array = Clips.info["bones"]
	for b: String in bones:
		var i: int = _sk.find_bone(b)
		assert(i >= 0, "倾担的模型里没有骨头 " + b)
		_at.append(i)
		_rest.append(_sk.get_bone_rest(i).basis.get_rotation_quaternion())
		_z.append(_sk.get_bone_rest(i).origin.z)
		_whole.append(int(b in Clips.info["whole"]))
	_sacks = Vector2i(bones.find("sack_f"), bones.find("sack_b"))
	_lamps = Vector2i(bones.find("lant_f"), bones.find("lant_b"))


## 换一身画法。look 里写的是 qingdan.gdshader 的那几个数；bleed 是一圈一圈往外洇的边，每圈 [鼓出去几米, 多浓]，没有就不洇。
func wear(look: Dictionary) -> void:
	for s: ShaderMaterial in [_ink, _paper]:
		for k: String in look:
			if k != "bleed" and k != "bleed_look":
				s.set_shader_parameter(k, look[k])
	var last: ShaderMaterial = _ink
	last.next_pass = null
	for ring: Array in look.get("bleed", []):
		var r: ShaderMaterial = ShaderMaterial.new()
		r.shader = BLEED
		r.render_priority = -3
		r.set_shader_parameter("far", ring[0])
		r.set_shader_parameter("strong", ring[1])
		for k: String in look.get("bleed_look", {}):
			r.set_shader_parameter(k, look["bleed_look"][k])
		last.next_pass = r
		last = r


## 换一段动作了：从现在的样子揉过去。
func blend() -> void:
	_from = _now.duplicate()
	_from_x = _now_x
	_mix = 0


## 摆成第 at 行的样子。x = 脚下在世界的哪儿，face = 重囊朝哪边。
func show_row(at: int, x: float, face: int) -> void:
	_last = _now
	_last_x = _now_x
	_now_x = x
	_side = -float(face)
	_flip.scale.x = _side
	_now = Clips.d.slice(at + Clips.bones_at, at + Clips.wide)
	_mix += 1
	if _mix < MIX and not _from.is_empty():
		_now = _between(_from, _from_x, _now, smoothstep(0.0, 1.0, float(_mix) / MIX))
	lit = Vector2(1.0 - smoothstep(OPEN.x, OPEN.y, Clips.stretch(at, _sacks.x)), 1.0 - smoothstep(OPEN.x, OPEN.y, Clips.stretch(at, _sacks.y)))
	_pose(_now)


## 换完秤那一格，两头的名字对调、整个翻过来：从前的样子也跟着对调，不然会从镜子里揉过去。
func turned_over() -> void:
	_from.clear()
	_now.clear()
	_mix = MIX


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
	_paper.set_shader_parameter("lit", lit * (1.0 - faded))


## 某根骨头现在在哪（世界里，只看左右和高低）。自检拿它和数据里的关键点对。
func bone_at(bone: String) -> Vector2:
	var o: Vector3 = _sk.global_transform * _sk.get_bone_global_pose(_sk.find_bone(bone)).origin
	return Vector2(o.x, o.y)


## 亮着的那盏灯笼：在世界的哪儿、多亮。房间拿它照地、照倒影。两头都亮着就给更亮的那盏。
func lantern() -> Vector4:
	var back: bool = lit.y >= lit.x
	var b: int = _at[_lamps.y if back else _lamps.x]
	var o: Vector3 = _sk.global_transform * (_sk.get_bone_global_pose(b) * Vector3(0.0, 0.21, 0.0))
	return Vector4(o.x, o.y, o.z, (lit.y if back else lit.x) * (1.0 - faded))


## 挨刀亮一下。
func flash(on: bool) -> void:
	_ink.set_shader_parameter("hot", 1.0 if on else 0.0)


## 化成墨，从上往下没掉。k = 没了几成，low、high = 身子从多低到多高。
func melt(k: float, low: float, high: float) -> void:
	faded = k
	_ink.next_pass = null
	for s: ShaderMaterial in [_ink, _paper]:
		s.set_shader_parameter("edge", lerpf(high + 0.3, low - 0.3, k))
