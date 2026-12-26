extends Node3D
## 装上一间看一眼、走一遍、量一量。没有显卡也能跑，慢一点：
##   godot --path .                                            五间连着走：左右方向键走，走到头进下一间，针尖的平台上按 ↓ 进拱门；按住 Shift 慢走，Esc 关
##   godot --path . -- --room 针尖栈道                         从这一间开始，也可以写 1 到 5
##   … --shot 图.png [--cam 图] [--go 38.5] [--eye x,y,z,看x,看y,看z,焦距÷宽] [--fine]      出一张图
##   … --film 目录 [--from 0 --to 100 --fps 15 --pace 4.4 --open 2.5]      从头走一遍，一帧帧存下来；open：开头那个镜头停几秒
##   … --film 目录 --cam 图 [--crop 0.6,0,1,0.45] [--cue 0.7:幕:1,7:幕:0 --long 13]      镜头钉住只录一块；cue：第几秒叫哪一样动、停；--stay 7.4 换成人站在那儿的镜头
##   … --frames 60                                             量每帧多少毫秒
##   … --still                                                 吊着的东西停住不晃，拿来和图对
##   … --shots "a.png=图@裙转:0.25,门:1,幕:0.5"                能动的件摆成什么样再出图，写法见 act.gd
##   … --old                                                   会动的布还用照图投上去的那一版
##   … --bright 4                                              整个提亮四倍，查暗处有没有穿帮；--cut 0 或 1：挡路的崖不剖、全剖

const PACE := 4.4            ## 跑起来每秒几米
const GLIDE := 3.0            ## 从开头的镜头滑到人身后用几秒
enum { RUN, WALK, STAND }

## 几间顺着路排；走到头接哪一间、从第几米开始。door：拱门在人的左手边、靠镜头这一侧，站在第几米到第几米之间按 ↓ 进哪一间
const ROOMS := ["空壳静海", "针尖栈道", "蜡根石阶", "蜡根桥", "针尖黑湖"]
const LINKS := {
	"空壳静海": {"right": ["针尖栈道", 0.0]},
	"针尖栈道": {"left": ["空壳静海", 999.0], "right": ["针尖黑湖", 0.0], "door": ["蜡根石阶", 0.0, 45.5, 53.0]},
	"蜡根石阶": {"left": ["针尖栈道", 48.5], "right": ["蜡根桥", 0.0]},
	"蜡根桥": {"left": ["蜡根石阶", 999.0]},
	"针尖黑湖": {"left": ["针尖栈道", 999.0]},
}

const Stage := preload("res://stage.gd")
const Act := preload("res://act.gd")
const Man := preload("res://man.gd")

static var next := []            ## 从隔壁走过来的：哪一间、第几米、脸朝哪边

var stage: Stage
var act: Act            ## 能动的件：裙子、门、幕、弦轮；有的房间没有
var room := ""
var cam: Camera3D
var world: Environment
var hero: Node3D            ## 平的一张剪影；房间 json 里有 man 的，是立体的 man.gd
var shade: MeshInstance3D
var way: Dictionary = {}
var foot: Array = []
var eye: Array = []
var look: Array = []
var went := 0.0
var lens := 0.52
var aspect := 768.0 / 1344.0
var opening := 0.0            ## 开场还剩几秒
var behind := 0.0            ## 开场：人离起点还差几米
var gait := RUN            ## 人在跑、在走、还是站着
var clock := 0.0
var veil: ColorRect            ## 换房间时盖上的黑
var tip: Label            ## 拱门跟前的提示
var leaving := false


func _args() -> PackedStringArray:
	return OS.get_cmdline_user_args()


func _has(key: String) -> bool:
	return _args().has(key)


func _arg(key: String, other := "") -> String:
	var i := _args().find(key)
	return _args()[i + 1] if i >= 0 and i + 1 < _args().size() else other


func _ready() -> void:
	var began := Time.get_ticks_msec()
	_build()
	if _has("--still"):            # 吊着的东西都停住，拿来和图对
		stage.set_all("sway", 0.0)
		if act:
			act.swing = 0.0
	if _arg("--bright"):
		stage.set_all("dim", float(_arg("--bright")))
	if _has("--fine"):
		get_window().size *= 2
		get_window().content_scale_size = get_window().size
	if _free() or _has("--msaa"):
		get_viewport().msaa_3d = Viewport.MSAA_4X
	if _free():
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
		_cover()
		if not next:
			_window()
			_hint("← →  走        Shift  慢走        F  全屏        Esc  关%s" % ("\n" + act.SAYS if act else ""))
			opening = 2.5 + GLIDE
			behind = 99.0
	if _arg("--eye"):
		var e := _arg("--eye").split_floats(",")
		_stand(Vector3(e[0], e[1], e[2]), (Vector3(e[3], e[4], e[5]) - Vector3(e[0], e[1], e[2])).normalized(), Vector3.UP, e[6] if e.size() > 6 else 0.52)
	elif next:
		went = minf(next[1], _long())
		_follow(next[2])
	elif _arg("--go") and not foot.is_empty():
		went = float(_arg("--go"))
		_follow(1.0)
	else:
		_picture(_arg("--cam", "图"))
	print("装载 %d 毫秒" % (Time.get_ticks_msec() - began))
	for i in 3:
		await RenderingServer.frame_post_draw
	print("一帧 %d 个三角面，%d 次绘制；贴图 %.0f MB，网格 %.0f MB" % [
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0])
	if _arg("--shot"):
		_shoot(_arg("--shot"))
	if _arg("--shots"):            # 一口气出好几张：名字=米数 或 名字=图
		for q in _arg("--shots").split(";"):
			var b := q.get_slice("@", 0).split("=")
			if act:
				act.snap(q.get_slice("@", 1) if q.contains("@") else "")
			if b[1].is_valid_float():
				went = float(b[1])
				hero.visible = not _has("--nohero")
				shade.visible = hero.visible
				_follow(1.0)
			elif b[1].contains(","):
				var e := b[1].split_floats(",")
				_stand(Vector3(e[0], e[1], e[2]), (Vector3(e[3], e[4], e[5]) - Vector3(e[0], e[1], e[2])).normalized(), Vector3.UP, e[6] if e.size() > 6 else 0.52)
			else:
				_picture(b[1])
			for i in 2:
				await RenderingServer.frame_post_draw
			_shoot(b[0])
	if _arg("--film"):
		await _film(_arg("--film"))
	var n := int(_arg("--frames", "0"))
	if n > 0:
		var ms := PackedFloat64Array()
		for i in n:
			var t := Time.get_ticks_usec()
			await RenderingServer.frame_post_draw
			ms.append((Time.get_ticks_usec() - t) / 1000.0)
		ms.sort()
		print("每帧中位 %.1f 毫秒，最长 %.1f 毫秒" % [ms[n / 2], ms[n - 1]])
	if not _free():
		get_tree().quit()


## 把一间搭起来：场景、镜头、底色、路、人
func _build() -> void:
	stage = Stage.new()
	add_child(stage)
	room = next[0] if next else _arg("--room", _first())
	room = ROOMS[int(room) - 1] if room.is_valid_int() else room
	stage.open("res://stage", room)
	if stage.info.has("moves"):
		act = Act.new(stage)
	cam = Camera3D.new()
	add_child(cam)
	cam.near = 0.25
	cam.far = 600.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	var w := WorldEnvironment.new()
	w.environment = Environment.new()
	w.environment.background_mode = Environment.BG_COLOR
	var v: Array = stage.info.get("void", [0, 0, 0])
	w.environment.background_color = Color(v[0], v[1], v[2]).linear_to_srgb()
	w.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	world = w.environment
	add_child(w)
	if stage.info.has("way"):
		way = stage.info["way"]
		foot = way["foot"].map(_v)
		eye = way["eye"].map(_v)
		look = way["look"].map(_v)
		_hero()


func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _first() -> String:
	if FileAccess.file_exists("res://stage/%s.json" % ROOMS[0]):
		return ROOMS[0]
	for f in DirAccess.get_files_at("res://stage"):
		if f.ends_with(".json"):
			return f.trim_suffix(".json")
	return ""


## 直接开着玩，不是出图、录像、量帧
func _free() -> bool:
	return not (_arg("--shot") or _arg("--shots") or _arg("--film") or _arg("--frames"))


## 一打开是个小窗口，占屏幕六成宽，放在当中；按 F 才全屏
func _window() -> void:
	var w := get_window()
	var area := DisplayServer.screen_get_usable_rect(w.current_screen)
	var wide := minf(area.size.x * 0.6, area.size.y * 0.8 * 16.0 / 9.0)
	w.mode = Window.MODE_WINDOWED
	w.size = Vector2i(int(wide), int(wide * 9.0 / 16.0))
	w.position = area.position + (area.size - w.size) / 2


func _shoot(path: String) -> void:
	var shot := get_viewport().get_texture().get_image()
	if _has("--fine"):
		shot.shrink_x2()
	if path.ends_with(".jpg"):
		shot.save_jpg(path, 0.93)
	else:
		shot.save_png(path)


## tall：整幅画面高是宽的几成，--crop 只照其中一块的时候要用
func _stand(at: Vector3, ahead: Vector3, up: Vector3, l: float, shift := Vector2.ZERO, tall := 0.5625) -> void:
	if _arg("--crop"):            # 左、上、右、下，都除以画面宽
		var e := _arg("--crop").split_floats(",")
		var w := e[2] - e[0]
		l /= w
		shift = (shift + Vector2((e[0] + e[2]) / 2.0 - 0.5, tall / 2.0 - (e[1] + e[3]) / 2.0)) / w
	lens = l
	cam.look_at_from_position(at, at + ahead, up)
	cam.size = cam.near / lens
	cam.frustum_offset = shift * cam.near / lens
	stage.reflect_from(cam, lens, aspect)
	stage.glow(at, ahead)


## 用户那张图的镜头
func _picture(name: String) -> void:
	var c: Dictionary = stage.info["cams"][name]
	_mood(0.0)
	_stand(_v(c["at"]), _v(c["ahead"]), -_v(c["down"]), c["lens"], _shift(c), c["aspect"])
	stage.set_all("cut", Vector4.ZERO)
	stage.set_all("cut_gate", 0.0)
	if hero:
		_place()
		hero.visible = c.get("hero", true) and not _has("--nohero") # 有的图上人正好挡住要看的
		shade.visible = hero.visible


## 画面整个往上下左右挪多少（÷ 画面宽）：平着看、竖线不歪的镜头用
func _shift(c: Dictionary) -> Vector2:
	return Vector2(c["shift"][0], c["shift"][1]) if c.has("shift") else Vector2.ZERO


# ---------------- 沿路走 ----------------

func _hero() -> void:
	if stage.info.has("man") and FileAccess.file_exists("res://stage/人模.json"):
		hero = Man.new("res://stage", 1 | Stage.HERO_LAYER)
		hero.room(stage.info["man"])
		stage.with_man(hero)
		stage.cast_ready()
		hero.visible = not _has("--nohero")
		add_child(hero)
		_shade()
		return
	var flat_ := MeshInstance3D.new()
	hero = flat_
	var q := QuadMesh.new()            # 一格 528×400 像素，一米 205.7 像素，脚在 (288, 384)
	q.size = Vector2(528, 400) / 205.714
	q.center_offset = Vector3((264.0 - 288.0) / 205.714, (384.0 - 200.0) / 205.714, 0)
	flat_.mesh = q
	var m := ShaderMaterial.new()
	m.shader = load("res://shader/hero.gdshader")
	m.set_shader_parameter("tex", Stage.picture("res://stage", "人"))
	flat_.material_override = m
	flat_.layers = 1 | Stage.HERO_LAYER
	hero.visible = not _has("--nohero")
	add_child(hero)
	_shade()


func _shade() -> void:
	shade = MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(1.35, 0.85)
	shade.mesh = p
	var m2 := ShaderMaterial.new()
	m2.shader = load("res://shader/foot.gdshader")
	shade.material_override = m2
	shade.visible = hero.visible
	add_child(shade)


func _on(a: Array, u: float) -> Vector3:
	var x := clampf(u / float(way["step"]), 0.0, a.size() - 1.001)
	return (a[int(x)] as Vector3).lerp(a[int(x) + 1], x - int(x))


func _long() -> float:
	return (foot.size() - 1) * float(way["step"])


## 湖上那层薄雾跟着路变：0 是开头那张图，1 是跟着人走
func _mood(k: float) -> void:
	stage.walk = k
	var a: Dictionary = stage.info.get("fog", {})
	var b: Dictionary = stage.info.get("fog_walk", {})
	for key: String in b:
		if b[key] is Array:
			var z := []
			for i in b[key].size():
				z.append(lerpf(a[key][i], b[key][i], k))
			stage.air({key: z})
		else:
			stage.air({key: lerpf(a[key], b[key], k)})
	for name: String in stage.info.get("mats_walk", {}):            # 个别材质跟着人走的时候亮一点、暗一点
		var c: Dictionary = stage.info["mats_walk"][name]
		var old: Dictionary = stage.info["lake"]["mat"] if name == "水" else stage.info["mats"][name]
		for key: String in c:
			var v0: Variant = stage._value("", old[key])
			var v1: Variant = stage._value("", c[key])
			stage.mats[name].set_shader_parameter(key, v0 + (v1 - v0) * k)
	var v: Array = stage.info.get("void", [0, 0, 0])
	var u: Array = stage.info.get("void_walk", v)
	world.background_color = Color(lerpf(v[0], u[0], k), lerpf(v[1], u[1], k), lerpf(v[2], u[2], k)).linear_to_srgb()


func _follow(dir: float) -> void:
	went = clampf(went, 0.0, _long())
	var at := _on(eye, went)
	var to := _on(look, went)
	var l: float = way["lens"]
	if way.has("lenses"):
		var x := clampf(went / float(way["step"]), 0.0, eye.size() - 1.001)
		l = lerpf(way["lenses"][int(x)], way["lenses"][int(x) + 1], x - int(x))
	var up := Vector3.UP
	var k := 1.0
	var off := _shift(way)
	if way.has("shifts"):            # 镜头平着挪、画面往回带的房间：每一步挪多少不一样
		var x := clampf(went / float(way["step"]), 0.0, eye.size() - 1.001)
		off.x += lerpf(way["shifts"][int(x)], way["shifts"][int(x) + 1], x - int(x))
	if opening > 0.0:            # 开场：从图上那个镜头滑过来
		k = smoothstep(0.0, 1.0, 1.0 - opening / GLIDE)
		var c: Dictionary = stage.info["cams"]["图"]
		var a := Basis.looking_at(_v(c["ahead"]), -_v(c["down"])).get_rotation_quaternion()
		var q := a.slerp(Basis.looking_at(to, up).get_rotation_quaternion(), k)
		at = _v(c["at"]).lerp(at, k)
		to = q * Vector3.FORWARD
		up = q * Vector3.UP
		l = lerpf(c["lens"], l, k)
		off = _shift(c).lerp(off, k)            # 图上那个镜头画面是往下挪过的，不跟着挪，开场头两秒就会看见画框上头没搭的地方
	_mood(k)            # 先定雾多厚，摆镜头的时候才挑得对灯边上的雾
	_stand(at, to, up, l, off)
	stage.part(at, to, (_on(foot, went) - at).dot(to), k)
	if way.has("mirror"):            # 走到第几米以后看不见磨光的地面了
		var m := 1.0 - smoothstep(way["mirror"][0], way["mirror"][1], went)
		if way.has("mirror_up"):            # 有两层路：上了台阶，换成照上头那层。[从第几米, 到第几米, 上头多高, 底下多高]
			var up_: Array = way["mirror_up"]
			stage.mirror_level(up_[2] if went > up_[0] else up_[3])
			m = maxf(m, smoothstep(up_[0], up_[1], went))
		stage.mirror_fade(m)
	if way.has("cut"):            # 崖挡在人前头就剖开
		var x := clampf(went / float(way["step"]), 0.0, eye.size() - 1.001)
		var c: float = lerpf(way["cut"][int(x)], way["cut"][int(x) + 1], x - int(x)) * k
		if _arg("--cut"):
			c = float(_arg("--cut"))
		var f := _on(foot, went)
		var d := _on(look, went)
		stage.set_all("cut", Vector4(f.x, f.y, f.z, c))
		stage.set_all("cut_dir", Vector2(d.x, d.z).normalized())
		if way.has("cut_gate"):            # 路边的拱门另算：等它出了画面再放回来
			var g: float = lerpf(way["cut_gate"][int(x)], way["cut_gate"][int(x) + 1], x - int(x)) * k
			stage.set_all("cut_gate", c if _arg("--cut") else g)
	hero.visible = behind < 4.5 and not _has("--nohero")
	shade.visible = hero.visible
	_place()
	if dir != 0.0 and hero is Man:
		hero.scale.x = signf(dir)
	elif dir != 0.0:
		(hero.material_override as ShaderMaterial).set_shader_parameter("flip", 0.0 if dir > 0.0 else 1.0)


## 人和脚下的影子放到路上，人总侧着身朝镜头
func _place() -> void:
	hero.position = _on(foot, went)
	if behind > 0.0:            # 开场：人从起点后头跑进来
		hero.position += (foot[0] - foot[1]).normalized() * behind
	if way.has("wet"):
		_ripple()
	if hero is Man:
		_walk()
		return
	hero.rotation = Vector3(0, atan2(cam.position.x - hero.position.x, cam.position.z - hero.position.z), 0)
	var cell := 36 + int(clock * 4.5) % 12            # 图上头 18 格是跑，再 18 格是走，后 12 格是站着喘气
	if gait != STAND:
		cell = gait * 18 + posmod(int(floorf((went - behind) / (2.6 if gait == RUN else 1.75) * 18.0)), 18)
	(hero.material_override as ShaderMaterial).set_shader_parameter("cell", float(cell))
	_under()


func _under() -> void:
	var ahead := (_on(foot, went + 0.6) - _on(foot, went - 0.6)).normalized()
	var side := ahead.cross(Vector3.UP).normalized()
	shade.transform = Transform3D(Basis(ahead, side.cross(ahead), side), hero.position + Vector3(0, 0.05, 0))


## 立体的主角：顺着路侧着身，骨头照动作摆，身上的光照场地里的灯换
func _walk() -> void:
	var ahead := (_on(foot, went + 0.6) - _on(foot, went - 0.6)) * Vector3(1, 0, 1)
	hero.rotation = Vector3(0, atan2(-ahead.z, ahead.x), 0)
	if gait == STAND:
		hero.pose("idle", clock / 2.667)
	else:
		var clip := "run" if gait == RUN else "walk"
		hero.pose(clip, (went - behind) / float(Man.STRIDE[clip]))
	hero.light(went)
	_under()
	stage.cast_from(hero)


## 踩在水里：最近六步，一步一圈
func _ripple() -> void:
	var drops: Array[Vector4] = []
	var last := floorf(went / 1.3)
	for i in 6:
		var u := (last - i) * 1.3
		var at := _on(foot, maxf(u, 0.0))
		drops.append(Vector4(at.x, at.z, (went - u) / PACE, 1.0 if u > 0.0 and at.y < float(way["wet"]) else 0.0))
	stage.lake.set_shader_parameter("drops", drops)
	shade.visible = hero.visible and hero.position.y > float(way["wet"])


func _hint(text: String) -> void:
	create_tween().tween_property(_label(text), "modulate:a", 0.0, 2.0).set_delay(8.0)


func _label(text: String, where := Control.PRESET_BOTTOM_LEFT) -> Label:
	var big := maxf(get_window().size.y / 1080.0, DisplayServer.screen_get_dpi() / 96.0 * 0.62)            # 窗口小、屏幕密，字也不能小到看不清
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", int(27 * big))
	l.add_theme_color_override("font_color", Color(0.86, 0.87, 0.90))
	l.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.8))
	l.add_theme_constant_override("outline_size", int(9 * big))
	var c := CanvasLayer.new()
	add_child(c)
	c.add_child(l)
	l.set_anchors_and_offsets_preset(where, Control.PRESET_MODE_MINSIZE, int(34 * big))
	return l


## 一进房间从黑里亮起来
func _cover() -> void:
	var c := CanvasLayer.new()
	c.layer = 2
	add_child(c)
	veil = ColorRect.new()
	veil.color = Color.BLACK
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(veil)
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	create_tween().tween_property(veil, "color:a", 0.0, 0.5)
	if LINKS.get(room, {}).has("door"):
		tip = _label("↓  进左边的拱门", Control.PRESET_CENTER_BOTTOM)
		tip.visible = false


func _go(to: Array, dir: float) -> void:
	if leaving or not FileAccess.file_exists("res://stage/%s.json" % to[0]):
		return
	leaving = true
	next = [to[0], to[1], dir]
	var t := create_tween()
	t.tween_property(veil, "color:a", 1.0, 0.35)
	t.tween_callback(get_tree().reload_current_scene)


func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		get_tree().quit()
	if not e.is_pressed() or e.is_echo():
		return
	var code: int = (e as InputEventKey).keycode
	if code == KEY_F or code == KEY_F11:
		var w := get_window()
		w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
	elif act and code >= KEY_1 and code < KEY_1 + act.LAG.size():
		act.toggle(act.LAG.keys()[code - KEY_1])


func _process(dt: float) -> void:
	if foot.is_empty() or not _free() or leaving:
		return
	clock += dt
	if act:
		act.step(dt, clock)
	var dir := Input.get_axis("ui_left", "ui_right")
	var slow := Input.is_key_pressed(KEY_SHIFT)
	if dir != 0.0:
		behind = 0.0
		went += dir * dt * (PACE * 0.42 if slow else PACE)
	if opening > 0.0:
		opening = maxf(opening - dt, 0.0)
		behind = minf(behind, maxf(opening - GLIDE * 0.55, 0.0) * PACE)
	var still := dir == 0.0 and behind == 0.0
	gait = STAND if still or went < 0.0 or went > _long() else WALK if slow and dir != 0.0 else RUN
	var over := went            # 走过头了多少：过了就进隔壁
	_follow(signf(dir))
	var link: Dictionary = LINKS.get(room, {})
	if over > _long() and link.has("right"):
		_go(link["right"], 1.0)
	elif over < 0.0 and link.has("left"):
		_go(link["left"], -1.0)
	if link.has("door"):
		tip.visible = went >= link["door"][2] and went <= link["door"][3]
		if tip.visible and (Input.is_action_just_pressed("ui_down") or Input.is_action_just_pressed("ui_up")):
			_go(link["door"], 1.0)


## 录一遍：开头那个镜头停一会，滑到人身后，一路跑到头
func _film(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var fps := float(_arg("--fps", "15"))
	var from := float(_arg("--from", "0"))
	var to := minf(float(_arg("--to", "999")), _long())
	var hold := float(_arg("--open", "2.0"))
	var pace := float(_arg("--pace", str(PACE)))
	gait = WALK if pace < 2.6 else RUN
	if act and stage.info.has("show"):
		await _perform(dir, fps, stage.info["show"])
		return
	var lead := int((hold + GLIDE) * fps) if hold > 0.0 else 0
	var n := lead + int((to - from) / pace * fps) + 1
	for i in range(int(_arg("--skip", "0")), n, int(_arg("--every", "1"))):
		var t := i / fps
		opening = maxf(hold + GLIDE - t, 0.0) if hold > 0.0 else 0.0
		went = from + maxf(t - hold - GLIDE * 0.45 if hold > 0.0 else t, 0.0) * pace
		behind = maxf(hold + GLIDE * 0.45 - t, 0.0) * pace if hold > 0.0 else 0.0
		stage.set_all("clock", t)
		_follow(1.0)
		await RenderingServer.frame_post_draw
		if not _has("--once"):            # 云端录得慢：一张只画一遍，快一倍
			await RenderingServer.frame_post_draw
		_shoot("%s/%04d.jpg" % [dir, i])


## 录能动的房间：照 json 里的 show 走。at：第几秒走到第几米；cue：第几秒叫哪一样动、停；long：一共几秒
func _perform(dir: String, fps: float, show: Dictionary) -> void:
	var hold := float(_arg("--open", "2.0"))
	var at: Array = show["at"]
	var cues: Array = show["cue"]
	if _arg("--cue"):
		cues = Array(_arg("--cue").split(",")).map(func(q: String) -> Array: return [float(q.get_slice(":", 0)), q.get_slice(":", 1), float(q.get_slice(":", 2))])
	var nailed := _arg("--cam") != ""            # 镜头钉在图上那个位置，不跟着人走
	if _arg("--stay"):            # 人站在第几米不动
		at = [[0.0, float(_arg("--stay"))], [1.0, float(_arg("--stay"))]]
	for i in int((hold + float(_arg("--long", str(show["long"])))) * fps):
		var t := i / fps - hold
		for c: Array in cues:
			if c[0] > t - 1.0 / fps and c[0] <= t:
				act.want[c[1]] = c[2]
		clock = i / fps
		act.step(1.0 / fps, clock)
		if i % int(_arg("--every", "1")) or t < float(_arg("--from", "-99")) or t > float(_arg("--to", "999")):
			continue
		opening = 0.0 if _arg("--stay") else clampf(GLIDE - t, 0.0, GLIDE)
		var k := 0
		while k < at.size() - 2 and t >= at[k + 1][0]:
			k += 1
		var pace: float = (at[k + 1][1] - at[k][1]) / (at[k + 1][0] - at[k][0])
		var where: float = at[k][1] + (clampf(t, at[k][0], at[k + 1][0]) - at[k][0]) * pace
		went = maxf(where, 0.0)
		behind = maxf(-where, 0.0)
		gait = STAND if pace == 0.0 or t > at[-1][0] else WALK if absf(pace) < 2.6 else RUN
		stage.set_all("clock", clock)
		if not nailed:
			_follow(signf(pace))
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		_shoot("%s/%04d.jpg" % [dir, i])
