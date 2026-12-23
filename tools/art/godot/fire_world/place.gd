class_name FirePlace
extends Node3D
## 入火世界的一处。照 场景.json 装上模型、贴图、着色器。光都画在图里了，场景里一盏灯都没有。

var spec := {}
var dir := ""
var cam: Camera3D
var _mats: Dictionary[String, ShaderMaterial] = {}
var _tex := {}


## d 里要有 场景.json、模型、贴图。raw：不经过导入，直接读文件（出图试看时用）。
func open(d: String, raw := true) -> void:
	dir = d
	spec = JSON.parse_string(FileAccess.get_file_as_string(d + "/场景.json"))
	for n: String in spec["materials"]:
		var m: Dictionary = spec["materials"][n]
		var s := ShaderMaterial.new()
		s.shader = load("%s/shade/%s.gdshader" % [(get_script() as Script).resource_path.get_base_dir(), m["shader"]])
		for k: String in m.get("tex", {}):
			s.set_shader_parameter(k, _image(m["tex"][k], raw))
		for q: Dictionary in [spec.get("air", {}), m.get("set", {})]:
			for k: String in q:
				s.set_shader_parameter(k, _v(q[k]))
		s.set_shader_parameter("haze_tex", _image(spec["haze"], raw))
		s.render_priority = int(m.get("order", 0))
		_mats[n] = s
	var kinds := {}
	for f: String in spec["models"]:
		var root: Node = _model(d + "/" + f, raw)
		for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			for i in n.mesh.get_surface_count():
				n.mesh.surface_set_material(i, _mats.get(n.mesh.surface_get_material(i).resource_name))
			kinds[String(n.name)] = [n.mesh, n.transform]
		root.queue_free()
	for p: Dictionary in spec["put"]:        # 每件放哪：{名, at, turn, size, mat}
		var n := MeshInstance3D.new()
		n.name = p["name"]
		n.mesh = kinds[p["name"]][0]
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var at: Array = p.get("at", [0, 0, 0])
		var z: Variant = p.get("size", 1.0)
		var size := Vector3(z[0], z[2], z[1]) if z is Array else Vector3.ONE * float(z)
		n.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(p.get("turn", 0.0))).scaled_local(size), Vector3(at[0], at[2], -at[1])) * (kinds[p["name"]][1] as Transform3D)
		if p.has("mat"):
			n.material_override = _mats[p["mat"]]
		n.extra_cull_margin = 16384.0 if p.get("always", false) else 0.0
		add_child(n)
	if spec.has("sky"):
		var q := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(2, 2)
		q.mesh = quad
		q.material_override = _mats["天"]
		q.extra_cull_margin = 16384.0
		add_child(q)


## 摆镜头：c 是 {f, yh, hc, D}，move 是 (右, 前, 上) 挪几米。画面多大都行，宽照 1344 时的来。
func aim(c: Dictionary, move := Vector3.ZERO) -> void:
	if cam == null:
		cam = Camera3D.new()
		add_child(cam)
	cam.position = Vector3(move.x, float(c["hc"]) + move.z, float(c["D"]) - move.y)
	cam.near = 0.2
	cam.far = 4000.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.size = cam.near * 1344.0 / float(c["f"])
	cam.frustum_offset = Vector2(0, -(384.0 - float(c["yh"])) / float(c["f"]) * cam.near)
	cam.current = true
	cam.force_update_transform()        # 不等下一帧，摆好马上能出图
	var s := get_viewport().get_visible_rect().size
	var k := s.y / s.x * 1344.0 / 768.0        # 画面比 1344×768 高还是矮
	for m: ShaderMaterial in _mats.values():
		m.set_shader_parameter("frame", Vector4(1, 0, k, 0.5 - 0.5 * k))
		m.set_shader_parameter("hy", float(c["yh"]) / 768.0)


func world() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.BLACK
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	return e


func mat(n: String) -> ShaderMaterial:
	return _mats[n]


func _v(a: Variant) -> Variant:
	if a is Array:
		return Vector4(a[0], a[1], a[2], a[3]) if a.size() == 4 else (Vector3(a[0], a[1], a[2]) if a.size() == 3 else Vector2(a[0], a[1]))
	return a


func _image(f: String, raw: bool) -> Texture2D:
	if not raw:
		return load(dir + "/" + f)
	if not _tex.has(f):
		var i := Image.load_from_file(dir + "/" + f)
		i.generate_mipmaps()
		_tex[f] = ImageTexture.create_from_image(i)
	return _tex[f]


func _model(f: String, raw: bool) -> Node:
	if not raw:
		return (load(f) as PackedScene).instantiate()
	var g := GLTFDocument.new()
	var s := GLTFState.new()
	g.append_from_file(f, s)
	return g.generate_scene(s)
