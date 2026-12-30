extends Node3D
## 残石古亭试验房的布景：亭子、路、水田、远山、灯、逆光、雾。只管画面，不管能站哪、怎么打。
## 米；打斗的面 z = 0，镜头在 +z 那头；路面 y = 0；亭子正中 x = 0。
## 素材不在仓库里（rooms/film/assets/），不在的时候用纯色方块顶着，房间照样搭得起来。
##
## 画面的规矩（主美定的）：
##   颜色只从火来。石头木头都是灰的，天光和雾不带颜色，只有油灯是暖的。
##   主角是全画面最黑的东西，他身后从脚到头顶那条带不暗过 2 格（docs/08 的 0 到 10）。
##   亮的只有一处：亭子里那盏灯。冷光是从塌掉的屋角和后坡的破洞漏下来的，比灯暗。
##   前景只压左右两头和画面底下，不进中间打斗的地方。

const ASSETS: String = "res://rooms/film/assets/"
const Kit: GDScript = preload("res://rooms/film/kit.gd")
const WATER_Y: float = -0.55

## 逆光从右后上方来：往左 0.45、往下 0.55、往镜头 0.70
const KEY_DIR: Vector3 = Vector3(-0.45, -0.55, 0.70)
const LAMP_AT: Vector3 = Vector3(-0.6, 2.5, -3.2)
const LAMP_COLOR: Color = Color(1.0, 0.66, 0.30)

## 每个件什么底色、多糙。底色是没打灯时的深浅（线性值），docs/08 要求先成立再叠灯。
const LOOK: Dictionary[String, Array] = {
	"road": [0.050, 0.13], "ground": [0.040, 0.85], "bank": [0.050, 0.6], "paddy_bed": [0.01, 0.9],
	"platform": [0.085, 0.5], "paving": [0.095, 0.4], "steps": [0.09, 0.42], "benches": [0.09, 0.5], "bases": [0.085, 0.5],
	"columns": [0.050, 0.55], "beams": [0.042, 0.6], "rafters": [0.040, 0.65],
	"roof": [0.030, 0.55], "roof_under": [0.030, 0.8], "tiles": [0.034, 0.45], "eave": [0.034, 0.45], "ridge": [0.036, 0.5],
	"debris": [0.040, 0.8], "stele": [0.075, 0.6], "tree": [0.022, 0.8],
}

## 远处的石头：[石头多深, 长树的地方多深]
const FAR_LOOK: Dictionary[String, Array] = {
	"cliff": [0.030, 0.010], "karst_1": [0.075, 0.020], "karst_2": [0.085, 0.030], "karst_3": [0.10, 0.04],
	"tower": [0.42, 0.42], "valley": [0.035, 0.02],
}

var sun: DirectionalLight3D
var lamp: OmniLight3D
var lamps: Array[OmniLight3D] = []
var env: Environment
var kit: Kit
var water: Node3D


func build() -> void:
	kit = Kit.new()
	_air()
	_models()
	_water()
	_lights()
	_fog()


# ---------------- 天、空气、后期 ----------------

func _air() -> void:
	env = Environment.new()
	var sky: Sky = Sky.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader("""
shader_type sky;
uniform vec3 toward;                 // 朝着光看是哪个方向
uniform float low = 0.130;           // 贴着地平线那片雾多亮
uniform float high = 0.030;          // 头顶多暗
uniform float glow = 0.11;
void sky() {
	float up = clamp(EYEDIR.y, -0.3, 1.0);
	float t = smoothstep(0.10, 0.75, up);        // 画面里只看得见 7 度以内，这一截不变暗
	float c = mix(low, high, t) * (1.0 - 0.9 * smoothstep(0.0, 0.14, up) * 0.22);
	float g = max(dot(normalize(EYEDIR), normalize(toward)), 0.0);
	c += glow * pow(g, 4.0);
	COLOR = vec3(c);
}
""")
	sm.set_shader_parameter("toward", -KEY_DIR.normalized())
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 4.0
	# 体积雾、屏幕反射、暗缝开不开由 look.gd 管，这里只给数
	env.ssao_radius = 0.7
	env.ssao_intensity = 2.2
	env.ssao_power = 1.6
	env.ssr_max_steps = 96
	env.ssr_fade_in = 0.1
	env.ssr_fade_out = 3.0
	env.ssr_depth_tolerance = 0.5
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color(1, 1, 1)
	env.fog_light_energy = 0.130
	env.fog_sun_scatter = 0.06
	env.fog_density = 0.86
	env.fog_depth_begin = 40.0
	env.fog_depth_end = 1600.0
	env.fog_depth_curve = 0.62
	env.fog_sky_affect = 1.0                    # 天也算在雾里，不然远山比天还白
	env.fog_aerial_perspective = 0.0
	env.volumetric_fog_density = 0.0
	env.volumetric_fog_albedo = Color(1, 1, 1)
	env.volumetric_fog_length = 110.0
	env.volumetric_fog_detail_spread = 0.9
	env.volumetric_fog_anisotropy = 0.55
	env.volumetric_fog_ambient_inject = 0.35
	env.volumetric_fog_gi_inject = 0.0
	env.volumetric_fog_sky_affect = 1.0
	env.volumetric_fog_temporal_reprojection_enabled = true
	var we: WorldEnvironment = WorldEnvironment.new()
	we.name = "空气"
	we.environment = env
	add_child(we)


# ---------------- 模型 ----------------

func _models() -> void:
	var scene: Node3D = _load_glb(ASSETS + "set.glb")
	if scene == null:
		_stand_ins()
		return
	scene.name = "亭"
	add_child(scene)
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		m.material_override = _surface(str(m.name))
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if str(m.name) in ["roof", "roof_under", "eave", "debris"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	var far: Node3D = _load_glb(ASSETS + "far.glb")
	if far == null:
		return
	far.name = "远处"
	add_child(far)
	for m: MeshInstance3D in far.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		m.material_override = _rock(FAR_LOOK.get(n, [0.09, 0.02]))
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if n == "cliff" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.extra_cull_margin = 16.0


## 山石：顶点色的红色那一路是“长没长树”，长了的地方黑。
func _rock(look: Array) -> ShaderMaterial:
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader("""
shader_type spatial;
uniform float rock = 0.09;
uniform float veg = 0.02;
void fragment() {
	ALBEDO = vec3(mix(rock, veg, COLOR.r));
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
}
""")
	sm.set_shader_parameter("rock", look[0])
	sm.set_shader_parameter("veg", look[1])
	return sm


## 每个件用哪套扫描贴图：[套名, 一张铺几米, 明暗乘几, 淋湿几成, 凹凸]
const SKIN: Dictionary[String, Array] = {
	"road": ["monastery_stone_floor", 1.8, 0.75, 0.9, 1.0], "ground": ["brown_mud_03", 1.6, 0.6, 0.7, 1.0], "bank": ["lichen_rock", 1.6, 0.7, 0.8, 1.0], "paddy_bed": ["brown_mud_03", 1.6, 0.2, 1.0, 0.5],
	"platform": ["lichen_rock", 1.6, 0.8, 0.6, 1.0], "paving": ["large_grey_tiles", 2.4, 0.8, 0.75, 1.0], "steps": ["lichen_rock", 1.4, 0.85, 0.7, 1.0], "benches": ["lichen_rock", 1.2, 0.8, 0.5, 1.0], "bases": ["lichen_rock", 0.9, 0.8, 0.5, 1.0],
	"columns": ["rough_wood", 0.8, 0.55, 0.4, 1.0], "beams": ["rough_wood", 0.8, 0.5, 0.35, 1.0], "rafters": ["rough_wood", 0.6, 0.5, 0.3, 1.0],
	"roof": ["grey_roof_tiles", 1.5, 0.45, 0.7, 0.6], "roof_under": ["rough_wood", 0.9, 0.4, 0.2, 1.0], "tiles": ["grey_roof_tiles", 0.8, 0.5, 0.75, 0.6], "eave": ["grey_roof_tiles", 0.8, 0.5, 0.75, 0.6], "ridge": ["grey_roof_tiles", 0.9, 0.5, 0.7, 0.6],
	"debris": ["rough_wood", 0.7, 0.5, 0.6, 1.0], "stele": ["lichen_rock", 1.1, 0.7, 0.6, 1.0], "tree": ["chinese_cedar_bark", 1.0, 0.35, 0.5, 1.0],
}


func _surface(part: String) -> Material:
	if part == "road":
		var g: ShaderMaterial = kit.ground("monastery_stone_floor", Vector3(2.0, 1.0, 5.0), 0.9, 0.5, 0.4)
		g.set_shader_parameter("lift", 0.8)
		return g
	var q: Array = SKIN.get(part, ["lichen_rock", 1.6, 0.7, 0.5, 1.0])
	var m: ShaderMaterial = kit.metric(q[0], q[1], q[3])
	m.set_shader_parameter("lift", q[2])
	m.set_shader_parameter("bump", q[4])
	return m


## 素材不在的时候：几块同样大小的方块，只为了房间搭得起来、自检不报错。
func _stand_ins() -> void:
	for it: Array in [["地", Vector3(0, -0.5, -6.0), Vector3(90, 1, 17)], ["台基", Vector3(0, 0.225, -3.8), Vector3(10.6, 0.45, 5.7)], ["顶", Vector3(0, 5.0, -3.8), Vector3(11.4, 2.6, 6.6)]]:
		var b: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = it[2]
		b.mesh = bm
		b.name = it[0]
		b.position = it[1]
		b.material_override = _surface("platform")
		add_child(b)


func _load_glb(path: String) -> Node3D:
	if ResourceLoader.exists(path):
		var ps: PackedScene = load(path) as PackedScene
		if ps != null:
			return ps.instantiate() as Node3D
	var file: String = ProjectSettings.globalize_path(path)
	if not FileAccess.file_exists(file):
		return null
	var doc: GLTFDocument = GLTFDocument.new()
	var st: GLTFState = GLTFState.new()
	if doc.append_from_file(file, st) != OK:
		return null
	return doc.generate_scene(st) as Node3D


# ---------------- 水田 ----------------

func _water() -> void:
	water = kit.water(WATER_Y, 2.7, 18.0, env)
	add_child(water)


# ---------------- 灯 ----------------

func _lights() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "逆光"
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, KEY_DIR)
	sun.light_color = Color(1, 1, 1)
	sun.light_energy = 1.7
	sun.light_specular = 1.0
	sun.light_volumetric_fog_energy = 1.2
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 1.3
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 80.0
	sun.directional_shadow_fade_start = 0.95
	lamp = OmniLight3D.new()
	lamp.name = "灯"
	lamp.position = LAMP_AT
	lamp.light_color = LAMP_COLOR
	lamp.light_energy = 9.0
	lamp.omni_range = 6.5
	lamp.omni_attenuation = 2.2
	lamp.light_size = 0.05
	lamp.light_specular = 1.0
	lamp.light_volumetric_fog_energy = 1.2
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.04
	lamp.shadow_blur = 1.6
	lamp.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	add_child(lamp)
	lamps.append(lamp)
	# 灯的样子先用一个纸罩顶着，等换上扫描的木灯笼。罩子是全画面最亮的一块。
	var shade: MeshInstance3D = MeshInstance3D.new()
	shade.name = "灯罩"
	var cm: CylinderMesh = CylinderMesh.new()
	cm.top_radius = 0.085
	cm.bottom_radius = 0.105
	cm.height = 0.30
	cm.radial_segments = 8
	shade.mesh = cm
	var fm: StandardMaterial3D = StandardMaterial3D.new()
	fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fm.albedo_color = Color(1.0, 0.80, 0.50) * 5.0
	shade.material_override = fm
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lamp.add_child(shade)
	for it: Array in [[0.19, 0.022, 0.125], [-0.19, 0.022, 0.12]]:
		var cap: MeshInstance3D = MeshInstance3D.new()
		var c2: CylinderMesh = CylinderMesh.new()
		c2.top_radius = it[2]
		c2.bottom_radius = it[2]
		c2.height = it[1] * 2.0
		c2.radial_segments = 8
		cap.mesh = c2
		cap.position.y = it[0]
		cap.material_override = _surface("beams")
		lamp.add_child(cap)
	var cord: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(0.012, 1.0, 0.012)
	cord.mesh = bm
	cord.position.y = 0.21 + 0.5
	cord.material_override = _surface("beams")
	lamp.add_child(cord)


# ---------------- 雾 ----------------

func _fog() -> void:
	# 雾只放在人身后，镜头到人之间是清的，不然主角发灰
	_fog_box("身后的雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0065)
	_fog_box("亭里的潮气", Vector3(0.5, 2.6, -3.6), Vector3(13, 5.4, 7.5), 0.022)
	_fog_box("贴地的雾", Vector3(0, 0.1, -13.5), Vector3(260, 2.6, 11.0), 0.085)


func _fog_box(n: String, at: Vector3, size: Vector3, density: float) -> FogVolume:
	var v: FogVolume = FogVolume.new()
	v.name = n
	v.size = size
	v.position = at
	var m: FogMaterial = FogMaterial.new()
	m.density = density
	m.albedo = Color(1, 1, 1)
	m.edge_fade = 0.35
	v.material = m
	add_child(v)
	return v


func _shader(code: String) -> Shader:
	var s: Shader = Shader.new()
	s.code = code
	return s
