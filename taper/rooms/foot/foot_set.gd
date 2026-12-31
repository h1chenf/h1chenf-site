extends "res://rooms/film/set.gd"
## 崖脚看得见的那一半。天、雾、雨、水面、草木、材质都是残石古亭现成的（rooms/film/），这里只写这一间自己的。
## 画面怎么摆（主美过了三张小样）：
##   黑的只有一大块：两截断墙连成一道左低右高的斜线，顶上一条屋顶坡往右下延，正好落在灯上。
##   斜的三道：墙、左后淡淡一片崖、挂灯的那棵枯树。灯是全画面唯一的亮。灯后头只留亮雾，什么都不放。
##   前头一条浅水，映着墙和灯。路沿中间塌掉一口，不留一条直的黑边。墙脚一层雾衬着人的腿，2.2 米往上化掉。

const GLB: String = "res://rooms/foot/assets/foot.glb"
const FLAME: Vector3 = Vector3(7.5, 2.17, -2.6)          ## 火苗。第一章那盏灯就在这儿
const WALLS: Vector3 = Vector3(0.0, 0.0, -3.6)           ## 两面墙的原点，不转
const TREE: Vector3 = Vector3(9.9, 0.0, -2.65)           ## 挂灯的枯树，根在灯右边，往左斜过去
const Lamp: GDScript = preload("res://rooms/film/lamp.gd")
const KNOT: Vector3 = FLAME + Vector3(0.0, 1.48, 0.0)    ## 绳头，正好是枝子的底下。绳结是照这棵树这个位置绕的，树一挪就对不上
const PARTS: Dictionary[String, Array] = {
	"road": ["ground", "monastery_stone_floor", 2.4, 0.85, 1.0, 0.25, 0.45], "ground": ["ground", "brown_mud_03", 3.0, 0.8, 0.8, 0.21, 0.85],
	"mud": ["ground", "brown_mud_03", 2.0, 0.95, 0.8, 0.16, 0.6], "bed": ["ground", "brown_mud_03", 3.0, 1.0, 0.5, 0.10, 0.9],
	"bank": ["tri", "lichen_rock", 1.8, 0.8, 0.9, 0.27, 0.55], "wall_low": ["tri", "lichen_rock", 1.8, 0.6, 0.75, 0.25, 0.6],
	"wall_high": ["tri", "lichen_rock", 1.8, 0.6, 0.75, 0.25, 0.6], "beam": ["tri", "rough_wood", 1.0, 0.6, 0.6, 0.2, 0.7],
	"cliff": ["far", "mossy_rock", 7.0, 0.5, 0.8, 0.19, 0.9],
}
## 左后那片崖：只比天暗一档多，往右、往下都化掉
const PALE: Dictionary[String, Variant] = {"key_gain": 0.35, "sheen": 0.3, "grain": 1.6, "haze": 0.52, "haze_foot": 0.4, "haze_high": 7.0, "haze_side": 0.5, "haze_light": 0.15, "haze_from": Vector2(-26.0, 2.0)}
const GLIMMER: Dictionary[String, float] = {"墙脚的雾": 14.0, "高墙跟前的雾": 13.0, "人身后的亮": 3.5}          ## 哪几块雾自己亮，亮多少（墙把逆光挡住了）
const STONES: Array[Array] = [
	# 两截墙中间、墙根，都在膝盖以下
	["rock_moss_set_02", "_rock07", Vector3(-3.95, -0.1, -2.85), Vector3(75, 0, 0), 0.45], ["rock_moss_set_02", "_rock09", Vector3(-3.0, -0.1, -2.7), Vector3(40, 0, 0), 0.4],
	["rock_moss_set_02", "_rock12", Vector3(3.3, -0.05, -2.9), Vector3(80, 0, 0), 0.4], ["rock_moss_set_02", "_rock11", Vector3(-8.6, -0.1, -3.0), Vector3(230, 0, 0), 0.5],
	# 水里
	["rock_moss_set_02", "_rock09", Vector3(-1.9, -0.5, 3.6), Vector3(320, 0, 0), 0.6],
	["fern_02", "_a", Vector3(-7.9, -0.02, -2.9), Vector3(0, 0, 0), 1.0], ["fern_02", "_c", Vector3(3.6, -0.02, -2.6), Vector3(200, 0, 0), 1.0], ["fern_02", "_d", Vector3(9.4, -0.02, -1.9), Vector3(130, 0, 0), 0.9],
]


func _models() -> void:
	var near: Node3D = _load_glb(GLB)
	if near == null:
		_blocks([["路", Vector3(0, -0.5, -0.6), Vector3(72, 1, 6)], ["高墙", Vector3(-0.4, 3.0, -4.2), Vector3(6, 6, 1.4)], ["矮墙", Vector3(-6.2, 1.5, -4.2), Vector3(3.7, 3, 1.4)]])
		return
	near.name = "崖脚"
	add_child(near)
	for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		if _have({"cliff": "zc_far_f", "bank": "zc_shore_d", "mud": "zc_shore_d"}.get(n, "没有")):
			m.queue_free()                   # 正式的到了，自己垒的不要
			continue
		m.material_override = _mat(PARTS.get(n, PARTS["bank"]), false)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if n in ["wall_low", "wall_high", "beam"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if n == "cliff":
			for k: String in PALE:
				(m.material_override as ShaderMaterial).set_shader_parameter(k, PALE[k])
	_hill("zc_far_f", Vector3(0.0, 0.0, -34.0), PALE.merged({"grain": 1.0}, true))          # 左后头一座石头山，不挡塌窗那个洞
	# 水边左右两头各一块黑石头，都朝画面里头矮下去，压住画面边，镜头横移的时候从跟前扫过去
	_toe("zc_toe_b", Vector3(-14.0, 0.0, 3.7))
	_toe("zc_toe_c", Vector3(14.0, 0.0, 3.7))
	_bank("zc_shore_d", Vector3.ZERO)          # 一条石头坎，两件接着放
	_bank("zc_shore_e", Vector3.ZERO)
	# 正式垒的两面墙（废墟残件那条串做的）到了就用它，没到就用上头粗垒的
	for q: Array in [["zc_ruin_window", "wall_low", 1.0, 0.28], ["zc_ruin_gable", "wall_high", 0.9, 0.17]]:          # [哪件, 顶替谁, 放大几倍, 明暗乘几]
		var wall: MeshInstance3D = kit.scan(q[0], "", 0.5) if ResourceLoader.exists(Kit.DIR + "models/%s.glb" % q[0]) else null
		if wall == null:
			continue
		wall.transform = Transform3D(Basis().scaled(Vector3.ONE * float(q[2])), WALLS)          # 山墙缩一成：原样的尖顶在“墙脚”那一框里要切掉一点
		for i: int in wall.mesh.get_surface_count():
			(wall.get_surface_override_material(i) as ShaderMaterial).set_shader_parameter("lift", q[3])       # 石头照原样太亮，压不住画面
		add_child(wall)
		near.find_child(q[1], true, false).queue_free()
		var tuft: MeshInstance3D = kit.scan(str(q[0]) + "_tuft", "", 0.3) if ResourceLoader.exists(Kit.DIR + "models/%s_tuft.glb" % q[0]) else null
		if tuft != null:
			tuft.transform = wall.transform
			tuft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(tuft)
	var tree: MeshInstance3D = kit.scan("zc_snag_lean", "", 0.6)
	if tree != null:
		tree.transform = Transform3D(Basis(Vector3.UP, PI).scaled(Vector3.ONE * 1.2), TREE)
		add_child(tree)


func _rocks() -> Array[Array]:
	return STONES


## 水边、水里那几块要黑到底：逆光不照它们，不然湿石头顶上一片白，抢灯。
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
	rng.seed = 47
	var thick: FastNoiseLite = FastNoiseLite.new()
	thick.seed = 5
	thick.frequency = 0.16
	var sh: Shader = _shader(PLANT)
	var tuft: Array[Array] = [[], [], []]
	for i: int in 420:                           # 路后头、墙脚。灯底下稀一点
		var x: float = rng.randf_range(-24.0, 24.0)
		var z: float = rng.randf_range(-6.0, -1.3)
		if thick.get_noise_2d(x * 1.6, z * 2.0 + 30.0) > 0.0 and not (z < -3.0 and x > -8.3 and x < 2.9):
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, 0.0, z, rng.randf_range(0.5, 1.15)))
	for i: int in 240:                           # 路沿
		var x: float = rng.randf_range(-24.0, 24.0)
		if thick.get_noise_2d(x * 3.0, 60.0) > 0.0 and not (x > -4.0 and x < 1.0):
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, -0.12, rng.randf_range(2.5, 3.0), rng.randf_range(0.5, 1.0)))
	for k: int in 3:
		_scatter("草", mesh.get("tuft_%d" % (k + 1)), tuft[k], _plant_mat(sh, 0.055, 0.5, 0.5))
	var grass: Array[Array] = [[], [], []]
	for i: int in 190:                           # 坎沿上的茅草，把那条平直的地平线打散。灯后头那一段空着，只留亮雾
		var x: float = rng.randf_range(-24.0, 24.0)
		if thick.get_noise_2d(x * 1.3, 140.0) < -0.05 or absf(x - 6.6) < 2.6:
			continue
		grass[rng.randi_range(0, 2)].append(_plant_at(rng, x, -0.05, rng.randfn(-6.4, 0.6), rng.randf_range(0.4, 0.95)))
	for k: int in 3:
		_scatter("茅草", mesh.get("grass_%d" % (k + 1)), grass[k], _plant_mat(sh, 0.055, 0.55, 0.8), L_BACK)
	# 两头石头上头、后头的芦苇，近处只当黑影子
	var reed: Array[Transform3D] = []
	for q: Vector4 in [Vector4(-15.0, -0.45, 3.2, 0.8), Vector4(-15.4, -0.45, 4.6, 1.0), Vector4(-14.3, -0.45, 2.9, 0.5), Vector4(15.9, -0.45, 3.1, 0.85), Vector4(16.7, -0.45, 4.6, 1.0), Vector4(15.0, -0.45, 2.9, 0.6)]:
		reed.append(_plant_at(rng, q.x, q.y, q.z, q.w))
	var tall: MeshInstance3D = kit.scan("zc_reed_a")
	if tall != null:
		_scatter("近处的芦苇", tall.mesh, reed, _plant_mat(sh, 0.018, 0.22, 1.0))
		tall.free()


var lantern: Node3D                  ## 吊着的铁笼灯（rooms/film/lamp.gd）；模型没到就是空的


## 铁笼灯系在枯树横着的那截干底下，灯芯正好在 FLAME。模型没到，先用残石古亭那盏黑框风灯，绳子接长一截。
func _props() -> void:
	if ResourceLoader.exists(Kit.DIR + "models/zc_lamp_cage.glb"):
		lantern = Lamp.hang(kit, "cage")
		_hang(lantern, KNOT, 1.0, 0.030, 0.0)
		lantern.lit = 1.0
		var lash: MeshInstance3D = kit.scan("zc_lamp_lash", "", 0.45)          # 绳子在枝子上绕的两圈和两个半结，灯晃它不晃
		lash.position = KNOT
		lash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(lash)
		return
	super()
	if _hung.is_empty():
		return
	_hung[0]["at"] = FLAME + Vector3(0.0, CORD, 0.0)
	var cord: MeshInstance3D = MeshInstance3D.new()
	var c: BoxMesh = BoxMesh.new()
	c.size = Vector3(0.02, 0.6, 0.02)
	cord.mesh = c
	cord.position = Vector3(0.0, 0.28, 0.0)
	var black: StandardMaterial3D = StandardMaterial3D.new()
	black.albedo_color = Color(0.02, 0.02, 0.02)
	cord.material_override = black
	cord.layers = L_TWIG
	(_hung[0]["node"] as Node3D).add_child(cord)


func _process(dt: float) -> void:
	super(dt)
	if lantern != null:
		lamps[0].position = lantern.transform * lantern.fire
		halo.position = lamps[0].position + HALO_BACK


## 墙头、枯树没有檐，不滴水。
func _drips() -> void:
	pass


func _lights() -> void:
	super()
	lamps[0].position = FLAME
	halo.position = FLAME + HALO_BACK
	bounce.queue_free()
	bounce = null


## 墙把逆光挡在后头，墙脚的雾自己是黑的，人贴着黑墙就没了。让这一层雾自己亮一点，不照墙、不照人。
## 试过拿几盏只照雾的灯来照：一盏一个亮斑，像点了火把。
func _mist() -> void:
	super()
	for n: String in GLIMMER:
		((get_node(n) as FogVolume).material as ShaderMaterial).set_shader_parameter("own", GLIMMER[n])
	((get_node("高墙跟前的雾") as FogVolume).material as ShaderMaterial).set_shader_parameter("grain", Vector3(9.0, 3.2, 6.0))          # 团小一点，沿着墙一阵厚一阵薄，不然圆圆一块亮像墙后头点了灯


## 最亮的一片雾在左边，人和矮墙身后；灯背后压暗一档，灯才跳得出来（主美定的）
func _fogs() -> Array[Array]:
	return [
		["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.56, 9.0, 0.35, 1000.0],
		["墙脚的雾", Vector3(0.0, 1.0, -2.45), Vector3(60, 3.4, 2.0), 0.075, 0.9, 0.9, 0.6, 0.9],
		["高墙跟前的雾", Vector3(-2.9, 1.7, -2.4), Vector3(13.4, 4.4, 1.9), 0.084, 0.9, 0.9, 0.12, 2.7],
		["人身后的亮", Vector3(-9.5, 2.0, -9.5), Vector3(17.0, 9.0, 7.0), 0.075, 0.9, 3.5, 0.4, 5.0],
		["灯边的潮气", Vector3(7.3, 2.3, -4.4), Vector3(9.5, 5.2, 3.6), 0.030, 0.6, 1.6, 0.35, 1000.0],
		["地气", Vector3(0, 1.6, -11.0), Vector3(260, 7.0, 11.0), 0.050, 0.60, 2.0, 0.55, 4.0],
	]
