class_name Guest
extends Node3D
## 裁缝，只当模特：站着喘气，不动手，也不是 BOSS 演出。用她来看“人物”那个钮，因为主角和濡墨鹤都是黑的。
## 骨头每格在哪由 tools/art/blender/knobs/tailor.py 存好，这里照着摆。

const ASIDE := 0.9            ## 站在路当中往里多少米，主角从她前头过去

static var _mesh: ArrayMesh
static var _shear: ArrayMesh
static var _info: Dictionary
static var _rows: PackedFloat32Array
static var _rest: Array

var mats: Array[ShaderMaterial] = []
var _bones: RID
var _blades: Array[MeshInstance3D] = []
var _t := 0.0


static func _load() -> void:
	if _mesh:
		return
	_info = JSON.parse_string(FileAccess.get_file_as_string("res://stage/裁缝.json"))
	_rows = FileAccess.get_file_as_bytes("res://stage/裁缝.bin").to_float32_array()
	_rest = _info["rest"].map(func(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2]))
	var all := FileAccess.get_file_as_bytes("res://stage/裁缝_网格.bin").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	var part := func(k: String) -> PackedByteArray:
		var at: Array = _info["mesh"][k]
		return all.slice(int(at[0]), int(at[0]) + int(at[1]))
	var ao: PackedFloat32Array = part.call("ao").to_float32_array()
	var col := PackedColorArray()
	col.resize(ao.size())
	for i in ao.size():
		col[i] = Color(ao[i], ao[i], ao[i])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = part.call("pos").to_vector3_array()
	a[Mesh.ARRAY_NORMAL] = part.call("nor").to_vector3_array()
	a[Mesh.ARRAY_TEX_UV] = part.call("uv").to_vector2_array()
	a[Mesh.ARRAY_COLOR] = col
	a[Mesh.ARRAY_BONES] = part.call("bone").to_int32_array()
	a[Mesh.ARRAY_WEIGHTS] = part.call("weight").to_float32_array()
	a[Mesh.ARRAY_INDEX] = part.call("idx").to_int32_array()
	_mesh = ArrayMesh.new()
	_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var b := []
	b.resize(Mesh.ARRAY_MAX)
	b[Mesh.ARRAY_VERTEX] = part.call("s_pos").to_vector3_array()
	b[Mesh.ARRAY_NORMAL] = part.call("s_nor").to_vector3_array()
	b[Mesh.ARRAY_TEX_UV] = part.call("s_uv").to_vector2_array()
	b[Mesh.ARRAY_INDEX] = part.call("s_idx").to_int32_array()
	_shear = ArrayMesh.new()
	_shear.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)


func setup(walk: Walk, metre: float) -> void:
	_load()
	_bones = RenderingServer.skeleton_create()
	RenderingServer.skeleton_allocate_data(_bones, int(_info["bones"]))
	var back := (walk.on(walk.look, metre) * Vector3(1, 0, 1)).normalized()
	position = walk.on(walk.foot, metre) + back * ASIDE
	var ahead := -walk.along(metre) * Vector3(1, 0, 1)            # 她脸朝 +X，面向主角走来的那一头
	basis = Basis(ahead.normalized(), Vector3.UP, -ahead.normalized().cross(Vector3.UP))            # 左右翻着放：姿势是照脸让给镜头摆的，光转过去只看得见背
	var skin := _piece(_mesh, "皮", 0.0, walk)
	skin.custom_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 5, 6))
	RenderingServer.instance_attach_skeleton(skin.get_instance(), _bones)
	for i in 2:
		_blades.append(_piece(_shear, "剪刃", 1.0, walk))
	var l := walk.lamp_at(position + Vector3(0, 1.8, 0))
	for m in mats:
		m.set_shader_parameter("lamp_dir", l[0])
		m.set_shader_parameter("lamp_col", l[1])
	live(0.0)


func _piece(mesh: ArrayMesh, art: String, steel: float, walk: Walk) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = mesh
	o.layers = 1 | Walk.Stage.HERO_LAYER
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := Walk._shader("tailor", -92)
	m.set_shader_parameter("tex", Walk.Stage.picture("res://stage", "裁缝_" + art))
	if steel == 0.0:
		m.set_shader_parameter("nrm", Walk.Stage.picture("res://stage", "裁缝_凹凸"))
	m.set_shader_parameter("steel", steel)
	m.set_shader_parameter("water", walk.stage.info.get("water", -1000.0))
	o.material_override = m
	walk.stage.mats["裁缝%d" % mats.size()] = m            # 雾跟着房间一起告诉她
	mats.append(m)
	add_child(o)
	return o


func dress(body: int) -> void:
	for m in mats:
		m.set_shader_parameter("body", body)


func live(dt: float) -> void:
	_t += dt
	var n := int(_info["frames"])
	var x := fmod(_t * float(_info["fps"]), n)
	var i := int(x)
	var bones := int(_info["bones"])
	for b in bones + 2:
		var p := _spot(i, b)
		var q := _spot((i + 1) % n, b)
		var turn := Basis((p[1] as Quaternion).slerp(q[1], x - i))
		var at := (p[0] as Vector3).lerp(q[0], x - i)
		if b < bones:
			RenderingServer.skeleton_bone_set_transform(_bones, b, Transform3D(turn, at - turn * (_rest[b] as Vector3)))
		else:
			_blades[b - bones].transform = Transform3D(turn.scaled(Vector3.ONE * float(_info["size"][b - bones])), at)


func _spot(frame: int, b: int) -> Array:
	var k := (frame * (int(_info["bones"]) + 2) + b) * 7
	return [Vector3(_rows[k], _rows[k + 1], _rows[k + 2]), Quaternion(_rows[k + 3], _rows[k + 4], _rows[k + 5], _rows[k + 6]).normalized()]


func _exit_tree() -> void:
	if _bones.is_valid():
		RenderingServer.free_rid(_bones)
		_bones = RID()
