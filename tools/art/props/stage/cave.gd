extends "res://main.gd"
## 地底的场面：和看样台是同一个台子、同一套胶片，只换空气和光。没有天，头顶一道裂口漏下一柱光，照在后头的潮气里，
## 人就站在那片亮前头；水面映着它。别处黑到底。只是看地底那些件用的，不是游戏里的房间。
## 用法跟 shot.sh 一样，前头加 SCENE=cave：SCENE=cave stage/shot.sh 清单 出图文件夹
## 清单里另外认得几样：
##   air：{"beam": [光柱落在哪 x, z], "from": [光从哪儿来 x, y, z], "power": 多亮, "wide": 光柱多宽（度）, "haze": 潮气多浓, "low": 四下里多暗}
##   rocks：[[x, y, z, 宽, 高, 厚], …] 垫在后头、头顶上的黑石头，只挡光、只当影子，不是资产
##   water：[[x0, x1, z0, z1, y], …] 平着的水面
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
	var from: Array = q.get("from", [1.5, 12.0, -8.0])
	beam = SpotLight3D.new()
	beam.light_energy = float(q.get("power", 60.0))
	beam.light_volumetric_fog_energy = float(q.get("shaft", 1.6))
	beam.spot_range = 30.0
	beam.spot_attenuation = 0.6
	beam.spot_angle = float(q.get("wide", 14.0))
	beam.spot_angle_attenuation = 0.55
	beam.light_size = 0.12
	beam.shadow_enabled = true
	beam.shadow_bias = 0.04
	beam.shadow_blur = 1.4
	add_child(beam)
	beam.look_at_from_position(Vector3(from[0], from[1], from[2]), Vector3(at[0], 0.0, at[1]), Vector3.FORWARD)
	# 光柱落地以后散开的那点亮：一盏很软的灯，照不出影子
	var spill: OmniLight3D = OmniLight3D.new()
	spill.light_energy = float(q.get("spill", 1.1))
	spill.light_volumetric_fog_energy = float(q.get("spill_fog", 0.6))
	spill.omni_range = float(q.get("spill_far", 15.0))
	spill.omni_attenuation = 1.1
	spill.position = Vector3(at[0], float(q.get("spill_y", 1.6)), at[1])
	spill.shadow_enabled = true
	spill.shadow_blur = 2.0
	add_child(spill)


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
void fog() {
	float edge = smoothstep(0.0, 1.0, clamp(-SDF / 3.0, 0.0, 1.0));
	float low = mix(1.7, 0.75, smoothstep(0.0, 5.0, WORLD_POSITION.y));
	DENSITY = density * edge * low;
	ALBEDO = vec3(0.9);
}
"""
	var v: FogVolume = FogVolume.new()
	v.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
	v.position = Vector3(0.0, 5.0, -9.0)
	v.size = Vector3(60.0, 18.0, 17.0)
	var fm: ShaderMaterial = ShaderMaterial.new()
	fm.shader = sh
	fm.set_shader_parameter("density", haze)
	v.material = fm
	add_child(v)
	air_box = v

var air_box: FogVolume


func _land(q: Dictionary) -> void:
	if not q.is_empty() and q.get("tex", "") != "" and (q.get("path", false) or q.get("back", false) or q.get("bank", false)):
		super._land(q)
	for r: Array in cave.get("rocks", []):
		_lump(r)
	for r: Array in cave.get("water", []):
		var pm: PlaneMesh = PlaneMesh.new()
		pm.size = Vector2(r[1] - r[0], r[3] - r[2])
		var m: MeshInstance3D = MeshInstance3D.new()
		m.mesh = pm
		m.position = Vector3((r[0] + r[1]) * 0.5, r[4], (r[2] + r[3]) * 0.5)
		m.material_override = _wet()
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
		_wet_mat.set_shader_parameter("ripple", 0.15)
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
			for i: int in m.mesh.get_surface_count():
				m.set_surface_override_material(i, _wet())


## 垫着的黑石头：一块凹凸不平的板，只挡光、只当影子
func _lump(r: Array) -> void:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_CELLULAR
	n.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	n.frequency = 0.45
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
		md.set_vertex(i, md.get_vertex(i) + (md.get_vertex(i) * Vector3(0.3, 1, 1)).normalized() * k * 0.55)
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
	m.add_to_group("地")
	add_child(m)
