extends Node3D
## 读 tools/art/underground 存出来的一间（名字.json + 名字.bin），搭成网格；再加上水、火苗、雾团。
## 光已经算在每个点上，场景里没有灯。

const WATER_LAYER := 1 << 1            ## 水面单独一层，水底下的镜头不看它
const HERO_LAYER := 1 << 2            ## 人也单独一层：磨光的台面只照人，别的倒影是图上画好的
const HAZE := 16            ## 雾里最多同时亮几盏灯，和 shader/common.gdshaderinc 里的 haze 一样

@export_range(0.2, 1.0) var mirror_scale := 0.6            ## 倒影画多细：1 = 和屏幕一样

var info: Dictionary
var mats: Dictionary = {}
var lake: ShaderMaterial
var mist: Array = []            ## 每团雾：材质、在哪、原来多浓
var rigs: Dictionary = {}            ## 能动的件：名字 → 轴心上的那个点，门、裙子、轮子挂在它底下
var cloths: Array = []            ## 真布：一格格存好的，act.gd 说放到第几秒
var dir_ := ""            ## 这一间的文件在哪
var _pics: Dictionary = {}
var _mirror: SubViewport
var _below: Camera3D


func open(dir: String, room: String) -> void:
	dir_ = dir
	info = JSON.parse_string(FileAccess.get_file_as_string("%s/%s.json" % [dir, room]))
	var bin := FileAccess.open("%s/%s.bin" % [dir, room], FileAccess.READ)
	for name: String in info["mats"]:
		mats[name] = _mat(dir, info["mats"][name])
	for name: String in info.get("rigs", {}):
		rigs[name] = Node3D.new()
		rigs[name].name = name
		add_child(rigs[name])
		pose(name, 0.0)
	for p: Dictionary in info["parts"]:
		var m := MeshInstance3D.new()
		m.name = p["name"]
		m.mesh = _mesh(bin, p)
		m.material_override = mats[p["mat"]]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if info["mats"][p["mat"]]["shader"] in ["dome", "rain"]:            # 天和雨跟着镜头走，别按位置剔掉
			m.extra_cull_margin = 16000.0
		if info.has("mirror") and p["mat"] in info["mirror"]["mats"]:            # 磨光的地面自己不进倒影
			m.layers = WATER_LAYER
		if info.has("mirror") and info["mirror"].get("skip", []).any(func(k: String) -> bool: return p["name"].begins_with(k)):            # 倒影里看不出来的细东西不用照
			m.layers = WATER_LAYER
		(rigs[p["rig"]] if p.has("rig") else self).add_child(m, true)
	if FileAccess.file_exists("%s/%s_真布.json" % [dir, room]) and not OS.get_cmdline_user_args().has("--old"):
		_cloths(dir, room)
	if info.has("lake"):
		_water(dir, info["lake"])
	if info.has("mirror"):
		lake = mats[info["mirror"]["mats"][0]]
		mirror_scale = info["mirror"].get("scale", 0.4)
		_reflect(false)
		for name: String in info["mirror"]["mats"]:
			mats[name].set_shader_parameter("mirror", _mirror.get_texture())
	for k: String in info.get("all", {}):            # 每样材质都要的：太阳、花窗的影子、四周一圈
		set_all(k, _value(dir, info["all"][k]))
	if info.has("flames"):
		_flames(info["flames"])
	for c: Dictionary in info.get("clouds", []):
		_cloud(dir, c)
	air(info.get("fog", {}))


func _mesh(bin: FileAccess, p: Dictionary) -> ArrayMesh:
	var get_ := func(k: String) -> PackedByteArray:
		bin.seek(int(p[k][0]))
		return bin.get_buffer(int(p[k][1]))
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = _vec3(get_.call("v"))
	a[Mesh.ARRAY_NORMAL] = _vec3(get_.call("nrm"))
	var c: PackedByteArray = get_.call("col")
	var col := PackedColorArray()
	col.resize(int(p["n"]))
	for i in col.size():
		col[i] = Color8(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
	a[Mesh.ARRAY_COLOR] = col
	a[Mesh.ARRAY_CUSTOM0] = (get_.call("a") as PackedByteArray).to_float32_array()        # 四个字节挤成一个数，着色器里再拆
	a[Mesh.ARRAY_CUSTOM1] = (get_.call("b") as PackedByteArray).to_float32_array()
	a[Mesh.ARRAY_INDEX] = (get_.call("idx") as PackedByteArray).to_int32_array()
	if p.has("uv"):
		a[Mesh.ARRAY_TEX_UV] = _vec2(get_.call("uv"))
	if p.has("uv2"):
		a[Mesh.ARRAY_TEX_UV2] = _vec2(get_.call("uv2"))
	var kinds := Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
	if p.has("c2"):            # 幕布：拉上以后每个点在哪、照到多少光
		a[Mesh.ARRAY_CUSTOM2] = (get_.call("c2") as PackedByteArray).to_float32_array()
		a[Mesh.ARRAY_CUSTOM3] = (get_.call("c3") as PackedByteArray).to_float32_array()
		kinds |= Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT | Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, kinds)
	return m


## 真布：每一格的样子和颜色各一张图。原来照图投上去的那几件收起来
func _cloths(dir: String, room: String) -> void:
	var bin := FileAccess.open("%s/%s_真布.bin" % [dir, room], FileAccess.READ)
	var get_ := func(r: Array) -> PackedByteArray:
		bin.seek(int(r[0]))
		return bin.get_buffer(int(r[1]))
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("%s/%s_真布.json" % [dir, room]))
	var lines := Image.create_from_data(int(all["crease"][2]), int(all["crease"][3]), false, Image.FORMAT_L8, get_.call(all["crease"]))
	lines.generate_mipmaps()
	var crease := ImageTexture.create_from_image(lines)
	for c: Dictionary in all["cloths"]:
		for n: Node in find_children("*", "MeshInstance3D", true, false):
			for old: String in c["instead"]:
				if n.name.begins_with(old):
					n.visible = false
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		var v := PackedVector3Array()
		v.resize(int(c["n"]))
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_TEX_UV] = _vec2(get_.call(c["uv"]))
		a[Mesh.ARRAY_TEX_UV2] = _vec2(get_.call(c["on"]))
		a[Mesh.ARRAY_INDEX] = (get_.call(c["idx"]) as PackedByteArray).to_int32_array()
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var mid := Vector3(c["mid"][0], c["mid"][1], c["mid"][2]) if c["rig"] == "" else Vector3.ZERO
		var lo := Vector3(c["box"][0][0], c["box"][0][1], c["box"][0][2])
		mesh.custom_aabb = AABB(mid + lo, Vector3(c["box"][1][0], c["box"][1][1], c["box"][1][2]) - lo).grow(0.3)
		var high := int(c["rows"]) * int(c["keys"])
		var pose_ := ImageTexture.create_from_image(Image.create_from_data(int(c["wide"]), high, false, Image.FORMAT_RGBAH, get_.call(c["pose"])))
		var light := ImageTexture.create_from_image(Image.create_from_data(int(c["wide"]), high, false, Image.FORMAT_RGBA8, get_.call(c["light"])))
		for side: float in ([1.0, -1.0] if c.get("both", false) else [1.0]):            # 幕两边一样，左边照镜子
			var name_: String = "真布_%s%s" % [c["name"], "" if side > 0.0 else "_镜"]
			var both := []            # 实的一片，撕口的软边另画一遍
			for shader: String in ["real", "real_edge"]:
				var m := ShaderMaterial.new()
				m.shader = load("res://shader/%s.gdshader" % shader)
				for k: String in ["wide", "rows", "top", "hem", "sway", "fine"]:
					if c.has(k):
						m.set_shader_parameter(k, int(c[k]) if k in ["wide", "rows"] else c[k])
				m.set_shader_parameter("mid", mid)
				m.set_shader_parameter("pose", pose_)
				m.set_shader_parameter("light", light)
				m.set_shader_parameter("crease", crease)
				mats[name_ + ("" if both.is_empty() else "_边")] = m
				both.append(m)
			both[0].next_pass = both[1]
			var n := MeshInstance3D.new()
			n.name = name_
			n.mesh = mesh
			n.material_override = both[0]
			n.scale.x = side
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			(rigs[c["rig"]] if c["rig"] != "" else self).add_child(n)
			var d := c.duplicate()
			d["mats"] = both
			if c.has("under"):
				d["mats"].append(_under(c["under"], get_.call(c["under"]), side))
			d["late"] = 0.0 if side > 0.0 else 0.16            # 左边晚一点点，两边才不像一个模子
			cloths.append(d)
			play(d, c["clips"].keys()[0], 0.0)


## 幕落在台面上的影子：贴着台面的一片，只压暗。to：存在哪、图多宽多高、从哪儿起、几列几行、一格几米
func _under(to: Array, raw: PackedByteArray, side: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shader/under.gdshader")
	m.set_shader_parameter("shade", ImageTexture.create_from_image(Image.create_from_data(int(to[2]), int(to[3]), false, Image.FORMAT_L8, raw)))
	m.set_shader_parameter("cells", Vector2(to[6], to[7]))
	m.set_shader_parameter("sheets", Vector2(to[2] / to[6], to[3] / to[7]))
	var size := Vector2(to[6], to[7]) * float(to[8])
	var q := ArrayMesh.new()
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var x := [float(to[4]) * side, (float(to[4]) + size.x) * side]
	var z := [-float(to[5]), -float(to[5]) - size.y]            # 纵深往里是负的
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(x[0], 0.008, z[0]), Vector3(x[1], 0.008, z[0]), Vector3(x[0], 0.008, z[1]), Vector3(x[1], 0.008, z[1])])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 1, 3, 2])
	q.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var n := MeshInstance3D.new()
	n.mesh = q
	n.material_override = m
	n.layers = WATER_LAYER
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	return m


## 一块真布放到哪一段的第几秒。loop：这一段首尾接着转圈放
func play(c: Dictionary, clip: String, sec: float, loop := false) -> void:
	var a := int(c["clips"][clip][0])
	var b := int(c["clips"][clip][1])
	var u: float = sec * float(c["fps"])
	u = fposmod(u, float(b - a)) if loop else clampf(u, 0.0, float(b - a) - 0.0001)
	var k := a + int(u)
	var last := int(c["keys"]) - 1
	var at := func(i: int) -> int:
		if loop:
			return a + posmod(i - a, b - a)
		return clampi(i, a, b)
	for m: ShaderMaterial in c["mats"]:
		m.set_shader_parameter("keys", Vector4i(at.call(k - 1), mini(k, last), at.call(k + 1), at.call(k + 2)))
		m.set_shader_parameter("part", u - floorf(u))


## 一段有几秒
func long(c: Dictionary, clip: String) -> float:
	return (float(c["clips"][clip][1]) - float(c["clips"][clip][0])) / float(c["fps"])


## 动一件：绕自己的轴转多少（弧度），往上升几米，再往哪边歪一点（吊着的东西晃）
func pose(name: String, turn: float, rise := 0.0, lean := Vector2.ZERO) -> void:
	var r: Dictionary = info["rigs"][name]
	var axis := Vector3(r["axis"][0], r["axis"][1], r["axis"][2])
	var b := Basis(axis, turn)
	if lean != Vector2.ZERO:
		b = Basis(Vector3.RIGHT, lean.y) * Basis(Vector3.BACK, lean.x) * b
	rigs[name].transform = Transform3D(b, Vector3(r["at"][0], r["at"][1] + rise, r["at"][2]))


func _vec2(b: PackedByteArray) -> PackedVector2Array:
	var f := b.to_float32_array()
	var o := PackedVector2Array()
	o.resize(f.size() / 2)
	for i in o.size():
		o[i] = Vector2(f[i * 2], f[i * 2 + 1])
	return o


func _vec3(b: PackedByteArray) -> PackedVector3Array:
	return b.to_vector3_array()


## json 里的一项材质 → 着色器和参数。三个数当颜色或向量，字符串当贴图名
func _mat(dir: String, d: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shader/%s.gdshader" % d["shader"])
	m.set_shader_parameter("range", info["range"])
	m.set_shader_parameter("water", info.get("water", -1000.0))
	for k: String in d:
		if k == "order":            # 半透明的几层叠着画：大的后画
			m.render_priority = int(d[k])
		elif k != "shader":
			m.set_shader_parameter(k, _value(dir, d[k]))
	return m


func _value(dir: String, v: Variant) -> Variant:
	if v is String:            # 几样材质用同一张图，只读一次
		if not _pics.has(v):
			_pics[v] = picture(dir, v)
		return _pics[v]
	if v is Array and not (v as Array).is_empty() and v[0] is Array:            # 一串数：着色器里的数组
		return PackedVector4Array((v as Array).map(func(q: Array) -> Vector4: return _value(dir, q))) if v[0].size() == 4 else PackedVector3Array((v as Array).map(func(q: Array) -> Vector3: return _value(dir, q)))
	if v is Array:
		match (v as Array).size():
			2: return Vector2(v[0], v[1])
			3: return Vector3(v[0], v[1], v[2])
			4: return Vector4(v[0], v[1], v[2], v[3])
	return v


## 贴图：导入过的先用导入过的，没有就直接读 png（打成 pck 以后也读得到）
static func picture(dir: String, name: String) -> Texture2D:
	var path := "%s/%s.png" % [dir, name]
	if ResourceLoader.exists(path):
		return load(path)
	var im := Image.new()
	im.load_png_from_buffer(FileAccess.get_file_as_bytes(path))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


## 换雾：每样材质都要告诉一遍。键见 shader/common.gdshaderinc 的 fog_…、pool…、haze_wide、haze_far
func air(f: Dictionary) -> void:
	for m: ShaderMaterial in mats.values():
		for k: String in f:
			m.set_shader_parameter(k if k in ["pool", "pool_col", "dim", "haze_wide", "haze_far"] else "fog_" + k, _value("", f[k]))


## 灯边上的雾：每帧挑离镜头近的十六盏告诉每样材质。快排到末尾的先淡下去，换灯的时候才不会一跳。haze_walk 那几处只在人走起来的时候有
var walk := 0.0            ## 0 是开头那张图，1 是跟着人走
func glow(eye: Vector3, ahead: Vector3) -> void:
	var pick := []
	_near(pick, info.get("haze", []), eye, ahead, 1.0, 0.004, false)
	if walk > 0.0:
		_near(pick, info.get("haze_walk", []), eye, ahead, walk, 0.02, true) # 路边垫的那排薄雾只挑人跟前的几处
	if pick.is_empty():
		return
	pick.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var last: float = pick[HAZE][0] if pick.size() > HAZE else 0.0
	var o := PackedVector4Array()
	o.resize(HAZE)
	for i in mini(HAZE, pick.size()):
		var at: Vector3 = pick[i][1]
		var w: float = pick[i][2] * (smoothstep(1.0, 1.5, pick[i][0] / last) if last > 0.0 else 1.0)
		o[i] = Vector4(at.x, at.y, at.z, -1.0 - absf(w) if pick[i][3] else w) # 比 -1 还小的，着色器认作贴着路的薄雾
	set_all("haze", o)
	set_all("haze_on", 1.0)


func _near(pick: Array, lamps: Array, eye: Vector3, ahead: Vector3, full: float, fade: float, low: bool) -> void:
	for q: Array in lamps:
		var at := Vector3(q[0], q[1], q[2])
		var d := at - eye
		var w: float = q[3] * full * smoothstep(-9.0, -2.0, d.dot(ahead))
		if q.size() > 4: # 第五个数：停在图上那个镜头的时候只亮几成
			w *= lerpf(q[4], 1.0, walk)
		if absf(w) > 0.0:
			pick.append([absf(w) / (1.0 + d.length_squared() * fade), at, w, low])


func set_all(key: String, v: Variant) -> void:
	for m: ShaderMaterial in mats.values():
		m.set_shader_parameter(key, v)


## 立体的主角身上的料子也算一份：雾、灯边的亮跟着一起换
func with_man(man: Node3D) -> void:
	for i in (man.mat as Array).size():
		mats["人%d" % i] = man.mat[i]
	for k: String in info.get("all", {}):
		man.set_all(k, _value(dir_, info["all"][k]))
	air(info.get("fog", {}))


# ---------------- 火苗：一次画完 ----------------

func _flames(L: Array) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2(1, 1)
	mm.mesh = q
	mm.instance_count = L.size()
	for i in L.size():
		var f: Array = L[i]
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * f[3]), Vector3(f[0], f[1], f[2])))
		mm.set_instance_custom_data(i, Color(fmod(i * 0.618, 1.0), f[3], f[4] if f.size() > 4 else 0.0, 0))
	var n := MultiMeshInstance3D.new()
	n.name = "火苗"
	n.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shader/flame.gdshader")
	for k: String in info.get("flame", {}):
		m.set_shader_parameter(k, _value("", info["flame"][k]))
	mats["火苗"] = m
	n.material_override = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.extra_cull_margin = 4.0
	add_child(n)


# ---------------- 一团雾：总朝着镜头的一片 ----------------

func _cloud(dir: String, c: Dictionary) -> void:
	var n := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(c["size"][0], c["size"][1])
	n.mesh = q
	n.name = "雾团"
	n.position = Vector3(c["at"][0], c["at"][1], c["at"][2])
	var d: Dictionary = c["mat"].duplicate()
	d["shader"] = d.get("shader", "cloud")
	var m := _mat(dir, d)
	mats["雾团%d" % mats.size()] = m
	mist.append([m, n.position, float(d["thick"])])
	n.material_override = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.extra_cull_margin = 8.0
	add_child(n, true)


## 飘在镜头和人当中的雾团让开，不然黑的人蒙上一层灰。far：人离镜头多远；k：0 是图上那个镜头，不动它
func part(eye: Vector3, ahead: Vector3, far: float, k: float) -> void:
	for c: Array in mist:
		var d: float = ((c[1] as Vector3) - eye).dot(ahead)
		(c[0] as ShaderMaterial).set_shader_parameter("thick", c[2] * lerpf(1.0, smoothstep(far - 4.0, far, d), k))


# ---------------- 水 ----------------

func _water(dir: String, d: Dictionary) -> void:
	var p := PlaneMesh.new()
	p.size = Vector2(d["size"][0], d["size"][1])
	var n := MeshInstance3D.new()
	n.name = "水"
	n.mesh = p
	n.position = Vector3(d["at"][0], d["at"][1], d["at"][2])
	n.layers = WATER_LAYER
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lake = _mat(dir, d["mat"])
	mats["水"] = lake
	n.material_override = lake
	add_child(n)
	if not d.get("mirror", false):            # true：什么都照；"人"：只照人
		return
	_reflect(d["mirror"] is String)
	lake.set_shader_parameter("mirror", _mirror.get_texture())


func _reflect(only_hero: bool) -> void:
	_mirror = SubViewport.new()
	_mirror.name = "倒影"
	_mirror.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_mirror)
	_below = Camera3D.new()
	_below.projection = Camera3D.PROJECTION_FRUSTUM
	_below.keep_aspect = Camera3D.KEEP_WIDTH
	_below.cull_mask = 0xFFFFF & ~WATER_LAYER
	if only_hero:
		_below.cull_mask = HERO_LAYER
		_mirror.transparent_bg = true
	_mirror.add_child(_below)


## 看不见地面的时候倒影不用画。k：0 关、1 开，当中慢慢淡
func mirror_fade(k: float) -> void:
	if _mirror == null or not info.has("mirror"):
		return
	_mirror.render_target_update_mode = SubViewport.UPDATE_ALWAYS if k > 0.0 else SubViewport.UPDATE_DISABLED
	set_all("mirror_on", k)


## 有两层路的房间：倒影一回只照一层。上了台阶就换成照上头那层
func mirror_level(y: float) -> void:
	if absf(float(info.get("water", 0.0)) - y) > 0.001:
		info["water"] = y
		set_all("water", y)


## 倒影镜头跟着主镜头翻到水底下。每帧叫一次；lens 是焦距 ÷ 画面宽
func reflect_from(cam: Camera3D, lens: float, aspect: float) -> void:
	if _below == null:
		return
	var level: float = info.get("water", 0.0)
	var wide := int(get_viewport().get_visible_rect().size.x * mirror_scale)
	_mirror.size = Vector2i(wide, int(wide * aspect))
	_below.near = cam.near
	_below.far = cam.far
	_below.size = cam.near / lens
	_below.frustum_offset = cam.frustum_offset * Vector2(1, -1)
	var at := cam.global_position
	at.y = 2.0 * level - at.y
	var ahead := -cam.global_basis.z * Vector3(1, -1, 1)
	_below.look_at_from_position(at, at + ahead, cam.global_basis.y * Vector3(-1, 1, -1))
	var h := cam.near / lens * 0.5
	var o := _below.frustum_offset
	var proj := Projection.create_frustum(-h + o.x, h + o.x, -h * aspect + o.y, h * aspect + o.y, cam.near, cam.far)
	var flip := proj * Projection(_below.global_transform.affine_inverse())
	if info.has("mirror"):
		for name: String in info["mirror"]["mats"]:
			mats[name].set_shader_parameter("mirror_view", flip)
	else:
		lake.set_shader_parameter("mirror_view", flip)


# ---------------- 光刀里人的影子 ----------------
# 光刀的图是离线烤的，里头没有人。所以每帧从光那边给人拍一张小剪影，墙、地、雨、光柱都拿它查一下，人走进光里影子就切在后头。

const CAST := 2.9            ## 剪影盖住几米见方
var _casts: Array = []            ## 一束光一份：哪一束、画布、镜头


func cast_ready() -> void:
	for k: String in ["a", "b"]:
		if not info.get("all", {}).has("blade_%s" % k):
			continue
		var v := SubViewport.new()
		v.name = "人影_%s" % k
		v.size = Vector2i(448, 448)
		v.transparent_bg = true
		v.msaa_3d = Viewport.MSAA_4X
		add_child(v)
		var c := Camera3D.new()
		c.projection = Camera3D.PROJECTION_ORTHOGONAL
		c.size = CAST
		c.near = 0.1
		c.far = 12.0
		c.cull_mask = HERO_LAYER
		v.add_child(c)
		_casts.append([k, v, c])
		for name: String in mats:            # 人自己身上不查，不然自己挡自己
			if not name.begins_with("人"):
				mats[name].set_shader_parameter("blade_%s_man" % k, v.get_texture())


## 每帧叫一次。人不在这束光的地界里就不拍
func cast_from(hero: Node3D) -> void:
	for q: Array in _casts:
		var k: String = q[0]
		var a: Dictionary = info["all"]
		var feet := hero.global_position
		var mid := feet + Vector3(0, 0.95, 0)
		var into := func(row: Array) -> float: return row[0] * mid.x + row[1] * mid.y + row[2] * mid.z + row[3]
		var x_: float = into.call(a["blade_%s_x" % k])
		var y_: float = into.call(a["blade_%s_y" % k])
		var on: bool = hero.is_visible_in_tree() and minf(x_, y_) > -0.1 and maxf(x_, y_) < 1.1
		(q[1] as SubViewport).render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
		var rows := [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
		if on:
			var to := Vector3(a["blade_%s_to" % k][0], a["blade_%s_to" % k][1], a["blade_%s_to" % k][2])
			var c: Camera3D = q[2]
			c.look_at_from_position(mid + to * 6.0, mid)
			var r := c.global_basis.x / CAST
			var u := -c.global_basis.y / CAST
			rows = [Vector4(r.x, r.y, r.z, 0.5 - r.dot(mid)), Vector4(u.x, u.y, u.z, 0.5 - u.dot(mid)), Vector4(-to.x, -to.y, -to.z, to.dot(feet) - 0.02)]
		for name: String in mats:
			if not name.begins_with("人"):
				for i in 3:
					mats[name].set_shader_parameter("blade_%s_man_%s" % [k, "xyz"[i]], rows[i])
