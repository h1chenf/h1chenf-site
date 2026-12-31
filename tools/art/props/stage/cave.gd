extends "res://main.gd"
## 地底的场面：和看样台是同一个台子、同一套胶片，只换空气和光。没有天，头顶一道裂口漏下一柱光，照在后头的潮气里，
## 人就站在那片亮前头；水面映着它。别处黑到底。只是看地底那些件用的，不是游戏里的房间。
## 用法跟 shot.sh 一样，前头加 SCENE=cave：SCENE=cave stage/shot.sh 清单 出图文件夹
## 清单里另外认得几样：
##   air：{"beams": [{"from": [光从哪儿来 x, y, z], "to": [照到哪 x, y, z], "power": 多亮, "wide": 光柱多宽（度）, "shaft": 潮气里显多少}, …], "haze": 潮气多浓, "thick": [贴着地的浓几倍, 五米高往上浓几倍]（不写 1.7、0.75）, "fog_z": [潮气从 z 几, 到 z 几], "low": 四下里多暗,
##        "beam": [光柱落在哪 x, z] 只有一柱的简单写法；"spill" 开头的几样是光落地以后散开的那点亮}
##        一盏灯里写 "dry": true 就不照水面；写 "ripple": 几成（0 到 1）就带着水纹：从水沿前头往上照洞顶，像水面反上来的光；"fall" 离灯越远暗得越快（不写 0.6，真的灯是 2：窄处亮、底下淡）；"gloss" 湿石头上的亮点留几成，"blur" 影子边多软（1.4 是一盏灯，水面那么大一片光写 5）
##   rocks：[[x, y, z, 宽, 高, 厚, 随机数, 两头参差几成], …] 垫在后头、头顶上的黑石头，只挡光、只当影子，不是资产。后两样可以不写
##   water：[[x0, x1, z0, z1, y], …] 平着的水面
##   land 里多一样 "mirror"：水面映得多亮（不写 0.85）。映着亮的地方要在 3 到 4 格，跟岸上的地（1 到 2 格）分得开
##   件里写 "water": true 的，整件当水面画

const WATER: Shader = preload("res://shade/water.gdshader")
var beam: SpotLight3D


func _ready() -> void:
	var got: Dictionary = {}
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--spec="):
			got = JSON.parse_string(FileAccess.get_file_as_string(a.trim_prefix("--spec=")))
	cave = got
	super._ready()

var cave: Dictionary = {}


## 镜头里写 "left": true，人就朝左站
func _aim(s: Dictionary) -> void:
	super._aim(s)
	if hero != null:
		hero.rotation.y = PI if s.get("left", false) else 0.0


func _air() -> void:
	super._air()
	var q: Dictionary = cave.get("air", {})
	var low: float = q.get("low", 0.016)
	var sm: ShaderMaterial = env.sky.sky_material
	sm.set_shader_parameter("low", low)
	sm.set_shader_parameter("high", low * 0.5)
	sm.set_shader_parameter("glow", low * 0.8)
	env.fog_light_energy = low
	env.fog_enabled = false
	env.volumetric_fog_ambient_inject = 0.0
	env.volumetric_fog_length = 60.0
	env.volumetric_fog_anisotropy = 0.35


func _lights() -> void:
	super._lights()
	sun.visible = false
	var q: Dictionary = cave.get("air", {})
	var at: Array = q.get("beam", [-1.5, -6.0])
	for b: Dictionary in q.get("beams", [{"from": q.get("from", [1.5, 12.0, -8.0]), "to": [at[0], 0.0, at[1]], "power": q.get("power", 60.0), "wide": q.get("wide", 14.0), "shaft": q.get("shaft", 1.6)}]):
		beam = SpotLight3D.new()
		beam.light_energy = float(b.get("power", 60.0))
		beam.light_volumetric_fog_energy = float(b.get("shaft", 1.6))
		beam.spot_range = 34.0
		beam.spot_attenuation = float(b.get("fall", 0.6))
		beam.spot_angle = float(b.get("wide", 14.0))
		beam.spot_angle_attenuation = float(b.get("soft", 0.55))
		beam.light_size = float(b.get("size", 0.12))
		beam.light_specular = float(b.get("gloss", 1.0))
		beam.shadow_enabled = true
		beam.shadow_bias = 0.04
		beam.shadow_blur = float(b.get("blur", 1.4))
		if b.get("dry", false):
			beam.light_cull_mask = 1
		if b.has("ripple"):
			beam.light_projector = _ripple(float(b["ripple"]))
		add_child(beam)
		var f: Array = b["from"]
		var t: Array = b["to"]
		beam.look_at_from_position(Vector3(f[0], f[1], f[2]), Vector3(t[0], t[1], t[2]), Vector3.FORWARD)
	# 光柱落地以后散开的那点亮：一盏很软的灯，照不出影子
	var spill: OmniLight3D = OmniLight3D.new()
	spill.light_energy = float(q.get("spill", 1.1))
	spill.light_volumetric_fog_energy = float(q.get("spill_fog", 0.6))
	spill.omni_range = float(q.get("spill_far", 15.0))
	spill.omni_attenuation = 1.1
	spill.light_specular = float(q.get("spill_gloss", 1.0))
	spill.light_cull_mask = 1                                     # 不照水面：平水面会把这盏灯映成一粒圆亮点，像颗铬球
	spill.position = Vector3(at[0], float(q.get("spill_y", 1.6)), at[1])
	spill.shadow_enabled = true
	spill.shadow_blur = 2.0
	add_child(spill)


## 水纹：一格一格的亮网，边上亮、当中暗，揉弯了。how 是亮暗差几成
func _ripple(how: float) -> ImageTexture:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_CELLULAR
	n.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	n.frequency = 0.030
	n.domain_warp_enabled = true
	n.domain_warp_amplitude = 26.0
	n.domain_warp_frequency = 0.014
	var slow: FastNoiseLite = FastNoiseLite.new()
	slow.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	slow.frequency = 0.009
	var img: Image = Image.create_empty(384, 384, false, Image.FORMAT_L8)
	for y: int in 384:
		for x: int in 384:
			var d: float = clampf((n.get_noise_2d(x, y * 1.9) + 1.0) * 1.1, 0.0, 1.0)              # 0 在网的线上
			var line: float = pow(1.0 - d, 5.0) * smoothstep(-0.35, 0.45, slow.get_noise_2d(x, y))
			img.set_pixel(x, y, Color.from_hsv(0, 0, clampf(lerpf(1.0, 0.42 + 0.95 * line, how), 0.0, 1.0)))
	return ImageTexture.create_from_image(img)


func _mist() -> void:
	super._mist()
	for v: Node in find_children("*", "FogVolume", true, false):
		(v as Node3D).visible = false
	damp.visible = false
	var haze: float = cave.get("air", {}).get("haze", 0.030)
	var sh: Shader = Shader.new()
	sh.code = """
shader_type fog;
uniform float density = 0.03;
uniform vec2 thick = vec2(1.7, 0.75);
void fog() {
	float edge = smoothstep(0.0, 1.0, clamp(-SDF / 3.0, 0.0, 1.0));
	float low = mix(thick.x, thick.y, smoothstep(0.0, 5.0, WORLD_POSITION.y));
	DENSITY = density * edge * low;
	ALBEDO = vec3(0.9);
}
"""
	var v: FogVolume = FogVolume.new()
	v.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
	var span: Array = cave.get("air", {}).get("fog_z", [-17.5, -0.5])         # 潮气从多远到多近
	v.position = Vector3(0.0, 5.0, (span[0] + span[1]) * 0.5)
	v.size = Vector3(60.0, 18.0, span[1] - span[0])
	var fm: ShaderMaterial = ShaderMaterial.new()
	fm.shader = sh
	fm.set_shader_parameter("density", haze)
	var thick: Array = cave.get("air", {}).get("thick", [1.7, 0.75])
	fm.set_shader_parameter("thick", Vector2(thick[0], thick[1]))
	v.material = fm
	add_child(v)
	air_box = v

var air_box: FogVolume


func _land(q: Dictionary) -> void:
	var mine: Dictionary = {"path": false, "back": false, "bank": false, "water": false}       # 地底自己带地，要哪一样在清单的 land 里写上
	mine.merge(q, true)
	super._land(mine)
	if water != null:
		water.mat.set_shader_parameter("ripple", float(cave.get("air", {}).get("drip", 0.0)))          # 洞里不下雨：水面上没有雨圈
		water.mat.set_shader_parameter("gain", float(mine.get("mirror", 0.85)))
		water.env.volumetric_fog_enabled = true                   # 地底亮的全是潮气里那柱光，倒影那一遍也得算上，不然水是死黑的
	for r: Array in cave.get("rocks", []):
		_lump(r)
	for r: Array in cave.get("water", []):
		var pm: PlaneMesh = PlaneMesh.new()
		pm.size = Vector2(r[1] - r[0], r[3] - r[2])
		var m: MeshInstance3D = MeshInstance3D.new()
		m.mesh = pm
		m.position = Vector3((r[0] + r[1]) * 0.5, r[4], (r[2] + r[3]) * 0.5)
		m.material_override = _wet()
		m.layers = 2
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.add_to_group("地")
		add_child(m)


var _wet_mat: ShaderMaterial


func _wet() -> ShaderMaterial:
	if _wet_mat == null:
		_wet_mat = ShaderMaterial.new()
		_wet_mat.shader = WATER
		_wet_mat.set_shader_parameter("waves", _waves())
		_wet_mat.set_shader_parameter("wave", 0.10)
		_wet_mat.set_shader_parameter("ripple", 0.0)          # 洞里不下雨
		_wet_mat.set_shader_parameter("body", Color(0.02, 0.02, 0.02))
	return _wet_mat


func _waves() -> NoiseTexture2D:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = 0.012
	n.fractal_octaves = 3
	var t: NoiseTexture2D = NoiseTexture2D.new()
	t.width = 256
	t.height = 256
	t.seamless = true
	t.as_normal_map = true
	t.bump_strength = 4.0
	t.noise = n
	return t


func _put(it: Dictionary) -> void:
	super._put(it)
	if it.get("water", false):
		var root: Node = get_child(get_child_count() - 1)
		for m: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			m.remove_from_group("件")
			m.add_to_group("地")
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			m.layers = 2
			for i: int in m.mesh.get_surface_count():
				m.set_surface_override_material(i, _wet())


## 垫着的黑石头：一块凹凸不平的板，只挡光、只当影子
func _lump(r: Array) -> void:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_CELLULAR
	n.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	n.frequency = 0.45
	var soft: FastNoiseLite = FastNoiseLite.new()
	soft.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	soft.frequency = 0.05
	soft.seed = int(r[6]) if r.size() > 6 else int(absf(r[0] * 31.0 + r[1] * 7.0))
	var rag: float = float(r[7]) if r.size() > 7 else 1.0              # 两头参差几成：两块对着夹出一道口子的，写小一点
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(r[3], r[4], r[5])
	bm.subdivide_width = clampi(int(r[3] * 5), 1, 120)
	bm.subdivide_height = clampi(int(r[4] * 5), 1, 80)
	bm.subdivide_depth = clampi(int(r[5] * 3), 1, 40)
	var am: ArrayMesh = ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, bm.get_mesh_arrays())
	var md: MeshDataTool = MeshDataTool.new()
	md.create_from_surface(am, 0)
	for i: int in md.get_vertex_count():
		var p: Vector3 = md.get_vertex(i) + Vector3(r[0], r[1], r[2])
		var k: float = n.get_noise_3dv(p) * 0.9 + n.get_noise_3dv(p * 2.7) * 0.35
		var v: Vector3 = md.get_vertex(i)
		var end: float = smoothstep(0.35, 0.5, absf(v.x) / float(r[3])) * signf(v.x)              # 两头：一层出来一层进去，不是一刀切的方头
		var step_: float = soft.get_noise_2d(floorf(p.y * 1.7 + soft.get_noise_2d(p.x, p.z) * 1.5) * 13.7, p.z * 2.0) * 1.6 + soft.get_noise_2d(p.y * 9.0, p.z * 5.0) * 0.7
		step_ *= rag
		var lip: float = soft.get_noise_2d(p.x * 6.0, p.z * 4.0 + 50.0) * 0.8 + soft.get_noise_2d(floorf(p.x * 1.1) * 9.0, 7.0) * 0.55                # 上下的边：高高低低
		md.set_vertex(i, v + (v * Vector3(0.3, 1, 1)).normalized() * k * 0.55 + Vector3(end * step_, lip * signf(v.y) * smoothstep(0.3, 0.5, absf(v.y) / float(r[4])), 0.0))
	am.clear_surfaces()
	md.commit_to_surface(am)
	var st: SurfaceTool = SurfaceTool.new()
	st.create_from(am, 0)
	st.generate_normals()
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position = Vector3(r[0], r[1], r[2])
	var d: StandardMaterial3D = StandardMaterial3D.new()
	d.albedo_color = Color(0.09, 0.09, 0.09)
	d.roughness = 0.85
	m.material_override = d
	m.layers = 2                                                  # 水面反上来的光（"dry"）不照它：它只当黑影子
	m.add_to_group("地")
	add_child(m)
