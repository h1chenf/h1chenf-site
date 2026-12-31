extends "res://rooms/film/set.gd"
## 塌石看得见的那一半。天、雾、雨、水面、草木、材质都是残石古亭现成的（rooms/film/），这里只写这一间自己的。
## 画面怎么摆（主美的小样）：右边一整堆大石板斜压下来，出画；石头底下压着一辆车；一棵树从石缝里挤出来，往左上伸到人头顶上。
##   左边整个是雾和水。右边只有一条亮：最上头两块石板当中漏的天。这一屏没有灯，没有颜色。
## 石板是占位，正式的到了换掉。左边以后会露出残亭右后角一截檐，这里先空着。

const GLB: String = "res://rooms/fall/assets/fall.glb"
const ROCK: Dictionary[String, Variant] = {"key_gain": 0.60, "sheen": 0.6}
const PARTS: Dictionary[String, Array] = {
	"road": ["ground", "monastery_stone_floor", 2.4, 0.85, 1.0, 0.25, 0.45], "ground": ["ground", "brown_mud_03", 3.0, 0.8, 0.5, 0.21, 0.85],
	"mud": ["tri", "lichen_rock", 1.8, 0.7, 0.35, 0.25, 0.6], "slab": ["tri", "lichen_rock", 2.4, 0.55, 0.26, 0.25, 0.7],
	"slab_back": ["tri", "lichen_rock", 2.4, 0.55, 0.55, 0.25, 0.7], "slab_plug": ["tri", "lichen_rock", 2.4, 0.55, 0.1, 0.25, 0.3], "wet": ["tri", "lichen_rock", 0.9, 0.3, 1.2, 0.25, 0.9], "cliff_near": ["far", "mossy_rock", 5.0, 0.5, 0.8, 0.19, 0.9],
	"cliff_far": ["far", "mossy_rock", 7.0, 0.5, 0.8, 0.19, 0.9],
}
const PALE: Dictionary[String, Dictionary] = {
	"slab": ROCK, "slab_back": ROCK, "mud": {"key_gain": 0.25, "sheen": 0.25}, "wet": {"haze": 0.5, "haze_light": 0.22}, "cliff_near": {"key_gain": 0.2, "sheen": 0.3, "haze": 0.10, "haze_foot": 0.25, "haze_high": 4.0, "haze_light": 0.15},
	"cliff_far": {"key_gain": 0.35, "sheen": 0.3, "grain": 1.6, "haze": 0.60, "haze_foot": 0.4, "haze_high": 6.0, "haze_side": 0.0, "haze_light": 0.15},
}
## [哪件, 哪一块, 放哪, 左右转几度, 放大几倍, 明暗乘几]
const THINGS: Array[Array] = [
	["zc_snag_reach", "", Vector3(2.2, 2.3, -2.6), 0.0, 1.0, 0.35],
	["zc_cart_stuck", "", Vector3(-0.22, -0.03, -1.35), 0.0, 1.2, 0.45],
	["zc_rock_spill", "", Vector3(1.0, -0.26, 2.5), 160.0, 1.35, 0.9],          # 路沿上滚下来的石头，半泡在水里，断开那条直黑边
	["zc_stone", "b", Vector3(-5.5, -0.50, 1.75), 70.0, 0.8, 0.4],          # 挡住路沿缺口右边那条直边
	["zc_slab_lip", "", Vector3(-8.6, 0.0, 0.44), 0.0, 1.0, 0.8], ["zc_slab_end", "", Vector3(-2.2, 0.0, 0.40), 0.0, 1.0, 0.8],
	["zc_slab_lip", "", Vector3(1.6, 0.0, 0.42), 0.0, 1.0, 0.8],
]


func _models() -> void:
	var near: Node3D = _load_glb(GLB)
	if near == null:
		_blocks([["路", Vector3(0, -0.5, -0.4), Vector3(48, 1, 4.4)], ["石堆", Vector3(6, 2.0, -1.0), Vector3(8, 4, 4)]])
	else:
		near.name = "塌石"
		add_child(near)
		for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
			var n: String = str(m.name)
			if (n.begins_with("slab") or n == "wet") and ResourceLoader.exists(Kit.DIR + "models/zc_fall_a.glb"):
				m.queue_free()                   # 正式的塌石到了，占位的石板不要
				continue
			m.material_override = _mat(PARTS[n], false)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if n.begins_with("slab") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if n in ["slab", "slab_back"]:
				m.layers |= L_STEP
			for k: String in PALE.get(n, {}):
				(m.material_override as ShaderMaterial).set_shader_parameter(k, PALE[n][k])
	if ResourceLoader.exists(Kit.DIR + "models/zc_fall_a.glb"):
		# 它右头齐齐断在 x 11.5，镜头往右让的时候会露出一条直边：后头再叠一块一样的，高一点，把断口接过去
		for at: Vector3 in [Vector3(0.1, 0.0, 0.0), Vector3(10.4, 4.6, -5.0)]:
			var heap: Node3D = kit.whole("zc_fall_a")
			heap.position = at
			add_child(heap)
			for m: MeshInstance3D in heap.find_children("*", "MeshInstance3D", true, false):
				m.layers |= L_STEP
	for q: Array in THINGS:
		var m: MeshInstance3D = kit.scan(q[0], q[1], 0.5)
		if m == null:
			continue
		m.transform = Transform3D((Basis(Vector3.BACK, deg_to_rad(-7.0 if q[0] == "zc_cart_stuck" else 0.0)) * Basis(Vector3.UP, deg_to_rad(q[3]))).scaled(Vector3.ONE * float(q[4])), q[2])          # 车往后坐，车把翘起来
		for i: int in m.mesh.get_surface_count():
			var skin: ShaderMaterial = m.get_surface_override_material(i).duplicate() as ShaderMaterial
			skin.set_shader_parameter("lift", q[5])
			m.set_surface_override_material(i, skin)
		add_child(m)


func _rocks() -> Array[Array]:
	return [["zc_rock_ramp", "", Vector3(8.2, -0.66, 3.7), Vector3(180, 0, 0), 1.5]]


## 右下角近处那块石头黑到底，不然顶上一片白。
func _scans() -> void:
	super()
	for m: Node in get_children():
		if m is MeshInstance3D and m.position.z > 3.3:
			m.layers = L_TWIG
			for i: int in (m as MeshInstance3D).mesh.get_surface_count():
				var black: ShaderMaterial = (m as MeshInstance3D).get_surface_override_material(i).duplicate() as ShaderMaterial
				black.set_shader_parameter("lift", 0.12)
				black.set_shader_parameter("wet", 0.0)
				black.set_shader_parameter("rough_mul", 2.0)
				(m as MeshInstance3D).set_surface_override_material(i, black)


func _plants() -> void:
	var mesh: Dictionary[String, Mesh] = _meshes("plants.glb")
	if mesh.is_empty():
		return
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 59
	var thick: FastNoiseLite = FastNoiseLite.new()
	thick.seed = 5
	thick.frequency = 0.16
	var sh: Shader = _shader(PLANT)
	var tuft: Array[Array] = [[], [], []]
	for i: int in 200:
		var x: float = rng.randf_range(-20.0, 3.0)
		if thick.get_noise_2d(x * 1.8, 30.0) > 0.1:
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, 0.04, rng.randf_range(-4.2, -2.3), rng.randf_range(0.5, 1.1)))
	for i: int in 110:
		var x: float = rng.randf_range(-20.0, 5.0)
		if thick.get_noise_2d(x * 3.0, 60.0) > 0.12:
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, -0.10, rng.randf_range(1.35, 1.7), rng.randf_range(0.4, 0.8)))
	for k: int in 3:
		_scatter("草", mesh.get("tuft_%d" % (k + 1)), tuft[k], _plant_mat(sh, 0.05, 0.45, 0.6))
	var reed: Array[Transform3D] = []
	for q: Vector4 in [Vector4(-7.6, -0.6, 3.0, 0.75), Vector4(-8.3, -0.6, 3.5, 1.0), Vector4(-9.0, -0.6, 2.9, 0.9), Vector4(-6.9, -0.6, 3.3, 0.45)]:
		reed.append(_plant_at(rng, q.x, q.y, q.z, q.w))
	var tall: MeshInstance3D = kit.scan("zc_reed_a")
	if tall != null:
		_scatter("近处的芦苇", tall.mesh, reed, _plant_mat(sh, 0.018, 0.22, 1.0))
		tall.free()


## 这一屏没有灯。
func _props() -> void:
	pass


func _drips() -> void:
	pass


func _water() -> void:
	_pond(-0.31, 1.6)


## 灯、灯晕留着节点（渲染开关那张表按名字找它们），但是灭的。
func _lights() -> void:
	super()
	lamps[0].visible = false
	halo.visible = false
	# 石头正面不是一整块平的黑：左前头一点很弱的白，只照石板，朝它的那两三个面浮出来一点
	bounce.position = Vector3(-3.5, 4.5, 2.6)
	bounce.light_color = Color.WHITE
	bounce.light_energy = 1.1
	bounce.light_specular = 0.2
	bounce.omni_range = 13.0
	bounce.omni_attenuation = 0.8


## 最亮的在人身后、树枝底下；石头脚下留一层贴地的雾，人走到跟前不糊进去。
func _mist() -> void:
	super()
	((get_node("石缝里的雾") as FogVolume).material as ShaderMaterial).set_shader_parameter("own", 3.0)          # 一块一块石板分得开
	((get_node("石头脚下的雾") as FogVolume).material as ShaderMaterial).set_shader_parameter("own", 8.0)


func _fogs() -> Array[Array]:
	return [
		["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.62, 9.0, 0.35, 1000.0],
		["人身后的亮", Vector3(-4.5, 1.8, -9.5), Vector3(18.0, 9.0, 8.0), 0.060, 0.9, 3.5, 0.4, 5.0],
		["石头脚下的雾", Vector3(1.2, 0.7, -1.0), Vector3(6.5, 2.6, 1.2), 0.050, 0.9, 0.6, 0.5, 0.9],
		["石缝里的雾", Vector3(6.5, 2.6, -4.6), Vector3(11.0, 6.0, 1.8), 0.060, 0.9, 0.9, 0.35, 3.0],
		["地气", Vector3(0, 1.2, -12.0), Vector3(260, 7.0, 10.0), 0.050, 0.60, 2.4, 0.55, 4.0],
	]
