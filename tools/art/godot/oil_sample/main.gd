extends Node2D
## 油画样片：濡墨鹤残亭一屏（1920x1080 原生）。独立测试工程，不碰可玩版。
## 画面从后往前：画好的整景 → 远雨 → 轻 Kuwahara（只过背景）→ 濡墨鹤 → 黑雨线 → 主角 → 檐顶（同一张画抠的）→ 近雨 → 收尾调色。
##   godot --path . -- --capture 目录     存几张静帧（主角待机 / 出刀 / 跑，外加一张不过后期的对照）
##   godot --path .                       看动的：主角待机 → 走 → 三连击循环

const ART := "res://art/"

var layout: Dictionary
var hero_meta: Dictionary
var hero: Sprite2D
var hero_mats := {}
var hero_tex := {}
var hero_anim := "idle"
var hero_frame := 0
var hero_t := 0.0
var demo_seq := [["idle", 2.5], ["walk", 1.6], ["attack1", 0.0], ["attack2", 0.0], ["attack3", 0.0], ["idle", 1.5], ["parry", 0.0]]
var demo_i := 0
var demo_left := 0.0
var auto_play := true

var kuwa: ColorRect
var grade: ColorRect
var rains: Array[ColorRect] = []
var drop: Polygon2D
var hero_refl: Sprite2D
var drop_t := 0.0


func tex(name: String) -> Texture2D:
	var img := Image.load_from_file(ProjectSettings.globalize_path(ART + name))
	return ImageTexture.create_from_image(img)


func full_rect(shader_path: String) -> ColorRect:
	var r := ColorRect.new()
	r.size = Vector2(1920, 1080)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load(shader_path)
	r.material = m
	return r


func backbuffer() -> BackBufferCopy:
	var b := BackBufferCopy.new()
	b.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	return b


func _ready() -> void:
	layout = JSON.parse_string(FileAccess.get_file_as_string(ART + "layout.json"))
	hero_meta = JSON.parse_string(FileAccess.get_file_as_string(ART + "hero.json"))
	var noise := tex("brush_noise.png")

	var bg := Sprite2D.new()
	bg.texture = tex("scene.png")
	bg.centered = false
	add_child(bg)

	var rain_far := full_rect("res://shaders/rain.gdshader")
	var rm: ShaderMaterial = rain_far.material
	rm.set_shader_parameter("rain_tex", tex("rain_far.png"))
	rm.set_shader_parameter("speed", 700.0)
	rm.set_shader_parameter("strength", 0.55)
	rm.set_shader_parameter("tint", Vector3(0.80, 0.81, 0.83))
	add_child(rain_far)
	rains.append(rain_far)

	add_child(backbuffer())
	kuwa = full_rect("res://shaders/kuwahara.gdshader")
	add_child(kuwa)

	# 倒影（画在角色后面）
	var floor_front: float = layout["floor_front"][1]
	hero_refl = Sprite2D.new()
	hero_refl.centered = false
	hero_refl.region_enabled = true
	hero_refl.flip_v = true
	hero_refl.position = Vector2(layout["hero_feet"][0], layout["hero_feet"][1])
	hero_refl.material = refl_mat(noise, floor_front)
	add_child(hero_refl)

	# 濡墨鹤：渲染图 + 同一个墨 shader（保留一点渲染明暗）
	var cs: Dictionary = layout["crane_sprite"]
	var crane := Sprite2D.new()
	crane.texture = tex("crane.png")
	crane.centered = false
	crane.position = Vector2(cs["pos"][0], cs["pos"][1])
	var cm := ShaderMaterial.new()
	cm.shader = load("res://shaders/ink_figure.gdshader")
	cm.set_shader_parameter("mask_tex", tex("crane_mask.png"))
	cm.set_shader_parameter("noise_tex", noise)
	cm.set_shader_parameter("rgb_is_normal", false)
	cm.set_shader_parameter("keep_shading", 0.35)
	cm.set_shader_parameter("edge_eat", 1.6)
	cm.set_shader_parameter("rim_amount", 0.16)
	crane.material = cm
	var crane_refl := Sprite2D.new()
	crane_refl.texture = crane.texture
	crane_refl.centered = false
	crane_refl.flip_v = true
	# 翻转后脚底行要落在 crane_feet.y：贴图里脚底在 feet_y - pos.y，翻过来是 size.y - 那个数
	var fy: float = float(cs["feet"][1]) - float(cs["pos"][1])
	crane_refl.position = Vector2(cs["pos"][0], cs["feet"][1])
	crane_refl.offset = Vector2(0, -(float(cs["size"][1]) - fy))
	crane_refl.material = refl_mat(noise, floor_front)
	add_child(crane_refl)
	add_child(crane)

	# 黑雨线：檐下一根墨线、一粒墨珠，末端往下滴
	var top: Array = layout["rain_line_top"]
	var bead: Array = layout["rain_line_bead"]
	var end: Array = layout["rain_line_end"]
	var line := Line2D.new()
	line.points = PackedVector2Array([Vector2(top[0], top[1]), Vector2(end[0], end[1])])
	line.width = 2.2
	line.default_color = Color(0.03, 0.03, 0.035, 0.95)
	var wc := Curve.new()
	wc.add_point(Vector2(0, 1.0))
	wc.add_point(Vector2(0.8, 0.8))
	wc.add_point(Vector2(1, 0.25))
	line.width_curve = wc
	add_child(line)
	add_child(blob(Vector2(bead[0], bead[1]), 3.2, 6.5))
	drop = blob(Vector2(end[0], end[1]), 1.6, 5.0)
	add_child(drop)

	# 主角
	hero = Sprite2D.new()
	hero.centered = false
	hero.region_enabled = true
	hero.position = Vector2(layout["hero_feet"][0], layout["hero_feet"][1])
	for a in hero_meta["anims"]:
		hero_tex[a] = tex("hero_%s.png" % a)
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/ink_figure.gdshader")
		m.set_shader_parameter("mask_tex", tex("hero_%s_mask.png" % a))
		m.set_shader_parameter("noise_tex", noise)
		hero_mats[a] = m
	add_child(hero)
	set_hero("idle", 0)

	var fg := Sprite2D.new()
	fg.texture = tex("fg.png")
	fg.centered = false
	add_child(fg)

	var rain_near := full_rect("res://shaders/rain.gdshader")
	var rn: ShaderMaterial = rain_near.material
	rn.set_shader_parameter("rain_tex", tex("rain_near.png"))
	rn.set_shader_parameter("speed", 1150.0)
	rn.set_shader_parameter("strength", 0.6)
	rn.set_shader_parameter("x_offset", 333.0)
	add_child(rain_near)
	rains.append(rain_near)

	add_child(backbuffer())
	grade = full_rect("res://shaders/grade.gdshader")
	(grade.material as ShaderMaterial).set_shader_parameter("canvas_tex", tex("canvas.png"))
	add_child(grade)

	var args := OS.get_cmdline_user_args()
	var i := args.find("--capture")
	if i >= 0:
		auto_play = false
		capture(args[i + 1] if i + 1 < args.size() else "user://cap")
	else:
		demo_left = demo_seq[0][1]


func refl_mat(noise: Texture2D, clip_y: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/reflect.gdshader")
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("clip_y", clip_y)
	return m


func blob(c: Vector2, rx: float, ry: float) -> Polygon2D:
	var p := Polygon2D.new()
	var pts := PackedVector2Array()
	for k in 16:
		var a := TAU * k / 16.0
		var y := sin(a) * ry
		var x := cos(a) * rx * (0.75 if y < 0.0 else 1.0)
		pts.append(c + Vector2(x, y))
	p.polygon = pts
	p.color = Color(0.03, 0.03, 0.035, 0.95)
	return p


func set_hero(anim: String, frame: int) -> void:
	var a: Dictionary = hero_meta["anims"][anim]
	hero_anim = anim
	hero_frame = frame % int(a["frames"])
	hero.texture = hero_tex[anim]
	hero.material = hero_mats[anim]
	var fw: float = a["frame_w"]
	var fh: float = a["frame_h"]
	var cols: int = a["cols"]
	hero.region_rect = Rect2((hero_frame % cols) * fw, (hero_frame / cols) * fh, fw, fh)
	hero.offset = -Vector2(a["origin"][0], a["origin"][1])
	hero_refl.texture = hero.texture
	hero_refl.region_rect = hero.region_rect
	hero_refl.offset = Vector2(-float(a["origin"][0]), -(fh - float(a["origin"][1])))
	# 干笔边每 3 帧换一次噪声偏移（轻微“沸腾”），同一帧内不动
	(hero.material as ShaderMaterial).set_shader_parameter("boil", float(hero_frame / 3))


func _process(delta: float) -> void:
	drop_t = fmod(drop_t + delta, 1.4)
	var end: Array = layout["rain_line_end"]
	var fall: float = clamp((drop_t - 0.9) / 0.5, 0.0, 1.0)
	drop.position = Vector2(0, fall * fall * (912.0 - float(end[1])))
	drop.visible = fall < 0.98
	if not auto_play:
		return
	var a: Dictionary = hero_meta["anims"][hero_anim]
	hero_t += delta
	var step := 1.0 / float(a["fps"])
	while hero_t >= step:
		hero_t -= step
		var nf := hero_frame + 1
		if nf >= int(a["frames"]) and not a["loop"]:
			next_demo()
			return
		set_hero(hero_anim, nf)
	if demo_seq[demo_i][1] > 0.0:
		demo_left -= delta
		if demo_left <= 0.0:
			next_demo()


func next_demo() -> void:
	demo_i = (demo_i + 1) % demo_seq.size()
	demo_left = demo_seq[demo_i][1]
	hero_t = 0.0
	set_hero(demo_seq[demo_i][0], 0)


func set_post(on: bool) -> void:
	kuwa.visible = on
	(grade.material as ShaderMaterial).set_shader_parameter("enabled", on)


func capture(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var shots := [
		["01_待机", "idle", 4, true],
		["02_出刀", "attack1", 3, true],
		["03_跑", "run", 2, true],
		["04_待机_不过后期", "idle", 4, false],
	]
	for s in shots:
		set_hero(s[1], s[2])
		set_post(s[3])
		for r in rains:
			(r.material as ShaderMaterial).set_shader_parameter("t_override", 3.25)
		drop_t = 1.1
		for k in 3:
			await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(dir.path_join(s[0] + ".png"))
		print("captured ", s[0], " ", img.get_size())
	get_tree().quit()
