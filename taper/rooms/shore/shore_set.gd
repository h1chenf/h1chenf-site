extends "res://rooms/film/set.gd"
## 崖脚前一间看得见的那一半。天、雾、雨、水面、草木、材质都是残石古亭现成的（rooms/film/），这里只写这一间自己的。
## 画面怎么摆（主美的小样 C1）：只有石头和雾，没有房子了，也没有灯，没有颜色。
##   左边石阶斜着下来，底下一块近处的黑石头压住左下角；右边一棵树抱着石头，再右一块塌下来的大石头斜压着，出画。两边夹成一个口，人站在当中最亮的那块雾前头。
##   大石头底下是往下走去沉坊的口子，一根木头斜拦在前头。
## 他从树和石头跟前走过去，身后全是黑的：石头前头垫一层自己带亮的雾，把人衬出来。

const GLB: String = "res://rooms/shore/assets/shore.glb"
const POND: float = -0.38                ## 水面跟崖边路那间是同一处（那边写作 -3.58）
const GLIMMER: Dictionary[String, float] = {"树脚的雾": 16.0, "口子里的雾": 3.2, "房梁前的雾": 20.0, "石头脚的雾": 26.0}          ## 哪几块雾自己亮，亮多少（石头把逆光挡住了）
const PARTS: Dictionary[String, Array] = {
	"road": ["ground", "monastery_stone_floor", 2.4, 0.85, 1.0, 0.25, 0.45], "ground": ["ground", "brown_mud_03", 3.0, 0.8, 0.5, 0.21, 0.85],
	"under": ["tri", "lichen_rock", 2.6, 0.5, 0.22, 0.25, 0.7], "cliff_left": ["far", "mossy_rock", 7.0, 0.5, 0.8, 0.19, 0.9],
}
const PALE: Dictionary[String, Variant] = {"key_gain": 0.35, "sheen": 0.3, "grain": 1.6, "haze": 0.50, "haze_foot": 0.35, "haze_high": 6.0, "haze_side": 0.35, "haze_light": 0.15, "haze_from": Vector2(-30.0, 2.0)}
## 路：一截一个样，左头从 x -3 接台阶脚。一屏里至少一截沿口断开的（bite、patch），沿口平的别连着过三截，主美定的。[哪件, 正中在 x 几]
const WAYS: Array[Array] = [
	["zc_pave_long", -1.0], ["zc_pave_bite", 3.0], ["zc_pave_wall", 7.0], ["zc_pave_hang", 11.0], ["zc_pave_patch", 15.0], ["zc_pave_rag", 19.0], ["zc_pave_rock", 23.0],
	["zc_inner_heave", 1.0, 5.0], ["zc_inner_still", 9.0], ["zc_inner_pool", 17.0], ["zc_inner_still", 25.0],
]
## [哪件, 放哪, 转多少度（左右转, 前后倒, 左右歪）, 放大几倍, 改哪几样]
const THINGS: Array[Array] = [
	["zc_step_ledge_up", Vector3(-9.0, 3.2, 0.0), Vector3.ZERO, 1.0, {"lift": 0.6}], ["zc_step_ledge_low", Vector3(-5.0, 3.2, 0.0), Vector3.ZERO, 1.0, {"lift": 0.6}],
	["zc_snag_rock", Vector3(3.9, -0.06, -3.0), Vector3.ZERO, 1.0, {"lift": 0.35}],
	["zc_lean_a", Vector3(10.0, 0.0, -3.8), Vector3.ZERO, 1.0, {}],
	["zc_toe_a", Vector3(-3.0, 0.0, 9.0), Vector3.ZERO, 1.0, {}],
	["zc_ruin_barred_one", Vector3(7.6, -0.02, -3.85), Vector3(-20, 0, 0), 1.0, {"lift": 0.5, "wet": 0.2}],         # 斜卡在口子里的一根旧房梁。只许一根：两根交叉着，涂黑了像一张脸
	["zc_ruin_barred_one_tuft", Vector3(7.6, -0.02, -3.85), Vector3(-20, 0, 0), 1.0, {}],
	["zc_slab_end", Vector3(-0.8, 0.0, 0.42), Vector3.ZERO, 1.0, {"lift": 0.8}],
	["zc_fence_slump", Vector3(2.05, 0.0, 0.0), Vector3.ZERO, 1.0, {}],         # 塌进水里的一段木头路沿，断开那条直黑边
]


func _models() -> void:
	var paved: bool = _ways(WAYS, 0.0, 0.75)
	var near: Node3D = _load_glb(GLB)
	if near == null:
		_blocks([["路", Vector3(10.0, -0.5, -0.4), Vector3(27, 1, 4.4)], ["大石头", Vector3(10.5, 3.0, -4.6), Vector3(9, 6, 2.6)]])
	else:
		near.name = "崖脚前"
		add_child(near)
		for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
			var n: String = str(m.name)
			if _have({"cliff_left": "zc_far_e", "under": "zc_shore_f"}.get(n, "没有")):
				m.queue_free()                   # 正式的到了，自己垒的不要
				continue
			if n == "road" and paved:
				m.queue_free()
				continue
			m.material_override = _mat(PARTS[n], false)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if n == "under":
				for k: String in ["key_gain", "sheen"]:
					(m.material_override as ShaderMaterial).set_shader_parameter(k, 0.25)     # 水边那条黑里不要一粒一粒的白
			if n == "cliff_left":
				m.layers = L_FAR                 # 水里不映：映了整片水是黑的
				for k: String in PALE:
					(m.material_override as ShaderMaterial).set_shader_parameter(k, PALE[k])
	_hill("zc_far_e", Vector3(0.0, 0.0, -34.0), PALE.merged({"grain": 1.0}, true))          # 左上一面断崖，树以前就没进雾里，树后头是空的
	_bank("zc_shore_f", Vector3.ZERO)
	for q: Array in THINGS:
		if paved and q[0] == "zc_slab_end":       # 路沿自己就长短不齐了，不用再搁一块
			continue
		var one: PackedStringArray = (q[0] as String).split(":")          # “模型:哪一块”是一套里只拿一块；大石头各带一块挡光的粗壳，要整件拿
		var m: Node3D = kit.scan(one[0], one[1], -1.0, q[4]) if one.size() > 1 else kit.whole(one[0], -1.0, q[4])
		if m == null:
			continue
		var deg: Vector3 = q[2]
		m.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(deg.y), deg_to_rad(deg.x), deg_to_rad(deg.z))).scaled(Vector3.ONE * float(q[3])), q[1])
		add_child(m)


func _rocks() -> Array[Array]:
	return []


func _plants() -> void:
	var mesh: Dictionary[String, Mesh] = _meshes("plants.glb")
	if mesh.is_empty():
		return
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 61
	var thick: FastNoiseLite = FastNoiseLite.new()
	thick.seed = 5
	thick.frequency = 0.16
	var sh: Shader = _shader(PLANT)
	var tuft: Array[Array] = [[], [], []]
	for i: int in 170:                           # 路后头的矮岸上，台阶脚那几米空着
		var x: float = rng.randf_range(2.0, 20.0)
		if thick.get_noise_2d(x * 1.8, 30.0) > 0.1:
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, 0.02, rng.randf_range(-4.0, -2.4), rng.randf_range(0.5, 1.0)))
	for i: int in 110:                           # 路沿往下耷拉的
		var x: float = rng.randf_range(-2.6, 20.0)
		if thick.get_noise_2d(x * 3.0, 60.0) > 0.12:
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, -0.10, rng.randf_range(1.35, 1.7), rng.randf_range(0.4, 0.8)))
	for q: Vector4 in [Vector4(5.15, 0.08, -2.45, 0.9), Vector4(5.5, 0.06, -2.4, 0.7), Vector4(5.8, 0.06, -2.45, 1.0), Vector4(6.1, 0.0, -2.4, 0.6)]:
		tuft[rng.randi_range(0, 2)].append(_plant_at(rng, q.x, q.y, q.z, q.w))          # 大石头脚边翻出来的那片亮石头，拿草遮一遮
	for k: int in 3:
		_scatter("草", mesh.get("tuft_%d" % (k + 1)), tuft[k], _plant_mat(sh, 0.05, 0.45, 0.6))
	var reed: Array[Transform3D] = []
	for q: Vector4 in [Vector4(8.7, POND - 0.25, 3.2, 0.95), Vector4(9.6, POND - 0.25, 2.8, 0.75), Vector4(8.0, POND - 0.25, 3.7, 0.5), Vector4(10.4, POND - 0.25, 3.6, 1.05)]:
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


## 路两边都是水，跟崖边路那间一样：台阶脚后头看得见。
func _water() -> void:
	_pond(POND, -13.0)
	water.mat.set_shader_parameter("gain", 1.4)


## 灯、灯晕留着节点（渲染开关那张表按名字找它们），但是灭的。
func _lights() -> void:
	super()
	lamps[0].visible = false
	halo.visible = false
	bounce.queue_free()
	bounce = null
	var inner: OmniLight3D = OmniLight3D.new()          # 洞最里头隐约看得见石壁，看不穿：看得穿就成了山上一个透亮的窟窿
	inner.name = "口子里的亮"
	inner.position = Vector3(7.7, 1.2, -6.4)
	inner.omni_range = 2.4
	inner.light_energy = 0.22
	inner.light_volumetric_fog_energy = 0.0
	add_child(inner)


func _mist() -> void:
	super()
	for n: String in GLIMMER:
		((get_node(n) as FogVolume).material as ShaderMaterial).set_shader_parameter("own", GLIMMER[n])
	((get_node("口子里的雾") as FogVolume).material as ShaderMaterial).set_shader_parameter("grain", Vector3(1.8, 0.9, 1.6))          # 洞小，雾团也要小，顶上才不是一条齐边


func _fogs() -> Array[Array]:
	return [
		["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.62, 9.0, 0.35, 1000.0],
		["人身后的亮", Vector3(-1.5, 1.8, -10.0), Vector3(16.0, 9.0, 8.0), 0.060, 0.9, 3.5, 0.4, 5.0],
		["树脚的雾", Vector3(3.6, 0.8, -1.15), Vector3(7.8, 2.8, 1.3), 0.085, 0.9, 0.6, 0.3, 0.6],
		["口子里的雾", Vector3(7.8, 0.1, -6.1), Vector3(4.8, 3.0, 2.6), 0.140, 0.9, 1.2, 0.75, 0.5],
		["房梁前的雾", Vector3(7.4, 0.6, -2.1), Vector3(3.6, 2.4, 1.3), 0.050, 0.9, 0.6, 0.3, 0.5],
		["石头脚的雾", Vector3(11.5, 0.7, -1.9), Vector3(6.8, 2.8, 1.9), 0.090, 0.9, 0.7, 0.3, 0.6],
		["水尽头的雾", Vector3(0, 0.4, -12.0), Vector3(260, 8.0, 11.0), 0.300, 0.66, 2.5, 0.35, 0.8],
		["水上的雾", Vector3(0, 0.6, -12.0), Vector3(260, 9.0, 11.0), 0.065, 0.85, 3.5, 0.45, 1000.0],
	]
