class_name Foe
extends Node3D
## 濡墨鹤：在路上来回踱步，主角走近了转过来看他，停一停，点一下墨。只演不打，不会伤人。
## 动作是 ruomohe/clips.py 那几段，由 tools/art/blender/knobs/crane.py 存成一张图。

const ASIDE := 0.55            ## 站在路当中往里多少米，主角从它前头过去
const ROAM := 3.0            ## 来回走几米
const SEE := 7.0            ## 几米以内看得见主角
const REACH := 3.4            ## 几米以内点墨

static var _mesh: ArrayMesh
static var _pose: ImageTexture
static var _info: Dictionary

var mat: ShaderMaterial
var walk: Walk
var home := 0.0
var at := 0.0            ## 在第几米
var dir := -1.0            ## 脸朝路的哪一头
var clip := "idle"
var t := 0.0
var rest := 1.0            ## 还要站几秒


static func _load() -> void:
	if _mesh:
		return
	_info = JSON.parse_string(FileAccess.get_file_as_string("res://stage/鹤.json"))
	var f := FileAccess.open("res://stage/鹤.bin", FileAccess.READ)
	var n := int(_info["points"])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = f.get_buffer(n * 12).to_vector3_array()
	var kind := f.get_buffer(n * 4).to_float32_array()
	var uv := PackedVector2Array()
	uv.resize(n)
	for i in n:
		uv[i] = Vector2(kind[i], 0)
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = f.get_buffer(int(_info["index"]) * 4).to_int32_array()
	_mesh = ArrayMesh.new()
	_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var w := int(_info["wide"])
	var h := int(_info["tall"])
	_pose = ImageTexture.create_from_image(Image.create_from_data(w, h, false, Image.FORMAT_RGBAH, f.get_buffer(w * h * 8)))


func setup(owner_: Walk, metre: float) -> void:
	_load()
	walk = owner_
	home = metre
	at = metre
	var m := MeshInstance3D.new()
	m.mesh = _mesh
	m.layers = 1 | Walk.Stage.HERO_LAYER
	m.extra_cull_margin = 3.0
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mat = Walk._shader("crane", -92)
	mat.set_shader_parameter("pose", _pose)
	mat.set_shader_parameter("wide", int(_info["wide"]))
	mat.set_shader_parameter("rows", int(_info["rows"]))
	mat.set_shader_parameter("water", walk.stage.info.get("water", -1000.0))
	m.material_override = mat
	add_child(m)
	walk.stage.mats["鹤%d" % walk.foes.size()] = mat            # 雾、灯边上的雾，跟着房间一起告诉它
	_put()


func _play(name: String) -> void:
	clip = name
	t = 0.0


func live(dt: float) -> void:
	t += dt
	var c: Dictionary = _info["clips"][clip]
	var len_: float = c["count"] / float(_info["fps"])
	var gap := walk.went - at
	var ahead := signf(gap) if gap != 0.0 else dir
	match clip:
		"walk":
			at += dir * dt * -float(c["move"]) / len_
			if absf(at - home) > ROAM and signf(at - home) == dir or absf(gap) < SEE:
				rest = 0.8
				_play("idle")
		"idle":
			rest -= dt
			if rest <= 0.0:
				if absf(gap) < SEE:
					if ahead != dir:
						_play("turn")
					elif absf(gap) < REACH:
						_play("dianmo")
				elif absf(at - home) > ROAM and signf(at - home) == dir:
					_play("turn")
				else:
					_play("walk")
		"turn":
			if t >= len_:
				dir = -dir
				rest = 0.5
				_play("idle")
		"dianmo":
			if t >= len_:
				rest = 1.6
				_play("idle")
	_put()


func _put() -> void:
	var c: Dictionary = _info["clips"][clip]
	var n := int(c["count"])
	var x := t * float(_info["fps"])
	x = fmod(x, n) if c["loop"] else minf(x, n - 1.001)
	var i := int(x)
	var j := (i + 1) % n if c["loop"] else mini(i + 1, n - 1)
	var first := int(c["first"])
	mat.set_shader_parameter("frame", Vector2(first + i, first + j))
	var k := x - i
	if c["loop"] and clip == "walk" and j == 0:            # 走一圈回头那一格，身子已经挪出去一圈了，别往回接
		k = 0.0
	mat.set_shader_parameter("between", k)
	var u := at
	if clip == "walk":            # 图里那一圈自己带着往前走，扣掉
		u -= dir * -float(c["move"]) * fmod(t * float(_info["fps"]), n) / n
	var run := walk.along(u) * Vector3(1, 0, 1)
	var x_axis := -run.normalized() * dir            # 模型脸朝 -X
	basis = Basis(x_axis, Vector3.UP, x_axis.cross(Vector3.UP))
	var back := walk.on(walk.look, u) * Vector3(1, 0, 1)
	position = walk.on(walk.foot, u) + back.normalized() * ASIDE
	var l := walk.lamp_at(position + Vector3(0, 1.8, 0))
	mat.set_shader_parameter("lamp_dir", l[0])
	mat.set_shader_parameter("lamp_col", l[1])
