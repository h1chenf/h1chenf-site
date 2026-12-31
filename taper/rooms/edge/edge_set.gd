extends "res://rooms/film/set.gd"
## 崖边路和下崖的台阶看得见的那一半。天、雾、雨、水面、草木、材质都是残石古亭现成的（rooms/film/），这里只写这一间自己的。
## 画面怎么摆（主美的两张小样）：
##   崖边路：空。左边一棵往左歪出画的老枯树压着，断栏杆、空凳子、一盏灯都矮矮地贴着路。人站在栏杆断开的空当里，身后是最亮的雾。
##   台阶：路底下整块黑崖跟着台阶一路斜到右下；对岸一片灰崖往左探着，两个斜当中夹出一条亮的。灯在他身后。
##   路底下让水淘进去一口，里头是石壁，看不穿；越往右顶越低，到台阶底下全是实心的：走过去是洞口慢慢合上。
## 崖和台阶是占位，正式的到了换掉。

const Lamp: GDScript = preload("res://rooms/film/lamp.gd")
const UVFAR: Shader = preload("res://rooms/film/shade/surface_uvfar.gdshader")
const GLB: String = "res://rooms/edge/assets/edge.glb"
const POST: Vector3 = Vector3(0.265, 0.0, -2.83)         ## 灯杆的脚，火苗正好落在 (1, 2.16, -2.7)
const POND: float = -3.58
const PARTS: Dictionary[String, Array] = {
	"road": ["ground", "monastery_stone_floor", 2.4, 0.85, 1.0, 0.25, 0.45], "ground": ["ground", "brown_mud_03", 3.0, 0.8, 0.5, 0.21, 0.85],
	"steps": ["tri", "lichen_rock", 1.8, 0.7, 0.8, 0.25, 0.6], "under": ["tri", "lichen_rock", 2.6, 0.5, 0.22, 0.25, 0.7],
	"inner": ["tri", "lichen_rock", 2.2, 0.6, 0.9, 0.25, 0.7],
	"cliff_left": ["far", "mossy_rock", 7.0, 0.5, 0.8, 0.19, 0.9], "cliff_right": ["far", "mossy_rock", 7.0, 0.5, 0.8, 0.19, 0.9],
}
## 自己垒的哪几件，正式的到了就撤
const DONE: Dictionary[String, String] = {"steps": "zc_step_ledge_up", "under": "zc_brow_b", "inner": "zc_brow_b", "cliff_right": "zc_far_a", "cliff_left": "zc_far_b"}
const PALE: Dictionary[String, Dictionary] = {
	"under": {"key_gain": 0.45, "sheen": 0.45},
	"cliff_left": {"key_gain": 0.35, "sheen": 0.3, "grain": 1.6, "haze": 0.64, "haze_foot": 0.4, "haze_high": 7.0, "haze_side": 0.5, "haze_light": 0.15, "haze_from": Vector2(-30.0, 2.0)},
	"zc_far_b": {"key_gain": 0.35, "sheen": 0.3, "haze": 0.55, "haze_foot": 0.45, "haze_high": 6.0, "haze_side": 0.45, "haze_light": 0.19, "haze_from": Vector2(-16.0, 0.0)},
	"cliff_right": {"key_gain": 0.3, "sheen": 0.3, "grain": 1.6, "haze": 0.60, "haze_foot": 0.40, "haze_high": 3.2, "haze_side": 0.0, "haze_light": 0.17},
}
## [哪件, 哪一块, 放哪, 左右转几度, 放大几倍, 明暗乘几, 往右歪几度（不写就不歪）]
const THINGS: Array[Array] = [
	["zc_snag_gate", "", Vector3(-11.4, 0.0, -3.4), 0.0, 1.0, 0.35],
	["zc_snag_rock", "", Vector3(16.9, -3.26, -3.0), 0.0, 1.0, 0.35],
	# 路沿的石板，断两处：一处整块掉了，一处翘着断头
	["zc_slab_lip", "", Vector3(-14.6, 0.0, 0.66), 0.0, 1.0, 0.8], ["zc_slab_lip", "", Vector3(-10.5, 0.0, 0.62), 0.0, 1.0, 0.8],
	["zc_slab_lip", "", Vector3(-4.9, -0.01, 0.66), 0.0, 1.0, 0.8], ["zc_slab_end", "", Vector3(-2.6, 0.0, 0.58), 0.0, 1.0, 0.8],
	["zc_slab_lip", "", Vector3(0.9, 0.0, 0.64), 0.0, 1.0, 0.8],
	["zc_step_ledge_up", "", Vector3(4.0, 0.0, 0.0), 0.0, 1.0, 0.6], ["zc_step_ledge_low", "", Vector3(8.0, 0.0, 0.0), 0.0, 1.0, 0.6],
	# 台阶底下那段路跟崖脚前一间是同一段（那边的 x 加 13、y 减 3.2），石板、塌了的木头路沿、水里的石头照着摆，不然水边是一条尺子划的线，换过去还对不上
	["zc_slab_end", "", Vector3(12.2, -3.2, 0.42), 0.0, 1.0, 0.8], ["zc_fence_slump", "", Vector3(15.05, -3.2, 0.0), 0.0, 1.0, 1.0], ["zc_stone", "b", Vector3(18.8, -3.76, 2.5), 14.0, 1.0, 0.4],
	["root_cluster_01", "", Vector3(-7.9, -0.50, 1.0), 0.0, 0.35, 0.4],
	["zc_fence_edge", "_a", Vector3(-10.0, 0.03, -4.8), 0.0, 1.0, 0.25], ["zc_fence_edge", "_b", Vector3(0.2, 0.03, -4.8), 0.0, 1.0, 0.25],
	["zc_seat_bench", "", Vector3(-3.1, 0.0, -2.2), 0.0, 1.0, 0.25],
	# 崖身和石阶底下那块石头在 x 2 对头，石阶那块往前多出半米，露一条笔直的竖边：顺着石层塞两块滑下来卡住的石头，把它断开
	["zc_stone", "b", Vector3(1.95, -2.0, 1.08), 0.0, 1.0, 0.35, 36.0], ["zc_stone", "b", Vector3(2.15, -3.15, 1.2), 180.0, 0.7, 0.35, 28.0],
]

## 左边雾里的大山：尖在画外左上角，坡一路下来领到灯上，右头矮一截的那座留出个缺口，灯正好在缺口里。
## 放大了要把前后压扁、摆近：它的山脊比山脚靠后二十米，照原样放大，整条山脊都埋进后头的雾里，看不见
const FAR_B: Vector3 = Vector3(-4.8, -12.5, -30.0)
const FAR_B_BIG: Vector3 = Vector3(2.75, 2.75, 0.5)

var lantern: Node3D


func _models() -> void:
	var near: Node3D = _load_glb(GLB)
	if near == null:
		_blocks([["路", Vector3(-17.7, -1.0, -0.6), Vector3(44.6, 2, 5)], ["底下", Vector3(10.0, -4.2, -0.6), Vector3(12, 2, 5)]])
	else:
		near.name = "崖边路"
		add_child(near)
		for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
			var n: String = str(m.name)
			if ResourceLoader.exists("%smodels/%s.glb" % [Kit.DIR, DONE.get(n, "没有")]):
				m.queue_free()                   # 正式的到了，自己垒的不要
				continue
			m.material_override = _mat(PARTS[n], false)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if n.begins_with("cliff"):
				m.layers = L_FAR                 # 水里不映：映了整片水是黑的
			for k: String in PALE.get(n, {}):
				(m.material_override as ShaderMaterial).set_shader_parameter(k, PALE[n][k])
	for q: Array in [["zc_brow_a", Vector3(-11.0, 0.0, 0.0)], ["zc_brow_b", Vector3(-5.0, 0.0, 0.0)], ["zc_far_a", Vector3(19.85, -3.2, -15.0)], ["zc_far_b", FAR_B]]:
		if not ResourceLoader.exists("%smodels/%s.glb" % [Kit.DIR, q[0]]):
			continue
		var big: Node3D = kit.whole(q[0], -1.0, {"lift": 0.7} if q[0] == "zc_brow_b" else {})          # 凹口里那两块大石面压暗，不然看得出是平板
		big.position = q[1]
		if q[0] == "zc_far_b":
			big.scale = FAR_B_BIG
		add_child(big)
		if str(q[0]).begins_with("zc_far"):
			var pale: Dictionary = PALE["cliff_right" if q[0] == "zc_far_a" else "zc_far_b"]
			for m: MeshInstance3D in big.find_children("*", "MeshInstance3D", true, false):
				m.layers = L_FAR
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				for i: int in m.mesh.get_surface_count():
					var mist: ShaderMaterial = m.get_surface_override_material(i).duplicate() as ShaderMaterial
					mist.shader = UVFAR
					for k: String in pale:
						mist.set_shader_parameter(k, pale[k] if k != "grain" else 1.0)
					m.set_surface_override_material(i, mist)
	for q: Array in THINGS:
		var m: MeshInstance3D = kit.scan(q[0], q[1], 0.5)
		if m == null:
			continue
		m.transform = Transform3D(Basis(Vector3.BACK, deg_to_rad(-float(q[6]) if q.size() > 6 else 0.0)) * Basis(Vector3.UP, deg_to_rad(q[3])).scaled(Vector3.ONE * float(q[4])), q[2])
		for i: int in m.mesh.get_surface_count():
			var skin: ShaderMaterial = m.get_surface_override_material(i).duplicate() as ShaderMaterial
			skin.set_shader_parameter("lift", q[5])
			m.set_surface_override_material(i, skin)
		add_child(m)


func _rocks() -> Array[Array]:
	return []


func _plants() -> void:
	var mesh: Dictionary[String, Mesh] = _meshes("plants.glb")
	if mesh.is_empty():
		return
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 53
	var thick: FastNoiseLite = FastNoiseLite.new()
	thick.seed = 5
	thick.frequency = 0.16
	var sh: Shader = _shader(PLANT)
	var tuft: Array[Array] = [[], [], []]
	for i: int in 260:                           # 坎上的草。人站的那个空当里稀
		var x: float = rng.randf_range(-26.0, 3.6)
		if thick.get_noise_2d(x * 1.8, 30.0) > (0.25 if x > -7.6 and x < -2.2 else 0.0):
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, 0.12, rng.randf_range(-4.6, -2.7), rng.randf_range(0.5, 1.1)))
	for i: int in 150:                           # 路沿往下耷拉的
		var x: float = rng.randf_range(-26.0, 4.2)
		if thick.get_noise_2d(x * 3.0, 60.0) > 0.12:
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, -0.10, rng.randf_range(1.6, 1.9), rng.randf_range(0.4, 0.8)))
	for k: int in 3:
		_scatter("草", mesh.get("tuft_%d" % (k + 1)), tuft[k], _plant_mat(sh, 0.05, 0.45, 0.6))
	var reed: Array[Transform3D] = []
	for q: Vector4 in [Vector4(16.4, POND - 0.1, 1.6, 0.8), Vector4(17.2, POND - 0.1, 2.4, 1.0), Vector4(15.7, POND - 0.1, 1.2, 0.5), Vector4(18.2, POND - 0.1, 1.8, 0.95)]:
		reed.append(_plant_at(rng, q.x, q.y, q.z, q.w))
	var tall: MeshInstance3D = kit.scan("zc_reed_a")
	if tall != null:
		_scatter("近处的芦苇", tall.mesh, reed, _plant_mat(sh, 0.018, 0.22, 1.0))
		tall.free()


## 立着的灯：杆子立好，灯头挂在铁钩上跟着风晃。模型没到就用残石古亭那盏顶着。
func _props() -> void:
	if ResourceLoader.exists(Kit.DIR + "models/zc_lamp_post.glb"):
		lantern = Lamp.stand(self, kit, POST)
		_hang(lantern, POST + Lamp.HOOK, 1.0, 0.030, 0.0)
		lantern.lit = 1.0
		return
	super()
	if not _hung.is_empty():
		_hung[0]["at"] = POST + Vector3(0.735, 2.162 + CORD, 0.131)


func _process(dt: float) -> void:
	super(dt)
	if lantern != null:
		lamps[0].position = lantern.transform * lantern.fire
		halo.position = lamps[0].position + HALO_BACK


## 石檐上挂下来几条细水线，落进凹口的水里。长短不一，一直在往下淌。
const THREADS: Array[Vector4] = [Vector4(-8.35, -1.95, 1.45, 0.030), Vector4(-7.0, -1.45, 0.95, 0.018), Vector4(-5.15, -2.35, 1.20, 0.034), Vector4(-2.8, -2.75, 0.75, 0.022)]          ## 左右、从多高、垂多长、多粗


func _drips() -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: Vector4 in THREADS:
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_uv2(Vector2(q.z, q.x))
			st.add_vertex(Vector3(q.x + (c.x - 0.5) * q.w * (1.0 + c.y), q.y - c.y * q.z, 1.75))
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "水线"
	m.mesh = st.commit()
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader(THREAD)
	m.material_override = sm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = L_PLANT
	add_child(m)


const THREAD: String = """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
void fragment() {
	float y = UV.y * UV2.x;                              // 离石檐几米
	float run = y * 2.2 - TIME * 3.4 + UV2.y * 7.0;
	float bead = 0.55 + 0.45 * sin(run * 3.1 + 1.7 * sin(run * 1.3));       // 断断续续的，越往下越散
	float w = abs(UV.x * 2.0 - 1.0);
	ALBEDO = vec3(0.13);
	ALPHA = (1.0 - w * w) * mix(0.95, bead * 0.75, UV.y) * (1.0 - smoothstep(0.75, 1.0, UV.y));
}
"""


## 水在崖底下，从掏空的那一口里也看得见。
func _water() -> void:
	_pond(POND, -13.0)
	water.mat.set_shader_parameter("gain", 1.4)           # 映着天，不然人下到一半，腿糊在暗水里


func _lights() -> void:
	super()
	lamps[0].position = POST + Vector3(0.735, 2.162, 0.131)
	halo.position = lamps[0].position + HALO_BACK
	lamps[0].light_specular = 0.15                 # 石板是湿的平板，照原样会亮成一整块；他走过灯底下，影子里只剩这一片反光，多了像地上着了火
	halo.light_volumetric_fog_energy = 16.0        # 灯后头就是亮雾，不加一倍看不出灯晕
	bounce.queue_free()
	bounce = null


## 凹口里头逆光照不进去，雾自己亮一点：只亮左边三分之一，越往右越黑，并进黑石头里。
func _mist() -> void:
	super()
	((get_node("凹口里的水光") as FogVolume).material as ShaderMaterial).set_shader_parameter("own", 1.1)
	# 水上那层雾顶上是平的，正好跟镜头一般高，横着看过去是一条尺子划的线，切在对岸的灰崖上。让它的顶一起一伏
	var top: ShaderMaterial = (get_node("水上的雾") as FogVolume).material as ShaderMaterial
	var wavy: Shader = Shader.new()
	wavy.code = top.shader.code.replace("float up = 1000.0;", ROLL)
	top.shader = wavy


## 雾的顶压下去几米：大的一道道，里头套一层一层小的。只有大的那一层，远看是圆圆一个包
const ROLL: String = """float big = texture(noise, (WORLD_POSITION - wind * TIME) * vec3(1.0, 0.0, 1.0) / vec3(40.0, 1.0, 34.0) + vec3(0.13, 0.4, 0.0)).r;
	float mid = texture(noise, (WORLD_POSITION - wind * TIME * 1.6) / vec3(12.0, 9.0, 11.0) + vec3(0.6, 0.0, 0.3)).r;
	float bit = texture(noise, (WORLD_POSITION - wind * TIME * 2.4) / vec3(5.0, 3.6, 5.0) + vec3(0.2, 0.7, 0.0)).r;
	float up = OBJECT_POSITION.y + SIZE.y * 0.5 - WORLD_POSITION.y - 4.4 * smoothstep(0.2, 0.8, big) - 3.0 * mid - 1.2 * bit;
"""


func _fogs() -> Array[Array]:
	return [
		["后雾", Vector3(0, 4.0, -52.0), Vector3(260, 44, 70), 0.0080, 0.62, 9.0, 0.35, 1000.0],
		["人身后的亮", Vector3(-5.5, 1.5, -10.5), Vector3(16.0, 9.0, 8.0), 0.050, 0.9, 3.5, 0.4, 5.0],
		["灯边的潮气", Vector3(1.2, 2.3, -4.6), Vector3(9.5, 5.2, 3.6), 0.055, 0.6, 1.6, 0.35, 1000.0],
		["水上的雾", Vector3(0, 1.6, -11.5), Vector3(260, 14.6, 12.0), 0.060, 0.9, 3.4, 0.45, 1000.0],
		["水尽头的雾", Vector3(0, -4.6, -12.0), Vector3(260, 8.0, 11.0), 0.300, 0.66, 2.5, 0.35, 1000.0],          # 水面铺到 z -13 就没了，盖住那条硬边
		["凹口里的水光", Vector3(-6.6, -3.0, -2.6), Vector3(7.0, 3.6, 7.0), 0.040, 0.9, 2.4, 0.5, 1000.0],
	]
