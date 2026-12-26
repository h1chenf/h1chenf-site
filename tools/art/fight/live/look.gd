extends Node3D
## 把新工程里打鹤那间换成画：灰模的房子收起来，换上画好的背景；人和鹤还是游戏里那两副身子、那些动作，只换样子。
## 游戏的打法一行没动，全靠听它的信号：架住了、砍中了、鹤要出手了。用法见 README。
##
##   背景  plate.gdshader  两层画，火照到哪一笔，哪一笔换成有颜色的
##   身子  body.gdshader   一整块墨；鹤边上另长一层细毛，按骨头长在身上
##   火星  burst()         架住那一下：粉笔往外炸、火星飞、人和鹤的影子压在地上
##   甩墨  whip()          砍中：几笔墨顺着刀甩出去，没有颜色

const Fire: GDScript = preload("fire.gd")
const Tell: GDScript = preload("tell.gd")
const Strands: GDScript = preload("strands.gd")
const Ground: GDScript = preload("ground.gd")
const Splash: GDScript = preload("splash.gd")
const Blood: GDScript = preload("blood.gd")

const WIDE: Vector2 = Vector2(3840.0, 2160.0)
const EYE: Vector3 = Vector3(-0.0636770352721214, 3.73723196983337, 29.7292079925537)      ## 画背景那会儿镜头在哪
const TILT: float = 0.055
const FOV: float = 20.0
const FIRE_LIFE: float = 74.0        ## 火星照亮的颜色，多少格退干净
const HOLD: float = 7.0              ## 一出来先满着几格（正好盖住顿的那几格）
const REACH: float = 1.75            ## 火星照多远，米

var m: Node3D
var here: String
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var tex: Dictionary[String, Texture2D] = {}
var shaders: Dictionary[String, Shader] = {}
var maps: Array[ShaderMaterial] = []         # 要跟着镜头对纸的
var papers: Array[ShaderMaterial] = []       # 要知道火在哪儿的那几张画
var lit: Array[ShaderMaterial] = []          # 沾得上火光的
var shade: Array[ShaderMaterial] = []        # 压在地上的影子
var plate: ShaderMaterial
var crane_skin: ShaderMaterial
var hair: ShaderMaterial
var fires: Array[Node3D] = []
var tells: Array[Node3D] = []
var strands: Strands
var ground: Ground
var splash: Splash
var blood: Blood
var _torn: float = 0.0
var _was: Vector2 = Vector2.ZERO             # 鹤的脖子根上一格在哪
var _trail: Vector2 = Vector2.ZERO
var _crane_state: String = ""


func dress(main: Node3D, plates: String) -> void:
	m = main
	here = (get_script() as Script).resource_path.get_base_dir()
	rng.seed = 7
	for n: String in ["静", "色", "序", "丝"]:
		var im: Image = Image.load_from_file("%s/%s.png" % [plates, n])
		im.generate_mipmaps()
		tex[n] = ImageTexture.create_from_image(im)
	_strip_room()
	_backdrop()
	_dress_hero()
	_dress_crane()
	_ink_marks()
	ground = Ground.new(self)
	splash = Splash.new(self)
	strands = Strands.new(m.foes()[0], rng, paint("flat"))
	add_child(ground)
	add_child(splash)
	add_child(strands)
	blood = Blood.new(m)
	m.hud.get_parent().add_child(blood)
	m.hud.modulate.a = 0.0
	m.hero.parried.connect(_clash)
	m.hero.struck.connect(_struck)
	add_to_group("ink")


func shader(name_: String) -> Shader:
	if shaders.has(name_):
		return shaders[name_]
	var s: Shader = Shader.new()
	shaders[name_] = s
	s.code = FileAccess.get_file_as_string("%s/%s.gdshader" % [here, name_])
	for part: String in ["common", "paper"]:
		s.code = s.code.replace("//#include " + part, FileAccess.get_file_as_string("%s/%s.gdshaderinc" % [here, part]))
	return s


func paint(name_: String) -> ShaderMaterial:
	var x: ShaderMaterial = ShaderMaterial.new()
	x.shader = shader(name_)
	for u: Dictionary in x.shader.get_shader_uniform_list():
		match u["name"]:
			"quiet": x.set_shader_parameter("quiet", tex["静"])
			"full": x.set_shader_parameter("full", tex["色"])
			"order": x.set_shader_parameter("order", tex["序"])
			"fibre": x.set_shader_parameter("fibre", tex["丝"])
			"map": maps.append(x)
			"fire": papers.append(x)
	return x


# ---------------- 房间 ----------------

func _strip_room() -> void:
	for x: Node in m.room.find_children("*", "MeshInstance3D", true, false):
		if not _in_foe(x):
			(x as MeshInstance3D).visible = false


func _in_foe(x: Node) -> bool:
	for f: Node in m.foes():
		if f.is_ancestor_of(x):
			return true
	return false


func _backdrop() -> void:
	var q: MeshInstance3D = MeshInstance3D.new()
	var mesh: QuadMesh = QuadMesh.new()
	mesh.size = Vector2.ONE
	q.mesh = mesh
	plate = paint("plate")
	q.material_override = plate
	q.custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
	add_child(q)


## 世界里的点 → 背景那张画上的像素。
func on_plate(p: Vector3) -> Vector2:
	return _project(p, EYE, TILT, FOV)


func _project(p: Vector3, eye: Vector3, tilt: float, fov: float) -> Vector2:
	var d: Vector3 = p - eye
	var deep: float = -d.z * cos(tilt) - d.y * sin(tilt)
	var up: float = d.y * cos(tilt) - d.z * sin(tilt)
	var f: float = WIDE.y * 0.5 / tan(deg_to_rad(fov) * 0.5)
	return Vector2(WIDE.x * 0.5 + f * d.x / deep, WIDE.y * 0.5 - f * up / deep)


## 画跟着打架那个面走：拿脚下左右两点、上下两点，算出屏幕和画怎么对。
func _align() -> void:
	var c: Camera3D = m.cam
	var a: Vector3 = Vector3(c.position.x - 4.0, 0.0, 0.0)
	var b: Vector3 = Vector3(c.position.x + 4.0, 3.0, 0.0)
	var s0: Vector2 = _project(a, c.position, -c.rotation.x, c.fov) / WIDE
	var s1: Vector2 = _project(b, c.position, -c.rotation.x, c.fov) / WIDE
	var p0: Vector2 = on_plate(a) / WIDE
	var p1: Vector2 = on_plate(b) / WIDE
	var k: Vector2 = (p1 - p0) / (s1 - s0)
	var o: Vector2 = p0 - s0 * k
	for x: ShaderMaterial in maps:
		x.set_shader_parameter("map", Vector4(k.x, k.y, o.x, o.y))


# ---------------- 人 ----------------

func _dress_hero() -> void:
	var f: Node3D = m.hero.figure
	for x: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
		x.material_override = null
		for i: int in x.mesh.get_surface_count():
			var what: String = x.mesh.surface_get_material(i).resource_name
			var skin: ShaderMaterial = paint("body")
			skin.set_shader_parameter("ink", Color8(7, 6, 7))
			match what:
				"blade_edge":
					skin.set_shader_parameter("ink", Color8(128, 122, 112))
					skin.set_shader_parameter("near", 1.2)
				"blade", "hilt", "guard":
					skin.set_shader_parameter("take", 0.25)
				"face":
					skin.set_shader_parameter("take", 0.55)
			skin.next_pass = _shade_pass()
			lit.append(skin)
			x.set_surface_override_material(i, skin)


func _shade_pass() -> ShaderMaterial:
	var x: ShaderMaterial = paint("shade")
	shade.append(x)
	return x


# ---------------- 鹤 ----------------

func _dress_crane() -> void:
	var f: Node3D = m.foes()[0].figure
	crane_skin = paint("body")
	crane_skin.set_shader_parameter("ink", Color8(18, 16, 17))
	crane_skin.set_shader_parameter("streaks", 1.0)
	crane_skin.set_shader_parameter("grow", 0.010)
	crane_skin.set_shader_parameter("rough", 0.007)
	crane_skin.set_shader_parameter("near", 0.75)
	crane_skin.set_shader_parameter("take", 0.8)
	crane_skin.next_pass = _shade_pass()
	lit.append(crane_skin)
	hair = paint("hair")
	hair.set_shader_parameter("ink", Color8(18, 16, 17))
	for x: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
		if x.skin == null:
			continue
		var sk: Skeleton3D = x.get_node(x.skeleton)
		x.mesh = _with_grain(x, sk)
		x.material_override = crane_skin
		var h: MeshInstance3D = MeshInstance3D.new()
		h.mesh = _hairs(x, sk, 520)
		h.skin = x.skin
		h.material_override = hair
		h.custom_aabb = x.custom_aabb
		x.get_parent().add_child(h)
		h.skeleton = h.get_path_to(sk)


func _main_bone(x: MeshInstance3D, sk: Skeleton3D, arr: Array, i: int) -> int:
	var b: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var w: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
	var best: int = 0
	for k: int in 4:
		if w[i * 4 + k] > w[i * 4 + best]:
			best = k
	var j: int = b[i * 4 + best]
	var id: int = x.skin.get_bind_bone(j)
	return id if id >= 0 else sk.find_bone(x.skin.get_bind_name(j))


## 每个点朝外是哪边。模型里记的朝向是一面一面的，脖子和嘴上还有朝里的，照它来胖瘦会散架；把挨着的点并到一起重算。
func _outward(v: PackedVector3Array, ix: PackedInt32Array) -> PackedVector3Array:
	var id: Dictionary[Vector3i, int] = {}
	var who: PackedInt32Array = []
	for p: Vector3 in v:
		var k: Vector3i = Vector3i((p * 5000.0).round())
		if not id.has(k):
			id[k] = id.size()
		who.append(id[k])
	var sum: PackedVector3Array = []
	sum.resize(id.size())
	for t: int in ix.size() / 3:
		var a: Vector3 = v[ix[t * 3]]
		var n: Vector3 = (v[ix[t * 3 + 1]] - a).cross(v[ix[t * 3 + 2]] - a)
		for k: int in 3:
			sum[who[ix[t * 3 + k]]] += n
	var out: PackedVector3Array = []
	for i: int in v.size():
		out.append(sum[who[i]].normalized())
	return out


## 每个点记下：横过来多少米、顺着骨头多少米。笔触照这个取，长在身上。
## 一面三个点算同一根骨头的，不共用：不然关节上那几面，三个点各按各的骨头量，笔触会拧成一块。
func _with_grain(x: MeshInstance3D, sk: Skeleton3D) -> ArrayMesh:
	var arr: Array = x.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var ix: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var nr: PackedVector3Array = _outward(v, ix)
	var bo: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var we: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
	var V: PackedVector3Array = []
	var N: PackedVector3Array = []
	var U: PackedVector2Array = []
	var B: PackedInt32Array = []
	var W: PackedFloat32Array = []
	var rest: Dictionary[int, Transform3D] = {}
	for t: int in ix.size() / 3:
		var id: int = _main_bone(x, sk, arr, ix[t * 3])
		if not rest.has(id):
			rest[id] = sk.get_bone_global_rest(id).affine_inverse()
		for k: int in 3:
			var i: int = ix[t * 3 + k]
			var p: Vector3 = rest[id] * v[i]
			V.append(v[i])
			N.append(nr[i])
			U.append(Vector2(p.x + p.z * 0.7 + id * 0.37, p.y + id * 0.71))
			for b: int in 4:
				B.append(bo[i * 4 + b])
				W.append(we[i * 4 + b])
	return _mesh(V, N, U, B, W)


func _mesh(v: PackedVector3Array, n: PackedVector3Array, u: PackedVector2Array, b: PackedInt32Array, w: PackedFloat32Array, i: PackedInt32Array = []) -> ArrayMesh:
	var o: Array = []
	o.resize(Mesh.ARRAY_MAX)
	o[Mesh.ARRAY_VERTEX] = v
	o[Mesh.ARRAY_NORMAL] = n
	o[Mesh.ARRAY_TEX_UV] = u
	o[Mesh.ARRAY_BONES] = b
	o[Mesh.ARRAY_WEIGHTS] = w
	if not i.is_empty():
		o[Mesh.ARRAY_INDEX] = i
	var out: ArrayMesh = ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o)
	return out


## 边上的细毛：从身子上岔出去的一小笔一小笔，根上那一点跟哪根骨头走，它就跟哪根走。
func _hairs(x: MeshInstance3D, sk: Skeleton3D, n: int) -> ArrayMesh:
	var arr: Array = x.mesh.surface_get_arrays(0)          # _with_grain 出来的：三个点一面，不共用
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nr: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var bo: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var we: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
	var sum: PackedFloat32Array = []
	var all: float = 0.0
	for t: int in v.size() / 3:
		var a: int = t * 3
		var area: float = (v[a + 1] - v[a]).cross(v[a + 2] - v[a]).length()
		all += area * pow(1.0 - minf(nr[a].z * nr[a].z, 1.0), 2.0)
		sum.append(all)
	var V: PackedVector3Array = []
	var N: PackedVector3Array = []
	var U: PackedVector2Array = []
	var B: PackedInt32Array = []
	var W: PackedFloat32Array = []
	var I: PackedInt32Array = []
	for q: int in n:
		var a: int = sum.bsearch(rng.randf() * all) * 3 + rng.randi() % 3
		var id: int = _main_bone(x, sk, arr, a)
		var nm: String = sk.get_bone_name(id)
		if nm == "ground":
			continue
		var along: Vector3 = sk.get_bone_global_rest(id).basis.y.normalized()
		var back: bool = nm.begins_with("neck") or nm.begins_with("head") or nm.begins_with("beak") or nm == "spine" or nm == "chest" or nm == "hips"
		if back:
			along = -along
		var out: Vector3 = Vector3(nr[a].x, nr[a].y, 0.0).normalized()
		var fan: float = deg_to_rad(rng.randf_range(0.0, 15.0))
		var dir: Vector3 = (along * cos(fan) + out * sin(fan)).normalized()
		var long: float = 0.045 + 0.10 * pow(rng.randf(), 2.0)
		if nm.begins_with("beak"):
			long *= 0.4
		var wide: float = rng.randf_range(0.0030, 0.0070)
		var side: Vector3 = Vector3(-dir.y, dir.x, 0.0)
		var curl: float = rng.randf_range(-0.04, 0.10) * long
		var lift: float = rng.randf_range(0.004, 0.014)
		var from: int = V.size()
		for k: int in 5:
			var u: float = k / 4.0
			var c: Vector3 = v[a] + out * lift + dir * (long * u) + out * (curl * u * u)
			var half: float = wide * pow(1.0 - u, 0.8) + 0.0006
			for s: float in [-1.0, 1.0]:
				V.append(c + side * half * s)
				N.append(nr[a])
				U.append(Vector2(long * u * u, back))
				for b: int in 4:
					B.append(bo[a * 4 + b])
					W.append(we[a * 4 + b])
			if k > 0:
				var j: int = from + k * 2
				I.append_array([j - 2, j - 1, j, j, j - 1, j + 1])
	return _mesh(V, N, U, B, W, I)


## 游戏自己溅的墨点、地上的墨渍留着，换成这里的墨色和毛边；它画的金芒不要，这里另画。
func _ink_marks() -> void:
	var mm: Array[Node] = m.ink.find_children("*", "MultiMeshInstance3D", true, false)
	(mm[0] as MultiMeshInstance3D).material_override = paint("hair")
	var flat: PlaneMesh = PlaneMesh.new()
	flat.size = Vector2.ONE * 1.3
	(mm[1] as MultiMeshInstance3D).multimesh.mesh = flat
	(mm[1] as MultiMeshInstance3D).material_override = paint("pool")


# ---------------- 游戏里叫一声，这里跟着画 ----------------

func glint(where: Callable) -> void:
	_tell(where, false)


func _tell(where: Callable, red: bool) -> void:
	var t: Node3D = Tell.new(self, where, red)
	add_child(t)
	tells.append(t)


func _clash(at: Vector2) -> void:
	var f: Node3D = Fire.new(self, at + Vector2(-0.03 * m.hero.facing, 0.08), m.hero.facing)
	add_child(f)
	fires.append(f)


func _struck(_f: Node3D, hit: Dictionary) -> void:
	var heavy: bool = hit["heavy"]
	splash.fling(hit["at"], hit["dir"], 1.55 if heavy else 1.0, 34.0 if hit["kind"] == "挑" else 14.0)
	_torn = 1.0


# ---------------- 每一格 ----------------

func step() -> void:
	_align()
	for q: Dictionary in m.ink._stars:
		q["node"].visible = false
	_watch()
	fires = _go(fires)
	tells = _go(tells)
	_light()
	strands.step()
	ground.step()
	splash.step()
	blood.queue_redraw()


func _go(list: Array[Node3D]) -> Array[Node3D]:
	var out: Array[Node3D] = []
	for f: Node3D in list:
		if f.step():
			out.append(f)
		else:
			f.queue_free()
	return out


## 看着鹤走到哪一格了：架不住的招亮红的，嘴插进地里裂开石头，脖子往前冲的时候毛往后留。
func _watch() -> void:
	var f: Node3D = m.foes()[0] if not m.foes().is_empty() else null
	if f == null:
		return
	var now: String = "%s:%d" % [f.state, int(f.t)]
	if now != _crane_state:
		_crane_state = now
		match now:
			"tuobi:30":
				_tell(f.at.bind("tip"), true)
			"hebu:1":
				_tell(f.at.bind("toeF"), true)
			"dianmo_stuck:10", "stuck:85":
				ground.crack(f.at("tip").x)
			"dianmo_stuck:1", "dianmo_stuck:2", "dianmo_stuck:3", "dianmo_stuck:4", "dianmo_stuck:5", "dianmo_stuck:6", "dianmo_stuck:7", "dianmo_stuck:8":
				if not fires.is_empty():
					fires[-1].scrape(f.at("tip"), -m.hero.facing)
	var neck: Vector2 = f.at("neck_base")
	var v: Vector2 = neck - _was if _was != Vector2.ZERO else Vector2.ZERO
	_was = neck
	_trail = _trail.lerp(-v, 0.5).limit_length(0.16)
	hair.set_shader_parameter("trail", Vector3(_trail.x * -f.facing, _trail.y, 0.0))
	_torn = maxf(_torn - 0.22, 0.0)
	crane_skin.set_shader_parameter("torn", _torn)


## 把这一格的火告诉背景、身子和影子。
func _light() -> void:
	var list: PackedVector4Array = []
	var gleam: Vector4 = Vector4.ZERO
	var lamps: PackedVector4Array = []
	for i: int in range(fires.size() - 1, maxi(fires.size() - 4, -1), -1):
		var f: Node3D = fires[i]
		var p: Vector2 = on_plate(Vector3(f.at.x, f.at.y, 0.0))
		var k: float = f.power()
		gleam[list.size()] = k
		list.append(Vector4(p.x, p.y, k, REACH * (0.45 + 0.55 * minf((f.age + 1.0) / 3.0, 1.0))))
		if lamps.size() < 2:
			lamps.append(Vector4(f.at.x, f.at.y, 0.05, 1.25 * pow(maxf(1.0 - maxf(f.age - 9.0, 0.0) / 30.0, 0.0), 1.6)))
	if not tells.is_empty() and list.size() < 4:
		var t: Node3D = tells[-1]
		var p: Vector2 = on_plate(Vector3(t.at.x, t.at.y, 0.0))
		gleam[list.size()] = 0.30 * t.power() if not t.red else 0.0
		list.append(Vector4(p.x, p.y, 0.0, 0.5))
		lamps.append(Vector4(t.at.x, t.at.y, 0.03, 0.30 * t.power()))
	while list.size() < 4:
		list.append(Vector4(0.0, 0.0, 0.0, 1.0))
	while lamps.size() < 3:
		lamps.append(Vector4(0.0, -50.0, 0.0, 0.0))
	for x: ShaderMaterial in papers:
		x.set_shader_parameter("fire", list)
		x.set_shader_parameter("gleam", gleam)
	for x: ShaderMaterial in lit:
		x.set_shader_parameter("lamp", lamps)
	var s: Vector4 = Vector4(0.0, 1.0, 0.0, 0.0)
	if not fires.is_empty():
		var f: Node3D = fires[-1]
		s = Vector4(f.at.x, f.at.y, 0.04, f.power())
	for x: ShaderMaterial in shade:
		x.set_shader_parameter("lamp", s)


## 放到后头 z 米远的面上，从镜头看过去还在 p 那儿。
func behind(p: Vector2, z: float) -> Vector3:
	var e: Vector3 = m.cam.position
	var k: float = (e.z - z) / e.z
	return Vector3(e.x + (p.x - e.x) * k, e.y + (p.y - e.y) * k, z)
