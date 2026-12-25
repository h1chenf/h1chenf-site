extends Node3D
## 入口：搭房间、放人、架镜头。每一格按固定顺序走一遍：主角、木桩、墨点、镜头、练功房。
## 谁都不自己偷偷走，全由这里一格一格叫，练功房才能慢放和停住。
##
## 命令行（写在 -- 后面）：
##   --room=<名字>       直接进 rooms/<名字>/ 那一间，不写就是灰模房
##   --selftest[=a,b]    自检，跑完自己退出；写了名字就只跑那几条
##   --shot=<路径.png>   走一秒，截一张图，退出（要能渲染，不能用 --headless）
##   --script=<路径.gd>  跑一段脚本（func run(main)），云端拍图用

const Keys: GDScript = preload("res://core/keys.gd")
const Sound: GDScript = preload("res://core/sound.gd")
const Hero: GDScript = preload("res://hero/hero.gd")
const FollowCam: GDScript = preload("res://camera/follow_cam.gd")
const Ink: GDScript = preload("res://fx/ink.gd")
const Thread_: GDScript = preload("res://fx/thread.gd")
const Hud: GDScript = preload("res://ui/hud.gd")
const Pause: GDScript = preload("res://ui/pause.gd")
const Lab: GDScript = preload("res://lab/lab.gd")

var room: Node3D
var hero: CharacterBody3D
var cam: Camera3D
var ink: Ink
var thread: Thread_
var hud: Hud
var pause: Pause
var lab: Lab
var sound: Sound
var _script: RefCounted              # 留着，不然跑到一半就没了
var args: Dictionary[String, String] = {}


func _ready() -> void:
	Keys.install()
	get_tree().auto_accept_quit = true
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	hero = Hero.new()
	cam = FollowCam.new()
	ink = Ink.new()
	thread = Thread_.new()
	thread.hero = hero
	sound = Sound.new()
	sound.add_to_group("sound")
	for n: Node in [hero, cam, ink, thread, sound]:
		add_child(n)
	cam.current = true
	hero.struck.connect(_on_struck)
	hero.parried.connect(func(_at: Vector2) -> void: cam.push(Vector2(-hero.facing, 0.0), 2.0))
	hero.was_hit.connect(func() -> void: cam.push(Vector2(-hero.facing, 0.3), 3.5))
	enter_room(args.get("room", "grey"))
	_build_ui()
	if args.has("selftest"):
		sound.on = false
		var t: Node = (load("res://test/selftest.gd") as GDScript).new()
		t.main = self
		add_child(t)
	elif args.has("shot"):
		_shot(args["shot"])
	elif args.has("script"):
		_script = (load(args["script"]) as GDScript).new()
		_script.run(self)
	else:
		_small_window()


## 用户要一打开就是小窗口，不占满屏幕：宽占屏幕六成，放在正中间。能拖大拖小，F11 才全屏。
func _small_window() -> void:
	var w: Window = get_window()
	if w.mode != Window.MODE_WINDOWED:
		return
	var free: Rect2i = DisplayServer.screen_get_usable_rect(w.current_screen)
	var wide: int = mini(int(free.size.x * 0.6), int(free.size.y * 0.8 * 16.0 / 9.0))
	w.size = Vector2i(wide, int(wide * 9.0 / 16.0))
	w.position = free.position + (free.size - w.size) / 2


func _full_screen() -> void:
	var w: Window = get_window()
	w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN


func _build_ui() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	hud = Hud.new()
	lab = Lab.new()
	hud.main = self
	lab.main = self
	pause = Pause.new()
	for c: Control in [hud, lab, pause]:
		layer.add_child(c)


func enter_room(id: String) -> void:
	if room != null:
		remove_child(room)
		room.queue_free()
	room = (load("res://rooms/%s/%s_room.gd" % [id, id]) as GDScript).new()
	add_child(room)
	room.build()
	cam.target = hero
	cam.room = room
	home()


## 人回到进门的地方。
func home() -> void:
	hero.reset(room.spawn)
	cam.snap()


# ---------------- 一格 ----------------

func _physics_process(_delta: float) -> void:
	hero.pad.poll()
	if pause.visible:
		hero.pad.clear()                    # 停住的时候按的不算数
	elif lab.go():
		tick()
		hero.pad.clear()
	hud.visible = not pause.visible
	hud.queue_redraw()


func tick() -> void:
	hero.step()
	get_tree().call_group("foe", "step")
	ink.step()
	thread.step()
	cam.step(1.0 / 60.0)
	lab.watch()


func _on_struck(_foe: Node3D, info: Dictionary) -> void:
	ink.burst(info["at"], info["dir"], info["heavy"])
	cam.push(Vector2(info["dir"], 0.15), 3.5 if info["heavy"] else 1.0)


# ---------------- 按键（打斗以外的） ----------------

func _unhandled_input(e: InputEvent) -> void:
	var j: InputEventJoypadButton = e as InputEventJoypadButton
	if j != null and j.pressed and j.button_index == JOY_BUTTON_START:
		_menu()
	var k: InputEventKey = e as InputEventKey
	if k == null or not k.pressed:
		return
	if k.physical_keycode == KEY_F11 and not k.echo:
		_full_screen()
		return
	if k.physical_keycode == KEY_ESCAPE and not k.echo:
		_menu()
		return
	if pause.visible or lab.key(k) or k.echo:
		return
	match k.physical_keycode:
		KEY_F1:
			cam.force = (cam.force + 1) % cam.SHOTS.size()
		KEY_Z:
			home()
		KEY_E:
			get_tree().call_group("foe", "strike", hero.position.x)


func _menu() -> void:
	if pause.visible:
		pause.close()
	else:
		pause.open()


func _shot(path: String) -> void:
	for i: int in 60:
		await get_tree().physics_frame
	await snap(path)
	get_tree().quit()


func snap(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
