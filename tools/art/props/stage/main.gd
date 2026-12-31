extends Node3D
## 资产看样台：只为了看一件东西好不好，不是游戏里的房间，也不放进任何地图。
## 光、天、雾、胶片后期照残石古亭试验房那一套（主美定的光、技术美术的着色器），去掉亭子，换成一块湿地。
##
## 用法：shot.sh <清单.json> <出图文件夹> [--only=名字,名字]。照 specs/template.json 改一份自己的清单
## 清单：{"land": {…}, "mist": [贴着地的雾，不写就照亭子那一间，见 _mist], "sky_clump": 天边那团雾团不团, "items": [{…}], "shots": [{…}]}
##   land：地和水，照残石古亭那一间：石板路（z -0.9 到 2）、路后头往下溜的荒地、路前头的泥坡、水。{"tex": 贴图文件夹, "path": 假, "bank": 假, "back": 假, "water": 水面多高，假 = 没有, "water_z": [从, 到]}
##   items：glb（路径，绝对的也行）、piece（哪一块，不写 = 全部）、at [x,y,z]、turn [左右转,前后倒,左右歪]（度）、scale、flip（左右翻过来）、
##          tex（贴图文件夹）、wet（淋湿几成）、damp（1 = 用湿痕图）、lift（明暗乘几）、bump、rough、leaf（草叶：两面都画，背光透一点亮）、
##          grime（1 = 顶点色的红当暗）、shadow（假 = 不投影子）、
##          plant（1 = 草木：跟着风动、淋雨、背光透亮，点色怎么用写在 surface_plant.gdshader 开头；不投影子）、sway（多爱动）、through（透几成）、
##          moss（1 = 青苔 zc_moss：点色的红 = 长满几成，边上照贴图里的高低去露，见 surface_moss.gdshader；不投影子）
##   shots：name、view（一屏竖着几米：平时 10.5，特写 7.875，近看 3.2）、at [x, 脚下的 y, z]（画面里那块地的中间）、foot（脚在画面从下往上几成，默认 0.30）、
##          hero（[x, z] 或者 [x, z, 脚有多高]，不写就没有人）、lamp（[x,y,z] 点一盏灯）、rain（真假）、wind（草木吃多大的风，1 是平时，0 停）、black（涂黑看影子）、floor（涂黑时地底下那一截不画；桥、石阶这种要看底下的别写）、dof（假 = 别虚）、bare（真 = 没雾没胶片，配 sun_dir 斜着打光看凹凸）、tilt、turn（镜头绕着看的角度，只有近看用）、fov（镜头张角，默认 20；排成一排看影子用 3，两头的东西才不会被斜着看）、size [宽,高]
##   老写法，换地面用：ground 套名、ground_y、ground_z、pool（见 specs/road.json）

const KEY_DIR: Vector3 = Vector3(-0.45, -0.55, 0.70)
const S_UV: Shader = preload("res://shade/surface_uv.gdshader")
const S_LEAF: Shader = preload("res://shade/surface_leaf.gdshader")
const S_GROUND: Shader = preload("res://shade/surface_ground.gdshader")
const FILM: Shader = preload("res://shade/film.gdshader")
const BODY: Shader = preload("res://shade/body.gdshader")
const Rain: GDScript = preload("res://rain.gd")
const Mirror: GDScript = preload("res://mirror.gd")
const S_GRIME: Shader = preload("res://shade/surface_lime.gdshader")
const S_ROPE: Shader = preload("res://shade/surface_rope.gdshader")
const S_PLANT: Shader = preload("res://shade/surface_plant.gdshader")
const S_MOSS: Shader = preload("res://shade/surface_moss.gdshader")
const FOV: float = 20.0
const LAMP_FOG: float = 0.45         ## 雾的格子细了灯跟前会过亮，照试验房高档压下来
const L_TWIG: int = 32               ## 细枝：一两个像素粗，光照上去断成一串白珠子，所以光不照它

var args: Dictionary = {}
var env: Environment
var sun: DirectionalLight3D
var cam: Camera3D
var hero: Node3D
var lamp: OmniLight3D
var halo: OmniLight3D
var damp: FogVolume                  # 灯跟前的潮气
var post: ColorRect
var rain: Node3D
var water: Node3D
var water_top: float = -1000.0          # 水面多高，没有水就是很深的底下
var low_mist: Array = []               # 清单里换掉的贴地雾，空的就照亭子那一间
var sky_clump: float = 0.35             # 天边那团雾团不团。后头整片是空天、雾又亮的那种屏写 0.05，不然天上一排光斑（崖壁和水岸试出来的）
var black: StandardMaterial3D           # 涂黑影子用的
var floor_: MeshInstance3D              # 涂黑时的平地，和身后一样灰
var skins: Dictionary[String, ShaderMaterial] = {}
var waded: Dictionary[Shader, Shader] = {}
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
	sun.shadow_opacity = float(spec.get("shade", 1.0))      # 清单里的 "shade"：影子压到几成实。雾里的影子不是死黑，桥板上那片影子要能看见木头就写 0.96
	low_mist = spec.get("mist", [])
	sky_clump = float(spec.get("sky_clump", 0.35))
	_mist()
	_film()
	cam = Camera3D.new()
	add_child(cam)
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.set_frustum(2.0 * tan(deg_to_rad(FOV) * 0.5), Vector2.ZERO, 1.0, 900.0)
	cam.make_current()
	_quality()
	if spec.get("ground", "") != "":
		_ground(spec)
	if spec.has("land"):
		_land(spec["land"])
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
		# 雾是一帧帧攒匀的，换了机位就从零攒，头几十帧是薄的。先足量算一帧不给看，后头几帧再平均进去（技术美术 5682018 的办法）。
		# 算那一帧以前先把雾关两帧：机位刚挪，画面那头还没跟上，当场就算，算的是上一张的雾，会蒙一层在这张的人身上（量过，人从 0.2 灰到 0.43）
		if env.volumetric_fog_enabled:
			env.volumetric_fog_enabled = false
			await get_tree().process_frame
			await get_tree().process_frame
			env.volumetric_fog_enabled = true
		env.volumetric_fog_temporal_reprojection_amount = 0.0
		await get_tree().process_frame
		for i: int in int(s.get("wait", 12)):
			env.volumetric_fog_temporal_reprojection_amount = minf((i + 1.0) / (i + 2.0), 0.9)
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img: Image = get_viewport().get_texture().get_image()
		var path: String = out.path_join(str(s["name"]) + ".png")
		img.save_png(path)
		print("拍好了 ", path, "　", img.get_size(), "　", (Time.get_ticks_msec() - t0) / 1000.0, " 秒　三角面 ",
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "　", RenderingServer.get_video_adapter_name())


func _aim(s: Dictionary) -> void:
	var view: float = s.get("view", 10.5)
	var half: float = tan(deg_to_rad(float(s.get("fov", FOV))) * 0.5)
	cam.set_frustum(2.0 * half, Vector2.ZERO, 1.0, 900.0)
	var dist: float = view * 0.5 / half
	var at: Array = s.get("at", [0.0, 0.0])
	var z: float = at[2] if at.size() > 2 else 0.0
	var tilt: float = s.get("tilt", 0.055)
	var turn: float = deg_to_rad(s.get("turn", 0.0))
	var c: Vector3 = Vector3(at[0], float(at[1]) + view * (0.5 - float(s.get("foot", 0.30))), z)
	cam.position = c + Vector3(sin(turn) * cos(tilt), sin(tilt), cos(turn) * cos(tilt)) * dist
	cam.rotation = Vector3(-tilt, turn, 0.0)
	# 景深照试验房：只虚远处
	var a: CameraAttributesPractical = CameraAttributesPractical.new()
	a.dof_blur_near_enabled = bool(s.get("dof", true)) and view > 5.0
	a.dof_blur_near_distance = dist - 4.0
	a.dof_blur_near_transition = 14.0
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
		hero.position = Vector3(s["hero"][0], s["hero"][2] if (s["hero"] as Array).size() > 2 else 0.0, s["hero"][1])
	for n: Node3D in [lamp, halo, damp]:
		n.visible = s.has("lamp")
	if s.has("lamp"):
		lamp.position = Vector3(s["lamp"][0], s["lamp"][1], s["lamp"][2])
		halo.position = lamp.position + Vector3(0, 0, -1.0)
		damp.position = lamp.position + Vector3(1.1, -0.3, -1.05)
		lamp.light_energy = float(s.get("lamp_power", 9.0))
	sun.light_energy = float(s.get("sun", 1.7))
	if s.has("sun_dir"):
		sun.look_at_from_position(Vector3.ZERO, Vector3(s["sun_dir"][0], s["sun_dir"][1], s["sun_dir"][2]))
	else:
		sun.look_at_from_position(Vector3.ZERO, KEY_DIR)
	post.visible = bool(s.get("film", true))
	if rain == null and s.get("rain", false):
		rain = Rain.new(3600)
		rain.cover(-16.0, 16.0)
		add_child(rain)
	if rain != null:
		rain.visible = bool(s.get("rain", false))
		rain.follow(cam.position.x)
	_black(bool(s.get("black", false)), bool(s.get("floor", false)))
	# 只看料子："bare": true = 没雾、没胶片、身后一片平灰，光从 sun_dir 斜着擦过来，凹凸有没有一眼看得出（崖壁和水岸写的）
	var bare: bool = bool(s.get("bare", false))
	if not s.get("black", false):
		env.background_mode = Environment.BG_COLOR if bare else Environment.BG_SKY
		env.volumetric_fog_enabled = not bare
		env.fog_enabled = not bare
	if bare:
		env.background_color = Color(0.12, 0.12, 0.12)
		post.visible = false
	env.ambient_light_energy = 0.35 if bare else 1.7
	for m: ShaderMaterial in skins.values():
		m.set_shader_parameter("fire_color", 1.0 if s.get("fire", false) else 0.0)
		m.set_shader_parameter("grey", 0.0 if s.get("true_color", false) else 1.0)
		if m.shader == S_PLANT:
			m.set_shader_parameter("wind", float(s.get("wind", 1.0)))
			m.set_shader_parameter("rain", 1.0 if s.get("rain", false) else 0.0)


## 涂黑看影子：东西是平涂的黑，身后一片平的亮灰，地、水、雾、胶片全收起来。buried = 铺一块和身后一样灰的平地，埋在土里那一截不算影子。
func _black(yes: bool, buried: bool) -> void:
	if black == null:
		if not yes:
			return
		black = StandardMaterial3D.new()
		black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		black.albedo_color = Color(0.01, 0.01, 0.01)
		black.cull_mode = BaseMaterial3D.CULL_DISABLED
		var flat: StandardMaterial3D = StandardMaterial3D.new()
		flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		flat.albedo_color = Color(0.62, 0.62, 0.62)
		floor_ = MeshInstance3D.new()
		var plane: PlaneMesh = PlaneMesh.new()
		plane.size = Vector2(400, 400)
		floor_.mesh = plane
		floor_.material_override = flat
		add_child(floor_)
	floor_.visible = yes and buried
	env.background_mode = Environment.BG_COLOR if yes else Environment.BG_SKY
	env.background_color = Color(0.62, 0.62, 0.62)
	env.volumetric_fog_enabled = not yes
	env.fog_enabled = not yes
	env.ssao_enabled = not yes
	for n: Node in find_children("*", "", true, false):
		if n == damp:                       # 灯跟前的潮气归 _aim 管，拍完黑影子别顺手给它打开了
			damp.visible = damp.visible and not yes
		elif n is FogVolume or n.is_in_group("地"):
			(n as Node3D).visible = not yes
		elif n is MeshInstance3D and n.is_in_group("件"):
			(n as MeshInstance3D).material_override = (_black_moss(n) if yes else null) if _is_moss(n) else (black if yes else null)
	if yes:
		post.visible = false


func _is_moss(n: MeshInstance3D) -> bool:
	var m: ShaderMaterial = n.get_active_material(0) as ShaderMaterial
	return m != null and m.shader == S_MOSS


## 青苔的边是像素上一粒一粒露出来的，涂黑也得照着露，不然影子胖一圈
func _black_moss(n: MeshInstance3D) -> ShaderMaterial:
	var m: ShaderMaterial = n.get_active_material(0).duplicate()
	m.set_shader_parameter("base", Color.BLACK)
	m.set_shader_parameter("fuzz", 0.0)
	return m


# ---------------- 摆东西 ----------------

func _put(it: Dictionary) -> void:
	if it.has("block"):                                     # 只挡光、不露脸的一块板："block": [宽, 高, 厚]，at 是正中，turn 照常
		var wall: MeshInstance3D = MeshInstance3D.new()
		var box: BoxMesh = BoxMesh.new()
		box.size = Vector3(it["block"][0], it["block"][1], it["block"][2])
		wall.mesh = box
		wall.position = Vector3(it["at"][0], it["at"][1], it["at"][2])
		var way: Array = it.get("turn", [0, 0, 0])
		wall.rotation_degrees = Vector3(way[1], way[0], way[2])
		wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(wall)
		return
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
		c.add_to_group("件")
		if it.get("shadow", true) == false or it.get("plant", 0) or it.get("moss", 0):
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(c)
		var wade: bool = (root.transform * keep * c.mesh.get_aabb()).position.y < water_top
		for i: int in c.mesh.get_surface_count():
			var had: Material = c.mesh.surface_get_material(i)
			c.set_surface_override_material(i, _skin(it, had.resource_name if had != null and had.resource_name != "" else n, wade))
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


## 插在水里的才剪水底下那一截（照房间里 kit.settle() 的规矩）
func _wade(s: Shader) -> Shader:
	if not waded.has(s):
		var w: Shader = Shader.new()
		w.code = s.code.replace("shader_type spatial;", "shader_type spatial;\n#define WADE")
		waded[s] = w
	return waded[s]


func _skin(it: Dictionary, mat: String, wade: bool = false) -> ShaderMaterial:
	var dir: String = it.get("tex", str(it["glb"]).get_base_dir().path_join("../tex"))
	var name_: String = it.get("mat", mat)
	if not FileAccess.file_exists(dir.path_join(name_ + "_alb.jpg")) and not FileAccess.file_exists(dir.path_join(name_ + "_alb.png")):
		name_ = str(it["glb"]).get_file().get_basename()      # 扫描件的网格名后头多一截，贴图照文件名找
	var key: String = "%s/%s|%s" % [dir, name_, [it.get("wet", 0.35), it.get("damp", 0), it.get("lift", 1.0), it.get("bump", 1.0), it.get("rough", 1.0), it.get("leaf", false), it.get("grime", 0), it.get("rope", 0), it.get("far", {}), it.get("grain", {}), it.get("plant", 0), it.get("moss", 0), it.get("sway", 1.0), it.get("through", 0.9), it.get("clay", 0), wade]]
	if skins.has(key):
		return skins[key]
	var m: ShaderMaterial = ShaderMaterial.new()
	var alb: String = _find(dir, name_, "alb")
	m.shader = S_LEAF if alb.ends_with(".png") or it.get("leaf", false) else (S_ROPE if it.get("rope", 0) else (S_GRIME if it.get("grime", 0) else S_UV))
	if wade:
		m.shader = _wade(m.shader)
	if it.get("plant", 0):
		m.shader = S_PLANT
		m.set_shader_parameter("sway", float(it.get("sway", 1.0)))
		m.set_shader_parameter("through", float(it.get("through", 0.9)))
	if it.get("moss", 0):
		m.shader = S_MOSS
	m.set_shader_parameter("tile", Vector3.ONE)
	m.set_shader_parameter("water_top", water_top)
	m.set_shader_parameter("albedo_tex", _tex(alb, false))
	m.set_shader_parameter("normal_tex", _tex(_find(dir, name_, "nor"), true))
	m.set_shader_parameter("arm_tex", _tex(_find(dir, name_, "arm"), false))
	m.set_shader_parameter("base", Color.WHITE)
	m.set_shader_parameter("wet", float(it.get("wet", 0.35)))
	m.set_shader_parameter("damp_map", float(it.get("damp", 0)))
	m.set_shader_parameter("lift", float(it.get("lift", 1.0)))
	m.set_shader_parameter("bump", float(it.get("bump", 1.0)))
	m.set_shader_parameter("rough_mul", float(it.get("rough", 1.0)))
	if it.get("clay", 0):                                   # 没贴料子的灰模："clay": 0.2 = 一样深的灰，只看形和光
		var plain: Image = Image.create(4, 4, false, Image.FORMAT_RGB8)
		plain.fill(Color(float(it["clay"]), float(it["clay"]), float(it["clay"])).linear_to_srgb())
		m.set_shader_parameter("albedo_tex", ImageTexture.create_from_image(plain))
		m.set_shader_parameter("wet", 0.0)
		m.set_shader_parameter("damp_map", 1.0)
	var far: Dictionary = it.get("far", {})                 # 远处的自己带一层雾："far": {"haze": 0.12, "haze_foot": 0.28, "haze_from": -0.6, …}，名字照 surface.gdshaderinc
	for k: String in far:
		m.set_shader_parameter(k, float(far[k]))
	var fine: Dictionary = it.get("grain", {})              # 贴近看的细粒："grain": {"tex": "@TEX@/zc_grain_….png", "tile": 2.7, "bump": 0.6, "tone": 0.6}
	if not fine.is_empty():
		m.set_shader_parameter("grain_tex", _tex(fine["tex"], false))
		m.set_shader_parameter("grain_tile", float(fine.get("tile", 2.0)))
		m.set_shader_parameter("grain_bump", float(fine.get("bump", 0.6)))
		m.set_shader_parameter("grain_tone", float(fine.get("tone", 0.6)))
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


## 地：照残石古亭那一间的摆法。人走的是一条石板路，路后头的荒地往下溜，化进雾里（不留一条横线卡在人头上），
## 路前头一道泥坡下到水里，水映得出后头的东西。东西自己带路、带坡、带水岸的，把对应的那一样关掉。
##   land：{"tex": 贴图文件夹, "path": 真假, "bank": 真假, "back": 真假, "water": 水面多高（不写就 -0.34，false = 没有水），"water_z": [从 z 几, 到 z 几]（不写就只铺在路前头 2.1 到 18）}
func _land(q: Dictionary) -> void:
	var dir: String = q.get("tex", "")
	var lump: FastNoiseLite = FastNoiseLite.new()
	lump.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	lump.seed = 11
	lump.frequency = 0.55
	lump.fractal_octaves = 3
	var top: Variant = q.get("water", -0.34)
	if q.get("back", true):
		_field(dir, "brown_mud_03", 3.0, 0.6, 0.8, 0.8, -30.0, -0.8, 0.0, func(x: float, z: float) -> float:
			var back: float = -1.0 - z
			return 0.02 + 0.03 * minf(back, 5.0) - 0.022 * pow(maxf(0.0, back - 5.0), 1.7) + (0.07 * lump.get_noise_2d(x, z * 1.4) + 0.30 * smoothstep(-3.5, -7.0, z) * lump.get_noise_2d(x * 0.22, z * 0.35 + 50.0)) * smoothstep(-0.7, -1.8, z))
	if q.get("path", true):
		_field(dir, "monastery_stone_floor", 2.4, 0.85, 1.0, 1.0, -0.9, 2.05, 0.45, func(_x: float, _z: float) -> float: return 0.0)
	if q.get("bank", true):
		_field(dir, "brown_mud_03", 2.0, 0.95, 0.8, 1.6, 1.95, 3.6, 0.0, func(x: float, z: float) -> float:
			var t: float = (z - 2.0) / 1.25
			return 0.035 * smoothstep(0.0, 0.15, t) - 0.62 * smoothstep(0.10, 1.15, t + 0.16 * lump.get_noise_2d(x * 0.8, 40.0)) + 0.06 * lump.get_noise_2d(x * 1.7, z * 2.6 + 9.0))
	if top is float:
		var wz: Array = q.get("water_z", [2.1, 18.0])
		water_top = top
		water = Mirror.new(top, wz[0], wz[1])
		water.use_air(env)
		water.add_to_group("地")
		add_child(water)
		water.set_cost(1.0, 1024, 1.0)
		water.mat.set_shader_parameter("gain", 0.85)
		water.mat.set_shader_parameter("ripple", 1.2)


## 一片高高低低的地：从 z0 铺到 z1，贴图从正上方贴。
func _field(dir: String, set_: String, tile: float, wet: float, lift: float, bump: float, z0: float, z1: float, puddle: float, high: Callable) -> void:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = S_GROUND
	m.set_shader_parameter("tile", Vector3(tile, 1.0, tile))
	m.set_shader_parameter("albedo_tex", _tex(_find(dir, set_, "alb"), false))
	m.set_shader_parameter("normal_tex", _tex(_find(dir, set_, "nor"), true))
	m.set_shader_parameter("arm_tex", _tex(_find(dir, set_, "arm"), false))
	m.set_shader_parameter("height_tex", _tex(_find(dir, set_, "hgt"), false))
	m.set_shader_parameter("base", Color.WHITE)
	m.set_shader_parameter("wet", wet)
	m.set_shader_parameter("lift", lift)
	m.set_shader_parameter("bump", bump)
	m.set_shader_parameter("puddle", puddle)
	m.set_shader_parameter("rough_mul", 0.88)
	skins["地 %s %f" % [set_, z0]] = m
	var nx: int = 200
	var nz: int = maxi(int((z1 - z0) / 0.12), 4) if z1 - z0 < 6.0 else 60
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j: int in nz + 1:
		for i: int in nx + 1:
			var x: float = lerpf(-30.0, 30.0, float(i) / nx)
			var z: float = lerpf(z0, z1, float(j) / nz)
			st.add_vertex(Vector3(x, high.call(x, z), z))
	for j: int in nz:
		for i: int in nx:
			var k: int = j * (nx + 1) + i
			for d: int in [k, k + 1, k + nx + 1, k + 1, k + nx + 2, k + nx + 1]:
				st.add_index(d)
	st.generate_normals()
	var g: MeshInstance3D = MeshInstance3D.new()
	g.mesh = st.commit()
	g.material_override = m
	g.layers = 3
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.add_to_group("地")
	add_child(g)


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
	g.add_to_group("地")
	add_child(g)


# ---------------- 天、光、雾、胶片：照 rooms/film/set.gd、look.gd（飞宇定的 313f6f4 那一版，后来没改过画面） ----------------

func _air() -> void:
	env = Environment.new()
	var sky: Sky = Sky.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	var sh: Shader = Shader.new()
	sh.code = """
shader_type sky;
uniform vec3 toward;                 // 朝着光看是哪个方向
uniform float low = 0.114;           // 贴着地平线那片雾多亮
uniform float high = 0.030;          // 头顶多暗
uniform float glow = 0.097;
void sky() {
	float up = clamp(EYEDIR.y, -0.3, 1.0);
	float t = smoothstep(0.10, 0.75, up);
	float c = mix(low, high, t) * (1.0 - 0.2 * smoothstep(0.0, 0.14, up));
	float g = max(dot(normalize(EYEDIR), normalize(toward)), 0.0);
	c += glow * pow(g, 4.0);
	COLOR = vec3(c);
}
"""
	sm.shader = sh
	sm.set_shader_parameter("toward", -KEY_DIR.normalized())
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 1.7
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
	env.ssr_max_steps = 64
	env.ssr_fade_in = 0.02
	env.ssr_fade_out = 0.3
	env.ssr_depth_tolerance = 0.5
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color(1, 1, 1)
	env.fog_light_energy = 0.114
	env.fog_sun_scatter = 0.06
	env.fog_density = 0.86
	env.fog_depth_begin = 40.0
	env.fog_depth_end = 1600.0
	env.fog_depth_curve = 0.62
	env.fog_sky_affect = 1.0
	env.fog_aerial_perspective = 0.0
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
	# 天幕：最后头立一大块暗的板，雾把它盖成跟天一样；湿地的屏幕反射只认实在的面
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(1600.0, 860.0)          # 底边要沉到看不见的地方：只到 -60 米的话，路底下是空的那几张，雾里横着一条印子
	var b: MeshInstance3D = MeshInstance3D.new()
	b.mesh = q
	b.position = Vector3(0.0, 30.0, -320.0)
	var dark: StandardMaterial3D = StandardMaterial3D.new()
	dark.albedo_color = Color(0.012, 0.012, 0.013)
	dark.roughness = 1.0
	dark.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	b.material_override = dark
	b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b.layers = 64
	b.add_to_group("地")
	add_child(b)


func _lights() -> void:
	sun = DirectionalLight3D.new()
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, KEY_DIR)
	sun.light_energy = 1.7
	sun.light_volumetric_fog_energy = 1.2
	sun.light_cull_mask = 0xFFFFF & ~L_TWIG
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
	lamp.light_volumetric_fog_energy = 1.2 * LAMP_FOG
	lamp.light_cull_mask = 0xFFFFF & ~L_TWIG
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.04
	lamp.shadow_blur = 1.6
	lamp.visible = false
	add_child(lamp)
	# 灯晕：只照雾，不照东西。放在灯背后，不然灯前头糊一层亮雾
	halo = OmniLight3D.new()
	halo.light_color = Color(1.0, 0.64, 0.22)
	halo.light_energy = 1.0
	halo.light_volumetric_fog_energy = 8.6
	halo.light_cull_mask = 0
	halo.omni_range = 4.6
	halo.omni_attenuation = 1.0
	halo.visible = false
	add_child(halo)


## low_mist：清单里的 "mist"，换掉贴着地的那一层雾（路底下是空的崖，雾得把整条沟灌满）。一块写成 [[正中], [长宽高], 多浓, 多白, 边上几米收干净, 团不团, 自己带的亮]，最后一个不写就是 0：背着光的山脚要人看得见，雾自己得亮一点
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
uniform float own = 0.0;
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
	float d = density * edge * mix(1.0, smoothstep(0.25, 0.8, n) * 1.8, clump);
	vec4 r = dice(WORLD_POSITION * 13.7 + fract(TIME * 7.13) * 91.0);
	DENSITY = d + r.x / 1024.0;
	ALBEDO = (vec3(d * bright) + r.yzw / vec3(2047.0, 2047.0, 1023.0)) / max(DENSITY, 0.0001) * step(0.0004, d);
	EMISSION = vec3(own * d);
}
"""
	# 正中、长宽高、多浓、多白、边上几米收干净、团不团。最后那块是灯跟前的潮气（亭子里那一块），点灯才有，跟着灯走
	var all: Array = [[Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.66, 9.0, sky_clump]]
	if low_mist.is_empty():
		all.append([Vector3(0, 0.2, -12.0), Vector3(260, 3.0, 13.0), 0.075, 0.9, 1.4, 0.55])
	for q: Array in low_mist:
		all.append([Vector3(q[0][0], q[0][1], q[0][2]), Vector3(q[1][0], q[1][1], q[1][2]), q[2], q[3], q[4], q[5], q[6] if q.size() > 6 else 0.0])
	all.append([Vector3(0, 0, 0), Vector3(14, 5.0, 6.1), 0.047, 0.86, 1.5, 0.35])
	for q: Array in all:
		var v: FogVolume = FogVolume.new()
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
		v.position = q[0]
		v.size = q[1]
		var fm: ShaderMaterial = ShaderMaterial.new()
		fm.shader = sh
		for i: int in 4:
			fm.set_shader_parameter(["density", "bright", "soft", "clump"][i], q[2 + i])
		fm.set_shader_parameter("own", q[6] if q.size() > 6 else 0.0)
		fm.set_shader_parameter("noise", n3)
		v.material = fm
		add_child(v)
		damp = v
	damp.visible = false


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
