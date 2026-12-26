extends Node3D
## 立体的主角：骨头照新工程里跑、走、站三段动作摆，场地里的灯现照在他身上。
## 灯和四面的光是算好存在房间 json 的 man 里的：每半米一格，哪几盏灯照得到他的腿、腰、头，六个方向各有多亮。

const LAMPS := 8            ## 身上同时算几盏灯，和 shader/man.gdshader 里的 lamp 一样
const STRIDE := {"run": 2.6, "walk": 1.75}            ## 一个来回跨几米

var mat: Array[ShaderMaterial] = []
var _sk: Skeleton3D
var _hands: MeshInstance3D
var _d: PackedFloat32Array
var _floats := 0
var _clips: Dictionary
var _bone: PackedInt32Array = []            ## 数据里第几根 → 骨架里第几根
var _lit: Dictionary            ## 这一间的灯和四面的光
var near := 0.0            ## 离灯多近：0 是远得冷下来，1 是就在灯边


func _init(dir: String, layers: int) -> void:
	var t: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("%s/人模.json" % dir))
	var bin := FileAccess.get_file_as_bytes("%s/人模.bin" % dir)
	var part := func(r: Array) -> PackedByteArray: return bin.slice(int(r[0]), int(r[0]) + int(r[1]))
	_sk = Skeleton3D.new()
	add_child(_sk)
	var names: Array = t["bones"]
	for i in names.size():
		_sk.add_bone(names[i])
	var skin := Skin.new()
	for i in names.size():
		_sk.set_bone_parent(i, int(t["parent"][i]))
		_sk.set_bone_rest(i, _xf(t["rest"][i]))
		skin.add_bind(i, _xf(t["bind"][i]))
	_sk.reset_bone_poses()
	for n: String in t["order"]:
		_bone.append(_sk.find_bone(n))
	_floats = int(t["floats"])
	_clips = t["clips"]
	_d = (part.call(t["poses"]) as PackedByteArray).to_float32_array()
	var all := {}
	for p: Dictionary in t["parts"]:
		if not all.has(p["mesh"]):
			all[p["mesh"]] = ArrayMesh.new()
			for k in (p["morph"] as Array).size():
				(all[p["mesh"]] as ArrayMesh).add_blend_shape("拳%d" % k)
			(all[p["mesh"]] as ArrayMesh).blend_shape_mode = Mesh.BLEND_SHAPE_MODE_RELATIVE
		var m: ArrayMesh = all[p["mesh"]]
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = (part.call(p["v"]) as PackedByteArray).to_vector3_array()
		a[Mesh.ARRAY_NORMAL] = (part.call(p["nrm"]) as PackedByteArray).to_vector3_array()
		a[Mesh.ARRAY_BONES] = (part.call(p["bone"]) as PackedByteArray).to_int32_array()
		a[Mesh.ARRAY_WEIGHTS] = (part.call(p["weight"]) as PackedByteArray).to_float32_array()
		a[Mesh.ARRAY_CUSTOM0] = (part.call(p["rest"]) as PackedByteArray).to_float32_array()
		a[Mesh.ARRAY_INDEX] = (part.call(p["idx"]) as PackedByteArray).to_int32_array()
		var morph := []
		for r: Array in p["morph"]:
			var b := []
			b.resize(3)
			b[0] = (part.call(r) as PackedByteArray).to_vector3_array()
			var none := PackedVector3Array()
			none.resize(int(p["n"]))
			b[1] = none
			morph.append(b)
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, morph, {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		var s := ShaderMaterial.new()
		s.shader = load("res://shader/man.gdshader")
		s.set_shader_parameter("kind", int(p["kind"]))
		m.surface_set_material(m.get_surface_count() - 1, s)
		mat.append(s)
	for n: String in all:
		var x := MeshInstance3D.new()
		x.name = n
		x.mesh = all[n]
		x.skin = skin
		_sk.add_child(x)
		x.skeleton = NodePath("..")
		x.layers = layers
		x.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		x.custom_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 4, 6))
		if x.get_blend_shape_count() > 0:
			_hands = x
	pose("run", 0.0)


func _xf(a: Array) -> Transform3D:            # 四乘四的表，一行一行存的
	return Transform3D(Basis(Vector3(a[0], a[4], a[8]), Vector3(a[1], a[5], a[9]), Vector3(a[2], a[6], a[10])), Vector3(a[3], a[7], a[11]))


## 这一间的灯。info 是房间 json 里的 man
func room(info: Dictionary) -> void:
	_lit = info
	for k: String in info.get("mat", {}):
		var v: Variant = info["mat"][k]
		for m in mat:
			m.set_shader_parameter(k, Vector3(v[0], v[1], v[2]) if v is Array and v.size() == 3 else v)


func set_all(k: String, v: Variant) -> void:
	for m in mat:
		m.set_shader_parameter(k, v)


## 摆成一段动作的第几成（0 到 1 是一个来回），两格当中揉着过
func pose(clip: String, u: float) -> void:
	var at := int(_clips[clip][0])
	var n := int(_clips[clip][1])
	var x := fposmod(u, 1.0) * n
	var a := (at + int(x) % n) * _floats
	var b := (at + (int(x) + 1) % n) * _floats
	var k := x - floorf(x)
	for i in _bone.size():
		var p := a + i * 7
		var q := b + i * 7
		_sk.set_bone_pose_position(_bone[i], Vector3(_d[p], _d[p + 1], _d[p + 2]).lerp(Vector3(_d[q], _d[q + 1], _d[q + 2]), k))
		_sk.set_bone_pose_rotation(_bone[i], Quaternion(_d[p + 3], _d[p + 4], _d[p + 5], _d[p + 6]).slerp(Quaternion(_d[q + 3], _d[q + 4], _d[q + 5], _d[q + 6]), k))
	if _hands:
		_hands.set_blend_shape_value(0, _d[a + _floats - 2])
		_hands.set_blend_shape_value(1, _d[a + _floats - 1])


## 走到第 went 米：挑照得最亮的几盏灯，换上这儿四面的光
func light(went: float) -> void:
	if _lit.is_empty():
		return
	var amb: Array = _lit["amb"]
	var x := clampf(went / float(_lit["step"]), 0.0, amb.size() - 1.001)
	var i := int(x)
	var k := x - i
	var c := PackedVector3Array()
	for j in 6:
		c.append(Vector3(amb[i][j * 3], amb[i][j * 3 + 1], amb[i][j * 3 + 2]).lerp(Vector3(amb[i + 1][j * 3], amb[i + 1][j * 3 + 1], amb[i + 1][j * 3 + 2]), k))
	set_all("amb", c)
	var pick := []
	var sum := 0.0
	for q: Dictionary in _lit["lamps"]:            # at 在哪，w 多亮，from 从第几格起照得到，see 每格三个数：腿、腰、头各露出几成
		var see: Array = q["see"]
		var j := i - int(q["from"])
		if j < -1 or j * 3 >= see.size():
			continue
		var v := Vector3.ZERO
		if j >= 0:
			v += Vector3(see[j * 3], see[j * 3 + 1], see[j * 3 + 2]) * (1.0 - k)
		if (j + 1) * 3 < see.size():
			v += Vector3(see[j * 3 + 3], see[j * 3 + 4], see[j * 3 + 5]) * k
		var at := Vector3(q["at"][0], q["at"][1], q["at"][2])
		var d2 := (at - global_position - Vector3(0, 0.95, 0)).length_squared()
		var e: float = float(q["w"]) * (v.x + v.y + v.z) / 3.0 / (d2 + 0.3)
		sum += e
		if e > 0.002:
			pick.append([e, at, v, float(q["w"]), float(q.get("cold", 0.0))])
	pick.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var last: float = pick[LAMPS][0] if pick.size() > LAMPS else 0.0
	var lamp := PackedVector4Array()
	var see3 := PackedVector4Array()
	lamp.resize(LAMPS)
	see3.resize(LAMPS)
	for j in mini(LAMPS, pick.size()):
		var f: float = smoothstep(1.0, 1.4, pick[j][0] / last) if last > 0.0 else 1.0            # 排到末尾的先淡下去，换灯的时候不跳
		lamp[j] = Vector4(pick[j][1].x, pick[j][1].y, pick[j][1].z, pick[j][3] * f)
		see3[j] = Vector4(pick[j][2].x, pick[j][2].y, pick[j][2].z, pick[j][4])
	set_all("lamp", lamp)
	set_all("see", see3)
	set_all("feet", global_position)
	near = 1.0 - exp(-sum * float(_lit.get("near", 3.0)))
	set_all("near", near)
