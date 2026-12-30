extends "res://rooms/film/set.gd"
## 修锁铺外头看得见的那一半。天、雾、雨、水面、倒影、草木、材质都是残石古亭现成的（rooms/film/），这里只写这条街自己的：房子用什么料、灯在哪、雾摆在哪。
## 房子照第一章的摆法搭（tools/taper/world/chapter1.py），每块积木换成细的搭法，模型由 tools/taper/film/build/build_street.py 出。画面是主美定的。
##
## 街上和亭子不一样的地方：
##   亭子后头是空的，亮雾衬着黑人。街上后头全是房子，黑人贴着黑墙会没了，所以墙自己得亮：底下一层白灰墙和旧门板亮，楼上暗，屋顶黑到底。
##   两屋中间的缝留给亮雾，后一排的房子挪开，别堵在缝里。缝里也别摆走不进去的石阶、小路，人会以为那儿能走。
##   路上的天光要从正后头来，偏左的话画面左边会亮成一片白。
## 改完从左到右量一遍人身后有多亮：tools/taper/film/behind.py，低于 1.5 人就看不清。

const S_LIME: Shader = preload("res://rooms/film/shade/surface_lime.gdshader")
const S_WORN: Shader = preload("res://rooms/film/shade/surface_worn.gdshader")
const GLB: String = "res://rooms/street/assets/street.glb"
const EAVES: String = "res://rooms/street/assets/street.json"          ## 每座房子的前檐在哪、多高，建模的时候顺手记的
const SUN: Vector3 = Vector3(0.45, -0.55, 0.70)          ## 逆光从左后来：穿过两屋中间那道缝，落在右边的路上，窗子那一块留给灯
const SKY_SIDE: Vector3 = Vector3(0.86, -0.42, -0.30)    ## 河面上的天光往哪边照：贴着墙面从左往右扫，灰墙的坑洼才看得见
const SKY_ROAD: Vector3 = Vector3(0.10, -0.40, 0.90)     ## 路上的天光
const WIN: Vector3 = Vector3(10.105, 1.98, -3.3)         ## 亮着灯的那扇窗：正中、墙面
const LAMP: float = 2.6              ## 窗口那一团暖多亮
const WINDOW: float = 26.0           ## 窗里照出来的那一片多亮
const TOP: float = -0.45             ## 水面多高
const L_WALL: int = 1024             ## 临街的墙、柱、门板：河面上的天光只照它们，不照人、不照瓦
const L_ROAD: int = 2048             ## 路面、水边的条石：房子的影子把路全盖住了，单给它们一道没有影子的逆光，湿石板才处处有亮粒子
## 每件用什么料，写法和 set.gd 的 NEAR 一样。多两种贴法：lime 白灰墙，照顶点色压暗；worn 瓦，照顶点色长苔。
const PARTS: Dictionary[String, Array] = {
	"road": ["ground", "monastery_stone_floor", 2.4, 0.85, 1.0, 0.25, 0.45],
	"bank": ["tri", "lichen_rock", 1.8, 0.8, 0.9, 0.27, 0.55], "stone": ["tri", "lichen_rock", 1.8, 0.6, 1.1, 0.31, 0.6],
	"timber": ["uv", "rough_wood", 1.0, 0.45, 0.55, 0.2, 0.6], "boards": ["uv", "rough_wood", 1.0, 0.45, 0.60, 0.2, 0.65],
	"doors": ["uv", "rough_wood", 1.0, 0.35, 2.1, 0.2, 0.75], "crate": ["uv", "rough_wood", 1.0, 0.4, 1.3, 0.25, 0.7],
	"lattice": ["uv", "rough_wood", 1.0, 0.4, 0.6, 0.2, 0.7], "shutter": ["uv", "rough_wood", 1.0, 0.4, 0.9, 0.2, 0.7],
	"rafters": ["uv", "rough_wood", 1.0, 0.4, 0.7, 0.21, 0.7], "roof_under": ["uv", "rough_wood", 1.0, 0.3, 0.6, 0.18, 0.8],
	"posts": ["uv", "rough_wood", 1.0, 0.8, 0.6, 0.15, 0.6],
	"lime": ["lime", "worn_mossy_plasterwall", 1.8, 0.2, 1.7, 0.45, 0.85], "reveal": ["tri", "worn_mossy_plasterwall", 1.8, 0.0, 0.8, 0.45, 0.85],
	"roof": ["tri", "lichen_rock", 1.8, 0.8, 0.7, 0.17, 0.5], "tiles": ["worn", "lichen_rock", 1.8, 0.8, 1.9, 0.18, 0.45],
	"eave": ["tri", "lichen_rock", 1.8, 0.8, 1.2, 0.18, 0.45], "ridge": ["tri", "lichen_rock", 1.8, 0.8, 0.7, 0.19, 0.5],
	"clay": ["tri", "lichen_rock", 0.9, 0.8, 0.7, 0.19, 0.4], "plinth": ["tri", "lichen_rock", 1.3, 0.35, 2.3, 0.34, 0.8],
	"lane": ["tri", "lichen_rock", 1.8, 0.6, 1.0, 0.31, 0.6], "flank": ["tri", "lichen_rock", 1.6, 0.5, 0.75, 0.31, 0.8],
}
## 纯色的几件：[多深, 多糙]
const FLAT: Dictionary[String, Array] = {"iron": [0.035, 0.45], "keys": [0.02, 0.5], "rope": [0.10, 0.9], "paper": [0.34, 0.95],
	"dark": [0.012, 0.9], "shell": [0.012, 0.9], "straw": [0.05, 0.9], "straw_dry": [0.24, 0.8]}
## 归哪一层、投不投影子，跟别的件不一样的几样
const WALLS: PackedStringArray = ["lime", "timber", "boards", "doors", "crate", "stone", "clay", "lattice", "paper", "shutter", "iron", "plinth", "straw", "straw_dry"]
const ROADS: PackedStringArray = ["road", "bank", "stone", "ground"]
const NO_SHADOW: PackedStringArray = ["lit", "leak", "road", "ground", "bank", "roof_under", "rafters", "paper", "dark", "lattice", "reveal", "rope"]
## 水边、墙脚的几块散石，和窗下的木桶、竹篮。写法和 set.gd 的 ROCKS 一样
const STONES: Array[Array] = [
	["wooden_bucket_01", "", Vector3(8.9, 0.0, -2.72), Vector3(30, 0, 0), 1.0], ["wicker_basket_02", "", Vector3(13.6, 0.0, -3.4), Vector3(-25, 0, 0), 1.25],
	["rock_moss_set_02", "_rock08", Vector3(-3.0, -0.60, 2.3), Vector3(130, 0, 0), 0.6], ["rock_moss_set_02", "_rock07", Vector3(8.3, -0.66, 2.35), Vector3(75, 0, 0), 0.45],
	["rock_moss_set_02", "_rock09", Vector3(20.8, -0.62, 2.4), Vector3(40, 0, 0), 0.62],
]
const TREES: Array[Array] = [[Vector3(24.0, 0.0, -4.4), 0.0, 1.05], [Vector3(8.6, 1.6, -9.0), 2.2, 1.15]]         ## 缝里、屋后的枯树，残亭那棵挪过来：[放哪, 转多少, 放大几倍]
const TREE_FOOT: Vector3 = Vector3(-9.0, 0.0, -6.2)      ## 那棵树在残亭的包里站在哪

var window: SpotLight3D              ## 窗里照出来的那一片光，带窗框和钥匙的影子


func _init() -> void:
	key = SUN


# ---------------- 房子 ----------------

func _models() -> void:
	var near: Node3D = _load_glb(GLB)
	if near == null:
		_stand_ins()
		return
	near.name = "街"
	add_child(near)
	for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
		_dress(m, str(m.name))
	_far(["tower", "cliff", "valley"])           # 只要峰林：石崖、谷底是残亭的；塔正在重做，等挑定了新样子再放
	_trees()


func _dress(m: MeshInstance3D, n: String) -> void:
	if n.begins_with("b_"):                      # 后一排只当黑影子：不投影子，光照样从缝里进来
		m.material_override = _cloth() if n == "b_cloth" else _plain(0.022, 0.8)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = L_BACK
		return
	if PARTS.has(n):
		m.material_override = _coat(PARTS[n])
	elif FLAT.has(n):
		m.material_override = _plain(FLAT[n][0], FLAT[n][1])
	elif n == "ground":
		m.material_override = _soft_ground()
	elif n in ["lit", "leak"]:
		m.material_override = _glow(n == "leak")
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	if n in ["roof", "shell"]:
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	elif n in NO_SHADOW:
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if n in ["tiles", "eave"]:
		m.layers = L_TILE
	if n in WALLS:
		m.layers = 1 | 2 | L_WALL
	if n in ROADS:
		m.layers |= 1 | 2 | L_ROAD
	if n in ["roof", "tiles", "ridge"]:
		(m.material_override as ShaderMaterial).set_shader_parameter("no_fire", 1.0)       # 灯在窗里，照不到屋面上头


func _trees() -> void:
	var pack: Dictionary[String, Mesh] = _meshes("set.glb")
	for q: Array in TREES:
		for n: String in ["tree", "twigs"]:
			if not pack.has(n):
				continue
			var m: MeshInstance3D = MeshInstance3D.new()
			m.name = n
			m.mesh = pack[n]
			var b: Basis = Basis(Vector3.UP, q[1]).scaled(Vector3.ONE * float(q[2]))
			m.transform = Transform3D(b, TREE_FOOT + (q[0] as Vector3) - b * TREE_FOOT)
			m.material_override = _mat(NEAR["tree"], false) if n == "tree" else _plain(0.02, 0.9)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			m.layers = 1 if n == "tree" else L_TWIG
			add_child(m)


func _stand_ins() -> void:
	_blocks([["路", Vector3(10.0, -0.5, -0.6), Vector3(64.0, 1.0, 4.4)], ["修锁铺", Vector3(6.4, 3.0, -5.9), Vector3(9.4, 6.0, 5.2)], ["客舍", Vector3(18.2, 3.0, -7.2), Vector3(8.0, 6.0, 5.2)]])


func _rocks() -> Array[Array]:
	return STONES


# ---------------- 料子 ----------------

func _coat(q: Array) -> ShaderMaterial:
	if not q[0] in ["lime", "worn"]:
		return _mat(q, false)
	var m: ShaderMaterial = kit._surface(S_LIME if q[0] == "lime" else S_WORN, q[1], Vector3.ONE * float(q[2]))
	m.set_shader_parameter("wet", q[3])
	m.set_shader_parameter("lift", q[4])
	return m


## 坡上的泥地：离得远，凹凸给足了会闪成一片亮点，抢窗子的光。
func _soft_ground() -> ShaderMaterial:
	var m: ShaderMaterial = kit.ground("brown_mud_03", Vector3(3.0, 1.0, 3.0), 0.5, 0.0, 0.16)
	m.set_shader_parameter("lift", 0.7)
	m.set_shader_parameter("rough_mul", 1.5)
	return m


func _plain(tone: float, rough: float) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(tone, tone, tone)
	m.roughness = rough
	m.metallic_specular = 0.25
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## 晒坪上晾的布：雨里湿透了，慢慢地荡，下摆荡得开；逆光透过来一点。
func _cloth() -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = _shader("""
shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform float tone = 0.34;
uniform float wind = 1.0;
varying float ph;
void vertex() {
	float id = floor(UV.x);
	float u = fract(UV.x);
	float low = UV.y * UV.y;
	ph = id * 2.4;
	float gust = 0.6 + 0.4 * sin(TIME * 0.31 + id * 0.35);
	VERTEX.y -= 0.055 * abs(sin(u * 9.42)) * (1.0 - UV.y);                 // 夹子和夹子中间坠下去一点
	VERTEX.z += sin(TIME * 1.05 - VERTEX.x * 0.42 + UV.y * 1.3) * 0.26 * gust * wind * low;
	VERTEX.x += (sin(TIME * 0.8 - VERTEX.x * 0.3 + ph) * 0.14 + 0.10) * low * wind;
	VERTEX.y += (abs(sin(TIME * 1.05 - VERTEX.x * 0.42)) * 0.06 + 0.035 * sin(u * 15.0 + ph)) * low * wind;
}
void fragment() {
	float u = fract(UV.x);
	// 竖褶子：上头给夹子夹着，窄而密；往下散开
	float k = sin(u * 28.3 + ph) * (1.0 - UV.y) * 0.6 + sin(u * 14.0 + ph * 1.7 + sin(TIME * 0.7 + ph) * 0.5 * UV.y) * (0.35 + 0.5 * UV.y);
	float wet = mix(1.0, 0.66, smoothstep(0.45, 1.0, UV.y));
	ALBEDO = vec3(tone) * (0.82 + 0.20 * k) * wet;
	ROUGHNESS = 0.95;
	BACKLIGHT = vec3(0.30) * (0.80 + 0.22 * k) * wet;
}
""")
	return m


## 窗里、门缝里看得见的那片亮：窗里偏下最亮，往四边暗下去。
func _glow(leak: bool) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
uniform float power = 2.6;
uniform vec3 warm : source_color = vec3(1.0, 0.70, 0.36);
uniform vec2 at = vec2(0.42, 0.34);
uniform vec2 fat = vec2(0.9, 1.5);
void fragment() {
	vec2 q = (UV - at) * fat;
	float core = exp(-dot(q, q) * 2.6);
	float flick = 0.94 + 0.04 * sin(TIME * 7.3) + 0.02 * sin(TIME * 17.1);
	ALBEDO = mix(warm * vec3(1.0, 0.86, 0.66), vec3(1.0, 0.80, 0.50), core) * (0.10 + core) * power * flick;
}
""")
	if leak:
		m.set_shader_parameter("power", 1.5)
		m.set_shader_parameter("at", Vector2(0.62, 0.45))
		m.set_shader_parameter("fat", Vector2(1.5, 1.2))
	return m


# ---------------- 草木 ----------------

func _plants() -> void:
	var mesh: Dictionary[String, Mesh] = _meshes("plants.glb")
	if mesh.is_empty():
		return
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 43
	var thick: FastNoiseLite = FastNoiseLite.new()          # 哪儿密哪儿稀
	thick.seed = 11
	thick.frequency = 0.16
	var sh: Shader = _shader(PLANT)
	var tuft: Array[Array] = [[], [], []]
	for i: int in 420:                            # 水边条石的缝里
		var x: float = rng.randf_range(-19.0, 40.0)
		if thick.get_noise_2d(x * 2.6, 60.0) < -0.02:
			continue
		tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, rng.randf_range(-0.30, -0.02), rng.randf_range(1.80, 1.95), rng.randf_range(0.5, 1.0)))
	for i: int in 260:                            # 墙脚
		var x: float = rng.randf_range(-19.0, 40.0)
		if thick.get_noise_2d(x * 1.9, 20.0) < 0.05 or absf(x - 5.6) < 1.0:
			continue
		tuft[rng.randi_range(0, 1)].append(_plant_at(rng, x, -0.02, rng.randf_range(-3.0, -2.72), rng.randf_range(0.5, 0.95)))
	for k: int in 3:
		_scatter("草", mesh.get("tuft_%d" % (k + 1)), tuft[k], _plant_mat(sh, 0.06, 0.5, 0.35))
	# 屋后的坡：成片的芦苇和茅草往上长，把平直的坡沿打散，缝里看进去才有远近
	var reed: Array[Array] = [[], [], [], [], []]
	var grass: Array[Array] = [[], [], []]
	for i: int in 620:
		var x: float = rng.randf_range(-22.0, 46.0)
		var z: float = -8.5 - 26.0 * pow(rng.randf(), 1.4)
		if absf(x - 36.9) < 1.9 or thick.get_noise_2d(x * 0.9, z * 1.6) < -0.05:            # 石阶上不长
			continue
		var back: float = maxf(0.0, -z - 6.5)
		var y: float = -0.06 + 0.10 * back + 0.004 * pow(back, 1.5) + 0.115 * minf(back, 12.0) * smoothstep(27.0, 35.0, x) * (1.0 - smoothstep(13.0, 22.0, back))
		if i % 3 == 0:
			reed[rng.randi_range(0, 4)].append(_plant_at(rng, x, y - 0.1, z, rng.randf_range(0.45, 0.80)))
		else:
			grass[rng.randi_range(0, 2)].append(_plant_at(rng, x, y - 0.08, z, rng.randf_range(0.5, 1.0)))
	for k: int in 3:
		_scatter("坡上的茅草", mesh.get("grass_%d" % (k + 1)), grass[k], _plant_mat(sh, 0.04, 0.5, 0.8), L_BACK)
	for k: int in 5:
		_scatter("坡上的芦苇", mesh.get("reed_%d" % (k + 1)), reed[k], _plant_mat(sh, 0.06, 0.6, 1.0), L_BACK)
	var near: Array[Array] = [[], [], [], [], []]   # 水里的芦苇：两头几丛，压住画面边
	for q: Array in [[-15.0, 4.6, 7], [-16.4, 6.6, 4], [34.6, 4.8, 7], [36.2, 6.4, 5]]:
		for i: int in int(q[2]):
			near[rng.randi_range(0, 4)].append(_plant_at(rng, q[0] + rng.randfn(0.0, 0.6), TOP - 0.12, q[1] + rng.randf_range(-0.6, 0.6), rng.randf_range(0.7, 1.0)))
	for k: int in 5:
		_scatter("近处的芦苇", mesh.get("reed_%d" % (k + 1)), near[k], _plant_mat(sh, 0.018, 0.22, 1.0))


# ---------------- 水、灯、雾 ----------------

func _water() -> void:
	_pond(TOP, 1.9)


## 残亭檐下那盏风灯，街上没有。
func _props() -> void:
	pass


## 每座房子的前檐往下滴水。檐口两头翘、中间沉，跟 street_kit.py 的 roof() 一样。
func _drips() -> void:
	if not FileAccess.file_exists(EAVES):
		return
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 9
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(EAVES))
	for q: Array in info["roofs"]:                # [从 x, 到 x, 多高, z 几]
		var x: float = q[0] + 0.12
		while x < q[1] - 0.1:
			var u: float = (x - q[0]) / (q[1] - q[0])
			var top: float = q[2] + 0.38 * pow(absf(2.0 * u - 1.0), 3.0) - 0.06 * sin(PI * u) - 0.20
			for k: int in 2:
				var beat: Vector2 = Vector2(rng.randf(), rng.randf_range(1.25, 2.6))
				_drop(st, rng, beat, Vector3(x + rng.randf_range(-0.03, 0.03), top, q[3] + rng.randf_range(-0.12, 0.24)), 0.0)
			x += 0.235
	_hang_drips(st, AABB(Vector3(-20, -0.2, -10), Vector3(60, 7.5, 11)), WIN + Vector3(0.0, 0.0, 0.5), 0.42)


func _process(dt: float) -> void:
	super(dt)
	if window != null:                            # 窗里照出来的跟窗口那一团是同一个灯芯，一起晃
		window.light_energy = WINDOW * lamps[0].light_energy / LAMP


func _lights() -> void:
	_key_light(0.5)
	# 两道天光都很弱，没有影子：一道贴着墙面扫过去，把底下那层白灰墙从黑里托出来，人走过去才看得见；一道只照路
	_sky_light("墙上的天光", SKY_SIDE, 0.95, 0.6, L_WALL)
	_sky_light("路上的天光", SKY_ROAD, 0.60, 0.35, L_ROAD)
	# 窗口外头一团暖：照亮窗边的白灰墙、撑开的窗板底、窗台底下的箱子
	var lamp: OmniLight3D = OmniLight3D.new()
	lamp.name = "窗口的暖"
	lamp.position = WIN + Vector3(0.0, 0.05, 0.42)
	lamp.light_color = Color(1.0, 0.66, 0.30)
	lamp.light_energy = LAMP
	lamp.omni_range = 4.2
	lamp.omni_attenuation = 1.5
	lamp.light_size = 0.05
	lamp.light_volumetric_fog_energy = 0.6
	lamp.shadow_enabled = true                   # 不投影子的话，光会穿过楼板，把楼上那层板子的边也照亮
	lamp.light_cull_mask = 0xFFFFF & ~(L_TWIG | L_TILE)
	add_child(lamp)
	lamps.append(lamp)
	casts.append(lamp)
	# 屋里那盏灯从窗口照出来的一片：落在路上，带着窗框、钥匙的影子
	window = SpotLight3D.new()
	window.name = "窗里照出来的"
	add_child(window)
	window.look_at_from_position(WIN + Vector3(-0.1, 0.75, -1.25), Vector3(10.35, -0.1, -0.2))
	window.light_color = Color(1.0, 0.66, 0.30)
	window.light_energy = WINDOW
	window.spot_range = 9.0
	window.spot_angle = 34.0
	window.spot_attenuation = 1.2
	window.light_volumetric_fog_energy = 2.5
	window.shadow_enabled = true
	window.shadow_bias = 0.04
	window.shadow_blur = 1.4
	window.light_cull_mask = 0xFFFFF & ~(L_TWIG | L_TILE)
	window.shadow_caster_mask = 0xFFFFF & ~L_TILE
	casts.append(window)
	# 灯晕：只照雾
	halo = OmniLight3D.new()
	halo.name = "灯晕"
	halo.position = WIN + Vector3(0.0, 0.0, 0.35)
	halo.light_color = Color(1.0, 0.64, 0.22)
	halo.light_energy = 1.0
	halo.light_volumetric_fog_energy = 9.0
	halo.light_cull_mask = 0
	halo.omni_range = 4.2
	halo.omni_attenuation = 1.0
	halo.shadow_enabled = false
	add_child(halo)


## 一道没有影子、不照雾的天光，只照 on 这一层。
func _sky_light(n: String, dir: Vector3, power: float, shine: float, on: int) -> void:
	var l: DirectionalLight3D = DirectionalLight3D.new()
	l.name = n
	add_child(l)
	l.look_at_from_position(Vector3.ZERO, dir)
	l.light_energy = power
	l.light_specular = shine
	l.light_volumetric_fog_energy = 0.0
	l.light_cull_mask = on
	l.shadow_enabled = false


func _fogs() -> Array[Array]:
	return [
		["后雾", Vector3(8, 9.0, -46.0), Vector3(260, 40, 70), 0.0080, 0.66, 9.0, 0.35, 1000.0],
		["街上的潮气", Vector3(11.0, 1.1, -1.95), Vector3(62.0, 3.4, 2.5), 0.085, 0.9, 1.1, 0.5, 1.6],         # 贴着墙脚，人身后
		["地气", Vector3(8, 2.2, -13.0), Vector3(260, 8.0, 12.0), 0.050, 0.9, 2.5, 0.5, 5.0],                    # 屋后、巷子里
	]
