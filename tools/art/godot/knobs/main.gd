extends Node
## 边走边拧：地底三间连着走，镜头正对侧面，四个钮当场换画风。
##   godot --path .                               玩
##   godot --path . -- --room 蜡根桥 --go 20 --set 1,1,1,0,2 …     从哪开始；钮依次是 底子,密度,线,颜色,人物，各从 0 数起
##     --shot 图.png                              出一张图就关
##     --roll 目录 [--run 60 --slow 8]             录两段：slow 镜头每格挪四分之一像素，run 照跑步的快慢
##       --zoom                                    再录镜头推近、拉远，每处八格
##     --clear 数.json [--every 2.5]              沿路量人和濡墨鹤身后有多亮（0–10）
##     --bench 数.json [--sec 3]                   一档一档量帧
##     --nohero 不画主角   --size 1920x1080 画面多大   --nomsaa 关去锯齿   --near 1.333 镜头推近几倍   --deep 0 纵深压平

const SAMPLES := 1080            ## 像素画法先画到差不多这么高，再几个小点并一格
const STEPS := 26.0            ## 像素画法从黑到白分几档
const ZOOMS := [1.333, 0.75]        ## 量推拉时停在哪几处：1.333 是特写（一屏竖着 7.9 米），0.75 是看景（14 米）
const TURN := {KEY_Q: "base", KEY_T: "dense", KEY_W: "line", KEY_E: "color", KEY_R: "body"}
## 镜头三种远近，照新工程 taper/camera/follow_cam.gd：view 一屏竖着装下多少米，pace 越大推拉越快
const SHOTS := [["平时", 10.5, 7.0], ["特写", 7.875, 15.0], ["看景", 14.0, 3.2]]
const FILE := "我拧的画风.txt"

var knobs := Knobs.new()
var before: Array = []            ## 上一组，空格来回比
var walk: Walk
var view: SubViewport            ## 房间和人
var small: SubViewport            ## 颜色和格子，像素画法是低分辨率
var screen: TextureRect
var grade: ShaderMaterial
var hud: Label
var note: Label
var veil: ColorRect
var shot := 0                    ## 镜头现在要去哪一种远近
var tall := 10.5                ## 眼下一屏装下多少米
var rush := 0.0
var fixed := Vector2i.ZERO
var busy := true
var fade: Tween
var tour: Dictionary = {}            ## 每一组走了多少秒


func _has(k: String) -> bool:
	return OS.get_cmdline_user_args().has(k)


func _arg(k: String, other := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(k)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else other


func _ready() -> void:
	view = SubViewport.new()
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	small = SubViewport.new()
	small.disable_3d = true
	small.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(small)
	var pass_ := ColorRect.new()
	pass_.set_anchors_preset(Control.PRESET_FULL_RECT)
	grade = ShaderMaterial.new()
	grade.shader = load("res://shader/grade.gdshader")
	grade.set_shader_parameter("src", view.get_texture())
	pass_.material = grade
	small.add_child(pass_)
	screen = TextureRect.new()
	screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	screen.texture = small.get_texture()
	var m := ShaderMaterial.new()
	m.shader = load("res://shader/crisp.gdshader")
	m.set_shader_parameter("src", small.get_texture())
	screen.material = m
	add_child(screen)
	walk = Walk.new()
	view.add_child(walk)
	hud = _label(Vector2(28, 22))
	note = _label(Vector2(28, 0))
	note.modulate.a = 0.0
	veil = ColorRect.new()
	veil.color = Color(0, 0, 0, 0)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(veil)
	if _has("--size"):
		var q := _arg("--size").split("x")
		fixed = Vector2i(int(q[0]), int(q[1]))
	knobs.take(_arg("--set").split(",") if _has("--set") else Knobs.START[0].set)
	before = Knobs.START[3].set
	get_tree().root.size_changed.connect(fit)
	walk.hero.visible = not _has("--nohero")
	walk.zoom = float(_arg("--near", "1"))
	walk.deep = int(_arg("--deep", "1"))
	_go(_arg("--room", Walk.ROOMS[0]), float(_arg("--go", "3")), 1.0)
	if _has("--shot"):
		await _settle()
		small.get_texture().get_image().save_png(_arg("--shot"))
		get_tree().quit()
	elif _has("--roll"):
		_roll(_arg("--roll"))
	elif _has("--clear"):
		_clear(_arg("--clear"))
	elif _has("--bench"):
		_bench(_arg("--bench"))
	else:
		busy = false


func _label(at: Vector2) -> Label:
	var l := Label.new()
	l.position = at
	l.add_theme_color_override("font_color", Color(0.86, 0.87, 0.90))
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	add_child(l)
	return l


## 钮拧过、窗口变了、进了新房间，都来这里对一遍
func fit() -> void:
	var win := fixed if fixed != Vector2i.ZERO else get_tree().root.size
	var area := Vector2i(win.x, roundi(win.x * 9.0 / 16.0))
	if area.y > win.y:
		area = Vector2i(roundi(win.y * 16.0 / 9.0), win.y)
	screen.size = area
	screen.position = (win - area) / 2
	var low := knobs.low()
	var block := maxi(2, roundi(float(SAMPLES) / low)) if low > 0 else 0
	small.size = Vector2i(low * 16 / 9, low) if low > 0 else area
	view.size = small.size * block if low > 0 else area
	view.msaa_3d = Viewport.MSAA_DISABLED if low > 0 or _has("--nomsaa") else Viewport.MSAA_4X
	grade.set_shader_parameter("block", maxi(block, 1))
	grade.set_shader_parameter("steps", STEPS if low > 0 else 0.0)
	grade.set_shader_parameter("own", float(knobs.color))
	var t: Color = Walk.TINT[walk.room]
	grade.set_shader_parameter("tint", Vector3(t.r, t.g, t.b))
	walk.dress(knobs, block)
	walk.follow()
	_say(area)


func _say(area: Vector2i) -> void:
	var o := PackedStringArray()
	for i in Knobs.START.size():
		o.append("%s%d %s" % ["▶ " if knobs.give() == Knobs.START[i].set else "", i + 1, Knobs.START[i].name])
	var rows := PackedStringArray(["　".join(o), ""])
	for k: String in Knobs.ORDER:
		if k == "dense" and knobs.base == 0:
			continue
		var opts := PackedStringArray()
		for i in Knobs.NAMES[k].size():
			opts.append(("【%s】" if i == knobs.get(k) else "　%s　") % Knobs.NAMES[k][i])
		rows.append("%s　%s　%s" % [OS.get_keycode_string(TURN.find_key(k)), Knobs.TITLE[k], "".join(opts)])
	var far := PackedStringArray()
	for i in SHOTS.size():
		far.append(("【%s】" if i == shot else "　%s　") % SHOTS[i][0])
	rows.append("\nZ　远近　" + "".join(far))
	far.clear()
	for i in Walk.DEPTH.size():
		far.append(("【%s】" if i == walk.deep else "　%s　") % Walk.DEPTH[i][0])
	rows.append("C　纵深　" + "".join(far))
	for k: String in Knobs.FAIL:
		if Knobs.FAIL[k].has(knobs.get(k)):
			rows.append("× " + Knobs.FAIL[k][knobs.get(k)])
	if walk.guest:
		rows.append("前面站着的裁缝只当模特，不会动手。按 R 看三种人物画法")
	rows.append("\n← → 走　Shift 慢走　空格 和上一组来回比　S 存下这一组　H 收起字　F 全屏或小窗口　Esc 退出")
	hud.text = "\n".join(rows)
	var big := area.y / 1080.0
	for l: Label in [hud, note]:
		l.add_theme_font_size_override("font_size", maxi(int(24 * big), 17))
		l.add_theme_constant_override("outline_size", int(8 * big))
	note.position.y = area.y - 70 * big


func _go(room: String, metre: float, dir: float) -> void:
	walk.enter(room, metre, dir)
	fit()


func _process(dt: float) -> void:
	if busy:
		return
	var key := str(knobs.give())
	tour[key] = tour.get(key, 0.0) + dt
	_zoom(minf(dt, 0.05))
	var dir := Input.get_axis("ui_left", "ui_right")
	var to := walk.step(minf(dt, 0.05), dir, Input.is_key_pressed(KEY_SHIFT))
	if not to.is_empty():
		busy = true
		var t := create_tween()
		t.tween_property(veil, "color:a", 1.0, 0.3)
		await t.finished
		_go(to[0], to[1], to[2])
		await _settle(2)
		busy = false
		create_tween().tween_property(veil, "color:a", 0.0, 0.4)


## 推拉：慢起、慢停、不过头，和新工程同一个算法。像素画法的格子在屏幕上一直一样大，推近了人占的格子多，拉远了少
func _zoom(dt: float) -> void:
	var to: float = SHOTS[shot][1]
	var pace: float = SHOTS[shot][2]
	var off := tall - to
	var j := (rush + pace * off) * dt
	var e := exp(-pace * dt)
	tall = to + (off + j) * e
	rush = (rush - pace * j) * e
	walk.zoom = SHOTS[0][1] / tall


func _unhandled_key_input(e: InputEvent) -> void:
	var k := e as InputEventKey
	if not k.pressed or k.echo:
		return
	var code := k.physical_keycode
	if code == KEY_ESCAPE:
		get_tree().quit()
	elif code == KEY_F:
		var w := get_window()
		w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
	if busy:
		return
	var was := knobs.give()
	if TURN.has(code):
		if TURN[code] == "dense" and knobs.base == 0:
			_tell("密度只管高精像素，先按 Q 换过去")
			return
		knobs.turn(TURN[code])
	elif code >= KEY_1 and code < KEY_1 + Knobs.START.size():
		knobs.take(Knobs.START[code - KEY_1].set)
	elif code == KEY_SPACE:
		knobs.take(before)
	elif code == KEY_Z:
		shot = (shot + 1) % SHOTS.size()
		_say(Vector2i(screen.size))
	elif code == KEY_C:
		walk.deep = 1 - walk.deep
		walk.follow()
		_say(Vector2i(screen.size))
	elif code == KEY_S:
		_save()
	elif code == KEY_H:
		hud.visible = not hud.visible
	if knobs.give() != was:
		before = was
		fit()


func _tell(text: String) -> void:
	note.text = text
	note.modulate.a = 1.0
	if fade:
		fade.kill()
	fade = create_tween()
	fade.tween_property(note, "modulate:a", 0.0, 1.0).set_delay(4.0)


## 存在程序旁边，接着往后写，不盖掉从前存的
func _save() -> void:
	var dir := OS.get_executable_path().get_base_dir() if OS.has_feature("template") else ProjectSettings.globalize_path("user://")
	var path := dir.path_join(FILE)
	var f := FileAccess.open(path, FileAccess.READ_WRITE) if FileAccess.file_exists(path) else FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		_tell("没存成：%s 写不进去" % path)
		return
	f.seek_end()
	f.store_string("%s　%s 第 %d 米，远近：%s，纵深：%s\r\n%s\r\n编号 %s\r\n到现在各组走了多久：" % [Time.get_datetime_string_from_system(false, true), walk.room, int(walk.went), SHOTS[shot][0], Walk.DEPTH[walk.deep][0], knobs.say(), ",".join(knobs.give().map(func(v: int) -> String: return str(v)))])
	for k: String in tour:
		if tour[k] > 10.0:
			f.store_string("%s %d 分 %d 秒；" % [k, int(tour[k]) / 60, int(tour[k]) % 60])
	f.store_string("\r\n\r\n")
	f.close()
	_tell("存好了：" + path)


func _settle(n := 3) -> void:
	for i in n:
		await RenderingServer.frame_post_draw


# ---- 量 ----

func _roll(dir: String) -> void:
	hud.hide()                        # 像素画法录的是整个窗口，字不能录进去
	for z: float in ZOOMS if _has("--zoom") else []:
		var at := "%s/zoom_%d" % [dir, roundi(z * 100)]
		DirAccess.make_dir_recursive_absolute(at)
		walk.went = float(_arg("--go", "3"))
		walk.gait = Walk.STAND
		walk.stage.set_all("clock", 0.0)
		for i in 8:
			walk.zoom = z * (1.0 + (i - 4) * 0.00045)      # 画面上的点平均挪四分之一像素，和 slow 一样快
			walk.follow(1.0)
			await _settle(1)
			_grab().save_png("%s/%04d.png" % [at, i])
	walk.zoom = 1.0
	var width := 9.7 * 2.0            # 人走的那条线上一屏多宽（米），五间都差不多
	for part: Array in [["slow", int(_arg("--slow", "8")), width / 1920.0 / 4.0], ["run", int(_arg("--run", "60")), Walk.PACE / 60.0]]:
		if part[1] == 0:
			continue
		var to := "%s/%s" % [dir, part[0]]
		DirAccess.make_dir_recursive_absolute(to)
		walk.went = float(_arg("--go", "3"))
		walk.gait = Walk.STAND if part[0] == "slow" else Walk.RUN
		walk.stage.set_all("clock", 0.0)
		for i: int in part[1]:
			walk.went += part[2]
			if part[0] == "run":
				walk.clock += 1.0 / 60.0
				walk.stage.set_all("clock", walk.clock)
				for f in walk.foes:
					f.live(1.0 / 60.0)
			walk.follow(1.0)
			await _settle(1)            # 画面会晚一格，每一格都一样晚，不碍事
			_grab().save_png("%s/%04d.png" % [to, i])
	get_tree().quit()


func _grab() -> Image:
	return small.get_texture().get_image() if knobs.base == 0 else get_tree().root.get_texture().get_image()


## 人和濡墨鹤都先藏起来，只看他们上身那一块身后有多亮。鹤量它站在主角前头 4 米时
func _clear(out: String) -> void:
	walk.hero.hide()
	walk.shade.hide()
	for f in walk.foes:
		f.hide()
	var rows: Array[Dictionary] = []
	var u := 0.0
	while u <= walk.long():
		walk.went = u
		walk.follow(1.0)
		walk.shade.hide()
		await _settle(2)
		var im := small.get_texture().get_image()
		rows.append({at = u, hero = _value(im, walk.on(walk.foot, u), 0.8, 1.75, 0.25), foe = _value(im, walk.on(walk.foot, minf(u + 4.0, walk.long())) + Walk.BACK * Foe.ASIDE, 1.7, 3.0, 0.35)})
		u += float(_arg("--every", "2.5"))
	var f := FileAccess.open(out, FileAccess.WRITE)
	f.store_string(JSON.stringify({room = walk.room, set = knobs.give(), rows = rows}))
	f.close()
	get_tree().quit()


## 世界里竖着的一块（离地 low 到 high 米、左右各 half_ 米）在画面上平均多亮；出了画面是 -1
func _value(im: Image, at: Vector3, low: float, high: float, half_: float) -> float:
	var right := walk.cam.global_basis.x
	var sum := 0.0
	var n := 0
	for i in 9:
		for j in 9:
			var p := at + right * half_ * (i / 4.0 - 1.0) + Vector3.UP * lerpf(low, high, j / 8.0)
			var q := walk.seen(p) * Vector2(im.get_size())
			if q.x < 0 or q.y < 0 or q.x >= im.get_width() or q.y >= im.get_height():
				continue
			var y := im.get_pixelv(Vector2i(q)).srgb_to_linear().get_luminance()
			sum += (116.0 * pow(y, 1.0 / 3.0) - 16.0) / 10.0 if y > 0.008856 else 90.33 * y
			n += 1
	return sum / n if n > 40 else -1.0


func _bench(out: String) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	hud.hide()
	var span := float(_arg("--sec", "3"))
	var ids: Array[RID] = [view.get_viewport_rid(), small.get_viewport_rid(), get_tree().root.get_viewport_rid()]
	var sets: Array = [[0, 1, 0, 0, 0], [0, 1, 1, 0, 0], [0, 1, 2, 0, 0], [1, 0, 0, 0, 0], [1, 1, 0, 0, 0], [1, 2, 0, 0, 0], [1, 2, 2, 1, 2]]
	var rows: Array[Dictionary] = []
	var names: Array = [walk.room] if _has("--room") else Walk.ROOMS
	for room: String in names:
		for v: Array in sets:
			knobs.take(v)
			_go(room, 0.0, 1.0) if walk.room != room else fit()
			var all := ids.duplicate()
			if walk.stage._mirror:
				all.append(walk.stage._mirror.get_viewport_rid())
			for id: RID in all:
				RenderingServer.viewport_set_measure_render_time(id, true)
			await _settle(15)
			var ms: Array[float] = []
			var gpu: Array[float] = []
			var t0 := Time.get_ticks_usec()
			var last := t0
			walk.gait = Walk.RUN
			while last - t0 < span * 1e6 or ms.size() < 3:            # 这几秒里从头走到尾
				walk.went = walk.long() * minf((last - t0) / (span * 1e6), 1.0)
				walk.follow(1.0)
				await RenderingServer.frame_post_draw
				var t := Time.get_ticks_usec()
				ms.append((t - last) / 1000.0)
				var g := 0.0
				for id: RID in all:
					g += RenderingServer.viewport_get_measured_render_time_gpu(id)
				gpu.append(g)
				last = t
			ms.sort()
			gpu.sort()
			rows.append({room = room, set = v, say = knobs.say(), draw = "%dx%d" % [view.size.x, view.size.y], frames = ms.size(),
				ms_mid = ms[ms.size() / 2], ms_99 = ms[int(ms.size() * 0.99)], gpu_mid = gpu[gpu.size() / 2], gpu_99 = gpu[int(gpu.size() * 0.99)]})
	var f := FileAccess.open(out, FileAccess.WRITE)
	f.store_string(JSON.stringify({gpu = RenderingServer.get_video_adapter_name(), api = RenderingServer.get_video_adapter_api_version(), rows = rows}, "\t"))
	f.close()
	get_tree().quit()
