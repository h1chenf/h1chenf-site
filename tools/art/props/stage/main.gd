extends Node3D
## 资产看样台：只为了看一件东西好不好，不是游戏里的房间，也不放进任何地图。
## 光、天、雾、胶片后期照残石古亭试验房那一套（主美定的光、技术美术的着色器），去掉亭子，换成一块湿地。
##
## 用法：godot --path tools/art/props/stage --rendering-method forward_plus --rendering-driver vulkan --resolution 1920x1080 --fixed-fps 60 -- --spec=<清单.json> --out=<文件夹>
## 清单：{"items": [{…}], "shots": [{…}], "ground": "套名"}
##   ground_y、ground_z：湿地在多高、最前头到哪儿（路面这类东西自己带断口，湿地退到它后头去）；pool：前头低处一片水，水面多高
##   items：glb（路径，绝对的也行）、piece（哪一块，不写 = 全部）、at [x,y,z]、turn [左右转,前后倒,左右歪]（度）、scale、flip（左右翻过来）、
##          tex（贴图文件夹）、wet、damp（1 = 用湿痕图）、lift、leaf（镂空的草叶）、sway
##   shots：name、view（一屏竖着几米；平时 10.5，特写 7.875）、at [x, 脚下的 y]（画面里那块地的中间）、foot（脚在画面从下往上几成，默认 0.30）、
##          hero（[x, z]，不写就没有人）、lamp（[x,y,z] 点一盏灯）、rain（真假）、tilt、turn（镜头绕着看的角度，只有近看用）、size [宽,高]

const KEY_DIR: Vector3 = Vector3(-0.45, -0.55, 0.70)
const S_UV: Shader = preload("res://shade/surface_uv.gdshader")
const S_LEAF: Shader = preload("res://shade/surface_leaf.gdshader")
const S_GROUND: Shader = preload("res://shade/surface_ground.gdshader")
const FILM: Shader = preload("res://shade/film.gdshader")
const BODY: Shader = preload("res://shade/body.gdshader")
const Rain: GDScript = preload("res://rain.gd")
const FOV: float = 20.0

var args: Dictionary = {}
var env: Environment
var sun: DirectionalLight3D
var fill: DirectionalLight3D
var cam: Camera3D
var hero: Node3D
var lamp: OmniLight3D
var post: ColorRect
var rain: Node3D
var skins: Dictionary[String, ShaderMaterial] = {}
var _clouds: NoiseTexture2D
var _imgs: Dictionary[String, Texture2D] = {}


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	var got: Variant = JSON.parse_string(FileAccess.get_file_as_string(args["spec"]))
	if not got is Dictionary:
		push_error("清单读不出来：" + str(args["spec"]))
		get_tree().quit(1)
		return
	var spec: Dictionary = got
	_air()
	_lights()
	_mist()
	_film()
	cam = Camera3D.new()
	add_child(cam)
	cam.fov = FOV
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.near = 0.2
	cam.far = 900.0
	cam.make_current()
	_quality()
	if spec.get("ground", "") != "":
		_ground(spec)
	for it: Dictionary in spec["items"]:
		_put(it)
	await _shoot(spec)
	get_tree().quit()


# ---------------- 拍 ----------------

func _shoot(spec: Dictionary) -> void:
	var out: String = args.get("out", "user://")
	DirAccess.make_dir_recursive_absolute(out)
	var only: PackedStringArray = args.get("only", "").split(",", false)
	for s: Dictionary in spec["shots"]:
		if not only.is_empty() and not s["name"] in only:
			continue
		var t0: int = Time.get_ticks_msec()
		var size: Array = s.get("size", [1920, 1080])
		get_window().size = Vector2i(int(size[0]), int(size[1]))
		_aim(s)
		for i: int in int(s.get("wait", 12)):
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img: Image = get_viewport().get_texture().get_image()
		var path: String = out.path_join(str(s["name"]) + ".png")
		img.save_png(path)
		print("拍好了 ", path, "　", img.get_size(), "　", (Time.get_ticks_msec() - t0) / 1000.0, " 秒　三角面 ",
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "　", RenderingServer.get_video_adapter_name())


func _aim(s: Dictionary) -> void:
	var view: float = s.get("view", 10.5)
	var dist: float = view * 0.5 / tan(deg_to_rad(FOV) * 0.5)
	var at: Array = s.get("at", [0.0, 0.0])
	var z: float = at[2] if at.size() > 2 else 0.0
	var tilt: float = s.get("tilt", 0.055)
	var turn: float = deg_to_rad(s.get("turn", 0.0))
	var c: Vector3 = Vector3(at[0], float(at[1]) + view * (0.5 - float(s.get("foot", 0.30))), z)
	cam.position = c + Vector3(sin(turn) * cos(tilt), sin(tilt), cos(turn) * cos(tilt)) * dist
	cam.rotation = Vector3(-tilt, turn, 0.0)
	# 景深照试验房：只虚远处
	var a: CameraAttributesPractical = CameraAttributesPractical.new()
	a.dof_blur_far_enabled = bool(s.get("dof", true))
	a.dof_blur_far_distance = dist + float(s.get("dof_from", 5.5))
	a.dof_blur_far_transition = float(s.get("dof_over", 26.0))
	a.dof_blur_amount = 0.075
	cam.attributes = a
	if hero != null:
		hero.visible = s.has("hero")
	if s.has("hero"):
		if hero == null:
			_hero()
		hero.position = Vector3(s["hero"][0], 0.0, s["hero"][1])
	lamp.visible = s.has("lamp")
	if s.has("lamp"):
		lamp.position = Vector3(s["lamp"][0], s["lamp"][1], s["lamp"][2])
		lamp.light_energy = float(s.get("lamp_power", 9.0))
	sun.light_energy = float(s.get("sun", 1.7))
	fill.light_energy = float(s.get("fill", 0.30))
	if s.has("sun_dir"):
		sun.look_at_from_position(Vector3.ZERO, Vector3(s["sun_dir"][0], s["sun_dir"][1], s["sun_dir"][2]))
	else:
		sun.look_at_from_position(Vector3.ZERO, KEY_DIR)
	post.visible = bool(s.get("film", true))
	if rain != null:
		rain.visible = bool(s.get("rain", false))
	elif s.get("rain", false):
		rain = Rain.new(3600)
		add_child(rain)
	for m: ShaderMaterial in skins.values():
		m.set_shader_parameter("fire_color", 1.0 if s.get("fire", false) else 0.0)
		m.set_shader_parameter("grey", 0.0 if s.get("true_color", false) else 1.0)


# ---------------- 摆东西 ----------------

func _put(it: Dictionary) -> void:
	var root: Node3D = Node3D.new()
	root.name = it.get("name", str(it["glb"]).get_file().get_basename())
	add_child(root)
	var at: Array = it.get("at", [0, 0, 0])
	var turn: Array = it.get("turn", [0, 0, 0])
	root.position = Vector3(at[0], at[1], at[2])
	root.rotation_degrees = Vector3(turn[1], turn[0], turn[2])
	root.scale = Vector3.ONE * float(it.get("scale", 1.0)) * Vector3(-1.0 if it.get("flip", false) else 1.0, 1.0, 1.0)
	var scene: Node = _glb(it["glb"])
	var want: String = it.get("piece", "")
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		if want != "" and not (n == want or n.ends_with(want)):
			continue
		var keep: Transform3D = Transform3D.IDENTITY if want != "" else _global(m, scene)
		var c: MeshInstance3D = MeshInstance3D.new()
		c.mesh = m.mesh
		c.name = n
		c.transform = keep
		c.layers = 3
		if it.get("shadow", true) == false:
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(c)
		for i: int in c.mesh.get_surface_count():
			var had: Material = c.mesh.surface_get_material(i)
			c.set_surface_override_material(i, _skin(it, had.resource_name if had != null and had.resource_name != "" else n))
	scene.free()


func _global(n: Node3D, top: Node) -> Transform3D:
	var t: Transform3D = Transform3D.IDENTITY
	var x: Node = n
	while x != null and x != top:
		if x is Node3D:
			t = (x as Node3D).transform * t
		x = x.get_parent()
	return t


func _glb(path: String) -> Node:
	var doc: GLTFDocument = GLTFDocument.new()
	var st: GLTFState = GLTFState.new()
	var err: int = doc.append_from_file(path, st)
	assert(err == OK, "打不开 " + path)
	return doc.generate_scene(st)


func _skin(it: Dictionary, mat: String) -> ShaderMaterial:
	var dir: String = it.get("tex", str(it["glb"]).get_base_dir().path_join("../tex"))
	var name_: String = it.get("mat", mat)
	var key: String = "%s/%s|%s" % [dir, name_, [it.get("wet", 0.35), it.get("damp", 0), it.get("lift", 1.0), it.get("bump", 1.0)]]
	if skins.has(key):
		return skins[key]
	var m: ShaderMaterial = ShaderMaterial.new()
	var alb: String = _find(dir, name_, "alb")
	m.shader = S_LEAF if alb.ends_with(".png") or it.get("leaf", false) else S_UV
	m.set_shader_parameter("tile", Vector3.ONE)
	m.set_shader_parameter("albedo_tex", _tex(alb, false))
	m.set_shader_parameter("normal_tex", _tex(_find(dir, name_, "nor"), true))
	m.set_shader_parameter("arm_tex", _tex(_find(dir, name_, "arm"), false))
	m.set_shader_parameter("base", Color.WHITE)
	m.set_shader_parameter("wet", float(it.get("wet", 0.35)))
	m.set_shader_parameter("damp_map", float(it.get("damp", 0)))
	m.set_shader_parameter("lift", float(it.get("lift", 1.0)))
	m.set_shader_parameter("bump", float(it.get("bump", 1.0)))
	m.set_shader_parameter("rough_mul", float(it.get("rough", 1.0)))
	skins[key] = m
	return m


func _find(dir: String, set_: String, which: String) -> String:
	for ext: String in ["png", "webp", "jpg"]:
		var p: String = dir.path_join("%s_%s.%s" % [set_, which, ext])
		if FileAccess.file_exists(p):
			return p
	push_warning("没有这张贴图：%s_%s（%s）" % [set_, which, dir])
	return ""


## 直接从硬盘读，不走引擎的导入；配上逐级缩小的小图，样子和导入过的一样（只差显卡压缩）。
func _tex(path: String, normal: bool) -> Texture2D:
	if path == "":
		return null
	if _imgs.has(path):
		return _imgs[path]
	var img: Image = Image.load_from_file(path)
	img.generate_mipmaps(normal)
	var t: ImageTexture = ImageTexture.create_from_image(img)
	_imgs[path] = t
	return t


func _hero() -> void:
	hero = _glb(args.get("hero", ProjectSettings.globalize_path("res://") + "../../../../taper/hero/data/hero.glb"))
	add_child(hero)
	var ink: ShaderMaterial = ShaderMaterial.new()
	ink.shader = BODY
	for x: MeshInstance3D in hero.find_children("*", "MeshInstance3D", true, false):
		x.material_override = ink
		x.layers = 1


## 湿地：一大块平的，从正上方贴。只是垫着看东西，不是资产。
func _ground(spec: Dictionary) -> void:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = S_GROUND
	var dir: String = spec.get("ground_tex", "")
	var n: String = spec["ground"]
	var t: Array = spec.get("ground_tile", [2.0, 5.0])
	m.set_shader_parameter("tile", Vector3(t[0], 1.0, t[1]))
	m.set_shader_parameter("albedo_tex", _tex(_find(dir, n, "alb"), false))
	m.set_shader_parameter("normal_tex", _tex(_find(dir, n, "nor"), true))
	m.set_shader_parameter("arm_tex", _tex(_find(dir, n, "arm"), false))
	m.set_shader_parameter("height_tex", _tex(_find(dir, n, "hgt"), false))
	m.set_shader_parameter("base", Color.WHITE)
	m.set_shader_parameter("wet", float(spec.get("ground_wet", 0.8)))
	m.set_shader_parameter("puddle", float(spec.get("ground_puddle", 0.42)))
	m.set_shader_parameter("bump", float(spec.get("ground_bump", 0.45)))
	m.set_shader_parameter("lift", float(spec.get("ground_lift", 1.0)))
	m.set_shader_parameter("ripple", float(spec.get("ground_ripple", 0.6)))
	m.set_shader_parameter("far_end", 35.0 - (float(spec.get("ground_z", 21.0)) - 35.0))
	skins["地"] = m
	var p: PlaneMesh = PlaneMesh.new()
	p.size = Vector2(120, 70)
	p.subdivide_width = 40
	p.subdivide_depth = 24
	var g: MeshInstance3D = MeshInstance3D.new()
	g.mesh = p
	g.material_override = m
	g.position = Vector3(0, spec.get("ground_y", 0.0), float(spec.get("ground_z", 21.0)) - 35.0)
	if spec.has("pool"):
		var w: MeshInstance3D = MeshInstance3D.new()
		var wm: ShaderMaterial = m.duplicate()
		wm.set_shader_parameter("puddle", 1.0)
		wm.set_shader_parameter("far_end", 0.0)
		wm.set_shader_parameter("height_pull", 0.0)
		wm.set_shader_parameter("lift", 0.12)
		w.mesh = p
		w.material_override = wm
		w.position = Vector3(0, spec["pool"], -14)
		w.layers = 3
		w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(w)
	g.layers = 3
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(g)


# ---------------- 天、光、雾、胶片：照 rooms/film/set.gd、look.gd ----------------

func _air() -> void:
	env = Environment.new()
	var sky: Sky = Sky.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	var sh: Shader = Shader.new()
	sh.code = "shader_type sky;" + SKY + """
uniform float over = 0.10;
void sky() {
	vec3 d = normalize(EYEDIR);
	COLOR = vec3(mix(sky_tone(d, 1.0), over, smoothstep(0.19, 0.50, d.y)));
}
"""
	sm.shader = sh
	var cn: FastNoiseLite = FastNoiseLite.new()
	cn.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	cn.seed = 5
	cn.frequency = 0.008
	cn.fractal_octaves = 4
	_clouds = NoiseTexture2D.new()
	_clouds.width = 512
	_clouds.height = 512
	_clouds.seamless = true
	_clouds.generate_mipmaps = true
	_clouds.noise = cn
	sm.set_shader_parameter("toward", -KEY_DIR.normalized())
	sm.set_shader_parameter("clouds", _clouds)
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.8
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 4.0
	env.ssao_enabled = true
	env.ssao_radius = 0.7
	env.ssao_intensity = 2.2
	env.ssao_power = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_fade_in = 0.02
	env.ssr_fade_out = 0.3
	env.ssr_depth_tolerance = 0.5
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0
	env.volumetric_fog_albedo = Color(1, 1, 1)
	env.volumetric_fog_length = 110.0
	env.volumetric_fog_detail_spread = 0.9
	env.volumetric_fog_anisotropy = 0.55
	env.volumetric_fog_ambient_inject = 0.35
	env.volumetric_fog_gi_inject = 0.0
	env.volumetric_fog_sky_affect = 1.0
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	# 天幕：湿地的屏幕反射只认实在的面
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(1600.0, 520.0)
	var b: MeshInstance3D = MeshInstance3D.new()
	b.mesh = q
	b.position = Vector3(0.0, 200.0, -320.0)
	var back: ShaderMaterial = ShaderMaterial.new()
	var bs: Shader = Shader.new()
	bs.code = "shader_type spatial;\nrender_mode unshaded, cull_disabled, shadows_disabled;" + SKY + """
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() { ALBEDO = vec3(sky_tone(normalize(w - CAMERA_POSITION_WORLD), 1.0)); }
"""
	back.shader = bs
	back.set_shader_parameter("toward", -KEY_DIR.normalized())
	back.set_shader_parameter("clouds", _clouds)
	b.material_override = back
	b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b.layers = 64
	add_child(b)


const SKY: String = """
uniform vec3 toward;
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
uniform float horizon = 0.190;
uniform float dusk = 0.42;
uniform float crown = 0.20;
uniform float cloud = 0.75;
float sky_tone(vec3 d, float puff) {
	float side = dot(normalize(d.xz + vec2(1e-5)), normalize(toward.xz));
	float c = horizon * mix(dusk, 1.0, smoothstep(0.60, 0.985, side));
	float up = d.y;
	c *= mix(1.0, crown, smoothstep(0.012, 0.135, up));
	vec2 q = vec2(d.x / max(abs(d.z), 0.15), up);
	vec2 s = vec2(q.x * 0.80 - q.y * 0.7, q.y * 3.9);
	s += (textureLod(clouds, s * 0.35 + 0.13, 0.0).r - 0.5) * vec2(0.50, 0.30);
	float n = textureLod(clouds, s, 0.0).r * 0.58 + textureLod(clouds, s * 2.3 + 0.31, 0.0).r * 0.27 + textureLod(clouds, s * 5.7 + 0.7, 0.0).r * 0.15;
	c *= 1.0 + puff * cloud * (smoothstep(0.22, 0.78, n) - 0.5) * 2.0 * smoothstep(-0.01, 0.075, up);
	float veil = textureLod(clouds, vec2((q.x + q.y * 0.30) * 3.1, q.y * 0.30 + 0.5), 0.0).r;
	c *= 1.0 + puff * 0.30 * (veil - 0.5) * smoothstep(-0.02, 0.03, up) * (1.0 - smoothstep(0.05, 0.12, up));
	return max(c, 0.0);
}
"""


func _lights() -> void:
	sun = DirectionalLight3D.new()
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, KEY_DIR)
	sun.light_energy = 1.7
	sun.light_volumetric_fog_energy = 2.6
	sun.light_cull_mask = 0xFFFFF & ~64
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 1.3
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 80.0
	sun.directional_shadow_fade_start = 0.95
	lamp = OmniLight3D.new()
	lamp.light_color = Color(1.0, 0.66, 0.30)
	lamp.light_energy = 9.0
	lamp.omni_range = 6.5
	lamp.omni_attenuation = 2.2
	lamp.light_size = 0.05
	lamp.light_volumetric_fog_energy = 1.2
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.04
	lamp.shadow_blur = 1.6
	lamp.visible = false
	add_child(lamp)
	fill = DirectionalLight3D.new()
	add_child(fill)
	fill.look_at_from_position(Vector3.ZERO, Vector3(0.42, -0.38, -0.82))
	fill.light_energy = 0.30
	fill.light_specular = 0.25
	fill.light_volumetric_fog_energy = 0.0
	fill.light_cull_mask = 2 | 16
	fill.shadow_enabled = false
	fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY


func _mist() -> void:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = 0.045
	n.fractal_octaves = 3
	var n3: NoiseTexture3D = NoiseTexture3D.new()
	n3.width = 64
	n3.height = 32
	n3.depth = 64
	n3.seamless = true
	n3.noise = n
	var sh: Shader = Shader.new()
	sh.code = """
shader_type fog;
uniform float density = 0.02;
uniform float bright = 1.0;
uniform float soft = 6.0;
uniform float clump = 0.6;
uniform float thin = 1000.0;
uniform vec3 grain = vec3(22.0, 9.0, 16.0);
uniform sampler3D noise : repeat_enable, filter_linear, hint_default_white;
vec4 dice(vec3 p) {
	vec4 q = fract(vec4(p.xyzx) * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	q += dot(q, q.wzxy + 33.33);
	return fract((q.xxyz + q.yzzw) * q.zywx);
}
void fog() {
	float edge = smoothstep(0.0, 1.0, clamp(-SDF / soft, 0.0, 1.0));
	float n = texture(noise, WORLD_POSITION / grain).r;
	float d = density * edge * exp(-max(WORLD_POSITION.y - 0.8, 0.0) / thin) * mix(1.0, smoothstep(0.25, 0.8, n) * 1.8, clump);
	vec4 r = dice(WORLD_POSITION * 13.7 + fract(TIME * 7.13) * 91.0);
	DENSITY = d + r.x / 1024.0;
	ALBEDO = (vec3(d * bright) + r.yzw / vec3(2047.0, 2047.0, 1023.0)) / max(DENSITY, 0.0001) * step(0.0004, d);
}
"""
	for q: Array in [
			[Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0105, 0.36, 9.0, 0.45, 4.2],
			[Vector3(0, 0.2, -12.0), Vector3(260, 3.0, 13.0), 0.075, 0.45, 1.4, 0.55, 1000.0]]:
		var v: FogVolume = FogVolume.new()
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
		v.position = q[0]
		v.size = q[1]
		var fm: ShaderMaterial = ShaderMaterial.new()
		fm.shader = sh
		for i: int in 5:
			fm.set_shader_parameter(["density", "bright", "soft", "clump", "thin"][i], q[2 + i])
		fm.set_shader_parameter("noise", n3)
		v.material = fm
		add_child(v)


func _film() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	post = ColorRect.new()
	post.set_anchors_preset(Control.PRESET_FULL_RECT)
	var pm: ShaderMaterial = ShaderMaterial.new()
	pm.shader = FILM
	pm.set_shader_parameter("grain", 0.015)
	pm.set_shader_parameter("vignette", 0.32)
	pm.set_shader_parameter("curve", 0.35)
	post.material = pm
	layer.add_child(post)


func _quality() -> void:
	var vp: Viewport = get_viewport()
	vp.msaa_3d = Viewport.MSAA_4X
	vp.use_debanding = true
	vp.anisotropic_filtering_level = Viewport.ANISOTROPY_4X                       # 和游戏工程的默认一样
	vp.positional_shadow_atlas_size = 2048
	RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	RenderingServer.environment_set_volumetric_fog_volume_size(64, 64)
	RenderingServer.environment_set_volumetric_fog_filter_active(true)
	RenderingServer.environment_set_ssr_half_size(false)
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_HIGH, false, 0.5, 2, 50.0, 300.0)
	RenderingServer.camera_attributes_set_dof_blur_quality(RenderingServer.DOF_BLUR_QUALITY_HIGH, false)
